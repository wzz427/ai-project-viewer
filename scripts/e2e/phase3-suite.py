# -*- coding: utf-8 -*-
"""Phase 3 viewer regression (self-launching, zero disturbance).
Was a replay script expecting an app on :9222; formalized 2026-10-10 with
the standard launcher (AIV_HIDDEN + off-screen + CDP). All process/window
handling goes through aivlaunch (owner-isolation: PID-scoped only)."""
import atexit
import ctypes
import json
import os
import shutil
import struct
import subprocess
import time
import zlib

from playwright.sync_api import sync_playwright

import aivlaunch
import spec025_tabs
import spec027_lnk

EXE = os.path.join(os.path.dirname(__file__), "..", "..",
                   "src-tauri", "target", "release", "ai-project-viewer.exe")
PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "AIV-TestProject")  # in-repo fixture (owner 2026-10-24)
STATE = os.path.join(os.environ["TEMP"], "aiv-p3suite.json")
CDP = 9257

# --- 0.8.6 away-project fixture + state seed: a second project tab with a
# persisted-expanded subfolder, so the tail guard can prove that a write
# landing in a NON-active project becomes visible when the user switches
# back (owner 2026-10-17 staleness report — the tree used to serve the
# stale cached level until a manual collapse/re-expand). ---
AWAY_B = os.path.join(os.environ["TEMP"], "aiv-p3-away")
shutil.rmtree(AWAY_B, ignore_errors=True)
os.makedirs(os.path.join(AWAY_B, "sub"))
# spec-017: a system-generated folder in the away fixture — locating into
# it while "show system folders" is off must toast a pointer to Settings
# instead of silently failing to scroll.
os.makedirs(os.path.join(AWAY_B, "node_modules"))
# spec-018: a README one level INSIDE the hidden folder + a root doc whose
# link points into it — the temp-display guards prove the chain shows while
# the file is open and hides again when its tab closes.
os.makedirs(os.path.join(AWAY_B, "node_modules", "dep"))
with open(os.path.join(AWAY_B, "node_modules", "dep", "README.md"), "w",
          encoding="utf-8") as f:
    f.write("# Dep readme\n")
with open(os.path.join(AWAY_B, "linking.md"), "w", encoding="utf-8") as f:
    f.write("[dep readme](node_modules/dep/README.md)\n")
with open(os.path.join(AWAY_B, "sub", "seed.txt"), "w", encoding="utf-8") as f:
    f.write("seed\n")
# 0.8.7: the away fixture doubles as a REAL git repo so the Properties
# dialog's history section is provable end-to-end. AIV-TestProject has no
# .git and guards the no-history branch instead. The repo is rebuilt from
# scratch every run (rmtree above), so the commit is idempotent.
def _git(*args):
    subprocess.run(
        ["git", "-C", AWAY_B,
         "-c", "user.email=e2e@example.com", "-c", "user.name=e2e", *args],
        check=True, capture_output=True)
_git("init", "-q", "-b", "main")
_git("add", "-A")
_git("commit", "-q", "-m", "seed commit")


def _seed_proj(pid, name, root, expanded):
    return {
        "id": pid, "name": name, "rootPath": root,
        "expandedFolders": expanded, "openFiles": [],
        "sidebarMode": "files", "sidebarWidth": 260,
        "trustedForExecution": False,
        "fileTreePreferences": {"foldersFirst": True, "pinnedItems": {}},
    }


with open(STATE, "w", encoding="utf-8") as f:
    json.dump({
        "version": 1,
        "projects": [
            _seed_proj("pa", "AIV-TestProject", os.path.abspath(PROJECT), []),
            _seed_proj("pb", "aiv-p3-away", AWAY_B, ["sub"]),
        ],
        "activeProjectId": "pa",
        "settings": {},
    }, f)

# keep_state=True keeps the seed above (launch deletes the file otherwise);
# AIV_TEST_PROJECT auto-add dedupes by rootPath, so PROJECT just activates.
proc = aivlaunch.launch(os.path.abspath(EXE), PROJECT, STATE, CDP,
                        keep_state=True)
aivlaunch.sweep_temp()   # this suite's (and its sub-suites') %TEMP% leftovers go at exit
_hwnd = aivlaunch.window_of(proc.pid)
if _hwnd:
    aivlaunch.park_offscreen(_hwnd)

def _cleanup():
    aivlaunch.kill_tree(proc)

atexit.register(_cleanup)


results = {}
FAIL = []

def check(name, ok, detail=""):
    results[name] = "PASS" if ok else f"FAIL {detail}"
    if not ok:
        FAIL.append(name)


def idle_cpu_split(proc, seconds):
    """CPU-seconds of the instance's whole tree over `seconds`, returned as
    (ours, browser). ours = the Rust app and every non-browser WebView2
    child (renderer, GPU, utilities) — the code this repo owns; browser =
    the msedgewebview2.exe without --type=, the one that answers window
    messages and UI Automation requests sent by OTHER programs."""
    import psutil

    def snap():
        out = {}
        try:
            root = psutil.Process(proc.pid)
            procs = [root] + root.children(recursive=True)
        except psutil.Error:
            return out
        for p in procs:
            try:
                t = p.cpu_times()
                is_browser = (p.name().lower() == "msedgewebview2.exe" and not any(
                    a.startswith("--type=") for a in p.cmdline()))
                out[p.pid] = (t.user + t.system, is_browser)
            except psutil.Error:
                continue
        return out

    a = snap()
    t_end = time.time() + seconds
    while time.time() < t_end:
        time.sleep(0.2)
    b = snap()
    ours = browser = 0.0
    for pid, (c, is_b) in b.items():
        if pid in a:
            if is_b:
                browser += c - a[pid][0]
            else:
                ours += c - a[pid][0]
    return ours, browser

with sync_playwright() as p:
    for _ in range(60):
        try:
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP}")
            break
        except Exception:
            time.sleep(0.5)
    page = browser.contexts[0].pages[0]
    page.wait_for_selector(".file-tree", timeout=25000)
    # spec-020 lazy-load guards read performance resource timing near the
    # END of the suite; the default 250-entry buffer would have overflowed
    # and silently DROPPED the late engine-chunk entries (first run:
    # mermaid rendered yet res_count('mermaid')==0). Raise it at boot so
    # the whole session's fetches stay visible.
    page.evaluate("() => performance.setResourceTimingBufferSize(10000)")

    # --- idle reading (spec-028 N2 / lesson L69 ④): 20 s with nobody
    # touching the instance. Gated on OUR processes only. The WebView2
    # browser process can be kept busy by another program reading this
    # window through UI Automation — 2026-12-19: an untouched instance spent
    # 2.5–3.7 CPU-s/min there while a tool on this desktop scraped it — and
    # that is not this app's code; it is recorded and spelled out instead.
    time.sleep(3)
    idle_ours, idle_browser = idle_cpu_split(proc, 20)
    print(f"[idle] ours {idle_ours:.2f} CPU-s/20s, browser process {idle_browser:.2f}")
    check("idle_cpu_ours_low", idle_ours < 0.5,
          f"app+renderer+GPU+utilities {idle_ours:.2f} CPU-s/20s (bar 0.5); browser process "
          f"{idle_browser:.2f}"
          + (" — HIGH: another program is reading this window through UI Automation "
             "(spec-028 N2), not our code" if idle_browser >= 0.4 else ""))

    def tree_row(name):
        return page.locator(".file-tree .row", has=page.locator(".name", has_text=name)).first

    def expand(rel_name):
        row = tree_row(rel_name)
        if row.get_attribute("aria-expanded") != "true":
            row.click()
            time.sleep(0.5)

    def open_file(name):
        tree_row(name).click()
        deadline = time.time() + 6
        while time.time() < deadline:
            if page.locator(".file-tab.active .name").count() and page.locator(".file-tab.active .name").inner_text() == name:
                time.sleep(0.35)
                return
            time.sleep(0.15)
        raise TimeoutError(f"open_file({name})")

    def body_contains(sub, timeout_s=6):
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if sub in page.locator(".viewer-body").inner_text():
                return True
            time.sleep(0.2)
        return False

    def press(key, shift=False):
        page.evaluate(
            """(o) => window.dispatchEvent(new KeyboardEvent('keydown',
               { key: o.k, ctrlKey: true, shiftKey: o.s, bubbles: true, cancelable: true }))""",
            {"k": key, "s": shift})

    def tab_count():
        return page.locator(".file-tab").count()

    # Toasts auto-dismiss on a timer; a wait_for_selector(".toast") after an
    # action can catch a PREDECESSOR's still-visible toast and read the wrong
    # text (caught live 2026-10-31, copy_rel/copy_abs rounds). Click any
    # lingering one away BEFORE the toasting action — toasts dismiss on
    # click — so the next one that appears is provably fresh.
    def dismiss_toast():
        if page.locator(".toast").count():
            page.locator(".toast").first.click()
            time.sleep(0.2)

    # --- #3 regression: text -> text switch must show the NEW content ---
    expand("edge-cases")
    open_file("chinese-gb18030.txt")
    check("gb18030_shows", body_contains("编码兜底正确"))
    expand("src")
    open_file("main.py")
    check("text_to_text_switch", body_contains("Entry point"))
    open_file("utils.py")
    check("text_to_text_switch_2", body_contains("return a + b"))
    # html after text (owner's screenshot case)
    open_file("index.html")
    check("html_after_text", body_contains("<h1>HTML viewed as Code</h1>") or body_contains("HTML viewed as Code"))

    # --- 0.7.11 content-identity guard (owner 2026-10-12 field freeze:
    # tab strip AND viewer component class both stayed correct while the
    # content froze on the previous file — every suite asserted names and
    # classes, never CONTENT identity). The viewer's data-rel must equal
    # the active tab's file after every switch, and the body must carry
    # the new file's text — not the old one's. ---
    def viewer_rel():
        return page.evaluate(
            "() => document.querySelector('.viewer-body [data-rel]')"
            "?.getAttribute('data-rel') ?? null")

    open_file("main.py")
    r1 = viewer_rel()
    check("viewer_rel_matches_active",
          r1 is not None and r1.replace("\\", "/").endswith("/main.py")
          and body_contains("Entry point"),
          f"rel={r1}")
    open_file("index.html")
    r2 = viewer_rel()
    ok_html = body_contains("HTML viewed as Code")  # settle wait: one-shot
    # reads raced CodeMirror's mount when the viewer chain moved to the
    # rebuilt in-repo fixture (0.8.10)
    body2 = page.locator(".viewer-body").inner_text()
    check("viewer_identity_follows_switch",
          r2 is not None and r2.replace("\\", "/").endswith("/index.html")
          and ok_html and "Entry point" not in body2,
          f"rel={r2} okHtml={ok_html} body={body2[:80]!r}")

    # --- #10 regression: image -> image switch shows the NEW image ---
    expand("assets")
    open_file("logo.svg")
    src1 = page.locator(".image-viewer img").get_attribute("src")
    open_file("photo.jpg")
    time.sleep(0.6)
    src2 = page.locator(".image-viewer img").get_attribute("src")
    check("image_to_image_switch", src2 is not None and src1 is not None and src2 != src1 and "image/jpeg" in src2)
    open_file("icon.gif")
    gif_src = page.locator(".image-viewer img").get_attribute("src") or ""
    check("gif_renders", gif_src.startswith("data:image/gif"), gif_src[:30])

    # --- #8 pin model (clarified): accumulate until pinned, then recycle ---
    n0 = tab_count()
    open_file("notes.txt")
    expand("data")
    open_file("sample.csv")
    n_after_two = tab_count()
    check("accumulate_when_unpinned", n_after_two >= 2, f"{n0} -> {n_after_two}")
    # pin the current tab; further opens must recycle unpinned slots
    page.locator(".file-tab.active").click(button="right")
    page.locator(".menu button", has_text="Pin Tab").click()
    time.sleep(0.2)
    open_file("server.log")
    open_file("metrics.json")
    check("recycle_after_pin", tab_count() == n_after_two, f"{n_after_two} -> {tab_count()}")
    check("pinned_survives", page.locator(".file-tab .pin").count() == 1)
    check("pinned_still_open", page.locator(".file-tab", has_text="sample.csv").count() == 1)

    # --- #5: md mode via tab menu ---
    open_file("README.md")
    page.locator(".file-tab.active").click(button="right")
    page.locator(".menu button", has_text="View Source").click()
    time.sleep(0.3)
    check("md_source_via_menu", page.locator(".code-viewer").count() == 1)
    page.locator(".file-tab.active").click(button="right")
    page.locator(".menu button", has_text="View Rendered").click()
    time.sleep(0.3)
    check("md_rendered_via_menu", page.locator(".markdown-viewer .rendered").count() == 1)

    # --- 0.7.23 paper-typography guards (owner direction C, demo-picked);
    # colors re-based 2026-10-14 onto the theme pack (paper default /
    # glacier) — bg/link assertions accept BOTH skins, the rest is skinless. ---
    m = page.evaluate("""() => {
        const r = document.querySelector('.rendered.md');
        const prose = r.querySelector('.prose');
        const h1 = r.querySelector('h1');
        const a = r.querySelector('a');
        const cb = r.querySelector('input[type="checkbox"]');
        return {
            bg: getComputedStyle(r).backgroundColor,
            size: getComputedStyle(r).fontSize,
            proseW: Math.round(prose.getBoundingClientRect().width),
            h1Font: getComputedStyle(h1).fontFamily,
            link: getComputedStyle(a).color,
            cbAppear: cb ? getComputedStyle(cb).appearance : null,
            kw: r.querySelectorAll('.hljs-keyword').length,
        };
    }""")
    check("md_paper_theme", m["bg"] in ("rgb(253, 253, 254)", "rgb(255, 252, 245)"), str(m["bg"]))
    check("md_font_uplift_15px", m["size"] == "15px", m["size"])
    check("md_measure_cap", 560 <= m["proseW"] <= 780, str(m["proseW"]))
    check("md_serif_heading", "Georgia" in m["h1Font"], m["h1Font"])
    check("md_link_accent_ink", m["link"] in ("rgb(21, 92, 204)", "rgb(139, 71, 31)"), m["link"])
    check("md_task_checkbox_drawn", m["cbAppear"] == "none", str(m["cbAppear"]))
    check("md_hljs_python_tokens", m["kw"] >= 1, str(m["kw"]))

    # --- 0.8.0 ink&paper chrome guards (owner 方案 C + 层次加强) ---
    chrome = page.evaluate("""() => {
        const band = document.querySelector('.project-tabs');
        const strip = document.querySelector('.file-tabs');
        const main = document.querySelector('.viewer-body');
        const ptA = document.querySelector('.project-tabs .tab.active');
        const ftA = document.querySelector('.file-tab.active');
        const rgb = (el) => el ? getComputedStyle(el).backgroundColor : null;
        const cs = ftA ? getComputedStyle(ftA, '::after') : null;
        return { band: rgb(band), strip: rgb(strip), paper: rgb(main),
                 ptLine: ptA ? getComputedStyle(ptA).boxShadow : null,
                 ftLineH: cs ? cs.height : null,
                 ftLineC: cs ? cs.backgroundColor : null };
    }""")
    check("chrome_ladder_three_levels",
          chrome["band"] and chrome["strip"] and chrome["paper"]
          and len({chrome["band"], chrome["strip"], chrome["paper"]}) == 3,
          str(chrome))
    check("proj_active_no_line",
          chrome["ptLine"] == "none", str(chrome["ptLine"]))
    check("file_active_single_hairline",
          chrome["ftLineH"] == "2px"
          and chrome["ftLineC"] in ("rgb(59, 142, 251)", "rgb(166, 91, 43)"),
          f"h={chrome['ftLineH']} c={chrome['ftLineC']}")

    # --- 0.8.2 fence auto-color + rhythm guards (owner 2026-10-14 报障
    # "Markdown 里面没有任何着色/中间空档这么大"): his docs mark almost all
    # fences ```text or nothing — those now hljs.auto-detect (relevance
    # floor 2, plain stays plain), and the hr band tightened 138→~83px.
    # Fixture is created here and deleted right after (watcher picks it up).
    fixture_rel = "aiv-autofence.md"
    fixture_path = os.path.join(PROJECT, fixture_rel)
    with open(fixture_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "# autofence\n\n"
            "> quote line for the band probe\n\n"
            "```\nSELECT id FROM users WHERE age > 18;\n```\n\n"
            "```text\n{\"name\": \"aiv\", \"version\": 2}\n```\n\n"
            "```text\n人 ← 编写代码\n     ↓\nAgent 接管\n```\n\n"
            "See `report.md` for the inline-code probe.\n\n"
            "---\n\n## tail heading\n"
        )
    time.sleep(1.5)  # watcher surfaces the file in the tree
    open_file(fixture_rel)
    af = page.evaluate("""() => {
        const r = document.querySelector('.rendered.md');
        const fences = [...r.querySelectorAll('pre > code')];
        const spans = fences.map(c => c.querySelectorAll('[class*=hljs-]').length);
        let maxBand = 0;
        for (const hr of r.querySelectorAll('hr')) {
          const prev = hr.previousElementSibling, next = hr.nextElementSibling;
          if (prev && next) maxBand = Math.max(maxBand,
            next.getBoundingClientRect().top - prev.getBoundingClientRect().bottom);
        }
        const hrEl = r.querySelector('hr');
        const hrAfter = hrEl ? getComputedStyle(hrEl, '::after').content : null;
        const hrBorder = hrEl ? getComputedStyle(hrEl).borderTopWidth : null;
        const delta = (a, b) => {
          const n = (s) => s.match(/\\d+/g).map(Number);
          const [r1,g1,b1] = n(a), [r2,g2,b2] = n(b);
          return Math.abs(r1-r2)+Math.abs(g1-g2)+Math.abs(b1-b2);
        };
        const paper = getComputedStyle(r).backgroundColor;
        const pre = r.querySelector('pre');
        const inline = r.querySelector('p code');
        return { fenceCount: fences.length, spans, maxBandPx: Math.round(maxBand),
                 hrAfter, hrBorder,
                 paper, preBg: pre ? getComputedStyle(pre).backgroundColor : null,
                 preDelta: pre ? delta(getComputedStyle(pre).backgroundColor, paper) : 0,
                 inlineBg: inline ? getComputedStyle(inline).backgroundColor : null,
                 inlineDelta: inline ? delta(getComputedStyle(inline).backgroundColor, paper) : 0 };
    }""")
    os.remove(fixture_path)
    check("fence_autocolor_unmarked",
          af["fenceCount"] == 3 and af["spans"][0] > 0, str(af))
    check("fence_autocolor_text_json", af["spans"][1] > 0, str(af))
    check("fence_diagram_stays_plain", af["spans"][2] == 0, str(af))
    check("hr_band_tight", 0 < af["maxBandPx"] <= 95, str(af))
    # 0.8.5 guard (owner 2026-10-16 "不显示"): `---` must render as pure
    # blank space — no ornament glyph, no line. ("none"/"normal" = no
    # ::after rule; any glyph like '"❧"' fails, any border fails.)
    check("hr_renders_invisible",
          af["hrAfter"] in ("none", "normal", '""') and af["hrBorder"] == "0px",
          f"after={af['hrAfter']} border={af['hrBorder']}")
    # 0.8.3 regression guard (owner "什么色块都没有"): the 0.8.1 round put
    # raised-white under code (ΔRGB≈3 vs paper = invisible); fences AND
    # inline code must now carry a clearly visible tinted block.
    check("code_block_bg_visible", af["preDelta"] >= 20,
          f"pre={af['preBg']} paper={af['paper']} Δ={af['preDelta']}")
    check("inline_code_bg_visible", af["inlineDelta"] >= 20,
          f"inline={af['inlineBg']} paper={af['paper']} Δ={af['inlineDelta']}")
    open_file("README.md")

    # --- 0.8.27 wide-table guards (owner 2026-11-10 报障 "表格的渲染完全
    # 有问题", WordsStudy docs/testing.md): a table's min-content is the sum
    # of its longest UNBREAKABLE cell content — long `code` path chips pinned
    # the table at 882px on every window width, crushing the text columns
    # into a 73px sliver (rows 1188px tall) and sticking 170px past the 88ch
    # measure. Fixture replicates his doc's shape (path chips + long CJK
    # cells); created here, deleted right after (watcher surfaces it).
    table_fixture = "aiv-widetable.md"
    table_path = os.path.join(PROJECT, table_fixture)
    chip = "`.artifacts/tmp/20261110-speak-layout-01/check.cjs`"
    cjk = ("顺序至虚拟采集取消以及页面刷新历史试听互斥和结果下载字节"
           "真实重复绑定不能建立第二监听启动身份协议项目匹配拒绝重定向") * 2
    with open(table_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "# widetable\n\n"
            "| 入口 | 怎么运行／覆盖 | 不能据此宣称什么 |\n"
            "|---|---|---|\n"
            f"| {chip} | `node {chip.strip('`')} <全新run-id>`；{cjk} | {cjk} |\n"
            f"| `sample/experience.js` | 在项目根分别运行 node 检查 | 只查语法，"
            "不查教学、布局或真实行为，桌面模拟不是真实软键盘 |\n"
        )
    time.sleep(1.5)  # watcher surfaces the file in the tree
    open_file(table_fixture)
    wt = page.evaluate("""() => {
        const r = document.querySelector('.rendered.md');
        const prose = r.querySelector('.prose');
        const table = r.querySelector('table');
        const cs = getComputedStyle(table);
        const code = table.querySelector('td code');
        const cells = [...table.rows[0].cells].map(
            c => Math.round(c.getBoundingClientRect().width));
        const tRect = table.getBoundingClientRect();
        const pRect = prose.getBoundingClientRect();
        return {
            display: cs.display, maxWidth: cs.maxWidth, overflowX: cs.overflowX,
            codeWrap: code ? getComputedStyle(code).overflowWrap : null,
            tableRight: Math.round(tRect.right),
            proseRight: Math.round(pRect.right),
            paneScrollW: r.scrollWidth, paneClientW: r.clientWidth,
            colWidths: cells,
        };
    }""")
    check("md_table_box_scroll_capped",
          wt["display"] == "block" and wt["maxWidth"] == "100%"
          and wt["overflowX"] == "auto",
          str(wt))
    check("md_table_cell_code_breaks",
          wt["codeWrap"] == "anywhere", str(wt["codeWrap"]))
    # the table box must stay INSIDE the reading measure (old behavior:
    # 882px auto table stuck out 170px past the 712px prose column)
    check("md_table_within_measure",
          wt["tableRight"] <= wt["proseRight"] + 1,
          f"table={wt['tableRight']} prose={wt['proseRight']}")
    check("md_table_no_pane_hscroll",
          wt["paneScrollW"] <= wt["paneClientW"] + 1,
          f"scroll={wt['paneScrollW']} client={wt['paneClientW']}")
    # no text column may be a sliver (old behavior: long-CJK column at 73px,
    # ~4 chars per line); with breakable chips the measure is shared
    check("md_table_text_col_not_sliver", wt["colWidths"][2] >= 150,
          str(wt["colWidths"]))
    os.remove(table_path)
    open_file("README.md")

    # --- 0.8.38 task-list inline-flow guards (spec-026; owner screenshot
    # 2026-12-06 "显示的表格形式不对": a checklist rendered as columns).
    # markdown-it-task-lists wraps the WHOLE item — bold, links, text runs
    # — in one <label>; 0.7.23–0.8.37 made that label a flex container, so
    # every inline piece became its own column and bold got crushed to one
    # glyph per line. Plain-text items looked right, which is why README's
    # two plain items and the cursor-only probes never caught it. The
    # fixture carries every inline shape; created here, deleted right
    # after (watcher surfaces it). AIV_SPEC026_SHOTS=<dir> also saves the
    # visual-review screenshots (paper / narrow / glacier).
    task_fixture = "aiv-tasklist.md"
    task_path = os.path.join(PROJECT, task_fixture)
    task_body = ("这一段是待办项的正文,用来把这一行撑到折行以后再折行,"
                 "验证第二行起的文字是否对齐到首行文字的起点。" * 4)
    with open(task_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "# tasklist\n\n"
            "- [ ] 纯文字待办项,里面没有任何格式。\n"
            "- [ ] **粗体标题** 后面跟普通文字,中间有 `inline code` 和一个"
            " [链接一](#one),句尾还有一个[紧贴句号的链接](#two)。\n"
            "- [x] **已完成的项**,带格式 [已完成项里的链接](#done),应当整体变淡。\n"
            "- [ ] 带嵌套清单的项:\n"
            "  - 嵌套第一行\n"
            "  - [ ] 嵌套的待办项,带**粗体**\n"
            "- [ ] **长标题用于折行验证。** " + task_body + "**进度**:收尾说明。\n\n"
            "松散清单(项之间有空行):\n\n"
            "- [ ] 松散项甲,**粗体**文字。\n\n"
            "- [ ] 松散项乙。\n"
        )
    # One probe for every arm (default width / narrow / old-rule mutation):
    # per item, the label's display + each inline piece's rect, so the
    # predicates below read layout, not class names.
    TASK_PROBE = """() => {
      const rect = (n) => {
        let b;
        if (n.nodeType === 3) {
          const g = document.createRange(); g.selectNodeContents(n);
          b = g.getBoundingClientRect();
        } else b = n.getBoundingClientRect();
        return { x: b.left, y: b.top, r: b.right, h: b.height, cy: b.top + b.height / 2 };
      };
      const lines = (n) => {
        const g = document.createRange(); g.selectNodeContents(n);
        return [...g.getClientRects()].filter((b) => b.width > 2)
          .map((b) => ({ x: b.left, y: b.top, r: b.right }));
      };
      const pane = document.querySelector('.rendered.md');
      const items = [...pane.querySelectorAll('li.task-list-item')];
      // left edge of the first heading / paragraph = the text column's
      // left edge (spec-028 B2: top-level checkboxes must start there)
      const refNode = pane.querySelector('h1, h2, p');
      return {
        paneScrollW: pane.scrollWidth, paneClientW: pane.clientWidth,
        headingLeft: refNode ? refNode.getBoundingClientRect().left : null,
        items: items.map((li) => {
          const label = li.querySelector(':scope > label, :scope > p > label');
          const input = label.querySelector('input[type=checkbox]');
          const cs = getComputedStyle(label);
          // content pieces only — the checkbox is reported via boxRight
          const nodes = [...label.childNodes]
            .filter((n) => !(n.nodeType === 3 && n.nodeValue.trim() === '')
                      && n.tagName !== 'INPUT');
          const nested = li.querySelector(':scope > ul, :scope > ol');
          // a plain sibling bullet inside that nested list (text start)
          const plain = nested ? nested.querySelector(':scope > li:not(.task-list-item)') : null;
          let plainX = null;
          if (plain) {
            const g = document.createRange(); g.selectNodeContents(plain);
            const b = g.getClientRects()[0]; plainX = b ? b.left : null;
          }
          return {
            display: cs.display, cursor: cs.cursor,
            inputPE: getComputedStyle(input).pointerEvents,
            lineHeight: parseFloat(cs.lineHeight), fontSize: parseFloat(cs.fontSize),
            liColor: getComputedStyle(li).color,
            boxRight: input.getBoundingClientRect().right,
            boxLeft: input.getBoundingClientRect().left,
            boxTop: input.getBoundingClientRect().top,
            colRight: label.getBoundingClientRect().right,
            kids: nodes.map((n) => ({
              el: n.nodeType !== 3,
              tag: n.tagName ? n.tagName.toLowerCase() : '#text',
              text: n.nodeValue ?? n.textContent,
              color: n.nodeType === 3 ? null : getComputedStyle(n).color,
              lineRights: n.nodeType === 3 ? null
                : [...n.childNodes].filter((c) => c.nodeType === 3)
                    .flatMap(lines).map((l) => l.r),
              ...rect(n) })),
            textTop: nodes.length ? rect(nodes[0]).y : null,
            bodyLines: nodes.length > 1 && nodes[1].nodeType === 3 ? lines(nodes[1]) : null,
            nested: nested ? rect(nested) : null,
            nestedPlainX: plainX,
            // the tick (::after) relative to the box's border corner. Abs
            // offsets count from the PADDING edge, so border + padding first.
            tick: (() => {
              const ics = getComputedStyle(input), a = getComputedStyle(input, '::after');
              const px = (v) => { const n = parseFloat(v); return Number.isFinite(n) ? n : null; };
              return { pos: a.position,
                       x: px(ics.borderLeftWidth) + px(ics.paddingLeft) + px(a.left),
                       y: px(ics.borderTopWidth) + px(ics.paddingTop) + px(a.top) };
            })(),
            inP: !!li.querySelector(':scope > p > label'),
          };
        }),
      };
    }"""
    TASK_NAMES = ("plain", "fmt", "done", "parent", "nested", "long", "looseA", "looseB")

    def task_verdict(p, single_line=True, min_lines=3):
        """Layout predicates over one probe → tagged errors. Each tag is a
        way the old flex rule showed up; a clean page returns []."""
        if len(p["items"]) != len(TASK_NAMES):
            return [f"fixture-shape:{len(p['items'])}"]
        errs = []
        by = dict(zip(TASK_NAMES, p["items"]))
        for name, it in by.items():
            if it["display"] in ("flex", "inline-flex", "grid", "inline-grid"):
                errs.append(f"{name}:label={it['display']}")
            if it["cursor"] != "text" or it["inputPE"] != "none":
                errs.append(f"{name}:affordance")
        fmt = by["fmt"]["kids"]
        if single_line:
            # every inline piece of the formatted item sits on ONE line …
            off = [k["tag"] for k in fmt if abs(k["cy"] - fmt[0]["cy"]) > 6]
            if off:
                errs.append(f"fmt-offline={off}")
            # … and no hard gap where the source has none ("…一个[链接]。")
            i = next((i for i, k in enumerate(fmt)
                      if k["tag"] == "a" and "紧贴" in k["text"]), None)
            if i is None:
                errs.append("fixture-shape:no-tight-link")
            else:
                if fmt[i]["x"] - fmt[i - 1]["r"] > 1.5:
                    errs.append("gap-before-link")
                if fmt[i + 1]["x"] - fmt[i]["r"] > 1.5:
                    errs.append("gap-after-link")
            la = by["looseA"]["kids"]
            if any(abs(k["cy"] - la[0]["cy"]) > 6 for k in la):
                errs.append("looseA-offline")
        # a bold run may legitimately wrap once its line is full; CRUSHED
        # means a line broke while more than a glyph of room was left
        # (the old columns: one glyph per line)
        for name in ("long", "nested", "done"):
            it = by[name]
            for k in it["kids"]:
                if k["tag"] != "strong" or k["h"] <= 1.3 * it["lineHeight"]:
                    continue
                if any(r < it["colRight"] - 1.2 * it["fontSize"] for r in k["lineRights"][:-1]):
                    errs.append(f"{name}:bold-crushed")
        lg, lk = by["long"], by["long"]["kids"]
        if abs(lk[0]["x"] - lg["boxRight"] - 8) > 1:
            errs.append("gap-box-text")
        bl = lg["bodyLines"] or []
        later = [b for b in bl if b["y"] > bl[0]["y"] + 4] if bl else []
        if len(later) + 1 < min_lines:
            errs.append(f"long-item-did-not-wrap:{len(later) + 1}")
        elif any(abs(b["x"] - lk[0]["x"]) > 1 or b["x"] <= lg["boxRight"] for b in later):
            errs.append("wrap-not-hanging")
        par = by["parent"]
        if not par["nested"] or abs(par["nested"]["x"] - par["kids"][0]["x"]) > 1:
            errs.append("nested-list-misaligned")
        # a task item nested among plain bullets lines its TEXT up with
        # theirs (stock -1.4em left it 2px right of the bullets' text)
        if par["nestedPlainX"] is None or abs(par["nestedPlainX"] - by["nested"]["kids"][0]["x"]) > 1:
            errs.append("nested-text-misaligned")
        # every top-level checkbox column starts flush with the text column
        # (0 ± 0.5px). The stock -1.4em pull-back against a 1.6em indent left
        # it 3px right of headings / paragraphs until 0.8.40 (spec-028 B2);
        # the nested item is judged by the two rules above, not this one.
        tops = [it["boxLeft"] for name, it in by.items() if name != "nested"]
        if p["headingLeft"] is None or any(abs(x - p["headingLeft"]) > 0.5 for x in tops):
            errs.append("top-column-misaligned:%s/%s"
                        % (p["headingLeft"], [round(x - (p["headingLeft"] or 0), 2) for x in tops[:2]]))
        # every checkbox sits at the same height on its line, ticked ones
        # included (an in-flow tick gave those a baseline of their own)
        offs = [it["boxTop"] - it["textTop"] for it in by.values()]
        if max(offs) - min(offs) > 0.5:
            errs.append("checkbox-rows-misaligned")
        # the tick keeps the place it has had since 0.7.23: its line box
        # starts 2.5px right of / 0.5px above the box's border corner. (A
        # first attempt reused those border-relative numbers as abs offsets
        # and pushed the tick 1.5px right and down, tip on the bottom edge.)
        tick = by["done"]["tick"]
        if (tick["pos"] != "absolute" or tick["x"] is None or tick["y"] is None
                or abs(tick["x"] - 2.5) > 0.01 or abs(tick["y"] + 0.5) > 0.01):
            errs.append(f"tick-moved:{tick['pos']}/{tick['x']}/{tick['y']}")
        for name in ("looseA", "looseB"):
            if not by[name]["inP"]:
                errs.append(f"{name}:not-loose")
        done = by["done"]
        if done["liColor"] == by["plain"]["liColor"]:
            errs.append("done-not-faded")
        for k in done["kids"]:
            if k["el"] and k["color"] != done["liColor"]:
                errs.append(f"done:{k['tag']}-stays-dark")
        if p["paneScrollW"] > p["paneClientW"] + 1:
            errs.append("pane-hscroll")
        return errs

    time.sleep(1.5)  # watcher surfaces the file in the tree
    open_file(task_fixture)
    task_shots = os.environ.get("AIV_SPEC026_SHOTS")
    if task_shots:
        os.makedirs(task_shots, exist_ok=True)
        page.locator(".rendered.md").screenshot(
            path=os.path.join(task_shots, "tasklist-paper.png"))
    errs = task_verdict(page.evaluate(TASK_PROBE))

    def task_has(*tags):
        return [e for e in errs if any(t in e for t in tags)]

    check("md_task_label_block_flow",
          not task_has("label=", "fixture-shape"), ";".join(errs))
    check("md_task_inline_pieces_one_line",
          not task_has("fmt-offline", "gap-before-link", "gap-after-link"),
          ";".join(errs))
    check("md_task_bold_never_crushed", not task_has("bold-crushed"), ";".join(errs))
    check("md_task_wrap_hangs_under_text",
          not task_has("wrap-not-hanging", "did-not-wrap", "gap-box-text"),
          ";".join(errs))
    check("md_task_nested_list_hangs_under_text",
          not task_has("nested-list-misaligned"), ";".join(errs))
    check("md_task_nested_task_text_matches_bullets",
          not task_has("nested-text-misaligned"), ";".join(errs))
    check("md_task_top_checkbox_column_aligns",
          not task_has("top-column-misaligned"), ";".join(errs))
    check("md_task_checkbox_rows_align",
          not task_has("checkbox-rows-misaligned"), ";".join(errs))
    check("md_task_tick_keeps_its_place", not task_has("tick-moved"), ";".join(errs))
    check("md_task_loose_list_inline_flow",
          not task_has("not-loose", "looseA-offline"), ";".join(errs))
    check("md_task_checked_row_fades_whole", not task_has("done"), ";".join(errs))
    check("md_task_readonly_affordances", not task_has("affordance"), ";".join(errs))

    # narrow window: the text column shrinks, everything keeps wrapping
    # INSIDE it (no column split, no horizontal scroll)
    cdp = page.context.new_cdp_session(page)
    cdp.send("Emulation.setDeviceMetricsOverride",
             {"width": 760, "height": 800, "deviceScaleFactor": 1, "mobile": False})
    time.sleep(0.8)
    if task_shots:
        page.locator(".rendered.md").screenshot(
            path=os.path.join(task_shots, "tasklist-narrow.png"))
    narrow_errs = task_verdict(page.evaluate(TASK_PROBE), single_line=False, min_lines=5)
    cdp.send("Emulation.clearDeviceMetricsOverride")
    time.sleep(0.5)
    check("md_task_narrow_window_wraps_in_column",
          not [e for e in narrow_errs if any(t in e for t in (
              "label=", "bold-crushed", "wrap-not-hanging", "did-not-wrap",
              "nested-list-misaligned", "nested-text-misaligned",
              "top-column-misaligned",
              "checkbox-rows-misaligned", "affordance", "pane-hscroll", "fixture-shape"))],
          ";".join(narrow_errs))

    if task_shots:  # glacier skin too; steady state back to paper
        for theme in ("glacier", "paper"):
            page.click('button[title="Settings"]')
            time.sleep(0.3)
            page.locator(f'input[name="theme"][value="{theme}"]').check()
            time.sleep(0.3)
            page.click('button[title="Settings"]')
            time.sleep(0.3)
            if theme == "glacier":
                page.locator(".rendered.md").screenshot(
                    path=os.path.join(task_shots, "tasklist-glacier.png"))

    # guard self-proof (双臂防永绿): re-inject the 0.7.23–0.8.37 rule and
    # the same predicates MUST go red on every front they are meant to
    # catch; removed again, the page reads clean.
    page.evaluate("""() => {
        const s = document.createElement('style'); s.id = 'aiv-old-task-rule';
        s.textContent = '.rendered.md .task-list-item label{display:flex !important;'
            + 'gap:8px;align-items:baseline;padding-left:0 !important;text-indent:0 !important}'
            + '.rendered.md .task-list-item input[type=checkbox]{margin:3px 3px 3px 4px !important}';
        document.head.appendChild(s); }""")
    old = task_verdict(page.evaluate(TASK_PROBE))
    page.evaluate("() => document.getElementById('aiv-old-task-rule').remove()")
    back = task_verdict(page.evaluate(TASK_PROBE))
    check("md_task_guard_turns_red_on_old_rule",
          all(any(k in e for e in old) for k in
              ("label=", "gap-before-link", "bold-crushed", "wrap-not-hanging"))
          and not back,
          f"old={old} restored={back}")
    os.remove(task_path)
    open_file("README.md")

    # --- spec-021 image lightbox guards (owner 2026-11-15: click an
    # inline md image → zoom popup). Fixture MD created here (watcher
    # surfaces it), deleted right after; reuses assets/picture.png. The
    # linked-image and missing-image rows pin the two non-popup edges.
    lightbox_fixture = "aiv-lightbox.md"
    lightbox_path = os.path.join(PROJECT, lightbox_fixture)
    with open(lightbox_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "# lightbox\n\n"
            "![plain](assets/picture.png)\n\n"
            "[![linked](assets/picture.png)](#anchor)\n\n"
            "![missing](assets/no-such-image.png)\n"
        )
    time.sleep(1.5)  # watcher surfaces the file (+ inline img data-URL swap)
    open_file(lightbox_fixture)

    # cursor affordance BEFORE any popup: plain image zoom-in, linked
    # image keeps the link's pointer (D4: the link wins there)
    cursors = page.evaluate("""() => {
        const imgs = [...document.querySelectorAll('.rendered.md img')];
        return imgs.map(i => getComputedStyle(i).cursor);
    }""")
    check("md_lightbox_cursor_affordance",
          len(cursors) == 3 and cursors[0] == "zoom-in"
          and cursors[1] == "pointer",
          str(cursors))

    # the data-URL swap must have landed before a click means anything
    page.wait_for_function(
        "() => { const i = document.querySelector('.rendered.md img');"
        " return i && i.src.startsWith('data:') && i.naturalWidth > 0; }",
        timeout=8000)
    doc_img_src = page.locator(".rendered.md img").first.get_attribute("src")
    page.locator(".rendered.md img").first.click()
    lb = page.locator(".lightbox")
    lb.wait_for(state="visible", timeout=4000)
    lb_info = page.evaluate("""() => {
        const dlg = document.querySelector('.lightbox');
        const img = dlg.querySelector('img');
        return {
            role: dlg.getAttribute('role'),
            src: img.getAttribute('src'),
            inlineWidth: img.style.width,
            buttons: [...dlg.querySelectorAll('.bar button')].length,
        };
    }""")
    check("md_lightbox_opens_fit",
          lb_info["role"] == "dialog" and lb_info["src"] == doc_img_src
          and lb_info["inlineWidth"] == "" and lb_info["buttons"] == 5,
          str(lb_info))

    # zoom model (shared ImageStage): 100% renders at natural pixel size,
    # + / − move it; toolbar readout shows dimensions
    page.locator(".lightbox .bar button", has_text="100%").click()
    actual_w = page.evaluate(
        "() => Math.round(document.querySelector('.lightbox img')"
        ".getBoundingClientRect().width)")
    natural_w = page.evaluate(
        "() => document.querySelector('.lightbox img').naturalWidth")
    page.locator(".lightbox .bar button", has_text="−").click()
    zoomed_out_w = page.evaluate(
        "() => Math.round(document.querySelector('.lightbox img')"
        ".getBoundingClientRect().width)")
    readout = page.locator(".lightbox .readout").inner_text()
    check("md_lightbox_actual_and_zoom",
          abs(actual_w - natural_w) <= 1 and zoomed_out_w < actual_w
          and "×" in readout,
          f"actual={actual_w} natural={natural_w} out={zoomed_out_w}"
          f" readout={readout!r}")

    # close paths: veil-ring click (LocateDialog contract) + Escape; a
    # reopen after close starts over in fit mode (D8)
    page.mouse.click(10, 10)  # the 24px veil ring around the panel
    time.sleep(0.3)
    closed_by_veil = page.locator(".lightbox").count() == 0
    page.locator(".rendered.md img").first.click()
    lb.wait_for(state="visible", timeout=4000)
    page.keyboard.press("Escape")
    time.sleep(0.3)
    closed_by_esc = page.locator(".lightbox").count() == 0
    reopen_fit = ""
    if closed_by_esc:
        page.locator(".rendered.md img").first.click()
        lb.wait_for(state="visible", timeout=4000)
        reopen_fit = page.evaluate(
            "() => document.querySelector('.lightbox img').style.width")
        page.keyboard.press("Escape")
    check("md_lightbox_close_and_refit",
          closed_by_veil and closed_by_esc and reopen_fit == "",
          f"veil={closed_by_veil} esc={closed_by_esc} reopen={reopen_fit!r}")

    # edges (D4/D5): a linked image follows the link — no popup; a
    # missing image (decode failed, naturalWidth 0) is inert
    page.locator(".rendered.md a img").click()
    time.sleep(0.4)
    linked_no_popup = page.locator(".lightbox").count() == 0
    missing_inert = False
    if linked_no_popup:
        page.wait_for_function(
            "() => [...document.querySelectorAll('.rendered.md img')]"
            ".some(i => (i.alt || '').includes('missing image'))",
            timeout=8000)
        page.locator(".rendered.md img[alt*='missing image']").click()
        time.sleep(0.4)
        missing_inert = page.locator(".lightbox").count() == 0
    check("md_lightbox_edges", linked_no_popup and missing_inert,
          f"linked={linked_no_popup} missing={missing_inert}")

    # 0.8.30 返修轮 (owner 2026-11-16 两报): zoom past the panel used to
    # FREEZE the render (flex-shrink clamped the image back to the stage
    # width while the readout kept counting); the popup itself could not
    # be moved. Guards pin both fixes.
    # (spec-024: button step tightened 1.25 -> 1.15, so 10 clicks -> ~4.05x
    #  on the 480px fixture reliably exceeds the ~1230px stage.)
    page.locator(".rendered.md img").first.click()
    lb.wait_for(state="visible", timeout=4000)
    for _ in range(10):
        page.locator(".lightbox .bar button[aria-label='Zoom in']").click()
        time.sleep(0.12)
    zoom_info = page.evaluate("""() => {
        const dlg = document.querySelector('.lightbox');
        const img = dlg.querySelector('img');
        const stage = img.parentElement;
        return {
            styleW: parseFloat(img.style.width),
            rectW: Math.round(img.getBoundingClientRect().width),
            stageW: Math.round(stage.getBoundingClientRect().width),
        };
    }""")
    # the RENDERED width must track the asked width and exceed the stage
    # (0.8.29 shipped rectW clamped at stageW == the owner's frozen zoom)
    check("md_lightbox_zoom_grows_past_stage",
          zoom_info["rectW"] > zoom_info["stageW"]
          and abs(zoom_info["rectW"] - zoom_info["styleW"]) <= 2,
          str(zoom_info))

    # zoomed image pans by stage drag (owner's "move" reading #2)
    pan_before = page.evaluate(
        "() => { const r = document.querySelector('.lightbox img')"
        ".getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y)]; }")
    sc = page.locator(".lightbox .stage").bounding_box()
    page.mouse.move(sc["x"] + sc["width"] / 2, sc["y"] + sc["height"] / 2)
    page.mouse.down()
    page.mouse.move(sc["x"] + sc["width"] / 2 + 100,
                    sc["y"] + sc["height"] / 2 + 60, steps=8)
    page.mouse.up()
    time.sleep(0.2)
    pan_after = page.evaluate(
        "() => { const r = document.querySelector('.lightbox img')"
        ".getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y)]; }")
    check("md_lightbox_drag_pans",
          pan_after[0] == pan_before[0] + 100 and pan_after[1] == pan_before[1] + 60,
          f"{pan_before} -> {pan_after}")

    # the WINDOW moves by dragging the top bar (owner's reading #1), and
    # a fresh open re-centers it
    page.keyboard.press("Escape")
    time.sleep(0.3)
    page.locator(".rendered.md img").first.click()
    lb.wait_for(state="visible", timeout=4000)
    home = page.evaluate(
        "() => { const d = document.querySelector('.lightbox')"
        ".getBoundingClientRect(); return [Math.round(d.x), Math.round(d.y)]; }")
    bar_box = page.locator(".lightbox .bar").bounding_box()
    page.mouse.move(bar_box["x"] + bar_box["width"] / 2,
                    bar_box["y"] + bar_box["height"] / 2)
    page.mouse.down()
    page.mouse.move(bar_box["x"] + bar_box["width"] / 2 + 120,
                    bar_box["y"] + bar_box["height"] / 2 + 60, steps=8)
    page.mouse.up()
    time.sleep(0.2)
    moved = page.evaluate(
        "() => { const d = document.querySelector('.lightbox')"
        ".getBoundingClientRect(); return [Math.round(d.x), Math.round(d.y)]; }")
    page.keyboard.press("Escape")
    time.sleep(0.3)
    page.locator(".rendered.md img").first.click()
    lb.wait_for(state="visible", timeout=4000)
    time.sleep(0.2)
    recentered = page.evaluate(
        "() => { const d = document.querySelector('.lightbox')"
        ".getBoundingClientRect(); return [Math.round(d.x), Math.round(d.y)]; }")
    page.keyboard.press("Escape")
    time.sleep(0.2)
    check("md_lightbox_window_drag_by_bar",
          moved[0] == home[0] + 120 and moved[1] == home[1] + 60
          and recentered == home,
          f"home={home} moved={moved} recentered={recentered}")
    os.remove(lightbox_path)
    open_file("README.md")

    # D1 refactor identity guard: the image FILE viewer rides the same
    # extracted stage now — 100% must render at natural size there too
    # (logo.svg is 120×40 by fixture construction).
    expand("assets")
    open_file("logo.svg")
    page.locator(".image-viewer .toolbar button", has_text="100%").click()
    file_vw = page.evaluate(
        "() => { const i = document.querySelector('.image-viewer img');"
        " return { w: Math.round(i.getBoundingClientRect().width),"
        " n: i.naturalWidth }; }")
    check("image_file_viewer_actual_size",
          abs(file_vw["w"] - file_vw["n"]) <= 1 and file_vw["n"] == 120,
          str(file_vw))

    # --- spec-024 (owner 2026-12-02 screenshot bug): fitted large image must
    # display its real rendered percentage beside + / -, step from that actual
    # scale (x1.15, never leaping ~50% -> 125% or growing on "-"), track
    # stage resizes live, and only highlight 100% at real 100%. ---
    def _make_png(w, h):
        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
        row = b"\x00" + b"\xdc" * w
        raw = zlib.compress(row * h, level=6)
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
                + chunk(b"IDAT", raw)
                + chunk(b"IEND", b""))

    large_png_name = "aiv-large-zoom.png"
    large_png_path = os.path.join(PROJECT, "assets", large_png_name)
    large_md_name = "aiv-large-zoom.md"
    large_md_path = os.path.join(PROJECT, large_md_name)
    try:
        with open(large_png_path, "wb") as f:
            f.write(_make_png(2320, 1682))
        with open(large_md_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"# Large zoom\n\n![big](assets/{large_png_name})\n")

        tree_row(large_png_name).wait_for(state="visible", timeout=6000)
        open_file(large_png_name)
        page.wait_for_function(
            "() => { const i = document.querySelector('.image-viewer img');"
            " const p = document.querySelector('.image-viewer .zoom-pct');"
            " return i && i.naturalWidth === 2320 && p && p.textContent.trim().endsWith('%'); }",
            timeout=6000)

        def _img_state(sel_root):
            return page.evaluate(f"""() => {{
                const root = document.querySelector({sel_root!r});
                const img = root.querySelector('img');
                const pctEl = root.querySelector('.zoom-pct');
                const btns = [...root.querySelectorAll('button')];
                const fitBtn = btns.find(b => b.textContent.trim() === 'Fit');
                const b100 = btns.find(b => b.textContent.trim() === '100%');
                const bMinus = root.querySelector("button[aria-label='Zoom out']");
                const pctText = pctEl ? pctEl.textContent.trim() : '';
                const pctVal = parseInt(pctText, 10);
                const rect = img.getBoundingClientRect();
                const pctRect = pctEl ? pctEl.getBoundingClientRect() : null;
                const minusRect = bMinus ? bMinus.getBoundingClientRect() : null;
                return {{
                    pctText,
                    pctVal,
                    renderedW: rect.width,
                    naturalW: img.naturalWidth,
                    realPct: Math.round(rect.width / img.naturalWidth * 100),
                    fitActive: !!(fitBtn && fitBtn.classList.contains('active')),
                    b100Active: !!(b100 && b100.classList.contains('active')),
                    pctRightOfMinus: !!(pctRect && minusRect && pctRect.left >= minusRect.right),
                }};
            }}""")

        s_fit = _img_state(".image-viewer")
        page.locator(".image-viewer .toolbar button[aria-label='Zoom in']").click()
        time.sleep(0.15)
        s_plus = _img_state(".image-viewer")
        page.locator(".image-viewer .toolbar button", has_text="Fit").click()
        time.sleep(0.15)
        page.locator(".image-viewer .toolbar button[aria-label='Zoom out']").click()
        time.sleep(0.15)
        s_minus = _img_state(".image-viewer")
        page.locator(".image-viewer .toolbar button", has_text="100%").click()
        time.sleep(0.15)
        s_100 = _img_state(".image-viewer")
        page.locator(".image-viewer .toolbar button[aria-label='Zoom in']").click()
        time.sleep(0.15)
        s_115 = _img_state(".image-viewer")

        expected_plus = round(s_fit["realPct"] * 1.15)
        check("image_file_viewer_fit_scale_and_step",
              s_fit["pctVal"] < 100
              and abs(s_fit["pctVal"] - s_fit["realPct"]) <= 1
              and s_fit["fitActive"] and not s_fit["b100Active"]
              and s_fit["pctRightOfMinus"]
              and s_plus["pctVal"] > s_fit["pctVal"]
              and abs(s_plus["pctVal"] - expected_plus) <= 2
              and s_plus["renderedW"] > s_fit["renderedW"]
              and not s_plus["fitActive"] and not s_plus["b100Active"]
              and s_minus["pctVal"] < s_fit["pctVal"]
              and s_minus["renderedW"] < s_fit["renderedW"]
              and s_100["pctText"] == "100%"
              and abs(s_100["renderedW"] - 2320) <= 2
              and s_100["b100Active"] and not s_100["fitActive"]
              and s_115["pctText"] == "115%"
              and not s_115["b100Active"],
              f"fit={s_fit} plus={s_plus} minus={s_minus} 100={s_100} 115={s_115}")

        # Resize tracking: widen sidebar so the stage shrinks -> fit % updates live
        page.locator(".image-viewer .toolbar button", has_text="Fit").click()
        time.sleep(0.15)
        r_before = _img_state(".image-viewer")
        resizer = page.locator(".sidebar-resizer").bounding_box()
        page.mouse.move(resizer["x"] + resizer["width"] / 2,
                        resizer["y"] + resizer["height"] / 2)
        page.mouse.down()
        page.mouse.move(resizer["x"] + 300, resizer["y"] + resizer["height"] / 2, steps=8)
        page.mouse.up()
        time.sleep(0.25)
        r_after = _img_state(".image-viewer")
        # restore sidebar width back to original
        resizer2 = page.locator(".sidebar-resizer").bounding_box()
        page.mouse.move(resizer2["x"] + resizer2["width"] / 2,
                        resizer2["y"] + resizer2["height"] / 2)
        page.mouse.down()
        page.mouse.move(resizer["x"] + resizer["width"] / 2,
                        resizer["y"] + resizer["height"] / 2, steps=8)
        page.mouse.up()
        time.sleep(0.2)
        check("image_file_viewer_fit_scale_tracks_resize",
              r_after["pctVal"] < r_before["pctVal"]
              and abs(r_after["pctVal"] - r_after["realPct"]) <= 1,
              f"before={r_before} after={r_after}")

        # Shared stage parity in Markdown Lightbox on the same 2320x1682 image
        tree_row(large_md_name).wait_for(state="visible", timeout=6000)
        open_file(large_md_name)
        page.wait_for_function(
            "() => { const i = document.querySelector('.rendered.md img');"
            " return i && i.src.startsWith('data:') && i.naturalWidth === 2320; }",
            timeout=8000)
        page.locator(".rendered.md img").first.click()
        lb.wait_for(state="visible", timeout=4000)
        page.wait_for_function(
            "() => { const p = document.querySelector('.lightbox .zoom-pct');"
            " return p && p.textContent.trim().endsWith('%'); }",
            timeout=4000)
        lb_fit = _img_state(".lightbox")
        page.locator(".lightbox .bar button[aria-label='Zoom in']").click()
        time.sleep(0.15)
        lb_plus = _img_state(".lightbox")
        page.locator(".lightbox .bar button", has_text="Fit").click()
        time.sleep(0.15)
        page.locator(".lightbox .bar button[aria-label='Zoom out']").click()
        time.sleep(0.15)
        lb_minus = _img_state(".lightbox")
        page.keyboard.press("Escape")
        time.sleep(0.2)
        lb_expected_plus = round(lb_fit["realPct"] * 1.15)
        check("md_lightbox_fit_scale_and_step",
              lb_fit["pctVal"] < 100
              and abs(lb_fit["pctVal"] - lb_fit["realPct"]) <= 1
              and lb_fit["fitActive"] and not lb_fit["b100Active"]
              and lb_fit["pctRightOfMinus"]
              and lb_plus["pctVal"] > lb_fit["pctVal"]
              and abs(lb_plus["pctVal"] - lb_expected_plus) <= 2
              and not lb_plus["fitActive"] and not lb_plus["b100Active"]
              and lb_minus["pctVal"] < lb_fit["pctVal"]
              and lb_minus["renderedW"] < lb_fit["renderedW"],
              f"fit={lb_fit} plus={lb_plus} minus={lb_minus}")
    finally:
        for p in (large_png_path, large_md_path):
            if os.path.exists(p):
                os.remove(p)

    open_file("README.md")

    # --- batch closes via tab menu (owner 2026-10-13): left/right/others,
    # pinned tabs protected, anchor survives and takes over activation ---
    while tab_count() > 0:  # deterministic scene: clear, then five known tabs
        page.locator(".file-tab .close").first.click()
        time.sleep(0.12)
    open_file("notes.txt")
    expand("data")
    open_file("sample.csv")
    open_file("server.log")
    open_file("metrics.json")
    open_file("README.md")
    anchor = page.locator(".file-tab", has_text="server.log")
    # pin sample.csv (left of anchor): bulk closes must never touch it
    page.locator(".file-tab", has_text="sample.csv").click(button="right")
    page.locator(".menu button", has_text="Pin Tab").click()
    time.sleep(0.2)
    anchor.click(button="right")  # right-click does NOT activate the anchor
    page.locator(".menu button", has_text="Close to the Left").click()
    time.sleep(0.3)
    names_left = page.locator(".file-tab .name").all_inner_texts()
    check("close_left_drops_unpinned_left",
          "notes.txt" not in names_left
          and all(n in names_left for n in
                  ("sample.csv", "server.log", "metrics.json", "README.md")),
          str(names_left))
    check("close_left_keeps_active",
          page.locator(".file-tab.active .name").inner_text() == "README.md")
    # active tab (README.md) sits right of the anchor: closing the right
    # side must promote the anchor, and the pinned tab must survive again
    anchor.click(button="right")
    page.locator(".menu button", has_text="Close to the Right").click()
    time.sleep(0.3)
    names_right = page.locator(".file-tab .name").all_inner_texts()
    check("close_right_drops_right",
          all(n not in names_right for n in ("metrics.json", "README.md")),
          str(names_right))
    check("close_right_promotes_anchor",
          page.locator(".file-tab.active .name").inner_text() == "server.log")
    check("close_right_keeps_pinned", page.locator(".file-tab .pin").count() == 1)
    # others: rebuild to four tabs, keep only anchor + one pinned
    page.locator(".file-tab", has_text="sample.csv").click(button="right")
    page.locator(".menu button", has_text="Unpin Tab").click()
    time.sleep(0.2)
    open_file("notes.txt")      # nothing pinned now -> tabs accumulate
    open_file("metrics.json")
    page.locator(".file-tab", has_text="sample.csv").click(button="right")
    page.locator(".menu button", has_text="Pin Tab").click()
    time.sleep(0.2)
    anchor.click(button="right")
    page.locator(".menu button", has_text="Close Others").click()
    time.sleep(0.3)
    names_others = page.locator(".file-tab .name").all_inner_texts()
    check("close_others_keeps_anchor_and_pinned",
          set(names_others) == {"server.log", "sample.csv"}, str(names_others))
    check("close_others_promotes_anchor",
          page.locator(".file-tab.active .name").inner_text() == "server.log")
    # dead look when a side holds nothing eligible (only a pinned tab left)
    anchor.click(button="right")
    check("close_left_disabled_when_only_pinned_left",
          page.locator(".menu button", has_text="Close to the Left").is_disabled())
    page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))")  # outside-mousedown closes (capture)
    time.sleep(0.25)

    # --- #1: tab strip auto-reveals active tab ---
    page.evaluate("""() => {
      const bar = document.querySelector('.file-tabs');
      if (bar) bar.scrollLeft = 0;
    }""")
    open_file("README.md")
    time.sleep(0.4)
    vis = page.evaluate("""() => {
      const el = document.querySelector('.file-tab.active');
      if (!el) return false;
      const r = el.getBoundingClientRect();
      const bar = document.querySelector('.file-tabs').getBoundingClientRect();
      return r.right <= bar.right + 1 && r.left >= bar.left - 1;
    }""")
    check("active_tab_scrolled_into_view", bool(vis))

    # --- #9: drag reorder tabs ---
    titles_before = page.locator(".file-tab .name").all_inner_texts()
    if len(titles_before) >= 2:
        a = page.locator(".file-tab").nth(0)
        b = page.locator(".file-tab").nth(1)
        ab = a.bounding_box(); bb = b.bounding_box()
        # aim at the RIGHT half of tab[1]: drop-after semantics swap them
        tx = bb["x"] + bb["width"] * 0.75
        page.mouse.move(ab["x"] + 20, ab["y"] + ab["height"] / 2)
        page.mouse.down()
        for i in range(1, 11):
            page.mouse.move(ab["x"] + 20 + (tx - ab["x"] - 20) * i / 10, ab["y"] + ab["height"] / 2, steps=1)
            time.sleep(0.02)
        page.mouse.up()
        time.sleep(0.3)
        titles_after = page.locator(".file-tab .name").all_inner_texts()
        check("tab_drag_reorder", titles_before != titles_after, f"{titles_before} -> {titles_after}")
    else:
        check("tab_drag_reorder", False, "not enough tabs")

    # --- #4: font size setting applies ---
    page.click('button[title="Settings"]')
    time.sleep(0.3)
    before = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--viewer-font-size')")
    page.locator('button[aria-label="Larger font"]').click()
    time.sleep(0.2)
    after = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--viewer-font-size')")
    page.click('button[title="Settings"]')
    check("font_size_setting", before.strip() != after.strip(), f"{before} -> {after}")

    # --- #7: theme pack (owner 2026-10-14) — paper/glacier switch LIVE ---
    # Both are light skins (system/dark/light retired; default = paper by
    # owner's order, overriding the pack JSON's glacier default). The
    # switch must apply instantly (pure CSS repaint) AND leave the session
    # untouched: same open tabs, same active file (spec §二 no-reset).
    open_file("README.md")
    tabs_before_theme = page.locator(".file-tab .name").all_inner_texts()
    active_before_theme = page.locator(".file-tab.active .name").inner_text()
    page.click('button[title="Settings"]')
    time.sleep(0.3)
    page.locator('input[name="theme"][value="paper"]').check()
    time.sleep(0.3)
    page.click('button[title="Settings"]')
    bg_paper = page.evaluate("() => getComputedStyle(document.querySelector('.viewer')).backgroundColor")
    check("theme_paper_viewer", bg_paper in ("rgb(255, 252, 245)", "#fffcf5"), bg_paper)
    band_paper = page.evaluate("() => getComputedStyle(document.querySelector('.project-tabs')).backgroundColor")
    check("theme_paper_band", band_paper in ("rgb(242, 233, 218)", "#f2e9da"), band_paper)
    check("theme_switch_keeps_session",
          page.locator(".file-tab .name").all_inner_texts() == tabs_before_theme
          and page.locator(".file-tab.active .name").inner_text() == active_before_theme,
          f"tabs={page.locator('.file-tab .name').all_inner_texts()}")
    page.click('button[title="Settings"]')
    time.sleep(0.2)
    page.locator('input[name="theme"][value="glacier"]').check()
    time.sleep(0.3)
    page.click('button[title="Settings"]')
    bg_glacier = page.evaluate("() => getComputedStyle(document.querySelector('.viewer')).backgroundColor")
    check("theme_glacier_viewer", bg_glacier in ("rgb(253, 253, 254)", "#fdfdfe"), bg_glacier)
    # steady state = product default (paper, owner 2026-10-14 order) so the
    # next suite run boots on the same skin a fresh user gets
    page.click('button[title="Settings"]')
    time.sleep(0.2)
    page.locator('input[name="theme"][value="paper"]').check()
    time.sleep(0.3)
    page.click('button[title="Settings"]')

    # --- spec-016: language switch (English default; live flip + persist) ---
    # Locale-independent selectors from here on (.header-icon.settings keeps
    # its class through the switch); steady state = English at the end.
    page.click(".header-icon.settings")
    time.sleep(0.3)
    page.locator('input[name="language"][value="zh"]').check()
    time.sleep(0.5)
    header_zh = page.locator(".header-tab").first.inner_text()
    check("language_header_flips_to_zh", "文件" in header_zh, header_zh)
    page.click(".header-icon.settings")  # back to Files — the tree must be visible
    time.sleep(0.4)
    row = page.locator('.row[title="README.md"]')
    row.click(button="right")
    time.sleep(0.4)
    labels_zh = page.locator(".menu .menu-item").all_inner_texts()
    check("language_menu_flips_to_zh",
          any("在记事本中编辑" in x for x in labels_zh)
          and any("在资源管理器中显示" in x for x in labels_zh),
          str(labels_zh))
    # close via the app's own path (0.8.10 lesson: never click fixed coords)
    page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', {bubbles: true}))")
    time.sleep(0.2)
    # persistence: the debounced state file must carry locale zh
    time.sleep(1.5)
    with open(STATE, encoding="utf-8") as f:
        locale_saved = json.load(f).get("settings", {}).get("locale")
    check("language_persists_to_state_zh", locale_saved == "zh", str(locale_saved))
    # switch back to English (product default steady state)
    page.click(".header-icon.settings")
    time.sleep(0.3)
    page.locator('input[name="language"][value="en"]').check()
    time.sleep(0.5)
    header_en = page.locator(".header-tab").first.inner_text()
    check("language_switch_back_to_en", "Files" in header_en, header_en)
    page.click(".header-icon.settings")

    # --- spec-017: locate by path (owner 2026-10-31). Ctrl+L dialog;
    # relative + absolute inputs; file/folder/root targets; error paths.
    # English steady state restored above, so toast wording is en. ---
    press("l")
    time.sleep(0.4)
    focus_ok = page.evaluate(
        "() => document.activeElement === document.querySelector('[data-locate-input]')")
    check("locate_dialog_ctrl_l_opens",
          page.locator(".locate-dialog").count() == 1 and focus_ok,
          f"dialog={page.locator('.locate-dialog').count()} focus={focus_ok}")
    # 铁律 §2.3-6: computed-style assertions — the field must be a real
    # input surface, not a bare text node (0.8.15 lesson).
    locate_chrome = page.evaluate("""() => {
        const el = document.querySelector('[data-locate-input]');
        const cs = getComputedStyle(el);
        const btn = document.querySelector('.locate-dialog .card-actions button.primary');
        const bs = btn ? getComputedStyle(btn) : null;
        return { border: cs.borderTopWidth, bg: cs.backgroundColor,
                 pad: cs.paddingTop,
                 btnBorder: bs ? bs.borderTopWidth : 'none',
                 btnBg: bs ? bs.backgroundColor : 'none' };
    }""")
    check("locate_dialog_chrome",
          locate_chrome["border"] not in ("", "0px")
          and locate_chrome["bg"] not in ("rgba(0, 0, 0, 0)", "transparent")
          and locate_chrome["btnBorder"] not in ("", "0px", "none"),
          str(locate_chrome))
    # 0.8.18 icon alignment (owner 2026-10-31 "三个图标的高度根本就没有对齐"):
    # header icon BUTTONS must be one height and their svgs one center —
    # the inline-block descender gap on .refresh .glyph used to inflate its
    # button 3.5px and lift the icon (geometry truth, lessons L45 family).
    icon_geo = page.evaluate("""() => {
        const rows = [...document.querySelectorAll('.sidebar-header .header-icon')].map(b => {
            const br = b.getBoundingClientRect();
            const s = b.querySelector('svg');
            const sr = s ? s.getBoundingClientRect() : null;
            return { h: br.height, c: sr ? sr.top + sr.height / 2 : null };
        });
        const hs = rows.map(r => r.h), cs = rows.filter(r => r.c !== null).map(r => r.c);
        return { hs, cs, hSpread: Math.max(...hs) - Math.min(...hs),
                 cSpread: cs.length ? Math.max(...cs) - Math.min(...cs) : -1 };
    }""")
    check("header_icons_aligned",
          icon_geo["hSpread"] < 1 and icon_geo["cSpread"] < 1 and len(icon_geo["hs"]) == 3,
          str(icon_geo))
    page.keyboard.press("Escape")
    time.sleep(0.3)
    check("locate_dialog_esc_closes",
          page.locator(".locate-dialog").count() == 0,
          "dialog still open after Esc")

    # relative path with WRONG CASE against the active project → file
    # opens (single-click semantics), tree row revealed + selected.
    # Collapse src first: earlier suites left it expanded, and a pre-
    # expanded parent would make the "locate expanded it" half vacuous.
    if page.locator('.row[title="src"]').first.get_attribute("aria-expanded") == "true":
        page.locator('.row[title="src"]').first.click()
        time.sleep(0.4)
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("SRC/Main.Py")
    page.keyboard.press("Enter")
    located_file = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".file-tab.active .name").count() and \
           page.locator(".file-tab.active .name").inner_text() == "main.py":
            located_file = True
            break
    time.sleep(0.4)
    row_file = page.locator('.row[title="src/main.py"]')
    row_src = page.locator('.row[title="src"]')
    check("locate_relative_file_opens",
          located_file and row_file.count() == 1
          and "selected" in (row_file.first.get_attribute("class") or "")
          and row_src.first.get_attribute("aria-expanded") == "true",
          f"tab={located_file} row={row_file.count()}")

    # absolute path, QUOTED (our own Copy Absolute Path format) with
    # forward slashes, into the OTHER project → switches + opens.
    away_file = f'"{AWAY_B.replace(os.sep, "/")}/sub/seed.txt"'
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill(away_file)
    page.keyboard.press("Enter")
    switched = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".project-tabs .tab.active .tab-name").count() and \
           page.locator(".project-tabs .tab.active .tab-name").inner_text() == "aiv-p3-away":
            switched = True
            break
    time.sleep(0.5)
    away_tab = page.locator(".file-tab.active .name").count() and \
        page.locator(".file-tab.active .name").inner_text()
    check("locate_absolute_crosses_project",
          switched and away_tab == "seed.txt",
          f"switched={switched} tab={away_tab}")

    # folder target (absolute, wrong case) → row highlighted + expanded.
    # Switch HOME first (the previous guard left the away project active,
    # whose tree has no src/), then collapse src so the locate's expansion
    # is provably its own work.
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.6)
    if page.locator('.row[title="src"]').first.get_attribute("aria-expanded") == "true":
        page.locator('.row[title="src"]').first.click()
        time.sleep(0.4)
    src_dir = os.path.join(os.path.abspath(PROJECT), "SRC")
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill(src_dir)
    page.keyboard.press("Enter")
    back_home = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".project-tabs .tab.active .tab-name").count() and \
           page.locator(".project-tabs .tab.active .tab-name").inner_text() == "AIV-TestProject":
            back_home = True
            break
    time.sleep(0.6)
    src_row = page.locator('.row[title="src"]')
    check("locate_folder_reveals_highlighted_expanded",
          back_home and src_row.count() == 1
          and src_row.first.get_attribute("aria-expanded") == "true"
          and "selected" in (src_row.first.get_attribute("class") or ""),
          f"back={back_home} expanded={src_row.first.get_attribute('aria-expanded')}")

    # nonexistent path → error toast, no tab added, no dialog left open.
    tabs_before_locate = tab_count()
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill(os.path.join(AWAY_B, "sub", "nope.md"))
    page.keyboard.press("Enter")
    toast_text = ""
    for _ in range(30):
        time.sleep(0.15)
        if page.locator(".toast").count():
            toast_text = page.locator(".toast").inner_text()
            break
    check("locate_not_found_toasts",
          "Path not found" in toast_text and tab_count() == tabs_before_locate
          and page.locator(".locate-dialog").count() == 0,
          f"toast={toast_text!r} tabs={tab_count()}>{tabs_before_locate}")

    # 0.8.25 (owner 2026-11-08): a path that EXISTS on disk but whose folder
    # is NOT among the open projects must toast the missing step by name
    # ("open its folder first" + the button), not a bare "not inside any
    # project"; a path that exists NOWHERE stays plain not-found (pointing
    # the user to open a folder for a typo would be a wrong errand).
    out_dir = os.path.join(os.environ["TEMP"], "aiv-locate-out")
    os.makedirs(out_dir, exist_ok=True)
    outside_file = os.path.join(out_dir, "marker.txt")
    with open(outside_file, "w", encoding="utf-8") as f:
        f.write("x")
    dismiss_toast()
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill(outside_file)
    page.keyboard.press("Enter")
    outside_toast = ""
    for _ in range(30):
        time.sleep(0.15)
        if page.locator(".toast").count():
            outside_toast = page.locator(".toast").first.inner_text()
            break
    check("locate_outside_existing_names_the_step",
          "not open in the app yet" in outside_toast
          and "Add project" in outside_toast and "marker.txt" in outside_toast,
          f"toast={outside_toast!r}")
    dismiss_toast()
    press("l")
    time.sleep(0.3)
    # Missing FOLDER (parent doesn't exist either) → plain not-found: the
    # actionable "open its folder" wording would send the user to open a
    # folder that isn't there. A typo'd FILENAME inside an EXISTING but
    # unopened folder keeps the actionable wording by design — the folder
    # being unopened is the first true obstacle; the exact file check
    # reports after it's opened.
    page.locator("[data-locate-input]").fill(
        os.path.join(out_dir, "ghost-dir", "nope.md"))
    page.keyboard.press("Enter")
    nowhere_toast = ""
    for _ in range(30):
        time.sleep(0.15)
        if page.locator(".toast").count():
            nowhere_toast = page.locator(".toast").first.inner_text()
            break
    check("locate_outside_missing_folder_is_plain_not_found",
          "Path not found" in nowhere_toast
          and "not open in the app yet" not in nowhere_toast,
          f"toast={nowhere_toast!r}")
    dismiss_toast()

    # hidden system folder → pointer toast (never a silent no-scroll).
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill(os.path.join(AWAY_B, "node_modules"))
    page.keyboard.press("Enter")
    hidden_toast = ""
    for _ in range(30):
        time.sleep(0.15)
        if page.locator(".toast").count():
            hidden_toast = page.locator(".toast").inner_text()
            break
    check("locate_hidden_system_toasts",
          "system folder" in hidden_toast, f"toast={hidden_toast!r}")

    # project ROOT itself (quoted, trailing separator) → just switches.
    tabs_at_root = tab_count()
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill(f'"{AWAY_B}\\')
    page.keyboard.press("Enter")
    root_switch = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".project-tabs .tab.active .tab-name").count() and \
           page.locator(".project-tabs .tab.active .tab-name").inner_text() == "aiv-p3-away":
            root_switch = True
            break
    check("locate_root_only_switches",
          root_switch and tab_count() == tabs_at_root,
          f"switched={root_switch} tabs={tab_count()}>{tabs_at_root}")
    # leave the world as the next section expects it (away section writes
    # into AWAY_B and switches there itself)
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.5)

    # --- 0.8.28 name-search guards (owner 2026-11-10 报障: typing bare
    # `client-runtime-delivery-closeout.md` found NOTHING until a whole
    # docs/specs/designs/... path was typed — the dialog only ever walked
    # inputs as PATHS from the project root; V1.5 §148 "Quick Open /
    # 按文件名搜索项目文件" was never implemented). Now a relative input
    # that fails to resolve as a path becomes a name search over the
    # ACTIVE project: one hit jumps, many hits list in the dialog.
    closeout_rel = "docs/specs/designs/client-runtime-delivery-closeout.md"
    os.makedirs(os.path.join(PROJECT, "docs", "specs", "designs"), exist_ok=True)
    with open(os.path.join(PROJECT, closeout_rel), "w", encoding="utf-8") as f:
        f.write("# Client Runtime Delivery Closeout\n\nname-search fixture (0.8.28)\n")
    for d in ("search-a", "search-b"):
        os.makedirs(os.path.join(PROJECT, d), exist_ok=True)
        with open(os.path.join(PROJECT, d, "dup-target.md"), "w", encoding="utf-8") as f:
            f.write(f"# dup target in {d}\n")
    # let the watcher refresh any already-loaded parent level (the search
    # walks the live disk, but the reveal rides the tree's shared cache)
    time.sleep(1.5)

    def active_tab_is(name, timeout_s=6):
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if page.locator(".file-tab.active .name").count() and \
               page.locator(".file-tab.active .name").inner_text() == name:
                time.sleep(0.35)
                return True
            time.sleep(0.15)
        return False

    def wait_results(n, timeout_s=6):
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if page.locator("[data-locate-results] .result-row").count() == n:
                time.sleep(0.25)
                return True
            time.sleep(0.15)
        return False

    def row_selected(rel):
        r = page.locator(f'.row[title="{rel}"]')
        return r.count() == 1 and "selected" in (r.first.get_attribute("class") or "")

    # ① the owner's exact repro: bare unique filename, file nested deep.
    # Enter through the HEADER MAGNIFIER BUTTON (owner's real entry — the
    # rest of this block uses Ctrl+L only as shorthand).
    page.locator("[data-locate-button]").click()
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("client-runtime-delivery-closeout.md")
    page.keyboard.press("Enter")
    jump_ok = active_tab_is("client-runtime-delivery-closeout.md")
    check("locate_name_search_unique_jumps",
          jump_ok and row_selected(closeout_rel)
          and page.locator(".locate-dialog").count() == 0,
          f"tab={jump_ok} sel={row_selected(closeout_rel)}")

    # ② a partial name (substring, no extension) is enough
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("delivery-closeout")
    page.keyboard.press("Enter")
    check("locate_name_search_partial_jumps",
          active_tab_is("client-runtime-delivery-closeout.md"),
          "partial name did not jump")

    # ③ a path FRAGMENT (suffix at a segment boundary) finds the file
    # even though it does not resolve as a path from the project root
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("specs/designs/client-runtime-delivery-closeout.md")
    page.keyboard.press("Enter")
    check("locate_name_search_suffix_path_jumps",
          active_tab_is("client-runtime-delivery-closeout.md"),
          "suffix path did not jump")

    # ④ an ambiguous name keeps the dialog OPEN with a ranked list
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("dup-target.md")
    page.keyboard.press("Enter")
    listed = wait_results(2)
    first_rel = page.locator("[data-locate-results] .result-row").first.get_attribute("data-locate-result")
    check("locate_name_search_ambiguous_lists",
          listed and page.locator("[data-locate-results]").count() == 1
          and first_rel == "search-a/dup-target.md"
          and page.locator(".locate-dialog").count() == 1,
          f"listed={listed} first={first_rel!r}")

    # ⑤ Enter on the UNCHANGED input picks the highlighted (first) row
    page.keyboard.press("Enter")
    check("locate_name_search_enter_picks_highlighted",
          active_tab_is("dup-target.md") and row_selected("search-a/dup-target.md")
          and page.locator(".locate-dialog").count() == 0,
          f"sel={row_selected('search-a/dup-target.md')}")

    # ⑥ clicking the SECOND row goes to the other duplicate
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("dup-target.md")
    page.keyboard.press("Enter")
    if wait_results(2):
        page.locator('[data-locate-result="search-b/dup-target.md"]').click()
    check("locate_name_search_click_second_row",
          active_tab_is("dup-target.md") and row_selected("search-b/dup-target.md")
          and page.locator(".locate-dialog").count() == 0,
          f"sel={row_selected('search-b/dup-target.md')}")

    # ⑦ computed style (铁律 §2.3-6): the list is a capped scrollable
    # picker inside the dialog, no horizontal spill, and the highlighted
    # row actually paints the accent chip.
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("dup-target.md")
    page.keyboard.press("Enter")
    wait_results(2)
    res_style = page.evaluate("""() => {
        const list = document.querySelector('.results-list');
        const row = document.querySelector('.result-row.active');
        if (!list || !row) return { present: false };
        const r = row.getBoundingClientRect();
        const d = document.querySelector('.locate-dialog').getBoundingClientRect();
        return { present: true,
                 maxH: getComputedStyle(list).maxHeight,
                 oy: getComputedStyle(list).overflowY,
                 rowBg: getComputedStyle(row).backgroundColor,
                 inside: r.right <= d.right + 1 && r.left >= d.left - 1,
                 noHscroll: list.scrollWidth <= list.clientWidth + 1 };
    }""")
    check("locate_results_style",
          res_style.get("present") and res_style["maxH"] not in ("", "none")
          and res_style["oy"] == "auto"
          and res_style["rowBg"] not in ("", "rgba(0, 0, 0, 0)", "transparent")
          and res_style["inside"] and res_style["noHscroll"],
          str(res_style))

    # vision-model pass artifacts (铁律): the picker under both skins
    shots = os.path.join(os.environ["TEMP"], "aiv-0.8.28-shots")
    os.makedirs(shots, exist_ok=True)
    page.screenshot(path=os.path.join(shots, "paper.png"))
    page.keyboard.press("Escape")
    time.sleep(0.3)
    page.click('button[title="Settings"]')
    time.sleep(0.3)
    page.locator('input[name="theme"][value="glacier"]').check()
    time.sleep(0.3)
    page.click('button[title="Settings"]')
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("dup-target.md")
    page.keyboard.press("Enter")
    wait_results(2)
    page.screenshot(path=os.path.join(shots, "glacier.png"))
    page.keyboard.press("Escape")
    time.sleep(0.3)
    # steady state back to the product default skin
    page.click('button[title="Settings"]')
    time.sleep(0.3)
    page.locator('input[name="theme"][value="paper"]').check()
    time.sleep(0.3)
    page.click('button[title="Settings"]')

    # ⑧ zero hits → the search-scoped toast names what was searched and
    # the dialog closes (tab line untouched)
    dismiss_toast()
    tabs_before_search = tab_count()
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("zzz-no-such-aiv-name.md")
    page.keyboard.press("Enter")
    no_match_toast = ""
    for _ in range(30):
        time.sleep(0.15)
        if page.locator(".toast").count():
            no_match_toast = page.locator(".toast").inner_text()
            break
    check("locate_name_search_no_match_toasts",
          "No matching file" in no_match_toast
          and page.locator(".locate-dialog").count() == 0
          and tab_count() == tabs_before_search,
          f"toast={no_match_toast!r} tabs={tab_count()}>{tabs_before_search}")
    dismiss_toast()

    # --- 0.8.31 cross-project search guards (owner 2026-11-16 报障:
    # `docs/skills/wrap.md` existed — but only in CodeAudit while
    # QuantTrading was the active tab; the search never left the active
    # project and the zero-hit toast never said WHICH project had been
    # searched). Zero hits in the ACTIVE tab now sweeps the OTHER open
    # tabs (tab order, same visibility rules), and the sweep shows
    # itself: a "Searching…" line runs in the dialog from submit to
    # outcome (§六 D20). ---
    with open(os.path.join(AWAY_B, "sub", "aiv-cross-unique.md"), "w",
              encoding="utf-8") as f:
        f.write("# cross-project unique target (0.8.31)\n")
    for d in ("cross-x", "cross-y"):
        os.makedirs(os.path.join(AWAY_B, d), exist_ok=True)
        with open(os.path.join(AWAY_B, d, "aiv-cross-dup.md"), "w",
                  encoding="utf-8") as f:
            f.write(f"# cross dup in {d} (0.8.31)\n")
    # a DEEP chain: landing on it walks many levels one IPC at a time,
    # which keeps the "Searching…" line up long enough to screenshot it
    # (§2.3-6 visual pass for the D20 feedback row). 20 levels — 10 proved
    # too short: the flight ended before the screenshot fired.
    deep_dir = os.path.join(AWAY_B, *[f"deep{i}" for i in range(20)])
    os.makedirs(deep_dir, exist_ok=True)
    with open(os.path.join(deep_dir, "aiv-deep-needle-0831.md"), "w",
              encoding="utf-8") as f:
        f.write("# deep target for the searching-line shot (0.8.31)\n")
    time.sleep(1.5)  # let the watcher settle the new files

    def away_project_active(timeout_s=6):
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if page.locator(".project-tabs .tab.active .tab-name").count() and \
               page.locator(".project-tabs .tab.active .tab-name").inner_text() == "aiv-p3-away":
                return True
            time.sleep(0.15)
        return False

    # ⑨ the owner's scenario shape: a name that lives ONLY in the other
    # open project → Enter switches the project tab and opens the file
    # there; the "Searching…" feedback line is visible while it runs.
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("aiv-cross-unique.md")
    page.keyboard.press("Enter")
    saw_searching = True
    try:
        page.locator("[data-locate-searching]").wait_for(
            state="visible", timeout=3000)
    except Exception:
        saw_searching = False
    jump_cross = active_tab_is("aiv-cross-unique.md")
    time.sleep(0.4)
    row_cross = page.locator('.row[title="sub/aiv-cross-unique.md"]')
    away_now = away_project_active(1)
    check("locate_cross_project_unique_switches",
          jump_cross and saw_searching and away_now
          and page.locator(".locate-dialog").count() == 0
          and row_cross.count() == 1
          and "selected" in (row_cross.first.get_attribute("class") or ""),
          f"jump={jump_cross} searching={saw_searching} "
          f"away={away_now} row={row_cross.count()}")

    # ⑩ several hits in the other project → the list stays up, every row
    # NAMES the project it lives in, and picking a row lands there.
    # (⑨ just landed IN away, so first make AIV-TestProject active again —
    # the cross list only appears for hits outside the ACTIVE tab.)
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.5)
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("aiv-cross-dup.md")
    page.keyboard.press("Enter")
    listed_cross = wait_results(2)
    page.screenshot(path=os.path.join(shots, "locate-cross-paper.png"))
    row_y = page.locator('[data-locate-result="cross-y/aiv-cross-dup.md"]')
    names_project = row_y.count() == 1 and "aiv-p3-away" in row_y.first.inner_text()
    row_y.first.click()
    picked_cross = active_tab_is("aiv-cross-dup.md")
    check("locate_cross_project_list_names_project",
          listed_cross and names_project and picked_cross
          and away_project_active(1)
          and page.locator(".locate-dialog").count() == 0,
          f"listed={listed_cross} named={names_project} "
          f"picked={picked_cross}")

    # ⑩b the same cross list on glacier + the D20 "Searching…" line
    # captured mid-flight (theme round-trip mirrors the 0.8.28 pattern).
    # ⑩ landed IN away — switch back first so the list is the CROSS one
    # (in-project lists carry no project label by design, and the first
    # glacier pass shot exactly that wrong state).
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.5)
    page.click('button[title="Settings"]')
    time.sleep(0.3)
    page.locator('input[name="theme"][value="glacier"]').check()
    time.sleep(0.3)
    page.click('button[title="Settings"]')
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("aiv-cross-dup.md")
    page.keyboard.press("Enter")
    wait_results(2)
    page.screenshot(path=os.path.join(shots, "locate-cross-glacier.png"))
    page.keyboard.press("Escape")
    time.sleep(0.3)
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("aiv-deep-needle-0831.md")
    page.keyboard.press("Enter")
    saw_searching_deep = True
    try:
        page.locator("[data-locate-searching]").wait_for(
            state="visible", timeout=3000)
    except Exception:
        saw_searching_deep = False
    page.screenshot(path=os.path.join(shots, "locate-searching-glacier.png"))
    deep_jump = active_tab_is("aiv-deep-needle-0831.md")
    check("locate_searching_feedback_deep_jump",
          saw_searching_deep and deep_jump
          and page.locator(".locate-dialog").count() == 0,
          f"searching={saw_searching_deep} jump={deep_jump}")
    # steady state back to the product default skin
    page.click('button[title="Settings"]')
    time.sleep(0.3)
    page.locator('input[name="theme"][value="paper"]').check()
    time.sleep(0.3)
    page.click('button[title="Settings"]')

    # ⑪ nothing anywhere → the toast names the true scope: EVERY open
    # project was searched (the old text said "this project" without
    # saying which — the owner couldn't tell he'd searched the wrong
    # tab).
    dismiss_toast()
    press("l")
    time.sleep(0.3)
    page.locator("[data-locate-input]").fill("zzz-no-such-in-any-tab.md")
    page.keyboard.press("Enter")
    any_open_toast = ""
    for _ in range(30):
        time.sleep(0.15)
        if page.locator(".toast").count():
            any_open_toast = page.locator(".toast").inner_text()
            break
    check("locate_no_match_names_all_open_projects",
          "any open project" in any_open_toast
          and page.locator(".locate-dialog").count() == 0,
          f"toast={any_open_toast!r}")
    dismiss_toast()

    # back to the main project for the fixture-out + later sections
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.5)

    # fixture out — the tree and search surface go back to the checked-in
    # state for every later section
    os.remove(os.path.join(PROJECT, closeout_rel))
    shutil.rmtree(os.path.join(PROJECT, "search-a"), ignore_errors=True)
    shutil.rmtree(os.path.join(PROJECT, "search-b"), ignore_errors=True)
    os.remove(os.path.join(AWAY_B, "sub", "aiv-cross-unique.md"))
    shutil.rmtree(os.path.join(AWAY_B, "cross-x"), ignore_errors=True)
    shutil.rmtree(os.path.join(AWAY_B, "cross-y"), ignore_errors=True)
    shutil.rmtree(os.path.join(AWAY_B, "deep0"), ignore_errors=True)
    time.sleep(0.5)
    open_file("README.md")

    # --- #2: active tab has accent styling ---
    open_file("README.md")
    styled = page.evaluate("""() => {
      const el = document.querySelector('.file-tab.active');
      return el && getComputedStyle(el, '::after').content !== 'none';
    }""")
    check("active_tab_accent", bool(styled))

    # --- SPEC-INFRA-003: unified viewer toolbar (font + find) + centered MD ---
    check("md_toolbar_present", page.locator(".markdown-viewer .vtb").count() == 1)
    before = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--viewer-font-size')")
    page.locator('.markdown-viewer .vtb button[aria-label="Larger text"]').click()
    time.sleep(0.2)
    after = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--viewer-font-size')")
    check("toolbar_font_grows", before.strip() != after.strip(), f"{before} -> {after}")
    page.locator('.markdown-viewer .vtb button[aria-label="Smaller text"]').click()
    time.sleep(0.2)

    word = page.evaluate(r"""() => {
      const words = (document.querySelector('.markdown-viewer .rendered').innerText || '')
        .split(/\s+/).filter(w => w.length >= 5);
      return words[0] || '';
    }""")
    md_find = page.evaluate(r"""async (w) => {
      const inp = document.querySelector('.markdown-viewer .vtb .search');
      const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
      set.call(inp, w);
      inp.dispatchEvent(new Event('input', { bubbles: true }));
      await new Promise(r => setTimeout(r, 250));
      const labels = [...document.querySelectorAll('.markdown-viewer .vtb .tb-label')]
        .map(e => e.textContent.trim());
      inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
      await new Promise(r => setTimeout(r, 250));
      return { labels, sel: (document.getSelection() || '').toString() };
    }""", word)
    check("md_find_counts_and_jumps",
          any("/" in t for t in md_find["labels"]) and md_find["sel"] == word,
          f"word={word!r} labels={md_find['labels']} sel={md_find['sel']!r}")

    # owner 2026-10-10: toolbars must sit at the SAME height in every viewer
    # (the old .code-host/.host/.source-host 8px paddings pushed code/json
    # toolbars down — MD's was flush). Measure MD's BEFORE switching away
    # (inactive viewers unmount), then compare against the code viewer's.
    md_tb = page.evaluate(r"""() => {
      const el = document.querySelector('.markdown-viewer .vtb');
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return { y: Math.round(r.y), h: Math.round(r.height) };
    }""")
    open_file("main.py")
    check("code_toolbar_present", page.locator(".code-viewer .vtb").count() == 1)
    code_tb = page.evaluate(r"""() => {
      const el = document.querySelector('.code-viewer .vtb');
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return { y: Math.round(r.y), h: Math.round(r.height) };
    }""")
    check("toolbar_aligned_md_vs_code",
          md_tb and code_tb and abs(md_tb["y"] - code_tb["y"]) <= 1
          and abs(md_tb["h"] - code_tb["h"]) <= 1,
          f"md={md_tb} code={code_tb}")
    # --- 0.8.26 CJK mono font guard (owner 2026-11-10 报障 "TXT 中文特别
    # 浅"): the mono stack used to end at bare `monospace` — no CJK glyphs,
    # so Chinese fell to the system fallback (SimSun hairlines at 13px =
    # faint gray next to ClearType-black Latin). The cure rides --font-mono
    # (one token feeds CodeViewer/diff/Git panel/MD code blocks), so
    # guarding the computed stack on the open code viewer guards it
    # everywhere. YaHei must sit AFTER Consolas: Latin keeps its monospace,
    # only the CJK glyphs switch fonts.
    mono_stack = page.evaluate(
        "() => getComputedStyle(document.querySelector('.cm-scroller')).fontFamily")
    check("mono_stack_carries_cjk_font",
          "Microsoft YaHei" in mono_stack
          and "Consolas" in mono_stack
          and mono_stack.index("Consolas") < mono_stack.index("Microsoft YaHei"),
          mono_stack)
    code_find = page.evaluate(r"""async () => {
      const inp = document.querySelector('.code-viewer .vtb .search');
      const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
      set.call(inp, 'Entry');
      inp.dispatchEvent(new Event('input', { bubbles: true }));
      await new Promise(r => setTimeout(r, 300));
      const labels = [...document.querySelectorAll('.code-viewer .vtb .tb-label')]
        .map(e => e.textContent.trim());
      return labels;
    }""")
    check("code_find_counts", any("/" in t for t in code_find), str(code_find))

    # --- gutter alignment across LIVE font changes (owner 2026-10-11
    # screenshot: line numbers drifted off the text). CodeMirror cannot see
    # the CSS-variable font change on :root, so its cached heights went
    # stale (probe: 13->20px = -168px by line 31; first scroll healed it).
    # requestMeasure on every knob turn must keep the gutter on the lines
    # with NO scroll, and the gutter font must follow the content scale.
    gutter_gauge = """() => {
      const lines = [...document.querySelectorAll('.cm-content .cm-line')];
      const gutters = [...document.querySelectorAll('.cm-lineNumbers .cm-gutterElement')];
      const g = new Map(gutters.map(e => [e.textContent.trim(), e]));
      let maxAbs = 0;
      lines.forEach((l, i) => {
        const ge = g.get(String(i + 1));
        if (ge) maxAbs = Math.max(maxAbs,
          Math.abs(ge.getBoundingClientRect().top - l.getBoundingClientRect().top));
      });
      const cs = getComputedStyle(document.querySelector('.cm-content')).fontSize;
      const gs = getComputedStyle(document.querySelector('.cm-gutters')).fontSize;
      return { maxAbs: Math.round(maxAbs * 10) / 10, cs, gs };
    }"""
    gutter_before = page.evaluate(gutter_gauge)
    for _ in range(6):
        page.locator('.code-viewer .vtb button[aria-label="Larger text"]').click()
        time.sleep(0.2)
    time.sleep(0.8)
    gutter_bumped = page.evaluate(gutter_gauge)
    for _ in range(6):
        page.locator('.code-viewer .vtb button[aria-label="Smaller text"]').click()
        time.sleep(0.15)
    check("gutter_aligned_across_font_changes",
          gutter_before["maxAbs"] < 1 and gutter_bumped["maxAbs"] < 1
          and gutter_bumped["cs"] == gutter_bumped["gs"],
          f"before={gutter_before} bumped={gutter_bumped}")

    # 0.7.7 blue-button guard (owner 2026-10-11 "点击字体放大缩小…按钮显示蓝
    # 色"): a fast double-/triple-click on the zoom buttons used to word-select
    # the label ("A+"/"+") and paint it in the native blue ::selection —
    # controls are user-select:none now; the selection must stay empty.
    zoom_btn = page.locator('.code-viewer .vtb button[aria-label="Larger text"]')
    zoom_btn.dblclick()
    time.sleep(0.2)
    sel_after_dbl = page.evaluate("() => window.getSelection().toString()")
    box = zoom_btn.bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2,
                     click_count=3)
    time.sleep(0.2)
    sel_after_tri = page.evaluate("() => window.getSelection().toString()")
    check("toolbar_buttons_not_selectable",
          sel_after_dbl == "" and sel_after_tri == "",
          f"dbl={sel_after_dbl!r} tri={sel_after_tri!r}")

    # centered reading column + resize guard (owner 2026-10-10 bug class;
    # contract REVERSED 2026-10-13 with owner via demo AIV-MD渲染对比: the
    # reading column is capped at 88ch and centered, and the blank beside it
    # is the SAME warm paper as the column — no cold band can exist. Assert
    # the paper fills the pane, the column is capped + centered, and a long
    # paragraph fills the capped column.)
    open_file("README.md")
    cdp = page.context.new_cdp_session(page)
    cdp.send("Emulation.setDeviceMetricsOverride",
             {"width": 1600, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    time.sleep(0.8)
    fills = page.evaluate(r"""() => {
      const el = document.querySelector('.markdown-viewer .rendered');
      if (!el) return { ok: false, why: 'no .rendered' };
      const prose = el.querySelector('.prose');
      if (!prose) return { ok: false, why: 'no .prose' };
      const bg = getComputedStyle(el).backgroundColor;
      const paper = bg === 'rgb(253, 253, 254)' || bg === 'rgb(255, 252, 245)';
      // ch scales with the font knob (A+/A−) and getComputedStyle keeps
      // min() unevaluated — measure the cap with an in-page 88ch probe
      // instead, then assert the CONTRACT: column = min(cap, available),
      // centered, on full-bleed paper.
      const probe = document.createElement('div');
      probe.style.cssText = 'position:absolute;visibility:hidden;width:88ch';
      prose.appendChild(probe);
      const capPx = Math.round(probe.getBoundingClientRect().width);
      probe.remove();
      const capped = capPx > 0;
      const pr = prose.getBoundingClientRect();
      const er = el.getBoundingClientRect();
      const proseW = Math.round(pr.width);
      const avail = Math.round(er.width
          - parseFloat(getComputedStyle(el).paddingLeft)
          - parseFloat(getComputedStyle(el).paddingRight));
      const gapL = Math.round(pr.left - er.left);
      const gapR = Math.round(er.right - pr.right);
      const blocks = [...prose.querySelectorAll('p, li, h1, h2, h3, h4, pre')]
        .filter(x => (x.innerText || '').trim().length > 30);
      const pw = blocks.length
        ? Math.round(Math.max(...blocks.map(b => b.getBoundingClientRect().width)))
        : -1;
      const expectW = capped ? Math.min(capPx, avail) : avail;
      return { bg, capPx, proseW, avail, gapL, gapR, pw,
               ok: paper && capped && Math.abs(proseW - expectW) <= 2
                   && Math.abs(gapL - gapR) <= 40 && pw >= proseW - 4 };
    }""")
    check("md_text_fills_area", bool(fills["ok"]),
          f"bg={fills.get('bg')} cap={fills.get('capPx')} proseW={fills.get('proseW')} "
          f"avail={fills.get('avail')} gaps={fills.get('gapL')}/{fills.get('gapR')} "
          f"paraW={fills.get('pw')}")
    open_file("metrics.json")
    ok_json = page.locator(".code-viewer").count() == 1
    open_file("README.md")
    ok_md = page.locator(".markdown-viewer .rendered").count() == 1
    check("resize_then_cross_type_switch", ok_json and ok_md,
          f"json={ok_json} md={ok_md}")
    cdp.send("Emulation.clearDeviceMetricsOverride")

    # --- spec-006 (Phase 6 HANDOFF): typed context menus + copy feedback ---
    def menu_ids_of(open_fn):
        open_fn()
        page.wait_for_selector(".menu [data-menu-id]", timeout=4000)
        ids = page.eval_on_selector_all(
            ".menu [data-menu-id]", "els => els.map(e => e.dataset.menuId)")
        page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))")  # outside-mousedown closes (capture)
        time.sleep(0.25)
        return set(ids)

    def tree_menu(row_name):
        return lambda: tree_row(row_name).click(button="right")

    expand("pdf")
    expand("edge-cases")

    m_md = menu_ids_of(tree_menu("README.md"))
    check("handoff_tree_textlike", m_md >= {"open", "notepad", "vscode",
          "reveal", "copy-abs", "copy-rel"} and "default-app" not in m_md,
          str(sorted(m_md)))
    m_dir = menu_ids_of(tree_menu("src"))
    check("handoff_tree_folder", m_dir == {"open", "reveal", "copy-abs",
          "copy-rel", "vscode-folder", "properties"}, str(sorted(m_dir)))
    m_pdf = menu_ids_of(tree_menu("tab-1.pdf"))
    check("handoff_tree_pdf", m_pdf == {"open", "pdf-app", "reveal",
          "copy-abs", "copy-rel", "properties"}, str(sorted(m_pdf)))
    m_img = menu_ids_of(tree_menu("photo.jpg"))
    check("handoff_tree_image", m_img == {"open", "default-app", "reveal",
          "copy-abs", "copy-rel", "properties"}, str(sorted(m_img)))
    m_exe = menu_ids_of(tree_menu("demo.exe"))
    # spec-008 (§139): +Open(info card) +Run, still no editors
    check("handoff_tree_exe", m_exe == {"open", "run", "reveal", "copy-abs",
          "copy-rel", "properties"}, str(sorted(m_exe)))

    # 0.8.10 (owner 2026-10-24 MP4 report): video/audio is its own menu
    # kind — Open IS the OS-player handoff (no Default App twin, no text
    # editors on a video), and clicking must NOT open a tab: pre-fix the
    # in-app Open fell through to the binary viewer's tab while the owner
    # was waiting for his player. The Rust side dry-runs under
    # AIV_TEST_PROJECT so this click never touches his real player.
    m_mp4 = menu_ids_of(tree_menu("demo.mp4"))
    check("mp4_menu_media_kind",
          m_mp4 == {"open", "reveal", "copy-abs", "copy-rel", "properties"},
          str(sorted(m_mp4)))
    # 0.8.11 (owner 2026-10-24 ruling: a tree click has exactly ONE
    # meaning — show the file in the viewer pane; accidental triple
    # players from single clicks). Single click = info-card tab, never a
    # launch; right-click Open = the launch (dry-run under test mode).
    open_file("demo.mp4")  # raises unless the mp4 tab ACTIVATES
    # card-kind renders text-transform: uppercase — innerText comes back
    # "MEDIA FILE", so match via the semantic .card-kind node instead.
    check("mp4_click_opens_info_card",
          page.locator(".stat-card .card-kind", has_text="Media file").count() >= 1
          and page.locator("button", has_text="Open in Default Player").count() >= 1,
          "")
    # 0.8.17 (owner 2026-10-26: media card too small + unequal buttons):
    # the stat-card family moved to ONE shared definition (app.css
    # .stat-card/.card-actions) — the pair must render EQUAL widths and
    # the card must be enlarged (>=400px wide, title >=15px).
    mstat = page.evaluate("""() => {
      const card = document.querySelector('.stat-host .stat-card');
      if (!card) return null;
      const title = card.querySelector('.card-title');
      const btns = [...card.querySelectorAll('.card-actions button')]
          .map(b => Math.round(b.getBoundingClientRect().width * 10) / 10);
      return { w: Math.round(card.getBoundingClientRect().width),
               titlePx: parseFloat(getComputedStyle(title).fontSize),
               btns };
    }""")
    check("media_card_equal_buttons_enlarged",
          mstat is not None and mstat["w"] >= 400
          and mstat["titlePx"] >= 15
          and len(mstat["btns"]) == 2
          and abs(mstat["btns"][0] - mstat["btns"][1]) < 1,
          str(mstat))
    n_card = tab_count()
    tree_row("demo.mp4").click(button="right")
    page.locator(".menu [data-menu-id='open']").dispatch_event("click")
    time.sleep(1.0)
    check("mp4_rightclick_open_hands_off",
          tab_count() == n_card
          and page.locator(".toast.error").count() == 0,
          f"tabs {n_card}->{tab_count()}")

    # 0.8.11 (owner 2026-10-24 晚): EVERY card for a file the app cannot
    # preview carries a one-click launch — binary/huge cards get the same
    # button the media card has.
    open_file("binary-blob.bin")
    check("binary_card_has_launch_button",
          body_contains("Binary file")
          and page.locator("button", has_text="Open with Default App").count() >= 1,
          "")
    # 0.8.41 (spec-028 B3): one size format for every info card — below 1 MB
    # in KB. The 4 KB fixture used to read "0.0 MB" here while the exe card
    # in the same run said "133.5 KB".
    bin_low = page.locator(".stat-host .stat-card").inner_text().lower()
    check("binary_card_shows_kb_size",
          "%.1f kb" % (4096 / 1024) in bin_low and " mb" not in bin_low,
          bin_low[:120])
    # 0.8.41 (spec-028 B1): at a 1280-wide window the two 165px buttons
    # cannot hold "Open with Default App" on one line. text-wrap: balance
    # breaks it into two even lines ("Open with" / "Default App"); before,
    # "App" sat alone on line 2 (measured 108 / 24.4 on 0.8.40). The copy is
    # untouched and a label that fits still renders on one line — checked
    # with the zh label measured in a hidden clone of the button row (same
    # width and font; the live DOM is not modified).
    cdp.send("Emulation.setDeviceMetricsOverride",
             {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False})
    time.sleep(0.8)
    blines = page.evaluate(r"""(zhLabel) => {
      const card = document.querySelector('.stat-host .stat-card');
      if (!card) return null;
      const btn = card.querySelector('.card-actions button.primary');
      if (!btn) return null;
      const measure = (node) => {
        const g = document.createRange(); g.selectNodeContents(node);
        return [...g.getClientRects()].filter(b => b.width > 1)
          .map(b => Math.round(b.width * 10) / 10);
      };
      const tn = [...btn.childNodes].find(n => n.nodeType === 3 && n.nodeValue.trim());
      const row = card.querySelector('.card-actions');
      const clone = row.cloneNode(true);
      clone.style.cssText = 'position:absolute;visibility:hidden;left:0;top:0;width:'
        + row.getBoundingClientRect().width + 'px';
      card.appendChild(clone);
      const cb = clone.querySelector('button.primary');
      cb.textContent = zhLabel;
      const zh = measure(cb.firstChild);
      clone.remove();
      return { wrap: getComputedStyle(btn).textWrap, lines: tn ? measure(tn) : null,
               zhLines: zh, btnW: Math.round(btn.getBoundingClientRect().width * 10) / 10 };
    }""", "用默认应用打开")
    cdp.send("Emulation.clearDeviceMetricsOverride")
    time.sleep(0.3)
    check("binary_card_primary_button_balanced",
          blines is not None and blines["lines"] is not None and len(blines["lines"]) == 2
          and abs(blines["lines"][0] - blines["lines"][1]) <= 0.3 * max(blines["lines"])
          and blines["zhLines"] is not None and len(blines["zhLines"]) == 1
          and str(blines["wrap"]).startswith("balance"),
          str(blines))
    m_html = menu_ids_of(tree_menu("index.html"))
    m_url = menu_ids_of(tree_menu("example.url"))
    check("handoff_tree_browser", "browser" in m_html and "browser" in m_url
          and m_html >= {"notepad", "vscode"} and m_url >= {"notepad", "vscode"},
          f"html={sorted(m_html)} url={sorted(m_url)}")

    # 0.8.6 guard (owner 2026-10-17 "HTML 图标跟 MD 过于接近"): the
    # code-family icon must differ from the MD icon. Identical glyphs
    # render identical SVG markup, so markup inequality is the check
    # (chevrons-only vs document-with-lines have nothing in common).
    icons = page.evaluate("""() => {
        const ficon = (name) => {
            const row = [...document.querySelectorAll('.file-tree .row')]
                .find(r => r.querySelector('.name')?.textContent === name);
            return row ? row.querySelector('.ficon svg')?.innerHTML ?? null : null;
        };
        return { html: ficon('index.html'), md: ficon('README.md') };
    }""")
    check("code_icon_distinct_from_md",
          bool(icons["html"]) and bool(icons["md"])
          and icons["html"] != icons["md"], str(icons))

    # V10: the tab menu is fed by the SAME builder — entry sets must match
    # (tab never carries the in-app "open").
    open_file("README.md")
    m_tab = menu_ids_of(
        lambda: page.locator(".file-tab.active").click(button="right"))
    check("handoff_tab_same_as_tree", m_tab == (m_md - {"open"}),
          f"tree={sorted(m_md)} tab={sorted(m_tab)}")
    page.locator(".file-tab.active").click(button="right")
    # README is in rendered mode here, so the toggle reads "View Source"
    # ("View Rendered" only appears while in source mode).
    legacy = (page.locator(".menu button", has_text="View Source").count() == 1
              and page.locator(".menu button", has_text="Pin Tab").count() == 1
              and page.locator(".menu button", has_text="Close Tab").count() == 1)
    page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))")
    check("handoff_tab_legacy_kept", legacy, "View Source/Pin Tab/Close Tab missing")

    # Project tab menu (§141)
    m_proj = menu_ids_of(
        lambda: page.locator(".project-tabs .tab.active").click(button="right"))
    # spec-008: §141 full set — +Refresh Project +Trust Project (untrusted
    # default flips the label to Untrust Project once trusted)
    check("handoff_project_menu", m_proj == {"project-explorer",
          "copy-project-path", "project-vscode", "refresh-project",
          "trust-project", "project-properties"}, str(sorted(m_proj)))
    page.locator(".project-tabs .tab.active").click(button="right")
    has_remove = page.locator(".menu button", has_text="Remove Project").count() == 1
    page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))")
    check("handoff_project_remove_kept", has_remove, "Remove Project missing")

    # Copy feedback (V6): the toast names what landed on the clipboard.
    # (No clipboard readback here: WebView2 may raise a native permission
    #  prompt that blocks the evaluate call — the toast IS the oracle.)
    # 0.8.4: copied paths are quote-wrapped (owner 2026-10-15) so pastes
    # with spaces survive terminals — the quotes are part of the contract.
    # dismiss_toast BEFORE the right-click: its click would close an open
    # menu (outside-mousedown), so it may never sit between menu-open and
    # item-click.
    dismiss_toast()
    tree_row("chinese-gb18030.txt").click(button="right")
    # dispatch_event, not click(): this suite earlier used CDP viewport
    # emulation (resize test) and Playwright's cached viewport then
    # misjudges position:fixed menu items as "outside of the viewport"
    # even when the DOM rect is inside. Menu logic is the test target,
    # not pointer hit-testing.
    page.locator(".menu [data-menu-id='copy-rel']").dispatch_event("click")
    rel_toast = page.wait_for_selector(".toast").inner_text().strip()
    check("copy_rel_feedback",
          rel_toast.count('"') == 2 and rel_toast.endswith('"')
          and "edge-cases/chinese-gb18030.txt" in rel_toast, repr(rel_toast))
    # A top row: the menu opens AT the click point, so a bottom row would
    # place its items below the viewport (unclickable).
    dismiss_toast()
    tree_row("README.md").click(button="right")
    page.locator(".menu [data-menu-id='copy-abs']").dispatch_event("click")
    abs_toast = page.wait_for_selector(".toast").inner_text().strip()
    check("copy_abs_feedback",
          abs_toast.count('"') == 2 and abs_toast.endswith('"')
          and "AIV-TestProject\\README.md" in abs_toast, abs_toast)
    dismiss_toast()
    page.locator(".project-tabs .tab.active").click(button="right")
    page.locator(".menu [data-menu-id='copy-project-path']").dispatch_event(
        "click")
    proj_toast = page.wait_for_selector(".toast").inner_text().strip()
    check("copy_project_path_quoted",
          proj_toast.count('"') == 2 and proj_toast.endswith('"')
          and "AIV-TestProject" in proj_toast, proj_toast)
    time.sleep(1.0)  # let the toast clear

    # --- 0.8.7 guard (owner 2026-10-17): Properties dialog. Non-git
    # project → timestamps render and the history section stays HIDDEN
    # (the filesystem keeps no per-change record; git is the only source,
    # and this fixture deliberately has none). ---
    tree_row("README.md").click(button="right")
    page.locator(".menu [data-menu-id='properties']").dispatch_event("click")
    page.wait_for_selector(".props-dialog .prop-modified")
    mod_txt = page.locator(".props-dialog .prop-modified").inner_text().strip()
    hist_n = page.locator(".props-dialog .props-history").count()
    # 0.8.8: the path must be mouse-selectable (owner 2026-10-17) — the
    # body shell carries user-select:none, so the computed style is the
    # whole contract.
    path_sel = page.evaluate("""() => {
        const p = document.querySelector('.props-dialog .path');
        return p ? getComputedStyle(p).userSelect : null;
    }""")
    check("properties_dialog_non_git",
          mod_txt != "—" and any(c.isdigit() for c in mod_txt) and hist_n == 0
          and path_sel == "text",
          f"mod={mod_txt!r} hist={hist_n} pathSel={path_sel!r}")
    page.locator(".props-dialog button", has_text="Close").click()

    # §134 VS Code Mode: default New Window + persisted on toggle (V5)
    page.click('button[title="Settings"]')
    time.sleep(0.3)
    radios = page.locator('input[name="vscode-mode"]')
    default_new = radios.nth(0).is_checked()
    radios.nth(1).check()
    time.sleep(1.4)  # save debounce is 800ms
    with open(STATE, encoding="utf-8") as f:
        persisted = json.load(f)
    page.click('button[title="Settings"]')
    check("vscode_mode_setting",
          default_new
          and persisted["settings"]["external"]["vsCodeNewWindow"] is False,
          f"default_new={default_new} persisted={persisted.get('settings', {}).get('external')}")

    # --- 0.6.3 rework: tree highlight must BE the active tab; opening a
    # file in a collapsed folder must expand the chain and reveal the row
    # (owner: "左侧文件树高亮显示的文件和文件区高亮显示的文件不一致"). ---

    def active_tree_names():
        return page.eval_on_selector_all(
            ".file-tree .row.selected .name",
            "els => els.map(e => e.textContent.trim())")

    # open a DEEP file once (expand by hand; open_file waits for the tab).
    # NOTE: sample.csv is PINNED (earlier pin-model test) and survives the
    # unpinned-slot recycling — it is the stable "other" tab here; README's
    # tab was recycled away by design, so don't look for it.
    expand("deep")
    expand("migrations")
    open_file("001_init.sql")

    # activate via the TAB STRIP — the tree must follow, not the reverse
    page.locator(".file-tab", has_text="sample.csv").first.click()
    time.sleep(0.4)
    hl_csv = active_tree_names() == ["sample.csv"]
    page.locator(".file-tab", has_text="001_init.sql").first.click()
    time.sleep(0.8)
    hl_deep = active_tree_names() == ["001_init.sql"]
    check("tree_highlight_follows_active_tab", hl_csv and hl_deep,
          f"csv={hl_csv} deep={hl_deep} got={active_tree_names()}")

    # reveal: collapse the whole chain, then re-activate the deep tab —
    # the chain must re-expand and the row land INSIDE the scroll viewport
    for folder in ("migrations", "deep", "src"):
        row = tree_row(folder)
        if row.get_attribute("aria-expanded") == "true":
            row.click()
            time.sleep(0.25)
    collapsed = tree_row("src").get_attribute("aria-expanded") != "true"
    page.locator(".file-tab", has_text="001_init.sql").first.click()
    time.sleep(1.2)
    vis = page.evaluate(r"""() => {
      const rows = [...document.querySelectorAll('.file-tree .row')];
      const row = rows.find(r => r.title === 'src/deep/migrations/001_init.sql');
      if (!row) return { ok: false, why: 'row not in DOM' };
      const t = row.getBoundingClientRect();
      const tree = document.querySelector('.file-tree').getBoundingClientRect();
      return { ok: t.top >= tree.top && t.bottom <= tree.bottom, why: '' };
    }""")
    exp = all(
        tree_row(f).get_attribute("aria-expanded") == "true"
        for f in ("src", "deep", "migrations")
    )
    check("tab_activation_reveals_in_tree",
          collapsed and exp and bool(vis["ok"]),
          f"collapsed_first={collapsed} expanded_after={exp} visible={vis}")

    # --- menu clamp (owner: "左下角文件右键菜单显示不完整") ---
    clamped = page.evaluate(r"""() => {
      const row = [...document.querySelectorAll('.file-tree .row')]
        .find(r => r.title === 'notes.txt');
      if (!row) return { ok: false, why: 'no row' };
      row.dispatchEvent(new MouseEvent('contextmenu', {
        clientX: 10, clientY: innerHeight - 15, bubbles: true, cancelable: true }));
      return new Promise(res => setTimeout(() => {
        const m = document.querySelector('.menu');
        if (!m) { res({ ok: false, why: 'no menu' }); return; }
        const r = m.getBoundingClientRect();
        document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
        res({ ok: r.bottom <= innerHeight - 2 && r.right <= innerWidth - 2
                   && r.top >= 0 && r.left >= 0,
              why: `rect=${Math.round(r.top)},${Math.round(r.bottom)} vh=${innerHeight}` });
      }, 350));
    }""")
    check("menu_clamped_to_viewport", bool(clamped.get("ok")), str(clamped))
    # --- 0.6.12 diagnostics export (owner: viewer-freeze bug needed a
    # client-side trace): Settings -> Export Diagnostics writes a file and
    # shows its path; the report must include the live cross-check line. ---
    page.locator('.sidebar-header .settings').click()
    page.wait_for_selector(".export-diag", timeout=4000)
    page.locator(".export-diag").click()
    exp_path = None
    deadline = time.time() + 8
    while time.time() < deadline:
        t = page.locator(".toast").count() and page.locator(".toast").inner_text()
        if t and t.startswith("Diagnostics exported: "):
            exp_path = t[len("Diagnostics exported: "):].strip()
            break
        time.sleep(0.3)
    exported_ok = False
    if exp_path and os.path.isfile(exp_path):
        body = open(exp_path, encoding="utf-8", errors="replace").read()
        exported_ok = ("live-check:" in body and "runtime log" in body
                       and "version=" in body)
    check("diagnostics_export_writes_report",
          bool(exp_path) and exported_ok, f"path={exp_path}")
    page.locator('.sidebar-header .header-tab', has_text="Files").first.click()

    # --- 0.6.12 bug (owner: "右键 example.url,Example 没有高显,之前的
    # styles.css 反而高显"): while a row's context menu is open, THAT row
    # owns the tree highlight exclusively; closing reverts to active tab. ---
    hl = page.evaluate(r"""() => {
      const row = [...document.querySelectorAll('.file-tree .row')]
        .find(r => r.title === 'sample.msi');
      if (!row) return { ok: false, why: 'row not in DOM' };
      row.dispatchEvent(new MouseEvent('contextmenu', {
        clientX: 200, clientY: 200, bubbles: true, cancelable: true }));
      return new Promise(res => setTimeout(() => {
        const lit = [...document.querySelectorAll('.file-tree .row.selected')]
          .map(r => r.getAttribute('title'));
        const msiLit = row.classList.contains('selected');
        document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
        setTimeout(() => {
          const after = [...document.querySelectorAll('.file-tree .row.selected')]
            .map(r => r.getAttribute('title'));
          res({ msiLit, lit, after,
                ok: msiLit && lit.length === 1 && !after.includes('sample.msi') });
        }, 400);
      }, 350));
    }""")
    check("right_click_row_owns_highlight", bool(hl.get("ok")), str(hl))

    # --- 0.7.9 (owner 2026-10-12: "右键 Notes.txt → Show in File Explorer,
    # 高亮跑到 pyproject.toml 上"): ACTING on a context-menu item keeps the
    # acted row lit until the next file activation; dismissing without acting
    # still reverts (guard above). Copy-Path stands in for the reveal verb so
    # the probe never opens a desktop window. ---
    hl2 = page.evaluate(r"""() => {
      const row = [...document.querySelectorAll('.file-tree .row')]
        .find(r => r.getAttribute('title') === 'sample.msi');
      if (!row) return { ok: false, why: 'row not in DOM' };
      row.dispatchEvent(new MouseEvent('contextmenu', {
        clientX: 200, clientY: 200, bubbles: true, cancelable: true }));
      return new Promise(res => setTimeout(() => {
        const btn = document.querySelector(".menu [data-menu-id='copy-abs']");
        if (!btn) { res({ ok: false, why: 'menu item missing' }); return; }
        btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
        setTimeout(() => {
          const after = [...document.querySelectorAll('.file-tree .row.selected')]
            .map(r => r.getAttribute('title'));
          const okAfterAction = after.includes('sample.msi') && after.length === 1;
          // Next activation (re-clicking the already-active tab) hands the
          // highlight back without disturbing any other state.
          const activeTabBtn = document.querySelector('.file-tabs .file-tab.active');
          if (activeTabBtn)
            activeTabBtn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
          setTimeout(() => {
            const final = [...document.querySelectorAll('.file-tree .row.selected')]
              .map(r => r.getAttribute('title'));
            res({ after, final,
                  ok: okAfterAction && !final.includes('sample.msi') && final.length === 1 });
          }, 500);
        }, 400);
      }, 350));
    }""")
    check("context_action_keeps_row_highlight", bool(hl2.get("ok")), str(hl2))

    # --- Phase 8 growth guard (owner 2026-10-10 晚: "新菜单项加了以后,
    # 底部右键出来的列表还是一定能够全部显示") — the clamp must adapt to
    # the TALLER menus; assert EVERY button is inside the viewport, not
    # just the menu container. ---
    def bottom_menu_probe(sel):
        return page.evaluate("""(sel) => {
          const row = document.querySelector(sel);
          row.dispatchEvent(new MouseEvent('contextmenu', {
            clientX: 12, clientY: innerHeight - 6, bubbles: true, cancelable: true }));
          return new Promise(res => setTimeout(() => {
            const m = document.querySelector('.menu');
            if (!m) { res(null); return; }
            const bad = [...m.querySelectorAll('button')].filter((b) => {
              const r = b.getBoundingClientRect();
              return r.top < 0 || r.bottom > innerHeight - 2
                  || r.left < 0 || r.right > innerWidth - 2;
            }).map((b) => b.textContent.trim());
            res({ count: m.querySelectorAll('button').length, bad });
            document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
          }, 350));
        }""", sel)

    for _name, _sel in [
        ("script", '.file-tree .row[title="hello.ps1"]'),
        ("exe", '.file-tree .row[title="demo.exe"]'),
        ("project", '.project-tabs .tab'),
    ]:
        _r = bottom_menu_probe(_sel)
        time.sleep(0.25)
        check(f"menu_clamped_bottom_{_name}",
              bool(_r) and _r["count"] > 0 and not _r["bad"],
              f"r={_r}")

    # --- 0.6.4: re-expand re-lists (owner: "文件夹里增加了文件,仍然是空的") ---
    # The old cache short-circuit made collapse+re-expand serve the stale
    # listing forever. Uses the EXISTING data/ folder (expanded earlier in
    # this run) — a folder created mid-session wouldn't be in the root
    # listing at all (that's Refresh/Phase-9-watcher territory).
    probe = os.path.join(PROJECT, "data", "zz-probe-late.txt")
    try:
        before = page.eval_on_selector_all(
            ".file-tree .row", "els => els.map(e => e.getAttribute('title') || '').filter(t => t.startsWith('data/'))")
        open(probe, "w").write("late")
        tree_row("data").click()   # collapse
        time.sleep(0.3)
        tree_row("data").click()   # re-expand — must re-list from disk
        time.sleep(1.0)
        after = page.eval_on_selector_all(
            ".file-tree .row", "els => els.map(e => e.getAttribute('title') || '').filter(t => t.startsWith('data/'))")
        check("reexpand_relisa_after_disk_add",
              "data/zz-probe-late.txt" not in before
              and "data/zz-probe-late.txt" in after,
              f"before={before} after={after}")

        # --- 0.6.5: header refresh icon (owner: "Refresh 放到 Settings 的
        # 左侧,不显示单词") — icon-only, LEFT of ⚙, one click re-lists. ---
        geo = page.evaluate("""() => {
          const r = document.querySelector('.sidebar-header .refresh');
          const s = document.querySelector('.sidebar-header .settings');
          if (!r || !s) return { ok: false, why: 'button(s) missing' };
          const a = r.getBoundingClientRect(), b = s.getBoundingClientRect();
          return { ok: a.right <= b.left + 1 && r.textContent.trim().length <= 2,
                   x: Math.round(a.right), sx: Math.round(b.left),
                   glyph: r.textContent.trim() };
        }""")
        os.remove(probe)   # disk change WITHOUT touching the folder
        page.locator('.sidebar-header .refresh').click()
        time.sleep(1.2)
        gone = page.eval_on_selector_all(
            ".file-tree .row", "els => els.map(e => e.getAttribute('title') || '').filter(t => t.startsWith('data/'))")
        check("header_refresh_icon",
              bool(geo.get("ok")) and "data/zz-probe-late.txt" not in gone,
              f"geo={geo} after={gone}")

        # --- 0.6.6: clicking refresh must be VISIBLY acknowledged (owner:
        # "点击的时候应该有一个明显的效果") — icon spins, then settles. ---
        page.locator('.sidebar-header .refresh').click()
        spin = page.evaluate("""() => {
          const b = document.querySelector('.sidebar-header .refresh');
          const g = b && b.querySelector('.glyph');
          if (!b || !g) return { ok: false, why: 'missing' };
          const anim = getComputedStyle(g).animationName !== 'none';
          const dur = getComputedStyle(g).animationDuration;
          return { ok: anim && b.getAttribute('aria-busy') === 'true',
                   anim, dur, busy: b.getAttribute('aria-busy') };
        }""")
        time.sleep(1.2)
        settled = page.evaluate("""() => {
          const b = document.querySelector('.sidebar-header .refresh');
          const g = b.querySelector('.glyph');
          return { anim: getComputedStyle(g).animationName !== 'none',
                   busy: b.getAttribute('aria-busy') };
        }""")
        check("refresh_click_feedback",
              bool(spin.get("ok")) and not settled["anim"]
              and settled["busy"] != "true",
              f"during={spin} after={settled}")
    finally:
        if os.path.exists(probe):
            os.remove(probe)

    # --- spec-008 (Phase 8 RUN/Trust): menus, info card, trust gate ---
    # .ps1/.cmd/.bat get Run Script; py/js/sh do not (§116/§127)
    m_ps1 = menu_ids_of(tree_menu("hello.ps1"))
    check("p8_script_menu_has_run",
          m_ps1 >= {"open", "run-script", "notepad", "vscode",
                    "reveal", "copy-abs", "copy-rel"}, str(sorted(m_ps1)))
    expand("src")
    def row_by_title(t):
        return page.locator(f'.file-tree .row[title="{t}"]')
    m_py = menu_ids_of(lambda: row_by_title("src/main.py").first.click(button="right"))
    check("p8_python_no_run_entry", "run-script" not in m_py, str(sorted(m_py)))

    # §139 exe: Open(info)+Run, no editors; §126 msi: System Default, no Run
    m_exe = menu_ids_of(tree_menu("demo.exe"))
    check("p8_exe_menu",
          m_exe == {"open", "run", "reveal", "copy-abs", "copy-rel",
                    "properties"},
          str(sorted(m_exe)))
    m_msi = menu_ids_of(tree_menu("sample.msi"))
    check("p8_msi_menu_no_run",
          m_msi == {"default-app", "reveal", "copy-abs", "copy-rel",
                    "properties"},
          str(sorted(m_msi)))

    # §122: left-click .exe -> stat card (no content read)
    tree_row("demo.exe").click()
    page.wait_for_selector(".stat-card .card-kind", timeout=4000)
    info_txt = page.locator(".stat-host .stat-card").inner_text()
    low = info_txt.lower()
    # 0.8.15 (owner 2026-10-26, reversing the 0.8.11 exception): the exe
    # card carries Run + Show in File Explorer, same as every other stat
    # card — Run rides the SAME trust gate as the right-click verb.
    exe_buttons = page.locator(".stat-card .card-actions button").count()
    # 0.8.15 shipped these buttons as BARE TEXT: the global app.css reset
    # strips button chrome and the card's scoped styles were missing —
    # count==2 passed anyway. Since 0.8.16 the chrome itself is asserted
    # (1px CSS border computes to 0.8px at this DPI — threshold 0.5).
    # 0.8.17: stat cards + buttons live in ONE shared definition (app.css
    # .stat-card/.card-actions); the pair must render EQUAL widths and the
    # card must stay enlarged (>=400px, title >=15px).
    chrome = page.evaluate("""() => {
      const b = document.querySelector('.stat-card .card-actions button');
      if (!b) return null;
      const s = getComputedStyle(b);
      return { bw: parseFloat(s.borderWidth), bg: s.backgroundColor,
               pad: parseFloat(s.paddingTop) };
    }""")
    estat = page.evaluate("""() => {
      const card = document.querySelector('.stat-host .stat-card');
      if (!card) return null;
      const title = card.querySelector('.card-title');
      const btns = [...card.querySelectorAll('.card-actions button')]
          .map(b => Math.round(b.getBoundingClientRect().width * 10) / 10);
      return { w: Math.round(card.getBoundingClientRect().width),
               titlePx: parseFloat(getComputedStyle(title).fontSize),
               btns };
    }""")
    chrome_ok = (chrome is not None and chrome["bw"] >= 0.5
                 and chrome["bg"] not in ("rgba(0, 0, 0, 0)", "transparent")
                 and chrome["pad"] >= 6)
    equal_ok = (estat is not None and estat["w"] >= 400
                and estat["titlePx"] >= 15
                and len(estat["btns"]) == 2
                and abs(estat["btns"][0] - estat["btns"][1]) < 1)
    check("p8_exe_info_viewer",
          "windows executable" in low
          and "this file cannot be previewed." in low
          and "size:" in low and "modified:" in low
          and "path:" in low
          and exe_buttons == 2
          and chrome_ok and equal_ok,
          repr(info_txt[:200]) + f" buttons={exe_buttons} chrome={chrome}"
          f" stat={estat}")

    # §128 untrusted + test mode: Run Script auto-cancels — nothing launches
    tree_row("hello.bat").click(button="right")
    page.wait_for_selector(".menu [data-menu-id='run-script']", timeout=4000)
    page.locator(".menu [data-menu-id='run-script']").dispatch_event("click")
    time.sleep(1.5)
    launched_toast = page.evaluate(
        "() => { const t = document.querySelector('.toast');"
        " return t ? t.innerText : null; }")
    check("p8_untrusted_run_auto_cancel", launched_toast is None,
          f"toast={launched_toast!r}")

    # §141 project menu: Refresh Project + Trust/Untrust, toggling per state
    page.locator(".project-tabs .tab").first.click(button="right")
    page.wait_for_selector(".menu [data-menu-id='trust-project']", timeout=4000)
    page.locator(".menu [data-menu-id='trust-project']").dispatch_event("click")
    time.sleep(0.6)
    trust_toast = page.locator(".toast").inner_text()
    check("p8_trust_toggle",
          "is now trusted for execution." in trust_toast, trust_toast)

    # spec-028 C1 (R9): trusted project + Run Script under the test launcher.
    # The Rust script verb sits behind the dry-run gate like the exe and
    # shortcut verbs, so this click must NOT start a host: no cmd.exe /
    # powershell.exe under OUR instance, no failure dialog. Deliberately no
    # red control on a gate-less build: there this very click opens a REAL
    # console on the owner's desktop — the control arm is the cargo test
    # script_dry_run_never_spawns.
    import psutil

    def host_children():
        try:
            return [k.name().lower() for k in
                    psutil.Process(proc.pid).children(recursive=True)
                    if k.name().lower() in ("cmd.exe", "powershell.exe")]
        except psutil.Error:
            return []
    tree_row("hello.bat").click(button="right")
    page.wait_for_selector(".menu [data-menu-id='run-script']", timeout=4000)
    page.locator(".menu [data-menu-id='run-script']").dispatch_event("click")
    time.sleep(2.0)
    hosts = host_children()
    check("p8_trusted_run_script_is_dry_run",
          not hosts and page.locator(".dialog").count() == 0, f"hosts={hosts}")
    page.locator(".project-tabs .tab").first.click(button="right")
    page.wait_for_selector(".menu [data-menu-id='untrust-project']", timeout=4000)
    untrust_ids = page.eval_on_selector_all(
        ".menu [data-menu-id]", "els => els.map(e => e.dataset.menuId)")
    page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))")  # close without toggling (state restored below)
    check("p8_project_menu_refresh_entry",
          "refresh-project" in untrust_ids and "untrust-project" in untrust_ids,
          str(untrust_ids))

    # §119 failure toast: trusted project + vanished target -> loud failure
    fail_bat = os.path.join(PROJECT, "data", "tmp-fail.bat")
    with open(fail_bat, "w", newline="") as f:
        f.write("@echo off\r\necho x\r\n")
    tree_row("data").click()          # collapse
    time.sleep(0.3)
    tree_row("data").click()          # re-expand re-lists (0.6.4 behavior)
    time.sleep(0.8)
    row_by_title("data/tmp-fail.bat").first.click(button="right")
    page.wait_for_selector(".menu [data-menu-id='run-script']", timeout=4000)
    os.remove(fail_bat)               # target vanishes before launch
    page.locator(".menu [data-menu-id='run-script']").dispatch_event("click")
    # Owner 2026-10-11: failure = CENTERED modal dialog stating the reason
    # (not a toast); success stays silent (the console is the feedback).
    # let the earlier trust-toggle toast auto-hide so "no toast" is honest
    t_toast = time.time()
    while time.time() - t_toast < 5 and page.locator(".toast").count():
        time.sleep(0.3)
    dlg = page.wait_for_selector(".dialog", timeout=5000)
    dlg_txt = dlg.inner_text()
    ok_geom = page.evaluate("""() => {
      const d = document.querySelector('.dialog').getBoundingClientRect();
      return Math.abs((d.left + d.right) / 2 - innerWidth / 2) < 4
          && Math.abs((d.top + d.bottom) / 2 - innerHeight / 2) < 4;
    }""")
    no_toast = page.locator(".toast").count() == 0
    page.keyboard.press("Escape")
    time.sleep(0.3)
    gone = page.locator(".dialog").count() == 0
    check("p8_launch_failure_dialog",
          "Failed to launch" in dlg_txt and "Not found" in dlg_txt
          and ok_geom and no_toast and gone,
          f"txt={dlg_txt!r} centered={ok_geom} toast={no_toast} closed={gone}")
    time.sleep(0.6)

    # restore: untrust (leave the temp project state as it started)
    page.locator(".project-tabs .tab").first.click(button="right")
    page.wait_for_selector(".menu [data-menu-id='untrust-project']", timeout=4000)
    page.locator(".menu [data-menu-id='untrust-project']").dispatch_event("click")
    time.sleep(0.6)

    # --- spec-027 (owner 2026-12-17 「这种点 link 文件应该和点 exe 文件一样,
    # 都是应该我可以在点击这个按钮应该能够启动的」): a .lnk rides the exe
    # channel end to end. Before 0.8.39 it fell to the binary card — whose
    # only launch button is refused for executables — and its menu had no
    # Run: a dead end. Fixture demo.lnk launches a WINDOWLESS wscript that
    # only drops demo-lnk-launched.marker, so a broken launch gate would be
    # detectable without ever showing anything on the owner's desktop.
    # State on entry: project untrusted, as the p8 block left it.
    marker = os.path.join(PROJECT, "demo-lnk-launched.marker")
    if os.path.exists(marker):
        os.remove(marker)
    # "no toast" is claimed further down: let the p8 block's untrust toast
    # (4 s lifetime) clear first.
    t_toast = time.time()
    while time.time() - t_toast < 5 and page.locator(".toast").count():
        time.sleep(0.3)

    def stat_card_is_styled():
        """Same probes as p8_exe_info_viewer: it must be the REAL styled
        card (0.8.15 shipped bare-text buttons behind a count==2)."""
        chrome = page.evaluate("""() => {
          const b = document.querySelector('.stat-card .card-actions button');
          if (!b) return null;
          const s = getComputedStyle(b);
          return { bw: parseFloat(s.borderWidth), bg: s.backgroundColor,
                   pad: parseFloat(s.paddingTop) };
        }""")
        estat = page.evaluate("""() => {
          const card = document.querySelector('.stat-host .stat-card');
          if (!card) return null;
          const title = card.querySelector('.card-title');
          const btns = [...card.querySelectorAll('.card-actions button')]
              .map(b => Math.round(b.getBoundingClientRect().width * 10) / 10);
          return { w: Math.round(card.getBoundingClientRect().width),
                   titlePx: parseFloat(getComputedStyle(title).fontSize),
                   btns };
        }""")
        return bool(chrome and estat
                    and chrome["bw"] >= 0.5
                    and chrome["bg"] not in ("rgba(0, 0, 0, 0)", "transparent")
                    and chrome["pad"] >= 6
                    and estat["w"] >= 400 and estat["titlePx"] >= 15
                    and len(estat["btns"]) == 2
                    and abs(estat["btns"][0] - estat["btns"][1]) < 1)

    m_lnk = menu_ids_of(tree_menu("demo.lnk"))
    check("spec027_lnk_menu_matches_exe",
          m_lnk == m_exe == {"open", "run", "reveal", "copy-abs",
                             "copy-rel", "properties"},
          f"lnk={sorted(m_lnk)} exe={sorted(m_exe)}")

    # Open the shortcut and WAIT FOR ITS OWN CARD. The exe card from
    # p8_exe_info_viewer is still on screen here, so a bare
    # wait_for_selector(".stat-card …") returns at once on the OLD card —
    # the first run of this guard read demo.exe's card (a race in the guard,
    # not a product fault). stat_card_on_screen() doubles as the interlock
    # for every Run click below: Run is never clicked unless the card on
    # screen is proven to be the one under test. Until 0.8.39 the exe card's
    # Run had NO Rust dry-run gate, so that discipline was the only thing
    # between a mis-click and the REAL fixture console (lessons L59); since
    # 0.8.40 run.rs dry-runs the exe verb under the test launcher too — the
    # gate is the safety net, the interlock stays the rule.
    def stat_card_on_screen(name, kind):
        return page.evaluate("""([name, kind]) => {
          const tab = document.querySelector('.file-tab.active .name');
          const card = document.querySelector('.stat-host .stat-card');
          return !!tab && !!card
              && tab.innerText.trim().toLowerCase() === name
              && card.innerText.toLowerCase().includes(kind);
        }""", [name, kind])

    def lnk_card_on_screen():
        return stat_card_on_screen("demo.lnk", "windows shortcut")

    def click_exe_run():
        """Run on the card — only when it is demo.exe's own card."""
        if not stat_card_on_screen("demo.exe", "windows executable"):
            return False
        page.locator(".stat-card .card-actions button").first.dispatch_event("click")
        return True

    def click_lnk_run():
        """Run on the card — only when it is the shortcut's card."""
        if not lnk_card_on_screen():
            return False
        page.locator(".stat-card .card-actions button").first.dispatch_event("click")
        return True

    open_file("demo.lnk")  # waits for the active FILE TAB to be demo.lnk
    page.wait_for_function(
        "() => { const c = document.querySelector('.stat-host .stat-card');"
        " return !!c && c.innerText.toLowerCase().includes('windows shortcut'); }",
        timeout=4000)
    time.sleep(0.3)
    lnk_txt = page.locator(".stat-host .stat-card").inner_text()
    lnk_low = lnk_txt.lower()
    lnk_labels = page.eval_on_selector_all(
        ".stat-card .card-actions button",
        "els => els.map(e => e.innerText.trim())")
    check("spec027_lnk_info_card",
          lnk_txt.lower().startswith("demo.lnk")
          and "windows shortcut" in lnk_low
          and "this file cannot be previewed." in lnk_low
          and "size:" in lnk_low and "modified:" in lnk_low
          and "path:" in lnk_low
          and lnk_labels == ["Run", "Show in File Explorer"]
          and "open with default app" not in lnk_low
          and "binary file" not in lnk_low
          and stat_card_is_styled(),
          repr(lnk_txt[:200]) + f" buttons={lnk_labels}")

    # §128 untrusted + test mode: the card's Run auto-cancels — nothing launches
    clicked = click_lnk_run()
    time.sleep(1.0)
    check("spec027_lnk_untrusted_run_auto_cancel",
          clicked
          and page.locator(".dialog").count() == 0
          and page.locator(".toast").count() == 0
          and not os.path.exists(marker),
          f"clicked={clicked} marker={os.path.exists(marker)}")

    # trusted + test dry-run: the frontend gate lets the click THROUGH and the
    # Rust verb returns Ok without launching (spec-027 D6) — no dialog, no
    # toast, no marker. (The frontend auto-cancel above only covers the
    # untrusted state, so this is the arm that pins the Rust gate.)
    page.locator(".project-tabs .tab").first.click(button="right")
    page.wait_for_selector(".menu [data-menu-id='trust-project']", timeout=4000)
    page.locator(".menu [data-menu-id='trust-project']").dispatch_event("click")
    t_toast = time.time()
    while time.time() - t_toast < 5 and page.locator(".toast").count():
        time.sleep(0.3)
    clicked = click_lnk_run()
    time.sleep(1.5)
    launched = os.path.exists(marker)
    lnk_gate_proven = clicked and not launched
    if launched:
        os.remove(marker)
    check("spec027_lnk_trusted_run_dry_run",
          clicked
          and page.locator(".dialog").count() == 0
          and page.locator(".toast").count() == 0 and not launched,
          f"clicked={clicked} marker={launched}")

    # 0.8.40 — the exe verb dry-runs under the test launcher as well (run.rs
    # launch_executable), and this arm pins THAT gate: still trusted, so the
    # frontend gate lets the click through; no dialog, no toast, the button
    # comes back, and no demo.exe process exists. Both verbs read the SAME
    # gate function, so the click below happens only after the windowless
    # shortcut arm just proved it active in this process — demo.exe is a
    # real console program, the shortcut's target is not. The process list
    # is read by name and never acted on by name (zero-disturbance red
    # line): a stray is reported with its PID, that is all.
    open_file("demo.exe")
    page.wait_for_function(
        "() => { const c = document.querySelector('.stat-host .stat-card');"
        " return !!c && c.innerText.toLowerCase().includes('windows executable'); }",
        timeout=4000)
    time.sleep(0.3)
    clicked = click_exe_run() if lnk_gate_proven else False
    time.sleep(1.5)
    import psutil
    stray = [p.pid for p in psutil.process_iter(["name"])
             if (p.info["name"] or "").lower() == "demo.exe"]
    exe_btn = page.evaluate("""() => {
      const b = document.querySelector('.stat-card .card-actions button');
      return { text: b.innerText.trim(), disabled: b.disabled };
    }""")
    check("p8_exe_card_run_dry_run",
          lnk_gate_proven and clicked
          and page.locator(".dialog").count() == 0
          and page.locator(".toast").count() == 0
          and not stray
          and exe_btn["text"] == "Run" and not exe_btn["disabled"],
          f"gate_proven={lnk_gate_proven} clicked={clicked} stray demo.exe pids={stray} btn={exe_btn}")
    open_file("demo.lnk")  # active tab back to what this block leaves

    # §119 failure path of the shortcut verb: trusted + the .lnk itself
    # vanished before the click -> centered dialog naming the reason.
    fail_lnk = os.path.join(PROJECT, "data", "tmp-lnk-fail.lnk")
    shutil.copyfile(os.path.join(PROJECT, "demo.lnk"), fail_lnk)
    tree_row("data").click()          # collapse ...
    time.sleep(0.3)
    tree_row("data").click()          # ... re-expand re-lists (0.6.4 behavior)
    time.sleep(0.8)
    row_by_title("data/tmp-lnk-fail.lnk").first.click(button="right")
    page.wait_for_selector(".menu [data-menu-id='run']", timeout=4000)
    os.remove(fail_lnk)               # target vanishes before launch
    page.locator(".menu [data-menu-id='run']").dispatch_event("click")
    dlg = page.wait_for_selector(".dialog", timeout=5000)
    dlg_txt = dlg.inner_text()
    ok_geom = page.evaluate("""() => {
      const d = document.querySelector('.dialog').getBoundingClientRect();
      return Math.abs((d.left + d.right) / 2 - innerWidth / 2) < 4
          && Math.abs((d.top + d.bottom) / 2 - innerHeight / 2) < 4;
    }""")
    page.keyboard.press("Escape")
    time.sleep(0.3)
    check("spec027_lnk_launch_failure_dialog",
          "Failed to launch" in dlg_txt and "Not found" in dlg_txt
          and ok_geom and page.locator(".dialog").count() == 0,
          f"txt={dlg_txt!r} centered={ok_geom}")

    # restore: untrust, and let the trust toast clear before spec-009's
    # own toast assertions.
    page.locator(".project-tabs .tab").first.click(button="right")
    page.wait_for_selector(".menu [data-menu-id='untrust-project']", timeout=4000)
    page.locator(".menu [data-menu-id='untrust-project']").dispatch_event("click")
    t_toast = time.time()
    while time.time() - t_toast < 5 and page.locator(".toast").count():
        time.sleep(0.3)

    # --- spec-009 (Phase 9 Watcher): external disk changes refresh the app
    # with NO manual gesture — tree rows appear/vanish (V1), the open viewer
    # swaps content + §82 toast coalescing a burst (V2/V9), a deleted file
    # keeps its §83 card with Close Tab (V3), a rename follows the tab and
    # its pin (V4). Probes live under data/ (already expanded). ---
    def wait_row(title, present, timeout_s=6):
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if (page.locator(f'.file-tree .row[title="{title}"]').count() > 0) == present:
                time.sleep(0.3)  # let follow-up rendering settle
                return True
            time.sleep(0.15)
        return False

    w_probe = os.path.join(PROJECT, "data", "zz-watch-me.txt")
    w_renamed = os.path.join(PROJECT, "data", "zz-renamed.txt")
    for p in (w_probe, w_renamed):
        if os.path.exists(p):
            os.remove(p)

    # V1: file appears in the tree with no click at all.
    with open(w_probe, "w") as f:
        f.write("watch marker A\n")
    check("watcher_tree_auto_add", wait_row("data/zz-watch-me.txt", True))

    # V2 + V9: open it, then TWO writes inside one debounce window ->
    # one reload to the final content, exactly one "✓ ... updated" toast.
    row_by_title("data/zz-watch-me.txt").first.click()
    body_contains("watch marker A")
    time.sleep(0.5)
    with open(w_probe, "w") as f:
        f.write("watch marker B1\n")
    time.sleep(0.12)
    with open(w_probe, "w") as f:
        f.write("watch marker B2\n")
    reloaded = body_contains("watch marker B2", timeout_s=6)
    toasts_seen, first_txt, was = 0, "", False
    t0 = time.time()
    while time.time() - t0 < 3.5:
        has_toast = page.locator(".toast").count() > 0
        if has_toast and not was:
            toasts_seen += 1
            if not first_txt:
                first_txt = page.locator(".toast").inner_text()
        was = has_toast
        time.sleep(0.1)
    check("watcher_active_file_auto_reload",
          reloaded and toasts_seen == 1 and "zz-watch-me.txt updated" in first_txt,
          f"reloaded={reloaded} toasts={toasts_seen} txt={first_txt!r}")

    # V3: delete externally -> tree row vanishes, tab keeps its §83 card,
    # Close Tab really closes it.
    os.remove(w_probe)
    deleted_card = body_contains("This file has been deleted.", timeout_s=6)
    row_gone = wait_row("data/zz-watch-me.txt", False)
    close_btn = page.locator(".stat-card button", has_text="Close Tab")
    has_close = close_btn.count() == 1
    n_before = tab_count()
    if has_close:
        close_btn.first.click()
        time.sleep(0.4)
    check("watcher_deleted_tab_state",
          deleted_card and row_gone and has_close and tab_count() == n_before - 1,
          f"card={deleted_card} row={row_gone} close={has_close} "
          f"tabs={n_before}->{tab_count()}")

    # V4: recreate, open, PIN, rename externally -> same tab follows the
    # new name (title + active + pin), content survives the retarget.
    with open(w_probe, "w") as f:
        f.write("rename me\n")
    if not wait_row("data/zz-watch-me.txt", True):
        row_by_title("data").first.click(); time.sleep(0.3)
        row_by_title("data").first.click(); time.sleep(0.8)  # manual fallback
        wait_row("data/zz-watch-me.txt", True)
    row_by_title("data/zz-watch-me.txt").first.click()
    body_contains("rename me")
    time.sleep(0.4)
    page.locator(".file-tab.active").click(button="right")
    page.locator(".menu button", has_text="Pin Tab").click()
    time.sleep(0.3)
    os.rename(w_probe, w_renamed)
    renamed_ok, pinned_kept, content_kept = False, False, False
    deadline = time.time() + 6
    while time.time() < deadline:
        active = page.locator(".file-tab.active")
        if active.count() and "zz-renamed.txt" in active.inner_text():
            renamed_ok = True
            pinned_kept = page.locator(".file-tab.active .pin").count() == 1
            content_kept = "rename me" in page.locator(".viewer-body").inner_text()
            break
        time.sleep(0.15)
    check("watcher_rename_follows_tab",
          renamed_ok and pinned_kept and content_kept,
          f"renamed={renamed_ok} pin={pinned_kept} content={content_kept}")

    # cleanup: close the pinned probe tab, remove the renamed file, let the
    # watcher take the row away on its own (second auto-remove sighting).
    press("w")
    time.sleep(0.4)
    os.remove(w_renamed)
    check("watcher_tree_auto_remove", wait_row("data/zz-renamed.txt", False))

    # --- Phase 10 opener-scope fence (spec-011 S2): the renderer must NOT
    # hold a direct "open any path / any URL" capability — only http(s)
    # open_url survives (MarkdownViewer links). Both probes assert the
    # REJECTION (nothing may open on the desktop).
    denied = page.evaluate("""async () => {
        const invoke = window.__TAURI_INTERNALS__.invoke;
        const out = { path: false, fileUrl: false };
        try {
            await invoke('plugin:opener|open_path',
                { path: 'C:\\\\Windows', with: null });
        } catch (e) { out.path = String(e).length > 0; }
        try {
            await invoke('plugin:opener|open_url',
                { url: 'file:///C:/Windows/notepad.exe', with: null });
        } catch (e) { out.fileUrl = String(e).length > 0; }
        return out;
    }""")
    check("p10_opener_open_path_denied", bool(denied and denied.get("path")),
          "open_path unexpectedly allowed (capability leak)")
    check("p10_opener_file_url_denied", bool(denied and denied.get("fileUrl")),
          "open_url file:// unexpectedly allowed (scope leak)")

    # --- 0.8.6 guard (owner 2026-10-17): a write into a NON-active project
    # (the away fixture seeded at launch) must be visible right after
    # switching back — with NO expand gesture. On the old build the tree
    # served the stale cached level; the file only appeared after a manual
    # collapse/re-expand. ---
    with open(os.path.join(AWAY_B, "sub", "away-write.md"), "w",
              encoding="utf-8") as f:
        f.write("# written while away\n")
    time.sleep(1.5)  # debounce + margin; only the ACTIVE project is watched
    page.locator(".project-tabs .tab", has_text="aiv-p3-away").first.click()
    time.sleep(1.5)  # switch-in refresh lane
    seed_n = page.locator(".file-tree .row .name", has_text="seed.txt").count()
    away_n = page.locator(
        ".file-tree .row .name", has_text="away-write.md").count()
    check("away_write_visible_on_switch_back",
          seed_n == 1 and away_n == 1, f"seed={seed_n} away={away_n}")

    # --- 0.8.22 guards (owner 2026-11-07 report): an article edited while
    # its project was NOT the active one kept showing the OLD version after
    # switching back — the watcher covers only the ACTIVE project (§77) and
    # the switch-in refresh refreshed the TREE (0.8.6) but never the open
    # tabs' content. Guard 1 pins the switch-in catch-up itself; Guard 2
    # pins the ↻ button as an independent path (the watcher is stubbed off
    # so the auto-reload lane cannot mask a button regression). ---
    open_file("seed.txt")
    seed_on_disk = os.path.join(AWAY_B, "sub", "seed.txt")
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.8)
    with open(seed_on_disk, "w", encoding="utf-8") as f:
        f.write("AWAY-RELOAD-MARK-1\n")
    time.sleep(0.6)  # no watcher on the away project — nothing to wait FOR
    page.locator(".project-tabs .tab", has_text="aiv-p3-away").first.click()
    check("away_content_reloaded_on_switch_back",
          body_contains("AWAY-RELOAD-MARK-1"),
          "viewer still shows the pre-edit content after switching back")

    # Guard 2: the ↻ button must re-read open tabs ON ITS OWN. Killing the
    # watcher via the real stop_project_watch is enough — the watcher only
    # comes back when a project switch re-runs the start effect, and this
    # guard does NOT switch (stubbing invoke is a dead end: the property
    # is a non-writable own-slot placeholder, the real fn lives on the
    # prototype chain). Edit → the stale content must SURVIVE the wait
    # (proves the watcher is really off) → one ↻ click brings the new text.
    page.evaluate(
        "() => window.__TAURI_INTERNALS__.invoke('stop_project_watch')")
    time.sleep(0.6)
    with open(seed_on_disk, "w", encoding="utf-8") as f:
        f.write("REFRESH-BUTTON-MARK-2\n")
    time.sleep(1.2)
    stub_kept_stale = "REFRESH-BUTTON-MARK-2" not in \
        page.locator(".viewer-body").inner_text()
    page.locator(".header-icon.refresh").click()
    check("refresh_button_reloads_open_tab",
          stub_kept_stale and body_contains("REFRESH-BUTTON-MARK-2"),
          f"watcher_off_effective={stub_kept_stale}")
    # Revive the watcher with one project round-trip. Stay on the away
    # project — the 0.8.7 properties guard below needs its tree.
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.6)
    page.locator(".project-tabs .tab", has_text="aiv-p3-away").first.click()
    time.sleep(0.6)

    # 0.8.7: same dialog on a REAL git repo → the history section lists
    # the fixture's commit for seed.txt.
    tree_row("seed.txt").click(button="right")
    page.locator(".menu [data-menu-id='properties']").dispatch_event("click")
    page.wait_for_selector(".props-dialog .props-history .props-hist-row")
    rows = page.locator(".props-dialog .props-hist-row").count()
    subj = page.locator(
        ".props-dialog .props-hist-row .subject").first.inner_text().strip()
    # 0.8.8 (owner 2026-10-17): no per-row author line — his own name
    # under every entry was noise ("我看下面都有一个 WZZ").
    author_n = page.locator(".props-dialog .props-hist-row .author").count()
    check("properties_dialog_git_history",
          rows >= 1 and subj == "seed commit" and author_n == 0,
          f"rows={rows} subj={subj!r} authors={author_n}")
    page.locator(".props-dialog button", has_text="Close").click()
    # Back to the main fixture: leave the suite's world as it found it.
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.5)

    # --- spec-018 (owner 2026-11-05 report): markdown link jumps must land
    # CANONICAL — ../ links used to break the tree reveal AND leak
    # `docs\..\` into Copy Absolute Path (one dirty-join root cause). A
    # pinned tab exists from the earlier recycle guards, so link-opens
    # RECYCLE the active unpinned slot; every round re-opens guide.md from
    # the tree instead of trusting its tab to survive. ---
    if page.locator('.row[title="src"]').first.get_attribute("aria-expanded") == "true":
        page.locator('.row[title="src"]').first.click()
        time.sleep(0.4)
    expand("docs")
    open_file("guide.md")
    page.locator(".markdown-viewer .rendered a", has_text="deep main").click()
    link_opened = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".file-tab.active .name").count() and \
           page.locator(".file-tab.active .name").inner_text() == "main.py":
            link_opened = True
            break
    time.sleep(0.5)
    deep_row = page.locator('.row[title="src/main.py"]')
    src_row = page.locator('.row[title="src"]')
    check("md_link_reveals_in_tree",
          link_opened and deep_row.count() == 1
          and "selected" in (deep_row.first.get_attribute("class") or "")
          and src_row.first.get_attribute("aria-expanded") == "true",
          f"tab={link_opened} row={deep_row.count()}")

    # Same file via link AND via tree click → ONE tab (dirty rels used to
    # open a second one under a different key).
    n_before = tab_count()
    tree_row("main.py").click()
    time.sleep(0.6)
    check("md_link_tab_dedup", tab_count() == n_before,
          f"{n_before} -> {tab_count()}")

    # Copy Absolute Path off the LINK-OPENED file's tab menu — the very
    # surface that used to carry `docs\..\` into the clipboard.
    dismiss_toast()
    page.locator(".file-tab.active").click(button="right")
    page.locator(".menu [data-menu-id='copy-abs']").dispatch_event("click")
    link_abs_toast = page.wait_for_selector(".toast").inner_text().strip()
    check("md_link_copy_abs_clean",
          ".." not in link_abs_toast
          and link_abs_toast.count('"') == 2
          and "src\\main.py" in link_abs_toast,
          repr(link_abs_toast))
    dismiss_toast()

    # %20-decoded href opens the spaced file; fragment strips.
    open_file("guide.md")
    page.locator(".markdown-viewer .rendered a", has_text="spaced").click()
    spaced_ok = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".file-tab.active .name").count() and \
           page.locator(".file-tab.active .name").inner_text() == "my file.md":
            spaced_ok = True
            break
    check("md_link_percent20_opens", spaced_ok, f"tab={spaced_ok}")
    open_file("guide.md")
    page.locator(".markdown-viewer .rendered a", has_text="anchored").click()
    anchor_ok = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".file-tab.active .name").count() and \
           page.locator(".file-tab.active .name").inner_text() == "README.md":
            anchor_ok = True
            break
    check("md_link_anchor_stripped", anchor_ok, f"tab={anchor_ok}")

    # 0.8.20 (owner 2026-11-05): the reveal scroll must CENTER the target
    # row, not park it on the viewport rim ("nearest" did). Deterministic
    # setup: clamp the tree viewport to 300px (flex grows past it, so
    # max-height it). Target = "my file.md" under docs/: deep enough that
    # 30+ rows follow it, so a centered reveal lands its mid-row at the
    # viewport mid-line with no scroll clamping (the LIST TAIL would clamp
    # to the bottom edge no matter what — same as VS Code, accepted).
    open_file("guide.md")
    page.evaluate("""() => {
        const t = document.querySelector('.file-tree');
        t.style.maxHeight = '300px';
        t.scrollTop = 0;
    }""")
    time.sleep(0.3)
    page.locator(".markdown-viewer .rendered a", has_text="spaced").click()
    centered = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".file-tab.active .name").count() and \
           page.locator(".file-tab.active .name").inner_text() == "my file.md":
            centered = True
            break
    time.sleep(0.6)  # reveal effect + center scroll settle
    center_geo = page.evaluate("""() => {
        const t = document.querySelector('.file-tree');
        const r = t.querySelector('.row[title="docs/my file.md"]');
        if (!r) return null;
        const tr = t.getBoundingClientRect(), rr = r.getBoundingClientRect();
        return { mid: tr.top + tr.height / 2 - (rr.top + rr.height / 2),
                 h: tr.height, scrolled: t.scrollTop };
    }""")
    page.evaluate(
        "() => { document.querySelector('.file-tree').style.maxHeight = ''; }")
    check("md_link_reveal_centers_row",
          centered and center_geo is not None
          and center_geo["h"] <= 300 and center_geo["scrolled"] > 0
          and abs(center_geo["mid"]) <= 20,
          f"tab={centered} geo={center_geo}")

    # spec-018 B: link into a system-generated folder with the toggle OFF —
    # the chain (node_modules → dep → file) shows while the file is open,
    # hides again once its tab closes (owner: 查看期间临时显示,关闭即消失).
    page.locator(".project-tabs .tab", has_text="aiv-p3-away").first.click()
    time.sleep(0.8)
    open_file("linking.md")
    page.locator(".markdown-viewer .rendered a", has_text="dep readme").click()
    dep_opened = False
    for _ in range(40):
        time.sleep(0.15)
        if page.locator(".file-tab.active .name").count() and \
           page.locator(".file-tab.active .name").inner_text() == "README.md":
            dep_opened = True
            break
    time.sleep(0.5)
    nm_row = page.locator('.row[title="node_modules"]')
    dep_file_row = page.locator('.row[title="node_modules/dep/README.md"]')
    check("md_link_hidden_chain_shows",
          dep_opened and nm_row.count() == 1
          and nm_row.first.get_attribute("aria-expanded") == "true"
          and dep_file_row.count() == 1,
          f"tab={dep_opened} nm={nm_row.count()} dep={dep_file_row.count()}")

    # Closing that tab (its own Close item — first "Close" in DOM order)
    # removes the whole temp-display chain from the tree.
    page.locator(".file-tab.active").click(button="right")
    page.locator(".menu button", has_text="Close").first.click()
    time.sleep(0.6)
    check("md_link_hidden_chain_hides_on_close",
          page.locator('.row[title="node_modules"]').count() == 0,
          "node_modules row still visible after close")
    # Tidy: close linking.md too, back to the main fixture.
    page.locator(".file-tab", has_text="linking.md").first.click(button="right")
    page.locator(".menu button", has_text="Close").first.click()
    time.sleep(0.4)
    page.locator(".project-tabs .tab", has_text="AIV-TestProject").first.click()
    time.sleep(0.5)

    # ---- spec-020 (owner 2026-11-08 "都加"): math + mermaid rendering ----
    # The engines are LAZY (memory rule, V1.5 §6): a session that has only
    # seen math-free documents must have fetched NEITHER the katex chunk
    # nor any mermaid chunk; the demo document then lights formulas and
    # diagrams together, and the broken-diagram file proves a syntax error
    # stays local (good block renders, broken block flagged, source kept).
    def res_count(substr):
        return page.evaluate(
            "s => performance.getEntriesByType('resource')"
            ".filter(e => e.name.includes(s)).length", substr)

    def wait_count(sel, want, timeout_s):
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if page.locator(sel).count() >= want:
                return True
            time.sleep(0.25)
        return False

    open_file("README.md")
    time.sleep(0.8)
    check("spec020_engines_not_loaded_for_plain_docs",
          res_count("katex") == 0 and res_count("mermaid") == 0,
          f"katex={res_count('katex')} mermaid={res_count('mermaid')}")

    expand("docs")
    open_file("math-mermaid-demo.md")
    ok_math = wait_count(".rendered .katex-display", 4, 20)
    inline = page.locator(".rendered .katex").count()
    ok_diag = wait_count(".rendered .mermaid-block svg", 3, 25)
    body_text = page.locator(".rendered").inner_text()
    currency_literal = "$50" in body_text and "$70" in body_text
    py_still_colored = page.locator(
        ".rendered pre code .hljs-keyword").count() >= 1
    check("spec020_demo_renders_math_and_diagrams",
          ok_math and inline >= 4 and ok_diag
          and currency_literal and py_still_colored,
          f"math={ok_math} inline={inline} diag={ok_diag} "
          f"curr={currency_literal} py={py_still_colored}")
    res_diag = page.evaluate("""() => {
        const rs = performance.getEntriesByType('resource');
        return { total: rs.length,
                 last: rs.slice(-6).map(e => e.name.split('/').pop()) };
    }""")
    check("spec020_engines_loaded_on_demand",
          res_count("katex") >= 1 and res_count("mermaid") >= 1,
          f"katex={res_count('katex')} mermaid={res_count('mermaid')} "
          f"diag={res_diag}")

    expand("edge-cases")
    open_file("mermaid-broken.md")
    err_flagged = wait_count(".rendered .mermaid-block.mermaid-error", 1, 15)
    good_svg = wait_count(".rendered .mermaid-block svg", 1, 10)
    check("spec020_mermaid_error_stays_local",
          err_flagged and good_svg
          and page.locator(".rendered .mermaid-block").count() == 2,
          f"err={err_flagged} good={good_svg}")
    open_file("README.md")

    # --- spec-023: the title bar carries the running version. The NATIVE
    # title is the user-visible truth (0.8.34 shipped a bare title bar
    # while the DOM twin looked right — setTitle was permission-denied and
    # silently swallowed; 返修: the guard now reads the real window text
    # via win32 and only treats the DOM value as a secondary check).
    conf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "..", "src-tauri", "tauri.conf.json")
    with open(conf_path, encoding="utf-8") as f:
        conf_version = json.load(f)["version"]
    want_title = f"AI Project Viewer {conf_version}"

    def main_window_titles():
        """Titles of the pid's windows that carry the app name — the real
        main window (hidden or not), excluding the -siw launch trampoline
        and IME helpers. Empty list = the setTitle never landed."""
        user32 = ctypes.windll.user32
        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p,
                                     ctypes.c_void_p)
        out = []

        def cb(hwnd, _):
            owner = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == proc.pid:
                buf = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(hwnd, buf, 256)
                if buf.value.startswith("AI Project Viewer"):
                    out.append(buf.value)
            return True

        user32.EnumWindows(WNDPROC(cb), 0)
        return out

    native_titles = main_window_titles()
    check("spec023_native_title_carries_version",
          native_titles == [want_title],
          f"native={native_titles!r} want={want_title!r}")
    check("spec023_dom_title_carries_version",
          page.title() == want_title,
          f"dom={page.title()!r} want={want_title!r}")

# --- spec-025 (owner 2026-12-05): equal-width project tabs, hidden strip
# scrollbars, a wheel scrolls a strip sideways. spec025_tabs.py launches its
# own instances with their own state files — the instance above must keep
# its exact tab set for every guard before this line. `check` is shared, so
# the counts merge into one verdict.
aivlaunch.kill_tree(proc)  # main instance done; its atexit _cleanup is a no-op now
spec025_tabs.run(check)

# --- spec-027 (owner 2026-12-17): a .lnk tab persisted as "binary" by an
# older build must restore as the info card (D4). Own instance — it needs
# tabs already persisted at boot; `check` is shared, counts merge.
spec027_lnk.run(check)

# --- spec-028 N5 (2026-12-19): no instance this run launched was ever the
# foreground window. aivlaunch.watch_foreground samples the first seconds of
# every launch; the list is module-global, so this covers the instances
# spec025 / spec027 started too. (Found by the idle-CPU watcher's foreground
# log: every test launch of 2026-12-19 took the foreground for its lifetime.)
check("test_instances_never_foreground", not aivlaunch.foreground_violations(),
      "; ".join(aivlaunch.foreground_violations()))

print(json.dumps(results, indent=1, ensure_ascii=False))
print("VERDICT:", "PASS" if not FAIL else f"FAIL ({len(FAIL)}): {FAIL}")
