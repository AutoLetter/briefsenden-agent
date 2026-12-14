# briefsenden.com für KI-Agenten

Briefe schreiben und als echte, gedruckte Briefe per Post verschicken, direkt aus ChatGPT, Claude, Codex,
Cursor oder jedem anderen KI-Agenten. [briefsenden.com](https://www.briefsenden.com) druckt, kuvertiert und
verschickt deinen Brief, auch als Einschreiben, in Farbe, beidseitig oder zu einem geplanten Zeitpunkt.

*English below.*

## Was dein Agent damit kann

- **Briefe versenden:** ein PDF als Brief verschicken, nachdem du die Druckvorschau mit Empfänger, Optionen und
  Preis bestätigt hast.
- **Kostenlos testen:** jeden Brief erst als Testbrief schicken. Er wird nicht gedruckt und kommt per E-Mail zu dir.
- **Briefe schreiben:** Kündigung, Widerspruch, Anschreiben … als modernes PDF nach DIN 5008, im passenden Ton,
  mit persönlicher Anrede und auf Wunsch mit Logo und QR-Code. Die Anschrift sitzt genau im Fenster des Umschlags.
- **Adresse finden:** Du nennst nur die Firma oder Website, dein Agent sucht die passende Postanschrift und
  zeigt dir die Quelle zur Bestätigung.
- **Serienbriefe:** derselbe Brief an mehrere Empfänger, mit persönlicher Anrede je Empfänger.
- **Adressbuch und Absender:** an gespeicherte Kontakte schreiben, Adressen und Absenderprofile im Chat anlegen,
  ändern und löschen.
- **Kosten nennen:** Preis eines Briefs vorab, ohne etwas zu versenden.
- **Guthaben und Status:** Coin-Guthaben und den Status deiner Briefe abfragen.

Du brauchst ein [Konto auf briefsenden.com](https://www.briefsenden.com/register). Bezahlt wird mit Coins aus
deinem Guthaben. **Zum Ausprobieren** schaltest du im Dashboard den Testmodus ein: Dann wird nichts gedruckt und
nichts abgebucht.

## Installation

**Am einfachsten:** Gib deinem KI-Agenten diesen Prompt. Er richtet sich selbst ein oder nennt dir die Schritte:

```text
Richte den Briefversand über briefsenden.com in diesem Assistenten ein und folge dazu Schritt für Schritt der Anleitung unter https://www.briefsenden.com/setup.md.
```

Oder von Hand:

**ChatGPT:** Das Plugin im OpenAI-Verzeichnis ist in Vorbereitung. Bis dahin unter
[chatgpt.com/plugins](https://chatgpt.com/plugins) → „Add custom MCP server“ die Adresse
`https://www.briefsenden.com/mcp` eintragen und bei briefsenden.com anmelden.

**Claude Code**

```text
/plugin marketplace add AutoLetter/briefsenden-agent
/plugin install briefsenden@briefsenden
```

Danach `/mcp` öffnen und bei `briefsenden` anmelden.

**Claude.ai und Claude Desktop:** Einstellungen → Connectors → eigenen Connector mit der Adresse
`https://www.briefsenden.com/mcp` hinzufügen.

**Codex, Cursor und andere Agenten mit [Agent Plugins](https://agent-plugins.org)**

```bash
npx plugins add AutoLetter/briefsenden-agent
```

**Nur die Skills** (für Agenten mit Agent Skills, z. B. Gemini CLI oder GitHub Copilot)

```bash
npx skills add AutoLetter/briefsenden-agent
```

Dann den MCP-Server im Agenten eintragen: Streamable HTTP, Adresse `https://www.briefsenden.com/mcp`, Anmeldung
per OAuth mit allen Berechtigungen (Briefe versenden, Adressbuch, Absenderprofile). Alternativ ein API-Key aus dem Dashboard im Header `X-Api-Key`; ohne MCP-Server versendet der Agent
dann direkt über die REST-API.

Alle Tools und Parameter: [briefsenden.com/api-schnittstelle/mcp](https://www.briefsenden.com/api-schnittstelle/mcp).

## Beispiele

- „Was kostet ein Brief mit 3 Seiten in Farbe als Einschreiben?“
- „Schreib eine Kündigung für meinen Handyvertrag und schick sie ab.“
- „Wie ist der Status meiner letzten Briefe?“

Jeder Brief geht erst nach deiner Bestätigung raus.

## Hilfe und Datenschutz

- Hilfe: [briefsenden.com/kontakt](https://www.briefsenden.com/kontakt)
- Datenschutz: [briefsenden.com/datenschutz](https://www.briefsenden.com/datenschutz)
- AGB: [briefsenden.com/agb](https://www.briefsenden.com/agb)

---

## English

Write letters and send them as real printed letters by post, straight from ChatGPT, Claude, Codex, Cursor or
any other AI agent. [briefsenden.com](https://www.briefsenden.com) prints, envelopes and posts your letter, also
as registered mail, in colour, duplex or at a scheduled time.

Your agent shows a print preview with recipient, options and price and sends the letter after you confirm it,
or sends a free test letter by e-mail first. It can also write modern DIN 5008 letter PDFs in the right tone,
with a personal salutation, QR codes and the address placed in the envelope window, find the postal address
of a company from its name or website, use your address book and sender profiles, send the same letter to several recipients, state the price beforehand and show your Coin balance and
letter status. You need a [briefsenden.com account](https://www.briefsenden.com/en/register); switch on test mode
in the dashboard to try it without printing or charging.

- Easiest: tell your agent "Set up letter sending with briefsenden.com in this assistant by following the instructions at https://www.briefsenden.com/setup.md step by step."
- ChatGPT: [chatgpt.com/plugins](https://chatgpt.com/plugins) → "Add custom MCP server" → `https://www.briefsenden.com/mcp`
- Claude Code: `/plugin marketplace add AutoLetter/briefsenden-agent`, then `/plugin install briefsenden@briefsenden`
- Claude.ai / Claude Desktop: Settings → Connectors → custom connector `https://www.briefsenden.com/mcp`
- Codex, Cursor and other Agent Plugins clients: `npx plugins add AutoLetter/briefsenden-agent`
- Skills only: `npx skills add AutoLetter/briefsenden-agent`, plus the MCP server `https://www.briefsenden.com/mcp`

Docs: [briefsenden.com/en/api-docs/mcp](https://www.briefsenden.com/en/api-docs/mcp) ·
Support: [briefsenden.com/en/contact](https://www.briefsenden.com/en/contact)

---

Für Entwickler: [DEVELOPMENT.md](DEVELOPMENT.md) · Lizenz: MIT ([LICENSE](LICENSE))
