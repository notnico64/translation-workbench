# 出版级双格式自适应 EPUB 制作规范 (Responsive Dual-EPUB Production)

## 1. 双格式标准规格
用户要求双版本时，将两部互补的 EPUB 电子书写入项目指定的输出目录：
1. **纯中文典藏版 (`[书名] - 纯中文版.epub`)**：标准中文出版物体验，正文首行缩进 2em，沉浸式阅读。
2. **英中双语对照版 (`[书名] - 英中双语对照版.epub`)**：依托 1:1 严格行级映射，每个自然段成对交替展示（`.para-pair`），英文低调辅助、中文清晰醒目，左侧附有指示标线。

---

## 生成 EPUB

从技能目录运行生成器，并传入小说项目的路径。默认在项目根目录写出 `[书名] - 纯中文版.epub` 和 `[书名] - 英中双语对照版.epub`。

```powershell
python scripts/build_epubs.py --project-root "C:/Novels/我的小说" --title "我的小说"
```

`--title` 可覆盖书名，`--output-dir` 可指定输出目录。相对输出路径以项目根目录为基准。

### 默认章节布局

`sources/chapters/<章节名>.md` 配对 `translations/<章节名>/translation.md`。脚本将序章放在正文前，尾声和后记放在正文后，其余章节按文件名自然排序（第 2 章先于第 10 章）。原文和译文使用 UTF-8 Markdown，并按行对应，包含同位置的空行、标题和场景分隔线。若首行有 `#` 标题，两份文件都要提供。生成器会报告缺失文件或首个错位的行。

### 自定义书籍信息和章节顺序

在项目根目录添加可选的 `epub.json`。书名依次取 `--title`、`title` 或项目目录名。其余书籍信息可以省略。省略 `chapters` 时采用默认布局；提供时按列表顺序读取配对路径。

```json
{
  "title": "我的小说",
  "original_title": "My Novel",
  "author": "原作者",
  "translator": "译者",
  "description": "中文简介",
  "chapters": [
    {"source": "第01章/source.md", "translation": "第01章/译文.md"},
    {"source": "第02章/source.md", "translation": "第02章/译文.md"}
  ]
}
```

可为两个版本分别提供 `assets/cover_zh.jpg` 和 `assets/cover_bilingual.jpg`。缺少封面的版本仍可生成。

## 2. 绝对自适应排版铁律 (Reflowable Invariants)
- **严禁固定布局 (No Fixed-Layout)**：元数据必须声明 `<meta property="rendition:layout">reflowable</meta>` 与 `rendition:orientation: auto`。
- **拒绝写死像素 (No Hardcoded px Widths)**：
  - 容器宽度一律采用 `max-width: 100%` 或百分比，字号采用 `rem`/`em`；
  - 严禁在正文使用固定宽度的双栏表格（在手机上会被压缩成难以阅读的细长条）；
  - 设置 `word-break: break-word`、`overflow-wrap: break-word` 与 `text-align: justify`。
- **深色模式与墨水屏高对比度适配**：
  - 通过 `@media (prefers-color-scheme: dark)` 自适应背景与字色；
  - 边框与强调线使用半透明色（`rgba(...)`），兼顾白底、黑底、羊皮纸底色阅读器。

---

## 3. 三重导航与高分辨率封面
- **高分辨率封面 (1600×2400)**：基于 Pillow 与 Noto 字体自动合成，包含主书名、英文字题、版本徽标、作者与译者署名。
- **三重目录体系**：
  - `EPUB/nav.xhtml`（EPUB 3 语义导航规范）；
  - `EPUB/toc.ncx`（EPUB 2 兼容老款设备）；
  - `EPUB/toc.xhtml`（正文流内可视化目录页，全章节超链接）。
