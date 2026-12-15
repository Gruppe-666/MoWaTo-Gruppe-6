# Frontend-Plan: erst mit Mock-Daten, später mit echten Daten

Stand: Dezember 2026. **In Arbeit:** Schritte 1 bis 4 sind umgesetzt, siehe
[Fortschritt](#fortschritt).
Stand: Dezember 2026. **Geplant**, noch nicht umgesetzt.

Technik: Python mit **Flask** und serverseitig erzeugten Seiten, siehe
[Entscheidung 0002](entscheidungen/0002-frontend-technologie.md).

## Ziel

Laut [Roadmap](Roadmap.md#m5-web-frontend) soll das Frontend:

1. alle Clients mit aktuellem Status zeigen (`ok`, `soft`, `hard`),
2. für einen Client den Verlauf der Messwerte zeigen,
3. überschrittene Grenzwerte hervorheben.

## Warum zuerst Mock-Daten?

Backend und Datenbank (M3) gibt es noch nicht. Würden wir auf sie warten,
könnte am Frontend niemand arbeiten. Deshalb liefert eine **Mock-Datenquelle**
erfundene, aber realistische Daten aus einer JSON-Datei. Das hat drei Vorteile:

- Das Frontend kann jetzt schon gebaut und getestet werden.
- Wir können gezielt schwierige Fälle einbauen (Hardlimit, Client offline,
  fehlende Temperatur), die in echten Daten selten vorkommen.
- Das Datenformat der Mock-Daten ist ein erster Vorschlag dafür, was das
  Backend später liefern muss.

## Aufbau

Die Seiten holen ihre Daten **nie direkt**, sondern immer über eine
Datenquelle. Die Datenquelle gibt es in zwei Ausführungen mit denselben
Methoden:

```mermaid
flowchart LR
    S["Seiten<br/>(app.py + Vorlagen)"] --> ST["status.py<br/>Status berechnen"]
    S --> DQ{"Datenquelle"}
    ST --> AL["alarm.py<br/>pruefe_wert()"]
    DQ -->|jetzt| M["MockDatenquelle<br/>liest mockdaten.json"]
    DQ -.->|später| A["ApiDatenquelle<br/>fragt das Backend"]
```

Das ist dasselbe Muster wie `mail_sender` in `alarm.py`: Im Test bekommt
`alarm_pruefen` eine Attrappe statt des echten Mailversands. Hier bekommen die
Seiten eine Mock-Datenquelle statt des echten Backends. Später wird nur
`ApiDatenquelle` neu geschrieben, die Seiten bleiben unverändert.

### Geplante Dateien

```text
src/frontend/
├── mockdaten.json      Erfundene Clients und Messungen
├── datenquelle.py      MockDatenquelle (später auch ApiDatenquelle)
├── status.py           Status je Messung und Client berechnen, offline erkennen
├── app.py              Web-Anwendung: verbindet Datenquelle und Vorlagen
├── static/
│   ├── stil.css        Aussehen der Seiten, Farben je Status
│   └── alarm.js        Ton und Hinweis bei neuem Alarm (einziges JavaScript)
│   └── stil.css        Aussehen der Seiten, Farben je Status
└── templates/
    ├── uebersicht.html Liste aller Clients
    └── detail.html     Verlauf eines Clients
tests/frontend/
├── test_datenquelle.py
├── test_status.py
└── test_app.py
```

`datenquelle.py` und `status.py` hängen **nicht** von Flask ab. Nur
`app.py` und die Vorlagen kennen Flask. So lassen sich Datenquelle und
Status-Logik ohne Webserver testen.

### Methoden der Datenquelle

| Methode | Liefert |
|---|---|
| `hole_clients()` | Liste aller Clients mit ihrer letzten Messung |
| `hole_verlauf(client_id)` | Alle Messungen eines Clients, nach Zeit sortiert. Unbekannte ID: `KeyError` |

Welche Datenquelle benutzt wird, steuert die Umgebungsvariable
`MOWATO_DATENQUELLE` (`mock` oder später `api`, Standard: `mock`).

## Datenformat (Entwurf)

Abgeleitet aus dem, was die Prototyp-Skripte heute messen
([Ziel](Ziel.md#messwerte)):

```json
{
  "clients": [
    {
      "id": "pc-labor-01",
      "rechnername": "pc-labor-01",
      "betriebssystem": "Windows",
      "messungen": [
        {
          "zeitpunkt": "2026-12-10T09:00:00",
          "festplatte_prozent": 72.5,
          "prozessanzahl": 180,
          "cpu_prozent": 35.0,
          "ram_prozent": 61.2,
          "temperatur_grad": null
        }
      ]
    }
  ]
}
```

Regeln:

- Zeitpunkte im Format ISO 8601 (`JJJJ-MM-TTThh:mm:ss`), das kann Python mit
  `datetime.fromisoformat` lesen.
- Fehlt ein Messwert (z. B. Temperatur unter Windows), steht dort `null`
  ([Entscheidung 0001](entscheidungen/0001-betriebssysteme.md): „nicht
  verfügbar“ statt Absturz).
- Der **Status steht nicht in den Daten**, er wird mit `pruefe_wert()` aus
  `alarm.py` berechnet. So gilt überall dieselbe Regel.
- Das Format ist ein Entwurf. Die endgültige API wird in M2 entschieden.

## Status und Grenzwerte

- Status einer Messung je Messwert: `pruefe_wert(wert, softlimit, hardlimit)`.
- Status eines Clients: die **schlechteste** Stufe seiner letzten Messung
  (`hard` vor `soft` vor `ok`).
- **Offline:** Die letzte Messung ist älter als eine festgelegte Zeit. Die
  Funktion bekommt die aktuelle Zeit als Parameter (`jetzt`), damit Tests
  immer gleich ausgehen.

Vorläufige Grenzwerte, an einer Stelle in `status.py` gesammelt:

| Messwert | Softlimit | Hardlimit | Herkunft |
|---|---|---|---|
| Festplatte % | 80 | 90 | Standard in `monitoring.py` |
| Prozessanzahl | 250 | 400 | Standard in `monitoring.py` |
| CPU % | 80 | 95 | **vorläufig**, noch nicht entschieden |
| RAM % | 80 | 95 | **vorläufig**, noch nicht entschieden |
| Offline nach | 5 Minuten | | **vorläufig**, hängt vom Messintervall ab |

Die endgültigen Werte sind eine offene Frage in den
[Entscheidungen](entscheidungen/README.md#offene-fragen-die-eine-entscheidung-brauchen).

## Fälle, die in den Mock-Daten vorkommen müssen

| Fall | Warum |
|---|---|
| Client mit allen Werten im grünen Bereich | Normalfall |
| Client genau auf dem Softlimit (z. B. Festplatte 80,0 %) | Grenzfall: Ist das noch `ok`? (Ja, laut `pruefe_wert`) |
| Client über dem Softlimit | Hervorhebung `soft` |
| Client über dem Hardlimit | Hervorhebung `hard` |
| Linux-Client mit Temperatur, Windows-Client ohne | Fehlende Werte (`null`) |
| Client ohne Messungen | Leere Liste darf nicht zum Absturz führen |
| Client, dessen letzte Messung Stunden alt ist | Erkennung „offline“ |

## Schritte

Jeder Schritt ist ein eigenes Issue mit eigenem Branch und Pull Request.

```mermaid
flowchart LR
    S1[1 ADR abstimmen] --> S3
    S2[2 Mock-Daten +<br/>Datenquelle] --> S3[3 Übersicht]
    SS[2b Status-Logik] --> S3
    S3 --> S4[4 Hervorhebung]
    S3 --> S5[5 Detailansicht]
    S4 --> S6[6 Doku]
    S5 --> S6
    S6 -.->|nach M3| S7[7 Echte Daten]
```

Schritt 2 und 2b können parallel von verschiedenen Personen bearbeitet werden.

### Fortschritt

- [x] 1 Entscheidung 0002 abstimmen (Team): angenommen, Web-Framework Flask
- [x] 2 Mock-Daten und Datenquelle: `src/frontend/mockdaten.json`,
      `src/frontend/datenquelle.py`
- [x] 2b Status-Logik: `src/frontend/status.py`
- [x] 3 Übersicht: `src/frontend/app.py`,
      `src/frontend/templates/uebersicht.html`
- [x] 4 Hervorhebung: `src/frontend/static/stil.css`, `DARSTELLUNG` in `app.py`
- [ ] 5 Detailansicht
- [ ] 6 Doku
- [ ] 7 Echte Daten (nach M3)

Festgelegt bei der Umsetzung von 2 und 2b:

- `hole_clients()` liefert je Client `id`, `rechnername`, `betriebssystem` und
  `letzte_messung`. Ohne Messungen ist `letzte_messung` gleich `None`.
- `status_des_clients(None)` gibt `None` zurück (Anzeige z. B. „keine Daten“).
- `ist_offline(None, jetzt)` gibt `True` zurück: Ein Client, der sich nie
  gemeldet hat, hat keine aktuelle Meldung.
- Genau `OFFLINE_NACH` alt zählt noch als online (wie `pruefe_wert`: erst
  *über* der Grenze wird es kritisch).
- Die Temperatur wird angezeigt, aber noch nicht bewertet, weil es für sie
  keine Grenzwerte gibt.

Festgelegt bei der Umsetzung von 3:

- `erstelle_app(datenquelle, uhr)` baut die Flask-Anwendung (App-Factory).
  Datenquelle und Uhr kommen von außen, wie `mail_sender` in `alarm.py`.
  Ohne Angabe wird die Datenquelle über `MOWATO_DATENQUELLE` gewählt.
- **Feste Uhr für Mock-Daten:** Die Mock-Daten haben feste Zeitpunkte
  (10.12.2026). Mit der echten Uhrzeit wären alle Clients offline. Darum
  rechnet die Seite mit Mock-Daten mit `MOCK_JETZT` (10.12.2026 09:05), mit
  einer anderen Datenquelle später mit `datetime.now`.
- `baue_uebersicht(clients, jetzt)` rechnet die Tabellenzeilen aus, die
  Vorlage zeigt sie nur an. So ist die Logik ohne Flask testbar.
- Für einen Client ohne Messungen steht bei Status „keine Daten“.
  (Die Spalte „Verbindung“ aus Schritt 3 ist bei der Überarbeitung in
  Schritt 4 im Status aufgegangen, siehe unten.)

Festgelegt bei der Umsetzung von 4 (inklusive Überarbeitung der Übersicht):

- **Aufbau der Seite:** Kopfleiste mit Stand, Kacheln „Auf einen Blick“
  (gesamt, ok, soft, hard, offline, keine Daten), Liste „Aktuelle Probleme“,
  Tabelle „Alle Clients“, Legende.
- **Eine Stufe pro Client** (`anzeige_stufe()` in `status.py`): keine Daten,
  offline, hard, soft oder ok. **Offline geht vor**: Ein Client mit alter
  Messung wird nicht mehr grün angezeigt, sondern grau als „offline
  (zuletzt: ok)“. Die Kacheln addieren sich so genau zu „gesamt“.
- **Aktuelle Probleme** (`aktuelle_probleme()` in `app.py`): ein Eintrag pro
  überschrittenem Grenzwert, z. B. „Festplatte 95,5 % (Hardlimit 90 %)“, dazu
  Offline-Clients mit Dauer. Sortiert hard, soft, offline, dann nach
  Rechnername. Offline-Clients erscheinen nur mit „offline seit …“, nicht mit
  ihren veralteten Grenzwerten. „Keine Daten“ ist kein Problem (neuer Client).
- **Tabelle:** Spalten CPU, RAM, Festplatte, Prozesse, Temperatur mit Wert und
  Balken (reines CSS), eingefärbt nach der Stufe des einzelnen Messwerts.
  Fehlende Werte: „nicht verfügbar“. Die Statusspalte nennt den Grund
  („hard: Festplatte“), aber nur die Messwerte der schlechtesten Stufe.
  „Letzte Meldung“ relativ („vor 5 Min.“), genaues Datum als Tooltip.
  Sortierung: hard, soft, offline, keine Daten, ok.
- **Balken:** Bei Prozentwerten so breit wie der Wert, bei Prozessen bezogen
  auf das Hardlimit, bei der Temperatur keiner (keine Grenzwerte). Die
  Breite steht als `style="width: …%"` im HTML, alles andere in `stil.css`.
- `DARSTELLUNG` in `app.py` legt je Stufe Symbol und CSS-Klasse fest:
  ✔ ok, ⚠ soft, ✖ hard, ⊘ offline, ? keine Daten. Farbe ist nur ein Zusatz.
- `ANZEIGE` in `app.py` enthält nur Namen und Einheiten der Messwerte. Die
  Grenzwerte stehen nur in `GRENZWERTE` in `status.py`.
- Der Rechnername ist ein Link auf `/clients/<id>`. Die Seite dazu kommt in
  Schritt 5, bis dahin antwortet der Link mit 404.
- Tests, die das HTML durchsuchen, prüfen nur einen Abschnitt
  (`tabelleninhalt()`, `problemliste()` in `test_app.py`). Legende und
  Problemliste enthalten dieselben Klassen und Texte und würden solche Tests
  sonst immer grün machen.

Zusätzlich (nicht im ursprünglichen Plan): **Alarmton im Browser**

- Kommt ein neuer Alarm herein, während die Übersicht offen ist, gibt es
  einen Hinweis oben auf der Seite und zwei absteigende Töne im Stil einer
  Fehlermeldung (`ALARM_TOENE` in `alarm.js`). Ton nur bei **hard**
  und **offline** (`TON_BEI` in `app.py`), nicht bei soft, passend zu
  `alarm.py`, wo auch nur hard eine E-Mail auslöst.
- **Erstes JavaScript im Projekt:** `static/alarm.js`. Eine Seite, die nur
  vom Server erzeugt wird, merkt nicht, dass sich etwas ändert. Dafür muss
  der Browser selbst regelmäßig nachfragen (Polling). Entscheidung 0002 sieht
  „etwas JavaScript“ für solche Fälle vor.
- `alarm.js` fragt alle `ABFRAGE_SEKUNDEN` (10) die Adresse `/alarme.json` ab.
  Welche Probleme einen Ton auslösen, entscheidet Python
  (`alarm_meldungen()`), damit pytest es prüfen kann. Das Skript vergleicht
  nur, welche Schlüssel neu sind.
- **Schlüssel je Problem** (`problem_schluessel()`): `id|messwert|stufe`,
  bei offline `id|offline|offline`. Der Text eignet sich nicht zum
  Vergleichen, weil er den Wert enthält und sich bei jeder Messung ändert.
- **Autoplay-Sperre:** Browser spielen Töne erst nach einem Klick. Darum gibt
  es den Knopf „Ton an/aus“ mit Probeton. Nach dem Neuladen ist er wieder aus.
- **Testalarm zum Vorführen:** Knopf „🧪 Testalarm“ → `POST /demo/testalarm`
  → der Server merkt sich einen erfundenen Alarm (`baue_testalarm()`, jedes
  Mal mit neuer Nummer im Schlüssel) → `/alarme.json` liefert ihn mit. Knopf
  und Adresse gibt es nur mit Mock-Daten (`ist_testalarm_erlaubt()`), mit
  echten Daten antwortet die Adresse mit 404. POST statt GET, weil sich auf
  dem Server etwas ändert.
- Nur die Auslieferung von `alarm.js` ist automatisch getestet, das Verhalten
  im Browser nicht. Anleitung zum Testen von Hand: siehe
  [Bestandsaufnahme](Bestandsaufnahme.md#frontend-in-arbeit).

## Issue-Texte

Zum Kopieren in GitHub (Vorlage „Aufgabe“, Meilenstein M5).

### Issue 1: Entscheidung 0002 Frontend-Technologie abstimmen

**Was soll gemacht werden?**
Den Entwurf `docs/entscheidungen/0002-frontend-technologie.md` im Team lesen,
im Pull Request diskutieren und den Status auf „angenommen“ setzen.

**Warum?**
Bevor Frontend-Code entsteht, muss die Technik feststehen (M2).

**Fertig, wenn …**
- [ ] Alle im Team hatten Gelegenheit, im PR zu kommentieren
- [ ] Status steht auf „angenommen“ und ist in `docs/entscheidungen/README.md` eingetragen
- [ ] Doku angepasst

**Hinweise / Ansatzpunkte**
Erledigt: Web-Framework ist Flask, abgestimmt mit dem Backend-Team.

### Issue 2: Mock-Daten und Datenquelle für das Frontend

**Was soll gemacht werden?**
`src/frontend/mockdaten.json` mit erfundenen Clients anlegen und
`src/frontend/datenquelle.py` mit der Klasse `MockDatenquelle` schreiben
(Methoden `hole_clients()` und `hole_verlauf(client_id)`).

**Warum?**
Das Frontend soll arbeiten können, bevor es Backend und Datenbank gibt (M5).

**Fertig, wenn …**
- [ ] Die Mock-Daten enthalten alle Fälle aus der Tabelle in
      [Frontend-Plan](Frontend-Plan.md#fälle-die-in-den-mock-daten-vorkommen-müssen)
- [ ] Der Pfad zur JSON-Datei ist ein Parameter (Tests nutzen `tmp_path`)
- [ ] Unbekannte `client_id` wirft `KeyError`
- [ ] Tests in `tests/frontend/test_datenquelle.py`: Normalfall, Client ohne
      Messungen, unbekannte ID
- [ ] Docstrings vorhanden
- [ ] Doku angepasst

**Hinweise / Ansatzpunkte**
- JSON lesen mit dem Standardmodul `json`, Pfade mit `pathlib`.
- Beim Import keine Datei öffnen (Code-Richtlinien), sondern erst in der Methode.
- Datenformat: [Frontend-Plan](Frontend-Plan.md#datenformat-entwurf).

### Issue 2b: Status-Logik für das Frontend

**Was soll gemacht werden?**
`src/frontend/status.py` mit Funktionen, die für eine Messung und für einen
Client den Status berechnen und erkennen, ob ein Client offline ist.

**Warum?**
Übersicht und Hervorhebung brauchen den Status. Er soll nach derselben Regel
berechnet werden wie im Agent.

**Fertig, wenn …**
- [ ] Nutzt `pruefe_wert()` aus `alarm.py`, statt die Regel neu zu schreiben
- [ ] Fehlende Werte (`None`) werden übersprungen, nicht als Fehler behandelt
- [ ] Client-Status = schlechteste Stufe der letzten Messung
- [ ] Offline-Prüfung bekommt `jetzt` als Parameter
- [ ] Tests in `tests/frontend/test_status.py`: Wert genau auf dem Limit,
      darüber, `None`, keine Messungen, offline/online
- [ ] Doku angepasst

**Hinweise / Ansatzpunkte**
Vorbild für Tests: `tests/test_alarm.py`. Grenzwerte als Konstante oben in der
Datei, siehe [Frontend-Plan](Frontend-Plan.md#status-und-grenzwerte).

### Issue 3: Übersichtsseite aller Clients

**Was soll gemacht werden?**
Web-Framework einrichten (`src/frontend/app.py`) und eine Seite bauen, die alle
Clients als Tabelle zeigt: Rechnername, Betriebssystem, letzte Meldung, Status.

**Warum?**
Erste Anforderung aus M5.

**Fertig, wenn …**
- [ ] Seite startet lokal unter Windows und Linux, Startbefehl steht in der Doku
- [ ] Daten kommen nur über die Datenquelle
- [ ] Neue Abhängigkeiten in `requirements.txt` sind im PR begründet
- [ ] Test in `tests/frontend/test_app.py` ruft die Seite mit dem Test-Client
      des Frameworks auf und prüft, dass alle Rechnernamen vorkommen
- [ ] Doku angepasst

**Hinweise / Ansatzpunkte**
Voraussetzung: Issue 1, 2 und 2b. Die Vorlage liegt in `templates/uebersicht.html`.

### Issue 4: Überschrittene Grenzwerte hervorheben

**Was soll gemacht werden?**
In der Übersicht den Status farbig darstellen und Clients ohne aktuelle Meldung
als „offline“ kennzeichnen.

**Warum?**
Dritte Anforderung aus M5: Probleme sollen auf einen Blick auffallen.

**Fertig, wenn …**
- [ ] `ok`, `soft`, `hard` und „offline“ sind unterscheidbar
- [ ] Nicht nur durch Farbe, sondern auch durch Text oder Symbol (für Menschen mit Farbsehschwäche)
- [ ] Test prüft, dass der Hardlimit-Client als `hard` markiert ist
- [ ] Doku angepasst

**Hinweise / Ansatzpunkte**
Einfaches CSS mit einer Klasse je Stufe, z. B. `class="status-hard"`.
Status und Verbindung stehen schon als Text in der Tabelle (`baue_uebersicht`
in `app.py`); hier kommt nur die Darstellung dazu.

### Issue 5: Detailansicht eines Clients

**Was soll gemacht werden?**
Eine Seite pro Client, die alle Messungen als Tabelle zeigt. Werte über dem
Limit werden hervorgehoben. Ein Diagramm ist ein eigener, späterer Schritt.

**Warum?**
Zweite Anforderung aus M5.

**Fertig, wenn …**
- [ ] Link von der Übersicht zur Detailseite
- [ ] Unbekannte Client-ID ergibt eine verständliche Fehlerseite (HTTP 404)
- [ ] Fehlende Werte werden als „nicht verfügbar“ angezeigt
- [ ] Tests für bekannte ID, unbekannte ID, Client ohne Messungen
- [ ] Doku angepasst

**Hinweise / Ansatzpunkte**
`hole_verlauf()` aus Issue 2 liefert die Daten.

### Issue 6: Frontend dokumentieren

**Was soll gemacht werden?**
Bestandsaufnahme, Architektur und Einstieg um das Frontend ergänzen: was es
gibt, wie man es startet, wie man Mock-Daten ändert.

**Warum?**
Definition of Done: Doku passt zum Code.

**Fertig, wenn …**
- [ ] `docs/Bestandsaufnahme.md` listet die neuen Module
- [ ] `docs/Einstieg.md` erklärt den Start des Frontends
- [ ] Dieser Plan ist aktualisiert (erledigte Schritte markiert)

## Später: Umstieg auf echte Daten (nach M3)

Sobald das Backend Daten liefert:

1. `ApiDatenquelle` mit denselben Methoden schreiben, die das Backend abfragt.
2. Tests mit einer Attrappe für die HTTP-Anfragen (kein echtes Netzwerk in
   Tests, siehe [Tests](Tests.md#checkliste-für-neue-tests)).
3. `MOWATO_DATENQUELLE=api` setzen. Die Seiten bleiben unverändert.

Die Mock-Datenquelle bleibt erhalten: Sie ist weiterhin nützlich für Tests und
zum Entwickeln ohne laufendes Backend.
