"""Checks check_pdf.py on good and broken letters. Run: python -m unittest discover tests"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "brief-pdf" / "scripts"))

try:
    import fitz  # noqa: F401
    import check_pdf as cp
except ImportError:  # PyMuPDF missing
    cp = None


@unittest.skipIf(cp is None, "PyMuPDF not installed")
class CheckPdfTests(unittest.TestCase):
    def test_check_example_readsRecipientWithoutErrors(self):
        info, warnings, errors = cp.check(ROOT / "review" / "example-letter.pdf")

        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertIn("80331 München", "\n".join(info))

    def test_check_textInFrankingZone_reportsError(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.pdf"
            doc = fitz.open()
            page = doc.new_page(width=595.28, height=841.89)
            page.insert_text((30 * cp.MM, 60 * cp.MM), "Zahlungserinnerung", fontsize=9)
            page.insert_text((10 * cp.MM, 2 * cp.MM), "x", fontsize=9)
            doc.save(path)
            doc.close()

            _, warnings, errors = cp.check(path)

        self.assertTrue(any("Franking zone" in e for e in errors))
        self.assertTrue(any("covered white" in w for w in warnings))

    def test_renderPng_writesPagesAndZoneOverlay(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = cp.render_png(ROOT / "review" / "example-letter.pdf", Path(tmp))

            self.assertEqual([p.name for p in written], ["page-1.png", "page-1-zones.png"])
            self.assertTrue(all(p.stat().st_size > 1000 for p in written))


if __name__ == "__main__":
    unittest.main()
