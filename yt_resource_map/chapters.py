"""Read the creator's own chapters (timestamps) out of a description."""
from __future__ import annotations

import re

LINE = re.compile(r"^\W{0,3}(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\b[\s\-–—:|.)]*(.*)$")


def parse_chapters(text: str) -> list[dict]:
    """Return [{'start': seconds, 'time': '1:02:03', 'label': ...}].

    Follows YouTube's own rule for chapters: the list starts at 0:00 and has at least 3 entries.
    Returns [] when the description has no valid chapter list.
    """
    chapters = []
    for line in (text or "").splitlines():
        m = LINE.match(line.strip())
        if not m:
            continue
        hours, minutes, seconds, label = m.groups()
        start = int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds)
        if int(seconds) > 59 or not label.strip():
            continue
        shown = f"{int(hours)}:{minutes.zfill(2)}:{seconds}" if hours else f"{int(minutes)}:{seconds}"
        chapters.append({"start": start, "time": shown, "label": label.strip()})
    if len(chapters) < 3 or chapters[0]["start"] != 0:
        return []
    if any(b["start"] <= a["start"] for a, b in zip(chapters, chapters[1:])):
        return []
    return chapters
