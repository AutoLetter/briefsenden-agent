#!/usr/bin/env python3
"""Build a DIN 5008 (form B) business letter as an A4 PDF that briefsenden.com accepts.

Usage:
    python brief_pdf.py letter.json letter.pdf [--base64]

The layout keeps every zone of the Deutsche Post print pipeline free (see ../references/layout.md):
recipient address only below the franking zone (DVF) inside the window, nothing in the DVF, nothing in the
left 12 mm strip below 90 mm, nothing in the 2.05 mm border. Requires reportlab (`pip install reportlab`).
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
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

ADDRESS_FONT, ADDRESS_SIZE, ADDRESS_LEADING = "Helvetica", 9.0, 3.9
RETURN_SIZE = 6.0

LEFT, RIGHT = 25.0, 190.0  # body text 25 mm from the left edge, 20 mm right margin
INFO_LEFT, INFO_TOP = 125.0, 50.0  # info block (date, references), right of the window
SUBJECT_TOP = 98.5
BODY_BOTTOM = 270.0
FOLLOW_PAGE_TOP = 25.0
FOOTER_BASELINE = 285.0

BODY_FONT, BOLD_FONT, BODY_SIZE, BODY_LEADING = "Helvetica", "Helvetica-Bold", 11.0, 5.0


@dataclass
class Line:
    text: str
    x: float  # mm from left
    baseline: float  # mm from top
    font: str = BODY_FONT
    size: float = BODY_SIZE
    page: int = 1


def width_mm(text: str, font: str, size: float) -> float:
    return stringWidth(text, font, size) / mm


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


def layout(letter: dict) -> list[Line]:
    sender, recipient = letter["sender"], letter["recipient"]
    out: list[Line] = []

    # Letterhead: sender block top right, above the window (y < 45 mm)
    head = [sender.get("name", ""), sender.get("street", ""), f"{sender.get('zip', '')} {sender.get('city', '')}".strip()]
    head += [sender.get(k, "") for k in ("phone", "email", "web")]
    baseline = 15.0
    for i, text in enumerate(t for t in head if t):
        font = BOLD_FONT if i == 0 else BODY_FONT
        size = 12.0 if i == 0 else 8.5
        out.append(Line(text, RIGHT - width_mm(text, font, size), baseline, font, size))
        baseline += 5.0 if i == 0 else 3.8
    if baseline > WINDOW_TOP - 2:
        raise ValueError("Letterhead too long: at most name, street, city and three contact lines.")

    out += layout_address(sender, recipient)

    # Info block right of the window
    info = list(letter.get("info", []))
    info.append(["Datum" if letter.get("language", "de") == "de" else "Date", letter["date"]])
    baseline = INFO_TOP + 3.0
    for label, value in info:
        out.append(Line(f"{label}:", INFO_LEFT, baseline, BODY_FONT, 8.5))
        out.append(Line(str(value), INFO_LEFT + 25.0, baseline, BODY_FONT, 8.5))
        baseline += 4.2
    if baseline > WINDOW_BOTTOM + 3:
        raise ValueError("Info block too long: at most 8 entries including the date.")

    # Subject, salutation, body, closing
    page, y = 1, SUBJECT_TOP + 4.0
    max_w = RIGHT - LEFT

    def emit(text: str, font: str = BODY_FONT, size: float = BODY_SIZE) -> None:
        nonlocal page, y
        if y > BODY_BOTTOM:
            page, y = page + 1, FOLLOW_PAGE_TOP + 4.0
        out.append(Line(text, LEFT, y, font, size, page))
        y += BODY_LEADING

    for text in wrap(letter["subject"], BOLD_FONT, BODY_SIZE, max_w):
        emit(text, BOLD_FONT)
    y += BODY_LEADING
    emit(letter.get("salutation", "Sehr geehrte Damen und Herren,"))
    y += BODY_LEADING * 0.6
    for paragraph in letter["body"]:
        for text in wrap(paragraph, BODY_FONT, BODY_SIZE, max_w):
            emit(text)
        y += BODY_LEADING * 0.6
    y += BODY_LEADING * 0.4
    emit(letter.get("closing", "Mit freundlichen Grüßen"))
    y += BODY_LEADING * 3  # room for a handwritten signature
    emit(letter.get("signature", sender.get("name", "")))
    return out


def render(letter: dict, path: Path) -> int:
    lines = layout(letter)
    # shortcut: the 14 standard PDF fonts only cover Windows-1252; embed a TTF if letters need other scripts
    for line in lines:
        try:
            line.text.encode("cp1252")
        except UnicodeEncodeError:
            raise ValueError(f"Character outside Windows-1252 in {line.text!r}; replace it.") from None
    pages = max(line.page for line in lines)
    pdf = canvas.Canvas(str(path), pagesize=A4, pageCompression=1)
    pdf.setTitle(letter["subject"])
    pdf.setAuthor(letter["sender"].get("name", ""))
    for page in range(1, pages + 1):
        for line in (ln for ln in lines if ln.page == page):
            pdf.setFont(line.font, line.size)
            pdf.drawString(line.x * mm, (PAGE_H_MM - line.baseline) * mm, line.text)
        if pages > 1:
            label = f"Seite {page} von {pages}" if letter.get("language", "de") == "de" else f"Page {page} of {pages}"
            pdf.setFont(BODY_FONT, 8)
            pdf.drawRightString(RIGHT * mm, (PAGE_H_MM - FOOTER_BASELINE) * mm, label)
        pdf.showPage()
    pdf.save()
    return pages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", type=Path, help="letter as JSON (see ../assets/example-letter.json)")
    parser.add_argument("output", type=Path, help="PDF file to write")
    parser.add_argument("--base64", action="store_true", help="also print the PDF as Base64 for send_letter(pdfBase64)")
    args = parser.parse_args()
    try:
        letter = json.loads(args.input.read_text(encoding="utf-8"))
        pages = render(letter, args.output)
    except (KeyError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"{args.output} ({pages} page{'s' if pages > 1 else ''})", file=sys.stderr)
    if args.base64:
        print(base64.b64encode(args.output.read_bytes()).decode("ascii"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
