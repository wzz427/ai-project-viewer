/**
 * Wheel → sideways scroll for the single-row tab strips (spec-025 D4, owner
 * 2026-12-05: hide the strips' scrollbars, keep every tab reachable).
 *
 * Chromium never moves a horizontal-only scroller with a plain vertical
 * wheel — measured on this build: scrollLeft stays put; only Shift+wheel
 * and trackpad deltaX scroll it. So once the scrollbar is hidden, mouse
 * users could no longer reach the tabs past the right edge. This handler
 * turns a vertical wheel over a scrollable strip into a horizontal step.
 *
 * It stays out of the way whenever the strip cannot move in that
 * direction (nothing to scroll, or already at that edge), and leaves
 * sideways gestures (deltaX) to the browser, which handles them natively.
 * State-free: the listener lives on the strip element and dies with it.
 */
export function wheelScrollsX(e: WheelEvent): void {
  const el = e.currentTarget;
  if (!(el instanceof HTMLElement)) return;
  if (el.scrollWidth <= el.clientWidth) return;
  if (e.deltaY === 0 || Math.abs(e.deltaX) >= Math.abs(e.deltaY)) return;
  const max = el.scrollWidth - el.clientWidth;
  if (e.deltaY > 0 ? el.scrollLeft >= max - 0.5 : el.scrollLeft <= 0.5) return;
  el.scrollLeft += e.deltaY;
  e.preventDefault();
}
