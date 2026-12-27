#!/usr/bin/env python3
"""Generate dark-purple pixel-art activity train SVG and isometric 3D contribution skyline SVG.

Uses only the Python standard library and the built-in GITHUB_TOKEN (optional
for local runs). Keeps existing SVGs untouched if any fetch fails.
"""

import argparse
import html
import json
import os
import random
import re
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT_DIR, "assets")
FONT_SANS = 'system-ui, -apple-system, "Segoe UI", Arial, sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

BORDER = "#3B2B6E"
TEXT_WHITE = "#F5F3FF"
TEXT_MUTED = "#B8AED8"
TEXT_DIM = "#8E80B8"
VIOLET = "#8B5CF6"
LAVENDER = "#C4B5FD"
MINT = "#34D399"
CYAN = "#38BDF8"
AMBER = "#FBBF24"
PINK = "#F472B6"
CORAL = "#FB7185"

LANG_COLORS = {
    "Python": "#FBBF24",
    "TypeScript": "#38BDF8",
    "JavaScript": "#F472B6",
    "CSS": "#A78BFA",
    "HTML": "#FB7185",
    "Other": "#64748B",
}
KNOWN_ORDER = ["Python", "TypeScript", "JavaScript", "CSS", "HTML"]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def gh_get(url: str, token: str | None) -> object:
    headers = {
        "User-Agent": "sriramprasath1209-profile-activity/2.0",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_contributions_graphql(username: str, token: str) -> tuple[int, list[dict]]:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    body = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "User-Agent": "sriramprasath1209-profile-activity/2.0",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    total = int(cal["totalContributions"])
    days = []
    for week in cal["weeks"]:
        for d in week["contributionDays"]:
            days.append(
                {
                    "date": d["date"],
                    "count": int(d["contributionCount"]),
                    "level": level_map.get(d["contributionLevel"], 0),
                }
            )
    days.sort(key=lambda x: x["date"])
    return total, days


def fetch_contributions_public(username: str) -> tuple[int, list[dict]]:
    req = urllib.request.Request(
        f"https://github.com/users/{username}/contributions",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="replace")
    m_tot = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", raw, re.I)
    total = int(m_tot.group(1).replace(",", "")) if m_tot else 0
    found = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', raw)
    days = sorted(
        [{"date": d, "level": int(lvl), "count": None} for d, lvl in found],
        key=lambda x: x["date"],
    )
    return total, days


def load_live_data(username: str, token: str | None) -> tuple[dict[str, int], list[dict[str, str]], int, int, list[dict]]:
    repos = gh_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed", token)
    if not isinstance(repos, list):
        raise ValueError("Unexpected repos response from GitHub API")

    public_repo_count = 0
    lang_totals: dict[str, int] = {}
    recent: list[dict[str, str]] = []

    for repo in repos:
        if repo.get("fork") or repo.get("private"):
            continue
        public_repo_count += 1
        name = repo.get("name", "")
        if not name or name.lower() == username.lower():
            continue

        langs_url = repo.get("languages_url")
        if langs_url:
            langs = gh_get(langs_url, token)
            if isinstance(langs, dict):
                for lang, nbytes in langs.items():
                    lang_totals[lang] = lang_totals.get(lang, 0) + int(nbytes)

        pushed_at = repo.get("pushed_at") or repo.get("updated_at") or ""
        recent.append({"name": name, "date": pushed_at[:10], "language": repo.get("language") or "Other"})

    recent.sort(key=lambda r: r["date"], reverse=True)

    total_contrib = 0
    days: list[dict] = []
    if token:
        try:
            total_contrib, days = fetch_contributions_graphql(username, token)
        except Exception:
            total_contrib, days = fetch_contributions_public(username)
    else:
        total_contrib, days = fetch_contributions_public(username)

    return lang_totals, recent[:4], public_repo_count, total_contrib, days


def load_cached_data(cache_dir: str, username: str) -> tuple[dict[str, int], list[dict[str, str]], int, int, list[dict]]:
    with open(os.path.join(cache_dir, "repo_details.json"), "r", encoding="utf-8") as f:
        details = json.load(f)

    lang_totals: dict[str, int] = {}
    recent: list[dict[str, str]] = []
    public_repo_count = 0
    for name, info in details.items():
        if info.get("repo_status") != 200 or info.get("fork") or info.get("private"):
            continue
        public_repo_count += 1
        if name.lower() == username.lower():
            continue
        for lang, nbytes in (info.get("languages") or {}).items():
            lang_totals[lang] = lang_totals.get(lang, 0) + int(nbytes)
        pushed_at = info.get("pushed_at") or ""
        recent.append({"name": name, "date": pushed_at[:10], "language": info.get("language") or "Other"})

    recent.sort(key=lambda r: r["date"], reverse=True)

    total_contrib = 0
    days: list[dict] = []
    contrib_path = os.path.join(cache_dir, "contributions.json")
    if os.path.isfile(contrib_path):
        with open(contrib_path, "r", encoding="utf-8") as f:
            cdata = json.load(f)
        total_contrib = int(cdata.get("total_contributions", 0))
        days = list(cdata.get("days", []))

    return lang_totals, recent[:4], public_repo_count, total_contrib, days


def summarize_languages(lang_totals: dict[str, int]) -> list[tuple[str, float]]:
    total = sum(lang_totals.values())
    if total <= 0:
        return [("Other", 100.0)]
    items: list[tuple[str, float]] = []
    other = 0
    for lang, nbytes in lang_totals.items():
        if lang in KNOWN_ORDER:
            items.append((lang, (nbytes / total) * 100.0))
        else:
            other += nbytes
    items.sort(key=lambda x: -x[1])
    if other > 0:
        items.append(("Other", (other / total) * 100.0))
    return items


def stars_layer(w: int, h: int, count: int, seed: int, max_y: int) -> str:
    rng = random.Random(seed)
    cols = ["#FFFFFF", "#E9D5FF", "#C4B5FD", "#FDE68A"]
    out = []
    for i in range(count):
        x = rng.randint(14, w - 14)
        y = rng.randint(12, max_y)
        s = rng.choice([2, 2, 3])
        cls = ' class="act-tw"' if i % 4 == 0 else (' class="act-tw-s"' if i % 6 == 0 else "")
        out.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{rng.choice(cols)}" opacity="{rng.uniform(0.35, 0.9):.2f}"{cls}/>')
    return "".join(out)


def build_activity_train_svg(
    lang_summary: list[tuple[str, float]],
    recent: list[dict[str, str]],
    public_repos: int,
    total_contrib: int,
    days: list[dict],
) -> str:
    w, h = 900, 368
    top_lang = lang_summary[0][0] if lang_summary else "Python"
    top_pct = lang_summary[0][1] if lang_summary else 0.0
    active_days = sum(1 for d in days if d.get("level", 0) > 0)

    # Top 3 stat cards
    cards = [
        (36, f"{total_contrib}", "contributions (12 mo)", AMBER),
        (322, f"{public_repos}", f"public repos · {active_days} active days", PINK),
        (608, f"{top_lang}", f"top language ({top_pct:.1f}%)", MINT),
    ]
    stat_svg = []
    for cx, big, sub, col in cards:
        stat_svg.append(
            f'<rect x="{cx}" y="22" width="256" height="72" rx="10" fill="#160F2D" stroke="{col}" stroke-width="1.6"/>'
            f'<text x="{cx + 128}" y="58" text-anchor="middle" fill="{col}" font-family=\'{FONT_SANS}\' font-size="27" font-weight="800">{esc(big)}</text>'
            f'<text x="{cx + 128}" y="80" text-anchor="middle" fill="{TEXT_MUTED}" font-family=\'{FONT_MONO}\' font-size="11.5">{esc(sub)}</text>'
        )

    # Pixel freight train cars (one car per top language!) with spinning wheel spokes
    cars = lang_summary[:5]
    car_parts = []
    car_x = 186
    car_y = 148
    car_w = 122
    car_h = 54
    for i, (lang, pct) in enumerate(cars):
        col = LANG_COLORS.get(lang, LANG_COLORS["Other"])
        # Coupler bar
        car_parts.append(f'<rect x="{car_x - 14}" y="{car_y + 38}" width="14" height="5" fill="#94A3B8"/>')
        # Container body
        car_parts.append(
            f'<rect x="{car_x}" y="{car_y}" width="{car_w}" height="{car_h}" rx="3" fill="{col}" opacity="0.92"/>'
            f'<rect x="{car_x}" y="{car_y}" width="{car_w}" height="10" rx="2" fill="#FFFFFF" opacity="0.22"/>'
            f'<rect x="{car_x + 8}" y="{car_y + 14}" width="{car_w - 16}" height="32" rx="3" fill="#0F0A21" opacity="0.72"/>'
            f'<text x="{car_x + car_w / 2:.1f}" y="{car_y + 29}" text-anchor="middle" fill="#FFFFFF" font-family=\'{FONT_MONO}\' font-size="12" font-weight="700">{esc(lang)}</text>'
            f'<text x="{car_x + car_w / 2:.1f}" y="{car_y + 42}" text-anchor="middle" fill="{col}" font-family=\'{FONT_MONO}\' font-size="11" font-weight="700">{pct:.1f}%</text>'
        )
        # Spinning spoked wheels
        for wx in (car_x + 22, car_x + car_w - 22):
            wy = car_y + car_h + 6
            car_parts.append(
                f'<g class="act-wheel" style="transform-origin: {wx}px {wy}px;">'
                f'<circle cx="{wx}" cy="{wy}" r="7" fill="#1E1538" stroke="#CBD5E1" stroke-width="2"/>'
                f'<line x1="{wx - 5}" y1="{wy}" x2="{wx + 5}" y2="{wy}" stroke="#94A3B8" stroke-width="1.3"/>'
                f'<line x1="{wx}" y1="{wy - 5}" x2="{wx}" y2="{wy + 5}" stroke="#94A3B8" stroke-width="1.3"/>'
                f'</g>'
            )
        car_x += car_w + 14

    # Arched stone viaduct + recent push badges cleanly inside the 4 arches
    arches = []
    short_names = {
        "movie-recommendation-system": "movie-rec-system",
        "college-assistant-chatbot": "CampusQuery",
        "phishing-email-detection": "PhishGuard",
        "trust-management-portal": "trust-portal",
    }
    for i in range(4):
        ax = 38 + i * 212
        delay = f"-{(i * 0.65):.2f}s"
        arches.append(
            f'<path d="M {ax} 368 L {ax} 298 A 86 36 0 0 1 {ax + 172} 298 L {ax + 172} 368 Z" fill="#0B0718" stroke="#3E2E6E" stroke-width="2"/>'
        )
        if i < len(recent):
            r = recent[i]
            dot_c = LANG_COLORS.get(r["language"], LAVENDER)
            rname = short_names.get(r["name"], r["name"])
            if len(rname) > 20:
                rname = rname[:18] + ".."
            arches.append(
                f'<circle cx="{ax + 86}" cy="304" r="5" fill="{dot_c}" class="act-dot" style="animation-delay: {delay};"/>'
                f'<text x="{ax + 86}" y="326" text-anchor="middle" fill="{TEXT_WHITE}" font-family=\'{FONT_MONO}\' font-size="11.5" font-weight="700">{esc(rname)}</text>'
                f'<text x="{ax + 86}" y="346" text-anchor="middle" fill="{TEXT_DIM}" font-family=\'{FONT_MONO}\' font-size="10.5">{esc(r["date"])}</text>'
            )

    # Locomotive spinning wheels
    loco_wheels = []
    for wx in (68, 102, 138):
        loco_wheels.append(
            f'<g class="act-wheel" style="transform-origin: {wx}px 208px;">'
            f'<circle cx="{wx}" cy="208" r="9" fill="#1E1538" stroke="#CBD5E1" stroke-width="2.5"/>'
            f'<line x1="{wx - 6}" y1="208" x2="{wx + 6}" y2="208" stroke="#94A3B8" stroke-width="1.6"/>'
            f'<line x1="{wx}" y1="202" x2="{wx}" y2="214" stroke="#94A3B8" stroke-width="1.6"/>'
            f'</g>'
        )

    act_css = """
    .act-tw { animation: act-twk 2.6s ease-in-out infinite alternate; }
    .act-tw-s { animation: act-twk 4.2s ease-in-out infinite alternate-reverse; }
    @keyframes act-twk { from { opacity: 0.22; } to { opacity: 0.98; } }

    /* Whole express train continuously cruising right-to-left (starts centered at t=0 via -9s offset!) */
    .act-train { animation: act-roll 18s linear -9s infinite; }
    @keyframes act-roll {
      0%   { transform: translateX(920px); }
      100% { transform: translateX(-920px); }
    }

    /* Subtle engine chug vertical vibration */
    .act-chug { animation: act-bounce 0.55s ease-in-out infinite alternate; }
    @keyframes act-bounce {
      from { transform: translateY(0px); }
      to   { transform: translateY(-1.6px); }
    }

    /* Counter-clockwise spinning wheels (matches leftward motion) */
    .act-wheel { animation: act-spin 1.15s linear infinite; }
    @keyframes act-spin {
      from { transform: rotate(0deg); }
      to   { transform: rotate(-360deg); }
    }

    /* Rising drifting steam puffs from locomotive smokestack */
    .act-smk-1 { opacity: 0; transform-box: fill-box; transform-origin: center; animation: act-steam 2.4s ease-out -0.2s infinite; }
    .act-smk-2 { opacity: 0; transform-box: fill-box; transform-origin: center; animation: act-steam 2.4s ease-out -1.0s infinite; }
    .act-smk-3 { opacity: 0; transform-box: fill-box; transform-origin: center; animation: act-steam 2.4s ease-out -1.8s infinite; }
    @keyframes act-steam {
      0%   { transform: translate(0px, 0px) scale(0.7); opacity: 0; }
      18%  { opacity: 0.58; }
      100% { transform: translate(48px, -30px) scale(1.65); opacity: 0; }
    }

    /* Headlight glow pulse */
    .act-beam { animation: act-bm 2.2s ease-in-out infinite alternate; }
    @keyframes act-bm { from { opacity: 0.14; } to { opacity: 0.30; } }

    /* Pulsing active dots inside recently pushed repo arches */
    .act-dot { animation: act-dp 2.4s ease-in-out infinite alternate; }
    @keyframes act-dp { from { opacity: 0.45; } to { opacity: 1; } }

    @media (prefers-reduced-motion: reduce) {
      .act-tw, .act-tw-s, .act-train, .act-chug, .act-wheel,
      .act-smk-1, .act-smk-2, .act-smk-3, .act-beam, .act-dot {
        animation: none;
      }
      .act-train { transform: translateX(0px); }
      .act-smk-1, .act-smk-2, .act-smk-3 { opacity: 0.25; }
    }
    """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Animated GitHub Activity: {total_contrib} contributions in the last year, {public_repos} public repos, top language {esc(top_lang)} ({top_pct:.1f}%)">
  <defs>
    <linearGradient id="act-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0B0619"/>
      <stop offset="65%" stop-color="#1E1340"/>
      <stop offset="100%" stop-color="#311D61"/>
    </linearGradient>
    <linearGradient id="act-headlight" x1="1" y1="0" x2="0" y2="0">
      <stop offset="0%" stop-color="#FEF08A" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#FEF08A" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="act-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12"/></clipPath>
    <clipPath id="act-rail-clip"><rect x="0" y="96" width="{w}" height="124"/></clipPath>
  </defs>
  <style>{act_css}</style>
  <g clip-path="url(#act-clip)">
    <rect width="{w}" height="{h}" fill="url(#act-sky)"/>
    {stars_layer(w, h, 42, 616, 175)}

    {''.join(stat_svg)}

    <!-- Moving express train across rail viaduct -->
    <g clip-path="url(#act-rail-clip)">
      <g class="act-train">
        <!-- Animated rising steam puffs from smokestack -->
        <g fill="#E9D5FF" shape-rendering="crispEdges">
          <rect x="64" y="116" width="14" height="10" rx="2" class="act-smk-1"/>
          <rect x="74" y="110" width="18" height="12" rx="3" class="act-smk-2"/>
          <rect x="86" y="106" width="22" height="13" rx="3" class="act-smk-3"/>
        </g>

        <!-- Pixel Locomotive with gentle chug bounce -->
        <g class="act-chug" shape-rendering="crispEdges">
          <rect x="48" y="152" width="110" height="50" fill="#5B21B6"/>
          <rect x="108" y="132" width="48" height="22" fill="#7C3AED"/>
          <rect x="116" y="138" width="16" height="12" fill="{AMBER}"/>
          <rect x="136" y="138" width="14" height="12" fill="{CYAN}" opacity="0.8"/>
          <rect x="62" y="130" width="14" height="22" fill="#312E81"/>
          <rect x="58" y="126" width="22" height="6" fill="#C4B5FD"/>
          <!-- Headlight & warm sweeping beam -->
          <rect x="42" y="168" width="6" height="12" fill="#FEF08A"/>
          <polygon points="42,170 -26,154 -26,196 42,178" fill="url(#act-headlight)" class="act-beam"/>
          <rect x="44" y="198" width="118" height="6" fill="#C4B5FD"/>
        </g>
        {''.join(loco_wheels)}

        <!-- Language freight cars -->
        {''.join(car_parts)}
      </g>
    </g>

    <!-- Rail viaduct deck & ties -->
    <rect x="0" y="216" width="{w}" height="8" fill="#94A3B8"/>
    <rect x="0" y="224" width="{w}" height="144" fill="#211642"/>
    <rect x="0" y="224" width="{w}" height="6" fill="#4C3585"/>
    <line x1="0" y1="220" x2="{w}" y2="220" stroke="#475569" stroke-width="2" stroke-dasharray="6 14" opacity="0.55"/>
    <text x="450" y="246" text-anchor="middle" fill="{LAVENDER}" font-family='{FONT_MONO}' font-size="11" font-weight="700" letter-spacing="1.4">RECENTLY PUSHED REPOSITORIES</text>

    <!-- Viaduct arches with real repo push info -->
    {''.join(arches)}
  </g>
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="12" fill="none" stroke="{BORDER}" stroke-width="1.5"/>
</svg>
"""


def build_skyline_svg(total_contrib: int, days: list[dict]) -> str:
    w, h = 900, 462
    # Group last 52 weeks x 7 days into a true flush orthogonal 3D isometric strip
    recent_days = days[-364:] if len(days) > 364 else days
    pad = (7 - (len(recent_days) % 7)) % 7
    padded = [{"date": "", "level": 0, "count": 0}] * pad + recent_days
    weeks = [padded[i : i + 7] for i in range(0, len(padded), 7)]
    n_weeks = len(weeks)

    # True orthogonal isometric basis (matches dramatic broad purple tower strip)
    dx_w, dy_w = 13.0, 5.7   # week axis (down-right)
    dx_d, dy_d = -12.6, 5.5  # day axis (down-left)
    hx, hy = (dx_w + abs(dx_d)) * 0.5, (dy_w + dy_d) * 0.5  # exact edge-to-edge half-tile
    ox = 156.0
    oy = 88.0

    # Rich lavender-violet architectural lighting ramps per level (0..4)
    # (top_face, left_face, right_face)
    ramps = {
        0: ("#342254", "#24163D", "#1A102E"),
        1: ("#6F4AA8", "#503182", "#3B2264"),
        2: ("#9666E0", "#7145B5", "#512E8A"),
        3: ("#C79BF7", "#9968DA", "#7144B0"),
        4: ("#F3E8FF", "#D2B7FA", "#A17CE0"),
    }
    heights = {0: 6, 1: 20, 2: 36, 3: 54, 4: 74}

    def tile_poly(wi: int, di: int, bh: float, top_c: str, left_c: str, right_c: str, cls: str = "", style: str = "") -> str:
        px = ox + wi * dx_w + di * dx_d
        py = oy + wi * dy_w + di * dy_d
        tx, ty = px, py - bh

        # Diamond corners flush edge-to-edge
        p_n = f"{tx:.1f},{ty - hy:.1f}"
        p_e = f"{tx + hx:.1f},{ty:.1f}"
        p_s = f"{tx:.1f},{ty + hy:.1f}"
        p_w = f"{tx - hx:.1f},{ty:.1f}"

        b_e = f"{px + hx:.1f},{py:.1f}"
        b_s = f"{px:.1f},{py + hy:.1f}"
        b_w = f"{px - hx:.1f},{py:.1f}"

        attr = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
        return (
            f'<g{attr}>'
            f'<polygon points="{p_w} {p_s} {b_s} {b_w}" fill="{left_c}"/>'
            f'<polygon points="{p_s} {p_e} {b_e} {b_s}" fill="{right_c}"/>'
            f'<polygon points="{p_n} {p_e} {p_s} {p_w}" fill="{top_c}"/>'
            f'</g>'
        )

    blocks = []
    # Solid dark isometric foundation plinth beneath the 52x7 slab
    pl_n = f"{ox:.1f},{oy - hy + 2:.1f}"
    pl_e = f"{ox + (n_weeks - 1) * dx_w + hx:.1f},{oy + (n_weeks - 1) * dy_w + 2:.1f}"
    pl_s = f"{ox + (n_weeks - 1) * dx_w + 6 * dx_d:.1f},{oy + (n_weeks - 1) * dy_w + 6 * dy_d + hy + 2:.1f}"
    pl_w = f"{ox + 6 * dx_d - hx:.1f},{oy + 6 * dy_d + 2:.1f}"
    pl_e2 = f"{ox + (n_weeks - 1) * dx_w + hx:.1f},{oy + (n_weeks - 1) * dy_w + 18:.1f}"
    pl_s2 = f"{ox + (n_weeks - 1) * dx_w + 6 * dx_d:.1f},{oy + (n_weeks - 1) * dy_w + 6 * dy_d + hy + 18:.1f}"
    pl_w2 = f"{ox + 6 * dx_d - hx:.1f},{oy + 6 * dy_d + 18:.1f}"
    blocks.append(
        f'<polygon points="{pl_w} {pl_s} {pl_s2} {pl_w2}" fill="#1E1336"/>'
        f'<polygon points="{pl_s} {pl_e} {pl_e2} {pl_s2}" fill="#140C24"/>'
        f'<polygon points="{pl_n} {pl_e} {pl_s} {pl_w}" fill="#21143B"/>'
    )

    # Painter's algorithm: back-to-front (increasing wi, then increasing di)
    for wi in range(n_weeks):
        wk = weeks[wi]
        for di in range(len(wk)):
            lvl = max(0, min(4, int(wk[di].get("level", 0))))
            bh = heights[lvl]
            top_c, left_c, right_c = ramps[lvl]
            if lvl == 0:
                blocks.append(tile_poly(wi, di, bh, top_c, left_c, right_c))
            else:
                delay = f"-{((wi * 0.14 + di * 0.08) % 4.4):.2f}s"
                cls = "sk-peak" if lvl == 4 else "sk-bar"
                blocks.append(tile_poly(wi, di, bh, top_c, left_c, right_c, cls=cls, style=f"animation-delay: {delay};"))

    sk_css = """
    /* Gentle whole-slab isometric levitation */
    .sk-slab { animation: sk-float 5.2s ease-in-out infinite alternate; }
    @keyframes sk-float {
      from { transform: translateY(-4px); }
      to   { transform: translateY(4px); }
    }

    /* Cascading kinetic ripple wave gliding down the active towers */
    .sk-bar { animation: sk-wave 3.4s ease-in-out infinite alternate; }
    @keyframes sk-wave {
      0%, 100% { transform: translateY(0px); }
      50%      { transform: translateY(-4.5px); }
    }

    /* Taller kinetic wave + subtle luminosity pulse on peak level-4 towers */
    .sk-peak { animation: sk-pk 3.0s ease-in-out infinite alternate; }
    @keyframes sk-pk {
      0%   { transform: translateY(0px); filter: brightness(0.95); }
      100% { transform: translateY(-7.5px); filter: brightness(1.14); }
    }

    /* Subtle drifting space dust sparkles behind the slab */
    .sk-tw { animation: sk-twk 3.0s ease-in-out infinite alternate; }
    @keyframes sk-twk { from { opacity: 0.15; } to { opacity: 0.72; } }

    @media (prefers-reduced-motion: reduce) {
      .sk-slab, .sk-bar, .sk-peak, .sk-tw { animation: none; }
    }
    """

    # Subtle minimal star dust on dark GitHub backdrop
    rng = random.Random(828)
    dust = []
    for i in range(28):
        sx = rng.randint(24, w - 24)
        sy = rng.randint(20, h - 50)
        sz = rng.choice([1.5, 2])
        cls = ' class="sk-tw"' if i % 2 == 0 else ""
        dust.append(f'<rect x="{sx}" y="{sy}" width="{sz}" height="{sz}" fill="#C4B5FD" opacity="0.3"{cls}/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Animated 3D Isometric Contribution Skyline: {total_contrib} real contributions over the last 52 weeks">
  <defs>
    <radialGradient id="sk-glow" cx="56%" cy="56%" r="50%">
      <stop offset="0%" stop-color="#7C3AED" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#0D1117" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <style>{sk_css}</style>
  <rect width="{w}" height="{h}" fill="#0D1117"/>
  <rect width="{w}" height="{h}" fill="url(#sk-glow)"/>
  {''.join(dust)}

  <!-- Title chip -->
  <text x="28" y="38" fill="{TEXT_WHITE}" font-family='{FONT_SANS}' font-size="16" font-weight="800">Contribution Skyline</text>
  <text x="28" y="57" fill="{TEXT_DIM}" font-family='{FONT_MONO}' font-size="11">52-week isometric graph &#183; {total_contrib} real contributions</text>

  <!-- Floating 3D isometric contribution tower slab -->
  <g class="sk-slab">
    {''.join(blocks)}
  </g>

  <text x="450" y="440" text-anchor="middle" fill="#E6EDF3" font-family='{FONT_SANS}' font-size="13.5" font-weight="600" opacity="0.9">Every tower is one day of contributions.</text>
</svg>
"""


def atomic_write_svg(target_path: str, content: str) -> None:
    ET.fromstring(content)
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_svg_", suffix=".svg", dir=os.path.dirname(target_path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, target_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate activity train & contribution skyline SVGs.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "sriramprasath1209"))
    parser.add_argument("--from-cache", default=None)
    args = parser.parse_args()

    try:
        if args.from_cache:
            lang_totals, recent, public_repos, total_contrib, days = load_cached_data(args.from_cache, args.username)
        else:
            token = os.environ.get("GITHUB_TOKEN") or None
            lang_totals, recent, public_repos, total_contrib, days = load_live_data(args.username, token)

        if not lang_totals:
            raise ValueError("Empty language data")

        lang_summary = summarize_languages(lang_totals)

        outputs = {
            "activity.svg": build_activity_train_svg(lang_summary, recent, public_repos, total_contrib, days),
            "skyline.svg": build_skyline_svg(total_contrib, days),
        }
        for svg in outputs.values():
            ET.fromstring(svg)

        for fname, svg in outputs.items():
            path = os.path.join(OUT_DIR, fname)
            atomic_write_svg(path, svg)
            print("Wrote", path)
        return 0
    except Exception as exc:
        print(f"ERROR: failed to update activity SVGs (keeping existing files): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
