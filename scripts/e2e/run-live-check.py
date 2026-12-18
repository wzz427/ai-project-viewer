# -*- coding: utf-8 -*-
"""MANUAL-ONLY live check for Phase 8 Run (spec-008 D9, V2 visibility).

Unlike the zero-disturbance suites, this one deliberately opens a REAL,
VISIBLE console window on this machine via the shipped product path:
  seeded session (the fixture project, UNtrusted) -> project menu "Trust
  Project for Execution" -> tree right-click -> Run Script -> Rust
  launch_script(cmd /K hello.bat, CREATE_NEW_CONSOLE). It verifies the
  §117 contract end-to-end (console window exists, script body runs, host
  stays alive = output readable), plus the §129 trust-menu toggle. Then it
  closes THAT console window and its own instance tree (PID-scoped,
  aivlaunch) — the owner's client is never touched.

Launched WITHOUT AIV_TEST_PROJECT (project="" + a seeded state file, the
trick lnk-live-check.py uses): since spec-028 C1 the script verb sits
behind the Rust e2e dry-run gate like the exe and shortcut verbs, so
under the test launcher nothing can launch — this run is the proof that
the gate-off path still opens the console.

The console window is found by HWND delta + window class (conhost's
ConsoleWindowClass, Windows Terminal's CASCADIA_HOSTING_WINDOW_CLASS) and
closed with WM_CLOSE to that one HWND — never by title, never by a
process kill: with Windows Terminal as the default host, the owner's own
terminals can live in the SAME WindowsTerminal.exe process.
Run by hand when touching run.rs; never wire into routine rounds.

  pywork python scripts/e2e/run-live-check.py
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import time

from playwright.sync_api import sync_playwright

import aivlaunch

EXE = os.path.join(os.path.dirname(__file__), "..", "..",
                   "src-tauri", "target", "release", "ai-project-viewer.exe")
PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "AIV-TestProject")  # in-repo fixture (owner 2026-10-24)
STATE = os.path.join(os.environ["TEMP"], "aiv-p8-live.json")
MARKER = os.path.join(os.environ["TEMP"], "aiv-p8-live-marker.txt")
CDP = 9269
SCRIPT_REL = "hello.bat"  # echo-only fixture at the project root

# Own handle: argtypes set here must not leak into aivlaunch's calls.
_U = ctypes.WinDLL("user32", use_last_error=True)
_WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
_U.IsWindowVisible.argtypes = (wt.HWND,)
_U.IsWindowVisible.restype = wt.BOOL
_U.IsWindow.argtypes = (wt.HWND,)
_U.IsWindow.restype = wt.BOOL
_U.GetWindowThreadProcessId.argtypes = (wt.HWND, ctypes.POINTER(wt.DWORD))
_U.GetWindowThreadProcessId.restype = wt.DWORD
_U.GetClassNameW.argtypes = (wt.HWND, wt.LPWSTR, ctypes.c_int)
_U.GetClassNameW.restype = ctypes.c_int
_U.GetWindowTextW.argtypes = (wt.HWND, wt.LPWSTR, ctypes.c_int)
_U.GetWindowTextW.restype = ctypes.c_int
_U.EnumWindows.argtypes = (_WNDENUMPROC, wt.LPARAM)
_U.EnumWindows.restype = wt.BOOL
_U.PostMessageW.argtypes = (wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
_U.PostMessageW.restype = wt.BOOL
WM_CLOSE = 0x0010
CONSOLE_CLASSES = {"ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS"}


def seed_state():
    """A saved session with ONLY the fixture project, untrusted — the §129
    trust-menu toggle is part of what this check proves."""
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump({
            "version": 1,
            "projects": [{
                "id": "p-live", "name": "AIV-TestProject",
                "rootPath": os.path.abspath(PROJECT),
                "expandedFolders": [], "openFiles": [],
                "sidebarMode": "files", "sidebarWidth": 260,
                "trustedForExecution": False,
                "fileTreePreferences": {"foldersFirst": True, "pinnedItems": {}},
            }],
            "activeProjectId": "p-live",
            "settings": {},
        }, f)


def top_windows():
    """Visible top-level windows: {hwnd: (pid, class, title)}."""
    out = {}

    def cb(hwnd, _):
        if _U.IsWindowVisible(hwnd):
            pid = wt.DWORD()
            _U.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            cls = ctypes.create_unicode_buffer(128)
            _U.GetClassNameW(hwnd, cls, 128)
            title = ctypes.create_unicode_buffer(512)
            _U.GetWindowTextW(hwnd, title, 512)
            out[int(hwnd)] = (pid.value, cls.value, title.value)
        return True

    _U.EnumWindows(_WNDENUMPROC(cb), 0)
    return out


def new_consoles(before):
    """Console-class windows that are not in the `before` snapshot, plus
    every other new visible window (diagnostics when the verdict fails)."""
    now = top_windows()
    fresh = {h: info for h, info in now.items() if h not in before}
    consoles = {h: i for h, i in fresh.items() if i[1] in CONSOLE_CLASSES}
    others = {h: i for h, i in fresh.items() if i[1] not in CONSOLE_CLASSES}
    return consoles, others


def close_consoles(consoles):
    """WM_CLOSE to each console HWND this check opened; report what is left."""
    for h in consoles:
        if _U.IsWindow(h):
            _U.PostMessageW(h, WM_CLOSE, 0, 0)
    deadline = time.time() + 6
    while time.time() < deadline and any(_U.IsWindow(h) for h in consoles):
        time.sleep(0.25)
    left = [h for h in consoles if _U.IsWindow(h)]
    print("console window closed again:", not left, f"(left open: {left})")


def run():
    if os.path.exists(MARKER):
        os.remove(MARKER)

    # The fixture script must write the marker so "body finished" is provable.
    with open(os.path.join(PROJECT, SCRIPT_REL), "w", newline="") as f:
        f.write("@echo off\r\n")
        f.write("echo [run-live-check] hello.bat running\r\n")
        f.write("echo done> \"%s\"\r\n" % MARKER)
    seed_state()

    # project="" -> no AIV_TEST_PROJECT: the seeded project is the tab set
    # and the Rust dry-run gate stays OFF.
    inst = aivlaunch.launch(os.path.abspath(EXE), "", STATE, CDP,
                            keep_state=True)
    before = None   # None until the pre-click snapshot exists (no click yet)
    consoles = {}
    try:
        hwnd = aivlaunch.main_window_of(inst.pid)
        if hwnd:
            aivlaunch.park_offscreen(hwnd)
        with sync_playwright() as p:
            for _ in range(60):
                try:
                    browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP}")
                    break
                except Exception:
                    time.sleep(0.5)
            page = browser.contexts[0].pages[0]
            page.wait_for_selector(".file-tree", timeout=25000)

            # §129: trust via the project menu (the real owner flow — the
            # seeded session is UNtrusted, exactly a first run).
            page.locator(".project-tabs .tab").first.click(button="right")
            page.wait_for_selector(".menu [data-menu-id='trust-project']", timeout=4000)
            page.locator(".menu [data-menu-id='trust-project']").dispatch_event("click")
            time.sleep(0.8)
            # ground truth: the label must flip to the untrust form
            page.locator(".project-tabs .tab").first.click(button="right")
            page.wait_for_selector(".menu [data-menu-id]", timeout=4000)
            ids = page.eval_on_selector_all(
                ".menu [data-menu-id]", "els => els.map(e => e.dataset.menuId)")
            page.mouse.click(400, 250)
            trusted_ok = "untrust-project" in ids

            # §116/§137: right-click Run Script on the echo-only fixture.
            # Window attribution = system-wide before/after HWND delta: with
            # Windows Terminal as the default console host, the visible
            # console belongs to WindowsTerminal.exe, which is NOT a
            # descendant of the app.
            before = top_windows()
            page.locator(f'.file-tree .row[title="{SCRIPT_REL}"]').first \
                .click(button="right")
            page.wait_for_selector(".menu [data-menu-id='run-script']", timeout=4000)
            page.locator(".menu [data-menu-id='run-script']").dispatch_event("click")

            # Console must appear, body must finish, console must STAY open.
            t0 = time.time()
            others = {}
            while time.time() - t0 < 8 and not consoles:
                consoles, others = new_consoles(before)
                time.sleep(0.4)
            while time.time() - t0 < 15 and not os.path.exists(MARKER):
                time.sleep(0.4)
            time.sleep(2.5)  # body long done — is the console still open?
            alive_after = [h for h in consoles if _U.IsWindow(h)]

            ok = trusted_ok and bool(consoles) and os.path.exists(MARKER) \
                and bool(alive_after)
            print("trust menu flipped to Untrust:", trusted_ok)
            # (other new windows are listed as class/pid only — their titles
            # are not this check's business)
            print("console window appeared:",
                  sorted("%s/%d/%s" % (i[1], i[0], i[2]) for i in consoles.values())
                  or f"NO (other new windows: {sorted((i[1], i[0]) for i in others.values())})")
            print("marker (script body finished):", os.path.exists(MARKER))
            print("console still open after body:", bool(alive_after))
            print("VERDICT:", "PASS" if ok else "FAIL")
            return ok
    finally:
        # Only when a pre-click snapshot exists can the delta mean "ours".
        if before is not None:
            if not consoles:
                consoles, _ = new_consoles(before)
            close_consoles(consoles)
        aivlaunch.kill_tree(inst)
        if os.path.exists(MARKER):
            os.remove(MARKER)


if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
