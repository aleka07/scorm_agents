# Phase 3 Research: Architect Agent (Interactive Course Design)

> **Discovery Level**: 1 — Quick Verification
> Most work follows established LangGraph patterns. Only confirming API details.

## LangGraph ReAct Agent

**API**: `langgraph.prebuilt.create_react_agent(model, tools, prompt=...)`

```python
from langgraph.prebuilt import create_react_agent
agent = create_react_agent(model=llm, tools=[...], prompt="...")
result = agent.invoke({"messages": [{"role": "user", "content": "..."}]})
```

- Model: `ChatOpenAI` (already have `create_llm()` in `clients/llm.py`)
- Tools: plain Python functions decorated with docstrings — LangChain auto-converts
- System prompt: passed as `prompt=` kwarg

## Human-in-the-Loop

For the interactive CLI review loop, we do NOT use LangGraph's `interrupt()` mechanism (that's for persistent graph state with checkpointers). Instead:

**Approach**: The Architect Agent generates a course structure as its final output. The CLI code then presents it to the user, collects feedback, and re-invokes if needed. Simple `input()` loop in the CLI layer — no LangGraph HiL needed.

## Architect Agent Tools

From SPEC, the agent needs these tools (all read-only retrieval):

| Tool | Source | Returns |
|------|--------|---------|
| `list_documents()` | `VectorStore.get_document_ids()` + summaries dir | List of doc IDs and names |
| `get_document_summary(doc_id)` | `data/summaries/{doc_id}.json` | Summary text |
| `get_document_toc(doc_id)` | `data/summaries/{doc_id}.json` | TOC text |
| `search_documents(query, doc_id?)` | `embed_query()` → `VectorStore.query()` | Relevant chunks |

All data is already available from Phase 2 ingestion output.

## Course Structure Schema

```python
@dataclass
class LearningObjective:
    text: str

@dataclass
class Lesson:
    title: str
    objectives: list[LearningObjective]
    description: str

@dataclass  
class Module:
    title: str
    lessons: list[Lesson]

@dataclass
class CourseStructure:
    title: str
    description: str
    modules: list[Module]
```

JSON-serializable for passing between agents. Also loadable from YAML config for manual override.

## Key Decisions

- **No LangGraph interrupt()** — CLI loop is simpler for sequential turn-based interaction
- **Tools are closures** — capture `VectorStore` and `Settings` instances via closure, present as plain functions to ReAct agent
- **Structured output** — use `with_structured_output()` or prompt-based JSON extraction for the final course structure
