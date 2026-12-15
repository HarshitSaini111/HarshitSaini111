"""Builds crimson-themed assets/stats.svg and assets/streak.svg from public GitHub data.

Runs daily in .github/workflows/profile.yml. Stdlib only.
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
OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "assets"
MONO = "JetBrains Mono, SFMono-Regular, Menlo, Consolas, monospace"

# Crimson + monochrome waffle palette matching the dark red README theme
WAFFLE_COLORS = [
    "#ef4444",  # primary bright crimson
    "#b91c1c",  # deep crimson
    "#e4e4e7",  # crisp off-white contrast
    "#7f1d1d",  # dark maroon
    "#71717a",  # muted zinc
    "#450a0a",  # deep ember
]


def get(url, as_json=True):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "profile-hud",
            "Accept": "application/vnd.github+json",
        },
    )
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode()
    return json.loads(body) if as_json else body


def calendar(html):
    """[(date, count)] oldest first, parsed from the public contributions page."""
    tips = {
        m[0]: m[1]
        for m in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html)
    }
    days = []
    for cid, date in re.findall(r'id="([^"]+)"[^>]*data-date="([\d-]+)"', html) + [
        (b, a)
        for a, b in re.findall(r'data-date="([\d-]+)"[^>]*id="([^"]+)"', html)
    ]:
        m = re.match(r"(\d+) contribution", tips.get(cid, ""))
        days.append((date, int(m.group(1)) if m else 0))
    return sorted(set(days))


def streaks(days):
    best = cur = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    for d, n in reversed(days):
        if n:
            cur += 1
        elif cur or d != days[-1][0]:
            break
    return cur, best


def language_bytes(own_repos):
    """Aggregate language bytes across top active non-fork repos."""
    totals = Counter()
    sorted_repos = sorted(
        [r for r in own_repos if r["name"] != USER],
        key=lambda r: r.get("pushed_at", ""),
        reverse=True,
    )
    for r in sorted_repos[:18]:
        try:
            langs = get(r["languages_url"])
            for k, v in langs.items():
                totals[k] += v
        except Exception:
            if r.get("language"):
                totals[r["language"]] += max(1, r.get("size", 1)) * 1024
    if not totals:
        for r in own_repos:
            if r.get("language"):
                totals[r["language"]] += max(1, r.get("size", 1))
    return totals


def render_stats(total_contribs, pr_count, issue_count, repo_count, best_streak, lang_totals):
    W, H = 1000, 232
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        '<defs><linearGradient id="sbg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#0d090a"/><stop offset="1" stop-color="#09090b"/></linearGradient></defs>',
        f'<rect width="{W}" height="{H}" rx="12" fill="url(#sbg)" stroke="#261315"/>',
        # Section micro-label
        f'<rect x="24" y="18" width="8" height="8" rx="1.5" fill="#ef4444"/>',
        f'<text x="39" y="26" font-family="{MONO}" font-size="12" font-weight="700" fill="#f4f4f5">stats</text>',
        f'<text x="86" y="26" font-family="{MONO}" font-size="11" fill="#71717a">gh api /users/{X(USER)}</text>',
        f'<rect x="570" y="18" width="8" height="8" rx="1.5" fill="#ef4444"/>',
        f'<text x="585" y="26" font-family="{MONO}" font-size="12" font-weight="700" fill="#f4f4f5">languages</text>',
        f'<text x="665" y="26" font-family="{MONO}" font-size="11" fill="#71717a">top repos by code</text>',
    ]

    # Left: 5 stacked-block columns
    metrics = [
        ("contribs", total_contribs),
        ("PRs", pr_count),
        ("issues", issue_count),
        ("repos", repo_count),
        ("streak", best_streak),
    ]
    # Scale blocks nicely between 3 and 9 blocks so visual silhouette matches screenshot 2
    vals = [v for _, v in metrics]
    max_v = max(vals + [1])
    block_shades = ["#450a0a", "#7f1d1d", "#991b1b", "#b91c1c", "#dc2626", "#ef4444"]
    base_y = 186
    block_w, block_h, gap = 54, 10, 3

    for i, (label, val) in enumerate(metrics):
        cx = 44 + i * 96
        # Use sqrt scaling so smaller real counts (PRs=8, issues=9) still render crisp 3-4 block stacks
        ratio = (val / max_v) ** 0.45 if val > 0 else 0.15
        n_blocks = max(3, min(9, int(round(2 + ratio * 7))))

        for b in range(n_blocks):
            by = base_y - (b + 1) * (block_h + gap)
            shade_idx = min(
                len(block_shades) - 1,
                int((b / max(1, n_blocks - 1)) * (len(block_shades) - 1)),
            )
            delay = round(0.08 * i + 0.04 * b, 2)
            s.append(
                f'<rect x="{cx}" y="{by}" width="{block_w}" height="{block_h}" rx="2" fill="{block_shades[shade_idx]}">'
                f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{min(0.9, delay/1.2):.2f};1" dur="1.2s" fill="freeze"/>'
                "</rect>"
            )

        top_y = base_y - n_blocks * (block_h + gap) - 8
        val_str = f"{val}d" if label == "streak" else str(val)
        s.append(
            f'<text x="{cx + block_w/2}" y="{top_y}" font-family="{MONO}" font-size="13" font-weight="700" fill="#f4f4f5" text-anchor="middle">{X(val_str)}</text>'
            f'<text x="{cx + block_w/2}" y="{base_y + 18}" font-family="{MONO}" font-size="11.5" fill="#71717a" text-anchor="middle">{X(label)}</text>'
        )

    # Divider
    s.append('<line x1="544" y1="24" x2="544" y2="208" stroke="#261315"/>')

    # Right: 10x6 Waffle Grid (60 cells) + Language Legend
    total_bytes = sum(lang_totals.values()) or 1
    top5 = lang_totals.most_common(5)
    other_bytes = total_bytes - sum(v for _, v in top5)
    entries = [(name, val) for name, val in top5]
    if other_bytes > 0 and len(entries) == 5:
        entries.append(("Other", other_bytes))

    # Allocate 60 waffle squares proportionally
    cells = []
    counts = [max(1, int(round(60 * v / total_bytes))) for _, v in entries]
    while sum(counts) > 60:
        idx_max = max(range(len(counts)), key=lambda idx: counts[idx])
        counts[idx_max] -= 1
    while sum(counts) < 60:
        counts[0] += 1

    for idx, c in enumerate(counts):
        cells.extend([WAFFLE_COLORS[idx % len(WAFFLE_COLORS)]] * c)

    wx0, wy0 = 570, 56
    sq, wgap = 18, 4
    for idx, color in enumerate(cells[:60]):
        row, col = divmod(idx, 10)
        x = wx0 + col * (sq + wgap)
        y = wy0 + row * (sq + wgap)
        s.append(
            f'<rect x="{x}" y="{y}" width="{sq}" height="{sq}" rx="3" fill="{color}" opacity=".92"/>'
        )

    # Legend to the right of waffle
    lx = 804
    for idx, (name, val) in enumerate(entries):
        ly = 62 + idx * 24
        pct = 100.0 * val / total_bytes
        color = WAFFLE_COLORS[idx % len(WAFFLE_COLORS)]
        short = "Jupyter" if name == "Jupyter Notebook" else name[:11]
        s.append(
            f'<rect x="{lx}" y="{ly-8}" width="8" height="8" rx="2" fill="{color}"/>'
            f'<text x="{lx+15}" y="{ly}" font-family="{MONO}" font-size="11.5" fill="#d4d4d8">{X(short)}</text>'
            f'<text x="{W-24}" y="{ly}" font-family="{MONO}" font-size="11.5" fill="#71717a" text-anchor="end">{pct:.1f}%</text>'
        )

    s.append("</svg>")
    return "\n".join(s)


def render_streak(days):
    W, H = 1000, 196
    total = sum(n for _, n in days)
    cur, best = streaks(days)

    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        '<defs><linearGradient id="kbg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#0d090a"/><stop offset="1" stop-color="#09090b"/></linearGradient></defs>',
        f'<rect x="4" y="11" width="10" height="10" rx="2" fill="#ef4444"/>',
        f'<text x="22" y="21" font-family="{MONO}" font-size="14" font-weight="700" fill="#f4f4f5">streak</text>',
        f'<text x="980" y="21" font-family="{MONO}" font-size="12" fill="#71717a" text-anchor="end">'
        f'<tspan fill="#fca5a5">{total}</tspan> contributions  ·  '
        f'<tspan fill="#fca5a5">{cur}d</tspan> current  ·  '
        f'<tspan fill="#fca5a5">{best}d</tspan> longest</text>',
        f'<rect x="0" y="34" width="{W}" height="{H-34}" rx="12" fill="url(#kbg)" stroke="#261315"/>',
    ]

    # Align last 52 weeks cleanly (oldest Sunday to latest)
    # Pad start to Sunday so rows match Mon/Wed/Fri
    if days:
        first_dt = dt.date.fromisoformat(days[0][0])
        # Python weekday(): Mon=0..Sun=6 -> Sunday=0 offset
        sun_offset = (first_dt.weekday() + 1) % 7
        padded = [("", 0)] * sun_offset + days
    else:
        padded = []

    # Take last 52 columns
    total_cols = (len(padded) + 6) // 7
    if total_cols > 52:
        padded = padded[(total_cols - 52) * 7 :]
        total_cols = 52

    x0, y0 = 56, 68
    step_x, step_y = 17.6, 16.5
    sq = 13

    # Day labels
    for row, lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        s.append(
            f'<text x="44" y="{y0 + row * step_y + 10}" font-family="{MONO}" font-size="10.5" fill="#71717a" text-anchor="end">{lbl}</text>'
        )

    # Month labels
    seen_months = set()
    last_mx = -99
    for col in range(total_cols):
        idx = col * 7
        if idx < len(padded) and padded[idx][0]:
            d = dt.date.fromisoformat(padded[idx][0])
            ym = (d.year, d.month)
            if ym not in seen_months:
                seen_months.add(ym)
                mx = x0 + col * step_x
                if mx - last_mx > 34:
                    s.append(
                        f'<text x="{mx:.1f}" y="56" font-family="{MONO}" font-size="10.5" fill="#71717a">{d.strftime("%b")}</text>'
                    )
                    last_mx = mx

    mx_val = max([n for _, n in padded] + [1])
    shades = ["#141418", "#450a0a", "#7f1d1d", "#dc2626", "#ef4444"]
    for i, (d_str, n) in enumerate(padded):
        if not d_str:
            continue
        col, row = divmod(i, 7)
        lvl = 0 if n == 0 else min(4, 1 + int(3 * n / mx_val))
        x = x0 + col * step_x
        y = y0 + row * step_y
        s.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{sq}" height="{sq}" rx="2.5" fill="{shades[lvl]}"/>'
        )

    s.append("</svg>")
    return "\n".join(s)


def render_contrib_anim(days):
    """Animated crimson contribution skyline + wave matrix + sweeping scanner."""
    W, H = 1000, 276
    total = sum(n for _, n in days)
    if days:
        first_dt = dt.date.fromisoformat(days[0][0])
        sun_offset = (first_dt.weekday() + 1) % 7
        padded = [("", 0)] * sun_offset + days
    else:
        padded = []

    total_cols = (len(padded) + 6) // 7
    if total_cols > 52:
        padded = padded[(total_cols - 52) * 7 :]
        total_cols = 52

    # Weekly totals for skyline
    weekly = []
    for col in range(total_cols):
        chunk = padded[col * 7 : (col + 1) * 7]
        weekly.append(sum(n for _, n in chunk))
    max_wk = max(weekly + [1])
    active_wks = sum(1 for w in weekly if w > 0)

    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        "<defs>",
        '<linearGradient id="cbg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#0e090a"/><stop offset="1" stop-color="#070709"/></linearGradient>',
        '<linearGradient id="barGrad" x1="0" y1="1" x2="0" y2="0">'
        '<stop offset="0" stop-color="#450a0a"/><stop offset=".6" stop-color="#dc2626"/><stop offset="1" stop-color="#fca5a5"/></linearGradient>',
        '<linearGradient id="scanBeam" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#ef4444" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#ef4444" stop-opacity=".14"/>'
        '<stop offset="1" stop-color="#ef4444" stop-opacity="0"/></linearGradient>',
        f'<clipPath id="cclip"><rect x="0" y="34" width="{W}" height="{H-34}" rx="12"/></clipPath>',
        "</defs>",
        '<rect x="4" y="11" width="10" height="10" rx="2" fill="#ef4444"/>',
        f'<text x="22" y="21" font-family="{MONO}" font-size="14" font-weight="700" fill="#f4f4f5">contributions</text>',
        f'<text x="148" y="21" font-family="{MONO}" font-size="12.5" fill="#71717a">gh contrib --animate</text>',
        f'<text x="980" y="21" font-family="{MONO}" font-size="12" fill="#71717a" text-anchor="end">'
        f'<tspan fill="#fca5a5">{total}</tspan> total  ·  '
        f'<tspan fill="#fca5a5">{active_wks}</tspan> active wks  ·  '
        f'peak <tspan fill="#ef4444">{max_wk}/wk</tspan></text>',
        f'<g clip-path="url(#cclip)"><rect x="0" y="34" width="{W}" height="{H-34}" fill="url(#cbg)"/>',
        f'<rect x="-120" y="34" width="120" height="{H-34}" fill="url(#scanBeam)">'
        f'<animate attributeName="x" values="-120;{W+120}" dur="4.8s" repeatCount="indefinite"/></rect></g>',
        f'<rect x="0.5" y="34.5" width="{W-1}" height="{H-35}" rx="11.5" fill="none" stroke="#2d1417"/>',
        f'<text x="34" y="56" font-family="{MONO}" font-size="10.5" fill="#71717a" letter-spacing="1.5">WEEKLY VELOCITY</text>',
        f'<line x1="34" y1="132" x2="966" y2="132" stroke="#261315"/>',
    ]

    x0, step_x = 56, 17.6
    # Weekly skyline bars rising from y=130
    for col, wsum in enumerate(weekly):
        bx = x0 + col * step_x
        bh = 4 if wsum == 0 else max(8, int(round(62 * (wsum / max_wk) ** 0.75)))
        by = 130 - bh
        delay = round(0.018 * col, 3)
        if wsum == 0:
            s.append(f'<rect x="{bx:.1f}" y="126" width="11" height="4" rx="1.5" fill="#181214"/>')
        else:
            s.append(
                f'<rect x="{bx:.1f}" y="{by}" width="11" height="{bh}" rx="2" fill="url(#barGrad)">'
                f'<animate attributeName="height" values="0;{bh}" keyTimes="0;1" begin="{delay}s" dur="0.7s" fill="freeze"/>'
                f'<animate attributeName="y" values="130;{by}" keyTimes="0;1" begin="{delay}s" dur="0.7s" fill="freeze"/>'
                "</rect>"
            )
            if wsum >= max_wk * 0.55:
                s.append(
                    f'<circle cx="{bx+5.5:.1f}" cy="{by-5}" r="2.2" fill="#ef4444">'
                    f'<animate attributeName="opacity" values="1;.25;1" dur="1.6s" begin="{delay}s" repeatCount="indefinite"/></circle>'
                )

    # Bottom daily wave matrix
    y0, step_y, sq = 152, 14.5, 11.5
    for row, lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        s.append(
            f'<text x="44" y="{y0 + row * step_y + 9}" font-family="{MONO}" font-size="10" fill="#71717a" text-anchor="end">{lbl}</text>'
        )

    mx_val = max([n for _, n in padded] + [1])
    shades = ["#141418", "#450a0a", "#7f1d1d", "#dc2626", "#ef4444"]
    comet_pts = []
    for i, (d_str, n) in enumerate(padded):
        if not d_str:
            continue
        col, row = divmod(i, 7)
        lvl = 0 if n == 0 else min(4, 1 + int(3 * n / mx_val))
        x = x0 + col * step_x
        y = y0 + row * step_y
        if n > 0 and row in (1, 3, 5) and col % 3 == 0:
            comet_pts.append((x + sq / 2, y + sq / 2))
        if lvl >= 3:
            dur = round(1.8 + (col % 5) * 0.35, 2)
            s.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{sq}" height="{sq}" rx="2.5" fill="{shades[lvl]}">'
                f'<animate attributeName="opacity" values="1;.55;1" dur="{dur}s" repeatCount="indefinite"/></rect>'
            )
        else:
            s.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{sq}" height="{sq}" rx="2.5" fill="{shades[lvl]}"/>'
            )

    # Glowing crimson comet gliding through active contribution cells
    if len(comet_pts) >= 4:
        path_d = "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in comet_pts)
        s.append(
            f'<path d="{path_d}" fill="none" stroke="#ef4444" stroke-opacity=".18" stroke-width="1.5" stroke-dasharray="4 4"/>'
            f'<circle r="4.5" fill="#fca5a5"><animateMotion path="{path_d}" dur="6.5s" repeatCount="indefinite"/></circle>'
            f'<circle r="9" fill="#ef4444" fill-opacity=".28"><animateMotion path="{path_d}" dur="6.5s" repeatCount="indefinite"/></circle>'
        )

    s.append("</svg>")
    return "\n".join(s)


def main():
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    own = [r for r in repos if not r["fork"]]
    days = calendar(get(f"https://github.com/users/{USER}/contributions", as_json=False))
    assert len(days) > 300, f"calendar parse failed: {len(days)} days"

    prs = get(f"https://api.github.com/search/issues?q=author:{USER}+type:pr").get("total_count", 0)
    issues = get(f"https://api.github.com/search/issues?q=author:{USER}+type:issue").get("total_count", 0)
    lang_totals = language_bytes(own)

    total_contribs = sum(n for _, n in days)
    _, best = streaks(days)

    os.makedirs(OUT_DIR, exist_ok=True)
    stats_path = os.path.join(OUT_DIR, "stats.svg")
    streak_path = os.path.join(OUT_DIR, "streak.svg")
    contrib_path = os.path.join(OUT_DIR, "contrib-anim.svg")
    with open(stats_path, "w") as f:
        f.write(render_stats(total_contribs, prs, issues, len(own), best, lang_totals))
    with open(streak_path, "w") as f:
        f.write(render_streak(days))
    with open(contrib_path, "w") as f:
        f.write(render_contrib_anim(days))

    print(
        f"wrote {stats_path}, {streak_path} & {contrib_path}: "
        f"{total_contribs} contribs, {prs} PRs, {issues} issues, {len(own)} repos, best={best}d"
    )


if __name__ == "__main__":
    assert streaks([("a", 1), ("b", 1), ("c", 0), ("d", 2), ("e", 0)]) == (1, 2)
    assert streaks([("a", 1), ("b", 3)]) == (2, 2)
    main()
