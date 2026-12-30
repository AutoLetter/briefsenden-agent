---
name: briefsenden
description: Send PDFs as real printed letters by post with briefsenden.com, end to end - gathers what is missing with quick choices, shows a print preview with price, asks for confirmation, sends, then reports status with a link to view, download and print the letter. Covers registered mail (Einschreiben), colour or duplex printing, scheduled sending, free test letters, cost estimates, Coin balance, status and tracking of sent letters, the address book, sender profiles and sending one letter to several recipients. Use whenever the user wants to send, post or mail a letter or PDF, asks what a letter costs, how many Coins are left, where a letter is or what happened to it, or wants to look up or save addresses and senders on briefsenden.com, even if they only say "schick das per Post" or "ist mein Brief angekommen?".
license: MIT
---

# Sending letters with briefsenden.com

briefsenden.com prints a PDF, puts it in an envelope and hands it to Deutsche Post. Letters are paid with
**Coins** from the user's briefsenden.com account. The tools come from the briefsenden.com MCP server
(`https://www.briefsenden.com/mcp`, sign-in with OAuth in the browser).

The user should feel they are working with a capable assistant who handles the whole errand, not with a
tool wrapper. That means: do the legwork yourself, ask only what you cannot find out, ask it in one round with
ready-made choices, show results instead of tool output, and always end with the current state, a link and
a sensible next step.

## Principles

1. **Look before you ask.** Before asking anything, fetch what the tools can tell you, in parallel where
   possible: `list_sender_profiles` (who sends), `list_addresses` (when the user names a recipient), the PDF
   itself (pages, address in the window, colour). The preview tells you the price and whether the Coins suffice. Never ask for something the user
   already said, the PDF shows or a tool returns.
2. **Ask once, with choices.** Collect every open question into one round, at most 3–4 questions. Offer
   answers to pick: if the host has a tool for questions with selectable answers, use it and do not repeat its
   options in the message (one line saying what you ask is enough); otherwise write a short numbered list. Put the recommended option first and mark it ("empfohlen" / "recommended"). Ask open
   questions only for free text (an address, a name). Example:

   > **Druck:** 1. Schwarzweiß (empfohlen, 0,91 €) · 2. Farbe (+0,05 €)
   > **Versand:** 1. Einschreiben Einwurf (empfohlen, kommt auch ohne Anwesenheit an, +3,99 €) · 2. Normaler Brief

   Take prices in such choices from `estimate_cost`, never from memory or this example.

3. **Default the rest and say so.** Black and white, single-sided, standard letter, send now, the default
   sender. Do not ask about these; list them in the summary so the user can change them with one word.
4. **Show results, not tool output.** No JSON, no `previewId`, no raw field names or enum values (`IN_PRINT`,
   `EINSCHREIBEN_EINWURF`), no GUIDs in the main text. Server messages are English: explain them in the user's
   language and say how to fix them. Write the user's language (German by default for German letters).
5. **Close the loop.** After every action, fetch the resulting state and present it (e.g. after sending, call
   `get_letter`), with a link and one or two next steps that fit the situation.
6. **Confirm what costs money or cannot be undone.** Sending a real letter, deleting, changing the default
   sender. Everything else (preview, price, balance, status, test letters on request) needs no confirmation.

Ready-made wording for summaries, confirmations, receipts, status tables and errors:
`references/presentation.md`. Read it before you show your first result.

## Tools

| Tool | Use |
|------|-----|
| `preview_letter` | Checks a letter exactly like sending would, charges nothing. Returns `previewId`, `recipient` (printed address lines), `pages`, options, `costCoins`, `costEurCents`, `availableCoins`, `canSend`, `canSendAsTest`, `isTest`, `warnings`, `errors`, `expiresAt`. |
| `send_letter` | Sends a letter. With `previewId` it sends exactly the previewed letter. **Prints, posts and charges** unless `test: true` or the account is in test mode. Returns `id`, `status`, `costCoins`, `pages`, `warnings`. |
| `get_letter` | One letter by `id`: status, pages, options, recipient lines, cost, `trackingNumber` (registered mail), `sendAt`, `events` (history, newest first). |
| `list_letters` | Letters, newest first. `status` (comma-separated), `search` (recipient, postcode, city), `skip`, `take` (max. 100). |
| `estimate_cost` | Price in Coins and euro cents (`pages`, `color`, `duplex`, `registeredLetter`, `country`). Sends nothing. |
| `get_balance` | Coins: `coins`, `reserved` (letters in progress), `available`. |
| `list_addresses`, `create_address`, `update_address`, `delete_address` | Address book. |
| `list_sender_profiles`, `create_sender_profile`, `update_sender_profile`, `delete_sender_profile`, `set_default_sender_profile` | Sender profiles; the default comes first in the list. |

If the tools are missing, the MCP server is not connected: tell the user to add
`https://www.briefsenden.com/mcp` as MCP server (see the README of this plugin) and sign in. Older servers lack
some tools (preview, address book, sender profiles); then work without them (fallback below).

**Always request all permissions.** Whenever you connect, reconnect or get a token yourself, ask for every
scope of the tools at once, never only reading or only what the current task needs: `letters:read
letters:write balance:read sender-profiles:read sender-profiles:write addresses:read addresses:write`. If the
client lets you or the user pick scopes or permissions, pick all of them. Tell the user that the consent page
should list sending letters, the address book and sender profiles, and that they agree there once. A
connection with fewer permissions fails at the first letter (see "Missing permission").

**Not available as MCP tool:** mail merge with CSV upload, webhooks, cancelling a letter, buying Coins. Do not
look for such tools and do not fall back to the REST API for them; link the matching page instead (below).
A letter that is still waiting (`QUEUED`, `SCHEDULED`) can be cancelled, sent now or rescheduled on its letter
page: link it when the user wants to stop or change a letter.
Agents without MCP but with an API key: `references/rest-api.md`.

**Cards.** In ChatGPT and the Claude apps (web, desktop, mobile), three tools show an interactive card. You
cannot see a card or its content, so never refer to details on it that the tool result does not contain.
The cards show amounts in euro first; the user can switch them to Coins.

- `preview_letter`: the page as a small sheet (the user can enlarge it and page through the first five pages),
  price with the balance afterwards, buttons "Jetzt senden", or "Guthaben aufladen" and "Als Testbrief senden"
  when the balance is too low. Always give the short text summary as well, without repeating every detail. If
  the user pressed a button on the card, the context then says "Letter … sent": do **not** call `send_letter`
  again, continue with the follow-up (step 6).
- `get_letter`: status, recipient, cost, tracking link and the history. `list_letters`: the letters with
  recipient, place, status and date; a click on a row shows that letter's status inside the card. When you run
  in ChatGPT or a Claude app, the card replaces the timeline and the table: your text is the status in words,
  what happens next and what needs attention (`ERROR`, long stuck), with the link. In every other host (Claude
  Code, Codex, other agents) there is no card: present status in full as in "Status questions".

## Links

No tool returns a URL; build them from the IDs. Use Markdown links with readable text, never a bare GUID.

| What | URL |
|------|-----|
| One letter: status, history, PDF preview with **download** (and printing from the PDF) | `https://www.briefsenden.com/dashboard/briefe/{id}` |
| All letters | `https://www.briefsenden.com/dashboard/briefe` |
| Shipment tracking (registered mail with `trackingNumber`) | `https://www.dhl.de/de/privatkunden/dhl-sendungsverfolgung.html?piececode={trackingNumber}` |
| Address book · sender profiles | `https://www.briefsenden.com/dashboard/adressbuch` · `https://www.briefsenden.com/dashboard/absenderprofile` |
| Mail merge (Serienbrief) | `https://www.briefsenden.com/dashboard/senden?modus=serie` |
| Test mode setting | `https://www.briefsenden.com/dashboard/einstellungen/testmodus` |

A PDF made in this conversation is also a file the user can open: hand it over the way the host shows files
(see the `brief-pdf` skill, "Hand over"). Never link a payment or top-up page and never start a payment: say
"im Konto auf briefsenden.com aufladen" in words.

## Sending a letter

### 1. Understand the request and gather context

Find out what the user wants to send and what is already known. In parallel: `list_sender_profiles` and
`list_addresses` with the recipient's name if one is named and no address is given.

- **The PDF.** A4, at most 20 MB, at most 94 pages single-sided (188 duplex). Never send it as Base64 while
  another way works:
  - A PDF with a public HTTPS URL: `pdfUrl`.
  - A local file: call `create_upload`, upload the file as binary data to the returned `uploadUrl`
    (`curl -T letter.pdf "<uploadUrl>"`, HTTP PUT, no credentials), then pass the `uploadId` as `pdfUploadId`.
    The URL takes one file within 15 minutes; the uploaded file can be used for 30 minutes, also for a
    second `preview_letter`. A letterhead for a sender profile goes the same way (`letterheadUploadId`).
  - In ChatGPT, pass a PDF the user uploaded in the chat as `pdfFile`; ChatGPT fills in the file reference.
  - Fallback only, if the server has no `create_upload` tool or you cannot reach the `uploadUrl` (no shell,
    no network access): `pdfBase64` (e.g. `brief_pdf.py --base64`), without showing or repeating it.

  No PDF yet? Write one with the `brief-pdf` skill, then come back here.
  Other page sizes only with `fitToA4: true`. Look into the PDF with PDF tools (the `brief-pdf` skill's
  `scripts/check_pdf.py` reports pages, page size and the address in the window; otherwise a PDF skill or
  viewer of the host, `pdftoppm`, PyMuPDF, pypdf). Never read a PDF as Base64 or raw bytes into the
  conversation.
- **The recipient.** Either the address is in the PDF's window (DIN 5008, as `brief-pdf` makes it): pass
  `addressInPdf: true`. Or pass `recipientLine1`, `recipientLine2` (street), `recipientZip`, `recipientCity`,
  `recipientCountry` (ISO code, default `DE`).
  - Named person or company without address: address book first (`list_addresses`); one match, use it and say
    so; several, offer them as choices; none, find it as in the `brief-pdf` skill (purpose address, imprint,
    source shown) for companies and authorities, ask the user for private persons. Never send to an address
    the user has not seen.
  - Placeholders like `{{Anrede}}` in the PDF are filled from `recipientLine1`: pass the name with salutation
    and title in front, e.g. `Herr Dr. Max Müller`.
- **The sender.** Every letter needs a sender with a German postcode. Take the default profile from
  `list_sender_profiles` and name it in the summary ("Absender: Erika Mustermann, Berlin"). The user wants
  another one: pick it from the list (choices if several) and pass `senderProfileId`; a one-off sender: the
  four `sender*` fields together. **No profile at all:** ask for name, street, postcode and city in one
  question, use them for this letter and offer to save them as sender profile (`create_sender_profile`; the
  first profile becomes the default).

### 2. Decide the options

Settle options before the preview: the preview fixes them, and `send_letter { previewId }` sends exactly what
was previewed. Ask open option questions (registered mail, colour, recipient choice) in their own round, with
prices from `estimate_cost`, then preview with the answers.

| Option | Default | Ask or suggest when |
|--------|---------|---------------------|
| `color` | `BW` | The PDF has a coloured logo, photos or coloured text, or the user mentions colour: offer Schwarzweiß / Farbe with the price difference. |
| `duplex` | `SIMPLEX` | Long letters (≥ 4 pages): mention that duplex saves paper; ask only if the price differs noticeably. Not with registered mail. |
| `registeredLetter` | none | Legally relevant letters (cancellation, objection, termination, reminder with deadline): **recommend** registered mail, with the surcharge from `estimate_cost`, as a choice. `EINSCHREIBEN_EINWURF` arrives even if nobody is home, Deutsche Post documents the drop; `EINSCHREIBEN` hands over against the confirmation of the recipient or an authorised person; `EINSCHREIBEN_RÜCKSCHEIN` adds a receipt sent back by post. Do not call any type a guaranteed proof of receipt and do not tie one type to cancellations; the differences are explained at https://www.briefsenden.com/ratgeber/einschreiben. Germany only, single-sided. Never set it without the user's yes. |
| `sendAt` | now | Only if the user names a date or the letter must arrive on a day: ISO 8601, up to 90 days ahead. |

Deadlines: if the letter must arrive by a date, say until when it has to go out (Deutsche Post usually takes
1–3 working days in Germany) and whether that is still possible.

### 3. Preview

Call `preview_letter` with the document, recipient, sender and option fields, plus `agent` with your product
name (`ChatGPT`, `Claude`, `Codex`, `Gemini`, or your own name): the user sees it as the source of the letter.

- `errors` (English free text): explain and fix them before anything else (see "Problems" below). Without a
  `previewId` nothing can be sent.
- `warnings`: mention them in plain words, with your suggestion.
- Compare `recipient` with the address you intended. If the address read from the PDF differs, show both and
  ask. Check street, house number and postcode character by character against the source (the user's
  message, the address book, the letter you answer): a wrong digit is printed as it is and cannot be fixed
  after printing.

### 4. Summary and confirmation

Show the **send summary** from `references/presentation.md`: recipient lines, sender, pages, print, shipping,
date, price in euro first ("ca.", because `costEurCents` uses the cheapest Coin rate) with the exact Coins in
brackets, and the balance after sending. Then ask with choices:

1. **Jetzt senden** – ca. X € (recommended when everything is clear)
2. **Erst kostenlosen Testbrief** – not printed, arrives by e-mail
3. **Etwas ändern** (options, recipient, sender)
4. **Abbrechen**

Offer "Jetzt senden" only for the options of this preview, never in the same round as an open option question.
If anything changes after the preview (option, recipient, sender, document), preview again and show the summary
again: never send a `previewId` whose letter differs from what the user confirmed.

**Never call `send_letter` for a real letter without the user's explicit yes in this conversation.** A sent
letter cannot be recalled once it is printed. A yes given before the summary (e.g. "schreib und schick ab")
does not replace confirming the summary, because only now are recipient and price known.

### 5. Send

`send_letter { previewId }` and nothing else: no document, recipient or option fields next to it. It sends
exactly the previewed letter; repeating the call (e.g. after a timeout) returns the first letter instead of
sending twice. Per preview, one test letter and one real letter are allowed, so "test first, then real" works
with the same `previewId` within 30 minutes. Preview expired: preview again and confirm again.

### 6. Follow up

Right after `send_letter`, call `get_letter` with the returned `id` and show the **send receipt** from
`references/presentation.md`: status in words, what happens next, cost, the link to the letter page (view,
download, print the PDF), and for registered mail that tracking follows once Deutsche Post has the letter.
Where the status card shows (see "Cards"), keep the receipt to these points and leave the history to the card.

### 7. Next steps

Offer one or two that fit, as choices or a short line, for example:

- New recipient: "Adresse im Adressbuch speichern?" (`create_address`, only on yes).
- After a test letter: "Kommt die Mail an? Dann jetzt echt versenden (ca. X €)?"
- Deadline letters: when to expect the arrival; suggest keeping the letter page as proof, and to check the
  status in a few days ("Frag mich einfach: Wo ist mein Brief?").
- Several letters planned: the same for the next recipient, or mail merge.

**Without `preview_letter`** (older server or a host without the tool): call `estimate_cost` (page count of
the PDF) and `get_balance`, show the same summary, confirm, then call `send_letter` with all fields and a fresh
`idempotencyKey` (letters, digits, hyphens, max. 64), e.g. a UUID. On a timeout, retry with the **same** key:
it returns the first letter instead of sending twice. Then follow up as in steps 6–7.

## Price and balance questions

- **"Was kostet …?"** `estimate_cost` with what is known (pages, colour, duplex, registered mail, country);
  assume a standard letter for the rest and say so. Answer with the price in euro ("ca.") and the exact Coins in brackets; for
  registered mail or colour show the alternatives side by side in a small table. Do not send anything.
- **"Wie viele Coins habe ich?"** `get_balance`: available, reserved for letters in progress, total. Add what
  that means ("reicht für ca. 50 Standardbriefe"), using `estimate_cost` for one standard letter.

## Status questions

`get_letter` with the ID; without ID, `list_letters` (newest first, `search` with recipient, postcode or city;
`status` to filter, e.g. `ERROR`). Present it as in `references/presentation.md`; in ChatGPT and the Claude
apps the card shows timeline and table, so shorten as described under "Cards":

- **One letter:** status in words with icon, the history (`events`) as a short timeline, cost, tracking link
  for registered mail, link to the letter page, and what happens next.
- **Several letters:** a table (date, recipient, status, cost) and the link to all letters. Point out letters
  with `ERROR` or long stuck in one status, with what to do.
- "Ist mein Brief angekommen?": briefsenden.com knows when the letter was handed to Deutsche Post (`SENT`),
  not when it was delivered; for registered mail the DHL tracking shows delivery.

| Status | In words (German) |
|--------|-------------------|
| `VALIDATING` | wird geprüft |
| `QUEUED`, `UPLOADED`, `PROCESSING` | in Bearbeitung bei briefsenden.com |
| `SCHEDULED` | geplant für `sendAt` |
| `IN_PRINT` | im Druck |
| `SENT` | an Deutsche Post übergeben; Zustellung meist in 1–3 Werktagen |
| `ERROR` | Fehler; reason from the newest `events` entry (`details`, `errorCode`) |
| `CANCELLED` | storniert |
| `REFUNDED` | Coins erstattet (nach Storno oder Ablehnung; reason in `events`) |

Test letters (`isTest`) are never printed; say so next to their status.

Registered mail: `trackingStatus` is the Deutsche Post/DHL status code (`trackingStatusDate` its time). Common
codes: `POSTED`, `PASSED_LETTER_CENTER` (unterwegs), `IN_DELIVERY` (in Zustellung), `DELIVERED`,
`DELIVERED_PO_BOX` (zugestellt, ins Postfach), `DELIVERED_REPLY_ADVICE_SENT` (zugestellt, Rückschein unterwegs),
`NOTIFIED` (Empfänger nicht angetroffen, Benachrichtigung), `FETCHED`, `FETCHED_NOTIFIED` (abgeholt),
`REDIRECTED` (Nachsendung), `SENT_BACK`, `RETURNED_TO_SENDER`, `UNDELIVERABLE` (geht zurück / unzustellbar),
`NO_INFO` (noch keine Daten). Explain the code in words; an unknown code: do not guess, link the DHL tracking.

## Problems

Explain what went wrong in one sentence, say what you do or what the user can choose, and keep going.

| Situation | What to do |
|-----------|------------|
| "No sender available" | Ask for the sender (name, street, German postcode, city), preview again with the `sender*` fields, offer to save it as profile. |
| Address not found in the PDF | Ask for the recipient address (or take it from the address book) and preview again with `recipient*` fields instead of `addressInPdf`. If the PDF is from `brief-pdf`, fix the letter instead. |
| Page not A4 / landscape | Offer `fitToA4: true` (scales the pages) or a corrected PDF. |
| Address line too long, too many lines | Shorten it (abbreviate, drop a department line) and show the new lines. |
| Registered mail with duplex or abroad | Explain the restriction, offer the possible alternative as choices. |
| PDF URL not reachable | It must be public HTTPS; ask for another link or the file. |
| Preview expired | Preview again silently and show the summary again. |
| "already being sent" (409) | The letter is on its way; show it with `list_letters`/`get_letter`, never send again. |
| Too many open previews / 429 | Wait briefly and retry once; then tell the user. |
| Not enough Coins | See below. |
| "requires additional permissions", "insufficient scope", "lacks the scope …" | The connection may not send yet. See "Missing permission" below. |
| Unknown error | Quote the message briefly in the user's language, suggest the next step, never guess that a letter was sent: check with `list_letters`. |

## Missing permission

A connection has the permissions listed on the briefsenden.com consent page when it was made. The server asks for
all tool permissions at once; older connections, or clients that ask for less, may lack one. `preview_letter`
and `send_letter` need "Briefe versenden" / "Send letters" (scope `letters:write`), the sender and address tools
their own. A tool without its permission fails with "insufficient scope" or, in Claude, "This connector requires
additional permissions".

1. Many clients ask for the missing permission on their own and open the sign-in page again: let the user
   agree there, then repeat the call once.
2. Otherwise ask the user to reconnect **once**: Claude.ai and Claude Desktop: Settings → Connectors →
   briefsenden → Disconnect, then Connect. ChatGPT: remove and add the connector again. Claude Code: `/mcp` →
   briefsenden → re-authenticate. Request all scopes again (above), not only the missing one. On the consent
   page, "Briefe versenden" must be listed before agreeing.
3. Still missing after that: do not suggest reconnecting again. Tell the user the letter is ready and offer the
   ways that do not need this connection, as choices: **upload the PDF on the send page**
   (`https://www.briefsenden.com/dashboard/senden`, same options, registered mail included), or **e-mail the PDF
   to the account's inbound address** (`https://www.briefsenden.com/dashboard/email-eingang/einrichtung`; the
   recipient address must be in the PDF window, options come from that page's defaults; not active on every
   account). Hand over the PDF and the recipient lines so the user can copy them, and point to support
   (`https://www.briefsenden.com/kontakt`) with the exact error text.

Read-only tools keep working meanwhile: status, balance and prices need no new sign-in.

## Not enough Coins

The preview returns `canSend: false` and `canSendAsTest: true`. Say how many Coins are missing (price minus
`availableCoins`) and that the user can top up in their account on briefsenden.com. Then offer as choices:
1. **Kostenlosen Testbrief senden** (`send_letter { previewId, test: true }`): not printed, not posted, the
   rendered letter arrives by e-mail at the account's test address; 2. **Später senden** (after topping up,
   say "jetzt senden" and you preview again); 3. **Günstiger** (black and white, no registered mail), if that
   would fit the balance.

Do not try to buy Coins, start a payment or link to a payment page.

## Test letters and test mode

- **`test: true`** on `send_letter` makes a single free test letter: nothing printed, nothing charged, the
  rendered letter goes by e-mail to the account's test address (or the account e-mail). Offer it when the
  user wants to try the plugin, sends something important for the first time, or before a larger batch.
- **Test mode** (setting in the dashboard) turns every letter into a test letter; `preview_letter` returns
  `isTest: true`. Say so clearly in the summary ("Testmodus: wird nicht gedruckt, nicht berechnet").

## Several recipients (mail merge)

There is no mail-merge tool. Up to about 20 recipients: one PDF per recipient (see `brief-pdf`,
`references/serienbrief.md`), `preview_letter` for each, then **one** table with recipient, pages, price,
warnings and total, and **one** confirmation for all. Offer to send the first one as a free test letter
before. Send each with its `previewId`; report sent and failed letters at the end in one table with links. If
previews expire (30 minutes), preview again. More recipients: the `brief-pdf` skill builds a template with
placeholders that the user uploads with a CSV list in the mail-merge page (link above).

## Address book and sender profiles

Use the tools when the user asks to look up, save, change or delete addresses or senders, and show the result
as a short table or card, not as JSON. `create_address` needs `street`, `zip`, `city`, `country` and `company`
or `lastName`; `salutation` is `Herr`, `Frau` or `Divers`. A sender profile needs a German postcode.
**Ask for confirmation before `delete_address`, `delete_sender_profile` and `set_default_sender_profile`**
(the default sender is used for every later letter). Do not save addresses the user has not asked or agreed to
save.

## Privacy

Letters contain personal data of third parties. Only send what the user asked to send, do not repeat addresses
or letter content beyond what the task needs.
