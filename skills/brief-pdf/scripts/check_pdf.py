#!/usr/bin/env python3
"""Check any PDF against the print zones of briefsenden.com and render a preview.

Usage:
    python check_pdf.py letter.pdf [--png DIR]

Works for PDFs from brief_pdf.py, from any other tool (HTML, Word, LaTeX, Typst) and for PDFs the user brings.
It reports what briefsenden.com would read as recipient from the address window, content in the franking
zone (rejected), content in the border, the left strip or the address field (covered white, i.e. lost),
page size, fonts, placeholders and file size. With --png it writes page-N.png for every page (max. 10) and
page-1-zones.png with the zones drawn over page 1, to look at the layout. Exit code 1 if there are errors.
Requires PyMuPDF (`pip install pymupdf`).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    sys.exit("error: PyMuPDF is missing: pip install pymupdf")

MM = 72 / 25.4  # points per mm
A4_W, A4_H = 210.0, 297.0
WINDOW = (23.0, 45.0, 103.0, 90.0)
DVF = (23.0, 50.5, 108.0, 69.0)  # franking zone: must stay empty
RECIPIENT = (23.0, 69.0, 103.0, 90.5)
ADDRESS_FIELD = (23.0, 45.0, 115.0, 90.0)
BORDER, LEFT_STRIP = 2.05, (0.0, 90.0, 12.0, 297.0)
MAX_BYTES = 20 * 1024 * 1024
PLACEHOLDERS = {"anrede", "salutation", "titel", "title", "vorname", "firstname", "first_name", "name", "nachname",
                "lastname", "last_name", "firma", "company", "datum", "date"}
STANDARD_FONTS = ("Helvetica", "Times", "Courier", "Symbol", "ZapfDingbats", "Arial")


def to_mm(rect) -> tuple[float, float, float, float]:
    return rect[0] / MM, rect[1] / MM, rect[2] / MM, rect[3] / MM


def inside(box, zone, tolerance: float = 0.3) -> bool:
    """True if box overlaps zone by more than the tolerance (mm) on both axes."""
    return min(box[2], zone[2]) - max(box[0], zone[0]) > tolerance and min(box[3], zone[3]) - max(box[1], zone[1]) > tolerance


def items(page: fitz.Page) -> list[tuple[str, tuple]]:
    """Words, images and drawings of a page with their box in mm (origin top left)."""
    out = [(f"text {w[4]!r}", to_mm(w[:4])) for w in page.get_text("words")]
    out += [("image", to_mm(info["bbox"])) for info in page.get_image_info()]
    for drawing in page.get_drawings():
        white = drawing.get("fill") in ((1, 1, 1), (1.0, 1.0, 1.0)) and not drawing.get("color")
        if not white:
            out.append(("graphic", to_mm(drawing["rect"])))
    return out


def recipient_lines(page: fitz.Page) -> list[str]:
    words = [w for w in page.get_text("words") if inside(to_mm(w[:4]), RECIPIENT, 0.5) and to_mm(w[:4])[0] < 103]
    lines: dict[tuple, list] = {}
    for w in words:
        lines.setdefault((w[5], w[6]), []).append(w)  # block and line number of PyMuPDF
    rows = sorted(lines.values(), key=lambda ws: (round(ws[0][1]), ws[0][0]))
    return [" ".join(w[4] for w in sorted(row, key=lambda w: w[0])) for row in rows]


def check(path: Path) -> tuple[list[str], list[str], list[str]]:
    """Returns (info, warnings, errors)."""
    info, warnings, errors = [], [], []
    size = path.stat().st_size
    doc = fitz.open(path)
    info.append(f"{path.name}: {doc.page_count} page{'s' if doc.page_count != 1 else ''}, {size / 1024:.0f} KB")
    if size > MAX_BYTES:
        errors.append(f"File is {size / 1024 / 1024:.1f} MB; briefsenden.com takes at most 20 MB.")
    elif size > 5 * 1024 * 1024:
        warnings.append("Large file: send it with create_upload (pdfUploadId) or as pdfUrl, not as pdfBase64.")

    for number, page in enumerate(doc, 1):
        w, h = page.rect.width / MM, page.rect.height / MM
        if abs(w - A4_W) > 1 or abs(h - A4_H) > 1:
            warnings.append(f"Page {number} is {w:.0f} x {h:.0f} mm, not A4 portrait: send with fitToA4: true.")
        found = items(page)
        if number == 1 and not any(kind.startswith("text") for kind, _ in found):
            warnings.append("Page 1 has no text layer (scan or image): the address cannot be read from it; pass the "
                            "recipient fields instead of addressInPdf.")
        edge = [(0, 0, w, BORDER), (0, 0, BORDER, h), (w - BORDER, 0, w, h), (0, h - BORDER, w, h)]
        lost = sorted({kind for kind, box in found if any(inside(box, z) for z in edge + [LEFT_STRIP])
                       and box[2] - box[0] < w * 0.9})  # ignore full-page backgrounds
        if lost:
            warnings.append(f"Page {number}: {', '.join(lost[:4])}{' …' if len(lost) > 4 else ''} in the 2.05 mm "
                            "border or the left 12 mm below 90 mm; this is covered white before printing.")
        if number == 1:
            in_dvf = [kind for kind, box in found if inside(box, DVF) and box[2] - box[0] < w * 0.9]
            if in_dvf:
                errors.append(f"Franking zone (23–108 x 50.5–69 mm) is not empty: {', '.join(in_dvf[:4])}. "
                              "Deutsche Post rejects such letters; move it out.")
            stray = [kind for kind, box in found if inside(box, ADDRESS_FIELD) and not inside(box, DVF)
                     and not inside(box, WINDOW, -0.1) and box[2] - box[0] < w * 0.9]
            if stray:
                warnings.append(f"Next to the window (x 103–115 mm): {', '.join(stray[:4])}; covered white, lost.")

    lines = recipient_lines(doc[0])
    if lines:
        info.append("Recipient in the window (read with addressInPdf: true):\n    " + "\n    ".join(lines))
        if len(lines) > 5:
            warnings.append(f"{len(lines)} recipient lines; at most 5 fit the window.")
        if not re.search(r"\b\d{4,5}\b", " ".join(lines[-2:])):
            warnings.append("No postcode in the last recipient lines: check the address.")
    else:
        info.append("No recipient in the window: pass the recipient fields when sending, or it is a mail-merge "
                    "template.")

    text = "".join(page.get_text() for page in doc)
    found = set(re.findall(r"\{\{([^{}]*)\}\}", text))
    if unknown := sorted(p for p in found if p.strip().lower() not in PLACEHOLDERS):
        errors.append(f"Unknown placeholders {', '.join('{{' + p + '}}' for p in unknown)}: they would be printed as is.")
    elif found:
        info.append(f"Mail-merge template with {', '.join(sorted('{{' + p + '}}' for p in found))}.")

    not_embedded = sorted({f[3] for i in range(doc.page_count) for f in doc.get_page_fonts(i)
                           if f[1] == "n/a" and not f[3].split("+")[-1].startswith(STANDARD_FONTS)})
    if not_embedded:
        warnings.append(f"Fonts not embedded: {', '.join(not_embedded)}; the print may use a substitute font.")
    return info, warnings, errors


def render_png(path: Path, out_dir: Path, dpi: int = 110) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    doc, written = fitz.open(path), []
    for number, page in enumerate(doc, 1):
        if number > 10:
            break
        target = out_dir / f"page-{number}.png"
        page.get_pixmap(dpi=dpi).save(target)
        written.append(target)
    page = doc[0]  # zones over page 1: red = must stay empty, blue = window, grey = covered white
    for zone, colour, fill in ((DVF, (0.86, 0.15, 0.15), 0.25), (WINDOW, (0.15, 0.39, 0.92), 0.0),
                               (ADDRESS_FIELD, (0.15, 0.39, 0.92), 0.0), (LEFT_STRIP, (0.5, 0.5, 0.5), 0.2)):
        rect = fitz.Rect(*(v * MM for v in zone))
        page.draw_rect(rect, color=colour, fill=colour if fill else None, fill_opacity=fill, width=0.6)
    w, h = page.rect.width, page.rect.height
    page.draw_rect(fitz.Rect(BORDER * MM, BORDER * MM, w - BORDER * MM, h - BORDER * MM), color=(0.5, 0.5, 0.5), width=0.4)
    target = out_dir / "page-1-zones.png"
    page.get_pixmap(dpi=dpi).save(target)
    return written + [target]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--png", type=Path, metavar="DIR", help="write page previews and a zone overlay here")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    info, warnings, errors = check(args.pdf)
    print("\n".join(info))
    for text in warnings:
        print(f"warning: {text}")
    for text in errors:
        print(f"error: {text}")
    if not warnings and not errors:
        print("ok: franking zone, border, left strip and address field are clear")
    if args.png:
        print("preview: " + ", ".join(str(p) for p in render_png(args.pdf, args.png)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
