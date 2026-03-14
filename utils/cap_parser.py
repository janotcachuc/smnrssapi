import json
import xml.etree.ElementTree as ET

from utils.ba_geo import detect_ba_localidades, detect_ba_partidos
from utils.ba_regions import detect_ba_region
from utils.ba_regions import detect_ba_region_from_partidos


CAP_NAMESPACE = {"cap": "urn:oasis:names:tc:emergency:cap:1.2"}


def _find_text(element, path):
    found = element.find(path, CAP_NAMESPACE)
    if found is None or found.text is None:
        return None
    text = found.text.strip()
    return text or None


def parse_cap_xml(xml_content, cap_url):
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as exc:
        raise ValueError(f"invalid CAP XML: {exc}") from exc

    info = root.find("cap:info", CAP_NAMESPACE)
    if info is None:
        return None

    areas = []
    polygons = []

    for area in info.findall("cap:area", CAP_NAMESPACE):
        area_desc = _find_text(area, "cap:areaDesc")
        polygon = _find_text(area, "cap:polygon")
        if area_desc:
            areas.append(area_desc)
        if polygon:
            polygons.append(polygon)

    combined_areas = " | ".join(areas)
    ba_partidos = detect_ba_partidos(polygons)
    ba_localidades = detect_ba_localidades(polygons)
    ba_region = detect_ba_region_from_partidos(ba_partidos)
    if ba_region is None and combined_areas:
        ba_region = detect_ba_region(combined_areas)

    return {
        "identifier": _find_text(root, "cap:identifier"),
        "sent": _find_text(root, "cap:sent"),
        "onset": _find_text(info, "cap:onset"),
        "expires": _find_text(info, "cap:expires"),
        "event": _find_text(info, "cap:event"),
        "headline": _find_text(info, "cap:headline"),
        "description": _find_text(info, "cap:description"),
        "instruction": _find_text(info, "cap:instruction"),
        "areas": json.dumps(areas, ensure_ascii=False),
        "polygons": json.dumps(polygons, ensure_ascii=False),
        "cap_url": cap_url,
        "raw_xml": xml_content,
        "ba_region": ba_region,
        "ba_partidos": json.dumps(ba_partidos, ensure_ascii=False),
        "ba_localidades": json.dumps(ba_localidades, ensure_ascii=False),
    }
