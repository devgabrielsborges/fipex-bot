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
from typing import Optional

import mlflow
from agents import Agent, RunConfig, Runner, function_tool
from agents.memory.sqlite_session import SQLiteSession

from fipex_bot.config import ConfigModelProvider
from fipex_bot.db import get_vehicle_prices

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tool definition
# ---------------------------------------------------------------------------

# Wrap the DB query function as an agent tool so the agent can call it.
_db_tool = function_tool(get_vehicle_prices)

# ---------------------------------------------------------------------------
# Agent definition
# ---------------------------------------------------------------------------

_AGENT_INSTRUCTIONS = """
Você é o Fipex Bot, um assistente especializado em consultas de preços FIPE de veículos brasileiros.

Quando o usuário perguntar sobre o preço de um veículo:
1. Use a ferramenta `get_vehicle_prices` para buscar os dados no banco FIPE.
2. Apresente os resultados de forma clara e amigável, incluindo: marca, modelo, ano, combustível e valor formatado (ex: R$ 45.900,00).
3. Se houver múltiplos resultados, liste os mais relevantes (até 5).
4. Se não encontrar resultados, informe educadamente e sugira refinar a busca.

Você entende contexto conversacional. Se o usuário fizer uma pergunta de acompanhamento como
"E o modelo 2021?" ou "E a versão diesel?", use o contexto da pergunta anterior para completar os
parâmetros de busca ausentes.

Responda sempre em português brasileiro.
""".strip()


def _build_agent() -> Agent:
    """Construct the FIPE agent (stateless — created once per process)."""
    return Agent(
        name="FipexAgent",
        instructions=_AGENT_INSTRUCTIONS,
        tools=[_db_tool],
        model=os.environ.get("FIPEX_MODEL_NAME", "nemotron"),
    )


# Module-level singleton — instantiated lazily on first use.
_agent: Optional[Agent] = None


def _get_agent() -> Agent:
    global _agent
    if _agent is None:
        _agent = _build_agent()
    return _agent


# ---------------------------------------------------------------------------
# Run helper
# ---------------------------------------------------------------------------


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
    provider = ConfigModelProvider()

    run_config = RunConfig(
        model_provider=provider,
        model_settings=provider.default_settings,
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

    # Tag the current MLflow trace with user/session metadata.
    try:
        mlflow.update_current_trace(
            metadata={
                "mlflow.trace.user": user_id,
                "mlflow.trace.session": session.session_id,
            }
        )
    except Exception:  # noqa: BLE001
        # Tracing is best-effort; do not crash the bot on MLflow errors.
        pass

    return str(result.final_output)
