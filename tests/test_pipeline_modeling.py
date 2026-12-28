"""Testes comportamentais da Seam 1 para divisão treino/teste, modelagem (M1-M3), diagnósticos, HC3 e avaliação em teste."""

from pathlib import Path
import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = REPO_ROOT / "data" / "raw" / "insurance.csv"


def test_deterministic_split_80_20_has_zero_overlap_and_prevents_data_leakage():
    """Divisão 80/20 determinística (1.069 treino / 268 teste) sem interseção e imune a Vazamento de Dados."""
    from src.data import prepare_base_tratada
    from src.modeling import split_train_test

    base_tratada, _, _ = prepare_base_tratada(RAW_CSV)

    train_1, test_1, meta_1 = split_train_test(base_tratada, test_size=0.20, random_state=42)
    train_2, test_2, meta_2 = split_train_test(base_tratada, test_size=0.20, random_state=42)

    assert len(train_1) == 1069
    assert len(test_1) == 268
    assert len(train_1) + len(test_1) == 1337

    train_idx = set(train_1.index.tolist())
    test_idx = set(test_1.index.tolist())
    assert len(train_idx & test_idx) == 0
    assert train_idx | test_idx == set(range(1337))

    # Reprodutibilidade determinística exata
    assert train_1.index.tolist() == train_2.index.tolist()
    assert test_1.index.tolist() == test_2.index.tolist()
    assert meta_1 == meta_2

    assert meta_1["n_total"] == 1337
    assert meta_1["n_train"] == 1069
    assert meta_1["n_test"] == 268
    assert meta_1["test_size"] == pytest.approx(0.20)
    assert meta_1["random_state"] == 42
    assert meta_1["index_overlap_count"] == 0
    assert len(meta_1["train_indices_sha256"]) == 64
    assert len(meta_1["test_indices_sha256"]) == 64


def test_train_only_ols_models_m1_m2_m3_export_classic_hc3_inference_and_cv_selection():
    """Estimação MQO de M1, M2 e M3 no Conjunto de Treinamento exporta inferência clássica, HC3, F global e CV 5-fold."""
    from src.data import prepare_base_tratada
    from src.modeling import fit_models_on_train, split_train_test

    base_tratada, _, _ = prepare_base_tratada(RAW_CSV)
    train_df, test_df, _ = split_train_test(base_tratada, test_size=0.20, random_state=42)

    # Anti-vazamento: alterar completamente o Conjunto de Teste não pode afetar estimação ou CV
    models_json, fitted = fit_models_on_train(train_df, cv_folds=5, random_state=42, alpha=0.05)

    assert set(models_json.keys()) == {"M1", "M2", "M3", "m3_selection_cv"}
    assert set(fitted.keys()) == {"M1", "M2", "M3"}

    # Todos os modelos mantêm Custo Médico Individual na escala original em USD (ADR-0003)
    for model_key in ("M1", "M2", "M3"):
        m = models_json[model_key]
        assert m["scale"] == "USD"
        assert m["n_obs_train"] == 1069
        assert "formula" in m
        assert "predictors" in m
        assert "reference_categories" in m

        # Teste F global com todos os 8 itens obrigatórios da rubrica
        f_test = m["global_f_test"]
        for field in (
            "objetivo",
            "h0",
            "h1",
            "estatistica",
            "p_valor",
            "alfa",
            "decisao",
            "interpretacao",
            "limitacoes",
        ):
            assert field in f_test, f"Campo {field} ausente no teste F global de {model_key}"
        assert f_test["alfa"] == pytest.approx(0.05)
        assert f_test["p_valor"] < 0.001

        # Inferência clássica e HC3 por coeficiente
        for param_name, coef in m["coefficients"].items():
            assert "estimate" in coef
            for cov_key in ("classic", "hc3"):
                block = coef[cov_key]
                assert block["se"] > 0.0
                assert block["ci_lower"] < coef["estimate"] < block["ci_upper"]
                assert 0.0 <= block["p_value"] <= 1.0
                assert isinstance(block["significant_at_05"], bool)
            # Mesmo ponto estimado entre MQO clássico e HC3
            assert isinstance(coef["significance_consistent_classic_vs_hc3"], bool)

        # Métricas de ajuste no treino
        tm = m["train_metrics"]
        for metric in ("r2", "r2_adj", "mae", "mse", "rmse", "aic", "bic", "residual_se"):
            assert metric in tm
        assert tm["rmse"] == pytest.approx(tm["mse"] ** 0.5, rel=1e-6)
        assert 0.0 < tm["r2_adj"] <= tm["r2"] < 1.0

        # Validação cruzada 5-fold no treino
        cv = m["cv_5fold"]
        assert cv["n_splits"] == 5
        assert len(cv["fold_metrics"]) == 5
        assert cv["rmse_mean"] > 0.0
        assert cv["rmse_std"] >= 0.0
        assert cv["mse_mean"] > 0.0
        assert cv["mae_mean"] > 0.0

    # Especificação exata dos preditores e categorias de referência
    assert models_json["M1"]["predictors"] == ["age"]
    assert models_json["M2"]["predictors"] == [
        "age",
        "bmi",
        "children",
        "smoker_yes",
        "sex_male",
        "region_northwest",
        "region_southeast",
        "region_southwest",
    ]
    assert models_json["M2"]["reference_categories"] == {
        "sex": "female",
        "smoker": "no",
        "region": "northeast",
    }
    assert models_json["M3"]["predictors"] == [
        "age",
        "bmi",
        "children",
        "smoker_yes",
        "bmi_smoker",
        "age_sq",
    ]
    assert models_json["M3"]["reference_categories"] == {"smoker": "no"}

    # Invariantes numéricos conhecidos no Conjunto de Treinamento (n = 1.069)
    assert models_json["M1"]["train_metrics"]["r2"] == pytest.approx(0.0839, abs=0.002)
    assert models_json["M2"]["train_metrics"]["r2"] == pytest.approx(0.7299, abs=0.002)
    assert models_json["M3"]["train_metrics"]["r2"] == pytest.approx(0.8267, abs=0.002)

    # Progressão estrita M3 > M2 > M1 em R² ajustado de treino e CV RMSE
    assert (
        models_json["M1"]["train_metrics"]["r2_adj"]
        < models_json["M2"]["train_metrics"]["r2_adj"]
        < models_json["M3"]["train_metrics"]["r2_adj"]
    )
    assert (
        models_json["M3"]["cv_5fold"]["rmse_mean"]
        < models_json["M2"]["cv_5fold"]["rmse_mean"]
        < models_json["M1"]["cv_5fold"]["rmse_mean"]
    )

    # Em M2, sex_male e dummies de region não são estatisticamente significativos (p > 0,05)
    for non_sig in ("sex_male", "region_northwest", "region_southeast", "region_southwest"):
        assert models_json["M2"]["coefficients"][non_sig]["classic"]["p_value"] > 0.05
        assert models_json["M2"]["coefficients"][non_sig]["hc3"]["p_value"] > 0.05

    # Em M3, interação bmi_smoker e age_sq são altamente significativos tanto clássico quanto HC3
    for key_term in ("children", "smoker_yes", "bmi_smoker", "age_sq"):
        assert models_json["M3"]["coefficients"][key_term]["classic"]["p_value"] < 0.001
        assert models_json["M3"]["coefficients"][key_term]["hc3"]["p_value"] < 0.001

    # Seleção do M3 via CV 5-fold no treino justifica M3 sobre M2 completo, M2 podado e M2 podado + interação
    sel = models_json["m3_selection_cv"]
    assert sel["selected_candidate"] == "M3_alternativo"
    candidate_ids = [c["id"] for c in sel["candidates"]]
    assert candidate_ids == ["M2_full", "M2_pruned", "M2_pruned_interaction", "M3_alternativo"]
    rmses = {c["id"]: c["cv_rmse_mean"] for c in sel["candidates"]}
    assert rmses["M3_alternativo"] < rmses["M2_pruned_interaction"] < rmses["M2_pruned"] < rmses["M2_full"]

    import json as _json
    models_text = _json.dumps(models_json, ensure_ascii=False).lower()
    for forbidden in ("sinistro", "modelo final", "m3_final", "m3 final", "data leakage"):
        assert forbidden not in models_text, f"Termo proibido do GLOSSARY.md encontrado em models_json: {forbidden!r}"


def test_full_six_diagnostics_on_train_export_all_rubric_fields_and_expected_findings():
    """Bateria completa dos 6 diagnósticos no Conjunto de Treinamento para M1, M2 e M3 com todos os 8 itens da rubrica."""
    from src.data import prepare_base_tratada
    from src.diagnostics import run_diagnostics_on_train
    from src.modeling import fit_models_on_train, split_train_test

    base_tratada, _, _ = prepare_base_tratada(RAW_CSV)
    train_df, _, _ = split_train_test(base_tratada, test_size=0.20, random_state=42)
    models_json, fitted = fit_models_on_train(train_df)

    diagnostics_json, diag_plot_data = run_diagnostics_on_train(fitted, train_df, models_json, alpha=0.05)

    assert set(diagnostics_json.keys()) == {"M1", "M2", "M3", "summary_table"}
    assert set(diag_plot_data.keys()) == {"M1", "M2", "M3"}

    required_diag_keys = {
        "linearidade",
        "normalidade",
        "homocedasticidade",
        "multicolinearidade",
        "independencia",
        "observacoes_influentes",
    }
    rubric_8_fields = {
        "objetivo",
        "h0",
        "h1",
        "estatistica",
        "p_valor",
        "alfa",
        "decisao",
        "interpretacao",
        "limitacoes",
    }

    for model_key in ("M1", "M2", "M3"):
        d = diagnostics_json[model_key]
        assert set(d.keys()) == required_diag_keys

        # 1. Linearidade
        lin = d["linearidade"]
        assert abs(lin["residual_mean"]) < 1e-6
        assert abs(lin["corr_fitted_resid"]) < 1e-6
        assert "interpretacao" in lin

        # 2. Normalidade (Shapiro-Wilk) com todos os 8 itens da rubrica
        norm = d["normalidade"]
        assert rubric_8_fields.issubset(norm.keys())
        assert norm["alfa"] == pytest.approx(0.05)
        assert 0.0 < norm["estatistica"] < 1.0
        assert norm["p_valor"] < 0.001  # Todos os 3 modelos rejeitam normalidade estrita (cauda direita)

        # 3. Homocedasticidade (Breusch-Pagan) com todos os 8 itens da rubrica + HC3
        homo = d["homocedasticidade"]
        assert rubric_8_fields.issubset(homo.keys())
        assert homo["alfa"] == pytest.approx(0.05)
        assert homo["estatistica"] > 0.0
        assert "f_stat" in homo and "f_p_value" in homo
        assert "hc3_concordance_rate" in homo

        # 4. Multicolinearidade (VIF)
        mc = d["multicolinearidade"]
        assert "applicable" in mc
        assert "interpretacao" in mc
        assert "limitacoes" in mc

        # 5. Independência serial (Durbin-Watson)
        ind = d["independencia"]
        for field in ("objetivo", "h0", "h1", "estatistica", "alfa", "decisao", "interpretacao", "limitacoes"):
            assert field in ind
        assert 1.5 <= ind["estatistica"] <= 2.5

        # 6. Observações influentes (Distância de Cook)
        cook = d["observacoes_influentes"]
        assert cook["threshold_4_over_n"] == pytest.approx(4.0 / 1069.0, rel=1e-6)
        assert cook["threshold_severe"] == pytest.approx(1.0)
        assert cook["count_above_4_over_n"] > 0
        assert cook["count_above_1"] == 0
        assert 0.0 < cook["max_cooks_d"] < 1.0
        assert len(cook["top_5_influential"]) == 5
        for field in ("objetivo", "decisao", "interpretacao", "limitacoes"):
            assert field in cook

        # Arrays de apoio para figuras têm tamanho exato do Conjunto de Treinamento (1.069)
        pdata = diag_plot_data[model_key]
        assert len(pdata["fitted"]) == 1069
        assert len(pdata["residuals"]) == 1069
        assert len(pdata["std_residuals"]) == 1069
        assert len(pdata["cooks_d"]) == 1069

    # Verificações específicas esperadas por modelo
    assert diagnostics_json["M1"]["multicolinearidade"]["applicable"] is False

    # M2 tem heterocedasticidade severa sob Breusch-Pagan (p < 0,001) e VIF baixo (< 5)
    assert diagnostics_json["M2"]["homocedasticidade"]["p_valor"] < 0.001
    assert diagnostics_json["M2"]["multicolinearidade"]["applicable"] is True
    assert diagnostics_json["M2"]["multicolinearidade"]["max_vif"] < 2.0

    # M3 reduz drasticamente a estatística Breusch-Pagan frente a M2 e possui VIF centrado < 2
    assert (
        diagnostics_json["M3"]["homocedasticidade"]["estatistica"]
        < diagnostics_json["M2"]["homocedasticidade"]["estatistica"] * 0.25
    )
    assert diagnostics_json["M3"]["homocedasticidade"]["p_valor"] > 0.05
    mc_m3 = diagnostics_json["M3"]["multicolinearidade"]
    assert mc_m3["applicable"] is True
    assert mc_m3["max_vif"] > 10.0  # colinearidade estrutural de termos não centrados
    assert mc_m3["max_vif_centered"] < 2.0  # ausência de multicolinearidade não-estrutural
    assert mc_m3["structural_collinearity_explained"] is True
    assert mc_m3["non_structural_collinearity_detected"] is False

    # Tabela resumo cobre M1, M2, M3
    assert [row["model"] for row in diagnostics_json["summary_table"]] == ["M1", "M2", "M3"]

    import json as _json
    diag_text = _json.dumps(diagnostics_json, ensure_ascii=False).lower()
    for forbidden in ("sinistro", "modelo final", "m3_final", "m3 final", "data leakage"):
        assert forbidden not in diag_text, f"Termo proibido do GLOSSARY.md encontrado em diagnostics_json: {forbidden!r}"


def test_single_test_set_evaluation_compares_m1_m2_m3_in_usd_with_comparison_table():
    """Avaliação única no Conjunto de Teste (n = 268) via scikit-learn compara M1, M2 e M3 na mesma escala USD."""
    from src.data import prepare_base_tratada
    from src.modeling import evaluate_models_on_test, fit_models_on_train, split_train_test

    base_tratada, _, _ = prepare_base_tratada(RAW_CSV)
    train_df, test_df, _ = split_train_test(base_tratada, test_size=0.20, random_state=42)
    models_json, fitted = fit_models_on_train(train_df)

    test_eval_json, test_predictions = evaluate_models_on_test(fitted, test_df, models_json)

    assert test_eval_json["n_test"] == 268
    assert test_eval_json["scale"] == "USD"
    assert set(test_eval_json["models"].keys()) == {"M1", "M2", "M3"}
    assert set(test_predictions.keys()) == {"M1", "M2", "M3"}

    expected_p = {"M1": 1, "M2": 8, "M3": 6}
    for model_key, p in expected_p.items():
        m = test_eval_json["models"][model_key]
        assert m["n_test"] == 268
        assert m["n_predictors"] == p
        for metric in ("r2", "r2_adj", "mae", "mse", "rmse"):
            assert metric in m
        assert m["rmse"] == pytest.approx(m["mse"] ** 0.5, rel=1e-6)
        # Verifica fórmula independente do R² ajustado em teste: 1 - (1 - R²)*(n-1)/(n-p-1)
        expected_r2_adj = 1.0 - (1.0 - m["r2"]) * (268 - 1) / (268 - p - 1)
        assert m["r2_adj"] == pytest.approx(expected_r2_adj, abs=1e-5)
        assert len(test_predictions[model_key]) == 268

    # Ordem estrita de desempenho preditivo no Conjunto de Teste: M3 > M2 > M1
    m1_t = test_eval_json["models"]["M1"]
    m2_t = test_eval_json["models"]["M2"]
    m3_t = test_eval_json["models"]["M3"]
    assert m1_t["r2"] < m2_t["r2"] < m3_t["r2"]
    assert m1_t["r2_adj"] < m2_t["r2_adj"] < m3_t["r2_adj"]
    assert m3_t["rmse"] < m2_t["rmse"] < m1_t["rmse"]
    assert m3_t["mae"] < m2_t["mae"] < m1_t["mae"]

    assert test_eval_json["best_model_by_test_rmse"] == "M3"
    assert test_eval_json["best_model_by_test_r2"] == "M3"
    assert test_eval_json["rmse_reduction_m3_vs_m1_pct"] > 50.0
    assert test_eval_json["rmse_reduction_m3_vs_m2_pct"] > 15.0

    # Tabela comparativa consolidando Treino, CV 5-fold e Teste
    table = test_eval_json["comparison_table"]
    assert [row["model"] for row in table] == ["M1", "M2", "M3"]
    for row in table:
        for col in (
            "model",
            "name",
            "n_predictors",
            "train_r2",
            "train_r2_adj",
            "train_rmse",
            "train_mae",
            "aic",
            "bic",
            "cv_r2_mean",
            "cv_r2_std",
            "cv_rmse_mean",
            "cv_rmse_std",
            "cv_mae_mean",
            "test_r2",
            "test_r2_adj",
            "test_mae",
            "test_mse",
            "test_rmse",
        ):
            assert col in row


def test_modeling_and_diagnostic_figures_are_generated_at_300_dpi(tmp_path):
    """Gera as 5 figuras obrigatórias de modelagem, diagnóstico e avaliação em 300 dpi."""
    from PIL import Image
    from src.data import prepare_base_tratada
    from src.diagnostics import run_diagnostics_on_train
    from src.figures import generate_modeling_figures
    from src.modeling import evaluate_models_on_test, fit_models_on_train, split_train_test

    base_tratada, _, _ = prepare_base_tratada(RAW_CSV)
    train_df, test_df, _ = split_train_test(base_tratada, test_size=0.20, random_state=42)
    models_json, fitted = fit_models_on_train(train_df)
    diagnostics_json, diag_plot_data = run_diagnostics_on_train(fitted, train_df, models_json)
    test_eval_json, test_predictions = evaluate_models_on_test(fitted, test_df, models_json)

    figures_dir = tmp_path / "figures"
    fig_paths = generate_modeling_figures(
        train_df=train_df,
        test_df=test_df,
        fitted_artifacts=fitted,
        diag_plot_data=diag_plot_data,
        models_json=models_json,
        diagnostics_json=diagnostics_json,
        test_eval_json=test_eval_json,
        test_predictions=test_predictions,
        output_dir=figures_dir,
    )

    expected_keys = {
        "model_m1_reta_ajustada",
        "diag_residuos_ajustados",
        "diag_qqplot_residuos",
        "diag_distancia_cook",
        "eval_comparacao_modelos",
    }
    assert set(fig_paths.keys()) == expected_keys

    for key, path_str in fig_paths.items():
        path = Path(path_str)
        assert path.exists(), f"Figura ausente: {key} ({path})"
        assert path.suffix == ".png"
        assert path.stat().st_size > 20_000, f"Figura muito pequena: {key}"
        with Image.open(path) as img:
            assert img.format == "PNG"
            dpi = img.info.get("dpi")
            assert dpi is not None, f"DPI ausente em {key}"
            assert dpi[0] == pytest.approx(300.0, abs=1.0)
            assert dpi[1] == pytest.approx(300.0, abs=1.0)
            assert img.width >= 1500
            assert img.height >= 900


def test_full_pipeline_cli_is_deterministic_and_free_of_test_data_leakage(tmp_path):
    """CLI `python -m src.pipeline` exporta contrato JSON completo determinístico e imune a Vazamento de Dados."""
    import json
    import subprocess
    import sys
    import pandas as pd
    from src.data import prepare_base_tratada
    from src.modeling import split_train_test

    out_1 = tmp_path / "run1"
    out_2 = tmp_path / "run2"

    for out_dir in (out_1, out_2):
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.pipeline",
                "--raw-csv",
                str(RAW_CSV),
                "--processed-csv",
                str(out_dir / "insurance_tratada.csv"),
                "--results-json",
                str(out_dir / "results.json"),
                "--figures-dir",
                str(out_dir / "figures"),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"CLI falhou: {proc.stderr}"

    r1 = json.loads((out_1 / "results.json").read_text(encoding="utf-8"))
    r2 = json.loads((out_2 / "results.json").read_text(encoding="utf-8"))

    expected_top_keys = [
        "dataset",
        "audit",
        "descriptive",
        "correlations",
        "split",
        "models",
        "diagnostics",
        "test_evaluation",
        "figures",
    ]
    assert list(r1.keys()) == expected_top_keys
    assert len(r1["figures"]) == 10

    for section in (
        "dataset",
        "audit",
        "descriptive",
        "correlations",
        "split",
        "models",
        "diagnostics",
        "test_evaluation",
    ):
        assert r1[section] == r2[section], f"Diferença não determinística na seção {section}"

    # Teste comportamental anti-Vazamento de Dados:
    # Perturba exclusivamente as linhas que caem no Conjunto de Teste na Base Tratada
    # e confirma que estimação, CV 5-fold e diagnósticos no treino permanecem bit-a-bit idênticos.
    base_tratada, _, _ = prepare_base_tratada(RAW_CSV)
    _, test_df, _ = split_train_test(base_tratada, test_size=0.20, random_state=42)
    perturbed = base_tratada.copy()
    perturbed.loc[test_df.index, "charges"] = perturbed.loc[test_df.index, "charges"] * 3.0 + 5000.0
    perturbed_csv = tmp_path / "perturbed_raw.csv"
    perturbed.to_csv(perturbed_csv, index=False)

    out_perturbed = tmp_path / "run_perturbed"
    proc_p = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.pipeline",
            "--raw-csv",
            str(perturbed_csv),
            "--processed-csv",
            str(out_perturbed / "insurance_tratada.csv"),
            "--results-json",
            str(out_perturbed / "results.json"),
            "--figures-dir",
            str(out_perturbed / "figures"),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_p.returncode == 0, f"CLI perturbado falhou: {proc_p.stderr}"
    rp = json.loads((out_perturbed / "results.json").read_text(encoding="utf-8"))

    assert rp["models"] == r1["models"]
    assert rp["diagnostics"] == r1["diagnostics"]
    assert rp["test_evaluation"]["models"]["M3"]["rmse"] != r1["test_evaluation"]["models"]["M3"]["rmse"]
