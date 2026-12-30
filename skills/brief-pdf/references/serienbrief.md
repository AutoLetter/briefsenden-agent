# Mail merge (Serienbrief) with briefsenden.com

The same letter to many recipients, each with their own address and salutation. The briefsenden.com MCP
server has **no mail-merge tool**. Do not look for one and do not fall back to the REST API. Two ways:

| Recipients | Way |
|------------|-----|
| up to about 20 | **One PDF per recipient**, rendered here, sent one by one with the `briefsenden` skill (preview each, one confirmation for all). |
| more, or the user prefers it | **One template PDF with placeholders**, rendered here; the user uploads it with a CSV list in the mail-merge function on briefsenden.com (<https://www.briefsenden.com/serienbriefe>). |

Ask the user which way they want if the list is in between.

## Way 1: one PDF per recipient

1. Get the list (CSV, table, pasted text). Check every row: name, street, postcode, city; country outside
   Germany. Report incomplete rows instead of guessing.
2. Write the letter text once, then fill in each recipient's salutation yourself (rules in `SKILL.md`; do
   not guess the gender from the first name).
3. Render one JSON and one PDF per recipient with `scripts/brief_pdf.py`, with real text and no placeholders.
4. Send with the `briefsenden` skill: `preview_letter` for every PDF, then show **one** table (recipient,
   pages, price, warnings, total) and ask for **one** confirmation. Offer to send the first letter as a free
   test letter before. Previews expire after 30 minutes.

## Way 2: template with placeholders

Render the letter **without `recipient`**: the address window stays empty, briefsenden.com prints each
recipient's address. Use placeholders where the text changes per recipient. Embed the **complete** font
(the example script does this for every letter with placeholders): briefsenden.com sets a replaced value in
the PDF's font only if that font contains every needed character, otherwise in a fallback font.

| Placeholder | Also | Becomes |
|-------------|------|---------|
| `{{Anrede}}` | | Whole German salutation without comma: "Sehr geehrter Herr Dr. Müller", "Sehr geehrte Frau Schmidt"; without Herr/Frau but with first and last name "Guten Tag Max Müller"; company only or last name only "Sehr geehrte Damen und Herren". |
| `{{salutation}}` | | The same in English: "Dear Dr Müller", "Dear Ms Schmidt", "Dear Max Müller", "Dear Sir or Madam". The spelling decides the language, not the account. |
| `{{Titel}}` | `{{title}}` | Title (Dr., Prof.) |
| `{{Vorname}}` | `{{firstName}}`, `{{first_name}}` | First name |
| `{{Name}}`, `{{Nachname}}` | `{{lastName}}`, `{{last_name}}` | Last name |
| `{{Firma}}` | `{{company}}` | Company |
| `{{Datum}}` | `{{date}}` | Sending date, for scheduled letters the scheduled day (format from the account settings). Rescheduling later does not change it. |

Placeholders are not case-sensitive. Write the salutation as `"salutation": "{{Anrede}},"`,
in English letters `"{{salutation}},"`. Put
`{{Datum}}` as the date if the letters may be sent later. Anything else in double braces (e.g.
`{{Kundennummer}}`) is not replaced and would be printed as it is; the script rejects it. Per-recipient
values other than these need way 1.

### The CSV for the upload

First row = column names; separator `;` or `,`; UTF-8 or Excel CSV. Use exactly the column names of the
briefsenden.com template:

```csv
Firma;Anrede;Titel;Vorname;Nachname;Adresszusatz;Straße;Hausnummer;PLZ;Ort;Land
Musterfirma GmbH;Herr;Dr.;Max;Mustermann;Abt. Einkauf;Musterstraße;1;10115;Berlin;DE
;Frau;;Anna;Schmidt;;Ringstraße 5;;1010;Wien;AT
```

- Required: `Firma` or `Nachname`, `Straße`, `PLZ`, `Ort`. `Hausnummer` may also be part of `Straße`.
  `Land` is an ISO code, default `DE`.
- `Anrede`: `Herr` or `Frau` (anything else becomes "Divers"). It decides `{{Anrede}}`; without it the
  salutation is "Guten Tag Vorname Nachname" or "Sehr geehrte Damen und Herren".
- `Titel`: only academic titles such as `Dr.` or `Prof.`; job titles are dropped.

Rows without name, street, postcode or city are skipped on upload. If the user gives you the list, write
the CSV for them, check it for these columns and tell them about incomplete rows.

Then tell the user: upload the template PDF and the CSV under "Serienbrief" on briefsenden.com, check the
preview there and send. The price per letter is the same as for single letters; `estimate_cost` gives it
per letter.
