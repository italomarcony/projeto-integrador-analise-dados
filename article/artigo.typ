// ============================================================================
// Artigo Científico — Projeto Integrador de Análise de Dados
// Compilado dinamicamente via Typst consumindo artifacts/results.json,
// config/metadata.json e artifacts/figures/*.png (ADR-0001).
// ============================================================================

#let results = if "results_json" in sys.inputs {
  json(bytes(sys.inputs.at("results_json")))
} else {
  json(sys.inputs.at("results_path", default: "/artifacts/results.json"))
}

#let meta = if "metadata_json" in sys.inputs {
  json(bytes(sys.inputs.at("metadata_json")))
} else {
  json(sys.inputs.at("metadata_path", default: "/config/metadata.json"))
}

// ----------------------------------------------------------------------------
// Helpers de formatação numérica no padrão brasileiro (ABNT)
// ----------------------------------------------------------------------------
#let fmt_int_str(n_str) = {
  let neg = n_str.starts-with("-")
  let digits = if neg { n_str.slice(1) } else { n_str }
  let len = digits.len()
  let out = ""
  for i in range(len) {
    if i > 0 and calc.rem(len - i, 3) == 0 {
      out += "."
    }
    out += digits.at(i)
  }
  if neg { "−" + out } else { out }
}

#let fmt_int(val) = fmt_int_str(str(int(calc.round(val))))

#let fmt_dec(val, digits: 2) = {
  let neg = val < 0
  let abs_val = calc.abs(val)
  let factor = calc.pow(10, digits)
  let scaled = int(calc.round(abs_val * factor))
  let int_part = calc.quo(scaled, int(factor))
  let frac_part = calc.rem(scaled, int(factor))
  let frac_str = str(frac_part)
  while frac_str.len() < digits {
    frac_str = "0" + frac_str
  }
  let sign = if neg and scaled != 0 { "−" } else { "" }
  if digits == 0 {
    sign + fmt_int_str(str(int_part))
  } else {
    sign + fmt_int_str(str(int_part)) + "," + frac_str
  }
}

#let fmt_usd(val, digits: 2) = {
  if val < 0 {
    "−US$ " + fmt_dec(calc.abs(val), digits: digits)
  } else {
    "US$ " + fmt_dec(val, digits: digits)
  }
}

#let fmt_pct(val, digits: 1) = fmt_dec(val, digits: digits) + "%"

#let fmt_p(val) = {
  if val < 0.001 {
    "< 0,001"
  } else {
    fmt_dec(val, digits: 4)
  }
}

#let fmt_sci_or_int(val) = {
  if calc.abs(val) >= 1000000 {
    fmt_dec(val / 1000000.0, digits: 2) + " × 10⁶"
  } else {
    fmt_dec(val, digits: 2)
  }
}

#let fmt_mode(obj, is_int: false) = {
  if obj.mode == none {
    "Amodal"
  } else if is_int {
    fmt_int(obj.mode)
  } else {
    fmt_dec(obj.mode)
  }
}

#let fmt_hc3_conc(homo) = (
  str(homo.hc3_concordant_params)
    + "/"
    + str(homo.hc3_total_params)
    + " ("
    + fmt_pct(homo.hc3_concordance_rate * 100, digits: 0)
    + ")"
)

// Atalhos para os principais nós do contrato JSON
#let ds = results.dataset
#let aud = results.audit
#let desc_q = results.descriptive.quantitative
#let desc_c = results.descriptive.categorical
#let chg_cat = results.descriptive.charges_by_category
#let corr_p = results.correlations.pearson
#let corr_s = results.correlations.spearman
#let eda_q = results.correlations.eda_questions
#let cat_assoc = results.correlations.categorical_associations_with_charges
#let spl = results.split
#let m1 = results.models.M1
#let m2 = results.models.M2
#let m3 = results.models.M3
#let m3_sel = results.models.m3_selection_cv
#let d1 = results.diagnostics.M1
#let d2 = results.diagnostics.M2
#let d3 = results.diagnostics.M3
#let ev = results.test_evaluation
#let ev1 = ev.models.M1
#let ev2 = ev.models.M2
#let ev3 = ev.models.M3

// ----------------------------------------------------------------------------
// Configuração tipográfica acadêmica (ABNT / SBC limpo)
// ----------------------------------------------------------------------------
#let navy = rgb("#1B365D")
#let slate = rgb("#334155")
#let muted = rgb("#64748B")
#let stripe_bg = rgb("#F5F7FA")
#let box_bg = rgb("#F8FAFC")
#let rule_col = rgb("#CBD5E1")

#set document(
  title: meta.title,
  author: meta.authors.map(a => a.name),
)

#set page(
  paper: "a4",
  margin: (top: 2.1cm, bottom: 1.9cm, left: 2.1cm, right: 2.1cm),
  header: context {
    if counter(page).get().first() > 1 {
      set text(size: 7.8pt, fill: muted)
      grid(
        columns: (1fr, auto),
        align: (left, right),
        emph[Determinantes do Custo Médico Individual — Regressão Linear em Python],
        [#meta.discipline],
      )
      v(-4pt)
      line(length: 100%, stroke: 0.4pt + rule_col)
    }
  },
  footer: context {
    set text(size: 8pt, fill: muted)
    line(length: 100%, stroke: 0.4pt + rule_col)
    v(-5pt)
    grid(
      columns: (1fr, auto),
      align: (left, right),
      [#meta.institution • #meta.city, #meta.year],
      [Página #counter(page).display("1") de #counter(page).final().first()],
    )
  },
)

#set text(
  font: "Libertinus Serif",
  size: 9.5pt,
  lang: "pt",
  region: "br",
  fill: rgb("#111827"),
)

#set par(
  justify: true,
  leading: 0.56em,
  spacing: 0.62em,
)

#set heading(numbering: "1.1.")

#show heading.where(level: 1): it => {
  v(0.75em, weak: true)
  block(sticky: true, width: 100%)[
    #set text(size: 11.2pt, weight: "bold", fill: navy)
    #if it.numbering != none {
      counter(heading).display()
      h(0.45em)
    }
    #it.body
    #v(-4pt)
    #line(length: 100%, stroke: 0.65pt + navy.lighten(60%))
  ]
  v(0.25em, weak: true)
}

#show heading.where(level: 2): it => {
  v(0.55em, weak: true)
  block(sticky: true)[
    #set text(size: 9.9pt, weight: "bold", fill: slate)
    #counter(heading).display()
    #h(0.4em)
    #it.body
  ]
  v(0.2em, weak: true)
}

#show heading.where(level: 3): it => {
  v(0.35em, weak: true)
  block(sticky: true)[
    #set text(size: 9.3pt, weight: "bold", fill: slate)
    #it.body
  ]
  v(0.15em, weak: true)
}

#set figure(gap: 0.45em)
#show figure.caption: it => {
  set text(size: 8.1pt, fill: slate)
  set par(justify: true, leading: 0.45em)
  align(left)[
    #strong[#it.supplement #context it.counter.display(it.numbering) —] #it.body
  ]
}

#show table: set text(size: 7.7pt)
#show table: set par(justify: false, leading: 0.4em)

// Helper para tabelas no estilo booktabs acadêmico
#let academic_table(columns: auto, align: auto, header: (), rows: ()) = {
  table(
    columns: columns,
    align: align,
    inset: (x: 4.5pt, y: 3.4pt),
    stroke: (x, y) => (
      top: if y == 0 { 1pt + navy } else if y == 1 { 0.6pt + navy } else { none },
      bottom: if y == rows.len() { 1pt + navy } else { 0.25pt + rgb("#E2E8F0") },
      left: none,
      right: none,
    ),
    fill: (_, y) => if y == 0 { rgb("#EEF2F7") } else if calc.rem(y, 2) == 0 { stripe_bg } else { white },
    table.header(..header.map(h => strong(text(fill: navy)[#h]))),
    ..rows.flatten(),
  )
}

// Helper para rótulos legíveis dos coeficientes
#let param_label(key) = {
  let labels = (
    "const": "Intercepto (β₀)",
    "age": "Idade (age)",
    "bmi": "IMC (bmi)",
    "children": "Dependentes (children)",
    "smoker_yes": "Fumante (smoker_yes)",
    "sex_male": "Sexo masculino (sex_male)",
    "region_northwest": "Região Noroeste",
    "region_southeast": "Região Sudeste",
    "region_southwest": "Região Sudoeste",
    "bmi_smoker": "Interação (bmi × smoker)",
    "age_sq": "Idade² (age²)",
  )
  labels.at(key, default: key)
}

#let coef_rows(model_obj, order) = {
  order.map(k => {
    let c = model_obj.coefficients.at(k)
    let cl = c.classic
    let hc = c.hc3
    (
      param_label(k),
      fmt_dec(c.estimate, digits: 2),
      fmt_dec(cl.se, digits: 2),
      fmt_dec(hc.se, digits: 2),
      fmt_dec(cl.t_stat, digits: 2),
      fmt_p(cl.p_value),
      fmt_p(hc.p_value),
      "[" + fmt_dec(cl.ci_lower, digits: 1) + "; " + fmt_dec(cl.ci_upper, digits: 1) + "]",
      "[" + fmt_dec(hc.ci_lower, digits: 1) + "; " + fmt_dec(hc.ci_upper, digits: 1) + "]",
    )
  })
}

// ============================================================================
// CABEÇALHO DO ARTIGO
// ============================================================================
#align(center)[
  #text(size: 8.2pt, weight: "bold", fill: navy, tracking: 0.4pt)[
    #upper(meta.institution) • #meta.course
  ]
  #v(2pt)
  #text(size: 13.8pt, weight: "bold", fill: navy)[#meta.title]
  #v(3pt)
  #text(size: 9.2pt, style: "italic", fill: slate)[#meta.subtitle]
  #v(6pt)
  #grid(
    columns: meta.authors.len(),
    column-gutter: 12pt,
    ..meta.authors.map(a => align(center)[
      #text(size: 8.8pt, weight: "bold")[#a.name] \
      #text(size: 7.6pt, fill: muted)[#a.affiliation] \
      #text(size: 7.4pt, fill: navy)[#a.email]
    ])
  )
  #v(4pt)
  #text(size: 8pt, fill: muted)[
    #if meta.at("professor", default: "") != "" [
      #meta.discipline • Orientação: #meta.professor • #meta.city, #meta.year
    ] else [
      #meta.discipline • #meta.city, #meta.year
    ]
  ]
]

#v(5pt)

// ============================================================================
// RESUMO E PALAVRAS-CHAVE (estritamente 150–250 palavras; 3–5 palavras-chave)
// ============================================================================
#block(
  width: 100%,
  fill: box_bg,
  stroke: (left: 2.5pt + navy, rest: 0.4pt + rule_col),
  inset: (x: 10pt, y: 7.5pt),
  radius: 2pt,
)[
  #set text(size: 8.7pt)
  #set par(leading: 0.5em, spacing: 0.45em, justify: true)
  #text(weight: "bold", fill: navy, size: 9.2pt)[Resumo]

  Este estudo investiga os determinantes demográficos, antropométricos e comportamentais associados ao Custo Médico Individual anual de Beneficiários de planos de saúde nos Estados Unidos, comparando o poder explicativo, a adequação diagnóstica e o desempenho preditivo de três especificações de regressão linear implementadas integralmente em Python. A Base Bruta pública (#fmt_int(ds.n_raw) registros) passou por auditoria de integridade e remoção de #fmt_int(aud.exact_duplicates_count) duplicata exata, resultando na Base Tratada com #fmt_int(ds.n_clean) Beneficiários, dividida deterministicamente em Conjunto de Treinamento (#fmt_int(spl.n_train)\; 80%) e Conjunto de Teste (#fmt_int(spl.n_test)\; 20%) sem Vazamento de Dados. Estimaram-se por Mínimos Quadrados Ordinários, na escala original em dólares americanos (USD), o Modelo Simples (M1, idade), o Modelo Múltiplo Padrão (M2, seis preditores aditivos) e o Modelo Múltiplo Alternativo (M3, seleção parcimoniosa com interação IMC × tabagismo e termo quadrático da idade, definida exclusivamente via diagnósticos e validação cruzada 5-fold no treino). Aplicou-se bateria completa de seis diagnósticos (α = 5%) complementada por Erro-Padrão Robusto (HC3). No Conjunto de Teste, M1 obteve R² = #fmt_dec(ev1.r2, digits: 4) e RMSE = #fmt_usd(ev1.rmse)\; M2 alcançou R² = #fmt_dec(ev2.r2, digits: 4) e RMSE = #fmt_usd(ev2.rmse)\; e M3 atingiu R² = #fmt_dec(ev3.r2, digits: 4), MAE = #fmt_usd(ev3.mae) e RMSE = #fmt_usd(ev3.rmse), reduzindo o RMSE em #fmt_pct(ev.rmse_reduction_m3_vs_m2_pct, digits: 2) frente a M2 e #fmt_pct(ev.rmse_reduction_m3_vs_m1_pct, digits: 2) frente a M1. Conclui-se que M3 oferece o melhor equilíbrio entre parcimônia, robustez inferencial e generalização, ressaltando que associações observacionais não implicam causalidade.

  #strong[Palavras-chave:] Regressão linear múltipla; Custos médicos individuais; Diagnóstico de resíduos; Erros-padrão robustos HC3; Ciência de dados em Python.
]

#v(3pt)

// ============================================================================
// 1. INTRODUÇÃO
// ============================================================================
= Introdução

A sustentabilidade econômico-financeira dos sistemas de saúde suplementar depende criticamente da compreensão quantitativa dos fatores associados às despesas assistenciais individuais. Em mercados securitários marcados por elevada assimetria de gastos — nos quais uma fração reduzida de segurados concentra parcela desproporcional dos gastos assistenciais totais —, modelos estatísticos transparentes e auditáveis constituem instrumentos centrais para precificação atuarial, planejamento de reservas técnicas e desenho de programas preventivos @lantz2019 @gujarati2011. Entretanto, especificações lineares excessivamente simplistas frequentemente falham em capturar efeitos não aditivos entre fatores de risco, gerando vieses sistemáticos de previsão e violações severas dos pressupostos clássicos de regressão @montgomery2021.

Justifica-se a relevância aplicada e metodológica desta pesquisa sob duas perspectivas complementares. Do ponto de vista substantivo, quantificar como idade, índice de massa corporal (IMC), composição familiar e tabagismo se associam ao *Custo Médico Individual* permite avaliar tanto a magnitude financeira quanto a interação prática de fatores comportamentais e demográficos modificáveis ou observáveis. Do ponto de vista estatístico e computacional, o estudo demonstra como um fluxo inteiramente reproduzível em Python — integrando auditoria de dados, análise exploratória, estimação por Mínimos Quadrados Ordinários (MQO), diagnóstico sistemático de resíduos, inferência com *Erro-Padrão Robusto (HC3)* e validação fora da amostra sem *Vazamento de Dados* — conduz a decisões de modelagem rigorosamente fundamentadas, evitando tanto o subajuste quanto o sobreajuste.

Diante desse contexto, formula-se o seguinte *problema de pesquisa*: quais fatores demográficos, antropométricos e comportamentais estão associados ao *Custo Médico Individual* de *Beneficiários* de planos de saúde, e em que medida especificações progressivamente mais informativas de regressão linear em Python aprimoram a capacidade explicativa, a adequação aos pressupostos estatísticos e o desempenho preditivo em dólares americanos (USD)?

O *objetivo geral* da pesquisa é desenvolver, diagnosticar e comparar três modelos de regressão linear em Python para explicar e prever o *Custo Médico Individual* na *Base Tratada* de *Beneficiários*. Desdobram-se quatro *objetivos específicos*: (i) auditar e preparar a *Base Bruta* garantindo integridade, documentação de transformações e separação estrita entre *Conjunto de Treinamento* e *Conjunto de Teste*; (ii) conduzir análise estatística descritiva, visual e correlacional para mapear padrões, valores extremos e interações candidatas; (iii) estimar e interpretar o *Modelo Simples (M1)*, o *Modelo Múltiplo Padrão (M2)* e o *Modelo Múltiplo Alternativo (M3)*, submetendo-os à bateria completa de seis diagnósticos estatísticos e à verificação via *Erro-Padrão Robusto (HC3)*; e (iv) comparar os modelos em métricas equivalentes na escala original (USD) para fundamentar a recomendação técnica do modelo mais adequado.

A variável resposta investigada é o *Custo Médico Individual* (`charges`), mensurado de forma quantitativa contínua em dólares americanos anuais. As seis variáveis explicativas candidatas compreendem três preditores numéricos — idade (`age`, em anos), índice de massa corporal (`bmi`, em kg/m²) e número de dependentes cobertos (`children`) — e três preditores categóricos — condição de tabagismo (`smoker`), sexo biológico (`sex`) e região de residência nos EUA (`region`). Como a resposta é contínua e busca-se simultaneamente interpretabilidade paramétrica e previsão em USD, adotou-se a *regressão linear* (simples e múltipla).

A partir da literatura atuarial e epidemiológica @lantz2019, estabeleceram-se quatro *hipóteses iniciais*: (*H1*) o *Custo Médico Individual* associa-se positivamente à idade do *Beneficiário*; (*H2*) o tabagismo constitui o fator de maior magnitude associada à elevação dos custos médicos; (*H3*) a associação do IMC com o custo não é puramente aditiva, sendo fortemente amplificada entre *Beneficiários* fumantes (interação `bmi × smoker`); e (*H4*) variáveis demográficas como sexo e região geográfica apresentam contribuição líquida reduzida após o controle por idade, IMC, dependentes e tabagismo.

// ============================================================================
// 2. FUNDAMENTAÇÃO TEÓRICA
// ============================================================================
= Fundamentação Teórica

A regressão linear modela o valor esperado condicional de uma variável resposta quantitativa $Y$ como função linear dos parâmetros desconhecidos $bold(beta)$ associados a um vetor de variáveis explicativas @gujarati2011 @montgomery2021. Na forma simples, com um único regressor $X_1$, tem-se $Y_i = beta_0 + beta_1 X_(i 1) + epsilon_i$. Na forma múltipla, para $n$ observações e $p$ preditores (incluindo variáveis indicadoras *dummy*, termos polinomiais ou interações), a especificação matricial assume:
$ bold(y) = bold(X) bold(beta) + bold(epsilon), quad bold(y) in RR^n, quad bold(X) in RR^(n times (p+1)), quad bold(beta) in RR^(p+1). $
Pelo método dos Mínimos Quadrados Ordinários (MQO), o vetor de estimadores $hat(bold(beta)) = (bold(X)^top bold(X))^(-1) bold(X)^top bold(y)$ minimiza a soma dos quadrados dos resíduos $sum_(i=1)^n e_i^2$, onde $e_i = y_i - hat(y)_i$ @kutner2005. Sob as hipóteses clássicas de Gauss-Markov — (1) linearidade nos parâmetros, (2) posto completo de $bold(X)$ (ausência de multicolinearidade perfeita), (3) média condicional nula $EE[bold(epsilon) | bold(X)] = bold(0)$, (4) homocedasticidade $op("Var")(epsilon_i | bold(X)) = sigma^2$ e (5) ausência de autocorrelação $op("Cov")(epsilon_i, ε_j | bold(X)) = 0$ para $i eq.not j$ —, o estimador MQO é o Melhor Estimador Linear Não Viesado (MELNV) @gujarati2011. Adicionando-se a hipótese de normalidade dos erros $bold(epsilon) | bold(X) tilde cal(N)(bold(0), sigma^2 bold(I))$, obtêm-se distribuições exatas $t$ de Student e $F$ de Snedecor em amostras finitas; em amostras grandes, o Teorema Central do Limite (TCL) assegura a consistência e a normalidade assintótica de $hat(bold(beta))$ mesmo sob desvios moderados de normalidade dos erros @fox2016.

Quando a variância condicional dos erros varia com os regressores (heterocedasticidade), o estimador pontual $hat(bold(beta))$ permanece não viesado e consistente, mas a matriz de covariância clássica $hat(sigma)^2 (bold(X)^top bold(X))^(-1)$ torna-se viesada, invalidando erros-padrão, intervalos de confiança e valores-$p$ usuais @white1980. Para assegurar inferência válida, adota-se o *Erro-Padrão Robusto (HC3)* proposto por #cite(<mackinnon1985>, form: "prose") e recomendado por #cite(<long2000>, form: "prose") por apresentar desempenho superior em amostras finitas e maior proteção contra observações de alta alavancagem $h_(i i)$:
$ hat(op("Var"))_("HC3")(hat(bold(beta))) = (bold(X)^top bold(X))^(-1) bold(X)^top op("diag")( e_i^2 / (1 - h_(i i))^2 ) bold(X) (bold(X)^top bold(X))^(-1). $

A verificação sistemática dos pressupostos combina recursos gráficos e testes formais @fox2016 @montgomery2021: (a) *linearidade*, avaliada por gráficos de resíduos versus valores ajustados com curva suavizada LOWESS; (b) *normalidade dos resíduos*, investigada por gráficos quantil-quantil (Q-Q plot) e pelo teste de Shapiro-Wilk @shapiro1965, lembrando que o pressuposto refere-se aos erros do modelo e não às variáveis originais; (c) *homocedasticidade*, testada via estatística multiplicador de Lagrange de Breusch-Pagan @breusch1979 e confrontada com HC3; (d) *multicolinearidade*, quantificada pelo Fator de Inflação da Variância $"VIF"_j = 1 / (1 - R_j^2)$, distinguindo colinearidade substantiva de colinearidade puramente estrutural induzida por termos quadráticos ou de interação não centrados @kutner2005; (e) *independência serial*, checada pela estatística de Durbin-Watson $op("DW") in [0, 4]$ @durbin1950 @durbin1951 em conjunto com o desenho transversal da amostra; e (f) *observações influentes*, identificadas pela Distância de Cook $D_i$ @cook1977, comparada aos limiares exploratório $4/n$ e crítico $D_i > 1","0$.

Para avaliação e comparação justa de modelos na mesma escala da variável resposta, empregam-se medidas complementares de qualidade de ajuste, parcimônia e erro preditivo fora da amostra @james2021: o coeficiente de determinação $R^2$ e sua versão penalizada por graus de liberdade $R^2_"aj" = 1 - (1 - R^2)(n - 1)/(n - p - 1)$; os critérios de informação de Akaike (AIC) @akaike1974 e Bayesiano (BIC) @schwarz1978, nos quais menores valores indicam melhor compromisso entre verossimilhança e parcimônia; e as métricas de erro preditivo Erro Absoluto Médio (MAE), Erro Quadrático Médio (MSE) e Raiz do Erro Quadrático Médio (RMSE). Enquanto o MAE reflete o desvio absoluto médio em USD com peso linear, o RMSE penaliza mais severamente erros grandes, sendo especialmente informativo em distribuições de custos com cauda superior pesada. A validação cruzada $k$-fold no *Conjunto de Treinamento* estima a variabilidade de generalização antes de qualquer consulta ao *Conjunto de Teste*, prevenindo *Vazamento de Dados* @james2021.

// ============================================================================
// 3. METODOLOGIA
// ============================================================================
= Metodologia

== Fonte de Dados, Auditoria e Preparação

Utilizou-se o conjunto público *Medical Cost Personal Dataset* (`insurance.csv`), difundido por #cite(<lantz2019>, form: "prose") e obtido do repositório público aberto `stedy/Machine-Learning-with-R-datasets` auditado por soma criptográfica SHA-256 @lantz_insurance_dataset. A *Base Bruta* contém #fmt_int(ds.n_raw) registros e sete colunas: três variáveis explicativas numéricas (`age`, `bmi`, `children`), três categóricas (`sex`, `smoker`, `region`) e a variável resposta `charges` (*Custo Médico Individual*, em USD).

A etapa de preparação foi executada inteiramente em Python utilizando `pandas` @mckinney2010 e `numpy` @harris2020, seguindo protocolo determinístico de quatro passos documentados: (1) validação de esquema e tipagem (`int64` para `age` e `children`, `float64` para `bmi` e `charges`, texto padronizado para categóricas); (2) verificação de valores ausentes (#fmt_int(aud.total_missing) ocorrências em todas as colunas) e inconsistências de domínio (#fmt_int(aud.consistency_checks.inconsistent_records_count) registros inválidos quanto a faixa etária adulta, IMC positivo, dependentes não negativos, custos positivos e categorias válidas); (3) detecção e remoção de #fmt_int(aud.exact_duplicates_count) duplicata exata na *Base Bruta* (índice bruto #fmt_int(aud.duplicate_records.at(0).raw_row_index): *Beneficiário* de #fmt_int(aud.duplicate_records.at(0).age) anos, sexo masculino, IMC #fmt_dec(aud.duplicate_records.at(0).bmi), #fmt_int(aud.duplicate_records.at(0).children) dependentes, não fumante, região Noroeste e custo #fmt_usd(aud.duplicate_records.at(0).charges)), consolidando a *Base Tratada* com #fmt_int(ds.n_clean) *Beneficiários* únicos; e (4) inspeção de valores extremos pela regra de Tukey ($1","5 times "IQR"$), que sinalizou #fmt_int(aud.extremes_iqr.charges.count) casos (#fmt_pct(aud.extremes_iqr.charges.percentage)) acima da cerca superior de `charges` (#fmt_usd(aud.extremes_iqr.charges.upper_fence)) e #fmt_int(aud.extremes_iqr.bmi.count) casos (#fmt_pct(aud.extremes_iqr.bmi.percentage)) acima de #fmt_dec(aud.extremes_iqr.bmi.upper_fence, digits: 2) kg/m² em `bmi`. Todos os valores extremos foram preservados integralmente por corresponderem a perfis clínicos e atuariais reais (em especial fumantes com obesidade), cuja exclusão arbitrária subestimaria o risco real da carteira. Nenhuma transformação dependente de estatísticas amostrais foi aplicada antes da divisão treino/teste.

== Estratégia de Divisão, Prevenção de Vazamento e Ferramentas Python

Para garantir avaliação justa e ausência de *Vazamento de Dados*, a *Base Tratada* (#fmt_int(spl.n_total) *Beneficiários*) foi particionada via `train_test_split` do `scikit-learn` @pedregosa2011 na proporção 80%/20% com semente fixa (#raw("random_state = " + str(spl.random_state))), originando #fmt_int(spl.n_train) observações no *Conjunto de Treinamento* (#fmt_pct(spl.train_proportion * 100)) e #fmt_int(spl.n_test) no *Conjunto de Teste* (#fmt_pct(spl.test_proportion * 100)), com interseção de índices estritamente nula (#fmt_int(spl.index_overlap_count)). Todo o ciclo de estimação por MQO, diagnósticos estatísticos, validação cruzada #(m1.cv_5fold.n_splits)-fold (`KFold`, #raw("random_state = " + str(m1.cv_5fold.random_state))) e seleção de especificações ocorreu exclusivamente no *Conjunto de Treinamento*, mantendo o *Conjunto de Teste* selado até a comparação preditiva final.

As visualizações foram geradas em alta resolução (300 dpi) com `matplotlib` @hunter2007 e `seaborn` @waskom2021; testes de correlação, associação bivariada e Shapiro-Wilk empregaram `scipy.stats` @virtanen2020; estimação MQO, inferência clássica e *Erro-Padrão Robusto (HC3)*, Breusch-Pagan, VIF, Durbin-Watson e Distância de Cook foram executados via `statsmodels` @seabold2010; e a partição, validação cruzada e métricas preditivas (`r2_score`, `mean_absolute_error`, `mean_squared_error`) utilizaram `scikit-learn` @pedregosa2011.

== Especificação dos Três Modelos e Protocolo Diagnóstico

Todos os modelos foram especificados na mesma escala original do *Custo Médico Individual* (USD), assegurando comparabilidade direta em MAE, MSE, RMSE, $R^2$ e $R^2_"aj"$ sem introduzir viés de retransformação logarítmica:

- *Modelo Simples (M1)*: regressão linear simples relacionando `charges` exclusivamente à idade (`age`), estabelecendo a linha de base demográfica intuitiva com $p = #m1.n_predictors$ preditor.
- *Modelo Múltiplo Padrão (M2)*: regressão linear múltipla aditiva contemplando todas as seis variáveis explicativas da *Base Tratada* ($p = #m2.n_predictors$ regressores após codificação *dummy* com categorias de referência `sex = female`, `smoker = no` e `region = northeast` para evitar armadilha da variável fictícia).
- *Modelo Múltiplo Alternativo (M3)*: especificação refinada orientada exclusivamente pela inferência, diagnósticos residuais e validação cruzada #(m3.cv_5fold.n_splits)-fold no *Conjunto de Treinamento* ($p = #m3.n_predictors$ regressores). Removeu-se o bloco não significativo (`sex` e `region`) e incorporaram-se o termo de interação `bmi × smoker_yes` (capturando a mudança abrupta de inclinação do IMC em fumantes) e o termo quadrático `age²` (capturando a convexidade etária dos custos), mantendo os termos principais `age` e `bmi` segundo o princípio da hierarquia marginal @fox2016.

Cada modelo foi submetido aos seis diagnósticos clássicos no *Conjunto de Treinamento* ao nível de significância $alpha = 5%$ (linearidade via resíduos vs. ajustados com LOWESS; normalidade via Q-Q plot e Shapiro-Wilk; homocedasticidade via Breusch-Pagan + verificação HC3; multicolinearidade via VIF bruto e centrado; independência via Durbin-Watson + delineamento transversal; influência via Distância de Cook), reportando os oito itens interpretativos exigidos na literatura metodológica.

// ============================================================================
// 4. RESULTADOS
// ============================================================================
= Resultados

== Estatística Descritiva e Análise Exploratória

A @tab_desc sintetiza as medidas de posição, dispersão e forma das variáveis quantitativas na *Base Tratada* ($n = #fmt_int(ds.n_clean)$). A idade distribui-se de forma quase simétrica entre #fmt_int(desc_q.age.min) e #fmt_int(desc_q.age.max) anos (média #fmt_dec(desc_q.age.mean), mediana #fmt_dec(desc_q.age.median), moda #fmt_int(desc_q.age.mode) anos com #fmt_int(desc_q.age.mode_count) registros, curtose negativa platicúrtica). O IMC apresenta distribuição aproximadamente simétrica em torno de #fmt_dec(desc_q.bmi.mean) kg/m² (DP = #fmt_dec(desc_q.bmi.std)), acima do limiar clínico de obesidade ($30$ kg/m²). Quanto aos dependentes, #fmt_int(desc_q.children.mode_count) *Beneficiários* (#fmt_pct(desc_q.children.mode_count / ds.n_clean * 100, digits: 1)) não possuem filhos cobertos (moda = #fmt_int(desc_q.children.mode), mediana = #fmt_int(desc_q.children.median)). Em contraste marcante, o *Custo Médico Individual* exibe forte assimetria positiva (assimetria = #fmt_dec(desc_q.charges.skewness), curtose = #fmt_dec(desc_q.charges.kurtosis)), com média (#fmt_usd(desc_q.charges.mean)) substancialmente superior à mediana (#fmt_usd(desc_q.charges.median)) e amplitude de #fmt_usd(desc_q.charges.range). Por tratar-se de variável monetária contínua com #fmt_int(ds.n_clean) valores distintos (frequência máxima igual a #fmt_int(desc_q.charges.mode_count)), `charges` é estatisticamente *amodal*.

#figure(
  academic_table(
    columns: (1.5fr, 0.9fr, 0.9fr, 0.78fr, 0.9fr, 0.85fr, 0.85fr, 0.85fr, 0.9fr, 0.7fr),
    align: (left, right, right, right, right, right, right, right, right, right),
    header: ("Variável", "Média", "Mediana", "Moda", "Desvio-Padrão", "Mínimo", "Q1 (25%)", "Q3 (75%)", "Máximo", "Assim."),
    rows: (
      ("Idade (anos)", fmt_dec(desc_q.age.mean), fmt_dec(desc_q.age.median), fmt_mode(desc_q.age, is_int: true), fmt_dec(desc_q.age.std), fmt_dec(desc_q.age.min), fmt_dec(desc_q.age.q1), fmt_dec(desc_q.age.q3), fmt_dec(desc_q.age.max), fmt_dec(desc_q.age.skewness)),
      ("IMC (kg/m²)", fmt_dec(desc_q.bmi.mean), fmt_dec(desc_q.bmi.median), fmt_mode(desc_q.bmi), fmt_dec(desc_q.bmi.std), fmt_dec(desc_q.bmi.min), fmt_dec(desc_q.bmi.q1), fmt_dec(desc_q.bmi.q3), fmt_dec(desc_q.bmi.max), fmt_dec(desc_q.bmi.skewness)),
      ("Dependentes", fmt_dec(desc_q.children.mean), fmt_dec(desc_q.children.median), fmt_mode(desc_q.children, is_int: true), fmt_dec(desc_q.children.std), fmt_dec(desc_q.children.min), fmt_dec(desc_q.children.q1), fmt_dec(desc_q.children.q3), fmt_dec(desc_q.children.max), fmt_dec(desc_q.children.skewness)),
      ("Custo (USD)", fmt_dec(desc_q.charges.mean), fmt_dec(desc_q.charges.median), fmt_mode(desc_q.charges), fmt_dec(desc_q.charges.std), fmt_dec(desc_q.charges.min), fmt_dec(desc_q.charges.q1), fmt_dec(desc_q.charges.q3), fmt_dec(desc_q.charges.max), fmt_dec(desc_q.charges.skewness)),
    ),
  ),
  caption: [Estatísticas descritivas das variáveis quantitativas na Base Tratada ($n = #fmt_int(ds.n_clean)$ Beneficiários). Variâncias amostrais: idade = #fmt_dec(desc_q.age.variance)\; IMC = #fmt_dec(desc_q.bmi.variance)\; dependentes = #fmt_dec(desc_q.children.variance)\; custo = #fmt_sci_or_int(desc_q.charges.variance) USD². `charges` é amodal por conter #fmt_int(ds.n_clean) valores contínuos únicos. Fonte: elaboração própria a partir da Base Tratada.],
) <tab_desc>

Entre as variáveis categóricas (@fig_eda_cat), observa-se equilíbrio de sexo (#fmt_int(desc_c.sex.categories.female.count) feminino, #fmt_pct(desc_c.sex.categories.female.percentage)\; #fmt_int(desc_c.sex.categories.male.count) masculino, #fmt_pct(desc_c.sex.categories.male.percentage)) e distribuição homogênea entre as quatro regiões (Nordeste #fmt_int(desc_c.region.categories.northeast.count) [#fmt_pct(desc_c.region.categories.northeast.percentage)], Noroeste #fmt_int(desc_c.region.categories.northwest.count) [#fmt_pct(desc_c.region.categories.northwest.percentage)], Sudeste #fmt_int(desc_c.region.categories.southeast.count) [#fmt_pct(desc_c.region.categories.southeast.percentage)] e Sudoeste #fmt_int(desc_c.region.categories.southwest.count) [#fmt_pct(desc_c.region.categories.southwest.percentage)]). Os fumantes representam #fmt_pct(desc_c.smoker.categories.yes.percentage) da amostra (#fmt_int(desc_c.smoker.categories.yes.count) *Beneficiários*) contra #fmt_pct(desc_c.smoker.categories.no.percentage) de não fumantes (#fmt_int(desc_c.smoker.categories.no.count)). A @fig_eda_dist ilustra as distribuições numéricas univariadas, evidenciando a cauda longa e o caráter multimodal do *Custo Médico Individual* em torno de US\$ 10 mil e US\$ 40 mil.

#figure(
  image("/artifacts/figures/eda_distribuicoes_numericas.png", width: 73%),
  caption: [Distribuições univariadas (histogramas com densidade KDE e barras de frequência) das variáveis quantitativas na Base Tratada ($n = #fmt_int(ds.n_clean)$). Destaca-se a forte assimetria à direita de `charges` com subpopulação secundária acima de US\$ 30 mil.],
) <fig_eda_dist>

#figure(
  image("/artifacts/figures/eda_frequencias_categoricas.png", width: 78%),
  caption: [Gráficos de barras das frequências absolutas e relativas das variáveis categóricas (`smoker`, `sex` e `region`) na Base Tratada ($n = #fmt_int(ds.n_clean)$), evidenciando equilíbrio demográfico e proporção de #fmt_pct(desc_c.smoker.categories.yes.percentage) de fumantes.],
) <fig_eda_cat>

As análises bivariadas e os boxplots da @fig_eda_box revelam o contraste dominante gerado pelo tabagismo: *Beneficiários* fumantes apresentam custo médio de #fmt_usd(cat_assoc.smoker.mean_yes_usd) (mediana #fmt_usd(chg_cat.smoker.yes.median)) contra #fmt_usd(cat_assoc.smoker.mean_no_usd) (mediana #fmt_usd(chg_cat.smoker.no.median)) entre não fumantes — uma diferença média de #fmt_usd(cat_assoc.smoker.mean_diff_usd), equivalente a #fmt_dec(cat_assoc.smoker.ratio_yes_to_no) vezes o custo basal ($t_"Welch" = #fmt_dec(cat_assoc.smoker.welch_t)$, $p #fmt_p(cat_assoc.smoker.welch_p_value)$; $eta^2 = #fmt_dec(cat_assoc.smoker.eta_squared, digits: 4)$). Por sexo, a diferença de médias (#fmt_usd(cat_assoc.sex.mean_diff_usd)) é pequena e sequer atinge significância não paramétrica (Mann-Whitney $p = #fmt_p(cat_assoc.sex.mann_whitney_p_value)$, $eta^2 = #fmt_dec(cat_assoc.sex.eta_squared, digits: 4)$); por região, a variação também é marginal (Kruskal-Wallis $H = #fmt_dec(cat_assoc.region.kruskal_h)$, $p = #fmt_p(cat_assoc.region.kruskal_p_value)$, $eta^2 = #fmt_dec(cat_assoc.region.eta_squared, digits: 4)$).

#figure(
  image("/artifacts/figures/eda_boxplots_custo_categorias.png", width: 73%),
  caption: [Distribuição do Custo Médico Individual por tabagismo, sexo, região e número de dependentes na Base Tratada. O deslocamento vertical dos fumantes domina amplamente a dispersão observada nos demais agrupamentos.],
) <fig_eda_box>

A @fig_eda_disp e a @fig_eda_corr respondem diretamente às quatro questões exploratórias do estudo: (a) *maior associação com a resposta*: `smoker_yes` lidera amplamente ($r = #fmt_dec(corr_p.with_charges.smoker_yes.r, digits: 4)$, $rho = #fmt_dec(corr_s.with_charges.smoker_yes.rho, digits: 4)$), seguido por `age` ($r = #fmt_dec(corr_p.with_charges.age.r, digits: 4)$, $rho = #fmt_dec(corr_s.with_charges.age.rho, digits: 4)$) e `bmi` ($r = #fmt_dec(corr_p.with_charges.bmi.r, digits: 4)$, $rho = #fmt_dec(corr_s.with_charges.bmi.rho, digits: 4)$); (b) *relações aproximadamente lineares*: a idade mantém tendência crescente razoavelmente regular em faixas paralelas, com ligeira curvatura ascendente, ao passo que o IMC exibe forte interação com o tabagismo — entre fumantes a correlação atinge $r = #fmt_dec(eda_q.linear_relationships.bmi_charges_by_smoker.yes.pearson_r, digits: 4)$ ($p #fmt_p(eda_q.linear_relationships.bmi_charges_by_smoker.yes.pearson_p_value)$) com salto abrupto a partir de $"IMC" = 30$, enquanto entre não fumantes é apenas $r = #fmt_dec(eda_q.linear_relationships.bmi_charges_by_smoker.no.pearson_r, digits: 4)$; (c) *possíveis valores discrepantes*: os #fmt_int(eda_q.potential_outliers.charges_iqr_count) registros acima da cerca superior de Tukey em `charges` são compostos por #fmt_pct(eda_q.potential_outliers.smoker_percentage_among_charges_outliers) de fumantes, confirmando legitimidade clínica; e (d) *indícios de multicolinearidade*: as correlações pareadas entre os preditores originais são muito baixas (máximo $|r| = #fmt_dec(eda_q.multicollinearity_indicators.max_abs_pearson_between_predictors, digits: 4)$ entre `age` e `bmi`), não sugerindo colinearidade severa na especificação aditiva.

#figure(
  image("/artifacts/figures/eda_dispersao_custo_tabagismo.png", width: 85%),
  caption: [Dispersão do Custo Médico Individual versus Idade (esquerda) e IMC (direita), estratificada por condição de tabagismo. A divergência de inclinações no painel direito fundamenta diretamente a inclusão da interação `bmi × smoker` no Modelo Múltiplo Alternativo (M3).],
) <fig_eda_disp>

#figure(
  image("/artifacts/figures/eda_mapa_correlacao.png", width: 82%),
  caption: [Matrizes de correlação de Pearson ($r$) e Spearman ($rho$) na Base Tratada ($n = #fmt_int(ds.n_clean)$). As baixas correlações fora da última linha antecipam ausência de multicolinearidade substantiva entre os regressores originais.],
) <fig_eda_corr>

== Estimação e Interpretação dos Três Modelos de Regressão

Os três modelos foram estimados por MQO sobre os #fmt_int(spl.n_train) *Beneficiários* do *Conjunto de Treinamento*, mantendo o *Custo Médico Individual* em USD. A seguir apresentam-se os oito elementos obrigatórios para cada especificação.

=== Modelo Simples (M1)

1. *Formulação matemática*: $"charges"_i = beta_0 + beta_1 dot "age"_i + epsilon_i$.
2. *Variável utilizada*: exclusivamente `age` (idade do *Beneficiário* em anos), com $"gl"_("modelo") = #m1.df_model$ e $"gl"_("res") = #fmt_int(m1.df_resid)$.
3. *Justificativa da escolha*: constitui o modelo univariado de referência baseado no preditor contínuo com maior correlação marginal com `charges`, permitindo mensurar o ganho incremental ao incorporar múltiplos fatores de risco.
4. *Coeficientes, erros-padrão (clássico e HC3), testes $t$ e ICs 95%*: detalhados na @tab_m1_m2 (bloco superior).
5. *Interpretação contextualizada*: o intercepto estimado (#fmt_usd(m1.coefficients.const.estimate)) representa extrapolação algébrica para idade nula (fora do domínio amostral de #fmt_int(desc_q.age.min)–#fmt_int(desc_q.age.max) anos). A inclinação $hat(beta)_1 = #fmt_usd(m1.coefficients.age.estimate)$ indica que, em média marginal (sem controlar por tabagismo ou IMC), cada ano adicional de idade associa-se a um aumento de #fmt_usd(m1.coefficients.age.estimate) no *Custo Médico Individual* anual.
6. *Intervalos de confiança (95%)*: para `age`, o IC clássico é [#fmt_usd(m1.coefficients.age.classic.ci_lower)\; #fmt_usd(m1.coefficients.age.classic.ci_upper)] e o IC robusto HC3 é [#fmt_usd(m1.coefficients.age.hc3.ci_lower)\; #fmt_usd(m1.coefficients.age.hc3.ci_upper)], ambos estritamente positivos e praticamente idênticos.
7. *Testes de significância*: o teste $t$ para `age` ($t = #fmt_dec(m1.coefficients.age.classic.t_stat)$, $p #fmt_p(m1.coefficients.age.classic.p_value)$; $t_"HC3" = #fmt_dec(m1.coefficients.age.hc3.t_stat)$, $p #fmt_p(m1.coefficients.age.hc3.p_value)$) e o teste $F$ global ($F(#m1.df_model, #fmt_int(m1.df_resid)) = #fmt_dec(m1.global_f_test.estatistica)$, $p #fmt_p(m1.global_f_test.p_valor)$; $F_"HC3" = #fmt_dec(m1.global_f_test.hc3_f_stat)$) rejeitam $H_0$ em $alpha = 5%$ com concordância integral clássico vs. HC3 (#fmt_hc3_conc(d1.homocedasticidade)).
8. *Indicadores de ajuste (treino)*: apesar da alta significância estatística, o ajuste é muito limitado: $R^2 = #fmt_dec(m1.train_metrics.r2, digits: 4)$, $R^2_"aj" = #fmt_dec(m1.train_metrics.r2_adj, digits: 4)$, $"AIC" = #fmt_dec(m1.train_metrics.aic)$, $"BIC" = #fmt_dec(m1.train_metrics.bic)$ e erro-padrão residual $= #fmt_usd(m1.train_metrics.residual_se)$. Como evidencia a @fig_m1_reta, a reta única cruza o espaço vazio entre as faixas de não fumantes e fumantes, deixando #fmt_pct((1 - m1.train_metrics.r2) * 100, digits: 1) da variância sem explicação.

#figure(
  image("/artifacts/figures/model_m1_reta_ajustada.png", width: 70%),
  caption: [Reta ajustada do Modelo Simples (M1) sobre o Conjunto de Treinamento ($n = #fmt_int(spl.n_train)$). A estrutura estratificada dos pontos ilustra o severo viés de especificação pela omissão do tabagismo.],
) <fig_m1_reta>

=== Modelo Múltiplo Padrão (M2)

1. *Formulação matemática*: $"charges"_i = beta_0 + beta_1 "age"_i + beta_2 "bmi"_i + beta_3 "children"_i + beta_4 "smoker"_"yes",i + beta_5 "sex"_"male",i + beta_6 "reg"_"NW",i + beta_7 "reg"_"SE",i + beta_8 "reg"_"SW",i + epsilon_i$.
2. *Variáveis utilizadas*: todos os seis preditores da *Base Tratada* ($p = #m2.n_predictors$ regressores, $"gl"_("res") = #fmt_int(m2.df_resid)$), com categorias de referência `sex = female`, `smoker = no` e `region = northeast`.
3. *Justificativa da escolha*: representa a regressão linear múltipla aditiva padrão com todo o conjunto de variáveis disponíveis, permitindo quantificar efeitos parciais *ceteris paribus* e testar a significância conjunta de cada bloco explicativo.
4. *Coeficientes, erros-padrão, testes $t$ e ICs 95%*: apresentados na @tab_m1_m2 (bloco inferior).
5. *Interpretação contextualizada*: mantendo constantes os demais preditores, ser fumante associa-se a um acréscimo médio de #fmt_usd(m2.coefficients.smoker_yes.estimate) anuais; cada unidade adicional de IMC associa-se a #fmt_usd(m2.coefficients.bmi.estimate)\; cada ano adicional de idade a #fmt_usd(m2.coefficients.age.estimate)\; e cada dependente adicional a #fmt_usd(m2.coefficients.children.estimate). Sexo masculino (#fmt_usd(m2.coefficients.sex_male.estimate)) e as três dummies regionais (#fmt_usd(m2.coefficients.region_northwest.estimate) a #fmt_usd(m2.coefficients.region_southeast.estimate)) exibem efeitos pequenos cujos ICs 95% cruzam zero.
6. *Intervalos de confiança (95%)*: sob HC3, observa-se alargamento relevante especialmente em `smoker_yes` (EP sobe de #fmt_dec(m2.coefficients.smoker_yes.classic.se) para #fmt_dec(m2.coefficients.smoker_yes.hc3.se), IC HC3 [#fmt_usd(m2.coefficients.smoker_yes.hc3.ci_lower)\; #fmt_usd(m2.coefficients.smoker_yes.hc3.ci_upper)]), reflexo da heterocedasticidade detectada no diagnóstico.
7. *Testes de significância*: o teste $F$ global rejeita fortemente $H_0$ ($F(#m2.df_model, #fmt_int(m2.df_resid)) = #fmt_dec(m2.global_f_test.estatistica)$, $p #fmt_p(m2.global_f_test.p_valor)$; $F_"HC3" = #fmt_dec(m2.global_f_test.hc3_f_stat)$). Individualmente, `age`, `bmi`, `children` e `smoker_yes` são altamente significativos ($p < 0","001$), ao passo que `sex_male` ($p = #fmt_p(m2.coefficients.sex_male.classic.p_value)$) e as dummies de `region` ($p >= #fmt_p(calc.min(m2.coefficients.region_northwest.classic.p_value, m2.coefficients.region_southeast.classic.p_value, m2.coefficients.region_southwest.classic.p_value))$) não atingem significância em $alpha = 5%$ — com concordância de #d2.homocedasticidade.hc3_concordant_params/#d2.homocedasticidade.hc3_total_params parâmetros entre erros-padrão clássico e HC3.
8. *Indicadores de ajuste (treino)*: salto expressivo sobre M1, alcançando $R^2 = #fmt_dec(m2.train_metrics.r2, digits: 4)$, $R^2_"aj" = #fmt_dec(m2.train_metrics.r2_adj, digits: 4)$, $"AIC" = #fmt_dec(m2.train_metrics.aic)$, $"BIC" = #fmt_dec(m2.train_metrics.bic)$ e erro-padrão residual $= #fmt_usd(m2.train_metrics.residual_se)$.

#figure(
  academic_table(
    columns: (1.75fr, 0.78fr, 0.65fr, 0.65fr, 0.58fr, 0.68fr, 0.68fr, 1.38fr, 1.38fr),
    align: (left, right, right, right, right, right, right, center, center),
    header: ("Modelo / Parâmetro", "Estimativa", "EP Cláss.", "EP HC3", "Estat. t", "p Cláss.", "p HC3", "IC 95% Clássico", "IC 95% HC3"),
    rows: (
      (table.cell(colspan: 9, fill: rgb("#E2E8F0"), align: left)[#strong[Modelo Simples (M1) — Treino ($n = #fmt_int(m1.n_obs_train)$): $R^2 = #fmt_dec(m1.train_metrics.r2, digits: 4)$, $R^2_"aj" = #fmt_dec(m1.train_metrics.r2_adj, digits: 4)$, $F(#m1.df_model, #fmt_int(m1.df_resid)) = #fmt_dec(m1.global_f_test.estatistica)$ ($p #fmt_p(m1.global_f_test.p_valor)$)]],),
      ..coef_rows(m1, ("const", "age")),
      (table.cell(colspan: 9, fill: rgb("#E2E8F0"), align: left)[#strong[Modelo Múltiplo Padrão (M2) — Treino ($n = #fmt_int(m2.n_obs_train)$): $R^2 = #fmt_dec(m2.train_metrics.r2, digits: 4)$, $R^2_"aj" = #fmt_dec(m2.train_metrics.r2_adj, digits: 4)$, $F(#m2.df_model, #fmt_int(m2.df_resid)) = #fmt_dec(m2.global_f_test.estatistica)$ ($p #fmt_p(m2.global_f_test.p_valor)$)]],),
      ..coef_rows(m2, ("const", "age", "bmi", "children", "smoker_yes", "sex_male", "region_northwest", "region_southeast", "region_southwest")),
    ),
  ),
  caption: [Coeficientes estimados (USD), erros-padrão clássicos e robustos (HC3), estatísticas $t$, valores-$p$ e intervalos de confiança de 95% para o Modelo Simples (M1) e o Modelo Múltiplo Padrão (M2) no Conjunto de Treinamento. Fonte: elaboração própria via `statsmodels`.],
) <tab_m1_m2>

=== Modelo Múltiplo Alternativo (M3)

1. *Formulação matemática*: $"charges"_i = beta_0 + beta_1 "age"_i + beta_2 "bmi"_i + beta_3 "children"_i + beta_4 "smoker"_"yes",i + beta_5 ("bmi"_i times "smoker"_"yes",i) + beta_6 "age"_i^2 + epsilon_i$.
2. *Variáveis utilizadas*: $p = #m3.n_predictors$ regressores (`age`, `bmi`, `children`, `smoker_yes`, `bmi × smoker_yes` e `age²`), referência `smoker = no`, com $"gl"_("res") = #fmt_int(m3.df_resid)$.
3. *Justificativa da escolha (exclusivamente no treino)*: conforme demonstrado na @tab_ablation, a remoção dos preditores não significativos (`sex` e `region`) melhorou AIC, BIC e RMSE em CV #(m3_sel.cv_folds)-fold; a adição da interação `bmi × smoker` (motivada pela @fig_eda_disp e pelos resíduos curvilíneos de M2) reduziu o RMSE em CV em #fmt_usd(m3_sel.candidates.at(1).cv_rmse_mean - m3_sel.candidates.at(2).cv_rmse_mean); e a inclusão de `age²` entregou ganho adicional consistente em AIC, BIC, $R^2_"aj"$ e menor variabilidade entre folds (DP do RMSE caiu de #fmt_usd(m3_sel.candidates.at(2).cv_rmse_std) para #fmt_usd(m3_sel.candidates.at(3).cv_rmse_std)), mantendo a escala original em USD e menos parâmetros que M2 (#m3.n_predictors contra #m2.n_predictors).

#figure(
  academic_table(
    columns: (2.6fr, 0.45fr, 0.72fr, 0.85fr, 0.85fr, 0.75fr, 1.05fr),
    align: (left, center, right, right, right, right, right),
    header: ("Especificação Candidata (apenas Conjunto de Treinamento)", "p", "R² aj. Treino", "AIC", "BIC", "R² CV 5-fold", "RMSE CV (USD ± DP)"),
    rows: m3_sel.candidates.map(c => (
      if c.id == m3_sel.selected_candidate { strong[#c.label] } else { [#c.label] },
      str(c.n_predictors),
      fmt_dec(c.train_r2_adj, digits: 4),
      fmt_dec(c.aic, digits: 1),
      fmt_dec(c.bic, digits: 1),
      fmt_dec(c.cv_r2_mean, digits: 4),
      fmt_dec(c.cv_rmse_mean, digits: 2) + " ± " + fmt_dec(c.cv_rmse_std, digits: 2),
    )),
  ),
  caption: [Seleção incremental do Modelo Múltiplo Alternativo (M3) conduzida estritamente no Conjunto de Treinamento ($n = #fmt_int(spl.n_train)$) por meio de critérios de informação e validação cruzada #(m3_sel.cv_folds)-fold, mantendo o Conjunto de Teste isolado. Fonte: elaboração própria.],
) <tab_ablation>

4. *Coeficientes, erros-padrão, testes $t$ e ICs 95%*: detalhados na @tab_m3.
5. *Interpretação contextualizada (efeitos condicionais)*: em especificações com termos de interação e quadráticos não centrados, os coeficientes de primeira ordem não devem ser lidos isoladamente, pois representam derivadas avaliadas em zero (fora do domínio amostral). Avaliando as derivadas parciais no suporte real dos dados:
   - *Efeito marginal do IMC*: $(partial hat(y)) / (partial "bmi") = #fmt_dec(m3.coefficients.bmi.estimate) + #fmt_dec(m3.coefficients.bmi_smoker.estimate) dot "smoker"_"yes"$. Entre *não fumantes*, o efeito líquido do IMC é praticamente nulo (#fmt_usd(m3.coefficients.bmi.estimate) por kg/m², $p = #fmt_p(m3.coefficients.bmi.classic.p_value)$); já entre *fumantes*, cada 1 kg/m² adicional de IMC associa-se a um acréscimo médio de *#fmt_usd(m3.coefficients.bmi.estimate + m3.coefficients.bmi_smoker.estimate)* por ano. Analogamente, o diferencial associado ao tabagismo é $Delta_"smoker"("bmi") = #fmt_dec(m3.coefficients.smoker_yes.estimate) + #fmt_dec(m3.coefficients.bmi_smoker.estimate) dot "bmi"$, passando de #fmt_usd(m3.coefficients.smoker_yes.estimate + m3.coefficients.bmi_smoker.estimate * 25) em $"IMC" = 25$ para #fmt_usd(m3.coefficients.smoker_yes.estimate + m3.coefficients.bmi_smoker.estimate * 35) em $"IMC" = 35$.
   - *Efeito marginal da idade*: $(partial hat(y)) / (partial "age") = #fmt_dec(m3.coefficients.age.estimate) + 2(#fmt_dec(m3.coefficients.age_sq.estimate)) dot "age"$, revelando aceleração convexa do custo com o envelhecimento: cerca de #fmt_usd(m3.coefficients.age.estimate + 2 * m3.coefficients.age_sq.estimate * 30)/ano aos 30 anos e #fmt_usd(m3.coefficients.age.estimate + 2 * m3.coefficients.age_sq.estimate * 60)/ano aos 60 anos.
   - *Dependentes*: cada dependente adicional associa-se a um incremento médio de #fmt_usd(m3.coefficients.children.estimate) anuais, *ceteris paribus*.
6. *Intervalos de confiança (95%)*: os ICs clássico e HC3 são muito estreitos e concordantes em todos os termos de ordem superior (`bmi × smoker`: HC3 [#fmt_usd(m3.coefficients.bmi_smoker.hc3.ci_lower)\; #fmt_usd(m3.coefficients.bmi_smoker.hc3.ci_upper)]; `age²`: HC3 [#fmt_dec(m3.coefficients.age_sq.hc3.ci_lower)\; #fmt_dec(m3.coefficients.age_sq.hc3.ci_upper)]).
7. *Testes de significância*: o teste $F$ global atinge $F(#m3.df_model, #fmt_int(m3.df_resid)) = #fmt_dec(m3.global_f_test.estatistica)$ ($p #fmt_p(m3.global_f_test.p_valor)$; $F_"HC3" = #fmt_dec(m3.global_f_test.hc3_f_stat)$). Os termos `children`, `smoker_yes`, `bmi × smoker` e `age²` são altamente significativos ($p < 0","001$) sob ambas as matrizes de covariância (concordância de #d3.homocedasticidade.hc3_concordant_params/#d3.homocedasticidade.hc3_total_params parâmetros); `age` e `bmi` isolados permanecem no modelo por hierarquia marginal.
8. *Indicadores de ajuste (treino)*: $R^2 = #fmt_dec(m3.train_metrics.r2, digits: 4)$, $R^2_"aj" = #fmt_dec(m3.train_metrics.r2_adj, digits: 4)$ (ganho de +#fmt_dec((m3.train_metrics.r2_adj - m2.train_metrics.r2_adj) * 100, digits: 2) pontos percentuais sobre M2), $"AIC" = #fmt_dec(m3.train_metrics.aic)$ ($Delta "AIC" = #fmt_dec(m3.train_metrics.aic - m2.train_metrics.aic, digits: 1)$ vs. M2), $"BIC" = #fmt_dec(m3.train_metrics.bic)$ ($Delta "BIC" = #fmt_dec(m3.train_metrics.bic - m2.train_metrics.bic, digits: 1)$ vs. M2) e erro-padrão residual $= #fmt_usd(m3.train_metrics.residual_se)$.

#figure(
  academic_table(
    columns: (1.75fr, 0.78fr, 0.65fr, 0.65fr, 0.58fr, 0.68fr, 0.68fr, 1.38fr, 1.38fr),
    align: (left, right, right, right, right, right, right, center, center),
    header: ("Parâmetro (M3)", "Estimativa", "EP Cláss.", "EP HC3", "Estat. t", "p Cláss.", "p HC3", "IC 95% Clássico", "IC 95% HC3"),
    rows: coef_rows(m3, ("const", "age", "bmi", "children", "smoker_yes", "bmi_smoker", "age_sq")),
  ),
  caption: [Coeficientes estimados (USD), erros-padrão clássicos e robustos (HC3), estatísticas $t$, valores-$p$ e ICs 95% do Modelo Múltiplo Alternativo (M3) no Conjunto de Treinamento ($n = #fmt_int(m3.n_obs_train)$; $R^2 = #fmt_dec(m3.train_metrics.r2, digits: 4)$; $R^2_"aj" = #fmt_dec(m3.train_metrics.r2_adj, digits: 4)$; $F(#m3.df_model, #fmt_int(m3.df_resid)) = #fmt_dec(m3.global_f_test.estatistica)$, $p #fmt_p(m3.global_f_test.p_valor)$). Fonte: elaboração própria.],
) <tab_m3>

== Diagnóstico Estatístico dos Pressupostos dos Modelos

A @tab_diag consolida a bateria completa de seis diagnósticos realizada no *Conjunto de Treinamento* ($n = #fmt_int(spl.n_train)$, $alpha = 5%$). A seguir, interpretam-se todos os procedimentos contemplando explicitamente os oito elementos metodológicos (objetivo, $H_0$/$H_1$, estatística, valor-$p$, $alpha$, decisão, interpretação contextualizada e limitações).

#figure(
  academic_table(
    columns: (1.0fr, 1.0fr, 1.0fr, 0.8fr, 0.8fr, 0.88fr, 1.0fr, 0.8fr),
    align: (left, right, right, right, right, right, right, center),
    header: ("Modelo", "Shapiro-Wilk W (p)", "Breusch-Pagan LM (p)", "VIF Máx. (Bruto)", "VIF Máx. (Centr.)", "Durbin-Watson", [Cook $D_"máx"$ (>4/n; >1)], "Concord. HC3"),
    rows: (
      ("M1 (Simples)", fmt_dec(d1.normalidade.estatistica, digits: 4) + " (" + fmt_p(d1.normalidade.p_valor) + ")", fmt_dec(d1.homocedasticidade.estatistica, digits: 2) + " (" + fmt_p(d1.homocedasticidade.p_valor) + ")", "N/A", "N/A", fmt_dec(d1.independencia.estatistica, digits: 4), fmt_dec(d1.observacoes_influentes.max_cooks_d, digits: 4) + " (" + str(d1.observacoes_influentes.count_above_4_over_n) + "; " + str(d1.observacoes_influentes.count_above_1) + ")", fmt_hc3_conc(d1.homocedasticidade)),
      ("M2 (Padrão)", fmt_dec(d2.normalidade.estatistica, digits: 4) + " (" + fmt_p(d2.normalidade.p_valor) + ")", fmt_dec(d2.homocedasticidade.estatistica, digits: 2) + " (" + fmt_p(d2.homocedasticidade.p_valor) + ")", fmt_dec(d2.multicolinearidade.max_vif, digits: 2), "—", fmt_dec(d2.independencia.estatistica, digits: 4), fmt_dec(d2.observacoes_influentes.max_cooks_d, digits: 4) + " (" + str(d2.observacoes_influentes.count_above_4_over_n) + "; " + str(d2.observacoes_influentes.count_above_1) + ")", fmt_hc3_conc(d2.homocedasticidade)),
      (strong[M3 (Altern.)], fmt_dec(d3.normalidade.estatistica, digits: 4) + " (" + fmt_p(d3.normalidade.p_valor) + ")", fmt_dec(d3.homocedasticidade.estatistica, digits: 2) + " (" + fmt_p(d3.homocedasticidade.p_valor) + ")", fmt_dec(d3.multicolinearidade.max_vif, digits: 2), strong[#fmt_dec(d3.multicolinearidade.max_vif_centered, digits: 2)], fmt_dec(d3.independencia.estatistica, digits: 4), fmt_dec(d3.observacoes_influentes.max_cooks_d, digits: 4) + " (" + str(d3.observacoes_influentes.count_above_4_over_n) + "; " + str(d3.observacoes_influentes.count_above_1) + ")", strong[#fmt_hc3_conc(d3.homocedasticidade)]),
    ),
  ),
  caption: [Síntese dos seis diagnósticos estatísticos e verificação de concordância inferencial sob Erro-Padrão Robusto (HC3) no Conjunto de Treinamento ($n = #fmt_int(spl.n_train)$; $alpha = 5%$). Fonte: elaboração própria via `scipy` e `statsmodels`.],
) <tab_diag>

*1. Linearidade (Resíduos vs. Valores Ajustados — @fig_diag_res):* *Objetivo*: verificar adequação da forma funcional e ausência de estrutura sistemática nos resíduos (procedimento gráfico/exploratório, sem teste de hipóteses paramétrico). Em M1, os resíduos separam-se em bandas paralelas gigantescas (DP = #fmt_usd(d1.linearidade.residual_std)), refletindo omissão do tabagismo. Em M2, a curva LOWESS revela curvatura acentuada e bipartição dos fumantes acima e abaixo de zero (correlação $|e_i|$ vs. $hat(y)_i$ de #fmt_dec(d2.linearidade.corr_fitted_abs_resid, digits: 4)), diagnosticando a ausência da interação `bmi × smoker`. Em M3, a curva LOWESS achata-se junto à linha nula em praticamente todo o domínio (DP cai para #fmt_usd(d3.linearidade.residual_std)\; correlação $|e_i|$ vs. $hat(y)_i$ recua para #fmt_dec(d3.linearidade.corr_fitted_abs_resid, digits: 4)), eliminando o padrão estrutural de erro sistemático. *Limitação*: a inspeção visual é qualitativa e sujeita a sobreposição de pontos, exigindo complemento pelos testes formais abaixo.

#figure(
  image("/artifacts/figures/diag_residuos_ajustados.png", width: 88%),
  caption: [Diagnóstico de linearidade e homocedasticidade: Resíduos versus Valores Ajustados com curva suavizada LOWESS no Conjunto de Treinamento ($n = #fmt_int(spl.n_train)$). A estrutura sistemática visível em M1 e M2 é substancialmente corrigida em M3.],
) <fig_diag_res>

*2. Normalidade dos Resíduos (Shapiro-Wilk e Q-Q Plot — @fig_diag_qq):* *Objetivo*: testar se os erros seguem distribuição normal. *Hipóteses*: $H_0$: os resíduos provêm de população normal vs. $H_1$: os resíduos não seguem distribuição normal ($alpha = 5%$). *Resultados e decisão*: rejeita-se $H_0$ nos três modelos — M1 ($W = #fmt_dec(d1.normalidade.estatistica, digits: 4)$, $p #fmt_p(d1.normalidade.p_valor)$), M2 ($W = #fmt_dec(d2.normalidade.estatistica, digits: 4)$, $p #fmt_p(d2.normalidade.p_valor)$) e M3 ($W = #fmt_dec(d3.normalidade.estatistica, digits: 4)$, $p #fmt_p(d3.normalidade.p_valor)$). *Interpretação contextualizada*: a @fig_diag_qq evidencia que a não normalidade em M3 decorre de uma cauda direita pesada (assimetria $= #fmt_dec(d3.normalidade.residual_skewness)$; curtose excedente $= #fmt_dec(d3.normalidade.residual_excess_kurtosis)$) causada por uma minoria de *Beneficiários* com eventos médicos de alto custo esporádicos (resíduos positivos elevados), enquanto a massa central está mais concentrada em torno de zero justamente pelo ajuste superior de M3. Com $n = #fmt_int(spl.n_train)$, o Teorema Central do Limite assegura validade assintótica dos estimadores MQO e dos testes $t$/$F$ (reforçados por HC3). *Limitações*: Shapiro-Wilk possui altíssimo poder em $n > 1.000$, rejeitando $H_0$ mesmo sob desvios moderados nas caudas; ademais, intervalos de predição *individuais* sob normalidade exata subestimam eventos extremos na cauda superior.

#figure(
  image("/artifacts/figures/diag_qqplot_residuos.png", width: 88%),
  caption: [Gráficos Q-Q dos resíduos padronizados no Conjunto de Treinamento ($n = #fmt_int(spl.n_train)$). Os desvios na cauda superior direita refletem custos médicos esporádicos muito acima do perfil observável do Beneficiário.],
) <fig_diag_qq>

*3. Homocedasticidade (Breusch-Pagan e Erro-Padrão Robusto HC3):* *Objetivo*: testar se a variância condicional dos erros é constante. *Hipóteses*: $H_0: op("Var")(epsilon_i | bold(X)_i) = sigma^2$ (homocedasticidade) vs. $H_1$: a variância dos erros varia linearmente com pelo menos um preditor ($alpha = 5%$). *Resultados e decisão*: em M1, $"LM" = #fmt_dec(d1.homocedasticidade.estatistica)$ ($p = #fmt_p(d1.homocedasticidade.p_valor)$, não se rejeita $H_0$); em M2, $"LM" = #fmt_dec(d2.homocedasticidade.estatistica)$ ($F = #fmt_dec(d2.homocedasticidade.f_stat)$, $p #fmt_p(d2.homocedasticidade.p_valor)$, rejeita-se $H_0$ fortemente); em M3, $"LM" = #fmt_dec(d3.homocedasticidade.estatistica)$ ($F = #fmt_dec(d3.homocedasticidade.f_stat)$, $p = #fmt_p(d3.homocedasticidade.p_valor)$, não se rejeita $H_0$). *Interpretação contextualizada e cautela metodológica*: a queda drástica da estatística de #fmt_dec(d2.homocedasticidade.estatistica) (M2) para #fmt_dec(d3.homocedasticidade.estatistica) (M3) mostra que grande parte da heterocedasticidade aparente em M2 era, na realidade, erro de especificação funcional por omitir `bmi × smoker`. Todavia, *um valor-$p$ superior a 0,05 não comprova que o pressuposto de homocedasticidade foi atendido*: em M1, a não rejeição decorre de a dispersão já ser massivamente bimodal ao longo de toda a idade; em M3, a @fig_diag_res ainda exibe bolsões assimétricos de resíduos elevados em não fumantes de baixo valor ajustado. Por essa razão, reporta-se sistematicamente o *Erro-Padrão Robusto (HC3)* em todos os modelos, constatando #fmt_pct(d3.homocedasticidade.hc3_concordance_rate * 100, digits: 0) de concordância nas decisões de significância (razão $"EP"_"HC3"/"EP"_"clássico"$ entre #fmt_dec(d3.homocedasticidade.min_se_ratio_hc3_to_classic) e #fmt_dec(d3.homocedasticidade.max_se_ratio_hc3_to_classic) em M3). *Limitações*: Breusch-Pagan detecta principalmente heterocedasticidade linear nos regressores e sofre influência de caudas pesadas, devendo ser sempre interpretado em conjunto com os gráficos residuais e HC3.

*4. Multicolinearidade (VIF Bruto vs. Centrado):* *Objetivo*: quantificar a inflação da variância dos coeficientes por dependência linear entre preditores (métrica descritiva diagnóstica, limiares $"VIF" > 5$ moderado e $"VIF" > 10$ severo; sem teste $p$). Não aplicável a M1 ($p = #m1.n_predictors$). Em M2, todos os #m2.n_predictors regressores apresentam $"VIF" in [1","00; #fmt_dec(d2.multicolinearidade.max_vif)]$, confirmando ausência de multicolinearidade. Em M3, conforme a @tab_vif, o VIF na escala original atinge valores elevados em `age`/`age²` (#fmt_dec(d3.multicolinearidade.vif_by_predictor.age)) e `smoker_yes`/`bmi × smoker` (#fmt_dec(d3.multicolinearidade.vif_by_predictor.bmi_smoker)). Contudo, ao centralizar `age` e `bmi` em suas médias do *Conjunto de Treinamento* — transformação puramente algébrica que preserva integralmente previsões, $R^2$, teste $F$ e erros-padrão dos termos de maior ordem —, todos os VIFs caem para o intervalo $[1","00; #fmt_dec(d3.multicolinearidade.max_vif_centered)]$, comprovando que a inflação bruta é *estritamente estrutural* e inexiste multicolinearidade substantiva. *Limitação*: o VIF avalia apenas relações lineares entre os regressores incluídos e exige cautela interpretativa nos termos principais não centrados.

#figure(
  academic_table(
    columns: (1.5fr, 0.9fr, 0.9fr, 1.5fr, 0.9fr, 0.9fr),
    align: (left, right, right, left, right, right),
    header: ("Preditor (M2)", "VIF M2", "Status M2", "Preditor (M3)", "VIF Bruto", "VIF Centrado"),
    rows: (
      ("Idade (age)", fmt_dec(d2.multicolinearidade.vif_by_predictor.age), "Adequado", "Idade (age / age_c)", fmt_dec(d3.multicolinearidade.vif_by_predictor.age), fmt_dec(d3.multicolinearidade.vif_centered_by_predictor.age_c)),
      ("IMC (bmi)", fmt_dec(d2.multicolinearidade.vif_by_predictor.bmi), "Adequado", "IMC (bmi / bmi_c)", fmt_dec(d3.multicolinearidade.vif_by_predictor.bmi), fmt_dec(d3.multicolinearidade.vif_centered_by_predictor.bmi_c)),
      ("Dependentes (children)", fmt_dec(d2.multicolinearidade.vif_by_predictor.children), "Adequado", "Dependentes (children)", fmt_dec(d3.multicolinearidade.vif_by_predictor.children), fmt_dec(d3.multicolinearidade.vif_centered_by_predictor.children)),
      ("Fumante (smoker_yes)", fmt_dec(d2.multicolinearidade.vif_by_predictor.smoker_yes), "Adequado", "Fumante (smoker_yes)", fmt_dec(d3.multicolinearidade.vif_by_predictor.smoker_yes), fmt_dec(d3.multicolinearidade.vif_centered_by_predictor.smoker_yes)),
      ("Sexo masc. (sex_male)", fmt_dec(d2.multicolinearidade.vif_by_predictor.sex_male), "Adequado", "Interação (bmi × smoker)", fmt_dec(d3.multicolinearidade.vif_by_predictor.bmi_smoker), fmt_dec(d3.multicolinearidade.vif_centered_by_predictor.bmi_c_smoker)),
      ("Regiões (NW / SE / SW)", fmt_dec(d2.multicolinearidade.vif_by_predictor.region_northwest) + "–" + fmt_dec(d2.multicolinearidade.vif_by_predictor.region_southeast), "Adequado", "Idade² (age² / age_c²)", fmt_dec(d3.multicolinearidade.vif_by_predictor.age_sq), fmt_dec(d3.multicolinearidade.vif_centered_by_predictor.age_c_sq)),
    ),
  ),
  caption: [Diagnóstico de multicolinearidade via Fator de Inflação da Variância (VIF) em M2 e M3 (bruto vs. centrado na média do Conjunto de Treinamento). A redução do VIF máximo de #fmt_dec(d3.multicolinearidade.max_vif) para #fmt_dec(d3.multicolinearidade.max_vif_centered) confirma colinearidade exclusivamente estrutural em M3. Fonte: elaboração própria.],
) <tab_vif>

*5. Independência dos Resíduos (Durbin-Watson e Delineamento Transversal):* *Objetivo*: testar ausência de autocorrelação serial de primeira ordem ($H_0: rho_1 = 0$ vs. $H_1: rho_1 eq.not 0$, $alpha = 5%$, faixa de referência $[1","5; 2","5]$). *Resultados e decisão*: $"DW"_"M1" = #fmt_dec(d1.independencia.estatistica, digits: 4)$, $"DW"_"M2" = #fmt_dec(d2.independencia.estatistica, digits: 4)$ e $"DW"_"M3" = #fmt_dec(d3.independencia.estatistica, digits: 4)$ — todos muito próximos do valor teórico $2","0$, compatíveis com não rejeição de $H_0$. *Interpretação e limitações*: por tratar-se de dados de corte transversal (*cross-section* de *Beneficiários* sem ordenação cronológica), a independência das observações decorre primariamente do desenho amostral e não da ordem arbitrária dos registros após o embaralhamento do split; ainda assim, o teste descarta artefatos de ordenação, permanecendo como limitação a impossibilidade de auditar eventual agrupamento familiar não identificado na base.

#let top_cook = d3.observacoes_influentes.top_5_influential.at(0)
*6. Observações Influentes (Distância de Cook — @fig_diag_cook):* *Objetivo*: detectar *Beneficiários* com influência combinada elevada (alavancagem e resíduo) sobre $hat(bold(beta))$ (critério exploratório $4/n = #fmt_dec(d3.observacoes_influentes.threshold_4_over_n, digits: 5)$ e limiar crítico $D_i > 1","0$; sem valor-$p$ formal). *Resultados e decisão*: nenhum *Beneficiário* excede o limiar crítico $D_i > 1","0$ em qualquer modelo ($D_("máx,M1") = #fmt_dec(d1.observacoes_influentes.max_cooks_d, digits: 4)$; $D_("máx,M2") = #fmt_dec(d2.observacoes_influentes.max_cooks_d, digits: 4)$; $D_("máx,M3") = #fmt_dec(d3.observacoes_influentes.max_cooks_d, digits: 4)$). Acima do corte conservador $4/n$ situam-se #fmt_int(d1.observacoes_influentes.count_above_4_over_n) (#fmt_pct(d1.observacoes_influentes.pct_above_4_over_n)), #fmt_int(d2.observacoes_influentes.count_above_4_over_n) (#fmt_pct(d2.observacoes_influentes.pct_above_4_over_n)) e #fmt_int(d3.observacoes_influentes.count_above_4_over_n) (#fmt_pct(d3.observacoes_influentes.pct_above_4_over_n)) observações, respectivamente. *Interpretação e limitações*: o maior valor em M3 (#fmt_dec(d3.observacoes_influentes.max_cooks_d, digits: 4), *Beneficiário* #fmt_int(top_cook.beneficiary_index): #fmt_int(top_cook.age) anos, #(if top_cook.smoker == "yes" { "fumante" } else { "não fumante" }), IMC #fmt_dec(top_cook.bmi), custo observado #fmt_usd(top_cook.charges) vs. previsto #fmt_usd(top_cook.predicted)) é quase dez vezes inferior a $1","0$, indicando que nenhum ponto isolado distorce os parâmetros. Como o corte $4/n$ é conservador em $n > 1.000$, sinalizando rotineiramente 5%–8% de casos legítimos, todos os registros foram mantidos.

#figure(
  image("/artifacts/figures/diag_distancia_cook.png", width: 88%),
  caption: [Distância de Cook ($D_i$) no Conjunto de Treinamento ($n = #fmt_int(spl.n_train)$) para M1, M2 e M3. Nenhuma observação aproxima-se do limiar crítico $D_i > 1","0$, assegurando estabilidade paramétrica.],
) <fig_diag_cook>

== Avaliação Preditiva e Comparação dos Modelos

A @tab_comp apresenta a comparação unificada de M1, M2 e M3 no *Conjunto de Treinamento* ($n = #fmt_int(spl.n_train)$), na validação cruzada #(m3.cv_5fold.n_splits)-fold (média $plus.minus$ DP) e no *Conjunto de Teste* ($n = #fmt_int(spl.n_test)$), avaliado uma única vez na escala original (USD). A @fig_eval ilustra o alinhamento entre valores observados e previstos no teste e o perfil comparativo de generalização.

#figure(
  academic_table(
    columns: (1.25fr, 0.32fr, 0.72fr, 0.72fr, 0.8fr, 0.85fr, 0.85fr, 0.85fr, 0.85fr, 0.82fr, 0.82fr),
    align: (left, center, right, right, right, right, right, right, right, right, right),
    header: ("Modelo", "p", "R² Treino", "R² CV", "R² Teste", "R² aj. Teste", "MAE Teste", "RMSE Treino", "RMSE CV", "RMSE Teste", "AIC / BIC"),
    rows: ev.comparison_table.map(r => (
      if r.model == "M3" { strong[#r.model (Altern.)] } else if r.model == "M2" { [M2 (Padrão)] } else { [M1 (Simples)] },
      str(r.n_predictors),
      fmt_dec(r.train_r2, digits: 4),
      fmt_dec(r.cv_r2_mean, digits: 4),
      if r.model == "M3" { strong[#fmt_dec(r.test_r2, digits: 4)] } else { fmt_dec(r.test_r2, digits: 4) },
      fmt_dec(r.test_r2_adj, digits: 4),
      fmt_dec(r.test_mae, digits: 2),
      fmt_dec(r.train_rmse, digits: 2),
      fmt_dec(r.cv_rmse_mean, digits: 2),
      if r.model == "M3" { strong[#fmt_dec(r.test_rmse, digits: 2)] } else { fmt_dec(r.test_rmse, digits: 2) },
      fmt_dec(r.aic, digits: 0) + " / " + fmt_dec(r.bic, digits: 0),
    )),
  ),
  caption: [Comparação abrangente de desempenho explicativo, parcimônia (AIC/BIC) e erro preditivo em USD entre M1, M2 e M3 no Treino ($n = #fmt_int(spl.n_train)$), CV #(m3.cv_5fold.n_splits)-fold e Conjunto de Teste ($n = #fmt_int(spl.n_test)$). MSE no Teste: M1 = #fmt_sci_or_int(ev1.mse)\; M2 = #fmt_sci_or_int(ev2.mse)\; M3 = #fmt_sci_or_int(ev3.mse) USD². Fonte: elaboração própria via `scikit-learn` e `statsmodels`.],
) <tab_comp>

Os resultados comparativos demonstram hierarquia inequívoca em todas as métricas e partições:
- *Desempenho no Conjunto de Teste*: o *Modelo Múltiplo Alternativo (M3)* obteve o melhor desempenho em todos os indicadores — $R^2 = #fmt_dec(ev3.r2, digits: 4)$, $R^2_"aj" = #fmt_dec(ev3.r2_adj, digits: 4)$, $"MAE" = #fmt_usd(ev3.mae)$, $"MSE" = #fmt_sci_or_int(ev3.mse)$ USD² e $"RMSE" = #fmt_usd(ev3.rmse)$. Em termos relativos, M3 reduziu o RMSE fora da amostra em *#fmt_pct(ev.rmse_reduction_m3_vs_m1_pct, digits: 2)* frente a M1 (#fmt_usd(ev1.rmse)) e em *#fmt_pct(ev.rmse_reduction_m3_vs_m2_pct, digits: 2)* frente a M2 (#fmt_usd(ev2.rmse)), reduzindo também o MAE em #fmt_usd(ev2.mae - ev3.mae) (queda de #fmt_pct((ev2.mae - ev3.mae) / ev2.mae * 100, digits: 1) frente a M2).
- *Efeito da inclusão e engenharia de variáveis*: passar de #m1.n_predictors preditor (M1) para #m2.n_predictors regressores aditivos (M2) elevou o $R^2$ de teste de #fmt_dec(ev1.r2, digits: 4) para #fmt_dec(ev2.r2, digits: 4), cortando o RMSE pela metade; entretanto, a @fig_eval mostra que M2 continua a produzir dois segmentos inclinados que subestimam fumantes obesos (acima de US\$ 40 mil) e superestimam fumantes com IMC moderado (US\$ 15–25 mil). Ao substituir os quatro regressores não significativos (`sex` e `region`) pelos dois termos estruturais (`bmi × smoker` e `age²`), M3 alcança precisão muito superior *com menor complexidade* ($p = #m3.n_predictors < #m2.n_predictors$), colapsando as nuvens previstas sobre a diagonal ideal $y = hat(y)$.
- *Ausência de sobreajuste*: não há indício de sobreajuste em nenhum dos três modelos. Em M3, o RMSE mantém-se estreitamente alinhado entre Treino (#fmt_usd(m3.train_metrics.rmse)), CV #(m3.cv_5fold.n_splits)-fold (#fmt_usd(m3.cv_5fold.rmse_mean) $plus.minus$ #fmt_usd(m3.cv_5fold.rmse_std)) e Teste (#fmt_usd(ev3.rmse)), assim como o $R^2$ (#fmt_dec(m3.train_metrics.r2, digits: 4) treino, #fmt_dec(m3.cv_5fold.r2_mean, digits: 4) CV e #fmt_dec(ev3.r2, digits: 4) teste). O fato de o erro de teste ser ligeiramente inferior ao de treino reflete variabilidade amostral favorável da partição de #fmt_int(spl.n_test) *Beneficiários* (menor proporção de eventos médicos de alto custo isolados em não fumantes), o que corrobora a estabilidade da especificação parcimoniosa.

#figure(
  image("/artifacts/figures/eval_comparacao_modelos.png", width: 82%),
  caption: [Avaliação preditiva comparativa no Conjunto de Teste ($n = #fmt_int(spl.n_test)$). Painéis superiores: valores observados vs. previstos (linha tracejada $y = hat(y)$); painéis inferiores: comparação de RMSE (USD) e $R^2$ entre Treino, CV #(m3.cv_5fold.n_splits)-fold ($plus.minus$ DP) e Teste.],
) <fig_eval>

// ============================================================================
// 5. DISCUSSÃO
// ============================================================================
= Discussão

Relacionando os achados estatísticos ao problema de pesquisa e às sete questões norteadoras da análise crítica, destacam-se as seguintes evidências integradas:

*1. Variáveis de maior relevância:* a condição de tabagismo (`smoker`) e sua interação com o IMC (`bmi × smoker`) emergem como os principais determinantes associados ao *Custo Médico Individual*, seguidos pela idade (com componente quadrático `age²`) e, em escala substantivamente menor, pelo número de dependentes (`children`). Confirmaram-se integralmente as quatro hipóteses iniciais (*H1* a *H4*), inclusive a irrelevância líquida de sexo biológico e região geográfica após controle pelos fatores comportamentais e antropométricos.

*2. Coerência substantiva dos coeficientes:* os sinais e magnitudes estimados são amplamente coerentes com o conhecimento epidemiológico e atuarial. O envelhecimento eleva progressivamente a incidência de condições crônicas (refletido na curvatura convexa `age²` > 0), a presença de dependentes amplia a utilização coberta no plano, e o efeito sinérgico entre tabagismo e obesidade (`bmi × smoker` $= #fmt_usd(m3.coefficients.bmi_smoker.estimate)$ por kg/m² adicional) reflete a multiplicação de risco cardiovascular, metabólico e respiratório. Sem essa interação, M2 diluía o efeito do IMC em uma média artificial de #fmt_usd(m2.coefficients.bmi.estimate)/kg/m² que superestimava o peso do IMC em não fumantes e subestimava drasticamente seu impacto em fumantes obesos.

*3. Diferenças importantes entre os modelos:* M1, M2 e M3 não diferem apenas incrementalmente, mas estruturalmente. M1 sofre severo viés de variável omitida ($R^2_"teste" = #fmt_dec(ev1.r2, digits: 4)$), sendo inadequado para qualquer aplicação prática. M2 reduz drasticamente o erro, mas viola homocedasticidade (Breusch-Pagan $p #fmt_p(d2.homocedasticidade.p_valor)$) e exibe erro sistemático de forma funcional. M3 supera ambos em precisão fora da amostra, critérios de informação (AIC/BIC) e adequação diagnóstica, utilizando #(m2.n_predictors - m3.n_predictors) parâmetros a menos que M2.

*4. Adequação da avaliação dos pressupostos:* todos os seis pressupostos clássicos foram avaliados de maneira integrada (testes formais, gráficos diagnósticos e *Erro-Padrão Robusto HC3*). A bateria foi decisiva não apenas como verificação *post-hoc*, mas como motor da modelagem: foram os gráficos residuais de M2 que orientaram a inclusão da interação `bmi × smoker`, enquanto o diagnóstico de VIF centrado desfez o aparente alarme do VIF bruto em M3 (#fmt_dec(d3.multicolinearidade.max_vif) → #fmt_dec(d3.multicolinearidade.max_vif_centered)). Manteve-se rigor interpretativo ao reconhecer que a não rejeição no teste de Breusch-Pagan em M3 ($p = #fmt_p(d3.homocedasticidade.p_valor)$) não comprova homocedasticidade perfeita, motivo pelo qual a inferência foi validada sob HC3 e a cauda assimétrica dos resíduos (Shapiro-Wilk $p #fmt_p(d3.normalidade.p_valor)$) foi tratada explicitamente como restrição para intervalos de predição individuais.

*5. Avaliação de sobreajuste:* a estreita convergência entre métricas de Treino, CV #(m3.cv_5fold.n_splits)-fold (com baixo desvio-padrão entre folds) e Teste confirma excelente capacidade de generalização. Como a razão observações/parâmetros em M3 é elevada ($#fmt_int(spl.n_train) / #(m3.n_predictors + 1) approx #fmt_int(spl.n_train / (m3.n_predictors + 1))$ observações por parâmetro) e o *Conjunto de Teste* jamais foi consultado durante a seleção de variáveis, o risco de sobreajuste foi efetivamente controlado.

*6. Equilíbrio entre desempenho e complexidade:* o *Modelo Múltiplo Alternativo (M3)* domina a fronteira de eficiência estatística: apresenta menor número de preditores que M2 ($#m3.n_predictors$ vs. $#m2.n_predictors$), menores AIC e BIC, menor RMSE em CV #(m3.cv_5fold.n_splits)-fold e no Teste, além de preservar total interpretabilidade paramétrica em USD.

*7. Limitações do estudo:* devem ser consideradas cinco limitações centrais: (i) *variáveis clínicas omitidas* — a base não contém histórico de comorbidades (hipertensão, diabetes, câncer), intensidade/duração do tabagismo (anos-maço), internações prévias ou tipo de cobertura/franquia, fatores que provavelmente explicam os resíduos positivos extremos observados na cauda superior dos não fumantes; (ii) *assimetria residual persistente* — embora os estimadores pontuais e testes $t$/$F$ sejam assintoticamente válidos pelo TCL e HC3, previsões intervalares individuais baseadas em normalidade não são confiáveis na cauda superior; (iii) *delineamento transversal único* — não permite acompanhar evolução longitudinal dos mesmos *Beneficiários*; (iv) *ausência de estrutura amostral hierárquica* — impossibilita testar eventual correlação intraclasse familiar; e (v) *especificidade geográfica e temporal* — os valores monetários em USD refletem o contexto securitário norte-americano da base de #cite(<lantz2019>, form: "prose"), não sendo diretamente extrapoláveis sem recalibração para outros países ou regimes regulatórios.

== Significância Estatística, Relevância Prática, Desempenho Preditivo e Não-Causalidade

Os resultados deste projeto ilustram de forma didática a distinção conceitual entre *significância estatística*, *relevância prática* e *desempenho preditivo*. A *significância estatística* mensura apenas se uma associação observada é improvável sob a hipótese nula dado o tamanho amostral: no *Modelo Simples (M1)*, a idade é altamente significativa ($t = #fmt_dec(m1.coefficients.age.classic.t_stat)$, $p #fmt_p(m1.coefficients.age.classic.p_value)$), mas o modelo apresenta péssimo *desempenho preditivo* ($R^2_"teste" = #fmt_dec(ev1.r2, digits: 4)$, $"RMSE" = #fmt_usd(ev1.rmse)$). Similarmente, na análise univariada por sexo, o teste $t$ de Welch sugere diferença marginalmente significativa ($p = #fmt_p(cat_assoc.sex.welch_p_value)$), mas sua *relevância prática* é ínfima ($eta^2 = #fmt_dec(cat_assoc.sex.eta_squared, digits: 4)$) e desaparece completamente no modelo múltiplo ($p = #fmt_p(m2.coefficients.sex_male.classic.p_value)$). Em contrapartida, a interação `bmi × smoker` no M3 reúne simultaneamente altíssima significância estatística ($t_"HC3" = #fmt_dec(m3.coefficients.bmi_smoker.hc3.t_stat)$, $p #fmt_p(m3.coefficients.bmi_smoker.hc3.p_value)$), imensa relevância prática atuarial (#fmt_usd((m3.coefficients.bmi.estimate + m3.coefficients.bmi_smoker.estimate) * 10, digits: 0) anuais adicionais para cada aumento de 10 kg/m² no IMC de um fumante) e ganho transformador no desempenho preditivo fora da amostra.

Por fim, é imperativo enfatizar que *associações estatísticas e bom desempenho preditivo não demonstram, isoladamente, relações de causa e efeito*. Embora a plausibilidade biológica ligando tabagismo e obesidade a maiores gastos assistenciais seja bem estabelecida na literatura médica, o presente estudo apoia-se exclusivamente em dados observacionais transversais sem atribuição aleatória nem controle de variáveis de confusão não medidas (como renda, adesão a cuidados preventivos, condições genéticas ou acesso a serviços hospitalares). Logo, os coeficientes estimados devem ser interpretados rigorosamente como *associações condicionais esperadas* úteis à predição e à estratificação de risco, e não como efeitos causais diretos de intervenções clínicas ou tarifárias.

// ============================================================================
// 6. CONCLUSÃO
// ============================================================================
= Conclusão

Esta pesquisa respondeu ao problema proposto demonstrando, por meio de um fluxo estatístico inteiramente reproduzível em Python, que o *Custo Médico Individual* de *Beneficiários* de planos de saúde está fortemente associado à condição de tabagismo, à sua interação não aditiva com o índice de massa corporal (`bmi × smoker`), à progressão convexa da idade (`age` e `age²`) e, secundariamente, ao número de dependentes (`children`), enquanto sexo biológico e região geográfica não acrescentam poder explicativo líquido relevante.

Considerando simultaneamente desempenho preditivo no *Conjunto de Teste*, estabilidade em validação cruzada #(m3.cv_5fold.n_splits)-fold, parcimônia estrutural (AIC/BIC e menor número de regressores) e adequação diagnóstica, recomenda-se formalmente o *Modelo Múltiplo Alternativo (M3)* para o problema investigado. Na avaliação final selada ($n = #fmt_int(spl.n_test)$), M3 atingiu $R^2 = #fmt_dec(ev3.r2, digits: 4)$, $R^2_"aj" = #fmt_dec(ev3.r2_adj, digits: 4)$, $"MAE" = #fmt_usd(ev3.mae)$ e $"RMSE" = #fmt_usd(ev3.rmse)$, reduzindo a raiz do erro quadrático médio (RMSE) em #fmt_pct(ev.rmse_reduction_m3_vs_m1_pct, digits: 2) frente a M1 e em #fmt_pct(ev.rmse_reduction_m3_vs_m2_pct, digits: 2) frente a M2, sem sinais de sobreajuste e com #fmt_pct(d3.homocedasticidade.hc3_concordance_rate * 100, digits: 0) de concordância inferencial sob *Erro-Padrão Robusto (HC3)*.

As principais limitações concentram-se na natureza observacional transversal dos dados (impedindo inferência causal), na ausência de variáveis clínicas detalhadas (comorbidades e histórico assistencial) e na assimetria da cauda superior dos resíduos, que restringe a construção de intervalos de predição individuais exatos. Como trabalhos futuros, recomenda-se investigar modelos lineares generalizados com família Gamma e ligação logarítmica para modelagem direta de custos estritamente positivos e assimétricos, regressão quantílica para caracterizar a cauda superior de grandes despesas médicas e validação externa em bases longitudinais enriquecidas com indicadores clínicos e socioeconômicos.

// ============================================================================
// REFERÊNCIAS (excluídas da contagem de páginas do corpo)
// ============================================================================
#pagebreak()
#bibliography(
  "referencias.bib",
  title: "Referências",
  style: "associacao-brasileira-de-normas-tecnicas",
)
