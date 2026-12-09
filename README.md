# briefsenden.com für KI-Agenten

Plugin und Skills für [briefsenden.com](https://www.briefsenden.com): Briefe als PDF nach DIN 5008 schreiben
und als echte, gedruckte Briefe mit der Deutschen Post verschicken, direkt aus ChatGPT, Claude, Codex,
Cursor oder jedem anderen Agenten mit Skills und MCP.

*English below.*

| Teil | Was er tut |
|------|------------|
| `skills/briefsenden` | Versand über den MCP-Server von briefsenden.com: Kosten schätzen, Guthaben prüfen, nach Bestätigung senden, Status abfragen |
| `skills/brief-pdf` | Brief nach DIN 5008 als A4-PDF, die Anschrift sitzt genau im Fenster des Umschlags (Skript `scripts/brief_pdf.py` oder Maße in `references/layout.md`) |
| `mcp.json`, `.mcp.json` | MCP-Server `https://www.briefsenden.com/mcp`, Anmeldung per OAuth im Browser |

Du brauchst ein Konto auf briefsenden.com. Bezahlt wird mit Coins aus deinem Guthaben, jeder Brief geht erst
nach deiner Bestätigung raus. Zum Ausprobieren im Dashboard den Testmodus einschalten: Dann wird nichts
gedruckt und nichts abgebucht.

## Installation

**Claude Code**

```text
/plugin marketplace add gcwioro/briefsenden-agent
/plugin install briefsenden@briefsenden
```

Danach `/mcp` öffnen und bei `briefsenden` anmelden.

**Codex, Cursor, ChatGPT-Desktop und andere Agenten mit [Agent Plugins](https://agent-plugins.org)**

```bash
npx plugins add gcwioro/briefsenden-agent
```

**Nur die Skills** (Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot u. a.)

```bash
npx skills add gcwioro/briefsenden-agent
```

Den MCP-Server dann einmal im Agenten eintragen: Typ Streamable HTTP, URL `https://www.briefsenden.com/mcp`,
Anmeldung per OAuth. Ohne OAuth geht auch ein API-Key aus dem Dashboard im Header `X-Api-Key`
(`bv_live_…` oder `bv_test_…`).

**Claude.ai und Claude Desktop:** unter Einstellungen → Connectors einen eigenen Connector mit der URL
`https://www.briefsenden.com/mcp` anlegen. Die Skills als ZIP je Ordner unter `skills/` hochladen.

**ChatGPT:** Das offizielle Plugin für das OpenAI-Verzeichnis ist in Vorbereitung. Bis dahin unter
[chatgpt.com/plugins](https://chatgpt.com/plugins) → „Add custom MCP server“ die URL eintragen.

Anleitung mit allen Werkzeugen: [briefsenden.com/api-schnittstelle/mcp](https://www.briefsenden.com/api-schnittstelle/mcp).

## PDF ohne Agent erzeugen

```bash
pip install reportlab
python skills/brief-pdf/scripts/brief_pdf.py skills/brief-pdf/assets/example-letter.json brief.pdf
```

## Entwicklung

```bash
pip install reportlab pypdf
python -m unittest discover tests -v
```

Die Tests prüfen, dass das Skript Sperrzonen, Freimachungszone und Anschriftfeld einhält. Die Maße stammen
aus der Versand-Pipeline von briefsenden.com; ändern sie sich dort, hier `brief_pdf.py`, `layout.md` und
die Tests gemeinsam anpassen. Veröffentlichung und Verzeichnisse: [docs/veroeffentlichung.md](docs/veroeffentlichung.md).

---

## English

Plugin and skills for [briefsenden.com](https://www.briefsenden.com): write letters as DIN 5008 PDFs and send
them as real printed letters by Deutsche Post from ChatGPT, Claude, Codex, Cursor or any agent with skills
and MCP. You need a briefsenden.com account; letters are paid with Coins and sent only after you confirm.

- Claude Code: `/plugin marketplace add gcwioro/briefsenden-agent`, then `/plugin install briefsenden@briefsenden`
- Agent Plugins (Codex, Cursor, ChatGPT desktop …): `npx plugins add gcwioro/briefsenden-agent`
- Skills only: `npx skills add gcwioro/briefsenden-agent`, plus the MCP server
  `https://www.briefsenden.com/mcp` (Streamable HTTP, OAuth)

Docs: [briefsenden.com/en/api-docs/mcp](https://www.briefsenden.com/en/api-docs/mcp).

## Lizenz

MIT, siehe [LICENSE](LICENSE).
