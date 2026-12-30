"""Make a random first password."""

import secrets

# Without letters and digits that look alike, such as l and 1, or o and 0.
LETTERS = "abcdefghjkmnpqrstuvwxyz23456789"


def new_temporary_password() -> str:
    """Four groups of four, such as k7mq-x2vd-9hfa-tw3n. About 79 bits."""
    return "-".join("".join(secrets.choice(LETTERS) for _ in range(4)) for _ in range(4))
