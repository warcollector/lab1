# Журнал запитів (observations)

## 1. Підготовка: замовлення client

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_001
etag: "ord_001-v1"
x-request-id: 84391dee2738

{
  "id": "ord_001",
  "jobName": "Буклет",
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
  "createdAt": "2026-12-16T10:14:45.842822Z",
  "updatedAt": "2026-12-16T10:14:45.842822Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 2. Підготовка: замовлення client2

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Чуже замовлення", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_002
etag: "ord_002-v1"
x-request-id: dfbb5bc85401

{
  "id": "ord_002",
  "jobName": "Чуже замовлення",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 500,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client2",
  "createdAt": "2026-12-16T10:14:46.020656Z",
  "updatedAt": "2026-12-16T10:14:46.020656Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 3. Створити замовлення [anon]

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 401 Unauthorized
content-type: application/problem+json
x-request-id: a7c0d19a530a
www-authenticate: ApiKey realm="print-api"

{
  "type": "/problems/unauthenticated",
  "title": "Потрібна автентифікація",
  "status": 401,
  "instance": "/orders",
  "detail": "Додайте заголовок X-API-Key"
}
```

## 4. Створити замовлення [badkey]

```http
POST /orders HTTP/1.1
Accept: application/json
X-API-Key: test-***-key
Content-Type: application/json

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 401 Unauthorized
content-type: application/problem+json
x-request-id: 7cf1a6de7654
www-authenticate: ApiKey realm="print-api"

{
  "type": "/problems/unauthenticated",
  "title": "Невірні облікові дані",
  "status": 401,
  "instance": "/orders"
}
```

## 5. Створити замовлення [client]

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_003
etag: "ord_003-v1"
x-request-id: 07bf53e8417f

{
  "id": "ord_003",
  "jobName": "Буклет",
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
  "createdAt": "2026-12-16T10:14:46.543798Z",
  "updatedAt": "2026-12-16T10:14:46.543798Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 6. Створити замовлення [operator]

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 403 Forbidden
content-type: application/problem+json
x-request-id: 30e1a06785cf

{
  "type": "/problems/forbidden",
  "title": "Доступ заборонено",
  "status": 403,
  "instance": "/orders",
  "detail": "Роль operator не може order:create"
}
```

## 7. Створити замовлення [manager]

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_004
etag: "ord_004-v1"
x-request-id: e67b3f0192d3

{
  "id": "ord_004",
  "jobName": "Буклет",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 500,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "manager",
  "createdAt": "2026-12-16T10:14:46.894663Z",
  "updatedAt": "2026-12-16T10:14:46.894663Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 8. Читати ord_001 [anon]

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json

HTTP/1.1 401 Unauthorized
content-type: application/problem+json
x-request-id: 8f5058115093
www-authenticate: ApiKey realm="print-api"

{
  "type": "/problems/unauthenticated",
  "title": "Потрібна автентифікація",
  "status": 401,
  "instance": "/orders/ord_001",
  "detail": "Додайте заголовок X-API-Key"
}
```

## 9. Читати ord_001 [badkey]

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 401 Unauthorized
content-type: application/problem+json
x-request-id: 92cc2efe2e9f
www-authenticate: ApiKey realm="print-api"

{
  "type": "/problems/unauthenticated",
  "title": "Невірні облікові дані",
  "status": 401,
  "instance": "/orders/ord_001"
}
```

## 10. Читати ord_001 [client]

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v1"
x-request-id: 4345b68551c0

{
  "id": "ord_001",
  "jobName": "Буклет",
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
  "createdAt": "2026-12-16T10:14:45.842822Z",
  "updatedAt": "2026-12-16T10:14:45.842822Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 11. Читати ord_001 [client2]

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: d5b6bde22796

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_001",
  "detail": "Замовлення ord_001 не існує"
}
```

## 12. Читати ord_001 [operator]

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v1"
x-request-id: 7127f125ca75

{
  "id": "ord_001",
  "jobName": "Буклет",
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
  "createdAt": "2026-12-16T10:14:45.842822Z",
  "updatedAt": "2026-12-16T10:14:45.842822Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 13. Читати ord_001 [manager]

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v1"
x-request-id: 5d3a14d78d6d

{
  "id": "ord_001",
  "jobName": "Буклет",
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
  "createdAt": "2026-12-16T10:14:45.842822Z",
  "updatedAt": "2026-12-16T10:14:45.842822Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 14. Історія ord_001 [client]

```http
GET /orders/ord_001/transitions HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: f794850501d5

[
  {
    "id": 1,
    "fromStatus": null,
    "toStatus": "draft",
    "at": "2026-12-16T10:14:45.842822Z",
    "actor": "client",
    "reason": null
  }
]
```

## 15. Історія ord_001 [client2]

```http
GET /orders/ord_001/transitions HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: 60539a17488c

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_001/transitions",
  "detail": "Замовлення ord_001 не існує"
}
```

## 16. Історія ord_001 [operator]

```http
GET /orders/ord_001/transitions HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: a70a76ca4521

[
  {
    "id": 1,
    "fromStatus": null,
    "toStatus": "draft",
    "at": "2026-12-16T10:14:45.842822Z",
    "actor": "client",
    "reason": null
  }
]
```

## 17. Історія ord_001 [manager]

```http
GET /orders/ord_001/transitions HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: d2cb5cc03f17

[
  {
    "id": 1,
    "fromStatus": null,
    "toStatus": "draft",
    "at": "2026-12-16T10:14:45.842822Z",
    "actor": "client",
    "reason": null
  }
]
```

## 18. Змінити ord_001 (draft) [anon]

```http
PATCH /orders/ord_001 HTTP/1.1
Accept: application/json
Content-Type: application/json

{"quantity": 800}

HTTP/1.1 401 Unauthorized
content-type: application/problem+json
x-request-id: cf5526351805
www-authenticate: ApiKey realm="print-api"

{
  "type": "/problems/unauthenticated",
  "title": "Потрібна автентифікація",
  "status": 401,
  "instance": "/orders/ord_001",
  "detail": "Додайте заголовок X-API-Key"
}
```

## 19. Змінити ord_001 (draft) [client2]

```http
PATCH /orders/ord_001 HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"quantity": 800}

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: c6dcb59748c0

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_001",
  "detail": "Замовлення ord_001 не існує"
}
```

## 20. Змінити ord_001 (draft) [operator]

```http
PATCH /orders/ord_001 HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"quantity": 800}

HTTP/1.1 403 Forbidden
content-type: application/problem+json
x-request-id: 1667144bf6d1

{
  "type": "/problems/forbidden",
  "title": "Доступ заборонено",
  "status": 403,
  "instance": "/orders/ord_001",
  "detail": "Роль operator не може order:update"
}
```

## 21. Змінити ord_001 (draft) [client]

```http
PATCH /orders/ord_001 HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"quantity": 800}

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v2"
x-request-id: 86facaf9cbf1

{
  "id": "ord_001",
  "jobName": "Буклет",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 800,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T10:14:45.842822Z",
  "updatedAt": "2026-12-16T10:14:49.346029Z",
  "version": 2,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 22. Змінити ord_001 (draft) [manager]

```http
PATCH /orders/ord_001 HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"quantity": 800}

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v3"
x-request-id: 91aade13e871

{
  "id": "ord_001",
  "jobName": "Буклет",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 800,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T10:14:45.842822Z",
  "updatedAt": "2026-12-16T10:14:49.521509Z",
  "version": 3,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 23. Підтвердити ord_001 [client]

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "confirmed"}

HTTP/1.1 403 Forbidden
content-type: application/problem+json
x-request-id: 9c52601caa7d

{
  "type": "/problems/forbidden",
  "title": "Доступ заборонено",
  "status": 403,
  "instance": "/orders/ord_001/transitions",
  "detail": "Роль client не може перевести в confirmed",
  "code": "FORBIDDEN_TRANSITION"
}
```

## 24. Підтвердити ord_001 [operator]

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "confirmed"}

HTTP/1.1 403 Forbidden
content-type: application/problem+json
x-request-id: 865111a38eb2

{
  "type": "/problems/forbidden",
  "title": "Доступ заборонено",
  "status": 403,
  "instance": "/orders/ord_001/transitions",
  "detail": "Роль operator не може перевести в confirmed",
  "code": "FORBIDDEN_TRANSITION"
}
```

## 25. Підтвердити ord_001 [manager]

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "confirmed"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_001-v4"
x-request-id: e23e152bc3dd

{
  "id": "ord_001",
  "jobName": "Буклет",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 800,
  "printedQuantity": null,
  "note": null,
  "status": "confirmed",
  "owner": "client",
  "createdAt": "2026-12-16T10:14:45.842822Z",
  "updatedAt": "2026-12-16T10:14:50.052161Z",
  "version": 4,
  "allowedTransitions": [
    "cancelled",
    "printing"
  ]
}
```

## 26. Запустити друк ord_001 [client]

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "printing"}

HTTP/1.1 403 Forbidden
content-type: application/problem+json
x-request-id: aa5e850b0139

{
  "type": "/problems/forbidden",
  "title": "Доступ заборонено",
  "status": 403,
  "instance": "/orders/ord_001/transitions",
  "detail": "Роль client не може перевести в printing",
  "code": "FORBIDDEN_TRANSITION"
}
```

## 27. Запустити друк ord_001 [operator]

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "printing"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_001-v5"
x-request-id: 7606e02adfb3

{
  "id": "ord_001",
  "jobName": "Буклет",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 800,
  "printedQuantity": null,
  "note": null,
  "status": "printing",
  "owner": "client",
  "createdAt": "2026-12-16T10:14:45.842822Z",
  "updatedAt": "2026-12-16T10:14:50.413754Z",
  "version": 5,
  "allowedTransitions": [
    "ready"
  ]
}
```

## 28. Менеджер може все за автоматом (Скасувати ord_001 після друку → 409 стан) [manager]

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "cancelled"}

HTTP/1.1 409 Conflict
content-type: application/problem+json
x-request-id: 52cd00ea6adb

{
  "type": "/problems/state-conflict",
  "title": "Недопустимий перехід",
  "status": 409,
  "instance": "/orders/ord_001/transitions",
  "detail": "printing → cancelled",
  "code": "STATE_CONFLICT",
  "currentStatus": "printing",
  "allowed": [
    "ready"
  ]
}
```

## 29. Скасувати чуже ord_002 (роль дозволена, об'єкт чужий) [client]

```http
POST /orders/ord_002/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "cancelled"}

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: 3216004111c8

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_002/transitions",
  "detail": "Замовлення ord_002 не існує"
}
```

## 30. Скасувати своє ord_002 [client2]

```http
POST /orders/ord_002/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "cancelled"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_002-v2"
x-request-id: d7a4681c3cd1

{
  "id": "ord_002",
  "jobName": "Чуже замовлення",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 500,
  "printedQuantity": null,
  "note": null,
  "status": "cancelled",
  "owner": "client2",
  "createdAt": "2026-12-16T10:14:46.020656Z",
  "updatedAt": "2026-12-16T10:14:50.947615Z",
  "version": 2,
  "allowedTransitions": []
}
```

## 31. Видалити ord_001 [client2]

```http
DELETE /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: a6c7c9cb9c8c

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_001",
  "detail": "Замовлення ord_001 не існує"
}
```

## 32. Видалити ord_001 [operator]

```http
DELETE /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 403 Forbidden
content-type: application/problem+json
x-request-id: 8d405e02d5d3

{
  "type": "/problems/forbidden",
  "title": "Доступ заборонено",
  "status": 403,
  "instance": "/orders/ord_001",
  "detail": "Роль operator не може order:delete"
}
```

## 33. Некоректні дані: quantity=-1 [client]

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": -1}

HTTP/1.1 422 Unprocessable Content
content-type: application/problem+json
x-request-id: e602779ff781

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

## 34. Некоректні дані: чужий власник у тілі [client]

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500, "owner": "client2"}

HTTP/1.1 422 Unprocessable Content
content-type: application/problem+json
x-request-id: cd16046e65ea

{
  "type": "/problems/validation",
  "title": "Невалідні дані запиту",
  "status": 422,
  "instance": "/orders",
  "errors": [
    {
      "loc": [
        "body",
        "owner"
      ],
      "msg": "Extra inputs are not permitted"
    }
  ]
}
```

## 35. Некоректні дані: клієнт задає статус [client]

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 500, "status": "ready"}

HTTP/1.1 422 Unprocessable Content
content-type: application/problem+json
x-request-id: b1910aad360c

{
  "type": "/problems/validation",
  "title": "Невалідні дані запиту",
  "status": 422,
  "instance": "/orders",
  "errors": [
    {
      "loc": [
        "body",
        "status"
      ],
      "msg": "Extra inputs are not permitted"
    }
  ]
}
```

## 36. Некоректні дані без автентифікації [anon]

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json

{"jobName": "Буклет", "customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": -1}

HTTP/1.1 401 Unauthorized
content-type: application/problem+json
x-request-id: dfb131408f30
www-authenticate: ApiKey realm="print-api"

{
  "type": "/problems/unauthenticated",
  "title": "Потрібна автентифікація",
  "status": 401,
  "instance": "/orders",
  "detail": "Додайте заголовок X-API-Key"
}
```

## 37. Список для client

```http
GET /orders HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 4874378229d9

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет",
      "status": "printing",
      "quantity": 800,
      "createdAt": "2026-12-16T10:14:45.842822Z"
    },
    {
      "id": "ord_003",
      "jobName": "Буклет",
      "status": "draft",
      "quantity": 500,
      "createdAt": "2026-12-16T10:14:46.543798Z"
    }
  ],
  "nextCursor": null
}
```

## 38. Список для manager

```http
GET /orders HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 6636766ccfbc

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет",
      "status": "printing",
      "quantity": 800,
      "createdAt": "2026-12-16T10:14:45.842822Z"
    },
    {
      "id": "ord_002",
      "jobName": "Чуже замовлення",
      "status": "cancelled",
      "quantity": 500,
      "createdAt": "2026-12-16T10:14:46.020656Z"
    },
    {
      "id": "ord_003",
      "jobName": "Буклет",
      "status": "draft",
      "quantity": 500,
      "createdAt": "2026-12-16T10:14:46.543798Z"
    },
    {
      "id": "ord_004",
      "jobName": "Буклет",
      "status": "draft",
      "quantity": 500,
      "createdAt": "2026-12-16T10:14:46.894663Z"
    }
  ],
  "nextCursor": null
}
```

## 39. Чуже замовлення (client)

```http
GET /orders/ord_002 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: 7056f5f6058e

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_002",
  "detail": "Замовлення ord_002 не існує"
}
```

## 40. Неіснуюче замовлення (client)

```http
GET /orders/ord_999 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: 5b07b0f45bf6

{
  "type": "/problems/not-found",
  "title": "Не знайдено",
  "status": 404,
  "instance": "/orders/ord_999",
  "detail": "Замовлення ord_999 не існує"
}
```

## 41. Webhook без підпису

```http
POST /webhooks/equipment HTTP/1.1
Accept: application/json
Content-Type: application/json

{"eventId": "e1", "type": "job.finished", "orderId": "ord_001"}

HTTP/1.1 401 Unauthorized
content-type: application/problem+json
x-request-id: 832b4f937368
www-authenticate: ApiKey realm="print-api"

{
  "type": "/problems/unauthenticated",
  "title": "Невірний підпис webhook",
  "status": 401,
  "instance": "/webhooks/equipment"
}
```
