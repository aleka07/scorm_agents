---
phase: 4
plan: 1
wave: 1
---

# Plan 4.1: Redesign SCORM Light Theme

## Objective
Replace the current dark navy/charcoal `style.css` with a clean, distinctive, professional **light** color scheme. The course pages must feel premium and corporate-appropriate with WCAG AA compliant contrast ratios. No `--theme` flag — light is the only theme.

## Context
- .gsd/SPEC.md
- src/scorm_agents/scorm/static/style.css
- src/scorm_agents/scorm/templates/lesson.html.j2

## Design Direction

**Aesthetic**: Editorial / Magazine-inspired corporate learning.
The current dark theme uses CSS custom properties in `:root` (lines 10–86 of `style.css`). The redesign only changes the design token values — all selectors, layout, spacing, and component structure remain identical.

**Key design choices:**
- **Background**: Warm off-white / subtle paper texture feel (`#fafaf8` base, `#ffffff` elevated)
- **Text**: Deep charcoal (`#1a1a2e`) for body, near-black for headings — strong readability
- **Accent**: Rich teal/emerald (`#0d9488`) — corporate but not boring, replaces sky-blue
- **Cards/surfaces**: Very subtle warm gray (`#f5f5f3`) with soft borders
- **Shadows**: Light, soft shadows for depth instead of the current heavy dark ones
- **Status colors**: Keep green/red/amber but adjust for light background legibility
- **Borders**: Light gray (`#e5e5e0`) — visible but unobtrusive
- **Select dropdown arrow**: Re-encode the inline SVG fill color for light-bg contrast

**Fonts**: Keep the existing system font stack (offline SCORM requirement — no CDN). The system stack `-apple-system, BlinkMacSystemFont, "Segoe UI"` etc. already renders well on light backgrounds.

**WCAG AA compliance**: All text/background combinations must meet 4.5:1 contrast ratio for normal text, 3:1 for large text.

## Tasks

<task type="auto">
  <name>Rewrite CSS design tokens for light theme</name>
  <files>src/scorm_agents/scorm/static/style.css</files>
  <action>
    Replace ALL `:root` custom property values (lines 10–86) with light theme equivalents:
    
    Base palette → warm off-white / white / subtle warm grays
    Text → deep charcoal / medium gray secondary / light gray muted
    Accent → teal/emerald (#0d9488 / #0f766e)
    Status → adjusted green/red/amber for light backgrounds
    Borders → light gray (#e5e5e0)
    Shadows → light soft shadows (rgba(0,0,0,0.06) range)
    
    Also update:
    - `.matching-select` background-image SVG fill color (line ~510) from `%239da3b4` to a dark gray for light-bg visibility
    - `@media print` block (lines 738–765) — simplify since light theme already prints well
    - `.mcq-options input[type="radio"]:checked::after` inner dot color (line 419) — may need to change from `white` to match new accent
    - Badge colors (`.q-badge.mcq`, `.q-badge.tf`, `.q-badge.matching`) — ensure legible on light cards
    
    DO NOT change any selectors, layout rules, spacing values, animations, transitions, or structural CSS. Only color-related values change.
  </action>
  <verify>
    cd /home/gx10-5/projects/scorm_agents && uv run pytest tests/test_scorm_packaging.py -v
  </verify>
  <done>
    - style.css `:root` block has light theme color tokens
    - All existing tests pass (packaging test generates valid ZIP with style.css included)
    - No structural CSS changes (layout, spacing, animations untouched)
  </done>
</task>

<task type="checkpoint:human-verify">
  <name>Visual verification of rendered lesson</name>
  <files>src/scorm_agents/scorm/static/style.css</files>
  <action>
    Generate a SCORM package using the existing test fixtures (run packaging test), extract the ZIP, and open a lesson HTML in the browser to visually verify:
    - Light background with readable dark text
    - Teal accent color on headings, links, badges
    - Assessment cards and interactive elements render correctly
    - Navigation bar looks clean on light background
    - WCAG AA contrast appears met
  </action>
  <verify>Browser screenshot of rendered lesson page</verify>
  <done>Visual inspection confirms premium light theme with corporate aesthetics</done>
</task>

## Success Criteria
- [ ] `style.css` uses light color scheme (warm off-white base, deep charcoal text, teal accents)
- [ ] All 23+ existing tests pass unchanged
- [ ] Lesson HTML pages render with professional light aesthetics in browser
- [ ] WCAG AA contrast ratios met for all text elements
