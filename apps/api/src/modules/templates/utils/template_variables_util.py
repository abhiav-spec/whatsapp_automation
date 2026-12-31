"""Find {{1}}, {{2}} or {{first_name}} in the text."""

import re

VARIABLE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")


def find_variables(text: str) -> list[str]:
    """Each name once. Numbers are sorted, because Meta expects their values in that order."""
    names = list(dict.fromkeys(VARIABLE.findall(text)))
    return sorted(names, key=int) if all(re.fullmatch("[0-9]+", name) for name in names) else names
