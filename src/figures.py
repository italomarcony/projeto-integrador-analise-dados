"""Geração de figuras exploratórias de alta resolução (300 dpi) em português científico."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns


DPI = 300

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

CORR_LABELS = {
    "age": "Idade\n(age)",
    "bmi": "IMC\n(bmi)",
    "children": "Depend.\n(children)",
    "smoker_yes": "Fumante\n(smoker)",
    "sex_male": "Sexo (M)\n(sex)",
    "charges": "Custo\n(charges)",
}


def _configure_academic_style() -> None:
    sns.set_theme(
        style="whitegrid",
        context="paper",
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
            "savefig.dpi": DPI,
        },
    )


def _usd_formatter(value: float, _pos: int) -> str:
    if abs(value) >= 1000:
        return f"${value / 1000:.0f}k"
    return f"${value:.0f}"


def _fmt_ptbr(value: float, decimals: int = 2) -> str:
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def _plot_distribuicoes_numericas(df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    specs = [
        ("age", "Idade dos Beneficiários (anos)", "Idade (anos)", True, 20),
        ("bmi", "Índice de Massa Corporal — IMC (kg/m²)", "IMC (kg/m²)", True, 25),
        ("children", "Número de Dependentes Cobertos", "Dependentes", False, None),
        ("charges", "Custo Médico Individual Anual (USD)", "Custo Médico Individual (USD)", True, 30),
    ]

    for ax, (col, title, xlabel, use_kde, bins) in zip(axes.flat, specs):
        series = df[col].astype(float)
        mean_val = float(series.mean())
        median_val = float(series.median())

        if col == "children":
            counts = df["children"].value_counts().sort_index()
            bars = ax.bar(
                counts.index.astype(int),
                counts.values,
                color=PRIMARY_BLUE,
                alpha=0.85,
                edgecolor="white",
                width=0.65,
            )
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
                    bbox={"facecolor": "white", "alpha": 0.88, "edgecolor": "none", "pad": 1.2},
                    zorder=5,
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

        ax.axvline(mean_val, color=ACCENT_CORAL, linestyle="--", linewidth=1.6, label=f"Média: {_fmt_ptbr(mean_val)}")
        ax.axvline(median_val, color=SECONDARY_TEAL, linestyle=":", linewidth=1.8, label=f"Mediana: {_fmt_ptbr(median_val)}")
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Frequência (Beneficiários)")
        if col == "charges":
            ax.xaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))
        ax.legend(frameon=True, facecolor="white", framealpha=0.9, loc="upper right")

    fig.suptitle("Distribuições das Variáveis Quantitativas na Base Tratada (n = 1.337)", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def _plot_frequencias_categoricas(df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.6))
    n_total = len(df)

    specs = [
        ("smoker", "Condição de Tabagismo", SMOKER_LABELS, [PRIMARY_BLUE, ACCENT_CORAL]),
        ("sex", "Sexo Biológico", SEX_LABELS, [SECONDARY_TEAL, PRIMARY_BLUE]),
        ("region", "Região de Residência (EUA)", REGION_LABELS, [PRIMARY_BLUE, SECONDARY_TEAL, ACCENT_CORAL, SOFT_GOLD]),
    ]

    for ax, (col, title, label_map, palette) in zip(axes, specs):
        counts = df[col].value_counts()
        order = sorted(counts.index.tolist())
        values = [int(counts[k]) for k in order]
        labels = [label_map[k] for k in order]

        bars = ax.bar(labels, values, color=palette[: len(order)], alpha=0.88, edgecolor="white", width=0.58)
        for bar, val in zip(bars, values):
            pct = (val / n_total) * 100.0
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + n_total * 0.015,
                f"{val}\n({pct:.1f}%)",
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
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def _plot_boxplots_custo_categorias(df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.0))
    plot_df = df.copy()
    plot_df["smoker_pt"] = plot_df["smoker"].map(SMOKER_LABELS)
    plot_df["sex_pt"] = plot_df["sex"].map(SEX_LABELS)
    plot_df["region_pt"] = plot_df["region"].map(REGION_LABELS)

    specs = [
        (
            "smoker_pt",
            "Custo Médico Individual por Tabagismo",
            "Condição de Tabagismo",
            ["Não fumante", "Fumante"],
            [PRIMARY_BLUE, ACCENT_CORAL],
        ),
        (
            "sex_pt",
            "Custo Médico Individual por Sexo",
            "Sexo",
            ["Feminino", "Masculino"],
            [SECONDARY_TEAL, PRIMARY_BLUE],
        ),
        (
            "region_pt",
            "Custo Médico Individual por Região",
            "Região",
            ["Nordeste", "Noroeste", "Sudeste", "Sudoeste"],
            [PRIMARY_BLUE, SECONDARY_TEAL, ACCENT_CORAL, SOFT_GOLD],
        ),
        (
            "children",
            "Custo Médico Individual por Nº de Dependentes",
            "Dependentes",
            sorted(plot_df["children"].unique().tolist()),
            sns.color_palette("Blues_d", n_colors=6),
        ),
    ]

    for ax, (col, title, xlabel, order, palette) in zip(axes.flat, specs):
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
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))

    fig.suptitle("Distribuição do Custo Médico Individual por Grupos Categóricos e Discretos", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def _plot_dispersao_custo_tabagismo(df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)

    for ax, x_col, xlabel, title in [
        (axes[0], "age", "Idade do Beneficiário (anos)", "Custo Médico Individual vs. Idade por Tabagismo"),
        (axes[1], "bmi", "Índice de Massa Corporal — IMC (kg/m²)", "Custo Médico Individual vs. IMC por Tabagismo"),
    ]:
        for status in ("no", "yes"):
            sub = df.loc[df["smoker"] == status]
            label = SMOKER_LABELS[status]
            color = SMOKER_PALETTE[status]
            ax.scatter(
                sub[x_col],
                sub["charges"],
                alpha=0.55,
                s=22,
                color=color,
                edgecolors="white",
                linewidth=0.35,
                label=f"{label} (n = {len(sub)})",
            )
            # Reta de tendência linear simples por estrato para ilustrar inclinação/interação
            slope, intercept = np.polyfit(sub[x_col].astype(float), sub["charges"].astype(float), 1)
            x_grid = np.linspace(float(sub[x_col].min()), float(sub[x_col].max()), 100)
            ax.plot(x_grid, slope * x_grid + intercept, color=color, linewidth=2.2)

        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))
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
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def _plot_mapa_correlacao(correlations: dict[str, Any], out_path: Path) -> None:
    variables = correlations["variables"]
    labels = [CORR_LABELS[v] for v in variables]

    pearson_mat = pd.DataFrame(correlations["pearson"]["matrix"]).loc[variables, variables]
    spearman_mat = pd.DataFrame(correlations["spearman"]["matrix"]).loc[variables, variables]
    pearson_mat.index = labels
    pearson_mat.columns = labels
    spearman_mat.index = labels
    spearman_mat.columns = labels

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.6))
    mask = np.triu(np.ones_like(pearson_mat, dtype=bool), k=1)

    for ax, mat, title in [
        (axes[0], pearson_mat, "Correlação de Pearson (r)"),
        (axes[1], spearman_mat, "Correlação de Spearman (ρ)"),
    ]:
        sns.heatmap(
            mat,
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
    fig.tight_layout(rect=(0, 0.02, 1, 0.93))
    fig.savefig(out_path, dpi=DPI, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def generate_eda_figures(
    base_tratada: pd.DataFrame,
    correlations: dict[str, Any],
    output_dir: str | Path,
) -> dict[str, str]:
    """Gera todas as figuras exploratórias de alta resolução (300 dpi) em português."""
    _configure_academic_style()
    figures_dir = Path(output_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)

    targets = {
        "eda_distribuicoes_numericas": figures_dir / "eda_distribuicoes_numericas.png",
        "eda_frequencias_categoricas": figures_dir / "eda_frequencias_categoricas.png",
        "eda_boxplots_custo_categorias": figures_dir / "eda_boxplots_custo_categorias.png",
        "eda_dispersao_custo_tabagismo": figures_dir / "eda_dispersao_custo_tabagismo.png",
        "eda_mapa_correlacao": figures_dir / "eda_mapa_correlacao.png",
    }

    _plot_distribuicoes_numericas(base_tratada, targets["eda_distribuicoes_numericas"])
    _plot_frequencias_categoricas(base_tratada, targets["eda_frequencias_categoricas"])
    _plot_boxplots_custo_categorias(base_tratada, targets["eda_boxplots_custo_categorias"])
    _plot_dispersao_custo_tabagismo(base_tratada, targets["eda_dispersao_custo_tabagismo"])
    _plot_mapa_correlacao(correlations, targets["eda_mapa_correlacao"])

    result: dict[str, str] = {}
    cwd = Path.cwd().resolve()
    for key, path in targets.items():
        try:
            result[key] = str(path.resolve().relative_to(cwd))
        except ValueError:
            result[key] = str(path)
    return result
