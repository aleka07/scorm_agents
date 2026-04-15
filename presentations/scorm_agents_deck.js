const pptxgen = require("pptxgenjs");
const path = require("path");

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.author = "Alikhan Amirkhan";
pres.title = "SCORM Agents — AI-Платформа для Создания Обучающих Курсов";

// ── Design tokens (pptx-style) ──────────────────────────────────────
const C = {
    navy: "1A2744",
    darkSlate: "1E293B",
    slate: "334155",
    mutedText: "64748B",
    light: "F8FAFC",
    white: "FFFFFF",
    accent: "0891B2",
    accentDark: "0E7490",
    accentSoft: "CFFAFE",
    green: "059669",
    red: "DC2626",
    cardBg: "F1F5F9",
    gridLine: "E2E8F0",
    gold: "D97706",
};

const FONT = {
    title: "Trebuchet MS",
    body: "Calibri",
};

const makeShadow = () => ({
    type: "outer", blur: 6, offset: 2, angle: 135,
    color: "000000", opacity: 0.10,
});

// ── Image paths ─────────────────────────────────────────────────────
const IMG_DIR = path.resolve(__dirname, "../iimg");
const DIAGRAM1 = path.join(IMG_DIR, "Диаграмма 1.png");
const DIAGRAM2 = path.join(IMG_DIR, "Диаграмма 2.png");
const DIAGRAM3 = path.join(IMG_DIR, "Диаграмма 3.png");
const DIAGRAM4 = path.join(IMG_DIR, "Диаграмма 4.png");

// ── Helper: content slide with standard header ──────────────────────
function makeSlide(titleText, opts = {}) {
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

    // Accent bar under title
    slide.addShape(pres.shapes.RECTANGLE, {
        x: 0.5, y: 0.8, w: 1.2, h: 0.035,
        fill: { color: C.accent },
    });

    return slide;
}

// ── Helper: card with left accent bar ───────────────────────────────
function addCard(slide, x, y, w, h, opts = {}) {
    slide.addShape(pres.shapes.RECTANGLE, {
        x, y, w, h,
        fill: { color: opts.fill || C.cardBg },
        shadow: makeShadow(),
    });
    slide.addShape(pres.shapes.RECTANGLE, {
        x, y, w: 0.07, h,
        fill: { color: opts.barColor || C.accent },
    });
}

// ── Helper: stat callout ────────────────────────────────────────────
function addStat(slide, x, y, w, value, label) {
    slide.addText(value, {
        x, y, w, h: 0.7,
        fontSize: 36, fontFace: FONT.title,
        color: C.accent, bold: true,
        align: "center", valign: "bottom", margin: 0,
    });
    slide.addText(label, {
        x, y: y + 0.65, w, h: 0.4,
        fontSize: 11, fontFace: FONT.body,
        color: C.accentDark, align: "center", margin: 0,
    });
}


// =====================================================================
// SLIDE 1: TITLE SLIDE
// =====================================================================
{
    const s = pres.addSlide();
    s.background = { color: C.navy };

    // Top accent stripe (slightly thicker)
    s.addShape(pres.shapes.RECTANGLE, {
        x: 0, y: 0, w: 10, h: 0.06,
        fill: { color: C.accent },
    });

    // Organization
    s.addText("AI-POWERED E-LEARNING PLATFORM", {
        x: 0, y: 0.7, w: 10, h: 0.4,
        fontSize: 11, fontFace: FONT.body,
        color: C.mutedText, align: "center",
        charSpacing: 3, margin: 0,
    });

    // Main title
    s.addText("SCORM Agents", {
        x: 0.5, y: 1.4, w: 9, h: 0.9,
        fontSize: 38, fontFace: FONT.title,
        color: C.white, bold: true, align: "center", margin: 0,
    });

    // Subtitle
    s.addText("Превращаем корпоративные документы\nв интерактивные обучающие курсы за минуты", {
        x: 1, y: 2.4, w: 8, h: 0.8,
        fontSize: 14, fontFace: FONT.body,
        color: C.accent, italic: true, align: "center", margin: 0,
    });

    // Accent bar center
    s.addShape(pres.shapes.RECTANGLE, {
        x: 4.3, y: 3.4, w: 1.4, h: 0.035,
        fill: { color: C.accent },
    });

    // Author info
    s.addText([
        { text: "Амирханов Алихан", options: { fontSize: 14, bold: true, breakLine: true } },
        { text: "AI Engineer", options: { fontSize: 12, color: C.mutedText, breakLine: true } },
    ], {
        x: 2, y: 3.8, w: 6, h: 0.8,
        fontFace: FONT.body, color: C.white,
        align: "center", margin: 0,
    });

    // Bottom line
    s.addText("2025", {
        x: 0, y: 5.1, w: 10, h: 0.4,
        fontSize: 11, fontFace: FONT.body,
        color: C.mutedText, align: "center", margin: 0,
    });

    s.addNotes(
        "Добрый день! Меня зовут Алихан Амирханов, я AI-инженер.\n\n" +
        "Сегодня я представлю проект SCORM Agents — AI-платформу, которая превращает " +
        "корпоративные документы в готовые интерактивные обучающие курсы за считанные минуты.\n\n" +
        "Давайте разберёмся, какую проблему мы решаем и как это работает."
    );
}


// =====================================================================
// SLIDE 2: PROBLEM & SOLUTION
// =====================================================================
{
    const s = makeSlide("Проблема и Решение");

    // ── Problem card (left) ──
    addCard(s, 0.5, 1.1, 4.3, 3.8, { barColor: C.red });

    s.addText("Проблема", {
        x: 0.8, y: 1.25, w: 3.8, h: 0.4,
        fontSize: 16, fontFace: FONT.title, color: C.red, bold: true, margin: 0,
    });

    s.addText([
        { text: "Создание обучающих курсов:", options: { bold: true, breakLine: true } },
        { text: "", options: { breakLine: true } },
        { text: "Дорого — от $5000+ за курс", options: { bullet: true, breakLine: true } },
        { text: "Долго — недели или месяцы", options: { bullet: true, breakLine: true } },
        { text: "Требует специалистов: Instructional Designers, верстальщиков", options: { bullet: true, breakLine: true } },
        { text: "Ручная верстка тестов и интерактива", options: { bullet: true, breakLine: true } },
        { text: "Языковые барьеры (RU/KZ)", options: { bullet: true } },
    ], {
        x: 0.8, y: 1.8, w: 3.7, h: 2.8,
        fontSize: 12, fontFace: FONT.body, color: C.slate, valign: "top", margin: 0,
    });

    // ── Solution card (right) ──
    addCard(s, 5.2, 1.1, 4.3, 3.8, { barColor: C.green });

    s.addText("Решение", {
        x: 5.5, y: 1.25, w: 3.8, h: 0.4,
        fontSize: 16, fontFace: FONT.title, color: C.green, bold: true, margin: 0,
    });

    s.addText([
        { text: "AI генерирует SCORM-курс:", options: { bold: true, breakLine: true } },
        { text: "", options: { breakLine: true } },
        { text: "5–20 минут вместо недель", options: { bullet: true, breakLine: true } },
        { text: "Из ваших документов (PDF, DOCX, PPTX)", options: { bullet: true, breakLine: true } },
        { text: "Автоматическая структура и тесты", options: { bullet: true, breakLine: true } },
        { text: "Поддержка русского и казахского", options: { bullet: true, breakLine: true } },
        { text: "Готовый пакет для любой LMS", options: { bullet: true } },
    ], {
        x: 5.5, y: 1.8, w: 3.7, h: 2.8,
        fontSize: 12, fontFace: FONT.body, color: C.slate, valign: "top", margin: 0,
    });

    s.addNotes(
        "Проблема: создание качественного обучающего курса — это дорого, долго и требует целую команду.\n" +
        "Instructional designer, верстальщик, тестировщик. Стоимость — от 5000 долларов, сроки — недели.\n" +
        "А для компаний в СНГ есть дополнительная проблема — мало инструментов для русского и казахского.\n\n" +
        "Наше решение: AI генерирует полный SCORM-курс из ваших документов за 5–20 минут.\n" +
        "Загружаете PDF, DOCX или PPTX — получаете готовый ZIP-пакет с уроками, тестами и трекингом.\n" +
        "Работает на русском и казахском языках. Результат совместим с любой LMS."
    );
}


// =====================================================================
// SLIDE 3: PIPELINE — built from shapes (no external diagram)
// =====================================================================
{
    const s = makeSlide("Как это работает — Pipeline");

    // Pipeline steps — 2 rows of 3
    const pipeSteps = [
        // Row 1
        { num: "1", title: "Документы", desc: "PDF, DOCX, PPTX —\nисходные материалы", color: C.accent },
        { num: "2", title: "Ingestion", desc: "Docling → chunking →\nChromaDB vectors", color: C.accentDark },
        { num: "3", title: "Architect Agent", desc: "ReAct: анализ, поиск →\nструктура курса", color: C.accent },
        // Row 2
        { num: "4", title: "Writer + Assessment", desc: "RAG-контент + тесты\n(параллельно)", color: C.accentDark },
        { num: "5", title: "SCORM Packager", desc: "Jinja2 → HTML уроки,\nтесты + manifest", color: C.accent },
        { num: "6", title: "Готовый курс", desc: "SCORM 1.2 ZIP —\nготов для LMS", color: C.green },
    ];

    const cardW = 2.6;
    const cardH = 1.65;
    const gapX = 0.3;
    const gapY = 0.45;
    const rowW = 3 * cardW + 2 * gapX;
    const rowStartX = (10 - rowW) / 2;
    const row1Y = 1.15;
    const row2Y = row1Y + cardH + gapY;

    pipeSteps.forEach((step, i) => {
        const row = i < 3 ? 0 : 1;
        const col = i < 3 ? i : i - 3;
        const x = rowStartX + col * (cardW + gapX);
        const y = row === 0 ? row1Y : row2Y;

        // Card bg
        addCard(s, x, y, cardW, cardH, { barColor: step.color });

        // Step number circle
        s.addShape(pres.shapes.OVAL, {
            x: x + 0.15, y: y + 0.15, w: 0.38, h: 0.38,
            fill: { color: step.color },
        });
        s.addText(step.num, {
            x: x + 0.15, y: y + 0.15, w: 0.38, h: 0.38,
            fontSize: 15, fontFace: FONT.title, color: C.white,
            bold: true, align: "center", valign: "middle", margin: 0,
        });

        // Title
        s.addText(step.title, {
            x: x + 0.6, y: y + 0.12, w: cardW - 0.75, h: 0.4,
            fontSize: 13, fontFace: FONT.title, color: C.darkSlate,
            bold: true, valign: "middle", margin: 0,
        });

        // Description
        s.addText(step.desc, {
            x: x + 0.2, y: y + 0.65, w: cardW - 0.4, h: 0.85,
            fontSize: 11, fontFace: FONT.body, color: C.slate,
            valign: "top", margin: 0,
        });

        // Horizontal arrow (within same row)
        if (col < 2) {
            s.addText("→", {
                x: x + cardW, y: y + 0.4, w: gapX, h: 0.5,
                fontSize: 22, fontFace: FONT.title, color: C.accent,
                align: "center", valign: "middle", margin: 0,
            });
        }
    });

    // Vertical connecting arrow between row1-right and row2-left
    const arrowX = rowStartX + 2 * (cardW + gapX) + cardW / 2; // center of 3rd card
    s.addText("↓", {
        x: arrowX - 0.2, y: row1Y + cardH, w: 0.4, h: gapY,
        fontSize: 22, fontFace: FONT.title, color: C.accent,
        align: "center", valign: "middle", margin: 0,
    });

    // Subtitle description
    s.addText("Весь pipeline от загрузки документов до готового SCORM-пакета — полностью автоматизирован", {
        x: 0.5, y: row2Y + cardH + 0.15, w: 9, h: 0.35,
        fontSize: 11, fontFace: FONT.body, color: C.mutedText,
        align: "center", italic: true, margin: 0,
    });

    s.addNotes(
        "Вот как работает наш pipeline — 6 шагов от документов до готового курса.\n\n" +
        "Шаг 1: Пользователь загружает документы — PDF, DOCX или PPTX.\n" +
        "Шаг 2: Ingestion — система обрабатывает документы через Docling, нарезает на чанки и индексирует в ChromaDB.\n" +
        "Шаг 3: Architect Agent — AI-агент исследует документы, анализирует содержание и предлагает структуру курса.\n" +
        "Шаг 4: Writer и Assessment Agent работают параллельно — один пишет контент уроков через RAG, другой генерирует тесты.\n" +
        "Шаг 5: SCORM Packager — Jinja2-шаблоны превращают контент в HTML-страницы с тестами и манифестом.\n" +
        "Шаг 6: На выходе — готовый SCORM 1.2 ZIP, который можно загрузить в любую LMS.\n\n" +
        "Весь процесс полностью автоматический — от загрузки до результата."
    );
}


// =====================================================================
// SLIDE 4: AGENT ARCHITECTURE — simplified diagram + text cards
// =====================================================================
{
    const s = makeSlide("Архитектура AI-агентов");

    // Left: simplified diagram (Diagram 5 — new simplified version)
    // Uses DIAGRAM2 for now; user will provide a new simplified version
    s.addImage({
        path: DIAGRAM2,
        x: 0.3, y: 1.0, w: 5.2, h: 4.4,
        sizing: { type: "contain", w: 5.2, h: 4.4 },
    });

    // Right: 3 agent description cards
    const agents = [
        {
            title: "Architect Agent",
            desc: "LangGraph ReAct агент. Исследует\nдокументы через поиск, предлагает\nструктуру: модули → уроки → тесты.",
            color: C.accent,
        },
        {
            title: "Writer Agent",
            desc: "3-шаговый pipeline:\n1) Multi-query генерация\n2) RAG retrieval + reranking\n3) Контент урока по контексту",
            color: C.accentDark,
        },
        {
            title: "Assessment Agent",
            desc: "Генерация MCQ / True-False /\nMatching вопросов. Guided JSON\nдля структурированного вывода.",
            color: C.green,
        },
    ];

    const agCardW = 4.0;
    const agCardH = 1.25;
    const agGap = 0.2;
    const agX = 5.7;

    agents.forEach((ag, i) => {
        const y = 1.0 + i * (agCardH + agGap);

        addCard(s, agX, y, agCardW, agCardH, { barColor: ag.color });

        s.addText(ag.title, {
            x: agX + 0.2, y: y + 0.08, w: agCardW - 0.4, h: 0.3,
            fontSize: 13, fontFace: FONT.title, color: ag.color, bold: true, margin: 0,
        });

        s.addText(ag.desc, {
            x: agX + 0.2, y: y + 0.4, w: agCardW - 0.4, h: 0.8,
            fontSize: 10.5, fontFace: FONT.body, color: C.slate, valign: "top", margin: 0,
        });
    });

    // Bottom note
    s.addText("Оркестрация: LangGraph Send API — параллельный запуск агентов по модулям", {
        x: 0.5, y: 5.1, w: 9, h: 0.3,
        fontSize: 10, fontFace: FONT.body, color: C.mutedText,
        align: "center", italic: true, margin: 0,
    });

    s.addNotes(
        "Теперь подробнее про архитектуру агентов — ядро системы.\n\n" +
        "Architect Agent — это ReAct-агент на LangGraph. Он итеративно исследует документы через инструменты поиска, " +
        "и формирует оптимальную структуру курса: модули, уроки, темы тестов.\n\n" +
        "Writer Agent — детерминистический 3-шаговый pipeline. Сначала генерирует поисковые запросы, " +
        "затем делает RAG-retrieval с reranking'ом, и на основе контекста пишет урок. " +
        "Это гарантирует фактологическую точность — контент всегда основан на исходных документах.\n\n" +
        "Assessment Agent — генерирует три типа вопросов: MCQ, True/False и Matching. " +
        "Использует Guided JSON — структурированный вывод, который гарантирует валидный формат без парсинга."
    );
}


// =====================================================================
// SLIDE 5: TECH STACK (Diagram 3)
// =====================================================================
{
    const s = makeSlide("Технологический стек");

    // Diagram image
    s.addImage({
        path: DIAGRAM3,
        x: 0.5, y: 1.0, w: 9.0, h: 4.4,
        sizing: { type: "contain", w: 9.0, h: 4.4 },
    });

    s.addNotes(
        "Наш технологический стек.\n\n" +
        "LLM: Qwen3.5-122B — основная модель для генерации контента и структуры. Хостится на собственном сервере через vLLM.\n" +
        "Embeddings: Qwen3-Embedding-8B — для векторизации документов.\n" +
        "Reranker: Qwen3-Reranker-8B — для переранжирования результатов поиска по релевантности.\n\n" +
        "Оркестрация: LangGraph — граф-based framework для координации агентов, с поддержкой параллельного выполнения.\n" +
        "Векторное хранилище: ChromaDB — для быстрого семантического поиска по документам.\n" +
        "Рендеринг: Jinja2 — шаблонизатор для генерации HTML-страниц уроков и тестов.\n" +
        "Интерфейс: Telegram Bot — простой и привычный для корпоративных пользователей.\n\n" +
        "Всё развёрнуто в Docker, с автоматическим рестартом и мониторингом."
    );
}


// =====================================================================
// SLIDE 6: TELEGRAM BOT UX
// =====================================================================
{
    const s = makeSlide("Пользовательский опыт — Telegram Bot");

    // 4 numbered steps in a row
    const steps = [
        { num: "1", title: "Загрузка\nдокументов", desc: "PDF, DOCX, PPTX\nДо 10 файлов, 20 МБ" },
        { num: "2", title: "Настройка\nпараметров", desc: "Язык, длительность,\nкол-во модулей" },
        { num: "3", title: "Утверждение\nструктуры", desc: "Просмотр, правки\n(до 3 раз)" },
        { num: "4", title: "Получение\nSCORM-пакета", desc: "ZIP-файл готов\nза 5–20 минут" },
    ];

    const stepW = 2.0;
    const gap = 0.25;
    const totalW = steps.length * stepW + (steps.length - 1) * gap;
    const startX = (10 - totalW) / 2;

    steps.forEach((step, i) => {
        const x = startX + i * (stepW + gap);
        const y = 1.3;

        // Card background
        addCard(s, x, y, stepW, 3.3);

        // Number oval
        s.addShape(pres.shapes.OVAL, {
            x: x + (stepW - 0.45) / 2, y: y + 0.2, w: 0.45, h: 0.45,
            fill: { color: C.accent },
        });
        s.addText(step.num, {
            x: x + (stepW - 0.45) / 2, y: y + 0.2, w: 0.45, h: 0.45,
            fontSize: 18, fontFace: FONT.title, color: C.white,
            bold: true, align: "center", valign: "middle", margin: 0,
        });

        // Step title
        s.addText(step.title, {
            x: x + 0.15, y: y + 0.85, w: stepW - 0.3, h: 0.8,
            fontSize: 13, fontFace: FONT.title, color: C.darkSlate,
            bold: true, align: "center", valign: "top", margin: 0,
        });

        // Step description
        s.addText(step.desc, {
            x: x + 0.15, y: y + 1.8, w: stepW - 0.3, h: 1.0,
            fontSize: 11, fontFace: FONT.body, color: C.slate,
            align: "center", valign: "top", margin: 0,
        });

        // Arrow between steps
        if (i < steps.length - 1) {
            s.addText("→", {
                x: x + stepW, y: y + 1.2, w: gap, h: 0.5,
                fontSize: 20, fontFace: FONT.title, color: C.accent,
                align: "center", valign: "middle", margin: 0,
            });
        }
    });

    // Features row at bottom
    s.addShape(pres.shapes.RECTANGLE, {
        x: 0.5, y: 4.85, w: 9, h: 0.03,
        fill: { color: C.gridLine },
    });

    s.addText([
        { text: "Команды:  ", options: { bold: true } },
        { text: "/start  /menu  /help   |   Языки: Русский, Қазақша   |   Чат с AI-ассистентом" },
    ], {
        x: 0.5, y: 4.95, w: 9, h: 0.4,
        fontSize: 10, fontFace: FONT.body, color: C.mutedText,
        align: "center", margin: 0,
    });

    s.addNotes(
        "Интерфейс пользователя — Telegram-бот. Четыре простых шага.\n\n" +
        "Шаг 1: Пользователь загружает документы — до 10 файлов, до 20 МБ каждый.\n" +
        "Шаг 2: Настраивает параметры — язык курса, желаемую длительность, количество модулей.\n" +
        "Шаг 3: Получает предложенную структуру от AI и может внести правки — до 3 итераций.\n" +
        "Шаг 4: Получает готовый SCORM-пакет в виде ZIP-файла прямо в чат.\n\n" +
        "Telegram выбран потому что он привычен для корпоративных пользователей в СНГ. " +
        "Не нужно устанавливать отдельное приложение или заходить на сайт."
    );
}


// =====================================================================
// SLIDE 7: SCORM OUTPUT
// =====================================================================
{
    const s = makeSlide("Выходной продукт — SCORM 1.2 пакет");

    // Left column: ZIP structure
    addCard(s, 0.5, 1.1, 4.5, 4.0);

    s.addText("Структура SCORM-пакета", {
        x: 0.8, y: 1.25, w: 4.0, h: 0.35,
        fontSize: 14, fontFace: FONT.title, color: C.darkSlate, bold: true, margin: 0,
    });

    s.addText([
        { text: "course.zip/", options: { fontFace: "Consolas", bold: true, breakLine: true } },
        { text: "  imsmanifest.xml", options: { fontFace: "Consolas", breakLine: true } },
        { text: "  scorm_api.js", options: { fontFace: "Consolas", breakLine: true } },
        { text: "  style.css", options: { fontFace: "Consolas", breakLine: true } },
        { text: "  lesson_1_1.html", options: { fontFace: "Consolas", breakLine: true } },
        { text: "  lesson_1_2.html", options: { fontFace: "Consolas", breakLine: true } },
        { text: "  assessment_1_1.html", options: { fontFace: "Consolas", breakLine: true } },
        { text: "  module_test_1.html", options: { fontFace: "Consolas", breakLine: true } },
        { text: "  final_test.html", options: { fontFace: "Consolas" } },
    ], {
        x: 0.8, y: 1.75, w: 4.0, h: 3.0,
        fontSize: 11, fontFace: "Consolas", color: C.slate,
        valign: "top", margin: 0,
    });

    // Right column: feature cards
    const features = [
        { title: "Premium HTML/CSS", desc: "Интерактивные уроки с адаптивным дизайном" },
        { title: "Тесты", desc: "MCQ, True/False, Matching — автопроверка в браузере" },
        { title: "SCORM 1.2 API", desc: "Трекинг прогресса (cmi.core.score.raw)" },
        { title: "LMS-совместимость", desc: "Chamilo, Moodle, TalentLMS и другие" },
    ];

    features.forEach((f, i) => {
        const fy = 1.1 + i * 1.0;
        addCard(s, 5.3, fy, 4.2, 0.85);

        s.addText(f.title, {
            x: 5.6, y: fy + 0.1, w: 3.7, h: 0.3,
            fontSize: 12, fontFace: FONT.body, color: C.accentDark, bold: true, margin: 0,
        });
        s.addText(f.desc, {
            x: 5.6, y: fy + 0.42, w: 3.7, h: 0.3,
            fontSize: 10.5, fontFace: FONT.body, color: C.slate, margin: 0,
        });
    });

    s.addNotes(
        "Что получает пользователь на выходе — полноценный SCORM 1.2 пакет.\n\n" +
        "Слева — структура ZIP-файла. Внутри: манифест imsmanifest.xml, скрипт SCORM API для трекинга, " +
        "CSS-стили, HTML-файлы уроков и тестов.\n\n" +
        "Уроки — это Premium HTML с адаптивным дизайном. Не простой текст, а красивые интерактивные страницы.\n" +
        "Тесты — три типа: MCQ с множественным выбором, True/False и Matching. Проверка идёт прямо в браузере.\n" +
        "SCORM 1.2 API обеспечивает трекинг: LMS видит прогресс, оценки, статус прохождения.\n" +
        "Пакет совместим с основными LMS: Chamilo, Moodle, TalentLMS и другими."
    );
}


// =====================================================================
// SLIDE 8: PARALLEL PROCESSING (Diagram 4)
// =====================================================================
{
    const s = makeSlide("Параллельная обработка — LangGraph");

    // Diagram image
    s.addImage({
        path: DIAGRAM4,
        x: 0.5, y: 1.0, w: 9.0, h: 4.4,
        sizing: { type: "contain", w: 9.0, h: 4.4 },
    });

    s.addNotes(
        "Ключевая оптимизация — параллельная обработка через LangGraph.\n\n" +
        "Architect Agent создаёт структуру курса. После этого каждый модуль обрабатывается в параллельном sub-graph'е.\n" +
        "Внутри каждого модуля все уроки тоже генерируются параллельно — Writer + Assessment работают одновременно.\n\n" +
        "Это позволяет сократить время генерации с 40+ минут до 5–20 минут.\n" +
        "Для финального теста вопросы собираются из Question Bank всех модулей — 20 вопросов, " +
        "отобранных по сложности и coverage."
    );
}


// =====================================================================
// SLIDE 9: METRICS & RESULTS
// =====================================================================
{
    const s = makeSlide("Результаты и метрики");

    // Top row: 4 stat callouts
    const stats = [
        { val: "5–20", label: "минут генерация" },
        { val: "10", label: "файлов макс." },
        { val: "3", label: "типа тестов" },
        { val: "2", label: "языка (RU/KZ)" },
    ];

    const statW = 2.0;
    const statGap = 0.2;
    const statsTotal = stats.length * statW + (stats.length - 1) * statGap;
    const statsStartX = (10 - statsTotal) / 2;

    stats.forEach((st, i) => {
        const x = statsStartX + i * (statW + statGap);
        addCard(s, x, 1.15, statW, 1.3);
        addStat(s, x, 1.25, statW, st.val, st.label);
    });

    // Bottom row: technology highlights
    const highlights = [
        { title: "RAG Pipeline", desc: "Multi-query retrieval + reranking.\nФактологически точный контент\nна базе исходных документов." },
        { title: "Question Bank", desc: "SQLite хранилище вопросов.\nОтбор по сложности и типу.\n10 вопросов — модуль, 20 — финал." },
        { title: "Evaluation", desc: "Golden-set тестирование.\nBaseline + metrics framework\nдля контроля качества." },
    ];

    const hlW = 2.85;
    const hlGap = 0.23;
    const hlTotal = highlights.length * hlW + (highlights.length - 1) * hlGap;
    const hlStartX = (10 - hlTotal) / 2;

    highlights.forEach((hl, i) => {
        const x = hlStartX + i * (hlW + hlGap);
        addCard(s, x, 2.85, hlW, 2.2);

        s.addText(hl.title, {
            x: x + 0.2, y: 3.0, w: hlW - 0.4, h: 0.35,
            fontSize: 13, fontFace: FONT.title, color: C.accentDark, bold: true, margin: 0,
        });

        s.addText(hl.desc, {
            x: x + 0.2, y: 3.45, w: hlW - 0.4, h: 1.4,
            fontSize: 11, fontFace: FONT.body, color: C.slate,
            valign: "top", margin: 0,
        });
    });

    s.addNotes(
        "Ключевые метрики и результаты.\n\n" +
        "5–20 минут — время генерации полного курса. Зависит от объёма документов и количества модулей.\n" +
        "До 10 файлов одновременно. 3 типа тестов. 2 языка — русский и казахский.\n\n" +
        "RAG Pipeline — обеспечивает фактологическую точность. Контент не галлюцинируется, " +
        "а извлекается из исходных документов через multi-query retrieval и reranking.\n\n" +
        "Question Bank — SQLite хранилище, куда Assessment Agent сохраняет все сгенерированные вопросы. " +
        "При формировании модульных и финальных тестов вопросы отбираются по сложности и типу.\n\n" +
        "Evaluation — у нас есть golden-set для бенчмарков. Это позволяет отслеживать качество при изменениях."
    );
}


// =====================================================================
// SLIDE 10: CONCLUSION / CONTACTS
// =====================================================================
{
    const s = pres.addSlide();
    s.background = { color: C.navy };

    // Top accent stripe
    s.addShape(pres.shapes.RECTANGLE, {
        x: 0, y: 0, w: 10, h: 0.06,
        fill: { color: C.accent },
    });

    // Thank you text
    s.addText("Спасибо за внимание!", {
        x: 0.5, y: 1.0, w: 9, h: 0.8,
        fontSize: 38, fontFace: FONT.title, color: C.white,
        bold: true, align: "center", margin: 0,
    });

    // Subtitle
    s.addText("SCORM Agents — от документов к обучению", {
        x: 1, y: 1.9, w: 8, h: 0.5,
        fontSize: 16, fontFace: FONT.body, color: C.accent,
        italic: true, align: "center", margin: 0,
    });

    // Contact card
    s.addShape(pres.shapes.RECTANGLE, {
        x: 2.5, y: 2.8, w: 5, h: 1.8,
        fill: { color: C.darkSlate },
        shadow: makeShadow(),
    });

    s.addText([
        { text: "Контакты", options: { fontSize: 14, bold: true, color: C.accent, breakLine: true } },
        { text: "", options: { fontSize: 6, breakLine: true } },
        { text: "Telegram: @alikhan_amirkhan", options: { fontSize: 13, breakLine: true } },
        { text: "Проект: github.com/scorm-agents", options: { fontSize: 13, breakLine: true } },
    ], {
        x: 2.7, y: 2.95, w: 4.6, h: 1.5,
        fontFace: FONT.body, color: C.white,
        align: "center", valign: "top", margin: 0,
    });

    // Roadmap items at bottom
    s.addText("Планы: SCORM 2004  •  xAPI  •  Новые языки  •  Корпоративные интеграции", {
        x: 0.5, y: 5.0, w: 9, h: 0.4,
        fontSize: 10, fontFace: FONT.body, color: C.mutedText,
        align: "center", margin: 0,
    });

    s.addNotes(
        "Спасибо за внимание!\n\n" +
        "В планах развития:\n" +
        "• SCORM 2004 — более современный стандарт с улучшенной навигацией.\n" +
        "• xAPI — для аналитики обучения нового поколения.\n" +
        "• Новые языки — английский, турецкий и другие.\n" +
        "• Корпоративные интеграции — API для встраивания в HR-системы.\n\n" +
        "Готов ответить на ваши вопросы!"
    );
}


// ── Save ─────────────────────────────────────────────────────────────
const outPath = path.resolve(__dirname, "SCORM_Agents_Presentation.pptx");
pres.writeFile({ fileName: outPath })
    .then(() => console.log(`✅ Saved: ${outPath}`))
    .catch(err => console.error("❌ Error:", err));
