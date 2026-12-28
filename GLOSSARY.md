# Projeto Integrador — Análise Comparativa de Modelos de Regressão

Pesquisa aplicada em Python que investiga os fatores associados aos custos médicos individuais de beneficiários de planos de saúde por meio da estimação, diagnóstico estatístico e comparação preditiva de três modelos de regressão linear.

## Language

**Beneficiário**:
Cada registro individual da **Base Tratada**, representando um segurado com características demográficas, antropométricas e comportamentais e seu respectivo **Custo Médico Individual**.
_Avoid_: Cliente, paciente, usuário, linha

**Custo Médico Individual**:
Variável resposta quantitativa contínua (`charges`, em dólares americanos anuais) faturada pelo plano de saúde para um **Beneficiário**.
_Avoid_: Preço, despesa hospitalar, sinistro, target

**Base Bruta**:
Arquivo original obtido do repositório público (`insurance.csv`, 1.338 registros) preservado sem alterações para auditoria e reprodutibilidade.
_Avoid_: Raw data, dataset original, CSV bruto

**Base Tratada**:
Versão limpa da **Base Bruta** após auditoria de consistência, tipagem e remoção de registros duplicados, antes da divisão entre **Conjunto de Treinamento** e **Conjunto de Teste**.
_Avoid_: Dataset limpo, dados processados

**Conjunto de Treinamento**:
Subconjunto de 80% da **Base Tratada** utilizado exclusivamente para ajustar transformações dependentes dos dados, estimar parâmetros, realizar diagnósticos estatísticos e selecionar especificações de modelos.
_Avoid_: Base de treino, train set

**Conjunto de Teste**:
Subconjunto reservado de 20% da **Base Tratada**, mantido isolado de decisões de modelagem e usado apenas na avaliação preditiva final comparativa entre os modelos.
_Avoid_: Base de validação, test set, holdout

**Vazamento de Dados**:
Uso indevido de estatísticas ou resultados do **Conjunto de Teste** durante o pré-processamento, estimação ou escolha de modelos.
_Avoid_: Data leakage, contaminação

## Modelos

**Modelo Simples (M1)**:
Regressão linear simples estimada no **Conjunto de Treinamento** relacionando o **Custo Médico Individual** exclusivamente à idade do **Beneficiário** (`age`).
_Avoid_: Baseline ingênuo, regressão univariada

**Modelo Múltiplo Padrão (M2)**:
Regressão linear múltipla aditiva estimada no **Conjunto de Treinamento** com todas as seis variáveis explicativas da **Base Tratada** (`age`, `bmi`, `children`, `smoker`, `sex` e `region` em codificação dummy sem referência redundante).
_Avoid_: Modelo completo bruto, regressão full

**Modelo Múltiplo Alternativo (M3)**:
Regressão linear múltipla refinada a partir dos diagnósticos e da validação cruzada no **Conjunto de Treinamento**, combinando seleção parcimoniosa de variáveis relevantes com o termo de interação `bmi × smoker` e termo quadrático `age²`, mantendo o **Custo Médico Individual** na escala original em dólares.
_Avoid_: Modelo tunado, modelo final, modelo otimizado

**Erro-Padrão Robusto (HC3)**:
Estimador consistente da matriz de covariância dos coeficientes sob heterocedasticidade, usado como verificação complementar da inferência estatística dos modelos estimados por MQO.
_Avoid_: Erro padrão corrigido, estimador de White genérico

