/**
 * OpenTeams — Presentation Style Module
 *
 * Usage:
 *   const ot = require("./styles/openteams");
 *   const slide = ot.initSlide(pres);          // adds bg + accent line
 *   ot.addTitle(slide, "Заголовок");
 *   ot.addSubtitle(slide, "Описание слайда");
 *   ot.addCard(slide, { x: 0.65, y: 1.65, w: 4.27, h: 2.5 });
 */

// ── Tokens ────────────────────────────────────────────────────

const FONT = "Gelasio";

const COLOR = {
    primary: "1A1A1A",   // titles, bold, key values
    secondary: "888883",   // descriptions, meta, subtitles
};

const BG = {
    slide: "FFFFFF",    // main slide background
    card: "F4F4F1",   // cards, stat blocks, even table rows
    cardDark: "EAEAE6",   // table header row
    border: "DDDDD8",   // thin accent lines, table borders, dividers
};

// ── Layout grid (inches, 16:9 = 10 × 5.625) ──────────────────

const GRID = {
    margin: 0.65,     // left & right page margin
    topAccent: 0.45,     // y of accent line
    titleY: 0.55,
    subtitleY: 1.15,
    contentY: 1.65,
    contentW: 8.7,      // 10 - 2*0.65
    gap: 0.12,     // minimum gap between cards
    cardPadding: 0.22,     // inner padding of a card
};

// Two-column preset
const COL2 = {
    leftX: 0.65,
    rightX: 5.08,
    w: 4.27,
    gap: 0.16,
};

// ── Font sizes (pt) ───────────────────────────────────────────

const SIZE = {
    title: 40,
    subtitle: 12.5,
    sectionTitle: 15,
    itemName: 11,
    body: 10,
    bigNumber: 30,
    caption: 9,
    meta: 8.5,
};

// ── Component helpers ─────────────────────────────────────────

/** Shared shape reference — must be set once via setPresentation() */
let _pres = null;
function setPresentation(pres) { _pres = pres; }

/**
 * Create a slide with white bg and the top accent line.
 * Returns the slide object.
 */
function initSlide(pres) {
    if (pres) setPresentation(pres);
    const slide = _pres.addSlide();
    slide.background = { color: BG.slide };

    // accent line
    slide.addShape(_pres.shapes.RECTANGLE, {
        x: GRID.margin, y: GRID.topAccent,
        w: GRID.contentW, h: 0.015,
        fill: { color: BG.border },
    });

    return slide;
}

/** Slide title — 40 pt bold primary */
function addTitle(slide, text, opts = {}) {
    slide.addText(text, {
        x: GRID.margin, y: GRID.titleY,
        w: opts.w || 6, h: 0.65,
        fontFace: FONT, fontSize: SIZE.title,
        bold: true, color: COLOR.primary, margin: 0,
        ...opts,
    });
}

/** Subtitle — 12.5 pt secondary */
function addSubtitle(slide, text, opts = {}) {
    slide.addText(text, {
        x: GRID.margin, y: GRID.subtitleY,
        w: opts.w || 7, h: 0.3,
        fontFace: FONT, fontSize: SIZE.subtitle,
        color: COLOR.secondary, margin: 0,
        ...opts,
    });
}

/** Meta text (top-right corner) — 8.5 pt secondary, right-aligned */
function addMeta(slide, text, opts = {}) {
    slide.addText(text, {
        x: 6.5, y: GRID.titleY, w: 2.85, h: 0.3,
        fontFace: FONT, fontSize: SIZE.meta,
        color: COLOR.secondary, align: "right", margin: 0,
        ...opts,
    });
}

/** Card background rectangle */
function addCard(slide, { x, y, w, h }) {
    slide.addShape(_pres.shapes.RECTANGLE, {
        x, y, w, h,
        fill: { color: BG.card },
    });
}

/** Section title inside a card — 15 pt bold primary */
function addSectionTitle(slide, text, { x, y, w }, opts = {}) {
    slide.addText(text, {
        x: x + GRID.cardPadding, y: y + 0.12,
        w: w - 2 * GRID.cardPadding, h: 0.3,
        fontFace: FONT, fontSize: SIZE.sectionTitle,
        bold: true, color: COLOR.primary, margin: 0,
        ...opts,
    });
}

/** Body text inside a card — 10 pt secondary */
function addCardBody(slide, textOrArray, { x, y, w, h }, opts = {}) {
    slide.addText(textOrArray, {
        x: x + GRID.cardPadding, y,
        w: w - 2 * GRID.cardPadding, h,
        fontFace: FONT, fontSize: SIZE.body,
        color: COLOR.secondary, margin: 0,
        lineSpacingMultiple: 1.2,
        paraSpaceAfter: 4,
        ...opts,
    });
}

/**
 * Stat block — big number + caption.
 * @param {object} pos  { x, y, w, h }  (h defaults to 0.95)
 */
function addStatBlock(slide, number, caption, { x, y, w, h }) {
    h = h || 0.95;
    addCard(slide, { x, y, w, h });

    slide.addText(String(number), {
        x: x + GRID.cardPadding, y: y + 0.1,
        w: w - 2 * GRID.cardPadding, h: 0.45,
        fontFace: FONT, fontSize: SIZE.bigNumber,
        bold: true, color: COLOR.primary, margin: 0,
    });

    slide.addText(caption, {
        x: x + GRID.cardPadding, y: y + 0.58,
        w: w - 2 * GRID.cardPadding, h: 0.25,
        fontFace: FONT, fontSize: SIZE.caption,
        color: COLOR.secondary, margin: 0,
    });
}

/**
 * Row of N stat blocks evenly distributed across contentW.
 */
function addStatRow(slide, items, { y } = {}) {
    y = y || GRID.contentY;
    const n = items.length;
    const w = (GRID.contentW - (n - 1) * GRID.gap) / n;
    items.forEach((item, i) => {
        const x = GRID.margin + i * (w + GRID.gap);
        addStatBlock(slide, item.number, item.caption, { x, y, w });
    });
}

/**
 * Service block (name + description pair).
 */
function addServiceItem(slide, name, description, { x, y, w }) {
    slide.addText(name, {
        x, y, w, h: 0.2,
        fontFace: FONT, fontSize: SIZE.itemName,
        bold: true, color: COLOR.primary, margin: 0,
    });
    slide.addText(description, {
        x, y: y + 0.2, w, h: 0.18,
        fontFace: FONT, fontSize: 9.5,
        color: COLOR.secondary, margin: 0,
    });
}

/**
 * Comparison table.
 * @param {string[]} headers
 * @param {string[][]} rows
 * @param {object} pos  { x, y, w }
 */
function addTable(slide, headers, rows, { x, y, w, colW }) {
    const headerRow = headers.map(h => ({
        text: h,
        options: {
            bold: true, fontFace: FONT, fontSize: SIZE.body,
            color: COLOR.primary,
            fill: { color: BG.cardDark },
            margin: [5, 10, 5, 10],
        },
    }));

    const dataRows = rows.map((row, ri) =>
        row.map((cell, ci) => ({
            text: cell,
            options: {
                fontFace: FONT, fontSize: SIZE.body,
                color: ci === 0 ? COLOR.primary : COLOR.secondary,
                bold: ci === 0,
                fill: { color: ri % 2 === 0 ? BG.card : BG.slide },
                margin: [5, 10, 5, 10],
            },
        }))
    );

    slide.addTable([headerRow, ...dataRows], {
        x, y, w,
        colW,
        rowH: 0.4,
        border: { pt: 0.5, color: BG.border },
    });
}

// ── Bullet helpers ────────────────────────────────────────────

/** Convert a string array into a pptxgenjs bullet text array */
function bullets(items) {
    return items.map((text, i) => ({
        text,
        options: {
            bullet: true,
            breakLine: i < items.length - 1,
        },
    }));
}

// ── Exports ───────────────────────────────────────────────────

module.exports = {
    // tokens
    FONT, COLOR, BG, GRID, COL2, SIZE,

    // slide lifecycle
    setPresentation,
    initSlide,

    // components
    addTitle,
    addSubtitle,
    addMeta,
    addCard,
    addSectionTitle,
    addCardBody,
    addStatBlock,
    addStatRow,
    addServiceItem,
    addTable,

    // helpers
    bullets,
};
