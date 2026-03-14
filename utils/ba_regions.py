import unicodedata


REGION_GROUPS = {
    "sudoeste": [
        "Bahía Blanca",
        "Coronel Rosales",
        "Villarino",
        "Patagones",
        "Monte Hermoso",
        "Tornquist",
        "Puan",
        "Saavedra",
        "Coronel Dorrego",
        "Coronel Pringles",
        "Coronel Suárez",
    ],
    "oeste": [
        "Adolfo Alsina",
        "Guaminí",
        "Pellegrini",
        "Salliqueló",
        "Tres Lomas",
        "Daireaux",
        "General La Madrid",
        "Laprida",
    ],
    "centro": [
        "Benito Juárez",
        "Tres Arroyos",
        "Gonzales Chaves",
        "Azul",
        "Olavarría",
        "Tandil",
    ],
    "sur_costa": [
        "Necochea",
        "Lobería",
        "San Cayetano",
        "Tres Arroyos",
        "Monte Hermoso",
    ],
}


def _normalize_text(value):
    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower()


NORMALIZED_REGION_GROUPS = {
    region: [_normalize_text(name) for name in names]
    for region, names in REGION_GROUPS.items()
}


def normalize_name(value):
    return _normalize_text(value)


def detect_ba_region(area_text):
    haystack = _normalize_text(area_text)
    for region in ("sudoeste", "oeste", "centro", "sur_costa"):
        for district in NORMALIZED_REGION_GROUPS[region]:
            if district in haystack:
                return region
    return None


def detect_ba_region_from_partidos(partidos):
    for region in ("sudoeste", "oeste", "centro", "sur_costa"):
        region_partidos = set(NORMALIZED_REGION_GROUPS[region])
        for partido in partidos:
            if _normalize_text(partido) in region_partidos:
                return region
    return None
