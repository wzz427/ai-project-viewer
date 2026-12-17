# -*- coding: utf-8 -*-
"""Round-3 acceptance fixes regression (owner 2026-10-02, four items).
1 update button at the right end of the top bar (12px inset since 0.8.40);
2 pdf text selection via text layer; 3 task-list cursor/pointer-events;
4 right-click Copy.
Run: pywork python scripts\\e2e\\acceptance-r3.py
"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

import aivlaunch

EXE = os.path.abspath(os.path.join(  # in-repo build tree (was a pre-migration absolute path)
    os.path.dirname(__file__), "..", "..",
    "src-tauri", "target", "release", "ai-project-viewer.exe"))
PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "AIV-TestProject")  # in-repo fixture (owner 2026-10-24)
STATE = os.path.expandvars(r"%TEMP%\aiv-r3-state.json")
CDP = 9231
DEBUG = os.path.expandvars(r"%TEMP%\aiv-p4-debug.log")

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))


def main():
    # Standard launcher (fresh state file, repo-tree straggler sweep, dev
    # binary + fresh-build asserts) — the hand-rolled env/Popen it replaced
    # skipped all of those.
    proc = aivlaunch.launch(EXE, PROJECT, STATE, CDP, stdout=open(DEBUG, "ab"))
    with sync_playwright() as pw:
        for _ in range(60):
            try:
                browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP}")
                break
            except Exception:
                time.sleep(0.5)
        pg = browser.contexts[0].pages[0]
        pg.wait_for_selector(".file-tree", timeout=25000)
        pg.wait_for_timeout(700)

        # --- 1. update button at the right end of the top bar ---
        # 0.8.40: "at the right end" now means 12px (the bar's --tab-pad)
        # inside the window edge — flush (0px) until 0.8.39; the owner asked
        # for the edge room on 2026-12-17.
        bar = pg.locator(".project-tabs").bounding_box()
        btn = pg.locator(".update-btn").bounding_box()
        check("update button sits at right end of top bar, 12px inset",
              btn and bar and abs((bar["x"] + bar["width"]) - (btn["x"] + btn["width"]) - 12) < 1.5,
              f"btn right={btn and btn['x']+btn['width']}, bar right={bar and bar['x']+bar['width']}")
        add = pg.locator("button[aria-label='Add project']").bounding_box()
        check("add button stays next to tabs (left of update)",
              add and btn and add["x"] < btn["x"] - 50)

        # --- 3. task-list cursor + pointer-events ---
        pg.click("div.row[role='treeitem'] :text-is('README.md')")
        pg.wait_for_timeout(900)
        probe = pg.evaluate("""() => {
          const label = document.querySelector('.rendered label');
          const input = document.querySelector('.rendered input[type=checkbox]');
          if (!label || !input) return null;
          return {
            labelCursor: getComputedStyle(label).cursor,
            inputPe: getComputedStyle(input).pointerEvents,
          };
        }""")
        check("task-list label cursor is I-beam", probe and probe["labelCursor"] == "text", str(probe))
        check("checkbox no longer eats the pointer", probe and probe["inputPe"] == "none")

        # --- 4. right-click copy on selected text ---
        body = pg.locator(".rendered")
        box = body.bounding_box()
        pg.mouse.move(box["x"] + 40, box["y"] + 30)
        pg.mouse.down()
        pg.mouse.move(box["x"] + 260, box["y"] + 44, steps=6)
        pg.mouse.up()
        pg.mouse.click(box["x"] + 150, box["y"] + 40, button="right")
        pg.wait_for_selector(".copy-menu", timeout=4000)
        pg.locator(".copy-menu").click()
        pg.wait_for_timeout(600)
        check("right-click Copy shows success toast",
              "Copied" in pg.locator("body").inner_text())

        # --- 2. PDF text layer selection ---
        pg.click("div.row[role='treeitem'] :text-is('pdf')")
        pg.wait_for_timeout(400)
        pg.click("div.row[role='treeitem'] :text-is('sample-10p-text.pdf')")
        pg.wait_for_selector(".pdf-viewer canvas", timeout=25000)
        pg.wait_for_timeout(1800)
        spans = pg.evaluate("document.querySelectorAll('.pdf-text-layer span').length")
        check("pdf text layer present with spans", spans > 5, str(spans))
        # Drag across REAL span boxes (ratio coordinates can land in the
        # gaps between text lines and select nothing).
        boxes = pg.evaluate("""() => {
          const spans = [...document.querySelectorAll('.pdf-text-layer span')]
            .filter(s => s.textContent.trim().length > 3);
          return spans.slice(0, 3).map(s => {
            const r = s.getBoundingClientRect();
            return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
          });
        }""")
        pg.mouse.move(boxes[0]["x"], boxes[0]["y"])
        pg.mouse.down()
        pg.mouse.move(boxes[2]["x"], boxes[2]["y"] + 1, steps=8)
        pg.mouse.up()
        sel = pg.evaluate("window.getSelection().toString()")
        check("pdf glyphs are selectable via text layer", len(sel.strip()) > 0, repr(sel[:40]))

        # right-click copy works here too
        pg.mouse.click(boxes[1]["x"], boxes[1]["y"], button="right")
        pg.wait_for_selector(".copy-menu", timeout=4000)
        pg.locator(".copy-menu").click()
        pg.wait_for_timeout(500)
        check("pdf selection copies via right-click",
              "Copied" in pg.locator("body").inner_text())

        errors = pg.evaluate("window.__aivErrors || 0")
        browser.close()
    aivlaunch.kill_tree(proc)

    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        print("FAILED:", FAIL)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
