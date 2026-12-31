"""Rupees with GST."""

from decimal import ROUND_HALF_UP, Decimal

from modules.campaigns.constants.campaign_constants import GST


def estimate_cost(messages: int, rate: Decimal) -> Decimal:
    return (messages * rate * (1 + GST)).quantize(Decimal("0.01"), ROUND_HALF_UP)
