---
name: brief-pdf
description: Write a German business letter (DIN 5008, form B) and render it as an A4 PDF whose address field fits the window envelope used by briefsenden.com and Deutsche Post. Use when the user wants to write, draft or create a letter, Brief, Kündigung, Widerspruch, Mahnung, Anschreiben or any postal letter as PDF, especially before sending it with briefsenden.com.
license: MIT
---

# Letter PDF (DIN 5008) for briefsenden.com

Creates a one- or multi-page A4 PDF letter. The recipient address sits exactly where briefsenden.com reads
it and where the window envelope shows it. Send the result with the `briefsenden` skill
(`send_letter` with `addressInPdf: true`).

## Workflow

1. **Collect the content.** Sender (name, street, postcode, city; optional phone, e-mail), recipient (up to
   three name lines, street, postcode, city, country), date, subject, salutation, body paragraphs, closing,
   signature name. Ask for anything missing. Never invent addresses, customer numbers or deadlines.
2. **Write the text.** German by default (`"language": "de"`), English if the user writes English
   (`"language": "en"`). Subject without the word "Betreff". Salutation ends with a comma, the body then
   starts in lower case (German). Keep it factual and short; a letter rarely needs more than one page.
3. **Show the draft** (subject, address, body) and let the user confirm or correct it before rendering.
4. **Render the PDF** with the bundled script if Python is available:

   ```bash
   pip install reportlab   # once, if missing
   python scripts/brief_pdf.py letter.json brief.pdf
   ```

   `letter.json` follows `assets/example-letter.json`. The script refuses layouts that would break the
   address window (more than 5 address lines, too wide lines, characters outside Windows-1252) with a clear
   error: fix the input, never move the address.
5. **No Python?** Build the PDF with any tool you have (HTML/CSS printed to PDF, LaTeX, Typst, a PDF
   library) and follow the measurements in `references/layout.md` exactly. Use real text, not an image
   of text: briefsenden.com reads the address from the PDF text layer.
6. **Hand over** the PDF to the user (file or download). To send it, use the `briefsenden` skill.

## Rules for the address field (do not change)

- Recipient lines: x = 25 mm, between 70 mm and 90 mm from the top edge, 9 pt, at most 5 lines including
  postcode/city and (outside Germany) the country in capitals as last line.
- Return line (sender in one line, 6 pt) at 49 mm, inside the window above the franking zone.
- **50.5–69 mm inside the window must stay empty** (franking zone, Deutsche Post rejects content there).
- Nothing else on page 1 in the area 23–115 mm × 45–90 mm. The info block (date, references) starts at
  x = 125 mm.
- Never print within 2.05 mm of any page edge, and nothing in the left 12 mm below 90 mm.

Details, all coordinates and the reasons: `references/layout.md`.
