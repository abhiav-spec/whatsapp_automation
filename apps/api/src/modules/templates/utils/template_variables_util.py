"""Find {{1}}, {{2}} or {{first_name}} in the text."""

import re

VARIABLE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")


def find_variables(text: str) -> list[str]:
    """Each name once. Numbers are sorted, because Meta expects their values in that order."""
    names = list(dict.fromkeys(VARIABLE.findall(text)))
    return sorted(names, key=int) if all(re.fullmatch("[0-9]+", name) for name in names) else names


def fill_variables(text: str, values: dict[str, str]) -> str:
    """The text as the customer sees it. A variable without a value stays visible."""
    return VARIABLE.sub(lambda found: values.get(found[1], found[0]), text)
