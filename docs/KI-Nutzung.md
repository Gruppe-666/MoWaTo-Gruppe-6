# KI im Projekt nutzen

KI-Assistenten wie GitHub Copilot oder ChatGPT können beim Lernen
stark helfen oder das Lernen verhindern. Diese Seite beschreibt, wie wir sie
im Team einsetzen.

Die Anweisungen für die KI selbst stehen in [AGENTS.md](../AGENTS.md).
Wie die Werkzeuge eingerichtet sind, steht unten unter
[KI-Umgebung](#ki-umgebung).

## Grundsatz

**Du bist verantwortlich für jeden Code, den du committest, auch wenn ihn eine
KI geschrieben hat.** Wenn du eine Zeile im Review nicht erklären kannst,
gehört sie nicht in den Pull Request.

## Gute Nutzung

| Statt … | … lieber |
|---|---|
| „Schreib mir die Funktion für RAM-Auslastung.“ | „Ich will die RAM-Auslastung messen. Welche Funktion von psutil passt, und worauf muss ich achten?“ |
| Fehlermeldung einfügen und Lösung übernehmen | „Erkläre mir diese Fehlermeldung. Was ist die Ursache?“ Danach selbst beheben. |
| Großen Code-Block ungelesen übernehmen | Zeile für Zeile durchgehen und nachfragen, was du nicht verstehst. |
| KI schreibt Code und Tests | Du überlegst dir die Testfälle (Normal-, Grenz-, Fehlerfall), die KI hilft beim Formulieren. |
| „Mach das besser.“ | „Was könnte man an dieser Funktion verbessern, und warum?“ |

## Gute Fragen stellen

Eine gute Frage an die KI enthält:

1. **Kontext:** Welche Datei, welcher Meilenstein, welches Issue?
2. **Ziel:** Was soll am Ende funktionieren?
3. **Stand:** Was hast du schon versucht? Welche Fehlermeldung kommt?
4. **Wunsch:** Willst du einen Hinweis, eine Erklärung oder eine fertige
   Lösung?

## Prüfen, was die KI liefert

KI-Antworten klingen sicher, sind aber manchmal falsch. Prüfe immer:

- [ ] Läuft `python -m pytest` durch?
- [ ] Gibt es die verwendeten Funktionen wirklich? (Kurz in der Doku
      nachschlagen, z. B. [psutil](https://psutil.readthedocs.io/).)
- [ ] Läuft der Code unter Windows **und** Linux?
- [ ] Passt der Code zu unseren [Code-Richtlinien](Code-Richtlinien.md)?
- [ ] Hat die KI Dateien geändert, die nichts mit der Aufgabe zu tun haben?
- [ ] Kann ich jede Zeile erklären?

## Was nie in einen KI-Chat gehört

- Passwörter, Tokens, Zugangsdaten
- Echte Mailadressen oder persönliche Daten von Personen
- Inhalte von Logdateien mit Benutzernamen, ohne sie vorher unkenntlich zu
  machen

## Im Pull Request angeben

Wenn ein wesentlicher Teil mit KI-Hilfe entstanden ist, schreib das kurz in
den PR, z. B. „Testfälle selbst überlegt, Formulierung mit KI-Hilfe“. Das ist
keine Schande. Es hilft dem Review, genauer hinzuschauen.

## KI-Umgebung

Alle KI-Werkzeuge im Projekt nutzen dieselben Regeln, Skills und MCP-Server.
Jede Sache wird **an genau einer Stelle** gepflegt.

| Was | Datei |
|---|---|
| Projektregeln für die KI | `AGENTS.md` |
| Skills (wiederkehrende Abläufe) | `.github/skills/<name>/SKILL.md` |
| MCP-Server | `.vscode/mcp.json` |
| Editor-Einstellungen | `.vscode/settings.json` |
| Empfohlene Erweiterungen | `.vscode/extensions.json` |

Werkzeuge, die diese Dateien nicht lesen (z. B. ChatGPT im Browser): Inhalt von
`AGENTS.md` am Anfang des Chats mitgeben.

### MCP-Server

| Server | Wofür | Login |
|---|---|---|
| **Context7** | Aktuelle Dokumentation von Bibliotheken (psutil, pytest, später Backend- und Frontend-Frameworks). Verhindert, dass die KI Funktionen erfindet. | keiner |
| **GitHub** | Issues, Pull Requests und CI-Status lesen und bearbeiten | Anmelden mit dem GitHub-Konto |
| **Playwright** | Browser steuern und Web-Oberflächen testen (ab Meilenstein M5) | keiner, braucht Node.js |

Context7 und GitHub sind externe Dienste: Was ihr dort abfragt, geht an diese
Dienste. Keine Geheimnisse in Anfragen schreiben.

### Sicherheitsregeln

- **Werkzeugaufrufe nicht automatisch erlauben.** VS Code fragt, bevor die KI
  einen Befehl im Terminal ausführt oder ein MCP-Werkzeug nutzt. Diese Abfrage
  bleibt an, also kein „Always allow“ und kein globales Auto-Approve. Mit dem
  GitHub-Server kann die KI im Namen eures Kontos Issues, Branches und Pull
  Requests ändern.
- **Arbeitsbereich nur vertrauen, wenn ihr die Quelle kennt.** Ein fremdes
  Repository kann über `.vscode/` eigene MCP-Server und Aufgaben mitbringen.
  Im eingeschränkten Modus („Restricted Mode“) werden sie nicht gestartet.
- **Versionen fest angeben.** Lokal gestartete MCP-Server haben eine feste
  Version (z. B. `@playwright/mcp@0.0.86`), kein `@latest`. Aktualisiert wird
  bewusst per Pull Request.
- **Vor jedem Commit den Diff ansehen.** Nur Dateien committen, die ihr selbst
  ausgewählt habt.

### Einrichten (VS Code mit GitHub Copilot)

1. Projekt in VS Code öffnen und die empfohlenen Erweiterungen installieren
   (VS Code fragt automatisch).
2. `.vscode/mcp.json` öffnen und bei jedem Server auf „Start“ klicken. Bei
   GitHub „Auth“ wählen und mit dem GitHub-Konto anmelden.
3. Prüfen: Im Chat auf das Werkzeug-Symbol klicken. Alle drei Server sollten
   verbunden sein.
