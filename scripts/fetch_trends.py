#!/usr/bin/env python3
"""Fetch trending AI repos from GitHub and output a formatted leaderboard.

Supports two data sources:
1. GitHub Search API (default): filters AI-related repos pushed recently and sorts
   by total star count.
2. GitHub official Trending page (--trending): scrapes
   https://github.com/trending?since=weekly to get the actual growth list,
   including "stars this week".
"""

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.parse
from datetime import datetime, timedelta, timezone

PERIOD_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}
PERIOD_LABELS = {"daily": "日榜", "weekly": "周榜", "monthly": "月榜"}
PERIOD_EMOJI = {"daily": "📅", "weekly": "📊", "monthly": "📈"}
PERIOD_NOUN = {"daily": "day", "weekly": "week", "monthly": "month"}

TRENDING_URL = "https://github.com/trending"


def gh_search(query, sort="stars", order="desc", per_page=30, token=None):
    params = urllib.parse.urlencode({
        "q": query, "sort": sort, "order": order, "per_page": per_page
    })
    url = f"https://api.github.com/search/repositories?{params}"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "github-ai-trends"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read()).get("items", [])
    except Exception as e:
        print(f"[WARN] GitHub API error: {e}", file=sys.stderr)
        return []


def fetch_search(period="weekly", limit=30, token=None):
    days = PERIOD_DAYS.get(period, 7)
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    seen, results = set(), []

    for kw in ["ai", "llm", "gpt", "agent", "transformer", "diffusion", "rag", "ml"]:
        if len(results) >= limit * 2:
            break
        items = gh_search(f"{kw} in:name,description pushed:>={since} stars:>=10",
                          sort="stars", per_page=30, token=token)
        for item in items:
            if item["full_name"] not in seen:
                seen.add(item["full_name"])
                results.append(item)

    for topic in ["artificial-intelligence", "llm", "generative-ai", "ai-agent"]:
        if len(results) >= limit * 3:
            break
        items = gh_search(f"topic:{topic} pushed:>={since} stars:>=10",
                          sort="stars", per_page=30, token=token)
        for item in items:
            if item["full_name"] not in seen:
                seen.add(item["full_name"])
                results.append(item)

    results.sort(key=lambda r: r.get("stargazers_count", 0), reverse=True)
    return results[:limit]


def fetch_trending_page(period="weekly"):
    """Scrape GitHub's official Trending page and return raw HTML."""
    url = f"{TRENDING_URL}?since={period}"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
    }
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8")
    except Exception as e:
        print(f"[WARN] GitHub Trending page error: {e}", file=sys.stderr)
        return ""


def clean_html(text):
    text = re.sub(r"<[^>]+>", "", text or "").strip()
    # Decode common HTML entities.
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    text = text.replace("&quot;", '"').replace("&#39;", "'")
    return text


def parse_trending_html(html_text):
    """Parse GitHub Trending HTML into a list of repository dicts."""
    repos = []
    blocks = re.findall(r'<article class="Box-row">(.*?)</article>', html_text, re.S)
    for block in blocks:
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>", block, re.S)
        if not h2:
            continue
        name_match = re.search(r'href="/([^"]+)"', h2.group(1))
        if not name_match:
            continue
        name = name_match.group(1).strip()

        desc = re.search(
            r'<p class="col-9 color-fg-muted[^"]*"(?:[^>]*)>(.*?)</p>',
            block,
            re.S,
        )
        lang = re.search(r'<span itemprop="programmingLanguage">([^<]+)</span>', block)
        stars = re.search(
            r'<a href="/[^"]+/stargazers"[^>]*>\s*'
            r'<svg[^>]*aria-label="star".*?</svg>\s*([\d,]+)',
            block,
            re.S,
        )
        weekly = re.search(
            r'<span[^>]*class="[^"]*float-sm-right[^"]*"[^>]*>\s*'
            r'<svg[^>]*>.*?</svg>\s*([\d,]+)\s*stars? this (?:week|day|month)',
            block,
            re.S,
        )

        repos.append({
            "name": name,
            "description": clean_html(desc.group(1) if desc else ""),
            "language": (lang.group(1).strip() if lang else "N/A"),
            "stars": int(stars.group(1).replace(",", "")) if stars else 0,
            "weekly_stars": int(weekly.group(1).replace(",", "")) if weekly else 0,
            "url": f"https://github.com/{name}",
        })
    return repos


def filter_ai_repos(repos, keywords=None):
    """Filter trending repos to AI-related ones if keywords are provided."""
    if not keywords:
        return repos
    filtered = []
    for r in repos:
        text = f"{r['name']} {r['description']} {r['language']}".lower()
        if any(kw.lower() in text for kw in keywords):
            filtered.append(r)
    return filtered


def fmt_num(n):
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)


def format_search_output(repos, period):
    label = PERIOD_LABELS.get(period, period)
    emoji = PERIOD_EMOJI.get(period, "📊")
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")

    lines = [f"{emoji} **GitHub AI 趋势榜 — {label}（按总 Star 数）**", f"生成时间：{now}", ""]

    for i, r in enumerate(repos, 1):
        stars = fmt_num(r["stargazers_count"])
        forks = fmt_num(r.get("forks_count", 0))
        lang = r.get("language") or "N/A"
        desc = r.get("description") or ""
        if len(desc) > 80:
            desc = desc[:77] + "..."
        name = r["full_name"]
        url = r["html_url"]

        lines.append(f"**#{i}** [{name}]({url})")
        lines.append(f"⭐ {stars} · 🍴 {forks} · {lang}")
        if desc:
            lines.append(f"_{desc}_")
        lines.append("")

    return "\n".join(lines)


def format_trending_output(repos, period, filtered=False):
    label = PERIOD_LABELS.get(period, period)
    noun = PERIOD_NOUN.get(period, period)
    emoji = PERIOD_EMOJI.get(period, "📊")
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
    scope = "AI 相关" if filtered else "全品类"

    lines = [
        f"{emoji} **GitHub 官方 Trending — {label}（{scope}，按本周新增 Star）**",
        f"生成时间：{now}",
        "",
    ]

    for i, r in enumerate(repos, 1):
        stars = fmt_num(r["stars"])
        weekly = fmt_num(r["weekly_stars"])
        lang = r.get("language") or "N/A"
        desc = r.get("description") or ""
        if len(desc) > 80:
            desc = desc[:77] + "..."
        name = r["name"]
        url = r["url"]

        lines.append(f"**#{i}** [{name}]({url})")
        lines.append(f"🔥 +{weekly} this {noun} · ⭐ {stars} total · {lang}")
        if desc:
            lines.append(f"_{desc}_")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="GitHub AI Trends")
    parser.add_argument("--period", choices=["daily", "weekly", "monthly"],
                        default="weekly")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN"))
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    parser.add_argument("--trending", choices=["daily", "weekly", "monthly"],
                        default=None,
                        help="Use GitHub official Trending page instead of Search API")
    parser.add_argument("--filter-ai", action="store_true",
                        help="When using --trending, only keep AI-related repos")
    args = parser.parse_args()

    if args.trending:
        print(f"Fetching GitHub official {args.trending} trending...", file=sys.stderr)
        html = fetch_trending_page(args.trending)
        if not html:
            print("Failed to fetch GitHub Trending page.", file=sys.stderr)
            sys.exit(1)
        repos = parse_trending_html(html)
        if not repos:
            print("No trending repos parsed; GitHub page structure may have changed.",
                  file=sys.stderr)
            sys.exit(1)
        if args.filter_ai:
            ai_keywords = ["ai", "llm", "agent", "gpt", "mcp", "coding", "memory",
                           "robot", "automation", "llama", "transformer", "diffusion",
                           "rag", "vision", "language model", "generative"]
            repos = filter_ai_repos(repos, ai_keywords)
        repos.sort(key=lambda r: r["weekly_stars"], reverse=True)
        repos = repos[:args.limit]

        if args.json:
            json.dump([{
                "rank": i, "name": r["name"], "url": r["url"],
                "stars": r["stars"], "weekly_stars": r["weekly_stars"],
                "language": r["language"], "description": r["description"],
            } for i, r in enumerate(repos, 1)], sys.stdout, ensure_ascii=False, indent=2)
        else:
            print(format_trending_output(repos, args.trending, filtered=args.filter_ai))
    else:
        print(f"Fetching {args.period} AI trends...", file=sys.stderr)
        repos = fetch_search(args.period, args.limit, args.token)

        if not repos:
            print("No repos found.", file=sys.stderr)
            sys.exit(1)

        if args.json:
            json.dump([{
                "rank": i, "name": r["full_name"], "url": r["html_url"],
                "stars": r["stargazers_count"], "forks": r.get("forks_count", 0),
                "language": r.get("language"), "description": r.get("description"),
            } for i, r in enumerate(repos, 1)], sys.stdout, ensure_ascii=False, indent=2)
        else:
            print(format_search_output(repos, args.period))


if __name__ == "__main__":
    main()
