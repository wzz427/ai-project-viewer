# -*- coding: utf-8 -*-
"""spec-027 MANUAL live check: a shortcut REALLY launches through the product.

The suites dry-run every launch (AIV_TEST_PROJECT gates the Rust verb), so
they prove the card, the menu, the trust gate and the validation — but never
that Run on a shortcut card ends in a started process. This does, end to
end: card -> trust gate -> invoke -> Rust -> ShellExecuteW -> the shortcut's
target. Same seeded session as spec027_lnk.py, launched WITHOUT
AIV_TEST_PROJECT so the dry-run gate is off.

Zero disturbance all the same: the shortcut's target is a windowless wscript
that only drops a marker file, and the app instance is hidden + parked
off-screen. So unlike run-live-check.py (real console windows, owner-aware
runs only) this one is safe to run any time the launch path in run.rs /
handoff.rs changes. Never called by phase3-suite — it launches for real.

  pywork python scripts/e2e/lnk-live-check.py
"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

import aivlaunch
import spec027_lnk as base

STATE = os.path.join(os.environ["TEMP"], "aiv-p27-live-state.json")
PORT = 9245


def run():
    root = base.build_project()
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(base.seeded_state(root), f)
    marker = os.path.join(root, "launched.marker")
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
            pg.wait_for_selector(".stat-host .stat-card", timeout=25000)
            # the watcher's own "✓ … updated" toast for a just-written fixture
            t0 = time.time()
            while time.time() - t0 < 8 and pg.locator(".toast").count():
                time.sleep(0.3)
            card = pg.locator(".stat-host .stat-card").inner_text().lower()
            before = os.path.exists(marker)
            t_click = time.time()
            pg.locator(".stat-card .card-actions button").first.dispatch_event("click")
            seen = None
            while time.time() - t_click < 15:
                if os.path.exists(marker):
                    seen = time.time() - t_click
                    break
                time.sleep(0.05)
            time.sleep(0.5)
            btn = pg.evaluate("""() => {
              const b = document.querySelector('.stat-card .card-actions button');
              return { text: b.innerText.trim(), disabled: b.disabled };
            }""")
            ok = ("windows shortcut" in card and not before and seen is not None
                  and btn["text"] == "Run" and not btn["disabled"]
                  and pg.locator(".dialog").count() == 0)
            print("card is the shortcut's: %s" % ("windows shortcut" in card))
            print("target started after the click: %s ms (cold; the shell resolves the link)"
                  % (None if seen is None else round(seen * 1000)))
            print("button back to an enabled Run: %s | error dialog: %d"
                  % (btn["text"] == "Run" and not btn["disabled"],
                     pg.locator(".dialog").count()))
            print("VERDICT:", "PASS" if ok else "FAIL")
            br.close()
            return ok
    finally:
        aivlaunch.kill_tree(inst)


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
