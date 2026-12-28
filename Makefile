PYTHON ?= python3
PYTEST ?= pytest
PACKAGE_DIR ?= entregaveis

.PHONY: help all pipeline notebook article slides metadata-rebuild package test clean-check

help:
	@echo "Alvos disponíveis:"
	@echo "  make all              - Reconstrói toda a cadeia (pipeline -> notebook -> artigo PDF -> slides PPTX)"
	@echo "  make pipeline         - Executa somente o pipeline analítico (Base Tratada, results.json e 10 figuras)"
	@echo "  make notebook         - Regera e executa o notebook autocontido (.ipynb)"
	@echo "  make article          - Recompila o artigo científico em PDF via Typst"
	@echo "  make slides           - Regera o deck de slides editável (.pptx)"
	@echo "  make metadata-rebuild - Recompila rapidamente artigo PDF + slides PPTX após editar config/metadata.json"
	@echo "  make package          - Executa build completo e monta pasta de entrega em $(PACKAGE_DIR)/"
	@echo "  make test             - Executa toda a suíte de testes automatizados (Seam 1 + Seam 2)"
	@echo "  make clean-check      - Verifica integridade dos entregáveis obrigatórios e roda os testes"

all:
	$(PYTHON) -m src.build_all

pipeline:
	$(PYTHON) -m src.pipeline

notebook:
	$(PYTHON) -m src.notebook_builder

article:
	$(PYTHON) -m src.article_builder

slides:
	$(PYTHON) -m src.slides_builder

metadata-rebuild: article slides

package:
	$(PYTHON) -m src.build_all --package-dir $(PACKAGE_DIR)

test:
	$(PYTEST) -v

clean-check:
	$(PYTHON) -c "from src.build_all import verify_deliverables; import json; print(json.dumps(verify_deliverables(), indent=2, ensure_ascii=False))"
	$(PYTEST) -v
