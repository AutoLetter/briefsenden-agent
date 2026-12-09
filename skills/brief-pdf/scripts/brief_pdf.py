#!/usr/bin/env python3
"""Build a DIN 5008 (form B) letter as an A4 PDF that briefsenden.com accepts.

Usage:
    python brief_pdf.py letter.json letter.pdf [--base64]

The layout keeps every zone of the Deutsche Post print pipeline free (see ../references/layout.md):
recipient address only below the franking zone (DVF) inside the window, nothing in the DVF, nothing in the
left 12 mm strip below 90 mm, nothing in the 2.05 mm border. Logo, footer and QR codes are checked against
the same zones and against the text. Requires reportlab (`pip install reportlab`).

Prints a short layout report to stderr (where text, closing and signature ended up) so QR codes can be
placed next to them.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFError, TTFont
from reportlab.pdfgen import canvas

PAGE_W_MM, PAGE_H_MM = 210.0, 297.0

# Address window of briefsenden.com (DhlRestrictedZones / AddressWindowPositions), origin top left, in mm
WINDOW_LEFT, WINDOW_TOP, WINDOW_RIGHT, WINDOW_BOTTOM = 23.0, 45.0, 103.0, 90.0
DVF_TOP, DVF_BOTTOM = 50.5, 69.0  # franking zone: must stay empty
RETURN_LINE_BASELINE = 49.0  # small sender line above the DVF
RECIPIENT_TOP = 70.0  # recipient block starts below the DVF
TEXT_LEFT_IN_WINDOW = 25.0
MAX_RECIPIENT_LINES = 5  # including postcode/city and country
MAX_ADDRESS_LINE_MM = WINDOW_RIGHT - TEXT_LEFT_IN_WINDOW - 1.0
ADDRESS_FIELD = (23.0, 45.0, 115.0, 90.0)  # page 1: only return line and recipient here
BORDER, LEFT_STRIP_W, LEFT_STRIP_TOP = 2.05, 12.0, 90.0

# The address is read from the PDF text layer and reprinted by briefsenden.com: keep it in a standard font.
ADDRESS_FONT, ADDRESS_SIZE, ADDRESS_LEADING = "Helvetica", 9.0, 3.9
RETURN_SIZE = 6.0

LEFT, RIGHT = 25.0, 190.0  # body text 25 mm from the left edge, 20 mm right margin
LETTERHEAD_RULE = 37.0
INFO_LEFT, INFO_TOP = 125.0, 50.0  # info block (date, references), right of the window
SUBJECT_TOP = 98.5
BODY_BOTTOM = 270.0
FOLLOW_PAGE_TOP = 25.0
PAGE_NUMBER_BASELINE, PAGE_NUMBER_BASELINE_WITH_FOOTER = 285.0, 274.0
FOOTER_RULE, FOOTER_TOP, FOOTER_BOTTOM, FOOTER_SIZE, FOOTER_LEADING = 276.5, 280.0, 290.0, 7.0, 3.2
FOOTER_COLUMN_W = 52.0
LOGO_MAX_W, LOGO_MAX_H, LOGO_TOP = 50.0, 20.0, 12.0
QR_MIN_MM, QR_MAX_MM, QR_DEFAULT_MM = 15.0, 50.0, 22.0

BODY_SIZE, BODY_LEADING = 10.5, 5.0
TEXT, MUTED, DEFAULT_ACCENT = "#111827", "#4B5563", "#1F2937"

# Placeholders briefsenden.com replaces per recipient (mail merge, see ../references/serienbrief.md)
PLACEHOLDERS = {
    "anrede", "salutation", "titel", "title", "vorname", "firstname", "first_name", "name", "nachname",
    "lastname", "last_name", "firma", "company", "datum", "date",
}
PLACEHOLDER_RE = re.compile(r"\{\{([^{}]*)\}\}")

CORE_REGULAR, CORE_BOLD = "Helvetica", "Helvetica-Bold"
FONT_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"


def _register_fonts() -> tuple[str, str]:
    try:
        pdfmetrics.registerFont(TTFont("Inter", FONT_DIR / "Inter-Regular.ttf"))
        pdfmetrics.registerFont(TTFont("Inter-Bold", FONT_DIR / "Inter-Bold.ttf"))
        return "Inter", "Inter-Bold"
    except (OSError, TTFError):  # script copied without assets/fonts: fall back to the standard font
        return CORE_REGULAR, CORE_BOLD


BODY_FONT, BOLD_FONT = _register_fonts()


@dataclass
class Line:
    text: str
    x: float  # mm from left
    baseline: float  # mm from top
    font: str = BODY_FONT
    size: float = BODY_SIZE
    page: int = 1
    color: str = TEXT


@dataclass
class Shape:
    kind: str  # rule, logo, qr
    page: int
    x0: float  # mm, origin top left
    top: float
    x1: float
    bottom: float
    data: dict = field(default_factory=dict)


def width_mm(text: str, font: str, size: float) -> float:
    return stringWidth(text, font, size) / mm


def text_box(line: Line) -> tuple[float, float, float, float]:
    return (line.x, line.baseline - line.size * 0.75 * 0.3528, line.x + width_mm(line.text, line.font, line.size),
            line.baseline + line.size * 0.25 * 0.3528)


def intersects(a: tuple, b: tuple) -> bool:
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings(v)]
    return []


def placeholders(letter: dict) -> set[str]:
    """Placeholders used in the letter. Unknown ones raise: briefsenden.com would print them as they are."""
    found = {m for text in strings(letter) for m in PLACEHOLDER_RE.findall(text)}
    unknown = sorted(p for p in found if p.lower() not in PLACEHOLDERS)
    if unknown:
        raise ValueError(f"Unknown placeholder(s) {', '.join('{{' + p + '}}' for p in unknown)}; "
                         "allowed: {{Anrede}}, {{Titel}}, {{Vorname}}, {{Name}}, {{Nachname}}, {{Firma}}, {{Datum}}.")
    return found


def address_lines(recipient: dict) -> list[str]:
    """Recipient lines in DIN 5008 order. Country only outside Germany."""
    lines = [recipient.get(k, "").strip() for k in ("line1", "line2", "line3")]
    lines = [line for line in lines if line]
    if street := recipient.get("street", "").strip():
        lines.append(street)
    lines.append(f"{recipient.get('zip', '').strip()} {recipient.get('city', '').strip()}".strip())
    country = recipient.get("country", "DE").strip()
    if country and country.upper() not in ("DE", "DEU", "DEUTSCHLAND", "GERMANY"):
        lines.append(recipient.get("countryName", country).upper())
    return lines


def layout_address(sender: dict, recipient: dict) -> list[Line]:
    lines = address_lines(recipient)
    if len(lines) > MAX_RECIPIENT_LINES:
        raise ValueError(f"Recipient has {len(lines)} lines, at most {MAX_RECIPIENT_LINES} fit the window.")
    for text in lines:
        if width_mm(text, ADDRESS_FONT, ADDRESS_SIZE) > MAX_ADDRESS_LINE_MM:
            raise ValueError(f"Address line too wide for the window: {text!r}. Shorten or split it.")

    out = []
    return_line = " · ".join(
        p for p in (sender.get("name"), sender.get("street"), f"{sender.get('zip', '')} {sender.get('city', '')}".strip()) if p
    )
    size = RETURN_SIZE
    while width_mm(return_line, ADDRESS_FONT, size) > MAX_ADDRESS_LINE_MM and size > 4.5:
        size -= 0.5
    if return_line:
        out.append(Line(return_line, TEXT_LEFT_IN_WINDOW, RETURN_LINE_BASELINE, ADDRESS_FONT, size))

    baseline = RECIPIENT_TOP + ADDRESS_SIZE * 0.3528  # first baseline = top + cap height approx. 1 em
    for text in lines:
        out.append(Line(text, TEXT_LEFT_IN_WINDOW, baseline, ADDRESS_FONT, ADDRESS_SIZE))
        baseline += ADDRESS_LEADING
    return out


def wrap(text: str, font: str, size: float, max_mm: float) -> list[str]:
    result = []
    for paragraph_line in text.split("\n"):
        words, current = paragraph_line.split(" "), ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if width_mm(candidate, font, size) <= max_mm or not current:
                current = candidate
            else:
                result.append(current)
                current = word
        result.append(current)
    return result


def fonts_for(letter: dict) -> tuple[str, str]:
    placeholders(letter)  # validates them
    return BODY_FONT, BOLD_FONT


# Characters a replaced placeholder (names, salutations) may need. They go into the first subset of the font,
# next to ASCII, so briefsenden.com finds them in the same PDF font as the placeholder.
NAME_CHARS = ("ÄÖÜäöüßÀÁÂÃÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕØÙÚÛÝÞàáâãåæçèéêëìíîïðñòóôõøùúûýþÿ€„“”‚‘’–—…·"
              "ŁłČčĆćŚśŠšŽžŹźŻżŐőŰűĞğŞşİıĘęĄąŃńŘřŇňĚěŮůŤťĎď")


def embed_full_font(pdf: canvas.Canvas, font_name: str) -> None:
    """Embed every glyph of a TrueType font (reportlab otherwise embeds only the characters used).

    For mail-merge templates: briefsenden.com sets a replaced placeholder in the PDF font only if that font
    has every character of the value, otherwise in a fallback font in the middle of the line.
    """
    font = pdfmetrics.getFont(font_name)
    if not isinstance(font, TTFont):
        return  # standard PDF font, nothing embedded
    ascii_chars = "".join(map(chr, range(32, 127)))
    first = ascii_chars + "".join(c for c in NAME_CHARS if ord(c) in font.face.charToGlyph)
    rest = "".join(chr(c) for c in sorted(font.face.charToGlyph) if c > 32 and chr(c) not in first)
    pdf.setFont(font_name, BODY_SIZE)  # registers the font with the document
    font.splitString(first + rest, pdf._doc)


def logo_box(letter: dict) -> tuple[float, float, float, float] | None:
    if not letter.get("logo"):
        return None
    w_px, h_px = ImageReader(letter["logo"]).getSize()
    scale = min(LOGO_MAX_W / w_px, LOGO_MAX_H / h_px)
    w, h = w_px * scale, h_px * scale
    return (RIGHT - w, LOGO_TOP, RIGHT, LOGO_TOP + h)


def layout(letter: dict) -> list[Line]:
    """Text lines of the letter: letterhead, address, info block, subject, body, closing, signature."""
    sender, recipient = letter["sender"], letter.get("recipient")
    regular, bold = fonts_for(letter)
    accent = letter.get("accent", DEFAULT_ACCENT)
    out: list[Line] = []

    # Letterhead: name and contact lines on the left, optional logo on the right, rule below (y < 45 mm)
    address = " · ".join(p for p in (sender.get("street"), f"{sender.get('zip', '')} {sender.get('city', '')}".strip()) if p)
    contact = " · ".join(sender.get(k) for k in ("phone", "email", "web") if sender.get(k))
    logo = logo_box(letter)
    max_w = (logo[0] - 5.0 if logo else RIGHT) - LEFT
    for line in (Line(sender.get("name", ""), LEFT, 20.0, bold, 15.0, color=accent),
                 Line(address, LEFT, 26.5, regular, 8.5, color=MUTED), Line(contact, LEFT, 30.5, regular, 8.5, color=MUTED)):
        if line.text:
            if width_mm(line.text, line.font, line.size) > max_w:
                raise ValueError(f"Letterhead line too wide{' next to the logo' if logo else ''}: {line.text!r}.")
            out.append(line)

    if recipient:  # without recipient: mail-merge template, briefsenden.com prints each address itself
        out += layout_address(sender, recipient)

    # Info block right of the window
    info = list(letter.get("info", []))
    info.append(["Datum" if letter.get("language", "de") == "de" else "Date", letter["date"]])
    baseline = INFO_TOP + 3.0
    value_x = INFO_LEFT + max(width_mm(f"{label}:", regular, 8.5) for label, _ in info) + 3.0
    for label, value in info:
        if value_x + width_mm(str(value), regular, 8.5) > RIGHT:
            raise ValueError(f"Info block too wide: shorten {label!r} or {value!r}.")
        out.append(Line(f"{label}:", INFO_LEFT, baseline, regular, 8.5, color=MUTED))
        out.append(Line(str(value), value_x, baseline, regular, 8.5))
        baseline += 4.2
    if baseline > WINDOW_BOTTOM + 3:
        raise ValueError("Info block too long: at most 8 entries including the date.")

    # Subject (optional, e.g. not in private letters), salutation, body, closing
    page, y = 1, SUBJECT_TOP + 4.0
    width = RIGHT - LEFT

    def emit(text: str, font: str = regular, size: float = BODY_SIZE) -> None:
        nonlocal page, y
        if y > BODY_BOTTOM:
            page, y = page + 1, FOLLOW_PAGE_TOP + 4.0
        out.append(Line(text, LEFT, y, font, size, page))
        y += BODY_LEADING

    if letter.get("subject"):
        for text in wrap(letter["subject"], bold, BODY_SIZE, width):
            emit(text, bold)
        y += BODY_LEADING
    emit(letter.get("salutation", "Sehr geehrte Damen und Herren,"))
    y += BODY_LEADING * 0.6
    for paragraph in letter["body"]:
        for text in wrap(paragraph, regular, BODY_SIZE, width):
            emit(text)
        y += BODY_LEADING * 0.6
    y += BODY_LEADING * 0.4
    emit(letter.get("closing", "Mit freundlichen Grüßen"))
    y += BODY_LEADING * 3  # room for a handwritten signature
    emit(letter.get("signature", sender.get("name", "")))
    return out


def footer_lines(letter: dict, pages: int) -> list[Line]:
    """Footer (optional, up to 3 columns of up to 3 lines) and page numbers on every page."""
    regular = fonts_for(letter)[0]
    out: list[Line] = []
    footer = letter.get("footer", [])
    if len(footer) > 3:
        raise ValueError("Footer: at most 3 columns.")
    for p in range(1, pages + 1):
        for col, column in enumerate(footer):
            rows = column.split("\n")
            if len(rows) > 3:
                raise ValueError("Footer: at most 3 lines per column.")
            for row, text in enumerate(rows):
                if width_mm(text, regular, FOOTER_SIZE) > FOOTER_COLUMN_W:
                    raise ValueError(f"Footer line too wide for its column: {text!r}.")
                out.append(Line(text, LEFT + col * (FOOTER_COLUMN_W + 4.5), FOOTER_TOP + row * FOOTER_LEADING,
                                regular, FOOTER_SIZE, p, MUTED))
        if pages > 1:
            label = f"Seite {p} von {pages}" if letter.get("language", "de") == "de" else f"Page {p} of {pages}"
            out.append(Line(label, RIGHT - width_mm(label, regular, 8.0),
                            PAGE_NUMBER_BASELINE_WITH_FOOTER if footer else PAGE_NUMBER_BASELINE, regular, 8.0, p, MUTED))
    return out


def forbidden_zones(page: int) -> list[tuple[float, float, float, float]]:
    zones = [(0, 0, PAGE_W_MM, BORDER), (0, 0, BORDER, PAGE_H_MM), (PAGE_W_MM - BORDER, 0, PAGE_W_MM, PAGE_H_MM),
             (0, PAGE_H_MM - BORDER, PAGE_W_MM, PAGE_H_MM), (0, LEFT_STRIP_TOP, LEFT_STRIP_W, PAGE_H_MM)]
    return zones + [ADDRESS_FIELD] if page == 1 else zones


def shapes(letter: dict, lines: list[Line]) -> list[Shape]:
    """Rules, logo and QR codes. Raises if a QR code would cover text, other shapes or a restricted zone."""
    pages = max(line.page for line in lines)
    accent = letter.get("accent", DEFAULT_ACCENT)
    out = [Shape("rule", 1, LEFT, LETTERHEAD_RULE, RIGHT, LETTERHEAD_RULE, {"color": accent, "width": 0.8})]
    if logo := logo_box(letter):
        out.append(Shape("logo", 1, *logo, {"path": letter["logo"]}))
    if letter.get("footer"):
        out += [Shape("rule", p, LEFT, FOOTER_RULE, RIGHT, FOOTER_RULE, {"color": MUTED, "width": 0.3})
                for p in range(1, pages + 1)]

    for i, qr in enumerate(letter.get("qr", []), 1):
        size, page = float(qr.get("size_mm", QR_DEFAULT_MM)), int(qr.get("page", 1))
        if not QR_MIN_MM <= size <= QR_MAX_MM:
            raise ValueError(f"QR code {i}: size_mm must be {QR_MIN_MM:g}–{QR_MAX_MM:g} mm to scan reliably in print.")
        if not 1 <= page <= pages:
            raise ValueError(f"QR code {i}: page {page} does not exist (letter has {pages}).")
        box = (float(qr["x_mm"]), float(qr["y_mm"]), float(qr["x_mm"]) + size, float(qr["y_mm"]) + size)
        if any(intersects(box, zone) for zone in forbidden_zones(page)):
            raise ValueError(f"QR code {i}: {box} reaches a restricted zone (border, left strip below 90 mm, "
                             "address field on page 1). See references/layout.md.")
        for line in lines:
            if line.page == page and intersects(box, text_box(line)):
                raise ValueError(f"QR code {i} covers text {line.text!r} (baseline {line.baseline:.1f} mm). Move it.")
        for other in out:
            if other.page == page and intersects(box, (other.x0, other.top - 0.5, other.x1, other.bottom + 0.5)):
                raise ValueError(f"QR code {i} overlaps the {other.kind}. Move it.")
        out.append(Shape("qr", page, *box, {"url": qr["url"]}))
    return out


def check_glyphs(lines: list[Line]) -> None:
    for line in lines:
        if line.font in (CORE_REGULAR, CORE_BOLD):
            try:
                line.text.encode("cp1252")
            except UnicodeEncodeError:
                raise ValueError(f"Character outside Windows-1252 in {line.text!r}; replace it.") from None
        else:
            known = pdfmetrics.getFont(line.font).face.charToGlyph
            if missing := sorted({c for c in line.text if ord(c) not in known}):
                raise ValueError(f"Font {line.font} has no glyph for {''.join(missing)!r} in {line.text!r}; replace it.")


def report(lines: list[Line], letter: dict) -> str:
    """Where the body text ended up (lines from layout()), so QR codes can be placed in free space."""
    out = []
    for page in range(1, max(line.page for line in lines) + 1):
        body = [ln for ln in lines if ln.page == page and ln.x == LEFT and (page > 1 or ln.baseline > SUBJECT_TOP)]
        if body:
            out.append(f"page {page}: text baselines {body[0].baseline:.1f} to {body[-1].baseline:.1f} mm, x {LEFT:g} to {RIGHT:g} mm")
    for key in ("closing", "signature"):
        text = letter.get(key, "Mit freundlichen Grüßen" if key == "closing" else letter["sender"].get("name", ""))
        if hit := next((ln for ln in reversed(lines) if ln.text == text and ln.x == LEFT), None):
            out.append(f"{key}: page {hit.page}, baseline {hit.baseline:.1f} mm, ends at x {text_box(hit)[2]:.1f} mm")
    return "\n".join(out)


def render(letter: dict, path: Path) -> int:
    body = layout(letter)
    pages = max(line.page for line in body)
    lines = body + footer_lines(letter, pages)
    print(report(body, letter), file=sys.stderr)  # before the checks: helps to place a QR code that was rejected
    check_glyphs(lines)
    drawn = shapes(letter, lines)
    pdf = canvas.Canvas(str(path), pagesize=A4, pageCompression=1)
    if placeholders(letter):  # template: embed the whole font, see embed_full_font
        for font_name in {line.font for line in lines}:
            embed_full_font(pdf, font_name)
    pdf.setTitle(letter.get("subject") or "Brief")
    pdf.setAuthor(letter["sender"].get("name", ""))
    for page in range(1, pages + 1):
        for shape in (s for s in drawn if s.page == page):
            if shape.kind == "rule":
                pdf.setStrokeColor(HexColor(shape.data["color"]))
                pdf.setLineWidth(shape.data["width"])
                pdf.line(shape.x0 * mm, (PAGE_H_MM - shape.top) * mm, shape.x1 * mm, (PAGE_H_MM - shape.top) * mm)
            elif shape.kind == "logo":
                pdf.drawImage(shape.data["path"], shape.x0 * mm, (PAGE_H_MM - shape.bottom) * mm,
                              (shape.x1 - shape.x0) * mm, (shape.bottom - shape.top) * mm, mask="auto")
            elif shape.kind == "qr":
                widget = QrCodeWidget(shape.data["url"], barLevel="M")  # includes the 4-module quiet zone
                x0, y0, x1, y1 = widget.getBounds()
                size = (shape.x1 - shape.x0) * mm
                drawing = Drawing(size, size, transform=[size / (x1 - x0), 0, 0, size / (y1 - y0), 0, 0])
                drawing.add(widget)
                renderPDF.draw(drawing, pdf, shape.x0 * mm, (PAGE_H_MM - shape.bottom) * mm)
        for line in (ln for ln in lines if ln.page == page):
            pdf.setFillColor(HexColor(line.color))
            pdf.setFont(line.font, line.size)
            pdf.drawString(line.x * mm, (PAGE_H_MM - line.baseline) * mm, line.text)
        pdf.showPage()
    pdf.save()
    return pages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", type=Path, help="letter as JSON (see ../assets/example-letter.json)")
    parser.add_argument("output", type=Path, help="PDF file to write")
    parser.add_argument("--base64", action="store_true", help="also print the PDF as Base64 for send_letter(pdfBase64)")
    args = parser.parse_args()
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # letter text in messages, also on Windows consoles
    try:
        letter = json.loads(args.input.read_text(encoding="utf-8"))
        if letter.get("logo"):  # relative to the JSON file
            letter["logo"] = str((args.input.parent / letter["logo"]).resolve())
        pages = render(letter, args.output)
    except (KeyError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"{args.output} ({pages} page{'s' if pages > 1 else ''})", file=sys.stderr)
    if args.base64:
        print(base64.b64encode(args.output.read_bytes()).decode("ascii"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
