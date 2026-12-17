# -*- coding: utf-8 -*-
"""spec-028 small-fix evidence: measurements + screenshots for 0.8.41 (B1/B2/B3)
and the "warm paper behind code/text" question (F1).

Self-launching, zero disturbance (aivlaunch: own PID tree, own state file,
own CDP port, hidden + parked off-screen). NOT a guard — it prints what is on
screen so the same numbers can be taken before and after a build, and saves
the screenshots the visual review needs. The guards themselves live in
phase3-suite.py (binary_card_primary_button_balanced, binary_card_shows_kb_size,
md_task_top_checkbox_column_aligns).

  binary card   at a 1280-wide window: how the primary label breaks into lines
                (B1) + the size line (B3); the zh label measured in place
  exe / media   their size line (B3: one formatter for all three cards)
  task list     top-level checkbox column vs the heading's left edge (B2)
  code / text   the background behind a .py and a .txt next to rendered
                Markdown (F1: same paper or not)

  pywork python scripts/e2e/spec028_shots.py [--shots DIR] [--port N]

AIV_SPEC028_SHOTS=<dir> is equivalent to --shots. Port 9246 (9241-9243 =
spec025, 9244 = spec027, 9245 = lnk-live, 9257 = phase3, 9263 = update-watch).
"""
import json
import os
import shutil
import sys
import time

from playwright.sync_api import sync_playwright

import aivlaunch

EXE = os.path.join(os.path.dirname(__file__), "..", "..",
                   "src-tauri", "target", "release", "ai-project-viewer.exe")
BASE = os.path.join(os.environ["TEMP"], "aiv-p3-s28")
STATE = os.path.join(os.environ["TEMP"], "aiv-p3-s28-state.json")
PORT = 9246
WINDOW = {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False}

BLOB_SIZE = 4096  # == the phase3 fixture's binary-blob.bin

TASKS_MD = (
    "# 任务清单\n\n"
    "这一段是普通正文,用来当左缘的参照。\n\n"
    "- [ ] 纯文字待办项,里面没有任何格式。\n"
    "- [ ] **粗体标题** 后面跟普通文字,中间有 `inline code` 和一个 [链接一](#one)。\n"
    "- [x] **已完成的项**,带格式 [已完成项里的链接](#done),应当整体变淡。\n"
    "- [ ] 带嵌套清单的项:\n"
    "  - 嵌套第一行\n"
    "  - [ ] 嵌套的待办项,带**粗体**\n"
    "- [ ] **长标题用于折行验证。** " + "这一段是待办项的正文,用来把这一行撑到折行以后再折行," * 6
    + "**进度**:收尾说明。\n\n"
    "## 二级标题\n\n"
    "- [ ] 第二个清单的第一项。\n"
)

SAMPLE_PY = '''"""A tiny module: enough syntax colours to judge a paper tone."""


def greet(name: str, times: int = 1) -> list[str]:
    # plain comment line
    out = []
    for i in range(times):
        out.append(f"hello {name} #{i}")
    return out


class Point:
    def __init__(self, x: float, y: float):
        self.x, self.y = x, y

    def moved(self, dx: float, dy: float) -> "Point":
        return Point(self.x + dx, self.y + dy)
'''

NOTES_TXT = ("Meeting notes\n"
             "-------------\n"
             "First item on the agenda: the quick brown fox jumps over the lazy dog.\n"
             "第二项:中文与 English 混排的一行,用来看底色上的深浅。\n" * 3)

README_MD = ("# restore fixture\n\n"
             "Some **bold** text, a [link](#x) and `inline code` on the same line.\n\n"
             "- one\n- two\n")


def build_project():
    if os.path.exists(BASE):
        shutil.rmtree(BASE)
    root = os.path.join(BASE, "SmallFix")
    os.makedirs(root)
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write(README_MD)
    with open(os.path.join(root, "tasks.md"), "w", encoding="utf-8") as f:
        f.write(TASKS_MD)
    with open(os.path.join(root, "sample.py"), "w", encoding="utf-8") as f:
        f.write(SAMPLE_PY)
    with open(os.path.join(root, "notes.txt"), "w", encoding="utf-8") as f:
        f.write(NOTES_TXT)
    with open(os.path.join(root, "blob.bin"), "wb") as f:
        f.write((bytes(range(256)) * 16)[:BLOB_SIZE])
    # the two other info cards: copy the shared fixture's exe / mp4
    fx = aivlaunch.FIXTURE_PROJECT
    for name in ("demo.exe", "demo.mp4"):
        src = os.path.join(fx, name)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(root, name))
    return root


CARD_LINES = r"""(zhLabel) => {
  const card = document.querySelector('.stat-host .stat-card');
  if (!card) return null;
  const btn = card.querySelector('.card-actions button.primary') || card.querySelector('.card-actions button');
  const measure = (node) => {
    const g = document.createRange(); g.selectNodeContents(node);
    return [...g.getClientRects()].filter(b => b.width > 1)
      .map(b => Math.round(b.width * 10) / 10);
  };
  const tn = btn ? [...btn.childNodes].find(n => n.nodeType === 3 && n.nodeValue.trim()) : null;
  let zh = null;
  if (btn && zhLabel) {
    // the Chinese label measured in a hidden CLONE of the button row (same
    // width, font and inherited wrapping) — the live DOM stays untouched
    const row = card.querySelector('.card-actions');
    const clone = row.cloneNode(true);
    clone.style.cssText = 'position:absolute;visibility:hidden;left:0;top:0;width:'
      + row.getBoundingClientRect().width + 'px';
    card.appendChild(clone);
    const cb = clone.querySelector('button.primary');
    cb.textContent = zhLabel;
    zh = measure(cb.firstChild);
    clone.remove();
  }
  return { text: card.innerText.replace(/\s+/g, ' ').trim(),
           btnText: tn ? tn.nodeValue.trim() : null,
           btnWidth: btn ? Math.round(btn.getBoundingClientRect().width * 10) / 10 : null,
           wrap: btn ? getComputedStyle(btn).textWrap : null,
           lines: tn ? measure(tn) : null, zhLines: zh };
}"""

TASK_GEOMETRY = r"""() => {
  const pane = document.querySelector('.rendered.md');
  if (!pane) return null;
  const refNode = pane.querySelector('h1, h2, p');  // first heading / paragraph
  const ref = refNode ? refNode.getBoundingClientRect().left : null;
  const cs = (sel) => { const n = pane.querySelector(sel); return n ? getComputedStyle(n) : null; };
  const liCs = cs('li.task-list-item'), ulCs = cs('ul');
  return { ref, fontPx: parseFloat(getComputedStyle(pane).fontSize),
           listPadding: ulCs ? ulCs.paddingLeft : null,
           itemMargin: liCs ? liCs.marginLeft : null,
           items: [...pane.querySelectorAll('li.task-list-item')].map(li => {
             const input = li.querySelector(':scope > label input, :scope > p > label input');
             const nested = !!li.parentElement.closest('li');
             return { nested, left: input ? Math.round(input.getBoundingClientRect().left * 100) / 100 : null };
           }) };
}"""

VIEWER_BG = r"""() => {
  const pick = (sel) => {
    const n = document.querySelector(sel);
    return n ? getComputedStyle(n).backgroundColor : null;
  };
  return { viewer: pick('.viewer'),
           markdown: pick('.markdown-viewer .rendered'),
           codeRoot: pick('.code-viewer'),
           cmEditor: pick('.code-viewer .cm-editor'),
           cmContent: pick('.code-viewer .cm-content'),
           toolbar: pick('.code-viewer .viewer-toolbar'),
           textRoot: pick('.text-viewer, .code-viewer'),
           token: getComputedStyle(document.documentElement).getPropertyValue('--viewer-bg').trim() };
}"""


def run(shots):
    root = build_project()
    inst = aivlaunch.launch(os.path.abspath(EXE), root, STATE, PORT)
    out = {}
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

            def open(name, selector, timeout_s=8):
                row = pg.locator('.file-tree .row[title="%s"]' % name).first
                row.wait_for(state="visible", timeout=8000)
                row.click()
                pg.wait_for_selector(selector, timeout=timeout_s * 1000)
                time.sleep(0.6)

            def card_shot(tag):
                if not shots:
                    return
                box = pg.evaluate("""() => {
                  const r = document.querySelector('.stat-host .stat-card').getBoundingClientRect();
                  return { x: Math.max(0, r.left - 24), y: Math.max(0, r.top - 24),
                           width: r.width + 48, height: r.height + 48 };
                }""")
                pg.screenshot(path=os.path.join(shots, tag + ".png"), clip=box)

            def pane_shot(sel, tag, pad=16):
                if not shots:
                    return
                box = pg.evaluate("""(sel) => {
                  const r = document.querySelector(sel).getBoundingClientRect();
                  return { x: Math.max(0, r.left - %d), y: Math.max(0, r.top - %d),
                           width: r.width + %d, height: r.height + %d };
                }""" % (pad, pad, 2 * pad, 2 * pad), sel)
                pg.screenshot(path=os.path.join(shots, tag + ".png"), clip=box)

            def wait_card(regex, timeout_s=6):
                try:
                    pg.wait_for_function(
                        "() => { const c = document.querySelector('.stat-host .stat-card');"
                        " return !!c && (%s); }" % regex, timeout=timeout_s * 1000)
                except Exception:
                    pass

            # ---- the three info cards (B1 + B3)
            for name, tag in (("blob.bin", "card-binary"), ("demo.exe", "card-exe"),
                              ("demo.mp4", "card-media")):
                if not os.path.exists(os.path.join(root, name)):
                    continue
                open(name, ".stat-host .stat-card")
                wait_card("/size|larger|binary|mb|kb/i.test(c.innerText)")
                time.sleep(0.4)
                out[tag] = pg.evaluate(CARD_LINES, "用默认应用打开")
                card_shot(tag)

            # ---- task list (B2)
            open("tasks.md", ".rendered.md li.task-list-item")
            geo = pg.evaluate(TASK_GEOMETRY)
            for it in geo["items"]:
                it["dRef"] = None if it["left"] is None or geo["ref"] is None \
                    else round(it["left"] - geo["ref"], 2)
            out["tasklist"] = geo
            pane_shot(".rendered.md", "tasklist", pad=8)

            # ---- code / text vs markdown paper (F1)
            open("README.md", ".markdown-viewer .rendered")
            out["bg_markdown"] = pg.evaluate(VIEWER_BG)
            pane_shot(".viewer", "viewer-markdown")
            open("sample.py", ".code-viewer .cm-content")
            out["bg_code"] = pg.evaluate(VIEWER_BG)
            pane_shot(".viewer", "viewer-code")
            open("notes.txt", ".code-viewer .cm-content, .text-viewer")
            out["bg_text"] = pg.evaluate(VIEWER_BG)
            pane_shot(".viewer", "viewer-text")
            br.close()
    finally:
        aivlaunch.kill_tree(inst)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    # The spec-028 thresholds (V6 / V7 / V8), so the same run reads red on an
    # unfixed build and green on a fixed one. Permanent guards live in
    # phase3-suite.py; this is the before/after evidence.
    def verdicts():
        v = []
        b = out.get("card-binary") or {}
        ln, zh = b.get("lines") or [], b.get("zhLines") or []
        v.append(("V6 primary label breaks into two even lines; zh stays one line",
                  len(ln) == 2 and abs(ln[0] - ln[1]) <= 0.3 * max(ln) and len(zh) == 1,
                  "lines=%r zh=%r" % (ln, zh)))
        t = out.get("tasklist") or {}
        tops = [i["dRef"] for i in t.get("items", []) if not i["nested"]]
        v.append(("V7 top-level checkbox column flush with the text column (±0.5px)",
                  bool(tops) and t.get("ref") is not None and all(abs(d) <= 0.5 for d in tops),
                  "dRef=%r" % tops))
        def size_line(tag):
            return " ".join(w for w in ((out.get(tag) or {}).get("text") or "").split()[-12:])
        vb = "4.0 kb" in (b.get("text") or "").lower() and " mb" not in (b.get("text") or "").lower()
        v.append(("V8 every info card uses the KB/MB format (binary 4.0 KB)",
                  vb, size_line("card-binary")))
        return v

    for name, ok, detail in verdicts():
        print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))


if __name__ == "__main__":
    shots = os.environ.get("AIV_SPEC028_SHOTS")
    args = sys.argv[1:]
    if "--shots" in args:
        shots = args[args.index("--shots") + 1]
    if "--port" in args:
        PORT = int(args[args.index("--port") + 1])
    if shots:
        os.makedirs(shots, exist_ok=True)
    run(shots)
