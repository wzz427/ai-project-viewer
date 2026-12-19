/**
 * Shared pdf.js engine lifecycle (V1.5 §94/§96, spec-005).
 *
 * The library loads on first open only. Each document gets its OWN worker:
 * pdf.js `loadingTask.destroy()` destroys the worker it used
 * unconditionally — sharing one workerPort across documents lets the first
 * closed document kill the engine for the rest (found the hard way,
 * spec-005 acceptance round). A per-document worker makes destroy() clean
 * up exactly its own thread.
 *
 * Owner 2026-10-02: closing the LAST pdf tab must also unload what
 * remains — the worker thread is terminated there so an idle app costs
 * nothing; the next open reloads everything.
 *
 * 2026-12-19 (spec-028 N4, heap-snapshot evidence): pdf.js files the port
 * we hand it in a module-level slot and only ever REPLACES it, so the
 * terminated thread object — with its listeners, their closures, our
 * component scope and the whole DOM of the tab — stayed reachable until the
 * next PDF open. The slot is now emptied when the engine is released.
 */

import { tabsState } from "$lib/stores/tabsStore.svelte";

type PdfLib = typeof import("pdfjs-dist/legacy/build/pdf.mjs");

let lib: PdfLib | null = null;
let worker: Worker | null = null;
/** Font faces present on the page before the first PDF of this session
 *  opened. pdf.js registers every document's embedded fonts on
 *  `document.fonts` and does not take them off when the document is
 *  destroyed (measured 2026-12-19: one more FontFace per open/close cycle,
 *  spec-028 N4). The set is document-global, so the additions can only be
 *  dropped when the LAST pdf tab closes — an earlier close would pull fonts
 *  out from under tabs that are still rendering. */
let fontsBaseline: Set<FontFace> | null = null;

function kill(w: Worker | null): void {
  try {
    w?.terminate();
  } catch {
    // already dead — nothing to do
  }
}

/**
 * Ensures the library is loaded and installs a FRESH worker for the
 * document that is about to open. Call once per document load.
 */
export async function acquireLib(): Promise<PdfLib> {
  if (!lib) {
    fontsBaseline ??= new Set(document.fonts);
    lib = await import("pdfjs-dist/legacy/build/pdf.mjs");
  }
  const WorkerCtor = (
    await import("pdfjs-dist/legacy/build/pdf.worker.min.mjs?worker")
  ).default;
  // previous document's destroy() already took it down
  kill(worker);
  worker = new WorkerCtor();
  lib.GlobalWorkerOptions.workerPort = worker;
  return lib;
}

/** Any pdf tabs left anywhere (all projects)? */
function pdfTabsRemain(): boolean {
  for (const st of Object.values(tabsState.byRoot)) {
    if (st.openFiles.some((t) => t.viewerType === "pdf")) return true;
  }
  return false;
}

/**
 * Called from PdfViewer cleanup: when the last pdf tab is gone, kill the
 * worker thread and drop the library; the next open reloads everything.
 */
export function releaseEngineIfIdle(): void {
  if (pdfTabsRemain()) return;
  kill(worker);
  worker = null;
  if (lib) {
    // Take the port out of pdf.js's module-level slot so the thread object
    // can go with everything hanging off it.
    try {
      lib.GlobalWorkerOptions.workerPort = null;
    } catch {
      // setter refuses nothing but a non-Worker; null is always accepted
    }
  }
  lib = null;
  if (fontsBaseline) {
    for (const face of document.fonts) {
      if (!fontsBaseline.has(face)) {
        // delete() rejects while the face is still loading — wait it out.
        const drop = () => void document.fonts.delete(face);
        void face.loaded.then(drop, drop);
      }
    }
  }
  fontsBaseline = null;
}
