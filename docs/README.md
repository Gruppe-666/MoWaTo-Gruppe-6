# Dokumentation – Übersicht

Hier liegt alles, was man über das Projekt wissen muss, ohne den Code lesen zu
müssen. Neue Teammitglieder lesen am besten in dieser Reihenfolge:

1. [Einstieg](Einstieg.md) – Rechner einrichten und Projekt starten
2. [Projektziel](Ziel.md) – Wohin wollen wir?
3. [Bestandsaufnahme](Bestandsaufnahme.md) – Was gibt es schon?
4. [Architektur](Architektur.md) – Wie soll es aufgebaut sein?
5. [Roadmap](Roadmap.md) – In welchen Schritten kommen wir dahin?
6. [Mitarbeiten](../CONTRIBUTING.md) – Wie arbeiten wir zusammen?

## Nachschlagen

| Dokument | Inhalt |
|---|---|
| [Code-Richtlinien](Code-Richtlinien.md) | Benennung, Aufbau von Funktionen, Logging, Fehlerbehandlung |
| [Tests](Tests.md) | Tests ausführen und schreiben, Beispiele aus dem Projekt |
| [KI-Nutzung](KI-Nutzung.md) | Wie wir KI-Assistenten einsetzen; Anweisungen für die KI in [AGENTS.md](../AGENTS.md) |
| [Glossar](Glossar.md) | Begriffe wie Softlimit, Agent, CI, K3s |
| [Entscheidungen](entscheidungen/README.md) | Warum wir etwas so gemacht haben |
| [API des Backends](API.md) | Endpunkte, Datenformat und Datenbanktabellen des Backends |
| [Lizenzen und Kosten](Lizenzen.md) | Welche Lizenzen und laufenden Kosten relevant sind |
| [Frontend-Plan](Frontend-Plan.md) | Geplanter Aufbau des Frontends, erst mit Mock-Daten |
| [Offene Fragen zum Client](Offene-Fragen-Client.md) | Was beim Review des Clients offen geblieben ist |
| [Verteilungsdiagramm](../verteilungsdiagramm.md) | Wie der heutige Prototyp auf einem Rechner läuft |
| [Infrastruktur und Lock-in](Infrastruktur-und-Lock-in.md) | Genutzte Dienste, Abhängigkeit von Anbietern und Gegenmaßnahmen |

## Regeln für die Dokumentation

- Dokumentation wird in Markdown (`.md`) geschrieben und liegt in `docs/`.
- Diagramme werden mit [Mermaid](https://mermaid.js.org/) direkt im Markdown
  gezeichnet. GitHub zeigt sie automatisch an.
- Wer Code ändert, passt die betroffene Doku im selben Pull Request an.
- Geplantes wird als „geplant“ gekennzeichnet, damit niemand denkt, es gäbe es
  schon.
- Links zwischen Dokumenten sind relativ (z. B. `[Tests](Tests.md)`), damit sie
  auf GitHub und lokal funktionieren.
