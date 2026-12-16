# Журнал запитів (observations)

## 1. Створення «Буклет весна»

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 300, "jobName": "Буклет весна"}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_001
etag: "ord_001-v1"
x-request-id: 1a31571e5dc4

{
  "id": "ord_001",
  "jobName": "Буклет весна",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.479464Z",
  "updatedAt": "2026-12-16T10:05:06.479464Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 2. Створення «Буклет літо»

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 300, "jobName": "Буклет літо"}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_002
etag: "ord_002-v1"
x-request-id: 6e9208909890

{
  "id": "ord_002",
  "jobName": "Буклет літо",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.688022Z",
  "updatedAt": "2026-12-16T10:05:06.688022Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 3. Створення «Каталог 100%»

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 300, "jobName": "Каталог 100%"}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_003
etag: "ord_003-v1"
x-request-id: 4604c0d688a0

{
  "id": "ord_003",
  "jobName": "Каталог 100%",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.869825Z",
  "updatedAt": "2026-12-16T10:05:06.869825Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 4. Створення «Листівка_А»

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 300, "jobName": "Листівка_А"}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_004
etag: "ord_004-v1"
x-request-id: 1e71f7552ccb

{
  "id": "ord_004",
  "jobName": "Листівка_А",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:07.053937Z",
  "updatedAt": "2026-12-16T10:05:07.053937Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 5. Створення «Плакат»

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 300, "jobName": "Плакат"}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_005
etag: "ord_005-v1"
x-request-id: 27f40190e2fa

{
  "id": "ord_005",
  "jobName": "Плакат",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:07.236003Z",
  "updatedAt": "2026-12-16T10:05:07.236003Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 6. Підтвердження ord_001

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "confirmed"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_001-v2"
x-request-id: 48c12e8af24f

{
  "id": "ord_001",
  "jobName": "Буклет весна",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "confirmed",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.479464Z",
  "updatedAt": "2026-12-16T10:05:07.419308Z",
  "version": 2,
  "allowedTransitions": [
    "cancelled",
    "printing"
  ]
}
```

## 7. Підтвердження ord_002

```http
POST /orders/ord_002/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "confirmed"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_002-v2"
x-request-id: 39d59f399d46

{
  "id": "ord_002",
  "jobName": "Буклет літо",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "confirmed",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.688022Z",
  "updatedAt": "2026-12-16T10:05:07.603217Z",
  "version": 2,
  "allowedTransitions": [
    "cancelled",
    "printing"
  ]
}
```

## 8. Запуск друку ord_002

```http
POST /orders/ord_002/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "printing"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_002-v3"
x-request-id: a6c7e4a32267

{
  "id": "ord_002",
  "jobName": "Буклет літо",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "printing",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.688022Z",
  "updatedAt": "2026-12-16T10:05:07.787202Z",
  "version": 3,
  "allowedTransitions": [
    "ready"
  ]
}
```

## 9. ДО перезапуску: список

```http
GET /orders?limit=100 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 8c2640950376

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет весна",
      "status": "confirmed",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.479464Z"
    },
    {
      "id": "ord_002",
      "jobName": "Буклет літо",
      "status": "printing",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.688022Z"
    },
    {
      "id": "ord_003",
      "jobName": "Каталог 100%",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.869825Z"
    },
    {
      "id": "ord_004",
      "jobName": "Листівка_А",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:07.053937Z"
    },
    {
      "id": "ord_005",
      "jobName": "Плакат",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:07.236003Z"
    }
  ],
  "nextCursor": null
}
```

## 10. ДО перезапуску: історія ord_002

```http
GET /orders/ord_002/transitions HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: f07b3d2b1c48

[
  {
    "id": 2,
    "fromStatus": null,
    "toStatus": "draft",
    "at": "2026-12-16T10:05:06.688022Z",
    "actor": "client",
    "reason": null
  },
  {
    "id": 7,
    "fromStatus": "draft",
    "toStatus": "confirmed",
    "at": "2026-12-16T10:05:07.603217Z",
    "actor": "manager",
    "reason": null
  },
  {
    "id": 8,
    "fromStatus": "confirmed",
    "toStatus": "printing",
    "at": "2026-12-16T10:05:07.787202Z",
    "actor": "operator",
    "reason": null
  }
]
```

## 11. ПІСЛЯ перезапуску: список

```http
GET /orders?limit=100 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: a4d1fa7f8071

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет весна",
      "status": "confirmed",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.479464Z"
    },
    {
      "id": "ord_002",
      "jobName": "Буклет літо",
      "status": "printing",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.688022Z"
    },
    {
      "id": "ord_003",
      "jobName": "Каталог 100%",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.869825Z"
    },
    {
      "id": "ord_004",
      "jobName": "Листівка_А",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:07.053937Z"
    },
    {
      "id": "ord_005",
      "jobName": "Плакат",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:07.236003Z"
    }
  ],
  "nextCursor": null
}
```

## 12. ПІСЛЯ перезапуску: історія ord_002

```http
GET /orders/ord_002/transitions HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 1852c011eaf0

[
  {
    "id": 2,
    "fromStatus": null,
    "toStatus": "draft",
    "at": "2026-12-16T10:05:06.688022Z",
    "actor": "client",
    "reason": null
  },
  {
    "id": 7,
    "fromStatus": "draft",
    "toStatus": "confirmed",
    "at": "2026-12-16T10:05:07.603217Z",
    "actor": "manager",
    "reason": null
  },
  {
    "id": 8,
    "fromStatus": "confirmed",
    "toStatus": "printing",
    "at": "2026-12-16T10:05:07.787202Z",
    "actor": "operator",
    "reason": null
  }
]
```

## 13. Пошук q=буклет (регістр не важливий)

```http
GET /orders?q=%D0%B1%D1%83%D0%BA%D0%BB%D0%B5%D1%82 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 2a0d1163662a

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет весна",
      "status": "confirmed",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.479464Z"
    },
    {
      "id": "ord_002",
      "jobName": "Буклет літо",
      "status": "printing",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.688022Z"
    }
  ],
  "nextCursor": null
}
```

## 14. Пошук q=% (шукається буквально)

```http
GET /orders?q=%25 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 7ab9890ac093

{
  "items": [
    {
      "id": "ord_003",
      "jobName": "Каталог 100%",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.869825Z"
    }
  ],
  "nextCursor": null
}
```

## 15. Пошук + фільтр: q=буклет, status=confirmed

```http
GET /orders?q=%D0%B1%D1%83%D0%BA%D0%BB%D0%B5%D1%82&status=confirmed HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 8d39a6f29c31

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет весна",
      "status": "confirmed",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.479464Z"
    }
  ],
  "nextCursor": null
}
```

## 16. Фільтр: status=confirmed або printing

```http
GET /orders?status=confirmed&status=printing HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 10da0707a406

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет весна",
      "status": "confirmed",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.479464Z"
    },
    {
      "id": "ord_002",
      "jobName": "Буклет літо",
      "status": "printing",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.688022Z"
    }
  ],
  "nextCursor": null
}
```

## 17. Пагінація: сторінка 1 (limit=2)

```http
GET /orders?limit=2 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 89367bba282c

{
  "items": [
    {
      "id": "ord_001",
      "jobName": "Буклет весна",
      "status": "confirmed",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.479464Z"
    },
    {
      "id": "ord_002",
      "jobName": "Буклет літо",
      "status": "printing",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.688022Z"
    }
  ],
  "nextCursor": "WyIyMDI2LTEyLTE2VDEwOjA1OjA2LjY4ODAyMiswMDowMCIsIDJd"
}
```

## 18. Новий запис між запитами

```http
POST /orders HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"customer": "ТОВ Вигадана Друкарня", "format": "A5", "paperGradeId": "coated-130", "quantity": 300, "jobName": "Новий між сторінками"}

HTTP/1.1 201 Created
content-type: application/json
location: /orders/ord_006
etag: "ord_006-v1"
x-request-id: ba9715eebc1c

{
  "id": "ord_006",
  "jobName": "Новий між сторінками",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "draft",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:10.267464Z",
  "updatedAt": "2026-12-16T10:05:10.267464Z",
  "version": 1,
  "allowedTransitions": [
    "cancelled",
    "confirmed"
  ]
}
```

## 19. Пагінація: сторінка 2 (limit=2)

```http
GET /orders?limit=2&cursor=WyIyMDI2LTEyLTE2VDEwOjA1OjA2LjY4ODAyMiswMDowMCIsIDJd HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 0c101be0f140

{
  "items": [
    {
      "id": "ord_003",
      "jobName": "Каталог 100%",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:06.869825Z"
    },
    {
      "id": "ord_004",
      "jobName": "Листівка_А",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:07.053937Z"
    }
  ],
  "nextCursor": "WyIyMDI2LTEyLTE2VDEwOjA1OjA3LjA1MzkzNyswMDowMCIsIDRd"
}
```

## 20. Пагінація: сторінка 3 (limit=2)

```http
GET /orders?limit=2&cursor=WyIyMDI2LTEyLTE2VDEwOjA1OjA3LjA1MzkzNyswMDowMCIsIDRd HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 70fc385bc9f2

{
  "items": [
    {
      "id": "ord_005",
      "jobName": "Плакат",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:07.236003Z"
    },
    {
      "id": "ord_006",
      "jobName": "Новий між сторінками",
      "status": "draft",
      "quantity": 300,
      "createdAt": "2026-12-16T10:05:10.267464Z"
    }
  ],
  "nextCursor": null
}
```

## 21. Стан ord_001 перед збоєм

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v2"
x-request-id: c1af83696745

{
  "id": "ord_001",
  "jobName": "Буклет весна",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "confirmed",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.479464Z",
  "updatedAt": "2026-12-16T10:05:07.419308Z",
  "version": 2,
  "allowedTransitions": [
    "cancelled",
    "printing"
  ]
}
```

## 22. Перехід confirmed → printing при збої журналу

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "printing"}

HTTP/1.1 500 Internal Server Error
content-type: application/problem+json

{
  "type": "/problems/internal",
  "title": "Внутрішня помилка сервера",
  "status": 500,
  "instance": "/orders/ord_001/transitions",
  "detail": "Спробуйте пізніше; для звернення назвіть значення X-Request-Id"
}
```

## 23. Стан ord_001 після збою

```http
GET /orders/ord_001 HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
etag: "ord_001-v2"
x-request-id: db2c9e3ba58d

{
  "id": "ord_001",
  "jobName": "Буклет весна",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "confirmed",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.479464Z",
  "updatedAt": "2026-12-16T10:05:07.419308Z",
  "version": 2,
  "allowedTransitions": [
    "cancelled",
    "printing"
  ]
}
```

## 24. Журнал ord_001 після збою

```http
GET /orders/ord_001/transitions HTTP/1.1
Accept: application/json
X-API-Key: test-***-key

HTTP/1.1 200 OK
content-type: application/json
x-request-id: 6f17ce7f41de

[
  {
    "id": 1,
    "fromStatus": null,
    "toStatus": "draft",
    "at": "2026-12-16T10:05:06.479464Z",
    "actor": "client",
    "reason": null
  },
  {
    "id": 6,
    "fromStatus": "draft",
    "toStatus": "confirmed",
    "at": "2026-12-16T10:05:07.419308Z",
    "actor": "manager",
    "reason": null
  }
]
```

## 25. Той самий перехід після усунення збою

```http
POST /orders/ord_001/transitions HTTP/1.1
Accept: application/json
Content-Type: application/json
X-API-Key: test-***-key

{"to": "printing"}

HTTP/1.1 201 Created
content-type: application/json
etag: "ord_001-v3"
x-request-id: 81492c01a344

{
  "id": "ord_001",
  "jobName": "Буклет весна",
  "customer": "ТОВ Вигадана Друкарня",
  "format": "A5",
  "widthMm": 148,
  "heightMm": 210,
  "paperGradeId": "coated-130",
  "quantity": 300,
  "printedQuantity": null,
  "note": null,
  "status": "printing",
  "owner": "client",
  "createdAt": "2026-12-16T10:05:06.479464Z",
  "updatedAt": "2026-12-16T10:05:11.684279Z",
  "version": 3,
  "allowedTransitions": [
    "ready"
  ]
}
```
