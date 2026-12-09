---
name: briefsenden
description: Send PDFs as real printed letters by Deutsche Post with briefsenden.com, including registered mail (Einschreiben), colour or duplex printing and scheduled sending; check cost, Coin balance and delivery status of sent letters. Use when the user wants to send, post or mail a letter or PDF, asks what a letter costs, or asks about the status of a letter sent with briefsenden.com.
license: MIT
---

# Sending letters with briefsenden.com

briefsenden.com prints a PDF, puts it in an envelope and hands it to Deutsche Post (E-POSTBUSINESS).
Letters are paid with **Coins** from the user's briefsenden.com account. The tools come from the
briefsenden.com MCP server (`https://www.briefsenden.com/mcp`, sign-in with OAuth in the browser).

## Tools

| Tool | Use |
|------|-----|
| `estimate_cost` | Price of one letter in euro cents and Coins (pages, colour, duplex, registered mail, country). Sends nothing. |
| `get_balance` | Coins: total, reserved for letters in progress, available. |
| `send_letter` | Sends a PDF. **Prints, posts and charges** unless the account is in test mode. |
| `get_letter` | Status, tracking, cost and history of one letter. |
| `list_letters` | The account's letters, newest first, filter by status or search text. |

If the tools are missing, the MCP server is not connected: tell the user to add
`https://www.briefsenden.com/mcp` as MCP server (see the README of this plugin) and sign in.

## Sending a letter

1. **Get the PDF.** A public HTTPS URL (`pdfUrl`) or the file as Base64 (`pdfBase64`), A4, at most 20 MB.
   No PDF yet? Write one with the `brief-pdf` skill. Other page sizes only with `fitToA4: true`.
2. **Get the recipient.** Either the address is in the PDF's address window (DIN 5008, as the `brief-pdf`
   skill makes it): pass `addressInPdf: true`. Or pass `recipientLine1`, `recipientLine2` (street),
   `recipientZip`, `recipientCity`, `recipientCountry` (ISO code, default `DE`).
3. **Sender.** The account's default sender profile is used. Use `senderProfileId` or the four `sender*`
   fields only if the user asks for a different sender. briefsenden.com needs a sender with a German
   postcode.
4. **Options.** `color`: `BW` (default) or `COLOR`. `duplex`: `SIMPLEX` (default) or `DUPLEX`.
   `registeredLetter` (Germany only): `EINSCHREIBEN`, `EINSCHREIBEN_EINWURF` or
   `EINSCHREIBEN_RÜCKSCHEIN`. `sendAt`: ISO 8601 time up to 90 days ahead for scheduled sending.
5. **Price and balance.** Call `estimate_cost` (page count of the PDF) and `get_balance`.
6. **Confirm.** Show recipient, page count, options and price, and ask the user to confirm sending.
   **Never call `send_letter` without an explicit confirmation in this conversation.** A sent letter cannot
   be recalled once it is printed.
7. **Send** with a fresh `idempotencyKey` (letters, digits, hyphens, max. 64), e.g. a UUID. On a timeout,
   retry with the **same** key: it returns the first letter instead of sending twice.
8. **Report** the letter ID and status from the response. Mention `warnings` if there are any.

## Not enough Coins

`send_letter` fails if the available balance is too low. Tell the user how many Coins are missing and that
they can top up in their account on briefsenden.com. Do not try to buy Coins or start a payment.

## Test mode

Accounts in test mode (setting in the briefsenden.com dashboard) create test letters: nothing is printed,
nothing is charged. The tool response does not say whether a letter was a test. If the user wants to try
the plugin first, suggest switching on test mode before sending.

## Status questions

Use `get_letter` with the ID, or `list_letters` with `search` (recipient, postcode, city) when the user
does not know the ID. Explain the status in plain words: `VALIDATING`, `QUEUED`, `UPLOADED`,
`PROCESSING`, `IN_PRINT` (on its way to print), `SCHEDULED` (waits for `sendAt`), `SENT` (handed to
Deutsche Post), `ERROR` (show the reason from the response), `CANCELLED`, `REFUNDED` (Coins returned).

## Privacy

Letters contain personal data of third parties. Only send what the user asked to send, do not repeat
addresses or letter content beyond what the task needs.
