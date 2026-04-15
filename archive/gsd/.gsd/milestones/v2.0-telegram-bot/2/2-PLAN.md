---
phase: 2
plan: 2
wave: 2
---

# Plan 2.2: Routing, System Prompt Refinement & Tests

## Objective
Add proper FSM-based routing so commands and registration flow are isolated from
free-text conversation. Refine the system prompt with full bot personality.
Write unit tests for the agent module and conversation handler.

## Context
- .gsd/SPEC.md
- src/scorm_agents/bot/agent.py — stream_response (from Plan 2.1)
- src/scorm_agents/bot/handlers/conversation.py — conversation router (from Plan 2.1)
- src/scorm_agents/bot/states.py — RegistrationStates
- src/scorm_agents/bot/handlers/registration.py — registration flow
- tests/test_bot_db.py — existing DB tests
- tests/test_bot_handlers.py — existing handler tests

## Tasks

<task type="auto">
  <name>Add ConversationStates and routing guard</name>
  <files>src/scorm_agents/bot/states.py, src/scorm_agents/bot/handlers/conversation.py</files>
  <action>
    1. In `states.py` add a new state group:
       ```python
       class ConversationStates(StatesGroup):
           chatting = State()
       ```

    2. In `handlers/conversation.py`:
       - Import ConversationStates
       - Ensure handler only catches plain text (not commands, documents, contacts)
       - Use filter: only handle messages where the user is NOT in RegistrationStates
       - After registration completes, user automatically enters free-text mode
       - If user sends text while not registered (no phone), prompt to /start first

    3. In `handlers/registration.py`:
       - After registration completes (handle_contact), don't set any FSM state
         (or clear it) — free-text handler catches all non-command messages by default

    Things to AVOID and WHY:
    - Do NOT use complex FSM states for conversation — aiogram filters are enough
    - Do NOT break existing registration flow — it must still work
  </action>
  <verify>uv run python -c "from scorm_agents.bot.states import ConversationStates; print('OK')"</verify>
  <done>ConversationStates defined, routing filters prevent conflicts</done>
</task>

<task type="auto">
  <name>Write unit tests for agent and conversation handler</name>
  <files>tests/test_bot_agent.py</files>
  <action>
    Create `tests/test_bot_agent.py` with:

    1. Test system prompt construction:
       - Verify system prompt is non-empty
       - Verify it contains key phrases (SCORM, курс)

    2. Test conversation history loading:
       - Create test DB, save messages, verify they are loaded in correct format
       - Verify history limit is respected

    3. Test message splitting for Telegram limit:
       - Generate a 5000-char message, verify it's split into <4096-char chunks

    4. Test ConversationStates existence:
       - Verify ConversationStates.chatting exists

    5. Test conversation router structure:
       - Verify router name is "conversation"

    Use the same fixture pattern as existing tests (pytest + pytest-asyncio + tempfile DB).
    Mock the LLM calls — do NOT make real LLM requests in tests.

    Things to AVOID and WHY:
    - Do NOT make real API calls — mock the LLM
    - Do NOT test streaming internals — test the contract (input → output)
  </action>
  <verify>cd /home/gx10-5/projects/scorm_agents && uv run python -m pytest tests/test_bot_agent.py -v</verify>
  <done>All new tests pass, existing tests still pass</done>
</task>

<task type="checkpoint:human-verify">
  <name>Live test: verify routing (commands vs free-text)</name>
  <files>docker-compose.yml</files>
  <action>
    1. Restart the bot:
       cd /home/gx10-5/projects/scorm_agents && uv run python -m scorm_agents.bot.main
    2. Open Telegram → @digitalegiz_lms_bot
    3. Test routing:
       a. Send /help → should show help text instantly (no LLM call)
       b. Send /menu → should show inline keyboard instantly
       c. Send "Расскажи про создание курсов" → should trigger LLM streaming
       d. Send /start → should show welcome (not LLM)
    4. Verify in terminal logs:
       - Commands do NOT trigger LLM calls
       - Free-text DOES trigger LLM streaming
       - No errors or routing conflicts
  </action>
  <verify>User confirms commands and free-text are correctly routed</verify>
  <done>Commands handled instantly, free-text routed to LLM with streaming</done>
</task>

## Success Criteria
- [ ] ConversationStates.chatting defined in states.py
- [ ] Free-text messages correctly routed to conversation handler
- [ ] Commands (/start, /menu, /help) still work without hitting LLM
- [ ] Registration flow unaffected
- [ ] ≥5 new unit tests in test_bot_agent.py, all passing
- [ ] All 13 existing tests still pass
- [ ] Live test: commands instant, free-text streams from LLM
