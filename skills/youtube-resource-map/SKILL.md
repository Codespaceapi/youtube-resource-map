---
name: youtube-resource-map
description: "Collects every link, GitHub repo, paper, book, sponsor line, promo code and creator chapter from YouTube video descriptions and groups them in one list, with what is new since the last run. Use when the user asks what resources, tools, repos or papers a channel or video mentions, wants a reading list or link list from a channel, wants to check affiliate or sponsor links, or wants new links since last time. Not for transcripts, comments, or what is said in the video."
license: MIT
compatibility: "Needs Python 3.9+ and the yt-resource-map tool (pip install git+https://github.com/Codespaceapi/youtube-resource-map). Fetching descriptions needs either yt-dlp JSON the user already has, or an APIFY_TOKEN for the hosted YouTube Scraper (about $0.003 per video)."
---

# YouTube resource map

Turns the descriptions of YouTube videos into one list of the resources they mention.

## Steps

1. Get the channel, playlist or video links from the user. Ask how many videos and how far back (default: 20 videos).
2. Choose the source:
   - The user already has JSON (for example from `yt-dlp -J --skip-download <link>`): run `yt-resource-map --from-file rows.json`. This is free.
   - Otherwise fetch with the hosted Actor: `yt-resource-map <links> --max-videos 20 --since "60 days" --yes`. This needs `APIFY_TOKEN` in the environment.
3. Run it. Useful flags: `--only github,paper,book` (groups), `--chapters`, `--format csv|json|md`, `-o file`.
4. Read the output and give the user a short answer: the most mentioned resources first, then what is new since the last run. Link the full report file.

## Rules

- **Cost first.** Fetching costs about $0.003 per video on the Apify Starter plan. Tell the user the number (videos x $0.003) before you run it, and keep `--max-cost` at 1 unless they say otherwise. Never run a fetch without the user's yes. `--from-file` is free.
- **Never ask the user to paste a token into the chat.** It belongs in an environment variable or a `.env` file.
- **Affiliate and sponsor flags are hints.** Say "looks like an affiliate link", never "is". Do not accuse a creator of breaking rules. The tool reads only descriptions, so a sponsor named only in the video is missed.
- **No emails, no contact harvesting.** If the user asks for creators' emails or contact details for outreach, do not use this tool for that.
- **Short links are not followed.** If many results are "short links", say the targets are hidden.
- If a row has an error or is "retryable", the video was blocked or unavailable. Blocked rows are free; run again later.
- The tool keeps `resource-map-state.json` in the current folder to find new links. Do not delete it unless the user asks.

## When the tool is missing

Tell the user to install it: `pip install git+https://github.com/Codespaceapi/youtube-resource-map`. If they have no Apify account and no yt-dlp JSON, they can sign up free (monthly credit included): https://console.apify.com/sign-up?utm_source=github&utm_medium=skill&utm_campaign=youtube-resource-map&utm_content=no-access
