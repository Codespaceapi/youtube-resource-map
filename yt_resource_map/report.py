"""Write the resource map as Markdown, CSV or JSON."""
from __future__ import annotations

import csv
import io
import json
from datetime import date

from .build import affiliate_without_disclosure

ORDER = ["github", "paper", "book", "code", "docs", "website", "newsletter", "community", "support", "shop", "social", "youtube", "short link"]
TITLES = {
    "github": "GitHub repos", "paper": "Papers", "book": "Books", "code": "Code, models and notebooks", "docs": "Docs",
    "website": "Websites and tools", "newsletter": "Newsletters", "community": "Communities", "support": "Support the creator",
    "shop": "Shops", "social": "Social profiles", "youtube": "Other YouTube links", "short link": "Short links (target hidden)",
}


def _videos_text(res: dict, limit: int = 3) -> str:
    titles = [m["title"] or m["url"] for m in res["mentions"]]
    more = f" and {len(titles) - limit} more" if len(titles) > limit else ""
    return "; ".join(f"*{t}*" for t in titles[:limit]) + more


def to_markdown(result: dict, only: set[str] | None = None, show_chapters: bool = False, title: str = "Resource map") -> str:
    resources = [r for r in result["resources"] if not only or r["category"] in only]
    by_url = {r["url"]: r for r in result["resources"]}
    out = [f"# {title}", "", f"{len(result['videos'])} videos, {len(result['resources'])} different links. Made with yt-resource-map on {date.today().isoformat()}.", ""]

    new = [r for r in resources if r.get("new")]
    if result.get("first_run"):
        out += ["> First run: nothing to compare with yet. Run it again later with the same state file to see what is new.", ""]
    elif new:
        out += [f"## New since the last run ({len(new)})", ""]
        out += [f"- [{r['url']}]({r['url']}) ({r['category']}), in {_videos_text(r, 2)}" for r in new] + [""]
    elif "first_run" in result:
        out += ["## New since the last run", "", "No new links.", ""]

    for cat in ORDER:
        group = [r for r in resources if r["category"] == cat]
        if not group:
            continue
        out += [f"## {TITLES[cat]} ({len(group)})", ""]
        for r in group:
            flag = ""
            if r["affiliate"] == "likely":
                flag = " [likely affiliate]"
            elif r["affiliate"] == "possible":
                flag = " [possible affiliate]"
            count = f" x{len(r['mentions'])}" if len(r["mentions"]) > 1 else ""
            out.append(f"- [{r['url']}]({r['url']}){count}{flag}: {_videos_text(r)}")
        out.append("")

    sponsored = [v for v in result["videos"] if v["sponsor_lines"] or v["promo_codes"]]
    if sponsored:
        out += ["## Sponsor lines and promo codes (from the description text)", "", "Heuristic: it finds words like sponsor, promo, use code. It can miss things and can be wrong.", ""]
        for v in sponsored:
            codes = f" Codes: {', '.join(v['promo_codes'])}." if v["promo_codes"] else ""
            disc = "disclosure words found" if v["disclosure"] else "no disclosure words found"
            out.append(f"- **{v['title']}** ({disc}).{codes}")
            out += [f"  - \"{line}\"" for line in v["sponsor_lines"][:3]]
        out.append("")

    missing = [(v, affiliate_without_disclosure(v, by_url)) for v in result["videos"]]
    missing = [(v, links) for v, links in missing if links]
    if missing:
        out += ["## Likely affiliate links without disclosure words", "", "These descriptions have links that look like affiliate links, and no words like affiliate, sponsored or #ad. A hint to check by hand. It is not a legal finding.", ""]
        for v, links in missing:
            out.append(f"- **{v['title']}**: {len(links)} link(s), for example {links[0]}")
        out.append("")

    if show_chapters:
        with_ch = [v for v in result["videos"] if v["chapters"]]
        if with_ch:
            out += ["## Creator chapters", ""]
            for v in with_ch:
                out += [f"### {v['title']}", ""] + [f"- {c['time']} {c['label']}" for c in v["chapters"]] + [""]
    return "\n".join(out).rstrip() + "\n"


def to_csv(result: dict, only: set[str] | None = None) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["category", "url", "domain", "mentions", "affiliate", "new", "first_video_title", "first_video_url"])
    for r in result["resources"]:
        if only and r["category"] not in only:
            continue
        first = r["mentions"][0]
        writer.writerow([r["category"], r["url"], r["domain"], len(r["mentions"]), r["affiliate"], r.get("new", ""), first["title"], first["url"]])
    return buf.getvalue()


def to_json(result: dict) -> str:
    return json.dumps(result, indent=2, ensure_ascii=False)
