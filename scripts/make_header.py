# Copyright (c) 2026 Pouya Shaeri. All rights reserved. See LICENSE.
"""Draws assets/header.svg: name, role pills, and a small skyline whose shadows follow a moving sun. Run once; commit the SVG."""
import math, random

W, H, GY = 900, 230, 196          # canvas, ground line
rnd = random.Random(11)
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="ui-sans-serif,system-ui,Segoe UI,Helvetica,Arial,sans-serif">',
     '<!-- Copyright (c) 2026 Pouya Shaeri. All rights reserved. -->',
     '<defs>'
     '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0a1020"/><stop offset=".6" stop-color="#14213d"/><stop offset="1" stop-color="#1d2f57"/></linearGradient>'
     '<linearGradient id="nm" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8ec9ff"><animate attributeName="stop-color" values="#8ec9ff;#ffb36b;#8ec9ff" dur="12s" repeatCount="indefinite"/></stop>'
     '<stop offset="1" stop-color="#c4a3ff"><animate attributeName="stop-color" values="#c4a3ff;#ff8fb8;#c4a3ff" dur="12s" repeatCount="indefinite"/></stop></linearGradient>'
     '<radialGradient id="sun"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".95"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></radialGradient>'
     '</defs>',
     f'<rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/>']
for _ in range(46):
    o.append(f'<circle cx="{rnd.uniform(8, W - 8):.0f}" cy="{rnd.uniform(6, 120):.0f}" r="{rnd.choice([.6, .8, 1.1])}" fill="#fff" opacity="{rnd.uniform(.12, .45):.2f}"/>')

# sun: one slow pass across the right half of the banner
K = 25
us = [i / (K - 1) for i in range(K)]
sx0, sx1 = 640, 870
sun_x = [sx0 + (sx1 - sx0) * u for u in us]
sun_y = [GY - 12 - (GY - 62) * math.sin(math.pi * u) for u in us]
dur = "26s"
vx, vy = ";".join(f"{v:.1f}" for v in sun_x), ";".join(f"{v:.1f}" for v in sun_y)
o.append(f'<circle r="46" fill="url(#sun)"><animate attributeName="cx" values="{vx}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="cy" values="{vy}" dur="{dur}" repeatCount="indefinite"/></circle>')
o.append(f'<circle r="11" fill="#ffd166"><animate attributeName="cx" values="{vx}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="cy" values="{vy}" dur="{dur}" repeatCount="indefinite"/></circle>')

# skyline (right side) + shadows that stretch away from the sun (side view, cast on the ground line)
_raw = [(520, 34, 62), (562, 28, 96), (598, 40, 74), (646, 30, 120), (684, 36, 84), (728, 26, 58), (762, 42, 104), (812, 30, 70)]
sc = lambda x: 640 + (x - 520) * 0.72
blds = [(round(sc(bx)), round(bw * .72), bh) for bx, bw, bh in _raw]
sh = []
for bx, bw, bh in blds:
    xs, ws = [], []
    for u in us:
        el = math.radians(10 + 62 * math.sin(math.pi * u))
        L = min(150.0, bh / math.tan(el))
        if u < .5:      # sun on the left: shadow falls to the right
            xs.append(bx + bw); ws.append(L)
        else:           # sun on the right: shadow falls to the left
            xs.append(bx - L); ws.append(L)
    sh.append(f'<rect y="{GY}" height="7" rx="2" fill="#050912" opacity=".75"><animate attributeName="x" values="{";".join(f"{v:.1f}" for v in xs)}" dur="{dur}" repeatCount="indefinite"/>'
              f'<animate attributeName="width" values="{";".join(f"{v:.1f}" for v in ws)}" dur="{dur}" repeatCount="indefinite"/></rect>')
o.append(f'<rect x="0" y="{GY}" width="{W}" height="{H - GY}" fill="#0a0f1c"/>')
o.extend(sh)
for bx, bw, bh in blds:
    o.append(f'<rect x="{bx}" y="{GY - bh}" width="{bw}" height="{bh}" fill="#22345d"/>')
    o.append(f'<rect x="{bx + bw * .55}" y="{GY - bh}" width="{bw * .45}" height="{bh}" fill="#1a294b"/>')
    for wy in range(int(GY - bh + 8), GY - 8, 13):
        for wx in (bx + 6, bx + bw / 2 - 2):
            if rnd.random() < .6:
                o.append(f'<rect x="{wx:.0f}" y="{wy}" width="4" height="6" rx="1" fill="#ffd98a" opacity="{rnd.uniform(.35, .85):.2f}"/>')
for tx, th in [(sc(x_), t_) for x_, t_ in [(496, 18), (590, 12), (712, 15), (806, 12), (846, 20)]]:   # a few trees (shade!)
    o.append(f'<rect x="{tx - 1.5}" y="{GY - th}" width="3" height="{th}" fill="#5b3a20"/><circle cx="{tx}" cy="{GY - th - 6}" r="{th * .5 + 4:.0f}" fill="#2f9e44"/>')

# name + roles
o.append('<text x="44" y="92" fill="url(#nm)" font-size="54" font-weight="800" letter-spacing="-1">Pouya Shaeri</text>')
x = 44
for label, col in [("Machine Learning Specialist", "#58a6ff"), ("Data Scientist", "#3fb950"), ("Software Developer", "#ff9f6e")]:
    w = 34 + 7.9 * len(label)
    o.append(f'<rect x="{x}" y="116" width="{w:.0f}" height="30" rx="15" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".7"/>')
    o.append(f'<circle cx="{x + 16}" cy="131" r="4" fill="{col}"/>')
    o.append(f'<text x="{x + 28}" y="136" fill="#e6edf3" font-size="14" font-weight="600">{label}</text>')
    x += w + 10
    if x > 470:
        x = 44          # (not reached with the current labels; keeps pills off the skyline)
o.append('<text x="44" y="178" fill="#8b949e" font-size="14">Teaching machines to find shade.</text>')
o.append("</svg>")
open("assets/header.svg", "w", encoding="utf-8").write("\n".join(o))
print("assets/header.svg written")
