**В КазНУ создали Telegram-бота, который превращает PDF в готовые учебные курсы за 5 минут**

Лаборатория DigitalEgiz при факультете информационных технологий и искусственного интеллекта Казахского национального университета имени аль-Фараби выпустила **@digitalegiz\_lms\_bot** — Telegram-бота для автоматической генерации интерактивных учебных курсов из PDF-документов. Преподаватель загружает файлы прямо в чат, задаёт длительность курса и количество модулей, а через 5 минут получает готовый пакет для развёртывания в учебной платформе Chamilo. Также доступен корпоративный бот **@Scorm\_llm\_bot** для внутренних нужд КазНУ (требует авторизации через университетскую почту).

Бот работает на собственном оборудовании лаборатории — языковая модель Qwen3.5-122B и вся обработка данных остаются внутри университетской сети. Это исключает утечку конфиденциальных корпоративных и учебных материалов.

**Как устроен конвейер**

Внутри бота работают четыре специализированных ИИ-агента:

- **Architect** анализирует загруженные документы, извлекает оглавление и образовательный профиль (целевая аудитория, ключевые компетенции, навыки), затем проектирует структуру курса: модули, уроки, учебные цели.
- **Writer** генерирует содержание каждого урока. Система находит в документе релевантные фрагменты, ранжирует их и передаёт языковой модели для генерации текста. На каждый урок уходит ровно два обращения к модели.
- **Assessment** создаёт тестовые задания (выбор из вариантов, верно/неверно, сопоставление) на основе сгенерированного урока — вопросы проверяют то, чему урок учит, а не случайные фрагменты исходного документа.
- **SCORM Packager** оборачивает контент в веб-страницы, формирует служебные файлы курса и собирает итоговый архив.

Все уроки генерируются параллельно — 11 уроков за ~5 минут.

**Чем отличается от прямого использования ChatGPT**

Прямая генерация текста через языковую модель приводит к «галлюцинациям» — модель придумывает факты, которых нет в исходном документе. Бот решает эту проблему иначе: перед генерацией каждого урока система находит в документе конкретные фрагменты, на которых потом строится текст. Модель видит, откуда взят каждый источник.

Дополнительный контроль качества:
- При индексации документа ИИ-классификатор отсеивает библиографию, списки литературы и нерелевантные разделы — они не попадают в поиск.
- PDF обрабатывается с распознаванием формул, OCR и сохранением структуры документа (заголовки, главы, подразделы).
- При курсе из нескольких документов Writer берёт материал только из нужного источника, не смешивая темы.

**Интеграция с учебной платформой**

Стандартная упаковка тестов в SCORM-пакет лишает преподавателя детальной аналитики: платформа видит только итоговый балл. Разработчики применили гибридный подход: обучающие экраны загружаются как SCORM-пакет, а финальный тест создаётся напрямую в модуле упражнений Chamilo через автоматизированный интерфейс. Преподаватель получает поответную аналитику, статистику по каждому вопросу и полный набор инструментов оценивания.

«Бот открыт для разработчиков образовательного контента по всему миру. Загрузите документ — на выходе получите готовый курс на русском, казахском или английском языке. Это работает для академических лекций, корпоративных тренингов и инструктажей по технике безопасности», — отмечает Гульшат Амирханова, руководитель проекта BR24992975, ассистент профессора кафедры Искусственного интеллекта и Big Data.

Попробовать: [t.me/digitalegiz\_lms\_bot](https://t.me/digitalegiz_lms_bot)

---

**KazNU Built a Telegram Bot That Converts PDFs Into Ready-Made Courses in 5 Minutes**

The DigitalEgiz Laboratory at the Faculty of Information Technology and Artificial Intelligence of Al-Farabi Kazakh National University has released **@digitalegiz\_lms\_bot**, a Telegram bot that generates interactive educational courses from PDF documents. An instructor uploads files to the chat, sets the course duration and number of modules, and receives a ready-to-deploy package for the Chamilo learning platform within 5 minutes.

A corporate bot **@Scorm\_llm\_bot** is also available for KazNU's internal use (requires university email authorization).

The bot runs on the laboratory's own hardware. The Qwen3.5-122B language model and all data processing stay within the university network, preventing leaks of confidential corporate and educational materials.

**How the Pipeline Works**

Four specialized AI agents work inside the bot:

- **Architect** analyzes uploaded documents, extracts the table of contents and an educational profile (target audience, core competencies, skills), then designs the course structure: modules, lessons, learning objectives.
- **Writer** generates lesson content. The system locates relevant fragments in the document, ranks them, and feeds them to the language model for text generation. Each lesson requires exactly two model calls.
- **Assessment** creates test items (multiple choice, true/false, matching) based on the generated lesson. Questions test what the lesson teaches, not random fragments from the source document.
- **SCORM Packager** wraps content into web pages, generates course service files, and assembles the final archive.

All lessons are generated in parallel — 11 lessons in ~5 minutes.

**How It Differs from Using ChatGPT Directly**

Direct text generation through a language model produces hallucinations — the model fabricates facts absent from the source document. The bot takes a different approach: before generating each lesson, the system locates specific document fragments that ground the text. The model sees the origin of every source.

Additional quality controls:
- An AI classifier filters out bibliographies, reference lists, and irrelevant sections at indexing time — they never enter the search.
- PDFs are processed with formula recognition, OCR, and document structure preservation (headings, chapters, subsections).
- For multi-document courses, the Writer pulls material only from the relevant source, keeping topics separate.

**Learning Platform Integration**

Standard test packaging into SCORM strips instructors of detailed analytics: the platform sees only the final score. The developers adopted a hybrid approach: learning screens are uploaded as a SCORM package, while the final test is created directly in the Chamilo exercises module through an automated interface. Instructors get per-answer analytics, per-question statistics, and a full assessment toolkit.

"The bot is open to educational content developers worldwide. Upload a document and receive a finished course in Russian, Kazakh, or English. This works for academic lectures, corporate training, and safety briefings," notes Gulshat Amirkhanova, Head of Project BR24992975 and Assistant Professor at the Department of Artificial Intelligence and Big Data.

Try it: [t.me/digitalegiz\_lms\_bot](https://t.me/digitalegiz_lms_bot)

---

**ҚазҰУ PDF файлдарды 5 минутта дайын оқу курстарына айналдыратын Telegram-бот жасады**

Әл-Фараби атындағы ҚазҰУ-дың Ақпараттық технологиялар және жасанды интеллект факультеті жанындағы DigitalEgiz зертханасы **@digitalegiz\_lms\_bot** — PDF құжаттардан интерактивті оқу курстарын автоматты түрде генерациялайтын Telegram-ботын шығарды. Оқытушы файлдарды тікелей чатқа жүктейді, курстың ұзақтығы мен модульдер санын белгілейді, ал 5 минуттан кейін Chamilo оқу платформасына орнатуға дайын пакетті алады.

Сонымен қатар ҚазҰУ-дың ішкі қажеттіліктері үшін корпоративтік бот **@Scorm\_llm\_bot** қолжетімді (университеттік пошта арқылы авторизацияны қажет етеді).

Бот зертхананың жеке жабдығында жұмыс істейді. Qwen3.5-122B тілдік моделі және барлық деректерді өңдеу университеттің ішкі желісінде қалады, бұл құпия корпоративтік және оқу материалдарының сыртқа шығуын болдырмайды.

**Конвейер қалай жұмыс істейді**

Боттың ішінде төрт мамандандырылған ЖИ-агент жұмыс істейді:

- **Architect** жүктелген құжаттарды талдайды, мазмұн кестесі мен білім беру профилін (мақсатты аудитория, негізгі құзыреттіліктер, дағдылар) шығарады, содан кейін курс құрылымын жобалайды: модульдер, сабақтар, оқу мақсаттары.
- **Writer** әр сабақтың мазмұнын генерациялайды. Жүйе құжаттан тиісті бөліктерді табады, оларды рейтингтейді және мәтін генерациялау үшін тілдік модельге береді. Әр сабаққа дәл екі модельге жүгіну кетеді.
- **Assessment** генерацияланған сабақ негізінде тест тапсырмаларын (нұсқадан таңдау, дұрыс/бұрыс, сәйкестендіру) жасайды. Сұрақтар сабақтың нені үйрететінін тексереді, бастапқы құжаттың кездейсоқ бөліктерін емес.
- **SCORM Packager** контентті веб-беттерге орайды, курстың қызметтік файлдарын қалыптастырады және қорытынды мұрағатты жинайды.

Барлық сабақтар параллель генерацияланады — 11 сабақ ~5 минутта.

**ChatGPT-ді тікелей пайдаланудан қандай айырмашылығы бар**

Тілдік модель арқылы мәтінді тікелей генерациялау «галлюцинацияларға» алып келеді — модель бастапқы құжатта жоқ фактілерді ойлап табады. Бот бұл мәселені басқаша шешеді: әр сабақ генерациялау алдында жүйе құжаттан мәтінді негіздейтін нақты бөліктерді табады. Модель әр дереккөздің қайдан алынғанын көреді.

Қосымша сапа бақылауы:
- Индекстеу кезінде ЖИ-классификатор библиографияларды, әдебиеттер тізімдерін және маңызсыз бөлімдерді сүзгілейді — олар іздеуге түспейді.
- PDF формулаларды тану, OCR және құжат құрылымын сақтау (тақырыптар, тараулар, бөлімшелер) арқылы өңделеді.
- Бірнеше құжаттан жасалған курстарда Writer материалды тек тиісті дереккөзден алады, тақырыптарды араластырмайды.

**Оқу платформасымен біріктіру**

Тесттерді SCORM-пакетке стандартты орау оқытушыны егжей-тегжейлі аналитикадан айырады: платформа тек қорытынды баллды көреді. Әзірлеушілер гибридті тәсілді қолданды: оқыту экрандары SCORM-пакет ретінде жүктеледі, ал қорытынды тест Chamilo жаттығулар модулінде автоматтандырылған интерфейс арқылы тікелей жасалады. Оқытушы жауап бойынша аналитиканы, әр сұрақ бойынша статистиканы және бағалау құралдарының толық жиынтығын алады.

«Бот бүкіл әлем бойынша білім беру контентін әзірлеушілер үшін ашық. Құжатты жүктеңіз — орыс, қазақ немесе ағылшын тілінде дайын курс алыңыз. Бұл академиялық лекциялар, корпоративтік тренингтер және еңбек қауіпсіздігі бойынша нұсқаулықтар үшін жұмыс істейді», — деп атап өтті BR24992975 жобасының жетекшісі, Жасанды интеллект және Big Data кафедрасының ассистент-профессоры Гульшат Амирханова.

Қолданып көру: [t.me/digitalegiz\_lms\_bot](https://t.me/digitalegiz_lms_bot)
