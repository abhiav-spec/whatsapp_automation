"""Text that users type, cleaned and checked the same way everywhere."""

from typing import Annotated

from pydantic import Field, StringConstraints

NO_CONTROL_CHARACTERS = r"^[^\x00-\x1f\x7f]*$"  # PostgreSQL refuses a zero byte

Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=254,
        pattern=r"^[^@\s\x00-\x1f]+@[^@\s\x00-\x1f]+\.[^@\s\x00-\x1f]+$",
    ),
    Field(examples=["name@example.com"]),
]

Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100, pattern=NO_CONTROL_CHARACTERS),
]
TagName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50, pattern=NO_CONTROL_CHARACTERS),
]
Note = Annotated[
    str,
    # Like the others, but new lines and tabs are allowed.
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=500, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f\x7f]*$"
    ),
]
SearchText = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=100, pattern=NO_CONTROL_CHARACTERS)
]
