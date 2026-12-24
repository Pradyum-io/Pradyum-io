from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = "Pradyum-io"
README = Path(__file__).resolve().parent.parent / "README.md"
START = "<!-- RECENT_ACTIVITY:START -->"
END = "<!-- RECENT_ACTIVITY:END -->"
MAX_ITEMS = 5


def fetch_events() -> list[dict]:
    url = f"https://api.github.com/users/{USERNAME}/events/public?per_page=30"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-bot",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def format_event(ev: dict) -> str | None:
    repo_full = ev.get("repo", {}).get("name", "")
    repo = repo_full.split("/")[-1]
    if not repo or repo.lower() == "bija":
        return None

    date = (ev.get("created_at") or "")[:10]
    ev_type = ev.get("type", "")
    payload = ev.get("payload") or {}
    link = f"[`{repo}`](https://github.com/{repo_full})"

    if ev_type == "PushEvent":
        commits = payload.get("commits") or []
        msg = (commits[-1].get("message") if commits else "") or ""
        first_line = msg.splitlines()[0].strip() if msg else ""
        if first_line.startswith("chore(profile):"):
            return None
        if first_line:
            short = first_line[:72] + ("…" if len(first_line) > 72 else "")
            return f"- `{date}` · pushed to {link} — _{short}_"
        return f"- `{date}` · pushed updates to {link}"

    if ev_type == "CreateEvent" and payload.get("ref_type") == "repository":
        return f"- `{date}` · launched {link}"

    if ev_type == "ReleaseEvent":
        tag = (payload.get("release") or {}).get("tag_name", "")
        return f"- `{date}` · released `{tag}` on {link}"

    if ev_type == "PullRequestEvent" and payload.get("action") in ("opened", "closed"):
        pr = payload.get("pull_request") or {}
        action = "merged" if pr.get("merged") else payload.get("action")
        title = (pr.get("title") or "").strip()[:64]
        return f"- `{date}` · {action} pr in {link} — _{title}_"

    return None


def main() -> None:
    events = fetch_events()
    lines: list[str] = []
    seen: set[str] = set()

    for ev in events:
        line = format_event(ev)
        if not line or line in seen:
            continue
        seen.add(line)
        lines.append(line)
        if len(lines) >= MAX_ITEMS:
            break

    if not lines:
        lines = ["- `quietly shipping in private repos`"]

    block = f"{START}\n" + "\n".join(lines) + f"\n{END}"
    text = README.read_text(encoding="utf-8")
    updated = re.sub(
        f"{re.escape(START)}.*?{re.escape(END)}",
        block,
        text,
        flags=re.DOTALL,
    )
    if updated != text:
        README.write_text(updated, encoding="utf-8")
        print(f"Updated README with {len(lines)} activity items.")
    else:
        print("No changes to README.")


if __name__ == "__main__":
    main()
