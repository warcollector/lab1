"""Помилки у форматі Problem Details (RFC 9457): application/problem+json."""
import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import Match
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

PROBLEM = "application/problem+json"


class ApiProblem(Exception):
    def __init__(self, status: int, title: str, detail: str = "", type_: str = "about:blank", **extra):
        self.status, self.title, self.detail, self.type, self.extra = status, title, detail, type_, extra


def _body(status, title, detail, type_, instance, **extra):
    body = {"type": type_, "title": title, "status": status, "instance": instance}
    if detail:
        body["detail"] = detail
    body.update(extra)
    return body


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiProblem)
    async def _problem(request: Request, exc: ApiProblem):
        return JSONResponse(
            _body(exc.status, exc.title, exc.detail, exc.type, request.url.path, **exc.extra),
            status_code=exc.status, media_type=PROBLEM,
            headers={"WWW-Authenticate": 'ApiKey realm="print-api"'} if exc.status == 401 else None,
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException):
        """Усі інші HTTP-помилки фреймворку (400 розбору тіла, 404 маршруту, 405) теж як problem+json."""
        headers = dict(exc.headers or {})
        if exc.status_code == 405:  # Allow має перелічити всі методи шляху, а не лише першого маршруту
            methods = set()
            for route in request.app.routes:
                if getattr(route, "methods", None) and route.matches(request.scope)[0] != Match.NONE:
                    methods |= route.methods
            headers["Allow"] = ", ".join(sorted(methods))
        detail = exc.detail if isinstance(exc.detail, str) else ""
        return JSONResponse(_body(exc.status_code, HTTPStatus(exc.status_code).phrase, detail, "about:blank",
                                  request.url.path), status_code=exc.status_code, media_type=PROBLEM,
                            headers=headers)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        """Внутрішня помилка: у журнал — тип і шлях (без тіла запиту й секретів), клієнту — загальна відповідь."""
        logging.getLogger("print-api").error("unhandled %s at %s %s", type(exc).__name__, request.method,
                                             request.url.path)
        return JSONResponse(_body(500, "Внутрішня помилка сервера", "Спробуйте пізніше; для звернення "
                                  "назвіть значення X-Request-Id", "/problems/internal", request.url.path),
                            status_code=500, media_type=PROBLEM)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        errors = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]
        return JSONResponse(
            _body(422, "Невалідні дані запиту", "", "/problems/validation", request.url.path, errors=errors),
            status_code=422, media_type=PROBLEM,
        )


def not_found(what: str) -> ApiProblem:
    return ApiProblem(404, "Не знайдено", f"{what} не існує", "/problems/not-found")
