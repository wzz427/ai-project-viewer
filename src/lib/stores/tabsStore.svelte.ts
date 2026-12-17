/**
 * Per-project file tabs (V1.5 §21 FileTabState + §46 tab layer).
 * In-memory until Phase 4; identities are project-relative paths (§18).
 *
 * Content cache is runtime-only (not part of the session shape): viewers
 * re-read through it on tab switch; Ctrl+R invalidates it (§82 manual slice
 * until the Phase 9 watcher).
 */

import { ask } from "@tauri-apps/plugin-dialog";
import { SvelteMap } from "svelte/reactivity";
import {
  inspectFile,
  readBinaryFile,
  readMediaFile,
  readTextFile,
  type FileEncoding,
} from "$lib/services/tauri";
import {
  fileNameOf,
  isImageName,
  isPdfName,
  rederivePersistedViewerType,
  viewerTypeFor,
  type ViewerType,
} from "$lib/services/viewerType";
import { toast } from "$lib/stores/toastStore.svelte";
import { t, tf, rt } from "$lib/i18n/t.svelte";
import { diagError, diagEvent } from "$lib/stores/diagnosticsStore.svelte";
import { renamedRel } from "$lib/services/watcherApply";
import { revealInTree } from "$lib/stores/fileTreeStore.svelte";
import { closeGitView } from "$lib/stores/gitStore.svelte";

export type MarkdownMode = "rendered" | "source";

/** §21 FileTabState.pdfState (+ zoomMode extension, spec-005 D6 family:
 *  fit modes must survive a tab switch, not just the numeric zoom). */
export interface PdfState {
  page: number;
  zoom: number;
  zoomMode: "fit-width" | "fit-page" | "custom";
  scrollPosition?: number;
}

/** §21 FileTabState (+ runtime-only fields marked below). */
export interface RuntimeTab {
  relativePath: string;
  viewerType: ViewerType;
  markdownMode?: MarkdownMode;
  /** runtime-only: JSON viewer formatted/source toggle. */
  jsonMode?: "formatted" | "source";
  /** runtime-only: last scroll offset for restore (§160.5 unmount). */
  scrollPosition?: number;
  cursorLine?: number;
  encoding?: FileEncoding;
  pdfState?: PdfState;
  /** runtime-only: file vanished from disk (§83). */
  deleted?: boolean;
  /** runtime-only: pinned tabs are never replaced; while any tab is pinned,
   *  new files recycle an unpinned slot (owner 2026-10-01 item 8). */
  pinned?: boolean;
  /** runtime-only: why "unsupported" (binary guard verdict etc.). */
  unsupportedReason?: "binary" | "huge";
  sizeBytes?: number;
  /** runtime-only: Executable Info card fields (§122). */
  modifiedMs?: number;
  /** runtime-only: bumped on every external content reload (spec-009
   *  D3) — rides ActiveViewer's {#key} so CodeMirror/PDF viewers (which
   *  build their state once at mount) remount with fresh content while
   *  the §160.5 save/restore keeps the scroll position. */
  contentRev?: number;
}

interface ProjectTabs {
  openFiles: RuntimeTab[];
  activeFileRelativePath: string | null;
}

export const tabsState = $state({
  byRoot: {} as Record<string, ProjectTabs>,
});

type Cached =
  | { kind: "text"; text: string; encoding: FileEncoding }
  | { kind: "media"; dataUrl: string }
  | { kind: "pdf"; data: ArrayBuffer };

// SvelteMap, NOT $state(new Map()): the $state deep proxy only wraps plain
// objects and arrays (svelte proxy.js returns other prototypes as-is), so
// a raw Map has no reactivity — writes would never re-run the viewers'
// content derivations (spec-004: restored tabs stuck on "Loading…" until
// this was switched to the official reactive container).
const contentCache = new SvelteMap<string, Cached>();

function projectTabs(rootPath: string): ProjectTabs {
  const existing = tabsState.byRoot[rootPath];
  if (existing) return existing;
  tabsState.byRoot[rootPath] = { openFiles: [], activeFileRelativePath: null };
  // Return the PROXY from the store, never a raw local: the raw object's
  // writes are invisible to reactivity — they only ever "worked" because
  // the assignment above happened to flush a render before anything else
  // read the record (found by inspection during the 2026-10-12 freeze
  // hunt; every other path already round-trips through the store).
  const stored = tabsState.byRoot[rootPath];
  if (stored) return stored;
  throw new Error(`projectTabs: record for ${rootPath} vanished after creation`);
}

function cacheKey(rootPath: string, rel: string) {
  return `${rootPath}\n${rel}`;
}

export function cachedContent(
  rootPath: string,
  rel: string,
): Cached | undefined {
  return contentCache.get(cacheKey(rootPath, rel));
}

/** The project's active file (relative path) — the tree highlight's
 * single source (owner 2026-10-10: tree/tab highlights had drifted). */
export function activeRelOf(rootPath: string): string | null {
  return tabsState.byRoot[rootPath]?.activeFileRelativePath ?? null;
}

/** Rels of the project's OPEN files (spec-018 B): the file tree derives
 * its temp-display chain from this — reading tabsState inside a $derived
 * keeps that derivation live. */
export function openRelsOf(rootPath: string): string[] {
  return tabsState.byRoot[rootPath]?.openFiles.map((t) => t.relativePath) ?? [];
}

export function activeTab(rootPath: string): RuntimeTab | undefined {
  const st = tabsState.byRoot[rootPath];
  if (!st?.activeFileRelativePath) return undefined;
  return st.openFiles.find(
    (t) => t.relativePath === st.activeFileRelativePath,
  );
}

function addOrActivate(rootPath: string, tab: RuntimeTab) {
  const st = projectTabs(rootPath);
  // A real file becoming the content closes the single-slot git view
  // (spec-007 D3): the viewer body shows one thing at a time.
  closeGitView();
  const existing = st.openFiles.find(
    (t) => t.relativePath === tab.relativePath,
  );
  if (existing) {
    diagEvent(`tab-activate ${tab.relativePath}`);
    // Re-open keeps position and per-tab state, refreshes the verdicts.
    // pdfState rides the same keep-list (spec-012 M1): openFile's PDF
    // branch constructs `page: 1` defaults, which used to reset the
    // reading position of an ALREADY-OPEN pdf tab on every tree re-open.
    Object.assign(existing, tab, {
      markdownMode: existing.markdownMode ?? tab.markdownMode,
      jsonMode: existing.jsonMode ?? tab.jsonMode,
      scrollPosition: existing.scrollPosition,
      pinned: existing.pinned,
      pdfState: existing.pdfState ?? tab.pdfState,
    });
    st.activeFileRelativePath = tab.relativePath;
    void revealInTree(rootPath, tab.relativePath);
    return;
  }
  // Pin model (owner 2026-10-01, clarified same day): with NOTHING pinned,
  // tabs accumulate normally — no preview concept, no surprise replacement.
  // Once at least one tab is pinned, new files RECYCLE an unpinned slot:
  // the active tab if unpinned, else the last unpinned one; only when every
  // tab is pinned does a new tab open.
  const activeIdx = st.openFiles.findIndex(
    (t) => t.relativePath === st.activeFileRelativePath,
  );
  const active = activeIdx === -1 ? undefined : st.openFiles[activeIdx];
  const anyPinned = st.openFiles.some((t) => t.pinned);
  let target = -1;
  if (anyPinned) {
    target =
      active && !active.pinned
        ? activeIdx
        : st.openFiles.findLastIndex((t) => !t.pinned);
  }
  const replaced = target !== -1 ? st.openFiles[target] : undefined;
  if (replaced) {
    contentCache.delete(cacheKey(rootPath, replaced.relativePath));
    st.openFiles.splice(target, 1, tab);
  } else {
    st.openFiles.push(tab);
  }
  diagEvent(`tab-open ${tab.relativePath}`);
  st.activeFileRelativePath = tab.relativePath;
  void revealInTree(rootPath, tab.relativePath);
}

/** View-mode writes go through the store, never through component props —
 *  a prop reference stopped being live once its menu/viewer unmounted
 *  (owner round 2026-10-01: the first mode-toggle click was silently lost). */
export function setMarkdownMode(
  rootPath: string,
  rel: string,
  mode: MarkdownMode,
) {
  const tab = projectTabs(rootPath).openFiles.find(
    (t) => t.relativePath === rel,
  );
  if (tab) tab.markdownMode = mode;
}

export function setJsonMode(
  rootPath: string,
  rel: string,
  mode: "formatted" | "source",
) {
  const tab = projectTabs(rootPath).openFiles.find(
    (t) => t.relativePath === rel,
  );
  if (tab) tab.jsonMode = mode;
}

/** Persist scroll offsets from unmounting viewers (§160.5 restore). */
export function saveScrollPosition(
  rootPath: string,
  rel: string,
  scrollTop: number,
) {
  const tab = projectTabs(rootPath).openFiles.find(
    (t) => t.relativePath === rel,
  );
  if (tab) tab.scrollPosition = scrollTop;
}

/** Persist PDF view state (§93 page/zoom/scroll; spec-005). */
export function savePdfState(
  rootPath: string,
  rel: string,
  state: PdfState,
) {
  const tab = projectTabs(rootPath).openFiles.find(
    (t) => t.relativePath === rel,
  );
  if (tab) tab.pdfState = state;
}

/** Right-click "Keep Open" — stops this tab from being replaced (item 8). */
export function setTabPinned(rootPath: string, rel: string, pinned: boolean) {
  const tab = projectTabs(rootPath).openFiles.find(
    (t) => t.relativePath === rel,
  );
  if (tab) tab.pinned = pinned;
}

/** Drop landed in the empty band after the last tab -> append at end
 *  (owner gesture "拖到最右侧", 2026-10-01: the band swallowed drops). */
export function moveTabToEnd(rootPath: string, rel: string) {
  const st = projectTabs(rootPath);
  const idx = st.openFiles.findIndex((t) => t.relativePath === rel);
  if (idx === -1 || idx === st.openFiles.length - 1) return;
  const [moved] = st.openFiles.splice(idx, 1);
  if (moved) st.openFiles.push(moved);
}

/**
 * Drag-reorder tabs (owner 2026-10-01 item 9). Cursor-half semantics:
 * before/after the target — without "after" the last slot is unreachable
 * (same bug family as the pinned-row drag, lessons L10 addendum).
 */
export function reorderTabs(
  rootPath: string,
  fromRel: string,
  toRel: string,
  position: "before" | "after" = "before",
) {
  const st = projectTabs(rootPath);
  const from = st.openFiles.findIndex((t) => t.relativePath === fromRel);
  const to = st.openFiles.findIndex((t) => t.relativePath === toRel);
  if (from === -1 || to === -1 || from === to) return;
  const [moved] = st.openFiles.splice(from, 1);
  const anchor = st.openFiles.findIndex((t) => t.relativePath === toRel);
  if (moved)
    st.openFiles.splice(position === "before" ? anchor : anchor + 1, 0, moved);
}

export function activateFile(rootPath: string, rel: string) {
  const st = projectTabs(rootPath);
  if (st.openFiles.some((t) => t.relativePath === rel)) {
    closeGitView();
    diagEvent(`tab-activate ${rel}`);
    st.activeFileRelativePath = rel;
    void revealInTree(rootPath, rel);
    void recheckDeleted(rootPath, rel);
  }
}

export function closeFile(rootPath: string, rel: string) {
  const st = projectTabs(rootPath);
  const idx = st.openFiles.findIndex((t) => t.relativePath === rel);
  if (idx === -1) return;
  st.openFiles.splice(idx, 1);
  contentCache.delete(cacheKey(rootPath, rel));
  if (st.activeFileRelativePath === rel) {
    const next = st.openFiles[Math.min(idx, st.openFiles.length - 1)];
    st.activeFileRelativePath = next ? next.relativePath : null;
    if (next) diagEvent(`tab-activate ${next.relativePath} (neighbor)`);
  }
}

/** Batch closes from the tab context menu (owner 2026-10-13): every tab
 *  left/right of the anchor, or every other tab. Pinned tabs are protected
 *  — pinning is the "keep this around" contract (slot recycling already
 *  honors it), so a bulk close never yanks a pinned tab; unpin or close it
 *  individually. The anchor itself always survives and takes over
 *  activation if the active tab was among the closed. Returns the number
 *  of closed tabs (0 = nothing eligible). */
export function closeSiblingTabs(
  rootPath: string,
  anchorRel: string,
  scope: "left" | "right" | "others",
): number {
  const st = projectTabs(rootPath);
  const idx = st.openFiles.findIndex((t) => t.relativePath === anchorRel);
  if (idx === -1) return 0;
  const doomed = new Set(
    st.openFiles
      .filter(
        (t, i) =>
          !t.pinned &&
          t.relativePath !== anchorRel &&
          (scope === "others" || (scope === "left" ? i < idx : i > idx)),
      )
      .map((t) => t.relativePath),
  );
  if (doomed.size === 0) return 0;
  for (let i = st.openFiles.length - 1; i >= 0; i--) {
    const t = st.openFiles[i];
    if (t && doomed.has(t.relativePath)) {
      st.openFiles.splice(i, 1);
      contentCache.delete(cacheKey(rootPath, t.relativePath));
    }
  }
  if (st.activeFileRelativePath && doomed.has(st.activeFileRelativePath)) {
    activateFile(rootPath, anchorRel);
  }
  return doomed.size;
}

export function cycleTab(rootPath: string, direction: 1 | -1) {
  const st = projectTabs(rootPath);
  if (st.openFiles.length < 2) return;
  const idx = st.openFiles.findIndex(
    (t) => t.relativePath === st.activeFileRelativePath,
  );
  const next =
    st.openFiles[(idx + direction + st.openFiles.length) % st.openFiles.length];
  if (!next) return;
  closeGitView();
  // Suffix "(cycle)": the 2026-10-12 field log had a viewer swap with NO
  // tab event before it — Ctrl+Tab was the only store-active writer that
  // did not trace. Same for the neighbor promotion in closeFile below.
  diagEvent(`tab-activate ${next.relativePath} (cycle)`);
  st.activeFileRelativePath = next.relativePath;
  void revealInTree(rootPath, next.relativePath);
}

/** §83 detection point: tab activation and Ctrl+R (spec-003 D5). */
async function recheckDeleted(rootPath: string, rel: string) {
  try {
    await inspectFile(rootPath, rel);
    const tab = projectTabs(rootPath).openFiles.find(
      (t) => t.relativePath === rel,
    );
    if (tab) tab.deleted = false;
  } catch {
    const tab = projectTabs(rootPath).openFiles.find(
      (t) => t.relativePath === rel,
    );
    if (tab) tab.deleted = true;
  }
}

/**
 * Open a file from the tree through the §101 pipeline (spec-003 R3):
 * binary → binary placeholder; >20 MB → huge placeholder; 5–20 MB text →
 * confirm dialog first (§106); images ride the media channel.
 */
export async function openFile(rootPath: string, rel: string) {
  let info;
  try {
    info = await inspectFile(rootPath, rel);
  } catch (err) {
    toast(tf("toast.cannotOpenFile", { err: rt(err) }), { kind: "error" });
    return;
  }

  // Routing order matters (owner 2026-10-01 item 10 + spec-005 D4):
  // JPEG/PNG/GIF bytes legitimately contain NULLs and PDFs are binary by
  // design, so extension-based channels must be routed BEFORE the binary
  // verdict. PDFs skip the text-size dialogs entirely (§95 page pipeline).
  if (isPdfName(rel)) {
    try {
      const data = await readBinaryFile(rootPath, rel);
      contentCache.set(cacheKey(rootPath, rel), { kind: "pdf", data });
      addOrActivate(rootPath, {
        relativePath: rel,
        viewerType: "pdf",
        pdfState: { page: 1, zoom: 1, zoomMode: "fit-width" },
        sizeBytes: info.sizeBytes,
      });
    } catch (err) {
      toast(tf("toast.cannotOpenPdf", { err: rt(err) }), { kind: "error" });
    }
    return;
  }

  // §122: the .exe info card is stat-only — route before the binary
  // verdict (an .exe is binary by nature) and before the huge guard
  // (no content is read, so size is irrelevant).
  if (viewerTypeFor(rel) === "executable") {
    addOrActivate(rootPath, {
      relativePath: rel,
      viewerType: "executable",
      sizeBytes: info.sizeBytes,
      modifiedMs: info.modified ?? undefined,
    });
    return;
  }

  // Media info card: stat-only like .exe. A tree click on a video/audio
  // file means "show it here" — the launch lives on the card's button
  // and the tree's right-click Open, never on the click itself (owner
  // 2026-10-24: accidental players from single clicks, "含义必须唯一").
  if (viewerTypeFor(rel) === "media") {
    addOrActivate(rootPath, {
      relativePath: rel,
      viewerType: "media",
      sizeBytes: info.sizeBytes,
      modifiedMs: info.modified ?? undefined,
    });
    return;
  }

  if (info.sizeClass === "huge") {
    addOrActivate(rootPath, {
      relativePath: rel,
      viewerType: "unsupported",
      unsupportedReason: "huge",
      sizeBytes: info.sizeBytes,
    });
    return;
  }

  if (isImageName(rel)) {
    try {
      const media = await readMediaFile(rootPath, rel);
      contentCache.set(cacheKey(rootPath, rel), {
        kind: "media",
        dataUrl: media.dataUrl,
      });
      addOrActivate(rootPath, {
        relativePath: rel,
        viewerType: "image",
        sizeBytes: info.sizeBytes,
      });
    } catch (err) {
      toast(tf("toast.cannotOpenImage", { err: rt(err) }), { kind: "error" });
    }
    return;
  }

  if (info.isBinary) {
    addOrActivate(rootPath, {
      relativePath: rel,
      viewerType: "binary",
      unsupportedReason: "binary",
      sizeBytes: info.sizeBytes,
    });
    return;
  }

  if (info.sizeClass === "large") {
    const yes = await ask(
      tf("viewer.hugeBody", { name: fileNameOf(rel), size: (info.sizeBytes / 1048576).toFixed(1) }),
      { title: t("viewer.hugeTitle"), kind: "warning", okLabel: t("viewer.openAnyway"), cancelLabel: t("common.cancel") },
    );
    if (!yes) return;
  }

  try {
    const content = await readTextFile(rootPath, rel);
    contentCache.set(cacheKey(rootPath, rel), {
      kind: "text",
      text: content.text,
      encoding: content.encoding,
    });
    addOrActivate(rootPath, {
      relativePath: rel,
      viewerType: viewerTypeFor(rel),
      markdownMode: "rendered",
      jsonMode: "formatted",
      encoding: content.encoding,
      sizeBytes: info.sizeBytes,
      scrollPosition: 0,
    });
  } catch (err) {
    toast(tf("toast.cannotOpenFile", { err: rt(err) }), { kind: "error" });
  }
}

/** Ctrl+R slice (§82 manual): reload the active file, toast if it changed. */
export async function refreshActiveFile(rootPath: string) {
  const rel = projectTabs(rootPath).activeFileRelativePath;
  if (!rel) return;
  if (await reloadFile(rootPath, rel)) {
    toast(tf("toast.fileUpdated", { name: fileNameOf(rel) }));
  }
}

/** Tab types whose content lives in contentCache (the ones
 * ensureContentLoaded fills). Stat-only cards (exe/media) and verdict
 * placeholders (binary/huge) have no cache entry by design — seeing no
 * cache for THEM is normal, not staleness. */
const hasContentCacheChannel = (t: RuntimeTab) =>
  t.viewerType !== "binary" &&
  t.viewerType !== "unsupported" &&
  t.viewerType !== "executable" &&
  t.viewerType !== "media";

/**
 * Project-switch / window-focus catch-up (owner 2026-11-07 stale-content
 * report: an article edited while its project was NOT active kept showing
 * the old version after switching back). The watcher only covers the
 * ACTIVE project (§77 single slot), so edits that landed while another
 * project — or another app — was on top are invisible to it; this is the
 * "look again" moment that heals them, one reloadFile per open tab
 * (unchanged files keep their contentRev: no remount, no flicker).
 *
 * Tabs WITHOUT cached content are skipped: a freshly restored tab reads
 * fresh from disk on mount anyway (ensureContentLoaded), and reloading it
 * here would misfire the §82 toast on every startup (reloadFile flags a
 * missing cache as "changed"). Deleted tabs always run: reloadFile revives
 * them if the file came back. Toast = active tab only (spec-009 D4).
 */
export async function reloadOpenTabs(rootPath: string) {
  const st = tabsState.byRoot[rootPath];
  if (!st) return;
  let activeUpdatedName: string | null = null;
  for (const tab of st.openFiles) {
    if (
      !tab.deleted &&
      hasContentCacheChannel(tab) &&
      !cachedContent(rootPath, tab.relativePath)
    ) {
      continue;
    }
    const changed = await reloadFile(rootPath, tab.relativePath);
    if (changed && tab.relativePath === st.activeFileRelativePath) {
      activeUpdatedName = fileNameOf(tab.relativePath);
    }
  }
  if (activeUpdatedName) {
    toast(tf("toast.fileUpdated", { name: activeUpdatedName }));
  }
}

/**
 * Reload ONE open tab's content from disk — the watcher's per-file
 * primitive (§82 automatic slice, spec-009); Ctrl+R is the same function
 * on the active tab. Returns true when the displayed content actually
 * changed (the caller owns the §82 toast). A vanished file flags the tab
 * deleted (§83) instead of throwing; a file that came back revives it.
 */
export async function reloadFile(rootPath: string, rel: string): Promise<boolean> {
  const tab = projectTabs(rootPath).openFiles.find((t) => t.relativePath === rel);
  if (!tab) return false;

  let info;
  try {
    info = await inspectFile(rootPath, rel);
  } catch {
    if (!tab.deleted) tab.deleted = true;
    return false;
  }
  const revived = tab.deleted === true;
  tab.deleted = false;

  if (!hasContentCacheChannel(tab)) {
    // Stat cards — binary / too-large / executable / media: size and
    // modified are runtime-only fields and a restored tab arrives without
    // them, so every pass refills both from this one stat call (no bytes
    // read). "Changed" means the file moved on disk SINCE the card had its
    // numbers: the first fill of a restored card is not a change. Before
    // 0.8.40 it reported one, and an exe/media card that was the active tab
    // misfired the §82 "✓ … updated" toast on every startup and every
    // switch back to its project. The verdict cards used to return here
    // without a refill at all, which left a restarted binary/too-large card
    // on a blank size.
    const modified = info.modified ?? undefined;
    const hadStat = tab.sizeBytes !== undefined;
    const statChanged =
      revived ||
      (hadStat &&
        (tab.sizeBytes !== info.sizeBytes || tab.modifiedMs !== modified));
    tab.sizeBytes = info.sizeBytes;
    tab.modifiedMs = modified;
    if (statChanged) tab.contentRev = (tab.contentRev ?? 0) + 1;
    return statChanged;
  }

  if (tab.viewerType === "image") {
    const media = await readMediaFile(rootPath, rel).catch(() => null);
    if (!media) return false;
    const prev = contentCache.get(cacheKey(rootPath, rel));
    const changed =
      revived || !prev || prev.kind !== "media" || prev.dataUrl !== media.dataUrl;
    if (changed) {
      contentCache.set(cacheKey(rootPath, rel), {
        kind: "media",
        dataUrl: media.dataUrl,
      });
      tab.contentRev = (tab.contentRev ?? 0) + 1;
    }
    return changed;
  }

  if (tab.viewerType === "pdf") {
    const data = await readBinaryFile(rootPath, rel).catch(() => null);
    if (!data) return false;
    const prev = contentCache.get(cacheKey(rootPath, rel));
    // Byte-exact compare would copy the buffer; length is the pragmatic
    // PDF change signal (same-length rewrites are vanishingly rare).
    const changed =
      revived || !prev || prev.kind !== "pdf" || prev.data.byteLength !== data.byteLength;
    if (changed) {
      contentCache.set(cacheKey(rootPath, rel), { kind: "pdf", data });
      tab.contentRev = (tab.contentRev ?? 0) + 1;
    }
    return changed;
  }

  const fresh = await readTextFile(rootPath, rel).catch(() => null);
  if (!fresh) return false;
  const prev = contentCache.get(cacheKey(rootPath, rel));
  const changed =
    revived || !prev || prev.kind !== "text" || prev.text !== fresh.text;
  if (changed) {
    contentCache.set(cacheKey(rootPath, rel), {
      kind: "text",
      text: fresh.text,
      encoding: fresh.encoding,
    });
    tab.encoding = fresh.encoding;
    tab.contentRev = (tab.contentRev ?? 0) + 1;
  }
  return changed;
}

/**
 * §84 rename synchronization for tabs: retarget relativePath (file or
 * ancestor-dir rename), moving the content cache entry along, and keep
 * the active-file identity. Returns the rels that moved (for logging).
 */
export function applyTabRenames(
  rootPath: string,
  renames: { from: string; to: string }[],
): string[] {
  const st = tabsState.byRoot[rootPath];
  if (!st || renames.length === 0) return [];
  const moved: string[] = [];
  for (const tab of st.openFiles) {
    const next = renamedRel(tab.relativePath, renames);
    if (!next) continue;
    // Rename target colliding with another open tab (L33 phantom-rename
    // leftovers, git-style del+add pairs) used to produce two tabs with
    // one rel and two cache entries overwriting each other — the losing
    // tab now dies in place instead (spec-012 M14).
    if (st.openFiles.some((t) => t.relativePath === next)) {
      contentCache.delete(cacheKey(rootPath, tab.relativePath));
      tab.deleted = true;
      continue;
    }
    const prev = contentCache.get(cacheKey(rootPath, tab.relativePath));
    contentCache.delete(cacheKey(rootPath, tab.relativePath));
    if (prev) contentCache.set(cacheKey(rootPath, next), prev);
    tab.relativePath = next;
    moved.push(next);
  }
  if (st.activeFileRelativePath) {
    st.activeFileRelativePath =
      renamedRel(st.activeFileRelativePath, renames) ?? st.activeFileRelativePath;
  }
  return moved;
}

export function forgetTabs(rootPath: string) {
  for (const key of [...contentCache.keys()]) {
    if (key.startsWith(`${rootPath}\n`)) contentCache.delete(key);
  }
  delete tabsState.byRoot[rootPath];
}

/** Why a restored verdict tab is one. `unsupportedReason` is runtime-only
 *  (never persisted — appState.ts's whitelist), but the persisted TYPE
 *  already names the verdict: a "binary" tab is only ever created with
 *  reason "binary" (openFile's binary guard) and "unsupported" only with
 *  "huge" (the >20 MB guards in openFile / ensureContentLoaded). Deriving
 *  it here keeps the two from ever disagreeing; before 0.8.40 nothing did,
 *  and a restarted binary/too-large card fell through to the generic
 *  "Cannot display this file." */
function restoredUnsupportedReason(
  viewerType: ViewerType,
): RuntimeTab["unsupportedReason"] {
  if (viewerType === "binary") return "binary";
  if (viewerType === "unsupported") return "huge";
  return undefined;
}

/** Session restore (Phase 4): adopt persisted tabs — identities and modes
 * only; content is read lazily when a viewer mounts (ensureContentLoaded). */
export function restoreTabs(
  rootPath: string,
  files: {
    relativePath: string;
    viewerType: ViewerType;
    markdownMode?: MarkdownMode;
    jsonMode?: "formatted" | "source";
    pinned?: boolean;
    scrollPosition?: number;
  }[],
  activeRel: string | null,
) {
  tabsState.byRoot[rootPath] = {
    // 0.8.39 (spec-027 D4): one exception to "verdicts stand as-is" — a
    // tab persisted as binary/unsupported whose extension is STAT-CARD
    // decided (a .lnk since 0.8.39) adopts the card instead of restoring as
    // the old dead-end binary card. Rule + rationale live with the routing table.
    // 0.8.40: verdict cards get their reason back, derived from the FINAL
    // type so an upgraded .lnk tab carries no stale binary verdict; their
    // size/modified return with the first content catch-up (reloadFile's
    // stat-card branch), like every other stat card.
    openFiles: files.map((f) => {
      const viewerType = rederivePersistedViewerType(
        f.relativePath,
        f.viewerType,
      );
      const reason = restoredUnsupportedReason(viewerType);
      return reason === undefined
        ? { ...f, viewerType }
        : { ...f, viewerType, unsupportedReason: reason };
    }),
    activeFileRelativePath: activeRel,
  };
}

/**
 * Session-restore companion (spec-004 D4): a restored tab carries identity
 * and modes but no cached content — viewers call this on mount when the
 * cache is empty. Mirrors openFile's routing without dialogs: restoring is
 * automatic, so the 5–20MB confirmation (§106) does not re-apply, and
 * binary/unsupported verdicts from the previous run stand as-is.
 */
export async function ensureContentLoaded(rootPath: string, rel: string) {
  const tab = projectTabs(rootPath).openFiles.find(
    (t) => t.relativePath === rel,
  );
  if (!tab || tab.deleted) return;
  if (tab.viewerType === "binary" || tab.viewerType === "unsupported") return;
  // §122 stat-only cards (exe + media): no content channel to fill
  // (spec-012 L-f11 — the "mirrors openFile" claim now actually holds;
  // falling through to readTextFile used to mark a healthy .exe tab
  // deleted).
  if (tab.viewerType === "executable" || tab.viewerType === "media") return;
  if (contentCache.has(cacheKey(rootPath, rel))) return;

  if (tab.viewerType === "image") {
    const media = await readMediaFile(rootPath, rel).catch(() => null);
    if (media) {
      contentCache.set(cacheKey(rootPath, rel), {
        kind: "media",
        dataUrl: media.dataUrl,
      });
    } else {
      tab.deleted = true;
    }
    return;
  }

  if (tab.viewerType === "pdf") {
    const data = await readBinaryFile(rootPath, rel).catch(() => null);
    if (data) {
      contentCache.set(cacheKey(rootPath, rel), { kind: "pdf", data });
    } else {
      tab.deleted = true;
    }
    return;
  }

  let content: Awaited<ReturnType<typeof readTextFile>> | null = null;
  let readErr = "";
  try {
    content = await readTextFile(rootPath, rel);
  } catch (e) {
    readErr = String(e);
  }
  if (!content) {
    if (readErr.includes("20 MB")) {
      // Grew past the never-send-whole cap since the last run — the huge
      // placeholder is the honest verdict; the deleted state is not
      // (spec-012 L-f11附带).
      tab.viewerType = "unsupported";
      tab.unsupportedReason = "huge";
    } else {
      // Vanished since the last run — same deleted-state contract as §83.
      tab.deleted = true;
    }
    return;
  }
  contentCache.set(cacheKey(rootPath, rel), {
    kind: "text",
    text: content.text,
    encoding: content.encoding,
  });
  tab.encoding = content.encoding;
}
