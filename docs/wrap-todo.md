# wrap-todo —— 一轮寿命的执行清单(压缩后第一个动作 = 做完它然后清空)

> **只放执行,不放判断**:判断("当初为什么")是压缩前 wrap 的活,这儿不收。
> **一轮寿命**:压缩后第一个动作 = 做完它然后清空;下一轮 wrap 重新开始。
> **不许过夜**:条目过夜当场给去处(排进下一动作 / 记账拿号 / 等 owner 的写交接页),
> 三选一没有第四种——**清单是个没有去处的箱子,东西过夜 = 埋坑**。
> owner 一开口给新活 → 先干新活,清单往后排(但给去处不能省)。

## 当前清单

(本轮 = **挂账清仓批·第 4 段(Git 对比视图行内高亮,0.8.42)**。方案与分段顺序在 `specs/spec-028-debt-sweep.md`,
各项状态以它的 §七「结果对照」为准;这里只放下一步的执行。第 1 段账本、第 2 段 0.8.41 已于 2026-12-17 夜做完并清段。)

1. 读 owner 有没有新回话。**四类动作(删文件 / 弹窗 / 全量基准 / 正式打包)没回话就不动那一步**——批内还剩:
   C1 脚本 Run 加闸那一次约 15 秒的控制台弹窗、C2 全量基准(约 1.5 小时机时)、E1 重打离线安装包、E2 删两个旧安装包
   与临时残留。备份库改 Private 仍开着(只有 owner 能做;每次汇报置顶提一句,不催)。
2. 第 4 段·D1(依据 spec-028 §一 D1,判据 V11;owner 已取默认「做」)。方案 = 每对旧行 / 新行做**前后缀裁剪**,中段加底色;
   不做字符级 diff(长行上 O(n²),真实改动的中段本来就短):
   - `services/diffSideBySide.ts` 加纯函数 `intraLineSpans(a, b)`:公共前后缀裁掉,代理对(surrogate)边界各退一个单位,
     返回两侧 `{start, end}`(start === end = 没有要标的);vitest:典型行对 / 纯增 / 纯删 / 一行两处改动合为一段 / 相同 /
     emoji 边界 / 两条 2 万字的行 50ms 内算完。
   - `DiffViewer.svelte`:`$derived` 里只对 `kind === "mod"` 且两侧都有的行算一次,每侧切成三段;中段为空的那侧不切;
     模板里三段并排写在同一行(中间不留空白,`white-space: pre-wrap` 会把它显形);截断分支(too-large)一行都不渲染。
   - CSS:`.cell .mark` = `color-mix(in srgb, var(--git-del-bg) 45%, var(--git-d))`,`.cell.new .mark` 换成 add 那一对
     (按 `--text` 算过对比度 4.9 / 5.3)。
   - 守卫**已写好并跑过红**(留在工作区未提交,随 D1 源码一起提交):git-suite `git_diff_intra_line_marks`
     (0.8.41 构建上 FAIL:`marks=[]`,其余 33 条照绿);`git_diff_guard_too_large` 加了「没有任何行」。
   - 顺序:改码 → check + vitest → 版本号四处 0.8.42 → `pnpm tauri build --no-bundle` → git-suite(34)+ phase3(218)
     + acceptance-r3 + recent-suite 串行 → 截图给视觉终审(**提示里写明临时输出目录、禁止在仓库里建文件;跑完看 git status 有没有 out/**)
     → 提交源码 → `publish-experience.ps1` → 账(testing §4 / architecture / V1.5 §197+新节 / spec-028 §六与 §七 / handoff / INDEX)
     → 推备份核 0。
3. 第 3、5 段**不进本清单**(都要 owner 回话);第 4 段做完回交接页接主线,再开下一轮清单。
4. 汇报只给 owner **一个**抬眼能判断的检查点(`docs/how-to-report.md` 写法规矩最后一条),待他定的四件一次列全。

(上一轮 = 挂账清仓批·第 2 段 0.8.41,2026-12-17 夜做完并清空。)
