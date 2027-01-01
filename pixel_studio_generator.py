#!/usr/bin/env python3
"""
Exquisite Pixel Studio Generator for KodeWithKeshav's GitHub Profile README.

Fetches live public data from:
  - Open-Meteo API (real-time weather & local IST time in Coimbatore, India)
  - GitHub API (profile, repositories, latest commits, PRs, and 26-week contribution graph)

Generates bespoke light & dark animated pixel-art SVGs into assets/pixel-studio/:
  - pixel-room-{dark|light}.svg      (Architectural walnut atelier, live weather window,
                                      Apple Mac scrolling commits, live IST wall clock,
                                      4-bay rotating luxury watch winder, coffee mug,
                                      multi-activity animated black & white tuxedo cat)
  - social-{github,portfolio,linkedin,email}-{dark|light}.svg
                                     (Tactile bespoke clickable hardware keycap plaques)
  - studio-about-{dark|light}.svg    (Profile dossier card with live Coimbatore status)
  - pixel-hud-{dark|light}.svg       (4-column retro-luxury telemetry HUD)
  - studio-log-{dark|light}.svg      (26-week contribution grid with live commit-eating snake)

Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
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
        "User-Agent": f"{USERNAME}-pixel-studio/2.0",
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
    now_ist = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    hour, minute = now_ist.hour, now_ist.minute
    try:
        data = http_json(url)
        cur = data.get("current", {})
        code = int(cur.get("weather_code", 1))
        label, kind = WMO_WEATHER.get(code, ("Partly Cloudy", "partly"))
        temp = round(float(cur.get("temperature_2m", 28.0)))
        raw_is_day = cur.get("is_day")
        is_day = bool(raw_is_day) if raw_is_day is not None else (6 <= hour < 19)
        return {
            "city": CITY_NAME,
            "temp_c": temp,
            "code": code,
            "label": label,
            "kind": kind,
            "is_day": is_day,
            "hour": hour,
            "minute": minute,
            "time_str": f"{hour:02d}:{minute:02d}",
        }
    except Exception as exc:
        print(f"[warn] weather fetch failed: {exc}")
        return {
            "city": CITY_NAME,
            "temp_c": 29,
            "code": 1,
            "label": "Mainly Clear",
            "kind": "partly",
            "is_day": 6 <= now_ist.hour < 19,
            "hour": now_ist.hour,
            "minute": now_ist.minute,
            "time_str": f"{now_ist.hour:02d}:{now_ist.minute:02d}",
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


def fetch_latest_commits(repos: list[dict[str, Any]]) -> list[dict[str, str]]:
    commits: list[dict[str, str]] = []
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
                        {"sha": sha, "repo": repo_name, "message": msg, "date": date}
                    )
        except Exception as exc:
            print(f"[warn] commits fetch failed for {repo_name}: {exc}")

    commits.sort(key=lambda c: c.get("date", ""), reverse=True)
    if not commits:
        commits = [
            {"sha": "fc4f35f", "repo": "CityZen.", "message": "Rewrite ARCHITECTURE.md", "date": ""},
            {"sha": "bc2e311", "repo": "Joulet", "message": "Add OpenModelica PV inverter", "date": ""},
            {"sha": "8a6c90e", "repo": "FloorSpace", "message": "Refine spatial layout engine", "date": ""},
            {"sha": "2e0d694", "repo": "Indoor_Nav", "message": "Optimize indoor path routing", "date": ""},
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
            best = max(best, run)
        else:
            run = 0

    current = 0
    idx = len(sorted_days) - 1
    if idx >= 0 and sorted_days[idx]["count"] == 0:
        idx -= 1
    while idx >= 0 and sorted_days[idx]["count"] > 0:
        current += 1
        idx -= 1

    return current, best, active_days


# --- UTILITIES ---
def esc(s: str) -> str:
    return html.escape(s, quote=True)


def truncate(s: str, max_len: int) -> str:
    if len(s) <= max_len:
        return s
    return s[: max_len - 1].rstrip() + "…"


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


# --- LUXURY ATELIER PALETTES ---
THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "card_bg": "#0b0f17",
        "card_panel": "#131926",
        "card_bevel": "#070a10",
        "card_border": "#263042",
        "card_border_hi": "#3b4963",
        "text_primary": "#f3f6fc",
        "text_secondary": "#98a4b8",
        "text_muted": "#677389",
        "accent_cyan": "#22d3ee",
        "accent_green": "#10b981",
        "accent_amber": "#eab308",
        "accent_gold": "#d4af37",
        "accent_purple": "#a78bfa",
        "accent_blue": "#3b82f6",
        "heat": ["#161c28", "#124938", "#0e7552", "#14a872", "#34d399"],
        "heat_border": "#1f2937",
        "snake": ["#22d3ee", "#14b8a6", "#10b981", "#059669", "#047857", "#065f46"],
        # Studio architecture (obsidian plaster + rich dark walnut acoustic slats)
        "wall_plaster": "#131823",
        "wall_plaster_hi": "#192030",
        "slat_wood": "#4a3020",
        "slat_wood_hi": "#5a3b28",
        "slat_felt": "#0d1017",
        "led_glow": "#fbbf24",
        "led_op": "0.18",
        "baseboard": "#271a12",
        "floor": "#231b16",
        "floor_line": "#1a130f",
        "floor_hi": "#2d231d",
        "window_frame": "#0c1018",
        "window_trim": "#242c3d",
        "window_sill": "#583a26",
        "curtain": "#242b3d",
        "curtain_fold": "#1b2130",
        # Floating walnut desk & dark metal legs
        "desk_top": "#664028",
        "desk_edge": "#4c2e1c",
        "desk_leg": "#1a202c",
        "desk_mat": "#141923",
        # Apple aluminum
        "alu_light": "#dbe2ec",
        "alu_mid": "#b4c0d0",
        "alu_dark": "#8593a6",
        # Watch winder cabinet
        "cab_wood": "#3e2618",
        "cab_wood_hi": "#543422",
        "cab_trim": "#c9a347",
        "cab_velvet": "#0d1119",
        "cab_bay": "#161d2b",
        # Clock
        "clock_face": "#111622",
        "clock_ring": "#c9a347",
        "clock_tick": "#94a3b8",
        "clock_hand": "#f8fafc",
        # Rug
        "rug_main": "#1d2b3a",
        "rug_border": "#334b63",
        "rug_accent": "#d4af37",
        # Mug
        "mug_body": "#e2e8f0",
        "mug_shade": "#cbd5e1",
        "mug_accent": "#10b981",
        "lamp_glow_op": "0.14",
    },
    "light": {
        "card_bg": "#ffffff",
        "card_panel": "#f5f7fa",
        "card_bevel": "#dce2ea",
        "card_border": "#d0d7de",
        "card_border_hi": "#adb7c4",
        "text_primary": "#161b22",
        "text_secondary": "#525d6b",
        "text_muted": "#727e8d",
        "accent_cyan": "#0891b2",
        "accent_green": "#059669",
        "accent_amber": "#ca8a04",
        "accent_gold": "#b58b24",
        "accent_purple": "#7c3aed",
        "accent_blue": "#2563eb",
        "heat": ["#ebedf0", "#a7f3d0", "#34d399", "#10b981", "#047857"],
        "heat_border": "#d8dee4",
        "snake": ["#0891b2", "#0d9488", "#059669", "#10b981", "#34d399", "#6ee7b7"],
        # Warm travertine plaster + honey oak acoustic slats
        "wall_plaster": "#f1ece4",
        "wall_plaster_hi": "#e7dfd3",
        "slat_wood": "#b68558",
        "slat_wood_hi": "#c59467",
        "slat_felt": "#42372e",
        "led_glow": "#f59e0b",
        "led_op": "0.10",
        "baseboard": "#966d48",
        "floor": "#d7be9e",
        "floor_line": "#c4a784",
        "floor_hi": "#e3ccb0",
        "window_frame": "#3a2d24",
        "window_trim": "#5c483a",
        "window_sill": "#8c5f3b",
        "curtain": "#e3d9cb",
        "curtain_fold": "#d3c6b4",
        # Floating oak desk
        "desk_top": "#9d6a40",
        "desk_edge": "#7c512f",
        "desk_leg": "#334155",
        "desk_mat": "#262f3d",
        # Apple aluminum
        "alu_light": "#eef2f6",
        "alu_mid": "#cbd5e1",
        "alu_dark": "#94a3b8",
        # Watch winder cabinet (rich walnut centerpiece on light oak)
        "cab_wood": "#4d301e",
        "cab_wood_hi": "#664028",
        "cab_trim": "#c9a347",
        "cab_velvet": "#151b26",
        "cab_bay": "#1f2838",
        # Clock
        "clock_face": "#faf8f5",
        "clock_ring": "#8f6c28",
        "clock_tick": "#64748b",
        "clock_hand": "#1e293b",
        # Rug
        "rug_main": "#385063",
        "rug_border": "#58748a",
        "rug_accent": "#e2c482",
        # Mug
        "mug_body": "#1e293b",
        "mug_shade": "#0f172a",
        "mug_accent": "#34d399",
        "lamp_glow_op": "0.08",
    },
}


# --- 1. BESPOKE PIXEL ROOM (880x448) ---
def render_weather_window(weather: dict[str, Any], clip_id: str) -> str:
    kind = weather["kind"]
    is_day = weather["is_day"]
    hour = weather["hour"]
    is_golden = is_day and (hour in (6, 7, 17, 18))

    if not is_day:
        if kind in ("rain", "storm", "cloudy", "fog"):
            bands = ["#0b101d", "#121a2d", "#19243c", "#212f4c"]
        else:
            bands = ["#090d20", "#111938", "#1a2652", "#26366b"]
    elif kind in ("rain", "storm"):
        bands = ["#405064", "#52657c", "#667b93", "#7d92aa"]
    elif kind in ("cloudy", "fog"):
        bands = ["#768ca3", "#8ba1b7", "#a1b5c9", "#bacad9"]
    elif is_golden:
        bands = ["#4b3d75", "#9f5472", "#e27b58", "#f4bc60"]
    else:
        bands = ["#2f88e0", "#56a8f2", "#83c6fa", "#b7e0fd"]

    parts: list[str] = [f'<g clip-path="url(#{clip_id})">']
    # Full-size architectural window glass interior: x=9..55 (w=46), y=12..54 (h=42)
    for (by, bh), col in zip([(12, 11), (23, 11), (34, 10), (44, 10)], bands):
        parts.append(f'<rect x="9" y="{by}" width="46" height="{bh}" fill="{col}"/>')

    if not is_day:
        if kind not in ("storm", "rain"):
            stars = [
                (16, 15, "0s"), (25, 18, "-0.7s"), (37, 14, "-1.4s"),
                (48, 17, "-0.3s"), (43, 25, "-1.8s"), (20, 27, "-1.1s"),
                (31, 22, "-2.0s"), (50, 29, "-0.5s"),
            ]
            for sx, sy, delay in stars:
                parts.append(
                    f'<rect class="tw" style="animation-delay:{delay}" '
                    f'x="{sx}" y="{sy}" width="1" height="1" fill="#fef9c3"/>'
                )
        if kind != "storm":
            parts.append('<rect x="43" y="16" width="5" height="5" fill="#fef3c7"/>')
            parts.append('<rect x="44" y="15" width="3" height="7" fill="#fef3c7"/>')
            parts.append('<rect x="42" y="17" width="7" height="3" fill="#fef3c7"/>')
            parts.append(f'<rect x="45" y="16" width="3" height="4" fill="{bands[0]}"/>')
            parts.append(f'<rect x="46" y="15" width="3" height="3" fill="{bands[0]}"/>')
    elif kind in ("clear", "partly"):
        sun_y = 26 if is_golden else 16
        parts.append(f'<rect x="41" y="{sun_y - 1}" width="8" height="8" fill="#fef08a" opacity="0.35"/>')
        parts.append(f'<rect x="42" y="{sun_y}" width="6" height="6" fill="#fde047"/>')
        parts.append(f'<rect x="43" y="{sun_y + 1}" width="4" height="4" fill="#fef9c3"/>')

    cloud_color = "#cfd8e3" if kind in ("rain", "storm") else ("#94a3b8" if not is_day else "#ffffff")
    cloud_shade = "#9fb0c4" if kind in ("rain", "storm") else ("#64748b" if not is_day else "#dceaf7")
    if kind == "clear":
        cloud_specs = [(23, 24, "-4s")]
    elif kind == "partly":
        cloud_specs = [(19, 20, "0s"), (29, 31, "-11s")]
    else:
        cloud_specs = [(17, 18, "0s"), (25, 27, "-7s"), (32, 35, "-15s")]

    for cy, dur, delay in cloud_specs:
        parts.append(
            f'<g class="cloud" style="animation-duration:{dur}s;animation-delay:{delay}">'
            f'<rect x="10" y="{cy + 2}" width="14" height="3" fill="{cloud_shade}"/>'
            f'<rect x="11" y="{cy + 1}" width="12" height="3" fill="{cloud_color}"/>'
            f'<rect x="13" y="{cy - 1}" width="6" height="2" fill="{cloud_color}"/>'
            f'<rect x="18" y="{cy}" width="3" height="2" fill="{cloud_color}"/>'
            f"</g>"
        )

    # Coimbatore Western Ghats hills & skyline silhouette (y=44..54)
    hill_back = "#222e46" if not is_day else ("#58738f" if kind in ("rain", "storm") else "#6a91b8")
    hill_front = "#161f31" if not is_day else ("#3c5066" if kind in ("rain", "storm") else "#486888")
    parts.append(
        f'<rect x="9" y="47" width="18" height="7" fill="{hill_back}"/>'
        f'<rect x="13" y="45" width="11" height="2" fill="{hill_back}"/>'
        f'<rect x="31" y="46" width="24" height="8" fill="{hill_back}"/>'
        f'<rect x="36" y="44" width="14" height="2" fill="{hill_back}"/>'
        f'<rect x="9" y="51" width="46" height="3" fill="{hill_front}"/>'
        f'<rect x="14" y="48" width="5" height="3" fill="{hill_front}"/>'
        f'<rect x="22" y="49" width="4" height="2" fill="{hill_front}"/>'
        f'<rect x="41" y="48" width="6" height="3" fill="{hill_front}"/>'
        f'<rect x="49" y="49" width="5" height="2" fill="{hill_front}"/>'
    )
    if not is_day:
        parts.append(
            '<rect x="15" y="49" width="1" height="1" fill="#fbbf24"/>'
            '<rect x="17" y="49" width="1" height="1" fill="#fbbf24"/>'
            '<rect x="42" y="49" width="1" height="1" fill="#fde047"/>'
            '<rect x="45" y="49" width="1" height="1" fill="#fbbf24"/>'
            '<rect x="51" y="50" width="1" height="1" fill="#fde047"/>'
        )

    if kind in ("rain", "storm"):
        for rx, ry, delay in [
            (14, 10, "0s"), (20, 4, "-0.3s"), (26, 12, "-0.7s"),
            (32, 6, "-0.2s"), (39, 11, "-0.5s"), (45, 5, "-0.9s"), (51, 9, "-0.4s"),
        ]:
            parts.append(
                f'<g class="rain" style="animation-delay:{delay}">'
                f'<rect x="{rx}" y="{ry}" width="1" height="4" fill="#93c5fd" opacity="0.85"/>'
                f"</g>"
            )
    if kind == "storm":
        parts.append('<rect class="flash" x="9" y="12" width="46" height="42" fill="#e0f2fe" opacity="0"/>')
    elif kind == "fog":
        parts.append('<rect x="9" y="26" width="46" height="4" fill="#e2e8f0" opacity="0.32"/>')
        parts.append('<rect x="9" y="38" width="46" height="5" fill="#e2e8f0" opacity="0.36"/>')

    parts.append("</g>")
    return "".join(parts)


def render_watch_winder_cabinet(pal: dict[str, Any]) -> str:
    """Compact horizontal 3-watch luxury display case with all 3 watches rotating continuously in sync."""
    watches = [
        # (cx, cy, case_col, bezel_col, dial_col, strap_col, hand_col, kind)
        (676, 80, "#cbd5e1", "#047857", "#065f46", "#94a3b8", "#f8fafc", "diver"),
        (744, 80, "#eab308", "#ca8a04", "#1e3a8a", "#7c4a24", "#fde047", "dress"),
        (812, 80, "#e2e8f0", "#1e293b", "#f8fafc", "#94a3b8", "#0f172a", "panda"),
    ]

    bays_svg: list[str] = []
    for cx, cy, case_c, bezel_c, dial_c, strap_c, hand_c, wkind in watches:
        bays_svg.append(
            f'<rect x="{cx - 28}" y="{cy - 30}" width="56" height="60" rx="5" fill="{pal["cab_bay"]}" stroke="#283347" stroke-width="1"/>'
            f'<circle cx="{cx}" cy="{cy}" r="22" fill="#0b0f17" stroke="#334155" stroke-width="1.2"/>'
            f'<circle cx="{cx}" cy="{cy}" r="18.5" fill="#131926" stroke="#c9a347" stroke-opacity="0.35" stroke-width="0.9"/>'
        )
        extra_dial = ""
        if wkind == "diver":
            extra_dial = (
                f'<rect x="-1.2" y="-10.5" width="2.4" height="1.8" fill="#fde047"/>'
                f'<rect x="-0.8" y="-7.5" width="1.6" height="2" fill="#f8fafc"/>'
                f'<rect x="5.5" y="-0.8" width="2" height="1.6" fill="#f8fafc"/>'
                f'<rect x="-7.5" y="-0.8" width="2" height="1.6" fill="#f8fafc"/>'
                f'<rect x="-0.8" y="5.5" width="1.6" height="2" fill="#f8fafc"/>'
            )
        elif wkind == "dress":
            extra_dial = (
                f'<rect x="-0.7" y="-7.2" width="1.4" height="2.4" fill="#fde047"/>'
                f'<rect x="-0.7" y="4.8" width="1.4" height="2.4" fill="#fde047"/>'
                f'<rect x="4.8" y="-0.7" width="2.4" height="1.4" fill="#fde047"/>'
                f'<rect x="-7.2" y="-0.7" width="2.4" height="1.4" fill="#fde047"/>'
            )
        else:
            extra_dial = (
                f'<path d="M-9.5,-3 A10,10 0 0,1 9.5,-3" fill="none" stroke="#dc2626" stroke-width="2.2"/>'
                f'<circle cx="-3.6" cy="0.8" r="2.1" fill="#1e293b"/>'
                f'<circle cx="3.6" cy="0.8" r="2.1" fill="#1e293b"/>'
                f'<circle cx="0" cy="4.4" r="1.8" fill="#1e293b"/>'
            )

        bays_svg.append(
            f'<g transform="translate({cx}, {cy})">'
            f'<g class="watch-spin">'
            f'<rect x="-5.5" y="-16.5" width="11" height="33" rx="1.8" fill="{strap_c}"/>'
            f'<rect x="-4" y="-15" width="8" height="30" rx="1" fill="{strap_c}" opacity="0.7"/>'
            f'<rect x="-7.2" y="-11" width="14.4" height="22" rx="2.5" fill="{case_c}"/>'
            f'<rect x="9.6" y="-2" width="2.8" height="4" rx="0.8" fill="{case_c}"/>'
            f'<circle cx="0" cy="0" r="10.8" fill="{case_c}"/>'
            f'<circle cx="0" cy="0" r="9.6" fill="{bezel_c}"/>'
            f'<circle cx="0" cy="0" r="7.6" fill="{dial_c}"/>'
            f"{extra_dial}"
            f'<line x1="0" y1="0" x2="-3.6" y2="-3.2" stroke="{hand_c}" stroke-width="1.5" stroke-linecap="round"/>'
            f'<line x1="0" y1="0" x2="4.4" y2="-3.6" stroke="{hand_c}" stroke-width="1.1" stroke-linecap="round"/>'
            f'<circle cx="0" cy="0" r="1.1" fill="#c9a347"/>'
            f'<path d="M-4.8,-4 L-1.6,-6.4 L0,-4.8 L-3.2,-2.4 Z" fill="#ffffff" opacity="0.32"/>'
            f"</g></g>"
        )

    return (
        f"<g>"
        # Compact horizontal walnut cabinet shadow & frame (x=634..854, y=36..124)
        f'<rect x="638" y="40" width="218" height="88" rx="8" fill="#000000" opacity="0.28"/>'
        f'<rect x="634" y="36" width="220" height="88" rx="8" fill="{pal["cab_wood"]}" stroke="{pal["cab_wood_hi"]}" stroke-width="1.8"/>'
        f'<rect x="640" y="42" width="208" height="76" rx="5" fill="{pal["cab_velvet"]}" stroke="{pal["cab_trim"]}" stroke-opacity="0.55" stroke-width="1.1"/>'
        # Warm interior showcase LED strips
        f'<rect x="664" y="43" width="24" height="2.5" rx="1" fill="#fde68a" opacity="0.8"/>'
        f'<rect x="732" y="43" width="24" height="2.5" rx="1" fill="#fde68a" opacity="0.8"/>'
        f'<rect x="800" y="43" width="24" height="2.5" rx="1" fill="#fde68a" opacity="0.8"/>'
        f'{"".join(bays_svg)}'
        # Subtle glass front reflection
        f'<polygon points="644,45 684,45 644,104" fill="#ffffff" opacity="0.045"/>'
        f'<polygon points="704,45 720,45 670,116 656,116" fill="#ffffff" opacity="0.028"/>'
        f"</g>"
    )


def render_turntable_bonsai_shelf(pal: dict[str, Any]) -> str:
    """
    Floating walnut shelf below the compact watch case (x=634..854, y=150..248):
      - Left: Audiophile spinning vinyl turntable with brushed plinth, rotating record, tonearm & drifting musical notes
      - Right: Sculpted miniature Japanese bonsai tree in a matte ceramic tray
    """
    return (
        f"<g>"
        # Warm under-shelf ambient LED glow
        f'<rect x="644" y="238" width="200" height="10" rx="4" fill="{pal["led_glow"]}" opacity="{pal["led_op"]}"/>'
        # Floating walnut shelf plank & shadow
        f'<rect x="638" y="232" width="218" height="11" rx="2.5" fill="#000000" opacity="0.28"/>'
        f'<rect x="634" y="226" width="220" height="9" rx="2" fill="{pal["desk_top"]}"/>'
        f'<rect x="634" y="233" width="220" height="3" rx="1" fill="{pal["desk_edge"]}"/>'
        f'<rect x="646" y="235" width="196" height="1.5" fill="{pal["led_glow"]}" opacity="0.55"/>'

        # === LEFT: AUDIOPHILE VINYL TURNTABLE (x=646..762, y=184..226) ===
        f'<g>'
        # Turntable feet
        f'<rect x="652" y="223" width="9" height="3" rx="1" fill="#1e293b"/>'
        f'<rect x="745" y="223" width="9" height="3" rx="1" fill="#1e293b"/>'
        # Rich dark walnut & matte black turntable plinth
        f'<rect x="646" y="206" width="114" height="18" rx="3" fill="{pal["cab_wood"]}" stroke="{pal["cab_wood_hi"]}" stroke-width="1.2"/>'
        f'<rect x="648" y="208" width="110" height="6" rx="1.5" fill="#141923"/>'
        # Tiny power LED & brass speed knob on front plinth
        f'<circle cx="656" cy="218" r="2" fill="{pal["accent_green"]}"/>'
        f'<circle cx="748" cy="218" r="3" fill="{pal["cab_trim"]}" stroke="#785c1b" stroke-width="0.7"/>'
        # Subtle dust-cover back panel & brushed aluminum deck perspective
        f'<rect x="652" y="158" width="102" height="48" rx="3" fill="#0d111a" fill-opacity="0.22" stroke="#94a3b8" stroke-opacity="0.25" stroke-width="1"/>'
        # Top-view tilted platter display inside turntable showcase (or elevated deck)
        # Wait: sleek front-elevated 3/4 view spinning vinyl disc!
        f'<g transform="translate(696, 184)">'
        # Metallic platter rim
        f'<circle cx="0" cy="0" r="25" fill="#94a3b8" stroke="#475569" stroke-width="1.2"/>'
        # Continuously spinning vinyl record!
        f'<g class="vinyl-spin">'
        f'<circle cx="0" cy="0" r="23" fill="#0f131b"/>'
        f'<circle cx="0" cy="0" r="19" fill="none" stroke="#1f2735" stroke-width="0.8"/>'
        f'<circle cx="0" cy="0" r="15" fill="none" stroke="#1f2735" stroke-width="0.8"/>'
        f'<circle cx="0" cy="0" r="11" fill="none" stroke="#263042" stroke-width="0.8"/>'
        # Vinyl groove light sheen arcs (makes rotation clearly visible!)
        f'<path d="M-16,-12 A20,20 0 0,1 -6,-19" fill="none" stroke="#64748b" stroke-opacity="0.55" stroke-width="2" stroke-linecap="round"/>'
        f'<path d="M16,12 A20,20 0 0,1 6,19" fill="none" stroke="#64748b" stroke-opacity="0.45" stroke-width="2" stroke-linecap="round"/>'
        # Warm crimson & gold record center label
        f'<circle cx="0" cy="0" r="7.5" fill="#b91c1c" stroke="{pal["cab_trim"]}" stroke-width="1"/>'
        f'<path d="M-4,0 A4,4 0 0,1 4,0" fill="none" stroke="#fde68a" stroke-width="1.2"/>'
        f'<circle cx="0" cy="0" r="1.8" fill="#e2e8f0"/>'
        f"</g>"
        # Brushed aluminum tonearm pivot & stylus arm resting on record
        f'<circle cx="38" cy="-16" r="5" fill="#cbd5e1" stroke="#64748b" stroke-width="1"/>'
        f'<circle cx="38" cy="-16" r="2" fill="#334155"/>'
        f'<path d="M38,-16 L29,5 L19,9" fill="none" stroke="#e2e8f0" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<rect x="16" y="7.5" width="5" height="3.2" rx="0.8" transform="rotate(-22 18 9)" fill="{pal["cab_trim"]}"/>'
        f"</g>"
        # Soft floating musical notes rising from the spinning vinyl
        f'<g class="note-float" style="animation-delay:0s">'
        f'<text x="668" y="152" font-family="ui-sans-serif,system-ui,sans-serif" font-size="11" fill="{pal["cab_trim"]}">♪</text>'
        f"</g>"
        f'<g class="note-float" style="animation-delay:-1.9s">'
        f'<text x="722" y="148" font-family="ui-sans-serif,system-ui,sans-serif" font-size="10" fill="{pal["accent_cyan"]}">♫</text>'
        f"</g>"
        f"</g>"

        # === RIGHT: MINIATURE JAPANESE BONSAI TREE (x=778..846, y=156..226) ===
        f'<g>'
        # Matte ceramic bonsai tray pot
        f'<path d="M784,213 L840,213 L835,225 L789,225 Z" fill="#1e293b" stroke="#475569" stroke-width="1"/>'
        f'<rect x="782" y="211" width="60" height="3.5" rx="1.2" fill="#334155"/>'
        f'<rect x="790" y="224" width="6" height="2" fill="#0f172a"/>'
        f'<rect x="828" y="224" width="6" height="2" fill="#0f172a"/>'
        # Moss bed on soil
        f'<ellipse cx="812" cy="211" rx="22" ry="3.5" fill="#15803d"/>'
        # Sculpted gently swaying bonsai tree
        f'<g class="bonsai-sway">'
        # Gnarled curving bonsai trunk & branches
        f'<path d="M812,211 C811,201 800,197 803,187 C805,179 816,177 814,168" fill="none" stroke="#5c3d28" stroke-width="6" stroke-linecap="round"/>'
        f'<path d="M811,210 C810,201 801,197 804,188" fill="none" stroke="#7c5439" stroke-width="2" stroke-linecap="round"/>'
        f'<path d="M803,190 C795,187 791,184 789,181" fill="none" stroke="#5c3d28" stroke-width="3.2" stroke-linecap="round"/>'
        f'<path d="M811,179 C820,178 826,175 831,172" fill="none" stroke="#5c3d28" stroke-width="3.2" stroke-linecap="round"/>'
        # Lush sculpted emerald foliage pads (3 layered cloud pads)
        # Left pad
        f'<ellipse cx="788" cy="179" rx="14" ry="7" fill="#15803d"/>'
        f'<ellipse cx="787" cy="177" rx="11" ry="5" fill="#16a34a"/>'
        f'<ellipse cx="785" cy="175" rx="7" ry="3" fill="#22c55e"/>'
        # Right pad
        f'<ellipse cx="831" cy="171" rx="14" ry="7" fill="#15803d"/>'
        f'<ellipse cx="830" cy="169" rx="11" ry="5" fill="#16a34a"/>'
        f'<ellipse cx="829" cy="167" rx="7" ry="3" fill="#22c55e"/>'
        # Crown top pad
        f'<ellipse cx="812" cy="163" rx="17" ry="8.5" fill="#15803d"/>'
        f'<ellipse cx="811" cy="160.5" rx="13.5" ry="6" fill="#16a34a"/>'
        f'<ellipse cx="809" cy="158.5" rx="8.5" ry="3.5" fill="#4ade80"/>'
        f"</g>"
        f"</g>"
        f"</g>"
    )


def render_arc_reactor_and_conduits(pal: dict[str, Any]) -> str:
    """
    Stark-style Iron Man Arc Reactor mounted in the walnut wall (cx=336, cy=68)
    with recessed titanium power conduits and flowing cyan energy pulses powering
    the Apple Mac, weather plaque, 3-watch showcase, vinyl turntable, and desk bus.
    """
    cx, cy = 336, 68
    gid = pal["card_bg"].lstrip("#")

    # 10 iconic radial copper induction coils around the luminous palladium ring
    coils: list[str] = []
    for i in range(10):
        ang = i * 36
        coils.append(
            f'<g transform="translate({cx},{cy}) rotate({ang})">'
            f'<rect x="-2.4" y="-23.5" width="4.8" height="7.5" rx="0.8" fill="#b45309" stroke="#78350f" stroke-width="0.6"/>'
            f'<line x1="-2.2" y1="-21.5" x2="2.2" y2="-21.5" stroke="#f59e0b" stroke-width="0.7"/>'
            f'<line x1="-2.2" y1="-19.5" x2="2.2" y2="-19.5" stroke="#f59e0b" stroke-width="0.7"/>'
            f'<line x1="-2.2" y1="-17.5" x2="2.2" y2="-17.5" stroke="#f59e0b" stroke-width="0.7"/>'
            f"</g>"
        )

    # Architectural 90-degree power conduit paths flowing OUTWARD from the Arc Reactor
    conduit_paths = [
        # 1. Straight down into Apple Mac display
        "M336,98 L336,124",
        # 2. Right into electronic HUD status display
        "M366,68 L404,68",
        # 3. Right & along ceiling cornice straight into 3-Watch Showcase
        "M366,68 L388,68 L388,21 L744,21 L744,36",
        # 4. Watch Showcase down into spinning Vinyl Turntable
        "M696,124 L696,158",
        # 5. Left to acoustic wall seam & down to desk lamp bus
        "M306,68 L270,68 L270,298 L254,298",
    ]

    conduits_svg: list[str] = []
    for idx, d in enumerate(conduit_paths):
        delay = f"-{idx * 0.45:.2f}s"
        # Recessed dark titanium track
        conduits_svg.append(
            f'<path d="{d}" fill="none" stroke="#18202c" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="#334155" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
            # Faint steady cyan power bus
            f'<path d="{d}" fill="none" stroke="#0891b2" stroke-opacity="0.75" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>'
            # Animated traveling plasma energy pulses flowing outward!
            f'<path class="energy-flow" style="animation-delay:{delay}" d="{d}" fill="none" stroke="#a5f3fc" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="10 38"/>'
        )

    # Crisp glowing cyan power junction nodes at key corners & entry ports
    nodes = [
        (336, 124), (388, 68), (404, 68), (388, 21),
        (744, 21), (744, 36), (696, 124), (696, 158),
        (270, 68), (270, 298),
    ]
    nodes_svg = "".join(
        f'<circle cx="{nx}" cy="{ny}" r="2.6" fill="#0e1726" stroke="#22d3ee" stroke-width="1"/>'
        f'<circle class="arc-node" cx="{nx}" cy="{ny}" r="1.2" fill="#e0f2fe"/>'
        for nx, ny in nodes
    )

    return (
        f"<g>"
        f"<defs>"
        f'<radialGradient id="arc-halo-{gid}">'
        f'<stop offset="0%" stop-color="#a5f3fc" stop-opacity="0.55"/>'
        f'<stop offset="38%" stop-color="#22d3ee" stop-opacity="0.24"/>'
        f'<stop offset="72%" stop-color="#0891b2" stop-opacity="0.08"/>'
        f'<stop offset="100%" stop-color="#0891b2" stop-opacity="0"/>'
        f"</radialGradient>"
        f'<radialGradient id="arc-core-{gid}">'
        f'<stop offset="0%" stop-color="#ffffff"/>'
        f'<stop offset="45%" stop-color="#a5f3fc"/>'
        f'<stop offset="80%" stop-color="#22d3ee"/>'
        f'<stop offset="100%" stop-color="#0891b2"/>'
        f"</radialGradient>"
        f"</defs>"

        # === ANIMATED POWER CONDUITS DISTRIBUTING ENERGY ACROSS THE ROOM ===
        f'{"".join(conduits_svg)}'
        f"{nodes_svg}"

        # === STARK ARC REACTOR WALL UNIT (cx=336, cy=68) ===
        # Feathered cyan ambient glow lighting up the surrounding walnut slats
        f'<circle class="arc-halo-pulse" cx="{cx}" cy="{cy}" r="54" fill="url(#arc-halo-{gid})"/>'
        # Drop shadow & recessed brushed-titanium outer bezel ring
        f'<circle cx="{cx + 2}" cy="{cy + 3}" r="30.5" fill="#000000" opacity="0.38"/>'
        f'<circle cx="{cx}" cy="{cy}" r="30" fill="#1e2636" stroke="#475569" stroke-width="1.8"/>'
        f'<circle cx="{cx}" cy="{cy}" r="26.5" fill="#0b111c" stroke="#64748b" stroke-width="1"/>'
        # 4 titanium mounting bolts on outer bezel
        f'<circle cx="{cx - 20}" cy="{cy - 20}" r="1.4" fill="#94a3b8"/>'
        f'<circle cx="{cx + 20}" cy="{cy - 20}" r="1.4" fill="#94a3b8"/>'
        f'<circle cx="{cx - 20}" cy="{cy + 20}" r="1.4" fill="#94a3b8"/>'
        f'<circle cx="{cx + 20}" cy="{cy + 20}" r="1.4" fill="#94a3b8"/>'

        # Luminous outer cyan palladium plasma ring (dims softly and blooms like a firefly!)
        f'<circle cx="{cx}" cy="{cy}" r="20" fill="none" stroke="#0e7490" stroke-width="5.2" opacity="0.45"/>'
        f'<circle class="arc-core-pulse" cx="{cx}" cy="{cy}" r="20" fill="none" stroke="#67e8f9" stroke-width="4.6"/>'
        f'<circle class="arc-spark" cx="{cx}" cy="{cy}" r="20" fill="none" stroke="#ecfeff" stroke-width="1.6"/>'

        # 10 iconic radial copper induction coils
        f'{"".join(coils)}'

        # Inner mechanical titanium retainer ring & subtle rotating energy iris
        f'<circle cx="{cx}" cy="{cy}" r="14" fill="#0c1524" stroke="#475569" stroke-width="1.3"/>'
        f'<g transform="translate({cx},{cy})">'
        f'<g class="arc-spin">'
        f'<circle cx="0" cy="0" r="11" fill="none" stroke="#22d3ee" stroke-width="1.4" stroke-dasharray="6 5.5"/>'
        f'<polygon points="0,-9.5 8.2,4.8 -8.2,4.8" fill="none" stroke="#67e8f9" stroke-opacity="0.7" stroke-width="1.1"/>'
        f"</g>"
        f"</g>"

        # Brilliant pulsing white-cyan Arc Reactor center core (dim resting ember -> luminous bloom -> soft fade)
        f'<circle cx="{cx}" cy="{cy}" r="8.2" fill="#0e4f63"/>'
        f'<circle class="arc-core-pulse" cx="{cx}" cy="{cy}" r="8.4" fill="url(#arc-core-{gid})"/>'
        f'<circle class="arc-spark" cx="{cx}" cy="{cy}" r="4.6" fill="#ffffff"/>'
        # Subtle glass dome reflection glint
        f'<path d="M{cx - 12},{cy - 10} A16,16 0 0,1 {cx + 4},{cy - 15}" fill="none" stroke="#ffffff" stroke-opacity="0.4" stroke-width="1.6" stroke-linecap="round"/>'
        f"</g>"
    )


def render_windowsill_owl(is_day: bool) -> str:
    """
    Sculpted tawny owl perched right on the wooden window sill (sill top at y=228, x=16..240).
      - Daytime (is_day=True):  Peacefully sleeping — closed crescent eyes, gentle breathing & soft z.
      - Nighttime (is_day=False): Wide awake & active — luminous amber eyes blinking & glancing,
                                  curious owl head-tilt & subtle wing ruffle against the moonlit window!
    """
    # Anchor owl at (190, 228) on the right side of the window sill, cleanly scaled to 0.66
    px = 744  # internal local coordinates centered at (744, 384) -> translated onto (190, 228)
    tail = (
        f"<g>"
        f'<path d="M{px - 12},384 L{px - 7},403 L{px},399 L{px + 7},403 L{px + 12},384 Z" fill="#4a3328"/>'
        f'<line x1="{px - 5}" y1="386" x2="{px - 5}" y2="400" stroke="#36241b" stroke-width="1.2"/>'
        f'<line x1="{px}" y1="386" x2="{px}" y2="398" stroke="#36241b" stroke-width="1.2"/>'
        f'<line x1="{px + 5}" y1="386" x2="{px + 5}" y2="400" stroke="#36241b" stroke-width="1.2"/>'
        f"</g>"
    )
    talons = (
        f'<g fill="#d97706" stroke="#92400e" stroke-width="0.8">'
        f'<rect x="{px - 14}" y="378" width="4.2" height="9" rx="2"/>'
        f'<rect x="{px - 9}" y="379" width="4.2" height="9" rx="2"/>'
        f'<rect x="{px + 5}" y="379" width="4.2" height="9" rx="2"/>'
        f'<rect x="{px + 10}" y="378" width="4.2" height="9" rx="2"/>'
        f"</g>"
    )

    wings_cls_l = "owl-wing-l" if not is_day else ""
    wings_cls_r = "owl-wing-r" if not is_day else ""
    body_cls = "owl-breathe" if is_day else "owl-alert"

    body = (
        f'<g class="{body_cls}">'
        f'<g class="{wings_cls_l}">'
        f'<path d="M{px - 18},324 C{px - 36},334 {px - 35},366 {px - 17},382 C{px - 11},374 {px - 11},346 {px - 18},324 Z" fill="#5c4033" stroke="#3e2a21" stroke-width="1.3"/>'
        f'<path d="M{px - 28},344 Q{px - 22},348 {px - 16},345" fill="none" stroke="#8c6854" stroke-width="1.5" stroke-linecap="round"/>'
        f'<path d="M{px - 29},356 Q{px - 22},360 {px - 16},357" fill="none" stroke="#8c6854" stroke-width="1.5" stroke-linecap="round"/>'
        f'<path d="M{px - 26},368 Q{px - 21},371 {px - 16},368" fill="none" stroke="#8c6854" stroke-width="1.5" stroke-linecap="round"/>'
        f"</g>"
        f'<g class="{wings_cls_r}">'
        f'<path d="M{px + 18},324 C{px + 36},334 {px + 35},366 {px + 17},382 C{px + 11},374 {px + 11},346 {px + 18},324 Z" fill="#5c4033" stroke="#3e2a21" stroke-width="1.3"/>'
        f'<path d="M{px + 16},345 Q{px + 22},348 {px + 28},344" fill="none" stroke="#8c6854" stroke-width="1.5" stroke-linecap="round"/>'
        f'<path d="M{px + 16},357 Q{px + 22},360 {px + 29},356" fill="none" stroke="#8c6854" stroke-width="1.5" stroke-linecap="round"/>'
        f'<path d="M{px + 16},368 Q{px + 21},371 {px + 26},368" fill="none" stroke="#8c6854" stroke-width="1.5" stroke-linecap="round"/>'
        f"</g>"
        f'<ellipse cx="{px}" cy="354" rx="22" ry="29" fill="#efe2cc"/>'
        f'<ellipse cx="{px}" cy="356" rx="18" ry="24" fill="#f7eedc"/>'
        f'<g fill="none" stroke="#b69b7a" stroke-width="1.4" stroke-linecap="round">'
        f'<path d="M{px - 12},342 Q{px - 8},346 {px - 4},342"/><path d="M{px + 4},342 Q{px + 8},346 {px + 12},342"/>'
        f'<path d="M{px - 15},352 Q{px - 10},356 {px - 5},352"/><path d="M{px - 3},353 Q{px},357 {px + 3},353"/><path d="M{px + 5},352 Q{px + 10},356 {px + 15},352"/>'
        f'<path d="M{px - 12},363 Q{px - 7},367 {px - 2},363"/><path d="M{px + 2},363 Q{px + 7},367 {px + 12},363"/>'
        f'<path d="M{px - 6},372 Q{px},376 {px + 6},372"/>'
        f"</g>"
        f"</g>"
    )

    head_cls = "owl-head-sleep" if is_day else "owl-head-active"
    if is_day:
        eyes = (
            f'<path d="M{px - 14},312 Q{px - 9},317 {px - 4},312" fill="none" stroke="#3e2a21" stroke-width="2.4" stroke-linecap="round"/>'
            f'<path d="M{px + 4},312 Q{px + 9},317 {px + 14},312" fill="none" stroke="#3e2a21" stroke-width="2.4" stroke-linecap="round"/>'
        )
        zzz = (
            f'<g class="zzz" style="animation-delay:0s">'
            f'<text x="{px + 24}" y="294" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13" font-weight="800" fill="#f8fafc">z</text>'
            f"</g>"
            f'<g class="zzz" style="animation-delay:-1.4s">'
            f'<text x="{px + 34}" y="278" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="16" font-weight="800" fill="#cbd5e1">Z</text>'
            f"</g>"
        )
    else:
        eyes = (
            f'<g class="owl-blink">'
            f'<circle cx="{px - 9.5}" cy="312" r="7" fill="#1e1712"/>'
            f'<circle cx="{px - 9.5}" cy="312" r="5.8" fill="#f59e0b"/>'
            f'<circle cx="{px - 9.5}" cy="312" r="3.5" fill="#fbbf24"/>'
            f'<g class="owl-glance">'
            f'<circle cx="{px - 9.5}" cy="312" r="2.8" fill="#0f172a"/>'
            f'<circle cx="{px - 10.8}" cy="310.4" r="1.2" fill="#ffffff"/>'
            f"</g>"
            f'<circle cx="{px + 9.5}" cy="312" r="7" fill="#1e1712"/>'
            f'<circle cx="{px + 9.5}" cy="312" r="5.8" fill="#f59e0b"/>'
            f'<circle cx="{px + 9.5}" cy="312" r="3.5" fill="#fbbf24"/>'
            f'<g class="owl-glance">'
            f'<circle cx="{px + 9.5}" cy="312" r="2.8" fill="#0f172a"/>'
            f'<circle cx="{px + 8.2}" cy="310.4" r="1.2" fill="#ffffff"/>'
            f"</g>"
            f"</g>"
        )
        zzz = ""

    head = (
        f'<g class="{head_cls}">'
        f'<path d="M{px - 22},301 L{px - 28},283 L{px - 11},294 Z" fill="#5c4033" stroke="#3e2a21" stroke-width="1.2"/>'
        f'<path d="M{px - 22},298 L{px - 25},287 L{px - 15},294 Z" fill="#8c6854"/>'
        f'<path d="M{px + 22},301 L{px + 28},283 L{px + 11},294 Z" fill="#5c4033" stroke="#3e2a21" stroke-width="1.2"/>'
        f'<path d="M{px + 22},298 L{px + 25},287 L{px + 15},294 Z" fill="#8c6854"/>'
        f'<ellipse cx="{px}" cy="312" rx="25" ry="20" fill="#6b4c3b" stroke="#3e2a21" stroke-width="1.3"/>'
        f'<path d="M{px},305 C{px - 5},296 {px - 22},298 {px - 21},313 C{px - 20},325 {px - 6},327 {px},330 C{px + 6},327 {px + 20},325 {px + 21},313 C{px + 22},298 {px + 5},296 {px},305 Z" fill="#faf3e3" stroke="#9d7b60" stroke-width="1.2"/>'
        f'<path d="M{px - 14},301 L{px},308 L{px + 14},301" fill="none" stroke="#5c4033" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        f"{eyes}"
        f'<path d="M{px - 3.5},317 L{px + 3.5},317 L{px},325 Z" fill="#f59e0b" stroke="#b45309" stroke-width="0.9" stroke-linejoin="round"/>'
        f'<path d="M{px - 1.5},318 L{px + 1.5},318 L{px},322 Z" fill="#fde047"/>'
        f"</g>"
    )

    # Translate internal perch point (744, 384) cleanly onto full-size window sill right side (190, 228) at 0.66 scale
    return (
        f'<g transform="translate(190, 228) scale(0.66) translate(-744, -384)">'
        f'<ellipse cx="{px}" cy="387" rx="26" ry="4" fill="#000000" opacity="0.24"/>'
        f"{tail}{body}{talons}{head}{zzz}"
        f"</g>"
    )


def render_electronic_hud_display(
    profile: dict[str, Any],
    weather: dict[str, Any],
    pal: dict[str, Any],
) -> str:
    """
    Animated Stark-inspired electronic OLED telemetry display (x=404..596, y=38..90):
      - Brushed titanium housing with glowing cyan corner brackets and glass scanlines
      - Animated horizontal holographic scanner sweep across the display
      - Live blinking status dot + 4 animated telemetry equalizer bars
      - Crisp luminous @KodeWithKeshav handle + live Coimbatore temperature & weather readout
    """
    gid = pal["card_bg"].lstrip("#")
    clip_hud = f"hud-disp-clip-{gid}"
    weather_line = f'{weather["city"].upper()} · {weather["temp_c"]}°C · {weather["label"].upper()}'

    # Faint OLED horizontal scanlines
    scanlines = "".join(
        f'<line x1="408" y1="{sy}" x2="592" y2="{sy}" stroke="#22d3ee" stroke-opacity="0.06" stroke-width="1"/>'
        for sy in range(43, 87, 4)
    )

    return (
        f"<g>"
        f"<defs>"
        f'<clipPath id="{clip_hud}"><rect x="408" y="42" width="184" height="44" rx="4"/></clipPath>'
        f'<linearGradient id="hud-sweep-{gid}" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="#22d3ee" stop-opacity="0"/>'
        f'<stop offset="50%" stop-color="#67e8f9" stop-opacity="0.28"/>'
        f'<stop offset="100%" stop-color="#22d3ee" stop-opacity="0"/>'
        f"</linearGradient>"
        f"</defs>"
        # Drop shadow & brushed dark titanium bezel
        f'<rect x="406" y="41" width="192" height="52" rx="7" fill="#000000" opacity="0.34"/>'
        f'<rect x="404" y="38" width="192" height="52" rx="7" fill="#18202e" stroke="#3b4963" stroke-width="1.4"/>'
        # Corner cyan HUD frame accents
        f'<path d="M406,48 L406,40 L414,40 M586,40 L594,40 L594,48 M406,80 L406,88 L414,88 M586,88 L594,88 L594,80" fill="none" stroke="#22d3ee" stroke-width="1.4" stroke-linecap="round"/>'
        # Dark OLED visor panel
        f'<rect x="408" y="42" width="184" height="44" rx="4" fill="#060d17" stroke="#0e7490" stroke-width="0.9"/>'
        f'<g clip-path="url(#{clip_hud})">'
        f"{scanlines}"
        # Animated holographic horizontal scanner sweep!
        f'<rect class="hud-scan" x="370" y="42" width="44" height="44" fill="url(#hud-sweep-{gid})"/>'
        # Top telemetry header strip: live pulsing green/cyan dot + mini telemetry equalizer bars
        f'<circle class="hud-dot" cx="417" cy="51" r="2.3" fill="#34d399"/>'
        f'<text x="424" y="53.5" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="6.2" font-weight="700" fill="#22d3ee" letter-spacing="0.9">ONLINE</text>'
        # 4 animated mini telemetry equalizer bars (top-right)
        f'<rect class="eq1" x="567" y="47" width="2.5" height="8" rx="0.8" fill="#22d3ee"/>'
        f'<rect class="eq2" x="572" y="47" width="2.5" height="8" rx="0.8" fill="#34d399"/>'
        f'<rect class="eq3" x="577" y="47" width="2.5" height="8" rx="0.8" fill="#22d3ee"/>'
        f'<rect class="eq4" x="582" y="47" width="2.5" height="8" rx="0.8" fill="#67e8f9"/>'
        # Crisp luminous @KodeWithKeshav readout
        f'<text x="500" y="66.5" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" font-weight="800" fill="#ecfeff" text-anchor="middle" letter-spacing="1.1">@{esc(profile["login"])}</text>'
        # Live Coimbatore temperature & weather readout (generous margins for any weather string)
        f'<text x="500" y="80" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="7.4" font-weight="700" fill="#38bdf8" text-anchor="middle" letter-spacing="0.4">{esc(weather_line)}</text>'
        # Subtle glass visor sheen
        f'<polygon points="408,42 444,42 408,74" fill="#ffffff" opacity="0.045"/>'
        f"</g>"
        f"</g>"
    )


def render_ironman_credenza(pal: dict[str, Any]) -> str:
    """
    Mid-Century Fluted Walnut Collector's Credenza beneath the full-size window
    (SVG coords x=32..214, y=248..404) showcasing ONLY a realistic sculpted
    Iron Man helmet (Mark III/VII titanium-gold & candy-crimson armor) with
    luminous glowing arc-white/cyan eyes on a sleek matte-obsidian display base.
    """
    gid = pal["card_bg"].lstrip("#")
    return (
        f"<g>"
        f"<defs>"
        # Candy-crimson automotive clear-coat armor metallic gradients
        f'<linearGradient id="im-red-{gid}" x1="0.18" y1="0.06" x2="0.88" y2="0.96">'
        f'<stop offset="0%" stop-color="#ef4444"/>'
        f'<stop offset="22%" stop-color="#c81e1e"/>'
        f'<stop offset="56%" stop-color="#991b1b"/>'
        f'<stop offset="86%" stop-color="#6b1014"/>'
        f'<stop offset="100%" stop-color="#450a0a"/>'
        f"</linearGradient>"
        f'<linearGradient id="im-red-dome-{gid}" x1="0.28" y1="0.0" x2="0.72" y2="1.0">'
        f'<stop offset="0%" stop-color="#f87171"/>'
        f'<stop offset="18%" stop-color="#dc2626"/>'
        f'<stop offset="58%" stop-color="#991b1b"/>'
        f'<stop offset="100%" stop-color="#5c0d11"/>'
        f"</linearGradient>"
        f'<linearGradient id="im-red-side-{gid}" x1="0.0" y1="0.1" x2="1.0" y2="0.9">'
        f'<stop offset="0%" stop-color="#5c0d11"/>'
        f'<stop offset="48%" stop-color="#8b151a"/>'
        f'<stop offset="100%" stop-color="#450a0a"/>'
        f"</linearGradient>"
        # Sculpted brushed titanium-gold alloy faceplate gradients
        f'<linearGradient id="im-gold-{gid}" x1="0.2" y1="0.05" x2="0.84" y2="0.95">'
        f'<stop offset="0%" stop-color="#fef08a"/>'
        f'<stop offset="18%" stop-color="#e5b94c"/>'
        f'<stop offset="48%" stop-color="#c99324"/>'
        f'<stop offset="78%" stop-color="#9a6711"/>'
        f'<stop offset="100%" stop-color="#6e4409"/>'
        f"</linearGradient>"
        f'<linearGradient id="im-gold-hi-{gid}" x1="0.25" y1="0.0" x2="0.75" y2="1.0">'
        f'<stop offset="0%" stop-color="#fef9c3"/>'
        f'<stop offset="40%" stop-color="#eab949"/>'
        f'<stop offset="100%" stop-color="#a87316"/>'
        f"</linearGradient>"
        f'<linearGradient id="im-gold-sh-{gid}" x1="0.0" y1="0.0" x2="1.0" y2="1.0">'
        f'<stop offset="0%" stop-color="#8f5c0e"/>'
        f'<stop offset="55%" stop-color="#b57d1a"/>'
        f'<stop offset="100%" stop-color="#653d08"/>'
        f"</linearGradient>"
        # Luminous arc-reactor white/cyan eye light bloom
        f'<radialGradient id="im-eye-aura-{gid}">'
        f'<stop offset="0%" stop-color="#ffffff" stop-opacity="1"/>'
        f'<stop offset="26%" stop-color="#e0f2fe" stop-opacity="0.88"/>'
        f'<stop offset="52%" stop-color="#38bdf8" stop-opacity="0.48"/>'
        f'<stop offset="78%" stop-color="#0ea5e9" stop-opacity="0.16"/>'
        f'<stop offset="100%" stop-color="#0284c7" stop-opacity="0"/>'
        f"</radialGradient>"
        f'<radialGradient id="im-room-cast-{gid}">'
        f'<stop offset="0%" stop-color="#bae6fd" stop-opacity="0.34"/>'
        f'<stop offset="48%" stop-color="#38bdf8" stop-opacity="0.12"/>'
        f'<stop offset="100%" stop-color="#0284c7" stop-opacity="0"/>'
        f"</radialGradient>"
        f"</defs>"

        # Floor shadow beneath credenza
        f'<ellipse cx="122" cy="402" rx="90" ry="6" fill="#000000" opacity="0.30"/>'

        # === MID-CENTURY FLUTED WALNUT CREDENZA (x=36..208, y=330..400) ===
        f"<g>"
        # Tapered angled walnut legs with brushed-brass ferrules
        f'<polygon points="48,384 55,384 49,400 44,400" fill="{pal["cab_wood"]}"/>'
        f'<polygon points="45,395 50.8,395 49,400 44,400" fill="{pal["cab_trim"]}"/>'
        f'<polygon points="189,384 196,384 200,400 195,400" fill="{pal["cab_wood"]}"/>'
        f'<polygon points="193.2,395 199,395 200,400 195,400" fill="{pal["cab_trim"]}"/>'
        # Main walnut cabinet body & chamfered top slab
        f'<rect x="36" y="330" width="172" height="55" rx="4" fill="{pal["cab_wood"]}" stroke="{pal["cab_wood_hi"]}" stroke-width="1.6"/>'
        f'<rect x="34" y="328" width="176" height="6" rx="2" fill="{pal["desk_top"]}" stroke="{pal["cab_wood_hi"]}" stroke-width="0.8"/>'
        # Fluted cabinet doors
        f'<rect x="42" y="338" width="77" height="41" rx="2" fill="{pal["desk_edge"]}" stroke="{pal["cab_wood_hi"]}" stroke-width="0.9"/>'
        f'<rect x="125" y="338" width="77" height="41" rx="2" fill="{pal["desk_edge"]}" stroke="{pal["cab_wood_hi"]}" stroke-width="0.9"/>'
        + "".join(
            f'<line x1="{fx}" y1="340" x2="{fx}" y2="377" stroke="{pal["cab_wood"]}" stroke-width="1.6"/>'
            for fx in list(range(48, 114, 7)) + list(range(131, 197, 7))
        )
        + f'<circle cx="111" cy="358.5" r="2.6" fill="{pal["cab_trim"]}" stroke="#785c1b" stroke-width="0.6"/>'
        f'<circle cx="133" cy="358.5" r="2.6" fill="{pal["cab_trim"]}" stroke="#785c1b" stroke-width="0.6"/>'
        f"</g>"

        # === CENTERPIECE ON TABLE: REALISTIC IRON MAN HELMET WITH GLOWING EYES (cx=122, y=250..328) ===
        f"<g>"
        # Soft ambient cyan eye-light wash on wall/credenza around the helmet
        f'<ellipse class="im-eye-halo" cx="122" cy="288" rx="44" ry="26" fill="url(#im-room-cast-{gid})"/>'
        # Contact shadow on walnut tabletop
        f'<ellipse cx="122" cy="327.5" rx="34" ry="3.8" fill="#000000" opacity="0.45"/>'

        # Sleek matte-obsidian & brushed-titanium collector display plinth
        f'<path d="M95,327 L99,321.5 L145,321.5 L149,327 Z" fill="#151b26" stroke="#334155" stroke-width="0.9"/>'
        f'<rect x="94" y="326" width="56" height="2.4" rx="1" fill="#0b0f17" stroke="#475569" stroke-width="0.5"/>'
        f'<rect class="im-eye-core" x="108" y="324.2" width="28" height="1.1" rx="0.5" fill="#38bdf8" opacity="0.8"/>'

        # Dark hollow mechanical neck undersuit ring beneath jaw
        f'<path d="M104,316 L106,322 L138,322 L140,316 Z" fill="#0d121b" stroke="#263042" stroke-width="0.7"/>'
        f'<line x1="112" y1="318" x2="112" y2="322" stroke="#1e293b" stroke-width="1.1"/>'
        f'<line x1="122" y1="318" x2="122" y2="322" stroke="#1e293b" stroke-width="1.1"/>'
        f'<line x1="132" y1="318" x2="132" y2="322" stroke="#1e293b" stroke-width="1.1"/>'

        # Mechanical ear-hinge pods & titanium jaw pivots (left & right)
        f'<path d="M93.5,281 C91.2,283 91.2,296 94.2,299.5 L98.5,298 L98.5,282 Z" fill="url(#im-red-side-{gid})" stroke="#3b080a" stroke-width="0.8"/>'
        f'<ellipse cx="94.5" cy="290.5" rx="2.3" ry="5.5" fill="#94a3b8" stroke="#334155" stroke-width="0.7"/>'
        f'<ellipse cx="94.5" cy="290.5" rx="1.1" ry="2.7" fill="#d4af37"/>'
        f'<path d="M150.5,281 C152.8,283 152.8,296 149.8,299.5 L145.5,298 L145.5,282 Z" fill="url(#im-red-side-{gid})" stroke="#3b080a" stroke-width="0.8"/>'
        f'<ellipse cx="149.5" cy="290.5" rx="2.3" ry="5.5" fill="#64748b" stroke="#1e293b" stroke-width="0.7"/>'
        f'<ellipse cx="149.5" cy="290.5" rx="1.1" ry="2.7" fill="#b47814"/>'

        # Main sculpted candy-crimson armor helmet shell (cranium + armored cheeks + jaw)
        f'<path d="M122,251.5 '
        f'C137.5,251.5 147.8,261.5 149.2,276.5 '
        f'L149.5,292 C149.4,299.5 146.4,307 141.5,312.5 '
        f'L133.5,319.2 C130.2,321 126.5,321.8 122,321.8 '
        f'C117.5,321.8 113.8,321 110.5,319.2 '
        f'L102.5,312.5 C97.6,307 94.6,299.5 94.5,292 '
        f'L94.8,276.5 C96.2,261.5 106.5,251.5 122,251.5 Z" '
        f'fill="url(#im-red-{gid})" stroke="#3b0709" stroke-width="1.15"/>'

        # Sculpted upper cranium dome shading & recessed center crest ridge
        f'<path d="M97.2,268.5 C101.5,256.8 110.8,252.2 122,252.2 C133.2,252.2 142.5,256.8 146.8,268.5 '
        f'L141,271 L122,272 L103,271 Z" fill="url(#im-red-dome-{gid})" opacity="0.88"/>'
        # Center recessed dorsal crest seam on top of helmet
        f'<path d="M118.4,252.2 L120.2,266.8 L122,268.2 L123.8,266.8 L125.6,252.2 Z" fill="#6b1014" opacity="0.58"/>'
        f'<line x1="120.1" y1="252.4" x2="120.7" y2="266.5" stroke="#fca5a5" stroke-opacity="0.38" stroke-width="0.7"/>'
        f'<line x1="123.9" y1="252.4" x2="123.3" y2="266.5" stroke="#3b0709" stroke-opacity="0.55" stroke-width="0.7"/>'

        # Smooth curved side temple armor bevels & jaw flank shadows for 3D metallic volume
        f'<path d="M95.5,274.5 C97.2,273 99.6,273 101,274.5 L100.5,297 L105.5,311 L102.5,312.5 C97.8,307 95.4,299.5 95.3,292 Z" fill="url(#im-red-side-{gid})" opacity="0.62"/>'
        f'<path d="M148.5,274.5 C146.8,273 144.4,273 143,274.5 L143.5,297 L138.5,311 L141.5,312.5 C146.2,307 148.6,299.5 148.7,292 Z" fill="#3b0709" opacity="0.54"/>'

        # === ICONIC SCULPTED TITANIUM-GOLD FACEPLATE ===
        # Main faceplate outer contour with signature central forehead V-notch & angular cheeks
        f'<path d="M105.2,265.2 L117.2,264.6 L122,270.4 L126.8,264.6 L138.8,265.2 '
        f'L142.8,275.5 L143.4,291.5 L139.2,304.8 L131.5,313.5 L128.5,317.8 '
        f'L115.5,317.8 L112.5,313.5 L104.8,304.8 L100.6,291.5 L101.2,275.5 Z" '
        f'fill="url(#im-gold-{gid})" stroke="#451a03" stroke-width="1.05" stroke-linejoin="round"/>'

        # Upper forehead titanium-gold sculpted highlight planes (left & right brow plates)
        f'<path d="M105.8,266.2 L116.8,265.7 L121.2,271.2 L120.5,281.2 L102.4,278.4 Z" fill="url(#im-gold-hi-{gid})" opacity="0.72"/>'
        f'<path d="M138.2,266.2 L127.2,265.7 L122.8,271.2 L123.5,281.2 L141.6,278.4 Z" fill="url(#im-gold-hi-{gid})" opacity="0.46"/>'

        # Sculpted angled cheek bevel shadows (gives unmistakable chiseled Mark III/VII cheekbones)
        f'<path d="M101.4,291.5 L109.2,293.5 L112.5,305.5 L105.4,304.4 Z" fill="url(#im-gold-sh-{gid})" opacity="0.72"/>'
        f'<path d="M142.6,291.5 L134.8,293.5 L131.5,305.5 L138.6,304.4 Z" fill="#5c3606" opacity="0.58"/>'
        # Lower jaw lateral crimson armor inlays framing the chin (iconic Iron Man jawline detail!)
        f'<path d="M104.8,304.8 L112.2,306.8 L114.8,315.5 L110.2,317.8 L103.8,311.5 Z" fill="url(#im-red-{gid})" stroke="#3b0709" stroke-width="0.7"/>'
        f'<path d="M139.2,304.8 L131.8,306.8 L129.2,315.5 L133.8,317.8 L140.2,311.5 Z" fill="url(#im-red-side-{gid})" stroke="#3b0709" stroke-width="0.7"/>'

        # Deep recessed orbital eye sockets strictly flanking the continuous gold nose bridge
        f'<path d="M102.2,279.8 L119.0,283.2 L118.4,288.2 L103.2,286.6 Z" fill="#090e18" stroke="#3b1d06" stroke-width="0.7"/>'
        f'<path d="M141.8,279.8 L125.0,283.2 L125.6,288.2 L140.8,286.6 Z" fill="#090e18" stroke="#3b1d06" stroke-width="0.7"/>'

        # Seamless chiseled brow-to-nose bridge & metallic specular highlight
        f'<path d="M119.2,279.5 L124.8,279.5 L125.5,302.5 L122,304.8 L118.5,302.5 Z" fill="url(#im-gold-hi-{gid})" stroke="#78490b" stroke-width="0.55"/>'
        f'<line x1="121.1" y1="280.6" x2="120.8" y2="303.0" stroke="#fef9c3" stroke-opacity="0.75" stroke-width="0.9"/>'

        # Sharp metallic overhanging brow ridge specular rim
        f'<path d="M102.8,279.5 L119.2,282.9 M141.2,279.5 L124.8,282.9" fill="none" stroke="#fef08a" stroke-opacity="0.75" stroke-width="0.95" stroke-linecap="round"/>'

        # === LUMINOUS GLOWING IRON MAN EYES (LIGHTING UP!) ===
        # Wide feathered cyan-white optical bloom spilling onto brow & cheekbones
        f'<ellipse class="im-eye-halo" cx="111.2" cy="285.2" rx="14" ry="7.5" fill="url(#im-eye-aura-{gid})"/>'
        f'<ellipse class="im-eye-halo" cx="132.8" cy="285.2" rx="14" ry="7.5" fill="url(#im-eye-aura-{gid})"/>'
        # Subtle resting dim lens base when briefly powering down
        f'<polygon points="104.2,282.6 117.8,284.9 117.1,287.4 105.4,286.1" fill="#0c4a6e"/>'
        f'<polygon points="139.8,282.6 126.2,284.9 126.9,287.4 138.6,286.1" fill="#0c4a6e"/>'
        # Blazing glowing angular eye slits (electric ice-cyan rim + pure white LED core)
        f'<g class="im-eye-core">'
        f'<polygon points="104.0,282.5 117.9,284.9 117.1,287.5 105.2,286.2" fill="#38bdf8" stroke="#bae6fd" stroke-width="0.8"/>'
        f'<polygon points="104.9,283.1 117.0,285.2 116.5,286.8 105.9,285.6" fill="#ffffff"/>'
        f'<polygon points="140.0,282.5 126.1,284.9 126.9,287.5 138.8,286.2" fill="#38bdf8" stroke="#bae6fd" stroke-width="0.8"/>'
        f'<polygon points="139.1,283.1 127.0,285.2 127.5,286.8 138.1,285.6" fill="#ffffff"/>'
        f"</g>"
        # Reflected electric cyan catchlights grazing the upper golden cheekbones beneath each eye
        f'<path class="im-eye-halo" d="M105.0,288.6 L117.0,289.7" fill="none" stroke="#e0f2fe" stroke-opacity="0.88" stroke-width="1.15" stroke-linecap="round"/>'
        f'<path class="im-eye-halo" d="M139.0,288.6 L127.0,289.7" fill="none" stroke="#e0f2fe" stroke-opacity="0.88" stroke-width="1.15" stroke-linecap="round"/>'

        # Iconic recessed Iron Man mouth slit & chin armor seam
        f'<path d="M111.5,308.8 L115.2,306.8 L128.8,306.8 L132.5,308.8 L131.6,310.2 L128.2,308.4 L115.8,308.4 L112.4,310.2 Z" fill="#17120e"/>'
        # Subtle lower-lip gold reflection & chin plate bevel
        f'<line x1="115.8" y1="308.8" x2="128.2" y2="308.8" stroke="#fde68a" stroke-opacity="0.6" stroke-width="0.7"/>'
        f'<path d="M115.5,317.8 L117.4,312.4 L126.6,312.4 L128.5,317.8 Z" fill="url(#im-gold-sh-{gid})" stroke="#451a03" stroke-width="0.65"/>'
        # Crimson center chin guard underneath the gold chin plate
        f'<path d="M116.2,317.8 L127.8,317.8 L126.2,321.4 L117.8,321.4 Z" fill="url(#im-red-{gid})" stroke="#3b0709" stroke-width="0.7"/>'

        # Crisp armor panel seam lines across forehead, cheeks & jawline
        f'<path d="M102.6,275.5 L106.5,274.5 M141.4,275.5 L137.5,274.5" fill="none" stroke="#451a03" stroke-width="0.65" opacity="0.75"/>'
        f'<path d="M109.2,293.5 L118.2,302.5 M134.8,293.5 L125.8,302.5" fill="none" stroke="#5c3606" stroke-width="0.65" opacity="0.7"/>'

        # Automotive glossy clear-coat specular reflection streaks on the crimson dome & brow
        f'<path d="M103.5,263.5 C107.2,256.8 113.5,253.8 118.2,253.4" fill="none" stroke="#ffffff" stroke-opacity="0.48" stroke-width="1.8" stroke-linecap="round"/>'
        f'<path d="M107.2,262.2 C110.2,257.8 114.2,255.8 117.5,255.4" fill="none" stroke="#fecaca" stroke-opacity="0.38" stroke-width="1.0" stroke-linecap="round"/>'
        f'<path d="M137.5,258.5 C140.5,261 143.2,265 144.8,270" fill="none" stroke="#ffffff" stroke-opacity="0.22" stroke-width="1.2" stroke-linecap="round"/>'
        f"</g>"
        f"</g>"
    )


def render_ragdoll_cat(is_day: bool, pal: dict[str, Any]) -> str:
    """
    Realistic Longhaired Seal-Point Ragdoll Cat (sculpted feline anatomy, soft
    radial-gradient espresso-seal points melting into silky ivory-cream longhair
    fur, layered plush chest ruff & plumed tail, and lifelike liquid-sapphire
    almond eyes) resting on a woven studio rug.
      - Daytime (is_day=True):  Peacefully curled asleep with gentle breathing & soft zzz.
      - Nighttime (is_day=False): Wide awake & active — cycling gracefully between a
                                  regal seated pose (blinking sapphire almond eyes &
                                  swishing plumed tail) and a playful feline crouch
                                  batting a rolling crimson-gold toy ball.
    """
    gid = pal["card_bg"].lstrip("#")
    seal_dark = "#231712"
    seal_mid = "#473227"
    fur_line = "#cbb89d"

    # Reusable realistic Ragdoll head builder (front-regal or 3/4-playful, awake or sleeping)
    def build_head(tx: float, ty: float, scale: float = 1.0, tilt: float = 0.0, sleeping: bool = False, look_right: bool = False) -> str:
        eye_dx = 1.1 if look_right else 0.0
        gx = 2.0 if look_right else 0.0

        # Expressive feline almond eyes vs serene closed sleeping lids
        if sleeping:
            eyes_svg = (
                f'<path d="M-11.2,-0.8 C-8.8,2.2 -5.2,2.2 -3.0,-0.4" fill="none" stroke="#1c120d" stroke-width="1.65" stroke-linecap="round"/>'
                f'<path d="M-11.6,-1.1 L-10.2,-0.4" stroke="#1c120d" stroke-width="1.1" stroke-linecap="round"/>'
                f'<path d="M3.0,-0.4 C5.2,2.2 8.8,2.2 11.2,-0.8" fill="none" stroke="#1c120d" stroke-width="1.65" stroke-linecap="round"/>'
                f'<path d="M11.6,-1.1 L10.2,-0.4" stroke="#1c120d" stroke-width="1.1" stroke-linecap="round"/>'
            )
        else:
            # Realistic tilted almond eyes with deep sapphire iris gradient, vertical feline pupils, and dual window catchlights
            l_cx, r_cx = -6.8 + gx * 0.45, 6.8 + gx * 0.45
            eyes_svg = (
                f'<g class="cat-blink">'
                # Left eye: almond socket shadow + dark lash rim + sapphire gradient iris + vertical slit pupil
                f'<path d="M{l_cx - 4.7:.1f},-1.6 C{l_cx - 2.6:.1f},-4.6 {l_cx + 2.4:.1f},-4.2 {l_cx + 4.3:.1f},-0.6 '
                f'C{l_cx + 2.2:.1f},2.6 {l_cx - 2.6:.1f},2.4 {l_cx - 4.7:.1f},-1.6 Z" fill="#17100c"/>'
                f'<path d="M{l_cx - 3.9:.1f},-1.4 C{l_cx - 2.2:.1f},-3.9 {l_cx + 2.0:.1f},-3.6 {l_cx + 3.6:.1f},-0.7 '
                f'C{l_cx + 1.8:.1f},1.9 {l_cx - 2.1:.1f},1.8 {l_cx - 3.9:.1f},-1.4 Z" fill="url(#cat-iris-{gid})"/>'
                # Subtle lower-iris translucent sky glow & upper eyelid shadow
                f'<path d="M{l_cx - 3.6:.1f},-1.5 C{l_cx - 1.8:.1f},-3.6 {l_cx + 1.8:.1f},-3.3 {l_cx + 3.3:.1f},-0.9 '
                f'C{l_cx + 1.4:.1f},-1.8 {l_cx - 1.6:.1f},-2.1 {l_cx - 3.6:.1f},-1.5 Z" fill="#082f49" opacity="0.58"/>'
                f'<ellipse cx="{l_cx + eye_dx:.1f}" cy="-0.9" rx="1.25" ry="2.25" fill="#05080f"/>'
                f'<circle cx="{l_cx - 1.3 + eye_dx * 0.5:.1f}" cy="-2.0" r="1.05" fill="#ffffff"/>'
                f'<circle cx="{l_cx + 1.1 + eye_dx * 0.5:.1f}" cy="0.4" r="0.5" fill="#e0f2fe" opacity="0.85"/>'
                # Right eye
                f'<path d="M{r_cx + 4.7:.1f},-1.6 C{r_cx + 2.6:.1f},-4.6 {r_cx - 2.4:.1f},-4.2 {r_cx - 4.3:.1f},-0.6 '
                f'C{r_cx - 2.2:.1f},2.6 {r_cx + 2.6:.1f},2.4 {r_cx + 4.7:.1f},-1.6 Z" fill="#17100c"/>'
                f'<path d="M{r_cx + 3.9:.1f},-1.4 C{r_cx + 2.2:.1f},-3.9 {r_cx - 2.0:.1f},-3.6 {r_cx - 3.6:.1f},-0.7 '
                f'C{r_cx - 1.8:.1f},1.9 {r_cx + 2.1:.1f},1.8 {r_cx + 3.9:.1f},-1.4 Z" fill="url(#cat-iris-{gid})"/>'
                f'<path d="M{r_cx + 3.6:.1f},-1.5 C{r_cx + 1.8:.1f},-3.6 {r_cx - 1.8:.1f},-3.3 {r_cx - 3.3:.1f},-0.9 '
                f'C{r_cx - 1.4:.1f},-1.8 {r_cx + 1.6:.1f},-2.1 {r_cx + 3.6:.1f},-1.5 Z" fill="#082f49" opacity="0.58"/>'
                f'<ellipse cx="{r_cx + eye_dx:.1f}" cy="-0.9" rx="1.25" ry="2.25" fill="#05080f"/>'
                f'<circle cx="{r_cx - 1.1 + eye_dx * 0.5:.1f}" cy="-2.0" r="1.05" fill="#ffffff"/>'
                f'<circle cx="{r_cx + 1.3 + eye_dx * 0.5:.1f}" cy="0.4" r="0.5" fill="#e0f2fe" opacity="0.85"/>'
                f"</g>"
            )

        return (
            f'<g transform="translate({tx}, {ty}) rotate({tilt}) scale({scale})">'
            # Left pointed seal-brown feline ear with sculpted outer fold & wispy ivory ear-furnishings
            f'<path d="M-15.5,-7.5 C-17.8,-14.5 -18.8,-22.2 -16.8,-24.2 C-14.2,-25.4 -7.5,-19.8 -3.8,-14.6 Z" '
            f'fill="url(#cat-ear-{gid})" stroke="{seal_dark}" stroke-width="0.85" stroke-linejoin="round"/>'
            f'<path d="M-14.2,-10.2 C-15.6,-14.8 -16.2,-19.8 -15.0,-21.2 C-13.2,-21.6 -8.8,-17.2 -6.2,-13.4 Z" fill="url(#cat-ear-in-{gid})"/>'
            f'<path d="M-13.8,-11.5 Q-10.5,-13.2 -8.2,-11.2 M-13.2,-14.4 Q-10.6,-15.8 -8.8,-14.0 M-12.5,-17.2 Q-10.8,-18.0 -9.6,-16.8" '
            f'fill="none" stroke="#f6ede0" stroke-opacity="0.82" stroke-width="0.95" stroke-linecap="round"/>'
            # Right pointed seal-brown feline ear
            f'<path d="M15.5,-7.5 C17.8,-14.5 18.8,-22.2 16.8,-24.2 C14.2,-25.4 7.5,-19.8 3.8,-14.6 Z" '
            f'fill="url(#cat-ear-{gid})" stroke="{seal_dark}" stroke-width="0.85" stroke-linejoin="round"/>'
            f'<path d="M14.2,-10.2 C15.6,-14.8 16.2,-19.8 15.0,-21.2 C13.2,-21.6 8.8,-17.2 6.2,-13.4 Z" fill="url(#cat-ear-in-{gid})"/>'
            f'<path d="M13.8,-11.5 Q10.5,-13.2 8.2,-11.2 M13.2,-14.4 Q10.6,-15.8 8.8,-14.0 M12.5,-17.2 Q10.8,-18.0 9.6,-16.8" '
            f'fill="none" stroke="#f6ede0" stroke-opacity="0.82" stroke-width="0.95" stroke-linecap="round"/>'

            # Sculpted modified-wedge Ragdoll feline skull with fluffy cheek ruff tufts
            f'<path d="M0,-15.2 C8.2,-15.2 14.8,-11.2 17.6,-5.2 '
            f'C19.8,-0.5 21.4,4.2 18.8,7.4 C17.0,9.6 13.6,10.8 10.6,12.2 '
            f'C6.8,14.0 3.6,14.8 0,14.8 C-3.6,14.8 -6.8,14.0 -10.6,12.2 '
            f'C-13.6,10.8 -17.0,9.6 -18.8,7.4 C-21.4,4.2 -19.8,-0.5 -17.6,-5.2 '
            f'C-14.8,-11.2 -8.2,-15.2 0,-15.2 Z" '
            f'fill="url(#cat-head-fur-{gid})" stroke="{fur_line}" stroke-width="0.85"/>'
            # Fluffy longhair cheek-tuft strokes framing the face
            f'<path d="M-19.6,3.2 L-16.8,4.6 M-19.2,6.4 L-15.6,7.4 M19.6,3.2 L16.8,4.6 M19.2,6.4 L15.6,7.4" '
            f'stroke="#fffcf7" stroke-opacity="0.72" stroke-width="1.2" stroke-linecap="round"/>'

            # Soft airbrushed radial-gradient seal-point facial mask (melts smoothly into ivory cheeks!)
            f'<ellipse cx="{gx * 0.4:.1f}" cy="1.6" rx="15.2" ry="11.2" fill="url(#cat-mask-{gid})"/>'
            # Deeper velvety seal-chocolate shading along the nose bridge & muzzle
            f'<path d="M{gx * 0.3 - 3.6:.1f},-5.4 C{gx * 0.3 - 1.5:.1f},-7.8 {gx * 0.3 + 1.5:.1f},-7.8 {gx * 0.3 + 3.6:.1f},-5.4 '
            f'L{gx * 0.5 + 4.4:.1f},4.8 C{gx * 0.5 + 2.2:.1f},7.6 {gx * 0.5 - 2.2:.1f},7.6 {gx * 0.5 - 4.4:.1f},4.8 Z" '
            f'fill="url(#cat-bridge-{gid})" opacity="0.72"/>'
            # Soft silky cheek-ruff highlight arcs below the eyes
            f'<path d="M-16.6,4.8 C-14.2,9.2 -9.2,11.6 -5.4,11.4 C-9.2,9.2 -12.6,6.8 -14.8,3.6 Z" fill="#fbf5ea" opacity="0.88"/>'
            f'<path d="M16.6,4.8 C14.2,9.2 9.2,11.6 5.4,11.4 C9.2,9.2 12.6,6.8 14.8,3.6 Z" fill="#fbf5ea" opacity="0.88"/>'
            # Soft ivory chin under the muzzle
            f'<ellipse cx="{gx * 0.5:.1f}" cy="12.2" rx="4.2" ry="2.2" fill="#f3e8d6" opacity="0.92"/>'

            # Eyes (sapphire almond or serene sleeping lids)
            f"{eyes_svg}"

            # Realistic feline whisker pads ("peanut" muzzle), velvety T-shaped nose leather, and delicate mouth
            f'<ellipse cx="{gx * 0.5 - 3.1:.1f}" cy="6.8" rx="3.4" ry="2.6" fill="#4f392e" opacity="0.62"/>'
            f'<ellipse cx="{gx * 0.5 + 3.1:.1f}" cy="6.8" rx="3.4" ry="2.6" fill="#4f392e" opacity="0.62"/>'
            f'<path d="M{gx * 0.5 - 2.6:.1f},3.6 C{gx * 0.5 - 1.2:.1f},2.9 {gx * 0.5 + 1.2:.1f},2.9 {gx * 0.5 + 2.6:.1f},3.6 '
            f'C{gx * 0.5 + 2.4:.1f},5.0 {gx * 0.5 + 1.0:.1f},6.2 {gx * 0.5:.1f},6.4 '
            f'C{gx * 0.5 - 1.0:.1f},6.2 {gx * 0.5 - 2.4:.1f},5.0 {gx * 0.5 - 2.6:.1f},3.6 Z" fill="#1a110d"/>'
            # Subtle damp highlight on top ridge of nose leather
            f'<path d="M{gx * 0.5 - 1.4:.1f},3.7 Q{gx * 0.5:.1f},3.3 {gx * 0.5 + 1.4:.1f},3.7" fill="none" stroke="#8c7163" stroke-width="0.65" stroke-linecap="round"/>'
            # Delicate philtrum & feline mouth curve
            f'<path d="M{gx * 0.5:.1f},6.4 L{gx * 0.5:.1f},8.4 M{gx * 0.5 - 3.6:.1f},9.0 C{gx * 0.5 - 1.8:.1f},10.2 {gx * 0.5 - 0.6:.1f},9.4 {gx * 0.5:.1f},8.4 '
            f'C{gx * 0.5 + 0.6:.1f},9.4 {gx * 0.5 + 1.8:.1f},10.2 {gx * 0.5 + 3.6:.1f},9.0" '
            f'fill="none" stroke="#221611" stroke-width="0.9" stroke-linecap="round"/>'

            # Long fine graceful tapering white whiskers + tiny brow whiskers
            f'<g fill="none" stroke="#f8f2e8" stroke-opacity="0.72" stroke-width="0.65" stroke-linecap="round">'
            f'<path d="M-8.5,6.2 Q-18,4.6 -26,5.8"/>'
            f'<path d="M-8.8,7.6 Q-18.5,7.4 -26.5,9.6"/>'
            f'<path d="M-8.2,9.0 Q-16.5,10.2 -23.5,13.2"/>'
            f'<path d="M8.5,6.2 Q18,4.6 26,5.8"/>'
            f'<path d="M8.8,7.6 Q18.5,7.4 26.5,9.6"/>'
            f'<path d="M8.2,9.0 Q16.5,10.2 23.5,13.2"/>'
            f'<path d="M-7.2,-6.5 Q-11,-11.2 -14.2,-12.5" stroke-opacity="0.48"/>'
            f'<path d="M7.2,-6.5 Q11,-11.2 14.2,-12.5" stroke-opacity="0.48"/>'
            f"</g>"
            f"</g>"
        )

    # Shared gradients for silky Ragdoll fur, feathered seal-point mask, plumed tail, and sapphire iris
    defs = (
        f"<defs>"
        f'<linearGradient id="cat-body-{gid}" x1="0.22" y1="0.05" x2="0.82" y2="0.96">'
        f'<stop offset="0%" stop-color="#fffdf8"/>'
        f'<stop offset="32%" stop-color="#f6ecdc"/>'
        f'<stop offset="68%" stop-color="#e3d2ba"/>'
        f'<stop offset="100%" stop-color="#bfa88c"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-ruff-{gid}" x1="0.5" y1="0.0" x2="0.5" y2="1.0">'
        f'<stop offset="0%" stop-color="#ffffff"/>'
        f'<stop offset="55%" stop-color="#f9f3e8"/>'
        f'<stop offset="100%" stop-color="#e6d7c1"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-haunch-{gid}" x1="0.1" y1="0.1" x2="0.9" y2="0.9">'
        f'<stop offset="0%" stop-color="#ede0cc"/>'
        f'<stop offset="55%" stop-color="#d7c2a6"/>'
        f'<stop offset="100%" stop-color="#a88f73"/>'
        f"</linearGradient>"
        f'<radialGradient id="cat-head-fur-{gid}" cx="48%" cy="38%" r="60%">'
        f'<stop offset="0%" stop-color="#fffdf8"/>'
        f'<stop offset="58%" stop-color="#f4e9d8"/>'
        f'<stop offset="100%" stop-color="#d3be9f"/>'
        f"</radialGradient>"
        f'<radialGradient id="cat-mask-{gid}" cx="50%" cy="52%" r="54%">'
        f'<stop offset="0%" stop-color="#2c1d16" stop-opacity="0.94"/>'
        f'<stop offset="46%" stop-color="#4e382b" stop-opacity="0.86"/>'
        f'<stop offset="76%" stop-color="#7c604e" stop-opacity="0.44"/>'
        f'<stop offset="100%" stop-color="#b89d82" stop-opacity="0"/>'
        f"</radialGradient>"
        f'<linearGradient id="cat-bridge-{gid}" x1="0.5" y1="0" x2="0.5" y2="1">'
        f'<stop offset="0%" stop-color="#5e4537" stop-opacity="0.25"/>'
        f'<stop offset="55%" stop-color="#35231b" stop-opacity="0.82"/>'
        f'<stop offset="100%" stop-color="#261812" stop-opacity="0.92"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-ear-{gid}" x1="0.5" y1="0" x2="0.5" y2="1">'
        f'<stop offset="0%" stop-color="#241711"/>'
        f'<stop offset="65%" stop-color="#463126"/>'
        f'<stop offset="100%" stop-color="#7a5e4d"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-ear-in-{gid}" x1="0.5" y1="0" x2="0.5" y2="1">'
        f'<stop offset="0%" stop-color="#725347"/>'
        f'<stop offset="55%" stop-color="#c99596"/>'
        f'<stop offset="100%" stop-color="#e5c8bf"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-leg-v-{gid}" x1="0.5" y1="0.0" x2="0.5" y2="1.0">'
        f'<stop offset="0%" stop-color="#faf3e7"/>'
        f'<stop offset="48%" stop-color="#ecdec8"/>'
        f'<stop offset="72%" stop-color="#9e826d"/>'
        f'<stop offset="88%" stop-color="#473226"/>'
        f'<stop offset="100%" stop-color="#271a14"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-leg-h-{gid}" x1="0.0" y1="0.5" x2="1.0" y2="0.5">'
        f'<stop offset="0%" stop-color="#faf3e7"/>'
        f'<stop offset="42%" stop-color="#e9dac3"/>'
        f'<stop offset="68%" stop-color="#8b6e5a"/>'
        f'<stop offset="88%" stop-color="#3e2b21"/>'
        f'<stop offset="100%" stop-color="#241812"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-paw-{gid}" x1="0.5" y1="0" x2="0.5" y2="1">'
        f'<stop offset="0%" stop-color="#c9b49a"/>'
        f'<stop offset="35%" stop-color="#7c614e"/>'
        f'<stop offset="75%" stop-color="#3c2920"/>'
        f'<stop offset="100%" stop-color="#241812"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-tail-{gid}" x1="0.1" y1="0.0" x2="0.9" y2="1.0">'
        f'<stop offset="0%" stop-color="#251812"/>'
        f'<stop offset="45%" stop-color="#463126"/>'
        f'<stop offset="82%" stop-color="#705545"/>'
        f'<stop offset="100%" stop-color="#a88c74"/>'
        f"</linearGradient>"
        f'<linearGradient id="cat-iris-{gid}" x1="0.5" y1="0.0" x2="0.5" y2="1.0">'
        f'<stop offset="0%" stop-color="#075985"/>'
        f'<stop offset="38%" stop-color="#0284c7"/>'
        f'<stop offset="74%" stop-color="#38bdf8"/>'
        f'<stop offset="100%" stop-color="#bae6fd"/>'
        f"</linearGradient>"
        f"</defs>"
    )

    # Plush geometric woven rug beneath the shelf (x=638..850, y=384..428)
    rug = (
        f"<g>"
        f'<rect x="638" y="384" width="212" height="44" rx="4" fill="{pal["rug_border"]}"/>'
        f'<rect x="644" y="389" width="200" height="34" rx="2" fill="{pal["rug_main"]}"/>'
        f'<rect x="650" y="393" width="188" height="2" fill="{pal["rug_accent"]}" opacity="0.65"/>'
        f'<rect x="650" y="417" width="188" height="2" fill="{pal["rug_accent"]}" opacity="0.65"/>'
        + "".join(
            f'<rect x="632" y="{y}" width="6" height="2.5" rx="1" fill="{pal["rug_accent"]}"/>'
            f'<rect x="850" y="{y}" width="6" height="2.5" rx="1" fill="{pal["rug_accent"]}"/>'
            for y in (388, 396, 404, 412, 420)
        )
        + "</g>"
    )

    if is_day:
        # --- DAYTIME: REALISTIC CURLED SLEEPING LONGHAIR RAGDOLL CAT ---
        cat = (
            f"<g>"
            f'<ellipse cx="744" cy="409.5" rx="54" ry="8.5" fill="#000000" opacity="0.34"/>'
            # Sculpted curled plush body with natural rounded hip & soft longhair sheen
            f'<g class="cat-breathe">'
            f'<path d="M694,394 C692,374 710,359 738,358 C765,357 788,370 790,390 '
            f'C791,401 783,409 768,410 C744,412 714,411 702,406 C696,403 694,399 694,394 Z" '
            f'fill="url(#cat-body-{gid})" stroke="{fur_line}" stroke-width="0.9"/>'
            # Warm seal-fawn dorsal shading along arched spine & hip curve
            f'<path d="M704,373 C720,360 752,360 770,371 C756,379 730,384 710,381 Z" fill="url(#cat-haunch-{gid})" opacity="0.45"/>'
            # Soft silky top fur highlight & subtle layered fur texture strokes
            f'<path d="M712,365 C730,359 752,361 766,369" fill="none" stroke="#fffdf9" stroke-opacity="0.72" stroke-width="2.0" stroke-linecap="round"/>'
            f'<path d="M706,385 Q724,380 742,384 M714,393 Q730,389 746,392" fill="none" stroke="#c8b498" stroke-opacity="0.45" stroke-width="1.0" stroke-linecap="round"/>'

            # Graceful tapered plumed seal-point tail sweeping smoothly around hip toward chin
            f'<g class="cat-tail-sleep">'
            f'<path d="M697,380 C684,384 682,398 694,405 C708,412 732,412 749,408 '
            f'C754,406.5 753,401.5 747,401 C730,400 712,399 704,393 C699,389 700,384 705,382 Z" '
            f'fill="url(#cat-tail-{gid})" stroke="{seal_dark}" stroke-width="0.75"/>'
            f'<path d="M691,394 C696,403 714,408 738,406" fill="none" stroke="#8c705d" stroke-opacity="0.58" stroke-width="1.4" stroke-linecap="round"/>'
            f"</g>"

            # Soft seal-point front paw tucked smoothly beneath chin with delicate toe dividers
            f'<path d="M751,406 C751,400 760,398 770,400 C776,402 776,408 768,409.5 C759,410.5 751,409 751,406 Z" '
            f'fill="url(#cat-paw-{gid})" stroke="{seal_dark}" stroke-width="0.7"/>'
            f'<path d="M761,404.5 L761,408.8 M766.5,404.5 L766.5,408.8" stroke="{seal_dark}" stroke-width="0.75" stroke-linecap="round"/>'

            # Realistic peacefully sleeping Ragdoll head tucked onto paws
            f'{build_head(770, 386, scale=0.92, tilt=7, sleeping=True)}'
            f"</g>"
            # Soft floating Zzz
            f'<g class="zzz" style="animation-delay:0s">'
            f'<text x="798" y="366" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" font-weight="800" fill="#e2e8f0">z</text>'
            f"</g>"
            f'<g class="zzz" style="animation-delay:-1.5s">'
            f'<text x="809" y="352" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="14" font-weight="800" fill="#cbd5e1">Z</text>'
            f"</g>"
            f"</g>"
        )
    else:
        # --- NIGHTTIME: WIDE-AWAKE REALISTIC RAGDOLL CAT (REGAL 3/4 SIT + PLAYFUL CROUCH) ---
        pose_sit = (
            f'<g class="cat-sit">'
            f'<ellipse cx="742" cy="409.5" rx="44" ry="8" fill="#000000" opacity="0.34"/>'

            # Lush sculpted fox-like plumed seal-point tail sweeping gracefully up on the left
            f'<g class="cat-tail-sit">'
            f'<path d="M715,399 C693,404 676,392 673,373 C670,356 678,340 689,333 '
            f'C696,329 703,335 700,344 C696,354 691,367 694,378 C697,388 707,392 718,391 Z" '
            f'fill="url(#cat-tail-{gid})" stroke="{seal_dark}" stroke-width="0.8"/>'
            # Soft silky feathered sheen flowing inside the tail plume
            f'<path d="M678,373 C676,360 682,347 691,338 M684,386 C691,394 701,397 711,396" '
            f'fill="none" stroke="#9b7e68" stroke-opacity="0.52" stroke-width="1.6" stroke-linecap="round"/>'
            f'<path d="M685,377 C683,365 687,352 694,344" fill="none" stroke="#6b5142" stroke-opacity="0.45" stroke-width="1.2" stroke-linecap="round"/>'
            f"</g>"

            # Rounded tucked haunch & rear thigh on the left (natural feline 3/4 silhouette)
            f'<path d="M716,405 C703,397 702,374 713,358 C721,347 732,344 742,349 '
            f'C750,358 748,388 737,405 Z" fill="url(#cat-haunch-{gid})" stroke="{fur_line}" stroke-width="0.85"/>'
            # Soft tucked rear seal-point paw resting cleanly beside the haunch
            f'<path d="M708,404.5 C708,399.5 714,397.5 721,399.5 C724,400.5 724.5,405.5 721,406.8 C714,407.5 708,406.5 708,404.5 Z" '
            f'fill="url(#cat-paw-{gid})" stroke="{seal_dark}" stroke-width="0.7"/>'

            # Sleek anatomical seated torso & graceful shoulders (slimmer, more regal feline proportions)
            f'<path d="M720,405 C715,382 720,355 731,342 C737,336 749,336 755,342 '
            f'C765,355 768,382 762,405 C753,408.5 729,408.5 720,405 Z" '
            f'fill="url(#cat-body-{gid})" stroke="{fur_line}" stroke-width="0.9"/>'
            # Soft anatomical contour separating haunch from front shoulder
            f'<path d="M722,366 C717,378 718,393 724,403" fill="none" stroke="#c3ae91" stroke-opacity="0.65" stroke-width="1.6" stroke-linecap="round"/>'

            # Soft rounded snowy-cream Ragdoll chest ruff draping smoothly from under the chin
            f'<path d="M729,342 C723,351 723,365 730,374 C734,378 739,383 743,384 '
            f'C747,383 752,378 756,374 C763,365 763,351 757,342 C750,346 736,346 729,342 Z" '
            f'fill="url(#cat-ruff-{gid})"/>'
            f'<path d="M733,354 Q737,366 742,377 M753,354 Q749,366 744,377 M729,359 Q732,367 736,372" '
            f'fill="none" stroke="#dfd0b9" stroke-opacity="0.58" stroke-width="1.0" stroke-linecap="round"/>'

            # Seamless sculpted forelegs with smooth cream-to-seal gradient & rounded feline paws + toes!
            # Left foreleg
            f'<path d="M731.5,372 C730,382 730,392 729,400 C727.8,403.5 727.5,407.5 732.5,408.5 '
            f'C737.5,409 740.5,407.2 740.2,403.5 C739.6,394 740.2,383 741,374 Z" '
            f'fill="url(#cat-leg-v-{gid})"/>'
            f'<path d="M731.5,376 C730.2,384 730,393 729,400 C727.8,403.5 727.8,407.5 732.5,408.5 C737.5,409 740.4,407.2 740.2,403.5 C739.6,395 740,386 740.6,378" '
            f'fill="none" stroke="#a68e74" stroke-opacity="0.52" stroke-width="0.75" stroke-linecap="round"/>'
            f'<path d="M731.8,404.8 L731.6,408.3 M735.5,405.0 L735.4,408.4" stroke="{seal_dark}" stroke-width="0.75" stroke-linecap="round"/>'
            # Right foreleg
            f'<path d="M745,374 C745.8,383 746.4,394 745.8,403.5 C745.5,407.2 748.5,409 753.5,408.5 '
            f'C758.5,407.5 758.2,403.5 757,400 C756,392 756,382 754.5,372 Z" '
            f'fill="url(#cat-leg-v-{gid})"/>'
            f'<path d="M754.5,376 C755.8,384 756,393 757,400 C758.2,403.5 758.2,407.5 753.5,408.5 C748.5,409 745.6,407.2 745.8,403.5 C746.4,395 746,386 745.4,378" '
            f'fill="none" stroke="#a68e74" stroke-opacity="0.52" stroke-width="0.75" stroke-linecap="round"/>'
            f'<path d="M750.6,405.0 L750.7,408.4 M754.4,404.8 L754.6,408.3" stroke="{seal_dark}" stroke-width="0.75" stroke-linecap="round"/>'

            # Soft chest-ruff shadow & layered fur wisps blending naturally onto the upper forelegs
            f'<path d="M731,374 Q737,379 743,381 Q749,379 755,374" '
            f'fill="none" stroke="#d9c8b0" stroke-opacity="0.52" stroke-width="1.0" stroke-linecap="round"/>'

            # Subtle neck shadow directly beneath chin
            f'<ellipse cx="743" cy="343.2" rx="12" ry="3.2" fill="#b39c80" opacity="0.34"/>'
            # Lifelike Ragdoll head with feathered seal-point mask & liquid-sapphire almond eyes
            f'{build_head(743, 329, scale=1.0, tilt=-2, sleeping=False)}'
            f"</g>"
        )

        # Playful crouched athletic Ragdoll cat batting a rolling crimson-gold toy ball
        pose_play = (
            f'<g class="cat-play">'
            f'<ellipse cx="746" cy="409.5" rx="50" ry="8" fill="#000000" opacity="0.34"/>'
            # Raised plumed expressive S-curve tail flicking behind crouched haunches
            f'<g class="cat-tail-play">'
            f'<path d="M708,383 C691,372 683,353 688,336 C691,326 699,322 704,327 '
            f'C708,332 704,342 701,351 C698,361 702,371 713,377 Z" '
            f'fill="url(#cat-tail-{gid})" stroke="{seal_dark}" stroke-width="0.8"/>'
            f'<path d="M691,354 C690,344 694,334 700,329" fill="none" stroke="#967a65" stroke-opacity="0.55" stroke-width="1.5" stroke-linecap="round"/>'
            f"</g>"
            # Athletic crouched longhair body (high rounded haunch, graceful dip into lowered shoulders)
            f'<path d="M703,399 C699,382 707,366 724,364 C739,362 752,371 766,375 '
            f'C776,378 780,389 774,401 C756,408 716,408 703,399 Z" '
            f'fill="url(#cat-body-{gid})" stroke="{fur_line}" stroke-width="0.9"/>'
            # Soft rear haunch curve & smoothly rounded tucked rear paw
            f'<path d="M705,398 C702,383 710,370 723,369 C731,371 733,388 725,402 Z" fill="url(#cat-haunch-{gid})" opacity="0.55"/>'
            f'<path d="M704,403.5 C704,398.5 712,397 720,399.5 C723.5,400.8 723.5,405.5 719,406.5 C711,407.5 704,406.5 704,403.5 Z" '
            f'fill="url(#cat-paw-{gid})" stroke="{seal_dark}" stroke-width="0.7"/>'
            # Soft fluffy chest ruff dipping low toward the rug
            f'<path d="M753,375 C761,383 763,394 758,402 C767,401 774,394 774,385 C770,378 762,375 753,375 Z" fill="url(#cat-ruff-{gid})"/>'
            # Smoothly rounded supporting left paw
            f'<path d="M748,404.5 C748,399.5 756,398 763.5,400.5 C767,402 766.5,406.5 762,407.2 C754,408 748,407 748,404.5 Z" '
            f'fill="url(#cat-paw-{gid})" stroke="{seal_dark}" stroke-width="0.7"/>'
            # Seamless tapered outstretched batting right foreleg & paw (single smooth cream-to-seal gradient!)
            f'<g class="cat-bat">'
            f'<path d="M761,390.5 C771,389.5 781,392 790.5,395 C794.5,396.5 794.2,401 789,401.8 '
            f'C779.5,402 770.5,399.8 760.5,398.5 C758.5,396 758.8,392 761,390.5 Z" '
            f'fill="url(#cat-leg-h-{gid})"/>'
            f'<path d="M762,390.5 C771,389.5 781,392 790.5,395 C794.5,396.5 794.2,401 789,401.8 C779.5,402 770.5,399.8 761.5,398.5" '
            f'fill="none" stroke="#8a725c" stroke-opacity="0.52" stroke-width="0.75" stroke-linecap="round"/>'
            f'<path d="M789,396.8 L792.4,397.6 M788.4,399.5 L791.8,400.3" stroke="{seal_dark}" stroke-width="0.75" stroke-linecap="round"/>'
            f"</g>"
            # Focused forward-looking Ragdoll head tracking the rolling ball
            f'{build_head(772, 368, scale=0.92, tilt=8, sleeping=False, look_right=True)}'
            f"</g>"
        )

        ball = (
            f'<g class="ball-roll">'
            f'<ellipse cx="808" cy="409.5" rx="7" ry="2.2" fill="#000000" opacity="0.32"/>'
            f'<circle cx="808" cy="402" r="7.5" fill="#e11d48" stroke="#881337" stroke-width="1"/>'
            f'<path d="M803,397 Q808,402 813,398" fill="none" stroke="#fda4af" stroke-width="1.4" stroke-linecap="round"/>'
            f'<circle cx="805.5" cy="399" r="1.6" fill="#fef08a" opacity="0.85"/>'
            f"</g>"
        )
        cat = pose_sit + pose_play + ball

    return f"<g>{defs}{rug}{cat}</g>"


def build_pixel_room_svg(
    mode: str,
    profile: dict[str, Any],
    weather: dict[str, Any],
    commits: list[dict[str, str]],
) -> str:
    pal = THEMES[mode]
    clip_room = f"room-clip-{mode}"
    clip_sky = f"sky-clip-{mode}"
    clip_screen = f"screen-clip-{mode}"

    # Scrolling macOS Terminal git log lines inside Mac screen (x=318..570, y=168..244)
    log_items = commits[:8]
    line_h = 14
    scroll_dist = len(log_items) * line_h
    scroll_dur = max(11, len(log_items) * 2.1)

    rendered_lines: list[str] = []
    for rep in range(2):
        for idx, c in enumerate(log_items):
            y = 180 + (rep * len(log_items) + idx) * line_h
            sha = esc(c["sha"])
            repo_short = esc(truncate(c["repo"], 11))
            msg_short = esc(truncate(c["message"], 22))
            rendered_lines.append(
                f'<text x="319" y="{y}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.2">'
                f'<tspan fill="#34d399">{sha}</tspan>'
                f'<tspan fill="#fbbf24"> {repo_short}:</tspan>'
                f'<tspan fill="#d1d5db"> {msg_short}</tspan>'
                f"</text>"
            )

    # Architectural acoustic walnut wood slats on center-right wall (x=68..220, y=3..86)
    slats = "".join(
        f'<rect x="{x}" y="3" width="3" height="83" fill="{pal["slat_wood"]}"/>'
        f'<rect x="{x}" y="3" width="1" height="83" fill="{pal["slat_wood_hi"]}" opacity="0.55"/>'
        for x in range(69, 220, 4)
    )

    # Floor planks
    planks = "".join(
        f'<rect x="{x}" y="{y}" width="42" height="1" fill="{pal["floor_line"]}"/>'
        for row_i, y in enumerate((93, 98, 103, 108))
        for x in range(-((row_i * 15) % 30), 220, 44)
    )

    weather_line = f'{weather["city"].upper()} · {weather["temp_c"]}°C · {weather["label"].upper()}'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="448" viewBox="0 0 880 448" role="img" aria-label="{esc(profile["name"])}&apos;s Mac &amp; Horology Pixel Studio">
  <style>
    .cloud {{ animation: drift linear infinite; }}
    @keyframes drift {{ from {{ transform: translateX(-14px); }} to {{ transform: translateX(52px); }} }}
    .tw {{ animation: tw 2.6s ease-in-out infinite; }}
    @keyframes tw {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.2; }} }}
    .rain {{ animation: rain 1.05s linear infinite; }}
    @keyframes rain {{ from {{ transform: translate(0px, 0px); }} to {{ transform: translate(-4px, 42px); }} }}
    .flash {{ animation: flash 7s ease-in-out infinite; }}
    @keyframes flash {{ 0%,92%,100% {{ opacity: 0; }} 94% {{ opacity: 0.45; }} 96% {{ opacity: 0.1; }} 97% {{ opacity: 0.35; }} }}

    .scroll {{ animation: scroll {scroll_dur:.1f}s linear infinite; }}
    @keyframes scroll {{ from {{ transform: translateY(0px); }} to {{ transform: translateY(-{scroll_dist}px); }} }}
    .blink {{ animation: blink 1.1s steps(1) infinite; }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    .flicker {{ animation: fl 4s ease-in-out infinite; }}
    @keyframes fl {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.74; }} }}
    .steam {{ animation: steam 2.6s ease-out infinite; }}
    @keyframes steam {{ from {{ transform: translateY(0px); opacity: 0.65; }} to {{ transform: translateY(-7px); opacity: 0; }} }}
    .sway {{ transform-origin: 22px 82px; animation: sway 5.4s ease-in-out infinite; }}
    @keyframes sway {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(2.2deg); }} }}

    /* Iron Man Arc Reactor firefly-like organic glow-and-dim bloom, rotating iris, and outward room conduits */
    .arc-core-pulse {{ animation: fireflyCore 4.4s ease-in-out infinite; }}
    @keyframes fireflyCore {{
      0%, 14% {{ opacity: 0.24; }}
      42%, 54% {{ opacity: 1; }}
      84%, 100% {{ opacity: 0.24; }}
    }}
    .arc-spark {{ animation: fireflySpark 4.4s ease-in-out infinite; }}
    @keyframes fireflySpark {{
      0%, 18% {{ opacity: 0.12; }}
      44%, 52% {{ opacity: 1; }}
      80%, 100% {{ opacity: 0.12; }}
    }}
    .arc-halo-pulse {{ transform-origin: 336px 68px; animation: fireflyHalo 4.4s ease-in-out infinite; }}
    @keyframes fireflyHalo {{
      0%, 14% {{ opacity: 0.12; transform: scale(0.76); }}
      44%, 54% {{ opacity: 1; transform: scale(1.22); }}
      84%, 100% {{ opacity: 0.12; transform: scale(0.76); }}
    }}
    .arc-spin {{ animation: watchSpin 16s linear infinite; }}
    .arc-node {{ animation: fireflyCore 4.4s ease-in-out infinite; }}
    .energy-flow {{ animation: energyFlow 2.4s linear infinite; }}
    @keyframes energyFlow {{ from {{ stroke-dashoffset: 48; }} to {{ stroke-dashoffset: 0; }} }}

    /* All 3 luxury watches rotating continuously in sync */
    .watch-spin {{ animation: watchSpin 10s linear infinite; }}
    @keyframes watchSpin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}

    /* Audiophile vinyl turntable platter, floating music notes, and gentle bonsai sway */
    .vinyl-spin {{ animation: watchSpin 4.5s linear infinite; }}
    .note-float {{ animation: noteFloat 3.8s ease-out infinite; }}
    @keyframes noteFloat {{ 0% {{ transform: translate(0px, 0px); opacity: 0; }} 25% {{ opacity: 0.85; }} 100% {{ transform: translate(5px, -16px); opacity: 0; }} }}
    .bonsai-sway {{ transform-origin: 812px 210px; animation: bonsaiSway 6.2s ease-in-out infinite; }}
    @keyframes bonsaiSway {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(1.6deg); }} }}

    /* Electronic HUD display sweep, telemetry bars, and Iron Man capsule scan ring */
    .hud-scan {{ animation: hudScan 4.8s ease-in-out infinite; }}
    @keyframes hudScan {{ 0% {{ transform: translateX(0px); }} 65%,100% {{ transform: translateX(255px); }} }}
    .hud-dot {{ animation: hudDot 1.8s ease-in-out infinite; }}
    @keyframes hudDot {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
    .eq1 {{ transform-origin: 568px 55px; animation: eqPulse 1.1s ease-in-out infinite; }}
    .eq2 {{ transform-origin: 573px 55px; animation: eqPulse 0.85s ease-in-out -0.3s infinite; }}
    .eq3 {{ transform-origin: 578px 55px; animation: eqPulse 1.3s ease-in-out -0.6s infinite; }}
    .eq4 {{ transform-origin: 583px 55px; animation: eqPulse 0.95s ease-in-out -0.15s infinite; }}
    @keyframes eqPulse {{ 0%,100% {{ transform: scaleY(0.32); }} 50% {{ transform: scaleY(1); }} }}
    /* Iron Man helmet eyes powering up and pulsing with bright arc-cyan luminescence */
    .im-eye-core {{ animation: imEyeCore 5.2s ease-in-out infinite; }}
    @keyframes imEyeCore {{
      0%, 52% {{ opacity: 1; }}
      64%, 72% {{ opacity: 0.16; }}
      78% {{ opacity: 1; }}
      82% {{ opacity: 0.68; }}
      86%, 100% {{ opacity: 1; }}
    }}
    .im-eye-halo {{ animation: imEyeHalo 5.2s ease-in-out infinite; }}
    @keyframes imEyeHalo {{
      0%, 52% {{ opacity: 1; }}
      64%, 72% {{ opacity: 0.08; }}
      78% {{ opacity: 1; }}
      82% {{ opacity: 0.55; }}
      86%, 100% {{ opacity: 1; }}
    }}

    /* Owl animations (daytime sleeping vs nighttime active) */
    .owl-breathe {{ transform-origin: 744px 376px; animation: owlBr 4.2s ease-in-out infinite; }}
    @keyframes owlBr {{ 0%,100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(1.035); }} }}
    .owl-head-sleep {{ transform-origin: 744px 326px; animation: owlNod 6.5s ease-in-out infinite; }}
    @keyframes owlNod {{ 0%,100% {{ transform: rotate(0deg) translateY(0px); }} 50% {{ transform: rotate(2.5deg) translateY(1.5px); }} }}
    .owl-head-active {{ transform-origin: 744px 326px; animation: owlTilt 7.5s ease-in-out infinite; }}
    @keyframes owlTilt {{
      0%, 22% {{ transform: rotate(0deg); }}
      32%, 44% {{ transform: rotate(-10deg); }}
      56%, 68% {{ transform: rotate(9deg); }}
      78%, 100% {{ transform: rotate(0deg); }}
    }}
    .owl-alert {{ transform-origin: 744px 376px; animation: owlAlert 4.5s ease-in-out infinite; }}
    @keyframes owlAlert {{ 0%,100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(1.02); }} }}
    .owl-blink {{ animation: owlBlink 4.2s steps(1) infinite; }}
    @keyframes owlBlink {{ 0%, 91%, 100% {{ opacity: 1; }} 93%, 96% {{ opacity: 0.08; }} }}
    .owl-glance {{ animation: owlGlance 6s ease-in-out infinite; }}
    @keyframes owlGlance {{ 0%, 30%, 100% {{ transform: translateX(0px); }} 42%, 56% {{ transform: translateX(1.6px); }} 70%, 84% {{ transform: translateX(-1.6px); }} }}
    .owl-wing-l {{ transform-origin: 726px 330px; animation: wingL 8.5s ease-in-out infinite; }}
    @keyframes wingL {{ 0%, 72%, 100% {{ transform: rotate(0deg); }} 80% {{ transform: rotate(10deg); }} 88% {{ transform: rotate(-2deg); }} }}
    .owl-wing-r {{ transform-origin: 762px 330px; animation: wingR 8.5s ease-in-out infinite; }}
    @keyframes wingR {{ 0%, 72%, 100% {{ transform: rotate(0deg); }} 80% {{ transform: rotate(-10deg); }} 88% {{ transform: rotate(2deg); }} }}

    /* Ragdoll Cat animations (daytime sleeping vs nighttime active choreography) */
    .cat-breathe {{ transform-origin: 744px 404px; animation: catBr 3.8s ease-in-out infinite; }}
    @keyframes catBr {{ 0%,100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(1.045); }} }}
    .cat-tail-sleep {{ transform-origin: 702px 394px; animation: bTailSlp 4.4s ease-in-out infinite; }}
    @keyframes bTailSlp {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(-8deg); }} }}
    .cat-sit {{ animation: bPoseSit 18s steps(1) infinite; }}
    @keyframes bPoseSit {{ 0%, 51.9% {{ opacity: 1; }} 52%, 91.9% {{ opacity: 0; }} 92%, 100% {{ opacity: 1; }} }}
    .cat-play {{ animation: bPosePlay 18s steps(1) infinite; }}
    @keyframes bPosePlay {{ 0%, 51.9% {{ opacity: 0; }} 52%, 91.9% {{ opacity: 1; }} 92%, 100% {{ opacity: 0; }} }}
    .cat-tail-sit {{ transform-origin: 712px 396px; animation: bTailSit 2.6s ease-in-out infinite; }}
    @keyframes bTailSit {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(12deg); }} }}
    .cat-tail-play {{ transform-origin: 708px 382px; animation: bTailPlay 1.2s ease-in-out infinite; }}
    @keyframes bTailPlay {{ 0%,100% {{ transform: rotate(-10deg); }} 50% {{ transform: rotate(12deg); }} }}
    .cat-blink {{ animation: bBlink 3.8s steps(1) infinite; }}
    @keyframes bBlink {{ 0%, 92%, 100% {{ opacity: 1; }} 94%, 97% {{ opacity: 0.08; }} }}
    .cat-bat {{ transform-origin: 764px 392px; animation: bBat 0.95s ease-in-out infinite; }}
    @keyframes bBat {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(-14deg) translateX(3px); }} }}
    .ball-roll {{ animation: ballRoll 18s ease-in-out infinite; }}
    @keyframes ballRoll {{
      0%, 52% {{ transform: translateX(0px); }}
      58% {{ transform: translateX(18px); }}
      65% {{ transform: translateX(6px); }}
      74% {{ transform: translateX(22px); }}
      84% {{ transform: translateX(10px); }}
      92%, 100% {{ transform: translateX(0px); }}
    }}
    .zzz {{ animation: zzz 3.4s ease-out infinite; }}
    @keyframes zzz {{ 0% {{ transform: translate(0px, 0px); opacity: 0; }} 28% {{ opacity: 0.9; }} 100% {{ transform: translate(6px, -16px); opacity: 0; }} }}

    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs>
    <clipPath id="{clip_room}"><rect width="880" height="448" rx="14"/></clipPath>
    <clipPath id="{clip_sky}"><rect x="9" y="12" width="46" height="42"/></clipPath>
    <clipPath id="{clip_screen}"><rect x="314" y="167" width="260" height="90"/></clipPath>
  </defs>

  <g clip-path="url(#{clip_room})">
    <!-- PIXEL ARCHITECTURE (220x112 scaled 4x -> 880x448) -->
    <g transform="scale(4)" shape-rendering="crispEdges">
      <!-- Left Smooth Plaster Wall -->
      <rect x="0" y="0" width="68" height="88" fill="{pal["wall_plaster"]}"/>
      <rect x="0" y="0" width="68" height="3" fill="{pal["wall_plaster_hi"]}"/>
      <!-- Right Modern Acoustic Walnut Wood-Slat Wall -->
      <rect x="68" y="0" width="152" height="88" fill="{pal["slat_felt"]}"/>
      {slats}
      <!-- Warm Ambient LED Cove Strip (top & vertical seam) -->
      <rect x="67" y="3" width="1" height="83" fill="{pal["led_glow"]}" opacity="0.65"/>
      <rect x="64" y="3" width="3" height="83" fill="{pal["led_glow"]}" opacity="{pal["led_op"]}"/>
      <rect x="68" y="2" width="152" height="1" fill="{pal["led_glow"]}" opacity="0.5"/>
      <!-- Baseboard & Wood Floor -->
      <rect x="0" y="86" width="220" height="2" fill="{pal["baseboard"]}"/>
      <rect x="0" y="88" width="220" height="24" fill="{pal["floor"]}"/>
      {planks}

      <!-- ARCHITECTURAL WEATHER WINDOW (Coimbatore live sky) -->
      <rect x="6" y="9" width="52" height="48" fill="{pal["window_frame"]}"/>
      <rect x="7" y="10" width="50" height="46" fill="{pal["window_trim"]}"/>
      <rect x="8" y="11" width="48" height="44" fill="{pal["window_frame"]}"/>
      {render_weather_window(weather, clip_sky)}
      <!-- Sheer vertical curtain edge inside left of window -->
      <rect x="9" y="12" width="4" height="42" fill="{pal["curtain"]}" opacity="0.72"/>
      <rect x="11" y="12" width="1" height="42" fill="{pal["curtain_fold"]}" opacity="0.75"/>
      <!-- Sleek Window Mullions -->
      <rect x="31" y="12" width="2" height="42" fill="{pal["window_frame"]}"/>
      <rect x="9" y="32" width="46" height="2" fill="{pal["window_frame"]}"/>
      <!-- Glass glints -->
      <rect x="15" y="15" width="2" height="1" fill="#ffffff" opacity="0.35"/>
      <rect x="36" y="36" width="2" height="1" fill="#ffffff" opacity="0.28"/>
      <!-- Minimalist Window Sill -->
      <rect x="4" y="57" width="56" height="3" fill="{pal["window_sill"]}"/>
      <rect x="5" y="60" width="54" height="1" fill="{pal["desk_edge"]}"/>

      <!-- FLOATING MODERN WALNUT DESK -->
      <rect x="57" y="99" width="102" height="3" fill="#000000" opacity="0.28"/>
      <!-- Warm LED under-desk glow -->
      <rect x="64" y="84" width="88" height="3" fill="{pal["led_glow"]}" opacity="{pal["led_op"]}"/>
      <!-- Minimalist matte black steel legs -->
      <rect x="60" y="83" width="3" height="17" fill="{pal["desk_leg"]}"/>
      <rect x="152" y="83" width="3" height="17" fill="{pal["desk_leg"]}"/>
      <rect x="63" y="84" width="89" height="2" fill="{pal["desk_leg"]}"/>
      <!-- Thick walnut tabletop -->
      <rect x="56" y="78" width="102" height="4" fill="{pal["desk_top"]}"/>
      <rect x="56" y="82" width="102" height="2" fill="{pal["desk_edge"]}"/>
      <!-- Dark wool felt desk mat -->
      <rect x="77" y="79" width="58" height="2" fill="{pal["desk_mat"]}"/>

      <!-- SLEEK ARCHITECT LAMP (left corner of desk) -->
      <rect x="60" y="76" width="8" height="2" fill="#334155"/>
      <rect x="63" y="62" width="2" height="14" fill="#475569"/>
      <rect x="64" y="56" width="2" height="7" fill="#64748b"/>
      <rect x="65" y="54" width="6" height="2" fill="#475569"/>
      <rect x="68" y="56" width="5" height="2" fill="#d4af37"/>
      <rect x="69" y="58" width="3" height="1" fill="#fef08a"/>
      <g class="flicker">
        <polygon points="68,59 73,59 80,78 60,78" fill="#fbbf24" opacity="{pal["lamp_glow_op"]}"/>
      </g>

      <!-- APPLE MAC STUDIO DISPLAY / iMAC -->
      <!-- Subtle screen ambient halo -->
      <rect x="72" y="30" width="78" height="44" fill="#38bdf8" opacity="0.08"/>
      <!-- Tapered brushed aluminum Apple stand -->
      <rect x="108" y="73" width="6" height="5" fill="{pal["alu_mid"]}"/>
      <rect x="108" y="73" width="2" height="5" fill="{pal["alu_light"]}"/>
      <rect x="102" y="77" width="18" height="2" fill="{pal["alu_light"]}"/>
      <rect x="102" y="78" width="18" height="1" fill="{pal["alu_dark"]}"/>
      <!-- Ultra-thin aluminum chassis edge -->
      <rect x="73" y="31" width="76" height="43" fill="{pal["alu_mid"]}"/>
      <!-- Black glass display bezel -->
      <rect x="74" y="32" width="74" height="36" fill="#0d111a"/>
      <!-- Top webcam dot -->
      <rect x="110" y="32" width="2" height="1" fill="#334155"/>
      <!-- Iconic Silver Aluminum Chin -->
      <rect x="74" y="68" width="74" height="5" fill="{pal["alu_light"]}"/>
      <rect x="74" y="72" width="74" height="1" fill="{pal["alu_dark"]}"/>

      <!-- Clean Minimalist macOS Desktop + Full Terminal Window (no dock clutter) -->
      <rect x="76" y="34" width="70" height="32" fill="#0d1320"/>
      <!-- macOS Menu Bar -->
      <rect x="76" y="34" width="70" height="3" fill="#090d16"/>
      <rect x="78" y="35" width="1" height="1" fill="#f8fafc"/>
      <rect x="81" y="35" width="4" height="1" fill="#cbd5e1"/>
      <rect x="87" y="35" width="3" height="1" fill="#94a3b8"/>
      <rect x="139" y="35" width="5" height="1" fill="#cbd5e1"/>
      <!-- Full macOS Terminal Window -->
      <rect x="78" y="38" width="66" height="27" fill="#0b101b"/>
      <rect x="78" y="38" width="66" height="4" fill="#1a2234"/>
      <rect x="80" y="39" width="1" height="1" fill="#ff5f56"/>
      <rect x="82" y="39" width="1" height="1" fill="#ffbd2e"/>
      <rect x="84" y="39" width="1" height="1" fill="#27c93f"/>

      <!-- APPLE MAGIC KEYBOARD & MAGIC TRACKPAD -->
      <rect x="84" y="78" width="32" height="2" fill="{pal["alu_light"]}"/>
      <rect x="85" y="78" width="30" height="1" fill="#475569"/>
      <rect x="120" y="78" width="9" height="2" fill="{pal["alu_light"]}"/>
      <rect x="121" y="78" width="7" height="1" fill="{pal["alu_dark"]}"/>

      <!-- STEAMING CERAMIC COFFEE MUG ON COASTER -->
      <rect x="140" y="77" width="11" height="1" fill="#8b5a33"/>
      <rect x="142" y="71" width="7" height="6" fill="{pal["mug_body"]}"/>
      <rect x="142" y="71" width="2" height="6" fill="{pal["mug_shade"]}" opacity="0.4"/>
      <rect x="143" y="71" width="5" height="1" fill="#5c3a21"/>
      <rect x="149" y="72" width="2" height="3" fill="{pal["mug_shade"]}"/>
      <rect x="144" y="73" width="3" height="2" fill="{pal["mug_accent"]}"/>
      <g class="steam" style="animation-delay:0s">
        <rect x="144" y="68" width="1" height="2" fill="#e2e8f0"/>
        <rect x="145" y="66" width="1" height="2" fill="#e2e8f0"/>
      </g>
      <g class="steam" style="animation-delay:-1.3s">
        <rect x="147" y="67" width="1" height="2" fill="#cbd5e1"/>
        <rect x="146" y="65" width="1" height="2" fill="#cbd5e1"/>
      </g>

    </g>

    <!-- CRISP VECTOR OVERLAYS (880x448) -->
    <!-- Crisp Iconic Apple Logo centered on the Mac's silver aluminum chin -->
    <g transform="translate(444, 281.5) scale(0.56)" fill="#334155">
      <path d="M 3.2,-12.5 C 4.3,-13.8 5.0,-15.6 4.8,-17.4 C 3.2,-17.3 1.3,-16.3 0.2,-15.0 C -0.8,-13.8 -1.6,-12.0 -1.3,-10.3 C 0.4,-10.2 2.1,-11.2 3.2,-12.5 Z"/>
      <path d="M 8.6,-1.6 C 8.6,-5.1 11.4,-6.8 11.6,-6.9 C 9.9,-9.3 7.4,-9.6 6.5,-9.7 C 4.3,-9.9 2.2,-8.4 1.1,-8.4 C 0.0,-8.4 -1.7,-9.7 -3.5,-9.6 C -5.8,-9.6 -8.0,-8.2 -9.2,-6.1 C -11.7,-1.8 -9.8,4.6 -7.4,8.1 C -6.2,9.8 -4.8,11.7 -3.0,11.6 C -1.2,11.5 -0.5,10.5 1.7,10.5 C 3.8,10.5 4.4,11.6 6.3,11.6 C 8.2,11.5 9.4,9.8 10.6,8.1 C 12.0,6.1 12.5,4.2 12.6,4.1 C 12.5,4.0 8.6,2.5 8.6,-1.6 Z"/>
    </g>

    <!-- Stark Arc Reactor & Animated Room Power Conduits -->
    {render_arc_reactor_and_conduits(pal)}

    <!-- Animated Stark Electronic OLED Telemetry Display above Mac -->
    {render_electronic_hud_display(profile, weather, pal)}

    <!-- Compact Horizontal 3-Watch Luxury Display Case -->
    {render_watch_winder_cabinet(pal)}

    <!-- Floating Walnut Shelf: Audiophile Spinning Vinyl Turntable + Sculpted Bonsai Tree -->
    {render_turntable_bonsai_shelf(pal)}

    <!-- Fluted Walnut Credenza showcasing Realistic Iron Man Helmet with Glowing Eyes -->
    {render_ironman_credenza(pal)}

    <!-- Studio Owl perched on the wooden window sill (sleeps by day, awake by night) -->
    {render_windowsill_owl(weather["is_day"])}

    <!-- Silky Cream Seal-Point Ragdoll Cat on rug (sleeps by day, active by night) -->
    {render_ragdoll_cat(weather["is_day"], pal)}

    <!-- macOS Terminal Header & Scrolling Commits -->
    <text x="352" y="162" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="8.5" font-weight="700" fill="#94a3b8">keshav@mac — git log --oneline</text>
    <rect class="blink" x="518" y="155" width="5" height="8.5" fill="#34d399"/>

    <g clip-path="url(#{clip_screen})">
      <g class="scroll">
        {"".join(rendered_lines)}
      </g>
    </g>

    <!-- Outer crisp border -->
    <rect x="0.5" y="0.5" width="879" height="447" rx="14" fill="none" stroke="{pal["card_border"]}" stroke-width="1"/>
  </g>
</svg>
'''


# --- 2. CREATIVE CLICKABLE SOCIAL HARDWARE KEYCAP DECK (211x58 each) ---
def build_social_keycap_svg(
    mode: str,
    kind: str,
    title: str,
    subtitle: str,
    accent: str,
) -> str:
    pal = THEMES[mode]
    if kind == "github":
        # Crisp pixel Octocat silhouette (10x10 scaled 2x)
        icon = (
            f'<rect x="2" y="1" width="2" height="2" fill="{accent}"/>'
            f'<rect x="6" y="1" width="2" height="2" fill="{accent}"/>'
            f'<rect x="1" y="2" width="8" height="5" fill="{accent}"/>'
            f'<rect x="2" y="7" width="6" height="2" fill="{accent}"/>'
            f'<rect x="3" y="4" width="1" height="1" fill="{pal["card_panel"]}"/>'
            f'<rect x="6" y="4" width="1" height="1" fill="{pal["card_panel"]}"/>'
            f'<rect x="0" y="6" width="1" height="2" fill="{accent}"/>'
            f'<rect x="1" y="7" width="1" height="2" fill="{accent}"/>'
            f'<rect x="3" y="9" width="1" height="1" fill="{accent}"/>'
            f'<rect x="6" y="9" width="1" height="1" fill="{accent}"/>'
        )
    elif kind == "portfolio":
        # Crisp pixel compass / sparkle globe
        icon = (
            f'<rect x="3" y="1" width="4" height="1" fill="{accent}"/>'
            f'<rect x="2" y="2" width="6" height="6" fill="none" stroke="{accent}" stroke-width="1"/>'
            f'<rect x="1" y="3" width="1" height="4" fill="{accent}"/>'
            f'<rect x="8" y="3" width="1" height="4" fill="{accent}"/>'
            f'<rect x="3" y="8" width="4" height="1" fill="{accent}"/>'
            f'<rect x="4" y="2" width="2" height="6" fill="{accent}" opacity="0.45"/>'
            f'<rect x="2" y="4" width="6" height="2" fill="{accent}" opacity="0.45"/>'
            f'<rect x="4" y="4" width="2" height="2" fill="{accent}"/>'
        )
    elif kind == "linkedin":
        # Crisp pixel "in" monogram
        icon = (
            f'<rect x="1" y="1" width="2" height="2" fill="{accent}"/>'
            f'<rect x="1" y="4" width="2" height="5" fill="{accent}"/>'
            f'<rect x="4" y="4" width="2" height="5" fill="{accent}"/>'
            f'<rect x="6" y="4" width="2" height="1" fill="{accent}"/>'
            f'<rect x="7" y="5" width="2" height="4" fill="{accent}"/>'
        )
    else:
        # Crisp pixel envelope
        icon = (
            f'<rect x="1" y="2" width="8" height="6" fill="none" stroke="{accent}" stroke-width="1.2"/>'
            f'<rect x="2" y="3" width="1" height="1" fill="{accent}"/>'
            f'<rect x="3" y="4" width="1" height="1" fill="{accent}"/>'
            f'<rect x="4" y="5" width="2" height="1" fill="{accent}"/>'
            f'<rect x="6" y="4" width="1" height="1" fill="{accent}"/>'
            f'<rect x="7" y="3" width="1" height="1" fill="{accent}"/>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="211" height="58" viewBox="0 0 211 58" role="img" aria-label="{esc(title)}: {esc(subtitle)}">
  <!-- 3D Tactile Keycap Base Shadow -->
  <rect x="0.5" y="3.5" width="210" height="54" rx="10" fill="{pal["card_bevel"]}" stroke="{pal["card_border"]}" stroke-width="1"/>
  <!-- Keycap Top Face -->
  <rect x="0.5" y="0.5" width="210" height="52" rx="10" fill="{pal["card_bg"]}" stroke="{pal["card_border_hi"]}" stroke-width="1"/>
  <!-- Top Accent Status Bar -->
  <rect x="12" y="1" width="38" height="2.2" rx="1" fill="{accent}"/>
  <!-- Recessed Icon Key -->
  <rect x="11" y="10" width="34" height="34" rx="7" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1"/>
  <g transform="translate(18, 17) scale(2)" shape-rendering="crispEdges">
    {icon}
  </g>
  <!-- Title & Handle -->
  <text x="55" y="25" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13" font-weight="800" fill="{pal["text_primary"]}">{esc(title)}</text>
  <text x="55" y="41" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.2" fill="{pal["text_secondary"]}">{esc(subtitle)}</text>
  <!-- Live LED + Diagonal Launch Arrow -->
  <circle cx="192" cy="17" r="2.6" fill="{accent}"/>
  <text x="195" y="41" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12" font-weight="700" fill="{pal["text_muted"]}" text-anchor="end">↗</text>
</svg>
'''


# --- 3. STUDIO ABOUT CARD (880x148) ---
def build_studio_about_svg(
    mode: str,
    profile: dict[str, Any],
    weather: dict[str, Any],
) -> str:
    pal = THEMES[mode]
    bio_lines = wrap_text(profile["bio"], 76)
    bio_svg = "".join(
        f'<text x="122" y="{76 + i * 20}" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica Neue,sans-serif" '
        f'font-size="14" fill="{pal["text_secondary"]}">{esc(line)}</text>'
        for i, line in enumerate(bio_lines)
    )
    meta = (
        f'{profile["location"]}  ·  {profile["company"]}  ·  '
        f'{profile["followers"]} followers  ·  {profile["public_repos"]} repositories'
    )
    weather_pill = f'{weather["city"]} · {weather["temp_c"]}°C · {weather["label"]}'
    pill_w = max(195, int(len(weather_pill) * 7.6 + 38))
    pill_x = 880 - 22 - pill_w

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="148" viewBox="0 0 880 148" role="img" aria-label="About {esc(profile["name"])}">
  <rect x="0.5" y="0.5" width="879" height="147" rx="12" fill="{pal["card_bg"]}" stroke="{pal["card_border"]}" stroke-width="1"/>
  <!-- Corner brass pixel accents -->
  <g shape-rendering="crispEdges" fill="{pal["accent_gold"]}">
    <rect x="8" y="8" width="6" height="2"/><rect x="8" y="8" width="2" height="6"/>
    <rect x="866" y="8" width="6" height="2"/><rect x="870" y="8" width="2" height="6"/>
    <rect x="8" y="138" width="6" height="2"/><rect x="8" y="134" width="2" height="6"/>
    <rect x="866" y="138" width="6" height="2"/><rect x="870" y="134" width="2" height="6"/>
  </g>

  <!-- Left Pixel Emblem (fedora hat + terminal prompt) -->
  <rect x="26" y="34" width="76" height="76" rx="10" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1.5"/>
  <g transform="translate(36, 44) scale(4)" shape-rendering="crispEdges">
    <rect x="4" y="1" width="6" height="1" fill="{pal["accent_purple"]}"/>
    <rect x="3" y="2" width="8" height="3" fill="{pal["accent_purple"]}"/>
    <rect x="3" y="4" width="8" height="1" fill="{pal["accent_gold"]}"/>
    <rect x="1" y="5" width="12" height="1" fill="{pal["accent_purple"]}"/>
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

  <!-- Live Coimbatore Weather & IST Status Pill -->
  <rect x="{pill_x}" y="27" width="{pill_w}" height="26" rx="6" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1"/>
  <circle cx="{pill_x + 14}" cy="40" r="4" fill="{pal["accent_green"]}"/>
  <text x="{pill_x + 25}" y="44" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" font-weight="600" fill="{pal["text_secondary"]}">{esc(weather_pill)}</text>

  <!-- Bio -->
  {bio_svg}

  <!-- Metadata Strip -->
  <text x="122" y="126" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" fill="{pal["text_muted"]}">{esc(meta)}</text>
</svg>
'''


# --- 4. PIXEL HUD (880x114) ---
def build_pixel_hud_svg(mode: str, stats: dict[str, int]) -> str:
    pal = THEMES[mode]
    star_word = "star" if stats["stars"] == 1 else "stars"
    cards = [
        ("CONTRIBUTIONS", str(stats["contributions_year"]), "past 12 months", pal["accent_green"], "commit"),
        ("PULL REQUESTS", str(stats["prs"]), "authored", pal["accent_purple"], "pr"),
        ("REPOSITORIES", str(stats["public_repos"]), f'{stats["stars"]} {star_word} total', pal["accent_cyan"], "repo"),
        ("BEST STREAK", f'{stats["best_streak"]} days', f'current: {stats["current_streak"]}d', pal["accent_gold"], "flame"),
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
            f'<rect x="14" y="14" width="34" height="34" rx="7" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1"/>'
            f'<g transform="translate(19, 19) scale(2)" shape-rendering="crispEdges">{pixel_icon(icon_kind, color)}</g>'
            f'<text x="58" y="30" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="700" fill="{pal["text_muted"]}" letter-spacing="0.8">{esc(label)}</text>'
            f'<text x="58" y="52" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="22" font-weight="800" fill="{pal["text_primary"]}">{esc(value)}</text>'
            f'<rect x="14" y="72" width="{card_w - 28}" height="1" fill="{pal["card_border"]}"/>'
            f'<rect x="14" y="72" width="38" height="2" fill="{color}"/>'
            f'<text x="14" y="96" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" fill="{pal["text_secondary"]}">{esc(sub)}</text>'
            f"</g>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="114" viewBox="0 0 880 114" role="img" aria-label="Contributions, pull requests, repositories and best streak">
  {"".join(parts)}
</svg>
'''


# --- 5. STUDIO LOG WITH LIVE COMMIT-EATING SNAKE (880x222) ---
def compute_snake_path(weeks: list[list[dict[str, Any]]]) -> list[tuple[int, int]]:
    """
    Build a continuous 1-step Manhattan snake path across the 26x7 grid that visits
    every single cell in clean boustrophedon columns so the snake smoothly eats
    every single commit on the board!
    """
    num_cols = len(weeks)
    path: list[tuple[int, int]] = []
    for c in range(num_cols):
        rows = range(7) if c % 2 == 0 else range(6, -1, -1)
        for r in rows:
            path.append((c, r))
    return path


def build_studio_log_svg(
    mode: str,
    days: list[dict[str, Any]],
    stats: dict[str, int],
) -> str:
    pal = THEMES[mode]
    heat = pal["heat"]
    snake_cols = pal["snake"]

    sorted_days = sorted(days, key=lambda d: d["date"])
    if len(sorted_days) > 182:
        tail = sorted_days[-189:]
        start_idx = 0
        for idx, d in enumerate(tail):
            try:
                if dt.date.fromisoformat(d["date"]).weekday() == 6:
                    start_idx = idx
                    break
            except ValueError:
                pass
        grid_days = tail[start_idx:]
        if len(grid_days) > 182:
            grid_days = grid_days[-182:]
            for idx, d in enumerate(grid_days):
                try:
                    if dt.date.fromisoformat(d["date"]).weekday() == 6:
                        grid_days = grid_days[idx:]
                        break
                except ValueError:
                    pass
    else:
        grid_days = sorted_days

    weeks: list[list[dict[str, Any]]] = []
    for i in range(0, len(grid_days), 7):
        weeks.append(grid_days[i : i + 7])
    weeks = weeks[-26:]

    cell = 14
    step = 18
    ox = 60
    oy = 66

    # Compute snake traversal path & exact arrival step for every (col, row)
    path = compute_snake_path(weeks)
    total_steps = max(1, len(path) - 1)
    visit_step: dict[tuple[int, int], int] = {pos: idx for idx, pos in enumerate(path)}

    # Compress path to corner waypoints so CSS keyframes stay super lean & 60fps smooth!
    def segment_keyframes(lag: int, name: str) -> str:
        # Collect (step_idx, col, row) for each corner where direction changes
        pts: list[tuple[int, int, int]] = []
        for idx in range(len(path)):
            p_idx = max(0, idx - lag)
            c, r = path[p_idx]
            if idx == 0 or idx == len(path) - 1:
                pts.append((idx, c, r))
            else:
                prev_c, prev_r = path[max(0, idx - 1 - lag)]
                next_c, next_r = path[max(0, idx + 1 - lag)]
                if (c - prev_c, r - prev_r) != (next_c - c, next_r - r):
                    pts.append((idx, c, r))

        # Run snake from 0%..94% of loop, then hold briefly off/reset at 95%..100%
        frames: list[str] = []
        for idx, c, r in pts:
            pct = (idx / total_steps) * 94.0
            tx = ox + c * step
            ty = oy + r * step
            frames.append(f"{pct:.2f}%{{transform:translate({tx}px,{ty}px)}}")
        # Hold at end then snap back cleanly at 100%
        end_c, end_r = path[max(0, len(path) - 1 - lag)]
        frames.append(
            f"96.50%{{transform:translate({ox + end_c * step}px,{oy + end_r * step}px);opacity:0}}"
        )
        start_c, start_r = path[0]
        frames.append(
            f"97.50%{{transform:translate({ox + start_c * step}px,{oy + start_r * step}px);opacity:0}}"
        )
        frames.append(
            f"100%{{transform:translate({ox + start_c * step}px,{oy + start_r * step}px);opacity:1}}"
        )
        return f"@keyframes {name}{{{''.join(frames)}}}"

    loop_dur = "22s"
    loop_delay = "-1.5s"
    css_parts: list[str] = []
    snake_rects: list[str] = []

    # Build 6 snake segments (tail first so head renders on top!)
    for lag in range(5, -1, -1) if path else []:
        kf_name = f"snk{lag}"
        css_parts.append(segment_keyframes(lag, kf_name))
        css_parts.append(f".{kf_name}{{animation:{kf_name} {loop_dur} linear {loop_delay} infinite}}")
        pad = 0 if lag == 0 else (1 if lag <= 2 else 2)
        size = cell - pad * 2
        col = snake_cols[lag]
        if lag == 0:
            # Glowing snake head with crisp pixel eyes!
            snake_rects.append(
                f'<g class="{kf_name}">'
                f'<rect x="0" y="0" width="{cell}" height="{cell}" rx="3" fill="{col}"/>'
                f'<rect x="3" y="3" width="2.5" height="2.5" fill="#0b0f17"/>'
                f'<rect x="8.5" y="3" width="2.5" height="2.5" fill="#0b0f17"/>'
                f"</g>"
            )
        else:
            snake_rects.append(
                f'<g class="{kf_name}">'
                f'<rect x="{pad}" y="{pad}" width="{size}" height="{size}" rx="2.5" fill="{col}"/>'
                f"</g>"
            )

    # Render heatmap tiles; every active commit tile gets eaten as the snake head passes!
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
                        f'<text x="{x}" y="56" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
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

            if lvl > 0 and (col_i, row_i) in visit_step:
                s_idx = visit_step[(col_i, row_i)]
                t_eat = (s_idx / total_steps) * 94.0
                t_before = max(0.0, t_eat - 0.15)
                t_after = min(95.5, t_eat + 0.45)
                cls = f"c{col_i}_{row_i}"
                css_parts.append(
                    f"@keyframes {cls}{{"
                    f"0%,{t_before:.2f}%{{fill:{fill}}}"
                    f"{t_eat:.2f}%{{fill:#a7f3d0}}"
                    f"{t_after:.2f}%,96.5%{{fill:{heat[0]}}}"
                    f"99%,100%{{fill:{fill}}}}}"
                    f".{cls}{{animation:{cls} {loop_dur} linear {loop_delay} infinite}}"
                )
                cells_svg.append(
                    f'<rect class="{cls}" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
                    f'fill="{fill}" stroke="{pal["heat_border"]}" stroke-width="0.6">'
                    f"<title>{date_str}: {cnt} contributions</title></rect>"
                )
            else:
                cells_svg.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
                    f'fill="{fill}" stroke="{pal["heat_border"]}" stroke-width="0.6">'
                    f"<title>{date_str}: {cnt} contributions</title></rect>"
                )

    weekday_svg = (
        f'<text x="48" y="{oy + 1 * step + 11}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">Mon</text>'
        f'<text x="48" y="{oy + 3 * step + 11}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">Wed</text>'
        f'<text x="48" y="{oy + 5 * step + 11}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">Fri</text>'
    )

    legend_x = 382
    legend_squares = "".join(
        f'<rect x="{legend_x + 36 + i * 15}" y="21" width="11" height="11" rx="2" fill="{heat[i]}" stroke="{pal["heat_border"]}" stroke-width="0.6"/>'
        for i in range(5)
    )

    summary_items = [
        ("THIS YEAR", f'{stats["contributions_year"]}', pal["accent_green"]),
        ("BEST STREAK", f'{stats["best_streak"]}d', pal["accent_gold"]),
        ("CURRENT STREAK", f'{stats["current_streak"]}d', pal["accent_cyan"]),
        ("ACTIVE DAYS", f'{stats["active_days"]}', pal["accent_purple"]),
    ]
    summary_svg: list[str] = []
    for idx, (lbl, val, col) in enumerate(summary_items):
        sx = 558 + (idx % 2) * 152
        sy = 62 + (idx // 2) * 68
        summary_svg.append(
            f'<rect x="{sx}" y="{sy}" width="142" height="58" rx="8" fill="{pal["card_panel"]}" stroke="{pal["card_border"]}" stroke-width="1"/>'
            f'<rect x="{sx}" y="{sy + 10}" width="3" height="38" rx="1" fill="{col}"/>'
            f'<text x="{sx + 14}" y="{sy + 23}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9.5" font-weight="700" fill="{pal["text_muted"]}" letter-spacing="0.6">{lbl}</text>'
            f'<text x="{sx + 14}" y="{sy + 46}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="20" font-weight="800" fill="{pal["text_primary"]}">{val}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="220" viewBox="0 0 880 220" role="img" aria-label="Studio Log with commit-eating snake across the last 26 weeks">
  <style>
    {"".join(css_parts)}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <rect x="0.5" y="0.5" width="879" height="219" rx="12" fill="{pal["card_bg"]}" stroke="{pal["card_border"]}" stroke-width="1"/>

  <!-- Header -->
  <text x="24" y="31" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{pal["text_primary"]}" letter-spacing="0.6">&gt; STUDIO LOG</text>
  <text x="{legend_x + 30}" y="31" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}" text-anchor="end">Less</text>
  {legend_squares}
  <text x="{legend_x + 116}" y="31" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10" fill="{pal["text_muted"]}">More</text>

  <!-- Vertical divider -->
  <line x1="540" y1="20" x2="540" y2="200" stroke="{pal["card_border"]}" stroke-width="1"/>

  <!-- Heatmap + Live Commit-Eating Snake -->
  {"".join(months_svg)}
  {weekday_svg}
  <g shape-rendering="crispEdges">
    {"".join(cells_svg)}
  </g>
  <g>
    {"".join(snake_rects)}
  </g>

  <!-- Right Panel Header & 2x2 Summary Tiles -->
  <text x="558" y="31" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{pal["text_primary"]}" letter-spacing="0.6">&gt; ACTIVITY SUMMARY</text>
  {"".join(summary_svg)}
</svg>
'''


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Fetching live data for @{USERNAME} ({CITY_DISPLAY})...")
    weather = fetch_weather()
    profile = fetch_github_profile()
    repos = fetch_repos()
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
        f"  Weather: {weather['city']} {weather['temp_c']}°C ({weather['label']}, "
        f"day={weather['is_day']}, time={weather['time_str']} IST)"
    )
    print(f"  Commits fetched: {len(commits)}")
    print(f"  Stats: {stats}")

    socials = [
        ("github", "GitHub", f"@{USERNAME}", "accent_green"),
        ("portfolio", "Portfolio", "vercel.app", "accent_cyan"),
        ("linkedin", "LinkedIn", "in/keshav-s", "accent_blue"),
        ("email", "Email", "kodewithkeshav", "accent_gold"),
    ]

    for mode in ("dark", "light"):
        pal = THEMES[mode]
        (OUT_DIR / f"pixel-room-{mode}.svg").write_text(
            build_pixel_room_svg(mode, profile, weather, commits),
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
        for skind, stitle, ssub, accent_key in socials:
            (OUT_DIR / f"social-{skind}-{mode}.svg").write_text(
                build_social_keycap_svg(mode, skind, stitle, ssub, pal[accent_key]),
                encoding="utf-8",
            )

    print(f"Generated 16 SVGs in {OUT_DIR}")


if __name__ == "__main__":
    main()
