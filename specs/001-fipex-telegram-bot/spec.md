# Feature Specification: Fipex Telegram Bot

**Feature Branch**: `001-fipex-telegram-bot`

**Created**: 2026-06-27

**Status**: Draft

**Input**: User description: "let's create a telegram bot for answering things related to fipex. let's use python-telegram-bot for it. the bot will be an agent created with openai-agents[litellm]. we will trace it all using the mlflow infra already defined here. we need to setup session management, let's use the user's number as key for session tracking, tools for interacting with the db ( only get ). first of all, we need to create and populate the db with the data from dataset, let's setup other postgres for it. here is the info: [DataFrame info showing vehicle and pricing columns] the user will interact with the bot like a normal conversation. use the skills defined in @[.agents] for creating proper mlflow tracing."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Conversational Vehicle FIPE Query (Priority: P1)

As a user, I want to ask questions about vehicle FIPE values, brands, models, and years in natural language, so that I can easily find the info without navigating complex forms.

**Why this priority**: This is the core MVP functionality of the bot. Without it, the product has no value.

**Independent Test**: Send a query like "Qual o valor do Civic 2020?" (What is the price of the Civic 2020?) and receive the correct formatted FIPE value from the database.

**Acceptance Scenarios**:

1. **Given** a user has started a conversation, **When** they ask for the FIPE price of a specific vehicle model and year, **Then** the bot retrieves the correct formatted price and details from the dataset and replies with them.
2. **Given** a user has started a conversation, **When** they ask about a vehicle that doesn't exist in the database, **Then** the bot politely informs them that the vehicle details could not be found.

---

### User Story 2 - Context-Aware Conversation (Priority: P2)

As a user, I want the bot to remember my previous questions in our conversation, so that I can ask follow-up questions without repeating the vehicle brand or model.

**Why this priority**: Enhances the user experience by making the interaction feel like a natural conversation rather than a series of disconnected search queries.

**Independent Test**: Ask "Qual o valor do Civic 2020?" followed by "E do modelo 2021?", and verify the bot correctly responds with the 2021 Honda Civic price.

**Acceptance Scenarios**:

1. **Given** a user is in an active chat session, **When** they ask a follow-up question referencing a previous vehicle context (e.g., brand, model), **Then** the bot uses the session context to resolve the vehicle details and returns the correct price for the new parameter.

---

### User Story 3 - Session Separation (Priority: P3)

As a user, I want my conversation to be isolated from other users' conversations, so that there is no mix-up of context or data.

**Why this priority**: Essential for correctness and privacy; users must not see or inherit the context of other users' queries.

**Independent Test**: Simulating concurrent queries from two different user identifiers shows that each chat path maintains its own independent history.

**Acceptance Scenarios**:

1. **Given** two users with different identifiers are interacting with the system, **When** they ask questions about different vehicles, **Then** each user receives responses based only on their own conversation history.

---

### Edge Cases

- **Database / API Timeout**: If the database query times out or fails, the system should gracefully inform the user that it is temporarily unable to retrieve the data, rather than crashing or ignoring the message.
- **Ambiguous Queries**: If the user queries a vehicle model that has multiple matches (e.g., different engine sizes or trims), the system should ask for clarification or present the matches clearly.
- **Unsupported Message Types**: If a user sends a media file (like an image or voice message), the bot should politely notify them that it currently only supports text messages.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST support natural language input for querying vehicle FIPE data.
- **FR-002**: The system MUST store and query vehicle data including FIPE code, model, brand, fuel type, year, zero km status, value, and reference month/year.
- **FR-003**: The system MUST identify users and track conversation sessions using the user's phone number as the key.
- **FR-004**: The system MUST maintain conversation context across multiple turns for each session.
- **FR-005**: The system MUST trace conversation execution, model inputs/outputs, and tool execution steps for observability.
- **FR-006**: The system MUST only support read-only (GET) operations on the vehicle dataset from the conversational agent.

### Key Entities *(include if feature involves data)*

- **Vehicle**: Represents a vehicle entry in the database. Key attributes include FIPE code, brand, model, year, fuel type, value (cents and formatted), and reference date.
- **User Session**: Represents an active conversation session. Key attributes include User ID (phone number) and conversation history.
- **Execution Trace**: Represents an observability trace of the system execution. Key attributes include Trace ID, steps, duration, model inputs/outputs, and tool calls.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users receive a response to their vehicle query within 3 seconds under normal network conditions.
- **SC-002**: The system successfully maintains and resolves follow-up context for at least 90% of multi-turn queries.
- **SC-003**: 100% of user conversations and internal steps (such as database calls) are traced and logged in the observability system.
- **SC-004**: System isolates session context completely so that no user can see or access another user's session history.

## Assumptions

- **A-001**: The bot interacts primarily in Portuguese, as FIPE is a Brazilian standard and the database attributes are in Portuguese.
- **A-002**: The vehicle database will be populated from the provided dataset containing ~19M rows.
- **A-003**: The system is designed to run in a containerized environment (e.g., docker-compose) alongside the required database and observability infrastructure.
- **A-004**: Standard session expiration rules (e.g. timeout after inactivity) apply to session management.
