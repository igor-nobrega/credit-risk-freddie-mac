"""Relatório de EDA (Fase 4) em linguagem simples + dashboard HTML. Uso: uv run poe eda-report

Saídas: docs/eda_report.md, docs/dashboard_eda.html, reports/tables/eda_*.csv, reports/figures/eda_*.png
Somente agregados (contagens por faixa): publicáveis. Alvo = target_24m (D-002, definição B).
Antes: uv run poe gold  e  uv run poe eda.
"""

import datetime as dt
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

from credit_risk import config
from credit_risk.dashboard import fint, fnum, fpct
from credit_risk.dashboard_eda import VAR_NAMES, build_eda_dashboard, label
from credit_risk.duck import connect
from credit_risk.eda_data import load_eda_data
from credit_risk.reportlib import read_manual

BASE_ERA, TEST_ERA = "2012-2017", "2022-2023"
MIN_CELL, MIN_POINT = (
    100,
    200,
)  # mapa de calor e gráfico de linhas ocultam pontos com poucos empréstimos (ruído)

con = connect(config.WAREHOUSE, read_only=True)
try:
    D = load_eda_data(con)
except Exception as e:  # noqa: BLE001
    print(
        "ERRO: as tabelas de EDA não existem ou estão desatualizadas (o relatório NÃO foi gerado)."
    )
    print(f"  detalhe: {type(e).__name__}: {str(e).splitlines()[0]}")
    print(
        "  Corrija com:  uv run poe gold   e depois:  uv run poe eda   (e então:  uv run poe eda-report)"
    )
    sys.exit(1)
con.close()

tables, figs = Path("reports/tables"), Path("reports/figures")
for d in (tables, figs, Path("docs")):
    d.mkdir(parents=True, exist_ok=True)

P, IV, V, X, M, H = D.profiles, D.iv, D.vintages, D.exclusion, D.mix, D.heat
pct = fpct


def n3(v):
    return fnum(v, 3)


def md(frame, headers=None, fmt=None) -> str:
    """Tabela Markdown. `headers` renomeia colunas (linguagem simples)."""
    fmt = fmt or {}
    cols = list(frame.columns)
    names = [(headers or {}).get(c, c) for c in cols]
    out = ["| " + " | ".join(names) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for i in range(len(frame)):
        out.append(
            "| "
            + " | ".join(
                fmt[c](frame[c].iloc[i]) if c in fmt else str(frame[c].iloc[i]) for c in cols
            )
            + " |"
        )
    return "\n".join(out)


# ---------- CSVs agregados --------------------------------------------------------------------------
P.round({"share": 6, "default_rate": 6, "lift": 4}).to_csv(
    tables / "eda_feature_pooled.csv", index=False, lineterminator="\n"
)
IV.round(5).to_csv(tables / "eda_iv.csv", index=False, lineterminator="\n")
M.round(8).to_csv(tables / "eda_mix_decomposition.csv", index=False, lineterminator="\n")
X.round(6).to_csv(tables / "eda_exclusion_check.csv", index=False, lineterminator="\n")
if H is not None:
    H.to_csv(tables / "eda_fico_ltv.csv", index=False, lineterminator="\n")

# ---------- figuras (PNG, usadas no .md) ------------------------------------------------------------
top = [v for v in IV["variavel"] if v != "property_state"][:6]
fig, axes = plt.subplots(2, 3, figsize=(13, 7))
for ax, v in zip(axes.ravel(), top, strict=False):
    d = P[P["feature"] == v].sort_values("bucket")
    ax.bar([label(b) for b in d["bucket"]], 100 * d["default_rate"], color="#4c72b0")
    ax.axhline(100 * D.rate, color="crimson", lw=1, ls="--")
    ax.set_title(VAR_NAMES.get(v, v), fontsize=9)
    ax.tick_params(axis="x", labelrotation=45, labelsize=7)
    ax.set_ylabel("default em 24 meses (%)", fontsize=8)
fig.suptitle(
    "Taxa de default em 24 meses por faixa (linha vermelha = média de todos os empréstimos)"
)
fig.tight_layout()
fig.savefig(figs / "eda_default_by_feature.png", dpi=150)
plt.close(fig)

eras_plot = [e for e in ("2004-2008", BASE_ERA, TEST_ERA) if H is not None and e in set(H["era"])]
if eras_plot:
    fig, axes = plt.subplots(1, len(eras_plot), figsize=(5.2 * len(eras_plot), 4.6), squeeze=False)
    fb, lb = sorted(H["fico_band"].unique()), sorted(H["ltv_band"].unique())
    mats, vmax = {}, 0.0
    for e in eras_plot:
        d = H[H["era"] == e].pivot_table(
            index="fico_band", columns="ltv_band", values=["n_loans", "n_defaults"], aggfunc="sum"
        )
        rate = (d["n_defaults"] / d["n_loans"]).reindex(index=fb, columns=lb) * 100
        mats[e] = rate.where(d["n_loans"].reindex(index=fb, columns=lb) >= MIN_CELL)
        if mats[e].notna().any().any():
            vmax = max(vmax, float(np.nanmax(mats[e].to_numpy(float))))
    for ax, e in zip(axes.ravel(), eras_plot, strict=False):
        m = mats[e]
        cmap = plt.get_cmap("YlOrRd").copy()
        cmap.set_bad("lightgrey")
        ax.imshow(
            np.ma.masked_invalid(m.to_numpy(float)),
            cmap=cmap,
            vmin=0,
            vmax=max(vmax, 1e-9),
            aspect="auto",
        )
        ax.set_xticks(range(len(lb)), [label(x, "%") for x in lb], fontsize=7, rotation=45)
        ax.set_yticks(range(len(fb)), [label(x) for x in fb], fontsize=7)
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                if not np.isnan(m.iat[i, j]):
                    ax.text(
                        j,
                        i,
                        f"{m.iat[i, j]:.1f}".replace(".", ","),
                        ha="center",
                        va="center",
                        fontsize=6,
                    )
        ax.set_title(f"Safras {e}", fontsize=9)
        ax.set_xlabel("Quanto foi financiado do imóvel (LTV)")
        ax.set_ylabel("Nota de crédito (FICO)")
    fig.suptitle(
        f"Default em 24 meses (%) por nota de crédito e financiamento (cinza = menos de {MIN_CELL} empréstimos)"
    )
    fig.tight_layout()
    fig.savefig(figs / "eda_fico_ltv_heatmap.png", dpi=150)
    plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
if D.mix_by_vintage is not None:
    for ind, g in D.mix_by_vintage.groupby("indicador"):
        axes[0].plot(g["vintage_year"], 100 * g["share"], marker="o", ms=3, label=ind)
axes[0].set_title("Perfil dos empréstimos por ano (% do total)")
if axes[0].lines:
    axes[0].legend(fontsize=8)
if D.fico_vintage is not None:
    fv = D.fico_vintage
    for grupo, g in fv[fv["n_loans"] >= MIN_POINT].groupby("grupo"):
        g = g.sort_values("vintage_year")
        axes[1].plot(g["vintage_year"], 100 * g["rate"], marker="o", ms=3, label=grupo)
axes[1].set_title(
    "Default em 24 meses por ano e faixa de nota\n(pontos com menos de 200 empréstimos omitidos)",
    fontsize=10,
)
if axes[1].lines:
    axes[1].legend(fontsize=8)
for ax in axes:
    ax.grid(alpha=0.3)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("Ano de concessão")
    ax.set_ylim(bottom=0)
fig.tight_layout()
fig.savefig(figs / "eda_vintage_mix_vs_risk.png", dpi=150)
plt.close(fig)

# ---------- documento em linguagem simples ------------------------------------------------------------
iv_tab = IV.assign(variavel=IV["variavel"].map(lambda v: VAR_NAMES.get(v, v)))[
    ["variavel", "IV_agregado", "IV_intra_vintage", "nivel", "estabilidade"]
]
fine = M[M["cell_definition"] == "fico_x_ltv_x_dti_x_taxa"].iloc[0] if len(M) else None


def prof(feature: str):
    d = P[P["feature"] == feature].sort_values("bucket")
    return d.assign(faixa=d["bucket"].map(label))[
        ["faixa", "n_loans", "n_defaults", "default_rate", "lift"]
    ]


prof_h = {
    "faixa": "Faixa",
    "n_loans": "Empréstimos",
    "n_defaults": "Defaults",
    "default_rate": "Taxa de default",
    "lift": "Vezes a média",
}
prof_f = {
    "n_loans": fint,
    "n_defaults": fint,
    "default_rate": pct,
    "lift": lambda v: fnum(v, 1) + "x",
}
x_age = X[X["check_name"] == "first_row_age"].sort_values("bucket")
x_pay = X[X["check_name"] == "first_payment_months"].sort_values("bucket")
x_h = {
    "bucket": "Grupo",
    "n_loans": "Empréstimos",
    "pct_dos_loans": "% do total",
    "taxa_24m": "Default em 24 meses",
    "taxa_alguma_vez": "Default em qualquer momento",
}
x_f = {"n_loans": fint, "pct_dos_loans": pct, "taxa_24m": pct, "taxa_alguma_vez": pct}
vt = V.assign(sem=V["pct_sem_valuation"]).rename(
    columns={
        "vintage": "Ano",
        "loans": "Empréstimos",
        "sem": "Sem a informação",
        "rate": "Default em 24 meses",
    }
)


def part(a: int, b: int):
    s = V[V["vintage"].between(a, b)]
    return (
        int(s["loans"].sum()),
        int(s["defaults"].sum()),
        float(s["defaults"].sum() / s["loans"].sum()),
    )


tr, va, te = part(1999, 2014), part(2015, 2018), part(2019, 2023)
split = [
    ["Treino", "1999–2014", fint(tr[0]), fint(tr[1]), pct(tr[2])],
    ["Validação", "2015–2018", fint(va[0]), fint(va[1]), pct(va[2])],
    ["Teste", "2019–2023", fint(te[0]), fint(te[1]), pct(te[2])],
]
split_md = "\n".join(
    [
        "| Período | Anos | Empréstimos | Defaults | Taxa de default |",
        "|---|---|---|---|---|",
        *["| " + " | ".join(r) + " |" for r in split],
    ]
)
worst = V.loc[V["rate"].idxmax()]
crisis_share = float(V[V["vintage"].between(2006, 2008)]["defaults"].sum() / V["defaults"].sum())
_f = P[P["feature"] == "fico_band"].set_index("bucket")["default_rate"]
fico_line = (
    f"- A **nota de crédito (FICO)** é o sinal mais forte: o risco é cerca de {_f['a <620'] / _f['f >=780']:.0f} vezes maior na pior faixa que na melhor."
    if {"a <620", "f >=780"} <= set(_f.index) and _f["f >=780"] > 0
    else "- A **nota de crédito (FICO)** é o sinal mais forte para separar bons e maus pagadores."
)

doc = [
    "<!-- layout: eda-report v7 -->",
    "# Relatório de EDA: o que os dados mostram sobre quem deixa de pagar",
    f"\n*Gerado em {dt.datetime.now():%d/%m/%Y %H:%M} por `uv run poe eda-report`. Só números agregados.* "
    "**Versão interativa, com gráficos e explicações:** [`dashboard_eda.html`](dashboard_eda.html) (abra no navegador).\n",
    "## Em 1 minuto",
    f"- Analisamos **{fint(D.loans)} empréstimos imobiliários** dos EUA, concedidos de {int(V['vintage'].min())} a {int(V['vintage'].max())}. "
    f"**{fint(D.defaults)}** deles ({pct(D.rate)}) entraram em *default* (deixaram de pagar de forma grave) nos primeiros 24 meses.",
    fico_line,
    f"- O pior ano foi **{int(worst['vintage'])}** ({pct(float(worst['rate']))}). Três anos (2006–2008) concentram {pct(crisis_share, 0)} dos defaults.",
    "- **2022–2023** tiveram mais defaults do que o perfil dos clientes explica. A causa ainda é desconhecida.",
    "- Uma informação (método de avaliação do imóvel) funciona como **relógio**: só existe a partir de 2020. Ela fica fora do modelo.",
    "- Divisão para testar o modelo: **treino 1999–2014** (com a crise financeira), **validação 2015–2018** e **teste 2019–2023** (com a pandemia).",
    "\n## Como ler os termos",
    "| Termo | O que quer dizer |",
    "|---|---|",
    "| **Default** | Deixar de pagar de forma grave: 3 meses ou mais de atraso, ou perda registrada. Não contamos atrasos protegidos por pausa de pagamento, desastre ou adiamento autorizado. |",
    "| **Safra (ano)** | O ano em que o empréstimo foi concedido. |",
    "| **FICO** | Nota de crédito de 300 a 850. Quanto maior, melhor o histórico de pagamentos. |",
    "| **DTI** | Quanto da renda vai para pagar dívidas. |",
    "| **LTV** | Quanto do valor do imóvel foi financiado. 80% = entrada de 20%. |",
    "| **Poder de separação (IV)** | Quanto uma informação ajuda a separar quem paga em dia de quem não paga. Abaixo de 0,02: não ajuda; 0,02–0,1: pouco; 0,1–0,3: moderado; 0,3–0,5: forte; acima de 0,5: muito forte. |",
    "| **IV dentro do ano** | O mesmo cálculo feito ano a ano. Evita confundir 'a informação ajuda' com 'a informação só mostra o ano'. |",
    "\n## 1. Quais informações ajudam a separar bons e maus pagadores?",
    "Cada informação recebe uma nota de poder. Mostramos duas: misturando todos os anos e **dentro de cada ano**. "
    "Quando a segunda é bem menor, parte do poder aparente era só o ano. Ambas já descontam o ruído de amostra.\n",
    md(
        iv_tab,
        {
            "variavel": "Informação",
            "IV_agregado": "Poder (todos os anos)",
            "IV_intra_vintage": "Poder (dentro do ano)",
            "nivel": "Nível",
            "estabilidade": "Em todas as épocas?",
        },
        {"IV_agregado": n3, "IV_intra_vintage": n3},
    ),
    "\n![Default por faixa](../reports/figures/eda_default_by_feature.png)\n",
    "## 2. Como o risco muda com as informações mais fortes",
    "### Nota de crédito (FICO)",
    md(prof("fico_band"), prof_h, prof_f),
    "\n### Peso das dívidas na renda (DTI)",
    md(prof("dti_band"), prof_h, prof_f),
    "\n### Quanto foi financiado do imóvel (LTV)",
    md(prof("ltv_band"), prof_h, prof_f),
    "\n### Taxa de juros",
    md(prof("rate_band"), prof_h, prof_f),
    "\n## 3. Nota de crédito e financiamento, época por época\n",
    "![Nota e financiamento por época](../reports/figures/eda_fico_ltv_heatmap.png)\n",
    "## 4. Por que 2022–2023 tiveram mais defaults?",
    "Comparamos 2022–2023 com 2012–2017 **dando aos clientes de hoje o mesmo risco por perfil que os de antes tinham**. "
    "Se o aumento viesse só de clientes mais arriscados, a taxa esperada seria próxima da observada.\n",
    md(
        M[
            ["cell_definition", "base_rate", "expected_rate", "actual_rate", "excesso_residual"]
        ].assign(
            cell_definition=lambda d: (
                d["cell_definition"].str.replace("_x_", " + ").str.replace("_", " ")
            )
        ),
        {
            "cell_definition": "Perfil considerado",
            "base_rate": "Referência 2012–2017",
            "expected_rate": "Esperado em 2022–2023",
            "actual_rate": "Observado em 2022–2023",
            "excesso_residual": "Parte do aumento NÃO explicada",
        },
        {
            "base_rate": pct,
            "expected_rate": pct,
            "actual_rate": pct,
            "excesso_residual": lambda v: pct(v, 0),
        },
    )
    if len(M)
    else "_(sem dados)_",
]
if fine is not None:
    doc.append(
        f"\n**Conclusão:** mesmo considerando nota, financiamento, dívida e juros ao mesmo tempo, **{pct(float(fine['excesso_residual']), 0)} do aumento "
        f"(+{fnum(100 * float(fine['actual_rate'] - fine['base_rate']))} ponto percentual) continua sem explicação**. Não é o perfil dos clientes. "
        "Hipóteses: custos de moradia e juros altos, pausas de pagamento não marcadas, ou o fato de as safras novas terem só 24 meses de história.\n"
    )
doc += [
    "![Perfil e risco por ano](../reports/figures/eda_vintage_mix_vs_risk.png)\n",
    "## 5. Uma informação que funciona como relógio",
    "O método de avaliação do imóvel está em branco até 2016 e passa a existir a partir de 2020. Se o modelo a usasse, aprenderia "
    "'é um empréstimo recente', e não 'é um empréstimo arriscado'.\n",
    md(
        vt[["Ano", "Empréstimos", "Sem a informação", "Default em 24 meses"]],
        None,
        {"Empréstimos": fint, "Sem a informação": lambda v: pct(v, 1), "Default em 24 meses": pct},
    ),
    "\n## 6. Empréstimos que entram tarde na base, e primeiro pagamento fora do padrão",
    "### Tempo até o empréstimo aparecer na base",
    "Quem só aparece depois de 12 meses mostra default baixo em 24 meses, mas risco normal ao longo da vida: o começo dele não foi visto. "
    "Um default grave não acontece antes do 3º ou 4º mês, então **retiramos do treino quem entra depois do 3º mês**.\n",
    md(
        x_age[["bucket", "n_loans", "pct_dos_loans", "taxa_24m", "taxa_alguma_vez"]].assign(
            bucket=lambda d: d["bucket"].map(
                {
                    "a <=0": "entra com 0 meses",
                    "b 1": "1 mês",
                    "c 2-3": "2 a 3 meses",
                    "d 4-12": "4 a 12 meses",
                    "e >12": "mais de 12 meses",
                }
            )
        ),
        x_h,
        x_f,
    ),
    "\n### Prazo até o primeiro pagamento",
    "Os de primeiro pagamento fora do padrão têm risco parecido com os demais: excluí-los não distorce o resultado.\n",
    md(
        x_pay[["bucket", "n_loans", "pct_dos_loans", "taxa_24m", "taxa_alguma_vez"]].assign(
            bucket=lambda d: d["bucket"].map(
                {"a 0-5": "0 a 5 meses (normal)", "b 6-8": "6 a 8 meses", "c >8": "mais de 8 meses"}
            )
        ),
        x_h,
        x_f,
    ),
    "\n## 7. Como vamos testar o modelo",
    "Ele aprende com o passado e é testado em anos que nunca viu. Uma crise (2007–2008) fica no treino e outra (pandemia) no teste.\n",
    split_md,
    "\n## 8. Conclusões da análise",
    read_manual(
        "docs/eda_insights.md",
        "_(a preencher: crie `docs/eda_insights.md` com suas conclusões em linguagem simples; ele será incluído aqui a cada execução)_",
    ),
]
Path("docs/eda_report.md").write_text(
    "\n".join(doc).rstrip("\n") + "\n", encoding="utf-8", newline="\n"
)

# ---------- dashboard HTML (um único arquivo, offline) ------------------------------------------------
Path("docs/dashboard_eda.html").write_text(build_eda_dashboard(D), encoding="utf-8", newline="\n")
print(
    "OK: docs/eda_report.md + docs/dashboard_eda.html + reports/tables/eda_*.csv + reports/figures/eda_*.png"
)
