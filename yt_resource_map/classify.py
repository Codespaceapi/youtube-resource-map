"""Sort links into groups and flag likely affiliate links. All rules are simple and visible.

These are heuristics. They can be wrong. Affiliate flags mean "looks like", not "is".
"""
from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlsplit

from .links import domain

GITHUB_REPO = re.compile(r"^/[^/]+/[^/]+")
SOCIAL = {"twitter.com", "x.com", "instagram.com", "tiktok.com", "linkedin.com", "facebook.com", "threads.net", "bsky.app", "mastodon.social", "reddit.com", "twitch.tv", "snapchat.com", "pinterest.com"}
PAPER = {"arxiv.org", "doi.org", "openreview.net", "semanticscholar.org", "aclanthology.org", "biorxiv.org", "medrxiv.org", "papers.nips.cc", "proceedings.mlr.press", "dl.acm.org", "ieeexplore.ieee.org", "nature.com", "science.org", "sciencedirect.com", "pubmed.ncbi.nlm.nih.gov", "scholar.google.com", "researchgate.net", "ssrn.com"}
BOOK = {"goodreads.com", "bookshop.org", "openlibrary.org", "books.google.com", "audible.com", "mitpress.mit.edu", "oreilly.com", "manning.com", "nostarch.com"}
CODE = {"gitlab.com", "bitbucket.org", "huggingface.co", "colab.research.google.com", "replit.com", "codepen.io", "codesandbox.io", "npmjs.com", "pypi.org", "crates.io", "kaggle.com", "stackblitz.com", "jsfiddle.net", "observablehq.com"}
SUPPORT = {"patreon.com", "ko-fi.com", "buymeacoffee.com", "paypal.me", "paypal.com", "liberapay.com", "github.com/sponsors"}
COMMUNITY = {"discord.gg", "discord.com", "slack.com", "t.me", "telegram.me", "whatsapp.com", "meetup.com", "circle.so", "skool.com"}
NEWSLETTER = {"substack.com", "beehiiv.com", "convertkit.com", "kit.com", "mailchi.mp", "ghost.io", "buttondown.email", "flodesk.com", "medium.com"}
SHOP = {"amazon.com", "amazon.co.uk", "amazon.de", "amazon.nl", "amazon.fr", "amazon.ca", "amazon.es", "amazon.it", "amazon.in", "amazon.co.jp", "ebay.com", "etsy.com", "gumroad.com", "bhphotovideo.com", "aliexpress.com", "walmart.com", "bestbuy.com", "newegg.com", "shopify.com", "teespring.com", "spring.com"}
SHORTENERS = {"bit.ly", "t.co", "amzn.to", "amzn.com", "a.co", "tinyurl.com", "buff.ly", "lnkd.in", "rebrand.ly", "geni.us", "ow.ly", "goo.gl", "is.gd", "cutt.ly", "shorturl.at", "tiny.cc", "rb.gy", "linktr.ee", "lnk.to", "link.tree", "bio.link", "beacons.ai", "carrd.co", "stan.store"}
YOUTUBE = {"youtube.com", "youtu.be", "m.youtube.com", "music.youtube.com"}

AFFILIATE_DOMAINS = {"amzn.to", "geni.us", "shareasale.com", "impact.com", "sjv.io", "linksynergy.com", "awin1.com", "pxf.io", "ojrq.net", "go.skimresearch.com", "shop-links.co", "tidd.ly", "howl.link", "prf.hn", "dpbolvw.net", "jdoqocy.com", "anrdoezrs.net", "kqzyfj.com", "tkqlhce.com", "partnerstack.com", "rstyle.me", "shopmy.us", "ltk.app", "liketk.it", "mavely.app", "go.magik.ly"}
STRONG_PARAMS = {"tag", "aff", "affid", "aff_id", "affiliate", "affiliate_id", "aid", "a_aid", "irclickid", "clickid", "ranmid", "linkcode", "ascsubtag", "maas", "refcode", "referral", "referrer", "partner", "partner_id", "via", "fpr", "ref_id", "afftrack", "cjevent", "awc", "tduid"}
WEAK_PARAMS = {"ref", "r", "rid", "sid", "subid", "campaign"}


def _matches(host: str, names: set[str]) -> bool:
    return any(host == n or host.endswith("." + n) for n in names)


def affiliate_level(url: str) -> tuple[str, str]:
    """Return (level, reason). level is 'likely', 'possible' or ''."""
    parts = urlsplit(url)
    host = domain(url)
    params = {k.lower(): v for k, v in parse_qsl(parts.query, keep_blank_values=True)}
    if _matches(host, AFFILIATE_DOMAINS):
        return "likely", f"affiliate network or link service: {host}"
    for key in params:
        if key in STRONG_PARAMS:
            return "likely", f"parameter '{key}'"
    medium = params.get("utm_medium", "").lower()
    if "affiliate" in medium or "partner" in medium:
        return "likely", "utm_medium says affiliate or partner"
    for key in params:
        if key in WEAK_PARAMS:
            return "possible", f"parameter '{key}'"
    if _matches(host, SHORTENERS) and host not in {"linktr.ee", "t.co", "lnkd.in", "bio.link", "beacons.ai", "carrd.co", "stan.store", "link.tree", "lnk.to"}:
        return "possible", f"short link ({host}) hides the target"
    return "", ""


def categorize(url: str) -> str:
    parts = urlsplit(url)
    host = domain(url)
    path = parts.path
    if host == "github.com":
        if path.startswith("/sponsors"):
            return "support"
        return "github" if GITHUB_REPO.match(path) else "social"
    if host == "gist.github.com" or host.endswith(".github.io"):
        return "github" if host == "gist.github.com" else "docs"
    if _matches(host, YOUTUBE):
        return "youtube"
    if _matches(host, PAPER):
        return "paper"
    if _matches(host, BOOK):
        return "book"
    if _matches(host, CODE):
        return "code"
    if _matches(host, SUPPORT):
        return "support"
    if _matches(host, COMMUNITY):
        return "community"
    if _matches(host, NEWSLETTER):
        return "newsletter"
    if _matches(host, SOCIAL):
        return "social"
    if _matches(host, SHOP):
        return "shop"
    if _matches(host, SHORTENERS):
        return "short link"
    if host.startswith(("docs.", "developer.", "developers.", "wiki.")) or "/docs" in path or "readthedocs" in host:
        return "docs"
    return "website"


def classify(url: str) -> dict:
    level, reason = affiliate_level(url)
    return {"category": categorize(url), "affiliate": level, "affiliate_reason": reason}


# ---------- sponsor lines, promo codes, disclosure ----------

SPONSOR_WORDS = re.compile(
    r"sponsor|brought to you by|paid promotion|paid partnership|in partnership with|#ad\b|#sponsored|\bpromo(?:tion)?\b|use code|with code|discount code|coupon|\d{1,2}\s?% off|free trial|affiliate",
    re.IGNORECASE,
)
DISCLOSURE_WORDS = re.compile(r"#ad\b|#sponsored|sponsor(?:ed|ing|ship)|paid promotion|paid partnership|affiliate|commission|i earn|we earn|this video is an ad|includes paid", re.IGNORECASE)
CODE_RE = re.compile(r"(?:use|with|enter|apply|promo|coupon|discount)?\s*(?:promo\s*)?(?:code|coupon)\s*[:=\"“']*\s*([A-Z][A-Z0-9_-]{2,19})\b", re.IGNORECASE)


URL_IN_TEXT = re.compile(r"https?://\S+")


def sponsor_info(text: str) -> dict:
    """Look at the words around the links, not inside them (a link can contain 'affiliate')."""
    text = URL_IN_TEXT.sub(" ", text or "")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    sponsor_lines = [ln[:240] for ln in lines if SPONSOR_WORDS.search(ln)]
    codes = []
    for ln in lines:
        for m in CODE_RE.finditer(ln):
            code = m.group(1)
            # a real code is usually written in capitals; skip normal words like "code" or "for"
            if code.upper() == code and code.lower() not in {"code", "the", "for", "and", "you"} and code not in codes:
                codes.append(code)
    return {
        "sponsor_lines": sponsor_lines[:6],
        "promo_codes": codes[:6],
        "disclosure": bool(DISCLOSURE_WORDS.search(text)),
    }
