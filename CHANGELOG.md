# Changelog

Versionen nach [SemVer](https://semver.org/lang/de/). Der Abschnitt der jeweiligen Version ist der Text des
GitHub-Releases und die Grundlage für `publication.release_notes` in `plugin.json`. Unter der Überschrift steht das
Datum der Veröffentlichung (Datum des Tags); die Überschrift selbst bleibt `## <Version>`, `package.py` und `release.yml`
suchen genau diese Zeile.

## 1.5.2

Veröffentlicht am 2026-12-30.

- Skill `brief-pdf`: `{{Anrede}}` ergibt immer die deutsche Anredezeile, `{{salutation}}` immer die englische, unabhängig
  von der Kontosprache. `{{Datum}}` ist bei geplanten Briefen der geplante Versandtag.

## 1.5.1

Veröffentlicht am 2026-12-18.

- Skill `briefsenden`: Einschreiben neutral beschrieben. Keine Art gilt mehr als sicherer Zugangsnachweis oder als
  „empfohlen für Kündigungen“: Die Deutsche Post nennt Einwurf und Übergabe für Kündigungen, und das
  Bundesarbeitsgericht hat am 07.05.2026 (2 AZR 184/25) auch dem Auslieferungsbeleg des Einwurf-Einschreibens im
  Verfahren von 2023 den Anscheinsbeweis abgesprochen. Der Agent verweist für die Unterschiede auf
  briefsenden.com/ratgeber/einschreiben.
- Skill `brief-pdf`: Hinweis auf das Einschreiben ohne „als Nachweis“.

## 1.5.0

Veröffentlicht am 2026-12-14.

- Skill `briefsenden`: `get_letter` und `list_letters` zeigen in ChatGPT und den Claude-Apps jetzt eine Karte
  (Briefstatus mit Verlauf, Briefliste mit Klick auf einen Brief; MCP-Server mit den Widgets `letter-status` und
  `letter-list`). Der Agent wiederholt dort Verlauf und Tabelle nicht mehr als Text, sondern nennt Status,
  nächsten Schritt und Auffälliges. In Hosts ohne Karten bleibt die volle Darstellung.
- Skill `briefsenden`: Die Vorschau-Karte ist neu beschrieben: Blättern durch die ersten fünf Seiten, Guthaben
  nach dem Versand, „Guthaben aufladen“ bei zu wenig Guthaben.
- Skill `briefsenden`: Die Karten zeigen Beträge zuerst in Euro, umschaltbar auf Coins.
- README: Der Einrichtungs-Prompt ist neu formuliert, wie auf briefsenden.com.

## 1.4.0

Veröffentlicht am 2026-12-12.

- Skill `briefsenden`: Ein lokales PDF geht nicht mehr als Base64 durch das Gespräch. Der Agent ruft `create_upload`
  (MCP-Server ab 1.4.0), lädt die Datei per `curl -T` an die einmalige `uploadUrl` und nennt nur die `uploadId`
  (`pdfUploadId`, für Briefköpfe `letterheadUploadId`). `pdfBase64` bleibt der Ausweichweg, wenn das Tool fehlt oder
  der Agent die Adresse nicht erreicht.
- Skill `brief-pdf`: `--base64` und der Hinweis von `check_pdf.py` verweisen auf den Upload.
- Skill `briefsenden`: `agents/openai.yaml` nennt den MCP-Server als Abhängigkeit, wie OpenAI es für Skills mit
  MCP-Tools verlangt.
- `scripts/package.py` prüft, dass die Manifeste für OpenAI und Claude, die beiden MCP-Konfigurationen und
  `agents/openai.yaml` zueinander passen.

## 1.3.2

Veröffentlicht am 2026-12-11.

- Skill `briefsenden`: neuer Abschnitt „Missing permission“. Fehlt der Verbindung das Recht zum Versand
  (`letters:write`, in Claude „This connector requires additional permissions“), fordert der Agent einmal zum
  Neuverbinden auf und nennt, dass die Zustimmungsseite „Briefe versenden“ zeigen muss. Hilft das nicht, schlägt er
  kein weiteres Neuverbinden vor, sondern bietet den Versand über die Senden-Seite oder den E-Mail-Eingang an und
  verweist mit dem Fehlertext an den Support.
- Skill `briefsenden`: Beim Verbinden, Neuverbinden und beim eigenen Token fordert der Agent immer alle Scopes der
  Tools auf einmal an, nie nur Lesen oder nur den gerade fehlenden. `references/rest-api.md` und README ebenso.
- Skill `briefsenden`: Straße, Hausnummer und PLZ des Empfängers Zeichen für Zeichen mit der Quelle vergleichen.

## 1.3.1

Veröffentlicht am 2026-12-11.

- Das Repo liegt jetzt unter `AutoLetter/briefsenden-agent`. Links und Installationsbefehle in `plugin.json`,
  `README.md` und `DEVELOPMENT.md` zeigen auf die neue Adresse; die alte leitet weiter. Keine Änderung an den
  Skills.

## 1.3.0

Veröffentlicht am 2026-12-09.

- Skill `briefsenden`: `preview_letter` bekommt `agent` mit dem Produktnamen des Assistenten, REST-Aufrufe den
  Header `X-Briefsenden-Agent`. briefsenden.com zeigt den Agenten als Quelle des Briefs (ChatGPT, Claude,
  Codex, Gemini, sonst KI-Agent).
- Claude Code (`.mcp.json`): sendet `X-Briefsenden-Agent: claude` an den MCP-Server.
- Skill `brief-pdf`: Beschreibung auf Zweck und Auslöser gekürzt (546 statt 1190 Zeichen, Grenze 1024). Die
  Funktionen stehen im Skill selbst und in `references/`, die der Agent erst nach der Aktivierung liest.

## 1.2.0

Veröffentlicht am 2026-12-09.

- Skill `briefsenden`: Ablauf von der Anfrage bis zum Status. Holt Absender, Guthaben und Adressbuch selbst,
  fragt Fehlendes in einer Runde mit Antwortvorschlägen (Empfehlung zuerst), zeigt vor der Bestätigung eine
  Versandübersicht mit Preis und Auswahl (senden, Testbrief, ändern, abbrechen), ruft nach dem Versand
  `get_letter` auf und nennt Status, Link zur Briefseite (ansehen, herunterladen, drucken) und passende nächste
  Schritte. Status als Tabelle und Zeitleiste mit DHL-Sendungsverfolgung bei Einschreiben, Problemfälle mit
  Lösung, Serverhinweise in der Sprache des Nutzers. Neue Referenz `references/presentation.md`.
- Skill `briefsenden`: korrigiert, dass nur `preview_letter` eine Karte zeigt; `get_letter` und `list_letters`
  stellt der Agent selbst dar.
- Skill `brief-pdf`: Vorgehen je Dokumentart, Übergabe mit Vorschaubild und Link, Änderungswünsche auf dem
  gespeicherten JSON ohne erneutes Fragen. Neue Referenz `references/design.md` (Gestaltung nach Anlass, Wünsche
  in Worten, freie Dokumente).
- `brief_pdf.py`: Überschriften, Aufzählungen, nummerierte Listen, Tabellen mit Summe (Beträge rechtsbündig,
  Kopf auf Folgeseiten wiederholt), `**fett**` in Absätzen, Schrift Inter, Helvetica, Times oder eigene TTF,
  Anlagen mit angehängten PDFs; Grußformel und Unterschrift bleiben auf einer Seite.
- Neues Skript `check_pdf.py`: prüft jedes PDF gegen Freimachungszone, Rand, linken Streifen und Adressfeld,
  liest die Anschrift im Fenster und rendert Seitenbilder mit eingezeichneten Zonen. Braucht PyMuPDF.
- Review-Testfall Versand: Absender aus `list_sender_profiles`, nach `send_letter` folgt `get_letter`.
- Skill `briefsenden`: Preise zuerst in Euro („ca. 4,90 € (490 Coins)“); mit dem Auswahl-Tool des Hosts werden
  die Antwortmöglichkeiten nicht zusätzlich als Liste wiederholt.
- `brief_pdf.py`: zwei Leerzeilen zwischen Betreff und Anrede (DIN 5008); kurze einseitige Briefe bekommen mehr
  Abstand, statt oben auf der Seite zu enden. Skill `brief-pdf`: Kennnummern, Beträge und Fristen fett im Text;
  Dokumente, die nicht per Post gehen (Aushang, Flyer), ohne Prüfung der Postzonen.
- Skill `briefsenden`: in ChatGPT hochgeladene PDFs gehen als `pdfFile` an den Server. REST-Referenz mit
  Vorschau (`POST /letters/preview`) und Versand als Multipart über `POST /letters`.

## 1.1.2

Veröffentlicht am 2026-12-09.

- Plugin-Eintrag (`plugin.json`): Adressbuch und Absenderprofile als Fähigkeit, in den Beschreibungen und
  den Release-Notes. Die Tools dafür (`list_addresses`, `list_sender_profiles` …) sind live.
- README: Adressbuch und Absenderprofile.
- `review.test_cases`: `tools_triggered` als String (`"a, b"`) statt Array; der Import in ChatGPT lehnte das Array ab.

## 1.1.1

Veröffentlicht am 2026-12-09.

- Plugin-Eintrag (`plugin.json`): Fähigkeiten und Beschreibungen nennen nur noch, was die Tools des Plugins
  können. Adresssuche im Web und Serienbriefe sind aus dem Listing entfernt; die Skills beschreiben beides
  weiterhin.

## 1.1.0

Veröffentlicht am 2026-12-09.

- Skill `briefsenden`: Druckvorschau mit `preview_letter` vor jedem Versand; `send_letter` verschickt danach genau
  den Brief aus der Vorschau (`previewId`), eine Wiederholung schickt ihn nicht doppelt.
- Kostenloser Testbrief mit `test: true`: wird nicht gedruckt, kommt per E-Mail. Der Agent bietet ihn an, wenn das
  Guthaben nicht reicht.
- Review-Testfall Versand: über Vorschau und `previewId`.
- Skill `briefsenden`: Adressbuch und Absenderprofile über die neuen MCP-Tools, Einschreiben-Vorschlag bei
  rechtlich relevanten Briefen, mehrere Empfänger mit einer Sammelbestätigung, Referenz für den Versand per
  REST-API und curl ohne MCP-Server.
- Skill `brief-pdf`: Postanschrift von Firmen, Behörden und Websites finden (Adressbuch, zweckgebundene
  Adresse, Impressum) und zur Bestätigung vorschlagen; persönliche Anrede; Ton nach Anlass; modernes Layout mit
  eingebetteter Schrift Inter, Akzentfarbe, Logo und Fußzeile; QR-Codes für Links; Serienbrief-Vorlagen mit
  den Platzhaltern von briefsenden.com (`{{Anrede}}`, `{{Vorname}}` …), vollständig eingebetteter Schrift und
  CSV-Vorlage. Das Skript ist ein Beispiel, das der Agent an Anlass und Wunsch anpassen darf; PDFs prüft er mit
  PDF-Tools statt als Base64.

## 1.0.0

Veröffentlicht am 2026-12-09.

- Skill `briefsenden`: Briefe über den MCP-Server von briefsenden.com versenden, Kosten schätzen, Guthaben und
  Status abfragen.
- Skill `brief-pdf`: Brief nach DIN 5008 als A4-PDF mit der Anschrift im Sichtfenster.
- Manifeste für Agent Plugins (ChatGPT, Codex, Cursor) und Claude Code.
