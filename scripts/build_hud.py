"""Builds assets/live.svg from public GitHub data. Runs daily in .github/workflows/profile.yml.

Stdlib only, no token needed: the public contributions page + the REST repos/user endpoints.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from collections import Counter
from xml.sax.saxutils import escape as X

USER = os.environ.get("PROFILE_USER", "HarshitSaini111")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/live.svg"
LANG_COLORS = {"JavaScript": "#f7df1e", "Jupyter Notebook": "#f97316", "Python": "#4b8bbe", "Java": "#ef4444", "TypeScript": "#3b82f6", "CSS": "#a855f7", "HTML": "#f472b6"}
SANS = "Inter, Segoe UI, Helvetica, Arial, sans-serif"
MONO = "JetBrains Mono, SFMono-Regular, Menlo, Consolas, monospace"


def get(url, as_json=True):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-hud", "Accept": "application/vnd.github+json"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode()
    return json.loads(body) if as_json else body


def calendar(html):
    """[(date, count)] oldest first, parsed from the public contributions page."""
    tips = {m[0]: m[1] for m in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html)}
    days = []
    for cid, date in re.findall(r'id="([^"]+)"[^>]*data-date="([\d-]+)"', html) + [
        (b, a) for a, b in re.findall(r'data-date="([\d-]+)"[^>]*id="([^"]+)"', html)
    ]:
        m = re.match(r"(\d+) contribution", tips.get(cid, ""))
        days.append((date, int(m.group(1)) if m else 0))
    return sorted(set(days))


def streaks(days):
    best = cur = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    for _, n in reversed(days):
        if n:
            cur += 1
        elif cur or _ != days[-1][0]:  # today with 0 does not break the streak yet
            break
    return cur, best


def ago(iso, now):
    s = (now - dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds()
    for unit, sec in (("d", 86400), ("h", 3600), ("m", 60)):
        if s >= sec:
            return f"{int(s // sec)}{unit} ago"
    return "just now"


def fade(b, d=0.5):
    return f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{b/(b+d):.3f};1" dur="{b+d:.2f}s" fill="freeze"/>'


def render(user, repos, days, now):
    total = sum(n for _, n in days)
    cur, best = streaks(days)
    wd = Counter()
    for d, n in days:
        wd[dt.date.fromisoformat(d).strftime("%A")] += n
    busiest = wd.most_common(1)[0][0] if total else "—"
    own = [r for r in repos if not r["fork"]]
    langs = Counter(r["language"] for r in own if r["language"]).most_common(5)
    latest = max((r for r in own if r["name"] != user), key=lambda r: r["pushed_at"], default=None)

    W, H = 1000, 384
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#110f1f"/><stop offset="1" stop-color="#05060a"/></linearGradient><linearGradient id="brand" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#a78bfa"/><stop offset=".5" stop-color="#f472b6"/><stop offset="1" stop-color="#22d3ee"/></linearGradient><radialGradient id="aur"><stop offset="0" stop-color="#8b5cf6" stop-opacity=".28"/><stop offset="1" stop-color="#8b5cf6" stop-opacity="0"/></radialGradient>'
         '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#fff" fill-opacity=".025"/></pattern>'
         '<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22d3ee" stop-opacity="0"/><stop offset="1" stop-color="#22d3ee" stop-opacity=".10"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/><rect width="{W}" height="{H}" rx="16" fill="url(#scan)"/>',
         f'<circle cx="{W-120}" cy="40" r="260" fill="url(#aur)"><animate attributeName="cx" values="{W-120};{W-260};{W-120}" dur="10s" repeatCount="indefinite"/></circle>',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="#27272a"/>',
         # scanning beam
         f'<rect x="1" y="-60" width="{W-2}" height="60" fill="url(#beam)"><animate attributeName="y" values="-60;{H}" dur="5s" repeatCount="indefinite"/></rect>']
    # corner brackets
    for x, y, dx, dy in ((14, 14, 1, 1), (W-14, 14, -1, 1), (14, H-14, 1, -1), (W-14, H-14, -1, -1)):
        s.append(f'<path d="M{x} {y+16*dy}V{y}H{x+16*dx}" fill="none" stroke="#a78bfa" stroke-width="1.5" stroke-opacity=".8"/>')
    s.append(f'<text x="36" y="48" font-family="{MONO}" font-size="13" font-weight="700" fill="url(#brand)" letter-spacing="3">HARSHIT://LIVE</text>')
    s.append(f'<circle cx="204" cy="44" r="4" fill="#34d399"><animate attributeName="opacity" values="1;.15;1" dur="1.2s" repeatCount="indefinite"/></circle>'
             f'<text x="215" y="48" font-family="{MONO}" font-size="11" fill="#34d399" letter-spacing="1">ONLINE</text>')
    s.append(f'<text x="{W-36}" y="48" font-family="{MONO}" font-size="11" fill="#71717a" text-anchor="end">auto-synced {now:%d %b %Y · %H:%M} UTC · github actions</text>')
    s.append(f'<rect x="36" y="64" width="{W-72}" height="1.5" fill="url(#brand)" opacity=".6"/>')

    tiles = [(f"{total}", "contributions · last 12 months"), (f"{cur}d", "current streak"),
             (f"{best}d", "longest streak"), (f"{len(own)}", "public repositories")]
    tint = ["#a78bfa", "#f472b6", "#fbbf24", "#22d3ee"]
    for i, (v, k) in enumerate(tiles):
        x = 36 + i * 237; c = tint[i]
        s.append(f'<g>{fade(.2 + i * .15)}<rect x="{x}" y="84" width="221" height="92" rx="12" fill="{c}" fill-opacity=".07" stroke="{c}" stroke-opacity=".35"/>'
                 f'<rect x="{x}" y="84" width="4" height="92" rx="2" fill="{c}"/>'
                 f'<text x="{x+20}" y="134" font-family="{SANS}" font-size="38" font-weight="800" fill="{c}" letter-spacing="-1">{X(v)}</text>'
                 f'<text x="{x+20}" y="160" font-family="{MONO}" font-size="11" fill="#71717a">{X(k)}</text></g>')

    # mini heatmap: last 26 weeks, wave-in by column
    s.append(f'<text x="36" y="210" font-family="{MONO}" font-size="11" fill="#71717a" letter-spacing="2">LAST 26 WEEKS</text>')
    recent = days[-26 * 7:]
    mx = max([n for _, n in recent] + [1])
    shades = ["#1c1b2e", "#4c1d95", "#7c3aed", "#c084fc", "#22d3ee"]
    for i, (d, n) in enumerate(recent):
        col, row = divmod(i, 7)
        lvl = 0 if n == 0 else min(4, 1 + int(3 * n / mx))
        x, y = 36 + col * 17, 222 + row * 15
        s.append(f'<rect x="{x}" y="{y}" width="13" height="11" rx="2.5" fill="{shades[lvl]}">{fade(.5 + col * .04, .3)}</rect>')

    # languages
    lx = 500
    s.append(f'<text x="{lx}" y="210" font-family="{MONO}" font-size="11" fill="#71717a" letter-spacing="2">LANGUAGES · BY REPO</text>')
    top = langs[0][1] if langs else 1
    for i, (name, n) in enumerate(langs):
        y = 224 + i * 20
        w = 300 * n / top
        s.append(f'<text x="{lx}" y="{y+10}" font-family="{MONO}" font-size="11" fill="#d4d4d8">{X(name[:16])}</text>'
                 f'<rect x="{lx+128}" y="{y+1}" width="300" height="10" rx="5" fill="#1c1b2e"/>'
                 f'<rect x="{lx+128}" y="{y+1}" width="{w:.0f}" height="10" rx="5" fill="{LANG_COLORS.get(name, "#a78bfa")}">'
                 f'<animate attributeName="width" values="0;0;{w:.0f}" keyTimes="0;.3;1" dur="1.6s" fill="freeze"/></rect>'
                 f'<text x="{lx+460}" y="{y+10}" font-family="{MONO}" font-size="11" fill="#71717a" text-anchor="end">{n}</text>')
    if latest:
        s.append(f'<text x="36" y="{H-22}" font-family="{MONO}" font-size="11.5" fill="#a1a1aa">'
                 f'<tspan fill="#71717a">last push →</tspan> <tspan fill="#22d3ee">{X(latest["name"])}</tspan> · {ago(latest["pushed_at"], now)}'
                 f'<tspan fill="#71717a">  ·  busiest day: </tspan><tspan fill="#f472b6">{busiest}</tspan></text>')
    s.append("</svg>")
    return "\n".join(s)


def main():
    now = dt.datetime.now(dt.timezone.utc)
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    days = calendar(get(f"https://github.com/users/{USER}/contributions", as_json=False))
    assert len(days) > 300, f"calendar parse failed: {len(days)} days"
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w") as f:
        f.write(render(USER, repos, days, now))
    print(f"wrote {OUT}: {sum(n for _, n in days)} contributions, {len(repos)} repos")


if __name__ == "__main__":
    # self-check for the streak logic
    assert streaks([("a", 1), ("b", 1), ("c", 0), ("d", 2), ("e", 0)]) == (1, 2)
    assert streaks([("a", 1), ("b", 3)]) == (2, 2)
    main()
