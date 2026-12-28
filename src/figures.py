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


def _format_pvalue_ptbr(p_value: float) -> str:
    if p_value < 0.001:
        return "p < 0,001"
    return f"p = {_fmt_ptbr(p_value, 4)}"


def _plot_model_m1_reta_ajustada(
    train_df: pd.DataFrame,
    fitted_artifacts: dict[str, Any],
    models_json: dict[str, Any],
    out_path: Path,
) -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.8))
    m1_res = fitted_artifacts["M1"]["result"]
    m1_info = models_json["M1"]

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
    import statsmodels.api as sm

    X_grid = sm.add_constant(pd.DataFrame({"age": age_grid}), has_constant="add")
    pred_frame = m1_res.get_prediction(X_grid).summary_frame(alpha=0.05)

    ax.plot(
        age_grid,
        pred_frame["mean"],
        color="#111827",
        linewidth=2.4,
        label="Reta ajustada MQO (M1)",
        zorder=5,
    )
    ax.fill_between(
        age_grid,
        pred_frame["mean_ci_lower"],
        pred_frame["mean_ci_upper"],
        color="#111827",
        alpha=0.16,
        label="IC 95% da média esperada",
        zorder=4,
    )

    b0 = m1_info["coefficients"]["const"]["estimate"]
    b1 = m1_info["coefficients"]["age"]["estimate"]
    r2 = m1_info["train_metrics"]["r2"]
    rmse = m1_info["train_metrics"]["rmse"]
    p_age = m1_info["coefficients"]["age"]["classic"]["p_value"]

    annotation = (
        f"ŷ = {_fmt_ptbr(b0, 2)} + {_fmt_ptbr(b1, 2)} · idade\n"
        f"R² (treino) = {_fmt_ptbr(r2, 4)}  |  RMSE = US$ {_fmt_ptbr(rmse, 2)}\n"
        f"Teste t (idade): {_format_pvalue_ptbr(p_age)}"
    )
    ax.text(
        0.98,
        0.96,
        annotation,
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
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))
    ax.legend(frameon=True, facecolor="white", framealpha=0.92, loc="upper left")

    fig.tight_layout()
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def _plot_diag_residuos_ajustados(
    train_df: pd.DataFrame,
    diag_plot_data: dict[str, dict[str, np.ndarray]],
    diagnostics_json: dict[str, Any],
    out_path: Path,
) -> None:
    from statsmodels.nonparametric.smoothers_lowess import lowess

    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.9), sharey=True)
    smoker_series = train_df["smoker"].to_numpy()
    titles = {
        "M1": "M1 — Modelo Simples (age)",
        "M2": "M2 — Modelo Múltiplo Padrão",
        "M3": "M3 — Modelo Múltiplo Alternativo",
    }

    for idx, (ax, model_id) in enumerate(zip(axes, ("M1", "M2", "M3"))):
        fitted = diag_plot_data[model_id]["fitted"]
        resid = diag_plot_data[model_id]["residuals"]
        bp = diagnostics_json[model_id]["homocedasticidade"]

        for status in ("no", "yes"):
            mask = smoker_series == status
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
        ax.plot(
            smooth[:, 0],
            smooth[:, 1],
            color="#111827",
            linewidth=2.0,
            label="Tendência LOWESS" if idx == 0 else None,
        )

        ax.set_title(titles[model_id])
        ax.set_xlabel("Valores Ajustados — ŷ (USD)")
        ax.xaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))

        bp_text = (
            f"Breusch-Pagan:\n"
            f"LM = {_fmt_ptbr(bp['estatistica'], 2)}\n"
            f"{_format_pvalue_ptbr(bp['p_valor'])}"
        )
        ax.text(
            0.97,
            0.95,
            bp_text,
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=8.2,
            color="#111827",
            bbox={"facecolor": "white", "alpha": 0.92, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.35"},
        )

    axes[0].set_ylabel("Resíduos — y − ŷ (USD)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.92),
        ncol=3,
        frameon=True,
        facecolor="white",
        framealpha=0.95,
    )
    fig.suptitle(
        "Diagnóstico de Linearidade e Homocedasticidade: Resíduos vs. Valores Ajustados (Treino, n = 1.069)",
        y=0.985,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def _plot_diag_qqplot_residuos(
    diag_plot_data: dict[str, dict[str, np.ndarray]],
    diagnostics_json: dict[str, Any],
    out_path: Path,
) -> None:
    from scipy import stats

    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.7), sharey=True)
    titles = {
        "M1": "M1 — Modelo Simples (age)",
        "M2": "M2 — Modelo Múltiplo Padrão",
        "M3": "M3 — Modelo Múltiplo Alternativo",
    }

    for ax, model_id in zip(axes, ("M1", "M2", "M3")):
        std_res = diag_plot_data[model_id]["std_residuals"]
        norm = diagnostics_json[model_id]["normalidade"]

        (theo_q, ord_res), _ = stats.probplot(std_res, dist="norm", fit=True)
        ax.scatter(
            theo_q,
            ord_res,
            alpha=0.58,
            s=18,
            color=PRIMARY_BLUE,
            edgecolors="white",
            linewidth=0.25,
        )
        line_min = float(min(theo_q.min(), -3.2))
        line_max = float(max(theo_q.max(), 3.2))
        ax.plot(
            [line_min, line_max],
            [line_min, line_max],
            color=ACCENT_CORAL,
            linestyle="--",
            linewidth=1.8,
            label="Referência normal (45°)",
        )

        sw_text = (
            f"Shapiro-Wilk:\n"
            f"W = {_fmt_ptbr(norm['estatistica'], 4)}\n"
            f"{_format_pvalue_ptbr(norm['p_valor'])}\n"
            f"Assimetria = {_fmt_ptbr(norm['residual_skewness'], 2)}"
        )
        ax.text(
            0.04,
            0.95,
            sw_text,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=8.2,
            color="#111827",
            bbox={"facecolor": "white", "alpha": 0.90, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.35"},
        )
        ax.set_title(titles[model_id])
        ax.set_xlabel("Quantis Teóricos — N(0, 1)")

    axes[0].set_ylabel("Resíduos Padronizados Observados")
    fig.suptitle(
        "Diagnóstico de Normalidade dos Resíduos: Gráficos Q-Q no Conjunto de Treinamento (n = 1.069)",
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def _plot_diag_distancia_cook(
    diag_plot_data: dict[str, dict[str, np.ndarray]],
    diagnostics_json: dict[str, Any],
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.9))
    titles = {
        "M1": "M1 — Modelo Simples (age)",
        "M2": "M2 — Modelo Múltiplo Padrão",
        "M3": "M3 — Modelo Múltiplo Alternativo",
    }

    for ax, model_id in zip(axes, ("M1", "M2", "M3")):
        cooks_d = diag_plot_data[model_id]["cooks_d"]
        cook_info = diagnostics_json[model_id]["observacoes_influentes"]
        thr = cook_info["threshold_4_over_n"]
        positions = np.arange(len(cooks_d))

        above_mask = cooks_d > thr
        ax.vlines(positions[~above_mask], 0, cooks_d[~above_mask], color=PRIMARY_BLUE, alpha=0.55, linewidth=0.8)
        ax.vlines(positions[above_mask], 0, cooks_d[above_mask], color=ACCENT_CORAL, alpha=0.85, linewidth=1.1)
        ax.scatter(positions[above_mask], cooks_d[above_mask], color=ACCENT_CORAL, s=14, zorder=4)
        ax.axhline(
            thr,
            color=NEUTRAL_SLATE,
            linestyle="--",
            linewidth=1.3,
            label=f"Limiar 4/n = {_fmt_ptbr(thr, 5)}",
        )

        ymax = max(float(cooks_d.max()) * 1.42, thr * 2.5)
        ax.set_ylim(0, ymax)

        # Anotar o ponto de maior Cook's D posicionado longe das caixas superiores
        top_pos = int(np.argmax(cooks_d))
        top_val = float(cooks_d[top_pos])
        top_benef = cook_info["top_5_influential"][0]["beneficiary_index"]
        if top_pos < len(cooks_d) * 0.50:
            x_text = top_pos + 115
            y_text = top_val * 0.92
            ha_align = "left"
        else:
            x_text = top_pos - 115
            y_text = top_val * 0.88 if model_id == "M2" else top_val * 1.07
            ha_align = "right"
        ax.annotate(
            f"Máx. (#{top_benef}): {_fmt_ptbr(top_val, 4)}",
            xy=(top_pos, top_val),
            xytext=(x_text, y_text),
            fontsize=8.0,
            fontweight="bold",
            color="#9a3412",
            ha=ha_align,
            va="center",
            bbox={"facecolor": "white", "alpha": 0.88, "edgecolor": "none", "pad": 1.2},
            arrowprops={"arrowstyle": "->", "color": "#9a3412", "lw": 0.9},
        )

        summary_box = (
            f"D > 4/n: {cook_info['count_above_4_over_n']} ({_fmt_ptbr(cook_info['pct_above_4_over_n'], 1)}%)\n"
            f"D > 1,0: {cook_info['count_above_1']} observações"
        )
        ax.text(
            0.03,
            0.95,
            summary_box,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=8.2,
            color="#111827",
            bbox={"facecolor": "white", "alpha": 0.90, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.35"},
        )

        ax.set_title(titles[model_id])
        ax.set_xlabel("Observação no Conjunto de Treinamento")
        ax.legend(frameon=True, facecolor="white", framealpha=0.9, loc="upper right", fontsize=8.0)

    axes[0].set_ylabel("Distância de Cook (Dᵢ)")
    fig.suptitle(
        "Diagnóstico de Observações Influentes: Distância de Cook no Conjunto de Treinamento (n = 1.069)",
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def _plot_eval_comparacao_modelos(
    test_df: pd.DataFrame,
    test_eval_json: dict[str, Any],
    test_predictions: dict[str, np.ndarray],
    out_path: Path,
) -> None:
    fig = plt.figure(figsize=(14.0, 8.8))
    gs = fig.add_gridspec(2, 6, height_ratios=[1.08, 1.0], hspace=0.38, wspace=0.45)

    ax_scatters = [
        fig.add_subplot(gs[0, 0:2]),
        fig.add_subplot(gs[0, 2:4]),
        fig.add_subplot(gs[0, 4:6]),
    ]
    ax_rmse = fig.add_subplot(gs[1, 0:3])
    ax_r2 = fig.add_subplot(gs[1, 3:6])

    y_test = test_df["charges"].to_numpy(dtype=float)
    smoker_test = test_df["smoker"].to_numpy()
    max_val = max(float(y_test.max()), max(float(p.max()) for p in test_predictions.values())) * 1.05
    titles = {
        "M1": "M1 — Simples (Teste)",
        "M2": "M2 — Múltiplo Padrão (Teste)",
        "M3": "M3 — Alternativo (Teste)",
    }

    for idx, (ax, model_id) in enumerate(zip(ax_scatters, ("M1", "M2", "M3"))):
        y_pred = test_predictions[model_id]
        tm = test_eval_json["models"][model_id]

        for status in ("no", "yes"):
            mask = smoker_test == status
            ax.scatter(
                y_test[mask],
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
        ax.xaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))
        ax.set_title(titles[model_id])
        ax.set_xlabel("Valor Observado — y (USD)")
        if idx == 0:
            ax.set_ylabel("Valor Previsto — ŷ (USD)")

        box_text = (
            f"R² = {_fmt_ptbr(tm['r2'], 4)}\n"
            f"R² aj. = {_fmt_ptbr(tm['r2_adj'], 4)}\n"
            f"RMSE = US$ {_fmt_ptbr(tm['rmse'], 0)}"
        )
        ax.text(
            0.04,
            0.95,
            box_text,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=8.3,
            color="#111827",
            bbox={"facecolor": "white", "alpha": 0.92, "edgecolor": "#cbd5e1", "boxstyle": "round,pad=0.35"},
        )

    handles, labels = ax_scatters[0].get_legend_handles_labels()
    ax_scatters[1].legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.24),
        ncol=3,
        frameon=True,
        facecolor="white",
        framealpha=0.95,
        fontsize=8.8,
    )

    # Gráficos de barras comparativos (Treino vs. CV 5-fold vs. Teste)
    table = test_eval_json["comparison_table"]
    model_labels = ["M1\n(Simples)", "M2\n(Múltiplo Padrão)", "M3\n(Alternativo)"]
    x = np.arange(len(model_labels))
    width = 0.25

    train_rmse = [row["train_rmse"] for row in table]
    cv_rmse = [row["cv_rmse_mean"] for row in table]
    cv_rmse_std = [row["cv_rmse_std"] for row in table]
    test_rmse = [row["test_rmse"] for row in table]

    b1 = ax_rmse.bar(x - width, train_rmse, width, label="Treino (n = 1.069)", color=PRIMARY_BLUE, alpha=0.88)
    b2 = ax_rmse.bar(
        x,
        cv_rmse,
        width,
        yerr=cv_rmse_std,
        capsize=3.5,
        label="CV 5-fold (Treino ± DP)",
        color=SECONDARY_TEAL,
        alpha=0.88,
        error_kw={"ecolor": "#1f2937", "lw": 1.0},
    )
    b3 = ax_rmse.bar(x + width, test_rmse, width, label="Teste (n = 268)", color=ACCENT_CORAL, alpha=0.90)

    for bars, yerrs in [(b1, None), (b2, cv_rmse_std), (b3, None)]:
        for i, bar in enumerate(bars):
            val = bar.get_height()
            offset = (yerrs[i] if yerrs is not None else 0.0) + 280.0
            ax_rmse.text(
                bar.get_x() + bar.get_width() / 2,
                val + offset,
                f"${val / 1000:.2f}k",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color=NEUTRAL_SLATE,
            )

    ax_rmse.set_title("Comparação de Erro Preditivo — RMSE (USD, menor é melhor)")
    ax_rmse.set_xticks(x)
    ax_rmse.set_xticklabels(model_labels)
    ax_rmse.set_ylabel("RMSE (USD)")
    ax_rmse.set_ylim(0, max(max(train_rmse), max(cv_rmse), max(test_rmse)) * 1.24)
    ax_rmse.yaxis.set_major_formatter(mtick.FuncFormatter(_usd_formatter))
    ax_rmse.legend(frameon=True, facecolor="white", framealpha=0.92, loc="upper right", fontsize=8.3)

    train_r2 = [row["train_r2"] for row in table]
    cv_r2 = [row["cv_r2_mean"] for row in table]
    cv_r2_std = [row["cv_r2_std"] for row in table]
    test_r2 = [row["test_r2"] for row in table]

    r1 = ax_r2.bar(x - width, train_r2, width, label="Treino (n = 1.069)", color=PRIMARY_BLUE, alpha=0.88)
    r2 = ax_r2.bar(
        x,
        cv_r2,
        width,
        yerr=cv_r2_std,
        capsize=3.5,
        label="CV 5-fold (Treino ± DP)",
        color=SECONDARY_TEAL,
        alpha=0.88,
        error_kw={"ecolor": "#1f2937", "lw": 1.0},
    )
    r3 = ax_r2.bar(x + width, test_r2, width, label="Teste (n = 268)", color=ACCENT_CORAL, alpha=0.90)

    for bars, yerrs in [(r1, None), (r2, cv_r2_std), (r3, None)]:
        for i, bar in enumerate(bars):
            val = bar.get_height()
            offset = (yerrs[i] if yerrs is not None else 0.0) + 0.022
            ax_r2.text(
                bar.get_x() + bar.get_width() / 2,
                val + offset,
                _fmt_ptbr(val, 3),
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color=NEUTRAL_SLATE,
            )

    ax_r2.set_title("Comparação de Capacidade Explicativa — R² (maior é melhor)")
    ax_r2.set_xticks(x)
    ax_r2.set_xticklabels(model_labels)
    ax_r2.set_ylabel("Coeficiente de Determinação (R²)")
    ax_r2.set_ylim(0, 1.06)
    ax_r2.legend(frameon=True, facecolor="white", framealpha=0.92, loc="upper left", fontsize=8.3)

    fig.suptitle(
        "Avaliação Preditiva Comparativa no Conjunto de Teste (n = 268) e Generalização (Treino vs. CV vs. Teste)",
        y=0.985,
    )
    fig.subplots_adjust(top=0.88, bottom=0.07, left=0.06, right=0.98)
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def generate_modeling_figures(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    fitted_artifacts: dict[str, Any],
    diag_plot_data: dict[str, dict[str, np.ndarray]],
    models_json: dict[str, Any],
    diagnostics_json: dict[str, Any],
    test_eval_json: dict[str, Any],
    test_predictions: dict[str, np.ndarray],
    output_dir: str | Path,
) -> dict[str, str]:
    """Gera as 5 figuras de modelagem, diagnósticos estatísticos e avaliação em teste (300 dpi)."""
    _configure_academic_style()
    figures_dir = Path(output_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)

    targets = {
        "model_m1_reta_ajustada": figures_dir / "model_m1_reta_ajustada.png",
        "diag_residuos_ajustados": figures_dir / "diag_residuos_ajustados.png",
        "diag_qqplot_residuos": figures_dir / "diag_qqplot_residuos.png",
        "diag_distancia_cook": figures_dir / "diag_distancia_cook.png",
        "eval_comparacao_modelos": figures_dir / "eval_comparacao_modelos.png",
    }

    _plot_model_m1_reta_ajustada(train_df, fitted_artifacts, models_json, targets["model_m1_reta_ajustada"])
    _plot_diag_residuos_ajustados(train_df, diag_plot_data, diagnostics_json, targets["diag_residuos_ajustados"])
    _plot_diag_qqplot_residuos(diag_plot_data, diagnostics_json, targets["diag_qqplot_residuos"])
    _plot_diag_distancia_cook(diag_plot_data, diagnostics_json, targets["diag_distancia_cook"])
    _plot_eval_comparacao_modelos(test_df, test_eval_json, test_predictions, targets["eval_comparacao_modelos"])

    result: dict[str, str] = {}
    cwd = Path.cwd().resolve()
    for key, path in targets.items():
        try:
            result[key] = str(path.resolve().relative_to(cwd))
        except ValueError:
            result[key] = str(path)
    return result
