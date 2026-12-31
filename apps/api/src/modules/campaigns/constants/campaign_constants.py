"""Limits and times."""

from datetime import timedelta
from decimal import Decimal

GST = Decimal("0.18")
MAX_TESTS = 10  # for one campaign, so that tests are not used to message customers
LATEST_START = timedelta(days=90)
CHECK_EVERY = timedelta(minutes=1)

PAUSED_BY_USER = "paused_by_user"
TEMPLATE_PROBLEM = "template_problem"
