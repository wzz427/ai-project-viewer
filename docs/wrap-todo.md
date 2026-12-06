# wrap-todo —— 一轮寿命的执行清单(压缩后第一个动作 = 做完它然后清空)

> **只放执行,不放判断**:判断("当初为什么")是压缩前 wrap 的活,这儿不收。
> **一轮寿命**:压缩后第一个动作 = 做完它然后清空;下一轮 wrap 重新开始。
> **不许过夜**:条目过夜当场给去处(排进下一动作 / 记账拿号 / 等 owner 的写交接页),
> 三选一没有第四种——**清单是个没有去处的箱子,东西过夜 = 埋坑**。
> owner 一开口给新活 → 先干新活,清单往后排(但给去处不能省)。

## 当前清单

(0.8.38 待办清单排版,spec-026;压缩后第一个动作 = 从 ① 顺做,做完清空。
**owner 2026-12-06 晚叫的是暂停——他没有说「继续」之前不得开工。**)

- [ ] ① 干跑量测 build3(`src-tauri/target/release/ai-project-viewer.exe`,2026-12-06 晚最后一次构建,含两处对齐修正):
  `pywork python %TEMP%\pv-mdtask-repro-20261206\measure.py` 看 `boxTop-textTop` 八条一致(已勾选那条应从 4.50 变 3.00)、嵌套清单里圆点文字与待办文字差 0;
  再跑同目录 `dryrun.py` 看 default/narrow errs 为 NONE、old-rule 四类红、restored NONE、`mutation sensitive: True`。
  脚本若已被系统清理:从 `scripts/e2e/phase3-suite.py` 里 `task_fixture = "aiv-tasklist.md"` 到 `time.sleep(1.5)  # watcher surfaces` 之间那段代码 `exec` 出探针与判据,
  `aivlaunch.launch(exe, PROJECT, STATE, 9259, keep_state=True)` 起隐藏实例 + `park_offscreen`,点树行打开夹具,量完 `kill_tree` 并删夹具。
- [ ] ② `pnpm check`(应 0/0)+ `npx vitest run`(应 184/184)+ `scripts/e2e/phase3-suite.py` 连跑 3 轮(设 `AIV_SPEC026_SHOTS=%TEMP%\pv-mdtask-repro-20261206\shots-suite2`),
  每轮应 **200 PASS**(既有 188 + 12 条 `md_task_*`);再跑 `acceptance-r3.py` 应 8/8。套件一次只能跑一个实例(单实例),别并行。
  **数字对不上就先查原因,不许改账去凑。**
- [ ] ③ 三张截图再过一次视觉模型(c2v-reviewer,首轮约 15 分钟;它会把裁图写进仓库根 `out/reviews/`,**用完删掉**)。结论用来回填 ⑥ 的占位符。
- [ ] ④ 提交源码:`git add src/lib/components/Viewers/MarkdownViewer.svelte scripts/e2e/phase3-suite.py` 后提交(写明两处对齐修正 + 两条新守卫 + 自测数字)。
- [ ] ⑤ 发布:`powershell -NoProfile -File scripts\publish-experience.ps1 -CheckOnly`(应 exit 0)→ 去掉 `-CheckOnly`、加 `-Note "<英文一句话>"` 实发 →
  核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 里 exe 的 UTF-16 版本串含 `0.8.38` 不含 `0.8.37`,`update.json` 无 BOM。
- [ ] ⑥ 记账收尾——**提交前先 `grep -n "__VISION__\|__PUBLISH__"`,下面几份必须 0 命中**:`docs/testing.md`、`architecture.md`、需求文档 V1.5 §197 表末行、
  `specs/spec-026-md-task-list-inline.md` §五/§六(填终审两轮结论与发版实测;核对账上写的「200 PASS×3」「+12 守卫」与实测一致);
  `specs/INDEX.md` spec-026 行改 InTest、去处=owner 验收路径;`docs/handoff.md` 顶部条目改成「已发待验收」;一并提交。
- [ ] ⑦ `docs/lessons.md` 的 L56 单独一个提交(把「十条守卫」改成定稿数)。
- [ ] ⑧ `git push --force backup main --tags`,核 `git rev-list --count backup/main..main` = 0。
- [ ] ⑨ 按 `docs/how-to-report.md` 向 owner 汇报后停下等验收。汇报里必须单独说明三件:渲染器那处小偏离(去掉复选框后的分隔空格)、
  已勾选项里的链接现在会跟着变淡(此前保持深色,不要可翻)、视觉终审后并入的两处对齐修正。

**别碰**:`docs/AI-Project-Guide/*` 与 `reference/` 是别的会话的未提交改动,不属于这件事,提交时一律带 pathspec 点名文件。
