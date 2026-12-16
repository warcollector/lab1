"""ЛР3: CRUD і чотири обов'язкові перевірки на справжньому сервері -> submissions/lab03/"""
import tempfile
from pathlib import Path

from livelab import ROOT, Log, Server, save

ORDER = {"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5",
         "paperGradeId": "coated-130", "quantity": 500}


def main():
    db = Path(tempfile.mkdtemp()) / "lab03.db"
    srv = Server(db); srv.start()
    try:
        L = Log(srv)
        # --- CRUD ---
        L.call("CREATE: правильна операція", "POST", "/orders", "client", ORDER)
        L.call("READ: картка", "GET", "/orders/ord_001", "client")
        L.call("READ: список", "GET", "/orders", "client")
        L.call("UPDATE: часткова зміна накладу", "PATCH", "/orders/ord_001", "client", {"quantity": 700})
        L.call("CREATE: друге замовлення (для видалення)", "POST", "/orders", "client", {**ORDER, "jobName": "Чернетка"})
        L.call("DELETE: чернетка", "DELETE", "/orders/ord_002", "client")
        L.call("READ: видалене замовлення", "GET", "/orders/ord_002", "client")
        # --- обов'язкові перевірки ---
        L.call("ПЕРЕВІРКА 2: недопустиме значення (quantity = -5)", "POST", "/orders", "client", {**ORDER, "quantity": -5})
        L.call("ПЕРЕВІРКА 2: недопустиме значення (quantity = 1.5)", "POST", "/orders", "client", {**ORDER, "quantity": 1.5})
        L.call("ПЕРЕВІРКА 2: невідомий матеріал", "POST", "/orders", "client", {**ORDER, "paperGradeId": "no-such"})
        L.call("ПЕРЕВІРКА 3: невідоме замовлення", "GET", "/orders/ord_999", "manager")
        L.call("ПЕРЕВІРКА 3: зміна невідомого замовлення", "PATCH", "/orders/ord_999", "manager", {"quantity": 1})
        L.call("ПЕРЕВІРКА 4: конфлікт переходу draft → ready", "POST", "/orders/ord_001/transitions", "manager",
               {"to": "ready", "printedQuantity": 1})
        L.call("Допустимий перехід draft → confirmed", "POST", "/orders/ord_001/transitions", "manager", {"to": "confirmed"})
        L.call("ПЕРЕВІРКА 4: редагування після підтвердження", "PATCH", "/orders/ord_001", "manager", {"quantity": 900})
        L.call("Історія переходів", "GET", "/orders/ord_001/transitions", "manager")
        save(L.items, ROOT / "submissions/lab03", "examples")
        for o in L.items:
            print(o["n"], o["method"], o["uri"], o["status"])
    finally:
        srv.kill()


if __name__ == "__main__":
    main()
