"""Dados da EDA já prontos para consumo (relatório .md, figuras e dashboard HTML).

`load_eda_data(con)` lê as tabelas agregadas do warehouse. O dashboard e o relatório NUNCA recalculam nada por conta
própria: tudo que aparece nos textos vem destes DataFrames, então os números dos dois sempre coincidem.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .eda_stats import ERAS, iv_table


@dataclass
class EdaData:
    loans: int
    defaults: int
    rate: float
    profiles: (
        pd.DataFrame
    )  # feature, bucket, n_loans, n_defaults, share, default_rate, lift (todas as safras juntas)
    iv: pd.DataFrame  # saida de iv_table + coluna `faixas`
    mix: pd.DataFrame  # decomposicao 2012-2017 -> 2022-2023 (4 definicoes de celula)
    vintages: pd.DataFrame  # vintage, loans, defaults, rate, pct_sem_valuation
    exclusion: pd.DataFrame  # check_name, bucket, n_loans, n_defaults_24m, n_ever_default, taxas
    heat: pd.DataFrame | None = None  # era, fico_band, ltv_band, n_loans, n_defaults
    fico_vintage: pd.DataFrame | None = None  # vintage_year, grupo, n_loans, n_defaults, rate
    mix_by_vintage: pd.DataFrame | None = None  # vintage_year, indicador, share
    generated_at: dt.datetime = field(default_factory=dt.datetime.now)


def _mix_by_vintage(F: pd.DataFrame) -> pd.DataFrame:
    spec = {
        "FICO < 700": ("fico_band", ["a <620", "b 620-659", "c 660-699"]),
        "LTV > 90": ("ltv_band", ["e 91-95", "f >95"]),
        "DTI > 45": ("dti_band", ["e 46-50", "f >50"]),
        "Taxa ≥ 6%": ("rate_band", ["e 6-6.99", "f >=7"]),
    }
    rows = []
    for name, (feature, buckets) in spec.items():
        d = F[F["feature"] == feature]
        s = d[d["bucket"].isin(buckets)].groupby("vintage_year")["n_loans"].sum()
        t = d.groupby("vintage_year")["n_loans"].sum()
        for v, share in (s / t).reindex(t.index).fillna(0).items():
            rows.append((int(v), name, float(share)))
    return pd.DataFrame(rows, columns=["vintage_year", "indicador", "share"])


def _fico_groups(F: pd.DataFrame) -> pd.DataFrame:
    fv = F[F["feature"] == "fico_band"].copy()
    first = fv["bucket"].str[0]
    fv["grupo"] = np.where(
        first.isin(list("abc")),
        "FICO < 700",
        np.where(
            first.isin(list("de")), "FICO 700-779", np.where(first == "f", "FICO ≥ 780", "sem FICO")
        ),
    )
    g = fv.groupby(["vintage_year", "grupo"], as_index=False)[["n_loans", "n_defaults"]].sum()
    g["rate"] = g["n_defaults"] / g["n_loans"]
    return g


def load_eda_data(con) -> EdaData:
    F = con.execute("select * from eda.eda_features").fetchdf()
    X = con.execute("select * from eda.eda_exclusion_check").fetchdf()
    H = con.execute("select * from eda.eda_fico_ltv").fetchdf()
    M = con.execute("select * from eda.eda_mix_decomposition").fetchdf()

    P = F.groupby(["feature", "bucket"], as_index=False)[["n_loans", "n_defaults"]].sum()
    base = P[P["feature"] == "fico_band"]
    loans, defaults = int(base["n_loans"].sum()), int(base["n_defaults"].sum())
    rate = defaults / loans
    P["share"] = P["n_loans"] / P.groupby("feature")["n_loans"].transform("sum")
    P["default_rate"] = P["n_defaults"] / P["n_loans"]
    P["lift"] = P["default_rate"] / rate

    IV = iv_table(F)
    IV["faixas"] = IV["variavel"].map(P.groupby("feature")["bucket"].nunique())

    f0 = F[F["feature"] == "fico_band"].groupby("vintage_year")[["n_loans", "n_defaults"]].sum()
    vm = F[F["feature"] == "property_valuation_method"]
    miss = (
        vm[vm["bucket"] == "missing"]
        .groupby("vintage_year")["n_loans"]
        .sum()
        .reindex(f0.index)
        .fillna(0)
    )
    V = pd.DataFrame(
        {
            "vintage": f0.index.astype(int),
            "loans": f0["n_loans"].astype(int).to_numpy(),
            "defaults": f0["n_defaults"].astype(int).to_numpy(),
            "pct_sem_valuation": (miss / f0["n_loans"]).to_numpy(),
        }
    )
    V["rate"] = V["defaults"] / V["loans"]

    X = X.copy()
    X["taxa_24m"] = X["n_defaults_24m"] / X["n_loans"]
    X["taxa_alguma_vez"] = X["n_ever_default"] / X["n_loans"]
    X["pct_dos_loans"] = X["n_loans"] / X.groupby("check_name")["n_loans"].transform("sum")

    M = M.copy()
    M["excesso_residual"] = M["rate_effect"] / (M["actual_rate"] - M["base_rate"])

    return EdaData(
        loans=loans, defaults=defaults, rate=rate, profiles=P, iv=IV, mix=M, vintages=V, exclusion=X,
        heat=H, fico_vintage=_fico_groups(F), mix_by_vintage=_mix_by_vintage(F),
    )  # fmt: skip


__all__ = ["ERAS", "EdaData", "load_eda_data"]
