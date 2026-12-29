# MarginSync

把 MarginNote 3 / 4 / 5 本地数据库里的笔记本（书籍 + 思维导图）同步到 Obsidian。
输出风格参考 [obsidian-weread-plugin](https://github.com/zhaohongxuan/obsidian-weread-plugin)，让 MarginNote 笔记可以无缝融入 Obsidian 知识库。

License: [MIT](LICENSE)

## 两种用法

| 入口 | 适合场景 | 链接 |
| --- | --- | --- |
| **Python CLI**（功能最全） | 需要按"书"聚合、文件夹分组、图片提取等高级能力，或在 CI 中无人值守跑 | 见下方"快速开始" |
| **Obsidian 插件**（v0.3.0） | 在 Obsidian 内一键同步，支持 by-book / 文件夹分组 / 思维导图 | [`obsidian-plugin/`](obsidian-plugin/README.md) · [安装说明](obsidian-plugin/README.md#安装) |

两者数据库读取规则、Markdown 渲染规则共享同一份"事实标准"，所以混用同步同一个 vault 也不会冲突。

### Obsidian 插件快速上手

1. 从 [GitHub Releases](https://github.com/chenriwei/MarginSync/releases) 下载 `main.js` / `manifest.json` / `styles.css`，放到 vault 的 `.obsidian/plugins/marginsync/`
2. 启用插件，在设置里填写 MarginNote 数据库路径（**先关闭 MarginNote**）
3. 命令面板 → `MarginSync: 从 MarginNote 同步笔记`

详细说明与平台限制见 [`obsidian-plugin/README.md`](obsidian-plugin/README.md)。

## 快速开始（Python CLI）

```bash
# 交互式选择要导出的笔记本（支持多选，用逗号分隔）
python mn_export_tool.py

# === 按 Topic 导出 ===
python mn_export_tool.py --all            # 全部 Topic（书籍 + 思维导图）
python mn_export_tool.py --books-only     # 只导出书籍类 Topic
python mn_export_tool.py --mindmaps-only  # 只导出思维导图 Topic

# === 按"书"聚合导出（推荐用于"我只看 books"的场景）===
python mn_export_tool.py --by-book                    # 默认按 MarginNote 文件夹归类
python mn_export_tool.py --by-book --no-folder-grouping  # 平铺到 Books/ 下
python mn_export_tool.py --by-book --id e7e8cad8      # 仅导单本（按 ZBOOKMD5 前缀匹配）

# 按 ZTOPICID 单本导出
python mn_export_tool.py --id 9BD54707-EBB7-4C52-80AB-7576CD189B23

# 自定义输出目录、保留 AI 节点
python mn_export_tool.py --all --out ~/Obsidian/MyVault/MarginNote --keep-ai
```

工具会自动检测本地 MarginNote 3 / 4 / 5 的 SQLite 数据库；优先使用 5 和 4 共用的数据库。只有该文件不存在时才查找 3 的数据库。

`./run.sh` 和 `bash test.sh` 默认只按书聚合到 `Books/`。关联书籍的脑图摘录仍参与聚合，已有的 `MindMaps/` 文件不会更新或清理。需要同时导出独立脑图时加 `--with-mindmaps`。指定 `--id` 时只导出匹配的书籍。

### 三种导出模式怎么选

| 模式 | 一份 markdown 对应 | 适合场景 |
|---|---|---|
| 默认 / `--all` | 一个 Topic（笔记本） | 完整还原 MarginNote 中的笔记本结构 |
| `--books-only` | 一个 Book Topic | 只想拿原始划线 |
| `--mindmaps-only` | 一个 MindMap Topic | 只想拿精选 / 重组过的内容 |
| `--by-book` | 一本 PDF（跨所有 Topic 聚合） | **想"只看 books"就拿到一本书全部笔记** |

`--by-book` 模式会读取 `ZBOOKMD5`，把同一本 PDF 在所有 Topic（无论是 Book 还是 MindMap）中产生的笔记合并到一份 markdown 里，并：

- 选含层级笔记最多的 Topic 作为"主结构"，其它 Topic 上对同一段原文的额外批注会以可折叠 callout `[!quote]- 💬 来自《X》的批注` 注入到对应节点末尾；主结构里没有的笔记也参与章节匹配，无法定位的补充笔记按 Topic 追加到末尾；
- 用 `(ZBOOKMD5, ZSTARTPOS, normalized_excerpt)` 做跨 Topic 去重，仅在节点真的指向 PDF 同一段时才合并；
- frontmatter 里 `sourceTopics` 列出该书涉及的所有 Topic、`primaryTopic` 标识主结构来源；
- 自动跳过 MarginNote 从 PDF 大纲（outline）自动生成、用户没在上面挂任何笔记的占位节点（`ZTYPE=6` 仅有 title），避免把书的目录章节也当成笔记导出来。

### 只显示有笔记的章节

按书聚合时，`Books/` 下的笔记采用微信读书式章节分组。每条摘录只归到它所在的最近一级目录。同一节跨页只显示一次标题，无笔记的父级和兄弟章节省略。一级章用 `##`，二级节用 `###`，更深的目录最多用六级标题。可以直接在 Obsidian 大纲中导航。

- PDF 使用 macOS PDFKit 读取书签，按页码和同页纵坐标定位。只有页码时优先取该页首个目录项。
- EPUB 读取导航文档或 NCX，按阅读顺序、锚点和笔记所在的元素路径匹配。同一内容文件内无法细分时按文件起始章节归类。
- 原书未下载或没有可读目录时，尝试使用 MarginNote 保存的目录节点。没有可用目录则保留原来的笔记层级或按页导出，不从正文猜测章节。
- `MindMaps/` 仍按原始思维导图导出。CLI 使用同目录的 `book_chapters.py`，插件构建时会把该文件打包，运行时通过系统 Python 3 在本机解析。

### 输出格式：对齐 obsidian-weread-plugin

`--by-book` 模式的 Markdown 参考 [obsidian-weread-plugin](https://github.com/zhaohongxuan/obsidian-weread-plugin) 的导出风格，便于在同一个 vault 里和微信读书笔记并排阅读：

```markdown
---
doc_type: marginnote-highlights-reviews
bookMd5: "..."
title: "..."
author: "..."
noteCount: 19
reviewCount: 3            # 仅作 frontmatter 计数，不再单独渲染章节
imageCount: 0
sourceTopics: [...]
primaryTopic: "..."
lastNoteUpdate: "..."     # 取本书所有笔记的最大更新时间，用于增量同步
marginnote: "marginnote4app://notebook/<ZTOPICID>"   # 一键跳回 MarginNote
tags: [...]
source: "MarginNote 4"
---
### 2.1 小节标题

> 原文摘录文本  [p.1](marginnote4app://note/<ZNOTEID>)

> 下一段摘录  [p.2](url)

> [!note]+ 💭 我的批注
> 我写的批注内容
```

要点：

- frontmatter（顶部"笔记属性"面板）已包含书名、计数、来源、跳回链接等所有元信息，**不再额外渲染** `# 元数据 / > [!abstract] ...` callout，避免和 Obsidian 的属性面板视觉重复。
- 正文直接从章节或摘录开始，省去书名和高亮划线标题。每条原文是独立的引用段落 `> text  [p.X](url)`，紧跟其后的 `[!note]+ 💭 我的批注` callout 就地展示该笔记的批注内容，方便上下文阅读。
- 批注与划线去重：当批注内容和某条独立划线一字不差时，**保留划线、删批注**（"原文是基础，批注是附加"）。批注里若混有部分重复 + 部分独有的段落，则只把重复段落剥掉、保留独有部分。
- **`> [!quote]- 💬 来自《X》的批注`** callout 用于跨 Topic 在同一段原文上的额外批注（默认折叠）。

注：按 Topic / 思维导图模式的输出仍走"mindmap 树状层级 + list"的紧凑风格，因为 mindmap 的层级密度高，weread 的"段落式 quote"撑不开。

### 按 MarginNote 文件夹归类（默认开启）

`--by-book` 模式默认按 `ZBOOK.ZPATH` 解析出的文件夹（即你在 MarginNote 主页"我的书架"看到的目录层级）归类导出，子目录与 iCloud 容器中的实际目录一致。例如：

```
MarginNote_Exports/Books/
├── 《毛泽东选集》... .md           # iCloud 根目录的书直接平铺
├── AI/
│   └── harness engineering....md
├── AICode/
│   └── Claude Code从入门到精通....md
├── MNDocs/                       # MarginNote 的"默认书架"
│   ├── 流畅的 Python.md
│   └── WebClipper/               # 嵌套子目录也会保留
│       └── Reasoning best practices....md
└── 心理学/
    └── 改变：问题形成和解决的原则.md
```

图片相对路径会按 markdown 文件深度自动计算（根目录用 `../assets/`、一级子目录用 `../../assets/`、二级用 `../../../assets/`），保证在 Obsidian / VS Code / GitHub 中都能正常渲染。如果偏好平铺到 `Books/` 下，加 `--no-folder-grouping`。

### 增量同步（默认开启，保留 mtime/ctime）

为了不干扰 Obsidian 的"最近编辑"列表 / iCloud / Dropbox 的同步指示，导出走的是**内容感知的原地写入**：

- 每个 `.md` 在写盘前先把新生成的内容跟磁盘上旧文件做一次字节比对；
  - **完全相同 → 完全不动**（连 `open(..., 'w')` 都不调用，mtime / ctime / inode 全部保留）；
  - **有差异 → 覆写**（保留同一文件路径，只是字节内容更新）。
- frontmatter 里的"时间戳"字段已经改成只反映内容真实更新时间：
  - `lastNoteUpdate`：取本书 / 本笔记本所有节点的最大 `ZNOTE_DATE` / `ZHIGHLIGHT_DATE`；
  - **去掉了**每次都变的 `exported: <运行时刻>`，避免它让"内容比对"永远 fail。
- 收尾会做一次**孤儿清理**：本次未再生成、但 vault 里还有的旧 `.md`（包括带导出标记的旧版 `INDEX.md`）会被删掉，同步 MarginNote 端的删除 / 改名 / 移目录操作；变空的子目录也会被一并 `rmdir`。清理有三道保护：
  - **只清理本次导出范围对应的子目录**：`--by-book` / `--books-only` → `Books/`，`--mindmaps-only` → `MindMaps/`，`--all`（或 `--by-book --with-mindmaps`）→ 两者；
  - **只删在文件开头完整的属性块中带本工具标记**（`doc_type: "marginnote-…"`）的文件，你手写放进去的 md 不会被动；
  - **本次有任何一本导出失败就整体跳过清理**，避免把失败那本上次的文件当孤儿删掉。
- `assets/` 不清理 —— 图片以 `ZNOTEID` 命名稳定，孤儿图片不影响渲染。图片内容在 MarginNote 里被修改时会按字节比对后更新。
- 所有写入都是"临时文件 + rename"的原子写，中途中断不会留下半截文件。

可选开关：

- `--no-clean`：保留所有旧的 `.md` 文件（关闭孤儿清理），仅做内容增量更新。适合你在 vault 里手动整理过、不希望工具帮你删的场景。
- `--id <prefix>` 与交互式挑选：只导出了部分笔记本，自动跳过孤儿清理。
- `--with-mindmaps`：`--by-book` 模式下额外按 Topic 导出思维导图到 `MindMaps/`（含不绑定书的自由脑图）。

数据读取：数据库以 `mode=ro` 打开并在整轮导出中保持同一个读事务快照，能读到 MarginNote 尚未合并进主文件的 WAL 写入；只有在无法访问 `-shm` 时才退回 `immutable` 快照模式（此时会提示可能读不到最新笔记）。已删除笔记本残留的笔记不会被导出。

跑完后命令行会汇总成 `共 414 本书 —— ✏️ 实写 0，♻️ 未变化 414，🧹 清理孤儿 0 个`，可以一眼看出本次到底动了哪些文件。

## 输出目录结构

```
MarginNote_Exports/
├── Books/            # 书籍类笔记本（无 ZMINDLINKS）
│   ├── <根级书名>.md
│   └── <MarginNote 文件夹>/
│       └── <书名>.md
├── MindMaps/         # 思维导图（同一 Topic 内的子脑图一并包含在该文件中）
│   └── <思维导图>.md
└── assets/           # 所有引用到的图片，按 ZNOTEID 命名
    └── <ZNOTEID>.png
```

不再生成 `INDEX.md` —— Obsidian 自带的文件浏览器、Quick Switcher、search、dataview 等都能更灵活地检索导出内容，单独的索引文件维护成本高且会过时。如果你想自定义索引视图，可以在 vault 里建一个 dataview 查询，例如：

````markdown
```dataview
table file.folder as 目录, noteCount as 笔记数, imageCount as 图片数
from "MarginNote4/Books"
sort noteCount desc
```
````

## 数据源

MarginNote 5.0.4 沿用 4 的数据库目录和 `marginnote4app://` 跳转协议。脚本和插件通过系统或用户 Applications 目录中的 `MarginNote 5.app` 识别版本。两者共用以下路径。

```
~/Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0/MarginNotes.sqlite
```

如果提示无权读取，请在 macOS 的「系统设置 → 隐私与安全性」里检查实际运行工具的应用（终端、Codex 或 Obsidian）是否允许访问，授权后重启对应应用。

也可以退出 MarginNote 后复制数据库到可读目录，用 `--db` 指定副本。如果存在同名的 `-wal` 和图片附件目录，请一并复制。测试时使用独立的输出目录。

```bash
bash test.sh --db "$HOME/Downloads/MarginNotes.sqlite" --out ./MarginNote_Test --with-mindmaps
```

涉及的主要表：

- `ZTOPIC`：笔记本（书籍 / 思维导图），含标题、`ZMINDLINKS`、`ZBOOKLIST`、时间戳。
- `ZBOOKNOTE`：所有笔记节点（摘录、评论、图片、子节点链接、AI 节点等）。
- `ZBOOK`：书籍信息（`ZMD5LONG = ZBOOKNOTE.ZBOOKMD5`，反查书名 / 作者）。
- `ZMEDIA`：图片二进制（按 `ZMD5` 索引）。

## 提取规则

### 1. 笔记本筛选与分类

- 列出 `ZTOPIC` 中 `ZTITLE` 非空的全部笔记本，按 `ZLASTVISIT DESC` 排序（缺失时回退到 `ZDATE DESC`）。
- 类型判定：`ZMINDLINKS` 非空 → 思维导图（`MindMaps/`）；否则 → 书籍（`Books/`）。
- 通过 `ZTOPIC.ZBOOKLIST` 解析关联的书籍 SHA256 列表，再到 `ZBOOK.ZMD5LONG` 反查书名 / 作者，写入 frontmatter。

### 2. 笔记节点收集

从一个 Topic 出发：

1. 从 `ZTOPIC.ZMINDLINKS` 切分得到根节点 ID。
2. 同时通过 `ZBOOKNOTE.ZTOPICID` 补齐直接挂在 Topic 下的笔记。
3. 以根节点 + 直挂节点为种子，沿 `ZMINDLINKS` 递归收集子节点（每批最多 500，去重）。

每个节点读取：`ZNOTEID, ZNOTETITLE, ZHIGHLIGHT_TEXT, ZNOTES_TEXT, ZMINDLINKS, ZHIGHLIGHT_PIC, ZTYPE, ZSTARTPAGE, ZSTARTPOS, ZCHILDMAPNOTEID, ZHIGHLIGHT_DATE, ZNOTE_DATE, ZHIGHLIGHT_STYLE, ZBOOKMD5`。

### 3. 节点过滤

- **AI 上下文节点**：`ZTYPE = 9` 且 `ZNOTETITLE` 含 `{{文档上下文}}` / `{{MindMap Context}}` → 永远丢弃（这些只是用户向 AI 提问时附带的上下文）。
- **AI 回答节点**：`ZTYPE = 9` 但不是上下文 → 默认丢弃；通过 `--keep-ai` 保留时会在头部加 `🤖` 前缀。
- **空占位节点剪枝**：自下而上递归剪掉"只有标题、没有摘录 / 评论 / 图片 / 子图，且子树为空"的节点（典型如 mindmap 顶层的导航占位节点）。
- 其它情况按以下顺序保留：实质内容（摘录 / 评论 / 图片 / 子思维导图）、有效子节点、有标题。

### 4. 层级与排序

同级节点按以下三元组排序，模拟"在文档中从上到下、从左到右"阅读：

1. `ZSTARTPAGE` 升序。
2. `ZSTARTPOS` 中的 Y 坐标降序（Y 越大越靠上）。
3. `ZSTARTPOS` 中的 X 坐标升序（X 越小越靠左）。

### 5. 文本清洗

为了让 PDF 抽取后的文本在 Obsidian 中可读：

- **PDF 拆字空格**：当一行的"单字 token 比例 ≥ 50%"时认为是被空格逐字拆开的（"同 样 一 个 功 能"），重新拼接，仅保留两侧都是 ASCII 字母数字的空格。
- **CJK 部首字符替换**：`⺠ → 民`、`⻔ → 门`、`⻄ → 西` 等 PDF 提取常见的部首组件字符。
- **MarginNote 思维导图按钮语法**：移除 `$$button:文本:颜色$$`，避免污染 Obsidian。
- **零宽字符**：清理 `\u200b`、`\ufeff`。
- **行首 `#` 转义**：仅在真正命中 markdown 标题语法（`# ` 后跟空格）时转义，单纯的 `#tag` 不再误转义，可被 Obsidian 当成标签。

> 注意：故意 **不** 使用 NFKC 全字符规范化，避免把中文全角逗号、句号转成半角。

### 6. 节点 → Markdown 渲染

每个保留下来的节点根据层级 `level` 渲染为：

- L1 → `# 标题`，L2 → `## 标题`，L3 + → 列表项（每深一级缩进 2 空格）。
- 一个特殊优化：如果根节点全是无子树的扁平叶子（典型于书籍划线），则直接降级为列表，不再堆几十个标题。

冗余检测：`ZNOTETITLE` 与 `ZHIGHLIGHT_TEXT` 在去掉非字母数字后存在包含关系或 strip 后相等，则认为冗余，避免重复渲染。

不同内容的呈现方式：

- **标题**：用户在 MarginNote 写的 `ZNOTETITLE` 渲染为 H1/H2 或列表项的加粗文本。
- **摘录**：直接以普通 list item 文本呈现（不再 `> quote`）。这样大量纯摘录的章节在 Obsidian 中渲染密度紧凑，避免每行都触发 blockquote 的左竖条 + 内外边距导致页面整体被撑得很松散。原文身份的视觉区分由批注的 callout 卡片来承担，参见下条。
- **评论**：渲染为 callout `> [!note]+ 💭 我的批注`，自带卡片背景，能与上一行的"原文摘录"形成清晰对比。
- **卡片关联**：MarginNote "卡片关联跳转" 功能在 `ZNOTES_TEXT` 里写入的形如 `marginnote4app://note/<id>` 的链接，会被单独剥离出来渲染为 `[🔗 关联：<目标卡片标题/摘录前缀>](url)` 行，不再被错误地包成 `[!note]` callout 中的自指 URL。当目标卡片在本次导出范围内能找到 title/excerpt 时取用作 label，否则回退为 `[🔗 关联卡片]`。
- **图片**：写入 `assets/{ZNOTEID}.png`，并以 `![](../assets/{ZNOTEID}.png)` 引用（标准 Markdown，Obsidian / VS Code / GitHub 通吃；通过 `--image-width N` 可启用 Obsidian 私有的 `![|N](...)` 限宽写法）。
- **回链**：每个节点末尾加 `[p.X](marginnote4app://note/{ZNOTEID})`，没有页码时退化为 `[>>](url)`。纯 ASCII label 最大化兼容 Obsidian 的 URL handler。

### 7. 图片处理

`ZHIGHLIGHT_PIC` 可能是：

- **二进制 plist**：从 `$objects` 中找到键 `paint` 对应的 hash，再到 `ZMEDIA` 中按 `ZMD5 IN (...)` 批量取 `ZDATA`；若 `ZDATA` 仍是 plist 包装，再次解出第一个 `bytes` 即真实图片。
- **直接的图片字节**：以 `\x89PNG`（PNG）或 `\xff\xd8`（JPEG）开头时直接使用。

所有图片统一存放在 `assets/`，文件名为 `{ZNOTEID}.png`，Markdown 内以相对路径引用。

### 8. 子思维导图与文件命名

`ZCHILDMAPNOTEID` 指向的是**同一 Topic 内**的脑图根节点（`ZNOTEID`），不是另一个 Topic，因此子脑图的内容会随所在 Topic 一起导出，不再单独递归成文件。

- 文件名去掉 Obsidian wikilink 不友好的字符（`#`、`^`、`[`、`]`、`|`、`/` 等）及开头的 `.`，按 UTF-8 字节截断以免超出文件名长度上限。
- 同名时自动加 `(1)`、`(2)` 后缀，比较时不区分大小写（macOS 默认文件系统大小写不敏感）；导出顺序按创建时间 / md5 稳定排序，后缀不会随"最近访问"在同名笔记本之间漂移。
- `ZMINDLINKS` 出现多父或成环时，节点只挂在第一个父节点下，环会被拆开，不丢节点。

### 9. Tags / 分类

`tags` 字段不再写入 `MarginNote`/`Book`/`Mindmap` 这种没有区分性的来源 tag——`doc_type`/`type` 字段已经标了类别。tag 来源是：

1. **MarginNote 主页"我的书架"中给该书打的分类**（来自 `ZBOOKCONFIG.ZTAGLIST` 关联到 `ZBOOKTAG`）。
   - 分类是树状嵌套的，导出时还原成 `祖先/父/自己` 的形式。例如 `应用研发/分布式系统技术`、`系统与设计/方法论`。
   - Obsidian 会同时把该 tag 解析为 `#应用研发`、`#应用研发/分布式系统技术` 两层，索引时都能搜到。
   - 一本书可以归属多个分类，全部输出。
2. **用户自己在 `ZNOTES_TEXT` 里手写的 `#hashtag`**：仍然提取，按使用频率排序，每本书最多保留 30 个。

如果一本书既没分类、批注里也没 hashtag，frontmatter 里就直接没有 `tags` 字段。

### 10. Frontmatter

每个导出文件以 YAML frontmatter 起头，便于 Obsidian dataview / templater 检索：

```yaml
---
doc_type: "marginnote-export"
topicId: "..."
title: "..."
type: "book"            # 或 mindmap
books:                  # 关联书籍（来自 ZBOOK）
  - "..."
authors:                # 关联作者
  - "..."
noteCount: 12
imageCount: 5
created: "2024-05-13 10:52:48"
lastVisit: "2024-05-17 11:24:27"
marginnote: "marginnote4app://notebook/<ZTOPICID>"
tags:
  - "应用研发/分布式系统技术"   # 来自 MarginNote 主页书架打的分类（嵌套）
  - "..."                  # 用户在 ZNOTES_TEXT 中写的 #hashtag（最多 30 个）
source: "MarginNote 4"
---
```

思维导图在 frontmatter 后直接展示节点。笔记本名称、关联书籍、统计信息和跳回 MarginNote 的链接保留在顶部属性中。

## Books / MindMaps 重叠关系

开启 `--with-mindmaps` 时，`Books/` 会汇总多个 Topic 的笔记，`MindMaps/` 会单独还原每份脑图。因此同一条摘录可能在两处出现。

### 试用 Obsidian 块嵌入（Python 脚本）

```bash
bash test.sh --embed-mindmaps --out "./MarginNote_Exports/方案3试用"
```

在 Obsidian 中把上述输出目录作为独立仓库打开，进入 `MindMaps/` 的阅读视图。脑图通过 `![[Books/分类/书名#^mn-…]]` 显示原文，源文件只保留引用。书籍内的摘录、图片、批注分别使用稳定的块 ID。脑图保留分组标题、层级、关联链接和无法匹配的内容。

- 先按书籍、笔记 ID、内容类型和内容匹配。不同 ID 还必须同时满足书籍、页码、起始位置和原文一致。图片按实际导出字节匹配。
- 只引用本次成功导出的书籍。此选项需要同时全量导出书和脑图，不能搭配 `--id` 或 `--no-mindmaps`。
- 试用库请与正式库隔离。同一目录中切换回普通导出或使用插件覆盖 Books 会移除块 ID，旧引用可能失效。自动生成的 Markdown 会在同步时更新，请将自己的编辑保存在单独的笔记中。

## 已知边界情况

- 部分笔记本完全为空（只有 PDF 没有标注）会被跳过，不会生成空文件。
- MarginNote 内的链接节点（A 节点的 `ZMINDLINKS` 指向不在当前 Topic 范围内的节点 B）无法跨 Topic 跟随，但回链中保留了 `mn4://note/{ZNOTEID}` 的链接，仍可在 MarginNote 中跳转。
- PDF 字符空格清洗是启发式的，理论上可能误伤"刻意分行的英文短句"，目前阈值为 50% 单字 token，验证下来误伤率较低。
