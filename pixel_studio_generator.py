#!/usr/bin/env python3
"""
Pixel Studio Generator for KodeWithKeshav's GitHub Profile README.

Fetches live public data from:
  - Open-Meteo API (real-time weather & local time in Coimbatore, India)
  - GitHub API (profile, repositories, languages, latest commits, PRs, and contribution graph)

Generates light & dark animated pixel-art SVGs into assets/pixel-studio/:
  - pixel-room-dark.svg / pixel-room-light.svg
  - studio-about-dark.svg / studio-about-light.svg
  - pixel-hud-dark.svg / pixel-hud-light.svg
  - studio-log-dark.svg / studio-log-light.svg

Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

# --- CONFIGURATION ---
USERNAME = os.environ.get("GITHUB_USERNAME", "KodeWithKeshav")
CITY_NAME = "Coimbatore"
CITY_DISPLAY = "Coimbatore, IN"
LATITUDE = 11.0168
LONGITUDE = 76.9558
TIMEZONE = "Asia/Kolkata"

OUT_DIR = Path(__file__).resolve().parent / "assets" / "pixel-studio"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

# Official GitHub language colors for the bookshelf books
LANG_COLORS: dict[str, str] = {
    "Python": "#3572A5",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "Dart": "#00B4AB",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "C++": "#F34B7D",
    "C": "#8A94A6",
    "C#": "#178600",
    "Java": "#B07219",
    "Solidity": "#AA6746",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89E051",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "Kotlin": "#A97BFF",
    "Swift": "#F05138",
    "Vue": "#41B883",
    "SCSS": "#C6538C",
    "PHP": "#4F5D95",
    "Ruby": "#701516",
}

WMO_WEATHER: dict[int, tuple[str, str]] = {
    0: ("Clear", "clear"),
    1: ("Mainly Clear", "partly"),
    2: ("Partly Cloudy", "partly"),
    3: ("Overcast", "cloudy"),
    45: ("Foggy", "fog"),
    48: ("Rime Fog", "fog"),
    51: ("Light Drizzle", "rain"),
    53: ("Drizzle", "rain"),
    55: ("Dense Drizzle", "rain"),
    56: ("Freezing Drizzle", "rain"),
    57: ("Freezing Drizzle", "rain"),
    61: ("Light Rain", "rain"),
    63: ("Rain", "rain"),
    65: ("Heavy Rain", "rain"),
    66: ("Freezing Rain", "rain"),
    67: ("Heavy Rain", "rain"),
    71: ("Light Snow", "snow"),
    73: ("Snow", "snow"),
    75: ("Heavy Snow", "snow"),
    77: ("Snow Grains", "snow"),
    80: ("Rain Showers", "rain"),
    81: ("Showers", "rain"),
    82: ("Heavy Showers", "rain"),
    85: ("Snow Showers", "snow"),
    86: ("Heavy Snow", "snow"),
    95: ("Thunderstorm", "storm"),
    96: ("Thunderstorm", "storm"),
    99: ("Thunderstorm", "storm"),
}


# --- HTTP HELPERS ---
def http_json(
    url: str,
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
    timeout: int = 12,
) -> Any:
    req_headers = {
        "User-Agent": f"{USERNAME}-pixel-studio/1.0",
        "Accept": "application/json",
    }
    if headers:
        req_headers.update(headers)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def gh_headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


# --- DATA FETCHERS ---
def fetch_weather() -> dict[str, Any]:
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={LATITUDE}&longitude={LONGITUDE}"
        f"&current=temperature_2m,weather_code,is_day"
        f"&timezone={urllib.parse.quote(TIMEZONE)}"
    )
    try:
        data = http_json(url)
        cur = data.get("current", {})
        code = int(cur.get("weather_code", 1))
        label, kind = WMO_WEATHER.get(code, ("Partly Cloudy", "partly"))
        temp = round(float(cur.get("temperature_2m", 28.0)))
        is_day = bool(cur.get("is_day", 1))
        local_time = str(cur.get("time", ""))
        hour = 12
        if "T" in local_time:
            try:
                hour = int(local_time.split("T")[1].split(":")[0])
            except ValueError:
                pass
        return {
            "city": CITY_NAME,
            "temp_c": temp,
            "code": code,
            "label": label,
            "kind": kind,
            "is_day": is_day,
            "hour": hour,
            "local_time": local_time,
        }
    except Exception as exc:
        print(f"[warn] weather fetch failed: {exc}")
        return {
            "city": CITY_NAME,
            "temp_c": 29,
            "code": 1,
            "label": "Mainly Clear",
            "kind": "partly",
            "is_day": True,
            "hour": 14,
            "local_time": "",
        }


def fetch_github_profile() -> dict[str, Any]:
    fallback = {
        "login": USERNAME,
        "name": "Keshav S",
        "bio": "BTech CSE | Architect of Code & Curator of Intelligence | I build quietly, but the impact echoes loudly.",
        "location": CITY_NAME,
        "company": "Amrita Vishwa Vidyapeetham",
        "followers": 9,
        "public_repos": 36,
    }
    try:
        data = http_json(f"https://api.github.com/users/{USERNAME}", headers=gh_headers())
        raw_bio = (data.get("bio") or fallback["bio"]).strip()
        # Strip leading emoji characters that don't render cleanly in monospace/pixel fonts
        clean_bio = "".join(ch for ch in raw_bio if ord(ch) < 0x1F000 and ch != "\ufe0f").strip()
        return {
            "login": data.get("login") or USERNAME,
            "name": data.get("name") or fallback["name"],
            "bio": clean_bio or fallback["bio"],
            "location": (data.get("location") or fallback["location"]).strip(),
            "company": (data.get("company") or fallback["company"]).strip().lstrip("@"),
            "followers": int(data.get("followers", fallback["followers"])),
            "public_repos": int(data.get("public_repos", fallback["public_repos"])),
        }
    except Exception as exc:
        print(f"[warn] profile fetch failed: {exc}")
        return fallback


def fetch_repos() -> list[dict[str, Any]]:
    try:
        repos = http_json(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=pushed",
            headers=gh_headers(),
        )
        return [r for r in repos if isinstance(r, dict) and not r.get("fork")]
    except Exception as exc:
        print(f"[warn] repos fetch failed: {exc}")
        return []


def compute_languages(repos: list[dict[str, Any]]) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for r in repos:
        lang = r.get("language")
        if lang:
            counts[lang] = counts.get(lang, 0) + 1
    if not counts:
        return [
            ("Python", 9),
            ("JavaScript", 8),
            ("HTML", 5),
            ("Dart", 3),
            ("TypeScript", 3),
            ("C++", 2),
            ("C", 1),
            ("C#", 1),
            ("Solidity", 1),
        ]
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def fetch_latest_commits(repos: list[dict[str, Any]]) -> list[dict[str, str]]:
    commits: list[dict[str, str]] = []
    # Prioritize non-profile repos first so the monitor showcases real project commits
    candidates = [r for r in repos if r.get("name", "").lower() != USERNAME.lower()]
    candidates.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)

    for repo in candidates[:5]:
        repo_name = repo.get("name", "")
        if not repo_name:
            continue
        encoded_repo = urllib.parse.quote(repo_name, safe="")
        try:
            items = http_json(
                f"https://api.github.com/repos/{USERNAME}/{encoded_repo}/commits?per_page=4",
                headers=gh_headers(),
            )
            for item in items:
                if not isinstance(item, dict):
                    continue
                sha = str(item.get("sha", ""))[:7]
                commit_obj = item.get("commit", {})
                msg = str(commit_obj.get("message", "")).splitlines()[0].strip()
                date = str(commit_obj.get("author", {}).get("date") or "")
                if msg:
                    commits.append(
                        {
                            "sha": sha,
                            "repo": repo_name,
                            "message": msg,
                            "date": date,
                        }
                    )
        except Exception as exc:
            print(f"[warn] commits fetch failed for {repo_name}: {exc}")

    commits.sort(key=lambda c: c.get("date", ""), reverse=True)
    if not commits:
        commits = [
            {"sha": "a1b2c3d", "repo": "CityZen.", "message": "Refine system architecture docs", "date": ""},
            {"sha": "e4f5a6b", "repo": "Joulet", "message": "Add PV inverter model simulation", "date": ""},
            {"sha": "c7d8e9f", "repo": "FloorSpace", "message": "Improve spatial layout engine", "date": ""},
            {"sha": "1a2b3c4", "repo": "Indoor_Navigation", "message": "Optimize indoor path routing", "date": ""},
        ]
    return commits[:10]


def fetch_pr_count() -> int:
    try:
        q = urllib.parse.quote(f"author:{USERNAME} type:pr")
        data = http_json(f"https://api.github.com/search/issues?q={q}&per_page=1", headers=gh_headers())
        return int(data.get("total_count", 0))
    except Exception as exc:
        print(f"[warn] PR count fetch failed: {exc}")
        return 0


def fetch_contributions() -> dict[str, Any]:
    # 1. Try official GitHub GraphQL API if GITHUB_TOKEN is available
    if GITHUB_TOKEN:
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              totalCommitContributions
              totalPullRequestContributions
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
        try:
            res = http_json(
                "https://api.github.com/graphql",
                headers=gh_headers(),
                body={"query": query, "variables": {"login": USERNAME}},
            )
            coll = res["data"]["user"]["contributionsCollection"]
            cal = coll["contributionCalendar"]
            days: list[dict[str, Any]] = []
            for week in cal["weeks"]:
                for d in week["contributionDays"]:
                    days.append(
                        {
                            "date": d["date"],
                            "count": int(d["contributionCount"]),
                            "level": level_map.get(d["contributionLevel"], 0),
                        }
                    )
            return {
                "total_year": int(cal["totalContributions"]),
                "commits_year": int(coll["totalCommitContributions"]),
                "prs_year": int(coll["totalPullRequestContributions"]),
                "days": days,
            }
        except Exception as exc:
            print(f"[warn] GraphQL contributions failed, falling back: {exc}")

    # 2. Public fallback: github-contributions-api.jogruber.de
    try:
        data = http_json(f"https://github-contributions-api.jogruber.de/v4/{USERNAME}?y=last")
        days = [
            {
                "date": str(d.get("date", "")),
                "count": int(d.get("count", 0)),
                "level": int(d.get("level", 0)),
            }
            for d in data.get("contributions", [])
        ]
        total = int(data.get("total", {}).get("lastYear", sum(d["count"] for d in days)))
        return {
            "total_year": total,
            "commits_year": total,
            "prs_year": None,
            "days": days,
        }
    except Exception as exc:
        print(f"[warn] contributions fallback failed: {exc}")
        return {"total_year": 0, "commits_year": 0, "prs_year": 0, "days": []}


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int, int]:
    if not days:
        return 0, 0, 0
    sorted_days = sorted(days, key=lambda d: d["date"])
    active_days = sum(1 for d in sorted_days if d["count"] > 0)

    best = 0
    run = 0
    for d in sorted_days:
        if d["count"] > 0:
            run += 1
            if run > best:
                best = run
        else:
            run = 0

    # Current streak: allow today to have 0 commits if yesterday was active
    current = 0
    idx = len(sorted_days) - 1
    if idx >= 0 and sorted_days[idx]["count"] == 0:
        idx -= 1
    while idx >= 0 and sorted_days[idx]["count"] > 0:
        current += 1
        idx -= 1

    return current, best, active_days


# --- COLOR UTILITIES ---
def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def shade_hex(h: str, factor: float) -> str:
    r, g, b = hex_to_rgb(h)
    r = max(0, min(255, int(r * factor)))
    g = max(0, min(255, int(g * factor)))
    b = max(0, min(255, int(b * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def truncate(s: str, max_len: int) -> str:
    if len(s) <= max_len:
        return s
    return s[: max_len - 1].rstrip() + "…"


# --- SVG PALETTES ---
THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "card_bg": "#0d1117",
        "card_panel": "#161b22",
        "card_border": "#30363d",
        "card_border_hi": "#484f58",
        "text_primary": "#f0f6fc",
        "text_secondary": "#9198a1",
        "text_muted": "#6e7681",
        "accent_cyan": "#58a6ff",
        "accent_green": "#3fb950",
        "accent_amber": "#f0b429",
        "accent_purple": "#bc8cff",
        "accent_coral": "#f78166",
        "heat": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
        "heat_border": "#21262d",
        # Pixel room palette
        "wall": "#1b2131",
        "wall_stripe": "#22293d",
        "wall_shadow": "#141926",
        "baseboard": "#533827",
        "floor": "#342720",
        "floor_line": "#2a1f19",
        "floor_hi": "#3f3027",
        "window_frame": "#10141e",
        "window_trim": "#2b3347",
        "window_sill": "#6a4a33",
        "desk_top": "#784e32",
        "desk_edge": "#5d3b25",
        "desk_body": "#482d1c",
        "desk_dark": "#331f13",
        "shelf_wood": "#6b472e",
        "shelf_dark": "#4a301e",
        "shelf_bracket": "#2d3648",
        "monitor_bezel": "#181d29",
        "monitor_frame": "#2b3347",
        "monitor_stand": "#3d465c",
        "rug_main": "#382b57",
        "rug_border": "#574385",
        "rug_accent": "#8b6fc4",
        "lamp_glow_op": "0.14",
        "screen_glow_op": "0.12",
        "badge_bg": "#111622",
        "badge_border": "#303a52",
    },
    "light": {
        "card_bg": "#ffffff",
        "card_panel": "#f6f8fa",
        "card_border": "#d0d7de",
        "card_border_hi": "#afb8c1",
        "text_primary": "#1f2328",
        "text_secondary": "#59636e",
        "text_muted": "#768390",
        "accent_cyan": "#0969da",
        "accent_green": "#1a7f37",
        "accent_amber": "#bf8700",
        "accent_purple": "#8250df",
        "accent_coral": "#cf4a2a",
        "heat": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "heat_border": "#d8dee4",
        # Pixel room palette (warm sunlit studio)
        "wall": "#efe7da",
        "wall_stripe": "#e5dac9",
        "wall_shadow": "#d8cbb6",
        "baseboard": "#b0845c",
        "floor": "#d4b592",
        "floor_line": "#c09e79",
        "floor_hi": "#e0c4a4",
        "window_frame": "#4c392a",
        "window_trim": "#6c533e",
        "window_sill": "#9c6d45",
        "desk_top": "#a87144",
        "desk_edge": "#8b5a33",
        "desk_body": "#734828",
        "desk_dark": "#56351c",
        "shelf_wood": "#9c6940",
        "shelf_dark": "#764c2b",
        "shelf_bracket": "#59483b",
        "monitor_bezel": "#2b3240",
        "monitor_frame": "#424c60",
        "monitor_stand": "#687387",
        "rug_main": "#bf6c56",
        "rug_border": "#dc9a82",
        "rug_accent": "#f3d5c3",
        "lamp_glow_op": "0.08",
        "screen_glow_op": "0.05",
        "badge_bg": "#faf6ef",
        "badge_border": "#cbb9a1",
    },
}


# --- 1. PIXEL ROOM SVG (880x448) ---
def render_weather_window(weather: dict[str, Any], clip_id: str) -> str:
    kind = weather["kind"]
    is_day = weather["is_day"]
    hour = weather["hour"]
    is_golden = is_day and (hour in (6, 7, 17, 18))

    # Sky 4-band pixel gradient inside window glass (x=11..59, y=13..51)
    if not is_day:
        if kind in ("rain", "storm", "cloudy", "fog"):
            bands = ["#0c1220", "#131c30", "#1a263e", "#22314d"]
        else:
            bands = ["#0a0f24", "#121b3d", "#1b2856", "#27386e"]
    elif kind in ("rain", "storm"):
        bands = ["#435368", "#55687f", "#687c94", "#7f93aa"]
    elif kind in ("cloudy", "fog"):
        bands = ["#798fa6", "#8ea3b8", "#a4b7ca", "#bcccdb"]
    elif is_golden:
        bands = ["#4f4078", "#a35674", "#e37e5b", "#f4be64"]
    else:
        bands = ["#3b93e8", "#60b0f4", "#89cbfa", "#bae2fd"]

    parts: list[str] = [f'<g clip-path="url(#{clip_id})">']
    # 4 sky bands covering y=13..51 (height 38)
    band_ys = [(13, 10), (23, 10), (33, 9), (42, 9)]
    for (by, bh), col in zip(band_ys, bands):
        parts.append(f'<rect x="11" y="{by}" width="48" height="{bh}" fill="{col}"/>')

    # Celestial bodies (Sun or Moon + Stars)
    if not is_day:
        # Twinkling stars
        if kind not in ("storm", "rain"):
            stars = [
                (15, 16, "0s"), (24, 19, "-0.8s"), (38, 15, "-1.5s"),
                (51, 18, "-0.4s"), (45, 25, "-1.9s"), (19, 27, "-1.1s"),
                (30, 23, "-2.1s"), (54, 28, "-0.6s"),
            ]
            for sx, sy, delay in stars:
                parts.append(
                    f'<rect class="tw" style="animation-delay:{delay}" '
                    f'x="{sx}" y="{sy}" width="1" height="1" fill="#fef9c3"/>'
                )
        # Pixel crescent moon (top right of window)
        if kind != "storm":
            parts.append('<rect x="46" y="16" width="5" height="5" fill="#fef3c7"/>')
            parts.append('<rect x="47" y="15" width="3" height="7" fill="#fef3c7"/>')
            parts.append('<rect x="45" y="17" width="7" height="3" fill="#fef3c7"/>')
            # Carve crescent shadow
            parts.append(f'<rect x="48" y="16" width="3" height="4" fill="{bands[0]}"/>')
            parts.append(f'<rect x="49" y="15" width="3" height="3" fill="{bands[0]}"/>')
    elif kind in ("clear", "partly"):
        # Glowing pixel sun
        sun_y = 26 if is_golden else 16
        parts.append(f'<rect x="44" y="{sun_y - 1}" width="8" height="8" fill="#fef08a" opacity="0.35"/>')
        parts.append(f'<rect x="45" y="{sun_y}" width="6" height="6" fill="#fde047"/>')
        parts.append(f'<rect x="46" y="{sun_y + 1}" width="4" height="4" fill="#fef9c3"/>')

    # Drifting clouds
    cloud_color = "#cfd8e3" if kind in ("rain", "storm") else ("#94a3b8" if not is_day else "#ffffff")
    cloud_shade = "#9fb0c4" if kind in ("rain", "storm") else ("#64748b" if not is_day else "#dceaf7")
    cloud_specs = []
    if kind == "clear":
        cloud_specs = [(22, 24, "-4s")]
    elif kind == "partly":
        cloud_specs = [(19, 20, "0s"), (28, 30, "-11s")]
    else:
        cloud_specs = [(17, 18, "0s"), (24, 27, "-7s"), (31, 35, "-15s")]

    for cy, dur, delay in cloud_specs:
        parts.append(
            f'<g class="cloud" style="animation-duration:{dur}s;animation-delay:{delay}">'
            f'<rect x="11" y="{cy + 2}" width="14" height="3" fill="{cloud_shade}"/>'
            f'<rect x="12" y="{cy + 1}" width="12" height="3" fill="{cloud_color}"/>'
            f'<rect x="14" y="{cy - 1}" width="6" height="2" fill="{cloud_color}"/>'
            f'<rect x="19" y="{cy}" width="3" height="2" fill="{cloud_color}"/>'
            f"</g>"
        )

    # Distant Coimbatore Western Ghats hills & cozy skyline silhouette at window bottom
    hill_back = "#25314a" if not is_day else ("#58738f" if kind in ("rain", "storm") else "#6c91b8")
    hill_front = "#182133" if not is_day else ("#3d5066" if kind in ("rain", "storm") else "#4b6b8a")
    parts.append(
        f'<rect x="11" y="45" width="16" height="6" fill="{hill_back}"/>'
        f'<rect x="14" y="43" width="10" height="2" fill="{hill_back}"/>'
        f'<rect x="33" y="44" width="26" height="7" fill="{hill_back}"/>'
        f'<rect x="39" y="42" width="14" height="2" fill="{hill_back}"/>'
        # Foreground rooftops / trees
        f'<rect x="11" y="48" width="48" height="3" fill="{hill_front}"/>'
        f'<rect x="15" y="45" width="5" height="3" fill="{hill_front}"/>'
        f'<rect x="23" y="46" width="4" height="2" fill="{hill_front}"/>'
        f'<rect x="44" y="45" width="6" height="3" fill="{hill_front}"/>'
        f'<rect x="52" y="46" width="5" height="2" fill="{hill_front}"/>'
    )
    # Warm lit windows in distant buildings at night
    if not is_day:
        parts.append(
            '<rect x="16" y="46" width="1" height="1" fill="#fbbf24"/>'
            '<rect x="18" y="46" width="1" height="1" fill="#fbbf24"/>'
            '<rect x="45" y="46" width="1" height="1" fill="#fde047"/>'
            '<rect x="48" y="46" width="1" height="1" fill="#fbbf24"/>'
            '<rect x="54" y="47" width="1" height="1" fill="#fde047"/>'
        )

    # Rain / Storm / Snow / Fog animations
    if kind in ("rain", "storm"):
        drops = [
            (14, 10, "0s"), (20, 4, "-0.3s"), (26, 12, "-0.7s"),
            (32, 6, "-0.2s"), (39, 11, "-0.5s"), (45, 5, "-0.9s"),
            (52, 9, "-0.4s"), (17, 2, "-0.8s"), (42, 3, "-0.1s"),
        ]
        for rx, ry, delay in drops:
            parts.append(
                f'<g class="rain" style="animation-delay:{delay}">'
                f'<rect x="{rx}" y="{ry}" width="1" height="4" fill="#93c5fd" opacity="0.85"/>'
                f"</g>"
            )
    if kind == "storm":
        parts.append('<rect class="flash" x="11" y="13" width="48" height="38" fill="#e0f2fe" opacity="0"/>')
    elif kind == "fog":
        parts.append('<rect x="11" y="25" width="48" height="4" fill="#e2e8f0" opacity="0.3"/>')
        parts.append('<rect x="11" y="36" width="48" height="5" fill="#e2e8f0" opacity="0.35"/>')
    elif kind == "snow":
        flakes = [(15, 10, "0s"), (25, 4, "-1.2s"), (36, 8, "-2.3s"), (47, 6, "-0.7s"), (54, 11, "-1.8s")]
        for fx, fy, delay in flakes:
            parts.append(
                f'<rect class="snow" style="animation-delay:{delay}" '
                f'x="{fx}" y="{fy}" width="2" height="2" fill="#ffffff" opacity="0.9"/>'
            )

    parts.append("</g>")
    return "".join(parts)


def render_bookshelf(languages: list[tuple[str, int]], pal: dict[str, Any]) -> str:
    """Render two cozy wooden shelves holding one colored pixel book per language."""
    parts: list[str] = []
    # Shelf planks (x=152..211)
    for sy in (31, 52):
        parts.append(f'<rect x="152" y="{sy}" width="60" height="3" fill="{pal["shelf_wood"]}"/>')
        parts.append(f'<rect x="152" y="{sy + 3}" width="60" height="1" fill="{pal["shelf_dark"]}"/>')
        # Brackets
        parts.append(f'<rect x="157" y="{sy + 4}" width="2" height="4" fill="{pal["shelf_bracket"]}"/>')
        parts.append(f'<rect x="159" y="{sy + 4}" width="2" height="2" fill="{pal["shelf_bracket"]}"/>')
        parts.append(f'<rect x="205" y="{sy + 4}" width="2" height="4" fill="{pal["shelf_bracket"]}"/>')
        parts.append(f'<rect x="203" y="{sy + 4}" width="2" height="2" fill="{pal["shelf_bracket"]}"/>')

    # Top shelf books: up to 8 languages
    top_langs = languages[:8]
    bot_langs = languages[8:13]

    heights = [16, 14, 15, 13, 16, 14, 15, 12]
    widths = [6, 5, 6, 5, 5, 5, 5, 5]

    bx = 155
    for i, (lang, _cnt) in enumerate(top_langs):
        col = LANG_COLORS.get(lang, "#7c8ea6")
        hi = shade_hex(col, 1.2)
        sh = shade_hex(col, 0.72)
        bh = heights[i % len(heights)]
        bw = widths[i % len(widths)]
        by = 31 - bh
        if bx + bw > 209:
            break
        parts.append(
            f'<g><title>{esc(lang)}</title>'
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{col}"/>'
            f'<rect x="{bx}" y="{by}" width="1" height="{bh}" fill="{hi}"/>'
            f'<rect x="{bx + bw - 1}" y="{by}" width="1" height="{bh}" fill="{sh}"/>'
            f'<rect x="{bx + 1}" y="{by + 2}" width="{bw - 2}" height="1" fill="#ffffff" opacity="0.55"/>'
            f'<rect x="{bx + 1}" y="{by + bh - 3}" width="{bw - 2}" height="1" fill="#ffffff" opacity="0.4"/>'
            f"</g>"
        )
        bx += bw + 1

    # Bottom shelf: remaining languages + cozy little pixel cactus & golden trophy
    bx2 = 155
    for i, (lang, _cnt) in enumerate(bot_langs):
        col = LANG_COLORS.get(lang, "#7c8ea6")
        hi = shade_hex(col, 1.2)
        sh = shade_hex(col, 0.72)
        bh = 13 if i % 2 == 0 else 15
        bw = 5
        by = 52 - bh
        if bx2 + bw > 186:
            break
        parts.append(
            f'<g><title>{esc(lang)}</title>'
            f'<rect x="{bx2}" y="{by}" width="{bw}" height="{bh}" fill="{col}"/>'
            f'<rect x="{bx2}" y="{by}" width="1" height="{bh}" fill="{hi}"/>'
            f'<rect x="{bx2 + bw - 1}" y="{by}" width="1" height="{bh}" fill="{sh}"/>'
            f'<rect x="{bx2 + 1}" y="{by + 2}" width="{bw - 2}" height="1" fill="#ffffff" opacity="0.5"/>'
            f"</g>"
        )
        bx2 += bw + 1

    # Horizontal stacked notebooks on bottom shelf if space allows
    if bx2 < 180:
        parts.append('<rect x="168" y="49" width="16" height="3" fill="#475569"/>')
        parts.append('<rect x="169" y="50" width="14" height="1" fill="#e2e8f0"/>')
        parts.append('<rect x="170" y="46" width="13" height="3" fill="#0ea5e9"/>')
        parts.append('<rect x="171" y="47" width="11" height="1" fill="#bae6fd"/>')

    # Cute mini pixel cactus on bottom shelf (x=191..198)
    parts.append(
        '<rect x="192" y="47" width="6" height="5" fill="#c2653c"/>'
        '<rect x="191" y="46" width="8" height="2" fill="#d97c52"/>'
        '<rect x="194" y="39" width="2" height="7" fill="#2f9e44"/>'
        '<rect x="192" y="41" width="2" height="3" fill="#40c057"/>'
        '<rect x="196" y="42" width="2" height="2" fill="#2b8a3e"/>'
        '<rect x="194" y="38" width="2" height="1" fill="#f783ac"/>'
    )

    # Mini pixel rubber duck / figurine (x=202..209)
    parts.append(
        '<rect x="203" y="48" width="6" height="4" fill="#facc15"/>'
        '<rect x="205" y="45" width="4" height="3" fill="#fde047"/>'
        '<rect x="209" y="46" width="2" height="1" fill="#f97316"/>'
        '<rect x="207" y="46" width="1" height="1" fill="#1e293b"/>'
    )
    return "".join(parts)


def render_sleeping_cat() -> str:
    """Curled-up sleeping ginger tabby cat on the rug with breathing, tail wag, and floating zzz."""
    return (
        # Cat shadow on rug
        '<rect x="171" y="95" width="24" height="3" fill="#1a1210" opacity="0.35"/>'
        # Animated wagging tail (left side)
        '<g class="tail">'
        '<rect x="167" y="90" width="6" height="3" fill="#d9772b"/>'
        '<rect x="165" y="88" width="4" height="3" fill="#e58c3c"/>'
        '<rect x="165" y="87" width="2" height="2" fill="#f6d8b5"/>'
        "</g>"
        # Breathing curled body
        '<g class="breathe">'
        '<rect x="172" y="86" width="18" height="10" fill="#e58c3c"/>'
        '<rect x="174" y="84" width="14" height="3" fill="#e58c3c"/>'
        '<rect x="176" y="83" width="10" height="2" fill="#ee9e50"/>'
        # Tabby stripes on back
        '<rect x="176" y="84" width="2" height="4" fill="#b85d19"/>'
        '<rect x="180" y="84" width="2" height="5" fill="#b85d19"/>'
        '<rect x="184" y="85" width="2" height="4" fill="#b85d19"/>'
        # Cozy cream belly/tucked paws
        '<rect x="175" y="93" width="12" height="3" fill="#f6d8b5"/>'
        '<rect x="188" y="94" width="4" height="2" fill="#f6d8b5"/>'
        # Head resting on paws (right side)
        '<rect x="186" y="86" width="10" height="8" fill="#ee9e50"/>'
        '<rect x="187" y="85" width="8" height="2" fill="#ee9e50"/>'
        # Pointed cat ears
        '<rect x="187" y="82" width="3" height="3" fill="#d9772b"/>'
        '<rect x="188" y="83" width="1" height="2" fill="#f4a4a4"/>'
        '<rect x="192" y="82" width="3" height="3" fill="#d9772b"/>'
        '<rect x="193" y="83" width="1" height="2" fill="#f4a4a4"/>'
        # Closed sleepy eyes & pink nose
        '<rect x="188" y="90" width="2" height="1" fill="#3a2112"/>'
        '<rect x="192" y="90" width="2" height="1" fill="#3a2112"/>'
        '<rect x="191" y="91" width="1" height="1" fill="#f472b6"/>'
        "</g>"
        # Floating animated pixel Zzz
        '<g class="zzz" style="animation-delay:0s">'
        '<rect x="197" y="78" width="3" height="1" fill="#e2e8f0"/>'
        '<rect x="198" y="79" width="1" height="1" fill="#e2e8f0"/>'
        '<rect x="197" y="80" width="3" height="1" fill="#e2e8f0"/>'
        "</g>"
        '<g class="zzz" style="animation-delay:-1.1s">'
        '<rect x="201" y="73" width="4" height="1" fill="#cbd5e1"/>'
        '<rect x="203" y="74" width="1" height="1" fill="#cbd5e1"/>'
        '<rect x="202" y="75" width="1" height="1" fill="#cbd5e1"/>'
        '<rect x="201" y="76" width="4" height="1" fill="#cbd5e1"/>'
        "</g>"
        '<g class="zzz" style="animation-delay:-2.2s">'
        '<rect x="206" y="68" width="3" height="1" fill="#94a3b8"/>'
        '<rect x="207" y="69" width="1" height="1" fill="#94a3b8"/>'
        '<rect x="206" y="70" width="3" height="1" fill="#94a3b8"/>'
        "</g>"
    )


def build_pixel_room_svg(
    mode: str,
    profile: dict[str, Any],
    weather: dict[str, Any],
    languages: list[tuple[str, int]],
    commits: list[dict[str, str]],
) -> str:
    pal = THEMES[mode]
    clip_room = f"room-clip-{mode}"
    clip_sky = f"sky-clip-{mode}"
    clip_screen = f"screen-clip-{mode}"

    # Prepare scrolling git log lines for monitor (interior: x=332..576, y=156..272)
    log_items = commits[:8]
    line_h = 16
    scroll_dist = len(log_items) * line_h
    scroll_dur = max(10, len(log_items) * 2.2)

    # Duplicate list for seamless infinite CSS scroll loop
    rendered_lines: list[str] = []
    for rep in range(2):
        for idx, c in enumerate(log_items):
            y = 182 + (rep * len(log_items) + idx) * line_h
            sha = esc(c["sha"])
            repo_short = esc(truncate(c["repo"], 11))
            msg_short = esc(truncate(c["message"], 21))
            rendered_lines.append(
                f'<text x="336" y="{y}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5">'
                f'<tspan fill="#3fb950">{sha}</tspan>'
                f'<tspan fill="#f0b429"> {repo_short}:</tspan>'
                f'<tspan fill="#cbd5e1"> {msg_short}</tspan>'
                f"</text>"
            )

    # Language legend pills along bottom of the room (in SVG 880x448 coords)
    legend_langs = languages[:8]
    legend_parts: list[str] = []
    lx = 24
    for lang, _cnt in legend_langs:
        col = LANG_COLORS.get(lang, "#7c8ea6")
        label = truncate(lang, 12)
        item_w = 18 + len(label) * 6.5 + 10
        if lx + item_w > 720:
            break
        legend_parts.append(
            f'<rect x="{lx}" y="424" width="9" height="9" rx="1" fill="{col}" shape-rendering="crispEdges"/>'
            f'<text x="{lx + 14}" y="432" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
            f'font-size="10.5" fill="{pal["text_secondary"]}">{esc(label)}</text>'
        )
        lx += int(item_w)

    # Wall stripes (pixel coords)
    stripes = "".join(
        f'<rect x="{x}" y="0" width="8" height="88" fill="{pal["wall_stripe"]}" opacity="0.45"/>'
        for x in range(0, 220, 16)
    )
    # Wood floor plank seams
    planks = "".join(
        f'<rect x="{x}" y="{y}" width="42" height="1" fill="{pal["floor_line"]}"/>'
        for row_i, y in enumerate((93, 98, 103, 108))
        for x in range(-((row_i * 13) % 30), 220, 44)
    )

    weather_badge = f'{weather["city"].upper()} · {weather["temp_c"]}°C · {weather["label"].upper()}'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="448" viewBox="0 0 880 448" role="img" aria-label="{esc(profile["name"])}&apos;s pixel studio">
  <style>
    .cloud {{ animation: drift linear infinite; }}
    @keyframes drift {{ from {{ transform: translateX(-14px); }} to {{ transform: translateX(52px); }} }}
    .tw {{ animation: tw 2.6s ease-in-out infinite; }}
    @keyframes tw {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.2; }} }}
    .rain {{ animation: rain 1.05s linear infinite; }}
    @keyframes rain {{ from {{ transform: translate(0px, 0px); }} to {{ transform: translate(-4px, 38px); }} }}
    .snow {{ animation: snow 4.2s linear infinite; }}
    @keyframes snow {{ from {{ transform: translate(0px, 0px); }} to {{ transform: translate(5px, 38px); }} }}
    .flash {{ animation: flash 7s ease-in-out infinite; }}
    @keyframes flash {{ 0%,92%,100% {{ opacity: 0; }} 94% {{ opacity: 0.45; }} 96% {{ opacity: 0.1; }} 97% {{ opacity: 0.35; }} }}
    .scroll {{ animation: scroll {scroll_dur:.1f}s linear infinite; }}
    @keyframes scroll {{ from {{ transform: translateY(0px); }} to {{ transform: translateY(-{scroll_dist}px); }} }}
    .blink {{ animation: blink 1.1s steps(1) infinite; }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    .flicker {{ animation: fl 3.6s ease-in-out infinite; }}
    @keyframes fl {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.72; }} }}
    .steam {{ animation: steam 2.6s ease-out infinite; }}
    @keyframes steam {{ from {{ transform: translateY(0px); opacity: 0.65; }} to {{ transform: translateY(-7px); opacity: 0; }} }}
    .sway {{ transform-origin: 24px 81px; animation: sway 5.2s ease-in-out infinite; }}
    @keyframes sway {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(2.4deg); }} }}
    .breathe {{ transform-origin: 184px 92px; animation: br 3.8s ease-in-out infinite; }}
    @keyframes br {{ 0%,100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(1.05); }} }}
    .tail {{ transform-origin: 173px 92px; animation: tail 3.2s ease-in-out infinite; }}
    @keyframes tail {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(-12deg); }} }}
    .zzz {{ animation: zzz 3.3s ease-out infinite; }}
    @keyframes zzz {{ 0% {{ transform: translate(0px, 0px); opacity: 0; }} 28% {{ opacity: 0.95; }} 100% {{ transform: translate(4px, -9px); opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs>
    <clipPath id="{clip_room}"><rect width="880" height="448" rx="12"/></clipPath>
    <clipPath id="{clip_sky}"><rect x="11" y="13" width="48" height="38"/></clipPath>
    <clipPath id="{clip_screen}"><rect x="330" y="168" width="248" height="98"/></clipPath>
  </defs>

  <g clip-path="url(#{clip_room})">
    <!-- PIXEL-ART SCENE (220x112 scaled 4x -> 880x448) -->
    <g transform="scale(4)" shape-rendering="crispEdges">
      <!-- Wall & Wallpaper -->
      <rect x="0" y="0" width="220" height="88" fill="{pal["wall"]}"/>
      {stripes}
      <!-- Subtle ceiling trim -->
      <rect x="0" y="0" width="220" height="3" fill="{pal["wall_shadow"]}"/>
      <!-- Baseboard & Wood Floor -->
      <rect x="0" y="86" width="220" height="3" fill="{pal["baseboard"]}"/>
      <rect x="0" y="89" width="220" height="23" fill="{pal["floor"]}"/>
      {planks}

      <!-- LIVE WEATHER WINDOW (left wall) -->
      <rect x="8" y="10" width="54" height="44" fill="{pal["window_frame"]}"/>
      <rect x="9" y="11" width="52" height="42" fill="{pal["window_trim"]}"/>
      <rect x="10" y="12" width="50" height="40" fill="{pal["window_frame"]}"/>
      {render_weather_window(weather, clip_sky)}
      <!-- Window Mullions -->
      <rect x="34" y="13" width="2" height="38" fill="{pal["window_frame"]}"/>
      <rect x="11" y="31" width="48" height="2" fill="{pal["window_frame"]}"/>
      <!-- Subtle glass glint -->
      <rect x="14" y="16" width="2" height="1" fill="#ffffff" opacity="0.35"/>
      <rect x="13" y="17" width="2" height="1" fill="#ffffff" opacity="0.25"/>
      <rect x="38" y="35" width="2" height="1" fill="#ffffff" opacity="0.28"/>
      <!-- Window Sill -->
      <rect x="5" y="54" width="60" height="3" fill="{pal["window_sill"]}"/>
      <rect x="6" y="57" width="58" height="1" fill="{pal["desk_dark"]}"/>

      <!-- SWAYING POTTED PLANT (below window) -->
      <rect x="16" y="96" width="16" height="2" fill="#1a1210" opacity="0.28"/>
      <g class="sway">
        <rect x="23" y="71" width="2" height="13" fill="#2f9e44"/>
        <rect x="18" y="68" width="5" height="3" fill="#40c057"/>
        <rect x="16" y="66" width="4" height="2" fill="#51cf66"/>
        <rect x="25" y="69" width="6" height="3" fill="#2f9e44"/>
        <rect x="28" y="67" width="4" height="2" fill="#40c057"/>
        <rect x="17" y="74" width="6" height="3" fill="#37b24d"/>
        <rect x="14" y="73" width="4" height="2" fill="#51cf66"/>
        <rect x="25" y="75" width="6" height="3" fill="#2b8a3e"/>
        <rect x="29" y="74" width="4" height="2" fill="#40c057"/>
        <rect x="21" y="64" width="5" height="4" fill="#51cf66"/>
        <rect x="22" y="62" width="3" height="2" fill="#69db7c"/>
      </g>
      <!-- Terracotta pot -->
      <rect x="17" y="83" width="14" height="3" fill="#d97c52"/>
      <rect x="18" y="86" width="12" height="10" fill="#c2653c"/>
      <rect x="19" y="86" width="2" height="10" fill="#da8057"/>
      <rect x="28" y="86" width="2" height="10" fill="#9c4c2a"/>

      <!-- WALL SIGN FRAME (above monitor) -->
      <rect x="82" y="10" width="62" height="14" fill="{pal["window_frame"]}"/>
      <rect x="83" y="11" width="60" height="12" fill="{pal["badge_bg"]}"/>
      <rect x="84" y="12" width="58" height="10" fill="none" stroke="{pal["badge_border"]}" stroke-width="0.5"/>

      <!-- LANGUAGE BOOKSHELF (right wall) -->
      {render_bookshelf(languages, pal)}

      <!-- COZY RUG (under sleeping cat) -->
      <rect x="160" y="89" width="50" height="12" fill="{pal["rug_border"]}"/>
      <rect x="162" y="90" width="46" height="10" fill="{pal["rug_main"]}"/>
      <rect x="164" y="91" width="42" height="1" fill="{pal["rug_accent"]}" opacity="0.6"/>
      <rect x="164" y="98" width="42" height="1" fill="{pal["rug_accent"]}" opacity="0.6"/>
      <!-- Rug fringes -->
      <rect x="158" y="90" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="158" y="93" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="158" y="96" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="158" y="99" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="210" y="90" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="210" y="93" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="210" y="96" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="210" y="99" width="2" height="1" fill="{pal["rug_accent"]}"/>

      <!-- SLEEPING CAT -->
      {render_sleeping_cat()}

      <!-- DESK & AMBIENT GLOW -->
      <!-- Desk shadow on floor -->
      <rect x="64" y="98" width="94" height="3" fill="#1a1210" opacity="0.32"/>
      <!-- Monitor ambient screen glow -->
      <rect x="76" y="30" width="76" height="44" fill="#38bdf8" opacity="{pal["screen_glow_op"]}"/>
      <!-- Desk legs & side drawers -->
      <rect x="66" y="80" width="20" height="19" fill="{pal["desk_body"]}"/>
      <rect x="68" y="82" width="16" height="7" fill="{pal["desk_edge"]}"/>
      <rect x="74" y="85" width="4" height="1" fill="#e2e8f0"/>
      <rect x="68" y="90" width="16" height="7" fill="{pal["desk_edge"]}"/>
      <rect x="74" y="93" width="4" height="1" fill="#e2e8f0"/>
      <rect x="150" y="80" width="5" height="19" fill="{pal["desk_body"]}"/>
      <rect x="150" y="80" width="2" height="19" fill="{pal["desk_dark"]}"/>
      <!-- Desk back cross-bar -->
      <rect x="86" y="81" width="64" height="3" fill="{pal["desk_dark"]}"/>
      <!-- Desk tabletop -->
      <rect x="63" y="75" width="96" height="4" fill="{pal["desk_top"]}"/>
      <rect x="63" y="79" width="96" height="2" fill="{pal["desk_edge"]}"/>

      <!-- ARTICULATED DESK LAMP (left corner of desk) -->
      <rect x="67" y="73" width="9" height="2" fill="#334155"/>
      <rect x="70" y="61" width="2" height="12" fill="#475569"/>
      <rect x="71" y="55" width="2" height="7" fill="#64748b"/>
      <rect x="72" y="52" width="6" height="3" fill="#475569"/>
      <rect x="75" y="54" width="6" height="3" fill="#f59e0b"/>
      <rect x="76" y="57" width="4" height="1" fill="#fef08a"/>
      <!-- Warm flickering lamp light cone -->
      <g class="flicker">
        <polygon points="75,58 81,58 89,75 68,75" fill="#fbbf24" opacity="{pal["lamp_glow_op"]}"/>
      </g>

      <!-- WIDESCREEN CODE MONITOR -->
      <rect x="79" y="33" width="70" height="39" fill="{pal["monitor_frame"]}"/>
      <rect x="80" y="34" width="68" height="37" fill="{pal["monitor_bezel"]}"/>
      <!-- Screen interior -->
      <rect x="82" y="36" width="64" height="32" fill="#0b101b"/>
      <!-- Terminal top bar -->
      <rect x="82" y="36" width="64" height="5" fill="#151d2e"/>
      <rect x="84" y="38" width="1" height="1" fill="#ef4444"/>
      <rect x="86" y="38" width="1" height="1" fill="#f59e0b"/>
      <rect x="88" y="38" width="1" height="1" fill="#10b981"/>
      <!-- Monitor power LED -->
      <rect x="144" y="69" width="2" height="1" fill="#3fb950"/>
      <!-- Monitor stand -->
      <rect x="111" y="72" width="6" height="3" fill="{pal["monitor_stand"]}"/>
      <rect x="104" y="74" width="20" height="2" fill="{pal["monitor_bezel"]}"/>

      <!-- KEYBOARD & MOUSE ON DESK MAT -->
      <rect x="85" y="76" width="52" height="3" fill="#1e293b"/>
      <rect x="89" y="75" width="32" height="3" fill="#334155"/>
      <rect x="90" y="76" width="30" height="1" fill="#64748b"/>
      <rect x="90" y="78" width="30" height="1" fill="#22d3ee" opacity="0.55"/>
      <!-- Mouse -->
      <rect x="126" y="76" width="6" height="2" fill="#475569"/>
      <rect x="127" y="75" width="4" height="1" fill="#64748b"/>

      <!-- STEAMING COFFEE MUG (right corner of desk) -->
      <rect x="143" y="68" width="7" height="7" fill="#e2e8f0"/>
      <rect x="144" y="69" width="5" height="5" fill="#f8fafc"/>
      <rect x="144" y="68" width="5" height="1" fill="#6b4423"/>
      <rect x="150" y="70" width="2" height="3" fill="#cbd5e1"/>
      <rect x="145" y="71" width="3" height="2" fill="#22d3ee"/>
      <!-- Rising steam -->
      <g class="steam" style="animation-delay:0s">
        <rect x="145" y="65" width="1" height="2" fill="#e2e8f0"/>
        <rect x="146" y="63" width="1" height="2" fill="#e2e8f0"/>
      </g>
      <g class="steam" style="animation-delay:-1.3s">
        <rect x="148" y="64" width="1" height="2" fill="#cbd5e1"/>
        <rect x="147" y="62" width="1" height="2" fill="#cbd5e1"/>
      </g>
    </g>

    <!-- CRISP TEXT OVERLAYS (880x448 SVG coordinates) -->
    <!-- Wall sign text -->
    <text x="452" y="62" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" font-weight="700" fill="{pal["text_primary"]}" text-anchor="middle" letter-spacing="1.2">@{esc(profile["login"])}</text>
    <text x="452" y="78" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="8.5" font-weight="600" fill="{pal["accent_cyan"]}" text-anchor="middle" letter-spacing="0.6">{esc(weather_badge)}</text>

    <!-- Monitor terminal header -->
    <text x="366" y="158" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5" font-weight="700" fill="#58a6ff">$ git log --oneline</text>
    <rect class="blink" x="480" y="150" width="6" height="10" fill="#3fb950"/>

    <!-- Monitor scrolling latest commits -->
    <g clip-path="url(#{clip_screen})">
      <g class="scroll">
        {"".join(rendered_lines)}
      </g>
    </g>

    <!-- Subtle bottom bar with language bookshelf key -->
    <rect x="0" y="414" width="880" height="34" fill="{pal["card_bg"]}" opacity="0.92"/>
    <line x1="0" y1="414" x2="880" y2="414" stroke="{pal["card_border"]}" stroke-width="1"/>
    {"".join(legend_parts)}
    <text x="856" y="432" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">books = languages</text>

    <!-- Outer crisp border -->
    <rect x="0.5" y="0.5" width="879" height="447" rx="12" fill="none" stroke="{pal["card_border"]}" stroke-width="1"/>
  </g>
</svg>
'''


# --- 2. STUDIO ABOUT CARD (880x148) ---
def wrap_text(text: str, max_chars: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        candidate = f"{cur} {w}".strip()
        if len(candidate) <= max_chars:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:2]


def build_studio_about_svg(
    mode: str,
    profile: dict[str, Any],
    weather: dict[str, Any],
) -> str:
    pal = THEMES[mode]
    bio_lines = wrap_text(profile["bio"], 76)
    bio_y1 = 76
    bio_svg = "".join(
        f'<text x="122" y="{bio_y1 + i * 20}" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica Neue,sans-serif" '
        f'font-size="14" fill="{pal["text_secondary"]}">{esc(line)}</text>'
        for i, line in enumerate(bio_lines)
    )
    meta = (
        f'{profile["location"]}  ·  {profile["company"]}  ·  '
        f'{profile["followers"]} followers  ·  {profile["public_repos"]} repositories'
    )
    weather_pill = f'{weather["city"]} · {weather["temp_c"]}°C · {weather["label"]}'
    pill_w = max(180, int(len(weather_pill) * 7.6 + 38))
    pill_x = 880 - 22 - pill_w

    # Crisp pixel-art monogram/terminal emblem (14x14 grid scaled 5x -> 70x70 at x=26, y=39)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="148" viewBox="0 0 880 148" role="img" aria-label="About {esc(profile["name"])}">
  <rect x="0.5" y="0.5" width="879" height="147" rx="10" fill="{pal["card_bg"]}" stroke="{pal["card_border"]}" stroke-width="1"/>
  <!-- Corner pixel accents -->
  <g shape-rendering="crispEdges" fill="{pal["accent_cyan"]}">
    <rect x="8" y="8" width="6" height="2"/><rect x="8" y="8" width="2" height="6"/>
    <rect x="866" y="8" width="6" height="2"/><rect x="870" y="8" width="2" height="6"/>
    <rect x="8" y="138" width="6" height="2"/><rect x="8" y="134" width="2" height="6"/>
    <rect x="866" y="138" width="6" height="2"/><rect x="870" y="134" width="2" height="6"/>
  </g>

  <!-- Left Pixel Emblem (retro terminal + detective hat pixel badge) -->
  <rect x="26" y="34" width="76" height="76" rx="8" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1.5"/>
  <g transform="translate(36, 44) scale(4)" shape-rendering="crispEdges">
    <!-- Pixel fedora hat -->
    <rect x="4" y="1" width="6" height="1" fill="{pal["accent_purple"]}"/>
    <rect x="3" y="2" width="8" height="3" fill="{pal["accent_purple"]}"/>
    <rect x="3" y="4" width="8" height="1" fill="{pal["accent_amber"]}"/>
    <rect x="1" y="5" width="12" height="1" fill="{pal["accent_purple"]}"/>
    <!-- Prompt >_ below -->
    <rect x="2" y="8" width="1" height="1" fill="{pal["accent_cyan"]}"/>
    <rect x="3" y="9" width="1" height="1" fill="{pal["accent_cyan"]}"/>
    <rect x="4" y="10" width="1" height="1" fill="{pal["accent_cyan"]}"/>
    <rect x="3" y="11" width="1" height="1" fill="{pal["accent_cyan"]}"/>
    <rect x="2" y="12" width="1" height="1" fill="{pal["accent_cyan"]}"/>
    <rect x="7" y="12" width="5" height="1" fill="{pal["accent_green"]}"/>
  </g>

  <!-- Name & Handle -->
  <text x="122" y="48" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="21" font-weight="800" fill="{pal["text_primary"]}">{esc(profile["name"])}</text>
  <text x="234" y="48" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13" font-weight="600" fill="{pal["accent_cyan"]}">@{esc(profile["login"])}</text>

  <!-- Live Coimbatore Weather Status Pill -->
  <rect x="{pill_x}" y="27" width="{pill_w}" height="26" rx="6" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1"/>
  <circle cx="{pill_x + 14}" cy="40" r="4" fill="{pal["accent_green"]}"/>
  <text x="{pill_x + 25}" y="44" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" font-weight="600" fill="{pal["text_secondary"]}">{esc(weather_pill)}</text>

  <!-- Bio -->
  {bio_svg}

  <!-- Metadata Strip -->
  <text x="122" y="126" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" fill="{pal["text_muted"]}">{esc(meta)}</text>
</svg>
'''


# --- 3. PIXEL HUD (880x114) ---
def build_pixel_hud_svg(
    mode: str,
    stats: dict[str, int],
) -> str:
    pal = THEMES[mode]
    star_word = "star" if stats["stars"] == 1 else "stars"
    cards = [
        ("CONTRIBUTIONS", str(stats["contributions_year"]), "past 12 months", pal["accent_green"], "commit"),
        ("PULL REQUESTS", str(stats["prs"]), "authored", pal["accent_purple"], "pr"),
        ("REPOSITORIES", str(stats["public_repos"]), f'{stats["stars"]} {star_word} total', pal["accent_cyan"], "repo"),
        ("BEST STREAK", f'{stats["best_streak"]} days', f'current: {stats["current_streak"]}d', pal["accent_amber"], "flame"),
    ]

    def pixel_icon(kind: str, color: str) -> str:
        if kind == "commit":
            return (
                f'<rect x="0" y="5" width="3" height="2" fill="{color}"/>'
                f'<rect x="4" y="3" width="4" height="6" fill="{color}"/>'
                f'<rect x="3" y="4" width="6" height="4" fill="{color}"/>'
                f'<rect x="5" y="5" width="2" height="2" fill="{pal["card_bg"]}"/>'
                f'<rect x="9" y="5" width="3" height="2" fill="{color}"/>'
            )
        if kind == "pr":
            return (
                f'<rect x="2" y="1" width="3" height="3" fill="{color}"/>'
                f'<rect x="3" y="4" width="1" height="6" fill="{color}"/>'
                f'<rect x="2" y="9" width="3" height="3" fill="{color}"/>'
                f'<rect x="8" y="2" width="3" height="3" fill="{color}"/>'
                f'<rect x="9" y="5" width="1" height="5" fill="{color}"/>'
                f'<rect x="6" y="3" width="2" height="1" fill="{color}"/>'
                f'<rect x="8" y="9" width="3" height="3" fill="{color}"/>'
            )
        if kind == "repo":
            return (
                f'<rect x="1" y="2" width="4" height="2" fill="{color}"/>'
                f'<rect x="1" y="4" width="10" height="7" fill="{color}"/>'
                f'<rect x="2" y="5" width="8" height="5" fill="{pal["card_bg"]}"/>'
                f'<rect x="3" y="7" width="6" height="1" fill="{color}"/>'
            )
        # flame
        return (
            f'<rect x="5" y="1" width="2" height="2" fill="{color}"/>'
            f'<rect x="4" y="3" width="4" height="2" fill="{color}"/>'
            f'<rect x="3" y="5" width="6" height="4" fill="{color}"/>'
            f'<rect x="4" y="9" width="4" height="2" fill="{color}"/>'
            f'<rect x="5" y="6" width="2" height="3" fill="#fef08a"/>'
        )

    card_w = 211
    gap = 12
    parts: list[str] = []
    for i, (label, value, sub, color, icon_kind) in enumerate(cards):
        cx = i * (card_w + gap)
        parts.append(
            f'<g transform="translate({cx}, 0)">'
            f'<rect x="0.5" y="0.5" width="{card_w - 1}" height="113" rx="10" fill="{pal["card_bg"]}" stroke="{pal["card_border"]}" stroke-width="1"/>'
            f'<rect x="14" y="14" width="34" height="34" rx="6" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1"/>'
            f'<g transform="translate(19, 19) scale(2)" shape-rendering="crispEdges">{pixel_icon(icon_kind, color)}</g>'
            f'<text x="58" y="30" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="700" fill="{pal["text_muted"]}" letter-spacing="0.8">{esc(label)}</text>'
            f'<text x="58" y="52" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="22" font-weight="800" fill="{pal["text_primary"]}">{esc(value)}</text>'
            f'<rect x="14" y="72" width="{card_w - 28}" height="1" fill="{pal["card_border"]}"/>'
            f'<rect x="14" y="72" width="36" height="2" fill="{color}"/>'
            f'<text x="14" y="96" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" fill="{pal["text_secondary"]}">{esc(sub)}</text>'
            f"</g>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="114" viewBox="0 0 880 114" role="img" aria-label="Contributions, pull requests, repositories and best streak">
  {"".join(parts)}
</svg>
'''


# --- 4. STUDIO LOG / 26-WEEK CONTRIBUTION HEATMAP (880x226) ---
def build_studio_log_svg(
    mode: str,
    days: list[dict[str, Any]],
    stats: dict[str, int],
) -> str:
    pal = THEMES[mode]
    heat = pal["heat"]

    # Take last 26 weeks (182 days aligned to Sunday columns)
    sorted_days = sorted(days, key=lambda d: d["date"])
    if len(sorted_days) > 182:
        # Align start to a Sunday so rows match Sun..Sat cleanly
        tail = sorted_days[-189:]
        start_idx = 0
        for idx, d in enumerate(tail):
            try:
                wd = dt.date.fromisoformat(d["date"]).weekday()  # Mon=0 .. Sun=6
                if wd == 6:
                    start_idx = idx
                    break
            except ValueError:
                pass
        grid_days = tail[start_idx:]
        # Keep at most 26 full columns (182 days)
        if len(grid_days) > 182:
            grid_days = grid_days[-182:]
            # Re-align to first Sunday
            for idx, d in enumerate(grid_days):
                try:
                    if dt.date.fromisoformat(d["date"]).weekday() == 6:
                        grid_days = grid_days[idx:]
                        break
                except ValueError:
                    pass
    else:
        grid_days = sorted_days

    # Group into weeks (columns of 7)
    weeks: list[list[dict[str, Any]]] = []
    for i in range(0, len(grid_days), 7):
        weeks.append(grid_days[i : i + 7])
    weeks = weeks[-26:]

    # Grid layout: 26 cols nicely centered inside 880px
    cell = 11
    step = 15
    #Wait: let's make it crisp and spacious! 26 columns * 28px = 728px!
    cell = 20
    step = 26
    num_cols = max(1, len(weeks))
    grid_w = num_cols * step - (step - cell)
    # Center with left margin for Mon/Wed/Fri labels
    ox = 66 + max(0, (786 - grid_w) // 2)
    # Oops — 7 rows * 26 = 182px would be too tall! Let's use 13px cell, 17px step -> 7*17=119px tall, 26*29? No, square cells!
    # Square pixel cells look WAY cleaner: cell=12, step=16 -> 7 rows = 108px tall, 26 cols = 412px wide -> wait: let's do 52? No, 26 weeks with 16x16 or 14x14?
    # Let's check exact math:
    # cell=13, gap=4 => step=17: 7 rows = 115px tall; 26 cols = 438px wide.
    # Or cell=15, gap=4 => step=19: 7 rows = 129px tall; 26 cols = 490px wide.
    # Even better: 40 weeks or 26 weeks with right-side stats panel?
    # Let's check! 26 weeks at cell=14, gap=4 (step=18):
    #   Grid width = 26 * 18 - 4 = 464px (x=66..530)
    #   Grid height = 7 * 18 - 4 = 122px (y=64..186)
    #   Right side (x=560..856, width=296px): Clean vertical pixel summary cards for CURRENT STREAK, BEST STREAK, ACTIVE DAYS, THIS YEAR!
    # That fills the 880px width with ZERO awkward empty space and keeps every tile a crisp square!

    cell = 14
    step = 18
    ox = 60
    oy = 62

    cells_svg: list[str] = []
    months_svg: list[str] = []
    last_month = ""
    month_names = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for col_i, wk in enumerate(weeks):
        x = ox + col_i * step
        if wk:
            try:
                m_num = int(wk[0]["date"].split("-")[1])
                m_name = month_names[m_num]
                if m_name != last_month:
                    months_svg.append(
                        f'<text x="{x}" y="52" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
                        f'font-size="10.5" fill="{pal["text_muted"]}">{m_name}</text>'
                    )
                    last_month = m_name
            except (ValueError, IndexError):
                pass

        for row_i, d in enumerate(wk[:7]):
            y = oy + row_i * step
            lvl = max(0, min(4, int(d.get("level", 0))))
            fill = heat[lvl]
            cnt = int(d.get("count", 0))
            date_str = esc(str(d.get("date", "")))
            cells_svg.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{fill}" '
                f'stroke="{pal["heat_border"]}" stroke-width="0.6">'
                f"<title>{date_str}: {cnt} contributions</title></rect>"
            )

    # Weekday labels (Mon=row 1, Wed=row 3, Fri=row 5)
    weekday_svg = (
        f'<text x="48" y="{oy + 1 * step + 11}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">Mon</text>'
        f'<text x="48" y="{oy + 3 * step + 11}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">Wed</text>'
        f'<text x="48" y="{oy + 5 * step + 11}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">Fri</text>'
    )

    # Legend (top right of heatmap area)
    legend_x = 382
    legend_squares = "".join(
        f'<rect x="{legend_x + 36 + i * 15}" y="19" width="11" height="11" rx="2" fill="{heat[i]}" stroke="{pal["heat_border"]}" stroke-width="0.6"/>'
        for i in range(5)
    )

    # Right summary panel (x=556..856, 2x2 grid of crisp mini stat tiles)
    summary_items = [
        ("THIS YEAR", f'{stats["contributions_year"]}', pal["accent_green"]),
        ("BEST STREAK", f'{stats["best_streak"]}d', pal["accent_amber"]),
        ("CURRENT STREAK", f'{stats["current_streak"]}d', pal["accent_cyan"]),
        ("ACTIVE DAYS", f'{stats["active_days"]}', pal["accent_purple"]),
    ]
    summary_svg: list[str] = []
    for idx, (lbl, val, col) in enumerate(summary_items):
        sx = 558 + (idx % 2) * 152
        sy = 58 + (idx // 2) * 68
        summary_svg.append(
            f'<rect x="{sx}" y="{sy}" width="142" height="58" rx="8" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1"/>'
            f'<rect x="{sx}" y="{sy + 10}" width="3" height="38" rx="1" fill="{col}"/>'
            f'<text x="{sx + 14}" y="{sy + 23}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5" font-weight="700" fill="{pal["text_muted"]}" letter-spacing="0.6">{lbl}</text>'
            f'<text x="{sx + 14}" y="{sy + 46}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="20" font-weight="800" fill="{pal["text_primary"]}">{val}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="214" viewBox="0 0 880 214" role="img" aria-label="The last 26 weeks of contributions, the streak and the year">
  <rect x="0.5" y="0.5" width="879" height="213" rx="10" fill="{pal["card_bg"]}" stroke="{pal["card_border"]}" stroke-width="1"/>

  <!-- Header -->
  <text x="24" y="30" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{pal["text_primary"]}" letter-spacing="0.6">&gt; STUDIO LOG  ·  LAST 26 WEEKS</text>
  <text x="{legend_x + 30}" y="29" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">Less</text>
  {legend_squares}
  <text x="{legend_x + 116}" y="29" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}">More</text>

  <!-- Vertical divider between heatmap and streak summary -->
  <line x1="540" y1="20" x2="540" y2="194" stroke="{pal["card_border"]}" stroke-width="1"/>

  <!-- Heatmap -->
  {"".join(months_svg)}
  {weekday_svg}
  <g shape-rendering="crispEdges">
    {"".join(cells_svg)}
  </g>

  <!-- Right Panel Header & 2x2 Summary Tiles -->
  <text x="558" y="30" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{pal["text_primary"]}" letter-spacing="0.6">&gt; ACTIVITY SUMMARY</text>
  {"".join(summary_svg)}
</svg>
'''


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Fetching live data for @{USERNAME} ({CITY_DISPLAY})...")
    weather = fetch_weather()
    profile = fetch_github_profile()
    repos = fetch_repos()
    languages = compute_languages(repos)
    commits = fetch_latest_commits(repos)
    contribs = fetch_contributions()
    current_streak, best_streak, active_days = compute_streaks(contribs["days"])

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    prs_total = contribs["prs_year"] if contribs["prs_year"] is not None else fetch_pr_count()

    stats = {
        "contributions_year": contribs["total_year"],
        "prs": prs_total,
        "public_repos": profile["public_repos"],
        "stars": total_stars,
        "best_streak": best_streak,
        "current_streak": current_streak,
        "active_days": active_days,
    }

    print(
        f"  Weather: {weather['city']} {weather['temp_c']}°C ({weather['label']}, day={weather['is_day']})"
    )
    print(f"  Languages ({len(languages)}): {', '.join(k for k, _ in languages[:8])}")
    print(f"  Commits fetched: {len(commits)}")
    print(f"  Stats: {stats}")

    for mode in ("dark", "light"):
        (OUT_DIR / f"pixel-room-{mode}.svg").write_text(
            build_pixel_room_svg(mode, profile, weather, languages, commits),
            encoding="utf-8",
        )
        (OUT_DIR / f"studio-about-{mode}.svg").write_text(
            build_studio_about_svg(mode, profile, weather),
            encoding="utf-8",
        )
        (OUT_DIR / f"pixel-hud-{mode}.svg").write_text(
            build_pixel_hud_svg(mode, stats),
            encoding="utf-8",
        )
        (OUT_DIR / f"studio-log-{mode}.svg").write_text(
            build_studio_log_svg(mode, contribs["days"], stats),
            encoding="utf-8",
        )

    print(f"Generated 8 SVGs in {OUT_DIR}")


if __name__ == "__main__":
    main()
