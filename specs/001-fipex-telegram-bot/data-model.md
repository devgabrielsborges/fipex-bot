# Data Model: Fipex Telegram Bot

This document defines the schemas and structures utilized by the Fipex Telegram Bot.

## 1. Vehicle Pricing Database (PostgreSQL)

The primary database holds the FIPE pricing reference data. This database is read-only for the bot agent, populated once via a bulk seeding process.

### Table: `vehicles`

| Column Name | Data Type | Constraints | Description |
|---|---|---|---|
| `id` | SERIAL | PRIMARY KEY | Unique surrogate identifier |
| `tipo_veiculo` | VARCHAR(50) | NOT NULL | Type of vehicle (e.g., "carros", "motos", "caminhoes") |
| `codigo_fipe` | VARCHAR(20) | NOT NULL | Unique FIPE code identifier |
| `nome_modelo` | VARCHAR(255) | NOT NULL | Name of the vehicle model |
| `nome_marca` | VARCHAR(100) | NOT NULL | Brand / Manufacturer name |
| `nome_combustivel`| VARCHAR(50) | NOT NULL | Fuel description (e.g., "Gasolina", "Diesel", "Flex") |
| `sigla_combustivel`| VARCHAR(10) | NOT NULL | Fuel shorthand character |
| `ano_modelo` | INTEGER | NOT NULL | Vehicle model year |
| `zero_km` | BOOLEAN | NOT NULL | Indicates if vehicle is brand new |
| `valor_centavos` | BIGINT | NOT NULL | Pricing value in cents (to prevent floating-point errors) |
| `valor_formatado` | VARCHAR(50) | NOT NULL | Formatted currency string (e.g. "R$ 45.900,00") |
| `mes_referencia` | INTEGER | NOT NULL | Reference month integer (1 to 12) |
| `ano_referencia` | INTEGER | NOT NULL | Reference year integer |

### Indexing Strategy
To ensure database search latency remains under 200ms:
- **`idx_vehicles_codigo_fipe`**: Index on `codigo_fipe` for exact matching lookups.
- **`idx_vehicles_search`**: Composite index on `(nome_marca, nome_modelo, ano_modelo)` for natural language text search filtering.

---

## 2. Session Memory Storage (SQLite)

Session tracking uses the default `SQLiteSession` schema.

### Table: `agent_sessions`
Stores metadata about unique users/conversations.

- `session_id` (TEXT PRIMARY KEY) - The user's phone number or telegram user ID.
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
- `updated_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)

### Table: `agent_messages`
Stores actual dialogue turns inside each session.

- `id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `session_id` (TEXT, Foreign Key referencing `agent_sessions(session_id)`)
- `message_data` (TEXT) - JSON representation of `TResponseInputItem` (role, content, etc.).
- `created_at` (TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
