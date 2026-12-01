import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZIP_STORED, ZipFile


SCRIPT = Path(__file__).with_name("build_epubs.py")
OPF = "{http://www.idpf.org/2007/opf}"
DC = "{http://purl.org/dc/elements/1.1/}"
XHTML = "{http://www.w3.org/1999/xhtml}"


class EpubBuilderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name) / "新 小说"
        self.project.mkdir()

    def write(self, name, content):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def chapter(self, name, english, chinese):
        self.write(f"sources/chapters/{name}.md", f"# {english}\n\nOriginal English line.\n")
        self.write(f"translations/{name}/translation.md", f"# {chinese}\n\n中文段落。\n")

    def run_builder(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--project-root", str(self.project), *args],
            cwd=self.project.parent,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_default_layout_builds_both_editions_in_natural_order(self):
        self.chapter("chapter-10", "Ten", "第十章")
        self.chapter("chapter-2", "Two", "第二章")
        self.chapter("epilogue", "Last", "尾声")
        self.chapter("intro", "First", "序章")
        result = self.run_builder()
        self.assertEqual(0, result.returncode, result.stderr)
        for suffix, languages in [("纯中文版", ["zh-CN"]), ("英中双语对照版", ["zh-CN", "en"])]:
            with ZipFile(self.project / f"新 小说 - {suffix}.epub") as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(("mimetype", ZIP_STORED), (archive.infolist()[0].filename, archive.infolist()[0].compress_type))
                self.assertNotIn("EPUB/cover.xhtml", archive.namelist())
                opf = ET.fromstring(archive.read("EPUB/content.opf"))
                self.assertEqual(languages, [item.text for item in opf.iter(f"{DC}language")])
                self.assertEqual(
                    ["titlepage", "toc", "chapter-0001", "chapter-0002", "chapter-0003", "chapter-0004"],
                    [item.get("idref") for item in opf.iter(f"{OPF}itemref")],
                )
                nav = ET.fromstring(archive.read("EPUB/nav.xhtml"))
                links = list(nav.iter(f"{XHTML}a"))
                self.assertEqual(["序章", "第二章", "第十章", "尾声"], [link.text for link in links[2:6]])
                for link in links:
                    self.assertIn(f'EPUB/{link.get("href")}', archive.namelist())
                content = archive.read("EPUB/chapter-0002.xhtml").decode("utf-8")
                toc = archive.read("EPUB/toc.xhtml").decode("utf-8")
                self.assertIn("中文段落。", content)
                self.assertEqual("en" in languages, "Original English line." in content)
                self.assertEqual("en" in languages, ">Two</span>" in toc)

    def test_manifest_controls_order_metadata_and_output_directory(self):
        self.write("units/a/en.md", "# A\n")
        self.write("units/a/zh.md", "# 本文\n")
        self.write("units/z/en.md", "# Z\n")
        self.write("units/z/zh.md", "# 序言\n")
        config = {
            "title": "配置书名",
            "author": "A & B",
            "translator": "乙",
            "original_title": "Z < A",
            "chapters": [
                {"source": "units/z/en.md", "translation": "units/z/zh.md"},
                {"source": "units/a/en.md", "translation": "units/a/zh.md"},
            ],
        }
        self.write("epub.json", json.dumps(config, ensure_ascii=False))
        result = self.run_builder("--title", "新版：试刊", "--output-dir", "电子书")
        self.assertEqual(0, result.returncode, result.stderr)
        with ZipFile(self.project / "电子书/新版：试刊 - 英中双语对照版.epub") as archive:
            opf = ET.fromstring(archive.read("EPUB/content.opf"))
            self.assertEqual("A & B", opf.find(f".//{DC}creator").text)
            self.assertEqual("乙", opf.find(f".//{DC}contributor").text)
            self.assertIn("新版：试刊", opf.find(f".//{DC}title").text)
            titlepage = archive.read("EPUB/titlepage.xhtml").decode("utf-8")
            self.assertIn("Z &lt; A", titlepage)
            self.assertIn("序言", archive.read("EPUB/chapter-0001.xhtml").decode("utf-8"))

    def test_misalignment_reports_line_and_preserves_previous_editions(self):
        self.chapter("chapter-1", "One", "第一章")
        result = self.run_builder()
        self.assertEqual(0, result.returncode, result.stderr)
        old = {file: file.read_bytes() for file in self.project.glob("*.epub")}
        self.write("translations/chapter-1/translation.md", "# 第一章\n中文段落。\n\n")
        result = self.run_builder()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("line 2", result.stderr)
        self.assertEqual(old, {file: file.read_bytes() for file in self.project.glob("*.epub")})


if __name__ == "__main__":
    unittest.main()
