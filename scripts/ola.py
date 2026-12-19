"""Genera assets/ola.svg: La Gran Ola de Hokusai tramada en braille.

Cada carácter braille es una rejilla de 2x4 puntos, así que la imagen se
tramará con Floyd-Steinberg a puntos y se empaqueta en texto. La espuma
queda iluminada y el cielo se va a negro.

    pip install pillow
    python3 scripts/ola.py
"""

from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "source" / "great-wave.jpg"
OUT = ROOT / "assets" / "ola.svg"

# --- composición ----------------------------------------------------------
W, H = 860, 520
INK, PAPER, DIM, EDGE = "#e8e2d4", "#0a0a0b", "#8a857b", "#2a2a2c"
SEAL = "#c8372d"
FONT, CW, LH = 9, 5.0, 8.0         # celda braille
COLS, ROWS = 134, 48               # 268 x 192 puntos
ART_X, ART_Y = 118, 34
ART_W, ART_H = COLS * CW, ROWS * LH

# --- imagen a puntos ------------------------------------------------------
img = Image.open(SRC).convert("RGB")
w, h = img.size
crop = img.crop((0, int(h * 0.02), w, int(h * 0.98)))
dots_w, dots_h = COLS * 2, ROWS * 4
small = crop.resize((dots_w, dots_h), Image.LANCZOS).filter(
    ImageFilter.UnsharpMask(radius=1.2, percent=120, threshold=2))


def tone(rgb):
    """Espuma blanca = 1, azul = tono medio, cielo y barcas (cálidos) = 0."""
    r, g, b = (v / 255 for v in rgb)
    light = (r + g + b) / 3
    warm = r - b                       # el cielo beige es cálido, la espuma no
    foam = clamp((light - 0.62) / 0.28) * clamp(1 - max(0.0, warm - 0.01) / 0.06)
    blue = clamp((b - r) / 0.28) * clamp((light - 0.12) / 0.3) * 0.34
    return clamp(foam + blue)


def clamp(v):
    return max(0.0, min(1.0, v))


vals = [[tone(small.getpixel((x, y))) for x in range(dots_w)] for y in range(dots_h)]

# Floyd-Steinberg
dots = [[False] * dots_w for _ in range(dots_h)]
for y in range(dots_h):
    for x in range(dots_w):
        old = vals[y][x]
        on = old > 0.5
        dots[y][x] = on
        err = old - (1.0 if on else 0.0)
        for dx, dy, k in ((1, 0, 7), (-1, 1, 3), (0, 1, 5), (1, 1, 1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < dots_w and ny < dots_h:
                vals[ny][nx] += err * k / 16

# bits braille: columna izquierda 1,2,3,7 / derecha 4,5,6,8
BITS = ((0, 0, 0x01), (0, 1, 0x02), (0, 2, 0x04), (1, 0, 0x08),
        (1, 1, 0x10), (1, 2, 0x20), (0, 3, 0x40), (1, 3, 0x80))
rows = []
for cy in range(ROWS):
    line = []
    for cx in range(COLS):
        code = 0
        for dx, dy, bit in BITS:
            if dots[cy * 4 + dy][cx * 2 + dx]:
                code |= bit
        line.append(chr(0x2800 + code))
    rows.append("".join(line))

# --- SVG ------------------------------------------------------------------
art = []
for i, line in enumerate(rows):
    y = ART_Y + (i + 1) * LH - 1.5
    art.append(f'<text x="{ART_X}" y="{y:.1f}" textLength="{ART_W:.0f}" '
               f'lengthAdjust="spacingAndGlyphs">{line}</text>')

# esquinas tipo visor alrededor de la imagen
fx0, fy0 = ART_X - 14, ART_Y - 12
fx1, fy1 = ART_X + ART_W + 14, ART_Y + ART_H + 12
k = 14
corners = (f"M{fx0} {fy0 + k}V{fy0}H{fx0 + k} M{fx1 - k} {fy0}H{fx1}V{fy0 + k} "
           f"M{fx0} {fy1 - k}V{fy1}H{fx0 + k} M{fx1 - k} {fy1}H{fx1}V{fy1 - k}")

# nombre en vertical: オーウェン (la ー se escribe vertical)
name = ["オ", "丨", "ウ", "ェ", "ン"]
vx, vy = 52, 70
vertical = [f'<text x="{vx}" y="{vy + i * 34}" class="jp">{ch}</text>' for i, ch in enumerate(name)]
vertical.append(f'<text x="{vx + 6}" y="{vy + 5 * 34 - 2}" class="jps">・</text>')
for i, ch in enumerate("メデジン"):
    vertical.append(f'<text x="{vx + 6}" y="{vy + 5 * 34 + 20 + i * 18}" class="jps">{ch}</text>')

cap_y = fy1 + 30
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="La Gran Ola de Kanagawa de Hokusai, tramada en puntos braille, junto al nombre オーウェン (Oween) escrito en vertical. Oween Unda, software engineer en Medellín.">
<title>Oween Unda</title>
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono","Segoe UI Symbol",monospace;fill:{INK}}}
.art text{{font-size:{FONT}px}}
.jp{{font-family:"Hiragino Mincho ProN","Yu Mincho","Noto Serif CJK JP","Noto Sans CJK JP","MS Mincho",serif;font-size:28px;text-anchor:middle}}
.jps{{font-family:"Hiragino Sans","Yu Gothic","Noto Sans CJK JP","MS Gothic",sans-serif;font-size:13px;fill:{DIM};text-anchor:middle}}
.cap{{font-size:12px;fill:{DIM}}}.me{{font-size:12px}}
.mark{{fill:{DIM};font-size:12px}}
.curtain{{animation:r 2.4s steps({ROWS},end) both}}
@keyframes r{{from{{transform:translateY(0)}}to{{transform:translateY({ART_H:.0f}px)}}}}
.scan{{animation:s 7s linear infinite}}
@keyframes s{{0%{{transform:translateY(0)}}100%{{transform:translateY({ART_H + 24:.0f}px)}}}}
.blink{{animation:b 1.1s steps(2,start) infinite}}
@keyframes b{{to{{visibility:hidden}}}}
@media (prefers-reduced-motion:reduce){{.curtain,.scan,.blink{{animation:none}}.curtain{{display:none}}}}
</style>
<rect width="{W}" height="{H}" rx="12" fill="{PAPER}"/>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{EDGE}"/>

<line x1="{vx}" y1="22" x2="{vx}" y2="{vy - 30}" stroke="{INK}" stroke-width="1.5"/>
{chr(10).join(vertical)}
<text x="{vx - 4}" y="{H - 44}" class="mark">+</text>

<path d="{corners}" fill="none" stroke="{DIM}" stroke-width="1"/>
<text x="{fx1 + 10}" y="{fy0 + 70}" class="mark">+</text>
<text x="{fx1 + 10}" y="{fy1 - 60}" class="mark">+</text>

<clipPath id="art"><rect x="{ART_X}" y="{ART_Y}" width="{ART_W:.0f}" height="{ART_H:.0f}"/></clipPath>
<g clip-path="url(#art)">
<g class="art">
{chr(10).join(art)}
</g>
<rect class="curtain" x="{ART_X}" y="{ART_Y}" width="{ART_W:.0f}" height="{ART_H:.0f}" fill="{PAPER}"/>
<rect class="scan" x="{ART_X}" y="{ART_Y - 24}" width="{ART_W:.0f}" height="24" fill="url(#glow)"/>
</g>
<linearGradient id="glow" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{INK}" stop-opacity="0"/>
<stop offset="1" stop-color="{INK}" stop-opacity="0.10"/>
</linearGradient>

<rect x="{fx1 - 30}" y="{fy1 - 30}" width="24" height="24" rx="2" fill="{SEAL}"/>
<text x="{fx1 - 18}" y="{fy1 - 12}" class="jp" style="font-size:16px;fill:{PAPER}">波</text>

<text x="{ART_X}" y="{cap_y}" class="cap">{escape("The Great Wave off Kanagawa, Katsushika Hokusai · c. 1831 · public domain")}</text>
<text x="{ART_X}" y="{cap_y + 22}" class="me">oween unda <tspan class="cap">·  software engineer  ·  medellín, colombia</tspan> <tspan class="blink">▍</tspan></text>
</svg>
'''

OUT.write_text(svg, encoding="utf-8")
print(f"{OUT}  {len(svg.encode()) / 1024:.0f} KB")
