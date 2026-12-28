"""Gerador reproduzível do notebook Jupyter 100% autocontido (ADR-0002).

Cria e executa `notebooks/analise_comparativa_regressao.ipynb` usando apenas
bibliotecas padrão e `requirements.txt`, sem nenhuma importação de `src/`.

Uso via CLI:
    python -m src.notebook_builder
"""

from __future__ import annotations

import argparse
from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_NOTEBOOK_PATH = REPO_ROOT / "notebooks" / "analise_comparativa_regressao.ipynb"


def _md(text: str) -> nbformat.NotebookNode:
    return new_markdown_cell(text.strip())


def _code(source: str) -> nbformat.NotebookNode:
    return new_code_cell(source.strip())


def build_notebook() -> nbformat.NotebookNode:
    """Constrói em memória o notebook Jupyter completo, autocontido e em português científico."""
    cells: list[nbformat.NotebookNode] = []

    # =========================================================================
    # CAPA E INSTRUÇÕES DE EXECUÇÃO (JUPYTER / GOOGLE COLAB)
    # =========================================================================
    cells.append(
        _md(
            r"""
# Pesquisa Aplicada e Análise Comparativa de Modelos de Regressão Linear em Python

**Projeto Integrador — Análise de Dados | Custos Médicos Individuais (`Medical Cost Personal Dataset`)**

---

### Como executar este notebook (Jupyter local ou Google Colab)

Este notebook foi projetado para ser **100% autocontido** (sem dependência de módulos locais do repositório):

1. **Bibliotecas necessárias** (todas disponíveis no `requirements.txt` e pré-instaladas ou instaláveis no Google Colab):
   `pandas`, `numpy`, `matplotlib`, `seaborn`, `scipy`, `statsmodels`, `scikit-learn`.
2. **Base de dados (`insurance.csv`)**: o código localiza automaticamente o arquivo em `insurance.csv` (Google Colab / pasta atual), `data/raw/insurance.csv` (raiz do repositório) ou `../data/raw/insurance.csv` (pasta `notebooks/`). Caso o arquivo não esteja presente localmente, há um **download automático de fallback** a partir do repositório público `stedy/Machine-Learning-with-R-datasets` de Lantz (2019) no GitHub.
3. **Ordem de execução**: execute todas as células sequencialmente (`Run All` / `Executar tudo`). Toda a modelagem utiliza semente fixa (`random_state=42`) para reprodutibilidade determinística.

> **Terminologia adotada**: seguimos rigorosamente o glossário do projeto — cada registro da **Base Tratada** representa um **Beneficiário**, cuja variável resposta em dólares americanos anuais é o **Custo Médico Individual** (`charges`). A separação entre **Conjunto de Treinamento** (80%) e **Conjunto de Teste** (20%) é selada para prevenir **Vazamento de Dados**.
"""
        )
    )

    # =========================================================================
    # SEÇÃO 1: PROBLEMA DE PESQUISA, OBJETIVOS E HIPÓTESES
    # =========================================================================
    cells.append(
        _md(
            r"""
## 1. Problema de Pesquisa, Objetivos, Variáveis e Hipóteses

### 1.1 Contextualização e Problema de Pesquisa

A precificação atuarial e o planejamento financeiro de operadoras de planos de saúde dependem da compreensão quantitativa dos fatores demográficos, antropométricos e comportamentais associados ao **Custo Médico Individual** anual dos segurados. Custos médicos individuais costumam apresentar forte assimetria à direita e heterogeneidade estrutural entre perfis de risco — em especial quando fatores comportamentais como o tabagismo interagem com condições clínicas como obesidade.

**Problema de pesquisa:** *Em que medida variáveis demográficas, antropométricas e comportamentais explicam e preveem o **Custo Médico Individual** anual de **Beneficiários** de planos de saúde, e qual o ganho explicativo, diagnóstico e preditivo obtido ao evoluir de um **Modelo Simples (M1)** para um **Modelo Múltiplo Padrão (M2)** e um **Modelo Múltiplo Alternativo (M3)** especificado com seleção parcimoniosa, termo de interação e não linearidade?*

### 1.2 Objetivos

- **Objetivo Geral**: investigar os determinantes estatísticos do **Custo Médico Individual** (`charges`, em USD) por meio da estimação por Mínimos Quadrados Ordinários (MQO), diagnóstico completo de pressupostos com **Erro-Padrão Robusto (HC3)** e comparação preditiva rigorosa entre três especificações de regressão linear (M1, M2 e M3).
- **Objetivos Específicos**:
  1. Auditar a **Base Bruta** (`insurance.csv`, 1.338 registros) e produzir a **Base Tratada** (1.337 **Beneficiários**) de forma determinística e sem **Vazamento de Dados**.
  2. Conduzir estatística descritiva completa, visualizações exploratórias e análise de correlações (Pearson e Spearman) respondendo às quatro questões fundamentais da EDA.
  3. Estimar no **Conjunto de Treinamento** (80%, $n = 1.069$) o **Modelo Simples (M1)**, o **Modelo Múltiplo Padrão (M2)** e o **Modelo Múltiplo Alternativo (M3)** — este último justificado via validação cruzada 5-fold no treino mantendo `charges` na escala original em USD.
  4. Executar a bateria completa dos **6 diagnósticos estatísticos** (linearidade, normalidade via Shapiro-Wilk, homocedasticidade via Breusch-Pagan + HC3, multicolinearidade via VIF bruto e centrado, independência via Durbin-Watson e influência via Distância de Cook).
  5. Avaliar os três modelos **uma única vez** no **Conjunto de Teste** (20%, $n = 268$) com $R^2$, $R^2$ ajustado, MAE, MSE e RMSE em dólares americanos.

### 1.3 Dicionário das Variáveis (*Medical Cost Personal Dataset* — Lantz, 2019)

| Variável | Tipo | Descrição |
| :--- | :--- | :--- |
| `age` | Quantitativa discreta (`int64`) | Idade do **Beneficiário** principal (anos, 18 a 64). |
| `sex` | Categórica nominal (`female`, `male`) | Sexo biológico do **Beneficiário**. |
| `bmi` | Quantitativa contínua (`float64`) | Índice de Massa Corporal — IMC ($\text{kg/m}^2$). |
| `children` | Quantitativa discreta (`int64`) | Número de dependentes cobertos pelo plano (0 a 5). |
| `smoker` | Categórica binária (`no`, `yes`) | Condição de tabagismo do **Beneficiário**. |
| `region` | Categórica nominal (4 regiões EUA) | Região de residência (`northeast`, `northwest`, `southeast`, `southwest`). |
| `charges` | Quantitativa contínua (`float64`) | **Custo Médico Individual** anual faturado pelo plano (USD) — **variável resposta**. |

### 1.4 Hipóteses de Pesquisa

- **$H_1$ (Efeito etário positivo)**: idade (`age`) apresenta associação positiva com o **Custo Médico Individual**, porém explica apenas uma fração modesta da variabilidade total quando considerada isoladamente em **M1**.
- **$H_2$ (Predominância do tabagismo)**: tabagismo (`smoker`) exerce o maior efeito positivo isolado sobre o **Custo Médico Individual**, elevando substancialmente o $R^2$ ao passar de **M1** para **M2**.
- **$H_3$ (Interação `bmi × smoker`)**: o efeito do IMC (`bmi`) é fortemente potencializado entre fumantes (interação `bmi × smoker`), e incorporar essa interação junto ao termo quadrático `age²` em **M3** (mantendo a escala original em USD) aprimora os diagnósticos e o erro preditivo.
- **$H_4$ (Contribuição marginal de sexo e região)**: sexo (`sex`) e região (`region`) apresentam contribuição explicativa marginal ou estatisticamente não significativa ($\alpha = 0,05$) após o controle dos demais fatores.
"""
        )
    )

    # =========================================================================
    # SEÇÃO 2: CONFIGURAÇÃO, IMPORTAÇÃO DA BASE BRUTA, AUDITORIA E BASE TRATADA
    # =========================================================================
    cells.append(
        _md(
            r"""
## 2. Importação da Base Bruta, Auditoria de Qualidade e Geração da Base Tratada

Nesta etapa configuramos o ambiente exclusivamente com bibliotecas científicas padrão (`pandas`, `numpy`, `matplotlib`, `seaborn`, `scipy`, `statsmodels`, `scikit-learn`), importamos a **Base Bruta** (`insurance.csv`) sem modificá-la, realizamos a auditoria completa (esquema, tipos, valores ausentes, consistência de domínios, duplicatas exatas e extremos pela regra de Tukey $1{,}5 \times \text{IQR}$) e aplicamos apenas transformações determinísticas independentes de estatísticas amostrais para produzir a **Base Tratada** de **Beneficiários**.
"""
        )
    )

    cells.append(
        _code(
            r"""
import hashlib
import json
import os
import urllib.request
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.api as sm
from scipy import stats
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, train_test_split
from statsmodels.nonparametric.smoothers_lowess import lowess
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson

# Parâmetros globais determinísticos
RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 5
ALPHA = 0.05

DATASET_SOURCE_URL = (
    "https://raw.githubusercontent.com/stedy/Machine-Learning-with-R-datasets/master/insurance.csv"
)
TARGET_COLUMN = "charges"
NUMERIC_FEATURES = ("age", "bmi", "children")
CATEGORICAL_FEATURES = ("sex", "smoker", "region")
QUANTITATIVE_COLUMNS = (*NUMERIC_FEATURES, TARGET_COLUMN)

# Paleta acadêmica consistente e amigável a daltonismo
PRIMARY_BLUE = "#1f4e79"
SECONDARY_TEAL = "#2a9d8f"
ACCENT_CORAL = "#d95f02"
NEUTRAL_SLATE = "#4a5568"
SOFT_GOLD = "#e9c46a"
SMOKER_PALETTE = {"no": PRIMARY_BLUE, "yes": ACCENT_CORAL}

REGION_LABELS = {
    "northeast": "Nordeste",
    "northwest": "Noroeste",
    "southeast": "Sudeste",
    "southwest": "Sudoeste",
}
SEX_LABELS = {"female": "Feminino", "male": "Masculino"}
SMOKER_LABELS = {"no": "Não fumante", "yes": "Fumante"}

sns.set_theme(
    style="whitegrid",
    context="notebook",
    rc={
        "font.family": "DejaVu Sans",
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "figure.titlesize": 13,
        "figure.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.alpha": 0.35,
    },
)
pd.set_option("display.max_columns", 20)
pd.set_option("display.float_format", lambda x: f"{x:,.4f}")


def usd_formatter(value, _pos):
    if abs(value) >= 1000:
        return f"${value / 1000:.0f}k"
    return f"${value:.0f}"


def fmt_ptbr(value, decimals=2):
    return f"{value:,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_pvalue_ptbr(p_value):
    if p_value < 0.001:
        return "p < 0,001"
    return f"p = {fmt_ptbr(p_value, 4)}"


def resolve_insurance_csv():
    '''Localiza insurance.csv em ambiente local, notebooks/ ou Google Colab (com fallback GitHub raw).'''
    candidates = [
        Path("insurance.csv"),
        Path("data/raw/insurance.csv"),
        Path("../data/raw/insurance.csv"),
    ]
    for path in candidates:
        if path.exists():
            return path.resolve()

    target = Path("insurance.csv")
    print(f"Arquivo local não encontrado. Baixando Base Bruta de {DATASET_SOURCE_URL} ...")
    urllib.request.urlretrieve(DATASET_SOURCE_URL, target)
    return target.resolve()


raw_csv_path = resolve_insurance_csv()
base_bruta = pd.read_csv(raw_csv_path)

print(f"Base Bruta carregada com sucesso de: {raw_csv_path}")
print(f"Dimensões da Base Bruta: {base_bruta.shape[0]} registros × {base_bruta.shape[1]} colunas")
display(base_bruta.head())
"""
        )
    )

    cells.append(
        _code(
            r"""
# Auditoria completa da Base Bruta
expected_columns = ("age", "sex", "bmi", "children", "smoker", "region", "charges")
assert all(col in base_bruta.columns for col in expected_columns), "Colunas obrigatórias ausentes!"

n_raw = int(len(base_bruta))
missing_values = {col: int(base_bruta[col].isna().sum()) for col in base_bruta.columns}
total_missing = int(sum(missing_values.values()))

dup_mask = base_bruta.duplicated(keep="first")
exact_duplicates_count = int(dup_mask.sum())
duplicate_rows = base_bruta.loc[dup_mask]

# Verificações de consistência de domínio
valid_categories = {
    "sex": {"female", "male"},
    "smoker": {"no", "yes"},
    "region": {"northeast", "northwest", "southeast", "southwest"},
}
inconsistent_records_count = int(
    ((base_bruta["age"] < 18) | (base_bruta["age"] > 120)).sum()
    + ((base_bruta["bmi"] <= 0) | (base_bruta["bmi"] > 100)).sum()
    + (base_bruta["children"] < 0).sum()
    + (base_bruta["charges"] <= 0).sum()
    + sum((~base_bruta[c].isin(v)).sum() for c, v in valid_categories.items())
)

print("=== AUDITORIA DA BASE BRUTA ===")
print(f"Total de registros brutos : {n_raw}")
print(f"Total de valores ausentes : {total_missing}")
print(f"Registros inconsistentes  : {inconsistent_records_count}")
print(f"Duplicatas exatas         : {exact_duplicates_count}")
if exact_duplicates_count > 0:
    print("\nRegistro duplicado exato encontrado (índice na Base Bruta):")
    display(duplicate_rows)

# Geração determinística da Base Tratada (sem estatísticas amostrais -> zero Vazamento de Dados)
base_tratada = base_bruta.drop_duplicates(keep="first").reset_index(drop=True).copy()
base_tratada["age"] = base_tratada["age"].astype("int64")
base_tratada["children"] = base_tratada["children"].astype("int64")
base_tratada["bmi"] = base_tratada["bmi"].astype("float64")
base_tratada["charges"] = base_tratada["charges"].astype("float64")
for col in CATEGORICAL_FEATURES:
    base_tratada[col] = base_tratada[col].astype(str).str.strip()

n_clean = int(len(base_tratada))

# Auditoria de valores extremos pela regra de Tukey (1,5 × IQR) na Base Tratada
iqr_rows = []
extremes_iqr = {}
for col in QUANTITATIVE_COLUMNS:
    s = base_tratada[col].astype(float)
    q1, q3 = float(s.quantile(0.25)), float(s.quantile(0.75))
    iqr = q3 - q1
    low_f, high_f = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    below = int((s < low_f).sum())
    above = int((s > high_f).sum())
    count = below + above
    pct = (count / n_clean) * 100.0
    extremes_iqr[col] = {
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "lower_fence": low_f,
        "upper_fence": high_f,
        "count": count,
        "percentage": pct,
    }
    iqr_rows.append(
        {
            "Variável": col,
            "Q1": q1,
            "Q3": q3,
            "IQR": iqr,
            "Cerca Inferior": low_f,
            "Cerca Superior": high_f,
            "Extremos (n)": count,
            "Extremos (%)": pct,
            "Mínimo": float(s.min()),
            "Máximo": float(s.max()),
        }
    )

print(f"\n=== BASE TRATADA PRONTA: {n_clean} Beneficiários únicos ===")
print(f"Tipos finais: {base_tratada.dtypes.astype(str).to_dict()}")
print(f"Ausentes na Base Tratada: {int(base_tratada.isna().sum().sum())} | Duplicatas: {int(base_tratada.duplicated().sum())}")
print("\nAuditoria de extremos pela regra de Tukey (1,5 × IQR) — preservados integralmente:")
display(pd.DataFrame(iqr_rows))
"""
        )
    )

    cells.append(
        _md(
            r"""
**Síntese da auditoria e justificativa metodológica da limpeza:**
- A **Base Bruta** contém **1.338 registros** e **7 colunas**, com **0 valores ausentes** e **0 inconsistências** de domínio (idades entre 18 e 64 anos, IMC positivo entre 15,96 e 53,13, dependentes entre 0 e 5, custos estritamente positivos e categorias válidas).
- Foi localizada **1 duplicata exata** (índice `581`: Beneficiário de 19 anos, sexo masculino, IMC 30,59, 0 dependentes, não fumante, região `northwest`, custo US\$ 1.639,56), removida mantendo-se a primeira ocorrência e resultando na **Base Tratada** com **1.337 Beneficiários únicos**.
- Os **139 valores extremos** em `charges` (acima de US\$ 34.524,78) e os **9 valores extremos** em `bmi` (acima de 47,32 $\text{kg/m}^2$) foram **integralmente preservados**: representam casos clínicos e atuariais reais (como veremos na EDA, 97,8% dos extremos de custo correspondem a Beneficiários fumantes) cuja remoção artificial enviesaria as estimativas de risco.
"""
        )
    )

    # =========================================================================
    # SEÇÃO 3: ESTATÍSTICA DESCRITIVA, GRÁFICOS EXPLORATÓRIOS E CORRELAÇÕES
    # =========================================================================
    cells.append(
        _md(
            r"""
## 3. Estatística Descritiva, Análise Exploratória (EDA) e Correlações

Nesta seção examinamos a distribuição univariada de todas as variáveis da **Base Tratada** ($n = 1.337$ **Beneficiários**), comparamos o **Custo Médico Individual** entre subgrupos categóricos, inspecionamos relações bivariadas condicionadas ao tabagismo e calculamos as matrizes de correlação de **Pearson ($r$)** e **Spearman ($\rho$)** juntamente com testes de associação categórica, respondendo às **4 questões exploratórias obrigatórias**.
"""
        )
    )

    cells.append(
        _code(
            r"""
# 3.1 Estatística descritiva completa das variáveis quantitativas
desc_rows = []
descriptive_summary = {}
for col in QUANTITATIVE_COLUMNS:
    s = base_tratada[col].astype(float)
    q1, q2, q3 = float(s.quantile(0.25)), float(s.quantile(0.50)), float(s.quantile(0.75))
    modes = s.mode()
    mode_count = int((s == modes.iloc[0]).sum()) if not modes.empty else 0
    is_amodal = mode_count <= 1
    mode_val = None if is_amodal else float(modes.iloc[0])
    mode_display = "Amodal" if is_amodal else (f"{int(round(mode_val))}" if col in ("age", "children") else fmt_ptbr(mode_val, 2))
    descriptive_summary[col] = {
        "n": int(s.count()),
        "mean": float(s.mean()),
        "median": q2,
        "mode": mode_val,
        "mode_count": mode_count,
        "is_amodal": is_amodal,
        "mode_label": "Amodal" if is_amodal else str(mode_val),
    }
    desc_rows.append(
        {
            "Variável": col,
            "n": int(s.count()),
            "Média": float(s.mean()),
            "Mediana (Q2)": q2,
            "Moda": mode_display,
            "Variância": float(s.var(ddof=1)),
            "Desvio-Padrão": float(s.std(ddof=1)),
            "Mínimo": float(s.min()),
            "Q1": q1,
            "Q3": q3,
            "Máximo": float(s.max()),
            "Amplitude": float(s.max() - s.min()),
            "IQR": q3 - q1,
            "Assimetria": float(s.skew()),
            "Curtose": float(s.kurt()),
        }
    )

desc_quant_df = pd.DataFrame(desc_rows).set_index("Variável")
print("Tabela 1 — Estatísticas descritivas das variáveis quantitativas (Base Tratada, n = 1.337):")
print("Nota: charges possui 1.337 valores monetários contínuos distintos (frequência máxima = 1), sendo estatisticamente amodal.")
display(desc_quant_df.T)

# 3.2 Frequências das variáveis categóricas e Custo Médico Individual por grupo
cat_summary_rows = []
for col in CATEGORICAL_FEATURES:
    for cat_key, grp in base_tratada.groupby(col, sort=True):
        s = grp[TARGET_COLUMN].astype(float)
        cat_summary_rows.append(
            {
                "Variável": col,
                "Categoria": str(cat_key),
                "n": int(len(s)),
                "Proporção (%)": (len(s) / n_clean) * 100.0,
                "Custo Médio (USD)": float(s.mean()),
                "Mediana (USD)": float(s.median()),
                "DP (USD)": float(s.std(ddof=1)),
                "IQR (USD)": float(s.quantile(0.75) - s.quantile(0.25)),
            }
        )

print("\nTabela 2 — Distribuição das variáveis categóricas e resumo do Custo Médico Individual (USD):")
display(pd.DataFrame(cat_summary_rows))
"""
        )
    )

    cells.append(
        _code(
            r"""
# Figura 1 — Distribuições das variáveis quantitativas na Base Tratada (n = 1.337)
fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.6))
specs = [
    ("age", "Idade dos Beneficiários (anos)", "Idade (anos)", True, 20),
    ("bmi", "Índice de Massa Corporal — IMC (kg/m²)", "IMC (kg/m²)", True, 25),
    ("children", "Número de Dependentes Cobertos", "Dependentes", False, None),
    ("charges", "Custo Médico Individual Anual (USD)", "Custo Médico Individual (USD)", True, 30),
]

for ax, (col, title, xlabel, use_kde, bins) in zip(axes.flat, specs):
    series = base_tratada[col].astype(float)
    mean_val = float(series.mean())
    median_val = float(series.median())

    if col == "children":
        counts = base_tratada["children"].value_counts().sort_index()
        bars = ax.bar(counts.index.astype(int), counts.values, color=PRIMARY_BLUE, alpha=0.85, edgecolor="white", width=0.65)
        for bar, val in zip(bars, counts.values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + 12,
                f"{int(val)}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color=NEUTRAL_SLATE,
            )
        ax.set_xticks(counts.index.astype(int))
        ax.set_ylim(0, max(counts.values) * 1.16)
    else:
        sns.histplot(
            series,
            bins=bins,
            kde=use_kde,
            ax=ax,
            color=PRIMARY_BLUE,
            alpha=0.72,
            edgecolor="white",
            line_kws={"linewidth": 2.0, "color": ACCENT_CORAL},
        )

    ax.axvline(mean_val, color=ACCENT_CORAL, linestyle="--", linewidth=1.6, label=f"Média: {fmt_ptbr(mean_val)}")
    ax.axvline(median_val, color=SECONDARY_TEAL, linestyle=":", linewidth=1.8, label=f"Mediana: {fmt_ptbr(median_val)}")
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Frequência (Beneficiários)")
    if col == "charges":
        ax.xaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))
    ax.legend(frameon=True, facecolor="white", framealpha=0.9, loc="upper right")

fig.suptitle("Distribuições das Variáveis Quantitativas na Base Tratada (n = 1.337)", y=0.98)
fig.tight_layout(rect=(0, 0, 1, 0.95))
plt.show()

# Figura 1B — Gráficos de barras das frequências das variáveis categóricas (sex, smoker, region)
fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
cat_specs = [
    ("smoker", "Condição de Tabagismo", SMOKER_LABELS, [PRIMARY_BLUE, ACCENT_CORAL]),
    ("sex", "Sexo Biológico", SEX_LABELS, [SECONDARY_TEAL, PRIMARY_BLUE]),
    ("region", "Região de Residência (EUA)", REGION_LABELS, [PRIMARY_BLUE, SECONDARY_TEAL, ACCENT_CORAL, SOFT_GOLD]),
]

for ax, (col, title, label_map, palette) in zip(axes, cat_specs):
    counts = base_tratada[col].value_counts()
    order = sorted(counts.index.tolist())
    values = [int(counts[k]) for k in order]
    labels = [label_map[k] for k in order]

    bars = ax.bar(labels, values, color=palette[: len(order)], alpha=0.88, edgecolor="white", width=0.58)
    for bar, val in zip(bars, values):
        pct = (val / n_clean) * 100.0
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + n_clean * 0.015,
            f"{val}\n({fmt_ptbr(pct, 1)}%)",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=NEUTRAL_SLATE,
        )

    ax.set_title(title)
    ax.set_ylabel("Beneficiários (n)")
    ax.set_ylim(0, max(values) * 1.22)
    if col == "region":
        ax.tick_params(axis="x", rotation=15)

fig.suptitle("Frequências Absolutas e Relativas das Variáveis Categóricas (n = 1.337)", y=0.98)
fig.tight_layout(rect=(0, 0, 1, 0.93))
plt.show()
"""
        )
    )

    cells.append(
        _code(
            r"""
# Figura 2 — Boxplots do Custo Médico Individual por grupos categóricos e número de dependentes
plot_df = base_tratada.copy()
plot_df["smoker_pt"] = plot_df["smoker"].map(SMOKER_LABELS)
plot_df["sex_pt"] = plot_df["sex"].map(SEX_LABELS)
plot_df["region_pt"] = plot_df["region"].map(REGION_LABELS)

fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.8))
box_specs = [
    ("smoker_pt", "Custo Médico Individual por Tabagismo", "Condição de Tabagismo", ["Não fumante", "Fumante"], [PRIMARY_BLUE, ACCENT_CORAL]),
    ("sex_pt", "Custo Médico Individual por Sexo", "Sexo", ["Feminino", "Masculino"], [SECONDARY_TEAL, PRIMARY_BLUE]),
    ("region_pt", "Custo Médico Individual por Região", "Região", ["Nordeste", "Noroeste", "Sudeste", "Sudoeste"], [PRIMARY_BLUE, SECONDARY_TEAL, ACCENT_CORAL, SOFT_GOLD]),
    ("children", "Custo Médico Individual por Nº de Dependentes", "Dependentes", sorted(plot_df["children"].unique().tolist()), sns.color_palette("Blues_d", n_colors=6)),
]

for ax, (col, title, xlabel, order, palette) in zip(axes.flat, box_specs):
    sns.boxplot(
        data=plot_df,
        x=col,
        y="charges",
        hue=col,
        order=order,
        hue_order=order,
        palette=palette,
        legend=False,
        ax=ax,
        width=0.55,
        fliersize=3.5,
        linewidth=1.1,
    )
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Custo Médico Individual (USD)")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))

fig.suptitle("Distribuição do Custo Médico Individual por Grupos Categóricos e Discretos", y=0.98)
fig.tight_layout(rect=(0, 0, 1, 0.95))
plt.show()

# Figura 3 — Dispersão bivariada (Idade e IMC vs. Custo) estratificada por tabagismo
fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.2), sharey=True)
for ax, x_col, xlabel, title in [
    (axes[0], "age", "Idade do Beneficiário (anos)", "Custo Médico Individual vs. Idade por Tabagismo"),
    (axes[1], "bmi", "Índice de Massa Corporal — IMC (kg/m²)", "Custo Médico Individual vs. IMC por Tabagismo"),
]:
    for status in ("no", "yes"):
        sub = base_tratada.loc[base_tratada["smoker"] == status]
        ax.scatter(
            sub[x_col],
            sub["charges"],
            alpha=0.55,
            s=22,
            color=SMOKER_PALETTE[status],
            edgecolors="white",
            linewidth=0.35,
            label=f"{SMOKER_LABELS[status]} (n = {len(sub)})",
        )
        slope, intercept = np.polyfit(sub[x_col].astype(float), sub["charges"].astype(float), 1)
        x_grid = np.linspace(float(sub[x_col].min()), float(sub[x_col].max()), 100)
        ax.plot(x_grid, slope * x_grid + intercept, color=SMOKER_PALETTE[status], linewidth=2.2)

    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))
    ax.legend(frameon=True, facecolor="white", framealpha=0.92, loc="upper left")

axes[0].set_ylabel("Custo Médico Individual (USD)")
axes[1].axvline(30.0, color=NEUTRAL_SLATE, linestyle="--", linewidth=1.2, alpha=0.75)
axes[1].text(
    31.0,
    59500,
    "Limiar IMC = 30\n(obesidade)",
    fontsize=8.5,
    color=NEUTRAL_SLATE,
    bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 1.8},
)
fig.suptitle("Relações Bivariadas com o Custo Médico Individual e Efeito do Tabagismo", y=0.98)
fig.tight_layout(rect=(0, 0, 1, 0.93))
plt.show()
"""
        )
    )

    cells.append(
        _code(
            r"""
# 3.3 Correlações de Pearson e Spearman, associações categóricas e respostas às 4 questões da EDA
corr_vars = ["age", "bmi", "children", "smoker_yes", "sex_male", "charges"]
corr_df = pd.DataFrame(
    {
        "age": base_tratada["age"].astype(float),
        "bmi": base_tratada["bmi"].astype(float),
        "children": base_tratada["children"].astype(float),
        "smoker_yes": (base_tratada["smoker"] == "yes").astype(float),
        "sex_male": (base_tratada["sex"] == "male").astype(float),
        "charges": base_tratada["charges"].astype(float),
    }
)

pearson_mat = corr_df.corr(method="pearson")
spearman_mat = corr_df.corr(method="spearman")

corr_labels = {
    "age": "Idade\n(age)",
    "bmi": "IMC\n(bmi)",
    "children": "Depend.\n(children)",
    "smoker_yes": "Fumante\n(smoker)",
    "sex_male": "Sexo (M)\n(sex)",
    "charges": "Custo\n(charges)",
}

fig, axes = plt.subplots(1, 2, figsize=(13.0, 5.4))
mask = np.triu(np.ones_like(pearson_mat, dtype=bool), k=1)
for ax, mat, title in [
    (axes[0], pearson_mat, "Correlação de Pearson (r)"),
    (axes[1], spearman_mat, "Correlação de Spearman (ρ)"),
]:
    m_disp = mat.copy()
    m_disp.index = [corr_labels[c] for c in m_disp.index]
    m_disp.columns = [corr_labels[c] for c in m_disp.columns]
    sns.heatmap(
        m_disp,
        mask=mask,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        vmin=-1.0,
        vmax=1.0,
        center=0.0,
        square=True,
        linewidths=0.6,
        cbar_kws={"shrink": 0.78, "label": "Coeficiente"},
        annot_kws={"size": 9, "weight": "bold"},
        ax=ax,
    )
    ax.set_title(title)
    ax.tick_params(axis="x", rotation=0, labelsize=8.5)
    ax.tick_params(axis="y", rotation=0, labelsize=8.5)

fig.suptitle("Matrizes de Correlação entre Variáveis Explicativas e Custo Médico Individual", y=0.98)
fig.tight_layout(rect=(0, 0, 1, 0.93))
plt.show()

# Tabela detalhada de correlações com charges + testes de associação categórica
predictors_eda = [c for c in corr_vars if c != "charges"]
pearson_with_charges = {}
spearman_with_charges = {}
assoc_rows = []
for col in predictors_eda:
    pr, pp = stats.pearsonr(corr_df[col], corr_df["charges"])
    sr, sp = stats.spearmanr(corr_df[col], corr_df["charges"])
    pearson_with_charges[col] = {"r": float(pr), "p_value": float(pp)}
    spearman_with_charges[col] = {"rho": float(sr), "p_value": float(sp)}
    assoc_rows.append(
        {
            "Variável": col,
            "Pearson (r)": float(pr),
            "p-valor (Pearson)": float(pp),
            "Spearman (ρ)": float(sr),
            "p-valor (Spearman)": float(sp),
        }
    )

assoc_df = pd.DataFrame(assoc_rows).sort_values(by="Pearson (r)", key=lambda s: s.abs(), ascending=False)
print("Tabela 3 — Ranking de correlações (Pearson e Spearman) com o Custo Médico Individual:")
display(assoc_df)

# Correlação bmi × charges estratificada por tabagismo (evidência de interação)
bmi_by_smoker = {}
for status in ("no", "yes"):
    sub = base_tratada.loc[base_tratada["smoker"] == status]
    br, bp = stats.pearsonr(sub["bmi"], sub["charges"])
    bsr, bsp = stats.spearmanr(sub["bmi"], sub["charges"])
    bmi_by_smoker[status] = {
        "n": int(len(sub)),
        "pearson_r": float(br),
        "pearson_p_value": float(bp),
        "spearman_rho": float(bsr),
        "spearman_p_value": float(bsp),
    }

# Eta-quadrado (η²) e testes entre grupos categóricos
def eta_squared(df, group_col, target_col="charges"):
    y = df[target_col].astype(float)
    gm = float(y.mean())
    ss_tot = float(((y - gm) ** 2).sum())
    ss_bet = sum(len(g) * (float(g[target_col].mean()) - gm) ** 2 for _, g in df.groupby(group_col))
    return float(ss_bet / ss_tot)

smoker_yes = base_tratada.loc[base_tratada["smoker"] == "yes", "charges"]
smoker_no = base_tratada.loc[base_tratada["smoker"] == "no", "charges"]
t_smk, p_smk = stats.ttest_ind(smoker_yes, smoker_no, equal_var=False)
f_reg, p_reg = stats.f_oneway(*[g["charges"].to_numpy() for _, g in base_tratada.groupby("region", sort=True)])

charges_outliers = base_tratada.loc[base_tratada["charges"] > extremes_iqr["charges"]["upper_fence"]]
smoker_pct_outliers = float((charges_outliers["smoker"] == "yes").mean() * 100.0)

# Maior correlação entre pares de preditores
pair_corrs = [
    (v1, v2, float(pearson_mat.loc[v1, v2]))
    for i, v1 in enumerate(predictors_eda)
    for v2 in predictors_eda[i + 1 :]
]
max_pair = max(pair_corrs, key=lambda item: abs(item[2]))

print("\n=== RESUMO QUANTITATIVO DAS 4 QUESTÕES DA EDA ===")
print(f"(a) Maior associação com charges: smoker (r = {pearson_with_charges['smoker_yes']['r']:.4f}, η² = {eta_squared(base_tratada, 'smoker'):.4f}, Welch t = {t_smk:.2f}, p < 0,001)")
print(f"    Diferença média fumantes vs. não fumantes: US$ {smoker_yes.mean():,.2f} vs. US$ {smoker_no.mean():,.2f} (razão = {smoker_yes.mean()/smoker_no.mean():.2f}x)")
print(f"    Associação de região (ANOVA): F = {f_reg:.4f}, p = {p_reg:.4f}, η² = {eta_squared(base_tratada, 'region'):.4f}")
print(f"(b) Interação bmi × smoker: Pearson(bmi, charges) = {bmi_by_smoker['yes']['pearson_r']:.4f} em fumantes vs. {bmi_by_smoker['no']['pearson_r']:.4f} em não fumantes.")
print(f"(c) Extremos (1,5×IQR): {extremes_iqr['charges']['count']} Beneficiários acima de US$ {extremes_iqr['charges']['upper_fence']:,.2f} ({smoker_pct_outliers:.1f}% fumantes) e {extremes_iqr['bmi']['count']} em bmi — preservados.")
print(f"(d) Multicolinearidade inicial: maior |r| entre preditores = {abs(max_pair[2]):.4f} ({max_pair[0]} × {max_pair[1]}), muito abaixo de 0,70.")
"""
        )
    )

    cells.append(
        _md(
            r"""
### Respostas Estruturadas às 4 Questões da Análise Exploratória

1. **(a) Quais variáveis apresentam maior associação com o Custo Médico Individual?**
   O **tabagismo (`smoker`)** domina amplamente a variabilidade do custo ($r = 0{,}7872$, $\rho = 0{,}6636$, $\eta^2 = 0{,}6197$, $p < 0{,}001$): Beneficiários fumantes têm custo médio anual de **US\$ 32.050,23** contra **US\$ 8.440,66** entre não fumantes (quase **3,80 vezes maior**). Em segundo lugar surge a **idade (`age`)** ($r = 0{,}2983$; $\rho = 0{,}5335$), seguida pelo **IMC (`bmi`)** ($r = 0{,}1984$). Já `children`, `sex` e `region` exibem associações marginais fracas.
2. **(b) Existem relações aproximadamente lineares?**
   A idade apresenta relação positiva aproximadamente linear (com leve aceleração em idades mais elevadas) dentro de três faixas distintas de custo. O IMC, porém, revela uma **não linearidade estrutural condicionada ao tabagismo**: entre não fumantes, a correlação `bmi`–`charges` é quase nula ($r = 0{,}0841$), enquanto entre fumantes dispara para **$r = 0{,}8065$** ($\rho = 0{,}8342$), especialmente acima de $\text{IMC} = 30$. Essa evidência fundamenta a inclusão da interação `bmi × smoker` no **Modelo Múltiplo Alternativo (M3)**.
3. **(c) Existem possíveis valores discrepantes?**
   Pela regra de Tukey ($1{,}5 \times \text{IQR}$), há 139 Beneficiários acima da cerca superior de `charges` (US\$ 34.524,78), dos quais **97,8% são fumantes**, além de 9 Beneficiários com IMC extremo (até 53,13). Como representam perfis clínicos reais, todos foram preservados na **Base Tratada** e terão sua influência auditada formalmente via **Distância de Cook**.
4. **(d) Há indícios de multicolinearidade entre as variáveis explicativas?**
   Não na especificação aditiva: a maior correlação pareada entre preditores originais é de apenas $|r| = 0{,}1093$ (`age` e `bmi`), muito abaixo de qualquer limiar de atenção ($0{,}70$). A verificação definitiva será conduzida por meio do **VIF** na Seção 5.
"""
        )
    )

    # =========================================================================
    # SEÇÃO 4: DIVISÃO 80/20 SEM VAZAMENTO DE DADOS E MODELOS M1, M2 E M3
    # =========================================================================
    cells.append(
        _md(
            r"""
## 4. Divisão 80/20 sem Vazamento de Dados e Estimação dos Modelos (M1, M2 e M3)

### 4.1 Política Anti-Vazamento de Dados e Divisão Treino/Teste

Dividimos a **Base Tratada** ($n = 1.337$ **Beneficiários**) em:
- **Conjunto de Treinamento** (80%, $n = 1.069$): usado exclusivamente para estimação dos parâmetros MQO, inferência clássica e com **Erro-Padrão Robusto (HC3)**, validação cruzada 5-fold, seleção da especificação de **M3** e bateria completa de diagnósticos estatísticos.
- **Conjunto de Teste** (20%, $n = 268$): mantido estritamente selado durante toda a modelagem e consultado uma única vez na Seção 6 para avaliação preditiva comparativa final.

### 4.2 Especificação na Escala Original em USD (ADR-0003)

Os três modelos mantêm o **Custo Médico Individual** (`charges`) na escala original em **dólares americanos (USD)** para garantir comparabilidade direta em métricas financeiras (MAE, MSE, RMSE, $R^2$ e $R^2$ ajustado), sem necessidade de retransformação logarítmica enviesada:

1. **Modelo Simples (M1)**: $\text{charges} = \beta_0 + \beta_1 \cdot \text{age} + \varepsilon$
2. **Modelo Múltiplo Padrão (M2)**: $\text{charges} = \beta_0 + \beta_1 \cdot \text{age} + \beta_2 \cdot \text{bmi} + \beta_3 \cdot \text{children} + \beta_4 \cdot \text{smoker\_yes} + \beta_5 \cdot \text{sex\_male} + \beta_6 \cdot \text{region\_northwest} + \beta_7 \cdot \text{region\_southeast} + \beta_8 \cdot \text{region\_southwest} + \varepsilon$ (categorias de referência: `sex = female`, `smoker = no`, `region = northeast`).
3. **Modelo Múltiplo Alternativo (M3)**: especificado a partir da remoção parcimoniosa de variáveis não significativas em **M2** (`sex` e `region`), combinada à interação `bmi × smoker` e ao termo quadrático `age²`, validada exclusivamente por AIC/BIC e **validação cruzada 5-fold no Conjunto de Treinamento**:
   $$\text{charges} = \beta_0 + \beta_1 \cdot \text{age} + \beta_2 \cdot \text{bmi} + \beta_3 \cdot \text{children} + \beta_4 \cdot \text{smoker\_yes} + \beta_5 \cdot (\text{bmi} \times \text{smoker\_yes}) + \beta_6 \cdot \text{age}^2 + \varepsilon$$
"""
        )
    )

    cells.append(
        _code(
            r"""
# Divisão determinística 80/20 preservando índices da Base Tratada (0..1336)
train_df, test_df = train_test_split(
    base_tratada,
    test_size=TEST_SIZE,
    random_state=RANDOM_STATE,
)
train_df = train_df.copy()
test_df = test_df.copy()

train_idx = [int(i) for i in train_df.index.tolist()]
test_idx = [int(i) for i in test_df.index.tolist()]
index_overlap = len(set(train_idx) & set(test_idx))
assert index_overlap == 0, "Erro crítico: Vazamento de Dados entre treino e teste!"


def sha256_indices(indices):
    payload = json.dumps(indices, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


train_indices_sha256 = sha256_indices(train_idx)
test_indices_sha256 = sha256_indices(test_idx)

print("=== AUDITORIA DA DIVISÃO TREINO / TESTE (80/20) ===")
print(f"Total (Base Tratada)      : {len(base_tratada)} Beneficiários")
print(f"Conjunto de Treinamento   : {len(train_df)} ({len(train_df)/len(base_tratada)*100:.2f}%)")
print(f"Conjunto de Teste (selado): {len(test_df)} ({len(test_df)/len(base_tratada)*100:.2f}%)")
print(f"Interseção de índices     : {index_overlap}")
print(f"SHA-256 índices treino    : {train_indices_sha256[:16]}...")
print(f"SHA-256 índices teste     : {test_indices_sha256[:16]}...")

# Construtores determinísticos das matrizes de planejamento (sem estatísticas amostrais)
M2_PREDICTORS = [
    "age",
    "bmi",
    "children",
    "smoker_yes",
    "sex_male",
    "region_northwest",
    "region_southeast",
    "region_southwest",
]
M2_PRUNED_PREDICTORS = ["age", "bmi", "children", "smoker_yes"]
M2_INTERACTION_PREDICTORS = ["age", "bmi", "children", "smoker_yes", "bmi_smoker"]
M3_PREDICTORS = ["age", "bmi", "children", "smoker_yes", "bmi_smoker", "age_sq"]


def build_X_m1(df):
    return sm.add_constant(pd.DataFrame({"age": df["age"].astype(float)}, index=df.index), has_constant="add")


def build_X_m2(df):
    X = pd.DataFrame(
        {
            "age": df["age"].astype(float),
            "bmi": df["bmi"].astype(float),
            "children": df["children"].astype(float),
            "smoker_yes": (df["smoker"] == "yes").astype(float),
            "sex_male": (df["sex"] == "male").astype(float),
            "region_northwest": (df["region"] == "northwest").astype(float),
            "region_southeast": (df["region"] == "southeast").astype(float),
            "region_southwest": (df["region"] == "southwest").astype(float),
        },
        index=df.index,
    )
    return sm.add_constant(X[M2_PREDICTORS], has_constant="add")


def build_X_m2_pruned(df):
    X = pd.DataFrame(
        {
            "age": df["age"].astype(float),
            "bmi": df["bmi"].astype(float),
            "children": df["children"].astype(float),
            "smoker_yes": (df["smoker"] == "yes").astype(float),
        },
        index=df.index,
    )
    return sm.add_constant(X[M2_PRUNED_PREDICTORS], has_constant="add")


def build_X_m2_interaction(df):
    X = build_X_m2_pruned(df).drop(columns=["const"])
    X["bmi_smoker"] = X["bmi"] * X["smoker_yes"]
    return sm.add_constant(X[M2_INTERACTION_PREDICTORS], has_constant="add")


def build_X_m3(df):
    X = build_X_m2_interaction(df).drop(columns=["const"])
    X["age_sq"] = X["age"] ** 2
    return sm.add_constant(X[M3_PREDICTORS], has_constant="add")


def adjusted_r2(r2, n_obs, n_predictors):
    return float(1.0 - (1.0 - r2) * (n_obs - 1) / (n_obs - n_predictors - 1))


def compute_metrics(y_true, y_pred, n_predictors):
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_pred, dtype=float)
    r2 = float(r2_score(y_t, y_p))
    r2_a = adjusted_r2(r2, len(y_t), n_predictors)
    mae = float(mean_absolute_error(y_t, y_p))
    mse = float(mean_squared_error(y_t, y_p))
    rmse = float(np.sqrt(mse))
    return {"r2": r2, "r2_adj": r2_a, "mae": mae, "mse": mse, "rmse": rmse}


def cross_validate_ols(df_train, design_fn, n_splits=CV_FOLDS, random_state=RANDOM_STATE):
    X_all = design_fn(df_train)
    y_all = df_train[TARGET_COLUMN].astype(float)
    n_pred = int(X_all.shape[1] - 1)
    kf = KFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    folds = []
    for tr_pos, val_pos in kf.split(X_all):
        res_f = sm.OLS(y_all.iloc[tr_pos], X_all.iloc[tr_pos]).fit()
        y_hat = res_f.predict(X_all.iloc[val_pos])
        folds.append(compute_metrics(y_all.iloc[val_pos], y_hat, n_pred))
    summary = {"n_splits": n_splits, "random_state": random_state}
    for k in ("r2", "r2_adj", "mae", "mse", "rmse"):
        vals = np.array([f[k] for f in folds], dtype=float)
        summary[f"{k}_mean"] = float(vals.mean())
        summary[f"{k}_std"] = float(vals.std(ddof=1))
    return summary
"""
        )
    )

    cells.append(
        _code(
            r"""
# Estimação MQO (clássica e com Erro-Padrão Robusto HC3) e CV 5-fold no Conjunto de Treinamento
MODEL_SPECS = [
    ("M1", "Modelo Simples (M1)", build_X_m1),
    ("M2", "Modelo Múltiplo Padrão (M2)", build_X_m2),
    ("M3", "Modelo Múltiplo Alternativo (M3)", build_X_m3),
]

y_train = train_df[TARGET_COLUMN].astype(float)
fitted_models = {}
models_summary = {}

for model_id, model_name, design_fn in MODEL_SPECS:
    X_tr = design_fn(train_df)
    res_classic = sm.OLS(y_train, X_tr).fit()
    res_hc3 = res_classic.get_robustcov_results(cov_type="HC3")

    n_pred = int(X_tr.shape[1] - 1)
    tm = compute_metrics(y_train, res_classic.fittedvalues, n_pred)
    tm["aic"] = float(res_classic.aic)
    tm["bic"] = float(res_classic.bic)
    tm["residual_se"] = float(np.sqrt(res_classic.mse_resid))

    cv = cross_validate_ols(train_df, design_fn)

    # Tabela de coeficientes comparando inferência clássica vs. HC3
    ci_cl = np.asarray(res_classic.conf_int(alpha=ALPHA), dtype=float)
    ci_hc = np.asarray(res_hc3.conf_int(alpha=ALPHA), dtype=float)
    coefs_dict = {}
    coef_rows = []
    for i, col in enumerate(X_tr.columns):
        est = float(res_classic.params.iloc[i])
        se_c, t_c, p_c = float(res_classic.bse.iloc[i]), float(res_classic.tvalues.iloc[i]), float(res_classic.pvalues.iloc[i])
        se_h, t_h, p_h = float(np.asarray(res_hc3.bse)[i]), float(np.asarray(res_hc3.tvalues)[i]), float(np.asarray(res_hc3.pvalues)[i])
        sig_c, sig_h = bool(p_c < ALPHA), bool(p_h < ALPHA)
        coefs_dict[col] = {
            "estimate": est,
            "classic": {
                "se": se_c,
                "t_stat": t_c,
                "p_value": p_c,
                "ci_lower": float(ci_cl[i, 0]),
                "ci_upper": float(ci_cl[i, 1]),
                "significant_at_05": sig_c,
            },
            "hc3": {
                "se": se_h,
                "t_stat": t_h,
                "p_value": p_h,
                "ci_lower": float(ci_hc[i, 0]),
                "ci_upper": float(ci_hc[i, 1]),
                "significant_at_05": sig_h,
            },
            "significance_consistent_classic_vs_hc3": sig_c == sig_h,
        }
        coef_rows.append(
            {
                "Parâmetro": col,
                "Estimativa (USD)": est,
                "EP Clássico": se_c,
                "t Clássico": t_c,
                "p Clássico": p_c,
                "IC 95% Inf. (Cláss.)": float(ci_cl[i, 0]),
                "IC 95% Sup. (Cláss.)": float(ci_cl[i, 1]),
                "EP HC3": se_h,
                "t HC3": t_h,
                "p HC3": p_h,
                "Concordância (α=5%)": "Sim" if sig_c == sig_h else "Não",
            }
        )

    f_classic = float(np.asarray(res_classic.fvalue).squeeze())
    f_p_classic = float(np.asarray(res_classic.f_pvalue).squeeze())
    f_hc3 = float(np.asarray(res_hc3.fvalue).squeeze())
    f_p_hc3 = float(np.asarray(res_hc3.f_pvalue).squeeze())

    fitted_models[model_id] = {
        "name": model_name,
        "design_fn": design_fn,
        "X_train": X_tr,
        "n_predictors": n_pred,
        "result": res_classic,
        "result_hc3": res_hc3,
    }
    models_summary[model_id] = {
        "name": model_name,
        "n_predictors": n_pred,
        "coefficients": coefs_dict,
        "global_f_test": {
            "estatistica": f_classic,
            "p_valor": f_p_classic,
            "df_num": int(res_classic.df_model),
            "df_den": int(res_classic.df_resid),
            "hc3_f_stat": f_hc3,
            "hc3_p_value": f_p_hc3,
        },
        "train_metrics": tm,
        "cv_5fold": cv,
    }

    print(f"\n{'=' * 90}")
    print(f"{model_name} | Preditores (p = {n_pred}) | n_treino = {len(y_train)}")
    print(
        f"Teste F Global: F({int(res_classic.df_model)}, {int(res_classic.df_resid)}) = {f_classic:.2f} "
        f"({fmt_pvalue_ptbr(f_p_classic)}) | F_HC3 = {f_hc3:.2f} ({fmt_pvalue_ptbr(f_p_hc3)})"
    )
    print(
        f"Treino: R² = {tm['r2']:.4f} | R² aj. = {tm['r2_adj']:.4f} | RMSE = US$ {tm['rmse']:,.2f} | "
        f"AIC = {tm['aic']:,.2f} | BIC = {tm['bic']:,.2f}"
    )
    print(
        f"CV 5-fold (Treino): R² = {cv['r2_mean']:.4f} ± {cv['r2_std']:.4f} | "
        f"RMSE = US$ {cv['rmse_mean']:,.2f} ± US$ {cv['rmse_std']:,.2f}"
    )
    display(pd.DataFrame(coef_rows).set_index("Parâmetro"))
"""
        )
    )

    cells.append(
        _code(
            r"""
# Seleção passo a passo do Modelo Múltiplo Alternativo (M3) estritamente no Conjunto de Treinamento
candidate_specs = [
    ("M2_full", "M2 Completo (6 variáveis: age, bmi, children, smoker, sex, region)", build_X_m2),
    ("M2_pruned", "M2 Parcimonioso (sem sex e region, não significativos em α = 5%)", build_X_m2_pruned),
    ("M2_pruned_interaction", "M2 Parcimonioso + interação bmi × smoker", build_X_m2_interaction),
    ("M3_alternativo", "Modelo Múltiplo Alternativo (M3: age, bmi, children, smoker, bmi × smoker, age²)", build_X_m3),
]

m3_selection_candidates = []
for cid, label, fn in candidate_specs:
    X_c = fn(train_df)
    res_c = sm.OLS(y_train, X_c).fit()
    cv_c = cross_validate_ols(train_df, fn)
    m3_selection_candidates.append(
        {
            "id": cid,
            "label": label,
            "n_predictors": int(X_c.shape[1] - 1),
            "train_r2": float(res_c.rsquared),
            "train_r2_adj": float(res_c.rsquared_adj),
            "aic": float(res_c.aic),
            "bic": float(res_c.bic),
            "cv_r2_mean": cv_c["r2_mean"],
            "cv_r2_std": cv_c["r2_std"],
            "cv_mae_mean": cv_c["mae_mean"],
            "cv_rmse_mean": cv_c["rmse_mean"],
            "cv_rmse_std": cv_c["rmse_std"],
        }
    )

print("Tabela 4 — Seleção parcimoniosa de M3 orientada exclusivamente pelo Conjunto de Treinamento (AIC/BIC e CV 5-fold):")
display(pd.DataFrame(m3_selection_candidates).set_index("id"))

# Figura 4 — Reta ajustada do Modelo Simples (M1) com IC 95% no Conjunto de Treinamento
fig, ax = plt.subplots(figsize=(9.5, 5.6))
m1_res = fitted_models["M1"]["result"]
for status in ("no", "yes"):
    sub = train_df.loc[train_df["smoker"] == status]
    ax.scatter(
        sub["age"],
        sub["charges"],
        alpha=0.58,
        s=26,
        color=SMOKER_PALETTE[status],
        edgecolors="white",
        linewidth=0.35,
        label=f"{SMOKER_LABELS[status]} (n = {len(sub)})",
        zorder=3,
    )

age_grid = np.linspace(float(train_df["age"].min()), float(train_df["age"].max()), 200)
X_grid = sm.add_constant(pd.DataFrame({"age": age_grid}), has_constant="add")
pred_frame = m1_res.get_prediction(X_grid).summary_frame(alpha=ALPHA)

ax.plot(age_grid, pred_frame["mean"], color="#111827", linewidth=2.4, label="Reta ajustada MQO (M1)", zorder=5)
ax.fill_between(
    age_grid,
    pred_frame["mean_ci_lower"],
    pred_frame["mean_ci_upper"],
    color="#111827",
    alpha=0.16,
    label="IC 95% da média esperada",
    zorder=4,
)

b0 = models_summary["M1"]["coefficients"]["const"]["estimate"]
b1 = models_summary["M1"]["coefficients"]["age"]["estimate"]
r2_m1 = models_summary["M1"]["train_metrics"]["r2"]
rmse_m1 = models_summary["M1"]["train_metrics"]["rmse"]
p_age_m1 = models_summary["M1"]["coefficients"]["age"]["classic"]["p_value"]
ax.text(
    0.98,
    0.96,
    (
        f"ŷ = {fmt_ptbr(b0, 2)} + {fmt_ptbr(b1, 2)} · idade\n"
        f"R² (treino) = {fmt_ptbr(r2_m1, 4)}  |  RMSE = US$ {fmt_ptbr(rmse_m1, 2)}\n"
        f"Teste t (idade): {fmt_pvalue_ptbr(p_age_m1)}"
    ),
    transform=ax.transAxes,
    ha="right",
    va="top",
    fontsize=8.8,
    color="#111827",
    bbox={"facecolor": "white", "alpha": 0.92, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.45"},
    zorder=6,
)
ax.set_title("Modelo Simples (M1): Custo Médico Individual vs. Idade no Conjunto de Treinamento (n = 1.069)")
ax.set_xlabel("Idade do Beneficiário (anos)")
ax.set_ylabel("Custo Médico Individual (USD)")
ax.set_ylim(-1000, 68000)
ax.yaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))
ax.legend(frameon=True, facecolor="white", framealpha=0.92, loc="upper left")
fig.tight_layout()
plt.show()
"""
        )
    )

    cells.append(
        _md(
            r"""
### Interpretação Substantiva dos Três Modelos (Conjunto de Treinamento)

- **Modelo Simples (M1)**: apesar de estatisticamente significativo ($F(1, 1067) = 97{,}75$, $p < 0{,}001$; cada ano adicional de idade associa-se a **+US\$ 242,26**, IC 95%: [194,18; 290,34]), o modelo explica apenas **$R^2 = 8{,}39\%$** da variabilidade dos custos (RMSE de treino = US\$ 11.199,32). O gráfico mostra que a reta única corta o espaço entre duas faixas separadas pelo tabagismo.
- **Modelo Múltiplo Padrão (M2)**: a inclusão simultânea das 6 variáveis eleva o $R^2$ de treino para **72,99%** ($R^2_{\text{aj}} = 72{,}79\%$, RMSE = US\$ 6.081,11). Mantidas constantes as demais variáveis: ser fumante adiciona **+US\$ 23.077,76** ($p < 0{,}001$ tanto clássico quanto HC3), cada ano de idade adiciona **+US\$ 248,21**, cada ponto de IMC adiciona **+US\$ 318,70** e cada dependente adiciona **+US\$ 533,01**. Em contrapartida, `sex_male` ($p = 0{,}787$) e todas as dummies de `region` ($p \ge 0{,}125$) **não são estatisticamente significativas** em nenhum estimador (clássico ou HC3), confirmando **$H_4$**.
- **Seleção e Interpretação do Modelo Múltiplo Alternativo (M3)**:
  - Remover `sex` e `region` (`M2_pruned`) reduz AIC/BIC e melhora o RMSE em CV 5-fold (de US\$ 6.123,65 para US\$ 6.112,29).
  - Adicionar a interação `bmi × smoker` (`M2_pruned_interaction`) provoca um salto expressivo: o RMSE em CV cai mais de **US\$ 1.150** (para US\$ 4.952,87) e o $R^2$ de CV sobe de 0,7239 para 0,8181.
  - Por fim, incluir o termo quadrático `age²` (`M3_alternativo`) reduz adicionalmente AIC (21.201,66), BIC (21.236,49) e RMSE em CV 5-fold (**US\$ 4.913,00 ± US\$ 115,04**), atingindo $R^2_{\text{treino}} = 82{,}67\%$.
  - **Interpretação da interação e do termo quadrático**: pelo *princípio da hierarquia marginal*, os efeitos principais `age` e `bmi` são mantidos no modelo e interpretados em conjunto com seus termos de ordem superior. Entre não fumantes (`smoker_yes = 0`), o efeito do IMC é praticamente nulo ($-3{,}95$ USD por ponto, $p = 0{,}888$); entre fumantes (`smoker_yes = 1`), cada ponto adicional de IMC eleva o custo em **US\$ 1.451,69** ($-3{,}95 + 1.455{,}64$, $p_{\text{interação}} < 0{,}001$ clássico e HC3). O coeficiente positivo e significativo de `age²` ($+4{,}3130$, $p < 0{,}001$) revela aceleração convexa do custo com o envelhecimento (efeito marginal $\frac{\partial \hat{y}}{\partial \text{age}} = -82{,}32 + 8{,}626 \cdot \text{age}$, positivo em toda a faixa adulta de 18 a 64 anos).
"""
        )
    )

    # =========================================================================
    # SEÇÃO 5: BATERIA COMPLETA DOS 6 DIAGNÓSTICOS ESTATÍSTICOS
    # =========================================================================
    cells.append(
        _md(
            r"""
## 5. Bateria Completa dos 6 Diagnósticos Estatísticos (Conjunto de Treinamento)

Avaliamos sistematicamente os pressupostos clássicos da regressão linear por MQO para **M1**, **M2** e **M3** estritamente no **Conjunto de Treinamento** ($n = 1.069$):

1. **Linearidade / Forma funcional**: inspeção gráfica de Resíduos vs. Valores Ajustados com curva suavizada LOWESS e correlações residuais.
2. **Normalidade dos resíduos**: gráficos Q-Q de resíduos padronizados + teste formal de **Shapiro-Wilk**.
3. **Homocedasticidade**: teste formal de **Breusch-Pagan** ($LM$ e $F$) + verificação de robustez inferencial via **Erro-Padrão Robusto (HC3)**.
4. **Multicolinearidade**: **Fator de Inflação da Variância (VIF)** bruto para M2 e M3, acrescido do **VIF centrado nas médias do Conjunto de Treinamento** para M3 (distinguindo colinearidade algébrica estrutural de colinearidade substantiva).
5. **Independência dos resíduos**: estatística de **Durbin-Watson** ($DW$) combinada à análise do delineamento transversal.
6. **Observações influentes**: **Distância de Cook ($D_i$)** com limiar exploratório $4/n$ e limiar crítico $D_i > 1{,}0$.

Para cada teste diagnóstico reportamos explicitamente os **8 elementos obrigatórios**: (1) Objetivo, (2) $H_0$, (3) $H_1$ (ou critério), (4) Estatística calculada, (5) $p$-valor (ou faixa de referência), (6) Nível $\alpha = 0{,}05$, (7) Decisão estatística e (8) Interpretação substantiva e limitações.
"""
        )
    )

    cells.append(
        _code(
            r"""
# Execução dos 6 diagnósticos estatísticos estritamente no Conjunto de Treinamento
def compute_vif_dict(X):
    vals = X.values.astype(float)
    return {
        col: float(variance_inflation_factor(vals, idx))
        for idx, col in enumerate(X.columns)
        if col != "const"
    }


def compute_m3_centered_vif(df_train):
    age = df_train["age"].astype(float)
    bmi = df_train["bmi"].astype(float)
    children = df_train["children"].astype(float)
    smoker_yes = (df_train["smoker"] == "yes").astype(float)
    age_c = age - float(age.mean())
    bmi_c = bmi - float(bmi.mean())
    X_c = sm.add_constant(
        pd.DataFrame(
            {
                "age_c": age_c,
                "bmi_c": bmi_c,
                "children": children,
                "smoker_yes": smoker_yes,
                "bmi_c_smoker": bmi_c * smoker_yes,
                "age_c_sq": age_c ** 2,
            },
            index=df_train.index,
        ),
        has_constant="add",
    )
    return compute_vif_dict(X_c)


diagnostics_summary = {}
diag_arrays = {}
diag_table_rows = []

for model_id in ("M1", "M2", "M3"):
    art = fitted_models[model_id]
    res = art["result"]
    X_tr = art["X_train"]

    fitted = np.asarray(res.fittedvalues, dtype=float)
    residuals = np.asarray(res.resid, dtype=float)
    influence = res.get_influence()
    std_resid = np.asarray(influence.resid_studentized_internal, dtype=float)
    cooks_d, _ = influence.cooks_distance
    cooks_d = np.asarray(cooks_d, dtype=float)

    # 1. Linearidade
    corr_f_abs_r = float(np.corrcoef(fitted, np.abs(residuals))[0, 1])

    # 2. Normalidade (Shapiro-Wilk)
    sw_w, sw_p = stats.shapiro(residuals)
    skew_r = float(stats.skew(residuals))
    kurt_r = float(stats.kurtosis(residuals))

    # 3. Homocedasticidade (Breusch-Pagan) + concordância HC3
    bp_lm, bp_p, bp_f, bp_fp = het_breuschpagan(residuals, X_tr.values)
    coefs = models_summary[model_id]["coefficients"]
    concordant = sum(1 for c in coefs.values() if c["significance_consistent_classic_vs_hc3"])
    hc3_rate = concordant / len(coefs)

    # 4. Multicolinearidade (VIF)
    if model_id == "M1":
        vif_raw, max_vif = {}, None
        vif_centered, max_vif_centered = None, None
    elif model_id == "M2":
        vif_raw = compute_vif_dict(X_tr)
        max_vif = max(vif_raw.values())
        vif_centered, max_vif_centered = None, None
    else:
        vif_raw = compute_vif_dict(X_tr)
        max_vif = max(vif_raw.values())
        vif_centered = compute_m3_centered_vif(train_df)
        max_vif_centered = max(vif_centered.values())

    # 5. Independência (Durbin-Watson)
    dw_stat = float(durbin_watson(residuals))

    # 6. Observações influentes (Distância de Cook)
    n_tr = len(cooks_d)
    thr_4n = 4.0 / n_tr
    above_4n = int(np.sum(cooks_d > thr_4n))
    above_1 = int(np.sum(cooks_d > 1.0))
    max_cook = float(np.max(cooks_d))

    top5_pos = np.argsort(cooks_d)[::-1][:5]
    top5_list = [
        {
            "beneficiary_index": int(train_df.index[pos]),
            "cooks_d": float(cooks_d[pos]),
            "age": int(train_df.iloc[pos]["age"]),
            "bmi": float(train_df.iloc[pos]["bmi"]),
            "smoker": str(train_df.iloc[pos]["smoker"]),
            "charges": float(train_df.iloc[pos]["charges"]),
            "predicted": float(fitted[pos]),
            "residual": float(residuals[pos]),
        }
        for pos in top5_pos
    ]

    diagnostics_summary[model_id] = {
        "linearidade": {"corr_fitted_abs_resid": corr_f_abs_r},
        "normalidade": {
            "estatistica": float(sw_w),
            "p_valor": float(sw_p),
            "residual_skewness": skew_r,
            "residual_excess_kurtosis": kurt_r,
        },
        "homocedasticidade": {
            "estatistica": float(bp_lm),
            "p_valor": float(bp_p),
            "f_stat": float(bp_f),
            "f_p_value": float(bp_fp),
            "hc3_concordance_rate": float(hc3_rate),
        },
        "multicolinearidade": {
            "vif_by_predictor": vif_raw,
            "max_vif": max_vif,
            "vif_centered_by_predictor": vif_centered,
            "max_vif_centered": max_vif_centered,
        },
        "independencia": {"estatistica": dw_stat},
        "observacoes_influentes": {
            "threshold_4_over_n": thr_4n,
            "count_above_4_over_n": above_4n,
            "pct_above_4_over_n": (above_4n / n_tr) * 100.0,
            "count_above_1": above_1,
            "max_cooks_d": max_cook,
            "top_5_influential": top5_list,
        },
    }
    diag_arrays[model_id] = {
        "fitted": fitted,
        "residuals": residuals,
        "std_residuals": std_resid,
        "cooks_d": cooks_d,
    }
    diag_table_rows.append(
        {
            "Modelo": model_id,
            "Shapiro-Wilk (W)": float(sw_w),
            "Shapiro p-valor": float(sw_p),
            "Breusch-Pagan (LM)": float(bp_lm),
            "BP p-valor": float(bp_p),
            "VIF Máx. Bruto": max_vif,
            "VIF Máx. Centrado": max_vif_centered,
            "Durbin-Watson": dw_stat,
            "Cook Máx. (D)": max_cook,
            "Cook > 4/n": above_4n,
            "Cook > 1,0": above_1,
            "Concordância HC3": f"{concordant}/{len(coefs)} ({hc3_rate*100:.0f}%)",
        }
    )

print("Tabela 5 — Síntese quantitativa dos 6 diagnósticos estatísticos no Conjunto de Treinamento (n = 1.069):")
display(pd.DataFrame(diag_table_rows).set_index("Modelo"))

print("\nDetalhamento de VIF — Modelo M2 (bruto):")
display(pd.Series(diagnostics_summary["M2"]["multicolinearidade"]["vif_by_predictor"], name="VIF (M2)").to_frame())

print("\nDetalhamento de VIF — Modelo M3 (bruto vs. centrado nas médias do Conjunto de Treinamento):")
m3_vif_df = pd.DataFrame(
    {
        "Preditor Bruto": list(diagnostics_summary["M3"]["multicolinearidade"]["vif_by_predictor"].keys()),
        "VIF Bruto (M3)": list(diagnostics_summary["M3"]["multicolinearidade"]["vif_by_predictor"].values()),
        "Preditor Centrado": list(diagnostics_summary["M3"]["multicolinearidade"]["vif_centered_by_predictor"].keys()),
        "VIF Centrado (M3)": list(diagnostics_summary["M3"]["multicolinearidade"]["vif_centered_by_predictor"].values()),
    }
)
display(m3_vif_df)

print("\nTop 5 Beneficiários com maior Distância de Cook no Modelo M3 (limiar crítico D > 1,0):")
display(pd.DataFrame(diagnostics_summary["M3"]["observacoes_influentes"]["top_5_influential"]))
"""
        )
    )

    cells.append(
        _code(
            r"""
# Figura 5 — Diagnóstico de Linearidade e Homocedasticidade: Resíduos vs. Valores Ajustados
fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.8), sharey=True)
smoker_train = train_df["smoker"].to_numpy()
panel_titles = {
    "M1": "M1 — Modelo Simples (age)",
    "M2": "M2 — Modelo Múltiplo Padrão",
    "M3": "M3 — Modelo Múltiplo Alternativo",
}

for idx, (ax, model_id) in enumerate(zip(axes, ("M1", "M2", "M3"))):
    fitted = diag_arrays[model_id]["fitted"]
    resid = diag_arrays[model_id]["residuals"]
    bp = diagnostics_summary[model_id]["homocedasticidade"]

    for status in ("no", "yes"):
        mask = smoker_train == status
        ax.scatter(
            fitted[mask],
            resid[mask],
            alpha=0.52,
            s=18,
            color=SMOKER_PALETTE[status],
            edgecolors="white",
            linewidth=0.25,
            label=SMOKER_LABELS[status] if idx == 0 else None,
        )
    ax.axhline(0.0, color="#111827", linestyle="--", linewidth=1.2, alpha=0.85)
    smooth = lowess(resid, fitted, frac=0.35, return_sorted=True)
    ax.plot(smooth[:, 0], smooth[:, 1], color="#111827", linewidth=2.0, label="Tendência LOWESS" if idx == 0 else None)

    ax.set_title(panel_titles[model_id])
    ax.set_xlabel("Valores Ajustados — ŷ (USD)")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))
    ax.text(
        0.97,
        0.95,
        f"Breusch-Pagan:\nLM = {fmt_ptbr(bp['estatistica'], 2)}\n{fmt_pvalue_ptbr(bp['p_valor'])}",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8.2,
        bbox={"facecolor": "white", "alpha": 0.92, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.35"},
    )

axes[0].set_ylabel("Resíduos — y − ŷ (USD)")
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.92), ncol=3, frameon=True, facecolor="white")
fig.suptitle("Diagnóstico de Linearidade e Homocedasticidade: Resíduos vs. Ajustados (Treino, n = 1.069)", y=0.985)
fig.tight_layout(rect=(0, 0, 1, 0.86))
plt.show()

# Figura 6 — Diagnóstico de Normalidade: Gráficos Q-Q dos Resíduos Padronizados
fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.6), sharey=True)
for ax, model_id in zip(axes, ("M1", "M2", "M3")):
    std_res = diag_arrays[model_id]["std_residuals"]
    norm = diagnostics_summary[model_id]["normalidade"]
    (theo_q, ord_res), _ = stats.probplot(std_res, dist="norm", fit=True)
    ax.scatter(theo_q, ord_res, alpha=0.58, s=18, color=PRIMARY_BLUE, edgecolors="white", linewidth=0.25)
    lmin, lmax = float(min(theo_q.min(), -3.2)), float(max(theo_q.max(), 3.2))
    ax.plot([lmin, lmax], [lmin, lmax], color=ACCENT_CORAL, linestyle="--", linewidth=1.8)
    ax.text(
        0.04,
        0.95,
        (
            f"Shapiro-Wilk:\nW = {fmt_ptbr(norm['estatistica'], 4)}\n"
            f"{fmt_pvalue_ptbr(norm['p_valor'])}\nAssimetria = {fmt_ptbr(norm['residual_skewness'], 2)}"
        ),
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=8.2,
        bbox={"facecolor": "white", "alpha": 0.90, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.35"},
    )
    ax.set_title(panel_titles[model_id])
    ax.set_xlabel("Quantis Teóricos — N(0, 1)")

axes[0].set_ylabel("Resíduos Padronizados Observados")
fig.suptitle("Diagnóstico de Normalidade dos Resíduos: Gráficos Q-Q (Treino, n = 1.069)", y=0.98)
fig.tight_layout(rect=(0, 0, 1, 0.93))
plt.show()

# Figura 7 — Diagnóstico de Observações Influentes: Distância de Cook
fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.7))
for ax, model_id in zip(axes, ("M1", "M2", "M3")):
    cooks_d = diag_arrays[model_id]["cooks_d"]
    cook = diagnostics_summary[model_id]["observacoes_influentes"]
    thr = cook["threshold_4_over_n"]
    positions = np.arange(len(cooks_d))
    above = cooks_d > thr

    ax.vlines(positions[~above], 0, cooks_d[~above], color=PRIMARY_BLUE, alpha=0.55, linewidth=0.8)
    ax.vlines(positions[above], 0, cooks_d[above], color=ACCENT_CORAL, alpha=0.85, linewidth=1.1)
    ax.scatter(positions[above], cooks_d[above], color=ACCENT_CORAL, s=14, zorder=4)
    ax.axhline(thr, color=NEUTRAL_SLATE, linestyle="--", linewidth=1.3, label=f"4/n = {fmt_ptbr(thr, 5)}")
    ax.set_ylim(0, max(float(cooks_d.max()) * 1.42, thr * 2.5))
    ax.text(
        0.03,
        0.95,
        f"D > 4/n: {cook['count_above_4_over_n']} ({fmt_ptbr(cook['pct_above_4_over_n'], 1)}%)\nD > 1,0: {cook['count_above_1']} obs.\nMáx. D: {fmt_ptbr(cook['max_cooks_d'], 4)}",
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=8.2,
        bbox={"facecolor": "white", "alpha": 0.90, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.35"},
    )
    ax.set_title(panel_titles[model_id])
    ax.set_xlabel("Observação no Conjunto de Treinamento")
    ax.legend(frameon=True, facecolor="white", loc="upper right", fontsize=8.0)

axes[0].set_ylabel("Distância de Cook (Dᵢ)")
fig.suptitle("Diagnóstico de Observações Influentes: Distância de Cook (Treino, n = 1.069)", y=0.98)
fig.tight_layout(rect=(0, 0, 1, 0.93))
plt.show()
"""
        )
    )

    cells.append(
        _md(
            r"""
### Quadro Completo dos 8 Itens por Teste Diagnóstico (Conjunto de Treinamento, $n = 1.069$, $\alpha = 0{,}05$)

| Diagnóstico | 1. Objetivo | 2. $H_0$ | 3. $H_1$ / Critério | 4–5. Estatística e $p$-valor (M1 / M2 / M3) | 6–7. $\alpha$ e Decisão Estatística | 8. Interpretação Substantiva e Limitações |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Linearidade (Resíduos vs. Ajustados + LOWESS)** | Verificar adequação da forma funcional e ausência de padrão sistemático nos resíduos. | Esperança condicional dos resíduos nula em toda a faixa de $\hat{y}$ ($E[\varepsilon \mid X] = 0$). | Presença de curvatura, separação em bandas ou padrão sistemático na curva LOWESS. | Corr($\hat{y}, |e|$): M1 = $-0{,}0527$; M2 = $0{,}4837$; **M3 = $0{,}1590$**. | Inspeção qualitativa + LOWESS: M1 e M2 exibem forte erro de especificação; **M3 elimina o padrão estrutural**. | M1 separa-se em duas faixas (omissão de `smoker`); M2 exibe leque/curvatura (omissão de `bmi × smoker`); M3 centraliza os resíduos ao redor de zero, mantendo apenas cauda positiva esporádica. *Limitação*: análise gráfica é qualitativa, sendo complementada por Breusch-Pagan e CV. |
| **2. Normalidade (Shapiro-Wilk + Q-Q Plot)** | Testar se os resíduos seguem distribuição normal. | Os resíduos provêm de população normal. | Os resíduos não seguem distribuição normal. | M1: $W = 0{,}6622$ ($p < 0{,}001$); M2: $W = 0{,}8830$ ($p < 0{,}001$); **M3: $W = 0{,}6231$ ($p < 0{,}001$)**. | $\alpha = 0{,}05$: **rejeita-se $H_0$** nos três modelos. | Reflete a cauda superior pesada de despesas médicas atípicas elevadas. Com $n = 1.069$, o Teorema Central do Limite assegura validade assintótica dos estimadores MQO e testes $t/F$ (reforçados por HC3). *Limitação*: Shapiro-Wilk tem altíssimo poder em amostras grandes e intervalos de predição individuais sob normalidade subestimam a cauda direita. |
| **3. Homocedasticidade (Breusch-Pagan + HC3)** | Verificar se a variância dos erros é constante em função dos preditores. | Homocedasticidade: $\text{Var}(\varepsilon_i \mid X_i) = \sigma^2$. | Heterocedasticidade: variância varia linearmente com os regressores. | M1: $LM = 0{,}64$ ($p = 0{,}4222$); **M2: $LM = 86{,}49$ ($p < 0{,}001$)**; **M3: $LM = 5{,}22$ ($p = 0{,}5157$)**. | $\alpha = 0{,}05$: **rejeita-se $H_0$ em M2**; não se rejeita em M1 (variância bimodal uniforme) nem em **M3**. | A inclusão de `bmi × smoker` e `age²` reduziu drasticamente a estatística $LM$ (de 86,49 em M2 para 5,22 em M3), eliminando a heterocedasticidade linear detectável. A verificação com **Erro-Padrão Robusto (HC3)** confirmou **100% de concordância** na significância dos parâmetros em M1 (2/2), M2 (9/9) e M3 (7/7). *Limitação*: Breusch-Pagan testa apenas dependência linear da variância e é sensível a caudas pesadas. |
| **4. Multicolinearidade (VIF bruto e centrado)** | Quantificar inflação da variância dos coeficientes por colinearidade entre preditores. | Ausência de colinearidade problemática ($\text{VIF} < 5$). | Atenção moderada ($\text{VIF} > 5$) ou severa ($\text{VIF} > 10$). | M1: N/A ($p=1$); M2: máx. = **1,68**; M3: bruto máx. = 47,77; **centrado máx. = 1,28**. | Limiares 5 e 10: **ausência de multicolinearidade real** em M2 e M3. | Em M2 todos os VIFs ficam entre 1,00 e 1,68. Em M3, o VIF bruto elevado em `age`/`age²` e `smoker`/`bmi_smoker` é puramente estrutural/algébrico; ao centrar `age` e `bmi` na média do treino, todos os VIFs caem para $[1{,}00;\ 1{,}28]$. *Limitação*: coeficientes de efeitos principais não centrados não devem ser interpretados isoladamente dos termos de ordem superior. |
| **5. Independência (Durbin-Watson)** | Avaliar ausência de autocorrelação serial de 1ª ordem nos resíduos. | Não há autocorrelação de 1ª ordem ($\rho_1 = 0$). | Existe autocorrelação ($\rho_1 \neq 0$); referência $DW \in [1{,}5;\ 2{,}5]$. | M1: $DW = 1{,}8978$; M2: $DW = 1{,}9664$; **M3: $DW = 2{,}0088$**. | $\alpha = 0{,}05$: todos na faixa $[1{,}5;\ 2{,}5]$ (próximos de 2,0); compatível com não rejeição de $H_0$. | Não há dependência serial entre observações adjacentes. Como a base é transversal (corte transversal de Beneficiários), a independência decorre primordialmente do delineamento amostral. *Limitação*: em dados transversais, $DW$ depende da ordenação das linhas e não captura eventual agrupamento familiar não registrado. |
| **6. Observações Influentes (Distância de Cook)** | Identificar Beneficiários com alta influência combinada (alavancagem + resíduo) sobre os coeficientes. | Nenhuma observação exerce influência severa sobre o ajuste. | Limiar exploratório $4/n = 0{,}00374$; limiar crítico $D_i > 1{,}0$. | Máx. $D_i$: M1 = 0,0145 (81 $> 4/n$); M2 = 0,0260 (67 $> 4/n$); **M3 = 0,1075** (70 $> 4/n$); **$D_i > 1{,}0$: 0 em todos**. | Nenhum registro ultrapassa $D_i > 1{,}0$; observações legítimas preservadas. | Nenhum Beneficiário isolado distorce os parâmetros estimados ($D_{\text{máx}} = 0{,}1075 \ll 1{,}0$). Os casos no topo da Distância de Cook são custos médicos reais extremos (ex.: Beneficiário `#1046`, 22 anos, fumante, IMC 52,58). *Limitação*: o limiar $4/n$ é conservador em $n = 1.069$, sinalizando 6%–8% mesmo em amostras limpas. |
"""
        )
    )

    # =========================================================================
    # SEÇÃO 6: AVALIAÇÃO ÚNICA NO CONJUNTO DE TESTE E COMPARAÇÃO FINAL
    # =========================================================================
    cells.append(
        _md(
            r"""
## 6. Avaliação Preditiva Final no Conjunto de Teste e Tabela Comparativa

Com todas as especificações, coeficientes e diagnósticos finalizados exclusivamente no **Conjunto de Treinamento**, abrimos o **Conjunto de Teste** ($n = 268$ **Beneficiários**) **uma única vez** para mensurar a capacidade de generalização dos modelos **M1**, **M2** e **M3** na mesma escala original em dólares americanos (**USD**), por meio de $R^2$, $R^2$ ajustado, **MAE**, **MSE** e **RMSE**.
"""
        )
    )

    cells.append(
        _code(
            r"""
# Avaliação final única no Conjunto de Teste (n = 268)
y_test = test_df[TARGET_COLUMN].astype(float)
test_metrics_by_model = {}
test_predictions = {}
comparison_rows = []

for model_id in ("M1", "M2", "M3"):
    art = fitted_models[model_id]
    X_test = art["design_fn"](test_df)
    y_pred = np.asarray(art["result"].predict(X_test), dtype=float)
    n_pred = art["n_predictors"]

    t_metrics = compute_metrics(y_test, y_pred, n_pred)
    test_metrics_by_model[model_id] = t_metrics
    test_predictions[model_id] = y_pred

    tm = models_summary[model_id]["train_metrics"]
    cv = models_summary[model_id]["cv_5fold"]
    comparison_rows.append(
        {
            "Modelo": art["name"],
            "p": n_pred,
            "Treino R²": tm["r2"],
            "Treino R² aj.": tm["r2_adj"],
            "Treino RMSE (USD)": tm["rmse"],
            "CV 5-fold R²": cv["r2_mean"],
            "CV 5-fold RMSE (USD)": cv["rmse_mean"],
            "Teste R²": t_metrics["r2"],
            "Teste R² aj.": t_metrics["r2_adj"],
            "Teste MAE (USD)": t_metrics["mae"],
            "Teste MSE (USD²)": t_metrics["mse"],
            "Teste RMSE (USD)": t_metrics["rmse"],
        }
    )

best_model_by_rmse = min(test_metrics_by_model, key=lambda k: test_metrics_by_model[k]["rmse"])
best_model_by_r2 = max(test_metrics_by_model, key=lambda k: test_metrics_by_model[k]["r2"])
rmse_red_vs_m1_pct = ((test_metrics_by_model["M1"]["rmse"] - test_metrics_by_model["M3"]["rmse"]) / test_metrics_by_model["M1"]["rmse"]) * 100.0
rmse_red_vs_m2_pct = ((test_metrics_by_model["M2"]["rmse"] - test_metrics_by_model["M3"]["rmse"]) / test_metrics_by_model["M2"]["rmse"]) * 100.0

print("Tabela 6 — Comparação final dos modelos (Treino, CV 5-fold e Conjunto de Teste, n_teste = 268):")
display(pd.DataFrame(comparison_rows).set_index("Modelo"))
print(f"\nMelhor modelo no Conjunto de Teste (RMSE e R²): {best_model_by_rmse}")
print(f"Redução percentual de RMSE (M3 vs. M1): {rmse_red_vs_m1_pct:.2f}%")
print(f"Redução percentual de RMSE (M3 vs. M2): {rmse_red_vs_m2_pct:.2f}%")
"""
        )
    )

    cells.append(
        _code(
            r"""
# Figura 8 — Avaliação Preditiva Comparativa no Conjunto de Teste e Generalização (Treino vs. CV vs. Teste)
fig = plt.figure(figsize=(14.0, 8.8))
gs = fig.add_gridspec(2, 6, height_ratios=[1.08, 1.0], hspace=0.38, wspace=0.45)

ax_scatters = [fig.add_subplot(gs[0, 0:2]), fig.add_subplot(gs[0, 2:4]), fig.add_subplot(gs[0, 4:6])]
ax_rmse = fig.add_subplot(gs[1, 0:3])
ax_r2 = fig.add_subplot(gs[1, 3:6])

y_test_arr = y_test.to_numpy(dtype=float)
smoker_test = test_df["smoker"].to_numpy()
max_val = max(float(y_test_arr.max()), max(float(p.max()) for p in test_predictions.values())) * 1.05
scatter_titles = {"M1": "M1 — Simples (Teste)", "M2": "M2 — Múltiplo Padrão (Teste)", "M3": "M3 — Alternativo (Teste)"}

for idx, (ax, model_id) in enumerate(zip(ax_scatters, ("M1", "M2", "M3"))):
    y_pred = test_predictions[model_id]
    tm_t = test_metrics_by_model[model_id]
    for status in ("no", "yes"):
        mask = smoker_test == status
        ax.scatter(
            y_test_arr[mask],
            y_pred[mask],
            alpha=0.65,
            s=22,
            color=SMOKER_PALETTE[status],
            edgecolors="white",
            linewidth=0.3,
            label=SMOKER_LABELS[status] if idx == 0 else None,
        )
    ax.plot([0, max_val], [0, max_val], color="#111827", linestyle="--", linewidth=1.4, label="Ideal (y = ŷ)" if idx == 0 else None)
    ax.set_xlim(-1500, max_val)
    ax.set_ylim(-5000, max_val)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))
    ax.set_title(scatter_titles[model_id])
    ax.set_xlabel("Valor Observado — y (USD)")
    if idx == 0:
        ax.set_ylabel("Valor Previsto — ŷ (USD)")
    ax.text(
        0.04,
        0.95,
        f"R² = {fmt_ptbr(tm_t['r2'], 4)}\nR² aj. = {fmt_ptbr(tm_t['r2_adj'], 4)}\nRMSE = US$ {fmt_ptbr(tm_t['rmse'], 0)}",
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=8.3,
        bbox={"facecolor": "white", "alpha": 0.92, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.35"},
    )

handles, labels = ax_scatters[0].get_legend_handles_labels()
ax_scatters[1].legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.24), ncol=3, frameon=True, facecolor="white")

model_labels = ["M1\n(Simples)", "M2\n(Múltiplo Padrão)", "M3\n(Alternativo)"]
x = np.arange(len(model_labels))
width = 0.25

train_rmse = [models_summary[m]["train_metrics"]["rmse"] for m in ("M1", "M2", "M3")]
cv_rmse = [models_summary[m]["cv_5fold"]["rmse_mean"] for m in ("M1", "M2", "M3")]
cv_rmse_std = [models_summary[m]["cv_5fold"]["rmse_std"] for m in ("M1", "M2", "M3")]
test_rmse = [test_metrics_by_model[m]["rmse"] for m in ("M1", "M2", "M3")]

b1 = ax_rmse.bar(x - width, train_rmse, width, label="Treino (n = 1.069)", color=PRIMARY_BLUE, alpha=0.88)
b2 = ax_rmse.bar(x, cv_rmse, width, yerr=cv_rmse_std, capsize=3.5, label="CV 5-fold (Treino ± DP)", color=SECONDARY_TEAL, alpha=0.88)
b3 = ax_rmse.bar(x + width, test_rmse, width, label="Teste (n = 268)", color=ACCENT_CORAL, alpha=0.90)
for bars, yerrs in [(b1, None), (b2, cv_rmse_std), (b3, None)]:
    for i, bar in enumerate(bars):
        val = bar.get_height()
        offset = (yerrs[i] if yerrs is not None else 0.0) + 280.0
        ax_rmse.text(bar.get_x() + bar.get_width() / 2, val + offset, f"${val/1000:.2f}k", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=NEUTRAL_SLATE)
ax_rmse.set_title("Comparação de Erro Preditivo — RMSE (USD, menor é melhor)")
ax_rmse.set_xticks(x)
ax_rmse.set_xticklabels(model_labels)
ax_rmse.set_ylabel("RMSE (USD)")
ax_rmse.set_ylim(0, max(max(train_rmse), max(cv_rmse), max(test_rmse)) * 1.24)
ax_rmse.yaxis.set_major_formatter(mtick.FuncFormatter(usd_formatter))
ax_rmse.legend(frameon=True, facecolor="white", loc="upper right", fontsize=8.3)

train_r2 = [models_summary[m]["train_metrics"]["r2"] for m in ("M1", "M2", "M3")]
cv_r2 = [models_summary[m]["cv_5fold"]["r2_mean"] for m in ("M1", "M2", "M3")]
cv_r2_std = [models_summary[m]["cv_5fold"]["r2_std"] for m in ("M1", "M2", "M3")]
test_r2 = [test_metrics_by_model[m]["r2"] for m in ("M1", "M2", "M3")]

r1 = ax_r2.bar(x - width, train_r2, width, label="Treino (n = 1.069)", color=PRIMARY_BLUE, alpha=0.88)
r2_b = ax_r2.bar(x, cv_r2, width, yerr=cv_r2_std, capsize=3.5, label="CV 5-fold (Treino ± DP)", color=SECONDARY_TEAL, alpha=0.88)
r3 = ax_r2.bar(x + width, test_r2, width, label="Teste (n = 268)", color=ACCENT_CORAL, alpha=0.90)
for bars, yerrs in [(r1, None), (r2_b, cv_r2_std), (r3, None)]:
    for i, bar in enumerate(bars):
        val = bar.get_height()
        offset = (yerrs[i] if yerrs is not None else 0.0) + 0.022
        ax_r2.text(bar.get_x() + bar.get_width() / 2, val + offset, fmt_ptbr(val, 3), ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=NEUTRAL_SLATE)
ax_r2.set_title("Comparação de Capacidade Explicativa — R² (maior é melhor)")
ax_r2.set_xticks(x)
ax_r2.set_xticklabels(model_labels)
ax_r2.set_ylabel("Coeficiente de Determinação (R²)")
ax_r2.set_ylim(0, 1.06)
ax_r2.legend(frameon=True, facecolor="white", loc="upper left", fontsize=8.3)

fig.suptitle("Avaliação Preditiva Comparativa no Conjunto de Teste (n = 268) e Generalização (Treino vs. CV vs. Teste)", y=0.985)
fig.subplots_adjust(top=0.88, bottom=0.07, left=0.06, right=0.98)
plt.show()
"""
        )
    )

    # =========================================================================
    # SEÇÃO 7: DISCUSSÃO CRÍTICA, LIMITAÇÕES, CONCLUSÃO E AUDITORIA DE PARIDADE
    # =========================================================================
    cells.append(
        _md(
            r"""
## 7. Discussão Crítica, Limitações e Conclusão

### 7.1 Síntese das Evidências frente às Hipóteses

1. **$H_1$ confirmada**: a idade tem associação positiva e altamente significativa com o **Custo Médico Individual**, mas isoladamente (**Modelo Simples M1**) explica menos de 10% da variância no **Conjunto de Teste** ($R^2 = 0{,}0951$; RMSE = US\$ 12.894,78), sendo claramente insuficiente para precificação ou previsão.
2. **$H_2$ confirmada**: incorporar as seis variáveis explicativas no **Modelo Múltiplo Padrão (M2)** eleva o $R^2$ de teste para **0,8069** e reduz o RMSE para **US\$ 5.956,34**, impulsionado pelo efeito dominante do tabagismo (+US\$ 23.077,76 no treino).
3. **$H_3$ confirmada**: a especificação parcimoniosa do **Modelo Múltiplo Alternativo (M3)** — mantendo `charges` em USD e incorporando `bmi × smoker` e `age²` — supera M1 e M2 em **todos** os critérios simultaneamente: no **Conjunto de Teste**, atinge **$R^2 = 0{,}8826$**, **$R^2_{\text{aj}} = 0{,}8799$**, **MAE = US\$ 2.883,52** e **RMSE = US\$ 4.644,67**, uma redução de **63,98%** no RMSE frente a M1 e de **22,02%** frente a M2, sem sinais de sobreajuste (o desempenho em teste acompanha de perto o treino e a validação cruzada 5-fold) e eliminando a heterocedasticidade linear detectada em M2 ($LM$ cai de 86,49 para 5,22, $p = 0{,}5157$).
4. **$H_4$ confirmada**: `sex` e `region` mostraram-se estatisticamente não significativos em M2 ($p \ge 0{,}125$ tanto no MQO clássico quanto com **Erro-Padrão Robusto HC3**), e sua exclusão produziu um modelo mais parcimonioso (6 parâmetros angulares em M3 contra 8 em M2) e mais preciso.

### 7.2 Limitações e Recomendações para Estudos Futuros

- **Cauda superior não normal e variáveis clínicas omitidas**: mesmo em **M3**, há resíduos positivos elevados concentrados na cauda direita (Shapiro-Wilk $W = 0{,}6231$, $p < 0{,}001$). Isso indica que eventos médicos agudos ou doenças crônicas não registradas na base (comorbidades, internações prévias, histórico cirúrgico, tipo de cobertura/franquia) explicam a parcela remanescente (~12%–17%) da variância.
- **Natureza observacional e transversal**: os resultados expressam associações estatísticas em corte transversal, não permitindo inferência causal direta nem acompanhamento longitudinal de trajetória de custos.
- **Extensões recomendadas**: modelagem por Modelos Lineares Generalizados (GLM Gamma com ligação logarítmica) ou regressão quantílica para estimar intervalos de predição assimétricos na cauda superior, além da integração de covariáveis clínicas reais.

### 7.3 Conclusão

A progressão metodológica conduzida neste estudo — da auditoria rigorosa sem **Vazamento de Dados** ao diagnóstico sistemático de resíduos e seleção orientada por validação cruzada no **Conjunto de Treinamento** — demonstra que compreender a estrutura substantiva do fenômeno (a forte sinergia entre obesidade e tabagismo e a curvatura etária) produz ganhos preditivos e diagnósticos muito superiores à simples adição mecânica de preditores. O **Modelo Múltiplo Alternativo (M3)** consolida-se como a especificação recomendada: parcimonioso, interpretável diretamente em dólares americanos, validado por **Erro-Padrão Robusto (HC3)** e capaz de explicar **88,26%** da variância do **Custo Médico Individual** no **Conjunto de Teste**.

---

### 7.4 Quadro-Síntese Executivo dos Resultados

A célula final consolida os indicadores centrais de desempenho explicativo, erro preditivo em dólares americanos (USD), critérios de parcimônia e diagnósticos estatísticos dos três modelos avaliados.
"""
        )
    )

    cells.append(
        _code(
            r"""
# Quadro-síntese executivo em português para leitura direta do notebook entregue
executive_rows = []
for model_id in ("M1", "M2", "M3"):
    tm = models_summary[model_id]["train_metrics"]
    cv = models_summary[model_id]["cv_5fold"]
    te = test_metrics_by_model[model_id]
    dg = diagnostics_summary[model_id]
    vif_info = dg["multicolinearidade"]
    vif_label = (
        "N/A"
        if vif_info["max_vif"] is None
        else (
            f"{fmt_ptbr(vif_info['max_vif'], 2)} (centr. {fmt_ptbr(vif_info['max_vif_centered'], 2)})"
            if vif_info["max_vif_centered"] is not None
            else fmt_ptbr(vif_info["max_vif"], 2)
        )
    )
    executive_rows.append(
        {
            "Modelo": models_summary[model_id]["name"],
            "p": models_summary[model_id]["n_predictors"],
            "R² Teste": fmt_ptbr(te["r2"], 4),
            "R² aj. Teste": fmt_ptbr(te["r2_adj"], 4),
            "MAE Teste (USD)": f"US$ {fmt_ptbr(te['mae'], 2)}",
            "RMSE Teste (USD)": f"US$ {fmt_ptbr(te['rmse'], 2)}",
            "RMSE CV 5-fold (USD)": f"US$ {fmt_ptbr(cv['rmse_mean'], 2)} ± {fmt_ptbr(cv['rmse_std'], 2)}",
            "AIC": fmt_ptbr(tm["aic"], 1),
            "Breusch-Pagan (p)": fmt_pvalue_ptbr(dg["homocedasticidade"]["p_valor"]),
            "VIF Máx.": vif_label,
            "Cook Máx.": fmt_ptbr(dg["observacoes_influentes"]["max_cooks_d"], 4),
            "HC3": f"{dg['homocedasticidade']['hc3_concordance_rate'] * 100:.0f}%",
        }
    )

print("Tabela 7 — Quadro-Síntese Executivo da Pesquisa Aplicada (Base Tratada: 1.337 Beneficiários):")
display(pd.DataFrame(executive_rows).set_index("Modelo"))
print(
    f"\nModelo recomendado: {models_summary[best_model_by_rmse]['name']} "
    f"(redução de {fmt_ptbr(rmse_red_vs_m1_pct, 2)}% no RMSE vs. M1 e "
    f"{fmt_ptbr(rmse_red_vs_m2_pct, 2)}% vs. M2 no Conjunto de Teste)."
)

# Exportação opcional de paridade numérica exclusivamente quando PARITY_OUTPUT_PATH estiver definido
parity_output_path = os.environ.get("PARITY_OUTPUT_PATH")
if parity_output_path:
    parity_payload = {
        "dataset": {
            "n_raw": n_raw,
            "n_clean": n_clean,
            "total_missing": total_missing,
            "exact_duplicates_count": exact_duplicates_count,
        },
        "descriptive": descriptive_summary,
        "split": {
            "n_train": int(len(train_df)),
            "n_test": int(len(test_df)),
            "index_overlap_count": int(index_overlap),
            "train_indices_sha256": train_indices_sha256,
            "test_indices_sha256": test_indices_sha256,
        },
        "correlations": {
            "pearson_with_charges": pearson_with_charges,
            "spearman_with_charges": spearman_with_charges,
            "bmi_charges_by_smoker": bmi_by_smoker,
        },
        "models": models_summary,
        "m3_selection_cv": m3_selection_candidates,
        "diagnostics": diagnostics_summary,
        "test_evaluation": {
            "n_test": int(len(test_df)),
            "models": test_metrics_by_model,
            "best_model_by_test_rmse": best_model_by_rmse,
            "best_model_by_test_r2": best_model_by_r2,
            "rmse_reduction_m3_vs_m1_pct": float(rmse_red_vs_m1_pct),
            "rmse_reduction_m3_vs_m2_pct": float(rmse_red_vs_m2_pct),
        },
    }
    Path(parity_output_path).write_text(
        json.dumps(parity_payload, ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )
"""
        )
    )

    nb = new_notebook(
        cells=cells,
        metadata={
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.12",
            },
        },
    )
    nbformat.validate(nb)
    return nb


def execute_notebook(
    nb: nbformat.NotebookNode,
    workdir: str | Path,
    timeout: int = 300,
    kernel_name: str = "python3",
) -> nbformat.NotebookNode:
    """Executa todas as células de um notebook usando ExecutePreprocessor."""
    ep = ExecutePreprocessor(timeout=timeout, kernel_name=kernel_name)
    ep.preprocess(nb, {"metadata": {"path": str(Path(workdir).resolve())}})
    return nb


def generate_and_execute_notebook(
    output_path: str | Path = DEFAULT_NOTEBOOK_PATH,
    workdir: str | Path | None = None,
    execute: bool = True,
    timeout: int = 300,
    kernel_name: str = "python3",
) -> Path:
    """Gera (e opcionalmente executa) o notebook autocontido e o salva em `output_path`."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    nb = build_notebook()
    if execute:
        exec_dir = Path(workdir) if workdir is not None else target.parent
        nb = execute_notebook(nb, workdir=exec_dir, timeout=timeout, kernel_name=kernel_name)

    with target.open("w", encoding="utf-8") as handle:
        nbformat.write(nb, handle)

    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera e executa o notebook Jupyter 100% autocontido da análise de regressão."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_NOTEBOOK_PATH,
        help=f"Caminho de saída do notebook .ipynb (padrão: {DEFAULT_NOTEBOOK_PATH})",
    )
    parser.add_argument(
        "--no-execute",
        action="store_true",
        help="Apenas escreve o notebook sem executar as células.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=300,
        help="Timeout em segundos por célula durante a execução (padrão: 300).",
    )
    args = parser.parse_args(argv)

    out_path = generate_and_execute_notebook(
        output_path=args.output,
        execute=not args.no_execute,
        timeout=args.timeout,
    )
    print(f"Notebook gerado com sucesso em: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
