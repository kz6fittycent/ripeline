#!/usr/bin/env python3
"""Draws RipeLine's icon, store banner and social preview as SVG, then PNG.

Run from the repo root: python3 assets/make_art.py   (needs rsvg-convert and the Ubuntu font)
"""
import math
import subprocess

DEFS = """<defs>
<radialGradient id="rind" cx=".36" cy=".28" r=".85"><stop offset="0" stop-color="#5dbb58"/><stop offset="1" stop-color="#1c6b38"/></radialGradient>
<radialGradient id="flesh" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#ff6b74"/><stop offset="1" stop-color="#e6304d"/></radialGradient>
<linearGradient id="disc" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fdf6ee"/><stop offset=".5" stop-color="#d9d4de"/><stop offset="1" stop-color="#f6eef3"/></linearGradient>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a1f3d"/><stop offset="1" stop-color="#1b1226"/></linearGradient>
</defs>"""
CX = CY = 256


def wedge(a, width, r0, r1, color, opacity):
    p = [(r, math.radians(t)) for r, t in ((r0, a), (r1, a), (r1, a + width), (r0, a + width))]
    x = ["%.1f %.1f" % (CX + r * math.cos(t), CY + r * math.sin(t)) for r, t in p]
    return ('<path d="M%s L%s A%d %d 0 0 1 %s L%s A%d %d 0 0 0 %s Z" fill="%s" opacity="%s"/>'
            % (x[0], x[1], r1, r1, x[2], x[3], r0, r0, x[0], color, opacity))


def circle(r, fill, extra=""):
    return '<circle cx="%d" cy="%d" r="%d" fill="%s"%s/>' % (CX, CY, r, fill, extra)


def icon(small=False):
    """A ripe watermelon, cut open, with a disc at its heart.
    small: no seeds or stripes and a bigger disc, for 48 pixels and below."""
    disc = 158 if small else 138
    hub = 60 if small else 55
    s = [circle(240, "url(#rind)")]
    if not small:
        s += ['<path d="M256 16 L272 17 L264 46 L249 46 Z" fill="#0f4d28" opacity=".55" transform="rotate(%d 256 256)"/>'
              % a for a in range(0, 360, 30)]
    s += [circle(206 if small else 212, "#eaf7d2"), circle(190 if small else 198, "url(#flesh)")]
    if not small:
        s += ['<path d="M256 74 C267 88 268 104 256 107 C244 104 245 88 256 74 Z" fill="#3a1520" transform="rotate(%d 256 256)"/>'
              % a for a in range(18, 360, 36)]
    s.append(circle(disc, "url(#disc)"))
    # The rainbow sheen of a disc, mirrored on both sides like real light on one.
    for i, c in enumerate(("#ff8a3d", "#ffd34d", "#7ccf5b", "#4db6e2", "#a779e0")):
        for side in (0, 180):
            s.append(wedge(-68 + i * 13 + side, 13, hub, disc, c, .8 if small else .62))
    s += [circle(hub, "#fff8ef", ' stroke="#cfc6d2" stroke-width="6"'), circle(30 if small else 26, "#3a1f3d")]
    return "\n".join(s)


def svg(w, h, body, view=None):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%s">\n%s\n%s\n</svg>\n'
            % (w, h, view or "0 0 %d %d" % (w, h), DEFS, body))


def text(x, y, size, words, color, weight=400):
    return ('<text x="%d" y="%d" font-family="Ubuntu" font-weight="%d" font-size="%d" fill="%s">%s</text>'
            % (x, y, weight, size, color, words))


def banner(w, h, icon_size, title, tag):
    y = (h - icon_size) // 2
    x = int(w * .07)
    tx = x + icon_size + int(w * .045)
    rings = "".join('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="#ff5c6c" stroke-width="2" opacity="%.2f"/>'
                    % (w * .97, h * .5, r, .30 - i * .035) for i, r in enumerate(range(int(h * .2), int(h * .95), int(h * .1))))
    return svg(w, h, '<rect width="%d" height="%d" fill="url(#bg)"/>%s'
               '<svg x="%d" y="%d" width="%d" height="%d" viewBox="0 0 512 512">%s</svg>%s%s'
               % (w, h, rings, x, y, icon_size, icon_size, icon(),
                  text(tx, h // 2 + title // 6, title, "RipeLine", "#fff8ef", 700),
                  text(tx + 6, h // 2 + title // 6 + int(tag * 1.7), tag, "Put in a disc. Watch the movie.", "#a5e07f")))


def write(path, data, *sizes):
    with open(path + ".svg", "w") as f:
        f.write(data)
    for name, width in sizes:
        subprocess.run(["rsvg-convert", "-w", str(width), "-o", name, path + ".svg"], check=True)


write("assets/icon/ripeline", svg(512, 512, icon()),
      *(("assets/icon/ripeline-%d.png" % n, n) for n in (512, 256, 128, 64)))
write("assets/icon/ripeline-small", svg(512, 512, icon(small=True)),
      *(("assets/icon/ripeline-%d.png" % n, n) for n in (48, 32, 16)))
write("store/banner", banner(2160, 720, 520, 250, 78), ("store/banner.png", 2160))
write("store/social-preview", banner(1280, 640, 400, 150, 46), ("store/social-preview.png", 1280))
