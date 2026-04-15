# Lessons Learned & Quality Gates

**Project:** SCORM Agents — Language & UX Enhancement  
**Last Updated:** 2026-03-31

---

## Phase 01 Retrospective

### What Went Wrong

**Issue:** Database schema change without migration path  
**Impact:** Bot crashed on production database (OperationalError: missing column)  
**Root Cause:** Code added `language` column to `_SCHEMA`, but existing `data/bot.db` wasn't migrated

**Why It Was Missed:**
1. Tests created fresh databases (greenfield), not old → migrate → test (brownfield)
2. Verifier checked code correctness, not deployment compatibility
3. No checklist for schema changes in planning process

**Fix Applied:** Quick task 260331-gdc — created migration system with version tracking

---

## Quality Gates (Prevent Recurrence)

### Schema Change Checklist

Any plan modifying database schema MUST include:

- [ ] **New schema test** — Fresh database creates correctly
- [ ] **Migration test** — Old database → migrate → works
- [ ] **Rollback documented** — How to undo if needed
- [ ] **Data preservation** — Existing data survives migration
- [ ] **Idempotency** — Running migration twice is safe

### Plan Template: Database Changes

```markdown
<objective>
Add [feature] requiring schema change: [specific change]
</objective>

<schema_changes>
- Table: [name]
- Change: [ADD COLUMN / ALTER / CREATE]
- Migration: [yes/no — if yes, specify version]
</schema_changes>

<testing_requirements>
- [ ] Test on fresh database (greenfield)
- [ ] Test migration from old schema (brownfield)
- [ ] Test idempotency (run twice)
</testing_requirements>
```

---

## Verification Enhancements

### For gsd-verifier

When checking plans with `files_modified` including `db.py` or SQL files:

**Additional checks:**
1. Does schema change require migration?
2. Is migration plan present or marked N/A?
3. Are brownfield tests included?

**Failure response:** Flag for human review if:
- Schema changes without migration plan
- No brownfield tests specified
- Risk of data loss in migration

---

## Decision: Brownfield Testing Policy

**Rule:** All infrastructure changes (DB, config, stateful services) must test:
1. **Fresh install** (clean slate)
2. **Upgrade path** (existing → new)

**Why:** Production systems have existing state. Testing only fresh installs misses real-world failures.

**Applies to:**
- Database schema changes
- Configuration format changes
- File format migrations
- API contract changes (backward compatibility)

---

## Phase Handoff Checklist

Before marking phase complete:

- [ ] All new features tested on clean environment
- [ ] All schema/config changes tested with existing data
- [ ] Migration path documented if applicable
- [ ] Rollback procedure known
- [ ] Production deployment notes updated

---

## Maintenance Protocol

### After Any Break → Fix Cycle

Whenever production breaks and requires a fix:

1. **Fix the immediate issue** (quick mode or direct fix)
2. **Document in this file:**
   - What broke and why
   - Why it wasn't caught earlier  
   - The fix applied
   - How to prevent recurrence
3. **Add/update quality gates** to prevent same class of issues
4. **Commit with reference:** `docs(lessons): add [issue] retrospective`

### Regular Review

**Monthly:** Skim for patterns (3+ similar issues = automate)  
**Phase end:** Full review — what gates worked? What failed?  
**Milestone:** Archive old lessons, keep active gates

---

## Notes

- This file evolves — add new lessons from each phase
- When patterns emerge 3+ times, consider CONVENTIONS.md update
- Quality gates can be automated in gsd-tools over time
- **Key principle:** Every fix is a lesson — document it here
