"""Збирає звіти ЛР1 і ЛР2 у Word: submissions/labNN/Звіт_ЛР0N.docx"""
import json
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
FONT = "Times New Roman"
BLANK = "____________________"


def commit(ref="HEAD"):
    return subprocess.run(["git", "rev-parse", "--short", f"{ref}^{{commit}}"], cwd=ROOT, capture_output=True,
                          text=True).stdout.strip()


# ---------- базові стилі ----------

def new_doc() -> Document:
    d = Document()
    s = d.sections[0]
    s.page_height, s.page_width = Cm(29.7), Cm(21)
    s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(3), Cm(1.5), Cm(2), Cm(2)
    st = d.styles["Normal"]
    st.font.name, st.font.size = FONT, Pt(14)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.line_spacing = 1.15
    for lvl, size in ((1, 16), (2, 14)):
        h = d.styles[f"Heading {lvl}"]
        h.font.name, h.font.size, h.font.bold = FONT, Pt(size), True
        h.font.color.rgb = RGBColor(0, 0, 0)
        h.element.rPr.rFonts.set(qn("w:asciiTheme"), FONT) if False else None
        rf = h.element.rPr.find(qn("w:rFonts"))
        for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(k), FONT)
        for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(k)) is not None:
                del rf.attrib[qn(k)]
        h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(12), Pt(6)
        h.paragraph_format.keep_with_next = True
    # нумерація сторінок у нижньому колонтитулі
    p = s.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        r = p.add_run()
        if tag:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        r._r.append(el)
    s.different_first_page_header_footer = True
    return d


def para(d, text="", bold=False, align=None, size=None, indent=True, italic=False, after=0):
    p = d.add_paragraph()
    if indent and align is None:
        p.paragraph_format.first_line_indent = Cm(1.25)
    if align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "r":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    elif align is None:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(after)
    add_runs(p, text, bold=bold, size=size, italic=italic)
    return p


def add_runs(p, text, bold=False, size=None, italic=False):
    """`код` -> моноширинний; ____ -> жовтий маркер (поле для заповнення)."""
    parts = text.split("`")
    for i, part in enumerate(parts):
        if not part:
            continue
        for j, chunk in enumerate(part.split("§")):
            if not chunk:
                continue
            r = p.add_run(chunk)
            r.bold, r.italic = bold, italic
            if size:
                r.font.size = Pt(size)
            if i % 2:
                r.font.name = "Consolas"; r.font.size = Pt((size or 14) - 2)
            if "____" in chunk:
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def bullets(d, items, size=None):
    for it in items:
        p = d.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_runs(p, it, size=size)


def code(d, text, size=9):
    for line in text.splitlines() or [""]:
        p = d.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line or " "); r.font.name = "Consolas"; r.font.size = Pt(size)
        shade(p)


def shade(p, color="F1F3F4"):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color); pPr.append(shd)


def cell_shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color); tcPr.append(shd)


def table(d, header, rows, widths_cm, size=10, caption=None):
    if caption:
        para(d, caption, align="r", size=12, italic=True).paragraph_format.keep_with_next = True
    t = d.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for row_cells, values, is_head in [(t.rows[0].cells, header, True)] + [(None, r, False) for r in rows]:
        cells = row_cells or t.add_row().cells
        for c, v, w in zip(cells, values, widths_cm):
            c.width = Cm(w)
            p = c.paragraphs[0]; p.paragraph_format.line_spacing = 1.0
            add_runs(p, str(v), bold=is_head, size=size)
            if is_head:
                cell_shade(c, "D9E2F3")
    keep_together = len(rows) <= 8
    for i, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true")
        trPr.append(cs)
        if keep_together and i < len(t.rows) - 1:
            for c in row.cells:
                for cp in c.paragraphs:
                    cp.paragraph_format.keep_with_next = True
    # заголовок таблиці повторюється на кожній сторінці
    trPr = t.rows[0]._tr.get_or_add_trPr(); h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true")
    trPr.append(h)
    d.add_paragraph()
    return t


def title_page(d, n, topic, student=None, group=None):
    for line in ("МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ", "НАЦІОНАЛЬНИЙ УНІВЕРСИТЕТ «ЛЬВІВСЬКА ПОЛІТЕХНІКА»",
                 "Інститут поліграфії та медійних технологій",
                 "Кафедра комп’ютерних технологій у видавничо-поліграфічних процесах"):
        para(d, line, align="c")
    for _ in range(5):
        d.add_paragraph()
    para(d, "ЗВІТ", bold=True, align="c", size=18)
    para(d, f"з лабораторної роботи № {n}", align="c")
    para(d, f"«{topic}»", bold=True, align="c")
    para(d, "з дисципліни «Розробка програмних інтерфейсів» (В 2.2)", align="c")
    for _ in range(5):
        d.add_paragraph()
    who = (f"Виконав: студент групи {group}", student) if student else ("Виконав(ла): студент(ка) групи ________", BLANK)
    for line in (*who, "",
                 "Перевірив: асистент кафедри, д-р філософії", "Карпин Р."):
        p = para(d, line, align="r")
    for _ in range(4):
        d.add_paragraph()
    para(d, "Львів — 2026", align="c")
    d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def short_headers(h: dict) -> str:
    keep = [k for k in h if k.lower() in ("content-type", "accept", "x-api-key", "idempotency-key", "if-match",
                                           "if-none-match", "location", "etag", "allow")]
    return "; ".join(f"{k}: {h[k]}" for k in keep) or "—"


def short_body(b) -> str:
    if b in ("", None):
        return "(без тіла)"
    if isinstance(b, list):
        return f"масив [{len(b)}]: " + ", ".join(str(x.get("toStatus") or x.get("id", "")) for x in b[:4])
    keys = ["id", "status", "quantity", "code", "title", "detail", "allowed", "nextCursor"]
    parts = []
    for k in keys:
        if k in b and b[k] is not None:
            parts.append(f'{k}: {json.dumps(b[k], ensure_ascii=False)}')
    if "items" in b:
        parts.insert(0, f"items[{len(b['items'])}]")
    if "errors" in b:
        parts.append("errors: " + b["errors"][0]["loc"][-1] + " — " + b["errors"][0]["msg"])
    return "; ".join(parts)


CONCLUSION = {
    1: "GET — безпечний метод, лише читає",
    2: "201 + Location: створено ресурс; status=draft — стан замовлення, не HTTP",
    3: "той самий Idempotency-Key — 200 і той самий id, дубліката немає",
    4: "ETag — валідатор версії для кешу й умовних змін",
    5: "304 без тіла: картка не змінилась, клієнт бере свою копію",
    6: "If-Match збігся — зміна збережена, версія зросла",
    7: "412: передумова не виконана, тираж не перезаписано",
    8: "зміна стану через ресурс transitions, а не PATCH status",
    9: "409 + allowed: перехід суперечить автомату станів",
    10: "422 problem+json: порушено правило поля quantity > 0",
    11: "401: немає облікових даних",
    12: "404: ресурсу не існує",
    13: "405 + Allow: метод не підтримується для ресурсу",
    14: "кілька status = АБО; nextCursor для наступної сторінки",
}


# ---------- ЛР1 ----------

def lab01():
    obs = json.loads((ROOT / "submissions/lab01/observations.json").read_text(encoding="utf-8"))
    d = new_doc()
    import os  # ПІБ і група передаються лише через середовище на момент збірки, у код не записуються
    title_page(d, 1, "Дослідження HTTP API", os.getenv("STUDENT_NAME"), os.getenv("STUDENT_GROUP"))

    d.add_heading("1. Мета роботи", 1)
    para(d, "Налаштувати Git і клієнт HTTP; виконати різні запити до власного демонстраційного сервісу "
            "поліграфічних замовлень; для кожного запиту зафіксувати метод, URI, заголовки, код і тіло "
            "відповіді; дослідити структуровані відповіді про помилки.")

    d.add_heading("2. Середовище та об’єкт дослідження", 1)
    table(d, ["Компонент", "Значення"], [
        ["ОС", "Windows 11 Pro"], ["Мова / середовище", "Python 3.13, PyCharm"],
        ["Сервіс", "FastAPI + Uvicorn, SQLite; `http://127.0.0.1:8000`"],
        ["Клієнт HTTP", "httpx (скрипт `tools/run_lab01.py`) і HTTP Client PyCharm (`http/lab01.http`)"],
        ["Система контролю версій", f"Git 2.53, гілка `main`, коміт `{commit()}`, тег `lab01`"],
        ["Дані", "лише вигадані; тестові ключі доступу"],
    ], [5, 11])
    para(d, "Демо-сервіс моделює навчальну друкарню: клієнт створює замовлення (стан `draft`), менеджер "
            "підтверджує, оператор запускає друк. Сервер сам перевіряє правила, присвоює ідентифікатор і "
            "веде історію переходів. Помилки повертаються у форматі Problem Details (RFC 9457).")

    d.add_heading("3. Хід роботи", 1)
    d.add_heading("3.1. Налаштування Git", 2)
    code(d, "git config --global user.name \"<ім'я>\"\ngit config --global user.email \"<пошта>\"\n"
            "git init -b main\ngit add -A\ngit commit -m \"Каркас сервісу ...\"\ngit tag lab01\n"
            f"git log --oneline   ->  {commit()} Каркас сервісу поліграфічних замовлень ...")
    d.add_heading("3.2. Запуск сервісу і виконання запитів", 2)
    code(d, ".venv\\Scripts\\Activate.ps1\nuvicorn app.main:app --reload      # сервіс на :8000\n"
            "python tools/run_lab01.py            # 14 запитів, журнал -> submissions/lab01/")
    para(d, "Колекцію запитів збережено у файлі `http/lab01.http` (запуск у PyCharm кнопкою біля `###`). "
            "Повний журнал із тілами відповідей — `observations.md` / `observations.json` в архіві.")

    d.add_heading("4. Таблиця спостережень", 1)
    rows = [[o["n"], f'{o["method"]} {o["uri"]}', short_headers(o["requestHeaders"]),
             f'{o["status"]} {o["reason"]}', short_headers(o["responseHeaders"]) + " | " + short_body(o["responseBody"]),
             CONCLUSION.get(o["n"], "")] for o in obs]
    table(d, ["№", "Метод і URI", "Заголовки запиту", "Код", "Відповідь: заголовки | тіло", "Висновок"],
          rows, [0.7, 3.0, 3.4, 1.7, 4.6, 3.1], size=8, caption="Таблиця 4.1 — Спостереження HTTP-обміну")

    d.add_heading("5. Приклади помилок", 1)
    for n in (9, 10):
        o = next(x for x in obs if x["n"] == n)
        para(d, f"Приклад {n}: {o['title'].lower()}.", indent=False)
        req = f'{o["method"]} {o["uri"]} HTTP/1.1\n' + "\n".join(f"{k}: {v}" for k, v in o["requestHeaders"].items())
        if o["requestBody"]:
            req += "\n\n" + json.dumps(o["requestBody"], ensure_ascii=False)
        resp = f'HTTP/1.1 {o["status"]} {o["reason"]}\n' + "\n".join(
            f"{k}: {v}" for k, v in o["responseHeaders"].items() if k != "x-request-id")
        resp += "\n\n" + json.dumps(o["responseBody"], ensure_ascii=False, indent=2)
        code(d, req + "\n\n" + resp)
        d.add_paragraph()
    para(d, "Клієнт розрізняє успіх і помилку за HTTP-кодом і типом вмісту `application/problem+json`, а "
            "рішення приймає за стабільним полем `code` / `type`, а не за перекладеним текстом `detail`. "
            "Внутрішні деталі (стек, SQL, конфігурація) клієнту не передаються.")

    d.add_heading("6. Самостійна робота: три потоки поліграфічного замовлення", 1)
    table(d, ["Потік", "Вхідні дані", "Результат", "Умова відмови"], [
        ["Клієнт → сервіс замовлень", "формат, наклад, вид паперу, назва роботи",
         "картка з `id` і станом `draft`; 201 + Location", "наклад ≤ 0 або невідомий папір → 422"],
        ["Сервіс → робоче місце оператора", "лише підтверджені (`confirmed`) замовлення, без контактів клієнта",
         "перелік завдань для друку", "спроба запустити `draft` у друк → 409 STATE_CONFLICT"],
        ["Симулятор обладнання → сервіс", "`eventId`, `jobId`, `orderId`, `printedQuantity`",
         "перехід `printing → ready`, фіксується фактичний наклад", "повтор того самого `eventId` — стан не змінюється"],
    ], [3.4, 4.3, 4.3, 4.5])

    d.add_heading("7. Висновки", 1)
    bullets(d, [
        "Виконано 14 запитів чотирма методами (GET, POST, PATCH, PUT), зокрема умовні запити з ETag; отримано коди "
        "200, 201, 304, 401, 404, 405, 409, 412, 422.",
        "Код HTTP описує результат обміну, а поле `status` у JSON — стан замовлення; 201 не означає, що "
        "замовлення готове до друку.",
        "GET безпечний; POST не ідемпотентний, але повтор із тим самим `Idempotency-Key` не створив дубліката.",
        "ETag + If-None-Match заощаджує трафік (304), ETag + If-Match захищає від втрати паралельних змін (412).",
        "Помилки структуровані (RFC 9457), тож клієнт може автоматично відрізнити помилку вводу (422), "
        "конфлікт стану (409) і відсутність доступу (401).",
    ])

    d.add_heading("8. Посилання на код", 1)
    table(d, ["Що", "Посилання"], [
        ["Репозиторій", "https://github.com/warcollector/lab1"],
        ["Стан для ЛР1 (тег `lab01`)", "https://github.com/warcollector/lab1/tree/lab01"],
        ["Колекція запитів", "https://github.com/warcollector/lab1/blob/lab01/http/lab01.http"],
        ["Маршрути API", "https://github.com/warcollector/lab1/blob/lab01/app/main.py"],
        ["Коміт", f"`{commit()}` (гілка `main`)"],
    ], [5, 11])

    d.add_heading("9. Коротке пояснення для захисту", 1)
    bullets(d, [
        "Метод і код. GET лише читає (безпечний). POST створює ресурс, відповідь 201 + `Location`. "
        "Код HTTP описує результат обміну, а `status: draft` у тілі — стан замовлення; це різні речі.",
        "Ідемпотентність. POST сам по собі не ідемпотентний. Тому після тайм-ауту клієнт повторює запит "
        "з тим самим `Idempotency-Key`: сервер повертає вже створене замовлення (200), дубліката немає. "
        "Той самий ключ з іншим тілом дає 409.",
        "ETag. Це версія представлення. `If-None-Match` → 304 без тіла (економія трафіку); "
        "`If-Match` → 412, якщо хтось змінив запис раніше, тож паралельні зміни не затирають одна одну.",
        "Помилки. Формат `application/problem+json` (RFC 9457): клієнт дивиться на код і поле `code`, "
        "а не на текст. 401 — немає ключа, 404 — немає ресурсу, 405 — метод не дозволено (+ `Allow`), "
        "409 — конфлікт стану, 422 — невалідні дані.",
        "Чому вся логіка на сервері. Перевірки в інтерфейсі не захищають правил: інший клієнт може "
        "надіслати той самий запит. Тому і валідацію, і автомат станів перевіряє сервер.",
        "Git. Репозиторій містить код, тести (34 перевірки) і колекцію запитів; тег `lab01` фіксує "
        "стан, з якого зроблено ці спостереження.",
    ], size=13)

    d.add_heading("10. Склад архіву", 1)
    bullets(d, ["`repo.zip` — репозиторій Git (з історією `.git`), коміт " + commit(),
                "`lab01.http` — експорт колекції запитів", "`observations.md`, `observations.json` — повний журнал",
                "цей звіт"], size=12)
    out = ROOT / "submissions/lab01/Звіт_ЛР01_фінал.docx"
    d.save(out); return out


# ---------- ЛР2 ----------

def lab02():
    d = new_doc()
    import os  # ПІБ і група передаються лише через середовище на момент збірки, у код не записуються
    title_page(d, 2, "Проєктування API поліграфічних замовлень", os.getenv("STUDENT_NAME"), os.getenv("STUDENT_GROUP"))

    d.add_heading("1. Мета роботи", 1)
    para(d, "Визначити ресурси, поля, обов’язковість і допустимі переходи станів замовлення; описати контракт "
            "у форматі OpenAPI 3.1 (YAML) з операціями створення, перегляду та зміни стану; навести приклади "
            "успішних відповідей і помилок; перевірити специфікацію на коректність і читабельність.")

    d.add_heading("2. Ресурси", 1)
    table(d, ["Ресурс", "URI", "Операції", "Чому окремий ресурс"], [
        ["Колекція замовлень", "`/orders`", "POST, GET", "створення і список із фільтром"],
        ["Замовлення", "`/orders/{orderId}`", "GET", "картка має стабільний id `ord_NNN`, що не залежить від номера для людей"],
        ["Переходи стану", "`/orders/{orderId}/transitions`", "POST", "зміна стану з історією (хто, коли, чому) і правилами; не довільне присвоєння status"],
        ["Довідник паперу", "`/paper-grades`", "GET", "чинний перелік матеріалів змінюється окремо від контракту"],
    ], [3.3, 4.3, 2.0, 6.9])

    d.add_heading("3. Поля замовлення", 1)
    table(d, ["Поле", "Тип / межі", "Хто задає", "Обов’язк.", "Правило"], [
        ["id", "string `ord_NNN`", "сервер", "—", "незмінний, readOnly"],
        ["jobName", "string 1..200", "клієнт", "так", "не унікальне"],
        ["customer", "string 2..100", "клієнт", "так", ""],
        ["format", "enum A3 / A4 / A5", "клієнт", "так", "widthMm, heightMm (мм) обчислює сервер"],
        ["paperGradeId", "string", "клієнт", "так", "є в довіднику і доступний — бізнес-правило"],
        ["quantity", "integer 1..100000", "клієнт", "так", "запланований наклад; змінюється лише в draft"],
        ["printedQuantity", "integer ≥ 0 | null", "оператор", "—", "фактичний наклад, задається при переході в ready"],
        ["note", "string ≤ 500 | null", "клієнт", "ні", "у PATCH: поле відсутнє — без змін, null — очистити"],
        ["status, version, createdAt, updatedAt", "—", "сервер", "—", "readOnly"],
        ["allowedTransitions", "масив станів", "сервер", "—", "підказка клієнту, які дії доступні зараз"],
    ], [3.4, 3.4, 2.1, 1.7, 5.9])
    para(d, "Синтаксична валідація (тип, межі, невідомі поля — `additionalProperties: false`) виконується за "
            "схемою і дає 422. Бізнес-правила (матеріал недоступний, редагування не в draft) перевіряє сервіс "
            "і повертає 422 / 409 зі стабільним полем `code`.")

    d.add_heading("4. Діаграма станів", 1)
    d.add_picture(str(ROOT / "submissions/lab02/state-diagram.png"), width=Cm(16.5))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    para(d, "Рисунок 4.1 — Скінченний автомат стану замовлення", align="c", size=12, italic=True, after=6)
    table(d, ["Перехід", "Хто ініціює", "Умова", "Що записується в історію"], [
        ["draft → confirmed", "manager", "матеріал доступний", "from, to, час, менеджер"],
        ["draft → cancelled", "client (власник), manager", "—", "+ причина (reason)"],
        ["confirmed → printing", "operator", "замовлення підтверджене", "from, to, час, оператор"],
        ["confirmed → cancelled", "client, manager", "друк ще не почався", "+ причина"],
        ["printing → ready", "operator / webhook обладнання", "передано printedQuantity", "+ фактичний наклад"],
    ], [3.6, 3.8, 4.0, 5.1], caption="Таблиця 4.1 — Дозволені переходи")
    para(d, "Недопустимі переходи (сервер відповідає 409 STATE_CONFLICT із переліком `allowed`): "
            "`draft → ready` — оминає підтвердження і друк; `printing → cancelled` — папір уже витрачено; "
            "з `ready` і `cancelled` переходів немає. Скасування — це перехід у стан `cancelled` зі збереженням "
            "історії, а не DELETE.")

    d.add_heading("5. Специфікація OpenAPI", 1)
    para(d, "Файл `openapi-lab02.yaml` (OpenAPI 3.1.0). Операції:")
    table(d, ["operationId", "Метод і шлях", "Успіх", "Помилки"], [
        ["createOrder", "POST /orders", "201 + Location, ETag; 200 при повторі з Idempotency-Key", "401, 409, 422"],
        ["listOrders", "GET /orders?status&limit&cursor", "200 (сторінка, nextCursor)", "401, 422"],
        ["getOrder", "GET /orders/{orderId}", "200 + ETag; 304 з If-None-Match", "401, 404"],
        ["changeOrderStatus", "POST /orders/{orderId}/transitions", "201", "403, 404, 409, 412"],
    ], [3.3, 5.0, 5.0, 3.2])
    para(d, "Перевірка: `openapi-spec-validator docs/openapi-lab02.yaml` — специфікація валідна. Читабельність "
            "перевірено в Swagger UI (`/docs`): кожна операція має опис, приклад запиту, приклади успіху й помилок; "
            "таблиця переходів наведена в описі `changeOrderStatus`.")
    para(d, "Фрагмент схеми JSON для створення замовлення:", indent=False)
    code(d, """OrderCreate:
  type: object
  additionalProperties: false
  required: [jobName, customer, format, paperGradeId, quantity]
  properties:
    jobName:      { type: string, minLength: 1, maxLength: 200 }
    customer:     { type: string, minLength: 2, maxLength: 100 }
    format:       { type: string, enum: [A3, A4, A5] }
    paperGradeId: { type: string }
    quantity:     { type: integer, minimum: 1, maximum: 100000 }
    note:         { type: [string, 'null'], maxLength: 500 }""")
    d.add_paragraph()
    para(d, "Приклад помилки недопустимого переходу (409):", indent=False)
    code(d, """HTTP/1.1 409 Conflict
Content-Type: application/problem+json

{ "type": "/problems/state-conflict", "title": "Недопустимий перехід",
  "status": 409, "detail": "draft → ready", "code": "STATE_CONFLICT",
  "currentStatus": "draft", "allowed": ["cancelled", "confirmed"] }""")
    d.add_paragraph()
    para(d, "Приклад фільтрації: `GET /orders?status=confirmed&status=printing&limit=20` — кілька значень "
            "`status` поєднуються через АБО; порядок стабільний (`createdAt`, потім `id`); `limit` 1..100; "
            "`nextCursor` — непрозорий рядок для наступної сторінки. Невідомий статус → 422, відомий без "
            "збігів → 200 з порожнім `items`.").alignment = WD_ALIGN_PARAGRAPH.LEFT

    d.add_heading("6. Обґрунтування вибору операцій", 1)
    bullets(d, [
        "Зміна стану винесена в `POST /transitions`: перехід має власний зміст (хто, коли, причина, фактичний "
        "наклад) і правила; довільний `PATCH {status}` дозволив би оминути автомат станів.",
        "POST для створення, бо id формує сервер; повтор після тайм-ауту безпечний завдяки `Idempotency-Key`.",
        "Окремі схеми `OrderCreate` і `OrderRead`: клієнт не може передати id, status чи printedQuantity.",
        "ETag / If-Match: два менеджери не перезапишуть зміни одне одного — застаріла версія дає 412.",
        "Курсор замість offset: якщо між запитами додали замовлення, сторінки не дублюються.",
        "Єдиний формат помилок RFC 9457 зі стабільним `code` — клієнт реагує на причину, а не на текст.",
        "404 замість 403 для чужого замовлення — сервер не розкриває факт його існування.",
    ])

    d.add_heading("7. Самостійна робота (тема 2): п’ять операцій", 1)
    table(d, ["Операція", "Запит і заголовки", "Успіх", "Помилка"], [
        ["Створити", "POST /orders; Content-Type: application/json; Idempotency-Key", "201 + Location", "422 (quantity = 0)"],
        ["Прочитати", "GET /orders/ord_041; Accept: application/json", "200 + ETag; 304 з If-None-Match", "404"],
        ["Змінити частково", "PATCH /orders/ord_041; If-Match", "200", "409 (не draft), 412 (старий ETag)"],
        ["Змінити стан", "POST /orders/ord_041/transitions {\"to\":\"confirmed\"}", "201", "409 (недопустимий), 403 (роль)"],
        ["Видалити чернетку", "DELETE /orders/ord_041", "204", "повторно 404 (ефект той самий — ідемпотентно); 409 не draft"],
    ], [3.0, 5.6, 3.6, 4.3])

    d.add_heading("8. Висновки", 1)
    para(d, "Спроєктовано ресурсну модель замовлення з чотирма ресурсами, розділено поля клієнта й сервера, "
            "описано автомат із п’яти станів і правила переходів за ролями. Контракт оформлено в OpenAPI 3.1, він "
            "проходить валідацію і містить приклади успіху та помилок. Ті самі правила реалізовано в сервісі й "
            "покрито автоматичними перевірками (`pytest`, 34 тести).")

    d.add_heading("9. Посилання на код", 1)
    table(d, ["Що", "Посилання"], [
        ["Репозиторій", "https://github.com/warcollector/lab1"],
        ["Специфікація OpenAPI", "https://github.com/warcollector/lab1/blob/lab02-final/docs/openapi-lab02.yaml"],
        ["Автомат станів і схеми", "https://github.com/warcollector/lab1/blob/lab02-final/app/schemas.py"],
        ["Правила переходів", "https://github.com/warcollector/lab1/blob/lab02-final/app/services.py"],
        ["Тег / коміт", f"`lab02-final` / `{commit('lab02-final')}`"],
    ], [5, 11])

    d.add_heading("10. Коротке пояснення для захисту", 1)
    bullets(d, [
        "Ресурси відображають предметну область: замовлення, його переходи, довідник паперу; а не назви кнопок чи функцій.",
        "Зміна стану — окремий ресурс `transitions`: перехід має автора, час, причину і правила, а `PATCH status` дозволив би оминути автомат.",
        "Скасування — перехід у `cancelled` з історією; DELETE лише для чернетки.",
        "Синтаксична валідація (тип, межі, невідоме поле) — 422 від схеми; бізнес-правила (матеріал недоступний, не draft) — сервіс із кодом `code`; право на дію — окремо (401/403/404).",
        "Окремі схеми введення і читання: клієнт не може задати `id`, `status`, `printedQuantity`.",
        "409 — конфлікт зі станом (недопустимий перехід, повторний ключ з іншим тілом); 412 — застарілий ETag; різні випадки — різні тести.",
        "Курсор замість offset: нові записи між запитами не дублюють сторінки; порядок стабільний (`createdAt`, `id`).",
        "Приклад не замінює схему: правила в `components/schemas`, приклади лише пояснюють.",
    ], size=13)

    d.add_heading("11. Склад архіву", 1)
    bullets(d, ["`openapi-lab02.yaml` — специфікація", "`state-diagram.png` — діаграма станів",
                "цей звіт"], size=12)
    out = ROOT / "submissions/lab02/Звіт_ЛР02_фінал.docx"
    d.save(out); return out


if __name__ == "__main__":
    for f in (lab01(), lab02()):
        print("saved", f)
