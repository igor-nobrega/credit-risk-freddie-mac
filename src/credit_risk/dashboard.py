"""Gerador de dashboards HTML (um único arquivo, offline, sem dependências externas).

Princípios: linguagem simples, todo número com a evidência ao alcance (gráfico + tabela), acessibilidade de verdade
(tamanho do texto, alto contraste, tema, sem animações, teclado, leitores de tela) e visual moderno em "vidro".
O conteúdo vem de `dashboard_eda.py` (ou de fases futuras); este módulo só sabe desenhar.
"""

from __future__ import annotations

import html
import math
from dataclasses import dataclass, field

# ------------------------------------------------------------------------------------------------ cores
# Fonte única das cores: o CSS é gerado a partir daqui e os testes calculam o contraste WCAG com os mesmos valores.
THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg1": "#0b1020", "bg2": "#1a1d4f", "text": "#f1f4ff", "muted": "#c5cdf7", "accent": "#7de7fa",
        "glass": "rgba(12,16,52,0.58)", "glass_strong": "rgba(34,40,98,0.66)", "border": "rgba(255,255,255,0.30)",
        "c1": "#7de7fa", "c2": "#fcd34d", "c3": "#f9a8d4", "c4": "#a7f3a0", "c5": "#c4b5fd", "btn": "#7de7fa",
        "btn_text": "#06121f", "halo": "#10143c", "fig": "rgba(6,8,32,0.45)",
    },
    "light": {
        "bg1": "#eef2ff", "bg2": "#dbe4ff", "text": "#0f172a", "muted": "#334155", "accent": "#3730a3",
        "glass": "rgba(255,255,255,0.62)", "glass_strong": "rgba(255,255,255,0.80)", "border": "rgba(15,23,42,0.28)",
        "c1": "#3730a3", "c2": "#92400e", "c3": "#be185d", "c4": "#15803d", "c5": "#6d28d9", "btn": "#3730a3",
        "btn_text": "#ffffff", "halo": "#ffffff", "fig": "rgba(255,255,255,0.72)",
    },
    "hc": {
        "bg1": "#000000", "bg2": "#000000", "text": "#ffffff", "muted": "#ffffff", "accent": "#ffff00",
        "glass": "#000000", "glass_strong": "#000000", "border": "#ffffff",
        "c1": "#ffff00", "c2": "#00ffff", "c3": "#ff8cf0", "c4": "#7dff7d", "c5": "#ffffff", "btn": "#ffff00",
        "btn_text": "#000000", "halo": "#000000", "fig": "#000000",
    },
}  # fmt: skip

# ------------------------------------------------------------------------------------------------ formatação pt-BR


def fint(n: float) -> str:
    return f"{int(round(n)):,}".replace(",", ".")


def fpct(x: float, d: int = 2) -> str:
    return f"{100 * x:.{d}f}".replace(".", ",") + "%"


def fnum(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


# ------------------------------------------------------------------------------------------------ gráficos SVG


def _nice_max(v: float) -> float:
    if v <= 0:
        return 1.0
    exp = 10 ** math.floor(math.log10(v))
    f = v / exp
    for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if f <= m:
            return m * exp
    return 10 * exp


def _wrap(label: str, width: int = 12) -> list[str]:
    words, lines, cur = str(label).split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines or [""]


def _svg_open(uid: str, title: str, desc: str, w: int, h: int) -> str:
    return (
        f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{uid}-t {uid}-d" '
        f'xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet">'
        f'<title id="{uid}-t">{esc(title)}</title><desc id="{uid}-d">{esc(desc)}</desc>'
    )


def _yaxis(ymax: float, fmt, x0: float, x1: float, y0: float, y1: float, ticks: int = 4) -> str:
    out = []
    for i in range(ticks + 1):
        v = ymax * i / ticks
        y = y0 - (y0 - y1) * i / ticks
        out.append(f'<line class="grid" x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}"/>')
        out.append(
            f'<text class="tick" x="{x0 - 8}" y="{y + 4:.1f}" text-anchor="end">{esc(fmt(v))}</text>'
        )
    return "".join(out)


def _y_title(text: str, y0: float, y1: float) -> str:
    mid = (y0 + y1) / 2
    return (
        f'<text class="axt" x="14" y="{mid:.0f}" transform="rotate(-90 14 {mid:.0f})" '
        f'text-anchor="middle">{esc(text)}</text>'
    )


def _val(x: float, y: float, text: str, anchor: str = "middle") -> str:
    """Número com fundo sólido: nenhuma linha ou barra passa por trás dele."""
    w = max(26.0, len(text) * 7.6 + 12)
    left = x - w / 2 if anchor == "middle" else x - 4
    return (
        f'<rect class="valbg" x="{left:.1f}" y="{y - 14:.1f}" width="{w:.1f}" height="19" rx="5"/>'
        f'<text class="val" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}">{esc(text)}</text>'
    )


def _legend(items: list[tuple[str, str]], x0: float, w: float, y: float = 10.0) -> tuple[str, int]:
    """Legenda que quebra em linhas pelo tamanho real do texto. items = [(classe, nome)]. Retorna (svg, linhas)."""
    out, x, row = [], x0, 0
    for cls, name in items:
        width = 34 + len(name) * 7.0
        if x + width > w - 16 and x > x0:
            x, row = x0, row + 1
        yy = y + row * 22
        out.append(
            f'<rect class="bar {cls}" x="{x:.0f}" y="{yy:.0f}" width="14" height="14" rx="3"/>'
        )
        out.append(f'<text class="lbl" x="{x + 20:.0f}" y="{yy + 12:.0f}">{esc(name)}</text>')
        x += width + 14
    return "".join(out), row + 1


def bar_chart(
    uid,
    labels,
    values,
    *,
    fmt,
    title,
    desc,
    ref=None,
    ref_label="",
    highlight=(),
    w=760,
    h=340,
    y_title="",
    tick_fmt=None,
) -> str:
    """Barras verticais com o valor escrito em cada barra (a cor nunca é a única informação)."""
    n = len(labels)
    lines = [_wrap(lb, 11) for lb in labels]
    bottom = 20 + 17 * max(len(x) for x in lines)
    x0, x1, y1, y0 = 84, w - 18, 40, h - bottom
    ymax = _nice_max(max([*values, ref or 0]) * 1.16)
    step = (x1 - x0) / n
    bw = min(78, step * 0.62)
    out = [_svg_open(uid, title, desc, w, h), _yaxis(ymax, tick_fmt or fmt, x0, x1, y0, y1)]
    if y_title:
        out.append(_y_title(y_title, y0, y1))
    if (
        ref is not None
    ):  # a linha fica ATRÁS das barras e a legenda no topo, para nunca cruzar números
        yr = y0 - (y0 - y1) * (ref / ymax)
        out.append(f'<line class="ref" x1="{x0}" x2="{x1}" y1="{yr:.1f}" y2="{yr:.1f}"/>')
        out.append(f'<line class="ref" x1="{x0}" x2="{x0 + 30}" y1="14" y2="14"/>')
        out.append(
            f'<text class="reft" x="{x0 + 38}" y="18.5" text-anchor="start">{esc(ref_label)}</text>'
        )
    for i, (lb, v) in enumerate(zip(lines, values, strict=True)):
        cx = x0 + step * (i + 0.5)
        bh = (y0 - y1) * (v / ymax)
        cls = "c2" if i in highlight else "c1"
        out.append(
            f'<rect class="bar {cls}" x="{cx - bw / 2:.1f}" y="{y0 - bh:.1f}" width="{bw:.1f}" '
            f'height="{max(bh, 0):.1f}" rx="4"/>'
        )
        out.append(_val(cx, y0 - bh - 10, fmt(v)))
        for j, ln in enumerate(lb):
            out.append(
                f'<text class="lbl" x="{cx:.1f}" y="{y0 + 18 + 16 * j:.1f}" text-anchor="middle">{esc(ln)}</text>'
            )
    out.append("</svg>")
    return "".join(out)


def hbar_chart(uid, labels, series, *, fmt, title, desc, w=760, xmax=None, bar_h=18) -> str:
    """Barras horizontais; `series` = [(nome, valores)] (agrupadas quando há mais de uma)."""
    k = len(series)
    left = min(max(14 + 7.2 * max(len(str(x)) for x in labels), 120), 300)
    gap = 12
    row_h = k * (bar_h + 3) + gap
    legend_svg, rows = (
        _legend([(f"c{i + 1}", name) for i, (name, _) in enumerate(series)], left, w, 6)
        if k > 1
        else ("", 0)
    )
    top = 14 + (24 + 22 * (rows - 1) if k > 1 else 0)
    h = int(top + row_h * len(labels) + 30)
    xm = xmax or _nice_max(max(max(v) for _, v in series) * 1.18)
    x0, x1 = left, w - 70
    out = [_svg_open(uid, title, desc, w, h), legend_svg]
    for t in range(5):
        x = x0 + (x1 - x0) * t / 4
        out.append(f'<line class="grid" x1="{x:.1f}" x2="{x:.1f}" y1="{top - 4}" y2="{h - 26}"/>')
        out.append(
            f'<text class="tick" x="{x:.1f}" y="{h - 8}" text-anchor="middle">{esc(fmt(xm * t / 4))}</text>'
        )
    for i, lb in enumerate(labels):
        y = top + i * row_h
        ly = y + bar_h - 3 + (k - 1) * (bar_h + 3) / 2
        out.append(
            f'<text class="lbl" x="{x0 - 8}" y="{ly:.1f}" text-anchor="end">{esc(lb)}</text>'
        )
        for j, (_, vals) in enumerate(series):
            v = vals[i]
            bw = (x1 - x0) * (v / xm)
            yy = y + j * (bar_h + 3)
            out.append(
                f'<rect class="bar c{j + 1}" x="{x0}" y="{yy}" width="{max(bw, 0):.1f}" height="{bar_h}" rx="3"/>'
            )
            out.append(_val(x0 + bw + 8, yy + bar_h - 4, fmt(v), "start"))
    out.append("</svg>")
    return "".join(out)


def line_chart(
    uid, xs, series, *, fmt, title, desc, w=760, h=340, y_title="", mark=None, tick_fmt=None
) -> str:
    """Linhas; `series` = [(nome, [y ou None por x])]. `mark` = (x, texto) desenha uma linha vertical anotada."""
    xl = [str(x) for x in xs]
    n = len(xl)
    legend_svg, rows = _legend(
        [(f"c{i + 1}", name) for i, (name, _) in enumerate(series)], 84, w, 10
    )
    x0, x1, y1, y0 = 84, w - 24, 44 + 22 * (rows - 1), h - 46
    vals = [v for _, ys in series for v in ys if v is not None]
    ymax = _nice_max(max(vals) * 1.12 if vals else 1)
    step = (x1 - x0) / max(n - 1, 1)
    out = [_svg_open(uid, title, desc, w, h), _yaxis(ymax, tick_fmt or fmt, x0, x1, y0, y1)]
    if y_title:
        out.append(_y_title(y_title, y0, y1))
    every = max(1, math.ceil(n / 12))
    for i, lb in enumerate(xl):
        if i % every == 0 or i == n - 1:
            out.append(
                f'<text class="lbl" x="{x0 + step * i:.1f}" y="{y0 + 20}" text-anchor="middle">{esc(lb)}</text>'
            )
    if mark is not None and mark[0] in xl:
        xm = x0 + step * xl.index(mark[0])
        out.append(f'<line class="ref" x1="{xm:.1f}" x2="{xm:.1f}" y1="{y1}" y2="{y0}"/>')
        out.append(
            f'<text class="reft" x="{xm + 6:.1f}" y="{y1 + 12}" text-anchor="start">{esc(mark[1])}</text>'
        )
    for si, (_, ys) in enumerate(series):
        pts = [
            (x0 + step * i, y0 - (y0 - y1) * (v / ymax)) for i, v in enumerate(ys) if v is not None
        ]
        if len(pts) > 1:
            d = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
            out.append(f'<path class="line c{si + 1}" d="{d}" fill="none"/>')
        for x, y in pts:
            out.append(f'<circle class="dot c{si + 1}" cx="{x:.1f}" cy="{y:.1f}" r="3.6"/>')
    out.append(legend_svg)
    out.append("</svg>")
    return "".join(out)


def heat_chart(
    uid, matrix, xlabels, ylabels, *, fmt, title, desc, vmax=None, cell_w=86, cell_h=34
) -> str:
    """Mapa de calor com o valor escrito em cada célula; células sem dados suficientes aparecem como '–'."""
    left, top = 92, 58
    w = left + cell_w * len(xlabels) + 18
    h = top + cell_h * len(ylabels) + 14
    flat = [v for row in matrix for v in row if v is not None]
    vm = vmax or (max(flat) if flat else 1)
    out = [_svg_open(uid, title, desc, w, h)]
    for j, xl in enumerate(xlabels):
        out.append(
            f'<text class="lbl" x="{left + cell_w * (j + 0.5)}" y="{top - 10}" text-anchor="middle">{esc(xl)}</text>'
        )
    for i, yl in enumerate(ylabels):
        out.append(
            f'<text class="lbl" x="{left - 8}" y="{top + cell_h * (i + 0.62):.1f}" text-anchor="end">{esc(yl)}</text>'
        )
        for j in range(len(xlabels)):
            v = matrix[i][j]
            x, y = left + cell_w * j, top + cell_h * i
            if v is None:
                out.append(
                    f'<rect class="cell mask" x="{x + 1}" y="{y + 1}" width="{cell_w - 2}" height="{cell_h - 2}" rx="4"/>'
                )
                out.append(
                    f'<text class="val" x="{x + cell_w / 2}" y="{y + cell_h * 0.63:.1f}" text-anchor="middle">–</text>'
                )
            else:
                op = 0.12 + 0.78 * min(v / vm, 1)
                out.append(
                    f'<rect class="cell c1" style="fill-opacity:{op:.2f}" x="{x + 1}" y="{y + 1}" '
                    f'width="{cell_w - 2}" height="{cell_h - 2}" rx="4"/>'
                )
                out.append(
                    f'<text class="val" x="{x + cell_w / 2}" y="{y + cell_h * 0.63:.1f}" text-anchor="middle">{esc(fmt(v))}</text>'
                )
    out.append("</svg>")
    return "".join(out)


def timeline_chart(uid, segments, *, y_min, y_max, title, desc, w=760) -> str:
    """Linha do tempo por ano. segments = [(rótulo, ano_ini, ano_fim, classe, detalhe)]."""
    x0, x1, top = 24, w - 24, 40
    span = y_max - y_min + 1
    unit = (x1 - x0) / span
    h = 190
    out = [_svg_open(uid, title, desc, w, h)]
    for yr in range(y_min, y_max + 1, 5):
        x = x0 + unit * (yr - y_min)
        out.append(f'<line class="grid" x1="{x:.1f}" x2="{x:.1f}" y1="{top - 8}" y2="{top + 76}"/>')
        out.append(
            f'<text class="tick" x="{x:.1f}" y="{top + 94}" text-anchor="middle">{yr}</text>'
        )
    for label, a, b, cls, sub in segments:
        xa, xb = x0 + unit * (a - y_min), x0 + unit * (b - y_min + 1)
        out.append(
            f'<rect class="seg {cls}" x="{xa:.1f}" y="{top}" width="{xb - xa - 3:.1f}" height="68" rx="8"/>'
        )
        out.append(
            f'<text class="segt" x="{(xa + xb) / 2 - 1.5:.1f}" y="{top + 26}" text-anchor="middle">{esc(label)}</text>'
        )
        out.append(
            f'<text class="segs" x="{(xa + xb) / 2 - 1.5:.1f}" y="{top + 48}" text-anchor="middle">{esc(sub)}</text>'
        )
    out.append("</svg>")
    return "".join(out)


# ------------------------------------------------------------------------------------------------ modelo de conteúdo


@dataclass
class Evidence:
    title: str
    caption: str  # "Como ler este gráfico"
    svg: str
    headers: list[str]
    rows: list[list[str]]


@dataclass
class Insight:
    id: str
    tag: str  # Descoberta | Atenção | Decisão
    icon: str
    headline: str
    summary: str
    key: str
    key_label: str
    saw: str
    why: str
    todo: str
    evidence: list[Evidence] = field(default_factory=list)


@dataclass
class Dashboard:
    title: str
    subtitle: str
    lead: str
    kpis: list[tuple[str, str, str]]  # (valor, rótulo, detalhe)
    insights: list[Insight]
    decisions: list[tuple[str, str, str]]  # (id, título, texto)
    questions: list[tuple[str, str]]
    next_steps: list[str]
    glossary: list[tuple[str, str]]
    footer: str = ""
    generated: str = ""


# ------------------------------------------------------------------------------------------------ HTML


def _css() -> str:
    def block(sel: str, t: dict[str, str]) -> str:
        v = "".join(f"--{k.replace('_', '-')}:{val};" for k, val in t.items())
        return f"{sel}{{{v}}}"

    return (
        block(":root,html[data-theme='dark']", THEMES["dark"])
        + block("html[data-theme='light']", THEMES["light"])
        + block("html[data-contrast='high']", THEMES["hc"])
        + _CSS_BODY
    )


_CSS_BODY = """
*{box-sizing:border-box}html{font-size:100%;scroll-behavior:smooth}
body{margin:0;font-family:system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;color:var(--text);
 background:linear-gradient(135deg,var(--bg1),var(--bg2));min-height:100vh;line-height:1.6;font-size:1rem}
.bg{position:fixed;inset:0;z-index:-1;overflow:hidden;pointer-events:none}
.blob{position:absolute;border-radius:50%;filter:blur(70px);opacity:.5}
.b1{width:46vw;height:46vw;left:-12vw;top:-10vw;background:#4f46e5}.b2{width:38vw;height:38vw;right:-8vw;top:18vh;background:#06b6d4}
.b3{width:34vw;height:34vw;left:30vw;bottom:-14vw;background:#ec4899}
html[data-theme='light'] .blob{opacity:.35}
html:not([data-motion='reduce']) .blob{animation:float 22s ease-in-out infinite alternate}
.b2{animation-delay:-7s!important}.b3{animation-delay:-14s!important}
@keyframes float{to{transform:translate(4vw,3vh) scale(1.08)}}
html[data-contrast='high'] .bg{display:none}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip{position:absolute;left:-999px;top:8px;z-index:100;background:var(--btn);color:var(--btn-text);padding:.6rem 1rem;border-radius:8px}
.skip:focus{left:8px}
:focus-visible{outline:3px solid var(--accent);outline-offset:3px;border-radius:6px}
.glass{background:var(--glass);border:1px solid var(--border);border-radius:20px;
 backdrop-filter:blur(18px) saturate(150%);-webkit-backdrop-filter:blur(18px) saturate(150%);
 box-shadow:0 10px 40px rgba(0,0,0,.25),inset 0 1px 0 rgba(255,255,255,.18)}
html[data-contrast='high'] .glass{backdrop-filter:none;-webkit-backdrop-filter:none;box-shadow:none;border:2px solid var(--border)}
.topbar{position:sticky;top:0;z-index:50;margin:0;padding:.55rem 1rem;display:flex;gap:.75rem;align-items:center;flex-wrap:wrap;
 justify-content:space-between;border-radius:0 0 18px 18px;border-top:0}
.brand{font-weight:700;letter-spacing:.2px}
.tools{display:flex;gap:.5rem;flex-wrap:wrap;align-items:center}
.tools .grp{display:flex;gap:.25rem;align-items:center;padding:.2rem;border-radius:12px;background:var(--glass-strong);border:1px solid var(--border)}
button{font:inherit;color:var(--text);background:var(--glass-strong);border:1px solid var(--border);border-radius:10px;
 min-height:44px;min-width:44px;padding:.35rem .75rem;cursor:pointer}
button:hover{border-color:var(--accent)}
button[aria-pressed='true']{background:var(--btn);color:var(--btn-text);border-color:var(--btn)}
button.primary{background:var(--btn);color:var(--btn-text);border-color:var(--btn);font-weight:600}
main{max-width:1180px;margin:0 auto;padding:1.5rem 1rem 3rem}
.hero{padding:2rem;margin-bottom:1.5rem}
h1{font-size:clamp(1.7rem,4vw,2.6rem);line-height:1.15;margin:.2rem 0 .6rem}
.eyebrow{color:var(--accent);font-weight:600;text-transform:uppercase;letter-spacing:.12em;font-size:.8rem}
.lead{font-size:1.15rem;max-width:62ch;color:var(--muted);margin:0 0 1.2rem}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:.9rem}
.kpi{padding:1rem 1.1rem;border-radius:16px;background:var(--glass-strong);border:1px solid var(--border)}
.kpi b{display:block;font-size:1.9rem;line-height:1.1}.kpi span{color:var(--muted);font-size:.9rem}
h2{font-size:1.5rem;margin:2rem 0 1rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:1.1rem}
.card{padding:1.3rem;display:flex;flex-direction:column;gap:.7rem}
.tag{display:inline-block;font-size:.75rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;border:1px solid var(--accent);
 color:var(--accent);border-radius:999px;padding:.1rem .6rem;align-self:flex-start}
.card h3{font-size:1.2rem;margin:0;line-height:1.3}
.card p{margin:0;color:var(--muted)}
.big{display:flex;align-items:baseline;gap:.6rem;flex-wrap:wrap}
.big b{font-size:2.1rem;color:var(--accent);line-height:1}.big span{font-size:.88rem;color:var(--muted)}
.card .open{margin-top:auto;align-self:flex-start}
.list{display:grid;gap:.8rem}.item{padding:1rem 1.2rem}.item b{color:var(--accent)}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:1.1rem}
ul.plain{margin:.3rem 0 0;padding-left:1.2rem;color:var(--muted)}
footer{max-width:1180px;margin:0 auto;padding:1rem 1rem 3rem;color:var(--muted);font-size:.9rem}
dialog{border:0;padding:0;background:transparent;color:var(--text);max-width:min(980px,94vw);width:100%;max-height:90vh}
dialog::backdrop{background:rgba(4,7,20,.62);backdrop-filter:blur(7px)}
html[data-contrast='high'] dialog::backdrop{background:rgba(0,0,0,.9);backdrop-filter:none}
.dlg{padding:1.4rem 1.5rem 1.8rem;max-height:90vh;overflow:auto;background:var(--glass-strong)}
html[data-theme='dark'] .dlg{background:rgba(16,20,60,.88)}html[data-theme='light'] .dlg{background:rgba(255,255,255,.9)}
html[data-contrast='high'] .dlg{background:#000}
.dlg header{display:flex;justify-content:space-between;gap:1rem;align-items:flex-start}
.dlg header button{white-space:nowrap;flex-shrink:0}
.dlg h2{margin:.2rem 0 1rem;font-size:1.5rem;line-height:1.25}
.detail h3{font-size:1.05rem;margin:1.2rem 0 .3rem;color:var(--accent)}
.detail p{margin:.2rem 0;max-width:70ch}
#dlg-body .inline-title{display:none}
figure{margin:1rem 0;padding:1rem;border-radius:14px;background:var(--fig);border:1px solid var(--border)}
figure>figcaption{color:var(--muted);font-size:.9rem;margin-top:.5rem}
.fig-title{font-weight:700;margin:0 0 .4rem}
.chartbox{overflow-x:auto}.chart{width:100%;min-width:560px;height:auto;display:block}
.chart text{fill:var(--text);font-family:inherit}.chart .tick,.chart .lbl,.chart .axt{font-size:13px;fill:var(--muted)}
.chart .val{font-size:13.5px;font-weight:700;fill:var(--text)}.chart .grid{stroke:var(--border);stroke-width:1;opacity:.55}
.chart .valbg{fill:var(--halo);fill-opacity:.94;stroke:none}
.chart .val,.chart .lbl,.chart .reft{paint-order:stroke;stroke:var(--halo);stroke-width:4px;stroke-linejoin:round}
.chart .ref{stroke:var(--c2);stroke-width:2;stroke-dasharray:6 5}.chart .reft{font-size:12.5px;fill:var(--c2)}
.chart .c1{fill:var(--c1);stroke:var(--c1)}.chart .c2{fill:var(--c2);stroke:var(--c2)}.chart .c3{fill:var(--c3);stroke:var(--c3)}
.chart .c4{fill:var(--c4);stroke:var(--c4)}.chart .c5{fill:var(--c5);stroke:var(--c5)}
.chart .bar{stroke:none}.chart .line{stroke-width:3;fill:none}.chart .dot{stroke:var(--bg1);stroke-width:1.5}
.chart .cell{stroke:var(--border);stroke-width:1}.chart .cell.mask{fill:rgba(127,127,127,.25);stroke-dasharray:3 3}
.chart .seg{fill-opacity:1;stroke:var(--border)}.chart .segt{font-size:15px;font-weight:700;fill:var(--btn-text)}
.chart .segs{font-size:12.5px;fill:var(--btn-text)}
html[data-contrast='high'] .chart .bar,html[data-contrast='high'] .chart .seg{stroke:#fff;stroke-width:1.5}
html[data-contrast='high'] .chart .c1,html[data-contrast='high'] .chart .c2{stroke:#fff}
details{margin-top:.6rem}summary{cursor:pointer;color:var(--accent);font-weight:600;min-height:32px}
table.data{border-collapse:collapse;width:100%;margin-top:.5rem;font-size:.92rem}
table.data caption{text-align:left;color:var(--muted);padding:.3rem 0}
table.data th,table.data td{border-bottom:1px solid var(--border);padding:.4rem .6rem;text-align:right}
table.data th:first-child,table.data td:first-child{text-align:left}
table.data thead th{color:var(--accent)}
.tablebox{overflow-x:auto}
@media (max-width:640px){.hero{padding:1.2rem}.topbar{position:static}}
@media print{.topbar,.skip,.bg,.open,dialog{display:none!important}
 body{background:#fff;color:#000}.glass{background:#fff;border:1px solid #888;box-shadow:none;backdrop-filter:none}
 .chart text,.chart .val{fill:#000!important}}
"""

_JS = """
(function(){
'use strict';
var root=document.documentElement; root.classList.add('js');
var STEPS=[90,100,115,130,150], KEY='dash-prefs-v1';
function load(){try{return JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){return {}}}
function save(p){try{localStorage.setItem(KEY,JSON.stringify(p))}catch(e){}}
var p=load();
var mq=function(q){return window.matchMedia&&window.matchMedia(q).matches};
if(typeof p.step!=='number')p.step=1;
if(!p.theme)p.theme=mq('(prefers-color-scheme: light)')?'light':'dark';
if(typeof p.contrast!=='boolean')p.contrast=mq('(prefers-contrast: more)');
if(typeof p.reduce!=='boolean')p.reduce=mq('(prefers-reduced-motion: reduce)');
var live=document.getElementById('live');
function say(t){if(live){live.textContent='';setTimeout(function(){live.textContent=t},30)}}
function apply(announce){
  root.style.fontSize=STEPS[p.step]+'%';
  root.setAttribute('data-theme',p.theme);
  if(p.contrast)root.setAttribute('data-contrast','high');else root.removeAttribute('data-contrast');
  if(p.reduce)root.setAttribute('data-motion','reduce');else root.removeAttribute('data-motion');
  var b;
  b=document.getElementById('hc-toggle');b.setAttribute('aria-pressed',String(p.contrast));
  b=document.getElementById('theme-toggle');b.setAttribute('aria-pressed',String(p.theme==='light'));
  b=document.getElementById('motion-toggle');b.setAttribute('aria-pressed',String(p.reduce));
  document.getElementById('fs-dec').disabled=p.step===0;document.getElementById('fs-inc').disabled=p.step===STEPS.length-1;
  if(announce)say(announce);save(p);
}
document.getElementById('fs-dec').addEventListener('click',function(){if(p.step>0){p.step--;apply('Tamanho do texto: '+STEPS[p.step]+'%')}});
document.getElementById('fs-inc').addEventListener('click',function(){if(p.step<STEPS.length-1){p.step++;apply('Tamanho do texto: '+STEPS[p.step]+'%')}});
document.getElementById('fs-reset').addEventListener('click',function(){p.step=1;apply('Tamanho do texto: 100%')});
document.getElementById('hc-toggle').addEventListener('click',function(){p.contrast=!p.contrast;apply('Alto contraste '+(p.contrast?'ligado':'desligado'))});
document.getElementById('theme-toggle').addEventListener('click',function(){p.theme=p.theme==='light'?'dark':'light';apply('Tema '+(p.theme==='light'?'claro':'escuro'))});
document.getElementById('motion-toggle').addEventListener('click',function(){p.reduce=!p.reduce;apply('Animações '+(p.reduce?'reduzidas':'normais'))});
apply();
var dlg=document.getElementById('dlg'),body=document.getElementById('dlg-body'),ttl=document.getElementById('dlg-title');
function openDetail(id){
  var src=document.getElementById(id);if(!src)return;
  ttl.textContent=src.getAttribute('data-title');
  body.replaceChildren(src.content.cloneNode(true));
  if(!dlg.open)dlg.showModal();
  dlg.querySelector('.dlg').scrollTop=0;
}
Array.prototype.forEach.call(document.querySelectorAll('[data-open]'),function(btn){
  btn.addEventListener('click',function(){openDetail(btn.getAttribute('data-open'))});
});
Array.prototype.forEach.call(document.querySelectorAll('[data-close]'),function(btn){
  btn.addEventListener('click',function(){var d=btn.closest('dialog');if(d)d.close()});
});
Array.prototype.forEach.call(document.querySelectorAll('dialog'),function(d){
  d.addEventListener('click',function(e){if(e.target===d)d.close()});
});
document.getElementById('gloss-open').addEventListener('click',function(){document.getElementById('gloss').showModal()});
})();
"""


def _table(e: Evidence) -> str:
    head = "".join(f'<th scope="col">{esc(h)}</th>' for h in e.headers)
    rows = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in e.rows)
    return (
        f'<details><summary>Ver a tabela com os números</summary><div class="tablebox"><table class="data">'
        f"<caption>{esc(e.title)}</caption><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div></details>"
    )


def _detail(ins: Insight) -> str:
    figs = "".join(
        f'<figure><p class="fig-title">{esc(e.title)}</p><div class="chartbox">{e.svg}</div>'
        f"<figcaption><strong>Como ler:</strong> {esc(e.caption)}</figcaption>{_table(e)}</figure>"
        for e in ins.evidence
    )
    return (
        '<section class="detail">'
        f'<h2 class="inline-title">{esc(ins.headline)}</h2>'
        f"<h3>O que vimos</h3><p>{esc(ins.saw)}</p>"
        f"<h3>Por que isso acontece</h3><p>{esc(ins.why)}</p>"
        f"<h3>O que fazemos com isso</h3><p>{esc(ins.todo)}</p>"
        f"<h3>Os números que sustentam isso</h3>{figs}</section>"
    )


def render_dashboard(d: Dashboard) -> str:
    cards = "".join(
        f'<article class="card glass" aria-labelledby="h-{esc(i.id)}"><span class="tag">{esc(i.tag)}</span>'
        f'<h3 id="h-{esc(i.id)}"><span aria-hidden="true">{esc(i.icon)} </span>{esc(i.headline)}</h3>'
        f"<p>{esc(i.summary)}</p>"
        f'<div class="big"><b>{esc(i.key)}</b><span>{esc(i.key_label)}</span></div>'
        f'<button class="open primary" type="button" data-open="d-{esc(i.id)}" aria-haspopup="dialog">Ver os dados'
        f'<span class="sr-only"> de: {esc(i.headline)}</span></button></article>'
        for i in d.insights
    )
    kpis = "".join(
        f'<div class="kpi" role="listitem"><b>{esc(v)}</b><span>{esc(lb)}</span></div>'
        for v, lb, _ in d.kpis
    )
    decisions = "".join(
        f'<li class="item glass"><b>{esc(i)} · {esc(t)}.</b> {esc(x)}</li>'
        for i, t, x in d.decisions
    )
    questions = "".join(f"<li><strong>{esc(q)}</strong> {esc(a)}</li>" for q, a in d.questions)
    nexts = "".join(f"<li>{esc(s)}</li>" for s in d.next_steps)
    gloss = "".join(f"<dt><strong>{esc(t)}</strong></dt><dd>{esc(x)}</dd>" for t, x in d.glossary)
    details = "".join(_detail(i) for i in d.insights)
    templates = "".join(
        f'<template id="d-{esc(i.id)}" data-title="{esc(i.headline)}">{_detail(i)}</template>'
        for i in d.insights
    )
    generated = f"Gerado em {esc(d.generated)}" if d.generated else ""
    return f"""<!doctype html>
<html lang="pt-BR" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(d.title)}</title>
<style>{_css()}</style>
</head>
<body>
<a class="skip" href="#main">Ir para o conteúdo</a>
<div class="bg" aria-hidden="true"><span class="blob b1"></span><span class="blob b2"></span><span class="blob b3"></span></div>
<header class="topbar glass">
  <div class="brand">{esc(d.title)}</div>
  <div class="tools" role="group" aria-label="Acessibilidade e ajuda">
    <div class="grp" role="group" aria-label="Tamanho do texto">
      <button id="fs-dec" type="button" aria-label="A−: diminuir o tamanho do texto">A−</button>
      <button id="fs-reset" type="button" aria-label="A: tamanho normal do texto">A</button>
      <button id="fs-inc" type="button" aria-label="A+: aumentar o tamanho do texto">A+</button>
    </div>
    <button id="hc-toggle" type="button" aria-pressed="false">Alto contraste</button>
    <button id="theme-toggle" type="button" aria-pressed="false">Tema claro</button>
    <button id="motion-toggle" type="button" aria-pressed="false">Menos animação</button>
    <button id="gloss-open" type="button" aria-haspopup="dialog">Glossário</button>
  </div>
</header>
<main id="main" tabindex="-1">
  <section class="hero glass" aria-labelledby="h-hero">
    <div class="eyebrow">{esc(d.subtitle)}</div>
    <h1 id="h-hero">{esc(d.title)}</h1>
    <p class="lead">{esc(d.lead)}</p>
    <div class="kpis" role="list" aria-label="Números principais">{kpis}</div>
  </section>
  <section aria-labelledby="h-find"><h2 id="h-find">O que descobrimos</h2>
    <p class="lead" style="margin-bottom:1rem">Cada cartão resume uma descoberta em linguagem simples. Clique em <em>Ver os dados</em> para abrir a explicação completa com gráficos e tabelas.</p>
    <div class="grid">{cards}</div></section>
  <section aria-labelledby="h-dec"><h2 id="h-dec">O que decidimos</h2><ul class="list" style="list-style:none;padding:0">{decisions}</ul></section>
  <section class="cols" aria-label="Perguntas em aberto e próximos passos">
    <div class="glass item"><h2 style="margin-top:0">O que ainda não sabemos</h2><ul class="plain">{questions}</ul></div>
    <div class="glass item"><h2 style="margin-top:0">Próximos passos</h2><ul class="plain">{nexts}</ul></div>
  </section>
  <noscript><section id="details" aria-label="Detalhes e dados" class="detail"><h2>Detalhes e dados</h2>{details}</section></noscript>
</main>
{templates}
<footer>{esc(d.footer)} {generated}</footer>
<dialog id="dlg" aria-labelledby="dlg-title"><div class="dlg glass"><header><h2 id="dlg-title"></h2>
  <button type="button" data-close aria-label="✕ Fechar">✕ Fechar</button></header><div id="dlg-body" class="detail"></div>
  <p style="text-align:right"><button type="button" class="primary" data-close>Fechar</button></p></div></dialog>
<dialog id="gloss" aria-labelledby="gloss-title"><div class="dlg glass"><header><h2 id="gloss-title">Glossário: o que cada termo quer dizer</h2>
  <button type="button" data-close aria-label="✕ Fechar o glossário">✕ Fechar</button></header><dl>{gloss}</dl></div></dialog>
<div id="live" class="sr-only" role="status" aria-live="polite"></div>
<script>{_JS}</script>
</body>
</html>
"""
