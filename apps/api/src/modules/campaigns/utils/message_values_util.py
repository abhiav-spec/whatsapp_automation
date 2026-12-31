"""The values of the variables for one customer."""

from modules.campaigns.validations.campaign_input import Variable


def missing_variables(needed: list[str], variables: dict[str, Variable]) -> list[str]:
    return [name for name in needed if name not in variables]


def values_for(
    needed: list[str], variables: dict[str, Variable], customer_name: str | None
) -> dict[str, str]:
    """A customer without a name gets the text instead. Variables with no setting are left out."""
    name = " ".join((customer_name or "").split())  # Meta refuses many spaces in a row
    return {
        key: name if variables[key].use == "customer_name" and name else variables[key].text
        for key in needed
        if key in variables
    }
