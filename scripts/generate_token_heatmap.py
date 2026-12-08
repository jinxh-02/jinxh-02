#!/usr/bin/env python3
"""Generate dark & light Arknights Tactical Linework AI Token Activity SVGs from Token Monitor Hub."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path
from typing import Any

TZ_CN = dt.timezone(dt.timedelta(hours=8))

THEMES = {
    "dark": {
        "bg": "#0F131A",
        "border": "#334155",
        "divider": "#232D3D",
        "title": "#F4F8FC",
        "muted": "#DCE5F0",
        "subtle": "#9CB0C6",
        "accent": "#7CE3EE",
        "accent_inv": "#0C1219",
        "levels": ["#1B222E", "#1A326B", "#1E40AF", "#3B82F6", "#7CE3EE"],
    },
    "light": {
        "bg": "#F7F9FC",
        "border": "#CBD5E1",
        "divider": "#DCE4EE",
        "title": "#0F172A",
        "muted": "#1E293B",
        "subtle": "#475569",
        "accent": "#1E40AF",
        "accent_inv": "#F8FAFC",
        "levels": ["#E2E8F0", "#BAE6FD", "#7CE3EE", "#2563EB", "#1E40AF"],
    },
}

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def svg_chamfer(w: int, h: int, tr: int = 16, bl: int = 12) -> str:
    return f"0.5,0.5 {w - tr},0.5 {w - 0.5},{tr} {w - 0.5},{h - 0.5} {bl},{h - 0.5} 0.5,{h - bl}"


def crosshair(cx: float, cy: float, r: float = 3.5, color: str = "#7CE3EE", opacity: str = "0.9") -> str:
    return (
        f'<line x1="{cx - r:.1f}" y1="{cy:.1f}" x2="{cx + r:.1f}" y2="{cy:.1f}" stroke="{color}" stroke-opacity="{opacity}" stroke-width="1"/>'
        f'<line x1="{cx:.1f}" y1="{cy - r:.1f}" x2="{cx:.1f}" y2="{cy + r:.1f}" stroke="{color}" stroke-opacity="{opacity}" stroke-width="1"/>'
    )


def format_tokens(n: int) -> str:
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.2f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def format_tokens_compact(n: int) -> str:
    if n <= 0:
        return "0"
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f}B"
    if n >= 100_000_000:
        return f"{n / 1_000_000:.0f}M"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1_000:.0f}K"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def fetch_history(hub_url: str, secret: str) -> dict[str, Any]:
    url = hub_url.rstrip("/") + "/api/history"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {secret}",
            "Accept": "application/json",
            "User-Agent": "jinxh-02-token-heatmap/3.0",
        },
    )
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if proxy:
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": proxy, "https": proxy})
        )
    else:
        opener = urllib.request.build_opener()

    with opener.open(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_daily_map(data: dict[str, Any]) -> dict[dt.date, int]:
    rows = data.get("dailyTotals") or data.get("daily") or []
    daily: dict[dt.date, int] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        raw_date = str(row.get("date") or "").strip()
        try:
            day = dt.date.fromisoformat(raw_date)
        except ValueError:
            continue
        tokens = max(0, int(round(float(row.get("tokens") or 0))))
        if tokens > 0:
            daily[day] = daily.get(day, 0) + tokens
    return daily


def compute_thresholds(values: list[int]) -> tuple[int, int, int]:
    pos = sorted(v for v in values if v > 0)
    if not pos:
        return (1, 2, 3)
    n = len(pos)
    p25 = pos[max(0, int((n - 1) * 0.25))]
    p50 = pos[max(0, int((n - 1) * 0.50))]
    p75 = pos[max(0, int((n - 1) * 0.75))]
    return (p25, max(p25 + 1, p50), max(p50 + 1, p75))


def level_for(tokens: int, thresholds: tuple[int, int, int]) -> int:
    if tokens <= 0:
        return 0
    t1, t2, t3 = thresholds
    if tokens <= t1:
        return 1
    if tokens <= t2:
        return 2
    if tokens <= t3:
        return 3
    return 4


def compute_streak(daily: dict[dt.date, int], today: dt.date) -> int:
    cursor = today
    if daily.get(cursor, 0) <= 0:
        cursor = today - dt.timedelta(days=1)
    streak = 0
    while daily.get(cursor, 0) > 0:
        streak += 1
        cursor -= dt.timedelta(days=1)
    return streak


def build_svg(
    daily: dict[dt.date, int],
    today: dt.date,
    theme_name: str,
    summary_hint: dict[str, Any] | None = None,
) -> str:
    """52-week sharp square heatmap in Arknights PRTS dossier style (880x228)."""
    t = THEMES[theme_name]
    weeks = 53

    days_since_sunday = (today.weekday() + 1) % 7
    this_sunday = today - dt.timedelta(days=days_since_sunday)
    start_sunday = this_sunday - dt.timedelta(weeks=weeks - 1)

    window_days: list[tuple[dt.date, int]] = []
    cur = start_sunday
    while cur <= today:
        window_days.append((cur, daily.get(cur, 0)))
        cur += dt.timedelta(days=1)

    window_vals = [v for _, v in window_days if v > 0]
    thresholds = compute_thresholds(window_vals)

    total_tokens = sum(window_vals)
    active_days = len(window_vals)
    peak_tokens = max(window_vals) if window_vals else 0
    streak = compute_streak(daily, today)

    if streak == 0 and summary_hint and int(summary_hint.get("currentStreak") or 0) > 0:
        streak = int(summary_hint["currentStreak"])

    width = 880
    height = 228
    grid_x = 56
    grid_y = 86
    cell = 12.1
    gap = 3.0
    pitch = cell + gap

    month_labels: list[str] = []
    last_month = None
    last_label_x = -999.0
    for col in range(weeks):
        col_date = start_sunday + dt.timedelta(weeks=col)
        if col_date > today:
            break
        if col_date.month != last_month:
            x = grid_x + col * pitch
            if x - last_label_x >= 36:
                month_labels.append(
                    f'<text x="{x:.1f}" y="{grid_y - 10:.1f}" fill="{t["subtle"]}" '
                    f'font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11" font-weight="600">'
                    f'{MONTH_NAMES[col_date.month - 1]}</text>'
                )
                last_label_x = x
            last_month = col_date.month

    dow_labels = []
    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        y = grid_y + row_idx * pitch + cell - 1.8
        dow_labels.append(
            f'<text x="{grid_x - 10}" y="{y:.1f}" text-anchor="end" fill="{t["subtle"]}" '
            f'font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11" font-weight="600">{label}</text>'
        )

    # Sharp 90-degree square cells (rx="0")
    rects: list[str] = []
    for col in range(weeks):
        for row in range(7):
            day = start_sunday + dt.timedelta(days=col * 7 + row)
            if day > today:
                continue
            tokens = daily.get(day, 0)
            lvl = level_for(tokens, thresholds)
            fill = t["levels"][lvl]
            x = grid_x + col * pitch
            y = grid_y + row * pitch
            tip = f"{day.isoformat()}: {format_tokens(tokens)} tokens" if tokens > 0 else f"{day.isoformat()}: 0 tokens"
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                f'fill="{fill}"><title>{tip}</title></rect>'
            )

    legend_x = 724.0
    legend_y = 203.0
    legend_items = [
        f'<text x="{legend_x - 8:.1f}" y="{legend_y + 9.5:.1f}" text-anchor="end" '
        f'fill="{t["subtle"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10" font-weight="600">LOW</text>'
    ]
    for i, color in enumerate(t["levels"]):
        lx = legend_x + i * 15.0
        legend_items.append(
            f'<rect x="{lx:.1f}" y="{legend_y:.1f}" width="11" height="11" fill="{color}"/>'
        )
    legend_items.append(
        f'<text x="{legend_x + 5 * 15.0 + 3:.1f}" y="{legend_y + 9.5:.1f}" '
        f'fill="{t["subtle"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10" font-weight="600">HIGH</text>'
    )

    stats = [
        ("TOTAL", format_tokens(total_tokens), t["title"]),
        ("ACTIVE", f"{active_days}d", t["title"]),
        ("PEAK", format_tokens(peak_tokens), t["accent"]),
        ("STREAK", f"{streak}d", t["title"]),
    ]
    col_w = 96
    strip_start_x = width - 22 - len(stats) * col_w
    stat_nodes: list[str] = []
    for idx, (lbl, val, val_fill) in enumerate(stats):
        sx = strip_start_x + idx * col_w
        if idx > 0:
            stat_nodes.append(
                f'<line x1="{sx - 10}" y1="22" x2="{sx - 10}" y2="52" stroke="{t["divider"]}" stroke-width="1"/>'
            )
        stat_nodes.append(
            f'<g transform="translate({sx}, 18)">'
            f'<text x="0" y="12" fill="{t["subtle"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" '
            f'font-size="10" font-weight="700" letter-spacing="0.7">{lbl}</text>'
            f'<text x="0" y="33" fill="{val_fill}" '
            f'font-family="\'Segoe UI\',-apple-system,sans-serif" '
            f'font-size="16" font-weight="700">{val}</text>'
            f'</g>'
        )

    updated_str = dt.datetime.now(TZ_CN).strftime("%Y-%m-%d %H:%M UTC+8")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="AI Token Activity Heatmap">
  <defs>
    <style>
      .grid-fade {{ animation: hmFade 460ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      @keyframes hmFade {{
        from {{ opacity: 0; }}
        to {{ opacity: 1; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .grid-fade {{ animation: hmFade 160ms ease-out both; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(width, height, tr=16, bl=12)}" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.1"/>
  <rect x="0.5" y="0.5" width="110" height="2.2" fill="{t['accent']}"/>

  <!-- Header Dossier Index -->
  <rect x="20" y="20" width="24" height="16" fill="{t['accent']}"/>
  <text x="32" y="31.5" text-anchor="middle" fill="{t['accent_inv']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700">03</text>
  <text x="52" y="33" fill="{t['title']}" font-family="'Segoe UI',-apple-system,BlinkMacSystemFont,sans-serif" font-size="15.5" font-weight="700" letter-spacing="0.2">
    AI Token Activity
  </text>
  <text x="20" y="52" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">
    ACTIVITY_LOG // 52-WEEK MATRIX
  </text>

  <!-- Open Vertical-Divider Summary Strip -->
  {''.join(stat_nodes)}
  <line x1="20" y1="62" x2="{width - 20}" y2="62" stroke="{t['divider']}" stroke-width="1"/>

  <!-- Calendar Axis Labels -->
  {''.join(month_labels)}
  {''.join(dow_labels)}

  <!-- Sharp Square Heatmap Cells -->
  <g class="grid-fade">
    {''.join(rects)}
  </g>

  <!-- Footer Metadata & Sharp Legend -->
  <text x="24" y="213" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="600">
    UPDATED {updated_str}
  </text>
  {''.join(legend_items)}
</svg>
'''


def build_today_svg(
    daily: dict[dt.date, int],
    today: dt.date,
    theme_name: str,
) -> str:
    """Arknights sharp chamfered Today's Tokens card (328x168)."""
    t = THEMES[theme_name]
    width = 328
    height = 168

    today_tokens = daily.get(today, 0)
    yesterday = today - dt.timedelta(days=1)
    yesterday_tokens = daily.get(yesterday, 0)

    last7 = [daily.get(today - dt.timedelta(days=i), 0) for i in range(7)]
    avg_7d = int(round(sum(last7) / 7))
    peak_7d = max(last7) if last7 else 0

    if today_tokens == 0:
        badge_text = "NEW DAY"
        badge_bg = t["divider"]
        badge_fg = t["muted"]
    elif avg_7d > 0:
        pct = int(round((today_tokens - avg_7d) * 100 / avg_7d))
        sign = "+" if pct >= 0 else ""
        badge_text = f"{sign}{pct}% VS 7D"
        badge_bg = t["accent"] if pct >= 0 else t["divider"]
        badge_fg = t["accent_inv"] if pct >= 0 else t["muted"]
    else:
        badge_text = "ACTIVE"
        badge_bg = t["accent"]
        badge_fg = t["accent_inv"]

    bar_x = 18
    bar_y = 92
    bar_w = width - 36
    bar_h = 4
    ratio = (today_tokens / peak_7d) if peak_7d > 0 else 0.0
    fill_w = max(8.0, min(float(bar_w), bar_w * ratio)) if today_tokens > 0 else 0.0
    tip_x = bar_x + fill_w - 2.0

    bar_fill_node = (
        f'<rect class="prog-bar" x="{bar_x}" y="{bar_y}" width="{fill_w:.1f}" height="{bar_h}" fill="{t["accent"]}"/>'
        f'<rect x="{tip_x:.1f}" y="{bar_y - 4}" width="2" height="{bar_h + 8}" fill="{t["title"]}"/>'
        if fill_w > 0 else ""
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Today AI Token Usage">
  <defs>
    <style>
      .sq-pulse {{ animation: tdPulse 3.2s ease-in-out infinite; }}
      .prog-bar {{ transform-box: fill-box; transform-origin: left center; animation: tdBarIn 560ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      @keyframes tdPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.32; }}
      }}
      @keyframes tdBarIn {{
        from {{ transform: scaleX(0.06); opacity: 0.5; }}
        to {{ transform: scaleX(1); opacity: 1; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .sq-pulse {{ animation: none; }}
        .prog-bar {{ animation: tdFadeOnly 160ms ease-out both; transform: none; }}
        @keyframes tdFadeOnly {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(width, height, tr=14, bl=10)}" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.1"/>
  <rect x="0.5" y="0.5" width="68" height="2.2" fill="{t['accent']}"/>

  <!-- Header -->
  <rect class="sq-pulse" x="18" y="18" width="6" height="6" fill="{t['accent']}"/>
  <text x="30" y="25" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="14" font-weight="700" letter-spacing="0.2">
    Today's Tokens
  </text>
  <text x="{width - 18}" y="24.5" text-anchor="end" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="600">
    {today.strftime('%m-%d')} // UTC+8
  </text>
  <line x1="18" y1="35" x2="{width - 18}" y2="35" stroke="{t['divider']}" stroke-width="1"/>

  <!-- Primary Metric + High-Contrast Chamfered Tag -->
  <text x="18" y="75" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="33" font-weight="700" letter-spacing="-0.6">
    {format_tokens(today_tokens)}
  </text>
  <g transform="translate({width - 114}, 51)">
    <polygon points="0,0 90,0 96,6 96,22 0,22" fill="{badge_bg}"/>
    <text x="48" y="14.8" text-anchor="middle" fill="{badge_fg}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="700">
      {badge_text}
    </text>
  </g>

  <!-- Crisp Straight Editorial Bar -->
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{t['levels'][0]}"/>
  {bar_fill_node}

  <!-- Crosshair Split Dual Metrics -->
  <line x1="18" y1="112" x2="{width - 18}" y2="112" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="164" y1="112" x2="164" y2="156" stroke="{t['divider']}" stroke-width="1"/>
  {crosshair(164, 112, r=3.5, color=t['accent'], opacity="0.9")}

  <text x="18" y="130" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.8">
    YESTERDAY
  </text>
  <text x="18" y="152" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="16.5" font-weight="700">
    {format_tokens(yesterday_tokens)}
  </text>

  <text x="178" y="130" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.8">
    7D DAILY AVG
  </text>
  <text x="178" y="152" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="16.5" font-weight="700">
    {format_tokens(avg_7d)}
  </text>
</svg>
'''


def build_7d_svg(
    daily: dict[dt.date, int],
    today: dt.date,
    theme_name: str,
) -> str:
    """Arknights sharp chamfered Last 7 Days bar chart (328x168, 90-deg bars, zero gridline overlap)."""
    t = THEMES[theme_name]
    width = 328
    height = 168

    days = [today - dt.timedelta(days=i) for i in range(6, -1, -1)]
    vals = [daily.get(d, 0) for d in days]
    total_7d = sum(vals)
    max_val = max(vals) if vals else 0
    avg_val = total_7d / 7.0

    thresholds = compute_thresholds([v for v in vals if v > 0])

    chart_x = 18
    chart_w = width - 36
    chart_top = 58
    chart_bottom = 136
    chart_h = chart_bottom - chart_top
    slot_w = chart_w / 7.0
    bar_w = 22.0

    avg_line = ""
    if max_val > 0 and avg_val > 0:
        avg_y = chart_bottom - (avg_val / max_val) * chart_h
        avg_line = (
            f'<line x1="{chart_x}" y1="{avg_y:.1f}" x2="{chart_x + chart_w}" y2="{avg_y:.1f}" '
            f'stroke="{t["subtle"]}" stroke-opacity="0.35" stroke-width="1" stroke-dasharray="3 3"/>'
        )

    bar_nodes: list[str] = []
    label_nodes: list[str] = []
    for idx, (day, val) in enumerate(zip(days, vals)):
        cx = chart_x + idx * slot_w + slot_w / 2.0
        bx = cx - bar_w / 2.0
        if max_val > 0 and val > 0:
            bh = max(5.0, (val / max_val) * chart_h)
            lvl = level_for(val, thresholds)
            fill = t["accent"] if val == max_val else t["levels"][max(2, lvl)]
        else:
            bh = 3.0
            fill = t["levels"][0]
        by = chart_bottom - bh

        is_today = (day == today)
        day_lbl = "Today" if is_today else day.strftime("%m/%d")
        day_fill = t["accent"] if is_today else t["subtle"]
        val_lbl = format_tokens_compact(val) if val > 0 else "–"
        val_fill = t["title"] if (is_today or (val == max_val and val > 0)) else t["muted"]

        delay_ms = idx * 42
        bar_nodes.append(
            f'<rect class="bar-rise" style="animation-delay:{delay_ms}ms" x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{fill}">'
            f'<title>{day.isoformat()}: {format_tokens(val)} tokens</title></rect>'
        )
        label_nodes.append(
            f'<text class="lbl-in" style="animation-delay:{delay_ms + 80}ms" x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" fill="{val_fill}" '
            f'stroke="{t["bg"]}" stroke-width="3.5" stroke-linejoin="round" paint-order="stroke" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10" font-weight="600">{val_lbl}</text>'
            f'<text x="{cx:.1f}" y="{chart_bottom + 17:.1f}" text-anchor="middle" fill="{day_fill}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10" '
            f'font-weight="{"700" if is_today else "600"}">{day_lbl}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Last 7 Days AI Token Trend">
  <defs>
    <style>
      .sq-pulse {{ animation: w7Pulse 3.2s ease-in-out infinite; }}
      .bar-rise {{ transform-box: fill-box; transform-origin: center bottom; animation: w7BarUp 500ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      .lbl-in {{ animation: w7Fade 360ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      @keyframes w7Pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.32; }}
      }}
      @keyframes w7BarUp {{
        from {{ transform: scaleY(0.05); opacity: 0.4; }}
        to {{ transform: scaleY(1); opacity: 1; }}
      }}
      @keyframes w7Fade {{
        from {{ opacity: 0; }}
        to {{ opacity: 1; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .sq-pulse {{ animation: none; }}
        .bar-rise {{ animation: w7Fade 160ms ease-out both; transform: none; }}
        .lbl-in {{ animation: w7Fade 160ms ease-out both; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(width, height, tr=14, bl=10)}" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.1"/>
  <rect x="{width - 82}" y="0.5" width="68" height="2.2" fill="{t['accent']}"/>

  <!-- Header -->
  <rect class="sq-pulse" x="18" y="18" width="6" height="6" fill="{t['accent']}"/>
  <text x="30" y="25" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="14" font-weight="700" letter-spacing="0.2">
    Last 7 Days
  </text>
  <text x="{width - 20}" y="25.5" text-anchor="end" fill="{t['accent']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="16" font-weight="700">
    {format_tokens(total_7d)}
  </text>
  <line x1="18" y1="35" x2="{width - 18}" y2="35" stroke="{t['divider']}" stroke-width="1"/>

  <!-- Baseline & Average Guide -->
  <line x1="{chart_x}" y1="{chart_bottom + 0.5:.1f}" x2="{chart_x + chart_w}" y2="{chart_bottom + 0.5:.1f}" stroke="{t['border']}" stroke-width="1"/>
  {avg_line}

  <!-- Sharp 90-Degree Bars & Halo-Protected Labels -->
  {''.join(bar_nodes)}
  {''.join(label_nodes)}
</svg>
'''


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate AI Token Activity SVG heatmaps and summary cards.")
    parser.add_argument("--out-dir", default="dist", help="Output directory for SVGs.")
    args = parser.parse_args()

    hub_url = (os.environ.get("TOKEN_MONITOR_URL") or "").strip()
    secret = (os.environ.get("TOKEN_MONITOR_SECRET") or "").strip()
    if not hub_url or not secret:
        print("Error: TOKEN_MONITOR_URL and TOKEN_MONITOR_SECRET must be set.", file=sys.stderr)
        return 1

    data = fetch_history(hub_url, secret)
    daily = parse_daily_map(data)
    summary = data.get("summary") if isinstance(data.get("summary"), dict) else None
    today = dt.datetime.now(TZ_CN).date()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        (out_dir / f"token-heatmap-{theme_name}.svg").write_text(
            build_svg(daily, today, theme_name, summary), encoding="utf-8"
        )
        (out_dir / f"token-today-{theme_name}.svg").write_text(
            build_today_svg(daily, today, theme_name), encoding="utf-8"
        )
        (out_dir / f"token-7d-{theme_name}.svg").write_text(
            build_7d_svg(daily, today, theme_name), encoding="utf-8"
        )

    print(f"Generated Arknights v3 dark & light heatmaps + today/7d cards in {out_dir} ({len(daily)} active days).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
