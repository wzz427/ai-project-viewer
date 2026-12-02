# SPEC-024-图片实际缩放比例与平滑缩放(Fit 显示实际比例 + 按钮基于当前比例 ×1.15 增减)

> 状态:见 specs/INDEX.md 那一行(唯一真值,本页不抄)
> 创建:2026-12-02;owner 截图报障 + 方案确认(「选项A,开工」)——A2 开工门已过。

## 〇、值不值得做(两栏三出口)

- 好处:打开任意大于视图区域的图片(独立图片文件查看器 + Markdown 点击放大弹窗)时,Fit 模式原本隐藏比例且内部 zoom 硬停在 1.0,导致①工具栏只看见静态 `100%` 按钮误导用户;②在 ~50% 下点 `+` 暴跳到 125%(放大 ~2.4 倍),点 `−` 跳到 80%(反而放大);③按钮 25% 步长偏粗。属用户直接感知的 bug,一律修。
- 代价:纯前端小改(一个纯函数模块 + 共享 ImageStage + ImageViewer/Lightbox 两处工具栏);Rust 零改动;内存账:挂载一个 ResizeObserver,切走或关弹窗即 disconnect,零新增常驻内存。可能碰坏什么:小图 Fit 显示不能大于 100%、首帧未加载防 NaN/0%、Lightbox 现有 7 次点击放大超舞台的 e2e 守卫随步长调整点击次数。
- 判:值→做(bug 必修 + owner 已确认方案与选项 A)。

## 一、Pre-Draft 结论

- 根因核实(读源码实锤):
  1. `ImageStage.svelte` 在 `mode === "fit"` 下靠 CSS `max-width/max-height: 100%` 缩放,从未计算实际渲染倍率,`zoom` 始终为 `1`。
  2. `ImageViewer.svelte` 与 `Lightbox.svelte` 在 Fit 模式下刻意隐藏百分比读数,工具栏上唯一百分号是写死的 `100%` 按钮;且 `100%` 按钮的 active 条件是 `mode === "actual"`,在 200%/60% 时也误亮。
  3. `zoomBy(factor)` 直接乘 `zoom`(=1),致 Fit 下首次 `+`/`−`/滚轮全部以 100% 为起点跳变。
- 核心选择题:步长二选一(选项 A 等比 15% `×1.15` vs 选项 B 固定 `±10%`) → **owner 拍板选项 A(等比 15%,与滚轮统一)**。
- **界面确认**:工具栏排布 `[Fit] [100%] [+] [−] 52% · 2320×1682` 已呈报 owner 并获确认。

## 二、需求正文(R 编号)

| R# | 需求(使用者视角) |
|---|---|
| R1 | 图片查看器与 Markdown 点图弹窗的工具栏,在 `+` / `−` 按钮右侧始终显示当前实际显示比例(如 `52%`),后接原图尺寸(如 `2320×1682`);Fit 模式下大图显示真实缩小比例,小图显示 `100%` |
| R2 | 处于 Fit 模式时,拖动窗口或拉动侧栏改变可视区大小,当前比例读数实时跟随变化 |
| R3 | 处于 Fit 模式时,点 `+` / `−` 或使用滚轮,一律基于当前实际比例按 15%(×1.15 / ÷1.15)增减,不再从 100% 暴跳;点 `−` 永远只缩不涨(含超大图自适应低于 10% 的情况) |
| R4 | 保留 `Fit`、`100%`、`+`、`−` 全部按钮;高亮态与事实一致:Fit 模式仅 `Fit` 亮,手动恰好 `100%` 时仅 `100%` 亮,其他手动倍率两模式钮均不亮 |
| R5 | 独立图片文件查看器与 Markdown 点击放大弹窗两处表现完全一致(共走共享 ImageStage) |

**反例规则**:不改变 `100%` 按钮点击行为(仍回到真实像素 1:1 并居中);不把小图在 Fit 下拉伸超 100%;图片尚未加载出尺寸时不闪现 `0%` 或 `NaN%`;不新增常驻内存(ResizeObserver 随卸载断开)。

**穷尽性清单**:状态=加载前(隐藏读数)/大图 Fit(<100%)/小图 Fit(=100%)/超大图 Fit(<10%)/手动 100%/手动其他倍率/切图重置;触发=按钮/滚轮/窗口或侧栏缩放;双主题(Warm Paper / Glacier Blue)+ 双语言(en/zh)+ 两入口(ImageViewer/Lightbox);持久化=N/A(瞬态视图)。

## 三、验证标准(V 编号)

| V# | 对应 R | 什么样算对 | 自动/人工 |
|---|---|---|---|
| V1 | R1/R3/R4 | vitest 覆盖纯函数:大图/小图/0 尺寸 fitScale、有效倍率、×1.15 步进、超大图 <10% 下限保护、上限 800%、+ 后 - 可逆、isActual100Active 三态 | 自动 |
| V2 | R1/R3/R4 | e2e(文件查看器打开大图如 2320×1682):初始 Fit 态 `.zoom-pct` 显示真实缩小比例(<100%,与 renderedW/naturalW 吻合 ±1%)且 `Fit` 亮 `100%` 不亮;点 `+` 后比例≈fit×1.15(非 125%)且画面等比增大、两预设钮均不亮;回 Fit 后点 `−` 画面缩小且比例<fit(非跳 80%);点 `100%` 后显示 `100%` 且 `100%` 亮 | 自动 |
| V3 | R2 | e2e:大图在 Fit 态下改变窗口/舞台宽度,`.zoom-pct` 读数实时随之改变并与新 renderedW/naturalW 一致 | 自动 |
| V4 | R5 | e2e(Markdown 弹窗打开大图):初始 Fit 显示真实缩小比例(<100%),点 `+` 基于该比例 ×1.15 增长不暴跳;既有弹窗全部守卫(含越过舞台宽度/拖动/窗口移动)全绿 | 自动 |
| V5 | R1/R4/R5 | 双主题(paper/glacier)+ 文件查看器/弹窗大图 Fit 与缩放态截图经视觉模型终审:百分比紧邻 +/- 右侧、清晰不抖动、按钮高亮准确 | 自动(视觉终审) |
| V6 | R1–R5 | owner Update 后打开截图原图验证:工具栏显示 ~50% 多、点 + 平滑放大、点 100% 才到原尺寸 | 人工 |

## 四、技术实现方案

- 新增 `src/lib/services/imageZoom.ts` + `src/lib/services/imageZoom.test.ts`(纯数学与状态判据)
- 改 `src/lib/components/Viewers/ImageStage.svelte`:
  - 绑定 stage DOM 元素 + `$effect` 挂 `ResizeObserver`(卸载时 `disconnect()`)跟踪 `stageSize`
  - `$derived` 计算 `fitScale = computeFitScale(natural, stageSize)` 与 `effectiveZoom = effectiveScale(mode, zoom, fitScale)`
  - `onview` 回调增传 `effectiveZoom`
  - `zoomBy(factor)` 当 `mode === "fit"` 时以 `fitScale ?? 1` 为起点走 `stepZoom`,而非硬用 `zoom`(=1)
  - 滚轮同样使用 `ZOOM_STEP_FACTOR`(1.15)
- 改 `src/lib/components/Viewers/ImageViewer.svelte` 与 `src/lib/components/Lightbox.svelte`:
  - `+`/`−` 按钮改用 `ZOOM_STEP_FACTOR`(1.15)
  - `100%` 按钮高亮改用 `isActual100Active(view.mode, view.zoom)`
  - 加减号右侧新增 `.zoom-pct` 常显 `formatZoomPercent(view.effectiveZoom)`(`tabular-nums` 防数字抖动),后接原图尺寸(保留 `.readout`/`.muted`)

### 决策依据(后续翻案只翻这节)

| 结论 | 理由 | 当时排除了什么 | 为什么排除 |
|---|---|---|---|
| D1 缩放数学抽成纯函数 `services/imageZoom.ts` | 逻辑可被 vitest 穷尽单测;ImageStage/ImageViewer/Lightbox 共享同一 `ZOOM_STEP_FACTOR`,绝不漂移 | 写在三个 Svelte 组件里各写一份常量 | 易漂移且难覆盖超大图/零尺寸边界 |
| D2 Fit 实际比例用 `ResizeObserver` 监听 `.stage` `contentRect` 算 `min(1, w/nw, h/nh)` | 纯几何无回流环,拖动窗口/侧栏实时更新,与 CSS `max-width/height: 100%` 精确等价;组件卸载即 disconnect 零驻留 | 每次读 `img.getBoundingClientRect()` | ResizeObserver 听 stage 更直接,不依赖 img 重排顺序且不需双监听 |
| D3 按钮与滚轮统一用等比 `1.15` 步长(owner 拍板选项 A) | 低倍细腻(52%→60%→69%)、高倍不慢,+ 后 - 严格可逆、与滚轮手感一致 | 保持 1.25 / 固定 ±10% | 1.25 偏粗;owner 选 A |
| D4 超大图下限放宽为 `min(0.1, max(0.01, fitScale * 0.25))` | 若超长图 Fit 本身只有 7%,硬卡 10% 下限会让点 `−` 反涨到 10%;放宽后任何图点 `−` 只缩不涨 | 固定下限 0.1 | 超大图反直觉回弹 |
| D5 `100%` 按钮仅在 `mode === "actual" && Math.round(zoom*100) === 100` 时高亮 | 避免在 200%/60% 时误亮;小图 Fit 态虽为 100% 但仍属自适应模式,由 `Fit` 持有高亮 | 沿用 `mode === "actual"` | 用户放缩到任意比例时误以为还在 100% |
| D6 百分比独立为 `.zoom-pct` 紧邻 `−` 右侧常显,尺寸信息在其后保留原类名 | 符合 owner 位置建议;数字用 `tabular-nums` 不左右跳动;保留 Lightbox `.readout` 尺寸读数兼容既有守卫 | 仍拼在尺寸末尾且 Fit 下隐藏 | 视觉重心偏后且未解决 Fit 看不见比例的问题 |

## 五、测试覆盖矩阵

| R# | V# | 测法 | 夹具 | 状态 |
|---|---|---|---|---|
| R1/R3/R4 | V1 | vitest `imageZoom.test.ts`(6 项) | 无 | ✓ 6/6 PASS |
| R1/R3/R4 | V2 | phase3 `image_file_viewer_fit_scale_and_step` | 现场建 2320×1682 大 PNG(测完删) | ✓ PASS×3 |
| R2 | V3 | phase3 `image_file_viewer_fit_scale_tracks_resize` | 同上 + 拖宽侧栏 300px 后复位 | ✓ PASS×3 |
| R5 | V4 | phase3 `md_lightbox_fit_scale_and_step` + 既有 lightbox 全部守卫(超舞台点击次 7→10 适配 1.15 步长) | 现场 MD 引用大 PNG(测完删) | ✓ PASS×3 |
| R1/R4/R5 | V5 | offscreen 真实截图×4(paper Fit 41% / paper + 48% / glacier 100% / lightbox Fit 43%)视觉终审 | 临时项目(测完删) | ✓ 4/4 PASS |
| R1–R5 | V6 | owner 升级 0.8.36 亲验 | owner 原图 | 待 owner |

## 六、变更与验收记录

- **2026-12-02**：owner 截图报障 → 分析根因并呈报方案 → owner 确认「选项A,开工」→ 立项进 InDev → 同日施工毕→0.8.36 已发体验渠道(InTest)。
- 实现：新增 `src/lib/services/imageZoom.ts` 纯函数(`ZOOM_STEP_FACTOR=1.15`/fitScale/effectiveScale/stepZoom/formatZoomPercent/isActual100Active,D1–D5)+ 共享 `ImageStage.svelte` 挂 `ResizeObserver` 实时追踪 stage 尺寸(卸载即 disconnect,零常驻内存)并在 `zoomBy` 离开 Fit 时锚定 `fitScale` + `ImageViewer.svelte` / `Lightbox.svelte` 在加减号右侧常显 `.zoom-pct`(`tabular-nums` 不抖动)并修正 `100%` 按钮高亮条件。
- 全档验证：`pnpm check` 0/0、`npx vitest run` **183/183**(+6)、`phase3-suite.py` **170 PASS×3 连跑**(+3 新守卫,首跑照出测试脚本手写 `.tree-row` 误用现改 `tree_row()` 即绿,零产品改动)、真实截图×4(双主题+文件/弹窗)视觉终审 4/4 PASS；Rust 零改动故 `cargo`/git-suite/freeze-guard/update-watch 免跑。
- 发布：0.8.36 三处 bump(package.json/tauri.conf.json/Cargo.toml + Cargo.lock)；`publish-experience.ps1` 发布成功(staged 0.8.35→publishing 0.8.36)；产物核验 `ai-project-viewer.exe` UTF-16 `0.8.36 FOUND / 0.8.35 absent`，`update.json` 175B 无 BOM。
- **下一动作=owner 验收(V6 人工)**：点亮起的 Update 升级 0.8.36 → 重开截图里的 2320×1682 大图：工具栏 `+`/`−` 右侧直接显示真实比例(~50% 多)、`Fit` 亮 `100%` 不亮；点 `+` 平滑增 15%、点 `−` 正常缩小、点 `100%` 回到原图 1:1；Markdown 文档里点击大图弹出的窗口表现一致。
