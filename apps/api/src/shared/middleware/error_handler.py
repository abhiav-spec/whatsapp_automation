"""One error format. Private details go to the logs, never to the user."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from shared.dto.error_dto import ErrorBody, ErrorDto
from shared.errors.app_errors import AppError
from shared.logger.logger import request_id_var

log = logging.getLogger("api")


def _answer(status: int, code: str, message: str, fields: dict[str, str] | None = None) -> JSONResponse:
    body = ErrorBody(code=code, message=message, fields=fields, request_id=request_id_var.get())
    return JSONResponse(ErrorDto(error=body).model_dump(exclude_none=True), status_code=status)


async def _app_error(_: Request, error: AppError) -> JSONResponse:
    return _answer(error.status, error.code, error.message)


async def _wrong_input(_: Request, error: RequestValidationError) -> JSONResponse:
    # Only the field name and the reason. The value itself could be a password.
    fields = {".".join(map(str, e["loc"][1:])) or str(e["loc"][0]): e["msg"] for e in error.errors()}
    return _answer(422, "wrong_input", "Some details are missing or wrong.", fields)


async def _http_error(_: Request, error: HTTPException) -> JSONResponse:
    names = {404: "not_found", 405: "method_not_allowed"}
    return _answer(error.status_code, names.get(error.status_code, "http_error"), str(error.detail))


async def _unexpected(_: Request, error: Exception) -> JSONResponse:
    log.error("Unexpected error: %s", type(error).__name__)
    return _answer(500, "server_error", "Something went wrong. Please try again.")


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(RequestValidationError, _wrong_input)
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected)
