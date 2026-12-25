import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from schematics import index


class SchematicIndexTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.pdf = self.root / "new_board.pdf"
        self.pdf.write_bytes(b"%PDF-1.6")

    @patch("schematics.subprocess.run")
    def test_title_and_filename_changes(self, info):
        info.return_value.stdout = "Title:  Añejo    /    Board | A\nPages: 12\n"
        self.assertIn(r"Añejo / Board \| A", index(self.root))
        self.pdf.rename(self.root / "revised board (2).pdf")
        info.return_value.stdout = "Title:  New [revision]\n"
        updated = index(self.root)
        self.assertIn(r"New \[revision\]", updated)
        self.assertIn("(revised%20board%20%282%29.pdf)", updated)
        self.assertNotIn("new_board", updated)

    @patch("schematics.subprocess.run")
    def test_missing_and_default_titles(self, info):
        for metadata in ("Pages: 2", "Title:    ", "Title: new_board.pdf"):
            with self.subTest(metadata=metadata):
                info.return_value.stdout = metadata
                self.assertIn("| new board |", index(self.root))

    @patch("schematics.subprocess.run")
    def test_invalid_pdf(self, info):
        info.side_effect = subprocess.CalledProcessError(1, "pdfinfo", stderr="invalid")
        with self.assertRaisesRegex(ValueError, "new_board.pdf"):
            index(self.root)
