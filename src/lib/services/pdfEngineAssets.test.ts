import { readdirSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

import { describe, expect, it } from "vitest";

import {
  ENGINE_ASSET_DIRS,
  ENGINE_WASM_NOT_SHIPPED,
  ENGINE_WASM_SHIPPED,
  engineAssetUrls,
} from "./pdfEngineAssets";

// spec-029 (0.8.46): pdf.js fetches its decoder components and character
// tables by URL; the app ships them and points the engine at them. The
// unit guards the POINTING (R5: nothing else is switched on) and keeps the
// shipped / not-shipped lists honest against the installed engine. The
// files themselves are checked byte for byte by the PDF e2e suite.
const engineWasm = path.join(
  path.dirname(createRequire(import.meta.url).resolve("pdfjs-dist/package.json")),
  "wasm",
);

describe("engineAssetUrls", () => {
  it("points at two directories under the app's own origin", () => {
    const urls = engineAssetUrls("http://tauri.localhost/");
    expect(urls.wasmUrl).toBe(`http://tauri.localhost/${ENGINE_ASSET_DIRS.wasm}/`);
    expect(urls.cMapUrl).toBe(`http://tauri.localhost/${ENGINE_ASSET_DIRS.cmaps}/`);
    expect(urls.cMapPacked).toBe(true);
  });

  it("resolves relative to whatever base the app is served from", () => {
    expect(engineAssetUrls("http://localhost:1420/index.html").wasmUrl)
      .toBe("http://localhost:1420/pdfjs/wasm/");
    expect(engineAssetUrls("http://tauri.localhost/sub/index.html").cMapUrl)
      .toBe("http://tauri.localhost/sub/pdfjs/cmaps/");
  });

  it("switches on exactly the decoders and the character tables — no standard fonts, no colour management, no worker fetch", () => {
    expect(Object.keys(engineAssetUrls("http://x/")).sort())
      .toEqual(["cMapPacked", "cMapUrl", "wasmUrl"]);
  });
});

describe("engine wasm list (spec-029 D2)", () => {
  it("classifies every decoder component the engine ships — nothing slips by, nothing stale", () => {
    const shipped = new Set<string>(ENGINE_WASM_SHIPPED);
    const every = readdirSync(engineWasm).filter((f) => f.endsWith(".wasm"));
    // the guard only bites if it is looking at a real engine directory
    expect(every.length).toBeGreaterThanOrEqual(3);
    const unclassified = every.filter(
      (f) => !shipped.has(f) && !(f in ENGINE_WASM_NOT_SHIPPED),
    );
    expect(unclassified).toEqual([]);
    const stale = [...shipped].filter((f) => !every.includes(f));
    expect(stale).toEqual([]);
    // a "left out" entry that is also shipped would make both lists lies
    for (const f of shipped) expect(f in ENGINE_WASM_NOT_SHIPPED).toBe(false);
  });
});
