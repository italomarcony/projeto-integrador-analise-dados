"""Gerador reproduzível de apresentação acadêmica (.pptx) em 16:9 a partir de artifacts/results.json.

Uso:
    python -m src.slides_builder
    python -m src.slides_builder --results artifacts/results.json --output presentation/apresentacao_projeto_integrador.pptx
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS_PATH = REPO_ROOT / "artifacts" / "results.json"
DEFAULT_FIGURES_DIR = REPO_ROOT / "artifacts" / "figures"
DEFAULT_METADATA_PATH = REPO_ROOT / "config" / "metadata.json"
DEFAULT_OUTPUT_PATH = REPO_ROOT / "presentation" / "apresentacao_projeto_integrador.pptx"

# Dimensões 16:9 widescreen (em polegadas)
SLIDE_WIDTH_IN = 13.333
SLIDE_HEIGHT_IN = 7.500

# Paleta acadêmica harmonizada com as figuras Matplotlib do pipeline
NAVY = RGBColor(0x1B, 0x36, 0x5D)
NAVY_DARK = RGBColor(0x11, 0x24, 0x40)
NAVY_SOFT = RGBColor(0xE8, 0xEE, 0xF5)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
TEAL_LIGHT = RGBColor(0xE6, 0xF4, 0xF1)
AMBER = RGBColor(0xC2, 0x59, 0x0C)
AMBER_LIGHT = RGBColor(0xFF, 0xF4, 0xE6)
ICE_BG = RGBColor(0xF8, 0xFA, 0xFC)
CARD_BG = RGBColor(0xFF, 0xFF, 0xFF)
BORDER_GRAY = RGBColor(0xCB, 0xD5, 0xE1)
ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HIGHLIGHT_M3 = RGBColor(0xDC, 0xF2, 0xEC)
RED_SOFT = RGBColor(0xB9, 0x1C, 0x1C)

FONT_FAMILY = "Calibri"
TOTAL_SLIDES = 14


# ---------------------------------------------------------------------------
# Formatação pt-BR consistente com o artigo e figuras do pipeline
# ---------------------------------------------------------------------------


def fmt_int(value: int | float) -> str:
    return f"{int(round(value)):,}".replace(",", ".")


def fmt_dec(value: float, decimals: int = 2) -> str:
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_usd(value: float, decimals: int = 2, signed: bool = False) -> str:
    sign = ""
    if signed and value > 0:
        sign = "+"
    elif value < 0:
        sign = "-"
    abs_str = fmt_dec(abs(value), decimals)
    return f"{sign}US$ {abs_str}"


def fmt_pct(value_pct: float, decimals: int = 1) -> str:
    return f"{fmt_dec(value_pct, decimals)}%"


def fmt_pval(p_value: float) -> str:
    if p_value < 0.001:
        return "< 0,001"
    return fmt_dec(p_value, 4)


# ---------------------------------------------------------------------------
# Metadados com fallback seguro para placeholders editáveis
# ---------------------------------------------------------------------------


def load_metadata(metadata_path: Path | None) -> dict[str, str]:
    """Carrega metadados de config/metadata.json (se existir) com fallback para placeholders."""
    defaults = {
        "title": "Análise Comparativa de Modelos de Regressão Linear para Custos Médicos Individuais em Python",
        "subtitle": (
            "Estimação MQO, Diagnóstico de Pressupostos, Robustez HC3 e Avaliação Preditiva "
            "na Base Medical Cost Personal"
        ),
        "authors": "[Integrante 1] • [Integrante 2] • [Integrante 3] • [Integrante 4]",
        "institution": "[Instituição de Ensino]",
        "course": "[Curso de Graduação / Pós-Graduação]",
        "discipline": "[Disciplina: Estatística Aplicada]",
        "date": "[Semestre / Ano]",
    }
    if metadata_path is None or not metadata_path.exists():
        return defaults

    raw = json.loads(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return defaults

    def _pick(*keys: str, fallback: str) -> str:
        for key in keys:
            val = raw.get(key)
            if val is None:
                continue
            if isinstance(val, list):
                parts = []
                for item in val:
                    if isinstance(item, dict):
                        name = item.get("name")
                        if name:
                            parts.append(str(name))
                    elif str(item).strip():
                        parts.append(str(item).strip())
                if parts:
                    return " • ".join(parts)
            elif str(val).strip():
                return str(val).strip()
        return fallback

    return {
        "title": _pick("title", fallback=defaults["title"]),
        "subtitle": _pick("subtitle", fallback=defaults["subtitle"]),
        "authors": _pick("authors", fallback=defaults["authors"]),
        "institution": _pick("institution", fallback=defaults["institution"]),
        "course": _pick("course", fallback=defaults["course"]),
        "discipline": _pick("discipline", fallback=defaults["discipline"]),
        "date": _pick("date", "year", fallback=defaults["date"]),
    }


# ---------------------------------------------------------------------------
# Primitivas de layout limpo (16:9)
# ---------------------------------------------------------------------------


def _set_slide_bg(slide: Any, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor,
    line_color: RGBColor | None = None,
    line_pt: float = 0.75,
    rounded: bool = False,
) -> Any:
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    if rounded:
        shape.adjustments[0] = 0.05
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_pt)
    return shape


def _add_textbox(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str = "",
    font_size: int = 13,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = SLATE,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
) -> Any:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.name = FONT_FAMILY
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return tb


def _add_bullets(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, str]],
    font_size: int = 12,
    space_after: int = 6,
    lead_color: RGBColor = NAVY,
    body_color: RGBColor = SLATE,
) -> Any:
    """Adiciona lista de tópicos com prefixo em negrito e corpo enxuto."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)

    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15

        r_bullet = p.add_run()
        r_bullet.text = "▸ "
        r_bullet.font.name = FONT_FAMILY
        r_bullet.font.size = Pt(font_size)
        r_bullet.font.bold = True
        r_bullet.font.color.rgb = TEAL

        if lead:
            r_lead = p.add_run()
            r_lead.text = f"{lead}: " if body else lead
            r_lead.font.name = FONT_FAMILY
            r_lead.font.size = Pt(font_size)
            r_lead.font.bold = True
            r_lead.font.color.rgb = lead_color

        if body:
            r_body = p.add_run()
            r_body.text = body
            r_body.font.name = FONT_FAMILY
            r_body.font.size = Pt(font_size)
            r_body.font.color.rgb = body_color
    return tb


def _add_card(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str | None = None,
    accent: RGBColor = NAVY,
    bg_color: RGBColor = CARD_BG,
    border_color: RGBColor = BORDER_GRAY,
) -> None:
    _add_rect(slide, left, top, width, height, bg_color, line_color=border_color, line_pt=0.8, rounded=True)
    _add_rect(slide, left, top, width, 0.06, accent)
    if title:
        _add_textbox(
            slide,
            left + 0.16,
            top + 0.12,
            width - 0.32,
            0.34,
            title,
            font_size=13,
            bold=True,
            color=accent,
        )


def _add_kpi_card(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    value: str,
    label: str,
    sublabel: str = "",
    accent: RGBColor = NAVY,
    bg_color: RGBColor = CARD_BG,
) -> None:
    _add_rect(slide, left, top, width, height, bg_color, line_color=BORDER_GRAY, line_pt=0.8, rounded=True)
    _add_rect(slide, left, top, 0.08, height, accent)
    _add_textbox(
        slide, left + 0.18, top + 0.10, width - 0.26, 0.42, value, font_size=21, bold=True, color=accent
    )
    _add_textbox(
        slide, left + 0.18, top + 0.50, width - 0.26, 0.28, label, font_size=11, bold=True, color=SLATE
    )
    if sublabel:
        _add_textbox(
            slide, left + 0.18, top + 0.76, width - 0.26, 0.28, sublabel, font_size=9.5, color=MUTED
        )


def _add_styled_table(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float] | None = None,
    font_size: int = 10,
    highlight_row_idx: int | None = None,
    right_align_cols: set[int] | None = None,
) -> Any:
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(height))
    table = shape.table
    right_cols = right_align_cols or set()

    if col_widths:
        for idx, cw in enumerate(col_widths):
            table.columns[idx].width = Inches(cw)

    # Cabeçalho
    for c_idx, h_text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.06)
        cell.margin_right = Inches(0.06)
        cell.margin_top = Inches(0.04)
        cell.margin_bottom = Inches(0.04)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT if c_idx in right_cols else PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h_text
        r.font.name = FONT_FAMILY
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    # Linhas de dados
    for r_idx, row_vals in enumerate(rows):
        is_hl = highlight_row_idx is not None and r_idx == highlight_row_idx
        bg = HIGHLIGHT_M3 if is_hl else (CARD_BG if r_idx % 2 == 0 else ROW_ALT)
        for c_idx, val in enumerate(row_vals):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if c_idx in right_cols else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = FONT_FAMILY
            r.font.size = Pt(font_size)
            r.font.bold = is_hl or (c_idx == 0)
            r.font.color.rgb = NAVY if is_hl else SLATE

    return shape


def _add_picture_fitted(
    slide: Any,
    image_path: Path,
    box_left: float,
    box_top: float,
    box_width: float,
    box_height: float,
) -> Any:
    """Embute imagem PNG preservando exatamente a razão de aspecto original dentro da caixa."""
    if not image_path.exists():
        raise FileNotFoundError(f"Figura obrigatória não encontrada: {image_path}")
    with Image.open(image_path) as img:
        img_w, img_h = img.size
    img_aspect = img_w / img_h
    box_aspect = box_width / box_height

    if img_aspect >= box_aspect:
        final_w = box_width
        final_h = box_width / img_aspect
    else:
        final_h = box_height
        final_w = box_height * img_aspect

    final_left = box_left + (box_width - final_w) / 2.0
    final_top = box_top + (box_height - final_h) / 2.0
    return slide.shapes.add_picture(
        str(image_path),
        Inches(final_left),
        Inches(final_top),
        width=Inches(final_w),
        height=Inches(final_h),
    )


def _set_notes(slide: Any, notes_text: str) -> None:
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = notes_text.strip()


def _add_header_and_footer(
    slide: Any,
    kicker: str,
    title: str,
    slide_num: int,
    total_slides: int = TOTAL_SLIDES,
    accent: RGBColor = TEAL,
) -> None:
    _set_slide_bg(slide, ICE_BG)
    _add_rect(slide, 0.0, 0.0, SLIDE_WIDTH_IN, 0.08, NAVY)
    _add_rect(slide, 0.0, 0.0, 2.35, 0.08, accent)
    _add_textbox(
        slide, 0.55, 0.15, 11.5, 0.24, kicker.upper(), font_size=10, bold=True, color=accent
    )
    _add_textbox(
        slide, 0.55, 0.38, 12.23, 0.50, title, font_size=21, bold=True, color=NAVY
    )
    _add_rect(slide, 0.55, 0.94, 12.23, 0.015, BORDER_GRAY)

    _add_rect(slide, 0.55, 7.10, 12.23, 0.01, BORDER_GRAY)
    _add_textbox(
        slide,
        0.55,
        7.14,
        9.8,
        0.26,
        "Projeto Integrador de Análise de Dados  |  Regressão Linear em Python (Escala USD)",
        font_size=9,
        color=MUTED,
    )
    _add_textbox(
        slide,
        11.2,
        7.14,
        1.58,
        0.26,
        f"{slide_num:02d} / {total_slides:02d}",
        font_size=9,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.RIGHT,
    )


# ---------------------------------------------------------------------------
# Construtores de cada slide (1 a 14)
# ---------------------------------------------------------------------------


def _build_slide_01_cover(prs: Presentation, results: dict[str, Any], meta: dict[str, str]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(s, NAVY)
    _add_rect(s, 0.0, 0.0, 0.28, SLIDE_HEIGHT_IN, TEAL)
    _add_rect(s, 0.28, 0.0, 0.08, SLIDE_HEIGHT_IN, AMBER)

    _add_textbox(
        s,
        0.85,
        0.72,
        11.8,
        0.34,
        "PROJETO INTEGRADOR DE ANÁLISE DE DADOS  •  APRESENTAÇÃO CIENTÍFICA",
        font_size=11,
        bold=True,
        color=RGBColor(0x99, 0xF6, 0xE4),
    )
    _add_textbox(s, 0.85, 1.22, 11.7, 1.55, meta["title"], font_size=31, bold=True, color=WHITE)
    _add_textbox(
        s,
        0.85,
        2.88,
        11.5,
        0.82,
        meta["subtitle"],
        font_size=16,
        color=RGBColor(0xCB, 0xD5, 0xE1),
    )
    _add_rect(s, 0.85, 3.92, 2.6, 0.05, AMBER)

    meta_lines = (
        f"Equipe: {meta['authors']}\n"
        f"{meta['institution']}  |  {meta['course']}\n"
        f"{meta['discipline']}  •  {meta['date']}"
    )
    _add_textbox(
        s, 0.85, 4.14, 11.5, 1.25, meta_lines, font_size=13, color=RGBColor(0xE2, 0xE8, 0xF0)
    )

    m3_test = results["test_evaluation"]["models"]["M3"]
    kpis = [
        (fmt_int(results["dataset"]["n_clean"]), "Beneficiários (Base Tratada)"),
        ("3 Modelos MQO", "M1, M2 e M3 em escala USD"),
        ("6 Diagnósticos + HC3", "100% concordância inferencial"),
        (fmt_pct(m3_test["r2"] * 100, 1), "R² de M3 no Conjunto de Teste"),
    ]
    card_w, gap = 2.75, 0.25
    for idx, (val, label) in enumerate(kpis):
        x = 0.85 + idx * (card_w + gap)
        _add_rect(s, x, 5.75, card_w, 1.18, NAVY_DARK, line_color=TEAL, line_pt=1.0, rounded=True)
        _add_textbox(s, x + 0.14, 5.88, card_w - 0.28, 0.46, val, font_size=20, bold=True, color=WHITE)
        _add_textbox(
            s,
            x + 0.14,
            6.40,
            card_w - 0.28,
            0.40,
            label,
            font_size=10,
            color=RGBColor(0x94, 0xA3, 0xB8),
        )

    _set_notes(
        s,
        "BLOCO 1 — SLIDE 1 (00:00–00:30 | 30 s)\n"
        "Abertura: apresente a equipe e contextualize a pesquisa aplicada conduzida integralmente em Python. "
        "Destaque que o foco desta apresentação é explicar o raciocínio estatístico por trás da construção, "
        "diagnóstico e comparação justa de três modelos de regressão linear na mesma escala em dólares (USD), "
        "e não ler código ou repetir tabelas.",
    )


def _build_slide_02_problem(prs: Presentation, results: dict[str, Any]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 1  •  Problema de Pesquisa e Objetivos",
        "Por que investigar os determinantes do Custo Médico Individual?",
        slide_num=2,
        accent=TEAL,
    )

    # Coluna esquerda: Problema + Objetivos
    _add_card(s, 0.55, 1.10, 6.20, 2.05, "Problema de Pesquisa", accent=NAVY, bg_color=NAVY_SOFT)
    _add_textbox(
        s,
        0.73,
        1.58,
        5.84,
        1.42,
        "Quais fatores demográficos, antropométricos e comportamentais estão associados à variação "
        "do Custo Médico Individual de Beneficiários de planos de saúde, e qual especificação de "
        "regressão linear oferece o melhor equilíbrio entre interpretabilidade, atendimento aos "
        "pressupostos e desempenho preditivo em USD?",
        font_size=13,
        bold=True,
        color=NAVY,
    )

    _add_card(s, 0.55, 3.35, 6.20, 3.55, "Objetivo Geral e Objetivos Específicos", accent=TEAL)
    _add_bullets(
        s,
        0.72,
        3.82,
        5.86,
        2.95,
        [
            ("Objetivo geral", "Construir, diagnosticar e comparar três modelos de regressão linear (M1, M2 e M3) em Python para explicar e prever o Custo Médico Individual."),
            ("Preparação e EDA", "Auditar a Base Bruta, construir a Base Tratada e investigar associações, não linearidades e extremos."),
            ("Inferência e diagnóstico", "Avaliar os 6 pressupostos clássicos em Python e verificar robustez com Erro-Padrão Robusto (HC3)."),
            ("Avaliação justa", "Comparar os três modelos em escala USD no Conjunto de Teste selado (20%) sem Vazamento de Dados."),
        ],
        font_size=12,
        space_after=8,
    )

    # Coluna direita: Variáveis + Hipóteses
    _add_card(s, 7.00, 1.10, 5.78, 2.75, "Estrutura das Variáveis (Opção A — Regressão Linear)", accent=NAVY)
    _add_styled_table(
        s,
        7.16,
        1.58,
        5.46,
        2.10,
        headers=["Papel", "Variáveis", "Tipo / Escala"],
        rows=[
            ["Resposta (Y)", "charges (Custo Médico Individual)", "Quantitativa contínua (USD)"],
            ["Preditores numéricos", "age, bmi, children", "Anos, kg/m², nº dependentes"],
            ["Preditores categóricos", "smoker, sex, region (4 regiões)", "Binárias / dummies (sem redundância)"],
            ["Método escolhido", "MQO clássico + validação HC3", "Escala original USD (ADR-0003)"],
        ],
        col_widths=[1.45, 2.25, 1.76],
        font_size=10,
    )

    _add_card(s, 7.00, 4.05, 5.78, 2.85, "Hipóteses Iniciais da Pesquisa (H1–H4)", accent=AMBER, bg_color=AMBER_LIGHT)
    _add_bullets(
        s,
        7.16,
        4.50,
        5.46,
        2.32,
        [
            ("H1 — Idade crescente", "A idade (`age`) apresenta associação positiva com o Custo Médico Individual."),
            ("H2 — Tabagismo dominante", "O tabagismo (`smoker`) exerce o maior efeito positivo isolado sobre o custo."),
            ("H3 — Interação IMC × Tabagismo", "O efeito do IMC (`bmi`) é potencializado entre fumantes (`bmi × smoker`)."),
            ("H4 — Fatores marginais", "Sexo (`sex`) e região (`region`) têm contribuição marginal após controle conjunto."),
        ],
        font_size=10.5,
        space_after=4,
        lead_color=AMBER,
    )

    _set_notes(
        s,
        "BLOCO 1 — SLIDE 2 (00:30–01:35 | 1 min 05 s)\n"
        "Explique a relevância prática do problema (precificação atuarial e gestão de risco em saúde suplementar) "
        "e por que escolhemos Regressão Linear (Opção A): nossa variável resposta, o Custo Médico Individual (`charges`), "
        "é quantitativa contínua em dólares anuais. Destaque as 4 hipóteses iniciais (H1–H4) formuladas antes da modelagem — "
        "idade crescente (H1), tabagismo dominante (H2), interação IMC × tabagismo (H3) e papel marginal de sexo e região (H4) — "
        "alinhadas exatamente ao artigo científico e ao notebook.",
    )


def _build_slide_03_data_prep(prs: Presentation, results: dict[str, Any]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 2  •  Base de Dados e Preparação",
        "Auditoria de qualidade: da Base Bruta à Base Tratada sem distorções",
        slide_num=3,
        accent=TEAL,
    )

    ds = results["dataset"]
    audit = results["audit"]
    desc_q = results["descriptive"]["quantitative"]
    smoker_cat = results["correlations"]["categorical_associations_with_charges"]["smoker"]
    iqr_charges = audit["extremes_iqr"]["charges"]
    smoker_outlier_pct = results["correlations"]["eda_questions"]["potential_outliers"][
        "smoker_percentage_among_charges_outliers"
    ]

    # Faixa superior de 4 KPIs
    kpis = [
        (fmt_int(ds["n_raw"]), "Base Bruta (insurance.csv)", "Lantz (2019) — 7 colunas", NAVY),
        (f"-{fmt_int(audit['exact_duplicates_count'])}", "Duplicata Exata Removida", "Registro #581 (19 anos, NW)", AMBER),
        (fmt_int(ds["n_clean"]), "Base Tratada", f"{audit['total_missing']} ausentes | 0 inconsistentes", TEAL),
        (
            f"{fmt_int(iqr_charges['count'])} ({fmt_pct(iqr_charges['percentage'], 1)})",
            "Extremos em charges Preservados",
            f"{fmt_pct(smoker_outlier_pct, 1)} são fumantes reais",
            NAVY,
        ),
    ]
    kw, gap = 2.92, 0.18
    for idx, (val, lbl, sub, col) in enumerate(kpis):
        _add_kpi_card(s, 0.55 + idx * (kw + gap), 1.08, kw, 1.12, val, lbl, sub, accent=col)

    # Coluna esquerda: Protocolo de preparação
    _add_card(s, 0.55, 2.38, 5.45, 4.52, "Decisões de Auditoria e Preparação em Python", accent=NAVY)
    _add_bullets(
        s,
        0.72,
        2.86,
        5.12,
        3.90,
        [
            ("Fonte pública confiável", "Medical Cost Personal Dataset (Lantz, 2019), preservado integralmente como Base Bruta com verificação SHA-256."),
            ("Limpeza determinística", f"{audit['total_missing']} valores ausentes; remoção de apenas {audit['exact_duplicates_count']} duplicata exata, passando de {fmt_int(ds['n_raw'])} para {fmt_int(ds['n_clean'])} Beneficiários únicos."),
            ("Consistência de domínio", f"Idades entre {fmt_int(desc_q['age']['min'])} e {fmt_int(desc_q['age']['max'])} anos, IMC entre {fmt_dec(desc_q['bmi']['min'], 2)} e {fmt_dec(desc_q['bmi']['max'], 2)} kg/m², dependentes {fmt_int(desc_q['children']['min'])}–{fmt_int(desc_q['children']['max'])} e custos estritamente positivos."),
            ("Por que preservar extremos?", f"Pela regra 1,5×IQR, {fmt_int(iqr_charges['count'])} custos superam {fmt_usd(iqr_charges['upper_fence'], 0)} — {fmt_pct(smoker_outlier_pct, 1)} são fumantes legítimos; removê-los enviesaria o risco atuarial."),
            ("Zero Vazamento de Dados", "Nenhuma estatística amostral (média/desvio) foi aplicada antes da divisão 80/20."),
        ],
        font_size=11.5,
        space_after=8,
    )

    # Coluna direita: Tabela descritiva + destaque fumantes
    _add_card(s, 6.22, 2.38, 6.56, 3.05, "Estatística Descritiva — Base Tratada (n = 1.337)", accent=TEAL)
    _add_styled_table(
        s,
        6.38,
        2.85,
        6.24,
        2.40,
        headers=["Variável", "Média", "Mediana", "DP", "Mín – Máx"],
        rows=[
            [
                "charges (USD)",
                fmt_usd(desc_q["charges"]["mean"], 0),
                fmt_usd(desc_q["charges"]["median"], 0),
                fmt_usd(desc_q["charges"]["std"], 0),
                f"{fmt_usd(desc_q['charges']['min'], 0)} – {fmt_usd(desc_q['charges']['max'], 0)}",
            ],
            [
                "age (anos)",
                fmt_dec(desc_q["age"]["mean"], 1),
                fmt_dec(desc_q["age"]["median"], 1),
                fmt_dec(desc_q["age"]["std"], 1),
                f"{fmt_int(desc_q['age']['min'])} – {fmt_int(desc_q['age']['max'])}",
            ],
            [
                "bmi (kg/m²)",
                fmt_dec(desc_q["bmi"]["mean"], 2),
                fmt_dec(desc_q["bmi"]["median"], 2),
                fmt_dec(desc_q["bmi"]["std"], 2),
                f"{fmt_dec(desc_q['bmi']['min'], 1)} – {fmt_dec(desc_q['bmi']['max'], 1)}",
            ],
            [
                "children (nº)",
                fmt_dec(desc_q["children"]["mean"], 2),
                fmt_dec(desc_q["children"]["median"], 1),
                fmt_dec(desc_q["children"]["std"], 2),
                f"{fmt_int(desc_q['children']['min'])} – {fmt_int(desc_q['children']['max'])}",
            ],
        ],
        col_widths=[1.35, 1.05, 1.05, 1.05, 1.74],
        font_size=10,
        right_align_cols={1, 2, 3, 4},
    )

    _add_card(
        s,
        6.22,
        5.60,
        6.56,
        1.30,
        "Assimetria e Contraste Categórico (Tabagismo)",
        accent=AMBER,
        bg_color=AMBER_LIGHT,
    )
    _add_textbox(
        s,
        6.38,
        6.04,
        6.24,
        0.78,
        f"charges possui forte assimetria à direita ({fmt_dec(desc_q['charges']['skewness'], 2)}; média > mediana). "
        f"Fumantes (20,5%, n = 274) custam em média {fmt_usd(smoker_cat['mean_yes_usd'], 0)} contra "
        f"{fmt_usd(smoker_cat['mean_no_usd'], 0)} entre não fumantes — razão de {fmt_dec(smoker_cat['ratio_yes_to_no'], 2)}× "
        f"(Welch t = {fmt_dec(smoker_cat['welch_t'], 2)}, p < 0,001).",
        font_size=11,
        color=SLATE,
    )

    _set_notes(
        s,
        "BLOCO 1 — SLIDE 3 (01:35–02:35 | 1 min 00 s)\n"
        "Mostre o rigor na preparação: partimos de 1.338 registros na Base Bruta, encontramos zero valores ausentes "
        "e removemos exatamente 1 registro duplicado idêntico, obtendo 1.337 Beneficiários únicos na Base Tratada. "
        "Enfatize a decisão estatística sobre os 139 valores extremos de `charges` pela regra de Tukey: 97,8% são fumantes "
        "legítimos, não erros de digitação — excluí-los artificialmente mascararia o risco real da carteira e criaria viés. "
        "Por fim, aponte a grande diferença entre média (US$ 13.279) e mediana (US$ 9.386), já sinalizando heterogeneidade de subgrupos.",
    )


def _build_slide_04_eda(prs: Presentation, results: dict[str, Any], figures_dir: Path) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 2  •  Análise Exploratória e Associações",
        "A EDA revela o padrão central: interação estrutural entre IMC e tabagismo",
        slide_num=4,
        accent=TEAL,
    )

    # Figura principal (aspect ~2.31)
    _add_rect(s, 0.55, 1.06, 12.23, 4.38, CARD_BG, line_color=BORDER_GRAY, line_pt=0.8, rounded=True)
    _add_picture_fitted(
        s, figures_dir / "eda_dispersao_custo_tabagismo.png", 0.65, 1.12, 12.03, 4.26
    )

    eda_q = results["correlations"]["eda_questions"]
    top_smoker = eda_q["strongest_associations"]["ranking_by_abs_pearson"][0]
    bmi_by_sm = eda_q["linear_relationships"]["bmi_charges_by_smoker"]
    max_pred_r = eda_q["multicollinearity_indicators"]["max_abs_pearson_between_predictors"]
    eta2_smoker = results["correlations"]["categorical_associations_with_charges"]["smoker"]["eta_squared"]

    insights = [
        (
            "1. Tabagismo lidera a associação",
            f"Pearson r = {fmt_dec(top_smoker['pearson_r'], 3)} (Spearman ρ = {fmt_dec(top_smoker['spearman_rho'], 3)}) "
            f"e η² = {fmt_pct(eta2_smoker * 100, 1)}: explica sozinho mais de 60% da variância bruta.",
            NAVY,
        ),
        (
            "2. Interação nítida IMC × Tabagismo",
            f"Entre não fumantes, r(bmi, charges) = {fmt_dec(bmi_by_sm['no']['pearson_r'], 3)} (quase plano). "
            f"Entre fumantes, salta para r = {fmt_dec(bmi_by_sm['yes']['pearson_r'], 3)} — com degrau em IMC ≥ 30.",
            AMBER,
        ),
        (
            "3. Baixa colinearidade inicial",
            f"Maior |r| entre preditores originais é {fmt_dec(max_pred_r, 3)} (age × bmi). "
            "Faixas paralelas em idade sugerem leve curvatura (age²) e ausência de colinearidade severa.",
            TEAL,
        ),
    ]
    cw, gap = 3.95, 0.19
    for idx, (title, text, acc) in enumerate(insights):
        x = 0.55 + idx * (cw + gap)
        _add_card(s, x, 5.56, cw, 1.42, title, accent=acc)
        _add_textbox(s, x + 0.14, 5.99, cw - 0.28, 0.92, text, font_size=10.5, color=SLATE)

    _set_notes(
        s,
        "BLOCO 1 — SLIDE 4 (02:35–03:45 | 1 min 10 s)\n"
        "Este é o gráfico mais revelador da análise exploratória. À esquerda, veja como o custo sobe de forma quase "
        "paralela com a idade, mas separado em três faixas verticais bem definidas — um sinal claro de que a idade sozinha "
        "não explica o custo. À direita, observe a diferença dramática de inclinação: entre não fumantes (azul), o IMC quase "
        "não altera o custo (r = 0,084); já entre fumantes (laranja), o IMC apresenta correlação de r = 0,806, com um salto "
        "acentuado acima de IMC = 30. É essa evidência exploratória — somada aos resíduos de M2 — que fundamentará o termo "
        "de interação bmi × smoker no Modelo Múltiplo Alternativo (M3). Transição para o Bloco 2.",
    )


def _build_slide_05_methodology(prs: Presentation, results: dict[str, Any]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 3  •  Metodologia de Modelagem",
        "Protocolo anti-Vazamento de Dados e estratégia progressiva M1 → M2 → M3",
        slide_num=5,
        accent=NAVY,
    )

    split = results["split"]

    # Fluxo horizontal anti-vazamento (4 etapas conectadas)
    steps = [
        ("1. Base Tratada", f"n = {fmt_int(split['n_total'])} Beneficiários\nSem estatísticas globais", NAVY),
        ("2. Divisão 80/20", f"train_test_split\nrandom_state = {split['random_state']} | 0 sobreposição", TEAL),
        ("3. Conjunto de Treinamento", f"n = {fmt_int(split['n_train'])} (80%)\nMQO, CV 5-fold, seleção e diagnósticos", NAVY),
        ("4. Conjunto de Teste Selado", f"n = {fmt_int(split['n_test'])} (20%)\nAvaliação única final em USD", AMBER),
    ]
    sw, gap = 2.82, 0.31
    for idx, (st_title, st_body, st_col) in enumerate(steps):
        x = 0.55 + idx * (sw + gap)
        _add_rect(s, x, 1.12, sw, 1.18, CARD_BG, line_color=st_col, line_pt=1.4, rounded=True)
        _add_rect(s, x, 1.12, sw, 0.34, st_col)
        _add_textbox(
            s, x + 0.10, 1.15, sw - 0.20, 0.28, st_title, font_size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER
        )
        _add_textbox(
            s, x + 0.10, 1.52, sw - 0.20, 0.72, st_body, font_size=10.5, color=SLATE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
        )
        if idx < len(steps) - 1:
            _add_textbox(
                s,
                x + sw + 0.02,
                1.48,
                gap - 0.04,
                0.42,
                "➔",
                font_size=18,
                bold=True,
                color=MUTED,
                align=PP_ALIGN.CENTER,
            )

    # 3 cartões de especificação dos modelos
    models_spec = [
        (
            "Modelo Simples (M1)",
            "1 preditor  •  Referência inicial",
            "charges = β₀ + β₁·age + ε",
            [
                ("Propósito", "Avaliar o poder explicativo isolado da idade do Beneficiário."),
                ("Limitação esperada", "Omite tabagismo e IMC, gerando alto erro residual e subajuste."),
                ("Papel na comparação", "Linha de base quantitativa para mensurar ganhos de M2 e M3."),
            ],
            SLATE,
            CARD_BG,
        ),
        (
            "Modelo Múltiplo Padrão (M2)",
            "8 termos (6 variáveis)  •  Aditivo completo",
            "charges = β₀ + β₁·age + β₂·bmi + β₃·children + β₄·smoker + β₅·sex + β₆₋₈·region + ε",
            [
                ("Propósito", "Incorporar todos os preditores com codificação dummy (referência: female, no, northeast)."),
                ("Hipótese estrutural", "Assume efeitos estritamente aditivos e lineares entre preditores."),
                ("Gatilho diagnóstico", "Exibe forte heterocedasticidade e curvatura residual por omitir interação."),
            ],
            NAVY,
            CARD_BG,
        ),
        (
            "Modelo Múltiplo Alternativo (M3)",
            "6 termos  •  Parcimonioso + Não Linear",
            "charges = β₀ + β₁·age + β₂·bmi + β₃·children + β₄·smoker + β₅·(bmi×smoker) + β₆·age² + ε",
            [
                ("Seleção só no treino", "Remove sex e region (p > 0,12) e inclui bmi×smoker + age² via CV 5-fold."),
                ("Escala USD preservada", "Evita viés de retransformação log (Duan) e mantém MAE/RMSE comparáveis."),
                ("Robustez inferencial", "Verificado com 6 diagnósticos + Erro-Padrão Robusto (HC3)."),
            ],
            TEAL,
            TEAL_LIGHT,
        ),
    ]
    mw, mgap = 3.94, 0.205
    for idx, (m_title, m_sub, m_eq, m_bullets, m_acc, m_bg) in enumerate(models_spec):
        x = 0.55 + idx * (mw + mgap)
        _add_card(s, x, 2.50, mw, 3.82, m_title, accent=m_acc, bg_color=m_bg)
        _add_textbox(s, x + 0.16, 2.94, mw - 0.32, 0.24, m_sub, font_size=10, italic=True, color=MUTED)
        _add_rect(s, x + 0.14, 3.22, mw - 0.28, 0.62, WHITE, line_color=BORDER_GRAY, line_pt=0.6, rounded=True)
        _add_textbox(
            s,
            x + 0.20,
            3.26,
            mw - 0.40,
            0.54,
            m_eq,
            font_size=9.5,
            bold=True,
            color=m_acc,
            valign=MSO_ANCHOR.MIDDLE,
        )
        _add_bullets(s, x + 0.14, 3.92, mw - 0.28, 2.30, m_bullets, font_size=10.5, space_after=6, lead_color=m_acc)

    # Faixa inferior: Ferramentas obrigatórias em Python
    _add_rect(s, 0.55, 6.46, 12.23, 0.50, NAVY_SOFT, line_color=BORDER_GRAY, line_pt=0.6, rounded=True)
    _add_textbox(
        s,
        0.72,
        6.54,
        11.90,
        0.34,
        "Ecossistema 100% Python: pandas & numpy (preparação)  •  scipy & statsmodels (MQO, inferência, HC3 e diagnósticos)  •  scikit-learn (split 80/20, CV 5-fold e métricas)  •  matplotlib & seaborn (gráficos).",
        font_size=10.5,
        bold=True,
        color=NAVY,
        valign=MSO_ANCHOR.MIDDLE,
    )

    _set_notes(
        s,
        "BLOCO 2 — SLIDE 5 (03:45–05:00 | 1 min 15 s)\n"
        "Destaque o coração metodológico do estudo: a prevenção rigorosa contra Vazamento de Dados. Separamos os 1.337 "
        "Beneficiários em 80% de Conjunto de Treinamento (1.069) e 20% de Conjunto de Teste (268) logo no início. "
        "Toda a estimação MQO, a bateria de 6 diagnósticos e a validação cruzada 5-fold que definiu o Modelo Múltiplo "
        "Alternativo (M3) ocorreram exclusivamente nos 1.069 registros de treino — o Conjunto de Teste ficou selado até a "
        "avaliação final. Explique também por que mantivemos `charges` na escala original em dólares (USD) em M3 em vez de "
        "usar log(charges): assim, todos os modelos são comparados de forma justa nas mesmas métricas (MAE, MSE, RMSE em USD), "
        "sem distorções de retransformação, enquanto a interação `bmi × smoker` e o termo `age²` atacam diretamente a estrutura "
        "dos dados.",
    )


def _build_slide_06_diag_residuals(prs: Presentation, results: dict[str, Any], figures_dir: Path) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 4  •  Testes Estatísticos e Diagnósticos em Python (1/2)",
        "Resíduos vs. Valores Ajustados: linearidade, homocedasticidade e normalidade",
        slide_num=6,
        accent=AMBER,
    )

    # Figura principal (aspect 2.816)
    _add_rect(s, 0.55, 1.04, 12.23, 3.74, CARD_BG, line_color=BORDER_GRAY, line_pt=0.8, rounded=True)
    _add_picture_fitted(
        s, figures_dir / "diag_residuos_ajustados.png", 0.65, 1.09, 12.03, 3.64
    )

    diag_map = {row["model"]: row for row in results["diagnostics"]["summary_table"]}
    d1, d2, d3 = diag_map["M1"], diag_map["M2"], diag_map["M3"]

    # Dois cards analíticos na base
    _add_card(
        s,
        0.55,
        4.92,
        6.02,
        2.06,
        "Linearidade e Homocedasticidade (Breusch-Pagan)",
        accent=NAVY,
    )
    _add_bullets(
        s,
        0.70,
        5.36,
        5.72,
        1.56,
        [
            (
                "Alerta em M1 (p = " + fmt_pval(d1["breusch_pagan_p"]) + ")",
                "p > 0,05 NÃO comprova pressuposto atendido: o gráfico expõe 3 faixas sistemáticas por omissão de smoker.",
            ),
            (
                f"M2 rejeita H₀ (LM = {fmt_dec(d2['breusch_pagan_lm'], 2)}, p {fmt_pval(d2['breusch_pagan_p'])})",
                "Forte heterocedasticidade e padrão em 'V' nos fumantes — prova visual de interação omitida.",
            ),
            (
                f"M3 estabiliza (LM = {fmt_dec(d3['breusch_pagan_lm'], 2)}, p = {fmt_pval(d3['breusch_pagan_p'])})",
                "Curva LOWESS próxima de zero; resíduo remanescente é assimétrico positivo, verificado via HC3.",
            ),
        ],
        font_size=10.5,
        space_after=4,
    )

    _add_card(
        s,
        6.76,
        4.92,
        6.02,
        2.06,
        "Normalidade dos Resíduos (Shapiro-Wilk + Q-Q Plot)",
        accent=AMBER,
        bg_color=AMBER_LIGHT,
    )
    _add_bullets(
        s,
        6.91,
        5.36,
        5.72,
        1.56,
        [
            (
                "Rejeição formal em M1, M2 e M3",
                f"M1: W = {fmt_dec(d1['shapiro_w'], 3)}; M2: W = {fmt_dec(d2['shapiro_w'], 3)}; "
                f"M3: W = {fmt_dec(d3['shapiro_w'], 3)} (todos p < 0,001).",
            ),
            (
                "Causa substantiva",
                "Cauda direita pesada de eventos médicos raros e caros (não fumantes com custos > US$ 15k), não erro de modelo.",
            ),
            (
                "Impacto inferencial",
                "A normalidade diz respeito aos erros; com n = 1.069, o Teorema Limite Central garante inferência assintótica válida, checada por HC3.",
            ),
        ],
        font_size=10.5,
        space_after=4,
        lead_color=AMBER,
    )

    n_train = results["split"]["n_train"]
    _set_notes(
        s,
        "BLOCO 2 — SLIDE 6 (05:00–06:15 | 1 min 15 s)\n"
        "Aqui está um ponto crucial da nossa rubrica: nunca interpretar p-valores isoladamente dos gráficos! "
        f"Veja o painel da esquerda (M1): Breusch-Pagan dá p = {fmt_dec(d1['breusch_pagan_p'], 4)} (> 0,05), mas basta olhar o gráfico de resíduos "
        "para ver três bandas horizontais gigantescas — um valor-p > 0,05 não comprova homocedasticidade nem especificação correta! "
        f"No painel central (M2), a omissão da interação bmi × smoker explode a estatística de Breusch-Pagan para LM = {fmt_dec(d2['breusch_pagan_lm'], 2)} "
        "(p < 0,001) e cria dois blocos opostos entre fumantes. No painel direito (M3), ao incluir bmi × smoker e age², "
        f"a curva LOWESS achata perto de zero e Breusch-Pagan cai para LM = {fmt_dec(d3['breusch_pagan_lm'], 2)} (p = {fmt_dec(d3['breusch_pagan_p'], 4)}). Quanto à normalidade, "
        "Shapiro-Wilk rejeita H₀ nos três modelos (p < 0,001) devido à cauda direita assimétrica típica de eventos médicos raros de alto custo; "
        f"com n = {fmt_int(n_train)} no treino, o Teorema Limite Central sustenta a validade assintótica dos testes t e F, que ainda "
        "verificamos via Erro-Padrão Robusto (HC3).",
    )


def _build_slide_07_diag_advanced(prs: Presentation, results: dict[str, Any], figures_dir: Path) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 4  •  Testes Estatísticos e Diagnósticos em Python (2/2)",
        "Multicolinearidade (VIF bruto vs. centrado), Cook, Durbin-Watson e HC3",
        slide_num=7,
        accent=AMBER,
    )

    # Figura superior: Distância de Cook (aspect 2.816)
    _add_rect(s, 0.55, 1.04, 12.23, 3.22, CARD_BG, line_color=BORDER_GRAY, line_pt=0.8, rounded=True)
    _add_picture_fitted(
        s, figures_dir / "diag_distancia_cook.png", 0.65, 1.09, 12.03, 3.12
    )

    diag_rows = results["diagnostics"]["summary_table"]
    table_rows = []
    for row in diag_rows:
        vif_str = "N/A"
        if row["max_vif"] is not None:
            if row["max_vif_centered"] is not None:
                vif_str = f"{fmt_dec(row['max_vif'], 2)} → {fmt_dec(row['max_vif_centered'], 2)}"
            else:
                vif_str = fmt_dec(row["max_vif"], 2)
        table_rows.append(
            [
                row["model"],
                f"W={fmt_dec(row['shapiro_w'], 3)} ({fmt_pval(row['shapiro_p'])})",
                f"LM={fmt_dec(row['breusch_pagan_lm'], 2)} ({fmt_pval(row['breusch_pagan_p'])})",
                vif_str,
                fmt_dec(row["durbin_watson"], 3),
                f"{fmt_dec(row['cooks_d_max'], 4)} (0 > 1)",
                fmt_pct(row["hc3_concordance_rate"] * 100, 0),
            ]
        )

    # Tabela diagnóstica compacta à esquerda
    _add_card(s, 0.55, 4.40, 7.65, 2.58, "Síntese dos 6 Diagnósticos + Robustez HC3 (Treino, n = 1.069)", accent=NAVY)
    _add_styled_table(
        s,
        0.69,
        4.84,
        7.37,
        1.98,
        headers=["Mod.", "Shapiro-Wilk", "Breusch-Pagan", "VIF (Bruto→Centr.)", "DW", "Cook Máx.", "HC3"],
        rows=table_rows,
        col_widths=[0.55, 1.48, 1.52, 1.32, 0.66, 1.24, 0.60],
        font_size=9,
        highlight_row_idx=2,
        right_align_cols={4, 6},
    )

    # Insights metodológicos à direita
    d3 = next(r for r in diag_rows if r["model"] == "M3")
    _add_card(s, 8.38, 4.40, 4.40, 2.58, "Raciocínio Diagnóstico Crítico", accent=TEAL, bg_color=TEAL_LIGHT)
    _add_bullets(
        s,
        8.52,
        4.84,
        4.12,
        2.06,
        [
            (
                "VIF Bruto vs. Centrado",
                f"Em M3, VIF bruto ({fmt_dec(d3['max_vif'], 2)}) é puramente estrutural (age/age² e bmi×smoker); centrado cai para {fmt_dec(d3['max_vif_centered'], 2)} (< 5).",
            ),
            (
                "Cook & Independência",
                f"DW = {fmt_dec(d3['durbin_watson'], 3)} (corte transversal); Cook máx. = {fmt_dec(d3['cooks_d_max'], 4)} ≪ 1,0 (nenhum ponto distorce o ajuste).",
            ),
            (
                "Robustez HC3",
                "100% de concordância nas decisões (α = 5%) entre MQO clássico e HC3 nos 3 modelos.",
            ),
        ],
        font_size=10,
        space_after=5,
        lead_color=TEAL,
    )

    _set_notes(
        s,
        "BLOCO 2 — SLIDE 7 (06:15–07:30 | 1 min 15 s)\n"
        "Três lições estatísticas avançadas neste slide. Primeiro, multicolinearidade: em M3, o VIF bruto chega a 47,77 "
        "em `age`/`age²` e 25,82 em `bmi × smoker`, mas isso é colinearidade puramente estrutural/algébrica causada por não "
        "centrar preditores antes de multiplicar. Ao centrar `age` e `bmi` na média do Conjunto de Treinamento, todos os VIFs "
        "despencam para no máximo 1,28 — comprovando ausência de multicolinearidade substantiva! Segundo, Distância de Cook: "
        "embora cerca de 6,5% das observações superem o limiar exploratório conservador 4/n = 0,00374, o valor máximo em M3 é "
        "apenas 0,1075 — quase dez vezes menor que o limiar crítico 1,0 — mostrando que nenhum Beneficiário isolado domina os "
        "coeficientes. Terceiro, Durbin-Watson ≈ 2,009 (delineamento transversal) e 100% de concordância entre inferência "
        "clássica e Erro-Padrão Robusto (HC3) em todos os três modelos. Transição para o Bloco 3.",
    )


def _build_slide_08_results_m1_m2(prs: Presentation, results: dict[str, Any], figures_dir: Path) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 5  •  Resultados dos Três Modelos (M1 e M2)",
        "De M1 (subajuste severo) a M2 (salto explicativo, mas preditores irrelevantes)",
        slide_num=8,
        accent=NAVY,
    )

    m1 = results["models"]["M1"]
    m2 = results["models"]["M2"]
    c1_int = m1["coefficients"]["const"]
    c1_age = m1["coefficients"]["age"]

    # Esquerda: figura M1 + resumo estatístico M1
    _add_rect(s, 0.55, 1.06, 6.08, 3.88, CARD_BG, line_color=BORDER_GRAY, line_pt=0.8, rounded=True)
    _add_picture_fitted(s, figures_dir / "model_m1_reta_ajustada.png", 0.63, 1.12, 5.92, 3.76)

    _add_card(s, 0.55, 5.06, 6.08, 1.92, "Modelo Simples (M1): Significativo, mas Insuficiente", accent=SLATE)
    _add_bullets(
        s,
        0.70,
        5.48,
        5.78,
        1.44,
        [
            (
                "Equação estimada",
                f"ŷ = {fmt_dec(c1_int['estimate'], 2)} + {fmt_dec(c1_age['estimate'], 2)}·age "
                f"(IC 95% de age: [{fmt_dec(c1_age['classic']['ci_lower'], 2)}; {fmt_dec(c1_age['classic']['ci_upper'], 2)}], p < 0,001).",
            ),
            (
                "Interpretação",
                f"Cada ano adicional associa-se a +{fmt_usd(c1_age['estimate'], 2)}/ano em média.",
            ),
            (
                "Diagnóstico do ajuste",
                f"R² treino = {fmt_dec(m1['train_metrics']['r2'], 4)}, RMSE = {fmt_usd(m1['train_metrics']['rmse'], 0)}: "
                "alta significância estatística (F = 97,75) convive com péssima capacidade preditiva.",
            ),
        ],
        font_size=10,
        space_after=3,
    )

    # Direita: Tabela de coeficientes M2 + justificativa para poda
    _add_card(
        s,
        6.83,
        1.06,
        5.95,
        4.32,
        f"Modelo Múltiplo Padrão (M2) — R² treino = {fmt_dec(m2['train_metrics']['r2'], 4)} | F = {fmt_dec(m2['global_f_test']['estatistica'], 1)}",
        accent=NAVY,
    )
    m2_order = [
        ("const", "Intercepto"),
        ("smoker_yes", "smoker (sim)"),
        ("children", "children"),
        ("bmi", "bmi (kg/m²)"),
        ("age", "age (anos)"),
        ("sex_male", "sex (masc.)"),
        ("region_northwest", "region (NW)"),
        ("region_southeast", "region (SE)"),
        ("region_southwest", "region (SW)"),
    ]
    m2_rows = []
    for key, label in m2_order:
        c = m2["coefficients"][key]
        sig_label = "Sim" if c["classic"]["significant_at_05"] else "Não"
        m2_rows.append(
            [
                label,
                fmt_usd(c["estimate"], 0, signed=True),
                f"[{fmt_dec(c['classic']['ci_lower'], 0)}; {fmt_dec(c['classic']['ci_upper'], 0)}]",
                fmt_pval(c["classic"]["p_value"]),
                fmt_pval(c["hc3"]["p_value"]),
                sig_label,
            ]
        )
    _add_styled_table(
        s,
        6.97,
        1.52,
        5.67,
        3.72,
        headers=["Termo", "Coef. (USD)", "IC 95% Clássico", "p Cláss.", "p HC3", "Sig."],
        rows=m2_rows,
        col_widths=[1.22, 1.05, 1.56, 0.68, 0.68, 0.48],
        font_size=9,
        highlight_row_idx=1,
        right_align_cols={1, 2, 3, 4},
    )

    _add_card(
        s,
        6.83,
        5.50,
        5.95,
        1.48,
        "O que M2 ensina para construirmos M3?",
        accent=AMBER,
        bg_color=AMBER_LIGHT,
    )
    c2_sm = m2["coefficients"]["smoker_yes"]["estimate"]
    c2_age = m2["coefficients"]["age"]["estimate"]
    c2_bmi = m2["coefficients"]["bmi"]["estimate"]
    c2_ch = m2["coefficients"]["children"]["estimate"]
    c2_sex_p = m2["coefficients"]["sex_male"]["classic"]["p_value"]
    c2_reg_min_p = min(
        m2["coefficients"][k]["classic"]["p_value"]
        for k in ("region_northwest", "region_southeast", "region_southwest")
    )
    _add_textbox(
        s,
        6.99,
        5.92,
        5.64,
        0.98,
        f"Tabagismo ({fmt_usd(c2_sm, 0, signed=True)}), idade ({fmt_usd(c2_age, 0, signed=True)}/ano), "
        f"IMC ({fmt_usd(c2_bmi, 0, signed=True)}/unidade) e dependentes ({fmt_usd(c2_ch, 0, signed=True)}) "
        f"são fortemente significativos (clássico e HC3). Já sex_male (p = {fmt_dec(c2_sex_p, 3)}) e todas as "
        f"dummies de region (p ≥ {fmt_dec(c2_reg_min_p, 3)}) não são significativas — motivando a poda em M3.",
        font_size=10.5,
        color=SLATE,
    )

    _set_notes(
        s,
        "BLOCO 3 — SLIDE 8 (07:30–08:30 | 1 min 00 s)\n"
        "Comece pelo Modelo Simples (M1): embora a idade seja altamente significativa (p < 0,001, +US$ 242 por ano), "
        "a reta passa no meio do nada entre as faixas de não fumantes e fumantes, explicando apenas 8,4% da variância no treino "
        "(RMSE de US$ 11.199). Isso ilustra um conceito central da estatística aplicada: significância estatística não equivale "
        "a boa capacidade preditiva! Ao avançarmos para o Modelo Múltiplo Padrão (M2), o R² de treino salta para 0,7299, "
        "com tabagismo liderando (+US$ 23.078 ceteris paribus). Porém, sexo (p = 0,787) e região (p ≥ 0,125) não trazem "
        "evidência estatística — tanto no MQO clássico quanto sob HC3 — abrindo espaço para a especificação mais parcimoniosa "
        "e estrutural de M3.",
    )


def _build_slide_09_results_m3(prs: Presentation, results: dict[str, Any]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 5  •  Resultados do Modelo Múltiplo Alternativo (M3)",
        "Interação bmi × smoker e curvatura age² elevam a precisão e o realismo",
        slide_num=9,
        accent=TEAL,
    )

    m3 = results["models"]["M3"]
    c = m3["coefficients"]

    # Banner da equação estimada
    _add_rect(s, 0.55, 1.06, 12.23, 0.72, NAVY, rounded=True)
    eq_text = (
        f"ŷ = {fmt_dec(c['const']['estimate'], 2)}  "
        f"- {fmt_dec(abs(c['age']['estimate']), 2)}·age  "
        f"- {fmt_dec(abs(c['bmi']['estimate']), 2)}·bmi  "
        f"+ {fmt_dec(c['children']['estimate'], 2)}·children  "
        f"- {fmt_dec(abs(c['smoker_yes']['estimate']), 2)}·smoker  "
        f"+ {fmt_dec(c['bmi_smoker']['estimate'], 2)}·(bmi×smoker)  "
        f"+ {fmt_dec(c['age_sq']['estimate'], 2)}·age²"
    )
    _add_textbox(
        s, 0.72, 1.12, 11.90, 0.34, eq_text, font_size=12.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER
    )
    _add_textbox(
        s,
        0.72,
        1.45,
        11.90,
        0.26,
        f"Treino (n = 1.069): R² = {fmt_dec(m3['train_metrics']['r2'], 4)}  |  R² aj. = {fmt_dec(m3['train_metrics']['r2_adj'], 4)}  |  "
        f"F(6, 1062) = {fmt_dec(m3['global_f_test']['estatistica'], 2)} (p < 0,001)  |  AIC = {fmt_dec(m3['train_metrics']['aic'], 1)}",
        font_size=10,
        color=RGBColor(0x99, 0xF6, 0xE4),
        align=PP_ALIGN.CENTER,
    )

    # Tabela de coeficientes M3 à esquerda
    _add_card(s, 0.55, 1.94, 6.95, 5.02, "Coeficientes Estimados, IC 95% e Robustez HC3 (M3)", accent=NAVY)
    m3_order = [
        ("const", "Intercepto"),
        ("age", "age (hierarquia)"),
        ("bmi", "bmi (não fumante)"),
        ("children", "children"),
        ("smoker_yes", "smoker (em bmi=0)"),
        ("bmi_smoker", "bmi × smoker"),
        ("age_sq", "age² (curvatura)"),
    ]
    m3_rows = []
    for key, label in m3_order:
        cd = c[key]
        sig_str = "Sim" if cd["classic"]["significant_at_05"] else "Hier.*"
        m3_rows.append(
            [
                label,
                fmt_usd(cd["estimate"], 2, signed=True),
                f"[{fmt_dec(cd['classic']['ci_lower'], 1)}; {fmt_dec(cd['classic']['ci_upper'], 1)}]",
                fmt_pval(cd["classic"]["p_value"]),
                fmt_pval(cd["hc3"]["p_value"]),
                sig_str,
            ]
        )
    _add_styled_table(
        s,
        0.69,
        2.42,
        6.67,
        3.62,
        headers=["Termo", "Coef. (USD)", "IC 95% Clássico", "p Cláss.", "p HC3", "Sig."],
        rows=m3_rows,
        col_widths=[1.48, 1.24, 1.78, 0.78, 0.78, 0.61],
        font_size=9.5,
        highlight_row_idx=5,
        right_align_cols={1, 2, 3, 4},
    )
    _add_textbox(
        s,
        0.70,
        6.14,
        6.65,
        0.72,
        "*Princípio da hierarquia marginal: age e bmi são mantidos mesmo com p > 0,05 individual, "
        "pois compõem termos de ordem superior altamente significativos (age² e bmi × smoker). "
        "Seus efeitos marginais devem ser avaliados em conjunto dentro do suporte amostral.",
        font_size=9.5,
        italic=True,
        color=MUTED,
    )

    # Interpretação substantiva em USD à direita
    bmi_s = c["bmi_smoker"]["estimate"]
    bmi_m = c["bmi"]["estimate"]
    sm_m = c["smoker_yes"]["estimate"]
    age_m = c["age"]["estimate"]
    age2_m = c["age_sq"]["estimate"]
    prem_bmi30 = sm_m + bmi_s * 30.0
    prem_bmi35 = sm_m + bmi_s * 35.0
    marg_age30 = age_m + 2.0 * age2_m * 30.0
    marg_age50 = age_m + 2.0 * age2_m * 50.0

    _add_card(s, 7.70, 1.94, 5.08, 5.02, "Interpretação Prática em Dólares (USD)", accent=TEAL, bg_color=TEAL_LIGHT)
    _add_bullets(
        s,
        7.85,
        2.44,
        4.78,
        4.38,
        [
            (
                "Efeito condicional do IMC",
                f"Entre não fumantes, +1 kg/m² varia {fmt_usd(bmi_m, 2, signed=True)} (nulo). "
                f"Entre fumantes, soma {fmt_usd(bmi_m + bmi_s, 2, signed=True)} por ponto de IMC!",
            ),
            (
                "Prêmio de tabagismo depende do IMC",
                f"O coeficiente isolado ({fmt_usd(sm_m, 0)}) avalia IMC = 0 (fora da amostra). "
                f"Em IMC = 30, fumar custa {fmt_usd(prem_bmi30, 0, signed=True)}/ano; em IMC = 35, salta para {fmt_usd(prem_bmi35, 0, signed=True)}/ano.",
            ),
            (
                "Aceleração com a idade (age²)",
                f"Custo marginal anual sobe de ~{fmt_usd(marg_age30, 0)}/ano aos 30 anos para ~{fmt_usd(marg_age50, 0)}/ano aos 50 anos (p < 0,001).",
            ),
            (
                "Dependentes (children)",
                f"Cada dependente adicional associa-se a {fmt_usd(c['children']['estimate'], 2, signed=True)}/ano "
                f"(IC 95%: [{fmt_dec(c['children']['classic']['ci_lower'], 0)}; {fmt_dec(c['children']['classic']['ci_upper'], 0)}]).",
            ),
        ],
        font_size=11,
        space_after=10,
        lead_color=TEAL,
    )

    _set_notes(
        s,
        "BLOCO 3 — SLIDE 9 (08:30–09:35 | 1 min 05 s)\n"
        "Aqui está um ponto onde muitos estudantes tropeçam, e que demonstra domínio estatístico real: por que o coeficiente "
        "isolado de `smoker_yes` em M3 é negativo (-US$ 21.160)? Porque, na presença da interação `bmi × smoker`, ele representa "
        "a diferença avaliada em IMC = 0, que não existe biologicamente! Quando avaliamos dentro do suporte real dos dados, "
        "um fumante com IMC = 30 tem acréscimo esperado de +US$ 22.509/ano, e com IMC = 35 esse acréscimo dispara para "
        "+US$ 29.787/ano — cada ponto adicional de IMC custa ~US$ 1.452 extras para fumantes, contra efeito praticamente nulo "
        "entre não fumantes. Da mesma forma, `age²` (+4,31, p < 0,001) revela aceleração do custo com o envelhecimento: cerca "
        "de US$ 176/ano aos 30 anos passando para US$ 349/ano aos 50 anos. E `age` e `bmi` permanecem no modelo pelo princípio "
        "da hierarquia marginal.",
    )


def _build_slide_10_metrics_table(prs: Presentation, results: dict[str, Any]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 6  •  Comparação das Métricas (Tabela Completa)",
        "Avaliação consistente em USD: Treino, CV 5-fold e Conjunto de Teste selado",
        slide_num=10,
        accent=TEAL,
    )

    comp = results["test_evaluation"]["comparison_table"]
    rows_comp = []
    for row in comp:
        rows_comp.append(
            [
                row["name"].replace("Modelo ", ""),
                str(row["n_predictors"]),
                fmt_dec(row["train_r2"], 4),
                fmt_dec(row["train_r2_adj"], 4),
                fmt_usd(row["cv_rmse_mean"], 0),
                fmt_dec(row["test_r2"], 4),
                fmt_dec(row["test_r2_adj"], 4),
                fmt_usd(row["test_mae"], 0),
                f"{fmt_dec(row['test_mse'] / 1e6, 2)}M",
                fmt_usd(row["test_rmse"], 2),
            ]
        )

    _add_card(
        s,
        0.55,
        1.06,
        12.23,
        2.58,
        "Tabela Comparativa Oficial — Treinamento (n = 1.069), CV 5-fold e Conjunto de Teste (n = 268)",
        accent=NAVY,
    )
    _add_styled_table(
        s,
        0.69,
        1.52,
        11.95,
        1.96,
        headers=[
            "Modelo",
            "k",
            "R² Tr.",
            "R² aj. Tr.",
            "RMSE CV",
            "R² Teste",
            "R² aj. Teste",
            "MAE Teste",
            "MSE Teste",
            "RMSE Teste",
        ],
        rows=rows_comp,
        col_widths=[2.15, 0.45, 0.88, 0.96, 1.15, 0.95, 1.08, 1.15, 1.18, 2.00],
        font_size=10,
        highlight_row_idx=2,
        right_align_cols={1, 2, 3, 4, 5, 6, 7, 8, 9},
    )

    # Parte inferior esquerda: Evolução da seleção via CV 5-fold no treino
    cands = results["models"]["m3_selection_cv"]["candidates"]
    cand_labels = {
        "M2_full": "M2 Completo (6 var.)",
        "M2_pruned": "M2 Parcimonioso (-sex, -region)",
        "M2_pruned_interaction": "+ Interação bmi × smoker",
        "M3_alternativo": "M3 Alternativo (+ age²)",
    }
    cand_rows = []
    for cand in cands:
        cand_rows.append(
            [
                cand_labels.get(cand["id"], cand["id"]),
                str(cand["n_predictors"]),
                fmt_dec(cand["aic"], 1),
                fmt_dec(cand["bic"], 1),
                fmt_dec(cand["cv_r2_mean"], 4),
                f"{fmt_usd(cand['cv_rmse_mean'], 0)} ± {fmt_dec(cand['cv_rmse_std'], 0)}",
            ]
        )
    _add_card(
        s,
        0.55,
        3.82,
        7.55,
        3.12,
        "Seleção de M3 Guiada Exclusivamente por CV 5-fold no Treino",
        accent=TEAL,
    )
    _add_styled_table(
        s,
        0.69,
        4.28,
        7.27,
        2.50,
        headers=["Especificação Candidata", "k", "AIC", "BIC", "R² CV", "RMSE CV (± DP)"],
        rows=cand_rows,
        col_widths=[2.50, 0.42, 0.90, 0.90, 0.85, 1.70],
        font_size=9.5,
        highlight_row_idx=3,
        right_align_cols={1, 2, 3, 4, 5},
    )

    # Parte inferior direita: Verificação de sobreajuste
    m2_row = comp[1]
    m3_row = comp[2]
    by_cid = {c["id"]: c for c in cands}
    delta_aic = by_cid["M2_full"]["aic"] - by_cid["M3_alternativo"]["aic"]
    delta_bic = by_cid["M2_full"]["bic"] - by_cid["M3_alternativo"]["bic"]
    inter_rmse_drop = by_cid["M2_pruned"]["cv_rmse_mean"] - by_cid["M2_pruned_interaction"]["cv_rmse_mean"]
    cv_std_m2 = by_cid["M2_full"]["cv_rmse_std"]
    cv_std_m3 = by_cid["M3_alternativo"]["cv_rmse_std"]
    _add_card(
        s,
        8.30,
        3.82,
        4.48,
        3.12,
        "Análise de Sobreajuste e Complexidade",
        accent=AMBER,
        bg_color=AMBER_LIGHT,
    )
    _add_bullets(
        s,
        8.45,
        4.28,
        4.18,
        2.52,
        [
            (
                "Zero sobreajuste",
                f"Em M3, RMSE de teste ({fmt_usd(m3_row['test_rmse'], 0)}) é até inferior ao de treino "
                f"({fmt_usd(m3_row['train_rmse'], 0)}) e de CV ({fmt_usd(m3_row['cv_rmse_mean'], 0)}).",
            ),
            (
                "Mais preciso com menos termos",
                f"M3 usa {m3_row['n_predictors']} termos (contra {m2_row['n_predictors']} em M2), "
                f"reduzindo AIC em {fmt_dec(delta_aic, 0)} pontos e BIC em {fmt_dec(delta_bic, 0)} pontos.",
            ),
            (
                "Salto real no erro médio",
                f"MAE no teste cai de {fmt_usd(comp[0]['test_mae'], 0)} (M1) e {fmt_usd(m2_row['test_mae'], 0)} (M2) "
                f"para {fmt_usd(m3_row['test_mae'], 0)} (M3).",
            ),
        ],
        font_size=10.5,
        space_after=6,
        lead_color=AMBER,
    )

    _set_notes(
        s,
        "BLOCO 3 — SLIDE 10 (09:35–10:30 | 55 s)\n"
        "Apresente a comparação justa em escala USD. Veja a tabela de seleção no treino (embaixo à esquerda): remover "
        f"`sex` e `region` já reduz AIC, BIC e RMSE em CV; adicionar `bmi × smoker` derruba o RMSE de CV em {fmt_usd(inter_rmse_drop, 0)}; "
        f"e incluir `age²` melhora novamente R² de CV, AIC, BIC e reduz a variabilidade entre folds (DP cai de {fmt_usd(cv_std_m2, 0)} para "
        f"{fmt_usd(cv_std_m3, 0)}). Só depois de fechar essa escolha olhamos para o Conjunto de Teste selado (tabela superior): M3 vence em "
        f"todas as cinco métricas (R², R² ajustado, MAE, MSE e RMSE) usando menos parâmetros que M2 ({m3_row['n_predictors']} vs. {m2_row['n_predictors']}) e sem nenhum "
        f"indício de sobreajuste — seu desempenho no teste (R² = {fmt_dec(m3_row['test_r2'], 4)}; RMSE = {fmt_usd(m3_row['test_rmse'], 2)}) acompanha e até supera ligeiramente "
        "o treino e a CV.",
    )


def _build_slide_11_eval_visual(prs: Presentation, results: dict[str, Any], figures_dir: Path) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 6  •  Comparação Visual no Conjunto de Teste",
        "Observado vs. Previsto e generalização consistente entre Treino, CV e Teste",
        slide_num=11,
        accent=TEAL,
    )

    # Figura principal grande à esquerda (aspect 1.591)
    _add_rect(s, 0.55, 1.06, 9.24, 5.90, CARD_BG, line_color=BORDER_GRAY, line_pt=0.8, rounded=True)
    _add_picture_fitted(
        s, figures_dir / "eval_comparacao_modelos.png", 0.63, 1.12, 9.08, 5.78
    )

    # Coluna direita com 3 cartões KPI de impacto
    te = results["test_evaluation"]
    m3_t = te["models"]["M3"]
    m2_t = te["models"]["M2"]

    _add_kpi_card(
        s,
        9.96,
        1.06,
        2.82,
        1.78,
        f"-{fmt_pct(te['rmse_reduction_m3_vs_m1_pct'], 1)}",
        "Redução de RMSE vs. M1",
        f"De {fmt_usd(te['models']['M1']['rmse'], 0)} para {fmt_usd(m3_t['rmse'], 0)} no Conjunto de Teste",
        accent=NAVY,
    )
    _add_kpi_card(
        s,
        9.96,
        3.06,
        2.82,
        1.78,
        f"-{fmt_pct(te['rmse_reduction_m3_vs_m2_pct'], 1)}",
        "Redução de RMSE vs. M2",
        f"Economia de {fmt_usd(m2_t['rmse'] - m3_t['rmse'], 0)} no erro quadrático médio (com 6 vs. 8 termos)",
        accent=TEAL,
        bg_color=TEAL_LIGHT,
    )
    _add_kpi_card(
        s,
        9.96,
        5.06,
        2.82,
        1.90,
        f"R² = {fmt_dec(m3_t['r2'], 4)}",
        "Estabilidade fora da amostra",
        f"R² aj. = {fmt_dec(m3_t['r2_adj'], 4)} | Treino ({fmt_dec(results['models']['M3']['train_metrics']['r2'], 3)}) vs. CV ({fmt_dec(results['models']['M3']['cv_5fold']['r2_mean'], 3)})",
        accent=AMBER,
        bg_color=AMBER_LIGHT,
    )

    _set_notes(
        s,
        "BLOCO 3 — SLIDE 11 (10:30–11:15 | 45 s)\n"
        "Olhe os painéis superiores de Valor Observado vs. Previsto no Conjunto de Teste (n = 268): em M1, a previsão fica "
        "achatada abaixo de US$ 20 mil enquanto os custos reais chegam a US$ 60 mil. Em M2, os fumantes (pontos laranja) "
        "se partem em duas nuvens paralelas bem afastadas da diagonal ideal y = ŷ — reflexo exato da ausência de interação com IMC. "
        "Em M3, os fumantes alinham-se de forma impressionante ao longo da diagonal ideal! Nos gráficos de barras inferiores, "
        "as barras de Treino, CV 5-fold e Teste caminham juntas em todos os modelos, confirmando redução de 22,0% no RMSE frente "
        "a M2 e 64,0% frente a M1 sem qualquer sinal de sobreajuste. Transição para o Bloco 4.",
    )


def _build_slide_12_discussion(prs: Presentation, results: dict[str, Any]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 7  •  Discussão Crítica e Modelo Recomendado",
        "Por que recomendamos o Modelo Múltiplo Alternativo (M3)?",
        slide_num=12,
        accent=NAVY,
    )

    te = results["test_evaluation"]
    m1_t = te["models"]["M1"]
    m3_t = te["models"]["M3"]
    d3 = next(r for r in results["diagnostics"]["summary_table"] if r["model"] == "M3")
    c3_bmi_sm = results["models"]["M3"]["coefficients"]["bmi_smoker"]["estimate"]

    # Banner de recomendação
    _add_rect(s, 0.55, 1.06, 12.23, 0.80, TEAL_LIGHT, line_color=TEAL, line_pt=1.4, rounded=True)
    _add_textbox(
        s,
        0.75,
        1.14,
        11.83,
        0.64,
        f"MODELO RECOMENDADO: Modelo Múltiplo Alternativo (M3) — Melhor equilíbrio entre desempenho preditivo "
        f"(R² teste = {fmt_dec(m3_t['r2'], 4)}; RMSE = {fmt_usd(m3_t['rmse'], 2)}), parcimônia "
        f"({m3_t['n_predictors']} termos vs. {te['models']['M2']['n_predictors']} em M2), estabilidade diagnóstica "
        f"(Breusch-Pagan p = {fmt_pval(d3['breusch_pagan_p'])}; VIF centrado = {fmt_dec(d3['max_vif_centered'], 2)}) "
        f"e interpretabilidade direta em USD.",
        font_size=12,
        bold=True,
        color=NAVY,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # 3 colunas: Distinção conceitual exigida pela Seção 8
    cols = [
        (
            "Significância Estatística",
            NAVY,
            [
                ("O que mede", "Evidência contra H₀ (coeficiente igual a zero), sensível ao tamanho amostral."),
                (
                    "Lição de M1",
                    f"age tem p < 0,001, mas explica apenas {fmt_pct(m1_t['r2'] * 100, 1)} do Conjunto de Teste.",
                ),
                ("Lição de M2", "sex e region falham em α = 5% (clássico e HC3), sem suporte estatístico."),
            ],
        ),
        (
            "Relevância Prática",
            TEAL,
            [
                ("O que mede", "Magnitude econômica real do efeito em dólares (USD) para decisão atuarial."),
                (
                    "Foco em M3",
                    f"bmi×smoker ({fmt_usd(c3_bmi_sm, 0, signed=True)}/kg·m² em fumantes) redefine faixas de risco em IMC ≥ 30.",
                ),
                ("Efeitos coerentes", "Sinais e magnitudes refletem risco clínico esperado de tabagismo, IMC e idade."),
            ],
        ),
        (
            "Desempenho Preditivo",
            AMBER,
            [
                ("O que mede", "Erro médio fora da amostra (MAE, MSE, RMSE) no Conjunto de Teste selado."),
                ("Critério composto", "Escolha nunca se baseia apenas em R² de treino; combina CV, AIC/BIC, teste e diagnósticos."),
                (
                    "Trade-off ótimo",
                    f"M3 reduz RMSE em {fmt_pct(te['rmse_reduction_m3_vs_m2_pct'], 1)} sobre M2 com menor complexidade e zero sobreajuste.",
                ),
            ],
        ),
    ]
    cw, gap = 3.94, 0.205
    for idx, (ctitle, cacc, citems) in enumerate(cols):
        x = 0.55 + idx * (cw + gap)
        _add_card(s, x, 2.04, cw, 3.38, ctitle, accent=cacc)
        _add_bullets(s, x + 0.14, 2.52, cw - 0.28, 2.78, citems, font_size=11, space_after=8, lead_color=cacc)

    # Alerta metodológico inferior: Associação ≠ Causalidade
    _add_rect(s, 0.55, 5.60, 12.23, 1.32, AMBER_LIGHT, line_color=AMBER, line_pt=1.2, rounded=True)
    _add_textbox(
        s,
        0.75,
        5.70,
        11.83,
        0.30,
        "PRINCÍPIO DE CAUTELA INFERENCIAL: ASSOCIAÇÃO ESTATÍSTICA ≠ CAUSALIDADE",
        font_size=11,
        bold=True,
        color=AMBER,
    )
    _add_textbox(
        s,
        0.75,
        6.02,
        11.83,
        0.82,
        f"Mesmo com R² = {fmt_dec(m3_t['r2'], 4)} e p < 0,001, trata-se de um estudo observacional de corte transversal. "
        "Os coeficientes quantificam associações condicionais na carteira — não demonstram isoladamente relações de causa e efeito, "
        "pois fatores não observados (comorbidades, histórico clínico, renda, tipo de cobertura) podem atuar como confundidores.",
        font_size=11,
        color=SLATE,
    )

    _set_notes(
        s,
        "BLOCO 4 — SLIDE 12 (11:15–12:55 | 1 min 40 s)\n"
        "Esta é a síntese crítica exigida pela Seção 8 do projeto. Explique por que recomendamos o Modelo Múltiplo "
        "Alternativo (M3) com base em evidências convergentes — jamais apenas pelo R² de treino: ele reduz o erro RMSE no "
        "teste em 22% frente a M2 com menos preditores, elimina o padrão heterocedástico de M2 e preserva interpretação "
        "direta em dólares. Enfatize a distinção entre os três pilares conceituais: (1) significância estatística (como M1 "
        "tem p < 0,001, mas erra US$ 12.895 em média), (2) relevância prática (o salto atuarial de quase US$ 30 mil para "
        "fumantes com IMC 35) e (3) desempenho preditivo fora da amostra. Encerre o slide frisando o limite epistemológico "
        "central: associação estatística e alto R² não provam causalidade em dados observacionais transversais.",
    )


def _build_slide_13_conclusions(prs: Presentation, results: dict[str, Any]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _add_header_and_footer(
        s,
        "Tópico 8  •  Conclusões, Limitações e Trabalhos Futuros",
        "Síntese dos achados científicos, fronteiras do estudo e próximos passos",
        slide_num=13,
        accent=TEAL,
    )

    te = results["test_evaluation"]
    m3_t = te["models"]["M3"]
    d3 = next(r for r in results["diagnostics"]["summary_table"] if r["model"] == "M3")
    unexplained_pct = (1.0 - m3_t["r2"]) * 100.0

    # Esquerda: Conclusões
    _add_card(s, 0.55, 1.08, 6.00, 5.86, "Principais Conclusões da Pesquisa", accent=TEAL)
    _add_bullets(
        s,
        0.72,
        1.58,
        5.66,
        5.22,
        [
            (
                "Resposta ao problema",
                "Tabagismo, sua interação com o IMC (bmi × smoker), a trajetória quadrática da idade (age²) e o número de dependentes (children) são os principais fatores associados ao Custo Médico Individual.",
            ),
            (
                "Superioridade do M3",
                f"O Modelo Múltiplo Alternativo (M3) atingiu R² = {fmt_dec(m3_t['r2'], 4)}, MAE = {fmt_usd(m3_t['mae'], 2)} e "
                f"RMSE = {fmt_usd(m3_t['rmse'], 2)} no Conjunto de Teste, superando M1 (-{fmt_pct(te['rmse_reduction_m3_vs_m1_pct'], 1)} RMSE) "
                f"e M2 (-{fmt_pct(te['rmse_reduction_m3_vs_m2_pct'], 1)} RMSE).",
            ),
            (
                "Diagnóstico guiou a modelagem",
                f"A inspeção visual dos resíduos de M2 e a EDA revelaram a interação bmi × smoker; a centralização separou colinearidade estrutural de real (VIF centrado = {fmt_dec(d3['max_vif_centered'], 2)}).",
            ),
            (
                "Reprodutibilidade integral em Python",
                "Pipeline auditável, notebook autocontido, testes automatizados e zero Vazamento de Dados asseguram verificação independente de todos os resultados.",
            ),
        ],
        font_size=11.5,
        space_after=10,
        lead_color=TEAL,
    )

    # Direita superior: Limitações
    _add_card(s, 6.78, 1.08, 6.00, 3.22, "Limitações Metodológicas e dos Dados", accent=AMBER, bg_color=AMBER_LIGHT)
    _add_bullets(
        s,
        6.94,
        1.56,
        5.68,
        2.64,
        [
            ("Cauda direita não normal", "Eventos médicos atípicos em não fumantes mantêm resíduos assimétricos (Shapiro-Wilk p < 0,001), limitando intervalos de predição individuais clássicos."),
            (
                "Variáveis clínicas omitidas",
                f"Base não contém diagnósticos prévios, internações, doenças crônicas ou tipo de plano, explicando os ~{fmt_pct(unexplained_pct, 1)} de variância residual.",
            ),
            ("Origem e escopo amostral", "Base sintético-atuarial derivada do contexto norte-americano (Lantz, 2019); generalização direta para o Brasil requer calibração local."),
        ],
        font_size=10.5,
        space_after=6,
        lead_color=AMBER,
    )

    # Direita inferior: Trabalhos Futuros
    _add_card(s, 6.78, 4.48, 6.00, 2.46, "Trabalhos Futuros Recomendados", accent=NAVY)
    _add_bullets(
        s,
        6.94,
        4.94,
        5.68,
        1.90,
        [
            ("Modelos Lineares Generalizados (GLM)", "Testar família Gamma com ligação logarítmica para acomodar assimetria positiva e variância proporcional à média."),
            ("Regressão quantílica e intervalos robustos", "Modelar quantis superiores (P90/P95) e usar bootstrap para intervalos de predição calibrados."),
            ("Dados longitudinais", "Incorporar histórico clínico para separar efeitos de idade, coorte e custos recorrentes."),
        ],
        font_size=10.5,
        space_after=5,
        lead_color=NAVY,
    )

    _set_notes(
        s,
        "BLOCO 4 — SLIDE 13 (12:55–14:30 | 1 min 35 s)\n"
        "Retome diretamente a pergunta de pesquisa e sintetize o arco completo: mostramos que a combinação de tabagismo "
        f"com IMC elevado (bmi × smoker), a aceleração da idade (age²) e o número de dependentes explicam {fmt_pct(m3_t['r2'] * 100, 1)} da variação "
        "do Custo Médico Individual no Conjunto de Teste selado. Seja transparente e maduro ao discutir as limitações: "
        "a assimetria dos resíduos em eventos raros de não fumantes, a ausência de histórico clínico/comorbidades que "
        f"explica os ~{fmt_pct(unexplained_pct, 1)} restantes da variância e a natureza norte-americana da base de Lantz (2019). Como próximos passos "
        "naturais, indique GLMs com distribuição Gamma, regressão quantílica para cauda alta e bases longitudinais.",
    )


def _build_slide_14_closing(prs: Presentation, meta: dict[str, str]) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(s, NAVY)
    _add_rect(s, 0.0, 0.0, 0.28, SLIDE_HEIGHT_IN, TEAL)
    _add_rect(s, 0.28, 0.0, 0.08, SLIDE_HEIGHT_IN, AMBER)

    _add_textbox(
        s,
        0.85,
        0.65,
        11.6,
        0.34,
        "ENCERRAMENTO  •  PRINCIPAIS REFERÊNCIAS BIBLIOGRÁFICAS",
        font_size=11,
        bold=True,
        color=RGBColor(0x99, 0xF6, 0xE4),
    )
    _add_textbox(
        s, 0.85, 1.05, 11.6, 0.65, "Obrigado pela atenção!", font_size=30, bold=True, color=WHITE
    )
    _add_rect(s, 0.85, 1.78, 2.2, 0.05, AMBER)

    refs = [
        "BREUSCH, T. S.; PAGAN, A. R. A simple test for heteroscedasticity and random coefficient variation. Econometrica, v. 47, n. 5, p. 1287–1294, 1979.",
        "COOK, R. D. Detection of influential observation in linear regression. Technometrics, v. 19, n. 1, p. 15–18, 1977.",
        "FOX, J. Applied Regression Analysis and Generalized Linear Models. 3. ed. Thousand Oaks: SAGE, 2016.",
        "GUJARATI, D. N.; PORTER, D. C. Econometria Básica. 5. ed. Porto Alegre: AMGH, 2011.",
        "KUTNER, M. H.; NACHTSHEIM, C. J.; NETER, J.; LI, W. Applied Linear Statistical Models. 5. ed. New York: McGraw-Hill, 2005.",
        "LANTZ, B. Machine Learning with R: Expert techniques for predictive modeling. 3. ed. Birmingham: Packt Publishing, 2019 (Base insurance.csv).",
        "MACKINNON, J. G.; WHITE, H. Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. Journal of Econometrics, v. 29, n. 3, p. 305–325, 1985.",
        "MONTGOMERY, D. C.; PECK, E. A.; VINING, G. G. Introduction to Linear Regression Analysis. 6. ed. Hoboken: Wiley, 2021.",
        "SHAPIRO, S. S.; WILK, M. B. An analysis of variance test for normality (complete samples). Biometrika, v. 52, n. 3/4, p. 591–611, 1965.",
    ]
    tb = s.shapes.add_textbox(Inches(0.85), Inches(2.05), Inches(11.7), Inches(4.10))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, ref in enumerate(refs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(5)
        r = p.add_run()
        r.text = f"• {ref}"
        r.font.name = FONT_FAMILY
        r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    _add_rect(s, 0.85, 6.28, 11.7, 0.015, TEAL)
    _add_textbox(
        s,
        0.85,
        6.42,
        11.7,
        0.65,
        f"Equipe: {meta['authors']}   |   {meta['institution']} — {meta['discipline']}\n"
        "Entregáveis reproduzíveis: Artigo Científico (PDF), Notebook Python (.ipynb), Base de Dados, requirements.txt e Apresentação.",
        font_size=10.5,
        color=RGBColor(0x94, 0xA3, 0xB8),
    )

    _set_notes(
        s,
        "BLOCO 4 — SLIDE 14 (14:30–15:00 | 30 s)\n"
        "Encerramento breve: reforce que todos os resultados, tabelas e figuras apresentados foram gerados de forma 100% "
        "reproduzível em Python e encontram-se documentados no artigo científico em PDF e no notebook executável entregue. "
        "Agradeça à banca/docente e finalize dentro da marca de 15 minutos.",
    )


# ---------------------------------------------------------------------------
# API pública e CLI
# ---------------------------------------------------------------------------


def build_presentation(
    results_path: Path = DEFAULT_RESULTS_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    figures_dir: Path = DEFAULT_FIGURES_DIR,
    metadata_path: Path | None = DEFAULT_METADATA_PATH,
) -> Path:
    """Constrói o deck .pptx completo a partir de artifacts/results.json e figuras PNG."""
    results = json.loads(Path(results_path).read_text(encoding="utf-8"))
    meta = load_metadata(metadata_path)
    figures_dir = Path(figures_dir)

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_WIDTH_IN)
    prs.slide_height = Inches(SLIDE_HEIGHT_IN)

    _build_slide_01_cover(prs, results, meta)
    _build_slide_02_problem(prs, results)
    _build_slide_03_data_prep(prs, results)
    _build_slide_04_eda(prs, results, figures_dir)
    _build_slide_05_methodology(prs, results)
    _build_slide_06_diag_residuals(prs, results, figures_dir)
    _build_slide_07_diag_advanced(prs, results, figures_dir)
    _build_slide_08_results_m1_m2(prs, results, figures_dir)
    _build_slide_09_results_m3(prs, results)
    _build_slide_10_metrics_table(prs, results)
    _build_slide_11_eval_visual(prs, results, figures_dir)
    _build_slide_12_discussion(prs, results)
    _build_slide_13_conclusions(prs, results)
    _build_slide_14_closing(prs, meta)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    return output_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera a apresentação acadêmica .pptx a partir de artifacts/results.json."
    )
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS_PATH)
    parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    out = build_presentation(
        results_path=args.results,
        output_path=args.output,
        figures_dir=args.figures_dir,
        metadata_path=args.metadata,
    )
    print(f"Apresentação gerada com sucesso: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
