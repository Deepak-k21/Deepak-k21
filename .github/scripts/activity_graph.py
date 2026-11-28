"""Generate a themed, animated contribution activity graph SVG.

Reads the contribution calendar from the GitHub GraphQL API (includes private
contribution counts when "Private contributions" is enabled on the profile)
and writes assets/activity-graph.svg. Runs in GitHub Actions; no dependencies.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

USER = os.environ.get("USERNAME", "Deepak-k21")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
DAYS = int(os.environ.get("DAYS", "31"))
OUT = os.environ.get("OUT", "assets/activity-graph.svg")

BG, GRID, TEXT, MUTED = "#0B0F1A", "#1C2333", "#E6F1FF", "#8B949E"
CYAN, VIOLET, DEEP = "#00D4FF", "#A78BFA", "#3B1F6E"


def fetch_days():
    if os.environ.get("SAMPLE"):
        with open(os.environ["SAMPLE"]) as f:
            return json.load(f)
    query = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def build(days):
    days = days[-DAYS:]
    W, H = 1000, 340
    L, R, T, B = 60, 30, 70, 60
    pw, ph = W - L - R, H - T - B
    peak = max(c for _, c in days) or 1
    step = max(1, -(-peak // 4))  # ceil(peak/4)
    top = step * 4
    n = len(days)
    xs = [L + pw * i / (n - 1) for i in range(n)]
    ys = [T + ph - ph * c / top for _, c in days]

    # smooth curve (Catmull-Rom -> cubic Bezier)
    pts = list(zip(xs, ys))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(n - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < n else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        c1 = (c1[0], min(c1[1], T + ph))
        c2 = (c2[0], min(c2[1], T + ph))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    area = d + f" L{xs[-1]:.1f},{T + ph} L{xs[0]:.1f},{T + ph} Z"

    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c)
    first = dt.date.fromisoformat(days[0][0]).strftime("%b %d")
    last = dt.date.fromisoformat(days[-1][0]).strftime("%b %d, %Y")

    grid = []
    for k in range(5):
        y = T + ph - ph * k / 4
        grid.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W - R}" y2="{y:.1f}" stroke="{GRID}" stroke-dasharray="3 5"/>')
        grid.append(f'<text x="{L - 12}" y="{y + 4:.1f}" text-anchor="end" class="axis">{step * k}</text>')
    labels = []
    for i, (date, _) in enumerate(days):
        if i % 5 == 0 or i == n - 1:
            labels.append(f'<text x="{xs[i]:.1f}" y="{T + ph + 24}" text-anchor="middle" class="axis">{dt.date.fromisoformat(date).day}</text>')
    dots = []
    for i, ((date, c), x, y) in enumerate(zip(days, xs, ys)):
        delay = 1.2 + i * 0.03
        dots.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{BG}" stroke="{VIOLET}" stroke-width="2" '
            f'class="dot" style="animation-delay:{delay:.2f}s"><title>{date}: {c} contributions</title></circle>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contribution activity, last {n} days">
<defs>
  <linearGradient id="line" x1="0" x2="1"><stop offset="0" stop-color="{VIOLET}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity=".35"/><stop offset=".6" stop-color="{DEEP}" stop-opacity=".25"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></linearGradient>
  <filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<style>
  text {{ font-family: 'JetBrains Mono', 'Segoe UI', Ubuntu, monospace; }}
  .title {{ fill: {TEXT}; font-size: 20px; font-weight: 700; }}
  .sub {{ fill: {MUTED}; font-size: 13px; }}
  .stat {{ fill: {CYAN}; font-size: 13px; font-weight: 600; }}
  .axis {{ fill: {MUTED}; font-size: 11px; }}
  .line {{ stroke-dasharray: 3000; stroke-dashoffset: 3000; animation: draw 2.2s ease-out forwards; }}
  .area {{ opacity: 0; animation: fade 1.2s ease-out .9s forwards; }}
  .dot {{ opacity: 0; animation: pop .4s ease-out forwards; }}
  @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
  @keyframes fade {{ to {{ opacity: 1; }} }}
  @keyframes pop {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
</style>
<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="none" stroke="{DEEP}"/>
<text x="{L - 20}" y="38" class="title">Contribution Activity</text>
<text x="{L - 20}" y="58" class="sub">{first} – {last}</text>
<text x="{W - R}" y="38" text-anchor="end" class="stat">{total} contributions</text>
<text x="{W - R}" y="58" text-anchor="end" class="sub">{active}/{n} active days · peak {peak}</text>
{''.join(grid)}
{''.join(labels)}
<path d="{area}" fill="url(#fill)" class="area"/>
<path d="{d}" fill="none" stroke="url(#line)" stroke-width="3" stroke-linecap="round" filter="url(#glow)" class="line"/>
{''.join(dots)}
</svg>
'''


if __name__ == "__main__":
    svg = build(fetch_days())
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {OUT}")
