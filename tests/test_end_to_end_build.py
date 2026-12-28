"""Testes comportamentais da Seam 2: build integrado ponta a ponta e consistência entre entregáveis."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from pptx import Presentation
from pypdf import PdfReader


REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = REPO_ROOT / "data" / "raw" / "insurance.csv"
METADATA_JSON = REPO_ROOT / "config" / "metadata.json"
RESULTS_JSON = REPO_ROOT / "artifacts" / "results.json"


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _extract_pdf_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    return _normalize_ws("\n".join(page.extract_text() or "" for page in reader.pages))


def _extract_pptx_text(pptx_path: Path) -> str:
    prs = Presentation(str(pptx_path))
    chunks: list[str] = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                chunks.append(shape.text_frame.text)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        chunks.append(cell.text)
    return _normalize_ws("\n".join(chunks))


def test_build_all_cli_rebuilds_complete_chain_with_consistent_metadata_and_bundle(
    tmp_path: Path,
) -> None:
    """Seam 2: `python -m src.build_all` reconstrói toda a cadeia em diretório isolado com metadados sincronizados."""
    custom_meta = json.loads(METADATA_JSON.read_text(encoding="utf-8"))
    custom_meta["title"] = "Estudo Integrado de Custos Médicos — Validação E2E"
    custom_meta["institution"] = "Universidade Federal de Validação Integrada"
    custom_meta["course"] = "Bacharelado em Ciência de Dados"
    custom_meta["discipline"] = "Estatística Aplicada — Turma Integrada"
    custom_meta["authors"] = [
        {"name": "Maria Clara Andrade", "affiliation": "UFVI", "email": "maria@ufvi.edu.br"},
        {"name": "João Pedro Siqueira", "affiliation": "UFVI", "email": "joao@ufvi.edu.br"},
    ]
    custom_meta["year"] = 2026
    custom_meta_path = tmp_path / "metadata.json"
    custom_meta_path.write_text(json.dumps(custom_meta, ensure_ascii=False, indent=2), encoding="utf-8")

    processed_csv = tmp_path / "data" / "processed" / "insurance_tratada.csv"
    results_json = tmp_path / "artifacts" / "results.json"
    figures_dir = tmp_path / "artifacts" / "figures"
    notebook_out = tmp_path / "notebooks" / "analise_comparativa_regressao.ipynb"
    article_out = tmp_path / "artifacts" / "artigo_cientifico.pdf"
    slides_out = tmp_path / "presentation" / "apresentacao_projeto_integrador.pptx"
    package_dir = tmp_path / "entregaveis"

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.build_all",
            "--raw-csv",
            str(RAW_CSV),
            "--processed-csv",
            str(processed_csv),
            "--results-json",
            str(results_json),
            "--figures-dir",
            str(figures_dir),
            "--notebook",
            str(notebook_out),
            "--metadata",
            str(custom_meta_path),
            "--article-output",
            str(article_out),
            "--slides-output",
            str(slides_out),
            "--package-dir",
            str(package_dir),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"build_all falhou:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"

    # 1) Todos os artefatos da cadeia foram gerados do zero no workspace isolado
    assert processed_csv.exists() and processed_csv.stat().st_size > 10_000
    assert results_json.exists() and results_json.stat().st_size > 5_000
    generated_pngs = sorted(figures_dir.glob("*.png"))
    assert len(generated_pngs) == 10
    assert notebook_out.exists() and notebook_out.stat().st_size > 20_000
    assert article_out.exists() and article_out.stat().st_size > 20_000
    assert slides_out.exists() and slides_out.stat().st_size > 20_000

    # 2) Consistência de metadados: o mesmo metadata.json flui para PDF e PPTX
    pdf_text = _extract_pdf_text(article_out)
    pptx_text = _extract_pptx_text(slides_out)
    for expected_meta_token in (
        custom_meta["title"],
        custom_meta["institution"],
        custom_meta["course"],
        custom_meta["discipline"],
        "Maria Clara Andrade",
        "João Pedro Siqueira",
    ):
        assert expected_meta_token in pdf_text, f"Metadado ausente no PDF: {expected_meta_token!r}"
        assert expected_meta_token in pptx_text, f"Metadado ausente no PPTX: {expected_meta_token!r}"

    # 3) Pacote de submissão (--package-dir) reúne os entregáveis obrigatórios + manifesto
    expected_packaged = [
        "artigo_cientifico.pdf",
        "analise_comparativa_regressao.ipynb",
        "insurance.csv",
        "requirements.txt",
        "apresentacao_projeto_integrador.pptx",
        "roteiro_apresentacao.md",
        "MANIFEST.json",
    ]
    for filename in expected_packaged:
        item = package_dir / filename
        assert item.exists() and item.stat().st_size > 0, f"Entregável ausente no pacote: {filename}"

    manifest = json.loads((package_dir / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["all_present"] is True
    assert len(manifest["deliverables"]) == 6


def test_committed_deliverables_exist_and_sync_metadata_and_metrics_across_pdf_and_pptx() -> None:
    """Todos os entregáveis da Seção 12 existem e compartilham metadados e métricas sincronizadas."""
    from src.build_all import verify_deliverables

    manifest = verify_deliverables()
    assert manifest["all_present"] is True
    assert manifest["count"] == 6

    meta = json.loads(METADATA_JSON.read_text(encoding="utf-8"))
    pdf_text = _extract_pdf_text(REPO_ROOT / "artifacts" / "artigo_cientifico.pdf")
    pptx_text = _extract_pptx_text(
        REPO_ROOT / "presentation" / "apresentacao_projeto_integrador.pptx"
    )

    # Metadados de config/metadata.json sincronizados entre Artigo PDF e Slides PPTX
    expected_meta_tokens = [
        meta["title"],
        meta["institution"],
        meta["course"],
        meta["discipline"],
        str(meta["year"]),
        *[author["name"] for author in meta["authors"]],
    ]
    for token in expected_meta_tokens:
        assert token in pdf_text, f"Metadado ausente no artigo PDF commitado: {token!r}"
        assert token in pptx_text, f"Metadado ausente nos slides PPTX commitados: {token!r}"

    # Métricas-chave sincronizadas com artifacts/results.json
    for numeric_token in ("1.337", "1.069", "268", "0,8826", "4.644,67"):
        assert numeric_token in pdf_text, f"Métrica ausente no PDF commitado: {numeric_token!r}"
        assert numeric_token in pptx_text, f"Métrica ausente no PPTX commitado: {numeric_token!r}"


def test_readme_documents_results_deliverables_reproduction_and_colab_in_portuguese() -> None:
    """README.md em português documenta achados, mapa da Seção 12, metadados, build local, Colab e fonte da Base Bruta."""
    readme_path = REPO_ROOT / "README.md"
    assert readme_path.exists(), "README.md não encontrado na raiz do repositório"
    text = readme_path.read_text(encoding="utf-8")
    lower = text.lower()

    required_links_and_paths = [
        "artifacts/artigo_cientifico.pdf",
        "notebooks/analise_comparativa_regressao.ipynb",
        "data/raw/insurance.csv",
        "requirements.txt",
        "requirements-dev.txt",
        "presentation/apresentacao_projeto_integrador.pptx",
        "presentation/roteiro_apresentacao.md",
        "config/metadata.json",
        "GLOSSARY.md",
        "docs/adr/",
    ]
    for path_ref in required_links_and_paths:
        assert path_ref in text, f"Referência obrigatória ausente no README.md: {path_ref!r}"

    required_commands_and_metrics = [
        "python -m src.build_all",
        "pytest",
        "0,0951",
        "12.894,78",
        "0,8069",
        "5.956,34",
        "0,8826",
        "4.644,67",
    ]
    for token in required_commands_and_metrics:
        assert token in text, f"Comando ou métrica ausente no README.md: {token!r}"

    required_topics = [
        "google colab",
        "brett lantz",
        "us census bureau",
        "base bruta",
        "base tratada",
        "conjunto de teste",
        "modelo simples (m1)",
        "modelo múltiplo padrão (m2)",
        "modelo múltiplo alternativo (m3)",
    ]
    for topic in required_topics:
        assert topic in lower, f"Tópico obrigatório ausente no README.md: {topic!r}"

    for forbidden in (
        "data leakage",
        "train set",
        "test set",
        "raw data",
        "holdout",
        "sinistro",
        "lantz (2013)",
        "packt publishing, 2013",
    ):
        assert forbidden not in lower, f"Termo proibido ou inconsistente encontrado no README.md: {forbidden!r}"
    assert "2019" in text, "Referência unificada a Lantz (2019) ausente no README.md"

