# architecture —— AI Project Viewer 技术架构(怎么做)

> 记录技术选型与实现结构。需求与开发顺序见《AI Project Viewer 产品需求与技术设计文档 V1.5 FINAL.md》
> (唯一基线,兼任 spec),交接见 docs/handoff.md,测试规范见 docs/testing.md(未建)。
> **§0 开发环境是建仓第一天就填实的**,其余随项目长。

## 0. 开发环境与跑法(新 agent 第一站;判据:只读这节就能把项目跑起来)

| 项 | 值 |
|---|---|
| 解释器 / 运行时 | 前端 Node v24.14.0(npm 11.9.0 / pnpm 11.1.3);Rust rustc/cargo 1.98.1 stable(x86_64-pc-windows-msvc,rustup 用户级安装于 `%USERPROFILE%\.cargo`;MSVC 链接器由已有 VS 2022 Build Tools 提供,hello-world 编译运行已验证)。⚠️ 安装后仅新终端 PATH 含 cargo,已开着的会话需 `export PATH="$USERPROFILE/.cargo/bin:$PATH"`。**测试/脚本用 Python:conda 环境 pywork**(`C:\Users\wzzpk\.conda\envs\pywork\python.exe`,Python 3.12.13,Playwright 已装,**reportlab 4.5.1 于 2026-12-17 装回**(PDF 夹具重建用;pillow 保持 12.2.0——往这个环境装包先 `pip install --dry-run` 看会动谁,lessons L60);conda 本体 `C:\ProgramData\miniconda3` 不在 PATH,直接用全路径调 python.exe 即可)——owner 指定,别用系统 Python |
| 包管理 | pnpm(前端,**仓库 `.npmrc` 固定 npmmirror 镜像**,npmjs 直连不通)+ cargo(crates.io 直连可通);Windows 11 + WebView2 Runtime 143 |
| 装依赖 | `pnpm install`(前端);Rust 依赖随首次构建自动拉取,`cd src-tauri && cargo fetch` 可预取 |
| 启动(开发) | `pnpm tauri dev`(起 Vite:1420 + debug exe);要可独立运行的 debug exe:`pnpm tauri build --debug --no-bundle` → `src-tauri/target/debug/ai-project-viewer.exe` |
| **打正式安装包** | `pnpm tauri build`(owner 点头才打,红线)→ `src-tauri\target\release\bundle\nsis\AI Project Viewer_<版本>_x64-setup.exe`;**离线大包** ~210MB(webviewInstallMode=offlineInstaller,owner 2026-10-26 拍板,对方电脑缺 WebView2 也能装);**交付位置=仓库根目录 `离线安装包/`**(owner 2026-10-26 指定;gitignore 不进 git/备份——可由本命令重生成);未签名→他人首装弹 SmartScreen 蓝警告属预期;正式版无 CDP 端口/无更新渠道(纯本地目录机制,别人电脑上天然不动作);**重发新版=重新打一个 setup.exe 给对方**(V1 决定:正式版不带自动更新) |
| 跑测试 | 见 docs/testing.md §1(唯一真值):`pnpm check` / `cd src-tauri && cargo test` / 构建;Benchmark 档位见 V1.5 §162–§173 |
| 调试端口(CDP) | dev/体验版**常开** 9322:lib.rs 启动时若 env 未设则给 WebView2 加 `--remote-debugging-port=9322`(e2e 自设端口优先);活体直连=`scripts/e2e/live-inspect.py` 只读快照(owner 2026-10-12 指令,现场报障第一动作)。**正式安装版已关(2026-10-26,spec-011 债清偿)**:门禁按渠道标识——`.exp`(体验版)与 debug 构建(=tauri dev)保留端口;默认标识+release(=NSIS 正式版)**永不设端口**(lib.rs `merge_webview_args` 纯函数+6 单测;正式版启动实证全进程树零监听)。`--disable-direct-composition`(黑线案)全渠道保留 |
| 🔒 备份(异地) | **remote `backup` = `git@github.com:wzz427/ai-project-viewer.git`**(SSH;owner 给的 https 直连在此网络被重置,且指南铁律=远程必须 SSH 地址)。认证=`~/.ssh/github_wzz` 账号级钥匙(一钥匙管一事,与 Gitee/服务器不共用;`ssh -T git@github.com` 回 `Hi wzz427!` 为通)。方法全文=docs/AI-Project-Guide/07-backup-secrets.md + Desktop 指南 advanced/02(两平台篇)。**本项目备份规则**(2026-10-12 立,细则见下方「备份规则」块) |
| 平台已知坑 | ① 路径含空格/中文必须加引号;② WebView2 浏览器加速键抢占应用快捷键 → 已在 Rust 侧 COM 禁用(§147,src-tauri/src/lib.rs);③ git 输出路径基准不一致:status 相对 cwd、diff/log 相对 Git Root,一律用 `git -C <GitRoot>` 规避(V1.5 §196 附注A);④ Rust `canonicalize` 产生 `\\?\` 前缀 → 用 dunce crate(V1.5 §144);⑤ 无 BOM UTF-8 的 .ps1 含中文会被 PS5.1 按 GBK 误读导致解析错乱(lessons L2) |
| 🚫 别碰 | 需求文档是唯一基线,不得未经 owner 修改;密钥文件别读(见 AGENTS.md 红线);不得绕过 V1.5 §143–§147 安全章节"图快" |

### 备份规则(2026-10-12 owner 指令建线,agent 依指南 advanced/02 拟定)

1. **节奏**:一段工作收尾(commit 之后)就推 `git push --force backup main --tags`——AGENTS §五既有规矩,与 commit 同性质,不攒批。**没 commit 的改动不在备份里**(当前 docs/AI-Project-Guide/ 另一会话未提交改动即不在内,该会话收口自会入账)。
2. **核账**:推完必核 `git rev-list --count backup/main..main` = `0`;只信退出码不够。git banner 走 stderr——红字≠失败,以退出码+核账数为准(指南实测坑)。
3. **`--force` 语义**:备份库只有本机往里推,force=远端完全等于本地 main,不存在覆盖他人;远程若意外变 https 地址,先 `git remote set-url backup git@github.com:...` 纠正再推。
4. **装不下(红线)**:密钥(`.env*`/`*.key`/`*.pem`/`secrets/`,.gitignore 占位+推前历史扫描);可重建大物(node_modules/target*/dist);推备份的钥匙本身(只在 `~/.ssh/`);体验渠道二进制(updates/ 在 LOCALAPPDATA,本就不在仓)。
5. **恢复**:本地全丢 → 新机 `git clone git@github.com:wzz427/ai-project-viewer.git`(clone 不需要那把推送钥匙,网页登录即可;此网络 https 直连不稳,SSH 稳)→ 密钥单独放回 → 重装依赖。
6. **演练**:每季度或发大版后,`git clone` 到 `%TEMP%\backup-drill` 对一眼 HEAD 再删——真拉一次才算验证过。
7. **第二平台**:现只挂 GitHub 一线;要加 Gitee 主备份时按指南另挂 remote(两远端各自单独推,互不替代)。
8. **可见性**:该库应为 **Private**——owner 建库时网页上确认一眼(agent 无法读取可见性,记为 owner 确认项)。

## 1. 核心决策表(D 编号;否决项一栏是灵魂——三个月后有人问"为什么不用 X",答案住这)

> 全部决策的完整论证见 V1.5 对应章节;本表是落地索引。

| # | 决策项 | 选定方案 | 否决项 / 关键理由 | 出处 |
|---|---|---|---|---|
| D1 | 桌面框架 | Tauri 2 + WebView2 | 否决 Electron:低 RAM 是核心目标,不为生态引入完整 Chromium | V1.5 §156/§163 |
| D2 | PDF 方案 | PDF.js(含虚拟化/懒加载/非活动释放) | 否决 WebView2 Native PDF:宿主无法控制工具栏/页码/搜索/生命周期,是能力缺失不是性能差异 | V1.5 §91–§98 |
| D3 | 代码查看 | CodeMirror 6 Minimal Read-only | 否决 Monaco:携带大量 IDE 能力,违背 Viewer-only | V1.5 §107 |
| D4 | Markdown | markdown-it,Raw HTML 默认禁用 | 禁脚本执行的安全要求 | V1.5 §86–§88 |
| D5 | Git | System git CLI,只读 Review,全部 `git -C <GitRoot>` + 安全参数(`--no-pager`/`core.quotepath=false`/`--no-ext-diff`/`--no-textconv`) | 否决内嵌 git 引擎:维护成本;安全参数防仓库配置触发外部程序 | V1.5 §68–§70/§196A |
| D6 | 状态持久化 | JSON + debounce 500–1500ms + 原子替换,AppState.version=1 + migration 骨架 | 否决 SQLite:状态量小不值当 | V1.5 §23–§26 |
| D7 | 文件树排序 | Name + Favorites First(Pinned 手工序 + Unpinned 自动序) | 否决 Full Manual Sort:Agent 高频增删文件,人工顺序维护成本持续上升 | V1.5 §33–§40 |
| D8 | Git 子目录场景 | Git identity 仓库级、变化呈现项目级(Badge/Changes/Tab 只算 Project Scope,Branch/Ahead/Behind 仓库级) | 否决父仓库全量呈现:与"当前项目"直觉不符;否决 multi-repo 递归发现:复杂度 | V1.5 §55–§66 |
| D9 | UI 布局 | Sidebar Header Tabs(Files/Git),非 Activity Bar | 否决竖向 Activity Bar:两个工作区不值得占一列 | V1.5 §7–§8 |
| D10 | opener 插件授权(渲染层) | capabilities 只授 `opener:allow-open-url`(http/https);**不授 open-path/reveal/mailto** | 否决 `allow-open-path **`:渲染层处理不可信 PDF/代码文件(pdf.js/CM 为现实攻击面),曾授权任意路径 OS 关联打开=可执行程序;插件文档证实 scope 仅 IPC 层强制,Rust 自由函数(open_path/reveal)不受影响——收紧零代价(spec-011 R20/phase3 双拒探针) | spec-011 §四 D8;2026-10-11 |
| D11 | cmd.exe 宿主传脚本路径 | `raw_arg` 双层引号 `""path""`(SpawnArg::CmdPath) | 否决裸 argv/单层引号:cmd 的 /K 文档行为=引号内含元字符即剥外层引号重析,单层引号下 `a&calc&` 文件夹实证跑出 calc(§145) | spec-011 §四 D7;2026-10-11 |
| D12 | 前端工作区生命周期 | 每项目 viewer 区按 rootPath `{#key}` 整体重挂载(App.svelte);`projectTabs()` 创建分支返回 store 代理而非裸局部对象 | 否决"逐点修补订阅失效":ActiveViewer 的 `$derived(activeTab)` 与 tabsState 失联且跨项目蔓延(0.7.12 冻结大案,诊断 #3 MISMATCH 行+机理定位);keyed 重挂=订阅不可能跨项目变陈;本地复现率仅 ~2%,统计证不出但机理修(L43) | 0.7.12 冻结案;docs/testing.md §4 |
| D13 | 常开探查端口 | lib.rs 启动时(env 未设则)给 WebView2 加 CDP `--remote-debugging-port=9322`;配合 `__aiv.snapshot()`(debugHook.ts)供 live-inspect.py 只读直连 | 否决"只靠诊断日志复盘":owner 指令——软件就在本地开着,应当能直接取现场信息;只读不控、不启不杀;**正式安装版已关(2026-10-26):门禁=渠道标识(.exp/debug 保留,默认标识+release 永不设),见 §0 调试端口行** | owner 2026-10-12 指令 |
| D14 | UI 皮肤体系(spec-014) | app.css 单文件 tokens:三档字阶 11/12/13(600 字重做层级,唯一例外=EmptyState hero 20px)+语义色(--danger 唯一错误红/--accent-soft 染色层/--accent-strong 实底专用)+暗色三面阶梯(壳/阅读面/浮层)+Icon.svelte 内联 SVG 单表(16 枚,2px 描边 24 网格,currentColor)+项目首字徽标 hash(rootPath)→8 色板稳定身份+文件类型图标族复用 viewerType 路由 | 否决图标库/五档字阶/随机徽标色/实底徽标:零依赖+内存最小化+颜色身份可学习+quiet 基调(论据全表=specs/spec-014 §四 D1–D8);对比度全数值化实测(WCAG AA) | owner 2026-10-12 拍板(A 方案/一步到位/亮色为主);评审快照 .impeccable/critique/2026-10-12T09-25-27Z |
| D15 | md 数学公式/图渲染引擎(spec-020) | **双引擎懒加载**:KaTeX(@vscode/markdown-it-katex,0.16.47 与插件单份)+Mermaid 12(securityLevel:strict);首个含 `$`/```math 文档才拉 katex(装上 ~2.7MB V8 常驻),首个含 ```mermaid 文档才拉 mermaid(之后 ~2-3MB,ESM 缓存不可卸载);fence 占位+查看器后处理;解析失败局部化(坏块警示+源码保留) | 否决静态接入:katex 实测 ~2.7MB 常驻、mermaid MB 级,纯文文档不该付(内存第一原则 V1.5 §6);否决公式异步后染:占位闪烁且分隔符解析要重造;守卫固化「纯文文档零加载」 | owner 2026-11-08「都加」;specs/spec-020 |
| D16 | PDF 引擎外置组件与渲染调度(spec-029,0.8.46) | 解码组件(JBIG2 / JPEG2000 两个 WASM)+ 中日韩字符表:构建时从引擎包拷进输出目录(**清单只住 `services/pdfEngineAssets.ts`**,vite 插件拷贝 / 开发期转发),`getDocument` 传 `wasmUrl` / `cMapUrl`;渲染「一页一次只认一个绘制」,失去所有权的绘制只收自己的画布 | 否决把组件提交进仓库(随引擎升级悄悄过期)、提交到 `public/`(多一份要人同步的副本);否决「末尾补一次触发」(白一下再补,竞态还在)、去掉取消机制(缩放连打堆画布,0.7.8 前修过);**不带**标准字体(820 KB,只影响 4/1502 份里符号的形状)、**不开**色彩管理(改变所有 PDF 的取色路径,无报障) | spec-029 §四 D1–D6;owner 2026-12-21「开工」 |

## 1.5 待决问题(摆上桌但"以后再说"的;不是 bug 不是待办,是没被遗忘也没被拍死的取舍)

| # | 问题 | 已知事实 | 何时回来评估 | 归档日 |
|---|---|---|---|---|
| ~~Q1~~ | ~~发布形态(安装包格式/签名/自动更新)~~ | **已拍板(2026-10-11,owner"开工"确认 §184 初始建议):NSIS Setup EXE / V1 不签名 / V1 关自动更新**;V1.5 §197 审计行;实际打包发布=独立动作走红线闸 | 公开分发时重评 Code Signing/Updater/MSI(§184) | 2026-10-11 |
| Q2 | Multi-Repository Workspace(一个 Project 含多个嵌套 repo) | V1.5 §66 明确不做,视为 Non-Git | 真实使用出现该痛点后(V1.5 §187 Future) | |

## 2. 整体拓扑(一张图;Phase 1 实测核实)

```
┌──────────────────────────── AI Project Viewer 进程树(7 进程,Phase 1 实测)────────────┐
│  Rust 主进程 ai-project-viewer.exe(Private 5.9MB,src-tauri/)                          │
│   ├─ project/(Phase 1 已建:canonicalize/去重);fs/ git/ runner/ external/ security/   │
│   │  state/(Phase 4 已建:load/save_state+原子替换+迁移骨架+测试态闸门)               │
│   │  updater.rs(SPEC-INFRA-001:体验版更新——check/apply/relaunch+md5 流式+rename 自替换) │
│   ├─ 插件:single-instance(二次启动激活已有窗)/ dialog(文件夹选择、确认框)          │
│   └─ ↔ IPC(Tauri Commands:resolve_project / startup_elapsed_ms /                   │
│        list_directory / inspect_file / read_text_file / read_media_file /           │
│        load_state / save_state;清单见 V1.5 §159)                                     │
│        ↕ WebView2 ×6(browser/renderer/GPU/network/storage/crashpad,Private 合计~173MB)│
│  Svelte 5 前端(src/,纯 Vite 无路由,组件/ stores/ services/ 见 §3)                    │
│  外部(后续 Phase):System git.exe / PowerShell / CMD / 默认浏览器 / Explorer / VS Code │
└──────────────────────────────────────────────────────────────────────────────────────┘
内存统计口径 = 整个进程树(V1.5 §161);Baseline 数字见 docs/testing.md §3
```

## 3. 代码地图(目录一变就同步;过时的地图比没有还坑人)

> 还没写出来的条目标 **(规划)**;InDev 落地当天把(规划)改实——拖着不改,它就成了过时地图。

```
ProjectViewer/(仓库根)
├── AI Project Viewer 产品需求与技术设计文档 V1.5 FINAL.md —— 唯一需求基线(做什么+怎么做+Phase 计划+验收)
├── AGENTS.md —— agent 第一读物(灵魂+路由)
├── demand.txt —— owner 原始需求原话
├── architecture.md —— 本文件(环境跑法+决策表+地图)
├── specs/ —— SPEC 体系(开工前立项,INDEX.md 台账为状态唯一真值;workflow 状态机在 docs/workflow.md)
│   ├── spec-001-application-shell.md(Phase 1,Done)
│   ├── spec-002-file-system-and-favorites.md(Phase 2)
│   └── SPEC-template.md / INDEX.md
├── docs/
│   ├── handoff.md —— 交接页(现在在哪、上一段为什么)
│   ├── testing.md —— 测试档位+Baseline 真值
│   ├── how-to-report.md —— 汇报模板
│   ├── doc-maintenance.md —— 文档同步总表
│   ├── wrap-todo.md —— 一轮寿命执行清单(wrap 配套)
│   ├── workflow.md —— SPEC 状态机+跃迁自检门(本项目适配 A1–A5)
│   ├── AI-Project-Guide/ —— 指南仓内副本(2026-10-01 入库;test-run 未搬)
│   ├── AI-Project-Guide-revision-proposal.md —— 给指南的修改建议
│   ├── lessons.md —— 踩坑账
│   └── history/INDEX.md —— 历史归档入口
├── .zcode/commands/wrap.md —— /wrap 斜杠命令(压缩前收尾,方法全文)
├── index.html / vite.config.ts / tsconfig.json / svelte.config.js / package.json / .npmrc —— 前端工程(纯 Vite+Svelte5,无 SvelteKit;**0.8.46:vite 插件把引擎的解码组件与字符表拷进 `dist/pdfjs/`、开发期同路转发——清单只住 `src/lib/services/pdfEngineAssets.ts`**)
├── scripts/install-experience.ps1(体验版一次性装机:独立目录+state 迁移+快捷方式;0.8.18 修取包路径=target-exp 隔离目录——原指向 target\release 的 dev 二进制,target-exp 拆分时漏改,新机首装暴露)
├── scripts/publish-experience.ps1(每轮交付:构建 .exp 配置+放 updates+写 update.json——跑法与前置见 testing.md §1.1「发布体验版」行;**0.8.21 spec-019 原子落盘**:staging 临时名+rename+文件锁重试,发布瞬间运行中客户端自动点亮 Update 按钮;**2026-12-05 源码闸**(owner 拍「加」):构建前 `git status --porcelain -- <构建输入>` 非空即拒发并点名文件,构建输入=`src/ src-tauri/ public/ index.html package.json pnpm-lock.yaml vite.config.ts svelte.config.js tsconfig.json`(白名单,新增构建输入位置要手动加),文档不查;`-CheckOnly` 只跑闸不构建;通过时打印「building from commit <hash>」)
├── scripts/e2e/ —— e2e/工装脚本集群(档位与跑法唯一真值=docs/testing.md §1/§3;⚠️ 零打扰红线:aivlaunch.py PID 限定启动,绝不按进程名杀/按标题找窗)
│   ├── 回归五套:phase3-suite / git-suite / recent-suite / acceptance-r3 / pdf-suite(夹具自建,make-fixtures/oracle 供)+update-watch-suite(spec-019 发布即点亮,伪体验布局)
│   ├── spec025_tabs.py —— spec-025 等宽项目页签守卫 18 条(三个隔离实例:3/10/30 个项目,各自状态文件+CDP 9241–9243;可单跑,phase3-suite 末尾自动调用;设 AIV_SPEC025_SHOTS=<目录> 另出 8 张双主题截图供视觉终审);aivlaunch.py 同轮加 main_window_of(pid):先按 pid 限定,再在该 pid 的窗口里按标题前缀挑最大的真主窗、不看可见性(隐藏启动下唯一可见窗是单实例垫窗,L42)
│   ├── benchmark-suite.py —— T3 全量性能档(A–I+Baseline;🔴 owner 批准才跑,结果落 %TEMP%\aiv-bench)
│   ├── freeze-repro.py / freeze-probe.py —— 内容冻结复现器/探针(0.7.12 大案工装;probe 支持 FREEZE_PROBE_EXE/FAST)
│   ├── live-inspect.py —— 活体直连(CDP 9322 只读快照;不启不杀不聚焦;现场报障第一动作,D13)
│   ├── icon-align-probe.py —— 图标几何量测(0.8.18:连活体把 svg 栅格化算墨迹中心/按钮盒高,像素级对齐问题先量测后修,铁律 §2.3-6 先例)
│   └── visual-check-014.py —— spec-014 视觉自检(双主题 8 张截图[脚本实出 8 张,原记 7],offscreen 显示窗口 CDP 出图;截图供人眼/视觉模型终审;0.8.37 修复失效点:找主窗改 aivlaunch.main_window_of[原按旧标题精确匹配]、主题名改 paper/glacier[原用已退役的 light/dark])
├── src-tauri/experience.conf.json(体验版构建片段:identifier .exp,数据/单实例与开发版全隔离)
├── public/favicon.png
├── src/ —— Svelte + TypeScript 前端
│   ├── main.ts / App.svelte / app.css(主题 tokens,data-theme 切换)
│   └── lib/
│       ├── components/ProjectTabs/(顶栏项目标签:增/删/切/active;**AddProjectMenu=0.7.3 + 号两段式菜单,V1.5 §198**:Browse 永第一项+Open Recent 列表悬停✕+Clear,空表时 + 仍直开选框;**0.8.37 spec-025:项目页签等宽 160px**——`.tab` `flex: 0 1 160px` + 显式骨架下限 73px(由条上四个尺寸变量 `--tab-pad/--tab-gap/--tab-avatar/--tab-icon` 算出,lessons L53)+ 名字省略号 + git 状态图标右对齐 + 悬停 title=名称⏎路径,+ 号不收缩;UpdateButton 同轮加不收缩)
│       ├── components/ContextMenu/(ProjectContextMenu:项目右键菜单,顶栏标签与 Files 面板路径共用)
│       ├── components/SidebarHeader/(Files/Git[徽标 §9]/🔍**spec-017 按路径定位入口,Ctrl+L 同**/⚙/↻;0.8.18:↻ 钮 .glyph 改 inline-flex——inline-block 下行内 svg 吃文字基线降部空隙,按钮被撑高 3.5px 致三图标错位[owner 报障,icon-align-probe 几何量测定凶])
│       ├── components/FileTree/(FileTree 宿主 / TreeItem 递归行 / NodeContextMenu Pin 右键)
│       ├── components/ProjectTabs/FileTabs.svelte(主区文件标签条;0.8.37 spec-025:条藏横向滚动条+滚轮横滚,宽度规则不动)
│       ├── components/LocateDialog.svelte(**spec-017 按路径定位对话框**:App 根单槽渲染同 ErrorDialog 模式,打开即聚焦+全选;编排住 locateStore,纯逻辑住 services/locatePath.ts)
│       ├── components/Lightbox.svelte(**spec-021 MD 图片点击放大弹窗**:App 根单槽渲染同 ErrorDialog 模式,暗面 token 衬图;内嵌共享 ImageStage;文案复用 viewer.* 词典)
│       ├── components/Viewers/(ActiveViewer 路由(**Phase 9:{#key}=rel+contentRev——外部重读后 CodeMirror/PDF 重挂载换内容,§160.5 保滚动**) / MarkdownViewer(**0.8.38 spec-026:待办清单=复选框占一列+悬挂缩进,文字整段行内排版;task-lists 插件把整条内容包进一个 label,它不得作 flex 容器**) / **CodeViewer+codeLanguages+codeSearchRegistry(0.7.4:字号一变即重建编辑器实例——CSS 变量改字号 CM 看不见,缓存行高过期致行号列逐行漂移(owner 截图报障);行号随正文同字号)** / JsonViewer / ImageViewer / **PdfViewer(Phase 5:pdfjs legacy+工具栏+虚拟化+切离释放;0.8.46 spec-029:一页一次只认一个绘制,`getDocument` 带解码组件与字符表地址)** / **DiffViewer(Phase 7:side-by-side 并排 diff 单槽视图,0.6.8 返修:双栏行号+路径列头+红绿对置+空侧斜纹+折叠计数条,parseUnifiedDiff 纯解析(D16);§72 超限 Open in VS Code,Esc/× 关)** / **CommitDetailView(0.6.8 返修:提交详情单槽——Message/作者/日期/Hash/文件列表,文件点入提交视角 diff)** / UnsupportedViewer / **ViewerToolbar+activeFind(0.6:文本类统一操作栏=全局字号+Find;Ctrl+F 注册表)** / **ExecutableInfoViewer(Phase 8:§122 exe 信息卡=stat 纯字段,无内容缓冲;0.8.39 spec-027:.lnk 开同一张卡——类型标签 viewer.lnkKind「Windows Shortcut」,Run 按扩展名分流到 runProjectShortcut,信任闸不变)** / **ErrorDialog(0.6.13:窗口正中单槽错误弹窗=Run 失败醒目反馈,§119 修订;Esc/OK/背板关)** / **ImageStage(0.8.29 spec-021:fit/actual+滚轮+拖动的共享缩放舞台,ImageViewer 与 Lightbox 同一模型;0.8.36 spec-024:挂 ResizeObserver 实时算 fitScale 并上报 effectiveZoom,离开 fit 缩放锚定当前实际比例而非 1.0,卸载即断零常驻)**)
│       ├── components/SidebarPanels/(Files=路径框+FileTree / **Git=Phase 7 面板(§50 分支行↑↓/子目录 Repository+Scope 盒/CHANGES+STAGED+RECENT COMMITS/§152/§153 三空态)** / Settings)
│       ├── components/EmptyState/(首启空态,V1.5 §151 文案;0.7.3 §198-b:最近列表非空时 Open Folder 下方渲染只读 Recent 列表,点击即开,失效置灰)
│       ├── components/Toast/(单槽 toast)
│       ├── stores/projectStore.svelte.ts(项目列表+去重+增删+每项目 sidebarMode/Width;会话字段,持久化走 appState;addProjectFromPath 成功两分支(新加/切换)记 Open Recent,spec-010 D1:会话恢复不记)
│       ├── stores/locateStore.svelte.ts(**spec-017 按路径定位**:开合槽+searching 瞬态位+k/n 进度位+submitLocate 编排——归一/项目匹配/逐层走查(ensureDirLoaded 共享树缓存)→切项目+侧栏 Files→revealInTree+openFile/展开高亮;走查失败→按名搜索当前项目(§149 按需 walk),零命中再扩搜其余页签(0.8.31 §六:allSettled 坏根跳过,页签序合并,唯一直跳/列表行带项目名);**0.8.32 §七:代数 gen 取代 inFlight 门——新 submit/close 取代在飞搜索,旧代结果 unheard**;pickLocateResult 收行对象直落 land 不重走相对解析;错误走 toast;零驻留)
│       ├── i18n/(**spec-016 语言切换**:dict.ts=en/zh 双字典~210 键+translate/relativeTimeDict 纯函数;t.svelte.ts=t/tf/rt/relTime 响应层(读 settings.locale);rustErrors.ts=后端报错 30 条前缀映射+源锚点防漂移)
│       ├── stores/settingsStore.svelte.ts(AppSettings:theme/fontSize/全局 showSystemFolders;Phase 4 起持久化)
│       ├── stores/diagnosticsStore.svelte.ts(启动耗时/拦截计数,给验收当证据;0.6.12 增 600 条运行日志环——全局 error/rejection+boot/tab/viewer/project/git-view 事件,Settings Export Diagnostics 经 Rust write_diagnostics 落盘 app_config_dir/diagnostics;0.6.13 §164 增量:面板只留导出按钮,读数进报告)
│       ├── stores/toastStore.svelte.ts
│       ├── stores/fileTreeStore.svelte.ts(每项目树态:expanded/pinned/foldersFirst,相对路径身份;恢复入口 restoreTreeState/restoreExpandedFolders;0.6.4+:展开/重展开/根一律强制重读,revealInTree 自动展开祖先链;**Phase 9:applyTreeRenames/pruneRemovedDirs——watcher 改名/删除先改路径键态再 refreshProject(§84/§83)**)
│       ├── stores/tabsStore.svelte.ts(每项目 FileTabState+内容缓存(SvelteMap——$state 深代理不包 Map,lessons L13);恢复入口 restoreTabs/ensureContentLoaded(**0.8.39 spec-027 D4:restoreTabs 经 viewerType.rederivePersistedViewerType 重判——按扩展名定的 stat 卡类型(executable/media)在恢复时胜过状态文件里的旧判定,更新前记成 binary 的 .lnk 页签重启即升级;其余类型维持原判**;**0.8.40:restoreTabs 给判定卡按最终页签类型推导 unsupportedReason(binary→binary / unsupported→huge,该字段不入状态文件);reloadFile 的 stat 卡分支统一覆盖 binary/unsupported/executable/media——每次回填 size/modified(恢复出的页签缺这两个运行期字段,只查属性不读字节),『第一次回填』不算『文件变了』(此前误触发 §82 的『已更新』提示,当前页签是信息卡时每次启动必现)**);激活/切换文件时 closeDiff 让位 diff 视图;**Phase 9:reloadFile(§82 单文件重读原语,Ctrl+R 与 watcher 共用;contentRev++ 驱动查看器换装)+applyTabRenames(§84 页签/缓存键/active 跟随改名)**)
│       ├── stores/errorDialogStore.svelte.ts(0.6.13:居中错误弹窗单槽)/
│       ├── stores/watcherStore.svelte.ts(Phase 9 编排:listen fs-changed→改名应用→refreshProject→开着的页签按需 reloadFile→refreshGitNow(**直取非防抖,L34:事件可在隐藏窗到达,定时器会冻**)→激活页签变了才 toast §82;**0.7.1 起单 lane 串行+忙时合并批次防堆积(L35),lane 内无 setTimeout**)/
│       ├── stores/gitStore.svelte.ts(Phase 7 运行时 git 态,§20 零持久化:每项目快照+marks 缓存;refreshGit 400ms 防抖/refreshGitNow 启动直取(隐藏窗口 timer 冻结,lessons L28);单槽 gitViewSlot(diff/commit 两态,0.6.8 返修;Git 视图接管主区时 App 隐藏 FileTabs);forgetGit 随项目移除;**0.8.37:projectGitState 新建状态对象后从仓读回再返回**——`$state` 读回的是代理,原样返回会让 fetchInto 的身份核对丢弃每个项目的首次取数=未激活项目页签启动后无 git 图标,lessons L52)/
│       ├── stores/recentStore.svelte.ts(0.7.3 Open Recent MRU 态,§198:≤10 条 canonical 路径 record/remove/clear/restore;持久化搭 appState.recentFolders 可选字段与 stateSync 既有防抖车,零新增定时器)
│       ├── services/appState.ts(持久化纯函数:白名单序列化+自愈解析;0.7.3 recentFolders 可选字段——非空才写、读取截断自愈,恢复只 adopt 不 record)+ sessionRestore.svelte.ts(启动恢复编排:resolve 校验,失效项目跳过)+ stateSync.svelte.ts($effect.root 防抖 800ms 保存+pagehide flush)
│       ├── services/debugHook.ts(0.7.11:window.__aiv.snapshot() 只读探查钩子——projects/tabs 每根态/DOM 查看器身份(data-rel 对照)/日志环摘要;live-inspect.py 经 CDP 9322 直取,pre-0.7.12 客户端自动回退 DOM 比对;**0.8.37:快照加每项目 git 状态 status/error/loading**——`$state` 代理类身份 bug 单测看不见,只能这样读真实实例的 store 实况)
│       ├── services/avatarColor.ts(0.7.14:rootPath FNV-1a hash→8 色板稳定徽标色+首字母,spec-014 D3)
│       ├── components/Icon.svelte(0.7.14:全应用唯一图标表——16 枚内联 SVG/2px 描边/currentColor,替换全部 Unicode/emoji 字形;FILE_ICONS 类型族映射消费 viewerType 路由,spec-014 D1/D4)+ services/viewerType.ts iconFamilyOf(类型图标族=查看器路由同源)
│       ├── constants/treeVisibility.ts(可见性过滤;8 名单唯一真值在 Rust file_tree.rs;**spec-018 B 增派生临时显示**:openChainDirs/keepNamesUnder 由打开页签现算隐藏祖先链,visibleEntries 加 keepNames 豁免——零驻留,关页签即隐)
│       └── services/shortcuts.ts(P0 快捷键中央 dispatcher,0.8.18 增 ctrl+l 定位)/ tauri.ts(invoke 封装)/ appTitle.ts(0.8.34:标题栏版本号纯函数 spec-023——App 启动取 app_version 拼「AI Project Viewer <版本>」同串写 document.title+原生 setTitle,版本真值=tauri.conf.json 零第四处;blank/unknown 退裸名;**0.8.35 返修:原生 setTitle 需 capabilities 显式授 core:window:allow-set-title——core:default 不含改动类窗口命令,0.8.34 权限拒绝被静默吞=标题栏没变而 DOM 守卫照绿,lessons L66;现失败 diagEvent 留痕+phase3 守卫 win32 直读原生标题**)/
│           locatePath.ts(**spec-017 纯函数**:normalizeInput 引号/斜杠/大小写/盘符归一+matchProject 最长根前缀+resolveRel 逐段 ci 走查回真名+searchFallbackQuery+mergeProjectSearches 跨项目合并[页签序/合并后重截断,0.8.31],vitest 直测)/
│           mdLinks.ts(**spec-018 纯函数**:resolveDocLink 把 markdown 内链/图片 href 归一为树同构规范 rel——剥锚点查询/percent 解码/`\` 分隔/`.` `..` 消解/`/` 根相对/逃逸根 null,MarkdownViewer 唯一消费点,vitest 直测)/
│           imageZoom.ts(**spec-024 纯函数**:ZOOM_STEP_FACTOR=1.15/computeFitScale/effectiveScale/stepZoom[含超大图 <10% 下限放宽]/formatZoomPercent/isActual100Active,ImageStage+ImageViewer+Lightbox 唯一缩放数学源,vitest 直测)/
│           fileSize.ts(**spec-028 B3 纯函数**:formatFileSize——1 MB 以下 KB / 以上 MB,一位小数,非有限值与负数按 0;Unsupported / Executable / Media 三张信息卡唯一的大小格式源,vitest 直测)/

│           markdownRender.ts(渲染器工厂:html:false/linkify/typographer+hljs 围栏着色+KaTeX 懒装+mermaid 占位;**0.8.38 spec-026:core 规则 task-list-trim-separator**——task-lists 插件(`label:true`,整条待办项包进一个 `<label>`)保留的「`[ ] `」分隔空格在此去掉,间距归样式表管,vitest 直测)/
│           tabStripScroll.ts(**spec-025 DOM 函数**:wheelScrollsX——只能横向滚动的条上把竖向滚轮转成左右滚(Chromium 原生不滚,仅 Shift+滚轮/触控板 deltaX);不可滚或已到头不拦截,deltaX 手势交还浏览器;ProjectTabs 与 FileTabs 两条共用,无状态随元素生灭零驻留;node 环境单测不覆盖,由 e2e spec025 守)/
│           treeSort.ts(显示序纯函数,§33–36)/ treeSort.test.ts(vitest)/ watcherIgnore.ts(§32 清单,与可见性分家;**Phase 9 起为 Rust watcher.rs 同款清单的 TS 侧镜像(注释互指,D8)**)/
│           watcherApply.ts(Phase 9 纯函数:needsReload 精确路径/isGone 含目录前缀/renamedRel 改名映射+vitest)/
│           recentList.ts(0.7.3 Open Recent 纯函数,§198:insertRecent MRU 去重截断+recentName/recentParent 行拆分,vitest 直测)/
│           viewerType.ts(扩展名→查看器路由;**0.8.39 spec-027:isShortcutName=.lnk 扩展名唯一拼写(.lnk 并入 executable 类型,D1)+rederivePersistedViewerType 会话恢复重判(D4),vitest 直测**)/ handoffMenu.ts(Phase 6:右键移交分型菜单构建,树/页签同源+剪贴板 toast;**0.8.39 spec-027 D3/D5:Run 条目按扩展名分流——.lnk→runProjectShortcut、其余→runProjectExecutable,同一条 runWithTrust 闸**)/
│           menuKind.ts(Phase 8 菜单分型纯函数,§142 切片:script/exe/msi,handoffMenu 消费+vitest 直测;**0.8.39:.lnk 归 exe 类=与 exe 同款菜单形**)/ gitFormat.ts(Phase 7 纯函数:badgeText §9/relativeTime §54——%ct 秒 Rust 侧 ×1000 转 ms(0.6.8 修 "56y ago")/marksByRel §46/letterClass 配色类)/ diffSideBySide.ts(0.6.8:unified→并排行拉链纯解析,DiffSegment/DiffRow;**0.8.42 spec-028 D1:intraLineSpans——改动行的前后缀裁剪,返回两侧变动区间,代理对边界各退一单位;不做字符级 diff**,vitest 直测)/
│           ContextMenu/menuPosition.ts(右键菜单视口钳制,0.6.3)
└── src-tauri/ —— Rust 后端
    ├── tauri.conf.json(窗口 1280×800/CSP/NSIS/dragDropEnabled:false——HTML5 拖拽必需,lessons L10)
    ├── capabilities/default.json(**0.7.6 最小授权**:core:default + dialog:default + opener:allow-open-url 限 http/https——渲染层不持有任何 open-path/reveal 能力,D10)
    └── src/
        ├── main.rs / lib.rs(插件装配+启动耗时命令+WebView2 加速键 COM 禁用+RunEvent::Exit 状态兜底写;**Phase 9:manage 单槽 Mutex<Option<WatchSlot>>——激活项目唯一监听,start 换槽原子停旧(D6)**)
        ├── project/manager.rs(resolve_project:canonicalize+校验,8 个单测;paths_exist=0.7.3 Open Recent 批量存性检查(置灰判据),async+spawn_blocking 守 L35,9 个单测)
        ├── state/(Phase 4:mod.rs 两命令+测试态闸门 AIV_STATE_FILE/拒访;persistence.rs 原子写+损坏隔离;migration.rs 版本路由,10 个单测)
        ├── file_tree.rs(list_directory:单层+§29 打标+hidden_count+越界拒;§176 块1;search_project_files:§148/§149 按名/尾缀搜索,**0.8.32 走查改 std 作用域线程工作队列**[available_parallelism 夹 1–8,零依赖,排序保确定性,cap/truncated 合并时套用],计时测试 #[ignore] 手跑)
        ├── file_inspect.rs(inspect_file/read_text_file/read_media_file/read_binary_file:§101 流水线+按编码解码+图片 data URL+PDF 原始字节通道(ArrayBuffer,100MB 顶),守卫全在 Rust 侧;**0.7.6 起四命令全 async+spawn_blocking——大文件读盘/base64 不上主线程,spec-011 P2**)
        ├── handoff.rs(Phase 6 §132 ExternalEditor 抽象=NotepadEditor/VSCodeEditor+§133 语义命令 edit_in_quick_editor/open_in_code_editor/reveal_in_explorer/open_with_default_app/open_in_browser;全部先 canonicalize 校验(§143/§144);VS Code 探测=Local\Programs→Program Files→PATH 的 code.exe,11 单测;**0.8.39 spec-027:`shell_launch::open_associated` 与 `e2e_dry_run_is_active` 放开为 pub(crate) 供 run.rs 快捷方式命令复用;禁用名单 DENY_EXECUTABLE_EXTS 不动——lnk 仍拒于这条无信任闸的通道,启动走 run_project_shortcut**)
        └── run.rs(Phase 8 运行层;**2026-12-18 spec-028 C1:脚本命令的启动半拆出 `launch_script`(干跑闸),三类 Run 在测试启动器下都起不了真程序**:run_project_script/run_project_executable 两语义命令+**0.8.39 spec-027 第三个语义命令 run_project_shortcut——.lnk 本身交 ShellExecuteW(系统解析目标/参数/起始位置,目标可在项目外=资源管理器双击,D2);校验纯函数 resolve_shortcut(存在·是文件·.lnk·路径闸)与启动半 launch_shortcut(dry_run 闸,D6)分开,单测不碰 shell;与 exe 命令各管各的白名单(D5),4 单测**;**0.8.40:exe 命令的启动半 launch_executable 同样带 dry_run 闸(与快捷方式命令共用 e2e_dry_run_is_active)——测试启动器下守卫误点 exe 卡的 Run 也起不了真程序,单测 executable_dry_run_never_spawns;脚本命令有意不加(run-live-check.py 要靠它在测试启动器下真启动),去处=下次动 run.rs 或该脚本时收口**;§117/§118 持久宿主策略=cmd /K+powershell -NoExit+CREATE_NEW_CONSOLE(实验定,spec-008 §一);**0.7.6:cmd /K 脚本路径走 SpawnArg::CmdPath=raw_arg 双层引号 `""path""`——cmd 见元字符剥单层引号重析,实证 a&calc& 文件夹可注入跑 PATH 命令(D11)**;§120 无 -ExecutionPolicy;§121/§124 cwd;扩展名白名单住 Rust;spawn 后即忘零驻留)/ git.rs(Phase 7 只读 Git Review:git_snapshot/git_diff/git_commit_detail 三命令(**0.7.1/0.7.6 全 async+spawn_blocking——起 git.exe 的重活禁上主线程,L35+spec-011 P1**;0.6.8 增 show 详情:改名/作者/文件,hash 消毒;**0.7.6:产生补丁的 diff 与 commit 视角 show 全带 --no-ext-diff/--no-textconv——曾漏 show 两处,§70**);§65 全部 git -C <GitRoot>+§70 安全旗标 --no-pager/quotepath=false/--no-optional-locks;porcelain=v2 解析(renamed TAB 双路径实证)+Scope 过滤换算项目相对路径;§72 diff 流式截断 2MB/20k 行+10s 超时+CREATE_NO_WINDOW;**0.8.33:spawn 前置会话闸(spec-022 D1/D2)——SM_SHUTTINGDOWN 非零即拒绝拉起:关机窗口内新进程必 0xc0000142 且其系统错误框阻塞重启,归因未实锤但修掉即除名;Err 非 NotFound 不误报缺 git**;run.rs/handoff/updater 不加闸=全用户动作触发,D4)
        └── watcher.rs(Phase 9 监听层:notify-debouncer-full 400ms 单槽+start/stop_project_watch 两命令——**0.7.2 起均 async+spawn_blocking,监听生命周期永不进主线程(L35/L36)**;**NoCache 换 FileIdMap(L36:Windows 默认缓存会在 watch() 全树 WalkDir+逐文件开句柄,真实仓库分钟级卡死主线程)**;§32 忽略清单 Rust 侧路径段过滤(事件不跨 IPC,§80);**Windows rename=单事件 Name(Both) 带 [from,to],拆成相邻 From/To 再配对(lessons L33,§84)**;storm 上限 200/窗折叠全量刷新;spawn_watcher 泛型 sink(生产=emit/测试=mpsc);canonicalize 围栏;单测含真监听冒烟)
```

| 改什么功能 | 去哪个文件 |
|---|---|
| 项目增/删/去重逻辑 | src/lib/stores/projectStore.svelte.ts + src-tauri/src/project/manager.rs |
| Open Recent 最近文件夹(0.7.3,§198) | stores/recentStore.svelte.ts(态)+ services/recentList.ts(纯函数)+ components/ProjectTabs/AddProjectMenu(+ 号菜单)+ EmptyState(只读列表)+ projectStore.addProjectFromPath(记录点)+ project/manager.rs paths_exist(置灰)+ appState recentFolders(持久化) |
| 顶栏标签 UI / 右键菜单 | src/lib/components/ProjectTabs/ProjectTabs.svelte |
| 项目页签等宽与两条标签条的滚动条/滚轮横滚(0.8.37,spec-025) | ProjectTabs.svelte + FileTabs.svelte(条样式与 wheel 挂载)+ UpdateButton.svelte(不收缩)+ services/tabStripScroll.ts(共享滚轮横滚)+ app.css(html 藏滚动条);守卫 scripts/e2e/spec025_tabs.py(可单跑,phase3 末尾自动带);**0.8.40:项目条末尾内边距 `padding-inline-end: var(--tab-pad)`——Update 按钮右侧留 12px,不再贴窗口右缘(溢出滚到头仍保留;spec025 守卫改判 2+新增 1,acceptance-r3 一条改判)** |
| 右键移交条目(树/页签/项目,§135–141 分型唯一真源) | src/lib/services/handoffMenu.ts(菜单构建+剪贴板)+ src-tauri/src/handoff.rs(命令) |
| 侧栏 Files/Git/Settings(含头部 ↻ Refresh 图标,0.6.5/0.6.6) | src/lib/components/SidebarHeader + SidebarPanels |
| 按路径定位(0.8.18,spec-017/V1.5 §200) | services/locatePath.ts(归一/匹配/走查纯函数)+ stores/locateStore.svelte.ts(编排)+ components/LocateDialog.svelte + SidebarHeader 🔍 按钮 + shortcuts.ts ctrl+l;复用 fileTreeStore.ensureDirLoaded/revealInTree + tabsStore.openFile |
| 文档内链规范化定位+隐藏链临时显示(0.8.19,spec-018/V1.5 §201) | services/mdLinks.ts(链接归一纯函数)+ MarkdownViewer(链接/图片两处消费)+ treeVisibility(openChainDirs/keepNamesUnder/keepNames)+ FileTree/TreeItem($derived 派生链)+ tabsStore.openRelsOf;复用 openFile/revealInTree/absolutePathOf 全链路自动受益 |
| MD 图片点击放大(0.8.29,spec-021/V1.5 §197) | components/Lightbox.svelte(App 根单槽渲染同 ErrorDialog 模式,暗面 token ×3)+ stores/lightboxStore.svelte.ts(两字段瞬态槽,关即清零)+ Viewers/ImageStage.svelte(**共享缩放舞台**:fit/actual+滚轮+拖动,ImageViewer 与 Lightbox 同一模型)+ MarkdownViewer(onLinkClick 前置 img 分支:链接图走链接/缺失图 inert/光标 affordance);文案复用 viewer.* 词典零新键 |
| Markdown 待办清单排版(0.8.38,spec-026/V1.5 §197) | Viewers/MarkdownViewer.svelte(样式:`.task-list-item` 上的 `--task-box`/`--task-gap` 同源定义复选框宽与缩进;label=块级+悬挂缩进;嵌套清单同偏移;已勾选项内链接随整条变淡;勾选标记绝对定位[已勾选框与未勾选框同行等高];嵌套清单里的待办项左移量=框+间距[文字对齐同级圆点])+ services/markdownRender.ts(core 规则 `task-list-trim-separator` 去复选框后的分隔空格);纯样式+一条 token 规范化,零 JS 零驻留 |
| 运行脚本/程序+项目信任(Phase 8) | src-tauri/src/run.rs(运行层;三个启动半 launch_shortcut / launch_executable / launch_script 都在同一个 e2e 干跑闸后面——脚本那个 2026-12-18 spec-028 C1 补上) + projectStore.trustedForExecution(§129 门,前端 UX 门+Rust 扩展名/路径围栏) + handoffMenu.runWithTrust(§128 确认框+§119:成功静默/失败居中弹窗) + ExecutableInfoViewer + ErrorDialog |
| 快捷方式 .lnk 点了能启动(0.8.39,spec-027/V1.5 §204) | services/viewerType.ts(isShortcutName 路由并入 executable+rederivePersistedViewerType)+ menuKind.ts(.lnk 归 exe 类)+ handoffMenu.ts(Run 分流)+ Viewers/ExecutableInfoViewer.svelte(类型标签/Run 分流)+ tauri.ts(runProjectShortcut)+ i18n dict.ts/rustErrors.ts + stores/tabsStore.svelte.ts(restoreTabs 重判)+ src-tauri/src/run.rs(run_project_shortcut)+ handoff.rs(open_associated/e2e_dry_run_is_active 放开);守卫 scripts/e2e/phase3-suite.py(spec027_* 5 条 + 0.8.40 的 p8_exe_card_run_dry_run)+ spec027_lnk.py(独立实例 7 条:原 3 条 + 0.8.40 的 restored_card* 4 条,可单跑,phase3 末尾自动带) |
| 重启后信息卡丢字段 / 启动误报「已更新」(0.8.40,V1.5 §205) | stores/tabsStore.svelte.ts(restoreTabs 按类型推导原因 + reloadFile 的 stat 卡分支四类统一,首次回填不算变化)+ Viewers/UnsupportedViewer.svelte(大小未知时不渲染那一行);守卫 vitest `stores/tabsStore.restore.test.ts`(12 条)+ scripts/e2e/spec027_lnk.py(restored_card* 4 条) |
| 二进制卡主按钮折行 / 待办清单顶层复选框列 / 信息卡大小格式(0.8.41,spec-028 B1–B3,V1.5 §206) | app.css(`.card-actions button` 的 text-wrap: balance,文案不动)+ MarkdownViewer.svelte(`.rendered` 上的 `--list-indent` 同时喂列表内边距与顶层待办项回拉,嵌套层规则不动)+ services/fileSize.ts(formatFileSize)+ Viewers/UnsupportedViewer·ExecutableInfoViewer·MediaInfoViewer(共用);守卫 phase3 `binary_card_primary_button_balanced` / `binary_card_shows_kb_size` / `md_task_top_checkbox_column_aligns` + vitest `services/fileSize.test.ts`;改前 / 改后证据脚本 scripts/e2e/spec028_shots.py |
| Git 只读检视(徽标/页签 ✓●/树标记/Git 面板/并排 diff/提交详情/刷新触发,Phase 7+0.6.8 返修) | src-tauri/src/git.rs(命令+解析) + src/lib/stores/gitStore.svelte.ts(态+防抖) + gitFormat.ts/diffSideBySide.ts(纯函数) + GitPanel(0.6.8 照 VS Code 重排:分段文件名/计数徽章/提交图形列)/DiffViewer/CommitDetailView 组件 |
| 对比视图行内高亮(0.8.42,spec-028 D1,V1.5 §207) | services/diffSideBySide.ts(intraLineSpans 纯函数)+ components/Viewers/DiffViewer.svelte(`$derived` 渲染模型:只对 mod 行算,每侧 = 裸文本 + 一个 `.mark` 元素 + 裸文本;截断分支不渲染;`.cell .mark` = 该侧 git 配色的 color-mix);守卫 git-suite `git_diff_intra_line_marks` + 近上限压测三条 `git_diff_near_limit_*` + vitest `diffSideBySide.test.ts`;证据脚本 scripts/e2e/d1_shots.py |
| 文件变化实时监听(Phase 9:树/查看器/Git 自动刷新+删除改名同步) | src-tauri/src/watcher.rs(监听+防抖+忽略+配对) + stores/watcherStore.svelte.ts(批次编排) + services/watcherApply.ts(纯匹配) + tabsStore.reloadFile/applyTabRenames + fileTreeStore.applyTreeRenames/pruneRemovedDirs + App.svelte(激活项目 start/stop effect+initWatcher) |
| 主题/外观 tokens | src/app.css + stores/settingsStore.svelte.ts |
| 现场冻结/内容不一致取证(活体直连) | scripts/e2e/live-inspect.py(CDP 9322 只读,不启不杀)+ src/lib/services/debugHook.ts(__aiv 快照)+ freeze-probe.py(本地复现探针;诊断日志导出=Settings→Export Diagnostics) |
| 快捷键拦截/新组合注册 | src/lib/services/shortcuts.ts(禁用浏览器加速键在 src-tauri/src/lib.rs) |
| 窗口/安全策略 | src-tauri/tauri.conf.json |

## 4. 硬规则(代码层面必须守的)

- **内存最小化是第一实现原则**(owner 2026-10-02 立规,V1.5 §6 增量修订):每个开发决策(选型/数据结构/缓存策略/生命周期)都过内存秤——能不驻留的不驻留、能延迟加载的延迟加载、用户关闭的就真正释放;"先做完再优化内存"不被接受。落地参照:查看器懒加载(§94)、PDF 每文档独立 worker+关最后页签引擎归零(lessons L15)、非激活查看器卸载(§160.5)、大文件守卫在 Rust 侧(§104/§106)。新功能交付时主动报内存账。
- **起外部进程或读大文件的 Tauri 命令一律 async+spawn_blocking**(0.7.6 起,L35/L36 的泛化):同步命令跑在原生主线程,git.exe/大文件读盘在那里就是冻窗;0.7.1 git_snapshot、0.7.6 git_diff/git_commit_detail/read_text/media/binary/inspect 全部已转。新命令默认 async,同步命令里禁 IO/进程。
- **渲染层插件授权最小化**(0.7.6 起,spec-011 R20):capabilities 只授前端实际调用的能力(现仅 opener open_url http/https);Rust 侧经插件自由函数的调用不受 scope 影响,不许"顺手"给渲染层留授权。
- 一切文件/进程操作遵守 V1.5 §143–§147:路径 canonicalize 后按 Path 语义校验在 Project Root 内;进程一律 Executable + Args Array,禁止 shell 字符串拼接(**cmd.exe 的 /K 载荷走 raw_arg 双引号**,architecture D11);前端无任意执行命令。
- git 一律 `git -C <GitRoot>` 执行(输出基准统一,见 §196 附注A);**产生补丁的 git 调用(diff/show)必带 --no-ext-diff --no-textconv**(§70,0.7.6 起含 commit 视角)。
- Viewer 只读:任何情况下不得引入编辑能力(V1.5 §5)。
- 每个 Phase 必须:编译→运行→测试→benchmark(如需)→报告→停,等 owner 确认(V1.5 §191)。
- 标识符英文,文档中文;首个密钥引入当天建《密钥总备份》(目前零密钥,不建空账)。

## 12. 修订记录(架构决策变更必记:谁拍的、推翻了什么)

| 日期 | 版本 | 变更 | 触发 |
|---|---|---|---|
| 2026-12-21 | 0.8.46 | **PDF 一打开就完整显示 + 扫描件解码**(spec-029,D16):①`PdfViewer.svelte` 渲染调度改成「一页一次只认一个绘制」——在途登记 = 页 → 这次绘制(任务 + 自己的画布 + 缩放),任何 await 之前登记,每个 await 之后核对所有权,失去所有权的只释放自己的画布;此前被取消的绘制在收尾时调用「释放整页」,把后继画布也清掉,打开后白到滚动(自 0.7.8 起)。②新 `services/pdfEngineAssets.ts`(引擎外置文件的唯一清单:两个解码组件 `jbig2.wasm` / `openjpeg.wasm` + 许可声明、中日韩字符表;明确不带的各带理由)+ `vite.config.ts` 内联插件(构建结束拷进 `dist/pdfjs/`、开发服务器同路转发;不进 git)+ `getDocument` 传 `wasmUrl` / `cMapUrl`;此前 JBIG2 / JPEG2000 扫描页整页全白、非内嵌中日韩文字丢字(自立项起)。不带标准字体、不开色彩管理;安全策略没动。③顺带(内存账时查出):0.8.44 的「关页签清零在屏画布」一直空转(Svelte 5 顶层 effect 推迟创建、按序拆,卸载清理里 `slots` 已空)→ 清零挪进 `registerSlot` 的 destroy。守卫:pdf-suite 32 → 40(读画布像素、全程不滚动;三个手拼夹具),新增先在 0.8.45 构建上跑红;check 0/0+vitest 220/220(+4)+pdf-suite 40/40+phase3 221/221+acceptance-r3 8/8;程序本体 +1.08 MB,零新增常驻 | owner 2026-12-21 报障三条(带截图)→ 方案落纸面 → 回「开工」;全账 testing.md §4 0.8.46 条;pdf-guide §2.5 / §2.6 / §4.8;教训 L78、L79 |
| 2026-12-18 | 0.8.42 | **Git 对比视图行内高亮(挂账清仓批 spec-028 D1)**:被修改的行里真正变动的一段再盖一层更深的底色(前后缀裁剪,不做字符级 diff;一行两处改动会连成一段=已知边界);新纯函数 `services/diffSideBySide.ts` 的 `intraLineSpans`,`DiffViewer` 只对已渲染的 mod 行各算一次;初版每侧三个元素,压测(近上限 19800 行差异)量出多 5.9 万元素,发版前改成每侧一个元素;check 0/0+vitest 211/211(+6)+git-suite 37/37(含近上限压测三条)+phase3 218 PASS+acceptance-r3 8/8+recent 21/21;守卫先在 0.8.41 构建上跑红;压测数字与视觉终审见 testing.md §4 0.8.42 条 | owner 2026-12-17 对挂账清仓批方案回「按推荐来，开工」(§五 #3「Git 对比视图:行内高亮」取默认=做;并排对比上线时记下的打磨项,放了两个多月) |
| 2026-12-18 | 未发版(spec-028 C1;随下一版带出) | **脚本 Run 加后端干跑闸**:`run.rs` 的 `run_script_inner` 启动半拆成 `launch_script(…, dry_run)`,三类 Run 共用一个 `e2e_dry_run_is_active`,测试启动器下守卫误点也起不了真程序;手动工具 `run-live-check.py` 改成不带 AIV_TEST_PROJECT 启动(预置未信任会话),控制台窗按窗口句柄差集 + 窗口类找、跑完发 WM_CLOSE 关掉;phase3 +1 `p8_trusted_run_script_is_dry_run`;cargo 155/155。**「大对比关掉后内存不归还」查清**(spec-028 N1):不泄漏,10–30 秒内浏览器自己收干净;上午记的「强制回收后残留」是 Playwright `locator.click()` 的引用(教训 L68);产品代码未动,做不做等 owner 定 |
| 2026-12-19 | 未发版(批末收尾:离线安装包 0.8.42 重打 + 全量基准复跑) | **挂账清仓批批末收尾**:离线安装包重打为 0.8.42(2026-12-18;HEAD 源码构建,入 `离线安装包/`;289.9 MiB);全量基准 A–I 复跑(2026-12-19;32 条检查 31 过、1 没过(A 档空闲 CPU 2.48 CPU·秒/60 秒,闸 < 1.2;10 月 0.12)——其余各档与 10 月持平或更好;没过的这条已追测到「在浏览器主进程、时有时无」,根因没查清);删两个旧安装包与测试残留(40 个路径 599.9 MB);「大对比关掉后内存」一事查清不泄漏、owner 定不做结案。基准脚本 `benchmark-suite.py` 修四处过期(标题前缀找窗 / `main_window_of` / 新鲜构建检查 / 启动计时口径;教训 L69)。顺带查清:打包日志里的「给程序写入安装包类型标记」是临时的,打包结束即还原,测试程序仍是标准版,不必重新生成。**(12-20 夜续)**A 档空闲 CPU 没过的根因查清:通义输入法的界面客户端进程在读「拿到焦点的窗口」,测试实例当时一启动就抢了前台(spec-028 N2 / N5);0.8.45 测试构建复跑 A 档两次 ALL PASS;同夜把 A 档旧的启动计时口径(含脚本自己的启动前准备)退役为只记录 |
| 2026-12-19 | 0.8.43 | **文件监视通路上的 git 刷新加节流**(挂账清仓批 spec-028 N3):`gitStore.svelte.ts` 新增 `refreshGitThrottled`(同一项目每秒至多一次快照,首次立即、末次不丢;`forgetGit` 取消末尾定时器),`watcherStore.svelte.ts` 的文件监视通路改调它;启动 / 手动 / 获焦 / 切项目的即时刷新不变。查清在先:连续改写时真实数字是每分钟 717 个 git.exe(基准的「79 → 133」是采样残影,只抓到 24–29%),修后 180;守卫 vitest 5 条 + 基准 E 档精确计数(上限按设计 210)。同版带出脚本 Run 干跑闸。测试工具:基准 B / D 启动从进程启动起算、A / D 与 phase3 空闲 CPU 分「我们的进程 / 浏览器主进程」两条闸(spec-028 N2:别的程序经界面自动化接口读窗口时浏览器主进程会耗电,不是程序回归) |
| 2026-12-19 | 0.8.44 | **PDF 关页签当场释放**(spec-028 N4):`PdfViewer.svelte` 的 `dropCanvases` 在页离开渲染窗口、渲染途中被释放、组件卸载三处先把画布宽高设 0(位图同步释放,不再等浏览器下次垃圾回收——此前每开关一次渲染进程多留约 22 MB、线性);`pdfEngine.ts` 记下第一个 PDF 打开前页面已有的字体,最后一个 PDF 页签关掉时注销引擎登记的字体。守卫 = pdf-suite 末尾两条 |
| 2026-12-19 | 0.8.45 | **三处**(挂账清仓批 spec-028 N3–N5):①`pdfEngine.ts` 释放引擎时把交给 pdf.js 的后台线程从其模块级槽位 `GlobalWorkerOptions.workerPort` 取出——此前最后一个关掉的 PDF 页签整套页面节点被该线程对象的事件闭包攥着到下一次开 PDF(强制回收后 101 个页槽仍活着);②`git.rs` 快照加两张会话内小表(仓库根按「往上找最近的 `.git`」核对后复用;提交列表按「仓库根 + 范围 + HEAD」记,各带上限),文件连续改写时一次快照一个 git.exe(每分钟 180 → 60);③主窗口 `"focus": false` + single-instance 回调在隐藏启动下不唤起窗口——测试实例此前启动 0.5 秒后其不可见窗口即成前台窗口。同轮查清扫描版 PDF 关后留的内存是调试通道与浏览器可丢弃缓存,应用侧无可修(N4 两条观察结案);测试工具临时文件跑完自清(N6)。守卫 = pdf-suite `pdf_close_release_dom_roots` / `pdf_close_release_scan_bounded` + phase3 / pdf-suite `test_instances_never_foreground` + cargo 四条 + 基准 E 档门槛 110 | owner 2026-12-19「所有你留着的问题全部都要处理干净」「没用的全部都删掉」;全账 testing.md §4 「2026-12-19(夜)」条;教训 L73–L76 |
| 2026-12-17 | 0.8.41 | **三处小修(挂账清仓批 spec-028 B1–B3)**:信息卡按钮 `text-wrap: balance`(两行折匀,文案不动);Markdown 待办清单顶层回拉量与列表内边距同源于新变量 `--list-indent`(复选框列与正文左缘齐平,3px → 0);新 `services/fileSize.ts` 让三张信息卡共用一个大小格式(1 MB 以下 KB);check 0/0+vitest 205/205(+4)+phase3 218 PASS×2(+3)+acceptance-r3 8/8+recent 21/21;改前 / 改后同一份量测 3 红 → 3 绿;视觉终审见 testing.md §4 0.8.41 条 | owner 2026-12-17 对挂账清仓批方案回「按推荐来，开工」(三处都是此前汇报与视觉终审里记下的小瑕疵) |
| 2026-12-06 | 0.8.38 | **Markdown 待办清单排版(spec-026)**:0.7.23 起给 `.task-list-item label` 设的 `display:flex` 把整条待办项里的粗体/链接/文字段各挤成一栏(插件把整条内容包进同一个 label,带格式必中、纯文字正常)。修=纯样式悬挂缩进(复选框宽与缩进同源于 `--task-box`/`--task-gap`,结构上不会漂)+嵌套清单同偏移+已勾选项内链接随整条变淡;施工中修订:渲染器加 core 规则去掉复选框后的分隔空格(旧 flex 丢弃该空白节点,改行内后显形,首跑量测多出 3.8px);首轮视觉终审后并入两处既有对齐偏差(勾选标记脱离文档流——已勾选框此前低 1.5px,偏移按内边距边写、对勾停在原位;嵌套待办项文字对齐同级圆点——此前差 2px)。零新增 JS、零新增驻留。check 0/0+vitest 184/184+phase3 **201 PASS×3**(+13,含「旧规则注入必红」自检臂)+acceptance-r3 8/8+owner 真实文件在真实构建里核过+视觉终审三轮(末轮 PASS;中间一轮报出对勾偏移写错,已改);lessons L56/L57 | owner 截图提问(2026-12-06)「分析一下这个文档,在阅读器里显示的表格形式不对,是作者写法错了还是渲染的问题?」→答渲染问题、方案落纸面→拍「A 开工」 |
| 2026-12-05 | —(工具) | **发布脚本加源码闸**:`publish-experience.ps1` 在构建之前查 `git status --porcelain -- <构建输入>`(src/ src-tauri/ public/ index.html package.json pnpm-lock.yaml vite.config.ts svelte.config.js tsconfig.json),非空即拒发并点名文件;文档不查(账本在发布之后记);新开关 `-CheckOnly` 只跑闸不构建;通过时打印构建自哪个提交。自测:新增文件/改动未暂存/已暂存未提交三种均拒发,源码干净+文档脏放行,不带开关实跑=过闸→完整构建→停在既有同版本拒发(118s,owner 的 updates 目录 md5 前后一致),update-watch-suite 4/4 | owner 2026-12-05 拍「加」(0.7.18 滚动条修复只进工作区没进 git、两个月后回归,lessons L54);新坑 lessons L55 |
| 2026-12-05 | 0.8.37 | **项目页签等宽与标签条滚动(spec-025)**:项目页签 `flex: 0 1 160px` + 显式骨架下限 73px(由条上四个尺寸变量算出)+ 名字 `flex: 1` 占满剩余(省略号、git 状态图标自然靠右)+ 悬停 title=名称⏎路径;两条标签条 `scrollbar-width: none` + 新 `services/tabStripScroll.ts`(竖向滚轮转横向滚,不可滚/已到头不拦截;0.7.18 记在账上的三处样式从未入库,本轮恢复+常驻守卫,lessons L54);加号与 Update 不收缩。顺手修 gitStore `$state` 代理身份 bug(未激活项目页签启动后无 git 图标,lessons L52);`debugHook` 快照加每项目 git 状态;`aivlaunch.main_window_of` + 两个失效 e2e 脚本修复。check 0/0+vitest 183/183+phase3 **188 PASS×3**(+18)+recent 21+acceptance-r3 8+git-suite 33+update-watch 4+freeze PASS+视觉终审 8/8 PASS | owner 截图需求(2026-12-05,标签等宽/超长省略号/悬停显示完整名称)→拍板「页间宽度按 160px,其他的按你的推荐,开工吧」 |
| 2026-12-02 | 0.8.36 | **图片实际缩放比例与平滑缩放(spec-024)**:新增 `services/imageZoom.ts` 纯函数(D1–D5)+共享 `ImageStage` 挂 `ResizeObserver` 实时算 `fitScale`(卸载即断零常驻),离开 Fit 点 `+/-`/滚轮一律锚定当前实际比例按等比 `1.15` 增减(消除 ~50%→125% 暴跳与点 `−` 反涨);`ImageViewer`/`Lightbox` 加减号右侧常显 `.zoom-pct`(`tabular-nums` 不抖动)并修 `100%` 按钮仅在真 100% 时高亮;check 0/0+vitest 183/183(+6)+phase3 170 PASS×3(+3)+截图×4 视觉终审 4/4 PASS | owner 截图报障「实际 50% 多却只见 100%+点加号暴跳+步长过大」→方案确认「选项A,开工」 |
| 2026-11-15 | 0.8.29 | **MD 图片点击放大落地(spec-021)**:缩放模型从 ImageViewer 抽成**共享 ImageStage**(fit/actual+滚轮+拖动,ImageViewer 与新 Lightbox 同一模型,改一处两处同步——抽取式而非复制,重构行为由 phase3 既有守卫+新 actual-size 守卫钉死);Lightbox=App 根单槽暗面弹窗(新 token --lightbox-veil/surface/ink,两主题共用同一暗面=照片查看惯例);lightboxStore 两字段瞬态槽关即清零(零驻留);数据源=正文 img 已加载 data URL 零重读盘;文案全复用 viewer.* 词典零新键;全档 check 0/0+vitest 166/166(+3)+phase3 PASS×2(+6)+截图×5 视觉模型逐张 PASS | owner 需求(带截图)「点击图片后弹出一个图片窗口,在这个窗口里把图片放大来看」→方案呈报后「开工」 |
| 2026-10-26 | 0.8.14 | **界面语言切换落地(spec-016,V1.5 §199)**:Settings 加 Language(English 默认/简体中文),切换即时生效+持久化(locale 入 appState.settings,旧文件自愈 en);字典纯模块+响应薄层(D1/D2)、后端报错展示期映射+源锚点守卫(D3)、托盘菜单 set_tray_language 原地重建(D4)、--font-ui 补微软雅黑(D5);全档 check 0/0+vitest 106/106(+6)+cargo 132/132(+1)+phase3 PASS(+4 语言守卫)+git 33/33(**顺手修两枚测试基建雷**:git-suite 实例 C 用的夹具 10-24 迁入仓库后被父仓罩住失了"非 Git"身份→改 %TEMP% 现造;acceptance-r3 仍指 debug exe→切 release,0.8.9 pdf-suite 同款)+recent 21/21+pdf 27/27+r3 8/8;安装包重打(两语言一包) | owner 2026-10-26 指令"做一个中文版",对齐六默认后拍板"按方案开工" |
| 2026-10-26 | 0.8.13 | **正式安装版落地**:webviewInstallMode=**offlineInstaller**(离线大包 ~210MB,setup.exe 单文件拷走即装);CDP 端口门禁按渠道标识收口(D13 债清偿——`.exp`/debug 保留 9322,默认标识+release 永不设;merge_webview_args 纯函数+6 单测+正式版启动实证零监听);V1.5 §197 审计行 | owner 2026-10-26 拍板"离线大包"(webviewInstallMode 三选一,spec-011 收尾遗留) |
| 2026-11-08 | 0.8.24 | Markdown 数学公式+Mermaid 图渲染落地(spec-020):新依赖 katex 0.16.47/@vscode/markdown-it-katex 1.1.2/mermaid 12.3(mermaid 自带 katex 0.18 嵌套于其懒 chunk,主包 0.16.47 与插件共享单份);markdownRender 工厂外置 ensureMath 懒装(WeakSet 幂等)+mermaid fence 占位,MarkdownViewer 后处理懒拉引擎(**D15**);主包仅 +2.7KB;e2e 资源计数守卫踩两坑记 lessons L64(resource timing 250 条缓冲区/evaluate 忘传参) | owner「都加。你写一个带数学公式和画图的md样例,做一下验证」 |
| 2026-10-12 | 0.7.14 | **异地备份建线**(挂账清偿):remote `backup`=GitHub SSH(github_wzz 账号级钥匙),首推 main+核 0;备份规则八条落 §0(节奏/核账/force 语义/装不下红线/恢复/演练/第二平台预留/私有可见性=owner 确认项) | owner 指令(原计划 V1 后自建,提前委托) |
| 2026-10-12 | 0.7.14 | 视觉改版落地(spec-014,owner 拍板 A 克制专业/一步到位/亮色为主,布局不动):tokens 三档字阶+语义色统一(--danger 唯一错误红,--accent-soft 染色层)+暗色三面阶梯+Icon.svelte 内联 SVG 图标集(16 枚,替换全部 Unicode/emoji)+项目首字徽标 hash 色身份+文件类型图标族(路由同源)+两级标签正交(项目条 40px 底条/文件条 28px 顶线)+交互态 100ms 过渡;对比度 WCAG AA 全数值实测(含 2 处返修:亮面徽标字母压暗/Up-to-date chip 分主题);e2e 断言与字形解耦(徽章去括号+指示器 data-state);**D14** | owner"整个页面设计得特别土…调用 frontend-design 和 impeccable";评审 19/40 后拍板 |
| 2026-10-12 | 0.7.10–0.7.13 | T3 全量性能档跑通(A–I+Baseline 全过;idle 200MB 记账未达 150 目标,WebView2 基座占大头,非门);内容冻结大案修复:根因=ActiveViewer `$derived` 与 tabsState 失联跨项目蔓延 → 工作区按 rootPath keyed + projectTabs 返回 store 代理(**D12**);取证升级 0.7.11(data-rel 渲染标记/console 捕获/`__aiv.snapshot`);常开 CDP 9322 探查端口(**D13**);0.7.13 置顶图钉移行尾(层级对齐,owner 提案) | owner 报障"切页签内容不变"+活体直连指令;T3 预授权"开跑" |
| 2026-10-12 | 0.7.8/0.7.9 | 全面 code review 后修复批(spec-012,报告 44 条):同步命令 IO/进程清零(13 命令补转 async+updater exists() 前置门)、watcher 升 WatchState 代次(切换乱序自弃)、gitStore 单飞、PDF 三处取消语义(RenderTask cancel/搜索代次/scrollTimer+lastScrollTop 兜底)、open_with_default_app 可执行拒绝表(msi 豁免 §126)、CSP 补 base-uri/form-action 'none'、md5→RustCrypto md-5;0.7.9 返修=右键动作后树高亮保持(L41)。硬规则未变(0.7.6 已立),本批=全量执行;L29 警示重申:GUI 二进制只认 tauri CLI 产物 | owner"开工,完成spec012";InTest 报障返修 0.7.9 |
| 2026-10-11 | 0.7.6 | Phase 10 体检落地(spec-011):审计 20 项(九泄漏+十一风险)逐项留证;修三缺口+两主线程隐患——git show 补 §70 旗标、cmd /K raw_arg 双引号防注入(D11)、opener 授权收紧到 open_url http/https(D10)、git_diff/git_commit_detail+四读通道全转 async;发版三决定拍板(NSIS/不签/关更新,Q1 归档);硬规则新增"外部进程/大文件命令一律 async"+"渲染层插件授权最小化"+"产生补丁的 git 调用必带双旗标" | owner"开工"(Phase 10 A2 对齐) |
| 2026-10-02 | — | 基建落地:体验版客户端与更新机制(SPEC-INFRA-001)——owner 客户端独立 identifier/目录/数据,开发构建永不触碰;交付=scripts/publish-experience.ps1+客户端内 Update 按钮(md5 判定+rename 自替换);诊断面板加 Channel/Build 时间 | owner 立规("根治开发/体验共用 exe") |
| 2026-10-01 | — | Phase 5 落地:PDF.js Spike→完整查看器(specs/spec-005);pdfjs-dist 6.3 **legacy build**(modern 在 WebView2 143 缺 upsert 提案 API,lessons L14)+Vite worker+字节通道 read_binary_file(ArrayBuffer);CSP 加 worker-src 'self' blob:;虚拟化+切离释放+pdfState 持久化;§98 Benchmark 四场景落 testing.md §2e | owner 指令(§179) |
| 2026-10-01 | — | Phase 4 落地:Session & Settings(specs/spec-004)——AppState.version=1+防抖 800ms 原子写盘+迁移骨架+会话恢复(懒读内容);showSystemFolders 全局化(§22 对齐)、sidebarMode/Width 入 ProjectSession(§17);contentCache 改 SvelteMap(lessons L13);测试态闸门 AIV_STATE_FILE | owner 指令(§178) |
| 2026-10-01 | — | Phase 3 落地:File Tabs+五查看器+五快捷键真行为(specs/spec-003);新依赖 markdown-it/CodeMirror 6/opener/base64;测试模式 AIV_HIDDEN/AIV_TEST_PROJECT(零前台,testing.md §1) | owner 指令(§177) |
| 2026-10-01 | — | Phase 2 落地:specs/ 体系(根目录,spec-NNN)+ docs/workflow.md 状态机 + 文件树/收藏/文件识别(specs/spec-002);新依赖 encoding_rs、vitest;文件树默认 UI 偏好 Name+Folders First(§17 未定,取 VS Code 惯例) | owner 指令(§176) |
| 2026-10-01 | — | Phase 1 落地:Tauri 2.12 + Svelte 5.57 纯 Vite 工程建立(剥掉模板 SvelteKit);WebView2 浏览器加速键改 COM 禁用(Tauri 2 无配置项);Phase 1 Baseline 落 testing.md | owner 指令(§192) |
| 2026-10-01 | — | 建仓:V1.5 FINAL 定稿入库,按 AI-Project-Guide 阶段 0 建立基础文档;D1–D9 从 V1.5 提炼落表 | owner 指令 |
