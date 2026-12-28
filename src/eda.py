"""Estatística descritiva e análise exploratória de correlação e associação em Python."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from src.data import CATEGORICAL_FEATURES, NUMERIC_FEATURES, QUANTITATIVE_COLUMNS, TARGET_COLUMN
from src.utils import round_float


CORRELATION_VARIABLES = ("age", "bmi", "children", "smoker_yes", "sex_male", TARGET_COLUMN)


def compute_descriptive_statistics(base_tratada: pd.DataFrame) -> dict[str, Any]:
    """Calcula estatísticas descritivas completas das variáveis da Base Tratada."""
    quantitative: dict[str, dict[str, Any]] = {}
    for col in QUANTITATIVE_COLUMNS:
        series = base_tratada[col].astype(float)
        modes = series.mode()
        mode_count = int((series == modes.iloc[0]).sum()) if not modes.empty else 0
        is_amodal = mode_count <= 1
        mode_value = None if is_amodal else round_float(modes.iloc[0])
        mode_label = "Amodal" if is_amodal else str(mode_value)
        q1 = float(series.quantile(0.25))
        q2 = float(series.quantile(0.50))
        q3 = float(series.quantile(0.75))
        min_val = float(series.min())
        max_val = float(series.max())

        quantitative[col] = {
            "n": int(series.count()),
            "mean": round_float(series.mean()),
            "median": round_float(q2),
            "mode": mode_value,
            "mode_count": mode_count,
            "is_amodal": is_amodal,
            "mode_label": mode_label,
            "variance": round_float(series.var(ddof=1)),
            "std": round_float(series.std(ddof=1)),
            "min": round_float(min_val),
            "max": round_float(max_val),
            "range": round_float(max_val - min_val),
            "q1": round_float(q1),
            "q2": round_float(q2),
            "q3": round_float(q3),
            "iqr": round_float(q3 - q1),
            "skewness": round_float(series.skew()),
            "kurtosis": round_float(series.kurt()),
        }

    n_total = len(base_tratada)
    categorical: dict[str, dict[str, Any]] = {}
    for col in CATEGORICAL_FEATURES:
        counts = base_tratada[col].value_counts()
        categories: dict[str, dict[str, Any]] = {}
        for cat_name in sorted(counts.index.tolist()):
            count = int(counts[cat_name])
            proportion = count / n_total if n_total else 0.0
            categories[str(cat_name)] = {
                "count": count,
                "proportion": round_float(proportion, 6),
                "percentage": round_float(proportion * 100.0, 4),
            }
        categorical[col] = {
            "categories": categories,
            "mode": str(counts.index[0]),
            "n_categories": int(len(counts)),
        }

    charges_by_category: dict[str, dict[str, dict[str, Any]]] = {}
    for col in (*CATEGORICAL_FEATURES, "children"):
        grouped: dict[str, dict[str, Any]] = {}
        for cat_key, group_df in base_tratada.groupby(col, sort=True):
            s = group_df[TARGET_COLUMN].astype(float)
            grouped[str(cat_key)] = {
                "n": int(len(s)),
                "mean": round_float(s.mean()),
                "median": round_float(s.median()),
                "std": round_float(s.std(ddof=1)) if len(s) > 1 else 0.0,
                "min": round_float(s.min()),
                "max": round_float(s.max()),
                "q1": round_float(s.quantile(0.25)),
                "q3": round_float(s.quantile(0.75)),
                "iqr": round_float(s.quantile(0.75) - s.quantile(0.25)),
            }
        charges_by_category[col] = grouped

    return {
        "quantitative": quantitative,
        "categorical": categorical,
        "charges_by_category": charges_by_category,
    }


def _eta_squared(df: pd.DataFrame, group_col: str, target_col: str = TARGET_COLUMN) -> float:
    y = df[target_col].astype(float)
    grand_mean = float(y.mean())
    ss_total = float(((y - grand_mean) ** 2).sum())
    if ss_total == 0.0:
        return 0.0
    ss_between = sum(
        len(group) * (float(group[target_col].mean()) - grand_mean) ** 2
        for _, group in df.groupby(group_col)
    )
    return float(ss_between / ss_total)


def _build_correlation_frame(base_tratada: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "age": base_tratada["age"].astype(float),
            "bmi": base_tratada["bmi"].astype(float),
            "children": base_tratada["children"].astype(float),
            "smoker_yes": (base_tratada["smoker"] == "yes").astype(float),
            "sex_male": (base_tratada["sex"] == "male").astype(float),
            TARGET_COLUMN: base_tratada[TARGET_COLUMN].astype(float),
        }
    )


def compute_correlations_and_eda_answers(
    base_tratada: pd.DataFrame,
    audit: dict[str, Any],
) -> dict[str, Any]:
    """Calcula correlações de Pearson/Spearman, associações categóricas e as 4 questões da EDA."""
    corr_df = _build_correlation_frame(base_tratada)
    variables = list(CORRELATION_VARIABLES)
    predictors = [v for v in variables if v != TARGET_COLUMN]

    pearson_df = corr_df.corr(method="pearson")
    spearman_df = corr_df.corr(method="spearman")

    pearson_matrix = {
        v1: {v2: round_float(pearson_df.loc[v1, v2]) for v2 in variables}
        for v1 in variables
    }
    spearman_matrix = {
        v1: {v2: round_float(spearman_df.loc[v1, v2]) for v2 in variables}
        for v1 in variables
    }

    pearson_with_charges: dict[str, dict[str, float]] = {}
    spearman_with_charges: dict[str, dict[str, float]] = {}
    y = corr_df[TARGET_COLUMN].to_numpy()
    for col in predictors:
        x = corr_df[col].to_numpy()
        pr, pp = stats.pearsonr(x, y)
        sr, sp = stats.spearmanr(x, y)
        pearson_with_charges[col] = {
            "r": round_float(pr),
            "p_value": float(pp),
        }
        spearman_with_charges[col] = {
            "rho": round_float(sr),
            "p_value": float(sp),
        }

    # Associações entre variáveis categóricas e o Custo Médico Individual
    smoker_yes = base_tratada.loc[base_tratada["smoker"] == "yes", TARGET_COLUMN].astype(float)
    smoker_no = base_tratada.loc[base_tratada["smoker"] == "no", TARGET_COLUMN].astype(float)
    smoker_t, smoker_tp = stats.ttest_ind(smoker_yes, smoker_no, equal_var=False)
    smoker_u, smoker_up = stats.mannwhitneyu(smoker_yes, smoker_no, alternative="two-sided")

    sex_male = base_tratada.loc[base_tratada["sex"] == "male", TARGET_COLUMN].astype(float)
    sex_female = base_tratada.loc[base_tratada["sex"] == "female", TARGET_COLUMN].astype(float)
    sex_t, sex_tp = stats.ttest_ind(sex_male, sex_female, equal_var=False)
    sex_u, sex_up = stats.mannwhitneyu(sex_male, sex_female, alternative="two-sided")

    region_groups = [
        group[TARGET_COLUMN].astype(float).to_numpy()
        for _, group in base_tratada.groupby("region", sort=True)
    ]
    region_f, region_fp = stats.f_oneway(*region_groups)
    region_h, region_hp = stats.kruskal(*region_groups)

    categorical_associations: dict[str, dict[str, Any]] = {
        "smoker": {
            "mean_yes_usd": round_float(smoker_yes.mean()),
            "mean_no_usd": round_float(smoker_no.mean()),
            "mean_diff_usd": round_float(smoker_yes.mean() - smoker_no.mean()),
            "ratio_yes_to_no": round_float(smoker_yes.mean() / smoker_no.mean()),
            "welch_t": round_float(smoker_t),
            "welch_p_value": float(smoker_tp),
            "mann_whitney_u": round_float(smoker_u),
            "mann_whitney_p_value": float(smoker_up),
            "eta_squared": round_float(_eta_squared(base_tratada, "smoker")),
        },
        "sex": {
            "mean_male_usd": round_float(sex_male.mean()),
            "mean_female_usd": round_float(sex_female.mean()),
            "mean_diff_usd": round_float(sex_male.mean() - sex_female.mean()),
            "welch_t": round_float(sex_t),
            "welch_p_value": float(sex_tp),
            "mann_whitney_u": round_float(sex_u),
            "mann_whitney_p_value": float(sex_up),
            "eta_squared": round_float(_eta_squared(base_tratada, "sex")),
        },
        "region": {
            "anova_f": round_float(region_f),
            "anova_p_value": float(region_fp),
            "kruskal_h": round_float(region_h),
            "kruskal_p_value": float(region_hp),
            "eta_squared": round_float(_eta_squared(base_tratada, "region")),
        },
    }

    # Questão (a): Quais variáveis apresentam maior associação com a resposta?
    ranking_pearson = sorted(
        [
            {
                "variable": col,
                "pearson_r": pearson_with_charges[col]["r"],
                "abs_pearson_r": round_float(abs(pearson_with_charges[col]["r"])),
                "spearman_rho": spearman_with_charges[col]["rho"],
                "pearson_p_value": pearson_with_charges[col]["p_value"],
            }
            for col in predictors
        ],
        key=lambda item: item["abs_pearson_r"],
        reverse=True,
    )

    # Questão (b): Existem relações aproximadamente lineares?
    bmi_by_smoker: dict[str, dict[str, float]] = {}
    age_by_smoker: dict[str, dict[str, float]] = {}
    for status in ("no", "yes"):
        sub = base_tratada.loc[base_tratada["smoker"] == status]
        br, bp = stats.pearsonr(sub["bmi"], sub[TARGET_COLUMN])
        bsr, bsp = stats.spearmanr(sub["bmi"], sub[TARGET_COLUMN])
        bmi_by_smoker[status] = {
            "n": int(len(sub)),
            "pearson_r": round_float(br),
            "pearson_p_value": float(bp),
            "spearman_rho": round_float(bsr),
            "spearman_p_value": float(bsp),
        }
        ar, ap = stats.pearsonr(sub["age"], sub[TARGET_COLUMN])
        asr, asp = stats.spearmanr(sub["age"], sub[TARGET_COLUMN])
        age_by_smoker[status] = {
            "n": int(len(sub)),
            "pearson_r": round_float(ar),
            "pearson_p_value": float(ap),
            "spearman_rho": round_float(asr),
            "spearman_p_value": float(asp),
        }

    # Questão (c): Existem possíveis valores discrepantes?
    charges_upper = audit["extremes_iqr"]["charges"]["upper_fence"]
    charges_outliers = base_tratada.loc[base_tratada[TARGET_COLUMN] > charges_upper]
    smoker_share_in_charges_outliers = (
        float((charges_outliers["smoker"] == "yes").mean() * 100.0)
        if len(charges_outliers)
        else 0.0
    )

    # Questão (d): Há indícios de multicolinearidade entre as variáveis explicativas?
    predictor_pairs: list[dict[str, Any]] = []
    for i, v1 in enumerate(predictors):
        for v2 in predictors[i + 1 :]:
            pr = float(pearson_df.loc[v1, v2])
            sr = float(spearman_df.loc[v1, v2])
            predictor_pairs.append(
                {
                    "var_1": v1,
                    "var_2": v2,
                    "pearson_r": round_float(pr),
                    "abs_pearson_r": round_float(abs(pr)),
                    "spearman_rho": round_float(sr),
                }
            )
    predictor_pairs.sort(key=lambda item: item["abs_pearson_r"], reverse=True)
    max_pair = predictor_pairs[0] if predictor_pairs else None
    max_abs_r = max_pair["abs_pearson_r"] if max_pair else 0.0

    eda_questions: dict[str, Any] = {
        "strongest_associations": {
            "top_predictor": "smoker",
            "ranking_by_abs_pearson": ranking_pearson,
            "summary": (
                "O tabagismo (smoker) apresenta de longe a maior associação com o Custo Médico Individual "
                f"(r = {pearson_with_charges['smoker_yes']['r']:.4f}, η² = {categorical_associations['smoker']['eta_squared']:.4f}), "
                f"seguido por idade (age: r = {pearson_with_charges['age']['r']:.4f}, ρ = {spearman_with_charges['age']['rho']:.4f}) "
                f"e IMC (bmi: r = {pearson_with_charges['bmi']['r']:.4f}). Dependentes (children), sexo e região exibem "
                "associações marginais muito fracas."
            ),
        },
        "linear_relationships": {
            "age_charges_overall": {
                "pearson_r": pearson_with_charges["age"]["r"],
                "spearman_rho": spearman_with_charges["age"]["rho"],
            },
            "bmi_charges_overall": {
                "pearson_r": pearson_with_charges["bmi"]["r"],
                "spearman_rho": spearman_with_charges["bmi"]["rho"],
            },
            "age_charges_by_smoker": age_by_smoker,
            "bmi_charges_by_smoker": bmi_by_smoker,
            "summary": (
                "A idade mostra relação positiva aproximadamente linear (com leve curvatura) dentro de faixas de custo "
                "distintas. Já o IMC revela forte não linearidade/interação com o tabagismo: a correlação de Pearson "
                f"entre bmi e charges é r = {bmi_by_smoker['yes']['pearson_r']:.4f} entre fumantes contra "
                f"r = {bmi_by_smoker['no']['pearson_r']:.4f} entre não fumantes, motivando a investigação de interação bmi × smoker."
            ),
        },
        "potential_outliers": {
            "charges_iqr_count": audit["extremes_iqr"]["charges"]["count"],
            "charges_iqr_percentage": audit["extremes_iqr"]["charges"]["percentage"],
            "charges_upper_fence_usd": audit["extremes_iqr"]["charges"]["upper_fence"],
            "smoker_percentage_among_charges_outliers": round_float(smoker_share_in_charges_outliers, 4),
            "bmi_iqr_count": audit["extremes_iqr"]["bmi"]["count"],
            "bmi_iqr_percentage": audit["extremes_iqr"]["bmi"]["percentage"],
            "bmi_upper_fence": audit["extremes_iqr"]["bmi"]["upper_fence"],
            "extremes_preserved": True,
            "summary": (
                f"Pela regra de Tukey (1,5×IQR), foram identificados {audit['extremes_iqr']['charges']['count']} "
                f"Beneficiários acima da cerca superior de charges (USD {charges_upper:,.2f}, sendo "
                f"{smoker_share_in_charges_outliers:.1f}% fumantes) e {audit['extremes_iqr']['bmi']['count']} registros "
                "extremos em bmi. Todos representam casos clínicos/atuariais legítimos e foram preservados na Base Tratada."
            ),
        },
        "multicollinearity_indicators": {
            "max_abs_pearson_between_predictors": max_abs_r,
            "strongest_predictor_pair": max_pair,
            "severe_pairwise_collinearity_detected": bool(max_abs_r >= 0.70),
            "predictor_pairs_sorted": predictor_pairs,
            "summary": (
                "As correlações pareadas entre as variáveis explicativas originais são muito baixas "
                f"(máximo |r| = {max_abs_r:.4f} entre {max_pair['var_1']} e {max_pair['var_2']}), "
                "não indicando multicolinearidade severa na especificação aditiva (a ser confirmada via VIF na modelagem)."
            ),
        },
    }

    return {
        "variables": variables,
        "quantitative_variables": [*NUMERIC_FEATURES, TARGET_COLUMN],
        "pearson": {
            "matrix": pearson_matrix,
            "with_charges": pearson_with_charges,
        },
        "spearman": {
            "matrix": spearman_matrix,
            "with_charges": spearman_with_charges,
        },
        "categorical_associations_with_charges": categorical_associations,
        "eda_questions": eda_questions,
    }

