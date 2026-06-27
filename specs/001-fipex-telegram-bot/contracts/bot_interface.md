# Telegram Bot Interface Contract

This document describes the message flow and user interaction contract for the Fipex Telegram Bot.

## 1. Telegram Message Input Interface
The bot handles message events from the Telegram API.

- **Sender Identifier**: `message.chat.id` (internal ID) and `message.from_user.username` / `message.from_user.first_name`.
- **Session Key**: Derived from `message.chat.id` (as the unique user number/key).
- **Content Types Supported**:
  - `text`: Plain text string containing the natural language query.
- **Commands**:
  - `/start`: Initializes/resets the conversation. Returns a welcome message explaining how to query FIPE prices.
  - `/help`: Returns instructions and examples of queries the user can make.

---

## 2. Bot Message Output Interface
The bot sends markdown text messages back to the user chat.

- **Standard Response**: Plain text or markdown explaining the queried vehicle price or requesting clarification.
- **Error Handling Response**: Replaces failure stack traces with polite, user-friendly notices (e.g. *"Desculpe, ocorreu um erro ao consultar o banco de dados. Por favor, tente novamente mais tarde."*).
