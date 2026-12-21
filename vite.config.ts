import {
  copyFileSync,
  createReadStream,
  mkdirSync,
  readdirSync,
  readFileSync,
} from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath, URL } from "node:url";
import { defineConfig, type Plugin } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";
import {
  ENGINE_ASSET_DIRS,
  ENGINE_WASM_LICENSES,
  ENGINE_WASM_SHIPPED,
} from "./src/lib/services/pdfEngineAssets";

// App version for the UI (UpdateButton tooltip): stamped at build time
// from package.json — keep it in sync with tauri.conf.json when bumping.
const version = JSON.parse(
  readFileSync(fileURLToPath(new URL("./package.json", import.meta.url)), "utf8"),
).version;

const ENGINE_ROOT = path.dirname(
  createRequire(import.meta.url).resolve("pdfjs-dist/package.json"),
);

/**
 * pdf.js decoder components + character tables: into the build output, and
 * through the dev server (spec-029, 0.8.46). The LIST lives in
 * src/lib/services/pdfEngineAssets.ts — the same constants PdfViewer turns
 * into URLs (decision D2: one fact, one home). Nothing is committed: the
 * files are copied from the installed engine, so they always match its
 * version. `pnpm tauri build` runs vite first; cargo embeds dist/ after.
 */
function pdfEngineAssets(): Plugin {
  const wasmDir = path.join(ENGINE_ROOT, "wasm");
  const cmapDir = path.join(ENGINE_ROOT, "cmaps");
  /** [source file, destination relative to the build output] */
  const files: [string, string][] = [
    ...[...ENGINE_WASM_SHIPPED, ...ENGINE_WASM_LICENSES].map((name): [string, string] => [
      path.join(wasmDir, name),
      `${ENGINE_ASSET_DIRS.wasm}/${name}`,
    ]),
    ...readdirSync(cmapDir)
      .filter((name) => name.endsWith(".bcmap"))
      .map((name): [string, string] => [
        path.join(cmapDir, name),
        `${ENGINE_ASSET_DIRS.cmaps}/${name}`,
      ]),
  ];
  const byUrl = new Map(files.map(([src, dst]) => [`/${dst}`, src]));
  let outDir = "dist";
  return {
    name: "aiv:pdf-engine-assets",
    configResolved(config) {
      outDir = path.resolve(config.root, config.build.outDir);
    },
    // `pnpm tauri dev`: the same files the build ships.
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const src = req.url && byUrl.get(new URL(req.url, "http://localhost").pathname);
        if (!src) return next();
        res.setHeader("Content-Type", "application/octet-stream");
        createReadStream(src).pipe(res);
      });
    },
    // `vite build` — and so the first half of `pnpm tauri build`.
    writeBundle() {
      for (const [src, dst] of files) {
        const to = path.join(outDir, dst);
        mkdirSync(path.dirname(to), { recursive: true });
        copyFileSync(src, to);
      }
    },
  };
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [svelte(), pdfEngineAssets()],
  define: {
    __APP_VERSION__: JSON.stringify(version),
  },
  resolve: {
    alias: {
      $lib: fileURLToPath(new URL("./src/lib", import.meta.url)),
    },
  },
  // Tauri reads the dev server port from tauri.conf.json; keep them in sync.
  server: {
    port: 1420,
    strictPort: true,
    // Never watch Rust build output: cargo locks files under target/ while
    // compiling, and fs.watch on a locked exe throws EBUSY (fatal on Node 26).
    watch: {
      ignored: ["**/src-tauri/**"],
    },
  },
  build: {
    outDir: "dist",
  },
  clearScreen: false,
});
