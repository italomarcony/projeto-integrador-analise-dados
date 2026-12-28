# Projeto Integrador de Análise de Dados — Análise Comparativa de Modelos de Regressão Linear em Python

Pesquisa aplicada conduzida integralmente em **Python** para investigar os determinantes demográficos, antropométricos e comportamentais do **Custo Médico Individual** (`charges`, em dólares americanos anuais) de **Beneficiários** de planos de saúde, comparando três especificações progressivas de regressão linear (MQO) sob protocolo rigoroso anti-**Vazamento de Dados**, diagnóstico completo dos seis pressupostos clássicos com verificação por **Erro-Padrão Robusto (HC3)** e avaliação final única no **Conjunto de Teste** selado.

---

## 1. Visão Geral da Pesquisa e Principais Achados

- **Base Bruta** ([`data/raw/insurance.csv`](data/raw/insurance.csv)): 1.338 registros, 7 variáveis (`age`, `sex`, `bmi`, `children`, `smoker`, `region`, `charges`), 0 valores ausentes e 1 registro duplicado exato removido de forma determinística.
- **Base Tratada** ([`data/processed/insurance_tratada.csv`](data/processed/insurance_tratada.csv)): **1.337 Beneficiários** únicos; os 139 valores extremos de `charges` segundo a regra de Tukey ($1{,}5 \times \text{IQR}$) foram preservados por representarem casos atuariais legítimos (97,8% são fumantes).
- **Partição 80/20 determinística** (`random_state=42`): **1.069 Beneficiários** no **Conjunto de Treinamento** e **268 Beneficiários** no **Conjunto de Teste** (0 sobreposição de índices). Toda estimação, validação cruzada 5-fold, seleção do **Modelo Múltiplo Alternativo (M3)** e bateria de diagnósticos ocorreu estritamente no **Conjunto de Treinamento**.
- **Comparabilidade na escala original USD ([ADR-0003](docs/adr/0003-original-scale-interaction-with-hc3-robustness.md))**: os três modelos estimam `charges` diretamente em dólares americanos, permitindo comparação justa de MAE, MSE, RMSE, $R^2$ e $R^2$ ajustado sem viés de retransformação.

### Comparação dos Três Modelos no Conjunto de Teste ($n = 268$, escala USD)

| Modelo | Especificação (Preditores) | $R^2$ Treino | $R^2$ CV (5-fold) | **$R^2$ Teste** | **$R^2$ ajustado Teste** | **MAE Teste (USD)** | **MSE Teste ($\text{USD}^2$)** | **RMSE Teste (USD)** |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Modelo Simples (M1)** | `age` (1 termo) | 0,0839 | 0,0730 | **0,0951** | **0,0917** | US$ 9.657,79 | 166.275.348,23 | **US$ 12.894,78** |
| **Modelo Múltiplo Padrão (M2)** | `age`, `bmi`, `children`, `smoker`, `sex`, `region` (8 termos) | 0,7299 | 0,7228 | **0,8069** | **0,8010** | US$ 4.177,05 | 35.478.020,68 | **US$ 5.956,34** |
| **Modelo Múltiplo Alternativo (M3)** *(Recomendado)* | `age`, `age²`, `bmi`, `children`, `smoker`, `bmi × smoker` (6 termos) | 0,8267 | 0,8210 | **0,8826** | **0,8799** | US$ 2.883,52 | 21.572.935,08 | **US$ 4.644,67** |

### Principais Evidências Estatísticas

1. **Predominância do tabagismo e interação `bmi × smoker`**: fumantes (20,5% da amostra) registram custo médio de US$ 32.050 contra US$ 8.441 entre não fumantes (3,8× maior). No **Modelo Múltiplo Alternativo (M3)**, o termo de interação `bmi × smoker` (+US$ 1.455,64 por $\text{kg/m}^2$ adicional entre fumantes, $p < 0{,}001$) captura o efeito sinérgico entre obesidade e tabagismo identificado na EDA.
2. **Ganho preditivo com parcimônia e sem sobreajuste**: removendo variáveis não significativas (`sex` e `region`) e incorporando `bmi × smoker` e `age²`, **M3** utiliza menos parâmetros que **M2** (6 vs. 8) e reduz o RMSE no **Conjunto de Teste** em **64,0%** frente a **M1** e **22,0%** frente a **M2**, mantendo generalização consistente entre treino, validação cruzada 5-fold e teste.
3. **Diagnósticos de pressupostos e robustez HC3**: a modelagem da interação reduziu drasticamente a estatística de Breusch-Pagan de $LM = 86{,}49$ ($p < 0{,}001$, em **M2**) para $LM = 5{,}22$ ($p = 0{,}5157$, em **M3**). A multicolinearidade estrutural de **M3** desaparece após centralização ($\text{VIF}_{\text{centrado}} \le 1{,}28$), Durbin-Watson = $2{,}0088$, Distância de Cook máxima = $0{,}1075$ ($0$ casos com $D_i > 1$) e a verificação via **Erro-Padrão Robusto (HC3)** apresenta **100% de concordância inferencial** nos três modelos.

---

## 2. Mapa dos Entregáveis Exigidos pela Disciplina (Seção 12)

| # | Entregável (Seção 12 do enunciado) | Arquivo no repositório | Descrição |
| :---: | :--- | :--- | :--- |
| 1 | **Artigo científico em PDF** | [`artifacts/artigo_cientifico.pdf`](artifacts/artigo_cientifico.pdf) | Artigo acadêmico compilado via Typst (11 páginas de corpo + Referências ABNT, Resumo entre 150–250 palavras, figuras 300 dpi e números consumidos dinamicamente de `results.json`). |
| 2 | **Notebook Python (`.ipynb`)** | [`notebooks/analise_comparativa_regressao.ipynb`](notebooks/analise_comparativa_regressao.ipynb) | Notebook 100% autocontido (sem importar `src/`), comentado em português científico e já pré-executado com paridade numérica exata frente ao pipeline. |
| 3 | **Base de dados (Base Bruta)** | [`data/raw/insurance.csv`](data/raw/insurance.csv) | Arquivo CSV público original preservado intacto (1.338 registros, verificação SHA-256). |
| 4 | **Arquivo `requirements.txt`** | [`requirements.txt`](requirements.txt) | Dependências obrigatórias para executar a análise e o notebook no Jupyter local ou Google Colab. |
| 5a | **Apresentação (slides editáveis)** | [`presentation/apresentacao_projeto_integrador.pptx`](presentation/apresentacao_projeto_integrador.pptx) | Deck editável 16:9 (14 slides) com gráficos reais, tabelas dinâmicas, notas do apresentador e cobertura integral dos 8 tópicos obrigatórios da Seção 10. |
| 5b | **Roteiro cronometrado do vídeo** | [`presentation/roteiro_apresentacao.md`](presentation/roteiro_apresentacao.md) | Roteiro de 15 minutos (janela obrigatória 12–18 min) dividido em 4 blocos equilibrados com guia de divisão para equipes de 1 a 4 integrantes. |

> **Dica para submissão**: para copiar todos os entregáveis acima para uma pasta limpa pronta para envio (acompanhada de `MANIFEST.json` com checksums SHA-256), execute:
> ```bash
> python -m src.build_all --package-dir entregaveis
> ```

---

## 3. Estrutura do Repositório

```text
.
├── GLOSSARY.md                           # Vocabulário canônico do domínio (Beneficiário, Base Bruta, M1–M3, HC3...)
├── docs/
│   └── adr/                              # Architecture Decision Records do projeto
│       ├── 0001-typst-for-reproducible-scientific-article.md
│       ├── 0002-tested-src-with-self-contained-notebook.md
│       └── 0003-original-scale-interaction-with-hc3-robustness.md
├── config/
│   └── metadata.json                     # Metadados centralizados (título, integrantes, instituição, curso, ano)
├── data/
│   ├── raw/insurance.csv                 # Base Bruta original (1.338 registros — preservada sem alteração)
│   └── processed/insurance_tratada.csv   # Base Tratada determinística (1.337 Beneficiários)
├── src/
│   ├── data.py                           # Auditoria de qualidade e geração da Base Tratada
│   ├── eda.py                            # Estatística descritiva, correlações e respostas às 4 questões da EDA
│   ├── modeling.py                       # Split 80/20, estimação M1–M3 (MQO + HC3), CV 5-fold e avaliação em teste
│   ├── diagnostics.py                    # Bateria completa dos 6 diagnósticos estatísticos no Conjunto de Treinamento
│   ├── figures.py                        # Geração das 10 figuras acadêmicas PNG (300 dpi)
│   ├── pipeline.py                       # CLI do pipeline analítico (gera Base Tratada, results.json e figuras)
│   ├── notebook_builder.py               # Gerador e executor do notebook autocontido (.ipynb)
│   ├── article_builder.py                # Compilador Typst do artigo científico (.pdf)
│   ├── slides_builder.py                 # Gerador da apresentação editável (.pptx)
│   └── build_all.py                      # Orquestrador ponta a ponta + auditoria/empacotamento de entregáveis
├── article/
│   ├── artigo.typ                        # Fonte Typst parametrizada (consome results.json, metadata.json e figuras)
│   └── referencias.bib                   # Referências bibliográficas verificadas (BibTeX/ABNT)
├── artifacts/
│   ├── results.json                      # Contrato JSON único de resultados (fonte da verdade)
│   ├── figures/                          # 10 figuras PNG de alta resolução (300 dpi)
│   └── artigo_cientifico.pdf             # Artigo científico compilado em PDF
├── notebooks/
│   └── analise_comparativa_regressao.ipynb # Notebook autocontido executado
├── presentation/
│   ├── apresentacao_projeto_integrador.pptx # Deck editável 16:9 sincronizado com config/metadata.json
│   └── roteiro_apresentacao.md           # Roteiro cronometrado de 15 min (4 blocos modulares)
├── tests/
│   ├── test_pipeline_eda.py              # Seam 1: Base Tratada, EDA e figuras exploratórias
│   ├── test_pipeline_modeling.py         # Seam 1: anti-vazamento, M1–M3, HC3, 6 diagnósticos e teste
│   ├── test_notebook_parity.py           # Seam 2: execução isolada do notebook e paridade numérica
│   ├── test_article_build.py             # Seam 2: compilação Typst, 8–12 páginas de corpo e Resumo 150–250 palavras
│   ├── test_slides_build.py              # Seam 2: cobertura dos 8 tópicos, gráficos, notas e roteiro 12–18 min
│   └── test_end_to_end_build.py          # Seam 2: build integrado completo e consistência entre entregáveis
├── Makefile                              # Atalhos reproduzíveis (make all, make test, make metadata-rebuild...)
├── requirements.txt                      # Dependências entregáveis para Jupyter / Google Colab
└── requirements-dev.txt                  # Dependências completas de desenvolvimento, build e testes
```

---

## 4. Como Personalizar os Metadados da Equipe e Recompilar PDF + Slides

Os dados de identificação do trabalho (título, subtítulo, nomes/e-mails dos integrantes, instituição, curso, disciplina, docente, cidade e ano) ficam centralizados em **[`config/metadata.json`](config/metadata.json)**.

1. Abra [`config/metadata.json`](config/metadata.json) e substitua os campos marcados com `(preencher)`:

```json
{
  "title": "Determinantes do Custo Médico Individual: Análise Comparativa de Modelos de Regressão Linear em Python",
  "subtitle": "Projeto Integrador de Análise de Dados — Pesquisa Aplicada em Estatística",
  "authors": [
    {
      "name": "Nome Completo do Integrante 1",
      "affiliation": "Curso / Instituição",
      "email": "integrante1@instituicao.edu.br"
    }
  ],
  "institution": "Nome da Instituição de Ensino Superior",
  "course": "Nome do Curso",
  "discipline": "Estatística Aplicada — Projeto Integrador de Análise de Dados",
  "professor": "Prof. Nome do Docente",
  "city": "Cidade/UF",
  "year": 2026
}
```

2. Recompile o **artigo científico em PDF** e o **deck de slides `.pptx`** em sincronia com um único comando:

```bash
# Recompilação completa de toda a cadeia (pipeline + notebook + PDF + slides):
python -m src.build_all

# Ou recompilação rápida apenas do Artigo PDF e dos Slides PPTX (mantendo results.json):
make metadata-rebuild
```

Ambos os arquivos ([`artifacts/artigo_cientifico.pdf`](artifacts/artigo_cientifico.pdf) e [`presentation/apresentacao_projeto_integrador.pptx`](presentation/apresentacao_projeto_integrador.pptx)) são atualizados automaticamente a partir do mesmo `config/metadata.json`.

---

## 5. Como Reproduzir o Projeto Completo Localmente

### Pré-requisitos
- Python **3.10+** (desenvolvido e validado em Python 3.12).

### Passo a passo

```bash
# 1. Criar e ativar um ambiente virtual isolado
python3 -m venv .venv
source .venv/bin/activate        # No Windows: .venv\Scripts\activate

# 2. Instalar dependências completas (análise, notebook, Typst, python-pptx e pytest)
pip install --upgrade pip
pip install -r requirements-dev.txt

# 3. Reconstruir toda a cadeia de ponta a ponta em um único comando
python -m src.build_all
# (Alternativa via Makefile: make all)

# 4. Executar toda a suíte de testes automatizados (Seam 1 + Seam 2)
pytest -v
```

### Comandos individuais disponíveis

| Ação | Comando Python | Atalho `make` |
| :--- | :--- | :--- |
| Build completo ponta a ponta | `python -m src.build_all` | `make all` |
| Somente pipeline analítico (`results.json` + 10 figuras) | `python -m src.pipeline` | `make pipeline` |
| Somente gerar e executar o notebook `.ipynb` | `python -m src.notebook_builder` | `make notebook` |
| Somente compilar o artigo científico (`.pdf`) | `python -m src.article_builder` | `make article` |
| Somente gerar os slides editáveis (`.pptx`) | `python -m src.slides_builder` | `make slides` |
| Recompilar PDF + slides após editar `config/metadata.json` | `python -m src.article_builder && python -m src.slides_builder` | `make metadata-rebuild` |
| Montar pasta `entregaveis/` com `MANIFEST.json` | `python -m src.build_all --package-dir entregaveis` | `make package` |
| Rodar todos os testes automatizados | `pytest -v` | `make test` |

---

## 6. Como Executar o Notebook Isolado no Google Colab

Conforme a decisão arquitetural **[ADR-0002](docs/adr/0002-tested-src-with-self-contained-notebook.md)**, o arquivo [`notebooks/analise_comparativa_regressao.ipynb`](notebooks/analise_comparativa_regressao.ipynb) é **100% autocontido** — não importa nenhum módulo de `src/` e exige apenas os entregáveis básicos da disciplina:

1. Acesse [Google Colab](https://colab.research.google.com/) e clique em **Arquivo → Fazer upload de notebook** (*Upload notebook*).
2. Selecione [`notebooks/analise_comparativa_regressao.ipynb`](notebooks/analise_comparativa_regressao.ipynb).
3. *(Opcional, recomendado para execução 100% offline)* No painel esquerdo do Colab (**Arquivos / Files**), faça upload de [`data/raw/insurance.csv`](data/raw/insurance.csv) na raiz da sessão (`/content/insurance.csv`).
   - Caso não faça upload do CSV, o próprio notebook detecta a ausência e baixa automaticamente a **Base Bruta** diretamente do repositório público de Lantz (2019) no GitHub.
4. *(Opcional)* Se desejar fixar exatamente as versões das bibliotecas do projeto, execute em uma célula inicial após subir [`requirements.txt`](requirements.txt):
   ```python
   !pip install -q -r requirements.txt
   ```
   *(Todas as sete bibliotecas obrigatórias — `pandas`, `numpy`, `matplotlib`, `seaborn`, `scipy`, `statsmodels` e `scikit-learn` — já vêm pré-instaladas no ambiente padrão do Google Colab.)*
5. No menu superior, clique em **Ambiente de execução → Executar tudo** (*Runtime → Run all*).
6. Ao final da execução, todas as tabelas, gráficos e métricas reproduzirão exatamente os números apresentados no artigo científico em PDF.

---

## 7. Fonte Pública da Base Bruta (`insurance.csv`)

A **Base Bruta** utilizada nesta pesquisa é o conjunto público ***Medical Cost Personal Dataset*** (`insurance.csv`, 1.338 registros), compilado por **Brett Lantz** a partir de estatísticas demográficas do **US Census Bureau** para ilustrar aplicações de regressão em saúde suplementar:

- **Referência bibliográfica**: LANTZ, Brett. *Machine Learning with R: Expert techniques for predictive modeling*. 3. ed. Birmingham: Packt Publishing, 2019.
- **Fonte pública direta (CSV)**: [`https://raw.githubusercontent.com/stedy/Machine-Learning-with-R-datasets/master/insurance.csv`](https://raw.githubusercontent.com/stedy/Machine-Learning-with-R-datasets/master/insurance.csv)
- **Espelho público no Kaggle**: *Medical Cost Personal Datasets* (`mirichoi0218/insurance`).
- **Integridade verificada (SHA-256 de `data/raw/insurance.csv`)**: `505c1cbc2e63d0363bac59501563df2530aadf4cdb9cfee226f4ef32f5468281`.
