"""Testes comportamentais da Seam 1 para preparação de dados e EDA."""

from pathlib import Path
import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = REPO_ROOT / "data" / "raw" / "insurance.csv"


def test_base_tratada_audits_raw_data_removes_exact_duplicate_and_preserves_extremes():
    """Auditoria da Base Bruta (1.338) gera Base Tratada determinística (1.337) preservando extremos."""
    from src.data import prepare_base_tratada

    base_tratada, dataset_meta, audit = prepare_base_tratada(RAW_CSV)

    # Integridade da Base Bruta e da Base Tratada
    assert dataset_meta["n_raw"] == 1338
    assert dataset_meta["n_clean"] == 1337
    assert dataset_meta["target_column"] == "charges"
    assert dataset_meta["target_unit"] == "USD"
    assert "Lantz, B. (2019)" in dataset_meta["reference"]
    assert "raw.githubusercontent.com/stedy/Machine-Learning-with-R-datasets" in dataset_meta["source_url"]
    assert len(dataset_meta["raw_sha256"]) == 64

    # Auditoria de ausentes, duplicatas e consistência
    assert audit["total_missing"] == 0
    assert audit["exact_duplicates_count"] == 1
    assert len(audit["duplicate_records"]) == 1
    dup = audit["duplicate_records"][0]
    assert dup["age"] == 19
    assert dup["sex"] == "male"
    assert dup["bmi"] == pytest.approx(30.59, rel=1e-6)
    assert dup["children"] == 0
    assert dup["smoker"] == "no"
    assert dup["region"] == "northwest"
    assert dup["charges"] == pytest.approx(1639.5631, rel=1e-6)

    assert audit["consistency_checks"]["inconsistent_records_count"] == 0
    assert audit["clean_summary"] == {
        "n_beneficiaries": 1337,
        "total_missing": 0,
        "exact_duplicates_count": 0,
    }

    # Invariantes observáveis na Base Tratada
    assert len(base_tratada) == 1337
    assert int(base_tratada.duplicated().sum()) == 0
    assert int(base_tratada.isna().sum().sum()) == 0
    assert list(base_tratada.index) == list(range(1337))

    # Extremos legítimos preservados
    assert float(base_tratada["charges"].max()) == pytest.approx(63770.42801, rel=1e-6)
    assert float(base_tratada["charges"].min()) == pytest.approx(1121.8739, rel=1e-6)
    assert float(base_tratada["bmi"].max()) == pytest.approx(53.13, rel=1e-6)
    assert audit["extremes_iqr"]["charges"]["count"] > 0
    assert audit["extremes_iqr"]["bmi"]["count"] > 0

    # Transformações explicitamente documentadas
    step_names = [t["step"] for t in audit["transformations"]]
    assert "remove_exact_duplicates" in step_names
    assert "preserve_legitimate_extremes" in step_names


def test_descriptive_statistics_cover_all_required_metrics_and_match_ground_truth():
    """Estatísticas descritivas calculadas em Python cobrem todas as métricas e batem com valores de referência."""
    from src.data import prepare_base_tratada
    from src.eda import compute_descriptive_statistics

    base_tratada, _, _ = prepare_base_tratada(RAW_CSV)
    desc = compute_descriptive_statistics(base_tratada)

    # Todas as variáveis quantitativas com métricas completas
    quant = desc["quantitative"]
    assert set(quant.keys()) == {"age", "bmi", "children", "charges"}
    required_quant_fields = {
        "n",
        "mean",
        "median",
        "mode",
        "mode_count",
        "is_amodal",
        "mode_label",
        "variance",
        "std",
        "min",
        "max",
        "range",
        "q1",
        "q2",
        "q3",
        "iqr",
        "skewness",
        "kurtosis",
    }
    for col, stats_dict in quant.items():
        assert required_quant_fields.issubset(stats_dict.keys()), f"Campos ausentes em {col}"
        assert stats_dict["n"] == 1337
        assert stats_dict["q2"] == pytest.approx(stats_dict["median"], rel=1e-9)
        assert stats_dict["range"] == pytest.approx(stats_dict["max"] - stats_dict["min"], rel=1e-6)
        assert stats_dict["iqr"] == pytest.approx(stats_dict["q3"] - stats_dict["q1"], rel=1e-6)
        assert stats_dict["variance"] == pytest.approx(stats_dict["std"] ** 2, rel=1e-4)

    # Valores independentes de referência (stdlib statistics sobre os 1.337 Beneficiários)
    assert quant["age"]["mean"] == pytest.approx(39.2221, abs=1e-3)
    assert quant["age"]["median"] == pytest.approx(39.0, abs=1e-6)
    assert quant["age"]["mode"] == 18.0
    assert quant["age"]["is_amodal"] is False
    assert quant["age"]["mode_count"] > 1
    assert quant["age"]["std"] == pytest.approx(14.0443, abs=1e-3)
    assert quant["age"]["min"] == 18.0
    assert quant["age"]["max"] == 64.0

    assert quant["bmi"]["mean"] == pytest.approx(30.6635, abs=1e-3)
    assert quant["bmi"]["median"] == pytest.approx(30.4, abs=1e-6)
    assert quant["bmi"]["mode"] == pytest.approx(32.3, abs=1e-6)
    assert quant["bmi"]["is_amodal"] is False
    assert quant["bmi"]["mode_count"] > 1
    assert quant["bmi"]["std"] == pytest.approx(6.1005, abs=1e-3)

    assert quant["children"]["mean"] == pytest.approx(1.0957, abs=1e-3)
    assert quant["children"]["median"] == pytest.approx(1.0, abs=1e-6)
    assert quant["children"]["mode"] == 0.0
    assert quant["children"]["is_amodal"] is False
    assert quant["children"]["mode_count"] > 1

    assert quant["charges"]["mean"] == pytest.approx(13279.1215, abs=1e-2)
    assert quant["charges"]["median"] == pytest.approx(9386.1613, abs=1e-2)
    # charges tem 1.337 valores únicos (frequência máxima = 1) -> distribuição amodal
    assert quant["charges"]["mode"] is None
    assert quant["charges"]["mode_count"] == 1
    assert quant["charges"]["is_amodal"] is True
    assert quant["charges"]["mode_label"] == "Amodal"
    assert quant["charges"]["std"] == pytest.approx(12110.3597, abs=1e-2)
    assert quant["charges"]["min"] == pytest.approx(1121.8739, abs=1e-4)
    assert quant["charges"]["max"] == pytest.approx(63770.42801, abs=1e-4)

    # Variáveis categóricas: frequências absolutas e relativas
    cat = desc["categorical"]
    assert set(cat.keys()) == {"sex", "smoker", "region"}
    assert cat["sex"]["categories"]["male"]["count"] == 675
    assert cat["sex"]["categories"]["female"]["count"] == 662
    assert cat["smoker"]["categories"]["yes"]["count"] == 274
    assert cat["smoker"]["categories"]["no"]["count"] == 1063
    assert cat["region"]["categories"]["southeast"]["count"] == 364
    assert cat["region"]["categories"]["southwest"]["count"] == 325
    assert cat["region"]["categories"]["northwest"]["count"] == 324
    assert cat["region"]["categories"]["northeast"]["count"] == 324
    for col, info in cat.items():
        total_count = sum(v["count"] for v in info["categories"].values())
        total_pct = sum(v["percentage"] for v in info["categories"].values())
        assert total_count == 1337
        assert total_pct == pytest.approx(100.0, abs=0.05)

    # Custo Médico Individual estratificado por categorias
    strat = desc["charges_by_category"]
    assert strat["smoker"]["yes"]["mean"] > strat["smoker"]["no"]["mean"] * 3.0
    assert strat["smoker"]["yes"]["n"] == 274
    assert strat["smoker"]["no"]["n"] == 1063


def test_correlations_and_four_eda_questions_match_ground_truth_and_invariants():
    """Correlações de Pearson e Spearman e as 4 questões de análise da EDA satisfazem referências e invariantes."""
    from src.data import prepare_base_tratada
    from src.eda import compute_correlations_and_eda_answers

    base_tratada, _, audit = prepare_base_tratada(RAW_CSV)
    corr = compute_correlations_and_eda_answers(base_tratada, audit)

    expected_vars = ["age", "bmi", "children", "smoker_yes", "sex_male", "charges"]
    assert corr["variables"] == expected_vars

    for method in ("pearson", "spearman"):
        mat = corr[method]["matrix"]
        assert set(mat.keys()) == set(expected_vars)
        for v1 in expected_vars:
            assert mat[v1][v1] == pytest.approx(1.0, abs=1e-9)
            for v2 in expected_vars:
                assert mat[v1][v2] == pytest.approx(mat[v2][v1], abs=1e-9)
                assert -1.0 <= mat[v1][v2] <= 1.0

    # Valores independentes de referência (stdlib statistics.correlation) para Pearson com charges
    pearson_target = corr["pearson"]["with_charges"]
    assert pearson_target["smoker_yes"]["r"] == pytest.approx(0.787234, abs=1e-4)
    assert pearson_target["age"]["r"] == pytest.approx(0.298308, abs=1e-4)
    assert pearson_target["bmi"]["r"] == pytest.approx(0.198401, abs=1e-4)
    assert pearson_target["children"]["r"] == pytest.approx(0.067389, abs=1e-4)
    assert pearson_target["sex_male"]["r"] == pytest.approx(0.058044, abs=1e-4)
    assert pearson_target["smoker_yes"]["p_value"] < 0.001
    assert pearson_target["age"]["p_value"] < 0.001
    assert pearson_target["bmi"]["p_value"] < 0.001

    # Spearman com charges também coerente (age > bmi > children em magnitude monotônica)
    spearman_target = corr["spearman"]["with_charges"]
    assert spearman_target["smoker_yes"]["rho"] > 0.6
    assert spearman_target["age"]["rho"] > spearman_target["bmi"]["rho"] > 0.0
    assert spearman_target["age"]["p_value"] < 0.001

    # Associações categóricas com Custo Médico Individual
    cat_assoc = corr["categorical_associations_with_charges"]
    assert set(cat_assoc.keys()) == {"smoker", "sex", "region"}
    assert cat_assoc["smoker"]["welch_p_value"] < 0.001
    assert cat_assoc["smoker"]["mean_diff_usd"] > 20000.0
    assert cat_assoc["smoker"]["eta_squared"] > 0.60

    # As 4 questões de análise exigidas no enunciado
    q = corr["eda_questions"]
    assert set(q.keys()) == {
        "strongest_associations",
        "linear_relationships",
        "potential_outliers",
        "multicollinearity_indicators",
    }
    assert q["strongest_associations"]["top_predictor"] == "smoker"
    assert q["strongest_associations"]["ranking_by_abs_pearson"][0]["variable"] == "smoker_yes"

    # Interação bmi × smoker já evidenciada na EDA (correlação bmi-charges em fumantes >> não fumantes)
    strat_bmi = q["linear_relationships"]["bmi_charges_by_smoker"]
    assert strat_bmi["yes"]["pearson_r"] > 0.75
    assert strat_bmi["no"]["pearson_r"] < 0.20

    # Outliers identificados e preservados
    assert q["potential_outliers"]["charges_iqr_count"] == audit["extremes_iqr"]["charges"]["count"]
    assert q["potential_outliers"]["bmi_iqr_count"] == audit["extremes_iqr"]["bmi"]["count"]
    assert q["potential_outliers"]["extremes_preserved"] is True

    # Baixa multicolinearidade pareada entre preditoras originais
    assert q["multicollinearity_indicators"]["max_abs_pearson_between_predictors"] < 0.20
    assert q["multicollinearity_indicators"]["severe_pairwise_collinearity_detected"] is False


def test_exploratory_figures_are_generated_at_300_dpi_in_portuguese(tmp_path):
    """Geração das 5 figuras exploratórias obrigatórias produz PNGs válidos de 300 dpi."""
    from PIL import Image
    from src.data import prepare_base_tratada
    from src.eda import compute_correlations_and_eda_answers
    from src.figures import generate_eda_figures

    base_tratada, _, audit = prepare_base_tratada(RAW_CSV)
    correlations = compute_correlations_and_eda_answers(base_tratada, audit)

    figures_dir = tmp_path / "figures"
    figure_paths = generate_eda_figures(base_tratada, correlations, figures_dir)

    expected_keys = {
        "eda_distribuicoes_numericas",
        "eda_frequencias_categoricas",
        "eda_boxplots_custo_categorias",
        "eda_dispersao_custo_tabagismo",
        "eda_mapa_correlacao",
    }
    assert set(figure_paths.keys()) == expected_keys

    for key, rel_or_abs in figure_paths.items():
        path = Path(rel_or_abs)
        assert path.exists(), f"Figura ausente para {key}: {path}"
        assert path.suffix == ".png"
        assert path.stat().st_size > 20_000, f"Figura muito pequena para {key}"
        with Image.open(path) as img:
            assert img.format == "PNG"
            dpi = img.info.get("dpi")
            assert dpi is not None, f"DPI ausente nos metadados de {key}"
            assert dpi[0] == pytest.approx(300.0, abs=1.0)
            assert dpi[1] == pytest.approx(300.0, abs=1.0)
            assert img.width >= 1500
            assert img.height >= 900


def test_pipeline_cli_exports_deterministic_json_and_base_tratada_csv(tmp_path):
    """CLI `python -m src.pipeline` gera JSON estruturado determinístico, figuras e Base Tratada CSV."""
    import json
    import subprocess
    import sys

    out_dir_1 = tmp_path / "run1"
    out_dir_2 = tmp_path / "run2"

    for out_dir in (out_dir_1, out_dir_2):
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

    results_1 = json.loads((out_dir_1 / "results.json").read_text(encoding="utf-8"))
    results_2 = json.loads((out_dir_2 / "results.json").read_text(encoding="utf-8"))

    # Contrato JSON de topo completo (EDA + Modelagem + Diagnósticos + Teste + Figuras)
    for required_key in ("dataset", "audit", "descriptive", "correlations", "figures"):
        assert required_key in results_1
    assert results_1["dataset"]["n_raw"] == 1338
    assert results_1["dataset"]["n_clean"] == 1337
    assert results_1["audit"]["clean_summary"]["n_beneficiaries"] == 1337
    eda_fig_keys = {
        "eda_distribuicoes_numericas",
        "eda_frequencias_categoricas",
        "eda_boxplots_custo_categorias",
        "eda_dispersao_custo_tabagismo",
        "eda_mapa_correlacao",
    }
    assert eda_fig_keys.issubset(results_1["figures"].keys())

    # Determinismo estrito nas seções numéricas/estatísticas entre execuções independentes
    for section in ("dataset", "audit", "descriptive", "correlations"):
        assert results_1[section] == results_2[section]

    # Base Tratada CSV gerada com 1.337 Beneficiários (1 cabeçalho + 1.337 linhas)
    csv_lines = (out_dir_1 / "insurance_tratada.csv").read_text(encoding="utf-8").strip().splitlines()
    assert len(csv_lines) == 1338




