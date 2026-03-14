import logging

import feedparser
import requests

from app.config import REQUEST_TIMEOUT, RSS_FEED_URL
from app.database import insert_alert
from utils.cap_parser import parse_cap_xml


LOGGER = logging.getLogger(__name__)


def ingest_alerts():
    summary = {
        "rss_items": 0,
        "inserted": 0,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
    }

    try:
        response = requests.get(RSS_FEED_URL, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as exc:
        LOGGER.error("RSS fetch failed: %s", exc)
        raise RuntimeError("failed to fetch RSS feed") from exc

    feed = feedparser.parse(response.content)
    if getattr(feed, "bozo", 0):
        LOGGER.warning("RSS parsing reported bozo_exception: %s", getattr(feed, "bozo_exception", None))

    entries = getattr(feed, "entries", [])
    summary["rss_items"] = len(entries)

    session = requests.Session()

    for entry in entries:
        cap_url = getattr(entry, "link", None) or getattr(entry, "guid", None)
        if not cap_url:
            summary["skipped"] += 1
            continue

        try:
            cap_response = session.get(cap_url, timeout=REQUEST_TIMEOUT)
            cap_response.raise_for_status()
            alert = parse_cap_xml(cap_response.text, cap_url)
            if alert is None or not alert.get("identifier"):
                summary["skipped"] += 1
                continue

            is_new = insert_alert(alert)
            if is_new:
                summary["inserted"] += 1
            else:
                summary["updated"] += 1
        except requests.RequestException as exc:
            summary["failed"] += 1
            LOGGER.error("CAP download failed for %s: %s", cap_url, exc)
        except ValueError as exc:
            summary["failed"] += 1
            LOGGER.error("CAP parsing failed for %s: %s", cap_url, exc)
        except Exception as exc:
            summary["failed"] += 1
            LOGGER.exception("Unexpected ingestion failure for %s: %s", cap_url, exc)

    return summary
