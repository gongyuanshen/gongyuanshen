#!/usr/bin/env python3
"""Generate light and dark adaptive SVG assets for gongyuanshen's GitHub profile."""

from __future__ import annotations

import argparse
import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "gongyuanshen"
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

FONT_SANS = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', "
    "'Microsoft YaHei', Helvetica, Arial, sans-serif"
)
FONT_MONO = (
    "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, "
    "'Liberation Mono', monospace"
)

THEMES: dict[str, dict[str, str]] = {
    "light": {
        "bg_start": "#FFFFFF",
        "bg_end": "#F8FAFC",
        "border": "#D0D7DE",
        "divider": "#E6ECF2",
        "grid": "#CBD5E1",
        "grid_opacity": "0.55",
        "text_primary": "#0F172A",
        "text_secondary": "#475569",
        "text_muted": "#64748B",
        "accent": "#059669",
        "accent_2": "#0284C7",
        "accent_soft_bg": "#ECFDF5",
        "accent_soft_border": "#A7F3D0",
        "accent_soft_text": "#047857",
        "pill_bg": "#F1F5F9",
        "pill_border": "#E2E8F0",
        "pill_text": "#334155",
        "panel_bg": "#FFFFFF",
        "panel_header": "#F8FAFC",
        "panel_border": "#E2E8F0",
        "stat_bg": "#F8FAFC",
        "stat_border": "#E2E8F0",
        "line_stroke": "#CBD5E1",
        "glow_opacity_1": "0.10",
        "glow_opacity_2": "0.08",
        "bar_bg": "#E2E8F0",
    },
    "dark": {
        "bg_start": "#0D1117",
        "bg_end": "#111827",
        "border": "#30363D",
        "divider": "#21262D",
        "grid": "#30363D",
        "grid_opacity": "0.45",
        "text_primary": "#F0F6FC",
        "text_secondary": "#9CA3AF",
        "text_muted": "#7D8590",
        "accent": "#34D399",
        "accent_2": "#38BDF8",
        "accent_soft_bg": "#0B2922",
        "accent_soft_border": "#115E48",
        "accent_soft_text": "#6EE7B7",
        "pill_bg": "#161B22",
        "pill_border": "#30363D",
        "pill_text": "#C9D1D9",
        "panel_bg": "#161B22",
        "panel_header": "#1C2128",
        "panel_border": "#30363D",
        "stat_bg": "#161B22",
        "stat_border": "#262C36",
        "line_stroke": "#30363D",
        "glow_opacity_1": "0.16",
        "glow_opacity_2": "0.12",
        "bar_bg": "#21262D",
    },
}

LANG_COLORS: dict[str, str] = {
    "Python": "#3572A5",
    "C#": "#22C55E",
    "JavaScript": "#EAB308",
    "Vue": "#41B883",
    "TypeScript": "#3178C6",
    "PowerShell": "#012456",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Other": "#94A3B8",
}

PROJECTS: list[dict[str, Any]] = [
    {
        "slug": "xwechat",
        "repo": "xwechat",
        "version": "v2.0.0",
        "en": "Local WeChat 4.x browser, archive & AI workspace.",
        "zh": "Windows 本地微信 4.x 数据浏览、归档导出与 AI 工作台",
        "stack": "Python · Vue 3 · Nuxt 4",
        "accent": "#059669",
        "accent_dark": "#34D399",
        "lang_color": "#3572A5",
        "default_stars": 13,
        "default_forks": 2,
    },
    {
        "slug": "orchestrator",
        "repo": "codex-orchestrator",
        "version": "v1.1.0",
        "en": "Multi-agent Codex plugin with isolated workspaces.",
        "zh": "Codex 多智能体编排插件，含隔离工作区与本地控制台",
        "stack": "Python · MCP · Web UI",
        "accent": "#0284C7",
        "accent_dark": "#38BDF8",
        "lang_color": "#3572A5",
        "default_stars": 1,
        "default_forks": 0,
    },
    {
        "slug": "douluo",
        "repo": "douluo-local-edition",
        "version": "v1.2.0",
        "en": ".NET 8 local server source & Windows deploy kit.",
        "zh": "基于 .NET 8 的本地服务端源码与 Windows 一键部署工具",
        "stack": "C# · .NET 8 · PowerShell",
        "accent": "#16A34A",
        "accent_dark": "#4ADE80",
        "lang_color": "#22C55E",
        "default_stars": 3,
        "default_forks": 1,
    },
]

DEFAULT_STATS: dict[str, Any] = {
    "total_stars": 17,
    "contributions": 196,
    "public_repos": 3,
    "repo_metrics": {
        "xwechat": {"stars": 13, "forks": 2},
        "codex-orchestrator": {"stars": 1, "forks": 0},
        "douluo-local-edition": {"stars": 3, "forks": 1},
    },
    "languages": [
        ("Python", 38.9),
        ("C#", 25.3),
        ("JS", 19.0),
        ("Vue", 10.9),
        ("Other", 5.9),
    ],
}


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def github_graphql(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "gongyuanshen-profile-builder",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]


def fetch_live_stats(token: str) -> dict[str, Any]:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
          }
        }
        repositories(first: 50, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) {
          nodes {
            name
            stargazerCount
            forkCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node {
                  name
                }
              }
            }
          }
        }
      }
    }
    """
    data = github_graphql(query, {"login": USERNAME}, token)
    user = data["user"]
    nodes = [
        n
        for n in user["repositories"]["nodes"]
        if n["name"].lower() != USERNAME.lower()
    ]

    repo_metrics: dict[str, dict[str, int]] = {}
    lang_bytes: dict[str, int] = {}
    total_stars = 0

    for node in nodes:
        name = node["name"]
        stars = int(node["stargazerCount"])
        forks = int(node["forkCount"])
        total_stars += stars
        repo_metrics[name] = {"stars": stars, "forks": forks}
        for edge in node["languages"]["edges"]:
            lang_name = edge["node"]["name"]
            lang_bytes[lang_name] = lang_bytes.get(lang_name, 0) + int(edge["size"])

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
    top_langs: list[tuple[str, float]] = []
    other_bytes = 0
    for idx, (lname, size) in enumerate(sorted_langs):
        if idx < 4:
            short_name = "JS" if lname == "JavaScript" else lname
            top_langs.append((short_name, round(size * 100.0 / total_bytes, 1)))
        else:
            other_bytes += size
    if other_bytes > 0:
        top_langs.append(("Other", round(other_bytes * 100.0 / total_bytes, 1)))

    contributions = int(
        user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    )
    return {
        "total_stars": total_stars,
        "contributions": contributions,
        "public_repos": len(nodes),
        "repo_metrics": repo_metrics,
        "languages": top_langs or DEFAULT_STATS["languages"],
    }


def render_hero(theme_name: str) -> str:
    t = THEMES[theme_name]
    uid = f"hero-{theme_name}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="238" viewBox="0 0 900 238" fill="none" role="img" aria-label="gongyuanshen GitHub Profile Banner">
  <defs>
    <linearGradient id="{uid}-bg" x1="0" y1="0" x2="900" y2="238" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>
    <linearGradient id="{uid}-accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent']}" />
      <stop offset="100%" stop-color="{t['accent_2']}" />
    </linearGradient>
    <radialGradient id="{uid}-glow1" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="{t['glow_opacity_1']}" />
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="{uid}-glow2" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent_2']}" stop-opacity="{t['glow_opacity_2']}" />
      <stop offset="100%" stop-color="{t['accent_2']}" stop-opacity="0" />
    </radialGradient>
    <pattern id="{uid}-dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="0.9" fill="{t['grid']}" fill-opacity="{t['grid_opacity']}" />
    </pattern>
    <linearGradient id="{uid}-fade" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="white" stop-opacity="0.18" />
      <stop offset="52%" stop-color="white" stop-opacity="0.45" />
      <stop offset="100%" stop-color="white" stop-opacity="1" />
    </linearGradient>
    <mask id="{uid}-grid-mask">
      <rect width="900" height="238" fill="url(#{uid}-fade)" />
    </mask>
    <clipPath id="{uid}-clip">
      <rect x="0.5" y="0.5" width="899" height="237" rx="14" />
    </clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0.5" y="0.5" width="899" height="237" rx="14" fill="url(#{uid}-bg)" />
    <rect width="900" height="238" fill="url(#{uid}-dots)" mask="url(#{uid}-grid-mask)" />
    <circle cx="715" cy="72" r="175" fill="url(#{uid}-glow1)" />
    <circle cx="820" cy="195" r="135" fill="url(#{uid}-glow2)" />
    <rect x="36" y="0.5" width="58" height="3" rx="1.5" fill="url(#{uid}-accent)" />

    <!-- Left Editorial Identity -->
    <g>
      <rect x="36" y="30" width="246" height="24" rx="12" fill="{t['accent_soft_bg']}" stroke="{t['accent_soft_border']}" stroke-width="1" />
      <circle cx="51" cy="42" r="3.5" fill="{t['accent']}">
        <animate attributeName="opacity" values="1;0.45;1" dur="2.6s" repeatCount="indefinite" />
      </circle>
      <circle cx="51" cy="42" r="3.5" fill="none" stroke="{t['accent']}" stroke-width="1">
        <animate attributeName="r" values="3.5;8" dur="2.6s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0.55;0" dur="2.6s" repeatCount="indefinite" />
      </circle>
      <text x="64" y="45.5" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.65" fill="{t['accent_soft_text']}">LOCAL-FIRST · AI AGENT SYSTEMS</text>

      <text x="36" y="98" font-family="{FONT_SANS}" font-size="36" font-weight="700" letter-spacing="-0.8" fill="{t['text_primary']}">
        <tspan>gongyuanshen</tspan>
        <tspan dx="12" font-family="{FONT_MONO}" font-size="13.5" font-weight="500" letter-spacing="0" fill="{t['text_muted']}">// open source</tspan>
      </text>

      <text x="36" y="130" font-family="{FONT_SANS}" font-size="14.5" font-weight="500" fill="{t['text_secondary']}">Building local-first Windows tooling &amp; multi-agent orchestrators.</text>
      <text x="36" y="155" font-family="{FONT_SANS}" font-size="13.5" font-weight="400" fill="{t['text_muted']}">专注 AI 多智能体编排、Windows 本地化工具链与桌面端实用工程</text>

      <!-- Focus Chips -->
      <g transform="translate(36, 181)">
        <rect x="0" y="0" width="138" height="27" rx="7" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
        <circle cx="14" cy="13.5" r="3" fill="{t['accent']}" />
        <text x="25" y="17.5" font-family="{FONT_MONO}" font-size="11" font-weight="500" fill="{t['pill_text']}">Multi-Agent Ops</text>

        <rect x="148" y="0" width="138" height="27" rx="7" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
        <circle cx="162" cy="13.5" r="3" fill="{t['accent_2']}" />
        <text x="173" y="17.5" font-family="{FONT_MONO}" font-size="11" font-weight="500" fill="{t['pill_text']}">Windows Tooling</text>

        <rect x="296" y="0" width="146" height="27" rx="7" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
        <circle cx="310" cy="13.5" r="3" fill="#EAB308" />
        <text x="321" y="17.5" font-family="{FONT_MONO}" font-size="11" font-weight="500" fill="{t['pill_text']}">Python · C# · Vue</text>
      </g>
    </g>

    <!-- Right Architectural Topology Panel -->
    <g>
      <rect x="564" y="24" width="300" height="190" rx="11" fill="{t['panel_bg']}" stroke="{t['panel_border']}" stroke-width="1" />
      <path d="M564 35 C564 28.9 568.9 24 575 24 H853 C859.1 24 864 28.9 864 35 V50 H564 Z" fill="{t['panel_header']}" />
      <line x1="564" y1="50" x2="864" y2="50" stroke="{t['panel_border']}" stroke-width="1" />
      <circle cx="580" cy="37" r="3" fill="{t['border']}" />
      <circle cx="591" cy="37" r="3" fill="{t['border']}" />
      <circle cx="602" cy="37" r="3" fill="{t['border']}" />
      <text x="850" y="40.5" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="0.6" fill="{t['text_muted']}">SYSTEM.TOPOLOGY</text>

      <!-- Connector Paths -->
      <path id="{uid}-p1" d="M714 100 C714 120 622 114 622 138" stroke="{t['line_stroke']}" stroke-width="1.4" stroke-dasharray="3 3" fill="none" />
      <path id="{uid}-p2" d="M714 100 L714 138" stroke="{t['line_stroke']}" stroke-width="1.4" stroke-dasharray="3 3" fill="none" />
      <path id="{uid}-p3" d="M714 100 C714 120 806 114 806 138" stroke="{t['line_stroke']}" stroke-width="1.4" stroke-dasharray="3 3" fill="none" />

      <!-- Animated Signal Packets -->
      <circle r="2.6" fill="{t['accent']}">
        <animateMotion dur="2.8s" begin="0s" repeatCount="indefinite" path="M714 100 C714 120 622 114 622 138" />
      </circle>
      <circle r="2.6" fill="{t['accent_2']}">
        <animateMotion dur="2.8s" begin="0.9s" repeatCount="indefinite" path="M714 100 L714 138" />
      </circle>
      <circle r="2.6" fill="#22C55E">
        <animateMotion dur="2.8s" begin="1.8s" repeatCount="indefinite" path="M714 100 C714 120 806 114 806 138" />
      </circle>

      <!-- Root Node: Orchestrator -->
      <rect x="640" y="64" width="148" height="36" rx="8" fill="{t['accent_soft_bg']}" stroke="{t['accent']}" stroke-width="1.2" />
      <circle cx="662" cy="82" r="3.2" fill="{t['accent']}" />
      <text x="673" y="86" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['text_primary']}">Orchestrator</text>

      <!-- Leaf Node 1: Agents -->
      <rect x="580" y="138" width="84" height="44" rx="7" fill="{t['stat_bg']}" stroke="{t['stat_border']}" stroke-width="1" />
      <circle cx="592" cy="153" r="2.5" fill="{t['accent']}" />
      <text x="600" y="156.5" font-family="{FONT_SANS}" font-size="11" font-weight="600" fill="{t['text_primary']}">Agents</text>
      <text x="592" y="173" font-family="{FONT_MONO}" font-size="9.5" fill="{t['text_muted']}">$swarm / mcp</text>

      <!-- Leaf Node 2: Archive -->
      <rect x="672" y="138" width="84" height="44" rx="7" fill="{t['stat_bg']}" stroke="{t['stat_border']}" stroke-width="1" />
      <circle cx="684" cy="153" r="2.5" fill="{t['accent_2']}" />
      <text x="692" y="156.5" font-family="{FONT_SANS}" font-size="11" font-weight="600" fill="{t['text_primary']}">Archive</text>
      <text x="684" y="173" font-family="{FONT_MONO}" font-size="9.5" fill="{t['text_muted']}">xwechat · ai</text>

      <!-- Leaf Node 3: Runtime -->
      <rect x="764" y="138" width="84" height="44" rx="7" fill="{t['stat_bg']}" stroke="{t['stat_border']}" stroke-width="1" />
      <circle cx="776" cy="153" r="2.5" fill="#22C55E" />
      <text x="784" y="156.5" font-family="{FONT_SANS}" font-size="11" font-weight="600" fill="{t['text_primary']}">Win x64</text>
      <text x="776" y="173" font-family="{FONT_MONO}" font-size="9.5" fill="{t['text_muted']}">.NET 8 / ps1</text>

      <!-- Panel Footer -->
      <text x="580" y="203" font-family="{FONT_MONO}" font-size="9" fill="{t['text_muted']}">RUNTIME // WIN64 · PY 3.12 · NET 8</text>
      <text x="848" y="203" text-anchor="end" font-family="{FONT_MONO}" font-size="9" font-weight="600" fill="{t['accent']}">ACTIVE</text>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="899" height="237" rx="14" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_project_card(
    project: dict[str, Any], theme_name: str, stars: int, forks: int
) -> str:
    t = THEMES[theme_name]
    uid = f"card-{project['slug']}-{theme_name}"
    accent = project["accent"] if theme_name == "light" else project["accent_dark"]
    version = esc(project["version"])
    repo_name = esc(project["repo"])
    en_desc = esc(project["en"])
    zh_desc = esc(project["zh"])
    stack = esc(project["stack"])

    star_str = str(stars)
    fork_str = str(forks)

    # Right-aligned footer metrics (stars + optional forks)
    if forks > 0:
        fork_group = f"""
      <g transform="translate(382, 138)">
        <path d="M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z" fill="{t['text_muted']}" transform="scale(0.88)" />
        <text x="17" y="11" font-family="{FONT_MONO}" font-size="11.5" font-weight="500" fill="{t['text_secondary']}">{fork_str}</text>
      </g>"""
        star_x = 334
    else:
        fork_group = ""
        star_x = 382

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="168" viewBox="0 0 442 168" fill="none" role="img" aria-label="{repo_name}">
  <defs>
    <linearGradient id="{uid}-bg" x1="0" y1="0" x2="442" y2="168" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>
    <clipPath id="{uid}-clip">
      <rect x="0.5" y="0.5" width="441" height="167" rx="12" />
    </clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0.5" y="0.5" width="441" height="167" rx="12" fill="url(#{uid}-bg)" />
    <rect x="24" y="0.5" width="36" height="2.8" rx="1.4" fill="{accent}" />

    <!-- Header: Repo Icon + Name + Version Pill + Arrow -->
    <g transform="translate(24, 22)">
      <path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z" fill="{accent}" />
    </g>
    <text x="48" y="35" font-family="{FONT_SANS}" font-size="16" font-weight="700" letter-spacing="-0.2" fill="{t['text_primary']}">{repo_name}</text>

    <rect x="342" y="19" width="52" height="21" rx="6" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
    <text x="368" y="33" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" font-weight="500" fill="{t['pill_text']}">{version}</text>
    <text x="415" y="34" text-anchor="end" font-family="{FONT_SANS}" font-size="14" font-weight="500" fill="{t['text_muted']}">↗</text>

    <!-- Bilingual Description -->
    <text x="24" y="69" font-family="{FONT_SANS}" font-size="12.8" font-weight="500" fill="{t['text_secondary']}">{en_desc}</text>
    <text x="24" y="93" font-family="{FONT_SANS}" font-size="12.5" font-weight="400" fill="{t['text_muted']}">{zh_desc}</text>

    <!-- Divider -->
    <line x1="24" y1="120" x2="418" y2="120" stroke="{t['divider']}" stroke-width="1" />

    <!-- Footer: Stack + Live Stars / Forks -->
    <circle cx="29" cy="144" r="4.2" fill="{project['lang_color']}" />
    <text x="40" y="148" font-family="{FONT_MONO}" font-size="11.2" font-weight="500" fill="{t['text_secondary']}">{stack}</text>

    <g transform="translate({star_x}, 137)">
      <path d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z" fill="#EAB308" transform="scale(0.88)" />
      <text x="18" y="11.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['text_primary']}">{star_str}</text>
    </g>{fork_group}
  </g>

  <rect x="0.5" y="0.5" width="441" height="167" rx="12" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_stats_card(stats: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    uid = f"card-stats-{theme_name}"

    langs: list[tuple[str, float]] = stats["languages"]
    total_pct = sum(p for _, p in langs) or 100.0

    # Segmented horizontal bar inside x=24..418 (width=394)
    bar_x = 24.0
    bar_w = 394.0
    gap = 2.0
    usable_w = bar_w - gap * max(len(langs) - 1, 0)
    bar_rects = []
    curr_x = bar_x
    for idx, (lname, pct) in enumerate(langs):
        seg_w = usable_w * (pct / total_pct)
        if idx == len(langs) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - curr_x)
        color_key = "JavaScript" if lname == "JS" else lname
        color = LANG_COLORS.get(color_key, LANG_COLORS["Other"])
        bar_rects.append(
            f'<rect x="{curr_x:.1f}" y="115" width="{seg_w:.1f}" height="8" fill="{color}" />'
        )
        curr_x += seg_w + gap

    # Proportionally spaced legend items with uniform visual gaps across 394px
    legend_items = []
    item_meta = []
    for lname, pct in langs:
        pct_str = f"{int(round(pct))}%"
        est_w = 13.0 + (len(lname) + 1 + len(pct_str)) * 6.3
        item_meta.append((lname, pct_str, est_w))
    total_est_w = sum(w for _, _, w in item_meta)
    n_gaps = max(len(item_meta) - 1, 1)
    even_gap = max(8.0, (394.0 - total_est_w) / n_gaps)
    lx = 24.0
    for lname, pct_str, est_w in item_meta:
        color_key = "JavaScript" if lname == "JS" else lname
        color = LANG_COLORS.get(color_key, LANG_COLORS["Other"])
        legend_items.append(
            f'<circle cx="{lx + 3.6:.1f}" cy="143.5" r="3.6" fill="{color}" />'
            f'<text x="{lx + 11.5:.1f}" y="147.5" font-family="{FONT_MONO}" font-size="10.2" fill="{t["text_secondary"]}">'
            f'{esc(lname)} <tspan fill="{t["text_muted"]}">{pct_str}</tspan></text>'
        )
        lx += est_w + even_gap

    bar_svg = "\n      ".join(bar_rects)
    legend_svg = "\n    ".join(legend_items)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="168" viewBox="0 0 442 168" fill="none" role="img" aria-label="GitHub Overview and Languages">
  <defs>
    <linearGradient id="{uid}-bg" x1="0" y1="0" x2="442" y2="168" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>
    <clipPath id="{uid}-clip">
      <rect x="0.5" y="0.5" width="441" height="167" rx="12" />
    </clipPath>
    <clipPath id="{uid}-bar-clip">
      <rect x="24" y="115" width="394" height="8" rx="4" />
    </clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0.5" y="0.5" width="441" height="167" rx="12" fill="url(#{uid}-bg)" />
    <rect x="24" y="0.5" width="36" height="2.8" rx="1.4" fill="{t['accent']}" />

    <!-- Header -->
    <g transform="translate(24, 21)">
      <path d="M1.5 8h2.6l1.7-4.5 2.4 9 1.8-4.5h4.5" stroke="{t['accent']}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" fill="none" />
    </g>
    <text x="47" y="34" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" letter-spacing="-0.2" fill="{t['text_primary']}">Overview &amp; Languages</text>

    <rect x="336" y="19" width="82" height="21" rx="6" fill="{t['accent_soft_bg']}" stroke="{t['accent_soft_border']}" stroke-width="1" />
    <circle cx="348" cy="29.5" r="2.6" fill="{t['accent']}">
      <animate attributeName="opacity" values="1;0.35;1" dur="2.4s" repeatCount="indefinite" />
    </circle>
    <text x="357" y="33" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" fill="{t['accent_soft_text']}">AUTO-SYNC</text>

    <!-- 3 KPI Stat Tiles -->
    <g>
      <rect x="24" y="52" width="124" height="48" rx="8" fill="{t['stat_bg']}" stroke="{t['stat_border']}" stroke-width="1" />
      <text x="38" y="74" font-family="{FONT_MONO}" font-size="18" font-weight="700" fill="{t['text_primary']}">{stats['total_stars']}</text>
      <text x="38" y="91" font-family="{FONT_SANS}" font-size="10.5" fill="{t['text_muted']}">Total Stars</text>

      <rect x="159" y="52" width="124" height="48" rx="8" fill="{t['stat_bg']}" stroke="{t['stat_border']}" stroke-width="1" />
      <text x="173" y="74" font-family="{FONT_MONO}" font-size="18" font-weight="700" fill="{t['text_primary']}">{stats['contributions']}</text>
      <text x="173" y="91" font-family="{FONT_SANS}" font-size="10.5" fill="{t['text_muted']}">1Y Contributions</text>

      <rect x="294" y="52" width="124" height="48" rx="8" fill="{t['stat_bg']}" stroke="{t['stat_border']}" stroke-width="1" />
      <text x="308" y="74" font-family="{FONT_MONO}" font-size="18" font-weight="700" fill="{t['text_primary']}">{stats['public_repos']}</text>
      <text x="308" y="91" font-family="{FONT_SANS}" font-size="10.5" fill="{t['text_muted']}">Public Repos</text>
    </g>

    <!-- Language Distribution Bar -->
    <rect x="24" y="115" width="394" height="8" rx="4" fill="{t['bar_bg']}" />
    <g clip-path="url(#{uid}-bar-clip)">
      {bar_svg}
    </g>

    <!-- Language Legend -->
    {legend_svg}
  </g>

  <rect x="0.5" y="0.5" width="441" height="167" rx="12" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate adaptive GitHub profile SVGs.")
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Fetch live repository and contribution stats from GitHub GraphQL API.",
    )
    args = parser.parse_args()

    stats = json.loads(json.dumps(DEFAULT_STATS))
    if args.fetch:
        token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if token:
            try:
                live = fetch_live_stats(token)
                stats.update(live)
                print(
                    f"Fetched live stats: stars={stats['total_stars']}, "
                    f"contribs={stats['contributions']}, repos={stats['public_repos']}"
                )
            except (urllib.error.URLError, RuntimeError, KeyError) as exc:
                print(f"Warning: live fetch failed ({exc}); using fallback stats.")
        else:
            print("Warning: --fetch set but no GITHUB_TOKEN found; using fallback stats.")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in ("light", "dark"):
        (ASSETS_DIR / f"hero-{theme}.svg").write_text(
            render_hero(theme), encoding="utf-8"
        )
        for project in PROJECTS:
            metrics = stats["repo_metrics"].get(project["repo"], {})
            stars = int(metrics.get("stars", project["default_stars"]))
            forks = int(metrics.get("forks", project["default_forks"]))
            (ASSETS_DIR / f"card-{project['slug']}-{theme}.svg").write_text(
                render_project_card(project, theme, stars, forks), encoding="utf-8"
            )
        (ASSETS_DIR / f"card-stats-{theme}.svg").write_text(
            render_stats_card(stats, theme), encoding="utf-8"
        )

    print(f"Generated 10 adaptive SVGs in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
