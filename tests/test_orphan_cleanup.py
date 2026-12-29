import tempfile
import unittest
from pathlib import Path

from mn_export_tool import _prune_orphans, render_frontmatter


class OrphanCleanupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.books = self.root / "Books"
        self.books.mkdir()
        self.index = self.root / "INDEX.md"
        self.generated = render_frontmatter({"doc_type": "marginnote-export"}) + "\n"

    def prune(self, *kept):
        return _prune_orphans(str(self.root), {str(p) for p in kept}, ("Books",))

    def test_preserves_handwritten_index_while_pruning_stale_book(self):
        self.index.write_bytes(b"# My reading list\n")
        orphan = self.books / "old.md"
        orphan.write_text(self.generated, encoding="utf-8")
        self.assertEqual(self.prune(), 1)
        self.assertEqual(self.index.read_bytes(), b"# My reading list\n")
        self.assertFalse(orphan.exists())

    def test_legacy_index_respects_keep_set_and_is_counted_when_removed(self):
        self.index.write_text(self.generated, encoding="utf-8")
        self.assertEqual(self.prune(self.index), 0)
        self.assertTrue(self.index.exists())
        self.assertEqual(self.prune(), 1)
        self.assertFalse(self.index.exists())

    def test_examples_and_incomplete_headers_are_not_export_markers(self):
        note = self.books / "example.md"
        for text in (
            "---\ndoc_type: marginnote-export\n",
            "----\ndoc_type: marginnote-export\n---\n",
            "---\n```yaml\ndoc_type: marginnote-export\n```\n---\n",
            "---\ntitle: Notes\n---\ndoc_type: marginnote-export\n",
            "---\ndoc_type:\nmarginnote-export\n---\n",
        ):
            with self.subTest(text=text):
                note.write_bytes(text.encode())
                self.assertEqual(self.prune(), 0)
                self.assertEqual(note.read_bytes(), text.encode())

    def test_prunes_generated_crlf_note_only_in_selected_directory(self):
        other = self.root / "MindMaps" / "old.md"
        other.parent.mkdir()
        note = self.books / "old.md"
        for path in (other, note):
            path.write_bytes(b"---\r\ndoc_type: marginnote-highlights-reviews\r\n---\r\n")
        self.assertEqual(self.prune(), 1)
        self.assertTrue(other.exists())
        self.assertFalse(note.exists())
