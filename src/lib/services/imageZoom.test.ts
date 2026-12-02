import { describe, expect, it } from "vitest";
import {
  ZOOM_MAX,
  ZOOM_STEP_FACTOR,
  computeFitScale,
  effectiveScale,
  formatZoomPercent,
  isActual100Active,
  stepZoom,
} from "./imageZoom";

describe("imageZoom (spec-024)", () => {
  it("computes fit scale for width-bound, height-bound, and small images", () => {
    // Owner screenshot scenario: 2320x1682 inside ~1200x900 stage -> width-bound ~51.7%
    expect(computeFitScale({ w: 2320, h: 1682 }, { w: 1200, h: 900 })).toBeCloseTo(
      1200 / 2320,
      6,
    );
    // Height-bound: 2320x1682 inside 1400x700 -> 700/1682 (~41.6%)
    expect(computeFitScale({ w: 2320, h: 1682 }, { w: 1400, h: 700 })).toBeCloseTo(
      700 / 1682,
      6,
    );
    // Small image never upscales past 100%
    expect(computeFitScale({ w: 120, h: 40 }, { w: 1200, h: 700 })).toBe(1);
    // Invalid / unmeasured sizes return null
    expect(computeFitScale(null, { w: 1200, h: 700 })).toBeNull();
    expect(computeFitScale({ w: 100, h: 100 }, null)).toBeNull();
    expect(computeFitScale({ w: 0, h: 100 }, { w: 1200, h: 700 })).toBeNull();
    expect(computeFitScale({ w: 100, h: 100 }, { w: 0, h: 700 })).toBeNull();
  });

  it("picks fitScale in fit mode and zoom in manual mode", () => {
    expect(effectiveScale("fit", 1, 0.5172)).toBe(0.5172);
    expect(effectiveScale("fit", 1, null)).toBeNull();
    expect(effectiveScale("actual", 1.15, 0.5172)).toBe(1.15);
  });

  it("steps smoothly from current fit scale without jumping to 125% or inverting on zoom-out", () => {
    const fit = 1200 / 2320; // ~0.5172 (52%)
    const zoomedIn = stepZoom(fit, ZOOM_STEP_FACTOR, fit);
    expect(Math.round(zoomedIn * 100)).toBe(59); // ~59.5% (52% * 1.15), never 125%
    expect(zoomedIn).toBeGreaterThan(fit);

    // Zooming back out returns to the starting scale
    const roundTrip = stepZoom(zoomedIn, 1 / ZOOM_STEP_FACTOR, fit);
    expect(roundTrip).toBeCloseTo(fit, 3);

    // Zooming out from fit shrinks instead of jumping up to 80%
    const zoomedOut = stepZoom(fit, 1 / ZOOM_STEP_FACTOR, fit);
    expect(zoomedOut).toBeLessThan(fit);
    expect(Math.round(zoomedOut * 100)).toBe(45);
  });

  it("relaxes floor for ultra-large images so zoom-out never enlarges them", () => {
    const hugeFit = 0.067; // e.g. 15000px image in 1000px stage (7%)
    const shrunk = stepZoom(hugeFit, 1 / ZOOM_STEP_FACTOR, hugeFit);
    expect(shrunk).toBeLessThan(hugeFit);
    expect(shrunk).toBeCloseTo(hugeFit / ZOOM_STEP_FACTOR, 3);

    // Ceiling still caps at ZOOM_MAX
    expect(stepZoom(7.5, ZOOM_STEP_FACTOR, 0.5)).toBe(ZOOM_MAX);
  });

  it("formats whole percentages and rejects non-positive/null scales", () => {
    expect(formatZoomPercent(0.5172)).toBe("52%");
    expect(formatZoomPercent(1)).toBe("100%");
    expect(formatZoomPercent(1.15)).toBe("115%");
    expect(formatZoomPercent(null)).toBe("");
    expect(formatZoomPercent(0)).toBe("");
    expect(formatZoomPercent(Number.NaN)).toBe("");
  });

  it("highlights 100% button only in manual mode at 100%", () => {
    expect(isActual100Active("fit", 1)).toBe(false);
    expect(isActual100Active("actual", 1)).toBe(true);
    expect(isActual100Active("actual", 0.996)).toBe(true); // rounds to 100%
    expect(isActual100Active("actual", 1.15)).toBe(false);
    expect(isActual100Active("actual", 0.6)).toBe(false);
  });
});
