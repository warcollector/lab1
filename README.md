# Сервіс поліграфічних замовлень (навчальний проєкт, курс «Розробка програмних інтерфейсів»)

REST API замовлень друку (`app/`), симулятор друкарської машини (`simulator/`), програмний клієнт (`client/`).
Усі дані, ключі й облікові записи — **вигадані й тестові**.

## Залежності
Python 3.13, пакети з `requirements.txt` (FastAPI, Uvicorn, httpx, pytest, PyYAML, jsonschema, openapi-spec-validator).
Для допоміжних скриптів звітів: `requirements-tools.txt` (matplotlib, python-docx, pymupdf). Сховище — SQLite (вбудовано).

## Запуск з нуля (PowerShell)
```powershell
git clone https://github.com/warcollector/lab1.git ; cd lab1
py -3.13 -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --port 8000              # сервіс:      http://127.0.0.1:8000/docs
uvicorn simulator.main:app --port 8001        # симулятор (друге вікно)
python tools/demo.py                          # демо-ланцюжок (третє вікно)
pytest -q                                     # усі автоматичні перевірки
```
Без жодних налаштувань працюють **лише тестові** ключі (`test-client-key`, `test-manager-key`, `test-operator-key`).
Перевірка «з чистого середовища» (клон, нове venv, залежності, тести, обидва сервіси, демо): `python tools/clean_run.py`.
Контейнер: `Dockerfile` і `docker-compose.yml` (потрібен `.env`; у цьому середовищі Docker не запускали).

## Конфігурація (змінні середовища; зразок — `.env.example`)
| Змінна | Призначення | За замовчуванням |
|---|---|---|
| `APP_ENV` | `production` вимикає тестові ключі: без `API_KEYS` і `WEBHOOK_SECRET` сервіс не стартує | `dev` |
| `DB_PATH` | файл SQLite | `print_orders.db` |
| `API_KEYS` | `користувач:ключ,…` (ролі: manager, operator, client, client2) | тестові |
| `WEBHOOK_SECRET` | підпис webhook (сервіс і симулятор) | тестовий |
| `LOG_LEVEL` | рівень журналу | `INFO` |
| `SIMULATOR_URL` / `POLL_INTERVAL` | адреса обладнання для опитування / період фонового опитування, с (0 = вимк.) | `:8001` / `0` |
| `CALLBACK_URL` | куди симулятор шле webhook | `:8000/webhooks/equipment` |
| `API_URL`, `API_KEY` | адреса і ключ клієнта (`client/`, `tools/demo.py`) | `:8000`, тестовий |

Секрети — лише в змінних середовища; `.env` у `.gitignore`.

## Контроль працездатності
| Кінцева точка | Що показує |
|---|---|
| `GET /health` | процес живий |
| `GET /ready` | база доступна, версія схеми актуальна (інакше 503 `NOT_READY`) |
| `GET /metrics` (менеджер) | запити, частки 2xx/4xx/5xx, `errorRate5xx`, середня тривалість |
Журнал: `rid метод шлях -> код мс` — без заголовків, ключів, тіл запитів і query; чужий `X-Request-Id` проходить сувору перевірку формату.

## Основні операції
`POST/GET /orders`, `GET/PATCH/DELETE /orders/{id}`, `POST/GET /orders/{id}/transitions`, `GET /paper-grades`,
`POST /webhooks/equipment`, `POST /integration/poll`, `GET /integration/events`. Контракт — `docs/openapi-lab02.yaml`.
Станова модель: draft → confirmed → printing → ready; draft/confirmed → cancelled.

## Структура
| Шлях | Що це |
|---|---|
| `app/main.py` · `services.py` · `db.py` | маршрути · бізнес-правила й транзакції · SQLite, міграції (`PRAGMA user_version`) |
| `app/security.py` · `errors.py` | автентифікація, ролі, права на об'єкт · Problem Details (RFC 9457) |
| `app/integration.py` | адаптер подій обладнання, дедуплікація за `eventId`, опитування з курсором |
| `simulator/main.py` | симулятор: `/jobs`, `/events`, `/telemetry`, `/faults`, webhook з повторами |
| `client/` | клієнт зі станами, тайм-аутами, повторами, перевіркою за OpenAPI |
| `tests/` | модульні, інтеграційні й наскрізна (`-m e2e`) перевірки |
| `tools/` | `demo.py`, `clean_run.py`, `measure_latency.py`, скрипти живих перевірок і збірки звітів |

## Перевірки
`pytest -q` — усі перевірки (≈116, з наскрізною на двох справжніх процесах); `pytest -m "not e2e"` — швидкі.
Затримки: `python tools/measure_latency.py` (один процес, локально; результат — `submissions/lab08/latency.*`).

## Сценарій демонстрації (≈1 хвилина)
1. Запустити сервіс і симулятор (див. вище); `GET /ready` → 200.
2. `python tools/demo.py`: клієнт створює замовлення → сервіс зберігає (draft) → менеджер підтверджує → оператор запускає друк →
   завдання йде в симулятор → симулятор надсилає `job.finished` (двічі) → клієнт у списку бачить `ready`.
3. Показати: історія містить один перехід `ready`; `GET /integration/events` — подія одна, повтор відхилено;
   `GET /metrics` — частка 5xx = 0.
4. Показати відновлення: зупинити сервіс на час друку, запустити знову, `POST /integration/poll` — стан наздоганяє.
