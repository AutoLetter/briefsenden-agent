"""Checks that brief_pdf.py keeps the briefsenden.com zones free. Run: python -m unittest discover tests"""

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "brief-pdf" / "scripts"))

import brief_pdf as bp  # noqa: E402

EXAMPLE = json.loads((ROOT / "skills" / "brief-pdf" / "assets" / "example-letter.json").read_text(encoding="utf-8"))


def boxes(lines):
    """(x0, top, x1, bottom) in mm per line, top/bottom from ascent/descent of Helvetica."""
    return [
        (ln, ln.x, ln.baseline - ln.size * 0.718 * 0.3528, ln.x + bp.width_mm(ln.text, ln.font, ln.size),
         ln.baseline + ln.size * 0.207 * 0.3528)
        for ln in lines
    ]


def overlaps(box, zone):
    _, x0, top, x1, bottom = box
    zx0, ztop, zx1, zbottom = zone
    return x0 < zx1 and x1 > zx0 and top < zbottom and bottom > ztop


class LayoutTests(unittest.TestCase):
    def test_layout_example_keepsRestrictedZonesFree(self):
        lines = bp.layout(EXAMPLE)

        zones = {
            "dvf": (23, 50.5, 108, 69),
            "left-strip": (0, 90, 12, 297),
            "left-border": (0, 0, 2.05, 90),
            "top-border": (0, 0, 210, 2.05),
            "right-border": (207.95, 0, 210, 297),
            "bottom-border": (0, 294.95, 210, 297),
        }
        for box in boxes(lines):
            for name, zone in zones.items():
                if name == "dvf" and box[0].page != 1:
                    continue
                self.assertFalse(overlaps(box, zone), f"{box[0].text!r} touches {name}")

    def test_layout_example_putsRecipientBelowDvfInsideWindow(self):
        recipient = bp.address_lines(EXAMPLE["recipient"])

        placed = [b for b in boxes(bp.layout(EXAMPLE)) if b[0].text in recipient]

        self.assertEqual(len(placed), len(recipient))
        for _, x0, top, x1, bottom in placed:
            self.assertGreaterEqual(top, 69)
            self.assertLessEqual(bottom, 90)
            self.assertGreaterEqual(x0, 23)
            self.assertLessEqual(x1, 103)

    def test_layout_page1_hasNothingElseInAddressField(self):
        address = {ln.text for ln in bp.layout_address(EXAMPLE["sender"], EXAMPLE["recipient"])}

        others = [b for b in boxes(bp.layout(EXAMPLE)) if b[0].page == 1 and b[0].text not in address]

        for box in others:
            self.assertFalse(overlaps(box, (23, 45, 115, 90)), f"{box[0].text!r} in address field")

    def test_layoutAddress_sixLines_raises(self):
        letter = copy.deepcopy(EXAMPLE)
        letter["recipient"].update(line3="Zusatz", country="AT", countryName="Österreich")

        with self.assertRaises(ValueError):
            bp.layout_address(letter["sender"], letter["recipient"])

    def test_layoutAddress_lineTooWide_raises(self):
        recipient = dict(EXAMPLE["recipient"], line1="Sehr lange Firmenbezeichnung " * 3)

        with self.assertRaises(ValueError):
            bp.layout_address(EXAMPLE["sender"], recipient)

    def test_addressLines_foreignCountry_addsCountryLineInCapitals(self):
        recipient = {"line1": "Max Muster", "street": "Ring 1", "zip": "1010", "city": "Wien",
                     "country": "AT", "countryName": "Österreich"}

        self.assertEqual(bp.address_lines(recipient)[-1], "ÖSTERREICH")

    def test_render_longBody_paginatesWithinBottomMargin(self):
        letter = dict(EXAMPLE, body=["Lorem ipsum dolor sit amet. " * 40] * 8)

        lines = bp.layout(letter)

        self.assertGreater(max(ln.page for ln in lines), 1)
        self.assertTrue(all(ln.baseline <= bp.BODY_BOTTOM + bp.BODY_LEADING for ln in lines))

    def test_render_example_writesA4Pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "brief.pdf"

            pages = bp.render(EXAMPLE, out)

            self.assertEqual(pages, 1)
            self.assertTrue(out.read_bytes().startswith(b"%PDF"))
            try:
                from pypdf import PdfReader
            except ImportError:
                return
            page = PdfReader(out).pages[0]
            self.assertAlmostEqual(float(page.mediabox.width), 595.28, delta=0.5)
            self.assertIn("80331 München", page.extract_text())

    def test_render_unsupportedCharacter_raises(self):
        letter = dict(EXAMPLE, subject="Zażółć gęślą jaźń")

        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            bp.render(letter, Path(tmp) / "x.pdf")


if __name__ == "__main__":
    unittest.main()
