# Журнал запитів (examples)

## 1. CREATE: правильна операція

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_001
etag: "ord_001-v1"
x-request-id: 9aa1cb16b024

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
  "createdAt": "2026-12-16T10:05:02.499200Z",
  "updatedAt": "2026-12-16T10:05:02.499200Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 2. READ: картка

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v1"
x-request-id: d756b1474289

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
  "createdAt": "2026-12-16T10:05:02.499200Z",
  "updatedAt": "2026-12-16T10:05:02.499200Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 3. READ: список

```http
GET /orders HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 9aa22a4ce087

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет до конференції",
      "status": "draft",
      "quantity": 500,
      "createdAt": "2026-12-16T10:05:02.499200Z"
    }
  ],
  "nextCursor": null
}
```

## 4. UPDATE: часткова зміна накладу

```http
PATCH /orders/ord_001 HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"quantity": 700}

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v2"
x-request-id: 95467984a90e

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
  "createdAt": "2026-12-16T10:05:02.499200Z",
  "updatedAt": "2026-12-16T10:05:03.042127Z",
  "version": 2,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 5. CREATE: друге замовлення (для видалення)

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Чернетка", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_002
etag: "ord_002-v1"
x-request-id: c4b8ea735997

{
  "id": "ord_002",
  "jobName": "Чернетка",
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
  "createdAt": "2026-12-16T10:05:03.246691Z",
  "updatedAt": "2026-12-16T10:05:03.246691Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 6. DELETE: чернетка

```http
DELETE /orders/ord_002 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 204 No Content
x-request-id: 75ee50b65c87
```

## 7. READ: видалене замовлення

```http
GET /orders/ord_002 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: 7f43ffb91f57

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_002",
  "detail": "Замовлення ord_002 не існує"
}
```

## 8. ПЕРЕВІРКА 2: недопустиме значення (quantity = -5)

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": -5}

HTTP/1.1 422 Unprocessable Content
content-type: application/problem+json
x-request-id: 3e8dc5f54f4b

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

## 9. ПЕРЕВІРКА 2: недопустиме значення (quantity = 1.5)

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 1.5}

HTTP/1.1 422 Unprocessable Content
content-type: application/problem+json
x-request-id: 1eaa24a37e45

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
      "msg": "Input should be a valid integer"
    }
  ]
}
```

## 10. ПЕРЕВІРКА 2: невідомий матеріал

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет до конференції", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "no-such", "quantity": 500}

HTTP/1.1 422 Unprocessable Content
content-type: application/problem+json
x-request-id: 4e878eb6fb3b

{
  "type": "/problems/validation",
  "title": "Невідомий матеріал",
  "status": 422,
  "instance": "/orders",
  "detail": "paperGradeId=no-such відсутній у довіднику",
  "code": "PAPER_UNKNOWN"
}
```

## 11. ПЕРЕВІРКА 3: невідоме замовлення

```http
GET /orders/ord_999 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: 38f5719bdc2f

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_999",
  "detail": "Замовлення ord_999 не існує"
}
```

## 12. ПЕРЕВІРКА 3: зміна невідомого замовлення

```http
PATCH /orders/ord_999 HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"quantity": 1}

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: 1259d9105634

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_999",
  "detail": "Замовлення ord_999 не існує"
}
```

## 13. ПЕРЕВІРКА 4: конфлікт переходу draft → ready

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "ready", "printedQuantity": 1}

HTTP/1.1 409 Conflict
content-type: application/problem+json
x-request-id: f5fe4e340aae

{
  "type": "/problems/state-conflict",
  "title": "Недопустимий перехід",
  "status": 409,
  "instance": "/orders/ord_001/transitions",
  "detail": "draft → ready",
  "code": "STATE_CONFLICT",
  "currentStatus": "draft",
  "allowed": [
    "cancelled",
    "confirmed"
  ]
}
```

## 14. Допустимий перехід draft → confirmed

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "confirmed"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_001-v3"
x-request-id: fec407a2a307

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
  "createdAt": "2026-12-16T10:05:02.499200Z",
  "updatedAt": "2026-12-16T10:05:04.868647Z",
  "version": 3,
  "allowedTransitions": [
    "cancelled",
    "printing"
  ]
}
```

## 15. ПЕРЕВІРКА 4: редагування після підтвердження

```http
PATCH /orders/ord_001 HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"quantity": 900}

HTTP/1.1 409 Conflict
content-type: application/problem+json
x-request-id: c14215a32e40

{
  "type": "/problems/state-conflict",
  "title": "Конфлікт стану",
  "status": 409,
  "instance": "/orders/ord_001",
  "detail": "Редагувати можна лише draft; зараз confirmed",
  "code": "STATE_CONFLICT"
}
```

## 16. Історія переходів

```http
GET /orders/ord_001/transitions HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 8a9237f7aade

[
  {
    "id": 1,
    "fromStatus": null,
    "toStatus": "draft",
    "at": "2026-12-16T10:05:02.499200Z",
    "actor": "client",
    "reason": null
  },
  {
    "id": 3,
    "fromStatus": "draft",
    "toStatus": "confirmed",
    "at": "2026-12-16T10:05:04.868647Z",
    "actor": "manager",
    "reason": null
  }
]
```
