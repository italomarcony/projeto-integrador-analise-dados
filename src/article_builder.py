"""Compilador reproduzível do artigo científico em PDF via Typst (ADR-0001)."""

from __future__ import annotations

import argparse
from pathlib import Path

import typst


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = REPO_ROOT / "article" / "artigo.typ"
DEFAULT_RESULTS = REPO_ROOT / "artifacts" / "results.json"
DEFAULT_METADATA = REPO_ROOT / "config" / "metadata.json"
DEFAULT_OUTPUT = REPO_ROOT / "artifacts" / "artigo_cientifico.pdf"


def _resolve_sys_input_json(path: Path, root: Path, path_key: str, json_key: str) -> dict[str, str]:
    """Passa caminho relativo à raiz do Typst quando possível, ou payload JSON direto se externo."""
    resolved = path.resolve()
    try:
        rel = resolved.relative_to(root.resolve())
        return {path_key: "/" + rel.as_posix()}
    except ValueError:
        return {json_key: resolved.read_text(encoding="utf-8")}


def build_article(
    results_path: Path | str = DEFAULT_RESULTS,
    metadata_path: Path | str = DEFAULT_METADATA,
    source_path: Path | str = DEFAULT_SOURCE,
    output_path: Path | str = DEFAULT_OUTPUT,
    root: Path | str = REPO_ROOT,
) -> Path:
    """Compila o artigo científico Typst para PDF consumindo results.json e metadata.json."""
    results_file = Path(results_path)
    metadata_file = Path(metadata_path)
    source_file = Path(source_path)
    output_file = Path(output_path)
    root_dir = Path(root)

    for required_file, label in (
        (source_file, "fonte Typst"),
        (results_file, "contrato results.json"),
        (metadata_file, "arquivo metadata.json"),
    ):
        if not required_file.exists():
            raise FileNotFoundError(f"Arquivo obrigatório ({label}) não encontrado: {required_file}")

    sys_inputs: dict[str, str] = {}
    sys_inputs.update(_resolve_sys_input_json(results_file, root_dir, "results_path", "results_json"))
    sys_inputs.update(_resolve_sys_input_json(metadata_file, root_dir, "metadata_path", "metadata_json"))

    output_file.parent.mkdir(parents=True, exist_ok=True)
    typst.compile(
        str(source_file),
        output=str(output_file),
        root=str(root_dir),
        sys_inputs=sys_inputs,
    )
    return output_file


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compila o artigo científico do Projeto Integrador em PDF via Typst."
    )
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="Arquivo .typ principal.")
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS, help="Caminho para results.json.")
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA, help="Caminho para metadata.json.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Caminho do PDF de saída.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    built = build_article(
        results_path=args.results,
        metadata_path=args.metadata,
        source_path=args.source,
        output_path=args.output,
    )
    print(f"Artigo científico compilado com sucesso: {built}")


if __name__ == "__main__":
    main()
