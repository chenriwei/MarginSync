import unittest

from mindmap_embeds import BlockIndex, BookBlocks


class EmbedTests(unittest.TestCase):
    def setUp(self):
        self.note = dict(ZBOOKMD5="book", ZNOTEID="note-A", ZSTARTPAGE=3,
                         ZSTARTPOS="2,15", ZHIGHLIGHT_TEXT="原文")
        self.book = BookBlocks("Books/分类/书 (1)")
        self.index = BlockIndex()

    def test_stable_blocks_and_conservative_copy_matching(self):
        lines = ["> 原文", ""]
        self.book.anchor(self.note, "excerpt", "原文", lines, True)
        self.assertIsNone(self.index.lookup(self.note, "excerpt", "原文"))
        self.index.targets.update(self.book.targets)
        target, linked_id = self.index.lookup(self.note, "excerpt", "原文")
        self.assertEqual(linked_id, "note-A")
        self.assertRegex(lines[-2], r"^\^mn-[a-f0-9]{16}$")
        self.assertEqual(target, f"![[Books/分类/书 (1)#{lines[-2]}]]")
        copied = dict(self.note, ZNOTEID="copy")
        self.assertEqual(self.index.lookup(copied, "excerpt", "原文")[0], target)
        for field in ("ZBOOKMD5", "ZSTARTPAGE", "ZSTARTPOS", "ZHIGHLIGHT_TEXT"):
            self.assertIsNone(self.index.lookup(dict(copied, **{field: None}), "excerpt", "原文"))
        other = BookBlocks("Books/改名")
        other_lines = ["> 修改后的原文", ""]
        other.anchor(self.note, "excerpt", "修改后的原文", other_lines, True)
        self.assertEqual(lines[-2], other_lines[-2])

    def test_independent_comment_and_image(self):
        lines = ["> [!note]+ 我的批注", "> 批注", ""]
        self.book.anchor(self.note, "comment", "批注", lines, None)
        self.assertTrue(lines[-2].endswith("-comment"))
        lines.extend(["![](../assets/a.png)", ""])
        self.book.anchor(self.note, "image", b"image", lines, None)
        self.assertIn(" ^mn-", lines[-2])
        self.index.targets.update(self.book.targets)
        copied = dict(self.note, ZNOTEID="copy")
        self.assertIsNotNone(self.index.lookup(copied, "comment", "批注"))
        self.assertIsNone(self.index.lookup(copied, "comment", "额外的批注"))
        self.assertIsNone(self.index.lookup(copied, "image", b"other"))
