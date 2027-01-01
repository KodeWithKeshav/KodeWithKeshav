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
    try:
        data = http_json(url)
        cur = data.get("current", {})
        code = int(cur.get("weather_code", 1))
        label, kind = WMO_WEATHER.get(code, ("Partly Cloudy", "partly"))
        temp = round(float(cur.get("temperature_2m", 28.0)))
        is_day = bool(cur.get("is_day", 1))
        local_time = str(cur.get("time", ""))
        hour, minute = now_ist.hour, now_ist.minute
        if "T" in local_time:
            try:
                tpart = local_time.split("T")[1]
                hour = int(tpart.split(":")[0])
                minute = int(tpart.split(":")[1])
            except (ValueError, IndexError):
                pass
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
    # Window glass interior: x=9..55 (w=46), y=12..54 (h=42)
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
    """Luxury 4-bay glass-front motorized watch winder cabinet (SVG 880x448 coords: x=636..852, y=36..244)."""
    # 4 distinct watches positioned at 2x2 bay centers
    watches = [
        # (cx, cy, case_col, bezel_col, dial_col, strap_col, hand_col, anim_class, delay, kind)
        (692, 96, "#cbd5e1", "#047857", "#065f46", "#94a3b8", "#f8fafc", "winder-cw", "0s", "diver"),
        (796, 96, "#eab308", "#ca8a04", "#1e3a8a", "#7c4a24", "#fde047", "winder-ccw", "-2.5s", "dress"),
        (692, 182, "#e2e8f0", "#1e293b", "#f8fafc", "#94a3b8", "#0f172a", "winder-ccw", "-1.2s", "panda"),
        (796, 182, "#e09f7d", "#b56e52", "#181d29", "#27272a", "#f5d0a9", "winder-cw", "-3.8s", "moon"),
    ]

    bays_svg: list[str] = []
    for cx, cy, case_c, bezel_c, dial_c, strap_c, hand_c, anim, delay, wkind in watches:
        # Recessed velvet drum bay
        bays_svg.append(
            f'<rect x="{cx - 42}" y="{cy - 34}" width="84" height="68" rx="6" fill="{pal["cab_bay"]}" stroke="#283347" stroke-width="1"/>'
            f'<circle cx="{cx}" cy="{cy}" r="27" fill="#0b0f17" stroke="#334155" stroke-width="1.5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="23" fill="#131926" stroke="#c9a347" stroke-opacity="0.35" stroke-width="1"/>'
        )
        # Rotating watch on velvet cushion
        extra_dial = ""
        if wkind == "diver":
            # Luminous dive markers + pip at 12
            extra_dial = (
                f'<rect x="-1.5" y="-13" width="3" height="2" fill="#fde047"/>'
                f'<rect x="-1" y="-9.5" width="2" height="2.5" fill="#f8fafc"/>'
                f'<rect x="7" y="-1" width="2.5" height="2" fill="#f8fafc"/>'
                f'<rect x="-9.5" y="-1" width="2.5" height="2" fill="#f8fafc"/>'
                f'<rect x="-1" y="7" width="2" height="2.5" fill="#f8fafc"/>'
            )
        elif wkind == "dress":
            # Gold baton indices
            extra_dial = (
                f'<rect x="-0.8" y="-9" width="1.6" height="3" fill="#fde047"/>'
                f'<rect x="-0.8" y="6" width="1.6" height="3" fill="#fde047"/>'
                f'<rect x="6" y="-0.8" width="3" height="1.6" fill="#fde047"/>'
                f'<rect x="-9" y="-0.8" width="3" height="1.6" fill="#fde047"/>'
            )
        elif wkind == "panda":
            # Red/blue GMT top bezel accent + iconic black chronograph subdials
            extra_dial = (
                f'<path d="M-12,-4 A12.5,12.5 0 0,1 12,-4" fill="none" stroke="#dc2626" stroke-width="2.6"/>'
                f'<circle cx="-4.5" cy="1" r="2.6" fill="#1e293b"/>'
                f'<circle cx="4.5" cy="1" r="2.6" fill="#1e293b"/>'
                f'<circle cx="0" cy="5.5" r="2.2" fill="#1e293b"/>'
            )
        else:
            # Golden moonphase arch & open-heart gear accent
            extra_dial = (
                f'<circle cx="0" cy="-4.5" r="3" fill="#1d4ed8"/>'
                f'<circle cx="0.6" cy="-5" r="1.7" fill="#fde047"/>'
                f'<circle cx="0" cy="4.5" r="2.4" fill="none" stroke="#e09f7d" stroke-width="1"/>'
            )

        bays_svg.append(
            f'<g transform="translate({cx}, {cy})">'
            f'<g class="{anim}" style="animation-delay:{delay}">'
            # Watch cushion + strap (vertical band)
            f'<rect x="-7" y="-21" width="14" height="42" rx="2" fill="{strap_c}"/>'
            f'<rect x="-5" y="-19" width="10" height="38" rx="1" fill="{strap_c}" opacity="0.7"/>'
            # Metallic lugs & crown
            f'<rect x="-9" y="-14" width="18" height="28" rx="3" fill="{case_c}"/>'
            f'<rect x="12" y="-2.5" width="3.5" height="5" rx="1" fill="{case_c}"/>'
            # Outer case & bezel
            f'<circle cx="0" cy="0" r="13.5" fill="{case_c}"/>'
            f'<circle cx="0" cy="0" r="12" fill="{bezel_c}"/>'
            # Dial
            f'<circle cx="0" cy="0" r="9.5" fill="{dial_c}"/>'
            f"{extra_dial}"
            # Watch hands (10:10 iconic horology pose!)
            f'<line x1="0" y1="0" x2="-4.5" y2="-4" stroke="{hand_c}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<line x1="0" y1="0" x2="5.5" y2="-4.5" stroke="{hand_c}" stroke-width="1.3" stroke-linecap="round"/>'
            f'<circle cx="0" cy="0" r="1.3" fill="#c9a347"/>'
            # Subtle sapphire crystal sheen
            f'<path d="M-6,-5 L-2,-8 L0,-6 L-4,-3 Z" fill="#ffffff" opacity="0.32"/>'
            f"</g></g>"
        )

    return (
        f'<g>'
        # Cabinet shadow on acoustic wall
        f'<rect x="640" y="42" width="214" height="214" rx="8" fill="#000000" opacity="0.28"/>'
        # Rich walnut cabinet body
        f'<rect x="634" y="36" width="220" height="214" rx="8" fill="{pal["cab_wood"]}" stroke="{pal["cab_wood_hi"]}" stroke-width="2"/>'
        # Gold inlaid frame
        f'<rect x="640" y="42" width="208" height="202" rx="5" fill="{pal["cab_velvet"]}" stroke="{pal["cab_trim"]}" stroke-opacity="0.55" stroke-width="1.2"/>'
        # Subtle warm interior cabinet downlights
        f'<rect x="676" y="43" width="32" height="3" rx="1" fill="#fde68a" opacity="0.8"/>'
        f'<rect x="780" y="43" width="32" height="3" rx="1" fill="#fde68a" opacity="0.8"/>'
        f'<polygon points="676,46 708,46 724,116 660,116" fill="#fde68a" opacity="0.06"/>'
        f'<polygon points="780,46 812,46 828,116 764,116" fill="#fde68a" opacity="0.06"/>'
        # 4 Rotating Watch Bays
        f'{"".join(bays_svg)}'
        # Subtle glass front diagonal sheen
        f'<polygon points="644,46 692,46 644,126" fill="#ffffff" opacity="0.045"/>'
        f'<polygon points="710,46 730,46 644,186 644,160" fill="#ffffff" opacity="0.03"/>'
        # Brass nameplate at bottom of cabinet
        f'<rect x="692" y="226" width="104" height="14" rx="2" fill="#1e1710" stroke="{pal["cab_trim"]}" stroke-opacity="0.7" stroke-width="0.8"/>'
        f'<text x="744" y="236" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="7.5" font-weight="700" fill="{pal["cab_trim"]}" text-anchor="middle" letter-spacing="1.2">WATCH WINDER</text>'
        f"</g>"
    )


def render_wall_clock(weather: dict[str, Any], pal: dict[str, Any]) -> str:
    """Small sleek horology wall clock showing live Coimbatore (IST) time + sweeping second hand."""
    cx, cy = 336, 67
    r = 26
    hour = weather["hour"] % 12
    minute = weather["minute"]
    hour_angle = (hour + minute / 60.0) * 30.0
    min_angle = minute * 6.0

    # 12 crisp hour markers
    ticks: list[str] = []
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        r_in = r - (5.5 if i % 3 == 0 else 3.5)
        r_out = r - 2
        x1 = cx + r_in * math.cos(ang)
        y1 = cy + r_in * math.sin(ang)
        x2 = cx + r_out * math.cos(ang)
        y2 = cy + r_out * math.sin(ang)
        sw = 2.0 if i % 3 == 0 else 1.1
        col = pal["clock_ring"] if i % 3 == 0 else pal["clock_tick"]
        ticks.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')

    return (
        f"<g>"
        # Shadow
        f'<circle cx="{cx + 2}" cy="{cy + 3}" r="{r + 2}" fill="#000000" opacity="0.25"/>'
        # Outer brass bezel & face
        f'<circle cx="{cx}" cy="{cy}" r="{r + 2}" fill="{pal["clock_ring"]}"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{pal["clock_face"]}"/>'
        f'{"".join(ticks)}'
        # Hour hand
        f'<g transform="translate({cx},{cy}) rotate({hour_angle:.1f})">'
        f'<line x1="0" y1="3" x2="0" y2="-13" stroke="{pal["clock_hand"]}" stroke-width="2.5" stroke-linecap="round"/>'
        f"</g>"
        # Minute hand
        f'<g transform="translate({cx},{cy}) rotate({min_angle:.1f})">'
        f'<line x1="0" y1="4" x2="0" y2="-18.5" stroke="{pal["clock_hand"]}" stroke-width="1.7" stroke-linecap="round"/>'
        f"</g>"
        # Sweeping emerald second hand (60s smooth sweep!)
        f'<g transform="translate({cx},{cy})">'
        f'<g class="sec-hand">'
        f'<line x1="0" y1="5" x2="0" y2="-20" stroke="{pal["accent_green"]}" stroke-width="1.1" stroke-linecap="round"/>'
        f"</g>"
        f'<circle cx="0" cy="0" r="2.2" fill="{pal["clock_ring"]}"/>'
        f"</g>"
        # Compact IST digital readout pill below clock (clean gap above Mac bezel)
        f'<rect x="{cx - 32}" y="{cy + 31}" width="64" height="15" rx="3" fill="{pal["card_bg"]}" stroke="{pal["card_border"]}" stroke-width="1"/>'
        f'<text x="{cx}" y="{cy + 41.5}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="8.5" font-weight="700" fill="{pal["text_primary"]}" text-anchor="middle">{weather["time_str"]} IST</text>'
        f"</g>"
    )


def render_tuxedo_cat() -> str:
    """
    Black & White Tuxedo Cat on the plush rug (pixel grid coords: x=160..212, y=72..106).
    Multi-activity 28-second CSS choreography:
      1) Curled up sleeping with breathing & floating Zzz (0%..36%, 92%..100%)
      2) Waking up & arched-back stretch with bright emerald eyes (36%..50%)
      3) Sitting upright showing white bib & socks, blinking & grooming paw (50%..74%)
      4) Playfully batting a tiny pixel yarn ball on the rug (74%..92%)
    """
    blk = "#141821"
    blk_hi = "#272e3f"
    wht = "#f8fafc"
    wht_sh = "#cbd5e1"
    pink = "#f48fb1"
    eye = "#34d399"

    # --- POSE 1: SLEEPING (curled tuxedo ball) ---
    pose_sleep = (
        '<g class="cat-sleep">'
        '<rect x="171" y="99" width="24" height="3" fill="#000000" opacity="0.28"/>'
        # Curled black tail with white tip
        '<g class="cat-tail-sleep">'
        f'<rect x="167" y="94" width="6" height="3" fill="{blk}"/>'
        f'<rect x="165" y="92" width="4" height="3" fill="{blk}"/>'
        f'<rect x="165" y="91" width="2" height="2" fill="{wht}"/>'
        "</g>"
        # Breathing body
        '<g class="cat-breathe">'
        f'<rect x="172" y="90" width="18" height="10" fill="{blk}"/>'
        f'<rect x="174" y="88" width="14" height="3" fill="{blk}"/>'
        f'<rect x="176" y="89" width="8" height="2" fill="{blk_hi}"/>'
        # White chest/belly patch & white tucked paws
        f'<rect x="175" y="97" width="11" height="3" fill="{wht}"/>'
        f'<rect x="188" y="98" width="4" height="2" fill="{wht}"/>'
        # Black head with white muzzle
        f'<rect x="186" y="90" width="10" height="8" fill="{blk}"/>'
        f'<rect x="187" y="89" width="8" height="2" fill="{blk}"/>'
        f'<rect x="189" y="95" width="5" height="3" fill="{wht}"/>'
        # Pointed ears
        f'<rect x="187" y="86" width="3" height="3" fill="{blk}"/>'
        f'<rect x="188" y="87" width="1" height="2" fill="{pink}"/>'
        f'<rect x="192" y="86" width="3" height="3" fill="{blk}"/>'
        f'<rect x="193" y="87" width="1" height="2" fill="{pink}"/>'
        # Closed sleepy eyes & pink nose
        f'<rect x="188" y="94" width="2" height="1" fill="{wht_sh}"/>'
        f'<rect x="192" y="94" width="2" height="1" fill="{wht_sh}"/>'
        f'<rect x="191" y="95" width="1" height="1" fill="{pink}"/>'
        "</g>"
        # Floating Zzz right above cat's head
        '<g class="zzz" style="animation-delay:0s">'
        '<rect x="194" y="82" width="3" height="1" fill="#e2e8f0"/>'
        '<rect x="195" y="83" width="1" height="1" fill="#e2e8f0"/>'
        '<rect x="194" y="84" width="3" height="1" fill="#e2e8f0"/>'
        "</g>"
        '<g class="zzz" style="animation-delay:-1.2s">'
        '<rect x="197" y="77" width="4" height="1" fill="#cbd5e1"/>'
        '<rect x="199" y="78" width="1" height="1" fill="#cbd5e1"/>'
        '<rect x="198" y="79" width="1" height="1" fill="#cbd5e1"/>'
        '<rect x="197" y="80" width="4" height="1" fill="#cbd5e1"/>'
        "</g>"
        "</g>"
    )

    # --- POSE 2: WAKING UP & BIG ARCHED STRETCH ---
    pose_wake = (
        '<g class="cat-wake">'
        '<rect x="169" y="99" width="28" height="3" fill="#000000" opacity="0.28"/>'
        # High proud black tail with white tip
        f'<rect x="171" y="77" width="2" height="11" fill="{blk}"/>'
        f'<rect x="170" y="75" width="2" height="3" fill="{wht}"/>'
        # Arched back
        f'<rect x="172" y="85" width="11" height="9" fill="{blk}"/>'
        f'<rect x="174" y="83" width="8" height="3" fill="{blk}"/>'
        f'<rect x="176" y="84" width="4" height="2" fill="{blk_hi}"/>'
        # Hind legs with white socks
        f'<rect x="172" y="94" width="3" height="4" fill="{blk}"/>'
        f'<rect x="172" y="98" width="4" height="2" fill="{wht}"/>'
        # Front stretched torso + extended white paws
        f'<rect x="182" y="90" width="9" height="6" fill="{blk}"/>'
        f'<rect x="185" y="94" width="6" height="3" fill="{wht}"/>'
        f'<rect x="190" y="97" width="7" height="3" fill="{wht}"/>'
        # Alert head with bright emerald eyes!
        f'<rect x="187" y="86" width="9" height="8" fill="{blk}"/>'
        f'<rect x="188" y="83" width="2" height="3" fill="{blk}"/>'
        f'<rect x="189" y="84" width="1" height="2" fill="{pink}"/>'
        f'<rect x="193" y="83" width="2" height="3" fill="{blk}"/>'
        f'<rect x="194" y="84" width="1" height="2" fill="{pink}"/>'
        f'<rect x="190" y="91" width="5" height="3" fill="{wht}"/>'
        f'<rect x="189" y="89" width="2" height="2" fill="{eye}"/>'
        f'<rect x="193" y="89" width="2" height="2" fill="{eye}"/>'
        f'<rect x="192" y="91" width="1" height="1" fill="{pink}"/>'
        # Little pixel sparkle '!' awake pop
        '<rect x="198" y="80" width="1" height="3" fill="#fde047"/>'
        '<rect x="198" y="84" width="1" height="1" fill="#fde047"/>'
        "</g>"
    )

    # --- POSE 3: SITTING UPRIGHT, BLINKING & GROOMING PAW ---
    pose_sit = (
        '<g class="cat-sit">'
        '<rect x="174" y="99" width="18" height="3" fill="#000000" opacity="0.28"/>'
        # Swishing tail on the left
        '<g class="cat-tail-sit">'
        f'<rect x="169" y="95" width="7" height="3" fill="{blk}"/>'
        f'<rect x="167" y="92" width="3" height="4" fill="{blk}"/>'
        f'<rect x="167" y="90" width="2" height="2" fill="{wht}"/>'
        "</g>"
        # Upright seated tuxedo body
        f'<rect x="176" y="85" width="13" height="14" fill="{blk}"/>'
        f'<rect x="177" y="84" width="11" height="3" fill="{blk}"/>'
        f'<rect x="177" y="87" width="2" height="8" fill="{blk_hi}"/>'
        # Signature white tuxedo chest bib
        f'<rect x="181" y="86" width="6" height="8" fill="{wht}"/>'
        f'<rect x="182" y="94" width="4" height="3" fill="{wht}"/>'
        # White front socks
        f'<rect x="179" y="97" width="4" height="3" fill="{wht}"/>'
        f'<rect x="185" y="97" width="4" height="3" fill="{wht}"/>'
        # Raised grooming paw (animates up/down!)
        '<g class="cat-groom">'
        f'<rect x="187" y="86" width="4" height="3" fill="{wht}"/>'
        "</g>"
        # Regal upright head
        f'<rect x="178" y="76" width="10" height="9" fill="{blk}"/>'
        f'<rect x="178" y="73" width="3" height="3" fill="{blk}"/>'
        f'<rect x="179" y="74" width="1" height="2" fill="{pink}"/>'
        f'<rect x="185" y="73" width="3" height="3" fill="{blk}"/>'
        f'<rect x="186" y="74" width="1" height="2" fill="{pink}"/>'
        # White chin/muzzle
        f'<rect x="180" y="82" width="6" height="3" fill="{wht}"/>'
        f'<rect x="182" y="81" width="2" height="1" fill="{wht}"/>'
        # Bright blinking emerald eyes
        '<g class="cat-blink">'
        f'<rect x="180" y="79" width="2" height="2" fill="{eye}"/>'
        f'<rect x="184" y="79" width="2" height="2" fill="{eye}"/>'
        "</g>"
        f'<rect x="183" y="82" width="1" height="1" fill="{pink}"/>'
        "</g>"
    )

    # --- POSE 4: PLAYFULLY BATTING YARN BALL ---
    pose_play = (
        '<g class="cat-play">'
        '<rect x="172" y="99" width="24" height="3" fill="#000000" opacity="0.28"/>'
        # Excited upright wagging tail
        '<g class="cat-tail-play">'
        f'<rect x="173" y="81" width="2" height="10" fill="{blk}"/>'
        f'<rect x="172" y="79" width="2" height="3" fill="{wht}"/>'
        "</g>"
        # Crouched playful body
        f'<rect x="175" y="89" width="14" height="9" fill="{blk}"/>'
        f'<rect x="177" y="88" width="10" height="2" fill="{blk_hi}"/>'
        f'<rect x="175" y="97" width="4" height="3" fill="{wht}"/>'
        f'<rect x="182" y="96" width="5" height="3" fill="{wht}"/>'
        # Batting white front paw (swats toward yarn!)
        '<g class="cat-bat">'
        f'<rect x="189" y="92" width="6" height="3" fill="{blk}"/>'
        f'<rect x="193" y="92" width="4" height="3" fill="{wht}"/>'
        "</g>"
        # Focused head looking at yarn ball
        f'<rect x="186" y="82" width="10" height="8" fill="{blk}"/>'
        f'<rect x="187" y="79" width="2" height="3" fill="{blk}"/>'
        f'<rect x="188" y="80" width="1" height="2" fill="{pink}"/>'
        f'<rect x="193" y="79" width="2" height="3" fill="{blk}"/>'
        f'<rect x="194" y="80" width="1" height="2" fill="{pink}"/>'
        f'<rect x="190" y="87" width="5" height="3" fill="{wht}"/>'
        f'<rect x="190" y="85" width="2" height="2" fill="{eye}"/>'
        f'<rect x="194" y="85" width="2" height="2" fill="{eye}"/>'
        f'<rect x="193" y="87" width="1" height="1" fill="{pink}"/>'
        "</g>"
    )

    # Pixel yarn ball on the rug (rolls slightly when batted!)
    yarn_ball = (
        '<g class="yarn-roll">'
        '<rect x="200" y="96" width="5" height="4" fill="#f43f5e"/>'
        '<rect x="201" y="95" width="3" height="6" fill="#f43f5e"/>'
        '<rect x="201" y="96" width="2" height="1" fill="#fda4af"/>'
        '<rect x="202" y="98" width="2" height="1" fill="#be123c"/>'
        '<rect x="205" y="99" width="3" height="1" fill="#fb7185"/>'
        "</g>"
    )

    return pose_sleep + pose_wake + pose_sit + pose_play + yarn_ball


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

    /* Live sweeping clock second hand */
    .sec-hand {{ animation: sweep 60s linear infinite; }}
    @keyframes sweep {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}

    /* Motorized luxury watch winders (rotate -> pause -> rotate) */
    .winder-cw {{ animation: winderCW 11s ease-in-out infinite; }}
    @keyframes winderCW {{
      0%, 15% {{ transform: rotate(0deg); }}
      48%, 62% {{ transform: rotate(180deg); }}
      92%, 100% {{ transform: rotate(360deg); }}
    }}
    .winder-ccw {{ animation: winderCCW 12.5s ease-in-out infinite; }}
    @keyframes winderCCW {{
      0%, 14% {{ transform: rotate(0deg); }}
      46%, 60% {{ transform: rotate(-180deg); }}
      90%, 100% {{ transform: rotate(-360deg); }}
    }}

    /* Multi-activity Tuxedo Cat 28-second choreography */
    .cat-sleep {{ animation: poseSleep 28s steps(1) infinite; }}
    @keyframes poseSleep {{ 0%, 92% {{ opacity: 1; }} 36%, 91.9% {{ opacity: 0; }} }}

    .cat-wake {{ animation: poseWake 28s steps(1) infinite; }}
    @keyframes poseWake {{ 0%, 35.9% {{ opacity: 0; }} 36%, 49.9% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}

    .cat-sit {{ animation: poseSit 28s steps(1) infinite; }}
    @keyframes poseSit {{ 0%, 49.9% {{ opacity: 0; }} 50%, 73.9% {{ opacity: 1; }} 74%, 100% {{ opacity: 0; }} }}

    .cat-play {{ animation: posePlay 28s steps(1) infinite; }}
    @keyframes posePlay {{ 0%, 73.9% {{ opacity: 0; }} 74%, 91.9% {{ opacity: 1; }} 92%, 100% {{ opacity: 0; }} }}

    /* Cat sub-animations */
    .cat-breathe {{ transform-origin: 184px 97px; animation: catBr 3.6s ease-in-out infinite; }}
    @keyframes catBr {{ 0%,100% {{ transform: scaleY(1); }} 50% {{ transform: scaleY(1.05); }} }}
    .cat-tail-sleep {{ transform-origin: 173px 96px; animation: tailSlp 3.2s ease-in-out infinite; }}
    @keyframes tailSlp {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(-12deg); }} }}
    .cat-tail-sit {{ transform-origin: 176px 97px; animation: tailSit 2.2s ease-in-out infinite; }}
    @keyframes tailSit {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(15deg); }} }}
    .cat-tail-play {{ transform-origin: 175px 90px; animation: tailPlay 1.1s ease-in-out infinite; }}
    @keyframes tailPlay {{ 0%,100% {{ transform: rotate(-10deg); }} 50% {{ transform: rotate(14deg); }} }}
    .cat-blink {{ animation: catBlink 3.4s steps(1) infinite; }}
    @keyframes catBlink {{ 0%, 92%, 100% {{ opacity: 1; }} 94%, 97% {{ opacity: 0; }} }}
    .cat-groom {{ animation: catGroom 1.6s ease-in-out infinite; }}
    @keyframes catGroom {{ 0%,100% {{ transform: translate(0px, 0px); }} 50% {{ transform: translate(-1px, -3px); }} }}
    .cat-bat {{ transform-origin: 189px 93px; animation: catBat 0.9s ease-in-out infinite; }}
    @keyframes catBat {{ 0%,100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(-16deg) translateX(2px); }} }}
    .yarn-roll {{ animation: yarnRoll 28s ease-in-out infinite; }}
    @keyframes yarnRoll {{
      0%, 74% {{ transform: translateX(0px); }}
      78% {{ transform: translateX(4px); }}
      82% {{ transform: translateX(1px); }}
      86% {{ transform: translateX(5px); }}
      91% {{ transform: translateX(0px); }}
      100% {{ transform: translateX(0px); }}
    }}
    .zzz {{ animation: zzz 3.2s ease-out infinite; }}
    @keyframes zzz {{ 0% {{ transform: translate(0px, 0px); opacity: 0; }} 28% {{ opacity: 0.95; }} 100% {{ transform: translate(4px, -8px); opacity: 0; }} }}

    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs>
    <clipPath id="{clip_room}"><rect width="880" height="448" rx="14"/></clipPath>
    <clipPath id="{clip_sky}"><rect x="9" y="12" width="46" height="42"/></clipPath>
    <clipPath id="{clip_screen}"><rect x="314" y="167" width="260" height="76"/></clipPath>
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

      <!-- LUSH POTTED FIDDLE-LEAF PLANT ON MID-CENTURY STAND -->
      <rect x="14" y="98" width="16" height="2" fill="#000000" opacity="0.25"/>
      <g class="sway">
        <rect x="21" y="71" width="2" height="13" fill="#15803d"/>
        <rect x="15" y="68" width="6" height="3" fill="#22c55e"/>
        <rect x="14" y="66" width="4" height="2" fill="#4ade80"/>
        <rect x="23" y="69" width="6" height="3" fill="#16a34a"/>
        <rect x="26" y="67" width="4" height="2" fill="#22c55e"/>
        <rect x="16" y="74" width="5" height="3" fill="#16a34a"/>
        <rect x="13" y="73" width="4" height="2" fill="#4ade80"/>
        <rect x="23" y="75" width="6" height="3" fill="#15803d"/>
        <rect x="27" y="74" width="4" height="2" fill="#22c55e"/>
        <rect x="19" y="64" width="6" height="4" fill="#22c55e"/>
        <rect x="20" y="62" width="4" height="2" fill="#4ade80"/>
      </g>
      <!-- Sleek Matte Planter + Wooden Stand -->
      <rect x="16" y="83" width="12" height="10" fill="#e2e8f0"/>
      <rect x="16" y="83" width="2" height="10" fill="#f8fafc"/>
      <rect x="26" y="83" width="2" height="10" fill="#cbd5e1"/>
      <rect x="15" y="92" width="14" height="2" fill="{pal["desk_top"]}"/>
      <rect x="16" y="94" width="2" height="5" fill="{pal["desk_edge"]}"/>
      <rect x="26" y="94" width="2" height="5" fill="{pal["desk_edge"]}"/>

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
      <!-- Crisp minimal pixel Apple mark centered on chin -->
      <rect x="111" y="69" width="1" height="1" fill="#475569"/>
      <rect x="110" y="70" width="2" height="2" fill="#475569"/>
      <rect x="112" y="71" width="1" height="1" fill="#475569"/>

      <!-- macOS Desktop Wallpaper + Menu Bar + Dock (inside x=76..146, y=34..66) -->
      <rect x="76" y="34" width="70" height="32" fill="#0f172a"/>
      <rect x="76" y="34" width="70" height="14" fill="#172554" opacity="0.6"/>
      <rect x="76" y="48" width="70" height="18" fill="#134e4a" opacity="0.35"/>
      <!-- macOS Menu Bar -->
      <rect x="76" y="34" width="70" height="3" fill="#090d16" opacity="0.9"/>
      <rect x="78" y="35" width="1" height="1" fill="#f8fafc"/>
      <rect x="81" y="35" width="4" height="1" fill="#cbd5e1"/>
      <rect x="87" y="35" width="3" height="1" fill="#94a3b8"/>
      <rect x="139" y="35" width="5" height="1" fill="#cbd5e1"/>
      <!-- macOS Terminal Window -->
      <rect x="78" y="38" width="66" height="24" fill="#0b101b"/>
      <rect x="78" y="38" width="66" height="4" fill="#1a2234"/>
      <rect x="80" y="39" width="1" height="1" fill="#ff5f56"/>
      <rect x="82" y="39" width="1" height="1" fill="#ffbd2e"/>
      <rect x="84" y="39" width="1" height="1" fill="#27c93f"/>
      <!-- Miniature macOS Dock -->
      <rect x="92" y="63" width="38" height="3" fill="#1e293b" opacity="0.9"/>
      <rect x="94" y="64" width="2" height="2" fill="#38bdf8"/>
      <rect x="98" y="64" width="2" height="2" fill="#0f172a"/>
      <rect x="102" y="64" width="2" height="2" fill="#22d3ee"/>
      <rect x="106" y="64" width="2" height="2" fill="#10b981"/>
      <rect x="110" y="64" width="2" height="2" fill="#facc15"/>
      <rect x="114" y="64" width="2" height="2" fill="#fb7185"/>
      <rect x="118" y="64" width="2" height="2" fill="#a78bfa"/>
      <rect x="122" y="64" width="2" height="2" fill="#94a3b8"/>
      <rect x="126" y="64" width="2" height="2" fill="#e2e8f0"/>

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

      <!-- PLUSH GEOMETRIC RUG (under tuxedo cat) -->
      <rect x="158" y="93" width="56" height="14" fill="{pal["rug_border"]}"/>
      <rect x="160" y="94" width="52" height="12" fill="{pal["rug_main"]}"/>
      <rect x="162" y="95" width="48" height="1" fill="{pal["rug_accent"]}" opacity="0.65"/>
      <rect x="162" y="104" width="48" height="1" fill="{pal["rug_accent"]}" opacity="0.65"/>
      <!-- Fringes -->
      <rect x="156" y="94" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="156" y="97" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="156" y="100" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="156" y="103" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="214" y="94" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="214" y="97" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="214" y="100" width="2" height="1" fill="{pal["rug_accent"]}"/>
      <rect x="214" y="103" width="2" height="1" fill="{pal["rug_accent"]}"/>

      <!-- MULTI-ACTIVITY BLACK & WHITE TUXEDO CAT -->
      {render_tuxedo_cat()}
    </g>

    <!-- CRISP VECTOR OVERLAYS (880x448) -->
    <!-- Small Minimalist Horology Wall Clock (live Coimbatore IST time) -->
    {render_wall_clock(weather, pal)}

    <!-- Weather Plaque above Mac -->
    <rect x="404" y="42" width="188" height="44" rx="7" fill="{pal["card_bg"]}" stroke="{pal["card_border"]}" stroke-width="1.2"/>
    <rect x="404" y="42" width="188" height="2" rx="1" fill="{pal["accent_gold"]}" opacity="0.8"/>
    <text x="498" y="61" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" font-weight="800" fill="{pal["text_primary"]}" text-anchor="middle" letter-spacing="1">@{esc(profile["login"])}</text>
    <text x="498" y="77" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="8.2" font-weight="600" fill="{pal["accent_cyan"]}" text-anchor="middle" letter-spacing="0.5">{esc(weather_line)}</text>

    <!-- Luxury 4-Bay Motorized Watch Winder Cabinet -->
    {render_watch_winder_cabinet(pal)}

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
    weather_pill = f'{weather["city"]} · {weather["temp_c"]}°C · {weather["time_str"]} IST'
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
    for lag in range(5, -1, -1):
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
  <text x="24" y="31" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" font-weight="700" fill="{pal["text_primary"]}" letter-spacing="0.6">&gt; STUDIO LOG  ·  COMMIT SNAKE</text>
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
