import tempfile
import unittest
from pathlib import Path

from schematics import check


class SchematicLinksTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "README.md").write_text("[Schematics](sch/README.md)")
        self.folder = self.root / "sch"
        self.folder.mkdir()
        self.pdf = self.folder / "game.pdf"
        self.pdf.write_bytes(b"%PDF-1.6")
        self.index = self.folder / "README.md"
        self.index.write_text("[Game](game.pdf)")

    def test_links_do_not_depend_on_titles_or_order(self):
        (self.folder / "old").mkdir()
        (self.folder / "old" / "other (2).PDF").write_bytes(b"%PDF-1.6")
        self.index.write_text(
            "| Anything | [file](old/other%20%282%29.PDF) |\n"
            "| New title | [game](./game.pdf) |\n"
        )
        self.assertEqual(list(check(self.root)), [])

    def test_broken_and_unlinked(self):
        self.index.write_text("[Renamed](new.pdf)")
        self.assertEqual(list(check(self.root)), [
            "Broken PDF link: new.pdf", "Unlinked PDF: game.pdf",
        ])

    def test_duplicate(self):
        self.index.write_text("[A](game.pdf) [B](./game.pdf#page=1)")
        self.assertEqual(list(check(self.root)), ["Duplicate PDF link: game.pdf (2 entries)"])

    def test_external_links_do_not_count(self):
        for target in ("../game.pdf", "https://example.org/game.pdf", "/game.pdf"):
            with self.subTest(target=target):
                self.index.write_text(f"[Game]({target})")
                self.assertEqual(list(check(self.root)), ["Unlinked PDF: game.pdf"])

    def test_root_link_and_empty_pdf(self):
        (self.root / "README.md").write_text("No link")
        self.pdf.write_bytes(b"")
        self.assertEqual(list(check(self.root)), [
            "README.md must link to sch/README.md", f"Missing PDF header in {self.pdf}",
        ])
