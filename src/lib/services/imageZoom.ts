/**
 * Pure zoom math for ImageStage / ImageViewer / Lightbox (spec-024 D1-D5):
 *
 * - Fit mode uses CSS max-width/max-height: 100% (never upscales small images),
 *   so actual displayed scale is min(1, stageW / naturalW, stageH / naturalH).
 * - Button (+ / -) and wheel zooms share ZOOM_STEP_FACTOR (1.15, owner
 *   2026-12-02 option A) and always step from the CURRENT effective scale
 *   instead of a hardcoded 1.0, fixing both the ~50% -> 125% jump and the
 *   "zoom-out enlarges a fitted image" inversion.
 * - Minimum zoom relaxes below 10% for ultra-large images whose fit scale is
 *   already under 40%, so zooming out from fit can never enlarge the picture.
 */

export const ZOOM_STEP_FACTOR = 1.15;
export const ZOOM_MAX = 8;
export const ZOOM_MIN_BASE = 0.1;
export const ZOOM_MIN_FLOOR = 0.01;

export type Size = { w: number; h: number };
export type ImageViewMode = "fit" | "actual";

export type ImageStageView = {
  mode: ImageViewMode;
  zoom: number;
  /** Actual displayed scale in both fit and manual modes (null before load/layout). */
  effectiveZoom: number | null;
  natural: Size | null;
};

/** Effective displayed scale under CSS fit mode (max-width/max-height: 100%). */
export function computeFitScale(
  natural: Size | null,
  stage: Size | null,
): number | null {
  if (!natural || !stage) return null;
  if (natural.w <= 0 || natural.h <= 0 || stage.w <= 0 || stage.h <= 0) {
    return null;
  }
  return Math.min(1, stage.w / natural.w, stage.h / natural.h);
}

/** Current actual displayed scale across both modes. */
export function effectiveScale(
  mode: ImageViewMode,
  zoom: number,
  fitScale: number | null,
): number | null {
  return mode === "fit" ? fitScale : zoom;
}

/**
 * Compute next manual zoom when stepping by `factor` from `currentScale`.
 * Floor adapts to fitScale (spec-024 D4) so ultra-large fitted images still
 * shrink smoothly on zoom-out instead of bouncing up to 10%.
 */
export function stepZoom(
  currentScale: number,
  factor: number,
  fitScale: number | null = null,
): number {
  const minZoom =
    fitScale !== null && fitScale > 0
      ? Math.min(ZOOM_MIN_BASE, Math.max(ZOOM_MIN_FLOOR, fitScale * 0.25))
      : ZOOM_MIN_BASE;
  const clamped = Math.min(ZOOM_MAX, Math.max(minZoom, currentScale * factor));
  return +clamped.toFixed(4);
}

/** Whole-percent label for toolbar display, e.g. 0.524 -> "52%". */
export function formatZoomPercent(scale: number | null): string {
  if (scale === null || !Number.isFinite(scale) || scale <= 0) return "";
  return `${Math.round(scale * 100)}%`;
}

/**
 * Active highlight rule for the "100%" preset button (spec-024 D5):
 * only active in manual mode when the rounded percentage is 100%.
 * In fit mode, "Fit" holds the active state even if a small image sits at 100%.
 */
export function isActual100Active(mode: ImageViewMode, zoom: number): boolean {
  return mode === "actual" && Math.round(zoom * 100) === 100;
}
