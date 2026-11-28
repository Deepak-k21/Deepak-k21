"""Generate a themed streak card (total, current streak, longest streak).

Uses the GitHub GraphQL contribution calendar for every contribution year, so it
counts private contributions when "Private contributions" is enabled on the
profile. Writes assets/streak.svg. No dependencies.
"""
import datetime as dt
import json
import os
import urllib.request

USER = os.environ.get("USERNAME", "Deepak-k21")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT", "assets/streak.svg")

BG, TEXT, MUTED = "#0B0F1A", "#E6F1FF", "#8B949E"
CYAN, VIOLET, DEEP = "#00D4FF", "#A78BFA", "#3B1F6E"


def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]


def fetch_days():
    if os.environ.get("SAMPLE"):
        with open(os.environ["SAMPLE"]) as f:
            return [tuple(x) for x in json.load(f)]
    years = gql(
        "query($l:String!){user(login:$l){contributionsCollection{contributionYears}}}", {"l": USER}
    )["user"]["contributionsCollection"]["contributionYears"]
    q = """query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){
      contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    days = {}
    today = dt.date.today().isoformat()
    for y in years:
        cal = gql(q, {"l": USER, "f": f"{y}-01-01T00:00:00Z", "t": f"{y}-12-31T23:59:59Z"})
        for w in cal["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                if d["date"] <= today:
                    days[d["date"]] = d["contributionCount"]
    return sorted(days.items())


def streaks(days):
    first = next((d for d, c in days if c), days[0][0])
    total = sum(c for _, c in days)
    longest = (0, None, None)
    run, start = 0, None
    for d, c in days:
        if c:
            run, start = run + 1, start or d
            if run > longest[0]:
                longest = (run, start, d)
        else:
            run, start = 0, None
    # current streak: today may still be empty, so start from yesterday in that case
    i = len(days) - 1
    if days[i][1] == 0:
        i -= 1
    cur, end = 0, days[i][0] if i >= 0 else None
    while i >= 0 and days[i][1]:
        cur, i = cur + 1, i - 1
    cur_start = days[i + 1][0] if cur else None
    return total, first, cur, cur_start, end if cur else None, longest


def fmt(d, year=True):
    if not d:
        return ""
    x = dt.date.fromisoformat(d)
    return x.strftime("%b %d, %Y") if year else x.strftime("%b %d")


def build(days):
    total, first, cur, cs, ce, (lg, ls, le) = streaks(days)
    W, H = 900, 220
    cx = [150, 450, 750]

    def rng(a, b):
        if not a:
            return "—"
        same = a[:4] == b[:4]
        return f"{fmt(a, not same)} – {fmt(b)}" if a != b else fmt(a)

    ring_len = 2 * 3.14159 * 48
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contribution streaks">
<defs>
  <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{VIOLET}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<style>
  text {{ font-family: 'JetBrains Mono', 'Segoe UI', Ubuntu, monospace; text-anchor: middle; }}
  .num {{ fill: {TEXT}; font-size: 30px; font-weight: 700; }}
  .big {{ fill: {CYAN}; font-size: 34px; font-weight: 800; }}
  .lbl {{ fill: {TEXT}; font-size: 14px; font-weight: 600; }}
  .cur {{ fill: {CYAN}; }}
  .date {{ fill: {MUTED}; font-size: 11.5px; }}
  .fade {{ opacity: 0; animation: fade .7s ease-out forwards; }}
  .ringa {{ stroke-dasharray: {ring_len:.1f}; stroke-dashoffset: {ring_len:.1f}; animation: draw 1.4s ease-out .3s forwards; }}
  .flame {{ transform-origin: 450px 52px; animation: flick 1.6s ease-in-out infinite alternate; }}
  @keyframes fade {{ to {{ opacity: 1; }} }}
  @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
  @keyframes flick {{ from {{ transform: scale(1); }} to {{ transform: scale(1.12); }} }}
</style>
<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="none" stroke="{DEEP}"/>
<line x1="300" y1="36" x2="300" y2="184" stroke="{DEEP}"/>
<line x1="600" y1="36" x2="600" y2="184" stroke="{DEEP}"/>

<g class="fade" style="animation-delay:.1s">
  <text x="{cx[0]}" y="92" class="num">{total:,}</text>
  <text x="{cx[0]}" y="128" class="lbl">Total Contributions</text>
  <text x="{cx[0]}" y="152" class="date">{fmt(first)} – Present</text>
</g>

<circle cx="{cx[1]}" cy="94" r="48" fill="none" stroke="{DEEP}" stroke-width="6"/>
<circle cx="{cx[1]}" cy="94" r="48" fill="none" stroke="url(#ring)" stroke-width="6" stroke-linecap="round"
        transform="rotate(-90 {cx[1]} 94)" filter="url(#glow)" class="ringa"/>
<g class="flame"><path d="M450 36 c6 8 12 12 8 22 c-2 5 -6 6 -8 6 c-2 0 -6 -1 -8 -6 c-3 -7 2 -12 4 -16 c1 4 3 6 4 6 c0 -4 -2 -8 0 -12z" fill="{VIOLET}" stroke="{BG}" stroke-width="3"/></g>
<g class="fade" style="animation-delay:.5s">
  <text x="{cx[1]}" y="107" class="big">{cur}</text>
  <text x="{cx[1]}" y="170" class="lbl cur">Current Streak</text>
  <text x="{cx[1]}" y="192" class="date">{rng(cs, ce)}</text>
</g>

<g class="fade" style="animation-delay:.8s">
  <text x="{cx[2]}" y="92" class="num">{lg}</text>
  <text x="{cx[2]}" y="128" class="lbl">Longest Streak</text>
  <text x="{cx[2]}" y="152" class="date">{rng(ls, le)}</text>
</g>
</svg>
'''


if __name__ == "__main__":
    svg = build(fetch_days())
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {OUT}")
