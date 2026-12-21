/**
 * Engine files the app ships next to its own bundle (spec-029, 0.8.46).
 *
 * pdf.js decodes JBIG2 and JPEG2000 pictures with WASM components and reads
 * CJK character tables from files that are NOT part of the document. It
 * fetches them by URL at runtime and has to be told where (`wasmUrl`,
 * `cMapUrl`). Without them it only warns — the page paints blank while the
 * text layer builds normally (owner 2026-12-21: a scanned paper whose 17
 * pages were all white). We never passed the URLs and never shipped the
 * files.
 *
 * This module is the ONE list of what is shipped and where it lands:
 *   - vite.config.ts copies the files into the build output (and serves
 *     them under `pnpm tauri dev`), reading the same constants;
 *   - PdfViewer hands engineAssetUrls() to getDocument.
 * Decision D2 (spec-029): the copy list and the URLs are one fact; written
 * twice they drift, and nothing goes red when they do.
 *
 * Deliberately NOT shipped (decision D4):
 *   - standard_fonts/ (820 KB): only the SHAPE of a few symbols in 4 of the
 *     owner's 1502 PDFs — they fall back to system fonts, never blank;
 *   - qcms_bg.wasm (colour management): it would change how EVERY PDF is
 *     coloured, and no report points at wrong colours.
 */

/** Directories under the app's own base URL, relative to its root. */
export const ENGINE_ASSET_DIRS = {
  wasm: "pdfjs/wasm",
  cmaps: "pdfjs/cmaps",
} as const;

/** Decoder components copied out of the engine's wasm/ directory. */
export const ENGINE_WASM_SHIPPED = ["jbig2.wasm", "openjpeg.wasm"] as const;

/** Licence notices that travel with the two components above (BSD terms
 *  want the notice redistributed with the binary). */
export const ENGINE_WASM_LICENSES = [
  "LICENSE_JBIG2",
  "LICENSE_PDFJS_JBIG2",
  "LICENSE_OPENJPEG",
  "LICENSE_PDFJS_OPENJPEG",
] as const;

/** Engine wasm files the app leaves out, each with its reason. The unit
 *  test fails on any .wasm the engine ships that is on neither list: a new
 *  component then forces a decision instead of slipping by unnoticed. */
export const ENGINE_WASM_NOT_SHIPPED: Readonly<Record<string, string>> = {
  "qcms_bg.wasm": "ICC colour management — not enabled",
  "quickjs-eval.wasm": "sandbox for scripts embedded in PDFs — never run",
};

/**
 * The parameters pdf.js needs to find those files. `base` is the app's own
 * origin (document.baseURI), so the fetches are same-origin — already
 * inside the CSP's `connect-src 'self'`. With standardFontDataUrl left out,
 * pdf.js keeps `useWorkerFetch` off: the page fetches, the worker compiles.
 */
export function engineAssetUrls(base: string): {
  wasmUrl: string;
  cMapUrl: string;
  cMapPacked: true;
} {
  return {
    wasmUrl: new URL(`${ENGINE_ASSET_DIRS.wasm}/`, base).href,
    cMapUrl: new URL(`${ENGINE_ASSET_DIRS.cmaps}/`, base).href,
    cMapPacked: true,
  };
}
