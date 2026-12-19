"""Fill the RECENT section of README.md with the most recently pushed repositories."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER = os.environ.get("GITHUB_USER", "Matekotw")
LIMIT = 5
README = Path(__file__).resolve().parents[2] / "README.md"


def fetch_repos():
    req = urllib.request.Request(
        f"https://api.github.com/users/{USER}/repos?sort=pushed&per_page=100&type=owner",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-updater"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def ago(iso: str) -> str:
    days = (datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))).days
    if days == 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 31:
        return f"{days} days ago"
    n, unit = (days // 30, "month") if days < 365 else (days // 365, "year")
    return f"{n} {unit}{'s' if n != 1 else ''} ago"


def main():
    repos = [
        r for r in fetch_repos()
        if not r["fork"] and not r["private"] and not r["archived"]
        and r["name"].lower() != USER.lower()
        and r["language"]  # skips screenshot-only repos
    ][:LIMIT]

    lines = []
    for r in repos:
        desc = f": {r['description'].strip()}" if r.get("description") else ""
        lines.append(f"- [**{r['name']}**]({r['html_url']}){desc} <sub>`{r['language']}` · {ago(r['pushed_at'])}</sub>")

    text = README.read_text(encoding="utf-8")
    new = re.sub(
        r"(<!-- RECENT:START -->).*?(<!-- RECENT:END -->)",
        lambda m: m.group(1) + "\n" + "\n".join(lines) + "\n" + m.group(2),
        text,
        flags=re.S,
    )
    if new != text:
        README.write_text(new, encoding="utf-8")
        print("README updated")
    else:
        print("No changes")


if __name__ == "__main__":
    main()
