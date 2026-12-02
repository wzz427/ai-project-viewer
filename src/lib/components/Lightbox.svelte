<script lang="ts">
  /**
   * Image lightbox (spec-021): click an inline markdown image → centered
   * popup on a dark veil, zoomable (buttons / wheel) and pannable when
   * zoomed. Rendered once at the app root like ErrorDialog/LocateDialog;
   * the store slot decides visibility. The zoom model is the shared
   * ImageStage (D1) — identical feel to the image FILE viewer.
   *
   * All wording reuses the existing viewer.* i18n keys (D7) — no
   * lightbox-specific strings to drift out of sync.
   */
  import { lightboxState, closeLightbox } from "$lib/stores/lightboxStore.svelte";
  import { t } from "$lib/i18n/t.svelte";
  import {
    ZOOM_STEP_FACTOR,
    formatZoomPercent,
    isActual100Active,
    type ImageStageView,
  } from "$lib/services/imageZoom";
  import ImageStage from "./Viewers/ImageStage.svelte";

  let stage = $state<ImageStage | null>(null);
  let view = $state<ImageStageView>({
    mode: "fit",
    zoom: 1,
    effectiveZoom: null,
    natural: null,
  });

  // Movable window (owner 2026-11-16: "看图窗口无法通过鼠标去移动"): grab
  // the top bar and drag the whole panel anywhere. The offset rides a
  // transform on top of the backdrop's centered layout; every open starts
  // fresh at center. Panning the IMAGE stays the stage's own drag.
  let moveX = $state(0);
  let moveY = $state(0);
  let barDrag = $state<{
    baseX: number;
    baseY: number;
    startX: number;
    startY: number;
  } | null>(null);

  $effect(() => {
    if (lightboxState.open) {
      moveX = 0;
      moveY = 0;
    }
  });

  function onBarPointerDown(e: PointerEvent) {
    // Buttons in the bar click; only bare-bar drags move the window.
    if ((e.target as HTMLElement).closest("button")) return;
    const bar = e.currentTarget as HTMLElement;
    const r = bar.closest(".lightbox")!.getBoundingClientRect();
    barDrag = {
      baseX: r.left - moveX,
      baseY: r.top - moveY,
      startX: e.clientX,
      startY: e.clientY,
    };
    bar.setPointerCapture(e.pointerId);
  }

  function onBarPointerMove(e: PointerEvent) {
    if (!barDrag) return;
    // Keep a grip of the panel on screen (160px wide / the bar tall) so
    // the window can always be dragged back or closed: panel.left/top
    // stay inside [minX, maxX] / [minY, maxY] of the viewport.
    const clamp = (v: number, lo: number, hi: number) =>
      Math.min(hi, Math.max(lo, v));
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const w = vw - 48; // panel spans the backdrop ring (inset 24px)
    moveX = clamp(
      e.clientX - barDrag.startX,
      -(w - 160) - barDrag.baseX,
      vw - 160 - barDrag.baseX,
    );
    moveY = clamp(
      e.clientY - barDrag.startY,
      0 - barDrag.baseY,
      vh - 56 - barDrag.baseY,
    );
  }

  function onBarPointerUp() {
    barDrag = null;
  }

  function onKeydown(e: KeyboardEvent) {
    if (e.key === "Escape") closeLightbox();
  }

  $effect(() => {
    if (!lightboxState.open) return;
    window.addEventListener("keydown", onKeydown, { capture: true });
    return () =>
      window.removeEventListener("keydown", onKeydown, { capture: true });
  });
</script>

{#if lightboxState.open}
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div
    class="backdrop"
    role="presentation"
    onmousedown={(e) => {
      // Only the veil ring around the panel closes (LocateDialog
      // contract): the panel itself hosts zoom-dragging, which must not
      // read as a close gesture.
      if (e.target === e.currentTarget) closeLightbox();
    }}
  >
    <div
      class="lightbox"
      role="dialog"
      aria-modal="true"
      aria-label={t("viewer.imageControls")}
      style="transform: translate({moveX}px, {moveY}px);"
    >
      <div
        class="bar"
        role="toolbar"
        tabindex="-1"
        aria-label={t("viewer.imageControls")}
        class:dragging={barDrag !== null}
        onpointerdown={onBarPointerDown}
        onpointermove={onBarPointerMove}
        onpointerup={onBarPointerUp}
        onpointercancel={onBarPointerUp}
      >
        <div class="zoom-group">
          <button class:active={view.mode === "fit"} onclick={() => stage?.setFit()}>{t("viewer.fit")}</button>
          <button class:active={isActual100Active(view.mode, view.zoom)} onclick={() => stage?.setActual()}>100%</button>
          <button onclick={() => stage?.zoomBy(ZOOM_STEP_FACTOR)} aria-label={t("viewer.zoomIn")}>+</button>
          <button onclick={() => stage?.zoomBy(1 / ZOOM_STEP_FACTOR)} aria-label={t("viewer.zoomOut")}>−</button>
          {#if view.natural}
            {#if view.effectiveZoom !== null}
              <span class="zoom-pct">{formatZoomPercent(view.effectiveZoom)}</span>
            {/if}
            <span class="readout">{view.natural.w}×{view.natural.h}</span>
          {/if}
        </div>
        <button class="close" onclick={closeLightbox} aria-label={t("common.close")}>×</button>
      </div>
      <ImageStage bind:this={stage} src={lightboxState.src} alt="" onview={(v) => (view = v)} />
    </div>
  </div>
{/if}

<style>
  /* Dark veil (spec-021 D3): photo-viewer convention — both app themes
     are light papers, and a light veil kills the contrast the zoomed
     image is here for. Tokens (app.css :root), not per-component hex. */
  .backdrop {
    position: fixed;
    inset: 0;
    z-index: 200;
    background: var(--lightbox-veil);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px; /* the clickable close ring around the panel */
  }

  .lightbox {
    width: 100%;
    height: 100%;
    background: var(--lightbox-surface);
    border: 1px solid color-mix(in srgb, var(--lightbox-ink) 25%, transparent);
    border-radius: var(--radius);
    overflow: hidden;
    display: flex;
    flex-direction: column;
    box-shadow: var(--shadow);
  }

  .bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 6px 10px;
    flex-shrink: 0;
    user-select: none;
    border-bottom: 1px solid color-mix(in srgb, var(--lightbox-ink) 20%, transparent);
    cursor: grab;
    touch-action: none;
  }

  .bar.dragging {
    cursor: grabbing;
  }

  .bar button {
    cursor: pointer;
  }

  .zoom-group {
    display: flex;
    align-items: center;
    gap: 4px;
  }

  .bar button {
    padding: 2px 10px;
    border: 1px solid color-mix(in srgb, var(--lightbox-ink) 45%, transparent);
    border-radius: var(--radius);
    font-size: var(--text-sm);
    color: var(--lightbox-ink);
    background: transparent;
  }

  .bar button:hover {
    background: color-mix(in srgb, var(--lightbox-ink) 12%, transparent);
  }

  .bar button.active {
    background: color-mix(in srgb, var(--lightbox-ink) 22%, transparent);
  }

  .bar .close {
    font-size: 16px;
    line-height: 1;
    padding: 2px 9px;
  }

  .zoom-pct {
    margin-left: 6px;
    min-width: 3.4em;
    font-size: var(--text-sm);
    font-variant-numeric: tabular-nums;
    color: var(--lightbox-ink);
  }

  .readout {
    margin-left: 4px;
    font-size: var(--text-xs);
    color: color-mix(in srgb, var(--lightbox-ink) 65%, transparent);
  }
</style>
