# -*- coding: utf-8 -*-
"""spec-028 D1 evidence: screenshots of the side-by-side diff for the
intra-line marks (0.8.42), for the visual review and for before/after.

Self-launching, zero disturbance (aivlaunch: own PID tree, own state file,
own CDP port, hidden + parked off-screen). NOT a guard — the guard is
`git_diff_intra_line_marks` in git-suite.py. Builds a throwaway git repo in
%TEMP% whose working tree holds one modified file with the shapes that
matter (a changed number, a renamed identifier, a replaced word, an added
conditional around an unchanged template string, a changed long line) and
a pure insertion / deletion, opens its diff and saves:

  diff-full.png    the whole diff viewer at a 1280-wide window
  diff-rows.png    the row block, cropped

  pywork python scripts/e2e/d1_shots.py [--shots DIR] [--port N]

AIV_D1_SHOTS=<dir> is equivalent to --shots. Port 9247.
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
BASE = os.path.join(os.environ["TEMP"], "aiv-p3-d1")
STATE = os.path.join(os.environ["TEMP"], "aiv-p3-d1-state.json")
PORT = 9247
WINDOW = {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False}

OLD = """// demo.ts — a small module with a few kinds of edits
export function greet(name: string, times: number = 1): string[] {
  const out: string[] = [];
  for (let i = 0; i < times; i++) {
    out.push(`hello ${name} #${i}`);
  }
  return out;
}

export function farewell(name: string): string {
  return `goodbye ${name}, see you next time`;
}

const LONG_LINE = "the quick brown fox jumps over the lazy dog and keeps running across the meadow until the sun goes down behind the hills";
"""

NEW = """// demo.ts — a small module with a few kinds of edits
export function greet(name: string, times: number = 3, loud = false): string[] {
  const out: string[] = [];
  for (let i = 0; i < times; i++) {
    out.push(loud ? `HELLO ${name.toUpperCase()} #${i}` : `hello ${name} #${i}`);
  }
  return out;
}

export function farewell(name: string, formal: boolean): string {
  return formal ? `Farewell ${name}.` : `goodbye ${name}, see you tomorrow`;
}

const LONG_LINE = "the quick brown fox jumps over the lazy dog and keeps running across the wide meadow until the sun goes down behind the distant hills";
"""


def sh(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True)


def rmrf(path):
    """rmtree that clears git's read-only object files first."""
    def onexc(func, p, _exc):
        os.chmod(p, 0o700)
        func(p)
    if os.path.exists(path):
        shutil.rmtree(path, onexc=onexc)


def build_project():
    rmrf(BASE)
    root = os.path.join(BASE, "Demo")
    os.makedirs(root)
    path = os.path.join(root, "demo.ts")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(OLD)
    sh(root, "init", "-q", "-b", "main")
    sh(root, "config", "user.email", "t@example.com")
    sh(root, "config", "user.name", "T")
    sh(root, "add", "-A")
    sh(root, "commit", "-q", "-m", "base")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(NEW)
    return root


ROWS_PROBE = r"""() => [...document.querySelectorAll('.diff-viewer .trow')].map(r => ({
  old: r.querySelector('.cell.old').innerText,
  new: r.querySelector('.cell.new').innerText,
  oldMarks: [...r.querySelectorAll('.cell.old .mark')].map(m => m.innerText),
  newMarks: [...r.querySelectorAll('.cell.new .mark')].map(m => m.innerText),
  markBg: [...r.querySelectorAll('.mark')].map(m => getComputedStyle(m).backgroundColor),
  changed: !!r.querySelector('.cell.chg'),
}))"""


def run(shots):
    root = build_project()
    inst = aivlaunch.launch(os.path.abspath(EXE), root, STATE, PORT)
    try:
        hwnd = aivlaunch.main_window_of(inst.pid)
        if hwnd:
            aivlaunch.park_offscreen(hwnd)
        with sync_playwright() as pw:
            for _ in range(60):
                try:
                    br = pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % PORT)
                    break
                except Exception:
                    time.sleep(0.5)
            pg = br.contexts[0].pages[0]
            pg.wait_for_selector(".file-tree", timeout=25000)
            cdp = pg.context.new_cdp_session(pg)
            cdp.send("Emulation.setDeviceMetricsOverride", WINDOW)
            time.sleep(0.8)
            # the startup git scan is async: the Changes section appears
            # once the badge does
            deadline = time.time() + 20
            entry = None
            while time.time() < deadline and entry is None:
                try:
                    pg.locator('.sidebar-header .header-tab', has_text="Git").first.click(timeout=3000)
                except Exception:
                    pass
                time.sleep(0.6)
                loc = pg.locator('.git-panel .entry[title="demo.ts"]')
                if loc.count():
                    entry = loc.first
            if entry is None:
                raise RuntimeError("demo.ts never appeared in the Git panel")
            entry.click()
            pg.wait_for_selector(".diff-viewer .trow", timeout=10000)
            time.sleep(1.0)
            rows = pg.evaluate(ROWS_PROBE)
            if shots:
                os.makedirs(shots, exist_ok=True)
                pg.locator(".diff-viewer").screenshot(path=os.path.join(shots, "diff-full.png"))
                box = pg.evaluate("""() => {
                  const rs = [...document.querySelectorAll('.diff-viewer .trow')];
                  const top = rs[0].getBoundingClientRect().top;
                  const bottom = rs[rs.length - 1].getBoundingClientRect().bottom;
                  const head = document.querySelector('.diff-viewer .thead').getBoundingClientRect();
                  return { x: head.left, y: top - 4, width: head.width, height: bottom - top + 8 };
                }""")
                pg.screenshot(path=os.path.join(shots, "diff-rows.png"), clip=box)
            br.close()
    finally:
        aivlaunch.kill_tree(inst)
    marks = sum(len(r["oldMarks"]) + len(r["newMarks"]) for r in rows)
    print(json.dumps({"rows": rows, "markCount": marks}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    shots = os.environ.get("AIV_D1_SHOTS")
    args = sys.argv[1:]
    if "--shots" in args:
        shots = args[args.index("--shots") + 1]
    if "--port" in args:
        PORT = int(args[args.index("--port") + 1])
    run(shots)
