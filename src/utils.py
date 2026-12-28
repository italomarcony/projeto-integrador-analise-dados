"""Utilitários compartilhados de hashing determinístico e arredondamento numérico."""

from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    """Calcula a soma criptográfica SHA-256 hexadecimal de um arquivo em blocos."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65_536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def round_float(value: float, digits: int = 6) -> float:
    """Arredonda um número real para float nativo com precisão configurável."""
    return round(float(value), digits)
