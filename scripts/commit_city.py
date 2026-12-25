"""
Copyright (c) 2026 Pouya Shaeri. All rights reserved. See LICENSE; no reuse without permission.

Commit City -- turns your last 12 months of GitHub contributions (the profile counter) into an animated isometric city.

  * pure data: only commits authored by USER on GitHub are counted (no bots, no categories)
  * one cell per day (rows Mon..Sun, columns = weeks), like the contribution calendar
  * 1-2 commits = tree, 3-5 = shade structure, 6+ = building
  * a sun crosses the sky using the REAL solar position for Phoenix today
  * objects cast shadows; the ground is an *illustrative* MRT map (sunlit = hot, shaded = cool)
    -- a toy model, not the validated VisionMRT physics.

Output: assets/commit-city.svg   (pure SVG + SMIL, renders inside a GitHub README)

Usage:
    python scripts/commit_city.py                 # real data via GitHub API (GH_TOKEN / GITHUB_TOKEN)
    python scripts/commit_city.py --demo          # fake data, no network
    python scripts/commit_city.py --demo --frame 12 --out preview.svg   # static single frame
"""
import argparse
import json
import math
import os
import random
import sys
from xml.sax.saxutils import escape
from datetime import datetime, timedelta, timezone

USER = "pouyashaeri"
WEEKS = 53   # a rolling year, like the profile counter
DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]   # same row order as the GitHub contribution graph
LAT = 33.4342  # Phoenix Sky Harbor, same station as weather.py
FRAMES = 25
LOOP_SECONDS = 22
TREE_MAX, SHADE_MAX = 2, 5   # 1-2 commits = tree, 3-5 = shade structure, 6+ = building


def kind_of(n):
    return "tree" if n <= TREE_MAX else "shade" if n <= SHADE_MAX else "building"


# ───────────────────────────── data ──────────────────────────────
def week_start(today):
    return year_start(today)


def year_start(today):
    """Sunday on/before today-364d: the first day of GitHub's own 'last year' contribution window."""
    d = (today - timedelta(days=364)).replace(hour=0, minute=0, second=0, microsecond=0)
    return d - timedelta(days=(d.weekday() + 1) % 7)


def fetch_counts(today):
    """counts[weekday][week] = contributions that day, EXACTLY what the profile counter shows.

    Daily numbers come from GitHub's own contribution calendar for the last 365 days (the "N contributions
    in the last year" figure, incl. private ones when the profile shows them). Commit messages for the
    hover tooltips are best-effort: public repos only, discovered through the same contribution data.
    """
    import requests

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    if not token:
        raise RuntimeError("no GH_TOKEN / GITHUB_TOKEN: the GraphQL contribution calendar needs one")
    headers = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}"}
    start, first = week_start(today), year_start(today)
    end = today.replace(hour=0, minute=0, second=0, microsecond=0)

    def gql(query, variables):
        r = requests.post("https://api.github.com/graphql", headers=headers, json={"query": query, "variables": variables}, timeout=60)
        r.raise_for_status()
        j = r.json()
        if j.get("errors"):
            raise RuntimeError(j["errors"][0]["message"])
        return j["data"]["user"]["contributionsCollection"]

    iso = lambda d: d.strftime("%Y-%m-%dT00:00:00Z")
    cal = gql("query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t){contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}",
              {"l": USER, "f": iso(first), "t": iso(end + timedelta(days=1))})["contributionCalendar"]
    counts = [[0] * WEEKS for _ in DAYS]
    for wk in cal["weeks"]:
        for day in wk["contributionDays"]:
            d = datetime.strptime(day["date"], "%Y-%m-%d")
            if not first <= d <= end:
                continue
            w = (d - start).days // 7
            if 0 <= w < WEEKS:
                counts[(d.weekday() + 1) % 7][w] += day["contributionCount"]
    print(f"commit_city: calendar total {cal['totalContributions']} (profile counter), mapped {sum(map(sum, counts))}", file=sys.stderr)

    # ---- tooltips: commit messages from public repos (best effort) ----
    msgs, repos = {}, set()
    q = "query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t){commitContributionsByRepository(maxRepositories:100){repository{nameWithOwner isPrivate}}}}}"
    try:
        lo = first
        while lo <= end:
            hi = min(lo + timedelta(weeks=13), end + timedelta(days=1))
            for e in gql(q, {"l": USER, "f": iso(lo), "t": iso(hi)})["commitContributionsByRepository"]:
                if not e["repository"]["isPrivate"]:
                    repos.add(e["repository"]["nameWithOwner"])
            lo = hi
        seen = set()
        for full in sorted(repos):
            page = 1
            while True:
                r = requests.get(f"https://api.github.com/repos/{full}/commits", headers=headers, timeout=30,
                                 params={"author": USER, "since": iso(first), "per_page": 100, "page": page})
                if r.status_code != 200 or not r.json():
                    break
                for c in r.json():
                    if c["sha"] in seen:
                        continue
                    seen.add(c["sha"])
                    when = datetime.strptime(c["commit"]["author"]["date"], "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=7)
                    w = (when - start).days // 7
                    if 0 <= w < WEEKS:
                        lst = msgs.setdefault(f"{(when.weekday() + 1) % 7},{w}", [])
                        if len(lst) < 5:
                            lst.append(f"{full.split('/')[1]}: " + c["commit"]["message"].splitlines()[0][:80])
                if len(r.json()) < 100:
                    break
                page += 1
    except Exception as e:  # tooltips are optional
        print(f"commit_city: could not load commit messages ({e})", file=sys.stderr)
    return counts, msgs


def demo_counts():
    rnd = random.Random(7)
    counts = [[0] * WEEKS for _ in DAYS]
    for d in range(7):
        for w in range(WEEKS):
            if rnd.random() < (0.35 if d >= 5 else 0.7):
                counts[d][w] = int(max(0, rnd.gauss(3.2, 3.5)) * (0.6 + w / WEEKS))
    return counts, {}


# ───────────────────────────── sun ───────────────────────────────
def sun_position(day_of_year, hour):
    """Return (elevation_deg, azimuth_deg clockwise from north) in local solar time."""
    phi = math.radians(LAT)
    dec = math.radians(23.44) * math.sin(2 * math.pi * (284 + day_of_year) / 365)
    ha = math.radians(15 * (hour - 12))
    sin_el = math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.cos(ha)
    el = math.asin(max(-1, min(1, sin_el)))
    cos_az = (math.sin(dec) - sin_el * math.sin(phi)) / (math.cos(el) * math.cos(phi) + 1e-9)
    az = math.degrees(math.acos(max(-1, min(1, cos_az))))
    if ha > 0:
        az = 360 - az
    return math.degrees(el), az


def day_frames(day_of_year):
    phi = math.radians(LAT)
    dec = math.radians(23.44) * math.sin(2 * math.pi * (284 + day_of_year) / 365)
    h0 = math.degrees(math.acos(max(-1, min(1, -math.tan(phi) * math.tan(dec))))) / 15
    t0, t1 = 12 - h0 + 0.5, 12 + h0 - 0.5
    return [t0 + (t1 - t0) * i / (FRAMES - 1) for i in range(FRAMES)]


def mrt_sun(el):   # illustrative only
    return 22 + 50 * math.sin(math.radians(max(el, 0))) ** 0.7


def mrt_shade(el):
    return 22 + 9 * math.sin(math.radians(max(el, 0)))


RAMP = [(15, (30, 58, 138)), (32, (14, 116, 144)), (48, (202, 138, 4)), (62, (234, 88, 12)), (76, (220, 38, 38))]


def ramp(t, dim=0.55):
    t = max(RAMP[0][0], min(RAMP[-1][0], t))
    for (t0, c0), (t1, c1) in zip(RAMP, RAMP[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            rgb = [c0[i] + (c1[i] - c0[i]) * f for i in range(3)]
            break
    bg = (13, 17, 23)
    rgb = [bg[i] + (rgb[i] - bg[i]) * dim for i in range(3)]
    return "#%02x%02x%02x" % tuple(int(v) for v in rgb)


def shade_hex(hex_color, k):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)))


# ───────────────────────────── geometry ──────────────────────────
A = 22.0          # iso scale (px per world unit)
ZS = 0.95         # vertical scale
MAX_H = 3.4
LEAF, SHADE_C, BLDG = "#3fb950", "#39c5cf", "#79b8ff"


def project(x, y, z=0.0):
    return ((x - y) * A, (x + y) * A * 0.5 - z * A * ZS)


def hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def make_objects(counts):
    """One object per (weekday row, week) with commits. 'parts' are boxes that cast shadows."""
    mx = max(6, max(max(r) for r in counts))
    objs = []
    for r, row in enumerate(counts):
        for w, n in enumerate(row):
            if n <= 0:
                continue
            k = kind_of(n)
            cx, cy = w + 0.5, r + 0.5
            o = {"kind": k, "n": n, "w": w, "r": r, "cx": cx, "cy": cy, "parts": []}
            if k == "tree":
                rad = 0.24 + 0.07 * (n - 1)
                th = 0.42 + 0.05 * n
                o.update(rad=rad, th=th)
                o["parts"] = [(cx - .04, cx + .04, cy - .04, cy + .04, 0, th),
                              (cx - rad, cx + rad, cy - rad, cy + rad, th, th + 1.6 * rad)]
            elif k == "shade":
                sz = 0.6 + 0.09 * (n - 3)
                hs = 0.8 + 0.12 * (n - 3)
                o.update(sz=sz, hs=hs)
                o["parts"] = [(cx - sz / 2, cx + sz / 2, cy - sz / 2, cy + sz / 2, hs - .03, hs + .03)]
            else:
                h = 1.2 + (MAX_H - 1.2) * math.sqrt((n - 5) / max(1, mx - 5))
                wd = 0.36
                o.update(h=h, wd=wd)
                o["parts"] = [(cx - wd, cx + wd, cy - wd, cy + wd, 0, h)]
            objs.append(o)
    return objs


def render(counts, today, only_frame=None):
    objs = make_objects(counts)
    total = sum(sum(r) for r in counts)
    nk = {k: sum(1 for o in objs if o["kind"] == k) for k in ("tree", "shade", "building")}
    doy = today.timetuple().tm_yday
    hours = day_frames(doy)

    cols, rows = WEEKS, len(DAYS)
    corners = [project(x, y) for x in (0, cols) for y in (0, rows)]
    minx, maxx = min(p[0] for p in corners), max(p[0] for p in corners)
    miny = min(p[1] for p in corners) - MAX_H * A * ZS
    W, H = 920, 700
    ox = (W - (maxx - minx)) / 2 - minx
    oy = 175 - miny

    def P(x, y, z=0.0):
        px, py = project(x, y, z)
        return f"{px + ox:.1f},{py + oy:.1f}"

    def poly(pts_xyz):
        return " ".join(P(*p) for p in pts_xyz)

    out = []
    add = out.append
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">')
    add('<!-- Copyright (c) 2026 Pouya Shaeri. All rights reserved. Do not copy or reuse without permission. -->')
    add('<title>Commit City: my commits as trees, shade structures and buildings, with sun and shadows</title>')
    add('<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b1730"/>'
        '<stop offset="1" stop-color="#1b2a4a"/></linearGradient>'
        '<radialGradient id="glow"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".9"/>'
        '<stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="bar" x1="0" x2="1" y1="0" y2="0">'
        + "".join(f'<stop offset="{(t - 15) / 61:.2f}" stop-color="{ramp(t, 1.0)}"/>' for t, _ in RAMP)
        + '</linearGradient></defs>')
    add(f'<rect width="{W}" height="{H}" rx="14" fill="url(#sky)"/>')
    rnd = random.Random(3)
    for _ in range(40):
        add(f'<circle cx="{rnd.uniform(10, W - 10):.0f}" cy="{rnd.uniform(8, 120):.0f}" r="{rnd.choice([.6, .8, 1.1])}" fill="#fff" opacity="{rnd.uniform(.15, .5):.2f}"/>')
    add('<text x="28" y="40" fill="#e6edf3" font-size="20" font-weight="700">Commit City</text>')
    add(f'<text x="28" y="62" fill="#8b949e" font-size="12">{total} commits · last {WEEKS} weeks · '
        f'{nk["tree"]} trees · {nk["shade"]} shade structures · {nk["building"]} buildings</text>')

    arc_cx, arc_rx, arc_y0, arc_ry = W / 2, 330, 140, 62
    add(f'<path d="M {arc_cx - arc_rx} {arc_y0} Q {arc_cx} {arc_y0 - 2 * arc_ry} {arc_cx + arc_rx} {arc_y0}" '
        f'fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-dasharray="3 5"/>')
    sx = [arc_cx - arc_rx + 2 * arc_rx * i / (FRAMES - 1) for i in range(FRAMES)]
    sy = [arc_y0 - 4 * arc_ry * (i / (FRAMES - 1)) * (1 - i / (FRAMES - 1)) for i in range(FRAMES)]
    if only_frame is None:
        vx, vy = ";".join(f"{v:.1f}" for v in sx), ";".join(f"{v:.1f}" for v in sy)
        anim = lambda r, fill: (f'<circle r="{r}" fill="{fill}"><animate attributeName="cx" values="{vx}" dur="{LOOP_SECONDS}s" repeatCount="indefinite"/>'
                                f'<animate attributeName="cy" values="{vy}" dur="{LOOP_SECONDS}s" repeatCount="indefinite"/></circle>')
        add(anim(26, "url(#glow)") + anim(8, "#ffd166"))
    else:
        add(f'<circle cx="{sx[only_frame]:.1f}" cy="{sy[only_frame]:.1f}" r="26" fill="url(#glow)"/>'
            f'<circle cx="{sx[only_frame]:.1f}" cy="{sy[only_frame]:.1f}" r="8" fill="#ffd166"/>')

    ground = poly([(0, 0, 0), (cols, 0, 0), (cols, rows, 0), (0, rows, 0)])
    frame_ids = range(FRAMES) if only_frame is None else [only_frame]
    for i in frame_ids:
        hour = hours[i]
        el, az = sun_position(doy, hour)
        el_c = max(el, 12.0)
        toward = (math.sin(math.radians(az)), -math.cos(math.radians(az)))   # (east, south) unit vector to the sun
        t_sun, t_shade = mrt_sun(el), mrt_shade(el)
        add(f'<g id="f{i}"' + ('' if only_frame is not None else ' opacity="0"') + '>')
        add(f'<polygon points="{ground}" fill="{ramp(t_sun)}"/>')
        shadows = []
        for o in objs:
            for (x0, x1, y0, y1, z0, z1) in o["parts"]:
                base = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                pts = []
                for z in (z0, z1):
                    L = z / math.tan(math.radians(el_c))
                    pts += [(x - toward[0] * L, y - toward[1] * L) for x, y in base]
                shadows.append(poly([(x, y, 0) for x, y in hull(pts)]))
        add(f'<g fill="{ramp(t_shade, 0.8)}" opacity=".92">' + "".join(f'<polygon points="{sh}"/>' for sh in shadows) + '</g>')
        hh, mm = int(hour), int((hour % 1) * 60)
        add(f'<text x="{W - 28}" y="40" text-anchor="end" fill="#e6edf3" font-size="18" font-weight="700">{hh:02d}:{mm:02d}</text>')
        add(f'<text x="{W - 28}" y="60" text-anchor="end" fill="#8b949e" font-size="12">sun {el:.0f}° · '
            f'<tspan fill="{ramp(t_sun, 1.0)}">sunlit ≈ {t_sun:.0f}°C</tspan> · '
            f'<tspan fill="{ramp(t_shade, 1.3)}">shade ≈ {t_shade:.0f}°C</tspan></text>')
        if only_frame is None:
            kt = f"0;{i / FRAMES:.4f};{(i + 1) / FRAMES:.4f};1"
            vals = "0;1;0;0" if i < FRAMES - 1 else "0;1;1;1"
            if i == 0:
                kt, vals = f"0;{1 / FRAMES:.4f};1", "1;0;0"
            add(f'<animate attributeName="opacity" dur="{LOOP_SECONDS}s" repeatCount="indefinite" '
                f'calcMode="discrete" keyTimes="{kt}" values="{vals}"/>')
        add('</g>')

    for x in range(cols + 1):
        a, b = P(x, 0).split(","), P(x, rows).split(",")
        add(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#fff" stroke-opacity=".05"/>')
    for y in range(rows + 1):
        a, b = P(0, y).split(","), P(cols, y).split(",")
        add(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#fff" stroke-opacity=".05"/>')

    def box(x0, x1, y0, y1, z0, z1, col):
        return (f'<polygon points="{poly([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)])}" fill="{shade_hex(col, .72)}"/>'
                f'<polygon points="{poly([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)])}" fill="{shade_hex(col, .5)}"/>'
                f'<polygon points="{poly([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])}" fill="{col}"/>')

    def disc(x, y, z, rad, col):
        px, py = P(x, y, z).split(",")
        return f'<ellipse cx="{px}" cy="{py}" rx="{rad * A * 1.05:.1f}" ry="{rad * A * 0.95:.1f}" fill="{col}"/>'

    for o in sorted(objs, key=lambda o: (o["cx"] + o["cy"], o["cx"])):
        cx, cy = o["cx"], o["cy"]
        tip = f'<title>{DAYS[o["r"]]} · week {o["w"] + 1}/{WEEKS} · {o["n"]} commit{"s" if o["n"] > 1 else ""} ({o["kind"]})</title>'
        if o["kind"] == "tree":
            rad, th = o["rad"], o["th"]
            g = box(cx - .04, cx + .04, cy - .04, cy + .04, 0, th, "#8b5e34")
            g += disc(cx, cy, th + rad * .8, rad, shade_hex(LEAF, .7)) + disc(cx - rad * .25, cy - rad * .25, th + rad * 1.0, rad * .78, LEAF)
        elif o["kind"] == "shade":
            sz, hs = o["sz"], o["hs"]
            h2 = sz / 2 - .04
            g = "".join(f'<line x1="{P(cx + dx * h2, cy + dy * h2, 0).split(",")[0]}" y1="{P(cx + dx * h2, cy + dy * h2, 0).split(",")[1]}" '
                        f'x2="{P(cx + dx * h2, cy + dy * h2, hs).split(",")[0]}" y2="{P(cx + dx * h2, cy + dy * h2, hs).split(",")[1]}" stroke="#aab4c0" stroke-width="1.6"/>'
                        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
            g += box(cx - sz / 2, cx + sz / 2, cy - sz / 2, cy + sz / 2, hs - .03, hs + .03, SHADE_C)
        else:
            h, wd = o["h"], o["wd"]
            g = box(cx - wd, cx + wd, cy - wd, cy + wd, 0, h, BLDG)
            for k in range(1, int(h * 2.4)):                       # lit window rows on the two visible faces
                z = k / 2.4
                if z < h - .1:
                    g += (f'<line x1="{P(cx - wd * .7, cy + wd, z).split(",")[0]}" y1="{P(cx - wd * .7, cy + wd, z).split(",")[1]}" '
                          f'x2="{P(cx + wd * .7, cy + wd, z).split(",")[0]}" y2="{P(cx + wd * .7, cy + wd, z).split(",")[1]}" stroke="#ffe29a" stroke-opacity=".55" stroke-width="1.4"/>')
        add(f'<g>{tip}{g}</g>')

    lx, ly = 28, H - 70
    add(f'<text x="{lx}" y="{ly + 2}" fill="#8b949e" font-size="11">each cell = one day (rows Mon→Sun, columns = weeks)</text>')
    items = [("1–2 commits: tree", LEAF), ("3–5: shade structure", SHADE_C), ("6+: building", BLDG)]
    for i, (name, col) in enumerate(items):
        x = lx + i * 200
        add(f'<rect x="{x}" y="{ly + 14}" width="11" height="11" rx="2" fill="{col}"/>'
            f'<text x="{x + 17}" y="{ly + 24}" fill="#c9d1d9" font-size="11">{name}</text>')
    by = H - 28
    add(f'<text x="{lx}" y="{by + 9}" fill="#8b949e" font-size="11">illustrative MRT map</text>')
    add(f'<rect x="{lx + 150}" y="{by}" width="160" height="9" rx="4" fill="url(#bar)"/>')
    add(f'<text x="{lx + 150}" y="{by + 22}" fill="#8b949e" font-size="9">15°C</text>'
        f'<text x="{lx + 310}" y="{by + 22}" text-anchor="end" fill="#8b949e" font-size="9">76°C</text>')
    add(f'<text x="{W - 28}" y="{by + 9}" text-anchor="end" fill="#6e7681" font-size="10">'
        f'sun: Phoenix, {today.strftime("%b %d")} · toy model, not the validated VisionMRT physics</text>')
    add('</svg>')
    return "\n".join(out)


def render_snake(counts, today, compact=False):
    """Isometric contribution calendar (green bars, like GitHub) with a snake that eats the low-contribution days.

    Pure SVG + SMIL, so it plays inside a README. Cells with contributions in the lower half of all active days
    are eaten (lowest first); the tall bars stay.
    """
    A_, cols, rows = (6.9 if compact else 14.0), WEEKS, len(DAYS)
    BG, FG, MUTED, TILE_GAP = ("#ffffff", "#0969da", "#57606a", "#ffffff") if compact else ("#0d1117", "#e6edf3", "#8b949e", "#0d1117")
    vals = sorted(n for r in counts for n in r if n > 0)
    q = lambda f: vals[min(len(vals) - 1, int(f * len(vals)))] if vals else 1
    q1, q2, q3 = q(.25), q(.5), q(.75)
    level = lambda n: 0 if n <= 0 else 1 if n <= q1 else 2 if n <= q2 else 3 if n <= q3 else 4
    GREENS = ({0: "#ebedf0", 1: "#9be9a8", 2: "#40c463", 3: "#30a14e", 4: "#216e39"} if compact
              else {0: "#1b2230", 1: "#0e4429", 2: "#006d32", 3: "#26a641", 4: "#39d353"})
    mx = max(1, max(max(r) for r in counts))
    hgt = lambda n: 0.0 if n <= 0 else 0.14 + 2.6 * math.sqrt(n / mx)

    def pr(x, y, z=0.0):
        return ((x - y) * A_, (x + y) * A_ * 0.5 - z * A_)

    xs = [pr(x, y)[0] for x in (0, cols) for y in (0, rows)]
    W, H = (480, 292) if compact else (920, 625)
    ox = (W - (max(xs) - min(xs))) / 2 - min(xs)
    oy = (46 + 2.8 * A_) if compact else (100 + 2.8 * A_)
    P = lambda x, y, z=0.0: f"{pr(x, y, z)[0] + ox:.1f},{pr(x, y, z)[1] + oy:.1f}"
    poly = lambda pts: " ".join(P(*p) for p in pts)

    # ---- Snake-game movement: one grid cell per tick, horizontal or vertical only ----
    # Stage 1 eats the quietest days, stage 2 the next level. Taller bars are WALLS: the snake never crosses them,
    # it finds the shortest grid route around them (BFS) to the next edible day.
    from collections import deque
    N = 10                                   # snake length in cells
    RATE = 18.9                              # ticks (cell moves) per second
    x_lo, x_hi, y_lo, y_hi = -(N + 4), cols + N + 4, -1, rows     # one free lane above and below the calendar
    lv_at = lambda c: level(counts[c[1]][c[0]]) if 0 <= c[0] < cols and 0 <= c[1] < rows else 0

    def bfs(src, wall_above):
        dist, parent, dq = {src: 0}, {}, deque([src])
        while dq:
            c = dq.popleft()
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + d[0], c[1] + d[1])
                if n in dist or not (x_lo <= n[0] <= x_hi and y_lo <= n[1] <= y_hi) or lv_at(n) > wall_above:
                    continue
                dist[n] = dist[c] + 1; parent[n] = c; dq.append(n)
        return dist, parent

    def route(parent, src, dst):
        seg, c = [], dst
        while c != src:
            seg.append(c); c = parent[c]
        return seg[::-1]

    cur = (x_lo, rows // 2)
    cellpath, first_visit = [cur], {}
    for stage in (1, 2):
        targets = {(w, r) for r in range(rows) for w in range(cols) if level(counts[r][w]) == stage}
        while targets:
            dist, parent = bfs(cur, stage)
            reach = [t for t in targets if t in dist]
            if not reach:
                break                         # fully walled in by taller bars: leave it
            t = min(reach, key=lambda c: (dist[c], c[0], c[1]))
            seg = route(parent, cur, t)
            for j, c in enumerate(seg):
                if c in targets:
                    targets.discard(c); first_visit[c] = len(cellpath) + j
            cellpath += seg
            cur = t
        stage_end = {**locals().get('stage_end', {}), stage: len(cellpath)}
    dist, parent = bfs(cur, 2)
    cellpath += route(parent, cur, (x_hi, rows // 2)) if (x_hi, rows // 2) in dist else []
    M = len(cellpath) - 1
    render_snake.debug = dict(cellpath=cellpath, stage_end=stage_end, lv_at=lv_at, first_visit=first_visit)
    ticks = M + N + 8                        # snake phase; then the eaten days grow back left to right, then the loop restarts
    REG = 38
    total = ticks + REG + 8
    dur = total / RATE
    eat_at = {c: first_visit[c] / total for c in first_visit}
    order = sorted(first_visit, key=lambda c: (c[0], c[1]))
    back_at = {c: (ticks + 2 + REG * k / max(1, len(order) - 1)) / total for k, c in enumerate(order)}
    gone_at = (M + N + 1) / total
    base = pr(0, 0)
    keytimes = ";".join(f"{t / total:.5f}" for t in range(total))

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="ui-sans-serif,system-ui,Segoe UI,Helvetica,Arial,sans-serif">',
         '<!-- Copyright (c) 2026 Pouya Shaeri. All rights reserved. -->',
         f'<rect width="{W}" height="{H}" rx="{0 if compact else 14}" fill="{BG}"/>']
    if compact:
        o.append(f'<text x="12" y="22" fill="{FG}" font-size="14">Contributions calendar</text>')
        o.append(f'<text x="12" y="38" fill="{MUTED}" font-size="10.5">{sum(map(sum, counts))} in the last year · the snake eats the quiet days first</text>')
    else:
        o.append(f'<text x="28" y="42" fill="{FG}" font-size="20" font-weight="700">Contributions</text>')
        o.append(f'<text x="28" y="66" fill="{MUTED}" font-size="13">{sum(map(sum, counts))} in the last year · the snake eats the quiet days first</text>')
    o.append("".join(f'<polygon points="{poly([(w, r, 0), (w + 1, r, 0), (w + 1, r + 1, 0), (w, r + 1, 0)])}" fill="{GREENS[0]}" stroke="{TILE_GAP}" stroke-width=".6"/>'
                      for r in range(rows) for w in range(cols)))
    cells = sorted(((w, r) for r in range(rows) for w in range(cols) if counts[r][w] > 0), key=lambda c: (c[0] + c[1], c[0]))
    for w, r in cells:
        n, h, col = counts[r][w], hgt(counts[r][w]), GREENS[level(counts[r][w])]
        x0, x1, y0, y1, pad = w + .08, w + .92, r + .08, r + .92, 0
        g = (f'<polygon points="{poly([(x0, y1, 0), (x1, y1, 0), (x1, y1, h), (x0, y1, h)])}" fill="{shade_hex(col, .7)}"/>'
             f'<polygon points="{poly([(x1, y0, 0), (x1, y1, 0), (x1, y1, h), (x1, y0, h)])}" fill="{shade_hex(col, .5)}"/>'
             f'<polygon points="{poly([(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)])}" fill="{col}"/>')
        t = eat_at.get((w, r))
        anim = ""
        if t is not None:
            b, e, f = back_at[(w, r)], .00001, .5 / total
            anim = (f'<animate attributeName="opacity" dur="{dur:.2f}s" repeatCount="indefinite" '
                    f'keyTimes="0;{t:.5f};{t + e:.5f};{b:.5f};{b + f:.5f};1" values="1;1;0;0;1;1"/>')
        o.append(f'<g><title>{DAYS[r]} · {n} contribution{"s" if n != 1 else ""}</title>{g}{anim}</g>')
    # the snake: N whole-cell segments, each jumping from cell to cell, one tick at a time
    def seg_shape(col, top):
        x0, x1, y0, y1, hh = .14, .86, .14, .86, .42
        return (f'<polygon points="{poly([(x0, y1, 0), (x1, y1, 0), (x1, y1, hh), (x0, y1, hh)])}" fill="{shade_hex(col, .7)}"/>'
                f'<polygon points="{poly([(x1, y0, 0), (x1, y1, 0), (x1, y1, hh), (x1, y0, hh)])}" fill="{shade_hex(col, .5)}"/>'
                f'<polygon points="{poly([(x0, y0, hh), (x1, y0, hh), (x1, y1, hh), (x0, y1, hh)])}" fill="{col}"/>' + top)
    palette = ["#ff5db1", "#f04fb6", "#dc49bd", "#c545c5", "#ac41cc", "#9640d0", "#8540d2", "#7a3fd3", "#6f3dd0", "#663bcc"]
    for i in range(N):
        eye = ""
        if i == 0:
            ex = [(P(.30, .30, .42).split(",")), (P(.62, .30, .42).split(","))]
            eye = "".join(f'<circle cx="{e[0]}" cy="{e[1]}" r="2.2" fill="#fff"/><circle cx="{e[0]}" cy="{e[1]}" r="1" fill="#111"/>' for e in ex)
        vals = []
        for t in range(total):
            cx, cy = cellpath[max(0, min(M, t - i))]
            px, py = pr(cx, cy)
            vals.append(f"{px - base[0]:.1f},{py - base[1]:.1f}")
        o.append(f'<g>{seg_shape(palette[i], eye)}<animate attributeName="opacity" dur="{dur:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="0;{gone_at:.5f};1" values="1;0;0"/><animateTransform attributeName="transform" type="translate" calcMode="discrete" '
                 f'dur="{dur:.2f}s" repeatCount="indefinite" keyTimes="{keytimes}" values="{";".join(vals)}"/></g>')
    # legend
    lx, ly = (12, H - 14) if compact else (28, H - 30)
    fs = 9 if compact else 11
    sq = 9 if compact else 12
    step = 12 if compact else 16
    o.append(f'<text x="{lx}" y="{ly + 4}" fill="{MUTED}" font-size="{fs}">fewer</text>')
    off = 30 if compact else 38
    for i in range(5):
        o.append(f'<rect x="{lx + off + i * step}" y="{ly - sq / 2 - 1}" width="{sq}" height="{sq}" rx="2" fill="{GREENS[i]}"/>')
    o.append(f'<text x="{lx + off + 5 * step + 4}" y="{ly + 4}" fill="{MUTED}" font-size="{fs}">more · bar height = contributions that day</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--frame", type=int, default=None, help="render one static frame (preview)")
    ap.add_argument("--out", default="assets/commit-city.svg")
    ap.add_argument("--snake", default=None, help="write the isometric contribution calendar with the snake")
    ap.add_argument("--snake-small", default=None, help="write the compact white-background version for the metrics card")
    ap.add_argument("--json", default=None, help="also write the data for the interactive 3D page")
    args = ap.parse_args()

    today = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=7)  # Phoenix = UTC-7, no DST
    if args.demo:
        counts, msgs = demo_counts()
    else:
        try:
            counts, msgs = fetch_counts(today)
        except Exception as e:  # keep the previous SVG if GitHub is unreachable
            print(f"commit_city: could not fetch commits ({e}); leaving existing SVG untouched", file=sys.stderr)
            return 0
    if args.snake:
        os.makedirs(os.path.dirname(os.path.abspath(args.snake)), exist_ok=True)
        with open(args.snake, "w", encoding="utf-8") as f:
            f.write(render_snake(counts, today))
    if args.snake_small:
        os.makedirs(os.path.dirname(os.path.abspath(args.snake_small)), exist_ok=True)
        with open(args.snake_small, "w", encoding="utf-8") as f:
            f.write(render_snake(counts, today, compact=True))
    if args.json:
        start = week_start(today)
        data = {
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "user": USER, "weeks": WEEKS, "lat": LAT, "lon": -112.0116,
            "weekStarts": [(start + timedelta(weeks=i)).strftime("%Y-%m-%d") for i in range(WEEKS)],
            "days": DAYS, "treeMax": TREE_MAX, "shadeMax": SHADE_MAX,
            "counts": counts, "messages": msgs, "demo": bool(args.demo),
        }
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(data, f, separators=(",", ":"))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    svg = render(counts, today, args.frame)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {args.out} ({len(svg) // 1024} KB, {sum(map(sum, counts))} commits)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
