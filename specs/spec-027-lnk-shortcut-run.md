# SPEC-027-快捷方式 Run(点 .lnk 能像点 exe 一样启动)

> 状态:见 specs/INDEX.md 那一行(唯一真值,本页不抄)
> 创建:2026-12-17;owner 报障原话(带截图,VoicePrompt 根目录 `口述评阅.lnk` 的二进制卡片,
> 红框圈「Open with Default App」)「这种点 link 文件应该和点 exe 文件一样,都是应该我可以在
> 在点击这个按钮应该能够启动的」→ 诊断 + 说人话方案呈报 → 同日 owner「开工」

## 〇、值不值得做(两栏三出口)

- 好处:项目里的 Windows 快捷方式在本软件里**点按钮即可启动**。此前是死路——卡片按钮走的
  「默认应用打开」通道对它禁用(提示去右键用 Run),右键菜单又没有 Run,只能回资源管理器。
  受影响=owner 每个带快捷方式的项目(首例 VoicePrompt `口述评阅.lnk`→conda `pythonw.exe` 跑
  `scripts\review.py`)。**用户可感的 bug 不上秤,一律修**(AGENTS.md「边际效益」条)。
- 代价:前端 7 个文件(各 1–6 行)+ Rust 新命令 1 个(约 40 行)+ 守卫;半天内。**可能碰坏什么**:
  ①「executable」这个页签类型从只管 .exe 扩到 .lnk——所有按它分支的地方(免读内容/路由先于
  二进制判定/免重读)对 .lnk 一并生效,这正是要的效果,但须 e2e 亲验卡片;
  ②会话恢复对「持久化成 binary」的页签加一次重判——只对路由表现为信息卡的类型动手,其余不动,
  须守卫钉死;③经快捷方式启动时系统调用阻塞 0.3–1 秒(冷 2.7 秒)——跑在后台线程不冻界面,
  期间按钮显示 Running…。
- 判:值→做。

## 一、Pre-Draft 结论

- **诊断**(读代码坐实,非猜测):三处叠加成死路——①`.lnk` 无专门通道,`viewerTypeFor` 归 text,
  被二进制判定拦下进通用卡片;②卡片按钮=`open_with_default_app`,handoff.rs 禁用名单
  (spec-012 M11/D4)含 `lnk`;③`menuKindOf` 归 textLike,右键无 Run。
- **现场**:该快捷方式目标=`C:\Users\wzzpk\.conda\envs\pywork\pythonw.exe -B -X utf8
  scripts\review.py`,工作目录=项目根——**目标在项目目录之外**。VoicePrompt 在体验版 state 里
  `trustedForExecution:true`。
- **可行性探针**(静默:wscript //B 写标记文件;ctypes 同款 CoInitializeEx(MTA)+ShellExecuteW;
  临时目录已清):rc=42 成功,参数与工作目录都取自快捷方式(=资源管理器双击);3 轮
  1049/433/344 ms(首跑冷态 2689 ms),对照直接启动同一 exe 27/25/90 ms。
- **核心选择题**:方案呈报时摆了两条没选的——①从禁用名单删 lnk(一行)→ 否,绕过信任闸且卡片
  仍是二进制卡;②卡片显示快捷方式目标 → 否,要在 Rust 解析 .lnk 二进制,本次用不上。按钮名
  留了「打开」的改口余地,owner 未改口 → Run。
- **标杆对照**:资源管理器双击 .lnk(启动语义);本软件 exe 信息卡(spec-008 §122 + 0.8.15)。
- **界面确认**:卡片=既有 `ExecutableInfoViewer` 原样复用,只把类型标签换成「Windows Shortcut /
  Windows 快捷方式」;右键=exe 同款条目集。owner 2026-12-17 看过说人话方案六条后回「开工」。

## 二、需求正文(R 编号;使用者视角)

> 穷尽性清单已过:触发器(树单击/卡上按钮/树右键/页签右键)·状态(已信任/未信任/目标在项目外/
> 指向文件夹/目标损坏/测试模式)·边界(连点/重启恢复/非 Windows)·一致性(树菜单与页签菜单同源)
> ·持久化(信任状态既有;页签类型+恢复重判)·撤销 N/A(启动不可撤销,与 exe 一致)。

| R# | 需求(使用者视角) |
|---|---|
| R1 | 左键点一个 `.lnk` → 右侧出信息卡:名称 / 类型「Windows Shortcut」/ 大小 / 修改时间 / 路径 / 「This file cannot be previewed.」+ 两个按钮 **Run**、**Show in File Explorer**;不再出现「Open with Default App」 |
| R2 | 点 Run:项目已信任 → 快捷方式的目标程序按快捷方式里存的目标、参数、起始位置启动(=资源管理器双击);项目未信任 → 先弹「信任并运行」,确认即启动,取消则什么都不发生 |
| R3 | 右键 `.lnk` 的菜单与右键 `.exe` 相同:Open / Run / Show in File Explorer / Copy Absolute Path / Copy Relative Path / Properties |
| R4 | 更新前就打开着的 `.lnk` 页签(当时记成「二进制文件」),更新后重启自动变成 R1 的信息卡,不用关掉重开 |
| R5 | 快捷方式文件损坏或目标丢失:软件不崩溃、不静默——文件本身不在了出既有「Failed to launch」对话框说明原因;目标丢失按系统行为(Windows 自己的「快捷方式有问题」对话框,同资源管理器双击) |
| R6 | 其它文件类型行为不变(.exe / 脚本 / .msi / .url / 真二进制文件卡片照旧);「Open with Default App」通道对 `.lnk` 仍拒绝 |

**反例规则**:树里**单击** `.lnk` 绝不直接启动(单击含义唯一,owner 2026-10-24);启动必须经信任闸;
不做「解析出目标再启动」;不新增设置项、不新增快捷键;成功不弹提示(窗口本身就是反馈,owner 2026-10-11)。

## 三、验证标准(V 编号;可判定)

| V# | 对应 R | 什么样算对(可判定) | 自动/人工 |
|---|---|---|---|
| V1 | R1 | e2e:左键 .lnk → `.stat-card` 文本含 Windows Shortcut / cannot be previewed / Size: / Modified: / Path:;按钮恰两个,文字=[Run, Show in File Explorer];不含 Open with Default App;按钮 chrome 断言与 exe 卡同款(边框/底色/内边距/两钮等宽/卡宽) | 自动 |
| V2 | R1 | vitest:`viewerTypeFor` 对 x.lnk / X.LNK 均返回 executable;exe 不变;未知扩展名不变 | 自动 |
| V3 | R2 | e2e:未信任 + 测试模式,点卡上 Run → 无对话框、无 toast、不启动 | 自动 |
| V4 | R2 | e2e:已信任 + 测试干跑,点卡上 Run → 无错误对话框(=后端命令已注册且校验通过);cargo:非 .lnk 拒(Not a shortcut)/ 不存在拒(Not found)/ 目录拒 / `..` 越界拒 / 合法 .lnk 干跑返回 Ok | 自动 |
| V5 | R2 | human:owner 真机 VoicePrompt(已信任)点 `口述评阅.lnk` 卡上 Run → 评阅程序窗口出现,无确认框 | 人工 |
| V6 | R3 | e2e:右键 .lnk 的菜单 id 集合 == 右键 .exe 的集合;vitest:`menuKindOf` 对 .lnk 返回 exe 类 | 自动 |
| V7 | R4 | e2e(独立实例):预置状态里 .lnk 页签 viewerType=binary → 启动后渲染信息卡;**对照**同状态里一个真二进制文件仍是二进制卡;vitest:`restoreTabs` 只翻路由表现为信息卡的类型 | 自动 |
| V8 | R5 | e2e:点 Run 前快捷方式文件被删 → 居中对话框「Failed to launch」含「Not found」,无 toast,Esc 可关 | 自动 |
| V9 | R6 | cargo 既有守卫照绿(禁用名单仍含 lnk);vitest:exe/bat/url/普通文件的菜单类型不变 | 自动 |
| V10 | R6 | human:owner 抽查一个 exe 仍出原信息卡、Run 可用 | 人工 |

## 四、技术实现方案

- **Rust**:`run.rs` 新语义命令 `run_project_shortcut` → `resolve_shortcut`(纯校验:存在、是文件、
  扩展名 .lnk、路径在项目根内)→ 测试干跑闸 → Windows 交 `handoff::open_associated`
  (ShellExecuteW "open",Explorer 双击语义);非 Windows 退 `open_path`。`handoff.rs` 把
  `shell_launch::open_associated` 与 `e2e_dry_run_is_active` 放开到 crate 内,**禁用名单不动**。
  `lib.rs` 注册命令。
- **前端**:`viewerType.ts`(.lnk → executable,新 `isShortcutName`)/ `menuKind.ts`(.lnk → exe 类)/
  `handoffMenu.ts`(Run 条目按扩展名分流)/ `ExecutableInfoViewer.svelte`(类型标签 + Run 分流)/
  `tauri.ts`(`runProjectShortcut`)/ `dict.ts`(`viewer.lnkKind` 双语)/ `rustErrors.ts`
  (「Not a shortcut:」映射+源码锚点)/ `tabsStore.svelte.ts`(`restoreTabs` 重判)。
- **守卫**:`make-fixtures.py` 夹具加 `demo.lnk`(指向 demo.exe);phase3 套件内 5 条;新
  `spec027_lnk.py` 独立实例 3 条(旧页签升级 + 对照)并出图供视觉终审。

### 决策依据(后续翻案只翻这节)

| 结论 | 理由 | 当时排除了什么 | 为什么排除 |
|---|---|---|---|
| D1 `.lnk` 并入既有「executable」页签类型,不新开类型 | 免读内容 / 路由先于二进制判定 / 免重读等分支对 .lnk 一次生效,零遗漏面 | 新类型「shortcut」 | 要同步改 8 处条件分支,漏一处即回归 |
| D2 把 `.lnk` 本身交给系统启动(ShellExecuteW) | 目标、参数、起始位置由系统解析,目标可在项目外(owner 现场=conda 环境的 pythonw.exe) | 解析出目标再按 exe 启动 | 目标在项目外过不了路径闸;参数串还得重新拆分 |
| D3 卡上 Run 与右键 Run 都走 `runWithTrust` | 2026-10-26 owner 定的规矩:卡片按钮是入口不是后门,与 exe 同一条闸 | 从禁用名单删 lnk | 绕过信任闸,且卡片仍是「二进制文件」没有 Run |
| D4 恢复会话时,让「按扩展名定的 stat 卡类型」胜过状态文件里的旧判定 | 持久化的 binary/unsupported 是旧路由表下的运行期判定;不改则 owner 钉住的旧页签更新后仍是死路。实现时把初稿「只改判 binary」放宽为「stat 卡类型一律胜出」——它只看扩展名、先于一切内容判定,路由表的答案对它是终局 | 让 owner 关掉重开;只针对 .lnk 的一次性迁移代码 | 前者把修补转嫁给他;后者是专用补丁,换别的类型升级就不成立 |
| D5 新增独立语义命令 `run_project_shortcut`,只认 .lnk | §133 语义命令各管各;白名单与错误文案不混 | 把 `run_project_executable` 放宽到 .lnk | 两个命令启动机制不同(直接 spawn vs 交系统),混在一起错误语义与白名单都变糊 |
| D6 测试干跑闸放在 Rust 命令里 | e2e 下校验照跑、只跳过启动——已信任状态的 e2e 点 Run 也不弹窗(零打扰红线) | 只靠前端测试模式自动取消 | 那一层只在「未信任」时拦,已信任的测试状态会真启动 |
| D7 卡片不显示快捷方式指向哪里 | 本次需求是「点了能启动」;显示目标要在 Rust 解析 .lnk 二进制(新依赖或大段 COM) | 顺带做 | 成本与需求不配;owner 要可另提 |
| D8 守卫配比:套件内 5 + 独立实例 3 + vitest/cargo;视觉终审 1 轮 | 卡片是既有组件原样复用,只换一条文案;按改动大小配 | 每条 R 配多条 e2e | 小改动铺大守卫,拖长交付 |

**同一条依据已同步写进它管的那段代码的头注释**(依据和它管的东西不许分家)。

## 五、测试覆盖矩阵(Draft→Ready 硬产物)

| R# | V# | 测法 | 所需夹具 | 状态 |
|---|---|---|---|---|
| R1 | V1 | phase3 `spec027_lnk_info_card` | 夹具 `demo.lnk`(指向 demo.exe) | ✓ |
| R1 | V2 | vitest viewerType(.lnk / .LNK / 对照 exe、未知) | 无 | ✓ |
| R2 | V3 | phase3 `spec027_lnk_untrusted_run_auto_cancel` | 同上 | ✓ |
| R2 | V4 | phase3 `spec027_lnk_trusted_run_dry_run` + cargo `shortcut_*` 四条 | 临时 .lnk 文件(字节任意) | ✓ |
| R2 | V5 | owner 真机 | VoicePrompt | 待 owner |
| R3 | V6 | phase3 `spec027_lnk_menu_matches_exe` + vitest menuKind | 夹具 | ✓ |
| R4 | V7 | `spec027_lnk.py` 独立实例(升级 + 对照)+ vitest restoreTabs | %TEMP% 临时项目 + 预置状态 | ✓ |
| R5 | V8 | phase3 `spec027_lnk_launch_failure_dialog` | data/ 下临时 .lnk,点前删 | ✓ |
| R6 | V9 | cargo 既有 `executable_like_extensions_are_refused_by_default_open` + vitest menuKind 对照 | 无 | ✓ |
| R6 | V10 | owner 抽查 | 任意项目 | 待 owner |

## 六、变更与验收记录

| 日期 | 跃迁/变更 | 产物(矩阵/自检/验收原话) |
|---|---|---|
| 2026-12-17 | 诊断 → 方案呈报 → owner「开工」→ 立项(InDev) | 本页;诊断与探针数据见 §一;交接页同日条目 |
| 2026-12-17 | 施工毕 | **Rust**:`run.rs` 新命令 `run_project_shortcut`——校验纯函数 `resolve_shortcut`(存在·是文件·.lnk·路径闸)与启动半 `launch_shortcut(lnk, dry_run)` 分开,单测不碰 shell(+4:`shortcut_verb_accepts_only_lnk_and_exe_verb_stays_exe_only` / `shortcut_rejects_missing_file_and_folder_named_lnk` / `shortcut_rejects_dotdot_escape` / `shortcut_dry_run_never_reaches_the_shell`);`handoff.rs` 放开 `open_associated` 与 `e2e_dry_run_is_active`,禁用名单不动;`lib.rs` 注册。**前端**:`viewerType.ts`(`isShortcutName`+`rederivePersistedViewerType`)/ `menuKind.ts` / `handoffMenu.ts`(Run 分流)/ `ExecutableInfoViewer.svelte`(类型标签+Run 分流)/ `tauri.ts` / `dict.ts`(`viewer.lnkKind`)/ `rustErrors.ts` / `tabsStore.svelte.ts`(`restoreTabs` 重判)。**实现与初稿的两处差异**:①D4 的规则从「持久化成 binary 的改判」放宽为「按扩展名定的 stat 卡类型在恢复时胜过任何旧判定」——stat 卡本来就先于一切内容判定、只看扩展名,所以路由表的答案对它是终局,写得更短也更稳(vitest 两条钉住对照组);②干跑闸做成可注入参数而不是读环境变量,单测无需改进程环境(并行测试里改环境变量会串)。 |
| 2026-12-17 | 守卫 | vitest +5(`viewerType.test.ts` 4 条新建 + `menuKind.test.ts` 1 条 + `dict.test.ts` 加一条报错映射断言);phase3 套件内 5 条(`spec027_lnk_menu_matches_exe` / `spec027_lnk_info_card` / `spec027_lnk_untrusted_run_auto_cancel` / `spec027_lnk_trusted_run_dry_run` / `spec027_lnk_launch_failure_dialog`);独立实例 `scripts/e2e/spec027_lnk.py` 3 条(旧页签升级 + 对照 + 恢复出的卡上点 Run 干跑)。**夹具的启动目标特意做成无窗口的**(`demo.lnk` → `wscript //B` 只写一个标记文件):守卫要证明「确实没启动」,靠标记文件而不是数进程或看窗口——即使哪天闸坏了,也不会在 owner 桌面弹任何东西。 |
| 2026-12-17 | 自测(最终构建 0.8.39) | check 0/0+vitest **189/189**+cargo **153/153**+phase3 **209 PASS×2 连跑**(+8)+acceptance-r3 8/8+recent-suite 21/21;**真启动** `lnk-live-check.py`(手动专用,干跑闸关)两遍 PASS——点 Run 后 2789/1165 ms 目标执行,按钮回到可点的 Run,无弹窗;**视觉终审 PASS**(三图:整窗/卡片裁图/右键菜单;4 条「待确认」逐条核过均非缺陷)。守卫首跑的三类问题(全是守卫自己的:卡片竞态/启动 toast/对照文案)与一次排队失误的全账=testing.md 0.8.39 行、lessons L59 |
| 2026-12-17 | InDev → InTest | **0.8.39 已发体验渠道 2026-12-17 20:21**(exe UTF-16 版本串核过;update.json 262B 无 BOM)。**下一动作=owner 验收(V5/V10 人工)**:Update→自动重启→`口述评阅.lnk` 页签变信息卡→点 Run 启动;抽查一个 exe 仍出原卡。挂账两件(均既有、不属本 SPEC)记在 handoff 同日条:pywork 缺 reportlab;重启恢复的二进制页签丢原因文案 |
