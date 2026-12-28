"""Testes comportamentais da Seam 2 para o gerador de slides (.pptx) e roteiro cronometrado."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from pptx import Presentation


REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_JSON = REPO_ROOT / "artifacts" / "results.json"
FIGURES_DIR = REPO_ROOT / "artifacts" / "figures"


def test_cli_generates_valid_widescreen_pptx_with_metadata_fallback_and_override(tmp_path: Path):
    """CLI `python -m src.slides_builder` gera deck 16:9 válido com fallback e override de metadados."""
    out_default = tmp_path / "deck_default.pptx"
    cmd_default = [
        sys.executable,
        "-m",
        "src.slides_builder",
        "--results",
        str(RESULTS_JSON),
        "--figures-dir",
        str(FIGURES_DIR),
        "--output",
        str(out_default),
        "--metadata",
        str(tmp_path / "missing_metadata.json"),
    ]
    res_default = subprocess.run(
        cmd_default, cwd=REPO_ROOT, capture_output=True, text=True, check=False
    )
    assert res_default.returncode == 0, f"stderr: {res_default.stderr}\nstdout: {res_default.stdout}"
    assert out_default.exists() and out_default.stat().st_size > 10_000

    prs = Presentation(str(out_default))
    # Widescreen 16:9 (~13.333 in x 7.5 in)
    aspect_ratio = prs.slide_width / prs.slide_height
    assert 1.75 <= aspect_ratio <= 1.80
    assert len(prs.slides) >= 10

    # Verifica fallback de placeholders na capa quando config/metadata.json não existe
    cover_text = "\n".join(
        shape.text_frame.text for shape in prs.slides[0].shapes if shape.has_text_frame
    )
    assert "[" in cover_text and "]" in cover_text

    # Verifica override com config/metadata.json customizado
    custom_meta = tmp_path / "metadata.json"
    custom_meta.write_text(
        json.dumps(
            {
                "title": "Título Customizado Teste",
                "authors": ["Ana Silva", "Bruno Costa"],
                "institution": "Universidade Exemplo",
                "discipline": "Estatística Aplicada II",
                "course": "Ciência de Dados",
                "date": "2026/2",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    out_custom = tmp_path / "deck_custom.pptx"
    res_custom = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.slides_builder",
            "--results",
            str(RESULTS_JSON),
            "--figures-dir",
            str(FIGURES_DIR),
            "--output",
            str(out_custom),
            "--metadata",
            str(custom_meta),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_custom.returncode == 0, f"stderr: {res_custom.stderr}"
    prs_custom = Presentation(str(out_custom))
    custom_cover = "\n".join(
        shape.text_frame.text for shape in prs_custom.slides[0].shapes if shape.has_text_frame
    )
    assert "Ana Silva" in custom_cover
    assert "Universidade Exemplo" in custom_cover


def _extract_slide_text(slide) -> str:
    parts: list[str] = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            parts.append(shape.text_frame.text)
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    parts.append(cell.text)
    return "\n".join(parts)


def test_slides_cover_all_8_mandatory_topics_embed_charts_notes_and_dynamic_results(tmp_path: Path):
    """Deck cobre os 8 tópicos obrigatórios da Seção 10, embute gráficos reais, notas e números de results.json."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    from src.slides_builder import build_presentation, fmt_dec, fmt_int

    out_path = tmp_path / "deck_full.pptx"
    build_presentation(
        results_path=RESULTS_JSON,
        output_path=out_path,
        figures_dir=FIGURES_DIR,
        metadata_path=tmp_path / "no_meta.json",
    )

    prs = Presentation(str(out_path))
    assert 12 <= len(prs.slides) <= 15

    per_slide_texts = [_extract_slide_text(sl) for sl in prs.slides]
    full_text_lower = "\n".join(per_slide_texts).lower()

    # 1) Cobertura dos 8 tópicos obrigatórios da Seção 10
    mandatory_topics = {
        "1_problema_objetivos": ["problema", "objetivo"],
        "2_base_preparacao": ["base bruta", "base tratada", "preparação"],
        "3_metodologia": ["metodologia", "vazamento de dados", "80/20"],
        "4_diagnosticos_python": ["shapiro-wilk", "breusch-pagan", "vif", "cook", "hc3"],
        "5_resultados_tres_modelos": ["modelo simples (m1)", "modelo múltiplo padrão (m2)", "modelo múltiplo alternativo (m3)"],
        "6_comparacao_metricas": ["r²", "mae", "mse", "rmse", "conjunto de teste"],
        "7_discussao_modelo_recomendado": ["discussão", "modelo recomendado", "causalidade"],
        "8_conclusoes_limitacoes": ["conclusões", "limitações"],
    }
    for topic_key, keywords in mandatory_topics.items():
        for kw in keywords:
            assert kw in full_text_lower, f"Tópico {topic_key} sem termo esperado: {kw!r}"

    # 2) Notas do apresentador presentes em todos os slides
    for idx, sl in enumerate(prs.slides, start=1):
        assert sl.has_notes_slide, f"Slide {idx} sem notes_slide"
        notes = sl.notes_slide.notes_text_frame.text.strip()
        assert len(notes) >= 60, f"Slide {idx} com nota curta demais ({len(notes)} chars)"

    # 3) Figuras reais embutidas (Picture shapes >= 4) e dentro dos limites do slide
    picture_shapes = []
    for idx, sl in enumerate(prs.slides, start=1):
        for sh in sl.shapes:
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                picture_shapes.append((idx, sh))
                assert sh.left >= 0, f"Slide {idx}: imagem ultrapassa margem esquerda"
                assert sh.top >= 0, f"Slide {idx}: imagem ultrapassa margem superior"
                assert sh.left + sh.width <= prs.slide_width + 20_000, (
                    f"Slide {idx}: imagem ultrapassa margem direita"
                )
                assert sh.top + sh.height <= prs.slide_height + 20_000, (
                    f"Slide {idx}: imagem ultrapassa margem inferior"
                )
    assert len(picture_shapes) >= 4, f"Esperado >= 4 imagens embutidas, encontrado {len(picture_shapes)}"

    # 4) Paridade dinâmica com artifacts/results.json (fonte única da verdade)
    results = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    m1_test = results["test_evaluation"]["models"]["M1"]
    m2_test = results["test_evaluation"]["models"]["M2"]
    m3_test = results["test_evaluation"]["models"]["M3"]
    diag_by_model = {row["model"]: row for row in results["diagnostics"]["summary_table"]}

    expected_dynamic_tokens = [
        fmt_int(results["dataset"]["n_raw"]),
        fmt_int(results["dataset"]["n_clean"]),
        fmt_int(results["split"]["n_train"]),
        fmt_int(results["split"]["n_test"]),
        fmt_dec(m1_test["r2"], 4),
        fmt_dec(m2_test["r2"], 4),
        fmt_dec(m3_test["r2"], 4),
        fmt_dec(m3_test["rmse"], 2),
        fmt_dec(diag_by_model["M2"]["breusch_pagan_lm"], 2),
        fmt_dec(diag_by_model["M3"]["max_vif_centered"], 2),
        fmt_dec(diag_by_model["M3"]["cooks_d_max"], 4),
        "100%",
    ]
    full_text = "\n".join(per_slide_texts)
    for token in expected_dynamic_tokens:
        assert token in full_text, f"Valor dinâmico de results.json ausente nos slides: {token!r}"

    # 5) Consistência terminológica com GLOSSARY.md e Lantz (2019) nos slides e notas do apresentador
    all_notes_lower = "\n".join(sl.notes_slide.notes_text_frame.text for sl in prs.slides).lower()
    combined_lower = full_text_lower + "\n" + all_notes_lower
    for forbidden in (
        "data leakage",
        "train set",
        "test set",
        "raw data",
        "holdout",
        "sinistro",
        "m3_final",
        "m3 final",
        "modelo final",
        "lantz (2013)",
        "lantz, 2013",
    ):
        assert forbidden not in combined_lower, f"Termo proibido encontrado nos slides/notas: {forbidden!r}"

    # 6) Unificação das 4 hipóteses (H1–H4) no Slide 2 e citação consistente Lantz (2019)
    slide2_text = per_slide_texts[1]
    for hyp in ("H1", "H2", "H3", "H4"):
        assert hyp in slide2_text, f"Hipótese {hyp} ausente no Slide 2"
    assert "Lantz (2019)" in full_text and "2019" in per_slide_texts[-1]

    # 7) Reatividade dinâmica nas Speaker Notes (zero métricas hardcoded)
    custom_results = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    custom_results["test_evaluation"]["models"]["M3"]["rmse"] = 4321.98
    custom_results["test_evaluation"]["comparison_table"][2]["test_rmse"] = 4321.98
    custom_res_path = tmp_path / "custom_results.json"
    custom_res_path.write_text(json.dumps(custom_results, ensure_ascii=False), encoding="utf-8")
    reactive_pptx = tmp_path / "deck_reactive.pptx"
    build_presentation(
        results_path=custom_res_path,
        output_path=reactive_pptx,
        figures_dir=FIGURES_DIR,
        metadata_path=tmp_path / "no_meta.json",
    )
    prs_r = Presentation(str(reactive_pptx))
    slide10_notes = prs_r.slides[9].notes_slide.notes_text_frame.text
    assert "4.321,98" in slide10_notes, "Speaker Notes do Slide 10 devem interpolar dinamicamente o RMSE de M3"


def test_timed_script_covers_4_balanced_blocks_12_to_18_min_and_8_topics():
    """Roteiro em Markdown tem 4 blocos modulares (12–18 min), alocação 1–4 integrantes e os 8 tópicos."""
    import re

    script_path = REPO_ROOT / "presentation" / "roteiro_apresentacao.md"
    assert script_path.exists(), "Roteiro presentation/roteiro_apresentacao.md não encontrado"
    content = script_path.read_text(encoding="utf-8")
    content_lower = content.lower()

    # 4 blocos modulares explícitos com faixas de tempo MM:SS–MM:SS
    block_pattern = re.compile(
        r"##\s+Bloco\s+([1-4])\b[^\n]*?\((\d{2}):(\d{2})\s*[–-]\s*(\d{2}):(\d{2})",
        flags=re.IGNORECASE,
    )
    matches = block_pattern.findall(content)
    assert [m[0] for m in matches] == ["1", "2", "3", "4"], (
        f"Esperados Blocos 1..4 com timestamps MM:SS–MM:SS, encontrado: {matches}"
    )

    total_seconds = 0
    prev_end = 0
    for block_id, s_min, s_sec, e_min, e_sec in matches:
        start_s = int(s_min) * 60 + int(s_sec)
        end_s = int(e_min) * 60 + int(e_sec)
        duration_s = end_s - start_s
        assert start_s == prev_end, f"Bloco {block_id} não inicia onde o anterior terminou"
        assert 180 <= duration_s <= 270, (
            f"Bloco {block_id} fora da faixa equilibrada (3–4,5 min): {duration_s}s"
        )
        total_seconds += duration_s
        prev_end = end_s

    total_minutes = total_seconds / 60.0
    assert 12.0 <= total_minutes <= 18.0, (
        f"Duração total ({total_minutes:.2f} min) fora da janela obrigatória 12–18 min"
    )

    # Guia de alocação para 1, 2, 3 e 4 integrantes
    for n_members in ("1 integrante", "2 integrantes", "3 integrantes", "4 integrantes"):
        assert n_members in content_lower, f"Alocação ausente no roteiro: {n_members!r}"

    # Cobertura dos 8 tópicos obrigatórios, 4 hipóteses unificadas e raciocínio estatístico aprofundado
    required_concepts = [
        "tópico 1",
        "tópico 2",
        "tópico 3",
        "tópico 4",
        "tópico 5",
        "tópico 6",
        "tópico 7",
        "tópico 8",
        "(h1)",
        "(h2)",
        "(h3)",
        "(h4)",
        "lantz, 2019",
        "vazamento de dados",
        "breusch-pagan",
        "shapiro-wilk",
        "vif",
        "cook",
        "hc3",
        "bmi × smoker",
        "p > 0,05",
        "sobreajuste",
        "causalidade",
        "não ler código",
    ]
    for concept in required_concepts:
        assert concept in content_lower, f"Conceito obrigatório ausente no roteiro: {concept!r}"

    # Consistência com GLOSSARY.md e Lantz (2019)
    for forbidden in (
        "data leakage",
        "train set",
        "test set",
        "raw data",
        "holdout",
        "sinistro",
        "linha #581",
        "lantz, 2013",
        "lantz (2013)",
        "m3_final",
        "m3 final",
        "modelo final",
    ):
        assert forbidden not in content_lower, f"Termo proibido encontrado no roteiro: {forbidden!r}"


def test_committed_presentation_pptx_exists_and_is_readable():
    """Arquivo entregável presentation/apresentacao_projeto_integrador.pptx existe e abre sem erros."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    pptx_path = REPO_ROOT / "presentation" / "apresentacao_projeto_integrador.pptx"
    assert pptx_path.exists(), "Deck presentation/apresentacao_projeto_integrador.pptx não encontrado"
    prs = Presentation(str(pptx_path))
    assert len(prs.slides) == 14
    pictures = [
        sh
        for sl in prs.slides
        for sh in sl.shapes
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE
    ]
    assert len(pictures) >= 5


