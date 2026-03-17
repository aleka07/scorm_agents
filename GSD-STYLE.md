# GSD-STYLE.md

> **Comprehensive reference.** Core rules auto-load from `.gemini/GEMINI.md`. This document provides deep explanations and examples for when you need the full picture.

This document explains how GSD is written so future AI instances can contribute consistently.

## Core Philosophy

GSD is a **meta-prompting system** where every file is both implementation and specification. Files teach the AI how to build software systematically. The system optimizes for:

- **Solo developer + AI workflow** (no enterprise patterns)
- **Context engineering** (manage the context window deliberately)
- **Plans as prompts** (PLAN.md files are executable, not documents to transform)

---

## File Structure Conventions

### Workflows (`.agent/workflows/*.md`)

Slash commands the user invokes. Each workflow:
- Has YAML frontmatter with `description`
- Contains XML-structured process blocks
- Ends with "Next Steps" routing

### Skills (`.agent/skills/*/SKILL.md`)

Specialized agent behaviors. Each skill:
- Has YAML frontmatter with `name` and `description`
- Contains detailed methodology
- Is referenced by parent workflows

### Templates (`.gsd/templates/*.md`)

Reusable document structures. Copy, don't reference.

### References (`.gsd/examples/*.md`)

Read-only documentation and examples.

---

## XML Tag Conventions

### Semantic Containers Only

Use XML tags for semantic meaning, not formatting:

```markdown
<role>
You are a GSD executor...
</role>

<objective>
Execute all plans in a phase...
</objective>

<process>
## 1. First Step
...
</process>
```

### Task Structure

```xml
<task type="auto" effort="medium">
  <name>Clear descriptive name</name>
  <files>exact/path/to/file.ts</files>
  <action>
    Specific implementation instructions.
    AVOID: common mistake (reason)
    USE: preferred approach (reason)
  </action>
  <verify>executable command that proves completion</verify>
  <done>measurable acceptance criteria</done>
</task>
```

### Effort Attribute (Optional)

The `effort` attribute hints at task complexity for model selection:

| Value | Use Case | Model Hint |
|-------|----------|------------|
| `low` | Simple edits, formatting | Fast models |
| `medium` | Standard implementation (default) | Standard models |
| `high` | Complex logic, refactoring | Reasoning models |
| `max` | Architecture, security-critical | Deep reasoning |

**Default:** `medium` if omitted. No workflow should fail if this attribute is absent.

See [docs/model-selection-playbook.md](docs/model-selection-playbook.md) for model selection guidance.


### Checkpoint Structure

```xml
<task type="checkpoint:human-verify">
  <name>Verify UI renders correctly</name>
  <action>User reviews the rendered component</action>
  <verify>User confirms visual correctness</verify>
</task>
```

---

## Language & Tone

### Imperative Voice
- ✅ "Create the file"
- ❌ "You should create the file"
- ❌ "We will create the file"

### No Filler
- ✅ "Run `npm test`"
- ❌ "Now let's go ahead and run `npm test`"

### No Sycophancy
- ✅ "Phase complete."
- ❌ "Great job! Phase complete!"

### Brevity with Substance
Every sentence should convey information. Remove words that don't add meaning.

---

## Context Engineering

### Size Constraints

| Context Usage | Quality |
|---------------|---------|
| 0-30% | PEAK — Thorough, comprehensive |
| 30-50% | GOOD — Confident, solid work |
| 50-70% | DEGRADING — Efficiency mode begins |
| 70%+ | POOR — Rushed, minimal |

**Rule:** Plans should complete within ~50% context.

### Fresh Context Pattern

When spawning subprocesses (plans, tasks), they get:
- The specific plan being executed
- Minimal necessary context from parent files
- NO accumulated orchestrator state

### State Preservation

STATE.md exists because context windows are temporary.
Everything important goes in STATE.md so the next session can continue.

---

## Anti-Patterns to Avoid

### Enterprise Patterns (Banned)

❌ Stakeholder communication
❌ Team coordination
❌ Sprint ceremonies
❌ Multiple approval levels
❌ Separate environments requiring explicit promotion

### Temporal Language (Banned in Implementation Docs)

❌ "First, we'll..."
❌ "Next, we should..."
❌ "Finally, we'll..."

### Generic XML (Banned)

```xml
<!-- DON'T -->
<section>
  <title>Authentication</title>
  <content>...</content>
</section>

<!-- DO -->
<task type="auto">
  <name>Create login endpoint</name>
  ...
</task>
```

### Vague Tasks (Banned)

```xml
<!-- DON'T -->
<action>Implement authentication</action>

<!-- DO -->
<action>
  Create POST /api/auth/login endpoint.
  Accept {email, password} JSON body.
  Query User by email, compare with bcrypt.
  Return JWT in httpOnly cookie on success.
  Return 401 on failure.
</action>
```

---

## Commit Conventions

### Format
```
type(scope): description
```

### Types
| Type | Use For |
|------|---------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation |
| `refactor` | Code restructure |
| `test` | Add tests |
| `chore` | Maintenance |

### Rules
- One task = one commit
- Scope is phase number for phase work
- No commit before verification passes

---

## UX Patterns

### Banners

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 GSD ► STATUS MESSAGE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### "Next Up" Format

```
───────────────────────────────────────────────────────

▶ NEXT

/command — description

───────────────────────────────────────────────────────
```

### Decision Gates

When user input needed:
```
⚠️ DECISION REQUIRED

Option A: {description}
Option B: {description}

Which do you prefer?
```

---

## Summary: Core Meta-Patterns

1. **Plans are prompts** — PLAN.md is read and executed directly
2. **Fresh context for execution** — Each plan runs in clean context
3. **STATE.md is memory** — Everything important persists there
4. **Verify before done** — No "trust me, it works"
5. **Aggressive atomicity** — Small tasks, atomic commits
6. **No enterprise theater** — Solo dev + AI workflow only


Вот подробное саммари предоставленного видео о рекурсивных языковых моделях (RLM) и будущем RAG:

**Главная проблема текущих ИИ-моделей**
Несмотря на то, что контекстные окна современных языковых моделей сильно выросли, их эффективность не масштабируется линейно. При загрузке огромного объема данных возникает проблема **«гниения контекста» (context rot)**: чем больше информации находится в окне, тем хуже модель справляется с рассуждениями и поиском нужных данных, так как важные токены «тонут» в шуме нерелевантной информации. 

**Ограничения традиционного RAG**
На данный момент индустрия решает эту проблему с помощью RAG (Retrieval-Augmented Generation) — хранения данных в векторных базах и извлечения только подходящих фрагментов. Однако RAG имеет свои недостатки: по сути, это просто поисковик, прикрепленный к генеративной модели. Он отлично ищет конкретные факты, но плохо справляется с задачами, требующими понимания семантики и глобального контекста всего документа.

**Что такое RLM (Recursive Language Models)?**
RLM предлагает революционный подход. Вместо того чтобы пытаться загрузить весь огромный документ (например, на 10 миллионов токенов) в контекстное окно, RLM рассматривает этот текст как внешнюю среду, к которой модель обращается через написание кода в изолированной среде, похожей на Jupyter notebook.

Процесс работы RLM выглядит так:
*   **Корневая модель-оркестратор:** Основная модель не видит весь текст целиком. Она получает лишь метаданные и интерфейс для работы с документом.
*   **Рекурсивные подзапросы (Sub calls):** Корневая модель пишет код, чтобы "заглянуть" в данные, и при обнаружении нужного раздела запускает изолированную **подмодель**.
*   **Локальное рассуждение:** Эта подмодель получает небольшой фрагмент текста, проводит его глубокий анализ и возвращает корневой модели только готовый результат (например, резюме или конкретный факт).
*   **Финальная сборка:** Даже формирование итогового ответа поручается отдельной подмодели-агрегатору, что позволяет корневой модели не переполнять свою память промежуточными данными.

**Результаты и тесты**
Система RLM (использующая базовую GPT-5 как оркестратор и GPT-5 Mini для подзапросов) показала впечатляющие результаты. На сложных бенчмарках с объемом текста от 6 до 11 миллионов токенов RLM достигла точности **91.3%**, в то время как другие агентные подходы показывали 51-70.5%. На задачах с высокой плотностью информации чистая GPT-5 выдавала точность менее 0.1%, а система RLM — 58%. 

**Означает ли это «смерть» RAG?**
Нет, RAG не исчезнет. Он остается более быстрым и дешевым решением, которое идеально подходит для задач, чувствительных к скорости, таких как служба поддержки. RLM же требует больше времени и вычислительных ресурсов на каждую итерацию. 
Однако для высокоценных задач, требующих глубокого анализа и безупречной точности (например, юридическая экспертиза или медицинская диагностика), архитектура RLM станет новым стандартом. Более того, в будущем эти технологии могут быть объединены: RLM будет управлять логикой поиска, а RAG — использоваться внутри ее подзапросов.

Хотите, чтобы я подробнее объяснил, чем именно подход RLM отличается от привычных автономных ИИ-агентов, или вас интересует архитектура таких решений?


Реализация архитектуры рекурсивных языковых моделей (RLM) кардинально отличается от простой загрузки текста в модель или использования RAG. В основе лежит принцип восприятия огромного документа не как набора токенов, а как внешней среды, к которой модель обращается с помощью кода.

Вот пошаговая структура того, как реализовать такую систему:

**1. Подготовка среды (Python REPL)**
Вместо того чтобы подавать большой документ (например, PDF на 500 страниц) напрямую в контекстное окно модели, вы загружаете его как переменную в постоянную среду выполнения Python (REPL). По сути, это работает как скрытый от пользователя Jupyter Notebook, в котором модель будет выполнять свои скрипты.

**2. Настройка корневой модели-оркестратора (Root Model)**
Главная модель (в исследовании для этого использовалась базовая GPT-5) выступает исключительно в роли диспетчера или оркестратора. 
*   Она **не видит** текст документа.
*   Вместо этого ей передаются метаданные постоянного размера: длина промпта, краткий префикс и инструкции о том, как получить доступ к частям документа через код. 
*   Пользовательский запрос также передается в эту среду в виде символьной ссылки (переменной).

**3. Написание кода и зондирование данных**
Корневая модель пишет код на Python, чтобы изучить структуру документа. Она может делать срезы (слайсы) текста, пробегаться по нему поиском или создавать индексы, чтобы решить, какие части нужно изучить глубже. 

**4. Запуск рекурсивных подзапросов (Sub calls)**
Когда корневая модель находит нужный фрагмент, она не пытается обработать его сама. Она генерирует короткий промпт и запускает подчиненную модель (например, GPT-5 Mini). 
*   Подмодель получает конкретный фрагмент текста и выполняет глубокий локальный анализ в собственном изолированном контекстном окне.
*   Этот процесс адаптивен: если, например, с помощью регулярных выражений корневая модель находит заголовок нужной главы, она отправляет подмодель сделать ее саммари. Если в саммари всплывает конкретное имя или дата, корневая модель может запустить еще один рекурсивный подзапрос уже по тем страницам, где упоминается это имя.

**5. Сохранение промежуточных результатов**
После того как подмодель выполнила свою задачу, она возвращает результат. При этом **весь процесс рассуждения подмодели и ее контекстное окно полностью удаляются**. Корневая модель сохраняет полученные выжимки как новые переменные в среде REPL, а в свою собственную историю (контекст) добавляет лишь короткие метаданные о выполненной задаче. Это предотвращает переполнение памяти самой главной модели.

**6. Финальная сборка ответа (Aggregator)**
Сама корневая модель не пишет финальный ответ пользователю. Когда собрано достаточно доказательств, она запускает специальную подмодель-агрегатор. Ее единственная задача — проанализировать все сохраненные в переменных среды саммари, извлечь из них факты и сформировать итоговый ответ с цитатами. Единственное ограничение на этом этапе — все собранные выжимки должны поместиться в контекстное окно агрегатора.

Интересно ли вам узнать, как именно можно объединить этот рекурсивный подход с классическим RAG (векторными базами данных) для экономии ресурсов и времени?


давай попробуем RLM. может оно поможет? с найшей модель qwen3.5 122b