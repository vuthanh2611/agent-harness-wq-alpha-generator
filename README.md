# WorldQuant BRAIN Agent Harness

This repo contains a Deep Agents workflow for generating, simulating, scoring,
and refining WorldQuant BRAIN FASTEXPR alpha candidates.

The app runs one main agent with:

- BRAIN API tools for context, simulation, scoring, and yearly stats.
- Skills in `skills/` for FASTEXPR generation and alpha improvement guidance.
- Prompt templates in `modules/prompts.py`.
- A `BrainAPIClient` wrapper for authentication and BRAIN API requests.

## Project Layout

```text
agent.py                    # Builds the Deep Agent
app.py                      # CLI entry point and stream printing
constants.py                # Shared API endpoints and simulation defaults
brain_tools/                # BRAIN context, simulation, scoring, stats, tools
modules/brain_api_client.py # Authenticated BRAIN API client
modules/prompts.py          # System prompt and user prompt templates
skills/                     # Deep Agents skill instructions
requirements.txt            # Pinned runtime dependencies
```

## Setup

Create and activate an environment, then install dependencies:

```bash
pip install -r requirements.txt
```

Create a local `.env` file from the example:

```bash
cp .env.example .env
```

Fill in:

```text
BRAIN_EMAIL=
BRAIN_PASSWORD=
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_SESSION_TOKEN=
AWS_DEFAULT_REGION=us-east-1
```

`BRAIN_EMAIL` and `BRAIN_PASSWORD` are used for WorldQuant BRAIN
authentication. AWS credentials are used by `ChatBedrockConverse` in
`agent.py`.

## Run

```bash
python app.py
```

The default strategy and financial-term prompt live in `modules/prompts.py`.
The run flow asks the agent to:

1. Fetch BRAIN context with available fields and operators.
2. Generate three FASTEXPR alpha candidates.
3. Simulate the candidates together.
4. Select the best result.
5. Refine failed candidates for up to three rounds.
6. Print the best expression, score, alpha id, pass/fail status, and reasoning.


