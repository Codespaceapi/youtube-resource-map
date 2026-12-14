"""Command line: yt-resource-map <channel, playlist or video links>  or  --from-file rows.json"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .build import build_map
from .fetch import estimate_cost, fetch_from_apify, load_rows, split_rows
from .report import to_csv, to_json, to_markdown
from .state import diff_and_update, load_state, save_state


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="yt-resource-map", description="Every link, repo, paper, book, sponsor and chapter in YouTube descriptions. Unofficial; not affiliated with YouTube or Google.")
    p.add_argument("urls", nargs="*", help="YouTube channel, playlist or video links")
    p.add_argument("--from-file", help="Read rows from a JSON file instead of fetching (free). Works with scraper rows and `yt-dlp -J` output.")
    p.add_argument("--max-videos", type=int, default=20, help="Videos to read per link (default 20)")
    p.add_argument("--since", help='Only videos newer than this, for example "30 days"')
    p.add_argument("--max-cost", type=float, default=1.0, help="Spending limit in USD for the fetch (default 1.0)")
    p.add_argument("--format", choices=["md", "csv", "json"], default="md")
    p.add_argument("-o", "--output", help="Write to this file instead of printing")
    p.add_argument("--only", help="Only these groups, comma-separated: github,paper,book,code,docs,website,newsletter,community,support,shop,social,youtube")
    p.add_argument("--chapters", action="store_true", help="Add the creators' own chapters to the Markdown report")
    p.add_argument("--state", default="resource-map-state.json", help="File that remembers earlier runs (default resource-map-state.json)")
    p.add_argument("--no-state", action="store_true", help="Do not read or write a state file")
    p.add_argument("--yes", action="store_true", help="Do not ask before spending money")
    p.add_argument("--version", action="version", version=__version__)
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.from_file and not args.urls:
        print("Give at least one YouTube link, or --from-file rows.json. Try --help.", file=sys.stderr)
        return 2

    if args.from_file:
        rows = load_rows(args.from_file)
    else:
        estimate = estimate_cost(args.max_videos * len(args.urls))
        print(f"Plan: up to {args.max_videos * len(args.urls)} videos, about ${estimate} on the Apify Starter plan (limit ${args.max_cost}).", file=sys.stderr)
        if not args.yes and sys.stdin.isatty() and input("Continue? [y/N] ").strip().lower() != "y":
            print("Stopped. Nothing was spent.", file=sys.stderr)
            return 1
        rows = fetch_from_apify(args.urls, args.max_videos, args.since, args.max_cost)

    good, bad = split_rows(rows)
    if bad:
        print(f"{len(bad)} row(s) skipped (error, blocked or no description). Blocked rows are free; run again later.", file=sys.stderr)
    if not good:
        print("No descriptions to read.", file=sys.stderr)
        return 1

    result = build_map(good)
    if not args.no_state:
        state = diff_and_update(load_state(args.state), result)
        save_state(state, args.state)
    only = {s.strip() for s in args.only.split(",")} if args.only else None

    text = {"md": lambda: to_markdown(result, only, args.chapters), "csv": lambda: to_csv(result, only), "json": lambda: to_json(result)}[args.format]()
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Saved {args.output}", file=sys.stderr)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
