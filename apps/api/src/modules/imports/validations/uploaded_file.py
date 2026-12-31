"""Take the file out of the request."""

from fastapi import Request
from starlette.datastructures import UploadFile

from modules.imports.constants.import_constants import MAX_FILE_BYTES
from shared.errors.app_errors import FileTooLarge, RuleBroken

FORM_EXTRA = 10_000  # the lines around the file in the request
FILE_IN_DOCS = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {"file": {"type": "string", "format": "binary"}},
                }
            }
        },
    }
}


async def read_uploaded_file(request: Request) -> tuple[bytes, str]:
    """Return the content and the file name.

    FastAPI's own file parameter would read the whole file before the login is checked.
    Here, the size is checked before anything is read.
    """
    length = request.headers.get("content-length", "")
    if not length.isdecimal():
        raise RuleBroken("Send the size of the file.", code="wrong_input")
    if int(length) > MAX_FILE_BYTES + FORM_EXTRA:
        raise FileTooLarge("The file can have at most 10 MB.")
    async with request.form(max_files=1, max_fields=1) as form:
        file = form.get("file")
        if not isinstance(file, UploadFile) or not file.filename:
            raise RuleBroken("Choose a file.", code="wrong_input")
        return await file.read(), file.filename
