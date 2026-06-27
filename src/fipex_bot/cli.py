"""
fipex_bot.cli
=============
Command-line entry point for the Fipex Telegram Bot.

Commands
--------
``fipex-bot db setup``
    Create the ``vehicles`` table and indexes in the FIPE PostgreSQL database.

``fipex-bot db populate``
    Stream the FIPE HuggingFace dataset and bulk-import it into PostgreSQL.

``fipex-bot bot start``
    Start the Telegram bot in long-polling mode.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

MAX_MESSAGE_LENGTH = 4096


def _split_message(text: str) -> list[str]:
    chunks: list[str] = []
    while len(text) > MAX_MESSAGE_LENGTH:
        split_at = text.rfind("\n", 0, MAX_MESSAGE_LENGTH)
        if split_at == -1:
            split_at = text.rfind(" ", 0, MAX_MESSAGE_LENGTH)
        if split_at == -1:
            split_at = MAX_MESSAGE_LENGTH
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip()
    if text:
        chunks.append(text)
    return chunks


# ---------------------------------------------------------------------------
# DB sub-commands
# ---------------------------------------------------------------------------


def _cmd_db_setup(args: argparse.Namespace) -> None:  # noqa: ARG001
    """Create the database schema and indexes."""
    from fipex_bot.db import create_schema

    logger.info("Setting up database schema…")
    create_schema()
    logger.info("Database schema ready.")


def _cmd_db_populate(args: argparse.Namespace) -> None:
    """Bulk-import the FIPE dataset into PostgreSQL."""
    from fipex_bot.db import populate_database

    dataset_name: str | None = args.dataset or os.environ.get("FIPEX_DATASET_NAME")
    if not dataset_name:
        logger.error(
            "Dataset name is required. Provide --dataset or set FIPEX_DATASET_NAME env var."
        )
        sys.exit(1)

    truncate: bool = args.truncate
    batch_size: int = args.batch_size

    logger.info("Populating database from dataset '%s'…", dataset_name)
    total = populate_database(
        dataset_name=dataset_name,
        batch_size=batch_size,
        truncate=truncate,
    )
    logger.info("Done. Inserted %d rows.", total)


# ---------------------------------------------------------------------------
# Bot sub-commands
# ---------------------------------------------------------------------------


def _cmd_bot_start(args: argparse.Namespace) -> None:  # noqa: ARG001
    """Start the Telegram bot in polling mode.

    ``Application.run_polling()`` manages its own event loop internally —
    it must be called from a *synchronous* context.  Wrapping it inside
    ``asyncio.run()`` would create a second loop and cause a
    ``RuntimeError: This event loop is already running`` crash.
    """
    import mlflow
    from telegram.ext import Application, CommandHandler, MessageHandler, filters

    token = os.environ["TELEGRAM_BOT_TOKEN"]
    tracking_uri = os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5000")

    mlflow.set_tracking_uri(tracking_uri)

    logger.info("Starting Fipex Telegram Bot…")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", _handle_start))
    app.add_handler(CommandHandler("help", _handle_help))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, _handle_message))

    # run_polling() is synchronous from the caller's perspective —
    # PTB creates and drives its own event loop internally.
    app.run_polling()


async def _handle_start(update, context) -> None:  # noqa: ANN001
    """Handle the /start command."""
    await update.message.reply_text(
        "Olá! 👋 Sou o Fipex Bot.\n\n"
        "Consulte o valor FIPE de qualquer veículo! Exemplos:\n"
        '• "Qual o valor do Civic 2020?"\n'
        '• "Preço da Hilux 2022 a diesel"\n'
        '• "Quanto vale uma CB 500 2019?"\n\n'
        "Digite sua consulta e eu responderei com os dados da tabela FIPE. 🚗"
    )


async def _handle_help(update, context) -> None:  # noqa: ANN001
    """Handle the /help command."""
    await update.message.reply_text(
        "ℹ️ *Como usar o Fipex Bot*\n\n"
        "Envie uma mensagem em linguagem natural perguntando sobre o preço "
        "FIPE de um veículo. Você pode mencionar:\n"
        "• Marca (ex: Honda, Toyota, Ford)\n"
        "• Modelo (ex: Civic, Corolla, Ka)\n"
        "• Ano (ex: 2020, 2022)\n"
        "• Código FIPE (ex: 002061-3)\n\n"
        'Também entendo perguntas de acompanhamento como "E o modelo 2021?".',
        parse_mode="Markdown",
    )


async def _handle_message(update, context) -> None:  # noqa: ANN001
    """Route a user text message through the AI agent and reply."""
    from fipex_bot.agent import run_agent
    from fipex_bot.session import get_session

    chat_id = str(update.message.chat.id)
    user_text = update.message.text

    logger.info("Message from chat_id=%s: %r", chat_id, user_text)

    session = get_session(chat_id)

    try:
        reply = await run_agent(
            user_input=user_text,
            session=session,
            user_id=chat_id,
        )
    except Exception as exc:
        logger.exception("Agent error for chat_id=%s: %s", chat_id, exc)
        reply = (
            "Desculpe, ocorreu um erro ao consultar o banco de dados. "
            "Por favor, tente novamente mais tarde."
        )

    for chunk in _split_message(reply):
        await update.message.reply_text(chunk)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fipex-bot",
        description="Fipex Telegram Bot — CLI for database setup and bot control.",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    subparsers.required = True

    # ---- db ----------------------------------------------------------------
    db_parser = subparsers.add_parser("db", help="Database management commands.")
    db_sub = db_parser.add_subparsers(dest="db_command", metavar="DB_COMMAND")
    db_sub.required = True

    db_sub.add_parser("setup", help="Create schema and indexes.")

    pop_parser = db_sub.add_parser("populate", help="Bulk-import the FIPE dataset.")
    pop_parser.add_argument(
        "--dataset",
        default=None,
        help="HuggingFace dataset name. Defaults to FIPEX_DATASET_NAME env var.",
    )
    pop_parser.add_argument(
        "--batch-size",
        type=int,
        default=100_000,
        dest="batch_size",
        help="Number of rows per COPY batch (default: 100 000).",
    )
    pop_parser.add_argument(
        "--truncate",
        action="store_true",
        default=False,
        help="Truncate the vehicles table before importing.",
    )

    # ---- bot ---------------------------------------------------------------
    bot_parser = subparsers.add_parser("bot", help="Telegram bot commands.")
    bot_sub = bot_parser.add_subparsers(dest="bot_command", metavar="BOT_COMMAND")
    bot_sub.required = True

    bot_sub.add_parser("start", help="Start the bot in polling mode.")

    return parser


def _dispatch(args: argparse.Namespace) -> None:
    if args.command == "db":
        if args.db_command == "setup":
            _cmd_db_setup(args)
        elif args.db_command == "populate":
            _cmd_db_populate(args)

    elif args.command == "bot":
        if args.bot_command == "start":
            _cmd_bot_start(args)


def cli() -> None:
    """Entry point for the ``fipex-bot`` console script."""
    parser = _build_parser()
    args = parser.parse_args()
    _dispatch(args)


if __name__ == "__main__":
    cli()
