import time
from copy import deepcopy
from typing import Any

import requests

from constants import DEFAULT_SIMULATION_SETTINGS
from brain_tools.brain_scoring import brain_feedback_to_text, get_alpha_score


def _retry_after_seconds(response: requests.Response) -> float | None:
    retry_after = response.headers.get("Retry-After")
    if retry_after in (None, "", "0", 0):
        return None
    return float(retry_after)


def get_simulation_result_json(
    session: requests.Session,
    brain_api_url: str,
    alpha_id: str | None,
) -> dict[str, Any]:
    """
    Retrieve the full simulation result for a specific alpha.
    """
    if alpha_id is None:
        return {}

    while True:
        result = session.get(f"{brain_api_url}/alphas/{alpha_id}")
        retry_after = _retry_after_seconds(result)
        if retry_after is None:
            break
        time.sleep(retry_after)

    try:
        return result.json()
    except ValueError:
        print(
            f"alpha_id {alpha_id}, {result.headers}, "
            f"{result.text}, {result.status_code}"
        )
        return {}


def simulation_progress(
    session: requests.Session,
    brain_api_url: str,
    simulate_response: requests.Response,
) -> dict[str, Any]:
    """
    Monitor a simulation and return the result when complete.
    """
    if simulate_response.status_code // 100 != 2:
        print(
            "Simulation failed. "
            f"{simulate_response.text}, Status code: {simulate_response.status_code}"
        )
        return {"completed": False, "result": {}}

    simulation_progress_url = simulate_response.headers["Location"]
    error_flag = False
    retry_count = 0

    while True:
        simulation_progress_response = session.get(simulation_progress_url)
        if simulation_progress_response.status_code // 100 != 2:
            print(
                f"Simulation {simulation_progress_url}, "
                f"Status code: {simulation_progress_response.status_code}, Retry"
            )
            time.sleep(30)
            retry_count += 1

            if retry_count <= 2:
                continue

            print(
                f"Simulation {simulation_progress_url} failed, "
                f"Status code: {simulation_progress_response.status_code}"
            )
            error_flag = True
            break

        retry_after = _retry_after_seconds(simulation_progress_response)
        if retry_after is None:
            if simulation_progress_response.json().get("status", "ERROR") == "ERROR":
                error_flag = True
            break

        time.sleep(retry_after)

    response_json = simulation_progress_response.json()

    if error_flag:
        print(f"Simulation failed. {response_json}")
        return {"completed": False, "result": response_json}

    alpha_id = response_json.get("alpha")
    if not alpha_id:
        print(f'Simulation {response_json.get("id")} failed. {response_json}')
        return {"completed": False, "result": {}}

    simulation_result = get_simulation_result_json(session, brain_api_url, alpha_id)
    if not simulation_result:
        return {"completed": False, "result": {}}

    return {"completed": True, "result": simulation_result}


def multisimulation_progress(
    session: requests.Session,
    brain_api_url: str,
    simulate_response: requests.Response,
) -> dict[str, Any]:
    """
    Monitor multiple simulations and return all child results when complete.
    """
    if simulate_response.status_code // 100 != 2:
        print(
            "Simulation failed. "
            f"{simulate_response.text}, Status code: {simulate_response.status_code}"
        )
        return {"completed": False, "result": {}}

    simulation_progress_url = simulate_response.headers["Location"]
    error_flag = False

    while True:
        simulation_progress_response = session.get(simulation_progress_url)
        if simulation_progress_response.status_code // 100 != 2:
            time.sleep(30)

        retry_after = _retry_after_seconds(simulation_progress_response)
        if retry_after is None:
            if simulation_progress_response.json().get("status", "ERROR") == "ERROR":
                error_flag = True
            break

        time.sleep(retry_after)

    response_json = simulation_progress_response.json()
    children = response_json.get("children", [])

    if error_flag:
        if not children:
            print(f"Simulation failed. {response_json}")
            return {"completed": False, "result": {}}

        for child in children:
            child_progress = session.get(f"{brain_api_url}/simulations/{child}")
            print(f"Child Simulation failed: {child_progress.json()}")
        return {"completed": False, "result": {}}

    if not children:
        print(f'Multi-Simulation {response_json.get("id")} failed. {response_json}')
        return {"completed": False, "result": {}}

    children_list = []
    for child in children:
        child_progress = session.get(f"{brain_api_url}/simulations/{child}")
        child_json = child_progress.json()
        alpha_id = child_json.get("alpha")

        if not alpha_id:
            print(f'Child-Simulation {child_json.get("id")} failed. {child_json}')
            return {"completed": False, "result": {}}

        child_result = get_simulation_result_json(session, brain_api_url, alpha_id)
        children_list.append(child_result)

    return {"completed": True, "result": children_list}


def submit_multi_alpha_simulation(
    brain_client,
    brain_api_url: str,
    expressions: list[str],
    settings: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    if settings is None:
        settings = DEFAULT_SIMULATION_SETTINGS

    simulation_data_list = [
        {
            "type": "REGULAR",
            "settings": deepcopy(settings),
            "regular": expression,
        }
        for expression in expressions
    ]

    if len(simulation_data_list) == 1:
        simulate_response = brain_client.session.post(
            f"{brain_api_url}/simulations",
            json=simulation_data_list[0],
        )

        result = simulation_progress(
            brain_client.session,
            brain_api_url,
            simulate_response,
        )

        return [
            {
                "expression": expressions[0],
                "completed": result.get("completed", False),
                "result": result.get("result", {}),
            }
        ]

    simulate_response = brain_client.session.post(
        f"{brain_api_url}/simulations",
        json=simulation_data_list,
    )

    simulation_result = multisimulation_progress(
        brain_client.session,
        brain_api_url,
        simulate_response,
    )

    if not simulation_result["completed"]:
        return [
            {
                "expression": expression,
                "completed": False,
                "result": {},
            }
            for expression in expressions
        ]

    results = []
    for expression, result in zip(expressions, simulation_result["result"]):
        results.append(
            {
                "expression": expression,
                "completed": True,
                "result": result,
                "alpha_id": result.get("id"),
            }
        )

    return results


def simulate_multi_alpha_observations(
    brain_client,
    brain_api_url: str,
    expressions: list[str],
    verbose: bool = True,
) -> list[dict[str, Any]]:
    """
    Simulate multiple alpha expressions together and convert them into observations.
    """
    if not expressions:
        return []

    if verbose:
        print("=" * 80)
        print(f"Testing {len(expressions)} generated alphas with multi-simulation:")
        for expression in expressions:
            print("-", expression)

    simulation_results = submit_multi_alpha_simulation(
        brain_client=brain_client,
        brain_api_url=brain_api_url,
        expressions=expressions,
    )

    observations = []
    for expression, simulation_result in zip(expressions, simulation_results):
        simulation_result_text = brain_feedback_to_text(simulation_result)
        score = get_alpha_score(simulation_result)

        if verbose:
            print("=" * 80)
            print(f"Expression:\n{expression}")
            print(f"Score: {score}")
            print(f"Feedback:\n{simulation_result_text}")

        observations.append(
            {
                "expression": expression,
                "simulation_result": simulation_result,
                "simulation_result_text": simulation_result_text,
                "score": score,
            }
        )

    return observations
