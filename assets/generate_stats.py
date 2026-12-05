#!/usr/bin/env python3
"""Generate self-hosted dark-mode GitHub Stats and Top Languages SVGs.

本地手动运行：
    python3 assets/generate_stats.py
在 GitHub Actions 中会由 .github/workflows/update-stats.yml 每日自动运行更新。
"""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import urllib.request
from xml.sax.saxutils import escape

ASSETS_DIR = Path(__file__).resolve().parent
STATS_SVG_PATH = ASSETS_DIR / "github-stats.svg"
LANGS_SVG_PATH = ASSETS_DIR / "top-langs.svg"

FONT_FAMILY = "SF Pro Display, Segoe UI, Helvetica Neue, Arial, PingFang SC, sans-serif"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests(first: 1) { totalCount }
  }
}
"""


def resolve_token() -> str:
    """Read GITHUB_TOKEN from env or fall back to `gh auth token` locally."""
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        return token
    result = subprocess.run(
        ["gh", "auth", "token"],
        check=True,
        capture_output=True,
        text=True,
    )
    token = result.stdout.strip()
    if not token:
        raise RuntimeError("No GITHUB_TOKEN available from environment or gh CLI")
    return token


def fetch_github_data(username: str, token: str) -> dict:
    """Fetch user statistics and repository language totals via GitHub GraphQL API."""
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{username}-profile-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if body.get("errors"):
        raise RuntimeError(f"GraphQL errors: {body['errors']}")
    user = body.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"User {username!r} not found in GraphQL response")
    return user


def build_stats_svg(username: str, user: dict) -> str:
    """Build the 350x195 dark-mode GitHub Stats card SVG."""
    width, height = 350, 195
    contrib = user["contributionsCollection"]
    commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]
    prs = user["pullRequests"]["totalCount"]
    repos = user["repositories"]
    repo_count = repos["totalCount"]
    stars = sum(node["stargazerCount"] for node in repos["nodes"])
    followers = user["followers"]["totalCount"]

    # 行配置：(标签, 格式化数值, 16x16 矢量图标路径)
    rows = [
        (
            "Commits (Past Year)",
            f"{commits:,}",
            '<path fill="#79c0ff" d="M10.5 7.75a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Zm1.43.75a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z"/>',
        ),
        (
            "Total Pull Requests",
            f"{prs:,}",
            '<path fill="#79c0ff" d="M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"/>',
        ),
        (
            "Total Stars Earned",
            f"{stars:,}",
            '<path fill="#79c0ff" d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z"/>',
        ),
        (
            "Public Repositories",
            f"{repo_count:,}",
            '<path fill="#79c0ff" d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8Z"/>',
        ),
        (
            "Followers",
            f"{followers:,}",
            '<path fill="#79c0ff" d="M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Z"/>',
        ),
    ]

    title = escape(f"{username}'s GitHub Stats")
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{title}">',
        f'  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="8" ry="8" fill="#0d1117" stroke="#30363d" stroke-width="1.5" />',
        f'  <text x="24" y="34" font-family="{FONT_FAMILY}" font-size="16" font-weight="700" fill="#58a6ff">{title}</text>',
    ]

    start_y = 64
    step_y = 26
    for idx, (label, value, icon_path) in enumerate(rows):
        y = start_y + idx * step_y
        icon_y = y - 12
        lines.append(f'  <g transform="translate(24, {icon_y})">{icon_path}</g>')
        lines.append(
            f'  <text x="48" y="{y}" font-family="{FONT_FAMILY}" font-size="13" font-weight="600" fill="#c9d1d9">{escape(label)}</text>'
        )
        lines.append(
            f'  <text x="{width - 24}" y="{y}" text-anchor="end" font-family="{FONT_FAMILY}" font-size="13" font-weight="700" fill="#e6edf3">{escape(value)}</text>'
        )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def build_top_langs_svg(username: str, user: dict) -> str:
    """Build the 340x195 dark-mode Most Used Languages card SVG."""
    width, height = 340, 195
    lang_totals: dict[str, int] = {}
    lang_colors: dict[str, str] = {}

    for repo in user["repositories"]["nodes"]:
        # 排除与用户名同名的 Profile 仓库本身，避免脚本语言干扰真实项目语言分布
        if repo["name"].lower() == username.lower():
            continue
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"].get("color") or "#58a6ff"
            lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
            lang_colors.setdefault(name, color)

    sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)[:6]
    total_bytes = sum(size for _, size in sorted_langs) or 1

    bar_x, bar_y, bar_w, bar_h = 24.0, 50.0, 292.0, 10.0
    updated_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Most Used Languages">',
        "  <defs>",
        '    <clipPath id="lang-bar-clip">',
        f'      <rect x="{bar_x:.0f}" y="{bar_y:.0f}" width="{bar_w:.0f}" height="{bar_h:.0f}" rx="5" ry="5" />',
        "    </clipPath>",
        "  </defs>",
        f'  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="8" ry="8" fill="#0d1117" stroke="#30363d" stroke-width="1.5" />',
        f'  <text x="24" y="34" font-family="{FONT_FAMILY}" font-size="16" font-weight="700" fill="#58a6ff">Most Used Languages</text>',
        '  <g clip-path="url(#lang-bar-clip)">',
    ]

    cursor_x = bar_x
    for idx, (name, size) in enumerate(sorted_langs):
        seg_w = (bar_x + bar_w - cursor_x) if idx == len(sorted_langs) - 1 else (bar_w * (size / total_bytes))
        color = lang_colors.get(name, "#58a6ff")
        lines.append(
            f'    <rect x="{cursor_x:.2f}" y="{bar_y:.0f}" width="{max(0.0, seg_w):.2f}" height="{bar_h:.0f}" fill="{escape(color)}" />'
        )
        cursor_x += seg_w
    lines.append("  </g>")

    col_xs = (24, 182)
    row_ys = (86, 114, 142)
    for idx, (name, size) in enumerate(sorted_langs):
        col = idx % 2
        row = idx // 2
        x = col_xs[col]
        y = row_ys[row]
        pct = (size / total_bytes) * 100.0
        color = lang_colors.get(name, "#58a6ff")
        lines.append(f'  <circle cx="{x + 5}" cy="{y - 4}" r="5" fill="{escape(color)}" />')
        lines.append(
            f'  <text x="{x + 16}" y="{y}" font-family="{FONT_FAMILY}" font-size="12" fill="#c9d1d9">{escape(name)} <tspan fill="#8b949e">{pct:.1f}%</tspan></text>'
        )

    lines.append(
        f'  <text x="24" y="176" font-family="{FONT_FAMILY}" font-size="10" fill="#6e7681">Updated {updated_date} UTC</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    username = os.environ.get("GITHUB_USERNAME", "PZRvm").strip() or "PZRvm"
    token = resolve_token()
    user = fetch_github_data(username, token)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    stats_svg = build_stats_svg(username, user)
    langs_svg = build_top_langs_svg(username, user)

    STATS_SVG_PATH.write_text(stats_svg, encoding="utf-8")
    LANGS_SVG_PATH.write_text(langs_svg, encoding="utf-8")
    print(f"Generated {STATS_SVG_PATH} ({len(stats_svg)} bytes)")
    print(f"Generated {LANGS_SVG_PATH} ({len(langs_svg)} bytes)")


if __name__ == "__main__":
    main()
