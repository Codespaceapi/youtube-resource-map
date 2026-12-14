"""Find links in a video description and clean them up."""
from __future__ import annotations

import re
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

URL_RE = re.compile(r"https?://[^\s<>\"'“”]+", re.IGNORECASE)
TRAILING = ".,;:!?)]}>’”"
TRACKING_PARAMS = {"fbclid", "gclid", "dclid", "msclkid", "si", "feature", "igshid", "mc_cid", "mc_eid", "ref_src", "ref_url", "pp", "app"}


def _unwrap_youtube_redirect(url: str) -> str:
    parts = urlsplit(url)
    if parts.netloc.lower().endswith("youtube.com") and parts.path == "/redirect":
        target = dict(parse_qsl(parts.query)).get("q")
        if target:
            return unquote(target)
    return url


def clean_url(raw: str) -> str:
    """Trim trailing punctuation, unwrap YouTube redirects."""
    url = raw.strip().rstrip(TRAILING)
    return _unwrap_youtube_redirect(url)


def normalize(url: str) -> str:
    """Same link, one spelling: lowercase host, no tracking parameters, no fragment, no trailing slash."""
    parts = urlsplit(clean_url(url))
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    kept = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
    ]
    path = parts.path.rstrip("/") or ""
    return urlunsplit((parts.scheme.lower(), host, path, urlencode(kept), ""))


def extract_links(text: str, listed: list | None = None) -> list[str]:
    """All raw links of a description, in order, no duplicates.

    listed: the 'descriptionLinks' list from the scraper (dicts with 'url') or plain strings.
    """
    found: list[str] = []
    for item in listed or []:
        url = item.get("url") if isinstance(item, dict) else item
        if url:
            found.append(clean_url(str(url)))
    for match in URL_RE.finditer(text or ""):
        found.append(clean_url(match.group(0)))
    seen: set[str] = set()
    result = []
    for url in found:
        key = normalize(url)
        if key and key not in seen:
            seen.add(key)
            result.append(url)
    return result


def domain(url: str) -> str:
    host = urlsplit(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host
