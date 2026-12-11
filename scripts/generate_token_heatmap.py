#!/usr/bin/env python3
"""Generate dark & light Arknights PRTS v4 AI Token Activity & Arsenal SVGs from Token Monitor Hub."""

from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

TZ_CN = dt.timezone(dt.timedelta(hours=8))

THEMES = {
    "dark": {
        "bg": "#0F131A",
        "surface": "#131821",
        "border": "#334155",
        "divider": "#232D3D",
        "title": "#F4F8FC",
        "muted": "#DCE5F0",
        "subtle": "#9CB0C6",
        "accent": "#7CE3EE",
        "accent_inv": "#0C1219",
        "levels": ["#1B222E", "#1A326B", "#1E40AF", "#3B82F6", "#7CE3EE"],
        "segments": ["#7CE3EE", "#38BDF8", "#3B82F6", "#6366F1", "#475569"],
        "sheen": "#FFFFFF",
    },
    "light": {
        "bg": "#F7F9FC",
        "surface": "#FFFFFF",
        "border": "#CBD5E1",
        "divider": "#DCE4EE",
        "title": "#0F172A",
        "muted": "#1E293B",
        "subtle": "#475569",
        "accent": "#1E40AF",
        "accent_inv": "#F8FAFC",
        "levels": ["#E2E8F0", "#BAE6FD", "#7CE3EE", "#2563EB", "#1E40AF"],
        "segments": ["#1E40AF", "#2563EB", "#0284C7", "#6366F1", "#94A3B8"],
        "sheen": "#FFFFFF",
    },
}

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]

CLIENT_DISPLAY = {
    "antigravity": "Antigravity",
    "codex": "Codex",
    "hermes": "Hermes",
    "zcode": "ZCode",
    "dsh": "DSH",
    "workbuddy": "WorkBuddy",
    "claude": "Claude Code",
    "claude-code": "Claude Code",
    "opencode": "OpenCode",
    "cursor": "Cursor",
    "gemini": "Gemini CLI",
}

EFFORT_SUFFIX_RE = re.compile(r"-(low|medium|high|xhigh|max|minimal)$", re.IGNORECASE)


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


def format_count(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def format_hours(ms: int) -> str:
    if ms <= 0:
        return "0h"
    hrs = ms / 3_600_000.0
    if hrs >= 100:
        return f"{hrs:.1f}h"
    if hrs >= 10:
        return f"{hrs:.1f}h"
    return f"{hrs:.2f}h"


def normalize_model_name(raw: str) -> str:
    """Strip any private gateway/router prefixes and merge effort tier suffixes."""
    name = raw.strip().split("/")[-1].strip()
    if not name or name.lower() == "unknown":
        return ""
    name = EFFORT_SUFFIX_RE.sub("", name)
    if len(name) > 24:
        name = name[:23] + "…"
    return name


def normalize_client_name(raw: str) -> str:
    key = raw.strip().lower()
    if not key or key == "unknown":
        return ""
    if key in CLIENT_DISPLAY:
        return CLIENT_DISPLAY[key]
    return raw.strip().replace("-", " ").title()


def fetch_history(hub_url: str, secret: str) -> dict[str, Any]:
    url = hub_url.rstrip("/") + "/api/history"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {secret}",
            "Accept": "application/json",
            "User-Agent": "jinxh-02-token-heatmap/4.0",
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


def parse_arsenal_data(data: dict[str, Any]) -> dict[str, Any]:
    """Aggregate privacy-safe model & client token breakdown and telemetry stats (zero cost data)."""
    models: Counter[str] = Counter()
    clients: Counter[str] = Counter()
    total_active_ms = 0
    total_messages = 0

    for row in data.get("daily") or []:
        if not isinstance(row, dict):
            continue
        total_active_ms += max(0, int(round(float(row.get("activeTimeMs") or 0))))
        total_messages += max(0, int(round(float(row.get("messages") or 0))))

        pm = row.get("perModel") or {}
        if isinstance(pm, dict):
            for raw_k, val in pm.items():
                tok = val.get("tokens", 0) if isinstance(val, dict) else (val if isinstance(val, (int, float)) else 0)
                tok_i = max(0, int(round(float(tok or 0))))
                if tok_i <= 0:
                    continue
                norm = normalize_model_name(str(raw_k))
                if norm:
                    models[norm] += tok_i

        pc = row.get("perClient") or {}
        if isinstance(pc, dict):
            for raw_k, val in pc.items():
                tok = val.get("tokens", 0) if isinstance(val, dict) else (val if isinstance(val, (int, float)) else 0)
                tok_i = max(0, int(round(float(tok or 0))))
                if tok_i <= 0:
                    continue
                norm = normalize_client_name(str(raw_k))
                if norm:
                    clients[norm] += tok_i

    summary = data.get("summary") if isinstance(data.get("summary"), dict) else {}
    active_ms = int(round(float(summary.get("activeTimeMs") or total_active_ms)))
    messages = int(round(float(summary.get("messages") or total_messages)))
    longest_streak = int(summary.get("longestStreak") or 0)

    return {
        "models": models,
        "clients": clients,
        "active_ms": active_ms,
        "messages": messages,
        "longest_streak": longest_streak,
    }


def top_with_others(counter: Counter[str], top_n: int = 4) -> list[tuple[str, int, float]]:
    total = sum(counter.values())
    if total <= 0:
        return []
    ranked = counter.most_common()
    top = ranked[:top_n]
    rest = sum(v for _, v in ranked[top_n:])
    items: list[tuple[str, int, float]] = [(k, v, v * 100.0 / total) for k, v in top]
    if rest > 0 and (rest * 100.0 / total) >= 0.2:
        items.append(("Others", rest, rest * 100.0 / total))
    return items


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
    """52-week sharp square heatmap in Arknights PRTS v4 dossier style (880x228) with wave reveal & stroke draw."""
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

    # Group columns into 11 waves (5 cols each) for smooth left-to-right staggered illumination
    wave_groups: dict[int, list[str]] = {}
    for col in range(weeks):
        wg = col // 5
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
            wave_groups.setdefault(wg, []).append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                f'fill="{fill}"><title>{tip}</title></rect>'
            )

    wave_nodes = "".join(
        f'<g class="hm-wave" style="animation-delay:{40 + wg * 28}ms">{"".join(rects)}</g>'
        for wg, rects in sorted(wave_groups.items())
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
      .hm-frame {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: hmStroke 780ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .hm-bar {{ transform-box: fill-box; transform-origin: left center; animation: hmScaleX 500ms cubic-bezier(0.16, 1, 0.3, 1) 100ms both; }}
      .hm-wave {{ animation: hmWaveIn 360ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      @keyframes hmStroke {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes hmScaleX {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
      @keyframes hmWaveIn {{ from {{ opacity: 0.28; }} to {{ opacity: 1; }} }}
      @media (prefers-reduced-motion: reduce) {{
        .hm-frame {{ animation: none; stroke-dashoffset: 0; }}
        .hm-bar, .hm-wave {{ animation: none; opacity: 1; transform: none; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(width, height, tr=16, bl=12)}" fill="{t['bg']}" stroke="none"/>
  <polygon class="hm-frame" pathLength="100" points="{svg_chamfer(width, height, tr=16, bl=12)}" fill="none" stroke="{t['border']}" stroke-width="1.1"/>
  <rect class="hm-bar" x="0.5" y="0.5" width="110" height="2.2" fill="{t['accent']}"/>

  <!-- Header Dossier Index -->
  <rect x="20" y="20" width="38" height="16" fill="{t['accent']}"/>
  <text x="39" y="31.5" text-anchor="middle" fill="{t['accent_inv']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="9.5" font-weight="700">04-A</text>
  <text x="66" y="33" fill="{t['title']}" font-family="'Segoe UI',-apple-system,BlinkMacSystemFont,sans-serif" font-size="15.5" font-weight="700" letter-spacing="0.2">
    52-Week Activity Matrix
  </text>
  <text x="20" y="52" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">
    ACTIVITY_LOG // DAILY TOKEN DENSITY
  </text>

  <!-- Open Vertical-Divider Summary Strip -->
  {''.join(stat_nodes)}
  <line x1="20" y1="62" x2="{width - 20}" y2="62" stroke="{t['divider']}" stroke-width="1"/>

  <!-- Calendar Axis Labels -->
  {''.join(month_labels)}
  {''.join(dow_labels)}

  <!-- Sharp Square Heatmap Cells (Left-to-Right Wave Reveal) -->
  {wave_nodes}

  <!-- Footer Metadata & Sharp Legend -->
  <text x="24" y="213" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="600">
    UPDATED {updated_str}
  </text>
  {''.join(legend_items)}
</svg>
'''


def build_arsenal_svg(
    arsenal: dict[str, Any],
    theme_name: str,
) -> str:
    """PRTS v4 AI Arsenal Panel (880x202): Model & Client Segmented Distribution + Telemetry Metrics (zero cost data)."""
    t = THEMES[theme_name]
    width = 880
    height = 202
    mid_x = 440

    top_models = top_with_others(arsenal["models"], top_n=4)
    top_clients = top_with_others(arsenal["clients"], top_n=4)
    total_model_cnt = len(arsenal["models"])
    total_client_cnt = len(arsenal["clients"])

    stats = [
        ("ACTIVE TIME", format_hours(arsenal["active_ms"]), t["accent"]),
        ("MESSAGES", format_count(arsenal["messages"]), t["title"]),
        ("MAX STREAK", f"{arsenal['longest_streak']}d", t["title"]),
    ]
    col_w = 114
    strip_start_x = width - 20 - len(stats) * col_w
    stat_nodes: list[str] = []
    for idx, (lbl, val, val_fill) in enumerate(stats):
        sx = strip_start_x + idx * col_w
        if idx > 0:
            stat_nodes.append(
                f'<line x1="{sx - 12}" y1="22" x2="{sx - 12}" y2="52" stroke="{t["divider"]}" stroke-width="1"/>'
            )
        stat_nodes.append(
            f'<g transform="translate({sx}, 18)">'
            f'<text x="0" y="12" fill="{t["subtle"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" '
            f'font-size="9.8" font-weight="700" letter-spacing="0.7">{lbl}</text>'
            f'<text x="0" y="33" fill="{val_fill}" '
            f'font-family="\'Segoe UI\',-apple-system,sans-serif" '
            f'font-size="16" font-weight="700">{val}</text>'
            f'</g>'
        )

    def render_column(
        x0: int,
        col_width: int,
        header_lbl: str,
        count_tag: str,
        items: list[tuple[str, int, float]],
        base_delay: int,
    ) -> str:
        nodes: list[str] = [
            f'<text x="{x0}" y="80" fill="{t["subtle"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="9.8" font-weight="700" letter-spacing="0.9">{header_lbl}</text>',
            f'<text x="{x0 + col_width}" y="80" text-anchor="end" fill="{t["subtle"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="9.5" font-weight="600">{count_tag}</text>',
        ]

        bar_y = 89
        bar_h = 8
        gap_w = 2.0
        nodes.append(f'<rect x="{x0}" y="{bar_y}" width="{col_width}" height="{bar_h}" fill="{t["levels"][0]}"/>')

        if items:
            usable_w = col_width - gap_w * (len(items) - 1)
            cur_x = float(x0)
            for idx, (name, tok, pct) in enumerate(items):
                seg_color = t["segments"][min(idx, len(t["segments"]) - 1)]
                if idx == len(items) - 1:
                    seg_w = max(2.0, (x0 + col_width) - cur_x)
                else:
                    seg_w = max(4.0, usable_w * (pct / 100.0))
                    # Guard overflow
                    if cur_x + seg_w > x0 + col_width - 4:
                        seg_w = max(2.0, (x0 + col_width) - cur_x)
                delay = base_delay + idx * 35
                safe_name = html.escape(name)
                nodes.append(
                    f'<rect class="seg-grow" style="animation-delay:{delay}ms" x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{seg_color}">'
                    f'<title>{safe_name}: {format_tokens(tok)} ({pct:.1f}%)</title></rect>'
                )
                cur_x += seg_w + gap_w

            row_y0 = 116
            row_step = 17
            for idx, (name, tok, pct) in enumerate(items):
                ry = row_y0 + idx * row_step
                seg_color = t["segments"][min(idx, len(t["segments"]) - 1)]
                safe_name = html.escape(name)
                name_fill = t["title"] if idx == 0 else (t["muted"] if name != "Others" else t["subtle"])
                name_weight = "700" if idx == 0 else "600"
                pct_fill = t["accent"] if idx == 0 else t["subtle"]
                delay = base_delay + 50 + idx * 30
                nodes.append(
                    f'<g class="row-in" style="animation-delay:{delay}ms">'
                    f'<rect x="{x0}" y="{ry - 7.5:.1f}" width="6.5" height="6.5" fill="{seg_color}"/>'
                    f'<text x="{x0 + 13}" y="{ry:.1f}" fill="{name_fill}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="11" font-weight="{name_weight}">{safe_name}</text>'
                    f'<text x="{x0 + col_width - 54}" y="{ry:.1f}" text-anchor="end" fill="{t["muted"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="600">{format_tokens(tok)}</text>'
                    f'<text x="{x0 + col_width}" y="{ry:.1f}" text-anchor="end" fill="{pct_fill}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="700">{pct:.1f}%</text>'
                    f'</g>'
                )
        else:
            nodes.append(
                f'<text x="{x0}" y="122" fill="{t["subtle"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="11">NO TELEMETRY DATA</text>'
            )

        return "".join(nodes)

    left_col = render_column(20, 400, "TOP MODELS // BY TOKENS", f"{total_model_cnt} MODELS", top_models, base_delay=40)
    right_col = render_column(460, 400, "ACTIVE CLIENTS // WORKFLOW", f"{total_client_cnt} TOOLS", top_clients, base_delay=80)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="AI Arsenal Model and Client Matrix">
  <defs>
    <style>
      .ar-frame {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: arStroke 780ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .ar-bar {{ transform-box: fill-box; transform-origin: left center; animation: arScaleX 500ms cubic-bezier(0.16, 1, 0.3, 1) 100ms both; }}
      .seg-grow {{ transform-box: fill-box; transform-origin: left center; animation: arSeg 520ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      .row-in {{ animation: arRow 360ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      @keyframes arStroke {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes arScaleX {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
      @keyframes arSeg {{ from {{ transform: scaleX(0.18); opacity: 0.45; }} to {{ transform: scaleX(1); opacity: 1; }} }}
      @keyframes arRow {{ from {{ opacity: 0.35; transform: translateX(-3px); }} to {{ opacity: 1; transform: translateX(0); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .ar-frame {{ animation: none; stroke-dashoffset: 0; }}
        .ar-bar, .seg-grow, .row-in {{ animation: none; opacity: 1; transform: none; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(width, height, tr=16, bl=12)}" fill="{t['bg']}" stroke="none"/>
  <polygon class="ar-frame" pathLength="100" points="{svg_chamfer(width, height, tr=16, bl=12)}" fill="none" stroke="{t['border']}" stroke-width="1.1"/>
  <rect class="ar-bar" x="0.5" y="0.5" width="110" height="2.2" fill="{t['accent']}"/>

  <!-- Header Dossier Index -->
  <rect x="20" y="20" width="38" height="16" fill="{t['accent']}"/>
  <text x="39" y="31.5" text-anchor="middle" fill="{t['accent_inv']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="9.5" font-weight="700">04-B</text>
  <text x="66" y="33" fill="{t['title']}" font-family="'Segoe UI',-apple-system,BlinkMacSystemFont,sans-serif" font-size="15.5" font-weight="700" letter-spacing="0.2">
    AI Arsenal
  </text>
  <text x="20" y="52" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">
    MODEL &amp; CLIENT MATRIX // ALL-TIME TELEMETRY
  </text>

  <!-- Right Telemetry Strip -->
  {''.join(stat_nodes)}
  <line x1="20" y1="62" x2="{width - 20}" y2="62" stroke="{t['divider']}" stroke-width="1"/>

  <!-- Center Vertical Split + Crosshair -->
  <line x1="{mid_x}" y1="62" x2="{mid_x}" y2="{height - 14}" stroke="{t['divider']}" stroke-width="1"/>
  {crosshair(mid_x, 62, r=3.8, color=t['accent'], opacity="0.9")}

  {left_col}
  {right_col}
</svg>
'''


def build_today_svg(
    daily: dict[dt.date, int],
    today: dt.date,
    theme_name: str,
) -> str:
    """Arknights PRTS v4 chamfered Today's Tokens card (328x168) with stroke draw & progress sheen."""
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

    bar_clip_def = (
        f'<clipPath id="tdBarClip"><rect x="{bar_x}" y="{bar_y}" width="{fill_w:.1f}" height="{bar_h}"/></clipPath>'
        if fill_w > 0 else ""
    )
    bar_fill_node = (
        f'<rect class="prog-bar" x="{bar_x}" y="{bar_y}" width="{fill_w:.1f}" height="{bar_h}" fill="{t["accent"]}"/>'
        f'<g clip-path="url(#tdBarClip)"><rect class="bar-sheen" x="{bar_x - 42}" y="{bar_y}" width="42" height="{bar_h}" fill="{t["sheen"]}" fill-opacity="0.55"/></g>'
        f'<rect x="{tip_x:.1f}" y="{bar_y - 4}" width="2" height="{bar_h + 8}" fill="{t["title"]}"/>'
        if fill_w > 0 else ""
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Today AI Token Usage">
  <defs>
    {bar_clip_def}
    <style>
      .td-frame {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: tdStroke 740ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .sq-pulse {{ animation: tdPulse 3.0s ease-in-out infinite; }}
      .prog-bar {{ transform-box: fill-box; transform-origin: left center; animation: tdBarIn 560ms cubic-bezier(0.16, 1, 0.3, 1) 140ms both; }}
      .bar-sheen {{ animation: tdSheen 5.8s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      @keyframes tdStroke {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes tdPulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.28; }} }}
      @keyframes tdBarIn {{ from {{ transform: scaleX(0.06); opacity: 0.5; }} to {{ transform: scaleX(1); opacity: 1; }} }}
      @keyframes tdSheen {{
        0%, 68% {{ transform: translateX(0); opacity: 0; }}
        72% {{ opacity: 1; }}
        96% {{ transform: translateX(340px); opacity: 1; }}
        100% {{ transform: translateX(340px); opacity: 0; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .td-frame {{ animation: none; stroke-dashoffset: 0; }}
        .sq-pulse, .bar-sheen {{ animation: none; opacity: 0; }}
        .prog-bar {{ animation: none; opacity: 1; transform: none; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(width, height, tr=14, bl=10)}" fill="{t['bg']}" stroke="none"/>
  <polygon class="td-frame" pathLength="100" points="{svg_chamfer(width, height, tr=14, bl=10)}" fill="none" stroke="{t['border']}" stroke-width="1.1"/>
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
    """Arknights PRTS v4 chamfered Last 7 Days bar chart (328x168) with stroke draw & peak pulse cap."""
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
        is_peak = (max_val > 0 and val == max_val)
        if max_val > 0 and val > 0:
            bh = max(5.0, (val / max_val) * chart_h)
            lvl = level_for(val, thresholds)
            fill = t["accent"] if is_peak else t["levels"][max(2, lvl)]
        else:
            bh = 3.0
            fill = t["levels"][0]
        by = chart_bottom - bh

        is_today = (day == today)
        day_lbl = "Today" if is_today else day.strftime("%m/%d")
        day_fill = t["accent"] if is_today else t["subtle"]
        val_lbl = format_tokens_compact(val) if val > 0 else "–"
        val_fill = t["title"] if (is_today or is_peak) else t["muted"]

        delay_ms = 40 + idx * 32
        bar_nodes.append(
            f'<rect class="bar-rise" style="animation-delay:{delay_ms}ms" x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{fill}">'
            f'<title>{day.isoformat()}: {format_tokens(val)} tokens</title></rect>'
        )
        if is_peak:
            bar_nodes.append(
                f'<rect class="peak-cap" x="{bx:.1f}" y="{by - 2.5:.1f}" width="{bar_w:.1f}" height="2" fill="{t["title"]}"/>'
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
      .w7-frame {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: w7Stroke 740ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .sq-pulse {{ animation: w7Pulse 3.0s ease-in-out infinite; }}
      .peak-cap {{ animation: w7Pulse 2.6s ease-in-out infinite; }}
      .bar-rise {{ transform-box: fill-box; transform-origin: center bottom; animation: w7BarUp 500ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      .lbl-in {{ animation: w7Fade 360ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      @keyframes w7Stroke {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes w7Pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.28; }} }}
      @keyframes w7BarUp {{ from {{ transform: scaleY(0.18); opacity: 0.5; }} to {{ transform: scaleY(1); opacity: 1; }} }}
      @keyframes w7Fade {{ from {{ opacity: 0.35; }} to {{ opacity: 1; }} }}
      @media (prefers-reduced-motion: reduce) {{
        .w7-frame {{ animation: none; stroke-dashoffset: 0; }}
        .sq-pulse, .peak-cap {{ animation: none; opacity: 1; }}
        .bar-rise {{ animation: none; opacity: 1; transform: none; }}
        .lbl-in {{ animation: none; opacity: 1; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(width, height, tr=14, bl=10)}" fill="{t['bg']}" stroke="none"/>
  <polygon class="w7-frame" pathLength="100" points="{svg_chamfer(width, height, tr=14, bl=10)}" fill="none" stroke="{t['border']}" stroke-width="1.1"/>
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
    parser = argparse.ArgumentParser(description="Generate AI Token Activity & Arsenal SVGs.")
    parser.add_argument("--out-dir", default="dist", help="Output directory for SVGs.")
    args = parser.parse_args()

    hub_url = (os.environ.get("TOKEN_MONITOR_URL") or "").strip()
    secret = (os.environ.get("TOKEN_MONITOR_SECRET") or "").strip()
    if not hub_url or not secret:
        print("Error: TOKEN_MONITOR_URL and TOKEN_MONITOR_SECRET must be set.", file=sys.stderr)
        return 1

    data = fetch_history(hub_url, secret)
    daily = parse_daily_map(data)
    arsenal = parse_arsenal_data(data)
    summary = data.get("summary") if isinstance(data.get("summary"), dict) else None
    today = dt.datetime.now(TZ_CN).date()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        (out_dir / f"token-heatmap-{theme_name}.svg").write_text(
            build_svg(daily, today, theme_name, summary), encoding="utf-8"
        )
        (out_dir / f"token-arsenal-{theme_name}.svg").write_text(
            build_arsenal_svg(arsenal, theme_name), encoding="utf-8"
        )
        (out_dir / f"token-today-{theme_name}.svg").write_text(
            build_today_svg(daily, today, theme_name), encoding="utf-8"
        )
        (out_dir / f"token-7d-{theme_name}.svg").write_text(
            build_7d_svg(daily, today, theme_name), encoding="utf-8"
        )

    print(
        f"Generated Arknights PRTS v4 dark & light heatmaps + arsenal + today/7d cards in {out_dir} "
        f"({len(daily)} active days, {len(arsenal['models'])} models, {len(arsenal['clients'])} clients)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
