# -*- coding: utf-8 -*-
"""spec-027 session-restore guards for Windows shortcuts (.lnk).

Self-launching, zero disturbance (aivlaunch: own PID tree, own state file,
own CDP port, hidden + parked off-screen). phase3-suite calls run(check) at
its tail so the counts merge; standalone it prints its own verdict.

Why a second instance: the main phase3 instance must keep its exact tab set
for every guard before the tail, and this scenario needs tabs ALREADY
persisted at boot. The state file below mimics a session saved by 0.8.38: a
pinned .lnk tab and a real binary, both recorded as "binary" — that is what
the old routing produced for both.

  spec027_restored_lnk_tab_becomes_info_card      the upgrade (D4)
  spec027_restored_real_binary_keeps_binary_card  the CONTROL: selective
  spec027_restored_card_run_dry_run               Run on the restored card

The project is seeded TRUSTED and launched under AIV_TEST_PROJECT, so the
Run click goes through the frontend gate and stops at the Rust dry-run gate;
the shortcut's target is a windowless wscript that only drops a marker file.

Set AIV_SPEC027_SHOTS=<dir> to also save the visual-review screenshots (the
card whole-window + a native-resolution crop, and the tree context menu).
"""
import json
import os
import shutil
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

import aivlaunch

EXE = os.path.join(os.path.dirname(__file__), "..", "..",
                   "src-tauri", "target", "release", "ai-project-viewer.exe")
BASE = os.path.join(os.environ["TEMP"], "aiv-p3-lnk")
STATE = os.path.join(os.environ["TEMP"], "aiv-p3-lnk-state.json")
SHOTS = os.environ.get("AIV_SPEC027_SHOTS")
PORT = 9244  # 9241-9243 = spec025, 9257 = the main phase3 instance

TARGET_VBS = """' What launcher.lnk launches: writes ONE marker and exits. wscript //B
' = batch mode, windowless -- a broken launch gate stays invisible on the
' owner's desktop (zero-disturbance red line) yet is detectable.
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
fso.CreateTextFile(here & "\\launched.marker", True).Write "launched"
"""


def build_project():
    """Throwaway project: a real shortcut, a real binary, a text file."""
    if os.path.exists(BASE):
        shutil.rmtree(BASE)
    root = os.path.join(BASE, "LnkRestore")
    os.makedirs(root)
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write("# restore fixture\n")
    with open(os.path.join(root, "blob.dat"), "wb") as f:
        f.write(b"\x00\x01binary\x00\xff" * 64)
    vbs = os.path.join(root, "target.vbs")
    with open(vbs, "w", encoding="ascii", newline="\r\n") as f:
        f.write(TARGET_VBS)
    wscript = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                           "System32", "wscript.exe")
    lnk = os.path.join(root, "launcher.lnk")
    # WScript.Shell = the COM object Explorer's "New Shortcut" writes.
    ps = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
          "$s.TargetPath = '%s'; $s.Arguments = '//B \"%s\"';"
          "$s.WorkingDirectory = '%s'; $s.Save()"
          % (lnk, wscript, vbs, root))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                   check=True, capture_output=True)
    return root


def seeded_state(root):
    """A session saved by 0.8.38: both tabs recorded as "binary"."""
    return {
        "version": 1,
        "projects": [{
            "id": "p-lnk", "name": "LnkRestore", "rootPath": root,
            "expandedFolders": [],
            "openFiles": [
                {"relativePath": "launcher.lnk", "viewerType": "binary",
                 "pinned": True},
                {"relativePath": "blob.dat", "viewerType": "binary"},
            ],
            "activeFileRelativePath": "launcher.lnk",
            "sidebarMode": "files", "sidebarWidth": 260,
            "trustedForExecution": True,
            "fileTreePreferences": {"foldersFirst": True, "pinnedItems": {}},
        }],
        "activeProjectId": "p-lnk",
        "settings": {},
    }


def scenario(pg, check, root):
    def card_text():
        return pg.locator(".stat-host .stat-card").inner_text().lower()

    def labels():
        return pg.eval_on_selector_all(
            ".stat-card .card-actions button",
            "els => els.map(e => e.innerText.trim())")

    def tab(name):
        return pg.locator(".file-tab", has_text=name).first

    marker = os.path.join(root, "launched.marker")

    # The seeded active tab is the shortcut: its card must be there at boot.
    pg.wait_for_selector(".stat-host .stat-card", timeout=10000)
    # A file written moments before boot can draw the watcher's own
    # "✓ … updated" toast at startup — unrelated to anything asserted here,
    # so let it auto-hide before "no toast" is claimed.
    t0 = time.time()
    while time.time() - t0 < 8 and pg.locator(".toast").count():
        time.sleep(0.3)
    time.sleep(0.3)
    txt = card_text()
    check("spec027_restored_lnk_tab_becomes_info_card",
          "windows shortcut" in txt
          and labels() == ["Run", "Show in File Explorer"]
          and "binary file" not in txt
          and "open with default app" not in txt
          and "launcher.lnk" in pg.locator(".file-tab.active").inner_text().lower()
          and tab("launcher.lnk").locator(".pin").count() == 1,
          "card=%r tabs=%r" % (txt[:160], labels()))

    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, "spec027-lnk-card-full.png"))
        box = pg.evaluate("""() => {
          const r = document.querySelector('.stat-host .stat-card')
              .getBoundingClientRect();
          return { x: Math.max(0, r.left - 16), y: Math.max(0, r.top - 16),
                   width: r.width + 32, height: r.height + 32 };
        }""")
        pg.screenshot(path=os.path.join(SHOTS, "spec027-lnk-card-crop.png"),
                      clip=box)

    # CONTROL: a real binary persisted the same way keeps the binary-card
    # family — the upgrade is selective, not "every old binary becomes a
    # card". (Its note reads "Cannot display this file." rather than
    # "Binary file — not shown as text.": restored verdicts lose their
    # runtime reason — pre-existing, recorded in handoff, not spec-027's.)
    tab("blob.dat").click()
    time.sleep(0.8)
    ctl = card_text()
    check("spec027_restored_real_binary_keeps_binary_card",
          labels() == ["Open with Default App", "Show in File Explorer"]
          and "windows shortcut" not in ctl
          and ("cannot display this file." in ctl or "binary file" in ctl),
          "card=%r labels=%r" % (ctl[:160], labels()))

    # Run on the RESTORED card (the owner's exact path after an update):
    # trusted, so the frontend gate lets it through; the Rust dry-run gate
    # stops it. No dialog, no toast, no marker, and the button comes back
    # from "Running…" to an enabled "Run" — proof the invoke round-tripped.
    tab("launcher.lnk").click()
    time.sleep(0.6)
    pg.locator(".stat-card .card-actions button").first.dispatch_event("click")
    time.sleep(1.5)
    run_btn = pg.evaluate("""() => {
      const b = document.querySelector('.stat-card .card-actions button');
      return { text: b.innerText.trim(), disabled: b.disabled };
    }""")
    launched = os.path.exists(marker)
    if launched:
        os.remove(marker)
    check("spec027_restored_card_run_dry_run",
          not launched
          and pg.locator(".dialog").count() == 0
          and pg.locator(".toast").count() == 0
          and run_btn["text"] == "Run" and not run_btn["disabled"],
          "marker=%s btn=%r" % (launched, run_btn))

    if SHOTS:
        # the tree context menu of the shortcut, with Run where the old
        # build had only Notepad / VS Code
        pg.locator(".file-tree .row", has_text="launcher.lnk").first.click(button="right")
        pg.wait_for_selector(".menu [data-menu-id='run']", timeout=4000)
        time.sleep(0.4)
        pg.screenshot(path=os.path.join(SHOTS, "spec027-lnk-menu.png"))
        pg.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))")
        time.sleep(0.3)


def run(check):
    """Launch the instance. `check(name, ok, detail)` is the caller's
    recorder (phase3-suite's or the standalone one below)."""
    root = build_project()
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(seeded_state(root), f)
    # project=root: the seeded project is auto-activated (dedup by rootPath)
    # and AIV_TEST_PROJECT turns the Rust launch into a dry-run.
    inst = aivlaunch.launch(os.path.abspath(EXE), root, STATE, PORT,
                            keep_state=True)
    try:
        hwnd = aivlaunch.main_window_of(inst.pid)
        if hwnd:
            # The real main window, shown off-screen: timers and painting
            # stay alive (window_of would park the sentinel, L42).
            aivlaunch.park_offscreen(hwnd)
        with sync_playwright() as pw:
            for _ in range(60):
                try:
                    br = pw.chromium.connect_over_cdp(
                        "http://127.0.0.1:%d" % PORT)
                    break
                except Exception:
                    time.sleep(0.5)
            pg = br.contexts[0].pages[0]
            pg.wait_for_selector(".file-tree", timeout=25000)
            scenario(pg, check, root)
            br.close()
    finally:
        aivlaunch.kill_tree(inst)


if __name__ == "__main__":
    # Every guard must have run: a scenario that raises mid-way must not
    # pass as "no failures".
    EXPECTED = 3
    results, FAIL = {}, []

    def _check(name, ok, detail=""):
        results[name] = "PASS" if ok else "FAIL %s" % detail
        if not ok:
            FAIL.append(name)

    try:
        run(_check)
    finally:
        # Print whatever landed even when a scenario raises mid-way.
        for name, v in results.items():
            print("[%s] %s" % (v, name))
        print("VERDICT:", "PASS" if not FAIL and len(results) == EXPECTED
              else "FAIL (%d): %s" % (len(FAIL), FAIL))
    sys.exit(1 if FAIL or len(results) != EXPECTED else 0)
