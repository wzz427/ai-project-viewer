<script lang="ts">
  /**
   * §122 Executable Info: left-clicking a .exe shows this stat card
   * (name / Windows Executable / Size / Modified / Path / "This file
   * cannot be previewed."). Nothing of the file is ever read — the fields
   * ride the inspect stat call, so there is no content buffer to release.
   *
   * Launch buttons (owner 2026-10-26, reversing the 0.8.11 exception):
   * Run goes through the SAME gated path as the right-click verb
   * (runWithTrust → trust dialog on first run per project → Rust
   * runProjectExecutable) — a button adds discoverability, not a bypass.
   * Reveal matches every other stat card.
   *
   * 0.8.39 (spec-027, owner 2026-12-17 「点 link 文件应该和点 exe 文件
   * 一样…点击这个按钮应该能够启动」): a .lnk opens THIS card too, kind
   * label "Windows Shortcut", and its Run rides the same gate into a
   * different Rust verb (runProjectShortcut — the shell resolves the link,
   * whose target may live outside the project root). Before this the
   * shortcut landed on the binary card whose only launch button was refused
   * for executables, and its menu had no Run: a dead end.
   */
  import type { RuntimeTab } from "$lib/stores/tabsStore.svelte";
  import { runWithTrust } from "$lib/services/handoffMenu";
  import {
    revealInExplorer,
    runProjectExecutable,
    runProjectShortcut,
  } from "$lib/services/tauri";
  import { isShortcutName } from "$lib/services/viewerType";
  import { formatFileSize } from "$lib/services/fileSize";
  import { toast } from "$lib/stores/toastStore.svelte";
  import { t, tf, rt } from "$lib/i18n/t.svelte";

  let { rootPath, tab }: { rootPath: string; tab: RuntimeTab } = $props();

  // A derived, not a const: `tab` is a reactive prop (svelte-check
  // state_referenced_locally). ActiveViewer keys the card on the path, so
  // in practice it is rebuilt per file anyway.
  const isShortcut = $derived(isShortcutName(tab.relativePath));
  const name = $derived(tab.relativePath.split("/").pop() ?? tab.relativePath);
  // One size format for every info card (spec-028 B3).
  const sizeText = $derived(
    tab.sizeBytes === undefined ? null : formatFileSize(tab.sizeBytes),
  );
  const modifiedText = $derived(
    tab.modifiedMs ? new Date(tab.modifiedMs).toLocaleString() : null,
  );

  let running = $state(false);

  async function run() {
    if (running) return;
    running = true;
    try {
      // Success = the visible window itself (§119: no toast); failures
      // surface as the centered dialog from runWithTrust.
      await runWithTrust(rootPath, tab.relativePath, () =>
        isShortcut
          ? runProjectShortcut(rootPath, tab.relativePath)
          : runProjectExecutable(rootPath, tab.relativePath),
      );
    } finally {
      running = false;
    }
  }

  async function reveal() {
    try {
      await revealInExplorer(rootPath, tab.relativePath);
    } catch (err) {
      toast(tf("toast.explorerFailed", { err: rt(err) }), { kind: "error" });
    }
  }
</script>

<div class="stat-host">
  <div class="stat-card">
    <p class="card-title">{name}</p>
    <p class="card-kind">{t(isShortcut ? "viewer.lnkKind" : "viewer.execKind")}</p>
    <dl>
      {#if sizeText !== null}
        <div class="stat-row"><dt>{t("viewer.sizeLabel")}</dt><dd>{sizeText}</dd></div>
      {/if}
      {#if modifiedText !== null}
        <div class="stat-row"><dt>{t("viewer.modifiedLabel")}</dt><dd>{modifiedText}</dd></div>
      {/if}
      <div class="stat-row path"><dt>{t("viewer.pathLabel")}</dt><dd>{rootPath}\{tab.relativePath.replaceAll("/", "\\")}</dd></div>
    </dl>
    <p class="card-note">{t("viewer.cannotPreviewPlain")}</p>
    <div class="card-actions">
      <button class="primary" onclick={run} disabled={running}>
        {running ? t("viewer.runningBtn") : t("menu.run")}
      </button>
      <button onclick={reveal}>{t("viewer.showExplorerBtn")}</button>
    </div>
  </div>
</div>
