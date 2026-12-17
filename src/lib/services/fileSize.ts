/**
 * One file-size format for every info card (spec-028 B3 / R8, owner
 * 2026-12-17 "按推荐来，开工"). Until 0.8.40 the binary / too-large cards
 * printed MB only — a 4 KB file read "0.0 MB" — while the executable and
 * media cards switched to KB below 1 MB. Same rule everywhere now: below
 * 1 MB in KB, from 1 MB up in MB, one decimal.
 *
 * The Properties dialog keeps its own formatter on purpose: it also needs
 * GB / TB and rounds large values.
 */
const KB = 1024;
const MB = 1024 * KB;

export function formatFileSize(bytes: number): string {
  const n = Number.isFinite(bytes) && bytes > 0 ? bytes : 0;
  return n >= MB ? `${(n / MB).toFixed(1)} MB` : `${(n / KB).toFixed(1)} KB`;
}
