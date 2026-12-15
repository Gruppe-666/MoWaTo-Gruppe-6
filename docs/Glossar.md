# Glossar

Begriffe, die im Projekt vorkommen. Fehlt etwas? Einfach ergänzen,
alphabetisch einsortieren.

| Begriff | Bedeutung |
|---|---|
| **ADR** (Architecture Decision Record) | Kurzes Dokument, das eine Entscheidung und ihre Gründe festhält. Bei uns in [docs/entscheidungen/](entscheidungen/README.md). |
| **Agent** | Programm, das im Hintergrund auf einem Client läuft und Messwerte sammelt. Bei uns: `python mowato.py`, Code in `src/client/`. |
| **API** | Schnittstelle, über die Programme miteinander reden, z. B. der Client mit dem Backend. |
| **Atomar schreiben** | Eine Datei so schreiben, dass nie eine halbe Datei entsteht: erst in eine temporäre Datei, dann in einem Schritt umbenennen (`os.replace`). Bei uns in `src/client/speicher.py`. |
| **Aufgabenplaner** | Teil des Betriebssystems, der Programme zu festen Zeiten startet. Windows: Aufgabenplanung (`schtasks`), Linux: systemd-Timer oder cron. Startet bei uns jede Minute den Agenten. |
| **Autoplay-Sperre** | Browser spielen Töne erst ab, nachdem man auf der Seite geklickt oder getippt hat. Darum braucht der Alarmton im Frontend den Knopf „Ton an“. |
| **Backend** | Zentraler Dienst, der die Daten der Clients annimmt, prüft und speichert. Erste Version in `src/backend/`, siehe [API](API.md). |
| **Bearer-Schlüssel** | Geheimer Text, den ein Programm im HTTP-Header `Authorization: Bearer <schlüssel>` mitschickt, um sich anzumelden. Der Agent nutzt `client_schluessel` aus `config.json`. |
| **Branch** | Eigene Arbeitskopie im Git-Repository. Änderungen dort stören `main` nicht. |
| **CI** (Continuous Integration) | Automatische Prüfung bei jedem Push. Bei uns: GitHub Actions führt `pytest` aus, siehe `.github/workflows/ci.yml`. |
| **Client** | Ein überwachter Rechner, auf dem der Agent läuft. |
| **Commit** | Gespeicherter Stand von Änderungen in Git, mit einer Nachricht dazu. |
| **CSS** | Sprache, die das Aussehen einer Webseite festlegt (Farben, Abstände, Schrift). Bei uns in `src/frontend/static/stil.css`. |
| **Datenbank** | Speichert die Messwerte dauerhaft. Bei uns PostgreSQL, siehe [Entscheidung 0005](entscheidungen/0005-datenbank-postgresql.md). |
| **Docker** | Werkzeug, das Programme in abgeschotteten Containern startet. Bei uns für eine Test-Datenbank, siehe [Tests](Tests.md#datenbanktests). |
| **Docstring** | Beschreibungstext in `"""…"""` direkt unter einer Funktion. |
| **Exit-Code** | Zahl, mit der ein Programm endet. 0 heißt „alles gut“, alles andere „Fehler“. Der Aufgabenplaner zeigt ihn an. Beim Agenten: 0 gesendet, 1 gepuffert oder abgelehnt, 2 Fehler. |
| **Fixture** | Vorbereitete Testdaten, die pytest einem Test als Parameter übergibt, z. B. `beispiel_messwerte` aus `tests/conftest.py` oder `tmp_path`. |
| **Flask** | Python-Bibliothek (Web-Framework), mit der wir Webseiten und später das Backend bauen. Siehe [Entscheidung 0002](entscheidungen/0002-frontend-technologie.md). |
| **Frontend** | Web-Oberfläche, auf der man die Messwerte ansieht. In Arbeit, siehe [Frontend-Plan](Frontend-Plan.md). |
| **HTTP-Statuscode** | Dreistellige Zahl in jeder Antwort eines Webservers: 200 OK, 201 angelegt, 400 Anfrage fehlerhaft, 404 nicht gefunden. |
| **Hardlimit** | Obere Grenze. Wird sie überschritten, gibt es einen Alarm mit Logeintrag und E-Mail. |
| **Integrationstest** | Test, der mehrere Module zusammen laufen lässt, z. B. Agent → echtes Backend oder Agent → `alarm` → Log → Mail. Gegenstück zum Unit-Test. Siehe [Tests](Tests.md). |
| **Issue** | Aufgabe oder Fehlermeldung auf GitHub. |
| **JavaScript** | Programmiersprache, die im Browser läuft. Bei uns nur für den Alarmton: `src/frontend/static/alarm.js`. |
| **Jinja2** | Python-Bibliothek für HTML-Vorlagen: Platzhalter in einer HTML-Datei werden beim Aufruf mit Daten gefüllt. Kommt mit Flask, Vorlagen liegen in `src/frontend/templates/`. |
| **JSON** | Textformat für Daten aus Listen und Wörterbüchern, z. B. `{"alarme": []}`. Bei uns für die Mock-Daten und die Adresse `/alarme.json`. |
| **K3s** | Leichtgewichtige Kubernetes-Variante. Darauf sollen Backend, Datenbank und Frontend später laufen. |
| **Messwert** | Eine gemessene Zahl, z. B. Plattenbelegung in % oder Anzahl Prozesse. |
| **Mock / Attrappe** | Ersatz für ein echtes Objekt im Test, damit der Test immer gleich ausgeht. Siehe [Tests](Tests.md). |
| **Mock-Daten** | Erfundene, aber realistische Daten, mit denen man arbeitet, solange es die echte Datenquelle noch nicht gibt. Siehe [Frontend-Plan](Frontend-Plan.md). |
| **Monitoring** | Laufende Überwachung von Systemen, um Probleme früh zu erkennen. |
| **Polling** | Regelmäßiges Nachfragen, ob es etwas Neues gibt. Bei uns fragt `alarm.js` alle 10 Sekunden `/alarme.json` ab. |
| **PostgreSQL** | Freie Datenbank, die Daten in Tabellen speichert und mit SQL abgefragt wird. |
| **psutil** | Python-Bibliothek, mit der wir Systemwerte (CPU, RAM, Festplatte, Prozesse, Benutzer) auslesen. |
| **Puffer** | Zwischenspeicher. Beim Agenten der Ordner `puffer/` mit Messungen, die das Backend noch nicht bekommen hat; sie werden beim nächsten Lauf nachgesendet. |
| **Pull Request (PR)** | Antrag, die Änderungen eines Branches in `main` zu übernehmen. Wird vorher reviewt. |
| **pytest** | Werkzeug, mit dem wir Tests schreiben und ausführen. |
| **Route** | Verbindung zwischen einer Adresse (z. B. `/`) und der Python-Funktion, die die Seite dazu erzeugt. In Flask mit `@app.route("/")`. |
| **Review** | Eine andere Person liest den Code im PR und gibt Rückmeldung. |
| **Schwellenwert** | Oberbegriff für Soft- und Hardlimit. |
| **SQL** | Sprache, mit der man Daten in einer Datenbank anlegt, ändert und abfragt, z. B. `SELECT * FROM clients`. |
| **SQL-Injection** | Angriff, bei dem Eingaben als SQL-Befehl ausgeführt werden. Schutz: Werte immer über Platzhalter (`%s`) übergeben, nie in den SQL-Text einbauen. |
| **SMTP** | Protokoll zum Versenden von E-Mails. |
| **Softlimit** | Untere Warnschwelle. Wird sie überschritten, gibt es eine Warnung und einen Logeintrag, aber keine E-Mail. |
| **Swap** | Auslagerungsspeicher auf der Festplatte, den das Betriebssystem nutzt, wenn der RAM voll ist. Viel Swap-Nutzung macht den Rechner langsam. |
| **systemd-Timer** | Linux-Weg, ein Programm regelmäßig zu starten. Besteht aus einer `.service`-Datei (was) und einer `.timer`-Datei (wann). |
| **Unit-Test** | Test für eine einzelne Funktion, getrennt vom Rest des Programms. |
| **Vagrant** | Werkzeug, das eine VM aus einer Textdatei (`Vagrantfile`) erzeugt und einrichtet. Bei uns geplant als Umgebung, in der K3s läuft. Siehe [Sequenzdiagramm](Sequenzdiagramm.md#5-deployment-in-k3s-auf-vagrant-geplant). |
| **venv** | Virtuelle Python-Umgebung nur für dieses Projekt. Siehe [Einstieg](Einstieg.md). |
| **VM** (virtuelle Maschine) | Ein vollständiger Rechner mit eigenem Betriebssystem, der als Programm auf einem echten Rechner läuft. Nicht verwechseln mit venv. |
