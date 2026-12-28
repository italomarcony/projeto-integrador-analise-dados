"""Orquestrador CLI e interface pública do pipeline analítico ponta a ponta (Seam 1)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from src.data import prepare_base_tratada
from src.diagnostics import run_diagnostics_on_train
from src.eda import compute_correlations_and_eda_answers, compute_descriptive_statistics
from src.figures import generate_eda_figures, generate_modeling_figures
from src.modeling import (
    ALPHA,
    CV_FOLDS,
    RANDOM_STATE,
    TEST_SIZE,
    evaluate_models_on_test,
    fit_models_on_train,
    split_train_test,
)


DEFAULT_RAW_CSV = Path("data/raw/insurance.csv")
DEFAULT_PROCESSED_CSV = Path("data/processed/insurance_tratada.csv")
DEFAULT_RESULTS_JSON = Path("artifacts/results.json")
DEFAULT_FIGURES_DIR = Path("artifacts/figures")


def run_eda_pipeline(
    raw_csv_path: str | Path = DEFAULT_RAW_CSV,
    processed_csv_path: str | Path | None = DEFAULT_PROCESSED_CSV,
    figures_dir: str | Path = DEFAULT_FIGURES_DIR,
) -> dict[str, Any]:
    """Executa auditoria, limpeza determinística da Base Tratada, EDA e figuras exploratórias."""
    base_tratada, dataset_meta, audit = prepare_base_tratada(
        raw_csv_path=raw_csv_path,
        processed_csv_path=processed_csv_path,
    )
    descriptive = compute_descriptive_statistics(base_tratada)
    correlations = compute_correlations_and_eda_answers(base_tratada, audit)
    figures = generate_eda_figures(base_tratada, correlations, figures_dir)

    return {
        "dataset": dataset_meta,
        "audit": audit,
        "descriptive": descriptive,
        "correlations": correlations,
        "figures": figures,
    }


def run_pipeline(
    raw_csv_path: str | Path = DEFAULT_RAW_CSV,
    processed_csv_path: str | Path | None = DEFAULT_PROCESSED_CSV,
    results_json_path: str | Path | None = DEFAULT_RESULTS_JSON,
    figures_dir: str | Path = DEFAULT_FIGURES_DIR,
) -> dict[str, Any]:
    """Executa o pipeline completo (EDA + Modelagem + Diagnósticos + Avaliação em Teste) e exporta o JSON."""
    base_tratada, dataset_meta, audit = prepare_base_tratada(
        raw_csv_path=raw_csv_path,
        processed_csv_path=processed_csv_path,
    )
    descriptive = compute_descriptive_statistics(base_tratada)
    correlations = compute_correlations_and_eda_answers(base_tratada, audit)
    eda_figures = generate_eda_figures(base_tratada, correlations, figures_dir)

    # Divisão 80/20 determinística sem Vazamento de Dados
    train_df, test_df, split_meta = split_train_test(
        base_tratada,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
    )

    # Estimação (M1, M2, M3), CV 5-fold e 6 diagnósticos estritamente no Conjunto de Treinamento
    models_json, fitted_artifacts = fit_models_on_train(
        train_df,
        cv_folds=CV_FOLDS,
        random_state=RANDOM_STATE,
        alpha=ALPHA,
    )
    diagnostics_json, diag_plot_data = run_diagnostics_on_train(
        fitted_artifacts,
        train_df,
        models_json,
        alpha=ALPHA,
    )

    # Avaliação única no Conjunto de Teste
    test_eval_json, test_predictions = evaluate_models_on_test(
        fitted_artifacts,
        test_df,
        models_json,
    )

    modeling_figures = generate_modeling_figures(
        train_df=train_df,
        test_df=test_df,
        fitted_artifacts=fitted_artifacts,
        diag_plot_data=diag_plot_data,
        models_json=models_json,
        diagnostics_json=diagnostics_json,
        test_eval_json=test_eval_json,
        test_predictions=test_predictions,
        output_dir=figures_dir,
    )

    results: dict[str, Any] = {
        "dataset": dataset_meta,
        "audit": audit,
        "descriptive": descriptive,
        "correlations": correlations,
        "split": split_meta,
        "models": models_json,
        "diagnostics": diagnostics_json,
        "test_evaluation": test_eval_json,
        "figures": {**eda_figures, **modeling_figures},
    }

    if results_json_path is not None:
        json_path = Path(results_json_path)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(results, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return results


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Executa o pipeline analítico determinístico do Projeto Integrador."
    )
    parser.add_argument(
        "--raw-csv",
        type=Path,
        default=DEFAULT_RAW_CSV,
        help="Caminho da Base Bruta (padrão: data/raw/insurance.csv).",
    )
    parser.add_argument(
        "--processed-csv",
        type=Path,
        default=DEFAULT_PROCESSED_CSV,
        help="Caminho de saída da Base Tratada (padrão: data/processed/insurance_tratada.csv).",
    )
    parser.add_argument(
        "--results-json",
        type=Path,
        default=DEFAULT_RESULTS_JSON,
        help="Caminho do JSON estruturado de resultados (padrão: artifacts/results.json).",
    )
    parser.add_argument(
        "--figures-dir",
        type=Path,
        default=DEFAULT_FIGURES_DIR,
        help="Diretório de saída das figuras PNG de 300 dpi (padrão: artifacts/figures).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    results = run_pipeline(
        raw_csv_path=args.raw_csv,
        processed_csv_path=args.processed_csv,
        results_json_path=args.results_json,
        figures_dir=args.figures_dir,
    )
    print(
        f"Pipeline concluído: {results['dataset']['n_clean']} Beneficiários na Base Tratada "
        f"({results['split']['n_train']} treino / {results['split']['n_test']} teste), "
        f"melhor modelo em teste = {results['test_evaluation']['best_model_by_test_rmse']} "
        f"(RMSE = US$ {results['test_evaluation']['models']['M3']['rmse']:.2f}), "
        f"{len(results['figures'])} figuras geradas, JSON salvo em {args.results_json}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
