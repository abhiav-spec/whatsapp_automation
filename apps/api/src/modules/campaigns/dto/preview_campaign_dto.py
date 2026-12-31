"""What would happen if the draft were confirmed now."""

from decimal import Decimal

from pydantic import BaseModel


class BlockedDto(BaseModel):
    no_consent: int
    opted_out: int
    weekly_limit: int


class SampleDto(BaseModel):
    header: str
    body: str
    footer: str
    buttons: list[str]


class PreviewDto(BaseModel):
    can_confirm: bool
    problems: list[str]  # template_problem, missing_variables, no_audience, no_customers
    missing_variables: list[str]
    customers: int  # with the chosen tags
    eligible: int  # who would get the message
    blocked: BlockedDto
    sample: SampleDto
    estimated_cost: Decimal  # rupees, with GST
    days_needed: int  # because of Meta's daily limit
