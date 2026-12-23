import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from book_chapters import chapter_groups


class ChapterTests(unittest.TestCase):
    def test_pdf_nearest_level_and_reading_order(self):
        outline = [(2, -750, 1, "章"), (2, -600, 2, "节一"),
                   (2, -300, 2, "节二"), (5, -700, 1, "空章")]
        notes = [("a", 3, "50,400", "第三条"), ("a", 2, "50,200", "第二条"),
                 ("a", 2, "50,500", "第一条"), ("a", 1, None, "目录前")]
        with patch("book_chapters._pdf_outline", return_value=outline):
            self.assertEqual(chapter_groups({"a": "a.pdf"}, {}, notes), [
                (3, "节一", ["第一条"]), (3, "节二", ["第二条", "第三条"]),
            ])

    def test_no_source_and_merged_editions(self):
        markers = {"a": [(1, "0,0", "一"), (4, "0,0", "二")]}
        notes = [("a", 3, None, "A"), ("b", 3, None, "B")]
        self.assertEqual(chapter_groups({"a": None, "b": None}, markers, notes),
                         [(2, "一", ["A"])])

    def test_epub_anchors_in_one_spine_item(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "a.epub"
            with ZipFile(path, "w") as z:
                z.writestr("META-INF/container.xml", '<container><rootfile full-path="book.opf"/></container>')
                z.writestr("book.opf", '<package><manifest><item id="n" properties="nav" href="nav.xhtml"/>'
                           '<item id="a" href="a.xhtml"/></manifest><spine><itemref idref="a"/></spine></package>')
                z.writestr("nav.xhtml", '<html><nav role="doc-toc"><ol><li><a href="a.xhtml">章</a>'
                           '<ol><li><a href="a.xhtml#b">节</a></li></ol></li></ol></nav></html>')
                z.writestr("a.xhtml", '<html><body><p>甲</p><h2 id="b">节</h2><p>乙</p></body></html>')
            notes = [("a", 1, "/html/body/div/div/p[2]|0", "乙")]
            self.assertEqual(chapter_groups({"a": str(path)}, {}, notes), [(3, "节", ["乙"])])
