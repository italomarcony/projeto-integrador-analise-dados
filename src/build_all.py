"""Orquestrador reproduzível ponta a ponta de todos os entregáveis do Projeto Integrador.

Executa a cadeia completa em ordem determinística:
  1. Pipeline analítico (`src.pipeline`) -> Base Tratada, `artifacts/results.json` e 10 figuras PNG;
  2. Notebook autocontido (`src.notebook_builder`) -> `notebooks/analise_comparativa_regressao.ipynb` executado;
  3. Artigo científico em PDF (`src.article_builder`) -> `artifacts/artigo_cientifico.pdf` via Typst;
  4. Apresentação editável (`src.slides_builder`) -> `presentation/apresentacao_projeto_integrador.pptx`;
  5. Auditoria dos entregáveis obrigatórios (Seção 12) e empacotamento opcional (`--package-dir`).

Uso:
    python -m src.build_all
    python -m src.build_all --package-dir entregaveis
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from src.article_builder import (
    DEFAULT_METADATA as DEFAULT_METADATA_PATH,
    DEFAULT_OUTPUT as DEFAULT_ARTICLE_OUTPUT,
    DEFAULT_SOURCE as DEFAULT_ARTICLE_SOURCE,
    REPO_ROOT,
    build_article,
)
from src.notebook_builder import (
    DEFAULT_NOTEBOOK_PATH,
    generate_and_execute_notebook,
)
from src.pipeline import (
    DEFAULT_FIGURES_DIR as REL_FIGURES_DIR,
    DEFAULT_PROCESSED_CSV as REL_PROCESSED_CSV,
    DEFAULT_RAW_CSV as REL_RAW_CSV,
    DEFAULT_RESULTS_JSON as REL_RESULTS_JSON,
    run_pipeline,
)
from src.slides_builder import (
    DEFAULT_OUTPUT_PATH as DEFAULT_SLIDES_OUTPUT,
    build_presentation,
)


DEFAULT_RAW_CSV = REPO_ROOT / REL_RAW_CSV
DEFAULT_PROCESSED_CSV = REPO_ROOT / REL_PROCESSED_CSV
DEFAULT_RESULTS_JSON = REPO_ROOT / REL_RESULTS_JSON
DEFAULT_FIGURES_DIR = REPO_ROOT / REL_FIGURES_DIR
DEFAULT_SCRIPT_PATH = REPO_ROOT / "presentation" / "roteiro_apresentacao.md"
DEFAULT_REQUIREMENTS_PATH = REPO_ROOT / "requirements.txt"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65_536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_deliverables(
    *,
    article_output_path: Path = DEFAULT_ARTICLE_OUTPUT,
    notebook_path: Path = DEFAULT_NOTEBOOK_PATH,
    raw_csv_path: Path = DEFAULT_RAW_CSV,
    requirements_path: Path = DEFAULT_REQUIREMENTS_PATH,
    slides_output_path: Path = DEFAULT_SLIDES_OUTPUT,
    script_path: Path = DEFAULT_SCRIPT_PATH,
) -> dict[str, Any]:
    """Verifica existência, tamanho não nulo e SHA-256 de todos os entregáveis da Seção 12."""
    specs = [
        ("artigo_cientifico_pdf", "1. Artigo científico em PDF (Seção 12)", Path(article_output_path)),
        ("notebook_ipynb", "2. Notebook Python autocontido executado (.ipynb)", Path(notebook_path)),
        ("base_bruta_csv", "3. Base Bruta original (insurance.csv)", Path(raw_csv_path)),
        ("requirements_txt", "4. Dependências obrigatórias (requirements.txt)", Path(requirements_path)),
        ("apresentacao_pptx", "5a. Deck de slides editável para vídeo (.pptx)", Path(slides_output_path)),
        ("roteiro_apresentacao_md", "5b. Roteiro cronometrado para apresentação (15 min)", Path(script_path)),
    ]

    entries: list[dict[str, Any]] = []
    missing: list[str] = []

    for key, description, path in specs:
        exists = path.exists() and path.is_file()
        size_bytes = path.stat().st_size if exists else 0
        valid = exists and size_bytes > 0
        if not valid:
            missing.append(f"{key} ({path})")
        entries.append(
            {
                "id": key,
                "description": description,
                "filename": path.name,
                "path": str(path),
                "exists": exists,
                "size_bytes": size_bytes,
                "sha256": _sha256_file(path) if valid else None,
            }
        )

    if missing:
        raise FileNotFoundError(
            "Entregáveis obrigatórios ausentes ou vazios: " + ", ".join(missing)
        )

    return {
        "all_present": True,
        "count": len(entries),
        "deliverables": entries,
    }


def _compile_article_with_figures(
    *,
    results_json_path: Path,
    metadata_path: Path,
    article_source_path: Path,
    article_output_path: Path,
    figures_dir: Path,
) -> Path:
    """Compila o artigo Typst apontando para `figures_dir`, mesmo em builds isolados fora da raiz."""
    default_figures = (REPO_ROOT / "artifacts" / "figures").resolve()
    resolved_figures = figures_dir.resolve()
    resolved_source = article_source_path.resolve()

    if resolved_figures == default_figures and resolved_source.is_relative_to(REPO_ROOT.resolve()):
        return build_article(
            results_path=results_json_path,
            metadata_path=metadata_path,
            source_path=resolved_source,
            output_path=article_output_path,
            root=REPO_ROOT,
        )

    with tempfile.TemporaryDirectory(prefix="typst_stage_") as stage_str:
        stage_root = Path(stage_str)
        shutil.copytree(resolved_source.parent, stage_root / "article")
        shutil.copytree(resolved_figures, stage_root / "artifacts" / "figures")

        return build_article(
            results_path=results_json_path,
            metadata_path=metadata_path,
            source_path=stage_root / "article" / resolved_source.name,
            output_path=article_output_path,
            root=stage_root,
        )


def _execute_notebook_with_raw_csv(
    *,
    notebook_path: Path,
    raw_csv_path: Path,
    execute: bool,
    timeout: int,
) -> Path:
    """Gera e executa o notebook autocontido garantindo acesso offline à Base Bruta."""
    resolved_raw = raw_csv_path.resolve()
    if not execute:
        return generate_and_execute_notebook(
            output_path=notebook_path,
            execute=False,
            timeout=timeout,
        )

    if resolved_raw.name == "insurance.csv":
        return generate_and_execute_notebook(
            output_path=notebook_path,
            workdir=resolved_raw.parent,
            execute=True,
            timeout=timeout,
        )

    with tempfile.TemporaryDirectory(prefix="nb_stage_") as nb_stage_str:
        nb_stage = Path(nb_stage_str)
        (nb_stage / "insurance.csv").symlink_to(resolved_raw)
        return generate_and_execute_notebook(
            output_path=notebook_path,
            workdir=nb_stage,
            execute=True,
            timeout=timeout,
        )


def assemble_submission_package(
    manifest: dict[str, Any],
    package_dir: Path,
) -> Path:
    """Copia os entregáveis verificados para `package_dir` e grava `MANIFEST.json`."""
    target_dir = Path(package_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    for item in manifest["deliverables"]:
        src_path = Path(item["path"])
        shutil.copy2(src_path, target_dir / src_path.name)

    manifest_path = target_dir / "MANIFEST.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return target_dir


def build_all(
    *,
    raw_csv_path: str | Path = DEFAULT_RAW_CSV,
    processed_csv_path: str | Path = DEFAULT_PROCESSED_CSV,
    results_json_path: str | Path = DEFAULT_RESULTS_JSON,
    figures_dir: str | Path = DEFAULT_FIGURES_DIR,
    notebook_path: str | Path = DEFAULT_NOTEBOOK_PATH,
    metadata_path: str | Path = DEFAULT_METADATA_PATH,
    article_source_path: str | Path = DEFAULT_ARTICLE_SOURCE,
    article_output_path: str | Path = DEFAULT_ARTICLE_OUTPUT,
    slides_output_path: str | Path = DEFAULT_SLIDES_OUTPUT,
    script_path: str | Path = DEFAULT_SCRIPT_PATH,
    requirements_path: str | Path = DEFAULT_REQUIREMENTS_PATH,
    package_dir: str | Path | None = None,
    execute_notebook: bool = True,
    notebook_timeout: int = 300,
) -> dict[str, Any]:
    """Executa toda a cadeia de build em ordem e audita os entregáveis finais."""
    raw_csv = Path(raw_csv_path)
    processed_csv = Path(processed_csv_path)
    results_json = Path(results_json_path)
    figs_dir = Path(figures_dir)
    nb_path = Path(notebook_path)
    meta_path = Path(metadata_path)
    art_src = Path(article_source_path)
    art_out = Path(article_output_path)
    sld_out = Path(slides_output_path)
    scr_path = Path(script_path)
    req_path = Path(requirements_path)

    # 1. Pipeline analítico (Base Tratada + results.json + 10 figuras PNG)
    results = run_pipeline(
        raw_csv_path=raw_csv,
        processed_csv_path=processed_csv,
        results_json_path=results_json,
        figures_dir=figs_dir,
    )

    # 2. Notebook Jupyter autocontido (gerado e executado contra a Base Bruta)
    built_notebook = _execute_notebook_with_raw_csv(
        notebook_path=nb_path,
        raw_csv_path=raw_csv,
        execute=execute_notebook,
        timeout=notebook_timeout,
    )

    # 3. Artigo científico em PDF (Typst consumindo results.json + metadata.json + figuras)
    built_article = _compile_article_with_figures(
        results_json_path=results_json,
        metadata_path=meta_path,
        article_source_path=art_src,
        article_output_path=art_out,
        figures_dir=figs_dir,
    )

    # 4. Apresentação editável (.pptx consumindo results.json + metadata.json + figuras)
    built_slides = build_presentation(
        results_path=results_json,
        output_path=sld_out,
        figures_dir=figs_dir,
        metadata_path=meta_path,
    )

    # 5. Verificação dos 6 arquivos entregáveis obrigatórios (Seção 12)
    manifest = verify_deliverables(
        article_output_path=built_article,
        notebook_path=built_notebook,
        raw_csv_path=raw_csv,
        requirements_path=req_path,
        slides_output_path=built_slides,
        script_path=scr_path,
    )
    manifest["summary"] = {
        "n_raw": results["dataset"]["n_raw"],
        "n_clean": results["dataset"]["n_clean"],
        "n_train": results["split"]["n_train"],
        "n_test": results["split"]["n_test"],
        "figures_count": len(results["figures"]),
        "best_model": results["test_evaluation"]["best_model_by_test_rmse"],
        "m3_test_r2": results["test_evaluation"]["models"]["M3"]["r2"],
        "m3_test_rmse_usd": results["test_evaluation"]["models"]["M3"]["rmse"],
    }

    if package_dir is not None:
        assembled = assemble_submission_package(manifest, Path(package_dir))
        manifest["package_dir"] = str(assembled)

    return manifest


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Reconstrói toda a cadeia do Projeto Integrador: pipeline analítico -> "
            "notebook autocontido -> artigo PDF -> slides PPTX -> auditoria de entregáveis."
        )
    )
    parser.add_argument("--raw-csv", type=Path, default=DEFAULT_RAW_CSV)
    parser.add_argument("--processed-csv", type=Path, default=DEFAULT_PROCESSED_CSV)
    parser.add_argument("--results-json", type=Path, default=DEFAULT_RESULTS_JSON)
    parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR)
    parser.add_argument("--notebook", type=Path, default=DEFAULT_NOTEBOOK_PATH)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA_PATH)
    parser.add_argument("--article-source", type=Path, default=DEFAULT_ARTICLE_SOURCE)
    parser.add_argument("--article-output", type=Path, default=DEFAULT_ARTICLE_OUTPUT)
    parser.add_argument("--slides-output", type=Path, default=DEFAULT_SLIDES_OUTPUT)
    parser.add_argument("--script-path", type=Path, default=DEFAULT_SCRIPT_PATH)
    parser.add_argument("--requirements", type=Path, default=DEFAULT_REQUIREMENTS_PATH)
    parser.add_argument(
        "--package-dir",
        type=Path,
        default=None,
        help="Opcional: monta pasta limpa pronta para submissão com todos os entregáveis e MANIFEST.json.",
    )
    parser.add_argument(
        "--skip-notebook-exec",
        action="store_true",
        help="Gera o arquivo .ipynb sem executar as células (não recomendado para entrega final).",
    )
    parser.add_argument("--notebook-timeout", type=int, default=300)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    manifest = build_all(
        raw_csv_path=args.raw_csv,
        processed_csv_path=args.processed_csv,
        results_json_path=args.results_json,
        figures_dir=args.figures_dir,
        notebook_path=args.notebook,
        metadata_path=args.metadata,
        article_source_path=args.article_source,
        article_output_path=args.article_output,
        slides_output_path=args.slides_output,
        script_path=args.script_path,
        requirements_path=args.requirements,
        package_dir=args.package_dir,
        execute_notebook=not args.skip_notebook_exec,
        notebook_timeout=args.notebook_timeout,
    )
    summary = manifest["summary"]
    print(
        f"Build completo concluído com sucesso! "
        f"Base Tratada: {summary['n_clean']} Beneficiários ({summary['n_train']} treino / {summary['n_test']} teste) | "
        f"{summary['figures_count']} figuras | Melhor modelo: {summary['best_model']} "
        f"(R² teste = {summary['m3_test_r2']:.4f}, RMSE = US$ {summary['m3_test_rmse_usd']:.2f}) | "
        f"{manifest['count']} entregáveis verificados."
    )
    if "package_dir" in manifest:
        print(f"Pacote de submissão montado em: {manifest['package_dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
