# Presenting letters, prices and status

How results look for the user. The examples are German; write the user's language and keep the structure.
Fill in real values from the tools; leave out lines that do not apply (no tracking without registered mail,
no "Geplant" without `sendAt`). Never show JSON, `previewId`, enum values or field names.

Prices: lead with euro, because that is what people understand; Coins follow in brackets as the exact amount
the account is charged. Euro comes from `costEurCents` (value at the cheapest Coin rate), so write "ca.": "ca.
4,90 € (490 Coins)". Format euro the German way (`1,04 €`) in German text. The balance is kept in Coins; add the
euro value where it helps ("1.510 Coins, ca. 15 €").

## Questions with choices

One round, at most 3–4 questions, each with 2–4 answers, the recommended one first. Use the host's tool for
selectable answers if there is one, and then do **not** repeat the questions or options in the message: the
user would see everything twice. Say in one line what you are asking ("Zwei kurze Fragen zum Versand – bitte
oben auswählen.") and put free-text requests (an address, a name) in the message. Without such a tool:

```markdown
Zwei kurze Fragen, dann zeige ich dir die Druckvorschau:

**1. Versandart** – für eine Kündigung empfehle ich ein Einschreiben:
   1. Einschreiben Einwurf – mit Sendungsnummer und Auslieferungsbeleg, + ca. 3,99 € (empfohlen)
   2. Normaler Brief
**2. Absender** – 
   1. Erika Mustermann, Berlin (Standard)
   2. Musterfirma GmbH, Hamburg

Antworte einfach mit z. B. „1, 1“.
```

## Send summary (before confirmation)

After `preview_letter`, also when a card is shown (keep it to the essentials then).

```markdown
**Bereit zum Versand** · Kündigung Stromvertrag

| | |
|---|---|
| **An** | Stadtwerke Beispielstadt GmbH · Kundenservice · Hauptstraße 1 · 80331 München |
| **Von** | Erika Mustermann · Musterweg 12 · 10115 Berlin |
| **Umfang** | 1 Seite · Schwarzweiß · einseitig |
| **Versand** | Einschreiben Einwurf · heute |
| **Preis** | ca. 4,90 € (490 Coins) · Guthaben danach: 1.510 Coins |

⚠️ *Hinweis aus der Prüfung, in eigenen Worten, mit Vorschlag.*

Wie möchtest du fortfahren?
1. **Jetzt senden** – ca. 4,90 €
2. **Erst kostenloser Testbrief** – wird nicht gedruckt, kommt per E-Mail
3. **Etwas ändern**
4. **Abbrechen**
```

In test mode replace the price line with "**Testmodus** – wird nicht gedruckt und nicht berechnet".

## Send receipt (after sending)

After `send_letter`, from `get_letter`:

```markdown
✅ **Brief ist unterwegs** – Kündigung an Stadtwerke Beispielstadt GmbH

- **Status:** in Bearbeitung – wird heute gedruckt und an Deutsche Post übergeben
- **Versand:** Einschreiben Einwurf · 1 Seite · ca. 4,90 € (490 Coins)
- **Zustellung:** meist 1–3 Werktage nach Übergabe; die Sendungsverfolgung folgt, sobald die Post den Brief hat
- 📄 [Brief ansehen, herunterladen oder drucken](https://www.briefsenden.com/dashboard/briefe/<id>)

**Als Nächstes:** Adresse der Stadtwerke im Adressbuch speichern? · Frag mich in ein paar Tagen
„Wo ist mein Brief?“, dann zeige ich dir den Stand.
```

Test letter:

```markdown
🧪 **Testbrief erstellt** – nicht gedruckt, nicht berechnet. Er kommt in Kürze per E-Mail an deine Testadresse.
📄 [Testbrief ansehen](https://www.briefsenden.com/dashboard/briefe/<id>)

Passt alles? Dann sende ich ihn **jetzt echt** (ca. 4,90 €).
```

Scheduled letter: "📅 **Geplant für Montag, 15. Dezember 2026, 8:00 Uhr** – bis dahin kannst du ihn auf der
Briefseite noch stornieren."

## Status of one letter

```markdown
🖨️ **Im Druck** – Kündigung an Stadtwerke Beispielstadt GmbH, verschickt am 9. Dezember 2026

| Wann | Was |
|---|---|
| 09.12., 10:02 | Brief angenommen und geprüft |
| 09.12., 14:30 | an die Druckerei übergeben |
| 10.12., 07:15 | im Druck |

Einschreiben Einwurf · Sendungsnummer [RR123456789DE](https://www.dhl.de/de/privatkunden/dhl-sendungsverfolgung.html?piececode=RR123456789DE)
📄 [Brief ansehen](https://www.briefsenden.com/dashboard/briefe/<id>)

**Wie geht es weiter:** Nach dem Druck geht der Brief an Deutsche Post, meist am selben oder nächsten Werktag.
```

Translate `events` into plain sentences; merge technical steps that say the same thing. For `ERROR` take the
reason from the newest event and say what the user can do (correct and send again, contact support).

## Status of several letters

```markdown
**Deine letzten 5 Briefe**

| Datum | An | Status | Kosten |
|---|---|---|---|
| 09.12. | Stadtwerke Beispielstadt GmbH, München | 🖨️ im Druck | ca. 4,90 € |
| 05.12. | Finanzamt Berlin-Mitte | ✅ an die Post übergeben | ca. 0,91 € |
| 01.12. | Anna Schmidt, Wien | ❌ Fehler: Adresse unvollständig | – |
| 28.11. | Musterfirma GmbH | 🧪 Testbrief | kostenlos |
| 20.11. | Vodafone GmbH, Düsseldorf | ✅ an die Post übergeben | ca. 4,90 € |

[Alle Briefe ansehen](https://www.briefsenden.com/dashboard/briefe)

Der Brief an Anna Schmidt ist nicht rausgegangen (nichts berechnet). Soll ich ihn mit vollständiger
Adresse neu senden?
```

Icons: ⏳ in Bearbeitung / geprüft · 📅 geplant · 🖨️ im Druck · ✅ an die Post übergeben · ❌ Fehler ·
🚫 storniert · ↩️ erstattet · 🧪 Testbrief. Use them only in status lines and tables.

## Balance and price

```markdown
💰 **1.510 Coins verfügbar** (ca. 15 €; 1.600 gesamt, 90 für Briefe in Bearbeitung reserviert) –
reicht für etwa 16 Standardbriefe.
```

```markdown
**3 Seiten, Farbe, innerhalb Deutschlands**

| Versandart | Preis |
|---|---|
| Normaler Brief | ca. 1,12 € (112 Coins) |
| Einschreiben Einwurf | ca. 5,11 € (511 Coins) |
| Einschreiben Rückschein | ca. 8,11 € (811 Coins) |

Soll ich einen Brief dafür schreiben oder hast du das PDF schon?
```

## Problems

One short paragraph: what happened (in plain words, no stack of English server text), what it means, the
choices.

```markdown
⚠️ **Noch kein Absender hinterlegt.** Die Post verlangt auf jedem Brief einen Absender mit deutscher Adresse.
Von wem soll der Brief kommen? (Name, Straße, PLZ, Ort) – ich speichere ihn auf Wunsch als Absenderprofil,
dann musst du ihn nie wieder angeben.
```

```markdown
⚠️ **Es fehlen 320 Coins (ca. 3,20 €)** – der Brief kostet 490 Coins, verfügbar sind 170. Du kannst dein Guthaben im Konto auf briefsenden.com
aufladen. Bis dahin:
1. **Kostenlosen Testbrief senden** – prüft alles, kommt per E-Mail
2. **Später senden** – sag einfach „jetzt senden“, sobald du aufgeladen hast
3. **Als normalen Brief ohne Einschreiben** – ca. 0,91 €, das reicht
```
