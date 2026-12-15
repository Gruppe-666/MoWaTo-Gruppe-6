"""Startdatei des MoWaTo-Agenten: python mowato.py --help

Der Code liegt in src/client/agent.py. Diese Datei liegt im Hauptverzeichnis,
damit Python das Paket src findet, egal aus welchem Ordner der Aufgabenplaner
sie startet.
"""

from src.client.agent import main

if __name__ == "__main__":
    raise SystemExit(main())
