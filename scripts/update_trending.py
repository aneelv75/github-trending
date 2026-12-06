
#!/usr/bin/env python3
"""Fetch GitHub Trending and update README and dashboard JSON."""

import json
import re
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
DOCS = ROOT / "docs"
DATA_FILE = DOCS / "trending.json"

START = "<!-- TRENDING:START -->"
END = "<!-- TRENDING:END -->"

HEADERS = {
    "User-Agent": "Mozilla/5.0 GitHub-Trending-Tracker/1.0",
    "Accept": "text/html",
}

AI_KEYWORDS = [
    "artificial intelligence", "machine learning",
    "deep learning", "llm", "large language model",
    "generative ai", "agent", "agents", "chatbot",
    "openai", "anthropic", "claude", "gemini",
    "ollama", "langchain", "llama", "rag",
    "vector database", "transformer", "neural network",
    "computer vision", "natural language processing",
    "autonomous", "ai-powered", "copilot",
]


def clean(value):
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def element_text(element, default=""):
    """Safely extract text from a BeautifulSoup element."""
    if element is None:
        return default

    if not hasattr(element, "get_text"):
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
        timeout=40,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    rows = soup.select("article.Box-row")

    results = []

    for row in rows:
        heading = row.select_one("h2 a")

        if heading is None:
            continue

        href = clean(heading.get("href"))

        if not href.startswith("/"):
            continue

        repo = href.strip("/")

        description = element_text(
            row.select_one("p"),
            "No description provided.",
        )

        language = element_text(
            row.select_one('[itemprop="programmingLanguage"]'),
            "Not specified",
        )

        stars = "Not shown"
        forks = "Not shown"

        star_link = row.select_one('a[href$="/stargazers"]')
        fork_link = row.select_one('a[href$="/forks"]')

        if star_link is not None:
            stars = element_text(star_link, "Not shown")

        if fork_link is not None:
            forks = element_text(fork_link, "Not shown")

        period_stars = element_text(
            row.select_one("span.d-inline-block.float-sm-right"),
            "",
        )

        results.append({
            "repo": repo,
            "url": "https://github.com" + href,
            "description": description,
            "language": language,
            "stars": stars,
            "forks": forks,
            "period_stars": period_stars,
        })

    if not results:
        raise RuntimeError(
            f"No repositories parsed for {period}. "
            "GitHub may have changed its Trending page layout."
        )

    print(f"Found {len(results)} repositories for {period}.")
    return results


def is_ai_repository(repo):
    searchable = " ".join([
        repo.get("repo", ""),
        repo.get("description", ""),
        repo.get("language", ""),
    ]).lower()

    return any(keyword in searchable for keyword in AI_KEYWORDS)


def section(title, repositories):
    lines = [
        f"### {title}",
        "",
    ]

    for repo in repositories:
        name = repo.get("repo", "Unknown repository")
        url = repo.get("url", "#")
        description = repo.get(
            "description",
            "No description provided.",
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

        line += f"\n  {description}"

        lines.append(line)

    lines.append("")
    return "\n".join(lines)


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    snapshots = {
        "Today": parse_page("daily"),
        "This week": parse_page("weekly"),
        "This month": parse_page("monthly"),
    }

    ai_items = [
        repo
        for repo in snapshots["Today"]
        if is_ai_repository(repo)
    ]

    print(f"AI matches found: {len(ai_items)}")

    content = [
        f"**Last updated:** {now}",
        "",
        section(
            "Trending today - all technologies",
            snapshots["Today"],
        ),
        section(
            "Trending this week - all technologies",
            snapshots["This week"],
        ),
        section(
            "Trending this month - all technologies",
            snapshots["This month"],
        ),
    ]

    if ai_items:
        content.append(
            section(
                "AI, agents & developer tools - today's matches",
                ai_items,
            )
        )

    if not README.exists():
        raise FileNotFoundError(f"README not found: {README}")

    readme = README.read_text(encoding="utf-8")

    if START not in readme or END not in readme:
        raise RuntimeError(
            "README markers are missing. "
            "Check TRENDING:START and TRENDING:END."
        )

    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)

    updated = (
        before
        + START
        + "\n\n"
        + "\n".join(content)
        + "\n"
        + END
        + after
    )

    README.write_text(updated, encoding="utf-8")
    print("README updated successfully.")

    DOCS.mkdir(parents=True, exist_ok=True)

    dashboard_data = {
        "updated_at": now,
        "daily": snapshots["Today"],
        "weekly": snapshots["This week"],
        "monthly": snapshots["This month"],
        "ai": ai_items,
    }

    DATA_FILE.write_text(
        json.dumps(
            dashboard_data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(f"Dashboard JSON updated: {DATA_FILE}")
    print("Dashboard data generated successfully.")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        traceback.print_exc()
        raise SystemExit(1)
