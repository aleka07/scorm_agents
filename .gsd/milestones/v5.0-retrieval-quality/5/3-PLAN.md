---
phase: 5
plan: 3
wave: 2
---

# Plan 5.3: Test Updates + New Tests

## Objective
Delete broken writer-tool tests, update config tests, and add 3 new tests
to verify Instruct-prefix, Docling retry, and the deterministic Writer pipeline.

## Context
- `.gsd/milestones/v5.0-retrieval-quality/5/RESEARCH.md` (section 6: Test Cleanup)
- `tests/test_phase7_agentic_retrieval.py`
- `src/scorm_agents/clients/embeddings.py` (new `embed_queries`)
- `src/scorm_agents/ingestion/docling_client.py` (new retry logic)
- `src/scorm_agents/writer/agent.py` (new deterministic pipeline)

## Tasks

<task type="auto">
  <name>Delete broken writer-tool tests + update config test</name>
  <files>tests/test_phase7_agentic_retrieval.py</files>
  <action>
    1. **Delete** these 4 test classes (they import from deleted `writer/tools.py`):
       - `TestWriterToolsCreation` (L205-219)
       - `TestWriterChapterDedup` (L226-288)
       - `TestWriterChapterLimit` (L295-340)
       - `TestWriteLessonReAct` (L347-383)
    
    2. **Update** `TestArchitectConfig.test_architect_config_defaults`:
       - Remove assertions for `writer_recursion_limit` and `writer_max_chapters_per_doc`
       - Keep assertions for `architect_recursion_limit` and `architect_max_chapters_per_doc`
    
    3. Update the module docstring to reflect remaining tests (6 → 2 less).
    
    4. Clean up unused imports at top of file if any become unused.
  </action>
  <verify>uv run python -m pytest tests/test_phase7_agentic_retrieval.py -v 2>&1 | tail -5</verify>
  <done>4 writer-tool tests deleted, config test updated (2 assertions removed). All remaining tests in file pass.</done>
</task>

<task type="auto">
  <name>Add new Phase 5.2 tests</name>
  <files>tests/test_phase5_retrieval_fixes.py (NEW)</files>
  <action>
    Create a new test file `tests/test_phase5_retrieval_fixes.py` with 3 test classes:
    
    **1. TestInstructPrefix** (5.2a verification):
    ```python
    class TestInstructPrefix(unittest.TestCase):
        def test_query_instruct_prefix_format(self):
            """QUERY_INSTRUCT_PREFIX has correct Instruct:...Query: format."""
            from scorm_agents.clients.embeddings import QUERY_INSTRUCT_PREFIX
            assert "Instruct:" in QUERY_INSTRUCT_PREFIX
            assert "Query:" in QUERY_INSTRUCT_PREFIX
        
        @pytest.mark.asyncio
        async def test_embed_queries_prepends_prefix(self):
            """embed_queries() prepends prefix to each query."""
            from scorm_agents.clients.embeddings import embed_queries, QUERY_INSTRUCT_PREFIX
            mock_emb = AsyncMock()
            mock_emb.aembed_documents = AsyncMock(return_value=[[0.1]*10, [0.2]*10])
            
            await embed_queries(mock_emb, ["test query 1", "test query 2"])
            
            call_args = mock_emb.aembed_documents.call_args[0][0]
            assert len(call_args) == 2
            for formatted in call_args:
                assert formatted.startswith("Instruct:")
                assert "Query:" in formatted
    ```
    
    **2. TestDoclingRetry** (5.2c verification):
    ```python
    class TestDoclingRetry(unittest.TestCase):
        @pytest.mark.asyncio
        async def test_convert_and_chunk_retries_on_connect_error(self):
            """convert_and_chunk retries on ConnectError."""
            from scorm_agents.ingestion.docling_client import DoclingServeClient
            import httpx
            
            client = DoclingServeClient("http://fake:5001", max_retries=3, retry_delay=0.01)
            # Mock _submit_task to fail twice then succeed
            call_count = 0
            async def mock_submit(*args, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count < 3:
                    raise httpx.ConnectError("Connection refused")
                return "task-123"
            
            client._submit_task = mock_submit
            client._poll_until_done = AsyncMock()
            client._fetch_result = AsyncMock(return_value=ConversionResult(chunks=[], docling_document=None))
            
            result = await client.convert_and_chunk(Path("/tmp/test.pdf"))
            assert call_count == 3  # 2 failures + 1 success
    ```
    
    **3. TestWriterPipeline** (5.2e verification):
    ```python
    class TestWriterPipeline(unittest.TestCase):
        @pytest.mark.asyncio
        @patch("scorm_agents.writer.agent._retrieve_and_rerank")
        @patch("scorm_agents.writer.agent._generate_queries")
        @patch("scorm_agents.writer.agent.create_llm")
        async def test_write_lesson_deterministic_pipeline(
            self, mock_llm_fn, mock_gen_queries, mock_retrieve
        ):
            """write_lesson makes exactly 2 LLM calls (queries + generation)."""
            from scorm_agents.writer.agent import write_lesson
            
            mock_gen_queries.return_value = ["query 1", "query 2"]
            mock_retrieve.return_value = ["[Source 1] Chunk text"]
            
            mock_llm = AsyncMock()
            mock_llm.ainvoke.return_value = MagicMock(content="# Lesson\n\nContent here")
            mock_llm_fn.return_value = mock_llm
            
            result = await write_lesson(
                settings=Settings(),
                lesson_title="Test",
                objectives=["Obj 1"],
                module_title="Mod 1",
                course_title="Course 1",
            )
            
            assert result.title == "Test"
            assert "Content here" in result.content
            # Verify: _generate_queries called once, LLM called once for generation
            mock_gen_queries.assert_called_once()
            mock_llm.ainvoke.assert_called_once()
            # Verify: no ReAct agent
            assert "create_react_agent" not in str(dir(write_lesson))
    ```
    
    Include proper imports: `unittest`, `pytest`, `AsyncMock`, `MagicMock`, `patch`, `Path`.
  </action>
  <verify>uv run python -m pytest tests/test_phase5_retrieval_fixes.py -v 2>&1 | tail -10</verify>
  <done>3 new test classes (5 test methods total) pass. Tests verify: Instruct prefix format, embed_queries prepends prefix, Docling retry on ConnectError, deterministic Writer pipeline with 2 LLM calls.</done>
</task>

## Success Criteria
- [ ] `tests/test_phase7_agentic_retrieval.py` passes with remaining 6 tests
- [ ] `tests/test_phase5_retrieval_fixes.py` passes with 5 new tests
- [ ] All existing tests pass: `uv run python -m pytest tests/ -v`
