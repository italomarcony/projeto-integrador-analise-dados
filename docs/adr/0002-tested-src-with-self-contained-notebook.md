# Maintain tested src/ modules alongside a self-contained Jupyter notebook

We maintain modular, `pytest`-covered Python code under `src/` to drive deterministic analysis, artifact export, and TDD, while also delivering a 100% self-contained `.ipynb` notebook that runs standalone in Jupyter or Google Colab using only `insurance.csv` and `requirements.txt` (without importing `src/`). An automated end-to-end test executes the notebook and asserts numeric parity between its outputs and the `src/` pipeline / article metrics.

## Considered Options

- **Notebook importing `src/`**: cleaner DRY code, but breaks immediately if an evaluator uploads only the required deliverables (`.ipynb`, CSV, `requirements.txt`) to Google Colab without the rest of the repository.
- **Notebook-only without `src/`**: breaks fast unit testing, clean modular boundaries, and reliable JSON/figure export for the Typst build pipeline.

## Consequences

- Any change to preprocessing, model formulas, or diagnostics must stay synchronized between `src/` and the standalone notebook, enforced automatically by the parity test suite.
