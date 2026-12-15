"""Modul datenbank: speichert Clients und Messungen in PostgreSQL.

Das Backend spricht nie direkt mit der Datenbank, sondern immer über die
Klasse PostgresSpeicher. Ihre Methoden heißen wie die der Datenquelle im
Frontend (hole_clients, hole_verlauf). So kann die App im Test einen falschen
Speicher bekommen, der alles nur in einer Liste hält.

Die Verbindung beschreibt eine URL, z. B.
postgresql://mowato:PASSWORT@localhost:5432/mowato
Sie kommt aus der Umgebungsvariable MOWATO_DATENBANK_URL und steht nie im Code.
"""

from datetime import timedelta

import psycopg
from psycopg.rows import dict_row

# So viele Sekunden wartet das Backend höchstens auf die Datenbank. Danach
# gibt es einen Fehler, statt dass der Client ewig auf eine Antwort wartet.
VERBINDUNG_TIMEOUT_SEKUNDEN = 5

# SQL, das die Tabellen anlegt. "IF NOT EXISTS" heißt: Gibt es die Tabelle
# schon, passiert nichts. So darf lege_tabellen_an() bei jedem Start laufen.
TABELLEN_SQL = """
CREATE TABLE IF NOT EXISTS clients (
    id             TEXT PRIMARY KEY,
    rechnername    TEXT NOT NULL,
    betriebssystem TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messungen (
    id                 SERIAL PRIMARY KEY,
    client_id          TEXT NOT NULL REFERENCES clients (id),
    zeitpunkt          TIMESTAMP NOT NULL,
    festplatte_prozent DOUBLE PRECISION NOT NULL,
    prozessanzahl      INTEGER NOT NULL,
    cpu_prozent        DOUBLE PRECISION NOT NULL,
    ram_prozent        DOUBLE PRECISION NOT NULL,
    temperatur_grad    DOUBLE PRECISION
);

-- Ein Index ist wie das Register eines Buchs: Die Datenbank findet die
-- Messungen eines Clients oder alle alten Messungen, ohne alles zu lesen.
CREATE INDEX IF NOT EXISTS messungen_client_zeit
    ON messungen (client_id, zeitpunkt);
CREATE INDEX IF NOT EXISTS messungen_zeit
    ON messungen (zeitpunkt);
"""

# Neuer Client: anlegen. Bekannter Client: Rechnername und Betriebssystem
# aktualisieren, falls sie sich geändert haben. Das heißt "Upsert".
CLIENT_SPEICHERN_SQL = """
INSERT INTO clients (id, rechnername, betriebssystem)
VALUES (%(client_id)s, %(rechnername)s, %(betriebssystem)s)
ON CONFLICT (id) DO UPDATE
    SET rechnername = EXCLUDED.rechnername,
        betriebssystem = EXCLUDED.betriebssystem
"""

# %(name)s sind Platzhalter. psycopg setzt die Werte sicher ein. Niemals
# Werte mit f-Strings in SQL einbauen: Das öffnet die Tür für SQL-Injection.
MESSUNG_SPEICHERN_SQL = """
INSERT INTO messungen (client_id, zeitpunkt, festplatte_prozent,
                       prozessanzahl, cpu_prozent, ram_prozent,
                       temperatur_grad)
VALUES (%(client_id)s, %(zeitpunkt)s, %(festplatte_prozent)s,
        %(prozessanzahl)s, %(cpu_prozent)s, %(ram_prozent)s,
        %(temperatur_grad)s)
"""

CLIENTS_SQL = """
SELECT id, rechnername, betriebssystem
FROM clients
ORDER BY id
"""

# Die neueste Messung eines Clients. %s ist der Platzhalter für die ID.
LETZTE_MESSUNG_SQL = """
SELECT zeitpunkt, festplatte_prozent, prozessanzahl,
       cpu_prozent, ram_prozent, temperatur_grad
FROM messungen
WHERE client_id = %s
ORDER BY zeitpunkt DESC
LIMIT 1
"""

CLIENT_VORHANDEN_SQL = "SELECT id FROM clients WHERE id = %s"

# Alle Messungen eines Clients, die älteste zuerst.
VERLAUF_SQL = """
SELECT zeitpunkt, festplatte_prozent, prozessanzahl,
       cpu_prozent, ram_prozent, temperatur_grad
FROM messungen
WHERE client_id = %s
ORDER BY zeitpunkt
"""

ALTE_MESSUNGEN_LOESCHEN_SQL = "DELETE FROM messungen WHERE zeitpunkt < %s"


class DatenbankNichtErreichbar(Exception):
    """Die Datenbank antwortet nicht (Server aus, Netzwerk weg, falsches Passwort)."""


def messung_als_dict(zeile):
    """Macht aus einer Tabellenzeile eine Messung im Format des Frontends."""
    messung = dict(zeile)
    # JSON kennt keine Datumswerte. Darum wird der Zeitpunkt zum Text,
    # z. B. "2026-12-10T09:00:00", wie in src/frontend/mockdaten.json.
    messung["zeitpunkt"] = messung["zeitpunkt"].isoformat()
    return messung


class PostgresSpeicher:
    """Speichert Clients und Messungen in einer PostgreSQL-Datenbank."""

    def __init__(self, verbindungs_url):
        """Merkt sich die URL. Verbunden wird erst bei der ersten Abfrage."""
        self.verbindungs_url = verbindungs_url

    def _verbinde(self):
        """Öffnet eine neue Verbindung, die Zeilen als dict zurückgibt."""
        # Jede Methode öffnet ihre eigene Verbindung und schließt sie wieder.
        # Das ist nicht das Schnellste, aber einfach und robust. Ein
        # Verbindungspool wäre der nächste Schritt, wenn es zu langsam wird.
        try:
            return psycopg.connect(
                self.verbindungs_url, row_factory=dict_row,
                connect_timeout=VERBINDUNG_TIMEOUT_SEKUNDEN)
        except psycopg.OperationalError as fehler:
            # Wir übersetzen den Fehler von psycopg in unseren eigenen. So
            # muss app.py nichts über psycopg wissen. Das "from fehler" hängt
            # den Originalfehler an, damit er im Log nicht verloren geht.
            raise DatenbankNichtErreichbar(str(fehler)) from fehler

    def ist_erreichbar(self):
        """Gibt True zurück, wenn die Datenbank auf eine Abfrage antwortet."""
        try:
            with self._verbinde() as verbindung:
                verbindung.execute("SELECT 1")
        except DatenbankNichtErreichbar:
            return False
        return True

    def lege_tabellen_an(self):
        """Legt die Tabellen an, falls es sie noch nicht gibt."""
        # "with" schließt die Verbindung am Ende und bestätigt (commit) die
        # Änderungen. Bei einem Fehler werden sie zurückgenommen (rollback).
        with self._verbinde() as verbindung:
            verbindung.execute(TABELLEN_SQL)

    def speichere_messung(self, messung):
        """Speichert den Client (falls neu) und die Messung."""
        # Beides in derselben Verbindung, also in einer Transaktion:
        # Entweder werden Client und Messung gespeichert oder keins von beiden.
        with self._verbinde() as verbindung:
            verbindung.execute(CLIENT_SPEICHERN_SQL, messung)
            verbindung.execute(MESSUNG_SPEICHERN_SQL, messung)

    def hole_clients(self):
        """Gibt alle Clients mit ihrer letzten Messung zurück."""
        ergebnis = []
        with self._verbinde() as verbindung:
            clients = verbindung.execute(CLIENTS_SQL).fetchall()
            for client in clients:
                # Für jeden Client eine eigene Abfrage. Bei vielen Clients
                # ginge das mit einem JOIN schneller, wäre aber schwerer zu
                # lesen. Bei unserer Größe spielt das keine Rolle.
                zeile = verbindung.execute(
                    LETZTE_MESSUNG_SQL, (client["id"],)).fetchone()
                if zeile is None:
                    letzte_messung = None
                else:
                    letzte_messung = messung_als_dict(zeile)
                ergebnis.append({
                    "id": client["id"],
                    "rechnername": client["rechnername"],
                    "betriebssystem": client["betriebssystem"],
                    "letzte_messung": letzte_messung,
                })
        return ergebnis

    def hole_verlauf(self, client_id):
        """Gibt alle Messungen eines Clients nach Zeit sortiert zurück."""
        with self._verbinde() as verbindung:
            client = verbindung.execute(
                CLIENT_VORHANDEN_SQL, (client_id,)).fetchone()
            if client is None:
                raise KeyError(f"Unbekannte Client-ID: {client_id}")
            zeilen = verbindung.execute(VERLAUF_SQL, (client_id,)).fetchall()
        return [messung_als_dict(zeile) for zeile in zeilen]

    def loesche_alte_messungen(self, tage, jetzt):
        """Löscht Messungen, die älter als `tage` Tage sind; gibt die Anzahl zurück."""
        # jetzt wird übergeben statt hier datetime.now() aufzurufen. So kann
        # ein Test eine feste Zeit vorgeben, wie die Uhr im Frontend.
        grenze = jetzt - timedelta(days=tage)
        with self._verbinde() as verbindung:
            ergebnis = verbindung.execute(ALTE_MESSUNGEN_LOESCHEN_SQL,
                                          (grenze,))
            # rowcount: wie viele Zeilen der Befehl geändert/gelöscht hat.
            return ergebnis.rowcount
