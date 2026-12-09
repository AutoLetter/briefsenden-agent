# Changelog

Versionen nach [SemVer](https://semver.org/lang/de/). Der Abschnitt der jeweiligen Version ist der Text des
GitHub-Releases und die Grundlage für `publication.release_notes` in `plugin.json`.

## 1.1.0

- Skill `briefsenden`: Druckvorschau mit `preview_letter` vor jedem Versand; `send_letter` verschickt danach genau
  den Brief aus der Vorschau (`previewId`), eine Wiederholung schickt ihn nicht doppelt.
- Kostenloser Testbrief mit `test: true`: wird nicht gedruckt, kommt per E-Mail. Der Agent bietet ihn an, wenn das
  Guthaben nicht reicht.
- Review-Testfall Versand: über Vorschau und `previewId`.

## 1.0.0

- Skill `briefsenden`: Briefe über den MCP-Server von briefsenden.com versenden, Kosten schätzen, Guthaben und
  Status abfragen.
- Skill `brief-pdf`: Brief nach DIN 5008 als A4-PDF mit der Anschrift im Sichtfenster.
- Manifeste für Agent Plugins (ChatGPT, Codex, Cursor) und Claude Code.
