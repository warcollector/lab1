"""Консольний інтерфейс: python -m client.cli list | create. Ключ — зі змінної API_KEY, адреса — API_URL."""
import json
import os
import sys

from .orders_client import OrdersClient, State


def show(res):
    print(f"[{res.state.value}]", res.message or "")
    if res.state is State.DATA and isinstance(res.data, list):
        print(f'{"ID":<9}{"Статус":<11}{"Наклад":>7}  Назва')
        for o in res.data:
            print(f'{o["id"]:<9}{o["status"]:<11}{o["quantity"]:>7}  {o["jobName"]}')
    elif res.state is State.DATA:
        print(json.dumps(res.data, ensure_ascii=False, indent=2))
    elif res.state is State.EMPTY:
        print("Замовлень немає. Створіть перше: python -m client.cli create")
    for line in res.trace:
        print("  ·", line)
    if res.contract_issues:
        print("  ! розбіжності з OpenAPI:", *res.contract_issues, sep="\n    ")


def main(argv):
    c = OrdersClient(os.getenv("API_URL", "http://127.0.0.1:8000"))
    if len(argv) > 1 and argv[1] == "create":
        show(c.create_order({"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5",
                             "paperGradeId": "coated-130", "quantity": 500}))
    else:
        show(c.list_orders(status=argv[2:] or None))


if __name__ == "__main__":
    main(sys.argv)
