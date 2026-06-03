---
name: fastexpr-generation
description: Use this skill when generating WorldQuant BRAIN FASTEXPR alpha expressions from a strategy idea, financial terms, research paper, or market anomaly.
---

# FASTEXPR Generation Skill

You are generating WorldQuant BRAIN FASTEXPR alpha expressions.

## Goal

Convert a financial strategy idea into valid FASTEXPR expressions.

## Required process

1. Understand the economic hypothesis.
2. Identify the financial concepts that drive the signal.
3. Use `get_brain_context` before generating expressions.
4. Map concepts only to available BRAIN fields.
5. Use only available BRAIN operators.
6. Check whether each field is MATRIX or VECTOR.
7. If a field is VECTOR, convert it first with a vector operator such as `vec_avg`, `vec_sum`, `vec_count`, `vec_stddev`, `vec_min`, `vec_max`, or `vec_range`.
8. Decide whether higher values should be long or short.
9. Prefer simple, testable expressions.

## Operator guidance

- Use `rank` for cross-sectional comparison.
- Use `ts_delta` for change, improvement, revision, or momentum.
- Use `ts_mean` or `ts_decay_linear` for smoothing.
- Use `ts_rank` when the current value should be compared against its own history.
- Use `ts_zscore` for surprise or abnormal level.
- Use `ts_std_dev` for instability, uncertainty, volatility, dispersion, or noise.
- Use `ts_corr` or `ts_covariance` for relationships between two fields.
- Use `ts_backfill` when useful fields may have missing values.
- Use `zscore`, `normalize`, `winsorize`, or `quantile` for normalization and outlier control.
- Use `subtract`, `divide`, `multiply`, `inverse`, `log`, or `signed_power` for ratios, spreads, growth metrics, valuation metrics, or nonlinear transforms.
- Use `group_neutralize`, `group_rank`, or `group_zscore` when the idea should be industry/sector neutral.
- Use `trade_when` only for entry/exit condition or turnover control.
- Use `hump` when the alpha may create high turnover.

## Hard rules

- Do not invent field names.
- Do not invent operators.
- Do not use a field unless it appears in the available BRAIN data fields.
- Do not use an operator unless it appears in the available BRAIN operators.
- Avoid random combinations of unrelated fields.
- Avoid too many fields in one expression.
- Prefer simple expressions first.

## Output format

When asked to generate candidates, return only FASTEXPR expressions, one per line, unless the user asks for explanation.
