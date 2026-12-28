"""Carregamento, auditoria da Base Bruta e geração determinística da Base Tratada."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


DATASET_NAME = "Medical Cost Personal Dataset"
DATASET_SOURCE_URL = (
    "https://raw.githubusercontent.com/stedy/Machine-Learning-with-R-datasets/master/insurance.csv"
)
DATASET_REFERENCE = "Lantz, B. (2013). Machine Learning with R. Packt Publishing."

TARGET_COLUMN = "charges"
TARGET_UNIT = "USD"
NUMERIC_FEATURES = ("age", "bmi", "children")
CATEGORICAL_FEATURES = ("sex", "smoker", "region")
QUANTITATIVE_COLUMNS = (*NUMERIC_FEATURES, TARGET_COLUMN)

EXPECTED_COLUMNS = ("age", "sex", "bmi", "children", "smoker", "region", "charges")
VALID_CATEGORIES = {
    "sex": {"female", "male"},
    "smoker": {"no", "yes"},
    "region": {"northeast", "northwest", "southeast", "southwest"},
}


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _to_native_record(row: pd.Series) -> dict[str, Any]:
    record: dict[str, Any] = {}
    for col, val in row.items():
        if isinstance(val, (np.integer, int)):
            record[col] = int(val)
        elif isinstance(val, (np.floating, float)):
            record[col] = round(float(val), 6)
        else:
            record[col] = str(val)
    return record


def _iqr_extremes_summary(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    extremes: dict[str, dict[str, Any]] = {}
    n_total = len(df)
    for col in QUANTITATIVE_COLUMNS:
        series = df[col].astype(float)
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower_fence = q1 - 1.5 * iqr
        upper_fence = q3 + 1.5 * iqr
        below_mask = series < lower_fence
        above_mask = series > upper_fence
        extreme_mask = below_mask | above_mask
        count = int(extreme_mask.sum())
        extremes[col] = {
            "q1": round(q1, 6),
            "q3": round(q3, 6),
            "iqr": round(iqr, 6),
            "lower_fence": round(lower_fence, 6),
            "upper_fence": round(upper_fence, 6),
            "below_lower_count": int(below_mask.sum()),
            "above_upper_count": int(above_mask.sum()),
            "count": count,
            "percentage": round((count / n_total) * 100.0, 4) if n_total else 0.0,
            "min_observed": round(float(series.min()), 6),
            "max_observed": round(float(series.max()), 6),
        }
    return extremes


def _consistency_checks(df: pd.DataFrame) -> dict[str, Any]:
    age_invalid = int(((df["age"] < 18) | (df["age"] > 120)).sum())
    bmi_invalid = int(((df["bmi"] <= 0) | (df["bmi"] > 100)).sum())
    children_invalid = int((df["children"] < 0).sum())
    charges_invalid = int((df["charges"] <= 0).sum())
    category_invalid = {
        col: int((~df[col].isin(valid)).sum())
        for col, valid in VALID_CATEGORIES.items()
    }
    inconsistent_total = (
        age_invalid
        + bmi_invalid
        + children_invalid
        + charges_invalid
        + sum(category_invalid.values())
    )
    return {
        "age_valid_adult_range": age_invalid == 0,
        "bmi_positive_plausible": bmi_invalid == 0,
        "children_non_negative": children_invalid == 0,
        "charges_positive": charges_invalid == 0,
        "valid_categories": {col: count == 0 for col, count in category_invalid.items()},
        "inconsistent_records_count": inconsistent_total,
    }


def load_base_bruta(raw_csv_path: str | Path) -> pd.DataFrame:
    """Lê a Base Bruta sem alterar seu conteúdo e valida o esquema esperado."""
    path = Path(raw_csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Base Bruta não encontrada em: {path}")

    df = pd.read_csv(path)
    missing_cols = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Colunas obrigatórias ausentes na Base Bruta: {missing_cols}")
    return df


def prepare_base_tratada(
    raw_csv_path: str | Path,
    processed_csv_path: str | Path | None = None,
) -> tuple[pd.DataFrame, dict[str, Any], dict[str, Any]]:
    """Audita a Base Bruta e produz deterministicamente a Base Tratada de Beneficiários.

    Todas as transformações aplicadas nesta etapa são estritamente independentes de
    estatísticas amostrais (deduplicação exata e padronização de tipos/índice),
    prevenindo qualquer forma de Vazamento de Dados antes da futura divisão treino/teste.
    """
    raw_path = Path(raw_csv_path)
    base_bruta = load_base_bruta(raw_path)

    n_raw = int(len(base_bruta))
    missing_values = {col: int(base_bruta[col].isna().sum()) for col in base_bruta.columns}
    total_missing = int(sum(missing_values.values()))

    dup_mask = base_bruta.duplicated(keep="first")
    exact_duplicates_count = int(dup_mask.sum())
    duplicate_records = [
        {
            "raw_row_index": int(idx),
            **_to_native_record(row),
        }
        for idx, row in base_bruta.loc[dup_mask].iterrows()
    ]

    consistency = _consistency_checks(base_bruta)

    # Limpeza determinística: remoção apenas de duplicatas exatas, preservando extremos legítimos
    base_tratada = base_bruta.drop_duplicates(keep="first").reset_index(drop=True).copy()
    base_tratada["age"] = base_tratada["age"].astype("int64")
    base_tratada["children"] = base_tratada["children"].astype("int64")
    base_tratada["bmi"] = base_tratada["bmi"].astype("float64")
    base_tratada["charges"] = base_tratada["charges"].astype("float64")
    for col in CATEGORICAL_FEATURES:
        base_tratada[col] = base_tratada[col].astype(str).str.strip()

    n_clean = int(len(base_tratada))
    extremes_iqr = _iqr_extremes_summary(base_tratada)

    if processed_csv_path is not None:
        out_path = Path(processed_csv_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        base_tratada.to_csv(out_path, index=False)

    try:
        raw_rel = str(raw_path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        raw_rel = str(raw_path)

    dataset_meta: dict[str, Any] = {
        "name": DATASET_NAME,
        "source_url": DATASET_SOURCE_URL,
        "reference": DATASET_REFERENCE,
        "raw_path": raw_rel,
        "raw_sha256": _sha256_file(raw_path),
        "target_column": TARGET_COLUMN,
        "target_unit": TARGET_UNIT,
        "numeric_features": list(NUMERIC_FEATURES),
        "categorical_features": list(CATEGORICAL_FEATURES),
        "n_raw": n_raw,
        "n_clean": n_clean,
    }

    audit: dict[str, Any] = {
        "dtypes": {col: str(dtype) for col, dtype in base_tratada.dtypes.items()},
        "missing_values": missing_values,
        "total_missing": total_missing,
        "exact_duplicates_count": exact_duplicates_count,
        "duplicate_records": duplicate_records,
        "consistency_checks": consistency,
        "extremes_iqr": extremes_iqr,
        "transformations": [
            {
                "step": "validate_schema_and_types",
                "description": (
                    "Validação das 7 colunas obrigatórias, conversão determinística de tipos "
                    "(int64 para age/children, float64 para bmi/charges e string limpa para categóricas)."
                ),
                "rows_before": n_raw,
                "rows_after": n_raw,
                "rows_removed": 0,
            },
            {
                "step": "remove_exact_duplicates",
                "description": (
                    "Remoção da duplicata exata identificada na Base Bruta (mantendo a primeira ocorrência), "
                    "reduzindo de 1.338 registros brutos para 1.337 Beneficiários únicos."
                ),
                "rows_before": n_raw,
                "rows_after": n_clean,
                "rows_removed": exact_duplicates_count,
            },
            {
                "step": "preserve_legitimate_extremes",
                "description": (
                    "Preservação integral dos valores extremos identificados pela regra de Tukey (1,5×IQR) "
                    "em charges e bmi, por representarem custos médicos reais e plausíveis (sobretudo "
                    "Beneficiários fumantes com IMC elevado) e não erros de registro."
                ),
                "rows_before": n_clean,
                "rows_after": n_clean,
                "rows_removed": 0,
            },
            {
                "step": "reset_index_deterministic",
                "description": (
                    "Reinicialização sequencial do índice (0..1336) na Base Tratada sem aplicação "
                    "de transformações dependentes de estatísticas amostrais, evitando Vazamento de Dados."
                ),
                "rows_before": n_clean,
                "rows_after": n_clean,
                "rows_removed": 0,
            },
        ],
        "clean_summary": {
            "n_beneficiaries": n_clean,
            "total_missing": int(base_tratada.isna().sum().sum()),
            "exact_duplicates_count": int(base_tratada.duplicated().sum()),
        },
    }

    return base_tratada, dataset_meta, audit
