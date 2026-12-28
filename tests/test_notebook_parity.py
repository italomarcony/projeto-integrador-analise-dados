"""Testes comportamentais da Seam 2: notebook Jupyter autocontido e paridade numérica com o pipeline."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import nbformat
import numpy as np
import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = REPO_ROOT / "notebooks" / "analise_comparativa_regressao.ipynb"
RAW_CSV = REPO_ROOT / "data" / "raw" / "insurance.csv"
RESULTS_JSON = REPO_ROOT / "artifacts" / "results.json"


def _code_cells(nb: nbformat.NotebookNode) -> list[nbformat.NotebookNode]:
    return [cell for cell in nb.cells if cell.cell_type == "code"]


def _markdown_text(nb: nbformat.NotebookNode) -> str:
    return "\n\n".join(cell.source for cell in nb.cells if cell.cell_type == "markdown")


def _assert_zero_src_imports(nb: nbformat.NotebookNode) -> None:
    """Garante via AST e regex que o notebook não importa nenhum módulo local de src/ (ADR-0002)."""
    forbidden_pattern = re.compile(r"\b(from\s+src(\.|\s)|import\s+src(\.|\s|$))")
    for idx, cell in enumerate(_code_cells(nb)):
        source = cell.source
        assert not forbidden_pattern.search(source), (
            f"Célula de código #{idx} contém referência proibida a módulos locais 'src':\n{source}"
        )
        # Remove magics (ex.: %matplotlib inline) antes de fazer parse AST
        clean_lines = [
            line for line in source.splitlines() if not line.lstrip().startswith(("%", "!"))
        ]
        tree = ast.parse("\n".join(clean_lines))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name != "src" and not alias.name.startswith("src."), (
                        f"Célula #{idx} importa módulo local proibido: {alias.name}"
                    )
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                assert mod != "src" and not mod.startswith("src."), (
                    f"Célula #{idx} importa de módulo local proibido: {mod}"
                )


def _assert_no_execution_errors_and_count_pngs(nb: nbformat.NotebookNode) -> int:
    """Verifica ausência de erros em todas as células de código e conta gráficos PNG renderizados."""
    png_count = 0
    for idx, cell in enumerate(_code_cells(nb)):
        assert cell.execution_count is not None, f"Célula de código #{idx} não foi executada."
        for output in cell.get("outputs", []):
            assert output.get("output_type") != "error", (
                f"Erro de execução na célula #{idx}: {output.get('ename')}: {output.get('evalue')}"
            )
            data = output.get("data", {})
            if "image/png" in data:
                png_count += 1
    return png_count


def _collect_all_stdout(nb: nbformat.NotebookNode) -> str:
    """Concatena toda a saída stdout de um notebook executado."""
    stdout_chunks: list[str] = []
    for cell in _code_cells(nb):
        for output in cell.get("outputs", []):
            if output.get("output_type") == "stream" and output.get("name") == "stdout":
                stdout_chunks.append(output.get("text", ""))
    return "\n".join(stdout_chunks)


def _assert_close(actual: float, expected: float, label: str, rtol: float = 1e-6, atol: float = 1e-6) -> None:
    """Compara floats com tolerância estrita (compatível com arredondamento de 6 casas no results.json)."""
    assert np.isclose(actual, expected, rtol=rtol, atol=atol), (
        f"Divergência numérica em {label}: notebook={actual!r} vs pipeline={expected!r}"
    )


def _assert_full_numeric_parity(nb_data: dict, ref: dict) -> None:
    """Comprova paridade numérica rigorosa entre o notebook autocontido e artifacts/results.json."""
    # 1. Dataset e Base Tratada
    assert nb_data["dataset"]["n_raw"] == ref["dataset"]["n_raw"] == 1338
    assert nb_data["dataset"]["n_clean"] == ref["dataset"]["n_clean"] == 1337
    assert nb_data["dataset"]["total_missing"] == ref["audit"]["total_missing"] == 0
    assert nb_data["dataset"]["exact_duplicates_count"] == ref["audit"]["exact_duplicates_count"] == 1

    # 1b. Estatística descritiva — charges é amodal (mode is None)
    assert nb_data["descriptive"]["charges"]["mode"] is None
    assert nb_data["descriptive"]["charges"]["mode_count"] == 1
    assert nb_data["descriptive"]["charges"]["is_amodal"] is True
    assert ref["descriptive"]["quantitative"]["charges"]["mode"] is None
    for discrete_col in ("age", "bmi", "children"):
        _assert_close(
            nb_data["descriptive"][discrete_col]["mode"],
            ref["descriptive"]["quantitative"][discrete_col]["mode"],
            f"descriptive.{discrete_col}.mode",
        )

    # 2. Divisão 80/20 sem Vazamento de Dados
    assert nb_data["split"]["n_train"] == ref["split"]["n_train"] == 1069
    assert nb_data["split"]["n_test"] == ref["split"]["n_test"] == 268
    assert nb_data["split"]["index_overlap_count"] == 0
    assert nb_data["split"]["train_indices_sha256"] == ref["split"]["train_indices_sha256"]
    assert nb_data["split"]["test_indices_sha256"] == ref["split"]["test_indices_sha256"]

    # 3. Correlações da EDA
    for var, ref_p in ref["correlations"]["pearson"]["with_charges"].items():
        _assert_close(nb_data["correlations"]["pearson_with_charges"][var]["r"], ref_p["r"], f"pearson.{var}.r")
        _assert_close(
            nb_data["correlations"]["pearson_with_charges"][var]["p_value"],
            ref_p["p_value"],
            f"pearson.{var}.p",
        )
    for var, ref_s in ref["correlations"]["spearman"]["with_charges"].items():
        _assert_close(
            nb_data["correlations"]["spearman_with_charges"][var]["rho"],
            ref_s["rho"],
            f"spearman.{var}.rho",
        )
    for status in ("no", "yes"):
        _assert_close(
            nb_data["correlations"]["bmi_charges_by_smoker"][status]["pearson_r"],
            ref["correlations"]["eda_questions"]["linear_relationships"]["bmi_charges_by_smoker"][status]["pearson_r"],
            f"bmi_by_smoker.{status}.pearson_r",
        )

    # 4. Modelos M1, M2, M3: coeficientes clássicos e HC3, teste F global, métricas de treino e CV 5-fold
    for model_id in ("M1", "M2", "M3"):
        m_nb = nb_data["models"][model_id]
        m_ref = ref["models"][model_id]

        assert set(m_nb["coefficients"].keys()) == set(m_ref["coefficients"].keys())
        for param, ref_coef in m_ref["coefficients"].items():
            nb_coef = m_nb["coefficients"][param]
            _assert_close(nb_coef["estimate"], ref_coef["estimate"], f"{model_id}.{param}.estimate")
            for cov_key in ("classic", "hc3"):
                for metric in ("se", "t_stat", "p_value", "ci_lower", "ci_upper"):
                    _assert_close(
                        nb_coef[cov_key][metric],
                        ref_coef[cov_key][metric],
                        f"{model_id}.{param}.{cov_key}.{metric}",
                    )
                assert nb_coef[cov_key]["significant_at_05"] is ref_coef[cov_key]["significant_at_05"]

        for f_key in ("estatistica", "p_valor", "hc3_f_stat", "hc3_p_value"):
            _assert_close(
                m_nb["global_f_test"][f_key],
                m_ref["global_f_test"][f_key],
                f"{model_id}.global_f_test.{f_key}",
            )

        for tm_key in ("r2", "r2_adj", "mae", "mse", "rmse", "aic", "bic", "residual_se"):
            _assert_close(
                m_nb["train_metrics"][tm_key],
                m_ref["train_metrics"][tm_key],
                f"{model_id}.train_metrics.{tm_key}",
            )

        for cv_key in ("r2_mean", "r2_std", "r2_adj_mean", "mae_mean", "mse_mean", "rmse_mean", "rmse_std"):
            _assert_close(
                m_nb["cv_5fold"][cv_key],
                m_ref["cv_5fold"][cv_key],
                f"{model_id}.cv_5fold.{cv_key}",
            )

    # Seleção de candidatos de M3 no treino
    nb_cands = {c["id"]: c for c in nb_data["m3_selection_cv"]}
    assert "M3_alternativo" in nb_cands
    for ref_c in ref["models"]["m3_selection_cv"]["candidates"]:
        cid = ref_c["id"]
        for key in ("train_r2", "train_r2_adj", "aic", "bic", "cv_r2_mean", "cv_mae_mean", "cv_rmse_mean"):
            _assert_close(nb_cands[cid][key], ref_c[key], f"m3_selection_cv.{cid}.{key}")

    # 5. Bateria dos 6 diagnósticos estatísticos (Shapiro-Wilk, Breusch-Pagan, VIF, DW, Cook)
    for model_id in ("M1", "M2", "M3"):
        d_nb = nb_data["diagnostics"][model_id]
        d_ref = ref["diagnostics"][model_id]

        _assert_close(d_nb["normalidade"]["estatistica"], d_ref["normalidade"]["estatistica"], f"{model_id}.shapiro.W")
        _assert_close(d_nb["normalidade"]["p_valor"], d_ref["normalidade"]["p_valor"], f"{model_id}.shapiro.p")

        _assert_close(
            d_nb["homocedasticidade"]["estatistica"],
            d_ref["homocedasticidade"]["estatistica"],
            f"{model_id}.bp.lm",
        )
        _assert_close(
            d_nb["homocedasticidade"]["p_valor"],
            d_ref["homocedasticidade"]["p_valor"],
            f"{model_id}.bp.p",
        )
        _assert_close(
            d_nb["homocedasticidade"]["hc3_concordance_rate"],
            d_ref["homocedasticidade"]["hc3_concordance_rate"],
            f"{model_id}.hc3_concordance",
        )

        if d_ref["multicolinearidade"]["applicable"]:
            for pred, ref_vif in d_ref["multicolinearidade"]["vif_by_predictor"].items():
                _assert_close(
                    d_nb["multicolinearidade"]["vif_by_predictor"][pred],
                    ref_vif,
                    f"{model_id}.vif.{pred}",
                )
            _assert_close(
                d_nb["multicolinearidade"]["max_vif"],
                d_ref["multicolinearidade"]["max_vif"],
                f"{model_id}.max_vif",
            )
            if "vif_centered_by_predictor" in d_ref["multicolinearidade"]:
                for pred, ref_vif_c in d_ref["multicolinearidade"]["vif_centered_by_predictor"].items():
                    _assert_close(
                        d_nb["multicolinearidade"]["vif_centered_by_predictor"][pred],
                        ref_vif_c,
                        f"{model_id}.vif_centered.{pred}",
                    )
                _assert_close(
                    d_nb["multicolinearidade"]["max_vif_centered"],
                    d_ref["multicolinearidade"]["max_vif_centered"],
                    f"{model_id}.max_vif_centered",
                )

        _assert_close(
            d_nb["independencia"]["estatistica"],
            d_ref["independencia"]["estatistica"],
            f"{model_id}.durbin_watson",
        )

        _assert_close(
            d_nb["observacoes_influentes"]["max_cooks_d"],
            d_ref["observacoes_influentes"]["max_cooks_d"],
            f"{model_id}.cooks_d.max",
        )
        assert (
            d_nb["observacoes_influentes"]["count_above_4_over_n"]
            == d_ref["observacoes_influentes"]["count_above_4_over_n"]
        )
        assert (
            d_nb["observacoes_influentes"]["count_above_1"]
            == d_ref["observacoes_influentes"]["count_above_1"]
            == 0
        )

    # 6. Avaliação final única no Conjunto de Teste (268 Beneficiários)
    assert nb_data["test_evaluation"]["n_test"] == ref["test_evaluation"]["n_test"] == 268
    assert nb_data["test_evaluation"]["best_model_by_test_rmse"] == ref["test_evaluation"]["best_model_by_test_rmse"] == "M3"
    assert nb_data["test_evaluation"]["best_model_by_test_r2"] == ref["test_evaluation"]["best_model_by_test_r2"] == "M3"
    _assert_close(
        nb_data["test_evaluation"]["rmse_reduction_m3_vs_m1_pct"],
        ref["test_evaluation"]["rmse_reduction_m3_vs_m1_pct"],
        "test.rmse_reduction_m3_vs_m1_pct",
    )
    _assert_close(
        nb_data["test_evaluation"]["rmse_reduction_m3_vs_m2_pct"],
        ref["test_evaluation"]["rmse_reduction_m3_vs_m2_pct"],
        "test.rmse_reduction_m3_vs_m2_pct",
    )
    for model_id in ("M1", "M2", "M3"):
        for metric in ("r2", "r2_adj", "mae", "mse", "rmse"):
            _assert_close(
                nb_data["test_evaluation"]["models"][model_id][metric],
                ref["test_evaluation"]["models"][model_id][metric],
                f"test.{model_id}.{metric}",
            )


def test_notebook_builder_produces_standalone_notebook_covering_all_rubric_sections():
    """O gerador produz um notebook válido, 100% autocontido (sem src/) e com todas as 7 seções da rubrica."""
    from src.notebook_builder import build_notebook

    nb = build_notebook()
    nbformat.validate(nb)

    code_cells = _code_cells(nb)
    assert len(code_cells) >= 10, "Notebook deve organizar o fluxo analítico em múltiplas células claras."
    _assert_zero_src_imports(nb)

    all_code = "\n".join(c.source for c in code_cells)
    # Suporte a execução local (notebooks/ ou raiz) e Google Colab (arquivo local + fallback GitHub raw)
    assert "insurance.csv" in all_code
    assert "raw.githubusercontent.com/stedy/Machine-Learning-with-R-datasets" in all_code
    # Saída limpa: exportação de paridade somente via variável de ambiente PARITY_OUTPUT_PATH, nunca dump bruto em stdout
    assert "PARITY_OUTPUT_PATH" in all_code
    assert "PARITY_JSON_START" not in all_code
    assert "PARITY_JSON_END" not in all_code
    assert "Amodal" in all_code

    md = _markdown_text(nb).lower()
    full_source_lower = (md + "\n" + all_code).lower()
    for forbidden in ("sinistro", "m3_final", "m3 final", "modelo final", "lantz (2013)", "lantz, 2013"):
        assert forbidden not in full_source_lower, f"Termo proibido encontrado no notebook: {forbidden!r}"

    required_topics = [
        "problema de pesquisa",
        "hipóteses",
        "base bruta",
        "base tratada",
        "estatística descritiva",
        "correlaç",
        "vazamento de dados",
        "modelo simples (m1)",
        "modelo múltiplo padrão (m2)",
        "modelo múltiplo alternativo (m3)",
        "erro-padrão robusto (hc3)",
        "shapiro-wilk",
        "breusch-pagan",
        "vif",
        "durbin-watson",
        "distância de cook",
        "conjunto de teste",
        "discussão crítica",
        "conclus",
    ]
    for topic in required_topics:
        assert topic in md, f"Tópico obrigatório ausente na narrativa Markdown do notebook: '{topic}'"


def test_committed_notebook_is_pre_executed_without_errors_and_has_clean_deliverable_outputs():
    """O notebook entregue está pré-executado, contém gráficos categóricos (>=9 PNGs) e zero dump JSON bruto em stdout."""
    assert NOTEBOOK_PATH.exists(), f"Notebook não encontrado em {NOTEBOOK_PATH}. Execute python -m src.notebook_builder."
    nb = nbformat.read(NOTEBOOK_PATH, as_version=4)
    nbformat.validate(nb)
    _assert_zero_src_imports(nb)

    png_count = _assert_no_execution_errors_and_count_pngs(nb)
    assert png_count >= 9, f"Esperava ao menos 9 gráficos inline renderizados (incluindo barras categóricas), encontrei {png_count}."

    full_stdout = _collect_all_stdout(nb)
    assert "PARITY_JSON_START" not in full_stdout, "Notebook entregue não deve conter dump bruto PARITY_JSON_START em stdout."
    assert "PARITY_JSON_END" not in full_stdout, "Notebook entregue não deve conter dump bruto PARITY_JSON_END em stdout."


def test_isolated_notebook_execution_without_repo_or_src_achieves_full_parity(tmp_path: Path):
    """Seam 2: executa o notebook isolado apenas com insurance.csv (PYTHONPATH='') e valida paridade via PARITY_OUTPUT_PATH."""
    assert NOTEBOOK_PATH.exists(), f"Notebook não encontrado em {NOTEBOOK_PATH}."

    # Isola APENAS o .ipynb (com saídas limpas) e o insurance.csv fora do repositório (cenário Google Colab)
    isolated_nb = tmp_path / "analise_comparativa_regressao.ipynb"
    isolated_csv = tmp_path / "insurance.csv"
    executed_nb = tmp_path / "executed.ipynb"
    parity_json_path = tmp_path / "parity_output.json"

    nb_clean = nbformat.read(NOTEBOOK_PATH, as_version=4)
    for cell in nb_clean.cells:
        if cell.cell_type == "code":
            cell.outputs = []
            cell.execution_count = None
    with isolated_nb.open("w", encoding="utf-8") as handle:
        nbformat.write(nb_clean, handle)
    shutil.copy2(RAW_CSV, isolated_csv)

    env = os.environ.copy()
    env["PYTHONPATH"] = ""
    env["PARITY_OUTPUT_PATH"] = str(parity_json_path)
    env.pop("MPLBACKEND", None)

    cmd = [
        sys.executable,
        "-m",
        "nbconvert",
        "--to",
        "notebook",
        "--execute",
        "--ExecutePreprocessor.timeout=300",
        "--ExecutePreprocessor.kernel_name=python3",
        "--output",
        executed_nb.name,
        str(isolated_nb),
    ]
    proc = subprocess.run(cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, (
        f"Falha ao executar notebook em ambiente isolado (exit={proc.returncode}).\n"
        f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    )

    nb_exec = nbformat.read(executed_nb, as_version=4)
    nbformat.validate(nb_exec)
    png_count = _assert_no_execution_errors_and_count_pngs(nb_exec)
    assert png_count >= 9, f"Esperava ao menos 9 figuras renderizadas na execução isolada, encontrei {png_count}."
    assert "PARITY_JSON_START" not in _collect_all_stdout(nb_exec)

    assert parity_json_path.exists(), "Notebook não gravou o arquivo de paridade definido por PARITY_OUTPUT_PATH."
    nb_payload = json.loads(parity_json_path.read_text(encoding="utf-8"))
    ref_results = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    _assert_full_numeric_parity(nb_payload, ref_results)
