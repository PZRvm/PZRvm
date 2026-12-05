#!/usr/bin/env python3
"""Generate the dark-mode Meta-Ability Radar SVG for the GitHub Profile README.

修改数值后重新运行：
    python3 assets/generate_radar.py
注意：每次更新图片后，请同步递增 README.md 中图片引用的版本号（例如 ?v=1 -> ?v=2），
以防止 GitHub CDN / 浏览器缓存旧图。
"""

import math
from pathlib import Path
from xml.sax.saxutils import escape

# 五维能力配置：(英文维度名, 当前百分比 0-100)
# 保持诚实克制的真实水平；如需调整，直接改这里的数字即可。
ABILITIES = [
    ("AI Tooling", 35),
    ("Full Stack", 40),
    ("Harness & Infra", 25),
    ("Product & Ship", 40),
    ("Open Source", 15),
]

UPDATED_MONTH = "2026-12"
OUTPUT_PATH = Path(__file__).resolve().parent / "meta-abilities.svg"

WIDTH = 780
HEIGHT = 512
CX = 390.0
CY = 286.0
RADIUS = 136.0
FONT_FAMILY = "SF Pro Display, Segoe UI, Helvetica Neue, Arial, PingFang SC, sans-serif"

# 顶点空心圆点颜色（与蓝→紫渐变呼应）
DOT_COLORS = ["#58a6ff", "#79c0ff", "#a393ff", "#bc8cff", "#79c0ff"]


def polar_point(cx: float, cy: float, radius: float, angle_deg: float) -> tuple[float, float]:
    """Convert polar coordinates (degrees, -90 is top) to SVG (x, y)."""
    rad = math.radians(angle_deg)
    return cx + radius * math.cos(rad), cy + radius * math.sin(rad)


def format_points(points: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def label_placement(index: int, vx: float, vy: float) -> tuple[float, float, float, float, str]:
    """Return (label_x, label_y, pct_x, pct_y, text_anchor) avoiding overlap."""
    if index == 0:
        # Top axis
        return CX, 114.0, CX, 133.0, "middle"
    if index == 1:
        # Upper-right
        x = vx + 20.0
        y = vy - 4.0
        return x, y, x, y + 19.0, "start"
    if index == 2:
        # Lower-right
        x = vx + 16.0
        y = vy + 12.0
        return x, y, x, y + 19.0, "start"
    if index == 3:
        # Lower-left
        x = vx - 16.0
        y = vy + 12.0
        return x, y, x, y + 19.0, "end"
    # Upper-left (index == 4)
    x = vx - 20.0
    y = vy - 4.0
    return x, y, x, y + 19.0, "end"


def build_svg() -> str:
    n = len(ABILITIES)
    angles = [-90.0 + i * (360.0 / n) for i in range(n)]
    outer_vertices = [polar_point(CX, CY, RADIUS, a) for a in angles]

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Meta-Ability Radar: Current Levels">',
        "  <defs>",
        '    <linearGradient id="radar-stroke" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#58a6ff" />',
        '      <stop offset="100%" stop-color="#bc8cff" />',
        "    </linearGradient>",
        '    <linearGradient id="radar-fill" x1="0%" y1="0%" x2="100%" y2="100%">',
        '      <stop offset="0%" stop-color="#58a6ff" stop-opacity="0.28" />',
        '      <stop offset="100%" stop-color="#bc8cff" stop-opacity="0.10" />',
        "    </linearGradient>",
        "  </defs>",
        "",
        "  <!-- Card background -->",
        f'  <rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="14" ry="14" fill="#0d1117" stroke="#30363d" stroke-width="1.5" />',
        "",
        "  <!-- Header -->",
        f'  <text x="{CX:.0f}" y="44" text-anchor="middle" font-family="{FONT_FAMILY}" font-size="12" font-weight="600" letter-spacing="4" fill="#8b949e">META-ABILITY RADAR</text>',
        f'  <text x="{CX:.0f}" y="78" text-anchor="middle" font-family="{FONT_FAMILY}" font-size="24" font-weight="700" fill="#e6edf3">Current Levels</text>',
        "",
        "  <!-- Concentric pentagon grid rings (20 / 40 / 60 / 80 / 100) -->",
    ]

    for pct in (20, 40, 60, 80, 100):
        ring_r = RADIUS * (pct / 100.0)
        ring_pts = [polar_point(CX, CY, ring_r, a) for a in angles]
        lines.append(
            f'  <polygon points="{format_points(ring_pts)}" fill="none" stroke="#263041" stroke-width="1" />'
        )

    lines.append("")
    lines.append("  <!-- Radial spokes -->")
    for vx, vy in outer_vertices:
        lines.append(
            f'  <line x1="{CX:.1f}" y1="{CY:.1f}" x2="{vx:.1f}" y2="{vy:.1f}" stroke="#263041" stroke-width="1" />'
        )

    lines.append("")
    lines.append("  <!-- Scale numbers beside top axis -->")
    for pct in (20, 40, 60, 80, 100):
        tick_y = CY - RADIUS * (pct / 100.0) + 3.0
        lines.append(
            f'  <text x="{CX + 6:.1f}" y="{tick_y:.1f}" text-anchor="start" font-family="{FONT_FAMILY}" font-size="10" fill="#6e7681">{pct}</text>'
        )

    # Data polygon
    data_pts = [
        polar_point(CX, CY, RADIUS * (max(0, min(100, pct)) / 100.0), angles[i])
        for i, (_, pct) in enumerate(ABILITIES)
    ]

    lines.append("")
    lines.append("  <!-- Data polygon -->")
    lines.append(
        f'  <polygon points="{format_points(data_pts)}" fill="url(#radar-fill)" stroke="url(#radar-stroke)" stroke-width="2.5" stroke-linejoin="round" />'
    )

    lines.append("")
    lines.append("  <!-- Data vertices -->")
    for i, (dx, dy) in enumerate(data_pts):
        dot_color = DOT_COLORS[i % len(DOT_COLORS)]
        lines.append(
            f'  <circle cx="{dx:.1f}" cy="{dy:.1f}" r="5" fill="#0d1117" stroke="{dot_color}" stroke-width="2.5" />'
        )

    lines.append("")
    lines.append("  <!-- Axis labels & percentages -->")
    for i, (name, pct) in enumerate(ABILITIES):
        vx, vy = outer_vertices[i]
        lx, ly, px, py, anchor = label_placement(i, vx, vy)
        lines.append(
            f'  <text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-family="{FONT_FAMILY}" font-size="16" font-weight="700" fill="#e6edf3">{escape(name)}</text>'
        )
        lines.append(
            f'  <text x="{px:.1f}" y="{py:.1f}" text-anchor="{anchor}" font-family="{FONT_FAMILY}" font-size="13" font-weight="700" fill="#58a6ff">{pct}%</text>'
        )

    lines.append("")
    lines.append("  <!-- Footer -->")
    lines.append(
        f'  <text x="{CX:.0f}" y="482" text-anchor="middle" font-family="{FONT_FAMILY}" font-size="12" fill="#8b949e">honest self-assessment · {escape(UPDATED_MONTH)} · scale 0–100</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    svg_content = build_svg()
    OUTPUT_PATH.write_text(svg_content, encoding="utf-8")
    print(f"Generated {OUTPUT_PATH} ({len(svg_content)} bytes)")


if __name__ == "__main__":
    main()
