#!/usr/bin/env python3
"""Generate cohesive dark-purple pixel-art night-scene SVGs for the profile README."""

import html
import os
import random
import re
import xml.etree.ElementTree as ET

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
FONT_SANS = 'system-ui, -apple-system, "Segoe UI", Arial, sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

# Cohesive night-sky violet palette
BG_DARK = "#0C0818"
CARD_BG = "#140E28"
CARD_BG2 = "#1B1236"
BORDER = "#3B2B6E"
BORDER_GLOW = "#7C5CFF"
TEXT_WHITE = "#F5F3FF"
TEXT_MUTED = "#B8AED8"
TEXT_DIM = "#8E80B8"
VIOLET = "#8B5CF6"
LAVENDER = "#C4B5FD"
MINT = "#34D399"
TEAL = "#2DD4BF"
CYAN = "#38BDF8"
AMBER = "#FBBF24"
MOON_GOLD = "#FEF3C7"
PINK = "#F472B6"
CORAL = "#FB7185"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def stars_layer(w: int, h: int, count: int, seed: int, max_y: int | None = None, avoid_rect: tuple[int, int, int, int] | None = None) -> str:
    rng = random.Random(seed)
    my = max_y if max_y is not None else int(h * 0.72)
    parts = []
    colors = ["#FFFFFF", "#E9D5FF", "#C4B5FD", "#FDE68A", "#BAE6FD"]
    for i in range(count):
        x = rng.randint(12, w - 12)
        y = rng.randint(10, my)
        if avoid_rect:
            ax, ay, aw, ah = avoid_rect
            if ax <= x <= ax + aw and ay <= y <= ay + ah:
                continue
        sz = rng.choice([2, 2, 2, 3, 4])
        op = rng.uniform(0.35, 0.95)
        col = rng.choice(colors)
        cls = ' class="twinkle"' if i % 5 == 0 else (
            ' class="twinkle-slow"' if i % 7 == 0 else ""
        )
        parts.append(f'<rect x="{x}" y="{y}" width="{sz}" height="{sz}" fill="{col}" opacity="{op:.2f}"{cls}/>')
    # A couple crisp pixel cross-stars
    for _ in range(max(2, count // 14)):
        cx = rng.randint(40, w - 40)
        cy = rng.randint(20, max(30, my - 20))
        if avoid_rect:
            ax, ay, aw, ah = avoid_rect
            if ax - 10 <= cx <= ax + aw + 10 and ay - 10 <= cy <= ay + ah + 10:
                continue
        parts.append(
            f'<g opacity="0.85" class="twinkle-slow">'
            f'<rect x="{cx - 1}" y="{cy - 5}" width="2" height="10" fill="#FFFFFF"/>'
            f'<rect x="{cx - 5}" y="{cy - 1}" width="10" height="2" fill="#FFFFFF"/>'
            f'</g>'
        )
    return "".join(parts)


def pixel_cloud(x: int, y: int, scale: float = 1.0, fill: str = "#2A1B54", opacity: float = 0.85) -> str:
    u = int(8 * scale)
    return (
        f'<g fill="{fill}" opacity="{opacity}" shape-rendering="crispEdges">'
        f'<rect x="{x + u}" y="{y}" width="{u * 4}" height="{u}"/>'
        f'<rect x="{x}" y="{y + u}" width="{u * 7}" height="{u}"/>'
        f'<rect x="{x + u * 2}" y="{y - u}" width="{u * 2}" height="{u}"/>'
        f'<rect x="{x + u * 5}" y="{y}" width="{u}" height="{u}"/>'
        f'</g>'
    )


def pixel_moon(cx: int, cy: int, r: int = 28, prefix: str = "m") -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r + 24}" fill="#C4B5FD" opacity="0.08"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r + 12}" fill="#FEF3C7" opacity="0.14"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{prefix}-moon)"/>'
        f'<g shape-rendering="crispEdges" opacity="0.22" fill="#B45309">'
        f'<rect x="{cx - r // 3}" y="{cy - r // 4}" width="{max(4, r // 5)}" height="{max(4, r // 5)}"/>'
        f'<rect x="{cx + r // 5}" y="{cy + r // 6}" width="{max(3, r // 6)}" height="{max(3, r // 6)}"/>'
        f'<rect x="{cx - r // 6}" y="{cy + r // 3}" width="{max(3, r // 7)}" height="{max(3, r // 7)}"/>'
        f'</g>'
    )


def skyline_layer(w: int, base_y: int, seed: int, max_h: int = 68, fill: str = "#160E2E", win_seed: int = 7, animate: bool = False) -> str:
    rng = random.Random(seed)
    wrng = random.Random(win_seed)
    parts = [f'<g shape-rendering="crispEdges">']
    x = 0
    win_cols = [MOON_GOLD, LAVENDER, CYAN, PINK, "#FDE68A"]
    win_idx = 0
    while x < w:
        bw = rng.choice([20, 26, 32, 38, 46, 54])
        bh = rng.randint(18, max_h)
        by = base_y - bh
        parts.append(f'<rect x="{x}" y="{by}" width="{bw}" height="{bh + 12}" fill="{fill}"/>')
        # Optional roof spire / water tower
        if rng.random() < 0.25 and bw >= 26:
            sx = x + bw // 2 - 2
            parts.append(f'<rect x="{sx}" y="{by - 10}" width="4" height="10" fill="{fill}"/>')
            if rng.random() < 0.5:
                bcls = ' class="beacon"' if animate else ""
                parts.append(f'<rect x="{sx + 1}" y="{by - 12}" width="2" height="2" fill="{CORAL}" opacity="0.9"{bcls}/>')
        # Tiny glowing windows
        for wy in range(by + 6, base_y - 6, 8):
            for wx in range(x + 4, x + bw - 6, 8):
                if wrng.random() < 0.36:
                    c = wrng.choice(win_cols)
                    op = wrng.uniform(0.35, 0.92)
                    wcls = ""
                    if animate:
                        if win_idx % 9 == 0:
                            wcls = ' class="win-a"'
                        elif win_idx % 13 == 0:
                            wcls = ' class="win-b"'
                    win_idx += 1
                    parts.append(f'<rect x="{wx}" y="{wy}" width="4" height="4" fill="{c}" opacity="{op:.2f}"{wcls}/>')
        x += bw - rng.choice([0, 2])
    parts.append("</g>")
    return "".join(parts)


COMMON_CSS = """
    .twinkle { animation: tw 3.4s ease-in-out infinite alternate; }
    .twinkle-slow { animation: tw 5.2s ease-in-out infinite alternate; }
    @keyframes tw { from { opacity: 0.25; } to { opacity: 0.98; } }
    .blink { animation: bl 1.2s steps(1) infinite; }
    @keyframes bl { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
    @media (prefers-reduced-motion: reduce) {
      .twinkle, .twinkle-slow, .blink { animation: none; }
    }
"""


# ==============================================================================
# 1. HEADER BANNER
# ==============================================================================
def build_banner() -> str:
    w, h = 900, 236
    banner_css = COMMON_CSS + """
    .cloud-a { animation: drift-a 26s ease-in-out infinite alternate; }
    .cloud-b { animation: drift-b 34s ease-in-out infinite alternate; }
    .cloud-c { animation: drift-c 42s ease-in-out infinite alternate; }
    @keyframes drift-a { from { transform: translateX(-18px); } to { transform: translateX(22px); } }
    @keyframes drift-b { from { transform: translateX(16px); } to { transform: translateX(-20px); } }
    @keyframes drift-c { from { transform: translateX(-14px); } to { transform: translateX(18px); } }

    .moon-halo { animation: moon-breathe 6.5s ease-in-out infinite alternate; transform-origin: 794px 66px; }
    @keyframes moon-breathe {
      from { opacity: 0.07; transform: scale(0.96); }
      to   { opacity: 0.16; transform: scale(1.06); }
    }

    .shoot-star {
      animation: shoot 9.5s cubic-bezier(0.2, 0.6, 0.3, 1) infinite;
      opacity: 0;
    }
    @keyframes shoot {
      0%, 72% { opacity: 0; transform: translate(-40px, -20px); }
      75%     { opacity: 0.9; }
      88%     { opacity: 0; transform: translate(230px, 76px); }
      100%    { opacity: 0; transform: translate(230px, 76px); }
    }

    .beacon { animation: beacon-pulse 2.6s ease-in-out infinite; }
    @keyframes beacon-pulse {
      0%, 100% { opacity: 0.2; }
      50%      { opacity: 1; }
    }

    .win-a { animation: win-glow 6.2s ease-in-out infinite alternate; }
    .win-b { animation: win-glow 8.8s ease-in-out infinite alternate-reverse; }
    @keyframes win-glow {
      from { opacity: 0.22; }
      to   { opacity: 0.92; }
    }

    .plate-border { animation: plate-sheen 6s ease-in-out infinite alternate; }
    @keyframes plate-sheen {
      from { stroke: #3B2B6E; opacity: 0.68; }
      to   { stroke: #8B5CF6; opacity: 0.98; }
    }

    .scan-line { animation: sheen-sweep 8s linear infinite; }
    @keyframes sheen-sweep {
      0%, 62% { transform: translateX(-180px); opacity: 0; }
      68%     { opacity: 0.22; }
      90%     { transform: translateX(640px); opacity: 0; }
      100%    { transform: translateX(640px); opacity: 0; }
    }

    @media (prefers-reduced-motion: reduce) {
      .cloud-a, .cloud-b, .cloud-c, .moon-halo, .shoot-star,
      .beacon, .win-a, .win-b, .plate-border, .scan-line {
        animation: none;
      }
      .shoot-star, .scan-line { opacity: 0; }
    }
    """
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Sriramprasath R — B.Tech IT, Full-Stack and AI/ML Developer">
  <defs>
    <linearGradient id="bn-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0B0619"/>
      <stop offset="55%" stop-color="#1E1142"/>
      <stop offset="100%" stop-color="#3B2170"/>
    </linearGradient>
    <linearGradient id="bn-moon" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFFBEB"/>
      <stop offset="100%" stop-color="#FCD34D"/>
    </linearGradient>
    <linearGradient id="bn-streak" x1="0" y1="0" x2="1" y2="0.33">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="100%" stop-color="#E9D5FF" stop-opacity="0.95"/>
    </linearGradient>
    <linearGradient id="bn-sheen" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#C4B5FD" stop-opacity="0"/>
      <stop offset="50%" stop-color="#C4B5FD" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#C4B5FD" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="bn-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12"/></clipPath>
    <clipPath id="bn-plate-clip"><rect x="148" y="62" width="564" height="86" rx="14"/></clipPath>
  </defs>
  <style>{banner_css}</style>
  <g clip-path="url(#bn-clip)">
    <rect width="{w}" height="{h}" fill="url(#bn-sky)"/>
    {stars_layer(w, h, 56, 101, 155, avoid_rect=(148, 62, 564, 86))}

    <!-- Subtle calm shooting star in open upper-left sky -->
    <g class="shoot-star">
      <line x1="88" y1="30" x2="176" y2="59" stroke="url(#bn-streak)" stroke-width="2" stroke-linecap="round"/>
      <circle cx="176" cy="59" r="2.2" fill="#FFFFFF"/>
    </g>

    <!-- Drifting parallax pixel clouds -->
    <g class="cloud-a">{pixel_cloud(54, 42, 1.2, "#321F64", 0.78)}</g>
    <g class="cloud-b">{pixel_cloud(286, 26, 0.85, "#2A1854", 0.65)}</g>
    <g class="cloud-c">{pixel_cloud(554, 38, 1.05, "#342066", 0.7)}</g>

    <!-- Moon with softly breathing halo (fully clear of nameplate) -->
    <circle cx="794" cy="66" r="56" fill="#C4B5FD" class="moon-halo"/>
    {pixel_moon(794, 66, 29, "bn")}
    <g class="cloud-b">{pixel_cloud(744, 88, 0.85, "#462A80", 0.62)}</g>

    <!-- Distant & foreground animated skylines -->
    {skyline_layer(w, h - 18, 11, 88, "#1F1342", 22, animate=True)}
    {skyline_layer(w, h + 4, 42, 54, "#0E081F", 99, animate=True)}

    <!-- Nameplate card with subtle sheen sweep & breathing border -->
    <rect x="148" y="62" width="564" height="86" rx="14" fill="#110A24" opacity="0.72"/>
    <g clip-path="url(#bn-plate-clip)">
      <g class="scan-line">
        <rect x="148" y="62" width="130" height="86" fill="url(#bn-sheen)" transform="skewX(-18)"/>
      </g>
    </g>
    <rect x="148" y="62" width="564" height="86" rx="14" fill="none" stroke="{BORDER}" stroke-width="1.6" class="plate-border"/>

    <!-- Steady, crisp typography -->
    <text x="430" y="106" text-anchor="middle" fill="{TEXT_WHITE}" font-family='{FONT_SANS}' font-size="37" font-weight="800" letter-spacing="3.5">SRIRAMPRASATH R</text>
    <text x="430" y="132" text-anchor="middle" fill="{LAVENDER}" font-family='{FONT_MONO}' font-size="13.5" font-weight="600" letter-spacing="1.6">B.TECH IT  &#183;  FULL-STACK  &#183;  AI / ML DEVELOPER</text>

    <!-- Corner neon brackets -->
    <path d="M 16 32 L 16 16 L 32 16" fill="none" stroke="{LAVENDER}" stroke-width="2.5" opacity="0.78"/>
    <path d="M {w-32} 16 L {w-16} 16 L {w-16} 32" fill="none" stroke="{LAVENDER}" stroke-width="2.5" opacity="0.78"/>
    <path d="M 16 {h-32} L 16 {h-16} L 32 {h-16}" fill="none" stroke="{MINT}" stroke-width="2.5" opacity="0.88"/>
    <path d="M {w-32} {h-16} L {w-16} {h-16} L {w-16} {h-32}" fill="none" stroke="{MINT}" stroke-width="2.5" opacity="0.88"/>
  </g>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="12" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
</svg>
"""


# ==============================================================================
# 2. ABOUT ME (Cozy night coding desk + right stat tiles)
# ==============================================================================
def build_about() -> str:
    w, h = 900, 572
    code_lines = [
        ('<tspan fill="#C084FC">const</tspan> <tspan fill="#E9D5FF">sriram</tspan> <tspan fill="#94A3B8">=</tspan> {', 1),
        ('<tspan fill="#7DD3FC">role</tspan>: [<tspan fill="#86EFAC">"AI/ML Engineer"</tspan>,', 2),
        ('<tspan fill="#86EFAC">"Software Developer"</tspan>],', 3),
        ('<tspan fill="#7DD3FC">education</tspan>: <tspan fill="#86EFAC">"B.Tech IT @ SRM IST"</tspan>,', 4),
        ('<tspan fill="#7DD3FC">years</tspan>: <tspan fill="#86EFAC">"2024–2028"</tspan>,', 5),
        ('<tspan fill="#7DD3FC">intern</tspan>: <tspan fill="#86EFAC">"TVS Motor · IIoT (ongoing)"</tspan>,', 6),
        ('<tspan fill="#7DD3FC">focus</tspan>: [<tspan fill="#F9A8D4">"Multimodal AI"</tspan>,', 7),
        ('<tspan fill="#F9A8D4">"Federated Learning"</tspan>,', 8),
        ('<tspan fill="#F9A8D4">"Causal Inference"</tspan>,', 9),
        ('<tspan fill="#F9A8D4">"Multi-Agent LLMs"</tspan>],', 10),
        ('<tspan fill="#7DD3FC">open_to</tspan>: <tspan fill="#86EFAC">"SWE · Full-Stack · AI/ML"</tspan>', 11),
        ('};', 12),
    ]
    # Realistic one-shot computer typing (plays ONCE on page load, never erases or loops!)
    font_sz = 14.8
    char_w = 8.91  # monospace advance width at 14.8px (Menlo / SFMono)
    sec_per_char = 0.029
    enter_pause = 0.14
    start_delay = 0.25

    t_cur = start_delay
    line_timings = []
    for txt, idx in code_lines:
        plain = html.unescape(re.sub(r"<[^>]+>", "", txt))
        nchars = len(plain)
        if idx == 3:
            indent = 80
        elif idx in (8, 9, 10):
            indent = 89
        elif idx in (2, 4, 5, 6, 7, 11):
            indent = 17
        else:
            indent = 0
        x_start = 294 + indent
        ly = 114 + (idx - 1) * 29.0
        dur = max(0.08, nchars * sec_per_char)
        t_start = t_cur
        t_end = t_start + dur
        line_timings.append((txt, idx, nchars, x_start, ly, t_start, t_end, dur))
        t_cur = t_end + (enter_pause if idx < len(code_lines) else 0.0)

    total_dur = t_cur
    type_clips = []
    type_css = []
    code_svg = []

    for i_list, (txt, idx, nchars, x_start, ly, t_start, t_end, dur) in enumerate(line_timings):
        exact_w = nchars * char_w
        clip_w = exact_w + 12
        is_last = i_list == len(line_timings) - 1
        cy = ly - 15.0
        type_clips.append(
            f'<clipPath id="ab-tc-{idx}"><rect x="{x_start - 1}" y="{ly - 18:.1f}" width="{clip_w:.1f}" height="28" class="ty-{idx}"/></clipPath>'
        )
        type_css.append(
            f".ty-{idx} {{ transform-origin: {x_start - 1}px 0px; transform: scaleX(0); animation: ty-k-{idx} {dur:.3f}s steps({nchars}, end) {t_start:.3f}s 1 forwards; }}\n"
            f"@keyframes ty-k-{idx} {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}\n"
            f".ln-{idx} {{ opacity: 0.3; animation: ln-in 0.08s linear {t_start:.3f}s 1 forwards; }}"
        )

        cur_x_end = exact_w + (6 if is_last else 2)
        if not is_last:
            vis_dur = dur + enter_pause
            type_css.append(
                f".cur-{idx} {{ opacity: 0; animation: cur-x-{idx} {dur:.3f}s steps({nchars}, end) {t_start:.3f}s 1 forwards, cur-vis {vis_dur:.3f}s linear {t_start:.3f}s 1 forwards; }}\n"
                f"@keyframes cur-x-{idx} {{ from {{ transform: translateX(0px); }} to {{ transform: translateX({cur_x_end:.1f}px); }} }}"
            )
            cursor_el = f'<rect x="{x_start:.1f}" y="{cy:.1f}" width="9" height="19" fill="{MINT}" class="cur-{idx}"/>'
        else:
            type_css.append(
                f".cur-{idx} {{ opacity: 0; animation: cur-x-{idx} {dur:.3f}s steps({nchars}, end) {t_start:.3f}s 1 forwards, cur-on 0.01s linear {t_start:.3f}s 1 forwards; }}\n"
                f"@keyframes cur-x-{idx} {{ from {{ transform: translateX(0px); }} to {{ transform: translateX({cur_x_end:.1f}px); }} }}\n"
                f".cur-final-blink {{ animation: bl 0.85s steps(1) {t_end:.3f}s infinite; }}"
            )
            cursor_el = (
                f'<g class="cur-{idx}">'
                f'<rect x="{x_start:.1f}" y="{cy:.1f}" width="9" height="19" fill="{MINT}" class="cur-final-blink"/>'
                f'</g>'
            )

        code_svg.append(
            f'<text x="264" y="{ly:.1f}" fill="{TEXT_DIM}" font-family=\'{FONT_MONO}\' font-size="13.5" class="ln-{idx}">{idx:02d}</text>'
            f'<g clip-path="url(#ab-tc-{idx})">'
            f'<text x="{x_start}" y="{ly:.1f}" fill="{TEXT_WHITE}" font-family=\'{FONT_MONO}\' font-size="{font_sz}">{txt}</text>'
            f'</g>'
            f'{cursor_el}'
        )

    last = line_timings[-1]
    end_x_offset = last[2] * char_w + 6

    # Number of cycles the typing hands/head animate while profile.ts types (~9.2s)
    type_cycles_head = max(2, int(total_dur / 1.9))
    type_cycles_hand = max(4, int(total_dur / 0.42))

    about_css = COMMON_CSS + "\n" + "\n".join(type_css) + f"""
    @keyframes ln-in {{ from {{ opacity: 0.3; }} to {{ opacity: 1; }} }}
    @keyframes cur-vis {{ 0%, 99% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
    @keyframes cur-on {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}

    /* Window live atmosphere */
    .ab-moon-halo {{ animation: ab-mb 6.5s ease-in-out infinite alternate; transform-origin: 94px 122px; }}
    @keyframes ab-mb {{ from {{ opacity: 0.08; transform: scale(0.95); }} to {{ opacity: 0.18; transform: scale(1.07); }} }}
    .ab-cloud {{ animation: ab-cd 24s ease-in-out infinite alternate; }}
    @keyframes ab-cd {{ from {{ transform: translateX(-16px); }} to {{ transform: translateX(18px); }} }}
    .beacon {{ animation: ab-bc 2.6s ease-in-out infinite; }}
    @keyframes ab-bc {{ 0%, 100% {{ opacity: 0.2; }} 50% {{ opacity: 1; }} }}
    .win-a {{ animation: ab-wg 6.4s ease-in-out infinite alternate; }}
    .win-b {{ animation: ab-wg 9.0s ease-in-out infinite alternate-reverse; }}
    @keyframes ab-wg {{ from {{ opacity: 0.22; }} to {{ opacity: 0.92; }} }}

    /* Coffee steam gentle curl */
    .steam-1 {{ animation: stm 3.2s ease-in-out infinite; }}
    .steam-2 {{ animation: stm 3.2s ease-in-out 1.1s infinite; }}
    @keyframes stm {{
      0%   {{ transform: translateY(4px); opacity: 0; }}
      35%  {{ opacity: 0.45; }}
      100% {{ transform: translateY(-10px); opacity: 0; }}
    }}

    /* Developer subtle typing motion synced to total typing duration */
    .dev-head {{ animation: d-nod 1.9s ease-in-out 0.2s {type_cycles_head} alternate; }}
    @keyframes d-nod {{
      0%, 100% {{ transform: translateY(0px); }}
      50%      {{ transform: translateY(1.6px); }}
    }}
    .hand-l {{ animation: h-tap 0.42s steps(2, end) 0.25s {type_cycles_hand} alternate; }}
    .hand-r {{ animation: h-tap 0.42s steps(2, end) 0.46s {type_cycles_hand} alternate; }}
    @keyframes h-tap {{
      from {{ transform: translateY(0px); }}
      to   {{ transform: translateY(-2.5px); }}
    }}
    .key-pulse-1 {{ animation: kp 0.55s steps(1) 0.25s {int(total_dur / 0.55)}; }}
    .key-pulse-2 {{ animation: kp 0.72s steps(1) 0.4s {int(total_dur / 0.72)}; }}
    @keyframes kp {{
      0%, 49% {{ opacity: 0.9; }}
      50%, 100% {{ opacity: 0.25; }}
    }}
    .screen-rim {{ animation: sr-glow 2.4s ease-in-out infinite alternate; }}
    @keyframes sr-glow {{ from {{ opacity: 0.35; }} to {{ opacity: 0.75; }} }}

    @media (prefers-reduced-motion: reduce) {{
      [class^="ty-"] {{ animation: none; transform: scaleX(1); }}
      [class^="ln-"] {{ animation: none; opacity: 1; }}
      [class^="cur-"] {{ animation: none; opacity: 0; }}
      .cur-{len(line_timings)} {{ animation: none; opacity: 1; transform: translateX({end_x_offset:.1f}px); }}
      .cur-final-blink {{ animation: none; opacity: 1; }}
      .ab-moon-halo, .ab-cloud, .beacon, .win-a, .win-b,
      .steam-1, .steam-2, .dev-head, .hand-l, .hand-r,
      .key-pulse-1, .key-pulse-2, .screen-rim {{ animation: none; }}
      .steam-1, .steam-2 {{ opacity: 0.3; }}
    }}
    """

    stats = [
        ("8.09", "/10", "CGPA · B.Tech IT", MINT),
        ("6", "", "Built Projects", LAVENDER),
        ("2", "", "Internships", AMBER),
        ("2028", "", "Graduation", PINK),
    ]
    stat_svg = []
    for i, (val, unit, label, col) in enumerate(stats):
        sy = 34 + i * 130
        stat_svg.append(
            f'<rect x="730" y="{sy}" width="150" height="114" rx="12" fill="#17102E" stroke="{col}" stroke-width="1.9" opacity="0.95"/>'
            f'<text x="805" y="{sy + 58}" text-anchor="middle" fill="{col}" font-family=\'{FONT_SANS}\' font-size="33" font-weight="800">{esc(val)}<tspan font-size="16" fill="{TEXT_MUTED}">{esc(unit)}</tspan></text>'
            f'<text x="805" y="{sy + 89}" text-anchor="middle" fill="{TEXT_MUTED}" font-family=\'{FONT_SANS}\' font-size="14" font-weight="600">{esc(label)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="About Sriramprasath R: B.Tech IT @ SRM IST (2024–2028), CGPA 8.09/10, 6 built projects, 2 internships, graduating 2028">
  <defs>
    <linearGradient id="ab-wall" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#191136"/>
      <stop offset="100%" stop-color="#28184F"/>
    </linearGradient>
    <linearGradient id="ab-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0D0821"/>
      <stop offset="100%" stop-color="#361E69"/>
    </linearGradient>
    <linearGradient id="ab-m-moon" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFFBEB"/>
      <stop offset="100%" stop-color="#FCD34D"/>
    </linearGradient>
    <clipPath id="ab-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12"/></clipPath>
    <clipPath id="ab-win"><rect x="22" y="34" width="204" height="334" rx="6"/></clipPath>
    {''.join(type_clips)}
  </defs>
  <style>{about_css}</style>
  <g clip-path="url(#ab-clip)">
    <!-- Room wall -->
    <rect width="{w}" height="{h}" fill="url(#ab-wall)"/>

    <!-- Window overlooking live animated moonlit skyline -->
    <g clip-path="url(#ab-win)">
      <rect x="22" y="34" width="204" height="334" fill="url(#ab-sky)"/>
      {stars_layer(226, 280, 22, 303, 215)}
      <circle cx="94" cy="122" r="54" fill="#C4B5FD" class="ab-moon-halo"/>
      {pixel_moon(94, 122, 34, "ab-m")}
      <g class="ab-cloud">{pixel_cloud(112, 134, 0.85, "#402675", 0.7)}</g>
      <g transform="translate(22, 100)">
        {skyline_layer(204, 268, 77, 94, "#160D30", 88, animate=True)}
      </g>
    </g>
    <!-- Window frame panes -->
    <rect x="22" y="34" width="204" height="334" rx="6" fill="none" stroke="#4D3685" stroke-width="5"/>
    <line x1="124" y1="34" x2="124" y2="368" stroke="#4D3685" stroke-width="4"/>
    <line x1="22" y1="208" x2="226" y2="208" stroke="#4D3685" stroke-width="4"/>
    <rect x="14" y="366" width="220" height="10" rx="2" fill="#3B2969"/>

    <!-- Formal executive desk surface -->
    <rect x="0" y="454" width="718" height="118" fill="#1F1532"/>
    <rect x="0" y="454" width="718" height="8" fill="#4B346E"/>
    <rect x="0" y="462" width="718" height="3" fill="#120B20" opacity="0.7"/>

    <!-- Left 3-drawer pedestal cabinet -->
    <g>
      <rect x="18" y="472" width="184" height="90" rx="3" fill="#2A1C42" stroke="#4D3673" stroke-width="1.6"/>
      <rect x="23" y="476" width="174" height="24" rx="2" fill="#362454" stroke="#5A3F85" stroke-width="1"/>
      <rect x="23" y="505" width="174" height="24" rx="2" fill="#362454" stroke="#5A3F85" stroke-width="1"/>
      <rect x="23" y="534" width="174" height="24" rx="2" fill="#362454" stroke="#5A3F85" stroke-width="1"/>
      <!-- Slim brushed-gold handles -->
      <rect x="92" y="486" width="36" height="3.5" rx="1.7" fill="{AMBER}" opacity="0.82"/>
      <rect x="92" y="515" width="36" height="3.5" rx="1.7" fill="{AMBER}" opacity="0.82"/>
      <rect x="92" y="544" width="36" height="3.5" rx="1.7" fill="{AMBER}" opacity="0.82"/>
      <!-- Subtle top lock keyhole -->
      <circle cx="186" cy="488" r="2.2" fill="#140D24" stroke="{AMBER}" stroke-width="0.9" opacity="0.8"/>
    </g>

    <!-- Center recessed modesty panel + tidy shelf & notebooks -->
    <g>
      <rect x="218" y="472" width="276" height="90" rx="3" fill="#160E26" stroke="#362454" stroke-width="1.2"/>
      <rect x="228" y="520" width="256" height="4" rx="1" fill="#3E2A61"/>
      <!-- Small stack of formal reference books -->
      <rect x="260" y="504" width="52" height="16" rx="1" fill="#3B2770" stroke="{LAVENDER}" stroke-width="0.8"/>
      <rect x="266" y="492" width="44" height="12" rx="1" fill="#134E4A" stroke="{MINT}" stroke-width="0.8"/>
      <rect x="272" y="509" width="28" height="2" fill="{LAVENDER}" opacity="0.5"/>
      <!-- Tiny router / dock status LED -->
      <rect x="424" y="508" width="44" height="12" rx="2" fill="#21163A" stroke="#4D3673" stroke-width="1"/>
      <circle cx="434" cy="514" r="2" fill="{MINT}" class="beacon"/>
      <circle cx="444" cy="514" r="2" fill="{CYAN}" opacity="0.7"/>
      <circle cx="454" cy="514" r="2" fill="{AMBER}" opacity="0.5"/>
    </g>

    <!-- Right 3-drawer pedestal cabinet -->
    <g>
      <rect x="510" y="472" width="190" height="90" rx="3" fill="#2A1C42" stroke="#4D3673" stroke-width="1.6"/>
      <rect x="515" y="476" width="180" height="24" rx="2" fill="#362454" stroke="#5A3F85" stroke-width="1"/>
      <rect x="515" y="505" width="180" height="24" rx="2" fill="#362454" stroke="#5A3F85" stroke-width="1"/>
      <rect x="515" y="534" width="180" height="24" rx="2" fill="#362454" stroke="#5A3F85" stroke-width="1"/>
      <!-- Slim brushed-gold handles -->
      <rect x="587" y="486" width="36" height="3.5" rx="1.7" fill="{AMBER}" opacity="0.82"/>
      <rect x="587" y="515" width="36" height="3.5" rx="1.7" fill="{AMBER}" opacity="0.82"/>
      <rect x="587" y="544" width="36" height="3.5" rx="1.7" fill="{AMBER}" opacity="0.82"/>
      <circle cx="527" cy="488" r="2.2" fill="#140D24" stroke="{AMBER}" stroke-width="0.9" opacity="0.8"/>
    </g>

    <!-- Pixel coffee mug with rising live steam on desk -->
    <g shape-rendering="crispEdges">
      <rect x="34" y="428" width="24" height="26" fill="#E9D5FF"/>
      <rect x="58" y="434" width="6" height="11" fill="#E9D5FF"/>
      <rect x="37" y="431" width="18" height="5" fill="#78350F"/>
      <rect x="40" y="416" width="3" height="9" fill="#FFFFFF" class="steam-1"/>
      <rect x="49" y="414" width="3" height="10" fill="#FFFFFF" class="steam-2"/>
    </g>

    <!-- Desk keyboard (glowing keys as developer types) -->
    <g shape-rendering="crispEdges">
      <rect x="116" y="446" width="82" height="9" rx="1" fill="#17102E" stroke="#5A3F85" stroke-width="1"/>
      <rect x="122" y="448" width="6" height="3" fill="{LAVENDER}" class="key-pulse-1"/>
      <rect x="132" y="448" width="6" height="3" fill="{CYAN}" class="key-pulse-2"/>
      <rect x="142" y="448" width="6" height="3" fill="{MINT}" class="key-pulse-1"/>
      <rect x="152" y="448" width="18" height="3" fill="{LAVENDER}" opacity="0.55"/>
      <rect x="174" y="448" width="6" height="3" fill="{CYAN}" class="key-pulse-1"/>
      <rect x="184" y="448" width="6" height="3" fill="{MINT}" class="key-pulse-2"/>
    </g>

    <!-- Extra-large glowing code editor window -->
    <rect x="246" y="34" width="464" height="432" rx="12" fill="#0F0B1F" stroke="{VIOLET}" stroke-width="2.3"/>
    <rect x="246" y="34" width="464" height="40" rx="12" fill="#1E153B"/>
    <rect x="246" y="56" width="464" height="18" fill="#1E153B"/>
    <circle cx="270" cy="54" r="6.5" fill="{CORAL}"/>
    <circle cx="290" cy="54" r="6.5" fill="{AMBER}"/>
    <circle cx="310" cy="54" r="6.5" fill="{MINT}"/>
    <text x="478" y="59" text-anchor="middle" fill="{TEXT_MUTED}" font-family='{FONT_MONO}' font-size="14">profile.ts &#8212; sriramprasath1209</text>
    {''.join(code_svg)}

    <!-- Stylized pixel developer silhouette actively typing at formal desk -->
    <g shape-rendering="crispEdges">
      <!-- Subtle ergonomic chair backrest behind hoodie -->
      <rect x="106" y="478" width="100" height="82" rx="8" fill="#18112B" stroke="#3E2A61" stroke-width="2"/>
      <!-- Soft ambient monitor light cast onto desk top -->
      <rect x="78" y="454" width="156" height="4" fill="{LAVENDER}" class="screen-rim" opacity="0.45"/>
      <!-- Shoulders / formal dark violet hoodie -->
      <rect x="96" y="460" width="120" height="112" rx="4" fill="#4C1D95"/>
      <rect x="110" y="460" width="92" height="112" fill="#5B21B6"/>
      <rect x="110" y="460" width="14" height="112" fill="#6D28D9" opacity="0.45"/>
      <rect x="188" y="460" width="14" height="112" fill="#7C3AED" opacity="0.45"/>
      <!-- Natural resting forearms tapering inward onto desk keyboard -->
      <g class="hand-l">
        <rect x="90" y="456" width="22" height="26" rx="2" fill="#4C1D95"/>
        <rect x="98" y="452" width="14" height="6" rx="1" fill="#D4A383" opacity="0.9"/>
      </g>
      <g class="hand-r">
        <rect x="200" y="456" width="22" height="26" rx="2" fill="#4C1D95"/>
        <rect x="200" y="452" width="14" height="6" rx="1" fill="#D4A383" opacity="0.9"/>
      </g>
      <!-- Collar / hood trim -->
      <rect x="122" y="442" width="68" height="20" fill="#3B1578"/>
      <!-- Head with gentle focused typing nod -->
      <g class="dev-head">
        <rect x="130" y="394" width="52" height="50" fill="#3B234A"/>
        <rect x="126" y="380" width="60" height="24" fill="#1E102E"/>
        <rect x="130" y="372" width="52" height="12" fill="#1E102E"/>
        <!-- Animated monitor light rim on right edge -->
        <rect x="178" y="400" width="4" height="36" fill="{LAVENDER}" class="screen-rim"/>
        <rect x="130" y="400" width="3" height="36" fill="{MOON_GOLD}" opacity="0.3"/>
        <!-- Headphones -->
        <rect x="120" y="400" width="10" height="28" fill="{MINT}"/>
        <rect x="182" y="400" width="10" height="28" fill="{MINT}"/>
        <rect x="126" y="368" width="60" height="6" fill="{LAVENDER}"/>
        <rect x="122" y="374" width="6" height="26" fill="{LAVENDER}"/>
        <rect x="184" y="374" width="6" height="26" fill="{LAVENDER}"/>
      </g>
    </g>

    <!-- Soft divider -->
    <line x1="720" y1="22" x2="720" y2="550" stroke="{BORDER}" stroke-width="1.5" stroke-dasharray="4 4"/>

    <!-- Right-side larger stat tiles -->
    {''.join(stat_svg)}
  </g>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="12" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
</svg>
"""


# ==============================================================================
# 3. TECH STACK (Pixel Night Market Stalls)
# ==============================================================================
def draw_market_badge(cx: float, cy: float, w: float, h: float, label: str, border_col: str, icon_kind: str) -> str:
    """Crisp dark pill badge with glowing outline and mini pixel icon (matches reference night market)."""
    ix = cx + 10
    iy = cy + (h - 14) / 2
    if icon_kind == "book":
        icon = (
            f'<g shape-rendering="crispEdges">'
            f'<rect x="{ix:.1f}" y="{iy:.1f}" width="12" height="14" rx="1" fill="{border_col}"/>'
            f'<rect x="{ix + 2:.1f}" y="{iy + 2:.1f}" width="8" height="10" fill="#FFFFFF" opacity="0.28"/>'
            f'<rect x="{ix:.1f}" y="{iy:.1f}" width="3" height="14" fill="#FFFFFF" opacity="0.45"/>'
            f'</g>'
        )
    elif icon_kind == "chip":
        icon = (
            f'<g shape-rendering="crispEdges" fill="{border_col}">'
            f'<rect x="{ix + 2:.1f}" y="{iy + 2:.1f}" width="10" height="10"/>'
            f'<rect x="{ix + 4:.1f}" y="{iy + 4:.1f}" width="6" height="6" fill="#17102E"/>'
            f'<rect x="{ix + 5:.1f}" y="{iy + 5:.1f}" width="4" height="4" fill="{border_col}"/>'
            f'<rect x="{ix + 4:.1f}" y="{iy:.1f}" width="2" height="2"/>'
            f'<rect x="{ix + 8:.1f}" y="{iy:.1f}" width="2" height="2"/>'
            f'<rect x="{ix + 4:.1f}" y="{iy + 12:.1f}" width="2" height="2"/>'
            f'<rect x="{ix + 8:.1f}" y="{iy + 12:.1f}" width="2" height="2"/>'
            f'<rect x="{ix:.1f}" y="{iy + 4:.1f}" width="2" height="2"/>'
            f'<rect x="{ix:.1f}" y="{iy + 8:.1f}" width="2" height="2"/>'
            f'<rect x="{ix + 12:.1f}" y="{iy + 4:.1f}" width="2" height="2"/>'
            f'<rect x="{ix + 12:.1f}" y="{iy + 8:.1f}" width="2" height="2"/>'
            f'</g>'
        )
    elif icon_kind == "flask":
        icon = (
            f'<g shape-rendering="crispEdges">'
            f'<rect x="{ix + 4:.1f}" y="{iy:.1f}" width="6" height="2" fill="#E2E8F0"/>'
            f'<rect x="{ix + 5:.1f}" y="{iy + 2:.1f}" width="4" height="4" fill="#CBD5E1"/>'
            f'<rect x="{ix + 2:.1f}" y="{iy + 6:.1f}" width="10" height="8" rx="1" fill="{border_col}"/>'
            f'<rect x="{ix + 4:.1f}" y="{iy + 8:.1f}" width="3" height="3" fill="#FFFFFF" opacity="0.55"/>'
            f'</g>'
        )
    else:  # container
        icon = (
            f'<g shape-rendering="crispEdges">'
            f'<rect x="{ix:.1f}" y="{iy + 2:.1f}" width="14" height="10" rx="1" fill="{border_col}"/>'
            f'<rect x="{ix + 3:.1f}" y="{iy + 4:.1f}" width="1.5" height="6" fill="#17102E" opacity="0.55"/>'
            f'<rect x="{ix + 6.2:.1f}" y="{iy + 4:.1f}" width="1.5" height="6" fill="#17102E" opacity="0.55"/>'
            f'<rect x="{ix + 9.5:.1f}" y="{iy + 4:.1f}" width="1.5" height="6" fill="#17102E" opacity="0.55"/>'
            f'</g>'
        )
    return (
        f'<g>'
        f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8" fill="#1B1330" stroke="{border_col}" stroke-width="1.8"/>'
        f'{icon}'
        f'<text x="{cx + 30:.1f}" y="{cy + h / 2 + 4.8:.1f}" fill="{TEXT_WHITE}" font-family=\'{FONT_SANS}\' font-size="13.5" font-weight="700">{esc(label)}</text>'
        f'</g>'
    )


def draw_market_stall(
    x: int, y: int, sw: int, sh: int, title: str,
    awning_col: str, icon_kind: str, rows: list[list[tuple[str, str]]],
    props_svg: str = "",
) -> str:
    """Detailed pixel night-market stall with striped cream awning, wood posts, shelves, counter & props."""
    # Wooden structural corner posts
    posts = (
        f'<rect x="{x + 4}" y="{y + 42}" width="10" height="{sh - 42}" fill="#7B553A"/>'
        f'<rect x="{x + 4}" y="{y + 42}" width="3" height="{sh - 42}" fill="#9D7252"/>'
        f'<rect x="{x + sw - 14}" y="{y + 42}" width="10" height="{sh - 42}" fill="#7B553A"/>'
        f'<rect x="{x + sw - 14}" y="{y + 42}" width="3" height="{sh - 42}" fill="#9D7252"/>'
    )

    # Dark dotted-wood back interior
    interior = (
        f'<rect x="{x + 12}" y="{y + 46}" width="{sw - 24}" height="{sh - 88}" fill="#1E142E"/>'
        f'<rect x="{x + 12}" y="{y + 46}" width="{sw - 24}" height="10" fill="#0F0919" opacity="0.55"/>'
    )

    # Wooden counter at bottom with slat grooves
    cy_base = y + sh - 46
    slats = []
    for sx in range(x + 12, x + sw - 12, 22):
        slats.append(f'<rect x="{sx}" y="{cy_base + 14}" width="2" height="28" fill="#462B1C"/>')
    counter = (
        f'<rect x="{x - 2}" y="{cy_base}" width="{sw + 4}" height="12" rx="1" fill="#A07553"/>'
        f'<rect x="{x - 2}" y="{cy_base + 8}" width="{sw + 4}" height="4" fill="#6D492F"/>'
        f'<rect x="{x + 4}" y="{cy_base + 12}" width="{sw - 8}" height="32" fill="#6B472E"/>'
        f'<rect x="{x + 4}" y="{cy_base + 38}" width="{sw - 8}" height="8" fill="#4D321F"/>'
        f'{"".join(slats)}'
    )

    # Striped cream + accent pixel awning
    stripe_w = 22
    awning_parts = []
    for i, ax in enumerate(range(x - 8, x + sw + 8, stripe_w)):
        cw = min(stripe_w, (x + sw + 8) - ax)
        col = "#F3EFFE" if i % 2 == 0 else awning_col
        shade = "#CFC3EB" if i % 2 == 0 else awning_col
        awning_parts.append(f'<rect x="{ax}" y="{y + 18}" width="{cw}" height="24" fill="{col}"/>')
        awning_parts.append(f'<rect x="{ax}" y="{y + 38}" width="{cw}" height="6" fill="{shade}" opacity="0.82"/>')
        # Tiny scalloped bottom lip
        awning_parts.append(f'<rect x="{ax + 2}" y="{y + 44}" width="{max(0, cw - 4)}" height="5" fill="{col}"/>')
    awning_parts.append(f'<rect x="{x - 8}" y="{y + 18}" width="{sw + 16}" height="4" fill="#FFFFFF" opacity="0.22"/>')

    # Centered rows of skill badges with full-width wooden shelves right beneath each row
    n_rows = len(rows)
    avail_top = y + 66
    avail_bot = cy_base - 52  # leave clean room for shopkeeper/props on bottom shelf!
    row_step = (avail_bot - avail_top) / max(1, n_rows)
    badge_h = 34
    badge_gap = 10

    shelf_svg = []
    badge_svg = []
    for r_idx, row in enumerate(rows):
        by = avail_top + r_idx * row_step + (row_step - badge_h) / 2 - 4
        # Full wooden shelf under every badge row
        shelf_y = by + badge_h + 3
        shelf_svg.append(
            f'<rect x="{x + 12}" y="{shelf_y:.1f}" width="{sw - 24}" height="7" fill="#8C6244"/>'
            f'<rect x="{x + 12}" y="{shelf_y + 5:.1f}" width="{sw - 24}" height="3" fill="#543824"/>'
        )
        def badge_w(text: str) -> float:
            tw = sum(9.5 if ch.isupper() else (5.0 if ch in "iljt., -/" else 7.6) for ch in text)
            return max(78.0, tw + 44.0)

        b_widths = [badge_w(lbl) for lbl, _ in row]
        total_w = sum(b_widths) + badge_gap * (len(row) - 1)
        bx = x + (sw - total_w) / 2
        for (lbl, bcol), bw in zip(row, b_widths):
            badge_svg.append(draw_market_badge(bx, by, bw, badge_h, lbl, bcol, icon_kind))
            bx += bw + badge_gap

    # Glowing framed signboard above awning
    sign_w = min(sw - 34, max(168, len(title) * 11.2 + 48))
    sign_x = x + (sw - sign_w) / 2
    signboard = (
        f'<rect x="{sign_x - 3:.1f}" y="{y - 26}" width="{sign_w + 6:.1f}" height="40" rx="10" fill="{awning_col}" class="sign-glow"/>'
        f'<rect x="{sign_x:.1f}" y="{y - 23}" width="{sign_w:.1f}" height="34" rx="8" fill="#171026" stroke="{awning_col}" stroke-width="2"/>'
        f'<rect x="{sign_x + 3:.1f}" y="{y - 20}" width="{sign_w - 6:.1f}" height="28" rx="6" fill="none" stroke="{awning_col}" stroke-width="0.9" opacity="0.45"/>'
        f'<text x="{x + sw / 2:.1f}" y="{y - 1}" text-anchor="middle" fill="{TEXT_WHITE}" font-family=\'{FONT_SANS}\' font-size="16" font-weight="800">{esc(title)}</text>'
    )

    return (
        f'<g>'
        f'{interior}'
        f'{posts}'
        f'{"".join(shelf_svg)}'
        f'{props_svg}'
        f'{"".join(badge_svg)}'
        f'{counter}'
        f'<g shape-rendering="crispEdges">{"".join(awning_parts)}</g>'
        f'{signboard}'
        f'</g>'
    )


def build_tech_stack() -> str:
    w, h = 900, 822

    # Subtle brick-wall pattern behind stalls
    brick_rects = []
    for row_i, by in enumerate(range(134, h - 54, 18)):
        offset = 0 if row_i % 2 == 0 else 24
        for bx in range(-24 + offset, w + 24, 48):
            shade = "#291E43" if (row_i + bx // 48) % 5 == 0 else "#22183A"
            brick_rects.append(f'<rect x="{bx}" y="{by}" width="45" height="15" rx="1" fill="{shade}"/>')

    # Warm hanging paper lanterns with natural wave breeze sway and candlelit ripple glow
    lanterns = []
    lcols = ["#F59E0B", "#F472B6", "#FDE047", "#A78BFA", "#FB923C", "#FBBF24", "#F472B6"]
    for i, lx in enumerate(range(34, w - 20, 64)):
        ly = 84 + (0 if i % 2 == 0 else 4)
        c = lcols[i % len(lcols)]
        delay = f"{(i * 0.32):.2f}s"
        gdelay = f"{(i * 0.24):.2f}s"
        lcls = "lan-a" if i % 2 == 0 else "lan-b"
        lanterns.append(
            f'<g class="{lcls}" style="transform-origin: {lx}px 68px; animation-delay: {delay};">'
            f'<line x1="{lx}" y1="68" x2="{lx}" y2="{ly - 10}" stroke="#6B5496" stroke-width="1.5"/>'
            f'<circle cx="{lx}" cy="{ly}" r="25" fill="{c}" opacity="0.16" class="lan-glow" style="animation-delay: {gdelay};"/>'
            f'<circle cx="{lx}" cy="{ly}" r="14" fill="#FFFBEB" opacity="0.08" class="lan-core" style="animation-delay: {gdelay};"/>'
            f'<rect x="{lx - 7}" y="{ly - 11}" width="14" height="3" fill="#4A2E1B"/>'
            f'<rect x="{lx - 9}" y="{ly - 8}" width="18" height="20" rx="3" fill="{c}"/>'
            f'<rect x="{lx - 5}" y="{ly - 6}" width="4" height="16" fill="#FFFFFF" opacity="0.38"/>'
            f'<rect x="{lx - 7}" y="{ly + 12}" width="14" height="3" fill="#4A2E1B"/>'
            f'</g>'
        )

    # Pixel props inside each stall (bottom shelf resting cleanly above counter y=base-46)
    # 1. Languages (x=24, y=134, w=276, h=290) -> counter top y = 378
    lang_props = (
        f'<g shape-rendering="crispEdges">'
        # Cute pixel shopkeeper (subtle eye blink)
        f'<rect x="74" y="346" width="34" height="32" fill="#60A5FA"/>'
        f'<rect x="80" y="324" width="22" height="22" fill="#E6B89C"/>'
        f'<rect x="78" y="318" width="26" height="9" fill="#1E102E"/>'
        f'<g class="eye-blink-a">'
        f'<rect x="84" y="333" width="3" height="3" fill="#140D24"/>'
        f'<rect x="95" y="333" width="3" height="3" fill="#140D24"/>'
        f'</g>'
        # Pastel stack of coding books
        f'<rect x="162" y="368" width="64" height="10" fill="#F9A8D4"/>'
        f'<rect x="168" y="358" width="56" height="10" fill="#FDE68A"/>'
        f'<rect x="158" y="348" width="62" height="10" fill="#A7F3D0"/>'
        f'<rect x="164" y="339" width="52" height="9" fill="#BAE6FD"/>'
        f'</g>'
    )

    # 2. AI/ML (x=324, y=134, w=552, h=290) -> counter top y = 378
    ai_props = (
        f'<g shape-rendering="crispEdges">'
        # Slowly rotating golden precision gear on left (center 380, 358)
        f'<g class="gear-spin">'
        f'<rect x="366" y="344" width="28" height="28" fill="#FBBF24"/>'
        f'<rect x="374" y="338" width="12" height="40" fill="#FBBF24"/>'
        f'<rect x="360" y="352" width="40" height="12" fill="#FBBF24"/>'
        f'<rect x="374" y="352" width="12" height="12" fill="#1E142E"/>'
        f'</g>'
        f'<rect x="412" y="354" width="32" height="22" rx="2" fill="#34D399"/>'
        f'<rect x="418" y="360" width="20" height="10" fill="#1E142E"/>'
        f'<rect x="421" y="363" width="6" height="4" fill="#34D399" class="led-pulse"/>'
        # Cute mini robot on right (breathing antenna LED & eyes)
        f'<rect x="812" y="314" width="4" height="10" fill="#94A3B8"/>'
        f'<circle cx="814" cy="312" r="10" fill="#F472B6" class="ant-halo"/>'
        f'<rect x="810" y="310" width="8" height="4" fill="#F472B6" class="led-pulse"/>'
        f'<rect x="794" y="324" width="40" height="26" fill="#E2E8F0"/>'
        f'<rect x="800" y="330" width="28" height="14" fill="#0F172A"/>'
        f'<g class="robot-eyes">'
        f'<rect x="805" y="334" width="6" height="6" fill="#34D399"/>'
        f'<rect x="817" y="334" width="6" height="6" fill="#34D399"/>'
        f'</g>'
        f'<rect x="798" y="352" width="32" height="26" fill="#CBD5E1"/>'
        f'<rect x="806" y="358" width="16" height="8" fill="#8B5CF6" class="led-pulse"/>'
        f'<rect x="786" y="354" width="10" height="16" fill="#94A3B8"/>'
        f'<rect x="832" y="354" width="10" height="16" fill="#94A3B8"/>'
        f'</g>'
    )

    # 3. Web & Frameworks (x=24, y=462, w=396, h=296) -> counter top y = 712
    web_props = (
        f'<g shape-rendering="crispEdges">'
        # Glowing potion bottles with subtle breathing aura
        f'<circle cx="63" cy="698" r="18" fill="#86EFAC" class="potion-glow-a"/>'
        f'<rect x="54" y="688" width="18" height="24" fill="#86EFAC"/>'
        f'<rect x="58" y="678" width="10" height="10" fill="#E2E8F0"/>'
        f'<rect x="57" y="692" width="5" height="8" fill="#FFFFFF" opacity="0.5"/>'
        f'<circle cx="98" cy="696" r="19" fill="#F9A8D4" class="potion-glow-b"/>'
        f'<rect x="88" y="684" width="20" height="28" fill="#F9A8D4"/>'
        f'<rect x="93" y="674" width="10" height="10" fill="#E2E8F0"/>'
        f'<rect x="92" y="689" width="5" height="9" fill="#FFFFFF" opacity="0.5"/>'
        # Tiny purple wizard shopkeeper (calm blink)
        f'<rect x="198" y="686" width="38" height="26" fill="#7C3AED"/>'
        f'<rect x="206" y="668" width="22" height="18" fill="#E6B89C"/>'
        f'<g class="eye-blink-b">'
        f'<rect x="210" y="674" width="3" height="3" fill="#140D24"/>'
        f'<rect x="221" y="674" width="3" height="3" fill="#140D24"/>'
        f'</g>'
        f'<rect x="198" y="662" width="38" height="6" fill="#5B21B6"/>'
        f'<rect x="206" y="654" width="22" height="8" fill="#6D28D9"/>'
        f'<rect x="213" y="650" width="8" height="4" fill="#FBBF24"/>'
        # Right potion flasks with subtle breathing aura
        f'<circle cx="343" cy="696" r="18" fill="#C4B5FD" class="potion-glow-b"/>'
        f'<rect x="334" y="686" width="18" height="26" fill="#C4B5FD"/>'
        f'<rect x="338" y="676" width="10" height="10" fill="#E2E8F0"/>'
        f'<circle cx="376" cy="698" r="18" fill="#7DD3FC" class="potion-glow-a"/>'
        f'<rect x="366" y="688" width="20" height="24" fill="#7DD3FC"/>'
        f'<rect x="371" y="678" width="10" height="10" fill="#E2E8F0"/>'
        f'</g>'
    )

    # 4. Data, Auth & Tools (x=444, y=462, w=432, h=296) -> counter top y = 712
    data_props = (
        f'<g shape-rendering="crispEdges">'
        # Stacked mini shipping containers on left
        f'<rect x="474" y="692" width="38" height="20" fill="#F97316"/>'
        f'<rect x="482" y="695" width="3" height="14" fill="#7C2D12" opacity="0.5"/>'
        f'<rect x="492" y="695" width="3" height="14" fill="#7C2D12" opacity="0.5"/>'
        f'<rect x="502" y="695" width="3" height="14" fill="#7C2D12" opacity="0.5"/>'
        f'<rect x="516" y="692" width="38" height="20" fill="#38BDF8"/>'
        f'<rect x="524" y="695" width="3" height="14" fill="#0C4A6E" opacity="0.5"/>'
        f'<rect x="534" y="695" width="3" height="14" fill="#0C4A6E" opacity="0.5"/>'
        f'<rect x="492" y="672" width="40" height="20" fill="#FBBF24"/>'
        f'<rect x="502" y="675" width="3" height="14" fill="#78350F" opacity="0.5"/>'
        f'<rect x="514" y="675" width="3" height="14" fill="#78350F" opacity="0.5"/>'
        # Engineer vendor in center (calm blink)
        f'<rect x="652" y="688" width="36" height="24" fill="#34D399"/>'
        f'<rect x="659" y="670" width="22" height="18" fill="#E6B89C"/>'
        f'<g class="eye-blink-a">'
        f'<rect x="663" y="676" width="3" height="3" fill="#140D24"/>'
        f'<rect x="674" y="676" width="3" height="3" fill="#140D24"/>'
        f'</g>'
        f'<rect x="652" y="664" width="36" height="6" fill="#92400E"/>'
        f'<rect x="659" y="657" width="22" height="7" fill="#D97706"/>'
        # Right tiny violet container + subtle sync status dot
        f'<rect x="804" y="694" width="42" height="18" fill="#A78BFA"/>'
        f'<rect x="812" y="697" width="3" height="12" fill="#3B0764" opacity="0.5"/>'
        f'<rect x="822" y="697" width="3" height="12" fill="#3B0764" opacity="0.5"/>'
        f'<rect x="832" y="697" width="3" height="12" fill="#3B0764" opacity="0.5"/>'
        f'<rect x="841" y="688" width="4" height="4" fill="#34D399" class="led-pulse"/>'
        f'</g>'
    )

    ts_css = COMMON_CSS + """
    /* Noticeable calm twinkling stars across sky */
    .twinkle { animation: ts-tw 1.9s ease-in-out infinite alternate; }
    .twinkle-slow { animation: ts-tw 3.1s ease-in-out infinite alternate-reverse; }
    @keyframes ts-tw { from { opacity: 0.14; } to { opacity: 1; } }

    /* Natural breeze wave across hanging lanterns */
    .lan-a { animation: ts-sway-a 3.4s ease-in-out infinite alternate; }
    .lan-b { animation: ts-sway-b 4.1s ease-in-out infinite alternate; }
    @keyframes ts-sway-a { from { transform: rotate(-4.8deg); } to { transform: rotate(4.8deg); } }
    @keyframes ts-sway-b { from { transform: rotate(4.4deg); } to { transform: rotate(-4.4deg); } }
    .lan-glow { opacity: 0.16; animation: ts-lglow 2.8s ease-in-out infinite alternate both; }
    @keyframes ts-lglow { from { opacity: 0.08; } to { opacity: 0.34; } }
    .lan-core { opacity: 0.08; animation: ts-lcore 2.8s ease-in-out infinite alternate both; }
    @keyframes ts-lcore { from { opacity: 0.04; } to { opacity: 0.20; } }

    /* Smooth visible parallax cloud drift and breathing moon halo */
    .ts-moon-halo { animation: ts-mh 5.2s ease-in-out infinite alternate; transform-origin: 320px 26px; }
    @keyframes ts-mh { from { opacity: 0.08; transform: scale(0.94); } to { opacity: 0.22; transform: scale(1.09); } }
    .ts-cloud-a { animation: ts-cd-a 16s ease-in-out infinite alternate; }
    .ts-cloud-b { animation: ts-cd-b 21s ease-in-out infinite alternate; }
    .ts-cloud-c { animation: ts-cd-c 25s ease-in-out infinite alternate; }
    @keyframes ts-cd-a { from { transform: translateX(-34px); } to { transform: translateX(68px); } }
    @keyframes ts-cd-b { from { transform: translateX(48px); } to { transform: translateX(-56px); } }
    @keyframes ts-cd-c { from { transform: translateX(-28px); } to { transform: translateX(42px); } }

    /* Subtle periodic shooting star across upper-right sky */
    .ts-shoot { animation: ts-sh 8.5s cubic-bezier(0.2, 0.6, 0.3, 1) infinite; opacity: 0; }
    @keyframes ts-sh {
      0%, 74% { opacity: 0; transform: translate(-24px, -12px); }
      78%     { opacity: 0.92; }
      90%     { opacity: 0; transform: translate(160px, 44px); }
      100%    { opacity: 0; transform: translate(160px, 44px); }
    }

    .win-a { animation: ts-wg 4.6s ease-in-out infinite alternate; }
    .win-b { animation: ts-wg 6.4s ease-in-out infinite alternate-reverse; }
    @keyframes ts-wg { from { opacity: 0.20; } to { opacity: 0.96; } }
    .beacon { animation: ts-bc 2.2s ease-in-out infinite; }
    @keyframes ts-bc { 0%, 100% { opacity: 0.18; } 50% { opacity: 1; } }

    /* Subtle signboard halo breathing */
    .sign-glow { animation: ts-sg 5.2s ease-in-out infinite alternate; }
    @keyframes ts-sg { from { opacity: 0.14; } to { opacity: 0.32; } }

    /* Precision rotating gear in AI/ML stall */
    .gear-spin { transform-origin: 380px 358px; animation: ts-rot 18s linear infinite; }
    @keyframes ts-rot { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

    /* Calm indicator LEDs, robot eyes, potion glows and natural shopkeeper blinks */
    .led-pulse { animation: ts-led 2.6s ease-in-out infinite; }
    @keyframes ts-led { 0%, 100% { opacity: 0.3; } 50% { opacity: 1; } }
    .ant-halo { animation: ts-ah 2.6s ease-in-out infinite; }
    @keyframes ts-ah { 0%, 100% { opacity: 0.06; } 50% { opacity: 0.28; } }
    .robot-eyes { animation: ts-re 3.8s ease-in-out infinite alternate; }
    @keyframes ts-re { from { opacity: 0.7; } to { opacity: 1; } }
    .potion-glow-a { animation: ts-pg 3.4s ease-in-out infinite alternate; }
    .potion-glow-b { animation: ts-pg 4.4s ease-in-out infinite alternate-reverse; }
    @keyframes ts-pg { from { opacity: 0.08; } to { opacity: 0.24; } }
    .eye-blink-a { animation: ts-blink 5.6s steps(1) infinite; }
    .eye-blink-b { animation: ts-blink 6.8s steps(1) 1.5s infinite; }
    @keyframes ts-blink { 0%, 95% { opacity: 1; } 96%, 100% { opacity: 0; } }

    @media (prefers-reduced-motion: reduce) {
      .twinkle, .twinkle-slow, .lan-a, .lan-b, .lan-glow, .lan-core,
      .ts-moon-halo, .ts-cloud-a, .ts-cloud-b, .ts-cloud-c, .ts-shoot,
      .win-a, .win-b, .beacon, .sign-glow, .gear-spin, .led-pulse,
      .ant-halo, .robot-eyes, .potion-glow-a, .potion-glow-b,
      .eye-blink-a, .eye-blink-b { animation: none; }
      .ts-shoot { opacity: 0; }
    }
    """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Tech Stack night market: Languages (Python, C/C++, JavaScript, HTML), AI/ML &amp; Data Science (scikit-learn, TF-IDF, Pandas, NumPy, NLTK, Ollama), Web &amp; Frameworks (FastAPI, Flask, Django, Node.js, Express.js, React, Tailwind CSS), Data, Auth &amp; Tools (SQLite, MySQL, MongoDB, SQLAlchemy, Node-RED, JWT, PBKDF2, Git, GitHub)">
  <defs>
    <linearGradient id="ts-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#090514"/>
      <stop offset="70%" stop-color="#1A1036"/>
      <stop offset="100%" stop-color="#2D1B56"/>
    </linearGradient>
    <linearGradient id="ts-m-moon" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFFBEB"/>
      <stop offset="100%" stop-color="#FDE68A"/>
    </linearGradient>
    <linearGradient id="ts-streak" x1="0" y1="0" x2="1" y2="0.28">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="100%" stop-color="#E9D5FF" stop-opacity="0.95"/>
    </linearGradient>
    <clipPath id="ts-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14"/></clipPath>
  </defs>
  <style>{ts_css}</style>
  <g clip-path="url(#ts-clip)">
    <!-- Night sky + live city backdrop -->
    <rect width="{w}" height="160" fill="url(#ts-sky)"/>
    {stars_layer(w, 124, 54, 505, 114)}
    <g class="ts-shoot">
      <line x1="650" y1="16" x2="720" y2="35" stroke="url(#ts-streak)" stroke-width="2" stroke-linecap="round"/>
      <circle cx="720" cy="35" r="2" fill="#FFFFFF"/>
    </g>
    <g class="ts-cloud-a">{pixel_cloud(54, 24, 1.35, "#3E2B69", 0.8)}</g>
    <g class="ts-cloud-c">{pixel_cloud(398, 28, 0.95, "#322258", 0.68)}</g>
    <g class="ts-cloud-b">{pixel_cloud(616, 20, 1.2, "#392761", 0.76)}</g>
    <circle cx="320" cy="26" r="54" fill="#C4B5FD" class="ts-moon-halo"/>
    {pixel_moon(320, 26, 28, "ts-m")}
    {skyline_layer(w, 138, 17, 66, "#160F2E", 33, animate=True)}

    <!-- Brick-wall alley behind stalls -->
    <rect x="0" y="134" width="{w}" height="{h - 134}" fill="#18102C"/>
    <g shape-rendering="crispEdges">{''.join(brick_rects)}</g>

    <!-- Horizontal cobblestone divider strip -->
    <rect x="0" y="428" width="{w}" height="10" fill="#120B21"/>
    <rect x="0" y="758" width="{w}" height="64" fill="#171026"/>
    <rect x="0" y="758" width="{w}" height="5" fill="#3B2963"/>

    <!-- Hanging string lights wire + glowing paper lanterns -->
    <line x1="0" y1="68" x2="{w}" y2="68" stroke="#6B5496" stroke-width="2"/>
    {''.join(lanterns)}

    <!-- ==================== 4 COZY NIGHT-MARKET STALLS ==================== -->
    {draw_market_stall(24, 134, 276, 290, "Languages", "#6BB8E8", "book", [
        [("Python", "#F472B6"), ("C / C++", "#60A5FA")],
        [("JavaScript", "#FBBF24"), ("HTML", "#FB7185")],
    ], lang_props)}

    {draw_market_stall(324, 134, 552, 290, "AI / ML & Data Science", "#A78BFA", "chip", [
        [("scikit-learn", "#A78BFA"), ("TF-IDF", "#38BDF8"), ("Pandas", "#34D399")],
        [("NumPy", "#FBBF24"), ("NLTK", "#F472B6"), ("Ollama", "#C084FC")],
    ], ai_props)}

    {draw_market_stall(24, 462, 396, 296, "Web & Frameworks", "#F472B6", "flask", [
        [("FastAPI", "#F472B6"), ("Flask", "#60A5FA"), ("Django", "#34D399")],
        [("Node.js", "#86EFAC"), ("Express.js", "#FBBF24")],
        [("React", "#38BDF8"), ("Tailwind CSS", "#A78BFA")],
    ], web_props)}

    {draw_market_stall(444, 462, 432, 296, "Data, Auth & Tools", "#2DD4BF", "container", [
        [("SQLite", "#FBBF24"), ("MySQL", "#60A5FA"), ("MongoDB", "#34D399")],
        [("SQLAlchemy", "#FB7185"), ("Node-RED", "#F87171"), ("JWT", "#FBBF24")],
        [("PBKDF2", "#2DD4BF"), ("Git", "#FB923C"), ("GitHub", "#A78BFA")],
    ], data_props)}

    <!-- Warm wooden bottom signposts -->
    <g>
      <rect x="114" y="774" width="164" height="34" rx="5" fill="#5A3D29" stroke="#C49A74" stroke-width="2"/>
      <text x="196" y="796" text-anchor="middle" fill="#FEF3C7" font-family='{FONT_SANS}' font-size="14" font-weight="700">AI Systems</text>

      <rect x="368" y="774" width="164" height="34" rx="5" fill="#5A3D29" stroke="#C49A74" stroke-width="2"/>
      <text x="450" y="796" text-anchor="middle" fill="#FEF3C7" font-family='{FONT_SANS}' font-size="14" font-weight="700">Full-Stack</text>

      <rect x="622" y="774" width="164" height="34" rx="5" fill="#5A3D29" stroke="#C49A74" stroke-width="2"/>
      <text x="704" y="796" text-anchor="middle" fill="#FEF3C7" font-family='{FONT_SANS}' font-size="14" font-weight="700">Python &amp; IIoT</text>
    </g>
  </g>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="14" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
</svg>
"""


# ==============================================================================
# 4. FEATURED PROJECT CARDS (2x2)
# ==============================================================================
def project_card(
    filename_id: str,
    tag: str,
    tag_col: str,
    title: str,
    desc1: str,
    desc2: str,
    chips: list[str],
    art_svg: str,
    btn_right: str = "Source Code",
    has_live: bool = False,
    extra_css: str = "",
) -> str:
    w, h = 440, 286
    chip_x = 20
    chip_parts = []
    for ch in chips:
        cw = max(50, len(ch) * 7.6 + 18)
        chip_parts.append(
            f'<rect x="{chip_x}" y="206" width="{cw:.0f}" height="22" rx="11" fill="#1E143B" stroke="{BORDER}" stroke-width="1.1"/>'
            f'<text x="{chip_x + cw / 2:.1f}" y="220.5" text-anchor="middle" fill="{LAVENDER}" font-family=\'{FONT_MONO}\' font-size="10.5" font-weight="600">{esc(ch)}</text>'
        )
        chip_x += int(cw) + 7

    if has_live:
        buttons = (
            f'<rect x="20" y="242" width="194" height="28" rx="6" fill="{VIOLET}"/>'
            f'<text x="117" y="260" text-anchor="middle" fill="{TEXT_WHITE}" font-family=\'{FONT_SANS}\' font-size="12" font-weight="700">View Repository</text>'
            f'<rect x="226" y="242" width="194" height="28" rx="6" fill="#10362F" stroke="{MINT}" stroke-width="1.3"/>'
            f'<circle cx="288" cy="256" r="3.5" fill="{MINT}"/>'
            f'<text x="331" y="260" text-anchor="middle" fill="{MINT}" font-family=\'{FONT_SANS}\' font-size="12" font-weight="700">Live Demo</text>'
        )
    else:
        buttons = (
            f'<rect x="20" y="242" width="194" height="28" rx="6" fill="{VIOLET}"/>'
            f'<text x="117" y="260" text-anchor="middle" fill="{TEXT_WHITE}" font-family=\'{FONT_SANS}\' font-size="12" font-weight="700">View Repository</text>'
            f'<rect x="226" y="242" width="194" height="28" rx="6" fill="#1C1436" stroke="{BORDER}" stroke-width="1.3"/>'
            f'<text x="323" y="260" text-anchor="middle" fill="{TEXT_MUTED}" font-family=\'{FONT_SANS}\' font-size="12" font-weight="600">{esc(btn_right)}</text>'
        )

    style_block = f"\n  <style>{COMMON_CSS}{extra_css}</style>" if extra_css else f"\n  <style>{COMMON_CSS}</style>"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(title)} — {esc(desc1)} {esc(desc2)}">
  <defs>
    <linearGradient id="pc-bg-{filename_id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1E133F"/>
      <stop offset="100%" stop-color="#110C22"/>
    </linearGradient>
    <clipPath id="pc-art-{filename_id}"><rect x="12" y="12" width="416" height="114" rx="8"/></clipPath>
  </defs>{style_block}
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="12" fill="url(#pc-bg-{filename_id})" stroke="{BORDER}" stroke-width="1.5"/>

  <!-- Mini illustration viewport -->
  <g clip-path="url(#pc-art-{filename_id})">
    <rect x="12" y="12" width="416" height="114" fill="#0D081D"/>
    {art_svg}
  </g>
  <rect x="12" y="12" width="416" height="114" rx="8" fill="none" stroke="{tag_col}" stroke-width="1.2" opacity="0.55"/>

  <!-- Category tag pill -->
  <rect x="20" y="20" width="{len(tag)*7.2 + 18:.0f}" height="20" rx="10" fill="#0D081D" opacity="0.88" stroke="{tag_col}" stroke-width="1"/>
  <text x="{20 + (len(tag)*7.2 + 18)/2:.1f}" y="34" text-anchor="middle" fill="{tag_col}" font-family='{FONT_MONO}' font-size="10" font-weight="700">{esc(tag)}</text>

  <!-- Title & description -->
  <text x="20" y="156" fill="{TEXT_WHITE}" font-family='{FONT_SANS}' font-size="19" font-weight="800">{esc(title)}</text>
  <text x="20" y="177" fill="{TEXT_MUTED}" font-family='{FONT_SANS}' font-size="12.5">{esc(desc1)}</text>
  <text x="20" y="194" fill="{TEXT_MUTED}" font-family='{FONT_SANS}' font-size="12.5">{esc(desc2)}</text>

  {''.join(chip_parts)}
  {buttons}
</svg>
"""


def build_projects() -> dict[str, str]:
    # 1. NOVAX-AI: Scanning glowing AI eye + flowing data packets + floating memory nodes
    novax_css = """
    .nx-pupil { animation: nx-scan 4.2s ease-in-out infinite; }
    @keyframes nx-scan {
      0%, 100% { transform: translateX(-7px); }
      50%      { transform: translateX(7px); }
    }
    .nx-halo { transform-origin: 220px 69px; animation: nx-pulse 3.4s ease-in-out infinite alternate; }
    @keyframes nx-pulse {
      from { opacity: 0.10; transform: scale(0.92); }
      to   { opacity: 0.28; transform: scale(1.12); }
    }
    .nx-node-l { animation: nx-bob 3.2s ease-in-out infinite alternate; }
    .nx-node-r { animation: nx-bob 3.6s ease-in-out infinite alternate-reverse; }
    @keyframes nx-bob {
      from { transform: translateY(-4px); }
      to   { transform: translateY(4px); }
    }
    .nx-pkt-l { animation: nx-flow-l 2.2s linear infinite; }
    @keyframes nx-flow-l {
      0%   { transform: translateX(0px); opacity: 0; }
      15%  { opacity: 1; }
      85%  { opacity: 1; }
      100% { transform: translateX(56px); opacity: 0; }
    }
    .nx-pkt-r { animation: nx-flow-r 2.2s linear -1.1s infinite; }
    @keyframes nx-flow-r {
      0%   { transform: translateX(0px); opacity: 0; }
      15%  { opacity: 1; }
      85%  { opacity: 1; }
      100% { transform: translateX(-56px); opacity: 0; }
    }
    .nx-dash { animation: nx-dashflow 2.8s linear infinite; }
    @keyframes nx-dashflow { to { stroke-dashoffset: -28; } }
    @media (prefers-reduced-motion: reduce) {
      .nx-pupil, .nx-halo, .nx-node-l, .nx-node-r, .nx-pkt-l, .nx-pkt-r, .nx-dash { animation: none; }
      .nx-pkt-l, .nx-pkt-r { opacity: 0; }
    }
    """
    novax_art = (
        f'<rect x="12" y="12" width="416" height="114" fill="#130B2E"/>'
        f'{stars_layer(428, 114, 16, 12, 110)}'
        f'<circle cx="220" cy="69" r="50" fill="{VIOLET}" opacity="0.18" class="nx-halo"/>'
        # Flowing dashed connectors + traveling packets
        f'<line x1="88" y1="69" x2="150" y2="69" stroke="{MINT}" stroke-width="2" stroke-dasharray="4 3" class="nx-dash"/>'
        f'<line x1="290" y1="69" x2="352" y2="69" stroke="{PINK}" stroke-width="2" stroke-dasharray="4 3" class="nx-dash"/>'
        f'<circle cx="92" cy="69" r="3.5" fill="{MINT}" opacity="0" class="nx-pkt-l"/>'
        f'<circle cx="348" cy="69" r="3.5" fill="{PINK}" opacity="0" class="nx-pkt-r"/>'
        # Center AI eye housing
        f'<rect x="150" y="34" width="140" height="70" rx="10" fill="#1C1240" stroke="{LAVENDER}" stroke-width="2"/>'
        f'<ellipse cx="220" cy="69" rx="38" ry="21" fill="#0D081F" stroke="{CYAN}" stroke-width="2"/>'
        f'<g class="nx-pupil">'
        f'<circle cx="220" cy="69" r="14" fill="{VIOLET}"/>'
        f'<circle cx="220" cy="69" r="7" fill="#0D081F"/>'
        f'<rect x="215" y="64" width="5" height="5" fill="#FFFFFF"/>'
        f'</g>'
        # Floating memory nodes
        f'<g class="nx-node-l">'
        f'<rect x="64" y="55" width="28" height="28" rx="6" fill="#1E143B" stroke="{MINT}" stroke-width="1.8"/>'
        f'<rect x="72" y="63" width="12" height="12" fill="{MINT}"/>'
        f'</g>'
        f'<g class="nx-node-r">'
        f'<rect x="348" y="55" width="28" height="28" rx="6" fill="#1E143B" stroke="{PINK}" stroke-width="1.8"/>'
        f'<rect x="356" y="63" width="12" height="12" fill="{PINK}"/>'
        f'</g>'
    )

    # 2. trust-management-portal: Animated live dashboard bars + status pulse + laser QR scanner
    trust_css = """
    .tr-bar { transform-box: fill-box; transform-origin: bottom; animation: tr-rise 2.6s ease-in-out infinite alternate; }
    .tr-b1 { animation-delay: -0.2s; }
    .tr-b2 { animation-delay: -0.9s; }
    .tr-b3 { animation-delay: -1.6s; }
    .tr-b4 { animation-delay: -0.5s; }
    .tr-b5 { animation-delay: -1.3s; }
    @keyframes tr-rise {
      0%   { transform: scaleY(0.58); }
      100% { transform: scaleY(1.06); }
    }
    .tr-dot { animation: tr-ping 1.8s ease-in-out infinite alternate; }
    @keyframes tr-ping { from { opacity: 0.35; } to { opacity: 1; } }
    .tr-row { animation: tr-rowp 3.0s ease-in-out infinite alternate; }
    @keyframes tr-rowp { from { opacity: 0.3; } to { opacity: 0.85; } }
    .tr-qr-line { animation: tr-scan 2.4s ease-in-out infinite alternate; }
    @keyframes tr-scan {
      0%   { transform: translateY(0px); opacity: 0.9; }
      100% { transform: translateY(34px); opacity: 0.9; }
    }
    .tr-qr-wrap { animation: tr-float 3.8s ease-in-out infinite alternate; }
    @keyframes tr-float { from { transform: translateY(-3px); } to { transform: translateY(3px); } }
    @media (prefers-reduced-motion: reduce) {
      .tr-bar, .tr-dot, .tr-row, .tr-qr-line, .tr-qr-wrap { animation: none; }
      .tr-qr-line { opacity: 0; }
    }
    """
    trust_art = (
        f'<rect x="12" y="12" width="416" height="114" fill="#10182E"/>'
        f'{stars_layer(428, 114, 14, 24, 90)}'
        f'<rect x="132" y="26" width="176" height="90" rx="8" fill="#192140" stroke="{MINT}" stroke-width="2"/>'
        f'<rect x="142" y="36" width="46" height="70" rx="4" fill="#11172E"/>'
        f'<rect x="148" y="44" width="34" height="7" rx="2" fill="{MINT}"/>'
        f'<rect x="148" y="58" width="28" height="6" rx="2" fill="{LAVENDER}" opacity="0.6" class="tr-row"/>'
        f'<rect x="148" y="70" width="32" height="6" rx="2" fill="{LAVENDER}" opacity="0.5" class="tr-row" style="animation-delay:-0.8s;"/>'
        f'<rect x="148" y="82" width="24" height="6" rx="2" fill="{LAVENDER}" opacity="0.4" class="tr-row" style="animation-delay:-1.6s;"/>'
        # Animated dashboard bars
        f'<g shape-rendering="crispEdges">'
        f'<rect x="200" y="76" width="16" height="28" fill="{CYAN}" class="tr-bar tr-b1"/>'
        f'<rect x="222" y="58" width="16" height="46" fill="{MINT}" class="tr-bar tr-b2"/>'
        f'<rect x="244" y="68" width="16" height="36" fill="{VIOLET}" class="tr-bar tr-b3"/>'
        f'<rect x="266" y="46" width="16" height="58" fill="{AMBER}" class="tr-bar tr-b4"/>'
        f'<rect x="288" y="62" width="10" height="42" fill="{PINK}" class="tr-bar tr-b5"/>'
        f'</g>'
        f'<circle cx="294" cy="40" r="6" fill="{MINT}" opacity="0.85" class="tr-dot"/>'
        # Floating QR card badge with animated mint scan laser
        f'<g class="tr-qr-wrap">'
        f'<rect x="334" y="54" width="38" height="38" rx="4" fill="#FFFFFF"/>'
        f'<g shape-rendering="crispEdges" fill="#140E28">'
        f'<rect x="339" y="59" width="10" height="10"/><rect x="357" y="59" width="10" height="10"/>'
        f'<rect x="339" y="77" width="10" height="10"/><rect x="353" y="73" width="6" height="6"/>'
        f'<rect x="361" y="81" width="6" height="6"/>'
        f'</g>'
        f'<rect x="332" y="55" width="42" height="2.6" rx="1.3" fill="{MINT}" class="tr-qr-line"/>'
        f'</g>'
    )

    # 3. PhishGuard: Bobbing alert envelope + traveling scan packet + glowing shield + DFA pulses
    phish_css = """
    .ph-env { animation: ph-bob 3.2s ease-in-out infinite alternate; }
    @keyframes ph-bob { from { transform: translateY(-3px); } to { transform: translateY(3px); } }
    .ph-alert { animation: ph-blink 1.4s ease-in-out infinite alternate; }
    @keyframes ph-blink { from { opacity: 0.45; } to { opacity: 1; } }
    .ph-pkt { animation: ph-shoot 2.0s linear infinite; }
    @keyframes ph-shoot {
      0%   { transform: translateX(0px); opacity: 0; }
      15%  { opacity: 1; }
      85%  { opacity: 1; }
      100% { transform: translateX(44px); opacity: 0; }
    }
    .ph-shield { transform-box: fill-box; transform-origin: center; animation: ph-guard 2.8s ease-in-out infinite alternate; }
    @keyframes ph-guard {
      from { transform: scale(0.97); }
      to   { transform: scale(1.04); }
    }
    .ph-dash { animation: ph-dflow 2.4s linear infinite; }
    @keyframes ph-dflow { to { stroke-dashoffset: -24; } }
    .ph-dfa-pkt { animation: ph-dpkt 2.4s linear -0.8s infinite; }
    @keyframes ph-dpkt {
      0%   { transform: translateX(0px); opacity: 0; }
      20%  { opacity: 1; }
      80%  { opacity: 1; }
      100% { transform: translateX(44px); opacity: 0; }
    }
    .ph-n-ok { animation: ph-glow 2.2s ease-in-out infinite alternate; }
    .ph-n-bad { animation: ph-glow 2.2s ease-in-out infinite alternate-reverse; }
    @keyframes ph-glow { from { opacity: 0.45; } to { opacity: 1; } }
    @media (prefers-reduced-motion: reduce) {
      .ph-env, .ph-alert, .ph-pkt, .ph-shield, .ph-dash, .ph-dfa-pkt, .ph-n-ok, .ph-n-bad { animation: none; }
      .ph-pkt, .ph-dfa-pkt { opacity: 0; }
    }
    """
    phish_art = (
        f'<rect x="12" y="12" width="416" height="114" fill="#190E29"/>'
        f'{stars_layer(428, 114, 14, 38, 100)}'
        # Left email envelope bobbing
        f'<g class="ph-env">'
        f'<rect x="64" y="52" width="76" height="48" rx="5" fill="#231747" stroke="{CORAL}" stroke-width="2"/>'
        f'<path d="M 66 54 L 102 80 L 138 54" fill="none" stroke="{CORAL}" stroke-width="2"/>'
        f'<g class="ph-alert">'
        f'<rect x="120" y="44" width="22" height="16" rx="4" fill="{CORAL}"/>'
        f'<text x="131" y="56" text-anchor="middle" fill="#FFFFFF" font-family=\'{FONT_MONO}\' font-size="11" font-weight="800">!</text>'
        f'</g>'
        f'</g>'
        # Animated scan beam & amber packet
        f'<line x1="142" y1="74" x2="188" y2="74" stroke="{AMBER}" stroke-width="2" stroke-dasharray="5 3" class="ph-dash"/>'
        f'<circle cx="144" cy="74" r="3.5" fill="{AMBER}" opacity="0" class="ph-pkt"/>'
        # Center pulsing shield
        f'<g class="ph-shield">'
        f'<path d="M 220 26 L 260 40 L 256 80 L 220 108 L 184 80 L 180 40 Z" fill="#24154B" stroke="{MINT}" stroke-width="2.5"/>'
        f'<path d="M 206 67 L 216 77 L 236 55" fill="none" stroke="{MINT}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        f'</g>'
        # Right DFA nodes with traveling signal
        f'<line x1="260" y1="74" x2="306" y2="74" stroke="{LAVENDER}" stroke-width="2"/>'
        f'<circle cx="262" cy="74" r="3.2" fill="{CYAN}" opacity="0" class="ph-dfa-pkt"/>'
        f'<circle cx="318" cy="74" r="11" fill="#1F143D" stroke="{CYAN}" stroke-width="2"/>'
        f'<line x1="329" y1="68" x2="358" y2="54" stroke="{CYAN}" stroke-width="1.8"/>'
        f'<line x1="329" y1="80" x2="358" y2="92" stroke="{PINK}" stroke-width="1.8"/>'
        f'<circle cx="366" cy="52" r="9" fill="#1F143D" stroke="{MINT}" stroke-width="2" class="ph-n-ok"/>'
        f'<circle cx="366" cy="94" r="9" fill="#1F143D" stroke="{CORAL}" stroke-width="2" class="ph-n-bad"/>'
    )

    # 4. movie-recommendation-system: Rotating film reel + flowing cosine beams + cascading cards
    movie_css = """
    .mv-reel { transform-origin: 104px 69px; animation: mv-spin 11s linear infinite; }
    @keyframes mv-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
    .mv-beam { animation: mv-dash 2.2s linear infinite; }
    @keyframes mv-dash { to { stroke-dashoffset: -28; } }
    .mv-c1 { animation: mv-float 3.0s ease-in-out infinite alternate; }
    .mv-c2 { animation: mv-float 3.0s ease-in-out -1.0s infinite alternate; }
    .mv-c3 { animation: mv-float 3.0s ease-in-out -2.0s infinite alternate; }
    @keyframes mv-float {
      from { transform: translateY(-4px); }
      to   { transform: translateY(4px); }
    }
    .mv-score { transform-box: fill-box; transform-origin: left; animation: mv-sc 2.8s ease-in-out infinite alternate; }
    @keyframes mv-sc { from { transform: scaleX(0.55); } to { transform: scaleX(1.0); } }
    @media (prefers-reduced-motion: reduce) {
      .mv-reel, .mv-beam, .mv-c1, .mv-c2, .mv-c3, .mv-score { animation: none; }
    }
    """
    movie_art = (
        f'<rect x="12" y="12" width="416" height="114" fill="#151030"/>'
        f'{stars_layer(428, 114, 16, 51, 100)}'
        # Cosine similarity animated dashed beams
        f'<path d="M 140 60 L 190 46" stroke="{AMBER}" stroke-width="1.6" stroke-dasharray="4 3" opacity="0.85" class="mv-beam"/>'
        f'<path d="M 140 78 L 190 92" stroke="{PINK}" stroke-width="1.6" stroke-dasharray="4 3" opacity="0.85" class="mv-beam"/>'
        # Three cascading floating poster cards
        f'<g class="mv-c1">'
        f'<rect x="192" y="34" width="54" height="72" rx="5" fill="#2D1D5C" stroke="{PINK}" stroke-width="1.8"/>'
        f'<rect x="200" y="44" width="38" height="36" rx="3" fill="{PINK}" opacity="0.35"/>'
        f'<rect x="200" y="88" width="38" height="6" rx="2" fill="{AMBER}" class="mv-score"/>'
        f'</g>'
        f'<g class="mv-c2">'
        f'<rect x="256" y="42" width="54" height="64" rx="5" fill="#24184A" stroke="{CYAN}" stroke-width="1.8"/>'
        f'<rect x="264" y="52" width="38" height="30" rx="3" fill="{CYAN}" opacity="0.35"/>'
        f'<rect x="264" y="88" width="30" height="6" rx="2" fill="{MINT}" class="mv-score" style="animation-delay:-0.9s;"/>'
        f'</g>'
        f'<g class="mv-c3">'
        f'<rect x="320" y="48" width="54" height="58" rx="5" fill="#1D143D" stroke="{LAVENDER}" stroke-width="1.5"/>'
        f'<rect x="328" y="58" width="38" height="24" rx="3" fill="{LAVENDER}" opacity="0.3"/>'
        f'<rect x="328" y="88" width="24" height="6" rx="2" fill="{CYAN}" class="mv-score" style="animation-delay:-1.7s;"/>'
        f'</g>'
        # Rotating film reel on left
        f'<g class="mv-reel">'
        f'<circle cx="104" cy="69" r="36" fill="#25184C" stroke="{AMBER}" stroke-width="2.5"/>'
        f'<circle cx="104" cy="69" r="9" fill="#0D081D" stroke="{AMBER}" stroke-width="2"/>'
        f'<circle cx="104" cy="48" r="6" fill="#0D081D"/>'
        f'<circle cx="104" cy="90" r="6" fill="#0D081D"/>'
        f'<circle cx="83" cy="69" r="6" fill="#0D081D"/>'
        f'<circle cx="125" cy="69" r="6" fill="#0D081D"/>'
        f'</g>'
    )

    # 5. CampusQuery: Floating blinking bot + live chat dots + flowing KB packets
    campus_css = """
    .cq-bot { animation: cq-bob 3.0s ease-in-out infinite alternate; }
    @keyframes cq-bob { from { transform: translateY(-3.5px); } to { transform: translateY(3.5px); } }
    .cq-eyes { animation: cq-blink 4.6s steps(1) infinite; }
    @keyframes cq-blink { 0%, 92% { opacity: 1; } 93%, 100% { opacity: 0; } }
    .cq-ant { animation: cq-pulse 1.8s ease-in-out infinite alternate; }
    @keyframes cq-pulse { from { opacity: 0.35; } to { opacity: 1; } }
    .cq-dash { animation: cq-flow 2.4s linear infinite; }
    @keyframes cq-flow { to { stroke-dashoffset: -28; } }
    .cq-pkt-1 { animation: cq-go1 2.0s linear infinite; }
    @keyframes cq-go1 {
      0%   { transform: translateX(0px); opacity: 0; }
      15%  { opacity: 1; }
      85%  { opacity: 1; }
      100% { transform: translateX(34px); opacity: 0; }
    }
    .cq-pkt-2 { animation: cq-go2 2.0s linear -1.0s infinite; }
    @keyframes cq-go2 {
      0%   { transform: translateX(0px); opacity: 0; }
      15%  { opacity: 1; }
      85%  { opacity: 1; }
      100% { transform: translateX(30px); opacity: 0; }
    }
    .cq-bubble-u { animation: cq-bub 3.2s ease-in-out infinite alternate; }
    .cq-bubble-b { animation: cq-bub 3.2s ease-in-out -1.6s infinite alternate; }
    @keyframes cq-bub { from { opacity: 0.68; } to { opacity: 1; } }
    .cq-kb { animation: cq-kbp 2.4s ease-in-out infinite alternate; }
    @keyframes cq-kbp { from { opacity: 0.45; } to { opacity: 1; } }
    @media (prefers-reduced-motion: reduce) {
      .cq-bot, .cq-eyes, .cq-ant, .cq-dash, .cq-pkt-1, .cq-pkt-2,
      .cq-bubble-u, .cq-bubble-b, .cq-kb { animation: none; }
      .cq-pkt-1, .cq-pkt-2 { opacity: 0; }
    }
    """
    campus_art = (
        f'<rect x="12" y="12" width="416" height="114" fill="#0E162B"/>'
        f'{stars_layer(428, 114, 15, 67, 106)}'
        # Floating blinking bot avatar on left (clear below tag pill)
        f'<g class="cq-bot">'
        f'<rect x="64" y="59" width="46" height="40" rx="8" fill="#182242" stroke="{CYAN}" stroke-width="2"/>'
        f'<line x1="87" y1="50" x2="87" y2="59" stroke="{CYAN}" stroke-width="2"/>'
        f'<circle cx="87" cy="49" r="3.5" fill="{MINT}" class="cq-ant"/>'
        f'<rect x="73" y="69" width="28" height="18" rx="4" fill="#0C1324"/>'
        f'<g class="cq-eyes">'
        f'<rect x="78" y="75" width="6" height="6" rx="1" fill="{MINT}"/>'
        f'<rect x="90" y="75" width="6" height="6" rx="1" fill="{MINT}"/>'
        f'</g>'
        f'</g>'
        # Dashed connector + traveling cyan packet
        f'<line x1="110" y1="79" x2="146" y2="79" stroke="{CYAN}" stroke-width="2" stroke-dasharray="4 3" class="cq-dash"/>'
        f'<circle cx="112" cy="79" r="3.2" fill="{CYAN}" opacity="0" class="cq-pkt-1"/>'
        # Center chat exchange panel
        f'<rect x="146" y="26" width="136" height="88" rx="9" fill="#141C38" stroke="{LAVENDER}" stroke-width="1.6" opacity="0.96"/>'
        # User query bubble (top-right inside chat)
        f'<g class="cq-bubble-u">'
        f'<rect x="184" y="36" width="88" height="22" rx="6" fill="#231D4B" stroke="{CYAN}" stroke-width="1.4"/>'
        f'<rect x="194" y="45" width="48" height="4" rx="2" fill="{CYAN}" opacity="0.85"/>'
        f'<rect x="247" y="45" width="16" height="4" rx="2" fill="{LAVENDER}" opacity="0.55"/>'
        f'</g>'
        # Bot reply bubble (middle-left inside chat)
        f'<g class="cq-bubble-b">'
        f'<rect x="156" y="64" width="102" height="24" rx="6" fill="#102C33" stroke="{MINT}" stroke-width="1.4"/>'
        f'<circle cx="167" cy="76" r="3.5" fill="{MINT}" class="cq-ant"/>'
        f'<rect x="176" y="71" width="54" height="3.5" rx="1.7" fill="{TEXT_WHITE}" opacity="0.85"/>'
        f'<rect x="176" y="78" width="38" height="3.5" rx="1.7" fill="{MINT}" opacity="0.7"/>'
        f'</g>'
        # Follow-up prompt bar
        f'<rect x="156" y="95" width="116" height="12" rx="4" fill="#0D1226" stroke="{BORDER}" stroke-width="1"/>'
        f'<rect x="163" y="99" width="38" height="4" rx="2" fill="{TEXT_DIM}" opacity="0.65"/>'
        f'<circle cx="263" cy="101" r="3" fill="{CYAN}" class="cq-ant"/>'
        # Dashed connector + traveling amber packet to JSON KB
        f'<line x1="282" y1="69" x2="314" y2="69" stroke="{AMBER}" stroke-width="2" stroke-dasharray="4 3" class="cq-dash"/>'
        f'<circle cx="284" cy="69" r="3.2" fill="{AMBER}" opacity="0" class="cq-pkt-2"/>'
        # JSON KB node cluster on right
        f'<rect x="314" y="51" width="42" height="36" rx="6" fill="#1E183D" stroke="{AMBER}" stroke-width="1.8"/>'
        f'<text x="335" y="74" text-anchor="middle" fill="{AMBER}" font-family=\'{FONT_MONO}\' font-size="14" font-weight="800">{{}}</text>'
        f'<line x1="356" y1="59" x2="374" y2="45" stroke="{LAVENDER}" stroke-width="1.5"/>'
        f'<line x1="356" y1="69" x2="376" y2="69" stroke="{CYAN}" stroke-width="1.5"/>'
        f'<line x1="356" y1="79" x2="374" y2="93" stroke="{MINT}" stroke-width="1.5"/>'
        f'<rect x="372" y="36" width="18" height="16" rx="4" fill="#1A1536" stroke="{LAVENDER}" stroke-width="1.5" class="cq-kb"/>'
        f'<rect x="376" y="61" width="18" height="16" rx="4" fill="#1A1536" stroke="{CYAN}" stroke-width="1.5" class="cq-kb" style="animation-delay:-0.8s;"/>'
        f'<rect x="372" y="86" width="18" height="16" rx="4" fill="#1A1536" stroke="{MINT}" stroke-width="1.5" class="cq-kb" style="animation-delay:-1.6s;"/>'
    )

    # 6. Tic-Tac-Toe-AI: Glowing win beam + traveling search dots + cascading Minimax tree pulse
    ttt_css = """
    .tt-pill { animation: tt-bob 3.2s ease-in-out infinite alternate; }
    @keyframes tt-bob { from { transform: translateY(-3px); } to { transform: translateY(3px); } }
    .tt-win { animation: tt-winp 1.8s ease-in-out infinite alternate; }
    @keyframes tt-winp { from { opacity: 0.25; } to { opacity: 0.95; } }
    .tt-dash { animation: tt-flow 2.4s linear infinite; }
    @keyframes tt-flow { to { stroke-dashoffset: -28; } }
    .tt-pkt-l { animation: tt-gl 2.0s linear infinite; }
    @keyframes tt-gl {
      0%   { transform: translateX(0px); opacity: 0; }
      15%  { opacity: 1; }
      85%  { opacity: 1; }
      100% { transform: translateX(36px); opacity: 0; }
    }
    .tt-pkt-r { animation: tt-gr 2.0s linear -1.0s infinite; }
    @keyframes tt-gr {
      0%   { transform: translateX(0px); opacity: 0; }
      15%  { opacity: 1; }
      85%  { opacity: 1; }
      100% { transform: translateX(38px); opacity: 0; }
    }
    .tt-n1 { animation: tt-seq 2.4s ease-in-out 0s infinite alternate; }
    .tt-n2 { animation: tt-seq 2.4s ease-in-out 0.6s infinite alternate; }
    .tt-n3 { animation: tt-seq 2.4s ease-in-out 1.2s infinite alternate; }
    @keyframes tt-seq { from { opacity: 0.42; } to { opacity: 1; } }
    .tt-prune { animation: tt-pr 1.6s ease-in-out infinite alternate; }
    @keyframes tt-pr { from { opacity: 0.35; } to { opacity: 1; } }
    @media (prefers-reduced-motion: reduce) {
      .tt-pill, .tt-win, .tt-dash, .tt-pkt-l, .tt-pkt-r,
      .tt-n1, .tt-n2, .tt-n3, .tt-prune { animation: none; }
      .tt-pkt-l, .tt-pkt-r { opacity: 0; }
    }
    """
    ttt_art = (
        f'<rect x="12" y="12" width="416" height="114" fill="#170F2B"/>'
        f'{stars_layer(428, 114, 15, 92, 108)}'
        # Left bobbing alpha-beta pruning badge
        f'<g class="tt-pill">'
        f'<rect x="64" y="56" width="60" height="36" rx="8" fill="#211640" stroke="{AMBER}" stroke-width="1.8"/>'
        f'<text x="94" y="79" text-anchor="middle" fill="{AMBER}" font-family=\'{FONT_MONO}\' font-size="14" font-weight="800">&#945; &#183; &#946;</text>'
        f'</g>'
        f'<line x1="124" y1="74" x2="162" y2="74" stroke="{AMBER}" stroke-width="2" stroke-dasharray="4 3" class="tt-dash"/>'
        f'<circle cx="126" cy="74" r="3.2" fill="{AMBER}" opacity="0" class="tt-pkt-l"/>'
        # Center 3x3 Tic-Tac-Toe board (84x84, 28px cells)
        f'<rect x="162" y="28" width="84" height="84" rx="10" fill="#1C1338" stroke="{LAVENDER}" stroke-width="2"/>'
        f'<line x1="190" y1="34" x2="190" y2="106" stroke="{BORDER}" stroke-width="2"/>'
        f'<line x1="218" y1="34" x2="218" y2="106" stroke="{BORDER}" stroke-width="2"/>'
        f'<line x1="168" y1="56" x2="240" y2="56" stroke="{BORDER}" stroke-width="2"/>'
        f'<line x1="168" y1="84" x2="240" y2="84" stroke="{BORDER}" stroke-width="2"/>'
        # Pulsing winning glow line across main diagonal
        f'<line x1="169" y1="35" x2="239" y2="105" stroke="{AMBER}" stroke-width="3.5" stroke-linecap="round" opacity="0.55" class="tt-win"/>'
        # X marks (coral)
        f'<g stroke="{CORAL}" stroke-width="3" stroke-linecap="round">'
        f'<line x1="170" y1="36" x2="182" y2="48"/><line x1="182" y1="36" x2="170" y2="48"/>'
        f'<line x1="198" y1="64" x2="210" y2="76"/><line x1="210" y1="64" x2="198" y2="76"/>'
        f'<line x1="226" y1="92" x2="238" y2="104"/><line x1="238" y1="92" x2="226" y2="104"/>'
        f'</g>'
        # O marks (mint)
        f'<g fill="none" stroke="{MINT}" stroke-width="2.6">'
        f'<circle cx="232" cy="42" r="6.5"/>'
        f'<circle cx="176" cy="98" r="6.5"/>'
        f'</g>'
        # Connector + traveling cyan dot to Minimax tree
        f'<line x1="246" y1="74" x2="286" y2="74" stroke="{CYAN}" stroke-width="2" stroke-dasharray="4 3" class="tt-dash"/>'
        f'<circle cx="248" cy="74" r="3.2" fill="{CYAN}" opacity="0" class="tt-pkt-r"/>'
        # Right Minimax search tree (root -> 2 nodes -> leaves with 1 pruned branch)
        f'<line x1="336" y1="36" x2="306" y2="68" stroke="{MINT}" stroke-width="1.8"/>'
        f'<line x1="336" y1="36" x2="366" y2="68" stroke="{LAVENDER}" stroke-width="1.8" opacity="0.6"/>'
        f'<line x1="306" y1="68" x2="294" y2="100" stroke="{MINT}" stroke-width="1.6"/>'
        f'<line x1="306" y1="68" x2="320" y2="100" stroke="{CYAN}" stroke-width="1.6"/>'
        f'<line x1="366" y1="68" x2="352" y2="100" stroke="{TEXT_DIM}" stroke-width="1.5" stroke-dasharray="3 3" opacity="0.65"/>'
        f'<line x1="366" y1="68" x2="380" y2="100" stroke="{CORAL}" stroke-width="1.5" stroke-dasharray="3 3" opacity="0.65"/>'
        # Pulsing prune cross on dashed branch
        f'<g stroke="{CORAL}" stroke-width="2.2" stroke-linecap="round" class="tt-prune">'
        f'<line x1="369" y1="80" x2="377" y2="88"/><line x1="377" y1="80" x2="369" y2="88"/>'
        f'</g>'
        # Tree nodes cascading softly
        f'<circle cx="336" cy="36" r="8" fill="#1E143B" stroke="{AMBER}" stroke-width="2" class="tt-n1"/>'
        f'<circle cx="306" cy="68" r="7" fill="#1E143B" stroke="{MINT}" stroke-width="2" class="tt-n2"/>'
        f'<circle cx="366" cy="68" r="7" fill="#1E143B" stroke="{LAVENDER}" stroke-width="1.8"/>'
        f'<circle cx="294" cy="100" r="6" fill="{MINT}" class="tt-n3"/>'
        f'<circle cx="320" cy="100" r="6" fill="#1E143B" stroke="{CYAN}" stroke-width="1.8"/>'
        f'<circle cx="352" cy="100" r="6" fill="#1E143B" stroke="{TEXT_DIM}" stroke-width="1.5" opacity="0.6"/>'
        f'<circle cx="380" cy="100" r="6" fill="#1E143B" stroke="{CORAL}" stroke-width="1.5" opacity="0.6"/>'
    )

    return {
        "project-novax.svg": project_card(
            "novax", "LOCAL AI ASSISTANT", VIOLET, "NOVAX-AI",
            "Self-hosted personal AI assistant with local LLM",
            "inference, intent routing & isolated workspaces.",
            ["Python", "Ollama", "SQLite", "PBKDF2"],
            novax_art, btn_right="gemma3 · Local", has_live=False, extra_css=novax_css,
        ),
        "project-trust.svg": project_card(
            "trust", "FULL-STACK PLATFORM", MINT, "trust-management-portal",
            "Residents, staff, attendance, visitors & reports",
            "portal built for SUKI HOMES TRUST.",
            ["FastAPI", "SQLAlchemy", "React", "JWT"],
            trust_art, btn_right="Source Code", has_live=False, extra_css=trust_css,
        ),
        "project-phishguard.svg": project_card(
            "phish", "SECURITY & ML", CORAL, "PhishGuard",
            "Phishing email detector combining a DFA rule",
            "engine with TF-IDF + Logistic Regression.",
            ["Flask", "scikit-learn", "TF-IDF", "DFA"],
            phish_art, btn_right="40 Pytest Tests", has_live=False, extra_css=phish_css,
        ),
        "project-movies.svg": project_card(
            "movie", "RECOMMENDATION ENGINE", PINK, "movie-recommendation-system",
            "Content-based movie recommender with TF-IDF,",
            "SVD & cosine similarity on memory-mapped data.",
            ["Django", "TF-IDF + SVD", "NLTK", "NumPy"],
            movie_art, btn_right="600-Movie Index", has_live=False, extra_css=movie_css,
        ),
        "project-campusquery.svg": project_card(
            "campus", "RULE-BASED CHATBOT", CYAN, "CampusQuery",
            "Rule-based college assistant chatbot with Flask",
            "& modular JSON knowledge base (sample institute).",
            ["Python", "Flask", "JSON", "NLP"],
            campus_art, btn_right="124 Pytest Tests", has_live=False, extra_css=campus_css,
        ),
        "project-tictactoe.svg": project_card(
            "ttt", "GAME AI & SEARCH", AMBER, "Tic-Tac-Toe-AI",
            "Unbeatable Tic-Tac-Toe web app powered by",
            "Minimax with alpha-beta pruning & Flask API.",
            ["Python", "Flask", "Minimax", "JS"],
            ttt_art, btn_right="71 Pytest Tests", has_live=False, extra_css=ttt_css,
        ),
    }


# ==============================================================================
# 5. EXPERIENCE & JOURNEY (Pixel Buildings + Crane + Year Pills + Cards)
# ==============================================================================
def build_experience() -> str:
    w, h = 900, 430
    card_w = 256
    gap = 30
    start_x = 36
    cards = [
        ("2024", VIOLET, "SRM IST, TIRUCHIRAPPALLI", "B.Tech IT (2024–28)", "8.09 /10", "current CGPA"),
        ("COMPLETED", CYAN, "CODSOFT", "AI Virtual Internship", "Completed", "applied AI projects"),
        ("ONGOING", MINT, "TVS MOTOR · IIoT TEAM", "Developer Intern", "Active", "offline · on-site"),
    ]
    card_svg = []
    for i, (pill, col, org, role, big, sub) in enumerate(cards):
        cx = start_x + i * (card_w + gap)
        mid = cx + card_w / 2
        card_svg.append(
            f'<line x1="{mid:.1f}" y1="290" x2="{mid:.1f}" y2="304" stroke="{col}" stroke-width="2.5"/>'
            f'<rect x="{mid - 56:.1f}" y="266" width="112" height="24" rx="12" fill="#17102E" stroke="{col}" stroke-width="2"/>'
            f'<text x="{mid:.1f}" y="282.5" text-anchor="middle" fill="{col}" font-family=\'{FONT_MONO}\' font-size="11" font-weight="800">{esc(pill)}</text>'
            f'<rect x="{cx}" y="304" width="{card_w}" height="108" rx="11" fill="#150F2B" stroke="{col}" stroke-width="1.6" opacity="0.97"/>'
            f'<text x="{mid:.1f}" y="325" text-anchor="middle" fill="{col}" font-family=\'{FONT_MONO}\' font-size="10.2" font-weight="700" letter-spacing="0.4">{esc(org)}</text>'
            f'<text x="{mid:.1f}" y="346" text-anchor="middle" fill="{TEXT_WHITE}" font-family=\'{FONT_SANS}\' font-size="14.5" font-weight="700">{esc(role)}</text>'
            f'<text x="{mid:.1f}" y="378" text-anchor="middle" fill="{AMBER if i == 0 else col}" font-family=\'{FONT_SANS}\' font-size="22.5" font-weight="800">{esc(big)}</text>'
            f'<text x="{mid:.1f}" y="398" text-anchor="middle" fill="{TEXT_DIM}" font-family=\'{FONT_MONO}\' font-size="10.5">{esc(sub)}</text>'
        )

    # Neural-network mini graph nodes inside CodSoft AI facade (box x=394..478, y=118..162)
    nn_cols = [
        [(406, 128), (406, 140), (406, 152)],
        [(436, 124), (436, 135), (436, 146), (436, 157)],
        [(466, 128), (466, 140), (466, 152)],
    ]
    nn_edges = []
    for x1, y1 in nn_cols[0]:
        for x2, y2 in nn_cols[1]:
            nn_edges.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#7C5CFF" stroke-width="0.9" opacity="0.5"/>')
    for x1, y1 in nn_cols[1]:
        for x2, y2 in nn_cols[2]:
            nn_edges.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#38BDF8" stroke-width="0.9" opacity="0.5"/>')
    nn_nodes = []
    for ci, col_pts in enumerate(nn_cols):
        for ri, (nx, ny) in enumerate(col_pts):
            ncol = AMBER if ci == 0 else (PINK if ci == 1 else CYAN)
            delay = f"{(ci * 0.45 + ri * 0.25):.2f}s"
            nn_nodes.append(
                f'<rect x="{nx - 2.5:.1f}" y="{ny - 2.5:.1f}" width="5" height="5" fill="{ncol}" opacity="0.85" class="ex-nn" style="animation-delay: {delay};"/>'
            )

    # Warm glowing streetlights along sidewalk (y=220)
    lamps = []
    for lx in (42, 306, 622, 862):
        lamps.append(
            f'<g shape-rendering="crispEdges">'
            f'<polygon points="{lx - 2},180 {lx + 2},180 {lx + 18},220 {lx - 18},220" fill="{MOON_GOLD}" opacity="0.09"/>'
            f'<rect x="{lx - 1.5:.1f}" y="180" width="3" height="40" fill="#6D5A9A"/>'
            f'<rect x="{lx - 5}" y="176" width="10" height="4" fill="{MOON_GOLD}" opacity="0.92" class="ex-lamp"/>'
            f'<rect x="{lx - 4}" y="218" width="8" height="3" fill="#46356B"/>'
            f'</g>'
        )

    ex_css = COMMON_CSS + """
    .ex-cloud-a { animation: ex-ca 22s ease-in-out infinite alternate; }
    .ex-cloud-b { animation: ex-cb 28s ease-in-out infinite alternate; }
    .ex-cloud-c { animation: ex-cc 32s ease-in-out infinite alternate; }
    @keyframes ex-ca { from { transform: translateX(-20px); } to { transform: translateX(34px); } }
    @keyframes ex-cb { from { transform: translateX(26px); } to { transform: translateX(-26px); } }
    @keyframes ex-cc { from { transform: translateX(-16px); } to { transform: translateX(24px); } }

    .ex-moon-halo { animation: ex-mh 5.5s ease-in-out infinite alternate; transform-origin: 256px 56px; }
    @keyframes ex-mh { from { opacity: 0.08; transform: scale(0.95); } to { opacity: 0.19; transform: scale(1.08); } }

    .win-a { animation: ex-wg 4.2s ease-in-out infinite alternate; }
    .win-b { animation: ex-wg 6.0s ease-in-out infinite alternate-reverse; }
    @keyframes ex-wg { from { opacity: 0.25; } to { opacity: 0.96; } }
    .beacon { animation: ex-bc 2.0s ease-in-out infinite; }
    @keyframes ex-bc { 0%, 100% { opacity: 0.25; } 50% { opacity: 1; } }

    /* Driving pixel car along road (starts visible on-screen via negative delay) */
    .ex-car { animation: ex-drive 11s linear -3.4s infinite; }
    @keyframes ex-drive {
      0%   { transform: translateX(-95px); }
      100% { transform: translateX(990px); }
    }

    /* Tower crane sliding trolley and hoisting container */
    .ex-trolley { animation: ex-trol 7.2s ease-in-out infinite alternate; }
    @keyframes ex-trol {
      0%   { transform: translateX(0px); }
      100% { transform: translateX(-34px); }
    }
    .ex-hoist { animation: ex-updown 3.6s ease-in-out infinite alternate; }
    @keyframes ex-updown {
      0%   { transform: translateY(0px); }
      100% { transform: translateY(18px); }
    }

    /* Rising smoke puffs from TVS Motor factory chimneys */
    .ex-smk-1 { opacity: 0.0; transform-box: fill-box; transform-origin: center; animation: ex-smoke 3.6s ease-out -0.6s infinite; }
    .ex-smk-2 { opacity: 0.0; transform-box: fill-box; transform-origin: center; animation: ex-smoke 3.6s ease-out -1.8s infinite; }
    .ex-smk-3 { opacity: 0.0; transform-box: fill-box; transform-origin: center; animation: ex-smoke 3.6s ease-out -2.8s infinite; }
    @keyframes ex-smoke {
      0%   { transform: translate(0px, 0px) scale(0.75); opacity: 0; }
      18%  { opacity: 0.62; }
      100% { transform: translate(22px, -38px) scale(1.6); opacity: 0; }
    }

    /* Expanding IIoT radar rings radiating from TVS signal tower */
    .ex-rad-1 { transform-origin: 794px 48px; opacity: 0; animation: ex-radar 3.2s ease-out -0.4s infinite; }
    .ex-rad-2 { transform-origin: 794px 48px; opacity: 0; animation: ex-radar 3.2s ease-out -1.46s infinite; }
    .ex-rad-3 { transform-origin: 794px 48px; opacity: 0; animation: ex-radar 3.2s ease-out -2.52s infinite; }
    @keyframes ex-radar {
      0%   { transform: scale(0.28); opacity: 0.88; }
      100% { transform: scale(1.75); opacity: 0; }
    }

    /* Animated neural network nodes in CodSoft AI facade */
    .ex-nn { opacity: 0.45; animation: ex-nnp 2.2s ease-in-out infinite alternate both; }
    @keyframes ex-nnp { from { opacity: 0.28; } to { opacity: 1; } }

    /* Rooftop neon code sign gentle pulse */
    .ex-code-glow { animation: ex-cg 3.6s ease-in-out infinite alternate; }
    @keyframes ex-cg { from { opacity: 0.72; } to { opacity: 1; } }

    /* Factory overhead hoist subtle lateral slide inside bay */
    .ex-gantry { animation: ex-gnt 4.6s ease-in-out infinite alternate; }
    @keyframes ex-gnt { from { transform: translateX(-14px); } to { transform: translateX(14px); } }

    /* Streetlamp subtle warm flicker */
    .ex-lamp { animation: ex-lmp 4.5s ease-in-out infinite alternate; }
    @keyframes ex-lmp { from { opacity: 0.78; } to { opacity: 1; } }

    @media (prefers-reduced-motion: reduce) {
      .ex-cloud-a, .ex-cloud-b, .ex-cloud-c, .ex-moon-halo, .win-a, .win-b,
      .beacon, .ex-car, .ex-trolley, .ex-hoist, .ex-smk-1, .ex-smk-2, .ex-smk-3,
      .ex-rad-1, .ex-rad-2, .ex-rad-3, .ex-nn, .ex-code-glow, .ex-gantry, .ex-lamp {
        animation: none;
      }
      .ex-car { transform: translateX(180px); }
      .ex-smk-1, .ex-smk-2, .ex-smk-3 { opacity: 0; }
      .ex-rad-1 { opacity: 0.4; transform: scale(0.75); }
      .ex-rad-2 { opacity: 0.25; transform: scale(1.25); }
      .ex-rad-3 { opacity: 0; }
    }
    """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Animated journey timeline: 2024 SRM IST B.Tech IT, Completed CodSoft AI Virtual Internship, Ongoing offline Developer Internship at TVS Motor Company IIoT team">
  <defs>
    <linearGradient id="ex-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0B0619"/>
      <stop offset="62%" stop-color="#1E1340"/>
      <stop offset="100%" stop-color="#2E1C5E"/>
    </linearGradient>
    <linearGradient id="ex-m-moon" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFFBEB"/>
      <stop offset="100%" stop-color="#FCD34D"/>
    </linearGradient>
    <linearGradient id="ex-beam" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#FEF3C7" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#FEF3C7" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="ex-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12"/></clipPath>
    <clipPath id="ex-road-clip"><rect x="0" y="218" width="{w}" height="46"/></clipPath>
  </defs>
  <style>{ex_css}</style>
  <g clip-path="url(#ex-clip)">
    <!-- Night sky -->
    <rect width="{w}" height="226" fill="url(#ex-sky)"/>
    {stars_layer(w, 185, 48, 707, 170)}

    <!-- Drifting parallax clouds & moon with breathing halo -->
    <circle cx="256" cy="56" r="52" fill="#C4B5FD" opacity="0.11" class="ex-moon-halo"/>
    {pixel_moon(256, 56, 25, "ex-m")}
    <g class="ex-cloud-a">{pixel_cloud(64, 38, 0.95, "#36226A", 0.72)}</g>
    <g class="ex-cloud-b">{pixel_cloud(208, 28, 0.8, "#3F2978", 0.68)}</g>
    <g class="ex-cloud-c">{pixel_cloud(468, 34, 0.9, "#342166", 0.65)}</g>
    <g class="ex-cloud-b">{pixel_cloud(662, 42, 0.85, "#321F62", 0.62)}</g>

    <!-- Distant city skyline silhouette -->
    {skyline_layer(w, 224, 49, 70, "#1A1038", 15, animate=True)}

    <!-- Sidewalk curb behind road -->
    <rect x="0" y="218" width="{w}" height="10" fill="#503E78"/>
    <rect x="0" y="218" width="{w}" height="2.5" fill="#8B75B8" opacity="0.65"/>

    <!-- ==================== BUILDING 1: SRM IST (center 164) ==================== -->
    <g shape-rendering="crispEdges">
      <!-- Subtle cupola clock tower -->
      <rect x="148" y="64" width="32" height="26" fill="#2F1E5E"/>
      <rect x="144" y="60" width="40" height="5" fill="#4C348F"/>
      <circle cx="164" cy="76" r="7" fill="#120B24" stroke="{MOON_GOLD}" stroke-width="1.4"/>
      <line x1="164" y1="76" x2="164" y2="71.5" stroke="{MOON_GOLD}" stroke-width="1.3"/>
      <line x1="164" y1="76" x2="168" y2="76" stroke="{AMBER}" stroke-width="1.3"/>
      <!-- Pitched campus roof + main body -->
      <polygon points="58,126 164,84 270,126" fill="#321F66"/>
      <rect x="60" y="122" width="208" height="8" fill="#4F3591"/>
      <rect x="68" y="130" width="192" height="90" fill="#25184B"/>
      <!-- Neon framed signboard -->
      <rect x="92" y="140" width="144" height="24" rx="5" fill="#120B24" stroke="{LAVENDER}" stroke-width="1.8"/>
      <text x="164" y="156" text-anchor="middle" fill="{TEXT_WHITE}" font-family='{FONT_MONO}' font-size="11.5" font-weight="700" letter-spacing="1.2">SRM IST</text>
      <!-- Illuminated windows + double entrance -->
      <rect x="82" y="176" width="18" height="20" fill="{MOON_GOLD}" opacity="0.82" class="win-a"/>
      <rect x="108" y="176" width="18" height="20" fill="{VIOLET}" opacity="0.72" class="win-b"/>
      <rect x="134" y="176" width="14" height="20" fill="{MOON_GOLD}" opacity="0.78" class="win-b"/>
      <rect x="180" y="176" width="14" height="20" fill="{VIOLET}" opacity="0.78" class="win-a"/>
      <rect x="202" y="176" width="18" height="20" fill="{MOON_GOLD}" opacity="0.82" class="win-b"/>
      <rect x="228" y="176" width="18" height="20" fill="{LAVENDER}" opacity="0.72" class="win-a"/>
      <rect x="152" y="182" width="24" height="38" fill="#3E2878"/>
      <rect x="155" y="186" width="8" height="34" fill="#D8B4FE" opacity="0.75"/>
      <rect x="165" y="186" width="8" height="34" fill="#D8B4FE" opacity="0.75"/>
      <rect x="78" y="203" width="18" height="12" fill="{AMBER}" opacity="0.6" class="win-b"/>
      <rect x="232" y="203" width="18" height="12" fill="{AMBER}" opacity="0.6" class="win-a"/>
    </g>

    <!-- ==================== BUILDING 2: CODSOFT AI (center 436) ==================== -->
    <g shape-rendering="crispEdges">
      <!-- Rooftop glowing </> neon sign -->
      <rect x="394" y="72" width="84" height="34" rx="5" fill="#171230" stroke="{LAVENDER}" stroke-width="1.8"/>
      <text x="436" y="96" text-anchor="middle" fill="{AMBER}" font-family='{FONT_MONO}' font-size="21" font-weight="800" class="ex-code-glow">&lt;/&gt;</text>
      <!-- Building body -->
      <rect x="360" y="106" width="152" height="114" fill="#202148"/>
      <rect x="354" y="104" width="164" height="6" fill="#3D4C8A"/>
      <!-- Live neural-network display panel -->
      <rect x="394" y="118" width="84" height="44" rx="3" fill="#110D28" stroke="#5A459E" stroke-width="1.2"/>
      {''.join(nn_edges)}
      {''.join(nn_nodes)}
      <!-- Accent LED strips beside NN panel -->
      <rect x="372" y="124" width="6" height="8" fill="{MINT}" opacity="0.85" class="win-a"/>
      <rect x="372" y="140" width="6" height="8" fill="{AMBER}" opacity="0.75" class="win-b"/>
      <rect x="372" y="156" width="6" height="8" fill="{CYAN}" opacity="0.8" class="win-a"/>
      <rect x="494" y="124" width="6" height="8" fill="{CYAN}" opacity="0.85" class="win-b"/>
      <rect x="494" y="140" width="6" height="8" fill="{MINT}" opacity="0.8" class="win-a"/>
      <rect x="494" y="156" width="6" height="8" fill="{PINK}" opacity="0.75" class="win-b"/>
      <!-- Neon framed signboard -->
      <rect x="374" y="170" width="124" height="22" rx="5" fill="#10132B" stroke="{CYAN}" stroke-width="1.8"/>
      <text x="436" y="185" text-anchor="middle" fill="{TEXT_WHITE}" font-family='{FONT_MONO}' font-size="11" font-weight="700" letter-spacing="0.8">CODSOFT AI</text>
      <!-- Entrance & bottom windows -->
      <rect x="422" y="196" width="28" height="24" fill="#3A3168"/>
      <rect x="425" y="199" width="10" height="21" fill="#BAE6FD" opacity="0.72"/>
      <rect x="437" y="199" width="10" height="21" fill="#BAE6FD" opacity="0.72"/>
      <rect x="376" y="200" width="14" height="14" fill="{AMBER}" opacity="0.78" class="win-a"/>
      <rect x="396" y="200" width="14" height="14" fill="{CYAN}" opacity="0.72" class="win-b"/>
      <rect x="462" y="200" width="14" height="14" fill="{CYAN}" opacity="0.75" class="win-a"/>
      <rect x="482" y="200" width="14" height="14" fill="{AMBER}" opacity="0.78" class="win-b"/>
    </g>

    <!-- ==================== TOWER CRANE & CONTAINERS (gap 512..648) ==================== -->
    <g shape-rendering="crispEdges">
      <!-- Shipping containers stacked on curb -->
      <rect x="524" y="196" width="32" height="24" fill="#FBBF24"/>
      <rect x="530" y="200" width="2" height="16" fill="#92400E" opacity="0.5"/>
      <rect x="538" y="200" width="2" height="16" fill="#92400E" opacity="0.5"/>
      <rect x="546" y="200" width="2" height="16" fill="#92400E" opacity="0.5"/>
      <rect x="558" y="196" width="32" height="24" fill="#34D399"/>
      <rect x="564" y="200" width="2" height="16" fill="#065F46" opacity="0.5"/>
      <rect x="572" y="200" width="2" height="16" fill="#065F46" opacity="0.5"/>
      <rect x="580" y="200" width="2" height="16" fill="#065F46" opacity="0.5"/>
      <rect x="540" y="172" width="34" height="24" fill="#8B5CF6"/>
      <rect x="547" y="176" width="2" height="16" fill="#3B0764" opacity="0.5"/>
      <rect x="555" y="176" width="2" height="16" fill="#3B0764" opacity="0.5"/>
      <rect x="563" y="176" width="2" height="16" fill="#3B0764" opacity="0.5"/>
      <!-- Yellow tower crane mast & boom -->
      <rect x="598" y="66" width="8" height="154" fill="{AMBER}"/>
      <rect x="600" y="70" width="4" height="148" fill="#B45309" opacity="0.45"/>
      <rect x="526" y="66" width="90" height="7" fill="{AMBER}"/>
      <polygon points="598,66 602,52 606,66" fill="#FDE68A"/>
      <line x1="534" y1="66" x2="602" y2="54" stroke="#FDE68A" stroke-width="1.3"/>
      <line x1="614" y1="66" x2="602" y2="54" stroke="#FDE68A" stroke-width="1.3"/>
      <!-- Sliding trolley & hoisting container -->
      <g class="ex-trolley">
        <rect x="566" y="73" width="12" height="5" fill="#E2E8F0"/>
        <g class="ex-hoist">
          <line x1="572" y1="78" x2="572" y2="112" stroke="{TEXT_WHITE}" stroke-width="1.5"/>
          <rect x="567" y="110" width="10" height="4" fill="#CBD5E1"/>
          <rect x="556" y="114" width="32" height="20" fill="#FB923C"/>
          <rect x="562" y="118" width="2" height="12" fill="#7C2D12" opacity="0.5"/>
          <rect x="570" y="118" width="2" height="12" fill="#7C2D12" opacity="0.5"/>
          <rect x="578" y="118" width="2" height="12" fill="#7C2D12" opacity="0.5"/>
        </g>
      </g>
    </g>

    <!-- ==================== BUILDING 3: TVS MOTOR · IIoT (center 748) ==================== -->
    <g shape-rendering="crispEdges">
      <!-- Expanding IIoT radar rings radiating from antenna tip (794, 48) -->
      <circle cx="794" cy="48" r="34" fill="none" stroke="{MINT}" stroke-width="1.6" class="ex-rad-1"/>
      <circle cx="794" cy="48" r="34" fill="none" stroke="{CYAN}" stroke-width="1.4" class="ex-rad-2"/>
      <circle cx="794" cy="48" r="34" fill="none" stroke="{LAVENDER}" stroke-width="1.3" class="ex-rad-3"/>

      <!-- Rising animated factory smoke puffs -->
      <g fill="#CBD5E1">
        <rect x="656" y="72" width="14" height="7" rx="3" class="ex-smk-1"/>
        <rect x="676" y="68" width="12" height="6" rx="3" class="ex-smk-2"/>
        <rect x="658" y="76" width="16" height="7" rx="3" class="ex-smk-3"/>
      </g>

      <!-- Twin industrial chimneys -->
      <rect x="656" y="80" width="12" height="36" fill="#475569"/>
      <rect x="656" y="88" width="12" height="4" fill="{AMBER}"/>
      <rect x="676" y="88" width="10" height="28" fill="#475569"/>
      <rect x="676" y="95" width="10" height="3" fill="{MINT}"/>

      <!-- IIoT telemetry mast & glowing beacon -->
      <rect x="792" y="48" width="4" height="66" fill="#E2E8F0"/>
      <rect x="786" y="62" width="16" height="3" fill="{CYAN}"/>
      <rect x="788" y="70" width="12" height="2.5" fill="{MINT}"/>
      <circle cx="794" cy="48" r="4" fill="{MINT}" class="beacon"/>

      <!-- Saw-tooth factory roof -->
      <polygon points="648,116 698,92 698,116 748,92 748,116 798,92 798,116 848,92 848,116" fill="#134E4A"/>
      <polygon points="682,112 696,96 696,112" fill="{AMBER}" opacity="0.65"/>
      <polygon points="732,112 746,96 746,112" fill="{AMBER}" opacity="0.65"/>
      <polygon points="782,112 796,96 796,112" fill="{AMBER}" opacity="0.65"/>
      <polygon points="832,112 846,96 846,112" fill="{AMBER}" opacity="0.65"/>
      <!-- Factory main body -->
      <rect x="648" y="116" width="200" height="104" fill="#163042"/>
      <rect x="642" y="112" width="212" height="6" fill="#0F766E"/>
      <!-- Neon framed signboard -->
      <rect x="664" y="128" width="168" height="24" rx="5" fill="#0A1A26" stroke="{MINT}" stroke-width="1.9"/>
      <text x="748" y="144" text-anchor="middle" fill="{TEXT_WHITE}" font-family='{FONT_MONO}' font-size="11.5" font-weight="700" letter-spacing="0.8">TVS MOTOR &#183; IIoT</text>
      <!-- Left industrial windows -->
      <rect x="662" y="166" width="16" height="16" fill="{MINT}" opacity="0.85" class="win-a"/>
      <rect x="684" y="166" width="16" height="16" fill="{AMBER}" opacity="0.78" class="win-b"/>
      <rect x="662" y="190" width="16" height="16" fill="{CYAN}" opacity="0.72" class="win-b"/>
      <rect x="684" y="190" width="16" height="16" fill="{MINT}" opacity="0.85" class="win-a"/>
      <!-- Open illuminated assembly bay with live sliding gantry hoist -->
      <rect x="712" y="162" width="122" height="58" fill="#0B1622" stroke="#14B8A6" stroke-width="1.5"/>
      <g class="ex-gantry">
        <rect x="769" y="164" width="6" height="10" fill="{MINT}"/>
        <rect x="758" y="174" width="28" height="4" fill="{MINT}"/>
      </g>
      <rect x="722" y="190" width="16" height="20" fill="{AMBER}" opacity="0.82"/>
      <rect x="746" y="190" width="16" height="20" fill="{CYAN}" opacity="0.78"/>
      <rect x="770" y="190" width="16" height="20" fill="{MINT}" opacity="0.82"/>
      <rect x="794" y="190" width="16" height="20" fill="{AMBER}" opacity="0.78"/>
      <rect x="818" y="190" width="10" height="20" fill="{LAVENDER}" opacity="0.72"/>
    </g>

    <!-- Warm streetlamps along curb -->
    {''.join(lamps)}

    <!-- Dark asphalt road & dashed center line -->
    <rect x="0" y="228" width="{w}" height="36" fill="#130D24"/>
    <line x1="0" y1="246" x2="{w}" y2="246" stroke="#3F2E68" stroke-width="2" stroke-dasharray="14 14" opacity="0.6"/>

    <!-- Animated driving pixel car with warm headlight cone -->
    <g clip-path="url(#ex-road-clip)">
      <g class="ex-car">
        <!-- Headlight beam cone -->
        <polygon points="62,240 124,228 124,254 62,248" fill="url(#ex-beam)"/>
        <!-- Pixel car chassis -->
        <g shape-rendering="crispEdges">
          <rect x="14" y="229" width="32" height="11" rx="2" fill="#DDD6FE"/>
          <rect x="18" y="232" width="10" height="6" fill="#3B1D6E"/>
          <rect x="31" y="232" width="11" height="6" fill="#3B1D6E"/>
          <rect x="2" y="238" width="60" height="11" rx="2" fill="#C4B5FD"/>
          <rect x="2" y="245" width="60" height="4" fill="#8B5CF6"/>
          <rect x="57" y="240" width="5" height="4" fill="#FEF08A"/>
          <rect x="2" y="240" width="4" height="4" fill="{CORAL}"/>
          <!-- Wheels -->
          <rect x="11" y="245" width="11" height="10" rx="2" fill="#0F0A1C"/>
          <rect x="14" y="248" width="5" height="4" fill="#94A3B8"/>
          <rect x="42" y="245" width="11" height="10" rx="2" fill="#0F0A1C"/>
          <rect x="45" y="248" width="5" height="4" fill="#94A3B8"/>
        </g>
      </g>
    </g>

    <!-- Bottom timeline zone & cards -->
    <rect x="0" y="264" width="{w}" height="166" fill="#0F0A1F"/>
    <line x1="48" y1="278" x2="852" y2="278" stroke="{AMBER}" stroke-width="2.5" stroke-dasharray="9 7" opacity="0.68"/>
    {''.join(card_svg)}
  </g>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="12" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
</svg>
"""


# ==============================================================================
# 6. ACHIEVEMENTS & CERTIFICATIONS (Campus Hall, Library & Campfire)
# ==============================================================================
def build_achievements() -> str:
    w, h = 900, 422
    cards = [
        (32, AMBER, "COMPETITION · TEAM", "All India Hackathon", "Problem-solving sprint", "Semi-Finalist", "national team sprint"),
        (316, CYAN, "5 CERTIFICATIONS", "Oracle OCI · Accenture AI", "Cisco · Outskill · Forage", "86%", "Accenture AI score"),
        (600, PINK, "EVENTS & PRESENTATIONS", "Heisen Hack & Techbyte", "Hack '25 · KPR IET '26", "2 Events", "project & paper showcase"),
    ]
    card_svg = []
    for cx, col, kicker, title, mid_sub, big, sub in cards:
        mx = cx + 134
        card_svg.append(
            f'<line x1="{mx}" y1="252" x2="{mx}" y2="274" stroke="{col}" stroke-width="2.5"/>'
            f'<circle cx="{mx}" cy="248" r="6" fill="#17102E" stroke="{col}" stroke-width="2.2"/>'
            f'<circle cx="{mx}" cy="248" r="2.2" fill="{col}" class="ac-dot"/>'
            f'<rect x="{cx}" y="274" width="268" height="128" rx="12" fill="#150F2B" stroke="{col}" stroke-width="1.6" opacity="0.97"/>'
            f'<text x="{mx}" y="295" text-anchor="middle" fill="{col}" font-family=\'{FONT_MONO}\' font-size="10" font-weight="700" letter-spacing="0.7">{esc(kicker)}</text>'
            f'<text x="{mx}" y="317" text-anchor="middle" fill="{TEXT_WHITE}" font-family=\'{FONT_SANS}\' font-size="14.5" font-weight="700">{esc(title)}</text>'
            f'<text x="{mx}" y="335" text-anchor="middle" fill="{TEXT_MUTED}" font-family=\'{FONT_SANS}\' font-size="11">{esc(mid_sub)}</text>'
            f'<text x="{mx}" y="369" text-anchor="middle" fill="{col}" font-family=\'{FONT_SANS}\' font-size="26" font-weight="800">{esc(big)}</text>'
            f'<text x="{mx}" y="389" text-anchor="middle" fill="{TEXT_DIM}" font-family=\'{FONT_MONO}\' font-size="10.2">{esc(sub)}</text>'
        )

    # Arc of twinkling pixel cross-sparkles around floating Trophy (center 166, 76)
    import math
    sparkle_pts = []
    for i, deg in enumerate(range(190, 351, 20)):
        rad = math.radians(deg)
        sx = int(166 + 68 * math.cos(rad))
        sy = int(96 + 60 * math.sin(rad))
        delay = f"{(i * 0.22):.2f}s"
        sparkle_pts.append(
            f'<g class="ac-spk" style="animation-delay: -{delay};" opacity="0.85">'
            f'<rect x="{sx - 1}" y="{sy - 5}" width="2" height="10" fill="#FDE68A"/>'
            f'<rect x="{sx - 5}" y="{sy - 1}" width="10" height="2" fill="#FDE68A"/>'
            f'</g>'
        )

    # Colorful certificate / book shelf items inside Knowledge Vault (center 450)
    shelf_colors_top = [AMBER, PINK, MINT, CYAN, LAVENDER, AMBER, MINT, CYAN]
    shelf_colors_bot = [CYAN, LAVENDER, CORAL, AMBER, MINT, PINK, CYAN, LAVENDER]
    vault_items = []
    for i, c in enumerate(shelf_colors_top):
        ix = 382 + i * 17.5
        delay = f"{(i * 0.28):.2f}s"
        vault_items.append(
            f'<rect x="{ix:.1f}" y="138" width="13" height="20" rx="1" fill="{c}" opacity="0.88" class="ac-book" style="animation-delay: -{delay};"/>'
            f'<rect x="{ix + 2:.1f}" y="142" width="9" height="4" fill="#FFFBEB" opacity="0.5"/>'
        )
    for i, c in enumerate(shelf_colors_bot):
        ix = 382 + i * 17.5
        delay = f"{(i * 0.28 + 0.6):.2f}s"
        vault_items.append(
            f'<rect x="{ix:.1f}" y="168" width="13" height="20" rx="1" fill="{c}" opacity="0.85" class="ac-book" style="animation-delay: -{delay};"/>'
            f'<rect x="{ix + 2:.1f}" y="172" width="9" height="4" fill="#FFFBEB" opacity="0.5"/>'
        )

    # Subtle glowing fireflies drifting across the grassy meadow
    fireflies = [
        (92, 210, "0.0s"), (270, 198, "1.1s"), (342, 218, "0.5s"),
        (560, 206, "1.7s"), (646, 178, "0.8s"), (836, 166, "2.2s"),
        (780, 216, "1.4s"), (206, 224, "2.5s"),
    ]
    ff_svg = "".join(
        f'<circle cx="{fx}" cy="{fy}" r="2.2" fill="#FEF08A" opacity="0.7" class="ac-ff" style="animation-delay: -{fd};"/>'
        for fx, fy, fd in fireflies
    )

    ac_css = COMMON_CSS + """
    /* Twinkling arc sparkles around trophy */
    .ac-spk { opacity: 0.3; animation: ac-spark 2.4s ease-in-out infinite alternate both; }
    @keyframes ac-spark {
      from { opacity: 0.16; }
      to   { opacity: 1; }
    }

    /* Gently floating trophy and crest */
    .ac-trophy { animation: ac-bob 3.2s ease-in-out infinite alternate; }
    .ac-crest  { animation: ac-bob 3.6s ease-in-out -1.2s infinite alternate; }
    @keyframes ac-bob {
      from { transform: translateY(-4px); }
      to   { transform: translateY(4px); }
    }

    /* Subtle breathing halos */
    .ac-halo-t { transform-origin: 166px 76px; animation: ac-halop 3.2s ease-in-out infinite alternate; }
    .ac-halo-c { transform-origin: 450px 72px; animation: ac-halop 3.6s ease-in-out -1.0s infinite alternate; }
    .ac-moon-h { transform-origin: 626px 50px; animation: ac-halop 5.5s ease-in-out infinite alternate; }
    @keyframes ac-halop {
      from { opacity: 0.10; transform: scale(0.92); }
      to   { opacity: 0.28; transform: scale(1.10); }
    }

    /* Cascading shimmer across certificate books */
    .ac-book { opacity: 0.65; animation: ac-bk 2.8s ease-in-out infinite alternate both; }
    @keyframes ac-bk { from { opacity: 0.60; } to { opacity: 1; } }

    /* Drifting clouds */
    .ac-cloud { animation: ac-cd 24s ease-in-out infinite alternate; }
    @keyframes ac-cd { from { transform: translateX(-22px); } to { transform: translateX(28px); } }

    /* Dancing pixel campfire flames */
    .ac-fl-out { transform-box: fill-box; transform-origin: bottom center; animation: ac-flk 0.9s ease-in-out infinite alternate; }
    .ac-fl-in  { transform-box: fill-box; transform-origin: bottom center; animation: ac-flk2 0.7s ease-in-out infinite alternate; }
    @keyframes ac-flk {
      0%   { transform: scaleY(0.88) scaleX(0.94); }
      100% { transform: scaleY(1.14) scaleX(1.06); }
    }
    @keyframes ac-flk2 {
      0%   { transform: scaleY(0.82) translateX(-1px); }
      100% { transform: scaleY(1.18) translateX(1px); }
    }
    .ac-fire-halo { transform-origin: 734px 192px; opacity: 0.20; animation: ac-fg 1.6s ease-in-out infinite alternate; }
    @keyframes ac-fg {
      from { opacity: 0.12; transform: scale(0.92); }
      to   { opacity: 0.26; transform: scale(1.08); }
    }

    /* Rising glowing campfire embers */
    .ac-em-1 { opacity: 0; transform-box: fill-box; transform-origin: center; animation: ac-ember 2.8s ease-out -0.4s infinite; }
    .ac-em-2 { opacity: 0; transform-box: fill-box; transform-origin: center; animation: ac-ember 2.8s ease-out -1.3s infinite; }
    .ac-em-3 { opacity: 0; transform-box: fill-box; transform-origin: center; animation: ac-ember 2.8s ease-out -2.2s infinite; }
    @keyframes ac-ember {
      0%   { transform: translate(0px, 0px); opacity: 0; }
      18%  { opacity: 1; }
      100% { transform: translate(12px, -48px); opacity: 0; }
    }

    /* Subtle presenter nod/pointer bob beside chalkboard */
    .ac-pres { animation: ac-pbob 2.6s ease-in-out infinite alternate; }
    @keyframes ac-pbob { from { transform: translateY(0px); } to { transform: translateY(-2.5px); } }

    /* Floating meadow fireflies */
    .ac-ff { opacity: 0.25; animation: ac-fly 3.8s ease-in-out infinite alternate both; }
    @keyframes ac-fly {
      0%   { transform: translate(-6px, 4px); opacity: 0.15; }
      50%  { opacity: 0.95; }
      100% { transform: translate(8px, -8px); opacity: 0.25; }
    }

    /* Lantern warm breathe + stem dot pulse */
    .ac-lmp { animation: ac-lp 3.0s ease-in-out infinite alternate; }
    @keyframes ac-lp { from { opacity: 0.72; } to { opacity: 1; } }
    .ac-lmp-h { opacity: 0.16; animation: ac-lph 3.0s ease-in-out infinite alternate; }
    @keyframes ac-lph { from { opacity: 0.08; } to { opacity: 0.24; } }
    .ac-dot { animation: ac-dp 2.2s ease-in-out infinite alternate; }
    @keyframes ac-dp { from { opacity: 0.4; } to { opacity: 1; } }

    @media (prefers-reduced-motion: reduce) {
      .ac-spk, .ac-trophy, .ac-crest, .ac-halo-t, .ac-halo-c, .ac-moon-h,
      .ac-book, .ac-cloud, .ac-fl-out, .ac-fl-in, .ac-fire-halo,
      .ac-em-1, .ac-em-2, .ac-em-3, .ac-pres, .ac-ff, .ac-lmp, .ac-dot {
        animation: none;
      }
      .ac-em-1, .ac-em-2, .ac-em-3 { opacity: 0; }
      .ac-spk { opacity: 0.75; }
    }
    """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Animated Achievements and Certifications: All India Hackathon Semi-Finalist, 5 Certifications including Oracle OCI 2025 AI Foundations and Accenture AI 86%, Heisen Hack 2025 and Techbyte Summit 26">
  <defs>
    <linearGradient id="ac-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0B0619"/>
      <stop offset="65%" stop-color="#1E1340"/>
      <stop offset="100%" stop-color="#2D1B5A"/>
    </linearGradient>
    <linearGradient id="ac-meadow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1F3B3A"/>
      <stop offset="100%" stop-color="#12232B"/>
    </linearGradient>
    <clipPath id="ac-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12"/></clipPath>
  </defs>
  <style>{ac_css}</style>
  <g clip-path="url(#ac-clip)">
    <!-- Night sky -->
    <rect width="{w}" height="246" fill="url(#ac-sky)"/>
    {stars_layer(w, 165, 52, 909, 155)}
    <g class="ac-cloud">{pixel_cloud(310, 36, 0.85, "#2E1D5E", 0.58)}</g>

    <!-- Crisp vector crescent moon with breathing halo (no mask circle seam!) -->
    <circle cx="626" cy="50" r="46" fill="{MOON_GOLD}" opacity="0.12" class="ac-moon-h"/>
    <path d="M 634 29 A 22 22 0 1 0 645 64 A 18 18 0 1 1 634 29 Z" fill="{MOON_GOLD}" opacity="0.96"/>

    <!-- Distant dark treeline silhouette -->
    {skyline_layer(w, 198, 63, 44, "#171033", 41, animate=False)}

    <!-- Lush moonlit grassy meadow -->
    <rect x="0" y="182" width="{w}" height="68" fill="url(#ac-meadow)"/>
    <rect x="0" y="182" width="{w}" height="3" fill="#2E5955"/>

    <!-- Winding stone footpath connecting all 3 milestones -->
    <path d="M 88 228 Q 166 244 252 226 Q 350 206 450 226 Q 550 246 646 226 Q 734 206 812 228" fill="none" stroke="#9B8EC4" stroke-width="11" stroke-linecap="round" opacity="0.45"/>
    <path d="M 88 228 Q 166 244 252 226 Q 350 206 450 226 Q 550 246 646 226 Q 734 206 812 228" fill="none" stroke="#DDD6FE" stroke-width="4" stroke-linecap="round" stroke-dasharray="10 10" opacity="0.5"/>

    <!-- ==================== SCENE 1: TROPHY HALL (center 166) ==================== -->
    <!-- Arc of twinkling golden sparkles -->
    {''.join(sparkle_pts)}
    <!-- Floating glowing Trophy cup above hall -->
    <circle cx="166" cy="76" r="34" fill="{AMBER}" opacity="0.16" class="ac-halo-t"/>
    <g shape-rendering="crispEdges" class="ac-trophy">
      <rect x="148" y="58" width="36" height="22" rx="2" fill="{AMBER}"/>
      <rect x="154" y="62" width="6" height="14" fill="#FFFBEB" opacity="0.45"/>
      <rect x="140" y="62" width="8" height="12" fill="{AMBER}"/>
      <rect x="184" y="62" width="8" height="12" fill="{AMBER}"/>
      <rect x="162" y="80" width="8" height="11" fill="#F59E0B"/>
      <rect x="152" y="90" width="28" height="6" fill="#D97706"/>
    </g>
    <!-- Classical Pavilion with fluted columns -->
    <g shape-rendering="crispEdges">
      <polygon points="58,128 166,94 274,128" fill="#523794"/>
      <rect x="54" y="124" width="224" height="8" fill="#7C5AC9"/>
      <circle cx="166" cy="112" r="7" fill="{AMBER}"/>
      <rect x="68" y="132" width="196" height="74" fill="#2A1B54"/>
      <!-- 6 columns -->
      <rect x="78" y="132" width="12" height="74" fill="#B8A9E3"/>
      <rect x="108" y="132" width="12" height="74" fill="#B8A9E3"/>
      <rect x="138" y="132" width="12" height="74" fill="#B8A9E3"/>
      <rect x="182" y="132" width="12" height="74" fill="#B8A9E3"/>
      <rect x="212" y="132" width="12" height="74" fill="#B8A9E3"/>
      <rect x="242" y="132" width="12" height="74" fill="#B8A9E3"/>
      <!-- Warm lit interior bays -->
      <rect x="93" y="146" width="12" height="28" fill="{AMBER}" opacity="0.72" class="ac-book"/>
      <rect x="123" y="146" width="12" height="28" fill="{MOON_GOLD}" opacity="0.65" class="ac-book" style="animation-delay:-0.9s;"/>
      <rect x="197" y="146" width="12" height="28" fill="{MOON_GOLD}" opacity="0.65" class="ac-book" style="animation-delay:-0.5s;"/>
      <rect x="227" y="146" width="12" height="28" fill="{AMBER}" opacity="0.72" class="ac-book" style="animation-delay:-1.3s;"/>
      <!-- Grand gold double doors -->
      <rect x="155" y="156" width="22" height="50" fill="#170E33"/>
      <rect x="158" y="160" width="7" height="46" fill="{AMBER}" opacity="0.88"/>
      <rect x="167" y="160" width="7" height="46" fill="{AMBER}" opacity="0.88"/>
      <!-- Stepped base -->
      <rect x="58" y="206" width="216" height="8" fill="#6E52B5"/>
      <rect x="158" y="214" width="16" height="14" fill="#8B75C7"/>
    </g>

    <!-- Warm garden lantern 1 -->
    <g shape-rendering="crispEdges">
      <rect x="291" y="182" width="3" height="32" fill="#6D5A9A"/>
      <circle cx="292.5" cy="180" r="14" fill="{MOON_GOLD}" opacity="0.16" class="ac-lmp-h"/>
      <rect x="287" y="175" width="11" height="8" fill="{AMBER}" class="ac-lmp"/>
    </g>

    <!-- ==================== SCENE 2: KNOWLEDGE VAULT (center 450) ==================== -->
    <!-- Floating glowing Certificate Shield Crest -->
    <circle cx="450" cy="72" r="36" fill="{CYAN}" opacity="0.16" class="ac-halo-c"/>
    <g shape-rendering="crispEdges" class="ac-crest">
      <path d="M 450 48 L 474 56 L 471 78 L 450 96 L 429 78 L 426 56 Z" fill="#182B4F" stroke="{CYAN}" stroke-width="2.2"/>
      <rect x="438" y="64" width="24" height="16" rx="2" fill="{AMBER}"/>
      <rect x="442" y="68" width="16" height="2.5" fill="#170E33"/>
      <rect x="442" y="73" width="11" height="2.5" fill="#170E33"/>
    </g>
    <!-- Vault arched roof + dual display shelves -->
    <g shape-rendering="crispEdges">
      <path d="M 340 120 Q 450 86 560 120 Z" fill="#463485"/>
      <rect x="334" y="118" width="232" height="8" fill="#7058BA"/>
      <rect x="348" y="126" width="204" height="84" fill="#2A1F59"/>
      <!-- Dark showcase window frame -->
      <rect x="370" y="134" width="160" height="62" fill="#110B26" stroke="#7A65C7" stroke-width="2"/>
      <rect x="370" y="158" width="160" height="5" fill="#4E3B96"/>
      <rect x="370" y="188" width="160" height="5" fill="#4E3B96"/>
      {''.join(vault_items)}
      <rect x="340" y="210" width="220" height="8" fill="#6E52B5"/>
      <rect x="442" y="218" width="16" height="12" fill="#8B75C7"/>
    </g>

    <!-- Warm garden lantern 2 -->
    <g shape-rendering="crispEdges">
      <rect x="605" y="182" width="3" height="32" fill="#6D5A9A"/>
      <circle cx="606.5" cy="180" r="14" fill="{MOON_GOLD}" opacity="0.16" class="ac-lmp-h"/>
      <rect x="601" y="175" width="11" height="8" fill="{AMBER}" class="ac-lmp"/>
    </g>

    <!-- ==================== SCENE 3: CAMPFIRE & PRESENTATIONS (center 734) ==================== -->
    <g shape-rendering="crispEdges">
      <!-- Pixel pine trees framing clearing -->
      <rect x="642" y="180" width="8" height="24" fill="#5C3A21"/>
      <polygon points="622,180 646,136 670,180" fill="#1E6B59"/>
      <polygon points="629,158 646,120 663,158" fill="#2C8A72"/>

      <rect x="838" y="178" width="9" height="26" fill="#5C3A21"/>
      <polygon points="816,178 842,130 868,178" fill="#1E6B59"/>
      <polygon points="824,154 842,114 860,154" fill="#2C8A72"/>

      <rect x="794" y="186" width="8" height="20" fill="#5C3A21"/>
      <polygon points="776,186 798,148 820,186" fill="#185449"/>
      <polygon points="782,166 798,136 814,166" fill="#227564"/>

      <!-- Chalkboard / presentation easel with glowing diagram -->
      <rect x="676" y="156" width="4" height="38" fill="#8C6244"/>
      <rect x="720" y="156" width="4" height="38" fill="#8C6244"/>
      <rect x="670" y="128" width="60" height="34" rx="2" fill="#132A2E" stroke="#A67C52" stroke-width="2.5"/>
      <!-- Diagram nodes on board -->
      <circle cx="684" cy="145" r="4" fill="{AMBER}"/>
      <circle cx="702" cy="138" r="4" fill="{CYAN}"/>
      <circle cx="716" cy="149" r="4" fill="{MINT}"/>
      <line x1="688" y1="143" x2="698" y2="140" stroke="{MOON_GOLD}" stroke-width="1.5"/>
      <line x1="705" y1="140" x2="713" y2="146" stroke="{MOON_GOLD}" stroke-width="1.5"/>

      <!-- Presenter bobbing beside easel -->
      <g class="ac-pres">
        <rect x="742" y="140" width="14" height="14" fill="#E6B89C"/>
        <rect x="742" y="136" width="14" height="6" fill="#1E102E"/>
        <rect x="739" y="154" width="20" height="22" fill="#9D72CE"/>
        <line x1="739" y1="160" x2="725" y2="149" stroke="#FDE68A" stroke-width="2"/>
      </g>

      <!-- Warm glowing campfire in clearing -->
      <circle cx="734" cy="192" r="36" fill="#F97316" opacity="0.24" class="ac-fire-halo"/>
      <rect x="720" y="202" width="28" height="7" fill="#78350F"/>
      <rect x="724" y="186" width="20" height="18" fill="#F97316" class="ac-fl-out"/>
      <rect x="729" y="177" width="10" height="22" fill="{AMBER}" class="ac-fl-out"/>
      <rect x="731" y="184" width="6" height="14" fill="#FFFBEB" class="ac-fl-in"/>

      <!-- Rising glowing ember sparks -->
      <rect x="728" y="176" width="3" height="3" fill="#FDE047" class="ac-em-1"/>
      <rect x="737" y="174" width="3" height="3" fill="#FB923C" class="ac-em-2"/>
      <rect x="733" y="172" width="2.5" height="2.5" fill="#FFFBEB" class="ac-em-3"/>

      <!-- Seated pixel attendees facing the fire & board -->
      <rect x="668" y="190" width="16" height="18" fill="#C084FC"/>
      <rect x="670" y="178" width="12" height="12" fill="#E6B89C"/>
      <rect x="670" y="176" width="12" height="5" fill="#1E102E"/>

      <rect x="690" y="190" width="16" height="18" fill="#60A5FA"/>
      <rect x="692" y="178" width="12" height="12" fill="#D4A383"/>
      <rect x="692" y="176" width="12" height="5" fill="#1E102E"/>

      <rect x="760" y="190" width="16" height="18" fill="#34D399"/>
      <rect x="762" y="178" width="12" height="12" fill="#E6B89C"/>
      <rect x="762" y="176" width="12" height="5" fill="#1E102E"/>

      <rect x="782" y="190" width="16" height="18" fill="#FB923C"/>
      <rect x="784" y="178" width="12" height="12" fill="#D4A383"/>
      <rect x="784" y="176" width="12" height="5" fill="#1E102E"/>
    </g>

    <!-- Drifting meadow fireflies -->
    {ff_svg}

    <!-- Dark bottom band & 3 cards -->
    <rect x="0" y="250" width="{w}" height="172" fill="#0F0A1F"/>
    <rect x="0" y="248" width="{w}" height="3" fill="#3B2B6E"/>
    {''.join(card_svg)}
  </g>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="12" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
</svg>
"""


# ==============================================================================
# 7. CURRENTLY EXPLORING (3 Space Planets)
# ==============================================================================
def build_exploring() -> str:
    w, h = 900, 248
    sp_css = COMMON_CSS + """
    /* Gentle staggered floating planets */
    .sp-p1 { animation: sp-bob 4.4s ease-in-out infinite alternate; }
    .sp-p2 { animation: sp-bob 4.8s ease-in-out -1.6s infinite alternate; }
    .sp-p3 { animation: sp-bob 5.2s ease-in-out -3.0s infinite alternate; }
    @keyframes sp-bob {
      from { transform: translateY(-5px); }
      to   { transform: translateY(5px); }
    }

    /* Breathing planet atmosphere halos */
    .sp-h1 { transform-origin: 158px 100px; animation: sp-halo 4.4s ease-in-out infinite alternate; }
    .sp-h2 { transform-origin: 450px 100px; animation: sp-halo 4.8s ease-in-out -1.6s infinite alternate; }
    .sp-h3 { transform-origin: 742px 100px; animation: sp-halo 5.2s ease-in-out -3.0s infinite alternate; }
    @keyframes sp-halo {
      from { opacity: 0.10; transform: scale(0.92); }
      to   { opacity: 0.24; transform: scale(1.10); }
    }

    /* Flowing shimmer sweeping around Planet 1 ring */
    .sp-ring-flow { animation: sp-rdash 3.8s linear infinite; }
    @keyframes sp-rdash { to { stroke-dashoffset: -380; } }

    /* Full 360-degree orbiting satellite around Planet 2 (450, 100) */
    .sp-sat-orb { transform-origin: 450px 100px; animation: sp-orb 9.5s linear infinite; }
    /* Counter-rotate satellite body stays upright? Actually tilted orbit looks sleek and authentic! */
    @keyframes sp-orb {
      from { transform: rotate(0deg); }
      to   { transform: rotate(360deg); }
    }
    .sp-sat-ping { animation: sp-pg 1.4s ease-in-out infinite alternate; }
    @keyframes sp-pg { from { opacity: 0.35; } to { opacity: 1; } }

    /* Orbiting golden moon around Planet 3 (742, 100) */
    .sp-m3-orb { transform-origin: 742px 100px; animation: sp-orb-rev 12s linear infinite; }
    @keyframes sp-orb-rev {
      from { transform: rotate(0deg); }
      to   { transform: rotate(-360deg); }
    }

    /* Orbiting tiny violet moonlet around Planet 1 (158, 100) */
    .sp-m1-orb { transform-origin: 158px 100px; animation: sp-orb 13s linear -4s infinite; }

    /* Gentle drifting cloud bands inside Planet 3 sphere */
    .sp-band-a { animation: sp-bnd 6.5s ease-in-out infinite alternate; }
    .sp-band-b { animation: sp-bnd 8.0s ease-in-out infinite alternate-reverse; }
    @keyframes sp-bnd {
      from { transform: translateX(-8px); }
      to   { transform: translateX(8px); }
    }

    /* Subtle periodic shooting stars in open gaps */
    .sp-shoot-1 { opacity: 0; animation: sp-sh1 7.8s cubic-bezier(0.2, 0.6, 0.3, 1) -1.5s infinite; }
    @keyframes sp-sh1 {
      0%, 72% { opacity: 0; transform: translate(-20px, -10px); }
      76%     { opacity: 0.9; }
      88%     { opacity: 0; transform: translate(110px, 46px); }
      100%    { opacity: 0; transform: translate(110px, 46px); }
    }
    .sp-shoot-2 { opacity: 0; animation: sp-sh2 9.2s cubic-bezier(0.2, 0.6, 0.3, 1) -5.2s infinite; }
    @keyframes sp-sh2 {
      0%, 74% { opacity: 0; transform: translate(-18px, -8px); }
      78%     { opacity: 0.85; }
      90%     { opacity: 0; transform: translate(100px, 42px); }
      100%    { opacity: 0; transform: translate(100px, 42px); }
    }

    @media (prefers-reduced-motion: reduce) {
      .sp-p1, .sp-p2, .sp-p3, .sp-h1, .sp-h2, .sp-h3, .sp-ring-flow,
      .sp-sat-orb, .sp-sat-ping, .sp-m3-orb, .sp-m1-orb,
      .sp-band-a, .sp-band-b, .sp-shoot-1, .sp-shoot-2 {
        animation: none;
      }
      .sp-shoot-1, .sp-shoot-2 { opacity: 0; }
    }
    """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Animated Currently Exploring: Local LLMs, Full-Stack APIs, and Applied ML Pipelines">
  <defs>
    <linearGradient id="sp-sky" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#090616"/>
      <stop offset="50%" stop-color="#170E33"/>
      <stop offset="100%" stop-color="#0B0719"/>
    </linearGradient>
    <linearGradient id="sp-streak" x1="0" y1="0" x2="1" y2="0.42">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="100%" stop-color="#E9D5FF" stop-opacity="0.95"/>
    </linearGradient>
    <radialGradient id="pl-1" cx="35%" cy="32%" r="65%">
      <stop offset="0%" stop-color="#D8B4FE"/>
      <stop offset="60%" stop-color="#7C3AED"/>
      <stop offset="100%" stop-color="#2E1065"/>
    </radialGradient>
    <radialGradient id="pl-2" cx="35%" cy="32%" r="65%">
      <stop offset="0%" stop-color="#99F6E4"/>
      <stop offset="60%" stop-color="#0D9488"/>
      <stop offset="100%" stop-color="#115E59"/>
    </radialGradient>
    <radialGradient id="pl-3" cx="35%" cy="32%" r="65%">
      <stop offset="0%" stop-color="#FDE68A"/>
      <stop offset="60%" stop-color="#D97706"/>
      <stop offset="100%" stop-color="#78350F"/>
    </radialGradient>
    <clipPath id="sp-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12"/></clipPath>
    <clipPath id="sp-p3-clip"><circle cx="742" cy="100" r="40"/></clipPath>
  </defs>
  <style>{sp_css}</style>
  <g clip-path="url(#sp-clip)">
    <rect width="{w}" height="{h}" fill="url(#sp-sky)"/>
    {stars_layer(w, h, 58, 404, h - 16)}

    <!-- Subtle calm shooting stars in open gaps -->
    <g class="sp-shoot-1">
      <line x1="254" y1="28" x2="314" y2="53" stroke="url(#sp-streak)" stroke-width="2" stroke-linecap="round"/>
      <circle cx="314" cy="53" r="2" fill="#FFFFFF"/>
    </g>
    <g class="sp-shoot-2">
      <line x1="564" y1="22" x2="620" y2="46" stroke="url(#sp-streak)" stroke-width="1.8" stroke-linecap="round"/>
      <circle cx="620" cy="46" r="1.8" fill="#FEF3C7"/>
    </g>

    <!-- Planet 1: Local LLMs -->
    <g class="sp-p1">
      <circle cx="158" cy="100" r="64" fill="{VIOLET}" opacity="0.16" class="sp-h1"/>
      <ellipse cx="158" cy="104" rx="74" ry="18" fill="none" stroke="{LAVENDER}" stroke-width="5" opacity="0.46" transform="rotate(-14 158 104)"/>
      <circle cx="158" cy="100" r="40" fill="url(#pl-1)"/>
      <ellipse cx="158" cy="104" rx="74" ry="18" fill="none" stroke="#F3E8FF" stroke-width="3" opacity="0.85" stroke-dasharray="110 270" transform="rotate(-14 158 104)" class="sp-ring-flow"/>
      <g class="sp-m1-orb">
        <circle cx="206" cy="74" r="4.5" fill="#E9D5FF"/>
        <circle cx="204.5" cy="72.5" r="1.5" fill="#FFFFFF" opacity="0.8"/>
      </g>
    </g>
    <g>
      <rect x="64" y="168" width="188" height="58" rx="9" fill="#140D2A" stroke="{VIOLET}" stroke-width="1.4" opacity="0.96"/>
      <text x="158" y="189" text-anchor="middle" fill="{LAVENDER}" font-family='{FONT_MONO}' font-size="10.5" font-weight="700">EXPLORING // 01</text>
      <text x="158" y="211" text-anchor="middle" fill="{TEXT_WHITE}" font-family='{FONT_SANS}' font-size="16" font-weight="800">Local LLMs</text>
    </g>

    <!-- Planet 2: Full-Stack APIs (with full 360 orbiting satellite!) -->
    <g class="sp-p2">
      <circle cx="450" cy="100" r="64" fill="{MINT}" opacity="0.16" class="sp-h2"/>
      <circle cx="450" cy="100" r="57" fill="none" stroke="{CYAN}" stroke-width="1.1" stroke-dasharray="4 6" opacity="0.32"/>
      <circle cx="450" cy="100" r="40" fill="url(#pl-2)"/>
      <g class="sp-sat-orb">
        <g transform="translate(495, 58)">
          <rect x="0" y="0" width="12" height="8" rx="2" fill="#E2E8F0"/>
          <rect x="-8" y="2" width="7" height="4" fill="{CYAN}"/>
          <rect x="13" y="2" width="7" height="4" fill="{CYAN}"/>
          <circle cx="6" cy="-3" r="2.2" fill="{MINT}" class="sp-sat-ping"/>
        </g>
      </g>
    </g>
    <g>
      <rect x="356" y="168" width="188" height="58" rx="9" fill="#140D2A" stroke="{MINT}" stroke-width="1.4" opacity="0.96"/>
      <text x="450" y="189" text-anchor="middle" fill="{MINT}" font-family='{FONT_MONO}' font-size="10.5" font-weight="700">EXPLORING // 02</text>
      <text x="450" y="211" text-anchor="middle" fill="{TEXT_WHITE}" font-family='{FONT_SANS}' font-size="16" font-weight="800">Full-Stack APIs</text>
    </g>

    <!-- Planet 3: Applied ML and NLP (drifting gas bands + orbiting golden moon) -->
    <g class="sp-p3">
      <circle cx="742" cy="100" r="64" fill="{AMBER}" opacity="0.16" class="sp-h3"/>
      <circle cx="742" cy="100" r="55" fill="none" stroke="{AMBER}" stroke-width="1.0" stroke-dasharray="3 7" opacity="0.28"/>
      <circle cx="742" cy="100" r="40" fill="url(#pl-3)"/>
      <g clip-path="url(#sp-p3-clip)">
        <path d="M 692 90 Q 742 103 792 90" fill="none" stroke="#92400E" stroke-width="5" opacity="0.45" class="sp-band-a"/>
        <path d="M 692 109 Q 742 120 792 109" fill="none" stroke="#FFFBEB" stroke-width="3" opacity="0.38" class="sp-band-b"/>
        <path d="M 696 76 Q 742 84 788 76" fill="none" stroke="#B45309" stroke-width="2.5" opacity="0.30" class="sp-band-b"/>
      </g>
      <g class="sp-m3-orb">
        <circle cx="797" cy="100" r="4" fill="#FDE68A"/>
      </g>
    </g>
    <g>
      <rect x="648" y="168" width="188" height="58" rx="9" fill="#140D2A" stroke="{AMBER}" stroke-width="1.4" opacity="0.96"/>
      <text x="742" y="189" text-anchor="middle" fill="{AMBER}" font-family='{FONT_MONO}' font-size="10.5" font-weight="700">EXPLORING // 03</text>
      <text x="742" y="211" text-anchor="middle" fill="{TEXT_WHITE}" font-family='{FONT_SANS}' font-size="16" font-weight="800">Applied ML &amp; NLP</text>
    </g>
  </g>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="12" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
</svg>
"""


def write_svg(name: str, content: str) -> None:
    ET.fromstring(content)
    path = os.path.join(OUT_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Wrote", path)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    write_svg("banner.svg", build_banner())
    write_svg("about.svg", build_about())
    write_svg("tech-stack.svg", build_tech_stack())
    for fname, content in build_projects().items():
        write_svg(fname, content)
    write_svg("experience.svg", build_experience())
    write_svg("achievements.svg", build_achievements())
    write_svg("exploring.svg", build_exploring())


if __name__ == "__main__":
    main()
