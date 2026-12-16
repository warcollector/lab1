"""Сервісний шар: бізнес-правила. Маршрути не знають SQL, SQL не знає HTTP."""
import base64
import hashlib
import json
import sqlite3
from datetime import datetime, timezone

from . import db
from .errors import ApiProblem, not_found
from .schemas import (FORMAT_MM, TRANSITION_ROLES, TRANSITIONS, OrderCreate, OrderPatch, OrderRead,
                      OrderStatus, OrderSummary, PaperGrade, TransitionCreate, TransitionRead)
from . import security
from .security import Principal, check_owner


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


# ---------- перетворення рядка БД у представлення (БД ≠ контракт) ----------

def _to_read(r: sqlite3.Row) -> OrderRead:
    w, h = FORMAT_MM[r["format"]]
    status = OrderStatus(r["status"])
    return OrderRead(
        id=r["id"], jobName=r["job_name"], customer=r["customer"], format=r["format"],
        widthMm=w, heightMm=h, paperGradeId=r["paper_grade_id"], quantity=r["quantity"],
        printedQuantity=r["printed_quantity"], note=r["note"], status=status, owner=r["owner"],
        createdAt=r["created_at"], updatedAt=r["updated_at"], version=r["version"],
        allowedTransitions=sorted(TRANSITIONS[status], key=lambda s: s.value),
    )


def etag(order: OrderRead) -> str:
    return f'"{order.id}-v{order.version}"'


def _row(conn, order_id: str) -> sqlite3.Row:
    r = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if r is None:
        raise not_found(f"Замовлення {order_id}")
    return r


def _check_if_match(r, if_match: str | None) -> None:
    if if_match is None:
        return
    current = f'"{r["id"]}-v{r["version"]}"'
    if if_match.strip() not in (current, "*"):
        raise ApiProblem(412, "Версія застаріла", "Замовлення змінили після вашого читання; перечитайте його",
                         "/problems/precondition-failed", code="VERSION_MISMATCH")


def _check_paper(conn, paper_id: str) -> None:
    p = conn.execute("SELECT available FROM paper_grades WHERE id = ?", (paper_id,)).fetchone()
    if p is None:
        raise ApiProblem(422, "Невідомий матеріал", f"paperGradeId={paper_id} відсутній у довіднику",
                         "/problems/validation", code="PAPER_UNKNOWN")
    if not p["available"]:
        raise ApiProblem(422, "Матеріал недоступний", f"{paper_id} зараз недоступний",
                         "/problems/validation", code="PAPER_UNAVAILABLE")


# ---------- довідник ----------

def list_paper() -> list[PaperGrade]:
    with db.read() as conn:
        rows = conn.execute("SELECT * FROM paper_grades ORDER BY id").fetchall()
    return [PaperGrade(id=r["id"], name=r["name"], gsm=r["gsm"], available=bool(r["available"])) for r in rows]


# ---------- замовлення ----------

def create_order(data: OrderCreate, who: Principal, idem_key: str | None) -> tuple[OrderRead, bool]:
    """Повертає (замовлення, створено_нове). Idempotency-Key розпізнає повтор після тайм-ауту."""
    body_hash = hashlib.sha256(data.model_dump_json().encode()).hexdigest()
    with db.transaction() as conn:
        if idem_key:
            hit = conn.execute("SELECT order_id, body_hash FROM idempotency_keys WHERE key = ? AND owner = ?",
                               (idem_key, who.user)).fetchone()
            if hit and hit["body_hash"] != body_hash:
                raise ApiProblem(409, "Ключ уже використано", "Idempotency-Key належить іншій операції; для "
                                 "нового замовлення згенеруйте новий ключ", "/problems/idempotency-conflict",
                                 code="IDEMPOTENCY_KEY_REUSED", orderId=hit["order_id"])
            if hit:
                return _to_read(_row(conn, hit["order_id"])), False
        _check_paper(conn, data.paperGradeId)
        ts = now()
        cur = conn.execute(
            "INSERT INTO orders (id, job_name, customer, format, paper_grade_id, quantity, note, owner,"
            " created_at, updated_at) VALUES ('tmp',?,?,?,?,?,?,?,?,?)",
            (data.jobName, data.customer, data.format.value, data.paperGradeId, data.quantity, data.note,
             who.user, ts, ts),
        )
        oid = f"ord_{cur.lastrowid:03d}"
        conn.execute("UPDATE orders SET id = ? WHERE seq = ?", (oid, cur.lastrowid))
        conn.execute("INSERT INTO transitions (order_id, from_status, to_status, at, actor) VALUES (?,?,?,?,?)",
                     (oid, None, "draft", ts, who.user))
        if idem_key:
            conn.execute("INSERT INTO idempotency_keys VALUES (?,?,?,?,?)", (idem_key, who.user, oid, ts, body_hash))
        return _to_read(_row(conn, oid)), True


def get_order(order_id: str, who: Principal) -> OrderRead:
    with db.read() as conn:
        r = _row(conn, order_id)
    check_owner(who, r["owner"], r["id"])
    return _to_read(r)


def _encode_cursor(created_at: str, seq: int) -> str:
    return base64.urlsafe_b64encode(json.dumps([created_at, seq]).encode()).decode()


def _decode_cursor(cursor: str) -> tuple[str, int]:
    try:
        created_at, seq = json.loads(base64.urlsafe_b64decode(cursor.encode()))
        return str(created_at), int(seq)
    except Exception:
        raise ApiProblem(400, "Некоректний курсор", "Використовуйте nextCursor без змін", "/problems/bad-cursor",
                         code="INVALID_CURSOR")


def list_orders(who: Principal, statuses: list[OrderStatus], limit: int, cursor: str | None, q: str | None = None):
    """Курсорна пагінація зі стабільним порядком (createdAt, seq). Кілька status = АБО."""
    where, args = [], []
    if who.role == "client":
        where.append("owner = ?"); args.append(who.user)
    if statuses:
        where.append(f"status IN ({','.join('?' * len(statuses))})"); args += [s.value for s in statuses]
    if q:  # пошук за назвою роботи або замовником; % і _ шукаються як звичайні символи
        like = "%" + q.casefold().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        where.append("(casefold(job_name) LIKE ? ESCAPE '\\' OR casefold(customer) LIKE ? ESCAPE '\\')"); args += [like, like]
    if cursor:
        c_at, c_seq = _decode_cursor(cursor)
        where.append("(created_at > ? OR (created_at = ? AND seq > ?))"); args += [c_at, c_at, c_seq]
    clause = f"WHERE {' AND '.join(where)}" if where else ""
    with db.read() as conn:
        rows = conn.execute(f"SELECT * FROM orders {clause} ORDER BY created_at, seq LIMIT ?",
                            [*args, limit + 1]).fetchall()
    has_more = len(rows) > limit
    rows = rows[:limit]
    items = [OrderSummary(id=r["id"], jobName=r["job_name"], status=r["status"], quantity=r["quantity"],
                          createdAt=r["created_at"]) for r in rows]
    next_cursor = _encode_cursor(rows[-1]["created_at"], rows[-1]["seq"]) if has_more else None
    return items, next_cursor


def patch_order(order_id: str, patch: OrderPatch, who: Principal, if_match: str | None) -> OrderRead:
    with db.transaction() as conn:
        r = _row(conn, order_id)
        check_owner(who, r["owner"], r["id"])
        _check_if_match(r, if_match)
        if r["status"] != OrderStatus.draft.value:
            raise ApiProblem(409, "Конфлікт стану", f"Редагувати можна лише draft; зараз {r['status']}",
                             "/problems/state-conflict", code="STATE_CONFLICT")
        fields = patch.model_dump(exclude_unset=True)          # відсутнє поле -> не чіпаємо
        for required in ("jobName", "quantity", "paperGradeId"):
            if required in fields and fields[required] is None:
                raise ApiProblem(422, "Поле не можна очистити", f"{required} обов'язкове",
                                 "/problems/validation", code="REQUIRED_FIELD")
        if "paperGradeId" in fields:
            _check_paper(conn, fields["paperGradeId"])
        columns = {"jobName": "job_name", "quantity": "quantity", "paperGradeId": "paper_grade_id",
                   "note": "note"}
        if fields:
            sets = ", ".join(f"{columns[k]} = ?" for k in fields)
            conn.execute(f"UPDATE orders SET {sets}, updated_at = ?, version = version + 1 WHERE id = ?",
                         [*fields.values(), now(), order_id])
        return _to_read(_row(conn, order_id))


def add_transition(order_id: str, t: TransitionCreate, who: Principal, if_match: str | None) -> OrderRead:
    with db.transaction() as conn:
        r = _row(conn, order_id)
        check_owner(who, r["owner"], r["id"])
        if who.role != "manager" and who.role not in TRANSITION_ROLES[t.to]:   # роль — до стану: чужим стан не розкриваємо
            security.audit.warning("deny 403 user=%s role=%s action=transition:%s", who.user, who.role, t.to.value)
            raise ApiProblem(403, "Доступ заборонено", f"Роль {who.role} не може перевести в {t.to.value}",
                             "/problems/forbidden", code="FORBIDDEN_TRANSITION")
        _check_if_match(r, if_match)
        old = OrderStatus(r["status"])
        if t.to not in TRANSITIONS[old]:
            raise ApiProblem(409, "Недопустимий перехід", f"{old.value} → {t.to.value}",
                             "/problems/state-conflict", code="STATE_CONFLICT",
                             currentStatus=old.value, allowed=sorted(s.value for s in TRANSITIONS[old]))
        printed = r["printed_quantity"]
        if t.to == OrderStatus.ready:
            if t.printedQuantity is None:
                raise ApiProblem(422, "Потрібен фактичний наклад", "printedQuantity обов'язкове для ready",
                                 "/problems/validation", code="PRINTED_QUANTITY_REQUIRED")
            printed = t.printedQuantity
        ts = now()
        conn.execute("UPDATE orders SET status = ?, printed_quantity = ?, updated_at = ?, version = version + 1"
                     " WHERE id = ?", (t.to.value, printed, ts, order_id))
        conn.execute("INSERT INTO transitions (order_id, from_status, to_status, at, actor, reason)"
                     " VALUES (?,?,?,?,?,?)", (order_id, old.value, t.to.value, ts, who.user, t.reason))
        return _to_read(_row(conn, order_id))


def history(order_id: str, who: Principal) -> list[TransitionRead]:
    get_order(order_id, who)
    with db.read() as conn:
        rows = conn.execute("SELECT * FROM transitions WHERE order_id = ? ORDER BY id", (order_id,)).fetchall()
    return [TransitionRead(id=x["id"], fromStatus=x["from_status"], toStatus=x["to_status"], at=x["at"],
                           actor=x["actor"], reason=x["reason"]) for x in rows]


def delete_draft(order_id: str, who: Principal) -> None:
    """DELETE лише для чернетки. Скасування підтвердженого — це перехід cancelled, а не DELETE."""
    with db.transaction() as conn:
        r = _row(conn, order_id)
        check_owner(who, r["owner"], r["id"])
        if r["status"] != OrderStatus.draft.value:
            raise ApiProblem(409, "Конфлікт стану", "Видалити можна лише draft; використайте перехід cancelled",
                             "/problems/state-conflict", code="STATE_CONFLICT")
        for table, col in (("transitions", "order_id"), ("idempotency_keys", "order_id"), ("orders", "id")):
            conn.execute(f"DELETE FROM {table} WHERE {col} = ?", (order_id,))


# ---------- події від обладнання (лабораторна 7) ----------

def handle_equipment_event(event: dict) -> bool:
    """Webhook від симулятора. False — подію вже оброблено (дедуплікація за eventId)."""
    with db.transaction() as conn:
        try:
            conn.execute("INSERT INTO processed_events VALUES (?, ?)", (event["eventId"], now()))
        except sqlite3.IntegrityError:
            return False
    if event.get("type") == "job.finished" and event.get("orderId"):
        system = Principal(user="simulator", role="operator")
        try:
            add_transition(event["orderId"], TransitionCreate(to=OrderStatus.ready,
                           printedQuantity=event.get("printedQuantity", 0), reason="job.finished"), system, None)
        except ApiProblem:
            pass  # замовлення вже не в printing — подію зафіксовано, стан не чіпаємо
    return True
