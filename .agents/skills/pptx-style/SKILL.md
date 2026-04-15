---
name: pptx-style
description: "Presentation visual style guide for generating .pptx slides with PptxGenJS. Use this skill whenever creating a new presentation from scratch to apply the established dark-navy/teal design system. Triggers when the user asks to 'make a presentation', 'create slides', 'generate a deck', or references .pptx creation. This skill defines the color palette, typography, layout patterns, and reusable helper functions — it does NOT replace the pptx skill but layers on top of it as a design system."
---

# PPTX Style Guide

This skill defines a premium dark-navy/teal visual identity for PptxGenJS presentations. Use it alongside the `pptx` skill whenever creating slides from scratch.

## When to Use

Apply this style when:
- Creating any new presentation with PptxGenJS
- The user asks for "the same style" or "Amirkhanov-style" slides
- No other explicit style/template is provided

## Color Palette

The palette is built around a dark navy base with teal accents — a "technical but warm" aesthetic.

```javascript
const C = {
  navy:       "1A2744",   // Dark background (title, conclusion slides)
  darkSlate:  "1E293B",   // Headings on light backgrounds
  slate:      "334155",   // Body text, descriptions
  mutedText:  "64748B",   // Captions, footnotes, labels
  light:      "F8FAFC",   // Light slide background (content slides)
  white:      "FFFFFF",
  accent:     "0891B2",   // Primary accent — teal (numbers, highlights, buttons)
  accentDark: "0E7490",   // Darker accent for text on tinted backgrounds
  accentSoft: "CFFAFE",   // Soft teal background for callout blocks
  green:      "059669",   // Positive results, checkmarks, "good" values
  red:        "DC2626",   // Negative results, warnings, "bad" values
  cardBg:     "F1F5F9",   // Card/panel background
  gridLine:   "E2E8F0",   // Table borders, dividers
  gold:       "D97706",   // Warnings, attention items
};
```

**Usage rules:**
- Navy background: title slide, conclusion slide, and optionally section dividers
- Light background (`F8FAFC`): all content slides
- Accent teal (`0891B2`): big numbers, highlighted values, active elements
- Never use generic blue — the palette is intentionally warm-teal

## Typography

```javascript
const FONT = {
  title: "Trebuchet MS",  // Slide titles, big headings, hero numbers
  body:  "Calibri",       // Body text, bullets, captions, tables
};
```

| Element | Font | Size | Weight | Color |
|---------|------|------|--------|-------|
| Slide title | Trebuchet MS | 26pt | Bold | `darkSlate` or `white` (dark bg) |
| Hero numbers | Trebuchet MS | 36pt | Bold | `accent` |
| Section header | Calibri | 14pt | Bold | `darkSlate` |
| Body text | Calibri | 12-13pt | Normal | `slate` |
| Captions/footnotes | Calibri | 9-10pt | Italic | `mutedText` |
| Table header | Calibri | 10-11pt | Bold | `white` on `accent` bg |
| Table cell | Calibri | 10-11pt | Normal | `slate` |
| Code/monospace | Consolas | 10-11pt | Normal | context-dependent |

## Layout System (16:9 = 10" × 5.625")

### Slide Header (every content slide)

Every content slide gets a consistent header:
1. Thin accent stripe at top: `x:0, y:0, w:10, h:0.04`, fill `accent`
2. Title text: `x:0.5, y:0.2, w:9, h:0.55`, 26pt bold
3. Short accent bar under title: `x:0.5, y:0.8, w:1.2, h:0.035`, fill `accent`

Content starts at `y ≈ 1.0`.

```javascript
function makeSlide(pres, titleText, opts = {}) {
  const slide = pres.addSlide();
  slide.background = { color: opts.dark ? C.navy : C.light };

  // Top accent stripe
  slide.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 0, w: 10, h: 0.04,
    fill: { color: C.accent },
  });

  // Title
  slide.addText(titleText, {
    x: 0.5, y: 0.2, w: 9, h: 0.55,
    fontSize: 26, fontFace: FONT.title,
    color: opts.dark ? C.white : C.darkSlate,
    bold: true, margin: 0,
  });

  // Accent bar
  slide.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 0.8, w: 1.2, h: 0.035,
    fill: { color: C.accent },
  });

  return slide;
}
```

### Title Slide

- Background: `navy`
- Full-width accent stripe at very top (h: 0.06, slightly thicker)
- University/org name: centered, 11pt, `mutedText`, charSpacing: 3
- Main title: centered, 22pt bold, `white`, y: 1.2
- Subtitle line: centered, 14pt italic, `accent`
- Author/info block: centered, 13pt, `white`
- Year/location: centered, 11pt, `mutedText`, at bottom

### Conclusion Slide

- Background: `navy`
- Accent stripe at top
- "Thank you" text: 38pt bold, `white`
- Subtitle: 16pt italic, `accent`
- Contact card: darker panel (`1E293B`), centered

### Content Layouts

**Two-column (text + image):**
- Text: `x:0.5, w:4.5` | Image: `x:5.2, w:4.5`
- Caption under image: 9pt italic, `mutedText`, centered

**Cards/panels:**
```javascript
const makeShadow = () => ({
  type: "outer", blur: 6, offset: 2, angle: 135,
  color: "000000", opacity: 0.10
});

// Card with shadow
slide.addShape(pres.shapes.RECTANGLE, {
  x: X, y: Y, w: W, h: H,
  fill: { color: C.cardBg }, shadow: makeShadow(),
});
```

**Left accent bar on cards:**
```javascript
// After the card rectangle, add a thin accent bar on the left edge
slide.addShape(pres.shapes.RECTANGLE, {
  x: X, y: Y, w: 0.07, h: H,
  fill: { color: C.accent },
});
```

**Tinted callout block** (for goals, key results):
- Fill: `accentSoft` — no shadow, no border
- Text: `accentDark` bold

**Warning/attention block:**
- Fill: `FEF3C7` (warm yellow)
- Text labels: `gold` bold, body: `slate`

**Stat callouts (big number + label):**
```javascript
slide.addText("0.972", {
  x: X, y: Y, w: W, h: 1.0,
  fontSize: 36, fontFace: FONT.title,
  color: C.accent, bold: true,
  align: "center", valign: "bottom",
});
slide.addText("mAP50", {
  x: X, y: Y + 0.9, w: W, h: 0.4,
  fontSize: 11, fontFace: FONT.body,
  color: C.accentDark, align: "center",
});
```

**Numbered items (task lists):**
- Number in a teal oval: 0.38" × 0.38", white text on `accent`
- Text beside the oval

### Tables

```javascript
const headerOpts = {
  fill: { color: C.accent }, color: C.white,
  bold: true, fontSize: 10, fontFace: FONT.body,
  align: "center", valign: "middle",
};
const cellOpts = {
  fill: { color: C.white }, color: C.slate,
  fontSize: 10, fontFace: FONT.body,
  align: "center", valign: "middle",
};
// Border
{ border: { pt: 0.5, color: C.gridLine } }
```

### Before/After Comparisons

Two side-by-side images with colored label bars below:
- "Bad" label: fill `FEE2E2`, text `red`, bold
- "Good" label: fill `D1FAE5`, text `green`, bold

## Shadow Helper

PptxGenJS mutates option objects. Always use a factory function:

```javascript
const makeShadow = () => ({
  type: "outer", blur: 6, offset: 2, angle: 135,
  color: "000000", opacity: 0.10,
});
```

## Checklist

Before finalizing any presentation built with this style:

- [ ] Title slide uses navy background + accent stripe
- [ ] All content slides have the standard header (stripe + title + bar)
- [ ] Body text is left-aligned, titles are left-aligned
- [ ] Big numbers use 36pt Trebuchet MS in `accent` color
- [ ] Tables use `accent` header fill with white text
- [ ] Cards use `cardBg` fill + `makeShadow()` (fresh object each time)
- [ ] Conclusion slide uses navy background
- [ ] No `#` prefixes in hex colors
- [ ] No reused option objects between calls
