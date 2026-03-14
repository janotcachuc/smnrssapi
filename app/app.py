import json
import logging
from datetime import datetime, timezone

from flask import Flask, jsonify, request

from app.database import (
    fetch_alerts,
    fetch_alerts_by_localidad as fetch_alerts_by_localidad_db,
    fetch_alerts_by_partido,
    init_db,
)
from app.ingest_alerts import ingest_alerts
from utils.ba_geo import list_ba_localidades, list_ba_partidos


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = Flask(__name__)
init_db()


def _parse_datetime(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _is_active(expires):
    expires_at = _parse_datetime(expires)
    if expires_at is None:
        return False
    return expires_at > datetime.now(timezone.utc).astimezone(expires_at.tzinfo)


def _deserialize_json_list(value):
    if not value:
        return []
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []


def _serialize_alert(row):
    return {
        "identifier": row["identifier"],
        "sent": row["sent"],
        "onset": row["onset"],
        "expires": row["expires"],
        "event": row["event"],
        "headline": row["headline"],
        "areas": _deserialize_json_list(row["areas"]),
        "partidos": _deserialize_json_list(row["ba_partidos"]),
        "localidades": _deserialize_json_list(row["ba_localidades"]),
        "cap_url": row["cap_url"],
        "ba_region": row["ba_region"],
        "active": _is_active(row["expires"]),
    }


@app.get("/")
def status():
    return jsonify({"service": "smn-alerts-api", "status": "running"})


@app.get("/update")
def update():
    try:
        ingest_alerts()
    except RuntimeError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 502
    return jsonify({"status": "updated"})


@app.get("/alerts")
def list_alerts():
    partido = request.args.get("partido")
    localidad = request.args.get("localidad")
    if partido:
        rows = fetch_alerts_by_partido(partido)
        return jsonify([_serialize_alert(row) for row in rows])
    if localidad:
        rows = fetch_alerts_by_localidad_db(localidad)
        return jsonify([_serialize_alert(row) for row in rows])

    rows = fetch_alerts()
    return jsonify([_serialize_alert(row) for row in rows])


@app.get("/alerts/active")
def list_active_alerts():
    rows = fetch_alerts()
    return jsonify([_serialize_alert(row) for row in rows if _is_active(row["expires"])])


@app.get("/alerts/buenos-aires")
def list_ba_alerts():
    rows = fetch_alerts("ba_region IS NOT NULL")
    return jsonify([_serialize_alert(row) for row in rows])


@app.get("/alerts/buenos-aires/<region>")
def list_ba_alerts_by_region(region):
    valid_regions = {"sudoeste", "oeste", "centro", "sur_costa"}
    if region not in valid_regions:
        return jsonify({"error": "invalid region"}), 400

    rows = fetch_alerts("ba_region = ?", (region,))
    return jsonify([_serialize_alert(row) for row in rows])


@app.get("/alerts/partido/<path:partido>")
def list_alerts_by_partido(partido):
    rows = fetch_alerts_by_partido(partido)
    return jsonify([_serialize_alert(row) for row in rows])


@app.get("/alerts/localidad/<path:localidad>")
def list_alerts_by_localidad(localidad):
    rows = fetch_alerts_by_localidad_db(localidad)
    return jsonify([_serialize_alert(row) for row in rows])


@app.get("/partidos")
def list_partidos():
    return jsonify(list_ba_partidos())


@app.get("/localidades")
def list_localidades():
    return jsonify(list_ba_localidades())
