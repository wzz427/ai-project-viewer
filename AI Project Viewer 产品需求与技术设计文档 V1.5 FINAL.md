# AI Project Viewer 产品需求与技术设计文档

**版本：V1.5 FINAL**  
**状态：V1 唯一有效 Development Baseline**  
**首发平台：Windows 11**  
**产品类型：本地桌面应用**  
**推荐技术栈：Tauri 2 + Rust + Svelte + TypeScript**

> **版本规则**
>
> 本文档是 AI Project Viewer V1 唯一有效的开发、测试和验收规格。
>
> V1.0、V1.1、V1.2、V1.3、V1.4 均视为历史版本，不得再作为开发依据。
>
> V1.5 采用 V1.4 保守增量修订方式形成：除本文明确修改的条目外，V1.4 已确认的产品边界、性能原则、安全规则和功能要求全部继承。

---

# 1. 产品背景

传统软件开发模式：

```text
人
↓
编写代码
↓
IDE 辅助
```

AI Agent 编程模式正在逐渐变成：

```text
人提出任务
↓
Codex / ZCode / Claude Code 等 Agent
↓
Agent 修改项目
↓
人阅读、审查、运行
↓
必要时人工修改
↓
继续给 Agent 指令
```

人在开发工具中的高频工作因此逐渐从：

> 长时间亲自编写代码

转向：

> 持续观察项目。

主要需求包括：

- 查看项目文件树；
- 阅读 Markdown；
- 阅读 PDF；
- 查看代码；
- 查看 TXT / JSON / YAML 等文本文件；
- 查看 Git 状态；
- 查看 Agent 修改了哪些文件；
- 查看 Git Diff；
- 查看最近 Commit；
- 打开 Web 页面；
- 执行 PowerShell / CMD / BAT；
- 运行 EXE；
- 偶尔快速修改少量文本；
- 必要时进入 VS Code 正式编辑。

VS Code 能完成上述工作，但同时承担大量完整 IDE 能力，包括：

- Extension Host；
- Language Server；
- Terminal；
- Debugger；
- 插件系统；
- Workspace；
- 搜索及索引；
- 完整 Git Client；
- 其他 IDE 基础设施。

对于 Agent-first Programming 工作流，其中大量能力并非持续需要，却会带来额外内存和后台资源占用。

因此开发：

# AI Project Viewer

---

# 2. 产品定位

本产品不是：

> 轻量版 VS Code。

而是：

> **面向 Agent-first Programming 的轻量级项目观察与控制工具。**

---

# 3. 一句话产品定义

> **AI Project Viewer 是一款面向 AI Agent 编程工作流的轻量级、多项目桌面观察器，通过项目阅读、Markdown/PDF 查看、Git Review、Web/脚本/EXE 运行，以及与 Notepad、VS Code 和 Windows 系统工具的快速交接，使用户无需长期运行完整 IDE，也能够高效观察和控制多个 AI 开发项目。**

---

# 4. 四个核心动作

V1 所有功能原则上必须属于以下四类之一：

```text
READ
REVIEW
RUN
HANDOFF
```

无法合理归入以上四类的功能，原则上不进入 V1。

---

## 4.1 READ

负责阅读：

- 项目文件树；
- Markdown；
- PDF；
- TXT；
- LOG；
- CSV；
- JSON；
- YAML；
- TOML；
- Python；
- JavaScript；
- TypeScript；
- HTML；
- CSS；
- Rust；
- Go；
- Java；
- C / C++；
- PowerShell；
- CMD / BAT；
- SQL；
- 图片；
- 其他 Text-like 文件。

---

## 4.2 REVIEW

负责观察项目 Git 状态以及 Agent / 人工操作造成的变化：

- Branch；
- Upstream；
- Ahead / Behind；
- Working Tree；
- Modified；
- Added；
- Deleted；
- Renamed；
- Untracked；
- Conflict；
- Staged；
- Unstaged；
- Git Diff；
- Recent Commits。

---

## 4.3 RUN

负责快速启动项目中的成果或辅助程序：

```text
.html / .htm
→ Default Browser

.url
→ Default Browser

.ps1
→ PowerShell Console

.cmd / .bat
→ CMD Console

.exe
→ Windows Process
```

RUN 只负责：

> 启动。

不因此建设：

- Terminal；
- Runtime Manager；
- Debugger；
- Process Console；
- Python Environment Manager；
- Node Environment Manager。

---

## 4.4 HANDOFF

本应用不适合完成的任务快速交给系统或专业工具。

### Quick Edit

```text
Notepad
```

适合少量文本修改。

### Full Edit

```text
VS Code
```

适合正式开发。

### System Handoff

包括：

- File Explorer；
- Default Browser；
- System Default App；
- Default PDF Reader。

---

# 5. V1 明确不做

V1 禁止开发：

- 内置代码编辑；
- IntelliSense；
- LSP；
- 自动补全；
- Refactor；
- Debugger；
- 内置 Terminal；
- 插件系统；
- Extension Marketplace；
- 内置 AI Agent；
- Git Stage；
- Git Unstage；
- Git Commit；
- Git Push；
- Git Pull；
- Git Sync；
- Git Discard；
- Git Merge；
- Git Rebase；
- Git Conflict Resolver；
- Python Environment Manager；
- Node Environment Manager；
- WSL Environment Manager；
- Package Manager；
- Build System；
- 内置 Web Browser；
- 通用 Process Manager；
- Full Manual File Tree Sort。

即使 CodeMirror 已经存在：

> 也不得因为实现简单而开启编辑能力。

---

# 6. 核心设计优先级

> 【2026-10-02 增量修订,owner 立规】**"低资源占用"升级为全程秉承的第一实现原则:内存最小化。**
> 开发过程中每一个决策(选型/数据结构/缓存策略/生命周期)都要过这道秤:
> 能不驻留的不驻留、能延迟加载的延迟加载、用户关闭的就真正释放;
> "先做完再优化内存"不被接受——内存账在动笔时就记。

```text
正确
>
稳定
>
安全
>
低资源占用(内存最小化,全程第一实现原则)
>
阅读与审查体验
>
功能数量
```

---

# 7. 总体 UI

V1 不采用 VS Code 式永久竖向 Activity Bar。

采用：

# Sidebar Header Tabs

整体结构：

```text
┌──────────────────────────────────────────────────────────────┐
│ QuantSystem ● │ GewuCode ✓ │ EnglishAgent ● │ +             │
├─────────────────────┬────────────────────────────────────────┤
│ Files   Git [7]   ⚙ │ README.md │ strategy.py │ report.pdf  │
│ ──────────────────  ├────────────────────────────────────────┤
│                     │                                        │
│ ★ README.md         │                                        │
│ ★ architecture.md   │             Active Viewer              │
│                     │                                        │
│ ▾ src               │                                        │
│   M strategy.py     │                                        │
│   A risk.py         │                                        │
│                     │                                        │
│ ▾ docs              │                                        │
│   M design.md       │                                        │
│                     │                                        │
├─────────────────────┴────────────────────────────────────────┤
│ main ↑2 ↓0                           UTF-8                   │
└──────────────────────────────────────────────────────────────┘
```

---

# 8. Sidebar Header

V1：

```text
Files     Git [7]                              ⚙
```

### Files

显示项目文件树。

### Git [7]

显示当前项目 Git Review。

### Settings

`⚙` 进入 Settings。

Settings 不是高频工作区，因此不作为 Sidebar Tab。

---

# 9. Git Badge

Git Badge 必须使用普通 UI Badge。

示例：

```text
Git [7]
```

规则：

```text
0
→ 不显示 Badge

1–99
→ 显示真实数字

>=100
→ 显示 99+
```

例如：

```text
Git [99+]
```

Badge 表示：

> 当前 Project Scope 内存在变化的**唯一文件路径数量**。

如果同一文件同时存在：

- Staged Changes；
- Unstaged Changes；

则该文件在 Badge 中：

> 只计算一次。

Badge 不表示：

> 尚未 Push 的 Commit 数。

---

# 10. Project Tabs

顶部：

```text
QuantSystem ●
GewuCode ✓
EnglishAgent ●
+
```

Git Repository：

```text
✓
当前 Project Scope 没有文件变化

●
当前 Project Scope 存在文件变化
```

Project Tab 不显示精确 Changed File 数量。

---

# 11. 非 Git 项目

如果项目目录不属于 Git Repository：

> 不显示 `✓` / `●`。

例如：

```text
NotesProject
```

而不是：

```text
NotesProject ✓
```

---

# 12. 非活动项目状态

Active Project：

> Git State 要求及时刷新。

Inactive Project：

> 可以显示 Last Known State。

不要求后台始终实时监控全部项目。

---

# 13. 添加项目

点击：

```text
+
```

调用 Windows Folder Picker。

例如：

```text
D:\Projects\QuantSystem
```

默认项目名：

```text
QuantSystem
```

即 Folder basename。

---

# 14. Project 去重

同一个实际目录不得重复添加。

添加前：

```text
canonicalize Project Root
```

如果已经存在：

> 切换至已有 Project Tab。

不创建重复 Session。

---

# 15. Remove Project

Remove Project 只表示：

> 从 AI Project Viewer 项目列表移除。

绝不允许删除真实磁盘目录。

---

# 16. Single Instance

> 【2026-10-02 增量修订;2026-10-09 owner 澄清修正】窗口关闭行为:点关闭=**隐藏到系统托盘**
> (任务栏右下角时钟旁的通知区;主任务栏不再占位,应用继续运行)。托盘图标**单击=恢复窗口**;
> **右键菜单 = Show / Exit,Exit 是唯一真正退出入口**(退出前照常落盘会话状态)。
> 初版曾按"最小化到任务栏主区"实现,owner 指正目标为系统托盘后改。


V1 默认：

# Single Instance

再次启动：

> 激活已有应用窗口。

目的：

- 防止重复 Watcher；
- 防止重复 Git 操作；
- 防止多个实例同时写 State；
- 防止无意义 RAM 翻倍。

---

# 17. ProjectSession

> 【2026-10-01 增量修订】`sidebarWidth` 的交互澄清:侧栏右缘可拖拽调宽(范围 200–600,
> 拖动中全局 col-resize 光标;分隔条可聚焦,←/→ 键盘步进 16px);宽度按项目记忆并持久化。
> 出处:owner 验收 Phase 4 时拍板"要拖拽"。

建议：

```typescript
interface ProjectSession {
  id: string
  name: string
  rootPath: string

  expandedFolders: string[]

  openFiles: FileTabState[]
  activeFileRelativePath?: string

  sidebarMode: "files" | "git"

  sidebarWidth: number

  trustedForExecution: boolean

  fileTreePreferences: {
    sortMode: "name" | "favorites"
    foldersFirst: boolean

    pinnedItems: Record<string, string[]>
  }
}
```

---

# 18. Session 路径持久化规则

所有属于 Project 内部的持久化 UI Path，应优先使用：

> Project-relative Path。

包括：

- `expandedFolders`；
- `activeFileRelativePath`；
- `FileTabState.relativePath`；
- `pinnedItems` 的父目录 Key；
- `pinnedItems` 中的 Item Path。

例如：

```typescript
expandedFolders: [
  "src",
  "docs",
  "src/components"
]
```

而不是：

```text
D:\Projects\MyApp\src
```

运行时可以计算 Absolute Path。

持久化状态不应无必要绑定盘符。

---

# 19. pinnedItems

使用 Project-relative Path。

例如：

```typescript
pinnedItems: {
  ".": [
    "README.md",
    "architecture.md",
    "src"
  ],

  "docs": [
    "design.md"
  ]
}
```

`.` 表示：

> Project Root。

---

# 20. Git Runtime State

Git State 不持久化为 Current Truth。

```typescript
interface RuntimeGitState {
  isRepository: boolean

  gitRoot?: string
  projectScopeRelativeToGitRoot?: string

  branch?: string

  ahead?: number
  behind?: number

  changedFileCount: number

  files: GitFileState[]

  refreshedAt: number
}
```

应用启动：

> 重新读取 Git。

不得把昨天的 Git 状态直接当成今天的实时状态。

---

# 21. FileTabState

```typescript
interface FileTabState {
  relativePath: string

  viewerType:
    | "markdown"
    | "pdf"
    | "text"
    | "code"
    | "json"
    | "image"
    | "diff"
    | "url"
    | "binary"
    | "unsupported"

  markdownMode?: "rendered" | "source"

  scrollPosition?: number
  cursorLine?: number

  encoding?: string

  pdfState?: {
    page: number
    zoom: number
    scrollPosition?: number
  }
}
```

Absolute Path：

> Runtime 根据 Project Root + relativePath 计算。

---

# 22. AppSettings

> 【2026-10-01 增量修订】新增 `viewer.fontSize`(默认 13):查看器字号设置,
> 承接 Phase 3 验收轮落地的字号控制(§155 UX 范围),随 Phase 4 AppSettings 持久化。

```typescript
interface AppSettings {
  theme: "system" | "light" | "dark"

  editors: {
    quickEditor: "notepad"

    codeEditor: "vscode"

    vscodeExecutable?: string

    vscodeOpenMode:
      | "new-window"
      | "reuse-window"
  }

  fileTree: {
    showSystemGeneratedFolders: boolean
  }

  viewer: {
    fontSize: number
  }

  pdf: {
    defaultZoomMode:
      | "fit-width"
      | "fit-page"
      | "100%"
  }

  git: {
    recentCommitCount: number
  }
}
```

默认：

```text
theme = system

quickEditor = notepad

codeEditor = vscode

vscodeOpenMode = new-window

showSystemGeneratedFolders = false

viewer.fontSize = 13

pdf.defaultZoomMode = fit-width

git.recentCommitCount = 20
```

---

# 23. AppState

必须显式定义版本号：

```typescript
interface AppState {
  version: number

  projects: ProjectSession[]

  activeProjectId?: string

  settings: AppSettings
}
```

V1 初始：

```text
version = 1
```

目的：

以后状态结构变化时可以：

```text
v1
↓
migration
↓
v2
```

而不是直接破坏旧状态文件。

---

# 24. Phase 1 Settings

Phase 1 只实现：

```text
⚙ Settings Entry
```

允许：

- Placeholder；
- 或 Theme Only。

完整 Settings：

> Phase 4 实现。

---

# 25. State Persistence

V1 使用：

```text
JSON
```

不引入数据库。

---

# 26. State 写盘

禁止每次用户操作都同步写盘。

采用：

```text
State Change
↓
Debounce
↓
Serialize
↓
Write Temporary File
↓
Flush
↓
Atomic Replace
```

建议：

```text
500–1500ms debounce
```

正常退出：

> 再执行一次最终写入。

---

# 27. File Tree：Lazy Loading

文件树必须：

# Lazy Loading

禁止项目打开时递归扫描完整项目。

例如初始：

```text
Project
├─ src >
├─ docs >
├─ scripts >
└─ tests >
```

只有用户展开：

```text
docs >
```

才读取这一层。

---

# 28. Tree Visibility 与 Watcher Ignore 分离

这是两个完全独立的概念。

### Tree Visibility

决定：

> 用户是否看到该目录。

### Watcher Ignore

决定：

> 是否实时监听该目录变化。

不得共用同一份 Ignore List。

---

# 29. 默认 Tree Visibility

默认隐藏：

```text
.git
node_modules
.venv
venv
__pycache__
.cache
.next
coverage
```

默认显示：

```text
dist
build
target
```

原因：

```text
dist/index.html
→ 可能 Open in Browser

build/
→ 可能阅读构建产物

target/debug/app.exe
→ 可能 Run
```

---

# 30. 显示隐藏目录

> 【2026-10-01 增量修订,owner 验收反馈】原 Files `⋯` 菜单取消,内容并入 Settings
> (⚙ 点击进入,再点 ⚙ 自动切回 Files 树);排序两选项合一后 Sort 单选组撤销(见 §33 修订)。

> 【2026-10-10 增量修订,owner 指令】Refresh 入口由 Settings 迁至**侧栏头部 ⚙ 左侧的 ↻ 图标**
> (不显示单词;点击必有可见反馈=图标旋转;无项目时隐藏)。Settings → File Tree 区仅保留排序与可见性。

Settings → File Tree：

```text
☑ Folders First

☐ Show system/generated folders
```

`Show system/generated folders` 一个可见性 Toggle。

默认：

```text
OFF
```

---

# 31. 隐藏提示

如果确实有目录处于隐藏状态：

可显示：

```text
6 system folders hidden
```

用户应明确知道：

> 文件未丢失，只是当前没有显示。

---

# 32. Watcher Ignore

Watcher 默认可忽略：

```text
.git
node_modules
.venv
venv
__pycache__
.cache
.next
coverage
dist
build
target
```

因此：

> Tree 可见性和 Watch 状态可以不同。

例如：

```text
dist
```

可以显示，但不实时 Watch。

---

# 33. 文件树排序

> 【2026-10-01 增量修订,owner 验收反馈】取消 Name / Favorites First 两种模式,
> 合并为**单一排序制**:Pinned 区(用户手工序,§35)+ Unpinned 区(按 Name 自动序,§34)。
> Pin 即置顶,无需切模式——原 Name 模式(置顶不生效的纯排序)无独立价值,删除。

排序恒为：

```text
Pinned Area(手工拖拽序)
↓
Unpinned Area(Name 自动序)
```

不提供：

> Full Manual Sort。

---

# 34. Name Sort

自动：

```text
A → Z
```

`Folders First`：

### 开启

```text
Folders A-Z
↓
Files A-Z
```

### 关闭

文件和文件夹：

> 按统一名称顺序混排。

---

# 35. Favorites First

分为：

```text
Pinned Area
+
Unpinned Area
```

### Pinned Area

用户决定顺序。

### Unpinned Area

继续自动排序。

---

# 36. Favorites First 中 Folders First 的精确规则

这是 V1.5 明确规则。

### Pinned Area

`Folders First`：

> **不生效。**

Pinned 文件与文件夹：

> 永远按照用户手工拖拽顺序混排。

例如：

```text
★ README.md
★ src/
★ architecture.md
★ docs/
```

这是合法顺序。

---

### Unpinned Area

`Folders First`：

> 正常生效。

如果开启：

```text
docs/
tests/
config.yaml
main.py
```

如果关闭：

> 所有 Unpinned Item 按统一名称规则排序。

因此：

> Pinned 是“人工优先级”；Unpinned 是“自动排序”。

---

# 37. Pin 支持文件和文件夹

例如：

```text
★ README.md
★ architecture.md
★ src/

AGENTS.md
config.yaml
docs/
tests/
```

文件和文件夹均可 Pin。

---

# 38. Pin 只能作用于相同父目录

例如：

```text
docs/
├─ api.md
├─ design.md
└─ database.md
```

Pin：

```text
design.md
```

变成：

```text
docs/
├─ ★ design.md
├─ api.md
└─ database.md
```

不能把它视觉上提升到 Project Root。

Pin：

> 只改变 sibling display order。

绝不改变真实文件路径。

---

# 39. Pinned Area 手工排序

Pinned Items 支持拖拽。

文件与文件夹允许混排。

例如：

```text
★ architecture.md
★ README.md
★ src/
★ config.yaml
```

可以拖成：

```text
★ README.md
★ config.yaml
★ architecture.md
★ src/
```

只改变：

> 当前 Parent 下 Pinned Items 的显示顺序。

---

# 40. 新文件规则

Agent 新创建的文件或文件夹：

> 默认属于 Unpinned。

自动进入 Unpinned Area，并按照当前自动排序规则显示。

这样不存在：

> 新文件在 Manual Order 中应该插到哪里？

的问题。

---

# 41. Pin Rename

如果可靠识别：

```text
design.md
→ architecture.md
```

则同步更新：

- File Tab；
- relativePath；
- Pin Record；

并保持原 Pin 位置。

---

# 42. Pin Delete

Pinned 文件被删除：

> 自动清理 Pin Record。

---

# 43. Git Review UI 总原则

Git UI：

> **高度参考 VS Code Source Control View 的信息架构和交互模型。**

目标：

> 熟悉 VS Code 的用户几乎无需重新学习。

但 AI Project Viewer 只做：

# Git Review

不做 Git Mutation。

---

# 44. Git Panel 保留内容

参考 VS Code 保留：

- Changed File Badge；
- Branch；
- Ahead / Behind；
- Changes；
- Staged Changes；
- 点击文件查看 Diff；
- Recent Commits。

---

# 45. Git Panel 删除的操作

V1 不提供：

- Stage；
- Unstage；
- Commit Message；
- Commit；
- Discard；
- Push；
- Pull；
- Sync；
- Branch Management；
- Merge；
- Rebase。

---

# 46. Git 三层信息结构

## 第一层：Project Tab

```text
QuantSystem ●
GewuCode ✓
```

表示：

> 当前 Project Scope Clean / Dirty。

---

## 第二层：Git Badge

```text
Git [7]
```

表示：

> 当前 Project Scope Changed File Unique Count。

---

## 第三层：File Tree

具体文件：

```text
M strategy.py
A risk.py
? notes.md
```

---

# 47. 文件夹不显示 Git 聚合 Count

V1 不显示：

```text
src [5]
docs [2]
```

避免信息噪声。

---

# 48. 文件夹不显示 Git 聚合状态

不显示：

```text
M src/
```

Git 真正变化对象是文件。

---

# 49. 折叠目录 Blind Spot

这是：

# 已知且有意接受的 UX 取舍

例如：

```text
▸ src
```

里面实际存在：

```text
M strategy.py
```

折叠时：

> `src` 不强制显示 descendant Git indicator。

完整变化应通过：

```text
Git [N]
```

查看。

这是为了控制文件树视觉噪声，不属于 Bug。

Future 可评估：

```text
▸ src •
```

轻量提示。

V1 不实现。

---

# 50. Git Panel 结构

点击：

```text
Git [7]
```

Sidebar 内容切换为：

```text
Git

main ↑2 ↓0

CHANGES  5

M src/strategy.py
M docs/design.md
D old_config.py
? notes.md
? test.md


STAGED CHANGES  2

M config.yaml
A src/risk.py


RECENT COMMITS

a3248d Update strategy
91ca76 Fix loading
71bc22 Add risk model
```

---

# 51. Changes

表示：

> Working Tree 中尚未 Stage 的变化。

点击：

> 主 Viewer 打开 Working Tree Diff。

---

# 52. Staged Changes

表示：

> 已进入 Git Index 的变化。

点击：

> Viewer 打开 Staged Diff。

---

# 53. 同一文件允许同时存在两组

同一文件可能：

```text
STAGED CHANGES
M config.yaml
```

同时：

```text
CHANGES
M config.yaml
```

不得错误去重。

但 Git Badge：

> Unique Path Count，只计算一次。

---

# 54. Recent Commits

默认显示最近：

```text
20
```

条。

至少包含：

- Short Hash；
- Commit Message；
- Relative Time。

**可点击**(2026-10-10 owner 验收增量)：每条提交可点击,点击后在查看区打开
**提交详情视图**——含完整 Message、作者、日期、Hash,以及该提交涉及的项目内
文件列表(文件可再点击,进入该提交视角下的该文件 diff)。样式对齐 VS Code
Source Control/Graph 的信息层级。

例如：

```text
a3248d  Update strategy       2h ago
91ca76  Fix loading           yesterday
```

---

# 55. Git Root 检测

每个 Project 的 Git 状态不能简单假定：

> Project Root == Git Root。

Git Refresh 时必须确定：

```text
Project Root
↓
git rev-parse --show-toplevel
↓
Git Root
```

---

# 56. Git 场景 A：Project Root = Git Root

例如：

```text
D:\Projects\QuantSystem
```

也是：

```text
Git Root
```

采用正常 Repository View。

所有：

- Badge；
- Changes；
- Staged；
- Recent Commits；
- File Marks；

覆盖整个 Repository。

---

# 57. Git 场景 B：Project Root 位于更大的 Git Repository 内部

例如用户添加：

```text
D:\Projects\BigRepo\apps\viewer
```

但：

```text
Git Root =
D:\Projects\BigRepo
```

则 AI Project Viewer 采用：

# Repository-aware, Project-scoped

原则：

> **Git identity is repository-wide; Git change presentation is project-scoped.**

---

# 58. Git 子目录模式 UI

Git Panel 顶部增加轻量说明：

```text
main ↑2 ↓1

Repository: BigRepo
Scope: apps/viewer
```

明确告诉用户：

> 当前 Project 是更大 Git Repository 的一个子目录。

---

# 59. Git 子目录模式 Badge

```text
Git [7]
```

只统计：

> 当前 Project Scope 内发生变化的唯一文件路径。

父 Repository 中：

```text
apps/backend
packages/common
```

等其他区域的 Changes：

> 不计入当前 Project Badge。

---

# 60. Git 子目录模式 Project Tab

Project Tab 的：

```text
✓ / ●
```

也只代表：

> 当前 Project Scope Clean / Dirty。

不是整个父 Repository 的 Dirty State。

---

# 61. Git 子目录模式 Changes

Git Panel 中：

```text
CHANGES
STAGED CHANGES
```

只显示当前 Project Scope 下的文件。

例如 Scope：

```text
apps/viewer
```

则只显示：

```text
apps/viewer/...
```

的 Git Changes。

---

# 62. Git 子目录模式 File Tree Marks

Files Tree 只能显示：

> 当前 Project Scope 能映射到的文件变化。

父 Repo 其他目录变化：

> 不显示。

---

# 63. Git 子目录模式 Branch / Ahead / Behind

以下信息仍然是：

> Repository-wide。

因此：

```text
main ↑2 ↓1
```

仍然显示父 Repository 的 Branch 和 Ahead / Behind。

因为这些不是目录级属性。

---

# 64. Git 子目录模式 Recent Commits

Recent Commits：

> 默认只显示影响当前 Project Scope 的最近 Commit。

避免父 Repository 中与当前项目无关的 Commit 淹没信息。

---

# 65. Git 子目录 Path 映射

Git CLI 的返回基准**不统一**（2026-10-10 合入定稿附注 A 的事实性修正）：

> `git status --porcelain` 在子目录运行时，输出相对**当前工作目录**的路径；
> `git diff` / `git log` 输出相对 **Git Root** 的路径。

因此规约：

> 所有 Git 命令统一以 `git -C <GitRoot>` 方式执行。

这样全部输出统一相对 Git Root，再统一进行 Scope 过滤与 Project-relative 换算。

应用必须安全转换为：

> Project-relative Path。

用于：

- File Tree；
- Badge；
- Diff；
- Tab；
- Git Panel。

---

# 66. Project Root 不属于任何 Git Repository

如果：

```text
git rev-parse --show-toplevel
```

失败：

> 视为 Non-Git Project。

V1 不递归扫描 Project 内部是否包含多个 Nested Repositories。

例如：

```text
Projects/
├─ AppA/.git
└─ AppB/.git
```

如果用户把：

```text
Projects/
```

本身作为 Project 加入：

> V1 将其视为 Non-Git Project。

用户如需 Git Review：

> 应分别添加 AppA / AppB。

这避免引入 Multi-Repository Workspace 复杂度。

---

# 67. Ahead / Behind

例如：

```text
main ↑2 ↓1
```

表示：

```text
↑2
本地 Branch 比 Upstream 多 2 个 Commit

↓1
Upstream 比本地多 1 个 Commit
```

没有 Upstream：

> 不显示 ↑↓。

---

# 68. Git Engine

使用：

```text
System Git CLI
```

不内嵌完整 Git Engine。

---

# 69. Git Status

使用类似：

```text
git status --porcelain=v2 --branch
```

解析：

- Branch；
- Upstream；
- Ahead；
- Behind；
- Modified；
- Added；
- Deleted；
- Renamed；
- Untracked；
- Staged；
- Unstaged；
- Conflict。

---

# 70. Git Safe Review Mode

Git Review 不应因为 Repository 配置触发用户未主动请求的外部程序。

Diff 至少采用：

```text
--no-pager
-c core.quotepath=false
--no-ext-diff
--no-textconv
```

目标：

- 禁用 Pager；
- 中文文件名正常；
- 禁止 External Diff Driver；
- 禁止 Textconv External Program。

---

# 71. Git Diff

V1 使用：

# Unified Diff

支持：

- Added；
- Deleted；
- Context；
- Working Tree Diff；
- Staged Diff。

Diff 呈现方式为 **Side-by-side(并排双栏)**(2026-10-10 owner 验收提前,
原定 P1):左右双栏各带行号与路径列头,删除行红底/新增行绿底,单侧变更的
对侧留空,未变化区段折叠为"⋯ N unchanged lines"计数条。Unified 格式仍是
内部解析输入,不再作为呈现方式。

# 72. Git Diff Size Guard

Backend 限制：

```text
max bytes
+
max lines
```

建议初始：

```text
2 MB
或
20,000 lines
```

任一达到则停止继续发送。

UI：

```text
Diff is too large to display.

[Open in VS Code]
```

---

# 73. Git Refresh：Phase 7

Phase 7 尚未实现 Watcher。

只要求：

```text
Project Open
Project Switch In
Window Regain Focus
Manual Refresh
```

---

# 74. Git Refresh：Phase 9

Watcher 完成后增加：

```text
Agent changes file
↓
Watcher
↓
Debounce
↓
Git Refresh
```

---

# 75. Git Debounce

推荐：

```text
约 400 ms
```

允许根据 Benchmark 调整：

```text
300–500 ms
```

---

# 76. Watcher

Watcher：

> 文件变化监听器。

作用：

```text
Agent 修改 architecture.md
↓
Watcher 发现变化
↓
Viewer Refresh
↓
Git Refresh
```

---

# 77. Active / Inactive Project Watch

默认：

```text
Active Project
→ Real-time Watch
```

Inactive Project：

```text
→ 不维持 Full Real-time Watch
```

目的：

> 降低 CPU、Handle、后台事件和 Git 开销。

---

# 78. Inactive Project Git 更新

切换到该项目：

> 立即刷新 Git。

窗口重新获得 Focus：

> 可以低成本刷新 Summary。

如果 Benchmark 表明多项目刷新明显有负担：

> 只刷新 Active Project。

---

# 79. Watcher 与 Tree Expansion 解耦

禁止：

```text
Folder collapsed
→ 不 Watch
```

Agent 可以修改任何正常源码目录。

File Tree 展开状态：

> 不决定 Watcher 语义。

---

# 80. Watcher Ignore

默认尽量忽略：

```text
.git
node_modules
.venv
venv
__pycache__
.cache
.next
coverage
dist
build
target
```

实现必须尽可能减少 Event Storm。

但不能漏掉正常项目源码变化。

---

# 81. Watcher Debounce

推荐：

```text
300–500ms
```

连续：

```text
write
rename
write
save
```

合并为一次逻辑 Refresh。

---

# 82. 当前文件被 Agent 更新

如果当前打开文件发生外部修改：

> 自动重新读取。

显示：

```text
✓ architecture.md updated
```

轻量 Toast。

约 1–2 秒后消失。

连续更新：

> Debounce 后只显示一次。

---

# 83. 当前文件被删除

如果 Agent 删除当前 Tab 文件：

Tab：

> 暂时保留。

Viewer：

```text
architecture.md

This file has been deleted.

[Close Tab]
```

不得：

- Crash；
- 无提示关闭 Tab。

---

# 84. 当前文件 Rename

可靠识别：

```text
design.md
→ architecture.md
```

同步更新：

- Tab Title；
- FileTabState.relativePath；
- Active File；
- Pin Record。

---

# 85. 无法确认 Rename

按照：

```text
Old File Deleted
+
New File Added
```

处理。

旧 Tab：

```text
This file has been deleted.
```

新文件：

> 正常进入 Tree。

---

# 86. Markdown Viewer

`.md/.markdown`

默认：

# Rendered

不是 Source。

右上：

```text
Rendered | Source
```

Source：

> Read-only。

---

# 87. Markdown V1 能力

支持：

- Heading；
- Bold；
- Italic；
- Ordered List；
- Unordered List；
- Task List；
- Table；
- Blockquote；
- Inline Code；
- Code Block；
- Syntax Highlight；
- Local Image；
- Link；
- Horizontal Rule；
- GitHub Flavored Markdown。

推荐：

```text
markdown-it
```

---

# 88. Markdown Security

Raw HTML：

> 默认禁用，

或经过严格 Sanitization。

禁止任意 JavaScript / Script 执行。

---

# 89. Markdown Local Link

项目内部：

```text
./architecture.md
```

→ 当前应用中打开。

HTTP / HTTPS：

→ Default Browser。

---

# 90. Mermaid

# P1

不能阻塞 V1。

Markdown 架构需允许后续添加 Renderer Extension。

---

# 91. PDF

PDF：

# P0

正式采用：

# PDF.js

不再比较 WebView2 Native PDF。

---

# 92. PDF Viewer V1

必须支持：

- Previous Page；
- Next Page；
- Current Page / Total Pages；
- Page Jump；
- Zoom In；
- Zoom Out；
- Fit Width；
- Fit Page；
- Ctrl + Mouse Wheel Zoom；
- Text Search；
- Scroll。

---

# 93. PDF State

切离 PDF 保存：

- Page；
- Zoom；
- Scroll Position。

返回：

> 恢复。

---

# 94. PDF Lazy Load

未打开 PDF：

> 不主动初始化完整 PDF Viewer。

第一次打开：

> 才加载相关模块。

---

# 95. PDF Virtualization

禁止一次 Render：

```text
200 pages
```

只保留：

```text
Visible Pages
+
少量 Adjacent Pages
```

具体缓存范围通过 Benchmark 调整。

---

# 96. Inactive PDF Release

切离 PDF 后：

尽量释放：

- Canvas；
- Render Task；
- Page Cache；
- PDF Document；
- Worker 可释放资源。

只保存轻量 State。

---

# 97. PDF Technical Spike

Phase 5 首先验证：

- Tauri Asset Protocol；
- assetScope；
- Local PDF Access；
- PDF.js Worker；
- CSP `worker-src`；
- CSP `img-src`；
- Markdown Local Image；
- Worker Lifecycle。

优先：

```text
Load Local PDF
↓
Worker Works
↓
Render One Page
↓
再开发完整 UI
```

---

# 98. PDF Benchmark

至少测试：

### A

10 页文本 PDF。

### B

100 页文本 PDF。

### C

100 页扫描 PDF。

### D

5 个 PDF Tabs，仅 1 个 Active。

记录：

- Before Open RAM；
- After Open RAM；
- Deep Scroll RAM；
- Switch Away RAM；
- Close RAM。

---

# 99. PDF Future

Future / Evaluate：

- PDF TOC；
- PDF Thumbnail Sidebar；
- PDF Annotation。

不进入 V1。

---

# 100. Text Viewer

支持：

```text
.txt
.log
.csv
```

至少：

- Selection；
- Copy；
- Ctrl+F；
- Scroll。

---

# 101. 文件检测流水线

Rust Backend 固定顺序：

```text
1. stat()
↓
2. file size guard
↓
3. BOM detection
↓
4. binary detection
↓
5. UTF-8 strict decode
↓
6. GB18030 fallback
```

---

# 102. BOM

支持：

- UTF-8 BOM；
- UTF-16 LE BOM；
- UTF-16 BE BOM。

BOM 必须先于 Binary NULL Detection。

---

# 103. 无 BOM UTF-16

V1 不强求智能检测。

被判成 Binary：

> 属于已知可接受限制。

---

# 104. Binary Detection

未知文件：

读取少量头部：

```text
4–16 KB
```

检测：

- NULL；
- Binary characteristics。

Binary Detect：

> 必须在 GB18030 Fallback 之前。

---

# 105. Encoding

支持：

```text
UTF-8
UTF-8 BOM
UTF-16 LE BOM
UTF-16 BE BOM
GB18030 fallback
```

状态栏：

```text
UTF-8
```

或：

```text
GB18030
```

Manual Encoding Override：

# P1

---

# 106. Large File Guard

Rust 先：

```text
stat()
```

再读取。

建议：

### `<5 MB`

正常打开。

### `5–20 MB`

提示：

```text
Large file.

Opening this file may affect performance.

[Open Anyway]
```

### `>20 MB`

默认不整体发送到 WebView。

提供：

```text
Show in File Explorer
Open with System Default App
```

PDF 使用独立规则。

---

# 107. Code Viewer

至少支持：

```text
.py
.js
.ts
.tsx
.jsx
.rs
.go
.java
.c
.cpp
.h
.html
.htm
.css
.scss
.json
.yaml
.yml
.toml
.sh
.ps1
.cmd
.bat
.sql
```

推荐：

```text
CodeMirror 6
```

Minimal Read-only。

功能：

- Syntax Highlight；
- Line Number；
- Ctrl+F；
- Copy；
- Jump to Line；
- Scroll。

---

# 108. JSON / YAML / TOML

### JSON

默认：

```text
Formatted JSON Viewer
```

可切：

```text
Source
```

### YAML / YML

```text
Code Viewer
```

### TOML

```text
Code Viewer
```

---

# 109. Image Viewer

支持：

- PNG；
- JPG；
- JPEG；
- WebP；
- GIF；
- SVG。

功能：

- Fit；
- Actual Size；
- Zoom；
- Pan。

---

# 110. SVG Security

SVG 必须使用：

> Safe Image Context。

例如：

```html
<img>
```

禁止：

- `innerHTML`；
- `iframe`；
- `object`；
- `embed`。

避免 SVG Script 执行。

---

# 111. HTML

`.html/.htm`

左键：

> Code Viewer。

右键：

```text
Open in Browser
```

---

# 112. HTML file:// 边界

普通静态 HTML：

> 可以调用 Default Browser。

V1 不保证以下源码项目通过 `file://` 正常运行：

- Vite；
- React；
- Vue；
- Next；
- ES Module App；
- SSR App。

---

# 113. 现代 Web Project

推荐：

```text
Run project start script
↓
Dev Server
↓
localhost
↓
Browser
```

本应用：

> 不承担 Build Tool / Dev Server。

P1 可增加：

```text
Project Web URL
```

例如：

```text
http://localhost:5173
```

---

# 114. Serve Static Folder

# P1

仅针对已经完成 Build 的静态产物：

```text
dist/
build/
```

不作为通用 Framework Dev Server。

---

# 115. `.url`

左键：

> URL Info Viewer。

右键：

```text
Open in Browser
```

自动打开只允许：

```text
http:
https:
```

禁止：

```text
javascript:
powershell:
cmd:
file:
shell:
```

---

# 116. Script RUN

V1 支持：

```text
.ps1
.cmd
.bat
```

左键：

> Code Viewer。

绝不因为单击或双击直接执行。

---

# 117. Script Run Console

脚本必须：

> 在独立、可见的外部 Console 中运行。

例如：

```text
AI Project Viewer
↓
Run start.ps1
↓
Visible PowerShell Console
↓
stdout / stderr visible
```

禁止后台静默运行。

---

# 118. Script Console 实现要求

需求规定的是：

> 最终可见行为。

不能依赖：

> “只要不 Redirect stdio，Windows 就一定出现 Console”

这种假设。

实现层必须显式确保：

- Console 可见；
- stdout/stderr 可见；
- 快速结束脚本的结果仍有机会阅读。

具体 Windows 进程创建策略由 Phase 8 验证决定。

---

# 119. Run 反馈

(2026-10-11 owner 修订)Launch **Success:无提示**——弹出的可见
Console/程序窗口本身就是反馈,不再显示任何横幅。

Launch **Failure:窗口正中的醒目错误弹窗**,标题为
`Failed to launch start.ps1`,正文写明具体错误原因(如路径不存在),
一眼可见;关闭方式=OK 按钮或 Esc。

Toast 不能替代 Console。

---

# 120. PowerShell

`.ps1`：

> 遵守系统 ExecutionPolicy。

禁止自动：

```text
-ExecutionPolicy Bypass
```

---

# 121. Script Working Directory

`.ps1/.cmd/.bat`

默认：

```text
cwd = Project Root
```

P1：

```text
Run from Script Directory
```

---

# 122. EXE

`.exe`

左键：

> Executable Info Viewer。

例如：

```text
tool.exe

Windows Executable

Size:
Modified:
Path:

This file cannot be previewed.
```

---

# 123. EXE Run

右键：

```text
Run
```

使用：

> Absolute EXE Path。

不得通过：

```text
cmd /c
```

字符串拼接启动。

---

# 124. EXE Working Directory

默认：

```text
cwd = EXE Parent Directory
```

---

# 125. Run as Administrator

# P1

---

# 126. MSI

`.msi`

左键：

# Unsupported Viewer

右键允许：

```text
Open with System Default App
Show in File Explorer
Copy Absolute Path
Copy Relative Path
```

不提供普通：

```text
Run
```

---

# 127. Python / JS / SH 不直接 RUN

V1 不提供：

```text
Run Python
Run JavaScript
Run Shell
```

避免引入：

- Interpreter Discovery；
- venv；
- Conda；
- uv；
- Node；
- Bun；
- Deno；
- WSL；
- Git Bash。

---

# 128. Project Trust

新项目默认：

```text
Untrusted for Execution
```

第一次运行：

```text
.ps1
.cmd
.bat
.exe
```

显示：

```text
This project contains executable files.

Running scripts or programs can modify files or your system.

[Trust and Run]
[Cancel]
```

---

# 129. Trust

Trust：

- 可持久化；
- 可撤销；
- 不跨项目继承。

Project Context Menu：

```text
Trust Project for Execution
```

或：

```text
Untrust Project
```

---

# 130. Quick Edit：Notepad

Text-like 文件：

右键：

```text
Edit in Notepad
```

适合：

- 配置修改；
- Markdown 小改；
- TXT；
- JSON；
- `.env`；
- 少量脚本修改。

---

# 131. Full Edit：VS Code

右键：

```text
Open in VS Code
```

用于：

- 正式代码修改；
- 多文件修改；
- Refactor；
- Debug。

---

# 132. External Editor Backend Abstraction

Rust 内部保留轻量 Editor 抽象。

概念：

```typescript
interface ExternalEditor {
  id: string
  name: string

  openFile(path: string): Result

  openFolder?(path: string): Result
}
```

V1：

```text
NotepadEditor
VSCodeEditor
```

未来可扩展：

- Notepad++；
- Cursor；
- Zed；
- PyCharm；
- Custom Editor。

不因此建立插件系统。

---

# 133. 前端执行安全边界

Frontend 不允许拥有：

```text
run_arbitrary_executable()
```

之类通用执行能力。

只提供语义化命令：

```text
edit_in_quick_editor
open_in_code_editor
run_project_script
run_project_executable
```

真正的 Executable / Args / Path Validation：

> 由 Rust Backend 控制。

---

# 134. VS Code Mode

Settings：

```text
Open in VS Code

● New Window
○ Reuse Existing Window
```

默认：

```text
New Window
```

---

# 135. File Context Menu：Text-like

```text
Open

────────────────

Edit in Notepad
Open in VS Code

────────────────

Show in File Explorer

Copy Absolute Path
Copy Relative Path

────────────────

Pin to Top / Unpin
```

---

# 136. HTML Context Menu

```text
Open

────────────────

Open in Browser

────────────────

Edit in Notepad
Open in VS Code

────────────────

Show in File Explorer
Copy Absolute Path
Copy Relative Path

────────────────

Pin to Top / Unpin
```

---

# 137. Script Context Menu

```text
Open

────────────────

Run Script

────────────────

Edit in Notepad
Open in VS Code

────────────────

Show in File Explorer
Copy Absolute Path
Copy Relative Path

────────────────

Pin to Top / Unpin
```

---

# 138. PDF Context Menu

```text
Open

────────────────

Open with Default PDF App

────────────────

Show in File Explorer
Copy Absolute Path
Copy Relative Path

────────────────

Pin to Top / Unpin
```

---

# 139. EXE Context Menu

```text
Run

────────────────

Show in File Explorer
Copy Absolute Path
Copy Relative Path

────────────────

Pin to Top / Unpin
```

---

# 140. Folder Context Menu

```text
Open

────────────────

Show in File Explorer

Copy Absolute Path
Copy Relative Path

────────────────

Open Folder in VS Code

────────────────

Pin to Top / Unpin
```

---

# 141. Project Context Menu

```text
Open in File Explorer

Copy Project Path

Open Project in VS Code

────────────────

Refresh Project

Trust / Untrust Project for Execution

────────────────

Remove Project
```

---

# 142. 文件类型行为总表

| 文件类型 | 左键行为 | 特殊 / RUN | Quick Edit | Full Edit |
|---|---|---|---|---|
| `.md` | Rendered Markdown | Source Toggle | Notepad | VS Code |
| `.txt/.log/.csv` | Text Viewer | — | Notepad | VS Code |
| `.py/.js/.ts/...` | Code Viewer | — | Notepad | VS Code |
| `.json` | Formatted JSON | Source Toggle | Notepad | VS Code |
| `.yaml/.yml` | Code Viewer | — | Notepad | VS Code |
| `.toml` | Code Viewer | — | Notepad | VS Code |
| `.pdf` | PDF Viewer | Default PDF App | — | — |
| PNG/JPG/WebP/GIF/SVG | Image Viewer | System App | — | — |
| `.html/.htm` | Code Viewer | Open in Browser | Notepad | VS Code |
| `.url` | URL Info | Open in Browser | Notepad | VS Code |
| `.ps1` | Code Viewer | Run Script | Notepad | VS Code |
| `.cmd/.bat` | Code Viewer | Run Script | Notepad | VS Code |
| `.exe` | Executable Info | Run | — | — |
| `.msi` | Unsupported Viewer | System Default | — | — |
| Text-like Unknown | Text Viewer | — | Notepad | VS Code |
| Binary Unknown | Unsupported Viewer | System Default | — | — |

此表：

> 是 File Action Resolver 的权威规格。

---

# 143. Path Security

所有：

- Read；
- Run；
- Reveal；
- Open；

执行前均需安全验证。

---

# 144. Windows Canonicalization

禁止：

```text
rawTarget.startsWith(rawRoot)
```

这种字符串安全判断。

需要：

```text
canonical PathBuf
+
normalized path
+
Path semantic starts_with
```

并正确处理 Windows：

```text
\\?\
```

Extended Path Prefix。

---

# 145. Command Security

任何：

- Git；
- PowerShell；
- CMD；
- EXE；

调用必须采用：

```text
Executable
+
Argument Array
```

禁止 Shell String 拼接。

---

# 146. 核心快捷键

V1/P0：

```text
Ctrl + W
Close Current File Tab

Ctrl + F
Find in Current Viewer

Ctrl + Tab
Next File Tab

Ctrl + Shift + Tab
Previous File Tab

Ctrl + R
Refresh Active Project
```

---

# 147. WebView2 快捷键冲突

Application Shortcut：

> 必须优先于 WebView2 自带浏览器 Accelerator 行为。

必须处理例如：

```text
Ctrl+F
Ctrl+R
Ctrl+P（P1）
Ctrl+W
```

等潜在冲突。

实现可以采用：

- 禁用冲突的 WebView2 Browser Accelerator；
- 或在应用层显式 Intercept。

目标：

```text
Ctrl+R
```

必须执行：

> Refresh Active Project，

不能变成：

> Reload WebView 页面。

该要求进入正式验收。

---

# 148. Ctrl+P

# P1

作用：

> Quick Open / 按文件名搜索项目文件。

---

# 149. Ctrl+P 实现

不强制建立常驻 File Index。

可采用：

```text
Ctrl+P
↓
On-demand Async Enumeration
↓
Apply Ignore Rules
↓
Temporary File List
↓
Fuzzy Search
```

可进行短期缓存。

不允许因此让 V1 启动时递归扫描整个项目。

---

# 150. Search Sidebar

全文 Search：

# P1

未来：

```text
Files   Git [N]   Search                    ⚙
```

Search：

> 搜索项目文件内容。

---

# 151. Empty State

第一次启动：

```text
AI Project Viewer

Open your first project

[ Open Folder ]

Read.
Review.
Run.
Hand off.
```

---

# 152. Non-Git Project

项目没有 `.git`，且不处于父 Git Repository 内：

仍完整支持：

```text
READ
RUN
HANDOFF
```

Git Panel：

```text
This folder is not a Git repository.
```

不得影响 Project Open。

---

# 153. Git 未安装

如果：

```text
git.exe
```

不可用：

```text
Git is not installed or cannot be found.

Git review is unavailable.

File browsing remains available.
```

不得阻止应用使用。

---

# 154. Theme

支持：

```text
System
Dark
Light
```

默认：

```text
System
```

---

# 155. UX 风格

定位：

> Developer Tool。

要求：

- Compact；
- Functional；
- Fast；
- Clear；
- 中高信息密度。

避免：

- Marketing Dashboard；
- 巨大 Card；
- 夸张圆角；
- 过量动画；
- 大面积无意义留白。

---

# 156. 推荐技术栈

```text
Tauri 2
Rust

Svelte
TypeScript
Vite

markdown-it

CodeMirror 6

PDF.js

System Git CLI

JSON State
```

---

# 157. Backend 建议结构

```text
src-tauri/
│
├─ project/
│  ├─ project_manager.rs
│  └─ project_session.rs
│
├─ fs/
│  ├─ directory.rs
│  ├─ reader.rs
│  ├─ inspect.rs
│  ├─ encoding.rs
│  ├─ binary_detect.rs
│  └─ watcher.rs
│
├─ git/
│  ├─ command.rs
│  ├─ repository.rs
│  ├─ status.rs
│  ├─ diff.rs
│  └─ log.rs
│
├─ runner/
│  ├─ browser.rs
│  ├─ script.rs
│  └─ executable.rs
│
├─ external/
│  ├─ editor.rs
│  ├─ notepad.rs
│  ├─ vscode.rs
│  └─ explorer.rs
│
├─ security/
│  ├─ path.rs
│  ├─ url.rs
│  └─ project_trust.rs
│
├─ state/
│  ├─ migration.rs
│  └─ persistence.rs
│
└─ main.rs
```

---

# 158. Frontend 建议结构

```text
src/
│
├─ components/
│  ├─ ProjectTabs/
│  ├─ SidebarHeader/
│  ├─ FileTabs/
│  ├─ FileTree/
│  ├─ GitPanel/
│  ├─ ContextMenu/
│  ├─ RunConfirmation/
│  └─ StatusBar/
│
├─ viewers/
│  ├─ MarkdownViewer/
│  ├─ PdfViewer/
│  ├─ TextViewer/
│  ├─ CodeViewer/
│  ├─ JsonViewer/
│  ├─ ImageViewer/
│  ├─ DiffViewer/
│  ├─ UrlViewer/
│  └─ UnsupportedViewer/
│
├─ stores/
│  ├─ projectStore.ts
│  ├─ fileTreeStore.ts
│  ├─ tabsStore.ts
│  ├─ runtimeGitStore.ts
│  ├─ trustStore.ts
│  └─ settingsStore.ts
│
└─ services/
```

---

# 159. 推荐 Tauri Commands

至少：

```text
select_project_directory

list_directory

inspect_file

read_text_file

reveal_in_explorer

open_system_default

edit_in_quick_editor

open_in_code_editor

open_folder_in_code_editor

open_project_in_code_editor

open_in_browser

run_powershell_script

run_cmd_script

run_executable

git_repository_info

git_status

git_diff

git_staged_diff

git_log

start_active_project_watcher

stop_active_project_watcher

get_project_trust

set_project_trust
```

---

# 160. 性能原则

必须执行：

1. Lazy File Tree；
2. Tree Visibility 与 Watcher Ignore 分离；
3. 不做 Full Manual Sort；
4. Pinned Items 只存用户主动关注的节点；
5. Inactive Viewer Unmount；
6. PDF Lazy Load；
7. PDF Page Virtualization；
8. Inactive PDF Release；
9. Rust-side Large File Guard；
10. Rust-side Binary Detection；
11. Active Project Watch Only；
12. Watcher Debounce；
13. Git Debounce；
14. Git Diff Size Guard；
15. 无后台高频 Polling；
16. 不内置 Browser；
17. 不内置 Terminal；
18. 不维护 V1 全项目常驻 File Index。

---

# 161. 内存统计口径

必须统计：

# 整个 Process Tree

包括：

```text
AI Project Viewer Rust Process
+
msedgewebview2.exe
+
Worker / Helper
```

不能只统计 Main EXE。

---

# 162. Phase 1 Baseline

Phase 1 完成立即记录：

- Startup Time；
- Idle Process-tree RAM；
- Idle CPU；
- WebView2 Process Count。

作为：

> Baseline。

---

# 163. 内存目标

绝对值：

```text
≤150 MB
```

只是：

> Target。

不是硬性 Release Gate。

更重要：

> 相同真实场景明显低于 VS Code。

参考：

```text
约 ≤ VS Code RAM 50%
```

最终以实际 Benchmark 为准。

---

# 164. Cold Start

目标：

```text
≤2 seconds
```

进入主窗口。

受首次 WebView2 初始化影响时：

> 记录真实结果。

---

# 165. Idle CPU

没有：

- 用户操作；
- Watch Event；
- Git Refresh；
- PDF Render；

时：

> CPU 接近 Idle。

---

# 166. Benchmark A：Shell

```text
0 Projects
```

测：

- Startup；
- RAM；
- CPU。

---

# 167. Benchmark B：Normal Project

```text
1 Project

5 Markdown
3 Python
2 JSON
```

测：

- RAM；
- File Switch。

---

# 168. Benchmark C：Multi Project

```text
4 Projects

约 10 Tabs / Project

Only 1 Active Viewer
```

测：

- RAM；
- Project Switching；
- Session Restore。

---

# 169. Benchmark D：Large Project

存在：

```text
node_modules >100,000 files
```

确认：

- 启动不递归扫描；
- Tree Lazy；
- Watcher 不被 Event Storm 拖垮。

---

# 170. Benchmark E：Agent Changes

Agent 连续修改：

```text
10 Files
```

确认：

- UI 不冻结；
- Watcher Debounce；
- Git Debounce；
- Git 状态正确；
- 不产生大量 Git Processes。

---

# 171. Benchmark F：PDF

测试：

- 10-page PDF；
- 100-page PDF；
- 100-page Scan。

记录：

- Before；
- Open；
- Deep Scroll；
- Switch Away；
- Close。

---

# 172. Benchmark G：Multiple PDF Tabs

```text
5 PDF Tabs
1 Active
```

与：

```text
1 PDF Tab
```

比较。

Inactive PDF：

> 不应导致 RAM 线性上涨。

---

# 173. Benchmark H：Large Diff

构造：

```text
>20,000-line Diff
```

确认：

- Backend 截断；
- WebView 不接收完整巨大 Diff；
- UI 不冻结；
- 可以 Open in VS Code。

---

# 174. Benchmark I：Git Subdirectory Scope

构造：

```text
BigRepo/
├─ apps/viewer/      ← AI Project Viewer Project Root
├─ apps/backend/
└─ packages/
```

分别修改：

```text
apps/viewer/a.ts
apps/backend/b.ts
packages/c.ts
```

验收：

- Git Badge 只统计 viewer Scope；
- Project ● 只反映 viewer Scope；
- Changes 只显示 viewer Scope；
- Tree 只标 viewer Scope；
- Branch/Ahead/Behind 仍是 Repository-wide；
- Recent Commits 只显示影响 viewer Scope 的 Commit；
- UI 显示 Repository 与 Scope。

---

# 175. Phase 1 — Application Shell

只实现：

```text
Tauri 2
Svelte

Single Instance

Project Tabs

Add Project
Remove Project
Project Dedup

Sidebar Header:
Files
Git
Settings Entry
```

Settings：

> Placeholder / Theme Only。

同时处理：

> 应用级快捷键与 WebView2 Accelerator 基础冲突框架。

完成：

> Baseline Benchmark。

然后停止。

---

# 176. Phase 2 — File System & Favorites

实现：

```text
Lazy Tree

Tree Visibility

Show system/generated folders

Name Sort

Favorites First

Folders First 精确语义

Pin File
Pin Folder

Pinned Items Drag Order

Same-parent-only Pin

Project-relative Session Paths

inspect_file

Large File Guard

Binary Detection

Encoding Detection
```

重点：

> 排序永不改变真实文件路径。

---

# 177. Phase 3 — Basic READ

实现：

```text
File Tabs

Viewer Lifecycle

Markdown

Text

Code

JSON

Image

Secure SVG
```

同时完成：

```text
Ctrl+F
Ctrl+W
Ctrl+Tab
Ctrl+Shift+Tab
Ctrl+R
```

的完整应用级行为。

---

# 178. Phase 4 — Session & Settings

实现：

```text
AppState.version

ProjectSession

AppSettings

Pinned State Persistence

Expanded Folder Persistence

Debounced State Save

Atomic Replace

State Migration Skeleton

Session Restore

Settings UI
```

---

# 179. Phase 5 — PDF.js Spike

首先：

```text
Asset Protocol
assetScope
CSP

Local PDF

PDF Worker

Render First Page
```

随后：

```text
Virtualization

Search

Zoom

State Restore

Resource Release

Memory Benchmark
```

Spike 通过后再正式并入 Viewer。

---

# 180. Phase 6 — HANDOFF

实现：

```text
Show in Explorer

Copy Absolute Path
Copy Relative Path

Edit in Notepad

Open File in VS Code
Open Folder in VS Code
Open Project in VS Code

System Default App

Default PDF App

Browser
```

Backend：

> 保留 ExternalEditor 抽象。

Frontend：

> 不获得 Arbitrary Executable 权限。

---

# 181. Phase 7 — Git Review

实现：

```text
Git Repository Detection

Git Root / Project Scope

Git Subdirectory Scope

Git Sidebar Badge

Project Dirty / Clean Indicator

Git Panel patterned after VS Code Source Control

Branch
Ahead / Behind

Changes
Staged Changes

File Git Marks

Unified Diff
Staged Diff

Diff Limit

Scoped Recent Commits

Safe Git Command Layer
```

本阶段刷新：

```text
Project Open
Project Switch
Window Focus
Manual Refresh
```

---

# 182. Phase 8 — RUN / Trust

先完成：

```text
Project Trust
```

再：

```text
HTML → Browser
URL → Browser

PS1
CMD
BAT
EXE
```

脚本必须：

- Visible External Console；
- stdout/stderr 可见；
- 快速结束结果可读；
- Launch Success / Failure Toast。

---

# 183. Phase 9 — Watcher

实现：

```text
Active Project Watch

Watcher Ignore

Viewer Refresh

Git Refresh

Updated Toast

Delete Handling

Rename Handling

Pin Rename/Delete Synchronization

Watcher Debounce
```

注意：

```text
Tree Visibility
≠
Watcher Ignore
```

---

# 184. Phase 10 — Performance, Security & Release Preparation

本阶段禁止新增产品功能。

## Performance Review

检查：

- Event Listener Leak；
- CodeMirror Leak；
- PDF Worker Leak；
- Canvas Leak；
- Page Cache Leak；
- Watcher Leak；
- DOM Leak；
- Git Process Leak；
- Child Process Leak。

## Security Review

检查：

- Path Traversal；
- URL Scheme；
- SVG；
- Markdown Script；
- Git External Diff；
- Git Textconv；
- Command Injection；
- Project Trust；
- EXE Launch；
- Script Arguments；
- Frontend Shell Permission。

## Release Preparation

V1 发布前明确决定：

- Windows Installer Format；
- 是否 Code Sign；
- 是否 Auto Update。

初始建议：

```text
Development
→ tauri dev / local build

Personal-use V1 Release
→ NSIS-style Setup EXE

Auto Update
→ OFF

Code Signing
→ 非 V1 必需
```

如果未来公开分发：

> 再重新评估 Code Signing / Updater / MSI 等需求。

---

# 185. V1 P0

## Application

- Single Instance；
- Multi Project Tabs；
- Files/Git Sidebar Header；
- Settings；
- AppState Version；
- Session Restore；
- Atomic State Persistence。

## File Tree

- Lazy Tree；
- Tree Visibility；
- Show System Folders；
- Name Sort；
- Favorites First；
- Folders First；
- File Pin；
- Folder Pin；
- Pinned Manual Order；
- Project-relative UI State。

## READ

- Markdown；
- Text；
- Code；
- JSON；
- Image；
- PDF。

## REVIEW

- Project Scope Clean / Dirty；
- Git Badge；
- Git Root Detection；
- Subdirectory Scope；
- Branch；
- Ahead / Behind；
- Changes；
- Staged Changes；
- Git File Marks；
- Unified Diff；
- Scoped Recent Commits；
- Safe Git Review。

## RUN

- HTML；
- URL；
- PS1；
- CMD；
- BAT；
- EXE；
- Project Trust；
- Visible External Console。

## HANDOFF

- Notepad；
- VS Code；
- Explorer；
- Browser；
- System Default；
- Default PDF App；
- Copy Paths。

---

# 186. P1

- Search Sidebar；
- Ctrl+P Quick Open；
- Mermaid；
- Side-by-side Diff；
- Commit Detail；
- JSON Tree；
- Copy File Name；
- Copy Path for Prompt；
- Pin File Tab；
- Open With；
- Custom External Editor；
- Run as Administrator；
- Run from Script Directory；
- Project Web URL；
- Serve Built Static Folder；
- Encoding Manual Override；
- Recently Changed；
- Optional Live Monitor All Projects；
- Optional Collapsed-folder Git Descendant Indicator。

---

# 187. Future / Evaluate After V1

暂不承诺：

- Full Manual Sort；
- PDF TOC；
- PDF Thumbnail Sidebar；
- PDF Annotation；
- Full Git Graph；
- Python Runner；
- Node Runner；
- WSL Runner；
- Advanced Process Runner；
- Multi-Repository Workspace。

---

# 188. V1 工程验收 Checklist

## Application

- [ ] Single Instance 正常
- [ ] Project Tabs 正常
- [ ] Add Project 正常
- [ ] Remove Project 不删除真实目录
- [ ] Duplicate Project 被阻止
- [ ] AppState 包含 Version
- [ ] Session Restore 正常
- [ ] State Write 有 Debounce
- [ ] State 使用 Atomic Replace
- [ ] Settings Entry 正常

## Project Tabs

- [ ] Git Project Scope Clean 显示 ✓
- [ ] Git Project Scope Dirty 显示 ●
- [ ] Non-Git Project 不显示 Git 状态符号
- [ ] Inactive Project 可使用 Last Known State

## Path Persistence

- [ ] expandedFolders 使用项目相对路径
- [ ] Active File 使用相对路径身份
- [ ] File Tabs 使用 relativePath 恢复
- [ ] pinnedItems 使用相对路径
- [ ] 项目内部 UI 状态不无必要绑定盘符

## File Tree

- [ ] Lazy Load
- [ ] 启动不递归扫描完整项目
- [ ] `.git` 默认隐藏
- [ ] `node_modules` 默认隐藏
- [ ] `.venv` 默认隐藏
- [ ] `dist` 默认显示
- [ ] `build` 默认显示
- [ ] `target` 默认显示
- [ ] Show system/generated folders 可恢复隐藏目录
- [ ] Tree Visibility 与 Watcher Ignore 独立

## Favorites / Sorting

- [ ] Name Sort 正常
- [ ] Name Mode 的 Folders First 正常
- [ ] Favorites First 正常
- [ ] File 可 Pin
- [ ] Folder 可 Pin
- [ ] Pin 只作用于当前 Parent
- [ ] Pin 不改变真实路径
- [ ] Pinned Area 文件/文件夹可混排
- [ ] Pinned Area Drag Sort 正常
- [ ] Pinned Area 不受 Folders First 影响
- [ ] Unpinned Area 受 Folders First 控制
- [ ] Unpinned 新文件自动排序
- [ ] Rename 可靠识别时保留 Pin
- [ ] Delete 清理 Pin

## File Inspection

- [ ] stat 在完整读取前
- [ ] Size Guard 在 Rust 层
- [ ] BOM Detection 先于 Binary Detect
- [ ] Binary Detect 先于 GB18030
- [ ] UTF-8 Strict Decode
- [ ] GB18030 Fallback
- [ ] UTF-8 BOM
- [ ] UTF-16 LE BOM
- [ ] UTF-16 BE BOM
- [ ] Binary 不作为 Text 发送到 WebView
- [ ] Large File 不冻结 UI

## Markdown

- [ ] 默认 Rendered
- [ ] Source Toggle
- [ ] Source Read-only
- [ ] Table
- [ ] Task List
- [ ] Code Block
- [ ] Local Image
- [ ] Internal Link
- [ ] HTTP/HTTPS Link
- [ ] Raw Script 不执行

## Text / Code

- [ ] TXT
- [ ] LOG
- [ ] CSV
- [ ] Python Highlight
- [ ] JS/TS Highlight
- [ ] PS1 Highlight
- [ ] CMD/BAT 可查看
- [ ] Ctrl+F
- [ ] Read-only

## JSON / YAML / TOML

- [ ] JSON 默认 Formatted
- [ ] JSON 可切 Source
- [ ] YAML 使用 Code Viewer
- [ ] TOML 使用 Code Viewer

## Images

- [ ] PNG
- [ ] JPG/JPEG
- [ ] WebP
- [ ] GIF
- [ ] SVG
- [ ] SVG 使用 Safe Image Context
- [ ] SVG Script 不执行

## PDF

- [ ] PDF.js
- [ ] Local PDF Asset Protocol
- [ ] assetScope 正确
- [ ] CSP worker-src 正确
- [ ] CSP img-src 正确
- [ ] Previous / Next
- [ ] Page Jump
- [ ] Current / Total
- [ ] Zoom
- [ ] Fit Width
- [ ] Fit Page
- [ ] Ctrl+Wheel
- [ ] Search
- [ ] Page State Restore
- [ ] Virtualization
- [ ] Inactive PDF Release
- [ ] Worker Lifecycle
- [ ] 多 PDF Tab 不线性吃 RAM

## Git Availability

- [ ] Git Root = Project Root 正常
- [ ] Project 位于父 Git Repo 内正常
- [ ] Non-Git Project 正常
- [ ] git.exe Missing 不阻塞项目

## Git Subdirectory Scope

- [ ] 正确检测 Git Root
- [ ] 正确计算 Project Scope
- [ ] UI 显示 Repository
- [ ] UI 显示 Scope
- [ ] Badge 只统计 Scope 内 unique paths
- [ ] Project ●/✓ 只反映 Scope
- [ ] Changes 只显示 Scope
- [ ] Staged Changes 只显示 Scope
- [ ] File Marks 只显示 Scope
- [ ] Branch Repo-wide
- [ ] Ahead/Behind Repo-wide
- [ ] Recent Commits Scope-aware

## Git UI

- [ ] 信息结构接近 VS Code Source Control
- [ ] Badge 0 隐藏
- [ ] Badge 1–99
- [ ] Badge >=100 显示 99+
- [ ] 同文件 Staged+Unstaged 时 Badge 只计一次
- [ ] Folder 不显示 Git Count
- [ ] Folder 不显示聚合 M/A
- [ ] File M/A/D/R/?/U 正确
- [ ] Folded-folder Blind Spot 符合设计

## Git Status

- [ ] Branch
- [ ] Upstream
- [ ] Ahead
- [ ] Behind
- [ ] Modified
- [ ] Added
- [ ] Deleted
- [ ] Renamed
- [ ] Untracked
- [ ] Conflict
- [ ] Staged
- [ ] Unstaged
- [ ] 同文件允许同时出现在两组

## Git Diff

- [ ] Working Tree Diff
- [ ] Staged Diff
- [ ] Unified Diff
- [ ] Diff Size Guard
- [ ] Large Diff 不冻结
- [ ] Large Diff 可 Open VS Code
- [ ] no-pager
- [ ] core.quotepath=false
- [ ] no-ext-diff
- [ ] no-textconv
- [ ] 中文文件名正常

## Recent Commits

- [ ] Short Hash
- [ ] Message
- [ ] Relative Time
- [ ] Normal Repo 最近 Commit 正确
- [ ] Subdirectory Scope Commit 正确

## Watcher

- [ ] 默认只 Watch Active Project
- [ ] 与 Tree Expansion 无关
- [ ] Ignore 正常
- [ ] Watch Debounce
- [ ] Git Debounce
- [ ] Agent 修改当前文件自动刷新
- [ ] Updated Toast
- [ ] 连续保存不刷 Toast
- [ ] Delete 当前文件不 Crash
- [ ] Deleted State 正确
- [ ] Rename 更新 Tab
- [ ] Rename 更新 Pin

## HTML / URL

- [ ] HTML 左键源码
- [ ] HTML Open in Browser
- [ ] `.url` 正常
- [ ] URL 只允许 HTTP/HTTPS
- [ ] Modern Web file:// 边界明确

## Script RUN

- [ ] PS1
- [ ] CMD
- [ ] BAT
- [ ] 左键不运行
- [ ] Project Root cwd
- [ ] PowerShell 不 Bypass ExecutionPolicy
- [ ] Visible External Console
- [ ] stdout/stderr 可查看
- [ ] 快速结束不会无反馈闪退
- [ ] Launch Success Toast
- [ ] Launch Failure Toast

## EXE

- [ ] 左键不运行
- [ ] Executable Info Viewer
- [ ] Right-click Run
- [ ] Absolute Path Launch
- [ ] cwd = EXE Parent
- [ ] 不通过 cmd /c 拼接

## MSI

- [ ] Left Click = Unsupported Viewer
- [ ] 不显示普通 Run
- [ ] 可 System Default
- [ ] 可 Explorer

## Project Trust

- [ ] New Project Untrusted
- [ ] 首次 Script Run 确认
- [ ] 首次 EXE Run 确认
- [ ] Trust 持久化
- [ ] Trust 可撤销
- [ ] Trust 不跨项目

## HANDOFF

- [ ] Edit in Notepad
- [ ] Open File in VS Code
- [ ] Open Folder in VS Code
- [ ] Open Project in VS Code
- [ ] VS Code New Window 默认
- [ ] Explorer
- [ ] Copy Absolute Path
- [ ] Copy Relative Path
- [ ] System Default
- [ ] Default PDF Reader
- [ ] ExternalEditor 抽象
- [ ] Frontend 无 Arbitrary Executable 权限

## Keyboard

- [ ] Ctrl+W
- [ ] Ctrl+F
- [ ] Ctrl+Tab
- [ ] Ctrl+Shift+Tab
- [ ] Ctrl+R
- [ ] WebView2 不抢占上述 Application Shortcuts
- [ ] Ctrl+R 不 Reload 整个 WebView

## Empty / Error

- [ ] Empty State
- [ ] Git Missing
- [ ] Non-Git Project
- [ ] Deleted File
- [ ] Unsupported Binary
- [ ] Large File
- [ ] Large Diff
- [ ] Invalid Encoding 不 Crash
- [ ] Missing VS Code 有提示
- [ ] External Process Launch Failure 有反馈

## Performance

- [ ] Full Process Tree RAM
- [ ] Phase 1 Baseline
- [ ] Idle CPU 接近零
- [ ] 启动不全项目扫描
- [ ] V1 无常驻全文 File Index
- [ ] 无高频 Git Poll
- [ ] Watcher Debounce
- [ ] Git Debounce
- [ ] Inactive Viewer Unmount
- [ ] Inactive PDF Release
- [ ] Large Diff Backend 截断
- [ ] RAM 明显低于同场景 VS Code

---

# 189. Scope Guard

以下提议默认拒绝 V1：

```text
“加 Terminal”
```

拒绝。

```text
“Code Viewer 顺便编辑”
```

拒绝。

```text
“加 Git Commit”
```

拒绝。

```text
“加 Push / Pull”
```

拒绝。

```text
“加 Debugger”
```

拒绝。

```text
“加 Extension”
```

拒绝。

```text
“做内置 Browser”
```

拒绝。

```text
“自动识别并运行所有 Python/Node 项目”
```

拒绝。

```text
“整个 File Tree 支持完整 Manual Sort”
```

拒绝。

---

# 190. V1 产品成功标准

Checklist 全部通过：

> 不等于产品一定成功。

最终还需回答：

### 1. Markdown

是否明显比 VS Code 当前阅读流程方便？

### 2. PDF

是否舒服，同时 Inactive PDF 不长期大量占用 RAM？

### 3. Multi Project

是否可以在一个窗口自然切换多个 AI 项目？

### 4. File Tree

Favorites First 是否真正让人高频关注的文件更容易访问，同时 Agent 新增文件不会制造排序维护负担？

### 5. Git

是否形成清楚的：

```text
Project ●
↓
Git [7]
↓
Changes / Staged Changes
↓
Diff
```

逐层信息结构？

### 6. Git Familiarity

熟悉 VS Code Source Control 的用户是否几乎不需要重新学习？

### 7. Git Scope

Monorepo / Repository Subdirectory 场景下，用户看到的 Git 信息是否仍然符合“当前 Project”的直觉？

### 8. Agent Changes

Agent 修改、删除、Rename 文件后，Viewer 是否稳定跟随？

### 9. RUN / HANDOFF

是否能够自然实现：

```text
小改
→ Notepad

正式编辑
→ VS Code

网页
→ Browser

脚本
→ External Console

程序
→ EXE
```

又没有把应用做成完整 IDE？

### 10. Stability / Resources

大型项目、大文件、大 Diff、扫描 PDF 场景是否稳定，同时 Process Tree 的 RAM、CPU、后台活动明显低于 VS Code？

全部达到：

# AI Project Viewer V1 才算真正完成。

---

# 191. 给 ZCode 的开发纪律

禁止：

> 一次实现整份 V1.5。

必须：

```text
Read full V1.5
↓
Plan current Phase
↓
Identify risks
↓
Implement current Phase only
↓
Compile
↓
Run
↓
Test
↓
Benchmark where required
↓
Fix
↓
Report
↓
STOP
```

只有用户明确要求：

> 才进入下一 Phase。

---

# 192. 给 ZCode 的第一条开发指令

请完整阅读：

> **AI Project Viewer V1.5 FINAL**

本版本是唯一有效的 V1 开发规格。

V1.0–V1.4 全部忽略。

当前只允许：

# Phase 1

开始前：

1. 检查 Windows 开发环境；
2. 确认 Rust / Tauri / Node / Package Manager；
3. 输出整体工程结构；
4. 指出 Phase 1 主要技术风险；
5. 不实现 Phase 2+ 功能。

Phase 1 完成后必须：

1. 成功编译；
2. 实际启动；
3. 验证 Single Instance；
4. 验证 Project Tabs；
5. 验证 Add / Remove / Dedup；
6. 验证 Files / Git / Settings Shell；
7. 验证应用级快捷键基础拦截机制；
8. 执行 Process Tree RAM Benchmark；
9. 执行 Idle CPU Benchmark；
10. 记录 Startup Time；
11. 记录 WebView2 Process Count；
12. 报告问题与技术债；
13. 停止。

不得：

- 自动进入 Phase 2；
- 使用大量 TODO 假装完成；
- 为了 Demo 写不可维护临时代码；
- 未实际运行就宣称完成；
- 自行扩大 Scope。

---

# 193. V1.4 → V1.5 变更审计

本节用于防止需求重写导致 Regression。

V1.5 相对于 V1.4 **只进行了以下明确修改**。

## A. Favorites / Sorting

新增明确规则：

```text
Pinned Area
→ 不受 Folders First 影响
→ 完全按人工 Drag Order

Unpinned Area
→ 受 Folders First 开关控制
→ 自动排序
```

Full Manual Sort：

> 仍保持删除状态，没有重新加入。

---

## B. Git Repository Scope

新增：

- Git Root Detection；
- Project Root 位于父 Repository 中的行为；
- Git Repository / Project Scope UI；
- Badge 只统计 Scope；
- Project Dirty 只统计 Scope；
- Changes / Staged 只显示 Scope；
- File Marks 只显示 Scope；
- Recent Commits Scope-aware；
- Branch / Ahead / Behind 保持 Repository-wide；
- 父目录包含多个 Git Repo 时不递归发现。

原有 VS Code-style Git Review：

> 保持不变。

---

## C. Session Path Persistence

新增明确要求：

- expandedFolders 使用 Project-relative Path；
- Active File 使用 Project-relative identity；
- FileTab persistence 以 relativePath 为主；
- pinnedItems 继续使用 Relative Path。

原有 Atomic State / Debounce：

> 保持不变。

---

## D. AppState

恢复：

```typescript
version: number
```

并加入状态 Migration 基础结构。

---

## E. MSI

左键行为从模糊的：

```text
Unsupported / Info
```

明确为：

```text
Unsupported Viewer
```

其他 MSI 规则不变：

> 不提供普通 Run。

---

## F. PDF Future

恢复 Future：

- PDF TOC；
- PDF Thumbnail Sidebar；

并保留：

- PDF Annotation。

PDF.js V1 主方案：

> 未改变。

---

## G. WebView2 Keyboard Handling

将原“实现提醒”升级为正式规格。

要求：

> 应用快捷键优先于 Browser Accelerator。

新增 Checklist。

---

## H. Release Preparation

Phase 10 新增：

> Release Packaging Decision。

不改变 Phase 1–9 功能范围。

---

## I. 明确未发生变化的核心规格

以下 V1.4 已确认内容在 V1.5 **没有被删除或降级**：

- Single Instance；
- Multi Project Tabs；
- Sidebar Header Files / Git；
- Git Badge；
- Project Clean / Dirty；
- Tree Visibility 与 Watcher Ignore 分离；
- `dist/build/target` Tree 默认显示；
- Favorites First；
- Pin File / Folder；
- Pinned 手动排序；
- No Full Manual Sort；
- Markdown Rendered by Default；
- PDF.js；
- PDF Virtualization；
- PDF Resource Release；
- Fixed File Inspection Pipeline；
- GB18030 Fallback；
- Secure SVG；
- Large File Guard；
- CodeMirror Read-only；
- HTML Browser；
- Modern Web file:// 边界；
- Visible Script Console；
- EXE Run；
- MSI No Run；
- Project Trust；
- Notepad Quick Edit；
- VS Code Full Edit；
- ExternalEditor Abstraction；
- Frontend No Arbitrary Execute；
- VS Code-style Read-only Git Panel；
- Changes / Staged Changes；
- Same File May Exist in Both；
- Git Safe Review；
- Diff Size Guard；
- Active Project Watch；
- Delete / Rename Handling；
- Updated Toast；
- Non-Git Graceful Degradation；
- Git Missing Graceful Degradation；
- Core Keyboard Shortcuts；
- Complete Engineering Checklist；
- Process-tree RAM Benchmark；
- Phase-by-phase Development Discipline；
- Scope Guard。

---

# 194. 最终产品闭环

```text
┌───────────────────────────────┐
│ Codex / ZCode / Claude Code   │
│                               │
│            DEVELOP            │
└───────────────┬───────────────┘
                │
                ▼
┌───────────────────────────────┐
│       AI Project Viewer       │
│                               │
│ READ                          │
│ Files / Markdown / PDF / Code │
│                               │
│ REVIEW                        │
│ Git / Changes / Diff          │
│                               │
│ RUN                           │
│ Browser / Script / EXE        │
│                               │
│ HANDOFF                       │
│ Notepad / VS Code / Explorer  │
└───────────────────────────────┘
```

AI Agent：

> 负责主要开发。

AI Project Viewer：

> 负责人的项目观察、阅读、Review 和轻量控制。

Notepad：

> 负责快速小修改。

VS Code：

> 负责真正需要人工介入的完整编辑和调试。

---

# 195. 最终原则

本项目最重要的不是：

> 实现尽可能多的 IDE 功能。

而是：

> **在 Agent 承担主要编码工作的时代，让用户以更低资源消耗、更适合阅读和 Review 的方式，高效掌握多个项目正在发生什么。**

任何新增需求都必须首先判断：

```text
属于 READ？

属于 REVIEW？

属于 RUN？

属于 HANDOFF？
```

如果全部不是：

> 默认拒绝。

即使属于其中之一，也必须继续判断：

> 价值是否足以抵消 RAM、复杂度、后台活动和维护成本？

始终坚持：

# Small, Fast, Focused.

---

# 196. 定稿评审附注（ZCode）

> 本节为 V1.5 定稿评审时 ZCode 提出的附注，**不属于 §1–§195 的正式规格**。
> 附注 A 是对 §65 的事实性修正，建议在 Phase 7 实现前合入正文；
> 附注 B、C 是可选补充，随对应 Phase 顺手落实即可，不阻塞任何开发。

## 附注 A：Git 输出路径基准（修正 §65）——已合入正文（2026-10-10，见 §65 与 §197 审计）

§65 中“Git CLI 通常返回相对于 Git Root 的路径”的表述不完全准确：

```text
git status --porcelain
→ 在子目录运行时，输出相对当前工作目录（cwd）的路径

git diff / git log
→ 输出相对 Git Root 的路径
```

两者基准不一致，按“统一相对 Git Root”的字面理解去解析 status 会出错。

建议规约：

> 所有 Git 命令统一以 `git -C <GitRoot>` 方式执行。

这样全部输出统一相对 Git Root，再统一进行 Scope 过滤与 Project-relative 换算。

实施时机：Phase 7。

## 附注 B：窗口状态持久化（建议）

AppState 目前不包含 Window Bounds（大小、位置、最大化状态）。

重启后窗口回到默认尺寸，体验有损。

建议：

> 持久化 Window Bounds，重启恢复。

实现可用 Tauri window-state 插件，或纳入 AppState。

非必须，可归 Phase 4 或 P1。

## 附注 C：state.json 损坏容错（建议）

§26 的 Atomic Replace 防止了写入过程中的损坏，但无法防御磁盘错误、用户手动编辑出错等场景。

建议启动时：

```text
state.json 解析失败
↓
损坏文件改名备份，例如 state.json.corrupt-<timestamp>
↓
使用默认状态正常启动
↓
不得崩溃退出
```

实施时机：Phase 4。
---

# 197. 增量修订审计(2026-10-01 起,机制沿用 §193)

| 日期 | 节 | 变更 | 出处 |
|---|---|---|---|
| 2026-10-01 | §30 | Files `⋯` 菜单取消;Folders First / Show system folders / Refresh 并入 Settings(⚙ 点进再点回 Files) | owner Phase 2 验收反馈 |
| 2026-10-01 | §33 | 取消 Name / Favorites First 两模式,合并为单一排序制(Pinned 区 + Unpinned 区);Name 模式删除 | owner:"没必要单独保留 name 选项" |
| 2026-10-01 | —(技术性,不改需求) | Windows 下 HTML5 拖拽失效根因 = Tauri 默认 `dragDropEnabled` 拦截;窗口配置改 false(实现细节见 architecture.md §12) | owner:"pin 之间无法拖拽调序" |
| 2026-10-01 | §39(细化) | 拖拽落点语义补全:置顶行上/下半=插前/插后;置顶区上方=插到最顶(原"甩到顶"落死区) | owner:"移动不到最顶部,别的位置可以" |
| 2026-10-01 | §86/§108(细化) | Rendered\|Source、Formatted\|Source 切换入口由查看器内浮动按钮改为**文件页签右键菜单** | owner:"右边又开一个窗口多难看" |
| 2026-10-01 | §186(提前) | "Pin File Tab" 由 P1 提前入 V1:页签默认正常累积;任一页签被"固定"后,新文件顶替未固定页签(顶当前未固定者,其次最后一个未固定者),防堆积(同日二次澄清:首版误做成 VS Code 全预览模型,已改口) | owner 第 8 条+当日澄清 |
| 2026-10-01 | §111(泛化,提前) | 新增右键 "Open with Default App"(opener 直达系统关联程序,不经资源管理器),承接应用内不可看格式(视频等) | owner 第 10 条:"常见类型不要跳出去" |
| 2026-10-01 | —(技术性) | 图片路由修正:JPEG/PNG/GIF 字节天然含 NULL 被文本二进制判定拦截,改为扩展名优先走媒体通道;视觉打磨:浅色阅读面纯白/字体栈 Segoe UI Variable+Cascadia/查看器字号设置(§155 范围) | owner 第 3/6/7/10 条 |
| 2026-10-01 | §22(增量) | AppSettings 新增 `viewer.fontSize`(默认 13),字号设置归位应用级设置并随 Phase 4 持久化;同批 §17 落地时 sortMode 字段随 §33 修订自然消失 | Phase 4(spec-004 D8) |
| 2026-10-09 | §16(修正) | 关闭行为从"最小化到任务栏主区"改为"隐藏到系统托盘":托盘单击恢复、右键菜单 Show/Exit(Exit=唯一退出,落盘后退出) | owner 澄清:"想让这个图标到我画框的那个里面"(系统托盘) |
| 2026-10-02 | §16(增量) | 窗口关闭行为:点关闭=最小化到任务栏不退出;任务栏图标右键"关闭窗口"=真退出(按"是否已最小化"区分两种关闭请求) | owner 指令:"关闭这个软件的时候,它是最小化到任务栏……右键才能选择退出" |
| 2026-10-02 | §6(增量) | "低资源占用"升格为全程第一实现原则(内存最小化):每个开发决策过内存秤,能不驻留不驻留/延迟加载/关闭即释放;"先做完再优化"不被接受 | owner 立规:"要始终秉承一个原则:让内存最小化" |
| 2026-10-01 | §17(增量) | sidebarWidth 交互澄清:侧栏可拖拽调宽(200–600)+键盘步进,按项目持久化;原文档仅有字段无交互明文,Phase 4 首交未做,owner 验收后拍板补上 | owner:"要拖拽" |
| 2026-10-10 | §86(增量,翻案) | MD 阅读列宽度上限(860px)删除,渲染态文本铺满文本区——居中后两侧空带在宽窗口仍"很明显",上限本身才是空白之源;字号可读性由工具栏全局字号调节承担 | owner 二轮反馈:"MD 右侧的空白还是很明显";同轮立规:版本固定 0.6.x 递增不跳段 |
| 2026-10-10 | §86/§100/§107/§108(增量) | 文本类查看器(MD/代码/JSON)顶部增统一操作栏:字号调节(操作全局 §22 viewer.fontSize,与 Settings 同旋钮)+ Find in Document(命中计数+上下条跳转,页导航级,同 §92 PDF 搜索先例);Ctrl+F 统一聚焦当前查看器 Find 框(PDF 含);MD 渲染态阅读列 860px 上限保留但居中(原左贴边在宽窗口呈"右侧空白"误判;**0.6.1 改口:上限删除、文本铺满,居中不足以消空白——见下行**) | owner 指令:"都应该模仿 PDF,设置一个对文本区进行操作的'操作栏'…还有一个 Find in Document"+"MD 最大化后右边冒出空白区域" |
| 2026-10-10 | §30(增量) | Refresh 入口由 Settings 迁至侧栏头部 ⚙ 左侧 ↻ 图标(无文字,点击有旋转反馈,忙碌防连点);同批树行为细化(§27):展开/重展开与项目切换一律重新读盘,不再整会话吃旧缓存(空文件夹可自救),新建顶层目录仍需 Refresh | owner 指令:"把这个 Refresh 放到 Settings 的左侧,但不用显示这个单词"+"点击的时候应该有一个明显的效果";"文件夹里增加了文件,仍然是空的"报障 |
| 2026-10-10 | §27(增量) | 树高亮唯一真源=当前激活页签(旧 selectedRelPath 点击态与页签走岔已删);激活文件时树自动展开祖先链并滚动定位(VS Code reveal);三右键菜单视口钳制 | owner:"左侧文件树高亮显示的文件和文件区高亮显示的文件不一致";"模仿 VSCode…自动展开并高亮";"左下角文件右键菜单显示不完整" |
| 2026-10-10 | §65(修正合入) | 定稿附注 A 合入正文:所有 Git 命令统一 `git -C <GitRoot>` 执行,输出基准统一相对 Git Root(status 在子目录 cwd 与 diff/log 的 Git Root 基准不一致) | §196 附注 A(Phase 7 前合入的既定安排) |
| 2026-10-10 | §54(增量) | Recent Commits 由纯展示改为可点击:点击提交 → 查看区打开提交详情(Message/作者/日期/Hash/涉及文件),文件可再点入该提交视角 diff;Git 查看区接管主区时隐藏普通文件页签行 | owner 0.6.7 验收:"点击以后没有任何反应……可以出一个弹窗,也可以在右侧展开" |
| 2026-10-10 | §71(提前) | Side-by-side 并排 diff 由 P1 提前入 Phase 7:owner 0.6.7 验收对照 VS Code 指出单栏不满足;连带定稿 Git 面板视觉基调=对齐 VS Code Source Control(分段文件名/目录、字母右置、计数徽章、提交图形列) | owner 0.6.7 验收:"你先模仿 VSCode"+"VSCode 那个是并排窗口对比展示" |
| 2026-10-10 | —(技术性) | 提交相对时间单位修正:git %ct 为秒,前端需毫秒,曾显示 "56y ago";已在 Rust 层 ×1000 并加测试 | owner 截图可见 "56y ago" |
| 2026-10-11 | §119(修订) | Run 成功反馈由 "✓ x launched" Toast 改为**无提示**(可见控制台即反馈);失败由角落 Toast 改为**窗口正中的错误弹窗**(标题+具体原因,OK/Esc 关闭) | owner:"成功的话直接弹出来就行…不要再显示那个横幅。如果不成功,应该在窗口正中间弹出一个错误信息窗口,并且说清楚错误原因" |
| 2026-10-11 | §164(增量) | Settings 诊断区撤下 Channel/Build/Startup/Shortcut 读数,**只留 Export Diagnostics 按钮**(读数仍进导出报告;测量本身不变) | owner:"这都是什么乱七八糟的信息啊…你不就留一个这个 Export 的按钮不就完了吗" |
| 2026-10-10 | §27(增量) | 树高亮补充右键语义:某行的右键菜单打开期间,该行**独占**高亮(恰好一行常亮);菜单关闭即还原"唯一真源=激活页签"——不做粘滞右键选中,避免重造两套真值 | owner 0.6.11 复验:"右键 Example.url,Example 并没有高显,之前的 styles.css 反而高显" |
| 2026-10-11 | §198(新增) | 新增 Open Recent(最近打开的文件夹):成功打开的项目记入 MRU 列表(去重、上限 10、移除项目不丢记录、会话恢复不记录);+ 号在有记录时改为两段式菜单(Browse 永远第一项+最近列表+Clear);空白页同款只读列表;失效文件夹置灰。**Phase 顺延:Phase 10(§184)改为 spec-011** | owner 指令:"我需要像 VS Code 一样,在增加新项目时有一个 Open Recent,记录最近打开的文件夹(比如最多 10 个不同的文件夹)";交互设计过目后原话"开工" |
| 2026-10-11 | §22(增量) | 查看器字号上限 20px→**32px**(下限 11 不变,默认 13 不变;范围常量收单一真值,解析自愈共用) | owner:"字体怎么最大加到20px就到头了"(0.7.4 行号对齐复验通过后提出) |
| 2026-10-11 | §184(决定确认) | 发版三决定由 owner 拍板采纳 §184 初始建议:**安装包=NSIS Setup EXE;Code Sign=V1 不签;Auto Update=V1 关**(体验渠道更新机制属开发基建,不受影响)。§184 正文未改;"初始建议"升级为已拍板。实际打包/发布仍是独立动作,依红线须 owner 届时点头 | Phase 10(spec-011)开工前 A2 对齐:owner 过目范围+三决定建议表后原话"开工" |
| 2026-10-26 | §184(决定确认+执行) | **正式安装版落地**:webviewInstallMode=**offlineInstaller**(离线大包,对方电脑缺显示引擎也能装);NSIS 打包执行(0.8.13,安装包 ~210MB 交仓库 `离线安装包/` 目录,owner 指定);未签名→他人首装弹 SmartScreen 蓝警告属预期(点"仍要运行");配套:正式版关闭调试端口 9322(spec-011 记档债务同轮清偿,dev/体验版保留供活体直连) | owner 2026-10-26 拍板"离线大包"(webviewInstallMode 三选一,spec-011 收尾遗留项) |
| 2026-10-26 | §199(新增) | 新增**界面语言切换**:Settings 加 Language 选项(English/简体中文,**默认英文**,owner 指定),切换即时生效并持久化;翻译整个界面(菜单/弹窗/提示/欢迎页/托盘/时间显示),**不翻**用户文件内容与软件名;后端报错文案前端映射翻译;中文用微软雅黑一系;实现=spec-016,版本 0.8.14,安装包同步重打(两语言一包) | owner 指令:"要把现在的软件再做一个中文版。可以在软件设置里加一个语言选项,支持切换英文和中文,默认是英文";范围对齐后拍板"按方案开工" |
| 2026-10-26 | §122(修订) | **exe 信息卡补齐启动按钮(0.8.11 工程默认翻案)**:.exe 卡此前是唯一无按钮的信息卡(当时理由:裸启动=执行任意程序);现按 owner 拍板加 [Run]+[Show in File Explorer],**Run 走与右键完全相同的信任门**(未信任项目首次运行仍弹确认)——按钮只加可见性不加旁路;"Use Run (right-click)"指引句退役 | owner 看自家安装包的 exe 卡问"为什么没有打开按钮?我记得做过"后选"补齐两个按钮" |
| 2026-10-31 | §200(新增) | 新增**按路径定位**:Ctrl+L/侧栏放大镜按钮弹输入框,粘贴文件夹/文件路径→跳到包含它的已打开项目并在树里展开定位(文件=右侧打开,文件夹=高亮+展开);容错引号/斜杠/大小写;不在项目内/不存在/藏于隐藏系统文件夹=错误提示不动界面;配套修复侧栏头部三图标垂直对齐(历史潜伏)。实现=spec-017,版本 0.8.18,Rust 零改动 | owner 指令:"现在缺一个能根据文件夹/文件路径地址,自动定位到某个项目文件夹或文件的功能";方案呈报后认可+两条修改(图标换放大镜"用来查询路径的图标样式";三图标"高度根本就没有对齐");**开工未经确认被叫停立规**(方案必先经 owner 确认,workflow §四已补硬门)后按确认继续 |
| 2026-11-05 | §201(新增) | 新增**文档内链规范化定位**:Markdown 内链(`../`/`./`/`%20`/`#锚点`/`?查询`/`\`分隔/`/`开头按项目根解读)统一解析为规范相对路径——点击后左侧树展开滚动定位到目标文件(此前带 `..` 脏段的路径导致定位断裂、复制绝对路径带 `docs\..\` 脏段、同一文件可开两个页签);**真隐藏目录(§29 八名单)链临时显示**:打开其中的文件期间,该文件及其隐藏祖先目录行临时显示在树中(不动开关设置),该文件最后一个页签关闭后自动消失;图片 src 同规范解析。实现=spec-018,版本 0.8.19,Rust 零改动 | owner 报障×2(双截图:"点击文档里的链接跳转时,左侧文件树里并没有定位到对应的文档"+复制绝对路径带 `docs\..` 差异);其"隐藏文件夹临时显示"原则经澄清(.agents 本不在 §29 八名单)后确认为对真隐藏目录的行为;方案三点(主修复/B 部分随做/`/`根相对)owner 原话"三个点都同意,开始做吧" |
| 2026-11-05 | §201(增量,0.8.20 返工) | 定位滚动语义:reveal 后目标行**大致居中**(scrollIntoView block=nearest→center,链接跳转与按路径定位共用;列表首尾行按滚动边界 clamp,VS Code 同款);连带修复潜伏 bug——树根不进 expandedFolders 导致**根级文件**定位滚动从未生效 | owner 验收 0.8.19 时反馈(截图):"高亮显示在文件树里的定位会落在区域边缘。这样体验不好,最好让它大致居中" |
| 2026-11-05 | §202(新增,基建) | **发布即点亮**(SPEC-INFRA-001 增量):客户端监听 updates 目录(事件驱动,非轮询,开发版零路径),新一轮发布落盘的瞬间,运行中客户端的 Update 按钮自动亮起(悬停带新版说明)——省掉"重启软件才见点亮"的一次重启;发布脚本改原子落盘(staging+rename)+文件锁重试;实现=spec-019,版本 0.8.21;§184"V1 不做在线 auto update"不受影响(仍是纯本地发布链,无网络) | owner 指令:"你把这个软件改成更新可以由你来激活的方式吧……你让我更新的时候,你自己去点亮 update。我一打开软件发现 update 按钮是被点亮的,我直接点一下就可以了" |
| 2026-11-07 | §82(增量) | **切回项目/回到窗口自动重读打开的文件**:非激活项目期间发生的外部改写,在切回该项目、或应用窗口重获焦点的瞬间,该项目所有打开页签从磁盘重读(没变的不动不闪,变了的换新并保留 §82 的「✓ 已更新」提示;文件已删的页签转删除态,文件回来了自动复活)。背景:文件监听只挂激活项目(§77),切走期间的改写此前无人感知,切回只刷新树(0.8.6)不刷新内容——owner 报障「文章改过只剩五十几行,显示的还是改之前的版本」。配套:↻ 刷新按钮补齐内容重读(此前按钮只刷树+git,比 Ctrl+R 少一步;owner 立规「所有操作必须有按钮」,按钮必须是完整路径)。实现=版本 0.8.22,Rust 零改动 | owner 报障(截图):"这篇文章刚刚被改过,改过之后就只有五十几行了,怎么显示的还是改之前的版本";方案(owner 确认「按你上面的方案修吧」)=回到项目/回到窗口两个时刻批量重读+按钮收口 |
| 2026-11-07 | §184(增量,体验渠道) | **更新后自动重启结构化**:体验版 Update 的换新-交接环节,新进程启动时先等旧进程真正退出(操作系统级进程句柄等待,上限 2s,失败即放行)再继续——此前 spawn-then-exit 存在竞态:新进程抢先到"防重复打开"检查点,把将退未退的旧进程当成已有实例而被安静劝退,两代进程同归于尽(owner 报障"点完 update 没有自动重启,软件自己就关了")。实现=版本 0.8.23 | owner 报障原话:"我点完 update 以后没有自动重启啊,这个软件自己就关了";方案(owner 确认「继续」)=父进程 PID 随环境传给新进程,新进程等该句柄后再初始化 |
| 2026-11-08 | §86(增量) | **Markdown 数学公式+Mermaid 图渲染**:$行内$/\$\$块\$\$/```math 围栏→KaTeX 排版(VS Code 同款插件,\$ 转义与货币不误判);```mermaid 围栏→流程图/时序图/甘特图等 SVG(解析失败局部化:坏块警示+源码保留,同文档好块不受牵连)。**两引擎均按需加载**(内存 §6):纯文文档零加载,首个含公式/含图文档才拉对应引擎,守卫固化。实现=spec-020,版本 0.8.24,Rust 零改动 | owner 问"这个软件目前支持markdown数学公式和mermaid流程图渲染吗"→答均不支持并给建议→owner 拍板"都加。你写一个带数学公式和画图的md样例,做一下验证";样例=仓库 fixtures docs/math-mermaid-demo.md,视觉模型截图×7 亲验全过 |
| 2026-11-08 | §200(增量) | 定位到未打开文件夹的报错必须**说清下一步**:路径的文件夹在盘上存在但没有任何打开项目含它→报「这个文件夹还没有在软件里打开——先用左上角「＋」按钮打开它所在的文件夹,再重新定位」(原报错只说「不在任何已打开的项目内」不说该怎么办);连文件夹都不存在→报「路径不存在」;报错永远指向第一个真正缺的步骤。实现=版本 0.8.25,spec-017 增量 | owner:「按说这个时候应该显示一个错误信息。但这个错误信息一定要很明确,说明该文件所在的文件夹还没有被打开、需要先打开它所在的文件夹」 |
| 2026-11-10 | §100(增量) | **等宽场景中文渲染修复**:--font-mono 在拉丁等宽字体(Cascadia/Consolas)之后显式补中文字体 Microsoft YaHei(照 §199 spec-016 给 --font-ui 补雅黑的同一先例)——此前 mono 栈无任何中文字形,TXT/代码/diff/MD 代码块里的中文逐字掉进系统等宽回退(Windows 宋体 13px 发丝笔画),与 ClearType 乌黑的英文同段落并排,视觉上"中文特别浅";补雅黑后只有 CJK 字形换字体,拉丁代码字体不变。实现=版本 0.8.26,一行 token,Rust 零改动;像素级 before/after 量化+视觉模型终审通过,守卫固化 | owner 报障(截图):「TXT 文档里面的中文文字的字体颜色显示特别浅,看上去体验非常不好,优化一下」 |
| 2026-11-10 | §86(增量) | **Markdown 表格渲染修复**:单元格内长路径行内代码段不可断行,把表格 min-content 钉死(实测 882px 与窗宽无关),长中文列被压成 73px 竖条(行高 1188px)、表格戳出 88ch 正文列——修=单元格内代码段允许 overflow-wrap:anywhere(塌缩 min-content,列宽恢复分配)+表格改 display:block/max-width:100%/overflow-x:auto(GitHub 同款:表永不超正文列,病态宽表就地横滚);小表与正文行内代码渲染零变化。实现=版本 0.8.27,CSS 两条,Rust 零改动;量化 before/after+真 app 截图亲验+守卫×5 固化 | owner 报障(截图,WordsStudy docs/testing.md):「看一下这个文档,它的这个表格的渲染完全是有问题的啊」 |
| 2026-11-10 | §148/§149(增量交付) | **定位对话框补齐按名搜索(§148 Quick Open 首次落地)**:spec-017 定位框原只把输入当**路径**从项目根走查,裸文件名只在根找(§148「按文件名搜索」一直缺件);现相对输入走查失败→**当前项目内搜索**,严格按 §149 管线(按需异步枚举+树可见性忽略规则+临时结果,零常驻索引,禁启动期全扫):无分隔符按名匹配/带分隔符按路径尾缀匹配,唯一命中直跳,多命中对话框内嵌列表(前 50+提示收紧),绝对路径不搜保留 §200 分流报错。实现=版本 0.8.28,spec-017 §五 增量(D12–D15);Rust 新命令 search_project_files+守卫 cargo 10/vitest 4/phase3 8;§148 的 Ctrl+P 键位**判定不绑**(owner 不用快捷键,入口=放大镜按钮+Ctrl+L,要绑一行翻案) | owner 报障:「我发现现在这个项目的文件搜索功能还是有问题,比如我搜索这个文件client-runtime-delivery-closeout.md,就搜不到,必须得给它一个比较完整的路径名,像类似这样docs/specs/designs/client-runtime-delivery-closeout.md才能搜到」 |
| 2026-11-15 | §86–§89(增量交付) | **渲染视图内图片点击放大(Lightbox)**:此前 MD 内联图片只随正文宽缩放,点击无动作;现点普通图片(不在链接内且已成功解码)弹暗面居中放大窗——工具栏 适应/100%/+/−/尺寸读数+右上×,滚轮缩放,放大后拖动,遮罩环/Esc/× 三路关闭。数据源=正文 img 已加载的 data URL(零重读盘),关闭即弃(零驻留,V1.5 §6);缩放模型与图片文件查看器(§109)抽成共享 ImageStage 一处维护;链接包图仍走链接(§89 链接语义优先);远程 http 图 CSP 本就不显示,维持 N/A。实现=版本 0.8.29,spec-021;守卫 vitest 3/phase3 6;文案复用 viewer.* 词典零新键,中英随语言切换 | owner 需求(带截图):「我现在看的这个 MD 文档里面有时会有一些图,能不能点击图片后弹出一个图片窗口,然后在这个窗口里把图片放大来看?」→方案呈报后回「开工」 |
| 2026-11-16 | §86–§89(增量交付·返修) | **Lightbox 返修两件**:①缩放冻结修复——放大超过面板宽后画面不再变大只剩读数涨(flex-shrink 默认 1 把越界图片压回容器宽;诊断探针实证 477% 时要求宽 2289.6px 实渲染 1230px=面板宽),修=共享 ImageStage 图片 flex-shrink:0,图片文件查看器(§109)同愈;②弹窗可拖动——抓住顶部工具栏可把整个弹窗拖到任意位置(视口钳制防拖丢,每次打开回居中),图片拖动平移照旧。实现=版本 0.8.30,spec-021 返工轮;守卫 phase3 +3(zoom_grows_past_stage/drag_pans/window_drag_by_bar) | owner 两报:「这个看图窗口无法通过鼠标去移动,这个体验不好」;「当你通过滚轮不断放大倍数的时候,差不多超过 150% 多之后再往上放大,就只能看到数字在变……显示都 300% 多了,但实际上从 150% 多开始,整个图片一点变化都没有」 |
| 2026-11-16 | §148/§149(增量修订) | **定位搜索范围扩到所有已打开的项目**:0.8.28 的按名搜索只搜当前激活项目,文件在别的已打开页签里就永远搜不到——owner 在 QuantTrading 页签搜只在 CodeAudit 存在的 `docs/skills/wrap.md` 零命中(取证:全 VibeCoding 仅一份+失败截图树与 QuantTrading\docs 逐项吻合,非匹配 bug 是范围缺口)。现**当前项目零命中时自动搜其余已打开页签**(同一 §149 管线:按需 walk+树可见性+每页签上限,坏根跳过;Rust 零改动):跨项目唯一命中直接切页签落地(复用绝对路径跨项目管线),多命中列表行带项目名(页签序分组),全零命中提示改「所有已打开的项目里都没有匹配」点名范围;当前项目有命中时行为与 0.8.28 完全一致(零回归)。**搜索过程反馈**:对话框内「正在搜索…」状态行(旋转指示)提交即显终态即隐,Go 同期置灰——治"按了没反应,过一会才见底部 toast"。实现=版本 0.8.31,spec-017 §六 增量(D16–D20);守卫 vitest 5/phase3 4,视觉模型 3/3;仍零驻留(结果瞬态关即弃,§149 边界不破) | owner 报障(双截图):「你看一下,这个文档明明是存在的,为什么在 locate 里还是找不到呢?」→方案呈报(扩范围/只改提示语/维持现状三选)→拍板「扩范围」→开工令同步追加:「另外搜索过程要有一个明显的反馈,现在我搜索路径,它一直没反馈,过一会才能看到底部那个提示框」 |
| 2026-11-17 | §148/§149(增量修订·性能) | **定位搜索提速(并行枚举+重试即取代+进度计数)**:0.8.31 跨项目 sweep 使一次零命中搜索全量枚举 owner 真实打开集 **128 万条**(MyProxy 83.8万/QuantTrading 35.5万,机器生成数据目录不在隐藏表),单线程约 30s。修=纯提速零语义变化:①枚举改 std 作用域线程工作队列(零新依赖,排序保确定性,cap/truncated 语义原样);②inFlight 门换 gen 取代——飞行中新 Enter 不再被静默吞("按了没反应"的一半是它),关框即取消;③反馈行 sweep 阶段显示 k/n 进度。实测(release 预热,逐项目):MyProxy 13.6s→2.59s/QuantTrading 11.2s→1.93s,墙钟≈最慢页签。实现=版本 0.8.32,spec-017 §七 增量(D21–D23);守卫 cargo 4/vitest 3/phase3 零回归×3;仍零驻留 | owner 报障(截图):「你看一下,这个文件搜索特别慢,我觉得大概得半分钟了,搜个文件不至于吧?现在这个搜索效率太低了,肯定是可以优化的」 |
| 2026-11-18 | §73/§75(细化·技术性,不改需求语义) | **Windows 会话结束期间不再启动 git 子进程**:此前文件监视触发的 git 状态刷新(§73/§75 触发链)无任何关机防护——其他应用在关机时写盘仍会触发本项目拉起 git.exe,而"会话正在关"的窗口里新进程必然初始化失败(0xc0000142),其系统错误框骑在关机屏上会**阻塞 Windows 重启**(owner 2026-11-18 17:11 实发,弹窗卡死重启;归因未实锤但本链路为确定性缺口,修掉即从嫌疑集中永久除名)。修=git 启动唯一出口处一道会话闸(SM_SHUTTINGDOWN 非零即跳过,快照走 error 态随界面消亡,不落盘;§20 零持久化保证下次启动全量重读,无脏状态)。关机前正常刷新行为零变化。实现=版本 0.8.33,spec-022(D1–D4);守卫 cargo 3/git-suite 33×2/watcher-freeze-guard/phase3 165×2 | owner 报障(手机照片):「我刚才重启电脑的时候,有个 Git 窗口一直关不掉,搞得我甚至无法重启」 |
| 2026-11-18 | §10/界面 chrome(增量需求) | **标题栏版本号**:应用名此前只存在于原生标题栏左上角,版本号界面上无任何可见入口(owner「从来没见过这个版本号」)——现启动后标题栏显示「AI Project Viewer <版本>」(如 0.8.34),任务栏悬停同显,每次升级自动跟随(版本真值=tauri.conf.json `version`,经既有 app_version 命令取,零第四处手工同步);版本取不到时退裸名不出「unknown」。实现=版本 0.8.34,spec-023;守卫 vitest 3/phase3 +1(spec023_title_carries_version:document.title 与配置版本全等) | owner 需求:「你这个软件我看还有一个版本号 0.8.33,我从来没见过这个版本号。你在软件左上角的名字旁边加一个版本号吧,这样能看到」 |
| 2026-11-18 | §10/界面 chrome(返修) | **标题栏版本号返修(0.8.34 发出去未生效)**:原生 setTitle 是改动类窗口命令,core:default 不含 core:window:allow-set-title,调用被 Tauri v2 权限系统拒绝又被静默 catch 吞,标题栏未变;而守卫断言的 document.title 不走权限系统照绿——「同串双写=可断言代理」在权限边界分叉(lessons L66)。修:capabilities 显式授权+失败进诊断日志留痕+守卫改 win32 直读原生窗口标题为主断言(干预实验实锤:加权限重建后原生标题当场带版本)。实现=版本 0.8.35,spec-023 返修轮;守卫 phase3 双断言(native/dom) | owner 截图报障:「没看到版本号啊??」 |
| 2026-12-02 | §109/§86–§89(缺陷修复) | **图片实际缩放比例显示与平滑缩放**:此前共享 `ImageStage` 在 Fit 模式下未计算实际显示倍率,`zoom` 硬停 `1`,工具栏在 Fit 下隐藏百分比只剩静态 `100%` 按钮(且 `100%` 按钮在任意手动倍率下都误亮);大图 Fit 态(~50%)点 `+` 暴跳 125%、点 `−` 反涨 80%。现监听画布容器尺寸(ResizeObserver 卸载即断,零常驻内存)实时计算 Fit 实际比例并在加减号右侧常显(`tabular-nums` 防抖动),拖动窗口/侧栏实时更新;`+`/`−` 与滚轮统一基于当前实际比例按等比 `1.15` 增减(超大图自适应低于 10% 时下限顺势放宽,保证 `−` 永不反涨);`100%` 按钮仅在手动恰好 100% 时高亮;文件查看器与 Markdown 点图放大弹窗同步生效。实现=版本 0.8.36,spec-024;守卫 vitest 6/phase3 3+视觉终审 4/4 | owner 截图报障(2320×1682 大图):「1.当前显示比例错误(实际 50% 多却只见 100%);2.缩放步长过大(点加号直接变 120%+);3.建议加减号右侧显示当前实际比例并基于当前比例增减」→方案确认「选项A,开工」 |
| 2026-12-05 | §203(新增) | 新增**项目页签等宽与标签条滚动**:顶部项目标签统一 160px(owner 拍板)、超长名字省略号、git 状态图标右对齐、悬停提示=完整名称+路径;标签过多时所有标签等量变窄、到骨架下限后整条滚动,"+"/Update 按钮不被挤压;文件页签行宽度规则不变;两条标签条不再显示横向滚动条,鼠标滚轮在条上即可左右滚动(恢复 0.7.18 记在账上但从未入库的三处样式,并补常驻守卫)。配套修复「未激活过的项目页签启动后不显示 git 状态图标」(每个项目第一次取数被状态对象的身份核对丢弃)。实现=spec-025,版本 0.8.37,Rust 零改动;守卫 phase3 +18(spec025_tabs)+视觉终审 | owner 截图需求(2026-12-05):「我想把顶部标签栏改成等宽样式,提升美观度。具体需求如下:1. 标签宽度统一,参考能完整显示"Quant Trading"这个项目名称的宽度。2. 当标题名称超过宽度时,显示省略号。3. 鼠标悬停在标题栏上时,能完整显示标题名称。」→ 方案呈报后拍板「页间宽度按 160px,其他的按你的推荐,开工吧」 |
| 2026-12-06 | §86–§89(缺陷修复) | **Markdown 待办清单排版修复**:此前带粗体/链接/行内代码的待办项被拆成多栏(标题一栏、正文一栏、粗体一字一行、链接竖排),自 0.7.23 起每一版都有——包着整条待办项内容的元素被设成了弹性横排容器。现在每条待办项=复选框占一列+文字整段行内排版(粗体、链接、行内代码留在句子里),折行对齐到首行文字的起点,窗口变窄时在同一栏内折行;嵌套清单对齐到所属项的文字起点,其中嵌套的待办项文字与同级圆点同一起点;已勾选的项整条变淡(含其中的链接),已勾选与未勾选的复选框在同一高度。纯文字待办项与不含待办清单的文档显示不变。实现=版本 0.8.38,spec-026,Rust 零改动;守卫 vitest 1/phase3 13+视觉终审三轮,末轮通过 | owner 截图提问(2026-12-06):「分析一下这个文档,在阅读器里显示的表格形式不对,是作者写法错了还是渲染的问题?」→ 答渲染问题(那段是待办清单不是表格)、方案落纸面 → 拍「A 开工」 |
| 2026-12-17 | §122/§123/§139(增量) | **快捷方式(.lnk)并入 EXE 同款通道**:此前 .lnk 无专门通道——落进通用「二进制文件」卡片,卡片上唯一的启动按钮(Open with Default App)对可执行类扩展名禁用并提示「右键用 Run」,而 .lnk 的右键菜单里没有 Run,三处叠加成死路。现左键 .lnk 出 EXE 同款信息卡(类型「Windows Shortcut」+**Run**+Show in File Explorer),Run 走同一条项目信任闸后由系统解析快捷方式启动(目标/参数/起始位置=快捷方式所存,目标可在项目外,等于资源管理器双击);右键菜单与 .exe 相同;更新前打开的 .lnk 页签重启后自动升级为新卡;「Open with Default App」对 .lnk 继续禁用。实现=版本 0.8.39,spec-027;守卫 cargo 4/vitest 5/phase3 5+独立实例 3+视觉终审 | owner 截图报障(2026-12-17):「这种点 link 文件应该和点 exe 文件一样,都是应该我可以在在点击这个按钮应该能够启动的」→ 诊断+方案呈报 → 「开工」 |
| 2026-12-17 | §83/§106/§160.5/§82(缺陷修复)+§203(增量) | **重启后信息卡字段丢失与启动误报修复**:大小、修改时间、"为何不能预览"都是只在运行期存在的字段,重启恢复页签时没有任何代码把它们补回来——二进制文件与超过 20 MB 的文件卡片重启后退化成通用的「Cannot display this file.」(原因文案与大小那行整个消失);exe / 快捷方式 / 视频音频卡重启时先缺 Size / Modified 两行,由启动后的"内容追赶"补上,而那次**补上**被误判成"文件变了",当前页签是这类卡片时每次启动都冒一条「✓ ××× updated」(文件根本没变;自 0.8.39 快捷方式并入信息卡后,owner 钉着的快捷方式页签每次重启必现)。现:原因按页签类型推导、大小与修改时间由首次追赶回填、首次回填不算变化;四类信息卡走同一个分支(二进制/超大卡的大小此后也跟随文件变化)。另:顶栏 Update 按钮不再贴窗口右缘,右侧留 12px(与首个项目页签的左留白相同),标签溢出滚到头时同样保留。实现=版本 0.8.40,spec-027 增量 + spec-019 增量,Rust 产品路径零改动;守卫 vitest 12/cargo 1/独立实例 4/spec025 3 改判+1 新增/acceptance-r3 1 改判/phase3 1+视觉终审(见 §205) | owner 2026-12-17(看过 0.8.39 汇报所列已知问题与技术债后):「已update,我看你提到几个已知的问题与技术债,那你现在就全部处理掉。」 |
| 2026-12-17 | §83/§106/§160.5/§174(打磨) | **三处小修(挂账清仓批 spec-028 B1–B3)**:①二进制 / 超大文件卡的主按钮「Open with Default App」在放不下一行时两行折匀(「Open with」/「Default App」,此前第二行只剩「App」),文案不变、放得下的标签(含中文)仍一行;②Markdown 待办清单顶层复选框列与标题 / 段落左缘齐平(此前偏右 3px),嵌套层与折行等既有版式不变;③二进制 / 超大 / exe 与快捷方式 / 视频音频四类信息卡的文件大小同一规则(1 MB 以下 KB、以上 MB,一位小数;此前二进制与超大卡几 KB 的文件显示「0.0 MB」)。实现=版本 0.8.41,Rust 零改动、零新词条、零新增常驻内存;守卫 vitest 4/phase3 3+视觉终审(见 §206)。另:2026-10-13 留问的「代码 / 文本面要不要换暖纸底」实测三面已同纸(§95 0.8.0 起),结案 | owner 2026-12-17 对挂账清仓批方案回「按推荐来，开工」 |
| 2026-12-18 | §71/§207(打磨;需求正文此前没提,是并排对比上线时记下的打磨项) | **Git 对比视图行内高亮(0.8.42)**:并排对比里被修改的行,变动的那一段文字再盖一层更深的底色(旧侧偏红、新侧偏绿),没变的字保持浅底色;此前整格只有一层浅底色,长行里要肉眼找差异。做法=前后缀裁剪(不做字符级 diff):一行两处改动连成一段、包一层条件的改法新侧整段盖住,均为已知边界。Rust 零改动、零新词条、零新增常驻内存;守卫 vitest 6 / git-suite 4(行内标记先红后绿 + 近上限压测三条)+视觉终审(见 §207) | owner 2026-12-17 对挂账清仓批方案回「按推荐来，开工」(§五 #3 取默认=做) |
| 2026-12-18 | §117(测试闸)+§207(勘误) | **脚本 Run 的启动半并入 e2e 干跑闸**(0.8.40 把 exe 并入时有意留下脚本这一个,因为手动工具靠它在测试启动器下验证可见控制台;现手动工具改成不带 AIV_TEST_PROJECT 启动,闸补齐——三类 Run 在自动化测试里都不会在桌面弹窗,对使用者没有任何可见变化;实现=提交 e2eff2d,spec-028 C1,未发版)。另:§207 里「特大对比关掉后内存不会立刻归还」一句补上实测——10–30 秒内浏览器会自己收干净,不是泄漏(spec-028 N1;当天的压测把测试工具留下的引用误记成残留,教训 L68) | owner 2026-12-18「以上四件均同意。」(脚本 Run 加闸的那一次 15 秒弹窗)、「“特大的对比关掉后内存不马上归还” 这个也要解决。」→ 同晚「按你的建议吧」= 不做、结案 |
| 2026-12-19 | §184(发布准备)+§162–§174(基准) | **离线安装包重打为 0.8.42**(2026-12-18;HEAD 源码构建,对使用者与体验渠道的 0.8.42 无可见差异;入 `离线安装包/`,0.8.14 的旧包未动;体积 289.9 MiB,比预期大约 80 MiB——微软的 WebView2 离线安装器变大了);**全量基准 A–I 复跑**(2026-12-19;32 条检查 31 过、1 没过(A 档空闲 CPU 2.48 CPU·秒/60 秒,闸 < 1.2;10 月 0.12)——其余各档与 10 月持平或更好;没过的这条已追测到「在浏览器主进程、时有时无」,根因没查清);数值、闸与判读在 testing.md §4「2026-12-19 T3 全量基准复跑」条。另按 owner 一句话删掉两个旧安装包与测试残留 | owner 2026-12-18「以上四件均同意。」、「按你的建议吧，删除清单：没用的都删」 |
| 2026-12-19 | §73/§75/§76/§183(细化·技术性,不改需求语义) | **文件监视触发的 git 状态刷新加节流**:此前文件每变一批就立刻刷新一次(一次刷新起三个 git 进程),刷新一个接一个没有间隔——基准 E 档的闸用采样计数只看到其中两三成,真实数字是每分钟 717 个 git.exe(≈ 单核两成的处理器时间)。现同一项目每秒至多一次快照,首次立即、末次不丢;启动 / 手动 ↻ / 获焦 / 切项目的即时刷新不变(§75 的 ~400 毫秒防抖此前只描述这些路径,文件监视通路没有防抖)。修后实测每分钟 180 个、git 处理器时间降到四分之一;徽标在连续改写期间最多每秒更新一次。实现=版本 0.8.43,spec-028 N3;守卫 vitest 5 条 + 基准 E 档精确计数 + git-suite 37/37 + phase3 220 | owner 2026-12-19「已知问题与去处，列的几个都要处理，除了“备份仓库公开”，这个暂时不管」 |
| 2026-12-19 | §6/§96(缺陷修复) | **PDF 关页签后画布位图当场归还**:此前关页签只是把画布从页面上摘掉,摘掉的画布一直攥着位图直到浏览器下次垃圾回收,空闲的查看器触发不了——逐进程量渲染进程,100 页文字版每开关一次多留约 22 MB、线性(五轮 +104 → +193 MB),上午「没泄漏迹象」的判断只看了页面 JS 堆和节点总数。另 PDF 引擎每开一次往页面字体表登记一个字体、关时不注销。现三处释放点先把画布宽高设 0,最后一个 PDF 页签关掉时注销多出来的字体;修后六轮开关不再增长。实现=版本 0.8.44,spec-028 N4;守卫 pdf-suite 末尾两条 | 同上(owner 一句话收口已知问题) |
| 2026-12-19 | §73/§75/§183(细化·技术性,不改需求语义) | **git 快照的两个记忆**:一次快照原是三个 git 进程(查仓库根 / 查状态 / 查提交列表);现在仓库根用「从项目文件夹往上找最近的 .git」核对后复用上次的答案,提交列表按「仓库根 + 范围 + HEAD」记住、HEAD 不变不重查——文件连续改写期间每分钟 git.exe 180 → 60(未节流时 717)。各带上限;仓库被删 / 被建 / 嵌套库都会重新问 git。实现=版本 0.8.45,spec-028 N3;守卫 cargo 四条 + 基准 E 档(门槛 110) | 同上 |
| 2026-12-19 | §6/§94/§96(缺陷修复) | **PDF 页签关后整套页面节点可回收**:此前「每开关一次多 5 个游离节点」,真查下去是关掉的 PDF 页签整套页面(100 个页槽 + 工具栏 + 右键菜单)在强制回收后仍活着——pdf.js 把我们交给它的后台线程记在模块级槽位里从不清,线程的事件闭包攥着组件作用域。现在最后一个 PDF 页签关掉时把槽位清空。同轮查清:扫描版 PDF 关后留下的内存是调试通道(内核替调试器留响应体)与浏览器可丢弃图像缓存两件事,应用侧无可修,守卫改写为「六轮后不再涨」。实现=版本 0.8.45,spec-028 N4;守卫 pdf-suite `pdf_close_release_dom_roots` / `pdf_close_release_scan_bounded` | 同上 |
| 2026-12-19 | §164(技术性,不改需求语义) | **主窗口创建时不聚焦**(`"focus": false`),隐藏启动下「唤起已有窗口」的回调直接返回:自动化测试实例此前启动 0.5 秒后其不可见窗口即成为前台窗口,owner 的编辑器失焦。正常启动靠显示窗口那一步照常获得焦点。实现=版本 0.8.45,spec-028 N5;守卫 phase3 / pdf-suite `test_instances_never_foreground` | 同上 |
| 2026-12-20 | §164/§165(测试口径,不改需求语义) | 基准 A 档两条:①旧的启动计时口径(把脚本自己的启动前准备也算进去)退役为只记录,闸只留「从进程启动到界面就绪 ≤ 2 秒」(机器忙时旧口径多出 1.75 秒,500 毫秒的启动被记成 2252 毫秒);②「空闲 CPU」闸在 0.8.45 测试构建上复跑通过(屏外可见 0.14 / 0.06 CPU·秒/60 秒)——此前没过是测试实例抢到前台后被通义输入法当成焦点窗口来读(spec-028 N2 / N5),程序侧无可改 | 同上 |

| 2026-12-21 | §91–§96(缺陷修复)+§208(新增) | **PDF 一打开就完整显示、扫描件不再是白纸(0.8.46,spec-029)**:此前①任何 PDF 打开先空白、拖滚动条后才出内容(打开瞬间渲染被连着触发几次,被取消的绘制在收尾时清掉后继画布,自 0.7.8 起);②JBIG2 / JPEG2000 编码的扫描页整页全白(引擎的两个解码组件没带、没指路,自立项起);③非内嵌中日韩字体丢字(字符表同理)。修=渲染调度「一页一次只认一个绘制」+ 构建时带解码组件与字符表(程序本体 +1.08 MB);顺带修掉「关页签时屏幕上的画布没有当场清零」(0.8.44 那处清理实际空转)。守卫改成读画布像素、全程不滚动;8 条新守卫先红后绿 | owner 2026-12-21 报障三条(带截图)「这个 PDF 阅读功能有问题:1. 这个文件下面内容全是空白。2. 不管是什么 PDF 文件,一开始显示的都是空白,只有在拖动阅读器窗口的滑块向下滑动,才会显示内容。3. 上面提到的这个文件,即使这样操作也不显示任何内容。」→ 方案落纸面 → 回「开工」(六件选择题全取默认) |

# 198. Open Recent —— 最近打开的文件夹(2026-10-11 增量需求,spec-010)

## a. 记录规则(MRU 列表)

- 每次成功打开一个文件夹为项目(选框 / 最近列表任一入口,含"已打开→切换"分支),该文件夹
  记入列表**最前**;同一文件夹只挪位不重复;**上限 10 条**,满了挤掉最旧。
- 文件夹身份 = 解析后的规范路径(与 §14 项目去重同一真值),大小写/尾斜杠差异记作同一条。
- **从项目栏移除项目不影响本列表**(V1.5 §15 移除只解除挂载);**会话恢复(启动回放已开
  项目)不记录**——只有用户主动打开动作进入 MRU 排序。
- 列表随 AppState 持久化(可选字段 `recentFolders`,旧状态文件缺省自愈为空)。

## b. 入口与交互

- **项目栏 + 号**:列表非空时,点 + 弹出菜单而非直接开选框——`Browse for Folder…` 永远
  第一项(保持原肌肉记忆),其下 `Open Recent` 列表(每行=文件夹名+所在路径淡色,悬停出 ✕
  删单条),底部 `Clear Recent` 清空;Esc/点外关闭;视口钳制同右键菜单。**列表为空(首用)
  时 + 行为不变,直接打开文件夹选择框。**
- **空白页(§151)**:一个项目都没有且列表非空时,Open Folder 按钮下方显示同一份列表
  (只读,点击=打开;不做管理操作,管理只住 + 菜单一处)。
- 点击列表条目 = 打开该项目;已打开的 → 切到其页签(与 §14 重复添加一致)。
- 文件夹已删/已挪的条目**置灰**仍可点,点击给既有 "Cannot open folder" 错误提示;置灰判定
  =菜单打开时查一次存在性,不做常驻监听(§6 内存最小化)。

# 199. 界面语言切换 —— English / 简体中文(2026-10-26 增量需求,spec-016)

- Settings 面板新增 Language 选项:English(默认)/ 简体中文;切换**即时生效**(不重启)并随状态文件持久化。
- 翻译范围:全部界面文字(侧栏/右键菜单/设置/查看器工具栏/弹窗/提示/欢迎页/托盘菜单/相对时间)。
  不翻:用户文件内容、软件名 "AI Project Viewer"、Git/VS Code 等产品名、诊断导出报告。
- 后端报错文案:展示期按已知文案映射翻译(未知串原样透传);映射表带源码锚点守卫防漂移。
- 安装包:两语言同一安装包,装机后在设置里自选;重打离线大包随本需求发布。

# 200. 按路径定位 —— 粘贴路径,自动跳到那个项目/文件夹/文件(2026-10-31 增量需求,spec-017)

- 入口:侧栏头部「放大镜」按钮(owner 定图标语义:查询路径)+ **Ctrl+L**(地址栏肌肉记忆);
  弹出小对话框(输入框+定位按钮,Enter=定位,Esc=关)。
- 输入**绝对路径**(容错:剥首尾引号——「复制绝对路径」自带引号,贴自己复制的路径必须直接
  能用;正反斜杠均可;大小写不敏感;尾斜杠忽略):
  - 在已打开项目内 → 切到该项目页签+侧栏 Files,树展开祖先链并滚到目标行:
    **文件**=与树单击同一语义在右侧打开;**文件夹**=该行高亮并展开;**恰为项目根**=只切项目。
  - 不在任何已打开项目内 → 错误提示,不自动加项目(可见状态变更,留 owner 翻案)。
  - 盘上不存在 → 错误提示;藏在系统文件夹且未开「显示系统文件夹」→ 错误提示指路(不代开设置)。
- 输入**相对路径**(无盘符/非根起头):按当前激活项目解析。
- 走查逐层现查(单层列表,与树共享缓存),结果不持久化不缓存——零新增驻留(§6)。
- 配套修复:侧栏头部图标按钮垂直对齐(刷新钮 inline-block 基线空隙撑高按钮 3.5px 的历史
  潜伏问题,第三枚图标加入后显眼;几何量测定凶)。

# 203. 项目页签等宽与标签条滚动 —— 统一宽度、超长省略号、悬停显示完整名称(2026-12-05 增量需求,spec-025)

- 顶部**项目标签条**里每个标签等宽 **160px**(含右侧分隔线);"QuantTrading"这个长度的名字完整
  显示不被截断(owner 拍板 160px;更长的名字按下一行显示省略号)。
- 名字放不下时末尾显示省略号(…),标签不被撑宽;头像与 git 状态图标(●/✓)始终完整不被挤压;
  git 状态图标贴在标签右侧,没有状态图标的项目标签同样宽。
- 鼠标悬停任一项目标签:提示第一行=完整项目名(即使标签上被省略),第二行=项目文件夹完整路径。
- 标签总宽度超过窗口:所有标签等量变窄(保持等宽);窄到只剩头像与图标位(骨架下限)后整条
  横向滚动;窗口够宽时回到 160。"+"与 Update 按钮不随标签被挤压(条整体滚动时二者随条滚出
  视野——已知限制,owner 用到那么多项目时再议)。
- **文件页签行外观与行为不变**(不等宽、长名省略号、悬停显示路径)。
- 两条标签条(项目条/文件条)都不再显示横向滚动条;标签超出可显示范围时,鼠标在条上滚动滚轮
  即可左右滚动查看(滚轮向下=向右);条没有可滚动内容或已滚到头时,滚轮不被拦截。
- 不新增设置项、不新增快捷键(滚轮是鼠标操作);零新增常驻内存(随元素生灭的滚轮监听,无状态);
  拖拽换位、右键菜单、"+"菜单、Update 按钮行为不变;Rust 零改动。
- 配套修复:**未激活过的项目页签启动后不显示 git 状态图标**——每个项目第一次 git 取数被状态对象
  的身份核对丢弃,只有激活项目靠切入时的二次取数恢复;现启动即到。
- 实现=版本 0.8.37,spec-025。

# 204. 快捷方式 Run —— 点 .lnk 能像点 exe 一样启动(2026-12-17 增量需求,spec-027)

- `.lnk`(Windows 快捷方式)左键 → 与 §122 EXE 同一张信息卡:名称 / 类型「Windows Shortcut」/ Size / Modified /
  Path / 「This file cannot be previewed.」,按钮 **Run** 与 **Show in File Explorer**;不出现「Open with Default App」。
- Run(卡上按钮与右键菜单是同一条路)走 §128 项目信任闸:已信任直接启动;未信任先弹「信任并运行」。启动=把
  快捷方式本身交给系统解析(目标、参数、起始位置均取自快捷方式,目标可在项目目录之外),等于资源管理器双击;
  不解析目标、不经 `cmd /c`。
- 右键菜单与 §139 EXE 相同:Open / Run / Show in File Explorer / Copy Absolute Path / Copy Relative Path / Properties。
- 更新前已打开、被记成「二进制文件」的 .lnk 页签,重启后自动变为上述信息卡(其它类型的既有判定不变)。
- 快捷方式文件在启动前消失 → 既有「Failed to launch」对话框说明原因;目标损坏/丢失按系统行为(Windows 自己的
  「快捷方式有问题」对话框)。
- 树里单击 .lnk 绝不直接启动(单击含义唯一);其它文件类型(.exe / 脚本 / .msi / .url / 二进制文件)行为不变;
  「Open with Default App」通道对 .lnk 仍禁用。
- 不新增设置项、不新增快捷键;零新增常驻内存。实现=版本 0.8.39,spec-027。

# 205. 重启后的信息卡与启动提示 —— 恢复出来的卡片字段齐全、不再误报「已更新」(2026-12-17 缺陷修复,0.8.40,spec-027 增量)

- 重启后,更新前打开着的二进制文件 / 超过 20 MB 的文件页签,卡片与打开时相同:各自的说明文案(「Binary file — not shown as text.」/
  「File is larger than 20 MB and will not be opened in the viewer.」)+ 真实的文件大小;不再退化成通用的「Cannot display this file.」。
- exe / Windows 快捷方式 / 视频音频信息卡重启后有 Size / Modified 两行,与打开时相同。
- 重启后不出现「✓ ××× updated」提示——当前页签是上述任一信息卡时也一样。文件在磁盘上真的变了(大小或修改时间)才提示,且卡片上的
  数字随之更新;二进制 / 超大文件卡的大小此后同样跟随文件变化(此前打开后不再刷新)。
- 顶栏 Update 按钮不再贴着窗口右缘:右侧留 12px(与首个项目页签的左留白相同);标签多到溢出、滚到头时同样保留。按钮本身的行为
  (置灰 / 点亮 / 更新)不变。
- 不新增设置项、不新增快捷键;零新增常驻内存——每次切回项目、窗口重新获得焦点时,对这类页签各做一次不读内容的文件属性查询
  (exe / 媒体卡自 0.8.15 起已如此,现在覆盖全部信息卡)。实现=版本 0.8.40。

# 206. 信息卡与待办清单的三处小修 —— 按钮两行折匀、顶层复选框列齐平、文件大小显示统一(2026-12-17 打磨,0.8.41,挂账清仓批 spec-028 B1–B3)
- 二进制文件 / 超过 20 MB 的文件卡片上,主按钮「Open with Default App」在窗口放不下一行时折成两行长短相近(「Open with」/「Default App」),不再是
  「Open with Default」/「App」。按钮文字不变;放得下的文字(包括中文的「用默认应用打开」)仍是一行。
- Markdown 待办清单里,顶层每一行复选框的左缘与标题、段落正文的左缘齐平(此前偏右约 3px)。嵌套清单、折行后的悬挂对齐、已勾选项整行变淡等既有版式不变。
- 二进制 / 超大文件 / exe 与快捷方式 / 视频音频四类信息卡的文件大小用同一规则显示:1 MB 以下显示 KB(一位小数),1 MB 起显示 MB。
  此前二进制与超大卡只显示 MB,几 KB 的文件显示「0.0 MB」。右键属性弹窗的显示规则不变(它还要显示 GB / TB)。
- 无新设置项、无新快捷键、无新词条;Rust 零改动;零新增常驻内存。实现=版本 0.8.41。

# 207. Git 对比视图的行内高亮 —— 一行里真正变动的字有底色(2026-12-18,0.8.42,挂账清仓批 spec-028 D1)
- 并排对比视图里被修改的行:整格仍铺原来的浅底色(表示"这一行变了"),其中真正变动的那一段文字再盖一层更深的底色——
  旧的一侧偏红、新的一侧偏绿;一行里没变的字保持浅底色。从提交详情里点开的文件对比同样生效。
- 做法是去掉公共的前缀和后缀、给中间一段加底色,不是逐字符比较。因此:一行里有两处改动时,深色连成一段,中间没变的字也在
  深色里;给一个表达式包一层条件这类改法,新的一侧会整段盖住,旧的一侧没有深色。这是有意的取舍(逐字符比较在很长的行上
  代价太高,会卡住界面);如果用起来觉得太粗,再议。
- 没改动的行、纯新增 / 纯删除行的另一侧没有深色;差异过大而走"无法显示"的文件照旧不渲染任何行。
- 特大的对比不受明显影响:一个九千九百行逐行都改了的文件(差一点就到「无法显示」的界线),点开约两秒,其中本功能带来的不到一秒。这种特大对比关掉后,它占的内存要过 10–30 秒才归还(浏览器按自己的时机回收;2026-12-18 实测三轮一致,不泄漏;owner 2026-12-18 定:到此为止,不做额外处理)。
- 无新设置项、无新快捷键、无新词条;Rust 零改动;零新增常驻内存。实现=版本 0.8.42。

# 208. PDF 打开即完整显示与扫描件解码 —— 一打开就有内容、扫描的页面不再是白纸(2026-12-21 缺陷修复,0.8.46,spec-029)
- 打开任何 PDF(从文件树新开 / 切回已开的 PDF 页签 / 重启后恢复),可见范围内的页面直接显示内容,不再出现
  「先空白、拖一下滚动条才出来」。原因在渲染调度:打开的头十几毫秒里渲染会被连着触发几次,后一次取消前一次
  还没画完的,被取消的那个在收尾时把后继的画布也清掉了,之后没有任何东西再触发。现在同一页、同一缩放正在画的,
  重复触发直接跳过;被取代的只收拾自己的东西。
- 用 JBIG2 或 JPEG2000 编码的扫描 PDF(常见于论文、书籍的扫描版),页面显示扫描的图像,不再整页全白。
  查看器引擎解码这两种编码要用随包的两个解码组件;组件不在 PDF 文件里,要应用自己随包带上并告诉引擎放在哪,
  此前一直没带。现在构建时自动带上(两个组件约 350 KB)。
- 字体没有内嵌的中文 / 日文 / 韩文 PDF,文字完整显示、不丢字(同理:字符对照表约 1.5 MB,现在随包带上)。
- 缩放、翻页、窗口大小变化之后,每一页最终仍只有一张画布;关掉 PDF 页签后内存照旧释放。顺带修掉一处:
  关页签那一刻,屏幕上页面的画布位图此前要等到浏览器下一次垃圾回收才归还(0.8.44 那次修复的清理实际没走到),
  现在关的当下就还。
- 有意不带的两样:引擎的标准字体(约 820 KB,只影响极少数 PDF 里符号的形状,走系统字体)、色彩管理
  (会改变所有 PDF 的取色路径)。程序本体增大约 1.08 MB(两个解码组件与字符表原始 1.54 MB,压缩后打进程序);无新设置项、无新快捷键、无新词条;Rust 零改动;
  无新增常驻内存。打开一份大图扫描件时,打开期间的内存比以前高——因为页面现在真的被解码并画出来了
  (此前是白纸;数字见 testing.md 0.8.46 条)。实现=版本 0.8.46。
