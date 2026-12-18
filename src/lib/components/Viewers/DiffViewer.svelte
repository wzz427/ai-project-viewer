<script lang="ts">
  import { closeGitView, gitViewSlot, openCommit } from "$lib/stores/gitStore.svelte";
  import {
    gitDiff,
    openInCodeEditor,
    type GitDiffResult,
  } from "$lib/services/tauri";
  import { fileNameOf } from "$lib/services/viewerType";
  import Icon from "$lib/components/Icon.svelte";
  import { t } from "$lib/i18n/t.svelte";
  import {
    diffPathOf,
    intraLineSpans,
    parseUnifiedDiff,
    type DiffRow,
    type Span,
  } from "$lib/services/diffSideBySide";

  const view = $derived(
    gitViewSlot.current?.kind === "diff" ? gitViewSlot.current : null,
  );

  let result = $state<GitDiffResult | null>(null);
  let error = $state<string | null>(null);

  // Load per slot change; a cancelled load never overwrites the next one.
  $effect(() => {
    const cur = view;
    result = null;
    error = null;
    if (!cur) return;
    let cancelled = false;
    gitDiff(cur.rootPath, cur.rel, cur.staged, cur.commitHash)
      .then((r) => {
        if (!cancelled) result = r;
      })
      .catch((e) => {
        if (!cancelled) error = String(e);
      });
    return () => {
      cancelled = true;
    };
  });

  const segments = $derived(result ? parseUnifiedDiff(result.text) : []);

  // Intra-line marks (spec-028 D1, V1.5 §207): for a modified row, the part
  // of each line that differs gets its own tint. Computed ONCE per diff and
  // only for rows that are rendered — the truncated branch (§72) never
  // reaches this template. A side whose changed span is empty (pure
  // insertion / deletion on the other side) keeps its plain text node.
  type MarkedRow = {
    row: DiffRow;
    left: [string, string, string] | null;
    right: [string, string, string] | null;
  };
  function splitAt(text: string, span: Span): [string, string, string] {
    return [text.slice(0, span.start), text.slice(span.start, span.end), text.slice(span.end)];
  }
  const model = $derived(
    segments.map((seg) =>
      seg.type === "gap"
        ? seg
        : {
            type: "rows" as const,
            rows: seg.rows.map((row): MarkedRow => {
              if (row.kind !== "mod" || row.left === null || row.right === null) {
                return { row, left: null, right: null };
              }
              const spans = intraLineSpans(row.left, row.right);
              return {
                row,
                left: spans.a.start < spans.a.end ? splitAt(row.left, spans.a) : null,
                right: spans.b.start < spans.b.end ? splitAt(row.right, spans.b) : null,
              };
            }),
          },
    ),
  );

  const kindLabel = $derived(
    view?.commitHash
      ? `(${view.commitHash.slice(0, 7)})`
      : view?.staged
        ? t("git.kindStaged")
        : t("git.kindWorktree"),
  );

  // Which sides carry change paint: del rows paint the old cell, add rows
  // the new cell, mod rows both; the opposite cell gets a hatch.
  function sideClass(row: DiffRow, side: "old" | "new"): string {
    if (row.kind === "ctx") return "";
    if (row.kind === "mod") return "chg";
    const painted = row.kind === "del" ? "old" : "new";
    return side === painted ? "chg" : "hole";
  }

  function handOffToVSCode() {
    if (view) void openInCodeEditor(view.rootPath, view.rel, true).catch(() => {});
  }

  function backToCommit() {
    if (view?.commitHash) openCommit(view.rootPath, view.commitHash);
  }
</script>

<svelte:window onkeydown={(e) => e.key === "Escape" && closeGitView()} />

<div class="diff-viewer">
  <div class="diff-head">
    {#if view?.commitHash}
      <button class="back" onclick={backToCommit} title="Back to commit"><Icon name="chevron-left" size={14} /></button>
    {/if}
    <span class="title" title={view?.rel}>
      <span class="pair">⇄</span>
      {view ? fileNameOf(view.rel) : ""}
      <span class="kind">{kindLabel}</span>
    </span>
    <span class="path mono">{view?.rel}</span>
    <button class="close" onclick={closeGitView} title={t("viewer.closeDiff")} aria-label={t("viewer.closeDiff")}><Icon name="x" size={14} /></button>
  </div>
  <div class="diff-body">
    {#if error}
      <p class="muted pad">{error}</p>
    {:else if !result}
      <p class="muted pad">{t("common.loading")}</p>
    {:else if result.truncated}
      <!-- §72: the backend stopped at 2 MB / 20k lines. -->
      <div class="too-large">
        <p>{t("viewer.diffTooLarge")}</p>
        <div class="card-actions">
          <button onclick={handOffToVSCode}>{t("viewer.openInVscodeBtn")}</button>
        </div>
      </div>
    {:else if segments.length === 0}
      <p class="muted pad">
        {result.text.includes("Binary files") ? t("viewer.noTextChangesBinary") : t("viewer.noTextChanges")}
      </p>
    {:else}
      <div class="table" role="table">
        <div class="thead">
          <span class="ln"></span><span class="cell">{diffPathOf(result.text, "old") ?? "(new file)"}</span>
          <span class="ln"></span><span class="cell">{diffPathOf(result.text, "new") ?? "(deleted)"}</span>
        </div>
        {#each model as seg, si (si)}
          {#if seg.type === "gap"}
            <div class="gap">
              <span>⋯ {seg.count} unchanged line{seg.count > 1 ? "s" : ""}</span>
              {#if seg.context}<span class="ctx-info">{seg.context}</span>{/if}
            </div>
          {:else}
            {#each seg.rows as m, ri (ri)}
              <!-- One grid row = old side | new side (side-by-side like VS
                   Code, owner 2026-10-10 review). A modified line's changed
                   part sits in its own span.mark (spec-028 D1); the unchanged
                   prefix and suffix stay bare text nodes around it — ONE
                   element per mark, not three. Measured 2026-12-18 on a
                   19,800-line diff (every line modified, just under the §72
                   guard): three spans a side added ~59k elements and up to
                   +0.6 GB of renderer memory; elements cost far more than
                   text. Nothing may sit between the three pieces — the cell
                   is pre-wrap, any whitespace would show. -->
              <div class="trow">
                <span class="ln">{m.row.leftNo ?? ""}</span>
                <span class="cell old {sideClass(m.row, 'old')}" class:filled={m.row.left !== null}>{#if m.left === null}{m.row.left ?? ""}{:else}{m.left[0]}<span class="mark">{m.left[1]}</span>{m.left[2]}{/if}</span>
                <span class="ln">{m.row.rightNo ?? ""}</span>
                <span class="cell new {sideClass(m.row, 'new')}" class:filled={m.row.right !== null}>{#if m.right === null}{m.row.right ?? ""}{:else}{m.right[0]}<span class="mark">{m.right[1]}</span>{m.right[2]}{/if}</span>
              </div>
            {/each}
          {/if}
        {/each}
      </div>
    {/if}
  </div>
</div>

<style>
  .diff-viewer {
    height: 100%;
    display: flex;
    flex-direction: column;
  }

  .diff-head {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 4px 10px;
    border-bottom: 1px solid var(--viewer-border);
    background: var(--bg-secondary);
    font-size: var(--text-base);
    flex-shrink: 0;
  }

  .title {
    font-weight: 600;
    white-space: nowrap;
  }

  .pair {
    color: var(--text-muted);
    font-weight: 400;
  }

  .kind {
    font-weight: 400;
    color: var(--text-muted);
  }

  .path {
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: var(--text-xs);
    color: var(--text-muted);
  }

  .back,
  .close {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    padding: 0;
    color: var(--text-muted);
    border-radius: var(--radius);
    transition:
      background-color var(--transition-fast),
      color var(--transition-fast);
  }

  .back:hover,
  .close:hover {
    background: var(--bg-hover);
    color: var(--text);
  }

  .diff-body {
    flex: 1;
    min-height: 0;
    overflow: auto;
  }

  /* Side-by-side grid: line numbers hug their text column, sides split the
     width. Long lines wrap; a shared grid row keeps the old/new pair on
     one visual row even then. */
  .table {
    font-family: var(--font-mono);
    font-size: var(--text-sm);
    line-height: 18px;
    width: 100%;
  }

  .thead,
  .trow {
    display: grid;
    grid-template-columns: 3.2em 1fr 3.2em 1fr;
  }

  .thead {
    position: sticky;
    top: 0;
    background: var(--viewer-bg);
    border-bottom: 1px solid var(--viewer-border);
    color: var(--text-muted);
    font-size: var(--text-xs);
    z-index: 1;
  }

  .thead .cell {
    padding: 3px 8px;
    font-style: italic;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .ln {
    padding-right: 6px;
    text-align: right;
    color: var(--text-muted);
    opacity: 0.7;
    font-size: var(--text-xs);
    user-select: none;
    border-right: 1px solid var(--viewer-border);
  }

  .cell {
    padding: 0 8px;
    white-space: pre-wrap;
    word-break: break-all;
    min-width: 0;
  }

  .cell.chg.old {
    background: var(--git-del-bg);
  }

  .cell.chg.new {
    background: var(--git-add-bg);
  }

  .cell.hole {
    background: repeating-linear-gradient(
      -45deg,
      transparent,
      transparent 6px,
      color-mix(in srgb, var(--text-muted) 10%, transparent) 6px,
      color-mix(in srgb, var(--text-muted) 10%, transparent) 12px
    );
  }

  /* The changed PART of a modified line (spec-028 D1): a stronger tint of
     the side's own colour — the cell tint still says "this line changed",
     the mark says "here". Contrast of --text on both mixes is ≥ 4.5. */
  .cell .mark {
    background: color-mix(in srgb, var(--git-del-bg) 45%, var(--git-d));
    border-radius: 2px;
  }

  .cell.new .mark {
    background: color-mix(in srgb, var(--git-add-bg) 45%, var(--git-a));
  }

  .gap {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 2px 12px;
    background: color-mix(in srgb, var(--bg-raised) 60%, transparent);
    color: var(--text-muted);
    font-size: var(--text-xs);
    font-family: var(--font-ui);
    border-block: 1px solid var(--viewer-border);
    user-select: none;
  }

  .gap .ctx-info {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    opacity: 0.8;
  }

  .muted.pad,
  .too-large {
    padding: 20px;
  }

  .too-large p {
    margin: 0;
    font-weight: 600;
  }

</style>
