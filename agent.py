from __future__ import annotations

from typing import Any

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from dotenv import load_dotenv
from langchain_aws import ChatBedrockConverse
from langgraph.checkpoint.memory import MemorySaver

from modules.prompts import SYSTEM_PROMPT
from brain_tools.wq_brain_tools import build_wq_brain_tools


load_dotenv()

DEFAULT_MODEL = ChatBedrockConverse(
    model_id="openai.gpt-oss-120b-1:0",
    region_name="us-east-1",
    temperature=0,
    max_tokens=4096,
    additional_model_request_fields={"reasoning_effort": "high"},
)


def build_alpha_deep_agent(
    *,
    brain_client: Any,
    brain_api_url: str = "https://api.worldquantbrain.com",
    model: ChatBedrockConverse = DEFAULT_MODEL,
    debug: bool = True,
) -> Any:
    tools = build_wq_brain_tools(
        brain_client=brain_client,
        brain_api_url=brain_api_url,
    )

    agent = create_deep_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        backend=FilesystemBackend(
            root_dir=".",
            virtual_mode=True,
        ),
        skills=["skills"],
        checkpointer=MemorySaver(),
        debug=debug,
    )

    return agent
