"""Dashboard HTML: estrutura, acessibilidade, ausência de recursos externos, contraste das cores e números."""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from credit_risk.dashboard import (  # noqa: E402
    THEMES,
    Dashboard,
    Evidence,
    Insight,
    bar_chart,
    fint,
    fnum,
    fpct,
    hbar_chart,
    line_chart,
    render_dashboard,
)  # fmt: skip
from credit_risk.dashboard_eda import build_eda_dashboard  # noqa: E402
from real_eda_snapshot import real_eda_data  # noqa: E402


@pytest.fixture(scope="module")
def html():
    return build_eda_dashboard(real_eda_data())


class _Collect(HTMLParser):
    """Coleta tags e ids POR CONTEXTO: <template> e <noscript> nunca coexistem com o DOM ativo."""

    def __init__(self):
        super().__init__()
        self.ids, self.tags, self.attrs = [], [], []
        self.ctx_ids: dict[str, list[str]] = {"main": []}
        self._stack = ["main"]
        self._n = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append(tag)
        self.attrs.append((tag, a))
        if "id" in a:  # o id do proprio <template>/<noscript> pertence ao contexto de FORA
            self.ids.append(a["id"])
            self.ctx_ids[self._stack[-1]].append(a["id"])
        if tag in ("template", "noscript"):
            self._n += 1
            self._stack.append(f"{tag}-{self._n}")
            self.ctx_ids[self._stack[-1]] = []

    def handle_endtag(self, tag):
        if tag in ("template", "noscript") and len(self._stack) > 1:
            self._stack.pop()


def _parse(html):
    p = _Collect()
    p.feed(html)
    return p


# ------------------------------------------------------------------------------------------ estrutura
def test_document_is_self_contained_and_offline(html):
    assert (
        html.startswith("<!doctype html>")
        and 'lang="pt-BR"' in html
        and '<meta charset="utf-8">' in html
    )
    urls = set(re.findall(r"https?://[^\s\"'<>)]+", html))
    assert urls <= {"http://www.w3.org/2000/svg"}, (
        urls
    )  # nenhum recurso externo (fontes, scripts, imagens)
    assert "<link" not in html and "<img" not in html and "@import" not in html
    assert len(html.encode()) < 600_000  # um unico arquivo leve


def test_ids_are_unique_per_context_and_every_reference_resolves(html):
    p = _parse(html)
    for (
        ctx,
        ids,
    ) in p.ctx_ids.items():  # unicidade dentro do documento ativo, de cada template e do noscript
        assert len(ids) == len(set(ids)), (ctx, [i for i in ids if ids.count(i) > 1][:5])
    main = set(p.ctx_ids["main"])
    for ctx, ids in p.ctx_ids.items():
        if ctx.startswith(
            "noscript"
        ):  # sem JavaScript o noscript vira parte do DOM: nao pode repetir ids do documento
            assert not (set(ids) & main), (ctx, set(ids) & main)
    all_ids = set(p.ids)
    for tag, a in p.attrs:
        for key in ("aria-labelledby", "aria-describedby"):
            for ref in a.get(key, "").split():
                assert ref in all_ids, (tag, key, ref)
        if tag == "a" and a.get("href", "").startswith("#"):
            assert a["href"][1:] in main
        if "data-open" in a:
            assert a["data-open"] in main  # cada botao abre um <template> existente


def test_every_finding_has_a_chart_and_a_data_table(html):
    templates = re.findall(r'<template id="d-([a-z_0-9]+)"[^>]*>(.*?)</template>', html, flags=re.S)
    assert len(templates) == 12
    for name, body in templates:
        assert body.count('<svg class="chart"') >= 1, name
        assert body.count('<table class="data">') == body.count('<svg class="chart"'), (
            name
        )  # grafico <-> tabela
        assert (
            "O que vimos" in body
            and "Por que isso acontece" in body
            and "O que fazemos com isso" in body
        )
        assert "<caption>" in body and 'scope="col"' in body and "Como ler:" in body
    noscript = re.search(r"<noscript>(.*?)</noscript>", html, flags=re.S).group(1)
    assert noscript.count('<svg class="chart"') >= 12  # sem JavaScript, tudo continua legivel


def test_charts_are_labelled_for_screen_readers(html):
    svgs = re.findall(r"<svg class=\"chart\"[^>]*>", html)
    assert len(svgs) >= 14
    for s in svgs:
        assert 'role="img"' in s and "aria-labelledby=" in s
    assert len(re.findall(r"<title id=", html)) == len(svgs) and len(
        re.findall(r"<desc id=", html)
    ) == len(svgs)


# ------------------------------------------------------------------------------------ acessibilidade
def test_accessibility_toolbar_and_semantics(html):
    p = _parse(html)
    by_id = {a["id"]: (t, a) for t, a in p.attrs if "id" in a}
    for bid in (
        "fs-dec",
        "fs-reset",
        "fs-inc",
        "hc-toggle",
        "theme-toggle",
        "motion-toggle",
        "gloss-open",
    ):
        assert by_id[bid][0] == "button" and by_id[bid][1].get("type") == "button", bid
    for bid in ("hc-toggle", "theme-toggle", "motion-toggle"):
        assert by_id[bid][1].get("aria-pressed") in ("true", "false"), bid
    # rotulo acessivel precisa conter o texto visivel (WCAG 2.5.3): "A−", "A", "A+"
    for bid, visible in (("fs-dec", "A−"), ("fs-reset", "A"), ("fs-inc", "A+")):
        assert by_id[bid][1]["aria-label"].startswith(visible), bid
    assert by_id["main"][0] == "main" and "skip" in html and 'href="#main"' in html
    assert by_id["dlg"][0] == "dialog" and by_id["dlg"][1].get("aria-labelledby") == "dlg-title"
    assert by_id["live"][1].get("aria-live") == "polite"
    assert "data-motion" in html and ":focus-visible" in html
    assert "min-height:44px" in html  # alvo de toque minimo
    h = [int(t[1]) for t in p.tags if re.fullmatch(r"h[1-6]", t)]
    assert h[0] == 1 and all(
        b - a <= 1 for a, b in zip(h, h[1:], strict=False)
    )  # hierarquia sem saltos


def test_preferences_script_covers_font_contrast_theme_and_persistence(html):
    for needle in (
        "STEPS=[90,100,115,130,150]", "data-contrast", "data-theme", "localStorage", "prefers-contrast",
        "prefers-color-scheme", "showModal", "aria-pressed",
    ):  # fmt: skip
        assert needle in html, needle


# ------------------------------------------------------------------------------------------ contraste
def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _rgba(s):
    if s.startswith("#"):
        v = s.lstrip("#")
        return tuple(int(v[i : i + 2], 16) for i in (0, 2, 4)) + (1.0,)
    n = [float(x) for x in re.findall(r"[\d.]+", s)]
    return (n[0], n[1], n[2], n[3] if len(n) > 3 else 1.0)


def _over(fg, bg):
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def _lum(c):
    return 0.2126 * _lin(c[0]) + 0.7152 * _lin(c[1]) + 0.0722 * _lin(c[2])


def _ratio(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


BLOBS = ["#4f46e5", "#06b6d4", "#ec4899"]  # as manchas coloridas que ficam atras do vidro


def _backgrounds(theme):
    """Piores fundos possiveis atras de um cartao de vidro: gradiente + cada mancha com sua opacidade."""
    t = THEMES[theme]
    base = [_rgba(t["bg1"]), _rgba(t["bg2"])]
    op = 0.35 if theme == "light" else 0.5 if theme == "dark" else 0.0
    return base + [_over((*_rgba(b)[:3], op), bg) for b in BLOBS for bg in base]


@pytest.mark.parametrize(("theme", "need"), [("dark", 4.5), ("light", 4.5), ("hc", 7.0)])
def test_text_colors_pass_wcag_on_the_glass_over_the_worst_background(theme, need):
    t = THEMES[theme]
    for bg in _backgrounds(theme):
        for glass in ("glass", "glass_strong"):
            card = _over(_rgba(t[glass]), bg)
            for fg in ("text", "muted", "accent"):
                assert _ratio(_rgba(t[fg]), card) >= need, (theme, glass, fg)
        assert _ratio(_rgba(t["btn_text"]), _rgba(t["btn"])) >= need, (theme, "botao")


@pytest.mark.parametrize(("theme", "need"), [("dark", 3.0), ("light", 3.0), ("hc", 7.0)])
def test_chart_colors_are_distinguishable_from_their_background(theme, need):
    t = THEMES[theme]
    fig = _over(_rgba(t["fig"]), _over(_rgba(t["glass_strong"]), _rgba(t["bg2"])))
    for k in ("c1", "c2", "c3", "c4", "c5"):  # objetos graficos exigem 3:1 (WCAG 1.4.11)
        assert _ratio(_rgba(t[k]), fig) >= need, (theme, k)
    for k in ("c1", "c2", "c3"):  # texto escrito dentro dos segmentos da linha do tempo
        assert _ratio(_rgba(t["btn_text"]), _rgba(t[k])) >= (7.0 if theme == "hc" else 4.5), (
            theme,
            k,
        )


# ---------------------------------------------------------------------------------------------- numeros
def test_numbers_in_the_text_match_the_data(html):
    d = real_eda_data()
    text = re.sub(r"<[^>]+>", " ", html)
    assert fint(d.loans) in text and fint(d.defaults) in text and fpct(d.rate) in text
    f = d.profiles[d.profiles["feature"] == "fico_band"].set_index("bucket")
    lo, hi = f.loc["a <620", "default_rate"], f.loc["f >=780", "default_rate"]
    assert fpct(lo) in text and fpct(hi) in text and f"{lo / hi:.0f}x" in text
    fine = d.mix[d.mix["cell_definition"] == "fico_x_ltv_x_dti_x_taxa"].iloc[0]
    assert fpct(float(fine["expected_rate"])) in text and fpct(float(fine["actual_rate"])) in text
    rt = d.iv[d.iv["variavel"] == "rate_band"].iloc[0]
    assert fnum(rt["IV_agregado"]) in text and fnum(rt["IV_intra_vintage"]) in text
    v = d.vintages
    assert (
        fint(int(v[v["vintage"].between(2019, 2023)]["defaults"].sum())) in text
    )  # defaults do periodo de teste
    assert "1.219.050" in text and "13.269" in text  # numeros do relatorio real


def test_formatters_use_brazilian_conventions():
    assert fint(1219050) == "1.219.050" and fpct(0.0109) == "1,09%" and fnum(0.5291, 3) == "0,529"


def test_insights_template_quotes_numbers_that_match_the_report_data():
    """O texto escrito a mao nao pode divergir dos dados: cada numero-chave tem de bater com o relatorio real."""
    text = (
        Path(__file__).parents[1] / "docs" / "_templates" / "eda_insights.template.md"
    ).read_text(encoding="utf-8")
    d = real_eda_data()
    P = d.profiles.set_index(["feature", "bucket"])
    must = [
        fint(d.loans), fint(d.defaults), fpct(d.rate),
        fpct(P.loc[("fico_band", "a <620"), "default_rate"]), fpct(P.loc[("fico_band", "f >=780"), "default_rate"]),
        fpct(P.loc[("dti_band", "f >50"), "default_rate"]), fpct(P.loc[("ltv_band", "f >95"), "default_rate"]),
        fpct(P.loc[("dti_band", "z missing"), "default_rate"]),
    ]  # fmt: skip
    for m in must:
        assert m in text, m
    fine = d.mix[d.mix["cell_definition"] == "fico_x_ltv_x_dti_x_taxa"].iloc[0]
    assert (
        fpct(float(fine["excesso_residual"]), 0) in text
        and fpct(float(fine["actual_rate"])) in text
    )
    assert f"{int((d.iv['nivel'] == 'sem poder').sum())} informações" in text.replace(
        "Sete", "7"
    ).replace("sete", "7")


# --------------------------------------------------------------------------------- seguranca e graficos
def test_untrusted_text_is_escaped():
    ev = Evidence(
        "t",
        "c",
        bar_chart("x-1", ["a"], [0.1], fmt=fpct, title="<b>", desc="d"),
        ["h"],
        [["<img src=x onerror=alert(1)>"]],
    )
    ins = Insight(
        "x", "tag", "i", "<script>alert(1)</script>", "s", "k", "kl", "saw", "why", "todo", [ev]
    )
    out = render_dashboard(
        Dashboard(
            "T",
            "S",
            "L",
            [("1", "a", "")],
            [ins],
            [("D", "t", "x")],
            [("q", "a")],
            ["n"],
            [("t", "x")],
        )
    )
    assert "<script>alert(1)</script>" not in out and "<img src=x" not in out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in out


def test_bar_chart_draws_each_value_on_a_solid_background_and_the_reference_in_a_legend():
    s = bar_chart(
        "t-1",
        ["A", "B", "C"],
        [0.01, 0.02, 0.03],
        fmt=fpct,
        title="t",
        desc="d",
        ref=0.02,
        ref_label="média",
    )
    assert (
        s.count('class="bar c1"') == 3 and s.count('class="valbg"') == 3
    )  # fundo solido atras de cada numero
    assert (
        s.count('class="ref"') == 2 and "média" in s
    )  # linha de referencia + amostra na legenda do topo


def test_legends_wrap_instead_of_overlapping():
    names = [
        "Peso das dívidas na renda (DTI)",
        "Quanto foi financiado do imóvel (LTV)",
        "Nota de crédito (FICO)",
        "Seguro hipotecário (MI)",
    ]
    s = line_chart(
        "l-1", [1, 2, 3], [(n, [0.1, 0.2, 0.3]) for n in names], fmt=fnum, title="t", desc="d"
    )
    ys = sorted({float(y) for y in re.findall(r'<rect class="bar c\d" x="[\d.]+" y="([\d.]+)"', s)})
    assert len(ys) >= 2  # a legenda foi para uma segunda linha
    h = hbar_chart(
        "h-1",
        ["a"],
        [("Default em 24 meses", [0.01]), ("Default em qualquer momento", [0.02])],
        fmt=fpct,
        title="t",
        desc="d",
    )
    xs = [float(x) for x in re.findall(r'<rect class="bar c\d" x="([\d.]+)" y="6"', h)]
    assert xs == sorted(xs) and xs[1] - xs[0] > 150  # itens da legenda nao se sobrepoem


def test_missing_data_omits_only_the_affected_cards_and_says_so():
    d = real_eda_data()
    d.exclusion = d.exclusion[
        d.exclusion["bucket"] != "e >12"
    ]  # sem entrada tardia acima de 12 meses
    out = build_eda_dashboard(d)  # nao pode levantar excecao
    assert out.count("<template id=") == 11 and 'id="d-entrada"' not in out
    assert "Cartões omitidos por falta de dados nesta base: entrada tardia" in out
    assert (
        build_eda_dashboard(real_eda_data()).count("<template id=") == 12
    )  # com dados completos, nenhum e omitido
