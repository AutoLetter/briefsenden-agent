# Layout of a briefsenden.com letter (A4, DIN 5008 form B)

All values in millimetres, origin at the **top left** corner of an upright A4 page (210 × 297 mm).
They match the print pipeline of briefsenden.com (window envelope DIN lang / C6/5, Deutsche Post E-POST).
Use them with any PDF tool when `scripts/brief_pdf.py` cannot run.

## Page 1

| Area | x from | x to | y from | y to | Content |
|------|-------:|-----:|-------:|-----:|---------|
| Letterhead | 25 | 190 | 10 | 43 | sender name and contact, free design |
| Address window | 23 | 103 | 45 | 90 | only return line and recipient |
| Return line | 25 | 101 | 46 | 50 | sender in one line, 6 pt, baseline at 49 |
| **Franking zone (DVF)** | 23 | 108 | 50.5 | 69 | **must stay empty** |
| Recipient | 25 | 101 | 70 | 90 | max. 5 lines, 9 pt, line spacing 3.9 mm |
| Info block | 125 | 190 | 50 | 90 | date, customer number, references |
| Subject | 25 | 190 | 98.5 | | bold |
| Body | 25 | 190 | ~110 | 270 | 11 pt, line spacing 5 mm |
| Page number | | 190 | 282 | 287 | only if more than one page |

## Following pages

Body from y = 25 to 270, x = 25 to 190. No address, no franking zone.

## Zones that must stay empty on every page

| Zone | x | y | Why |
|------|---|---|-----|
| Border | 2.05 mm along every edge | | covered white before printing |
| Left strip | 0–12 | 90–297 | covered white (Deutsche Post sorting marks) |

Content in these zones is covered white or makes Deutsche Post reject the letter (error E302 for the
franking zone).

## Recipient lines (DIN 5008)

1. Company or name (line 1), optional department or contact person (lines 2–3)
2. Street and house number, or "Postfach 12 34"
3. Postcode and city (`80331 München`)
4. Country in capitals, only outside Germany (`ÖSTERREICH`)

At most 5 lines in total and each line at most about 76 mm wide in 9 pt Helvetica (about 45 characters).
No blank lines inside the block. No "Herrn"/"Frau" line of its own; put it before the name if wanted.

## How briefsenden.com uses it

With `addressInPdf: true`, briefsenden.com reads the recipient from the window, removes that text and
prints the address and return line again in its own position. It also covers the address field of page 1
white before upload. Content placed elsewhere in 23–115 × 45–90 mm on page 1 is therefore lost, content in
the franking zone or the border would be rejected or covered.

Without `addressInPdf`, pass the recipient fields to `send_letter`; the address in the PDF is then
covered and replaced. Either way the layout above is safe.

## Fonts

Use real text (not an image) so the address can be read. Standard PDF fonts (Helvetica, Times, Courier)
cover German characters (ä, ö, ü, ß, €). For other scripts embed a TrueType font.
