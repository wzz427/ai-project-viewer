# SPEC-025-项目页签等宽(每格 160px,超长省略号,悬停显示完整名称;两条标签条藏滚动条+滚轮横滚)

> 状态:见 specs/INDEX.md 那一行(唯一真值,本页不抄)
> 创建:2026-12-05;owner 截图需求(2026-12-05「我想把顶部标签栏改成等宽样式…1. 标签宽度统一…2. 超过宽度显示省略号 3. 悬停能完整显示标题名称」)+ 方案确认(同日「页间宽度按 160px,其他的按你的推荐,开工吧」)——A2 开工门已过。

## 〇、值不值得做(两栏三出口)

- 好处:顶栏项目标签 owner 每次开软件必看。现状 7 个标签宽 103–172px 参差(2026-12-05 只读直连 owner 运行中实例实测,窗口 1280px);改后全部 160px。长名显示省略号不再撑宽;悬停提示第一行是完整项目名(现状只有路径,看不到完整名称)。影响 owner 100% 的使用时刻。
- 代价:纯前端——两个标签条组件 + Update 按钮一条样式 + 一个共享函数 + app.css 一条规则;Rust 零改动。内存账:零新增常驻(两条标签条各挂一个随元素生灭的 wheel 监听,无状态、无缓存)。可能碰坏什么:拖拽换位 / 加号菜单定位 / Update 按钮位置 / git 状态图标(由 recent-suite、acceptance-r3、update-watch-suite、git-suite 既有守卫看住);文件条藏滚动条后溢出页签的可达性(由滚轮横滚补上,并用守卫钉住)。
- 判:值→做(owner 增量需求,方案已确认)。

## 一、Pre-Draft 结论

- 核心选择题(2026-12-05 owner 原话「页间宽度按 160px,其他的按你的推荐,开工吧」;「页间」=页签):

| # | 选择题 | 推荐 | owner 拍板 |
|---|---|---|---|
| ① | 标签宽度 | 168px(ListeningMaster 加粗 94px 也放得下) | **160px**——代价:名字区 87px(带 git 图标)/107px(不带),ListeningMaster(91–94px)、AgentCopernicus(99–101px)显示省略号;QuantTrading 加粗 81px 放得下 |
| ② | git 状态图标位置 | 右对齐(名字与图标之间留白) | **按推荐** |
| ③ | 文件页签行要不要也等宽 | 不动(不等宽) | **按推荐** |
| ④ | 文件条横向滚动条 | 隐藏 + 鼠标滚轮左右滚动 | **按推荐** |

- 标杆对照:浏览器 / VS Code 页签——先等比收缩、到内容下限后整条才滚动;本项目同款(收缩区保持等宽)。滚动条隐藏与 VS Code 一致,也是本项目 0.7.18 已定做法。
- **界面确认**:效果图(现状 / 160px 两版图标位置 / 168px / 10 个项目收缩态)已呈 owner,2026-12-05 owner 以上述原话确认。
- 顺带查清的旧账:0.7.18「拖页签冒黑线」修复明文记了**三处** `scrollbar-width: none`(视口 html + 项目条 + 文件条),但那次提交(1078c9c)只含文档与版本号,**CSS 从未入库**,源码至今没有——owner 这次截图里文件条下的滚动条即其回归。本轮三处全部恢复,并补常驻守卫。

## 二、需求正文(R 编号;使用者视角)

| R# | 需求(使用者视角) |
|---|---|
| R1 | 顶部项目标签条里每个标签一样宽(160 像素,含右侧分隔线);"QuantTrading"这个长度的名字完整显示,不被截断 |
| R2 | 名字放不下时,末尾显示省略号(…),标签不被撑宽;头像和 git 状态图标(●/✓)始终完整,不被挤压 |
| R3 | 鼠标悬停在任一项目标签上,提示第一行显示完整项目名(即使标签上被省略),第二行显示项目文件夹的完整路径 |
| R4 | git 状态图标贴在标签右侧;没有状态图标的项目,标签同样宽 |
| R5 | 标签总宽度超过窗口时,所有标签等量变窄(保持等宽),"+"按钮和 Update 按钮始终完整可见;窗口够宽时回到 160 |
| R6 | 文件页签行外观与行为不变(不等宽、长名省略号、悬停显示路径) |
| R7 | 两条标签条都不再显示横向滚动条;标签超出可显示范围时,鼠标在标签条上滚动滚轮即可左右滚动查看(滚轮向下=向右) |
| R8 | 标签条没有可滚动内容时(或已滚到头),滚轮不被拦截、无副作用 |

**反例规则**:不改文件页签行的宽度规则;不新增设置项、不新增快捷键(owner 从不用快捷键;滚轮是鼠标操作,非键盘路径);不新增常驻内存;不改变拖拽换位、右键菜单、"+"菜单、Update 按钮的行为;不动 Rust。

**穷尽性清单**:
- 状态:名字短 / 恰好放下 / 超长;常规字重(400)与激活加粗(600);中文名;带 git 图标(干净 ✓ / 脏 ●)/ 不带。
- 触发:悬停、滚轮(竖向)、Shift+滚轮、触控板横向手势、拖拽换位、点标签切换激活。
- 边界:0 个项目(空白欢迎页,无标签条)、1 个、7 个(收缩区下限内)、10 个(收缩区)、30 个(溢出区);窗口从 1280 拉到最小宽 960。
- 跨场景一致:两套主题(paper / glacier);界面语言 English / 简体中文(提示内容是项目名与路径原样,不受语言影响)。
- 持久化:N/A(纯展示,不写入任何状态)。撤销:N/A。错误:N/A(无 IO)。首用:N/A(无新交互入口)。加载:N/A(同步渲染)。

## 三、验证标准(V 编号;可判定,直接变测试用例)

| V# | 对应 R | 什么样算对(可判定) | 自动/人工 |
|---|---|---|---|
| V1 | R1 | e2e(独立实例,3 个项目):所有项目标签宽度极差 <0.5px;条未溢出时每个 160px(±0.5) | 自动 |
| V2 | R1 | e2e:名为 QuantTrading 的标签,未激活(400)与激活(600)两态均不截断(`.tab-name` scrollWidth ≤ clientWidth+0.5) | 自动 |
| V3 | R2 | e2e:超长名标签 `.tab-name` 计算样式 `text-overflow: ellipsis` 且 scrollWidth > clientWidth;DOM 文本仍是完整名;该标签头像盒 20×20(±0.5)、状态图标 svg ≥11×11 | 自动 |
| V4 | R3 | e2e:每个标签 `title` 属性 == `名字 + 换行 + rootPath`(逐个全等);超长名标签首行仍是完整名 | 自动 |
| V5 | R4 | e2e:带图标标签——图标右缘到标签右缘 13px(12 内边距 + 1 分隔线,±0.5),名字盒宽 87px(±0.5);不带图标标签名字盒宽 107px(±0.5);两者标签同宽 | 自动 |
| V6 | R5 | e2e(独立实例,10 个项目):全部等宽且每个 = min(160, (条宽 − + 宽)/10)(±0.6);条未溢出(scrollWidth ≤ clientWidth+1);"+"与 Update 完整落在条的可视范围内;超长名仍省略号、头像图标不压 | 自动 |
| V7 | R6 | e2e:文件页签计算样式与改前一致——`.file-tab` max-width 160px、flex-shrink 0;`.file-tab .name` text-overflow ellipsis;悬停 title == 相对路径 | 自动 |
| V8 | R7 | e2e:html、项目条、文件条三者计算样式 `scrollbar-width` 均为 `none`;文件条溢出时高度 == 28px(无滚动条占位);可信滚轮(CDP `mouse.wheel` 竖向 deltaY>0)使文件条 scrollLeft 增大,deltaY<0 回落;项目条在溢出实例(30 个项目)同样成立 | 自动 |
| V9 | R8 | e2e:未溢出的条上派发 cancelable WheelEvent → `defaultPrevented == false` 且 scrollLeft 不变;溢出的条上 → `defaultPrevented == true` 且 scrollLeft 变化;deltaX 手势(Shift+滚轮/触控板)不被拦截 | 自动 |
| V10 | R1–R7 | 双主题(paper / glacier)×(3 标签含超长名与激活态 / 10 标签收缩态)截图经视觉模型终审:等宽、省略号、图标右对齐、无滚动条、无重叠裁切 | 自动(视觉终审) |
| V11 | R1–R7 | owner Update 后看顶栏:等宽;长名省略号;悬停两行提示;文件条下无滚动条 | 人工 |

## 四、技术实现方案

- 模块拆分 / 动哪些文件:
  - `src/lib/components/ProjectTabs/ProjectTabs.svelte`:`.tab` 基准宽 160 + 可收缩;`.tab-name` 占满剩余、可省略号;`.add` 不收缩;条藏滚动条 + 挂滚轮横滚;`title` 改名字+路径。
  - `src/lib/components/ProjectTabs/UpdateButton.svelte`:`.update-btn` 不收缩。
  - `src/lib/components/ProjectTabs/FileTabs.svelte`:条藏滚动条 + 挂滚轮横滚(其余不动)。
  - 新增 `src/lib/services/tabStripScroll.ts`:`wheelScrollsX(e)`(两条共用,DOM 函数,vitest 为 node 环境不覆盖,由 e2e V8/V9 守)。
  - `src/app.css`:`html { scrollbar-width: none }`(0.7.18 三处之一)。
  - 守卫:`scripts/e2e/phase3-suite.py` 末尾新增独立实例段(三个实例:3 项目 / 10 项目 / 30 项目,各用独立状态文件与 CDP 端口,不干扰主实例既有守卫)。

### 决策依据(后续翻案只翻这节)

| 结论 | 理由 | 当时排除了什么 | 为什么排除 |
|---|---|---|---|
| D1 `.tab { flex: 0 1 160px }` + `.tab-name { flex: 1 1 auto; min-width: 0 }` | 一个基准宽 + 同一收缩系数 = 等宽:有余量恒 160;不够时每格让出同样像素仍等宽。名字 `flex: 1` 占满剩余 → 状态图标自然靠右,无图标时名字区同宽 | `width: 160px` 不可收缩;`flex: 1 1 0` | 固定宽很早就溢出成滚动(且溢出后 + / Update 随条滚出视野);`1 1 0` 在有余量时把标签拉宽,不再是 160 |
| D2 收缩下限 = 显式 `min-width` = 页签骨架 73px(内边距 12×2 + 分隔线 1 + 头像 20 + 间距 8×2 + 状态图标位 12;由 `.project-tabs` 上的四个尺寸变量 `--tab-pad/--tab-gap/--tab-avatar/--tab-icon` 算出,改尺寸下限自动跟),每个标签同一个值 | 两个实测事实:① flex 项的自动最小值是它的内容(未省略的完整名字),长名永远缩不下来——下限必须显式给;② 写成 `min-width: 0` 等于没有下限——30 个项目时每签被压到 39px,比自己的头像还窄(守卫 `spec025_overflow_tabs_equal_at_content_floor` 当场拦下,改为骨架下限后转整条滚动)。下限不分有无图标,保证溢出时仍等宽。溢出越晚越好:条一旦滚动,+ 与 Update 会随条滚出视野(既有结构,不在本轮改) | 不设显式下限(靠浏览器的内容下限);`min-width: 0`;可读下限(如 104px)+ 提前转滚动 | 前两者实测不成立;后者把 + / Update 藏得更早,功能损失比名字变短更重 |
| D3 悬停提示 = `名字\n路径`,原生 `title` | 原生提示支持换行;零组件、零常驻、零新 i18n 键;名字未截断时首行略冗余,可接受 | 仅截断时才显示名字行;自绘 tooltip 组件 | 前者要逐标签量截断态并随窗口重算(新增常留状态);后者引入新浮层、定位与主题分支 |
| D4 滚轮横滚 = 共享 `wheelScrollsX`,两条都挂;不可滚或已到头不拦截;deltaX 手势交还浏览器 | Chromium 对"只能横向滚动"的容器不响应普通竖向滚轮(2026-12-05 实测:scrollLeft 不动,仅 Shift+滚轮 / 触控板 deltaX 能滚),藏滚动条后必须补,否则鼠标用户够不到被遮住的页签 | 只藏滚动条不补滚轮;只给文件条补 | 前者可达性比现状倒退;后者项目条同样会溢出(30 个项目实测) |
| D5 滚动条隐藏恢复 0.7.18 三处(html / 项目条 / 文件条)并补常驻守卫 | 那次修复只落文档未入库,两个月无人发现;补会红的守卫才防再漂(AGENTS「复述的事实会漂→补守卫」) | 只藏文件条(仅修 owner 截图里那一处) | 项目条与视口同属那次修复,只修一处是补丁 |
| D6 文件页签行不等宽(owner 拍板 ③) | 文件名长短差异更大、出现频率更高,等宽会多截断或少放 | 文件行也等宽 | owner 选不动 |
| D7 `.add` / `.update-btn` 各加 `flex-shrink: 0` | 收缩区里 + 的图标、Update 的文字不能跟着标签被挤 | 不加 | 默认 `flex-shrink: 1` 会把 + 压扁(效果图实测) |
| D8 页签名字在名字区内**居中**(不改成贴头像左对齐) | 页签是 `<button>`,浏览器默认文字居中;名字区按内容收缩时看不出,等宽后名字区占满剩余空间才显形。与 owner 确认的效果图排法一致;2026-12-05 已把「居中 vs 贴头像左对齐」的真实截图对比呈 owner,原话「已经更新了,就这样吧」=保持现状。已知代价:头像到名字的间距随名字长短在 8–27px 间变化 | 贴头像左对齐(`.tab-name { text-align: left }` 一行) | owner 看过对比后选保持;**未经他点头不许再改** |

**同一条依据已同步写进它管的那段代码的头注释。**

## 五、测试覆盖矩阵(Draft→Ready 硬产物)

> 守卫全部住在 `scripts/e2e/spec025_tabs.py`(可单跑;phase3-suite 末尾自动调用)。
> **2026-12-05 全档:phase3 连跑 ×3 均 188 PASS(原 170 + 本模块 18);单跑 18/18 同绿;视觉终审 8/8 PASS。**

| R# | V# | 测法 | 所需夹具 | 状态 |
|---|---|---|---|---|
| — | — | 附带:`git_indicator_lands_without_activation`(未激活项目的 git 图标启动即到,见 §六) | 3 项目实例,点之前先断 | ✓ 修前不过/修后 PASS |
| R1 | V1 | `spec025_tabs_equal_width` / `spec025_tab_width_160` | 独立实例:%TEMP%\aiv-p3-tabs\three 现造 | ✓ 160/160/160 |
| R1 | V2 | `spec025_ruler_name_fits_normal_and_active` | 同上(QuantTrading 激活=加粗) | ✓ 加粗/常规均不截断 |
| R2 | V3 | `spec025_long_name_ellipsizes` / `spec025_avatar_and_status_not_crushed` | 同上(AgentCopernicus 超长名) | ✓ 省略号;头像 20×20;图标 12×12 |
| R3 | V4 | `spec025_hover_title_name_then_path` | 同上 | ✓ 三签 title 全等 |
| R4 | V5 | `spec025_status_icon_right_aligned` | 同上(两仓带图标/一夹不带) | ✓ 图标距右缘 13;名字区 87/87/107 |
| R5 | V6 | `spec025_many_projects_shrink_equally` / `spec025_squeeze_ellipsizes_keeps_avatar` / `spec025_squeeze_keeps_plus_and_update` | 独立实例:10 个项目 | ✓ 每签 117.02(=可用宽/10);条不滚动;+ 与 Update 在条内 |
| R6 | V7 | `spec025_file_tabs_unchanged` | 3 项目实例预置 14 个长名文件页签 | ✓ max-width 160/flex-shrink 0/省略号/title=相对路径 |
| R7 | V8 | `spec025_scrollbars_hidden` / `spec025_file_strip_wheel_scrolls` / `spec025_overflow_tabs_equal_at_content_floor` / `spec025_project_strip_wheel_scrolls` | 同上;30 项目实例 | ✓ html/项目条/文件条均 none;文件条高 28;可信滚轮 0→200→0;30 签各 73px 后整条滚动、滚轮可滚 |
| R8 | V9 | `spec025_wheel_not_hijacked` | 同上两实例 | ✓ 不可滚/已到头/横手势三态均不拦截 |
| R1–R7 | V10 | `AIV_SPEC025_SHOTS=<目录>` 下单跑 spec025_tabs.py 出 8 图(paper/glacier × 3 签/10 签 × 全窗+顶带),视觉模型逐张终审 | 同上 | ✓ **8/8 PASS**(2026-12-05 逐张看图:等宽/省略号/图标右对齐/三条无滚动条/无重叠裁切均成立)。备注:名字在名字区内**居中**——与 owner 确认的效果图排法一致,头像到名字的间距随名字长短在 8–27px 间变化;「改为贴头像左对齐」只差一行样式(`.tab-name { text-align: left }`),对比图已呈 owner,2026-12-05 定:保持居中(见 D8) |
| R1–R7 | V11 | owner 升级 0.8.37 亲验 | owner 真实项目 | ✓ **owner 验收通过**(2026-12-05 原话「已经更新了,就这样吧」;只读实核:安装目录 exe 版本串 0.8.37、0.8.36 absent) |

## 六、变更与验收记录

| 日期 | 跃迁/变更 | 产物(矩阵/自检/验收原话) |
|---|---|---|
| 2026-12-05 | Pre-Draft → Draft → Ready → InDev:owner 原话「页间宽度按 160px,其他的按你的推荐,开工吧」;Draft→Ready 自核:R/V 与需求原话三条逐条对上(R1↔需求 1、R2↔需求 2、R3↔需求 3;R4–R8 为已确认的推荐项与配套),决策表 D1–D7 齐,无疑问挂账 | 本页 |
| 2026-12-05 | **施工毕,未发版(压缩停点)**。代码:`ProjectTabs.svelte`(等宽 160/骨架下限/省略号/图标右对齐/title=名称⏎路径/藏滚动条/滚轮横滚)、`FileTabs.svelte`(藏滚动条/滚轮横滚)、`UpdateButton.svelte`(不收缩)、新 `services/tabStripScroll.ts`、`app.css`(html 藏滚动条);版本三处已 bump 0.8.37(+Cargo.lock)。守卫:新 `scripts/e2e/spec025_tabs.py` 18 条并挂进 phase3 末尾;`aivlaunch.main_window_of`(按 pid+标题前缀找真主窗,L42)。**顺手修三件**:①守卫照出「未激活项目页签启动后无 git 图标」——`gitStore.projectGitState` 新建对象后原样返回,而 `$state` 仓读回的是代理,二者永不相等→`fetchInto` 的身份核对把每个项目**第一次**取数丢弃(只有激活项目靠切入时的二次取数恢复);磁盘核对 owner 的 MyProxy(3 处)/WordsStudy(116 处)有未提交改动却不显示 ●;修=新建后从仓读回;对照:守卫修前不过、修后 PASS;②本轮自己引入又当场改掉:`min-width: 0` 让 30 签压到 39px,改显式骨架下限 73px(见 D2);③两个失效测试脚本修复:`acceptance-r3.py` 指向迁移前旧路径且自起进程(改仓内路径+走 aivlaunch.launch)、`visual-check-014.py` 按旧标题精确匹配且用已退役主题名 light/dark(改 main_window_of + paper/glacier)。另:`debugHook` 快照新增每项目 git 状态(status/error/loading)。 | 已跑:check 0/0、`spec025_tabs.py` 单跑 18/18 PASS。**未跑**:vitest 复跑(gitStore 改动前 183/183)、phase3 ×3、recent-suite、acceptance-r3、git-suite、update-watch-suite、watcher-freeze-guard、visual-check-014、截图终审。**未做**:发 0.8.37、testing/architecture/lessons/V1.5 记账、提交与备份推送之外的收口。清单=docs/wrap-todo.md |
| 2026-12-05 | **InDev → InTest:全档绿 + 视觉终审 → 0.8.37 已发体验渠道**(owner 说「继续」后照 wrap-todo 清单 1→9 收口)。全档=check 0/0、vitest 183/183、phase3 **188 PASS×3 连跑**、recent 21/21、acceptance-r3 8/8(修复后首跑通过)、git-suite 33/33、update-watch 4/4、watcher-freeze-guard PASS(83 次采样 0 次无响应)、visual-check-014 出图 8 张(修复后首跑通过);未跑 pdf-suite/cargo/benchmark(未触其域、Rust 零改动、须 owner 批)。视觉终审 8/8 PASS(V10)。发布核对:exe UTF-16 含 0.8.37、不含 0.8.36;update.json 275B 无 BOM;owner 运行中的 0.8.36 Update 按钮当场点亮(只读直连核对)。**补测边界**(1280px 窗口,隔离实例):owner 现有 7 签各 160,AgentCopernicus 与 ListeningMaster 省略号;第 8 签起每签 146px、QuantTrading 也开始省略号;16 签(各 73.1px)不滚动;17 签起整条滚动(Update 基本滚出视野,+ 仍可见)。**待 owner**:V11 亲验(悬停提示须亲手看);定一件事——名字居中(现发)还是贴头像左对齐(对比图 `%TEMP%\aiv-p025-names\tab-name-centered-vs-left.png`);旧问题——发布脚本要不要加「源码有未提交改动就拒发」的闸 | 测试账=docs/testing.md §4 0.8.37 行;教训=lessons L52–L54 |
| 2026-12-05 | **InTest → Done:owner 验收通过**(原话「已经更新了,就这样吧」)。只读实核:安装目录 exe 版本串 0.8.37(0.8.36 absent),运行中实例 17:28 重启。同句定 D8(名字保持居中),`.tab-name` 头注释写明「居中是有意的」;对比图目录已清理。**不属本 SPEC 的遗留**:发布脚本要不要加「源码有未提交改动就拒发」的闸,仍待 owner 定(出处 docs/handoff.md §一、lessons L54) | 验收记录=本行;INDEX 同步 Done |
| 2026-12-05 | **追记(不属本 SPEC)**:上一行挂的旧问题——发布脚本要不要加「源码有未提交改动就拒发」的闸——owner 当日回「加」,已加进 `scripts/publish-experience.ps1`(构建前查未提交的构建输入,文档不查;`-CheckOnly` 只查不构建)并自测通过(三种未提交形态拒发 / 文档脏放行 / 不带开关实跑到同版本拒发止,updates 目录未动);工具改动,未发版 | 全账=docs/testing.md §4「发布前源码闸」;规矩=doc-routes.md「要发布体验版了」行 |
