---
name: entscheidung-dokumentieren
description: Architektur- oder Technikentscheidung als ADR in docs/entscheidungen/ festhalten. Nutzen, wenn das Team eine Technologie, Schnittstelle, Plattform oder Arbeitsregel wählt oder Optionen dafür vergleichen will.
---

# Entscheidung dokumentieren

1. Lies `docs/entscheidungen/README.md` und die Vorlage
   `docs/entscheidungen/0000-vorlage.md`. Ermittle die nächste freie Nummer.
2. Kläre mit dem Menschen: Welche Frage wird entschieden, wer war beteiligt,
   welche Möglichkeiten stehen zur Wahl? Fertig, wenn mindestens zwei
   Möglichkeiten benannt sind.
3. Recherchiere für jede Möglichkeit Vor- und Nachteile, bei Bibliotheken über
   Context7. Bewerte sie für ein Ausbildungsteam: Lernkurve, Doku, Aufwand,
   Windows und Linux.
4. Schreibe `docs/entscheidungen/NNNN-kurzer-titel.md` nach der Vorlage.
   Status `vorgeschlagen`, solange das Team nicht zugestimmt hat; die
   Entscheidung trifft das Team.
5. Trage die Entscheidung in die Liste in `docs/entscheidungen/README.md` ein
   und streiche sie aus den offenen Fragen. Verweise aus betroffenen Dokumenten
   (`docs/Ziel.md`, `docs/Architektur.md`, `docs/Roadmap.md`) darauf.
   Fertig, wenn alle Links funktionieren.
