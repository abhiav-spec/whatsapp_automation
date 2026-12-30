"""Find out which database rule refused a change."""

from sqlalchemy.exc import IntegrityError


def broken_rule(error: IntegrityError) -> str | None:
    """The name of the constraint or unique index, such as users_email_unique."""
    diagnosis = getattr(error.orig, "diag", None)
    return diagnosis.constraint_name if diagnosis else None
