# handoff —— 现在在哪 + 上一段为什么这么改

**迁移凭证现址（2026-10-30）：** 本机 `%TEMP%/pv-migration` 中已结束使用的工具安装器和探针已清理，安装/构建日志现存 `D:/MigrationArchive/20261029/ProjectViewer/records`。下面10月29日曾保留的其他项目暂存也已由跨仓库清理统一回收，完整对应关系见 `D:/MigrationArchive/20261029/README.md`。本轮没有构建、发布或重启程序。

> 给下一个会话(或新人)的交接:**读完就知道"现在在哪、接着干啥"**,刻意短。
> 它不是日记,**更不是待办清单**——"还剩几件"住 debts.md(没有债务表的小项目,
> 待办住台账的"去处"列),这一页只装"发生了什么、为什么"。
>
> **怎么防胖 —— 整批回收,不是逐行削**:① 平时该加就加,别管行数;
> ② 发一版(或页面翻不动了,目测 300 行往上)把这批已完结的**整批蒸馏**进 history/progress/;
> **🚫 绝不"为了加一条删一条"——那样删掉的永远是最好删的那条。行数不设硬顶。**
> **写法**:每条只留"结论 + 下一步 + 去哪看全文";推导、实测原文留在它自己的 SPEC/报告里。

## 〇、现在主线是什么(最先读)

主线 = **三件验收全过(2026-10-12 夜,spec-011/014/015 → Done;owner 原话『可以都先过了,但过了不代表后面不会改』)——进入使用反馈模式**:owner 日常用、发现问题报、按增量报障修(每报必带截图/触发条件,黑线案 L47 的教训先问操作节奏)。
**挂起的发布动作**:~~NSIS 打包~~ **已完成(2026-10-26 owner 拍板「离线大包」:安装包住仓库 `离线安装包/`(owner 指定,gitignore 不进 git/备份),现役=0.8.14 **双语一包**;重发新版=重打一个 setup.exe;对外公开承诺仍须点头)**。**2026-10-14 起 owner 常设授权:体验渠道改完即发(记 AGENTS 红线行),不再等「发」;发完报他 Update 验收即可**。0.8.1–0.8.12 **全部验收通过**(2026-10-24 owner ⑪ 逐项验过后『上面这些可以全过掉』,收尾清理已做:docs/shots-theme/ 已删,桌面两个 demo 文件他此前自清);0.7.21–0.8.0 一并视为过(界面色板以 0.8.1+ 为准)。**0.8.22–0.8.27 六轮报障/增量修复验收全过**(2026-11-10 owner『最近的这几次修改都通过了验收』,对应 0.8.27 汇报所列批次:切回自动重读/更新自动重启/数学公式+mermaid/定位报错说清下一步/TXT 中文发灰/表格渲染;0.8.13–0.8.21 随版本链包含在内,以 0.8.27+ 为准——§三 0.8.13/0.8.14/0.8.16+17/0.8.18 四行**专项验法**(拷安装包到别人电脑等)owner 未逐项表态,保留待验)。**0.8.28(定位框按名搜索)/0.8.29(MD 图片点击放大,2026-11-15)/0.8.30(图片弹窗返修:冻结+窗口拖动,2026-11-16 当日报当日修)/0.8.31(定位搜索扩到所有已打开的项目+搜索反馈行,2026-11-16 当日报当日修)/0.8.32(定位搜索提速:并行枚举+重试即取代+进度计数,2026-11-17 当日报当日修)已发体验渠道待验收**(见 §一 最新五条)。
**冻结修复(0.7.12)持续现场验证中**:0.7.20 以来重度使用无再报——弱通过,再冻结仍按 §〇 老配方(别重启,live-inspect 直连)。
黑线案七轮全线收口(0.7.18 滚动条/0.7.19 DComp 旗标/0.7.20 幂等防顶掉,L44–L48 五条教训)。
**版本段:0.8 起(owner 2026-10-14 指示升段);段内固定递增不跳段**。
挂账两件见 §三(冻结现场验证 / 异地备份 remote)。
**冻结大案(2026-10-12 三次现场)**:修复已随 0.7.12 发(工作区 keyed+projectTabs 代理),
待 owner 现场验证;**若再冻结:别重启,说一声即上门**——dev/体验版常开 9322,
`pywork python scripts\e2e\live-inspect.py` 直读活体(项目/页签/DOM 三对照+日志环,L43);
应急恢复照旧:切 Git 面板点条目→切回 Files。
协作习惯:高频验收、编号反馈、返工轮是常态;测试零打扰红线(testing.md §1.2);e2e 一律 aivlaunch(PID 限定)+
**park_offscreen(L34)**。

## 一、现在在哪(最新在上)

### 2026-12-02 · 0.8.36 图片实际缩放比例与平滑缩放已发,等 owner Update 验收(spec-024)

- owner 截图报障(2320×1682 图):①实际比例 ~50% 多但工具栏只见 100%;②点 `+` 暴跳 120%+、步长过大;③建议加减号右侧常显当前实际比例、点加减号基于当前比例增减。**根因**:共享 `ImageStage` 在 `fit` 态从未计算实际倍率(`zoom` 硬停 `1`),工具栏在 Fit 下隐藏百分比且 `100%` 钮在任意手动倍率误亮;`zoomBy(1.25)` 从 `1` 起算导致 ~50% 点 `+` 跳 125%、点 `−` 反涨 80%。方案呈报后 owner 拍板「选项A(等比 15%),开工」。
- 实现(spec-024 D1–D6):新纯函数 `services/imageZoom.ts`(fitScale/effectiveScale/stepZoom×1.15/超大图 <10% 下限放宽/isActual100Active)+`ImageStage` 挂 `ResizeObserver` 实时算实际比例(卸载即断,零新增常驻内存)并在离开 Fit 缩放时锚定 `fitScale`+`ImageViewer`/`Lightbox` 两处加减号右侧常显 `.zoom-pct`(`tabular-nums` 不抖动)并修正 `100%` 高亮。
- 全档:check 0/0+vitest **183/183**(+6)+phase3 **170 PASS×3 连跑**(+3:大图 Fit 实际比例与步进/侧栏缩放追踪/弹窗同效)+真实截图×4(paper Fit 41%/paper + 48%/glacier 100%/lightbox Fit 43%)视觉终审 4/4 PASS;cargo/git-suite/freeze/update-watch 免跑(Rust 零改动)。**0.8.36 已发**(staged 0.8.35→publishing;exe UTF-16 核 0.8.36 FOUND/0.8.35 absent,json 175B 无 BOM)。账:spec-024/INDEX(InTest)/testing 0.8.36 行/architecture/V1.5 §197/handoff(本条)。**下一动作=owner 验收(V6 人工)**:Update→自动重启→打开原图:工具栏 `+`/`−` 右侧常显真实比例(~50% 多)、点 `+` 平滑涨 15%、点 `−` 正常缩小、点 `100%` 回 1:1 且仅 100% 时亮,MD 点图弹窗同效。

### 2026-11-18 · 0.8.35 标题栏版本号返修已发(0.8.34 发出去就是坏的),等 owner 再验(spec-023)

- owner 截图报障「没看到版本号啊??」:0.8.34 标题栏光名字。**根因(干预实验实锤)**:原生 `setTitle` 是改动类窗口命令,`core:default` 不含 `core:window:allow-set-title`→被 Tauri v2 权限系统拒绝→`.catch(()=>{})` 静默吞;phase3 守卫断的 document.title 不走权限系统,**照绿放行**——「同串双写=可断言代理」在权限边界分叉(lessons L33)。修:①capabilities 授 set-title(加权限重建后探针当场翻转='AI Project Viewer 0.8.34');②失败 diagEvent 留痕不再静默;③守卫改 **win32 直读原生标题为主断言**(枚举 pid 窗口按名前缀过滤,排除 -siw 垫窗)+DOM 副检。全档:check 0/0+vitest 177/177+phase3 **167 PASS×3**(+1 净增);cargo/git-suite/freeze/update-watch 免跑。**0.8.35 已发**(exe UTF-16 核 0.8.35 FOUND/0.8.34 absent,json 135B 无 BOM)。账:spec-023 §四 D5+§六返修轮/INDEX/testing 0.8.35 行/architecture appTitle 行/V1.5 §197/handoff(本条)/lessons L33(独立 commit)。**下一动作=owner 再验**:Update→自动重启→左上角=「AI Project Viewer 0.8.35」(这次是原生标题直读断言过的)。

### 2026-11-18 · 0.8.34 标题栏版本号已发,等 owner 验收(spec-023)

- owner 需求:「你这个软件我看还有一个版本号 0.8.33,我从来没见过这个版本号。你在软件左上角的名字旁边加一个版本号吧,这样能看到」。**名字定位**:应用名只存在于原生窗口标题栏左上角(tauri.conf `windows.title`),界面内无第二处——加的就是它。
- 实现(spec-023,D1–D4):`services/appTitle.ts` 纯函数+App 启动取 `app_version` 拼「AI Project Viewer <版本>」**同串**写 document.title+原生 setTitle(版本真值=tauri.conf.json,发版自动跟随零第四处;blank/unknown 退裸名;任务栏悬停同显)。全档:check 0/0+vitest **177/177**(+3)+phase3 **166 PASS×3**(+1 spec023_title_carries_version;守卫首版误插 playwright with-block 外,挪进块内即绿,零产品改动);cargo/git-suite/freeze/update-watch 免跑。**0.8.34 已发**(staged 0.8.33→publishing;exe UTF-16 核 0.8.34 FOUND/0.8.33 absent,json 111B 无 BOM)。账:spec-023 §六/INDEX(InTest)/testing 0.8.34 行/V1.5 §197/architecture 代码地图/handoff(本条)。**下一动作=owner 验收(V3 人工)**:Update→自动重启→左上角=「AI Project Viewer 0.8.34」+任务栏悬停同显;以后升级数字自动跟。

### 2026-11-18 · 0.8.33 关机弹窗防护(会话结束不拉 git)已发,等 owner 验收(spec-022)

- owner 报障(手机照片):17:12 重启时 `git.exe - Application Error (0xc0000142)` 弹窗骑在"正在关闭 14 个应用"屏上关不掉。**诊断(spec-022 §一)**:0xc0000142=会话正在关的窗口里有人拉起 git.exe 的确定性症状(System 1074=17:11:40 发起重启,时间线吻合);本项目存在全机唯一的"文件变化→自动拉 git"后台链(watcher→refreshGitNow→git_snapshot→spawn)且零关机闸;归因未实锤(应用数据目录当日零写入,在跑与否无从证明;ZCode 亦在关机名单且常拉 git;MyProxy 应用排除——git 调用全在 tools/tests);另一 AI 的"17:11:38 保存"复核不到来源,不作依据。判:归因不闭环也修,修完复发即反证他方。
- 实现(spec-022 §四,D1–D4):git.rs `spawn_gated` 会话闸——Windows `GetSystemMetrics(SM_SHUTTINGDOWN)` 非零即拒绝拉起(全部 git 子进程唯一出口一处闸;零新依赖;Err 非 NotFound 不误报"git 未安装";§20 零持久化=下次启动全量重读无脏状态);run.rs/handoff/updater 不加闸(D4 全用户动作触发)。全档:check 0/0+vitest 174/174+cargo **149/149**(+3)+git-suite **33/33×2**+watcher-freeze-guard **PASS**+phase3 **165 PASS×2**。**0.8.33 已发**(staged 0.8.32→publishing;exe UTF-16 核 0.8.33 FOUND/0.8.32 absent,json 144B 无 BOM)。账:spec-022 §六/INDEX(InTest)/testing 0.8.33 行/V1.5 §197/architecture 代码地图/handoff(本条)/lessons L32(独立 commit)。
- **下一动作=owner 验收(V4 人工,关机无法程序化复现)**:Update 到 0.8.33 后,**下次重启时软件开着、激活项目最好正有文件活动**(如 MyProxy 页签开着)→不再出现 git.exe 错误框;平时 git 徽标/面板/刷新照旧。**若重启仍弹 git.exe 错误框→归属 ZCode 等他方(排除法闭环),说一声即接着查。**

### 2026-11-17 · 0.8.32 定位搜索提速(并行枚举+重试即取代+进度计数)已发,等 owner Update 验收

- owner 报障(截图)「这个文件搜索特别慢,大概得半分钟,搜个文件不至于吧?肯定是可以优化的」。**取证(实盘计量)**:真实打开集 7 页签按搜索同规则全量枚举 **128 万条**——MyProxy 83.8万(state/+data/ 运行时数据)、QuantTrading 35.5万(test_outputs/)、WordsStudy 5.2万(.artifacts/),全是**机器生成数据目录,不在隐藏表**(表只收 9 个通用名);单线程 27s 与"半分钟"吻合。0.8.31 跨项目 sweep 是第一个全量枚举者,撞上了。gitignore 路不通(三大重仓仅零头被 ignore,省不到 2%)→正解=**纯提速,结果语义零变化**(owner 已拍板"优化")。
- 实现(spec-017 §七,D21–D23):①Rust search_level 走查段改 **std 作用域线程工作队列**(零新依赖;排序保确定性,cap/truncated 合并时套用=串行契约;不可读目录照旧跳过);②前端 inFlight 门→**gen 取代**(飞行中新 Enter 不再被静默吞——"按了没反应"的一半是它;close 即取消);③反馈行 sweep 阶段显示 **k/n** 进度。
- 实测(release 预热,ignored 计时测试逐项目):MyProxy 13.6s→**2.59s**、QuantTrading 11.2s→**1.93s**、WordsStudy 1.4s→**0.63s**;sweep 各页签并行墙钟≈最慢者。冷盘首搜仍更高(Defender 首触,IO 本性),有 k/n+可取代兜底。全档:check 0/0+vitest **174/174**(+3 supersede)+cargo **146/146**(+4 并行守卫,首跑照出守卫自身 limit 坑已修)+phase3 **165 PASS×3**(0.8.31 守卫原样照跑=零回归)+freeze/update-watch 免跑;视觉模型 1/1(k/n 行,实拍 2/2)。**0.8.32 已发**(exe UTF-16 核 0.8.32 FOUND/0.8.31 absent,json 123B 无 BOM)。账:spec-017 §七/INDEX/testing 0.8.32 行/V1.5 §197/architecture/handoff(本条)。**下一动作=owner Update→自动重启→①重放报障场景(开着多项目搜个哪都没有的名字):反馈行显示 k/n 且几秒内出结果;②搜索中途改词再回车→立刻按新词搜;③照旧验 0.8.30~0.8.31**(0.8.30/0.8.31 若一并验收通过,§〇 验收范围行随手扩)。

### 2026-11-16 · 0.8.31 定位搜索扩到所有已打开的项目+搜索反馈行已发,等 owner Update 验收

- owner 报障(双截图)「这个文档明明是存在的,为什么在 locate 里还是找不到呢」——输 `docs/skills/wrap.md` 零命中。**非匹配 bug,是范围缺口**:该文件全 VibeCoding 仅存于 CodeAudit,当时激活的是 QuantTrading(失败截图树与 QuantTrading\docs 逐项吻合实锤);0.8.28 按 D12 只搜当前项目,零命中提示「当前项目内没有匹配」没点名项目,owner 看不出搜错了地方。方案三选呈报(扩范围/只改提示语/维持)→owner 拍板「扩范围」,开工令同步追加**搜索过程要有明显反馈**(「按了没反馈,过一会才见底部 toast」)。
- 实现(spec-017 §六,D16–D20):当前项目零命中→自动搜其余已打开页签(同一可见性规则/每页签上限/坏根跳过;Rust 零改动)——跨项目唯一命中**直接切页签落地**(复用绝对路径跨项目管线),多命中列表行带「项目名 · 目录」(页签序分组),全零命中提示改「所有已打开的项目里都没有匹配」;对话框内新增「正在搜索…」反馈行(转环,提交即显终态即隐,Go 置灰)。当前项目有命中时行为与 0.8.28 完全一致=零回归;内存账:仍零驻留(结果瞬态关即弃)。
- 全档:check 0/0+vitest **171/171**(+5)+phase3 **PASS×2 连跑**(**165** 守卫,+4:跨项目唯一切换/跨项目多名列表带项目名/反馈行深链亲见+落点/零命中点名范围)+cargo/freeze 免跑(Rust 零改动/未触树域)。视觉模型 **3/3 PASS**(paper/glacier 跨项目列表+glacier 反馈行;两轮首判 FAIL 均证伪=探针取景错:截到项目内列表当跨项目/10 层深链飞行短于截图时延——修探针复跑复验)。**0.8.31 已发**(staged 0.8.30→publishing;exe UTF-16 核 0.8.31 FOUND/0.8.30 absent,json 113B 无 BOM)。账:spec-017 §六/INDEX/testing 0.8.31 行/V1.5 §197(§148/§149 增量修订)/architecture 代码地图两行/handoff(本条)。**下一动作=owner Update→自动重启→①在 QuantTrading 页签点放大镜输 `wrap.md`→自动切到 CodeAudit 并打开,期间框内有「正在搜索…」反馈;②搜当前项目也有的名字行为照旧;③搜哪都没有→提示「所有已打开的项目里都没有匹配」**。

### 2026-11-16 · 0.8.30 图片弹窗返修已发(冻结+窗口拖动),等 owner Update 验收

- owner 两报(带截图):①「看图窗口无法通过鼠标去移动」②「滚轮放大超 150% 多只剩数字变(截图红框 300%+),画面从 150% 多起一点不变」。**先诊断探针后动码**:②根因实证=**flex-shrink 默认 1**——放大后的图片是弹性容器子项,宽超面板即被压回面板宽(477% 时要求 2289.6px/实渲染 1230px=面板宽;「~150% 起冻结」=原图宽×1.5≈面板宽那个点),此病自 spec-003 图片查看器潜伏至今;**0.8.29 守卫为什么没拦**=V3 只断言 100%(面板内)+缩小方向,从未断言「长大越过面板」——守卫盲区即出门路径。①实证=图片拖动平移本来可用,缺的是窗口本体移动。
- 修:①ImageStage `.stage img{flex-shrink:0}` 一条 CSS(共享组件,图片文件查看器同愈);②Lightbox 顶栏作把手拖动整窗(指针捕获+视口钳制留把手防拖丢,每次打开回居中)。对照:477% 实渲染 2290=要求宽±0.4;窗口拖动/平移位移精确。
- 全档:check 0/0+vitest 166/166+phase3 **PASS×2**(+3 守卫:zoom_grows_past_stage[0.8.29 出门根因封口]/drag_pans/window_drag_by_bar[拖窗+重开复位])+cargo/freeze 免跑;截图×2 视觉 PASS。**0.8.30 已发**(UTF-16 核 0.8.30 FOUND/0.8.29 absent,json 107B 无 BOM)。账:spec-021 §六 返工轮/testing 0.8.30 行/V1.5 §197/INDEX/handoff(本条)。**下一动作=owner Update→重开图片弹窗:放大到 300%+ 画面持续变大;按住顶栏拖走窗口;关再开回居中**。

### 2026-11-15 · 0.8.29 MD 图片点击放大已发(spec-021),等 owner Update 验收

- owner 需求(带截图)「点击图片后弹出一个图片窗口,在这个窗口里把图片放大来看」→方案落纸面(暗面弹窗/按钮缩放+滚轮+拖动/零驻留边界/链接图链接优先)→owner「开工」。实现:点渲染视图普通图片→暗面居中放大窗(适应/100%/+/−/尺寸读数+右上×,滚轮缩放,放大后拖动,遮罩环/Esc/× 三路关闭);**缩放模型从 ImageViewer 抽成共享 ImageStage**(一处维护两处同手感,重构行为由既有守卫+新 actual-size 守卫钉死);数据=正文 img 已加载的 data URL 零重读盘;lightboxStore 两字段瞬态槽关即清零;文案全复用 viewer.* 词典零新键(中文=适应/放大/缩小)。
- 全档:check 0/0+vitest **166/166**(+3 零驻留守卫)+phase3 **PASS×2**(+6 守卫,含链接图不弹/缺失图 inert/遮罩环+Esc 关/重开回适应)+cargo/freeze 免跑(Rust 零改动/未触树域)。**截图×5 视觉模型逐张 PASS**(paper/glacier×fit/actual/zoomed+中文界面;glacier-zoomed 首判两条 ❌ 均证伪——遮罩压暗误读[补探针实证 theme=glacier 生效]+我方提示词预期错)。**0.8.29 已发**(exe UTF-16 核 0.8.29 FOUND/0.8.28 absent,json 93B 无 BOM)。账:spec-021/INDEX/testing 0.8.29 行/V1.5 §197/handoff(本条)。**下一动作=owner Update→自动重启→开任意带图 MD 点图片:弹窗/缩放/拖动/关闭**。

### 2026-11-10 · 0.8.28 定位框按名搜索补齐已发,等 owner Update 验收

- owner 报障「搜 client-runtime-delivery-closeout.md 搜不到,必须给完整路径 docs/specs/designs/…」。根因=**缺件**而非 bug:放大镜对话框(spec-017)只把输入当**路径**从项目根逐段走查,裸文件名只在根目录找;V1.5 §148(P1)「按文件名搜索」从未实现。修=相对输入走查失败→**当前项目内搜索**(§149 管线:按需异步枚举+树可见性规则+临时结果,零常驻):裸名按名匹配/带斜杠按路径尾缀匹配,排序=匹配级→浅先→字母;**唯一命中直跳**,多命中对话框内嵌列表(名醒目+目录置灰,↑↓/Enter/点击,前 50 条),零命中报「当前项目内没有匹配」;绝对路径不搜(0.8.25 分流报错原样)。文案「按路径定位」→「定位文件」。
- 全档:check 0/0+vitest **163/163**(+4)+cargo **142/142**(+10)+phase3 **PASS×2**(+8 守卫,含 owner 原样复现+首次走放大镜**按钮**入口);视觉模型两轮(paper 一次过;glacier 高亮偏淡→高亮行加左缘 2px 强调色竖条→复验 PASS)。**0.8.28 已发**(exe VersionInfo 核过,json 294B 无 BOM)。账:spec-017 §五 增量(D12–D15)/INDEX/testing 0.8.28 行/V1.5 §197(§148 增量交付,Ctrl+P 键位判定不绑=owner 不用快捷键)/handoff(本条)。内存账:零新增驻留。**下一动作=owner Update→自动重启→点放大镜只输文件名(不带路径)→Enter 应直接跳到该文件;同名多份时应出列表点选;完整路径粘贴行为不变**。

### 2026-11-10 · 0.8.22–0.8.27 六连修验收全过(使用反馈模式继续)

- owner 原话『最近的这几次修改都通过了验收』——对应 0.8.27 汇报批次:**0.8.22 切回项目自动重读 / 0.8.23 更新后必自动重启 / 0.8.24 MD 数学公式+Mermaid / 0.8.25 定位报错说清下一步 / 0.8.26 TXT 中文发灰 / 0.8.27 MD 表格渲染**,全过。各轮全文见 testing.md §4 对应行。
- **未划掉**:§三 里 0.8.13(拷安装包到别人电脑)/0.8.14(拷包+切语言)/0.8.16+0.8.17(按钮等宽卡片放大)/0.8.18(定位对话框)四行**专项验法** owner 未逐项表态——「最近的几次」是否含它们未确认,保留待验,他一句话即可划。
- **下一动作**:无挂起开发;等 owner 下一次使用反馈。离线安装包现役仍 0.8.14(重打须他喊,红线)。

### 2026-11-10 · 0.8.27 Markdown 表格渲染修复已发,等 owner Update 验收

- owner 报障(截图,WordsStudy docs/testing.md)「表格的渲染完全是有问题的」。解析层先证清白(markdown-it 同配置:3 表结构完整),病在布局:单元格里的**长路径行内代码段不可断行**,把表格 min-content 钉死在 882px(800~1700px 任意窗宽实测恒定),长中文列被压成 73px 竖条(一行 4 字、行高 1188px),表还戳出 88ch 正文列 170px。修=CSS 两条:单元格内代码段 `overflow-wrap:anywhere`(塌缩 min-content→列宽恢复分配;与 break-word 的本质差就在尺寸参与)+表 `display:block/max-width:100%/overflow-x:auto`(GitHub 同款,永不超正文列、病态宽表就地横滚);小表与正文行内代码零变化。
- 证据:大表列宽 400/408/73→90/381/240、行高 1188→250px、表右缘=正文列右缘;真 app(临时项目装 owner 原文件)与复现页逐项一致,§1/§2 截图亲验过。全档:check 0/0+vitest 159/159+phase3 PASS×2(+5 守卫 md_table_*)+cargo/freeze 免跑。**0.8.27 已发**(exe UTF-16 核过,json 无 BOM)。账:testing 0.8.27 行/V1.5 §197/handoff(本条)。**下一动作=owner Update→自动重启→重开 testing.md:三张表列宽正常、中文不挤竖条、表不超正文列**(顺带验收 0.8.22~0.8.26)。

### 2026-11-10 · 0.8.26 TXT 中文发灰修复已发,等 owner Update 验收

- owner 报障(截图)「TXT 文档里面的中文文字的字体颜色显示特别浅」。根因不在颜色(token 本身深色):**--font-mono 栈没有任何中文字形**,查看器里中文逐字掉进系统等宽回退(Windows 宋体 13px 发丝笔画+灰度抗锯齿),英文走 Consolas+ClearType 乌黑——同段落黑灰反差由此;0.8.14 给 --font-ui 补雅黑时漏了 mono 这半边。修=app.css 一行,mono 栈 Consolas 后补 Microsoft YaHei(拉丁等宽不动,只有 CJK 字形换字体),一个 token 收口 CodeViewer/diff/Git 面板/MD 代码块。
- 证据:像素级 before/after——中文行墨水均亮 93–113→86–90(英文行 82.4,差距 ~20 分→~5 分),深墨占比→59–63%(英文 64.6%),英文行逐字节不变;视觉模型终审 AFTER「中英文深浅一致、笔画饱满」。全档:check 0/0+vitest 159/159+cargo 免跑(Rust 零改动)+phase3 PASS(+1 守卫 mono_stack_carries_cjk_font)。**0.8.26 已发**(VersionInfo 核过)。账:testing 0.8.26 行/V1.5 §197/handoff(本条)。**下一动作=owner Update→自动重启→重开报障的 TXT:中文与英文一样深、清晰饱满**(顺带验收 0.8.22/0.8.23/0.8.24/0.8.25)。

### 2026-11-08 · 0.8.25 定位报错说清下一步已发(spec-017 增量),等 owner 验收

- owner 要样例绝对路径去测定位,同时提要求:路径所在文件夹没打开时,报错必须**明确说「文件夹还没打开、需要先打开它」**。原报错只说「不在任何已打开的项目内」不说怎么办,且路径不存在时混用同一条。修=按**父目录存在性**分流(踩坑:paths_exist 是目录级检查,探测文件本身会把存在的文件判不存在——首跑守卫照出):文件夹在盘上没打开→「先用左上角＋打开它所在的文件夹再定位」;文件夹不存在→「路径不存在」;消息永远指向第一个真正缺的步骤。
- 全档:check 0/0+vitest 159/159+phase3 PASS(+2 守卫)+cargo/freeze 免跑(Rust 零改动/未触树域)。**0.8.25 已发**(staged 0.8.24→0.8.25)。账:testing 0.8.25 行/V1.5 §197/INDEX(spec-017 行补记)/handoff(本条)。**下一动作=owner 连续验收 0.8.22/0.8.23/0.8.24/0.8.25 四件**(0.8.25 验法=定位框粘贴样例文件绝对路径[文件夹未打开],看新报错)。

### 2026-11-08 · 0.8.24 Markdown 数学公式+Mermaid 图渲染已发(spec-020),等 owner Update 验收

- owner 问「支持数学公式和 mermaid 渲染吗」→答均不支持→拍板「都加。写个样例验证」。实现:**KaTeX**(VS Code 同款插件;$行内$/$$块$$/```math 围栏;\$ 转义与货币不误判)+**Mermaid 12**(```mermaid 围栏→流程/时序/甘特等 SVG;坏图虚线框警示+源码保留,不串染同文档好图)。**两引擎均懒加载**(内存第一原则):纯文文档零加载;katex 首个含公式文档才拉(装上 ~2.7MB 常驻,实测);mermaid 首个含图文档才拉(之后 ~2-3MB 级,ESM 缓存不可卸载,与 PDF worker 归零机理不同)——守卫固化。
- 全档:check 0/0+vitest **159/159**(+10)+phase3 **PASS**(+4 守卫:纯文零加载/渲染齐/按需加载/错误局部化)+freeze-guard 0/83+cargo 免跑。**视觉验证铁律:截图×7 视觉模型亲验全过**(公式排版/货币字面/三类图/CJK 甘特/错误路径)。守卫首跑照出两个实现与套件坑:①attach 时机(懒插件只接新建渲染器,在用实例永远等不到→ensureMath 补装);②performance 资源计数恒 0 双因(250 条缓冲区溢出丢条目→套件开机扩容;evaluate 带参函数忘传参→includes(undefined) 恒 false 且"未加载"守卫空真)——记 lessons。
- **0.8.24 已发**(staged 0.8.23→0.8.24;owner 机器 app 仍 0.8.22,按钮应已亮)。账:spec-020/INDEX/testing 0.8.24 行/V1.5 §197/lessons/handoff(本条)。**下一动作=owner Update→打开含公式或图的 md 亲验**(样例=仓库 `scripts/e2e/fixtures/AIV-TestProject/docs/math-mermaid-demo.md`,把 fixtures/AIV-TestProject 文件夹当项目加进软件即可点开);顺带验收 0.8.23 自动重启+0.8.22 切回重读。

### 2026-11-07 · 0.8.23 更新后必自动重启已发(报障修二连),等 owner Update 验收

- owner 报障二连「点完 update 没有自动重启,软件自己就关了」→取证链(swap 成功/零崩溃记录/两代全灭)+单实例机理实验坐实:**relaunch 的 spawn-then-exit 有真实竞态窗口,子进程把将死未死的父进程当已有实例被安静劝退,两代全灭**;复现探针 18/18 活=窗口极小,owner 负载态踩中。修=父 PID env 旗标+子进程启动最顶 **OpenProcess 句柄等待**(OS 级,非估时,fail-open);**对照实验 FIX PROVEN**(对照死/带旗标活)+守卫固化 update-watch-suite(双臂防永绿;守卫首跑照出"主实例持锁污染场景"套件自身 bug 一并修)。
- 全档:cargo 132+update-watch **4/4**+phase3 PASS+freeze-guard 0/83+check/vitest。**L29 六度重演**(合法裸 cargo 后接跑 GUI 套件白屏):lessons 六度行+套件超时报错指路 L29(顺手落)。
- **0.8.23 已发**(updates 核过;owner 机器 app=0.8.22,按钮应自动亮)。账:testing 0.8.23 行/V1.5 §197/lessons L29 六度。**下一动作=owner 点亮起的 Update→软件应自动重开→顺带验 0.8.22 切回重读**(0.8.22→0.8.23 这次交接仍走旧逻辑,再撞概率极小,撞了双击图标即可;0.8.23 起结构免疫)。

### 2026-11-07 · 0.8.22 切回项目自动重读已发(报障修),等 owner Update 验收

- owner 报障「文章改过只剩五十几行,显示的还是改之前的版本」→ live-inspect 直连活体+磁盘对照坐实根因:**watcher 单槽只挂激活项目(§77),切走期间的外部改写没人看见,切回只刷树(0.8.6 修的恰是树那半边)不刷内容**——0.8.6 姊妹洞。修=tabsStore `reloadOpenTabs`(reloadFile 同原语遍历开着的页签,无缓存跳过防启动误 toast,deleted 必跑可复活)+App 三处接线(项目切入/窗口聚焦/↻ 按钮)。**同日 owner 立规:「我从不用快捷键,所有操作必须有按钮」**——已存长期记忆;↻ 按钮原本比 Ctrl+R 少做内容重读,一并收口。
- 全档:check 0/0+vitest 149/149+cargo 免跑+phase3 **PASS**(+2 守卫:切回重载/watcher 杀停隔离按钮)+freeze-guard PASS(0/83)。e2e 踩坑记 testing 0.8.22 行(想隔离 watcher 别 stub invoke——只读占位+原型链;停旧在 start 内部,吞 start 反留活口;正解=真调 stop 且不切项目)。
- **0.8.22 已发体验渠道**(exe 版本核过)。账:testing 0.8.22 行/V1.5 §197 审计行。**下一动作=owner Update→重启→让 AI 改一篇没停在的项目文章→切回看新内容**。

### 2026-11-05 · 0.8.21 发布即点亮已发(spec-019),等 owner 升一次后进入"自动点亮"时代

- owner 指令「你让我更新的时候,你自己去点亮 update」→ updater 加 `watch_updates`(notify 监听 updates 目录→emit 哑事件→前端 refresh;事件驱动非轮询,dev 零路径,体验版常驻一个 debouncer handle)+发布脚本原子落盘与锁重试(**live 抓获**:客户端 md5 读 exe 的毫秒级锁会拒 rename,std fs::File 无 FILE_SHARE_DELETE)。新专套件 update-watch **3/3**(伪体验布局全链真实跑);全档绿;**0.8.21 已发**。
- **衔接**:自动点亮只对 0.8.21+ 客户端生效——owner 手上 0.8.20(已 live-inspect 核实按钮灰)需老办法(点灰按钮重查)升一次;**此后每轮发布即点亮,下轮发布为实战首验**。
- **L29 五度重演**(改 Rust 顺手裸 cargo→白屏;mtime 防闸被刷新的 mtime 骗过,明文扫描不可行):lessons L29 五度行+**doc-routes.md 首建**(AGENTS 路由行同步)。
- 账:spec-019(InTest,§五实施记录)/INDEX/testing 0.8.21 行+套件表/V1.5 §202 审计行/architecture updater 行。**下一动作=owner 升 0.8.21 验收**。

### 2026-11-05 · 0.8.20 定位居中已发(spec-018 返工轮),等 owner 再验

- owner 验收 0.8.19 反馈(截图):目标行不在树显示区时,定位把高亮行停在**边缘**,"最好大致居中"。修=reveal 滚动 nearest→center(链接跳转+Ctrl+L 共用一处);**守卫首跑照出潜伏 bug**:树根从不进 expandedFolders→**根级文件**定位滚动从未生效过,一并修(TREE_ROOT bypass)。
- 全档:check 0/0+vitest 149/149+cargo 免跑+phase3 **PASS×3**(130 守卫,+1 居中几何守卫[压缩树视口 300px 造确定性滚动,偏差≤20px]);几何 0px+视觉模型双亲验。0.8.20 已发体验渠道;离线安装包未动。
- 账:spec-018 §六返工轮/INDEX(InTest)/testing 0.8.20 行。**下一动作=owner Update 再验**(居中手感+0.8.19 两报障原路径)。

### 2026-11-05 · 0.8.19 链接跳转定位已发(owner 报障×2 同根修复+隐藏链临时显示),等 owner 验收

- **根因与修复**:两报障(链接跳转树不定位/复制绝对路径带 `docs\..`)**同根**——Markdown 内链只 join 不规范化,脏 rel 断裂树展开链、泄进剪贴板、还致同文件双页签。事实澄清:`.agents` 本不在 8 隐藏表,owner 观察的"隐藏"现象实为脏路径断裂;其「临时显示」原则落为 B 部分对真隐藏目录生效。方案三点 owner 全确认后开工:services/mdLinks.ts 纯函数归一(`../`/`./`/`%20`/锚点/`\`/`/`根相对)+ treeVisibility 派生 keepNames(打开页签的隐藏祖先链临时显示,关页签即隐,零驻留);Rust 零改动。
- 全档:check 0/0+vitest 149/149(+28)+cargo 132/132+phase3 **PASS×2**(129 守卫,+7 spec-018);**视觉模型三截图亲验全过**(临时链双主题+关闭消失)。**0.8.19 已发体验渠道**(staged 0.8.18→0.8.19);离线安装包未动(0.8.14 现役)。
- **L29 四度重演**(顺手 cargo build 白屏):文档拦不住的第四撞,已上结构防闸 `aivlaunch._assert_fresh_build`(exe mtime 旧于 src 树即拒发,双向实测);lessons L29 记档。
- 账:spec-018(InTest,§五验收路径=owner 复现原报障)/V1.5 §201+§197 审计行/architecture 模块表+机制表/testing 0.8.19 行/lessons L29。**下一动作=owner 点 Update 验收**。

### 2026-10-31 · 0.8.18 按路径定位已发+新机装体验版客户端,等 owner 验收;同日 owner 两条流程立规

- **流程事故与立规(本段先读)**:spec-017 开工未经 owner 确认被叫停——owner 原话「一定是先把方案都写清楚,要经我确认后再进行开发。如果现在你发现这个流程不是这样的,一定补在现有的工作流程里」→ **workflow §四已把「开工写代码」列入不可代拍硬门**(不在场≠可开工,方案落纸面停下等确认)+A2 三次收紧+AGENTS 路由行同步;我提前改的 V1.5 已撤回,确认后再补。**第二条**:「每一次在验证的时候,必须调用这个视觉模型做视觉验证」→ testing 铁律 §2.3-6 已升级(像素级几何问题先量测后修,模型出图终审)。
- **owner 误会澄清**:他在「客户端」里提前看到按钮——那不是发版,是 **10-29 迁移体检残留的 dev 预览实例**(vite 实时读工作区,草稿代码热更新进窗;新机当时根本没装体验版客户端)。已按 PID 清理该残留链(e2e 让标识域),并在新机**一次性装好体验版客户端**(install-experience:app+dev 态迁移+桌面快捷方式指向;顺手修了脚本取包路径的 target-exp 陈旧 bug)。
- **功能**:Ctrl+L/侧栏🔍(owner 定:放大镜,准星否)弹「按路径定位」框,粘贴路径→跳到包含它的已打开项目+树展开滚到目标(文件=右侧打开/文件夹=高亮展开/纯根=只切项目);容错引号/斜杠/大小写;不在项目内/不存在/藏于隐藏系统文件夹=报错不动界面;零新增驻留。**配套修复**:三图标垂直对齐(owner 报障;真凶=↻ 钮 inline-block 基线空隙撑高按钮 3.5px,墨迹量测定凶——视觉模型方向判读是错的,L51)。
- 全档:check 0/0+vitest 121/121(+15)+cargo 132/132(仅版本号)+phase3 **PASS×2**(+11 守卫含 header_icons_aligned 几何守卫;顺手封了既有 copy 守卫的陈旧 toast 竞态);**视觉模型三轮亲验全过**(头部对齐/对话框双主题/整窗)。
- **0.8.18 已发体验渠道**(note/VERSIONINFO/无 BOM 核过);离线安装包未动(0.8.14 现役)。账:spec-017(InTest)/V1.5 §200+§197 审计行/architecture §3+模块表/testing 0.8.18 行/lessons L51。

### 2026-10-29 · 迁移新机体检:仓库完好跑通,一处 Node 26 触发修复(vite 监视 src-tauri 崩)

- 仓库整体从旧机迁来,体检结论:**完好**——git 历史/main@0.8.17 完整,Rust 1.98.1 与记录一致,conda pywork、SSH 备份钥匙(github_wzz 认证通过)、备份线(count=0)全部就位;pnpm 9.12(记录 11.1)装依赖 409ms 未改锁文件,Node 26.13(记录 24.14)与 @types/node@26 相符,check 0/0 复现。
- 唯一翻车:`pnpm tauri dev` 首启即崩——vite 文件监视器扫进 `src-tauri/target/`(4.7G 构建产物随仓迁来),撞上 cargo 编译锁住 build 脚本 exe,Node 26 下 fs.watch EBUSY 致命(旧机 Node 24 侥幸没炸)。修复=vite.config.ts 补 `server.watch.ignored=["**/src-tauri/**"]`(Tauri 官方模板标准配置,commit 54c3931);重启后全通:cargo 16.9s、exe 活、CDP 9322 live-inspect 读到 boot。
- **工作树仍有迁移前另一会话的未提交改动**(docs/AI-Project-Guide/ 16 文件+advanced/+reference/),按备份规则 §1 不入备份,等该会话收口自入账——本段未动它。
- 迁移暂存清理(owner 2026-10-29 指令):`VibeCoding/ProjectViewer.staging-20261029/`(239M:传输包+密钥包+校验脚本)已删——删前三核:密钥归档已落 `Desktop\Secrets\ProjectViewer\`、备份远端同步、暂存内无隐藏残留。**未动**:`.migration-staging/`(33G,另五项目暂存)、`.migration-staging-TinkerWorld-20261029/` 与 `.migration-translation/`(时间戳=当晚进行中,且 Translation 收尾操作单 ③ 明写其暂存清理等该项目收尾门过完)。

### 2026-10-26 · 0.8.17 信息卡统一改版:按钮等宽+卡片放大,已发体验渠道,等 owner 验收

- owner 三指示(0.8.15 验截图后):①exe 卡 Run/Show in File Explorer 两钮不等宽("看看 MP4 的,起码等宽")②媒体卡整体太小太丑,放大③全应用按钮样式盘一遍。MP4 那对等宽只是文字长度碰巧,根子是按钮底盘样式三处各抄一份——**五张信息卡+diff 截断卡的卡体与按钮收成 app.css 一份共享定义**(.stat-card/.card-actions,0.8.15 病根拔除);成对按钮 flex:1 强制等宽;卡片放大(标题 17px/min-width 420/padding 36/48);媒体卡层级颠倒一并修正;对话框钮高度对齐。
- 全档:check 0/0+vitest 106/106+cargo 132+phase3 PASS(+等宽/放大守卫);**截图亲验双卡双主题 4/4**(铁律 6 完整流程首跑)。踩坑:text-transform:uppercase 改 innerText,body_contains 大小写断言稳红→改语义节点断言。

### 2026-10-26 · 0.8.15 事故检讨交付 + 中文界面截图亲验 + 视觉验证立铁律

- owner 质问"这么明显的错误,怎么你就验证通过了?"——检讨已当面交付(机制四步:样式抄漏/改动分类错/守卫加错维度/汇报超出证据;定性=与 0.8.12"快三倍"同族的**汇报超出证据**病)。
- 检讨不止覆盖翻车点:按新规矩把**还没验收的中文界面(0.8.14)**也截图亲验了——主界面/设置面板/右键菜单/exe 卡四张全过(中文渲染正常、无乱码截断、exe 卡是真按钮「运行」/「在资源管理器中显示」);探针断完即删。
- 防再犯落闸:testing.md §2.3 铁律新增第 6 条——**视觉改动必过「截图亲验」**(人眼/视觉模型看出图,或 e2e 加 computed-style 断言,二选一;"元素存在"的结构断言不算);先例=visual-check-014 出图终审+phase3 chrome 断言。

### 2026-10-26 · 0.8.16 exe 卡按钮返修(0.8.15 样式翻车),已发体验渠道,等 owner 验收

- owner 截图质问"你这哪是按钮啊?怎么验证的?"——0.8.15 的 exe 卡按钮渲染成**裸文本**:全局 button 样式重置(app.css)下各卡片自带按钮样式,我抄样式只抄了布局漏了按钮本体规则;守卫只查元素数没查样式,全绿放行。**L50**。
- 返修:scoped 按钮样式补齐(边框/底色/圆角/hover/禁用态);发版前**探针截图亲验**(真按钮了)+phase3 守卫加**计算样式断言**(边框≥0.5px/背景非透明/内边距≥4px——裸文本回归永远红);探针断完即删。
- 全档:check 0/0+vitest 106/106+cargo 免跑+phase3 PASS(样式断言版)。0.8.16 已发体验渠道;安装包未动(0.8.14 现役)。

### 2026-10-26 · 0.8.15 exe 信息卡补齐按钮(0.8.11 例外翻案),已发体验渠道,等 owner 验收

- owner 看 0.8.14 安装包的 exe 信息卡问"为什么没有打开按钮,我记得做过"→ 答复:0.8.11 特意排除(裸启动=执行任意程序);他拍板**补齐两个按钮**。
- 落地:ExecutableInfoViewer 加 [Run](主按钮)+[Show in File Explorer];**Run 走与右键完全同一条信任门**(runWithTrust→未信任项目首次弹确认→runProjectExecutable)——按钮只加可见性不加旁路;指引句"Use Run (right-click)"退役(有按钮了);busy 态防连点(信任对话期间)。
- 全档:check 0/0+vitest 106/106+cargo 免跑(Rust 零改动)+phase3 PASS(**p8_exe_info_viewer 加码**:buttons==2);**安装包未重打**(0.8.14 双语包仍在 `离线安装包/`,这改动要不要进对外包=owner 喊再打)。
- 账:V1.5 §197 审计行(0.8.11 工程默认翻案)/testing 0.8.15 行。

### 2026-10-26 · 0.8.14 界面语言切换(English/简体中文)已发体验渠道,安装包同步重打,等 owner 验收

- owner 需求「做一个中文版」→ 说人话对齐六默认(即时切换/记住/翻界面不翻文件内容/后端报错翻主要/软件名保留/离线大包同步)→他拍板「按方案开工」。
- 落地:Settings 加 Language 段(English 默认/简体中文,照主题双选样式);字典 en/zh ~210 键(纯模块+vitest 键位对齐守卫),31 组件+菜单工厂+3 store 全换;后端报错前端映射 30 条(带源锚点防漂移守卫);托盘菜单切换联动;中文字体补雅黑;**顺手清了 Settings 里过时的"Git settings arrive with Phase 7"备注**(Git 早上线,过时承诺,owner 验收时知悉)。
- 全档:check 0/0+vitest 106/106(+6)+cargo 132/132(+1)+phase3 PASS(+4 语言守卫)+git 33/33+recent 21/21+pdf 27/27+r3 8/8;**顺手修两枚测试基建雷**:git-suite 实例 C 的夹具 10-24 迁入仓库后被父仓罩住失了"非 Git"身份(0.8.10 后没人跑过它,雷埋两天)→改 %TEMP% 现造;acceptance-r3 仍指 debug 旧路径→切 release。
- **0.8.14 已发体验渠道(UTF-16 核过)**;**离线安装包已重打**(两语言一包,`离线安装包/AI Project Viewer_0.8.14_x64-setup.exe` 210MB,0.8.13 旧包已替)。验收=Update→重启→Settings→Language→简体中文:全界面/右键菜单变中文、重启保持、切回即时;术语不顺眼随时报。
- 账:spec-016(InTest)/V1.5 §199+§197 审计行/architecture §12+代码地图/testing 0.8.14 行。

### 2026-10-26 · 0.8.13 正式安装版落地(NSIS 离线大包),已发体验渠道(常设授权)

- owner 问「能不能做成 Windows 安装版,装到别人电脑」→ 答能+两案(联网小包几 MB/离线大包 ~140MB)→他拍板**「离线大包」**(webviewInstallMode 三选一,spec-011 收尾遗留就此清偿;实打 210MB,含完整显示引擎)。
- 落地两件:①tauri.conf.json `webviewInstallMode=offlineInstaller`(对方电脑缺 WebView2 离线也能装);②**正式版关调试端口**(spec-011 记档债)——门禁按渠道标识:lib.rs 提前 context,`merge_webview_args(current, cdp_allowed)` 纯函数(.exp 体验版与 debug 构建保留 9322 供 live-inspect;默认标识+release=正式版**永不设端口**,继承到浏览器参数也不加,L48 幂等语义不变)。
- 交付:**安装包住仓库 `离线安装包/AI Project Viewer_0.8.13_x64-setup.exe`**(~210MB;owner 2026-10-26 指定位置,初放桌面后改;gitignore 不进 git/备份——可由一条命令重建);未签名→他人电脑首装弹 SmartScreen 蓝警告=预期(「更多信息→仍要运行」);V1 正式版无自动更新(纯本地目录机制在别人电脑上天然不动作),发新版=重打一个 setup.exe 给对方。
- 全档:check 0/0+vitest 100/100+cargo **131/131**(+6 端口守卫)+phase3 **PASS**(受测=正式版同款 release 二进制);正式版启动探针实证**全进程树零 LISTEN**(9322 关死);0.8.13 已发体验渠道(UTF-16 核+exp 端口字串 FOUND+json 无 BOM)。
- 决策/打包命令=architecture §0「打正式安装包」行+§12 0.8.13 行;审计=V1.5 §197 2026-10-26 行;验证账=testing.md 0.8.13 行。

### 2026-10-24 · 0.8.1–0.8.12 验收全过,挂账收尾完成

- owner 先验 ⑪(0.8.12 外开反馈:「弹出信息已经弹出了,验收通过」),再看剩余清单后拍板「上面这些可以全过掉」——0.8 段十二个版本全部验收通过,0.7.21–0.8.0 一并视为过(色板以 0.8.1+ 为准)。
- 收尾(挂账时定的):docs/shots-theme/ 实拍目录已删;桌面两个 demo 文件(AIV-MD渲染对比-demo.html / AIV-界面和谐-demo.html)他此前清理桌面时已自清,无需动。
- 体验渠道现役=0.8.12;主线回到:清债/清 bug(默认)+NSIS 打包(owner 喊才动)。

### 2026-10-24 · 0.8.12 已发(常设授权):外开提速+即时反馈+同文件防抖,等 owner Update 验收

- owner:"启动播放器好几秒无反馈,很想再点一次"。**先提方案他点头再开工**(四条:实测定位/直调原生接口/即时反馈/同文件防抖)。实测三路:opener 插件(PowerShell 中转)680ms、直调 ShellExecuteW 280ms、explorer.exe 65ms 但吞错误→取直调。
- 实现:手写 extern ShellExecuteW(零新依赖,错误码 13 种人话映射);默认程序/浏览器/根目录 Explorer 全换直调;菜单与卡片按钮点击即 toast「Opening…」+按钮禁用;**同文件 2 秒防抖**(Rust 单闸全入口共用)——连点只开一个播放器。
- 全档:check 0/0+vitest 100/100+cargo 125/125(+3)+phase3 PASS。
- **0.8.12 已发体验渠道(UTF-16 核过)**。验收=Update→重启→①右键视频 Open/卡上按钮:瞬间有提示;②两秒内连点不会多开。**他验后追问"哪有快三倍"——当场认账:那是分段指标(点击→受理 680→280ms),端到端被播放器冷启动主导,0.4s 差不可感;汇报失当已记 testing 教训行(分段指标不当整段卖点)**。

### 2026-10-24 · 0.8.11 已发(常设授权):单击唯一语义+外开文件一键按钮,等 owner Update 验收

- owner 两立规(傍晚):①树单击含义必须唯一=右侧展示;开播放器走右键 Open——此前 0.8.10 单击即外开,他误触连弹三个播放器;②所有需要外部软件打开的文件,内容区给一键启动按钮。
- 实现=视频/音频单击开**媒体信息卡**(stat-only,照 .exe 卡先例,viewerType 加 "media" 入白名单);右键 Open 直开播放器;媒体卡+二进制卡+超大卡+兜底卡统一[Open with Default App]/[Show in File Explorer]双按钮;.exe 卡不装裸启动(安全:Rust 拒绝默认程序开 exe,走右键 Run+信任),加指引一句。
- 全档:check 0/0+vitest 100/100+cargo 免跑+phase3 PASS(+守卫:单击=卡+按钮/右键 Open=零新页签/二进制卡有按钮;守卫初版"页签+1"断言被页签回收机制正当打脸已改)。
- **0.8.11 已发体验渠道(UTF-16 核过)**。验收=Update→重启→①单击视频=信息卡不弹播放器;②卡上按钮一键开播放器;③右键视频 Open=直接开;④二进制/大文件卡也有按钮。

### 2026-10-24 · 0.8.10 已发(常设授权):MP4 Open=系统播放器+测试基建入库,等 owner Update 验收

- owner 双指示:①MP4 右键 Open 没反应,"没绑到系统默认的播放器";②测试夹具项目"别放桌面,仓库里找个地方放,桌面那个我删了"。**中途他还目击一次桌面弹窗(sample.msi 安装窗)并问是什么**——定案:套件"固定坐标点击关菜单"的旧漏洞,菜单恰好盖住该点,这一下点中了 Open with Default App;已双修(事件派发关菜单+Rust 五外交动词测试态干跑),弹窗无害(528 字节假 msi,什么都没装)。
- MP4 修=媒体类(视频/音频 24 扩展)Open 直接交系统播放器(=资源管理器双击),media 菜单类+film 图标;**ts 扩展冲突被 iconFamily 测试当场拦下**(.ts 是 TypeScript),剔出 MEDIA。
- 基建=夹具全量重建入仓库 `scripts/e2e/fixtures/`(gitignore,45MB 不进 git;`make-fixtures.py --rebuild-project` 一键重建,内容钉在断言上),8 套件改道。
- 全档:check 0/0+vitest 100/100(+4)+cargo 122/122+phase3 PASS(+2 守卫)+pdf-suite 27/27(0.8.9 误记 28 已更正)。
- **0.8.10 已发体验渠道(UTF-16 核过)**。验收=Update→重启→①右键任一视频→Open=播放器直接弹;②视频行=胶片图标;③单击视频行同样开播放器。

### 2026-10-18 · 0.8.9 已发(常设授权):PDF 搜索高亮+划词双修,等 owner Update 验收

- owner 三报(真语料 R&D-Agent-Quant.pdf=arXiv 研报):①搜索命中页面上无高亮(D5 当年只做了跳页,高亮框从没做);②清空关键词后 1/7 计数残留;③划词两重 bug——色块把字全遮 + 上移即全选。
- **③根因两枚**:色块遮字=0.8.1 主题轮把 PDF 选区半透明硬编码色换成不透明 token(0.8.3 同类教训);上移全选=**竖排脊线 span**(arXiv 左侧那条)盒高瘦,行合并半径 0.6×h 吞掉作者带成整页大"行"→钳位失效→caret 落空→驱动跳写→真鼠标下原生蔓选留屏;"只向上坏"的不对称=作者空白带恰在正文上方。修=滤竖排行+退化钳位窗跳过+**caret 落空回退 lastCaret 不跳写**。战史第七轮已记 pdf-guide §5(含 v14 真输入电池全是同行水平拖的盲区自查)。
- 修=文本层 mark 包裹(amber 高亮,当前命中深一档)+计数改命中次数+清空即清;选区 color-mix 45% 半透明。全档:check 0/0+vitest 95/95+cargo 免跑+**pdf-suite 28/28**(+4 守卫,新夹具 sample-spine.pdf 固化竖脊线场景;选区半透明=像素级守卫)+phase3 103/103。
- **0.8.9 已发体验渠道(2026-10-18 11:42,UTF-16 核过)**。验收=Update→重启→①PDF 搜词:amber 高亮+当前命中深色+计数=框数;②清空搜索框:计数高亮同消;③划词:字在浅色选区下可读;④那份研报里向上拖:逐行扩展,不再全选。若④仍坏:别重启,live-inspect 直连(pdf-guide §4 老配方)。

### 2026-10-17 · 0.8.8 已发(常设授权):属性弹窗二轮(去作者名+路径可划选),等 owner Update 验收

- owner 验 0.8.7 反馈两条(截图):①History 每条下面都有 WZZ(他自己仓库作者恒为自己,纯噪音)——删;②弹窗顶部路径要能鼠标划选复制——根因=外壳 body 全局 user-select:none(桌面感),`.path` 单独开 user-select:text。
- 他另问 Modified 含义——已答:就是"最后一次被修改"的时间(任何程序写入都会更新它:他保存/Agent 写入/git 检出等);Created=文件在这块盘上首次创建;Accessed=最后一次被读取。无代码改动。
- 全档:check 0/0+vitest 95/95+cargo 免跑(Rust 零改动)+phase3 103/103(两条守卫加料:user-select=="text"+作者计数==0)。
- **0.8.8 已发体验渠道(2026-10-17 17:03,UTF-16 核过:0.8.8 FOUND/0.8.7~0.8.5 absent)**。验收=Update→重启→①History 行=时间+说明无作者名;②划选弹窗顶部路径可复制。

### 2026-10-17 · 0.8.7 已发(常设授权):属性弹窗(修改日期+git 历史),等 owner Update 验收

- owner 提需求:右键文件看属性(修改日期+历史修改记录),**硬约束=不增内存占用**。先对齐形状他点头再开工:数据开弹窗现查、关弹窗即弃。**历史唯一来源=git**(Windows 文件系统不存逐次记录):git 仓库文件列最近 20 条提交(`--follow` 跨改名),非 git 项目只有三个时间戳——数据源边界,不是实现取舍。
- **内存账(他点名)=零驻留**:不进树数据、不建缓存、不进状态文件;git 历史走 git.exe 子进程查完即退。全档:check 0/0+vitest 95/95+cargo 122/122(+11)+phase3 **103/103**(+2:非 git 弹窗时间渲染+历史隐藏/git 仓库文件历史区,away 夹具现造 git 仓库)。
- 返工一轮:invoke 参数名 bug(包装传 `relPath`,Rust 参数名 `rel`,Tauri 驼峰映射对不上=命令拒收)被 phase3 首跑拦下——testing 0.8.7 行记。
- **0.8.7 已发体验渠道(2026-10-17 16:45,UTF-16 核过:0.8.7 FOUND/0.8.6~0.8.3 absent)**。验收=Update→重启→①右键任一文件→Properties:修改/创建/访问时间+大小;②git 仓库里的文件多出 History 区(时间+提交说明);③文件夹与项目标签右键同有 Properties(文件夹无大小无历史,递归算大小刻意不做——大文件夹会转圈)。

### 2026-10-17 · 0.8.6 已发(常设授权):外部写入树可见性修复+code 图标区分,等 owner Update 验收

- owner 双报:①外部 Agent 往仓库写《平台改动报告.md》,树不实时显示,折叠再展开才出现;②HTML 图标与 MD 过于接近。
- **①取证=复现探针旧构建 BUG REPRODUCED**:监听器只挂激活项目(§77)+切回只刷根层+子目录吃缓存——三因叠加成洞。修=FileTree 挂载/切换改 refreshProject 全量重列已缓存层级(**untrack 承重**:读自写状态进 effect=无限重列循环,phase3 首跑饿死点击拦下)+watcher Err→storm 全量刷新(旧代码无声吞错)+窗口聚焦补树重列。②code 族图标换纯 `</>`(与 MD 文档形零共同轮廓)。
- 全档:check 0/0+vitest 95/95+cargo 111/111(+1)+phase3 **101/101**(+2:away_write_visible_on_switch_back 双项目外部写入切回即见/code_icon_distinct_from_md)+freeze-guard PASS(watcher 链必跑)。
- **0.8.6 已发体验渠道(2026-10-17,UTF-16 核过:0.8.6 FOUND/0.8.5~0.8.0 absent)**。验收=Update→重启→①让别的 Agent 往一个非激活项目写文件,切回该项目树里即见(不用折叠);②HTML 文件图标变 `</>` 形,与 MD 一眼可辨。
- 教训(S-repo 无账,testing 0.8.6 行记):**"读自己写的状态"的异步函数进 $effect 前先 untrack**——症状是 UI 饿死不是报错。

### 2026-10-16 · 0.8.5 已发(常设授权):`---` 分隔线不显示,等 owner Update 验收

- owner 截图问"段落中间红框里的符号是什么"——视觉模型+代码定位定案:那是 Markdown `---` 分隔线渲染的 **❧ 花饰符**(0.7.23 纸感改版引入的 hr::after 装饰,owner 读不出它是分隔线)。给他两个替代方案后拍板:**不显示**。
- 修=MarkdownViewer 删 `hr::after` 的 ❧(hr 留 0.9em 边距)——`---` 现在渲染为纯空白。全档:check 0/0+vitest 95/95+phase3 **99/99**(+1 守卫 hr_renders_invisible:hr 无伪元素内容+无边框,花饰/横线回归即红);cargo 免跑。
- **0.8.5 已发体验渠道(2026-10-16 11:42,UTF-16 核过:0.8.5 FOUND/0.8.4~0.8.0 absent;拒发闸这轮干净 staged 0.8.4→0.8.5)**。验收=Update→重启→开带 `---` 的文档,原符号处只剩空白。

### 2026-10-15 · 0.8.4 已发(常设授权):复制路径带引号,等 owner Update 验收

- owner 报:右键文件/文件夹/标签标题复制的路径**左右缺少引号**——带空格路径贴终端/AI 会断。修=handoffMenu 三个复制动词(Copy Absolute/Relative/Project Path)统一 `quotedPath()` 双引号包裹(NTFS 文件名不含 `"`,无转义问题);toast 原样显示引号,所见=剪贴板。
- 全档:check 0/0+vitest 95/95+tauri 重建(磁盘清理后首次全量重编)+phase3 **98/98**(+1 守卫 copy_project_path_quoted;copy_rel/copy_abs 断言升级为要求引号——引号漂掉即红);cargo 免跑(Rust 零改动)。
- **0.8.4 已发体验渠道(2026-10-15 21:44,UTF-16 核过:0.8.4 FOUND/0.8.3~0.8.0 absent;拒发闸 staged note unreadable=owner 客户端消费 0.8.3 留下的残缺 json,同 0.8.2 轮,不影响)**。验收=Update→重启→右键任意文件/文件夹/文件标签/项目标签复制路径,粘贴出来首尾带双引号。

### 2026-10-14 · 磁盘清理:C 盘可用 65G→207G(本仓库 32G→215M);owner 立清理范围规矩

- 起因:owner 报仓库占 40G+、硬盘将满。实测仓库 32G 全在 src-tauri 构建产物(**target 30G + target-exp 2.2G**,均 gitignored)→ 已删,仓库降至 215M;**代价:下次构建 Rust 全量重编,一次性约 5–15 分钟**。
- **owner 立规矩(2026-10-14,常设):清理只准动本仓库及本仓库产生的垃圾;别的仓库产生的垃圾不动,由对应仓库去清。**
- Local\Temp 128G 中 **125G=161 个 `qt-*` 目录,是另一个量化 Qt 应用的测试残留**(每次测试留 3.1G 档案不回收;内容 portfolio/research_*、股票 300059.SZ——非本项目、非 ZCode)。删除令在 owner 指令到达前已启动,收到即停:**已删 128 个旧目录 ≈109G(不可恢复,均为该应用可再生的测试档案)**;幸存 33 项/16G(含今日 8 个活跃目录,该测试当时仍在跑)全部未动,交对应仓库处理;其 QTemporaryDir 无回收,不修会继续涨。
- Local\pnpm(1.2G)与本仓库有关(pnpm-lock)但是 3 个项目共享 store,`pnpm store prune` 仅回收 18MB;**勿整删该目录——pnpm 本体(bin/global)在里面**。

### 2026-10-14 · 0.8.3 已发(常设授权起效):代码色块回归修复,等 owner Update 验收

- owner 双截图对比 VS Code 二报+质疑验证方式。取证三步:psutil 实读进程=0.8.2 无误;live-inspect 直连活体——他开的 report.md **整篇 0 围栏全行内代码,行内代码底与纸面只差 3 个色值=隐形**;根因=**0.8.1 我为语法色 AA 把代码底面从可见暖色调改成 raised 白**,代码块与正文的视觉区隔被我抹掉(0.8.2 自动着色本身没坏,但我验错了面)。
- 修:app.css 新增 `--code-bg`(双主题输入面同族可见色调),围栏+行内代码统一;不及格语法色各加深一档同色相(paper str→#A74722 等 4 项/glacier 3 项,全 token 两主题过秤 ≥4.5)。
- 全档:check 0/0+vitest 95/95+phase3 **97/97**(+2 可见性守卫:代码底对纸面 ΔRGB≥20,封死盲区);owner 原场景复验:纯行内代码夹具实拍色块像素 2376(修复前≈0)。
- **0.8.3 已发体验渠道(2026-10-14 20:50,UTF-16 核过)**;**同轮 owner 常设授权生效:「改完直接发布,不必再说发」——已记 AGENTS 红线行,限体验渠道;NSIS 正式打包仍须点头**。验收=Update→重启→开 report.md(行内代码有清晰底色块)+任意带代码块文档。
- **教训两条(账上有)**:①验证面必须贴验收人真实语料;②全局面改动必须连带验"视觉区隔是否被抹掉"。

### 2026-10-14 · 0.8.2:围栏自动着色+空档收紧(owner 0.8.1 双截图报障两连),已发待验收

- owner 报(双截图,均为**渲染视图**):①"中间空档这么大"=文档里 `---` 分隔线带(块引用 17px+hr 上下 2em 60px+标题 37px ≈**138px 实测**);②"Markdown 没有任何着色"——**第二张我误判成源码视图,owner 当场纠正**;真相=他文档围栏绝大多数 ```text/无标记(V1.5:text×234+无标记×244),显式语言围栏本来有色但覆盖率 9/244 太低。
- 修:无标记/text/plain 围栏走 **hljs.highlightAuto**(16 语言子集,relevance 门槛 2——实测真代码 2~6/图示正文 0~1;>2000 字不识别;mermaid 等显式未知语言不参与)+排版收紧(hr 0.9em/❧ 1.4em/h2 1.35em/blockquote 1em)。**真文档实证(V1.5):着色 9/244→69/244、8 色、空档带 138→83px、渲染 ~0.9s**。
- 全档:check 0/0+vitest 95/95(+4)+phase3 95/95(+4 守卫,夹具现场建/断完即删)。**0.8.2 已发体验渠道(owner 点头『发』,2026-10-14 20:05)**:UTF-16 核过(0.8.2 FOUND/0.8.1+0.8.0 absent);验收=Update→重启→开 V1.5 FINAL(代码围栏有色,流程图/表格素面,空档收紧)。
- 教训待记:AI 视觉模型读中文截图 OCR 标题不可信,判"渲染/源码"这种关键模式要 live-inspect/像素实证,别拿模型口供定案。

### 2026-10-14 · 0.8.1:双主题包换装(owner 交主题包:system/dark/light 退役,只留 paper+glacier),已发待验收

- owner 交 `reference/AI_Project_Viewer_Theme_Pack`(spec 2026-10-14.2+123 token JSON+预览 HTML):按包落地**两套浅色主题**,**默认 paper 暖纸书卷(owner 2026-10-14 晚指定——覆盖包 JSON 的 defaultTheme: glacier,勿照 spec 改回)**;只改颜色不动布局;system/dark/light 全退役(旧持久化值一行白名单自愈 paper)。
- 落地:app.css 换血(:root=paper 定值→**首帧即默认主题不闪色**,glacier 覆盖块;新增 secondary/input/toolbar/project-*/--sy-*/--editor-*/--av-* 语义 token,零散硬编码色绝迹——PDF 文本层选区最后一块也挂 token);**CM 弃 oneDark**→自建全 CSS 变量 HighlightStyle(**主题切换=纯重绘零重配**,滚动/选择天然不丢,e2e 有守卫);头像 8→6 色相挂 --av-*;initTheme 提前到 mount 前;markdown 围栏底=raised 白(input 底语法对比度 3.8–4.5 不及 AA)。
- 全档:check 0/0(顺手修 0.7.23 存量类型错)+vitest 91/91+构建过(JS 1005KB,oneDark 出/lezer 入,pnpm)+phase3 **91/91**(+4 主题守卫:paper 视面/项目带/切换不丢会话/glacier 视面;0.7.23 色断言改判包值);WCAG 过秤:两处包定值不及 4.5 记账不改(橙图标 2.91/忽略字母 4.1,规范明示图标非正文);实拍双主题像素采样=token 值逐一命中+视觉模型复核无硬伤(实拍 docs/shots-theme/,验收后可删)。**默认切换返修(owner 指定 paper)**:清状态文件全新启动跑 phase3 91/91+fresh-boot 探针实证默认=paper。
- **待 owner**:他侧验收=Update→重启→**默认即暖纸书卷**,Settings 切 Glacier Blue 对比(注意:设置里主题名是英文,UI 语言纪律;他若要中文名一行改)。0.8.0 及以前的验收项一并看(色板已被主题包取代,以 0.8.1 为准)。
- **0.8.1 已发体验渠道(owner 点头『发』,2026-10-14 18:59)**:拒发闸过(staged 0.8.0→publishing 0.8.1)+UTF-16 核过(0.8.1 FOUND/0.8.0 absent)+update.json 无 BOM。过了验收删 docs/shots-theme/ 与桌面两个 demo 文件。

### 2026-10-14 · 0.8.0:墨与纸·全套界面统一(owner 报障三连),测完待发

- owner 看 0.7.23 后报:①树与文档颜色不和谐;②红框=项目标签向下蓝线×文件标签向上蓝线相撞;③两栏无层次感。demo 四方案(桌面 AIV-界面和谐-demo.html)→ owner 选 **C(赭石+文件标签单发丝线)+层次要更狠+代码面同纸**。
- 落地:app.css 令牌换血(三层阶梯 band→frame→paper,band 二次加深 #100e0b/#e2dbcc)、强调色蓝→赭石(与文档同族)、项目标签去线(相撞结构性消失)、选区暖色、MarkdownViewer 令牌接全局、代码/文本/JSON 同纸。Git 字母/危险红等功能色不动。全对 AA。
- 全档:vitest 90/90+phase3 88/88(+3 chrome 守卫;light_viewer_white 旧白底闸改判纸)+实拍视觉评审过(层次分明)。**版本 0.8.0(owner 指示升段,0.7.x 纪律翻页)**。
- **0.8.0 已发体验渠道(owner 点头『发』,2026-10-14 15:14)**:拒发闸过(staged 0.7.23→publishing 0.8.0)+UTF-16 核过(FOUND/absent)。他侧验收=Update→重启→双主题看整体同温。demo×2 验收后删。

### 2026-10-13 · 0.7.23:Markdown 纸感编辑部改版(owner demo 三选),测完待发

- owner 报「MD 渲染灰、排版不理想」→调研定案(计算样式取证,demo 四方案双主题实判)→ owner 三选:**C 纸感编辑部 + 88ch 限宽 + 代码语法着色**。
- 落地:渲染态 scoped 换暖纸世界(外壳/代码面保持冷灰——温度切换=模式信号,**要不要把代码/文本页签也统一暖纸,等他验收后他说话**);渲染器抽 markdownRender.ts+highlight.js(19 语言);**行宽契约翻案**:2026-10-10 拒的是冷底空白带,新方案纸底铺满,md_text_fills_area 闸改判新契约(88ch 页内探针)。对比度全对 AA。
- 全档:vitest 90/90+phase3 85/85(+7 守卫)+实拍视觉评审过;体积 +93KB JS(hljs 一次驻留)。版本三处 0.7.23。
- **0.7.23 已发体验渠道(owner 点头『发』,2026-10-14 00:48)**:拒发闸过(staged 0.7.22→publishing 0.7.23)+UTF-16 核过(FOUND/absent)。他侧验收=Update→重启→开任意 MD(亮暗双主题);过验收删桌面 demo;代码面要不要统一暖纸等他说话。

### 2026-10-13 · 0.7.22:页签批量关闭(owner 新需求),测完待发

- owner 需求原话:页签右键除了关闭自己,可①关闭左侧所有②关闭右侧所有③关闭该页签之外所有。
- 实现:store `closeSiblingTabs(left/right/others)`——**置顶页签豁免**(Pin=留住的契约,要关先取消置顶;这是我的工程默认,验收时他若翻案改"批量也关置顶"是一行 filter 的事);右键的页签(锚点)必存活,激活页签被关则锚点接管;逐个释放内容缓存。菜单三项带禁用态(某侧没有可关页签时置灰)。
- 验证:vitest 84/84+构建过+phase3 **78/78**(+8 守卫:三种清法×幸存集/置顶存活/锚点接管/禁用态);Rust 零改动免跑。版本三处 0.7.22。
- **0.7.22 已发体验渠道(owner 点头『发』,2026-10-13 17:08)**:拒发闸过(staged 0.7.21→publishing 0.7.22)+UTF-16 核过(FOUND/absent)。他侧验收=Update→重启→开一堆页签右键中间项,三项各试;置顶豁免默认若翻案,改 closeSiblingTabs 的 filter 一行。

### 2026-10-12 · 0.7.21:HTML 双报(换行缺失+Open in Browser 弹错),修复完待发

- owner 使用反馈第一报(带两截图):①打开 HTML 无软换行,横向拉特别长;②右键 Open in Browser 弹「Windows 找不到文件 file:///C:/…」,而**双击同文件正常开浏览器**(关键对照)。触发条件明确,免问节奏。
- 根因②:`open_in_browser` 把 html 拼 `file:///` URL 交 opener→**open crate 5.4.4**(Windows 后端=PowerShell→explorer 链,非 ShellExecuteW);Test-Path 对 URL=False→Start-Process 失败→explorer 弹错框(detached spawn 让应用侧无感)。修=html 交**路径**给 `open_path`(=双击语义,owner 机器 .html→QQBrowser);`.url` 分支白名单不动。①=CodeViewer 缺 `lineWrapping`,一行补上(短行不受影响)。**教训 L49**(file:/// 是 Windows Shell 与浏览器的三不管地带)。
- 验证:cargo 110/check 0/0+vitest 84/84+phase3 70/70(opener 授权双拒守卫原样过);换行=一次性 CDP 探针实证折行;浏览器=零打扰证据链闭合(Test-Path 实测+注册表关联+owner 已验双击),终验走 owner Update 路径。
- **0.7.21 已发体验渠道(owner 点头『发』,2026-10-13 11:01)**:拒发闸过(staged 0.7.20→publishing 0.7.21)+UTF-16 核过(FOUND/absent)。他侧验收=Update→重启→开那个 HTML 文件看换行+右键 Open in Browser 看进浏览器。

### 2026-10-12 · 三件验收全过(spec-011/014/015 → Done),进入使用反馈模式

- owner 原话『上面这几个项目可以都先过了吧,但过了不代表后面不会改……到时候再告诉你』→ spec-011(体检+T3)/spec-014(视觉)/spec-015(项目页签拖拽)全 Done,验收原话落各自 §六。
- 当前模式:**他日常用、报问题、我修**——报障处理照黑线案规格(截图+触发条件+节奏先问清)。
- 挂起:NSIS 打包三选一(发布动作,他喊才动);0.7.12 冻结修复持续现场验证(无再报=弱通过)。

### 2026-10-12 · 0.7.20:更新重启丢旗标修复(L48),黑线案真正收口

- owner『升级完还是不行,但副本没黑线』→零接触取证(psutil environ 双进程实读)定案:**更新器 relaunch 继承父进程 env,首写即赢闸门让新旗标每次更新重启后静默丢失**;修复=lib.rs env 补丁改幂等(缺啥补啥,端口按旗名查重),0.7.20 已发(UTF-16+旗标双核)。
- 全档:cargo 112+check 0/0+构建过;phase3 被 owner 试验副本(开发标识域)顶掉——环境性,前端与 0.7.19 全绿轮字节相同,**副本删除后补跑**。
- **终验已过(owner:三步完成,黑线灭)**;environ 实读旗标在位=取证闭环;副本已删,补跑 phase3 PASS+r3 8/8——**黑线案七轮全线收口**。
- 下一步:0.7.14–0.7.20 七版一并等 owner 验收(spec-014 视觉/spec-015 拖拽);spec-011 验收+NSIS 三选一仍挂。

### 2026-10-12 · 黑线案五轮:终判=呈现层伪影,试验副本已交 owner,🔴 别碰他的实例

- owner 两度给关键证据:拖窗自检(线跟窗走,推翻我'面板'误判)+**快速连点才触发**;快速连点复现时同窗口期 72 帧强制合成截图全零命中(owner 眼见线在)⇒铁证=线在应用像素之上、面板之下=DComp 呈现层。**owner 明令:不许再动他正在用的实例;方案一律走独立副本**。
- 试验修(单变量)=lib.rs 默认参数 `--disable-direct-composition`,构建 **0.7.19 试验副本**放 `Desktop\AIV-黑线试验版\`(dev 标识/独立存储/永不自动更新;cargo 112+check 0/0+phase3 PASS;正式渠道未发)。副本验证已过(owner 亲测黑线灭)→ **0.7.19 已发正式渠道**(UTF-16+旗标双核;等 owner Update+重启+快速连点终验;确认后可删试验副本——副本占开发标识域会顶掉 e2e)。
- 版本三处已到 0.7.19(未发布);0.7.14–0.7.18 验收仍等 owner。

### 2026-10-12 · 点击黑线三报结案:非软件(显示器面板伪影),L47

- owner 报'点项目页签必现黑线'+**截图拍不到/肉眼可见/数秒自消** ⇒ 直连逐层排查(进程/窗口/DOM/computed/根变量/CDP 真实输入点击+逐帧录屏)全零异常 ⇒ **面板伪影**(项目切换=大面积深字白底翻转,VA 拖影);给了 owner 拖窗自检法。**拖拽黑线=滚动条,已在 0.7.18 修复——两条黑线两个根因,别混**。
- 下一步:0.7.14–0.7.18 一并等 owner 验收。

### 2026-10-12 · 0.7.18 黑线修复+发布事故重发,等 owner Update+重启

- owner 报"拖动项目页签冒黑线(连拖必现,瞬态)"→探针复现定性=**横向滚动条滑块**(拖拽越缘触发
  overlay 滚动条浮现);修=html+两页签条 `scrollbar-width: none`(滚动功能保留)。
- **发布事故(L46)**:首轮发版漏 bump 版本→贴错标签的修复构建上架;owner 一次成功一次报错,
  之后按钮永灰、运行进程无修复(live-inspect 定案)。补=bump+重发真 0.7.18(UTF-16 核)+
  **publish 脚本加同版本拒发闸**。
- 下一步:owner 点 Update→**重启**(修复只在下次启动生效)→黑线验收;0.7.14–0.7.18 一并收口。

### 2026-10-12 · spec-015 项目页签拖拽换位 InTest:0.7.17 已发,等 owner 验收

- owner 增量需求"项目页签也能互相移动,吸取文件页签的教训"→**模型 1:1 复用**文件页签 L10 方案
  (双取消/半区/空带;拖拽≠切换;持久化=数组序零新字段);store 加 reorderProjects/moveProjectToEnd。
- recent-suite +6 守卫**一次全过**(21/21——复用打磨过的模型,零返修);指示线截图亲验;
  check 0/0+phase3 PASS+r3 8/8;0.7.17 发体验渠道(UTF-16 核)。
- 下一步:owner Update→验收原话落 spec-015 §六→Done;spec-014 视觉验收也等他(见上条)。

### 2026-10-12 · spec-014 视觉改版 InTest:0.7.15 返修已发,等 owner 验收

- owner 经双 Skill 评审(frontend-design+impeccable,19/40,快照 `.impeccable/critique/2026-10-12T09-25-27Z__src-app-svelte.md`)
  拍板 **A 克制专业/一步到位/亮色为主,布局不动** → 同日立 spec-014→施工→InTest→发版一条龙:
  三档字阶+语义色统一(--danger 唯一红/--accent-soft 染层/--accent-strong 实底)+暗色三面阶梯+
  **Icon.svelte 16 枚内联 SVG**(Unicode/emoji 清零)+项目**首字徽标 hash 色身份**+文件**类型图标族**
  (与查看器路由同源)+**两级标签正交**(项目条 40px 底条/文件条 28px 顶线)+100ms 过渡。
- 质量口:对比度 WCAG 全数值实测(SPEC §六账本),两处返修(亮面徽标字母压暗/Up-to-date chip 分主题);
  截图自检 7 张双主题(visual-check-014.py);全档绿 check 0/0+vitest **84**(+20)+phase3 70+git 33+
  recent 15+r3 8+pdf 23;e2e 断言按 **L44**(绑 data 属性不绑字形)同步三处。
- **0.7.15 返修**(owner 截图"×都看不到了"):0.7.14 曾给页签关闭钮加悬停才显形(非方案内)→恢复常显;
  check 0/0+phase3 PASS+r3 8/8+截图重验。同日**异地备份建线**(remote backup=GitHub SSH,规则住
  architecture §0;owner 确认项=库可见性 Private)。
- **0.7.16 二次返修**(owner 二报"啥回来了?你这是怎么验证的?"):live-inspect 直连实测=0.7.15
  修复确已生效但 × svg 只有 4×12px——真根因=按钮 UA 默认 padding 吃掉内容区(SVG 静默缩扁,文字
  时代无害)+长名截断挤压;修 padding:0+flex-shrink:0;**验证升级=visual-check 几何断言**(svg 盒
  ≥11px,两轮拦下坏构建);教训 **L45**(截图/视觉模型/像素桶全在 4px 细条上翻车,终审=几何断言)。
- 下一步:**owner Update 0.7.16 → 验收原话落 spec-014 §六 → Done**;spec-011 验收仍等他(§〇)。

### 2026-10-12 · 置顶星标改行尾图钉 0.7.13 已发(等 owner 点 Update)

- owner 截图报:置顶文件夹因名称前★占了子级缩进列,父子同名列层级不可辨;按其改法=标记移**行尾**+
  **图钉形状**(与页签置顶同语言 📌);可视化自检亲验层级立辨。
- 全档绿(check 0/0+vitest 64+phase3 70+r3 8+pdf 23);0.7.13 已发体验渠道。

### 2026-10-12 · 冻结大案定位+修复 0.7.12+活体直连通道(等 owner Update+现场验证)

- 现场#3 的 MISMATCH 行实锤断链层(仅 viewer 派生死);本地 96 轮仅 1 中(≈2%,A/B 不可行)
  →机理修复:**App 工作区按 rootPath keyed**(切项目=干净重挂,订阅不跨重定向变陈旧)
  +projectTabs() 创建路径回读代理;全档绿(cargo 112+phase3 70+git 33+recent 15+r3 8+pdf 23
  +vitest 64+check 0/0+probe 6/6),0.7.12 已发体验渠道。
- **活体直连**(owner"直接获取我本地软件里的信息"):dev/体验版常开 CDP 9322
  +window.__aiv.snapshot() 只读探针+live-inspect.py(绝不 launch/kill/focus);实测附身运行中
  实例全量吐出 ✓;生产打包须关端口(spec-011 NSIS 步记账)。
- 下一步:owner Update→日常用;再冻结**别重启,喊我上门**;spec-011 验收仍等 owner。

### 2026-10-12 · 冻结大案二次现场+取证升级 0.7.11 已发(等 owner 点 Update)

- owner 现场报"切任何页签内容不变"+导诊断:**铁证**=14:09:50–53 三次快速项目切换后,四次页签
  操作零 viewer 事件(store/页签条活性正常,live-check 双证一致;环零报错=信号图级静默失联,
  非异常);本地两版 42 轮(快速切换/嵌套项目根/盘上搅动)未复现——按纪律不动行为代码,装取证。
- 0.7.11(取证向):viewer `data-rel` 标记+诊断导出 **MISMATCH 行**+console.error/warn 入环(去重)
  +四条盲路径补记(cycle/neighbor/re-open/add);phase3 +2 **内容身份守卫**(70/70——此前所有
  套件只查页签名+类名,从不查内容身份,这正是三轮复刻全绿而 owner 客户端冻结的原因);
  r3 8/8+pdf 23/23+vitest 64+check 0/0;已发体验渠道(UTF-16 核)。
- 下一步:owner 点 Update 装上取证版;**再现即导出**(新导出自带 mismatch 行)→根因→修复;
  T3 已全过,spec-011 验收仍等 owner;应急恢复配方见 §〇。

### 2026-10-12 · T3 全量基准跑完(A–I+Baseline 全过),等 owner 验收 spec-011

- owner"开跑"(红线授权)→ 新建 scripts/e2e/benchmark-suite.py(A–I+Baseline 合一,九档全跑门全过,
  私有字节全进程树口径)。关键数:前端就绪 ≤1.2s/空闲 CPU 0.12 CPU·s/min/空闲 RAM 200.2(150 target ⚠ 非 gate)/
  10 页签 +25MB/4 项目恢复 685ms/10.5 万文件零递归扫描/Agent 锤击防抖 3.5:1/PDF 5 页签 1.6×/25k 行 diff 截断 182ms/
  git-suite 33/33。全文=testing.md §4 T3 行。
- 附带两判:①PDF 反复开关 5 轮+强制 GC 探针=渲染进程平台化、GPU 光栅缓存非单调 ⇒ **无应用侧无界泄漏**
  (Phase 5 单轮"无泄漏"弱判断升级为有界判读);②基建发现 **L42**(window_of 停错窗)。
- 下一步:owner 验收原话落 spec-011 §六 → Done → NSIS(webviewInstallMode 三选一点头)。

### 2026-10-12 · spec-013 验收 Done(0.7.10),主线=T3 全量基准待 owner 点头

- owner 验收原话"过了。进入下一个需求"落 SPEC §六,spec-013 Done(遗留零,开关常开)。
- 下一步 = T3 全量性能基准(A–I 档+Phase 1 Baseline,数小时):**红线=开跑前 owner 批**;
  已向他说明 T3 内容,等点头。跑完 → spec-011 复验 → Done → NSIS 打包三选一点头。
- 挂账不变:冻结 bug 取证(§〇)/异地备份 remote。

### 2026-10-12 · spec-013 前端加固批 0.7.10 已发,等 owner 验收(已验收,留档)

- owner"发版没那么急,先做这个需求,清掉这个问题"(=清 spec-012 D12 记档的 60 处,T3 顺延)
  → spec-013 立项开工;60 处清零(产线 22 守卫/结构改写+测试 38 断言,归型清单 SPEC §六),
  **noUncheckedIndexedAccess 常开**——此后新代码同类隐患编译期拦截。
- 全档全绿:check 0/0+vitest 64+phase3 68+git 33+recent 15+r3 8+pdf 23;cargo/watcher 零改动免跑;
  0.7.10 体验渠道已发(VERSIONINFO 核过)。
- 挂账不变:冻结 bug 取证(§〇)/异地备份 remote。

### 2026-10-12 · spec-012 验收 Done,主线交棒 T3 全量基准

- owner 原话"spec012可以done"落 spec-012 §六(InTest→Done 硬门过);INDEX 同步两行
  (spec-012→Done 冷却待搬;spec-011 去处切"下一动作=T3,开跑前按红线再确认");
  评审报告 git mv → history/code-reviews/(INDEX 快照轴登记;断链修指四处:spec-012 头引/INDEX
  两行/progress 时间轴)。
- 下一步 = **T3 全量基准:开跑前找 owner 再确认一次**(红线"全量测试批准";预告授权留痕在
  INDEX spec-011 行)→ 跑完 spec-011 复验 → NSIS 打包届时点头(webviewInstallMode 三选一)。
- 遗留仅 L-c6 记档:tsconfig noUncheckedIndexedAccess 实测 60 处/8 文件,超 D6 止损线 20 未在本批清,
  去处=下一前端专项批次(2026-10-12 owner 问询过是什么,已在对话中解释)。

### 2026-10-12 · 本段收口:code review→修复批 0.7.8→高亮返修 0.7.9,主线交棒新对话

> **新会话从这接** —— 读 AGENTS.md 开机三步 → 本页 → specs/spec-012-code-review-fixes.md(§六)+lessons L41。
> 本段全程:全面 code review(报告 44 条)→ owner"开工,完成spec012" → 43 条一批修完(42 落地+L-c6 止损)
> → 全档回归全绿 → 0.7.8 发体验渠道 → InTest 报障(右键动作后树高亮)当日返修 0.7.9 再发。
> 全程蒸馏在 history/progress/progress-2026-10.md(Grep spec-012/0.7.8/0.7.9/L41)。

- 交接要点:①体验渠道当前版 **0.7.9**,spec-012 验收已过(见上条)——评审报告已归
  history/code-reviews/ 快照轴;②T3 全量基准=V1.5 §162–§173+testing.md
  §4.9 口径,owner 已预告授权(原话留痕在前段收口条,蒸馏件可 Grep "T3 排期授权");③NSIS 打包须届时点头
  (webviewInstallMode 三选一,spec-012 D7);④新报障第一动作=Settings→Export Diagnostics 同机直读;
  ⑤动 watcher 链发版前必跑 freeze-guard;⑥tsconfig 收紧记档待清(60 处,去处=下一前端专项批次)。
- 挂账不变:冻结 bug(取证路径见 §〇)/异地备份 remote(V1 验收后 owner 亲手)。
- ⚠️ docs/AI-Project-Guide/ 的未提交改动归另一会话,勿动勿提交勿还原。

## 二、为什么这么改(当批关键取舍;只在"后人容易被顺手的改法改回去"处留一句)

- **~~不另建 spec.md / roadmap.md / specs/~~**(2026-10-01 改口,出处:owner"每一段开发都要专门写一个 Spec 文档再开发";
  同日二次收紧:specs 按指南落仓库根目录、spec-NNN 编号、INDEX 台账、workflow 状态机):
  现规矩 = **每个 Phase 开工前按 docs/workflow.md 状态机立 SPEC(根目录 `specs/spec-NNN`,编号与 Phase 对齐)**。
  spec-002 起执行,spec-001 追溯建档。原取舍(V1.5 兼任 spec/roadmap、待痛点出现再建)低估了"动代码前要有可审的实现方案与状态台账"这一痛点;
  V1.5 仍兼任产品规格与 roadmap(需求真值),specs/ 装实现方案与状态,两层用指针互指不抄正文。
- **需求变更走增量修订 + 变更审计(V1.5 §193),禁止整篇重写**:V1.2→V1.3→V1.4 三次整篇重写
  每次都丢过已确认规格,V1.5 起改为"只改明确条目+审计清单"后未再发生回归。
- **版本段 0.7.x(2026-10-11 起)**:owner 明令"版本升到0.7"——D7 规则(0.6.x 固定递增不跳段)的逃逸条款
  "直到 owner 另有指令"首次使用;递增纪律不变,只是换段。

## 三、挂账区:等 owner 的事 + 非 SPEC 零散待办(一行一件,带去处)

> 债务表(debts.md)未建的阶段,这里就是**全部待办的家**;待办散落/约超 10 条 → 该建 debts.md。

| 事 | 去处(归谁·什么时候) | 提出日期 |
|---|---|---|
| **0.8.18 按路径定位验收**:新机已装体验版客户端(桌面快捷方式,开机即 0.8.18 无需 Update) | owner:双击桌面「AI Project Viewer」→①Ctrl+L 或侧栏🔍,粘贴任意文件完整路径(资源管理器复制的/本应用右键 Copy Absolute Path 带引号的)→Enter:跳到该项目、树展开滚到该文件、右侧打开;②粘贴文件夹路径→树里高亮并展开;③粘贴不在任何项目里的路径→红色提示界面不动;④中文界面对话框是中文;⑤看侧栏三个图标齐不齐 | 2026-10-31 |
| **0.8.16+0.8.17 exe 卡按钮与信息卡改版合并验收**(0.8.15 渲染裸文本+0.8.16 返修+0.8.17 等宽/放大改版) | owner:Update→重启→①点任一 .exe:真按钮(边框/浅底/圆角)且 **Run 与 Show in File Explorer 等宽**;②点 mp4:**卡片明显变大**、按钮等宽;③右键文件→Properties:对话框按钮与卡片按钮同高;④未信任项目首点 Run 仍弹信任确认 | 2026-10-26 |
| **0.8.14 语言切换验收**:安装包已同步重打入 `离线安装包/`(两语言一包);中文界面术语译法按 VS Code/Windows 惯例,不顺眼随时报 | owner:①Update→重启→Settings→Language→简体中文:全界面+右键菜单变中文;②重启后仍中文;③切回 English 立即回;④(可选)拷 0.8.14 安装包到别人电脑装,里面同样能切中文 | 2026-10-26 |
| **0.8.13 正式安装版验收**:安装包在仓库 `离线安装包/`(~210MB,gitignore);未签名→他人电脑首装弹 SmartScreen 蓝警告=预期(「更多信息→仍要运行」) | owner:①拷到一台别人的 Win10/11 电脑双击装一遍(断网也能装=离线引擎真验);②自己 Update→重启(无感,补齐到 0.8.13) | 2026-10-26 |
| **0.8.1–0.8.12 验收:✅2026-10-24 全过**(⑪ 先逐项验,①–⑩ owner『上面这些可以全过掉』;收尾=shots-theme 已删/桌面 demo 他自清) | owner Update→重启→①默认暖纸书卷+Settings 切 Glacier Blue;②开 V1.5 FINAL 看围栏着色与空档;③开 report.md 看行内代码底色块;④右键文件/文件夹/标签标题复制路径,粘贴出来首尾带双引号;⑤开带 `---` 的文档,分隔线处只剩空白无符号;⑥让别的 Agent 往**非激活项目**写文件,切回即见;⑦HTML 图标=`</>` 形与 MD 可辨;⑧右键文件→Properties 看修改日期,git 仓库文件有 History 区(无作者名),弹窗顶部路径可划选复制;⑨PDF 搜词有 amber 高亮/清空即清/划词不遮字/研报向上拖不全选;⑩视频:单击=信息卡(不弹播放器)/卡上按钮或右键 Open=一键开播放器/二进制与大文件卡同有按钮;⑪外开即时反馈:点击瞬间 Opening 提示、2 秒连点不多开(**✅2026-10-24 owner 验过:弹出信息已弹出,验收通过**;提速为机制清理,0.4s 埋在播放器冷启动里不可感——他已知悉);过了删 docs/shots-theme/ 与桌面两个 demo 文件 | 2026-10-14 |
| **0.8.0 墨与纸全套验收**:已发体验渠道(2026-10-14 15:14,owner 点头);**0.8.1 换装后其色板已被主题包取代,验收以 0.8.1 双主题为准** | owner Update→重启→看整体;过 0.8.1 后本行并入其验收;两个 demo 文件一并删 | 2026-10-14 |
| **0.7.23 MD 纸感改版验收**:已发体验渠道(2026-10-14 00:48,owner 点头) | owner Update→重启→开任意 MD 双主题验收;过了删桌面 demo 文件;代码/文本面要不要也换暖纸,等他定 | 2026-10-13 |
| **0.7.22 页签批量关闭验收**:已发体验渠道(2026-10-13 17:08,owner 点头) | owner Update→重启→右键中间页签试 Close Others/Left/Right 三项+置顶页签不被清;过了划掉 | 2026-10-13 |
| **0.7.21 HTML 双报修复验收**:已发体验渠道(2026-10-13 11:01,owner 点头) | owner Update→重启→开 HTML 看换行+右键 Open in Browser 看进浏览器;过了就在本表划掉 | 2026-10-12 |
| ~~建异地备份 remote~~ | **已建线清偿(2026-10-12 owner 委托指令)**:remote `backup`=GitHub SSH,首推 main 核 0;规则八条住 architecture §0「备份规则」;遗留 owner 确认项=网页上看一眼库是 **Private** | 2026-10-01(2026-10-12 清) |
| **内容区冻结 bug**:owner 客户端切任何页签,页签条/树高亮都变但主区内容停在旧文件(2026-10-11 报障,三次现场) | **修复已随 0.7.12 发**(D12 工作区 keyed),待 owner 日常使用现场验证;若再现:别重启,live-inspect 直连 9322(见 §〇) | 2026-10-11 |
