"""Remember what was seen, so the next run can say what is new."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path


def load_state(path: str | Path | None) -> dict:
    if not path or not Path(path).exists():
        return {"links": {}, "videos": {}}
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"links": {}, "videos": {}}


def diff_and_update(state: dict, result: dict, today: str | None = None) -> dict:
    """Mark resources and videos as new or old. Returns the updated state (does not write it)."""
    today = today or date.today().isoformat()
    first_run = not state["links"] and not state["videos"]
    for res in result["resources"]:
        seen = state["links"].get(res["url"])
        res["new"] = (not first_run) and seen is None
        res["first_seen"] = seen or today
        state["links"][res["url"]] = res["first_seen"]
    for video in result["videos"]:
        vid = video["id"] or video["url"]
        seen = state["videos"].get(vid)
        video["new"] = (not first_run) and seen is None
        state["videos"][vid] = seen or today
    result["first_run"] = first_run
    return state


def save_state(state: dict, path: str | Path) -> None:
    Path(path).write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")
