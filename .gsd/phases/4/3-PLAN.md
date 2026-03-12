---
phase: 4
plan: 3
wave: 1
---

# Plan 4.3: Consolidated Progress Display & LLM User-State Awareness

## Objective
Fix two UX problems: (1) pipeline progress updates in Telegram look choppy — multiple rapid-fire messages instead of a clean, consolidated progress view. (2) The bot's LLM agent has zero awareness of user state (courses created, documents uploaded, free tier status, active jobs). Inject dynamic user context into the system prompt so the LLM can give contextual answers and suggest relevant commands.

## Context
- src/scorm_agents/bot/pipeline_runner.py (TelegramReporter)
- src/scorm_agents/bot/agent.py (SYSTEM_PROMPT, _build_messages, stream_response)
- src/scorm_agents/bot/db.py (get_user, get_user_jobs, get_free_runs_used)
- src/scorm_agents/bot/config.py (BotSettings)
- src/scorm_agents/progress.py (StageType, _STAGE_LABELS, TOTAL_VISUAL_STAGES)

## Tasks

<task type="auto">
  <name>Redesign TelegramReporter for consolidated single-message progress</name>
  <files>src/scorm_agents/bot/pipeline_runner.py</files>
  <action>
    Rewrite the TelegramReporter.__call__ method to maintain a SINGLE progress message
    that accumulates all stages into one block, instead of showing one-line updates.

    New approach — maintain a list of completed stages + current stage, render
    them as a single multi-line message each time:

    ```
    📦 Генерация курса

    ✅ Обработка документов (1m 23s)
    ✅ Проектирование структуры (2m 05s)
    ⏳ Генерация контента...
       ↳ Урок 3 из 8
    ⬜ Упаковка SCORM
    ```

    Implementation:
    1. Add `_stages_done: list[tuple[str, float]]` and `_current_stage: str | None`
       and `_current_detail: str` fields to TelegramReporter.__init__
    2. In __call__:
       - On "started": set `_current_stage` to stage_label, `_current_detail` = message
       - On "progress": update `_current_detail` = message
       - On "completed": move current to `_stages_done` with elapsed, clear current
       - On "error": mark with ❌
    3. After each event, call `_render()` → builds the full multi-line text, then `_send_or_edit`
    4. `_render()` logic:
       - Header: "📦 <b>Генерация курса</b>\n"
       - For each done stage: "✅ {label} ({elapsed})"
       - Current stage: "⏳ {label}...\n   ↳ {detail}" (if detail exists)
       - Remaining stages: "⬜ {label}"
       - Use Russian labels for stages in _STAGE_LABELS_RU dict:
         - ingestion → "Обработка документов"
         - architect → "Проектирование структуры"
         - content_generation → "Генерация контента"
         - packaging → "Упаковка SCORM"
    5. Keep the throttle mechanism (3s) for progress events, force for started/completed

    Why: Current approach creates rapid-fire partial updates that look "рвано" (choppy).
    The consolidated view shows the complete pipeline status at a glance.
  </action>
  <verify>uv run python -c "from scorm_agents.bot.pipeline_runner import TelegramReporter; print('import ok')"</verify>
  <done>TelegramReporter renders a single consolidated multi-line message with all stages visible; completed stages show elapsed time; current stage shows sub-progress</done>
</task>

<task type="auto">
  <name>Inject dynamic user context into LLM system prompt</name>
  <files>src/scorm_agents/bot/agent.py</files>
  <action>
    Make the system prompt dynamic by adding a new function `_build_user_context()`:

    1. Create `async def build_user_context(db, user_id, settings) -> str`:
       - Load user from DB: `get_user(db, user_id)`
       - Load jobs: `get_user_jobs(db, user_id)` (last 5)
       - Count free runs: `get_free_runs_used(db, user_id)`
       - Get active job count: `get_queued_jobs_count(db)`
       - Build a context block like:
         ```
         Состояние пользователя:
         • Имя: {user.full_name}
         • Курсов создано: {completed_count}
         • Бесплатные запуски: {free_runs_used}/{max_free_runs} использовано
         • {tier_status}  (either "Бесплатный тариф доступен" or "Лимит исчерпан — предложи связаться с нами")
         • Активные задания: {active_count} в очереди

         История курсов:
         {formatted recent jobs with status}
         ```

    2. Update `_build_messages()` signature to accept `user_context: str`:
       - Append user_context to the system prompt message:
         `SystemMessage(content=SYSTEM_PROMPT + "\n\n" + user_context)`

    3. Update `stream_response()` to:
       - Call `build_user_context(db, user_id, settings)` before building messages
       - Pass user_context to `_build_messages()`

    4. Add a COMMANDS section to the SYSTEM_PROMPT:
       ```
       Доступные команды бота:
       • /menu — Главное меню (предлагай, когда пользователь не знает что делать)
       • /help — Помощь
       • 📚 Создать курс — начать загрузку документов (предлагай, когда пользователь хочет создать курс)
       • 📊 Мои курсы — посмотреть историю курсов

       Предлагай подходящие команды, когда это уместно. Например:
       - Если пользователь хочет создать курс → предложи нажать "📚 Создать курс" в меню
       - Если спрашивает о прошлых курсах → предложи "📊 Мои курсы"
       - Если у пользователя исчерпан лимит → объясни и дай контакты
       ```

    Import additions: `get_user_jobs`, `get_free_runs_used`, `get_queued_jobs_count`
    from `scorm_agents.bot.db`

    Why: Without user context the LLM gives generic answers and can't suggest
    relevant actions. With DB-driven context, the LLM becomes a smart assistant
    aware of the user's journey.
  </action>
  <verify>uv run pytest tests/test_bot_agent.py -v</verify>
  <done>System prompt includes dynamic user state (name, course count, tier status, active jobs); LLM suggests relevant commands based on user state</done>
</task>

## Success Criteria
- [ ] Pipeline progress shows as ONE consolidated message with all stages visible
- [ ] Completed stages show elapsed time on the same message
- [ ] Current stage shows sub-progress detail (e.g. "Урок 3 из 8")
- [ ] LLM knows the user's name, course history, and free-tier status
- [ ] LLM suggests appropriate commands (/menu, create course, my courses)
- [ ] LLM tells exhausted-tier users to contact support
