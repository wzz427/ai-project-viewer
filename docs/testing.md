# testing —— 测试唯一真值:怎么跑 · 怎么判过 · 历史账本

> 本文档 2026-10-10 应 owner 指令整体重写:此前是编年史(按时间堆记录)、
> 引用的脚本全在 `%TEMP%` 随系统清理蒸发。新结构:**§0–§3 是手册**(新 agent
> 只读这四节就能跑测试),**§4 起是历史账本**(证据链,别当手册读)。
> 所有现行脚本已入库 `scripts/e2e/`(含 README);PDF 专属知识见 docs/pdf-guide.md。
> Benchmark 档位定义见 V1.5 §162–§173;Phase 验收清单见 §188。
> **全量 Benchmark(A–I + Phase 1 Baseline 重跑)之前必须 owner 点头**(红线);
> 开发中秒级自测自己跑。

## 0. 档位速查

| 档 | 内容 | 何时跑 | 耗时量级 |
|---|---|---|---|
| T0 秒级自测 | `pnpm check` + `cargo test` + debug 构建启动冒烟 | 每次改动后 | <2 min |
| T1 Phase 功能自测 | §3 脚本清单按域跑(逐项实测留证据) | 每个 Phase 交付前 | 0.5–1 h |
| T2 Phase Baseline | §4.9(每 Phase 增量记录) | Phase 交付时 | ~10 min |
| T3 全量 Benchmark | V1.5 §166–§174 A–I 档(**脚本已建:`benchmark-suite.py`**) | owner 批准后(V1 收口前) | 约 8 分钟(2026-12-19 实测 7 分 42 秒;原先估的 ~1.5 h 作废) |

## 1. 环境与命令

### 1.1 命令速查

| 项 | 值 |
|---|---|
| 前端类型检查 | `pnpm check`(svelte-check,0 错 0 警为过) |
| Rust 单测 | `cd src-tauri && cargo test` |
| 前端单测 | `npx vitest run` |
| release 构建(GUI 测试用) | `pnpm tauri build --no-bundle` → `src-tauri/target/release/ai-project-viewer.exe` |
| 发布体验版 | `powershell -File scripts\publish-experience.ps1 -Note "<English one-liner>"`;**先提交源码+版本号再跑**——脚本开头有源码闸,未提交的构建输入一律拒发(文档不查;2026-12-05 owner 拍「加」);只查不发布加 `-CheckOnly`(exit 0=现在可以发);实测账与边界见 §4「发布前源码闸」 |
| e2e 解释器 | **conda pywork**:`C:\Users\wzzpk\.conda\envs\pywork\python.exe`(owner 指定;Playwright/pypdf/psutil/Pillow 已装)。**reportlab 4.5.1 已于 2026-12-17 装回**(0.8.39 轮实测缺失过;owner「全部处理掉」后补装;pillow 保持 12.2.0——直接 `pip install reportlab` 会装 5.x 并把 pillow 升到 13.0.0,装前先 `--dry-run` 看清会动谁、把要保的版本钉进同一条命令,lessons L60);`make-fixtures.py` 自 0.8.40 起 reportlab 用到才导入,缺它时脚本仍可导入,只有 PDF 任务会在动任何文件之前停下并提示装包 |
| ⚠️ 网络前置 | npmjs 直连不通,仓库 `.npmrc` 已固定 npmmirror;cargo 走 crates.io 直连可通 |

### 1.2 夹具

**仓库内 `scripts/e2e/fixtures/AIV-TestProject`**(2026-10-24 迁入仓库:owner 删了桌面副本、指示「别放桌面,仓库里找个地方」;整套夹具由 `make-fixtures.py --rebuild-project` 从零重建,内容钉在套件断言上,gitignore 不入库——45MB 扫描/huge 件不进 git 与备份。原桌面版 31 文件由 owner 指定手建,历史清单:md/json/yaml/toml/txt/csv/log/py/ts/rs/css/html/sql/ps1/bat+图片五格式+edge-cases[GB18030/UTF-16/UTF-8BOM/二进制/5MB/21MB]+安全 SVG)。owner 验收用自己的真实项目。
PDF 夹具**丢失/损坏时重建**:`pywork python scripts\e2e\make-fixtures.py --force`
(生成 10 页文本/100 页文本/100 页扫描[~14MB 现规格]/tab-1..5;行文本模式是断言依据,勿改)。

## 2. GUI 测试规程(正典;owner 2026-10-09 立规"不许抢鼠标、不许弹窗")

### 2.1 零打扰启动公式(scripts/e2e 全部脚本已内置)

```
AIV_HIDDEN=1
AIV_TEST_PROJECT=<夹具路径>            # 免原生选择框,自动加项目
AIV_STATE_FILE=%TEMP%\<独立>.json      # 永不碰真实 state(闸门)
WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=<port>
<release exe>
```

⚠️ **隐藏窗口的定时器是停摆的**(lessons L28):AIV_HIDDEN 下页面 setTimeout 不触发,直到一次输入事件;断言依赖防抖/延时的逻辑要么走直取路径,要么先发一次输入唤醒。IPC 往返不受影响。

⚠️ **隐藏 ≠ 不拿焦点**(2026-12-19 夜,spec-028 N5,教训 L75):窗口原来按缺省「创建时聚焦」创建,测试实例启动约 0.5 秒后
它的**不可见**主窗口就成了前台窗口,owner 的编辑器失焦到实例退出;single-instance 回调还会在「更新后重启」模拟里把隐藏窗口
真的显示出来并抢前台。现在:`tauri.conf.json` 主窗口 `"focus": false`、回调在 `AIV_HIDDEN=1` 下直接返回、
`park_offscreen` 先加 `WS_EX_NOACTIVATE`;`aivlaunch.watch_foreground()` 盯每次启动的头 6 秒,phase3 / pdf-suite
断言 `foreground_violations()` 为空。改启动器或窗口配置后,拿受控启动(每 50 毫秒读前台窗口进程)复验。
另:**调试通道开着时内核替调试器留每个响应体**(最多 10 块,教训 L74)——自动化里量「关后内存还不还」,带调试口只用来
定位层,结论要起不带调试口的实例复测。

窗口隐藏启动后 **SetWindowPos 移屏幕外(-2500)+SW_SHOWNOACTIVATE**——保持渲染
(最小化窗口的 caretRangeFromPoint/hit-test 读到过期布局,屏幕外才准),全程不可见、
不抢前台;正常双击启动不受影响。隐藏窗口收不到可信键盘输入(CDP Input 层)——测应用
dispatcher 用 **DOM 合成 keydown**(window.dispatchEvent);物理键盘链路属 owner 复验项。

### 2.2 输入分层(下药前先分层)

| 层 | 方法 | 测什么 |
|---|---|---|
| 页面内派发 | JS `new MouseEvent/PointerEvent` dispatch 到目标元素/window | **我们自己的 DOM 逻辑**(如 PDF 选择驱动)的完整路径;绕开可信合成的坑 |
| 可信 CDP | Playwright connect_over_cdp 的 mouse/keyboard | 原生路径、且场景中 JS 不写选区时;**盲区:JS 写过选区后,拖动中的可信 move 会被浏览器吞** |
| 真实输入层 | Win32 SetCursorPos/mouse_event;**坐标自校准 `屏幕=ClientToScreen 原点+CSS×(客户区宽/innerWidth)`**(别乘 dpr——DPI 虚拟化下错 1.25 倍);**手势前必查 GetForegroundWindow**,丢了就点击自家未被遮挡区带回(WindowFromPoint 探测可见点;拖标题栏会变成拖窗口) | 仅 owner 明确许可占用鼠标时,或最终交叉验收 |
| 官方 oracle | `scripts/e2e/oracle/oracle.html`(官方完整查看器驱动页,搭建见 e2e README) | 判定"我们的问题还是上游/内核"——动代码前先拿它定基线 |

辅助手段:`Emulation.setDeviceMetricsOverride`(deviceScaleFactor=1.25=owner 实测
AppliedDPI 120 / width=1536 模拟最大化)用于一切几何断言与宽屏场景。

### 2.3 铁律

1. **场景必须复刻 owner 原话手势**(窗口是否最大化、出界方向、按住移动路径)——历史上三轮假"修好了"全栽在场景不对齐;
2. 疑内核问题**先查 `navigator.userAgent` 的 WebView2 版本**(143 有选择内核缺陷、155 修好;升级=离线包以管理员运行 `/silent /install`,引导器/winget 静默装对 per-machine 报 0x80040828);
3. **断言写进脚本自判 PASS/FAIL**,不留人工判读;
4. **合成输入 ≠ 真实输入**(lessons L17)——合成只证 handler 逻辑;交付口径以 owner 亲手复验为准;
5. **禁止**向"当前前台窗口"盲发按键(SendKeys 落进宿主终端;必须先 GetForegroundWindow 校验,lessons L3);禁止 SetForegroundWindow/AppActivate/SW_RESTORE 抢焦点。
6. **视觉改动必过「截图亲验」**(0.8.15 教训,lessons L50):凡改动会改变屏幕上任何东西的外观(样式/布局/新增可见控件),发版前必须二选一——① 截图给人眼或视觉模型看过再放行(先例:`visual-check-014.py` 的出图终审流程);② 在 e2e 守卫里加 **computed-style 断言**(如边框宽/背景色/内边距,先例:phase3 `p8_exe_info_viewer` 的 chrome 断言)。**"元素存在"的结构断言不算视觉验证**——0.8.15 就是按钮个数断言全绿、按钮实为裸文字出的门。
   **2026-10-31 owner 收紧:每一次做视觉验证,必须调用视觉模型出图终审**——人眼自看/只跑样式断言都不算完;验证轮里修了视觉再验,同样要再过一次模型(原话:「你每一次在验证的时候,必须调用这个视觉模型做视觉验证」)。像素级几何问题(对齐/偏移几 px)目测与模型口供都不可靠,**先上几何量测**(CDP 在页量测,先例:`icon-align-probe.py` 墨迹中心量测定凶,lessons L45 同族),量测定位→修→模型出图终审。
7. **视觉终审已 PASS、只报像素级小偏差的,先发再修,不并进同一版**(2026-12-06 自立,owner 2026-12-17 认;出处 spec-026 成本复盘):终审结论是 PASS、待确认项只是既有页面上 1–2px 级、不是本次改动引入的小偏差 → 按当前构建发,小偏差记账带去处,下一版或单独一轮再修。并进同一版的代价=多出两轮「构建 + 全档 + 终审」(0.8.38 轮为此多花一晚,其中一处还写错过)。**边界**:本次改动自己引入的偏差、或用户看得见 / 会报的,照旧当轮修完再发(AGENTS.md「用户能感觉到的 bug 不上秤,一律修」)。
8. **守卫数量按改动大小配**(同上):十行样式级的修复不配十三条守卫。动笔前先数——改动触到几条用户可见行为、有没有「修了 A 坏 B」的邻居,就配几条主守卫加一两条邻居守卫;自检臂只在对「守卫自己可能错」有具体怀疑时才加。不变的两样:新守卫必须先在未修代码 / 旧构建上跑出红再转绿;视觉终审照做。

## 3. 脚本清单(scripts/e2e/,2026-10-10 全量入库)

跑法与前置详见 `scripts/e2e/README.md`。全部自带零打扰启动,release 构建后直接跑。
**隔离红线(2026-10-10 owner 立规,实现在 `aivlaunch.py`)**:零打扰 = 不抢前台 + **不杀 owner 的进程**(绝不按进程名杀,只 PID/构建树路径限定)+ **不碰 owner 的窗口**(绝不按标题找窗,只按 PID)。所有脚本的启动/清理必须走 `aivlaunch`。

| 脚本 | 覆盖 | 何时跑 |
|---|---|---|
| `pdf-selection-battery.py` | PDF 文本选择全场景(V1–V8:拖选/边距出界/按住空白上下移动[反选原场景]/行首垫起选/跨页/串台污染/宽屏右出界/双击) | 凡动 PdfViewer/文本层/选择驱动 |
| `pdf-suite.py` | PDF 功能 **40 项**(2026-12-21 再增 8 项,spec-029——守卫从「数画布元素」改成「读画布像素」:**主实例 +1** `pdf_no_render_failures_logged`(全程没有一次绘制被记成失败:被取代 / 被释放的绘制静默退出);**自带新实例 +6**:`pdf_open_paints_window_without_scroll`(打开 10 页文本 PDF,全程不滚动,等画布采样连续 4 次不变,第 1–3 页各恰 1 张画布且有墨、零取消)、`pdf_restore_paints_without_scroll`(跳到第 7 页 → 切到 README → 切回,第 5–9 页有墨、零取消)、`pdf_jbig2_and_jpx_pages_have_ink`(两个手拼样本各 1 页,墨 ≥ 采样点 5%、控制台无 `Unable to decode image`)、`pdf_engine_assets_served_from_app`(从应用自己的地址取两个解码组件与一张字符表,SHA-256 与引擎包逐字节一致;色彩管理组件**不得**出现——应用里不存在的路径也返回 200 首页占位,只能比字节)、`pdf_cjk_cmap_text_renders`(非内嵌中文字体样本:文字层六个字齐全、画布有墨)、`pdf_open_paint_section_no_page_errors`;**释放实例 +1** `pdf_close_zeroes_on_screen_canvases`(关之前把在屏画布的引用存在 window 上,关完读宽度必须全 0——「当场释放」只能这样量,靠强制回收读数的守卫证不到)。**红控**:新增的前 6 条在未修的 0.8.45 构建上全红(第 2、3 页无画布、记到 3 次取消;两个样本墨 0.0%;组件地址取回 458 字节的首页占位;中文样本文字层为空),最后一条的红控 = 同一构建上的对照实验(关后攥住的 3 张画布宽高原样);2026-12-19 夜再改:释放守卫改在每次读数前强制回收、取最大的渲染进程;新增 `pdf_close_release_dom_roots`(关后强制回收,游离的 PDF 页面根节点 ≤ 1 个编译模板)、`pdf_close_release_scan_bounded`(扫描版六轮,后三轮不涨)、`test_instances_never_foreground`;此前的 29 项含两条「关页签当场释放」守卫,跑在自己的新实例上;同日修掉写死的仓库旧路径,exe 路径改由脚本位置推导——此前仓库搬家后这套件根本起不来):渲染/翻页/缩放/fit/搜索/虚拟化/释放/恢复/扫描件 | 凡动 PDF 相关 |
| `phase3-suite.py` | 查看器+移交+树交互回归 **97 项**:MD/代码/JSON/图片/页签/编码/快捷键/工具栏 + Phase 6 三右键菜单分型/复制 toast/两端同源/VS Code Mode 持久化 + Phase 8:Run 菜单矩阵(ps1/py/exe/msi)/exe 信息卡/未信任自动取消/项目菜单 Refresh+Trust 翻转/失败弹窗+底部右键钳制守卫(script/exe/project 每按钮在视口内,0.6.10 增) + **Phase 9 监听:树自动增删/激活页签自动重读+§82 toast(双写合并一次)/删除态+Close Tab/改名跟随页签与置顶(watcher_×5,外部写盘全程零手势)** + **0.7.4 行号对齐守卫:连按 A+ 六档后全行 行号-正文 偏差<1px+行号字号跟随正文** + **0.7.6 opener 授权守卫(p10_×2):渲染层直调 plugin:opener|open_path 与 open_url file:// 必须双拒(断言 rejection,不弹任何窗口)** + **0.7.7 工具栏防选中守卫:双击+三连击 A+ 后 selection 必空(L40)** + 0.7.9 右键动作保高亮 + **0.7.11 内容身份守卫×2(data-rel==激活页签文件+正文新旧互斥;冻结大案的守卫缺口——此前全部断言只查页签名+类名,不查内容身份)** + **0.7.22 页签批量关闭守卫(×8):左清/右清/其他清的幸存集+置顶豁免+锚点接管激活+无对象侧禁用态** + **0.7.23 纸感守卫(×7):暖纸底双主题/15px 提升/88ch 限宽居中(行宽闸改判新契约)/衬线标题/赭石链接/自绘复选框/hljs token** + **0.8.0 chrome 守卫(×3):三层阶梯三值互异/项目激活零线条/文件激活单发丝线;light_viewer_white 改判 light_viewer_paper** + **0.8.1 主题包守卫(×4):paper 视面+paper 项目带色值/theme_switch_keeps_session(切换不丢页签与激活)/glacier 视面;light_viewer_paper 退役;0.7.23 链接/纸底断言改判主题包色值(md_link_sienna→md_link_accent_ink)** + **0.8.2 围栏自动着色+节奏守卫(×4):无标记围栏自动识别着色/text+JSON 着色/流程图保持原样不上错色/hr 空档带 ≤95px(夹具现场建/断完即删,watcher 自动现身)** + **0.8.3 代码块可见性守卫(×2):围栏底与行内代码底对纸面 ΔRGB≥20(0.8.1 raised 白回归的封口)** + **0.8.37 等宽项目页签守卫(spec-025,套件末尾调 spec025_tabs.py 的 19 条,独立三实例,合计入本套总数)** + **0.8.38 待办清单守卫(×13,spec-026):label 非 flex/grid 容器/行内片段同行且无硬间隔/粗体不被压成竖排(行满才断)/折行悬挂对齐文字起点且距复选框 8px/嵌套清单对齐/嵌套待办文字对齐同级圆点/松散清单同排版/已勾选整条变淡(含链接)/已勾选与未勾选的框同行等高/对勾位置钉在原位(必须绝对定位)/只读光标/窄窗(760px)栏内折行无横滚/**旧规则注入必红(守卫自检臂,撤掉后恢复干净)**;夹具 `aiv-tasklist.md` 现场建测完删;设 `AIV_SPEC026_SHOTS=<目录>` 另出 paper/窄窗/glacier 三图** + **0.8.39 快捷方式守卫(×5,spec-027):右键 .lnk 菜单集合==exe / 左键 .lnk 出信息卡(Windows Shortcut·Run·Show in File Explorer,无 Open with Default App,chrome 断言同 exe 卡)/ 未信任自动取消(无弹窗、无 toast、无标记文件)/ 已信任干跑(前端闸放行、Rust 干跑闸拦下——标记文件不出现=确未启动)/ 快捷方式文件点前消失→居中 Failed to launch 含 Not found**;**0.8.40 exe 卡 Run 干跑守卫(p8_exe_card_run_dry_run)**:已信任+点 exe 信息卡的 Run→无弹窗、无 toast、按钮回到可点的 Run、进程表里没有 demo.exe——exe 命令的启动半有了后端干跑闸(run.rs `launch_executable`),守卫误点也起不了真程序;点之前先用**无窗口的快捷方式干跑**证明闸在本进程生效(demo.exe 是真控制台程序,不能拿它探闸);进程表只按名字读、绝不按名字杀;夹具 `demo.lnk`+`demo-lnk-target.vbs`(make-fixtures 缺时才建;目标=wscript //B 只写一个标记文件,守卫即使误启动也不弹窗);**套件末尾另调 spec027_lnk.py 的 7 条(独立实例,合计入本套总数)**;**0.8.43 脚本 Run 干跑守卫(p8_trusted_run_script_is_dry_run,spec-028 C1)**:已信任+右键 Run Script→本实例下没有 cmd.exe/powershell.exe 子进程、无失败弹窗——脚本命令的启动半也有了后端干跑闸(run.rs `launch_script`),三类 Run 在测试启动器下都起不了真程序;**故意不设红控**(没有闸的构建上这一下点击=在 owner 桌面弹真控制台),对照臂在 cargo 的 `script_dry_run_never_spawns`;**2026-12-19 起开头有 20 秒空闲读数 `idle_cpu_ours_low`**(我们的进程 < 0.5 CPU·秒/20 秒;浏览器主进程的读数打印出来、写进文案,spec-028 N2),共 220 项;spec025 的「git 标记不经激活就落位」同日改成等两个该出标记的项目都出现再判(提交 6aa2f31) | 凡动查看器、页签、右键菜单、handoffMenu/run.rs/trust/watcher 链/**viewerType 路由表与 menuKind/tabsStore.restoreTabs 的页签类型判定与 reloadFile 的 stat 卡分支/UnsupportedViewer 信息卡**/CodeViewer 字号路径/**capabilities 授权**/**app.css 令牌与主题机制**/**markdownRender 围栏与待办项规则**/**MarkdownViewer 任务清单样式**/两条标签条样式 |
| `git-suite.py` | Phase 7 Git 检视 37 项:四实例(BigRepo 根=正常/apps\viewer=子目录 §174/AIV-TestProject=非 Git/Stress=近上限全改)——徽标计数/页签 ●✓/树标记字母/面板分组/点击开 diff(wt+staged)/同文件双组单计/超限守卫(0.8.42 加判「不渲染任何行」)/**0.8.42 行内高亮:`git_diff_intra_line_marks` + 近上限压测三条 `git_diff_near_limit_*`(9900 行全改=19800 行差异,恰在两万行界线之内:每行两侧都有标记、10 秒内开完、关掉后行全释放;端口 9264)**/手动刷新 + 0.6.8 返修:并排 diff 双侧断言/Git 视图期间隐藏文件页签/name+dir+letter 分段排版/提交时间单位/提交详情钻取→提交视角 diff→返回与关闭 + **Phase 9:外部写/删探针→徽标自动 [8]/[7](零手势,V5;窗口 park offscreen——L34)**;夹具每次在 %TEMP%\aiv-p7-gitscope 重建 | 凡动 git.rs/GitPanel/gitStore/徽标/树标记/DiffViewer/CommitDetailView/diffSideBySide/App 模式切换/watcher→git 链 |
| `recent-suite.py` | Open Recent **15 项**(0.7.3,spec-010):预置状态文件+AIV_TEST_PROJECT 自动加两路驱动(原生选框绝不驱动,D4)——记录+MRU+cap 挤旧/菜单结构(Browse 首项+Clear 底部)/失效置灰+报错/打开新项目与切换已开/Esc 关闭/重启持久化/行内✕与 Clear 落盘/空白欢迎页列表;夹具 %TEMP%iv-p10-recent 每次重建;**Clear 之后严禁再点 +(空表会弹原生选框)** | 凡动 recentStore/AddProjectMenu/EmptyState/appState recentFolders 字段 |
| `acceptance-r3.py` | 验收轮 8 项:更新按钮位置(**0.8.40 改判:按钮右缘距顶栏右缘 12px ±1.5px,此前断言贴合**)/MD 任务清单/右键 Copy/文本层(0.8.37 修复失效点:exe 改取仓内 release 路径[原指迁移前旧路径]、启动改走 aivlaunch.launch[原自起进程]) | UI 通用改动 |
| `update-watch-suite.py` | **发布即点亮 4 项**(0.8.21 spec-019 三项 + 0.8.23 增 `relaunch_handoff_flag_waits_for_parent`;§3 原记 3 项系漏记,2026-12-05 实测 4/4 更正):伪体验布局(dev exe 复制 `%TEMP%\aiv-upd-watch\app\`+旁置 updates\,updater 只认目录布局不挑 identifier)——同版 staged 开机不亮/运行中原子发布异版≤8s 按钮亮+悬停含新 note/放回同版回灰;stage() 与 publish 脚本同款 staging+rename+锁重试(客户端 md5 读锁,live 抓获) | **凡动 updater.rs/publish-experience.ps1/UpdateButton 必跑** |
| `real-input-battery.py` | 真实鼠标 8 手势电池(app+官方 oracle 双模式,前台守卫) | **仅 owner 明确许可占用鼠标时** |
| `run-live-check.py` | **手动专用**(会开一个真控制台窗,约 15 秒,跑完自己关掉):Phase 8 运行真机检——**不带 AIV_TEST_PROJECT 启动**(预置「只有夹具项目、未信任」的会话,同 `lnk-live-check.py` 的做法;0.8.43 起脚本 Run 也有干跑闸,闸关这条路靠它证明)→ 信任菜单翻转 → Run Script → 控制台窗出现(按「点击前后的窗口句柄差集 + 窗口类」找:conhost 的 ConsoleWindowClass / Windows Terminal 的 CASCADIA_HOSTING_WINDOW_CLASS,不按标题、不杀进程)+脚本体执行+结束后 2.5 秒仍驻留;结束时对那一个窗口发 WM_CLOSE | 动 run.rs/信任门时手跑一次;**绝不入例行轮**;端口 9269 |
| `watcher-freeze-guard.py` | 监听抗冻守卫(0.7.0 启动卡死教训,L35):%TEMP% 夹具(300 文件/30 提交 git 仓)+持续写盘锤击(改写+增删 ~33 周期/秒)25s,`SendMessageTimeout(WM_NULL)` 测**原生窗口线程**(渲染进程健康≠窗口没冻);PASS=无响应采样≤2 | **凡动 watcher 链/git_snapshot/事件刷新路径,发版前必跑** |
| `benchmark-suite.py` | **T3 全量基准**(A–I+Phase 1 Baseline 重跑,V1.5 §161–§174;2026-12-18 / 19 复跑前修掉四处过期——见 §4「2026-12-19 T3 全量基准复跑」条末;同日晚又改五处——B / D 启动从进程启动起算 + 树首显闸、E 档 git 进程精确计数 + 夹具还原、A / D 空闲 CPU 分「我们的进程 / 浏览器主进程」两条闸,见 §4「2026-12-19(晚)已知问题收口」条;同日夜 E 档门槛 210 → 110(一次快照一个 git.exe),退出时自清夹具只留 results.json,见 §4「2026-12-19(夜)」条;12-20 夜 A 档旧的启动计时口径(含脚本启动前的准备)退役为只记录,闸只留「从进程启动到界面就绪 ≤ 2 秒」):A 壳启动/RAM/CPU(双口径:隐藏=下限+`show_main_offscreen`=真实,L42)·B 常规页签/切换·C 多项目预置恢复·D node_modules>10 万文件·E Agent 锤击 60s·F/G PDF RAM 增量·H 大 diff 截断·I=复跑 git-suite;psutil 全进程树**私有字节**口径(§161);结果落 %TEMP%\aiv-bench\results.json | T3 轮(owner 批准后);性能回归疑点复测 |
| `freeze-repro.py` | **冻结大案复现器**(v4):4 项目/开机激活≠列表首位/先健康两切/三连快切(1.2s)+10s+切嵌套项目+0.8s 连点+扩散期;每步断言**内容身份**(data-rel+marker);2026-10-12 战绩:v3 配方第 0 轮命中一次(页签条+viewer 同死),其余 96 轮活(≈2%) | 冻结大案再现时先跑;凡动 ActiveViewer/tabsStore 激活路径/项目切换 |
| `freeze-probe.py` | 冻结**解剖器**:循环配方直至冻结,活体解剖(JS 直发点击/项目往返 store 真值读回/控制台全收);`FREEZE_PROBE_EXE`+`FREEZE_PROBE_FAST=1` 支持 A/B 与放大 | 冻结命中后的分层定位 |
| `live-inspect.py` | **活体直连**(owner 2026-10-12 指令):只读附身正在运行的实例(常开端口 9322),调 `window.__aiv.snapshot()` 吐项目/页签/DOM 三对照/日志环;**绝不 launch/kill/focus** | owner 客户端任何异常现场的第一动作;0.7.12 起有效 |
| `visual-check-014.py` | spec-014 视觉自检:双主题 8 张截图(脚本实出 8 张,原记 7 张系漏记;offscreen 显示窗口 CDP 出图,L42 口径);截图供人眼/视觉模型终审+像素抽样核染色层(0.8.37 修复失效点:找主窗改 aivlaunch.main_window_of[原按旧标题精确匹配]、主题名改 paper/glacier[原用已退役的 light/dark]) | 凡动主题 tokens/图标体系/两级标签样式 |
| `spec028_shots.py` | **三处小修的改前 / 改后证据(0.8.41,spec-028 B1/B2/B3;不是守卫,守卫在 phase3-suite)**:自起隔离实例,%TEMP% 现造小项目(4096 字节二进制 / exe / mp4 / 带待办清单的 md / py / txt / md);1280 宽下量主按钮每行宽度与中文标签(隐藏克隆里量)、三张卡的大小行、顶层复选框列左缘 − 标题左缘、三个面的查看器底色;`--shots DIR` 存图(默认不存)。末尾按 V6/V7/V8 阈值打印 PASS/FAIL——同一份代码在未修构建上 3 红、修后 3 绿即对照实验 | 改信息卡 / 待办清单样式 / 文件大小显示时;端口 9246 |
| `d1_shots.py` | **行内高亮的改前 / 改后证据(0.8.42,spec-028 D1;不是守卫,守卫在 git-suite)**:%TEMP% 现造一个 git 仓(一个 .ts 文件带五种改法:改数字并加参数 / 给模板串包条件 / 函数签名加参 / 改写返回表达式 / 长行里改两处),打开 Git 面板点它 → 存并排对比视图整图与行块裁图,打印每行的标记文本;`--shots DIR` 存图(默认不存) | 改 DiffViewer / diffSideBySide 时;端口 9247 |
| `spec025_tabs.py` | **等宽项目页签守卫 19 项**(0.8.37,spec-025;0.8.40 +1):三个隔离实例(3 项目=等宽 160/名字量尺/省略号/图标右对齐/悬停 title/文件条不变/滚动条隐藏/滚轮横滚与不劫持、10 项目=等量收缩且 + 与 Update 在条内、30 项目=骨架下限 73px 后整条滚动)+ 附带「未激活项目页签启动即有 git 图标」(gitStore `$state` 代理身份修复的封口);**0.8.40 改判三条**:「+ 与 Update 在条内」两条改为「按钮右缘距栏右缘 12 ± 1px 且容器末尾内边距读数=12」,10 项目的收缩公式扣除这 12px;**新增一条**:30 项目溢出滚到头,Update 仍留 12px;各自状态文件 `%TEMP%\aiv-p3-tabs-<端口>.json` 与 CDP 9241–9243;可单跑,phase3-suite 末尾自动调用并合计 | 凡动两条标签条样式(ProjectTabs/FileTabs/UpdateButton)/`services/tabStripScroll.ts`/app.css 滚动条规则/gitStore 的状态对象初始化;设 `AIV_SPEC025_SHOTS=<目录>` 另出 11 张截图(双主题 × 3 签/10 签 × 全窗+顶带共 8 张,0.8.40 起 + 3 签右上角裁图 + 30 签滚到头的全窗与角部裁图)供视觉终审 |
| `spec027_lnk.py` | **快捷方式会话恢复守卫 7 项**(0.8.39 三项 + 0.8.40 四项;spec-027):独立实例,预置「0.8.38 存下的会话」——钉住的 .lnk 页签与一个 1.5 MB 真二进制页签都记成 `binary`、一个 21 MB 文件记成 `unsupported`,项目预置为已信任:①重启后 .lnk 页签出信息卡(Windows Shortcut·Run,图钉仍在)②恢复出的信息卡有 Size 与 Modified 两行③**对照**:真二进制页签仍是二进制卡(Open with Default App)④二进制卡保留「Binary file — not shown as text.」与真实大小 1.5 MB⑤超大卡保留「File is larger than 20 MB…」与 21.0 MB⑥**启动不出现「✓ … updated」提示**(页面钩子记录全程提示;测试启动器自动加项目时那句「… is already open」属夹带,不计)⑦在恢复出的卡上点 Run=已信任干跑(无弹窗、无 toast、标记文件不出现,按钮由 Running… 回到可点的 Run);**在未修的 0.8.39 构建上 ④⑤⑥ 必红**(对照实验实测);夹具 `%TEMP%\aiv-p3-lnk\` 每次重建(21 MB 件用 seek 写,不占盘),状态文件 `%TEMP%\aiv-p3-lnk-state.json`,CDP 9244;可单跑,phase3-suite 末尾自动调用并合计 | 凡动 viewerType 路由/tabsStore.restoreTabs/tabsStore.reloadFile 的 stat 卡分支/UnsupportedViewer/ExecutableInfoViewer/run.rs 快捷方式命令;设 `AIV_SPEC027_SHOTS=<目录>` 另出五图(整窗+卡片裁图+右键菜单 + 0.8.40 的恢复出的二进制卡与超大卡裁图)供视觉终审 |
| `lnk-live-check.py` | **快捷方式与 exe 真启动检(手动专用,可随时跑)**(0.8.39 起;0.8.40 加 exe):套件里所有启动都是干跑,证不到「点 Run 最后真有进程起来」——本脚本**不带 AIV_TEST_PROJECT** 启动(干跑闸关),项目预置已信任:①在恢复出的快捷方式卡上点 Run,断言快捷方式的目标真的执行;②(0.8.40)左键点开 `quiet.exe` 的信息卡点 Run,断言它真的执行——它的 spawn 挪到了干跑闸后面,这一步证明闸关时仍起得来。两步都看标记文件+按钮回到可点的 Run+无错误弹窗;点之前都先验明屏幕上就是被测的卡;复用 spec027_lnk.py 的夹具与会话;快捷方式目标是无窗口的 wscript、exe 是无控制台的 GUI 子系统小程序(rustc 现编,只写标记文件)、实例隐藏+屏幕外,**零打扰**(区别于会开真控制台窗的 `run-live-check.py`,那个管的是没有闸、本轮未动的脚本命令);**绝不入例行轮**(它真启动),phase3 不调用 | 凡动 run.rs 的快捷方式/exe 命令/handoff.rs 的 ShellExecuteW 通道/信任闸;实测经快捷方式冷启动 1.2–2.8 秒后目标起来(Windows 解析快捷方式的耗时) |
| `icon-align-probe.py` | 图标几何量测(0.8.18,L51):连活体把 svg 在页栅格化算墨迹 bbox 中心+按钮盒高——像素级对齐问题**先量测再修**,目测与视觉模型的方向判读都不可信 | 凡动图标/头部按钮布局;新增图标时顺手量左邻右舍 |
| `make-fixtures.py` | 重建 PDF 夹具(见 §1.2;**2026-12-21 起另带三个手拼的外置组件样本**,各 1 页、不含任何论文内容:`sample-jbig2.pdf`=JBIG2 流(页信息段 + 通用区域段,算术数据全零;缺页信息段解码器拒收)、`sample-jpx.pdf`=Pillow 编的 JPEG2000、`sample-cjk-cmap.pdf`=CID 字体 `/UniGB-UCS2-H` 且不嵌字体文件——缺引擎外置组件时三者都是「画布在、墨为 0」)+ handoff 夹具(example.url/demo.exe/demo.lnk+demo-lnk-target.vbs,缺时才创建) | 夹具丢失/损坏时;**reportlab 用到才导入(0.8.40)**:缺它时脚本照样可导入,handoff 夹具与 spec-020 的字面量不受影响,只有 PDF 任务会在动任何文件之前停下并提示装包(`--rebuild-project` 先查再删旧树);pywork 已装 reportlab 4.5.1(2026-12-17,实测 9 个 PDF 32 秒重建、大小与仓内一致) |
| `oracle/` | 官方查看器对照基准(搭建见 README) | 疑上游问题 |

**已蒸发的历史基建**(原 `%TEMP%` 的 aiv-cdp.mjs/aiv-picker.ps1/aiv-confirm.ps1/aiv-shot.ps1,
2026-10-10 盘点时已被系统清理):CDP 注入→现由 e2e 脚本的 Playwright over CDP 覆盖;
原生对话框驱动(picker/confirm)→现行脚本用 AIV_TEST_PROJECT 免选择框 + test_mode_active
自动应答,如需驱动原生对话框按 lessons L7(UIA+Win32 消息按 ClassName 找控件)重建;
穿透遮挡截图(PrintWindow PW_RENDERFULLCONTENT)→按同名 API 重建,约 15 行 PowerShell。

---

## 4. 历史账本(append-only;证据链,**不是手册**)

> 各 Phase/轮次的实测记录与数字判读。开头统一声明:**本区引用的旧 `%TEMP%` 脚本名是
> 当时名**——现行对应见 §3;未入库者(标注"未存档")其断言清单即重建规格。
> 现行回归一律跑 §3 清单,不在本区找命令。

#### 0.8.14 界面语言切换:English/简体中文(2026-10-26,owner 增量需求"做一个中文版",V1.5 §199/spec-016;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | Settings 加 Language(English/简体中文,默认 en);locale 入 appState.settings 持久化(可选字段,旧状态文件自愈 en);字典纯模块 dict.ts(en/zh ~210 键,I18nKey 类型+vitest 键位对齐守卫)+响应薄层 t.svelte.ts(t/tf/rt/relTime 读 settings.locale——模板里调用即响应,切换零重挂);31 组件+菜单工厂 handoffMenu+3 store 全换;后端报错 rustErrors.ts 30 条前缀/精确映射(未知透传)+**源锚点防漂移守卫**(vitest grep Rust 源码,Rust 文案改词即红);托盘 set_tray_language 原地重建(条目 id 稳定);--font-ui 补微软雅黑;gitFormat.relativeTime 委托字典(en 默认,既有单测不动);顺手清 Settings 过时备注"Git settings arrive with Phase 7"(D7) |
| 全档 | check 0/0+vitest **106/106**(+6:键位对齐/非空/插值/双语时间/锚点守卫/映射行为)+cargo **132/132**(+1 tray_labels_follow_locale)+phase3 **PASS**(+4 语言守卫:header 切中文=文件/右键菜单中文=在记事本中编辑+在资源管理器中显示/状态文件 locale=zh/切回 en 稳态;守卫首版忘了关设置面板树不可见,当轮修)+git-suite **33/33**+recent 21/21+pdf-suite 27/27+acceptance-r3 8/8;freeze-guard 免跑(watcher 链零改动) |
| 测试基建 | **两枚顺手雷**:①git-suite 实例 C(非 Git 态)用的夹具 2026-10-24 迁入仓库后,git 视角被 ProjectViewer 父仓罩住(scope=fixture 子目录),"非 Git"守卫失效两天无人踩(0.8.10 起没跑过 git-suite)——修=%TEMP% 现造最小非 Git 目录(aiv-p7-nongit);②acceptance-r3.py 仍指 target/debug 旧路径(FileNotFound)——切 release,0.8.9 pdf-suite 同款病 |
| 版本 | **0.8.14 三处已核**;updates=exp 0.8.14(2026-10-26 17:46,UTF-16 核:0.8.14 FOUND/0.8.13 absent;exp 标识+中文字典探针 FOUND;新 json 无 BOM);**安装包重打**:离线大包 0.8.14 入仓库 `离线安装包/`(210MB,两语言一包,0.8.13 旧包已替);owner 路径=Update→重启→Settings→Language→简体中文:①全界面变中文;②右键文件菜单中文;③重启仍中文;④切回 English 立即回;术语不满意随时报(改词分钟级) |

#### 0.8.15 exe 信息卡补齐按钮(2026-10-26,owner 问"为什么 exe 卡没按钮"后拍板补齐;0.8.11 工程默认翻案;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | ExecutableInfoViewer 加 [Run](主钮,busy 态防连点)+[Show in File Explorer];**Run 与右键动词同一条信任门**(runWithTrust:未信任项目首次弹 Trust Project 确认→runProjectExecutable)——按钮只加可见性不加旁路;指引句"Use Run (right-click) to execute it."退役(键 viewer.runHint 中英双删,新键 viewer.runningBtn);0.8.11 的排除理由(裸启动=执行任意程序)对"带门按钮"不成立,owner 拍板翻案记 V1.5 §197 |
| 全档 | check 0/0+vitest 106/106+cargo 免跑(Rust 零改动)+phase3 **PASS**(p8_exe_info_viewer 加码:cards 字段全在+`.actions button`==2);freeze-guard 免跑 |
| 版本 | **0.8.15 三处已核**;updates=exp 0.8.15(2026-10-26 18:19,UTF-16 核:0.8.15 FOUND/0.8.14 absent;拒发闸干净 staged 0.8.14→publishing 0.8.15);**离线安装包未动**(现役 0.8.14 双语包;这改动要不要进对外包=owner 喊再打,红线);owner 路径=Update→重启→点任一 .exe(如 离线安装包 里的 setup.exe)→两按钮在;未信任项目首点 Run 仍弹信任确认 |

#### 0.8.16 exe 卡按钮返修(2026-10-26,owner 看 0.8.15 截图质问"你这哪是按钮?怎么验证的?";已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | 0.8.15 抄 UnsupportedViewer 样式只抄了 `.actions` 布局+`button.primary` 字重,**漏 scoped `button` 本体规则**——app.css 全局重置(`background:none;border:none`)下按钮=裸文本;守卫只断言 count==2,样式层零覆盖。**教训 L50**(改视觉的交付必须眼看或样式断言;全局重置项目里加按钮要抄全样式) |
| 返修 | ExecutableInfoViewer 补 scoped 按钮样式(padding 5px 14px/边框/圆角/overlay 底/hover/disabled);发版前一次性探针**截图亲验**(真按钮:边框+浅底+圆角+并排)+计算样式实证,探针断完即删;p8_exe_info_viewer 守卫加**计算样式断言**(borderWidth≥0.5px——1px CSS 在 125% DPI 计算值 0.8px,backgroundColor 非透明,padding≥4px) |
| 全档 | check 0/0+vitest 106/106+cargo 免跑(Rust 零改动)+phase3 **PASS**(样式断言版 p8_exe_info_viewer);freeze-guard 免跑 |
| 版本 | **0.8.16 三处已核**;updates=exp 0.8.16(2026-10-26 19:08,UTF-16 核 0.8.16 FOUND);离线安装包未动(0.8.14 现役);owner 路径=Update→重启→点任一 .exe→真按钮;悬停底色变化;未信任项目首点 Run 仍弹信任确认 |

#### 0.8.17 信息卡家族统一改版:按钮等宽+卡片放大(2026-10-26,owner 三指示:①exe 卡两按钮不等宽"看看 MP4 的,起码等宽"②媒体卡太小太丑要放大③全应用按钮样式盘一遍;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | 五张信息卡(exe/媒体/二进制/超大/兜底)+diff 截断卡的卡体与按钮底盘**收成 app.css 一份共享定义**(.stat-host/.stat-card/.card-actions——0.8.15 的病根"样式各抄各的"就此拔除);**成对按钮 flex:1 强制等宽**(单按钮自然宽,:only-child);卡片放大:padding 36/48、min-width 420、标题 17px 加粗、类型行小号大写、属性行两列 base 字号;媒体卡层级颠倒修正(旧版文件名 12px 灰、类型反而 13px 粗→与其他卡同层级);对话框钮(Error/Properties)高度对齐 8px 18px |
| 全档 | check 0/0+vitest 106/106+cargo 132/132(仅版本号)+phase3 **PASS**(+守卫 media_card_equal_buttons_enlarged;p8_exe_info_viewer 加码等宽+放大断言:卡宽≥400/标题≥15px/两钮宽差<1px);**截图亲验双卡双主题 4/4 全过**(等宽 1:1/真按钮/卡片舒展——铁律 §2.3-6 首个完整流程版);freeze-guard 免跑 |
| 踩坑 | **text-transform:uppercase 会改 innerText**——card-kind 全大写后 body_contains("Media file") 稳红;守卫改语义节点断言(.stat-card .card-kind,Playwright hasText 大小写不敏感)。watcher_deleted_tab_state 旧选择器 .unsupported→.stat-card(换类清扫,非功能回归) |
| 版本 | **0.8.17 三处已核**;updates=exp 0.8.17(2026-10-26 20:48,UTF-16 核 0.8.17 FOUND/0.8.16 无残留;json 无 BOM);离线安装包未动(0.8.14 现役);owner 路径=Update→重启→①点 .exe:两按钮等宽;②点 mp4:卡片明显变大、按钮等宽;③右键 Properties:对话框按钮同高 |

#### 0.8.18 按路径定位(2026-10-31,owner 增量需求,spec-017/V1.5 §200;方案呈报认可+两条修改[图标换放大镜/三图标对齐修复]后开工;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | Ctrl+L/侧栏🔍按钮弹「按路径定位」对话框;粘贴绝对/相对路径→跳到包含它的已打开项目,树展开滚到目标(文件=右侧打开,文件夹=高亮+展开,纯根=只切项目);容错引号/正反斜杠/大小写/尾斜杠;不在项目内/不存在/藏于隐藏系统文件夹=toast 报错不动界面;零新增驻留。配套:↻ 钮 .glyph inline-flex 化修三图标对齐(L51);install-experience.ps1 取包路径修为 target-exp(新机首装暴露);icon-align-probe.py 入库(图标几何量测先例) |
| 全档 | check 0/0+vitest **121/121**(+15 locatePath 纯函数:归一矩阵/嵌套项目最长根/走查真名回填/systemGenerated 标记)+cargo **132/132**(仅版本号)+phase3 **PASS×2 连跑**(+11 守卫:ctrl_l 开框聚焦/Esc 关/对话框计算样式/**header_icons_aligned 几何守卫**[三钮高差+svg 中心差<1px]/乱大小写相对路径开文件[树行高亮+折叠后重展开]/带引号正斜杠绝对路径跨项目/文件夹折叠后展开高亮/不存在报错不加页签/node_modules 指路/纯根只切项目);freeze-guard 免跑(watcher 链零改动) |
| 视觉 | **视觉模型三轮亲验全过**(铁律 §2.3-6 升级版:每次视觉验证必调模型,owner 2026-10-31 立规):①修复后头部截图=三图标同线/大小笔画一致;②对话框 paper/glacier 双主题=真输入框/真按钮/两钮等宽/间距舒适/无缺陷;③整窗=对话框居中+遮罩。**定位真凶靠几何量测**(icon-align-probe:墨迹中心三者仅差 0.12px,真凶=刷新钮 inline-block 基线空隙撑高按钮 3.5px;视觉模型方向判读是错的,L51) |
| 踩坑 | ①既有 copy 路径守卫的**陈旧 toast 竞态**(wait_for_selector 抓到上一条未消失的 toast)在我轮时间线扰动下连爆两处→dismiss_toast() 辅助点掉残留再等新 toast;**dismiss 必须在开右键菜单之前**,否则它的点击把菜单关了(等 menu item 超时);②e2e 前必须清掉占用开发标识域的常驻 dev 实例(0.7.19 同族;本机 tauri dev 残留自 10-29,版本号 bump 还会触发它自动重编重启) |
| 版本 | **0.8.18 三处已核**;updates=exp 0.8.18(2026-10-31 20:36,exe VERSIONINFO ProductVersion=0.8.18/json 无 BOM);**新机首次安装体验版客户端**(install-experience:app 装好+dev 态迁移+桌面快捷方式指向,开机即 0.8.18 无需 Update);离线安装包未动(0.8.14 现役,进不进对外包等 owner 喊);owner 路径=双击桌面快捷方式→①Ctrl+L 粘贴任意文件完整路径→跳项目+树定位+右侧打开;②粘贴文件夹路径→高亮展开;③粘贴不在项目里的路径→红色提示;④中文界面对话框中文;⑤看三图标齐不齐 |

#### 0.8.19 链接跳转定位(2026-11-05,owner 报障×2,spec-018/V1.5 §201;方案三点全确认后开工;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | Markdown 内链统一规范化解析(services/mdLinks.ts 纯函数:剥 `#锚点`/`?查询`、percent 解码、`/`与`\`双分隔、`.`/`..` 消解、`/`开头按项目根、逃逸根→toast 不开):点链接=右侧打开+左侧树展开滚动定位(报障①修复,开关两态皆可);复制绝对路径不再带 `docs\..` 脏段(报障②修复);同文件链接/树互开=单页签(脏键双开一并除);图片 src 同规范。**真隐藏目录链临时显示**(spec-018 B,owner 原话原则):打开 node_modules 等八名单内文件期间,该文件+隐藏祖先行临时显示(派生自 openFiles,零驻留不动开关),最后页签关闭即消失;FileTree/TreeItem 各一条 $derived,treeVisibility 加 keepNames/openChainDirs/keepNamesUnder |
| 全档 | check 0/0+vitest **149/149**(+28:mdLinks 23 全形态矩阵[owner 实案 ../.agents/%25 round-trip/反斜杠/根相对双例/逃逸 null 组]+treeVisibility 5[ancestorDirs/chain 去重/keepNamesUnder 三层/keepNames 开关交互])+cargo **132/132**(仅版本号)+phase3 **PASS×2 连跑**(129 守卫,+7 spec-018:md_link_reveals_in_tree[链接点击→src 折叠态下树展开+行选中]/tab_dedup[链接+树互开单页签]/copy_abs_clean[页签菜单复制绝对路径无 .. 且=规范拼接]/percent20_opens/anchor_stripped/hidden_chain_shows[开关关,node_modules→dep→文件链现+展开]/hidden_chain_hides_on_close[关页签链即隐]);freeze-guard 免跑(watcher 链零改动) |
| 视觉 | **视觉模型三截图亲验全过**(铁律 §2.3-6):临时链 paper/glacier 双主题(链可见展开/目标行选中态/无截断重叠)+关闭后消失;「+1 system folder hidden」计数保留(方案 D5:计数描述开关状态,不随临时显示减一);muted 置灰为原有温和样式,非回归 |
| 踩坑 | **L29 四度重演**(cargo test 后顺手 `cargo build --release` → phase3 25s 白屏):文档明文两处+三度记档都拦不住,已上结构防闸 `aivlaunch._assert_fresh_build`(launch 无条件比对 exe mtime 与 src 树最新 mtime,旧于源码即 RuntimeError 拒发;fresh 静默/stale 拒绝双向实测;scripts/ 夹具不扫描故套件自身改动不误杀) |
| 版本 | 0.8.19 三处已 bump(package/tauri.conf/Cargo);updates=exp 0.8.19(publish-experience staged 0.8.18→0.8.19,防同版本闸过);离线安装包未动(0.8.14 现役);owner 路径=客户端点 Update 重启→①QuantTrading 打开 docs 下文档点 `.agents` 链接:右侧打开+左侧树定位;②右键该页签复制绝对路径:无 `..`;③(若有)点指向 node_modules 内文件的链接:树临时亮隐藏链,关页签即隐 |

#### 0.8.20 定位居中(2026-11-05,spec-018 返工轮;owner 验收 0.8.19 反馈"高亮行落在树边缘,最好大致居中";已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | FileTree reveal 消费处 scrollIntoView `block:"nearest"→"center"`(链接跳转+Ctrl+L 按路径定位两条路径共用;列表首尾行按滚动边界 clamp,VS Code 同款);**守卫首跑照出潜伏 bug 一并修**:reveal 消费条件要求父目录在 expandedFolders,树根从不进该列表→根级文件定位滚动从未生效,修=TREE_ROOT bypass |
| 全档 | check 0/0+vitest 149/149+cargo 免跑(Rust 零改动)+phase3 **PASS×3**(130 守卫,+1 md_link_reveal_centers_row:压缩树视口 300px 造确定性滚动,断言行中心与视口中心偏差≤20px 且 scrolled>0);freeze-guard 免跑 |
| 视觉 | **几何+视觉双亲验**:一次性探针 midOffset=0(精确居中,含诊断字段 scrolled/scrollH/rowAbsTop 排障三轮——前两轮撞 clamp 才明白"守卫目标必须上下都有余量");视觉模型判读截图过(居中区带/选中态/src 自动展开/无异常);探针断完即删 |
| 版本 | 0.8.20 三处 bump;updates=exp 0.8.20(publish);离线安装包未动;owner 路径=Update 重启→点一个目标在树显示区外的链接→高亮行应落树中部而非贴边 |

#### 0.8.21 发布即点亮(2026-11-05,owner 增量需求「你让我更新的时候,你自己去点亮 update」,spec-019;已发体验渠道待衔接)

| 档 | 结果 |
|---|---|
| 实现 | updater.rs `watch_updates`(setup 处启动;updates 目录存在才建 notify 监听[600ms 防抖 NoCache],事件→emit `update-staged` 哑事件;OnceLock 单例;失败静默,按钮有挂载检查+手点兜底;**内存账:体验版常驻一个 debouncer handle,KB 级,dev 零路径**)+UpdateButton 独立 effect 订阅→refresh(单独 effect 防 started 旗标吞订阅:refresh 同步段读 status 会让挂载 effect 重跑)+publish-experience.ps1 原子落盘(staging+Move-Item -Force,exe 先 json 后)与 Move-Atomic 锁重试(**live 抓获**:客户端流式 md5 读 exe 毫秒级锁,std fs::File 无 FILE_SHARE_DELETE,无重试时 rename 被拒) |
| 全档 | check 0/0+vitest 149/149+cargo **132/132**+**update-watch-suite 3/3 新专套件**(伪体验布局,watch→event→refresh 全链真实跑)+phase3 PASS;freeze-guard 免跑(项目 watcher 链零改动) |
| 踩坑 | **L29 五度重演**(改 Rust 后顺手 cargo build --release→专套件白屏;mtime 防闸拦不住「exe 新但缺 custom-protocol」,资产压缩嵌入明文扫描实测不可行)→lessons L29 五度行+**doc-routes.md 首建**(「跑 GUI e2e 前→pnpm tauri build --no-bundle」到点送达) |
| 版本 | 0.8.21 三处 bump;updates=exp 0.8.21(publish,Move-Atomic 首战);离线安装包未动;**衔接说明:自动点亮仅对运行 0.8.21+ 的客户端生效——owner 手上的 0.8.20 需老办法(点灰按钮重查)升一次,此后每轮发布即点亮**;owner 路径=点灰按钮→亮→Update→重启→此后坐着等按钮亮即可 |

#### 0.8.22 切回项目自动重读(2026-11-07,owner 报障「文章改过只剩五十几行,显示的还是改之前的版本」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | live-inspect 直连活体+磁盘对照坐实:WordsStudy 开着 handoff.md → 21:09 切去 AgentZero(**watcher 单槽只挂激活项目,§77**)→ 21:11 外部 AI 把 handoff.md 改短(磁盘 55 行)→ 21:12 切回只见**树**刷新(0.8.6 修的恰是树那半边)——contentCache 旧内容从不失效,UI 渲染 25307 字旧长文。**0.8.6 姊妹洞:当次只修了可见面(树)漏了内容面** |
| 实现 | tabsStore 新 `reloadOpenTabs(root)`:遍历开着的页签逐个 reloadFile(watcher 同一原语;无缓存页签跳过——否则启动恢复时误报 toast;deleted 页签必跑,文件回来即复活;变化才 contentRev++ 不闪);App 三处接线=项目切入 effect+窗口聚焦(0.8.6 兜底的补全)+**↻ 按钮 refreshAll 补内容重读**(owner 立规「所有操作必须有按钮,我从不用快捷键」——按钮原本比 Ctrl+R 少做重读这步,一并收口);toast 只报激活页签(D4 同款);**内存账:零新增驻留,重载即换引用** |
| 全档 | check 0/0+vitest 149/149+cargo 免跑(Rust 零改动)+phase3 **PASS**(+2 守卫:away_content_reloaded_on_switch_back=非激活项目改文切回内容必新;refresh_button_reloads_open_tab=**真调 stop_project_watch 杀 watcher 隔离按钮路径**,等待期陈旧必须存活+点 ↻ 后必新)+freeze-guard **PASS**(0/83,3ms;reloadFile 多了新调用方,防御性跑) |
| 踩坑 | e2e 想隔离 watcher 别 stub invoke:`__TAURI_INTERNALS__.invoke` 自有属性是**只读 null 占位**(真函数在原型链,赋值静默失败),且**停旧监听是 start 内部动作**——吞 start 反而让旧 watcher 活到最后;正解=真调一次 `stop_project_watch` 且随后不切项目(切换会重跑 start 复活) |
| 版本 | 0.8.22 三处 bump;updates=exp 0.8.22(publish,exe 版本核过 0.8.22);离线安装包未动;owner 路径=Update→重启→让 AI 改一篇**没停在**上面的项目里的文章→切过去看:内容自动是新的,右下角「✓ 已更新」;顺带:删掉的 design-method.md 页签转"文件已删除" |

#### 0.8.23 更新后必自动重启(2026-11-07,owner 报障「点完 update 没有自动重启,软件自己就关了」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | 取证链:swap 成功(app=0.8.22/.old=0.8.21)+WER 零崩溃记录+进程列表两代全灭→子进程"安静退出"。机理坐实(单实例证明实验):**relaunch 的 spawn-then-exit 存在真实竞态窗口——子进程先到单实例锁检查,把"将死未死"的父进程当已有实例,被插件安静劝退,父进程随即退出,两代全灭**;复现探针 18/18 活=窗口极小,owner 那次负载态撑开了它(旧 relaunch 注释"spawn-then-exit 避免竞态"的声称是错的) |
| 实现 | relaunch 给子进程带 `AIV_RELAUNCH_PARENT`(父 PID env);子进程 run() 最顶部 `wait_for_relaunch_parent`:OpenProcess(SYNCHRONIZE)+WaitForSingleObject(2s 上限)——**操作系统级句柄等待,非估时**;fail-open 设计(无旗标/坏 PID/父已逝=直接继续,2s 上限防父僵尸卡死子);旗标一次性(remove_var 消费)。零新增驻留,纯启动路径 |
| 验证 | **对照实验 FIX PROVEN**:人工拉宽窗口(父起 2.5s→spawn 子→400ms 后杀父)——对照组(无旗标)子死=owner 死法复现;实验组(带旗标)子活=结构修复。守卫固化 update-watch-suite +1(relaunch_handoff_flag_waits_for_parent,双臂:对照必死+带旗标必活,双条件防永绿;**守卫首跑照出套件自身 bug**:主实例持锁污染场景,修=守卫段挪到主实例收场后) |
| 全档 | cargo **132/132**+update-watch **4/4**+phase3 PASS+freeze-guard 0/83(3ms)+check 0/0+vitest 149/149(前端零改动) |
| 踩坑 | **L29 六度重演**:为修复实验合法裸 cargo(只看进程存活),随后跑 GUI 套件忘了 exe 是裸产物→25s 白屏;lessons 六度行+套件 wait_for_selector 超时**报错指路 L29**(本轮顺手落) |
| 版本 | 0.8.23 三处 bump;updates=exp 0.8.23(publish,updates exe 版本核过 0.8.23,owner 机器 app 仍 0.8.22 等按钮亮);离线安装包未动;owner 路径=按钮亮→Update→**软件应自动重开**(若万分之几再撞旧交接,双击桌面图标即可,0.8.23 起结构免疫);顺带验收 0.8.22 切回重读 |

#### 0.8.24 Markdown 数学公式+Mermaid 图渲染(2026-11-08,spec-020,owner 指令「都加。你写一个带数学公式和画图的md样例,做一下验证」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | **KaTeX 懒加载**:markdownRender 工厂链外置 `ensureMath(md)`(WeakSet 幂等防插件双装)+`mayContainMath` 廉价前置筛(含 `$` 或 ```math 围栏才触发);$行内$/$$块$$/```math 围栏→VS Code 同款插件排版;\$ 转义与货币两 \$ 相邻不误判(插件开 \$ 后禁空格/闭 \$ 前禁空格规则,单测+e2e 双守卫);katex 与插件对齐 0.16.47 单份(mermaid 自带 0.18 嵌套只进其懒 chunk 互不可见)。**Mermaid 懒加载**:fence 渲染规则先拦 info==mermaid→`div.mermaid-block` 转义源码占位(不进 hljs/自动探测);MarkdownViewer 后处理 pass 仅当文档真有占位才 `import("mermaid")`(12.x),strict 安全级+default 主题(两套浅色主题适用),逐块 render→SVG 替换;**解析失败局部化**:坏块虚线框警示+源码保留+清 mermaid 遗留 `#d<id>` 调试节点,同文档好块不受牵连;live 旗标防换文档后写废弃 DOM |
| 内存账 | 主包 +2.7KB(raw,基线 1048→1051KB;仅动态 import 管线);**katex chunk(js 77.7KB gz+css 7.9KB gz)首个含公式文档才加载**,装上后 ~2.7MB V8 常驻(node --expose-gc 实测:模块初始化 2.67MB/首次渲染后 2.95MB);**mermaid 星系(mermaid.core 29KB gz+按图型再拉 sequence/gantt 等)首个含图文档才加载**,之后常驻 ~2-3MB 级(ESM 模块缓存不可卸载,与 PDF worker 归零机理不同);字体 woff2 浏览器按需取;守卫固化「纯文文档零加载」 |
| 全档 | check 0/0+vitest **159/159**(+10:行内/块级/math 围栏/货币不误判/\$ 转义/mermaid 占位转义/恶意标记转义/python 围栏回归/**懒加载语义三连**[未装时 \$ 字面+mayContainMath 超集+装后真渲染])+cargo 免跑(Rust 零改动)+phase3 **PASS**(+4:spec020_engines_not_loaded_for_plain_docs=纯文首档 katex/mermaid 资源计数必 0/…demo_renders=4 块级+≥4 行内公式+3 SVG+货币字面+python 围栏仍着色/…loaded_on_demand=打开样例后两 chunk 必现/…error_stays_local=坏块标错好块出图)+freeze-guard 0/83 |
| 视觉 | 截图×7 视觉模型亲验全过:行内公式真排版(斜体/上标/分数线);块级(积分上下限/矩阵大括号/aligned 对齐/∑ 上下限);货币 $50/$70/\$100 全保持字面;flowchart(圆角起止/菱形判定/边标签);sequence(小人 actor/生命线/实线请求虚线返回);gantt(时间轴+今日红线/渲染/验证两 section/done-active-未来三色/**CJK 无豆腐块**);错误路径(好图照渲染+坏块虚线框+源码可读可复制) |
| 踩坑 | ①**attach 时机 bug(守卫首跑照出)**:`installMath` 只接进新建渲染器,首开公式文档的查看器 md 实例建于加载前永远等不到插件——chunk 拉了(资源计数 1)但公式不渲染;修=ensureMath 对**在用实例**补装(WeakSet 幂等)。②**performance resource timing 默认 250 条缓冲区溢出静默丢条目**:整套跑完 928 条,末尾的引擎 chunk 条目被丢,守卫数 0 而图明明渲染了;修=套件开机 `setResourceTimingBufferSize(10000)`。③**playwright evaluate 带参函数忘传第二参不报错**:`page.evaluate("s => e.name.includes(s)")` 的 s=undefined,`includes(undefined)` 恒 false,**计数恒 0 且"未加载"守卫空真**;②③合并记 lessons |
| 版本 | 0.8.24 三处 bump;updates=exp 0.8.24(publish,staged 0.8.23→0.8.24);离线安装包未动;owner 验收路径=按钮亮→Update→打开任一含公式或 mermaid 的 md(样例=仓库 `scripts/e2e/fixtures/AIV-TestProject/docs/math-mermaid-demo.md`,可直接把这个文件夹当项目加进软件点开);顺带验收 0.8.23(自动重启)+0.8.22(切回重读) |

#### 0.8.25 定位报错说清下一步(2026-11-08,spec-017 增量,owner 要求「错误信息一定要很明确,说明该文件夹还没被打开、需要先打开」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | 原报错「不在任何已打开的项目内:{路径}」只说事实不说**该怎么办**;且路径打错根本不存在时混用同一条(会误导用户去打开一个不存在的文件夹) |
| 实现 | locateStore 匹配失败分支按**父目录存在性**分流(paths_exist 是目录级检查,Open Recent 语义——探测父目录而非文件本身):父目录在盘上但没有任何项目含它→「这个文件夹还没有在软件里打开——先用左上角「＋(添加项目)」按钮打开它所在的文件夹,再重新定位」(EN 同义);父目录不存在→「路径不存在」;消息永远指向**第一个真正缺的步骤**(文件名打错但文件夹确实没开→仍报先开文件夹,开完重试才见精确的文件级报错,两步各真);相对路径仅在零项目时走到此分支,同用「先打开」文案;paths_exist 调用失败 fail-open 到可行动文案 |
| 全档 | check 0/0+vitest 159/159+cargo 免跑(Rust 零改动)+phase3 **PASS**(+2 守卫:locate_outside_existing_names_the_step=盘上存在但未打开必报「先打开文件夹+按钮名+路径」/locate_outside_missing_folder_is_plain_not_found=父目录不存在必报纯「路径不存在」);freeze-guard 免跑(未触树/watcher 域) |
| 踩坑 | 守卫首跑照出:paths_exist 对**文件**返回 false(它是 Open Recent 的目录新鲜度检查)——首版探测文件本身,存在的 marker.txt 被判「路径不存在」;修=探测父目录(消息本来就说的是文件夹,语义反而更对) |
| 版本 | 0.8.25 三处 bump;updates=exp 0.8.25(publish,staged 0.8.24→0.8.25);owner 验收路径=定位框粘贴一个**未打开文件夹里的真实文件**路径(样例即此场景)→报错含「先打开它所在的文件夹」;粘贴不存在路径→「路径不存在」 |

#### 0.8.26 TXT 中文发灰修复(2026-11-10,owner 报障「TXT 文档里面的中文文字的字体颜色显示特别浅」+截图;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | `--font-mono` 栈 `"Cascadia Code","Cascadia Mono",Consolas,monospace` **全无中文字形**——TXT/代码查看器里的中文逐字掉进系统等宽回退(Windows=宋体,13px 发丝笔画+灰度抗锯齿),英文走 Consolas+ClearType 乌黑;同段落英文黑/中文灰的反差即此(颜色 token 本身是深色 #302f2b,与颜色无关)。0.8.14 给 `--font-ui` 补雅黑时漏了 mono 这半边——UI 界面中文一直正常,唯独等宽场景中招 |
| 实现 | app.css 一行:`--font-mono` 在 Consolas 后补 `"Microsoft YaHei"`(照 spec-016 --font-ui 先例);雅黑排在拉丁等宽之后→代码字母仍 Cascadia/Consolas,只有 CJK 字形换字体;一个 token 收口全部等宽场景(CodeViewer/diff/Git 面板/MD 代码块/ErrorDialog)。零内存代价(纯 CSS 声明) |
| 量化 | 像素级 before/after(L45 先量测后修):中文行墨水平均亮度 93–113→**86–90**(英文行=82.4,差距 ~20 分收敛到 ~5 分);深墨占比 27–52%→**59–63%**(英文=64.6%);英文行逐字节不变。视觉模型终审 AFTER 截图:中英文深浅一致、笔画饱满、无乱码错位(铁律 §2.3-6) |
| 全档 | check 0/0+vitest 159/159+cargo 免跑(Rust 零改动)+phase3 **PASS**(+1 守卫 mono_stack_carries_cjk_font=.cm-scroller 计算字体栈必含雅黑且序在 Consolas 后,token 被删即红);freeze-guard 免跑(未触树/watcher 域) |
| 版本 | 0.8.26 三处 bump;updates=exp 0.8.26(publish,VersionInfo 核过);owner 验收路径=按钮亮→Update→自动重启→重开报障那个 TXT(或任意中文 txt/log/md 源码态):中文与英文深浅一致、清晰饱满 |

#### 0.8.27 Markdown 表格渲染修复(2026-11-10,owner 报障「表格的渲染完全是有问题的」+截图[WordsStudy docs/testing.md];已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | 解析层清白先行证伪(markdown-it 同配置渲染:3 表结构完整零裸管道),病在布局:表格 `width:auto` 自动布局的 min-content=各列最长**不可断**内容之和——单元格里的长路径行内代码段(单片 251px 不可断)把大表钉死在 882px(与窗宽无关,800~1700px 扫描实测恒定),第三列整段中文被压进 **73px**(一行 4 字)、行高最高 **1188px**;表还向右戳出 88ch 正文列 170px。owner 截图像素分析+复现页探针双对照坐实 |
| 实现 | MarkdownViewer CSS 两条:①`th/td code` 允许 `overflow-wrap:anywhere`(与 break-word 的本质差:anywhere 塌缩 min-content 尺寸→列宽恢复正常分配);②`table` 改 `display:block;max-width:100%;overflow-x:auto`(GitHub 同款:表永不戳出正文列,病态宽表就地横滚,不再推动整个阅读面)。正文行内代码、小表渲染零变化(表1/表3 列宽逐像素不变) |
| 量化 | 大表列宽 400/408/**73**→90/381/**240**;最高行高 1188→**250px**;表右缘=正文列右缘(906/906);整页 scrollWidth=clientWidth 无横滚。真 app(临时项目装 owner 原文件)实测与复现页逐项一致;§1/§2 两表截图亲验过(列均衡可读/纸感样式无损/无裁切) |
| 全档 | check 0/0+vitest 159/159+phase3 **PASS×2**(+5 守卫:md_table_box_scroll_capped[display block+max-width 100%+overflow-x auto 三值契约]/md_table_cell_code_breaks[anywhere]/md_table_within_measure[表右缘≤列右缘+1]/md_table_no_pane_hscroll/md_table_text_col_not_sliver[长中文列≥150px,旧态 73 即红];夹具现场建/断完即删);cargo 免跑(Rust 零改动)+freeze-guard 免跑(未触树/watcher 域) |
| 版本 | 0.8.27 三处 bump;updates=exp 0.8.27(publish,staged 0.8.26→publishing 干净;exe UTF-16 核 0.8.27 FOUND/0.8.26 absent;json 无 BOM);owner 验收路径=按钮亮→Update→自动重启→重开报障的 testing.md:三张表列宽正常、中文不再挤成竖条、表格不超出正文列 |

#### 0.8.28 定位框按名搜索补齐(2026-11-10,owner 报障「搜 client-runtime-delivery-closeout.md 搜不到,必须给完整路径 docs/specs/designs/…」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | 不是 bug 是**缺件**:放大镜对话框(spec-017)把一切输入当**路径**从项目根逐段走查,裸文件名只在根目录找 → 根下无此名=「路径不存在」。V1.5 §148(P1)「Quick Open/按文件名搜索项目文件」从未实现;§149 定的管线(不建常驻索引/按需枚举/应用忽略规则/禁启动期全扫)即方案边界 |
| 实现 | 相对输入**路径走查失败→回退当前项目内搜索**(§149 管线):无分隔符=按名匹配(全等>前缀>包含>路径包含),带分隔符=按路径匹配(段边界尾缀>包含,「specs/designs/xxx.md」可搜);排序=匹配级→浅先→字母;**唯一命中直跳**,多命中对话框内嵌列表(名醒目+目录置灰,↑↓/悬停/Enter/点击,前 50 条+「多输几字」提示,收集上限 2000);零命中=「当前项目内没有匹配…」。绝对路径**永不搜索**(保留 0.8.25 分流报错);排除表照抄树隐藏目录并随「显示系统文件夹」放行。新代码:`file_tree.rs` `search_project_files`(spawn_blocking 先例+symlink 不下钻防环)、`locatePath.ts` 纯函数 `searchFallbackQuery`、`locateStore` 抽 `land()` 共享落点+瞬态 results、LocateDialog 结果列表、dict 改「定位文件」等 8 键 en/zh。内存账:零新增驻留(搜索结果随对话框关闭即弃,≤50 行;Rust 端只回命中行不回全列表,D15) |
| 全档 | check 0/0+vitest **163/163**(+4 fallback 纯函数:裸名/尾缀分隔符统一/abs→null/引号容错)+cargo **142/142**(+10:精确嵌套/ci+部分名/段边界尾缀/隐藏目录跳过+放行+dist-target 可搜/目录命中带旗/三级排序+深度字母平手/路径包含兜底/空态/limit+cap 截断/空查询)+phase3 **PASS×2**(+8 守卫:locate_name_search_unique_jumps[owner 原样复现,且首次走**放大镜按钮入口**]/partial_jumps/suffix_path_jumps/ambiguous_lists[2 行+首行=浅者]/enter_picks_highlighted/click_second_row/results_style[maxH+overflow-y+高亮底色+不出框+无横滚]/no_match_toasts;夹具现场建/断完即删);freeze-guard 免跑(未触 watcher/树渲染域) |
| 视觉 | 铁律 §2.3-6 视觉模型两轮:paper 一次过;glacier 首判「高亮对比度处于下限」→ 高亮行加**左缘 2px 强调色竖条**(inset,零布局代价,主题无关)→ 复跑+复验 PASS,无新缺陷 |
| 版本 | 0.8.28 三处 bump;updates=exp 0.8.28(exe VersionInfo 核 0.8.28;update.json 294B 无 BOM,Note 带说明);owner 验收路径=点侧栏放大镜→只输 `client-runtime-delivery-closeout.md`(不带任何路径)→Enter 直接跳到该文件;输 `closeout` 也跳;同名多份时出现列表点选;原完整路径粘贴行为不变 |

#### 0.8.29 MD 图片点击放大(2026-11-15,owner 增量需求「点击图片后弹出一个图片窗口,在这个窗口里把图片放大来看」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | 渲染视图点普通图片→暗面弹窗(居中,遮罩环/×/Esc 三路关闭)放大查看:工具栏 适应/100%/+/−/尺寸读数,滚轮缩放+放大后拖动。**缩放模型从 ImageViewer 抽成共享 `ImageStage.svelte`**(spec-021 D1,图片文件查看器同款手感,一处改两处同步;ImageViewer 重构为其使用者,行为由 phase3 既有守卫+新 actual-size 守卫钉死);弹窗数据=正文 img 已加载的 data URL(D2,零重读盘);`lightboxStore` 两字段瞬态槽(D6,关即清零,vitest 断言);MarkdownViewer `onLinkClick` 前置 img 分支(链接图走链接 D4/缺失图 naturalWidth=0 不弹 D5);光标 affordance img=zoom-in,a img=pointer;文案全复用 viewer.* 词典(D7,零新键,中文=适应/放大/缩小);app.css 新增 `--lightbox-veil/surface/ink` 三 token(D3,两主题共用同一暗面,照片查看惯例) |
| 全档 | check 0/0+vitest **166/166**(+3 lightboxStore 零驻留)+phase3 **PASS×2**(+6 守卫:md_lightbox_cursor_affordance/md_lightbox_opens_fit[src=被点图 data URL+无内联宽+五钮]/md_lightbox_actual_and_zoom[100%=natural±1px+−缩小+读数×]/md_lightbox_close_and_refit[遮罩环+Esc+重开回适应 D8]/md_lightbox_edges[链接图不弹+缺失图 inert]/image_file_viewer_actual_size[D1 重构同一性,logo.svg 120px];夹具现场建/断完即删);cargo 免跑(Rust 零改动)+freeze-guard 免跑(未触树/watcher 域) |
| 视觉 | 铁律 §2.3-6 截图×5 视觉模型逐张判:paper-fit/paper-actual/glacier-fit/zh-fit 四张一次过;glacier-zoomed 首判两条 ❌ 均证伪——「背景不蓝」=72% 暗遮罩压透后模型误读(theme attr=glacier+项目带 rgb(228,240,253)=glacier 色板原值,补探针实证),「未裁切」=我方提示词预期错(480×320@156%≈749×499 本就小于面板,不该裁;156% 读数模型已认 ✓),判 PASS |
| 版本 | 0.8.29 三处 bump;updates=exp 0.8.29(exe UTF-16 核 0.8.29 FOUND/0.8.28 absent;update.json 93B 无 BOM,Note 带说明);owner 验收路径=Update→自动重启→开任意带图 MD→点图片:弹暗色大图窗;滚轮/＋−/100% 放大;放大后按住拖动;点窗外暗环或 Esc 关闭 |

#### 0.8.29 图片弹窗返修(2026-11-16,owner 两报「看图窗口无法通过鼠标去移动」+「放大超 150% 多只剩数字变,画面一点不变」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | ①冻结=**flex-shrink 默认 1**:放大后的 img 是弹性容器子项,宽度一旦超过面板就被压缩回面板宽——诊断探针实证 477% 时 styleW=2289.6px 但 rectW=1230=面板宽;「从 ~150% 开始不变」=图片原始宽×1.5≈面板宽的那一点(与 owner 截图红框 300%+ 吻合)。此病自 spec-003 图片查看器起就潜伏,此前无人放大越过面板;0.8.29 守卫没拦住=V3 只断言了 100%(在面板内)与缩小方向,从未断言「长大越过面板」——守卫盲区即出门路径。②窗口移动=**缺件**:图片拖动平移本来可用(探针 translate 精确),owner 要的是拖动窗口本体 |
| 实现 | ①ImageStage `.stage img{flex-shrink:0}` 一条 CSS(共享组件,图片文件查看器同愈;fit 模式靠 max-width/max-height 本就不需要 shrink);②Lightbox 顶栏作拖动把手:pointer 捕获+视口钳制(横≥160px/竖≥顶栏高留在屏内,拖不丢)+每次打开回居中(重开复位 effect);顶栏 cursor grab/grabbing,按钮区域不触发拖动 |
| 对照 | 诊断探针 before/after:修复前 477% rectW=1230(钉死)→修复后 rectW=2290=styleW±0.4;窗口拖动 [24,24]→[-126,0](上边钳制正确生效);平移 +120/+60 精确(从舞台中心起拖——首版探针从旧图坐标起拖落在窗外,探针坑不是回归) |
| 全档 | check 0/0+vitest 166/166+phase3 **PASS×2**(+3 守卫:md_lightbox_zoom_grows_past_stage[rectW≈styleW±2 且>面板宽,0.8.29 出门根因的封口]/md_lightbox_drag_pans[拖 +100/+60 图随动]/md_lightbox_window_drag_by_bar[拖栏 +120/+60 窗随动+重开回 home±0]);cargo/freeze 免跑(前端两文件) |
| 视觉 | 铁律 §2.3-6 截图×2 视觉模型判全 PASS:477% 真实放大(中间局部+四边被裁,读数 477%)/窗口拖离中心(左上露遮罩环,面板完整) |
| 版本 | 0.8.30 三处 bump;updates=exp 0.8.30(staged 0.8.29→publishing;exe UTF-16 核 0.8.30 FOUND/0.8.29 absent;json 107B 无 BOM);owner 验收路径=Update→重开图片弹窗:①放大到 300% 甚至 800% 画面持续变大不再冻住;②按住顶部工具栏把窗口拖到别处;③关掉再开回到居中;④放大后按住图片拖动看细节照旧 |

#### 0.8.31 定位搜索扩到所有已打开的项目+搜索反馈行(2026-11-16,owner 报障「这个文档明明是存在的,为什么在 locate 里还是找不到呢」+开工令追加「搜索过程要有一个明显的反馈」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | **非匹配 bug,是范围缺口**:owner 在 QuantTrading 页签搜 `docs/skills/wrap.md`,该文件全 VibeCoding 仅存于 CodeAudit(磁盘扫描+失败截图树与 QuantTrading\docs 逐项吻合双证);0.8.28 按 D12 只搜当前激活项目,零命中提示「当前项目内没有匹配」未点名项目——owner 看不出"搜错了地方";owner 拍板「扩范围」。反馈缺口=搜索全程静默,终态才出底部 toast |
| 实现 | 当前项目零命中→`Promise.allSettled` 自动搜其余已打开页签(同一可见性规则与上限,坏根跳过+diagEvent):跨项目唯一命中直接切页签落地(复用绝对路径跨项目管线),多命中列表行带「项目名 · 目录」,全零命中 toast 改「所有已打开的项目里都没有匹配」;对话框内新增「正在搜索…」反馈行(旋转指示,提交即显终态即隐,Go 同期置灰,prefers-reduced-motion 停转);Rust 零改动(search_project_files 本就按任意 root 单调)。当前项目有命中时行为与 0.8.28 完全一致(零回归),仍零驻留(结果瞬态关即弃) |
| 全档 | check 0/0+vitest **171/171**(+5 mergeProjectSearches:页签序打标/合并后重截断/截断上抛/跨项目同名两行/空合并)+cargo 免跑(Rust 零改动)+phase3 **PASS×2 连跑**(**165** 守卫,+4:locate_cross_project_unique_switches[owner 场景原样:唯一命中跨项目切页签+开文件+树行选中+反馈行亲见]/locate_cross_project_list_names_project[跨项目多名列表行带项目名+点行落他项目]/locate_searching_feedback_deep_jump[20 层深链落点期反馈行在+跳转完成]/locate_no_match_names_all_open_projects[toast 点名 any open project]);freeze 免跑(未触 watcher 链) |
| 视觉 | 铁律 §2.3-6 截图×3 视觉模型判全 PASS:跨项目列表 paper/glacier(行带项目名+高亮行清晰)/搜索反馈行 glacier(转环+文字可读无遮挡)。**两轮首判 FAIL 均证伪=探针取景错**(同 0.8.29 先例):①glacier 列表截到的是"项目内列表"(⑩落地后忘切回主项目,项目内列表按设计不带项目名);②反馈行截图晚于飞行结束(10 层深链窗口短于截图时延,加深到 20 层后捕获)——修探针复跑复验 PASS |
| 版本 | 0.8.31 三处 bump;updates=exp 0.8.31(staged 0.8.30→publishing;exe UTF-16 核 0.8.31 FOUND/0.8.30 absent;json 113B 无 BOM,Note 带说明);owner 验收路径=Update→自动重启→①在 QuantTrading 页签点放大镜输 `wrap.md` 或 `docs/skills/wrap.md`→Enter:自动切到 CodeAudit 页签并打开该文件,输入到出结果期间框内有「正在搜索…」转环反馈;②搜每个项目都有的名字(如 testing.md)→行为与以前一致(当前项目直跳);③搜哪都没有的名字→提示「所有已打开的项目里都没有匹配…」 |

#### 0.8.32 定位搜索提速:并行枚举+重试即取代+进度计数(2026-11-17,owner 报障「这个文件搜索特别慢,大概得半分钟,搜个文件不至于吧」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | **量,不是病**:owner 真实打开集 7 页签全量枚举 **1,276,578 条**(python 单线程 27s,与"半分钟"吻合)——MyProxy 83.8万(state/+data/ 运行时数据)、QuantTrading 35.5万(test_outputs/ 等)、WordsStudy 5.2万(.artifacts/)。这些机器生成目录不在隐藏表(表只收 .git/node_modules 等 9 个通用名),树里懒加载从不显形,0.8.31 跨项目 sweep 是第一个全量枚举者。**gitignore 路不通**(三大重仓仅 .artifacts/market_data/settings 被 ignore,省不到 2%)→正解=纯提速,结果语义零变化 |
| 实现 | ①Rust search_level 走查段改 **std 作用域线程工作队列**(线程=available_parallelism 夹 1–8,零新依赖;先举目录后合并,Condvar 终止=队列空且 active==0;输出确定性靠既有 rank/depth/rel 全序排序;cap/truncated 合并时套用=串行契约原样)。②前端 inFlight 门→**gen 取代**(飞行中新 Enter 不再被静默吞——owner 感知的"按了没反应"一半是它;close 即取消,旧代结果 unheard)。③反馈行 sweep 阶段显示 **k/n** 进度 |
| 实测 | release 预热口径(ignored 计时测试逐项目):MyProxy 13.6s→**2.59s**,QuantTrading 11.2s→**1.93s**,WordsStudy 1.4s→**0.63s**;sweep 各页签并行,墙钟≈最慢页签。冷盘首搜仍更高(Defender 首触扫描,IO 本性),有 k/n+可取代兜底 |
| 全档 | check 0/0+vitest **174/174**(+3 supersede:二次 Enter 取代/close 取消/进度计数)+cargo **146/146**(+4 并行守卫:宽树命中集不丢不造+排序契约/并发 cap 与 limit/恰好 cap 不标截断/平目录与空根终止;首跑照出守卫自身坑=拿 limit50 辅助比 108 命中集,改直调大 limit)+phase3 **165 PASS×3 连跑**(0.8.31 守卫原样照跑=零回归)+freeze/update-watch 免跑(未触 watcher/updater);计时测试入库 #[ignore] 手跑口径 |
| 视觉 | 反馈行 k/n 计数 glacier 截图视觉模型 PASS(实拍 2/2,转环+文字+计数无重叠无裁切) |
| 版本 | 0.8.32 三处 bump;updates=exp 0.8.32(exe UTF-16 核 0.8.32 FOUND/0.8.31 absent;json 123B 无 BOM);owner 验收路径=Update→自动重启→①重放报障场景:开着多项目搜一个哪都没有的名字→反馈行显示 k/n 且几秒内出「所有已打开的项目里都没有匹配」;②搜索中途直接改词再回车→立刻按新词搜,不再"按了没反应";③原有定位/搜索行为照旧 |

#### 0.8.33 关机弹窗防护:会话结束不再拉 git(2026-11-18,owner 报障「重启时 Git 窗口关不掉」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | **0xc0000142=关机窗口拉子进程的确定性症状**:System 1074=17:11:40 发起重启,17:12 关机屏上骑 `git.exe - Application Error (0xc0000142)` 框;本项目存在全机唯一「文件变化→自动拉 git」后台链(watcher→refreshGitNow→git_snapshot→spawn)且零关机闸——MyProxy 应用也在被关名单里,退出刷文件即触发。归因未实锤(应用数据目录当日零写入,在跑与否无从证明;ZCode 亦在关机名单且常拉 git;MyProxy 应用排除——git 调用全在 tools/tests);另一 AI「17:11:38 保存」复核不到来源,不作依据。判:归因不闭环也修,修完复发即反证他方 |
| 实现 | git.rs 一处:spawn() 拆 spawn_gated(gate, args)(spec-022 D1 全部 git 子进程唯一出口);gate=session_ending()=Windows 直 extern GetSystemMetrics(SM_SHUTTINGDOWN=0x2000),非零→返回普通 Err(D3 非 NotFound,绝不误报"git 未安装";§20 零持久化→下次启动全量重读,无脏状态);零新依赖;判定→spawn 微秒级竞态残留记档 spec-022 §四 |
| 全档 | check 0/0+vitest 174/174+cargo **149/149**(+3:gate 拒绝且未建进程/Err 非 missing 分支/真机非关机态 gate 常开)+**git-suite 33/33×2 连跑**(凡动 git.rs 必跑)+**watcher-freeze-guard PASS**(0/83 无响应,git_snapshot 路径发版前必跑)+**phase3 165 PASS×2 连跑**零失败;freeze/update-watch/pdf 免跑(未触 ActiveViewer/updater/PDF) |
| 版本 | 0.8.33 三处 bump;updates=exp 0.8.33(staged 0.8.32→publishing;exe UTF-16 核 0.8.33 FOUND/0.8.32 absent;json 144B 无 BOM);**owner 验收路径=V4(人工,无法程序化复现关机)**:软件开着+激活项目有文件活动时真实重启一次→不再出现 git.exe 错误框;平时 git 徽标/面板/刷新照旧;若重启仍弹 git.exe 错误框→归属 ZCode 等他方,回报即查 |

#### 0.8.34 标题栏版本号:左上角名字旁边显示版本(2026-11-18,owner 需求「你在软件左上角的名字旁边加一个版本号吧,这样能看到」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | `services/appTitle.ts` 纯函数 `titleWithVersion`(spec-023 D3:blank/unknown 退裸名)+App.svelte onMount 取 `app_version` 拼「AI Project Viewer <版本>」**同串**写 `document.title`+原生 `getCurrentWindow().setTitle`(D2:DOM 可断言=原生标题代理;任务栏悬停同显);tauri.conf 静态标题不动(D1 零第四处版本号,发版自动跟随) |
| 全档 | check 0/0(施工中照出重复 import 即改,工具链自证)+vitest **177/177**(+3 三态:正常拼/空串退裸/unknown 退裸)+phase3 **166 PASS×3 连跑**(+1 `spec023_title_carries_version`:document.title 与仓库 tauri.conf.json version 全等;守卫首版误插 playwright with-block 外致 page 已关,挪进块内即绿——**零产品改动**);cargo/git-suite/freeze/update-watch/pdf 免跑(Rust 零改动/未触 git、updater、ActiveViewer、PDF 域) |
| 版本 | 0.8.34 三处 bump;updates=exp 0.8.34(staged 0.8.33→publishing;exe UTF-16 核 0.8.34 FOUND/0.8.33 absent;json 111B 无 BOM);owner 验收路径(V3 人工):Update→自动重启→左上角标题栏=「AI Project Viewer 0.8.34」,任务栏悬停同显;以后每次升级数字自动跟 |

#### 0.8.35 标题栏版本号返修:权限拒绝被静默吞,守卫的 DOM 代理照绿(2026-11-18,owner 截图报障「没看到版本号啊??」;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | **0.8.34 发出去就是坏的**:原生 `getCurrentWindow().setTitle()` 是改动类窗口命令,`core:default` **不含** `core:window:allow-set-title`→调用被 Tauri v2 权限系统拒绝→`.catch(() => {})` 静默吞→原生标题栏不动;而 phase3 守卫断的 document.title 是纯 JS 不走权限,**照绿放行**(「同串双写=可断言代理」在权限边界分叉,lessons L66)。活体对照:0.8.34 探针枚举 pid 窗口=真主窗口光名字/DOM 带版本;**干预实验实锤**:加权限重建→原生主窗口当场='AI Project Viewer 0.8.34' |
| 修三件 | ①capabilities/default.json 授 `core:window:allow-set-title`;②setTitle 失败不再静默——diagEvent 留痕;③守卫升级**双断言**:win32 GetWindowTextW 枚举 pid 窗口按「AI Project Viewer」前缀过滤(排除 -siw 垫窗/IME)直读**原生**标题=主断言,DOM 全等=副检(spec023_native_title_carries_version / spec023_dom_title_carries_version) |
| 全档 | check 0/0+vitest 177/177+phase3 **167 PASS×3 连跑**(+1 净增:双守卫取代原 DOM 单守卫);cargo/git-suite/freeze/update-watch/pdf 免跑(Rust 逻辑零改动/未触其域) |
| 版本 | 0.8.35 三处 bump;updates=exp 0.8.35(staged 0.8.34→publishing;exe UTF-16 核 0.8.35 FOUND/0.8.34 absent;json 135B 无 BOM);owner 验收路径:Update→自动重启→**左上角=「AI Project Viewer 0.8.35」**(这次原生标题直读断言过,不是 DOM 代理)+任务栏悬停同显 |

#### 0.8.36 图片实际缩放比例与平滑缩放(2026-12-02,owner 截图报障「当前显示比例错误+点加号暴跳+步长过大」,spec-024;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 根因 | `ImageStage.svelte` 在 `fit` 模式下靠 CSS `max-width/max-height: 100%` 缩放但从未计算实际倍率,`zoom` 始终硬停 `1`;两处工具栏(ImageViewer/Lightbox)在 Fit 下藏掉百分比只剩静态 `100%` 按钮(且 `100%` 高亮条件写 `mode==="actual"` 致 200%/60% 也误亮);`zoomBy(1.25)` 从 `1` 起算导致 ~50% 下点 `+` 一步跳 125%(放大 ~2.4 倍)、点 `−` 跳 80%(反而放大) |
| 实现 | 新纯函数 `services/imageZoom.ts`(fitScale/effectiveScale/stepZoom×1.15/超大图 <10% 下限放宽/formatZoomPercent/isActual100Active,D1–D5)+共享 `ImageStage` 挂 `ResizeObserver` 实时追踪容器尺寸(卸载即断,零常驻内存)并在离开 Fit 时以 `fitScale` 为基数增减+`ImageViewer`/`Lightbox` 两处加减号右侧常显 `.zoom-pct`(`tabular-nums` 不抖动)并修 `100%` 高亮(owner 拍板选项 A 等比 15%) |
| 全档 | check 0/0+vitest **183/183**(+6 `imageZoom.test.ts`)+phase3 **170 PASS×3 连跑**(+3:2320×1682 大图 `image_file_viewer_fit_scale_and_step`/`image_file_viewer_fit_scale_tracks_resize`/`md_lightbox_fit_scale_and_step`;既有 `md_lightbox_zoom_grows_past_stage` 点击次 7→10 适配 1.15 步长;首跑照出测试脚本手写 `.tree-row` 误用现改 `tree_row()` 即绿,零产品改动);视觉终审 **4/4 PASS**(offscreen 实拍 paper Fit 41%/paper + 48%/glacier 100%/lightbox Fit 43%);cargo/git-suite/freeze/update-watch/pdf 免跑(Rust 零改动/未触其域) |
| 版本 | 0.8.36 三处 bump(+Cargo.lock);updates=exp 0.8.36(staged 0.8.35→publishing;exe UTF-16 核 0.8.36 FOUND/0.8.35 absent;json 175B 无 BOM);owner 验收路径:Update→自动重启→重开 2320×1682 图:工具栏 `+`/`−` 右侧常显真实比例(~50% 多)、点 `+` 平滑涨 15%、点 `−` 正常缩小、点 `100%` 回到原尺寸且仅 100% 时亮,MD 点图弹窗同效 |

#### 0.8.37 项目页签等宽与标签条滚动(2026-12-05,owner 截图需求「我想把顶部标签栏改成等宽样式…」,spec-025;已发体验渠道,owner 当日验收通过)

| 档 | 结果 |
|---|---|
| 需求 | 标签宽度统一(参考能完整显示 QuantTrading 的宽度)/超长显示省略号/悬停完整显示标题;owner 拍板 160px + 状态图标右对齐 + 文件页签行不动 + 文件条藏滚动条+滚轮横滚 |
| 实现 | `ProjectTabs.svelte`:`.tab` `flex: 0 1 160px` + 显式骨架下限 73px(由 `--tab-pad/--tab-gap/--tab-avatar/--tab-icon` 算出,lessons L53)+ `.tab-name` `flex: 1 1 auto; min-width: 0` 省略号 + `title`=名称⏎路径 + 条藏滚动条+滚轮横滚;`FileTabs.svelte` 条藏滚动条+滚轮横滚(宽度规则不动);新 `services/tabStripScroll.ts`(两条共用,无状态零驻留);`UpdateButton` 与加号 `flex-shrink: 0`;`app.css` html 藏滚动条——**0.7.18 记在账上的三处 `scrollbar-width: none` 当时从未入库**(提交 1078c9c 无任何样式文件,lessons L54),本轮恢复并补常驻守卫 |
| 顺手修 | **未激活过的项目页签启动后无 git 图标**:`gitStore.projectGitState` 新建对象后原样返回,而 `$state` 仓读回的是代理→`fetchInto` 的身份核对丢弃每个项目**第一次**取数(只有激活项目靠切入时的二次取数恢复);修=新建后从仓读回。磁盘核对 owner 的 MyProxy(3 处)/WordsStudy(116 处)未提交改动此前不显示 ●;守卫 `git_indicator_lands_without_activation` 修前不过、修后 PASS。诊断绕路:先用 vitest「证伪」了正确假设——vitest 里 `$state` 不走代理,这类 bug 单测永远绿(lessons L52);最终靠 `debugHook` 快照新增每项目 git 状态、读真实实例定案 |
| 全档 | check 0/0+vitest **183/183**+phase3 **188 PASS×3 连跑**(+18:新守卫模块 `spec025_tabs.py`,独立三实例 3/10/30 个项目,套件末尾自动调用)+recent 21/21(含页签拖拽换位 6 条)+acceptance-r3 8/8+git-suite 33/33+update-watch 4/4+watcher-freeze-guard PASS(83 次采样 0 次无响应);视觉终审 **8/8 PASS**(双主题 × 3 签/10 签 × 全窗+顶带,逐张看图:等宽/省略号/图标右对齐/三条无滚动条/无重叠裁切)。两处失效测试基建同轮修复并**首次实跑通过**(acceptance-r3:迁移前旧路径+自起进程→仓内路径+aivlaunch;visual-check-014:旧标题精确匹配+退役主题名→main_window_of+paper/glacier,出图 8 张)。未跑:pdf-suite/cargo/benchmark(未触 PDF 域、Rust 零改动、全量基准须 owner 批) |
| 实测边界 | 1280px 窗口、隔离实例:owner 现有 7 个项目名各签 160(名字区 87px 带 git 图标 / 107px 不带),**AgentCopernicus(98.6px)与 ListeningMaster(91.0px)显示省略号**,QuantTrading 加粗 80.8px 放得下;**第 8 个项目起**每签缩到 146px,QuantTrading 也开始省略号;10 签各 117px 不滚动;**16 签**(各 73.1px)仍不滚动且 + / Update 完整可见;**17 签起整条滚动**(Update 基本滚出视野,只露 3px;+ 仍露在右缘)——既有结构,未改 |
| 版本 | 0.8.37 三处 bump(+Cargo.lock);updates=exp 0.8.37(staged 0.8.36→publishing;exe UTF-16 核 0.8.37 FOUND/0.8.36 absent;json 275B 无 BOM);发布即点亮实测:owner 运行中的 0.8.36 当场 Update 按钮转可用并带新 note(只读直连核对)。owner 验收路径:Update→自动重启→看顶栏:等宽、长名省略号、悬停两行提示、文件条下无滚动条且滚轮能左右滚;**悬停提示是系统原生提示,截图拍不到,须 owner 亲手看**。**owner 当日验收通过**(原话「已经更新了,就这样吧」;只读实核:安装目录 exe 版本串 0.8.37、0.8.36 absent,运行中实例 17:28 重启;同句定名字保持居中=spec-025 D8) |

#### 发布前源码闸(2026-12-05,owner 拍「加」;工具改动,不随版本,未发版)

| 档 | 结果 |
|---|---|
| 起因 | 0.7.18 的滚动条修复只存在于工作区、从未进 git(当天提交只有文档+版本号+发布脚本),两个月后原样回归(lessons L54)。闸=`publish-experience.ps1` 在构建之前查 `git status --porcelain -- <构建输入>`,非空即拒发并点名文件;构建输入=`src/ src-tauri/ public/ index.html package.json pnpm-lock.yaml vite.config.ts svelte.config.js tsconfig.json`(与 `aivlaunch._assert_fresh_build` 同一口径,多查整个 `src-tauri/` 与锁文件);**文档不查**——账本在发布之后记 |
| T1 新增文件未提交 | `src/__gate_probe.txt` → 拒发(exit 1),提示点名 `?? src/__gate_probe.txt` |
| T2 改动未暂存 | `tsconfig.json` 末尾加一行注释 → 拒发(exit 1),点名 ` M tsconfig.json`(=0.7.18 事故的形状) |
| T3 已暂存未提交 | 同一改动 `git add` 之后 → 拒发(exit 1),点名 `M  tsconfig.json` |
| T4 源码干净、文档脏 | 另一会话 18 个未提交的文档文件在场,`-CheckOnly` → 放行(exit 0,1.1s,不构建):「source gate: clean at commit 5e3bbe9」 |
| T5 不带开关实跑 | 过闸 → 打印「building from commit 5e3bbe9」→ 完整构建(118s;target-exp 的 exe 18:04:15 新生成)→ 停在既有的同版本拒发(「version 0.8.37 was already published」)。**owner 的 updates 目录前后 md5 一致**(exe 44be972a…、json 21fe1b2b…),未发布、未打扰;owner 实例 PID 32380 不变 |
| 误拦实测 | 收拾 T2/T3 时 `git checkout -- tsconfig.json` 把工作区换行符 LF→CRLF,改回 LF 后 git 因缓存的大小不一致把它列为已修改(`git diff` 为空),闸照着拒发(按设计:它读的就是 git 的状态清单);`git add tsconfig.json` 清掉且零暂存。处置办法已写进拒发提示(lessons L55) |
| 解析与编码 | PS 5.1 解析器 0 错;新增行全 ASCII(lessons L2:无 BOM 的 .ps1 含非 ASCII 会被按 GBK 误读);顺手把同版本拒发提示里的长横线换成 ASCII(实跑时显示成「鈥?」) |
| 必跑套件 | update-watch-suite **4/4 PASS**(§3 规矩:凡动发布脚本必跑;23s) |
| 边界 | 闸只拦「改了没提交」,拦不住「没改」和「改错」(那两样靠行为守卫);只管体验渠道脚本,**正式安装包(手敲 `pnpm tauri build`)不经过它**;构建输入是白名单,新增构建输入位置要手动加进脚本 |

#### 0.8.38 Markdown 待办清单排版(2026-12-06,owner 截图提问「分析一下这个文档,在阅读器里显示的表格形式不对,是作者写法错了还是渲染的问题?」→看过对照图拍「A 开工」,spec-026;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 结论 | 渲染问题,作者没写错——那段是九行待办项不是表格(同文档真正的两张表渲染正常)。根因=0.7.23(2026-10-14,commit 9bd0c31)纸感改版给 `.task-list-item label` 设了 `display:flex`,而 `markdown-it-task-lists`(`label:true`)把**整条**待办项内容包进同一个 label → 粗体/链接/文字段各成一个 flex item,宽度不够时按内容长度同比压缩;带格式的待办项必中,纯文字的正常(夹具只有两条纯文字项,守卫只查光标与 pointer-events,所以七周多没暴露) |
| 诊断 | 读源码 + 无头对照实验(owner 真实文件 + 阅读器真实渲染输出 + 已发布样式表 `dist/assets/index-*.css`,自变量=label 的 display):现状第 1 条拆成 6 块,`<strong>进度</strong>` 19px 宽(一字一行)、`<a>故障回放</a>` 19×141px;只覆盖 `label{display:inline}` 即恢复。波及面粗扫(各项目 git 已跟踪 `.md`):含待办项的文档 68 份里 56 份带格式(82%)、637 行 |
| 实现 | `MarkdownViewer.svelte` 样式:`.task-list-item` 上定义 `--task-box: 15px`/`--task-gap: 8px`,label 改 `display:block` + 悬挂缩进(`padding-left` + 负 `text-indent`,同源于这两个变量,D1/D2);label 内块级后代 `text-indent: 0`(D4);直接子级嵌套清单同偏移(D3);复选框 `margin: 0 var(--task-gap) 0 0`(去掉 `flex: none`);已勾选项里的链接 `color: inherit` + 下划线随 `currentColor`(R3,此前链接保持深色)。**施工中修订(D6)**:`markdownRender.ts` 加 core 规则 `task-list-trim-separator` 去掉复选框后的分隔空格——插件保留「`[ ] `」里那个空格,旧 flex 会丢弃该纯空白节点,改行内后它显形:首次干跑量测文字距复选框 11.8px 而非设计的 8px、折行比首行文字左偏 3.8px(15px 字号),静态页原型截图肉眼看不出。**首轮视觉终审后并入两处对齐修正**(终审 PASS,另报两处既有小偏差;按铁律先量测再动手):①勾选标记 `:checked::after` 改绝对定位——它原是框内的普通内容块,给已勾选的框带来自己的文字基线,比未勾选的框低 1.5px(0.7.23 起就有;偏移按内边距边写 `top: -2px; left: 1px`,对勾停在原位——第一版误按边框外沿写,对勾右下各移 1.5px、尖端顶到框底边,放大 8 倍新旧对照量出后改正);②嵌套在清单里的待办项 `margin-left` 改 `calc(-1*(--task-box + --task-gap))`——其文字此前比同级圆点的文字靠右 2px(清单缩进 1.6em 对待办项左移 1.4em 的常量差),现与圆点文字同一起点,顶层待办项不动 |
| 全档 | check 0/0+vitest **184/184**(+1 去分隔空格用例)+phase3 **201 PASS×3 连跑**(+13 `md_task_*`:label 块级/行内片段同行无硬间隔/粗体不被压/折行悬挂对齐/嵌套清单对齐/嵌套待办文字对齐圆点/松散清单/勾选整条变淡/勾选框同行等高/对勾位置钉在原位/只读光标/窄窗 760px 栏内折行无横滚/旧规则注入必红且撤掉后恢复)+acceptance-r3 8/8(含待办项光标两条);**owner 真实文件只读副本**(`MyProxy/docs/roadmap.md`)在真实构建的离屏实例里核过:9 条全部块级流式、零窄栏零挤压、文字起点一致(434px);视觉终审三轮(视觉模型看三图:paper/窄窗/glacier):首轮 PASS,并报两处小偏差(→ 两处对齐修正);第二轮(对勾偏移写错的那次构建)PASS 带小偏差——两处已解决(偏差 0 像素),另报对勾偏低、尖端贴底边(= 同一时间补量查出的那处,已改);第三轮(最终构建)PASS 带小偏差——渲染全部达标,对勾完整在框内(四边留白 左 2.7–3.3 / 右 5.3 / 上 5.3 / 下 1.3px,修前一直以来的位置,不动);终审另标「说明里的两条内容图里没有」待确认——核对夹具源码,是给它的条目说明写错(实际 7 条顶层 + 1 条嵌套),渲染没丢内容;cargo/git-suite/freeze/update-watch/pdf/benchmark 免跑(Rust 零改动/未触其域/全量基准须 owner 批) |
| 守卫自检臂 | 守卫首跑照出三类问题,全在守卫自己与一行真实细节上:①探针把复选框当成第一个文字块(误报 3 条)→ 内容块剔除 input;②「粗体被压」判据在窄窗下误伤正常折行(粗体两字正好在行尾断开)→ 改为「多行 且 有行在还剩 >1 个字宽时就断」;③上面那条分隔空格(D6)。④首轮视觉终审报的两处(模型口供 3px/4px,页面内量测 1.5px/2px——再次印证像素级问题以量测为准,lessons L51)→ 修产品并各加一条守卫。⑤补量「对勾位置不变」这条注释时查出偏移的参照边写错(绝对定位从内边距边算,不是边框外沿;对勾右下各移 1.5px、尖端顶到框底边)→ 先加守卫 `md_task_tick_keeps_its_place`、在有问题的构建上跑出红(`tick-moved:absolute/4/1`),再改产品。自检臂=把 0.7.23–0.8.37 的规则原样注入页面,同一组判据必须在 label/硬间隔/粗体/折行四处同时变红,撤掉后恢复干净——每轮跑都证明守卫没瞎 |
| 版本 | 0.8.38 四处 bump(package.json/tauri.conf.json/Cargo.toml/Cargo.lock);**已发体验渠道 2026-12-07 00:21**(publish-experience:源码闸 clean at b6cc443,staged 0.8.37→0.8.38;核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 的 exe UTF-16 版本串含 0.8.38、不含 0.8.37,update.json 231B 无 BOM);owner 验收路径:Update→自动重启→重开 `MyProxy/docs/roadmap.md`:「交付顺序与验收」显示为正常清单(复选框一列,粗体与链接在行内,折行对齐到文字起点);再看任意带勾选清单的文档,已勾选项里的链接随整条变淡 |

#### 0.8.39 快捷方式 Run:.lnk 点了能像 exe 一样启动(2026-12-17,owner 截图报障「这种点 link 文件应该和点 exe 文件一样,都是应该我可以在在点击这个按钮应该能够启动的」→ 诊断+方案呈报 →「开工」,spec-027;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 结论 | 死路,不是按钮坏:三处叠加——`.lnk` 没有专门通道,落进通用「二进制文件」卡片;卡上唯一的按钮走的默认打开通道对它禁用(spec-012 M11/D4,提示「right-click … use Run」);菜单分型把它归 textLike,**右键里没有 Run**。exe 的通道=信息卡 Run→信任闸→`run_project_executable` |
| 诊断 | 读代码坐实。**现场**:owner 的 `口述评阅.lnk`→`C:\Users\wzzpk\.conda\envs\pywork\pythonw.exe -B -X utf8 scripts\review.py`(目标在项目目录之外→不能「解析出目标再按 exe 启动」);VoicePrompt 已信任;体验版 state 里该页签持久化为 `binary` 且是激活页签。**可行性探针**(静默:wscript //B 写标记文件;ctypes 同款 CoInitializeEx(MTA)+ShellExecuteW):rc=42 成功,参数与工作目录都取自快捷方式;3 轮 1049/433/344 ms(首跑冷态 2689 ms),对照直接启动同一 exe 27/25/90 ms——慢在 Windows 解析快捷方式 |
| 实现 | Rust `run.rs`:新语义命令 `run_project_shortcut`=`resolve_shortcut`(存在·是文件·.lnk·路径闸,纯校验)→`launch_shortcut(lnk, dry_run)`(干跑闸);`handoff.rs` 把 `open_associated`/`e2e_dry_run_is_active` 放开为 pub(crate),**禁用名单不动**;前端 `viewerType.ts`(`isShortcutName`——.lnk 并入「executable」页签类型;`rederivePersistedViewerType` 恢复重判)/`menuKind.ts`(.lnk 归 exe 类)/`handoffMenu.ts`(Run 按扩展名分流)/`ExecutableInfoViewer.svelte`(类型标签「Windows Shortcut」+Run 分流)/`tauri.ts`/`dict.ts`/`rustErrors.ts`/`tabsStore.svelte.ts`(`restoreTabs` 重判)。决策表 D1–D8 与两处实现差异见 spec-027 §四/§六 |
| 全档 | check 0/0+vitest **189/189**(+5)+cargo **153/153**(+4;1 ignored 为既有)+phase3 **209 PASS×2 连跑**(+8:套件内 `spec027_lnk_*` 5 条——菜单集合==exe/信息卡/未信任自动取消/已信任干跑/文件点前消失→居中报错;末尾独立实例 `spec027_lnk.py` 3 条——旧页签升级/真二进制对照不变/恢复出的卡上点 Run 干跑)+acceptance-r3 **8/8**+recent-suite **21/21**(含 `recent_restart_persists`,覆盖会话恢复路径);git-suite/freeze-guard/update-watch/pdf/benchmark 免跑(未触其域;全量基准须 owner 批);`run-live-check.py` 未跑(它会开真控制台窗,exe/脚本的启动代码本次未动) |
| 真启动 | 套件里所有启动都是干跑,证不到「最后真有进程起来」——另跑 `lnk-live-check.py`(不带 AIV_TEST_PROJECT,干跑闸关;隐藏实例,目标=无窗口 wscript 只写标记文件)两遍全 PASS:点 Run 后 **2789 ms / 1165 ms** 目标执行(冷启动;Windows 解析快捷方式的耗时),按钮回到可点的 Run,无弹窗无 toast |
| 视觉终审 | 视觉模型看三图(整窗/卡片裁图/右键菜单;最终构建,2560×1600,DSF 2):A 信息卡 PASS(两钮 400×71 设备像素等宽同线、文字无裁切、路径两行左对齐、卡片居中左右留白差 2 CSS 像素)/B 右键菜单 PASS(Run 与相邻条目同样式、4 条分隔线完整、无裁切)/C 无其它缺陷;总判 PASS。它列的 4 条「待确认」逐条核过都不是缺陷:①菜单在指针处打开、盖住行下半(既有定位,我给的说明写得不准)②「Up to date」按钮贴窗口右缘(0.8.21 起的既有外观,不在本次范围,记 handoff)③侧栏右缘 2px 色带(既有 chrome)④README 行是 Markdown 图标(既有图标族,我给的说明写错) |
| 守卫自检臂 | 守卫首跑照出三类问题,**没有一类是产品缺陷**:①套件内卡片守卫的竞态——上一条守卫留下的 exe 卡还在屏幕上,`wait_for_selector(".stat-card …")` 立刻满足,读到的是 demo.exe 的卡(首轮 208/209);更要紧的是后两步「点 Run」在信任态下照样 PASS,看不出点的是哪张卡,而 exe 卡的 Run 没有后端干跑闸(`run-live-check.py` 需要真启动)→ 修=`open_file("demo.lnk")` 等页签身份 + `click_lnk_run()` 点前验明「激活页签是 demo.lnk 且卡含 Windows Shortcut」,不是就记 FAIL 并跳过点击(lessons L59);②独立实例的「无 toast」断言被启动时的「✓ … updated」提示撞上 → 先等提示自动消失(**当时归因给监听器,归因错了:真因是产品缺陷,0.8.40 查清并修,见下一条与 lessons L61**);③对照页签文案:重启恢复的二进制页签显示「Cannot display this file.」而非「Binary file — not shown as text.」——既有缺陷(恢复时丢了运行期字段 `unsupportedReason`),不属本次,记 handoff 挂账(**0.8.40 查清是"原因+大小+启动误报"一窝,一并修**)。另:排队时自己踩的坑——停掉的后台队列内层脚本没跟着停,与后来的队列各起了一轮第 3 轮,互相清对方的测试实例(孪生那个当场崩;正式那个在清扫之后才启动、独占调试端口,日志 209 PASS 有效);教训=停后台任务后核对内层脚本是否还活着 |
| 环境 | pywork 里 **reportlab 缺失**(`import reportlab` 报 ModuleNotFoundError,2026-12-17 实测)→`make-fixtures.py` 导入即失败、PDF 夹具无法重建;本轮的 handoff 夹具(`demo.lnk`/`demo-lnk-target.vbs`)是绕过导入直接调用函数建的。装回与否待 owner 定 |
| 版本 | 0.8.39 四处 bump(package.json/tauri.conf.json/Cargo.toml/Cargo.lock);**已发体验渠道 2026-12-17 20:21**(publish-experience:源码闸 clean;staged 0.8.38→0.8.39;核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 的 exe UTF-16 版本串含 0.8.39、不含 0.8.38,update.json 262B 无 BOM);owner 验收路径:Update→自动重启→原先钉着的 `口述评阅.lnk` 页签变成信息卡(类型 Windows Shortcut)→点 **Run**→评阅程序窗口出现(首次约 1–3 秒,期间按钮显示 Running…);右键该文件→菜单里有 Run |

#### 0.8.40 挂账清零:重启后的信息卡字段与启动误报、Update 按钮留边、exe Run 干跑闸、测试依赖(2026-12-17,owner「已update,我看你提到几个已知的问题与技术债,那你现在就全部处理掉」;spec-027/019 增量,V1.5 §205;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 结论 | 0.8.39 汇报里的四件挂账:①reportlab——已装回,pillow 退回原版本,夹具脚本改为用到才导入;②重启恢复的卡片丢字段——查清是**一窝三处**(原因文案 / 大小 / 启动误报「已更新」),一并修;③Update 按钮贴窗口右缘——项目条末尾留 12px;④「20:01 前后有没有黑窗」——owner 未答;守卫侧做了结构性收口:exe 的 Run 加后端干跑闸,此后测试里守卫误点也弹不出窗。0.8.38 / 0.8.39 / 0.8.40 三版都等 owner 的验收原话 |
| 诊断(②) | 三处同根:大小、修改时间、「为何不能预览」都是只在运行期存在的字段(不入状态文件),恢复页签时没有任何代码补回。读代码 + 对照实验坐实:(a) 二进制/超大卡重启后落到 `UnsupportedViewer` 的通用分支——该分支没有大小行,所以只剩「Cannot display this file.」(未修构建实测 DOM);(b) exe/媒体卡的大小靠启动时的内容追赶 `reloadOpenTabs → reloadFile` 回填,但那个分支把「第一次拿到大小(undefined→N)」判成了「文件变了」→ 当前页签是这类卡时**每次启动必报一条「✓ ××× updated」**。owner 的快捷方式页签 0.8.39 起升级成信息卡,他每次重启都会看到「口述评阅.lnk updated」。**更正上一条(0.8.39)的两处误判**:「守卫自检臂②」把这条提示归给监听器并加了等待,「③」把卡片丢字段记成小瑕疵——真因即此(lessons L61) |
| 实现(②) | `tabsStore.svelte.ts`:`restoreTabs` 按**最终**页签类型推导 `unsupportedReason`(binary→binary / unsupported→huge;升级成信息卡的 .lnk 不带旧判定);`reloadFile` 的 stat 卡分支四类统一(binary / unsupported / executable / media)——每次回填 size/modified(只查属性不读字节),「第一次回填」不算变化(不 bump contentRev、不报 changed);`UnsupportedViewer.svelte` 大小未知时不渲染那一行。**行为变化一处**(spec-027 D9):二进制/超大卡的大小此后跟随文件变化、按既有规则提示——此前打开后永不刷新。**内存账**:零新增常驻;每次切回项目/窗口获焦,这类页签各多一次不读内容的属性查询 |
| 实现(③) | `ProjectTabs.svelte` 的 `.project-tabs` 加 `padding-inline-end: var(--tab-pad)`(12px);做在滚动容器上而不是按钮上——溢出滚到头仍留边(spec-019 D5);既有守卫改判为精确值而不是放宽(D6) |
| 实现(④) | `run.rs`:`run_executable_inner` 的启动半拆成 `launch_executable(exe, root, dry_run)`,闸与快捷方式命令同一个 `e2e_dry_run_is_active`;**脚本命令有意不加**——手动工具 `run-live-check.py` 要在测试启动器下靠它验证可见控制台,改它要在 owner 桌面弹一次控制台才能验证(spec-027 D10);依据写在 run.rs 的文档注释里;**2026-12-18 spec-028 C1 已补上**——手动工具改成不带 AIV_TEST_PROJECT 启动(闸关),见下方 0.8.43 条 |
| 对照实验 | 新守卫先在**未修的代码/构建**上跑红,再在新构建上转绿:vitest `tabsStore.restore.test.ts` 12 条,对未修的 tabsStore(临时 stash)8 条红,含「恢复出的卡不报已更新」;独立实例 `spec027_lnk.py` 对未修的 0.8.39 构建 3 条红——页面钩子抓到 `['✓ launcher.lnk updated']`、二进制卡 `cannot display this file.`(无大小行)、超大卡同(对照运行绕过了启动器的新鲜度闸,只在一次性的对照脚本里,不入库) |
| 全档(最终构建 0.8.40) | check **0/0**+vitest **201/201**(+12)+cargo **154/154**(+1 `executable_dry_run_never_spawns`;1 ignored 既有)+phase3 **215 PASS×2 连跑**(+6:套件内 `p8_exe_card_run_dry_run`;末尾独立实例 `spec027_lnk.py` 7 条=原 3+新 4;`spec025_tabs.py` 19 条=原 18 改判 3+新增 `spec025_update_keeps_end_inset_at_scroll_end`)+acceptance-r3 **8/8**(更新按钮一条改判 12px)+recent-suite **21/21**+update-watch-suite **4/4**+watcher-freeze-guard **PASS**(HUNG 0/83;动了 `reloadFile`,按 §3「发版前必跑」);git-suite/pdf/benchmark 免跑(未触其域;全量基准须 owner 批);`run-live-check.py` 未跑(脚本命令的代码未动;它会在 owner 桌面开真控制台窗) |
| 真启动 | `lnk-live-check.py`(不带 AIV_TEST_PROJECT,干跑闸关;0.8.40 起快捷方式与 exe 都测)PASS:快捷方式——点 Run 后 **5651 ms** 目标执行(冷态;本轮视觉模型与全档回归同时在跑,比 0.8.39 轮的 1.2–2.8 秒慢,属机器忙时的离群值,闸关路径的代码只挪了位置未改逻辑),启动时「updated」提示 0 条;**exe(新增)**——左键点开 `quiet.exe`(rustc 现编的 GUI 子系统小程序,无控制台,只写标记文件)点 Run 后 **768 ms** 执行,证明闸关时 spawn 仍然通 |
| 视觉终审 | 视觉模型看六图(改前整窗对照 + 改后右上角裁图两张[3 签/30 签滚到头] + 全宽顶带 + 恢复出的二进制卡与超大卡;最终构建,DSF 2),耗时 28 分钟/227 万 subagent token,没在仓库里写任何文件:**VERDICT PASS**,六个编号项全过——A-1 按钮右缘距窗口右缘:两张裁图与全宽图均 **24 设备像素(12.0 CSS px)**,改前对照图 0;A-2 按钮外框 148×46 设备像素、四边边框完整、上下各留 16、标签单行;A-3「+」22×22 设备像素与全宽图逐像素一致,到按钮的间隙 25 = 到左侧分隔线的间隙;A-4 无滚动条、底部分隔线整条连续无双线、按钮离文件标签条 9 CSS px、**左右两端留白同为 24 设备像素**;B-1 两卡文字逐词核对(含长破折号与「larger than」间的空格)无误,无通用文案、无不带数字的大小行;B-2 两卡各行 y 坐标与间距完全相同(说明→大小 37、大小→按钮 54 设备像素);B-3 两钮 331×106 设备像素等宽同高、间隔 24、标签无截断、长说明单行且左右余量 114/113。**它列的 4 条「待确认」逐条核过**:①主按钮「Open with Default App」折成两行、第二行只剩「App」——**既有**(0.8.17 按钮等宽起,这张卡在 1280 宽下两钮各 165.5 CSS px,放不下这 7 个词),不属本次;怎么改是文案/版式取舍,记 handoff 等 owner 定;②文件标签条在窗口右缘贴边裁切、没有 12px 端部内缩——**既有设计**:那是可横向滚动的条,标签在边缘被切是「还能滚」的提示,这次的留边只针对顶栏的 Update 按钮;③截图里 6 个文件标签没有选中态、预览区空白——**夹具状态**:spec025 预置的会话没有激活文件(它量的是标签几何);④「Up to date」标签在两张裁图里抗锯齿差 ≤1 设备像素——亚像素落点差异,非缺陷 |
| 环境 | pywork 装回 reportlab:先 `pip install reportlab` 装成了 5.1.3,pip 顺手把 **pillow 12.2.0 升到 13.0.0**(owner 自己的程序也用这个环境)→ 立刻 `--dry-run` 核对只动这两个包,装回 pillow 12.2.0 + 兼容的 reportlab 4.5.1(净变化=多一个包);实测夹具脚本重建 9 个 PDF 用时 32 秒、大小与仓内一致(lessons L60)。`make-fixtures.py` 改为用到才导入:缺它时脚本仍可导入,PDF 任务在动任何文件之前先停下提示装包 |
| 守卫自检臂 | 本轮新守卫自己踩的坑(lessons L62):①连上调试端口就往页面装钩子 → 死在随后的导航里(Execution context destroyed);读值若写 `\|\| []` 会假绿 → 改为等 `.file-tree` 再装、钩子先扫现有 DOM、读到 null 记 FAIL;②`wait_for_function` 超时直接抛异常,吞掉后面全部守卫 → 改成包住超时、落到 check 上报实际内容;③「启动后没有任何 toast」被测试启动器自己的「… is already open — switched to its tab」撞红 → 断言对象改成被测的那一类(含 updated 的提示) |
| 版本 | 0.8.40 四处 bump(package.json/tauri.conf.json/Cargo.toml/Cargo.lock);源码提交 dd69ef4,源码闸 clean;**已发体验渠道 2026-12-17 21:41**(publish-experience:源码闸 clean at dd69ef4;staged 0.8.39→0.8.40;核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 的 exe 8,691,712 字节、UTF-16 版本串含 0.8.40 且不含 0.8.38/0.8.39,md5 e2e37447f8602759d2c9442fc5698f29,update.json 179B 无 BOM);owner 验收路径:Update→自动重启→①不再冒「口述评阅.lnk updated」②钉着的快捷方式卡有 Size / Modified 两行 ③顶栏 Update 按钮右侧有留白 ④开着二进制/超大文件页签的:说明文案与大小都在 |

#### 0.8.41 三处小修:二进制卡主按钮两行折匀、待办清单顶层复选框列齐平、信息卡文件大小统一(2026-12-17,挂账清仓批 spec-028 B1/B2/B3;owner「按推荐来，开工」;V1.5 §206;已发体验渠道)

| 档 | 结果 |
|---|---|
| 结论 | 挂账清仓批第 2 段:三处用户看得见的小瑕疵一次修掉,文案零改动、零新词条、零 Rust 改动、零新增常驻内存。同批的「代码/文本面要不要换暖纸底」(2026-10-13 留问)**实测结案、无需 owner 选**:Markdown / 代码 / 文本三个面的底色是同一个值(`.viewer` 计算背景色都是 rgb(255, 252, 245) = `--viewer-bg` #fffcf5,代码查看器根与编辑器本体透明;0.8.0「代码面同纸」起如此),挂账区那行是 0.7.23 当晚留下的旧话 |
| 实现(B1) | `app.css` 的 `.card-actions button` 加 `text-wrap: balance`:1280 宽窗口下两个 165px 按钮放不下「Open with Default App」,此前折成「Open with Default」/「App」;现在「Open with」/「Default App」。balance 不强制折行——放得下的标签(「用默认应用打开」91px、「Run」)仍一行 |
| 实现(B2) | `MarkdownViewer.svelte`:`.rendered` 上新变量 `--list-indent: 1.6em`,列表内边距与顶层待办项的回拉量同读这一个值(此前回拉写死 -1.4em 对 1.6em,差 0.2em = 3px);嵌套层规则不动 |
| 实现(B3) | 新纯函数 `services/fileSize.ts`(`formatFileSize`:1 MB 以下 KB、以上 MB,一位小数;非有限值与负数按 0),`UnsupportedViewer` / `ExecutableInfoViewer` / `MediaInfoViewer` 三张卡共用(此前二进制 / 超大卡只打 MB——4096 字节的文件显示「0.0 MB」,同一轮里 exe 卡显示「133.5 KB」);属性弹窗自带 GB / TB 的格式化不动;toast 里的 MB 文案不动 |
| 对照实验 | 三条判据先在**未修的 0.8.40 构建**上跑红,再在 0.8.41 上转绿(`scripts/e2e/spec028_shots.py`,同一份量测代码):按钮两行宽度 108 / 24.4(差 77%)→ 61.2 / 71.1(差 14%),中文标签一行不变;顶层复选框列左缘 − 标题左缘 3.0px → 0.0px(六个顶层项全是 0.0,嵌套项不变);二进制卡大小行「0.0 MB」→「4.0 KB」,exe 卡「133.5 KB」、媒体卡「0.0 KB」前后相同 |
| 全档(最终构建 0.8.41) | check **0/0**+vitest **205/205**(+4 `formatFileSize`)+cargo 免跑(Rust 零改动)+phase3 **218 PASS×2 连跑**(+3:`binary_card_primary_button_balanced`[1280 宽两行、宽度差 ≤30%、中文标签在隐藏克隆里一行]、`binary_card_shows_kb_size`、`md_task_top_checkbox_column_aligns`[0 ±0.5px,窄窗 760 同判])+acceptance-r3 **8/8**+recent-suite **21/21**;update-watch / git-suite / freeze-guard 免跑(未触 updater / git / watcher) |
| 视觉终审 | 视觉模型看四图(两张 BEFORE|AFTER 对照图[二进制卡 / 待办清单上半] + 改后的 exe 卡与视频卡裁图;最终构建,DSF 2,对照图半边另缩 0.75),耗时 14 分钟 / 188 万 subagent token:**没有能确认的严重问题**;三处判据看图成立——按钮两行墨迹 121 / 140 设备像素均居中,按钮 165.5×53 CSS px 与改前及副钮相同,Size 行「4.0 KB」;顶层复选框左缘与标题 / 段落相差不到 1 设备像素(改前偏右 4);exe 卡「133.5 KB」、视频卡「0.0 KB」,各钮一行。**三条待确认逐条核过**:①「长行文字贴右缘被切」= 对照图的裁剪框(裁在 x=1740;原图 2052 宽,行末墨迹止于 1743,右侧全是空白),非产品问题;②「清单整列左移 3px」= 复选框贴齐后顶层文字与嵌套层跟着左移(嵌套层相对父项的缩进不变、仍与同级圆点对齐,守卫照绿),属预期连带变化——提示里「其它都不该变」写得不准;③「主副钮边框深浅不同」= 0.8.17 起 `.primary` 用 `--border-strong` 的既有设计。另自己看了 phase3 在套件窗口出的 glacier 主题截图(顶层齐平、嵌套不变)。它把十几张放大裁图写进了仓库 `out/reviews/`(提示里没给临时目录),已删 |
| 版本 | 0.8.41 四处 bump;源码提交 2f068d5;**已发体验渠道 2026-12-17 23:32**(publish-experience:源码闸 clean at 2f068d5;staged 0.8.40→0.8.41;核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 的 exe 8,691,712 字节、UTF-16 版本串含 0.8.41 且不含 0.8.40,md5 b91378c8cf745a7f15dd38b73faa3e87,update.json 151B 无 BOM);owner 验收路径(只给一个检查点):Update → 随便点开一个几 KB 的二进制文件——卡片上的大小是「x.x KB」,下面那个按钮两行字长短相近 |


#### 0.8.42 Git 对比视图行内高亮:一行里真正变动的字加底色(2026-12-17 夜出初版并实测,2026-12-18 压测后收薄一层再发;挂账清仓批 spec-028 D1;owner「按推荐来，开工」取默认「做」;V1.5 §207;已发体验渠道)

| 档 | 结果 |
|---|---|
| 结论 | 并排对比里被修改的行,原先只有整格一层浅底色,看不出一行里哪几个字变了;现在变动的那一段再盖一层更深的底色(旧侧偏红、新侧偏绿)。**做法是前后缀裁剪,不是字符级 diff**(spec-028 §一 D1 的方案):一行里有两处改动时深色连成一段、把中间没变的字也盖进去;给表达式包一层条件这类改法,新侧会整段盖住——两处都是已知边界,写在 `intraLineSpans` 的头注释里。Rust 零改动、零新词条、零新增常驻内存(只在打开对比时对已渲染的改动行各算一次,两次线性扫描;关掉对比即释放,数字见「压测」) |
| 实现 | `services/diffSideBySide.ts` 新纯函数 `intraLineSpans(a, b)`:公共前缀 / 后缀裁掉,返回两侧 `{start, end}`(start === end = 没有要标的);两侧各在第一个不匹配的单位处判断一次代理对(低代理 = 这个字的另一半在前缀 / 后缀里 → 退一个单位),保证不会把一个 emoji 切成两半;中段内部不做 Myers(长行上 O(n²) 落在界面线程)。`DiffViewer.svelte`:`$derived` 里把 `segments` 映射成渲染模型,只对 `kind === "mod"` 且两侧都有的行算,每侧切成三段;**中段是一个元素(`<span class="mark">`),前段后段是裸文本节点**——初版三段都裹了元素,压测发现近上限 diff 因此多出约 5.9 万个元素,发版前改掉(见「压测」);三段并排写在同一行(单元格是 `pre-wrap`,中间留空白会显形);中段为空的那侧不切(保留原来的文本节点);截断分支(`.too-large`)一行都不渲染。样式:`.cell .mark` = `color-mix(in srgb, var(--git-del-bg) 45%, var(--git-d))`,`.cell.new .mark` 换成 add 那一对(按 `--text` 算,深色块上对比度 4.9 / 5.3) |
| 对照实验 | 守卫先写、先跑红:`git-suite` 的 `git_diff_intra_line_marks` 在 **0.8.41 构建**上 FAIL(`marks=[]`,其余 33 条照绿),0.8.42 上转绿(夹具 `apps/viewer/a.ts` 第 15 行 `line 15` → `EDITED 15`:标记恰为 `line` / `EDITED`,上下文行无标记,标记底色 ≠ 单元格底色)。证据脚本 `scripts/e2e/d1_shots.py`(%TEMP% 现造一个带五种改法的 git 仓)同一份量测:改前标记 0 个 → 改后 8 个,范围与预期逐条一致 |
| 全档(最终构建 0.8.42,2026-12-18) | check **0/0**+vitest **211/211**(+6 `intraLineSpans`:典型行对 / 纯增与纯删 / 相同 / 一行两处 / 代理对边界 ×3 / 两条两万字的行 50ms 内)+cargo 免跑(Rust 零改动)+git-suite **37/37**+phase3 **218 PASS**(行数不变:只动了 Git 对比视图,套件照跑防退化)+acceptance-r3 **8/8**+recent-suite **21/21**;update-watch / freeze-guard 免跑(未触)。初版构建(三段都裹元素)上同一套全档也全绿过一遍(git-suite 34/34),但没发:压测之后改了模板,全档在最终构建上重跑 |
| 压测(方案 §一 ④ 承诺的「另加守卫压测」) | **做法**:拿 0.8.41 的源码(2f068d5)在临时目录另造一个对照构建(不是体验版那个 exe——测试启动器按规矩拒绝启动体验版,那道闸没绕),与 0.8.42 测试构建开同一份夹具:%TEMP% 现造一个 9900 行、每行都改了一个数字的 .ts(=19800 行差异,恰在「两万行差异」界线内,再大就走截断分支),各连开三次;量「点开 → 9900 行全部建好并完成一次排版」的耗时(CDP 轮询)、对比视图里的元素数、渲染进程的提交内存(psutil,按 PID 树找 `--type=renderer`;常驻内存与它相差不到 20 MB)。**结果**(三列依次 = 0.8.41 / 初版每侧三个元素 / 终版每侧一个元素):元素数 49,516 / 108,916 / 69,316;打开耗时 1.2–2.0 秒 / 2.6–2.7 秒 / 1.8–2.5 秒;打开时提交内存(三次连开、逐次累加)0.61–1.39 GB / 0.84–1.70 GB / 0.69–1.90 GB。**结论**:初版把前段后段也裹成了元素,近上限 diff 因此多出约 5.9 万个元素,发版前改成每侧只留中段一个元素(元素比文本贵得多;教训 L67);终版在这种极端文件上仍比 0.8.41 慢约 0.5–0.7 秒、多占 0.1–0.5 GB,平时几十上百行改动的对比差不出可感的量。**顺带量到一条既有开销(0.8.41 起即如此,记 spec-028 §七 N1,不在本批修)**:这种大对比关掉后内存与节点并不马上归还——关掉 12 秒后渲染进程仍占 1.03 GB(0.8.41)/ 1.39 GB(0.8.42),活着的三十五万 / 六十一万个节点(空载 665 个);强制垃圾回收后降到 162 / 253 MB(空载 42 MB)。浏览器自己何时回收没验证,根因没查(没做对照实验,不猜)。**留下的守卫**:git-suite 第四个实例 Stress,三条 `git_diff_near_limit_*`(每行两侧都有标记且首末行的标记文本对得上;10 秒内开完,本机 1.9–2.5 秒;关掉后页面元素数回到打开前 ±50 以内)——首跑一条红:我把末行的期望写成 9899 / 9906,实际是 899 / 906(9899→9906 首位相同,裁剪后只剩后三位),守卫是对的、期望值改正。量测脚本是临时件,没入库;夹具与量法如上,守卫里有同款夹具 |
| 视觉终审 | 视觉模型看两张图(改前与改后的行块对照图 + 改后的整视图;DSF 2,整视图 1018×760 CSS px;它全程只做只读像素扫描,没在任何地方写文件),耗时 21 分钟 / 83 万 subagent token:**没有能确认的严重问题**——四个行块两侧纵向范围逐一相同、14 个行号同高、折行位置改前改后一致;全图 12 个深色矩形全在改动行内,行号 / 上下文行 / 标题区没有;深色块完整包住字迹(上下各留 2 CSS px),块内文字与块外同色。**三条待确认 / 信息逐条核过**:①「第 14 行新侧第二条折行的深色块右端比最后一个字多出约一格」= 变动段里 down 与 behind 之间那个空格落在折行处、带着底色——被标的本来就是这段文字,属预期,不改;②「第 11 行旧侧深色块从开头的反引号起」= 前后缀裁剪的必然结果(两侧 `return ` 之后第一个字就不同),是我的逐行说明没写到这个粒度,非缺陷;③对比度它量得旧侧 4.82、新侧 5.32(我按变量算 4.87 / 5.28,差在取样),行号 3.34 是既有值。**它看的是初版构建的截图**;终版只把前段后段从元素改成文本节点,出图后与它看过的两张逐像素比对结果一致(整视图 2036×1520、行块图 2036×736,两张的差集都为空)——这份终审对终版成立。它没看的:悬停 / 选中状态、滚动条;它没看放大裁图,细节靠像素数据与字符画 |
| 版本 | 0.8.42 四处 bump;源码提交 28b27b3 初版、f4f8b64 压测后收薄;**已发体验渠道 2026-12-18 18:53**(publish-experience:源码闸 clean at f4f8b64;staged 0.8.41→0.8.42;核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 的 exe 8,691,712 字节、UTF-16 版本串含 0.8.42 且不含 0.8.41,md5 011d26d4d9dcf62a9d72e5ea622161c8,update.json 114B 无 BOM) |

#### 0.8.43(未发版)脚本 Run 干跑闸 +「大对比关掉后内存不归还」查清(2026-12-18;挂账清仓批 spec-028 C1 / N1;owner「以上四件均同意。」+「这个也要解决」;不发版:闸只在测试启动器下生效,随下一版带出)

| 档 | 结果 |
|---|---|
| 结论(脚本 Run 加闸) | 三类 Run(快捷方式 / exe / 脚本)里最后一个没有后端干跑闸的补上:测试启动器下,守卫无论点错哪个 Run 都起不了真程序、弹不出窗;校验仍在闸之前(文件不存在 / 不可运行照样报错,`p8_launch_failure_dialog` 照绿)。手动工具 `run-live-check.py` 仍能证明「真点 Run 会弹控制台」——改成不带 AIV_TEST_PROJECT 启动 |
| 实现 | `run.rs`:`run_script_inner` 的启动半拆成 `launch_script(program, args, cwd, dry_run)`,闸 = `e2e_dry_run_is_active()`(与 `launch_shortcut` / `launch_executable` 同一个);校验半不动。`run-live-check.py`:预置「只有夹具项目、未信任」的会话(`aivlaunch.launch(…, "", STATE, 9269, keep_state=True)`)→ 信任菜单翻转 → Run Script;控制台窗按「点击前后的窗口句柄差集 + 窗口类」找(conhost 的 ConsoleWindowClass / Windows Terminal 的 CASCADIA_HOSTING_WINDOW_CLASS),跑完对那一个窗口发 WM_CLOSE(不按标题找、不按进程杀:默认终端宿主可能与 owner 自己的终端同进程) |
| 对照 / 守卫 | cargo `script_dry_run_never_spawns`:闸开 = Ok 且不到达 spawn,闸关 = 到达 spawn 报 Cannot start(程序路径故意不存在,闸坏了也不会在 cargo test 里弹窗);phase3 `p8_trusted_run_script_is_dry_run`:已信任 + 右键 Run Script → 本实例下没有 cmd.exe / powershell.exe 子进程、无失败弹窗——**故意不设红控**(没有闸的构建上,这一下点击 = 在 owner 桌面弹真控制台),对照臂在 cargo 那条 |
| 自测 | cargo **155/155**(1 ignored 既有;run.rs 17/17 含新条);构建后 phase3 **219 PASS**(+1);**手动真跑(owner 点头后)**:`run-live-check.py` 2026-12-18 20:14 PASS——信任菜单翻到 Untrust、Windows Terminal 窗口出现(CASCADIA_HOSTING_WINDOW_CLASS,标题 cmd.exe)、脚本体执行(标记文件)、2.5 秒后仍驻留;脚本结束时该窗口已关,桌面上没留残余。未跑:vitest / git-suite / acceptance / recent / 基准(本轮没动前端与 git 路径;全档留到下一版发版前) |
| 结论(大对比关掉后内存) | 「恰在界线内的大对比关掉后内存不归还」**查清,真实使用里不泄漏**:关掉后 10 秒仍在(723 MB、19.9 万个节点),30 秒时浏览器已自己收干净(69–73 MB、647 个节点;空闲 42 MB / 665 个),三轮一致。当天上午的压测里「强制回收后仍剩 12–20 万节点」是**测试工具的痕迹**:Playwright 的 `locator.click()` 会留一个对被点元素的引用(节点之间子 → 父、兄弟 → 兄弟是强引用,攥住关闭按钮 = 攥住整棵树);换成同样走浏览器可信输入、不经过 Playwright 定位机制的 `page.mouse.click`,或合成点击、Esc 键、切到别的文件、切走侧栏面板,强制回收后都是 603–647 个节点。产品代码一行没动 |
| 怎么量的 | 临时诊断脚本(没入库;夹具 = git-suite Stress 同款 9900 行全改,端口 9249):开 → 关 → **不干预**,按 2 / 10 / 30 / 60 秒采样 `Memory.getDOMCounters` 的节点数与渲染进程提交内存,最后强制回收做对照;开的过程中用 `getElementsByClassName(…).length` 数行(不给元素建包装),关用合成点击;每种关法单独一轮,定位「谁攥着」时取堆快照(`HeapProfiler.takeHeapSnapshot`,每份 76 MB)按强引用倒查。另外量了三条路,都是否定或不够的结果:①「先隐藏再摘除」的两步关法——隐藏一步 170–190 毫秒,布局对象一个没少(仍 148,645),只降 55–70 MB;②靠分配内存催回收——192 MB ArrayBuffer 毫无作用(提交内存反增约 190 MB),192 MB 数组只回收布局对象(148,636 → 162)、节点不动;③页面侧 `window.gc()`(要给引擎加 `--js-flags=--expose-gc`,WebView2 认这个参数)——调 1–3 次都是 180–380 毫秒,布局对象回收,内存 720 → 235–255 MB,**节点数不动**(只收回约七成);只有宿主侧强制回收(`HeapProfiler.collectGarbage`)收得干净(停顿 0.55–0.7 秒 → 647 个节点 / 65–71 MB) |
| 要不要做、做什么 | **owner 2026-12-18「按你的建议吧」= 甲:不做、结案。**留档两条没走的路与各自代价,以后要用再议:乙 关掉大对比后由程序主动调浏览器回收(只有宿主侧 `HeapProfiler.collectGarbage` 收得干净:近上限对比停顿 0.55–0.7 秒;要一段原生代码经 WebView2 的 CallDevToolsProtocolMethod;页面的 `window.gc()` 只收回约七成);丙 大对比只渲染看得见的那几行(治本:秒开、打开时内存从 0.8–0.9 GB 降到几十 MB;约一天,滚动条长度会随内容微调、只能选中与查找已渲染出来的行,要一次视觉终审)。教训 L68 |
| 批末三件 | ✅ **离线安装包重打为 0.8.42**(2026-12-18;`pnpm tauri build`;由 HEAD 源码构建——比体验渠道的 0.8.42 只多了测试启动器下才生效的脚本 Run 干跑闸,对使用者没有可见变化):`src-tauri\target\release\bundle\nsis\AI Project Viewer_0.8.42_x64-setup.exe`,289.9 MiB,VERSIONINFO FileVersion 0.8.42 / ProductVersion 0.8.42,md5 33236f19cae6b09b63da5d272b6249e8;已复制进 `离线安装包/`(0.8.14 那个不在删除清单里,未动)。**体积比预期(约 210 MiB)大**:比 0.8.14 那个(210.0 MiB)多 79.9 MiB,全部来自微软的 WebView2 离线安装器——打包时按微软最新链接新下载的那份是 281.6 MiB,11 月那两批用的是 205.0 MiB;程序本体 8.7 MB 没变。✅ 已删(2026-12-18 22:45;owner「删除清单：没用的都删」):按给 owner 看过的清单删了 40 个路径、599.9 MB——两个旧安装包(0.8.21 / 0.8.22,各 210 MB)+ `%TEMP%\aiv-*` 36 项(28 MB;含在现行脚本里找不到出处、按内容与时间判定是 12-17 晚视觉终审出图的 `aiv-p40-shots`)+ 两份诊断堆快照(152 MB);干跑核对后再删,清单外一个没动。本批工作目录 `%TEMP%\pv-debt-sweep` 记完账后清。全量基准:见下方「2026-12-19 T3 全量基准复跑」条 |

#### 2026-12-19 T3 全量基准复跑(0.8.42 测试构建;挂账清仓批 C2;owner 2026-12-18「以上四件均同意。」;与 2026-10-12 那轮并表)

| 档 | 2026-10-12(dev release 0.7.10) | 2026-12-19(0.8.42 测试构建) | 判读 |
|---|---|---|---|
| A/Baseline | 窗口创建 43ms;**前端就绪 1150/917/1003ms**(CDP 口径);空闲 RAM **私有 200.2MB**(Rust 6.2+WebView2 194.0;WS 429.6)vs §163 target 150 ⚠ 非 gate;空闲 CPU **0.12 CPU·s/60s**(屏外可见口径;隐藏口径 0.3);WebView2 进程 6 | 窗口创建 62/41/42ms;**前端就绪 530/472/447ms**(从进程启动起算;按 10 月口径——连脚本自己的启动前准备一起算——是 1692/1549/1625ms);空闲 RAM **私有 192.7MB**(Rust 13.2+WebView2 179.5;WS 482.4);空闲 CPU **2.48 CPU·s/60s**(屏外可见口径;隐藏口径也是 2.48)→ **闸 FAIL**;WebView2 进程 6 | 内存持平略降(程序主体 6.2 → 13.2MB,浏览器侧 194.0 → 179.5MB),启动不慢;**空闲 CPU 0.12 → 2.48 是回归**。追测(只读)见本条末——耗的是浏览器主进程,不是我们的代码;时有时无(15 次启动,耗的集中在 13:15–13:51,见本条末 ③)。记 spec-028 §七 N2 |
| B 常规 | 10 页签(5md+3py+2json)+24.9MB;文件切换 p50 34ms/max 42ms | 10 页签 +32.4MB(198.1 → 230.4);文件切换 p50 35ms/max 51ms | 持平;每个页签 2.5 → 3.2MB(页签自带的状态变多),量级小 |
| C 多项目 | 4 项目×10 页签预置:会话恢复 685ms/重启恢复 718ms/项目切换 p50 33ms(4/4);RAM 223.1(CDP 底座内,看增量) | 会话恢复 621ms/重启恢复 560ms/项目切换 p50 34ms(4/4);RAM 201.6 | 更快(恢复 −64 / −158ms),内存 −21.5MB |
| D 大库 | node_modules **105,000 文件**(52s 造,硬链接);启动=常规模(**无递归扫描**);树首显 31ms;监听空闲 CPU 0.03 CPU·s/30s;目录内 300 写风暴 CPU≈0.03+零无响应(忽略过滤实证) | node_modules **105,000 文件**(35.2s 造);启动 0ms 对常规 0ms(同口径,见「没验的」②);树首显 24ms;监听空闲 CPU 0.22 CPU·s/30s;写风暴 CPU 0.03+零无响应;空闲 RAM 193.9MB | 持平;监听空闲 0.03 → 0.22 CPU·s/30s(带项目时比空项目安静得多,见本条末 ⑥) |
| E Agent | 60s 278 次写 10 文件:零无响应(WM_NULL 采样);git.exe **79 个**(400ms 防抖合并 3.5:1,理论顶 150;100ms 轮询=下限);徽标终值 10 正确 | 60s 268 次写:零无响应;git.exe **133 个**(闸 ≤150,过);徽标终值 10 正确 | 闸过,但同一口径 79 → 133(涨近七成)。一次刷新跑两条 git 命令(查仓库根 + 查状态)从 2026-10-10 起就是如此,所以变的是刷新频率或短命进程被抓到的比例——没查。记 spec-028 §七 N3 **→ 晚间更正**:一次刷新起三个 git(查仓库根 / 查状态 / 查提交列表);精确数出来是每分钟 717,「79 → 133」是采样残影,已修并发 0.8.43,见下一条 |
| F PDF | 增量(私有 MB,CDP 底座在增量里消掉):text10 开+101/深滚+233;text100 开+87/深滚+194(**虚拟化:100 页≈10 页**);scan100 开+171/深滚+291 | 同口径:text10 开+146.8/深滚+128.8/关(2.5 秒后)+131.5;text100 开+146.5/深滚+129.1/关+132.3;scan100 开+190.2/深滚+218.9/关+150.4 | 虚拟化仍在(100 页≈10 页);深滚增量小了 65–98MB,打开那一刻的增量大了 19–60MB。关掉后 2.5 秒的读数是「还没回收」的瞬间值,自然时间线见本条末 |
| G 多 PDF | 1 页签 +86 vs 5 页签(1 激活)+139 = **1.6×**(线性 5×=+430) | 1 页签 +101.3 vs 5 页签(1 激活)+155.9 = **1.54×**(线性 5×=+506) | 持平:不活跃页签几乎不占(5 个只比 1 个多 55MB) |
| H 大 diff | 25k 行工作区 diff → 截断分支 **182ms**("Diff is too large to display."+"Open in VS Code" 在场未点);不渲染全量表(2MB/20k 行后端截断实证);小 diff 176ms 正常;全程零无响应 | 截断分支 **203ms**;不渲染全表;"Open in VS Code" 在场未点;小 diff 340ms;全程零无响应 | 持平:两个数都是 150ms 轮询的粗口径(差一两个刻度);小 diff 现在带行内高亮(0.8.42) |
| I 子目录 scope | git-suite 复跑 exit 0(**33/33**,§174 七查在其 BigRepo apps/viewer 实例) | git-suite 复跑 exit 0(基准只记退出码);随后单跑一次 = **37/37**,33 秒 | 持平(33 → 37 是后来加的守卫) |

- **闸**:32 条检查 **31 过、1 没过**——没过的是 **A 档空闲 CPU**(屏外可见口径 2.48 CPU·秒/60 秒;闸 < 1.2;V1.5 §165)。其余全过,含新增的「从进程启动到界面就绪 ≤ 2 秒」(530 / 472 / 447 毫秒)。没过的这条追测到哪见本条末
- **怎么跑的**:2026-12-19 13:15–13:23,九档各起一个进程串行跑(一档失败不影响下一档);受测 = 构建树里那份测试程序(0.8.42,12-18 22:50 生成,含脚本 Run 干跑闸;前一晚打安装包时日志写着「给程序写入安装包类型标记」,扫字节确认已还原、是标准版)。跑的时候 owner 自己的体验版开着、他在用机器——两份用的是不同标识(不同单实例锁、不同数据目录);CPU 与内存都只统计测试实例自己的进程树,他的活动不计入,但启动类的毫秒数可能受机器负载影响。数字为实测单轮(启动类 3 次)。结果文件 `%TEMP%\aiv-bench\results.json`
- **跑之前先修的四处过期(教训 L69)**:脚本 2026-10-12 建成后第一次复跑,开跑前读代码先修三处过期:①按标题**等值**找主窗 → 标题自 0.8.34 带版本号,永远超时,改成 PID + 标题前缀 + 最大客户区(同 `aivlaunch.main_window_of`);②停窗用的旧 `window_of` → 隐藏启动下会停到单实例哨兵窗(L42),改用 `main_window_of`;③补新鲜构建检查(`_assert_fresh_build`,L29)。跑起来后补第四处:启动计时另记「从进程启动起算」的口径(原口径把脚本自己的启动前准备也算进去,这次那摊约 1.1 秒——所以 10 月表里的「前端就绪」有一截是脚本自己的;两个口径都留,旧口径用来对照)。先单跑最轻的 B 档 11 秒当冒烟,绿了才放全量
- **没验的 / 边界**:①A 档「可见窗口」口径(Phase 1 的 MainWindowHandle)零打扰下不可复刻,与 10 月同;②B / D 两档的「启动毫秒」都是窗口出现之后才起表(恒为 0 毫秒),`startup_no_recursive_scan` 这条闸实际只证明「窗口出来了」——10 月同口径,这次没改(**→ 晚间已修**,见下一条);③10 月那轮附带的「PDF 反复开关 5 轮 + 强制回收」驻留探针这次没做,只补了关掉后的自然时间线(见下);④§163「≤ VS Code 50%」参考项仍未测(不动 owner 的编辑器);⑤H 档两个耗时是「每 150 毫秒看一眼」的粗口径;⑥I 档基准只记 git-suite 的退出码,项数是随后单跑一次读到的
- **没过的那条闸,追测到哪**:
  - **A 档空闲 CPU——全是只读追测,没改产品代码、没改任何被测变量**(做法记在这里;脚本是一次性的,留在 `%TEMP%\pv-debt-sweep\idle-probe\`)。
  - ①**按进程**(三轮,每轮隐藏 60 秒 + 屏外可见 60 秒):WebView2 **浏览器主进程**六个窗口全是 2.2–2.9 CPU·秒/60 秒;我们自己的程序主体 0.1–0.3;页面渲染、GPU、网络、存储进程都是 0。
  - ②**按时间**(同一实例 18 个 30 秒窗口,连看到启动后 9 分半):总量 0.84–1.58(均值 1.22;折合每分钟 1.7–3.2),没有衰减;早、中、晚三个点都是同两个线程(30 秒里约 0.6 与 0.45 秒;`GetThreadDescription` 取不到名字)。
  - ③**时有时无**(先屏外显示 30 秒,再像「点 × 收进托盘」那样隐藏 60 秒;共 6 次启动:13:41–13:46 两次、13:49–13:56 四次):屏外可见的 6 个 30 秒窗口里 5 个耗(1.12–1.22,折合每分钟 2.2–2.4)、1 个安静(0.08);隐藏后的 6 个 60 秒窗口里 4 个安静(0.12–0.20)、2 个继续耗(2.91 / 2.98)。连同后面只屏外显示的 3 次(见 ⑦)合看 15 次启动:「窗口从未显示」的 4 次(基准 A、①的三轮、②)全部持续耗电;「先显示再隐藏」的 6 次多数隐藏后安静;耗电的几次集中在 13:15–13:51,13:53 之后基本安静。所以 A 档那种「从未显示」的测法是最坏情况,不是用户会处的状态;用户收进托盘后多数时候安静、偶尔会耗。
  - ④**按模块**(第 12 次启动,本身安静:0.08 / 0.16):浏览器进程加载 130 个模块,唯一一个既不来自 Windows、也不来自浏览器运行库的是腾讯微信输入法的核心模块 `wetype_tip_core.dll`(`C:\Program Files\Tencent\WeType\WetypeCore_3.0.3.11\x64\`;输入法会把模块加载进每个有文字输入的程序)。耗电出现时那两个线程没有名字、起点也没能归到模块(取线程起点的调用没成功,没再深挖),所以「就是输入法的线程」还没证实。
  - ⑤**对照**:owner 正开着的体验版(按安装路径找进程,只读 CPU 计数,不碰窗口)——窗口最小化状态,60 秒 0.09;被动采样 12 分钟(2026-12-19 13:37–13:49)每 10 秒 0.00–0.03,全程最小化,所以「窗口开着闲置」这个真实状态没量到。
  - ⑥D 档(带项目 + 调试口)空闲 0.44 CPU·秒/60 秒——比空项目低得多,差别在「有没有项目」还是「有没有调试口」没分。
  - ⑦**关联线索**(`fg_burn.py`:3 次启动 × 各 6 个 10 秒窗口,同时记前台窗口所在线程的键盘布局与前台进程名,不记窗口内容):15 次启动里最后 3 次(14:00–14:04,只屏外显示 60 秒)全部安静,18 个窗口里 17 个浏览器主进程 ≤ 0.09 CPU·秒/10 秒;期间前台一直是资源管理器、键盘布局一直是中文(0x08040804)——owner 没在别的程序里操作。耗电的几次集中在 13:15–13:51,之后基本安静:现象跟着「机器上当时在发生什么」走,不跟着窗口状态走;是不是输入法,要对照才知道。
  - **查清了什么**:不是我们代码里的定时任务(前端没有 `setInterval`;Rust 侧的周期循环只在有项目 / 有更新目录时才跑,空项目时不启动);应用框架与 10 月基线同版(tauri 2.12.1 / wry 0.57.0 / tao 0.37.1 / webview2-com 0.39.1,Cargo.lock 逐项核对);测试窗口的停放位置确认在所有屏幕之外(单屏 1600×1000)。
  - **没查清**:从哪一版开始、什么触发、为什么时有时无。候选:(a) 微信输入法的模块——浏览器进程里唯一一个既不来自 Windows、也不来自浏览器运行库的模块就是它(见 ④),输入法的线程本来就没有名字,也解释得了「与窗口状态无关、时有时无」;查法 = 让 owner 把输入法切成英文模式或退出它,同时量测试实例(要他配合两分钟),或在它「按应用禁用」的名单里加上本程序后量;(b) `--disable-direct-composition`——2026-10-12 22:18 为查黑线加的浏览器启动参数(acf50b6),在当天中午的基线(519ce8d,12:22)之后才进代码,注释里写着「Revisit if it costs measurable CPU/GPU」;但它在每次启动里都在,单独解释不了「时有时无」;(c) 微软浏览器运行库自动升级(现为 155.0.4283.62,10 月那版的版本号不可考)。
  - **对使用者的实际影响**:窗口最小化时不耗(已实测);收进托盘后 6 次里 4 次安静、2 次耗(约 3 CPU·秒/60 秒 ≈ 单核 5%);开着闲置没量到。如果根因是输入法,那是这台机器装了什么输入法的事,不是程序版本回归,但程序侧仍有可做的缓解(窗口隐藏 / 最小化时让浏览器休眠)。
  - **PDF 关掉后的自然时间线**(`pdf_close_timeline.py`;与 F 档同一条开关路径,关后不干预,只读进程树私有内存与页面节点数):text100 开 + 深滚 +127.1MB → 关后 2 秒 +120.1 → 10 秒 +120.0 → 30 秒 +105.0 → 60 秒 +101.6MB,页面节点 1500 → 1465;scan100 +217.2 → +186.0 → +186.0 → +175.0 → +171.8MB,节点 1394 → 1359。**判读**:没有泄漏迹象(节点数只降不升、回到接近空闲),但 60 秒后进程树仍比打开前多 100–170MB——F 档「关 +131 / +132 / +150」就是这条曲线上的一个点。多出来的这部分是什么(浏览器缓存,还是已释放但没归还给系统)、下次打开会不会复用、反复开关是否平台化——10 月做过 5 轮探针(判为有界),这次没重做,**未测**。
  - **顺手记下(没改)**:B / D 档的「启动毫秒」在窗口出现之后才起表,恒为 0,`startup_no_recursive_scan` 实际只证明「窗口出来了」;要看真数得把起表点挪到启动之前(改脚本即可,等下次跑基准时一起做)。**→ 晚间已修**,见下一条。
  - **去处**:spec-028 §七 N2——等 owner 定查不查;下一步方案写在那里(先验证输入法这条,再做对照构建)。**→ 晚间查清**:不是输入法、不是启动参数,是别的程序在用界面自动化接口读窗口;见下一条。

#### 2026-12-19(晚)已知问题收口:git 刷新节流(0.8.43)、PDF 关后内存(0.8.44)、空闲耗电查清、基准脚本、例行套件(owner:「已知问题与去处，列的几个都要处理，除了“备份仓库公开”，这个暂时不管」;spec-028 §六 / §七 N2–N4;教训 L70 / L71 / L72)

| 档 | 结果 |
|---|---|
| 结论 | 汇报里列的已知问题逐条处理:①**连续改写时 git 进程数——查清并修掉**:真实数字每分钟 717(不是账上的 133),修后 180,随 0.8.43 发体验渠道;②**PDF 关掉后多占的内存——查清是泄漏并修掉**:每开关一次多留约 22 MB、线性,修后不再涨,随 0.8.44 发体验渠道;③**空闲耗电——查清不是程序回归**:别的程序在用「界面自动化」接口读这个窗口(调用栈定的),上午排的两个嫌疑(输入法模块 / 启动参数)排除;是哪个程序在读没查明;④基准脚本两处毛病修掉(启动毫秒恒为 0 / 进程数只数到碰巧活着的),另修 E 档夹具不还原;⑤例行套件加了 20 秒空闲读数 |
| ① 查清 | 换成数事件的量法:轮询系统进程表(每秒 60–70 次),按 pid + 创建时间记下程序主体起的每一个 git.exe。同一套锤击(10 个文件、每 ~200 毫秒一写、60 秒)两轮:**717 / 714 个**(每秒 12 个;这些 git 进程合计每分钟 11.7–13.6 CPU·秒 ≈ 单核两成)。基准脚本原来的数法(每写一次才看一眼进程树)在同样两轮里只看到 206 / 207(抓到 29%),基准那轮看到 133——上午的「79 → 133」是两个残影在比,作废。原因读代码坐实:文件每变一批,前端就调一次即时刷新(gitStore 的 `refreshGitNow`;一次刷新 = 查仓库根 + 查状态 + 查提交列表三个 git),刷新之间只有「上一轮做完」这一道间隔,所以连续改写时一个接一个;这条通路 2026-10-10 写成起就是这样 |
| ① 修 | `gitStore.svelte.ts` 新增 `refreshGitThrottled`(同一项目每秒至多一次快照:首次立即;间隔内的请求合成末尾一次;刷新进行中不再起新的;`forgetGit` 取消末尾定时器;任何一次刷新开始时更新「上次开始时刻」并取消旧的末尾定时器),`watcherStore.svelte.ts` 的文件监视通路改调它;启动 / 手动 ↻ / 获焦 / 切项目仍走原来的即时刷新。隐藏窗口下定时器队列会冻结(教训 L28 / L34):首个请求不等定时器,照常立即发;末尾那次等窗口醒来再发;文件监视通路的队列从不等这个定时器。**修后实测 180 / 180**(每秒 1 次 × 3),git 处理器时间 2.8–3.3 CPU·秒;基准 E 档风暴过后徽标仍是 10、全程零无响应 |
| ① 守卫 | vitest `gitStore.throttle.test.ts` 5 条(突发合成一次 / 超过间隔的请求各自立即发 / 刷新进行中不起第二个 / 忘记项目时取消末尾 / **风暴用例:10 秒 50 批 → ≤ 12 次**);**红控**:把节流临时换回旧行为,风暴用例读到 50 次、取消用例红,共 2 条红,换回后 5 条绿。基准 E 档:改精确计数(上限按设计定 210 = 每秒 1 次 × 3 个)、旧口径照记并给出抓到比例、夹具开跑前 `git restore .` |
| ② 查清(做法) | 上午的「没泄漏迹象」只看了页面自己的 JS 堆和节点总数,看漏了渲染进程的原生内存。这次每个阶段读**逐进程**私有内存(程序主体 / 浏览器主进程 / GPU / 页面渲染 / 存储),开 → 深滚 → 关 → 不干预,两个 PDF 各五轮 |
| ② 查清(数字) | 100 页文字版关后 60 秒渲染进程比打开前多:**+104 → +126 → +148 → +172 → +193 MB**(每轮 +22,线性;页面 JS 堆一直 7.1–7.5 MB、节点每轮只多 5 个);100 页扫描版 **+172 → +246 → +317 → +361 → +383**(增量 74 / 71 / 44 / 22,在放缓)。多出来的全在页面渲染进程,JS 堆是平的 → 是原生内存:页面画布的位图。机理:关页签时画布从页面上摘掉了,但**摘掉的画布会一直攥着位图,直到浏览器下一次垃圾回收**;空闲的查看器里没有东西制造足够的垃圾去触发回收,所以开关一次多留一层。另查到 PDF 引擎每开一次往页面的字体表(`document.fonts`)登记一个字体、关的时候不注销(实测 1 → 2 → 3 → 4…) |
| ② 修 | `PdfViewer.svelte`:新增 `dropCanvases(host)`——把宽高设成 0,位图当场释放(规范行为,与元素对象之后何时被回收无关);页离开渲染窗口(`releasePage`)、渲染途中发现页已被释放、组件卸载这三处都先调它再清子节点。`pdfEngine.ts`:记下「第一个 PDF 打开之前页面上已有的字体」,最后一个 PDF 页签关掉时把之后多出来的都从字体表删掉(字体表是整页共用的,只能等最后一个页签关,否则会抽走其它 PDF 页签正在用的字体)。**修后实测**(同一条开关路径):文字版六轮关后 +79 / +92 / +88 / +88 / +90 / +91 MB——不再逐轮增长;字体数每次关后回到 0;扫描版 五轮 +150 → +212 → +259 → +274 → +274 MB(增量 62 / 47 / 15 / 0,封顶;修前同一条曲线是 172 → 383 且第五轮仍在 +22——剩下的是解码图像的有界缓存,哪一层没查)。第一轮之后留下的约 80–90 MB 是首次打开 PDF 时载入的引擎代码与浏览器缓存,一次性的,下次打开复用 |
| ② 守卫 | `pdf-suite.py` 末尾新增两条,跑在**自己的新实例**上(4 轮开关,逐轮读渲染进程私有内存):`pdf_close_release_footprint_flat`(第 4 轮减第 1 轮 < 40 MB)与 `pdf_close_release_drops_pdf_fonts`(关后字体表不多出 PDF 的字体)。**红控实做**:把修法 stash 掉重建,两条当场红(drift +73.2;fonts 0 → 4);恢复后 **29 / 29**。第一次把守卫放进主实例误红:那时主实例已揣着约 1.6 GB 的解码图像缓存(扫描版 PDF 的页),读数在 ±60 MB 里呼吸——这条本身是一条观察(见 N4 的去处)。顺带修掉 pdf-suite.py 里写死的仓库旧路径(`Desktop\PyProjects\…`;仓库搬家后这套件根本起不来,教训 L69 同型) |
| ③ 查清(做法) | 对自己的测试实例做调用栈采样(约每秒 50 次 `SuspendThread → GetThreadContext → StackWalk64 → ResumeThread`,恢复写在 finally;每帧报模块 + 偏移;把样本分成「在等」与「在忙」)。三处坑与排查顺序记在 lessons L71。长盯一个实例 10 分钟(每 10 秒读一次浏览器进程 CPU):耗的时段里抓到 5 段共 131 个「忙」样本 |
| ③ 查清(看到什么) | 耗电的是浏览器主进程里两个线程:**主界面线程**(消息循环)+ **界面自动化组件自己起的工作线程**(栈底 `BaseThreadInitThunk ← UIAutomationCore`)。忙的样本全是「在响应别的进程发来的请求」:RPC 服务端分派(`RPCRT4!Ndr64AsyncServerCall64 ← NdrStubCall3 ← combase!CStdStubBuffer_Invoke`)、窗口消息处理(`USER32!CallWindowProcW` → 浏览器自己的窗口过程)、`UIAutomationCore`(28 个忙样本里 21 个、47 个里 47 个)。**没有一帧输入法模块**——上午的头号嫌疑排除;二号嫌疑(启动参数)不在路径上,同样排除。我们的进程:程序主体 0.06–0.27 CPU·秒/10 秒,页面渲染 / GPU / 网络 / 存储 0.00 |
| ③ 查清(什么时候耗) | 跟着「owner 是不是在自己的查看器窗口里干活」走:17:22–17:48 前台是 ai-project-viewer.exe 时持续耗(每 10 秒 0.4–0.6 CPU·秒,折合每分钟 2.6–3.7);17:49 他切到别的程序后立刻安静(0.00–0.09,之后十多分钟全安静);上午 13:15–13:51 耗、13:53 之后安静是同一条规律。18:54 起探针等了四次(共约 30 分钟)都没等到,没抓到发送方。`UiaClientsAreListening()` 整天都是 1,不能当判据。另:phase3 开头读数里浏览器主进程 1.3–1.4 CPU·秒/20 秒是**启动后头 20–30 秒的一段启动活动**(同配方复测:头 20 秒 0.69、之后 10 秒 0.00),不是这件事。**结论**:这台桌面上有个程序,在 owner 用查看器时通过界面自动化接口读查看器的窗口,连藏着的测试实例(同标题)也一起读;浏览器内核替它服务,每被读一次就耗一点 |
| ③ 没查清 | **是哪个程序在读**。两个探针写好了(`idle_sender.py`:我们忙着的那一刻,谁被卡在跨线程发消息里——内核等待原因 13;`idle_partner.py`:与我们的忙时刻同步耗 CPU 的线程),都要等它正在耗的时候才抓得到。候选 = 这台桌面上装了界面自动化组件、又不是只给自己窗口用的程序(通义输入法服务、联想 SmartConnect、ChatGPT、WorkBuddy、Codex 的电脑操作助手、PixPin、腾讯电脑管家、微软电脑管家等),没做排除。对使用者的实际影响:正常只开一个实例时,这件事只在他正用着这个窗口的时候发生(窗口本来就在干活),窗口最小化 / 在后台时不耗(实测 0.09);同标题的第二个实例被一起读,是测试 / 基准环境特有的现象。程序侧没有可改的(耗的是浏览器内核在替外部请求服务),不归本批修 |
| ④⑤ 测试工具 | 基准 B / D 档:启动计时改为「从进程启动到窗口创建」(原先窗口出来之后才起表,恒为 0),另记「从进程启动到文件树出现」并加同口径闸;CDP 重试步长 0.5 秒 → 0.05 秒。实测(两轮):窗口 42 / 63 毫秒、树首显 647 / 641 毫秒(普通库)对窗口 41 / 42 毫秒、树首显 588 / 610 毫秒(十万文件库)。基准 A / D 档与 phase3 的空闲 CPU:拆成「我们的进程」(程序主体 + 页面渲染 + GPU + 工具进程;闸 < 0.6 CPU·秒/60 秒,D 档 < 1.5 / 30 秒,phase3 20 秒读数 `idle_cpu_ours_low` < 0.5)与「浏览器主进程」(基准里单独一条闸,失败文案写明「别的程序在读窗口」;phase3 只记进文案)。E 档夹具每次开跑前还原到种子提交(同一天第二次跑带着上一次改过的文件起跑,自己的「起步是干净的」闸必红——这次连红两轮才发现) |
| 守卫自检臂 | 最终构建 0.8.43 上 phase3 首跑 218 / 220:`git_indicator_lands_without_activation` 与读同一个布尔量的 `spec025_avatar_and_status_not_crushed` 红——states = {QuantTrading: None, AgentCopernicus: clean, MyProxy: None}:那条守卫只等第一个项目的 git 标记出现就断言第二个项目的也在,而这次第二个项目的扫描晚到一步(三个都是 owner 机器上的真实仓库,耗时本来就有波动)。守卫改成等两个该出标记的项目都出现再判;重跑 **220 / 220**(提交 6aa2f31) |
| 自测(节流构建,版本号 bump 前) | check **0/0**+vitest **216/216**(+5)+基准 B / D / E 单档全过+git-suite **37/37**+watcher-freeze-guard PASS+acceptance-r3 **8/8**+recent-suite **21/21**+phase3 **220 PASS** |
| 自测(最终构建) | 0.8.43:cargo 155/155、update-watch-suite PASS、phase3 220/220(首跑 218,守卫竞态,见上)。**0.8.44(最终构建)**:check 0/0、vitest 216/216、cargo 155/155(1 ignored)、pdf-suite **29/29**(含两条新守卫;红控见上)、update-watch-suite **4/4 PASS**(发版必跑)、phase3 **220/220**(空闲读数:我们的进程 0.09、浏览器主进程 0.34 CPU·秒/20 秒) |
| 版本 | 0.8.43 四处 bump,源码提交 025be5b,**已发体验渠道 2026-12-19 18:33**(publish-experience:源码闸 clean at 025be5b;staged 0.8.42→0.8.43;核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 的 exe 8,691,712 字节、UTF-16 版本串含 0.8.43 且不含 0.8.42,FileVersion 0.8.43,md5 9c52de4efce592b8f4901048d7047e5b;update.json 188B 无 BOM)。同版带出 0.8.42 之后已提交的脚本 Run 干跑闸(e2eff2d)。0.8.44 四处 bump,源码提交 4dd2e5a,**已发体验渠道 2026-12-19 19:44**(publish-experience:源码闸 clean at 4dd2e5a;staged 0.8.43→0.8.44;核对同目录的 exe 8,692,224 字节、UTF-16 版本串含 0.8.44 且不含 0.8.43,FileVersion 0.8.44,md5 52c7249606d7cd4a3926aa27b4e6dee0;update.json 179B 无 BOM)。两版都没有界面变化,未做视觉终审 |
| 行为变化 | 文件被连续改写时,侧栏改动数徽标与 Git 面板的刷新从「每批一次(实测每秒约 4 次)」变成「每秒至多 1 次」,最后一次改动不丢。PDF 这边使用者看不出差别,只是关掉后内存真的回来 |
| 内存账 | git 节流:产品侧零新增常驻(两个按项目路径键的小表:上次刷新时刻、末尾定时器,项目移除时清掉)。PDF 释放:零新增常驻(一个「打开 PDF 前已有字体」的集合,最后一个 PDF 关掉时清空);换来的是每次关 PDF 页签当场归还画布位图(本机 100 页文字版约 5 张 × 17 MB),此前逐次累积 |
| 教训 | L70(数「多少次」要数事件,别采样状态)、L71(空闲耗电先抓调用栈;ctypes 走栈三处坑)、L72(量「关掉后有没有真释放」要逐进程读原生内存,JS 堆平不代表没漏) |

#### 2026-12-19(夜)第二批已知问题收口:PDF 页签关后整套页面节点(0.8.45)、扫描版内存的层、git 再减、测试实例抢前台、临时文件(owner:「“还留着的”几个问题，都要处理干净…所有你留着的问题全部都要处理干净」「我的原则就是没用的全部都删掉」;spec-028 §七 N2–N6;教训 L73–L76)

| 档 | 结果 |
|---|---|
| 结论 | 上一份汇报「还留着的」几条当轮处理完:①**PDF「每开关一次多 5 个游离节点」——真查下去是关掉的页签整套页面节点被攥着,修掉**;②**扫描版 PDF 关后留的内存——查清两层的归属,应用侧无可修**,守卫照真相改写;③**git 再少起两个——每分钟 180 → 60**;④**空闲耗电是哪个程序在读窗口——见下「④」行**;⑤查的过程中顺带查出并修掉**测试实例一直在抢 owner 的前台**(含更新套件里一次真弹窗);⑥基准留下的十万个文件删掉,基准与各套件改成跑完自清。随 **0.8.45 发体验渠道**(2026-12-19 22:31)。**12-20 夜续**:④空闲耗电查清(读窗口的是通义输入法的界面客户端进程,只持续读前台窗口,程序侧无可改);基准 A 档空闲闸在 0.8.45 测试构建上复跑通过 |
| ① 查清 | 「每轮多 5 个」是 `Memory.getDOMCounters` 的口径。换 `Runtime.queryObjects` 在强制回收后数活着的对象:关掉的 PDF 页签整套页面都在——100 个页槽、工具栏按钮、页签右键菜单、画布、文字层。堆快照从页面节点反向走引用链(排除调试会话自己的句柄、节点自身的子树),最短链 = pdf.js 模块的 `GlobalWorkerOptions` → 它的私有槽位 `workerPort` → 上一个(已 terminate 的)后台线程对象 → 线程上的事件监听闭包 → 我们 `PdfViewer` 组件的作用域 → 页面节点。读代码坐实:每次开 PDF 都把新建线程写进这个模块级槽位,关的时候只停线程、自己的变量置空,槽位没清;pdf.js 只在下一次 `getDocument` 时替换它、从不清空 → 最后关掉的那个 PDF 页签的整套页面一直被攥着,直到下一次开 PDF 才被顶替。(探针自己也有份:`queryObjects` 返回的句柄会钉住对象,量完不 `releaseObject`,下一轮的「涨」就是探针造成的——最初报的「每轮一份、三轮三份」里有两份是这么来的) |
| ① 修 | `pdfEngine.ts` 的 `releaseEngineIfIdle()`:最后一个 PDF 页签关掉时 `lib.GlobalWorkerOptions.workerPort = null`。另试过「等 pdf.js 把文档销毁完再停线程」(最多等 2 秒)——实测对内存没有可见影响,撤回,保持「最后一个 PDF 一关线程立刻停」 |
| ① 守卫 | `pdf-suite.py` 新增 `pdf_close_release_dom_roots`:关后强制回收,`queryObjects` 数游离的 `.pdf-viewer` / `.page-slot`,只许剩编译模板那 1 个。**红控 = 修前同一数法**:修前(0.8.44 构建)堆快照里 101 个页槽活着,修后 `{roots: 1, slots: 1}`(模板) |
| ② 查清(带调试口) | 内核内存明细(逐分配器):扫描版关后留下的只有两块——(a)「缓冲区」分区里每轮多 3 块、攒到 10 块(这份 14.0 MB 的扫描版 PDF,每块 18.7 MB)就不再涨的**文件大小的大块**;(b)合成器的光栅图像缓存 `cc/image_memory/…/at_raster`(可丢弃内存),每轮 +26–39 MB、有上限(六轮 223 MB 时仍在涨,总量已平)。画布位图与临时内存在关的瞬间就还干净了 |
| ② 查清(是谁的) | (a) 与 PDF 无关:只调「读文件字节」这一个内部命令、不开任何页签,读 9 次 → +186 MB,强制回收压不掉——9 个「直接映射」大块,每块 = 响应体攒进翻倍扩容的缓冲区后的容量。**是调试通道造成的**:自动化通过浏览器调试接口(CDP)连上去,内核为「取响应体」这个调试功能把每个响应体留在内存里(本机最多 10 块)。复测:预置状态文件恢复页签,起**不带调试口**的实例,改文件触发重读 6 次,只用 psutil 读 → +14 → +28 → +42 → +52 → **−35 → −52 MB**(垃圾回收一到就还了)。使用者平时没有调试通道,这一块不存在。(b) 是浏览器对所有程序一视同仁的可丢弃缓存,内存紧张时自动让出,应用侧没有接口清。→ **扫描版 PDF 这条观察结案:应用侧无可修**;上一条账上「封顶值与层级没查」到此补齐(上限 = 10 块文件大小 + 合成器缓存上限) |
| ② 守卫 | `pdf_close_release_scan_bounded`:扫描版六轮开关,后三轮渲染进程私有内存的极差 < 40 MB(六轮实测第 4–6 轮 200 / 198 / 200 MB);旧的 `pdf_close_release_footprint_flat` 改成每次读数前先强制回收、取树里最大的那个渲染进程、比第 2–4 轮(极差 < 40 且第 4 轮不高于第 2 轮 25 MB)——不改的话同一份构建四轮读出 199 / 211 / 75 / 74(回收时机的毛估) |
| ③ 修 | `git.rs`:一次快照原是三个 git.exe(查仓库根 / 查状态 / 查提交列表)。现在:仓库根用「从项目文件夹往上找最近的 `.git`」这个不起进程的走法核对,对得上就复用上次的答案(删库、新建库、嵌套库都会走偏 → 重新问 git;「不是仓库」也照样记);提交列表按「仓库根 + 范围 + HEAD」记在会话内,HEAD 不变不重查(`git status --porcelain=v2 --branch` 本来就报 HEAD)。各有上限(64 条 / 16 条,几 KB);`git status` 报「不是仓库」而根来自记忆时重新问一次。浅克隆加深、`git replace` 这类 HEAD 不动而历史变了的情形,要到下次 HEAD 移动或重启才看到——接受 |
| ③ 实测 | 基准 E 档同一套锤击(10 个文件、60 秒、284 次写入):**60 个 git.exe**(三轮一致;上一版 180;未节流 717),风暴过后徽标仍是 10、零无响应 |
| ③ 守卫 | cargo **+4**:`memo_root_and_commits_survive_unchanged_snapshots`(未提交改动只动状态、不动根与列表;新提交才重读)、`memo_root_follows_git_init_and_removal`(非仓库 → 建库 → 删库三步都看见)、`memo_root_sees_a_nested_repo`、`memo_commits_are_per_scope`(同一 HEAD 两个范围各记各的)。基准 E 档门槛 210 → 110(一次快照一个 git.exe + 余量;修前 180 会红) |
| ④ 空闲耗电 | **查清:读窗口的是「通义输入法」的界面客户端进程(`QianwenIMEUiClient.exe`);它持续读的是拿到焦点的那个窗口——程序侧没有可改的。** 怎么查到的(2026-12-19 夜 → 12-20 夜):①正控——让一个自己起的界面自动化客户端读诱饵实例一次(31 个界面元素),浏览器主进程烧约 12 毫秒 CPU,与平时观测同量级;读者等回话时的线程状态与任何空闲线程一样,前两天按等待状态找候选的方法分不出它。②「刺激—反应」——界面变 120 次(小改 / 大改各 30 次 × 2 轮,带空调用对照),全机器没有任何进程跟着动 → 不是被界面变化唤醒,是它主动来读。③线程表里的 CPU 时间按 15.6 毫秒一档跳,小动作量不出来;改用进程级时钟周期数。④靠调用栈当场认读者的猎手三版都没过自检,弃用;换成「谁的 CPU 跟着我们的浏览器一起涨」,过了自检(已知读者 12.0 vs 4.3 毫秒 / 拍,t = 9.3–9.6,两次)。⑤**定案的一招 = 绊线窗口**:自己建一个标题叫「AI Project Viewer 0.8.45」、窗口类同名的假窗口(工具窗、不上任务栏、不激活、放屏外),任何程序要用界面自动化读它都得先给它发一条消息,发的一方在窗口回话前一直卡着——收到查询就把回话拖住 150 毫秒,同时查全机器线程表。**建了 7 个窗口,7 个都在建出来的一秒内被读;记录到发信线程的 5 次,5 次都是它**:第一条查询(界面自动化根对象)到达的那一毫秒,全机器唯一一个新卡在「跨线程发消息」上的线程属于 `QianwenIMEUiClient.exe`(同一个线程号);换成无关标题「Untitled Probe Window」的对照窗口同样被读、同样抓到——它见新窗口就先读一遍(6 条查询:根对象 / 客户区 / 控件类型,整套两遍,约 0.9 秒)。这个进程受系统保护、打不开,所以此前所有按调用栈找的办法都看不见它;12-19 晚账上「输入法已排除」是从我们自己这边的栈推的,推错了,已更正。⑥什么时候重读(耗电大):只跟着「窗口是不是在前台」走——12-19 的两段持续耗(13:15–13:51、17:22–17:48,每分钟 2.6–3.7 CPU·秒)都是 owner 正在查看器里干活;12-20 晚 21:53–22:20 他一直没碰查看器(在用有道云笔记 / Chrome / Warp),他的实例每两分钟只有 3–11 次小动作;不拿焦点的诱饵实例(零项目)25 分钟只被读走约 0.2 秒 CPU(单核 0.015%)。⑦基准 A 档「空闲耗电」没过的那条(2.48 CPU·秒/60 秒):测试实例当时启动就抢了前台(见 ⑤ 行),输入法把它当成正在用的窗口来读——0.8.45 起测试实例不再拿焦点,A 档单档复跑两次(2026-12-20 22:21 / 22:25,0.8.45 测试构建)空闲两条闸都过:屏外可见口径 0.14 / 0.06 CPU·秒/60 秒(我们的进程 0.08 / 0.00,浏览器主进程 0.06 / 0.06;12-19 没过时 2.48,闸 < 1.2),隐藏口径 0.2 / 0.19;「从进程启动到界面就绪」500 / 517 毫秒。第一次跑另有一条红:旧的启动计时口径 2252 毫秒——它从脚本开始准备就计时(二进制扫描、新鲜构建检查、PowerShell 清残留),机器忙时这一段就占了 1.75 秒;该口径同夜退役为只记录,闸只留「从进程启动算」(教训 L69);改后复跑 A 档 ALL PASS。对使用者:查看器在前台打字 / 操作时,浏览器进程多花约单核 4–6% 替输入法服务;在后台时不耗。要去掉只能在通义输入法那边关(哪个开关我没法替他试),查看器这边没有可改的 |
| ⑤ 查清 | 挂在后桌的后台哨兵顺手每 0.5 秒记了一次前台窗口属于谁:**每个测试实例启动后,前台都换成了它**(owner 在 Warp、记事本、Typora 里干活时都发生过),实例退出才还回去。受控启动复测:启动后 0.52 秒 `GetForegroundWindow` 返回测试进程的**不可见**主窗口(位置 154,62,还没挪屏外)。原因:窗口配置里「创建时聚焦」缺省为开,测试模式只跳过了「显示窗口」;WebView2 创建完成时把焦点交给了这个不可见窗口。另一条:更新套件模拟「更新后重启」时第二个实例把请求交给已在运行的实例,single-instance 回调无条件「显示 + 聚焦」——隐藏实例的窗口真的在屏上弹出来(新守卫当场报 `[FOREGROUND STOLEN]`)。持续了多久不知道:此前没有任何东西量过前台归属 |
| ⑤ 修 | (当夜续:这一条也是基准 A 档「空闲耗电」没过的根源——测试实例抢到前台后,通义输入法把它当成正在用的窗口来读,见 ④ 行)`tauri.conf.json` 主窗口 `"focus": false`(tao 只在创建那一刻用这个标记,窗口照常可聚焦;正常启动靠 `show()` 拿到焦点,托盘恢复走 `set_focus()` 不变);`lib.rs` single-instance 回调在 `AIV_HIDDEN=1` 下直接返回;`aivlaunch.park_offscreen` 先给窗口加 `WS_EX_NOACTIVATE`;`aivlaunch.watch_foreground(proc)` 每次启动后盯 6 秒前台归属 |
| ⑤ 守卫 / 实测 | phase3 与 pdf-suite 各加 `test_instances_never_foreground`。修前受控启动 0.52 秒前台被换;**修后 6 秒内前台一直是原窗口**。更新套件修前守卫报 `[FOREGROUND STOLEN]`,修后 4/4 无报 |
| ⑥ 清理 | 删 `%TEMP%\aiv-bench`(105,441 个文件,硬链接都指向文件夹内部;内容 2.6 MB)与旧复现目录 `pv-mdtask-repro-20261206`;套件留下的 33 项由新加的自清扫掉。基准退出时 `clean_bench_fixtures()`(只留 results.json;`AIV_BENCH_KEEP=1` 保留);`aivlaunch.sweep_temp()` 注册 atexit 清 `%TEMP%\aiv-*`(排除 aiv-bench),phase3 / pdf-suite / update-watch 已接。E 档验证:跑完目录里只剩 614 字节 |
| 自测(最终构建 0.8.45) | check **0/0**、vitest **216/216**、cargo **159/159**(1 ignored,+4)、pdf-suite **32/32**、update-watch-suite **4/4**(发版前 + 发版后各一次)、phase3 **221/221**(含 `test_instances_never_foreground`)、基准 E 档单档 ALL PASS(60 个 git.exe)。发版后那次 update-watch 首跑连不上调试口:是我同时挂着的诱饵实例占了单实例锁(测试工具互相干扰,不是产品问题),停掉诱饵后 4/4 |
| 版本 | 0.8.45 四处 bump,源码提交 4590e56,**已发体验渠道 2026-12-19 22:31**(publish-experience:源码闸 clean at 4590e56;staged 0.8.44→0.8.45;核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 的 exe 8,706,560 字节、UTF-16 版本串含 0.8.45 且不含 0.8.44,FileVersion 0.8.45,md5 d9b0e1cf6b809700c4ddb71683629ac6;update.json 282B 无 BOM)。没有界面变化,未做视觉终审;「创建时不聚焦」对正常启动的影响只从 tao 源码核对(标记仅在创建那一刻生效、窗口仍可聚焦),**owner 2026-12-20 已验**:回「我现在左上角就是0.8.45啊」= 更新后自动重启、窗口照常出现、左上角版本号对(本条唯一的检查点);「创建时不聚焦」不影响正常启动由此坐实 |
| 行为变化 | 文件连续改写期间:同一项目每秒至多一次 git 快照,且 HEAD 没变时每次只起一个 git 进程(此前三个)。PDF:关掉最后一个页签后整套页面可回收。测试启动:窗口创建时不拿焦点;别的实例再启动时隐藏窗口不再被唤起。正常使用看不出差别 |
| 内存账 | 新增两张会话内小表(仓库根 64 条、提交列表 16 条,合计几 KB)。PDF:换来的是最后一个关掉的 PDF 页签的整套页面节点(本机 100 页 PDF 约 470 个对象)从「一直被攥着」变成当场可回收 |
| A 档复跑(0.8.45 测试构建,2026-12-20 22:21 / 22:25) | 屏外可见口径 0.14 / 0.06 CPU·秒/60 秒(我们的进程 0.08 / 0.00、浏览器主进程 0.06 / 0.06;12-19 没过时 2.48,闸 < 1.2);隐藏口径 0.2 / 0.19;从进程启动到界面就绪两次各三回:500 / 493 / 466 与 517 / 425 / 442 毫秒。**第一次跑有一条红**:旧的启动计时口径 2252 毫秒——它从脚本开始准备就计时(二进制扫描、新鲜构建检查、PowerShell 清残留),机器忙时这一段就占了 1.75 秒;改成只记录,闸只留「从进程启动算」(教训 L69);改后复跑 A 档 ALL PASS |
| 教训 | L73(第三方库的模块级槽位会替你攥着句柄;「每轮只多 N 个」别按数字小放过)、L74(调试通道开着时内核替调试器留响应体——量内存要分「带调试口量层 / 不带调试口下结论」)、L75(隐藏 ≠ 不拿焦点;零打扰要量前台归属)、L76(测试工具的临时文件跑完自清)、L77(认「谁在读我们的窗口」靠绊线窗口,不靠等待状态与调用栈;别凭我们栈里没输入法模块就排除输入法) |

#### 0.8.46 PDF 一打开就完整显示、扫描件不再是白纸(2026-12-21,owner 报障三条带截图;spec-029;教训 L78、L79)

| 档 | 结果 |
|---|---|
| 结论 | owner 报的三条全部修掉,随 **0.8.46 发体验渠道**:①**所有 PDF 一打开空白、拖滚动条才出内容**——修掉;②**JBIG2 扫描件怎么滚都白**——修掉(同一条通路顺带修好 JPEG2000);③他没报、同一处查出的**非内嵌中日韩字体丢字**——修掉。做的过程中量内存又查出一处旧缺陷并修掉:**关页签那一刻屏幕上的画布没有当场清零**(0.8.44 那次修复的清理实际空转)。没有界面变化 |
| 报障 | 原话:「这个 PDF 阅读功能有问题:1. 这个文件下面内容全是空白。2. 不管是什么 PDF 文件,一开始显示的都是空白,只有在拖动阅读器窗口的滑块向下滑动,才会显示内容。3. 上面提到的这个文件,即使这样操作也不显示任何内容。」(一份 1997 年论文的扫描版,17 页) |
| ① 查清 | 隐藏实例给画布进出、取消事件装钩子,逐毫秒记:打开后约 17 毫秒内渲染被触发 3 次(首次布局 / 滚动观察器初次回调 / 缩放 100% → 适宽);每次重入对上一遍还没画完的页再起一个绘制并取消上一个,**被取消的那个在收尾时调用「释放整页」**——取消后继任务、把后继画布宽高置零并移除、把页从「已渲染」名册划掉;之后没有任何东西再触发 → 白到下一次滚动。10/10 轮复现(扫描件 3 + 文本 3 + 纯隐藏 4)。自 0.7.8(4566df3)起就在;时间上紧跟 0.8.44 的 PDF 改动,按提交史排除 |
| ① 修 | `PdfViewer.svelte`:在途登记从「页 → 渲染任务」改成「页 → 这次绘制」(任务 + 自己的画布 + 缩放),**任何 await 之前登记**;`renderVisible()` 对「已按当前缩放画完」或「正按当前缩放在画」的页跳过;每次绘制在每个 await 之后核对「还是不是我拥有这页」,不是就**只释放自己那张画布**、静默退出;只有「仍是我、且真的失败」才释放整页。`[aiv-pdf] STACK` 这行日志自此只代表真失败 |
| ② 查清 | 那份文件第 2–17 页每页是一张 3470×5340 的 JBIG2 图 + 隐形 OCR 文字层。引擎(pdf.js 6.3.289)解码 JBIG2 / JPEG2000 用随包的 WASM 组件、读中日韩字符表用 `cmaps/*.bcmap`,要调用方用 `wasmUrl` / `cMapUrl` 指路——我们从立项起只调 `getDocument({ data })`。控制台一串 warning(`Ensure that the wasmUrl API parameter is provided` → `JBig2 failed to initialize` → `Unable to decode image`),画布全白、文字层照建。对照实验(浏览器外同一份文件、第 2 / 4 页):不给位置 0 / 0 墨点,给了 1324 / 1661。只读盘点 owner 机器上 1502 份 PDF:15 份 JBIG2、22 份 JPEG2000(此前这些页全白),1 份中译书丢字 |
| ② 修 | 新模块 `services/pdfEngineAssets.ts`(**唯一清单**:`wasm/jbig2.wasm`、`wasm/openjpeg.wasm` + 四份许可声明 → `pdfjs/wasm/`;`cmaps/*.bcmap` → `pdfjs/cmaps/`;明确不带的两个 wasm 各带理由)+ `vite.config.ts` 内联插件(构建结束拷进 `dist/`、开发服务器同路转发;不提交进 git,永远与装的引擎版本一致)+ `getDocument` 展开 `engineAssetUrls(document.baseURI)`。**不带**标准字体(820 KB)、**不开**色彩管理。安全策略没动——不给标准字体地址时引擎走主线程同源取数(`connect-src 'self'` 已覆盖),WASM 在工作线程里编译(读引擎源码核对;守卫实测) |
| 夹具 | `make-fixtures.py` 新增三个手拼样本(不含任何论文内容):JBIG2 / JPEG2000 / 非内嵌中文 CID 字体。浏览器外用引擎的真 WASM 解码器验:不给组件 0 墨点 → 给了 20,913(占页面 34.9%)/ 16,384(27.3%);中文样本不给字符表文字为空 → 给了六字齐全 |
| 守卫 / 红控 | pdf-suite 32 → **40 项**(清单见 §3)。**红控**:前 6 条新守卫在未修的 0.8.45 构建上全红——打开后第 2、3 页无画布、记到 3 次取消;两个样本墨 0.0%;组件地址取回的是 458 字节的首页占位;中文样本文字层为空。**如实记一条**:「切回页签」那条在 0.8.45 上第 5–9 页最终**有墨**(恢复滚动位置那次事件自己补回来了),它红在「过程中 5 次取消」——守卫里保留这一条,因为修后的契约是全程零取消 |
| ③ 顺带查出并修掉 | 做内存账时发现:关页签后攥住的 3 张画布宽高原样(1942×2748 / 1359×2091 ×2,合计 44 MB 位图)。读 Svelte 5.57.1 源码坐实:`onMount` 与组件顶层 `$effect` 推迟到挂载后才创建、销毁按创建顺序拆,模板里的页槽先销毁(`use:registerSlot` 的 destroy 清空 `slots`)→ 卸载清理里那句「把页槽里的画布清零」遍历空表,0.8.44 起一直空转。既有三条释放守卫读数前先强制回收,分不出「当场释放」与「被回收收走」。修 = 清零挪进页槽自己的 destroy(页槽没了,里面的画布当场清零,不依赖清理顺序),卸载清理里那句循环删掉;新守卫 `pdf_close_zeroes_on_screen_canvases`(关前把在屏画布的引用存在 window 上,关完读宽度必须全 0):修前原样 → 修后全 0(同一对照实验,同一构建前后各一次) |
| 内存账 | 新增**常驻:零**——两个解码组件(二进制约 350 KB)只在文档的工作线程里按需加载,关页签随线程释放;字符表与组件是磁盘 / 程序本体的体积(程序本体 +1.08 MB)。**打开期间的如实数字**(owner 那份扫描件的副本,隐藏实例、带调试口、渲染进程私有字节):空闲 40 MB → 打开(窗口内 3 页,不滚动)约 390–420 MB → 关后 70–105 MB(六轮 70 / 86 / 91 / 87 / 100 / 105,逐轮增量在收敛,浏览器侧的可丢弃缓存,与 12-19 查清的层同属)。**修前打开这份文件更省内存——因为页面图根本没解码、页面是白的**;3470×5340 的扫描图解码成位图本来就是每页几十 MB,渲染窗口 ±2 页封顶。探针教训:第一版量出「每轮 +65 MB、整套节点活着」,是探针自己的元素句柄(`wait_for_selector` 返回的句柄没 dispose)钉住了第 1 页画布——全程页面内派发事件复测归零(L79) |
| 自测(最终构建 0.8.46) | check **0/0**、vitest **220/220**(+4:`pdfEngineAssets.test.ts`)、cargo 未跑(Rust 零改动)、pdf-suite **40/40**、phase3 **221/221**、acceptance-r3 **8/8**;owner 文件副本在新构建里不滚动打开,第 1–3 页墨 4.3% / 9.0% / 13.6%、零报错(预核,不替代他验)。发布后程序本体里确实带着组件:发布件与过守卫的测试构建同为 9,786,368 字节,比 0.8.45 多 1,079,808 字节 = `dist/pdfjs/` 174 个文件压缩后的体积(实测 brotli 1,067,787–1,070,399 字节)+ 少量前端代码 |
| 版本 | 0.8.46 四处 bump,源码提交 3a61aa3,**已发体验渠道 2026-12-21 16:52**(publish-experience:源码闸 clean at 3a61aa3;staged 0.8.45→0.8.46;核对 `%LOCALAPPDATA%\AIProjectViewer\updates\` 的 exe 9,786,368 字节、UTF-16 版本串含 0.8.46 且不含 0.8.45,FileVersion / ProductVersion 0.8.46,md5 80757de1ccf77adef82ac0cc2733417e;update.json 202B 无 BOM)。没有界面变化,未做视觉终审。**唯一检查点**:owner 点 Update → 重开那份 PDF → 一进去第 2 页起就能看到扫描的页面,不用滚动 |
| 行为变化 | 所有 PDF 一打开就有内容;JBIG2 / JPEG2000 扫描页与非内嵌中日韩文字能显示了;关 PDF 页签的当下就归还屏幕上页面的画布位图。其余不变 |
| 教训 | L78(画布元素在 ≠ 画出来了;引擎外置组件要应用自己带)、L79(Svelte 5 卸载清理里模板登记的表是空的;「当场释放」要攥住引用越过释放点量;量内存的探针自己别留句柄) |

### 4.10 Phase 7 Git Review(2026-10-10,spec-007;全部通过)

| 档 | 结果 |
|---|---|
| cargo | **76/76**(git.rs 新 13:porcelain v2 解析/renamed TAB 实证/§174 子目录 scope/ahead-behind 真克隆/冲突 U 双组/diff 守卫截断/空仓+detached/非 Git/路径消毒/安全旗标) |
| vitest | **25/25**(gitFormat 新 6:badgeText 0/99+/relativeTime 各档/marksByRel staged 优先) |
| svelte-check | 0 错 0 警 |
| git-suite | **24/24**(见 §3 行;含 owner 可见路径:↻ 后徽标 7→8→7 往返) |
| phase3-suite | 44/44 防退化 |
| acceptance-r3 | 8/8 |
| pdf-suite | 19/19 |
| 版本 | 0.6.7 三处已核 |

#### 0.6.8 返修轮(2026-10-10,owner 0.6.7 复验三反馈;全部通过)

| 档 | 结果 |
|---|---|
| cargo | **77/77**(+1 parse_commit_detail:改名/作者/文件;log 解析补 author 字段) |
| vitest | **33/33**(+8 diffSideBySide:分段/拉链对齐/折叠计数/路径提取) |
| svelte-check | 0 错 0 警 |
| git-suite | **30/30**(+6:side_by_side 双侧/hides_file_tabs/name_dir_letter_split/commit_time_unit_fixed/commit_detail_drill/commit_diff_back_close) |
| phase3-suite | 44/44 防退化 |
| acceptance-r3 | 8/8 |
| pdf-suite | 19/19 |
| 截图自评 | 面板+并排各一张(视觉工具核:分段/计数徽章/提交图形列/HEAD 胶囊/行对齐/折叠条落地,时间 "1m ago") |
| 版本 | 0.6.8 三处已核 |

### 4.11 Phase 8 RUN/Trust(2026-10-10,spec-008;全部通过)

| 档 | 结果 |
|---|---|
| cargo | **86/86**(run.rs 新 8:argv 无 -ExecutionPolicy/cmd /K 构型/白名单拒绝/越界拒绝/两宿主存活性[stdin 持管法];handoff +1:.url 禁协议接线) |
| vitest | **39/39**(menuKind 新 5:script 三扩展/py-js-sh 排除/exe-msi 分裂/大小写/folder-browserText;appState +1 trust 往返+旧态无字段愈合 false) |
| svelte-check | 0 错 0 警 |
| phase3-suite | **54/54**(+10:见 §3 行;untrusted 自动取消走 test_mode_active 分支,零打扰红线保住) |
| git-suite | 31/31 防退化 |
| acceptance-r3 | 8/8 |
| pdf-suite | 19/19 |
| run-live-check(手动真机) | **PASS**:信任菜单翻转→Run Script→WindowsTerminal 控制台窗出现→脚本体执行(marker)→结束后 2.5s 仍驻留 |
| 版本 | 0.6.9 三处已核 |

#### 0.6.10 返修轮(2026-10-10 晚,owner 指令:新菜单项加入后底部右键必须仍完整显示;全部通过)

| 档 | 结果 |
|---|---|
| 现状实证 | 五种菜单底部右键(script 8 项/exe/msi/textLike/project)全部落位视口内——钳制逻辑量实际高度自适应,无需改产品代码 |
| phase3-suite | **56/56**(+3:menu_clamped_bottom_script/exe/project——断言从"菜单容器在视口内"加码到"**每个按钮**都在视口内") |
| 其余档 | git-suite 31/31+r3 8/8+pdf 19/19+vitest 39/39+check 0/0(无代码变更,防退化) |
| 版本 | 0.6.10 三处已核 |

#### 0.6.11 返修轮(2026-10-10 深夜,owner 报障:切回 Files 页签丢失;全部通过)

| 档 | 结果 |
|---|---|
| 根因 | git 视图(Phase 7 单槽)寿命未绑定面板:setSidebarMode 只翻模式不关视图,切回 Files 后 FileTabs 仍被 `{#if}` 藏着、主区仍被 diff 占着;页签数据未丢(lessons L31) |
| 修法 | setSidebarMode 离开 git 即 closeGitView + activateProject 切项目即 closeGitView(同族隐患:跨项目残留) |
| git-suite | **32/32**(+1:git_return_to_files_restores_tabs=owner 原流程复现:开页签→Git 点条目→回 Files→页签+激活页+内容回来) |
| 其余档 | phase3 56/56+r3 8/8+pdf 19/19+vitest 39/39+cargo 86/86+check 0/0 |
| 版本 | 0.6.11 三处已核 |

#### 0.6.12 返修轮(2026-10-11,owner 两 bug+诊断能力;全部通过)

| 档 | 结果 |
|---|---|
| 树右键高亮 | contextMenuTarget 瞬态独占(NodeContextMenu 挂载设/卸载清);phase3 +1 right_click_row_owns_highlight |
| demo.exe 夹具 | 假 PE(535B)→rustc 编译真程序(打印+回车退出);make-fixtures 重建,产品路径真机 launch+toast 实证 ✓ |
| 信任 toast 文案 | $derived 先写后读翻案(lessons L32);phase3 p8_trust_toggle 断言加硬到分支词 |
| 诊断导出(新) | 日志环(600 条:全局错误+boot/tab/project/git/viewer 事件)+Settings Export Diagnostics(含 live-check 页签↔主区对照+项目/页签状态+日志)→app_config_dir/diagnostics/*.txt;phase3 +1 diagnostics_export_writes_report |
| 全档 | phase3 58/58+git-suite 32/32+r3 8/8+pdf 19/19+vitest 39/39+cargo 86/86+check 0/0 |
| 版本 | 0.6.12 三处已核 |

#### 0.6.13 返修轮(2026-10-11,owner 两反馈;全部通过)

| 档 | 结果 |
|---|---|
| Run 反馈重做 | 成功无提示;失败=窗口正中 ErrorDialog(标题+原因,Esc/OK 关);phase3 p8_launch_failure_dialog(居中几何±4px+Not found 原因+无 toast+关闭) |
| 诊断区清理 | Settings 只留 Export 按钮;导出路径改由 toast 呈现(e2e 同步改);读数仍进报告 |
| 全档 | phase3 58/58+git 32/32+r3 8/8+pdf 19/19+vitest 39/39+cargo 86/86+check 0/0 |
| 版本 | 0.6.13 三处已核 |

实现期两教训(lessons L29/L30):release GUI 构建必须 `pnpm tauri build --no-bundle`(plain cargo build 缺 custom-protocol,页面 ERR_CONNECTION_REFUSED);Win11 默认终端=WindowsTerminal.exe,控制台窗不在 spawn 者进程树内,检测须系统级差集。

#### 0.7.0 Phase 9 Watcher 首发轮(2026-10-11,spec-009;全部通过)

| 档 | 结果 |
|---|---|
| cargo | **95/95**(watcher.rs 新 9:§32 忽略段过滤/rel 计算/相邻配对+不焊幻影 rename/storm 折叠/classify 全形状+**Windows Name(Both) 拆分**/真监听冒烟=tempdir 写文件批到达+忽略目录不跨 IPC) |
| vitest | **50/50**(watcherApply 新 11:needsReload 精确路径不含祖先/isGone 含目录前缀+rename from/renamedRel 文件+祖先目录+不匹配前缀) |
| svelte-check | 0 错 0 警 |
| phase3-suite | **63/63**(+5:watcher_tree_auto_add/auto_remove、watcher_active_file_auto_reload[双写 400ms 内合并一次 reload+一次 toast]、watcher_deleted_tab_state[删除态+Close Tab 真关]、watcher_rename_follows_tab[标题+active+pin+内容]) |
| git-suite | **33/33**(+1:git_watcher_auto_refresh_updates_badge——外部写/删探针,徽标自动 [8]→[7] 零手势;套件补 park_offscreen) |
| acceptance-r3 | 8/8 |
| pdf-suite | 19/19 |
| 版本 | 0.7.0 三处已核(package.json/tauri.conf.json/Cargo.toml) |

实现期两教训(lessons L33/L34):Windows 上 notify 的 rename 是**单个 Name(Both) 事件带 [from,to]**,按 From/To 两事件的心智模型写分类器必漏(树靠重列兜底掩盖根因,页签不跟才暴露);隐藏 WebView2 冻结的是定时器队列不是页面——fs 事件照常送达 handleBatch,但其中 refreshGit 的 400ms 防抖定时器冻着(git-suite 徽标涨不回落;诊断环两笔 fs-change 都在+零报错定位)。修=watcher 触发的 git 刷新走 refreshGitNow 直取(Rust 侧已合并过,前端无需二次防抖)+e2e 一律 park_offscreen。

#### 0.7.1 返修轮(2026-10-11,owner 报"一打开就卡死,点击全是 ⌛️";全部通过)

| 档 | 结果 |
|---|---|
| 根因 | **同步命令跑在原生主线程**(L35):git_snapshot(起 git.exe,真仓库 0.1–2s)被监听变成每事件批次触发,AI 会话持续写盘时主线程被占死不泵消息——小夹具 e2e 测不出(单批仅几十 ms) |
| 修复 | ①git_snapshot → async 命令+spawn_blocking(离主线程,聚焦/手动刷新的隐性卡顿一并消除)②watcherStore 单 lane 串行+忙时合并批次(防堆积,无 setTimeout——L34) |
| **watcher-freeze-guard** | 复现:持续锤击(改写+增删 ~33 周期/秒)下原生窗口 40 采样 **29 个无响应**(SendMessageTimeout WM_NULL;渲染进程当时 18ms"健康"——测错了对象);修复后 **0/83 + 渲染 10ms,PASS** |
| 全档 | phase3 63/63+git-suite 33/33+r3 8/8+pdf 19/19+vitest 50/50+cargo 95/95+check 0/0 |
| 版本 | 0.7.1 三处已核 |

#### 0.7.2 返修二轮(2026-10-11,owner"0.7.1 换装后仍启动即卡死";全部通过)

| 档 | 结果 |
|---|---|
| 根因 | **第二层独立根因(L36)**:notify-debouncer-full Windows 默认 FileIdMap,watch() 里对项目根全树 WalkDir+逐文件开句柄——真实仓库分钟级;start_project_watch 同步命令=主线程 → 冻死。小夹具毫秒级 → e2e 全绿放行 |
| 修复 | `new_debouncer_opt+NoCache`(改名配对用路径 From/To,文件 ID 缓存白付)+start/stop 全转异步+spawn_blocking |
| 真实状态验证 | owner 状态副本:修前 **75/75 无响应(CPU 满核)** → 修后 **0/75+CPU 0.4s**;bisect=禁用监听构建 0/50 一锤定音 |
| 全档 | phase3 63/63+git-suite 33/33+r3 8/8+pdf 19/19+vitest 50/50+cargo 95/95+check 0/0+freeze-guard 0/83 |
| 版本 | 0.7.2 三处已核 |

#### 0.7.3 Open Recent 首发轮(2026-10-11,spec-010;全部通过)

| 档 | 结果 |
|---|---|
| recent-suite | **15/15**(记录+MRU/cap 挤旧/菜单结构/失效置灰+报错/打开与切换/Esc/重启持久化/✕+Clear 落盘/空白页列表) |
| 全档 | phase3 63/63+git 33/33+r3 8/8+pdf 19/19+vitest **60/60**(recentList 10 新+appState recentFolders 2 新)+cargo **96/96**(paths_exist 新)+check 0/0;freeze-guard 免跑(watcher 链零改动) |
| 发版后核验 | 三处版本 0.7.3;三二进制:target\release=**dev 标识**✓、target-exp 与 updates=**exp 标识**✓——**标识字节在 4MB 窗口外,须全文件扫**(连带修了 swap-experience-client.py 的同款窗口误判) |

#### 0.7.4 行号错位返修轮(2026-10-11,owner 截图报障"行标号和行字符串没有对齐";全部通过)

| 档 | 结果 |
|---|---|
| 根因 | 全局字号走 :root CSS 变量,CodeMirror 看不见非自己施加的样式变化→缓存行高过期→**行号列(高度按旧测量显式指定)逐行漂移**;探针实证:14→20px 十二行文件偏 100px,滚动/内容溢出才偶然触发重测自愈。默认 13px 时偏移不可见——0.6 工具栏(SPEC-INFRA-003)起潜伏,owner 调大字号后显形。**非 0.7.x 引入** |
| 修复 | 字号一变即**重建**编辑器实例(watcher contentRev 重挂载同款确定性模式,§160.5 保滚动);行号随正文同字号(VS Code 行为)。弃 requestMeasure/内部 measure 路线:离屏窗 RAF 节流+行号刷新依赖 update 旗标,探针实证不愈(12 行短文件 92px 不动) |
| 全档 | phase3 **64/64**(+gutter_aligned_across_font_changes)+git 33/33+r3 8/8+pdf 19/19+recent 15/15+vitest 60/60+cargo 96/96+check 0/0 |
| 版本 | 0.7.4 三处已核;发版后三二进制全文件扫描:updates=exp 0.7.4✓、dev 完好(标识 dev);dev 构建同日重至 0.7.4 |

#### 0.7.5 字号上限轮(2026-10-11,owner"字体怎么最大加到20px就到头了";全部通过)

| 档 | 结果 |
|---|---|
| 变更 | 上限 20→**32px**(下限 11/默认 13 不变);范围收成 appState 导出 FONT_SIZE_MIN/MAX 单一常量,setFontSize 与解析自愈共用 |
| 验证 | 探针:13px 连按 25 次 A+ 到顶 **32px**,行号同字号且对齐 0 偏差;vitest 60/60(钳制 99→32)+check 0/0+phase3 64/64+r3 8/8 |
| 版本 | 0.7.5 三处已核;updates=exp 0.7.5(全文件扫)、dev=dev 标识 0.7.5 |

#### 0.7.6 Phase 10 上线前体检轮(2026-10-11,spec-011;全部通过)

| 档 | 结果 |
|---|---|
| 审计 | §184 九泄漏+十一风险逐项留证(住 SPEC §四审计表):净 14/按设计 1/特性 1/**漏已修 3+主线程 2**;一次性探针 V3(DOM 30 轮开关节点数 105→105 零增长)/V4(会话结束零孤儿,按 target 构建树+fixture 引用限定——**进程名过滤须限定构建树**,owner 体验版客户端同名共存) |
| 修复 | ①git show 两处补 --no-ext-diff/--no-textconv(§70)②cmd /K 路径 raw_arg 双层引号(探针实证:单层引号下 `a&calc&` 文件夹注入跑出 calc=注入成立活证据;**测试纪律:注入类真 spawn 测试的载荷命令必须选无害命令**,本轮 calc 弹窗已清理)③opener 授权收紧(删 allow-open-path **+opener:default,只留 open_url http/https;插件文档证实 scope 仅 IPC 层,Rust 自由函数不受影响)④git_diff/git_commit_detail+inspect/read_text/read_media/read_binary 六命令全转 async+spawn_blocking(L35 泛化) |
| cargo | **99/99**(+3:show_diff_argv 旗标/cmd 元字符单元/& 文件夹真 spawn 注入回归) |
| vitest | 60/60(无前端逻辑变更,防退化) |
| svelte-check | 0 错 0 警 |
| phase3-suite | **66/66**(+2:p10_opener_open_path_denied/p10_opener_file_url_denied——渲染层直调插件 IPC 断言拒绝) |
| git-suite | 33/33(命令转 async 后全绿=行为不变) |
| recent/r3/pdf | 15/15、8/8、19/19 |
| freeze-guard | **0/82 + webview 11ms PASS**(动了 watcher→git 链,必跑档) |
| 版本 | 0.7.6 三处已核 |

#### 0.7.7 工具栏按钮变蓝返修轮(2026-10-11,owner 截图报障"点击字体放大缩小…按钮显示蓝色";全部通过)

| 档 | 结果 |
|---|---|
| 根因 | 连点 A+/A− 落进双击窗口时,浏览器按词选中按钮标签("A+"/"+"),原生 ::selection 蓝色高亮挂在按钮上("有时"=节奏);**L40**——`.viewer-body user-select:text` 罩住工具栏,Chromium 对 button 文字默认不豁免 |
| 修复 | 全局 `button{user-select:none}`+两工具栏容器(.vtb/.toolbar)none+容器内 input 显式恢复 text(继承属性会罩坏输入框选词) |
| 验证 | 探针复刻:修前双击 selection='+' 199 蓝像素/三连击 'A+\n' 343 → 修后全空/19(基线);phase3 新守卫 `toolbar_buttons_not_selectable`(双击+三连击后 selection 必空) |
| 全档 | phase3 **67/67**(+1)+pdf 19/19+r3 8/8+vitest 60/60+check 0/0+cargo 99/99 |
| 版本 | 0.7.7 三处已核 |

#### 0.7.8 code review 修复批(2026-10-11,spec-012;全部通过)

| 档 | 结果 |
|---|---|
| cargo | **112/112**(+13:H1 多行消息[%B 尾 %x1e 分隔,夹具须 `--cleanup=verbatim`——git 默认剥行尾空白]/M2 merge first-parent[L-f12 族旗标断言同步]/L-r2 unquote 全转义集/L-r3 :(literal) pathspec[Windows 禁 `*` 用 `[xy]` 探]/L-r6/L-r1/M6 stderr 洪水[autocrlf 1500 文件不误报超时]/H2 decide 纯函数/M5 截断 BOM 样本/M11 拒绝表+msi 豁免/L-r5 % 路径拒绝/M4 代次自弃×2[真 debouncer 双 tempdir]) |
| vitest | **64/64**(+4:watcherApply 链式改名不动点/环上限) |
| svelte-check | 0 错 0 警 |
| phase3-suite | 67/67 防退化 |
| git-suite | 33/33(15 命令 async+gitStore 单飞后全绿;merge 提交详情现走 first-parent unified) |
| recent/r3 | 15/15、8/8 |
| pdf-suite | **23/23**(+4:M8 搜索中切页签零 pageerror+中断后复搜可用/M9 快切回位置比例还原 ±0.02[断言按文档占比,页缝 16px 使逐页算法不可靠]/M7 缩放风暴 settle 后每页恰一 canvas 同一 scale) |
| freeze-guard | **0/83 + webview 14ms PASS**(动了 watcher 链,必跑档) |
| 版本 | 0.7.8 三处已核;updates=exp 0.7.8(VERSIONINFO 核,字串扫描对 PE 无效) |
| 教训重演 | **L29 三度重演(2026-10-14 0.8.1)**:GUI 测试二进制又用裸 `cargo build --release` 起——e2e 白屏(ERR_CONNECTION_REFUSED);`pnpm tauri build --no-bundle` 重建后全绿。**另:仓库是 pnpm(npm 会卡死/写错结构),动依赖一律 pnpm** |
| 记档延后 | L-c6 noUncheckedIndexedAccess 实测 60 错/8 文件>D6 止损线 20,回退记档(spec-012 D12;去处=下一前端专项批次) |

#### 0.7.9 高亮返修轮(2026-10-12,spec-012 InTest 期间 owner 报障;全部通过)

| 档 | 结果 |
|---|---|
| 根因 | 树高亮单一真值=激活页签(2026-10-10 规矩)×右键瞬态独占(0.6.12)⇒ 菜单一关高亮还给旧激活文件;探针五步实证无点击穿透、非 0.7.8 引入(L41) |
| 修复 | 动作过的行保持高亮(acted 标记,动作关闭不清);dismiss 照旧回落;下次文件激活(revealInTree 咽喉)交还;forgetTree 同步清 |
| phase3-suite | **68/68**(+1 `context_action_keeps_row_highlight`;载荷=Copy-Path 非 reveal——零打扰红线) |
| 其余档 | git 33+recent 15+r3 8+pdf 23+cargo 112+vitest 64+check 0/0(watcher 链零改动,freeze-guard 免跑) |
| 版本 | 0.7.9 三处已核;updates=exp 已发 |

#### 0.7.10 前端索引访问收紧轮(2026-10-12,spec-013;全部通过)

| 档 | 结果 |
|---|---|
| 变更 | tsconfig 开 noUncheckedIndexedAccess **常开**;60 处见底——产线 22(守卫/结构改写,归型清单住 SPEC §六)+测试 38(显式断言,D1-C);零行为变化 |
| check | **0 错 0 警**(开关开) |
| vitest | 64/64(仅类型层改动,防退化) |
| phase3/git/recent/r3/pdf | 68/68、33/33、15/15、8/8、23/23 |
| cargo/freeze-guard | 免跑(Rust 零改动;8 文件与 watcher 链零交集,spec-013 D2) |
| 版本 | 0.7.10 三处已核;updates=exp 0.7.10(UTF-16 VERSIONINFO 核,无 0.7.9 残留) |

#### 0.8.7 属性弹窗:修改日期+git 历史(2026-10-17,owner 需求"右键文件看属性,含历史修改记录,硬约束=不增内存占用";已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | 右键文件/文件夹/项目标签 → Properties 弹窗:大小+修改/创建/访问时间;git 仓库的文件加 History 区(该文件最近 20 条提交,`--follow` 跨改名)。**内存账=零驻留**(他点名要的):槽位关闭时为 null,数据开弹窗现查、关弹窗即弃——不进树数据、不建缓存、不进状态文件;git 历史走 git.exe 子进程查完即退。Rust 侧 properties.rs 元数据命令(fs stat+防逃逸 resolve,同树规矩)+git_file_history(复用 parse_log/GitCommit;路径 §65 git 根相对;limit 1–100 夹紧);前端单槽 propertiesStore+PropertiesDialog(照 ErrorDialog 模式),菜单三面(树/tab/项目)统一 handoffMenu 一处加项 |
| 全档 | check 0/0+vitest 95/95+cargo **122/122**(+11:properties 5=文件属性/正斜杠 rel/目录与项目根/防 `..` 逃逸/缺失报错;file_history 6=只列该文件最新在前/limit 夹紧/跨改名/未跟踪=空非错/非 git=Err/子目录 scope 翻译)+tauri 重建×2+phase3 **103/103**(+2:properties_dialog_non_git=AIV-TestProject(非 git)弹窗时间渲染+历史区隐藏;properties_dialog_git_history=away 夹具**现造 git 仓库**,seed.txt 历史首行=「seed commit」;7 处菜单清单断言同步 +properties/+project-properties);freeze-guard 免跑(watcher 链零改动,App 仅加一行挂载) |
| 返工 | invoke 参数名 bug:fileProperties 包装传 `relPath` 而 Rust 参数名是 `rel`(Tauri 2 按驼峰映射,对不上=命令拒收)→弹窗停在错误态,phase3 首跑即拦(wait .prop-modified 超时)。修=包装传 `rel` 并留注释;守卫固化此场景 |
| 版本 | **0.8.7 三处已核**(package.json/tauri.conf.json/Cargo.toml+Cargo.lock L22);updates=exp 0.8.7(2026-10-17 16:45,UTF-16 核:0.8.7 FOUND/0.8.6~0.8.3 absent;拒发闸干净 staged 0.8.6→publishing 0.8.7;新 json 无 BOM 已核);owner 路径=Update→重启→①右键任一文件→Properties:修改/创建/访问时间+大小;②git 仓库里文件多出 History 区;③文件夹与项目标签右键同有 Properties |

#### 0.8.13 正式安装版落地:NSIS 离线大包+正式版关调试端口(2026-10-26,owner 拍板「离线大包」;spec-011 收尾遗留清偿)

| 档 | 结果 |
|---|---|
| 实现 | ①正式版 CDP 端口门禁:lib.rs 提前 `generate_context()`,按渠道标识判 `cdp_allowed`(=.exp 标识[体验版] 或 debug 构建[tauri dev]);合并逻辑抽纯函数 `merge_webview_args(current, cdp_allowed)`——正式版(默认标识+release)**永不设端口**(继承到浏览器参数也不加),`--disable-direct-composition` 全渠道保留,L48 幂等补丁语义不变(e2e 自设端口查前缀不重)。②tauri.conf.json `bundle.windows.webviewInstallMode=offlineInstaller`(对方电脑缺 WebView2 离线可装) |
| 打包 | `pnpm tauri build`(owner 点头红线闸已过)→ `target\release\bundle\nsis\AI Project Viewer_0.8.13_x64-setup.exe` **209.99 MiB**;VERSIONINFO FileVersion=0.8.13;正式 exe UTF-16 核 0.8.13 FOUND/0.8.12 absent;安装包交仓库 `离线安装包/`(owner 指定,gitignore) |
| 行为实证 | 正式版启动探针(PID 限定+AIV_HIDDEN+临时状态文件+**不设任何浏览器参数 env**,7s):主进程+6 WebView2 子进程**全树零 LISTEN**——9322 关死实证;二进制残留 1 处端口常量串=运行时门禁的死数据(行为已证不可达),留档不计过 |
| 全档 | check 0/0+vitest 100/100+cargo **131/131**(+6:formal 首写无端口/formal 继承参也不加/dev+exp 首写带端口/缺旗补齐[DCOMP→+PORT]/二遍幂等/e2e 外端口不复重)+phase3 **VERDICT PASS**(受测=正式版同款 release 二进制);freeze-guard 免跑(watcher 链零改动) |
| 版本 | **0.8.13 三处已核**;updates=exp 0.8.13(2026-10-26 16:27,UTF-16 核:0.8.13 FOUND/0.8.12 absent;拒发闸干净 staged 0.8.12→publishing 0.8.13;新 json 无 BOM 已核;**exp 二进制端口字串 FOUND+标识 .exp FOUND**——live-inspect 能力保留);体验版无用户可见变化,Update 即可 |

#### 0.8.12 外开提速+即时反馈+同文件防抖(2026-10-24 夜,owner:"启动播放器好几秒无反馈,很想再点一次"——先提方案他点头后开工;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实测 | 三路计时(mp4 真机关联,测量弹了 3 次播放器已告知):**opener 插件(open crate→PowerShell Invoke-Item)680ms 暖启;直调 ShellExecuteW 280ms;explorer.exe 托管 65ms 但吞关联错误**。定案=直调 ShellExecuteW(速度/错误保真平衡);代码里"ShellExecuteW 会阻塞数秒"的旧注释未复现,已更新 |
| 机制 | handoff.rs 手写 extern ShellExecuteW(零新依赖;CoInitializeEx MTA 护体;错误码映射:31=无关联等 13 种人话);默认程序/浏览器打开(html+http 快捷方式)/项目根目录 Explorer 全部换直调(opener 插件仅剩 reveal /select 用——它本来就是原生实现);非 Windows 保留原路 |
| 反馈 | 菜单 Open(媒体/文件夹)点击瞬间 toast「Opening xxx…」;媒体卡/二进制卡/超大卡按钮点击即变「Opening…」+禁用防连点,返回后复位 |
| 防抖 | **同文件 2 秒防抖**(Rust 端单闸,菜单/按钮/所有入口共用):同路径窗口期内重复请求静默 Ok——连点只开一个播放器(他误触三连弹的绝根);纯函数 debounce_allows 三条单测(窗口内拒/异文件放行/过期放行+16 条清道) |
| 全档 | check 0/0+vitest 100/100+cargo **125/125**(+3 防抖)+phase3 **PASS**(既有守卫不变;Rust 干跑门先于防抖,套件路径不受影响);freeze-guard 免跑(watcher 链零改动) |
| 版本 | **0.8.12 三处已核**;updates=exp 0.8.12(2026-10-24 夜,UTF-16 核:0.8.12 FOUND/0.8.11~0.8.9 absent;新 json 无 BOM);owner 路径=Update→重启→①右键视频 Open:瞬间有 Opening 提示;②卡上按钮同理;③两秒内连点不会开第二个播放器 |
| 教训 | **owner 验后当场追问"哪有快三倍这么夸张"——对,体感没有**。680→280ms 是**分段指标**(点击→系统受理),端到端=该段+播放器冷启动 1~2s,0.4s 的差埋在 2~3s 总时里,低于不看秒表的可感阈值;汇报把分段提速当整段卖点,预期管理失当。**分段指标不得当整段卖点汇报**;本版真正的体感收益=即时 Opening 提示+连点不多开(治"很想再点一次"),提速是顺手的机制清理 |

#### 0.8.11 单击唯一语义+外开文件一键按钮(2026-10-24 晚,owner 两立规:①树里单击含义必须唯一=右侧展示内容,"不能既展示又开播放器,那还要右键打开干什么"(此前他误触连弹三个播放器);②"所有需要外部软件打开的文件,内容这儿应该提供可点击的按钮,一点就启动";已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 立规① | 视频/音频单击=右侧开**媒体信息卡**(名称/大小/修改时间/路径,stat-only 不读内容,照 .exe 卡先例;viewerType 新增 "media" 进持久化白名单);**单击永不外开**;右键菜单 Open=直开系统播放器(openWithDefaultApp,不再走 openFile);reload/ensureContent 按 stat-only 卡同 exe 处理(watcher 重载刷新大小/时间) |
| 立规② | 所有"应用内放不了"的卡片统一带一键启动:媒体卡[Open in Default Player]+[Show in File Explorer];**二进制卡/超大卡/兜底卡**同款双按钮(huge 卡原来的"去右键"提示文字退役);.exe 卡不装裸启动按钮(安全设计:Rust 端 DENY_EXECUTABLE_EXTS 拒绝默认程序开 exe,启动走右键 Run+信任门),卡上加指引一句 |
| 全档 | check 0/0+vitest 100/100+cargo 免跑(Rust 零改动)+phase3 **PASS**(+2 换守卫:mp4_click_opens_info_card=单击激活视频卡+按钮在(初版断言页签数+1 被**页签回收机制**正当打脸,改为断言激活+卡内容);mp4_rightclick_open_hands_off=右键 Open 后页签数不变零错误 toast;binary_card_has_launch_button=二进制卡带启动按钮);freeze-guard 免跑(watcher 链零改动) |
| 版本 | **0.8.11 三处已核**;updates=exp 0.8.11(2026-10-24,UTF-16 核:0.8.11 FOUND/0.8.10~0.8.8 absent;新 json 无 BOM);owner 路径=Update→重启→①树里单击视频=右侧出信息卡,不弹播放器;②卡上 Open in Default Player 一键开;③右键视频 Open=直接开播放器;④二进制/大文件卡同样有按钮 |

#### 0.8.10 MP4 Open=系统播放器+测试基建入库(2026-10-24,owner 双指示:①MP4 右键 Open 无反应"没绑到系统默认播放器";②夹具项目"别放桌面,仓库里找个地方放,桌面上那个我给删了";已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| MP4 | 视频/音频(mp4/mkv/mov/webm/mp3…24 扩展)Open 动词=直接交系统默认播放器(owner 预期=资源管理器双击);树单击/右键 Open 同路;播放器弹出即反馈,失败才 toast。新 media 菜单类(Open/Explorer/复制/Properties,无 Default App 孖生、无文本编辑器)+film 胶片图标。**ts 冲突被守卫当场拦下**:MEDIA 初版收了 ts→iconFamily 测试红(.ts=TypeScript!),已剔出(MPEG-TS 用 m2ts 覆盖) |
| 基建 | 夹具迁入仓库 `scripts/e2e/fixtures/AIV-TestProject`(gitignore;45MB 不进 git/备份),make-fixtures `--rebuild-project` 全量重建(内容钉在套件断言上:src/main.py 带 Entry point/README 带 python fence+任务清单/GB18030「编码兜底正确」/svg 带不执行脚本/五图片格式/大小守卫件);8 套件 PROJECT 改道。重建踩出两枚旧雷:①**定点关菜单漏洞**——套件用固定 (400,250) 点击关菜单,菜单盖住该点时点击落到菜单项上,真的把 sample.msi 交给了系统弹安装窗(owner 桌面目击);修=派发 body mousedown(应用自身关闭路径,永不点中项)+Rust 五个外交动词(默认应用/Notepad/VS Code/Explorer/Browser)测试态干跑;②index.html 原在子目录(rel 带斜杠),根目录版撞了 endswith 断言——按原样归位 src/ |
| 全档 | check 0/0+vitest **100/100**(+4:menuKind media 类/iconFamily mp4/MKV/mp3/m4a→film+ts 冲突案)+cargo **122/122**(Rust 动:干跑门)+phase3 **PASS**(+2 守卫:mp4_menu_media_kind=菜单集恰五项无编辑器;mp4_open_hands_off_no_tab=点击后零新页签零错误 toast——旧构建此处开 binary 页签即红)+pdf-suite **27/27**(0.8.9 行误记 28 已更正);freeze-guard 免跑(watcher 链零改动) |
| 版本 | **0.8.10 三处已核**;updates=exp 0.8.10(2026-10-24,UTF-16 核:0.8.10 FOUND/0.8.9~0.8.7 absent;新 json 无 BOM);owner 路径=Update→重启→①右键任一视频→Open=系统播放器直接弹;②树里视频=胶片图标;③单击视频行同样开播放器 |

#### 0.8.9 PDF 搜索高亮+划词双修(2026-10-18,owner 三报:①搜索命中不高亮;②清空关键词后 1/7 计数残留;③划词色块遮字+上移全选(真语料 R&D-Agent-Quant.pdf);已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 搜索 | **字符级高亮(D5 补课)**:命中词在文本层包 `<mark class="pdf-find-hl">`(amber 半透明,当前命中深一档);计数从"页数"改为**命中次数**(框数=计数);清空输入框/Esc=清高亮+清计数+杀在途搜索;空白归一化(计数与划框两侧同规则:collapse \s+,非重叠步进);页渲染时补画(watcher 缩放/滚动后到场的页);缩放重渲染自动重画+重标当前 |
| 划词① | 选区不透明遮字:0.8.1 主题轮把 PDF 选区最后一块 rgba(76,139,245,.35) 换成不透明 --editor-sel——字形在画布、选区在上层,不透明=遮字(0.8.3 同类:全局换色连带漏验)。修=color-mix(editor-sel 45%, transparent) |
| 划词② | **上移全选**:真语料验尸=arXiv 式左脊线竖排 span 盒 32×621,行合并半径 0.6×h=372px 把作者带并成整页大"行"→钳位无效→caret 落空→驱动跳写→真鼠标原生蔓选留屏;"只向上坏"=作者空白带恰在正文上方。修=行构建滤竖排(h>2w&&h>100)+钳位窗<60px 行不参选+**caret 落空回退 lastCaret**(种子=锚点)而非跳写 |
| 探针 | tmp-repro-pdf-up/real-pdf(合成层)——夹具全绿但真语料暴露竖排行;真语料修复后:向上穿带逐行扩展(到顶=16 行非全选,脊线文字不入选);断完即删,场景固化进 pdf-suite |
| 全档 | check 0/0+vitest 95/95+cargo 免跑(Rust 零改动)+**pdf-suite 27/27**(+4:pdf_search_highlights_words=mark 存在+背景非透明+恰一 current+计数==框数;pdf_search_clear_drops_marks_and_counter;pdf_spine_drag_up_clamps_lines=新夹具 sample-spine.pdf(竖脊线+作者空白带)向上拖必须贯通到顶行且脊线文字不入选;pdf_selection_tint_translucent=**像素级**选区采样,距不透明 token>25 且距白纸>18——0.8.3 教训:颜色回归必须像素守卫)+phase3 103/103;freeze-guard 免跑(watcher 链零改动);pdf-suite EXE 从 debug 切 release(旧 debug-only 路径会测到陈旧构建) |
| 版本 | **0.8.9 三处已核**;updates=exp 0.8.9(2026-10-18 11:42,UTF-16 核:0.8.9 FOUND/0.8.8~0.8.6 absent;新 json 无 BOM 已核);owner 路径=Update→重启→①PDF 搜词看 amber 高亮+当前命中深色;②清空搜索框,计数与高亮同时消失;③划词看清字下的浅色选区;④研报里向上拖选,逐行扩展不再全选 |

#### 0.8.8 属性弹窗二轮(owner 验 0.8.7 后两条:History 每条下面都有 WZZ 去掉;弹窗顶部路径要可划选复制;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | ①历史行删作者名(他自己提交的仓库里作者恒为 WZZ,纯噪音);②`.path` 开 user-select:text+cursor:text——外壳 body 全局 user-select:none(桌面感)弹窗没 reopening,根因在此不在弹窗逻辑。owner 另问 Modified 含义,答疑确认=最后一次被修改,无代码改动 |
| 全档 | check 0/0+vitest 95/95+cargo 免跑(Rust 零改动)+phase3 **103/103**(两条守卫加料:non_git 加 computed user-select=="text"(样式即契约,删规则即红);git_history 加 .author 计数==0);freeze-guard 免跑(watcher 链零改动) |
| 版本 | **0.8.8 三处已核**;updates=exp 0.8.8(2026-10-17 17:03,UTF-16 核:0.8.8 FOUND/0.8.7~0.8.5 absent;拒发闸干净 staged 0.8.7→publishing 0.8.8;新 json 无 BOM 已核);owner 路径=Update→重启→①History 行=时间+说明,无作者名;②鼠标划选弹窗顶部路径,Ctrl+C 复制 |

#### 0.8.6 文件树外部写入可见性修复+code 图标区分(2026-10-17,owner 报:外部 Agent 写入《平台改动报告.md》树不实时显示,折叠再展开才出现;另报 HTML 图标与 MD 过于接近;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 取证 | **复现探针(双项目预置状态)在旧构建上 BUG REPRODUCED**:监听器只挂激活项目(§77)+切回项目只强制重列根层(FileTree loadRoot)+已展开子目录吃 children 缓存——写入落在非激活期间的事件无人看,切回时根层刷了、子层陈旧,与他"折叠再展开才出现"逐字吻合。**第二洞(代码审读)**:watcher.rs 折叠闭包 `let Ok(events) = res else { return }` 把 watcher 错误(如系统缓冲区溢出)**无声吞掉**,丢失事件连 storm 全量刷新都不触发 |
| 实现 | ①FileTree 挂载/切换改走 refreshProject(重列全部已缓存层级;**untrack 是承重墙**——refreshProject 读 `Object.keys(st.children)` 而 applyListing 写同一对象,不隔离=effect 自触发无限重列,首次 phase3 即饿死点击,教训见下);②watcher 折叠抽 fold_result,Err→storm 批(前端一次全量刷新);③窗口聚焦"看一眼"补树重列(§78 git 同路);④code 族图标换纯 `</>` 双箭括号(与 MD 文档形零共同轮廓,与 json 花括号同语言) |
| 全档 | check 0/0+vitest 95/95+cargo **111/111**(+1:fold_result 错误→storm/全忽略窗口静默)+tauri 重建×2+phase3 **101/101**(+2:away_write_visible_on_switch_back=双项目预置+外部写入+切回即见(旧构建实测 FAIL);code_icon_distinct_from_md=html 与 md 行图标 SVG 标记必须互异)+**freeze-guard PASS**(0/83 hung,watcher 链必跑档)。修复后同一探针复验 NOT reproduced(探针临时脚本断完即删,场景固化进 phase3) |
| 教训 | **把"读自己写的状态"的异步函数放进 $effect 前先想 untrack**:Svelte 5 响应式读写相遇=自触发循环,症状是 UI 全面饿死(点击超时)而非报错——phase3 首跑拦下(30s 点击超时),这本身就是"全量回归必须跑"的活例 |
| 版本 | **0.8.6 三处已核**(package.json/tauri.conf.json/Cargo.toml+Cargo.lock);updates=exp 0.8.6(2026-10-17 11:34,UTF-16 核:0.8.6 FOUND/0.8.5~0.8.3 absent;拒发闸干净 staged 0.8.5→publishing 0.8.6;新 json 无 BOM 已核);owner 路径=Update→重启→①让别的 Agent 往非激活项目写个文件,切回即见;②看 HTML 文件图标=`</>` 形,与 MD 文档形一眼可辨 |

#### 0.8.5 分隔线不显示(2026-10-16,owner 问"段落中间红框里的符号是什么"——那是 `---` 渲染的 ❧ 花饰符,他拍板"不显示";已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | MarkdownViewer 删 `hr::after` 的 ❧ 花饰(0.7.23 纸感改版引入,owner 读不出它是分隔线);hr 保留 0.9em 上下边距——`---` 现渲染为纯空白,无符号无横线 |
| 全档 | check 0/0+vitest 95/95+tauri 增量重建(2m58s)+phase3 **99/99**(98+1:新增 hr_renders_invisible——hr 无 ::after 内容+无边框,花饰或横线回归即红;hr_band_tight 原样过,去符号后空档只更窄);cargo 免跑(Rust 零改动) |
| 版本 | **0.8.5 三处已核**(package.json/tauri.conf.json/Cargo.toml+Cargo.lock);updates=exp 0.8.5(2026-10-16 11:42,UTF-16 核:0.8.5 FOUND/0.8.4~0.8.0 absent;拒发闸干净:staged 0.8.4→publishing 0.8.5——0.8.4 轮写的新 update.json 客户端未消费前可读;新 json 无 BOM 已核);owner 路径=Update→重启→开带 `---` 的文档(如 handoff/workflow),原符号处只剩空白 |

#### 0.8.4 复制路径带引号(2026-10-15,owner 报"点击文件、文件夹或者标签标题复制的路径左右缺少引号";已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 实现 | handoffMenu 三个复制动词(Copy Absolute Path / Copy Relative Path / Copy Project Path)统一经 `quotedPath()` 双引号包裹——带空格路径贴终端/AI 不再断;NTFS 文件名不含 `"` 无转义问题;toast 原样显示引号(所见=剪贴板)。三入口(树右键/文件标签右键/项目标签右键)同源生效 |
| 全档 | check 0/0+vitest 95/95+tauri 重建(磁盘清理后首次全量重编 5m19s)+phase3 **98/98**(97+1:新增 copy_project_path_quoted;copy_rel/copy_abs 两断言同步升级为要求引号——恰好 2 个引号+尾引号收尾,引号漂掉即红);cargo 免跑(Rust 零改动) |
| 版本 | **0.8.4 三处已核**(package.json/tauri.conf.json/Cargo.toml+Cargo.lock);updates=exp 0.8.4(2026-10-15 21:44,UTF-16 核:0.8.4 FOUND/0.8.3+0.8.2+0.8.1+0.8.0 absent;拒发闸报 staged note unreadable——同 0.8.2 轮,owner 客户端消费 0.8.3 留下的残缺 update.json,升版发布不受影响;新 json 无 BOM 已核);owner 路径=Update→重启→右键文件/文件夹/标签标题复制路径,粘贴出来首尾应带双引号 |

#### 0.8.3 代码色块回归修复(2026-10-14 深夜,owner 0.8.2 后双截图二报"你这怎么什么色块都没有"+质疑验证方式;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 取证 | psutil 实读进程=0.8.2 无误(排除没更新);live-inspect 9322 直连他活体实例:他开的 report.md **整篇 0 围栏、全行内代码**,行内代码底 rgb(255,253,248) vs 纸面 rgb(255,252,245)=**Δ3,肉眼隐形**——根因=**0.8.1 主题包轮我把代码底面从可见暖色调(#f0ece2)改成 raised 白**(当时为 WCAG 语法色 AA),代码块从此与正文无视觉区隔;VS Code 对比图里代码块都有灰底块,故"什么色块都没有"成立。**0.8.2 的自动着色本身工作正常,但验错了面**:验的是"该着色的围栏有没有色",没验"代码块与正文的视觉区隔",他的文档恰好全是行内代码——正好打在盲区上 |
| 实现 | app.css 新增 `--code-bg`(paper #efe7d9/glacier #e9f1fc,输入面同族可见色调),围栏+行内代码统一用它;配套把不及格语法色**各加深一档同色相**(AA 数学:包原值下任何比白深的底必有一 token<4.5)——paper:str #B84E25→#A74722(4.79)/bool→#167368/com→#6B665C/ty→#3B6D64;glacier:str→#D41B2B(4.62)/com→#5E6D7E/ty→#00767F;白底上只更清楚;全 token 两主题×两底面过秤 ≥4.5 |
| 全档 | check 0/0+vitest 95/95+tauri 重建+phase3 **97/97**(+2 守卫:code_block_bg_visible/inline_code_bg_visible,围栏底与行内代码底对纸面 ΔRGB≥20——**封死本轮回归的盲区**);owner 原场景复验:纯行内代码夹具实拍,文档区色块像素采样 2376(修复前≈0);README 围栏底=#EFE7D9 精确命中 |
| 教训 | ①验证面要贴验收人的真实语料(他的文档=行内代码主导,我拿 V1.5 围栏验)——本轮起 e2e 持有两类守卫;②"改底色保对比度"这类全局面改动,必须连带验视觉区隔是否被抹掉(AA 过秤≠观感合格) |
| 版本 | **0.8.3 三处已核**;updates=exp 0.8.3(2026-10-14 20:50,UTF-16 核:0.8.3 FOUND/0.8.2+0.8.1+0.8.0 absent;**本版起体验渠道按 owner 常设授权改完即发,AGENTS 红线行已记**);owner 路径=Update→重启→开 report.md 或任意文档,行内代码与代码块应有清晰底色块,真代码围栏有色 |

#### 0.8.2 围栏自动着色+空档收紧(2026-10-14,owner 0.8.1 双截图报障"Markdown 没有任何着色/中间空档这么大";已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 取证 | owner 双截图全为**渲染视图**(第二张非源码态——AI 视觉模型 OCR 中文标题不可信,以其结构判源码态是误判,owner 当场纠正);live-inspect 9322 只读直连他运行中的实例+读 .exp state.json openFiles 扫 8 个真实项目:文档围栏绝大多数 ```text 或无标记(V1.5 FINAL 5603 行:text×234+无标记×244 vs typescript×9),显式语言围栏本来就着色,但覆盖率太低→"没有任何着色"体感成立;空档=块引用(17px)+hr 上下 2em(60px)+标题上边距(37px)叠加 ≈138px 实测(gapdemo 夹具逐对量块间距) |
| 实现 | markdownRender highlight 回调:无标记/text/plain 围栏走 **hljs.highlightAuto**(16 门结构化语言子集;**relevance 门槛=2**——真代码样本实测 2~6,流程图/中文正文/ASCII 表 0~1;>2000 字符不自动识别防大块慢路径;显式未知语言如 mermaid 保持原样不参与);hr margin 2em→0.9em+❧ 1.2→1.4em,h2/h3 上边距 1.8/1.5em→1.35/1.2em,blockquote 1.2→1em |
| 全档 | svelte-check 0/0+vitest **95/95**(+4:无标记着色/text JSON 着色/图示不上色/显式未知不上色——门槛先误定 5 全拦真代码,实测分布后定 2)+tauri 重建+phase3 **95/95**(+4 守卫:夹具现场建/断完即删);**真文档实证(V1.5 FINAL)**:着色围栏 9/244→**69/244**,8 种 token 色,最大空档带 138→**83px**,打开到渲染 ~0.9s |
| 版本 | **0.8.2 三处已核**;updates=exp 0.8.2(2026-10-14 20:05,UTF-16 核:0.8.2 FOUND/0.8.1+0.8.0 absent;拒发闸报 staged note unreadable——owner 客户端消费 0.8.1 时留下的残缺 update.json,升版发布不受影响,新 json 落盘无 BOM 已核);owner 路径=Update→重启→开 V1.5 FINAL 或任意多代码块文档(无标记/text 围栏里的代码现会着色,流程图/表格保持素面;---空档收紧) |

#### 0.8.1 双主题包换装(2026-10-14,owner 交 reference/AI_Project_Viewer_Theme_Pack:system/dark/light 全退役,只留 paper 暖纸书卷[默认]+glacier 冰川蓝——**默认=paper 是 owner 2026-10-14 晚指定,覆盖包 JSON 的 defaultTheme: glacier,勿照 spec 改回**;已发体验渠道待验收)

| 档 | 结果 |
|---|---|
| 依据 | 主题包 spec 2026-10-14.2 + Tokens.json(每套 123 token):只改颜色不动布局/尺寸/字体;亮 accent.main 只做指示线,小字用 accent.ink;Git/状态语义色双主题同值;主题切换不得关文件/丢滚动/重置选择 |
| 实现 | app.css 换血:`:root`=paper 定值(**默认主题首帧即正确底色,JS 前不闪 glacier**)+`[data-theme="glacier"]` 覆盖;新面 token(--bg-secondary 文件条/差异页头、--bg-input 搜索/路径框、--toolbar-bg、--border-strong 输入边界、--text-faint 占位、--sel-fg 选中行字、--project-* 项目带专属、--icon-active 当前文件橙图标);语法/编辑器/选区/命中 token 全局化(--sy-×9/--editor-×5,CM 与 markdown 围栏共用一套,零散 hardcoded 色绝迹:PDF 文本层选区最后一块 rgba 冷蓝改挂 token;markdown 围栏底=raised 白[input 底过秤 3.8–4.5 不及 AA]);头像 8 色相→包内 6 色相(--av-* 双主题各一套,fg 预调,废除亮色补暗规则);**CM 语法高亮弃 oneDark/defaultHighlightStyle**→自建 HighlightStyle 全 CSS 变量(**主题切换=纯 CSS 重绘,零 CM 重配**,滚动/选择天然不丢);settingsStore 去 system/matchMedia,initTheme 提前到 main.ts boot(restore 后 mount 前);appState THEMES 白名单+DEFAULT_THEME=paper 一行即迁移(旧值自愈 paper,单测覆盖);Settings 面板=Warm Paper/Glacier Blue 双选(默认者居首) |
| 对比度 | WCAG 脚本全对过秤:正文/次级/链接/选中/项目芯片/主按钮/编辑器正文/行号/头像≥3.0 全过;**两处包定值不及 4.5 记账不改值**(规范明示图标不作正文):当前文件橙图标 glacier 2.91@纸面、git 忽略字母 #717782 4.1–4.3@侧栏(粗体单字母);占位文字 4.06–4.31(占位非正文,规范豁免);围栏底由 input 改 raised 后语法 token 全过(首版 5 项 FAIL) |
| 全档 | svelte-check 0/0(顺手修 0.7.23 存量错:markdownRender 返回类型 MarkdownIt→InstanceType)+vitest **91/91**(avatarColor 改 6 色相 var() 引用+appState 旧主题自愈新证;+1 净增)+构建过(JS 1007→1005KB:oneDark 出/lezer tags 入;**依赖:卸 @codemirror/theme-one-dark、补 @lezer/highlight 直接依赖,pnpm**)+cargo check 0/0+phase3 **91/91**(+4 主题守卫:paper 视面/paper 项目带/切换不丢会话/glacier 视面;−1 light_viewer_paper 退役;0.7.23 色断言改判包值);实拍双主题像素采样=token 定值逐一命中,视觉模型复核无硬伤(激活页签顶线按包规格 2px 不加粗——0.8.0 双线相撞的结构解不受影响;橙色文件图标=包规格 activeFile 色,非脏标记) |
| 实拍 | `docs/shots-theme/`(md/code ×glacier/paper+settings,~500K;owner 验收后可删) |
| 版本 | **0.8.1 三处已核**;updates=exp 0.8.1(2026-10-14 18:59,UTF-16 核:0.8.1 FOUND/0.8.0 absent,拒发闸 staged 0.8.0→publishing 0.8.1);owner 路径=Update→重启→**默认即 Warm Paper**,Settings 切 Glacier Blue 对比验收;旧主题选择(system/dark/light)自愈到 Warm Paper;**默认切换返修(2026-10-14 晚)**:check 0/0+vitest 91/91+tauri 重建+phase3 91/91(**清状态文件全新启动跑全套**=默认路径端到端)+fresh-boot 探针实证 data-theme=paper/视面 #fffcf5/项目带 #f2e9da |

#### 0.8.0 墨与纸·全套界面统一(2026-10-14,owner 报障树不和谐+双蓝线相撞+两栏无层次,demo 三选 C+层次加强+代码面同纸;全部通过)

| 档 | 结果 |
|---|---|
| 诊断 | 双蓝线相撞=项目标签激活 inset 0 -2px(向下)×文件标签 ::after top -3px(向上)横向靠近必叠;两栏底色仅差一档灰且侧栏与文件栏同色;0.7.23 后文档暖纸×chrome 冷灰=一窗两温 |
| 实现 | app.css 令牌整体换血(墨与纸):**三层阶梯** band(--bg 暗 #100e0b/亮 #e2dbcc,首次加深一档不够,视觉评审后二次加深)→ frame(--bg-raised #26221b/#f2eee5=侧栏+文件栏)→ paper(--viewer-bg #211f1c/#faf8f4=全部阅读面);**强调色蓝→赭石**(与文档链接同族,demo C;accent/accent-soft/accent-strong 全换,Git 字母/--danger 功能色不动);**项目标签去线**(激活=填充芯片+加粗,0.8.0 C 决定——底边线与文件标签顶边线的相撞在结构上消失);文件标签保留唯一一根顶边发丝线;选区高亮 ::selection 暖色 30% accent;MarkdownViewer 的 bg/text/link/border 令牌接全局防漂。**代码/文本/JSON 查看面同纸**(owner 拍板,--viewer-bg 即纸) |
| 对比度 | 阶梯全对 AA 脚本过秤:亮 band 文字 4.86/强调 4.62(#e2dbcc 档,首轮 #e7e1d4 双 FAIL 调深)、frame 4.96+、纸面 14+;暗 band 6.9+/frame 5.7+/纸 11.4;白字@accent-strong 暗 5.28/亮 6.37 |
| 全档 | vitest 90/90+构建过+phase3 **88/88**(+3 chrome 守卫:三层阶梯三值互异+项目激活零线条+文件激活单发丝线 2px 赭石;**light_viewer_white 旧闸改判 light_viewer_paper**——0.7.x『亮色阅读面=纯白』契约被 0.8.0 全套纸取代);实拍双主题+视觉评审确认(层次分明/语义清晰/色温统一) |
| 版本 | **0.8.0**(owner 指示升段,2026-10-14;0.7.x 递增纪律就此翻页)三处已核;updates=exp 0.8.0(15:14,UTF-16 核:0.8.0 FOUND/0.7.23 absent,拒发闸 staged 0.7.23→publishing 0.8.0);owner 路径=Update→重启→双主题看整体;两个 demo 文件验收后可删 |

#### 0.7.23 Markdown 纸感编辑部改版(2026-10-13,owner demo 三选:C 方向+88ch 限宽+语法着色;全部通过)

| 档 | 结果 |
|---|---|
| 调研 | 计算样式取证:正文 13px(外壳小字漏进阅读面)/标题与正文同色梯度弱(H1 仅 20.8px)/链接裸 UA 蓝 rgb(0,0,238)/引用灰字灰边/块级元素无节奏;桌面 demo(AIV-MD渲染对比-demo.html)四方案双主题+行宽开关交 owner 实判 |
| 实现 | MarkdownViewer 渲染态换「纸感编辑部」令牌(scoped,不进 app.css——外壳/代码面保持 spec-014 冷灰界,温度切换是渲染↔源码的模式信号):暖纸底/墨字/衬线标题(拉丁 Georgia+中文黑体)/赭石链接(45% 下划线,悬停加深)/编辑部表格(粗横线无竖线+淡斑马)/❧ 分隔线/自绘任务复选框(勾选行退灰);正文 calc(旋钮+2px)=默认 15px;.prose 88ch 限宽居中(**推翻 2026-10-10 不限宽——当年拒的是冷底空白带,新方案纸底铺满无冷带**);**行宽闸 md_text_fills_area 同步改判新契约**(88ch 页内探针实测+居中±40+段落填满+纸底)。渲染器抽 services/markdownRender.ts:highlight.js(core+19 语言+别名)接 markdown-it highlight 回调,html:false 安全语义零变化(未知语言回落转义纯文本) |
| 对比度 | 全对令牌 WCAG AA 脚本过秤(≥4.5):亮 #2b2620/#9a4722/#6b6356 于 #faf8f4;暗 #ddd6cb/#d08c5f/#a39a8b 于 #211f1c;代码 token 两主题各 7 色全过(初版 L-string 4.15/L-comment 3.86 调深至 #566d16/#6d6558) |
| 全档 | vitest **90/90**(+6 markdownRender:HTML 转义/hljs span/别名/未知语言回落/任务清单/linkify)+构建过+phase3 **85/85**(+7 纸感守卫:纸底双主题/15px/限宽/衬线标题/赭石链接/自绘复选框/hljs token);实拍计算值+视觉评审确认(demo 对齐) |
| 体积账 | JS 914→1007KB(+93 原始/gzip 318→348):highlight.js 19 语言一次装载驻留模块缓存(与页签数无关);CSS +2KB |
| 版本 | 0.7.23 三处已核;updates=exp 0.7.23(2026-10-14 00:48,UTF-16 核:0.7.23 FOUND/0.7.22 absent,拒发闸 staged 0.7.22→publishing 0.7.23);owner 路径=Update→重启→开任意 MD 双主题验收;桌面 demo 文件验收后可删 |

#### 0.7.22 页签批量关闭(2026-10-13,owner 需求"右键页签可关闭左/右/其他";全部通过)

| 档 | 结果 |
|---|---|
| 需求 | owner 原话三条:关闭该页签左侧所有/右侧所有/该页签之外所有(在既有 Close Tab 之外) |
| 实现 | tabsStore 新增 `closeSiblingTabs(scope: left/right/others)`:锚点=右键的页签必存活;**置顶页签豁免**(Pin=留住的契约,槽位回收已遵循,批量关闭同守约;要关先取消置顶);激活页签被关→锚点接管激活(走 activateFile 全路径:关 Git 视图+树跟随);逐个释放 contentCache(内存纪律)。菜单三项(Close Others/Close to the Left/Close to the Right)+无对象侧禁用态(菜单自己说"没得关",不搞静默空点) |
| 全档 | vitest 84/84+构建过+phase3 **78/78**(+8 批量关闭守卫:左清/右清/其他清×置顶存活+锚点接管+激活保持+禁用态;label 用 Close to the …避开 Close Tab 子串,既有断言零改动) |
| 版本 | 0.7.22 三处已核;updates=exp 0.7.22(17:08,UTF-16 核:0.7.22 FOUND/0.7.21 absent,拒发闸 staged 0.7.21→publishing 0.7.22);owner 路径=Update→重启→开一堆页签右键中间项试三项 |

#### 0.7.21 HTML 双报修复轮(2026-10-12,owner 报障"HTML 不换行/Open in Browser 弹错";全部通过)

| 档 | 结果 |
|---|---|
| 报障 | ①打开 HTML 无软换行,横向滚动条拉特别长(截图);②右键 Open in Browser 弹 Windows 错误框「找不到文件 file:///C:/…」,而资源管理器双击同文件正常开浏览器(截图) |
| 取证 | ②零打扰证据链定案:`open_in_browser` 把 html 拼成 `file:///` URL 交 `tauri_plugin_opener::open_url` → open crate 5.4.4 Windows 后端(非 ShellExecuteW)=PowerShell 脚本(实测 `Test-Path -LiteralPath 'file:///…'`=**False**)→ Start-Process 失败 → 回落 `explorer.exe file:///…` = 截图里那个错框;本机 `.html` UserChoice=QQBrowser.File,真路径 Test-Path=True→Invoke-Item=双击语义(owner 已亲验双击可开) |
| 修复 | ①CodeViewer 加 `EditorView.lineWrapping`(短行不受影响,仅超宽行折行);②handoff.rs html/htm 分支改 `open_path(路径)`(=OS 默认处理器=双击语义),`.url` 分支不动(§115 http/https 白名单原样);死码 `file_url_of`+两测试删除;模块头"opener=ShellExecuteW"失真描述更正 |
| 全档 | cargo 110(112−2 删除)/check 0/0+vitest 84/84+构建过+phase3 **70/70**(含 p10 opener 授权双拒守卫原样通过——修复在 Rust 语义命令侧,不碰渲染层授权) |
| 定向 | 换行:一次性 CDP 探针(临时目录,零打扰,AIV_HIDDEN+park_offscreen)=373 字符单行在 1018px 视口 scrollWidth==clientWidth+行块高 72.8px≈5.6 行(真折行)PASS;浏览器:证据链闭合(见取证),不真弹窗守零打扰红线 |
| 版本 | 0.7.21 三处已核;updates=exp 0.7.21(11:01,UTF-16 核:0.7.21 FOUND/0.7.20 absent,拒发闸 staged 0.7.20→publishing 0.7.21);owner 路径=Update→重启→开 HTML 验收 |

#### 0.7.20 更新重启丢旗标修复轮(2026-10-12,owner『升级完还是不行,但副本没黑线』;全部通过)

| 档 | 结果 |
|---|---|
| 取证 | 零接触三件套定案:正式进程 22:37 启动(已换 0.7.19 磁盘件)但 **psutil environ 实读=旗标没影**(副本=旗标在)——更新器 relaunch(Command::new(exe).spawn() 继承父进程 env)把旧进程设的旧参数串原样带给新进程,lib.rs『变量未设才写』闸门跳过 ⇒ **每次更新重启后新增旗标静默丢失**;全新启动(双击快捷方式)环境干净不受影响——副本与正式版行为分裂的全部原因 |
| 修复 | lib.rs env 补丁改**幂等**(L48):端口按旗名查重(e2e 自设端口不重复追加)+缺旗标即补——任何孵化路径都顶不掉 |
| 全档 | cargo 112+check 0/0+构建过;phase3 环境性阻塞(owner 试验副本开着占开发标识域顶掉测试实例,非代码问题;前端与 0.7.19 全绿轮字节相同)——副本删除后补跑 |
| 版本 | 0.7.20 三处已核;updates=exp 0.7.20(UTF-16+旗标双核);owner 路径=Update→重启(本次重启即实走幂等分支)→快速连点终验 |
| 终验 | **owner 三步完成,黑线灭(2026-10-12 夜)**;正式进程 environ 实读=旗标在位(更新重启路径实走幂等分支,取证闭环);副本已删→补跑 phase3 PASS+r3 8/8。**黑线案七轮全线收口** |

#### 0.7.19 黑线案收口:呈现层修复正式发(2026-10-12,owner 副本验证通过;全部通过)

| 档 | 结果 |
|---|---|
| 验证 | **owner 在试验副本(单变量=--disable-direct-composition)上快速连点:黑线灭**——DComp 呈现层根因坐实;正式渠道发 0.7.19(UTF-16+旗标双核,无 0.7.18 残留) |
| 性能账 | 被动采样运行中副本(带旗标,含真实项目):私有 216.5MB/空闲 CPU 0.08 CPU·s/min——与无旗标 T3 基线 200.2MB/0.12 同量级,无内存/空闲代价;干净 A/B 留给下轮 T3 |
| 全档 | cargo 112+check 0/0+phase3 PASS(Rust 改 lib.rs;e2e 自设浏览器参数,不受旗标影响) |
| 遗留 | owner 确认正式版后可删 Desktop\AIV-黑线试验版(副本开着会占开发标识域,顶掉 e2e 启动——删后恢复);下轮 T3 复测带旗标四档 |

#### 0.7.18 页签拖拽黑线修复轮(2026-10-12,owner 报障"拖动页签冒黑线,连拖必现,瞬态消失";全部通过——**含一次发布事故与重发**)

| 档 | 结果 |
|---|---|
| 根因 | 黑线=**横向滚动条滑块**(overlay 平时隐藏;拖拽把 ghost 拖出条外→Chromium 越缘自动滚→滚动条浮现 ~1.5s 淡出)——owner 副屏窗口(1280)项目条真溢出,主屏黑线为**视口级**滚动条(拖出窗缘时 html 可横滚)。探针复现:帧 3 黑线 y=35 纯黑 74px=thumb(位置=滚动比例),帧 6 视口黑线 x=317,ghost 在条外 |
| 修复 | 三处 `scrollbar-width: none`:html(视口永不横滚)+项目条+文件条(滚动功能保留:滚轮/触摸板/scrollIntoView 照用,VS Code 同做法) |
| 复验 | 探针同场景复跑 6 帧:黑像素计数 0→0;check 0/0+phase3 PASS+recent 21/21+r3 8/8 |
| **发布事故** | **首轮"0.7.18"发布漏 bump 版本号**(tauri.conf 仍 0.7.17)→上架了贴错标签的修复构建;owner 点更新一次成功一次报错("Update failed",疑 AV/transient 锁,重试即过),此后按钮灰"Up to date"而运行进程无修复(磁盘=修复版/进程=旧版)——live-inspect 直连定案(scrollbarWidth=auto+版本 0.7.17) |
| 事故修复 | 真 bump 0.7.18 重发(UTF-16 核 0.7.18 FOUND/0.7.17 absent);**publish-experience.ps1 加同版本拒发闸**(staged update.json 版本==conf 版本→abort,本轮实测"staged 0.7.17→publishing 0.7.18"通过);教训 **L46** |
| 版本 | 0.7.18 三处已核;updates=exp 0.7.18(21:41,UTF-16 核);owner 侧待 Update+重启生效 |

**黑线案五轮(拖拽线已修;点击线两改口,终判=呈现层,试验版待 owner 验)**:①拖拽线=滚动条(帧拍到,0.7.18 修);②点击线'截图拍不到/肉眼可见/秒消'→曾判**面板伪影**——被 owner 拖窗自检推翻(线跟窗走);③owner 给出真触发器=**快速连点**(慢点不现);④快速连点 bursts+同窗口期 72 帧强制合成截图,**owner 眼见线在、全帧零命中**⇒铁证:线在应用像素之上、面板之下=WebView2 **DirectComposition 呈现层**伪影;⑤试验修=lib.rs 默认浏览器参数加 `--disable-direct-composition`(单变量;e2e 自设参数不受影响),**未发正式渠道**——按 owner 指令做成独立副本 `Desktop\AIV-黑线试验版\`(dev 标识/独立存储/可与正式版并行,指纹三验:旗标在/无 .exp 标识/0.7.19),cargo 112+check 0/0+phase3 PASS;等 owner 在副本上快速连点验证:黑线灭→0.7.19 正式发;仍在→查系统层(驱动/MPO)。教训 L47(两次改口留痕)。

#### 0.7.17 项目页签拖拽换位轮(2026-10-12,spec-015;全部通过)

| 档 | 结果 |
|---|---|
| 变更 | 项目页签可拖拽换位:交互模型 **1:1 复用文件页签 L10 方案**(dragenter+dragover 双取消/光标半区 before/after/末尾空带=扔最右,+ 按钮一带也属空带 D3);拖拽≠切换(D4);持久化=数组序零新字段(D2,appState 按序序列化+既有防抖车);store 加 reorderProjects/moveProjectToEnd(splice 模型照抄 reorderTabs 含重找锚点) |
| recent-suite | **21/21**(+6:两项目开/指示线类断言/拖拽翻转/拖拽不切换/空带末尾/状态文件序==UI 序)——**一次全过**,复用打磨模型零返修 |
| 指示线 | 拖拽中截图亲验(p01 底边蓝线+高亮=drop-after) |
| 其余档 | check 0/0+phase3 PASS+r3 8/8(git/pdf 未触及免跑;cargo/watcher 零改动免跑) |
| 版本 | 0.7.17 三处已核;updates=exp 0.7.17(UTF-16 核,无 0.7.16 残留) |

#### 0.7.16 页签 × 二次返修轮(2026-10-12,owner 截图二报"啥回来了?你这是怎么验证的?";全部通过)

| 档 | 结果 |
|---|---|
| 取证 | **live-inspect 直连 owner 运行中客户端**(9322 只读):版本=0.7.15 ✓、close opacity=1 ✓(0.7.15 修复确已生效)——但 **× svg 实际渲染 4×12px**;几何探针(新)证实所有页签(含未截断的)都 4px |
| 根因 | 两层叠加:①`<button>` UA 默认左右 6px 内边距吃掉 16px 盒→内容区 4px,SVG 弹性元素静默缩成 4×12(文字 × 会溢出可见,SVG 不会——雷从 0.7.14 换图标才炸);②长文件名页签(160px 截断)再叠加 flex 挤压。0.7.15 只修了透明度,没碰到这两层 |
| 修复 | `.close` 补 `padding: 0`+`flex-shrink: 0`(名称列 min-width:0 吃全部截断) |
| 验证升级 | visual-check 新增**几何断言**:开长名文件(需求文档 V1.5.md),逐个量 `.close svg` 盒宽 ≥11px——两轮在坏构建上当场拦下(CRUSHED),好构建放行;**截图/视觉模型/像素桶三连在 4px 细条上全翻过车**(视觉模型顺着提问点头/像素桶把细条当图标),几何断言才是终审 |
| 全档 | check 0/0+visual-check 7 张+几何断言过+phase3 PASS+r3 8/8(git/recent/pdf 未触及免跑) |
| 版本 | 0.7.16 三处已核;updates=exp 0.7.16(UTF-16 核,无 0.7.15 残留) |

#### 0.7.15 页签关闭钮返修轮(2026-10-12,spec-014 InTest 期间 owner 截图报障"×都看不到了";全部通过)

| 档 | 结果 |
|---|---|
| 根因 | 0.7.14 给文件页签关闭钮加了"悬停才显形"(opacity:0+hover/active 提亮)——不在 owner 拍板的方案里,自作主张的 VS Code 式收笔;活动页签可见、未活动页签不可见,用户可感即修 |
| 修复 | 关闭钮恢复**常显**:平时 muted 灰、悬停提亮(静音≠隐形);transition 保留 |
| 全档 | check 0/0+phase3 VERDICT PASS+r3 8/8+visual-check 重拍 4 页签 × 全显(git/recent/pdf 未触及免跑);cargo/watcher 零改动免跑 |
| 版本 | 0.7.15 三处已核;updates=exp 0.7.15(UTF-16 核,无 0.7.14 残留) |

#### 0.7.14 视觉改版轮(2026-10-12,spec-014;全部通过)

| 档 | 结果 |
|---|---|
| 变更 | 布局零变化纯换皮:tokens 三档字阶(11/12/13,砍 10/10.5/11.5/12.5/14/15/16 全档)+语义色(--danger 唯一错误红,4 红并存清零;--accent-soft 染色层;--accent-strong 实底专用)+暗色三面阶梯(壳 #16181c/阅读面 #202329/浮层 #262a31+阴影)+Icon.svelte 内联 SVG 16 枚(全 Unicode/emoji 清零)+项目首字徽标 hash 色+文件类型图标族(viewerType 路由同源)+两级标签正交(项目条 40px accent 底条/文件条 28px 细顶线)+100ms 过渡+reduced-motion |
| 对比度 | WCAG 全数值实测(SPEC §六):muted/danger 全底 ≥4.5 两主题;两处返修=亮面徽标字母 72% 混墨(曾低至 2.73)/Up-to-date chip 分主题(暗 0.8=4.68,亮不透明) |
| e2e 同步 | git-suite 徽章 "[7]"→"7"(6 处)+指示器改读 data-state;recent-suite 活动页签改读 .tab-name(L44:断言绑语义元素不绑字形——本轮 1 败即此,修后 15/15) |
| 全档 | check 0/0+vitest **84**(+20:avatarColor 5+iconFamily 15)+phase3 70+git 33+recent 15+r3 8+pdf 23;cargo/watcher 零改动免跑 |
| 视觉自检 | visual-check-014.py 7 张双主题(两级正交/图标/染色层/三面阶梯/浮层全落地);徽标染色层像素抽样证实(视觉模型误读为实底) |
| 版本 | 0.7.14 三处已核;updates=exp 0.7.14(UTF-16 核) |

#### 0.7.13 置顶标记返修轮(2026-10-12,owner 截图报"置顶后子级与名称同列,层级不可辨";全部通过)

| 档 | 结果 |
|---|---|
| 变更 | 树置顶标记从名称前★改为**行尾图钉 📌**(owner 提的改法):前导星占的正是子级缩进列,置顶项名称与子级撞列;行尾图钉让名称回到真实深度列,层级立辨;margin-left:auto 与 git 字母标共存(有字母时紧随其后,均在行尾) |
| 可视化自检 | 截图亲验:Pin to Top 后 src 行尾图钉、名称在顶层列、子级缩进清晰、无星标残留 |
| 全档 | check 0/0+vitest 64+phase3 70/70+r3 8/8+pdf 23/23(cargo/watcher 零改动免跑) |
| 版本 | 0.7.13 三处已核;updates=exp 0.7.13(UTF-16 核,无 0.7.12 残留) |

#### 0.7.12 冻结大案修复轮(2026-10-12,owner 三次现场+「直连活体」指令;全部通过)

| 档 | 结果 |
|---|---|
| 现场#3 | **MISMATCH 行实锤**:store-active 跟手最后点击/页签条 DOM 跟手/viewer-rel 钉死 14:52:40 的渲染——派生对 tabsState 断订阅、对 rootPath prop 活;「扩散」=断的是订阅本身,切到哪个项目哪个死;断链窗口=开机 20s 内(三连快切+10s+切嵌套项目) |
| 本地复现 | v3 配方(4 项目,开机激活≠首位,三连快切+10s+切嵌套+连点)第 0 轮命中一次(页签条+viewer 同死=记录级签名);后续 51+30+15 轮全活(≈2%,统计 A/B 不可行) |
| 修复 | ①App 工作区按 project.rootPath **keyed**(切项目=干净卸载+全新挂载,订阅永不跨重定向变陈旧;内层 viewer 本就按文件+contentRev 重键、§160.5 恢复滚动,增量成本仅页签条重挂)②projectTabs() 创建路径**改回读代理**(裸引用写入对反应性不可见,历来靠赋值 flush 掩护) |
| 活体直连 | ③dev/体验版启动时若未设端口则补 `--remote-debugging-port=9322`(e2e 自带端口优先;**生产打包必须关——已记 spec-011 NSIS 步**)④`window.__aiv.snapshot()` 只读探针(项目/页签/DOM 三对照/日志环)⑤live-inspect.py 只读连接;实测附身运行中实例全量吐出 ✓ |
| 全档 | check 0/0+vitest 64+cargo **112/112**+phase3 70/70+git 33/33+recent 15/15+r3 8/8+pdf 23/23+freeze-probe 6/6(修复版) |
| 版本 | 0.7.12 三处已核;updates=exp 0.7.12(UTF-16 核,无 0.7.11 残留) |

#### 0.7.11 冻结大案取证升级轮(2026-10-12,owner 现场二次报障+首次带诊断取证;全部通过)

| 档 | 结果 |
|---|---|
| 现场铁证 | 诊断 aiv-diagnostics-1791785427:14:09:50–53 **三次快速项目切换**(1.2s 间隔)后,14:09:53.089 起四次页签操作(2 开 2 激活)**零 viewer 事件**——store 与页签条活性正常(live-check:store active=dom-active ✓),唯独 ActiveViewer 的派生死在 05-handoff-wrap.md;**环内零报错**(window error+unhandledrejection 双钩全程干净 ⇒ 非异常路径,是信号图级静默失联) |
| 本地复现 | **两版 42 轮全负**:v1=12 轮(3 项目快速切换+2s 内开/激活);v2=30 轮(+嵌套项目根+git 仓+切换期间盘上搅动);每步断言内容身份——按纪律复现不出不动行为代码 |
| 守卫盲区 | 全部既有断言只查「激活页签名+查看器类名」;冻结恰是页签激活✓+markdown-viewer 类名✓+内容旧——**内容身份从未被任何套件断言过** |
| 取证升级 | ①ActiveViewer `data-rel` 标记(display:contents 包装,零布局风险)②诊断导出加 viewer-rel+**MISMATCH 行**(store active vs viewer showing)③main.ts 捕获 console.error/warn(去重 40 条,setTimeout 延迟入环防 flush 内变更)④盲路径补记:cycleTab `(cycle)`/closeFile 邻位 `(neighbor)`/重开项目 `(re-open)`/新加 `(add)`——现场日志曾因此出现"无因 viewer 事件" |
| 守卫 | phase3 +2:`viewer_rel_matches_active`/`viewer_identity_follows_switch`(**70**/70) |
| 全档 | check 0/0+vitest 64/64+r3 8/8+pdf 23/23;cargo/freeze-guard 免跑(Rust/watcher 链零改动) |
| 版本 | 0.7.11 三处已核;updates=exp 0.7.11(UTF-16 核,无 0.7.10 残留) |

#### 0.7.10 T3 全量基准轮(2026-10-12,spec-011 InTest 收口门;owner 批准"开跑";全部通过)

新建 `scripts/e2e/benchmark-suite.py`(A–I+Baseline 合一;psutil 全进程树**私有字节**口径 §161;结果 %TEMP%\aiv-bench\results.json)。受测=dev release 0.7.10。数字均为实测单轮(启动类 3 次)。

| 档 | 关键数(门全过) |
|---|---|
| A/Baseline | 窗口创建 43ms;**前端就绪 1150/917/1003ms**(CDP 口径,≤2s 门过;可见窗口径零打扰不可复刻,L42);空闲 RAM **私有 200.2MB**(Rust 6.2+WebView2 194.0;WS 429.6)vs §163 target 150 ⚠ 非 gate;空闲 CPU **0.12 CPU·s/60s**(屏外可见口径;隐藏口径 0.3);WebView2 进程 6 |
| B 常规 | 10 页签(5md+3py+2json)+24.9MB;文件切换 p50 34ms/max 42ms |
| C 多项目 | 4 项目×10 页签预置:会话恢复 685ms/重启恢复 718ms/项目切换 p50 33ms(4/4);RAM 223.1(CDP 底座内,看增量) |
| D 大库 | node_modules **105,000 文件**(52s 造,硬链接);启动=常规模(**无递归扫描**);树首显 31ms;监听空闲 CPU 0.03 CPU·s/30s;目录内 300 写风暴 CPU≈0.03+零无响应(忽略过滤实证) |
| E Agent | 60s 278 次写 10 文件:零无响应(WM_NULL 采样);git.exe **79 个**(400ms 防抖合并 3.5:1,理论顶 150;100ms 轮询=下限);徽标终值 10 正确 |
| F PDF | 增量(私有 MB,CDP 底座在增量里消掉):text10 开+101/深滚+233;text100 开+87/深滚+194(**虚拟化:100 页≈10 页**);scan100 开+171/深滚+291 |
| G 多 PDF | 1 页签 +86 vs 5 页签(1 激活)+139 = **1.6×**(线性 5×=+430) |
| H 大 diff | 25k 行工作区 diff → 截断分支 **182ms**("Diff is too large to display."+"Open in VS Code" 在场未点);不渲染全量表(2MB/20k 行后端截断实证);小 diff 176ms 正常;全程零无响应 |
| I 子目录 scope | git-suite 复跑 exit 0(**33/33**,§174 七查在其 BigRepo apps/viewer 实例) |

**PDF 反复开关驻留探针**(5 轮+CDP 强制 GC,补 Phase 5 单轮判断):渲染进程 42→71→81→84MB **平台化**=无 JS 侧泄漏;GPU 进程 94→292→184MB **非单调**=Chromium 光栅缓存自管;Rust/网络/存储全程平 ⇒ **无应用侧无界泄漏**;F 档"close 不立即回落"判读=GC 迟还+GPU 缓存,有界。§163"≤ VS Code 50%"参考项未测(不动 owner 的编辑器实例)。测试基建发现 **L42**(window_of 停错窗,e2e 实际全隐藏口径)。

### 4.1 Phase 1 应用壳(2026-10-01,全部通过)

| # | 验收项(§192 清单 1–7) | 方法与结果 |
|---|---|---|
| 1 | 成功编译 | `pnpm check` 0/0;cargo test 8/8;debug+release 通过 ✅ |
| 2 | 实际启动 | 两构建均启动,标题 AI Project Viewer,Responding=True ✅ |
| 3 | Single Instance | 二次启动 exit 0,进程数保持 1 ✅ |
| 4 | Project Tabs | CDP+UIA:加 Alpha/Beta,active 切换正确 ✅ |
| 5 | Add/Remove/Dedup | picker 全链;右键→确认→tab 消失且**磁盘目录完好**;小写重加→切换已有+toast ✅ |
| 6 | Files/Git/Settings 壳 | 面板切换、Theme 三态、Diagnostics ✅ |
| 7 | 快捷键基础拦截 | 物理注入 Ctrl+R:加速键已禁用(COM)、事件到 DOM、拦截 toast、**页面未 reload** ✅;其余 P0 组合留 owner 手测 |

Rust `resolve_root` 单测:尾斜杠/大小写归一、basename、盘根/文件/不存在/空串拒绝、`\\?\` 剥离。
验收反馈返工:①Remove 入口补到 Files 面板项目路径右键(共享 ProjectContextMenu);②全局禁 WebView 默认右键菜单。

### 4.2 Phase 2 文件树(2026-10-01,spec-002;全部通过)

夹具当时用 `aiv-test-projects\TreeAlpha`(未存档;规格:node_modules/.git/dist、GB18030、NULL 二进制、5/21MB、空目录)。
逐项:Lazy Load 逐层 ✅;系统目录默认隐藏/提示/两清单独立(Rust 8 名单+watcher 11 名单物理分离)✅;Folders First 开关 ✅;Pinned 区手工序混排+同父约束 ✅;拖拽排序(真实鼠标)✅;Rename 保位/Delete 清 Pin ✅;**排序红线(V5):全程磁盘 md5 快照对比,仅测试自身改名/删除动过,其余逐字节未动 ✅**;inspect cargo 24 项 ✅;store 形状 vitest 9/9 ✅。
验收三轮返工:①排序合一(删双模式,§33 增量修订);②Pin 拖拽修复(Tauri Windows `dragDropEnabled:true` 劫持 HTML5 拖拽→置 false,L10;CDP 合成 DragEvent 假阳性,**真实鼠标**验证);③⋯ 并入 Settings;④"拖不到最顶"=落点语义补全+dragenter 也要 preventDefault(L10 补记)。

### 4.3 Phase 3 查看器(2026-10-01,spec-003;全部通过)

夹具=桌面 AIV-TestProject。逐项:Markdown 10 行(渲染/表格/任务清单/代码块/本地图片/内链开 Tab/Source/Raw script 不执行)✅;Text/Code 9 行 ✅;JSON/YAML/TOML ✅;图片 7 行(含 SVG onload/script 双验证不执行)✅;File Inspection(GB18030/UTF-16 解码、binary/huge 守卫、5–20MB 确认框)✅;Tabs 生命周期/Ctrl+Tab ✅;删除态 §83 ✅;§147 Ctrl+R 不 reload/Ctrl+W ✅;cargo 38/38 ✅。
十项验收反馈返工:①内容不刷新=`{#key 文件}`+`$state(Map)`;②图片看不了=二进制判定先于媒体路由(扩展名优先,L12);③固定页签模型(默认累积/右键 Pin 后顶替未固定槽);④页签右键菜单;⑤页签拖拽重排+末位空白带落点;⑥视觉(纯白阅读面/字体栈/字号可调);⑦GIF 实测;外联格式走 opener。回归 16/16。

### 4.4 Phase 4 会话与设置(2026-10-01,spec-004;全部通过)

state.json(version=1)+800ms 防抖+tmp→flush→原子替换+退出双兜底;测试态闸门(§2.1)。
cargo 48/48(原子写/损坏自愈/迁移路由/闸门);vitest 18/18(白名单/往返/字段级自愈);CDP 持久化回归 24/24(当时脚本 aiv-p4-state-test 未存档,断言清单:防抖非即时写/落盘结构/重启恢复全项/损坏自愈+隔离备份/测试态不碰真实 state——**现行重跑以 phase3-suite+pdf-suite 的恢复断言为准,完整持久化套件待需要时按此清单重建**)。
开发中发现:SvelteMap 坑(`$state(new Map())` 零响应性,L13)。
追加:侧栏拖拽调宽(200–600,role=slider+键盘步进,当时脚本未存档,规格见 spec-004 D6)。

### 4.5 Phase 5 PDF(2026-10-01,spec-005;全部通过)

路线:pdfjs-dist 6.3 **legacy build**(modern 对原生 Map 调 `getOrInsertComputed`,L14);worker 走 Vite `?worker`;字节走 read_binary_file(100MB 顶)。
cargo 49/49;vitest 19/19;svelte-check 0/0;**CDP PDF 回归 19/19(现行=scripts/e2e/pdf-suite.py,debug+release 双跑过)**;防退化 P3/P4/侧栏全过。
Benchmark(§98,release+CDP 口径;单位 MB,进程树 RSS;脚本未存档,psutil 按命令行过滤可重建):

| 场景 | before | open | 深滚 | 切离 | close |
|---|---|---|---|---|---|
| A 10 页文本 | 406.2 | 540.6 | 543.3 | 553.9 | 555.2 |
| B 100 页文本 | 401.1 | 533.4 | 565.8 | 576.0 | 551.3 |
| C 100 页扫描 | 395.9 | 684.4 | 831.7 | 705.3 | 709.0 |
| D 5 Tab 仅 1 激活 | 388.2 | 727.7 | — | 699.6 | 692.6 |

判读:①before≈400 是 CDP 调试底座(无 CDP 基线 179MB),**看差值**;②开一个文本 PDF ≈ +134MB,100 页≈10 页(虚拟化生效);③扫描件 +288/深滚 +436(大位图真实代价);④5 Tab 仅 +340≪5×134(非激活只有字节缓存);⑤close 不立即回落=GC 归还延迟,无泄漏性增长。

### 4.6 INFRA-001 体验版与更新机制(2026-10-02;回归 8/8)

交付流程:publish-experience.ps1(自动构建+md5 判定+rename 替换+.old 清理)→ owner 点 Update。测试态 TaskDialog 自动 Later(test_mode_active,L7 补记)。回归当时脚本 aiv-infra1-test 未存档(断言清单:高亮+note/一键更新+回灰/重启后新版/无更新置灰/**开发版与体验版并存互不退出**——现行由 acceptance-r3 部分覆盖,完整套件待重建)。
验收二轮:opener 双层门(capability+scope 白名单默认空全拒,L16)——验证升级到"真程序弹出"层;I-beam 光标;页签 160px 封顶。
验收轮返工:①"点 PDF 没显示"=旧实例占用(单实例激活旧窗);②引擎卸载策略改(owner 拍板"关最后 pdf 页签引擎也卸载")——连带修复 destroy 连环哑炮(L15);③全局文本不可选=user-select 级联修复;④树右键 opener=L12 同族漏网(按菜单族扫)。

### 4.7 划词六轮战史(2026-10-02~10-09;细节全文在 pdf-guide §5 与 lessons L17–L21)

| 轮 | 症状 | 根因 | 验证方式演进 |
|---|---|---|---|
| 1 | 划一行选半页 | textLayer 官方 CSS 变量链没抄全 | 合成验证过但真机坏→暴露"合成≠真实"(L17) |
| 2 | 依旧坏 | **WebView2 143 内核缺陷**(官方对照页:Chrome 154 完美/143 蔓延) | 建"真实输入层+官方对照层"(验证体系 v2) |
| 3 | 升级 155 后"仍有残余" | **测试脚本坐标 DPI 虚拟化错 1.25 倍+前台被聊天窗口抢走** | 坐标自校准公式+前台守卫(L18) |
| 4 | 左上角色块/空白整页选 | br::selection 漏抄/容器可选;顺带 scoped 特异性陷阱 | 零打扰三件套立规 |
| 5 | 最大化右出界蔓选/行首精度 | 无字列无 quad;垫内不能起锚;驱动串台 | 命中垫+手动锚定+rAF 钳制+单例自毁(L19/L20) |
| 6 | 按住+空白上下移动→反选 | 原生把锚点拖到文档边缘,半接管设计被污染 | **锚点按下钉死+全程自驱**(终版,L21);页面内派发测试 |

升级执行记录:143→155.0.4283.45(离线包+管理员;本机 EdgeUpdate 停摆,Edge 停 140)。

### 4.8 关窗行为两轮(2026-10-02/09)

第一版=最小化到任务栏(WM_CLOSE 真路径双验);owner 澄清后改**系统托盘**(✕=隐藏、托盘单击恢复、右键 Exit=唯一真退出;实证 WM_CLOSE→隐藏+存活/二次启动恢复/退出落盘 ✓;托盘菜单为纯 UI 入口留 owner 复验)。

### 4.9 Phase 1 Baseline(V1.5 §162,2026-10-01,release 构建)

| 指标 | 值 | 口径 | 目标 |
|---|---|---|---|
| Startup(窗口可见) | 冷 992ms;温 375/88ms | Start-Process→MainWindowHandle≠0,3 次 | ≤2s ✅ |
| 前端就绪 | 646ms | 诊断面板 startupMs(debug,含 CDP 口) | 参考值 |
| Idle 进程树 RAM | **Private 179MB**(WS 382) | 7 进程(1 Rust+6 WebView2) | ≤150 target(非 gate)⚠️ |
| — Rust / WebView2 | 5.9MB / 173MB(browser79+render45+GPU26+net12+storage9+crashpad2) | | |
| Idle CPU | 0.21 CPU·s/60s ≈0.35% 单核 | 进程树 CPU 时间差 | ✅ |

RAM 判读:超标 19% 全来自 WebView2 空底座(Chromium 最低开销);§163 定性 target 非 gate;压缩手段挂 Phase 10。
机型环境:Win11 + WebView2 143.0.3650.96(划词期已升 155),127.0.98.1 工具链。

---

## 修订记录

| 日期 | 变更 |
|---|---|
| 2026-10-01 | 建,随各 Phase 追加 |
| 2026-10-09 | 验证体系 v2(真实输入层+官方对照层) |
| 2026-10-10 | **整体重写(owner 指令)**:手册区(§0–§3)与历史账本(§4)分离;脚本全量入库 scripts/e2e(电池/套件/夹具生成器/oracle);消除全部 %TEMP% 运行引用 |
| 2026-12-17 | §2.3 铁律增第 7、8 条(视觉终审已 PASS、只报像素级小偏差的先发再修;守卫数量按改动大小配)——spec-026 成本复盘里自立的两条,owner 对挂账清仓批方案回「按推荐来，开工」即认(spec-028 F2) |
