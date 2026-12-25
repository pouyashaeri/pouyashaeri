"""
Copyright (c) 2026 Pouya Shaeri. All rights reserved. See LICENSE; no reuse without permission.

Commit City -- turns your last 26 weeks of commits into an animated isometric city.

  * one building per (project type, week); height = number of commits
  * colour = project type (VisionMRT / PINN-MRT / Urban climate / 3D reconstruction / Software)
  * a sun crosses the sky using the REAL solar position for Phoenix today
  * buildings cast shadows; the ground is coloured as an *illustrative* MRT map
    (sunlit = hot, shaded = cool) -- a toy model, not the validated VisionMRT physics.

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
WEEKS = 26
LAT = 33.4342  # Phoenix Sky Harbor, same station as weather.py
FRAMES = 25
LOOP_SECONDS = 22

# Order matters: the first category whose keywords match wins.
CATEGORIES = [
    ("PINN-MRT", "#b37feb", ["pinn", "physics-informed", "physics_informed", "physics informed"]),
    ("VisionMRT", "#ff7a45", ["visionmrt", "vision-mrt", "mrt", "360", "panorama", "segment", "depth", "skyview", "sky view"]),
    ("Urban climate", "#36cfc9", ["urban", "climate", "solweig", "shade", "thermal", "utci", "weather", "heat", "ucm"]),
    ("3D reconstruction", "#ffd666", ["reconstruct", "3d", "nerf", "gaussian", "mesh", "point cloud", "pointcloud", "colmap", "lidar", "slam"]),
    ("Software & ML", "#69b1ff", []),  # default bucket
]
DEFAULT_CAT = len(CATEGORIES) - 1


# ───────────────────────────── data ──────────────────────────────
def classify(text):
    t = text.lower()
    for i, (_, _, kws) in enumerate(CATEGORIES):
        if any(k in t for k in kws):
            return i
    return DEFAULT_CAT


def week_index(dt, today):
    """0 = oldest week shown, WEEKS-1 = current week (weeks start on Monday)."""
    monday = (today - timedelta(days=today.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    start = monday - timedelta(weeks=WEEKS - 1)
    idx = (dt - start).days // 7
    return idx if 0 <= idx < WEEKS else None


def fetch_counts(today):
    import requests

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    include_private = os.environ.get("INCLUDE_PRIVATE", "").lower() in ("1", "true", "yes")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    since = (today - timedelta(weeks=WEEKS + 1)).strftime("%Y-%m-%dT00:00:00Z")

    def paged(url, params):
        page = 1
        while True:
            r = requests.get(url, headers=headers, params={**params, "per_page": 100, "page": page}, timeout=30)
            if r.status_code in (404, 409):  # missing / empty repo
                return
            r.raise_for_status()
            items = r.json()
            if not items:
                return
            yield from items
            if len(items) < 100:
                return
            page += 1

    counts = [[0] * WEEKS for _ in CATEGORIES]
    msgs = {}
    repos = list(paged(f"https://api.github.com/users/{USER}/repos", {"type": "owner"}))
    if include_private and token:
        repos += [r for r in paged("https://api.github.com/user/repos", {"affiliation": "owner"}) if r["private"]]
    for repo in repos:
        if repo["private"] and not include_private:
            continue
        if repo["name"].lower() in (USER, f"{USER}.github.io") or repo.get("fork"):
            pass  # profile repo (bot commits are excluded by the author filter) still counts
        repo_text = " ".join([repo["name"], repo.get("description") or "", " ".join(repo.get("topics") or [])])
        repo_cat = classify(repo_text)
        for c in paged(f"https://api.github.com/repos/{repo['full_name']}/commits",
                       {"author": USER, "since": since}):
            msg = c["commit"]["message"]
            if "[skip ci]" in msg or "Skip GitHub Action" in msg:
                continue  # bot noise
            when = datetime.strptime(c["commit"]["author"]["date"], "%Y-%m-%dT%H:%M:%SZ")
            w = week_index(when, today)
            if w is None:
                continue
            cat = repo_cat if repo_cat != DEFAULT_CAT else classify(msg)
            counts[cat][w] += 1
            lst = msgs.setdefault(f"{cat},{w}", [])
            if len(lst) < 5:
                lst.append(msg.splitlines()[0][:90])
    return counts, msgs


def demo_counts():
    rnd = random.Random(7)
    counts = [[0] * WEEKS for _ in CATEGORIES]
    for ci in range(len(CATEGORIES)):
        level = rnd.uniform(0.3, 1.0)
        for w in range(WEEKS):
            if rnd.random() < 0.72:
                counts[ci][w] = int(max(0, rnd.gauss(8, 7)) * level * (0.5 + w / WEEKS))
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
FOOT = 0.62       # building footprint inside a 1x1 cell
MAX_H = 3.4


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


def build_city(counts):
    mx = max(1, max(max(r) for r in counts))
    blds = []
    for ci, row in enumerate(counts):
        for w, n in enumerate(row):
            if n <= 0:
                continue
            h = 0.28 + (MAX_H - 0.28) * math.sqrt(n / mx)
            blds.append({"cat": ci, "week": w, "n": n, "h": h, "x0": w + (1 - FOOT) / 2, "y0": ci + (1 - FOOT) / 2})
    return blds


def render(counts, today, only_frame=None):
    blds = build_city(counts)
    total = sum(sum(r) for r in counts)
    doy = today.timetuple().tm_yday
    hours = day_frames(doy)

    # canvas layout -----------------------------------------------------------
    cols, rows = WEEKS, len(CATEGORIES)
    corners = [project(x, y) for x in (0, cols) for y in (0, rows)]
    minx = min(p[0] for p in corners)
    maxx = max(p[0] for p in corners)
    miny = min(p[1] for p in corners) - MAX_H * A * ZS
    maxy = max(p[1] for p in corners)
    W, H = 920, 670
    ox = (W - (maxx - minx)) / 2 - minx
    oy = 170 - miny  # leave room for the sky at the top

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
    add('<title>Commit City: my last 26 weeks of commits as an isometric city with sun and shadows</title>')
    add('<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b1730"/>'
        '<stop offset="1" stop-color="#1b2a4a"/></linearGradient>'
        '<radialGradient id="glow"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".9"/>'
        '<stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="bar" x1="0" x2="1" y1="0" y2="0">'
        + "".join(f'<stop offset="{(t - 15) / 61:.2f}" stop-color="{ramp(t, 1.0)}"/>' for t, _ in RAMP)
        + '</linearGradient></defs>')
    add(f'<rect width="{W}" height="{H}" rx="14" fill="url(#sky)"/>')
    # a few static stars
    rnd = random.Random(3)
    for _ in range(40):
        add(f'<circle cx="{rnd.uniform(10, W - 10):.0f}" cy="{rnd.uniform(8, 120):.0f}" r="{rnd.choice([.6, .8, 1.1])}" fill="#fff" opacity="{rnd.uniform(.15, .5):.2f}"/>')

    # title
    add('<text x="28" y="40" fill="#e6edf3" font-size="20" font-weight="700">Commit City</text>')
    add(f'<text x="28" y="62" fill="#8b949e" font-size="12">{total} commits · last {WEEKS} weeks · '
        f'sun &amp; shadows: Phoenix, {today.strftime("%b %d")}</text>')

    # sun arc + moving sun
    arc_cx, arc_rx, arc_y0, arc_ry = W / 2, 330, 140, 62
    add(f'<path d="M {arc_cx - arc_rx} {arc_y0} Q {arc_cx} {arc_y0 - 2 * arc_ry} {arc_cx + arc_rx} {arc_y0}" '
        f'fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-dasharray="3 5"/>')
    sx, sy = [], []
    for i, h in enumerate(hours):
        el, az = sun_position(doy, h)
        f = i / (FRAMES - 1)
        sx.append(arc_cx - arc_rx + 2 * arc_rx * f)
        sy.append(arc_y0 - 2 * (1 - (2 * f - 1) ** 2) * arc_ry / 2 * (1 if True else 0) * 1.0 + 0)
    # quadratic bezier y at parameter f is arc_y0 - 2*arc_ry*2*f*(1-f)/... keep it matching the dashed arc:
    sy = [arc_y0 - 4 * arc_ry * (i / (FRAMES - 1)) * (1 - i / (FRAMES - 1)) for i in range(FRAMES)]
    if only_frame is None:
        vx = ";".join(f"{v:.1f}" for v in sx)
        vy = ";".join(f"{v:.1f}" for v in sy)
        add(f'<g><circle r="26" fill="url(#glow)"><animate attributeName="cx" values="{vx}" dur="{LOOP_SECONDS}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{vy}" dur="{LOOP_SECONDS}s" repeatCount="indefinite"/></circle>'
            f'<circle r="8" fill="#ffd166"><animate attributeName="cx" values="{vx}" dur="{LOOP_SECONDS}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{vy}" dur="{LOOP_SECONDS}s" repeatCount="indefinite"/></circle></g>')
    else:
        add(f'<circle cx="{sx[only_frame]:.1f}" cy="{sy[only_frame]:.1f}" r="26" fill="url(#glow)"/>'
            f'<circle cx="{sx[only_frame]:.1f}" cy="{sy[only_frame]:.1f}" r="8" fill="#ffd166"/>')

    # frames: ground + shadows + readout --------------------------------------
    ground = poly([(0, 0, 0), (cols, 0, 0), (cols, rows, 0), (0, rows, 0)])
    frame_ids = range(FRAMES) if only_frame is None else [only_frame]
    for i in frame_ids:
        hour = hours[i]
        el, az = sun_position(doy, hour)
        el_c = max(el, 12.0)  # cap shadow length near sunrise/sunset
        toward = (math.sin(math.radians(az)), -math.cos(math.radians(az)))  # (east, south) unit vector to the sun
        t_sun, t_shade = mrt_sun(el), mrt_shade(el)
        add(f'<g id="f{i}"' + ('' if only_frame is not None else ' opacity="0"') + '>')
        add(f'<polygon points="{ground}" fill="{ramp(t_sun)}"/>')
        shadows = []
        for b in blds:
            x0, y0, x1, y1 = b["x0"], b["y0"], b["x0"] + FOOT, b["y0"] + FOOT
            L = b["h"] / math.tan(math.radians(el_c))
            dx, dy = -toward[0] * L, -toward[1] * L
            base = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            pts = hull(base + [(x + dx, y + dy) for x, y in base])
            shadows.append(poly([(x, y, 0) for x, y in pts]))
        add(f'<g fill="{ramp(t_shade, 0.8)}" opacity=".92">' + "".join(f'<polygon points="{s}"/>' for s in shadows) + '</g>')
        hh, mm = int(hour), int((hour % 1) * 60)
        add(f'<text x="{W - 28}" y="40" text-anchor="end" fill="#e6edf3" font-size="18" font-weight="700">{hh:02d}:{mm:02d}</text>')
        add(f'<text x="{W - 28}" y="60" text-anchor="end" fill="#8b949e" font-size="12">sun {el:.0f}° · '
            f'<tspan fill="{ramp(t_sun, 1.0)}">sunlit ≈ {t_sun:.0f}°C</tspan> · '
            f'<tspan fill="{ramp(t_shade, 1.3)}">shade ≈ {t_shade:.0f}°C</tspan></text>')
        if only_frame is None:
            begin = LOOP_SECONDS * i / FRAMES
            # opacity 1 only inside this frame's slot of the loop
            kt = f"0;{i / FRAMES:.4f};{(i + 1) / FRAMES:.4f};1"
            vals = "0;1;0;0" if i < FRAMES - 1 else "0;1;1;1"
            if i == 0:
                kt, vals = f"0;{1 / FRAMES:.4f};1", "1;0;0"
            add(f'<animate attributeName="opacity" dur="{LOOP_SECONDS}s" repeatCount="indefinite" '
                f'calcMode="discrete" keyTimes="{kt}" values="{vals}"/>')
        add('</g>')

    # sky-view-factor overlay (static): cells hugged by tall neighbours are darker
    height = {}
    for b in blds:
        height[(b["week"], b["cat"])] = b["h"]
    for cy in range(rows):
        for cx in range(cols):
            s = sum(height.get((cx + dx, cy + dy), 0) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            op = min(0.38, s * 0.035)
            if op > 0.02:
                add(f'<polygon points="{poly([(cx, cy, 0), (cx + 1, cy, 0), (cx + 1, cy + 1, 0), (cx, cy + 1, 0)])}" fill="#000" opacity="{op:.2f}"/>')
    # faint grid
    for x in range(cols + 1):
        add(f'<line x1="{P(x, 0).split(",")[0]}" y1="{P(x, 0).split(",")[1]}" x2="{P(x, rows).split(",")[0]}" y2="{P(x, rows).split(",")[1]}" stroke="#fff" stroke-opacity=".05"/>')
    for y in range(rows + 1):
        add(f'<line x1="{P(0, y).split(",")[0]}" y1="{P(0, y).split(",")[1]}" x2="{P(cols, y).split(",")[0]}" y2="{P(cols, y).split(",")[1]}" stroke="#fff" stroke-opacity=".05"/>')

    # buildings, back to front -------------------------------------------------
    for b in sorted(blds, key=lambda b: (b["x0"] + b["y0"], b["x0"])):
        x0, y0, x1, y1, h = b["x0"], b["y0"], b["x0"] + FOOT, b["y0"] + FOOT, b["h"]
        col = CATEGORIES[b["cat"]][1]
        add(f'<g><title>{escape(CATEGORIES[b["cat"]][0])} · week {b["week"] + 1}/{WEEKS} · {b["n"]} commits</title>'
            f'<polygon points="{poly([(x0, y1, 0), (x1, y1, 0), (x1, y1, h), (x0, y1, h)])}" fill="{shade_hex(col, .72)}"/>'
            f'<polygon points="{poly([(x1, y0, 0), (x1, y1, 0), (x1, y1, h), (x1, y0, h)])}" fill="{shade_hex(col, .5)}"/>'
            f'<polygon points="{poly([(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)])}" fill="{col}"/></g>')

    # legend + MRT bar ---------------------------------------------------------
    lx, ly = 28, H - 56
    for i, (name, col, _) in enumerate(CATEGORIES):
        x = lx + i * 150
        add(f'<rect x="{x}" y="{ly}" width="11" height="11" rx="2" fill="{col}"/>'
            f'<text x="{x + 17}" y="{ly + 10}" fill="#c9d1d9" font-size="11">{escape(name)}</text>')
    by = H - 28
    add(f'<text x="{lx}" y="{by + 9}" fill="#8b949e" font-size="11">illustrative MRT map</text>')
    add(f'<rect x="{lx + 150}" y="{by}" width="160" height="9" rx="4" fill="url(#bar)"/>')
    add(f'<text x="{lx + 150}" y="{by + 22}" fill="#8b949e" font-size="9">15°C</text>'
        f'<text x="{lx + 310}" y="{by + 22}" text-anchor="end" fill="#8b949e" font-size="9">76°C</text>')
    add(f'<text x="{W - 28}" y="{by + 9}" text-anchor="end" fill="#6e7681" font-size="10">'
        f'height = commits per week · row = project type · toy model, not the validated VisionMRT physics</text>')
    add('</svg>')
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--frame", type=int, default=None, help="render one static frame (preview)")
    ap.add_argument("--out", default="assets/commit-city.svg")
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
    if args.json:
        monday = (today - timedelta(days=today.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        data = {
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "user": USER, "weeks": WEEKS, "lat": LAT, "lon": -112.0116,
            "weekStarts": [(monday - timedelta(weeks=WEEKS - 1 - i)).strftime("%Y-%m-%d") for i in range(WEEKS)],
            "categories": [{"name": n, "color": c} for n, c, _ in CATEGORIES],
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
