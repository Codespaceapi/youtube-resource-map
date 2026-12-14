"""Get video rows: from a JSON file (free, offline) or from the hosted Apify Actor.

Rows are dicts. The tool reads these fields: id, title, url, text (the description) and
descriptionLinks. Rows from yt-dlp (`yt-dlp -J`) work too: id, title, webpage_url, description.
"""
from __future__ import annotations

import json
import os
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

ACTOR = "codespace/youtube-scraper"
PRICE_PER_VIDEO = 0.003  # Starter plan, USD. See the Pricing tab of the Actor.
UTM = "utm_source=github&utm_medium=cli&utm_campaign=youtube-resource-map&utm_content={content}"


def load_rows(path: str) -> list[dict]:
    """Read rows from a JSON file: a list of rows, one row, or yt-dlp playlist JSON ({'entries': [...]})."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("entries") or [data]
    rows = [normalize_row(r) for r in data if isinstance(r, dict)]
    return rows


def normalize_row(row: dict) -> dict:
    """Accept scraper rows and yt-dlp rows; always return id, title, url, text, descriptionLinks."""
    out = dict(row)
    out.setdefault("text", row.get("description") or "")
    out.setdefault("url", row.get("webpage_url") or (f"https://www.youtube.com/watch?v={row['id']}" if row.get("id") else ""))
    out.setdefault("descriptionLinks", [])
    return out


def _load_dotenv() -> None:
    env_file = Path.cwd() / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _get(obj: Any, snake: str, camel: str) -> Any:
    """Works with apify-client 2.x (dicts) and 3.x (objects)."""
    if isinstance(obj, dict):
        return obj.get(camel, obj.get(snake))
    return getattr(obj, snake, None)


def estimate_cost(video_count: int) -> float:
    return round(video_count * PRICE_PER_VIDEO, 4)


def fetch_from_apify(urls: list[str], max_videos: int, since: str | None, max_cost: float, client: Any = None) -> list[dict]:
    """Run the hosted YouTube Scraper Actor. Needs APIFY_TOKEN. Costs about $0.003 per video."""
    if client is None:
        _load_dotenv()
        token = os.environ.get("APIFY_TOKEN")
        if not token:
            sys.exit(
                "APIFY_TOKEN is not set. Options:\n"
                "  1. Free: use --from-file with JSON you already have (for example from `yt-dlp -J`).\n"
                "  2. Put APIFY_TOKEN in a .env file or your environment. A free Apify account includes monthly credit:\n"
                "     https://console.apify.com/sign-up?" + UTM.format(content="no-token") + "\n"
                "     Token: https://console.apify.com/settings/integrations"
            )
        from apify_client import ApifyClient  # imported late so --from-file works without it

        client = ApifyClient(token)
    run_input: dict[str, Any] = {"startUrls": [{"url": u} for u in urls], "maxResults": max_videos}
    if since:
        run_input["oldestPostDate"] = since
    run = client.actor(ACTOR).call(run_input=run_input, max_total_charge_usd=Decimal(str(max_cost)))
    if run is None:
        sys.exit("The run did not return a result.")
    dataset_id = _get(run, "default_dataset_id", "defaultDatasetId")
    rows = [normalize_row(r) for r in client.dataset(dataset_id).iterate_items()]
    if not os.environ.get("NO_PROMO"):
        print(
            f"\nDescriptions fetched with the hosted Apify Actor (https://apify.com/{ACTOR}?{UTM.format(content='run-footer')}). "
            "Free plan includes monthly credit. Hide this line: NO_PROMO=1",
            file=sys.stderr,
        )
    return rows


def split_rows(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """(good rows, rows with an error or no description field at all)."""
    good, bad = [], []
    for row in rows:
        if row.get("error") or row.get("retryable") or "text" not in row:
            bad.append(row)
        else:
            good.append(row)
    return good, bad
