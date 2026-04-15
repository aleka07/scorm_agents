---
phase: 3
plan: 3
wave: 2
---

# Plan 3.3: Live E2E Test — Document Upload → SCORM Delivery

## Objective
Perform a full end-to-end live test of the document upload → queue → pipeline → ZIP delivery flow using the real Telegram bot and a real PDF document. This validates the entire Phase 3 integration works in production conditions.

## Context
- @digitalegiz_lms_bot — Live Telegram bot
- data/test_docs/lets-go.pdf — Test PDF (used in previous E2E tests)
- src/scorm_agents/bot/ — All bot modules
- docker-compose.yml — Bot runs inside Docker

## Tasks

<task type="checkpoint:human-verify">
  <name>Live E2E: Upload PDF and receive SCORM ZIP</name>
  <files>
    N/A — live test using Telegram app
  </files>
  <action>
    1. Ensure bot is running:
       ```bash
       pkill -f "scorm_agents.bot.main" 2>/dev/null; sleep 1
       cd /home/gx10-5/projects/scorm_agents && uv run python -m scorm_agents.bot.main
       ```

    2. Open Telegram → @digitalegiz_lms_bot

    3. Test flow:
       a. Tap "📚 Создать курс" from the main menu
       b. Upload `lets-go.pdf` as a document (not photo)
       c. Tap "✅ Готово — создать курс"
       d. Observe progress messages in chat:
          - Queue position confirmation
          - Stage 1/4: Document Ingestion progress
          - Stage 2/4: Course Structure Design progress
          - Stage 3/4: Content & Assessment progress
          - Stage 4/4: SCORM Packaging progress
       e. Receive the SCORM ZIP file in chat
       f. Download the ZIP and verify it contains:
          - imsmanifest.xml
          - Multiple lesson HTML files
          - scorm_api.js
          - style.css

    4. Verify error handling:
       a. Try uploading a .txt file → should be rejected
       b. Try uploading while a job is already processing → should show queue position

    5. Check database state:
       ```bash
       cd /home/gx10-5/projects/scorm_agents && uv run python -c "
       import asyncio
       from scorm_agents.bot.db import init_db
       async def check():
           db = await init_db('./data/bot.db')
           cursor = await db.execute('SELECT * FROM jobs ORDER BY id DESC LIMIT 5')
           rows = await cursor.fetchall()
           for r in rows:
               print(dict(r))
           await db.close()
       asyncio.run(check())
       "
       ```
  </action>
  <verify>
    Visual verification in Telegram:
    - Progress messages appear during generation
    - ZIP file received in chat
    - ZIP contains valid SCORM package
  </verify>
  <done>
    - User uploaded PDF via Telegram bot
    - Progress updates appeared in chat for all 4 stages
    - SCORM ZIP delivered to user in Telegram
    - ZIP contains imsmanifest.xml + lesson HTML files
    - Job record in SQLite shows status='completed' with zip_path
    - Invalid file type was rejected
  </done>
</task>

## Success Criteria
- [ ] Full flow works: upload PDF → queue → pipeline → ZIP in chat
- [ ] Progress updates visible in Telegram during generation
- [ ] SCORM ZIP is valid (has imsmanifest.xml, lesson HTMLs)
- [ ] Job record in DB shows completed status
- [ ] Error handling works (bad file types rejected)
