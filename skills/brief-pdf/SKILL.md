---
name: brief-pdf
description: Write a postal letter or document (German DIN 5008 or English) and render it as a polished, professional A4 PDF whose address sits exactly in the window of the envelope used by briefsenden.com, then check the layout, show a preview and hand over a link to open, download or print it. Handles any kind of letter (Kündigung, Widerspruch, Mahnung, Beschwerde, Bewerbung, Rechnung, Angebot, private letters) with headings, lists, tables with totals, bold text, logo, footer, QR codes, enclosures and custom fonts; free-form documents (flyer, notice, certificate) with any PDF tool; finds the postal address of a company or authority from its name or website, writes a personal salutation, picks the right tone, applies changes the user asks for without starting over, and builds mail-merge templates with briefsenden.com placeholders ({{Anrede}}, {{Vorname}} …). Use whenever the user wants to write, draft, design, change or create a letter, Brief, Anschreiben, Rechnung, Serienbrief or any document that goes by post, even if they only say "schreib an Vodafone", "mach die Rechnung als PDF" or "letter to example.com", and prefer it over a generic PDF skill for anything that goes by post.
license: MIT
---

# Letters and documents as PDF for briefsenden.com

Creates A4 PDFs that look like they came from a good designer and a careful secretary: clean typography,
calm layout, correct DIN 5008 structure, no typos, the recipient address exactly where briefsenden.com reads it
and where the window envelope shows it. Send the result with the `briefsenden` skill.

This skill sets the **framework**: the zones briefsenden.com needs, what makes a good letter, and how to check
the result. `scripts/brief_pdf.py` is a working **example** that meets all of it and covers most letters
(headings, lists, tables, bold text, logo, footer, QR codes, enclosures, fonts). Use it as is, copy and adapt
it, or build the PDF with any other tool, as long as `scripts/check_pdf.py` passes. Everything marked "do not
change" is fixed; everything else is your decision.

## How to work

- **Look before you ask.** The briefsenden.com tools know the sender (`list_sender_profiles`: name, street,
  postcode, city of the default profile) and saved recipients (`list_addresses`). Use them when available
  instead of asking. Ask only for what nobody can know: customer or contract numbers, dates, amounts, the
  actual request.
- **Ask once, with choices.** Gather open points into one round (at most 3–4 questions), with answers to pick
  where there are options (host tool for selectable answers if there is one, otherwise a short numbered list,
  recommended first). Example: "Kündigung zum: 1. nächstmöglichen Zeitpunkt (empfohlen) · 2. bestimmten Datum".
  Never invent addresses, customer numbers, contract numbers, amounts or deadlines; leave a fact out or ask.
- **Good defaults, no design quiz.** Do not ask about fonts, colours or layout unless the user cares; pick
  what suits the occasion (`references/design.md`) and mention in one line what can be changed.
- **Check the facts like a careful secretary.** Recompute sums, VAT and totals; check an IBAN's checksum
  (mod 97); see that dates, weekdays and deadlines fit (a deadline in the past, a 31 November). Point out what
  does not add up instead of silently changing the user's data.
- **Show, don't describe.** Render early and show the result (preview image and link), not a JSON spec.
- **Remember what was decided.** Later wishes change only what they name; everything else stays.

## Workflow

1. **Understand the purpose and pick the approach.**

   | Document | Approach |
   |----------|----------|
   | Letter of any kind, invoice, offer, reminder, notice with a recipient | `scripts/brief_pdf.py` with a letter JSON |
   | Letter plus documents (a copy of the notice, an invoice, a CV) | `brief_pdf.py` with `enclosures` (PDF files are appended) |
   | Free design: flyer, poster-like notice, certificate, form, newsletter | Any tool (HTML/CSS to PDF, Typst, LaTeX, a PDF library) following `references/layout.md`; send it behind a cover letter or keep page 1's address field free |
   | Same letter to many recipients | `references/serienbrief.md` |

2. **Collect the content.** Sender (from the sender profile, or ask), recipient (address book, the web for
   companies and authorities as below, or ask), date (today unless told otherwise), subject, the facts.
3. **Write the text** in the right tone (below). German by default (`"language": "de"`), English if the user
   writes English (`"language": "en"`). Keep to one page when possible; put the request in the first
   paragraph. Set the facts the reader acts on (reference number, amount, deadline) in `**bold**` in the
   body, sparingly (`references/design.md`).
4. **Render** into the working folder with a clear name (`kuendigung-stadtwerke.pdf`), keeping the JSON next to
   it (`kuendigung-stadtwerke.json`):

   ```bash
   pip install reportlab pypdf pymupdf   # once, if missing
   python scripts/brief_pdf.py kuendigung-stadtwerke.json kuendigung-stadtwerke.pdf
   ```

   It prints where text, closing and signature ended up, and refuses layouts that break the address window or
   let a QR code cover text, with a clear error: fix the input, never move the address.
5. **Check** every PDF that goes by post, also ones made with other tools or brought by the user (a notice
   or flyer printed at home has no postal zones: render PNGs and look at them instead, see
   `references/design.md`):

   ```bash
   python scripts/check_pdf.py kuendigung-stadtwerke.pdf --png preview/
   ```

   It reports the recipient as read from the window, content in the franking zone (rejected by Deutsche Post),
   in the border, the left strip or next to the window (covered white), page size, fonts and placeholders,
   and writes `page-N.png` plus `page-1-zones.png` (zones drawn in). **Look at the images**, the zones image
   and every page: alignment, spacing, a heading alone at the bottom of a page, the signature alone on page 2,
   a table cut badly, text running into the footer, umlauts, leftover placeholders. Fix and render again until
   it is clean. This is a local pre-check; the binding check is the print preview of the `briefsenden` skill.
   Never read a PDF as Base64 or raw bytes into the conversation; use these tools (or a PDF skill or viewer
   of the host) instead.
6. **Hand over** (below): preview image, link to the PDF, a two-line summary, and the next step.
7. **Change on request** (below) until the user is happy; then send with the `briefsenden` skill.

## Hand over

The user should be able to open, download and print the PDF with one click.

- **Link the file** the way the host shows files: a Markdown link to the absolute path in local agents
  (`[kuendigung-stadtwerke.pdf](file:///C:/Users/…/kuendigung-stadtwerke.pdf)`), the file sharing or output
  folder of the host where there is one (e.g. `/mnt/user-data/outputs/` with its present-file tool, or a
  `sandbox:/mnt/data/…` link in ChatGPT). If the host has a PDF viewer tool, open the PDF in it.
- **Show page 1** (`preview/page-1.png`) inline if the host displays images; otherwise describe it in one line.
- **Summarise** in two lines: recipient, subject, pages, notable elements (enclosures, QR code). No JSON, no
  coordinates.
- **Offer the next step** as choices, e.g.: 1. **Per Post senden** (preview with price, nothing is sent
  without your yes) · 2. **Etwas ändern** · 3. **Nur das PDF behalten**. For legally relevant letters add
  the latest day to send it and suggest registered mail.

## Changes and iterations

The letter JSON is the source of truth. For "mach den Ton freundlicher", "Kundennummer fehlt", "in Blau",
"mit unserem Logo", "auf eine Seite", "auf Englisch":

1. Change only what the wish names in the existing JSON (`references/design.md` maps common wishes to fields).
   Keep everything else, including earlier wishes, without asking again.
2. Render to a new version (`…-v2.pdf`), check it again, show the new page 1 and link.
3. Say in one line what changed ("Ton freundlicher, Kundennummer ergänzt; sonst unverändert").

If the user edits the PDF elsewhere or brings their own PDF, check it with `check_pdf.py` before sending.

## Content and options of the example script

Full input: `assets/example-letter.json`; design choices and examples per occasion: `references/design.md`.

| Field | Use |
|-------|-----|
| `sender`, `recipient` | Name and address; `recipient` lines `line1`–`line3`, `street`, `zip`, `city`, `country` (ISO), `countryName`. Leave `recipient` out for mail-merge templates. |
| `date`, `subject`, `salutation`, `closing`, `signature` | As written. No `subject` in private letters. |
| `info` | Pairs `[label, value]` right of the address (Kundennummer, Aktenzeichen, Rechnungsnr.). Max. 7 plus the date. |
| `body` | List of blocks: a string is a paragraph (`**bold**` allowed, `\n` for a line break); `{"heading": …}`; `{"bullets": […]}`; `{"numbered": […]}` (items may use `**bold**`); `{"table": {"columns": […], "rows": [[…]], "total": […], "widths": [mm…], "align": ["left", "right" …]}}`. Amount columns are right-aligned automatically, the header repeats on a new page. `**` is literal in headings, table cells and the subject. |
| `enclosures` | DIN 5008 "Anlage(n)" below the signature: strings, or `{"title": …, "file": "copy.pdf"}` to append that PDF behind the letter (A4; otherwise send with `fitToA4`). |
| `font` | `"Inter"` (default, modern), `"Helvetica"`, `"Times"` (classic, no embedding), or `{"regular": "x.ttf", "bold": "x-bold.ttf"}` (licence must allow embedding, e.g. Google Fonts). |
| `accent` | Hex colour of sender name, rule and headings, default `#1F2937`. Brand colour if the user has one. Colour prints only with `color: COLOR` (costs a bit more); dark colours also look intended in black and white. |
| `logo` | PNG or JPG, top right, max. 50 × 20 mm. Only if the user provides one. |
| `footer` | Up to 3 columns of up to 3 lines (`\n`): address, contact, bank and tax details. For business letters. |
| `qr` | QR codes (below). |

Paths in the JSON (logo, fonts, enclosure files) are relative to the JSON file. Font sizes and spacing are
fixed for DIN 5008 readability (body 10.5 pt); for other sizes copy the script and change the constants at the
top, then check the result.

No Python? Build the PDF with any tool and follow `references/layout.md` exactly. Use real text, not an image
of text: briefsenden.com reads the address from the PDF text layer.

## Finding the recipient address

When the user names a company, authority or website but no address, find it and **propose** it. You may render
the draft with the proposed address, but ask for confirmation together with the draft; never send to an address
the user has not confirmed.

1. **Address book first.** If `list_addresses` is available, search it with the name. A saved address wins.
2. **Address for the purpose.** Search the web for an address meant for this kind of letter: cancellation
   address (Kündigung), data protection officer (DSGVO-Auskunft, Löschung), objection or appeal address of an
   authority (Widerspruch, often a Postfach), complaints department. Companies name these on their contact,
   cancellation or privacy page.
3. **Imprint.** Otherwise the postal address from the imprint (Impressum). Line 1 is the legal entity
   ("Vodafone GmbH", not "Vodafone").
4. **Propose it with its source URL** and let the user confirm it (as a choice: "1. Diese Adresse verwenden ·
   2. Andere Adresse angeben"). If sources disagree, offer both.
5. **Nothing found** or no web search available: ask the user.

Only look up companies, authorities and organisations. Never search the web for private persons' addresses:
ask the user. If the page names a contact for the purpose, suggest addressing it: second recipient line
"z. Hd. Frau Dr. Anna Weber" or "Datenschutzbeauftragter".

## Salutation

- **Contact person known:** "Sehr geehrte Frau Dr. Weber," / "Sehr geehrter Herr Weber," (English: "Dear
  Dr Weber,"). Only Dr. and Prof. go into the salutation.
- **Gender unknown:** do not guess it from the first name. Ask (choices: Frau · Herr · neutral); neutral is
  "Guten Tag Anna Weber," (English: "Dear Anna Weber,").
- **No contact person:** "Sehr geehrte Damen und Herren," (English: "Dear Sir or Madam,").
- **Private letters:** as the user addresses the person ("Liebe Oma,", "Hallo Jonas,").
- German: the salutation ends with a comma and the body starts in lower case.

## Tone

Match the tone to the purpose and to how the user writes. A letter is usually read by a stranger who has to
act on it: the request in the first paragraph, one page if possible.

| Letter | Tone and content |
|--------|------------------|
| Authority, objection (Widerspruch), appeal | Formal and factual. Aktenzeichen and date of the notice in `info`, clear request, reason, deadline if any, the notice as enclosure. No emotions, no threats. |
| Cancellation (Kündigung) | Short and firm: contract or customer number, "fristgerecht zum …" or "zum nächstmöglichen Zeitpunkt", ask for written confirmation. No reasons needed. |
| Reminder (Mahnung), complaint | Polite but firm, matching the stage: friendly reminder, then a deadline with a date, then announced consequences. Facts and amounts (a table for several items), no accusations. |
| Invoice, offer | Clear and complete: numbers in `info`, items as table with total, payment terms and bank details (footer), a QR code for online payment if the user has a link. |
| Application, cover letter | Confident and personal, concrete about what the user offers; documents as enclosures. |
| Business letter | Friendly and professional, the user's voice. |
| Private (congratulation, condolence, thanks) | Warm and personal, in the user's own words. No subject line, no info block, "Herzliche Grüße" or "Alles Liebe". |

Legally relevant letters (cancellation, objection, reminder with deadline): name the latest day the letter
should be sent to arrive in time (post in Germany usually takes 1–3 working days), and mention that the
`briefsenden` skill can send it as registered mail for proof.

## Fonts

- One typeface for the letter, 10–12 pt body. Inter (bundled, SIL Open Font License) suits most letters;
  Times or a serif the user provides suits very formal or traditional senders.
- **Single letters:** the font is embedded as a subset (small file, it may travel as Base64).
- **Mail-merge templates** (`{{…}}` placeholders): the script embeds the **complete** font automatically,
  because briefsenden.com sets a replaced name in the PDF font only if that font has every character.
- **Address field:** always Helvetica 9 pt (return line 6 pt), whatever the rest uses. briefsenden.com reads
  and reprints it.

## QR codes

Add a QR code when the letter points to a link the reader should open (payment page, appointment booking,
online form, document). Field `qr`: a list of
`{"url": "https://…", "x_mm": 150, "y_mm": 145, "size_mm": 22, "page": 1}` (top-left corner in mm from the
top-left page corner; `size_mm` 15–50, default 22; `page` default 1).

Render once without the QR code, read the positions the script prints, then place it: right of the closing
and signature, or in free space right of a short paragraph. Never in the address field of page 1
(23–115 × 45–90 mm), the 2.05 mm border or the left 12 mm below 90 mm, not on text, logo, rules or footer (the
script checks this). At least 20 mm for long URLs. Mention it in the text with the URL in readable form:
"Scannen Sie den QR-Code oder öffnen Sie www.example.de/termin, um einen Termin zu buchen."

## Mail merge (Serienbrief)

Same letter to many recipients: read `references/serienbrief.md`. Up to about 20 recipients, render one PDF per
recipient and send them with the `briefsenden` skill. More: one template without `recipient` with
briefsenden.com placeholders (`{{Anrede}}`, `{{Vorname}}`, `{{Name}}`, `{{Firma}}`, `{{Datum}}` …) that the
user uploads with a CSV list on briefsenden.com. The script rejects unknown placeholders, because they would be
printed as they are.

## Rules for the address field (do not change)

- Recipient lines: x = 25 mm, between 70 mm and 90 mm from the top edge, 9 pt, at most 5 lines including
  postcode/city and (outside Germany) the country in capitals as last line.
- Return line (sender in one line, 6 pt) at 49 mm, inside the window above the franking zone.
- **50.5–69 mm inside the window must stay empty** (franking zone, letters with content there are rejected).
- Nothing else on page 1 in the area 23–115 mm × 45–90 mm. The info block starts at x = 125 mm.
- Never print within 2.05 mm of any page edge, and nothing in the left 12 mm below 90 mm.

Details, all coordinates and the reasons: `references/layout.md`.
