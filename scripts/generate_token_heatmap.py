#!/usr/bin/env python3
"""Generate dark & light AI Token Activity heatmap and summary SVGs from Token Monitor Hub."""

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

# High-contrast OC frost/obsidian palettes (WCAG AA+ >= 7:1 for all labels & metadata)
THEMES = {
    "dark": {
        "bg_start": "#11151C",
        "bg_mid": "#141922",
        "bg_end": "#18202D",
        "border": "#94A3B8",
        "border_opacity": "0.28",
        "divider": "#283344",
        "title": "#F1F5F9",
        "muted": "#C8D4E3",
        "subtle": "#9FB0C4",
        "accent": "#7CE3EE",
        "badge_bg": "#152A38",
        "badge_border": "#2E6075",
        "levels": ["#1D2430", "#1A326B", "#1E40AF", "#3B82F6", "#7CE3EE"],
    },
    "light": {
        "bg_start": "#F8FAFC",
        "bg_mid": "#F3F7FB",
        "bg_end": "#EAF1F8",
        "border": "#94A3B8",
        "border_opacity": "0.42",
        "divider": "#D4E0EC",
        "title": "#0F172A",
        "muted": "#334155",
        "subtle": "#475569",
        "accent": "#1E40AF",
        "badge_bg": "#E0F2FE",
        "badge_border": "#7DD3FC",
        "levels": ["#E2E8F0", "#BAE6FD", "#7CE3EE", "#2563EB", "#1E40AF"],
    },
}

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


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
            "User-Agent": "jinxh-02-token-heatmap/2.0",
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
    t = THEMES[theme_name]
    weeks = 53

    # Align grid so column 0 starts on a Sunday and the last column contains `today`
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

    # Layout metrics (880x228 for generous breathing room & crisp typography)
    width = 880
    height = 228
    grid_x = 56
    grid_y = 86
    cell = 12.1
    gap = 3.0
    pitch = cell + gap

    # Month labels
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

    # Day-of-week labels (Mon=row 1, Wed=row 3, Fri=row 5)
    dow_labels = []
    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        y = grid_y + row_idx * pitch + cell - 1.8
        dow_labels.append(
            f'<text x="{grid_x - 10}" y="{y:.1f}" text-anchor="end" fill="{t["subtle"]}" '
            f'font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11" font-weight="600">{label}</text>'
        )

    # Heatmap cells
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
                f'rx="2.6" fill="{fill}"><title>{tip}</title></rect>'
            )

    # Legend swatches (crisp, aligned bottom-right)
    legend_x = 736.0
    legend_y = 203.0
    legend_items = [
        f'<text x="{legend_x - 9:.1f}" y="{legend_y + 9.5:.1f}" text-anchor="end" '
        f'fill="{t["subtle"]}" font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11" font-weight="600">Less</text>'
    ]
    for i, color in enumerate(t["levels"]):
        lx = legend_x + i * 15.0
        legend_items.append(
            f'<rect x="{lx:.1f}" y="{legend_y:.1f}" width="11.5" height="11.5" rx="2.5" fill="{color}"/>'
        )
    legend_items.append(
        f'<text x="{legend_x + 5 * 15.0 + 6:.1f}" y="{legend_y + 9.5:.1f}" '
        f'fill="{t["subtle"]}" font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11" font-weight="600">More</text>'
    )

    # Open, divider-separated summary strip (top-right, no nested boxes)
    stats = [
        ("TOTAL", format_tokens(total_tokens), t["title"]),
        ("ACTIVE", f"{active_days}d", t["title"]),
        ("PEAK", format_tokens(peak_tokens), t["accent"]),
        ("STREAK", f"{streak}d", t["title"]),
    ]
    col_w = 96
    strip_start_x = width - 24 - len(stats) * col_w
    stat_nodes: list[str] = []
    for idx, (lbl, val, val_fill) in enumerate(stats):
        sx = strip_start_x + idx * col_w
        if idx > 0:
            stat_nodes.append(
                f'<line x1="{sx - 10}" y1="22" x2="{sx - 10}" y2="52" stroke="{t["divider"]}" stroke-width="1"/>'
            )
        stat_nodes.append(
            f'<g transform="translate({sx}, 19)">'
            f'<text x="0" y="12" fill="{t["subtle"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" '
            f'font-size="10.5" font-weight="600" letter-spacing="0.7">{lbl}</text>'
            f'<text x="0" y="33" fill="{val_fill}" '
            f'font-family="\'Segoe UI\',-apple-system,sans-serif" '
            f'font-size="16" font-weight="700">{val}</text>'
            f'</g>'
        )

    updated_str = dt.datetime.now(TZ_CN).strftime("%Y-%m-%d %H:%M UTC+8")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="AI Token Activity Heatmap">
  <defs>
    <linearGradient id="hm-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}"/>
      <stop offset="55%" stop-color="{t['bg_mid']}"/>
      <stop offset="100%" stop-color="{t['bg_end']}"/>
    </linearGradient>
    <linearGradient id="hm-top-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="50%" stop-color="#1E40AF"/>
      <stop offset="100%" stop-color="#1E40AF" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="hm-clip-{theme_name}">
      <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12"/>
    </clipPath>
    <style>
      .live-dot {{ animation: hmPulse 3.4s ease-in-out infinite; }}
      .grid-fade {{ animation: hmFade 560ms cubic-bezier(0.22, 1, 0.36, 1) both; }}
      @keyframes hmPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.38; }}
      }}
      @keyframes hmFade {{
        from {{ opacity: 0; }}
        to {{ opacity: 1; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .live-dot {{ animation: none; }}
        .grid-fade {{ animation: hmFade 160ms ease-out both; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#hm-clip-{theme_name})">
    <rect width="{width}" height="{height}" fill="url(#hm-bg-{theme_name})"/>
    <rect x="0" y="0" width="{width}" height="2.2" fill="url(#hm-top-{theme_name})" opacity="0.88"/>

    <!-- Header Title -->
    <circle class="live-dot" cx="28" cy="30" r="3.4" fill="{t['accent']}"/>
    <text x="41" y="35" fill="{t['title']}" font-family="'Segoe UI',-apple-system,BlinkMacSystemFont,sans-serif" font-size="16" font-weight="700" letter-spacing="0.2">
      AI Token Activity
    </text>
    <text x="25" y="53" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="600" letter-spacing="0.7">
      52-WEEK DAILY TRAFFIC
    </text>

    <!-- Open Divider-Separated Summary Strip -->
    {''.join(stat_nodes)}

    <!-- Calendar Axis Labels -->
    {''.join(month_labels)}
    {''.join(dow_labels)}

    <!-- Heatmap Cells -->
    <g class="grid-fade">
      {''.join(rects)}
    </g>

    <!-- Footer Metadata & Legend -->
    <text x="24" y="213" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="600">
      Updated {updated_str}
    </text>
    {''.join(legend_items)}
  </g>

  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="none" stroke="{t['border']}" stroke-opacity="{t['border_opacity']}" stroke-width="1.1"/>
</svg>
'''


def build_today_svg(
    daily: dict[dt.date, int],
    today: dt.date,
    theme_name: str,
) -> str:
    """Build crisp, un-nested left-flank card showing Today's Token Usage vs 7-day average."""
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
        badge_text_fill = t["muted"]
    elif avg_7d > 0:
        pct = int(round((today_tokens - avg_7d) * 100 / avg_7d))
        sign = "+" if pct >= 0 else ""
        badge_text = f"{sign}{pct}% VS 7D"
        badge_text_fill = t["accent"] if pct >= 0 else t["muted"]
    else:
        badge_text = "ACTIVE"
        badge_text_fill = t["accent"]

    bar_x = 20
    bar_y = 92
    bar_w = width - 40
    bar_h = 6.5
    ratio = (today_tokens / peak_7d) if peak_7d > 0 else 0.0
    fill_w = max(8.0, min(float(bar_w), bar_w * ratio)) if today_tokens > 0 else 0.0

    bar_fill_node = (
        f'<rect class="prog-bar" x="{bar_x}" y="{bar_y}" width="{fill_w:.1f}" height="{bar_h}" rx="3.25" fill="url(#td-bar-{theme_name})"/>'
        if fill_w > 0 else ""
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Today AI Token Usage">
  <defs>
    <linearGradient id="td-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}"/>
      <stop offset="55%" stop-color="{t['bg_mid']}"/>
      <stop offset="100%" stop-color="{t['bg_end']}"/>
    </linearGradient>
    <linearGradient id="td-top-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="65%" stop-color="#1E40AF"/>
      <stop offset="100%" stop-color="#1E40AF" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="td-bar-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#1E40AF"/>
      <stop offset="100%" stop-color="{t['accent']}"/>
    </linearGradient>
    <clipPath id="td-clip-{theme_name}">
      <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12"/>
    </clipPath>
    <style>
      .live-dot {{ animation: tdPulse 3.4s ease-in-out infinite; }}
      .prog-bar {{ transform-box: fill-box; transform-origin: left center; animation: tdBarIn 680ms cubic-bezier(0.22, 1, 0.36, 1) both; }}
      .metric-in {{ animation: tdRise 500ms cubic-bezier(0.22, 1, 0.36, 1) both; }}
      @keyframes tdPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.38; }}
      }}
      @keyframes tdBarIn {{
        from {{ transform: scaleX(0.08); opacity: 0.4; }}
        to {{ transform: scaleX(1); opacity: 1; }}
      }}
      @keyframes tdRise {{
        from {{ opacity: 0; transform: translateY(4px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .live-dot {{ animation: none; }}
        .prog-bar {{ animation: tdFadeOnly 160ms ease-out both; transform: none; }}
        .metric-in {{ animation: tdFadeOnly 160ms ease-out both; transform: none; }}
        @keyframes tdFadeOnly {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
      }}
    </style>
  </defs>

  <g clip-path="url(#td-clip-{theme_name})">
    <rect width="{width}" height="{height}" fill="url(#td-bg-{theme_name})"/>
    <rect x="0" y="0" width="{width}" height="2.2" fill="url(#td-top-{theme_name})" opacity="0.88"/>

    <!-- Header -->
    <circle class="live-dot" cx="24" cy="25" r="3.4" fill="{t['accent']}"/>
    <text x="35" y="30" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="14.5" font-weight="700" letter-spacing="0.15">
      Today's Tokens
    </text>
    <text x="{width - 20}" y="29" text-anchor="end" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="11" font-weight="600">
      {today.strftime('%m-%d')} UTC+8
    </text>

    <!-- Primary Metric + High-Contrast Delta Pill -->
    <text class="metric-in" x="20" y="76" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="33" font-weight="700" letter-spacing="-0.5">
      {format_tokens(today_tokens)}
    </text>
    <g transform="translate({width - 116}, 51)">
      <rect width="96" height="24" rx="7" fill="{t['badge_bg']}" stroke="{t['badge_border']}" stroke-width="1"/>
      <text x="48" y="15.8" text-anchor="middle" fill="{badge_text_fill}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="0.3">
        {badge_text}
      </text>
    </g>

    <!-- Progress vs 7D Peak -->
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="3.25" fill="{t['levels'][0]}"/>
    {bar_fill_node}

    <!-- Clean Divider-Separated Dual Metrics (No Nested Boxes) -->
    <line x1="20" y1="112" x2="{width - 20}" y2="112" stroke="{t['divider']}" stroke-width="1"/>
    <line x1="164" y1="120" x2="164" y2="154" stroke="{t['divider']}" stroke-width="1"/>

    <text x="20" y="130" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="600" letter-spacing="0.6">
      YESTERDAY
    </text>
    <text x="20" y="152" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="16.5" font-weight="700">
      {format_tokens(yesterday_tokens)}
    </text>

    <text x="180" y="130" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="600" letter-spacing="0.6">
      7D DAILY AVG
    </text>
    <text x="180" y="152" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="16.5" font-weight="700">
      {format_tokens(avg_7d)}
    </text>
  </g>

  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="none" stroke="{t['border']}" stroke-opacity="{t['border_opacity']}" stroke-width="1.1"/>
</svg>
'''


def build_7d_svg(
    daily: dict[dt.date, int],
    today: dt.date,
    theme_name: str,
) -> str:
    """Build clean right-flank 7-day trend chart with crisp labels and zero gridline collisions."""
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
    bar_w = 24.0

    # Average dashed guideline rendered underneath bars & halo-backed labels
    avg_line = ""
    if max_val > 0 and avg_val > 0:
        avg_y = chart_bottom - (avg_val / max_val) * chart_h
        avg_line = (
            f'<line x1="{chart_x}" y1="{avg_y:.1f}" x2="{chart_x + chart_w}" y2="{avg_y:.1f}" '
            f'stroke="{t["subtle"]}" stroke-opacity="0.34" stroke-width="1" stroke-dasharray="3 3"/>'
        )

    bar_nodes: list[str] = []
    label_nodes: list[str] = []
    for idx, (day, val) in enumerate(zip(days, vals)):
        cx = chart_x + idx * slot_w + slot_w / 2.0
        bx = cx - bar_w / 2.0
        if max_val > 0 and val > 0:
            bh = max(7.0, (val / max_val) * chart_h)
            lvl = level_for(val, thresholds)
            fill = t["accent"] if val == max_val else t["levels"][max(2, lvl)]
        else:
            bh = 4.0
            fill = t["levels"][0]
        by = chart_bottom - bh

        is_today = (day == today)
        day_lbl = "Today" if is_today else day.strftime("%m/%d")
        day_fill = t["accent"] if is_today else t["subtle"]
        val_lbl = format_tokens_compact(val) if val > 0 else "–"
        val_fill = t["title"] if (is_today or (val == max_val and val > 0)) else t["muted"]

        delay_ms = idx * 45
        bar_nodes.append(
            f'<rect class="bar-rise" style="animation-delay:{delay_ms}ms" x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4.5" fill="{fill}">'
            f'<title>{day.isoformat()}: {format_tokens(val)} tokens</title></rect>'
        )
        # Halo stroke matches card background so dashed avg line never slices through text
        label_nodes.append(
            f'<text class="lbl-in" style="animation-delay:{delay_ms + 90}ms" x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" fill="{val_fill}" '
            f'stroke="{t["bg_mid"]}" stroke-width="3.5" stroke-linejoin="round" paint-order="stroke" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10" font-weight="600">{val_lbl}</text>'
            f'<text x="{cx:.1f}" y="{chart_bottom + 17:.1f}" text-anchor="middle" fill="{day_fill}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10" '
            f'font-weight="{"700" if is_today else "600"}">{day_lbl}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Last 7 Days AI Token Trend">
  <defs>
    <linearGradient id="w7-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}"/>
      <stop offset="55%" stop-color="{t['bg_mid']}"/>
      <stop offset="100%" stop-color="{t['bg_end']}"/>
    </linearGradient>
    <linearGradient id="w7-top-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#1E40AF" stop-opacity="0"/>
      <stop offset="35%" stop-color="#1E40AF"/>
      <stop offset="100%" stop-color="{t['accent']}"/>
    </linearGradient>
    <clipPath id="w7-clip-{theme_name}">
      <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12"/>
    </clipPath>
    <style>
      .live-dot {{ animation: w7Pulse 3.4s ease-in-out infinite; }}
      .bar-rise {{ transform-box: fill-box; transform-origin: center bottom; animation: w7BarUp 560ms cubic-bezier(0.22, 1, 0.36, 1) both; }}
      .lbl-in {{ animation: w7Fade 400ms cubic-bezier(0.22, 1, 0.36, 1) both; }}
      @keyframes w7Pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.38; }}
      }}
      @keyframes w7BarUp {{
        from {{ transform: scaleY(0.05); opacity: 0.35; }}
        to {{ transform: scaleY(1); opacity: 1; }}
      }}
      @keyframes w7Fade {{
        from {{ opacity: 0; }}
        to {{ opacity: 1; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .live-dot {{ animation: none; }}
        .bar-rise {{ animation: w7Fade 160ms ease-out both; transform: none; }}
        .lbl-in {{ animation: w7Fade 160ms ease-out both; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#w7-clip-{theme_name})">
    <rect width="{width}" height="{height}" fill="url(#w7-bg-{theme_name})"/>
    <rect x="0" y="0" width="{width}" height="2.2" fill="url(#w7-top-{theme_name})" opacity="0.88"/>

    <!-- Clean Header (No redundant subtitle clutter) -->
    <circle class="live-dot" cx="24" cy="25" r="3.4" fill="{t['accent']}"/>
    <text x="35" y="30" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="14.5" font-weight="700" letter-spacing="0.15">
      Last 7 Days
    </text>
    <text x="{width - 20}" y="30" text-anchor="end" fill="{t['accent']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="16.5" font-weight="700">
      {format_tokens(total_7d)}
    </text>

    <!-- Baseline & Average Guide (Underneath Bars & Labels) -->
    <line x1="{chart_x}" y1="{chart_bottom + 0.5:.1f}" x2="{chart_x + chart_w}" y2="{chart_bottom + 0.5:.1f}" stroke="{t['divider']}" stroke-width="1"/>
    {avg_line}

    <!-- 7-Day Bars & Halo-Protected Labels -->
    {''.join(bar_nodes)}
    {''.join(label_nodes)}
  </g>

  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="none" stroke="{t['border']}" stroke-opacity="{t['border_opacity']}" stroke-width="1.1"/>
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

    print(f"Generated dark & light heatmaps + today/7d cards in {out_dir} ({len(daily)} active days).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
