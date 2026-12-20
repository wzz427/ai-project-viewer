# -*- coding: utf-8 -*-
"""Shared zero-disturbance launcher for the e2e scripts (owner isolation).

Owner directive 2026-10-10: "开发代码时不敢用这个软件,感觉随时可能自动
关闭文件" — his experience client was force-killed by a test round. Two
mechanisms did that, both forbidden now:

1. NEVER kill by process NAME: the experience client runs the same exe
   name (ai-project-viewer.exe) from its own install dir. Straggler
   cleanup may only touch processes whose ExecutablePath is under THIS
   repo's src-tauri\\target tree.
2. NEVER find the test window by TITLE: the owner's client carries the
   same title. Locate the window owned by OUR pid via EnumWindows.

Test state stays separate by AIV_STATE_FILE (never the owner's state.json),
and nothing here writes outside the repo or %TEMP%.
"""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import time

# In-repo test fixture project (owner 2026-10-24: deleted the Desktop
# copy — "别放桌面上了,在仓库里找个地方放"). Regenerate the whole tree
# with make-fixtures.py --rebuild-project. Gitignored: the scan/huge
# PDFs (~45 MB) must never enter git or the backup pushes.
FIXTURE_PROJECT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "fixtures", "AIV-TestProject")

TARGET_TREE = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..",
    "src-tauri", "target"))

_USER32 = ctypes.windll.user32
_WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)


def kill_strays():
    """Kill only dev/release builds from THIS repo's target tree; the
    owner's experience client (installed elsewhere) is never matched."""
    subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"$tree = '{TARGET_TREE}'; "
         "Get-CimInstance Win32_Process -Filter \"Name='ai-project-viewer.exe'\" | "
         "Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith($tree) } | "
         "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"],
        capture_output=True)


def kill_tree(proc):
    """Terminate our child including its WebView2 subprocesses (PID-scoped,
    never name-scoped)."""
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                   capture_output=True)


def window_of(pid, timeout_s=12):
    """First visible top-level window owned by pid (title-free match).
    Returns 0 on timeout."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        hits = []

        def cb(hwnd, _):
            if _USER32.IsWindowVisible(hwnd):
                owner = wt.DWORD()
                _USER32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
                if owner.value == pid:
                    hits.append(hwnd)
            return True

        _USER32.EnumWindows(_WNDENUMPROC(cb), 0)
        if hits:
            return hits[0]
        time.sleep(0.25)
    return 0


def main_window_of(pid, timeout_s=15):
    """The pid's REAL main window: title prefix "AI Project Viewer" (the
    native title has carried the version since 0.8.34), no visibility
    filter — under AIV_HIDDEN the main window is never shown, and
    window_of's visible-first match is the single-instance sentinel
    (`…-siw`, lessons L42). Ties on the prefix (sentinel, IME helpers) go
    to the largest client rect. Returns 0 on timeout. Added for spec-025
    (2026-12-05); the older suites still call window_of and are unchanged."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        hits = []

        def cb(hwnd, _):
            owner = wt.DWORD()
            _USER32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid:
                buf = ctypes.create_unicode_buffer(256)
                _USER32.GetWindowTextW(hwnd, buf, 256)
                if buf.value.startswith("AI Project Viewer"):
                    rc = wt.RECT()
                    _USER32.GetClientRect(hwnd, ctypes.byref(rc))
                    hits.append(((rc.right - rc.left) * (rc.bottom - rc.top),
                                 hwnd))
            return True

        _USER32.EnumWindows(_WNDENUMPROC(cb), 0)
        if hits:
            return max(hits)[1]
        time.sleep(0.25)
    return 0


def park_offscreen(hwnd):
    """AIV_HIDDEN already keeps the window hidden; this belt-and-suspenders
    move keeps any straggler paint off the owner's monitors without
    activating it. WS_EX_NOACTIVATE goes on first (2026-12-19): the window
    is created with the default "focus on creation", and that alone made an
    INVISIBLE test window the foreground window half a second after launch
    — the owner's editor lost focus until the instance exited (watcher log,
    spec-028 N5). A no-activate window cannot be brought forward by a
    focus call into its webview."""
    _USER32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    _USER32.GetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int]
    _USER32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
    _USER32.SetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_ssize_t]
    WS_EX_NOACTIVATE = 0x08000000
    style = _USER32.GetWindowLongPtrW(hwnd, -20)  # GWL_EXSTYLE
    if not style & WS_EX_NOACTIVATE:
        _USER32.SetWindowLongPtrW(hwnd, -20, style | WS_EX_NOACTIVATE)
    _USER32.SetWindowPos(hwnd, 0, -2500, -100, 0, 0,
                         0x0001 | 0x0010 | 0x0004 | 0x0020)  # NOSIZE|NOZORDER|NOACTIVATE|FRAMECHANGED
    _USER32.ShowWindow(hwnd, 4)  # SW_SHOWNOACTIVATE


# --- foreground guard (2026-12-19, spec-028 N5) ----------------------------
# A test instance must never be the foreground window. `watch_foreground`
# samples GetForegroundWindow for the first seconds of an instance's life
# (that is when creation-time focusing fires) and records the offender;
# suites assert `foreground_violations() == []` so a regression in the
# launcher or the app's window setup turns a routine run red instead of
# silently stealing the owner's keyboard focus.

_FOREGROUND_VIOLATIONS = []
_USER32.GetForegroundWindow.restype = wt.HWND


def _fg_pid():
    hwnd = _USER32.GetForegroundWindow()
    if not hwnd:
        return 0
    owner = wt.DWORD()
    _USER32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
    return owner.value


def watch_foreground(proc, seconds=6.0):
    import threading

    def run():
        end = time.time() + seconds
        while time.time() < end and proc.poll() is None:
            if _fg_pid() == proc.pid:
                _FOREGROUND_VIOLATIONS.append(
                    f"{time.strftime('%H:%M:%S')} test pid {proc.pid} was the foreground window")
                print("  [FOREGROUND STOLEN] test instance became the foreground window",
                      flush=True)
                return
            time.sleep(0.05)

    threading.Thread(target=run, daemon=True).start()


def foreground_violations():
    return list(_FOREGROUND_VIOLATIONS)


# --- temp-file sweep (2026-12-19, owner: 没用的全部都删掉) -------------------
# Every suite rebuilds what it needs at start, so the state files, fixture
# folders and logs it leaves in %TEMP% are garbage the moment it exits.
# They used to stay (36 items on 2026-12-18, 33 more by the next evening).
# `sweep_temp()` registers an atexit hook that deletes %TEMP%\aiv-*; suites
# run one at a time (testing.md §2), so by the time one exits nothing with
# the prefix is in use. The benchmark folder is excluded: its tiers run as
# separate processes and append to a results file in there (it cleans its
# own fixtures, see benchmark-suite.clean_bench_fixtures). Nothing outside
# %TEMP%, nothing without the prefix.

TEMP_PREFIX = "aiv-"
TEMP_KEEP = ("aiv-bench",)


def sweep_temp(prefix=TEMP_PREFIX, keep=TEMP_KEEP):
    import atexit
    import shutil
    import stat
    import tempfile

    def retry(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)

    def run():
        tmp = os.environ.get("TEMP") or tempfile.gettempdir()
        try:
            names = os.listdir(tmp)
        except OSError:
            return
        for name in names:
            if not name.startswith(prefix) or name in keep:
                continue
            path = os.path.join(tmp, name)
            try:
                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.rmtree(path, onexc=retry)
                else:
                    retry(os.remove, path, None)
            except OSError:
                pass    # in use by something else: leave it

    atexit.register(run)


def _assert_dev_binary(exe):
    """Refuse to launch an EXPERIENCE build (identifier .exp): publishing
    used to overwrite target\\release with the exp binary, which then
    single-instance handed off to the owner's RUNNING client and died in
    ~100ms (2026-10-10). A quick byte-scan makes that class impossible to
    miss again."""
    with open(exe, "rb") as f:
        blob = f.read()
    if b"com.aiprojectviewer.app.exp" in blob:
        raise RuntimeError(
            f"{exe} is an EXPERIENCE build (exp identifier embedded) — "
            "rebuild the dev binary (pnpm tauri build --no-bundle); "
            "publishing now outputs to src-tauri/target-exp.")


def _assert_fresh_build(exe):
    """L29 guard (4th recurrence 2026-11-05): a plain `cargo build
    --release` exe passes the exp scan above but lacks custom-protocol and
    serves a dead devUrl — every suite then burns its full timeout on a
    blank page. Any source file newer than the exe means the binary
    predates the code under test; refuse instead of timing out."""
    exe_mt = os.path.getmtime(exe)
    repo = os.path.abspath(os.path.join(os.path.dirname(exe), "..", ".."))
    newest = 0.0
    tops = ["src", "public", "src-tauri/src", "src-tauri/tauri.conf.json",
            "src-tauri/Cargo.toml", "package.json", "index.html",
            "vite.config.ts", "svelte.config.js"]
    for rel in tops:
        p = os.path.join(repo, rel)
        if os.path.isfile(p):
            newest = max(newest, os.path.getmtime(p))
        elif os.path.isdir(p):
            for root, _dirs, files in os.walk(p):
                if "target" in root or "node_modules" in root:
                    _dirs[:] = []
                    continue
                for fn in files:
                    newest = max(newest, os.path.getmtime(os.path.join(root, fn)))
    if newest > exe_mt + 2:  # 2s clock/fs skew allowance
        raise RuntimeError(
            f"stale binary: {exe} predates the repo sources (L29) — run "
            "`pnpm tauri build --no-bundle` before launching e2e")


def launch(exe, project, state, cdp, hidden=True, stdout=None,
           keep_state=False):
    """Standard test launch: straggler sweep (repo tree only), fresh state
    file, env for zero-foreground + CDP. Returns the Popen handle.
    keep_state=True preserves a pre-existing state file (restart-restore
    scenarios); the fresh-file deletion stays the default."""
    _assert_dev_binary(exe)
    _assert_fresh_build(exe)
    kill_strays()
    if os.path.exists(state) and not keep_state:
        os.remove(state)
    env = {**os.environ, "AIV_TEST_PROJECT": project, "AIV_STATE_FILE": state,
           "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS":
               f"--remote-debugging-port={cdp}"}
    if hidden:
        env["AIV_HIDDEN"] = "1"
    proc = subprocess.Popen(
        [exe], env=env, stdout=stdout,
        stderr=subprocess.STDOUT if stdout else None)
    watch_foreground(proc)
    return proc
