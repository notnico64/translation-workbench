#!/usr/bin/env python3
"""Build reflowable Chinese and English–Chinese EPUBs from paired chapter files."""

import argparse
import datetime
import html
import json
import re
import shutil
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path
from xml.etree import ElementTree

EDITIONS = {"zh": "纯中文版", "bilingual": "英中双语对照版"}
ENGLISH = 'lang="en" xml:lang="en"'
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?$")
SCENE_BREAK = re.compile(r"^(?:(?:-[ \t]*){3,}|(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$")


def read_config(project):
    path = project / "epub.json"
    if not path.exists():
        return {}
    try:
        config = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return config


def read_book(config, title, project):
    book = {}
    for key in ("title", "original_title", "author", "translator", "description"):
        value = config.get(key, "")
        if not isinstance(value, str):
            raise ValueError(f"epub.json: {key} must be a string")
        book[key] = value.strip()
    book["title"] = (title or "").strip() or book["title"] or project.name
    if not book["title"]:
        raise ValueError("Provide the book title with --title or epub.json")
    return book


def chapter_order(path):
    name = path.stem.casefold()
    group = 1
    if name in {"intro", "introduction", "prologue", "序", "序章", "楔子"}:
        group = 0
    elif name in {"epilogue", "afterword", "尾声", "后记"}:
        group = 2
    parts = re.split(r"([0-9]+)", name)
    natural = tuple(int(part) if i % 2 else part for i, part in enumerate(parts))
    return group, natural, path.name


def chapter_pairs(project, config):
    if "chapters" in config:
        chapters = config["chapters"]
        if not isinstance(chapters, list) or not chapters:
            raise ValueError("epub.json: chapters must be a non-empty array")
        for index, entry in enumerate(chapters, 1):
            if not isinstance(entry, dict):
                raise ValueError(f"epub.json: chapter {index} must be an object")
            paths = [entry.get("source"), entry.get("translation")]
            if any(not isinstance(path, str) or not path.strip() for path in paths):
                raise ValueError(f"epub.json: chapter {index} needs source and translation paths")
            source, translation = (project / Path(path) for path in paths)
            yield source, translation
        return

    sources = project / "sources" / "chapters"
    if not sources.is_dir():
        raise ValueError(f"No chapter directory at {sources}. Define chapters in epub.json for a different layout.")
    files = sorted(
        (path for path in sources.iterdir() if path.is_file() and path.suffix.casefold() == ".md"),
        key=chapter_order,
    )
    if not files:
        raise ValueError(f"No Markdown chapters found in {sources}")
    for source in files:
        yield source, project / "translations" / source.stem / "translation.md"


def read_chapter(source, translation, uid):
    if not source.is_file():
        raise ValueError(f"Source chapter not found: {source}")
    if not translation.is_file():
        raise ValueError(f"Translation not found for {source.name}: {translation}")
    if source.samefile(translation):
        raise ValueError(f"Source and translation are the same file: {source}")

    source_lines = source.read_text(encoding="utf-8-sig").splitlines()
    translated_lines = translation.read_text(encoding="utf-8-sig").splitlines()
    label = f"{source.name} / {translation}"
    if len(source_lines) != len(translated_lines):
        raise ValueError(
            f"{label}: line count mismatch ({len(source_lines)} source, {len(translated_lines)} translated)"
        )
    if not any(line.strip() for line in source_lines):
        raise ValueError(f"{label}: empty chapter")

    titles = (source.stem, source.stem)
    elements = []
    first = True
    for line_no, (english, chinese) in enumerate(zip(source_lines, translated_lines), 1):
        english, chinese = english.strip(), chinese.strip()
        source_type, en_text = classify_line(english)
        target_type, zh_text = classify_line(chinese)
        if source_type != target_type:
            raise ValueError(
                f"{label}: line {line_no} has different structure ({source_type} / {target_type})"
            )
        if source_type == "blank":
            continue
        if first and source_type == "h1":
            titles = en_text, zh_text
        elif source_type == "para":
            elements.append(("para", format_inline_markdown(en_text), format_inline_markdown(zh_text)))
        else:
            elements.append((source_type, html.escape(en_text), html.escape(zh_text)))
        first = False
    return {"id": uid, "en_title": titles[0], "zh_title": titles[1], "elements": elements}


def classify_line(line):
    if not line:
        return "blank", ""
    if SCENE_BREAK.fullmatch(line):
        return "break", ""
    heading = HEADING.fullmatch(line)
    if heading:
        return f"h{len(heading[1])}", heading[2]
    return "para", line


def format_inline_markdown(text):
    text = html.escape(text)
    text = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    return re.sub(r"\x60(.+?)\x60", r"<code>\1</code>", text)



def get_base_css(edition):
    is_bilingual = (edition == 'bilingual')
    
    css = """@charset "utf-8";

/* ==========================================================================
   全设备屏幕自适应流式排版 (Reflowable Adaptive Typography)
   ========================================================================== */

html {
  font-size: 100%;
  -webkit-text-size-adjust: 100%;
  text-size-adjust: 100%;
  box-sizing: border-box;
}

*, *:before, *:after {
  box-sizing: inherit;
}

body {
  margin: 0;
  padding: 3% 5%;
  font-family: -apple-system, system-ui, "PingFang SC", "Hiragino Sans GB", "Noto Serif CJK SC", "Source Han Serif SC", "Songti SC", serif;
  font-size: 1rem;
  line-height: 1.85;
  color: #1f2937;
  background-color: transparent;
  word-break: break-word;
  overflow-wrap: break-word;
  line-break: strict;
  text-align: justify;
}

/* 封面自适应展示 */
body.cover-body {
  margin: 0;
  padding: 0;
  text-align: center;
}

.cover-container {
  width: 100%;
  height: 100%;
  margin: 0 auto;
  text-align: center;
}

.cover-img {
  max-width: 100%;
  max-height: 100vh;
  width: auto;
  height: auto;
  display: block;
  margin: 0 auto;
  object-fit: contain;
}

/* 标题体系 */
h1.chapter-title {
  font-size: 1.55em;
  font-weight: 700;
  text-align: center;
  margin: 1.4em 0 1.2em 0;
  line-height: 1.45;
  color: #111827;
  padding-bottom: 0.5em;
  border-bottom: 2px solid rgba(139, 92, 246, 0.35);
}

h1.chapter-title .en-sub {
  display: block;
  font-size: 0.65em;
  font-weight: 400;
  font-family: "Georgia", serif;
  color: #6b7280;
  margin-top: 0.4em;
  letter-spacing: 0.02em;
}

/* 视角徽标 (POV Badges) */
.pov-wrapper {
  text-align: center;
  margin: 2.2em 0 1.5em 0;
}

.pov-badge {
  display: inline-block;
  font-size: 0.95em;
  font-weight: 600;
  padding: 0.3em 1.2em;
  background: rgba(139, 92, 246, 0.08);
  color: #6d28d9;
  border: 1px solid rgba(139, 92, 246, 0.28);
  border-radius: 9999px;
  letter-spacing: 0.05em;
}

.pov-badge .en-pov {
  font-size: 0.85em;
  font-weight: normal;
  color: #8b5cf6;
  margin-left: 0.5em;
}

h3.section-h3 {
  font-size: 1.15em;
  font-weight: 600;
  margin: 1.5em 0 0.8em 0;
  color: #374151;
}

/* 场景转场分隔符 */
hr.scene-break {
  border: none;
  text-align: center;
  margin: 2.5em auto;
  height: 1.5em;
  clear: both;
}

hr.scene-break::before {
  content: "◆   ◆   ◆";
  font-size: 0.85em;
  color: #9ca3af;
  letter-spacing: 0.8em;
}
"""

    if not is_bilingual:
        css += """
/* 纯中文正文排版 */
p.zh-p {
  margin: 0 0 0.85em 0;
  text-indent: 2em;
  line-height: 1.85;
}
"""
    else:
        css += """
/* 英中双语对照成对排版 (Responsive Parallel Blocks) */
.para-pair {
  margin: 0 0 1.25em 0;
  padding-left: 0.85em;
  border-left: 3px solid rgba(139, 92, 246, 0.28);
}

.para-pair p.en {
  font-family: -apple-system, system-ui, "Georgia", serif;
  font-size: 0.9em;
  line-height: 1.55;
  color: #4b5563;
  margin: 0 0 0.35em 0;
  text-indent: 0;
}

.para-pair p.zh {
  font-family: inherit;
  font-size: 1.02em;
  line-height: 1.85;
  color: #111827;
  margin: 0;
  text-indent: 0;
}
"""

    css += """
/* 扉页与版权样式 */
.titlepage-container {
  padding: 6% 3%;
  text-align: center;
}

.book-title-main {
  font-size: 2.2em;
  font-weight: 700;
  color: #111827;
  margin-bottom: 0.2em;
  line-height: 1.3;
}

.book-title-sub {
  font-size: 1.1em;
  font-family: "Georgia", serif;
  color: #6b7280;
  margin-bottom: 1.6em;
}

.badge-edition {
  display: inline-block;
  padding: 0.35em 1.2em;
  font-size: 0.9em;
  font-weight: 600;
  background: #f3e8ff;
  color: #7e22ce;
  border: 1px solid #d8b4fe;
  border-radius: 9999px;
  margin-bottom: 2em;
}

.meta-block {
  margin: 2em auto;
  max-width: 90%;
  font-size: 0.95em;
  line-height: 2.1;
  color: #4b5563;
  border-top: 1px solid #e5e7eb;
  border-bottom: 1px solid #e5e7eb;
  padding: 1.4em 0;
}

.synopsis-box {
  margin: 2em auto;
  max-width: 90%;
  padding: 1.2em 1.5em;
  background: #f9fafb;
  border-left: 4px solid #8b5cf6;
  border-radius: 4px;
  text-align: justify;
  font-size: 0.95em;
  line-height: 1.85;
}

/* 书内可视化目录 */
.toc-container {
  padding: 4% 2%;
}

.toc-list {
  list-style: none;
  padding: 0;
  margin: 1.5em 0;
}

.toc-item {
  margin: 0.5em 0;
  padding: 0.5em 0;
  border-bottom: 1px dashed #e5e7eb;
}

.toc-item a {
  text-decoration: none;
  color: #1f2937;
  display: block;
}

.toc-item a:hover {
  color: #7c3aed;
}

.toc-zh {
  font-size: 1.05em;
  font-weight: 500;
  display: block;
}

.toc-en {
  font-size: 0.82em;
  color: #6b7280;
  font-family: "Georgia", serif;
  display: block;
  margin-top: 0.15em;
}

/* 深色模式 / 夜间模式 / 墨水屏高对比度支持 */
@media (prefers-color-scheme: dark) {
  body {
    background-color: #121214;
    color: #e4e4e7;
  }
  h1.chapter-title {
    color: #f4f4f5;
    border-bottom-color: rgba(167, 139, 250, 0.35);
  }
  h1.chapter-title .en-sub {
    color: #9ca3af;
  }
  .pov-badge {
    background: rgba(139, 92, 246, 0.2);
    color: #c4b5fd;
    border-color: rgba(139, 92, 246, 0.4);
  }
  .pov-badge .en-pov {
    color: #ddd6fe;
  }
  hr.scene-break::before {
    color: #4b5563;
  }
  .book-title-main { color: #f4f4f5; }
  .book-title-sub { color: #9ca3af; }
  .badge-edition { background: #3b0764; color: #d8b4fe; border-color: #7e22ce; }
  .meta-block { color: #9ca3af; border-color: #27272a; }
  .synopsis-box { background: #18181b; border-color: #a78bfa; color: #d4d4d8; }
  .toc-item { border-color: #27272a; }
  .toc-item a { color: #e4e4e7; }
  .toc-item a:hover { color: #c4b5fd; }
  .toc-en { color: #9ca3af; }
  
  .para-pair {
    border-left-color: rgba(167, 139, 250, 0.4);
  }
  .para-pair p.en {
    color: #9ca3af;
  }
  .para-pair p.zh {
    color: #f4f4f5;
  }
}
"""
    return css


def encase_page(title, body_class, body):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="zh-CN" xml:lang="zh-CN">
<head>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="css/style.css"/>
</head>
<body class="{body_class}">
{body}
</body>
</html>'''


def render_chapter_xhtml(chapter, edition):
    bilingual = edition == "bilingual"
    title = html.escape(chapter["zh_title"])
    if bilingual:
        original = html.escape(chapter["en_title"])
        title += f'<span class="en-sub" {ENGLISH}>{original}</span>'

    lines = ['  <div class="chapter-content">', f'    <h1 class="chapter-title">{title}</h1>']
    for kind, english, chinese in chapter["elements"]:
        if kind == "break":
            lines.append('    <hr class="scene-break"/>')
        elif kind == "h2":
            original = f'<span class="en-pov" {ENGLISH}>/ {english}</span>' if bilingual else ""
            lines.append(f'    <div class="pov-wrapper"><span class="pov-badge">{chinese}{original}</span></div>')
        elif kind == "para":
            if bilingual:
                lines.extend([
                    '    <div class="para-pair">',
                    f'      <p class="en" {ENGLISH}>{english}</p>',
                    f'      <p class="zh">{chinese}</p>',
                    '    </div>',
                ])
            else:
                lines.append(f'    <p class="zh-p">{chinese}</p>')
        else:
            original = f' <small {ENGLISH}>({english})</small>' if bilingual else ""
            lines.append(f'    <h3 class="section-h3">{chinese}{original}</h3>')
    lines.append("  </div>")
    return encase_page(chapter["zh_title"], "chapter-body", "\n".join(lines))


def render_cover_xhtml():
    return encase_page("封面", "cover-body", '''  <div class="cover-container">
    <img class="cover-img" src="images/cover.jpg" alt="封面"/>
  </div>''')


def render_titlepage_xhtml(edition, book):
    lines = [
        '  <div class="titlepage-container">',
        f'    <div class="badge-edition">{EDITIONS[edition]}</div>',
        f'    <div class="book-title-main">{html.escape(book["title"])}</div>',
    ]
    if edition == "bilingual" and book["original_title"]:
        lines.append(f'    <div class="book-title-sub" {ENGLISH}>{html.escape(book["original_title"])}</div>')
    credits = [(label, book[key]) for label, key in (("原著", "author"), ("翻译", "translator")) if book[key]]
    if credits:
        lines.append('    <div class="meta-block">')
        for label, value in credits:
            lines.append(f'      <div><strong>{label}：</strong>{html.escape(value)}</div>')
        lines.append('    </div>')
    if book["description"]:
        description = "<br/>".join(html.escape(line) for line in book["description"].splitlines())
        lines.append(f'    <div class="synopsis-box"><strong>内容简介</strong><br/>{description}</div>')
    lines.append("  </div>")
    return encase_page("扉页", "titlepage-body", "\n".join(lines))


def render_toc_xhtml(chapters, edition):
    lines = [
        '  <div class="toc-container">',
        '    <h1 class="chapter-title">目录</h1>',
        '    <ul class="toc-list">',
    ]
    for chapter in chapters:
        zh = html.escape(chapter["zh_title"])
        en = html.escape(chapter["en_title"])
        href = f'{chapter["id"]}.xhtml'
        titles = f'<span class="toc-zh">{zh}</span>'
        if edition == "bilingual":
            titles += f'<span class="toc-en" {ENGLISH}>{en}</span>'
        lines.append(f'      <li class="toc-item"><a href="{href}">{titles}</a></li>')
    lines.extend(["    </ul>", "  </div>"])
    return encase_page("目录", "toc-body", "\n".join(lines))


def navigation_entries(chapters):
    return [("titlepage", "扉页"), ("toc", "目录")] + [
        (chapter["id"], chapter["zh_title"]) for chapter in chapters
    ]


def render_nav_xhtml(chapters, has_cover):
    body = ['  <nav epub:type="toc" id="toc">', '    <h1>目录</h1>', '    <ol>']
    for page, title in navigation_entries(chapters):
        body.append(f'      <li><a href="{page}.xhtml">{html.escape(title)}</a></li>')
    body.extend([
        '    </ol>', '  </nav>',
        '  <nav epub:type="landmarks" id="landmarks" hidden="hidden">',
        '    <h2>书签</h2>', '    <ol>',
    ])
    if has_cover:
        body.append('      <li><a epub:type="cover" href="cover.xhtml">封面</a></li>')
    body.extend([
        '      <li><a epub:type="toc" href="toc.xhtml">目录</a></li>',
        f'      <li><a epub:type="bodymatter" href="{chapters[0]["id"]}.xhtml">正文</a></li>',
        '    </ol>', '  </nav>',
    ])
    return encase_page("目录导航", "navigation", "\n".join(body))


def edition_title(book, edition):
    return f'{book["title"]}（{EDITIONS[edition]}）'


def render_ncx(chapters, edition, book, book_uuid):
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="zh-CN">',
        '  <head>',
        f'    <meta name="dtb:uid" content="urn:uuid:{book_uuid}"/>',
        '    <meta name="dtb:depth" content="1"/>',
        '    <meta name="dtb:totalPageCount" content="0"/>',
        '    <meta name="dtb:maxPageNumber" content="0"/>',
        '  </head>',
        f'  <docTitle><text>{html.escape(edition_title(book, edition))}</text></docTitle>',
    ]
    if book["author"]:
        lines.append(f'  <docAuthor><text>{html.escape(book["author"])}</text></docAuthor>')
    lines.append("  <navMap>")
    for index, (page, title) in enumerate(navigation_entries(chapters), 1):
        lines.extend([
            f'    <navPoint id="navPoint-{index}" playOrder="{index}">',
            f'      <navLabel><text>{html.escape(title)}</text></navLabel>',
            f'      <content src="{page}.xhtml"/>',
            '    </navPoint>',
        ])
    lines.extend(["  </navMap>", "</ncx>"])
    return "\n".join(lines)


def render_opf(chapters, edition, book, book_uuid, has_cover):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="BookId" version="3.0" xml:lang="zh-CN">',
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">',
        f'    <dc:identifier id="BookId">urn:uuid:{book_uuid}</dc:identifier>',
        f'    <dc:title>{html.escape(edition_title(book, edition))}</dc:title>',
        '    <dc:language>zh-CN</dc:language>',
    ]
    if edition == "bilingual":
        lines.append('    <dc:language>en</dc:language>')
    if book["author"]:
        lines.append(f'    <dc:creator>{html.escape(book["author"])}</dc:creator>')
    if book["translator"]:
        lines.extend([
            f'    <dc:contributor id="translator">{html.escape(book["translator"])}</dc:contributor>',
            '    <meta refines="#translator" property="role" scheme="marc:relators">trl</meta>',
        ])
    if book["description"]:
        lines.append(f'    <dc:description>{html.escape(book["description"])}</dc:description>')
    lines.extend([
        f'    <meta property="dcterms:modified">{now}</meta>',
        '    <meta property="rendition:layout">reflowable</meta>',
        '    <meta property="rendition:orientation">auto</meta>',
        '    <meta property="rendition:spread">auto</meta>',
    ])
    if has_cover:
        lines.append('    <meta name="cover" content="cover-image"/>')
    lines.extend([
        '  </metadata>',
        '  <manifest>',
        '    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '    <item id="style" href="css/style.css" media-type="text/css"/>',
    ])
    if has_cover:
        lines.append('    <item id="cover-image" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>')
    spine = [page for page, _ in navigation_entries(chapters)]
    if has_cover:
        spine.insert(0, "cover")
    for page in spine:
        lines.append(f'    <item id="{page}" href="{page}.xhtml" media-type="application/xhtml+xml"/>')
    lines.extend(['  </manifest>', '  <spine toc="ncx">'])
    for page in spine:
        lines.append(f'    <itemref idref="{page}"/>')
    lines.extend(['  </spine>', '</package>'])
    return "\n".join(lines)


def build_epub(edition, chapters, book, cover, output):
    book_uuid = uuid.uuid4()
    has_cover = cover is not None
    container = '''<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="EPUB/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>'''
    pages = {
        "META-INF/container.xml": container,
        "EPUB/content.opf": render_opf(chapters, edition, book, book_uuid, has_cover),
        "EPUB/titlepage.xhtml": render_titlepage_xhtml(edition, book),
        "EPUB/toc.xhtml": render_toc_xhtml(chapters, edition),
        "EPUB/nav.xhtml": render_nav_xhtml(chapters, has_cover),
        "EPUB/toc.ncx": render_ncx(chapters, edition, book, book_uuid),
    }
    if has_cover:
        pages["EPUB/cover.xhtml"] = render_cover_xhtml()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        archive.writestr("EPUB/css/style.css", get_base_css(edition))
        if has_cover:
            archive.write(cover, "EPUB/images/cover.jpg", compress_type=zipfile.ZIP_STORED)
        for chapter in chapters:
            pages[f'EPUB/{chapter["id"]}.xhtml'] = render_chapter_xhtml(chapter, edition)
        for member, content in pages.items():
            try:
                ElementTree.fromstring(content)
            except ElementTree.ParseError as exc:
                raise ValueError(f"{edition} {member}: invalid XML ({exc})") from exc
            archive.writestr(member, content)


def build_project(project, output_dir, title):
    config = read_config(project)
    book = read_book(config, title, project)
    chapters = [
        read_chapter(source, translation, f"chapter-{index:04d}")
        for index, (source, translation) in enumerate(chapter_pairs(project, config), 1)
    ]
    filename_title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", book["title"]).rstrip(" .") or "novel"
    destinations = [output_dir / f"{filename_title} - {suffix}.epub" for suffix in EDITIONS.values()]
    output_dir.mkdir(parents=True, exist_ok=True)
    for path in destinations:
        if path.exists() and not path.is_file():
            raise ValueError(f"Output path is not a file: {path}")

    with tempfile.TemporaryDirectory(prefix=".epub-", dir=output_dir) as temporary:
        staging = Path(temporary)
        for edition, destination in zip(EDITIONS, destinations):
            cover = project / "assets" / f"cover_{edition}.jpg"
            build_epub(edition, chapters, book, cover if cover.is_file() else None, staging / destination.name)

        first, second = destinations
        backup = staging / "previous.epub"
        if first.is_file():
            shutil.copy2(first, backup)
        (staging / first.name).replace(first)
        try:
            (staging / second.name).replace(second)
        except OSError:
            if backup.exists():
                backup.replace(first)
            else:
                first.unlink()
            raise
    return destinations


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Build Chinese and bilingual English-Chinese EPUBs.")
    parser.add_argument("--project-root", required=True, type=Path, help="directory containing the novel project")
    parser.add_argument("--title", help="Chinese book title (overrides epub.json)")
    parser.add_argument("--output-dir", type=Path, help="destination, relative to the project root if not absolute")
    args = parser.parse_args()
    project = args.project_root.resolve()
    if not project.is_dir():
        parser.error(f"project directory not found: {project}")
    output_dir = project / args.output_dir if args.output_dir is not None else project
    try:
        destinations = build_project(project, output_dir, args.title)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"EPUB build failed: {exc}\n")
    for destination in destinations:
        print(f"Built {destination}")


if __name__ == "__main__":
    main()

