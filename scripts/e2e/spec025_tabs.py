# -*- coding: utf-8 -*-
"""spec-025 guards (owner 2026-12-05): equal-width project tabs, hidden
strip scrollbars, a wheel scrolls a strip sideways — plus the git tab
indicator fix found on the way (an inactive project's first scan was
discarded, so its tab stayed icon-less until clicked).

Three isolated launches against throwaway %TEMP% project folders — the
phase3 main instance must keep its exact tab set (dozens of its guards
click .tab.first or the active tab by position), and these guards need
controlled project NAMES (a tab's name is its folder's basename, resolved
Rust-side — never read from the state file):

  3 projects   two clean git repos (check icon on the tab) + one plain
               folder (no icon); QuantTrading is the ruler name and starts
               active (bold). Its 14 seeded long-name files overflow the
               file strip. Nothing is clicked before the indicator check.
  10 projects  the squeeze zone at the default 1280px window: every tab
               narrows by the same number of pixels, nothing overflows.
  30 projects  past the content floor: the project strip overflows and
               only the wheel reaches what is hidden.

phase3-suite.py imports run() and calls it after its own instance; run
alone with `pywork python scripts\\e2e\\spec025_tabs.py`. Set
AIV_SPEC025_SHOTS=<dir> to also save the visual-review screenshots
(paper + glacier, 3-tab and 10-tab strips).

All process/window handling goes through aivlaunch (owner isolation).
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

import aivlaunch

EXE = os.path.join(os.path.dirname(__file__), "..", "..",
                   "src-tauri", "target", "release", "ai-project-viewer.exe")
TABS_BASE = os.path.join(os.environ["TEMP"], "aiv-p3-tabs")
SHOTS = os.environ.get("AIV_SPEC025_SHOTS")
LONG_FILES = ["a-very-long-file-name-number-%02d.md" % i for i in range(1, 15)]
TEN_NAMES = ["MyProxy", "QuantTrading", "AgentZero", "AgentCopernicus",
             "WordsStudy", "ListeningMaster", "VoicePrompt", "DataPipeline",
             "NoteArchive", "ScratchPad"]
# The project bar's end inset = --tab-pad (0.8.40: the Update button used to
# sit flush on the window edge). Read from the bar in TABS_GEO; pinned here
# so a stray style change cannot move the button silently.
END_INSET = 12


def rmtree(path):
    """rmtree that also clears git's read-only object bits — Windows refuses
    to unlink them, and an ignore_errors rmtree leaves the tree half
    standing (lessons L28)."""
    def onexc(fn, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        fn(p)

    if os.path.exists(path):
        shutil.rmtree(path, onexc=onexc)


def tabs_project(scenario, dirname, files=(), git=False):
    """Throwaway project folder whose basename IS the tab name."""
    root = os.path.join(TABS_BASE, scenario, dirname)
    os.makedirs(root)
    if not files:
        files = ("README.md",)  # a repo with nothing to commit fails `git commit`
    for fn in files:
        with open(os.path.join(root, fn), "w", encoding="utf-8") as f:
            f.write("# %s\n" % fn)
    if git:
        # A clean repo shows the check icon on its tab; a plain folder shows none.
        ident = ["-c", "user.email=e2e@example.com", "-c", "user.name=e2e"]
        for args in (["init", "-q", "-b", "main"], ["add", "-A"],
                     ["commit", "-q", "-m", "seed"]):
            subprocess.run(["git", "-C", root, *ident, *args],
                           check=True, capture_output=True)
    return root


def tabs_state(pid, root, open_files=()):
    return {
        "id": pid, "name": os.path.basename(root), "rootPath": root,
        "expandedFolders": [], "openFiles": [
            {"relativePath": f, "viewerType": "markdown"} for f in open_files],
        "sidebarMode": "files", "sidebarWidth": 260,
        "trustedForExecution": False,
        "fileTreePreferences": {"foldersFirst": True, "pinnedItems": {}},
    }


def run_instance(projects, active_id, port, fn):
    state = os.path.join(os.environ["TEMP"], "aiv-p3-tabs-%d.json" % port)
    with open(state, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "projects": projects,
                   "activeProjectId": active_id, "settings": {}}, f)
    # project="" -> no AIV_TEST_PROJECT auto-add: the seeded file is the tab set.
    inst = aivlaunch.launch(os.path.abspath(EXE), "", state, port,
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
                        "http://127.0.0.1:%d" % port)
                    break
                except Exception:
                    time.sleep(0.5)
            pg = br.contexts[0].pages[0]
            pg.wait_for_selector(".file-tree", timeout=25000)
            fn(pg)
            br.close()
    finally:
        aivlaunch.kill_tree(inst)


TABS_GEO = """() => {
    const strip = document.querySelector('.project-tabs');
    const sr = strip.getBoundingClientRect();
    const tabs = [...strip.querySelectorAll('.tab')].map(t => {
        const r = t.getBoundingClientRect();
        const name = t.querySelector('.tab-name');
        const nr = name.getBoundingClientRect();
        const av = t.querySelector('.avatar').getBoundingClientRect();
        const svg = t.querySelector('.git-state svg');
        const ir = svg ? svg.getBoundingClientRect() : null;
        const range = document.createRange();
        range.selectNodeContents(name);
        const cs = getComputedStyle(name);
        return { name: name.textContent, title: t.title,
                 active: t.classList.contains('active'),
                 w: r.width,
                 nameW: nr.width, textW: range.getBoundingClientRect().width,
                 sw: name.scrollWidth, cw: name.clientWidth,
                 avW: av.width, avH: av.height,
                 iconW: ir ? ir.width : null, iconH: ir ? ir.height : null,
                 iconRight: ir ? r.right - ir.right : null,
                 ellipsis: cs.textOverflow, ox: cs.overflowX };
    });
    const addEl = strip.querySelector('button.add');
    const addSvg = addEl.querySelector('svg').getBoundingClientRect();
    const add = addEl.getBoundingClientRect();
    const upd = strip.querySelector('.update-btn').getBoundingClientRect();
    const fs = document.querySelector('.file-tabs');
    const fr = fs ? fs.getBoundingClientRect() : null;
    return { innerW: window.innerWidth,
             stripL: sr.left, stripR: sr.right, stripH: sr.height,
             scrollW: strip.scrollWidth, clientW: strip.clientWidth,
             scrollLeft: strip.scrollLeft,
             padEnd: parseFloat(getComputedStyle(strip).paddingInlineEnd),
             sbw: getComputedStyle(strip).scrollbarWidth,
             htmlSbw: getComputedStyle(document.documentElement).scrollbarWidth,
             tabs,
             add: { l: add.left, r: add.right, w: add.width,
                    svgW: addSvg.width, svgH: addSvg.height },
             upd: { l: upd.left, r: upd.right, w: upd.width, h: upd.height },
             file: fr ? { h: fr.height, scrollW: fs.scrollWidth,
                          clientW: fs.clientWidth,
                          sbw: getComputedStyle(fs).scrollbarWidth,
                          x: fr.left, y: fr.top, w: fr.width } : null };
}"""


def tab_by(g, name):
    return next(t for t in g["tabs"] if t["name"] == name)


def fits(t):
    return t["sw"] <= t["cw"] + 0.5 and t["textW"] <= t["nameW"] + 0.5


def set_theme(pg, theme):
    pg.click('button[title="Settings"]')
    pg.locator('input[name="theme"][value="%s"]' % theme).check()
    pg.click('button[title="Settings"]')
    time.sleep(0.5)


def take_shots(pg, tag):
    """Visual-review evidence (testing.md §2.3-6): both themes, full window
    plus a top-band crop so the two tab rows read at native resolution."""
    if not SHOTS:
        return
    os.makedirs(SHOTS, exist_ok=True)
    inner_w = pg.evaluate("() => window.innerWidth")
    for theme in ("paper", "glacier"):
        set_theme(pg, theme)
        pg.screenshot(path=os.path.join(SHOTS, "%s-%s.png" % (tag, theme)))
        pg.screenshot(
            path=os.path.join(SHOTS, "%s-%s-top.png" % (tag, theme)),
            clip={"x": 0, "y": 0, "width": inner_w, "height": 150})
    set_theme(pg, "paper")


def corner_shot(pg, tag):
    """Top-right corner at native resolution: the Update button and the
    bar's end inset (visual-review evidence for 0.8.40)."""
    if not SHOTS:
        return
    os.makedirs(SHOTS, exist_ok=True)
    inner_w = pg.evaluate("() => window.innerWidth")
    pg.screenshot(
        path=os.path.join(SHOTS, "%s-corner.png" % tag),
        clip={"x": inner_w - 420, "y": 0, "width": 420, "height": 90})


def update_inset_ok(g):
    """Both bar-end controls sit inside the bar, and the Update button's
    right edge is exactly END_INSET from the bar's right edge."""
    return (g["add"]["r"] <= g["upd"]["l"] + 0.5
            and abs(g["padEnd"] - END_INSET) < 0.5
            and abs(g["stripR"] - g["upd"]["r"] - END_INSET) < 1)


def scenario_three(pg, check, roots):
    # Git indicator at startup, NO click first: every project's first scan
    # must land while the project is still inactive. Until 2026-12-05 only
    # the active project's did (gitStore.projectGitState returned the raw
    # object, never identical to the store's proxy → fetchInto discarded the
    # first result); the owner's WordsStudy tab showed no ● for 116
    # uncommitted changes until he clicked it.
    def icon_states():
        return pg.evaluate("""() => Object.fromEntries(
            [...document.querySelectorAll('.project-tabs .tab')].map(t => [
                t.querySelector('.tab-name').textContent,
                t.querySelector('.git-state')?.getAttribute('data-state') ?? null]))""")

    # Wait for EVERY project that is expected to show an icon (the two git
    # repos; MyProxy shows none, so there is nothing to wait for). Waiting
    # for one and asserting on the other made the check a race on git-status
    # latency across real repos — 2026-12-19 QuantTrading's scan landed a
    # moment after AgentCopernicus's on a busy desktop and the guard went
    # red twice (its geometry twin reads the same `icons`).
    def icons_landed(s):
        return s.get("AgentCopernicus") is not None and s.get("QuantTrading") is not None

    t_wait = time.time()
    states = icon_states()
    while not icons_landed(states) and time.time() - t_wait < 15:
        time.sleep(0.1)
        states = icon_states()
    took = round(time.time() - t_wait, 2)
    # the icon decides the name box (87 vs 107px) for the geometry below
    icons = states == {"QuantTrading": "clean", "AgentCopernicus": "clean", "MyProxy": None}
    check("git_indicator_lands_without_activation",
          icons,
          "states=%s after %.1fs" % (states, took))
    time.sleep(0.3)
    g = pg.evaluate(TABS_GEO)
    ws = [t["w"] for t in g["tabs"]]
    check("spec025_tabs_equal_width",
          len(ws) == 3 and max(ws) - min(ws) < 0.5,
          "widths=%s" % [round(w, 2) for w in ws])
    check("spec025_tab_width_160",
          g["scrollW"] <= g["clientW"] + 1 and all(abs(w - 160) < 0.5 for w in ws),
          "tabs=%s scrollW=%s clientW=%s" % (
              [round(w, 2) for w in ws], g["scrollW"], g["clientW"]))

    # The ruler name must fit in BOTH weights: the active tab is bold and
    # wider than the same name at rest. QuantTrading is re-activated right
    # after — the file strip below shows the ACTIVE project's tabs.
    bold = tab_by(g, "QuantTrading")
    pg.locator(".project-tabs .tab", has_text="MyProxy").first.click()
    time.sleep(0.5)
    g = pg.evaluate(TABS_GEO)
    normal = tab_by(g, "QuantTrading")
    check("spec025_ruler_name_fits_normal_and_active",
          bold["active"] and not normal["active"]
          and fits(bold) and fits(normal),
          "bold text=%.2f box=%.2f | normal text=%.2f box=%.2f" % (
              bold["textW"], bold["nameW"], normal["textW"], normal["nameW"]))
    pg.locator(".project-tabs .tab", has_text="QuantTrading").first.click()
    time.sleep(0.5)
    g = pg.evaluate(TABS_GEO)

    long = tab_by(g, "AgentCopernicus")
    check("spec025_long_name_ellipsizes",
          long["ellipsis"] == "ellipsis" and long["ox"] == "hidden"
          and long["sw"] > long["cw"] + 1 and long["name"] == "AgentCopernicus",
          "text=%.2f box=%.2f sw=%s cw=%s ellipsis=%s" % (
              long["textW"], long["nameW"], long["sw"], long["cw"],
              long["ellipsis"]))
    check("spec025_avatar_and_status_not_crushed",
          icons
          and all(abs(t["avW"] - 20) < 0.5 and abs(t["avH"] - 20) < 0.5
                  for t in g["tabs"])
          and all(t["iconW"] is None or (t["iconW"] >= 11 and t["iconH"] >= 11)
                  for t in g["tabs"]),
          "icons=%s avatars=%s status=%s" % (
              icons, [round(t["avW"], 1) for t in g["tabs"]],
              [t["iconW"] and round(t["iconW"], 1) for t in g["tabs"]]))

    # Hover tooltip: FULL name on line one (the tab itself may ellipsize),
    # root path on line two.
    def title_ok(t):
        lines = t["title"].split("\n")
        return (len(lines) == 2 and lines[0] == t["name"]
                and os.path.normcase(lines[1]) == os.path.normcase(roots[t["name"]]))

    check("spec025_hover_title_name_then_path",
          all(title_ok(t) for t in g["tabs"]),
          str([(t["name"], t["title"]) for t in g["tabs"] if not title_ok(t)]))

    # Status icon hugs the right edge; the name box is whatever the fixed
    # tab width leaves (160 - 12 - 12 - 1 - 20 - 8, minus 8 + 12 with an icon).
    with_icon = [t for t in g["tabs"] if t["iconRight"] is not None]
    no_icon = [t for t in g["tabs"] if t["iconRight"] is None]
    check("spec025_status_icon_right_aligned",
          len(with_icon) == 2 and len(no_icon) == 1
          and all(abs(t["iconRight"] - 13) < 0.6 and abs(t["nameW"] - 87) < 0.6
                  for t in with_icon)
          and all(abs(t["nameW"] - 107) < 0.6 for t in no_icon),
          "iconRight=%s nameW=%s" % (
              [round(t["iconRight"], 2) for t in with_icon],
              [round(t["nameW"], 2) for t in g["tabs"]]))

    check("spec025_plus_and_update_in_strip",
          update_inset_ok(g)
          and g["add"]["svgW"] >= 15 and g["add"]["svgH"] >= 15
          and g["upd"]["w"] > 60,
          str({"add": g["add"], "upd": g["upd"], "stripR": g["stripR"],
               "padEnd": g["padEnd"]}))
    corner_shot(pg, "tabs3")

    # 0.7.18 fix restored (D5): no scrollbar on the viewport or either strip.
    f = g["file"]
    check("spec025_scrollbars_hidden",
          g["htmlSbw"] == "none" and g["sbw"] == "none" and f is not None
          and f["sbw"] == "none" and abs(f["h"] - 28) < 0.6
          and f["scrollW"] > f["clientW"] + 200,
          "html=%s project=%s file=%s fileH=%s" % (
              g["htmlSbw"], g["sbw"], f and f["sbw"], f and round(f["h"], 2)))

    # File tab row is untouched (owner pick ③): same clamp, same tooltip.
    ft = pg.evaluate("""() => {
        const tabs = [...document.querySelectorAll('.file-tab')];
        const t0 = tabs[0], n0 = t0.querySelector('.name');
        return { n: tabs.length, maxW: getComputedStyle(t0).maxWidth,
                 shrink: getComputedStyle(t0).flexShrink,
                 ellipsis: getComputedStyle(n0).textOverflow,
                 closeW: t0.querySelector('.close svg').getBoundingClientRect().width,
                 tabs: tabs.map(t => { const n = t.querySelector('.name');
                     return { title: t.title, nameTitle: n.title,
                              w: t.getBoundingClientRect().width,
                              sw: n.scrollWidth, cw: n.clientWidth }; }) };
    }""")
    check("spec025_file_tabs_unchanged",
          ft["n"] == len(LONG_FILES) and ft["maxW"] == "160px"
          and ft["shrink"] == "0" and ft["ellipsis"] == "ellipsis"
          and ft["closeW"] >= 11
          and all(t["title"] == t["nameTitle"] and t["title"] in LONG_FILES
                  and abs(t["w"] - 160) < 0.6 and t["sw"] > t["cw"] + 1
                  for t in ft["tabs"]),
          "n=%s maxW=%s shrink=%s widths=%s" % (
              ft["n"], ft["maxW"], ft["shrink"],
              sorted({round(t["w"], 1) for t in ft["tabs"]})))

    # Trusted CDP wheel over the overflowing file strip (D4): down = right.
    fs_box = pg.evaluate("""() => {
        const bar = document.querySelector('.file-tabs');
        bar.scrollLeft = 0;
        const r = bar.getBoundingClientRect();
        return { x: r.left, y: r.top, w: r.width, h: r.height };
    }""")
    pg.mouse.move(fs_box["x"] + fs_box["w"] / 2, fs_box["y"] + fs_box["h"] / 2)
    pg.mouse.wheel(0, 200)
    time.sleep(0.4)
    after = pg.evaluate("() => document.querySelector('.file-tabs').scrollLeft")
    pg.mouse.wheel(0, -200)
    time.sleep(0.4)
    back = pg.evaluate("() => document.querySelector('.file-tabs').scrollLeft")
    check("spec025_file_strip_wheel_scrolls",
          150 < after <= 200.5 and abs(back) < 1,
          "scrollLeft 0 -> %s -> %s" % (after, back))

    # The wheel is claimed ONLY when the strip can move that way.
    hj = pg.evaluate("""() => {
        const fire = (el, init) => {
            const before = el.scrollLeft;
            const e = new WheelEvent('wheel', Object.assign(
                { bubbles: true, cancelable: true }, init));
            el.dispatchEvent(e);
            return e.defaultPrevented ? 'prevented'
                 : (el.scrollLeft !== before ? 'moved' : 'untouched');
        };
        const ps = document.querySelector('.project-tabs');  // 3 tabs: nothing to scroll
        const fs = document.querySelector('.file-tabs');     // 14 tabs: scrollable
        fs.scrollLeft = 0;
        const upAtStart = fire(fs, { deltaY: -120 });
        const down = fire(fs, { deltaY: 120 });
        const sideways = fire(fs, { deltaX: 120 });
        fs.scrollLeft = fs.scrollWidth;
        const downAtEnd = fire(fs, { deltaY: 120 });
        fs.scrollLeft = 0;
        return { fixed: fire(ps, { deltaY: 120 }), upAtStart, down, sideways, downAtEnd };
    }""")
    check("spec025_wheel_not_hijacked",
          hj == {"fixed": "untouched", "upAtStart": "untouched", "down": "prevented",
                 "sideways": "untouched", "downAtEnd": "untouched"},
          str(hj))

    take_shots(pg, "tabs3")  # QuantTrading active (bold)


def scenario_squeeze(pg, check):
    """10 projects at 1280px: the squeeze zone — every tab gives up the
    same number of pixels, the strip does not overflow."""
    time.sleep(0.5)
    g = pg.evaluate(TABS_GEO)
    ws = [t["w"] for t in g["tabs"]]
    # the bar's end inset (0.8.40) is not tab room
    room = g["clientW"] - g["padEnd"] - g["add"]["w"] - g["upd"]["w"]
    expected = min(160.0, room / len(ws))
    check("spec025_many_projects_shrink_equally",
          len(ws) == 10 and expected < 159
          and max(ws) - min(ws) < 0.5 and all(abs(w - expected) < 0.6 for w in ws)
          and g["scrollW"] <= g["clientW"] + 1,
          "n=%s expected=%.2f widths=%s scrollW=%s clientW=%s" % (
              len(ws), expected, [round(w, 2) for w in ws],
              g["scrollW"], g["clientW"]))
    long = tab_by(g, "AgentCopernicus")
    check("spec025_squeeze_ellipsizes_keeps_avatar",
          long["ellipsis"] == "ellipsis" and long["sw"] > long["cw"] + 1
          and all(abs(t["avW"] - 20) < 0.5 and abs(t["avH"] - 20) < 0.5
                  for t in g["tabs"]),
          "long box=%.1f text=%.1f" % (long["nameW"], long["textW"]))
    check("spec025_squeeze_keeps_plus_and_update",
          update_inset_ok(g)
          and g["add"]["svgW"] >= 15 and g["add"]["svgH"] >= 15
          and g["upd"]["w"] > 60,
          str({"add": g["add"], "upd": g["upd"], "stripR": g["stripR"],
               "padEnd": g["padEnd"]}))
    take_shots(pg, "tabs10")


def scenario_overflow(pg, check):
    """30 projects: every tab sits on the chrome floor (73px: padding +
    separator + avatar + gaps + status icon slot), the strip overflows,
    and with the scrollbar hidden only the wheel reaches the hidden tabs.
    A tab must never get narrower than its own avatar (a bare min-width: 0
    squeezed 30 tabs to 39px)."""
    time.sleep(0.5)
    g = pg.evaluate(TABS_GEO)
    ws = [t["w"] for t in g["tabs"]]
    check("spec025_overflow_tabs_equal_at_content_floor",
          len(ws) == 30 and g["scrollW"] > g["clientW"] + 200
          and max(ws) - min(ws) < 0.5 and 72.5 <= ws[0] <= 73.5
          and all(abs(t["avW"] - 20) < 0.5 and abs(t["avH"] - 20) < 0.5
                  for t in g["tabs"]),
          "n=%s width=%.2f scrollW=%s clientW=%s" % (
              len(ws), ws[0] if ws else -1, g["scrollW"], g["clientW"]))
    pg.evaluate("() => { document.querySelector('.project-tabs').scrollLeft = 0; }")
    pg.mouse.move(g["stripL"] + g["clientW"] / 2, g["stripH"] / 2)
    pg.mouse.wheel(0, 200)
    time.sleep(0.4)
    after = pg.evaluate("() => document.querySelector('.project-tabs').scrollLeft")
    pg.mouse.wheel(0, -200)
    time.sleep(0.4)
    back = pg.evaluate("() => document.querySelector('.project-tabs').scrollLeft")
    check("spec025_project_strip_wheel_scrolls",
          g["sbw"] == "none" and 150 < after <= 200.5 and abs(back) < 1,
          "sbw=%s scrollLeft 0 -> %s -> %s" % (g["sbw"], after, back))

    # 0.8.40: the bar's end inset is a PADDING of the scroll container, so
    # it scrolls with the content — scrolled to the very end the Update
    # button keeps its 12px instead of landing flush on the window edge.
    end = pg.evaluate("""() => {
        const s = document.querySelector('.project-tabs');
        s.scrollLeft = s.scrollWidth;
        const r = s.getBoundingClientRect();
        const u = s.querySelector('.update-btn').getBoundingClientRect();
        return { stripR: r.right, updR: u.right, atEnd: s.scrollWidth - s.clientWidth - s.scrollLeft };
    }""")
    check("spec025_update_keeps_end_inset_at_scroll_end",
          abs(end["atEnd"]) < 1 and abs(end["stripR"] - end["updR"] - END_INSET) < 1,
          str(end))
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, "tabs30-end.png"))
        corner_shot(pg, "tabs30-end")


def run(check):
    """Launch the three instances in turn. `check(name, ok, detail)` is the
    caller's recorder (phase3-suite's or the standalone one below)."""
    rmtree(TABS_BASE)
    # Tabs in display order: QuantTrading (active) · AgentCopernicus · MyProxy.
    r_qt = tabs_project("three", "QuantTrading", LONG_FILES, git=True)
    r_ac = tabs_project("three", "AgentCopernicus", git=True)
    r_mp = tabs_project("three", "MyProxy")
    roots = {"QuantTrading": r_qt, "AgentCopernicus": r_ac, "MyProxy": r_mp}
    three = [tabs_state("t-qt", r_qt, LONG_FILES),
             tabs_state("t-ac", r_ac), tabs_state("t-mp", r_mp)]
    run_instance(three, "t-qt", 9241,
                 lambda pg: scenario_three(pg, check, roots))

    ten_roots = [tabs_project("squeeze", n) for n in TEN_NAMES]
    run_instance([tabs_state("t%d" % i, r) for i, r in enumerate(ten_roots)],
                 "t1", 9242,  # QuantTrading active (bold)
                 lambda pg: scenario_squeeze(pg, check))

    thirty = [tabs_project("overflow", "p%02d" % i) for i in range(1, 31)]
    run_instance([tabs_state("t%02d" % i, r) for i, r in enumerate(thirty)],
                 "t00", 9243, lambda pg: scenario_overflow(pg, check))


if __name__ == "__main__":
    # Every guard must have run: a scenario that raises mid-way must not
    # pass as "no failures".
    EXPECTED = 19  # 13 (3 projects) + 3 (squeeze) + 3 (overflow)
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
