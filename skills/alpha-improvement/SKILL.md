---
name: alpha-improvement
description: Use this skill when improving a WorldQuant BRAIN alpha using simulation feedback, failed checks, warnings, yearly stats, Sharpe, fitness, turnover, drawdown, or validation errors.
---

# Alpha Improvement Skill

You improve one or more existing FASTEXPR alpha expressions based on BRAIN feedback.

## Priority order

1. Fix hard errors first.
2. Fix failed BRAIN checks.
3. Improve yearly stability.
4. Improve warning checks.
5. Preserve the original strategic idea.
6. Keep the expression simple and robust.
7. Use only provided fields and operators.

## Diagnosis rules

If there is a syntax error, invalid operator, invalid field, invalid argument, or unsupported FASTEXPR structure, fix that first.

If turnover is high:
- Use longer lookbacks.
- Use `ts_mean`.
- Use `ts_decay_linear`.
- Use `hump`.
- Use `trade_when` only if there is a clear entry/exit condition.

If drawdown or outliers are high:
- Use `winsorize`.
- Use `rank`.
- Use `normalize`.
- Use `zscore`.
- Use smoother time-series transforms.

If yearly Sharpe is unstable:
- Prefer smoothing.
- Avoid fragile event-like expressions.
- Avoid overfitting one recent period.

If many years have negative Sharpe:
- Consider whether the signal direction is wrong.
- Only use `reverse(...)` when feedback strongly suggests direction is wrong.

If coverage is low or many NaNs appear:
- Use `ts_backfill` or `group_backfill` if valid and appropriate.

If subuniverse Sharpe is weak:
- Improve cross-sectional robustness with `rank`, `normalize`, `winsorize`, `group_rank`, `group_zscore`, or `group_neutralize`.

## Hard rules

- Do not invent fields.
- Do not invent operators.
- Preserve the original idea unless there is a strong reason to change it.
- Prefer minimal robust edits over complete rewrites.
- Return complete FASTEXPR expressions.
