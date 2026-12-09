# Veröffentlichung

Ein Repo, ein Satz Skills, mehrere Manifeste:

| Datei | Für |
|-------|-----|
| `plugin.json` + `mcp.json` | Agent Plugins 1.0 (ChatGPT, Codex, Cursor, `npx plugins`); `extensions.com.openai` = Eintrag im OpenAI-Verzeichnis |
| `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.mcp.json` | Claude Code (eigenes Format, liest `plugin.json` nicht) |
| `skills/*/SKILL.md` | Agent Skills, von allen Formaten aus `skills/` gelesen |

Version bei jeder Änderung in `plugin.json` **und** `.claude-plugin/plugin.json` gleich heben, dann Tag
`vX.Y.Z` und GitHub-Release.

## OpenAI-Plugin-Verzeichnis (ChatGPT und Codex)

Doku: <https://developers.openai.com/plugins/deploy/submission>, Richtlinien
<https://developers.openai.com/plugins/plugin-guidelines>.

1. **Organisation verifizieren** (platform.openai.com → Settings → Organization → General). Der Herausgeber
   muss zur Verifizierung passen (`developerName`: AutoLetter GmbH).
2. **Projekt mit Datenresidenz „Global“** wählen. Projekte mit EU-Residenz können keine Plugins mit
   MCP-Server einreichen; die Residenz eines Projekts lässt sich nicht ändern, ggf. neues Projekt anlegen.
3. **ZIP bauen** (nur die Dateien des Plugins):
   ```bash
   git archive --format=zip -o briefsenden-plugin.zip HEAD plugin.json mcp.json skills assets
   ```
4. platform.openai.com/plugins → „Upload new or existing plugin“ → ZIP hochladen, Fehler beheben, neu hochladen.
5. **MCP verbinden:** Das Dashboard gibt ein Challenge-Token aus. Es muss als reiner Text unter
   `https://www.briefsenden.com/.well-known/openai-apps-challenge` liegen (Datei im Frontend-Repo unter
   `briefversand-frontend/public/.well-known/`, Deploy nötig). Dann OAuth durchlaufen und den Tool-Scan abwarten.
6. **Review-Details im Dashboard** (nie ins ZIP): Demo-Konto ohne 2FA/Magic-Link mit Beispielbriefen, im
   **Testmodus** (nichts wird gedruckt oder berechnet), Login-URL `https://www.briefsenden.com/login`.
7. **Demo-Video** (`review.demo_recording_url` in `plugin.json`) aufnehmen und verlinken: Kosten schätzen,
   Bestätigung, Versand, Status.
8. Einreichen, nach Freigabe selbst veröffentlichen.

Offen vor dem Einreichen:

- `review.demo_recording_url` fehlt noch (Pflicht für MCP-Plugins).
- Kommerz: `review.commerce` ist `true` mit Beschreibung. Ob das Ausgeben von vorhandenem Guthaben unter
  „Kommerz“ fällt, regeln die Richtlinien nicht; ggf. beim OpenAI-Support schriftlich klären. Der Plugin-Text
  und die Tool-Antworten dürfen nie direkt auf eine Bezahlseite verlinken (§ 5.1).
- `mcp.json` legt `extensions` an den Server, wie OpenAI es verlangt; das Schema von agent-plugins.org
  erlaubt dort keine weiteren Felder. Falls ein anderer Client daran scheitert, meldet der Upload es.
- Kategorie `Productivity` gegen die Liste im Dashboard prüfen.

Änderungen an Tools des MCP-Servers übernimmt OpenAI per täglichem Scan; Metadaten und Skills brauchen ein
neues ZIP und ein neues Review.

## Anthropic (Claude Code)

- Eigener Marketplace: läuft über dieses Repo (`/plugin marketplace add gcwioro/briefsenden-agent`).
- Offizielles Verzeichnis `claude-plugins-official`: Einreichung über das Formular von Anthropic
  (<https://docs.claude.com/en/docs/claude-code/plugin-marketplaces>).

## Weitere Verzeichnisse

| Verzeichnis | Weg |
|-------------|-----|
| skills.sh (Vercel) | listet Skills, sobald sie per `npx skills add gcwioro/briefsenden-agent` installiert werden |
| SkillsMP | durchsucht GitHub selbst nach `SKILL.md` |
| Cursor Marketplace | Einreichung über cursor.com, Paket = dieses Repo (Agent Plugins) |
| MCP Registry | `com.briefsenden/mcp`, gepflegt im Haupt-Repo (`docs/mcp-registry/`) |

ClawHub bewusst nicht (dort wurde über eine Malware-Kampagne berichtet).
