import sqlite3
from contextlib import contextmanager

from app.config import DB_PATH, DATA_DIR, SCHEMA_PATH
from utils.ba_regions import normalize_name


def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as connection:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
            connection.executescript(schema_file.read())
        existing_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(cap_alerts)")
        }
        if "ba_partidos" not in existing_columns:
            connection.execute("ALTER TABLE cap_alerts ADD COLUMN ba_partidos TEXT")
        if "ba_localidades" not in existing_columns:
            connection.execute("ALTER TABLE cap_alerts ADD COLUMN ba_localidades TEXT")
        connection.commit()


@contextmanager
def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def insert_alert(alert):
    with get_connection() as connection:
        existing = connection.execute(
            "SELECT 1 FROM cap_alerts WHERE identifier = ?",
            (alert["identifier"],),
        ).fetchone()

        query = """
            INSERT INTO cap_alerts (
                identifier, sent, onset, expires, event, headline, description,
                instruction, areas, polygons, cap_url, raw_xml, ba_region, ba_partidos,
                ba_localidades
            ) VALUES (
                :identifier, :sent, :onset, :expires, :event, :headline, :description,
                :instruction, :areas, :polygons, :cap_url, :raw_xml, :ba_region, :ba_partidos,
                :ba_localidades
            )
            ON CONFLICT(identifier) DO UPDATE SET
                sent = excluded.sent,
                onset = excluded.onset,
                expires = excluded.expires,
                event = excluded.event,
                headline = excluded.headline,
                description = excluded.description,
                instruction = excluded.instruction,
                areas = excluded.areas,
                polygons = excluded.polygons,
                cap_url = excluded.cap_url,
                raw_xml = excluded.raw_xml,
                ba_region = excluded.ba_region,
                ba_partidos = excluded.ba_partidos,
                ba_localidades = excluded.ba_localidades
        """
        connection.execute(query, alert)
        _replace_alert_partidos(connection, alert["identifier"], alert["ba_partidos"])
        _replace_alert_localidades(connection, alert["identifier"], alert["ba_localidades"])
        return existing is None


def _replace_alert_partidos(connection, identifier, partidos_json):
    connection.execute(
        "DELETE FROM cap_alert_partidos WHERE identifier = ?",
        (identifier,),
    )

    try:
        import json

        partidos = json.loads(partidos_json or "[]")
    except json.JSONDecodeError:
        partidos = []

    if not partidos:
        return

    rows = [
        (identifier, partido, normalize_name(partido))
        for partido in partidos
    ]
    connection.executemany(
        """
        INSERT INTO cap_alert_partidos (identifier, partido, partido_normalized)
        VALUES (?, ?, ?)
        """,
        rows,
    )


def _replace_alert_localidades(connection, identifier, localidades_json):
    connection.execute(
        "DELETE FROM cap_alert_localidades WHERE identifier = ?",
        (identifier,),
    )

    try:
        import json

        localidades = json.loads(localidades_json or "[]")
    except json.JSONDecodeError:
        localidades = []

    if not localidades:
        return

    rows = [
        (identifier, localidad, normalize_name(localidad))
        for localidad in localidades
    ]
    connection.executemany(
        """
        INSERT INTO cap_alert_localidades (identifier, localidad, localidad_normalized)
        VALUES (?, ?, ?)
        """,
        rows,
    )


def fetch_alerts(where_clause="", params=()):
    query = """
        SELECT identifier, sent, onset, expires, event, headline, description,
               instruction, areas, polygons, cap_url, raw_xml, ba_region, ba_partidos,
               ba_localidades, created_at
        FROM cap_alerts
    """
    if where_clause:
        query = f"{query} WHERE {where_clause}"
    query = f"{query} ORDER BY datetime(sent) DESC, created_at DESC"

    with get_connection() as connection:
        return connection.execute(query, params).fetchall()


def fetch_alerts_by_partido(partido):
    query = """
        SELECT a.identifier, a.sent, a.onset, a.expires, a.event, a.headline, a.description,
               a.instruction, a.areas, a.polygons, a.cap_url, a.raw_xml, a.ba_region,
               a.ba_partidos, a.ba_localidades, a.created_at
        FROM cap_alerts a
        JOIN cap_alert_partidos p ON p.identifier = a.identifier
        WHERE p.partido_normalized = ?
        ORDER BY datetime(a.sent) DESC, a.created_at DESC
    """
    with get_connection() as connection:
        return connection.execute(query, (normalize_name(partido),)).fetchall()


def fetch_alerts_by_localidad(localidad):
    query = """
        SELECT a.identifier, a.sent, a.onset, a.expires, a.event, a.headline, a.description,
               a.instruction, a.areas, a.polygons, a.cap_url, a.raw_xml, a.ba_region,
               a.ba_partidos, a.ba_localidades, a.created_at
        FROM cap_alerts a
        JOIN cap_alert_localidades l ON l.identifier = a.identifier
        WHERE l.localidad_normalized = ?
        ORDER BY datetime(a.sent) DESC, a.created_at DESC
    """
    with get_connection() as connection:
        return connection.execute(query, (normalize_name(localidad),)).fetchall()
