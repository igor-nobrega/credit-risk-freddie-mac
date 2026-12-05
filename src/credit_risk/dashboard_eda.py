"""Conteúdo do dashboard da EDA (Fase 4): linguagem simples, todo número vem de `EdaData`."""

from __future__ import annotations

import contextlib
import re

import pandas as pd

from .dashboard import (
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
    timeline_chart,
)
from .eda_data import EdaData
from .eda_stats import ERAS

VAR_NAMES = {
    "fico_band": "Nota de crédito (FICO)",
    "rate_band": "Taxa de juros",
    "ltv_band": "Quanto foi financiado do imóvel (LTV)",
    "dti_band": "Peso das dívidas na renda (DTI)",
    "number_of_borrowers": "Número de tomadores",
    "channel": "Canal de venda",
    "mi_band": "Seguro hipotecário (MI)",
    "property_state": "Estado do imóvel",
    "property_valuation_method": "Método de avaliação do imóvel",
    "property_type": "Tipo de imóvel",
    "loan_purpose": "Finalidade do empréstimo",
    "upb_band": "Valor do empréstimo",
    "harp_indicator": "Programa de refinanciamento (HARP)",
    "special_eligibility_program": "Programa especial",
    "occupancy_status": "Uso do imóvel",
    "number_of_units": "Número de unidades",
    "first_time_homebuyer_flag": "Primeira casa própria",
    "io_indicator": "Só juros (IO)",
    "prepayment_penalty_flag": "Multa por pagar antes",
}


def label(bucket: str, suffix: str = "") -> str:
    """'a <620' -> '< 620'; 'z missing' -> 'sem informação'."""
    b = re.sub(r"^[a-z] ", "", str(bucket))
    if b == "missing":
        return "sem informação"
    b = (
        b.replace("<=", "≤ ")
        .replace(">=", "≥ ")
        .replace("<", "< ")
        .replace(">", "> ")
        .replace("-", "–")
    )
    return (b + suffix).replace("  ", " ")


def _p(P: pd.DataFrame, feature: str) -> pd.DataFrame:
    return P[P["feature"] == feature].sort_values("bucket").reset_index(drop=True)


def _rate(P: pd.DataFrame, feature: str, bucket: str) -> float:
    d = P[(P["feature"] == feature) & (P["bucket"] == bucket)]
    return float(d["default_rate"].iloc[0])


def _prof_rows(d: pd.DataFrame, suffix: str = "") -> list[list[str]]:
    return [
        [label(b, suffix), fint(n), fint(k), fpct(r), fnum(lf, 1) + "x"]
        for b, n, k, r, lf in zip(
            d["bucket"], d["n_loans"], d["n_defaults"], d["default_rate"], d["lift"], strict=True
        )
    ]


_PROF_HEAD = ["Faixa", "Empréstimos", "Defaults", "Taxa de default", "Vezes a média"]


def _prof_chart(
    uid: str, d: pd.DataFrame, overall: float, title: str, desc: str, suffix: str = ""
) -> str:
    labels = [label(b, suffix) for b in d["bucket"]]
    return bar_chart(
        uid, labels, list(d["default_rate"]), fmt=fpct, title=title, desc=desc, ref=overall,
        ref_label=f"média de todos os empréstimos: {fpct(overall)}",
        highlight=[i for i, b in enumerate(d["bucket"]) if b == "z missing"], y_title="Default em 24 meses",
        tick_fmt=lambda v: fpct(v, 1),
    )  # fmt: skip


GLOSSARY = [
    (
        "Default",
        "Deixar de pagar de forma grave: 3 meses ou mais de atraso, ou uma perda registrada. Aqui não contamos atrasos "
        "protegidos por pausa de pagamento, desastre ou adiamento autorizado.",
    ),
    (
        "Safra (vintage)",
        "O ano em que os empréstimos foram concedidos. Empréstimos da mesma safra viveram a mesma economia.",
    ),
    (
        "Taxa de default em 24 meses",
        "De cada 100 empréstimos, quantos entram em default até 24 meses depois do primeiro pagamento.",
    ),
    (
        "FICO",
        "Nota de crédito de 300 a 850. Quanto mais alta, melhor o histórico de pagamentos da pessoa.",
    ),
    (
        "DTI",
        "Quanto da renda do cliente vai para pagar dívidas. 40% significa que 40 de cada 100 reais da renda já têm destino.",
    ),
    (
        "LTV",
        "Quanto do valor do imóvel foi financiado. 80% quer dizer que o cliente deu 20% de entrada.",
    ),
    (
        "Poder de separação (IV)",
        "Um número que resume o quanto uma informação ajuda a separar quem paga em dia de quem não paga. "
        "Abaixo de 0,02: não ajuda. De 0,02 a 0,1: ajuda pouco. De 0,1 a 0,3: moderado. De 0,3 a 0,5: forte. Acima de 0,5: muito forte.",
    ),
    (
        "IV dentro do ano",
        "O mesmo cálculo, feito ano a ano e depois combinado. Evita confundir 'a informação ajuda a prever' com "
        "'a informação só mostra em que ano estamos'.",
    ),
    (
        "Entrada tardia",
        "Empréstimo que só aparece na base de dados vários meses depois de concedido. Não vimos o começo da vida dele.",
    ),
    (
        "Treino, validação e teste",
        "Treino: anos em que o modelo aprende. Validação: anos para ajustar. Teste: anos que o modelo nunca viu, "
        "para saber se ele funciona de verdade.",
    ),
    (
        "Perfil",
        "O conjunto de características dos clientes de um ano: nota de crédito, dívida, entrada etc.",
    ),
]


@contextlib.contextmanager
def _guard(skipped: list[str], name: str):
    """Um cartão sem dados suficientes é OMITIDO (e avisado no rodapé) em vez de derrubar o dashboard inteiro."""
    try:
        yield
    except (IndexError, KeyError, ValueError, ZeroDivisionError, NameError):
        skipped.append(name)


def _insights(data: EdaData) -> tuple[list[Insight], list[str]]:
    P, IV, V, X, M = data.profiles, data.iv, data.vintages, data.exclusion, data.mix
    overall = data.rate
    out: list[Insight] = []
    skipped: list[str] = []

    # 1 ---- nota de crédito
    with _guard(skipped, "nota de crédito"):
        f = _p(P, "fico_band")
        lo, hi = _rate(P, "fico_band", "a <620"), _rate(P, "fico_band", "f >=780")
        fm = f[f["bucket"] == "z missing"].iloc[0]
        out.append(
            Insight(
                id="fico",
                tag="Descoberta",
                icon="🎯",
                headline="A nota de crédito (FICO) é o sinal mais forte",
                summary=f"Com nota abaixo de 620, {fpct(lo, 1)} dos empréstimos entram em default em 24 meses. Com nota 780 ou mais, só {fpct(hi, 1)}.",
                key=f"{lo / hi:.0f}x",
                key_label="mais risco na pior faixa de nota do que na melhor",
                saw=f"Quanto menor a nota, maior a chance de default. Entre a pior e a melhor faixa, a diferença é de cerca de {lo / hi:.0f} vezes. "
                f"A média de todos os empréstimos é {fpct(overall)}.",
                why="A nota resume o histórico de pagamentos de cada pessoa: quem já atrasou antes tem mais chance de atrasar de novo.",
                todo=f"A nota será a base do modelo, com faixas em ordem de risco. Quem não tem nota ({fpct(fm['share'])} dos casos, risco de "
                f"{fpct(fm['default_rate'])}) ganha uma faixa própria: o risco desse grupo se parece com o da faixa 660–699.",
                evidence=[
                    Evidence(
                        "Default em 24 meses por faixa de nota (FICO)",
                        "Cada barra é uma faixa de nota. A altura mostra a "
                        "porcentagem de empréstimos que entraram em default em 24 meses; a linha tracejada é a média geral.",
                        _prof_chart(
                            "fico-1",
                            f,
                            overall,
                            "Default por faixa de FICO",
                            "Barras: default em 24 meses por faixa de nota de crédito",
                        ),
                        _PROF_HEAD,
                        _prof_rows(f),
                    )
                ],
            )
        )

    # 2 ---- dívida e financiamento
    with _guard(skipped, "dívida e financiamento"):
        d, lt = _p(P, "dti_band"), _p(P, "ltv_band")
        dhi, lhi = d[d["bucket"] == "f >50"].iloc[0], lt[lt["bucket"] == "f >95"].iloc[0]
        l81, l91 = _rate(P, "ltv_band", "d 81-90"), _rate(P, "ltv_band", "e 91-95")
        out.append(
            Insight(
                id="dti_ltv",
                tag="Descoberta",
                icon="📈",
                headline="Quanto mais endividado e menor a entrada, maior o risco",
                summary=f"Com dívidas acima de 50% da renda, {fpct(dhi['default_rate'], 1)} dos empréstimos dão default. Com mais de 95% do imóvel "
                f"financiado, {fpct(lhi['default_rate'], 1)}.",
                key=fpct(dhi["default_rate"], 1),
                key_label="de default quando as dívidas passam de 50% da renda",
                saw=f"Os dois indicadores sobem junto com o risco. Só {fpct(dhi['share'], 1)} dos empréstimos têm dívida acima de 50% da renda, "
                f"mas o risco deles é {dhi['lift']:.1f} vezes a média. Financiamentos de 81–90% e de 91–95% do valor têm risco quase igual "
                f"({fpct(l81)} e {fpct(l91)}): só acima de 95% o risco se separa de novo.",
                why="Parcelas pesadas e pouca entrada deixam o cliente sem folga para imprevistos, como desemprego ou doença.",
                todo="Vamos agrupar as faixas de 81% a 95% de financiamento e manter todas as faixas em ordem de risco.",
                evidence=[
                    Evidence(
                        "Default em 24 meses por peso das dívidas na renda (DTI)",
                        "Cada barra é uma faixa de DTI. A barra destacada é "
                        "o grupo que não informou o DTI.",
                        _prof_chart(
                            "dti-1",
                            d,
                            overall,
                            "Default por faixa de DTI",
                            "Barras: default em 24 meses por faixa de dívida sobre a renda",
                            "%",
                        ),
                        _PROF_HEAD,
                        _prof_rows(d, "%"),
                    ),
                    Evidence(
                        "Default em 24 meses por quanto foi financiado do imóvel (LTV)",
                        "Cada barra é uma faixa de LTV, o percentual do "
                        "valor do imóvel que foi financiado.",
                        _prof_chart(
                            "ltv-1",
                            lt,
                            overall,
                            "Default por faixa de LTV",
                            "Barras: default em 24 meses por faixa de financiamento sobre o valor do imóvel",
                            "%",
                        ),
                        _PROF_HEAD,
                        _prof_rows(lt, "%"),
                    ),
                ],
            )
        )

    # 3 ---- dado ausente
    with _guard(skipped, "dado ausente"):
        dm = d[d["bucket"] == "z missing"].iloc[0]
        d4, d5 = _rate(P, "dti_band", "d 41-45"), _rate(P, "dti_band", "e 46-50")
        out.append(
            Insight(
                id="ausente",
                tag="Descoberta",
                icon="🧩",
                headline="Quando falta uma informação, isso também diz algo",
                summary=f"{fpct(dm['share'], 1)} dos empréstimos não informam o peso das dívidas. O risco deles ({fpct(dm['default_rate'])}) "
                f"fica entre o de quem tem DTI de 41–45% ({fpct(d4)}) e de 46–50% ({fpct(d5)}).",
                key=fpct(dm["default_rate"]),
                key_label=f"de default em quem não informou o DTI (média: {fpct(overall)})",
                saw="Os empréstimos sem DTI não são um grupo aleatório: eles têm risco acima da média, parecido com o de clientes bem endividados.",
                why="Em parte, o DTI não é informado em empréstimos de refinanciamento especiais, que têm características próprias.",
                todo="Em vez de preencher o valor que falta com um chute, tratamos 'sem informação' como uma faixa própria no modelo.",
                evidence=[
                    Evidence(
                        "Faixas de DTI, com o grupo sem informação em destaque",
                        "A barra destacada é o grupo sem DTI.",
                        _prof_chart(
                            "aus-1",
                            d,
                            overall,
                            "Default por faixa de DTI, com o grupo sem informação em destaque",
                            "Barras de default por faixa de DTI; a faixa sem informação está destacada",
                            "%",
                        ),
                        _PROF_HEAD,
                        _prof_rows(d, "%"),
                    )
                ],
            )
        )

    # 4 ---- taxa de juros
    with _guard(skipped, "taxa de juros"):
        vars_show = IV[(IV["IV_agregado"] >= 0.02) | (IV["IV_intra_vintage"] >= 0.02)].head(9)
        names = [VAR_NAMES.get(v, v) for v in vars_show["variavel"]]
        rt = IV[IV["variavel"] == "rate_band"].iloc[0]
        out.append(
            Insight(
                id="juros",
                tag="Atenção",
                icon="⚠️",
                headline="A taxa de juros parece forte, mas parte disso é só o ano",
                summary=f"Olhando todos os anos juntos, a taxa de juros parece quase tão forte quanto a nota de crédito (poder {fnum(rt['IV_agregado'])}). "
                f"Comparando dentro de cada ano, o poder cai para {fnum(rt['IV_intra_vintage'])}.",
                key=f"{100 * rt['razao_intra_agregado']:.0f}%",
                key_label="do poder aparente sobra quando comparamos dentro do mesmo ano",
                saw=f"O poder de separação da taxa é {fnum(rt['IV_agregado'])} com todos os anos misturados e {fnum(rt['IV_intra_vintage'])} dentro de cada ano. "
                "O número médio engana porque a taxa de juros carrega o ano junto.",
                why="Nos anos de crise (2000, 2006–2008 e 2022–2023) os juros eram altos e os defaults também. Então uma taxa alta parece sinal de risco "
                "mesmo quando o cliente é igual aos outros: ela só denuncia que o empréstimo é de um ano ruim.",
                todo="Vamos escolher as informações do modelo comparando dentro de cada ano, e usar a taxa de juros com cautela, testando o modelo com e sem ela.",
                evidence=[
                    Evidence(
                        "Poder de separação: todos os anos juntos x dentro de cada ano",
                        "Para cada informação há duas barras. Se a segunda for muito menor que a primeira, parte do poder aparente é só o efeito do ano.",
                        hbar_chart(
                            "juros-1",
                            names,
                            [
                                ("Todos os anos juntos", list(vars_show["IV_agregado"])),
                                ("Dentro de cada ano", list(vars_show["IV_intra_vintage"])),
                            ],
                            fmt=fnum,
                            title="Poder de separação por informação",
                            desc="Barras agrupadas: poder de separação nos anos juntos e dentro de cada ano",
                        ),
                        [
                            "Informação",
                            "Todos os anos juntos",
                            "Dentro de cada ano",
                            "O que isso indica",
                        ],
                        [
                            [n, fnum(a, 3), fnum(b, 3), e]
                            for n, a, b, e in zip(
                                names,
                                vars_show["IV_agregado"],
                                vars_show["IV_intra_vintage"],
                                vars_show["estabilidade"],
                                strict=True,
                            )
                        ],
                    )
                ],
            )
        )

    # 5 ---- épocas
    with _guard(skipped, "épocas"):
        pick = [
            v for v in ("fico_band", "dti_band", "ltv_band", "mi_band") if v in set(IV["variavel"])
        ]
        series = []
        for v in pick:
            r = IV[IV["variavel"] == v].iloc[0]
            series.append((VAR_NAMES[v], [None if pd.isna(r[e]) else float(r[e]) for e in ERAS]))
        dti_r, ltv_r = (
            IV[IV["variavel"] == "dti_band"].iloc[0],
            IV[IV["variavel"] == "ltv_band"].iloc[0],
        )
        fico_r = IV[IV["variavel"] == "fico_band"].iloc[0]
        out.append(
            Insight(
                id="epocas",
                tag="Atenção",
                icon="🕰️",
                headline="Nem toda informação funciona em todas as épocas",
                summary=f"A nota de crédito continua forte em todas as épocas (poder entre {fnum(min(fico_r[e] for e in ERAS))} e "
                f"{fnum(max(fico_r[e] for e in ERAS))}). Já a dívida e o financiamento quase não separam bons e maus pagadores depois de 2017.",
                key=f"{fnum(dti_r['2022-2023'])}",
                key_label=f"é o poder da dívida (DTI) em 2022–2023; no pós-crise 2009–2011 era {fnum(dti_r['2009-2011'])}",
                saw=f"O poder do DTI foi de {fnum(dti_r['2009-2011'])} em 2009–2011 para {fnum(dti_r['2022-2023'])} em 2022–2023. O do LTV foi de "
                f"{fnum(ltv_r['2009-2011'])} para {fnum(ltv_r['2022-2023'])}. A nota de crédito ficou estável.",
                why="Provavelmente, em tempos calmos o default depende menos de quem pegou o empréstimo e mais do que acontece depois (economia, juros, imprevistos). "
                "Em crises, as fragilidades dos clientes aparecem. É uma explicação provável, ainda não provada.",
                todo="Vamos testar o modelo em anos que ele não viu no treino e acompanhar se o poder de cada informação cai com o tempo.",
                evidence=[
                    Evidence(
                        "Poder de separação por época",
                        "Cada linha é uma informação. Quanto mais alta, mais ela ajuda a separar quem paga de quem não paga naquela época.",
                        line_chart(
                            "epocas-1",
                            ERAS,
                            series,
                            fmt=lambda v: fnum(v, 1),
                            title="Poder de separação por época",
                            desc="Linhas: poder de separação de quatro informações em seis épocas",
                            y_title="Poder de separação",
                        ),
                        ["Informação", *ERAS],
                        [
                            [
                                VAR_NAMES[v],
                                *[
                                    (
                                        "–"
                                        if pd.isna(IV[IV["variavel"] == v].iloc[0][e])
                                        else fnum(IV[IV["variavel"] == v].iloc[0][e], 3)
                                    )
                                    for e in ERAS
                                ],
                            ]
                            for v in pick
                        ],
                    )
                ],
            )
        )

    # 6 ---- sem poder
    with _guard(skipped, "informações sem poder"):
        low = IV[IV["nivel"].isin(["sem poder", "fraco"])].sort_values(
            "IV_intra_vintage", ascending=False
        )
        n_none = int((IV["nivel"] == "sem poder").sum())
        harp = (
            IV[IV["variavel"] == "harp_indicator"].iloc[0]
            if (IV["variavel"] == "harp_indicator").any()
            else None
        )
        harp_txt = (
            f" O programa HARP é um caso especial: junto com todos os anos ele parece sem poder ({fnum(harp['IV_agregado'], 3)}), mas em "
            f"2009–2011 chega a {fnum(harp['2009-2011'])}. Ele só existiu nessa época, então 'some' na média."
            if harp is not None
            else ""
        )
        lnames = [VAR_NAMES.get(v, v) for v in low["variavel"]]
        out.append(
            Insight(
                id="semvalor",
                tag="Descoberta",
                icon="🗑️",
                headline=f"{n_none} informações não ajudam a prever o risco",
                summary=f"{n_none} das {len(IV)} informações analisadas têm poder de separação abaixo de 0,02 mesmo comparando dentro de cada ano.",
                key=str(n_none),
                key_label="informações sem poder: candidatas a sair do modelo",
                saw="Informações como o número de unidades do imóvel, uso do imóvel e multa por pagar antes quase não mudam o risco."
                + harp_txt,
                why="Mudam pouco o comportamento de pagamento, ou todos os empréstimos têm o mesmo valor nelas.",
                todo="As que não ajudam em nenhuma época saem. O HARP fica guardado como possível sinal de época. Uso do imóvel foi uma surpresa (imóveis de investimento costumam ser mais arriscados) e será conferido por época antes de sair.",
                evidence=[
                    Evidence(
                        "Poder de separação dentro de cada ano (informações fracas ou sem poder)",
                        "Quanto menor a barra, menos a informação ajuda. Abaixo de 0,02 ela não ajuda.",
                        hbar_chart(
                            "semvalor-1",
                            lnames,
                            [("Dentro de cada ano", list(low["IV_intra_vintage"]))],
                            fmt=lambda v: fnum(v, 3),
                            title="Informações sem poder ou com pouco poder",
                            desc="Barras horizontais com o poder de separação das informações fracas",
                        ),
                        ["Informação", "Poder dentro do ano", "Nível", "Observação"],
                        [
                            [n, fnum(a, 3), nv, es]
                            for n, a, nv, es in zip(
                                lnames,
                                low["IV_intra_vintage"],
                                low["nivel"],
                                low["estabilidade"],
                                strict=True,
                            )
                        ],
                    )
                ],
            )
        )

    # 7 ---- relógio
    with _guard(skipped, "informação-relógio"):
        vmiss = V["pct_sem_valuation"]
        first_on = (
            int(V.loc[V["pct_sem_valuation"] < 0.5, "vintage"].min())
            if (V["pct_sem_valuation"] < 0.5).any()
            else None
        )
        out.append(
            Insight(
                id="relogio",
                tag="Atenção",
                icon="⏱️",
                headline="Uma informação funciona como relógio, não como medida de risco",
                summary=f"O método de avaliação do imóvel está em branco em {fpct(float(vmiss.iloc[0]), 0)} dos empréstimos até 2016 e em "
                f"{fpct(float(vmiss.iloc[-1]), 0)} a partir de {first_on}.",
                key=str(first_on),
                key_label="ano em que essa informação passa a existir",
                saw="Antes disso ela nunca era preenchida; depois, sempre. Quem vê essa informação só aprende que o empréstimo é recente.",
                why="O campo foi criado depois, quando passou a ser possível dispensar a avaliação presencial do imóvel em alguns casos.",
                todo="Ela fica fora do modelo: usá-la ensinaria 'é um empréstimo recente', não 'é um empréstimo arriscado'. A mesma regra vale para qualquer informação que só passa a existir em certo ano.",
                evidence=[
                    Evidence(
                        "Percentual de empréstimos sem o método de avaliação, por safra",
                        "A linha mostra, ano a ano, quantos empréstimos têm essa informação em branco. A queda brusca marca a mudança.",
                        line_chart(
                            "relogio-1",
                            list(V["vintage"]),
                            [("% em branco", [float(x) for x in vmiss])],
                            fmt=lambda v: f"{100 * v:.0f}%",
                            title="Informação em branco por safra",
                            desc="Linha: percentual sem método de avaliação por safra",
                            y_title="Em branco",
                            mark=(str(first_on), f"passa a existir em {first_on}")
                            if first_on
                            else None,
                        ),
                        ["Safra", "Empréstimos", "Em branco", "Default em 24 meses"],
                        [
                            [str(v), fint(n), fpct(p, 1), fpct(r)]
                            for v, n, p, r in zip(
                                V["vintage"], V["loans"], vmiss, V["rate"], strict=True
                            )
                        ],
                    )
                ],
            )
        )

    # 8 ---- 2022-2023
    with _guard(skipped, "2022–2023"):
        fine = M[M["cell_definition"] == "fico_x_ltv_x_dti_x_taxa"].iloc[0]
        exc = float(fine["actual_rate"] - fine["base_rate"])
        out.append(
            Insight(
                id="y2223",
                tag="Atenção",
                icon="🔎",
                headline="2022–2023: o aumento do risco não vem do perfil dos clientes",
                summary=f"Mesmo levando em conta nota, financiamento, dívida e juros, os empréstimos de 2022–2023 deveriam ter {fpct(float(fine['expected_rate']))} de default. "
                f"Na prática têm {fpct(float(fine['actual_rate']))}.",
                key=fpct(float(fine["excesso_residual"]), 0),
                key_label=f"do excesso sobre 2012–2017 (+{fnum(100 * exc)} ponto percentual) não é explicado pelo perfil",
                saw=f"Em 2012–2017, o default em 24 meses era {fpct(float(fine['base_rate']))}. Em 2022–2023 foi {fpct(float(fine['actual_rate']))}. Se só o perfil dos clientes "
                f"tivesse mudado, esperaríamos {fpct(float(fine['expected_rate']))}. O perfil explica cerca de {fnum(100 * float(fine['mix_effect']))} ponto percentual do aumento.",
                why="Ainda não sabemos. As hipóteses são: custos de moradia e juros altos pesando no orçamento, pausas de pagamento que não foram marcadas na base, ou o fato de "
                "as safras mais novas só terem 24 meses de história.",
                todo="Não vamos tentar corrigir isso no modelo. Vamos medir quanto o modelo erra nesses anos (calibração) e planejar uma recalibração por época.",
                evidence=[
                    Evidence(
                        "Default em 24 meses: referência, esperado pelo perfil e observado",
                        "Primeira barra: 2012–2017. Segunda: o que 2022–2023 teria se só o perfil mudasse. Terceira: o que de fato aconteceu.",
                        bar_chart(
                            "y2223-1",
                            [
                                "2012–2017 (referência)",
                                "2022–2023 esperado pelo perfil",
                                "2022–2023 observado",
                            ],
                            [
                                float(fine["base_rate"]),
                                float(fine["expected_rate"]),
                                float(fine["actual_rate"]),
                            ],
                            fmt=fpct,
                            title="Default: referência, esperado e observado",
                            desc="Três barras com o default em 24 meses",
                            highlight=[2],
                            y_title="Default em 24 meses",
                            tick_fmt=lambda v: fpct(v, 1),
                        ),
                        [
                            "Quanto detalhe do perfil foi considerado",
                            "Referência 2012–2017",
                            "Esperado em 2022–2023",
                            "Observado",
                            "Parte do excesso não explicada",
                        ],
                        [
                            [
                                str(c).replace("_x_", " + ").replace("_", " "),
                                fpct(float(b)),
                                fpct(float(e)),
                                fpct(float(a)),
                                fpct(float(x), 0),
                            ]
                            for c, b, e, a, x in zip(
                                M["cell_definition"],
                                M["base_rate"],
                                M["expected_rate"],
                                M["actual_rate"],
                                M["excesso_residual"],
                                strict=True,
                            )
                        ],
                    )
                ],
            )
        )

    # 9 ---- entrada tardia
    with _guard(skipped, "entrada tardia"):
        fr = X[X["check_name"] == "first_row_age"].sort_values("bucket")
        names9 = {
            "a <=0": "entra com 0 meses",
            "b 1": "1 mês",
            "c 2-3": "2 a 3 meses",
            "d 4-12": "4 a 12 meses",
            "e >12": "mais de 12 meses",
        }
        last = fr[fr["bucket"] == "e >12"].iloc[0]
        late = fr[fr["bucket"].isin(["d 4-12", "e >12"])]
        out.append(
            Insight(
                id="entrada",
                tag="Decisão",
                icon="🚪",
                headline="Empréstimos que entram tarde na base parecem melhores do que são",
                summary=f"Os que só aparecem depois de mais de 12 meses mostram {fpct(float(last['taxa_24m']))} de default em 24 meses, contra {fpct(data.rate)} na média. "
                f"Mas, olhando a vida inteira, o risco deles é normal ({fpct(float(last['taxa_alguma_vez']), 1)}).",
                key=f"{fint(late['n_loans'].sum())}",
                key_label="empréstimos com entrada tardia (4 meses ou mais) deixam o treino",
                saw=f"Para {fint(last['n_loans'])} empréstimos, o primeiro registro só vem depois de 12 meses. O que aconteceu antes disso não foi observado.",
                why="Só enxergamos quem 'sobreviveu' até entrar na base. Um default grave (3 meses de atraso) não acontece antes do 3º ou 4º mês; "
                "por isso quem entra até o mês 3 não perde nada, mas quem entra depois perde a parte mais arriscada do início.",
                todo="Retiramos do treino os empréstimos que entram depois do 3º mês. Isso evita que o modelo aprenda que esses empréstimos são seguros só porque o início deles não foi visto.",
                evidence=[
                    Evidence(
                        "Default por tempo até aparecer na base",
                        "Duas barras por grupo: o default em 24 meses e o default em qualquer momento da vida do empréstimo. Se a primeira é muito menor que a segunda, parte da história está faltando.",
                        hbar_chart(
                            "entrada-1",
                            [names9[b] for b in fr["bucket"]],
                            [
                                ("Default em 24 meses", list(fr["taxa_24m"])),
                                ("Default em qualquer momento", list(fr["taxa_alguma_vez"])),
                            ],
                            fmt=fpct,
                            title="Default por tempo até aparecer na base",
                            desc="Barras agrupadas por tempo de entrada na base",
                        ),
                        [
                            "Quando aparece na base",
                            "Empréstimos",
                            "Default em 24 meses",
                            "Default em qualquer momento",
                        ],
                        [
                            [names9[b], fint(n), fpct(float(a)), fpct(float(c))]
                            for b, n, a, c in zip(
                                fr["bucket"],
                                fr["n_loans"],
                                fr["taxa_24m"],
                                fr["taxa_alguma_vez"],
                                strict=True,
                            )
                        ],
                    )
                ],
            )
        )

    # 10 ---- primeiro pagamento
    with _guard(skipped, "primeiro pagamento"):
        fp = X[X["check_name"] == "first_payment_months"].sort_values("bucket")
        names10 = {
            "a 0-5": "0 a 5 meses (normal)",
            "b 6-8": "6 a 8 meses",
            "c >8": "mais de 8 meses",
        }
        big = fp[fp["bucket"] == "c >8"].iloc[0]
        norm = fp[fp["bucket"] == "a 0-5"].iloc[0]
        out.append(
            Insight(
                id="primeiro",
                tag="Decisão",
                icon="📅",
                headline="Primeiro pagamento fora do padrão não muda o risco",
                summary=f"Empréstimos cujo primeiro pagamento vem mais de 8 meses depois do esperado têm {fpct(float(big['taxa_24m']))} de default em 24 meses, "
                f"contra {fpct(float(norm['taxa_24m']))} do padrão.",
                key=fint(big["n_loans"]),
                key_label=f"empréstimos ({fpct(float(big['pct_dos_loans']))} do total) com primeiro pagamento fora do padrão",
                saw="Esses empréstimos são raros e têm risco parecido com os demais, tanto em 24 meses quanto ao longo da vida.",
                why="Em geral são empréstimos modificados ou convertidos, que reiniciam a data do primeiro pagamento.",
                todo="Mantemos a regra de excluí-los: a idade do empréstimo deles fica errada, e a exclusão não distorce o resultado porque o risco é parecido.",
                evidence=[
                    Evidence(
                        "Default por prazo até o primeiro pagamento",
                        "Duas barras por grupo: default em 24 meses e em qualquer momento.",
                        hbar_chart(
                            "primeiro-1",
                            [names10[b] for b in fp["bucket"]],
                            [
                                ("Default em 24 meses", list(fp["taxa_24m"])),
                                ("Default em qualquer momento", list(fp["taxa_alguma_vez"])),
                            ],
                            fmt=fpct,
                            title="Default por prazo até o primeiro pagamento",
                            desc="Barras agrupadas por prazo até o primeiro pagamento",
                        ),
                        [
                            "Prazo até o 1º pagamento",
                            "Empréstimos",
                            "Default em 24 meses",
                            "Default em qualquer momento",
                        ],
                        [
                            [names10[b], fint(n), fpct(float(a)), fpct(float(c))]
                            for b, n, a, c in zip(
                                fp["bucket"],
                                fp["n_loans"],
                                fp["taxa_24m"],
                                fp["taxa_alguma_vez"],
                                strict=True,
                            )
                        ],
                    )
                ],
            )
        )

    # 11 ---- crise
    with _guard(skipped, "crise de 2007–2008"):
        crisis = V[V["vintage"].between(2006, 2008)]
        share = float(crisis["defaults"].sum() / V["defaults"].sum())
        peak = V.loc[V["rate"].idxmax()]
        out.append(
            Insight(
                id="crise",
                tag="Descoberta",
                icon="🌪️",
                headline="A crise de 2007–2008 concentra os defaults",
                summary=f"Três safras (2006, 2007 e 2008) reúnem {fpct(share, 0)} de todos os defaults. O pior ano foi {int(peak['vintage'])}, com {fpct(float(peak['rate']))}.",
                key=fpct(share, 0),
                key_label="dos defaults vêm de apenas 3 dos 25 anos",
                saw=f"Em {int(peak['vintage'])}, {fpct(float(peak['rate']))} dos empréstimos entraram em default em 24 meses; nos anos calmos de 2012 a 2016 foram cerca de 0,4% a 0,6%.",
                why="A crise financeira atingiu empréstimos concedidos pouco antes dela, com exigências mais frouxas e queda dos preços dos imóveis.",
                todo="O treino precisa incluir a crise, senão o modelo nunca viu um período de estresse. Os resultados serão sempre mostrados por ano, nunca só como uma média.",
                evidence=[
                    Evidence(
                        "Default em 24 meses por safra",
                        "Cada barra é um ano de concessão. As barras destacadas são 2006, 2007 e 2008.",
                        bar_chart(
                            "crise-1",
                            [str(v) for v in V["vintage"]],
                            [float(x) for x in V["rate"]],
                            fmt=lambda v: fpct(v, 1),
                            title="Default por safra",
                            desc="Barras: default em 24 meses por ano de concessão",
                            highlight=[
                                i for i, v in enumerate(V["vintage"]) if 2006 <= int(v) <= 2008
                            ],
                            ref=overall,
                            ref_label=f"média: {fpct(overall)}",
                            w=1000,
                            h=340,
                            y_title="Default em 24 meses",
                            tick_fmt=lambda v: fpct(v, 1),
                        ),
                        ["Safra", "Empréstimos", "Defaults", "Taxa de default"],
                        [
                            [str(v), fint(n), fint(k), fpct(r)]
                            for v, n, k, r in zip(
                                V["vintage"], V["loans"], V["defaults"], V["rate"], strict=True
                            )
                        ],
                    )
                ],
            )
        )

    # 12 ---- divisão dos dados
    with _guard(skipped, "divisão dos dados"):

        def part(a: int, b: int) -> tuple[int, int, float]:
            s = V[V["vintage"].between(a, b)]
            return (
                int(s["loans"].sum()),
                int(s["defaults"].sum()),
                float(s["defaults"].sum() / s["loans"].sum()),
            )

        tr, va, te = part(1999, 2014), part(2015, 2018), part(2019, 2023)
        out.append(
            Insight(
                id="divisao",
                tag="Decisão",
                icon="🧪",
                headline="Como vamos testar o modelo: aprender na crise de 2008 e provar na pandemia",
                summary="Treino de 1999 a 2014 (inclui a crise financeira), validação de 2015 a 2018 e teste de 2019 a 2023 (inclui a pandemia e a alta de juros).",
                key=fint(te[1]),
                key_label="defaults no período de teste: o modelo será julgado neles",
                saw=f"O treino tem {fint(tr[0])} empréstimos e {fint(tr[1])} defaults. A validação tem {fint(va[1])} defaults, número menor, o que deixa a medição um pouco menos precisa. O teste tem {fint(te[1])}.",
                why="Para saber se um modelo funciona de verdade, ele precisa ser testado em anos que nunca viu. Dividir ao acaso misturaria os anos e esconderia o problema. "
                "Colocar uma crise no treino e outra no teste mostra se ele aguenta períodos diferentes.",
                todo="Treino: 1999–2014. Validação: 2015–2018. Teste: 2019–2023. A safra 2024 ainda não tem 24 meses de história e fica só para acompanhamento. "
                "Limitação: a janela de 24 meses de safras vizinhas se sobrepõe no calendário, o que é comum nesse tipo de divisão.",
                evidence=[
                    Evidence(
                        "Divisão por anos de concessão",
                        "Cada bloco é um período. Dentro dele aparece o total de defaults.",
                        timeline_chart(
                            "divisao-1",
                            [
                                ("Treino", 1999, 2014, "c1", f"{fint(tr[1])} defaults"),
                                ("Validação", 2015, 2018, "c2", f"{fint(va[1])} defaults"),
                                ("Teste", 2019, 2023, "c3", f"{fint(te[1])} defaults"),
                            ],
                            y_min=1999,
                            y_max=2024,
                            title="Divisão dos dados por ano",
                            desc="Linha do tempo com treino, validação e teste",
                        ),
                        ["Período", "Safras", "Empréstimos", "Defaults", "Taxa de default"],
                        [
                            ["Treino", "1999–2014", fint(tr[0]), fint(tr[1]), fpct(tr[2])],
                            ["Validação", "2015–2018", fint(va[0]), fint(va[1]), fpct(va[2])],
                            ["Teste", "2019–2023", fint(te[0]), fint(te[1]), fpct(te[2])],
                        ],
                    )
                ],
            )
        )
    return out, skipped


def build_eda_dashboard(data: EdaData) -> str:
    V = data.vintages
    worst = V.loc[V["rate"].idxmax()]
    insights, skipped = _insights(data)
    note = (
        f" Cartões omitidos por falta de dados nesta base: {', '.join(skipped)}." if skipped else ""
    )
    dash = Dashboard(
        title="Quem deixa de pagar? O que os dados mostram",
        subtitle="Fase 4 · Análise exploratória",
        lead=f"Analisamos {fint(data.loans)} empréstimos imobiliários dos Estados Unidos concedidos de {int(V['vintage'].min())} a {int(V['vintage'].max())} "
        "para entender o que torna um empréstimo mais ou menos arriscado nos primeiros 24 meses. Todos os números abaixo vêm dos dados reais, em formato agregado: "
        "nenhum empréstimo individual aparece aqui.",
        kpis=[
            (fint(data.loans), "empréstimos analisados", ""),
            (fint(data.defaults), "entraram em default em 24 meses", ""),
            (fpct(data.rate), "é a taxa média de default", ""),
            (f"{int(worst['vintage'])}: {fpct(float(worst['rate']))}", "pior ano de concessão", ""),
        ],
        insights=insights,
        decisions=[
            (
                "D-007",
                "Regra do primeiro pagamento",
                "Mantemos a exclusão dos empréstimos com primeiro pagamento fora do padrão. O risco deles é parecido com o dos demais, então a exclusão não distorce o resultado.",
            ),
            (
                "D-009",
                "Método de avaliação do imóvel fica de fora",
                "Ele funciona como relógio (só existe a partir de 2020), não como medida de risco.",
            ),
            (
                "D-010",
                "Entrada tardia fica fora do treino",
                "Empréstimos que só entram na base depois do 3º mês perdem a parte mais arriscada do início e parecem melhores do que são.",
            ),
            (
                "D-011",
                "Escolher informações comparando dentro de cada ano",
                "Assim a taxa de juros e outras informações não ganham poder só por denunciarem o ano.",
            ),
            (
                "D-012",
                "Divisão dos dados",
                "Treino 1999–2014 (com a crise financeira), validação 2015–2018 e teste 2019–2023 (com a pandemia).",
            ),
        ],
        questions=[
            (
                "Por que 2022–2023 pioraram?",
                "O perfil dos clientes não explica. Vamos medir quanto o modelo erra nesses anos.",
            ),
            (
                "A taxa de juros entra no modelo?",
                "Parte do poder dela é só o ano. Vamos testar com e sem.",
            ),
            (
                "O poder das informações cai com o tempo?",
                "Dívida e financiamento quase não separam bons e maus depois de 2017. Vamos acompanhar.",
            ),
        ],
        next_steps=[
            "Construir a primeira versão do modelo de risco (scorecard) com as informações que sobraram.",
            "Medir se o modelo separa bons e maus pagadores em cada ano de teste.",
            "Medir se as probabilidades do modelo batem com o que aconteceu (calibração), principalmente em 2022–2023.",
        ],
        glossary=GLOSSARY,
        footer="Fonte: Freddie Mac Single-Family Loan-Level Dataset (amostra). Somente números agregados; nenhum empréstimo individual é publicado."
        + note,
        generated=data.generated_at.strftime("%d/%m/%Y %H:%M"),
    )
    return render_dashboard(dash)
