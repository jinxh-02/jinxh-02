#!/usr/bin/env python3
"""Generate cohesive Arknights Tactical Linework static SVGs (dark & light) for jinxh-02."""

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
        "accent_inv": "#0C1219",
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
        "accent_inv": "#F8FAFC",
    },
}


def svg_chamfer(w: int, h: int, tr: int = 16, bl: int = 12) -> str:
    return f"0.5,0.5 {w - tr},0.5 {w - 0.5},{tr} {w - 0.5},{h - 0.5} {bl},{h - 0.5} 0.5,{h - bl}"


def slashes(x: float, y: float, count: int = 6, step: float = 6.0, h: float = 8.0, color: str = "#7CE3EE", opacity: str = "0.6") -> str:
    return "".join(
        f'<line x1="{x + i * step:.1f}" y1="{y + h:.1f}" x2="{x + i * step + h:.1f}" y2="{y:.1f}" '
        f'stroke="{color}" stroke-opacity="{opacity}" stroke-width="1.2"/>'
        for i in range(count)
    )


def crosshair(cx: float, cy: float, r: float = 4.0, color: str = "#7CE3EE", opacity: str = "0.9") -> str:
    return (
        f'<line x1="{cx - r:.1f}" y1="{cy:.1f}" x2="{cx + r:.1f}" y2="{cy:.1f}" stroke="{color}" stroke-opacity="{opacity}" stroke-width="1"/>'
        f'<line x1="{cx:.1f}" y1="{cy - r:.1f}" x2="{cx:.1f}" y2="{cy + r:.1f}" stroke="{color}" stroke-opacity="{opacity}" stroke-width="1"/>'
    )


def build_profile_dossier_svg(theme_name: str) -> str:
    """Arknights PRTS-style Operator Profile Dossier Card (880x142, zero rounded corners)."""
    t = THEMES[theme_name]
    w, h = 880, 142
    split_x = 468

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="jinxh-02 Profile Dossier">
  <defs>
    <style>
      .sq-pulse {{ animation: sqBlink 3.2s ease-in-out infinite; }}
      @keyframes sqBlink {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.32; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .sq-pulse {{ animation: none; }}
      }}
    </style>
  </defs>

  <polygon points="{svg_chamfer(w, h, tr=16, bl=12)}" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.1"/>
  <rect x="0.5" y="0.5" width="96" height="2.2" fill="{t['accent']}"/>

  <!-- Header Dossier Strip -->
  <rect x="18" y="12" width="24" height="16" fill="{t['accent']}"/>
  <text x="30" y="23.5" text-anchor="middle" fill="{t['accent_inv']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700">01</text>
  <text x="50" y="23.5" fill="{t['title']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PROFILE_DOSSIER // JINXH-02</text>
  {slashes(764, 15, count=6, step=6, h=8, color=t['accent'], opacity="0.6")}
  <text x="848" y="23.5" text-anchor="end" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="600">ACTIVE</text>
  <rect class="sq-pulse" x="854" y="16.5" width="6" height="6" fill="{t['accent']}"/>
  <line x1="18" y1="36" x2="{w - 18}" y2="36" stroke="{t['divider']}" stroke-width="1"/>

  <!-- 2x2 Editorial Grid with Center Crosshair -->
  <line x1="18" y1="88" x2="{w - 18}" y2="88" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="{split_x}" y1="44" x2="{split_x}" y2="{h - 12}" stroke="{t['divider']}" stroke-width="1"/>
  {crosshair(split_x, 88, r=4, color=t['accent'], opacity="0.9")}

  <g transform="translate(22, 47)">
    <text x="0" y="10" fill="{t['accent']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">ROLE</text>
    <text x="0" y="30" fill="{t['title']}" font-family="'Segoe UI','Microsoft YaHei',-apple-system,sans-serif" font-size="13.5" font-weight="600">Hardware Engineer · 医疗电子 &amp; 消费电子</text>
  </g>
  <g transform="translate({split_x + 22}, 47)">
    <text x="0" y="10" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">OFFLINE</text>
    <text x="0" y="30" fill="{t['title']}" font-family="'Segoe UI','Microsoft YaHei',-apple-system,sans-serif" font-size="13.5" font-weight="600">Photography · Gaming · ACG</text>
  </g>
  <g transform="translate(22, 98)">
    <text x="0" y="10" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">HARDWARE &amp; EDA</text>
    <text x="0" y="30" fill="{t['title']}" font-family="'Segoe UI','Microsoft YaHei',-apple-system,sans-serif" font-size="13.5" font-weight="600">STM32 · ESP32 · Cadence · PADS · KiCad · JLCEDA</text>
  </g>
  <g transform="translate({split_x + 22}, 98)">
    <text x="0" y="10" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="10" font-weight="700" letter-spacing="0.9">SOFTWARE &amp; AI</text>
    <text x="0" y="30" fill="{t['title']}" font-family="'Segoe UI','Microsoft YaHei',-apple-system,sans-serif" font-size="13.5" font-weight="600">C · Python · MATLAB · Data Analysis · AI &amp; 3D Print</text>
  </g>
</svg>
'''


def build_tech_stack_svg(theme_name: str) -> str:
    """Arknights Tactical Equip Index Matrix (540x178, zero rounded corners)."""
    t = THEMES[theme_name]
    w, h = 540, 178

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

    g_tops = [28, 79, 130]
    g_nodes: list[str] = []
    for idx, ((num, title, items), gy) in enumerate(zip(groups, g_tops)):
        if idx > 0:
            g_nodes.append(f'<line x1="16" y1="{gy - 7}" x2="{w - 16}" y2="{gy - 7}" stroke="{t["divider"]}" stroke-width="1"/>')
        g_nodes.append(
            f'<rect x="16" y="{gy}" width="18" height="13" fill="{t["divider"]}"/>'
            f'<text x="25" y="{gy + 9.8}" text-anchor="middle" fill="{t["accent"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="9" font-weight="700">{num}</text>'
            f'<text x="41" y="{gy + 10}" fill="{t["subtle"]}" font-family="\'JetBrains Mono\',ui-monospace,Consolas,monospace" font-size="9.8" font-weight="700" letter-spacing="0.9">{title}</text>'
        )
        cx = 16
        cy = gy + 18
        for lbl, hi, cw in items:
            if hi:
                g_nodes.append(
                    f'<g transform="translate({cx}, {cy})">'
                    f'<polygon points="0,0 {cw - 5},0 {cw},5 {cw},23 0,23" fill="{t["hi_bg"]}" stroke="{t["accent"]}" stroke-opacity="0.72" stroke-width="1"/>'
                    f'<rect x="0" y="0" width="3" height="23" fill="{t["accent"]}"/>'
                    f'<text x="{(cw + 2) / 2:.1f}" y="15.2" text-anchor="middle" fill="{t["title"]}" font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11.5" font-weight="600">{lbl}</text>'
                    f'</g>'
                )
            else:
                g_nodes.append(
                    f'<g transform="translate({cx}, {cy})">'
                    f'<rect width="{cw}" height="23" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1"/>'
                    f'<text x="{cw / 2:.1f}" y="15.2" text-anchor="middle" fill="{t["body"]}" font-family="\'Segoe UI\',-apple-system,sans-serif" font-size="11.5" font-weight="500">{lbl}</text>'
                    f'</g>'
                )
            cx += cw + 7

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Tech Stack and Playground">
  <polygon points="{svg_chamfer(w, h, tr=16, bl=12)}" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.1"/>
  <rect x="0.5" y="0.5" width="76" height="2.2" fill="{t['accent']}"/>
  <text x="16" y="17" fill="{t['subtle']}" font-family="'JetBrains Mono',ui-monospace,Consolas,monospace" font-size="9.5" font-weight="700" letter-spacing="1.0">EQUIP_INDEX // 15 ITEMS</text>
  {slashes(474, 9, count=6, step=6, h=7, color=t['accent'], opacity="0.55")}
  {''.join(g_nodes)}
</svg>
'''


def build_divider_svg(theme_name: str) -> str:
    """Minimal Arknights linework divider with crosshairs and diagonal slashes."""
    t = THEMES[theme_name]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 16" width="880" height="16" role="presentation">
  <line x1="0" y1="8" x2="394" y2="8" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="486" y1="8" x2="880" y2="8" stroke="{t['divider']}" stroke-width="1"/>
  <line x1="360" y1="8" x2="394" y2="8" stroke="{t['accent']}" stroke-opacity="0.72" stroke-width="1.2"/>
  <line x1="486" y1="8" x2="520" y2="8" stroke="{t['accent']}" stroke-opacity="0.72" stroke-width="1.2"/>
  {crosshair(406, 8, r=3.2, color=t['accent'], opacity="0.9")}
  {slashes(420, 4.5, count=7, step=5.5, h=7, color=t['subtle'], opacity="0.65")}
  {crosshair(474, 8, r=3.2, color=t['accent'], opacity="0.9")}
</svg>
'''


def main() -> int:
    out_dir = Path(r"g:\11_github-personal-page\jinxh-02\assets")
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (out_dir / f"profile-card-{theme}.svg").write_text(build_profile_dossier_svg(theme), encoding="utf-8")
        (out_dir / f"tech-stack-{theme}.svg").write_text(build_tech_stack_svg(theme), encoding="utf-8")
        (out_dir / f"divider-{theme}.svg").write_text(build_divider_svg(theme), encoding="utf-8")
    print(f"Generated 6 Arknights v3 static UI SVGs in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
