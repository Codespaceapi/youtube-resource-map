# yt-resource-map

**Every link, repo, paper, book and sponsor in YouTube descriptions. One clean list, and what is new since last time.**

Point it at a channel, a playlist or a few videos. It reads the descriptions and gives you one list: GitHub repos, papers, books, tools, newsletters, communities, shops. Tracking junk is removed, the same link is counted once, and the next run shows only what is new.

> **Who made this:** I'm Finn. I also run the hosted [YouTube Scraper on Apify](https://apify.com/codespace/youtube-scraper?utm_source=github&utm_medium=readme&utm_campaign=youtube-resource-map&utm_content=top) that this tool can use to fetch descriptions. You don't need it: `--from-file` reads JSON from `yt-dlp` or any other source for free. Unofficial, not affiliated with YouTube or Google.

## Install

```bash
pip install git+https://github.com/Codespaceapi/youtube-resource-map
```

Python 3.9 or newer. No other packages are needed. (`pip install "yt-resource-map[apify] @ git+https://github.com/Codespaceapi/youtube-resource-map"` adds the Apify client, only if you want to fetch with the hosted Actor.)

## Try it in 10 seconds (free, no account)

```bash
git clone https://github.com/Codespaceapi/youtube-resource-map
cd youtube-resource-map
python -m yt_resource_map --from-file examples/sample-rows.json --chapters
```

The sample uses made-up videos. See [examples/sample-report.md](examples/sample-report.md) for the full result. A piece of it:

```text
## GitHub repos (2)
- https://github.com/example-org/tiny-search x2: Build a tiny search engine; Vector search in 10 minutes
- https://github.com/example-org/vector-notes: Vector search in 10 minutes

## Shops (1)
- https://amazon.com/dp/B000EXAMPLE?tag=examplech-20 [likely affiliate]: Vector search in 10 minutes

## Likely affiliate links without disclosure words
- Vector search in 10 minutes: 2 link(s), for example https://amazon.com/dp/B000EXAMPLE?tag=...
```

## Use it on real channels

**Free, with yt-dlp** (you need [yt-dlp](https://github.com/yt-dlp/yt-dlp)):

```bash
yt-dlp -J --skip-download "https://www.youtube.com/playlist?list=PLAYLIST_ID" > rows.json
yt-resource-map --from-file rows.json -o resources.md
```

**With the hosted Apify Actor** (no yt-dlp, works from cloud servers, about $0.003 per video; the free Apify plan includes monthly credit):

```bash
export APIFY_TOKEN=...        # or put it in a .env file
yt-resource-map https://www.youtube.com/@SomeChannel --max-videos 30 --since "60 days"
```

It shows the plan and the cost first and asks before it spends. `--max-cost 1` (the default) is a hard limit for the run. Prices can change: check the [Actor page](https://apify.com/codespace/youtube-scraper?utm_source=github&utm_medium=readme&utm_campaign=youtube-resource-map&utm_content=pricing). Hide the one-line note printed after a fetch with `NO_PROMO=1`.

## What you get

| Group | Examples |
|---|---|
| GitHub repos | `github.com/owner/repo`, gists |
| Papers | arXiv, DOI, OpenReview, Semantic Scholar, PubMed |
| Books | Goodreads, Bookshop, Open Library |
| Code, models, notebooks | Hugging Face, Colab, npm, PyPI, Kaggle |
| Docs | `docs.` sites, Read the Docs |
| Newsletters, communities | Substack, Beehiiv, Discord, Telegram |
| Support the creator | Patreon, Ko-fi, Buy Me a Coffee |
| Shops, social, other YouTube links | Amazon, Etsy, X, Instagram, ... |
| Short links | bit.ly, amzn.to, ... (target hidden) |

Also:
- **Clean links.** `utm_*`, `fbclid`, `si` and similar parameters are removed. YouTube `redirect?q=` links are unwrapped. The same link in ten videos is listed once, with all ten videos.
- **New since last run.** The tool keeps a small local file (`resource-map-state.json`). Next time it lists what is new. Use `--no-state` to turn this off.
- **Likely affiliate links.** Known affiliate networks and parameters like `tag=`, `aff=`, `irclickid`. Marked "likely" or "possible".
- **Sponsor lines and promo codes.** Lines with words like sponsor, use code, % off, and the codes themselves.
- **Disclosure hint.** Videos with likely affiliate links and no words like affiliate, sponsored or #ad are listed so you can check them by hand.
- **Creator chapters.** The timestamps the creator wrote (`--chapters`).
- **Output as** Markdown, CSV (`--format csv`) or JSON (`--format json`). `--only github,paper` keeps only some groups.

## Limits (please read)

- **Heuristics.** Affiliate and sponsor detection looks at link patterns and words. It can miss things and can be wrong. It is a hint, not a legal finding.
- **Descriptions only.** A sponsor that is only mentioned in the video, not in the description, is not found. Transcripts are not read.
- **Short links stay short.** The tool does not follow `bit.ly` and similar links, so it can't see where they go. They are listed under "Short links".
- **No emails or contact details.** The tool does not collect them, on purpose.
- **It reads public descriptions.** Respect YouTube's terms and the creators. Don't use the output to spam anyone.
- **Early version (0.1.0).** Tested offline with made-up data and a fake Apify client. If a live run misbehaves, please open an issue with the (cleaned) description text.

## For AI agents

`skills/youtube-resource-map/SKILL.md` is an agent skill. Copy the folder to `~/.claude/skills/` (Claude Code), or point your agent at it, and ask: "map the resources in the last 20 videos of this channel".

## Privacy

The state file is local. Nothing is sent anywhere except the fetch itself (to Apify, only if you use that option).

## Develop

```bash
python -m unittest discover -s tests -v
```

New domains or groups: edit the lists in `yt_resource_map/classify.py` and add a test. Pull requests welcome.

MIT licensed.
