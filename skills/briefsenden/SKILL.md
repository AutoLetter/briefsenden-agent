---
name: briefsenden
description: Send PDFs as real printed letters by post with briefsenden.com, including registered mail (Einschreiben), colour or duplex printing and scheduled sending; show a print preview, send a free test letter, check cost, Coin balance and delivery status of sent letters; manage the address book and sender profiles; send the same letter to several recipients. Use when the user wants to send, post or mail a letter or PDF, asks what a letter costs, or asks about the status of a letter sent with briefsenden.com.
license: MIT
---

# Sending letters with briefsenden.com

briefsenden.com prints a PDF, puts it in an envelope and hands it to the postal service.
Letters are paid with **Coins** from the user's briefsenden.com account. The tools come from the
briefsenden.com MCP server (`https://www.briefsenden.com/mcp`, sign-in with OAuth in the browser).

## Tools

| Tool | Use |
|------|-----|
| `preview_letter` | Checks a letter exactly like sending would, charges nothing and shows page 1 as print preview. Returns `previewId`, price, balance, `canSend`, `canSendAsTest`, `warnings`, `errors`. |
| `send_letter` | Sends a letter. With `previewId` it sends exactly the previewed letter. **Prints, posts and charges** unless `test: true` or the account is in test mode. |
| `estimate_cost` | Price of one letter in euro cents and Coins (pages, colour, duplex, registered mail, country). Sends nothing. |
| `get_balance` | Coins: total, reserved for letters in progress, available. |
| `get_letter` | Status, tracking, cost and history of one letter. |
| `list_letters` | The account's letters, newest first, filter by status or search text. |
| `list_addresses` | Address book of the account (`search`, `skip`, `take`). |
| `create_address`, `update_address`, `delete_address` | Save, change, delete an address book entry. |
| `list_sender_profiles` | Sender profiles of the account, including the default. |
| `create_sender_profile`, `update_sender_profile`, `delete_sender_profile`, `set_default_sender_profile` | Manage sender profiles (sender address with German postcode, optional letterhead PDF as cover page). |

If the tools are missing, the MCP server is not connected: tell the user to add
`https://www.briefsenden.com/mcp` as MCP server (see the README of this plugin) and sign in. Older servers
lack the address book and sender profile tools; then work without them.

**Not available as MCP tool:** mail merge with CSV upload, webhooks, cancelling a letter. Do not look for
such tools and do not fall back to the REST API for them: send the user to the web interface on
briefsenden.com. Agents without MCP but with an API key can send letters and check status over HTTP:
`references/rest-api.md`.

In ChatGPT and Claude, `preview_letter`, `get_letter` and `list_letters` show interactive cards (print preview
with a send button, status timeline, letter list). The card already shows the details; keep your text short
and do not repeat everything it shows.

## Sending a letter

1. **Get the PDF.** A public HTTPS URL (`pdfUrl`) or the file as Base64 (`pdfBase64`), A4, at most 20 MB.
   In ChatGPT, pass a PDF the user uploaded in the chat as `pdfFile`; ChatGPT fills in the file reference.
   No PDF yet? Write one with the `brief-pdf` skill. Other page sizes only with `fitToA4: true`.
   To find out what is in a PDF (pages, size, address, content), use PDF tools: a PDF skill or viewer of the
   host, `pdftoppm`, PyMuPDF or pypdf, installed if missing. Never read a PDF as Base64 or raw bytes into the
   conversation; produce Base64 only as the value of `pdfBase64` (e.g. `brief_pdf.py --base64`), without
   showing or repeating it.
2. **Get the recipient.** Either the address is in the PDF's address window (DIN 5008, as the `brief-pdf`
   skill makes it): pass `addressInPdf: true`. Or pass `recipientLine1`, `recipientLine2` (street),
   `recipientZip`, `recipientCity`, `recipientCountry` (ISO code, default `DE`).
   - The user names a person or company without address: search the address book with `list_addresses`
     first; nothing there, then find it as described in the `brief-pdf` skill (purpose address, imprint,
     source shown, user confirms). Never send to an address the user has not seen.
   - The PDF contains placeholders like `{{Anrede}}`: briefsenden.com fills them from `recipientLine1`. Pass
     the name with salutation and title in front, e.g. `Herr Dr. Max Müller` or `Frau Anna Schmidt`.
   - After sending to a new address, offer once to save it with `create_address`.
3. **Sender.** The account's default sender profile is used. If the user wants another sender, pick it with
   `list_sender_profiles` and pass `senderProfileId`; for a one-off sender pass the four `sender*` fields.
   briefsenden.com needs a sender with a German postcode.
4. **Options.** `color`: `BW` (default) or `COLOR`. `duplex`: `SIMPLEX` (default) or `DUPLEX`.
   `registeredLetter` (Germany only): `EINSCHREIBEN`, `EINSCHREIBEN_EINWURF` or
   `EINSCHREIBEN_RÜCKSCHEIN` (simplex only). `sendAt`: ISO 8601 time up to 90 days ahead for scheduled sending.
   For legally relevant letters (cancellation, objection, reminder with deadline, termination) suggest
   registered mail for proof of delivery, with the price difference from `estimate_cost`. `EINSCHREIBEN_EINWURF`
   (proof of delivery to the mailbox) is usually enough for cancellations; `EINSCHREIBEN_RÜCKSCHEIN` gives a
   signed receipt. Suggest it, do not set it without the user's yes.
5. **Preview.** Call `preview_letter` with the same document, recipient and option fields. Fix anything in
   `errors` before going on, and mention `warnings`. The preview is valid for 30 minutes (`expiresAt`).
6. **Confirm.** Let the user confirm recipient, page count, options and price (on the card or in your text).
   **Never call `send_letter` without an explicit confirmation in this conversation.** A sent letter cannot
   be recalled once it is printed.
7. **Send** with `send_letter { previewId }` and nothing else: no document, recipient or option fields next
   to `previewId`. It sends exactly the previewed letter. Repeating the call (e.g. after a timeout) returns the
   first letter instead of sending twice. If the preview has expired, preview again and confirm again.
8. **Report** the letter ID and status from the response. Mention `warnings` if there are any.

**Without `preview_letter`** (older server or a host that has not loaded the tool): call `estimate_cost` (page
count of the PDF) and `get_balance`, confirm as in step 6, then call `send_letter` with all fields and a fresh
`idempotencyKey` (letters, digits, hyphens, max. 64), e.g. a UUID. On a timeout, retry with the **same** key: it
returns the first letter instead of sending twice.

## Several recipients (mail merge)

There is no mail-merge tool. Up to about 20 recipients: one PDF per recipient (see `brief-pdf`,
`references/serienbrief.md`), `preview_letter` for each, then one table with recipient, pages, price,
warnings and total, and **one** confirmation for all. Offer to send the first one as a free test letter
before. Send each with its `previewId`; report sent and failed letters at the end. If previews expire
(30 minutes), preview again. For more recipients, the `brief-pdf` skill builds a template with placeholders
that the user uploads with a CSV list in the mail-merge function on briefsenden.com.

## Address book and sender profiles

Use the tools when the user asks to look up, save, change or delete addresses or senders. `create_address`
needs `street`, `zip`, `city`, `country` and `company` or `lastName`; `salutation` is `Herr`, `Frau` or
`Divers`. A sender profile needs a German postcode. **Ask for confirmation before `delete_address`,
`delete_sender_profile` and `set_default_sender_profile`** (the default sender is used for every later
letter). Do not save addresses the user has not asked or agreed to save.

## Not enough Coins

If the preview returns `canSend: false` and `canSendAsTest: true`, the available balance is too low. Tell the
user how many Coins are missing and that they can top up in their account on briefsenden.com. Then actively
offer a **free test letter**: `send_letter { previewId, test: true }`. Say clearly that it is not printed and
not posted, and that the rendered letter arrives by e-mail at the test address of the account. Per preview,
one test letter and after it one real letter are possible.

Do not try to buy Coins, start a payment or link to a payment page.

## Test letters and test mode

- **`test: true`** on `send_letter` makes a single free test letter: nothing is printed, nothing is charged,
  the rendered letter is sent by e-mail to the account's test address (or the account e-mail). Works with
  `previewId` and without. Offer it when the user wants to try the plugin or check a letter before the real
  sending.
- **Test mode** (setting in the briefsenden.com dashboard) turns every letter of the account into a test
  letter. `preview_letter` returns `isTest: true` then.

## Status questions

Use `get_letter` with the ID, or `list_letters` with `search` (recipient, postcode, city) when the user
does not know the ID. Explain the status in plain words: `VALIDATING`, `QUEUED`, `UPLOADED`,
`PROCESSING`, `IN_PRINT` (on its way to print), `SCHEDULED` (waits for `sendAt`), `SENT` (handed to the
postal service), `ERROR` (show the reason from the response), `CANCELLED`, `REFUNDED` (Coins returned).

## Privacy

Letters contain personal data of third parties. Only send what the user asked to send, do not repeat
addresses or letter content beyond what the task needs.
