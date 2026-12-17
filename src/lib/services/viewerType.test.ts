/**
 * Routing-table guards (spec-027): a Windows shortcut rides the exe
 * channel — same info card, launch-only — and the session-restore rule
 * lets the extension-decided cards win over stale persisted verdicts.
 */
import { describe, expect, it } from "vitest";
import {
  isShortcutName,
  rederivePersistedViewerType,
  viewerTypeFor,
} from "$lib/services/viewerType";

describe("viewerTypeFor — .lnk joins the exe card (spec-027 D1)", () => {
  it("routes .lnk, any case, to the executable info card", () => {
    expect(viewerTypeFor("launcher.lnk")).toBe("executable");
    expect(viewerTypeFor("docs/review-tool.lnk")).toBe("executable");
    expect(viewerTypeFor("TOOL.LNK")).toBe("executable");
    expect(isShortcutName("a.lnk")).toBe(true);
    expect(isShortcutName("a.LnK")).toBe(true);
  });

  it("leaves every neighbouring kind where it was (nothing else moves)", () => {
    expect(viewerTypeFor("tool.exe")).toBe("executable");
    expect(viewerTypeFor("start.bat")).toBe("code"); // scripts stay editable text
    expect(viewerTypeFor("link.url")).toBe("text"); // .url keeps its own browser path
    expect(viewerTypeFor("setup.msi")).toBe("text");
    expect(viewerTypeFor("clip.mp4")).toBe("media");
    expect(viewerTypeFor("blob.dat")).toBe("text"); // unknown ext: decided at open time
    for (const n of ["a.exe", "a.url", "a.txt", "a", "lnk", "a.lnk.bak"]) {
      expect(isShortcutName(n)).toBe(false);
    }
  });
});

describe("rederivePersistedViewerType — stat cards win at restore (spec-027 D4)", () => {
  it("upgrades a stale binary verdict for extension-decided cards", () => {
    expect(rederivePersistedViewerType("launcher.lnk", "binary")).toBe("executable");
    expect(rederivePersistedViewerType("tool.exe", "binary")).toBe("executable");
    expect(rederivePersistedViewerType("clip.mp4", "binary")).toBe("media");
    expect(rederivePersistedViewerType("launcher.lnk", "unsupported")).toBe("executable");
  });

  it("keeps the persisted verdict for everything else", () => {
    // a real binary stays binary — the restore does not re-read its bytes
    expect(rederivePersistedViewerType("blob.dat", "binary")).toBe("binary");
    expect(rederivePersistedViewerType("lib.dll", "binary")).toBe("binary");
    expect(rederivePersistedViewerType("big.bin", "unsupported")).toBe("unsupported");
    expect(rederivePersistedViewerType("README.md", "markdown")).toBe("markdown");
    expect(rederivePersistedViewerType("main.py", "code")).toBe("code");
    expect(rederivePersistedViewerType("notes.txt", "text")).toBe("text");
  });
});
