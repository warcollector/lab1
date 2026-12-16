# В 2.2 Розробка програмних інтерфейсів — робочий проєкт лабораторних

Наскрізний приклад курсу: **сервіс поліграфічних замовлень** (`app/`) + **симулятор друкарської машини** (`simulator/`).
Усі дані, ключі й облікові записи — тестові й вигадані.

## Швидкий старт (PowerShell)

```powershell
cd C:\Users\m8com\PycharmProjects\api-labs
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload            # API:  http://127.0.0.1:8000/docs
uvicorn simulator.main:app --port 8001   # симулятор (окреме вікно), для ЛР7
pytest -q                                # 33 перевірки
```

Тестові ключі (заголовок `X-API-Key`): `test-manager-key`, `test-operator-key`, `test-client-key`, `test-client2-key`.

## Структура

| Шлях | Що це | Шар |
|---|---|---|
| `app/main.py` | маршрути HTTP: коди, заголовки, ETag | маршрут |
| `app/services.py` | бізнес-правила, автомат станів, транзакції | сервіс |
| `app/db.py` | схема SQLite, з'єднання, `transaction()` | доступ до даних |
| `app/schemas.py` | контракт: `OrderCreate` / `OrderPatch` / `OrderRead`, переходи | модель |
| `app/security.py` | ключі, ролі, матриця доступу, перевірка власника (BOLA) | безпека |
| `app/errors.py` | Problem Details (RFC 9457) | помилки |
| `simulator/main.py` | машина: `/jobs` (202), `/telemetry`, `/faults`, webhook | інтеграція |
| `tests/` | позитивні й негативні перевірки | тести |
| `http/lab01.http` | колекція запитів для ЛР1 | — |
| `docs/openapi-lab02.yaml` | рукописний контракт OpenAPI 3.1 для ЛР2 | — |
| `labs/` | що здати по кожній ЛР + питання до захисту | — |
| `reports/TEMPLATE.md` | шаблон звіту | — |

## Модель станів (тема 3)

```mermaid
stateDiagram-v2
    [*] --> draft: POST /orders (client, manager)
    draft --> confirmed: manager
    draft --> cancelled: client / manager
    confirmed --> printing: operator
    confirmed --> cancelled: client / manager
    printing --> ready: operator / webhook job.finished (+printedQuantity)
    ready --> [*]
    cancelled --> [*]
```

Недопустимі переходи (→ `409 STATE_CONFLICT`): `draft → ready`, `printing → cancelled`, `ready → draft`.

## Карта лабораторних і оцінювання

Кожна ЛР — 10 балів: функціональність 5 · перевірки 2 · звіт і відтворюваність 1 · захист 2.
Контрольна — 20 (аналіз вимог 5 · OpenAPI 5 · інтеграція 5 · план перевірок і захист 5). Залік від 50.

| № | Тема | Що вже є в каркасі | Що зробити самому |
|---|---|---|---|
| 1 | Дослідження HTTP API | `http/lab01.http`, `/docs` | Git-репозиторій, виконати ≥4 запити, таблиця спостережень, приклад помилки |
| 2 | Проєктування API | `docs/openapi-lab02.yaml`, діаграма | розібрати й **переписати своїми словами**, обґрунтувати вибір операцій |
| 3 | Реалізація REST API | `app/main.py` | пояснити кожен код стану; додати свою операцію (напр. позиції замовлення) |
| 4 | База даних | `app/db.py`, транзакції | показати, що стан + історія пишуться атомарно; (опц.) PostgreSQL / SQLAlchemy |
| 5 | Програмний клієнт | — | `client/`: httpx, тайм-аут, повтор лише для безпечних/ключових операцій, Retry-After |
| 6 | Захист API | API-ключі, ролі, BOLA → 404 | замінити на OAuth2/JWT (Bearer), матриця доступу, тести 401/403 |
| 7 | Інтеграція з обладнанням | `simulator/`, `/webhooks/equipment` | запуск друку з сервісу, webhook + опитування, дедуплікація, тест збоїв `/faults` |
| 8 | Тестування й розгортання | `tests/`, `/health`, `X-Request-Id` | контрактні тести за OpenAPI, Dockerfile, конфіг через `.env`, CI |

Детальніше — у [labs/](labs/).
