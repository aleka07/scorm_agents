"""Pipeline runner — bridges the bot queue worker to the SCORM generation pipeline.

Runs the full pipeline (ingest → architect → write+assess → package) for a single job,
sending real-time progress updates to the user's Telegram chat via TelegramReporter.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import time
from pathlib import Path
from typing import TYPE_CHECKING

from aiogram import Bot, types

from scorm_agents.bot.db import (
    create_course,
    delete_syllabus_config,
    get_job,
    get_syllabus_config,
    get_user,
    increment_free_runs_used,
    update_course_status,
    update_job_status,
    update_job_proposed_structure,
)
from scorm_agents.bot.job_tracker import JobTracker
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.progress import (
    ProgressEvent,
    StageType,
    _format_elapsed,
)

if TYPE_CHECKING:
    import aiosqlite
    from scorm_agents.bot.config import BotSettings

logger = logging.getLogger(__name__)


class JobCancelledError(Exception):
    """Raised when a job is cancelled by an admin via cooperative cancellation."""


class TelegramReporter:
    """Sends pipeline progress events to a Telegram chat as one consolidated message.

    Maintains a single status message that accumulates all stages:
    - ✅ completed stages with elapsed time
    - ⏳ current stage with sub-progress detail
    - ⬜ remaining stages

    Implements the ProgressCallback protocol. Throttles message edits
    to avoid hitting Telegram rate limits.
    """

    _STAGE_LABELS: dict[str, dict[StageType, str]] = {
        "en": {
            StageType.INGESTION: "Processing documents",
            StageType.ARCHITECT: "Designing structure",
            StageType.CONTENT_GENERATION: "Generating content",
            StageType.ASSESSMENT: "Generating content",
            StageType.PACKAGING: "Packaging SCORM",
        },
        "ru": {
            StageType.INGESTION: "Обработка документов",
            StageType.ARCHITECT: "Проектирование структуры",
            StageType.CONTENT_GENERATION: "Генерация контента",
            StageType.ASSESSMENT: "Генерация контента",
            StageType.PACKAGING: "Упаковка SCORM",
        },
        "kk": {
            StageType.INGESTION: "Құжаттарды өңдеу",
            StageType.ARCHITECT: "Құрылымды жобалау",
            StageType.CONTENT_GENERATION: "Контент жасау",
            StageType.ASSESSMENT: "Контент жасау",
            StageType.PACKAGING: "SCORM қаптау",
        },
    }

    # Ordered stages for rendering progress (deduplicated)
    _VISUAL_STAGES = [
        StageType.INGESTION,
        StageType.ARCHITECT,
        StageType.CONTENT_GENERATION,
        StageType.PACKAGING,
    ]

    def __init__(
        self,
        bot: Bot,
        chat_id: int,
        throttle_seconds: float = 3.0,
        *,
        job_id: int = 0,
        user_id: int = 0,
        existing_message_id: int | None = None,
        lang: str = "en",
    ) -> None:
        self._bot = bot
        self._chat_id = chat_id
        self._throttle = throttle_seconds
        self._job_id = job_id
        self._user_id = user_id
        self._lang = lang if lang in self._STAGE_LABELS else "en"
        self._status_message_id: int | None = existing_message_id
        self._last_edit_time: float = 0.0
        self._last_text: str = ""
        self._lock = asyncio.Lock()

        # Progress tracking state
        self._stages_done: list[
            tuple[StageType, str, float]
        ] = []  # (stage, label, elapsed)
        self._current_stage: StageType | None = None
        self._current_label: str = ""
        self._current_detail: str = ""
        self._error_stage: StageType | None = None
        self._error_msg: str = ""

    def _render(self) -> str:
        """Build the consolidated multi-line progress text."""
        titles = {
            "en": "📦 <b>Course generation</b>\n",
            "ru": "📦 <b>Генерация курса</b>\n",
            "kk": "📦 <b>Курс жасау</b>\n",
        }
        labels = self._STAGE_LABELS.get(self._lang, self._STAGE_LABELS["en"])
        lines = [titles.get(self._lang, titles["en"])]

        done_stages = {s for s, _, _ in self._stages_done}

        for stage in self._VISUAL_STAGES:
            label = labels[stage]

            if stage in done_stages:
                # Find elapsed time
                elapsed = next(e for s, _, e in self._stages_done if s == stage)
                lines.append(f"✅ {label} ({_format_elapsed(elapsed)})")
            elif stage == self._error_stage:
                lines.append(f"❌ {label}: {self._error_msg}")
            elif stage == self._current_stage:
                detail_line = (
                    f"\n   ↳ {self._current_detail}" if self._current_detail else ""
                )
                lines.append(f"⏳ {label}...{detail_line}")
            else:
                lines.append(f"⬜ {label}")

        return "\n".join(lines)

    async def _send_or_edit(self, text: str, force: bool = False) -> None:
        """Send a new message or edit the existing status message (lock-protected)."""
        async with self._lock:
            now = time.monotonic()
            if not force and (now - self._last_edit_time) < self._throttle:
                return  # throttled
            if text == self._last_text:
                return  # no change

            try:
                if self._status_message_id:
                    await self._bot.edit_message_text(
                        text=text,
                        chat_id=self._chat_id,
                        message_id=self._status_message_id,
                        parse_mode="HTML",
                    )
                else:
                    msg = await self._bot.send_message(
                        chat_id=self._chat_id,
                        text=text,
                        parse_mode="HTML",
                    )
                    self._status_message_id = msg.message_id
                self._last_edit_time = now
                self._last_text = text
            except Exception:
                logger.debug("Failed to send/edit status message", exc_info=True)

    async def finalize(
        self, text: str, reply_markup: types.InlineKeyboardMarkup | None = None
    ) -> None:
        """Do a final edit of the progress message with optional keyboard."""
        async with self._lock:
            try:
                if self._status_message_id:
                    await self._bot.edit_message_text(
                        text=text,
                        chat_id=self._chat_id,
                        message_id=self._status_message_id,
                        parse_mode="HTML",
                        reply_markup=reply_markup,
                    )
                else:
                    await self._bot.send_message(
                        chat_id=self._chat_id,
                        text=text,
                        parse_mode="HTML",
                        reply_markup=reply_markup,
                    )
                self._last_text = text
            except Exception:
                logger.debug("Failed to finalize status message", exc_info=True)

    def __call__(self, event: ProgressEvent) -> None:
        """Handle a progress event synchronously (wraps async send)."""
        labels = self._STAGE_LABELS.get(self._lang, self._STAGE_LABELS["en"])
        label = labels.get(event.stage, event.stage.value)

        # Mirror event to JobTracker for admin dashboard
        if self._job_id:
            JobTracker.get().update(self._job_id, self._user_id, event)

        if event.status == "started":
            self._current_stage = event.stage
            self._current_label = label
            self._current_detail = event.message
            text = self._render()
            asyncio.create_task(self._send_or_edit(text, force=True))

        elif event.status == "progress":
            self._current_detail = event.message
            text = self._render()
            asyncio.create_task(self._send_or_edit(text))

        elif event.status == "completed":
            elapsed = event.elapsed or 0.0
            # Move current to done (use visual stage key for dedup)
            visual_key = event.stage
            if event.stage == StageType.ASSESSMENT:
                visual_key = StageType.CONTENT_GENERATION
            # Only add if not already done
            if visual_key not in {s for s, _, _ in self._stages_done}:
                self._stages_done.append((visual_key, label, elapsed))
            else:
                # Update elapsed (content + assessment share a stage)
                self._stages_done = [
                    (s, l, e + elapsed) if s == visual_key else (s, l, e)
                    for s, l, e in self._stages_done
                ]
            self._current_stage = None
            self._current_label = ""
            self._current_detail = ""
            text = self._render()
            asyncio.create_task(self._send_or_edit(text, force=True))

        elif event.status == "error":
            self._error_stage = event.stage
            self._error_msg = event.message[:100]
            self._current_stage = None
            text = self._render()
            asyncio.create_task(self._send_or_edit(text, force=True))


# ── Syllabus display helpers ─────────────────────────────────────────


def _pluralize_lessons(n: int) -> str:
    """English pluralization for lesson counts."""
    return "lesson" if n == 1 else "lessons"


def _build_syllabus_compact(structure: "CourseStructure", lang: str = "en") -> str:
    """Build compact syllabus view: module titles + lesson counts."""
    from scorm_agents.architect.schema import CourseStructure as _CS  # noqa: F811

    titles = {
        "en": "Course structure",
        "ru": "Структура курса",
        "kk": "Курс құрылымы",
    }
    module_labels = {"en": "Module", "ru": "Модуль", "kk": "Модуль"}
    total_labels = {"en": "Total", "ru": "Всего", "kk": "Барлығы"}
    lines = [f"📋 <b>{titles.get(lang, titles['en'])}: {structure.title}</b>\n"]
    if structure.description:
        lines.append(f"<i>{structure.description}</i>\n")
    for i, mod in enumerate(structure.modules, 1):
        lesson_count = len(mod.lessons)
        if lang == "ru":
            word = "урок" if lesson_count == 1 else "уроков"
        elif lang == "kk":
            word = "сабақ"
        else:
            word = _pluralize_lessons(lesson_count)
        lines.append(f"📕 <b>{module_labels.get(lang, 'Module')} {i}:</b> {mod.title} ({lesson_count} {word})")
    total = sum(len(m.lessons) for m in structure.modules)
    if lang == "ru":
        total_word = "урок" if total == 1 else "уроков"
    elif lang == "kk":
        total_word = "сабақ"
    else:
        total_word = _pluralize_lessons(total)
    lines.append(f"\n📊 {total_labels.get(lang, 'Total')}: {total} {total_word}")
    return "\n".join(lines)


def _build_module_detail(mod: "Module", index: int, lang: str = "en") -> str:
    """Build detailed view for one module with lessons and objectives."""
    module_label = {"en": "Module", "ru": "Модуль", "kk": "Модуль"}.get(lang, "Module")
    lines = [f"📕 <b>{module_label} {index}: {mod.title}</b>\n"]
    for j, lesson in enumerate(mod.lessons, 1):
        lines.append(f"  📝 {j}. {lesson.title}")
        for obj in lesson.objectives:
            lines.append(f"      • {obj.text}")
    return "\n".join(lines)


async def run_pipeline_job(
    db: "aiosqlite.Connection",
    bot: Bot,
    job_id: int,
    bot_settings: "BotSettings",
) -> None:
    """Execute the full SCORM pipeline for a single job.

    1. Load job from DB
    2. Run ingest → architect (auto) → pipeline → package
    3. Send ZIP to user via Telegram
    4. Update job status in DB
    5. Clean up temp files
    """
    from scorm_agents.config import get_settings
    from scorm_agents.ingestion import ingest_documents
    from scorm_agents.ingestion.converter import build_doc_id, discover_documents

    job = await get_job(db, job_id)
    if not job:
        logger.error("Job %d not found in DB", job_id)
        return

    user = await get_user(db, job.user_id)
    chat_id = job.user_id  # Telegram user_id == chat_id for private chats

    # Mark job as processing
    now_iso = _now_iso()
    await update_job_status(db, job_id, "processing", started_at=now_iso)
    syllabus_config = await get_syllabus_config(db, job.user_id)
    language = syllabus_config.language if syllabus_config else "en"

    reporter = TelegramReporter(
        bot, chat_id, job_id=job_id, user_id=job.user_id,
        existing_message_id=job.setup_message_id, lang=language,
    )

    # Get job queue reference for cancel checks
    from scorm_agents.bot.queue import JobQueue

    job_queue: JobQueue | None = bot.__dict__.get("_dp_job_queue")

    # Pipeline settings (from .env — not BotSettings)
    settings = get_settings()

    # Langfuse tracing (if configured)
    from scorm_agents.tracing import get_langfuse_handler

    handler = get_langfuse_handler(settings)
    callbacks = [handler] if handler else None

    docs_path = Path(job.docs_dir)
    output_dir = Path(f"./data/output/{job.user_id}/{job_id}")
    output_dir.mkdir(parents=True, exist_ok=True)

    def _check_cancel() -> None:
        """Raise JobCancelledError if admin requested cancellation."""
        if job_queue and job_id in job_queue._cancel_requested:
            job_queue._cancel_requested.discard(job_id)
            raise JobCancelledError(f"Job {job_id} cancelled by admin")

    try:
        # --- Stage 1: Ingestion ---
        _check_cancel()
        # Send immediate progress so user sees activity before potentially slow ingestion
        reporter(
            ProgressEvent(
                stage=StageType.INGESTION,
                status="started",
                message="⏳ Preparing documents...",
            )
        )
        result = await ingest_documents(
            docs_path,
            settings,
            on_progress=reporter,
            callbacks=callbacks,
            doc_id_strategy="content_hash",
        )
        doc_ids = [
            build_doc_id(file_path, strategy="content_hash")
            for file_path in discover_documents(docs_path)
        ]

        # --- Stage 2: Architect (with guidance/approval support) ---
        _check_cancel()
        from scorm_agents.architect.agent import run_architect
        from scorm_agents.architect.schema import CourseStructure
        from scorm_agents.progress import ProgressEvent as PE
        from scorm_agents.progress import StageType as ST

        def _architect_msg_adapter(msg: str) -> None:
            reporter(PE(stage=ST.ARCHITECT, status="progress", message=msg))

        # Check if we have a pre-approved structure from guidance workflow
        job = await get_job(db, job_id)  # Re-fetch to get latest data

        if job.proposed_structure and job.structure_approved:
            # Use pre-approved structure from guidance workflow
            structure = CourseStructure.from_json(job.proposed_structure)
            reporter(
                PE(
                    stage=ST.ARCHITECT,
                    status="completed",
                    message="Using approved structure",
                    elapsed=0.0,
                )
            )
        else:
            # Call Architect with optional guidance
            max_retries = 3
            structure = None

            for attempt in range(1, max_retries + 1):
                try:
                    structure = await run_architect(
                        settings,
                        on_message=_architect_msg_adapter,
                        doc_ids=doc_ids,
                        callbacks=callbacks,
                        course_hours=syllabus_config.course_hours
                        if syllabus_config
                        else None,
                        num_sections=syllabus_config.num_sections
                        if syllabus_config
                        else None,
                        language=language,
                        guidance=job.user_guidance
                        if job.user_guidance
                        else None,  # NEW parameter
                    )
                    break  # success
                except ValueError as e:
                    if attempt < max_retries:
                        logger.warning(
                            "Architect attempt %d/%d failed: %s — retrying",
                            attempt,
                            max_retries,
                            e,
                        )
                        reporter(
                            PE(
                                stage=ST.ARCHITECT,
                                status="progress",
                                message=f"⚠️ Attempt {attempt}/{max_retries} - retrying...",
                            )
                        )
                    else:
                        raise  # final attempt, let it propagate

            # Store for potential approval (if guidance workflow not used)
            if not job.structure_approved:
                await update_job_proposed_structure(
                    db,
                    job_id,
                    proposed_structure=structure.to_json(),
                    structure_approved=True,  # Auto-approve if no UI workflow
                )

        # Auto-detect title from structure
        if not job.title and structure.title:
            await update_job_status(db, job_id, "processing", title=structure.title)

        # Save language before cleaning up config (config object stays in memory
        # but logically belongs to the architect phase, so extract now)
        # Clean up syllabus config after successful architect run
        if syllabus_config:
            await delete_syllabus_config(db, job.user_id)

        # Save structure
        structure_path = output_dir / "course_structure.json"
        structure_path.write_text(structure.to_json(), encoding="utf-8")

        # --- Syllabus display (non-blocking — pipeline continues) ---
        try:
            syllabus_text = _build_syllabus_compact(structure, language)
            detail_rows = []
            module_button_label = {"en": "Module", "ru": "Модуль", "kk": "Модуль"}.get(language, "Module")
            for i, mod in enumerate(structure.modules):
                truncated_title = mod.title[:30]
                detail_rows.append(
                    [
                        types.InlineKeyboardButton(
                            text=f"📕 {module_button_label} {i + 1}: {truncated_title}",
                            callback_data=f"syllabus_mod_{job_id}_{i}",
                        )
                    ]
                )
            syllabus_kb = types.InlineKeyboardMarkup(inline_keyboard=detail_rows)
            syllabus_msg = await bot.send_message(
                chat_id=chat_id,
                text=syllabus_text,
                parse_mode="HTML",
                reply_markup=syllabus_kb,
            )
            _syllabus_message_id = syllabus_msg.message_id
        except Exception:
            _syllabus_message_id = None
            logger.debug("Failed to send syllabus display", exc_info=True)

        # --- Initialize Question Bank ---
        from scorm_agents.question_bank.db import init_db as init_qbank_db

        qbank_db = await init_qbank_db(settings=settings)
        # Attach to settings so module_graph nodes can access it
        # Bypass Pydantic __setattr__ — this is runtime state, not a config field
        object.__setattr__(settings, "question_bank_db", qbank_db)

        # --- Stage 3: Content Generation + Assessment ---
        _check_cancel()
        from scorm_agents.pipeline import process_course_with_modules

        pipeline_result = await process_course_with_modules(
            settings,
            structure,
            doc_ids=doc_ids,
            on_progress=reporter,
            callbacks=callbacks,
            language=language,
        )
        course_content = pipeline_result["course_content"]
        course_assessment = pipeline_result["course_assessment"]

        # Save content and assessment
        (output_dir / "course_content.json").write_text(
            course_content.to_json(), encoding="utf-8"
        )
        (output_dir / "course_assessment.json").write_text(
            course_assessment.to_json(), encoding="utf-8"
        )

        # --- Stage 4: SCORM Packaging ---
        _check_cancel()
        from scorm_agents.scorm.packager import package_course
        from scorm_agents.scorm.renderer import create_renderer

        renderer = create_renderer()
        zip_path = await package_course(
            output_dir=output_dir,
            course_structure=structure,
            course_content=course_content,
            course_assessment=course_assessment,
            mastery_score=70,
            html_renderer=renderer,
            on_progress=reporter,
            db=qbank_db,
            language=language,
            course_id=pipeline_result.get("course_id"),
        )

        # --- Deliver ZIP ---
        from aiogram.types import FSInputFile

        # Delete syllabus detail message (cleanup)
        try:
            if _syllabus_message_id:
                await bot.delete_message(chat_id=chat_id, message_id=_syllabus_message_id)
        except Exception:
            logger.debug("Failed to delete syllabus message", exc_info=True)

        # Check ZIP size (Telegram limit: 50 MB)
        zip_size = zip_path.stat().st_size
        if zip_size > 50 * 1024 * 1024:
            size_mb = zip_size / (1024 * 1024)
            await reporter.finalize(
                f"⚠️ The course is too large for Telegram ({size_mb:.0f} MB).\n"
                "Contact us to receive the file.",
                reply_markup=main_menu_keyboard(),
            )
        else:
            zip_file = FSInputFile(str(zip_path), filename=zip_path.name)
            try:
                await bot.send_document(
                    chat_id=chat_id,
                    document=zip_file,
                    caption=f"🎉 <b>Course ready!</b>\n\n📚 {structure.title}",
                    parse_mode="HTML",
                )
            except Exception:
                logger.exception("Failed to deliver ZIP for job %d", job_id)
                await reporter.finalize(
                    "⚠️ The course is ready, but I could not send it. Download it from \"My courses\".",
                    reply_markup=main_menu_keyboard(),
                )

        # --- Create course record & increment free tier ---
        course = await create_course(db, job.user_id, structure.title)
        await update_course_status(db, course.id, "completed", zip_path=str(zip_path))
        await increment_free_runs_used(db, job.user_id)

        # Update job as completed
        await update_job_status(
            db,
            job_id,
            "completed",
            zip_path=str(zip_path),
            completed_at=_now_iso(),
        )

        # --- Finalize progress message with clean summary ---
        await reporter.finalize(
            f"✅ <b>Done</b> - {structure.title}\n\nWhat next?",
            reply_markup=main_menu_keyboard(),
        )

        logger.info("Job %d completed: %s", job_id, zip_path)

    except Exception as e:
        logger.exception("Job %d failed", job_id)
        await update_job_status(
            db,
            job_id,
            "failed",
            error_message=str(e)[:500],
            completed_at=_now_iso(),
        )
        await reporter.finalize(
            f"❌ <b>Course generation failed</b>\n\n{str(e)[:200]}",
            reply_markup=main_menu_keyboard(),
        )

    finally:
        # Close Question Bank connection
        if "qbank_db" in dir():
            try:
                await qbank_db.close()
            except Exception:
                pass

        # Remove from live tracker
        JobTracker.get().remove(job_id)

        # Only clean up docs on success/cancel — preserve for restart on failure
        final_job = await get_job(db, job_id)
        if final_job and final_job.status in ("completed", "cancelled"):
            try:
                if docs_path.exists():
                    shutil.rmtree(docs_path)
                    logger.info("Cleaned up upload dir: %s", docs_path)
            except Exception:
                logger.warning("Failed to clean up %s", docs_path, exc_info=True)

        # Flush Langfuse
        if handler:
            flush_fn = getattr(handler, "flush", None) or getattr(
                getattr(handler, "_langfuse_client", None), "flush", None
            )
            if flush_fn:
                flush_fn()


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()
