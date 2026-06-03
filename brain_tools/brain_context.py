from collections import defaultdict
import random
from typing import Any


def get_brain_operators(
    brain_client,
    brain_api_url: str = "https://api.worldquantbrain.com",
) -> list[dict[str, Any]]:
    """
    Fetch all WorldQuant BRAIN operators.
    """
    response = brain_client.session.get(f"{brain_api_url}/operators")
    response.raise_for_status()
    return response.json()


def group_operators_by_category(
    operators: list[dict[str, Any]],
) -> dict[str, list[dict[str, str]]]:
    """
    Group BRAIN operators by category and keep the useful fields.
    """
    operator_by_category = defaultdict(list)

    for op in operators:
        category = op.get("category", "Uncategorized")

        operator_by_category[category].append(
            {
                "name": op.get("name", "N/A"),
                "type": op.get("type", "SCALAR"),
                "definition": op.get("definition", "N/A"),
                "description": op.get("description", "N/A"),
            }
        )

    return dict(operator_by_category)


def get_operator_by_category(
    brain_client,
    brain_api_url: str = "https://api.worldquantbrain.com",
) -> dict[str, list[dict[str, str]]]:
    """
    Fetch operators from BRAIN and group them by category.
    """
    operators = get_brain_operators(
        brain_client=brain_client,
        brain_api_url=brain_api_url,
    )

    return group_operators_by_category(operators)


def get_brain_data_fields(
    brain_client,
    brain_api_url: str = "https://api.worldquantbrain.com",
    instrument_type: str = "EQUITY",
    region: str = "USA",
    delay: int = 1,
    universe: str = "TOP3000",
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """
    Fetch data fields from WorldQuant BRAIN.
    """
    params = {
        "instrumentType": instrument_type,
        "region": region,
        "delay": delay,
        "universe": universe,
        "limit": limit,
        "offset": offset,
    }

    response = brain_client.session.get(
        f"{brain_api_url}/data-fields",
        params=params,
    )

    response.raise_for_status()

    data = response.json()
    return data.get("results", [])


def get_all_brain_data_fields(
    brain_client,
    brain_api_url: str = "https://api.worldquantbrain.com",
    instrument_type: str = "EQUITY",
    region: str = "USA",
    delay: int = 1,
    universe: str = "TOP3000",
    limit: int = 50,
    offset: int = 0,
    max_fields: int | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch all paginated data fields from WorldQuant BRAIN.

    If max_fields is provided, stop once that many fields have been collected.
    """
    all_fields: list[dict[str, Any]] = []
    current_offset = offset

    while True:
        page = get_brain_data_fields(
            brain_client=brain_client,
            brain_api_url=brain_api_url,
            instrument_type=instrument_type,
            region=region,
            delay=delay,
            universe=universe,
            limit=limit,
            offset=current_offset,
        )

        if not page:
            break

        all_fields.extend(page)

        if max_fields is not None and len(all_fields) >= max_fields:
            return all_fields[:max_fields]

        if len(page) < limit:
            break

        current_offset += limit

    return all_fields


def normalize_brain_field(field: dict[str, Any]) -> dict[str, Any]:
    """
    Convert raw BRAIN field metadata into a compact LLM-friendly format.
    """
    return {
        "id": field.get("id", "N/A"),
        "type": field.get("type", "N/A"),
        "description": field.get("description", "N/A"),
        "dataset_id": field.get("dataset", {}).get("id", "N/A"),
        "dataset_name": field.get("dataset", {}).get("name", "N/A"),
        "category": field.get("category", {}).get("name", "N/A"),
        "subcategory": field.get("subcategory", {}).get("name", "N/A"),
        "coverage": field.get("coverage", "N/A"),
        "dateCoverage": field.get("dateCoverage", "N/A"),
        "userCount": field.get("userCount", "N/A"),
        "alphaCount": field.get("alphaCount", "N/A"),
        "pyramidMultiplier": field.get("pyramidMultiplier", "N/A"),
    }


def get_brain_field_metadata(
    brain_client,
    brain_api_url: str = "https://api.worldquantbrain.com",
    instrument_type: str = "EQUITY",
    region: str = "USA",
    delay: int = 1,
    universe: str = "TOP3000",
    limit: int = 50,
    offset: int = 0,
    max_fields: int | None = None,
    random_sample: bool = False,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch BRAIN data fields and return compact metadata:
    id, type, description, dataset, category, coverage, etc.
    """
    raw_fields = get_all_brain_data_fields(
        brain_client=brain_client,
        brain_api_url=brain_api_url,
        instrument_type=instrument_type,
        region=region,
        delay=delay,
        universe=universe,
        limit=limit,
        offset=offset,
        max_fields=None if random_sample else max_fields,
    )

    if max_fields is not None:
        if random_sample:
            rng = random.Random(seed)
            sample_size = min(max_fields, len(raw_fields))
            raw_fields = rng.sample(raw_fields, sample_size)
        else:
            raw_fields = raw_fields[:max_fields]

    return [normalize_brain_field(field) for field in raw_fields]


def operators_to_text(operator_by_category: dict[str, list[dict[str, str]]]) -> str:
    sections = []

    for category, ops in operator_by_category.items():
        sections.append(f"\n## {category}")

        for op in ops:
            sections.append(
                f"""
Name: {op.get("name", "N/A")}
Type: {op.get("type", "SCALAR")}
Definition: {op.get("definition", "N/A")}
Description: {op.get("description", "N/A")}
""".strip()
            )

    return "\n\n".join(sections)


def fields_to_text(fields: list[dict[str, Any]]) -> str:
    """
    Convert field metadata into LLM-friendly text.
    """
    sections = []

    for field in fields:
        sections.append(
            f"""
Field ID: {field.get("id", "N/A")}
Type: {field.get("type", "N/A")}
Description: {field.get("description", "N/A")}
Dataset: {field.get("dataset_name", "N/A")} ({field.get("dataset_id", "N/A")})
Category: {field.get("category", "N/A")} / {field.get("subcategory", "N/A")}
Coverage: {field.get("coverage", "N/A")}
Date Coverage: {field.get("dateCoverage", "N/A")}
User Count: {field.get("userCount", "N/A")}
Alpha Count: {field.get("alphaCount", "N/A")}
Pyramid Multiplier: {field.get("pyramidMultiplier", "N/A")}
""".strip()
        )

    return "\n\n".join(sections)
