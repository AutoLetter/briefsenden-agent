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
import io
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
AIRS, AIR_LIMIT = (1.0, 1.3, 1.6, 1.9, 2.2), 195.0  # spacing steps for short letters; mm from the top
LIST_INDENT = 5.0
TABLE_SIZE, TABLE_LEADING, TABLE_ROW_GAP, CELL_PAD = 9.5, 4.4, 4.0, 3.0
TEXT, MUTED, LIGHT, DEFAULT_ACCENT = "#111827", "#4B5563", "#D1D5DB", "#1F2937"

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


def wrap_rich(text: str, regular: str, bold: str, size: float, max_mm: float) -> list[list[tuple[str, str]]]:
    """Wrap a paragraph in which **parts** are bold. Each line is a list of (text, font) runs."""
    if "**" not in text:
        return [[(line, regular)] if line else [] for line in wrap(text, regular, size, max_mm)]
    space, result = width_mm(" ", regular, size), []
    for source in text.split("\n"):
        if source.count("**") % 2:
            raise ValueError(f"Unbalanced ** in {source!r}: bold parts need a closing **.")
        words, word = [], []  # a word is a list of runs: "**Nr.** 4711:" has bold and regular parts
        for i, part in enumerate(source.split("**")):
            for k, piece in enumerate(part.split(" ")):
                if k and word:
                    words.append(word)
                    word = []
                if piece:
                    word.append((piece, bold if i % 2 else regular))
        if word:
            words.append(word)
        lines, current, used = [], [], 0.0
        for word in words:
            w = sum(width_mm(t, f, size) for t, f in word)
            if current and used + space + w > max_mm:
                lines.append(current)
                current, used = [], 0.0
            if current:  # a space inside a bold part stays bold
                current.append((" ", current[-1][1] if current[-1][1] == word[0][1] else regular))
                used += space
            current += word
            used += w
        lines.append(current)
        for line in lines:  # merge neighbouring runs of the same font
            merged: list[tuple[str, str]] = []
            for t, f in line:
                if merged and merged[-1][1] == f:
                    merged[-1] = (merged[-1][0] + t, f)
                else:
                    merged.append((t, f))
            result.append(merged)
    return result


STANDARD_FONTS = {"helvetica": ("Helvetica", "Helvetica-Bold"), "times": ("Times-Roman", "Times-Bold")}


def fonts_for(letter: dict) -> tuple[str, str]:
    """Regular and bold font of the letter: Inter (default), "Helvetica", "Times" or {"regular", "bold"} TTF files."""
    placeholders(letter)  # validates them
    font = letter.get("font", "Inter")
    if isinstance(font, dict):
        names = []
        for key in ("regular", "bold"):
            path = Path(font[key])
            if path.stem not in pdfmetrics.getRegisteredFontNames():
                try:
                    pdfmetrics.registerFont(TTFont(path.stem, path))
                except TTFError as error:
                    raise ValueError(f"Font {path.name} cannot be embedded: {error}") from None
            names.append(path.stem)
        return names[0], names[1]
    if font.lower() == "inter":
        return BODY_FONT, BOLD_FONT
    if font.lower() not in STANDARD_FONTS:
        raise ValueError(f"Unknown font {font!r}: use \"Inter\", \"Helvetica\", \"Times\" or "
                         "{\"regular\": \"file.ttf\", \"bold\": \"file-bold.ttf\"}.")
    return STANDARD_FONTS[font.lower()]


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


def layout_with_rules(letter: dict) -> tuple[list[Line], list[Shape]]:
    """Text lines of the letter (letterhead, address, info block, subject, body, closing, signature) and the
    rules of its tables."""
    sender, recipient = letter["sender"], letter.get("recipient")
    regular, bold = fonts_for(letter)
    accent = letter.get("accent", DEFAULT_ACCENT)
    out: list[Line] = []
    rules: list[Shape] = []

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

    page = y = 0

    def _body(air: float, lead: float) -> None:
        nonlocal page, y
        def new_page_if_full(height: float = 0.0) -> None:
            nonlocal page, y
            if y + height > BODY_BOTTOM:
                page, y = page + 1, FOLLOW_PAGE_TOP + 4.0

        def emit_runs(runs: list[tuple[str, str]], x: float = LEFT, marker: str = "", color: str = TEXT) -> None:
            nonlocal y
            new_page_if_full()
            if marker:
                out.append(Line(marker, LEFT, y, regular, BODY_SIZE, page, color))
            for text, font in runs:
                out.append(Line(text, x, y, font, BODY_SIZE, page, color))
                x += width_mm(text, font, BODY_SIZE)
            y += lead

        def emit(text: str, font: str = regular, color: str = TEXT) -> None:
            emit_runs([(text, font)], color=color)

        def table_row(row: list, font: str, widths: list[float], align: list[str], rule: tuple | None,
                      header: list | None) -> None:
            """One table row; on a page break the header row is repeated first."""
            nonlocal y
            last = len(widths) - 1
            xs = [LEFT + sum(widths[:i]) for i in range(len(widths))]
            inner = [widths[i] - (0 if i == last else CELL_PAD) for i in range(len(widths))]
            cells = [wrap(str(c), font, TABLE_SIZE, inner[i]) for i, c in enumerate(row)]
            height = max(len(c) for c in cells)
            if y + (height - 1) * TABLE_LEADING > BODY_BOTTOM:
                new_page_if_full(BODY_BOTTOM)
                if header:
                    table_row(header, bold, widths, align, (0.6, TEXT), None)
            for k in range(height):
                for i, lines in enumerate(cells):
                    if k < len(lines) and lines[k]:
                        right_aligned = align[i] == "right"
                        x = xs[i] + inner[i] - width_mm(lines[k], font, TABLE_SIZE) if right_aligned else xs[i]
                        out.append(Line(lines[k], x, y, font, TABLE_SIZE, page))
                y += TABLE_LEADING
            if rule:
                rule_y = y - TABLE_LEADING + 2.0
                rules.append(Shape("rule", page, LEFT, rule_y, LEFT + sum(widths), rule_y, {"width": rule[0], "color": rule[1]}))
                y = rule_y + TABLE_ROW_GAP

        def table_block(table: dict) -> None:
            widths, align = table_columns(table, bold)
            columns, rows, total = table["columns"], table.get("rows", []), table.get("total")
            header_align = [a if rows else "left" for a in align]
            table_row(columns, bold, widths, header_align, (0.6, TEXT), None)
            for i, row in enumerate(rows):
                closing_rule = (0.6, TEXT) if total and i == len(rows) - 1 else (0.25, LIGHT)
                table_row(row, regular, widths, align, closing_rule, columns)
            if total:
                table_row(total, bold, widths, align, None, columns)

        if letter.get("subject"):
            for text in wrap(letter["subject"], bold, BODY_SIZE, width):
                emit(text, bold)
            y += lead * 2  # DIN 5008: two blank lines after the subject
        emit(letter.get("salutation", "Sehr geehrte Damen und Herren,"))
        y += lead * 0.6 * air
        for block in letter["body"]:
            if isinstance(block, str):
                for runs in wrap_rich(block, regular, bold, BODY_SIZE, width):
                    emit_runs(runs)
            elif "heading" in block:
                y += lead * 0.3
                new_page_if_full(lead * 1.5)  # keep a heading with the line after it
                for text in wrap(block["heading"], bold, BODY_SIZE, width):
                    emit(text, bold, accent)
                y -= lead * 0.6
            elif "bullets" in block or "numbered" in block:
                items = block.get("bullets") or block.get("numbered")
                for i, item in enumerate(items, 1):
                    marker = "•" if "bullets" in block else f"{i}."
                    for j, runs in enumerate(wrap_rich(item, regular, bold, BODY_SIZE, width - LIST_INDENT)):
                        emit_runs(runs, LEFT + LIST_INDENT, marker if j == 0 else "")
                    y += lead * 0.2
                y -= lead * 0.2
            elif "table" in block:
                table_block(block["table"])
            else:
                raise ValueError(f"Unknown body block {block!r}: use a string, heading, bullets, numbered or table.")
            y += lead * 0.6 * air
        y += lead * 0.4 * air
        new_page_if_full(lead * 4)  # closing and signature stay on one page
        emit(letter.get("closing", "Mit freundlichen Grüßen"))
        y += lead * (3 + air - 1)  # room for a handwritten signature
        emit(letter.get("signature", sender.get("name", "")))

        if enclosures := letter.get("enclosures"):  # DIN 5008: "Anlage(n)" below the signature
            y += lead
            de = letter.get("language", "de") == "de"
            label = ("Anlage" if de else "Enclosure") + ("" if len(enclosures) == 1 else ("n" if de else "s"))
            emit(label, bold)
            for item in enclosures:
                for text in wrap(item if isinstance(item, str) else item["title"], regular, BODY_SIZE, width):
                    emit(text)

    # Subject (optional, e.g. not in private letters), salutation, body, closing.
    # Short one-page letters get more air (paragraph gaps, a little leading) instead of ending in the upper half
    # of an empty page: the largest step of AIRS that still ends on page 1 above AIR_LIMIT wins.
    width = RIGHT - LEFT
    head_lines, head_rules = len(out), len(rules)

    def attempt(air: float) -> bool:
        nonlocal page, y
        del out[head_lines:], rules[head_rules:]
        page, y = 1, SUBJECT_TOP + 4.0
        _body(air, BODY_LEADING * min(air, 1.12))
        return page == 1 and y <= AIR_LIMIT

    best = AIRS[0]
    if attempt(best):
        for air in AIRS[1:]:
            if not attempt(air):
                break
            best = air
    attempt(best)
    return out, rules


def layout(letter: dict) -> list[Line]:
    """Text lines of the letter: letterhead, address, info block, subject, body, closing, signature."""
    return layout_with_rules(letter)[0]


def numeric(text: str) -> bool:
    """Amounts, quantities, percentages: right-aligned in tables."""
    return bool(re.fullmatch(r"[-+–]?\s*[\d.,\s]*\d[\d.,\s]*\s*(€|EUR|%|Stk\.?|h|kg|m²|m|Std\.?)?", text.strip()))


def table_columns(table: dict, bold: str) -> tuple[list[float], list[str]]:
    """Column widths in mm and alignment. Without `widths` the first column takes what the others leave."""
    columns, rows, total = table["columns"], table.get("rows", []), table.get("total")
    every = [columns] + rows + ([total] if total else [])
    if any(len(row) != len(columns) for row in every):
        raise ValueError(f"Table: every row and the total need {len(columns)} cells, like the columns {columns}.")
    align = table.get("align") or [
        "right" if i and any(str(r[i]).strip() for r in rows) and all(numeric(str(r[i])) for r in rows if str(r[i]).strip())
        else "left" for i in range(len(columns))]
    width = RIGHT - LEFT
    widths = table.get("widths")
    if not widths:
        natural = [min(max(width_mm(str(r[i]), bold, TABLE_SIZE) for r in every) + CELL_PAD + 1, 60.0)
                   for i in range(1, len(columns))]
        widths = [width - sum(natural)] + natural if width - sum(natural) >= 35 else [width / len(columns)] * len(columns)
    if len(widths) != len(columns) or sum(widths) > width + 0.1:
        raise ValueError(f"Table: {len(columns)} widths of at most {width:.0f} mm in total needed, got {widths}.")
    return [float(w) for w in widths], align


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


def shapes(letter: dict, lines: list[Line], table_rules: list[Shape] = ()) -> list[Shape]:
    """Rules, logo and QR codes. Raises if a QR code would cover text, other shapes or a restricted zone."""
    pages = max(line.page for line in lines)
    accent = letter.get("accent", DEFAULT_ACCENT)
    out = [Shape("rule", 1, LEFT, LETTERHEAD_RULE, RIGHT, LETTERHEAD_RULE, {"color": accent, "width": 0.8})]
    out += table_rules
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
        if not isinstance(pdfmetrics.getFont(line.font), TTFont):  # standard PDF font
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
    """Write the letter, then append the PDF files of `enclosures`. Returns the total page count."""
    body, table_rules = layout_with_rules(letter)
    pages = max(line.page for line in body)
    lines = body + footer_lines(letter, pages)
    print(report(body, letter), file=sys.stderr)  # before the checks: helps to place a QR code that was rejected
    check_glyphs(lines)
    drawn = shapes(letter, lines, table_rules)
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
    return pages + append_enclosures(letter, path)


def append_enclosures(letter: dict, path: Path) -> int:
    """Append enclosures that have a `file` (PDF) behind the letter. Returns the number of pages added."""
    files = [Path(e["file"]) for e in letter.get("enclosures", []) if isinstance(e, dict) and e.get("file")]
    if not files:
        return 0
    from pypdf import PdfReader, PdfWriter  # only needed for enclosures: pip install pypdf

    writer, added = PdfWriter(clone_from=io.BytesIO(path.read_bytes())), 0  # path is overwritten below
    for file in files:
        for page in PdfReader(file).pages:
            w, h = float(page.mediabox.width) / mm, float(page.mediabox.height) / mm
            if abs(w - PAGE_W_MM) > 1 or abs(h - PAGE_H_MM) > 1:
                print(f"note: {file.name} has a {w:.0f} x {h:.0f} mm page, not A4: send with fitToA4: true",
                      file=sys.stderr)
            writer.add_page(page)
            added += 1
    with path.open("wb") as out:
        writer.write(out)
    return added


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", type=Path, help="letter as JSON (see ../assets/example-letter.json)")
    parser.add_argument("output", type=Path, help="PDF file to write")
    parser.add_argument("--base64", action="store_true", help="fallback only: also print the PDF as Base64 for send_letter(pdfBase64); prefer create_upload")
    args = parser.parse_args()
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # letter text in messages, also on Windows consoles
    try:
        letter = json.loads(args.input.read_text(encoding="utf-8"))
        here = args.input.parent  # file paths in the JSON are relative to it
        if letter.get("logo"):
            letter["logo"] = str((here / letter["logo"]).resolve())
        if isinstance(letter.get("font"), dict):
            letter["font"] = {k: str((here / v).resolve()) for k, v in letter["font"].items()}
        for enclosure in letter.get("enclosures", []):
            if isinstance(enclosure, dict) and enclosure.get("file"):
                enclosure["file"] = str((here / enclosure["file"]).resolve())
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
