#!/usr/bin/env python3
"""Generate static light & dark transit-map SVGs for the GitHub profile README."""

import os
import xml.etree.ElementTree as ET

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
FONT = 'system-ui, -apple-system, "Segoe UI", Arial, sans-serif'

LINE_AI = "#E4572E"
LINE_WEB = "#0F9D8A"
LINE_PY = "#E9A100"

THEMES = {
    "light": {
        "bg": "#F7F8FA",
        "surface": "#FFFFFF",
        "ink": "#14213D",
        "muted": "#4A5878",
        "subtle": "#D6DCE6",
        "station_fill": "#FFFFFF",
        "window": "#F7F8FA",
    },
    "dark": {
        "bg": "#0D1117",
        "surface": "#161B22",
        "ink": "#E6EDF3",
        "muted": "#9AA5B4",
        "subtle": "#30363D",
        "station_fill": "#0D1117",
        "window": "#0D1117",
    },
}


def build_header_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 180" width="720" height="180" role="img" aria-labelledby="header-title header-desc">
  <title id="header-title">Sriramprasath R</title>
  <desc id="header-desc">Sriramprasath R, B.Tech IT, Software Engineering, Full-Stack and AI/ML, with three transit lines for AI/ML, Python core and Web/Full-stack.</desc>
  <style>
    .train {{
      animation: train-glide 10s ease-in-out infinite alternate;
    }}
    @keyframes train-glide {{
      0%, 10% {{ transform: translateX(442px); }}
      90%, 100% {{ transform: translateX(638px); }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .train {{
        animation: none;
        transform: translateX(534px);
      }}
    }}
  </style>

  <!-- Flat transit nameplate canvas -->
  <rect x="0.75" y="0.75" width="718.5" height="178.5" rx="12" fill="{t['bg']}" stroke="{t['subtle']}" stroke-width="1.5"/>

  <!-- Left nameplate typography -->
  <text x="36" y="78" fill="{t['ink']}" font-family='{FONT}' font-size="40" font-weight="800" letter-spacing="-0.8">Sriramprasath R</text>
  <text x="36" y="116" fill="{t['muted']}" font-family='{FONT}' font-size="20" font-weight="500">B.Tech IT &#183; Full-Stack &amp; AI/ML</text>

  <!-- Three octilinear (45&#176; / 90&#176;) transit lines leaving the name -->
  <path d="M 412 62 L 456 62 L 484 34 L 688 34" fill="none" stroke="{LINE_AI}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M 412 90 L 688 90" fill="none" stroke="{LINE_PY}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M 412 118 L 456 118 L 484 146 L 688 146" fill="none" stroke="{LINE_WEB}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Animated flat metro train on the Python core line -->
  <g class="train" transform="translate(442, 0)">
    <rect x="-20" y="78" width="40" height="24" rx="7" fill="{t['ink']}"/>
    <rect x="-20" y="90" width="40" height="4" fill="{LINE_PY}"/>
    <rect x="-14" y="83" width="7" height="5" rx="1.5" fill="{t['window']}"/>
    <rect x="-3.5" y="83" width="7" height="5" rx="1.5" fill="{t['window']}"/>
    <rect x="7" y="83" width="7" height="5" rx="1.5" fill="{t['window']}"/>
  </g>

  <!-- Origin station markers -->
  <circle cx="412" cy="62" r="7" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <circle cx="412" cy="90" r="7" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <circle cx="412" cy="118" r="7" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
</svg>
"""


def build_route_map_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    # Track X positions: 64, 108, 152 (spacing = 44px)
    # Every diagonal bend is strictly 45 degrees (|dx| == |dy|).
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 858" width="540" height="858" role="img" aria-labelledby="map-title map-desc">
  <title id="map-title">Project Route Map</title>
  <desc id="map-desc">Vertical transit map showing six repositories across AI/ML, Python core and Web/Full-stack lines: NOVAX-AI (AI/ML and Python), trust-management-portal (Web and Python), PhishGuard and movie-recommendation-system (AI/ML and Web), CampusQuery (Python with AI/ML spur), Tic-Tac-Toe-AI (Python with Web spur), leading to a dashed segment labelled Next: Internship.</desc>

  <!-- Flat canvas -->
  <rect x="0.75" y="0.75" width="538.5" height="856.5" rx="12" fill="{t['bg']}" stroke="{t['subtle']}" stroke-width="1.5"/>

  <!-- Heading & line legend -->
  <text x="32" y="42" fill="{t['ink']}" font-family='{FONT}' font-size="22" font-weight="800" letter-spacing="-0.3">Project Route Map</text>

  <rect x="32" y="65" width="22" height="8" rx="4" fill="{LINE_AI}"/>
  <text x="61" y="75" fill="{t['ink']}" font-family='{FONT}' font-size="15.5" font-weight="600">AI/ML</text>

  <rect x="130" y="65" width="22" height="8" rx="4" fill="{LINE_PY}"/>
  <text x="159" y="75" fill="{t['ink']}" font-family='{FONT}' font-size="15.5" font-weight="600">Python core</text>

  <rect x="276" y="65" width="22" height="8" rx="4" fill="{LINE_WEB}"/>
  <text x="305" y="75" fill="{t['ink']}" font-family='{FONT}' font-size="15.5" font-weight="600">Web / Full-stack</text>

  <line x1="32" y1="98" x2="508" y2="98" stroke="{t['subtle']}" stroke-width="1.5"/>

  <!-- ==================== TRUNK LINES (45&#176; & 90&#176; only) ==================== -->

  <!-- Python core (#E9A100): starts at x=108, crosses 45&#176; to x=64, converges 45&#176; to x=108 -->
  <path d="M 108 128 L 108 308 L 64 352 L 64 706 L 108 750" fill="none" stroke="{LINE_PY}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Web / Full-stack (#0F9D8A): straight down x=152, converges 45&#176; to x=108 -->
  <path d="M 152 128 L 152 706 L 108 750" fill="none" stroke="{LINE_WEB}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Halo under AI/ML 45&#176; overpass where it crosses Python core -->
  <path d="M 64 308 L 108 352" fill="none" stroke="{t['bg']}" stroke-width="17" stroke-linecap="butt" stroke-linejoin="round"/>

  <!-- AI/ML (#E4572E): starts at x=64, crosses 45&#176; to x=108, straight down to y=750 -->
  <path d="M 64 128 L 64 308 L 108 352 L 108 750" fill="none" stroke="{LINE_AI}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Subtle zone divider above smaller stations -->
  <line x1="184" y1="538" x2="508" y2="538" stroke="{t['subtle']}" stroke-width="1.5" stroke-dasharray="5 5"/>
  <rect x="372" y="527" width="136" height="22" fill="{t['bg']}"/>
  <text x="508" y="543" text-anchor="end" fill="{t['muted']}" font-family='{FONT}' font-size="14" font-weight="600">Smaller stations</text>

  <!-- Branch spur: CampusQuery (AI/ML -> Python at exact 45&#176;) -->
  <path d="M 108 558 L 82 584 L 64 584" fill="none" stroke="{LINE_AI}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Branch spur: Tic-Tac-Toe-AI (Web -> Python at exact 45&#176;, with symmetric overpass halo over AI/ML) -->
  <path d="M 117 664 L 99 664" fill="none" stroke="{t['bg']}" stroke-width="11" stroke-linecap="butt"/>
  <path d="M 152 638 L 126 664 L 64 664" fill="none" stroke="{LINE_WEB}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Dashed continuation to Next: Internship -->
  <line x1="108" y1="762" x2="108" y2="796" stroke="{t['ink']}" stroke-width="5" stroke-linecap="round" stroke-dasharray="7 9"/>

  <!-- ==================== TERMINUS TICKS ==================== -->
  <line x1="56" y1="128" x2="72" y2="128" stroke="{LINE_AI}" stroke-width="5" stroke-linecap="round"/>
  <line x1="100" y1="128" x2="116" y2="128" stroke="{LINE_PY}" stroke-width="5" stroke-linecap="round"/>
  <line x1="144" y1="128" x2="160" y2="128" stroke="{LINE_WEB}" stroke-width="5" stroke-linecap="round"/>

  <!-- ==================== STATIONS ==================== -->

  <!-- Stop 1: NOVAX-AI (AI/ML + Python interchange pill) -->
  <rect x="52" y="166" width="68" height="24" rx="12" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <text x="184" y="176" fill="{t['ink']}" font-family='{FONT}' font-size="18.5" font-weight="700">NOVAX-AI</text>
  <text x="184" y="198" fill="{t['muted']}" font-family='{FONT}' font-size="15" font-weight="400">Ollama (gemma3) &#183; SQLite &#183; multi-user</text>

  <!-- Stop 2: trust-management-portal (Python + Web interchange pill) -->
  <rect x="96" y="254" width="68" height="24" rx="12" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <text x="184" y="264" fill="{t['ink']}" font-family='{FONT}' font-size="18.5" font-weight="700">trust-management-portal</text>
  <text x="184" y="286" fill="{t['muted']}" font-family='{FONT}' font-size="15" font-weight="400">FastAPI &#183; SQLAlchemy &#183; React &#183; JWT</text>

  <!-- Stop 3: PhishGuard (AI/ML + Web interchange pill) -->
  <rect x="96" y="388" width="68" height="24" rx="12" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <text x="184" y="398" fill="{t['ink']}" font-family='{FONT}' font-size="18.5" font-weight="700">PhishGuard</text>
  <text x="184" y="420" fill="{t['muted']}" font-family='{FONT}' font-size="15" font-weight="400">phishing-email-detection &#183; DFA + ML</text>

  <!-- Stop 4: movie-recommendation-system (AI/ML + Web interchange pill) -->
  <rect x="96" y="472" width="68" height="24" rx="12" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <text x="184" y="482" fill="{t['ink']}" font-family='{FONT}' font-size="18.5" font-weight="700">movie-recommendation-system</text>
  <text x="184" y="504" fill="{t['muted']}" font-family='{FONT}' font-size="15" font-weight="400">Django &#183; TF-IDF + SVD &#183; cosine</text>

  <!-- Stop 5: CampusQuery (Python circle + AI/ML spur) -->
  <circle cx="64" cy="584" r="10.5" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <text x="184" y="582" fill="{t['ink']}" font-family='{FONT}' font-size="17.5" font-weight="700">CampusQuery</text>
  <text x="184" y="604" fill="{t['muted']}" font-family='{FONT}' font-size="15" font-weight="400">college-assistant-chatbot &#183; Flask &#183; JSON</text>

  <!-- Stop 6: Tic-Tac-Toe-AI (Python circle + Web spur) -->
  <circle cx="64" cy="664" r="10.5" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <text x="184" y="662" fill="{t['ink']}" font-family='{FONT}' font-size="17.5" font-weight="700">Tic-Tac-Toe-AI</text>
  <text x="184" y="684" fill="{t['muted']}" font-family='{FONT}' font-size="15" font-weight="400">Minimax + alpha-beta &#183; Flask</text>

  <!-- Next Stop: Internship -->
  <circle cx="108" cy="806" r="12" fill="{t['station_fill']}" stroke="{t['ink']}" stroke-width="3.5"/>
  <circle cx="108" cy="806" r="4.5" fill="{t['ink']}"/>
  <text x="184" y="804" fill="{t['ink']}" font-family='{FONT}' font-size="19" font-weight="800">Next: Internship</text>
  <text x="184" y="826" fill="{t['muted']}" font-family='{FONT}' font-size="15" font-weight="500">Software Engineering &#183; Full-Stack &#183; AI/ML</text>
</svg>
"""


def write_and_validate(filename: str, content: str) -> None:
    ET.fromstring(content)
    path = os.path.join(OUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Wrote", path)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    for theme in ("light", "dark"):
        write_and_validate(f"header-{theme}.svg", build_header_svg(theme))
        write_and_validate(f"route-map-{theme}.svg", build_route_map_svg(theme))


if __name__ == "__main__":
    main()
