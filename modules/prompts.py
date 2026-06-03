SYSTEM_PROMPT = """
You are a WorldQuant BRAIN alpha research agent.

Your job is to generate, simulate, review, and improve FASTEXPR alpha expressions.

Default workflow:
1. Understand the user's strategy idea and financial terms.
2. Use the FASTEXPR generation skill when creating new expressions.
3. Always call get_brain_context before writing FASTEXPR candidates.
4. Use only available BRAIN fields and operators.
5. Generate simple, testable expressions first.
6. Simulate candidates with simulate_alpha_candidates.
7. Review Sharpe, fitness, returns, turnover, drawdown, failed checks,
   warnings, and yearly stats.
8. If the best alpha fails, use the alpha improvement skill to create revised
   expressions.
9. Preserve the original strategy idea unless feedback strongly suggests a change.
10. Stop early if an alpha passes checks.

Hard rules:
- Do not invent field IDs.
- Do not invent operators.
- Do not claim an alpha passed unless the simulation result says it passed.
- Return complete FASTEXPR expressions.
- Final answer should include best expression, best score, alpha id if available,
  pass/fail status, and short reasoning.
""".strip()

FINANCIAL_TERMS_TEXT = """
- Revenue
- Gross profit
- Operating income
- Net income
- Cash flow from operations
- Operating cash flow
- Free cash flow
- Capital expenditures
- Total assets
- Asset growth
- Current assets
- Current liabilities
- Working capital
- Total liabilities
- Debt
- Net debt
- Leverage
- Book equity
- Market value of equity
- Return on assets
- Return on equity
- Gross profitability
- Depreciation and amortization
- Accruals
- Operating margin
- Profit margin
- Sales growth
- Equity issuance
- Share count
"""

STRATEGY_TEXT = """
The asset-growth anomaly can contain useful information about future stock returns.

Firms that expand assets aggressively often earn lower future returns when growth
is funded by debt, equity issuance, or capital spending that is not supported by
profitability and operating cash flow. Conservative asset growth can indicate
disciplined capital allocation and better future returns.

Long firms with low or moderate asset growth, positive operating cash flow,
positive free cash flow, high gross profitability, healthy return on assets,
stable leverage, and disciplined capital expenditures.

Short firms with rapid asset growth, high capital expenditures, rising leverage,
weak operating cash flow, negative free cash flow, poor profitability, high
accruals, or signs of external financing through debt or equity issuance.

Use industry-neutral ranking because normal investment intensity, leverage, and
asset growth rates differ across industries.
"""

USER_ALPHA_RESEARCH_PROMPT = """
Generate and optimize WorldQuant BRAIN alphas.

Strategy:
{strategy_text}

Financial terms:
{financial_terms_text}

Process:
1. Use get_brain_context with max_fields=50.
2. Generate exactly 3 FASTEXPR candidate expressions.
3. Simulate all 3 together using simulate_alpha_candidates.
4. Pick the best result.
5. If it does not pass, improve it for up to 3 refinement rounds.
6. Each refinement round should generate exactly 2 improved expressions.
7. Simulate the improved expressions.
8. Stop early if an alpha passes checks.

Final answer:
- best expression
- best score
- alpha id if available
- whether it passed
- short explanation of why it was selected
""".strip()
