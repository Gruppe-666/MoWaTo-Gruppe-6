"""Module levels: the alarm levels ok, soft and hard and the rule behind them.

The agent uses the rule to decide whether to log or send mail, the frontend
uses it to colour the values. Because both import it from here, both always
judge a value the same way.
"""

OK = "ok"
SOFT = "soft"
HARD = "hard"

# The levels from good to bad. The further back, the worse.
LEVELS_FROM_GOOD_TO_BAD = [OK, SOFT, HARD]


def check_value(value, soft_limit, hard_limit):
    """Compares a value with the limits and returns the level."""
    if soft_limit >= hard_limit:
        raise ValueError("The soft limit must be lower than the hard limit.")
    if value > hard_limit:
        return HARD
    if value > soft_limit:
        return SOFT
    return OK
