import time


def extract_alpha_id_from_simulation_result(simulation_result: dict) -> str | None:
    """
    Extract alpha_id from different possible simulation result shapes.
    """

    if not simulation_result:
        return None

    # Shape from submit_multi_alpha_simulation
    if simulation_result.get("alpha_id"):
        return simulation_result["alpha_id"]

    result = simulation_result.get("result", simulation_result)

    # Common alpha result shape
    if isinstance(result, dict) and result.get("id"):
        return result["id"]

    # Sometimes alpha can be stored directly
    alpha = result.get("alpha") if isinstance(result, dict) else None

    if isinstance(alpha, str):
        return alpha

    if isinstance(alpha, dict):
        return alpha.get("id")

    return None


def recordset_json_to_text(recordset: dict, alpha_id: str | None = None) -> str:
    """
    Convert WorldQuant BRAIN recordset JSON directly into compact text.
    No pandas needed.
    """

    properties = recordset["schema"]["properties"]
    records = recordset["records"]

    columns = [item["name"] for item in properties]
    types = {item["name"]: item.get("type") for item in properties}
    titles = {item["name"]: item.get("title", item["name"]) for item in properties}

    lines = []

    if alpha_id is not None:
        lines.append(f"Alpha ID: {alpha_id}")
        lines.append("")

    recordset_name = recordset["schema"].get(
        "title",
        recordset["schema"].get("name", "Unknown"),
    )
    lines.append(f"Recordset: {recordset_name}")
    lines.append("")

    for record in records:
        row = dict(zip(columns, record))

        year = row.get("year", "")
        lines.append(f"Year {year}:")

        for col in columns:
            if col == "year":
                continue

            value = row.get(col)
            value_type = types.get(col)
            title = titles.get(col, col)

            if value is None:
                formatted_value = "None"

            elif value_type == "percent":
                formatted_value = f"{value:.2%}"

            elif value_type == "amount":
                formatted_value = f"{value:,.0f}"

            elif value_type == "decimal":
                formatted_value = f"{value:.2f}"

            elif value_type == "permyriad":
                formatted_value = f"{value:.6f}"

            else:
                formatted_value = str(value)

            lines.append(f"- {title}: {formatted_value}")

        lines.append("")

    return "\n".join(lines).strip()


def get_alpha_yearly_stats_text(
    brain_client,
    brain_api_url: str,
    alpha_id: str,
    max_retries: int = 5,
    wait_seconds: int = 10,
) -> str:
    """
    Fetch yearly-stats and return text directly.

    Handles cases where:
    - API returns 2xx but empty body
    - API returns 2xx but non-JSON body
    - yearly-stats recordset is not ready yet
    """

    url = brain_api_url + f"/alphas/{alpha_id}/recordsets/yearly-stats"

    last_error_text = ""

    for attempt in range(1, max_retries + 1):
        response = brain_client.session.get(url)

        response_text = response.text.strip() if response.text else ""

        # Case 1: request failed
        if response.status_code // 100 != 2:
            last_error_text = (
                f"Status code: {response.status_code}. "
                f"Response: {response_text[:500]}"
            )

            if attempt < max_retries:
                print(
                    f"Could not fetch yearly stats for alpha {alpha_id}. "
                    f"{last_error_text}. Waiting {wait_seconds}s and retrying... "
                    f"Attempt {attempt}/{max_retries}"
                )
                time.sleep(wait_seconds)
                continue

            return (
                f"Could not fetch yearly stats for alpha {alpha_id}. "
                f"{last_error_text}"
            )

        # Case 2: status is 2xx but body is empty
        if not response_text:
            last_error_text = "Response body was empty."

            if attempt < max_retries:
                print(
                    f"Yearly stats for alpha {alpha_id} returned empty body. "
                    f"Waiting {wait_seconds}s and retrying... "
                    f"Attempt {attempt}/{max_retries}"
                )
                time.sleep(wait_seconds)
                continue

            return (
                f"Could not fetch yearly stats for alpha {alpha_id}. "
                f"{last_error_text}"
            )

        # Case 3: body exists but is not JSON yet
        try:
            yearly_stats_json = response.json()
        except ValueError:
            last_error_text = (
                "Response was not valid JSON. "
                f"Response preview: {response_text[:500]}"
            )

            if attempt < max_retries:
                print(
                    f"Yearly stats for alpha {alpha_id} returned non-JSON response. "
                    f"Waiting {wait_seconds}s and retrying... "
                    f"Attempt {attempt}/{max_retries}"
                )
                time.sleep(wait_seconds)
                continue

            return (
                f"Could not fetch yearly stats for alpha {alpha_id}. "
                f"{last_error_text}"
            )

        # Case 4: JSON exists but has no records yet
        records = yearly_stats_json.get("records", [])

        if not records:
            last_error_text = "Yearly stats JSON exists but records are empty."

            if attempt < max_retries:
                print(
                    f"Yearly stats for alpha {alpha_id} found but records are empty. "
                    f"Waiting {wait_seconds}s and retrying... "
                    f"Attempt {attempt}/{max_retries}"
                )
                time.sleep(wait_seconds)
                continue

            return (
                f"Could not fetch yearly stats for alpha {alpha_id}. "
                f"{last_error_text}"
            )

        # Success
        return recordset_json_to_text(
            recordset=yearly_stats_json,
            alpha_id=alpha_id,
        )

    return (
        f"Could not fetch yearly stats for alpha {alpha_id}. "
        f"Last error: {last_error_text}"
    )


def get_alpha_stats_text_from_simulation_result(
    brain_client,
    brain_api_url: str,
    simulation_result: dict,
) -> tuple[str | None, str]:
    """
    Extract alpha_id from simulation result and return yearly stats text.
    """

    alpha_id = extract_alpha_id_from_simulation_result(simulation_result)

    if alpha_id is None:
        return None, "Alpha ID not found. Could not fetch yearly stats."

    alpha_stats_text = get_alpha_yearly_stats_text(
        brain_client=brain_client,
        brain_api_url=brain_api_url,
        alpha_id=alpha_id,
    )

    return alpha_id, alpha_stats_text
