# Sequenzdiagramm: Pipeline und Programmablauf

Diese Seite zeigt in zwei Sequenzdiagrammen, wie bei MoWaTo Code entsteht,
geprüft wird und wie das fertige Programm im Betrieb arbeitet.

Ein **Sequenzdiagramm** zeigt, wer (senkrechte Linien) wem (Pfeile) in welcher
Reihenfolge (von oben nach unten) eine Nachricht schickt. Auf den Pfeilen
stehen die Aktion und, wo Netzwerk beteiligt ist, das Protokoll. Alle
Protokolle im Detail stehen unten in der Tabelle „Protokolle“.

Zeichen im Diagramm:

| Zeichen | Bedeutung |
|---|---|
| `->>` durchgezogener Pfeil | Aufruf oder Anfrage |
| `-->>` gestrichelter Pfeil | Antwort oder Rückgabe |
| Pfeil auf sich selbst | Der Teilnehmer arbeitet selbst, ohne andere zu fragen |
| `alt … else` | Entweder–oder (nur ein Zweig passiert) |
| `loop` | Wird mehrmals durchlaufen |
| Note „QS: …“ | Maßnahme der Qualitätssicherung (für das Testkonzept) |

Die Nummern an den Pfeilen (`autonumber`) helfen, im Unterricht auf einen
bestimmten Schritt zu zeigen.

## Diagramm 1: Pipeline (Entwicklung, CI, Qualitätssicherung)

```mermaid
sequenceDiagram
    autonumber
    actor DEV as Entwickler
    participant GIT as Lokales Git
    participant GH as GitHub
    participant CI as GitHub Actions<br/>(Linux + Windows)
    actor REV as Reviewer

    rect rgba(70, 130, 230, 0.12)
    Note over DEV,GH: 1. Entwicklung
    DEV->>GIT: Branch, Code + Tests, pytest, commit
    GIT->>GH: git push (HTTPS)
    end

    rect rgba(60, 170, 90, 0.12)
    Note over GH,CI: 2. Continuous Integration
    GH->>CI: push startet Workflows
    CI->>CI: pip install (HTTPS zu PyPI)
    CI->>CI: Ruff-Prüfung
    CI->>CI: Unit-Tests + Integrationstests
    CI-->>GH: Ergebnis grün / rot (HTTPS)
    Note right of CI: QS: Ruff + CI auf 2 Betriebssystemen
    end

    rect rgba(230, 150, 40, 0.12)
    Note over DEV,REV: 3. Qualitätssicherung
    DEV->>GH: Pull Request gegen main (HTTPS)
    REV->>GH: Review nach Definition of Done (HTTPS)
    Note right of REV: QS: Code-Review
    alt CI rot oder Änderungen nötig
        GH-->>DEV: zurück zu Schritt 1
    else CI grün + Review ok
        DEV->>GH: Merge in main (HTTPS)
    end
    end
```

## Diagramm 2: Programmablauf (Betrieb)

```mermaid
sequenceDiagram
    autonumber
    actor ADM as Admin
    participant MON as monitoring.py
    participant ALA as alarm.py
    participant LOG as alarm.log
    participant SMTP as SMTP-Server

    ADM->>MON: python monitoring.py --check all --mail-empfaenger admin@test.local
    loop für Plattenplatz und Prozesse
        MON->>MON: messen (psutil)
        MON->>ALA: alarm_pruefen(wert, soft, hard, text)
        alt wert ≤ Softlimit
            ALA-->>MON: ok
        else wert > Softlimit
            ALA->>LOG: Warnung anhängen (Datei)
            ALA-->>ADM: Warnung auf Konsole
        else wert > Hardlimit
            ALA->>LOG: Alarm anhängen (Datei)
            ALA-->>ADM: Alarm auf Konsole
            ALA->>SMTP: E-Mail senden (SMTP, Port 25, STARTTLS)
            SMTP-->>ADM: E-Mail
        end
    end
```

## Erklärung der Abschnitte

### 1. Entwicklung

Der Entwickler holt den neuesten Stand von `main` und legt einen eigenen
Feature-Branch an. Dann schreibt er Code und Tests und führt die Tests mit
`python -m pytest` lokal aus, bevor er pusht. Commits bleiben zunächst im
lokalen Git. Erst `git push` überträgt sie per HTTPS zu GitHub, weil unser
Remote eine `https://`-Adresse hat. Grundlage dafür sind die Schritte 1–4 in
[CONTRIBUTING.md](../CONTRIBUTING.md#ablauf-einer-aufgabe).

### 2. Continuous Integration

Jeder Push, auf jedem Branch, löst bei GitHub ein Event aus. Dieses Event
startet die beiden Workflows [ci.yml](../.github/workflows/ci.yml) (Linux) und
[ci-windows.yaml](../.github/workflows/ci-windows.yaml) (Windows). Sie laufen
gleichzeitig und machen genau dieselben Schritte. Im Diagramm sind beide als
ein Teilnehmer „GitHub Actions (Linux + Windows)“ zusammengefasst. Die Runner
holen sich ihren Job selbst über HTTPS bei GitHub ab. Ruff prüft nur die Regeln
`E9,F63,F7,F82`, das heißt Syntaxfehler und undefinierte Namen, aber keinen
Stil. Unit- und Integrationstests sind getrennte Schritte, damit man auf GitHub
sofort sieht, welche Art rot ist (siehe [Tests.md](Tests.md)). Ist die CI rot,
korrigiert der Entwickler den Fehler und pusht erneut.

### 3. Qualitätssicherung

Der Entwickler öffnet einen Pull Request gegen `main`. Die
[PR-Vorlage](../.github/pull_request_template.md) enthält die Checkliste der
Definition of Done. Das `pull_request`-Event startet beide Workflows noch
einmal. Mindestens eine andere Person reviewt nach der
[Definition of Done](../CONTRIBUTING.md#definition-of-done). Gemergt wird erst,
wenn die CI grün und das Review abgeschlossen ist. Das ist eine **Teamregel**
aus `CONTRIBUTING.md`. Ob GitHub sie zusätzlich technisch erzwingt
(Branch-Schutz), ist hier nicht dargestellt. Der Merge erzeugt einen neuen
Commit auf `main`, und weil `push` auf allen Branches gilt, läuft die CI danach
auch auf `main`. Continuous Deployment gibt es noch nicht (Could), deshalb fehlt
es im Diagramm.

### 4. Betrieb (Software)

Der Admin startet [monitoring.py](../monitoring.py) in der Konsole. Das
Monitoring misst mit `psutil` die Plattenbelegung in Prozent und die Anzahl der
Prozesse. Dabei fragt es das eigene Betriebssystem ab, es gibt keinen
Netzwerkverkehr. Jeden Messwert übergibt es per Funktionsaufruf an
`alarm_pruefen` in [alarm.py](../alarm.py). `pruefe_wert` vergleicht mit `>`.
Ein Wert **genau** auf dem Limit gilt deshalb noch nicht als Überschreitung.

- **≤ Softlimit:** nichts außer dem Rückgabewert `"ok"`.
- **> Softlimit:** Warnung auf der Konsole und eine Zeile in `alarm.log`.
- **> Hardlimit:** zusätzlich eine E-Mail per SMTP, aber nur, wenn
  `--mail-empfaenger` angegeben ist. Ohne diesen Parameter wird keine Mail
  verschickt. Schlägt der Versand fehl, landet die Fehlermeldung auf der
  Konsole und im Log, und das Programm läuft weiter (nicht im Diagramm).

Standard ist Port 25 mit STARTTLS. Port 587 gibt es nur mit `--mail-port 587`,
STARTTLS lässt sich mit `--kein-tls` abschalten. Eine Anmeldung am Mailserver
lässt sich über die Kommandozeile nicht einstellen.

## QS-Maßnahmen im Überblick

| QS-Maßnahme | Wo im Diagramm | Was sie findet |
|---|---|---|
| CI auf Linux und Windows | Abschnitt 2 | Fehler, die nur auf einem Betriebssystem auftreten ([Entscheidung 0001](entscheidungen/0001-betriebssysteme.md)) |
| Ruff-Prüfung | Abschnitt 2 | Syntaxfehler und undefinierte Namen, bevor Tests laufen |
| Code-Review nach Definition of Done | Abschnitt 3 | Unverständlichen Code, fehlende Tests oder Doku, Dateien, die nicht zur Aufgabe gehören |

## Protokolle

| Protokoll | wo | wofür |
|---|---|---|
| HTTPS | Lokales Git ↔ GitHub | `git pull` und `git push` (unser Remote ist eine `https://`-Adresse) |
| SSH | Lokales Git ↔ GitHub | Alternative zu HTTPS für Git, bei uns **nicht** genutzt |
| HTTPS | Browser ↔ GitHub | Pull Request öffnen, Review, Approve, Merge, CI-Status ansehen |
| HTTPS | Runner ↔ GitHub | Job abholen, Code auschecken, Ergebnis melden |
| HTTPS | Runner → PyPI | `pip install -r requirements.txt` lädt pytest, psutil, ruff |
| Event (GitHub-intern) | innerhalb GitHub | `push` und `pull_request` starten die Workflows |
| SMTP (TCP, Port 25 oder 587) | alarm.py → SMTP-Server | E-Mail bei Überschreitung des Hardlimits |
| STARTTLS / TLS | alarm.py → SMTP-Server | Verschlüsselt die SMTP-Verbindung nach dem Verbindungsaufbau |
| IMAP (Beispiel) | Postfach → Admin | Admin ruft die Mail ab, nicht Teil unseres Codes |
| *kein Netzprotokoll:* Funktionsaufruf | monitoring.py → alarm.py | Messwert, Limits und Meldungstext übergeben (gleicher Python-Prozess) |
| *kein Netzprotokoll:* Dateizugriff | alarm.py → alarm.log | Meldung als Zeile anhängen (UTF-8) |
| *kein Netzprotokoll:* Systemabfrage | monitoring.py → Betriebssystem | `psutil` liest Plattenplatz und Prozessliste |
