# Sending letters over the REST API (curl)

For agents **without** the briefsenden.com MCP server but with an HTTP client. It covers only what the MCP
tools can do too: balance, cost estimate, print preview, sending, status. Address book, sender profiles, mail merge and
webhooks are not part of this skill. Base URL: `https://www.briefsenden.com/api/v1`.

## Credential

An API key (`X-Api-Key: bv_test_…` or `bv_live_…`) or an OAuth 2.0 access token
(`Authorization: Bearer …`). Request all scopes at once, so the user agrees only once: `letters:read letters:write
balance:read sender-profiles:read sender-profiles:write addresses:read addresses:write`. How to get one:
<https://www.briefsenden.com/auth.md>.

- Read the key from the environment variable `BRIEFSENDEN_API_KEY`. Never write it into files, scripts,
  commit messages or your answers, and do not print it. If the user pastes a key into the chat, use it for
  this session and suggest setting the environment variable instead.
- `bv_test_…` creates test letters only (not printed, no Coins). With `bv_live_…`, or an OAuth token of an
  account outside test mode, a sent letter is printed and costs Coins: **confirm recipient, document,
  options and price with the user before sending**, exactly as with the MCP tools.

## Steps

1. **Balance and price.** For a price question without a PDF:

   ```bash
   curl -s https://www.briefsenden.com/api/v1/balance -H "X-Api-Key: $BRIEFSENDEN_API_KEY"
   # {"coins": …, "reserved": …, "available": …}

   curl -s https://www.briefsenden.com/api/v1/estimate -H "X-Api-Key: $BRIEFSENDEN_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"pages": 1, "color": "BW", "duplex": "SIMPLEX", "registeredLetter": null, "country": "DE"}'
   # {"costEurCents": …, "costCoins": …, "country": "DE"}
   ```

2. **Preview** the letter: it is checked exactly like sending, nothing is sent or charged. Send it as
   `multipart/form-data`. Use `--form-string` for text fields and `-F` only for the file: `-F` would read a
   local file if a value starts with `@` or `<`.

   ```bash
   curl -s -X POST https://www.briefsenden.com/api/v1/letters/preview \
     -H "X-Api-Key: $BRIEFSENDEN_API_KEY" \
     -H "X-Briefsenden-Agent: claude" \
     -F "file=@brief.pdf" \
     --form-string "recipientLine1=Max Mustermann" \
     --form-string "recipientLine2=Musterstraße 1" \
     --form-string "recipientZip=12345" \
     --form-string "recipientCity=Berlin" \
     --form-string "recipientCountry=DE" \
     --form-string "color=BW" \
     --form-string "duplex=SIMPLEX" \
     > preview.json
   ```

   - `X-Briefsenden-Agent` names you as the source of the letter: `claude`, `chatgpt`, `codex`, `gemini` or
     your own name. Send it on every `POST`.
   - Address already in the PDF window (made with `brief-pdf`): drop the `recipient*` fields and send
     `--form-string "addressInPdf=true"`.
   - More fields, with the same values as the MCP tools: `color` (`BW`, `COLOR`), `duplex` (`SIMPLEX`,
     `DUPLEX`), `registeredLetter` (`EINSCHREIBEN`, `EINSCHREIBEN_EINWURF`, `EINSCHREIBEN_RÜCKSCHEIN`, Germany
     only, simplex only), `sendAt` (ISO 8601, up to 90 days ahead), `fitToA4=true`, `senderProfileId` or
     `sender.name`, `sender.street`, `sender.zip`, `sender.city` together.
   - PDF on the web: download it first (`curl -sfL -o brief.pdf "https://…"`) and check it with PDF tools.
   - The answer is `{"preview": {…}, "pagePngBase64": "…"}`. `preview` has `canSend`, `canSendAsTest`,
     `recipient`, `pages`, `costCoins`, `costEurCents`, `availableCoins`, `warnings`, `errors`. Read it with
     `jq '.preview' preview.json`; never print `pagePngBase64` into the conversation. To show page 1, decode
     it into a file and open that: `jq -r .pagePngBase64 preview.json | base64 -d > page1.png`.
   - With `errors`, fix them and preview again. `canSend: false` without errors means not enough Coins.

3. **Confirm** recipient, pages, options, price and `warnings` with the user.

4. **Send** the same form to `POST /api/v1/letters`, now with an `Idempotency-Key` header:

   ```bash
   curl -s -X POST https://www.briefsenden.com/api/v1/letters \
     -H "X-Api-Key: $BRIEFSENDEN_API_KEY" \
     -H "Idempotency-Key: 6f1c2b3a-0d4e-4f5a-9b8c-7d6e5f4a3b2c" \
     -H "X-Briefsenden-Agent: claude" \
     -F "file=@brief.pdf" \
     --form-string "recipientLine1=Max Mustermann" \
     …same fields as the preview…
   ```

   The response (`201`) has `id`, `status`, `warnings`, `costCoins`, `pages`. Report ID and status, mention
   `warnings`.

5. **Status.** `GET /api/v1/letters/{id}` for one letter (status, tracking, events), `GET /api/v1/letters`
   with `search`, `status`, `skip`, `take` (max. 100) to find letters. Status values as in `SKILL.md`.

## Idempotency and retries

Send every `POST` with a fresh `Idempotency-Key` header (UUID; letters, digits, hyphens, max. 64). On a
timeout or network error, retry with the **same** key: within 24 hours it returns the first answer instead
of sending a second letter. Never retry a send with a new key unless `GET /api/v1/letters?search=<postcode>`
shows the letter was not created.

## Errors

Errors are JSON problem documents (RFC 7807) with a `detail` text for the user. Field errors (`400`) carry
their messages per field in `errors`.

- `401`: credential missing, invalid or expired. With OAuth, refresh the access token.
- `403` with `error="insufficient_scope"`: the token lacks the scope of this endpoint.
- `429`: too many requests (one request per 500 ms per key, a short queue). Wait and retry with the same
  `Idempotency-Key`.
- Not enough Coins: tell the user how many are missing and that they can top up on briefsenden.com. Do not
  buy Coins or link to a payment page.

## Reference

- OpenAPI description: <https://www.briefsenden.com/swagger/v1-en/swagger.json>
- API documentation: <https://www.briefsenden.com/en/api-docs>
