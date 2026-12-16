"""Module database: stores clients and measurements in PostgreSQL.

The backend never talks to the database directly, but always through the
class PostgresStorage. Its methods have the same names as those of the data
source in the frontend (get_clients, get_history). That way the app can get
a fake storage in the tests that only keeps everything in a list.

The connection is described by a URL, e.g.
postgresql://mowato:PASSWORD@localhost:5432/mowato
It comes from the environment variable MOWATO_DATABASE_URL and is never in
the code.
"""

from datetime import timedelta

import psycopg
from psycopg.rows import dict_row

# The backend waits at most this many seconds for the database. After that
# there is an error, instead of the client waiting forever for an answer.
CONNECT_TIMEOUT_SECONDS = 5

# SQL that creates the tables. "IF NOT EXISTS" means: if the table already
# exists, nothing happens. So create_tables() may run at every start.
TABLES_SQL = """
CREATE TABLE IF NOT EXISTS clients (
    id               TEXT PRIMARY KEY,
    hostname         TEXT NOT NULL,
    operating_system TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS measurements (
    id                  SERIAL PRIMARY KEY,
    client_id           TEXT NOT NULL REFERENCES clients (id),
    timestamp           TIMESTAMP NOT NULL,
    disk_percent        DOUBLE PRECISION NOT NULL,
    process_count       INTEGER NOT NULL,
    cpu_percent         DOUBLE PRECISION NOT NULL,
    ram_percent         DOUBLE PRECISION NOT NULL,
    temperature_celsius DOUBLE PRECISION
);

-- An index is like the index of a book: the database finds the
-- measurements of a client or all old measurements without reading everything.
CREATE INDEX IF NOT EXISTS measurements_client_time
    ON measurements (client_id, timestamp);
CREATE INDEX IF NOT EXISTS measurements_time
    ON measurements (timestamp);
"""

# New client: create it. Known client: update hostname and operating system
# in case they changed. This is called "upsert".
SAVE_CLIENT_SQL = """
INSERT INTO clients (id, hostname, operating_system)
VALUES (%(client_id)s, %(hostname)s, %(operating_system)s)
ON CONFLICT (id) DO UPDATE
    SET hostname = EXCLUDED.hostname,
        operating_system = EXCLUDED.operating_system
"""

# %(name)s are placeholders. psycopg inserts the values safely. Never build
# values into SQL with f-strings: that opens the door to SQL injection.
SAVE_MEASUREMENT_SQL = """
INSERT INTO measurements (client_id, timestamp, disk_percent,
                          process_count, cpu_percent, ram_percent,
                          temperature_celsius)
VALUES (%(client_id)s, %(timestamp)s, %(disk_percent)s,
        %(process_count)s, %(cpu_percent)s, %(ram_percent)s,
        %(temperature_celsius)s)
"""

CLIENTS_SQL = """
SELECT id, hostname, operating_system
FROM clients
ORDER BY id
"""

# The newest measurement of a client. %s is the placeholder for the ID.
LAST_MEASUREMENT_SQL = """
SELECT timestamp, disk_percent, process_count,
       cpu_percent, ram_percent, temperature_celsius
FROM measurements
WHERE client_id = %s
ORDER BY timestamp DESC
LIMIT 1
"""

CLIENT_EXISTS_SQL = "SELECT id FROM clients WHERE id = %s"

# All measurements of a client, the oldest first.
HISTORY_SQL = """
SELECT timestamp, disk_percent, process_count,
       cpu_percent, ram_percent, temperature_celsius
FROM measurements
WHERE client_id = %s
ORDER BY timestamp
"""

DELETE_OLD_MEASUREMENTS_SQL = "DELETE FROM measurements WHERE timestamp < %s"


class DatabaseUnavailable(Exception):
    """The database does not answer (server off, network gone, wrong password)."""


def measurement_as_dict(row):
    """Turns a table row into a measurement in the format of the frontend."""
    measurement = dict(row)
    # JSON has no date values. So the timestamp becomes a text,
    # e.g. "2026-12-10T09:00:00", as in src/frontend/data/mock_data.json.
    measurement["timestamp"] = measurement["timestamp"].isoformat()
    return measurement


class PostgresStorage:
    """Stores clients and measurements in a PostgreSQL database."""

    def __init__(self, connection_url):
        """Remembers the URL. It only connects at the first query."""
        self.connection_url = connection_url

    def _connect(self):
        """Opens a new connection that returns rows as dict."""
        # Every method opens its own connection and closes it again. That is
        # not the fastest, but simple and robust. A connection pool would be
        # the next step if it gets too slow.
        try:
            return psycopg.connect(
                self.connection_url, row_factory=dict_row,
                connect_timeout=CONNECT_TIMEOUT_SECONDS)
        except psycopg.OperationalError as error:
            # We translate the psycopg error into our own. That way app.py
            # does not need to know anything about psycopg. "from error"
            # attaches the original error so that it is not lost in the log.
            raise DatabaseUnavailable(str(error)) from error

    def is_reachable(self):
        """Returns True if the database answers a query."""
        try:
            with self._connect() as connection:
                connection.execute("SELECT 1")
        except DatabaseUnavailable:
            return False
        return True

    def create_tables(self):
        """Creates the tables if they do not exist yet."""
        # "with" closes the connection at the end and confirms (commit) the
        # changes. If there is an error, they are undone (rollback).
        with self._connect() as connection:
            connection.execute(TABLES_SQL)

    def save_measurement(self, measurement):
        """Saves the client (if new) and the measurement."""
        # Both in the same connection, so in one transaction: either client
        # and measurement are saved, or neither of them.
        with self._connect() as connection:
            connection.execute(SAVE_CLIENT_SQL, measurement)
            connection.execute(SAVE_MEASUREMENT_SQL, measurement)

    def get_clients(self):
        """Returns all clients with their last measurement."""
        result = []
        with self._connect() as connection:
            clients = connection.execute(CLIENTS_SQL).fetchall()
            for client in clients:
                # One query per client. With many clients a JOIN would be
                # faster, but harder to read. At our size it does not matter.
                row = connection.execute(
                    LAST_MEASUREMENT_SQL, (client["id"],)).fetchone()
                if row is None:
                    last_measurement = None
                else:
                    last_measurement = measurement_as_dict(row)
                result.append({
                    "id": client["id"],
                    "hostname": client["hostname"],
                    "operating_system": client["operating_system"],
                    "last_measurement": last_measurement,
                })
        return result

    def get_history(self, client_id):
        """Returns all measurements of a client, sorted by time."""
        with self._connect() as connection:
            client = connection.execute(
                CLIENT_EXISTS_SQL, (client_id,)).fetchone()
            if client is None:
                raise KeyError(f"Unknown client ID: {client_id}")
            rows = connection.execute(HISTORY_SQL, (client_id,)).fetchall()
        return [measurement_as_dict(row) for row in rows]

    def delete_old_measurements(self, days, now):
        """Deletes measurements older than `days` days; returns the count."""
        # now is passed in instead of calling datetime.now() here. That way a
        # test can set a fixed time, like the clock in the frontend.
        limit = now - timedelta(days=days)
        with self._connect() as connection:
            result = connection.execute(DELETE_OLD_MEASUREMENTS_SQL, (limit,))
            # rowcount: how many rows the command changed/deleted.
            return result.rowcount
