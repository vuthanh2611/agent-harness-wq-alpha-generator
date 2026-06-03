from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from brain_tools.brain_context import (
    get_brain_field_metadata,
    fields_to_text,
    get_operator_by_category,
    operators_to_text,
)
from brain_tools.brain_scoring import alpha_passed
from brain_tools.brain_simulation import simulate_multi_alpha_observations
from brain_tools.brain_stats import get_alpha_stats_text_from_simulation_result


def build_wq_brain_tools(
    brain_client,
    brain_api_url: str = "https://api.worldquantbrain.com",
):
    """
    Build LangChain/Deep Agents tools with brain_client captured in closure.
    """

    @tool
    def get_brain_context(
        max_fields: int | None = None,
        random_sample: bool = False,
        seed: int | None = None,
    ) -> str:
        """
        Fetch available WorldQuant BRAIN operators and data fields.

        Use this before generating FASTEXPR alphas so you only use valid
        operators and valid field IDs.
        """

        operator_by_category = get_operator_by_category(
            brain_client=brain_client,
            brain_api_url=brain_api_url,
        )

        field_metadata = get_brain_field_metadata(
            brain_client=brain_client,
            brain_api_url=brain_api_url,
            max_fields=max_fields,
            random_sample=random_sample,
            seed=seed,
        )

        operators_text = operators_to_text(operator_by_category)
        fields_text = fields_to_text(field_metadata)

        return f"""
Available BRAIN data fields:
{fields_text}

Available BRAIN operators:
{operators_text}
""".strip()

    @tool
    def simulate_alpha_candidates(expressions: list[str]) -> dict[str, Any]:
        """
        Submit one or more FASTEXPR alpha candidates to WorldQuant BRAIN,
        wait for simulation results, convert feedback to text, score each alpha,
        and return the best candidate.

        Use this after generating candidate FASTEXPR expressions.
        """

        observations = simulate_multi_alpha_observations(
            brain_client=brain_client,
            brain_api_url=brain_api_url,
            expressions=expressions,
            verbose=False,
        )

        if not observations:
            return {
                "completed": False,
                "message": "No simulation observations returned.",
                "observations": [],
            }

        sorted_observations = sorted(
            observations,
            key=lambda obs: obs.get("score", -999999.0),
            reverse=True,
        )

        best_observation = sorted_observations[0]

        alpha_id, alpha_stats_text = get_alpha_stats_text_from_simulation_result(
            brain_client=brain_client,
            brain_api_url=brain_api_url,
            simulation_result=best_observation["simulation_result"],
        )

        best_observation["alpha_id"] = alpha_id
        best_observation["alpha_stats_text"] = alpha_stats_text
        best_observation["passed"] = alpha_passed(best_observation["simulation_result"])

        return {
            "completed": True,
            "best_expression": best_observation["expression"],
            "best_score": best_observation["score"],
            "best_alpha_id": alpha_id,
            "best_passed": best_observation["passed"],
            "best_feedback": best_observation["simulation_result_text"],
            "best_yearly_stats": alpha_stats_text,
            "all_observations": sorted_observations,
        }

    return [get_brain_context, simulate_alpha_candidates]
