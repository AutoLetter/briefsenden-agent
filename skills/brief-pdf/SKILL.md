---
name: brief-pdf
description: Write a postal letter (German DIN 5008 or English) and render it as a modern, professional A4 PDF whose address sits exactly in the window of the envelope used by briefsenden.com. Finds the postal address of a company, authority or website when the user only names it, writes a personal salutation, picks the right tone, adds QR codes for links, and builds mail-merge templates with briefsenden.com placeholders ({{Anrede}}, {{Vorname}} …). Use whenever the user wants to write, draft or create a letter, Brief, Kündigung, Widerspruch, Mahnung, Beschwerde, Anschreiben, Serienbrief or any letter to a company, office or person, even if they only say "schreib an Vodafone" or "letter to example.com", and prefer it over a generic PDF skill for anything that goes by post.
license: MIT
---

# Letter PDF (DIN 5008) for briefsenden.com

Creates a one- or multi-page A4 PDF letter. The recipient address sits exactly where briefsenden.com reads
it and where the window envelope shows it. Send the result with the `briefsenden` skill (preview, confirm,
send with `addressInPdf: true`).

## Workflow

1. **Collect the content.** Sender (name, street, postcode, city; optional phone, e-mail, web), recipient,
   date, subject, salutation, body, closing, signature name. Ask for anything missing. Never invent
   addresses, customer numbers, contract numbers or deadlines.
2. **Find the recipient** if the user only names a company, authority or website (see below).
3. **Write the text** in the right tone (see below). German by default (`"language": "de"`), English if the
   user writes English (`"language": "en"`). Date: today, unless the user wants another.
4. **Show the draft** (recipient, subject, salutation, body) and let the user confirm or correct it.
5. **Render the PDF** with the bundled script (Python with reportlab):

   ```bash
   pip install reportlab   # once, if missing
   python scripts/brief_pdf.py letter.json brief.pdf
   ```

   It prints where the text, closing and signature ended up (stderr). It refuses layouts that break the
   address window or let a QR code cover text, with a clear error: fix the input, never move the address.
6. **Look at the result** if you can render or view the PDF, especially with logo, footer or QR code.
7. **Hand over** the PDF (file or download). To send it, use the `briefsenden` skill.

No Python? Build the PDF with any tool you have (HTML/CSS to PDF, LaTeX, Typst, a PDF library) and follow
the measurements in `references/layout.md` exactly. Use real text, not an image of text: briefsenden.com
reads the address from the PDF text layer.

## Finding the recipient address

When the user names a company, authority or website but no address, find it and **propose** it; never put an
address into a letter the user has not confirmed.

1. **Address book first.** If the `list_addresses` tool of briefsenden.com is available, search it
   (`search` with the name). A saved address wins over anything from the web.
2. **Address for the purpose.** Search the web for an address meant for this kind of letter: the
   cancellation address (Kündigung), the data protection officer or privacy contact (DSGVO-Auskunft,
   Löschung), the objection or appeal address of an authority (Widerspruch, often a Postfach), the
   complaints department. Companies often name these on their contact, cancellation or privacy page.
3. **Imprint.** Otherwise the postal address from the imprint (Impressum; German websites must have one).
   Take the legal entity name as line 1 (e.g. "Vodafone GmbH", not "Vodafone").
4. **Show the proposal with its source URL** and let the user confirm it. If sources disagree, show both.
5. **Nothing found** or no web search available: ask the user.

Only look up companies, authorities and organisations. Never search the web for private persons' addresses:
ask the user for them. If the page names a contact person for the purpose (e.g. the data protection
officer), suggest addressing the letter to them: second recipient line "z. Hd. Frau Dr. Anna Weber" or
"Datenschutzbeauftragter".

## Salutation

- **Contact person known:** "Sehr geehrte Frau Dr. Weber," / "Sehr geehrter Herr Weber," (English: "Dear
  Dr Weber,"). Only Dr. and Prof. go into the salutation, other titles not.
- **Gender unknown:** do not guess it from the first name. Ask the user; if they do not know, write
  "Guten Tag Anna Weber," (English: "Dear Anna Weber,").
- **No contact person:** "Sehr geehrte Damen und Herren," (English: "Dear Sir or Madam,").
- **Private letters:** as the user addresses the person ("Liebe Oma,", "Hallo Jonas,").
- German: the salutation ends with a comma and the body starts in lower case.

## Tone

Match the tone to the purpose and to how the user writes. A letter is usually read by a stranger who has to
act on it: put the request in the first paragraph, keep it to one page if possible.

| Letter | Tone and content |
|--------|------------------|
| Authority, objection (Widerspruch), appeal | Formal and factual. Reference number (Aktenzeichen) and date of the notice in the info block, clear request, reason, deadline if any. No emotions, no threats. |
| Cancellation (Kündigung) | Short and firm: contract or customer number, "fristgerecht zum …" or "zum nächstmöglichen Zeitpunkt", ask for written confirmation. No reasons needed. |
| Reminder (Mahnung), complaint | Polite but firm, matching the stage: friendly reminder first, then a deadline with a concrete date, then announced consequences. Facts and amounts, no accusations. |
| Application, cover letter | Confident and personal, concrete about what the user offers. No filler phrases. |
| Business letter to a customer or partner | Friendly and professional, the user's voice. |
| Private (congratulation, condolence, thanks, family) | Warm and personal, in the user's own words. No subject line, closing like "Herzliche Grüße" or "Alles Liebe". |

Legally relevant letters (cancellation, objection, reminder with deadline, setting a deadline): name the
latest day the letter should be sent so it arrives in time (post in Germany usually takes 1–3 working days),
and mention that the `briefsenden` skill can send it as registered mail for proof.

## Design

The script gives every letter a clean, modern look: Inter typeface, sender name in the accent colour, contact
details below it, a thin accent rule, info block with muted labels. You decide which of these options fit
the letter; keep private letters plain.

| Field | Use |
|-------|-----|
| `accent` | Hex colour for sender name and rule, default `#1F2937` (dark grey). Use the user's brand colour if they have one. Colour only prints with `color: COLOR` on sending (costs more); dark colours also look intended in black and white. |
| `logo` | PNG or JPG file, path relative to the JSON. Placed top right, max. 50 × 20 mm. Only if the user provides one. |
| `footer` | Up to 3 columns, each up to 3 lines separated by `\n` (e.g. address, contact, bank details). For business letters; every page. |
| `subject` | Optional. Leave it out for private letters. |
| `info` | Pairs `[label, value]` right of the address (customer number, reference, "Ihr Zeichen"). Max. 7 plus the date. |

The address field (return line and recipient) always stays in Helvetica 9 pt: briefsenden.com reads and
reprints it.

## QR codes

Add a QR code when the letter points to a link the reader should open (payment page, appointment booking,
online form, document, website). Field `qr`: a list of
`{"url": "https://…", "x_mm": 150, "y_mm": 145, "size_mm": 22, "page": 1}` (top-left corner in mm from the
top-left page corner; `size_mm` 15–50, default 22; `page` default 1).

You choose the position. Good places: right of the closing and signature, or in the free space right of a
short paragraph. Render once without the QR code, read the positions the script prints, then place it.
Keep in mind:

- Never in the address field of page 1 (23–115 × 45–90 mm), the 2.05 mm border, or the left 12 mm below
  90 mm; not on text, logo, rules or footer. The script checks this and tells you what is in the way.
- At least 20 mm for long URLs; shorter URLs scan better.
- **Mention it in the text** next to or before the code, by default with a hint to scan it and the URL in
  readable form for people who cannot scan: "Scannen Sie den QR-Code oder öffnen Sie
  www.example.de/termin, um einen Termin zu buchen."

## Mail merge (Serienbrief)

Same letter to many recipients: read `references/serienbrief.md`. Short version: up to about 20 recipients,
render one PDF per recipient and send them with the `briefsenden` skill one by one. More recipients: render
one template without `recipient` that uses briefsenden.com placeholders (`{{Anrede}}`, `{{Vorname}}`,
`{{Name}}`, `{{Firma}}`, `{{Datum}}` …), and the user uploads it with a CSV list in the mail-merge function
on briefsenden.com. The script rejects unknown placeholders, because they would be printed as they are.

## Rules for the address field (do not change)

- Recipient lines: x = 25 mm, between 70 mm and 90 mm from the top edge, 9 pt, at most 5 lines including
  postcode/city and (outside Germany) the country in capitals as last line.
- Return line (sender in one line, 6 pt) at 49 mm, inside the window above the franking zone.
- **50.5–69 mm inside the window must stay empty** (franking zone, letters with content there are rejected).
- Nothing else on page 1 in the area 23–115 mm × 45–90 mm. The info block (date, references) starts at
  x = 125 mm.
- Never print within 2.05 mm of any page edge, and nothing in the left 12 mm below 90 mm.

Details, all coordinates and the reasons: `references/layout.md`. Input format: `assets/example-letter.json`.
