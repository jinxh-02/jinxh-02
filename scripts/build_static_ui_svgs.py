#!/usr/bin/env python3
"""Generate cohesive Arknights PRTS v4 Motion & Tactical Linework static SVGs (dark & light) for jinxh-02."""

from __future__ import annotations

from pathlib import Path

THEMES = {
    "dark": {
        "bg": "#0F131A",
        "surface": "#131821",
        "hi_bg": "#132331",
        "border": "#334155",
        "divider": "#232D3D",
        "title": "#F4F8FC",
        "body": "#DCE5F0",
        "subtle": "#9CB0C6",
        "accent": "#7CE3EE",
        "accent_soft": "#38BDF8",
        "accent_inv": "#0C1219",
        "rose": "#F0A8D0",
        "sheen": "#FFFFFF",
    },
    "light": {
        "bg": "#F7F9FC",
        "surface": "#FFFFFF",
        "hi_bg": "#EBF4FF",
        "border": "#CBD5E1",
        "divider": "#DCE4EE",
        "title": "#0F172A",
        "body": "#1E293B",
        "subtle": "#475569",
        "accent": "#1E40AF",
        "accent_soft": "#2563EB",
        "accent_inv": "#F8FAFC",
        "rose": "#9333EA",
        "sheen": "#1E40AF",
    },
}


def svg_chamfer(w: int, h: int, tr: int = 16, bl: int = 12) -> str:
    return f"0.5,0.5 {w - tr},0.5 {w - 0.5},{tr} {w - 0.5},{h - 0.5} {bl},{h - 0.5} 0.5,{h - bl}"


def animated_slashes(
    clip_id: str,
    x: float,
    y: float,
    count: int = 6,
    step: float = 6.0,
    h: float = 8.0,
    color: str = "#7CE3EE",
    opacity: str = "0.6",
    cls: str = "slash-flow",
) -> tuple[str, str]:
    """Return (clipPath_def, animated_slashes_group) with seamless conveyor motion."""
    clip_w = count * step + h
    clip_def = (
        f'<clipPath id="{clip_id}">'
        f'<rect x="{x:.1f}" y="{y - 1:.1f}" width="{clip_w:.1f}" height="{h + 2:.1f}"/>'
        f'</clipPath>'
    )
    lines = "".join(
        f'<line x1="{x + i * step:.1f}" y1="{y + h:.1f}" x2="{x + i * step + h:.1f}" y2="{y:.1f}" '
        f'stroke="{color}" stroke-opacity="{opacity}" stroke-width="1.2"/>'
        for i in range(-2, count + 2)
    )
    group = f'<g clip-path="url(#{clip_id})"><g class="{cls}">{lines}</g></g>'
    return clip_def, group


def crosshair(cx: float, cy: float, r: float = 4.0, color: str = "#7CE3EE", opacity: str = "0.9") -> str:
    return (
        f'<line x1="{cx - r:.1f}" y1="{cy:.1f}" x2="{cx + r:.1f}" y2="{cy:.1f}" stroke="{color}" stroke-opacity="{opacity}" stroke-width="1"/>'
        f'<line x1="{cx:.1f}" y1="{cy - r:.1f}" x2="{cx:.1f}" y2="{cy + r:.1f}" stroke="{color}" stroke-opacity="{opacity}" stroke-width="1"/>'
    )


def four_point_star(cx: float, cy: float, r_outer: float, r_inner: float, fill: str, cls: str = "") -> str:
    pts = [
        (cx, cy - r_outer),
        (cx + r_inner, cy - r_inner),
        (cx + r_outer, cy),
        (cx + r_inner, cy + r_inner),
        (cx, cy + r_outer),
        (cx - r_inner, cy + r_inner),
        (cx - r_outer, cy),
        (cx - r_inner, cy - r_inner),
    ]
    pts_str = " ".join(f"{px:.2f},{py:.2f}" for px, py in pts)
    cls_attr = f' class="{cls}"' if cls else ""
    return f'<polygon{cls_attr} points="{pts_str}" fill="{fill}"/>'


def build_section_header_svg(
    theme_name: str,
    width: int,
    height: int,
    index_code: str,
    title: str,
    subtitle: str = "",
    status_tag: str = "",
    show_pulse: bool = False,
) -> str:
    """PRTS-style numbered section header bar with line-draw entrance & subtle live marker."""
    t = THEMES[theme_name]
    cy = height / 2.0
    plain_title = title.replace("&amp;", "&")
    sub_node = ""
    if subtitle:
        # Compute clean starting position after title (using visual character count)
        title_end_x = 42 + len(plain_title) * 7.6 + 10
        sub_node = (
            f'<text x="{title_end_x:.1f}" y="{cy + 4.2:.1f}" fill="{t["subtle"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="10" font-weight="600" letter-spacing="0.9">// {subtitle}</text>'
        )
        line_start_x = title_end_x + (len(subtitle) + 3) * 6.8 + 16
    else:
        line_start_x = 42 + len(plain_title) * 7.6 + 16

    right_node = ""
    if status_tag:
        tag_w = len(status_tag) * 6.4 + (20 if show_pulse else 10)
        line_end_x = width - tag_w - 14
        pulse_rect = (
            f'<rect class="sq-pulse" x="{width - 10}" y="{cy - 3:.1f}" width="6" height="6" fill="{t["accent"]}"/>'
            if show_pulse else ""
        )
        right_node = (
            f'<text x="{width - (16 if show_pulse else 4)}" y="{cy + 3.5:.1f}" text-anchor="end" fill="{t["subtle"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="9.5" font-weight="700" letter-spacing="0.8">{status_tag}</text>'
            f'{pulse_rect}'
        )
    else:
        line_end_x = width - 48
        right_node = "".join(
            f'<line x1="{width - 40 + i * 6:.1f}" y1="{cy + 3.5:.1f}" x2="{width - 33 + i * 6:.1f}" y2="{cy - 3.5:.1f}" '
            f'stroke="{t["accent"]}" stroke-opacity="0.58" stroke-width="1.2"/>'
            for i in range(6)
        )

    line_start_x = min(line_start_x, line_end_x - 24)
    accent_seg = min(line_start_x + 28, line_end_x)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{title}">
  <defs>
    <style>
      .hdr-line {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: hdrDraw 560ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .hdr-in {{ animation: hdrFade 320ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      .sq-pulse {{ animation: hdrBlink 2.8s ease-in-out infinite; }}
      @keyframes hdrDraw {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes hdrFade {{ from {{ opacity: 0.55; transform: translateX(-3px); }} to {{ opacity: 1; transform: translateX(0); }} }}
      @keyframes hdrBlink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
      @media (prefers-reduced-motion: reduce) {{
        .hdr-line {{ animation: none; stroke-dashoffset: 0; }}
        .hdr-in {{ animation: none; opacity: 1; transform: none; }}
        .sq-pulse {{ animation: none; }}
      }}
    </style>
  </defs>

  <g class="hdr-in">
    <polygon points="0,{cy - 8:.1f} 24,{cy - 8:.1f} 28,{cy - 4:.1f} 28,{cy + 8:.1f} 0,{cy + 8:.1f}" fill="{t['accent']}"/>
    <text x="13" y="{cy + 3.8:.1f}" text-anchor="middle" fill="{t['accent_inv']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700">{index_code}</text>
    <text x="38" y="{cy + 4.8:.1f}" fill="{t['title']}" font-family="'Segoe UI',-apple-system,BlinkMacSystemFont,sans-serif" font-size="14.5" font-weight="700" letter-spacing="0.4">{title}</text>
    {sub_node}
  </g>

  <line class="hdr-line" pathLength="100" x1="{line_start_x:.1f}" y1="{cy:.1f}" x2="{line_end_x:.1f}" y2="{cy:.1f}" stroke="{t['divider']}" stroke-width="1"/>
  <line class="hdr-line" pathLength="100" x1="{line_start_x:.1f}" y1="{cy:.1f}" x2="{accent_seg:.1f}" y2="{cy:.1f}" stroke="{t['accent']}" stroke-opacity="0.85" stroke-width="1.4"/>
  {crosshair(line_start_x, cy, r=3.0, color=t['accent'], opacity="0.9")}
  {right_node}
</svg>
'''


def build_terminal_ticker_svg(theme_name: str) -> str:
    """PRTS Terminal Typewriter Ticker (880x36) cycling 4 real status lines via pure SVG CSS."""
    t = THEMES[theme_name]
    w, h = 880, 36
    lines = [
        ("01/04", "Hardware Engineer (Medical &amp; Consumer) // Schematic, PCB &amp; Embedded"),
        ("02/04", "Tinkering with STM32, ESP32, Python, MATLAB &amp; 3D Printing"),
        ("03/04", "Exploring AI Image Generation, Visual Design &amp; Agent Workflows"),
        ("04/04", "Off-duty: Photography, Gaming, ACG &amp; Endless Curiosity"),
    ]
    text_x = 126
    clip_w = 640

    clip_defs: list[str] = []
    line_nodes: list[str] = []
    idx_nodes: list[str] = []
    prog_nodes: list[str] = []

    for i, (code, msg) in enumerate(lines):
        clip_defs.append(
            f'<clipPath id="tk-clip-{i}">'
            f'<rect class="tk-reveal tk-r{i}" x="{text_x}" y="0" width="{clip_w}" height="{h}"/>'
            f'</clipPath>'
        )
        line_nodes.append(
            f'<g clip-path="url(#tk-clip-{i})">'
            f'<text class="tk-txt tk-t{i}" x="{text_x}" y="22.2" fill="{t["body"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="11.5" font-weight="600" letter-spacing="0.2">{msg}</text>'
            f'</g>'
        )
        idx_nodes.append(
            f'<text class="tk-idx tk-i{i}" x="{w - 58}" y="22" text-anchor="end" fill="{t["subtle"]}" '
            f'font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="9.8" font-weight="700">{code}</text>'
        )
        px = w - 48 + i * 8
        prog_nodes.append(
            f'<rect x="{px}" y="15" width="5" height="6" fill="{t["divider"]}"/>'
            f'<rect class="tk-idx tk-i{i}" x="{px}" y="15" width="5" height="6" fill="{t["accent"]}"/>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="PRTS Terminal Status Ticker">
  <defs>
    {''.join(clip_defs)}
    <style>
      .tk-frame {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: tkStroke 680ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .tk-caret {{ animation: tkCaret 0.95s steps(1, end) infinite; }}
      .tk-reveal {{ transform-box: fill-box; transform-origin: left center; transform: scaleX(0); }}
      .tk-txt {{ opacity: 0; }}
      .tk-idx {{ opacity: 0; }}

      /* 20s cycle = 5s per slot; negative -1.8s offset ensures slot 01 is crisp and readable at t=0 */
      .tk-r0 {{ animation: tkMask 20s linear -1.8s infinite; }}
      .tk-r1 {{ animation: tkMask 20s linear 3.2s infinite; }}
      .tk-r2 {{ animation: tkMask 20s linear 8.2s infinite; }}
      .tk-r3 {{ animation: tkMask 20s linear 13.2s infinite; }}

      .tk-t0 {{ animation: tkFade 20s linear -1.8s infinite; }}
      .tk-t1 {{ animation: tkFade 20s linear 3.2s infinite; }}
      .tk-t2 {{ animation: tkFade 20s linear 8.2s infinite; }}
      .tk-t3 {{ animation: tkFade 20s linear 13.2s infinite; }}

      .tk-i0 {{ animation: tkSlot 20s linear -1.8s infinite; }}
      .tk-i1 {{ animation: tkSlot 20s linear 3.2s infinite; }}
      .tk-i2 {{ animation: tkSlot 20s linear 8.2s infinite; }}
      .tk-i3 {{ animation: tkSlot 20s linear 13.2s infinite; }}

      @keyframes tkStroke {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes tkCaret {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0.15; }} }}
      @keyframes tkMask {{
        0% {{ transform: scaleX(0); }}
        5.5% {{ transform: scaleX(1); }}
        23.5% {{ transform: scaleX(1); }}
        25% {{ transform: scaleX(0); }}
        100% {{ transform: scaleX(0); }}
      }}
      @keyframes tkFade {{
        0% {{ opacity: 0; }}
        1% {{ opacity: 1; }}
        21.5% {{ opacity: 1; }}
        24% {{ opacity: 0; }}
        100% {{ opacity: 0; }}
      }}
      @keyframes tkSlot {{
        0% {{ opacity: 0; }}
        1.5% {{ opacity: 1; }}
        23.5% {{ opacity: 1; }}
        25% {{ opacity: 0; }}
        100% {{ opacity: 0; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .tk-frame {{ animation: none; stroke-dashoffset: 0; }}
        .tk-caret {{ animation: none; opacity: 1; }}
        .tk-r0 {{ animation: none; transform: scaleX(1); }}
        .tk-t0, .tk-i0 {{ animation: none; opacity: 1; }}
        .tk-r1, .tk-r2, .tk-r3, .tk-t1, .tk-t2, .tk-t3, .tk-i1, .tk-i2, .tk-i3 {{ animation: none; opacity: 0; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(w, h, tr=10, bl=8)}" fill="{t['surface']}" stroke="none"/>
  <polygon class="tk-frame" pathLength="100" points="{svg_chamfer(w, h, tr=10, bl=8)}" fill="none" stroke="{t['border']}" stroke-width="1"/>
  <rect x="0.5" y="0.5" width="3" height="{h - 9}" fill="{t['accent']}"/>

  <!-- Left PRTS Console Badge -->
  <polygon points="12,9 92,9 96,13 96,27 12,27" fill="{t['hi_bg']}" stroke="{t['accent']}" stroke-opacity="0.55" stroke-width="0.9"/>
  <text x="54" y="21.2" text-anchor="middle" fill="{t['accent']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="9.5" font-weight="700" letter-spacing="0.8">SYS // LOG</text>
  <text class="tk-caret" x="108" y="22.4" fill="{t['accent']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="12" font-weight="700">&gt;_</text>

  <!-- Rotating Typewriter Lines -->
  {''.join(line_nodes)}

  <!-- Right Index & 4-Slot Indicator -->
  <line x1="{w - 102}" y1="9" x2="{w - 102}" y2="27" stroke="{t['divider']}" stroke-width="1"/>
  {''.join(idx_nodes)}
  {''.join(prog_nodes)}
</svg>
'''


def build_profile_dossier_svg(theme_name: str) -> str:
    """Arknights PRTS-style Operator Profile Dossier Card (880x142) with cold-boot stroke draw & flowing slashes."""
    t = THEMES[theme_name]
    w, h = 880, 142
    split_x = 468
    slash_clip, slash_group = animated_slashes("pd-slash", 762, 15, count=6, step=6.0, h=8.0, color=t["accent"], opacity="0.62")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="jinxh-02 Profile Dossier">
  <defs>
    {slash_clip}
    <style>
      .frame-draw {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: pdStroke 780ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .bar-expand {{ transform-box: fill-box; transform-origin: left center; animation: pdScaleX 520ms cubic-bezier(0.16, 1, 0.3, 1) 120ms both; }}
      .cell-in {{ animation: pdFadeUp 420ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      .sq-pulse {{ animation: sqBlink 3.0s ease-in-out infinite; }}
      .slash-flow {{ animation: slashMove 1.8s linear infinite; }}
      @keyframes pdStroke {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes pdScaleX {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
      @keyframes pdFadeUp {{ from {{ opacity: 0.35; transform: translateY(3px); }} to {{ opacity: 1; transform: translateY(0); }} }}
      @keyframes sqBlink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.28; }} }}
      @keyframes slashMove {{ from {{ transform: translateX(0); }} to {{ transform: translateX(6px); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .frame-draw {{ animation: none; stroke-dashoffset: 0; }}
        .bar-expand, .cell-in {{ animation: none; opacity: 1; transform: none; }}
        .sq-pulse, .slash-flow {{ animation: none; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(w, h, tr=16, bl=12)}" fill="{t['bg']}" stroke="none"/>
  <polygon class="frame-draw" pathLength="100" points="{svg_chamfer(w, h, tr=16, bl=12)}" fill="none" stroke="{t['border']}" stroke-width="1.1"/>
  <rect class="bar-expand" x="0.5" y="0.5" width="96" height="2.2" fill="{t['accent']}"/>

  <!-- Header Dossier Strip -->
  <rect x="18" y="16" width="6" height="8" fill="{t['accent']}"/>
  <text x="32" y="23.5" fill="{t['title']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PROFILE_DOSSIER // JINXH-02</text>
  {slash_group}
  <text x="848" y="23.5" text-anchor="end" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="600">ACTIVE</text>
  <rect class="sq-pulse" x="854" y="16.5" width="6" height="6" fill="{t['accent']}"/>
  <line x1="18" y1="36" x2="{w - 18}" y2="36" stroke="{t['divider']}" stroke-width="1"/>

  <!-- 2x2 Editorial Grid with Center Crosshair -->
  <line x1="18" y1="88" x2="{w - 18}" y2="88" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="{split_x}" y1="44" x2="{split_x}" y2="{h - 12}" stroke="{t['divider']}" stroke-width="1"/>
  {crosshair(split_x, 88, r=4, color=t['accent'], opacity="0.9")}

  <g class="cell-in" style="animation-delay:40ms">
    <g transform="translate(22, 47)">
      <text x="0" y="10" fill="{t['accent']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">ROLE</text>
      <text x="0" y="30" fill="{t['title']}" font-family="'Segoe UI','Microsoft YaHei',-apple-system,sans-serif" font-size="13.5" font-weight="600">Hardware Engineer · 医疗电子 &amp; 消费电子</text>
    </g>
  </g>
  <g class="cell-in" style="animation-delay:90ms">
    <g transform="translate({split_x + 22}, 47)">
      <text x="0" y="10" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">OFFLINE</text>
      <text x="0" y="30" fill="{t['title']}" font-family="'Segoe UI','Microsoft YaHei',-apple-system,sans-serif" font-size="13.5" font-weight="600">Photography · Gaming · ACG</text>
    </g>
  </g>
  <g class="cell-in" style="animation-delay:140ms">
    <g transform="translate(22, 98)">
      <text x="0" y="10" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">HARDWARE &amp; EDA</text>
      <text x="0" y="30" fill="{t['title']}" font-family="'Segoe UI','Microsoft YaHei',-apple-system,sans-serif" font-size="13.5" font-weight="600">STM32 · ESP32 · Cadence · PADS · KiCad · JLCEDA</text>
    </g>
  </g>
  <g class="cell-in" style="animation-delay:190ms">
    <g transform="translate({split_x + 22}, 98)">
      <text x="0" y="10" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">SOFTWARE &amp; AI</text>
      <text x="0" y="30" fill="{t['title']}" font-family="'Segoe UI','Microsoft YaHei',-apple-system,sans-serif" font-size="13.5" font-weight="600">C · Python · MATLAB · Data Analysis · AI &amp; 3D Print</text>
    </g>
  </g>
</svg>
'''


def build_tech_stack_svg(theme_name: str) -> str:
    """Arknights Tactical Equip Index Matrix (510x178) with stroke draw, flowing slashes & metallic sheen on key tags."""
    t = THEMES[theme_name]
    w, h = 510, 178

    groups = [
        ("01", "HARDWARE &amp; EDA", [
            ("STM32", True, 58), ("ESP32", True, 58), ("Cadence", False, 70),
            ("PADS", False, 50), ("KiCad", False, 56), ("JLCEDA", False, 64),
        ]),
        ("02", "CODE &amp; DATA", [
            ("C", False, 38), ("Python", True, 64), ("MATLAB", False, 68),
            ("Data Analysis", True, 108), ("3D Printing", False, 94),
        ]),
        ("03", "AI &amp; CRAFT", [
            ("AI Agents &amp; MCP", True, 124), ("AI Image Gen", True, 102),
            ("AI Design &amp; Ops", False, 118), ("Photography", False, 98),
        ]),
    ]

    slash_clip, slash_group = animated_slashes("ts-slash", 442, 9, count=6, step=6.0, h=7.0, color=t["accent"], opacity="0.58")
    clip_defs: list[str] = [slash_clip]
    g_tops = [28, 79, 130]
    g_nodes: list[str] = []
    hi_idx = 0

    for idx, ((num, title, items), gy) in enumerate(zip(groups, g_tops)):
        if idx > 0:
            g_nodes.append(f'<line x1="16" y1="{gy - 7}" x2="{w - 16}" y2="{gy - 7}" stroke="{t["divider"]}" stroke-width="1"/>')
        g_nodes.append(
            f'<g class="grp-in" style="animation-delay:{40 + idx * 55}ms">'
            f'<rect x="16" y="{gy}" width="18" height="13" fill="{t["divider"]}"/>'
            f'<text x="25" y="{gy + 9.8}" text-anchor="middle" fill="{t["accent"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="9" font-weight="700">{num}</text>'
            f'<text x="41" y="{gy + 10}" fill="{t["subtle"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="9.8" font-weight="700" letter-spacing="0.9">{title}</text>'
            f'</g>'
        )
        cx = 16
        cy = gy + 18
        for lbl, hi, cw in items:
            if hi:
                cid = f"tag-c-{hi_idx}"
                clip_defs.append(
                    f'<clipPath id="{cid}"><polygon points="0,0 {cw - 5},0 {cw},5 {cw},23 0,23"/></clipPath>'
                )
                delay_s = f"{0.6 + hi_idx * 0.45:.2f}s"
                g_nodes.append(
                    f'<g class="grp-in" style="animation-delay:{70 + idx * 55}ms">'
                    f'<g transform="translate({cx}, {cy})">'
                    f'<polygon points="0,0 {cw - 5},0 {cw},5 {cw},23 0,23" fill="{t["hi_bg"]}" stroke="{t["accent"]}" stroke-opacity="0.72" stroke-width="1"/>'
                    f'<g clip-path="url(#{cid})">'
                    f'<polygon class="tag-sheen" style="animation-delay:{delay_s}" points="-28,0 -10,0 -22,23 -40,23" fill="{t["sheen"]}" fill-opacity="0.16"/>'
                    f'</g>'
                    f'<rect x="0" y="0" width="3" height="23" fill="{t["accent"]}"/>'
                    f'<text x="{(cw + 2) / 2:.1f}" y="15.2" text-anchor="middle" fill="{t["title"]}" font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11.5" font-weight="600">{lbl}</text>'
                    f'</g></g>'
                )
                hi_idx += 1
            else:
                g_nodes.append(
                    f'<g class="grp-in" style="animation-delay:{90 + idx * 55}ms">'
                    f'<g transform="translate({cx}, {cy})">'
                    f'<rect width="{cw}" height="23" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1"/>'
                    f'<text x="{cw / 2:.1f}" y="15.2" text-anchor="middle" fill="{t["body"]}" font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11.5" font-weight="500">{lbl}</text>'
                    f'</g></g>'
                )
            cx += cw + 7

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Tech Stack and Playground">
  <defs>
    {''.join(clip_defs)}
    <style>
      .ts-frame {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: tsStroke 760ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .ts-bar {{ transform-box: fill-box; transform-origin: left center; animation: tsScaleX 480ms cubic-bezier(0.16, 1, 0.3, 1) 100ms both; }}
      .grp-in {{ animation: tsFade 380ms cubic-bezier(0.16, 1, 0.3, 1) both; }}
      .slash-flow {{ animation: tsSlash 1.8s linear infinite; }}
      .tag-sheen {{ animation: tsSheen 7.2s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      @keyframes tsStroke {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes tsScaleX {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
      @keyframes tsFade {{ from {{ opacity: 0.35; }} to {{ opacity: 1; }} }}
      @keyframes tsSlash {{ from {{ transform: translateX(0); }} to {{ transform: translateX(6px); }} }}
      @keyframes tsSheen {{
        0%, 82% {{ transform: translateX(0); opacity: 0; }}
        84% {{ opacity: 1; }}
        96% {{ transform: translateX(175px); opacity: 1; }}
        100% {{ transform: translateX(175px); opacity: 0; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .ts-frame {{ animation: none; stroke-dashoffset: 0; }}
        .ts-bar, .grp-in {{ animation: none; opacity: 1; transform: none; }}
        .slash-flow, .tag-sheen {{ animation: none; opacity: 0; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(w, h, tr=16, bl=12)}" fill="{t['bg']}" stroke="none"/>
  <polygon class="ts-frame" pathLength="100" points="{svg_chamfer(w, h, tr=16, bl=12)}" fill="none" stroke="{t['border']}" stroke-width="1.1"/>
  <rect class="ts-bar" x="0.5" y="0.5" width="76" height="2.2" fill="{t['accent']}"/>
  <text x="16" y="17" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="9.5" font-weight="700" letter-spacing="1.0">EQUIP_INDEX // 15 ITEMS</text>
  {slash_group}
  {''.join(g_nodes)}
</svg>
'''


def build_divider_svg(theme_name: str) -> str:
    """PRTS linework divider (880x16) with periodic cyan telemetry scan beam."""
    t = THEMES[theme_name]
    slash_clip, slash_group = animated_slashes("div-slash", 419, 4.5, count=7, step=5.5, h=7.0, color=t["subtle"], opacity="0.68", cls="div-slash-flow")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 16" width="880" height="16" role="presentation">
  <defs>
    {slash_clip}
    <linearGradient id="scanGrad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="beamClip">
      <rect x="0" y="6" width="394" height="4"/>
      <rect x="486" y="6" width="394" height="4"/>
    </clipPath>
    <style>
      .scan-beam {{ animation: divScan 6.4s cubic-bezier(0.25, 0.1, 0.25, 1) infinite; }}
      .div-slash-flow {{ animation: divSlash 2.2s linear infinite; }}
      @keyframes divScan {{
        0%, 66% {{ transform: translateX(-110px); opacity: 0; }}
        70% {{ opacity: 1; }}
        96% {{ transform: translateX(920px); opacity: 1; }}
        100% {{ transform: translateX(920px); opacity: 0; }}
      }}
      @keyframes divSlash {{ from {{ transform: translateX(0); }} to {{ transform: translateX(5.5px); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .scan-beam, .div-slash-flow {{ animation: none; opacity: 0; }}
      }}
    </style>
  </defs>

  <line x1="0" y1="8" x2="394" y2="8" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="486" y1="8" x2="880" y2="8" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="360" y1="8" x2="394" y2="8" stroke="{t['accent']}" stroke-opacity="0.72" stroke-width="1.2"/>
  <line x1="486" y1="8" x2="520" y2="8" stroke="{t['accent']}" stroke-opacity="0.72" stroke-width="1.2"/>
  <g clip-path="url(#beamClip)">
    <rect class="scan-beam" x="0" y="7" width="96" height="2" fill="url(#scanGrad-{theme_name})"/>
  </g>
  {crosshair(406, 8, r=3.2, color=t['accent'], opacity="0.9")}
  {slash_group}
  {crosshair(474, 8, r=3.2, color=t['accent'], opacity="0.9")}
</svg>
'''


def build_footer_gemini_svg(theme_name: str) -> str:
    """Signature PRTS chamfered Gemini star-orbit footer plaque (880x44)."""
    t = THEMES[theme_name]
    w, h = 880, 44
    px, py, pw, ph = 200, 6, 480, 32
    chamfer_pts = f"{px + 10},{py} {px + pw - 10},{py} {px + pw},{py + 10} {px + pw - 10},{py + ph} {px + 10},{py + ph} {px},{py + ph - 10} {px},{py + 10}"
    left_star = four_point_star(px + 28, h / 2.0, 6.2, 1.8, t["accent"], cls="star-a")
    right_star = four_point_star(px + pw - 28, h / 2.0, 6.2, 1.8, t["rose"], cls="star-b")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Built with curiosity and an endless love for Gemini">
  <defs>
    <clipPath id="ftClip">
      <polygon points="{chamfer_pts}"/>
    </clipPath>
    <linearGradient id="ftSheen-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="{t['rose']}" stop-opacity="0"/>
    </linearGradient>
    <style>
      .ft-frame {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: ftStroke 800ms cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
      .ft-sheen {{ animation: ftSweep 6.8s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
      .star-a {{ transform-box: fill-box; transform-origin: center; animation: starPulse 3.6s ease-in-out infinite; }}
      .star-b {{ transform-box: fill-box; transform-origin: center; animation: starPulse 3.6s ease-in-out 1.8s infinite; }}
      @keyframes ftStroke {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes ftSweep {{
        0%, 62% {{ transform: translateX(-140px); opacity: 0; }}
        68% {{ opacity: 1; }}
        96% {{ transform: translateX({pw + 140}px); opacity: 1; }}
        100% {{ transform: translateX({pw + 140}px); opacity: 0; }}
      }}
      @keyframes starPulse {{
        0%, 100% {{ opacity: 0.98; transform: scale(1); }}
        50% {{ opacity: 0.48; transform: scale(0.84); }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .ft-frame {{ animation: none; stroke-dashoffset: 0; }}
        .ft-sheen, .star-a, .star-b {{ animation: none; opacity: 0.9; transform: none; }}
      }}
    </style>
  </defs>

  <!-- Symmetrical Hairline Rails -->
  <line x1="20" y1="{h / 2:.1f}" x2="{px - 14}" y2="{h / 2:.1f}" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="{px - 44}" y1="{h / 2:.1f}" x2="{px - 14}" y2="{h / 2:.1f}" stroke="{t['accent']}" stroke-opacity="0.65" stroke-width="1.2"/>
  <line x1="{px + pw + 14}" y1="{h / 2:.1f}" x2="{w - 20}" y2="{h / 2:.1f}" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="{px + pw + 14}" y1="{h / 2:.1f}" x2="{px + pw + 44}" y2="{h / 2:.1f}" stroke="{t['rose']}" stroke-opacity="0.65" stroke-width="1.2"/>
  {crosshair(px - 8, h / 2.0, r=2.6, color=t['accent'], opacity="0.8")}
  {crosshair(px + pw + 8, h / 2.0, r=2.6, color=t['rose'], opacity="0.8")}

  <!-- Chamfered Signature Plaque -->
  <polygon points="{chamfer_pts}" fill="{t['bg']}" stroke="none"/>
  <g clip-path="url(#ftClip)">
    <rect class="ft-sheen" x="{px}" y="{py}" width="140" height="{ph}" fill="url(#ftSheen-{theme_name})"/>
  </g>
  <polygon class="ft-frame" pathLength="100" points="{chamfer_pts}" fill="none" stroke="{t['border']}" stroke-width="1"/>

  {left_star}
  <text x="{w / 2:.1f}" y="25.8" text-anchor="middle" fill="{t['body']}" font-family="'Segoe UI',-apple-system,BlinkMacSystemFont,sans-serif" font-size="12" font-weight="600" letter-spacing="0.45">
    Built with curiosity and an endless love for <tspan fill="{t['accent']}" font-weight="700">Gemini</tspan>
  </text>
  {right_star}
</svg>
'''


def main() -> int:
    out_dir = Path(r"g:\11_github-personal-page\jinxh-02\assets")
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (out_dir / f"section-bio-{theme}.svg").write_text(
            build_section_header_svg(theme, 880, 30, "01", "Hi, I'm jinxh-02", subtitle="OPERATOR_BRIEF", status_tag="ONLINE", show_pulse=True),
            encoding="utf-8",
        )
        (out_dir / f"section-tinkering-{theme}.svg").write_text(
            build_section_header_svg(theme, 510, 28, "02", "Currently Tinkering"),
            encoding="utf-8",
        )
        (out_dir / f"section-stack-{theme}.svg").write_text(
            build_section_header_svg(theme, 510, 28, "03", "Tech Stack &amp; Playground"),
            encoding="utf-8",
        )
        (out_dir / f"section-token-{theme}.svg").write_text(
            build_section_header_svg(theme, 880, 30, "04", "AI Token Activity", subtitle="TELEMETRY", status_tag="SYNC // 30M", show_pulse=True),
            encoding="utf-8",
        )
        (out_dir / f"terminal-ticker-{theme}.svg").write_text(
            build_terminal_ticker_svg(theme), encoding="utf-8"
        )
        (out_dir / f"profile-card-{theme}.svg").write_text(
            build_profile_dossier_svg(theme), encoding="utf-8"
        )
        (out_dir / f"tech-stack-{theme}.svg").write_text(
            build_tech_stack_svg(theme), encoding="utf-8"
        )
        (out_dir / f"divider-{theme}.svg").write_text(
            build_divider_svg(theme), encoding="utf-8"
        )
        (out_dir / f"footer-gemini-{theme}.svg").write_text(
            build_footer_gemini_svg(theme), encoding="utf-8"
        )
    print(f"Generated 18 Arknights PRTS v4 static UI SVGs in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
