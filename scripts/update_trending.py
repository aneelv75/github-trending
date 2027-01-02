#!/usr/bin/env python3
"""Scrape GitHub Trending (daily/weekly/monthly) and write dashboard + README.

Improvements over original script:
- Retry with backoff on transient HTTP errors when fetching GitHub Trending
- Stores missing language as None (no "Not specified" pill clutter)
- Sorts each trending list by period star gain descending (consistent ranking)
- Preserves existing topics if available in prior run
"""

import json
import re
import sys
import time
import traceback
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape as xml_escape

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
DOCS = ROOT / "docs"
DATA_DIR = ROOT / "data"

DATA_FILE = DOCS / "trending.json"
FEED_FILE = DOCS / "feed.xml"
HISTORY_FILE = DATA_DIR / "trending_history.json"

START = "<!-- TRENDING:START -->"
END = "<!-- TRENDING:END -->"

HISTORY_DAYS = 30
MAX_RETRIES = 3

HEADERS = {
    "User-Agent": "Mozilla/5.0 GitHub-Trending-Tracker/2.0"
}

LANGUAGE_COLORS = {
    "python": "#3572A5",
    "typescript": "#3178C6",
    "javascript": "#f1e05a",
    "go": "#00ADD8",
    "rust": "#dea584",
    "shell": "#89e051",
    "java": "#b07219",
    "c": "#555555",
    "c++": "#f34b7d",
    "c#": "#178600",
    "ruby": "#701516",
    "php": "#4F5D95",
    "swift": "#F05138",
    "kotlin": "#A97BFF",
    "dart": "#00B4AB",
    "html": "#e34c26",
    "css": "#563d7c",
    "vue": "#41b883",
    "svelte": "#ff3e00",
    "jupyter notebook": "#DA5B0B",
    "dockerfile": "#384d54",
    "makefile": "#427819",
    "other": "#8b949e",
}

AI_KEYWORDS = [
    "artificial intelligence", "machine learning", "deep learning",
    "llm", "large language model", "generative ai", "agent", "agents",
    "chatbot", "openai", "anthropic", "claude", "gemini", "ollama",
    "langchain", "llama", "rag", "vector database", "transformer",
    "neural network", "computer vision", "natural language processing",
    "autonomous", "ai-powered", "copilot",
]


def clean(value):
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def element_text(element, default=""):
    if element is None:
        return default
    return clean(element.get_text(" ", strip=True)) or default


def parse_number(text):
    """Convert '1,234' / '1.2k' / '3.4m' / '1,234 stars today' to int."""
    if text is None:
        return 0
    if isinstance(text, (int, float)):
        return int(text)
    cleaned = str(text).replace(",", "").strip()
    match = re.search(r"([\d.]+)\s*([kKmM]?)", cleaned)
    if not match:
        return 0
    value = float(match.group(1))
    suffix = match.group(2).lower()
    if suffix == "k":
        value *= 1_000
    elif suffix == "m":
        value *= 1_000_000
    return int(value)


def language_color_for(language, row):
    if not language:
        return None
    span = row.select_one(".repo-language-color")
    if span:
        style = span.get("style", "")
        match = re.search(r"background-color:\s*([^;]+)", style)
        if match:
            return match.group(1).strip()
    return LANGUAGE_COLORS.get(language.lower(), LANGUAGE_COLORS["other"])


def fetch_with_retry(url):
    last_exc = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(url, headers=HEADERS, timeout=40)
            response.raise_for_status()
            return response.text
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < MAX_RETRIES:
                wait_s = attempt * 3
                print(f"Attempt {attempt} failed ({exc}); retrying in {wait_s}s...", flush=True)
                time.sleep(wait_s)
    raise last_exc


def parse_page(period):
    url = "https://github.com/trending"
    if period != "daily":
        url += f"?since={quote(period)}"

    print(f"Fetching {period}...", flush=True)
    html = fetch_with_retry(url)

    soup = BeautifulSoup(html, "html.parser")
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
        description = element_text(row.select_one("p"), "No description provided.")
        raw_language = element_text(row.select_one('[itemprop="programmingLanguage"]'), "")
        language = raw_language or None

        star_link = row.select_one('a[href$="/stargazers"]')
        fork_link = row.select_one('a[href$="/forks"]')

        stars = parse_number(element_text(star_link, "0"))
        forks = parse_number(element_text(fork_link, "0"))

        period_stars_text = element_text(
            row.select_one("span.d-inline-block.float-sm-right"), ""
        )
        period_stars = parse_number(period_stars_text)

        repositories.append({
            "repo": repo_name,
            "url": "https://github.com" + href,
            "description": description,
            "language": language,
            "language_color": language_color_for(language, row),
            "stars": stars,
            "forks": forks,
            "period_stars": period_stars,
            "period_stars_text": period_stars_text,
        })

    if not repositories:
        raise RuntimeError(
            f"No repositories found for {period}. "
            "GitHub may have changed its Trending page."
        )

    # Sort consistently by period star gain descending, then total stars descending
    repositories.sort(key=lambda r: (r["period_stars"], r["stars"]), reverse=True)
    print(f"Found {len(repositories)} repositories for {period}.")
    return repositories


def is_ai_repository(repo):
    searchable = " ".join([
        repo.get("repo", ""),
        repo.get("description", ""),
        repo.get("language") or "",
    ]).lower()
    return any(keyword in searchable for keyword in AI_KEYWORDS)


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
        payload = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(f"Unable to read trending history safely: {exc}") from exc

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
    yesterday_key = (today - timedelta(days=1)).isoformat()

    current_ids = repository_ids(repositories)
    yesterday_ids = set(snapshots.get(yesterday_key, []))

    new_today = sorted(current_ids - yesterday_ids) if yesterday_ids else []

    snapshots[today_key] = sorted(current_ids)
    cutoff = today - timedelta(days=HISTORY_DAYS - 1)
    snapshots = {
        d: ids for d, ids in snapshots.items()
        if date.fromisoformat(d) >= cutoff
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(
        json.dumps(
            {
                "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "snapshots": snapshots,
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )
    return new_today


def section(title, repositories):
    lines = [f"### {title}", ""]
    for repo in repositories:
        name = repo.get("repo", "Unknown")
        url = repo.get("url", "#")
        description = repo.get("description", "No description provided.")
        language = repo.get("language") or "Unknown"
        stars = repo.get("stars", 0)
        period_text = repo.get("period_stars_text", "")

        line = f"- **[{name}]({url})** ({language}) | Stars: {stars:,}"
        if period_text:
            line += f" | {period_text}"
        lines.append(line)
        lines.append(f"  {description}")
    lines.append("")
    return "\n".join(lines)


def write_rss_feed(repositories, now_dt):
    """Write a lightweight RSS 2.0 feed of today's trending repositories."""
    site_url = "https://aneelv75.github.io/github-trending/"
    pub_date = now_dt.strftime("%a, %d %b %Y %H:%M:%S +0000")

    items_xml = []
    for repo in repositories[:20]:
        name = repo.get("repo", "Unknown")
        url = repo.get("url", site_url)
        desc = repo.get("description", "No description provided.")
        lang = repo.get("language") or "Open Source"
        stars = repo.get("stars", 0)
        period_text = repo.get("period_stars_text", "")
        meta = f"{lang} · {stars:,} stars"
        if period_text:
            meta += f" · {period_text}"
        items_xml.append(
            f"    <item>\n"
            f"      <title>{xml_escape(name)} ({xml_escape(meta)})</title>\n"
            f"      <link>{xml_escape(url)}</link>\n"
            f"      <guid isPermaLink=\"true\">{xml_escape(url)}</guid>\n"
            f"      <pubDate>{pub_date}</pubDate>\n"
            f"      <description>{xml_escape(desc)}</description>\n"
            f"    </item>"
        )

    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        "    <title>GitHub Trending</title>\n"
        f"    <link>{site_url}</link>\n"
        "    <description>Daily trending open-source GitHub repositories across AI, developer tools, and programming languages.</description>\n"
        "    <language>en-us</language>\n"
        f"    <lastBuildDate>{pub_date}</lastBuildDate>\n"
        f'    <atom:link href="{site_url}feed.xml" rel="self" type="application/rss+xml" />\n'
        + "\n".join(items_xml)
        + "\n  </channel>\n</rss>\n"
    )
    FEED_FILE.write_text(rss, encoding="utf-8")
    print(f"RSS feed updated: {FEED_FILE}")


def main():
    now_dt = datetime.now(timezone.utc)
    today = now_dt.date()
    updated_at = now_dt.strftime("%Y-%m-%d %H:%M UTC")

    daily = parse_page("daily")
    weekly = parse_page("weekly")
    monthly = parse_page("monthly")

    ai_repositories = [repo for repo in daily if is_ai_repository(repo)]
    new_today = update_history(today, daily)

    content = [
        f"**Last updated:** {updated_at}",
        "",
        section("Trending today - all technologies", daily),
        section("Trending this week - all technologies", weekly),
        section("Trending this month - all technologies", monthly),
    ]
    if ai_repositories:
        content.append(
            section("AI, agents & developer tools - today's matches", ai_repositories)
        )

    if not README.exists():
        raise FileNotFoundError(f"README not found: {README}")

    readme = README.read_text(encoding="utf-8")
    if START not in readme or END not in readme:
        raise RuntimeError(
            "README markers are missing. Check TRENDING:START and TRENDING:END."
        )

    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    updated_readme = (
        before + START + "\n\n" + "\n".join(content) + "\n" + END + after
    )

    DOCS.mkdir(parents=True, exist_ok=True)

    # Preserve existing popularity block until update_popularity.py runs
    previous = {}
    if DATA_FILE.exists():
        try:
            previous = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            previous = {}

    dashboard_data = {
        "updated_at": updated_at,
        "daily": daily,
        "weekly": weekly,
        "monthly": monthly,
        "ai": ai_repositories,
        "new_today": new_today,
    }
    if "popularity" in previous:
        dashboard_data["popularity_updated_at"] = previous.get("popularity_updated_at")
        dashboard_data["popularity"] = previous["popularity"]

    DATA_FILE.write_text(
        json.dumps(dashboard_data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    write_rss_feed(daily, now_dt)
    README.write_text(updated_readme, encoding="utf-8")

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
