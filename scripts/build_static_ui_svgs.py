#!/usr/bin/env python3
"""Generate cohesive Midnight Precision Lab static SVGs for jinxh-02 GitHub Profile."""

from __future__ import annotations

from pathlib import Path

THEMES = {
    "dark": {
        "bg_start": "#11151C",
        "bg_mid": "#141922",
        "bg_end": "#18202D",
        "border": "#94A3B8",
        "border_opacity": "0.28",
        "divider": "#283548",
        "title": "#F1F5F9",
        "body": "#E2EAF3",
        "subtle": "#9FB0C4",
        "accent": "#7CE3EE",
        "lapis": "#2563EB",
        "lapis_deep": "#1E40AF",
        "chip_bg": "#1A2230",
        "chip_border": "#304056",
        "chip_accent_bg": "#14293D",
        "chip_accent_border": "#316A85",
        "trace": "#7CE3EE",
        "trace_opacity": "0.17",
    },
    "light": {
        "bg_start": "#F8FAFC",
        "bg_mid": "#F3F7FB",
        "bg_end": "#EAF1F8",
        "border": "#94A3B8",
        "border_opacity": "0.42",
        "divider": "#D3DFEC",
        "title": "#0F172A",
        "body": "#1E293B",
        "subtle": "#475569",
        "accent": "#1E40AF",
        "lapis": "#2563EB",
        "lapis_deep": "#1E40AF",
        "chip_bg": "#FFFFFF",
        "chip_border": "#CBD8E6",
        "chip_accent_bg": "#EBF4FF",
        "chip_accent_border": "#7DB8FA",
        "trace": "#1E40AF",
        "trace_opacity": "0.13",
    },
}


def build_profile_spec_svg(theme_name: str) -> str:
    """Hardware Engineer Spec Plate replacing the default GitHub markdown code block."""
    t = THEMES[theme_name]
    w, h = 880, 128
    split_x = 468

    rows = [
        (24, 19, "ROLE", "Hardware Engineer · 医疗电子 &amp; 消费电子", True),
        (split_x + 22, 19, "OFFLINE", "Photography · Gaming · ACG", False),
        (24, 73, "HARDWARE &amp; EDA", "STM32 · ESP32 · Cadence · PADS · KiCad · JLCEDA", False),
        (split_x + 22, 73, "SOFTWARE &amp; AI", "C · Python · MATLAB · Data Analysis · AI &amp; 3D Print", False),
    ]

    cells = []
    for x, y, lbl, val, is_accent in rows:
        lbl_fill = t["accent"] if is_accent else t["subtle"]
        cells.append(
            f'<g transform="translate({x}, {y})">'
            f'<text x="0" y="12" fill="{lbl_fill}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" '
            f'font-size="10.5" font-weight="700" letter-spacing="0.8">{lbl}</text>'
            f'<text x="0" y="34" fill="{t["title"]}" font-family="\'Segoe UI\',\'Microsoft YaHei\',-apple-system,sans-serif" '
            f'font-size="14" font-weight="600">{val}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="jinxh-02 Hardware Engineer Specification">
  <defs>
    <linearGradient id="sp-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}"/>
      <stop offset="55%" stop-color="{t['bg_mid']}"/>
      <stop offset="100%" stop-color="{t['bg_end']}"/>
    </linearGradient>
    <linearGradient id="sp-top-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="48%" stop-color="{t['lapis_deep']}"/>
      <stop offset="100%" stop-color="{t['lapis_deep']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="sp-clip-{theme_name}">
      <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12"/>
    </clipPath>
    <style>
      .pulse-dot {{ animation: spPulse 3.6s ease-in-out infinite; }}
      @keyframes spPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.36; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .pulse-dot {{ animation: none; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#sp-clip-{theme_name})">
    <rect width="{w}" height="{h}" fill="url(#sp-bg-{theme_name})"/>
    <rect x="0" y="0" width="{w}" height="2.2" fill="url(#sp-top-{theme_name})" opacity="0.9"/>

    <!-- Subtle PCB 45-degree trace & via motif -->
    <g fill="none" stroke="{t['trace']}" stroke-opacity="{t['trace_opacity']}" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M 762 0 L 762 18 L 780 36 L 832 36"/>
      <path d="M 786 0 L 786 12 L 798 24 L 848 24"/>
      <circle cx="836" cy="36" r="3.2"/>
      <circle cx="852" cy="24" r="2.6"/>
      <path d="M 880 96 L 846 96 L 830 112 L 830 128"/>
      <circle cx="846" cy="96" r="2.8"/>
    </g>

    <!-- Subtle live pulse dot top-right -->
    <circle class="pulse-dot" cx="856" cy="18" r="3" fill="{t['accent']}"/>

    <!-- Clean Hairline 2x2 Matrix Dividers -->
    <line x1="24" y1="64" x2="{w - 24}" y2="64" stroke="{t['divider']}" stroke-width="1"/>
    <line x1="{split_x}" y1="18" x2="{split_x}" y2="{h - 18}" stroke="{t['divider']}" stroke-width="1"/>

    <!-- 2x2 Spec Content (instant full contrast, no opacity fade delay) -->
    {''.join(cells)}
  </g>

  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="12" fill="none" stroke="{t['border']}" stroke-opacity="{t['border_opacity']}" stroke-width="1.1"/>
</svg>
'''


def build_tech_stack_svg(theme_name: str) -> str:
    """Compact 3-group Equipment & Stack matrix sized (540x164) to align cleanly beside the OC portrait."""
    t = THEMES[theme_name]
    w, h = 540, 164

    icon_chip = (
        f'<g transform="translate(0, -1)" fill="none" stroke="{t["accent"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">'
        f'<rect x="3.5" y="3.5" width="7" height="7" rx="1.4"/>'
        f'<path d="M5.5 1.2v2.3M8.5 1.2v2.3M5.5 10.5v2.3M8.5 10.5v2.3M1.2 5.5h2.3M1.2 8.5h2.3M10.5 5.5h2.3M10.5 8.5h2.3"/>'
        f'</g>'
    )
    icon_wave = (
        f'<g transform="translate(0, -1)" fill="none" stroke="{t["accent"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M1.2 7.5h2.4l1.6-4.2 2.4 7.6 1.8-4.8 1.2 1.4h2.2"/>'
        f'</g>'
    )
    icon_spark = (
        f'<g transform="translate(0, -1)" fill="none" stroke="{t["accent"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M7 1.3L8.5 5.5L12.7 7L8.5 8.5L7 12.7L5.5 8.5L1.3 7L5.5 5.5Z"/>'
        f'</g>'
    )

    groups = [
        ("HARDWARE &amp; EDA", icon_chip, [
            ("STM32", True, 56), ("ESP32", True, 56), ("Cadence", False, 70),
            ("PADS", False, 50), ("KiCad", False, 56), ("JLCEDA", False, 64),
        ]),
        ("CODE &amp; DATA", icon_wave, [
            ("C", False, 38), ("Python", True, 64), ("MATLAB", False, 68),
            ("Data Analysis", True, 108), ("3D Printing", False, 94),
        ]),
        ("AI &amp; CRAFT", icon_spark, [
            ("AI Agents &amp; MCP", True, 124), ("AI Image Gen", True, 102),
            ("AI Design &amp; Ops", False, 118), ("Photography", False, 98),
        ]),
    ]

    group_tops = [12, 63, 114]
    nodes = []

    for idx, ((title, icon, items), y) in enumerate(zip(groups, group_tops)):
        if idx > 0:
            nodes.append(
                f'<line x1="16" y1="{y - 6}" x2="{w - 16}" y2="{y - 6}" stroke="{t["divider"]}" stroke-width="1"/>'
            )
        nodes.append(
            f'<g transform="translate(16, {y})">'
            f'{icon}'
            f'<text x="19" y="9.8" fill="{t["subtle"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" '
            f'font-size="9.8" font-weight="700" letter-spacing="0.75">{title}</text>'
            f'</g>'
        )

        cx = 16
        cy = y + 15
        for label, highlighted, chip_w in items:
            bg = t["chip_accent_bg"] if highlighted else t["chip_bg"]
            bd = t["chip_accent_border"] if highlighted else t["chip_border"]
            fg = t["accent"] if highlighted else t["body"]
            nodes.append(
                f'<g transform="translate({cx}, {cy})">'
                f'<rect width="{chip_w}" height="24" rx="6" fill="{bg}" stroke="{bd}" stroke-width="1"/>'
                f'<text x="{chip_w / 2:.1f}" y="15.8" text-anchor="middle" fill="{fg}" '
                f'font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11.5" font-weight="600">{label}</text>'
                f'</g>'
            )
            cx += chip_w + 7

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Tech Stack and Playground">
  <defs>
    <linearGradient id="ts-bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg_start']}"/>
      <stop offset="55%" stop-color="{t['bg_mid']}"/>
      <stop offset="100%" stop-color="{t['bg_end']}"/>
    </linearGradient>
    <linearGradient id="ts-top-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="55%" stop-color="{t['lapis_deep']}"/>
      <stop offset="100%" stop-color="{t['lapis_deep']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="ts-clip-{theme_name}">
      <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#ts-clip-{theme_name})">
    <rect width="{w}" height="{h}" fill="url(#ts-bg-{theme_name})"/>
    <rect x="0" y="0" width="{w}" height="2.2" fill="url(#ts-top-{theme_name})" opacity="0.88"/>

    <!-- Subtle PCB trace accent top-right -->
    <g fill="none" stroke="{t['trace']}" stroke-opacity="{t['trace_opacity']}" stroke-width="1.2" stroke-linecap="round">
      <path d="M 540 34 L 502 34 L 486 18 L 486 0"/>
      <circle cx="502" cy="34" r="2.6"/>
    </g>

    {''.join(nodes)}
  </g>

  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="12" fill="none" stroke="{t['border']}" stroke-opacity="{t['border_opacity']}" stroke-width="1.1"/>
</svg>
'''


def build_divider_svg(theme_name: str) -> str:
    """Minimal PCB trace + central cyan diamond node section divider."""
    t = THEMES[theme_name]
    w, h = 880, 18
    cy = 9
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="presentation">
  <defs>
    <linearGradient id="dv-l-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['divider']}" stop-opacity="0"/>
      <stop offset="65%" stop-color="{t['lapis']}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0.92"/>
    </linearGradient>
    <linearGradient id="dv-r-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.92"/>
      <stop offset="35%" stop-color="{t['lapis']}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="{t['divider']}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <line x1="16" y1="{cy}" x2="424" y2="{cy}" stroke="url(#dv-l-{theme_name})" stroke-width="1.2"/>
  <line x1="456" y1="{cy}" x2="864" y2="{cy}" stroke="url(#dv-r-{theme_name})" stroke-width="1.2"/>
  <circle cx="424" cy="{cy}" r="2.3" fill="none" stroke="{t['accent']}" stroke-opacity="0.82" stroke-width="1.2"/>
  <circle cx="456" cy="{cy}" r="2.3" fill="none" stroke="{t['accent']}" stroke-opacity="0.82" stroke-width="1.2"/>
  <polygon points="440,3.8 445.2,9 440,14.2 434.8,9" fill="{t['accent']}" fill-opacity="0.95"/>
</svg>
'''


def main() -> int:
    out_dir = Path(r"g:\11_github-personal-page\jinxh-02\assets")
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (out_dir / f"profile-card-{theme}.svg").write_text(build_profile_spec_svg(theme), encoding="utf-8")
        (out_dir / f"tech-stack-{theme}.svg").write_text(build_tech_stack_svg(theme), encoding="utf-8")
        (out_dir / f"divider-{theme}.svg").write_text(build_divider_svg(theme), encoding="utf-8")
    print(f"Generated 6 polished v2 static UI SVGs in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
