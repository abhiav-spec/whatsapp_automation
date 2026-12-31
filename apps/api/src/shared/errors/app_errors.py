"""Errors a user may see. The message must never contain private details."""


class AppError(Exception):
    status = 400
    code = "bad_request"
    message = "The request could not be completed."

    def __init__(self, message: str | None = None, *, code: str | None = None) -> None:
        self.message = message or self.message
        self.code = code or self.code
        super().__init__(self.message)


class NotLoggedIn(AppError):
    status, code, message = 401, "not_logged_in", "Please log in."


class NotAllowed(AppError):
    status, code, message = 403, "not_allowed", "You are not allowed to do this."


class NotFound(AppError):
    status, code, message = 404, "not_found", "Not found."


class RuleBroken(AppError):
    status, code = 422, "rule_broken"


class FileTooLarge(AppError):
    status, code, message = 413, "file_too_large", "The file is too large."


class TooManyRequests(AppError):
    status, code, message = 429, "too_many_requests", "Too many tries. Please wait and try again."


class NotAvailable(AppError):
    status, code, message = 503, "not_available", "This does not work right now. Please try again later."
