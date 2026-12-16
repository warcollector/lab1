"""Звіти ЛР3 і ЛР4 у Word. ПІБ і група беруться зі змінних середовища STUDENT_NAME / STUDENT_GROUP (у код не записуються)."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_reports as br  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Cm  # noqa: E402

ROOT = br.ROOT
GH = "https://github.com/warcollector/lab1"
STUDENT, GROUP = os.getenv("STUDENT_NAME"), os.getenv("STUDENT_GROUP")


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def req_cell(o):
    return f'{o["method"]} {o["uri"]}'


def resp_cell(o):
    return br.short_body(o["responseBody"])


def exchange(d, o):
    req = f'{o["method"]} {o["uri"]} HTTP/1.1\n' + "\n".join(f"{k}: {v}" for k, v in o["requestHeaders"].items())
    if o["requestBody"] is not None:
        req += "\n\n" + json.dumps(o["requestBody"], ensure_ascii=False)
    resp = f'HTTP/1.1 {o["status"]} {o["reason"]}\n' + "\n".join(
        f"{k}: {v}" for k, v in o["responseHeaders"].items() if k != "x-request-id")
    if o["responseBody"] not in ("", None):
        resp += "\n\n" + json.dumps(o["responseBody"], ensure_ascii=False, indent=2)
    br.code(d, req + "\n\n" + resp, size=8.5)
    d.add_paragraph()


def links_table(d, tag, rows):
    d.add_heading("Посилання на код", 1)
    br.table(d, ["Що", "Посилання"], [["Репозиторій", GH]] + [[n, f"{GH}/blob/{tag}/{p}"] for n, p in rows]
             + [["Тег / коміт", f"`{tag}` / `{br.commit(tag)}`"]], [5, 11])


def archive(d, items):
    d.add_heading("Склад архіву", 1)
    br.bullets(d, items, size=12)


# ============================== ЛР3 ==============================

def lab03():
    ex = load("submissions/lab03/examples.json")["requests"]
    by = {o["n"]: o for o in ex}
    d = br.new_doc()
    br.title_page(d, 3, "Реалізація REST API", STUDENT, GROUP)

    d.add_heading("1. Мета роботи", 1)
    br.para(d, "Реалізувати у локальному сервісі операції CRUD для замовлень; валідувати вхідні дані та дозволені "
               "переходи станів; розділити маршрутизацію, бізнес-логіку і доступ до даних; перевірити правильну "
               "операцію, недопустиме значення, невідоме замовлення і конфлікт переходу.")

    d.add_heading("2. Архітектура: три шари", 1)
    br.table(d, ["Шар", "Файл", "Що робить", "Чого не робить"], [
        ["Маршрут", "`app/main.py`", "приймає HTTP, перетворює у виклик сервісу, формує код і заголовки (201, Location, ETag, 204)", "не містить SQL і бізнес-правил"],
        ["Сервіс", "`app/services.py`", "правила предметної області: автомат станів, ролі, версії, ключ повтору; керує транзакцією", "не знає про HTTP-заголовки"],
        ["Доступ до даних", "`app/db.py`", "з'єднання, схема, `transaction()` — усе або нічого", "не приймає рішень про правила"],
        ["Контракт", "`app/schemas.py`", "моделі введення (`OrderCreate`, `OrderPatch`) і читання (`OrderRead`)", ""],
        ["Помилки", "`app/errors.py`", "єдиний формат `application/problem+json`; безпечна 500 без внутрішніх деталей", ""],
    ], [2.6, 3.0, 6.2, 4.2], size=10)

    d.add_heading("3. Операції CRUD", 1)
    br.table(d, ["Операція", "Запит", "Успіх", "Помилки"], [
        ["Create", "POST /orders", "201 + Location + ETag", "401, 409 (ключ), 422"],
        ["Read (одне)", "GET /orders/{id}", "200 + ETag; 304", "401, 404"],
        ["Read (список)", "GET /orders?status&q&limit&cursor", "200", "400 (курсор), 422"],
        ["Update", "PATCH /orders/{id} (If-Match)", "200", "404, 409 (не draft), 412, 422"],
        ["Delete", "DELETE /orders/{id}", "204 (лише draft)", "404, 409"],
        ["Зміна стану", "POST /orders/{id}/transitions", "201", "403, 404, 409, 412, 422"],
    ], [2.8, 5.6, 3.6, 4.0], size=10)

    d.add_heading("4. Валідація на різних рівнях", 1)
    br.table(d, ["Рівень", "Що перевіряється", "Результат при порушенні"], [
        ["Представлення", "JSON коректний, тип поля (ціле, не рядок і не дробове)", "422 / 400"],
        ["Структура", "обов'язкові поля, межі `quantity` 1..100000, невідомі поля заборонені", "422"],
        ["Предметна область", "матеріал є в довіднику й доступний; редагувати лише `draft`; перехід дозволений автоматом", "422 / 409"],
        ["Доступ", "ключ (401), роль (403), власник об'єкта (404 для чужого)", "401 / 403 / 404"],
    ], [3.4, 8.4, 4.4], size=10)

    d.add_heading("5. Інструкція запуску", 1)
    br.code(d, "git clone https://github.com/warcollector/lab1.git\ncd lab1\npy -3.13 -m venv .venv\n"
               ".venv\\Scripts\\Activate.ps1\npip install -r requirements.txt\n"
               "uvicorn app.main:app --reload     # http://127.0.0.1:8000/docs\npytest -q                          # 47 перевірок", size=10)
    br.para(d, "Тестові ключі в заголовку `X-API-Key`: `test-client-key`, `test-manager-key`, `test-operator-key`.")

    d.add_heading("6. Перевірки та приклади запитів", 1)
    rows = [[o["n"], o["title"], req_cell(o), f'{o["status"]}', resp_cell(o)] for o in ex]
    br.table(d, ["№", "Сценарій", "Запит", "Код", "Відповідь (скорочено)"], rows, [0.7, 4.4, 4.2, 1.1, 5.8], size=8,
             caption="Таблиця 6.1 — Журнал запитів до працюючого сервісу (CRUD і чотири обов'язкові перевірки)")
    br.para(d, "Приклади повних обмінів:", indent=False)
    for n, cap in ((1, "Правильна операція — створення (201)"), (8, "Недопустиме значення (422)"),
                   (13, "Конфлікт переходу (409)")):
        br.para(d, cap, indent=False, bold=True)
        exchange(d, by[n])

    d.add_heading("7. Автоматичні тести", 1)
    br.table(d, ["Вимога лабораторної", "Тест", "Очікування"], [
        ["Правильна операція", "`test_lab3_crud_cycle`, `test_create_returns_201_location_and_draft`", "201, 200, 204; після DELETE — 404"],
        ["Недопустиме значення", "`test_invalid_quantity_rejected` (0, −1, 1.5, \"500\"), `test_lab3_invalid_value_no_side_effects`", "422, нічого не збережено"],
        ["Невідоме замовлення", "`test_lab3_unknown_order_everywhere`", "404 для GET, PATCH, DELETE, переходу"],
        ["Конфлікт переходу", "`test_illegal_transition_409_and_no_history`, `test_cannot_patch_quantity_while_printing`", "409; історія й тираж не змінилися"],
        ["Безпечна внутрішня помилка", "`test_lab3_unhandled_error_is_safe_500`", "500 problem+json без стека й шляхів"],
    ], [3.8, 7.6, 4.8], size=9)
    br.para(d, "Усього 47 перевірок, усі проходять (`pytest -q`).")

    links_table(d, "lab03", [("Маршрути", "app/main.py"), ("Сервісний шар", "app/services.py"),
                             ("Доступ до даних", "app/db.py"), ("Тести", "tests/test_lab3_lab4.py")])

    d.add_heading("Коротке пояснення для захисту", 1)
    br.bullets(d, [
        "Маршрут лише перетворює HTTP на виклик сервісу; правила живуть у сервісі, SQL — у шарі даних. "
        "Так той самий сервіс можна перевірити без HTTP, а зміна сховища не торкається маршрутів.",
        "Правило «не змінювати тираж після запуску» перевіряє сервер, бо інший клієнт може надіслати запит без форми.",
        "Порядок перевірок: формат запиту → доступ → існування → правила стану; зміна стану лише після всіх перевірок.",
        "Статус і запис у журнал пишуться в одній транзакції: якщо журнал не збережено, замовлення не залишається в новому статусі.",
        "Різні коди для різних причин: 422 — погане значення, 404 — немає замовлення, 409 — суперечить поточному стану, "
        "412 — застаріла версія. Клієнт реагує на `code`, а не на текст.",
        "Внутрішні помилки журналюються без тіла запиту й секретів, а клієнт отримує загальну 500 з `X-Request-Id`.",
        "PATCH не ідемпотентний загалом; PUT-подібної заміни немає, бо часткова зміна безпечніша для паралельних редакторів.",
    ], size=13)

    d.add_heading("Висновки", 1)
    br.para(d, "Реалізовано повний цикл CRUD з розділенням на три шари, валідацію на кількох рівнях і автомат переходів. "
               "Усі чотири обов'язкові перевірки підтверджено і на живому сервері (16 запитів), і автоматичними тестами.")
    archive(d, ["`repo.zip` — код з історією Git", "`examples.md`, `examples.json` — журнал запитів до сервісу",
                "цей звіт (docx і pdf)"])
    out = ROOT / "submissions/lab03/Звіт_ЛР03_фінал.docx"
    d.save(out)
    return out


# ============================== ЛР4 ==============================

def lab04():
    data = load("submissions/lab04/observations.json")
    obs, ch = data["requests"], data["checks"]
    by_title = {o["title"]: o for o in obs}
    d = br.new_doc()
    br.title_page(d, 4, "Підключення бази даних", STUDENT, GROUP)

    d.add_heading("1. Мета роботи", 1)
    br.para(d, "Додати постійне збереження замовлень та історії переходів; реалізувати пошук, фільтр і пагінацію зі "
               "стабільним порядком; перевірити збереження після перезапуску та узгоджене оновлення статусу й журналу.")

    d.add_heading("2. Схема даних", 1)
    d.add_picture(str(ROOT / "submissions/lab04/er-diagram.png"), width=Cm(16.5))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    br.para(d, "Рисунок 2.1 — ER-діаграма (SQLite). Повний DDL — файл `schema.sql` в архіві.", align="c", size=12, italic=True)
    br.table(d, ["Таблиця", "Призначення", "Обмеження цілісності"], [
        ["`orders`", "поточний стан замовлення", "PK `seq`; UNIQUE `id` (ord_NNN); CHECK `quantity > 0`; FK `paper_grade_id`; `version` для ETag"],
        ["`transitions`", "журнал змін статусу (хто, коли, чому)", "FK `order_id` → `orders.id`; пишеться разом зі зміною статусу"],
        ["`paper_grades`", "довідник матеріалів", "PK `id`; `available` — чинність"],
        ["`idempotency_keys`", "розпізнавання повторів POST", "PK (`key`, `owner`); `body_hash` — той самий ключ з іншим тілом дає 409"],
        ["`processed_events`", "дедуплікація подій обладнання", "PK `event_id`"],
    ], [3.2, 5.0, 8.0], size=9)
    br.para(d, "Внутрішній ключ `seq` відокремлений від зовнішнього `id`: адреса `/orders/ord_001` не залежить від "
               "будови таблиці. Історія зберігається окремо від поточного стану.")

    d.add_heading("3. Ініціалізація та міграції", 1)
    br.para(d, f"Схема створюється при старті сервісу (`init_db()`), версія зберігається у `PRAGMA user_version` "
               f"(зараз {ch['schema_version']}). Застосовуються лише міграції з номером більшим за поточний, тому "
               f"повторний запуск нічого не ламає, а нові зміни схеми додаються як наступний номер.")
    br.code(d, "MIGRATIONS = {\n    1: SCHEMA,   # таблиці\n    2: \"CREATE INDEX idx_orders_status_created ON orders(status, created_at, seq); ...\",\n}\n"
               "for version in sorted(MIGRATIONS):\n    if version > current:\n        conn.executescript(MIGRATIONS[version])\n"
               "        conn.execute(f\"PRAGMA user_version = {version}\")", size=9.5)

    d.add_heading("4. Пошук, фільтр і пагінація", 1)
    def names(t):
        return ", ".join(i["jobName"] for i in by_title[t]["responseBody"]["items"]) or "—"
    br.table(d, ["Запит", "Що перевіряє", "Результат"], [
        ["`?q=буклет`", "пошук без урахування регістру (кирилиця)", names("Пошук q=буклет (регістр не важливий)")],
        ["`?q=%`", "символ `%` шукається буквально, не як шаблон", names("Пошук q=% (шукається буквально)")],
        ["`?q=буклет&status=confirmed`", "пошук і фільтр разом", names("Пошук + фільтр: q=буклет, status=confirmed")],
        ["`?status=confirmed&status=printing`", "кілька статусів = АБО", names("Фільтр: status=confirmed або printing")],
    ], [5.2, 5.6, 5.4], size=9)
    pg = ch["pagination"]
    br.para(d, "Пагінація курсорна (`limit` 1..100, `nextCursor` — непрозорий). Порядок стабільний: `created_at`, потім `seq` "
               "(другий ключ, бо мітки часу можуть збігатися); для нього створено індекси. Між першою і другою сторінками "
               "додано нове замовлення:")
    br.code(d, "\n".join(f"сторінка {i + 1}: {', '.join(p)}" for i, p in enumerate(pg["pages"])) +
            f"\nдублікатів немає: {pg['no_duplicates']};  усі старі замовлення побачено: {pg['all_old_orders_seen']};  "
            f"порядок стабільний: {pg['order_is_stable']}", size=10)

    d.add_heading("5. Збереження після перезапуску", 1)
    r = ch["restart"]
    br.para(d, "Створено 5 замовлень, двоє підтверджено, одне запущено в друк. Процес сервера було **вбито** "
               "(`kill`, без коректного завершення) і запущено заново на тому самому файлі бази:")
    br.table(d, ["Перевірка", "Результат"], [
        ["Список замовлень і статуси до і після збігаються", "так" if r["same_orders"] else "НІ"],
        ["Історія ord_002 до і після збігається", "так" if r["same_history"] else "НІ"],
        ["Історія ord_002 після перезапуску", " → ".join(r["history_statuses"])],
    ], [9.6, 6.6], size=10)

    d.add_heading("6. Узгоджене оновлення статусу й журналу", 1)
    a = ch["atomicity"]
    br.para(d, "Зміна `status` і запис у `transitions` виконуються в одній транзакції (`BEGIN IMMEDIATE … COMMIT`, "
               "при помилці — `ROLLBACK`). Експеримент: у БД додано тригер, що штучно ламає запис журналу для переходу "
               "в `printing`, після чого надіслано цей перехід.")
    br.table(d, ["Крок", "Результат"], [
        ["Перехід `confirmed → printing` при збої запису журналу", f"HTTP {a['failed_status']} (загальна помилка, без внутрішніх деталей)"],
        ["Статус замовлення після збою", f"{a['status_after_fail']} (був {a['status_before']}) — не змінився"],
        ["Версія замовлення", f"{a['version_before']} → {a['version_after_fail']} — не змінилась"],
        ["Журнал після збою", " → ".join(a["journal_after_fail"]) + " (зайвого запису немає)"],
        ["Той самий перехід після усунення збою", f"HTTP {a['retry_status']} — виконано"],
        ["Витік внутрішніх деталей у відповідь", "ні" if not a["leaked_internals"] else "ТАК"],
    ], [8.0, 8.2], size=10)

    d.add_heading("7. Перевірки цілісності", 1)
    br.table(d, ["Спроба порушити правило (прямий SQL)", "Відхилено", "Повідомлення СУБД"],
             [[c["title"], "так" if c["rejected"] else "НІ", f"`{c['error']}`"] for c in ch["integrity"]], [6.0, 2.2, 8.0], size=9)
    br.para(d, "Цілісність захищена на двох рівнях: сервіс повертає зрозумілу помилку (422/409), а база не дозволяє "
               "порушення навіть у разі помилки в коді чи прямого доступу.")

    d.add_heading("8. Автоматичні тести", 1)
    br.table(d, ["Вимога", "Тест"], [
        ["збереження після перезапуску", "`test_lab4_data_survives_restart`"],
        ["узгодженість статусу й журналу", "`test_lab4_status_and_journal_are_atomic`"],
        ["міграції", "`test_lab4_migrations_idempotent_and_versioned`"],
        ["цілісність (CHECK, FK, UNIQUE)", "`test_lab4_integrity_constraints`, `test_lab4_unique_external_id`"],
        ["пошук, фільтр, пагінація", "`test_lab4_search_filter_and_pagination`, `test_lab4_bad_cursor_400`"],
    ], [6.4, 9.8], size=10)
    br.para(d, "Усього 47 перевірок, усі проходять.")

    links_table(d, "lab04", [("Схема, міграції", "app/db.py"), ("Пошук і пагінація", "app/services.py"),
                             ("DDL схеми", "submissions/lab04/schema.sql"), ("Тести", "tests/test_lab3_lab4.py")])

    d.add_heading("Коротке пояснення для захисту", 1)
    br.bullets(d, [
        "Транзакція потрібна, коли кілька записів мають або відбутися всі, або жоден: статус і журнал. "
        "Без неї збій між двома записами лишив би замовлення в новому статусі без сліду в історії.",
        "Поточний стан (`orders`) і історія (`transitions`) окремо: список читається швидко, а факт переходу можна перевірити пізніше.",
        "Пагінація курсором, а не `offset`: нові записи між запитами не зсувають сторінки. Порядок стабільний завдяки "
        "другому ключу `seq`; індекси підтримують і фільтр, і порядок.",
        "Версія схеми в `user_version` і нумеровані міграції: схема змінюється контрольовано, повторний запуск безпечний.",
        "Обмеження в базі (CHECK, FK, UNIQUE) — друга лінія захисту: інваріанти діють незалежно від того, хто пише в БД.",
        "У `LIKE` символи `%` і `_` екрановано, інакше користувач міг би «шукати шаблоном»; регістр кирилиці згортається "
        "власною функцією, бо вбудований `LIKE` в SQLite ігнорує регістр лише для латиниці.",
        "SQLite обрано як локальну навчальну СУБД без сервера; шар `db.py` ізольовано, тож перехід на PostgreSQL зачепить його, а не маршрути.",
    ], size=13)

    d.add_heading("Висновки", 1)
    br.para(d, "Дані замовлень та історія зберігаються у SQLite і переживають жорсткий перезапуск процесу. Статус і журнал "
               "оновлюються атомарно (підтверджено експериментом зі збоєм), цілісність захищена обмеженнями БД, а список "
               "підтримує пошук, фільтр і курсорну пагінацію зі стабільним порядком.")
    archive(d, ["`er-diagram.png` — схема даних", "`schema.sql` — DDL і версія схеми",
                "`observations.md`, `observations.json` — журнал запитів і результати перевірок",
                "`repo.zip` — код з історією Git", "цей звіт (docx і pdf)"])
    out = ROOT / "submissions/lab04/Звіт_ЛР04_фінал.docx"
    d.save(out)
    return out


if __name__ == "__main__":
    for f in (lab03(), lab04()):
        print("saved", f)
