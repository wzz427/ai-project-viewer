# SPEC-022-关机弹窗(重启时冒出的 git.exe 错误框关不掉)

> 状态:见 specs/INDEX.md 那一行(唯一真值,本页不抄)
> 创建:2026-11-18;Pre-Draft 讨论 = owner 报障(带手机照片)+另一 AI 初判,本 SPEC §一为复核结论;同日 owner 拍板「修(推荐)」后开工

## 〇、值不值得做(两栏三出口)

- 好处:owner 每次重启,只要 ProjectViewer 开着且激活项目有文件动静,就**有概率弹 `git.exe - Application Error (0xc0000142)` 错误框卡住重启**(2026-11-18 17:11 实发一次,"14 个应用关机屏"被它骑脸);修掉=本项目从此不可能以任何子进程拖住关机。受影响=owner 本人,触发即 100% 卡关机。
- 代价:git.rs 一个 Windows 分支函数+spawn() 一行闸+3 个 cargo 测试,半天内。可能碰坏什么:关机瞬间最后一批 git 刷新被跳过——无感(§20 git 快照零持久化,下次启动全量重读)。
- 判:**值→做**(用户能感觉到的 bug 不上秤,一律修);按 2026-10-31 规,方案落纸面停下等 owner 确认。

## 一、Pre-Draft 结论(证据复核)

**事件还原(坐实的部分):**
- 照片:关机屏"正在关闭 14 个应用"上叠 `git.exe - Application Error 0xc0000142` 框;水印 2026-11-18 17:12。
- System 日志 Event 1074:**17:11:40 发起重启**(时间线吻合:发起→关机屏→17:12 拍照)。
- 0xc0000142 = 进程在"会话正在结束"的窗口里被拉起、加载器初始化失败的**确定性症状**——不是 git 坏了,是"关机途中有人启动了 git.exe"。该错误框由系统加载器弹出,`CREATE_NO_WINDOW` 拦不住(我们 git.rs:45-51 早有此旗,与本弹窗无关)。

**本项目的自动链(代码坐实,是全机唯一查到的"文件变化→自动拉 git"后台路径):**
`watcher.rs`(400ms 防抖,盯激活项目根)→ `fs-changed` → `watcherStore.svelte.ts:138` **每批直调** `refreshGitNow`(注释明说不做防抖)→ `git_snapshot` 命令 → `git.rs:584 git status --porcelain=v2` → `git.rs:64 spawn()`。
关机场景成立的条件:激活项目(MyProxy,`state.json` 内容证实)目录里有别的程序在关机时写文件——照片里 `MyProxy · 0.7.84` 本身就在被关闭名单里,它在退出时刷日志/状态文件是大概率事件。**代码里没有任何关机/会话结束闸**(`rg -i 'endsession|shuttingdown|shutdown|logoff'` src-tauri 全空)。

**归因三嫌疑(诚实版):**
| 嫌疑 | 判 | 依据 |
|---|---|---|
| ProjectViewer | **可能,未实锤** | 自动链代码坐实+MyProxy 正被关闭会制造文件动静;但"当时在运行"无正面证据(应用数据目录 11-18 零写入,state.json mtime 10-31)——开机在跑但全天零状态变化时数据目录可以零写入,故不能排除也不能坐实 |
| ZCode | 可能 | 在关机名单上,常驻且频繁拉 git;关机瞬间若有后台 shell/git 轮询在飞,同样弹此框 |
| MyProxy 应用 | 基本排除 | 源码里 git 调用全在 `tools/`、`tests/`(手动/CI 开发工具),运行中的代理应用退出不拉 git |

另一 AI 的「17:11:38 保存的当前项目就是 MyProxy」:**未能在任何文件上复核到**(state.json mtime=10-31,应用数据目录今日零写入),不作依据;时间上倒与 1074(17:11:40)贴近,可能看的就是系统事件。

**结论**:归因可以不闭环——"本项目在关机窗口自动拉子进程"是**确定性缺陷**,0xc0000142 是其必然症状,无论本次弹窗是谁家的都修;修完后若复发,即证明是 ZCode 等他方,排除法自然闭环。

- 核心选择题(呈 owner):修法 A(推荐)= git 唯一出口 `spawn()` 一处闸;B = 不修记账观察。推荐 A,理由见 §四。
- 标杆对照:本应用其余拉子进程处(run.rs 脚本/handoff 移交/updater)全是**用户动作触发**,关机场景不会自己发生;唯一"无人在场也自动拉"的就是 git 刷新——闸打在它唯一出口上,是结构性收口不是补丁(判据:换任何项目,「后台自动 spawn 必须过会话结束闸」照样成立)。
- **界面确认**:N/A(零界面变化)。

## 二、需求正文(R 编号;使用者视角)

| R# | 需求(使用者视角) |
|---|---|
| R1 | Windows 关机/注销进行中,ProjectViewer 不再启动任何 git 子进程:监视器触发的刷新一律跳过,不弹任何框、不写任何文件、不拖慢关机;下次启动 git 状态照常全量刷新(§20 既有行为) |
| R2 | 关机前的正常使用逐位不变:文件变化→git 刷新的手感、频次、结果与 0.8.32 一致 |

**反例规则(不许做什么)**:R1 的跳过不得让界面留下「git 未安装/缺失」误报;不得在关机瞬间做任何落盘(日志也不写)。

## 三、验证标准(V 编号)

| V# | 对应 R | 什么样算对(可判定) | 自动/人工 |
|---|---|---|---|
| V1 | R1 | 会话结束判定=true 时 `spawn` 返回 Err 且**未创建进程**(注入判定函数,纯分支断言) | 自动 |
| V2 | R1 | 该 Err 不落入 `missing` 分支(`io_kind_missing`=false 走 msg 路径,不显示"git 缺失") | 自动 |
| V3 | R2 | 会话结束判定=false 时行为与现状逐位一致(既有 cargo 全绿即证)+判定函数在非关机态返回 false(真机调用) | 自动 |
| V4 | R1 | human:应用开着+激活项目有文件活动时真实重启,不再出现 git.exe 错误框 | 人工 |

## 四、技术实现方案(确认后才开发)

- 动 `src-tauri/src/git.rs` 一处:`spawn()` 之前加会话闸;新增 `session_ending()`(Windows-only)。
- 关键取舍:零新依赖——不引 `windows` crate,直接 `extern "system" { fn GetSystemMetrics(nIndex: i32) -> i32; }`,`SM_SHUTTINGDOWN = 0x2000`(非零=会话正在关)。edition 2021,普通 extern 块即可。调用成本≈一次用户态查询,相对 spawn 一个进程可忽略。

### 决策依据(后续翻案只翻这节)

| 结论 | 理由 | 当时排除了什么 | 为什么排除 |
|---|---|---|---|
| D1 闸打在 `git.rs spawn()` 单点 | 全部 git 调用(status/diff/log)都过 `run_git`/`run_git_capped`→`spawn()`(模块头注释明示"one spawn path");关掉一处=关掉全部 | 闸打在前端(不发 invoke) | 前端在关机时还剩多少生命期不可控;Rust 侧是最后一道、也是必经的一道 |
| D2 用 `GetSystemMetrics(SM_SHUTTINGDOWN)` | 关机/注销进行中该值非零,恰是 0xc0000142 的成因窗口;调用便宜、无权限要求、零依赖 | ①WM_ENDSESSION 钩子(tao 层没有现成事件,要动窗口过程) ②应用退出时停 watcher | ①为这一个场景动窗口过程属大炮打蚊子 ②停 watcher 管不住"关机已开始、webview 还在跑"的窗口期,闸必须贴着 spawn 才封得住 |
| D3 跳过=返回普通 Err(非 missing) | UI 正在死,快照进 error 态随进程消亡;绝不能映射 missing(下次启动 §20 全量重读,无脏状态可留) | 静默返回假快照 | 造假数据违反"零持久化=零污染"的 §20 契约 |
| D4 不给 run.rs/handoff/updater 加闸 | 三处全是用户动作触发(点按钮),关机途中无人点;自动路径仅 git 一条 | 全出口统一加闸 | 三处各加=为不存在的场景付三倍测试面;真出现"用户在关机屏上还点按钮"的场景时系统本身会拦 |

**同一条依据已同步写进它管的那段代码的头注释**(依据和它管的东西不许分家)——施工时落实。

竞态残留(记档,不修):判定→spawn 之间微秒级窗口理论可漏;对照 400ms 防抖粒度可忽略;若真漏,弹窗与本修法无关(概率工程上为零)。

## 五、测试覆盖矩阵(Draft→Ready 硬产物)

| R# | V# | 测法 | 所需夹具 | 状态 |
|---|---|---|---|---|
| R1 | V1 | cargo 单测:判定注入 true → `spawn` 返回 Err(把"是否闸"从"怎么闸"里拆出的纯函数) | 无 | ✓ |
| R1 | V2 | cargo 单测:该 Err 的 kind≠NotFound(`io_kind_missing` 返回 false) | 无 | ✓ |
| R2 | V3 | cargo 既有 146 项全绿 + `session_ending()` 真机调用(非关机态)=false | 无 | ✓ |
| R1 | V4 | 真实重启一次(owner 下次关机顺带观察) | 应用开着+项目有文件活动 | 待 owner(0.8.33 验收路径) |

## 六、变更与验收记录

- **2026-11-18 owner 拍板「修(推荐)」→同日施工毕→0.8.33 已发体验渠道(InTest)**。
- 实现:git.rs `spawn()` 拆 `spawn_gated(gate, args)`(D1 唯一出口一处闸);`session_ending()` Windows 直 extern `GetSystemMetrics(SM_SHUTTINGDOWN=0x2000)`,非 Windows 恒 false(D2 零依赖);拒绝时返回 `io::Error::other("session ending; git spawn skipped")`(D3 非 NotFound);模块头注释补会话闸一句。run.rs/handoff/updater 未动(D4 用户动作触发)。
- 测试:cargo **149/149**(+3:spawn_gate_refuses_when_session_ending[V1]/spawn_gate_error_is_not_git_missing[V2]/session_ending_is_false_on_a_running_machine[V3])+check 0/0+vitest 174/174+git-suite **33/33×2**(凡动 git.rs 必跑)+watcher-freeze-guard **PASS**(0/83,git_snapshot 路径发版前必跑)+phase3 **165 PASS×2** 零失败;freeze/update-watch/pdf 免跑(未触其域)。
- 发布:0.8.33 三处 bump;staged 0.8.32→publishing;exe UTF-16 核 0.8.33 FOUND/0.8.32 absent;update.json 144B 无 BOM。
- **下一动作=owner 验收(V4 人工)**:软件开着+激活项目有文件活动时真实重启一次→不再出现 git.exe 错误框;平时 git 徽标/面板/刷新照旧。**若重启仍弹 git.exe 错误框→归属 ZCode 等他方(排除法闭环),回报即查。**
- **Done(2026-12-17,整体收口)**:owner 对挂账清仓批(spec-028)方案回「按推荐来，开工」——即其 §五 #2「2026-10-26 以来一直挂着"等验收"的条目整体收口」取默认;此前原话「已经更新了。你要验收的东西太多了,我也不好说,就先这样吧。」一并照录。**未逐项验**(使用中发现问题照常报)。 **V4(真机重启不再弹 git.exe 错误框)未专项验**:若关机屏再见该框,回报即查——归属他方则排除法闭环(§一)。
