"""Testes comportamentais da Seam 2 para build e integridade do artigo científico em PDF."""

from __future__ import annotations

import json
import re
from pathlib import Path

from pypdf import PdfReader


REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_JSON = REPO_ROOT / "artifacts" / "results.json"
METADATA_JSON = REPO_ROOT / "config" / "metadata.json"


def _extract_pages_text(pdf_path: Path) -> list[str]:
    reader = PdfReader(str(pdf_path))
    return [page.extract_text() or "" for page in reader.pages]


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xad", "-")).strip()


def test_article_builder_compiles_pdf_with_metadata_and_dynamic_data(tmp_path: Path) -> None:
    """Compila o artigo em PDF consumindo metadata.json e results.json dinamicamente sem transcrição manual."""
    from src.article_builder import build_article

    output_pdf = tmp_path / "artigo_teste.pdf"
    built_path = build_article(
        results_path=RESULTS_JSON,
        metadata_path=METADATA_JSON,
        output_path=output_pdf,
    )

    assert built_path == output_pdf
    assert output_pdf.exists()
    assert output_pdf.stat().st_size > 10_000

    pages = _extract_pages_text(output_pdf)
    full_text = _normalize_ws("\n".join(pages))
    meta = json.loads(METADATA_JSON.read_text(encoding="utf-8"))

    # Metadados parametrizados renderizados no PDF
    assert meta["title"] in full_text
    assert meta["institution"] in full_text
    assert meta["course"] in full_text
    assert meta["discipline"] in full_text
    assert len(meta["authors"]) >= 1
    for author in meta["authors"]:
        assert author["name"] in full_text

    # Reatividade dinâmica: alterar metadata e um número em results altera o PDF compilado
    custom_meta = json.loads(json.dumps(meta))
    custom_meta["authors"][0]["name"] = "Autor Dinâmico Teste XYZ"
    custom_meta_path = tmp_path / "custom_metadata.json"
    custom_meta_path.write_text(json.dumps(custom_meta, ensure_ascii=False), encoding="utf-8")

    custom_results = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    custom_results["test_evaluation"]["models"]["M3"]["rmse"] = 4321.98
    custom_results["test_evaluation"]["comparison_table"][2]["test_rmse"] = 4321.98
    custom_results_path = tmp_path / "custom_results.json"
    custom_results_path.write_text(json.dumps(custom_results, ensure_ascii=False), encoding="utf-8")

    reactive_pdf = tmp_path / "artigo_reativo.pdf"
    build_article(
        results_path=custom_results_path,
        metadata_path=custom_meta_path,
        output_path=reactive_pdf,
    )
    reactive_text = _normalize_ws("\n".join(_extract_pages_text(reactive_pdf)))
    assert "Autor Dinâmico Teste XYZ" in reactive_text
    assert "4.321,98" in reactive_text


def test_compiled_article_meets_academic_structure_resumo_bounds_and_ground_truth_metrics(
    tmp_path: Path,
) -> None:
    """Valida seções obrigatórias, Resumo (150–250 palavras), 3–5 palavras-chave, métricas reais e requisitos da rubrica."""
    from src.article_builder import build_article

    output_pdf = tmp_path / "artigo_estrutura.pdf"
    build_article(
        results_path=RESULTS_JSON,
        metadata_path=METADATA_JSON,
        output_path=output_pdf,
    )

    pages = _extract_pages_text(output_pdf)
    full_text = _normalize_ws("\n".join(pages))

    # Seções obrigatórias (Seção 9 da rubrica)
    mandatory_headings = [
        "Resumo",
        "Palavras-chave:",
        "1. Introdução",
        "2. Fundamentação Teórica",
        "3. Metodologia",
        "4. Resultados",
        "5. Discussão",
        "6. Conclusão",
        "Referências",
    ]
    for heading in mandatory_headings:
        assert heading in full_text, f"Seção obrigatória ausente no PDF: {heading}"

    # Contagem de palavras do Resumo estritamente entre 150 e 250 palavras
    page1_norm = _normalize_ws(pages[0])
    resumo_match = re.search(r"Resumo\s+(.*?)\s+Palavras-chave:", page1_norm)
    assert resumo_match is not None, "Bloco de Resumo não encontrado na página 1"
    resumo_text = resumo_match.group(1).strip()
    resumo_words = resumo_text.split()
    assert 150 <= len(resumo_words) <= 250, (
        f"Resumo fora da faixa 150–250 palavras: {len(resumo_words)} palavras"
    )

    # 3 a 5 palavras-chave separadas por ponto e vírgula
    kw_match = re.search(r"Palavras-chave:\s*(.*?)(?:\.\s*1\.\s*Introdução|\s+1\.\s*Introdução)", page1_norm)
    assert kw_match is not None, "Lista de Palavras-chave não encontrada"
    raw_kw = kw_match.group(1).strip().rstrip(".")
    keywords = [k.strip() for k in raw_kw.split(";") if k.strip()]
    assert 3 <= len(keywords) <= 5, f"Esperadas 3 a 5 palavras-chave, encontradas {len(keywords)}: {keywords}"

    # Valores numéricos dinâmicos de referência provenientes de artifacts/results.json
    expected_numbers = [
        "1.338",     # Base Bruta
        "1.337",     # Base Tratada
        "1.069",     # Conjunto de Treinamento
        "268",       # Conjunto de Teste
        "0,0951",    # M1 R² Teste
        "12.894,78", # M1 RMSE Teste
        "0,8069",    # M2 R² Teste
        "5.956,34",  # M2 RMSE Teste
        "0,8826",    # M3 R² Teste
        "4.644,67",  # M3 RMSE Teste
        "2.883,52",  # M3 MAE Teste
        "1.455,64",  # M3 coef bmi × smoker
        "86,49",     # Breusch-Pagan M2 LM
        "5,22",      # Breusch-Pagan M3 LM
        "0,5157",    # Breusch-Pagan M3 p-valor
        "47,77",     # M3 VIF bruto máximo
        "1,28",      # M3 VIF centrado máximo
        "2,0088",    # M3 Durbin-Watson
        "0,1075",    # M3 Cook's D máximo
    ]
    for token in expected_numbers:
        assert token in full_text, f"Métrica obrigatória ausente no PDF: {token}"

    # Requisitos críticos da rubrica e terminologia do GLOSSARY.md
    lower_text = full_text.lower()
    assert "significância estatística" in lower_text
    assert "relevância prática" in lower_text
    assert "desempenho preditivo" in lower_text
    assert "causa e efeito" in lower_text
    assert "não comprova" in lower_text
    assert "amodal" in lower_text, "Tabela 1 e prosa devem indicar que charges é Amodal"

    for forbidden in ("sinistro", "m3_final", "m3 final", "modelo final", "data leakage"):
        assert forbidden not in lower_text, f"Termo proibido do GLOSSARY.md encontrado no PDF: {forbidden!r}"

    typ_source = (REPO_ROOT / "article" / "artigo.typ").read_text(encoding="utf-8")
    assert "eda_frequencias_categoricas.png" in typ_source, "Gráfico de barras categóricas deve estar embutido no artigo"
    assert "M3_final" not in typ_source, "Referência proibida M3_final encontrada em article/artigo.typ"

    glossary_terms = [
        "Beneficiário",
        "Custo Médico Individual",
        "Base Bruta",
        "Base Tratada",
        "Conjunto de Treinamento",
        "Conjunto de Teste",
        "Vazamento de Dados",
        "Modelo Simples (M1)",
        "Modelo Múltiplo Padrão (M2)",
        "Modelo Múltiplo Alternativo (M3)",
        "Erro-Padrão Robusto (HC3)",
    ]
    for term in glossary_terms:
        assert term in full_text, f"Termo do GLOSSARY.md ausente no PDF: {term}"


def test_article_cli_builds_pdf_with_body_pages_between_8_and_12_excluding_references(
    tmp_path: Path,
) -> None:
    """CLI compila o artigo com corpo estritamente entre 8 e 12 páginas (excluindo Referências) e bibliografia ABNT real."""
    import subprocess
    import sys

    output_pdf = tmp_path / "artigo_cli.pdf"
    proc = subprocess.run(
        [sys.executable, "-m", "src.article_builder", "--output", str(output_pdf)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"CLI falhou: {proc.stderr}"
    assert output_pdf.exists()

    pages = _extract_pages_text(output_pdf)
    total_pages = len(pages)

    # Localiza a página (1-indexada) onde inicia a seção Referências
    ref_page_index = None
    for idx, page_text in enumerate(pages):
        # Procura cabeçalho isolado "Referências" no início de linha
        if re.search(r"(?m)^\s*Referências\s*$", page_text):
            ref_page_index = idx
            break

    assert ref_page_index is not None, "Seção 'Referências' não localizada como cabeçalho dedicado no PDF"
    body_pages = ref_page_index  # páginas 0..(ref_page_index - 1) constituem o corpo excluindo Referências
    assert 8 <= body_pages <= 12, (
        f"Número de páginas do corpo (excluindo Referências) fora de 8–12: "
        f"body_pages={body_pages}, total_pages={total_pages}"
    )
    assert total_pages > body_pages, "Referências deve ocupar pelo menos 1 página após o corpo"

    # Verifica presença das referências bibliográficas clássicas reais e da fonte pública do dataset
    refs_text = _normalize_ws("\n".join(pages[ref_page_index:]))
    expected_authors = [
        "LANTZ",
        "GUJARATI",
        "MONTGOMERY",
        "KUTNER",
        "FOX",
        "SHAPIRO",
        "BREUSCH",
        "DURBIN",
        "COOK",
        "MACKINNON",
        "PEDREGOSA",
        "SEABOLD",
        "MCKINNEY",
    ]
    for author in expected_authors:
        assert author in refs_text.upper(), f"Referência obrigatória ausente na seção Referências: {author}"
    assert "STEDY/MACHINE-LEARNING-WITH-R-DATASETS" in refs_text.upper(), (
        "Referência bibliográfica explícita da fonte pública do dataset (stedy/Machine-Learning-with-R-datasets) ausente"
    )
    assert "INSURANCE.CSV" in refs_text.upper(), (
        "URL/referência de insurance.csv ausente na seção Referências"
    )

    full_text = _normalize_ws("\n".join(pages))
    for leaked in ("#spl.", "#m1.", "#m2.", "#m3.", "#fmt_"):
        assert leaked not in full_text, f"Token Typst não interpolado encontrado no PDF: {leaked!r}"



