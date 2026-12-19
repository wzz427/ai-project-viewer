/**
 * Watcher-lane git throttle (spec-028 N3). The lane used to fetch once per
 * fs-changed batch; an agent rewriting ten files delivers a batch every
 * ~200 ms and every snapshot is three git.exe processes, so fetches ran
 * back-to-back for as long as the writes lasted (benchmark tier E counted
 * only what its 200 ms sampling happened to see). The store is under test
 * here; everything it talks to is mocked. Timers and Date are fake.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const { gitSnapshot } = vi.hoisted(() => ({ gitSnapshot: vi.fn() }));

vi.mock("$lib/services/tauri", () => ({ gitSnapshot }));
vi.mock("$lib/services/gitFormat", () => ({ marksByRel: () => new Map() }));
vi.mock("$lib/stores/diagnosticsStore.svelte", () => ({
  diagEvent: vi.fn(),
  diagError: vi.fn(),
}));

import { forgetGit, refreshGitThrottled } from "$lib/stores/gitStore.svelte";

const ROOT = "C:\\proj";
const snap = () => ({
  status: "ok",
  error: null,
  gitRoot: ROOT,
  scopeRel: "",
  branch: "main",
  upstream: null,
  ahead: null,
  behind: null,
  changes: [],
  staged: [],
  uniqueCount: 0,
  commits: [],
  refreshedAt: 0,
});

describe("refreshGitThrottled", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    gitSnapshot.mockReset();
    gitSnapshot.mockResolvedValue(snap());
  });

  afterEach(() => {
    forgetGit(ROOT);
    vi.useRealTimers();
  });

  it("serves the first request at once and coalesces a burst into one trailing fetch", async () => {
    for (let i = 0; i < 10; i++) {
      refreshGitThrottled(ROOT);
      vi.advanceTimersByTime(30);
    }
    expect(gitSnapshot).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(1000);
    expect(gitSnapshot).toHaveBeenCalledTimes(2);
  });

  it("requests spaced beyond the gap each fetch immediately", async () => {
    refreshGitThrottled(ROOT);
    await vi.advanceTimersByTimeAsync(1100);
    refreshGitThrottled(ROOT);
    await vi.advanceTimersByTimeAsync(1100);
    refreshGitThrottled(ROOT);
    expect(gitSnapshot).toHaveBeenCalledTimes(3);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("never starts a second fetch while one is in flight; the burst is served after it", async () => {
    let release!: (v: ReturnType<typeof snap>) => void;
    gitSnapshot.mockImplementationOnce(() => new Promise((r) => (release = r)));
    refreshGitThrottled(ROOT);
    vi.advanceTimersByTime(100);
    refreshGitThrottled(ROOT); // in flight → trailing only
    await vi.advanceTimersByTimeAsync(500);
    expect(gitSnapshot).toHaveBeenCalledTimes(1);
    release(snap());
    await vi.advanceTimersByTimeAsync(1000);
    expect(gitSnapshot).toHaveBeenCalledTimes(2);
  });

  it("forgetting the project drops its pending trailing fetch", async () => {
    refreshGitThrottled(ROOT);
    vi.advanceTimersByTime(100);
    refreshGitThrottled(ROOT); // schedules the trailing fetch
    expect(vi.getTimerCount()).toBe(1);
    forgetGit(ROOT);
    expect(vi.getTimerCount()).toBe(0);
    await vi.advanceTimersByTimeAsync(5000);
    expect(gitSnapshot).toHaveBeenCalledTimes(1);
  });

  it("bounds a 10 s agent storm (one batch every 200 ms) to about one fetch per second", async () => {
    for (let i = 0; i < 50; i++) {
      refreshGitThrottled(ROOT);
      await vi.advanceTimersByTimeAsync(200);
    }
    // fetches at 0, 1, 2 … 9 s and one trailing after the last batch;
    // unthrottled this is 50 (one per batch).
    expect(gitSnapshot.mock.calls.length).toBeGreaterThanOrEqual(10);
    expect(gitSnapshot.mock.calls.length).toBeLessThanOrEqual(12);
  });
});
