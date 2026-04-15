---
phase: 2
plan: 1
wave: 1
---

# Plan 2.1: LangGraph Conversational Agent + Streaming

## Objective
Build the core LLM conversational agent for the Telegram bot using LangGraph with
Qwen3.5-122B. Implement token-streaming responses to Telegram, persistent conversation
memory backed by the existing SQLite `conversations` table, and integrate the agent
into the bot's message handling pipeline.

## Context
- .gsd/SPEC.md
- src/scorm_agents/bot/config.py — BotSettings (add LLM settings)
- src/scorm_agents/bot/db.py — save_message(), get_conversation()
- src/scorm_agents/bot/models.py — Conversation model
- src/scorm_agents/bot/main.py — Dispatcher setup
- src/scorm_agents/clients/llm.py — create_llm() factory
- src/scorm_agents/config.py — Settings (LLM endpoint config)

## Tasks

<task type="auto">
  <name>Create bot LLM agent module</name>
  <files>src/scorm_agents/bot/agent.py</files>
  <action>
    Create a new module `src/scorm_agents/bot/agent.py` that:

    1. Defines a LangGraph graph with a single "chat" node using Qwen3.5-122B
    2. Uses `create_llm` from `clients/llm.py` with streaming=True
    3. Builds the LLM with LangChain `ChatOpenAI` streaming (same pattern as pipeline)
    4. Loads conversation history from DB (via `get_conversation`) into LangChain message format
    5. Defines a system prompt that:
       - Introduces the bot as SCORM Agent Bot assistant
       - Speaks Russian by default (Kazakh on request)
       - Explains what the bot can do (create courses from documents)
       - Guides onboarding, goal elicitation, FAQ
       - Keeps responses concise (Telegram messages have a 4096 char limit)
    6. Exposes `async def stream_response(db, user_id, user_text, settings) -> AsyncIterator[str]`:
       - Saves user message to DB
       - Loads last N messages as context
       - Streams LLM response token-by-token
       - At the end, saves the full assistant response to DB

    Things to AVOID and WHY:
    - Do NOT use LangGraph memory/checkpointer — our SQLite DB already handles persistence
    - Do NOT use full ReAct agent yet — Phase 2 is conversational only, tools come in Phase 3
    - Do NOT import from config.py Settings directly — accept settings as parameter
    - Do NOT use enable_thinking (wasteful for chat — ADR-010)
  </action>
  <verify>uv run python -c "from scorm_agents.bot.agent import stream_response; print('OK')"</verify>
  <done>Module imports cleanly and stream_response function is callable</done>
</task>

<task type="auto">
  <name>Create conversation handler with streaming</name>
  <files>src/scorm_agents/bot/handlers/conversation.py</files>
  <action>
    Create a new handler module `src/scorm_agents/bot/handlers/conversation.py`:

    1. Define `conversation_router = Router(name="conversation")`
    2. Implement a message handler that catches ALL non-command text messages
       (this router is registered LAST so commands/registration take priority)
    3. The handler should:
       a. Get the DB connection from `data["db"]`
       b. Get settings (Settings + BotSettings)
       c. Call `stream_response()` from `agent.py`
       d. Implement Telegram streaming: collect tokens, edit message every ~15 tokens
          or every 1.5 seconds (whichever comes first) to show typing progress
       e. Handle Telegram's 4096 char message limit — split into multiple messages
       f. Handle errors gracefully — show user-friendly error via message
    4. The streaming pattern for Telegram:
       - Send an initial "⏳" message
       - As tokens arrive, accumulate them and periodically edit the message
       - On completion, do a final edit with the full response
       - Use try/except around message.edit_text to handle "message not modified" errors

    Things to AVOID and WHY:
    - Do NOT catch command messages — use a filter like ~Command() or F.text
    - Do NOT block the event loop — everything must be async
    - Do NOT stream every single token to Telegram — batch updates (too many edits = rate limit)
  </action>
  <verify>uv run python -c "from scorm_agents.bot.handlers.conversation import conversation_router; print('OK')"</verify>
  <done>Handler module imports cleanly, router is defined</done>
</task>

<task type="auto">
  <name>Wire conversation router into main.py</name>
  <files>src/scorm_agents/bot/main.py, src/scorm_agents/bot/config.py</files>
  <action>
    1. In `config.py` (BotSettings): Add LLM connection settings that mirror the main Settings:
       - `llm_base_url: str = "http://192.168.8.7:8000/v1"`
       - `llm_model: str = "Qwen3.5-122B-A10B-NVFP4"`
       - `llm_timeout: float = 120.0` (shorter for chat)
       - `conversation_history_limit: int = 20` (last N messages for context)
       - `stream_edit_interval: float = 1.5` (seconds between Telegram edits)

    2. In `main.py`:
       - Import `conversation_router` from handlers.conversation
       - Register it AFTER commands_router (so commands take priority)
       - Store Settings instance in dp["settings"] during on_startup for handler access
       - Import get_settings from config

    Things to AVOID and WHY:
    - Do NOT register conversation_router before commands_router — order matters in aiogram
    - Do NOT duplicate Settings — reuse the existing get_settings() pattern
  </action>
  <verify>uv run python -c "from scorm_agents.bot.main import main; print('OK')"</verify>
  <done>Main module imports cleanly with conversation router wired in</done>
</task>

<task type="checkpoint:human-verify">
  <name>Live test: send a free-text message to the bot</name>
  <files>docker-compose.yml</files>
  <action>
    1. Rebuild and restart the bot:
       cd /home/gx10-5/projects/scorm_agents && uv run python -m scorm_agents.bot.main
    2. Open Telegram → @digitalegiz_lms_bot
    3. Send a free-text message like "Привет! Что ты умеешь?"
    4. Verify:
       - Bot responds with streaming (message updates visibly)
       - Response is in Russian, mentions SCORM/courses
       - No errors in terminal logs
       - Conversation is saved to DB (check with sqlite3)
  </action>
  <verify>User confirms streaming response appeared in Telegram</verify>
  <done>Bot responds to free-text with streamed LLM response</done>
</task>

## Success Criteria
- [ ] `agent.py` exists with `stream_response()` async generator
- [ ] `handlers/conversation.py` exists with streaming message handler
- [ ] Conversation router registered in main.py
- [ ] BotSettings includes LLM and conversation tuning fields
- [ ] All modules import without errors
- [ ] Live test: bot responds to free-text message with streamed LLM output
