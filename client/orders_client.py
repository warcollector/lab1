"""Клієнт API замовлень: окремі стани, тайм-аути, обмежені повтори, невизначений результат створення.

Правила:
  * GET безпечний для повтору -> до MAX_ATTEMPTS спроб зі зростаючою паузою (експоненційна + jitter, Retry-After).
  * 4xx не повторюємо: запит треба виправити, а не надсилати знову.
  * POST після тайм-ауту НЕ вважаємо ні успіхом, ні невдачею: стан UNKNOWN. Результат з'ясовуємо повтором
    ТОГО САМОГО запиту з тим самим Idempotency-Key — сервер поверне вже створене замовлення, а не друге.
"""
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum

import httpx

from .contract import Contract

RETRY_STATUSES = {502, 503, 504}
MAX_ATTEMPTS = 3
BASE_DELAY = 0.3
MAX_DELAY = 5.0


class State(str, Enum):
    LOADING = "очікування"
    DATA = "дані"
    EMPTY = "порожній результат"
    ERROR = "помилка"
    UNKNOWN = "результат невідомий"


@dataclass
class Result:
    state: State
    data: object = None
    message: str = ""
    status: int | None = None
    code: str | None = None
    request_id: str | None = None
    attempts: int = 0
    idempotency_key: str | None = None
    contract_issues: list[str] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)


class OrdersClient:
    def __init__(self, base_url: str, api_key: str | None = None, *, timeout: float = 3.0, connect_timeout: float = 1.5,
                 transport: httpx.BaseTransport | None = None, sleep=time.sleep, contract: Contract | None = None,
                 on_state=None):
        key = api_key if api_key is not None else os.getenv("API_KEY")      # ключ — із середовища, не з коду
        self.http = httpx.Client(base_url=base_url, transport=transport, headers={"X-API-Key": key or "", "Accept": "application/json"},
                                 timeout=httpx.Timeout(timeout, connect=connect_timeout))
        self.sleep, self.contract, self.on_state = sleep, contract or Contract(), on_state

    # --- допоміжне ---
    def _delay(self, attempt: int, retry_after: str | None = None) -> float:
        if retry_after and retry_after.isdigit():
            return min(float(retry_after), MAX_DELAY)
        return min(MAX_DELAY, BASE_DELAY * 2 ** (attempt - 1)) * random.uniform(0.8, 1.2)

    def _emit(self, state: State, text: str = ""):
        if self.on_state:
            self.on_state(state, text)

    def _problem(self, r: httpx.Response) -> tuple[str, str | None]:
        try:
            b = r.json()
            return f'{b.get("title", "помилка")}: {b.get("detail", "")}'.strip(": "), b.get("code")
        except ValueError:
            return f"HTTP {r.status_code}", None

    def _check(self, res: Result, method: str, r: httpx.Response):
        ctype = r.headers.get("content-type", "")
        body = r.json() if r.content and ("json" in ctype) else (r.text or None)
        res.contract_issues += self.contract.check(method, r.request.url.path, r.status_code, body, ctype)

    def _send(self, method: str, url: str, res: Result, *, retry: bool, **kw) -> httpx.Response | None:
        """Один логічний запит із (за потреби) повторами. Повертає відповідь або None, якщо не вдалось дістатись/дочекатись."""
        last_exc = None
        for attempt in range(1, (MAX_ATTEMPTS if retry else 1) + 1):
            res.attempts = attempt
            try:
                r = self.http.request(method, url, **kw)
            except httpx.TimeoutException as e:
                last_exc = e; res.trace.append(f"спроба {attempt}: тайм-аут ({type(e).__name__})")
            except httpx.TransportError as e:
                last_exc = e; res.trace.append(f"спроба {attempt}: сервіс недоступний ({type(e).__name__})")
            else:
                res.request_id = r.headers.get("x-request-id")
                if r.status_code in RETRY_STATUSES and retry and attempt < MAX_ATTEMPTS:
                    d = self._delay(attempt, r.headers.get("retry-after"))
                    res.trace.append(f"спроба {attempt}: HTTP {r.status_code}, повтор через {d:.2f} с")
                    self.sleep(d); continue
                res.trace.append(f"спроба {attempt}: HTTP {r.status_code}")
                return r
            if retry and attempt < MAX_ATTEMPTS:
                d = self._delay(attempt); res.trace[-1] += f", повтор через {d:.2f} с"; self.sleep(d)
        res.message = ("час очікування вичерпано" if isinstance(last_exc, httpx.TimeoutException)
                       else "сервіс недоступний") + f" після {res.attempts} спроб(и)"
        return None

    # --- операції ---
    def list_orders(self, status: list[str] | None = None, limit: int = 20) -> Result:
        res = Result(State.LOADING); self._emit(State.LOADING, "завантаження списку…")
        params = [("limit", limit)] + [("status", s) for s in (status or [])]
        r = self._send("GET", "/orders", res, retry=True, params=params)
        if r is None:
            res.state = State.ERROR
        elif r.status_code == 200:
            self._check(res, "GET", r)
            res.data = r.json()["items"]
            res.state = State.DATA if res.data else State.EMPTY
            res.status = 200
        else:
            res.state, res.status = State.ERROR, r.status_code
            res.message, res.code = self._problem(r); self._check(res, "GET", r)
        self._emit(res.state, res.message); return res

    def create_order(self, payload: dict, idempotency_key: str | None = None) -> Result:
        key = idempotency_key or str(uuid.uuid4())      # ключ створюється ДО першої спроби і не змінюється
        res = Result(State.LOADING, idempotency_key=key); self._emit(State.LOADING, "створення замовлення…")
        r = self._send("POST", "/orders", res, retry=False, json=payload, headers={"Idempotency-Key": key})
        if r is None:
            res.state = State.UNKNOWN
            res.message += "; замовлення могло бути створене — перевірте за ключем " + key[:8] + "…"
        elif r.status_code in (200, 201):
            self._check(res, "POST", r)
            res.state, res.data, res.status = State.DATA, r.json(), r.status_code
        else:
            res.state, res.status = State.ERROR, r.status_code
            res.message, res.code = self._problem(r); self._check(res, "POST", r)
        self._emit(res.state, res.message); return res

    def reconcile_create(self, payload: dict, key: str) -> Result:
        """З'ясувати невідомий результат: повторити той самий запит із тим самим ключем (з обмеженою кількістю спроб).
        Сервер: 201 — раніше не виконано, тепер створено; 200 — вже було створено раніше (дубліката немає)."""
        res = Result(State.LOADING, idempotency_key=key)
        r = self._send("POST", "/orders", res, retry=True, json=payload, headers={"Idempotency-Key": key})
        if r is None:
            res.state = State.UNKNOWN
        elif r.status_code in (200, 201):
            self._check(res, "POST", r)
            res.state, res.data, res.status = State.DATA, r.json(), r.status_code
            res.message = "знайдено раніше створене замовлення" if r.status_code == 200 else "раніше не виконано — створено зараз"
        else:
            res.state, res.status = State.ERROR, r.status_code
            res.message, res.code = self._problem(r)
        self._emit(res.state, res.message); return res
