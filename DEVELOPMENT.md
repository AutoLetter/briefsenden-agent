# Entwicklung, Packen und Veröffentlichen

Für Entwickler von briefsenden.com. Kunden lesen die [README](README.md).

## Aufbau

Ein Repo, ein Satz Skills, mehrere Manifeste:

| Datei | Für |
|-------|-----|
| `plugin.json` + `mcp.json` | [Agent Plugins 1.0](https://agent-plugins.org) (ChatGPT, Codex, Cursor, `npx plugins`). `extensions.com.openai` ist der Eintrag im OpenAI-Plugin-Verzeichnis (Texte, Logos, URLs, Review-Testfälle, Übersetzungen) |
| `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.mcp.json` | Claude Code (eigenes Format, liest `plugin.json` nicht) |
| `skills/*/SKILL.md` | Agent Skills; alle Formate lesen sie aus `skills/` |
| `assets/` | Logo für Verzeichnisse und ChatGPT |
| `scripts/package.py` | prüft die Manifeste und baut das ZIP für OpenAI |
| `review/` | Dateien für das OpenAI-Review (Beispiel-PDF der Testfälle), nicht im ZIP |
| `tests/` | Tests für `brief_pdf.py` |

Die Tools selbst kommen vom MCP-Server `https://www.briefsenden.com/mcp` aus dem privaten Haupt-Repo
(`McpEndpoints`, Doku dort in `docs/agent-plugin.md`). Dieses Repo enthält keinen Server-Code.

### Was am Haupt-Repo hängt

- **Adressfeld:** `skills/brief-pdf/scripts/brief_pdf.py`, `scripts/check_pdf.py`, `references/layout.md` und
  `tests/test_brief_pdf.py`
  bilden `DhlRestrictedZones` und `AddressWindowPositions` nach (Sichtfenster 23–103 × 45–90 mm, Freimachungszone
  23–108 × 50,5–69 mm, Empfänger ab 70 mm bei x = 25 mm, Rand 2,05 mm, linker Streifen 12 mm ab 90 mm).
  Ändern sich die Maße dort, alle vier Dateien gemeinsam anpassen.
- **Tools, Parameter, Status:** `skills/briefsenden/SKILL.md` und die Review-Testfälle in `plugin.json` nennen
  `McpTools` und `LetterStatus`. Neue Tools oder umbenannte Parameter hier nachziehen. Review-Testfälle nennen
  in `tools_triggered` nur MCP-Tools.
- **Nur MCP:** Die Skills machen keine REST-Aufrufe, die kein MCP-Tool auch kann. `references/rest-api.md`
  (Versand per curl ohne MCP) deckt nur Guthaben, Preis, Versand und Status ab. Serienbriefe und Webhooks haben
  kein MCP-Tool; die Skills verweisen dafür auf die Weboberfläche.
- **Platzhalter und CSV:** `skills/brief-pdf/references/serienbrief.md` und `PLACEHOLDERS` in `brief_pdf.py` und
  `check_pdf.py`
  folgen `GreetingRules`/`GreetingService` (Backend) und `CSV_TEMPLATE_HEADERS`/`ALIAS_MAP` in
  `briefversand-frontend/src/utils/csvParser.ts`.
- **Schrift:** `skills/brief-pdf/assets/fonts/` enthält Inter (SIL Open Font License, `OFL.txt`) für alles außer
  dem Adressfeld; das Adressfeld bleibt Helvetica, weil `PdfAddressExtractor` es liest.
- **Links:** `skills/briefsenden/SKILL.md` (Abschnitt „Links“) und `references/presentation.md` bauen Links selbst,
  kein Tool liefert URLs: Briefseite `/dashboard/briefe/{id}` (Vorschau, PDF-Download, Stornieren solange wartend),
  `/dashboard/briefe`, `/dashboard/adressbuch`, `/dashboard/absenderprofile`, `/dashboard/senden?modus=serie`,
  `/dashboard/einstellungen/testmodus`, `/dashboard/senden` und `/dashboard/email-eingang/einrichtung` (Ausweg ohne
  Versandrecht), `/kontakt` (Router `briefversand-frontend/src/router/index.ts`) und die
  DHL-Sendungsverfolgung mit `trackingNumber` wie `TrackingNumber.vue`. Nie die Guthabenseite verlinken (§ 5.1).
- **OAuth:** `mcp.json` nennt `/api/oauth/authorize`, `/api/oauth/token`, `/api/oauth/register`.

## UI-Elemente

In ChatGPT und Claude (Standard MCP Apps) zeigt nur `preview_letter` eine Karte: Versandkarte mit Druckvorschau und
Button „Jetzt senden“ bzw. „Als Testbrief senden“. Status- und Listenkarte für `get_letter`/`list_letters` sind
zurückgestellt (Issue #590); bis dahin stellen die Skills Status selbst als Text und Tabelle dar
(`skills/briefsenden/references/presentation.md`). Kommt eine Karte dazu, den Skill-Abschnitt „The preview card“
anpassen, damit Text und Karte sich nicht doppeln.

- **Quelle:** im Haupt-Repo unter `briefversand-frontend/libs/mcp-widgets`, gebaut nach
  `Briefversand/src/Briefversand.Api/McpWidgetHtml/*.html`.
- **Auslieferung:** der MCP-Server liefert sie als `ui://briefsenden/{send-letter,letter-status,letter-list}-v1.html`
  aus (MIME `text/html;profile=mcp-app`); heute nur `send-letter-v1.html`.
- **Nicht in diesem Repo und nicht im ZIP.** Änderungen gehen mit dem Backend-Deploy live; OpenAI übernimmt sie per
  täglichem Scan, ein neues ZIP ist dafür nicht nötig.
- Die Skills beschreiben nur, was die Karten auslösen (`previewId`, `test`), nicht ihr Aussehen.

## Lokal arbeiten

```bash
pip install reportlab pypdf pymupdf
python -m unittest discover tests -v                     # Layout und Sperrzonen
python skills/brief-pdf/scripts/brief_pdf.py skills/brief-pdf/assets/example-letter.json brief.pdf
claude plugin validate .                                  # Claude-Code-Manifeste
python scripts/package.py                                 # Manifeste prüfen, ZIP nach dist/
```

Die CI (`.github/workflows/test.yml`) führt Tests und JSON-Prüfung bei jedem Push und PR aus.

### Plugin vor dem Release ausprobieren

- **Claude Code:** `claude --plugin-dir .` startet mit dem Plugin aus dem Arbeitsordner; oder
  `/plugin marketplace add ./` und `/plugin install briefsenden@briefsenden`.
- **ChatGPT:** [chatgpt.com/plugins](https://chatgpt.com/plugins) → „+“ → „Add custom MCP server“ mit
  `https://www.briefsenden.com/mcp`, OAuth, „Create as a plugin“. Im Work-Modus mit `@` auswählen. Skills und
  Texte aus diesem Repo sieht ChatGPT erst nach dem Upload des ZIPs (Entwurf im Dashboard).
- **Codex / ChatGPT-Desktop:** `codex plugin marketplace add ./` oder einen Eintrag in
  `~/.agents/plugins/marketplace.json`, danach die App neu starten.
- **Gegen den lokalen Server:** URL in einer Kopie von `.mcp.json` auf `http://localhost:8080/mcp` setzen (nicht
  committen). Testkonten nur lokal oder im Testmodus, nie mit echten Empfängern.

## Neue Version veröffentlichen

1. **Änderungen** per PR auf `main`, CI grün.
2. **Version heben** (SemVer) in `plugin.json` **und** `.claude-plugin/plugin.json` gleich:
   Patch für Textkorrekturen, Minor für neue Skills oder Fähigkeiten, Major, wenn Nutzer etwas neu einrichten müssen.
3. **`CHANGELOG.md`:** Abschnitt `## X.Y.Z` oben anlegen. `publication.release_notes` in `plugin.json` auf eine
   kurze Zusammenfassung davon setzen.
4. **Prüfen:** `python scripts/package.py` (gleiche Versionen, CHANGELOG-Abschnitt, gültiges JSON) und
   `claude plugin validate .`.
5. **Committen** (im PR oder direkt) und nach `main` bringen. Einen Tag braucht es nicht.
6. **Release:** Der Workflow `.github/workflows/release.yml` läuft bei jedem Push auf `main`. Gibt es für die Version
   aus `plugin.json` noch kein Release, testet er, baut `briefsenden-plugin-X.Y.Z.zip` und legt das GitHub-Release
   samt Tag `vX.Y.Z` mit dem CHANGELOG-Abschnitt und dem ZIP an; sonst endet er ohne Änderung. Ein von Hand gepushter
   Tag `vX.Y.Z` löst ihn ebenfalls aus.
7. **Skills-Index auf briefsenden.com:** Im Haupt-Repo `AGENT_SKILLS_SOURCE.ref` in
   `briefversand-frontend/src/plugins/agent-skills.ts` auf den neuen Tag heben (PR).
8. **Verteilen:**
   - **Claude Code, Agent Plugins, Skills:** lesen direkt aus dem Repo. Nutzer holen die neue Version mit
     `/plugin marketplace update briefsenden` bzw. erneutem `npx plugins add` / `npx skills add`.
   - **OpenAI-Verzeichnis:** Geänderte Texte, Logos oder Skills brauchen ein neues Review: das ZIP aus dem Release im
     Dashboard als neue Version hochladen und einreichen (Schritte unten). Änderungen nur an Tools des MCP-Servers
     übernimmt OpenAI ohne neues ZIP per täglichem Scan (im Dashboard auch „Rescan“).
   - **Anthropic-Verzeichnis:** übernimmt Updates aus dem Repo; bei neuen Fähigkeiten die Beschreibung dort prüfen.

## Packen

`python scripts/package.py` baut `dist/briefsenden-plugin-<version>.zip` mit genau dem, was OpenAI liest:
`plugin.json`, `mcp.json`, `skills/`, `assets/` (ohne `__pycache__`). Vorher bricht es ab, wenn die Versionen in den
beiden Manifesten abweichen, der CHANGELOG-Abschnitt fehlt, `onboardingSkill` nicht existiert oder ein Manifest kein
gültiges JSON ist. Zugangsdaten für das Review (`test_credentials`, `reviewer_instructions`) gehören nie ins ZIP,
OpenAI lehnt sie dort ab.

## Erstveröffentlichung im OpenAI-Plugin-Verzeichnis (ChatGPT und Codex)

Doku: <https://developers.openai.com/plugins/deploy/submission>, Richtlinien:
<https://developers.openai.com/plugins/plugin-guidelines>.

1. **Organisation verifizieren** (platform.openai.com → Settings → Organization → General). Der Herausgeber muss zur
   Verifizierung passen (`developerName`: AutoLetter GmbH). Einreichen dürfen Owner oder Mitglieder mit
   `api.apps.write`.
2. **Projekt mit Datenresidenz „Global“** wählen. Projekte mit EU-Residenz können keine Plugins mit MCP-Server
   einreichen; die Residenz lässt sich nicht ändern, dann ein neues Projekt anlegen.
3. **ZIP** aus dem GitHub-Release (oder `python scripts/package.py`) unter
   [platform.openai.com/plugins](https://platform.openai.com/plugins) → „Upload new or existing plugin“ hochladen,
   Fehler beheben, neu hochladen (`mcp_auth_incomplete` = Angaben unter `extensions.com.openai.auth` in `mcp.json`
   unvollständig).
4. **MCP verbinden:** Das Dashboard gibt ein Challenge-Token aus. Es muss als reiner Text (kein JSON) unter
   `https://www.briefsenden.com/.well-known/openai-apps-challenge` liegen: im Haupt-Repo als
   `briefversand-frontend/public/.well-known/openai-apps-challenge` committen, Frontend-Deploy abwarten. Danach
   OAuth durchlaufen und den Tool-Scan abwarten.
5. **Review-Details im Dashboard** (nie ins ZIP): Demo-Konto ohne 2FA, Magic-Link oder E-Mail-Code, mit
   Beispielbriefen, im **Testmodus** (nichts wird gedruckt oder berechnet), Login-URL `https://www.briefsenden.com/login`.
6. **Demo-Video** aufnehmen (Kosten schätzen, Bestätigung, Versand, Status) und als `review.demo_recording_url` in
   `plugin.json` eintragen; dafür eine Patch-Version.
7. Richtlinien-Bestätigungen abhaken, einreichen. Nach der Freigabe selbst veröffentlichen.

Offen vor der ersten Einreichung:

- `review.demo_recording_url` fehlt (Pflicht für Plugins mit MCP-Server).
- Kommerz: `review.commerce` ist `true` mit Beschreibung. Ob das Ausgeben vorhandenen Guthabens als Kommerz zählt,
  regeln die Richtlinien nicht; im Zweifel beim OpenAI-Support schriftlich klären. Plugin-Texte und Tool-Antworten
  dürfen nie direkt auf eine Bezahlseite verlinken (§ 5.1).
- `mcp.json` legt `extensions` an den Server, wie OpenAI es verlangt; das Schema von agent-plugins.org erlaubt dort
  keine weiteren Felder. Scheitert ein anderer Client daran, meldet sich das beim Installieren.
- Kategorie `Productivity` gegen die Liste im Dashboard prüfen.

## Vorgaben von OpenAI (geprüft 11.12.2026)

Aus <https://developers.openai.com/plugins> (concepts/plugins, build/skills, build/plugins, deploy/connect-chatgpt,
deploy/submission, guides/submit-claude-plugin). Vor einer Einreichung dort neu lesen, die Seiten ändern sich.

- **Aufbau:** Ein Plugin ist Skills plus höchstens ein verbundener MCP-Server; Tools, Anmeldung und UI gehören zum
  Server („UI and authentication remain part of the MCP server integration“). Das ZIP enthält `plugin.json`, `mcp.json`,
  `skills/` und `assets/` in der Wurzel, nie Zugangsdaten oder Hinweise für Prüfer, keine Hooks und keine `apps`.
- **Grenzen in `plugin.json`:** `name` ≤ 64, `description` ≤ 4000, höchstens 25 `keywords`; `displayName` ≤ 30,
  `shortDescription` ≤ 30, `longDescription` ≤ 4000, `developerName` ≤ 80, höchstens 20 `capabilities` mit je ≤ 120,
  höchstens drei `defaultPrompt` mit je ≤ 128, Listen-URLs ≤ 1024; Icons quadratisch, mindestens 48 px, höchstens 5 MiB.
  Übersetzungen: `subtitle` ≤ 30, `description` ≤ 4000; das Verzeichnis zeigt sie noch nicht an.
  `scripts/package.py` prüft diese Grenzen bisher nicht.
- **Kopplung der Manifeste:** `scripts/package.py` bricht ab, wenn `plugin.json` und `.claude-plugin/plugin.json` in
  `name`, `author`, `homepage`, `repository`, `license` oder der Datenschutz-URL abweichen, die Claude-Keywords keine
  Teilmenge sind, `marketplace.json` das Plugin anders nennt, `mcp.json` und `.mcp.json` andere Server oder Adressen
  nennen oder ein `agents/openai.yaml` einen Server nennt, den `mcp.json` nicht kennt (`tests/test_package.py`).
  `description` und `keywords` dürfen für Claude kürzer sein.
- **Review:** fünf positive und drei negative Testfälle, ein Demo-Video, Release Notes; Zugangsdaten nur im Dashboard.
- **Skills:** Pflicht sind `name` und `description` im Frontmatter; die Beschreibung entscheidet, wann das Modell den
  Skill erwägt. `SKILL.md` knapp halten, Details nach `references/`, Vorlagen nach `assets/`, `scripts/` nur für
  Berechnung oder Dateiverarbeitung. Braucht ein Skill den MCP-Server, verlangt die Doku die Abhängigkeit in
  `agents/openai.yaml` (`dependencies.tools` mit `type: "mcp"`, `value`, `transport: "streamable_http"`, `url`):
  `skills/briefsenden/agents/openai.yaml`. `value` ist laut Schema nur ein „Identifier“, die Beispiele von OpenAI
  nehmen den Servernamen; hier der Name aus `mcp.json`. `brief-pdf` braucht den Server nicht.
- **Nicht belegt:** in welcher Umgebung Skill-Skripte laufen und ob sie ins Netz dürfen. Der Upload per `curl` an die
  `uploadUrl` von `create_upload` kann in ChatGPT also scheitern; der Skill muss den Ausweichweg (`pdfFile`,
  `pdfUrl`, `pdfBase64`) behalten. Zu Base64, Uploads und Dateigrößen sagt die Doku nichts.
- **Updates:** Texte, Assets und Skills brauchen ein neues ZIP mit neuer Version. Den MCP-Server scannt OpenAI
  täglich; neue Tools gelten erst nach Prüfung, bis dahin bleiben die freigegebenen Schemas maßgeblich. Der Server
  darf freigegebene Tools und Parameter deshalb nicht entfernen oder umbenennen.
- **Claude-Plugin bei OpenAI:** Das Portal wandelt `.claude-plugin/plugin.json` um, verlässt sich aber nicht auf
  `.mcp.json` oder `marketplace.json`; Freigaben aus Claude-Verzeichnissen gelten nicht. Wir reichen das portable Paket
  (`plugin.json` + `mcp.json`) ein.
- **Beispiel-Repo `openai/openai-apps-sdk-examples`:** älter als die Doku (`text/html+skybridge`, Assets von einer
  `BASE_URL`, SSE im Node-Server). Kein Vorbild für MIME-Typ und Auslieferung; maßgeblich ist build/chatgpt-ui.

## MCP Registry (`server.json`)

`server.json` ist der Eintrag des MCP-Servers (`https://www.briefsenden.com/mcp`) im offiziellen
[MCP Registry](https://registry.modelcontextprotocol.io/) als `com.briefsenden/mcp`. Er liegt hier, damit Verzeichnisse
ihn neben Plugin, Lizenz und Changelog öffentlich lesen können (User, 14.12.2026).

**Zwei Versionen:** `version` in `server.json` ist die Version des **MCP-Servers** (`McpEndpoints.ServerVersion` und
Server Card im Haupt-Repo `noborder0/briefsenden`). Die Version in `plugin.json` ist die von Plugin und Skills. Beide
steigen unabhängig voneinander.

**Ablauf bei einer neuen Serverversion:**

1. Im Haupt-Repo `McpEndpoints.ServerVersion` und die Server Card
   (`briefversand-frontend/public/.well-known/mcp/server-card.json`) heben und deployen.
2. Hier `server.json` auf dieselben Werte bringen: `name`, `version`, `title`, `description` (≤ 100 Zeichen),
   `websiteUrl`, `repository`, `icons`, `remotes`. PR auf `main`.
3. Der Workflow `.github/workflows/mcp-registry.yml` läuft bei jeder Änderung an `server.json` auf `main`. Er vergleicht
   diese Felder mit der Live-Server-Card auf briefsenden.com und bricht ab, wenn der Server noch nicht deployt ist oder
   die `version` schon im Registry steht. Sonst meldet er sich per DNS an, veröffentlicht und prüft die Suche des
   Registry. Von Hand: `gh workflow run mcp-registry.yml -R AutoLetter/briefsenden-agent` (mit `-f verify_only=true`
   nur prüfen).

**Schlüssel:** Das Registry prüft per DNS, dass der Namensraum `com.briefsenden` uns gehört. Der Workflow liest den
privaten Ed25519-Schlüssel (Hex) aus dem Repo-Secret `MCP_PRIVATE_KEY`; der öffentliche Schlüssel steht im TXT-Eintrag
der Apex-Domain `briefsenden.com`. `key.pem` und `mcp-publisher` nie committen (`.gitignore`). Neuer Schlüssel:

```bash
openssl genpkey -algorithm Ed25519 -out key.pem
# TXT-Eintrag auf briefsenden.com (nicht unter einer Subdomain):
echo "v=MCPv1; k=ed25519; p=$(openssl pkey -in key.pem -pubout -outform DER | tail -c 32 | base64)"
# Secret setzen (Hex des privaten Schlüssels):
openssl pkey -in key.pem -noout -text | sed -n '/priv:/,/pub:/p' | sed '1d;$d' | tr -d ' :\n' \
  | gh secret set MCP_PRIVATE_KEY -R AutoLetter/briefsenden-agent
```

TXT-Eintrag und Secret immer gemeinsam tauschen, danach `key.pem` löschen oder im Passwortmanager ablegen.

## Weitere Verzeichnisse

| Verzeichnis | Weg |
|-------------|-----|
| Claude Code, eigener Marketplace | dieses Repo (`/plugin marketplace add AutoLetter/briefsenden-agent`) |
| Anthropic-Verzeichnis `claude-plugins-official` | Einreichung über das Formular von Anthropic (<https://docs.claude.com/en/docs/claude-code/plugin-marketplaces>) |
| skills.sh (Vercel) | listet Skills, sobald sie per `npx skills add AutoLetter/briefsenden-agent` installiert werden |
| SkillsMP | durchsucht GitHub selbst nach `SKILL.md` |
| Cursor Marketplace | Einreichung über cursor.com, Paket = dieses Repo (Agent Plugins) |
| MCP Registry | `com.briefsenden/mcp`, `server.json` in diesem Repo, siehe „MCP Registry“ unten |

ClawHub bewusst nicht (dort wurde über eine Malware-Kampagne berichtet).
