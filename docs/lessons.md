# lessons —— 踩坑全集(只增不删;L 编号被别处引用,不重编不搬家)

> ✅ **重号已清(2026-12-17,挂账清仓批 spec-028 A4)**:文末「e2e 里用 performance 资源计数…」「关机屏上的 git.exe…」「同串双写…」三条 2026-11 曾误编成 L31–L33(与 2026-10 的三条旧 L31–L33 重号),现改为 **L64–L66**(条目位置不动,仍排在 L51 与 L52 之间;全文引用已同步)。**L31–L33 此后只指 2026-10 的三条**。高频坑速查=`docs/lessons-quickref.md`(只放指针,AGENTS.md 开机三步会扫)。

> 一条合格的 lesson = **症状(真实报错字眼)+ 一句话根因 + 修法 + 判据**,不是叙事。
> 记的时机:踩坑**当天**,独立 commit。高频坑(被坑 ≥2 次或一次代价大)→
> 同步进 lessons-quickref(那边只放指针)。

## 条目格式

### L1:npmjs 直连不通,`pnpm create`/`pnpm dlx` 不吃 `--registry` 参数

- **症状**:`ERR_PNPM_META_FETCH_FAIL ... registry.npmjs.org: fetch failed`,`--registry` 传入仍打 npmjs。
- **根因**:`pnpm create`(dlx)独立解析 registry,不读命令行 `--registry`;该机器网络到 npmjs 不通(npmmirror 通)。
- **修法**:仓库级 `.npmrc` 写 `registry=https://registry.npmmirror.com`(已入库);一次性场景用环境变量 `npm_config_registry=...`。
- **判据**:凡 pnpm 系命令报 ENOTFOUND/registry.npmjs.org → 先查 `.npmrc`,别反复重试。
- **出处**:Phase 1 脚手架,2026-10-01。

### L2:无 BOM 的 UTF-8 .ps1 含中文 → PowerShell 5.1 按 GBK 误读,报"意外的属性 DllImport"式解析错

- **症状**:脚本含中文字符串(如 `'选择文件夹'`)时,heredoc/字符串解析错乱,报错位置与真实问题无关。
- **根因**:PS5.1 对无 BOM 文件按系统代码页(GBK)解码,多字节字符吞掉换行/引号。
- **修法**:ps1 文件加 UTF-8 BOM(`printf '\xef\xbb\xbf' > f && cat body >> f`),或干脆不含中文。
- **判据**:ps1 报解析错误且位置离谱 → 先查文件里有没有非 ASCII + 是否带 BOM。
- **出处**:Phase 1 UI 自动化脚本,2026-10-01。

### L3:向"当前前台窗口"盲发 SendKeys,按键落进宿主终端(高危)

- **症状**:自动化发 Ctrl+W/Ctrl+F,目标应用无反应,组合键实际发到了前台的应用(本例差点打给宿主 AI 客户端)。
- **根因**:SendKeys 只发给当前焦点窗口;SetForegroundWindow 受 Windows 前台锁限制经常失败。
- **修法**:发键前必须 `GetForegroundWindow() == 目标` 校验,不等于就 SKIP;更稳的路线是 CDP 注入,完全不依赖前台。
- **判据**:任何 SendKeys/SendInput 自动化,先问"键若没到目标会打到谁"。
- **出处**:Phase 1 快捷键验证,2026-10-01。

### L4:WebView2 后台窗口 timer 被 intensive throttling → toast 不消失、PrintWindow 帧冻结,极易误判为渲染 bug

- **症状**:四张间隔数秒的截图 md5 完全相同,toast 常驻不消失。
- **根因**:窗口被遮挡/后台时 Chromium 对页面定时器节流至分钟级,4s 的 toast 超时永远不触发;窗口不重绘,PrintWindow 抓的是 DWM 缓存帧。
- **修法**:验证 UI 动效前先把窗口前台化/恢复;判断"页面 reload 没有"别依赖 toast 消失。
- **判据**:截图帧不变 + 有 pending setTimeout → 先怀疑后台节流,不是渲染。
- **出处**:Phase 1 快捷键验证,2026-10-01。

### L5:Tauri 2 没有 `browserAcceleratorKeys` 窗口配置字段(那是 1.x 的)

- **症状**:`tauri-build` 报 `unknown field 'browserAcceleratorKeys', expected one of 'label', ...`。
- **根因**:Tauri 2 的 WindowConfig 删了该字段,WebView2 的 AreBrowserAcceleratorKeysEnabled 只能编程设置。
- **修法**:Rust 侧 `window.with_webview` + webview2-com `ICoreWebView2Settings3::SetAreBrowserAcceleratorKeysEnabled(false)`(版本对齐 wry 的 webview2-com/windows-core,见 src-tauri/Cargo.toml);已在 src-tauri/src/lib.rs 落地。
- **判据**:V1.5 §147 的加速键冲突需求,查配置找不到字段时走 COM,别找不存在的 conf 键。
- **出处**:Phase 1 编译失败一次,2026-10-01。

### L6:Get-Process 的 MainWindowHandle 可能指向 single-instance 插件的辅助窗口,不是真主窗口

- **症状**:按 MainWindowHandle 拿到的窗口 rect 只有 14×14(最小化虚矩形),截图/点击全打偏。
- **根因**:进程持有多个顶层窗口(`com.aiprojectviewer.app-siw` 辅助窗 + 真主窗),MainWindowHandle 选中哪一个不确定。
- **修法**:EnumWindows 按**标题**精确匹配 'AI Project Viewer' 拿真主窗口;最小化先 ShowWindow(SW_RESTORE) 再量 rect。
- **判据**:窗口 rect 出现 14×14/负值 → 句柄选错了或最小化,先诊断再操作。
- **出处**:Phase 1 UI 自动化,2026-10-01。

### L7:原生 Folder Picker/MessageBox 的自动化:UIA 顶层枚举看不见 owned 对话框、控件 ControlType 全是 Pane

- **症状**:#32770 顶层枚举找不到对话框;找到后按 ControlType.Edit/Button 找不到控件。
- **根因**:对话框是主窗口的 **owned popup**,要用 `GetLastActivePopup(主窗口)` 拿;该对话框 UIA 里所有控件 ControlType 都报 Pane,只有 ClassName(Edit/Button)可靠;后台窗口的 ValuePattern.SetValue 会超时,要用 WM_SETTEXT/BM_CLICK。
- **修法**:组合拳(全部无需前台):GetLastActivePopup → 按 ClassName 定位 → WM_SETTEXT 填路径 → BM_CLICK 确认;确认按钮名带助记符"是(Y)",用 StartsWith 匹配。补充两种弹窗控件形态:文件夹选择器按钮 ClassName='Button';Tauri 消息框(ask)按钮 ClassName='CCPushButton'(不支持 UIA InvokePattern,BM_CLICK 有效);Tauri 消息框要按顶层标题('Remove Project'/'Open Folder')枚举,GetLastActivePopup 可能拿不到。WM_SETTEXT 后必须读回验证——对话框初始化期间会把编辑框重置,曾导致选错目录。脚本:testing.md §1 的 aiv-picker.ps1 / aiv-confirm.ps1。
- **判据**:驱动 Tauri 原生对话框,直接上这一套,别走 UIA 标准模式。
- **补记(2026-10-02)**:消息框(ask)已随插件升级为 **TaskDialog**——按钮是内绘的,**没有子 HWND,BM_CLICK/UIA 全失效**(窗口找得到、子控件枚举为空);自动化场景一律走 `test_mode_active` 分支跳过原生确认(AIV_TEST_PROJECT 家族),真机交互留给 owner 复验。
- **出处**:Phase 1 Add/Remove 自动化,2026-10-01。

### L8:WebView2 调试端口参数只在干净启动时生效,残留进程会让端口静默打不开

- **症状**:`WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--remote-debugging-port=9222"` 启动,进程活着但 9222 不监听,CDP/Playwright 连接 ECONNREFUSED。
- **根因**:上次退出的 msedgewebview2 残留进程占着 WebView2 user data 目录,新进程初始化 WebView2 环境时拿不到干净状态,浏览器参数未生效(无任何报错)。
- **修法**:启动前先清残留:`Get-CimInstance Win32_Process -Filter "Name='msedgewebview2.exe'" | Where-Object { $_.CommandLine -match 'aiprojectviewer' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }`,再带环境变量启动,用 `netstat -ano | findstr 9222` 确认后才跑测试。
- **判据**:CDP 连不上但应用进程在 → 先查残留 msedgewebview2,再怀疑别的。
- **出处**:Phase 1 Playwright 接入验证,2026-10-01。

### L9:建新文档/目录结构前不查指南,自创一套被返工

- **症状**:owner 要求"每段开发写 Spec",agent 没查 AI-Project-Guide 就自创 `docs/specs/phase-N-*.md`;owner 指出应有 spec-NNN 编号、INDEX 台账、workflow 状态机、specs 在仓库根目录——四点全是指南里已有的明文。
- **根因**:指南在手边(Desktop,后入库 docs/AI-Project-Guide/)但只按需读单篇(挂 /wrap 时读过 05);立新结构这种"体系级"动作没先开 00-doc-map.md 总表和 templates/ 对号,凭自己理解发明。
- **修法**:凡要建任何新文档/目录/编号体系,先开【docs/AI-Project-Guide/00-doc-map.md】+【templates/】对号入座;指南有的照抄或明记"为什么不照"(差异写进本项目对应文档,如 docs/workflow.md §五),不许静默自创。
- **判据**:动手建结构前自问"指南里是不是已经有这套?"——没查过就不许建。
- **出处**:specs 体系返工重排,2026-10-01。

### L10:CDP 合成 DragEvent 测不出原生拖拽;Tauri Windows 默认 dragDropEnabled 劫持 HTML5 DnD

- **症状**:树置顶项拖拽换序,CDP `dispatchEvent(new DragEvent(...))` 测试全绿;owner 真鼠标拖拽完全无效。
- **根因**:两层。① 合成事件绕过浏览器原生拖拽发起机制,只走 handler,测不出"拖拽根本起不来";② Tauri 在 Windows 上窗口默认 `dragDropEnabled:true`,OS 级拖放处理拦截 WebView 内部 HTML5 DnD,原生 dragstart 永不触发。
- **修法**:`tauri.conf.json` 窗口加 `"dragDropEnabled": false`(V1 无"从资源管理器拖文件进应用"需求,关闭无副作用);拖拽类交互必须用**真实输入**验证——PS `mouse_event`(LEFTDOWN→分步 MOVE→LEFTUP),窗口用 Chrome_RenderWidgetHostHWND 子窗口定位视口原点,前台锁用"先 keybd_event Alt 再 SetForegroundWindow"绕过。
- **判据**:凡 HTML5 DnD,合成事件测试只能证明 handler 逻辑;发布前必须过一次真输入。CDP 连不上/前台锁见 L8/L3。
- **出处**:Phase 2 owner 验收反馈"pin 之间无法拖拽",2026-10-01。脚本:`%TEMP%iv-drag.ps1`(已废弃,见补记)。
- **补记(同日二轮)**:① **dragenter 也必须 preventDefault**,否则 WebView2 里 drop 事件根本不触发(dragover 拦了也没用;实测 enter:7→drop:1)——行与面板的接受逻辑要同时挂 dragenter+dragover;② 拖拽落点语义补全:行上/下半=插前/插后,置顶区上方空白(路径框一带)= 插到最顶,否则"甩到顶"落进死区;文件页签同族同修(拖不到最右,2026-10-01 三次反馈)——**凡拖拽排序,永远带 before/after 双语义**,只有 before 的实现必然够不着末位;且**容器空白带必须显式接落点**(页签条末尾空白、路径框一带皆死区,要给语义:条末空白=追加末位)——自动化要复现"人手甩过头的落点",精确落元件中心的测试测不出死区;③ **测试脚本禁止抢 owner 前台**(SetForegroundWindow/Alt 技巧/SW_RESTORE 全部禁止——owner 明确抱怨被打断);拖拽验证改用 **Playwright connect_over_cdp(pywork)**,输入走 CDP 管道零前台,窗口用 SW_SHOWMINNOACTIVE 起最小化不激活。脚本:`%TEMP%iv-p2-drag-test.py`。

### L11:隐藏窗口测 GUI:窗口 show 闪现与可信输入两层坑

- **症状**:owner 两次抱怨测试打扰——①应用启动瞬间窗口弹出再被最小化;②旧法(启动后 SW_SHOWMINNOACTIVE)仍有闪现。
- **根因**:①调试期间反复重启应用,每次正常启动都置前;②最小化是"显示后再收",第一帧仍上桌面;③根治后发现新坑:从未 show 过的 WebView2 窗口收不到 CDP 可信键盘输入(Input 层),Playwright keyboard 全失效。
- **修法**:tauri.conf `visible:false`+应用启动显式 show;测试态 `AIV_HIDDEN=1` 跳过 show(窗口永不出现),`AIV_TEST_PROJECT` 自动加项目(免原生选择框,它也会上桌面);键盘测 dispatcher 用 DOM 合成 keydown(物理链路 Phase 1 已验)。Playwright evaluate 只传**一个**参数对象——按位置收多参全 undefined,曾让全部合成按键静默失效。
- **判据**:GUI 测试标准启动式见 testing.md §1;凡"测过但用户说没反应",先查输入到底走的哪一层。
- **出处**:Phase 3 自测,2026-10-01。

### L12:菜单"点了没反应"两连坑:卸载后读 prop 抛异常;图片被文本二进制判定拦截

- **症状 A**:页签右键菜单的"View Source/Close Tab"点了毫无反应,同菜单"Keep Tab Open"却正常。
- **根因 A**:菜单 act() 先 onclose()(卸载菜单组件)再执行动作闭包;Svelte 5 组件卸载后闭包再读其 prop(如 tab.markdownMode)直接抛异常,**把整个 handler 吞掉**——无报错无效果。Keep Open 恰好不读需要响应性的字段所以幸存。诊断法:在 handler 两端埋 window 标记,一段有一段无=中间抛了。
- **修法 A**:**动作先执行、后 onclose()**;或进 handler 先快照字段值。凡"先关弹层再做事实体"的写法都要过这条自检。**补记(2026-10-02)**:树右键菜单的 "Open with Default App" 是同族漏网——当时只修了页签右键菜单,树菜单的 `onclose()` 先执行再读 `name` prop,handler 被吞、点了毫无反应(owner 报障"不管什么文件都没反应")。判据升级:**L12 修复要按"菜单族"扫一遍,不是修单个菜单**。
- **症状 B**:PNG/JPG/GIF 全部显示"Binary file",SVG 正常。
- **根因 B**:图片字节天然含 NULL,文本检测流水线判为二进制;而开文件流程先查二进制再查图片扩展名,图片永远进不了查看器。
- **修法 B**:路由顺序=超大守卫→图片扩展名(媒体通道)→二进制→文本。判据:**二进制判定只对文本通道有意义**,按扩展名的专用通道要放在它前面。
- **出处**:Phase 3 owner 十项验收反馈,2026-10-01。

### L13:Svelte 5 `$state(new Map())` 没有响应性——深代理只包 plain object/array

- **症状**:会话恢复后页签永久卡 "Loading…"。控制台证明内容已读到、`cache.set` 已执行(钩子函数读同一 Map 返回有值),但 `$derived` 读它恒为旧值 null。更迷惑的是**正常开文件路径一切正常**——因为 openFile 先 set 缓存、后写 activeFileRelativePath,是后一个**对象字段写**顺带触发了 derived 重算,掩盖了 Map 本身不响应。
- **根因**:Svelte 5(5.57 实证)`$state` 深代理在 proxy.js 里只处理 `Object.prototype`/`Array.prototype` 两种原型,**Map/Set 原样返回、零追踪**;`Map.get` 不收集依赖、`Map.set` 不触发失效。
- **修法**:换官方响应式容器 `import { SvelteMap } from "svelte/reactivity"`(API 兼容,零迁移);**判据:凡容器要参与 UI 反应链,一律 SvelteMap/SvelteSet,`$state(new Map())` 等于普通变量**。
- **验证**:tabsStore 换 SvelteMap 后,持久化回归 24/24、Phase 3 回归 17/17 全绿。
- **出处**:Phase 4 会话恢复(spec-004),2026-10-01。

### L14:pdfjs-dist 6 对原生 Map 调 `getOrInsertComputed`——新引擎环境必须用 legacy build

- **症状**:PDF 首页渲染全部抛 `TypeError: this[#t].getOrInsertComputed is not a function`,栈指向 pdfjs 内部 `getOptionalContentConfig`/`#methodPromises`;worker 正常、getDocument 正常,只有 render 炸。
- **根因**:pdfjs 6 的代码对普通 `new Map()` 实例到处调用 `.getOrInsertComputed(...)`——依赖**极新的 upsert 提案 API**(Map.prototype.getOrInsertComputed);WebView2 Runtime 143(Chromium 当前稳定)未实现。Svelte 深代理惹的错(`this[#t]` 私有字段撞 Proxy)是**同症状的第一层误诊**——把 pdfjs 对象移出 $state 后错误依旧,才暴露真根因。
- **修法**:import 一律用 `pdfjs-dist/legacy/build/pdf.mjs` + `legacy/build/pdf.worker.min.mjs?worker`(legacy 自带 polyfill);**判据:WebView/Node 环境跑 pdfjs 6 报 `#t`/`getOrInsertComputed` 类 TypeError → 先换 legacy build,再怀疑别的**。附带两条 Svelte 5 连坐坑(同日):①外部库大对象(pdfjs doc/task)**绝不进 `$state`**——深代理穿透私有字段必炸;②`$effect` 里条件早退会**漏收集依赖**(refit effect 首跑 `if (!doc) return` 把 baseW 挡在依赖外,之后永不触发)——**响应式就绪信号要放进条件本身**(如 `if (!baseW) return`),别拿非响应变量当门卫。
- **验证**:legacy build + 上述修正后 PDF 回归 19/19(渲染/工具栏/虚拟化/释放/恢复/搜索)。
- **出处**:Phase 5 PDF spike(spec-005),2026-10-01。

### L15:pdfjs `loadingTask.destroy()` 无条件杀 worker——共享 workerPort 会连环哑炮

- **症状**:先开 PDF A 再开 PDF B,一切正常;切回/关闭 A 后,B 永久停在 Loading(0 个 canvas、无任何报错);引擎未被我们 terminate(日志证明)。
- **根因**:pdfjs(v6 实证)`PDFDocumentLoadingTask.destroy()` 末尾 **无条件** `this._worker?.destroy()`——包括 `GlobalWorkerOptions.workerPort` 指定的共享 worker;第一个被销毁的文档把共享引擎带走,后续文档的请求发进死线程,Promise 永挂、无异常无超时。
- **修法**:**每个文档一个 worker**(加载文档前 `GlobalWorkerOptions.workerPort = new WorkerCtor()`),destroy 只回收自己的线程,生命周期自洽;另在"最后一个 pdf 页签关闭"时 terminate worker+丢弃库引用(owner 2026-10-02 要求的"关页签=引擎归零")。**判据:凡 pdfjs 多文档场景,别共享 workerPort;destroy 的清理范围要按"它拥有什么"核对,不是按"我希望它做什么"**。
- **验证**:per-document worker 后 PDF 回归 19/19、修复回归 6/6(含关最后页签 worker 线程归零、重开重载)。
- **出处**:Phase 5 owner 验收轮(spec-005),2026-10-02。

### L16:opener 权限≠opener scope——capability 里放行了,插件白名单仍全拒

- **症状**:右键 "Open with Default App" 对一切文件弹 `Cannot open: Not allowed to open path C:\...`(owner 报障 txt/pdf 全一样);之前自动化只断言过"无关联扩展会报错 toast"——把"动作执行了"当成"功能通了",验证盲区。
- **根因**:Tauri 2 plugin-opener 有两层门:capability 权限条目(`opener:allow-open-path`)**和插件自身的 scope 白名单**——后者默认为空,任何路径都 "Not allowed"。两层都过才真开。
- **修法**:capabilities 里用对象形式带 scope:`{"identifier":"opener:allow-open-path","allow":[{"path":"**"}]}`;URL 同理收紧 `https://**`/`http://**`。**判据:凡 Tauri 插件"权限配了还是 Not allowed"→ 查第二层 scope;凡外联功能,验证必须到"真程序真弹出"层**(本次实证:右键 txt → 记事本弹出并打开文件 → 自动关闭)。path:`**` 的安全边界靠调用点自律(只拼树内相对路径),已在调用处注释。
- **出处**:Phase 5 owner 验收二轮,2026-10-02。

### L17:CDP 合成鼠标 ≠ 真实鼠标的文本选择——交互类验证必须过真实输入层

- **症状**:PDF 划词两轮修复,合成(CDP mouse)回归全绿,owner 真机"点一下选半页"。同代码同页面:Chrome/新版 Chromium 完美,WebView2(140)蔓延——**WebView2 的原生选择实现路径与合成事件路径行为不同**(对 absolute+transform 透明文本层)。
- **根因**:验证层失真。合成事件不触发浏览器原生选择算法的完整路径(且 AIV_HIDDEN 隐藏窗口的 dpr=1,owner 屏 1.25,双重失真)。
- **修法**:验证体系 v2(testing.md §4):合成层只测逻辑;**布局/几何断言过 dpr override(1.25);选择/拖拽/命中类交付前过真实输入层(Win32 SetCursorPos+mouse_event,屏幕坐标=ClientToScreen 原点+CSS×dpr)**;疑上游问题用官方对照页并排。**判据:凡"我验证通过但 owner 说不行"的交互类问题,先怀疑验证层失真,不要先改代码。**
- **出处**:Phase 5 PDF 划词两轮返工,owner 质疑"你现在到底是怎么验证的",2026-10-09。

### L18:真实输入层的两个陷阱——DPI 虚拟化坐标错 1.25 倍 + 前台被抢的"假死"

- **症状**(L17 后续,升级 WebView2 143→155 验证期):①同 app 同手势,一轮测出"蔓选 461/569 字符 5-6 行",下一轮同手势又干净,结果漂移;②一轮里前几个手势正常、后面**全部选 0 字符且 selectionchange=0**。
- **根因(两个独立陷阱)**:①**DPI 虚拟化**:测试进程(python/ctypes)与 app 的 DPI 感知上下文不同,`GetClientRect`/`ClientToScreen` 拿到的是**虚拟化坐标**,"CSS×dpr"公式把它当物理坐标用,落点整体偏 1.25 倍——偏进 PDF 行间隙时 Chromium 按整行粒度选择,看起来像"蔓选 bug";②**前台被抢**:owner 点回聊天窗口后,真实鼠标(mousedown)全打到前台窗口,目标页一个事件都收不到(特征:`selectionchange=0`),像"功能突然全死"。
- **修法**:真实输入层坐标**自校准,不猜 dpr**——`比例=客户区宽(虚拟)/innerWidth(CSS)`,每页现算,`屏幕=客户区原点+CSS×比例`;**每个手势前查 `GetForegroundWindow`**,不是目标窗口就真实点击自家标题栏带回前台(等效用户行为;SetForegroundWindow 仍是禁用的抢前台手段)。**判据:真实输入测试结果漂移/忽好忽坏 → 先查坐标自校准比例与前台归属,再怀疑被测代码。**
- **附带**(同日):WebView2 Evergreen **per-machine 更新必须管理员权限**——引导器/winget 静默装都报 `0x80040828 已为系统安装`(不弹 UAC 直接放弃);离线包 `Start-Process -Verb RunAs /silent /install` 才真更新。本机 EdgeUpdate 自动更新停摆(Edge 停在 140),内核问题先手动升级运行时再说。
- **验证**:修正后官方对照页与 app 同电池 8 手势逐项打平全绿(testing.md §4)。
- **出处**:owner 拍板 A(升级 Runtime)当天的升级+复验,2026-10-09。

### L19:移植官方 css 别信"源顺序",scoped 选择器会翻转特异性;选区焦点跟"user-select 的祖先链"走

- **症状**(升级 155 后 owner 二轮报障):①选行时页面左上角亮出色块;②拖选进入空白=整页蔓选。修①补 `br::selection{background:transparent}`(pdf.js 行间 br 静态流全叠层左上角,官方本来就有这条);修②页面空白 `user-select:none`+span 自带 text+官方 endOfContent 盾片。
- **根因(移植坑)**:官方 css 里"endOfContent 压在 span 之下"靠**等特异性+源顺序**;搬进 Svelte scoped + `:global()` 后 span 规则(`.pdf-text-layer > :not(.markedContent)`)比特异性质反超,盾片 z-index 变 1 盖住一切命中,**选择 0 字符死在锚点**。**判据:移植第三方 css 后交互变死,先查选择器特异性是否等价,再查 z-index 实算值(elementFromPoint+computedStyle 一测便知)。**
- **选区机理(记档)**:拖选中指针落在不可选元素上时,Chromium 找**最近可选祖先**当焦点——容器可选就整页蔓选;容器不可选+span 可选,焦点弹回最近文本(=官方结构)。另:拖选出窗口边界会触发**选区自动滚动**,测试落点必须限窗口内;pdfjs 的 span 无类名,`focus.parentElement.className=='pdf-text-layer'` 很可能是 span 而非容器,**诊断以矩形几何为准别以类名为准**。
- **验证**:行内→边距拖=单行单矩形;8 手势电池/r3 8/8/PDF 19/19 全绿;v12 已发布。
- **出处**:owner 155 后复验二轮报障,2026-10-09。

### L20:无字列的选区延伸跳文档起点;JS 纠正要打帧循环;驱动必须有单例+自毁

- **症状**:最大化窗口划到行尾继续右移出文字区→当前行往上全部蔓选;行首稍左选不中。官方 pdf.js oracle 复现同样行为(非移植错)。
- **根因**:pdf.js span 无行盒,文字侧空白列无选择 quad;Chromium 拖选延伸在无字列把焦点落到文档起点。行首起选失败=垫内无文字节点不肯起锚。
- **修法三层**:20px 命中垫(绘制不动)+mousedown 手动锚定(caretRangeFromPoint)+**rAF 帧循环钳制**。**判据①:原生选择更新晚于 pointermove,一次性 setBaseAndExtent 会被覆盖,必须帧循环重申,松手后终审一次。②凡"每手势注册的窗口监听/循环",必带单例击杀(新手势先杀旧)+超时自毁+pointercancel——本次残留循环用下一手势的指针续写旧锚点选区(146c=旧行锚×新指针位置,数字对账定位)。**
- **零打扰测试**(owner 立规):AIV_HIDDEN+窗口移屏幕外(保持渲染;最小化窗口 caretRangeFromPoint 读到过期布局,屏幕外才准)+CDP 合成输入+Emulation 宽度模拟。**合成盲区**:拖选中合成 pointermove 被吞,垫内起选合成驱动不了——此类路径留给 owner 亲手复验,别硬凑合成断言。
- **出处**:owner 三轮报障+"不要抢我鼠标"立规,2026-10-09。

### L21:选区驱动的锚点必须按下即钉死;"半接管"必然被原生拉扯成怪态

- **症状**(v13 复验):按住划选后鼠标在空白区上下移动,原选区消失、之外的字符全被选上(反选状)。
- **根因**:v13 驱动对原生起手的手势**每帧动态读 `sel.anchorNode` 当基准**——原生在无字列会把锚点本身拖到文档边缘,被污染的基准经钳制循环放大成大范围选区;两写入方(原生+钳制)拉扯的终态不可预期。**判据:凡与浏览器原生行为"共管"同一状态且双方都会写,基准必须一次性钉死、己方全程独占写权;每帧重读共享状态=把对方的污染当输入。**
- **修法(v14 终版)**:mousedown 用 caretRangeFromPoint 钉死锚点(行首垫内按下同样适用);rAF 每帧把终点钳到指针**最近的文本行**(行集合=全部已渲染页,跨页可用);双击/三击/shift/键盘保持原生(detail≥2/shiftKey 放行)。单例+自毁沿用(L20)。
- **测试技法**:页面内派发非可信 mousedown/PointerEvent 可完整驱动纯 DOM 监听逻辑,绕开"可信合成输入在 JS 写选区后 move 被吞"的盲区——**自驱逻辑用非可信事件测,原生路径用可信输入测,分开下药**。
- **出处**:owner v13 复验四轮报障,2026-10-09。

### L22:同路径 exe 静默换图标后,桌面/任务栏不重画——三层验证定位缓存层;发图标资产必附"重启资源管理器"提示

- **症状**(0.5.0 换图标复验):owner 报"桌面图标、任务栏图标没变,托盘里的变了"。快捷方式 IconLocation=`,0`(跟随目标程序)本身没指错,目标 exe 也确已更新(md5 与 updates 一致)。
- **根因**:rename 自替换是静默换文件,①壳图标缓存按"路径+索引"存,不主动重抽;②**即便解析层已是新图,Explorer 桌面/任务栏已绘制的画面也不重画**——实测 SHChangeNotify(ASSOCCHANGED) 广播对这台 Win11 无效,唯一可靠手段=重启 explorer+清 `%LOCALAPPDATA%\Microsoft\Windows\Explorer\iconcache_*.db`。
- **判据/修法(分层验证,哪层坏修哪层)**:V1 `ExtractAssociatedIcon` 抽 exe 内嵌图标比色=证"新图进文件没";V2 `SHGetFileInfo(SHGFI_ICON)` 探针比色=证"解析层新不新";V3 全屏截屏+视觉复核=证"画出来了没"。三层对应修法:换文件/等缓存/重启 explorer。**凡发布含图标资产变更,update note 必写"重启资源管理器"提示(本次已写,owner 有预期)。**
- **判定不做**:updater 换完文件后自动发 SHChangeNotify 刷新——此机实测广播无效,唯一有效手段(重启 explorer)不宜由应用代杀系统进程;换图标事件频率≈项目周期一两次,note 提示已覆盖。重评条件:图标类资产转为频繁发版。
- **出处**:owner 0.5.0 复验报障,2026-10-10。

### L23:几何/挂载类改动回归必须含"resize→跨类型切换";发布版本号一个需求段只发一次;未复现的偶发卡死装观察哨而非硬修

- **症状**(owner 2026-10-10 13:37 报障):另一会话发完 0.5.0(缩进线+PDF ResizeObserver 重构)后,"最大化之后切换窗口,别的文件内容都显示不出来",截图内容区连 Loading 都没有;状态文件停在报障前 2 分钟再没刷盘。
- **排查过程(方法论留档)**:①合成复现×3(Emulation 视口/恢复路径+真实拉宽/最小化恢复)全不现;②中性复读截图纠偏——先前视觉分析被我提示词里的文件名带偏,真实页签=README/ARCHITECTURE/pyproject(先证词后假设的反面教材);③owner 亲手复现+CDP 全程监测:零 console 零 pageerror,跨类型切换全正常 → **未复现,判定为疑似更新重启首会话的偶发**。
- **判据①**:凡动窗口几何/组件挂载生命周期(ResizeObserver/IntersectionObserver/页签切换路径),回归必须含"视口拉宽后跨类型(md↔code↔pdf)来回切换仍渲染"用例——单一查看器内验证(48004 只测了 PDF 自身贴合)看不见跨组件交互。已入 phase3-suite(`resize_then_cross_type_switch`)。
- **判据②**:**发版纪律**——版本号在发布脚本里从 tauri.conf 读,动代码的会话若不自己升版本就会踩别人的段号(48004 提交写 0.4.2、实际发布却打了 0.5.0=图标段的号)。规矩:**每个会话发版前先核三处版本号是不是自己的段**。
- **判据③**:偶发且不可复现的卡死,**先装全局错误哨(window error/unhandledrejection→console.error)留观,不硬修不猜**——修一个复现不了的 bug 等于对着影子开枪;哨已入 main.ts,再犯必留名。
- **出处**:owner 报障"最大化后切换内容空白,验证环节为什么没拦住",2026-10-10。

### L24:验收断言必须直接对着 owner 原话写,不能拿"修法自己的副产品"当判据;UI 统一类改动必须跨查看器比几何

- **症状**(0.6.0 复验打回):①owner"右侧空白还是很明显"——0.6.0 的修法是"860px 列居中",断言写的是"左右对称";对称 ≠ 没有空白,235px×2 的空带照样刺眼。②"操作栏高度不一致"——交付只断言了"工具栏存在",没量过 MD 与代码/JSON 的工具栏是不是同 y 同高(旧 .code-host/.host 的 8px 垫高把它们压低了)。
- **判据①**:把 owner 原话翻译成可判定断言时,断言对象是**他的不满本身**("文本块宽度≥文本区-80"),不是**我选的修法的属性**("居中了")——修法自证等于没验。判据翻译这一步过不了,后面全绿都是假绿灯。
- **判据②**:凡"统一/一致"类 UI 需求,断言必须是**跨组件几何对比**(同 y、同高、同缩进),单一组件的"存在性断言"看不见不一致。
- **修法**:0.6.1——MD 阅读列上限删除(铺满);三处 8px 垫高删除;断言 `md_text_fills_area` + `toolbar_aligned_md_vs_code`(phase3 26/26)。
- **版本规则修订(owner 同轮立规)**:固定 0.6.x 递增不跳段,记入 SPEC-INFRA-003 D7。
- **出处**:owner 二轮复验"为什么验证不到?给我反思",2026-10-10 15:10。

### L25:外部程序"真弹出"验证标准再立功(真机轮抓住探测 bug);单实例应用验证看标题不看新窗口;绝无验证过焦点前发全局按键

- **判据①(真机轮不可省)**:外部移交类功能(开程序/开窗口)的验证标准是**真程序弹出**(Phase 5 已立),不是"命令返回 Ok"。本轮 VS Code 探测路径漏了 `%LOCALAPPDATA%` 下的 **Programs** 段(真路径 `Local\Programs\Microsoft VS Code\Code.exe`),cargo 单测喂的是假目录、全绿;真机轮第一跑立刻抓出"VS Code was not found"。**探测类逻辑的单元测试喂不出现实路径的错——只有真机轮能。**
- **判据②(单实例应用)**:Win11 记事本是单实例标签式——`notepad.exe <file>` 不开新窗口,而是在**已存在的记事本窗口里开一个新标签**(窗口标题变为"文件名 - Notepad")。验证这类移交:断言**已有窗口标题变化**,不是等新 HWND;按新窗口等会误判"没打开"。
- **判据③(全局按键红线)**:想给外部窗口发键(如 Ctrl+W 关标签),必须**先验证 GetForegroundWindow==目标**再发;AttachThreadInput 也可能拿不到前台(Win11 前台锁)。盲发 keybd_event 的按键会落到当时的前台窗口——本轮一次 Ctrl+W 疑似落进 owner 另一个 ZCode 会话(未证实有损,已披露)。**焦点拿不到就放弃全局键盘,改窗口内消息/UIA,或留给 owner 手动。**
- **附带修复**:phase3-suite 的 STATE 路径自正典化起就藏着一个 BEL 字节(`%TEMP%\aiv-p3suite.json` 的 `\a` 被某轮编辑解释成 \x07),状态隔离一直靠"写盘失败"在裸奔;本轮读 state 文件时才暴露。**教训:路径字符串过手(编辑器/复制粘贴)后,od -c 看一眼再信。**
- **出处**:spec-006 真机轮(V9),2026-10-10。

### L26:测试与 owner 客户端的隔离红线——绝不按进程名杀、绝不按窗口标题找

- **症状**(owner 2026-10-10 原话"开发代码时不敢使用这个软件,感觉随时可能自动关闭文件"):体验版客户端与开发构建**同进程名**(ai-project-viewer.exe)、同窗口标题("AI Project Viewer"),e2e 脚本收尾 `Get-Process <名> | Stop-Process -Force` 把 owner 正在用的客户端一起强杀(强杀无优雅退出,还会丢最近防抖窗口内的状态);`FindWindowW(标题)` 也可能抓到他的窗口挪去屏外。
- **判据(全部 e2e 脚本硬规矩,已抽 `scripts/e2e/aivlaunch.py` 单一真源)**:①杀进程只按 PID(taskkill /T /PID),清扫残留只匹配 **ExecutablePath 在本仓库 target 树内**的进程;②找窗口只按 **EnumWindows+GetWindowThreadProcessId==自己 PID**;③测试态 AIV_STATE_FILE 独立文件(已有);④发布只写 updates 目录(已有)。
- **附带发现**:测试期间 owner 客户端被杀过(0.6.2 复验轮前后),当时未察觉——**"零打扰"不光指不抢前台,还包括不动 owner 的进程与窗口**;零打扰的定义扩入 testing.md §1.2。
- **出处**:owner 复验 0.6.2 三件反馈之第三件,2026-10-10。

### L27:发版产物绝不可落进开发/e2e 的二进制路径;测试启动器要识别"错误渠道的二进制"

- **症状**(2026-10-10 晚):owner 报"文件夹新增文件仍显示为空",复现脚本里测试实例 **111ms 秒退(exit 0)**;排查发现 publish-experience 把 experience 构建直接产到 `target\release\ai-project-viewer.exe`——发版后该文件是 **.exp 标识**二进制,与 owner 正在运行的客户端同标识 → single-instance 移交给他的客户端后自退;他的客户端没开时更糟:e2e **静默测错渠道**。
- **判据①**:一个目录只装一个渠道的二进制——publish 改走独立 `src-tauri\target-exp\`(CARGO_TARGET_DIR),`target\release` 永远是 dev 构建。
- **判据②**:测试启动器(aivlaunch)启动前**字节扫标识**,发现 exp 二进制立即拒绝并指路重建——"秒退/起不来"这类症状先怀疑二进制本身不对。
- **判据③**:发布流程改完必须当场反向验证(发版后 target\release 仍为 dev 标识),不能等下次撞上。
- **连带修复**(本次报障的真因):`loadDir` 缓存短路使**折叠再展开永远读旧缓存**,空文件夹整场会话翻不了身(owner"仍然是空的")→ toggleExpand/loadRoot 改强制重读;新顶层目录仍需 Refresh/切项目(实时监听=Phase 9,Phase 7 加切换/聚焦刷新)。phase3 增 `reexpand_relisa_after_disk_add`。
- **出处**:owner 复验 0.6.3 时报"文件夹里增加了文件,仍然是空的",2026-10-10。

### L28:WebView2 隐藏窗口的页面定时器整体冻结——输入事件才唤醒;启动路径不许依赖 setTimeout

- **症状**(Phase 7 首轮 e2e):AIV_HIDDEN 隐藏启动的实例里,启动扫描 effect 正常跑、refreshGit 正常被调,但 400ms 防抖的 setTimeout 永远不触发(badge 一直不出现);手动点 ↻ 后一切正常。`document.visibilityState` 报 "visible"(说谎)。
- **实证**:CDP `page.evaluate("setTimeout(()=>console.log(...),300)")` 在无输入的隐藏页面同样不触发,直到下一次 CDP 点击事件才补发——**隐藏 WebView2 的 timer 队列被渲染器冻结,不是节流是停摆;输入事件是唤醒源**。IPC(invoke 往返)不受影响,只有定时器停。
- **判据**:e2e 里"逻辑没跑"但"交互后全好" → 先怀疑隐藏窗口 timer 冻结,别查业务代码;验证法=evaluate 一个带 console.log 的 setTimeout,再看下次输入后是否补发。
- **修法(产品侧,不只是测试侧)**:启动/新增项目的 git 扫描改 **refreshGitNow 直取**(顺带快 400ms);防抖只留给聚焦/手动/切换——这些路径只在窗口可见(醒着)时发生。既有 800ms 状态保存防抖不受影响(隐藏时本就该攒着,退出有 Rust 兜底落盘)。
- **连带**:git-suite 的 rmtree 需先清 git 对象只读位(git 把 .git/objects 标只读,Windows rmtree 直接 PermissionError)。
- **出处**:spec-007 git-suite 首跑 badge 永不出现,三层探针定位,2026-10-10。

### L29:release GUI 构建必须 `pnpm tauri build --no-bundle`——plain `cargo build --release` 缺 custom-protocol,页面是 ERR_CONNECTION_REFUSED

- **症状**(Phase 8 e2e 首跑):`cargo build --release` 出的 exe 起得来、CDP 连得上,但页面停在 about:blank,内容是 Edge 错误页"localhost 拒绝连接"(devUrl localhost:1420 没人听);25s 等不到 .file-tree。之前轮次一直绿,是因为当时用了正法构建。
- **机理**:Tauri 2 的 `custom-protocol` 特性由 `tauri build`(CLI)注入——启用后走内嵌 frontendDist 资产;plain cargo build 不带该特性,运行时回退 devUrl,而 vite dev server 没在跑 → 连接拒绝。
- **判据**:exe 能起但页面空白/拒绝连接 + URL 落在 localhost:1420 → 先问"这个 exe 是怎么构建的",再看代码。architecture §0/testing §0 已有明文,别凭记忆敲 cargo。
- **出处**:Phase 8 phase3 首跑三连挂,2026-10-10。**重演账**:二/三度 2026-10-14(testing.md 记档);**四度 2026-11-05**(spec-018 全档回归,cargo test 顺手 `cargo build --release` 后 phase3 25s 白屏)——文档明文两处+三度记档都拦不住"顺手敲 cargo",已上结构性防闸:`aivlaunch._assert_fresh_build`(launch 时无条件比对 exe mtime 与 src 树最新 mtime,exe 旧于源码即拒发,双向实测过);**五度 2026-11-05 晚**(spec-019:改完 Rust 又顺手 cargo build——防闸失效,裸 cargo 同样把 exe mtime 刷成最新;资产经压缩嵌入,明文特征扫描实测不可行(title 串不在 exe 内))→结构性闸到此为止,**建 doc-routes.md 首行**(「跑 GUI e2e/发布前→先 `pnpm tauri build --no-bundle`」在动作发生那一刻送达,AGENTS 防漂第二法)+判据入档:**e2e 白屏/页面 chrome-error/localhost 拒绝连接 = 先怀疑本条,再看别的**;**六度 2026-11-07**(0.8.23:为修复验证实验 `cargo build --release`(合法用途——实验只看进程存活),随后跑 update-watch-suite 忘了 exe 已是裸产物,25s 等不到 .update-btn)——**新模式:合法裸 cargo 之后接着跑 GUI 套件**,路由行没覆盖"中间隔了别的动作"的场景;缓解=e2e 白屏判据已入档(本轮认出症状没绕路),根治待"页面就绪探测失败时报错直接指路本条"(套件 wait_for_selector 超时报错附「若刚裸 cargo 过→pnpm tauri build --no-bundle」,待下一轮顺手落)。

### L30:Windows 11 默认控制台宿主是 WindowsTerminal.exe——控制台窗口不在 spawn 者的进程树里;无控制台时 cmd /K 会被 stdin EOF 打死

- **事实一(归因)**:CREATE_NEW_CONSOLE 起的"可见控制台",在 Win11 默认设置下窗口属于 **WindowsTerminal.exe**(独立进程,非 app 子进程)——按"子树内找 ConsoleWindowClass"检测必漏;正确姿势=**系统级可见窗口 before/after 差集**(run-live-check.py 的 top_windows/console_delta)。
- **事实二(无窗测试)**:CREATE_NO_WINDOW 下没有控制台,cmd /K / powershell -NoExit 的交互 stdin 立刻 EOF → 宿主自退,"跑完留窗"性质直接消失(这正是 §118 担忧的机理)。无窗验证宿主存活性要**stdin 塞一根持有不关的管道**(模拟真控制台"输入永不 EOF"),cargo 测试 run.rs 即此法。
- **判据**:测"控制台可见/驻留"类行为,先问宿主模型(Win11=WindowsTerminal),再选归因法;e2e 例行轮永远不真 launch(零打扰红线),真机检走手动脚本+PID 树清理。
- **出处**:Phase 8 真机抽检两轮检测扑空+cargo 宿主测试首败,2026-10-10。


### L31:接管主区的覆盖视图,生命周期必须绑定"打开它的面板/项目"——离开即关,不做驻留

- **症状**(owner 0.6.10 复验,0.6.11 修):Files 开着文件页签 → 切 Git 点条目看 diff → 切回 Files,**页签条消失、主区仍是 diff**。数据没丢(页签 store 完好),是 git 视图还挂着:主区渲染 `{#if gitViewShowing}` 同时藏 FileTabs+渲染 DiffViewer,而切换侧栏模式的 setSidebarMode 只翻模式标志、从不关视图——覆盖视图的寿命没绑定到面板寿命。
- **判据**:任何"接管主区"的覆盖视图(diff/详情/预览),自检两个问题——①除了显式关闭(×/Esc/点文件),还有哪些上下文切换该关它(面板切走/项目切走/窗口失焦?)②有没有一条 e2e 走"开着覆盖视图→切上下文→断言主区归还原主"。覆盖视图挡住的是**别人的地盘**,归还责任在它。
- **修法**:setSidebarMode 离开 git 即 closeGitView;activateProject 切项目即 closeGitView(同族隐患一并堵:项目 A 的 diff 会在项目 B 的 Files 界面继续占着主区)。git-suite 增 git_return_to_files_restores_tabs(owner 原流程复现)。
- **为什么没测出来**:git-suite 的 diff 测试都以显式关闭(×)收尾,从未"不关就切走"——覆盖视图的测试矩阵必须含"不关而切上下文"这条路。
- **出处**:owner 报障原话"再返回到 Files 时,会发现 Files 的文件区那些页签全都丢了,显示的还是 Git 区域的内容",2026-10-10。


### L32:同一处理器里"先改状态再读派生值",读到的是新值——文案/分支先取快照

- **症状**(0.6.9 起存在,0.6.12 修):项目菜单信任切换,状态翻转正确,toast 文案却总是反的("now trusted"显成"no longer")。e2e 断言用了双方都含的子串("trusted for execution"),三轮真机探针都放过了它。
- **机理**:`const trusted = $derived(...)`;处理器里 `setProjectTrusted(root, !trusted)` 执行后,下一行 `trusted ? A : B` 的读取会**同步求值到新值**——先写后读,读到的已是被自己改过的状态。
- **判据**:凡是"翻转语义"的处理器(取反/切换),改前先 `const was = x;` 存快照,文案与逻辑都用快照;review 时看见 `$derived` 出现在 `set` 调用之后的同一函数里就停。测试侧:文案断言必须精确到分支词("is now trusted"),子串断言对"双向文案"是假绿。
- **出处**:owner 真机点 Trust 时 toast 文案与动作相反,时间线探针(t=433 错文案/t=1694 正确 launch)定位,2026-10-10。


### L33:Windows 上 notify 的 rename 是单个 `Name(Both)` 事件带 [from,to] 两路径——不是 From/To 两个事件

- **症状**(Phase 9 首跑):监听链路全通(树自动更新/自动重读/删除态全绿),唯独"改名跟随页签"不跟——页签没拿到 rename 对,树却照常刷新(靠目录重列兜的底,掩盖了根因)。
- **机理**:Windows 后端把一次改名合成**一个** `Modify(Name(RenameMode::Both))` 事件,`paths=[旧, 新]`;按文档里"From 一个事件、To 一个事件"的心智模型写分类器,Both 落进兜底分支当两次普通 Changed,配对永远不发生。写探针打印真实事件形状(`cargo test -- --nocapture` 一次性 probe)一验即破。
- **判据**:跨平台 FS 事件库的事件形状,**按平台实测再写分支**;rename 处理必须有"Both 拆成相邻 From/To"的分支(留 cargo 单测:classify_event_splits_windows_both_rename)。另外配对只认**相邻**(内核的 From/To 紧挨着到),全局 zip 会把同窗内无关的"移出+移入"焊成幻影 rename——这条是被自己的单测打脸后改的。
- **出处**:phase3 watcher_rename_follows_tab 首败+临时探针实证,2026-10-11。

### L34:隐藏 WebView2 冻结的是"定时器队列",不是页面——事件驱动链路里再挂 debounce,等于把 L28 请回来

- **症状**(Phase 9 git-suite):监听触发的 Git 徽标自动涨([8])但不回落([7] 卡死);诊断环显示**两笔 fs-change 都到达、handleBatch 都执行、零报错**——独立探针复刻同一场景却全通。
- **机理**:git-suite 没像 phase3 那样 park_offscreen,AIV_HIDDEN 的从未显示窗口会被 WebView2 挂起;挂起冻的是 setTimeout 队列(L28 原案),而 fs 事件本身是投递任务照常送达。于是 handler 跑了、直接调用(树重列)生效,**handler 里的 400ms 防抖定时器却冻着**——最后一步永远不触发,直到窗口被唤醒。之前手动轮的点击(输入事件)把页面拍醒过,恰好掩盖。
- **判据**:凡是**可能在窗口不可见时到达的事件**(fs 变化/托盘/后台完成),其处理链路禁止依赖 setTimeout;要么直调 Now 型函数,要么把防抖下沉到 Rust 线程(watcher 本体即此法)。e2e 套件一律 park_offscreen(可见但屏幕外),别让"挂起"混进被测变量。gitStore 的 refreshGitNow 注释其实早写了这条,这次是它第一次咬到"新写的代码"。
- **出处**:git_watcher_auto_refresh 稳定失败+诊断环取证+双探针对照,2026-10-11。


### L35:同步命令跑在原生主线程——事件驱动会把"偶尔的重活"变成"常驻占死窗口";渲染进程健康≠窗口没冻

- **症状**(0.7.0,owner 当日打回):软件一打开就卡死——鼠标点任何页签都是 ⌛️ 忙碌光标(原生窗口不泵消息)。e2e 全绿没拦住:phase3/git-suite 的监听检查都在小夹具上跑,每批事件的处理在主线程只占几十毫秒。
- **机理**(三层叠加):①Tauri 2 **同步命令在原生主线程执行**(async 命令才进运行时线程);②`git_snapshot` 是同步命令,每次起 git.exe 子进程(真仓库百毫秒到秒级),Phase 7 以来只被"聚焦/手动刷"偶尔触发,无人察觉;③Phase 9 监听把它变成**每个事件批次都触发**——owner 的真实用法正是"AI 会话持续写文件+观察器开着",批次源源不断,主线程永远在跑 git → 窗口死。复现:33 次写/秒持续锤击,`SendMessageTimeout(WM_NULL)` 测原生窗口线程,40 采样 29 个无响应;修复后 0/83。
- **判据一(测谁)****:⌛️/白影/拖不动 = 原生主线程;页面点了没反应但窗口能拖 = 渲染进程。**CDP evaluate 测的是渲染进程,它健康不代表窗口没冻**——测原生用 SendMessageTimeout WM_NULL + SMTO_ABORTIFHUNG。测负载类回归必须有"持续写入"场景,小夹具单发事件测不出。
- **判据二(写谁)****:会起子进程/走网络的命令一律 `async fn`+`spawn_blocking`(git_snapshot 已改);高频事件链路的前端处理要**单 lane 串行+忙时合并批次**(watcherStore drain),防堆积靠合并不靠丢;**限速别用 setTimeout**(见 L34,隐藏窗会冻)——上游防抖(Rust 400ms)+lane 本身就是限速器。
- **出处**:owner"一打开就直接进入到卡死状态"+⌛️ 截图说明;watcher-freeze-guard.py 复现→修→0/83 验证,2026-10-11。


### L36:notify-debouncer-full 的 FileIdMap 在 watch() 里全树 WalkDir+逐文件开句柄——Windows 默认启用;真实项目(node_modules/构建目录/符号链接农场)=主线程分钟级卡死

- **症状**(0.7.0+0.7.1,owner 两轮打回):软件一打开就 ⌛️ 卡死,CPU 单核 100%。0.7.1 已把 git_snapshot 异步化(L35)仍冻——另一层独立根因。
- **机理**(源码级闭环):①`Debouncer::watch()` 同步调 `add_root`→`cache.add_path`;②Windows 默认 `RecommendedCache=FileIdMap`(只有 Linux 用 NoCache),其 `add_path` 对根做 **`WalkDir::follow_links(true)` 全树遍历+每文件 `get_file_id`(开句柄)**;③owner 的激活项目是真实仓库(node_modules 几十万文件+pnpm 符号链接+两个构建目录),这一走分钟级起步;④我的 `start_project_watch` 是**同步命令=主线程**执行 → 窗口冻死;e2e 夹具 330 个文件毫秒级完成 → 全绿放行。
- **判据**:①凡引入"监听/索引/扫描"类库,先读它 watch/init 的源码路径,问"它在启动时对大树做什么"——**用真实规模目录试一次**(本仓库即最佳夹具);②监听生命周期(启/停/换)永远异步命令+spawn_blocking,主线程只许跑毫秒级活(L35 通则);③依赖库的"默认缓存"常是最贵的路径,确认自己用不用它的功能——我们改名配对用路径 From/To(L33),FileIdMap 纯属白付,`new_debouncer_opt+NoCache` 绕过。
- **取证法**(这次提速的关键):真实状态文件副本+AIV_STATE_FILE+CDP 复现 →"禁用监听"二分构建一锤定音 → 渲染层安静+原生 CPU 满 → 直奔 Rust 侧源码。附:探针用 AIV_STATE_FILE 会被应用回写,复现用状态要每次重新拷贝(旧副本已被测试实例写成空壳,曾造成"健康"假象)。
- **出处**:owner"0.7.0 一打开就卡死/升级按钮都点不了"+0.7.1 换装后仍冻;watcher-freeze-guard 小夹具全绿 → 真实状态 100% 复现 → 禁用监听分叉 → notify-debouncer-full cache.rs 源码,2026-10-11。

### L37:e2e 定位与二进制扫描三坑(0.7.3 recent-suite 首发各付一次调试周期)

- **Playwright `locator(sel, has=...)` 配 `:text-is()` 不解析**(等待到超时也不报错原因):组合 `has=loc('span.name:text-is("x")')` 永不匹配,`has=loc('span.name', has_text="x")` 或外层 `.filter(has_text="x")` 立即命中。写行级定位一律用 `filter(has_text=)`;名字在夹具内须无子串歧义(p00..p11 互不为前缀)。
- **CSS 属性选择器把 Windows 路径反斜杠当转义**:`[data-path="C:\Users\..."]` 的 `\U` 被吃成 unicode 转义 → 永不匹配。按路径定位 DOM 一律改按**文件夹名文本**;确要按属性,得先转义反斜杠——不如换锚点。
- **嵌入标识/资源字节可在 4MB 窗口之外**:对 exe 做标识断言(exp/dev identifier、字符串探测)必须**全文件读**(aivlaunch._assert_dev_binary 本就全读;swap-experience-client.py 首版只扫前 4MB,0.7.3 实测标识落在窗口外会误判"非 exp 构建"拒绝换装,已修)。5.9MB 文件全读无成本,别开窗口。
- **出处**:recent-suite 15/15 跑通前的探针对照(A/B/C 三定位变体一次验明)+发版后三二进制标识核验,2026-10-11。

### L38:CSS 变量驱动的样式 + 缓存布局测量的库(CodeMirror)=累积漂移;修库内部刷新路径不可靠,重建实例才是确定性解

- **症状**(0.7.4,owner 截图"行标号和行字符串没有对齐"):文本/代码查看器里按 A+/A− 调字号后,行号列逐行偏离正文、越往下越歪(14→20px,12 行文件实测偏 100px);滚动一下或内容恰好溢出视口时偶然自愈。默认 13px 时偏移量肉眼不可见——工具栏字号功能(0.6)上线起一直潜伏。
- **机理**:全局字号走 :root 的 CSS 变量(`--viewer-font-size`);CodeMirror 看不见**不是它自己施加**的样式变化——缓存的行高全部过期,而它的行号元素高度是按旧测量值**显式内联**指定的,于是行号列(流式布局)整体按旧行高排、正文按新行高排,两条腿走路。静态打开(挂载时已是目标字号)永远对齐——所以默认字号下从未暴露。
- **弃两条路(探针实证)**:①`requestMeasure()` 是公开 API 但把测量推迟到动画帧——被节流/离屏的窗口(L34 家族)不跑帧;②内部 `measure()`(同步)也不够——行号高度刷新挂在 update 旗标驱动的刷新链上,12 行短文件实测 92px 误差纹丝不动。**别跟库的内部刷新路径搏斗,换确定性结构**。
- **判据**:凡"样式由外部(CSS 变量/主题类)驱动 + 渲染库自带布局测量缓存"的组合,改样式的那一刻必须让库**重建或显式失效**;本项目已有同款确定性模式=watcher 的 contentRev 重挂载(§160.5),照用:字号一变即重建编辑器实例(滚动位置走既有保存/恢复对)。守卫=phase3 `gutter_aligned_across_font_changes`(连按六档后全行偏差<1px+行号字号跟随正文)。
- **出处**:owner 2026-10-11 截图报障;探针四轮(静态两态 0 偏差→复现 −168px→requestMeasure/measure 均不愈→重建后双向全 0),修复随 0.7.4 发。

### L39:cmd.exe 的 /K//C 载荷"见元字符即剥引号重析"——单层引号防不住注入,raw_arg+双层引号才是确定性解(0.7.6 spec-011)

- **机理**(探针实证,Python 字符串命令线复刻 raw_arg):cmd 的 /C//K 文档行为——引号内含 `&<>()@^|` 任一元字符即不保留引号,改走"老规则"剥首尾引号后重新解析。所以 `cmd /K "C:\proj\a&calc&\run.bat"` 实际拆成 `C:\proj\a` & `calc` & `\run.bat` 三段执行(`calc` 从 PATH 真跑出来了);双层引号 `cmd /K ""path""` 剥外留内,`&` 落在内层引号里=字面量,脚本照跑。
- **判据**:①凡 spawn cmd.exe 且载荷含文件路径(路径成分用户可控=项目文件夹名),路径一律 `raw_arg` 双层引号(Rust 标准参数转义走 MSVCRT 规则,与 cmd 的解析规则不同族,别混);powershell.exe 的 `-File` 无此坑(PS 自己解析 argv,`&` 不特殊)。②验证注入类问题必须真 spawn 断言行为(marker 文件写没写),只看 argv 字符串测不出 cmd 的重析;**载荷命令必须选无害命令**——本轮用 `calc` 实证时真弹了计算器窗口(已清理),反例教材。
- **出处**:spec-011 R16 审计发现 `cmd /K` 裸传路径;两轮探针(单层=注入成立/双层=干净)+cargo 真 spawn 回归 `bat_in_ampersand_folder_runs_via_verbatim_quoting`,2026-10-11,修复随 0.7.6 发。

### L40:内容可划选(user-select:text)的容器会罩住控件区——双击控件=按词选中标签,原生蓝色高亮挂在按钮上(0.7.7)

- **症状**(owner 2026-10-11,0.7.6 复验):连点 A+/A− 调字号,"有时"按钮显示蓝色。截图肉眼难辨,像素扫描在工具栏带找到 (47,99,206) 纯蓝块;活体探针一锤定音:可信双击 A+ 后 `window.getSelection().toString()=='+'`、按钮区域 199 蓝像素;三连击选中 `'A+\n'`(343 像素);120ms 间隔连点不触发——"有时"=连点节奏是否落进双击判定窗口。
- **机理**:为"内容可划选"立的 `.viewer-body { user-select:text }` 把工具栏一起罩住;Chromium 对 `<button>` 文字默认**没有** user-select:none,双击按词选标签,选中色=系统蓝。CSS user-select 是**继承属性**:容器级 none 会顺着罩进 `<input>`,把输入框的双击选词/全选拖选弄坏——输入框必须显式恢复 `user-select:text`。
- **判据**:控件区与内容区分治——全局 `button { user-select:none }`(按钮是控件,永远不是复制目标)+ 工具栏容器 none + 容器内 input 显式 text;验证只信活体:双击后 selection 字符串为空(机器可判),别靠截图肉眼(本次截图里 A/A+ 恰好常态,险些误导)。
- **出处**:owner 截图报障;像素扫描定位疑点→CDP 可信双击/三连击探针实证→修复后同探针 selection 全空/蓝像素回落基线,2026-10-11,修复随 0.7.7 发;守卫=phase3 `toolbar_buttons_not_selectable`。

### L41:两条立过的 UI 规矩打架时,"单一真值"要给"用户可感的当下"让路——右键动作后高亮跳回旧文件(0.7.9)

- **症状**(owner 2026-10-12,0.7.8 验收):右键树里 Notes.txt → Show in File Explorer,资源管理器开了,树高亮却落到 PyProject.toml(右键前打开的文件)上。探针复刻原场景实证:无点击穿透(菜单项下方不是树行),PyProject.toml=当前激活页签——高亮是"还给"它的。
- **机理**:两条规矩的乘积——①树高亮单一真值=激活页签(2026-10-10,治"树和页签高亮漂移");②右键高亮=菜单期瞬态独占(0.6.12,治"右键不高显")。①×② ⇒ 菜单一关,高亮必然还给激活页签;而用户刚对 X 做了动作,感知上"高亮跳到了别的文件"。规矩各自正确、组合翻车,且潜伏到 owner 真用"右键→移交"才现形。
- **判据**:①"瞬态/持久"这类交互取舍,必须枚举**关闭路径**逐条问用户感知:点了动作关闭≠点空处关闭——前者是"对 X 的操作完成",X 应保持高亮;后者是"取消",回落才对。②修法=动作关闭不清 contextMenuTarget(acted 标记),下次文件激活(revealInTree 单一咽喉)交还;③守卫载荷**别用会弹系统窗口的动作**(reveal)——零打扰红线,用同语义的无害动作(Copy Path)替代。
- **出处**:owner 2026-10-12 报障;探针五步实证(激活/菜单开/动作后/无动作关/再激活)全部符合预期后收;守卫=phase3 `context_action_keeps_row_highlight`,修复随 0.7.9 发。

### L42:AIV_HIDDEN 下主窗从未 show,window_of 按"可见"找到的是单实例哨兵窗——park_offscreen 一直停错窗,全部 e2e 实际跑在"rAF 冻结"口径(2026-10-12 T3 轮)

- **发现**:基准轮测"窗口可见"启动耗时时枚举实证:AIV_HIDDEN=1 下主窗(title=AI Project Viewer)IsWindowVisible=False——tauri.conf `visible:false` 创建+setup 里 AIV_HIDDEN 分支跳过 show();进程里另有一扇**始终可见**的 `com.aiprojectviewer.app-siw`(单实例哨兵窗)。aivlaunch.window_of 按 IsWindowVisible 过滤 ⇒ 返回的永远是哨兵窗,park_offscreen 的 SetWindowPos+ShowWindow 全打在哨兵窗上,主窗保持全隐藏。
- **机理**:testing.md §2.1"移屏幕外保持渲染"公式的"找到主窗"一步从未真正成立;套件一直绿是因为 L34 修复(refreshGitNow 直取)+各断言不依赖 rAF/paint(canvas 计数不 paint 也真)。被冻结的实际只有 setTimeout/rAF 一类——"隐藏窗定时器冻结(L28)"口径覆盖全部 e2e。
- **判据**:①要"真实渲染/定时器活"的测量(基准空闲 CPU、启动可见口径),必须按 (pid,title) 找主窗(不看可见位)再 SetWindowPos 屏外+SW_SHOWNOACTIVATE(benchmark-suite.py `show_main_offscreen`);②"窗口可见"口径零打扰下不可复刻,启动改记两段:窗口创建(title 枚举)+前端就绪(CDP body 挂载);③aivlaunch 是全套件共享基建,本轮不动它、在基准脚本内补偿;要统一翻案先全套件对照跑。
- **出处**:T3 全量基准 A 档计时探针(2026-10-12);补偿实现=scripts/e2e/benchmark-suite.py。

### L43:复现不了的现场病,先造「下一现场必中」的取证,再造「直连活体」的通道——不要在隔壁搭仿真环境猜(owner 2026-10-12 冻结大案)

- **证据链**:owner 三次现场,第三次取证版当场 MISMATCH 实锤(store/页签条跟手每次点击,唯独 viewer 派生钉死且随项目切换"扩散");本地 96 轮配方复刻仅中 1(≈2%)——**本地命中率与现场差两个数量级时,统计 A/B 是死路,价值全在「下一现场必中」的取证与「直接上门」的通道**。
- **判据**:①断链定位法=三层对照(store 真值 / 页签条 DOM / 内容区 DOM+data-rel),签名分层(记录级=store 写入失联 vs 组件级=仅派生断订阅)指向不同修复层;②「页签条动+查看器类名对+内容旧」是守卫盲区——**内容身份必须显式断言**(data-rel==激活 rel+正文 marker 互斥),名字/类名断言全绿≠内容对;③owner 直言"软件就在本地开着,你为什么不上门看"——对:CDP 常开端口+window.__aiv 只读探针+live-inspect 只读连接,一次建设终身受益;④端口须在进程启动前注入 env,**正在跑的旧实例无法事后开口**——这机制必须装在"下一版"里,不能案发后才想起。
- **出处**:owner 三次现场+指令(2026-10-12);修复=App 工作区按 rootPath keyed(切项目=干净重挂)+projectTabs() 创建路径回读代理,随 0.7.12 发;守卫=phase3 内容身份×2;通道=lib.rs 常开 9322+debugHook.ts+live-inspect.py(实测附身运行中实例,snapshot 全量吐出)。

### L44:e2e 断言绑 data 属性,别绑字形——UI 图标换装(Unicode→SVG)时,断言跟着皮走就全灭(2026-10-12 spec-014)

- **场景**:视觉改版把全部 chrome 字形(📌⚙↻✕×▸⎇›‹⬆●✓)换成 SVG、Git 徽标 "[7]" 改 accent pill。git-suite 七处断言 `badge == "[7]"` / 指示器 `inner_text() == "●"`——字形即断言,皮一动全红。
- **判据**:①断言的**语义值**(脏/净、计数)与**画法**(字形/pill)分层:语义放 `data-state="dirty"` 这类 data 属性,断言读属性;②选择器绑 class/aria/title,不绑可见文本;③改 UI 文案/字形时,允许同步改断言,但改法是"把断言迁去 data 属性",不是把新字形再硬编码一遍;④Playwright 的 opacity:0 元素仍视为可见可点——图标按钮 hover 才显形不影响点击断言。
- **出处**:spec-014 施工;本轮同步改 git-suite(徽章 "7"、指示器 data-state),五套全绿验证。

### L45:固定尺寸的按钮必须 `padding: 0`——UA 默认 6px 垫会把内容区吃成 4px,SVG 挤成细条而文字会溢出;视觉验证的终审是几何断言,不是截图/视觉模型/像素桶(2026-10-12 ×二次返修)

- **症状**:owner 二次报障"×还是看不见";live-inspect 直连几何读取=svg 4×12px(所有页签,含未截断的)。0.7.15 已修 opacity 却没修到——同一症状两层根因。
- **机理**:①`<button>` UA 默认 `padding: 1px 6px`:16px 盒−12px 垫=**4px 内容区**;SVG 是 flex item,`flex-shrink:1` 下**安静缩到 4px**;旧的文字 × 不缩、溢出边界照样可见——**同一个盒子,文字时代无害、SVG 时代成雷**,换图标那天才引爆。②长名页签(160px 截断)叠加 flex 挤压,按钮本身也被压。修=`padding: 0`+`flex-shrink: 0`。
- **判据**:①固定宽高的按钮一律显式 `padding: 0`(本仓 audit:FileTabs .close 是唯一漏网,Diff/Commit 的 .close 当时写对了);②**视觉验证三件套全在 4px 细条上翻车**:视觉模型顺着提问点头("每个页签都有 ×✅")、像素桶扫描把细条的暗像素数当成了图标、我的截图夹具文件名太短没踩到 clamp 路径——**终审=几何断言**(`getBoundingClientRect` 逐个量 svg 盒 ≥11px,坏构建当场拦);③夹具必须覆盖触发边界(长名/多页签/截断),只测常态=只测了一半;④live-inspect 直连是报障第一动作:这次它 30 秒区分了"没更新/更新没生效/修复没修到根"三种假设。
- **出处**:owner 二次报障(2026-10-12 19:31);修复随 0.7.16;守卫=visual-check 几何断言(两轮拦下坏构建)。

### L46:发布三步(版本 bump→publish→UTF-16 核)是闭环,跳一步就出"贴错标签的幽灵构建"——发布脚本必须自断言,人记步骤不算数(2026-10-12 0.7.18 事故)

- **症状**:owner"无法 update"+Update failed toast+按钮卡 Updating…;现场取证=updates/安装盘/target-exp 三个 exe 指纹全同且 update.json 写"[0.7.17|20:37]"——黑线修复以 0.7.17 的标签发了出去(漏 bump);owner 点击一次成功(磁盘换上修复)一次失败(疑 AV/transient 文件锁),此后 md5 相等按钮永远灰,运行进程到不了修复。
- **机理**:发版流程靠人记"先 bump 三处再 publish 再 UTF-16 核"——那轮 bump 和核都跳了,publish 照常打印 PUBLISHED,**没有任何机械环节会红**;"发布成功"的表象和"发错了东西"长得一模一样,直到 owner 的更新按钮行为反常才现形。
- **判据**:①**发布脚本必须自断言版本已变**:staged update.json 里的版本==conf 版本→拒发(已加,首战即拦:"staged 0.7.17→publishing 0.7.18");②**UTF-16 核一步不可省**——它是唯一能把"标签"和"内容"对上号的机械检查;③experi­ence 渠道排障三件套:update.json note(版本+时刻)/三处 exe md5 指纹/updates 与安装盘 mtime(PS Copy-Item 保 mtime→可还原发布-换装时间线);④同内容重发必须带新版本号:md5 判定下"内容相同标签相同"=客户端永远收不到。
- **出处**:owner 21:32 报障"无法 update";live-inspect 直连定案;重发 0.7.18(UTF-16 核过)。

### L47:黑线案终局——"肉眼可见、一切截图拍不到"⇒线在应用像素之上、面板之下=WebView2 DirectComposition 呈现层伪影;结论两次改口(2026-10-12 五轮)

- **证据链(五轮)**:①owner 报"点项目页签必现黑线,几秒自消",**电脑截图拍不到**(他因此改用手机拍);②CDP 慢速点击+录屏零命中;③一改口"面板伪影"——被 owner 拖窗自检**当场推翻**(线跟窗走;面板伪影应留屏幕原位);④owner 找到真触发器:**必须快速连点**(慢点不现——我此前所有复现慢了所以全空);⑤快速连点 bursts+同窗口期 72 帧强制合成截图,**owner 眼见线在、全部帧零命中**——线上屏、不进帧,铁证。终判:应用像素之上(一切像素截取按定义不可见)、面板之下(跟窗走)=**DComp 呈现层**;试验修=lib.rs 浏览器参数 `--disable-direct-composition`——**owner 副本亲验黑线灭,根因终实锤;0.7.19 已正式发(性能账:带旗标实测 216.5MB/空闲 CPU 0.08,与无旗标基线同量级)。
- **机理**:快速连点=整幅工作区大面积高频换装({#key} 重挂+过渡),DComp 表面更新跟不上时在 WebView 内容区顶缘留深色残条,数秒后下次完整呈现覆盖消散;屏幕截图/页面内 captureScreenshot 读的都是合成后的应用帧,呈现层伪影不在其中。案中**两条黑线两个根因**:拖拽线=真滚动条(帧拍到,0.7.18 修);快速点击线=DComp 伪影(永不上帧)。
- **判据**:①报障"线/影子/拖尾"第一动作=**owner 截图对照**:截图有→软件路径;截图无→**再拖窗自检**:跟窗走=呈现层(DComp/DWM/MPO,走浏览器参数/驱动/系统层),留屏上=面板——两判据各管一层,缺一不可(本案只做第一个就错判面板);②"必现"复现不出时,**追问操作节奏**(速度/顺序/间隔)——本案慢点不现快速必现;③CDP screencast 只在画面变化时出帧(6 秒 3 帧),抓瞬态用 captureScreenshot 轮询(每次强制合成);"owner 眼见+截取全空"同刻成立=呈现层实锤;④双窗口嫌疑先排除僵尸进程(窗口枚举 PID→exe 路径)。
- **改口留痕**:一判"滚动条"——仅对拖拽线成立(已修);二判"面板"——被拖窗自检推翻;终判 DComp。出处:owner 五轮报障+两次关键输入(手机拍屏的动机/快速连点触发条件);全程 live-inspect 直连+经 owner 同意在其客户端驱动点击(CDP 输入,不抢焦点)。

### L48:靠环境变量打的默认补丁,会被"自重启的继承"吃掉——更新器 relaunch 孵化新进程带着旧进程的 env,首写即赢的闸门让新增旗标静默丢失;env 补丁必须幂等(缺啥补啥)(2026-10-12 0.7.19 现场翻车)

- **症状**:owner 更新到 0.7.19 并重启,黑线依旧;同一份二进制的桌面副本却无黑线。**零接触取证**:psutil 读两个进程的 `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS`——副本=`--remote-debugging-port=9322 --disable-direct-composition`(旗标在),正式版=只有旧端口串(旗标没影)。
- **机理**:更新器的 relaunch(updater.rs:`Command::new(exe).spawn()`)默认**继承当前进程环境**;旧进程(0.7.18)生前已把该变量设成旧值,新进程里 lib.rs 的"变量未设才写入"闸门一看已有值就跳过——**新增旗标在每次更新重启后静默消失**,而全新启动(资源管理器双击)环境干净、旗标正常。副本与正式版行为分裂的全部原因。
- **判据**:①给进程自身设默认 env 的补丁,必须问"**这个进程可能被谁孵化**":自重启/更新器/守护进程的子进程都带着父辈 env——**幂等确保**(逐旗标查缺补漏)替代首写即赢;②版本类"更新了但行为没变"的排障,零接触三件套:进程启动时间(psutil create_time)对发布时刻+磁盘 exe 指纹(UTF-16)+**进程环境实读(psutil environ)**——本例三步两分钟定案,一行代码没翻;③"某机制在 A 启动路径好使、B 启动路径不好使"=先查两条路径的 env 继承差异,再查代码。
- **出处**:owner"升级完还是不行,但副本没黑线"(2026-10-12);修复=lib.rs env 补丁改幂等(端口按旗名查重,e2e 自设端口不会被重复追加),随 0.7.20。

### L49:"Open in Browser"报「Windows 找不到文件」——tauri-plugin-opener 的 Windows 后端不是 ShellExecuteW,是 open crate(PowerShell→explorer 链),不吃 `file:///` URL;打开本地文件一律交**路径**,URL 只留给 http(s)(2026-10-12 HTML 双报)

- **症状**:owner 右键 Open in Browser 弹系统错误框(标题=file:///C:/…,正文「Windows 找不到文件」);同文件资源管理器双击正常开浏览器——**应用路径坏、系统路径好**,第一时间就该对比两条路径差在哪。
- **机理**:`open_url(file:///…)` → tauri-plugin-opener 2.7 → **open crate 5.4.4**(模块头"ShellExecuteW"的旧认知是错的)→ Windows 上先跑内嵌 PowerShell(`Test-Path` 分流:真路径→`Invoke-Item`,否则→`Start-Process`)。`file:///` URL 对 Test-Path 是 **False**(实测)→ Start-Process 找不到 → 回落 `explorer.exe file:///…` → **弹的就是截图那个框**;且 detached spawn 让 invoke 返回 Ok,应用侧无感。修=html/htm 交**解析后的路径**给 `open_path`:Test-Path=True→Invoke-Item=**双击语义**,三平台通吃(`open`/`xdg-open` 本来就吃路径)。
- **判据**:①给"打开"类 API 传参前先问:**这个后端认路径还是认 URL**——Windows Shell 生态认路径,浏览器认 URL,`file:///` 是两者的三不管地带;②"代码看着对但行为错"时,把依赖的**插件→crate 链路翻到叶子**(opener→open 5.4.4 的 windows.rs),注释/文档里的后端描述会过期,源码不会;③零打扰验证链:Test-Path 实测(URL False/路径 True)+`.html` UserChoice 注册表读关联+owner 已验的双击行为,三段拼出全程,不弹一个窗;④e2e 零打扰红线下,"真弹浏览器"的终验交给 owner 的 Update 路径,不在测试里破例。
- **出处**:owner 2026-10-12 报障(截图+「双击能开」关键对照);修复随 0.7.21(handoff.rs html 分支改 open_path,删 file_url_of 死码);同轮顺带修 CodeViewer 无软换行(lineWrapping 一行,probe 实证折行)。

### L50:exe 卡按钮渲染成纯文本——全局 `button` 样式重置下,每个卡片自带按钮样式;**抄样式要抄全,结构断言(元素在)不算视觉验证**(2026-10-26 0.8.15 返修)

- **症状**:owner 截图打脸:"你这哪是按钮啊?怎么验证的?"——exe 信息卡两个按钮渲染成两行裸文本(无边框/无底色);phase3 守卫全绿放了行。
- **机理**:app.css 全局 `button { background:none; border:none }`(桌面美学重置),各卡片在 scoped style 里**自带**按钮补丁样式(padding/边框/底色/hover)。0.8.15 抄 UnsupportedViewer 样式时只抄了 `.actions` 布局与 `button.primary` 字重,**漏了 scoped `button` 本体规则**→按钮落到全局重置=纯文本。守卫只断言 `button.count()==2`(结构),样式层零覆盖。
- **判据**:①改**视觉**的交付,验证必须是"眼看(截图)或计算样式断言"之一,结构在≠样子对(L45 几何断言的同族教训,这次是没做任何视觉验证);②全局样式重置的项目里,给卡片加按钮=布局类+**按钮本体规则**一起抄,对着抄来的文件 grep `button {` 确认;③返修守卫要封死本轮盲区:p8_exe_info_viewer 已加计算样式断言(边框≥0.5px 计算值/背景非透明/内边距≥4px——1px CSS 在 125% DPI 下计算值是 0.8px,阈值别写 1)。
- **出处**:owner 2026-10-26 看 0.8.15 截图质问;返修=0.8.16(scoped button 样式补齐+探针截图亲验+守卫加样式断言,探针断完即删)。

### L51:三图标"没对齐"——**目测与视觉模型指认的方向都不可信,像素级问题先几何量测**(2026-10-31 spec-017 轮)

- **症状**:owner 报"三个图标的高度根本就没有对齐"(侧栏头部新增第三枚图标后)。视觉模型看图判"放大镜偏高、齿轮偏低、刷新居中";实际几何量测(icon-align-probe.py 在页栅格化 svg 算墨迹中心+按钮盒高)推翻:**三个墨迹中心只差 0.12px(不可感),真凶是刷新按钮盒高 26.5px、另两个 23px**——`.glyph` 的 `display:inline-block` 让行内 svg 落在文字基线上,多出 3.5px 降部空隙,按钮被撑高、图标相对顶高 ~1.75px。改 `inline-flex` 一行收口,三钮同高。
- **机理**:inline-block 容器里的 inline svg 按**行内文字**排版(基线+降部),不是按盒子排;图标包一层 span 想做动画锚点时,span 必须 flex 化,否则每个包过的图标都比不包的高一截。
- **判据**:①对齐/偏移几个 px 的问题,**先量测后动手**(CDP 在页把 svg raster 到 canvas 算墨迹 bbox,或 getBoundingClientRect 比盒),别拿目测或模型口供定方向——视觉模型对 2-3px 偏移的方向判读会错(L45"4px 细条全翻车"同族,这次连方向都反);②修完必须回归量测确认(三钮同高),再走视觉模型出图终审;③潜伏缺陷常在被"第三者"打破对称时暴露:两枚图标错位 1.75px 挂了数周没人报,加第三枚立刻显眼——加东西时顺手量一下**左邻右舍**的几何,别只验新加的。
- **出处**:owner 2026-10-31 对话报障(截图);修复随 0.8.18(.glyph inline-flex);phase3 加 header_icons_aligned 几何守卫(按钮高差+svg 中心差 <1px)封回归。

### L64:e2e 里用 performance 资源计数当证据,两个静默陷阱——缓冲区 250 条上限溢出丢条目;playwright evaluate 带参函数忘传参恒 falsy 且不报错

- **症状一**(spec-020 懒加载守卫首跑):图明明渲染了,`performance.getEntriesByType('resource')` 里数 `mermaid`/`katex` 条目=0;单独探针同断言却是 1。**机理**:resource timing 缓冲区默认 250 条,整套 phase3 跑完实际 928 条,后加载的引擎 chunk 条目被静默丢弃。**修法**:套件开机 `performance.setResourceTimingBufferSize(10000)`(晚了没用,溢出的条目不补回)。
- **症状二**(同一守卫):`page.evaluate("s => rs.filter(e => e.name.includes(s)).length")` 忘传第二参——不报错,s=undefined,`includes(undefined)` 恒 false,**计数恒 0**;更险的是「必须为 0」的守卫(纯文文档零加载)因此**空真**。**修法**:带参必传参;「必须为 0」类守卫要配一条「必须非 0」的姊妹断言(本轮=打开样例后必现两 chunk),单边 0 断言永远防不住自己坏。
- **判据**:e2e 拿资源/网络计数当证据时:①长会话先扩缓冲区;②任何恒 0 结论先在已知非 0 的场景对拍一次。
- **出处**:spec-020 phase3 守卫首跑 FAIL 两连,2026-11-08(0.8.24,testing 0.8.24 行踩坑档同步)。
- **编号后记**:2026-11-08 编成 L31,与 2026-10 的旧 L31(覆盖视图寿命)重号;2026-12-17 改为 L64(挂账清仓批 A4),全文引用已同步。

### L65:关机屏上的 `git.exe - Application Error (0xc0000142)` 框=有程序在"会话正在关"的窗口里拉子进程;后台自动 spawn 必须过会话闸,CREATE_NO_WINDOW 拦不住它

- **症状**:owner 2026-11-18 17:11 重启,「正在关闭 14 个应用」屏上骑一个 `git.exe - Application Error (0xc0000142)` 框关不掉,重启被卡(手机照片 17:12,System 1074=17:11:40 实锚)。
- **机理**:0xc0000142(DLL 初始化失败)在「会话正在结束」窗口里对**任何新拉起的进程**确定性发生——加载器弹的系统错误框骑在关机屏上;`CREATE_NO_WINDOW` 只防控制台闪窗,**拦不住加载器的错误框**。ProjectViewer 的 watcher 链(文件变化→refreshGitNow→git_snapshot→spawn git)是这个窗口里最典型的自动触发者:关机时别的应用退出刷文件,正好喂事件。
- **判据**:①见 0xc0000142 弹窗先问「谁在关机途中拉进程」,**别去修 git 本身**;②凡是「无人在场也会自动拉子进程」的后台路径,spawn 出口必须过会话闸(`GetSystemMetrics(SM_SHUTTINGDOWN)` 非零即拒绝;直 extern 零依赖,犯不着引 windows crate);用户动作触发的 spawn(run 按钮/移交/updater)不用加——关机途中没人点;③跳过时的错误**不得落入 NotFound 分支**,否则界面误报"git 未安装";④跳过态不落盘(本项目 git 快照零持久化,下次启动全量重读,无脏状态)。
- **归因教训**:Windows 关机弹窗日志/Application Error/WER/RestartManager 常常全空或无父进程,**事发当场取不到归因**;正路=把自己的自动链修成"结构上不可能",复发即反证他方(本案第二嫌疑=ZCode,也常驻拉 git)。
- **出处**:owner 2026-11-18 报障(照片);修复随 0.8.33(spec-022,git.rs spawn_gated);cargo +3 守卫封"拒绝且未建进程/Err 非 missing/真机非关机态常开"。
- **编号后记**:2026-11-18 编成 L32,与 2026-10 的旧 L32($derived 先写后读)重号;2026-12-17 改为 L65(挂账清仓批 A4),全文引用已同步。

### L66:「同串双写,拿 DOM 那条当断言代理」在权限边界处分叉——Tauri v2 原生 setTitle 要单独授权(core:default 不含 set-title),拒绝再被静默 catch 吞掉,守卫绿着把坏版发出去了

- **症状**:0.8.34 发版当天 owner 截图「没看到版本号啊??」——原生标题栏光名字;phase3 守卫(document.title 全等)**PASS**,我据此报了"已发"。活体探针分窗口枚举:真主窗口标题=光名字,DOM 标题=带版本,两条通道各说各话。
- **机理**:document.title 是纯 JS 改网页,零门槛;原生 `getCurrentWindow().setTitle()` 走 Tauri IPC **权限系统**,`core:default` **不含** `core:window:allow-set-title`(改动类窗口命令默认全不放行)→ 调用被拒→`.catch(() => {})` 静默吞→原生标题不动。「同串双写=可断言代理」这个设计假设只对无权限那条腿成立,代理与真值在权限边界处分叉,守卫恰好只盯着代理。
- **判据**:①凡「双写/代理断言」,必问两条通道**机制是否相同**——差一个权限、一层 IPC 就会分叉;守卫必须直断**用户真看到的那个**(本案=win32 GetWindowTextW 枚举 pid 窗口直读原生标题,DOM 断言降为副检);②Tauri v2 每个 window API 方法**独立授权**,改动类(set-title/set-size/set-position…)不在 default 包里,新用必查 capabilities/default.json;③`.catch(() => {})` 是把守卫盲区焊死的帮凶——后台失败的 catch 至少 diagEvent 留痕,别让"绿守卫"替你作证;④探针识别窗口别拿"第一个可见窗"当主窗——隐藏启动下那是 `-siw` 垫窗,要按标题前缀过滤。
- **出处**:owner 2026-11-18 截图报障(0.8.34 标题栏无版本);修复随 0.8.35(spec-023 返修轮:capabilities 授 set-title+失败 diagEvent+守卫改 native/dom 双断言);干预实验实锤=加权限重建后原生标题当场翻转带版本。
- **编号后记**:2026-11-18 编成 L33,与 2026-10 的旧 L33(notify rename 单事件)重号;2026-12-17 改为 L66(挂账清仓批 A4),全文引用已同步。

### L52:`$state` 仓里读回的是代理对象——"新建→存入→原样返回"的那份永不相等,身份核对把第一次结果当过期丢弃;**vitest 里 `$state` 不走代理,这类 bug 单测永远绿**(2026-12-05 spec-025 轮 git 图标)

- **症状**:新守卫首跑 FAIL——隔离实例三个项目,启动后只有激活项目的页签有 git ✓/●,没点过的两个一直空白。只读直连 owner 运行中的实例核对:MyProxy(3 处未提交)/WordsStudy(116 处)磁盘上确有改动,页签却不显示 ●(点一下该项目才出现)。
- **机理**:`gitStore.projectGitState(root)` 在仓里没有该项目时新建一个普通对象、写进 `gitState.byRoot`、再把**手里的原件**返回;而 Svelte 5 的 `$state` 映射读回来的是**响应式代理**(`svelte/src/internal/client/proxy.js`)。随后 `fetchInto` 取数回来做"结果还属不属于当前状态对象"的身份核对(`gitState.byRoot[rootPath] !== st`,原为防"项目已移除"的 L-f5 守卫),代理≠原件→每个项目**第一次**取数被判为过期丢弃,`loading` 也因同一核对不复位;只有激活项目会靠切入时的防抖二次取数自愈(那时拿到的已是代理)。修=新建后从仓里**读回**一份再返回。
- **判据**:①"先建对象→存入 `$state` 仓→过一会儿做身份核对"的写法,返回并持有的必须是**读回的那份**;②**别拿单测给这类假设作证**——vitest(node 环境)里 `$state` 不做代理,读回即原对象(实测 `sameObject: true`),bug 复现不出来;我先用一份绿单测"证伪"了正确假设,绕了一圈才回到真机。要定案就用真实实例 + `window.__aiv.snapshot()` 读 store 实况(0.8.37 起快照带每项目 git 的 status/error/loading);③"只有激活项正常、未激活项缺数据"的病症,先查初始化路径里的身份/过期核对,再查数据源。
- **出处**:spec-025 守卫 `git_indicator_lands_without_activation` 首跑 FAIL(2026-12-05);修复随 0.8.37(gitStore.projectGitState 写后读回),守卫修前不过、修后 PASS。

### L53:等比收缩的 flex 条里,`min-width: 0` 不是"下限",是**取消下限**——页签被压到比自己的头像还窄;收缩下限必须显式写(2026-12-05 spec-025 轮)

- **症状**:30 个项目的守卫实例里,每个页签被压到 39px(自己的头像就有 20px),名字整个消失;条还不滚动,看上去"全放下了"。
- **机理**:`flex: 0 1 160px` 让所有页签等量收缩,但收缩到哪停由 `min-width` 决定,而两个直觉写法都错:不写=自动最小值取**内容宽**(未省略的完整名字),长名页签永远缩不下来、等宽被破坏;写 `min-width: 0`=告诉浏览器可以压到 0,收缩区里每项被平分到远低于可读宽度。要"收缩到骨架为止、再多就整条滚动",下限必须**显式**给,且所有项同一个值(溢出时才仍等宽)。修=`min-width: calc(2×内边距 + 分隔线 + 头像 + 2×间距 + 图标位)`,四个尺寸取条上的 CSS 变量,改尺寸下限自动跟。
- **判据**:①等宽/等比收缩的条形布局三样缺一不可:统一 `flex-basis` + 同一 `flex-shrink`、可省略号的那一格 `min-width: 0`、**条上的项自己写显式 `min-width`=骨架宽**;②"条不滚动"≠"放得下"——守卫要同时断**每项宽度 ≥ 可读下限**,只断"无溢出"会把压扁放行;③溢出策略要想到溢出之后:条一旦滚动,条尾的固定按钮(+ / Update)会随条滚出视野,所以下限别定得太高(越晚滚越好)。
- **出处**:spec-025 守卫 `spec025_overflow_tabs_equal_at_content_floor` 首跑 FAIL(30 签各 39.01px,2026-12-05,我自己本轮引入);当场改显式骨架下限 73px,修后 30 签各 73px、整条可滚。

### L54:「已修」只落文档没进 git = 没修——0.7.18 记在账上的三处 `scrollbar-width: none` 从未入库,两个月后原样回归(2026-12-05 spec-025 轮发现)

- **症状**:owner 2026-12-05 截图里文件页签条下有一条横向滚动条(实测条高 41px 而非 28px);而 testing.md 0.7.18 行明文记着"视口 html + 项目条 + 文件条三处 `scrollbar-width: none` 已修"。
- **机理**:`git show --stat 1078c9c`(0.7.18 那次提交)只有 docs 三件 + 版本号三件 + 发布脚本,**没有一个样式文件**;`git log -S"scrollbar-width"` 全历史首次命中 `src/` 是 2026-12-05 的 4877c8a。样式是在哪一步丢的已无从查证;能确定的是——文档照着当时工作区的状态写成了"已修",而工作区没进提交,之后没有任何东西会红。
- **判据**:①读到"已修"的结论(尤其样式类、跨会话接手时)先 grep 源码 / `git log -S"<那行>"` 再信;②带 pathspec 点名提交时,**提交前对着本轮改过的文件清单逐个核**,漏掉的恰恰是修复本身;③样式类修复补一条 computed-style 守卫,把"复述的事实"变成"会红的事实"(本轮:`spec025_scrollbars_hidden` 断 html/项目条/文件条三者均为 `none`);④发布闸已加(2026-12-05 owner 拍「加」):`publish-experience.ps1` 在构建之前查未提交的构建输入,有就拒发并点名;文档不查,所以**代码+版本号必须在发布之前提交,账本可以发布之后记**(自测账=testing.md §4「发布前源码闸」)。
- **出处**:owner 2026-12-05 截图(文件条滚动条);修复随 0.8.37(三处恢复 + 常驻守卫)。

### L55:git 把「只是大小变了」的文件列为已修改——`git diff` 为空、`--refresh` 清不掉,`git add` 才清(2026-12-05 发布闸自测踩到)

- **症状**:自测完把 `tsconfig.json` 恢复原样(与提交里的字节逐一相同),`git status` 仍列 ` M tsconfig.json`,新加的发布闸照着拒发;`git diff -- tsconfig.json` 空,`git update-index -q --refresh` 退出 0 但没用。
- **机理**:两层。①本仓库工作区换行符混用(同一批配置文件 `index.html`/`package.json`/`svelte.config.js` 是 LF,`vite.config.ts` 是 CRLF;autocrlf=true),所以 `git checkout -- <文件>` 还原的是「git 会检出的样子」(CRLF),不是改动前的原字节——还原后 623 字节,原文件 590。②改回 LF 后,git 判「改没改」先比索引里缓存的大小:**缓存大小非零且与实际不同就直接报已修改,不再比内容**(read-cache.c `ie_modified` 的短路;`--refresh` 走的同一条,所以清不掉;`git diff` 才真比内容,所以为空)。
- **判据**:①拿 `git status` 的输出当闸的输入,它会连「只差换行符/大小」的文件一起算——宁可误拦也别放过,但拒发提示里必须给出路(发布脚本已写);②清这种幻影修改用 `git add <文件>`(内容与索引相同→只刷新缓存、零暂存),别指望 `--refresh`;③测试时临时改过的文件,还原后用 `cmp` 对着提交里的原字节(`git cat-file blob HEAD:<文件>`)核一遍,别只看 `git status`;要原样还原就先留一份备份,`git checkout --` 不保证原样。
- **出处**:2026-12-05 发布前源码闸自测(testing.md §4「发布前源码闸」);处置办法已写进 `publish-experience.ps1` 的拒发提示。

### L56:给容器加 `display:flex` 前先看它的直接子元素是谁——插件生成的包裹元素可能装着整段行内内容,flex 会把每个行内片段变成独立一栏;纯文字样本测不出(2026-12-06 spec-026 轮)

- **症状**:owner 截图:Markdown 待办清单显示成"分栏"——标题一栏、正文一栏、粗体两字一字一行、链接四字竖排。0.7.23(2026-10-14)纸感改版起每一版都带着,七周多没人发现;owner 的第一判断是"作者表格写错了"。
- **机理**:`markdown-it-task-lists`(`label:true`)把**整条**待办项内容包进一个 `<label>`;0.7.23 想做的只是"复选框与文字并排",却把 flex 加在了这个 label 上——flex 容器把它的每个子元素(文字段、`<strong>`、`<a>`、`<code>`)各变成一个 flex item,宽度不够时按内容长度同比压缩。纯文字待办项只有"复选框 + 一段文字"两个 item,看起来完全正常;夹具恰好只有两条纯文字项,守卫只查光标与 pointer-events,单测只查 checkbox/label 存在。
- **判据**:①给任何容器加 flex/grid 之前,先打开**真实渲染输出**看它的直接子元素是谁——尤其是插件/库生成的包裹元素;②"复选框/图标 + 文字"并排、且文字要保持行内排版的需求,用悬挂缩进(`padding-left` + 负 `text-indent`),不用 flex;③排版类的视觉样本必须带**行内格式片段**(粗体/链接/行内代码)并长到折行——纯文字短样本对这类 bug 是盲的;④换布局方式后**重量一遍间距**,别信原型截图的目测:旧 flex 会丢弃纯空白节点,改成行内后插件留在复选框后的分隔空格显形(实测多出 3.8px,折行比首行文字左偏),静态页原型里肉眼完全看不出,是守卫的 ±1px 量测抓到的;⑤"是作者写错还是渲染错"这类报障,先读源文件——这段根本不是表格。
- **出处**:owner 2026-12-06 截图提问「分析一下这个文档,在阅读器里显示的表格形式不对,是作者写法错了还是渲染的问题?」;修复随 0.8.38(spec-026:label 改悬挂缩进 + 渲染器去分隔空格 + phase3 `md_task_*` 十三条守卫,含"旧规则注入必红"自检臂)。

### L57:绝对定位的 `top/left` 从内边距边算起(不含边框)——把"原来离边框多少"直接当偏移用会差一个边框宽;声称"位置不变"的改动,先在同一页面里注入旧规则做新旧对照,量过再提交(2026-12-06 spec-026 轮)

- **症状**:为了让已勾选的复选框回到与未勾选的同一条线,把框内的对勾标记从普通内容块改成绝对定位,注释写"偏移保持标记原位"。实际对勾右移、下移各 1.5px,尖端顶到框底边——视觉模型终审报了出来,同一时间补量也量到了;若不是补量,这一版就带着"修好了框、挪歪了勾"发出去了。
- **机理**:旧写法是框内的普通块,`margin: -2px 0 0 1px` 从内容边算起(= 边框外沿 + 1.5px 边框 − 2px / + 1px);绝对定位的参照是**内边距边**(边框内侧),照搬"离边框外沿 −2px / +1px"这两个数,就多出一个边框宽。写的时候只做了心算,没量。
- **判据**:①改定位方式时,凡是注释里写了"不变/原位/等价"的,都属于会漂的复述——提交前必须在同一页面里注入旧规则,新旧各量一次(计算样式 + 放大截图对照,放大后按像素找外框),数字相同才算数;②量测脚本自己也会错,量出来的数先看合不合理:这一轮里一版量的是列表项的第一个内容(复选框本身)而不是文字(差 23px = 框宽 + 间距,一眼就是量错了对象),另一版把放大倍率写错、又把圆角处露出的页面底色算成了字形;③留一条钉住位置的守卫(`md_task_tick_keeps_its_place`:标记必须绝对定位,行框起点离框角 (−0.5px, 2.5px) ±0.01),并且先在坏构建上跑出红再修产品。
- **出处**:2026-12-06 spec-026 暂停后恢复施工的补量(放大 8 倍新旧对照 + 临时脚本 `tickpos.py`);修复随 0.8.38。像素级问题以量测为准的总则见 L51。

### L58:写「请右键用 Run」之前,先确认那个类型的菜单里真有 Run——路由表、启动禁用名单、菜单分型是三张各自维护的表,一处拦下、另一处没给替代入口就是死路(2026-12-17 spec-027 轮)

- **症状**:owner 截图(VoicePrompt 根目录的 `口述评阅.lnk`):卡片上唯一的按钮「Open with Default App」点了不启动。此前一直没人报——它"有一个按钮、点了有一条提示",看上去像在正常工作。
- **机理**:同一个 `.lnk` 在三张表里各有一个判定,彼此不同源:`viewerTypeFor` 没有它(落进通用二进制判定→通用卡片);`handoff.rs` 的 `DENY_EXECUTABLE_EXTS` 有它(默认打开通道拒绝,提示语写的是「right-click … use Run」);`menuKindOf` 把它归 textLike(菜单只有 Notepad / VS Code)。禁用是有意的安全设计(spec-012 M11/D4),但拒绝时指的那条出路在第三张表里并不存在——三张表各自都对,合起来是死路。
- **判据**:①写"请改用 X"这类拒绝提示时,当场在真实界面上确认 X 对这个类型确实存在;提示语承诺的出路也是产品行为,要进守卫(spec-027 的 `spec027_lnk_menu_matches_exe`:lnk 的菜单集合必须等于 exe 的);②给某个扩展名开通一条通道时,三张表一起看——路由(哪张卡)、启动围栏(哪些通道放行)、菜单(哪个条目),漏一张不是回到死路就是开出后门;本轮的收口办法:扩展名在一层只拼一次(`isShortcutName`)、启动只走一条带信任闸的语义命令,禁用名单**保持原样**;③"某类文件点了没反应 / 只报一句看不懂的话"的报障,先画出它在三张表里各被判成什么,再谈修法;并且先取现场——本轮查清目标程序在项目目录之外(conda 环境的 pythonw.exe),直接否决了"解析出目标再按 exe 启动"。
- **出处**:owner 2026-12-17 截图报障「这种点 link 文件应该和点 exe 文件一样,都是应该我可以在在点击这个按钮应该能够启动的」;修复随 0.8.39(spec-027)。

### L59:界面已经有一张同类卡片时,「等某类元素出现」等于没等——守卫读到的是上一条留下的旧卡;而会启动程序的按钮,点之前必须先验明屏幕上就是被测对象(2026-12-17 spec-027 轮,phase3 首跑)

- **症状**:新守卫 `spec027_lnk_info_card` 左键点开 `demo.lnk` 后 `wait_for_selector(".stat-card .card-kind")`,紧接着读卡片文本——读到的是 **demo.exe** 的卡(WINDOWS EXECUTABLE),断言红。同一段里后面两步「点卡上的 Run」在信任态下照样 PASS,也就是说它们到底点的是哪张卡,从结果上看不出来。
- **机理**:上一条守卫(p8 的 exe 信息卡)留下的卡片还在屏幕上,`.stat-card` 这个选择器立刻满足,等待形同虚设;点开新文件要走一次 inspect 往返才换页签,读文本发生在换之前。更要紧的是后果不对称:快捷方式命令有 Rust 干跑闸,点错也不会启动;**exe 卡的 Run 没有这层闸**(`run-live-check.py` 要在 `AIV_TEST_PROJECT` 下真启动),而那段守卫刚把项目切成已信任——万一点的是 exe 卡,测试就真启动了一个程序。按时间线(点 Run 距离点开新文件已隔好几秒)没有触发,标记文件也没出现,但这属于侥幸,不是设计。
- **判据**:①切换内容后等「**身份**」(激活页签名 + 卡片标题/类型标签),不要等「某类元素存在」——套件里的 `open_file(name)` 就是为此准备的,别绕过它手写 click + wait_for_selector;②凡守卫要点击一个会启动程序的按钮,点之前在页面里验明屏幕上就是被测对象,不是就记 FAIL 并跳过点击(spec-027 的 `click_lnk_run`);③「什么都没发生」这类断言(无弹窗/无 toast)对点错对象是盲的——要配一个只有真启动才会留下的正向证据(本轮=夹具目标写标记文件)并让被测对象自带可识别的身份;④测试里把项目切成已信任后,任何 Run 按钮都从「无害」变成「真会启动」,这一段要格外当心。
- **出处**:2026-12-17 phase3 首跑(208 PASS / 1 FAIL);修守卫后复跑见 testing.md 0.8.39 行。**后记(同日,0.8.40)**:exe 的 Run 也有了后端干跑闸(`run.rs` 的 `launch_executable`,与快捷方式命令共用 `e2e_dry_run_is_active`)——测试启动器下守卫再点错也起不了真程序;脚本 Run 仍保持真启动(`run-live-check.py` 靠它),所以上面第④条对脚本依然成立。

### L60:往别人也在用的环境里装包前先 `pip install --dry-run`——pip 会为了满足新包顺手升级已有的包(2026-12-17 0.8.40 轮)

- **症状**:`pywork -m pip install reportlab` 的输出里夹着 "Attempting uninstall: pillow … Successfully installed pillow-13.0.0 reportlab-5.1.3"——pywork 里原有的 **pillow 12.2.0 被升到了大版本 13.0.0**。pywork 是 owner 指定的测试解释器,他自己的程序(VoicePrompt 的评阅脚本,conda 的 pythonw.exe)也跑在同一个环境里。
- **机理**:pip 的默认解析只保证"装完后彼此相容",不保证"不动已有的包";reportlab 5.x 对 pillow 的版本下限高于 12.2.0,于是连带升级。我的本意只是补一个缺失的包,却改了另一个包的大版本——这正是 AGENTS.md「它可能碰坏什么」最常漏的那一栏,落在仓库之外的环境上。
- **判据**:①往共享环境装包前先 `pip install --dry-run <包>`,读 "Would install …" 那一行:出现任何不是目标包的名字就停下;②要保住已有版本,就把它们钉进同一条命令(`"pillow==12.2.0" "reportlab<5"`),让解析器挑一个兼容的版本,而不是升级别人;③装完对比关键包的版本串,把实际动过什么如实告诉 owner;④本次处置:dry-run 确认只会动这两个包后装回 pillow 12.2.0 + reportlab 4.5.1,并用夹具脚本实跑(9 个 PDF 重建成功、大小与仓库现有的一致)证明低一档的版本够用。
- **出处**:2026-12-17 0.8.40 轮补装 reportlab(owner「全部处理掉」);环境已复原,净变化=多了 reportlab 4.5.1。

### L61:测试里被一条"看似无关"的提示弄红,先查它是谁发的——"等它消失"会把产品 bug 当噪声盖住(2026-12-17 spec-027 轮误判 → 0.8.40 轮查清)

- **症状**:0.8.39 轮独立实例首跑,恢复出来的快捷方式卡那条守卫因为一条「✓ launcher.lnk updated」提示变红。当时的处置:归因给"监听器对刚写入的夹具文件的提示",在守卫里加了"等提示消失"后转绿,账本里记作"启动 toast",手动工具 `lnk-live-check.py` 里又照抄了同一段等待和同一句注释。
- **机理**:真因在产品里。启动时的内容追赶(`reloadOpenTabs`)对每张信息卡调 `reloadFile`,而它的大小/修改时间分支把"恢复出来的卡片第一次拿到大小"(undefined→N)判成了"文件变了",于是**当前页签是 exe / 快捷方式 / 视频卡时,每次启动都报一次「已更新」**——文件根本没变。owner 的快捷方式页签在 0.8.39 之前是 binary 类型、不走这个分支,升级成信息卡后他每次重启都会看到这条。单测对照(未修的代码上「恢复出的卡不报已更新」必红)+ 旧构建实测(页面钩子抓到那条提示)坐实。同一类里还有两处:判定卡的原因字段恢复后没补回(落到通用文案),大小那行整个不显示。
- **判据**:①守卫被一条提示/弹窗弄红时,第一步是找出它是谁发的(页面里装钩子记下全部提示文本 + 读代码找发出点),不是加等待;②「等它消失」只允许用在**已查明来源、且确与本守卫无关**的现象上,注释里写明来源和证据;没有来源的等待=把未知问题埋进绿里;③同一个"噪声"在第二个地方又出现(本轮:独立实例和手动工具里各写了一次同样的等待),就把它当信号——两处都有的多半不是噪声;④恢复/迁移类代码路径的守卫,断言里要包含"没有多余的反馈"(启动后无 toast),不能只断言"最终状态对"。
- **出处**:2026-12-17 spec-027 轮(误判)→ 同日 0.8.40 轮(owner「全部处理掉」后查清并修复);修复=`tabsStore.reloadFile` 里"第一次回填不算变化"。

### L62:连上调试端口不等于页面就绪——立刻往页面装的钩子会死在随后的导航里;而"等被测状态"的超时不该由等待自己抛出(2026-12-17 0.8.40 轮)

- **症状**:①`connect_over_cdp` 之后立刻 `page.evaluate(装 MutationObserver)`,报 "Execution context was destroyed, most likely because of a navigation"——窗口此刻还在占位文档上,Tauri 随后才导航到应用文档,钩子连同旧上下文一起没了。如果守卫这时写的是读 `window.__toastsSeen || []`,拿到的就是空数组——**假绿**。②`wait_for_function` 6 秒超时直接抛 TimeoutError,整个场景中断,后面的守卫一条都没跑;红是红了,但看不出"另外还有几条也红"。
- **机理**:CDP 能连上只说明浏览器进程在,不说明目标页面文档已经稳定;Playwright 的 `wait_*` 默认用异常表达超时——适合表达"前置条件",不适合表达"被测状态"。
- **判据**:①往页面装钩子之前,先等一个只可能由应用渲染出来的元素(如 `.file-tree`);钩子开头先把现有 DOM 扫一遍(启动期间已经出现的提示此时还在屏上);守卫读取时要求钩子确实存在,读到 null 记 FAIL,不许 `|| []` 兜底。②"等被测状态出现"的等待要包住超时,然后落到 check 上报屏幕上的实际内容——等待只负责给产品时间,判定永远是 check 的事。③测试启动器自己会发提示(`AIV_TEST_PROJECT` 自动加项目时若该项目已在预置状态里,会报「… is already open — switched to its tab.」),"启动后没有任何 toast"这种断言要先把它认出来,断言的对象写成被测的那一类提示。
- **出处**:2026-12-17 0.8.40 轮,`spec027_lnk.py` 的启动提示守卫连着两次失败(一次导航、一次夹带启动器提示)。

### L63:能自动核对的事,别写成「owner 去看一眼」——没有提醒机制的待办等于没有;备份仓库公开了两个月才被发现(2026-12-17 spec-028 盘点轮)

- **症状**:2026-10-12 建备份 remote 时,账上留了一条「遗留 owner 确认项=网页上看一眼库是 Private」。2026-12-17 做技术债盘点时顺手用不带登录的 `GET api.github.com/repos/<owner>/<repo>` 一查:`visibility: public`——两个月里每次收尾都往一个公开库推,没有任何东西提醒过这件事。
- **机理**:「等 owner 表态/确认」这类条目住在交接页挂账区的一张长表里,只有人去读才会被看见;而它其实**一个匿名请求就能验**(私库返回 404,公开库返回 200)。把一件机器能做的事写成人肉待办,又没有到点送达的路由,结果既没人做、也没人知道没做。AGENTS.md 对「规矩没被执行」的处方是"往路由表加一行";这里更简单——能核的就核掉,根本不必进待办。
- **判据**:①往账上写「owner 去确认 X」之前先问:X 能不能用一条命令/一个请求核对?能——当场核,把结果写进账,只在**结果不符**时才需要 owner 动手;②必须留给 owner 的事(只有他的账户/他的机器能做的),写清三样:具体动作、在哪做、我怎么知道做完了(复核方法);③涉及"对外可见性/权限/密钥"的确认项不进长表,进交接页顶部当天条目并在汇报里置顶;④备份 remote 建好当时就该跑一次匿名可见性检查,而不是把它记成待办。
- **出处**:2026-12-17 spec-028 挂账清仓批盘点;处置=owner 在 GitHub 改可见性(只有他能做),复核方法=spec-028 V1。

### L67:给「每一行都要渲染」的东西加装饰,小夹具全绿、近上限文件才现形——元素比文本贵得多,先过秤再裹(2026-12-18 spec-028 D1 行内高亮)

- **症状**:并排对比的行内高亮初版给每个改动行的每一侧裹了三个 `<span>`(前段 / 变动段 / 后段)。小夹具(20 行)上守卫、截图、视觉终审全过;发版前按方案补压测——拿 0.8.41 源码另造对照构建,开一个 9900 行全改的文件(19800 行差异,恰在「两万行」界线内)——才量出:对比视图里元素 49,516 → 108,916,打开 1.7–2.0 秒 → 2.6–2.7 秒,渲染进程提交内存 0.70–1.07 GB → 0.84–1.70 GB。改成前段后段用裸文本节点、只留变动段一个元素后:69,316,1.8–2.5 秒,0.69–1.90 GB(对照 0.61–1.39 GB)。
- **机理**:每行都要渲染的改动,代价 = 行数 × 每行新增的节点数 × 单个节点的排版 / 样式成本;带样式的行内元素比文本节点贵一个量级。小夹具行数太少,这个乘积在小夹具上恒等于「量不出来」;界线内最大的文件才是用户可能打开的最坏情形(截断分支反而最安全:一行都不渲染)。
- **判据**:①改「每行都渲染」的东西,守卫里配一条**界线内最大**的夹具(本仓对比视图=git-suite 第四个实例 Stress,`git_diff_near_limit_*`),量三样:行数与标记数、打开耗时对上限、关掉后元素数回落;②装饰能用文本节点表达的别用元素,写完模板数一遍「每行多了几个元素」;③要对照数字就拿上一版源码另造构建(测试启动器会拒绝启动体验版,那道闸别绕),同机同夹具各开三次;④守卫的期望值按算法规则手算(这次末行 9899→9906 首位相同,裁剪后只剩后三位,我写成整个数而跑红)。
- **出处**:2026-12-18 spec-028 D1;数字=testing.md §4 0.8.42 条「压测」。同一次压测顺带量出的既有开销(近上限对比关掉后内存不马上归还)记 spec-028 §七 N1,未查根因(当晚 owner 说「这个也要解决」→ 当天查清,见 L68)。

### L68:量「关掉后有没有真释放」——强制回收后的残留不等于泄漏,先看自然时间线;Playwright 的 `locator.click()` 会替你攥着被点的元素(2026-12-18 spec-028 N1)

- **症状**:近上限对比(9900 行全改=19800 行差异)关掉后 12 秒内内存与节点不降;强制垃圾回收两次后 DOM 计数仍剩 12–20 万(空闲 665),看起来像「整棵树被什么东西攥着不放」,当天上午就照这个写进了汇报。真去查时分叉更乱:模拟点击关=放干净;换 Playwright 的真点击关=强制回收后仍剩 198,645 个节点、之后再开再关也不涨。
- **根因**:两件事叠在一起,都不是产品的毛病。①浏览器不会因为节点被摘掉就去回收——摘掉的树要等下一次完整回收,空闲页面上这一等是 10–30 秒(三轮一致:关掉后 10 秒仍在 723 MB,30 秒时 69–73 MB,节点 19.9 万 → 647),这不是泄漏;②Playwright 的 `locator.click()` 在它的可点性 / 命中检查环节留了一个对被点元素的引用(第一次点击留下、之后不涨),而节点之间「子 → 父、兄弟 → 兄弟」在引擎里是强引用——攥住关闭按钮一个,就等于攥住整棵对比树。同样走浏览器可信输入、但不经过 Playwright 定位机制的 `page.mouse.click(x, y)`、合成 `click()`、Esc 键、切到别的文件、切走侧栏面板,强制回收后都是 603–647 个节点。
- **修法**:量归还 = 开 → 关 → **不干预**,按 2 / 10 / 30 / 60 秒采样节点数(`Memory.getDOMCounters`)与渲染进程内存,最后再强制回收做对照;实验里关视图用合成点击或 `page.mouse`,不用 `locator.click()`;开的过程中数行数用 `getElementsByClassName(...).length`(不给任何元素建包装),别用 `querySelectorAll`。要定位「是谁攥着」再上堆快照(本批的诊断脚本在 testing.md §4 0.8.43 条记了做法)。
- **判据**:①见「强制回收后才降」先问「不干预它多久自己降」——10–30 秒内自己降 = 浏览器节奏,不是产品问题;②同一现象只有一种操作方式复现、而那种方式是测试工具特有的 → 先怀疑工具,换一种等价的真人操作再下结论;③给 owner 写「已知问题」之前,这一条没有自然时间线就不许写「不归还」;④顺带记三条量到的边界:靠分配内存去催回收无效(192 MB ArrayBuffer 毫无作用还多占提交内存;192 MB 数组只回收布局对象、节点不动);页面的 `window.gc()`(要给引擎加 `--js-flags=--expose-gc`)只收回约七成(720 → 235–255 MB,布局对象回收、节点数不动,180–380 毫秒);宿主侧强制回收(`HeapProfiler.collectGarbage`)才收干净(近上限对比停顿 0.55–0.7 秒,回到 647 节点 / 约 70 MB)。
- **出处**:2026-12-18 spec-028 N1 诊断(owner 看过 0.8.42 汇报后:「“特大的对比关掉后内存不马上归还” 这个也要解决。」);结论与选项记 spec-028 §七 N1,数字记 testing.md §4 0.8.43 条。

### L69:点了头才跑的长尾脚本会悄悄过期、它守的指标也跟着失守——跑前先单跑最轻一档当冒烟;计时区间里别混进脚本自己的活(2026-12-19 spec-028 C2 全量基准复跑)

- **症状**:全量基准脚本 2026-10-12 建成,到 2026-12-19 才第二次跑(中间 45 个版本)。开跑前通读一遍,三处早已过期:①按窗口标题**等值**找主窗——0.8.34 起标题带版本号,这一处永远超时;②停窗还用旧的 `window_of`——隐藏启动下会停到单实例哨兵窗(L42);③没有新鲜构建检查(L29)。不先修,一开跑就是 A 档「20 秒等不到窗口」、后面跟着全红,还得回头猜是脚本坏了还是产品坏了。第四处是跑起来才看出:A 档「前端就绪」的计时起点放在脚本自己的启动前准备之前(查体验版标记、走一遍源码看构建新不新、起一次 PowerShell 清场——这次实测这摊约 1.1 秒),所以 10 月表里「前端就绪 1150/917/1003 毫秒」有一截是脚本自己的;从进程启动起算的真实启动是 447–530 毫秒。而脚本修好之后,它 45 个版本没量的那条闸——空闲 CPU——当场没过(0.12 → 2.48 CPU·秒/60 秒),没人知道是从哪一版开始的。
- **机理**:「很少跑」和「没有守卫」是同一件事的两面。公共约定(窗口标题格式、找窗函数)改的时候,只有当时要跑的套件跟着改;全量基准、手动工具这类要 owner 点头才跑的脚本没人改,也没有任何东西会红——脚本坏了没人知道,脚本守的指标退了同样没人知道。计时口径那一处则是被测区间里混进了不属于被测对象的工作,数字单向偏大。
- **修法**:①改公共找窗 / 公共约定 → grep 全部调用点(含基准与手动工具),别只改眼前要跑的;②长尾脚本开跑前先单跑最轻最快的一档当冒烟(这次是 B 档,11 秒),绿了再放全量;③计时:准备工作放到起点之前,或另记一个「从进程启动起算」的口径——新旧口径都留(旧的对照旧表,新的才是真的),闸用新口径再判一遍;④长尾闸守的指标,在例行套件里配一条便宜的读数(哪怕只量 20 秒、阈值放宽),让它每个版本都被看一眼——这条要动例行套件,等 owner 定。
- **判据**:同上 ①–④。另:日志里的字眼不算证据——这次打包日志写着「Patching …exe with bundle type information: nsis」,我据此以为测试程序被改写、要去重新生成;扫字节才发现打包结束后已还原(标记 `__TAURI_BUNDLE_TYPE_VAR_UNK` 原样在,程序本身也不读它)。判断「某个产物现在是什么状态」,直接看那个产物的字节。
- **出处**:2026-12-19 spec-028 C2;数字 = testing.md §4「2026-12-19 T3 全量基准复跑」条;空闲 CPU 追测到哪、还差什么 = 同条末与 spec-028 §七 N2。

### L70:「每写一次文件看一眼进程表」数出来的只是碰巧活着的那几个——数「发生了多少次」的事要数事件,别采样状态(2026-12-19 spec-028 N3 连续改写时 git 进程数)

- **症状**:基准 E 档的闸「60 秒内 git.exe ≤ 150」10 月过(79)、12 月过(133),而真实数字是 **717 / 714**(两轮;每秒 12 个,这些 git 进程合计每分钟吃 11.7–13.6 CPU·秒 ≈ 单核两成)。脚本每写一次文件(~200 毫秒)才看一眼进程树、记下碰巧看见的 pid,而一个 git.exe 只活 20–80 毫秒——只抓到 24–29%。我拿 79 和 133 比,写出「涨近七成」,其实两个数都是残影;真正的问题(文件每变一批就立刻刷新一次 git,一次刷新起 3 个 git,刷新一个接一个)从这条通路写成那天起就在,闸从没看见过。
- **机理**:「起了多少个进程 / 触发了多少次」是事件数;隔一会儿看一眼系统,得到的是下限,而且这个下限占真实值的比例取决于进程能活多久(机器忙不忙、git 版本、杀毒扫描)——哪天机器闲一点、进程死得快一点,数出来的反而小,读起来像「变好了」。闸自己注释着「口径:轮询采样,为下限」,但没人把这个口径当回事,包括我。
- **修法**:①数事件:轮询系统进程表(`NtQuerySystemInformation`,一次约 5 毫秒),按 (pid, 创建时间) 去重,活过 5 毫秒的进程一个不漏——已做进基准 E 档(`children_created`),闸的上限按设计算(每秒 1 次刷新 × 3 个 git ≈ 210),不按采出来的数定;②产品侧:文件监视通路上刷 git 加节流(`refreshGitThrottled`,每秒至多 1 次、首次立即、末次不丢),修后实测 180 / 180,git 的处理器时间 2.8–3.3 CPU·秒;③顺手:E 档夹具每次开跑先 `git restore .`——同一天第二次跑会带着上一次改过的文件起跑,自己的「起步是干净的」那条闸必红(这次连红两轮才发现)。
- **判据**:①凡是「多少次」的闸,必须数事件;脚本里写着「轮询采样,为下限」的数只能当定性看,**两个这样的数不许相比**;②知道单次成本时做乘法:次数 × 单次成本才是真实负担(这次 715 × 约 17 毫秒 ≈ 每分钟 12 CPU·秒);③一个闸连续两个月「过」,而它守的行为其实很重——先怀疑闸的口径,再怀疑被测对象。
- **出处**:2026-12-19 spec-028 N3(owner:「已知问题与去处,列的几个都要处理」);数字记 testing.md §4「2026-12-19(晚)已知问题收口」条;修法在 `src/lib/stores/gitStore.svelte.ts` 与 `watcherStore.svelte.ts`;守卫 = vitest `gitStore.throttle.test.ts`(风暴用例:不节流 50 次 → 节流后 ≤ 12)+ 基准 E 档精确计数。

### L71:空闲耗电先抓线程的调用栈,再排嫌疑——「加载进来的可疑模块」不等于「在跑的代码」;ctypes 走栈三处会静默返回空(2026-12-19 spec-028 N2)

- **症状**:没人碰的测试实例空闲时每分钟 2.5–3.7 CPU·秒,时有时无。按「合理性」排的头号嫌疑是输入法模块(浏览器进程里唯一的非微软模块,而且是 11-28 新装的),二号是启动参数 `--disable-direct-composition`。两个都不在耗电的路径上:调用栈显示耗电的是浏览器主进程里的两个线程——主界面线程(消息循环)和界面自动化(UI Automation)组件自己的工作线程——只在**响应别的进程发来的请求**时才忙(RPC 服务端分派帧、`WM_GETOBJECT` 窗口消息处理、`UIAutomationCore`;忙的样本里没有一帧输入法模块)。耗不耗跟着「owner 当时是不是在自己的查看器窗口里干活」走:那会儿这台机器上有程序在用界面自动化接口读窗口,连藏着的测试实例也被读。
- **机理**:按合理性排嫌疑,挑出来的是最**显眼**的异常(一个外来模块),但「加载了」不等于「在执行」;只有调用栈能说出哪段代码在跑。而耗电落在浏览器进程的消息循环里,本身就在说「有人在敲我们的门」。
- **修法**:①对自己的实例做穷人采样器:`SuspendThread → GetThreadContext → StackWalk64 → ResumeThread`(恢复写在 finally 里),约 50 次/秒,每帧报「模块+偏移」,把样本分成「在等」与「在忙」,只汇总在忙的栈;②三处坑,每一处都表现为「样本 0 条」而不报错——x64 的 `CONTEXT.Rip` 在 0xF8(不是 0x100:R15 才是 0xF0 之后那个);`ADDRESS64.Mode` 在偏移 0x0C(Segment 后面垫 2 字节),不是 0x0A;`StackWalk64` 最后四个参数依次是(读内存例程 / 地址翻译例程 / **取模块基址** / **取函数表**),后两个写反它返回 FALSE 而 `GetLastError` 是 0;③先在自己的 Python 进程里起一个打盹的线程,把每一步的返回值打印出来验证原语,再去碰被测进程;④空闲 CPU 的闸把「我们的进程」(程序主体 + 页面渲染 + GPU)和「浏览器主进程」分开判——后者还要替别的程序服务。
- **判据**:①空闲耗电 → 按进程 → 按线程 → 调用栈,然后才轮到对参数 / 输入法下结论;②「唯一的外来模块」是线索不是结论;③跟着桌面上别的事情一起时有时无的耗电,在栈里出现我们的代码之前不算程序回归;④想从「谁被卡在跨线程发消息里」找发送方:内核等待原因 **13**(WrUserRequest)才是卡在 SendMessage 的线程,原因 6(UserRequest)是所有在 GetMessage 里闲着的窗口线程(这台机器上 3922 条),混在一起就没法看;⑤`UiaClientsAreListening()` 在这台桌面上整天都是 1,不能当判据。
- **出处**:2026-12-19 spec-028 N2;全账(时间线、栈、探针做法、是谁在读的最新状态)记 testing.md §4「2026-12-19(晚)已知问题收口」条。

### L72:量「关掉后有没有真释放」——页面 JS 堆是平的不代表没漏:画布位图不在堆里,要逐进程读原生内存、多轮看增量(2026-12-19 spec-028 N4 PDF 关后内存)

- **症状**:同一天上午对「PDF 关掉后多占的内存」的判读是「没有泄漏迹象(节点数只降不升、回到接近空闲)」;晚上换成逐进程读渲染进程的原生内存:100 页文字版每开关一次多留约 22 MB、线性(关后 60 秒比打开前多 104 → 126 → 148 → 172 → 193 MB,五轮),扫描版 172 → 383 MB。页面 JS 堆一直是 7.1–7.5 MB、DOM 节点每轮只多 5 个——两个最顺手的指标都看不见这 22 MB。
- **机理**:从页面上摘掉的画布(`<canvas>`)一直攥着位图(一张 100 页文字版的页在本机 DPR 2 下约 17 MB),直到浏览器下一次垃圾回收;空闲的查看器里没有足够的分配去触发回收(浏览器的回收按分配量触发,不看「有多少摘掉的对象在等」)。JS 堆指标量的是 V8 堆,不含位图;节点数只数节点,不数节点攥着的原生资源。另一处:PDF 引擎每开一次往页面字体表登记一个字体、关时不注销(实测 1 → 2 → 3 → 4)。
- **修法**:①释放路径上先把画布宽高设成 0(规范行为:位图当场释放),再清子节点——页离开渲染窗口 / 渲染途中发现页已被释放 / 组件卸载三处都做(`PdfViewer.svelte` 的 `dropCanvases`);②最后一个 PDF 页签关掉时,把第一个 PDF 打开之后多出来的字体从字体表删掉(`pdfEngine.ts`;字体表整页共用,别的 PDF 页签还开着时不能删);③量法:每个阶段逐进程读私有内存(按命令行里的 `--type=` 分角色),同一条开关路径至少五轮、每轮关后等 30–60 秒不干预,看的是「后一轮减前一轮」,不是「比打开前多多少」;④守卫写在 pdf-suite 末尾、跑在自己的新实例上(主实例跑到那时已揣着上 GB 的解码图像缓存,读数在 ±60 MB 里呼吸,第一次放进去就误红)。
- **判据**:①写「没泄漏」之前必须有多轮的逐进程原生内存背书,JS 堆和节点数不够;②逐轮等量增长 = 泄漏;增量逐轮放缓并封顶 = 缓存(扫描版修后 62 → 47 → 15 → 0,封顶在 +274 MB;是哪一层的缓存没查);③凡把大资源(画布 / 大图 / 视频帧)从 DOM 上摘掉,释放路径上要有一步把资源本身置空,不能只等 GC;④探针里加实验性的调试调用(如 `Memory.forciblyPurgeJavaScriptMemory`)要带超时、单独跑——那次它把整个探针卡死了十分钟,日志停在第三轮。
- **出处**:2026-12-19 spec-028 N4(owner:「已知问题与去处,列的几个都要处理」);数字记 testing.md §4「2026-12-19(晚)已知问题收口」条;守卫 = pdf-suite 末尾 `pdf_close_release_footprint_flat` / `pdf_close_release_drops_pdf_fonts`。

### L73:关掉的页签整套页面节点不放手——「每轮只多 5 个」是节点计数器的口径;第三方库的模块级槽位会替你攥着句柄

- **症状**:PDF 每开关一次,`Memory.getDOMCounters` 的节点数多 5、JS 堆平;换 `Runtime.queryObjects` 一数,强制回收后关掉的页签整套页面还活着(100 个页槽 + 工具栏按钮 + 右键菜单 + 画布,一份整套)。
- **根因**:每开一个 PDF 都把新建的后台线程交给 pdf.js 的模块级槽位 `GlobalWorkerOptions.workerPort` 保管;关的时候只 `terminate()` 线程、自己的变量置空,槽位没清。pdf.js 从不清它(只在下一次 `getDocument` 时替换)。线程对象活着 → 它的事件监听闭包 → 我们组件的作用域 → 页面节点。
- **修法**:`releaseEngineIfIdle()` 里 `lib.GlobalWorkerOptions.workerPort = null`(最后一个 PDF 页签关掉时)。
- **判据**:pdf-suite `pdf_close_release_dom_roots`(强制回收后游离的 PDF 页面根节点 ≤ 1 个编译模板;修前 101 个页槽)。找「谁攥着」用堆快照反向走引用链:排除调试会话自己创建的句柄(根边名含 `DevTools`)和节点自身的 DOM 子树(父子指针互相引用,最短路径会在这里打转),剩下的最短链就是真凶。探针陷阱:`Runtime.queryObjects` / `callFunctionOn` 返回的句柄自己会钉住对象,量完要 `Runtime.releaseObject`,否则下一轮的「涨」是探针造成的(这次探针自己的句柄就把一份放大成了三份)。
- **出处**:spec-028 N4 观察(2026-12-19 夜),0.8.45。

### L74:调试通道开着时,浏览器替调试器留每个响应体——自动化里量「关后内存还不还」会失真

- **症状**:扫描版 PDF 关后渲染进程每轮多约 57 MB、强制垃圾回收压不掉、约 200 MB 封顶;只调「读文件字节」这一个内部命令 9 次(不开任何页签)就 +186 MB。
- **根因**:自动化是通过浏览器调试接口(CDP / Playwright)连上去的;调试通道一开,内核为「取响应体」这个调试功能把每个响应体留在内存里(本机最多 10 块;块大小 = 响应体攒进翻倍扩容的缓冲区后的容量)。使用者平时没有调试通道,不留。
- **修法**:程序侧无可修。守卫写成「六轮后不再涨」(pdf-suite `pdf_close_release_scan_bounded`),不写「回到打开之前」。
- **判据**:量「关后有没有真释放」分两步:①带调试口量层——`Tracing.start`(内存明细类别)→ `Tracing.requestMemoryDump` → `Tracing.end`,**事件到 `Tracing.end` 才送来**;渲染进程那条事件在 `args.dumps.allocators`,大小是十六进制字符串;②起一个**不带调试口**的实例复测(预置状态文件恢复页签,改文件触发重读,只用 psutil 读内存)。本次:带调试口 6 次重读 +110 MB 且 75 秒不还;不带 +52 → −52 MB。另一层 `cc/image_memory/…/at_raster`(可丢弃内存)是合成器的光栅图像缓存,有上限、内存紧张自动让出,同样不是应用能清的。
- **出处**:spec-028 N4 观察(2026-12-19 夜)。

### L75:「不显示窗口」不等于「不拿焦点」——测试实例抢前台,靠守卫才看得见

- **症状**:后台哨兵记前台窗口时发现:每个测试实例启动约 0.5 秒后,前台窗口就变成它的**不可见**主窗口(`GetForegroundWindow` 返回测试进程),实例退出才还回去——owner 的编辑器在这期间失焦。
- **根因**:窗口配置里「创建时聚焦」(`focus`)缺省为 true,测试模式只跳过了 `show()`;WebView2 创建完成时把焦点交给了这个不可见窗口。另一条:第二个实例启动时 single-instance 回调无条件 `show()+set_focus()`(更新套件模拟「更新后重启」时会走到),隐藏实例的窗口真的在屏上弹出来并抢前台。
- **修法**:`tauri.conf.json` 主窗口 `"focus": false`(正常启动靠 `show()` 照常拿焦点);single-instance 回调在 `AIV_HIDDEN=1` 时直接返回;`aivlaunch.park_offscreen` 先给窗口加 `WS_EX_NOACTIVATE`;`aivlaunch.watch_foreground(proc)` 每次启动后盯 6 秒前台归属,phase3 / pdf-suite 断言 `foreground_violations()` 为空。
- **判据**:零打扰要量「前台窗口归谁」,不是量「窗口可见不可见」。判「线程卡在跨线程发消息」用内核等待原因 13(`WrUserRequest`;自测:超时 3 秒的 `SendMessageTimeout` 全程 13;空闲的界面线程是 6)。
- **出处**:spec-028 N5(2026-12-19 夜),0.8.45。

### L76:测试工具留下的临时文件没人清——两天攒到十万个

- **症状**:`%TEMP%\aiv-bench` 105,441 个文件(基准每次重建夹具、从不删),套件的状态文件与夹具目录 33 项。
- **根因**:套件只在**下次启动**时删自己的旧状态文件,退出时不删;基准从不删夹具。
- **修法**:基准退出时 `clean_bench_fixtures()`(清夹具与状态文件,只留 results.json);`aivlaunch.sweep_temp()` 注册 atexit 清 `%TEMP%\aiv-*`(排除 aiv-bench),phase3 / pdf-suite / update-watch 已接。
- **判据**:新写探针 / 套件,临时路径一律 `aiv-` 前缀并调 `aivlaunch.sweep_temp()`;跑完的探针记完账就删。清理本身不设问句(owner 2026-12-19:「我的原则就是没用的全部都删掉,你老问我这些问题干什么呢」)。
- **出处**:spec-028 N6(2026-12-19 夜)。

### L77:认「谁在读我们的窗口」靠绊线不靠栈——等待状态无特征、调用栈藏得深、读的人还受系统保护;线程表的 CPU 时间按 15.6 毫秒一档跳

- **症状**:空闲耗电查了一天(2026-12-19 → 12-20):两个哨兵按「等待原因 13 / 17 的出现率」做忙闲对比,零命中;靠调用栈当场认读者的猎手连写三版,连自己安排的已知读者都认不出;账上还凭「我们自己栈里没有输入法模块」把输入法排除了——**排错了**。
- **查清的事实**(都是正控实验:读者 = 自己起的 PowerShell 界面自动化客户端,读自己的诱饵实例):
  1. 读者等我们回话时,线程状态 / 等待原因与任何空闲界面线程一样(都是「等消息」);按等待状态做对比分不出它。
  2. 栈能认但不好认:UIAutomationCore 帧在托管(.NET)客户端里藏在 10 帧以外、调用还分在两三个线程上;读一次只忙几十毫秒,等「发现忙」再采样(每拍 100–170 毫秒)早就过去了。跨进程读线程起始地址(`NtQueryInformationThread` 类 9)返回「拒绝访问」。
  3. 量具:系统进程表里线程项的 CPU 时间按 15.6 毫秒一档累加(量出来全是 15.62 的倍数,一次界面改动量成 0);进程项的「周期数」(结构偏移 `+0x18`,进程号在 `+0x50`)按周期计,最小非零增量约 1 万周期——量小动作、比忙闲只能用它。
  4. 「谁的 CPU 跟着我们的浏览器一起涨」(每 25 毫秒读进程表,我们的浏览器本拍 ≥ 1 毫秒记忙拍,对每个别的进程比忙拍 / 闲拍均值,Welch t)能认出已知读者(12.0 vs 4.3 毫秒 / 拍,t ≈ 9.5,两次),但对一直在忙的程序不灵(方差大,t 上不去)。
- **定案的一招 = 绊线窗口**:自己建一个与真窗口同类名(`Tauri Window`)、同标题的假窗口(`WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE`、放屏外——不上任务栏、不进 Alt+Tab、不抢焦点),窗口过程一收到 `WM_GETOBJECT` / `WM_GETTEXT` 这类查询就先给监视线程发信号,再 `sleep` 150 毫秒才回话。任何程序要用界面自动化读别的进程的窗口,第一步都是跨线程 `SendMessage`,发的一方在回话前一直卡着(线程状态 Waiting / 原因 13)——监视线程在这 150 毫秒里读线程表,和建窗前拍的基线一比,**新卡在「跨线程发消息」上的那一个线程就是读者**;「打不开它的进程」(受系统保护)这个事实本身就是答案的一部分。7 次建窗 7 次都在一秒内被读,记录到发信线程的 5 次都是它;换成无关标题的对照窗口同样。
- **结论(spec-028 N2)**:读窗口的是通义输入法的界面客户端进程 `QianwenIMEUiClient.exe`——见新窗口就先读一遍(6 条查询约 0.9 秒),持续读只跟着「窗口在前台」走;测试实例以前启动就抢前台(教训 L75),所以基准的空闲档也被它读。我们自己这边的调用栈里永远不会有输入法模块,**不能据此排除输入法**。
- **另一条**:想知道「是不是有程序盯着我们的界面变化来读」,做刺激—反应实验(界面变 N 次 + 等量空调用对照):全机器没有任何进程跟着动——读者是主动来读,不是被界面事件唤醒;一次界面改动自身只花 1.6–6.4 毫秒。
- **出处**:spec-028 N2(2026-12-19 夜 → 12-20 夜);全账 testing.md §4「2026-12-19(夜)」条 ④ 行。

### L78:「画布元素在」≠「画出来了」——守卫数元素不看点,两种白纸从全绿的守卫底下走了一个多月;引擎的外置组件要应用自己带

- **症状**:owner 2026-12-21 带截图报三条:一份 17 页的扫描件(PDF)全白;不管什么 PDF 一打开都白、拖滚动条向下才出内容;那份扫描件怎么拖都没用。此前 PDF 守卫 32 条全绿,发版照常。
- **两条根因(都有对照实验,spec-029 §一)**:①**调度**——打开后约 17 毫秒内渲染被触发 3 次(首次布局 / 滚动观察器初次回调 / 缩放从 100% 变适宽),后一次取消前一次在途绘制,**被取消的在收尾时调用「释放整页」**:顺手取消后继任务、清掉后继画布,之后没有任何东西再触发——白到下一次滚动。自 0.7.8(提交 4566df3)起就在。②**外置组件**——引擎(pdf.js 6)解码 JBIG2 / JPEG2000 用随包的 WASM 组件、读中日韩字符表用 `cmaps/*.bcmap`,要调用方用 `wasmUrl` / `cMapUrl` 指路;我们从立项起只调 `getDocument({ data })`。缺了不抛错:控制台一串 warning,画布全白、文字层照建。浏览器外同一份文件:不给位置 0 墨点,给了 1324 / 1661。
- **为什么守卫一直是绿的**:守卫只断言 `canvases >= 1`——第 1 页总有画布;从没读过画布上的像素;夹具里从来没有 JBIG2 / JPEG2000 样本(现有扫描夹具是普通 JPEG)。「元素在」这个代理比「用户看到了」窄,两种白纸都从缝里走过去了(同型:L44 字形、L66 权限边界)。
- **为什么时间上可疑却不是回归**:0.8.44 刚动过 PDF(关页签释放画布),报障紧跟其后——按提交史核对,两条都不来自那次改动。时间相邻不是因果。
- **修法(spec-029,0.8.46)**:调度改成「一页一次只认一个绘制」——在途登记 = 页 → 这次绘制(任务 + 自己的画布 + 缩放),任何 await 之前登记;每个 await 之后核对「还是不是我拥有这页」;失去所有权的**只释放自己那张画布**、静默退出;只有「仍是我、且真失败」才释放整页。重复触发从此是空操作。外置组件:构建时从引擎包拷两个解码组件 + 字符表进输出目录(清单只住一处,vitest 守名单),`getDocument` 传位置。守卫改成读像素(每 97 个像素抽 1 个,非白计墨)+ 全程不滚动 + 等采样连续不变再判;三个手拼的合成夹具各守一条通路;新守卫先在未修的 0.8.45 构建上跑红(6 条全红)再转绿。
- **规矩**:①凡断言「画出来了 / 显示出来了」——读像素,不看元素在不在;②集成第三方库,拿它的官方示例配置逐项核「外置资源给齐了没」——缺了只报 warning 的那类最阴;③「取消在途任务」的收尾只许收自己的东西(所有权判据),不许调用「释放整页」这种替别人做主的函数;④修守卫之前先让守卫在旧构建上红。
- **出处**:spec-029(2026-12-21);全账 testing.md §4 0.8.46 条;pdf-guide §2.5 / §2.6 / §4.8 / §5 第八轮。

### L79:Svelte 5 的卸载清理跑的时候,模板登记的表已经是空的——顶层 effect 推迟到挂载后才创建、按创建顺序拆;逐元素的释放要写在元素自己的 destroy 里

- **症状**:0.8.44 给 PDF 查看器加了「关页签时把在屏画布宽高置零」(位图同步归还,不等垃圾回收),守卫全绿。2026-12-21 做 spec-029 的内存账时用对照实验一量:关页签前把 3 张画布(合计 44 MB 位图)的引用存在 window 上,关完再读——宽高原样,一张都没清零。
- **根因**(读 Svelte 5.57.1 源码坐实):`onMount` 与组件顶层的 `$effect` 都是 `user_effect`,**在还没挂载的组件里会被推迟到挂载之后才创建**(`user_effect` 里的 `defer`);模板(含 `use:action` 的 effect)先创建。销毁按创建顺序拆(`destroy_effect_children` 从 `first` 顺着 `next`),所以模板里的页槽先销毁——`use:registerSlot` 的 destroy 把 `slots` 表清空——卸载清理随后才跑,它那句 `for (const host of slots.values()) dropCanvases(host)` 遍历的是空表。那段代码从写下那天起就是空转。
- **为什么守卫没发现**:三条关后释放守卫都是「先强制回收、再读内存」——分不出「关的那一刻就还了」和「被后来的回收收走了」;强制回收本身替产品把画布收了。
- **修法**:清零挪到页槽自己的 destroy 里(`registerSlot` 的 `destroy`:`dropCanvases(el)` 再 `slots.delete`)——页槽没了,里面的画布当场清零,不依赖清理顺序;卸载清理里那句循环删掉。守卫 `pdf_close_zeroes_on_screen_canvases`:关之前把在屏画布的引用存在 window 上(回收收不走),关完读宽度,必须全是 0。红控 = 同一构建上的对照实验(修前 1942×2748 / 1359×2091 ×2 原样;修后见 testing.md 0.8.46 条)。
- **规矩**:①Svelte 5 里凡是「卸载时释放挂在元素上的资源」,写进那个元素自己的 action destroy,别写在 `onMount` 的清理函数里靠一张登记表找;②量「释放」的守卫要**攥住引用越过释放点**再读——凡靠强制回收读数的守卫,都证不到「当场释放」;③量内存的探针自己别留句柄:`wait_for_selector` 返回的元素句柄不 dispose、`locator.click()` 都会钉住被测对象,这一轮曾把「每轮 65 MB」算到产品头上(L68 同型)。
- **出处**:spec-029(2026-12-21,内存账时查出);全账 testing.md §4 0.8.46 条。
