# Roteiro Cronometrado da Apresentação em Vídeo

- **Título:** Análise Comparativa de Modelos de Regressão Linear para Custos Médicos Individuais em Python
- **Deck de apoio:** [`presentation/apresentacao_projeto_integrador.pptx`](apresentacao_projeto_integrador.pptx) (14 slides em formato 16:9)
- **Duração-alvo total:** **15 minutos (`00:00` a `15:00`)** — dentro da faixa obrigatória de **12 a 18 minutos** (Seção 10 do enunciado)
- **Estrutura:** **4 blocos modulares equilibrados de 3 min 45 s cada**, cobrindo explicitamente os **8 tópicos obrigatórios**
- **Princípio de condução (Seção 10):** **Não ler código nem ler slides.** Priorizar a explicação clara do **raciocínio estatístico**, das decisões metodológicas e da interpretação dos gráficos e métricas em dólares (USD).

---

## Guia de Alocação por Tamanho da Equipe (1 a 4 Integrantes)

O enunciado estabelece que **todos os integrantes deverão participar** da apresentação. Utilize a tabela abaixo conforme o tamanho do grupo para dividir os 4 blocos sem quebrar a narrativa estatística:

| Tamanho da equipe | Divisão recomendada dos blocos | Tempo aproximado por integrante |
| --- | --- | --- |
| **1 integrante** (individual) | Bloco 1 + Bloco 2 + Bloco 3 + Bloco 4 (Slides 1–14) | 15 min 00 s |
| **2 integrantes** | **Integrante A:** Blocos 1 e 2 (Slides 1–7) · **Integrante B:** Blocos 3 e 4 (Slides 8–14) | 7 min 30 s cada |
| **3 integrantes** | **Integrante A:** Bloco 1 + Slide 5 (Slides 1–5) · **Integrante B:** Slides 6–9 · **Integrante C:** Slides 10–14 | ~5 min 00 s cada |
| **4 integrantes** | **Integrante A:** Bloco 1 (Slides 1–4) · **Integrante B:** Bloco 2 (Slides 5–7) · **Integrante C:** Bloco 3 (Slides 8–11) · **Integrante D:** Bloco 4 (Slides 12–14) | 3 min 45 s cada |

---

## Mapa Rápido de Cobertura dos 8 Tópicos Obrigatórios

| Tópico obrigatório (Seção 10) | Slides | Bloco | Janela de tempo |
| --- | --- | --- | --- |
| **Tópico 1** — Problema de pesquisa e objetivos | Slides 1–2 | Bloco 1 | `00:00–01:35` |
| **Tópico 2** — Base de dados, preparação e análise exploratória | Slides 3–4 | Bloco 1 | `01:35–03:45` |
| **Tópico 3** — Metodologia de modelagem | Slide 5 | Bloco 2 | `03:45–05:00` |
| **Tópico 4** — Testes estatísticos e diagnósticos realizados em Python | Slides 6–7 | Bloco 2 | `05:00–07:30` |
| **Tópico 5** — Resultados dos três modelos (M1, M2 e M3) | Slides 8–9 | Bloco 3 | `07:30–09:35` |
| **Tópico 6** — Comparação das métricas | Slides 10–11 | Bloco 3 | `09:35–11:15` |
| **Tópico 7** — Discussão e justificativa do modelo recomendado | Slide 12 | Bloco 4 | `11:15–12:55` |
| **Tópico 8** — Conclusões e limitações | Slides 13–14 | Bloco 4 | `12:55–15:00` |

---

## Bloco 1 — Problema, Base de Dados e Análise Exploratória (00:00–03:45 | 3 min 45 s)

> **Cobertura:** Slides 1 a 4 — **Tópico 1** (Problema e Objetivos) e **Tópico 2** (Base de Dados, Preparação e EDA).

### Slide 1 — Capa (`00:00–00:30` | 30 s)
- **Objetivo da fala:** Apresentar a equipe, o tema e o compromisso metodológico do trabalho.
- **Roteiro de raciocínio:**
  - Cumprimente a banca e apresente o título: *Análise Comparativa de Modelos de Regressão Linear para Custos Médicos Individuais em Python*.
  - Antecipe a lógica da apresentação: em vez de percorrer linhas de código ou ler tabelas, vamos explicar **como o raciocínio estatístico em Python** — da auditoria da base aos diagnósticos de resíduos — nos conduziu do Modelo Simples (M1) ao Modelo Múltiplo Alternativo (M3), alcançando $R^2$ de **88,3%** no Conjunto de Teste selado.

### Slide 2 — Tópico 1: Problema de Pesquisa, Objetivos e Hipóteses (`00:30–01:35` | 1 min 05 s)
- **Objetivo da fala:** Justificar a relevância prática do problema e o enquadramento em Regressão Linear (Opção A).
- **Roteiro de raciocínio:**
  - Enuncie a questão central: *quais fatores demográficos, antropométricos e comportamentais explicam a variação do Custo Médico Individual de Beneficiários de planos de saúde, e qual especificação linear equilibra melhor interpretação, pressupostos e predição em dólares (USD)?*
  - Explique a escolha técnica: como o **Custo Médico Individual** (`charges`) é uma variável resposta quantitativa contínua em dólares anuais, o problema exige **regressão linear** (Opção A), comparando três especificações progressivas sobre a mesma escala.
  - Apresente brevemente as quatro hipóteses iniciais formuladas antes da modelagem: (H1) a idade (`age`) apresenta associação positiva com o **Custo Médico Individual**; (H2) o tabagismo (`smoker`) exerce o maior efeito positivo isolado sobre o **Custo Médico Individual**; (H3) o efeito do IMC (`bmi`) é potencializado entre fumantes pela interação `bmi × smoker`; e (H4) sexo (`sex`) e região (`region`) apresentam contribuição explicativa marginal ou estatisticamente não significativa após o controle conjunto dos demais fatores.

### Slide 3 — Tópico 2: Base de Dados e Preparação (`01:35–02:35` | 1 min 00 s)
- **Objetivo da fala:** Explicar as decisões de auditoria que transformam a Base Bruta em Base Tratada sem introduzir viés nem Vazamento de Dados.
- **Roteiro de raciocínio:**
  - Partimos da **Base Bruta** (`insurance.csv`, Lantz, 2019) com **1.338 registros** e 7 variáveis. A auditoria em Python confirmou **zero valores ausentes**, zero inconsistências de domínio e **1 registro duplicado exato** (registro #581), cuja remoção resultou na **Base Tratada** com **1.337 Beneficiários** únicos.
  - Enfatize a decisão crítica sobre valores extremos: pela regra de Tukey ($1{,}5 \times \text{IQR}$), 139 registros de `charges` superam US\$ 34.525 — porém **97,8% deles são Beneficiários fumantes reais**, não erros de digitação. Excluí-los artificialmente enviesaria a estimativa de risco atuarial; por isso, todos os extremos legítimos foram preservados.
  - Destaque a assimetria da resposta (média de US\$ 13.279 vs. mediana de US\$ 9.386) e o contraste categórico imediato: fumantes (20,5% da amostra) têm custo médio de US\$ 32.050 contra US\$ 8.441 entre não fumantes — quase **3,8 vezes maior** ($p < 0{,}001$).
  - Reforce que nenhuma transformação dependente de médias ou desvios-padrão foi aplicada nesta etapa, garantindo prevenção total contra **Vazamento de Dados**.

### Slide 4 — Tópico 2: Análise Exploratória e Associações-Chave (`02:35–03:45` | 1 min 10 s)
- **Objetivo da fala:** Interpretar o gráfico de dispersão bivariada e mostrar como a EDA antecipa a especificação de M3.
- **Roteiro de raciocínio:**
  - Aponte o painel esquerdo (*Custo vs. Idade por Tabagismo*): a idade cresce de forma positiva e aproximadamente linear ($r = 0{,}298$; Spearman $\rho = 0{,}534$), mas os pontos se dividem em **três faixas verticais paralelas** — sinal visual de que a idade sozinha (M1) deixará um erro residual enorme.
  - Aponte o painel direito (*Custo vs. IMC por Tabagismo*): esta é a descoberta estrutural da EDA. Entre não fumantes (azul), a inclinação é quase plana ($r = 0{,}084$); já entre fumantes (laranja), o IMC dispara a correlação para **$r = 0{,}806$**, com um degrau acentuado a partir do limiar clínico de obesidade ($\text{IMC} \ge 30$).
  - Conclua a análise das 4 questões exploratórias: (a) tabagismo domina ($r = 0{,}787$, $\eta^2 = 62{,}0\%$); (b) há clara não linearidade/interação `bmi × smoker`; (c) os extremos são casos atuariais legítimos; (d) a maior correlação entre preditores originais é apenas $|r| = 0{,}109$ (`age` × `bmi`), afastando multicolinearidade severa inicial.
  - **Frase de transição (para o Bloco 2):** *"Com essas pistas sólidas da análise exploratória, passamos agora à nossa metodologia de modelagem e aos diagnósticos estatísticos em Python."*

---

## Bloco 2 — Metodologia Anti-Vazamento e Diagnósticos Estatísticos em Python (03:45–07:30 | 3 min 45 s)

> **Cobertura:** Slides 5 a 7 — **Tópico 3** (Metodologia de Modelagem) e **Tópico 4** (Testes Estatísticos e Diagnósticos em Python).

### Slide 5 — Tópico 3: Metodologia de Modelagem e Protocolo Anti-Vazamento (`03:45–05:00` | 1 min 15 s)
- **Objetivo da fala:** Explicar a disciplina experimental (split 80/20, validação cruzada 5-fold só no treino, mesma escala USD).
- **Roteiro de raciocínio:**
  - Descreva o fluxo anti-**Vazamento de Dados**: antes de qualquer ajuste, a Base Tratada (1.337) foi dividida deterministicamente em **80% Conjunto de Treinamento (1.069 Beneficiários)** e **20% Conjunto de Teste (268 Beneficiários)** com `random_state = 42` e interseção zero. O Conjunto de Teste permaneceu **selado** durante toda a estimação, diagnósticos e seleção de M3.
  - Apresente a escada lógica dos três modelos, todos estimados por MQO na **escala original em dólares (USD)**:
    1. **Modelo Simples (M1):** apenas `age` — mede o limite de uma regressão com único preditor.
    2. **Modelo Múltiplo Padrão (M2):** todas as 6 variáveis originais (8 termos com dummies sem redundância) — assume efeitos puramente aditivos.
    3. **Modelo Múltiplo Alternativo (M3):** 6 termos (`age`, `bmi`, `children`, `smoker`, `bmi × smoker`, `age²`), selecionado **exclusivamente** por inferência e redução de RMSE em **validação cruzada 5-fold no Conjunto de Treinamento**, removendo `sex` e `region`.
  - Justifique a manutenção da escala USD (em vez de $\log(\text{charges})$): mantém M1, M2 e M3 estritamente comparáveis nas mesmas métricas em dólares (MAE, MSE, RMSE), evita viés de retransformação e trata diretamente a não linearidade estrutural via `bmi × smoker` e `age²`.

### Slide 6 — Tópico 4: Diagnósticos em Python — Resíduos, Homocedasticidade e Normalidade (`05:00–06:15` | 1 min 15 s)
- **Objetivo da fala:** Demonstrar maturidade na leitura conjunta de testes formais e gráficos diagnósticos — especialmente por que `p > 0,05` não comprova atendimento a pressupostos.
- **Roteiro de raciocínio:**
  - Convide a audiência a observar o gráfico de *Resíduos vs. Valores Ajustados* nos três painéis:
    - **M1 (esquerda):** o teste de Breusch-Pagan retorna LM = 0,64 com **p = 0,4222** (`p > 0,05`). Se olhássemos apenas o valor-p, concluiríamos erroneamente que o pressuposto foi atendido! Mas o gráfico escancara **três faixas horizontais sistemáticas** causadas pela omissão do tabagismo. Isso ilustra perfeitamente a regra metodológica: **um valor-p > 0,05 não comprova adequação do modelo**.
    - **M2 (centro):** ao incluir os preditores aditivos, o erro cai, mas o gráfico expõe um padrão severo em dois blocos opostos nos fumantes e uma curva LOWESS distorcida; Breusch-Pagan rejeita fortemente a homocedasticidade (**LM = 86,49, p < 0,001**). É a assinatura diagnóstica de uma interação omitida (`bmi × smoker`).
    - **M3 (direita):** com `bmi × smoker` e `age²`, a curva LOWESS estabiliza próxima de zero e Breusch-Pagan cai drasticamente para **LM = 5,22 (p = 0,5157)**.
  - Explique a normalidade (**Shapiro-Wilk** e Q-Q plot): a hipótese de normalidade dos resíduos é rejeitada nos três modelos (W = 0,623 em M3, p < 0,001), não por falha funcional, mas pela **cauda direita assimétrica** de eventos médicos raros e caros em não fumantes. Ressalte que a normalidade diz respeito aos erros — e com n = 1.069 no treino, o **Teorema Limite Central** assegura validade assintótica da inferência, ainda assim verificada por **Erro-Padrão Robusto (HC3)**.

### Slide 7 — Tópico 4: Diagnósticos Avançados — VIF Bruto vs. Centrado, Cook, DW e HC3 (`06:15–07:30` | 1 min 15 s)
- **Objetivo da fala:** Explicar o raciocínio por trás dos demais 4 diagnósticos e da verificação de robustez HC3.
- **Roteiro de raciocínio:**
  - **Multicolinearidade (VIF bruto vs. centrado):** em M2, o VIF máximo é apenas `1,68`. Em M3, o VIF bruto chega a **`47,77`** (em `age`/`age²`) e `25,82` (em `smoker`/`bmi × smoker`). Explique o porquê: isso é **colinearidade estrutural puramente algébrica** por multiplicar variáveis em escala não centrada, o que não afeta previsões nem $R^2$. Quando centralizamos `age` e `bmi` na média do Conjunto de Treinamento, o **VIF máximo despenca para `1,28`** ($< 5$), descartando multicolinearidade substantiva.
  - **Observações influentes (Distância de Cook):** aponte o gráfico superior. Embora 70 Beneficiários (6,5%) em M3 superem o limiar exploratório conservador $4/n = 0{,}00374$ (esperado em amostras acima de 1.000 observações), **zero observações** ultrapassam o limiar crítico $D_i > 1{,}0$ — o valor máximo é apenas **$D_{\text{máx}} = 0{,}1075$**, provando que nenhum registro isolado distorce os coeficientes.
  - **Independência e Robustez HC3:** Durbin-Watson em M3 é **`2,009`** (faixa ideal $[1{,}5; 2{,}5]$; lembrando que em corte transversal a independência decorre do desenho amostral). Finalmente, ao reestimar erros-padrão com **Erro-Padrão Robusto (HC3)**, obtivemos **100% de concordância** nas decisões de significância ($\alpha = 5\%$) em M1, M2 e M3.
  - **Frase de transição (para o Bloco 3):** *"Validados os pressupostos e a robustez inferencial, vamos agora interpretar os coeficientes estimados em dólares e comparar o desempenho preditivo real dos três modelos."*

---

## Bloco 3 — Resultados dos Modelos M1–M3 e Comparação de Métricas (07:30–11:15 | 3 min 45 s)

> **Cobertura:** Slides 8 a 11 — **Tópico 5** (Resultados dos Três Modelos) e **Tópico 6** (Comparação das Métricas).

### Slide 8 — Tópico 5: Resultados dos Modelos M1 e M2 (`07:30–08:30` | 1 min 00 s)
- **Objetivo da fala:** Contrastar a insuficiência de M1 com o ganho de M2 e mostrar a evidência que motiva a poda de `sex` e `region`.
- **Roteiro de raciocínio:**
  - **Modelo Simples (M1):** no gráfico à esquerda, a reta ajustada ($\hat{y} = 3.534,09 + 242,26 \cdot \text{age}$) mostra que cada ano adicional associa-se a +US\$ 242,26 com altíssima significância estatística ($p < 0{,}001$, $F = 97{,}75$). Contudo, a reta atravessa o vazio entre as faixas de não fumantes e fumantes: o $R^2$ de treino é de apenas **0,0839** e o RMSE chega a **US\$ 11.199**. É o exemplo clássico de que **significância estatística não garante qualidade preditiva**.
  - **Modelo Múltiplo Padrão (M2):** na tabela à direita, a inclusão dos demais preditores eleva o $R^2$ de treino para **0,7299** ($F = 358{,}07$, $p < 0{,}001$). Quatro variáveis dominam com forte significância (tanto clássica quanto HC3): `smoker_yes` (+US\$ 23.078), `children` (+US\$ 533), `bmi` (+US\$ 319/kg·m²) e `age` (+US\$ 248/ano).
  - Em contrapartida, `sex_male` ($p = 0{,}787$) e todas as dummies de `region` ($p \ge 0{,}125$) não apresentam evidência estatística nem sob MQO clássico nem sob HC3 — sinalizando excesso de parâmetros sem ganho real.

### Slide 9 — Tópico 5: Resultados do Modelo Múltiplo Alternativo (M3) (`08:30–09:35` | 1 min 05 s)
- **Objetivo da fala:** Interpretar corretamente os coeficientes de M3 em USD aplicando o princípio da hierarquia marginal.
- **Roteiro de raciocínio:**
  - Apresente o salto estrutural de M3 no Conjunto de Treinamento: $R^2 = 0{,}8267$, $R^2_{\text{aj}} = 0{,}8257$ e $F(6, 1062) = 844{,}28$ ($p < 0{,}001$).
  - Faça a leitura estatística correta — evitando a armadilha de interpretar efeitos principais isoladamente na presença de interações e termos quadráticos:
    - **Interação `bmi × smoker` (+US\$ 1.455,64, IC 95%: [1.335,7; 1.575,5], $p < 0{,}001$):** entre não fumantes, o efeito marginal do IMC é praticamente nulo (-US\$ 3,95, $p = 0{,}888$); já entre fumantes, cada ponto adicional de IMC acrescenta cerca de **+US\$ 1.452/ano**. Por isso o coeficiente isolado de `smoker_yes` (-US\$ 21.160) não deve ser lido isoladamente — ele avalia a diferença em $\text{IMC} = 0$ (fora da realidade biológica). Dentro do suporte amostral, um fumante com **IMC = 30** tem prêmio esperado de **+US\$ 22.509/ano**, saltando para **+US\$ 29.787/ano** em **IMC = 35**.
    - **Termo quadrático `age²` (+US\$ 4,31, $p < 0{,}001$):** captura aceleração não linear dos custos com o envelhecimento — o impacto marginal anual sobe de ~US\$ 176/ano aos 30 anos para ~US\$ 349/ano aos 50 anos.
    - **Dependentes (`children`):** +US\$ 755,97 por dependente ($p < 0{,}001$). Os termos lineares `age` e `bmi` permanecem no modelo pelo **princípio da hierarquia marginal**.

### Slide 10 — Tópico 6: Comparação das Métricas — Tabela Completa (`09:35–10:30` | 55 s)
- **Objetivo da fala:** Mostrar a evolução passo a passo em CV 5-fold no treino e a vitória consistente de M3 nas 5 métricas do Conjunto de Teste selado.
- **Roteiro de raciocínio:**
  - Comece pela tabela inferior (seleção estritamente no treino via CV 5-fold): podar `sex` e `region` já melhora AIC, BIC e RMSE de CV; incluir `bmi × smoker` derruba o RMSE de CV em mais de **US\$ 1.150** (de US\$ 6.112 para US\$ 4.953); e adicionar `age²` melhora novamente $R^2$ de CV, AIC, BIC e corta quase pela metade o desvio-padrão entre folds (de US\$ 212 para US\$ 115).
  - Passe então para a tabela superior no **Conjunto de Teste selado ($n = 268$)**:
    - **M1:** $R^2 = 0{,}0951$, $R^2_{\text{aj}} = 0{,}0917$, MAE = US\$ 9.658, MSE = 166,28M, RMSE = **US\$ 12.894,78**.
    - **M2:** $R^2 = 0{,}8069$, $R^2_{\text{aj}} = 0{,}8010$, MAE = US\$ 4.177, MSE = 35,48M, RMSE = **US\$ 5.956,34**.
    - **M3:** $R^2 = 0{,}8826$, $R^2_{\text{aj}} = 0{,}8799$, MAE = US\$ 2.884, MSE = 21,57M, RMSE = **US\$ 4.644,67**.
  - Enfatize a ausência de **sobreajuste**: em M3, o RMSE no teste (US\$ 4.645) é até inferior ao de treino (US\$ 4.871) e de CV (US\$ 4.913), usando **menos termos que M2** (6 vs. 8) e reduzindo o AIC em 478 pontos.

### Slide 11 — Tópico 6: Avaliação Preditiva Visual no Conjunto de Teste (`10:30–11:15` | 45 s)
- **Objetivo da fala:** Traduzir a melhoria numérica em evidência visual imediata no gráfico de avaliação comparativa.
- **Roteiro de raciocínio:**
  - Percorra os três gráficos superiores (*Observado vs. Previsto* no teste): em M1, as previsões ficam presas abaixo de US\$ 20 mil; em M2, os fumantes se dividem em duas faixas desalinhadas da diagonal ideal $y = \hat{y}$; em M3, os pontos laranja alinham-se de forma precisa sobre a diagonal ideal!
  - Nos gráficos de barras inferiores, destaque o alinhamento entre Treino, CV 5-fold e Teste: **redução de 64,0% no RMSE frente a M1** e **22,0% frente a M2**, confirmando generalização robusta fora da amostra.
  - **Frase de transição (para o Bloco 4):** *"Com todas as métricas e gráficos sobre a mesa, vamos à nossa discussão crítica, à justificativa formal do modelo recomendado e às limitações do estudo."*

---

## Bloco 4 — Discussão Crítica, Modelo Recomendado, Conclusões e Limitações (11:15–15:00 | 3 min 45 s)

> **Cobertura:** Slides 12 a 14 — **Tópico 7** (Discussão e Justificativa do Modelo Recomendado) e **Tópico 8** (Conclusões e Limitações).

### Slide 12 — Tópico 7: Discussão Crítica e Justificativa do Modelo Recomendado (`11:15–12:55` | 1 min 40 s)
- **Objetivo da fala:** Responder criticamente às questões da Seção 8, justificar M3 por critérios compostos e distinguir os três conceitos estatísticos centrais + não-causalidade.
- **Roteiro de raciocínio:**
  - **Por que recomendamos o Modelo Múltiplo Alternativo (M3)?** Nunca escolhemos um modelo apenas pelo $R^2$ de treinamento. M3 vence por **evidências convergentes**: melhor desempenho fora da amostra ($R^2 = 0{,}8826$, RMSE = US\$ 4.644,67), **maior parcimônia** que M2 (6 termos vs. 8), menor AIC/BIC, eliminação da heterocedasticidade estrutural de M2 (Breusch-Pagan $p = 0{,}5157$), ausência de multicolinearidade real (VIF centrado = 1,28) e interpretabilidade direta em dólares.
  - Explicite a **distinção conceitual obrigatória** entre os três pilares:
    1. **Significância estatística:** avalia se o coeficiente difere de zero ($p < 0{,}05$). Em M1, `age` tem $p < 0{,}001$, mas isso não salva o modelo do subajuste.
    2. **Relevância prática:** avalia a magnitude financeira/atuarial em USD. O efeito combinado de `bmi × smoker` (+US\$ 1.456 por ponto de IMC em fumantes) redefine completamente a precificação de risco acima de IMC = 30.
    3. **Desempenho preditivo:** avalia o erro real em dados inéditos (MAE, MSE, RMSE no Conjunto de Teste selado), onde M3 entrega economia de US\$ 1.312 de RMSE sobre M2 sem sobreajuste.
  - **Cautela inferencial (Associação ≠ Causalidade):** feche o slide enfatizando que, apesar do $R^2$ alto e de todos os testes significativos, trata-se de um **estudo observacional de corte transversal**. Associações estatísticas e bom desempenho preditivo **não demonstram, isoladamente, relações de causa e efeito**, pois variáveis clínicas e socioeconômicas não observadas podem atuar como confundidores.

### Slide 13 — Tópico 8: Conclusões, Limitações e Trabalhos Futuros (`12:55–14:30` | 1 min 35 s)
- **Objetivo da fala:** Responder objetivamente à questão de pesquisa, apresentar limitações com honestidade científica e propor próximos passos coerentes.
- **Roteiro de raciocínio:**
  - **Conclusões:** respondemos ao objetivo geral demonstrando que o **Custo Médico Individual** é fortemente associado ao tabagismo modulado pelo IMC (`bmi × smoker`), à aceleração quadrática da idade (`age²`) e ao número de dependentes (`children`), enquanto sexo e região não acrescentam poder explicativo relevante. O **Modelo Múltiplo Alternativo (M3)** é a especificação recomendada, construída com disciplina anti-Vazamento de Dados e 100% reproduzível em Python.
  - **Limitações honestas do estudo:**
    1. **Resíduos assimétricos à direita:** eventos médicos atípicos em não fumantes mantêm a rejeição de Shapiro-Wilk ($p < 0{,}001$), exigindo cautela em intervalos de predição individuais baseados em normalidade exata.
    2. **Variáveis clínicas omitidas:** a base não inclui comorbidades, doenças crônicas, histórico de internações ou cobertura contratual — o que explica os ~11,7% restantes da variância no teste.
    3. **Escopo da base:** trata-se de base norte-americana (Lantz, 2019); aplicação prática no mercado brasileiro exigiria recalibração local.
  - **Trabalhos futuros:** testar Modelos Lineares Generalizados (GLM família Gamma com ligação logarítmica), regressão quantílica para a cauda superior de custos (P90/P95) com intervalos por bootstrap e bases longitudinais com histórico clínico.

### Slide 14 — Encerramento e Referências Principais (`14:30–15:00` | 30 s)
- **Objetivo da fala:** Fechar com síntese de reprodutibilidade e agradecimento.
- **Roteiro de raciocínio:**
  - Reforce que todo o estudo — preparação, EDA, modelos MQO, os 6 diagnósticos, validação HC3, gráficos e tabelas — foi executado exclusivamente em Python e encontra-se integralmente reproduzível no notebook `.ipynb`, no repositório e no artigo científico em PDF.
  - Agradeça pela atenção e encerre a gravação próximo da marca exata de **15 minutos**.

---

## Checklist Rápido Antes de Gravar

- [ ] Atualizar os placeholders de equipe, instituição, curso e disciplina na Capa e no Slide 14 (via `config/metadata.json` e `python -m src.slides_builder`, ou diretamente no `.pptx`).
- [ ] Conferir se todos os integrantes testaram o áudio e a transição entre seus blocos.
- [ ] Ensaiar uma vez cronometrando para garantir duração final entre **13 e 16 minutos** (folga confortável dentro da janela de **12 a 18 minutos**).
- [ ] Manter o foco na explicação do **raciocínio estatístico** — **não ler código nem ler slides** palavra por palavra.
