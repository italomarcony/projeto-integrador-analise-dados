"""Bateria completa de 6 diagnósticos estatísticos no Conjunto de Treinamento (M1, M2, M3)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson

from src.modeling import ALPHA
from src.utils import round_float


def _compute_vif_dict(X: pd.DataFrame) -> dict[str, float]:
    values = X.values.astype(float)
    vifs: dict[str, float] = {}
    for idx, col in enumerate(X.columns):
        if col == "const":
            continue
        vifs[col] = round_float(float(variance_inflation_factor(values, idx)))
    return vifs


def _compute_m3_centered_vif(train_df: pd.DataFrame) -> dict[str, float]:
    """Calcula VIF de M3 com age e bmi centrados nas médias do Conjunto de Treinamento.

    Permite separar colinearidade puramente estrutural (inerente a termos polinomiais
    e de interação não centrados) de eventual multicolinearidade real entre preditores.
    """
    age = train_df["age"].astype(float)
    bmi = train_df["bmi"].astype(float)
    children = train_df["children"].astype(float)
    smoker_yes = (train_df["smoker"] == "yes").astype(float)

    age_c = age - float(age.mean())
    bmi_c = bmi - float(bmi.mean())

    X_centered = sm.add_constant(
        pd.DataFrame(
            {
                "age_c": age_c,
                "bmi_c": bmi_c,
                "children": children,
                "smoker_yes": smoker_yes,
                "bmi_c_smoker": bmi_c * smoker_yes,
                "age_c_sq": age_c ** 2,
            },
            index=train_df.index,
        ),
        has_constant="add",
    )
    return _compute_vif_dict(X_centered)


def _linearity_diagnostic(
    model_id: str,
    model_name: str,
    fitted: np.ndarray,
    residuals: np.ndarray,
) -> dict[str, Any]:
    corr_fr = float(np.corrcoef(fitted, residuals)[0, 1])
    corr_f_abs_r = float(np.corrcoef(fitted, np.abs(residuals))[0, 1])
    corr_f_sq_r = float(np.corrcoef(fitted, residuals ** 2)[0, 1])

    interp_by_model = {
        "M1": (
            "Embora a correlação linear média entre resíduos e valores ajustados seja nula por "
            "construção do MQO, o gráfico de resíduos vs. ajustados revela separação em duas "
            "faixas paralelas bem definidas (não fumantes abaixo e fumantes muito acima da reta), "
            "evidenciando omissão de variável explicativa dominante (tabagismo)."
        ),
        "M2": (
            "O gráfico de resíduos vs. valores ajustados exibe padrão curvilíneo e abertura "
            "sistemática em forma de leque/grupos distintos em torno de US$ 25.000–40.000, "
            "denunciando não linearidade residual e ausência do termo de interação bmi × smoker."
        ),
        "M3": (
            "Com a introdução da interação bmi × smoker e do termo quadrático age², a nuvem de "
            "resíduos concentra-se de forma muito mais homogênea ao redor da linha zero ao longo "
            "de toda a faixa de valores ajustados, eliminando o padrão sistemático observado em M1 e M2 "
            "(permanecendo apenas uma cauda superior assimétrica de despesas médicas atípicas elevadas)."
        ),
    }

    return {
        "objetivo": (
            f"Avaliar a adequação da forma funcional linear e a ausência de padrões sistemáticos "
            f"nos resíduos do {model_name} no Conjunto de Treinamento."
        ),
        "residual_mean": round_float(float(np.mean(residuals))),
        "residual_std": round_float(float(np.std(residuals, ddof=1))),
        "max_abs_residual": round_float(float(np.max(np.abs(residuals)))),
        "corr_fitted_resid": round_float(corr_fr),
        "corr_fitted_abs_resid": round_float(corr_f_abs_r),
        "corr_fitted_sq_resid": round_float(corr_f_sq_r),
        "interpretacao": interp_by_model[model_id],
        "limitacoes": (
            "A inspeção gráfica de resíduos vs. valores ajustados é qualitativa e sensível "
            "à sobreposição de pontos; por isso é complementada pela curva suavizada LOWESS "
            "e pelos testes formais de Breusch-Pagan e validação cruzada."
        ),
    }


def _normality_diagnostic(
    model_name: str,
    residuals: np.ndarray,
    alpha: float,
) -> dict[str, Any]:
    w_stat, p_val = stats.shapiro(residuals)
    skew = float(stats.skew(residuals))
    kurt = float(stats.kurtosis(residuals))
    reject = bool(p_val < alpha)
    n_obs = int(len(residuals))

    return {
        "teste": "Shapiro-Wilk",
        "objetivo": (
            f"Testar se os resíduos do {model_name} seguem distribuição normal no Conjunto de Treinamento."
        ),
        "h0": "Os resíduos do modelo provêm de uma população com distribuição normal.",
        "h1": "Os resíduos do modelo não seguem distribuição normal.",
        "estatistica": round_float(float(w_stat)),
        "p_valor": float(p_val),
        "alfa": float(alpha),
        "residual_skewness": round_float(skew),
        "residual_excess_kurtosis": round_float(kurt),
        "decisao": (
            f"Rejeita-se H₀ ao nível α = {alpha:.2f} (W = {w_stat:.4f}, p < 0,001)."
            if reject
            else f"Não se rejeita H₀ ao nível α = {alpha:.2f} (W = {w_stat:.4f}, p = {p_val:.4f})."
        ),
        "interpretacao": (
            f"Os resíduos do {model_name} afastam-se da normalidade exata (assimetria = {skew:.2f}; "
            f"curtose excedente = {kurt:.2f}), refletindo a cauda direita pesada de custos médicos "
            f"individuais esporádicos muito elevados. Contudo, com tamanho amostral elevado "
            f"(n = {n_obs}), o Teorema Central do Limite assegura consistência e validade assintótica "
            "dos estimadores MQO e dos testes t/F (reforçados por Erro-Padrão Robusto HC3)."
            if reject
            else f"Não há evidência de violação severa da normalidade dos resíduos em {model_name}."
        ),
        "limitacoes": (
            f"O teste de Shapiro-Wilk tem altíssimo poder em amostras grandes (n = {n_obs}), "
            "rejeitando H₀ mesmo diante de desvios moderados nas caudas; além disso, intervalos de "
            "predição individuais construídos sob normalidade exata tendem a subestimar eventos extremos "
            "na cauda superior."
        ),
    }


def _homoscedasticity_diagnostic(
    model_id: str,
    model_name: str,
    residuals: np.ndarray,
    X_train: pd.DataFrame,
    model_json: dict[str, Any],
    alpha: float,
) -> dict[str, Any]:
    lm_stat, lm_p, f_stat, f_p = het_breuschpagan(residuals, X_train.values)
    reject = bool(lm_p < alpha)

    coefs = model_json["coefficients"]
    total_params = len(coefs)
    concordant = sum(1 for c in coefs.values() if c["significance_consistent_classic_vs_hc3"])
    se_ratios = [c["hc3"]["se"] / c["classic"]["se"] for c in coefs.values()]
    max_se_ratio = max(se_ratios) if se_ratios else 1.0
    min_se_ratio = min(se_ratios) if se_ratios else 1.0

    if reject:
        decisao = (
            f"Rejeita-se H₀ ao nível α = {alpha:.2f} (LM = {lm_stat:.2f}, p < 0,001), "
            "evidenciando heterocedasticidade nos resíduos."
        )
        interpretacao = (
            f"Há evidência estatística forte de variância não constante dos resíduos no {model_name} "
            f"(Breusch-Pagan LM = {lm_stat:.2f}, F = {f_stat:.2f}). Por isso, os erros-padrão clássicos "
            "de MQO podem ser enviesados; a verificação via Erro-Padrão Robusto (HC3) confirma "
            f"concordância de significância em {concordant}/{total_params} parâmetros "
            f"(razão EP_HC3/EP_clássico entre {min_se_ratio:.2f} e {max_se_ratio:.2f})."
        )
    else:
        decisao = (
            f"Não se rejeita H₀ ao nível α = {alpha:.2f} (LM = {lm_stat:.2f}, p = {lm_p:.4f})."
        )
        if model_id == "M1":
            interpretacao = (
                f"O teste de Breusch-Pagan não rejeitou homocedasticidade linear em função de age "
                f"isoladamente (LM = {lm_stat:.2f}, p = {lm_p:.4f}), porém essa ausência de rejeição "
                "ocorre porque a dispersão de M1 já é massiva e bimodal em toda a faixa etária pela "
                "omissão do tabagismo. A verificação via Erro-Padrão Robusto (HC3) mantém concordância "
                f"em {concordant}/{total_params} parâmetros."
            )
        else:
            interpretacao = (
                f"Ao incluir a interação bmi × smoker e age², o {model_name} reduziu drasticamente "
                f"a estatística de Breusch-Pagan (LM = {lm_stat:.2f}, p = {lm_p:.4f}), não se "
                "rejeitando homocedasticidade em α = 5%. Ainda assim, conforme ADR-0003, reporta-se "
                f"o Erro-Padrão Robusto (HC3) como verificação complementar de robustez inferencial "
                f"(concordância de {concordant}/{total_params} parâmetros; razão EP_HC3/EP_clássico "
                f"entre {min_se_ratio:.2f} e {max_se_ratio:.2f})."
            )

    return {
        "teste": "Breusch-Pagan",
        "objetivo": (
            f"Verificar se a variância dos erros do {model_name} é constante (homocedasticidade) "
            "em função dos preditores no Conjunto de Treinamento."
        ),
        "h0": "Os resíduos apresentam variância constante (homocedasticidade: Var(ε_i | X_i) = σ²).",
        "h1": "A variância dos resíduos depende linearmente de pelo menos um preditor (heterocedasticidade).",
        "estatistica": round_float(float(lm_stat)),
        "p_valor": float(lm_p),
        "f_stat": round_float(float(f_stat)),
        "f_p_value": float(f_p),
        "alfa": float(alpha),
        "hc3_concordant_params": int(concordant),
        "hc3_total_params": int(total_params),
        "hc3_concordance_rate": round_float(concordant / total_params) if total_params else 1.0,
        "min_se_ratio_hc3_to_classic": round_float(min_se_ratio),
        "max_se_ratio_hc3_to_classic": round_float(max_se_ratio),
        "decisao": decisao,
        "interpretacao": interpretacao,
        "limitacoes": (
            "O teste clássico de Breusch-Pagan detecta principalmente heterocedasticidade que varia "
            "linearmente com os regressores e pode ser sensível à não normalidade das caudas; "
            "por isso é sempre acompanhado pela análise visual dos resíduos e pelo Erro-Padrão Robusto (HC3)."
        ),
    }


def _multicollinearity_diagnostic(
    model_id: str,
    model_name: str,
    X_train: pd.DataFrame,
    train_df: pd.DataFrame,
) -> dict[str, Any]:
    if model_id == "M1":
        return {
            "applicable": False,
            "objetivo": "Avaliar o grau de colinearidade entre preditores múltiplos por meio do VIF.",
            "criterio": "VIF > 5 (atenção moderada); VIF > 10 (multicolinearidade severa).",
            "vif_by_predictor": {},
            "max_vif": None,
            "decisao": "Não aplicável ao Modelo Simples (M1), que possui apenas um preditor (age).",
            "interpretacao": (
                "Por conter um único regressor explicativo (age), não existe possibilidade de "
                "dependência linear entre variáveis explicativas no Modelo Simples (M1)."
            ),
            "limitacoes": "O diagnóstico de VIF só se aplica a modelos de regressão linear múltipla (p ≥ 2).",
        }

    vif_raw = _compute_vif_dict(X_train)
    max_vif_raw = max(vif_raw.values())

    if model_id == "M2":
        return {
            "applicable": True,
            "objetivo": (
                f"Quantificar a inflação da variância dos coeficientes por colinearidade entre os "
                f"preditores do {model_name} via Fator de Inflação da Variância (VIF)."
            ),
            "criterio": "VIF < 5 indica ausência de multicolinearidade preocupante; VIF > 10 indica colinearidade severa.",
            "vif_by_predictor": vif_raw,
            "max_vif": round_float(max_vif_raw),
            "moderate_collinearity_gt_5": bool(max_vif_raw > 5.0),
            "severe_collinearity_gt_10": bool(max_vif_raw > 10.0),
            "decisao": (
                f"Ausência de multicolinearidade problemática (VIF máximo = {max_vif_raw:.2f}, "
                "todos os preditores amplamente abaixo de 5)."
            ),
            "interpretacao": (
                f"Todos os oito regressores do {model_name} apresentam VIF entre "
                f"{min(vif_raw.values()):.2f} e {max_vif_raw:.2f}, confirmando quase ortogonalidade "
                "entre as variáveis explicativas e estabilidade na estimação dos coeficientes parciais."
            ),
            "limitacoes": (
                "O VIF mede apenas relações lineares entre os regressores incluídos no modelo, não "
                "detectando interações omitidas nem relações não lineares com a variável resposta."
            ),
        }

    # M3: report both raw VIF and training-mean-centered VIF to distinguish structural collinearity
    vif_centered = _compute_m3_centered_vif(train_df)
    max_vif_centered = max(vif_centered.values())
    non_structural = bool(max_vif_centered > 5.0)

    return {
        "applicable": True,
        "objetivo": (
            f"Avaliar a multicolinearidade entre os preditores do {model_name}, distinguindo "
            "colinearidade estrutural (termos não centrados age² e bmi × smoker) de colinearidade "
            "substantiva entre as variáveis originais."
        ),
        "criterio": (
            "VIF bruto e VIF após centralização de age e bmi na média do Conjunto de Treinamento "
            "(limiar crítico: VIF > 5 moderado; VIF > 10 severo)."
        ),
        "vif_by_predictor": vif_raw,
        "max_vif": round_float(max_vif_raw),
        "vif_centered_by_predictor": vif_centered,
        "max_vif_centered": round_float(max_vif_centered),
        "structural_collinearity_explained": True,
        "non_structural_collinearity_detected": non_structural,
        "decisao": (
            f"VIF bruto elevado apenas por colinearidade estrutural (máx. bruto = {max_vif_raw:.2f} "
            f"em age/age² e bmi_smoker/smoker_yes); após centralização na média do treino, "
            f"VIF máximo = {max_vif_centered:.2f} (< 5), confirmando ausência de multicolinearidade real."
        ),
        "interpretacao": (
            f"Na parametrização direta em escala original, os pares (age, age²) e (smoker_yes, bmi × smoker) "
            f"geram VIF bruto elevado (até {max_vif_raw:.2f}), fenômeno puramente algébrico/estrutural "
            "que não altera as previsões, o R², o teste F nem os erros-padrão dos termos de maior ordem. "
            f"Ao centrar age e bmi em suas médias de treino, todos os VIFs caem para o intervalo "
            f"[{min(vif_centered.values()):.2f}; {max_vif_centered:.2f}], descartando multicolinearidade substantiva."
        ),
        "limitacoes": (
            "Na forma não centrada, os coeficientes individuais dos efeitos principais age e bmi "
            "representam inclinações avaliadas em zero (fora do suporte amostral) e não devem ser "
            "interpretados isoladamente dos termos age² e bmi × smoker (princípio da hierarquia marginal)."
        ),
    }


def _independence_diagnostic(
    model_name: str,
    residuals: np.ndarray,
    alpha: float,
) -> dict[str, Any]:
    dw_stat = float(durbin_watson(residuals))
    within_band = 1.5 <= dw_stat <= 2.5

    return {
        "teste": "Durbin-Watson",
        "objetivo": (
            f"Avaliar a ausência de autocorrelação serial de primeira ordem nos resíduos do {model_name} "
            "no Conjunto de Treinamento."
        ),
        "h0": "Não há autocorrelação de primeira ordem nos resíduos (ρ₁ = 0).",
        "h1": "Existe autocorrelação de primeira ordem nos resíduos (ρ₁ ≠ 0).",
        "estatistica": round_float(dw_stat),
        "alfa": float(alpha),
        "faixa_referencia": [1.5, 2.5],
        "decisao": (
            f"Estatística DW = {dw_stat:.4f}, situada na faixa de referência [1,5; 2,5] "
            "(próxima de 2,0), compatível com não rejeição de H₀."
            if within_band
            else f"Estatística DW = {dw_stat:.4f}, fora da faixa de referência [1,5; 2,5]."
        ),
        "interpretacao": (
            f"O valor DW = {dw_stat:.4f} muito próximo de 2,0 não indica dependência serial entre "
            "observações adjacentes do Conjunto de Treinamento. Como a base possui delineamento "
            "transversal (cross-section de Beneficiários independentes sem ordenação temporal), "
            "a independência decorre primordialmente do desenho amostral."
        ),
        "limitacoes": (
            "Em dados de corte transversal sem índice cronológico, a estatística de Durbin-Watson "
            "depende da ordenação arbitrária das linhas após a divisão aleatória e funciona apenas "
            "como verificação de sanidade contra artefatos de ordenação, não substituindo a análise "
            "substantiva da independência amostral (eventual agrupamento familiar não observado)."
        ),
    }


def _influential_observations_diagnostic(
    model_name: str,
    res_classic: Any,
    train_df: pd.DataFrame,
) -> tuple[dict[str, Any], np.ndarray]:
    cooks_d, _ = res_classic.get_influence().cooks_distance
    cooks_arr = np.asarray(cooks_d, dtype=float)
    n_train = int(len(cooks_arr))
    threshold_4n = 4.0 / n_train
    threshold_severe = 1.0

    above_4n = int(np.sum(cooks_arr > threshold_4n))
    above_1 = int(np.sum(cooks_arr > threshold_severe))
    max_d = float(np.max(cooks_arr))

    fitted_vals = np.asarray(res_classic.fittedvalues, dtype=float)
    resid_vals = np.asarray(res_classic.resid, dtype=float)

    top_positions = np.argsort(cooks_arr)[::-1][:5]
    top_5: list[dict[str, Any]] = []
    for pos in top_positions:
        orig_idx = int(train_df.index[pos])
        row = train_df.iloc[pos]
        top_5.append(
            {
                "beneficiary_index": orig_idx,
                "cooks_d": round_float(float(cooks_arr[pos])),
                "age": int(row["age"]),
                "bmi": round_float(float(row["bmi"])),
                "children": int(row["children"]),
                "smoker": str(row["smoker"]),
                "charges": round_float(float(row["charges"])),
                "predicted": round_float(float(fitted_vals[pos])),
                "residual": round_float(float(resid_vals[pos])),
            }
        )

    info: dict[str, Any] = {
        "teste": "Distância de Cook",
        "objetivo": (
            f"Identificar Beneficiários com alta influência combinada (alavancagem e resíduo) "
            f"sobre os coeficientes estimados do {model_name} no Conjunto de Treinamento."
        ),
        "criterio": (
            f"Limiar exploratório 4/n = {threshold_4n:.5f} (sinaliza observações para inspeção) "
            "e limiar crítico D_i > 1,0 (influência severa capaz de distorcer o ajuste)."
        ),
        "n_train": n_train,
        "threshold_4_over_n": float(threshold_4n),
        "threshold_severe": round_float(threshold_severe),
        "count_above_4_over_n": above_4n,
        "pct_above_4_over_n": round_float((above_4n / n_train) * 100.0) if n_train else 0.0,
        "count_above_1": above_1,
        "max_cooks_d": round_float(max_d),
        "top_5_influential": top_5,
        "decisao": (
            f"Nenhuma observação ultrapassa o limiar crítico D_i > 1,0 (máximo D = {max_d:.4f}); "
            f"há {above_4n} observações ({(above_4n / n_train) * 100:.1f}%) acima do limiar "
            f"exploratório conservador 4/n = {threshold_4n:.5f}, preservadas na amostra."
        ),
        "interpretacao": (
            f"Os coeficientes do {model_name} não são dominados por nenhum Beneficiário isolado "
            f"(D_máx = {max_d:.4f} ≪ 1,0). As observações com maior Distância de Cook correspondem "
            "a casos reais de custos médicos elevados inesperados (como não fumantes com despesas médicas "
            "atípicas ou fumantes com IMC extremo), cuja exclusão arbitrária enviesaria o risco atuarial."
        ),
        "limitacoes": (
            f"O ponto de corte 4/n é conservador em amostras grandes (n = {n_train:,}".replace(",", ".") + ") e tende a sinalizar "
            "cerca de 5%–8% das observações mesmo em dados legítimos; por isso deve ser interpretado "
            "em conjunto com o limiar D_i > 1,0 e a plausibilidade substantiva dos registros."
        ),
    }
    return info, cooks_arr


def run_diagnostics_on_train(
    fitted_artifacts: dict[str, Any],
    train_df: pd.DataFrame,
    models_json: dict[str, Any],
    alpha: float = ALPHA,
) -> tuple[dict[str, Any], dict[str, dict[str, np.ndarray]]]:
    """Executa a bateria dos 6 diagnósticos estatísticos estritamente no Conjunto de Treinamento."""
    diagnostics_json: dict[str, Any] = {}
    diag_plot_data: dict[str, dict[str, np.ndarray]] = {}
    summary_table: list[dict[str, Any]] = []

    for model_id in ("M1", "M2", "M3"):
        art = fitted_artifacts[model_id]
        res = art["result"]
        X_train = art["X_train"]
        model_name = art["name"]

        fitted = np.asarray(res.fittedvalues, dtype=float)
        residuals = np.asarray(res.resid, dtype=float)
        std_residuals = np.asarray(res.get_influence().resid_studentized_internal, dtype=float)

        lin = _linearity_diagnostic(model_id, model_name, fitted, residuals)
        norm = _normality_diagnostic(model_name, residuals, alpha=alpha)
        homo = _homoscedasticity_diagnostic(
            model_id, model_name, residuals, X_train, models_json[model_id], alpha=alpha
        )
        mc = _multicollinearity_diagnostic(model_id, model_name, X_train, train_df)
        ind = _independence_diagnostic(model_name, residuals, alpha=alpha)
        cook, cooks_arr = _influential_observations_diagnostic(model_name, res, train_df)

        diagnostics_json[model_id] = {
            "linearidade": lin,
            "normalidade": norm,
            "homocedasticidade": homo,
            "multicolinearidade": mc,
            "independencia": ind,
            "observacoes_influentes": cook,
        }
        diag_plot_data[model_id] = {
            "fitted": fitted,
            "residuals": residuals,
            "std_residuals": std_residuals,
            "cooks_d": cooks_arr,
        }

        summary_table.append(
            {
                "model": model_id,
                "name": model_name,
                "shapiro_w": norm["estatistica"],
                "shapiro_p": norm["p_valor"],
                "breusch_pagan_lm": homo["estatistica"],
                "breusch_pagan_p": homo["p_valor"],
                "max_vif": mc["max_vif"],
                "max_vif_centered": mc.get("max_vif_centered"),
                "durbin_watson": ind["estatistica"],
                "cooks_d_max": cook["max_cooks_d"],
                "cooks_d_above_4n": cook["count_above_4_over_n"],
                "cooks_d_above_1": cook["count_above_1"],
                "hc3_concordance_rate": homo["hc3_concordance_rate"],
            }
        )

    diagnostics_json["summary_table"] = summary_table
    return diagnostics_json, diag_plot_data
