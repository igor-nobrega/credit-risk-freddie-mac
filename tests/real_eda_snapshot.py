"""Números AGREGADOS do relatório de EDA real do usuário (12/11/2026), usados como fixture do dashboard.

São contagens e taxas por faixa (já publicáveis): servem para testar a redação e os gráficos com valores de verdade.
Arredondamento do relatório (2 casas) se mantém; as taxas por safra reconstroem defaults = empréstimos x taxa.
"""

import pandas as pd

from credit_risk.eda_data import EdaData
from credit_risk.eda_stats import ERAS, power_level, stability_label

# feature, bucket, n_loans, n_defaults, share, default_rate, lift   (relatório, seção 2)
_PROFILES = [
    ("dti_band", "a <=20", 138884, 613, 0.1139, 0.0044, 0.41), ("dti_band", "b 21-30", 283617, 1794, 0.2327, 0.0063, 0.58),
    ("dti_band", "c 31-40", 355712, 3520, 0.2918, 0.0099, 0.91), ("dti_band", "d 41-45", 187218, 2555, 0.1536, 0.0136, 1.25),
    ("dti_band", "e 46-50", 116345, 1871, 0.0954, 0.0161, 1.48), ("dti_band", "f >50", 44195, 1535, 0.0363, 0.0347, 3.19),
    ("dti_band", "z missing", 93079, 1381, 0.0764, 0.0148, 1.36),
    ("fico_band", "a <620", 22896, 1654, 0.0188, 0.0722, 6.64), ("fico_band", "b 620-659", 73285, 2995, 0.0601, 0.0409, 3.75),
    ("fico_band", "c 660-699", 164117, 3435, 0.1346, 0.0209, 1.92), ("fico_band", "d 700-739", 256237, 2755, 0.2102, 0.0108, 0.99),
    ("fico_band", "e 740-779", 359663, 1661, 0.2950, 0.0046, 0.42), ("fico_band", "f >=780", 340875, 729, 0.2796, 0.0021, 0.20),
    ("fico_band", "z missing", 1977, 40, 0.0016, 0.0202, 1.86),
    ("ltv_band", "a <=60", 302601, 1461, 0.2482, 0.0048, 0.44), ("ltv_band", "b 61-70", 174681, 1574, 0.1433, 0.0090, 0.83),
    ("ltv_band", "c 71-80", 465017, 4685, 0.3815, 0.0101, 0.93), ("ltv_band", "d 81-90", 121292, 2209, 0.0995, 0.0182, 1.67),
    ("ltv_band", "e 91-95", 114257, 2089, 0.0937, 0.0183, 1.68), ("ltv_band", "f >95", 41162, 1251, 0.0338, 0.0304, 2.79),
    ("ltv_band", "z missing", 40, 0, 0.0000, 0.0000, 0.00),
    ("rate_band", "a <3", 62957, 143, 0.0516, 0.0023, 0.21), ("rate_band", "b 3-3.99", 219119, 706, 0.1797, 0.0032, 0.30),
    ("rate_band", "c 4-4.99", 321411, 1795, 0.2637, 0.0056, 0.51), ("rate_band", "d 5-5.99", 239846, 2460, 0.1967, 0.0103, 0.94),
    ("rate_band", "e 6-6.99", 239755, 5001, 0.1967, 0.0209, 1.92), ("rate_band", "f >=7", 135962, 3164, 0.1115, 0.0233, 2.14),
]  # fmt: skip

# variavel, faixas, IV agregado, IV intra, razao, 6 eras   (relatório, seção 1)
_IV = [
    ("fico_band", 7, 1.040, 0.951, 0.91, [1.348, 0.770, 0.937, 0.948, 0.519, 0.929]),
    ("rate_band", 6, 0.529, 0.311, 0.59, [0.461, 0.501, 0.647, 0.362, 0.154, 0.043]),
    ("ltv_band", 7, 0.254, 0.363, 1.43, [0.504, 0.355, 0.898, 0.422, 0.088, 0.065]),
    ("dti_band", 7, 0.249, 0.266, 1.06, [0.129, 0.223, 0.835, 0.486, 0.116, 0.105]),
    ("number_of_borrowers", 6, 0.196, 0.200, 1.02, [0.259, 0.231, 0.154, 0.190, 0.192, 0.159]),
    ("channel", 5, 0.189, 0.091, 0.48, [0.134, 0.109, 0.110, 0.028, 0.008, 0.000]),
    ("mi_band", 5, 0.160, 0.188, 1.18, [0.414, 0.244, 0.078, 0.065, 0.054, 0.048]),
    ("property_state", 54, 0.073, 0.146, 2.00, [0.145, 0.135, 0.123, 0.086, 0.036, 0.017]),
    ("property_valuation_method", 4, 0.037, 0.009, 0.24, [0.000, 0.000, 0.000, 0.000, 0.038, 0.072]),
    ("property_type", 6, 0.028, 0.024, 0.85, [0.035, 0.006, 0.010, 0.009, 0.021, 0.037]),
    ("loan_purpose", 4, 0.022, 0.050, 2.29, [0.022, 0.012, 0.128, 0.040, 0.015, 0.061]),
    ("upb_band", 5, 0.007, 0.047, 6.38, [0.082, 0.046, 0.035, 0.031, 0.037, 0.049]),
    ("harp_indicator", 2, 0.007, 0.095, 14.12, [0.000, 0.000, 0.585, 0.302, 0.015, 0.000]),
    ("special_eligibility_program", 4, 0.006, 0.015, 2.69, [0.000, 0.000, 0.000, 0.029, 0.080, 0.074]),
    ("occupancy_status", 3, 0.004, 0.017, 4.15, [0.014, 0.011, 0.006, 0.010, 0.004, 0.068]),
    ("number_of_units", 5, 0.004, 0.005, 1.26, [0.002, 0.007, 0.000, 0.000, 0.000, 0.002]),
    ("first_time_homebuyer_flag", 3, 0.003, 0.011, 4.27, [0.012, 0.006, 0.012, 0.004, 0.040, 0.000]),
    ("io_indicator", 1, 0.000, 0.000, float("nan"), [0.0] * 6),
    ("prepayment_penalty_flag", 2, 0.000, 0.000, float("nan"), [0.0] * 6),
]  # fmt: skip

# safra, empréstimos, % sem método de avaliação, taxa 24m (definição B)   (relatório, seção 5)
_VINT = [
    (1999, 45289, 1.0, .0095), (2000, 46520, 1.0, .0155), (2001, 48430, 1.0, .0114), (2002, 48615, 1.0, .0088), (2003, 48571, 1.0, .0043),
    (2004, 48429, 1.0, .0079), (2005, 48435, 1.0, .0106), (2006, 47327, 1.0, .0198), (2007, 47662, 1.0, .0498), (2008, 49524, 1.0, .0399),
    (2009, 49668, 1.0, .0063), (2010, 49603, 1.0, .0069), (2011, 49361, 1.0, .0064), (2012, 48937, 1.0, .0057), (2013, 48383, 1.0, .0047),
    (2014, 48651, 1.0, .0049), (2015, 48358, 1.0, .0044), (2016, 49459, 1.0, .0047), (2017, 49304, .9910, .0062), (2018, 49060, .9692, .0060),
    (2019, 49719, .8908, .0045), (2020, 49929, 0.0, .0035), (2021, 49937, 0.0, .0043), (2022, 49954, 0.0, .0130), (2023, 49925, 0.0, .0145),
]  # fmt: skip

# check, bucket, n_loans, pct, n_def_24m, taxa_24m, n_ever, taxa_ever   (relatório, seção 6)
_EXCL = [
    ("first_row_age", "c 2-3", 30858, .0247, 399, .0129, 1573, .0510), ("first_row_age", "e >12", 13703, .0110, 16, .0012, 532, .0388),
    ("first_row_age", "b 1", 105075, .0841, 983, .0094, 4339, .0413), ("first_row_age", "d 4-12", 12649, .0101, 151, .0119, 908, .0718),
    ("first_row_age", "a <=0", 1087677, .8702, 11950, .0110, 45048, .0414),
    ("first_payment_months", "c >8", 5520, .0044, 71, .0129, 207, .0375), ("first_payment_months", "b 6-8", 1455, .0012, 16, .0110, 44, .0302),
    ("first_payment_months", "a 0-5", 1242987, .9944, 13412, .0108, 52149, .0420),
]  # fmt: skip

# definição, células, base, esperado, observado   (relatório, seção 4)
_MIX = [
    ("taxa_de_juros_apenas", 6, .0051, .0063, .0137), ("fico_x_ltv", 44, .0051, .0051, .0137),
    ("fico_x_ltv_x_dti", 236, .0051, .0048, .0137), ("fico_x_ltv_x_dti_x_taxa", 1141, .0051, .0055, .0137),
]  # fmt: skip


def real_eda_data() -> EdaData:
    P = pd.DataFrame(
        _PROFILES,
        columns=["feature", "bucket", "n_loans", "n_defaults", "share", "default_rate", "lift"],
    )
    rows = []
    for var, k, agg, intra, ratio, eras in _IV:
        r = {
            "variavel": var,
            "faixas": k,
            "IV_agregado": agg,
            "IV_intra_vintage": intra,
            "razao_intra_agregado": ratio,
        }
        r.update(dict(zip(ERAS, eras, strict=True)))
        r["nivel"] = power_level(intra, agg)
        r["estabilidade"] = stability_label(r)
        rows.append(r)
    IV = pd.DataFrame(rows)
    V = pd.DataFrame(_VINT, columns=["vintage", "loans", "pct_sem_valuation", "rate"])
    V["defaults"] = (V["loans"] * V["rate"]).round().astype(int)
    X = pd.DataFrame(
        _EXCL,
        columns=[
            "check_name",
            "bucket",
            "n_loans",
            "pct_dos_loans",
            "n_defaults_24m",
            "taxa_24m",
            "n_ever_default",
            "taxa_alguma_vez",
        ],
    )
    M = pd.DataFrame(
        _MIX, columns=["cell_definition", "n_cells", "base_rate", "expected_rate", "actual_rate"]
    )
    M["mix_effect"] = M["expected_rate"] - M["base_rate"]
    M["rate_effect"] = M["actual_rate"] - M["expected_rate"]
    M["excesso_residual"] = M["rate_effect"] / (M["actual_rate"] - M["base_rate"])
    loans, defaults = 1_219_050, 13_269
    return EdaData(
        loans=loans,
        defaults=defaults,
        rate=defaults / loans,
        profiles=P,
        iv=IV,
        mix=M,
        vintages=V,
        exclusion=X,
    )
