"""Draw the terminal-style profile panels from live GitHub data (standard library only)."""
import json
import os
import urllib.request
from collections import Counter
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "dist"
USER = os.environ.get("GITHUB_USERNAME", "K-B-R-S-W")

NAME = "Ravindu Sankalpa"
TITLE = "AI Engineer"
TAGLINE = ["AI, ML, DL and Data Science.", "Solving real-world problems with smart systems."]
LOCATION = "Sri Lanka"

FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
BG, DIM, MID, MINT, TEXT, BRIGHT = "#04110b", "#17442f", "#3f9c6c", "#8dffc0", "#c9ffe0", "#eafff3"

QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, privacy: PUBLIC,
                 isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name description url stargazerCount isArchived
        primaryLanguage { name }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def fetch():
    """Return the user's public data, following repository pages. Fails loudly on any API error."""
    fixture = os.environ.get("PROFILE_FIXTURE")
    if fixture:
        return json.loads(Path(fixture).read_text())
    user, repos, cursor = None, [], None
    while True:
        body = json.dumps({"query": QUERY, "variables": {"login": USER, "cursor": cursor}}).encode()
        request = urllib.request.Request(
            "https://api.github.com/graphql", body,
            {"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"})
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
        if result.get("errors"):
            raise RuntimeError(result["errors"])
        user = result["data"]["user"]
        repos += user["repositories"]["nodes"]
        page = user["repositories"]["pageInfo"]
        if not page["hasNextPage"]:
            break
        cursor = page["endCursor"]
    user["repositories"]["nodes"] = repos
    return user


def summarise(user):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    streak = best = 0
    months = Counter()
    for day in days:
        streak = streak + 1 if day["contributionCount"] else 0
        best = max(best, streak)
        months[day["date"][:7]] += day["contributionCount"]
    repos = user["repositories"]["nodes"]
    sizes = Counter()
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    total = sum(sizes.values()) or 1
    shades = ["#8dffc0", "#39ff88", "#2ee6a6", "#b6ff6b", "#3f9c6c", "#c9ffe0"]
    created = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    return {
        "years": (datetime.now(timezone.utc) - created).days // 365,
        "year_total": calendar["totalContributions"],
        "active": sum(1 for d in days if d["contributionCount"]),
        "days": len(days),
        "streak": best,
        "weekly": [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks],
        "months": sorted(months.items())[-12:],
        "first": days[0]["date"],
        "last": days[-1]["date"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": user["followers"]["totalCount"],
        "prs": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "commits": user["contributionsCollection"]["totalCommitContributions"],
        "repo_count": user["repositories"]["totalCount"],
        "languages": [(n, s / total, shades[i]) for i, (n, s) in enumerate(sizes.most_common(6))],
        "language_count": len(sizes),
        # The profile repo and archived repos are not "current work".
        "latest": [r for r in repos
                   if r["name"].lower() != USER.lower() and not r["isArchived"]][:4],
    }


def clip(value, limit):
    value = " ".join((value or "").split())
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def wrap(value, width, lines):
    out = [""]
    for word in clip(value, width * lines).split():
        if out[-1] and len(out[-1]) + len(word) + 1 > width:
            out.append("")
        out[-1] = f"{out[-1]} {word}".strip()
    return [clip(line, width) for line in out[:lines]]


def text(x, y, value, size=15, fill=TEXT, delay=None, bold=False, end=False, extra=""):
    attrs = f'x="{x}" y="{y}" font-size="{size}" fill="{fill}"{extra}'
    if bold:
        attrs += ' font-weight="700"'
    if end:
        attrs += ' text-anchor="end"'
    if delay is not None:
        attrs += f' class="pr" style="animation-delay:{delay:.2f}s"'
    return f"<text {attrs}>{escape(str(value))}</text>"


def rect(x, y, w, h, fill, delay=None, grow=None, extra=""):
    anim = f' class="{grow}" style="animation-delay:{delay:.2f}s"' if grow else ""
    return f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"{anim}{extra}/>'


def command(x, value):
    return text(x, 78, "$", 17, MID, bold=True) + text(x + 22, 78, value, 17, BRIGHT, 0.1, bold=True)


def terminal(filename, height, title, label, body):
    style = f"""
.pr{{animation:print .01s steps(1,start) backwards}}
.cur{{animation:blink 1.2s steps(1) infinite}}
.band{{animation:roll 9s linear infinite}}
.grow{{transform-box:fill-box;transform-origin:left center;animation:grow .7s cubic-bezier(.16,1,.3,1) backwards}}
.up{{transform-box:fill-box;transform-origin:center bottom;animation:up .6s cubic-bezier(.16,1,.3,1) backwards}}
@keyframes print{{from{{opacity:0}}}}
@keyframes blink{{50%{{opacity:0}}}}
@keyframes grow{{from{{transform:scaleX(0)}}}}
@keyframes up{{from{{transform:scaleY(0)}}}}
@keyframes roll{{from{{transform:translateY(-160px)}}to{{transform:translateY({height + 160}px)}}}}
@media (prefers-reduced-motion: reduce){{*{{animation:none !important}}}}"""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-label="{escape(label)}">
<style>{style}</style>
<defs><clipPath id="tube"><rect width="1200" height="{height}" rx="16"/></clipPath>
<radialGradient id="glow" cx=".42" cy=".42" r=".8"><stop offset="0" stop-color="#0c3a24" stop-opacity=".85"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>
<linearGradient id="band" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{MINT}" stop-opacity="0"/><stop offset=".8" stop-color="{MINT}" stop-opacity=".055"/><stop offset="1" stop-color="{MINT}" stop-opacity="0"/></linearGradient>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1.4" fill="#000" fill-opacity=".26"/></pattern></defs>
<g clip-path="url(#tube)" font-family="{FONT}"><rect width="1200" height="{height}" fill="{BG}"/><rect width="1200" height="{height}" fill="url(#glow)"/>
<rect width="1200" height="38" fill="{DIM}" fill-opacity=".55"/><rect x="24" y="14" width="10" height="10" fill="{MINT}"/>{text(46, 24, title, 14)}
<path d="M1106 24h12M1134 14h10v10h-10zM1161 14l10 10M1171 14l-10 10" stroke="{MID}" stroke-width="1.6" fill="none"/>
{body}
<rect class="band" width="1200" height="160" fill="url(#band)" transform="translate(0 -200)"/><rect width="1200" height="{height}" fill="url(#scan)"/></g>
<rect x="1" y="1" width="1198" height="{height - 2}" rx="15" fill="none" stroke="{DIM}" stroke-width="2"/>
</svg>
"""
    (OUT / filename).write_text(svg, encoding="utf-8")


def hero(d):
    art = (ROOT / "assets" / "hero-art.svgfrag").read_text(encoding="utf-8")
    body = command(44, f"fetch {USER}") + f'<g font-size="11.6">{art}</g>'
    body += text(560, 134, NAME, 46, BRIGHT, 1.0, bold=True)
    body += text(560, 168, TITLE, 20, MINT, 1.1, bold=True)
    body += "".join(text(560, 196 + i * 22, line, 15.5, TEXT, 1.2 + i * 0.1) for i, line in enumerate(TAGLINE))
    body += rect(560, 232, 596, 2, MID, 1.3, "grow")
    rows = [("uptime", f"{d['years']} years on GitHub"), ("location", LOCATION),
            ("speaks", ", ".join(n for n, _, _ in d["languages"][:3])),
            ("year", f"{d['year_total']:,} contributions"),
            ("active", f"{d['active']} of {d['days']} days"),
            ("streak", f"{d['streak']} days at best"),
            ("stars", f"{d['stars']:,}"), ("followers", f"{d['followers']:,}")]
    for i, (key, value) in enumerate(rows):
        y, delay = 264 + i * 30, 1.35 + i * 0.09
        body += text(560, y, key, 17, MINT, delay, bold=True) + text(1156, y, value, 17, TEXT, delay, end=True)
    peak = max(d["weekly"], default=0) or 1
    step = 596 / max(len(d["weekly"]), 1)
    for i, count in enumerate(d["weekly"]):
        h = 3 + 52 * count / peak
        body += rect(f"{560 + i * step:.1f}", f"{560 - h:.1f}", step - 3, h, MINT, 2.1 + i * 0.012, "up")
    x = 560
    for _, share, color in d["languages"]:
        body += rect(f"{x:.1f}", 574, max(596 * share - 4, 2), 11, color, 2.7, "grow")
        x += 596 * share
    body += text(44, 610, "$", 18, MID, bold=True) + rect(66, 595, 11, 19, MINT, extra=' class="cur"')
    terminal("hero.svg", 640, f"{USER}: session",
             f"{NAME}, {TITLE}, {LOCATION}. {d['year_total']} contributions in the last year.", body)


def stats(d):
    body = command(36, "git stats") + command(640, "languages --by bytes")
    rows = [("commits (12 months)", d["commits"]), ("pull requests", d["prs"]), ("issues", d["issues"]),
            ("public repositories", d["repo_count"]), ("stars earned", d["stars"]), ("followers", d["followers"])]
    for i, (key, value) in enumerate(rows):
        y, delay = 130 + i * 38, 0.4 + i * 0.09
        body += text(36, y, key, 18, MINT, delay, bold=True) + text(560, y, f"{value:,}", 20, BRIGHT, delay, end=True)
        body += rect(36, y + 11, 524, 1, DIM)
    body += rect(600, 56, 2, 296, DIM)
    for i, (name, share, color) in enumerate(d["languages"]):
        y, delay = 128 + i * 38, 0.6 + i * 0.09
        body += text(640, y, clip(name, 18), 16, TEXT, delay) + text(1164, y, f"{share:.1%}", 16, TEXT, delay, end=True)
        body += rect(830, y - 12, 260, 13, DIM) + rect(830, y - 12, max(260 * share, 2), 13, color, delay, "grow")
    terminal("stats.svg", 370, f"{USER}: stats", "GitHub statistics and most used languages", body)


def trophies(d):
    cups = [("MultiLanguage", d["language_count"], (3, 6, 10)), ("Commits", d["commits"], (100, 500, 1000)),
            ("PullRequest", d["prs"], (10, 50, 200)), ("Repositories", d["repo_count"], (10, 25, 50)),
            ("Stars", d["stars"], (10, 50, 200)), ("Experience", d["years"], (2, 4, 7))]
    body = command(36, "ls trophies/")
    cup = "M-22-26h44v12c0 17-9 28-18 31v9h12v9h-36v-9h12v-9c-9-3-14-14-14-31zM-22-20h-11c0 13 5 19 13 21M22-20h11c0 13-5 19-13 21"
    body += f'''<style>
.rise{{animation:rise .7s cubic-bezier(.16,1,.3,1) backwards}}
@keyframes rise{{from{{opacity:0;transform:translateY(22px)}}}}
.shine{{animation:shine 6s ease-in-out infinite backwards}}
@keyframes shine{{0%{{transform:translateX(0)}}22%,100%{{transform:translateX(160px)}}}}
.halo{{opacity:.3;animation:halo 3.2s ease-in-out infinite}}
@keyframes halo{{50%{{opacity:.9}}}}
@media (prefers-reduced-motion: reduce){{*{{animation:none !important}}}}
</style>
<defs><clipPath id="cup"><path d="{cup}"/></clipPath>
<linearGradient id="light" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BRIGHT}" stop-opacity="0"/><stop offset=".5" stop-color="{BRIGHT}" stop-opacity=".75"/><stop offset="1" stop-color="{BRIGHT}" stop-opacity="0"/></linearGradient></defs>'''
    for i, (name, value, levels) in enumerate(cups):
        x, delay = 108 + i * 197, 0.4 + i * 0.12
        rank = ["C", "B", "A", "S"][sum(value >= level for level in levels)]
        body += f'<g class="rise" style="animation-delay:{delay:.2f}s">'
        body += f'<rect x="{x - 90}" y="98" width="180" height="182" rx="10" fill="{DIM}" fill-opacity=".35" stroke="{MID}"/>'
        body += f'<path transform="translate({x} 143)" d="{cup}" fill="{DIM}" stroke="{MINT}" stroke-width="2.4"/>'
        # A band of light crosses each cup in turn; it rests outside the clip between passes.
        body += (f'<g transform="translate({x} 143)" clip-path="url(#cup)"><g transform="skewX(-20)">'
                 f'<rect class="shine" style="animation-delay:{1.4 + i * 0.35:.2f}s" x="-90" y="-34" width="26" height="70" fill="url(#light)"/></g></g>')
        if rank == "S":
            body += (f'<g class="halo" fill="none" stroke="{MINT}"><rect x="{x - 90}" y="98" width="180" height="182" rx="10" stroke-width="7" stroke-opacity=".25"/>'
                     f'<rect x="{x - 90}" y="98" width="180" height="182" rx="10" stroke-width="2"/></g>')
        body += text(x, 147, rank, 22, BRIGHT, bold=True, extra=' text-anchor="middle"')
        body += text(x, 205, name, 15, MINT, bold=True, extra=' text-anchor="middle"')
        body += text(x, 246, f"{value:,}", 28, BRIGHT, bold=True, extra=' text-anchor="middle"')
        unit = {"MultiLanguage": "languages", "Commits": "in 12 months", "PullRequest": "opened",
                "Repositories": "public", "Stars": "earned", "Experience": "years"}[name]
        body += text(x, 267, unit, 12.5, TEXT, extra=' text-anchor="middle"') + "</g>"
    terminal("trophies.svg", 305, f"{USER}: trophies", "GitHub trophies", body)


def work(d):
    body = command(36, "ls work/") + command(688, "history --by month")
    body += rect(660, 38, 2, 396, DIM)
    for i, repo in enumerate(d["latest"]):
        y, delay = 109 + i * 80, 0.6 + i * 0.16
        lang = repo["primaryLanguage"] or {}
        meta = lang.get("name", "Docs")
        body += rect(36, y, 6, 56, MINT)
        body += text(56, y + 13, clip(repo["name"] + "/", 34), 19, BRIGHT, delay, bold=True)
        body += text(634, y + 13, meta, 13.5, MINT, delay, end=True)
        for n, line in enumerate(wrap(repo["description"] or "No description yet.", 64, 2)):
            body += text(56, y + 36 + n * 19, line, 14, TEXT, delay)
    peak = max((c for _, c in d["months"]), default=0) or 1
    for i, (month, count) in enumerate(d["months"]):
        y, delay = 118 + i * 27, 0.95 + i * 0.05
        name = date(int(month[:4]), int(month[5:]), 1).strftime("%b").lower()
        body += text(688, y, name, 15, MINT, delay, bold=True) + text(1164, y, f"{count:,}", 15, TEXT, delay, end=True)
        body += rect(746, y - 12, 356, 14, DIM) + rect(746, y - 12, 356 * count / peak, 14, MINT, delay, "grow")
    body += rect(0, 436, 1200, 34, MINT)
    body += text(20, 458, f"[{USER}]", 14, BG, bold=True)
    body += text(1180, 458, f"{d['first']} to {d['last']}", 14, BG, bold=True, end=True)
    names = ", ".join(r["name"] for r in d["latest"])
    terminal("work.svg", 470, f"{USER}: work | history", f"Latest projects: {names}", body)


TITLES = {
    "stack": "cat tech-stack-and-tools", "quote": "cat deep-learning-deep-thoughts", "social": "ls find-me-here/",
}
LABELS = {
    "languages": "languages", "frameworks": "frameworks-and-libraries", "data": "data-and-visualization",
    "tools": "tools-and-platforms", "cloud": "cloud-and-big-data", "iot": "iot-and-embedded",
    "design": "design-and-creative", "gaming": "gaming-and-platforms", "hardware": "hardware",
}


def bars():
    """Green replacements for the Markdown headings, which GitHub cannot recolour."""
    for key, value in TITLES.items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="64" viewBox="0 0 1200 64">'
               f'<rect x="1" y="1" width="1198" height="62" rx="12" fill="{BG}" stroke="{DIM}" stroke-width="2"/>'
               f'<g font-family="{FONT}"><text x="600" y="41" font-size="24" font-weight="700" text-anchor="middle">'
               f'<tspan fill="{MID}">$ </tspan><tspan fill="{BRIGHT}">{escape(value)}</tspan></text></g></svg>\n')
        (OUT / f"title-{key}.svg").write_text(svg, encoding="utf-8")
    for key, value in LABELS.items():
        width = 34 + round(len(value) * 9.7)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="30">'
               f'<rect x=".5" y=".5" width="{width - 1}" height="29" rx="6" fill="{BG}" stroke="{DIM}"/>'
               f'<g font-family="{FONT}">{text(10, 20, "#", 15, MID, bold=True)}'
               f'{text(24, 20, value, 15, MINT, bold=True, extra=f' textLength="{width - 34}" lengthAdjust="spacingAndGlyphs"')}</g></svg>\n')
        (OUT / f"label-{key}.svg").write_text(svg, encoding="utf-8")


def quote():
    lines = ["\u201cMy model\u2019s accuracy: 99.9% confident", "it\u2019s wrong 100% of the time.\u201d"]
    body = command(36, "fortune --data-science")
    for i, line in enumerate(lines):
        body += text(600, 148 + i * 52, line, 36, BRIGHT, 0.5 + i * 0.3, bold=True, extra=' text-anchor="middle"')
    body += text(600, 262, "\u2013 Every Data Scientist at 3 AM", 20, MINT, 1.2, extra=' text-anchor="middle"')
    terminal("quote.svg", 300, f"{USER}: deep thoughts", " ".join(lines), body)


def footer():
    message = "Session closed. Thanks for stopping by."
    body = text(44, 90, "$ exit", 18, MINT, bold=True)
    body += text(600, 148, message, 34, BRIGHT, 0.5, bold=True, extra=' text-anchor="middle"')
    body += rect(150, 180, 900, 2, MID, 0.8, "grow")
    terminal("footer.svg", 220, f"{USER}: session closed", message, body)


def main():
    OUT.mkdir(exist_ok=True)
    data = summarise(fetch())
    hero(data)
    stats(data)
    trophies(data)
    work(data)
    footer()
    quote()
    bars()


if __name__ == "__main__":
    main()
