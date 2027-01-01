#!/usr/bin/env python3

import json
import re
import sys
import traceback
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
DOCS = ROOT / "docs"
DATA_DIR = ROOT / "data"

DATA_FILE = DOCS / "trending.json"
HISTORY_FILE = DATA_DIR / "trending_history.json"

START = "<!-- TRENDING:START -->"
END = "<!-- TRENDING:END -->"

HISTORY_DAYS = 30

HEADERS = {
    "User-Agent": "Mozilla/5.0 GitHub-Trending-Tracker/1.0"
}

AI_KEYWORDS = [
    "artificial intelligence",
    "machine learning",
    "deep learning",
    "llm",
    "large language model",
    "generative ai",
    "agent",
    "agents",
    "chatbot",
    "openai",
    "anthropic",
    "claude",
    "gemini",
    "ollama",
    "langchain",
    "llama",
    "rag",
    "vector database",
    "transformer",
    "neural network",
    "computer vision",
    "natural language processing",
    "autonomous",
    "ai-powered",
    "copilot",
]


def clean(value):
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def element_text(element, default=""):
    if element is None:
        return default
    return clean(element.get_text(" ", strip=True)) or default


def parse_page(period):
    url = "https://github.com/trending"

    if period != "daily":
        url += f"?since={quote(period)}"

    print(f"Fetching {period}...", flush=True)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=40
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    rows = soup.select("article.Box-row")

    repositories = []

    for row in rows:
        heading = row.select_one("h2 a")

        if heading is None:
            continue

        href = clean(heading.get("href"))

        if not href.startswith("/"):
            continue

        repo_name = href.strip("/")

        description = element_text(
            row.select_one("p"),
            "No description provided."
        )

        language = element_text(
            row.select_one('[itemprop="programmingLanguage"]'),
            "Not specified"
        )

        star_link = row.select_one('a[href$="/stargazers"]')
        fork_link = row.select_one('a[href$="/forks"]')

        stars = element_text(star_link, "Not shown")
        forks = element_text(fork_link, "Not shown")

        period_stars = element_text(
            row.select_one("span.d-inline-block.float-sm-right"),
            ""
        )

        repositories.append({
            "repo": repo_name,
            "url": "https://github.com" + href,
            "description": description,
            "language": language,
            "stars": stars,
            "forks": forks,
            "period_stars": period_stars
        })

    if not repositories:
        raise RuntimeError(
            f"No repositories found for {period}. "
            "GitHub may have changed its Trending page."
        )

    print(f"Found {len(repositories)} repositories for {period}.")

    return repositories


def is_ai_repository(repo):
    searchable = " ".join([
        repo.get("repo", ""),
        repo.get("description", ""),
        repo.get("language", "")
    ]).lower()

    return any(
        keyword in searchable
        for keyword in AI_KEYWORDS
    )


def repository_ids(repositories):
    return {
        clean(repo.get("repo", "")).strip("/").lower()
        for repo in repositories
        if clean(repo.get("repo", "")).strip("/")
    }


def load_history():
    if not HISTORY_FILE.exists():
        return {}

    try:
        payload = json.loads(
            HISTORY_FILE.read_text(encoding="utf-8")
        )
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(
            f"Unable to read trending history safely: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise RuntimeError("Invalid trending history format.")

    snapshots = payload.get("snapshots", {})

    if not isinstance(snapshots, dict):
        raise RuntimeError("Invalid snapshots data.")

    cleaned = {}

    for snapshot_date, repo_ids in snapshots.items():
        try:
            date.fromisoformat(snapshot_date)
        except (TypeError, ValueError):
            continue

        if isinstance(repo_ids, list):
            cleaned[snapshot_date] = sorted({
                clean(repo_id).lower()
                for repo_id in repo_ids
                if clean(repo_id)
            })

    return cleaned


def update_history(today, repositories):
    snapshots = load_history()

    today_key = today.isoformat()
    yesterday_key = (
        today - timedelta(days=1)
    ).isoformat()

    current_ids = repository_ids(repositories)

    yesterday_ids = set(
        snapshots.get(yesterday_key, [])
    )

    # Do not mark every repository NEW if yesterday's
    # snapshot does not exist.
    if yesterday_ids:
        new_today = sorted(
            current_ids - yesterday_ids
        )
    else:
        new_today = []

    # Replace today's snapshot on workflow reruns.
    snapshots[today_key] = sorted(current_ids)

    cutoff = today - timedelta(days=HISTORY_DAYS - 1)

    snapshots = {
        snapshot_date: repo_ids
        for snapshot_date, repo_ids in snapshots.items()
        if date.fromisoformat(snapshot_date) >= cutoff
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    history_data = {
        "updated_at": datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        ),
        "snapshots": snapshots
    }

    HISTORY_FILE.write_text(
        json.dumps(
            history_data,
            indent=2,
            ensure_ascii=False
        ) + "\n",
        encoding="utf-8"
    )

    if yesterday_ids:
        print(
            f"New repositories compared with yesterday: "
            f"{len(new_today)}"
        )
    else:
        print(
            "Yesterday's snapshot is missing. "
            "NEW badges suppressed for this run."
        )

    return new_today


def section(title, repositories):
    lines = [
        f"### {title}",
        ""
    ]

    for repo in repositories:
        name = repo.get("repo", "Unknown")
        url = repo.get("url", "#")
        description = repo.get(
            "description",
            "No description provided."
        )
        language = repo.get("language", "Not specified")
        stars = repo.get("stars", "Not shown")
        period_stars = repo.get("period_stars", "")

        line = (
            f"- **[{name}]({url})** "
            f"({language}) | Stars: {stars}"
        )

        if period_stars:
            line += f" | {period_stars}"

        lines.append(line)
        lines.append(f"  {description}")

    lines.append("")

    return "\n".join(lines)


def main():
    now_dt = datetime.now(timezone.utc)
    today = now_dt.date()

    updated_at = now_dt.strftime("%Y-%m-%d %H:%M UTC")

    daily = parse_page("daily")
    weekly = parse_page("weekly")
    monthly = parse_page("monthly")

    ai_repositories = [
        repo for repo in daily
        if is_ai_repository(repo)
    ]

    new_today = update_history(today, daily)

    content = [
        f"**Last updated:** {updated_at}",
        "",
        section(
            "Trending today - all technologies",
            daily
        ),
        section(
            "Trending this week - all technologies",
            weekly
        ),
        section(
            "Trending this month - all technologies",
            monthly
        )
    ]

    if ai_repositories:
        content.append(
            section(
                "AI, agents & developer tools - today's matches",
                ai_repositories
            )
        )

    if not README.exists():
        raise FileNotFoundError(
            f"README not found: {README}"
        )

    readme = README.read_text(encoding="utf-8")

    if START not in readme or END not in readme:
        raise RuntimeError(
            "README markers are missing. "
            "Check TRENDING:START and TRENDING:END."
        )

    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)

    updated_readme = (
        before
        + START
        + "\n\n"
        + "\n".join(content)
        + "\n"
        + END
        + after
    )

    DOCS.mkdir(parents=True, exist_ok=True)

    dashboard_data = {
        "updated_at": updated_at,
        "daily": daily,
        "weekly": weekly,
        "monthly": monthly,
        "ai": ai_repositories,
        "new_today": new_today
    }

    DATA_FILE.write_text(
        json.dumps(
            dashboard_data,
            indent=2,
            ensure_ascii=False
        ) + "\n",
        encoding="utf-8"
    )

    README.write_text(
        updated_readme,
        encoding="utf-8"
    )

    print("README updated successfully.")
    print(f"Dashboard updated: {DATA_FILE}")
    print(f"History updated: {HISTORY_FILE}")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        traceback.print_exc()
        raise SystemExit(1)
