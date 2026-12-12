"""Builds assets/impact.svg: headline numbers plus a live "last push" line.

Runs daily in .github/workflows/profile.yml. Stdlib only; uses the public REST API.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape as X

USER = os.environ.get("PROFILE_USER", "HarshitSaini111")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/impact.svg"
SANS = "Inter, Segoe UI, Helvetica, Arial, sans-serif"
MONO = "JetBrains Mono, SFMono-Regular, Menlo, Consolas, monospace"
V, B, T = "#A78BFA", "#60A5FA", "#2DD4BF"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-impact", "Accept": "application/vnd.github+json"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def ago(iso, now):
    s = (now - dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds()
    for unit, sec in (("d", 86400), ("h", 3600), ("m", 60)):
        if s >= sec:
            return f"{int(s // sec)}{unit} ago"
    return "just now"


def render(repos, now):
    own = [r for r in repos if not r["fork"]]
    latest = max((r for r in own if r["name"] != USER), key=lambda r: r["pushed_at"], default=None)
    stats = [("3", "live products", "RepoMind · ResumeScore · StockSim"),
             ("13", "projects showcased", "AI, agents, web and ML"),
             ("149", "tests on RepoMind", "SSRF, injection, privacy"),
             (str(len(own)), "public repositories", "and counting")]
    W, H = 1000, 196
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs>'
         f'<linearGradient id="brand" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{V}"/><stop offset=".5" stop-color="{B}"/><stop offset="1" stop-color="{T}"/></linearGradient>'
         f'<linearGradient id="num" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#C4B5FD"/></linearGradient>'
         f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0E0D16"/><stop offset="1" stop-color="#06060A"/></linearGradient>'
         f'<linearGradient id="border" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{V}" stop-opacity=".55"/><stop offset=".5" stop-color="#fff" stop-opacity=".06"/><stop offset="1" stop-color="{T}" stop-opacity=".45"/></linearGradient>'
         f'<radialGradient id="g"><stop offset="0" stop-color="{V}" stop-opacity=".25"/><stop offset="1" stop-color="{V}" stop-opacity="0"/></radialGradient>'
         f'<clipPath id="c"><rect width="{W}" height="{H}" rx="20"/></clipPath></defs>',
         f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#bg)"/>'
         f'<circle cx="500" cy="0" r="420" fill="url(#g)"><animate attributeName="cx" values="300;700;300" dur="14s" repeatCount="indefinite"/></circle></g>',
         f'<rect x=".6" y=".6" width="{W-1.2}" height="{H-1.2}" rx="20" fill="none" stroke="url(#border)" stroke-width="1.2"/>']
    for i, (v, k, sub) in enumerate(stats):
        x = 40 + i * 236
        b = .2 + i * .15
        s.append(f'<g><animate attributeName="opacity" values="0;0;1" keyTimes="0;{b/(b+.5):.3f};1" dur="{b+.5:.2f}s" fill="freeze"/>'
                 f'<text x="{x}" y="88" font-family="{SANS}" font-size="52" font-weight="800" fill="url(#num)" letter-spacing="-2">{X(v)}</text>'
                 f'<text x="{x+2}" y="114" font-family="{SANS}" font-size="14" font-weight="600" fill="#E4E4EF">{X(k)}</text>'
                 f'<text x="{x+2}" y="134" font-family="{SANS}" font-size="12.5" fill="#7C7C92">{X(sub)}</text></g>')
        if i:
            s.append(f'<rect x="{x-20}" y="46" width="1" height="92" fill="#fff" fill-opacity=".08"/>')
    s.append(f'<rect x="32" y="154" width="{W-64}" height="1" fill="#fff" fill-opacity=".07"/>')
    s.append(f'<circle cx="46" cy="176" r="4" fill="{T}"><animate attributeName="opacity" values="1;.3;1" dur="1.8s" repeatCount="indefinite"/></circle>')
    line = '<tspan fill="#E4E4EF">Now building</tspan> RepoMind &amp; AckForge'
    if latest:
        line += f'   <tspan fill="#52525B">/</tspan>   last push <tspan fill="#E4E4EF">{X(latest["name"])}</tspan> · {ago(latest["pushed_at"], now)}'
    s.append(f'<text x="60" y="180.5" font-family="{MONO}" font-size="12" fill="#8A8AA0" xml:space="preserve">{line}</text>')
    s.append(f'<text x="{W-36}" y="180.5" font-family="{MONO}" font-size="11" fill="#52525B" text-anchor="end">synced {now:%d %b %Y} · github actions</text>')
    s.append("</svg>")
    return "\n".join(s)


def main():
    now = dt.datetime.now(dt.timezone.utc)
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w") as f:
        f.write(render(repos, now))
    print(f"wrote {OUT}: {len(repos)} repos")


if __name__ == "__main__":
    _now = dt.datetime(2026, 1, 2, tzinfo=dt.timezone.utc)
    assert ago("2026-01-01T00:00:00Z", _now) == "1d ago" and ago("2026-01-01T23:59:30Z", _now) == "just now"
    main()
