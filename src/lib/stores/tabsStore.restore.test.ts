/**
 * Session-restore guards for the stat cards (0.8.40). Three user-visible
 * faults had one shape: size / modified / reason are runtime-only fields
 * and nothing refilled them after a restart —
 *  - a restored binary / too-large card lost its reason and fell through to
 *    the generic "Cannot display this file.";
 *  - its size line rendered blank (" MB") for the whole session;
 *  - an exe/media card's FIRST stat fill was reported as "file changed", so
 *    a card that was the active tab raised "✓ … updated" on every startup
 *    and every switch back to its project.
 * The tab store itself is under test here; everything it talks to is mocked.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

const { inspectFile } = vi.hoisted(() => ({ inspectFile: vi.fn() }));

vi.mock("$lib/services/tauri", () => ({
  inspectFile,
  readTextFile: vi.fn(),
  readMediaFile: vi.fn(),
  readBinaryFile: vi.fn(),
}));
vi.mock("@tauri-apps/plugin-dialog", () => ({ ask: vi.fn() }));
vi.mock("$lib/stores/toastStore.svelte", () => ({ toast: vi.fn() }));
vi.mock("$lib/i18n/t.svelte", () => ({
  t: (k: string) => k,
  tf: (k: string) => k,
  rt: (e: unknown) => String(e),
}));
vi.mock("$lib/stores/diagnosticsStore.svelte", () => ({
  diagError: vi.fn(),
  diagEvent: vi.fn(),
}));
vi.mock("$lib/stores/fileTreeStore.svelte", () => ({
  revealInTree: vi.fn(),
}));
vi.mock("$lib/stores/gitStore.svelte", () => ({ closeGitView: vi.fn() }));

import type { FileInspection } from "$lib/services/tauri";
import { toast } from "$lib/stores/toastStore.svelte";
import {
  reloadFile,
  reloadOpenTabs,
  restoreTabs,
  tabsState,
} from "$lib/stores/tabsStore.svelte";

const ROOT = "C:\\Proj";

function stat(sizeBytes: number, modified: number | null = null): FileInspection {
  return { sizeBytes, sizeClass: "normal", encoding: "utf8", isBinary: false, modified };
}

/** A session as the state file carries it: identity + type only. */
function restore(files: { relativePath: string; viewerType: string }[], active: string) {
  restoreTabs(
    ROOT,
    files.map((f) => ({ relativePath: f.relativePath, viewerType: f.viewerType as never })),
    active,
  );
  return tabsState.byRoot[ROOT]!.openFiles;
}

const tabOf = (rel: string) =>
  tabsState.byRoot[ROOT]!.openFiles.find((t) => t.relativePath === rel)!;

beforeEach(() => {
  inspectFile.mockReset();
  vi.mocked(toast).mockReset();
});

describe("restoreTabs — verdict cards keep their reason (0.8.40)", () => {
  it("a tab persisted as binary / unsupported gets the verdict its type names", () => {
    const [bin, huge] = restore(
      [
        { relativePath: "a.bin", viewerType: "binary" },
        { relativePath: "b.log", viewerType: "unsupported" },
      ],
      "a.bin",
    );
    expect(bin!.viewerType).toBe("binary");
    expect(bin!.unsupportedReason).toBe("binary");
    expect(huge!.viewerType).toBe("unsupported");
    expect(huge!.unsupportedReason).toBe("huge");
  });

  it("every other type carries no verdict — the field is simply absent", () => {
    const types = ["markdown", "pdf", "text", "code", "json", "image", "media"];
    const tabs = restore(
      types.map((viewerType, i) => ({ relativePath: `f${i}.x`, viewerType })),
      "f0.x",
    );
    for (const tab of tabs) {
      expect("unsupportedReason" in tab).toBe(false);
    }
  });

  it("the reason follows the FINAL type: a .lnk upgraded to the card (spec-027 D4) has none", () => {
    const [lnk, exe] = restore(
      [
        { relativePath: "s.lnk", viewerType: "binary" },
        { relativePath: "e.exe", viewerType: "unsupported" },
      ],
      "s.lnk",
    );
    expect(lnk!.viewerType).toBe("executable");
    expect("unsupportedReason" in lnk!).toBe(false);
    expect(exe!.viewerType).toBe("executable");
    expect("unsupportedReason" in exe!).toBe(false);
  });
});

describe("reloadFile — the first stat fill of a restored card is not a change", () => {
  it.each(["executable", "media", "binary", "unsupported"])(
    "%s: numbers arrive, nothing is reported changed",
    async (viewerType) => {
      restore([{ relativePath: "card.x", viewerType }], "card.x");
      inspectFile.mockResolvedValue(stat(1536, 1_700_000_000_000));
      await expect(reloadFile(ROOT, "card.x")).resolves.toBe(false);
      const tab = tabOf("card.x");
      expect(tab.sizeBytes).toBe(1536);
      expect(tab.modifiedMs).toBe(1_700_000_000_000);
      expect(tab.contentRev).toBeUndefined(); // no remount either
    },
  );

  it("a real change on disk IS reported — with new numbers and a remount", async () => {
    restore([{ relativePath: "tool.exe", viewerType: "executable" }], "tool.exe");
    inspectFile.mockResolvedValueOnce(stat(1536, 1_700_000_000_000));
    await reloadFile(ROOT, "tool.exe");
    inspectFile.mockResolvedValueOnce(stat(4096, 1_700_000_001_000));
    await expect(reloadFile(ROOT, "tool.exe")).resolves.toBe(true);
    const tab = tabOf("tool.exe");
    expect(tab.sizeBytes).toBe(4096);
    expect(tab.modifiedMs).toBe(1_700_000_001_000);
    expect(tab.contentRev).toBe(1);
  });

  it("an unchanged file stays silent on the next pass", async () => {
    restore([{ relativePath: "tool.exe", viewerType: "executable" }], "tool.exe");
    inspectFile.mockResolvedValue(stat(1536, 1_700_000_000_000));
    await reloadFile(ROOT, "tool.exe");
    await expect(reloadFile(ROOT, "tool.exe")).resolves.toBe(false);
    expect(tabOf("tool.exe").contentRev).toBeUndefined();
  });

  it("a vanished file flags the tab deleted; one that comes back is a change", async () => {
    restore([{ relativePath: "tool.exe", viewerType: "executable" }], "tool.exe");
    inspectFile.mockResolvedValueOnce(stat(1536, 1_700_000_000_000));
    await reloadFile(ROOT, "tool.exe");
    inspectFile.mockRejectedValueOnce(new Error("Not found"));
    await expect(reloadFile(ROOT, "tool.exe")).resolves.toBe(false);
    expect(tabOf("tool.exe").deleted).toBe(true);
    inspectFile.mockResolvedValueOnce(stat(1536, 1_700_000_000_000));
    await expect(reloadFile(ROOT, "tool.exe")).resolves.toBe(true);
    expect(tabOf("tool.exe").deleted).toBe(false);
  });
});

describe("reloadOpenTabs — no startup toast for a restored stat card", () => {
  it.each(["executable", "binary"])(
    "an active restored %s card does not raise 'updated'",
    async (viewerType) => {
      restore([{ relativePath: "card.x", viewerType }], "card.x");
      inspectFile.mockResolvedValue(stat(1536, 1_700_000_000_000));
      await reloadOpenTabs(ROOT);
      expect(inspectFile).toHaveBeenCalledTimes(1);
      expect(toast).not.toHaveBeenCalled();
    },
  );
});
