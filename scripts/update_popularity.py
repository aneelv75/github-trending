#!/usr/bin/env python3
"""Collect GitHub repository popularity, topics, and historical growth data.

Reads docs/trending.json (written by update_trending.py), fetches repository
metadata from the GitHub API (zero extra requests for topics/license), merges
a `popularity` block back into docs/trending.json, and enriches matching items
across daily/weekly/monthly/ai with live GitHub `topics`.
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
HISTORY_FILE = DATA_DIR / "popularity_history.json"
DASHBOARD_FILE = ROOT / "docs" / "trending.json"

API = "https://api.github.com"
MAX_HISTORY_DAYS = 30


def get_token():
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    try:
        return subprocess.check_output(
            ["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        raise RuntimeError(
            "GitHub token unavailable. Authenticate with GitHub CLI "
            "or set GITHUB_TOKEN."
        )


def load_json(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def collect_repositories(data):
    """Return sorted unique 'owner/repo' names from all trending sections."""
    repositories = set()
    for period in ("daily", "weekly", "monthly", "ai"):
        for item in data.get(period, []):
            name = item.get("repo") or item.get("name", "")
            if name and "/" in name:
                repositories.add(name)
    return sorted(repositories)


def fetch_repository(session, name):
    response = session.get(f"{API}/repos/{name}", timeout=30)
    if response.status_code == 404:
        print(f"Skipping unavailable repository: {name}")
        return None
    response.raise_for_status()
    item = response.json()

    license_info = item.get("license") or {}
    return {
        "repo": item["full_name"],
        "url": item["html_url"],
        "description": item.get("description") or "",
        "language": item.get("language") or None,
        "stars": item["stargazers_count"],
        "forks": item["forks_count"],
        "open_issues": item.get("open_issues_count", 0),
        "license": license_info.get("spdx_id") or None,
        "topics": item.get("topics") or [],
        "created_at": item["created_at"],
        "pushed_at": item["pushed_at"],
    }


def enrich_trending_sections(dashboard, current_by_lower):
    """Propagate live topics (and exact API star counts when available) to trending lists."""
    for period in ("daily", "weekly", "monthly", "ai"):
        for item in dashboard.get(period, []):
            key = (item.get("repo") or item.get("name") or "").strip().lower()
            meta = current_by_lower.get(key)
            if not meta:
                continue
            if meta.get("topics"):
                item["topics"] = meta["topics"]
            if meta.get("license") and not item.get("license"):
                item["license"] = meta["license"]
            # Keep star/fork counts consistent across all tabs
            item["stars"] = meta["stars"]
            item["forks"] = meta["forks"]


def main():
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()

    dashboard = load_json(DASHBOARD_FILE, {})
    history = load_json(HISTORY_FILE, {"snapshots": {}})

    names = collect_repositories(dashboard)
    if not names:
        raise RuntimeError(
            "No repositories found in trending.json. "
            "Run update_trending.py first."
        )

    token = get_token()
    session = requests.Session()
    session.headers.update({
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "GitHub-Trending-Tracker",
    })

    print(f"Collecting metadata & topics for {len(names)} repositories...")
    current = {}

    for index, name in enumerate(names, start=1):
        print(f"[{index}/{len(names)}] {name}")
        try:
            item = fetch_repository(session, name)
            if item:
                current[item["repo"]] = item
        except requests.RequestException as exc:
            print(f"API error for {name}: {exc}")
            raise

    snapshots = history.setdefault("snapshots", {})
    snapshots[today] = {
        "updated_at": now.strftime("%Y-%m-%d %H:%M UTC"),
        "repositories": current,
    }

    cutoff = now.date() - timedelta(days=MAX_HISTORY_DAYS)
    history["snapshots"] = {
        d: snap for d, snap in snapshots.items()
        if d >= cutoff.isoformat()
    }

    target_date = (now.date() - timedelta(days=7)).isoformat()
    previous = history["snapshots"].get(target_date, {}).get("repositories", {})

    for name, item in current.items():
        old = previous.get(name)
        if old:
            item["star_growth_7d"] = item["stars"] - old["stars"]
            item["fork_growth_7d"] = item["forks"] - old["forks"]
        else:
            item["star_growth_7d"] = None
            item["fork_growth_7d"] = None

    values = list(current.values())

    rankings = {
        "most_starred": sorted(values, key=lambda x: x["stars"], reverse=True)[:25],
        "most_forked": sorted(values, key=lambda x: x["forks"], reverse=True)[:25],
        "rising_stars": sorted(
            [x for x in values if x["star_growth_7d"] is not None],
            key=lambda x: x["star_growth_7d"],
            reverse=True,
        )[:25],
        "rising_forks": sorted(
            [x for x in values if x["fork_growth_7d"] is not None],
            key=lambda x: x["fork_growth_7d"],
            reverse=True,
        )[:25],
        "new_projects": sorted(
            [
                x for x in values
                if datetime.fromisoformat(
                    x["created_at"].replace("Z", "+00:00")
                ).date() >= now.date() - timedelta(days=30)
            ],
            key=lambda x: x["created_at"],
            reverse=True,
        )[:25],
    }

    current_by_lower = {name.lower(): meta for name, meta in current.items()}
    enrich_trending_sections(dashboard, current_by_lower)

    dashboard["popularity_updated_at"] = now.strftime("%Y-%m-%d %H:%M UTC")
    dashboard["popularity"] = rankings

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(
        json.dumps(history, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    DASHBOARD_FILE.write_text(
        json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("\nPopularity & topic enrichment completed.")
    print(f"Repositories collected: {len(current)}")
    print(f"Seven-day baseline available: {target_date in history['snapshots']}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
