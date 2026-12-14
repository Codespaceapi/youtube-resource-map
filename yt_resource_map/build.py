"""Turn video rows into a resource map: every link once, with where it was mentioned."""
from __future__ import annotations

from collections import OrderedDict

from .chapters import parse_chapters
from .classify import classify, sponsor_info
from .links import domain, extract_links, normalize


def build_map(rows: list[dict]) -> dict:
    resources: "OrderedDict[str, dict]" = OrderedDict()
    videos = []
    for row in rows:
        text = row.get("text") or ""
        raw_links = extract_links(text, row.get("descriptionLinks"))
        info = sponsor_info(text)
        video = {
            "id": row.get("id"),
            "title": row.get("title"),
            "url": row.get("url"),
            "channel": row.get("channelName") or row.get("channel") or row.get("uploader"),
            "date": row.get("date") or row.get("upload_date"),
            "links": [],
            "chapters": parse_chapters(text),
            **info,
        }
        for raw in raw_links:
            key = normalize(raw)
            tags = classify(raw)
            item = resources.setdefault(key, {"url": key, "domain": domain(key), "mentions": [], **tags})
            # keep the strongest affiliate flag seen across videos
            if tags["affiliate"] == "likely" or (tags["affiliate"] and not item["affiliate"]):
                item["affiliate"], item["affiliate_reason"] = tags["affiliate"], tags["affiliate_reason"]
            item["mentions"].append({"video_id": video["id"], "title": video["title"], "url": video["url"]})
            video["links"].append(key)
        videos.append(video)
    ordered = sorted(resources.values(), key=lambda r: (-len(r["mentions"]), r["category"], r["url"]))
    return {"videos": videos, "resources": ordered}


def affiliate_without_disclosure(video: dict, resources: dict[str, dict]) -> list[str]:
    """Links in a video that look like affiliate links, when the description has no disclosure words."""
    if video["disclosure"]:
        return []
    return [u for u in video["links"] if resources.get(u, {}).get("affiliate") == "likely"]
