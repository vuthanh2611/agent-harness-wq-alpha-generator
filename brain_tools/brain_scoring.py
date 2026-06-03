def format_check(check: dict) -> str:
    parts = [
        check.get("name", "N/A"),
        f"result={check.get('result', 'N/A')}",
        f"value={check.get('value', 'N/A')}",
        f"limit={check.get('limit', 'N/A')}",
    ]

    if "year" in check:
        parts.append(f"year={check['year']}")

    if "startDate" in check:
        parts.append(f"startDate={check['startDate']}")

    if "endDate" in check:
        parts.append(f"endDate={check['endDate']}")

    return "- " + ", ".join(parts)


def brain_feedback_to_text(simulation_result: dict) -> str:
    result = simulation_result.get("result", simulation_result)
    is_result = result.get("is", {})
    checks = is_result.get("checks", [])

    passed_checks = [
        format_check(check) for check in checks if check.get("result") == "PASS"
    ]
    failed_checks = [
        format_check(check) for check in checks if check.get("result") == "FAIL"
    ]
    warning_checks = [
        format_check(check) for check in checks if check.get("result") == "WARNING"
    ]
    error_checks = [
        format_check(check) for check in checks if check.get("result") == "ERROR"
    ]

    classifications = [
        item.get("name", "N/A") for item in result.get("classifications", [])
    ]

    classifications_text = (
        "\n".join("- " + classification for classification in classifications)
        if classifications
        else "None"
    )
    passed_checks_text = "\n".join(passed_checks) if passed_checks else "None"
    failed_checks_text = "\n".join(failed_checks) if failed_checks else "None"
    warning_checks_text = "\n".join(warning_checks) if warning_checks else "None"
    error_checks_text = "\n".join(error_checks) if error_checks else "None"

    result_text = f"""
Alpha ID: {result.get("id", "N/A")}
Status: {result.get("status", "N/A")}
Stage: {result.get("stage", "N/A")}

Expression:
{result.get("regular", {}).get("code", "N/A")}

Main metrics:
Sharpe: {is_result.get("sharpe", "N/A")}
Fitness: {is_result.get("fitness", "N/A")}
Returns: {is_result.get("returns", "N/A")}
Turnover: {is_result.get("turnover", "N/A")}
Drawdown: {is_result.get("drawdown", "N/A")}
Margin: {is_result.get("margin", "N/A")}

Classifications:
{classifications_text}

Passed checks:
{passed_checks_text}

Failed checks:
{failed_checks_text}

Warning checks:
{warning_checks_text}

Error checks:
{error_checks_text}
""".strip()

    return result_text


def get_alpha_score(simulation_result: dict) -> float:
    """
    Simple scoring function for comparing alpha candidates.
    You can customize this later.
    """

    if not simulation_result or not simulation_result.get("completed"):
        return -999999.0

    result = simulation_result.get("result", {})
    result = result.get("result", result)

    is_result = result.get("is", {})

    sharpe = is_result.get("sharpe") or 0
    fitness = is_result.get("fitness") or 0
    returns = is_result.get("returns") or 0
    turnover = is_result.get("turnover") or 0
    drawdown = is_result.get("drawdown") or 0

    checks = is_result.get("checks", [])

    failed_count = 0
    warning_count = 0
    error_count = 0

    for check in checks:
        check_result = str(check.get("result", "")).upper()

        if check_result == "PASS":
            continue
        elif check_result == "FAIL":
            failed_count += 1
        elif check_result == "WARNING":
            warning_count += 1
        elif check_result == "ERROR":
            error_count += 1

    score = (
        sharpe * 3.0
        + fitness * 4.0
        + returns * 1.0
        - failed_count * 10.0
        - error_count * 30.0
        - warning_count * 2.0
        - abs(drawdown) * 0.5
        - max(turnover - 0.7, 0) * 2.0
    )

    return float(score)


def alpha_passed(simulation_result: dict) -> bool:
    """
    Decide whether the alpha passed enough checks to stop early.
    """

    if not simulation_result or not simulation_result.get("completed"):
        return False

    result = simulation_result.get("result", {})
    result = result.get("result", result)

    is_result = result.get("is", {})
    checks = is_result.get("checks", [])

    failed_checks = [check for check in checks if check.get("result") == "FAIL"]

    return len(failed_checks) == 0
