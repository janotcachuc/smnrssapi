import json
from functools import lru_cache

from shapely.geometry import MultiPolygon, Point, Polygon, shape
from shapely.ops import unary_union

from app.config import BASE_DIR
from utils.ba_regions import normalize_name


PARTIDOS_GEOJSON_PATH = BASE_DIR / "data" / "partidos.geojson"
LOCALIDADES_GEOJSON_PATH = BASE_DIR / "data" / "localidades.geojson"


def _clean_geometry(geometry):
    if geometry.is_empty:
        return geometry
    if not geometry.is_valid:
        geometry = geometry.buffer(0)
    return geometry


@lru_cache(maxsize=1)
def load_ba_partidos():
    with open(PARTIDOS_GEOJSON_PATH, "r", encoding="utf-8") as geojson_file:
        data = json.load(geojson_file)

    partidos = []
    for feature in data.get("features", []):
        properties = feature.get("properties", {})
        partido = properties.get("nam")
        geometry = feature.get("geometry")
        if not partido or not geometry:
            continue

        partidos.append(
            {
                "name": partido,
                "normalized_name": normalize_name(partido),
                "geometry": _clean_geometry(shape(geometry)),
            }
        )

    return partidos


@lru_cache(maxsize=1)
def load_ba_localidades():
    with open(LOCALIDADES_GEOJSON_PATH, "r", encoding="utf-8") as geojson_file:
        data = json.load(geojson_file)

    localidades = []
    for feature in data.get("features", []):
        properties = feature.get("properties", {})
        geometry = feature.get("geometry")
        nombre = properties.get("nombre")
        provincia = (properties.get("provincia") or {}).get("nombre")
        if not nombre or not geometry or provincia != "Buenos Aires":
            continue

        point = _clean_geometry(shape(geometry))
        if point.is_empty:
            continue

        localidades.append(
            {
                "name": nombre,
                "normalized_name": normalize_name(nombre),
                "geometry": point,
                "partido": (properties.get("departamento") or {}).get("nombre"),
            }
        )

    return localidades


def list_ba_partidos():
    return sorted({partido["name"] for partido in load_ba_partidos()})


def list_ba_localidades():
    return sorted({localidad["name"] for localidad in load_ba_localidades()})


def parse_cap_polygon(polygon_text):
    coordinates = []
    for pair in (polygon_text or "").split():
        try:
            lat_text, lon_text = pair.split(",", 1)
            coordinates.append((float(lon_text), float(lat_text)))
        except ValueError:
            continue

    if len(coordinates) < 3:
        return None

    if coordinates[0] != coordinates[-1]:
        coordinates.append(coordinates[0])

    geometry = Polygon(coordinates)
    geometry = _clean_geometry(geometry)
    return geometry if not geometry.is_empty else None


def build_cap_geometry(polygons):
    shapes = []
    for polygon_text in polygons or []:
        geometry = parse_cap_polygon(polygon_text)
        if geometry is not None:
            shapes.append(geometry)

    if not shapes:
        return None

    if len(shapes) == 1:
        return shapes[0]

    geometry = unary_union(shapes)
    if isinstance(geometry, Polygon):
        geometry = geometry
    elif isinstance(geometry, MultiPolygon):
        geometry = geometry
    geometry = _clean_geometry(geometry)
    return geometry if not geometry.is_empty else None


def detect_ba_partidos(polygons):
    cap_geometry = build_cap_geometry(polygons)
    if cap_geometry is None:
        return []

    matched = []
    for partido in load_ba_partidos():
        if partido["geometry"].intersects(cap_geometry):
            matched.append(partido["name"])

    return sorted(set(matched))


def detect_ba_localidades(polygons):
    cap_geometry = build_cap_geometry(polygons)
    if cap_geometry is None:
        return []

    matched = []
    for localidad in load_ba_localidades():
        geometry = localidad["geometry"]
        if isinstance(geometry, Point) and cap_geometry.covers(geometry):
            matched.append(localidad["name"])

    return sorted(set(matched))
