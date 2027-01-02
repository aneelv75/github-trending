#!/usr/bin/env python3
"""Collect GitHub repository popularity and historical growth data.

Reads docs/trending.json (written by update_trending.py), fetches
repository metadata from the GitHub API, and merges a `popularity`
block back into the same dashboard file.
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timezone, timedelta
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

    # NOTE: "repo" (not "name") so it matches the trending schema.
    return {
        "repo": item["full_name"],
        "url": item["html_url"],
        "description": item.get("description") or "",
        "language": item.get("language") or "Other",
        "stars": item["stargazers_count"],
        "forks": item["forks_count"],
        "created_at": item["created_at"],
        "pushed_at": item["pushed_at"],
    }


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

    print(f"Collecting data for {len(names)} repositories...")
    current = {}

    for index, name in enumerate(names, start=1):
        print(f"[{index}/{len(names)}] {name}")
        try:
            item = fetch_repository(session, name)
            if item:
                current[name] = item
        except requests.RequestException as exc:
            print(f"API error for {name}: {exc}")
            raise

    snapshots = history.setdefault("snapshots", {})
    snapshots[today] = {
        "updated_at": now.strftime("%Y-%m-%d %H:%M UTC"),
        "repositories": current,
    }

    cutoff = now.date() - timedelta(days=MAX_HISTORY_DAYS)
    snapshots = {
        d: snap for d, snap in snapshots.items()
        if d >= cutoff.isoformat()
    }
    history["snapshots"] = snapshots

    # 7-day baseline for growth metrics.
    target_date = (now.date() - timedelta(days=7)).isoformat()
    previous = snapshots.get(target_date, {}).get("repositories", {})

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

    # Merge — do not drop daily/weekly/monthly/ai/new_today.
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

    print("\nPopularity collection completed.")
    print(f"Repositories collected: {len(current)}")
    print(f"Seven-day baseline available: {target_date in snapshots}")
    print(f"History saved: {HISTORY_FILE}")
    print(f"Dashboard updated: {DASHBOARD_FILE}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
