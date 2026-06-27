"""
fipex_bot.agent
===============
Defines the FIPE OpenAI Agent with the database query tool and MLflow tracing.

The agent uses the ``openai-agents`` SDK with a LiteLLM backend, configured
through ``fipex_bot.config.ConfigModelProvider``.  Every run is traced via
MLflow, tagged with the caller's user/session identifiers.
"""

from __future__ import annotations

import logging
import os

import httpx
import mlflow
from agents import Agent, RunConfig, Runner, function_tool
from agents.memory.sqlite_session import SQLiteSession

from fipex_bot.config import ConfigModelProvider
from fipex_bot.db import get_vehicle_prices

logger = logging.getLogger(__name__)

# Trace every LLM call made through LiteLLM as child spans under the
# conversation-level trace created by @mlflow.trace on run_agent.
mlflow.litellm.autolog()

# ---------------------------------------------------------------------------
# Tool definition
# ---------------------------------------------------------------------------

# Wrap the DB query function as an agent tool so the agent can call it.
_db_tool = function_tool(get_vehicle_prices)


async def fetch_url(url: str) -> str:
    """Fetch the content of a web page and return it as plain text."""
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        resp = await client.get(url)
        resp.raise_for_status()
    return resp.text[:50_000]


_fetch_tool = function_tool(fetch_url)

# ---------------------------------------------------------------------------
# Agent definition
# ---------------------------------------------------------------------------


def _get_instructions() -> str:
    """Load and render the agent prompt template from the MLflow Prompt Registry."""
    from mlflow.genai import load_prompt

    prompt = load_prompt("prompts:/fipex-agent-instructions@latest")
    return (
        prompt.template.replace("{{tool_name}}", "get_vehicle_prices")
        .replace("{{max_results}}", "5")
        .replace("{{language}}", "português brasileiro")
        + """

You also have access to fetch_url(url: str) -> str. Use it to fetch the content
of any web page the user asks about or that may contain relevant information.
Call it with the full URL (including https://). The response is plain text,
truncated to 50 000 characters."""
    )


def _build_agent() -> Agent:
    """Construct the FIPE agent (stateless — created once per process)."""
    return Agent(
        name="FipexAgent",
        instructions=_get_instructions(),
        tools=[_db_tool, _fetch_tool],
        model=os.environ.get("FIPEX_MODEL_NAME", "nemotron"),
    )


# Module-level singleton — instantiated lazily on first use.
_agent: Agent | None = None


def _get_agent() -> Agent:
    global _agent
    if _agent is None:
        _agent = _build_agent()
    return _agent


# ---------------------------------------------------------------------------
# Run helper
# ---------------------------------------------------------------------------


@mlflow.trace(span_type="AGENT", name="conversation")
async def run_agent(
    user_input: str,
    session: SQLiteSession,
    user_id: str,
) -> str:
    """Run the FIPE agent for a single user turn.

    Parameters
    ----------
    user_input:
        The raw text message from the Telegram user.
    session:
        An ``SQLiteSession`` instance keyed by the user's chat ID.
    user_id:
        The Telegram chat ID string, used as MLflow trace metadata.

    Returns
    -------
    str
        The agent's final text response.
    """
    model_name = os.environ.get("FIPEX_MODEL_NAME", "nemotron")
    provider = ConfigModelProvider()

    run_config = RunConfig(
        model_provider=provider,
        model_settings=provider.get_settings_for_model(model_name),
        trace_metadata={
            "mlflow.trace.user": user_id,
            "mlflow.trace.session": session.session_id,
        },
    )

    agent = _get_agent()
    result = await Runner.run(
        agent,
        input=user_input,
        session=session,
        run_config=run_config,
    )

    mlflow.update_current_trace(
        session_id=session.session_id,
        user=user_id,
    )

    return str(result.final_output)
