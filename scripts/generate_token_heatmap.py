#!/usr/bin/env python3
"""Generate dark & light AI Token Activity heatmap SVGs from Token Monitor Hub."""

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
        "bg_start": "#111419",
        "bg_mid": "#14171C",
        "bg_end": "#181F2A",
        "border": "#8C96A3",
        "border_opacity": "0.24",
        "title": "#E9EEF2",
        "muted": "#8C96A3",
        "subtle": "#6E7887",
        "accent": "#7CE3EE",
        "stat_bg": "#1B212B",
        "stat_border": "#2B3442",
        "levels": ["#1C212A", "#182A59", "#1E40AF", "#2B7FFF", "#7CE3EE"],
    },
    "light": {
        "bg_start": "#F7FAFC",
        "bg_mid": "#F2F6FA",
        "bg_end": "#E8EFF6",
        "border": "#8C96A3",
        "border_opacity": "0.36",
        "title": "#14171C",
        "muted": "#57606A",
        "subtle": "#6E7781",
        "accent": "#1E40AF",
        "stat_bg": "#FFFFFF",
        "stat_border": "#D4DEE8",
        "levels": ["#E4EBF2", "#BEE7F3", "#7CE3EE", "#2563EB", "#1E40AF"],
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


def fetch_history(hub_url: str, secret: str) -> dict[str, Any]:
    url = hub_url.rstrip("/") + "/api/history"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {secret}",
            "Accept": "application/json",
            "User-Agent": "jinxh-02-token-heatmap/1.0",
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
    # Python weekday(): Mon=0..Sun=6 -> days since Sunday = (weekday + 1) % 7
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

    # Prefer authoritative streak from summary only if local calc is 0 and summary has positive
    if streak == 0 and summary_hint and int(summary_hint.get("currentStreak") or 0) > 0:
        streak = int(summary_hint["currentStreak"])

    # Layout metrics (880px wide to match profile banner 1:1)
    width = 880
    height = 220
    grid_x = 54
    grid_y = 82
    cell = 12.2
    gap = 3.0
    pitch = cell + gap

    # Month labels (placed on first column where month changes, avoiding crowded overlap)
    month_labels: list[str] = []
    last_month = None
    last_label_x = -999.0
    for col in range(weeks):
        col_date = start_sunday + dt.timedelta(weeks=col)
        # Pick the month of the first day in this week that is <= today
        if col_date > today:
            break
        if col_date.month != last_month:
            x = grid_x + col * pitch
            if x - last_label_x >= 34:
                month_labels.append(
                    f'<text x="{x:.1f}" y="{grid_y - 9:.1f}" fill="{t["subtle"]}" '
                    f'font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="10.5">'
                    f'{MONTH_NAMES[col_date.month - 1]}</text>'
                )
                last_label_x = x
            last_month = col_date.month

    # Day-of-week labels (Mon=row 1, Wed=row 3, Fri=row 5)
    dow_labels = []
    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        y = grid_y + row_idx * pitch + cell - 2.2
        dow_labels.append(
            f'<text x="{grid_x - 10}" y="{y:.1f}" text-anchor="end" fill="{t["subtle"]}" '
            f'font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="10">{label}</text>'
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

    # Legend swatches
    legend_x = 746.0
    legend_y = 197.0
    legend_items = [
        f'<text x="{legend_x - 8:.1f}" y="{legend_y + 9.2:.1f}" text-anchor="end" '
        f'fill="{t["subtle"]}" font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="10">Less</text>'
    ]
    for i, color in enumerate(t["levels"]):
        lx = legend_x + i * 14.5
        legend_items.append(
            f'<rect x="{lx:.1f}" y="{legend_y:.1f}" width="11" height="11" rx="2.4" fill="{color}"/>'
        )
    legend_items.append(
        f'<text x="{legend_x + 5 * 14.5 + 5:.1f}" y="{legend_y + 9.2:.1f}" '
        f'fill="{t["subtle"]}" font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="10">More</text>'
    )

    # Compact stat pills (top-right, restrained & scannable)
    stats = [
        ("TOTAL", format_tokens(total_tokens)),
        ("ACTIVE", f"{active_days}d"),
        ("PEAK", format_tokens(peak_tokens)),
        ("STREAK", f"{streak}d"),
    ]
    pill_w = 96
    pill_gap = 8
    pills_start_x = width - 22 - (len(stats) * pill_w + (len(stats) - 1) * pill_gap)
    pill_nodes: list[str] = []
    for idx, (lbl, val) in enumerate(stats):
        px = pills_start_x + idx * (pill_w + pill_gap)
        pill_nodes.append(
            f'<g transform="translate({px}, 18)">'
            f'<rect width="{pill_w}" height="36" rx="8" fill="{t["stat_bg"]}" '
            f'stroke="{t["stat_border"]}" stroke-width="1"/>'
            f'<text x="11" y="13" fill="{t["subtle"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" '
            f'font-size="8.5" letter-spacing="0.9">{lbl}</text>'
            f'<text x="11" y="29" fill="{t["title"]}" '
            f'font-family="\'Segoe UI\',-apple-system,sans-serif" '
            f'font-size="13.5" font-weight="600">{val}</text>'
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
  </defs>

  <g clip-path="url(#hm-clip-{theme_name})">
    <rect width="{width}" height="{height}" fill="url(#hm-bg-{theme_name})"/>
    <rect x="0" y="0" width="{width}" height="2" fill="url(#hm-top-{theme_name})" opacity="0.8"/>

    <!-- Header Title -->
    <circle cx="28" cy="29" r="3.2" fill="{t['accent']}"/>
    <text x="40" y="33" fill="{t['title']}" font-family="'Segoe UI',-apple-system,BlinkMacSystemFont,sans-serif" font-size="15" font-weight="600" letter-spacing="0.3">
      AI Token Activity
    </text>
    <text x="25" y="50" fill="{t['muted']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" letter-spacing="0.8">
      LAST 52 WEEKS · DAILY TOKEN TRAFFIC
    </text>

    <!-- Restrained Summary Stat Pills -->
    {''.join(pill_nodes)}

    <!-- Calendar Axis Labels -->
    {''.join(month_labels)}
    {''.join(dow_labels)}

    <!-- Heatmap Cells -->
    <g>
      {''.join(rects)}
    </g>

    <!-- Footer Metadata & Legend -->
    <text x="24" y="206" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="9.5">
      Updated {updated_str}
    </text>
    {''.join(legend_items)}
  </g>

  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="none" stroke="{t['border']}" stroke-opacity="{t['border_opacity']}" stroke-width="1.1"/>
</svg>
'''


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


def build_today_svg(
    daily: dict[dt.date, int],
    today: dt.date,
    theme_name: str,
) -> str:
    """Build compact left-flank card showing Today's Token Usage vs 7-day average."""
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
        badge_fill = t["stat_bg"]
        badge_text_fill = t["muted"]
    elif avg_7d > 0:
        pct = int(round((today_tokens - avg_7d) * 100 / avg_7d))
        sign = "+" if pct >= 0 else ""
        badge_text = f"{sign}{pct}% VS 7D"
        badge_fill = t["stat_bg"]
        badge_text_fill = t["accent"] if pct >= 0 else t["muted"]
    else:
        badge_text = "ACTIVE"
        badge_fill = t["stat_bg"]
        badge_text_fill = t["accent"]

    # Progress bar: Today vs 7-day peak (smooth visual indicator)
    bar_x = 20
    bar_y = 92
    bar_w = width - 40
    bar_h = 6
    ratio = (today_tokens / peak_7d) if peak_7d > 0 else 0.0
    fill_w = max(8.0, min(float(bar_w), bar_w * ratio)) if today_tokens > 0 else 0.0

    # Two bottom mini-stat boxes
    sub_y = 112
    sub_h = 40
    sub_gap = 10
    sub_w = (width - 40 - sub_gap) // 2
    sub_cards = [
        (20, "YESTERDAY", format_tokens(yesterday_tokens)),
        (20 + sub_w + sub_gap, "7D DAILY AVG", format_tokens(avg_7d)),
    ]
    sub_nodes = []
    for sx, lbl, val in sub_cards:
        sub_nodes.append(
            f'<g transform="translate({sx}, {sub_y})">'
            f'<rect width="{sub_w}" height="{sub_h}" rx="8" fill="{t["stat_bg"]}" '
            f'stroke="{t["stat_border"]}" stroke-width="1"/>'
            f'<text x="11" y="15" fill="{t["subtle"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" '
            f'font-size="8.5" letter-spacing="0.8">{lbl}</text>'
            f'<text x="11" y="32" fill="{t["title"]}" '
            f'font-family="\'Segoe UI\',-apple-system,sans-serif" '
            f'font-size="13.5" font-weight="600">{val}</text>'
            f'</g>'
        )

    bar_fill_node = (
        f'<rect x="{bar_x}" y="{bar_y}" width="{fill_w:.1f}" height="{bar_h}" rx="3" fill="url(#td-bar-{theme_name})"/>'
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
  </defs>

  <g clip-path="url(#td-clip-{theme_name})">
    <rect width="{width}" height="{height}" fill="url(#td-bg-{theme_name})"/>
    <rect x="0" y="0" width="{width}" height="2" fill="url(#td-top-{theme_name})" opacity="0.85"/>

    <!-- Header -->
    <circle cx="23" cy="25" r="3" fill="{t['accent']}"/>
    <text x="33" y="29" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="13.5" font-weight="600" letter-spacing="0.2">
      Today's Tokens
    </text>
    <text x="{width - 20}" y="28" text-anchor="end" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="9.5">
      {today.strftime('%m-%d')} UTC+8
    </text>

    <!-- Primary Metric + Delta Pill -->
    <text x="20" y="74" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="30" font-weight="700" letter-spacing="-0.4">
      {format_tokens(today_tokens)}
    </text>
    <g transform="translate({width - 108}, 52)">
      <rect width="88" height="22" rx="6" fill="{badge_fill}" stroke="{t['stat_border']}" stroke-width="1"/>
      <text x="44" y="14.5" text-anchor="middle" fill="{badge_text_fill}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="9" font-weight="600" letter-spacing="0.4">
        {badge_text}
      </text>
    </g>

    <!-- Progress vs 7D Peak -->
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="3" fill="{t['levels'][0]}"/>
    {bar_fill_node}

    <!-- Sub Metrics -->
    {''.join(sub_nodes)}
  </g>

  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="none" stroke="{t['border']}" stroke-opacity="{t['border_opacity']}" stroke-width="1.1"/>
</svg>
'''


def build_7d_svg(
    daily: dict[dt.date, int],
    today: dt.date,
    theme_name: str,
) -> str:
    """Build compact right-flank card showing Last 7 Days Token Trend bar chart."""
    t = THEMES[theme_name]
    width = 328
    height = 168

    days = [today - dt.timedelta(days=i) for i in range(6, -1, -1)]
    vals = [daily.get(d, 0) for d in days]
    total_7d = sum(vals)
    max_val = max(vals) if vals else 0
    avg_val = total_7d / 7.0

    thresholds = compute_thresholds([v for v in vals if v > 0])

    chart_x = 22
    chart_w = width - 44
    chart_top = 64
    chart_bottom = 136
    chart_h = chart_bottom - chart_top
    slot_w = chart_w / 7.0
    bar_w = 24.0

    # Average dashed guideline
    avg_line = ""
    if max_val > 0 and avg_val > 0:
        avg_y = chart_bottom - (avg_val / max_val) * chart_h
        avg_line = (
            f'<line x1="{chart_x - 2}" y1="{avg_y:.1f}" x2="{chart_x + chart_w + 2}" y2="{avg_y:.1f}" '
            f'stroke="{t["muted"]}" stroke-opacity="0.32" stroke-width="1" stroke-dasharray="3 3"/>'
        )

    bar_nodes: list[str] = []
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
        val_fill = t["title"] if (val == max_val and val > 0) else t["muted"]

        bar_nodes.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4.5" fill="{fill}">'
            f'<title>{day.isoformat()}: {format_tokens(val)} tokens</title></rect>'
            f'<text x="{cx:.1f}" y="{by - 5:.1f}" text-anchor="middle" fill="{val_fill}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="8.5">{val_lbl}</text>'
            f'<text x="{cx:.1f}" y="{chart_bottom + 16:.1f}" text-anchor="middle" fill="{day_fill}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="8.5" '
            f'font-weight="{"600" if is_today else "400"}">{day_lbl}</text>'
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
  </defs>

  <g clip-path="url(#w7-clip-{theme_name})">
    <rect width="{width}" height="{height}" fill="url(#w7-bg-{theme_name})"/>
    <rect x="0" y="0" width="{width}" height="2" fill="url(#w7-top-{theme_name})" opacity="0.85"/>

    <!-- Header -->
    <circle cx="23" cy="25" r="3" fill="{t['accent']}"/>
    <text x="33" y="29" fill="{t['title']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="13.5" font-weight="600" letter-spacing="0.2">
      Last 7 Days
    </text>
    <text x="{width - 20}" y="29" text-anchor="end" fill="{t['accent']}" font-family="'Segoe UI',-apple-system,sans-serif" font-size="15" font-weight="700">
      {format_tokens(total_7d)}
    </text>
    <text x="20" y="44" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="8.5" letter-spacing="0.8">
      DAILY TRAFFIC · 7D ROLLING WINDOW
    </text>

    <!-- Baseline & Average Guide -->
    <line x1="{chart_x - 2}" y1="{chart_bottom + 0.5:.1f}" x2="{chart_x + chart_w + 2}" y2="{chart_bottom + 0.5:.1f}" stroke="{t['stat_border']}" stroke-width="1"/>
    {avg_line}

    <!-- 7-Day Bars -->
    {''.join(bar_nodes)}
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
