# Copyright (c) 2026 Pouya Shaeri. All rights reserved. See LICENSE.
"""Draws assets/header.svg: starfield + name and roles set in a thin extra-condensed face,
converted to outlines (README SVGs cannot load fonts). Font: Saira Extra Condensed (SIL OFL)."""
import random, os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1000, 260

def text_path(font, text, size, track):
    gs, cmap, hmtx, upm = font.getGlyphSet(), font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm
    s, x, parts = size / upm, 0.0, []
    for ch in text:
        g = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        parts.append(pen.getCommands())
        x += hmtx[g][0] * s + track
    return " ".join(parts), x - track

def centered(font, text, size, track, y, fill, opacity=1):
    d, w = text_path(font, text, size, track)
    return f'<path transform="translate({(W - w) / 2:.1f},{y})" d="{d}" fill="{fill}" opacity="{opacity}"/>'

thin = TTFont(os.path.join(HERE, "fonts", "SairaExtraCondensed-Thin.ttf"))
light = TTFont(os.path.join(HERE, "fonts", "SairaExtraCondensed-Light.ttf"))
rnd = random.Random(7)
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Pouya Shaeri: Machine Learning Specialist | Data Scientist | Software Developer">',
     '<!-- Copyright (c) 2026 Pouya Shaeri. All rights reserved. -->',
     '<defs><radialGradient id="bg" cx=".5" cy=".5" r=".8"><stop offset="0" stop-color="#101a33"/><stop offset="1" stop-color="#05070f"/></radialGradient>'
     '<linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#9fc4ff" stop-opacity=".8"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>',
     f'<rect width="{W}" height="{H}" rx="14" fill="url(#bg)"/>']
for i in range(110):
    x, y = rnd.uniform(10, W - 10), rnd.uniform(8, H - 8)
    r = rnd.choice([.5, .7, .9, 1.2, 1.6])
    base = rnd.uniform(.25, .8)
    if i % 3 == 0:
        dur = rnd.uniform(3, 7)
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" opacity="{base:.2f}"><animate attributeName="opacity" values="{base:.2f};{base * .25:.2f};{base:.2f}" dur="{dur:.1f}s" begin="-{rnd.uniform(0, 6):.1f}s" repeatCount="indefinite"/></circle>')
    else:
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" opacity="{base:.2f}"/>')
o.append(centered(thin, "POUYA SHAERI", 118, 20, 138, "#f2f6ff"))
o.append(f'<rect x="250" y="160" width="500" height="1" fill="url(#ln)"/>')
o.append(centered(light, "MACHINE LEARNING SPECIALIST  |  DATA SCIENTIST  |  SOFTWARE DEVELOPER", 22, 5, 202, "#a9bddf"))
o.append('</svg>')
open(os.path.join(HERE, "..", "assets", "header.svg"), "w", encoding="utf-8").write("\n".join(o))
