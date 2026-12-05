# wrap-todo —— 一轮寿命的执行清单(压缩后第一个动作 = 做完它然后清空)

> **只放执行,不放判断**:判断("当初为什么")是压缩前 wrap 的活,这儿不收。
> **一轮寿命**:压缩后第一个动作 = 做完它然后清空;下一轮 wrap 重新开始。
> **不许过夜**:条目过夜当场给去处(排进下一动作 / 记账拿号 / 等 owner 的写交接页),
> 三选一没有第四种——**清单是个没有去处的箱子,东西过夜 = 埋坑**。
> owner 一开口给新活 → 先干新活,清单往后排(但给去处不能省)。

## 当前清单(2026-12-05 压缩前写入;spec-025 / 0.8.37 项目页签等宽,施工毕未发版)

> 背景 30 秒:owner 已拍板开工(「页间宽度按 160px,其他的按你的推荐,开工吧」),**开发授权在有效期内**,下列是收口执行,不需要再问。
> 判断与依据全在 `specs/spec-025-project-tab-equal-width.md`(§四 决策表、§五 矩阵、§六 停点记录);停点交接见 `docs/handoff.md` §一 最上一条。
> 停点时的二进制 = 由当前源码构建(`src-tauri/target/release/ai-project-viewer.exe`,0.8.37);
> **只要再动 `src/` 就先重建**:`pnpm tauri build --no-bundle`(绝不裸 `cargo build --release`,L29)。
> e2e 解释器一律 `C:\Users\wzzpk\.conda\envs\pywork\python.exe`,前置 `PYTHONIOENCODING=utf-8`。

1. **单测复跑**(停点前最后一次全量单测在 gitStore 改动之前):`npx vitest run`,基线 183/183。
2. **串行回归**(套件之间会互相清掉本仓库的测试进程,**只能一个跑完再跑下一个**):
   - `scripts\e2e\phase3-suite.py` **连跑 3 轮**,预期 188 PASS(原 170 + 末尾自动带的 18 条新守卫);
   - `scripts\e2e\recent-suite.py`(基线 21/21;含项目页签拖拽换位);
   - `scripts\e2e\acceptance-r3.py`(基线 8 项;本轮改了路径与启动方式,**首跑确认它在新机上能起来**);
   - `scripts\e2e\git-suite.py`(基线 33;本轮动了 gitStore);
   - `scripts\e2e\update-watch-suite.py`(基线 3;本轮动了 UpdateButton 样式);
   - `scripts\e2e\watcher-freeze-guard.py`(本轮动了 git 刷新路径);
   - `scripts\e2e\visual-check-014.py`(本轮改了找主窗与主题名,**首跑确认出 7 张图**)。
   任一不过:先判是产品问题还是守卫/夹具问题,照 spec-025 §六 的写法记账,不许改绿判据。
3. **截图 + 视觉终审**(铁律 testing.md §2.3-6):设 `AIV_SPEC025_SHOTS=%TEMP%\aiv-p025-shots` 后单跑 `scripts\e2e\spec025_tabs.py` → 8 张(3 签/10 签 × paper/glacier × 全窗+顶带)→ 逐张看图:等宽、省略号、图标右对齐、无滚动条、无重叠裁切;结论写进 spec-025 §五 V10。
4. **发体验渠道**(常设授权,改完即发):`powershell -File scripts\publish-experience.ps1 -Note "<一句话>"` → 核对:exe UTF-16 含 `0.8.37`、不含 `0.8.36`;`%LOCALAPPDATA%\AIProjectViewer\updates\update.json` 无 BOM。
5. **账本同步**(逐行判定过的清单,照此动手;doc-maintenance §2 各行结论如下):
   - `docs/testing.md`:**要改**——§3 表加 `spec025_tabs.py` 一行(覆盖/何时跑:凡动两条标签条样式或 tabStripScroll),phase3 行补「0.8.37 等宽页签守卫」,`acceptance-r3`/`visual-check-014` 两行的路径/主题名说明已过时要改口;§4 账本在 0.8.36 行后加 0.8.37 行(实现/全档数字/版本三栏)。
   - `architecture.md`:**要改**——代码地图加 `services/tabStripScroll.ts`、`scripts/e2e/spec025_tabs.py`、`aivlaunch.main_window_of`;`debugHook` 行补「快照含每项目 git 状态」。
   - `docs/lessons.md`:**要改**——加三条:①`$state` 仓读回的是代理,新建对象原样返回永不等于它→身份核对类逻辑要"写后读回";**vitest 里 `$state` 不走代理,这类 bug 单测永远绿**,只有真实实例+调试钩子能看见(出处:spec-025 轮 git 图标);②flex 项 `min-width: 0` 不是下限,是取消下限(30 签压到 39px);③「已修」只落文档没进 git = 没修(0.7.18 三处 scrollbar-width,两个月后回归;判据:文档说已修的样式先 grep 源码再信)。
   - 需求文档 V1.5:**要改**——§197 审计表加一行(2026-12-05 / 新增 §203 / 项目页签等宽 / 出处 owner 需求原话+spec-025),文末追加 §203 正文(只增量,不重写)。
   - `specs/spec-025…md` + `specs/INDEX.md`:**要改**——§五 V10 填终审结果、§六 补全档数字与发布核对;INDEX 该行状态 InDev→InTest,去处改「等 owner 验收」。
   - `docs/handoff.md`:**要改**——把停点那条改写为「0.8.37 已发,等 owner 验收」(结论+下一步+去哪看全文)。
   - `AGENTS.md` / `doc-routes.md`:**不涉及**(没立新规矩;第 6 条清理完后无需加路由)。
   - changelog:**不涉及**(未建)。
6. **清理本仓库产生的临时垃圾**(只动这几处):`%TEMP%\aiv-025-dbg\`(四个一次性探针)、`%TEMP%\aiv-spec025-probe\`(上一轮效果图,owner 已看过)、`%TEMP%\aiv-p3-tabs\` 与 `%TEMP%\aiv-p3-tabs-924*.json`(每次运行重建)、`%TEMP%\aiv-p025-shots\`(终审做完后)。
7. **记忆更新**:改 `tab-strip-scrollbar-fix-never-committed.md`(0.8.37 发出后由"从未入库"改口为"已随 0.8.37 入库,待 owner 验收"),并在 MEMORY.md 对应行同步。
8. **提交 + 备份**:commit 必须带 pathspec(`git add` 逐个点名),**绝不碰** `docs/AI-Project-Guide/` 与 `reference/`(另一会话的未提交改动);然后 `git push --force backup main --tags` 并核 `git rev-list --count backup/main..main` = 0。
9. **汇报并停**(照 `docs/how-to-report.md`):一句话结论 → 验收对照表 → 关键数字 → 已知问题(每条带去处)→ 下一步。汇报里必须有:
   - 160px 下 owner 现有 7 个项目名里哪些显示省略号(按实测:名字区 87px 带 git 图标 / 107px 不带;ListeningMaster 91–94px、AgentCopernicus 99–101px 超出 → 省略号;QuantTrading 加粗 81px 放得下);
   - 标签变多后的代价(实测:10 个项目每签 117px,长名截断;**按实测下限 73px 与可用宽 1170px 推算**:16 个以内不滚动,17 个起整条滚动,此时 + 与 Update 会滚出视野——已知限制,去处=若 owner 用到那么多再立项;汇报时注明哪句是实测、哪句是推算);
   - 顺带修了「未激活项目页签不显示 git 图标」(他屏幕上 WordsStudy/MyProxy 本该有 ●);
   - 悬停提示本体是系统画的原生提示,截图拍不到——**要 owner 亲手做的**:鼠标停在页签上看两行;
   - 待他定的旧问题:发布脚本要不要加「源码有未提交改动就拒发」的闸(0.7.18 那次事故的根)。汇报完停,等验收。
