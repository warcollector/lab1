# ЛР1 — журнал запитів

## 1. Читання довідника матеріалів

```http
GET /paper-grades HTTP/1.1
Accept: application/json

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 4249b82827af

[
  {
    "id": "coated-130",
    "name": "Крейдований 130",
    "gsm": 130,
    "available": true
  },
  {
    "id": "coated-300",
    "name": "Крейдований 300",
    "gsm": 300,
    "available": false
  },
  {
    "id": "offset-80",
    "name": "Офсетний 80",
    "gsm": 80,
    "available": true
  }
]
```

## 2. Створення замовлення

```http
POST /orders HTTP/1.1
Content-Type: application/json
Accept: application/json
X-API-Key: test-***-key
Idempotency-Key: lab1-try-1

{"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_001
etag: "ord_001-v1"
x-request-id: 8c7b24c92a2a

{
  "id": "ord_001",
  "jobName": "Буклет до конференції",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 500,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T09:33:34.006029Z",
  "updatedAt": "2026-12-16T09:33:34.006029Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 3. Повтор створення з тим самим ключем

```http
POST /orders HTTP/1.1
Content-Type: application/json
Accept: application/json
X-API-Key: test-***-key
Idempotency-Key: lab1-try-1

{"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 200 OK
content-type: application/json
location: /orders/ord_001
etag: "ord_001-v1"
x-request-id: 1f41c210d774

{
  "id": "ord_001",
  "jobName": "Буклет до конференції",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 500,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T09:33:34.006029Z",
  "updatedAt": "2026-12-16T09:33:34.006029Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 4. Читання картки

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v1"
x-request-id: 2f0fbd6202f3
cache-control: private, no-cache

{
  "id": "ord_001",
  "jobName": "Буклет до конференції",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 500,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T09:33:34.006029Z",
  "updatedAt": "2026-12-16T09:33:34.006029Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 5. Умовне читання (If-None-Match)

```http
GET /orders/ord_001 HTTP/1.1
X-API-Key: test-***-key
If-None-Match: "ord_001-v1"

HTTP/1.1 304 Not Modified
etag: "ord_001-v1"
x-request-id: c99ffa051f6a
```

## 6. Часткова зміна з If-Match

```http
PATCH /orders/ord_001 HTTP/1.1
Content-Type: application/json
Accept: application/json
X-API-Key: test-***-key
If-Match: "ord_001-v1"

{"quantity": 700}

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v2"
x-request-id: 61554022f253

{
  "id": "ord_001",
  "jobName": "Буклет до конференції",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 700,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T09:33:34.006029Z",
  "updatedAt": "2026-12-16T09:33:34.034326Z",
  "version": 2,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 7. Зміна зі застарілим ETag

```http
PATCH /orders/ord_001 HTTP/1.1
Content-Type: application/json
Accept: application/json
X-API-Key: test-***-key
If-Match: "ord_001-v1"

{"quantity": 900}

HTTP/1.1 412 Precondition Failed
content-type: application/problem+json
x-request-id: 1822d3b73443

{
  "type": "/problems/precondition-failed",
  "title": "Версія застаріла",
  "status": 412,
  "instance": "/orders/ord_001",
  "detail": "Замовлення змінили після вашого читання; перечитайте його",
  "code": "VERSION_MISMATCH"
}
```

## 8. Підтвердження менеджером

```http
POST /orders/ord_001/transitions HTTP/1.1
Content-Type: application/json
Accept: application/json
X-API-Key: test-***-key

{"to": "confirmed"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_001-v3"
x-request-id: e1c7898da6f7

{
  "id": "ord_001",
  "jobName": "Буклет до конференції",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 700,
  "printedQuantity": null,
  "note": null,
  "status": "confirmed",
  "owner": "client",
  "createdAt": "2026-12-16T09:33:34.006029Z",
  "updatedAt": "2026-12-16T09:33:34.046696Z",
  "version": 3,
  "allowedTransitions": [
    "cancelled",
    "printing"
  ]
}
```

## 9. Недопустимий перехід confirmed → ready

```http
POST /orders/ord_001/transitions HTTP/1.1
Content-Type: application/json
Accept: application/json
X-API-Key: test-***-key

{"to": "ready", "printedQuantity": 1}

HTTP/1.1 409 Conflict
content-type: application/problem+json
x-request-id: 95f372abebae

{
  "type": "/problems/state-conflict",
  "title": "Недопустимий перехід",
  "status": 409,
  "instance": "/orders/ord_001/transitions",
  "detail": "confirmed → ready",
  "code": "STATE_CONFLICT",
  "currentStatus": "confirmed",
  "allowed": [
    "cancelled",
    "printing"
  ]
}
```

## 10. Невалідний наклад (0)

```http
POST /orders HTTP/1.1
Content-Type: application/json
Accept: application/json
X-API-Key: test-***-key

{"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 0}

HTTP/1.1 422 Unprocessable Content
content-type: application/problem+json
x-request-id: e3c4e0098c88

{
  "type": "/problems/validation",
  "title": "Невалідні дані запиту",
  "status": 422,
  "instance": "/orders",
  "errors": [
    {
      "loc": [
        "body",
        "quantity"
      ],
      "msg": "Input should be greater than 0"
    }
  ]
}
```

## 11. Запит без ключа

```http
GET /orders HTTP/1.1
Accept: application/json

HTTP/1.1 401 Unauthorized
content-type: application/problem+json
x-request-id: ff9f3adc2564

{
  "type": "/problems/unauthenticated",
  "title": "Потрібна автентифікація",
  "status": 401,
  "instance": "/orders",
  "detail": "Додайте заголовок X-API-Key"
}
```

## 12. Неіснуюче замовлення

```http
GET /orders/ord_999 HTTP/1.1
X-API-Key: test-***-key

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: b031fb593e13

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_999",
  "detail": "Замовлення ord_999 не існує"
}
```

## 13. Недозволений метод

```http
PUT /orders HTTP/1.1
X-API-Key: test-***-key

HTTP/1.1 405 Method Not Allowed
content-type: application/problem+json
allow: GET, POST
x-request-id: d237ecdf7c1d

{
  "type": "about:blank",
  "title": "Method Not Allowed",
  "status": 405,
  "instance": "/orders",
  "detail": "Method Not Allowed"
}
```

## 14. Список із фільтром

```http
GET /orders?status=draft&status=confirmed&limit=2 HTTP/1.1
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: a4e077448bf0

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет до конференції",
      "status": "confirmed",
      "quantity": 700,
      "createdAt": "2026-12-16T09:33:34.006029Z"
    }
  ],
  "nextCursor": null
}
```
