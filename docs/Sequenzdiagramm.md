# Sequenzdiagramm: Pipeline und Programmablauf

Diese Seite zeigt in drei Sequenzdiagrammen, wie bei MoWaTo Code entsteht,
geprüft wird, wie das fertige Programm im Betrieb arbeitet und wie später das
Deployment in K3s auf einer Vagrant-VM ablaufen soll.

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
    participant PLAN as Aufgabenplaner<br/>(Windows / systemd)
    participant AG as Agent<br/>(mowato.py lauf)
    participant ALA as alarm.py
    participant LOG as alarm.log
    participant SMTP as SMTP-Server
    participant PUF as puffer/
    participant BE as Backend

    PLAN->>AG: jede Minute starten
    AG->>AG: messen (psutil), Nachricht bauen
    loop für jeden Messwert mit Grenzwert
        AG->>ALA: alarm_pruefen(wert, soft, hard, text)
        alt wert > Softlimit
            ALA->>LOG: Warnung oder Alarm anhängen (Datei)
        end
        opt wert > Hardlimit und Mail eingestellt
            ALA->>SMTP: E-Mail senden (SMTP, STARTTLS)
        end
    end
    loop für jede gepufferte Messung, älteste zuerst
        AG->>BE: POST /messwerte (HTTP, Bearer-Schlüssel)
        BE-->>AG: 201
    end
    AG->>BE: POST /messwerte (neue Messung)
    alt 201 Created
        BE-->>AG: gespeichert, Exit-Code 0
    else nicht erreichbar, 401/403 oder 5xx
        AG->>PUF: Messung ablegen, Exit-Code 1
    else 400 Bad Request
        BE-->>AG: Fehlerliste, Messung verworfen, Exit-Code 1
    end
```

## Diagramm 3: Deployment in K3s auf Vagrant (geplant, M6)

> **Geplant:** Vagrant, das `Vagrantfile` und die Manifeste in `deploy/k3s/`
> gibt es noch nicht. Das Diagramm beschreibt den vorgesehenen Ablauf für
> [M6](Roadmap.md#m6-deployment-in-k3s). Provider und Box sind noch offen und
> sollen als Entscheidung festgehalten werden (siehe
> [Entscheidungen](entscheidungen/README.md)).

```mermaid
sequenceDiagram
    autonumber
    actor ADM as Admin
    participant VAG as Vagrant
    participant VM as Linux-VM<br/>(Provider, z. B. VirtualBox)
    participant K3S as K3s in der VM
    participant REG as Container-Registry
    participant NET as Internet<br/>(Paketquellen, get.k3s.io)

    rect rgba(70, 130, 230, 0.12)
    Note over ADM,VM: 1. VM erzeugen
    ADM->>VAG: vagrant up (im Projektordner)
    VAG->>VAG: Vagrantfile lesen
    VAG->>NET: Box (VM-Abbild) laden, falls nicht vorhanden (HTTPS)
    VAG->>VM: VM anlegen und starten
    VAG->>VM: Projektordner nach /vagrant einbinden (Shared Folder)
    end

    rect rgba(60, 170, 90, 0.12)
    Note over VAG,NET: 2. Provisionierung
    VAG->>VM: Provisionierungsskript ausführen (SSH)
    VM->>NET: K3s-Installationsskript laden (HTTPS)
    VM->>K3S: K3s installieren und starten
    K3S-->>VAG: Cluster bereit
    end

    rect rgba(230, 150, 40, 0.12)
    Note over ADM,REG: 3. Anwendung ausrollen
    ADM->>VM: vagrant ssh (SSH)
    ADM->>K3S: kubectl apply -f /vagrant/deploy/k3s/ (HTTPS, Port 6443)
    K3S->>REG: Images für Backend, Datenbank, Frontend laden (HTTPS)
    REG-->>K3S: Images
    K3S->>K3S: Pods starten
    K3S-->>ADM: Status über kubectl get pods
    alt Pod startet nicht
        ADM->>K3S: kubectl logs / describe (Fehlersuche)
    else alle Pods laufen
        Note right of K3S: QS: Testlauf in wegwerfbarer VM,<br/>vagrant destroy setzt alles zurück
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

Der Aufgabenplaner des Betriebssystems startet jede Minute
`python mowato.py lauf` ([Entscheidung 0003](entscheidungen/0003-regelmaessig-messen.md)).
Der Agent misst mit `psutil` alle Messwerte. Dabei fragt er nur das eigene
Betriebssystem ab, ohne Netzwerkverkehr. Jeden Messwert mit Grenzwert
übergibt er per Funktionsaufruf an `alarm_pruefen` in
[alarm.py](../src/client/alarm.py). `pruefe_wert` vergleicht mit `>`. Ein Wert
**genau** auf dem Limit gilt deshalb noch nicht als Überschreitung.

- **≤ Softlimit:** nichts außer dem Rückgabewert `"ok"`.
- **> Softlimit:** eine Zeile in `logs/alarm.log`.
- **> Hardlimit:** zusätzlich eine E-Mail per SMTP, aber nur, wenn in
  `config.json` unter `mail` ein Mailserver eingetragen ist. Schlägt der
  Versand fehl, landet die Fehlermeldung im Log, und der Lauf geht weiter
  (nicht im Diagramm).

Danach schickt der Agent die Messung per HTTP an das Backend
([API.md](API.md)). Vorher schickt er alle Messungen, die noch im Puffer
liegen, damit das Backend sie in zeitlicher Reihenfolge bekommt. Ist das
Backend nicht erreichbar, kommt die neue Messung in den Puffer und wird beim
nächsten Lauf nachgesendet.

### 5. Deployment in K3s auf Vagrant (geplant)

**Vagrant** ist ein Werkzeug, das virtuelle Maschinen (VMs) aus einer
Textdatei, dem `Vagrantfile`, erzeugt. Darin steht, welches Betriebssystem
(die „Box“), wie viel Arbeitsspeicher und welche Installationsschritte die VM
bekommt. Die eigentliche VM startet ein **Provider** wie VirtualBox. Weil alles
in einer Datei im Repo steht, bekommt jedes Teammitglied mit `vagrant up` die
gleiche Umgebung, egal ob es unter Windows oder Linux arbeitet
([Entscheidung 0001](entscheidungen/0001-betriebssysteme.md)).

Ablauf:

- **VM erzeugen:** `vagrant up` liest das `Vagrantfile`, lädt die Box beim
  ersten Mal aus dem Internet und startet die VM. Den Projektordner bindet
  Vagrant standardmäßig unter `/vagrant` in die VM ein. So sind die Manifeste
  aus `deploy/k3s/` ohne Kopieren in der VM sichtbar.
- **Provisionierung:** Vagrant verbindet sich per SSH mit der VM und führt das
  Installationsskript aus. Es lädt K3s per HTTPS und startet den Cluster.
  Dieser Schritt läuft nur beim ersten `vagrant up` automatisch.
- **Anwendung ausrollen:** Der Admin meldet sich mit `vagrant ssh` an und
  übergibt die Manifeste mit `kubectl apply` an K3s. `kubectl` spricht dabei
  mit der Kubernetes-API von K3s (HTTPS, Port 6443). K3s lädt die
  Container-Images aus einer Registry und startet sie als Pods.

Der Vorteil für die Qualitätssicherung: Die VM ist **wegwerfbar**. Mit
`vagrant destroy` und `vagrant up` entsteht jederzeit eine frische Umgebung.
So merkt man, ob das Deployment wirklich nur mit den Dateien im Repo
funktioniert und nicht von Handarbeit auf einem einzelnen Rechner abhängt.

Offen sind noch: der Provider, die Box (Linux-Distribution), die
Container-Registry und wie Passwörter im Cluster abgelegt werden (Roadmap M6).

## QS-Maßnahmen im Überblick

| QS-Maßnahme | Wo im Diagramm | Was sie findet |
|---|---|---|
| CI auf Linux und Windows | Abschnitt 2 | Fehler, die nur auf einem Betriebssystem auftreten ([Entscheidung 0001](entscheidungen/0001-betriebssysteme.md)) |
| Ruff-Prüfung | Abschnitt 2 | Syntaxfehler und undefinierte Namen, bevor Tests laufen |
| Code-Review nach Definition of Done | Abschnitt 3 | Unverständlichen Code, fehlende Tests oder Doku, Dateien, die nicht zur Aufgabe gehören |
| Deployment-Test in frischer Vagrant-VM (geplant) | Abschnitt 5 | Fehlende Schritte im Deployment, die nur auf einem eingerichteten Rechner funktionieren |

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
| HTTP (Port 5001) | Agent → Backend | `POST /messwerte` mit JSON und `Authorization: Bearer <schlüssel>` |
| *kein Netzprotokoll:* Funktionsaufruf | pruefung.py → alarm.py | Messwert, Limits und Meldungstext übergeben (gleicher Python-Prozess) |
| *kein Netzprotokoll:* Dateizugriff | alarm.py → alarm.log | Meldung als Zeile anhängen (UTF-8) |
| *kein Netzprotokoll:* Systemabfrage | messung.py → Betriebssystem | `psutil` liest CPU, RAM, Festplatten, Netzwerk, Prozesse, Benutzer |
| HTTPS | Vagrant → Internet | Box (VM-Abbild) beim ersten `vagrant up` herunterladen (geplant) |
| SSH | Vagrant / Admin → VM | Provisionierung und `vagrant ssh` (geplant) |
| HTTPS | VM → get.k3s.io | K3s-Installationsskript laden (geplant) |
| HTTPS (Port 6443) | kubectl → K3s | Kubernetes-API: Manifeste anwenden, Status abfragen (geplant) |
| HTTPS | K3s → Container-Registry | Container-Images laden (geplant) |
| *kein Netzprotokoll:* Shared Folder | Host → VM | Projektordner erscheint in der VM unter `/vagrant` (geplant) |
