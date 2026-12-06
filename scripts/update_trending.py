
#!/usr/bin/env python3
"""Fetch GitHub Trending and update README plus dashboard data."""

from __future__ import annotations

import json
import re
import sys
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
    "User-Agent": "github-trending-readme-bot/1.0 (public repository tracker)",
    "Accept": "text/html",
}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def parse_page(period: str) -> list[dict]:
    url = "https://github.com/trending"

    if period != "daily":
        url += f"?since={quote(period)}"

    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    rows = soup.select("article.Box-row")
    results = []

    for row in rows:
        heading = row.select_one("h2 a")

        if not heading:
            continue

        repo = clean(heading.get_text(" ", strip=True)).replace(" ", "")
        href = heading.get("href", "").strip()

        if not href.startswith("/"):
            continue

        description_node = row.select_one("p")
        description = clean(
            description_node.get_text(" ", strip=True)
            if description_node else ""
        )

        language_node = row.select_one(
            '[itemprop="programmingLanguage"]'
        )

        language = (
            clean(language_node.get_text(" ", strip=True))
            if language_node else "Not specified"
        )

        numbers = []

        for link in row.select(
            'a[href$="/stargazers"], a[href$="/forks"]'
        ):
            numbers.append(clean(link.get_text(" ", strip=True)))

        stars = numbers[0] if numbers else "Not shown"
        forks = numbers[1] if len(numbers) > 1 else "Not shown"

        today_node = row.select_one(
            "span.d-inline-block.float-sm-right"
        )

        stars_period = (
            clean(today_node.get_text(" ", strip=True))
            if today_node else ""
        )

        results.append({
            "repo": repo,
            "url": "https://github.com" + href,
            "description": description or "No description provided.",
            "language": language,
            "stars": stars,
            "forks": forks,
            "period_stars": stars_period,
        })

    if not results:
        raise RuntimeError(
            f"No repositories parsed from GitHub Trending ({period}). "
            "GitHub's page layout may have changed."
        )

    return results


def section(title: str, repos: list[dict]) -> str:
    lines = [
        f"### {title}",
        "",
        "| Repository | Description | Language | Stars | Forks |",
        "|---|---|---:|---:|---:|",
    ]

    for item in repos:
        desc = item["description"].replace("|", r"\|")

        lines.append(
            f'| [{item["repo"]}]({item["url"]}) | {desc} | '
            f'{item["language"]} | {item["stars"]} | {item["forks"]} |'
        )

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    snapshots = {}

    periods = (
        ("daily", "Today"),
        ("weekly", "This week"),
        ("monthly", "This month"),
    )

    for period, label in periods:
        print(f"Fetching {label}...")
        snapshots[label] = parse_page(period)
        print(f"Found {len(snapshots[label])} repositories.")

    keywords = re.compile(
        r"\b(ai|llm|agent|machine learning|deep learning|generative|model|"
        r"copilot|claude|gemini|ollama|automation|developer tool|mcp|"
        r"vector|rag|inference|neural)\b",
        re.I,
    )

    ai_items = [
        item for item in snapshots["Today"]
        if keywords.search(item["repo"] + " " + item["description"])
    ]

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Update README.
    content = [
        f"**Last refreshed:** {now}",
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

    readme = README.read_text(encoding="utf-8")

    if START not in readme or END not in readme:
        raise RuntimeError(
            "README markers are missing. Restore TRENDING:START "
            "and TRENDING:END."
        )

    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)

    updated = (
        before + START + "\n\n"
        + "\n".join(content)
        + "\n" + END + after
    )

    README.write_text(updated, encoding="utf-8")
    print(f"Updated {README}")

    # Generate GitHub Pages dashboard data.
    dashboard_data = {
        "updated_at": now,
        "daily": snapshots["Today"],
        "weekly": snapshots["This week"],
        "monthly": snapshots["This month"],
        "ai": ai_items,
    }

    DOCS.mkdir(parents=True, exist_ok=True)

    DATA_FILE.write_text(
        json.dumps(dashboard_data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Updated dashboard data: {DATA_FILE}")
    print(f"AI and developer tool matches: {len(ai_items)}")
    print("Dashboard data generated successfully.")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
