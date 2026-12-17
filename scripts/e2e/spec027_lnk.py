# -*- coding: utf-8 -*-
"""spec-027 session-restore guards for Windows shortcuts (.lnk).

Self-launching, zero disturbance (aivlaunch: own PID tree, own state file,
own CDP port, hidden + parked off-screen). phase3-suite calls run(check) at
its tail so the counts merge; standalone it prints its own verdict.

Why a second instance: the main phase3 instance must keep its exact tab set
for every guard before the tail, and this scenario needs tabs ALREADY
persisted at boot. The state file below mimics a session saved by 0.8.38: a
pinned .lnk tab, a real binary and a >20 MB file, recorded as "binary" /
"unsupported" — that is what the old routing produced for them.

  spec027_restored_lnk_tab_becomes_info_card      the upgrade (D4)
  restored_card_exe_family_shows_size_and_modified
  spec027_restored_real_binary_keeps_binary_card  the CONTROL: selective
  restored_card_binary_keeps_reason_and_size      } 0.8.40: a restart used
  restored_card_huge_keeps_reason_and_size        } to drop the verdict
  restored_cards_raise_no_startup_toast          }  cards' runtime fields
  spec027_restored_card_run_dry_run               Run on the restored card

The project is seeded TRUSTED and launched under AIV_TEST_PROJECT, so the
Run click goes through the frontend gate and stops at the Rust dry-run gate;
the shortcut's target is a windowless wscript that only drops a marker file.

Set AIV_SPEC027_SHOTS=<dir> to also save the visual-review screenshots (the
shortcut card whole-window + a native-resolution crop, the restored binary
and too-large cards, and the tree context menu).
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

# 1.5 MB binary: the restored card must show THIS number, not a blank line.
BLOB_SIZE = 1_572_864
# 21 MB (0.1 MB past the §106 cap) written as a seek, not 21 MB of bytes:
# NTFS only allocates what was written, so the throwaway file costs nothing.
BIG_SIZE = 21 * 1_048_576

# Every toast that ever shows, for the whole run (they auto-hide after 4 s,
# so a poll could miss one). Installed as soon as the app's UI exists: CDP
# answers while the window is still on its placeholder document, and a hook
# placed there dies with the navigation. It scans first — a toast raised
# during boot is still on screen at that moment (4 s lifetime) — then
# watches every DOM change; the guard reads it back and fails if the hook
# is gone.
TOAST_HOOK = """() => {
  window.__toastsSeen = [];
  const scan = () => document.querySelectorAll('.toast').forEach(n => {
    const t = n.innerText.trim();
    if (t && !window.__toastsSeen.includes(t)) window.__toastsSeen.push(t);
  });
  scan();
  new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
}"""


def build_project():
    """Throwaway project: a real shortcut, a real binary, a >20 MB file,
    a text file."""
    if os.path.exists(BASE):
        shutil.rmtree(BASE)
    root = os.path.join(BASE, "LnkRestore")
    os.makedirs(root)
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write("# restore fixture\n")
    with open(os.path.join(root, "blob.dat"), "wb") as f:
        f.write((b"\x00\x01binary\x00\xff" * (BLOB_SIZE // 8 + 1))[:BLOB_SIZE])
    with open(os.path.join(root, "big.bin"), "wb") as f:
        f.seek(BIG_SIZE - 1)
        f.write(b"\0")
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
    """A session saved by 0.8.38: the shortcut and the binary recorded as
    "binary", the >20 MB file as "unsupported" — no runtime fields."""
    return {
        "version": 1,
        "projects": [{
            "id": "p-lnk", "name": "LnkRestore", "rootPath": root,
            "expandedFolders": [],
            "openFiles": [
                {"relativePath": "launcher.lnk", "viewerType": "binary",
                 "pinned": True},
                {"relativePath": "blob.dat", "viewerType": "binary"},
                {"relativePath": "big.bin", "viewerType": "unsupported"},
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

    def card_shot(tag):
        if not SHOTS:
            return
        os.makedirs(SHOTS, exist_ok=True)
        box = pg.evaluate("""() => {
          const r = document.querySelector('.stat-host .stat-card')
              .getBoundingClientRect();
          return { x: Math.max(0, r.left - 16), y: Math.max(0, r.top - 16),
                   width: r.width + 32, height: r.height + 32 };
        }""")
        pg.screenshot(path=os.path.join(SHOTS, tag + ".png"), clip=box)

    def wait_card(pred_js, timeout_s=6):
        """Wait up to timeout_s for the card to satisfy pred_js, then fall
        through: the CHECK reports what is on screen, a wait must never be
        the thing that fails (a raised wait hides every later guard)."""
        try:
            pg.wait_for_function(
                "() => { const c = document.querySelector('.stat-host .stat-card');"
                " return !!c && (%s); }" % pred_js, timeout=timeout_s * 1000)
        except Exception:
            pass

    marker = os.path.join(root, "launched.marker")

    # The seeded active tab is the shortcut: its card must be there at boot.
    pg.wait_for_selector(".stat-host .stat-card", timeout=10000)

    # 0.8.40: NO toast at startup. Until 0.8.39 the first content catch-up
    # reported a restored stat card's first size fill as "file changed", so
    # an exe / shortcut / media card that was the active tab raised
    # "✓ … updated" on every launch — nothing had changed. (The 0.8.39 round
    # mistook it for a watcher toast and waited it out; lessons L61.)
    time.sleep(2.0)  # the catch-up lands within a few hundred ms of boot
    seen = pg.evaluate(
        "() => Array.isArray(window.__toastsSeen) ? window.__toastsSeen : null")
    # One startup toast is NOT a product signal: the launcher's auto-add of
    # the test project (AIV_TEST_PROJECT) finds it already in the seeded
    # session and reports "… is already open — switched to its tab." — the
    # test hook talking. The defect class here is the content catch-up's
    # "✓ <file> updated", so that is what must be absent.
    stray = [t for t in (seen or []) if "updated" in t.lower()]
    live = pg.evaluate(
        "() => [...document.querySelectorAll('.toast')]"
        ".filter(n => /updated/i.test(n.innerText)).length")
    check("restored_cards_raise_no_startup_toast",
          seen is not None and not stray and live == 0,
          "hook=%r updated-toasts=%r live=%d" % (seen, stray, live))

    txt = card_text()
    check("spec027_restored_lnk_tab_becomes_info_card",
          "windows shortcut" in txt
          and labels() == ["Run", "Show in File Explorer"]
          and "binary file" not in txt
          and "open with default app" not in txt
          and "launcher.lnk" in pg.locator(".file-tab.active").inner_text().lower()
          and tab("launcher.lnk").locator(".pin").count() == 1,
          "card=%r tabs=%r" % (txt[:160], labels()))

    # Size / Modified are runtime-only: the restored card gets them from the
    # first catch-up (reloadFile's stat-card branch), never from the state file.
    wait_card("/size:/i.test(c.innerText) && /modified:/i.test(c.innerText)")
    check("restored_card_exe_family_shows_size_and_modified",
          "size:" in card_text() and "modified:" in card_text(),
          repr(card_text()[:200]))

    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, "spec027-lnk-card-full.png"))
        card_shot("spec027-lnk-card-crop")

    # CONTROL: a real binary persisted the same way keeps the binary-card
    # family — the upgrade is selective, not "every old binary becomes a
    # card".
    tab("blob.dat").click()
    wait_card("/\\d+\\.\\d\\s*mb/i.test(c.innerText)")
    time.sleep(0.3)
    ctl = card_text()
    check("spec027_restored_real_binary_keeps_binary_card",
          labels() == ["Open with Default App", "Show in File Explorer"]
          and "windows shortcut" not in ctl
          and ("cannot display this file." in ctl or "binary file" in ctl),
          "card=%r labels=%r" % (ctl[:160], labels()))

    # 0.8.40: the verdict card keeps its specific reason AND its size.
    # Before, the reason (a runtime-only field) was not restored — the card
    # fell through to "Cannot display this file." — and the size line never
    # got its number back: it read " MB" for the whole session.
    check("restored_card_binary_keeps_reason_and_size",
          "binary file — not shown as text." in ctl
          and "%.1f mb" % (BLOB_SIZE / 1_048_576) in ctl
          and "cannot display" not in ctl,
          "card=%r" % ctl[:200])
    card_shot("restore-binary-card")

    # Same for the >20 MB card: its verdict is "huge", its size is real.
    tab("big.bin").click()
    wait_card("/\\d+\\.\\d\\s*mb/i.test(c.innerText)")
    time.sleep(0.3)
    big = card_text()
    check("restored_card_huge_keeps_reason_and_size",
          "file is larger than 20 mb" in big
          and "%.1f mb" % (BIG_SIZE / 1_048_576) in big
          and "cannot display" not in big
          and labels() == ["Open with Default App", "Show in File Explorer"],
          "card=%r" % big[:200])
    card_shot("restore-huge-card")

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
            pg.evaluate(TOAST_HOOK)
            scenario(pg, check, root)
            br.close()
    finally:
        aivlaunch.kill_tree(inst)


if __name__ == "__main__":
    # Every guard must have run: a scenario that raises mid-way must not
    # pass as "no failures".
    EXPECTED = 7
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
