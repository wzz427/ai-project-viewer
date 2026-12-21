# -*- coding: utf-8 -*-
"""spec-005 spike + functional regression (zero foreground, testing.md §1).

Validates the §97 chain (load -> worker -> render first page), the §92
toolbar, virtualized rendering (§95), release-on-switch (§96), and state
restore (§93) over CDP. RAM numbers come separately (block 5).

Run: conda pywork python %TEMP%\\aiv-p5-pdf-test.py
"""
import hashlib
import os
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright
import psutil

import aivlaunch

import pathlib
# release since 0.8.9: same binary phase3 drives — a debug-only EXE here
# silently tested a stale/unbuilt flavor. Path derived from this file
# (2026-12-19: the hardcoded one still named the repo's pre-move location
# under Desktop\PyProjects, so the suite could not launch at all).
EXE = pathlib.Path(__file__).resolve().parents[2] / "src-tauri" / "target" / "release" / "ai-project-viewer.exe"
REPO = pathlib.Path(__file__).resolve().parents[2]
PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "AIV-TestProject")  # in-repo fixture (owner 2026-10-24)
STATE = os.path.expandvars(r"%TEMP%\aiv-p5-test-state.json")
CDP = 9225
DEBUG = os.path.expandvars(r"%TEMP%\aiv-p4-debug.log")

PASS, FAIL = [], []
CONSOLE = []
# Renderer private bytes the last three of six scanned-PDF close cycles may
# differ by (see pdf_close_release_scan_bounded).
SCAN_TOLERANCE_MB = float(os.environ.get("AIV_SCAN_TOLERANCE_MB", "40"))


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))


def kill_all():
    # Owner isolation (aivlaunch): stragglers from THIS repo's build tree
    # only — the experience client shares the exe name and must never be
    # matched. The old webview-by-commandline sweep is gone with it.
    aivlaunch.kill_strays()


aivlaunch.sweep_temp()   # this suite's %TEMP% leftovers go at exit


def launch():
    return aivlaunch.launch(str(EXE), PROJECT, STATE, CDP,
                            stdout=open(DEBUG, "ab"))


def connect(pw):
    for _ in range(60):
        try:
            return pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP}")
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("CDP never came up")


def tree_click(pg, name):
    pg.wait_for_selector(f"div.row[role='treeitem'] :text-is('{name}')", timeout=10000)
    pg.click(f"div.row[role='treeitem'] :text-is('{name}')")


def canvases(pg):
    return pg.locator(".pdf-viewer canvas").count()


def detached_pdf_roots(pg):
    """Live-but-detached PDF viewer DOM, counted after an explicit GC.
    Runtime.queryObjects lists exactly the objects a GC kept (it collects
    first), so a root still listed here is RETAINED, not merely uncollected.
    The compiled Svelte template keeps one `.pdf-viewer` / `.page-slot` of
    its own (it lives in a <template>, never attached): that one is
    expected. Before the 2026-12-19 fix the last closed PDF tab's whole
    viewer — 100 page slots — stayed reachable through pdf.js's module-level
    worker slot (heap-snapshot retainer chain, spec-028 N4)."""
    cdp = pg.context.new_cdp_session(pg)
    try:
        cdp.send("HeapProfiler.collectGarbage")
        time.sleep(0.3)
        proto = cdp.send("Runtime.evaluate", {"expression": "HTMLDivElement.prototype"})
        objs = cdp.send("Runtime.queryObjects", {"prototypeObjectId": proto["result"]["objectId"]})
        res = cdp.send("Runtime.callFunctionOn", {
            "objectId": objs["objects"]["objectId"],
            "functionDeclaration": """function() {
                let roots = 0, slots = 0;
                for (const e of Array.from(this)) {
                    if (e.isConnected) continue;
                    if (e.classList.contains('pdf-viewer') ||
                        (e.classList.contains('viewer-body') && e.hasAttribute('aria-label'))) roots++;
                    if (e.classList.contains('page-slot')) slots++;
                }
                return { roots, slots }; }""",
            "returnByValue": True})
        # the handles themselves pin what they list — let go before returning
        for oid in (objs["objects"]["objectId"], proto["result"]["objectId"]):
            try:
                cdp.send("Runtime.releaseObject", {"objectId": oid})
            except Exception:
                pass
        return res["result"].get("value", {})
    finally:
        try:
            cdp.detach()
        except Exception:
            pass


def release_cycles(pw):
    """spec-028 N4 (2026-12-19): closing a PDF must RELEASE what the open
    allocated — every time, not "when the browser next collects garbage".
    Five open/close cycles used to leave the renderer +22 MB per cycle
    (detached canvases keep their bitmaps until a GC that nothing in an idle
    viewer triggers) and one pdf.js FontFace per cycle on document.fonts.
    Four cycles on a FRESH instance: the renderer starts at ~45 MB there, so
    one leaked canvas per cycle (~17 MB at DPR 2) stands clear of the noise.
    (Tried on the main instance first: by then it holds ~1.6 GB of decoded
    scan pages and that cache breathes ±60 MB between readings.) Returns
    (renderer private MB 8 s after each close, fonts before, fonts after)."""
    state = os.path.expandvars(r"%TEMP%\aiv-p5-release-state.json")
    if os.path.exists(state):
        os.remove(state)
    proc = aivlaunch.launch(str(EXE), PROJECT, state, CDP + 1)
    try:
        browser = None
        for _ in range(60):
            try:
                browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP + 1}")
                break
            except Exception:
                time.sleep(0.5)
        if browser is None:
            raise RuntimeError("CDP never came up (release instance)")
        pg = browser.contexts[0].pages[0]
        pg.wait_for_selector(".file-tree", timeout=20000)
        tree_click(pg, "pdf")
        pg.wait_for_timeout(300)

        def renderer_private_mb():
            """The page's renderer = the LARGEST renderer process of the
            tree (a WebView2 tree can hold more than one process flagged
            renderer; picking the first made readings jump between two
            processes on 2026-12-19)."""
            best = 0.0
            try:
                for p in psutil.Process(proc.pid).children(recursive=True):
                    try:
                        if p.name().lower() == "msedgewebview2.exe" and any(
                                a.startswith("--type=renderer") for a in p.cmdline()):
                            best = max(best, p.memory_full_info().private / 1e6)
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            return best

        # Read LIVE memory only: without this the reading is "whatever the
        # collector has not got to yet", and four identical cycles read
        # 199 / 211 / 75 / 74 MB (2026-12-19).
        cdp = pg.context.new_cdp_session(pg)

        def live_private_mb():
            cdp.send("HeapProfiler.collectGarbage")
            pg.wait_for_timeout(1500)
            return renderer_private_mb()

        pg.wait_for_timeout(1500)
        fonts_base = pg.evaluate("() => document.fonts.size")
        base_mb = live_private_mb()

        # spec-029 follow-up (2026-12-21): the canvases on screen when a tab
        # closes must lose their bitmaps right then, not at whichever
        # garbage collection comes later. A reference is kept to each one
        # across the close, so the reading cannot be borrowed from a GC.
        held_at_close = []

        def cycle(pdf):
            tree_click(pg, pdf)
            pg.wait_for_selector(".pdf-viewer canvas", timeout=30000)
            pg.wait_for_timeout(1500)
            for _ in range(5):
                pg.evaluate(
                    "() => { const s = document.querySelector('.pdf-viewer .scroller');"
                    " if (s) s.scrollTop = s.scrollHeight; }")
                pg.wait_for_timeout(300)
            pg.wait_for_timeout(1000)
            pg.evaluate("() => { window.__heldCanvases ="
                        " [...document.querySelectorAll('.pdf-viewer canvas')]; }")
            pg.locator(".file-tab", has_text=pdf).first.click(button="right")
            pg.locator(".menu button", has_text="Close Tab").first.click()
            pg.wait_for_selector(".pdf-viewer", state="detached", timeout=10000)
            held_at_close.append(pg.evaluate(
                "() => { const w = window.__heldCanvases.map(c => c.width);"
                " window.__heldCanvases = null; return w; }"))
            pg.wait_for_timeout(8000)
            return live_private_mb()

        after = [cycle("sample-100p-text.pdf") for _ in range(4)]
        fonts_after = pg.evaluate("() => document.fonts.size")
        # scanned pages carry the decoded images — the heavy part. Six
        # cycles: the first few still fill two caches that are NOT ours (the
        # browser keeps response bodies for the debugger attached to the
        # page — up to ten file-sized blocks — and its own purgeable
        # raster-image cache), so "back to the level before" is not the
        # invariant; "stops growing" is.
        text_after = after[-1]
        scan_after = [cycle("sample-100p-scan.pdf") for _ in range(6)]
        leaked = detached_pdf_roots(pg)
        browser.close()
        return (after, fonts_base, fonts_after, text_after, scan_after, leaked,
                base_mb, held_at_close)
    finally:
        aivlaunch.kill_tree(proc)


# --- spec-029 (2026-12-21): painted the moment it opens ----------------------
# Owner, with a screenshot: every PDF opened blank until he dragged the
# scrollbar, and a scanned paper stayed blank for good. Both slipped past
# guards that counted canvas ELEMENTS (>= 1): page 1 always had one. These
# read the pixels instead — `ink` = sampled pixels that are not white.
PAGE_INK = r"""() => {
  const out = {};
  for (const s of document.querySelectorAll('.pdf-viewer .page-slot')) {
    const cvs = s.querySelectorAll('canvas');
    if (!cvs.length) continue;
    const rec = { canvases: cvs.length, ink: 0, of: 0 };
    if (cvs.length === 1 && cvs[0].width > 0 && cvs[0].height > 0) {
      const d = cvs[0].getContext('2d').getImageData(0, 0, cvs[0].width, cvs[0].height).data;
      let ink = 0, of = 0;
      for (let k = 0; k < d.length; k += 4 * 97) {
        of++;
        if (d[k + 3] !== 0 && (d[k] < 200 || d[k + 1] < 200 || d[k + 2] < 200)) ink++;
      }
      rec.ink = ink; rec.of = of;
    }
    out[s.dataset.page] = rec;
  }
  return out;
}"""

# The characters sample-cjk-cmap.pdf spells (make-fixtures.py CJK_SAMPLE).
CJK_SAMPLE = "中文测试样本"


def settle_pages(pg, timeout_s=12.0):
    """Sample PAGE_INK until four samples in a row are identical. No
    scrolling and no fixed sleep: a page that never paints settles as
    "missing", a page still painting keeps the samples changing."""
    last, same, snap = None, 0, {}
    deadline = time.time() + timeout_s
    while True:
        snap = pg.evaluate(PAGE_INK)
        sig = str(snap)
        same = same + 1 if sig == last else 0
        last = sig
        if same >= 3 or time.time() > deadline:
            return snap
        pg.wait_for_timeout(250)


def unpainted(snap, first, last):
    """What is wrong with pages first..last: each must hold exactly one
    canvas and that canvas must carry ink."""
    bad = []
    for p in range(first, last + 1):
        rec = snap.get(str(p))
        if not rec:
            bad.append(f"p{p}: no canvas")
        elif rec["canvases"] != 1:
            bad.append(f"p{p}: {rec['canvases']} canvases")
        elif rec["ink"] == 0:
            bad.append(f"p{p}: canvas without ink")
    return bad


def open_and_settle(pg, name, console, mark):
    """Open a PDF from the tree and settle WITHOUT scrolling. Returns
    (snapshot, engine/rendering complaints logged since `mark`)."""
    tree_click(pg, name)
    pg.wait_for_selector(".pdf-viewer canvas", timeout=20000)
    snap = settle_pages(pg)
    complaints = [c for c in console[mark:] if any(s in c for s in (
        "[aiv-pdf] STACK", "Unable to decode image", "failed to initialize",
        "API parameter is provided"))]
    return snap, complaints


def open_paint_guards(pw):
    """spec-029 on a FRESH instance (own state file, no saved positions):
    open -> painted; scroll away -> leave -> return -> painted; the two
    decoder components and the character tables are served by the app
    itself; a CJK font without embedded program keeps its characters."""
    state = os.path.expandvars(r"%TEMP%\aiv-p5-openpaint-state.json")
    if os.path.exists(state):
        os.remove(state)
    proc = aivlaunch.launch(str(EXE), PROJECT, state, CDP + 2)
    console = []
    try:
        browser = None
        for _ in range(60):
            try:
                browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP + 2}")
                break
            except Exception:
                time.sleep(0.5)
        if browser is None:
            raise RuntimeError("CDP never came up (open-paint instance)")
        pg = browser.contexts[0].pages[0]
        pg.on("console", lambda m: console.append(f"{m.type}: {m.text}"))
        pg.on("pageerror", lambda e: console.append(f"PAGEERROR: {e}"))
        pg.wait_for_selector(".file-tree", timeout=20000)
        tree_click(pg, "pdf")
        pg.wait_for_timeout(300)

        # V1 (R1): open a 10-page text PDF. Current page 1 => the window
        # is pages 1-3. Nothing here ever touches the scroller.
        mark = len(console)
        snap = open_and_settle(pg, "sample-10p-text.pdf", console, mark)[0]
        top = pg.evaluate("() => document.querySelector('.pdf-viewer .scroller').scrollTop")
        complaints = [c for c in console[mark:] if "[aiv-pdf] STACK" in c]
        check("pdf_open_paints_window_without_scroll",
              top == 0 and not unpainted(snap, 1, 3) and not complaints,
              f"scrollTop {top}; pages 1-3: {unpainted(snap, 1, 3) or 'ok'}; "
              f"cancelled/failed paints logged: {len(complaints)}")

        # V2 (R1): the restore path. Jump to page 7, leave for README,
        # come back through the file tab — again without scrolling.
        pg.fill("input.page-no", "7")
        pg.press("input.page-no", "Enter")
        settle_pages(pg)
        tree_click(pg, "README.md")
        pg.wait_for_selector(".pdf-viewer", state="detached", timeout=10000)
        pg.wait_for_timeout(600)
        mark = len(console)
        pg.locator(".file-tabs .file-tab:has-text('sample-10p-text.pdf')").click()
        pg.wait_for_selector(".pdf-viewer canvas", timeout=20000)
        snap = settle_pages(pg)
        cur = int(pg.locator("input.page-no").input_value())
        complaints = [c for c in console[mark:] if "[aiv-pdf] STACK" in c]
        check("pdf_restore_paints_without_scroll",
              cur == 7 and not unpainted(snap, cur - 2, cur + 2) and not complaints,
              f"back on page {cur} (left on 7); pages {cur - 2}-{cur + 2}: "
              f"{unpainted(snap, cur - 2, cur + 2) or 'ok'}; "
              f"cancelled/failed paints logged: {len(complaints)}")

        def close_active_pdf():
            pg.locator(".file-tabs .file-tab.active").click(button="right")
            pg.locator(".menu button", has_text="Close Tab").first.click()
            pg.wait_for_selector(".pdf-viewer", state="detached", timeout=10000)
            pg.wait_for_timeout(400)

        close_active_pdf()

        # V3 (R2): one page each whose ONLY picture is a JBIG2 / a JPEG2000
        # stream — the two formats the engine decodes with an external
        # component. Without it the page is blank, with a warning only.
        results = []
        for name in ("sample-jbig2.pdf", "sample-jpx.pdf"):
            mark = len(console)
            snap, complaints = open_and_settle(pg, name, console, mark)
            rec = snap.get("1") or {}
            frac = rec.get("ink", 0) / rec["of"] if rec.get("of") else 0.0
            results.append((name, rec, frac, complaints))
            close_active_pdf()
        check("pdf_jbig2_and_jpx_pages_have_ink",
              all(r[1].get("canvases") == 1 and r[2] >= 0.05 and not r[3] for r in results),
              "; ".join(f"{n}: {len(c)} complaint(s), ink {f:.1%}" for n, _r, f, c in results)
              + (f" | {results[0][3][:1] + results[1][3][:1]}" if any(r[3] for r in results) else ""))

        # V4 (R2, R5): the app serves the engine files itself, byte for
        # byte — and does NOT ship what it decided not to enable. (An
        # unknown path answers 200 with index.html here, so status proves
        # nothing; only the bytes do.)
        engine = REPO / "node_modules" / "pdfjs-dist"
        shipped = {
            "pdfjs/wasm/jbig2.wasm": engine / "wasm" / "jbig2.wasm",
            "pdfjs/wasm/openjpeg.wasm": engine / "wasm" / "openjpeg.wasm",
            "pdfjs/cmaps/UniGB-UCS2-H.bcmap": engine / "cmaps" / "UniGB-UCS2-H.bcmap",
        }
        left_out = {"pdfjs/wasm/qcms_bg.wasm": engine / "wasm" / "qcms_bg.wasm"}
        got = pg.evaluate(r"""async (paths) => {
          const files = {};
          for (const p of paths) {
            try {
              const r = await fetch(new URL(p, document.baseURI));
              if (!r.ok) { files[p] = { status: r.status }; continue; }
              const buf = new Uint8Array(await r.arrayBuffer());
              const h = new Uint8Array(await crypto.subtle.digest("SHA-256", buf));
              files[p] = { status: r.status, bytes: buf.length,
                           sha256: [...h].map((b) => b.toString(16).padStart(2, "0")).join("") };
            } catch (e) { files[p] = { error: String(e) }; }
          }
          return { origin: document.baseURI, files };
        }""", list(shipped) + list(left_out))
        bad = []
        for rel, src in shipped.items():
            want = hashlib.sha256(src.read_bytes()).hexdigest()
            rec = got["files"].get(rel) or {}
            if rec.get("sha256") != want:
                bad.append(f"{rel}: {len(rec.get('sha256', '')) and str(rec.get('bytes')) + ' bytes, not the engine file' or rec or 'not fetched'}")
        for rel, src in left_out.items():
            if (got["files"].get(rel) or {}).get("sha256") == hashlib.sha256(src.read_bytes()).hexdigest():
                bad.append(f"{rel}: shipped although colour management is off")
        check("pdf_engine_assets_served_from_app", not bad,
              f"origin {got['origin']}; " + "; ".join(bad))

        # V5 (R3): a CID font with NO embedded program and a character
        # table the file does not carry: every character must survive.
        mark = len(console)
        snap, complaints = open_and_settle(pg, "sample-cjk-cmap.pdf", console, mark)
        text = pg.evaluate(
            "() => [...document.querySelectorAll('.pdf-viewer .pdf-text-layer span')]"
            ".map(s => s.textContent).join('')")
        rec = snap.get("1") or {}
        lost = [c for c in CJK_SAMPLE if c not in text]
        check("pdf_cjk_cmap_text_renders",
              not lost and rec.get("ink", 0) > 0 and not complaints,
              f"missing {lost}; text layer {text!r}; canvas {rec or 'missing'}; "
              f"complaints {complaints[:1]}")

        errors = [c for c in console if c.startswith("PAGEERROR")]
        check("pdf_open_paint_section_no_page_errors", len(errors) == 0,
              "\n".join(errors[:3]))
        browser.close()
    finally:
        aivlaunch.kill_tree(proc)


def main():
    if os.path.exists(STATE):
        os.remove(STATE)

    with sync_playwright() as pw:
        proc = launch()
        browser = connect(pw)
        pg = browser.contexts[0].pages[0]
        pg.on("console", lambda m: CONSOLE.append(f"{m.type}: {m.text}"))
        pg.on("pageerror", lambda e: CONSOLE.append(f"PAGEERROR: {e}"))
        pg.wait_for_selector(".file-tree", timeout=20000)

        # --- §97: load -> worker -> render one page ---
        tree_click(pg, "pdf")  # expand the pdf folder
        pg.wait_for_timeout(300)
        tree_click(pg, "sample-10p-text.pdf")
        pg.wait_for_selector(".pdf-viewer canvas", timeout=20000)
        check("PDF tab opens and renders first page", canvases(pg) >= 1)
        check("total pages shown", pg.locator(".toolbar").inner_text().find("/ 10") != -1,
              pg.locator(".toolbar").inner_text())

        no_fake_worker = not any("fake worker" in c.lower() for c in CONSOLE)
        check("real worker thread (no fake-worker fallback)", no_fake_worker,
              "\n".join(CONSOLE[-5:]))

        # --- §92 toolbar ---
        pg.click("button[aria-label='Next page']")
        pg.wait_for_timeout(400)
        check("next page -> current 2", pg.locator("input.page-no").input_value() == "2",
              pg.locator("input.page-no").input_value())
        pg.click("button[aria-label='Previous page']")
        pg.wait_for_timeout(300)

        pg.fill("input.page-no", "7")
        pg.press("input.page-no", "Enter")
        pg.wait_for_timeout(400)
        check("page jump -> 7", pg.locator("input.page-no").input_value() == "7")

        zoom_before = pg.locator(".toolbar .mono").inner_text()
        pg.click("button[aria-label='Zoom in']")
        pg.wait_for_timeout(400)
        zoom_after = pg.locator(".toolbar .mono").inner_text()
        check("zoom in changes percent", zoom_before != zoom_after, f"{zoom_before} -> {zoom_after}")
        check("custom zoom label off fit modes",
              pg.locator("button.tb.on").count() == 0)

        pg.click("button:has-text('Fit Page')")
        pg.wait_for_timeout(400)
        check("fit page engaged", pg.locator("button:has-text('Fit Page').on").count() == 1)
        pg.click("button:has-text('Fit Width')")
        pg.wait_for_timeout(400)
        check("fit width engaged", pg.locator("button:has-text('Fit Width').on").count() == 1)

        # Ctrl+wheel over the scroller.
        box = pg.locator(".pdf-viewer .scroller").bounding_box()
        pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        pg.keyboard.down("Control")
        pg.mouse.wheel(0, -240)
        pg.keyboard.up("Control")
        pg.wait_for_timeout(500)
        check("ctrl+wheel switches to custom zoom",
              pg.locator("button.tb.on").count() == 0)

        # --- search (0.8.9: character-level highlights) ---
        pg.fill("input.search", "Page 8 line")
        pg.press("input.search", "Enter")
        try:
            pg.wait_for_selector(".toolbar:has-text('1 /')", timeout=15000)
            check("search finds matches", True)
            check("search jumped to page 8",
                  pg.locator("input.page-no").input_value() == "8",
                  pg.locator("input.page-no").input_value())
            # Owner 2026-10-18: found words must be visibly marked. Marks
            # must exist, carry a real background (invisible-highlight
            # regressions are a color bug, not an absence bug — 0.8.3
            # lesson), exactly one is .current, and — since every
            # occurrence of this query lives on rendered page 8 — the
            # counter total must EQUAL the box count (the counter counts
            # occurrences, not pages).
            hl_n = pg.locator("mark.pdf-find-hl").count()
            cur_n = pg.locator("mark.pdf-find-hl.current").count()
            bg = pg.evaluate("""() => {
                const m = document.querySelector('mark.pdf-find-hl');
                return m ? getComputedStyle(m).backgroundColor : null;
            }""")
            counter = pg.locator(".toolbar").inner_text()
            import re as _re
            m_total = _re.search(r"1 / (\d+)", counter)
            total = int(m_total.group(1)) if m_total else -1
            check("pdf_search_highlights_words",
                  hl_n >= 1 and cur_n == 1
                  and bool(bg) and bg not in ("rgba(0, 0, 0, 0)", "transparent")
                  and total == hl_n,
                  f"marks={hl_n} current={cur_n} bg={bg} total={total}")
        except Exception as e:
            check("search finds matches", False, str(e))

        # Clearing the box must drop marks AND counter together — a stale
        # "1/7" beside an empty input read as a stuck search (owner
        # 2026-10-18, same report).
        pg.fill("input.search", "")
        pg.wait_for_timeout(300)
        check("pdf_search_clear_drops_marks_and_counter",
              pg.locator("mark.pdf-find-hl").count() == 0
              and pg.locator(".toolbar:has-text('1 /')").count() == 0,
              f"marks={pg.locator('mark.pdf-find-hl').count()}")

        pg.fill("input.search", "zzzz-not-there")
        pg.press("input.search", "Enter")
        pg.wait_for_timeout(1500)
        check("no-result feedback", pg.locator(".toolbar").inner_text().find("0 results") != -1)

        # --- 0.8.9 selection guards (owner 2026-10-18 double report on a
        # real arXiv-style doc): (a) the rotated left spine + author
        # whitespace band must not defeat the row clamp — dragging UP
        # through the band extends line by line instead of freezing/
        # ballooning into select-everything; (b) the selection tint must
        # be TRANSLUCENT — an opaque editor-sel paints over the canvas
        # glyphs it marks (0.8.1 theme-pack regression, "把文字全遮了"). ---
        pg.click("div.row[role='treeitem'] :text-is('sample-spine.pdf')")
        pg.wait_for_selector(".pdf-viewer canvas", timeout=20000)
        pg.wait_for_timeout(1800)

        def drag_pts(points):
            pg.evaluate(r"""(pts) => {
              const [d0, ...rest] = pts;
              const target = document.elementFromPoint(d0[0], d0[1]) || document.body;
              target.dispatchEvent(new MouseEvent('mousedown', {
                clientX: d0[0], clientY: d0[1], bubbles: true, button: 0, detail: 1}));
              for (const [x, y] of rest) {
                window.dispatchEvent(new PointerEvent('pointermove', {
                  clientX: x, clientY: y, bubbles: true, button: 0, buttons: 1}));
              }
              const last = pts[pts.length - 1];
              window.dispatchEvent(new PointerEvent('pointerup', {
                clientX: last[0], clientY: last[1], bubbles: true, button: 0}));
            }""", [[int(x), int(y)] for x, y in points])

        lines = pg.evaluate(r"""() => {
          const rows = [];
          for (const s of document.querySelectorAll('.pdf-text-layer span')) {
            const r = s.getBoundingClientRect();
            if (r.width === 0 || r.height > r.width) continue;
            const t = s.textContent || '';
            if (t.includes('Bottom line 1:') || t.includes('Top line 8:')) {
              rows.push({ tag: t.includes('Bottom') ? 'bottom' : 'top',
                          cx: r.left + r.width / 2, cy: r.top + r.height / 2 });
            }
          }
          return rows;
        }""")
        bl = next(r for r in lines if r["tag"] == "bottom")
        tp = next(r for r in lines if r["tag"] == "top")
        drag_pts([(bl["cx"], bl["cy"]),
                  (bl["cx"], (bl["cy"] + tp["cy"]) / 2),
                  (tp["cx"], tp["cy"])])
        pg.wait_for_timeout(300)
        sel_txt = pg.evaluate("window.getSelection().toString()")
        # Extent lands MID-line (the drag target is the line's center), so
        # assert on line CONTENT, not the line prefixes.
        check("pdf_spine_drag_up_clamps_lines",
              "fox jumps over the lazy dog" in sel_txt
              and "Bottom line 1" in sel_txt
              and len(sel_txt) >= 80
              and "SPINE TRAP" not in sel_txt,
              f"{len(sel_txt)}c | {sel_txt[:60]!r}")

        # (b) translucency, pixel-level (0.8.3 lesson: color regressions
        # need pixel guards, not computed-style guesses — ::selection
        # cannot be read via getComputedStyle at all).
        try:
            from PIL import Image
            import io as _io
            rect = pg.evaluate(r"""() => {
              const sel = window.getSelection();
              if (sel.rangeCount === 0) return null;
              const rs = sel.getRangeAt(0).getClientRects();
              return rs.length ? { x: rs[0].x, y: rs[0].y,
                                   w: rs[0].width, h: rs[0].height } : null;
            }""")
            img = Image.open(_io.BytesIO(pg.screenshot(
                clip={"x": rect["x"], "y": rect["y"],
                      "width": max(8, rect["w"]), "height": max(4, rect["h"])})))
            cy = img.height // 2
            lightest = max(
                (img.getpixel((x, cy)) for x in range(2, img.width - 2, 2)),
                key=lambda p: sum(p[:3]))
            def dist(a, b):
                return sum(abs(x - y) for x, y in zip(a[:3], b))
            d_opaque = dist(lightest, (234, 212, 183))  # paper --editor-sel
            d_white = dist(lightest, (255, 255, 255))
            check("pdf_selection_tint_translucent",
                  d_opaque > 25 and d_white > 18,
                  f"px={lightest} dOpaque={d_opaque} dWhite={d_white}")
        except Exception as e:
            check("pdf_selection_tint_translucent", False, str(e))
        pg.evaluate("window.getSelection().removeAllRanges()")

        # --- §95 virtualization on the 100-page pdf ---
        pg.locator(".file-tabs .file-tab.active").click()
        tree_click(pg, "sample-100p-text.pdf")
        pg.wait_for_selector(".pdf-viewer canvas", timeout=20000)
        pg.wait_for_timeout(600)
        scroller = pg.locator(".pdf-viewer .scroller")
        scroller.evaluate("el => el.scrollTop = 60 * el.scrollHeight / 100")
        pg.wait_for_timeout(1200)
        n_deep = canvases(pg)
        check("deep scroll renders only the window (<=6 canvases)", 0 < n_deep <= 6, str(n_deep))
        check("current page tracks scroll (~61)",
              abs(int(pg.locator("input.page-no").input_value()) - 61) <= 3,
              pg.locator("input.page-no").input_value())

        # --- §96 release on switch away + §93 restore ---
        deep_page = pg.locator("input.page-no").input_value()
        tree_click(pg, "README.md")
        pg.wait_for_timeout(600)
        check("pdf canvases released after switch", canvases(pg) == 0)
        pg.locator(".file-tabs .file-tab:has-text('sample-100p-text.pdf')").click()
        pg.wait_for_selector(".pdf-viewer canvas", timeout=20000)
        pg.wait_for_timeout(600)
        restored = pg.locator("input.page-no").input_value()
        check("pdf state restored on return (page)", abs(int(restored) - int(deep_page)) <= 1,
              f"left {deep_page}, back {restored}")

        # --- spec-012 M8: aborting a running search by switching tabs must
        # not raise (getPage rejections on the destroyed doc used to land in
        # the global unhandledrejection sentinel) ---
        err_before = len([c for c in CONSOLE if c.startswith("PAGEERROR")])
        pg.fill("input.search", "Page")
        pg.press("input.search", "Enter")
        # switch away IMMEDIATELY, mid-walk over 100 pages
        pg.locator(".file-tabs .file-tab:has-text('README.md')").click()
        pg.wait_for_timeout(2500)
        new_errors = [c for c in CONSOLE[err_before:] if c.startswith("PAGEERROR")]
        check("mid-search tab switch raises no page errors (M8)", len(new_errors) == 0,
              "\n".join(new_errors[:3]))
        # ...and the engine still searches cleanly after the aborted run
        pg.locator(".file-tabs .file-tab:has-text('sample-100p-text.pdf')").click()
        pg.wait_for_selector(".pdf-viewer canvas", timeout=20000)
        pg.fill("input.search", "Page")
        pg.press("input.search", "Enter")
        try:
            pg.wait_for_selector(".toolbar:has-text('1 /')", timeout=15000)
            check("search works again after aborted run (M8)", True)
        except Exception as e:
            check("search works again after aborted run (M8)", False, str(e))

        # --- spec-012 M9: switching tabs <300ms after a scroll must keep the
        # mid-page position (a late scroll timer used to overwrite the saved
        # scrollPosition with undefined -> restore degraded to page top) ---
        scroller.evaluate("el => el.scrollTop = 0.65 * el.scrollHeight")
        # no wait: the 300ms scroll debounce is still pending right now
        pg.locator(".file-tabs .file-tab:has-text('README.md')").click()
        pg.wait_for_timeout(900)
        pg.locator(".file-tabs .file-tab:has-text('sample-100p-text.pdf')").click()
        pg.wait_for_selector(".pdf-viewer canvas", timeout=20000)
        pg.wait_for_timeout(700)
        pos = pg.evaluate("""() => {
            const sc = document.querySelector('.pdf-viewer .scroller');
            return { top: sc.scrollTop, sh: sc.scrollHeight };
        }""")
        frac = (pos["top"] / pos["sh"]) if pos["sh"] else 0.0
        # 0.65 = where we scrolled to; the restored position must land back
        # at that fraction of the document (page gaps make per-page math
        # unreliable — slots are 16px apart).
        check("quick switch after scroll keeps mid-page position (M9)",
              abs(frac - 0.65) < 0.02, str(pos))

        # --- spec-012 M7: a zoom storm must settle with exactly one canvas
        # per visible page, all painted at the same (final) scale ---
        for _ in range(10):
            pg.click("button[aria-label='Zoom in']")
        pg.wait_for_timeout(1800)
        storm = pg.evaluate("""() => {
            const slots = [...document.querySelectorAll('.pdf-viewer .page-slot')];
            const painted = slots.filter(s => s.querySelector('canvas'));
            const widths = [...new Set(painted.map(s => s.querySelector('canvas').style.width))];
            const stacked = painted.filter(s => s.querySelectorAll('canvas').length !== 1).length;
            return { painted: painted.length, widths, stacked };
        }""")
        check("zoom storm settles: one canvas per page at one scale (M7)",
              storm["stacked"] == 0 and len(storm["widths"]) == 1 and 0 < storm["painted"] <= 6,
              str(storm))

        # 18.4 MB scanned pdf loads through the bytes channel.
        tree_click(pg, "sample-100p-scan.pdf")
        pg.wait_for_selector(".pdf-viewer canvas", timeout=30000)
        pg.wait_for_timeout(800)
        check("100-page scanned pdf renders", canvases(pg) >= 1)

        # spec-029: a superseded or released paint must leave quietly. The
        # viewer logs this line only for a paint that failed while still
        # owning its page — zoom storm, aborted search and tab switches
        # above all cancel paints, and none of them may count as a failure.
        check("pdf_no_render_failures_logged",
              not any("[aiv-pdf] STACK" in c for c in CONSOLE),
              "\n".join(c for c in CONSOLE if "[aiv-pdf] STACK" in c)[:400])

        errors = [c for c in CONSOLE if c.startswith("PAGEERROR") or c.startswith("error")]
        check("no page errors", len(errors) == 0, "\n".join(errors[:3]))

        browser.close()
        aivlaunch.kill_tree(proc)

        # spec-028 N4 (release over repeated open/close) runs on its own
        # instance — see release_cycles.
        (after, fonts_base, fonts_after, text_after, scan_after, leaked, base_mb,
         held_at_close) = release_cycles(pw)
        # cycles 2..4 must neither creep (one leaked canvas per cycle read
        # +22 MB before the 0.8.44 fix) nor swing: cycle 1 is excluded, it
        # carries the one-time engine load.
        span = max(after[1:]) - min(after[1:])
        creep = after[3] - after[1]
        check("pdf_close_release_footprint_flat", span < 40 and creep < 25,
              f"renderer private after an explicit GC, 8 s after each close; "
              f"before any cycle {round(base_mb)} MB, cycles 1..4: {[round(a) for a in after]} MB; "
              f"cycles 2-4 span {span:+.1f} (< 40), creep c4-c2 {creep:+.1f} (< 25) "
              "(before the fix: about +22 per cycle)")
        # The three release guards above read memory AFTER an explicit GC —
        # they cannot tell "freed at close" from "collected later". This one
        # can: every canvas that was on screen at the close must already be
        # 0 px wide when the tab is gone (before: 0.8.44's close-time release
        # never ran — the slot map was empty by the time its loop started).
        still_full = [w for widths in held_at_close for w in widths if w != 0]
        check("pdf_close_zeroes_on_screen_canvases",
              all(len(widths) >= 1 for widths in held_at_close) and not still_full,
              f"{sum(len(w) for w in held_at_close)} canvases held across "
              f"{len(held_at_close)} closes; {len(still_full)} still carrying a bitmap "
              f"(widths {still_full[:4]})")
        check("pdf_close_release_drops_pdf_fonts", fonts_after <= fonts_base,
              f"document.fonts {fonts_base} -> {fonts_after}")
        check("pdf_close_release_dom_roots", leaked.get("slots", 99) <= 1,
              f"detached PDF viewer DOM kept alive after close + GC: {leaked} "
              "(1 page slot = the compiled template; before the fix: 101)")
        scan_drift = max(scan_after[3:]) - min(scan_after[3:])
        check("pdf_close_release_scan_bounded", abs(scan_drift) < SCAN_TOLERANCE_MB,
              f"renderer private 8 s after closing the scanned PDF, 6 cycles: "
              f"{[round(a) for a in scan_after]} MB (text cycles ended at {round(text_after)}); "
              f"cycles 4-6 drift {scan_drift:+.0f}, allowed < {SCAN_TOLERANCE_MB}")

        # spec-029 (2026-12-21): opens with ink, decoder components, restore.
        open_paint_guards(pw)
        # spec-028 N5: no instance this run launched was ever the foreground
        # window (aivlaunch.watch_foreground records every launch).
        check("test_instances_never_foreground", not aivlaunch.foreground_violations(),
              "; ".join(aivlaunch.foreground_violations()))

    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        print("FAILED:", FAIL)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
