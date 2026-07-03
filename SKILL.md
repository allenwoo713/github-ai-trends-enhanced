---
name: github-ai-trends
description: Generate GitHub AI trending project reports as formatted text leaderboards. Fetches top-starred AI/ML/LLM repos by daily, weekly, or monthly period and renders a styled leaderboard. Also supports scraping GitHub's official Trending page for real growth data. Use when the user asks for AI project trends, GitHub trending, AI leaderboard, or wants to see popular AI repos.
description_zh: "生成 GitHub AI 热门项目趋势排行榜报告，支持官方 Trending 页面增速数据"
description_en: "Generate GitHub AI trending project leaderboard reports, including official Trending page growth data"
version: 1.2.0
display_name: "github-ai-trends"
display_name_en: "github-ai-trends"
visibility: "public"
---

# GitHub AI Trends

Generate formatted leaderboard of trending AI projects on GitHub, output directly to chat.

## Usage

- 抓取 GitHub 官方 Trending 页面（推荐，按本周新增 Star 排序）：

```bash
python3 scripts/fetch_trends.py --trending weekly --limit 15
```

- 旧用法（按总 Star 数搜索）：

```bash
python3 scripts/fetch_trends.py --period weekly --limit 20
```

## Parameters

- `--period`: `daily` | `weekly` | `monthly` (default: weekly)
- `--limit`: Number of repos (default: 20)
- `--token`: GitHub token for higher rate limits (or set `GITHUB_TOKEN` env)
- `--json`: Output raw JSON instead of formatted text
- `--trending`: `daily` | `weekly` | `monthly` — 抓取 GitHub 官方 Trending 页面，返回真实增速榜
- `--filter-ai`: 仅在 `--trending` 模式下生效，过滤保留 AI 相关仓库

## How It Works

1. **默认模式**：Searches GitHub API for AI-related repos (by keywords + topics) pushed within the period, deduplicates and sorts by total star count.
2. **Trending 模式**：Scrapes `https://github.com/trending?since={period}` HTML, parses each repository block, extracts name / description / language / total stars / stars this period. No GitHub token required.

## Notes

- Without a GitHub token, API rate limit is 10 requests/minute. With token: 30/minute.
- No pip dependencies, uses only stdlib.
- Output is markdown formatted for direct chat display.
- GitHub Trending 页面结构可能变更，如解析失败请检查 HTML 结构或切换回默认模式。
