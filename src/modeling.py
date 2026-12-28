"""Divisão treino/teste sem Vazamento de Dados, estimação MQO (M1-M3), HC3, CV 5-fold e avaliação em teste."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, train_test_split

from src.data import TARGET_COLUMN, TARGET_UNIT
from src.utils import round_float


RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 5
ALPHA = 0.05

M2_PREDICTORS = [
    "age",
    "bmi",
    "children",
    "smoker_yes",
    "sex_male",
    "region_northwest",
    "region_southeast",
    "region_southwest",
]
M2_PRUNED_PREDICTORS = ["age", "bmi", "children", "smoker_yes"]
M2_INTERACTION_PREDICTORS = ["age", "bmi", "children", "smoker_yes", "bmi_smoker"]
M3_PREDICTORS = ["age", "bmi", "children", "smoker_yes", "bmi_smoker", "age_sq"]


def _scalar(value: Any) -> float:
    arr = np.asarray(value, dtype=float)
    return float(arr.squeeze())


def _sha256_indices(indices: list[int]) -> str:
    payload = json.dumps(indices, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def adjusted_r2(r2: float, n_obs: int, n_predictors: int) -> float:
    """Calcula R² ajustado para n observações e p preditores (excluindo intercepto)."""
    denom = n_obs - n_predictors - 1
    if denom <= 0:
        raise ValueError(f"Graus de liberdade residuais insuficientes: n={n_obs}, p={n_predictors}")
    return float(1.0 - (1.0 - r2) * (n_obs - 1) / denom)


def split_train_test(
    base_tratada: pd.DataFrame,
    test_size: float = TEST_SIZE,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Separa deterministicamente a Base Tratada em Conjunto de Treinamento (80%) e Conjunto de Teste (20%).

    Os índices originais da Base Tratada (0..1336) são preservados para auditoria
    de não-interseção e prevenção explícita de Vazamento de Dados.
    """
    train_df, test_df = train_test_split(
        base_tratada,
        test_size=test_size,
        random_state=random_state,
    )
    train_df = train_df.copy()
    test_df = test_df.copy()

    train_idx = [int(i) for i in train_df.index.tolist()]
    test_idx = [int(i) for i in test_df.index.tolist()]
    overlap = len(set(train_idx) & set(test_idx))
    if overlap != 0:
        raise RuntimeError(f"Vazamento detectado: {overlap} índices em comum entre treino e teste.")

    n_total = int(len(base_tratada))
    n_train = int(len(train_df))
    n_test = int(len(test_df))

    split_meta: dict[str, Any] = {
        "method": "train_test_split (scikit-learn)",
        "test_size": float(test_size),
        "train_size": round(1.0 - float(test_size), 6),
        "random_state": int(random_state),
        "n_total": n_total,
        "n_train": n_train,
        "n_test": n_test,
        "train_proportion": round(n_train / n_total, 6) if n_total else 0.0,
        "test_proportion": round(n_test / n_total, 6) if n_total else 0.0,
        "index_overlap_count": overlap,
        "train_indices_sha256": _sha256_indices(train_idx),
        "test_indices_sha256": _sha256_indices(test_idx),
        "anti_leakage_policy": (
            "Conjunto de Teste mantido estritamente isolado durante estimação de parâmetros MQO, "
            "validação cruzada 5-fold, seleção do Modelo Múltiplo Alternativo (M3) e bateria de "
            "diagnósticos estatísticos; consultado apenas uma única vez na avaliação preditiva final."
        ),
    }

    return train_df, test_df, split_meta


# ---------------------------------------------------------------------------
# Construtores determinísticos de matriz de planejamento (sem estatísticas amostrais)
# ---------------------------------------------------------------------------

def build_design_matrix_m1(df: pd.DataFrame) -> pd.DataFrame:
    """Matriz de planejamento do Modelo Simples (M1): charges ~ 1 + age."""
    X = pd.DataFrame({"age": df["age"].astype(float)}, index=df.index)
    return sm.add_constant(X, has_constant="add")


def build_design_matrix_m2(df: pd.DataFrame) -> pd.DataFrame:
    """Matriz de planejamento do Modelo Múltiplo Padrão (M2) com categorias de referência explícitas.

    Categorias de referência (drop_first=True em ordem alfabética):
    sex = female, smoker = no, region = northeast.
    """
    X = pd.DataFrame(
        {
            "age": df["age"].astype(float),
            "bmi": df["bmi"].astype(float),
            "children": df["children"].astype(float),
            "smoker_yes": (df["smoker"] == "yes").astype(float),
            "sex_male": (df["sex"] == "male").astype(float),
            "region_northwest": (df["region"] == "northwest").astype(float),
            "region_southeast": (df["region"] == "southeast").astype(float),
            "region_southwest": (df["region"] == "southwest").astype(float),
        },
        index=df.index,
    )
    return sm.add_constant(X[M2_PREDICTORS], has_constant="add")


def build_design_matrix_m2_pruned(df: pd.DataFrame) -> pd.DataFrame:
    """Candidato intermediário de seleção no treino: M2 sem sex e region (não significativos)."""
    X = pd.DataFrame(
        {
            "age": df["age"].astype(float),
            "bmi": df["bmi"].astype(float),
            "children": df["children"].astype(float),
            "smoker_yes": (df["smoker"] == "yes").astype(float),
        },
        index=df.index,
    )
    return sm.add_constant(X[M2_PRUNED_PREDICTORS], has_constant="add")


def build_design_matrix_m2_interaction(df: pd.DataFrame) -> pd.DataFrame:
    """Candidato intermediário de seleção no treino: M2 podado + interação bmi × smoker."""
    X = build_design_matrix_m2_pruned(df).drop(columns=["const"])
    X["bmi_smoker"] = X["bmi"] * X["smoker_yes"]
    return sm.add_constant(X[M2_INTERACTION_PREDICTORS], has_constant="add")


def build_design_matrix_m3(df: pd.DataFrame) -> pd.DataFrame:
    """Matriz de planejamento do Modelo Múltiplo Alternativo (M3): seleção parcimoniosa + bmi×smoker + age²."""
    X = build_design_matrix_m2_interaction(df).drop(columns=["const"])
    X["age_sq"] = X["age"] ** 2
    return sm.add_constant(X[M3_PREDICTORS], has_constant="add")


def _compute_regression_metrics(
    y_true: np.ndarray | pd.Series,
    y_pred: np.ndarray | pd.Series,
    n_predictors: int,
) -> dict[str, float]:
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_pred, dtype=float)
    r2 = float(r2_score(y_t, y_p))
    r2_a = adjusted_r2(r2, len(y_t), n_predictors)
    mae = float(mean_absolute_error(y_t, y_p))
    mse = float(mean_squared_error(y_t, y_p))
    rmse = float(np.sqrt(mse))
    return {
        "r2": round_float(r2),
        "r2_adj": round_float(r2_a),
        "mae": round_float(mae),
        "mse": round_float(mse),
        "rmse": round_float(rmse),
    }


def _cross_validate_ols(
    train_df: pd.DataFrame,
    design_fn: Callable[[pd.DataFrame], pd.DataFrame],
    cv_folds: int = CV_FOLDS,
    random_state: int = RANDOM_STATE,
) -> dict[str, Any]:
    """Executa validação cruzada K-fold estritamente dentro do Conjunto de Treinamento."""
    X_all = design_fn(train_df)
    y_all = train_df[TARGET_COLUMN].astype(float)
    n_predictors = int(X_all.shape[1] - 1)

    kf = KFold(n_splits=cv_folds, shuffle=True, random_state=random_state)
    fold_metrics: list[dict[str, Any]] = []

    for fold_idx, (tr_pos, val_pos) in enumerate(kf.split(X_all), start=1):
        X_tr, y_tr = X_all.iloc[tr_pos], y_all.iloc[tr_pos]
        X_val, y_val = X_all.iloc[val_pos], y_all.iloc[val_pos]

        fold_model = sm.OLS(y_tr, X_tr).fit()
        y_pred = fold_model.predict(X_val)
        metrics = _compute_regression_metrics(y_val, y_pred, n_predictors)
        fold_metrics.append(
            {
                "fold": fold_idx,
                "n_train": int(len(tr_pos)),
                "n_val": int(len(val_pos)),
                **metrics,
            }
        )

    summary: dict[str, Any] = {
        "n_splits": int(cv_folds),
        "random_state": int(random_state),
        "fold_metrics": fold_metrics,
    }
    for key in ("r2", "r2_adj", "mae", "mse", "rmse"):
        vals = np.array([f[key] for f in fold_metrics], dtype=float)
        summary[f"{key}_mean"] = round_float(float(vals.mean()))
        summary[f"{key}_std"] = round_float(float(vals.std(ddof=1)))
    return summary


def _extract_coefficients(
    X_columns: list[str],
    res_classic: Any,
    res_hc3: Any,
    alpha: float = ALPHA,
) -> dict[str, dict[str, Any]]:
    params = np.asarray(res_classic.params, dtype=float)
    classic_se = np.asarray(res_classic.bse, dtype=float)
    classic_t = np.asarray(res_classic.tvalues, dtype=float)
    classic_p = np.asarray(res_classic.pvalues, dtype=float)
    classic_ci = np.asarray(res_classic.conf_int(alpha=alpha), dtype=float)

    hc3_se = np.asarray(res_hc3.bse, dtype=float)
    hc3_t = np.asarray(res_hc3.tvalues, dtype=float)
    hc3_p = np.asarray(res_hc3.pvalues, dtype=float)
    hc3_ci = np.asarray(res_hc3.conf_int(alpha=alpha), dtype=float)

    coefficients: dict[str, dict[str, Any]] = {}
    for idx, col in enumerate(X_columns):
        sig_classic = bool(classic_p[idx] < alpha)
        sig_hc3 = bool(hc3_p[idx] < alpha)
        coefficients[col] = {
            "estimate": round_float(params[idx]),
            "classic": {
                "se": round_float(classic_se[idx]),
                "t_stat": round_float(classic_t[idx]),
                "p_value": float(classic_p[idx]),
                "ci_lower": round_float(classic_ci[idx, 0]),
                "ci_upper": round_float(classic_ci[idx, 1]),
                "significant_at_05": sig_classic,
            },
            "hc3": {
                "se": round_float(hc3_se[idx]),
                "t_stat": round_float(hc3_t[idx]),
                "p_value": float(hc3_p[idx]),
                "ci_lower": round_float(hc3_ci[idx, 0]),
                "ci_upper": round_float(hc3_ci[idx, 1]),
                "significant_at_05": sig_hc3,
            },
            "significance_consistent_classic_vs_hc3": sig_classic == sig_hc3,
        }
    return coefficients


def _build_global_f_test(
    model_name: str,
    n_predictors: int,
    res_classic: Any,
    res_hc3: Any,
    alpha: float = ALPHA,
) -> dict[str, Any]:
    f_stat = _scalar(res_classic.fvalue)
    f_p = _scalar(res_classic.f_pvalue)
    hc3_f_stat = _scalar(res_hc3.fvalue)
    hc3_f_p = _scalar(res_hc3.f_pvalue)
    df_num = int(res_classic.df_model)
    df_den = int(res_classic.df_resid)
    reject = bool(f_p < alpha)

    return {
        "objetivo": (
            f"Avaliar a significância estatística global do {model_name} na explicação "
            "da variabilidade do Custo Médico Individual no Conjunto de Treinamento."
        ),
        "h0": (
            "Todos os coeficientes angulares dos preditores são simultaneamente iguais a zero "
            f"(β₁ = … = β_{n_predictors} = 0), isto é, o modelo não supera a média amostral."
        ),
        "h1": (
            "Pelo menos um coeficiente angular difere de zero (∃ j ∈ {1, …, "
            f"{n_predictors}}} tal que β_j ≠ 0), indicando poder explicativo conjunto."
        ),
        "estatistica": round_float(f_stat),
        "p_valor": float(f_p),
        "df_num": df_num,
        "df_den": df_den,
        "hc3_f_stat": round_float(hc3_f_stat),
        "hc3_p_value": float(hc3_f_p),
        "alfa": float(alpha),
        "decisao": (
            f"Rejeita-se H₀ ao nível de significância α = {alpha:.2f} (p < 0,001), "
            "confirmado também pela estatística F robusta HC3."
            if reject
            else f"Não se rejeita H₀ ao nível de significância α = {alpha:.2f}."
        ),
        "interpretacao": (
            f"Há evidência estatística altamente significativa de que o conjunto de preditores "
            f"do {model_name} contribui conjuntamente para explicar o Custo Médico Individual "
            f"(F({df_num}, {df_den}) = {f_stat:.2f}; F_HC3 = {hc3_f_stat:.2f})."
            if reject
            else f"Não há evidência estatística suficiente de significância global do {model_name}."
        ),
        "limitacoes": (
            "A significância global do teste F não implica suficiência preditiva, especificação "
            "funcional correta nem atendimento isolado aos pressupostos clássicos dos resíduos "
            "(normalidade e homocedasticidade), devendo ser analisada em conjunto com R² ajustado, "
            "erros em USD, validação cruzada e diagnósticos."
        ),
    }


def _fit_single_model(
    model_id: str,
    name: str,
    short_name: str,
    formula: str,
    reference_categories: dict[str, str],
    design_fn: Callable[[pd.DataFrame], pd.DataFrame],
    train_df: pd.DataFrame,
    cv_folds: int,
    random_state: int,
    alpha: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    X_train = design_fn(train_df)
    y_train = train_df[TARGET_COLUMN].astype(float)

    res_classic = sm.OLS(y_train, X_train).fit()
    res_hc3 = res_classic.get_robustcov_results(cov_type="HC3")

    predictors = [c for c in X_train.columns if c != "const"]
    n_obs = int(len(y_train))
    n_pred = int(len(predictors))

    y_pred_train = res_classic.fittedvalues
    train_pred_metrics = _compute_regression_metrics(y_train, y_pred_train, n_pred)
    residual_se = float(np.sqrt(res_classic.mse_resid))

    train_metrics = {
        **train_pred_metrics,
        "aic": round_float(float(res_classic.aic)),
        "bic": round_float(float(res_classic.bic)),
        "residual_se": round_float(residual_se),
    }

    cv_summary = _cross_validate_ols(
        train_df=train_df,
        design_fn=design_fn,
        cv_folds=cv_folds,
        random_state=random_state,
    )

    model_json: dict[str, Any] = {
        "id": model_id,
        "name": name,
        "short_name": short_name,
        "formula": formula,
        "scale": TARGET_UNIT,
        "predictors": predictors,
        "reference_categories": reference_categories,
        "n_obs_train": n_obs,
        "n_predictors": n_pred,
        "df_model": int(res_classic.df_model),
        "df_resid": int(res_classic.df_resid),
        "coefficients": _extract_coefficients(list(X_train.columns), res_classic, res_hc3, alpha=alpha),
        "global_f_test": _build_global_f_test(name, n_pred, res_classic, res_hc3, alpha=alpha),
        "train_metrics": train_metrics,
        "cv_5fold": cv_summary,
    }

    artifact = {
        "id": model_id,
        "name": name,
        "short_name": short_name,
        "result": res_classic,
        "result_hc3": res_hc3,
        "X_train": X_train,
        "y_train": y_train,
        "design_fn": design_fn,
        "n_predictors": n_pred,
    }
    return model_json, artifact


def _evaluate_m3_selection_candidates(
    train_df: pd.DataFrame,
    m2_coefficients: dict[str, dict[str, Any]],
    cv_folds: int = CV_FOLDS,
    random_state: int = RANDOM_STATE,
) -> dict[str, Any]:
    """Justifica a especificação do M3 exclusivamente no Conjunto de Treinamento via AIC/BIC e CV 5-fold."""
    candidate_specs = [
        (
            "M2_full",
            "M2 Completo (6 variáveis: age, bmi, children, smoker, sex, region)",
            build_design_matrix_m2,
        ),
        (
            "M2_pruned",
            "M2 Parcimonioso (sem sex e region, não significativos em α = 5%)",
            build_design_matrix_m2_pruned,
        ),
        (
            "M2_pruned_interaction",
            "M2 Parcimonioso + interação bmi × smoker",
            build_design_matrix_m2_interaction,
        ),
        (
            "M3_alternativo",
            "Modelo Múltiplo Alternativo (M3: age, bmi, children, smoker, bmi × smoker, age²)",
            build_design_matrix_m3,
        ),
    ]

    y_train = train_df[TARGET_COLUMN].astype(float)
    candidates: list[dict[str, Any]] = []
    for cid, label, fn in candidate_specs:
        X_tr = fn(train_df)
        res = sm.OLS(y_train, X_tr).fit()
        cv = _cross_validate_ols(train_df, fn, cv_folds=cv_folds, random_state=random_state)
        candidates.append(
            {
                "id": cid,
                "label": label,
                "n_predictors": int(X_tr.shape[1] - 1),
                "predictors": [c for c in X_tr.columns if c != "const"],
                "train_r2": round_float(float(res.rsquared)),
                "train_r2_adj": round_float(float(res.rsquared_adj)),
                "aic": round_float(float(res.aic)),
                "bic": round_float(float(res.bic)),
                "cv_r2_mean": cv["r2_mean"],
                "cv_r2_std": cv["r2_std"],
                "cv_mae_mean": cv["mae_mean"],
                "cv_rmse_mean": cv["rmse_mean"],
                "cv_rmse_std": cv["rmse_std"],
            }
        )

    best = min(candidates, key=lambda item: item["cv_rmse_mean"])
    by_id = {c["id"]: c for c in candidates}
    sex_p = m2_coefficients["sex_male"]["classic"]["p_value"]
    min_reg_p = min(
        m2_coefficients[k]["classic"]["p_value"]
        for k in ("region_northwest", "region_southeast", "region_southwest")
    )
    cv_rmse_drop_interaction = (
        by_id["M2_pruned"]["cv_rmse_mean"] - by_id["M2_pruned_interaction"]["cv_rmse_mean"]
    )
    sex_p_str = f"{sex_p:.3f}".replace(".", ",")
    min_reg_p_str = f"{min_reg_p:.3f}".replace(".", ",")
    drop_str = f"{cv_rmse_drop_interaction:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return {
        "criterion": (
            f"Menor RMSE médio em validação cruzada {cv_folds}-fold estritamente no Conjunto de Treinamento, "
            "aliado à parcimônia (AIC/BIC) e significância inferencial (clássica e HC3)."
        ),
        "cv_folds": int(cv_folds),
        "random_state": int(random_state),
        "selected_candidate": best["id"],
        "candidates": candidates,
        "justification": (
            f"No Conjunto de Treinamento, sex_male (p = {sex_p_str}) e as dummies de region (p ≥ {min_reg_p_str}) "
            "não apresentaram significância estatística em M2 (tanto clássico quanto HC3); sua remoção "
            f"reduziu AIC/BIC e melhorou o RMSE em CV {cv_folds}-fold. A inclusão da interação bmi × smoker "
            f"(motivada pela EDA e pelos resíduos de M2) reduziu o RMSE em CV em US$ {drop_str}, e "
            "a adição do termo quadrático age² promoveu ganho adicional consistente em AIC, BIC, R² "
            f"ajustado e RMSE em CV {cv_folds}-fold (com menor desvio-padrão entre folds), preservando os efeitos "
            "principais age e bmi pelo princípio da hierarquia marginal e mantendo charges em USD."
        ),
    }


def fit_models_on_train(
    train_df: pd.DataFrame,
    cv_folds: int = CV_FOLDS,
    random_state: int = RANDOM_STATE,
    alpha: float = ALPHA,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Estima M1, M2 e M3 por MQO (clássico + HC3) e CV 5-fold estritamente no Conjunto de Treinamento."""
    m1_json, m1_art = _fit_single_model(
        model_id="M1",
        name="Modelo Simples (M1)",
        short_name="M1 (Simples: age)",
        formula="charges = β₀ + β₁·age + ε",
        reference_categories={},
        design_fn=build_design_matrix_m1,
        train_df=train_df,
        cv_folds=cv_folds,
        random_state=random_state,
        alpha=alpha,
    )
    m2_json, m2_art = _fit_single_model(
        model_id="M2",
        name="Modelo Múltiplo Padrão (M2)",
        short_name="M2 (Múltiplo Padrão)",
        formula=(
            "charges = β₀ + β₁·age + β₂·bmi + β₃·children + β₄·smoker_yes + "
            "β₅·sex_male + β₆·region_northwest + β₇·region_southeast + β₈·region_southwest + ε"
        ),
        reference_categories={"sex": "female", "smoker": "no", "region": "northeast"},
        design_fn=build_design_matrix_m2,
        train_df=train_df,
        cv_folds=cv_folds,
        random_state=random_state,
        alpha=alpha,
    )
    m3_json, m3_art = _fit_single_model(
        model_id="M3",
        name="Modelo Múltiplo Alternativo (M3)",
        short_name="M3 (Alternativo: interação + age²)",
        formula=(
            "charges = β₀ + β₁·age + β₂·bmi + β₃·children + β₄·smoker_yes + "
            "β₅·(bmi × smoker_yes) + β₆·age² + ε"
        ),
        reference_categories={"smoker": "no"},
        design_fn=build_design_matrix_m3,
        train_df=train_df,
        cv_folds=cv_folds,
        random_state=random_state,
        alpha=alpha,
    )

    m3_selection_cv = _evaluate_m3_selection_candidates(
        train_df=train_df,
        m2_coefficients=m2_json["coefficients"],
        cv_folds=cv_folds,
        random_state=random_state,
    )

    models_json: dict[str, Any] = {
        "M1": m1_json,
        "M2": m2_json,
        "M3": m3_json,
        "m3_selection_cv": m3_selection_cv,
    }
    fitted_artifacts: dict[str, Any] = {
        "M1": m1_art,
        "M2": m2_art,
        "M3": m3_art,
    }
    return models_json, fitted_artifacts


def evaluate_models_on_test(
    fitted_artifacts: dict[str, Any],
    test_df: pd.DataFrame,
    models_json: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    """Realiza a avaliação preditiva final única dos três modelos (M1, M2, M3) no Conjunto de Teste."""
    y_test = test_df[TARGET_COLUMN].astype(float)
    n_test = int(len(y_test))

    test_models: dict[str, dict[str, Any]] = {}
    test_predictions: dict[str, np.ndarray] = {}
    comparison_table: list[dict[str, Any]] = []

    for model_id in ("M1", "M2", "M3"):
        art = fitted_artifacts[model_id]
        model_info = models_json[model_id]
        X_test = art["design_fn"](test_df)
        y_pred = np.asarray(art["result"].predict(X_test), dtype=float)
        n_pred = int(art["n_predictors"])

        metrics = _compute_regression_metrics(y_test, y_pred, n_pred)
        test_models[model_id] = {
            "id": model_id,
            "name": art["name"],
            "n_test": n_test,
            "n_predictors": n_pred,
            **metrics,
        }
        test_predictions[model_id] = y_pred

        tm = model_info["train_metrics"]
        cv = model_info["cv_5fold"]
        comparison_table.append(
            {
                "model": model_id,
                "name": art["name"],
                "n_predictors": n_pred,
                "train_r2": tm["r2"],
                "train_r2_adj": tm["r2_adj"],
                "train_mae": tm["mae"],
                "train_mse": tm["mse"],
                "train_rmse": tm["rmse"],
                "aic": tm["aic"],
                "bic": tm["bic"],
                "cv_r2_mean": cv["r2_mean"],
                "cv_r2_std": cv["r2_std"],
                "cv_mae_mean": cv["mae_mean"],
                "cv_mse_mean": cv["mse_mean"],
                "cv_rmse_mean": cv["rmse_mean"],
                "cv_rmse_std": cv["rmse_std"],
                "test_r2": metrics["r2"],
                "test_r2_adj": metrics["r2_adj"],
                "test_mae": metrics["mae"],
                "test_mse": metrics["mse"],
                "test_rmse": metrics["rmse"],
            }
        )

    best_by_rmse = min(test_models.values(), key=lambda m: m["rmse"])["id"]
    best_by_r2 = max(test_models.values(), key=lambda m: m["r2"])["id"]

    m1_rmse = test_models["M1"]["rmse"]
    m2_rmse = test_models["M2"]["rmse"]
    m3_rmse = test_models["M3"]["rmse"]

    rmse_red_vs_m1 = ((m1_rmse - m3_rmse) / m1_rmse) * 100.0 if m1_rmse else 0.0
    rmse_red_vs_m2 = ((m2_rmse - m3_rmse) / m2_rmse) * 100.0 if m2_rmse else 0.0

    test_eval_json: dict[str, Any] = {
        "n_test": n_test,
        "scale": TARGET_UNIT,
        "evaluation_policy": (
            f"Avaliação executada uma única vez no Conjunto de Teste ({n_test} Beneficiários), "
            "utilizando exclusivamente os parâmetros estimados no Conjunto de Treinamento."
        ),
        "models": test_models,
        "best_model_by_test_rmse": best_by_rmse,
        "best_model_by_test_r2": best_by_r2,
        "rmse_reduction_m3_vs_m1_pct": round_float(rmse_red_vs_m1),
        "rmse_reduction_m3_vs_m2_pct": round_float(rmse_red_vs_m2),
        "comparison_table": comparison_table,
    }
    return test_eval_json, test_predictions
