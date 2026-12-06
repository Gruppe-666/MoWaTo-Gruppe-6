# Mitarbeiten an MoWaTo

Diese Regeln sorgen dafür, dass wir uns nicht gegenseitig Arbeit kaputt machen
und dass jede Person nachvollziehen kann, was passiert ist. Sie sind bewusst
einfach gehalten. Wenn eine Regel im Alltag nicht passt, sprecht sie im Team an
und ändert diese Datei per Pull Request.

## Ablauf einer Aufgabe

```mermaid
flowchart LR
    A[Issue anlegen<br/>oder übernehmen] --> B[Branch von main<br/>erstellen]
    B --> C[Kleine Commits]
    C --> D[Tests lokal<br/>ausführen]
    D --> E[Pull Request<br/>öffnen]
    E --> F[Review durch<br/>mind. 1 Person]
    F --> G[CI grün?]
    G --> H[Merge in main]
```

1. **Issue:** Jede Aufgabe beginnt mit einem Issue auf GitHub. Nutzt die
   Vorlagen „Aufgabe“ oder „Fehler“. Tragt euch als Assignee ein, damit alle
   sehen, wer woran arbeitet.
2. **Branch:** Holt den neuesten Stand und erstellt einen eigenen Branch:
   ```bash
   git switch main
   git pull
   git switch -c feature/kurze-beschreibung
   ```
3. **Arbeiten:** Lieber oft kleine Commits als ein großer am Ende.
4. **Prüfen:** Vor dem Push `python -m pytest` ausführen.
5. **Pull Request:** Auf GitHub einen PR gegen `main` öffnen. Die Vorlage
   füllt sich automatisch aus, bitte alle Punkte bearbeiten.
6. **Review:** Mindestens eine andere Person schaut drüber. Wer reviewt,
   stellt Fragen statt Befehle („Warum hast du …?“).
7. **Merge:** Erst wenn CI grün ist und das Review abgeschlossen ist.

Nie direkt auf `main` pushen.

## Branch-Namen

| Präfix | Wofür | Beispiel |
|---|---|---|
| `feature/` | Neue Funktion | `feature/ram-auslesen` |
| `fix/` | Fehlerbehebung | `fix/logpfad-linux` |
| `docs/` | Nur Dokumentation | `docs/glossar-erweitern` |
| `test/` | Nur Tests | `test/alarm-grenzfaelle` |
| `experiment/` | Ausprobieren, wird evtl. nie gemergt | `experiment/flask-api` |

Kleinbuchstaben, Wörter mit Bindestrich, keine Umlaute oder Leerzeichen.

## Commit-Nachrichten

Eine gute Commit-Nachricht sagt, **was** sich ändert und am besten auch
**warum**. Nachrichten wie „änderungen“, „123“ oder „fix“ helfen später
niemandem.

```text
Kurze Zusammenfassung im Imperativ (max. ca. 60 Zeichen)

Optional: Warum war die Änderung nötig? Was war vorher das Problem?
Bezug auf ein Issue: #12
```

Beispiele:

- ✅ `RAM-Auslastung in monitoring.py ermitteln`
- ✅ `Logpfad unter Linux korrigieren (#14)`
- ❌ `änderungen`
- ❌ `kleiner fix`

## Definition of Done

Eine Aufgabe ist erst fertig, wenn alle Punkte erfüllt sind:

- [ ] Der Code macht, was im Issue beschrieben ist.
- [ ] Es gibt Tests für das neue Verhalten, und `python -m pytest` läuft durch.
- [ ] Die CI auf GitHub ist grün.
- [ ] Neue Funktionen haben einen Docstring (siehe
      [Code-Richtlinien](docs/Code-Richtlinien.md)).
- [ ] Die Dokumentation ist angepasst (z. B. [Bestandsaufnahme](docs/Bestandsaufnahme.md),
      README oder Architektur).
- [ ] Keine Passwörter, Tokens oder persönlichen Daten im Code oder in Commits.
- [ ] Mindestens eine andere Person hat den PR reviewt.

## Reviews: worauf achten?

- Verstehe ich, was der Code macht, ohne nachzufragen?
- Passen Namen und Struktur zu den [Code-Richtlinien](docs/Code-Richtlinien.md)?
- Gibt es Tests, auch für Grenzfälle (z. B. Wert genau auf dem Limit)?
- Läuft der Code auch auf anderen Betriebssystemen als dem eigenen?
- Wurden Dateien geändert, die mit der Aufgabe nichts zu tun haben?

## KI-Assistenten

KI darf genutzt werden. Regeln und Tipps: [docs/KI-Nutzung.md](docs/KI-Nutzung.md).

## Hilfe holen

Wer länger als ca. 30 Minuten feststeckt, fragt im Team nach. Beschreibt dabei:
was ihr vorhattet, was ihr versucht habt und welche Fehlermeldung kommt
(als Text, nicht als Foto vom Bildschirm).
