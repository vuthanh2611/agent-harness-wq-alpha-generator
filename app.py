from agent import build_alpha_deep_agent
from modules.brain_api_client import BrainAPIClient
from modules.prompts import (
    FINANCIAL_TERMS_TEXT,
    STRATEGY_TEXT,
    USER_ALPHA_RESEARCH_PROMPT,
)


def build_inputs() -> dict:
    content = USER_ALPHA_RESEARCH_PROMPT.format(
        financial_terms_text=FINANCIAL_TERMS_TEXT,
        strategy_text=STRATEGY_TEXT,
    )

    return {
        "messages": [
            {
                "role": "user",
                "content": content,
            }
        ]
    }


def print_update_chunk(chunk: dict) -> None:
    print("\n\n========== UPDATE ==========")

    namespace = chunk.get("ns", ())
    if namespace:
        print(f"Namespace: {namespace}")
    else:
        print("Namespace: main agent")

    data = chunk.get("data", {})
    for node_name, node_data in data.items():
        print(f"Node: {node_name}")

        messages = node_data.get("messages", []) if isinstance(node_data, dict) else []
        for message in messages:
            msg_type = getattr(message, "type", None)
            msg_name = getattr(message, "name", None)
            msg_content = getattr(message, "content", "")

            if msg_type == "tool":
                print(f"Tool result: {msg_name}")
                print(str(msg_content)[:1000])


def print_message_chunk(chunk: dict) -> None:
    token, _metadata = chunk["data"]

    tool_call_chunks = getattr(token, "tool_call_chunks", None)
    if tool_call_chunks:
        for tool_call in tool_call_chunks:
            tool_name = tool_call.get("name")
            tool_args = tool_call.get("args")

            if tool_name:
                print(f"\n\n========== TOOL CALL: {tool_name} ==========")

            if tool_args:
                print(tool_args, end="", flush=True)

    if getattr(token, "type", None) == "tool":
        print(f"\n\n========== TOOL RESULT: {getattr(token, 'name', '')} ==========")
        print(str(token.content)[:2000])

    content = getattr(token, "content", None)
    if content and not tool_call_chunks:
        print(content, end="", flush=True)


def main() -> None:
    brain_api_url = "https://api.worldquantbrain.com"
    brain_client = BrainAPIClient()
    brain_client.authenticate()

    agent = build_alpha_deep_agent(
        brain_client=brain_client,
        brain_api_url=brain_api_url,
        debug=True,
    )
    config = {"configurable": {"thread_id": "wq-alpha-asset-growth-001"}}

    for chunk in agent.stream(
        build_inputs(),
        config=config,
        stream_mode=["updates", "messages"],
        subgraphs=True,
        version="v2",
    ):
        chunk_type = chunk["type"]

        if chunk_type == "updates":
            print_update_chunk(chunk)
        elif chunk_type == "messages":
            print_message_chunk(chunk)

    print("\n\nDone.")


if __name__ == "__main__":
    main()
