# Graph Report - src + tests  (2026-04-15)

## Corpus Check
- 148 files · ~107,309 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 558 nodes · 743 edges · 50 communities detected
- Extraction: 63% EXTRACTED · 37% INFERRED · 0% AMBIGUOUS · INFERRED: 278 edges (avg confidence: 0.78)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Telegram Bot & Pipeline Core|Telegram Bot & Pipeline Core]]
- [[_COMMUNITY_Document Ingestion & RAG|Document Ingestion & RAG]]
- [[_COMMUNITY_SCORM Packaging & Question Bank|SCORM Packaging & Question Bank]]
- [[_COMMUNITY_LLM Clients & Architect Agent|LLM Clients & Architect Agent]]
- [[_COMMUNITY_Configuration & Evaluation|Configuration & Evaluation]]
- [[_COMMUNITY_CLI & Infrastructure|CLI & Infrastructure]]
- [[_COMMUNITY_Course Writer|Course Writer]]
- [[_COMMUNITY_Assessment Generator|Assessment Generator]]
- [[_COMMUNITY_Test Fixtures & Bot Tests|Test Fixtures & Bot Tests]]
- [[_COMMUNITY_SCORM Renderer|SCORM Renderer]]
- [[_COMMUNITY_Pipeline Module Graph|Pipeline Module Graph]]
- [[_COMMUNITY_Integration Tests|Integration Tests]]
- [[_COMMUNITY_Question Bank E2E|Question Bank E2E]]
- [[_COMMUNITY_Pipeline Integration|Pipeline Integration]]
- [[_COMMUNITY_Evaluation Metrics|Evaluation Metrics]]
- [[_COMMUNITY_Structure Modification|Structure Modification]]
- [[_COMMUNITY_SCORM Manifest|SCORM Manifest]]
- [[_COMMUNITY_Production Scheduling (PDF)|Production Scheduling (PDF)]]
- [[_COMMUNITY_Document Filtering|Document Filtering]]
- [[_COMMUNITY_Structure Guidance|Structure Guidance]]
- [[_COMMUNITY_Packaging & Selection Tests|Packaging & Selection Tests]]
- [[_COMMUNITY_Reranker & Retrieval Tests|Reranker & Retrieval Tests]]
- [[_COMMUNITY_Summarization Tests|Summarization Tests]]
- [[_COMMUNITY_Assessment JSON Tests|Assessment JSON Tests]]
- [[_COMMUNITY_Async & Hotfix Tests|Async & Hotfix Tests]]
- [[_COMMUNITY_Localization & Templates|Localization & Templates]]
- [[_COMMUNITY_SCO Integration Tests|SCO Integration Tests]]
- [[_COMMUNITY_Question Bank DB Tests|Question Bank DB Tests]]
- [[_COMMUNITY_Question Bank Schema|Question Bank Schema]]
- [[_COMMUNITY_Question Storage Tests|Question Storage Tests]]
- [[_COMMUNITY_Question Data Models|Question Data Models]]
- [[_COMMUNITY_Translation Tests|Translation Tests]]
- [[_COMMUNITY_Selection Algorithms|Selection Algorithms]]
- [[_COMMUNITY_RAG Context Isolation Tests|RAG Context Isolation Tests]]
- [[_COMMUNITY_Edge Case Tests|Edge Case Tests]]
- [[_COMMUNITY_Goals & Packaging Tests|Goals & Packaging Tests]]
- [[_COMMUNITY_Retrieval Phase Tests|Retrieval Phase Tests]]
- [[_COMMUNITY_Deduplication Tests|Deduplication Tests]]
- [[_COMMUNITY_Quality Score Tests|Quality Score Tests]]
- [[_COMMUNITY_SCORM API Wrapper|SCORM API Wrapper]]
- [[_COMMUNITY_Health Check Service|Health Check Service]]
- [[_COMMUNITY_Docling Task Submit|Docling Task Submit]]
- [[_COMMUNITY_Docling Poll|Docling Poll]]
- [[_COMMUNITY_Docling Fetch Result|Docling Fetch Result]]
- [[_COMMUNITY_Chapter Config|Chapter Config]]
- [[_COMMUNITY_Aiogram Dispatcher|Aiogram Dispatcher]]
- [[_COMMUNITY_Final Test Quotas|Final Test Quotas]]
- [[_COMMUNITY_Phase 10 Service Tests|Phase 10 Service Tests]]
- [[_COMMUNITY_Progress Tests|Progress Tests]]
- [[_COMMUNITY_Docling Serve Tests|Docling Serve Tests]]

## God Nodes (most connected - your core abstractions)
1. `ingestion/pipeline.py` - 31 edges
2. `Writer Agent (writer.agent)` - 22 edges
3. `assessment/generator.py` - 19 edges
4. `SCORM Renderer (scorm.renderer)` - 18 edges
5. `ingestion/summarizer.py` - 18 edges
6. `ingestion/__init__.py` - 16 edges
7. `architect/agent.py` - 16 edges
8. `main` - 16 edges
9. `SCORM Packager (scorm.packager)` - 15 edges
10. `Settings/Config (scorm_agents.config)` - 14 edges

## Surprising Connections (you probably didn't know these)
- `Golden Dataset for Retrieval` --evaluates--> `Question Bank Population`  [INFERRED]
  src/scorm_agents/evaluation/data/README.md → tests/e2e/test_question_pipeline.py
- `Phase 9 Dashboard Tests` --tests--> `Question Bank Database Layer`  [INFERRED]
  tests/test_phase9_dashboard.py → src/scorm_agents/question_bank/db.py
- `Phase 8 Navigation Tests` --tests--> `Question Bank Database Layer`  [INFERRED]
  tests/test_phase8_navigation.py → src/scorm_agents/question_bank/db.py
- `Phase 6: Chapter Writer Tests` --tests--> `Small Document Bypass`  [EXTRACTED]
  tests/test_phase6_chapter_writer.py → src/scorm_agents/writer/agent.py
- `modify_structure` --uses--> `BotSettings`  [INFERRED]
  src/scorm_agents/bot/modification.py → src/scorm_agents/bot/config.py

## Hyperedges (group relationships)
- **Pipeline Stages** — cli_scorm_agents, progress_reporting, stage_tracker, console_reporter [EXTRACTED 0.95]
- **SCORM Package Generation** — scorm_packager, scorm_manifest, scorm_renderer, scorm_api_js, writer_schema [INFERRED 0.90]
- **Evaluation Framework** — eval_harness, eval_metrics, eval_baseline, eval_golden, test_metrics_unit, test_harness_mock, test_baseline_report [EXTRACTED 0.90]
- **RAG Content Generation** — writer_agent, rag_retrieval, multi_query_search, reranker_path, cosine_ranked_path, headings_context, quality_gate [INFERRED 0.85]
- **Error Handling System** — errors_exceptions, scorm_agents_error, ingestion_error, llm_error, packaging_error, config_error, retry_async_decorator [EXTRACTED 0.95]
- **SCORM 1.2 Compliance** — scorm_api_js, scorm_12_api, lmsInitialize_js, lmsFinish_js, lmsSetValue_js, lmsGetValue_js, scorm_12_standard [EXTRACTED 0.95]
- **Content Rendering Pipeline** — scorm_renderer, jinja2_renderer, markdown_conversion, assessment_data_prep, answer_key_builder, ui_strings_prep, translations_system [INFERRED 0.85]
- **Configuration System** — config_settings, settings_class, env_configuration, vllm_settings, chromadb_settings, chunking_settings, guardrails_settings, question_bank_settings [INFERRED 0.85]
- **Telegram Bot Architecture** — telegram_bot_system, job_queue_system, database_layer, fsm_state_management, conversational_agent, admin_dashboard, registration_workflow, upload_workflow, language_selection_workflow, course_structure_workflow [INFERRED 0.85]
- **Pipeline Processing Flow** — langgraph_pipeline, pipeline_runner_bridge, job_queue_system, core_run_pipeline, core_process_lesson, core_assemble, core_process_course_with_modules, progress_tracking [INFERRED 0.85]
- **Database Entity Models** — models_User, models_Job, models_Course, models_SyllabusConfig, models_PendingUpload, models_Conversation [EXTRACTED 0.90]
- **Finite State Machine States** — states_RegistrationStates, states_UploadStates, states_LanguageStates, states_SyllabusConfigStates, states_StructureGuidanceStates, states_ConversationStates [EXTRACTED 0.90]
- **UI Keyboard Definitions** — keyboards_main_menu_keyboard, keyboards_language_selection_keyboard, keyboards_structure_review_keyboard, keyboards_structure_modification_keyboard [INFERRED 0.80]
- **Database Operations Layer** — db_init_db, db_get_or_create_user, db_create_job, db_update_job_status, db_get_job, db_cleanup_stale_jobs, db_get_syllabus_config, db_get_language_config [INFERRED 0.85]
- **Core Pipeline Processing Nodes** — core_distribute_lessons, core_process_lesson, core_assemble, core_run_module_subgraph [EXTRACTED 0.90]
- **Bot Handler Callbacks** — handlers_admin_cmd_admin, handlers_admin_cb_admin_queue, handlers_admin_cb_admin_cancel, handlers_structure_cb_approve_structure, handlers_structure_cb_modify_structure, handlers_upload_cb_start_upload, handlers_upload_cb_upload_done, handlers_language_cb_language_selected, handlers_commands_cb_my_courses, handlers_conversation_handle_conversation, handlers_registration_cmd_start [INFERRED 0.80]
- **Bot Configuration System** — config_BotSettings, config_get_bot_settings, models_SyllabusConfig [INFERRED 0.80]
- **Progress Reporting System** — jobtracker_JobTracker, jobtracker_JobTrackerEntry, pipeline_runner_TelegramReporter, progress_tracking [EXTRACTED 0.90]
- **Aiogram Framework Integration** — import_aiogram_Bot, import_aiogram_Dispatcher, utils_safe_callback_answer, telegram_bot_system [EXTRACTED 0.85]
- **LangGraph Framework Integration** — import_langgraph_StateGraph, import_langgraph_Send, core_PipelineState, core_LessonState, langgraph_pipeline [EXTRACTED 0.85]
- **Structure Workflow Flow** — handlers_structure_cb_guidance_yes, handlers_structure_cb_approve_structure, handlers_structure_cb_modify_structure, handlers_structure_on_modification_text, handlers_structure_show_proposed_structure, structure_modification_agent [INFERRED 0.85]
- **Admin Management Workflow** — handlers_admin_AdminFilter, handlers_admin_cmd_admin, handlers_admin_cb_admin_queue, handlers_admin_cb_admin_cancel, handlers_admin_cb_admin_stats, handlers_admin_cb_admin_users, admin_dashboard [EXTRACTED 0.90]
- **User Journey Workflow** — handlers_registration_cmd_start, handlers_global_commands_cmd_start_global, handlers_upload_cb_start_upload, handlers_language_cb_language_selected, handlers_structure_cb_approve_structure, handlers_commands_cb_my_courses, handlers_conversation_handle_conversation [INFERRED 0.80]
- **Pydantic Data Models** — models_User, models_Job, models_Course, models_SyllabusConfig, models_PendingUpload, models_Conversation [EXTRACTED 1.00]
- **Database Migration System** — migrations_MIGRATIONS, migrations_run_migrations, database_layer [EXTRACTED 0.90]
- **Question Bank Package Components** — question_bank_schema, question_bank_db, question_bank_migrations, question_bank_selection, question_bank_storage, question_bank_queries [INFERRED 0.90]
- **Phase-Based Test Suite** — test_phase1_critical_rag_fixes, test_phase5_retrieval_fixes, test_phase7_agentic_retrieval, test_phase8_navigation, test_phase9_dashboard, test_phase10_service, test_phase13_rag_context_isolation, test_phase16_docling_serve [INFERRED 0.85]
- **Bot Testing Suite** — test_bot_db, test_bot_handlers, test_bot_queue, test_bot_doc_id_isolation, test_integration_registration, test_concurrency [INFERRED 0.85]
- **Phase-Based Testing** — test_phase2_retrieval_quality, test_phase3_hierarchical_summarization, test_phase4_architect_writer_integration, test_phase5_per_document_filtering, test_phase6_chapter_writer, test_phase7_fixes, test_phase8_chunk_quality, test_phase8_hotfix, test_phase11_syllabus_config, test_phase12_smart_summarization, test_phase12_5_reranker_bypass [INFERRED 0.90]
- **Shared Test Fixtures** — db_fixture, job_queue_fixture, mock_bot_fixture, fsm_state_fixture, ru_document_fixture, kk_document_fixture, small_doc_settings_fixture, question_bank_db_fixture, sample_lesson_content_fixture, simple_course_structure_fixture, multi_module_course_fixture [INFERRED 0.85]
- **SCORM Test Suite** — tests_scorm_test_manifest, tests_scorm_test_templates, tests_scorm_test_packager_integration, scorm_manifest_generation, scorm_template_rendering, scorm_packaging [EXTRACTED 1.00]
- **Question Bank Test Suite** — tests_question_bank_test_db, tests_question_bank_test_schema, tests_question_bank_test_selection, tests_question_bank_test_deduplication, tests_question_bank_test_storage, tests_question_bank_test_generation, question_bank_db_init, question_metadata, stratified_selection, exact_deduplication, question_batch_storage, three_pass_generation [EXTRACTED 1.00]
- **Production Scheduling Optimization Algorithms** — constraint_programming, genetic_algorithm, deep_q_network, production_scheduling, makespan_minimization [EXTRACTED 1.00]

## Communities

### Community 0 - "Telegram Bot & Pipeline Core"
Cohesion: 0.06
Nodes (81): Admin Dashboard, build_user_context, stream_response, BotSettings, get_bot_settings, Conversational LLM Agent, LessonState, PipelineState (+73 more)

### Community 1 - "Document Ingestion & RAG"
Cohesion: 0.04
Nodes (67): COLLECTION_NAME, Chapter, ConversionResult, DoclingServeClient, DoclingServeError, DoclingServeTimeoutError, DocumentChunk, EducationalProfile (+59 more)

### Community 2 - "SCORM Packaging & Question Bank"
Cohesion: 0.05
Nodes (42): _findAPI (JS), _getAPI (JS), Completion Tracking, Final Test Assembly, Free Navigation (No Prerequisites), generate_manifest function, imsmanifest.xml, Interaction Logging (+34 more)

### Community 3 - "LLM Clients & Architect Agent"
Cohesion: 0.08
Nodes (38): CHAPTER_TEXT_MAX_CHARS, DEFAULT_LANGUAGE, LearningObjective, Lesson, Module, QUERY_INSTRUCT_PREFIX, RerankResult, RerankerClient (+30 more)

### Community 4 - "Configuration & Evaluation"
Cohesion: 0.07
Nodes (36): ADR Compliance, Aggregate Metrics, Batch Evaluation, Category Types, ChromaDB Settings, Chunk Validation, Chunking Settings, Settings/Config (scorm_agents.config) (+28 more)

### Community 5 - "CLI & Infrastructure"
Cohesion: 0.06
Nodes (35): Asyncio Pipeline, CLI (scorm_agents.cli), ConfigError, ConsoleReporter, Context Manager Support, create command (CLI), De-duplicate Stage Labels, Elapsed Time Formatting (+27 more)

### Community 6 - "Course Writer"
Cohesion: 0.06
Nodes (34): Anti-Repetition Rules, Chunk Truncation, Cosine-Ranked Retrieval Path, CourseContent, Deterministic 3-Step Pipeline, Deterministic Query Generation, Fallback Retry (no filter), _generate_queries function (+26 more)

### Community 7 - "Assessment Generator"
Cohesion: 0.1
Nodes (33): ASSESSMENT_JSON_SCHEMA, ASSESSMENT_RESPONSE_FORMAT, CourseAssessment, CourseStructure, LessonAssessment, MAX_ASSESSMENT_RETRIES, MAX_GENERATION_RETRIES, MCQOption (+25 more)

### Community 8 - "Test Fixtures & Bot Tests"
Cohesion: 0.08
Nodes (29): Admin Filter, aiogram Testing Mocks, Bot Database Module, Bot Queue Module, Complete Preservation Mode, Shared Test Fixtures, Database Fixture, Free Runs Counter (+21 more)

### Community 9 - "SCORM Renderer"
Cohesion: 0.12
Nodes (17): Answer Key Builder, Matching Answer Key, MCQ Answer Key, True/False Answer Key, Assessment Data Preparation, Bilingual Support (ru/kk), create_renderer function, HTML Lesson Template (+9 more)

### Community 10 - "Pipeline Module Graph"
Cohesion: 0.29
Nodes (15): LessonInfo, LessonState, ModuleState, PipelineState, QuestionBankState, build_module_graph, distribute_module_lessons, generate_lesson_questions_3pass (+7 more)

### Community 11 - "Integration Tests"
Cohesion: 0.2
Nodes (10): Health Check CLI Command, Langfuse Tracing Integration, Mastery Score Validation, Progress Event System, Question Bank Integration, SCORM ZIP Validation, End-to-End Pipeline Tests, Langfuse Tracing Tests (+2 more)

### Community 12 - "Question Bank E2E"
Cohesion: 0.29
Nodes (8): E2E Question Bank Validation, Generation Pass Metadata, Golden Dataset for Retrieval, Question Bank Population, Question Bank E2E Tests, E2E Question Pipeline Tests, Question Bank Generation Tests, 3-Pass Question Generation

### Community 13 - "Pipeline Integration"
Cohesion: 0.29
Nodes (7): Lesson Fan-In Pattern, ModuleState TypedDict, Module Sub-Graph (LangGraph), Pipeline Deadlock Prevention, Question Bank Before Test Generation, Pipeline Module Graph Tests, Pipeline Integration Tests

### Community 14 - "Evaluation Metrics"
Cohesion: 0.53
Nodes (6): IR Metrics (evaluation.metrics), mrr function, ndcg_at_k function, precision_at_k function, recall_at_k function, Unit Tests for Metrics

### Community 15 - "Structure Modification"
Cohesion: 0.33
Nodes (6): cb_modify_structure, on_modification_text, show_proposed_structure, structure_modification_keyboard, structure_review_keyboard, modify_structure

### Community 16 - "SCORM Manifest"
Cohesion: 0.33
Nodes (6): Manifest Structure Hierarchy, Mastery Score Configuration, Free Navigation (No Prerequisites), SCORM Manifest Generation, Separate SCO Items for Lessons and Tests, SCORM Manifest Tests

### Community 17 - "Production Scheduling (PDF)"
Cohesion: 0.33
Nodes (6): Constraint Programming (CP-SAT), Deep Q-Network (DQN), Genetic Algorithm (GA), Makespan Minimization, Practical Report - Production Optimization, Production Scheduling Optimization

### Community 18 - "Document Filtering"
Cohesion: 0.4
Nodes (5): Content Hash doc_id Strategy, Incremental Document Ingest, Per-Document Metadata Filtering, Doc ID Isolation Tests, Phase 5: Per-Document Filtering Tests

### Community 19 - "Structure Guidance"
Cohesion: 0.4
Nodes (5): Structure Guidance Integration, Structure Modification, Structure Review and Approval, Bot Structure Handler Tests, User Guidance Flow

### Community 20 - "Packaging & Selection Tests"
Cohesion: 0.4
Nodes (5): SCORM Package Creation, Stratified Question Selection, Test File Generation in ZIP, Question Bank Selection Tests, SCORM Packager Integration Tests

### Community 21 - "Reranker & Retrieval Tests"
Cohesion: 0.5
Nodes (4): Reranker Bypass Configuration, Cosine Similarity Threshold, Phase 12.5: Reranker Bypass Tests, Phase 2: Retrieval Quality Tests

### Community 22 - "Summarization Tests"
Cohesion: 0.67
Nodes (4): Docling TOC Extraction, Educational Profile (Hybrid B+C), Phase 12: Smart Summarization Tests, Phase 3: Hierarchical Summarization Tests

### Community 23 - "Assessment JSON Tests"
Cohesion: 0.5
Nodes (4): JSON Response Sanitization, Sample Lesson Content Fixture, Assessment JSON Parsing Tests, Assessment Schema Defensive Tests

### Community 24 - "Async & Hotfix Tests"
Cohesion: 0.5
Nodes (4): asyncio.to_thread Pattern, Safe Callback Answer Handler, Phase 7: Async Fixes Tests, Phase 8 Hotfix Tests

### Community 25 - "Localization & Templates"
Cohesion: 0.5
Nodes (4): Russian/Kazakh Localization, MCQ/True-False/Matching Question Rendering, SCORM Template Rendering, SCORM Template Tests

### Community 26 - "SCO Integration Tests"
Cohesion: 0.5
Nodes (4): Lesson SCO Navigation Removal, Separate SCO Structure, SCORM API Score Tracking, SCO Integration E2E Tests

### Community 27 - "Question Bank DB Tests"
Cohesion: 0.5
Nodes (4): Question Bank DB Initialization, Schema Version Tracking, Question Bank Database Tests, WAL Mode for Concurrency

### Community 28 - "Question Bank Schema"
Cohesion: 0.5
Nodes (4): Difficulty Enum (Easy/Medium/Hard), Question Metadata Fields, Question Type Enum (MCQ/TF/Matching), Question Bank Schema Tests

### Community 29 - "Question Storage Tests"
Cohesion: 0.5
Nodes (4): Matching Pairs Storage, MCQ Options Storage, Batch Question Storage, Question Bank Storage Tests

### Community 30 - "Question Data Models"
Cohesion: 0.67
Nodes (3): Matching Pair Data Model, MCQ Option Data Model, Question Data Model

### Community 31 - "Translation Tests"
Cohesion: 0.67
Nodes (3): Agent Language Respect Tests, Terminology Localization Tests, Translation File Tests

### Community 32 - "Selection Algorithms"
Cohesion: 1.0
Nodes (2): Exact Deduplication Function, Stratified Selection Algorithm

### Community 33 - "RAG Context Isolation Tests"
Cohesion: 1.0
Nodes (2): Phase 13 RAG Context Isolation Tests, Phase 1 Critical RAG Tests

### Community 34 - "Edge Case Tests"
Cohesion: 1.0
Nodes (2): Edge Case Tests, Upload Integration Tests

### Community 35 - "Goals & Packaging Tests"
Cohesion: 1.0
Nodes (2): Course Goals Tests, SCORM Packaging Smoke Tests

### Community 36 - "Retrieval Phase Tests"
Cohesion: 1.0
Nodes (2): Phase 5 Retrieval Fixes Tests, Phase 7 Agentic Retrieval Tests

### Community 37 - "Deduplication Tests"
Cohesion: 1.0
Nodes (2): Exact Text Deduplication, Question Bank Deduplication Tests

### Community 38 - "Quality Score Tests"
Cohesion: 1.0
Nodes (2): Quality Score Schema, Assessment Quality Score Tests

### Community 39 - "SCORM API Wrapper"
Cohesion: 1.0
Nodes (1): SCORM API Wrapper (JS)

### Community 40 - "Health Check Service"
Cohesion: 1.0
Nodes (1): Health Check Service

### Community 41 - "Docling Task Submit"
Cohesion: 1.0
Nodes (1): _submit_task

### Community 42 - "Docling Poll"
Cohesion: 1.0
Nodes (1): _poll_until_done

### Community 43 - "Docling Fetch Result"
Cohesion: 1.0
Nodes (1): _fetch_result

### Community 44 - "Chapter Config"
Cohesion: 1.0
Nodes (1): CHAPTER_INTRO_MAX_CHARS

### Community 45 - "Aiogram Dispatcher"
Cohesion: 1.0
Nodes (1): Dispatcher (aiogram)

### Community 46 - "Final Test Quotas"
Cohesion: 1.0
Nodes (1): Final Test Quota Calculator

### Community 47 - "Phase 10 Service Tests"
Cohesion: 1.0
Nodes (1): Phase 10 Service Packaging Tests

### Community 48 - "Progress Tests"
Cohesion: 1.0
Nodes (1): Progress Module Tests

### Community 49 - "Docling Serve Tests"
Cohesion: 1.0
Nodes (1): Phase 16 Docling Serve Tests

## Knowledge Gaps
- **307 isolated node(s):** `Settings (Pydantic)`, `ScormAgentsError`, `retry_async decorator`, `CourseContent`, `LessonContent` (+302 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Selection Algorithms`** (2 nodes): `Exact Deduplication Function`, `Stratified Selection Algorithm`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `RAG Context Isolation Tests`** (2 nodes): `Phase 13 RAG Context Isolation Tests`, `Phase 1 Critical RAG Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Edge Case Tests`** (2 nodes): `Edge Case Tests`, `Upload Integration Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Goals & Packaging Tests`** (2 nodes): `Course Goals Tests`, `SCORM Packaging Smoke Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Retrieval Phase Tests`** (2 nodes): `Phase 5 Retrieval Fixes Tests`, `Phase 7 Agentic Retrieval Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Deduplication Tests`** (2 nodes): `Exact Text Deduplication`, `Question Bank Deduplication Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Quality Score Tests`** (2 nodes): `Quality Score Schema`, `Assessment Quality Score Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `SCORM API Wrapper`** (1 nodes): `SCORM API Wrapper (JS)`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Health Check Service`** (1 nodes): `Health Check Service`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Docling Task Submit`** (1 nodes): `_submit_task`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Docling Poll`** (1 nodes): `_poll_until_done`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Docling Fetch Result`** (1 nodes): `_fetch_result`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Chapter Config`** (1 nodes): `CHAPTER_INTRO_MAX_CHARS`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Aiogram Dispatcher`** (1 nodes): `Dispatcher (aiogram)`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Final Test Quotas`** (1 nodes): `Final Test Quota Calculator`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Phase 10 Service Tests`** (1 nodes): `Phase 10 Service Packaging Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Progress Tests`** (1 nodes): `Progress Module Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Docling Serve Tests`** (1 nodes): `Phase 16 Docling Serve Tests`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_llm` connect `LLM Clients & Architect Agent` to `Document Ingestion & RAG`, `Assessment Generator`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Why does `ingestion/pipeline.py` connect `Document Ingestion & RAG` to `LLM Clients & Architect Agent`?**
  _High betweenness centrality (0.066) - this node is a cross-community bridge._
- **Why does `assessment/agent.py` connect `Assessment Generator` to `LLM Clients & Architect Agent`?**
  _High betweenness centrality (0.061) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `ingestion/pipeline.py` (e.g. with `build_doc_id` and `convert_document`) actually correct?**
  _`ingestion/pipeline.py` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Are the 15 inferred relationships involving `Writer Agent (writer.agent)` (e.g. with `RAG Retrieval System` and `Multi-Query Search`) actually correct?**
  _`Writer Agent (writer.agent)` has 15 INFERRED edges - model-reasoned connections that need verification._
- **Are the 6 inferred relationships involving `assessment/generator.py` (e.g. with `create_llm` and `ASSESSMENT_RESPONSE_FORMAT`) actually correct?**
  _`assessment/generator.py` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Are the 14 inferred relationships involving `SCORM Renderer (scorm.renderer)` (e.g. with `Jinja2 Renderer` and `HTML Lesson Template`) actually correct?**
  _`SCORM Renderer (scorm.renderer)` has 14 INFERRED edges - model-reasoned connections that need verification._