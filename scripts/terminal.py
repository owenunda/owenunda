"""Genera assets/terminal.svg: una terminal que escribe `cat oween.ts` sola.

Edita SCRIPT abajo y vuelve a correr:  python3 scripts/terminal.py
"""

from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets" / "terminal.svg"

# misma paleta que assets/ola.svg
INK, PAPER, DIM, FAINT, EDGE, SEAL = "#e8e2d4", "#0a0a0b", "#8a857b", "#4a4740", "#2a2a2c", "#c8372d"
BAR = "#121214"
STR, NUM, KEY = "#d9c9a3", "#e0a96d", "#b8b2a6"

# Cada línea: ("cmd", texto) se escribe letra a letra;
# ("out", [(texto, color), ...]) aparece entera.
SCRIPT = [
    ("cmd", "cat oween.ts"),
    ("out", [("const ", SEAL), ("oween", INK), (" = {", DIM)]),
    ("out", [("  ubicacion", KEY), (": ", DIM), ('"Medellín, Colombia"', STR), (",", DIM)]),
    ("out", [("  rol", KEY), (": ", DIM), ('"Software Engineer"', STR), (",", DIM)]),
    ("out", [("  stack", KEY), (": [", DIM), ('"TypeScript"', STR), (", ", DIM), ('"Node"', STR), (", ", DIM),
             ('"NestJS"', STR), (", ", DIM), ('"React"', STR), (", ", DIM), ('"PostgreSQL"', STR), (", ", DIM),
             ('"Claude"', STR), ("],", DIM)]),
    ("out", [("  nube", KEY), (": [", DIM), ('"AWS"', STR), (", ", DIM), ('"Azure"', STR), (", ", DIM),
             ('"GCP"', STR), ("],", DIM)]),
    ("out", [("  sistema", KEY), (": ", DIM), ('"Arch Linux"', STR), (", ", DIM), ("// sí, tenía que decirlo", FAINT)]),
    ("out", [("  hobbies", KEY), (": [", DIM), ('"cine"', STR), (", ", DIM), ('"anime"', STR), (", ", DIM),
             ('"juegos"', STR), ("],", DIM)]),
    ("out", [("  combustible", KEY), (": ", DIM), ('"Monster"', STR), (",", DIM)]),
    ("out", [("  bugsArreglados", KEY), (": ", DIM), ("Infinity", NUM), (",", DIM)]),
    ("out", [("  bugsCreados", KEY), (": ", DIM), ("Infinity ", NUM), ("+ ", SEAL), ("1", NUM), (",", DIM)]),
    ("out", [("};", DIM)]),
    ("cmd", "node -p 'oween.bugsCreados > oween.bugsArreglados'"),
    ("out", [("false", NUM)]),
    ("out", [("# empate técnico. me sirve.", FAINT)]),
]

W = 860
FONT, CHAR, LH = 13, 7.8, 21
PAD_X, TOP = 28, 58
PROMPT = [("oween", INK), ("@", DIM), ("medellín", SEAL), (" ~ $ ", DIM)]
PROMPT_LEN = sum(len(t) for t, _ in PROMPT)
TYPE_MS, OUT_MS, PAUSE_MS = 45, 70, 450


def tspans(segments):
    return "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in segments)


parts, t = [], 500
y = TOP
for kind, body in SCRIPT:
    if kind == "cmd":
        # el prompt aparece, el comando se destapa letra a letra
        x_cmd = PAD_X + PROMPT_LEN * CHAR
        width = len(body) * CHAR + 2
        dur = len(body) * TYPE_MS
        parts.append(f'<g class="o" style="animation-delay:{t}ms">'
                     f'<text x="{PAD_X}" y="{y}">{tspans(PROMPT)}<tspan fill="{INK}">{escape(body)}</tspan></text>'
                     f'<rect class="k" x="{x_cmd:.1f}" y="{y - LH + 6}" width="{width:.1f}" height="{LH}" '
                     f'fill="{PAPER}" style="--w:{width:.1f}px;animation:k {dur}ms steps({len(body)},end) '
                     f'{t + 150}ms both"/></g>')
        t += 150 + dur + PAUSE_MS
    else:
        parts.append(f'<text class="o" x="{PAD_X}" y="{y}" style="animation-delay:{t}ms">{tspans(body)}</text>')
        t += OUT_MS
    y += LH

# prompt final con cursor
t += PAUSE_MS
parts.append(f'<g class="o" style="animation-delay:{t}ms"><text x="{PAD_X}" y="{y}">{tspans(PROMPT)}</text>'
             f'<rect class="c" x="{PAD_X + PROMPT_LEN * CHAR:.1f}" y="{y - 13}" width="8" height="16" fill="{INK}"/></g>')

H = y + 30
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Una terminal que muestra oween.ts: Oween, software engineer en Medellín, Colombia. Stack: TypeScript, Node, NestJS, React, PostgreSQL y Claude. Nube: AWS, Azure y GCP. Usa Arch Linux y funciona con Monster.">
<title>cat oween.ts</title>
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace;font-size:{FONT}px;white-space:pre}}
.o{{animation:a 1ms both}}
@keyframes a{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes k{{to{{transform:translateX(var(--w))}}}}
.c{{animation:b 1.1s steps(2,start) infinite}}
@keyframes b{{to{{visibility:hidden}}}}
@media (prefers-reduced-motion:reduce){{.o,.k{{animation:none!important}}.k{{display:none}}}}
</style>
<rect width="{W}" height="{H}" rx="12" fill="{PAPER}"/>
<path d="M12 0.5H{W - 12}A11.5 11.5 0 0 1 {W - 0.5} 12V34H0.5V12A11.5 11.5 0 0 1 12 0.5Z" fill="{BAR}"/>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{EDGE}"/>
<line x1="0" y1="34.5" x2="{W}" y2="34.5" stroke="{EDGE}"/>
<circle cx="22" cy="17" r="5" fill="{SEAL}"/><circle cx="40" cy="17" r="5" fill="{FAINT}"/><circle cx="58" cy="17" r="5" fill="{FAINT}"/>
<text x="{W / 2}" y="21" text-anchor="middle" fill="{DIM}" style="font-size:11px">oween@medellín: ~ — 端末</text>
{chr(10).join(parts)}
</svg>
'''

OUT.write_text(svg, encoding="utf-8")
print(f"{OUT}  {len(svg.encode()) / 1024:.0f} KB  ·  dura {t / 1000:.1f} s")
