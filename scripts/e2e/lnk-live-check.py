# -*- coding: utf-8 -*-
"""spec-027 / 0.8.40 MANUAL live checks: a shortcut AND an exe REALLY launch
through the product.

The suites dry-run every launch (AIV_TEST_PROJECT gates the Rust verbs), so
they prove the cards, the menus, the trust gate and the validation — but
never that Run ends in a started process. This does, end to end, for both
verbs whose launch half sits behind the gate:
  shortcut  card -> trust gate -> invoke -> Rust -> ShellExecuteW -> target
  exe       card -> trust gate -> invoke -> Rust -> spawn_visible   -> program
(0.8.40 moved the exe spawn behind launch_executable's dry_run flag.) Same
seeded session as spec027_lnk.py, launched WITHOUT AIV_TEST_PROJECT so the
dry-run gate is off.

Zero disturbance all the same: the shortcut's target is a windowless wscript
and the exe is a tiny GUI-subsystem program — no console either way — and
both only drop a marker file; the app instance is hidden + parked
off-screen. So unlike run-live-check.py (a real console window, owner-aware
runs only) this one is safe to run any time the launch path in run.rs /
handoff.rs changes. Never called by phase3-suite — it launches for real.
(0.8.43: the script verb got the same dry-run gate, spec-028 C1, and
run-live-check.py now launches the same way this file does.)

  pywork python scripts/e2e/lnk-live-check.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

import aivlaunch
import spec027_lnk as base

STATE = os.path.join(os.environ["TEMP"], "aiv-p27-live-state.json")
PORT = 9245

QUIET_EXE_SRC = """// quiet.exe -- what the exe card's Run launches in this check (0.8.40).
// GUI subsystem: no console window exists at all, whatever creation flags
// the launcher passes. Writes ONE marker next to itself and exits.
#![windows_subsystem = "windows"]
fn main() {
    let mut here = std::env::current_exe().unwrap();
    here.pop();
    std::fs::write(here.join("exe-launched.marker"), "launched").ok();
}
"""


def build_quiet_exe(root):
    exe = os.path.join(root, "quiet.exe")
    rustc = shutil.which("rustc") or os.path.expandvars(
        r"%USERPROFILE%\.cargo\bin\rustc.exe")
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "quiet_exe.rs")
        with open(src, "w", encoding="utf-8") as f:
            f.write(QUIET_EXE_SRC)
        subprocess.run([rustc, "-O", "-o", exe, src], check=True,
                       capture_output=True)
    return exe


def wait_marker(path, since, seconds):
    """Seconds from `since` until the marker exists; None if it never does."""
    while time.time() - since < seconds:
        if os.path.exists(path):
            return time.time() - since
        time.sleep(0.05)
    return None


def run():
    root = base.build_project()
    build_quiet_exe(root)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(base.seeded_state(root), f)
    marker = os.path.join(root, "launched.marker")
    exe_marker = os.path.join(root, "exe-launched.marker")
    # project="" -> no AIV_TEST_PROJECT: the seeded (trusted) project is the
    # tab set, and the Rust dry-run gate stays OFF.
    inst = aivlaunch.launch(os.path.abspath(base.EXE), "", STATE, PORT,
                            keep_state=True)
    try:
        hwnd = aivlaunch.main_window_of(inst.pid)
        if hwnd:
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

            def card_is(name, kind):
                """The card on screen belongs to `name` (active tab) and is
                the `kind` card — the interlock before any Run click
                (lessons L59): an unproven card is never clicked."""
                return bool(pg.evaluate("""([name, kind]) => {
                  const tab = document.querySelector('.file-tab.active .name');
                  const card = document.querySelector('.stat-host .stat-card');
                  return !!tab && !!card
                      && tab.innerText.trim().toLowerCase() === name
                      && card.innerText.toLowerCase().includes(kind);
                }""", [name, kind]))

            def run_button():
                return pg.evaluate("""() => {
                  const b = document.querySelector('.stat-card .card-actions button');
                  return { text: b.innerText.trim(), disabled: b.disabled };
                }""")

            def click_run():
                pg.locator(".stat-card .card-actions button").first \
                    .dispatch_event("click")

            # --- 1. the shortcut, on its RESTORED card (the owner's exact
            # path after an update).
            pg.wait_for_selector(".stat-host .stat-card", timeout=25000)
            # 0.8.40: a restored stat card must not raise "✓ … updated" at
            # startup any more (the first size fill was misreported as a
            # change until 0.8.39; this check used to wait that toast out).
            time.sleep(2.0)
            startup_toasts = pg.evaluate(
                "() => [...document.querySelectorAll('.toast')]"
                ".filter(n => /updated/i.test(n.innerText)).length")
            lnk_card = card_is("launcher.lnk", "windows shortcut")
            before = os.path.exists(marker)
            t_click = time.time()
            if lnk_card:
                click_run()
            seen = wait_marker(marker, t_click, 15)
            time.sleep(0.5)
            btn = run_button()
            lnk_ok = (lnk_card and not before and seen is not None
                      and btn["text"] == "Run" and not btn["disabled"]
                      and startup_toasts == 0
                      and pg.locator(".dialog").count() == 0)
            print("shortcut card is on screen: %s" % lnk_card)
            print("startup 'updated' toasts on the restored card: %d"
                  % startup_toasts)
            print("shortcut target started after the click: %s ms (cold; the"
                  " shell resolves the link)"
                  % (None if seen is None else round(seen * 1000)))
            print("button back to an enabled Run: %s | error dialog: %d"
                  % (btn["text"] == "Run" and not btn["disabled"],
                     pg.locator(".dialog").count()))

            # --- 2. the exe (0.8.40: its spawn moved behind the dry-run
            # gate; this proves the gate-off path still starts a program).
            pg.locator(".file-tree .row", has_text="quiet.exe").first.click()
            pg.wait_for_function(
                "() => { const c = document.querySelector('.stat-host .stat-card');"
                " return !!c && c.innerText.toLowerCase().includes('windows executable'); }",
                timeout=10000)
            time.sleep(0.4)
            exe_card = card_is("quiet.exe", "windows executable")
            before = os.path.exists(exe_marker)
            t_click = time.time()
            if exe_card:
                click_run()
            seen_exe = wait_marker(exe_marker, t_click, 10)
            time.sleep(0.5)
            btn = run_button()
            exe_ok = (exe_card and not before and seen_exe is not None
                      and btn["text"] == "Run" and not btn["disabled"]
                      and pg.locator(".dialog").count() == 0)
            print("exe card is on screen: %s" % exe_card)
            print("exe started after the click: %s ms"
                  % (None if seen_exe is None else round(seen_exe * 1000)))
            print("button back to an enabled Run: %s | error dialog: %d"
                  % (btn["text"] == "Run" and not btn["disabled"],
                     pg.locator(".dialog").count()))

            ok = lnk_ok and exe_ok
            print("VERDICT:", "PASS" if ok else "FAIL")
            br.close()
            return ok
    finally:
        aivlaunch.kill_tree(inst)


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
