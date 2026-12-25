# Copyright (c) 2026 Pouya Shaeri. All rights reserved. See LICENSE.
"""Draws assets/expertise.svg: six dark tiles, one line-art diagram per area of expertise. Run once; commit the SVG."""
import math

W, H, TW, TH, GAP = 900, 360, 284, 160, 24
BG, PANEL, FG, MUT = "#0d1117", "#141b26", "#e6edf3", "#8b949e"
tiles = [
    ("Machine Learning & Deep Learning", "#58a6ff", "nn"),
    ("Data Mining & Big Data Processing", "#3fb950", "data"),
    ("Multimodal Data Fusion", "#ff9f6e", "fusion"),
    ("Physics-Informed Neural Networks", "#bc8cff", "pinn"),
    ("Full-Stack Software Development", "#39c5cf", "stack"),
    ("Scientific Computing & Modeling", "#f0b72f", "sci"),
]


def art(kind, c, x, y, w, h):
    """Diagram drawn inside the box (x, y, w, h)."""
    o = []
    cx, cy = x + w / 2, y + h / 2
    if kind == "nn":
        layers = [3, 4, 4, 2]
        xs = [x + w * (0.12 + 0.76 * i / (len(layers) - 1)) for i in range(len(layers))]
        pts = [[(xs[i], y + h * (j + 1) / (n + 1)) for j in range(n)] for i, n in enumerate(layers)]
        for a, b in zip(pts, pts[1:]):
            for p in a:
                for q in b:
                    o.append(f'<line x1="{p[0]:.0f}" y1="{p[1]:.0f}" x2="{q[0]:.0f}" y2="{q[1]:.0f}" stroke="{c}" stroke-opacity=".28"/>')
        for i, layer in enumerate(pts):
            for p in layer:
                o.append(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="6" fill="{PANEL}" stroke="{c}" stroke-width="2"/>')
    elif kind == "data":
        for i, (bw, a) in enumerate([(0.78, 1), (0.62, .8), (0.46, .6), (0.3, .45)]):
            yy = y + 8 + i * 17
            o.append(f'<rect x="{cx - w * bw / 2:.0f}" y="{yy:.0f}" width="{w * bw:.0f}" height="12" rx="6" fill="{c}" fill-opacity="{a}"/>')
        for i in range(3):
            yy = y + h - 50 + i * 12
            o.append(f'<ellipse cx="{cx:.0f}" cy="{yy:.0f}" rx="34" ry="8" fill="{PANEL}" stroke="{c}" stroke-width="2"/>')
        o.append(f'<path d="M{cx - 34:.0f} {y + h - 50:.0f} v24 M{cx + 34:.0f} {y + h - 50:.0f} v24" stroke="{c}" stroke-width="2"/>')
    elif kind == "fusion":
        srcs = [(x + 24, y + h * .2, "circle"), (x + 24, y + h * .5, "square"), (x + 24, y + h * .8, "tri")]
        tx, ty = x + w * .72, cy
        for sx, sy, s in srcs:
            o.append(f'<path d="M{sx + 14:.0f} {sy:.0f} C{sx + 70:.0f} {sy:.0f} {tx - 60:.0f} {ty:.0f} {tx - 14:.0f} {ty:.0f}" fill="none" stroke="{c}" stroke-opacity=".5" stroke-width="2"/>')
            if s == "circle":
                o.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="9" fill="none" stroke="{c}" stroke-width="2.5"/>')
            elif s == "square":
                o.append(f'<rect x="{sx - 9:.0f}" y="{sy - 9:.0f}" width="18" height="18" fill="none" stroke="{c}" stroke-width="2.5"/>')
            else:
                o.append(f'<polygon points="{sx:.0f},{sy - 10:.0f} {sx + 10:.0f},{sy + 8:.0f} {sx - 10:.0f},{sy + 8:.0f}" fill="none" stroke="{c}" stroke-width="2.5"/>')
        o.append(f'<circle cx="{tx:.0f}" cy="{ty:.0f}" r="15" fill="{c}"/><circle cx="{tx:.0f}" cy="{ty:.0f}" r="22" fill="none" stroke="{c}" stroke-opacity=".4"/>')
    elif kind == "pinn":
        pts = " ".join(f"{x + 10 + i * (w - 20) / 60:.1f},{cy + math.sin(i / 60 * 6.28 * 2) * h * .26 * math.exp(-i / 90):.1f}" for i in range(61))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round"/>')
        o.append(f'<line x1="{x + 10}" y1="{cy}" x2="{x + w - 10}" y2="{cy}" stroke="{MUT}" stroke-opacity=".4" stroke-dasharray="3 4"/>')
        o.append(f'<text x="{cx:.0f}" y="{y + h - 6}" text-anchor="middle" fill="{c}" font-size="13" font-style="italic">&#8706;u/&#8706;t + N[u] = 0</text>')
        for i in range(0, 61, 10):
            px = x + 10 + i * (w - 20) / 60
            py = cy + math.sin(i / 60 * 6.28 * 2) * h * .26 * math.exp(-i / 90)
            o.append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="4" fill="{PANEL}" stroke="{c}" stroke-width="2"/>')
    elif kind == "stack":
        for i, (lab, a) in enumerate([("UI", 1), ("API", .75), ("DB", .5)]):
            yy = y + 0 + i * 31
            o.append(f'<rect x="{cx - 70:.0f}" y="{yy:.0f}" width="140" height="24" rx="6" fill="{c}" fill-opacity="{a * .22:.2f}" stroke="{c}" stroke-opacity="{a}" stroke-width="2"/>')
            o.append(f'<text x="{cx:.0f}" y="{yy + 17:.0f}" text-anchor="middle" fill="{c}" font-size="13" font-weight="700">{lab}</text>')
        for i in range(2):
            yy = y + 24 + i * 31
            o.append(f'<path d="M{cx:.0f} {yy:.0f} v7" stroke="{c}" stroke-width="2"/>')
    else:  # sci: mesh with a heat blob
        n = 9
        for i in range(n):
            for j in range(5):
                px, py = x + 14 + i * (w - 28) / (n - 1), y + 8 + j * (h - 16) / 4
                d = math.hypot(px - (x + w * .62), py - (y + h * .45)) / (w * .32)
                a = max(0.0, 1 - d)
                o.append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{3 + 7 * a:.1f}" fill="{c}" fill-opacity="{.25 + .65 * a:.2f}"/>')
        o.append(f'<path d="M{x + 14} {y + h - 6} q{w * .3:.0f} -{h * .6:.0f} {w * .62:.0f} -{h * .2:.0f}" fill="none" stroke="{c}" stroke-opacity=".0"/>')
    return "".join(o)


out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="ui-sans-serif,system-ui,Segoe UI,Helvetica,Arial,sans-serif">',
       '<!-- Copyright (c) 2026 Pouya Shaeri. All rights reserved. -->',
       f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>']
for i, (title, c, kind) in enumerate(tiles):
    col, row = i % 3, i // 3
    x = 20 + col * (TW + GAP - 12 + 0)
    y = 20 + row * (TH + GAP - 12)
    x = 14 + col * (TW + 11)
    y = 14 + row * (TH + 11)
    out.append(f'<rect x="{x}" y="{y}" width="{TW}" height="{TH}" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".35"/>')
    out.append(f'<rect x="{x}" y="{y + 18}" width="4" height="22" rx="2" fill="{c}"/>')
    out.append(f'<text x="{x + 16}" y="{y + 34}" fill="{FG}" font-size="15" font-weight="700">{title.replace("&", "&amp;")}</text>')
    out.append(art(kind, c, x + 14, y + 52, TW - 28, TH - 64))
out.append("</svg>")
open("assets/expertise.svg", "w", encoding="utf-8").write("\n".join(out))
print("assets/expertise.svg written")
