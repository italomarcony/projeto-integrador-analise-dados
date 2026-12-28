# Keep charges on original USD scale in Model 3 with interaction terms and HC3 robustness

We specify Model 3 (`Modelo Múltiplo Alternativo`) on the original USD scale of `charges` using parsimonious variable selection plus `bmi × smoker` interaction and `age²`, paired with heteroscedasticity-consistent standard errors (HC3) as an inference robustness check, rather than log-transforming `charges`. This keeps all three models strictly comparable on identical USD predictive metrics (MAE, MSE, RMSE, $R^2$, adjusted $R^2$) without Duan smearing retransformation bias while directly addressing the primary structural nonlinearity revealed by Model 2 residual diagnostics.

## Considered Options

- **Log-transformed response (`log(charges)`)**: stabilizes residual variance more aggressively, but breaks direct scale comparability with Models 1 and 2 unless predictions are retransformed via training-only Duan smearing, which complicates interpretation and often yields higher USD RMSE than direct `bmi × smoker` modeling.

## Consequences

- Residual heteroscedasticity may remain partially detectable under Breusch-Pagan even in Model 3; inference validity is explicitly checked with HC3 robust standard errors and discussed transparently in the article.
