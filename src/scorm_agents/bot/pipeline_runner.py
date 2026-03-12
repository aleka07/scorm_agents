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

from aiogram import Bot

from scorm_agents.bot.db import get_job, get_user, update_job_status
from scorm_agents.progress import (
    TOTAL_VISUAL_STAGES,
    ProgressCallback,
    ProgressEvent,
    StageType,
    _STAGE_LABELS,
    _format_elapsed,
)

if TYPE_CHECKING:
    import aiosqlite
    from scorm_agents.bot.config import BotSettings

logger = logging.getLogger(__name__)


class TelegramReporter:
    """Sends pipeline progress events to a Telegram chat.

    Implements the ProgressCallback protocol. Throttles message edits
    to avoid hitting Telegram rate limits (max 1 edit per interval).
    """

    def __init__(
        self,
        bot: Bot,
        chat_id: int,
        throttle_seconds: float = 3.0,
    ) -> None:
        self._bot = bot
        self._chat_id = chat_id
        self._throttle = throttle_seconds
        self._status_message_id: int | None = None
        self._last_edit_time: float = 0.0
        self._last_text: str = ""

    async def _send_or_edit(self, text: str, force: bool = False) -> None:
        """Send a new message or edit the existing status message."""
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

    def __call__(self, event: ProgressEvent) -> None:
        """Handle a progress event synchronously (wraps async send)."""
        stage_num, stage_label = _STAGE_LABELS.get(
            event.stage, (0, event.stage.value)
        )

        if event.status == "started":
            text = f"⏳ Этап {stage_num}/{TOTAL_VISUAL_STAGES}: <b>{stage_label}</b>\n  {event.message}"
            asyncio.create_task(self._send_or_edit(text, force=True))
        elif event.status == "progress":
            text = f"⏳ Этап {stage_num}/{TOTAL_VISUAL_STAGES}: <b>{stage_label}</b>\n  {event.message}"
            asyncio.create_task(self._send_or_edit(text))
        elif event.status == "completed":
            elapsed = f" ({_format_elapsed(event.elapsed)})" if event.elapsed else ""
            text = f"✅ Этап {stage_num}/{TOTAL_VISUAL_STAGES} завершён{elapsed}"
            asyncio.create_task(self._send_or_edit(text, force=True))
        elif event.status == "error":
            elapsed = f" ({_format_elapsed(event.elapsed)})" if event.elapsed else ""
            text = f"❌ Этап {stage_num}/{TOTAL_VISUAL_STAGES} ошибка: {event.message}{elapsed}"
            asyncio.create_task(self._send_or_edit(text, force=True))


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
    from scorm_agents.ingestion.converter import discover_documents

    job = await get_job(db, job_id)
    if not job:
        logger.error("Job %d not found in DB", job_id)
        return

    user = await get_user(db, job.user_id)
    chat_id = job.user_id  # Telegram user_id == chat_id for private chats

    # Mark job as processing
    now_iso = _now_iso()
    await update_job_status(db, job_id, "processing", started_at=now_iso)

    reporter = TelegramReporter(bot, chat_id)

    # Send initial message
    await bot.send_message(
        chat_id=chat_id,
        text="🚀 <b>Генерация курса начата!</b>\n\nЭто может занять несколько минут...",
        parse_mode="HTML",
    )

    # Pipeline settings (from .env — not BotSettings)
    settings = get_settings()

    # Langfuse tracing (if configured)
    from scorm_agents.tracing import get_langfuse_handler

    handler = get_langfuse_handler(settings)
    callbacks = [handler] if handler else None

    docs_path = Path(job.docs_dir)
    output_dir = Path(f"./data/output/{job.user_id}/{job_id}")
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # --- Stage 1: Ingestion ---
        result = await ingest_documents(
            docs_path, settings, on_progress=reporter, callbacks=callbacks
        )
        doc_ids = [f.stem for f in discover_documents(docs_path)]

        # --- Stage 2: Architect (auto-approve, no interaction, with retry) ---
        from scorm_agents.architect.agent import run_architect
        from scorm_agents.progress import ProgressEvent as PE
        from scorm_agents.progress import StageType as ST

        def _architect_msg_adapter(msg: str) -> None:
            reporter(PE(stage=ST.ARCHITECT, status="progress", message=msg))

        max_retries = 3
        structure = None
        for attempt in range(1, max_retries + 1):
            try:
                structure = await run_architect(
                    settings,
                    on_message=_architect_msg_adapter,
                    doc_ids=doc_ids,
                    callbacks=callbacks,
                )
                break  # success
            except ValueError as e:
                if attempt < max_retries:
                    logger.warning(
                        "Architect attempt %d/%d failed: %s — retrying",
                        attempt, max_retries, e,
                    )
                    reporter(PE(
                        stage=ST.ARCHITECT,
                        status="progress",
                        message=f"⚠️ Попытка {attempt}/{max_retries} — повтор...",
                    ))
                else:
                    raise  # final attempt, let it propagate

        # Auto-detect title from structure
        if not job.title and structure.title:
            await update_job_status(db, job_id, "processing", title=structure.title)

        # Save structure
        structure_path = output_dir / "course_structure.json"
        structure_path.write_text(structure.to_json(), encoding="utf-8")

        # --- Stage 3: Content Generation + Assessment ---
        from scorm_agents.pipeline import run_pipeline

        course_content, course_assessment = await run_pipeline(
            settings,
            structure,
            doc_ids=doc_ids,
            on_progress=reporter,
            callbacks=callbacks,
        )

        # Save content and assessment
        (output_dir / "course_content.json").write_text(
            course_content.to_json(), encoding="utf-8"
        )
        (output_dir / "course_assessment.json").write_text(
            course_assessment.to_json(), encoding="utf-8"
        )

        # --- Stage 4: SCORM Packaging ---
        from scorm_agents.scorm.packager import package_course
        from scorm_agents.scorm.renderer import create_renderer

        renderer = create_renderer()
        zip_path = package_course(
            output_dir=output_dir,
            course_structure=structure,
            course_content=course_content,
            course_assessment=course_assessment,
            mastery_score=70,
            html_renderer=renderer,
            on_progress=reporter,
        )

        # --- Deliver ZIP ---
        from aiogram.types import FSInputFile

        zip_file = FSInputFile(str(zip_path), filename=zip_path.name)
        await bot.send_document(
            chat_id=chat_id,
            document=zip_file,
            caption=f"🎉 <b>Курс готов!</b>\n\n📚 {structure.title}",
            parse_mode="HTML",
        )

        # Update job as completed
        await update_job_status(
            db,
            job_id,
            "completed",
            zip_path=str(zip_path),
            completed_at=_now_iso(),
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
        await bot.send_message(
            chat_id=chat_id,
            text=f"❌ <b>Ошибка генерации курса</b>\n\n{str(e)[:200]}",
            parse_mode="HTML",
        )

    finally:
        # Clean up uploaded files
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
