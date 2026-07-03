# GitHub AI Trends Enhanced

An enhanced version of the GitHub AI trends skill for WorkBuddy.

## What changed

- **Added `--trending` mode**: scrapes the official GitHub Trending page (`https://github.com/trending?since=weekly`) and sorts repos by **stars gained this period**, rather than by total star count.
- **Added `--filter-ai` flag**: when using `--trending`, keeps only AI-related repositories.
- **Preserved the original `--period` mode**: uses GitHub Search API to find AI-related repos and sort by total star count.

## Usage

```bash
# Official GitHub Trending page (by weekly growth)
python3 scripts/fetch_trends.py --trending weekly --limit 15 --filter-ai

# Original GitHub Search API mode (by total stars)
python3 scripts/fetch_trends.py --period weekly --limit 20
```

## Attribution

This repository is a fork/modification of the original **GitHub AI Trends** skill from the **WorkBuddy BuiltinMarket**.

- Original skill: `skill_2053082035544330240`
- Original version: `1.1.0`
- Original source: `marketplace`
- Modified by: `allenwoo713`
- Modified version: `1.2.0`

The core Search-API logic remains from the original skill; the Trending-page scraper and new CLI flags were added on top of it.

## License

Unless the original skill carries a specific license, this repo is provided as-is for personal use and reference. Please respect the original author's work.
