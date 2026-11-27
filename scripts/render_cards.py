#!/usr/bin/env python3
"""Render the profile README cards as SVG files in ./cards.

Data comes from the GitHub API (contribution calendar via GraphQL, repo info via REST).
Needs a token in GH_TOKEN or GITHUB_TOKEN. Standard library only.
Run by .github/workflows/update-cards.yml once a day.
"""
import datetime as dt
import json
import os
import pathlib
import urllib.request
from xml.sax.saxutils import escape

USER = "badruby-hub"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "cards"

PROFILE = {
    "tag": "FULL-STACK DEVELOPER · OPEN TO REMOTE",
    "first": "Nazim",
    "last": "Fataliev",
    "lines": [
        "I build web products end to end: interface, API,",
        "database, Telegram integrations and deployment.",
    ],
    "link": "portfolio",
    "now": ["Telegram Mini Apps", "AI agent pipelines", "full-stack products"],
}

REPOS = ["GROZTEX-BUSINESS", "GROZTEX-MINI-APP", "web-conditioners"]
REPO_TITLES = {
    "GROZTEX-BUSINESS": "groztex-web",
    "GROZTEX-MINI-APP": "groztex-mini-app",
    "web-conditioners": "moduhaus",
}
REPO_BLURBS = {
    "GROZTEX-BUSINESS": "USDT exchange web app: exchange requests, user dashboard and a role-based admin panel.",
    "GROZTEX-MINI-APP": "Telegram Mini App for the same exchange: create requests and track status in Telegram.",
    "web-conditioners": "Responsive multi-page site for an HVAC company in the UAE, with i18n and SEO.",
}

# Palette: graphite card, amber accent.
BG = "#12161c"
BORDER = "#222a33"
INK = "#eef1f4"
MUTED = "#8b96a3"
ACCENT = "#f5a524"
LEVELS = {
    "NONE": "#1d242c",
    "FIRST_QUARTILE": "#4d3b12",
    "SECOND_QUARTILE": "#8a6414",
    "THIRD_QUARTILE": "#c98a16",
    "FOURTH_QUARTILE": "#f5a524",
}
LANG_COLORS = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "CSS": "#663399", "HTML": "#e34c26"}

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
SERIF = "Georgia, 'Times New Roman', serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Motion rule: every animated element is fully visible in its base style, so a viewer
# that freezes SVG animation (or a thumbnail) still shows the finished card.
BASE_CSS = """
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
  @keyframes blink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
  @keyframes scan { 0% { fill: #eef1f4; } 3% { fill: #f5a524; } 9% { fill: #eef1f4; } 100% { fill: #eef1f4; } }
  @keyframes nudge { 0%, 100% { transform: translate(0, 0); } 50% { transform: translate(3px, -3px); } }
  @keyframes rotate { 0% { opacity: 0; } 4%, 30% { opacity: 1; } 34%, 100% { opacity: 0; } }
  .pulse { animation: pulse 2.4s ease-in-out infinite; }
  .blink { animation: blink 1.1s step-end infinite; }
  .scan { animation: scan 7s linear infinite; }
  .nudge { animation: nudge 1.8s ease-in-out infinite; transform-box: fill-box; }
  .rot { animation: rotate 9s ease-in-out infinite; }
  @media (prefers-reduced-motion: reduce) {
    .pulse, .blink, .scan, .nudge, .rot { animation: none; }
  }
"""


def token():
    t = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not t:
        raise SystemExit("Set GH_TOKEN or GITHUB_TOKEN")
    return t


def api(url, body=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body else None,
        headers={
            "Authorization": f"bearer {token()}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-cards-script",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_calendar():
    q = """query($login:String!){ user(login:$login){ contributionsCollection{ contributionCalendar{
      totalContributions weeks{ contributionDays{ date contributionCount contributionLevel } } } } } }"""
    data = api("https://api.github.com/graphql", {"query": q, "variables": {"login": USER}})
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def card(w, h, inner, radius=22, margin=8):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
<style>{BASE_CSS}</style>
<rect x="{margin}" y="{margin}" width="{w - 2 * margin}" height="{h - 2 * margin}" rx="{radius}" fill="{BG}" stroke="{BORDER}"/>
{inner}
</svg>
"""


def render_hero():
    p = PROFILE
    parts = [
        f'<g><rect class="pulse" x="64" y="62" width="10" height="10" rx="2" fill="{ACCENT}"/>'
        f'<text x="86" y="72" font-family="{MONO}" font-size="15" letter-spacing="2.5" fill="{MUTED}">{escape(p["tag"])}'
        f'<tspan class="blink" fill="{ACCENT}"> _</tspan></text></g>',
        f'<text x="60" y="176" font-family="{SERIF}" font-size="92" fill="{INK}">{escape(p["first"])}</text>',
        f'<text x="60" y="268" font-family="{SERIF}" font-size="92" font-style="italic" fill="{ACCENT}">{escape(p["last"])}</text>',
    ]
    for i, line in enumerate(p["lines"]):
        parts.append(
            f'<text x="64" y="{326 + i * 30}" '
            f'font-family="{SANS}" font-size="21" fill="{INK}" opacity=".82">{escape(line)}</text>'
        )
    parts.append(
        f'<text x="64" y="410" font-family="{MONO}" font-size="16" fill="{ACCENT}">{escape(p["link"])}</text>'
        f'<text class="nudge" x="162" y="410" font-family="{MONO}" font-size="16" fill="{ACCENT}">↗</text>'
    )
    # Rotating "shipping" line: item 0 is visible in the base style, the others fade in turn.
    for i, item in enumerate(p["now"]):
        delay = -0.5 + i * 3
        parts.append(
            f'<text class="rot" style="animation-delay:{delay}s" opacity="{1 if i == 0 else 0}" x="204" y="410" '
            f'font-family="{MONO}" font-size="15" fill="{MUTED}">// shipping: <tspan fill="{INK}">{escape(item)}</tspan></text>'
        )
    # ASCII portrait on the right, anchored to the bottom edge of the card.
    # data/portrait.txt is made once from a photo (person cut out with Apple Vision,
    # histogram-equalized inside the silhouette); it does not change in CI.
    lines = (ROOT / "data" / "portrait.txt").read_text().rstrip("\n").split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    cw, lh, fs = 3.0, 4.2, 5.0  # char width, line height, font size
    px, bottom = 572, 458
    py = bottom - (len(lines) - 1) * lh
    parts.append(f'<g font-family="{MONO}" font-size="{fs}" fill="{INK}" opacity=".88" xml:space="preserve">')
    for i, line in enumerate(lines):
        lead = len(line) - len(line.lstrip())
        if not line.strip():
            continue
        body = line.strip()
        x = px + lead * cw
        # Staggered delay sends an amber scan line down the portrait every 7 s.
        parts.append(
            f'<text class="scan" style="animation-delay:{i * 0.03:.2f}s" x="{x:.2f}" y="{py + i * lh:.2f}" '
            f'textLength="{len(body) * cw:.2f}" lengthAdjust="spacingAndGlyphs">{escape(body)}</text>'
        )
    parts.append("</g>")
    return card(1000, 470, "\n".join(parts))


def streaks(days):
    longest = cur = 0
    for d in days:
        cur = cur + 1 if d["contributionCount"] > 0 else 0
        longest = max(longest, cur)
    current = 0
    for i, d in enumerate(reversed(days)):
        if d["contributionCount"] > 0:
            current += 1
        elif i == 0:
            continue  # today may still be empty
        else:
            break
    return current, longest


def render_heatmap(cal):
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    total = cal["totalContributions"]
    current, longest = streaks(days)
    busiest = max(days, key=lambda d: d["contributionCount"]) if days else None

    cell, gap = 14, 3.2
    step = cell + gap
    x0, y0 = 60, 152
    grid_w = len(weeks) * step
    w = int(x0 * 2 + grid_w)
    h = 360

    parts = [
        f'<text x="{x0}" y="92" font-family="{SERIF}" font-size="44" fill="{INK}">Shipping, '
        f'<tspan font-style="italic" fill="{ACCENT}">daily</tspan></text>',
        f'<text x="{w - x0}" y="88" text-anchor="end" font-family="{MONO}" font-size="14" letter-spacing="2.5" fill="{MUTED}">REFRESHED DAILY</text>',
    ]
    last_month = None
    for wi, week in enumerate(weeks):
        for d in week["contributionDays"]:
            wd = dt.date.fromisoformat(d["date"]).isoweekday() % 7  # Sunday = 0
            x = x0 + wi * step
            y = y0 + wd * step
            title = f'{d["contributionCount"]} contributions on {d["date"]}'
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3" '
                f'fill="{LEVELS.get(d["contributionLevel"], LEVELS["NONE"])}"><title>{title}</title></rect>'
            )
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and first.day <= 7 and wi < len(weeks) - 1:
            parts.append(
                f'<text x="{x0 + wi * step:.1f}" y="{y0 + 7 * step + 20:.1f}" font-family="{MONO}" font-size="13" fill="{MUTED}">{first.strftime("%b")}</text>'
            )
            last_month = first.month
    # Stats row.
    stats = [(f"{total:,}", ("contribution" if total == 1 else "contributions") + " in the last year"), (str(current), "day current streak"), (str(longest), "day longest streak")]
    if busiest and busiest["contributionCount"]:
        bd = dt.date.fromisoformat(busiest["date"]).strftime("%b %-d")
        stats.append((str(busiest["contributionCount"]), f"busiest day · {bd}"))
    sx = x0
    for value, label in stats:
        if sx + len(value + label) * 8.6 > w - x0:
            break
        parts.append(
            f'<text x="{sx}" y="{h - 40}" font-family="{MONO}" font-size="14"><tspan fill="{ACCENT}" font-weight="700">{escape(value)}</tspan>'
            f'<tspan fill="{MUTED}"> {escape(label)}</tspan></text>'
        )
        sx += 30 + int(len(value + label) * 8.6)
    # Legend.
    lx, ly = w - x0 - 5 * 18 - 40, 122
    parts.append(f'<text x="{lx - 10}" y="{ly}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{MUTED}">less</text>')
    for i, c in enumerate(LEVELS.values()):
        parts.append(f'<rect x="{lx + i * 18}" y="{ly - 11}" width="13" height="13" rx="3" fill="{c}"/>')
    parts.append(f'<text x="{lx + 5 * 18 + 4}" y="{ly}" font-family="{MONO}" font-size="13" fill="{MUTED}">more</text>')
    return card(w, h, "\n".join(parts))


def wrap(text, width):
    lines, line = [], ""
    for word in text.split():
        if len(line) + len(word) + 1 > width and line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    return lines[:3]


def render_repo(name, info):
    lang = info.get("language") or ""
    meta = lang
    if info.get("stargazers_count"):
        meta += f" · ★ {info['stargazers_count']}"
    if info.get("homepage"):
        meta += " · live"
    parts = [
        f'<rect x="40" y="48" width="12" height="12" rx="3" fill="{LANG_COLORS.get(lang, ACCENT)}"/>',
        f'<text x="62" y="60" font-family="{SANS}" font-size="23" font-weight="700" fill="{INK}">{escape(REPO_TITLES.get(name, name))}</text>',
    ]
    for i, line in enumerate(wrap(REPO_BLURBS.get(name) or info.get("description") or "", 36)):
        parts.append(f'<text x="40" y="{106 + i * 27}" font-family="{SANS}" font-size="17" fill="{INK}" opacity=".8">{escape(line)}</text>')
    parts.append(f'<text x="40" y="208" font-family="{MONO}" font-size="14" fill="{MUTED}">{escape(meta)}</text>')
    return card(420, 250, f'<g>{"".join(parts)}</g>')


def render_title(text, accent):
    inner = (
        f'<text x="8" y="62" font-family="{SERIF}" font-size="44" fill="{{fill}}">{escape(text)} '
        f'<tspan font-style="italic" fill="{ACCENT}">{escape(accent)}</tspan></text>'
    )
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="86" viewBox="0 0 1000 86">' f"<style>{BASE_CSS}</style>{{inner}}</svg>\n"
    return {
        "dark": svg.replace("{inner}", inner.replace("{fill}", INK)),
        "light": svg.replace("{inner}", inner.replace("{fill}", "#1f2328")),
    }


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "hero.svg").write_text(render_hero())
    (OUT / "heatmap.svg").write_text(render_heatmap(fetch_calendar()))
    for name in REPOS:
        info = api(f"https://api.github.com/repos/{USER}/{name}")
        (OUT / f"repo-{name.lower()}.svg").write_text(render_repo(name, info))
    titles = render_title("What I'm", "building")
    (OUT / "title-building-dark.svg").write_text(titles["dark"])
    (OUT / "title-building-light.svg").write_text(titles["light"])
    print("cards written to", OUT)


if __name__ == "__main__":
    main()
