"""Speed, waiting times and reasons."""

from datetime import timedelta

PER_SECOND = 5
PUBLISH_EVERY = timedelta(seconds=1)
CHECK_EVERY = timedelta(minutes=1)
PUBLISH_AGAIN_AFTER = timedelta(minutes=10)  # the task was probably lost
STUCK_AFTER = timedelta(minutes=5)  # much longer than one try can take
TEST_VALID_FOR = timedelta(hours=1)
SENDERS_AT_ONCE = 10

WAIT_BEFORE_RETRY = (1, 5, 15, 60)  # minutes, after the first, second... try
NO_CONNECTION_WAIT = timedelta(minutes=1)

TEMPLATE_PROBLEM = "template_problem"
TEMPLATE_CHANGED = "template_changed"
UNKNOWN_ERROR = "unknown_error"
