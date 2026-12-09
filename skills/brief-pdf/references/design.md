# Design: occasions, wishes, free-form documents

## Defaults per occasion

Pick these without asking; the user can change any of them in one sentence.

| Occasion | font | accent | Elements |
|----------|------|--------|----------|
| Private letter | Inter | `#6B7280` (soft grey) | no subject, no info block, no footer |
| Cancellation, objection, authority | Inter | `#1F2937` | subject, `info` with customer number / Aktenzeichen, enclosures if there is a notice |
| Very formal or traditional (law firm, condolence from a company) | Times | `#111827` | subject, generous spacing, no colour |
| Business letter, offer | Inter or the company font | brand colour | logo, footer with address · contact · bank/tax |
| Invoice | Inter | brand colour | `info` with invoice and customer number and service date, table with total, payment deadline in **bold**, footer with bank details and VAT ID, optional QR code to a payment link |
| Application | Inter | `#1E3A8A` or the user's colour | subject "Bewerbung als …", enclosures (Lebenslauf, Zeugnisse) |

Good letters keep: one typeface, one accent colour, the body left-aligned (no justified text), at most one
level of headings, short paragraphs (3–5 lines), dates in one format, amounts with two decimals and the
currency (`1.250,00 €` in German).

**Make the key facts easy to find.** Set the two or three things the reader has to act on in `**bold**` in the
body: the reference they file it under (Mitglieds-, Kunden-, Vertrags-, Rechnungsnummer, Aktenzeichen), the
amount, the deadline or date ("**zum nächstmöglichen Zeitpunkt**", "bis zum **23. Dezember 2026**"). Bold only
those words, never whole sentences, and nothing in the salutation; no underlining (looks like a link) and no
italics for facts. If the user asks to highlight something else (a name, a product), do it the same way.

## Wishes in plain words

| The user says | Change |
|---------------|--------|
| "in unserer Firmenfarbe", "in Blau" | `accent` (ask for the hex code only if the colour is not clear; offer 3 matching shades as choices) |
| "mit Logo" | `logo` (file from the user) |
| "klassischer", "seriöser" | `font: "Times"`, darker `accent` |
| "moderner" | `font: "Inter"`, `accent` in a calm colour, headings instead of long paragraphs |
| "übersichtlicher" | `heading` blocks, `bullets`, a `table` for figures, shorter paragraphs |
| "auf eine Seite" | shorten the text first, merge short paragraphs, fewer `info` entries; never shrink the address field |
| "freundlicher" / "bestimmter" | rewrite the body in that tone, keep facts and deadlines |
| "auf Englisch" | `language: "en"`, translate all text, English salutation and closing, English date |
| "Anlage beifügen" | `enclosures` with `title` and `file` |
| "Zahlungslink / Terminlink" | `qr` plus the readable URL in the text |
| "Bankverbindung unten" | `footer` column |
| "Unterschrift" | Leave room (the script does); a scanned signature image needs an adapted script |

## Body block examples

```json
"body": [
  "vielen Dank für Ihren Auftrag. Wir berechnen Ihnen:",
  {"table": {
    "columns": ["Leistung", "Menge", "Einzelpreis", "Betrag"],
    "rows": [["Wände streichen", "62 m²", "12,50 €", "775,00 €"],
             ["Türzargen lackieren", "4 Stk.", "45,00 €", "180,00 €"]],
    "total": ["Gesamtbetrag inkl. 19 % MwSt.", "", "", "955,00 €"]}},
  {"heading": "Zahlung"},
  "Bitte überweisen Sie **955,00 €** bis zum **23. Dezember 2026**.",
  {"bullets": ["Arbeitslohn nach § 35a EStG: **720,00 €**", "Gewährleistung: 5 Jahre"]},
  {"numbered": ["Formular ausfüllen", "unterschreiben", "zurücksenden"]}
]
```

Without `widths`, the first column takes the space the others leave; give `widths` in mm (sum ≤ 165) for
special layouts.

## Free-form documents

For designs the script does not cover (flyer, certificate, newsletter, a form with fields), use any tool that
writes real text into the PDF: HTML/CSS to PDF (WeasyPrint, headless Chromium with `@page { size: A4 }`),
Typst, LaTeX, ReportLab platypus. Design like a professional: a clear grid, one or two typefaces, a limited
palette, enough white space, real hierarchy (size and weight, not underlining).

If it goes by post:

- **Behind a cover letter** (recommended): render the letter with `brief_pdf.py` and attach the document as
  `enclosures: [{"title": "…", "file": "document.pdf"}]`. The address goes in the letter's window and the
  document keeps its full design.
- **On its own:** keep page 1's address field (23–115 × 45–90 mm) free, or put the address there exactly as in
  `layout.md`. briefsenden.com covers that area white and prints the address there. Keep the 2.05 mm border
  and the left 12 mm below 90 mm free on every page (covered white).

Then run `check_pdf.py` and look at the images like for any letter.

**Not going by post** (a notice, a flyer to print at home): the postal zones do not apply, so do not run
`check_pdf.py` and do not mention franking zone or address window. Render the pages to PNG (PyMuPDF,
`pdftoppm`) and check them against the visual checklist instead; for a document read from a distance, check
the type sizes too (≥ 14 pt body, ≥ 30 pt title from 2 m). Offer sending by post only if the user's request
hints at it.

## Visual checklist

- Address readable in the window, nothing in the red franking zone of `page-1-zones.png` (letters only).
- Key facts (reference number, amount, deadline) in bold and easy to spot; no large empty area at the bottom of
  a short letter (the script spreads short letters; if not, shorten nothing, just check it looks balanced).
- Text, table and footer aligned to the same left edge (25 mm); nothing runs into the footer.
- No heading alone at the bottom of a page, no signature alone on the last page (shorten or tighten).
- Tables: header clear, amounts right-aligned, total visible.
- Umlauts, €, dashes render; no `**`, `{{…}}` or `TODO` left in the text.
- Facts add up: sums and VAT recomputed, IBAN checksum valid, dates and deadlines plausible.
- Colours look intended in black and white if the letter will be printed in black and white.
