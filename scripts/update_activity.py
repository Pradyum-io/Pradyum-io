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


def api_get(path: str) -> object:
    url = f"https://api.github.com{path}"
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


def collect_recent_commits() -> list[tuple[str, str]]:
    repos = api_get(f"/users/{USERNAME}/repos?type=owner&sort=pushed&per_page=12")
    assert isinstance(repos, list)
    items: list[tuple[str, str]] = []

    for repo in repos:
        if repo.get("private") or repo.get("archived"):
            continue
        name = repo.get("name", "")
        if not name or name.lower() == "bija":
            continue
        full_name = repo["full_name"]

        try:
            commits = api_get(f"/repos/{full_name}/commits?per_page=5")
        except Exception:
            continue
        if not isinstance(commits, list):
            continue

        for c in commits:
            commit_obj = c.get("commit") or {}
            raw_msg = (commit_obj.get("message") or "").splitlines()[0].strip()
            if not raw_msg or raw_msg.startswith("chore(profile):"):
                continue
            ts = (
                (commit_obj.get("author") or {}).get("date")
                or (commit_obj.get("committer") or {}).get("date")
                or ""
            )
            date = ts[:10]
            short = raw_msg[:72] + ("…" if len(raw_msg) > 72 else "")
            url = c.get("html_url") or f"https://github.com/{full_name}"
            line = f"- `{date}` · [`{name}`](https://github.com/{full_name}) — [_{short}_]({url})"
            items.append((ts, line))
            break  # 1 freshest non-bot commit per public repo for clean variety

    items.sort(key=lambda pair: pair[0], reverse=True)
    return items[:MAX_ITEMS]


def main() -> None:
    items = collect_recent_commits()
    lines = [line for _, line in items] or ["- `quietly shipping in private repos`"]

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
        print(f"Updated README with {len(lines)} shipping items.")
    else:
        print("No changes to README.")


if __name__ == "__main__":
    main()
