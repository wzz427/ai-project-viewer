<script lang="ts">
  /**
   * Shared zoom/pan stage (spec-021 D1, extracted 2026-11-15): the SAME
   * fit/actual + wheel-zoom + drag-pan model behind both the image FILE
   * viewer (spec-003) and the markdown lightbox — one model, two chrome
   * jobs, so the two surfaces can never drift apart.
   *
   * Owners mount this component and drive it through the exported
   * functions (setFit/setActual/zoomBy) while mirroring the view state
   * they need for their toolbar via the `onview` callback.
   */
  import {
    ZOOM_STEP_FACTOR,
    computeFitScale,
    effectiveScale,
    stepZoom,
    type ImageStageView,
    type ImageViewMode,
    type Size,
  } from "$lib/services/imageZoom";

  let {
    src,
    alt,
    onview,
  }: {
    src: string;
    alt: string;
    onview?: (v: ImageStageView) => void;
  } = $props();

  // "fit" | "actual" modes; zoom = explicit scale multiplier under "actual".
  let mode = $state<ImageViewMode>("fit");
  let zoom = $state(1);
  let natural = $state<Size | null>(null);

  // Track stage content box via ResizeObserver (spec-024 D2) so fit mode
  // knows its actual displayed scale in real time as window/sidebar resize;
  // disconnects on unmount (zero persistent footprint).
  let stageEl = $state<HTMLDivElement | null>(null);
  let stageSize = $state<Size | null>(null);

  $effect(() => {
    const el = stageEl;
    if (!el) return;
    const measure = (w: number, h: number) => {
      if (w <= 0 || h <= 0) return;
      if (stageSize && stageSize.w === w && stageSize.h === h) return;
      stageSize = { w, h };
    };
    measure(el.clientWidth, el.clientHeight);
    const obs = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry) return;
      measure(entry.contentRect.width, entry.contentRect.height);
    });
    obs.observe(el);
    return () => obs.disconnect();
  });

  const fitScale = $derived(computeFitScale(natural, stageSize));
  const effectiveZoom = $derived(effectiveScale(mode, zoom, fitScale));

  // Pan offset in CSS pixels while zoomed beyond the viewport.
  let panX = $state(0);
  let panY = $state(0);
  let dragging = false;
  let lastX = 0;
  let lastY = 0;

  // Toolbar mirror: every view change reports out once.
  $effect(() => {
    onview?.({ mode, zoom, effectiveZoom, natural });
  });

  // A new src is a new picture — old zoom/pan are meaningless (spec-021
  // D8; same semantics as switching files remounts the file viewer).
  // natural re-arrives via onload below.
  $effect(() => {
    src;
    mode = "fit";
    zoom = 1;
    panX = 0;
    panY = 0;
    natural = null;
  });

  export function setFit() {
    mode = "fit";
    zoom = 1;
    panX = 0;
    panY = 0;
  }

  export function setActual() {
    mode = "actual";
    zoom = 1;
    panX = 0;
    panY = 0;
  }

  export function zoomBy(factor: number) {
    // Anchor to current effective scale when stepping out of fit mode
    // (spec-024): never leap from a ~50% fit straight to 100%*factor, and
    // never let zoom-out enlarge a fitted image.
    const base = mode === "fit" ? (fitScale ?? 1) : zoom;
    mode = "actual";
    zoom = stepZoom(base, factor, fitScale);
  }

  function onWheel(e: WheelEvent) {
    e.preventDefault();
    zoomBy(e.deltaY < 0 ? ZOOM_STEP_FACTOR : 1 / ZOOM_STEP_FACTOR);
  }

  function onPointerDown(e: PointerEvent) {
    if (mode !== "actual") return;
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  }

  function onPointerMove(e: PointerEvent) {
    if (!dragging) return;
    panX += e.clientX - lastX;
    panY += e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
  }

  function onPointerUp() {
    dragging = false;
  }
</script>

<div
  class="stage"
  bind:this={stageEl}
  role="presentation"
  onwheel={onWheel}
  onpointerdown={onPointerDown}
  onpointermove={onPointerMove}
  onpointerup={onPointerUp}
>
  {#if src}
    <img
      {src}
      {alt}
      draggable="false"
      class:fit={mode === "fit"}
      style={mode === "actual"
        ? `width: ${natural ? natural.w * zoom : 0}px; transform: translate(${panX}px, ${panY}px);`
        : ""}
      onload={(e) => {
        const img = e.currentTarget as HTMLImageElement;
        natural = { w: img.naturalWidth, h: img.naturalHeight };
      }}
    />
  {/if}
</div>

<style>
  .stage {
    flex: 1;
    min-height: 0;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: grab;
    user-select: none;
  }

  /* A zoomed image must be laid out at its ASKED width even when it
     exceeds the stage (owner 2026-11-16: past ~150% only the readout
     changed — flex-shrink's default 1 clamped the flex item back to the
     container width, freezing the render at exactly the panel size).
     Fit mode never needs shrink (max-width/max-height already cap it). */
  .stage img {
    flex-shrink: 0;
  }

  img.fit {
    max-width: 100%;
    max-height: 100%;
  }
</style>
