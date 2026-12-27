#!/usr/bin/env python3
"""Generate light & dark language-breakdown and recent-activity SVGs.

Uses only the Python standard library and the built-in GITHUB_TOKEN (optional
for local runs). Keeps existing SVGs untouched if any API call fails.
"""

import argparse
import html
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT_DIR, "assets")
FONT = 'system-ui, -apple-system, "Segoe UI", Arial, sans-serif'

THEMES = {
    "light": {
        "bg": "#F7F8FA",
        "ink": "#14213D",
        "muted": "#4A5878",
        "subtle": "#D6DCE6",
        "station_fill": "#FFFFFF",
        "langs": {
            "Python": "#E9A100",
            "TypeScript": "#0F9D8A",
            "JavaScript": "#E4572E",
            "CSS": "#4A5878",
            "HTML": "#7E8BA3",
            "Other": "#C3CCD9",
        },
    },
    "dark": {
        "bg": "#0D1117",
        "ink": "#E6EDF3",
        "muted": "#9AA5B4",
        "subtle": "#30363D",
        "station_fill": "#0D1117",
        "langs": {
            "Python": "#E9A100",
            "TypeScript": "#0F9D8A",
            "JavaScript": "#E4572E",
            "CSS": "#8B949E",
            "HTML": "#58A6FF",
            "Other": "#3B434E",
        },
    },
}

KNOWN_ORDER = ["Python", "TypeScript", "JavaScript", "CSS", "HTML"]


def gh_get(url: str, token: str | None) -> object:
    headers = {
        "User-Agent": "sriramprasath1209-profile-activity/1.0",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_live_data(username: str, token: str | None) -> tuple[dict[str, int], list[dict[str, str]]]:
    repos = gh_get(
        f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed",
        token,
    )
    if not isinstance(repos, list):
        raise ValueError("Unexpected repos response from GitHub API")

    lang_totals: dict[str, int] = {}
    recent: list[dict[str, str]] = []

    for repo in repos:
        if repo.get("fork") or repo.get("private"):
            continue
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
        date_str = pushed_at[:10] if len(pushed_at) >= 10 else ""
        primary_lang = repo.get("language") or "Other"
        recent.append(
            {
                "name": name,
                "date": date_str,
                "language": primary_lang,
            }
        )

    recent.sort(key=lambda r: r["date"], reverse=True)
    return lang_totals, recent[:6]


def load_cached_data(cache_dir: str, username: str) -> tuple[dict[str, int], list[dict[str, str]]]:
    with open(os.path.join(cache_dir, "repo_details.json"), "r", encoding="utf-8") as f:
        details = json.load(f)

    lang_totals: dict[str, int] = {}
    recent: list[dict[str, str]] = []

    for name, info in details.items():
        if info.get("repo_status") != 200 or info.get("fork") or info.get("private"):
            continue
        if name.lower() == username.lower():
            continue
        for lang, nbytes in (info.get("languages") or {}).items():
            lang_totals[lang] = lang_totals.get(lang, 0) + int(nbytes)
        pushed_at = info.get("pushed_at") or ""
        date_str = pushed_at[:10] if len(pushed_at) >= 10 else ""
        recent.append(
            {
                "name": name,
                "date": date_str,
                "language": info.get("language") or "Other",
            }
        )

    recent.sort(key=lambda r: r["date"], reverse=True)
    return lang_totals, recent[:6]


def summarize_languages(lang_totals: dict[str, int]) -> list[tuple[str, float]]:
    total = sum(lang_totals.values())
    if total <= 0:
        return [("Other", 100.0)]

    items: list[tuple[str, float]] = []
    other_bytes = 0
    for lang, nbytes in lang_totals.items():
        if lang in KNOWN_ORDER:
            items.append((lang, (nbytes / total) * 100.0))
        else:
            other_bytes += nbytes

    items.sort(key=lambda x: -x[1])
    if other_bytes > 0:
        items.append(("Other", (other_bytes / total) * 100.0))
    return items


def build_activity_svg(
    theme_name: str,
    lang_summary: list[tuple[str, float]],
    recent: list[dict[str, str]],
) -> str:
    t = THEMES[theme_name]
    w = 540
    row_h = 44
    list_top = 282
    list_end = list_top + max(len(recent) - 1, 0) * row_h
    h = list_end + 52 if recent else 292

    # Segmented transit line strip for language byte share (flat, crisp, no gradients)
    bar_x = 32
    bar_y = 82
    bar_w = 476
    bar_h = 16
    segments = []
    cursor = float(bar_x)
    for i, (lang, pct) in enumerate(lang_summary):
        seg_w = (bar_w - (cursor - bar_x)) if i == len(lang_summary) - 1 else max(2.0, bar_w * pct / 100.0)
        color = t["langs"].get(lang, t["langs"]["Other"])
        segments.append(
            f'<rect x="{cursor:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{color}"/>'
        )
        cursor += seg_w

    # 2-column spacious legend (zero crowding at desktop or 360px mobile)
    legend_parts = []
    col_x = [32, 286]
    col_w = 222
    for idx, (lang, pct) in enumerate(lang_summary[:6]):
        cx = col_x[idx % 2]
        cy = 128 + (idx // 2) * 32
        color = t["langs"].get(lang, t["langs"]["Other"])
        safe_lang = html.escape(lang)
        legend_parts.append(
            f'<circle cx="{cx + 6}" cy="{cy - 5}" r="6" fill="{color}"/>'
            f'<text x="{cx + 22}" y="{cy}" fill="{t["ink"]}" font-family=\'{FONT}\' font-size="15.5" font-weight="600">{safe_lang}</text>'
            f'<text x="{cx + col_w}" y="{cy}" text-anchor="end" fill="{t["muted"]}" font-family=\'{FONT}\' font-size="15.5" font-weight="500">{pct:.1f}%</text>'
        )

    latest_date = recent[0]["date"] if recent else "n/a"

    # Recent activity vertical mini-line
    activity_parts = []
    if recent:
        activity_parts.append(
            f'<line x1="48" y1="{list_top}" x2="48" y2="{list_end}" stroke="{t["subtle"]}" stroke-width="5" stroke-linecap="round"/>'
        )
    for i, item in enumerate(recent):
        ry = list_top + i * row_h
        dot_color = t["langs"].get(item["language"], t["langs"]["Other"])
        safe_name = html.escape(item["name"])
        safe_date = html.escape(item["date"])
        activity_parts.append(
            f'<circle cx="48" cy="{ry}" r="7.5" fill="{t["station_fill"]}" stroke="{dot_color}" stroke-width="3.5"/>'
            f'<text x="72" y="{ry + 5}" fill="{t["ink"]}" font-family=\'{FONT}\' font-size="16" font-weight="600">{safe_name}</text>'
            f'<text x="508" y="{ry + 5}" text-anchor="end" fill="{t["muted"]}" font-family=\'{FONT}\' font-size="15" font-weight="500">{safe_date}</text>'
        )

    lang_desc = ", ".join(f"{l} {p:.1f}%" for l, p in lang_summary)
    act_desc = ", ".join(f"{r['name']} ({r['date']})" for r in recent)
    clip_id = f"bar-clip-{theme_name}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="act-title-{theme_name} act-desc-{theme_name}">
  <title id="act-title-{theme_name}">Language Breakdown and Recent Activity</title>
  <desc id="act-desc-{theme_name}">Repository language breakdown by byte share: {html.escape(lang_desc)}. Recently pushed repositories: {html.escape(act_desc)}.</desc>
  <defs>
    <clipPath id="{clip_id}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="8"/>
    </clipPath>
  </defs>

  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="12" fill="{t['bg']}" stroke="{t['subtle']}" stroke-width="1.5"/>

  <!-- Section 1: Languages -->
  <text x="32" y="44" fill="{t['ink']}" font-family='{FONT}' font-size="21" font-weight="800" letter-spacing="-0.3">Languages</text>
  <text x="508" y="44" text-anchor="end" fill="{t['muted']}" font-family='{FONT}' font-size="14.5" font-weight="500">By repo byte share</text>

  <g clip-path="url(#{clip_id})">
    {''.join(segments)}
  </g>

  {''.join(legend_parts)}

  <line x1="32" y1="218" x2="508" y2="218" stroke="{t['subtle']}" stroke-width="1.5"/>

  <!-- Section 2: Recent pushes -->
  <text x="32" y="252" fill="{t['ink']}" font-family='{FONT}' font-size="20" font-weight="800" letter-spacing="-0.2">Recent Pushes</text>
  <text x="508" y="252" text-anchor="end" fill="{t['muted']}" font-family='{FONT}' font-size="14.5" font-weight="500">Latest: {html.escape(latest_date)}</text>

  {''.join(activity_parts)}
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
    parser = argparse.ArgumentParser(description="Generate activity & language SVGs.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "sriramprasath1209"))
    parser.add_argument("--from-cache", default=None, help="Read cached gh_data directory instead of calling GitHub API")
    args = parser.parse_args()

    try:
        if args.from_cache:
            lang_totals, recent = load_cached_data(args.from_cache, args.username)
        else:
            token = os.environ.get("GITHUB_TOKEN") or None
            lang_totals, recent = load_live_data(args.username, token)

        if not lang_totals or not recent:
            raise ValueError("Empty language or repository activity data")

        lang_summary = summarize_languages(lang_totals)

        # Build and XML-validate both in memory before writing either file
        outputs = {}
        for theme in ("light", "dark"):
            svg = build_activity_svg(theme, lang_summary, recent)
            ET.fromstring(svg)
            outputs[theme] = svg

        for theme, svg in outputs.items():
            path = os.path.join(OUT_DIR, f"activity-{theme}.svg")
            atomic_write_svg(path, svg)
            print("Wrote", path)
        return 0
    except Exception as exc:
        print(f"ERROR: failed to update activity SVGs (keeping existing files): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
