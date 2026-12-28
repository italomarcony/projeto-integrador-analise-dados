# Use Typst for reproducible scientific article PDF generation

We chose Typst (`typst` Python bindings) to compile the 8–12 page scientific article PDF directly from versioned source consuming JSON metrics and PNG figures exported by the Python analysis pipeline. This guarantees zero drift between notebook results and article tables/prose, provides native mathematical typesetting for regression equations and hypothesis tests, and compiles deterministically in under a second without installing a gigabyte-scale TeX Live distribution.

## Considered Options

- **Word / Google Docs**: rejected because manual transcription of coefficients, p-values, and figures risks silent numeric mismatches with the notebook and breaks git-based reproducibility.
- **LaTeX (`pdflatex` / `xelatex`)**: strong typesetting, but requires a heavy TeX Live installation in the environment and slows iteration compared to Typst's single-wheel install.
- **HTML/CSS + WeasyPrint**: lacks native LaTeX-grade math typesetting for regression formulas and statistical notation without extra JS/SVG pre-rendering pipelines.
