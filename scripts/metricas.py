"""Genera assets/metricas.svg: tarjeta de métricas con el estilo de la ola.

Lee tus datos con la API GraphQL de GitHub y dibuja contribuciones, rachas,
estrellas y lenguajes. Solo usa la librería estándar.

    GITHUB_TOKEN=... python3 scripts/metricas.py [usuario]

En la Action, GITHUB_TOKEN ya existe. En local vale `GITHUB_TOKEN=$(gh auth token)`.
"""

import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "metricas.svg"
USER = (sys.argv[1] if len(sys.argv) > 1
        else os.environ.get("GITHUB_REPOSITORY_OWNER", "owenunda"))
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

# misma paleta que assets/ola.svg
INK, PAPER, DIM, FAINT, EDGE, SEAL = "#e8e2d4", "#0a0a0b", "#8a857b", "#3a3834", "#2a2a2c", "#c8372d"
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace'
JP_SERIF = '"Hiragino Mincho ProN","Yu Mincho","Noto Serif CJK JP","Noto Sans CJK JP","MS Mincho",serif'
JP_SANS = '"Hiragino Sans","Yu Gothic","Noto Sans CJK JP","MS Gothic",sans-serif'


# --- datos ----------------------------------------------------------------
def gql(query, **variables):
    if not TOKEN:
        sys.exit("falta GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                 "User-Agent": "readme-metricas"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        sys.exit(f"error de la API: {body['errors']}")
    return body["data"]


profile = gql("""
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}""", login=USER)["user"]

YEAR_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""

today = datetime.now(timezone.utc).date()
created = datetime.fromisoformat(profile["createdAt"].replace("Z", "+00:00")).date()

# todo el historial, en tramos de un año (el máximo que acepta la API)
days = {}
start = created
while start <= today:
    end = min(start + timedelta(days=364), today)
    col = gql(YEAR_QUERY, login=USER, **{"from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"})
    for week in col["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
        for d in week["contributionDays"]:
            days[date.fromisoformat(d["date"])] = d["contributionCount"]
    start = end + timedelta(days=1)

# último año, para el calendario y los totales del año
year_from = today - timedelta(days=364)
last = gql(YEAR_QUERY, login=USER, **{"from": f"{year_from}T00:00:00Z", "to": f"{today}T23:59:59Z"})
last = last["user"]["contributionsCollection"]

total = sum(days.values())
year_total = sum(n for d, n in days.items() if d >= year_from)


def streaks(series):
    longest = run = 0
    longest_end = None
    for d in sorted(series):
        run = run + 1 if series[d] > 0 else 0
        if run > longest:
            longest, longest_end = run, d
    # la racha actual no se rompe si hoy aún no hay contribuciones
    cur, d = 0, today if series.get(today, 0) > 0 else today - timedelta(days=1)
    while series.get(d, 0) > 0:
        cur += 1
        d -= timedelta(days=1)
    return cur, longest, longest_end


current, longest, longest_end = streaks(days)
best_day = max(days, key=days.get) if days else today
stars = sum(r["stargazerCount"] for r in profile["repositories"]["nodes"])

langs = {}
for repo in profile["repositories"]["nodes"]:
    for e in repo["languages"]["edges"]:
        langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
lang_total = sum(langs.values()) or 1
top_langs = sorted(langs.items(), key=lambda kv: -kv[1])[:5]


# --- SVG ------------------------------------------------------------------
W = 860
X0, X1 = 118, 804
parts = []


def text(x, y, s, size=12, fill=INK, family=MONO, anchor="start", weight=None, extra=""):
    w = f' font-weight="{weight}"' if weight else ""
    parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family=\'{family}\' font-size="{size}" '
                 f'fill="{fill}" text-anchor="{anchor}"{w}{extra}>{escape(str(s))}</text>')


def fmt(n):
    return f"{n:,}".replace(",", ".")


def dias(n):
    return f"{n} día" if n == 1 else f"{n} días"


# cabecera
y = 46
text(X0, y, f"{USER}  ·  github  ·  actualizado {today:%Y-%m-%d}", 11, DIM)

# cifras: 4 columnas x 2 filas
cells = [
    ("貢献", "contribuciones", fmt(total), f"desde {created:%Y}"),
    ("連続", "racha más larga", dias(longest), f"hasta {longest_end:%d/%m/%y}" if longest_end else ""),
    ("今日", "racha actual", dias(current), "sigue así" if current else "hoy se empieza"),
    ("星", "estrellas", fmt(stars), f"{profile['repositories']['totalCount']} repos públicos"),
    ("年", "último año", fmt(year_total), "contribuciones"),
    ("記録", "commits", fmt(last["totalCommitContributions"]), "último año"),
    ("統合", "pull requests", fmt(last["totalPullRequestContributions"]), "último año"),
    ("最高", "mejor día", fmt(days.get(best_day, 0)), f"{best_day:%d/%m/%y}"),
]
col_w = (X1 - X0) / 4
for i, (jp, label, value, note) in enumerate(cells):
    cx = X0 + (i % 4) * col_w
    cy = 84 + (i // 4) * 78
    text(cx, cy, jp, 12, SEAL, JP_SANS)
    text(cx + 30, cy, label, 11, DIM)
    text(cx, cy + 30, value, 24, INK, weight="600")
    text(cx, cy + 48, note, 10, FAINT)

# calendario de contribuciones del último año, en puntos
cal_y = 270
text(X0, cal_y - 22, "草", 12, SEAL, JP_SANS)
text(X0 + 20, cal_y - 22, f"{fmt(year_total)} contribuciones en el último año", 11, DIM)
first = year_from - timedelta(days=(year_from.weekday() + 1) % 7)  # semanas desde domingo
n_weeks = (today - first).days // 7 + 1
step = (X1 - X0) / n_weeks
peak = max((days.get(year_from + timedelta(days=i), 0) for i in range(365)), default=0) or 1
cols = []
for wk in range(n_weeks):
    dots = []
    for wd in range(7):
        d = first + timedelta(days=wk * 7 + wd)
        if d < year_from or d > today:
            continue
        n = days.get(d, 0)
        cx, cy = X0 + wk * step + step / 2, cal_y + wd * step
        if n == 0:
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1" fill="{FAINT}"/>')
        else:
            level = min(1.0, (n / peak) ** 0.5)
            fill = SEAL if d == best_day else INK
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{1.6 + 3.2 * level:.1f}" '
                        f'fill="{fill}" fill-opacity="{0.35 + 0.65 * level:.2f}"/>')
    cols.append(f'<g class="w" style="animation-delay:{wk * 25}ms">{"".join(dots)}</g>')
    d0 = first + timedelta(days=wk * 7)
    if d0.day <= 7 and wk > 0:  # primera semana del mes
        text(X0 + wk * step + step / 2, cal_y + 7 * step + 6, f"{d0.month}月", 9, DIM, JP_SANS, "middle")
parts.extend(cols)

# lenguajes
ly = cal_y + 7 * step + 46
text(X0, ly, "言語", 12, SEAL, JP_SANS)
text(X0 + 32, ly, "lenguajes (por tamaño de código, repos públicos)", 11, DIM)
bar_x, bar_w = X0 + 130, X1 - X0 - 190
for i, (name, size) in enumerate(top_langs):
    yy = ly + 24 + i * 20
    pct = size / lang_total
    text(X0, yy, name.lower(), 11, INK)
    parts.append(f'<rect x="{bar_x}" y="{yy - 7}" width="{bar_w}" height="4" rx="2" fill="{FAINT}" fill-opacity="0.5"/>')
    parts.append(f'<rect class="bar" x="{bar_x}" y="{yy - 7}" width="{bar_w * pct:.1f}" height="4" rx="2" '
                 f'fill="{SEAL if i == 0 else INK}" style="animation-delay:{300 + i * 120}ms"/>')
    text(X1, yy, f"{pct * 100:.1f}%", 11, DIM, anchor="end")

H = int(ly + 24 + len(top_langs) * 20 + 34)

# columna vertical como en la cabecera: 統計 · データ
vx = 52
vertical = [f'<line x1="{vx}" y1="22" x2="{vx}" y2="44" stroke="{INK}" stroke-width="1.5"/>']
for i, ch in enumerate("統計"):
    vertical.append(f'<text x="{vx}" y="{78 + i * 36}" font-family=\'{JP_SERIF}\' font-size="28" '
                    f'fill="{INK}" text-anchor="middle">{ch}</text>')
for i, ch in enumerate("・データ"):
    vertical.append(f'<text x="{vx + 6}" y="{160 + i * 18}" font-family=\'{JP_SANS}\' font-size="13" '
                    f'fill="{DIM}" text-anchor="middle">{ch}</text>')
vertical.append(f'<text x="{vx - 4}" y="{H - 30}" font-family=\'{MONO}\' font-size="12" fill="{DIM}">+</text>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Métricas de GitHub de {USER}: {fmt(total)} contribuciones desde {created:%Y}, racha más larga de {dias(longest)}, racha actual de {dias(current)}, {fmt(stars)} estrellas. Lenguaje principal: {top_langs[0][0] if top_langs else 'ninguno'}.">
<title>Métricas de {USER}</title>
<style>
.w{{animation:f .5s ease-out both}}
@keyframes f{{from{{opacity:0}}to{{opacity:1}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:g .9s cubic-bezier(.2,.7,.2,1) both}}
@keyframes g{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@media (prefers-reduced-motion:reduce){{.w,.bar{{animation:none}}}}
</style>
<rect width="{W}" height="{H}" rx="12" fill="{PAPER}"/>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{EDGE}"/>
{chr(10).join(vertical)}
<line x1="{X0}" y1="{cal_y - 46}" x2="{X1}" y2="{cal_y - 46}" stroke="{EDGE}"/>
<line x1="{X0}" y1="{ly - 26}" x2="{X1}" y2="{ly - 26}" stroke="{EDGE}"/>
{chr(10).join(parts)}
<rect x="{X1 - 24}" y="{H - 44}" width="24" height="24" rx="2" fill="{SEAL}"/>
<text x="{X1 - 12}" y="{H - 26}" font-family='{JP_SERIF}' font-size="16" fill="{PAPER}" text-anchor="middle">統</text>
</svg>
'''

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(svg, encoding="utf-8")
print(f"{OUT}  {len(svg.encode()) / 1024:.0f} KB  ·  {fmt(total)} contribuciones, racha {current}/{longest}")
