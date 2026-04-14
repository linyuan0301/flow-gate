"""Flow Score calculation logic."""

from typing import Optional

ACTIVITY_BASE: dict[str, int] = {
    "deep_work": 70,
    "creative": 65,
    "social": 50,
    "shallow": 40,
    "rest": 30,
}

ENERGY_MULTIPLIER: dict[int, float] = {
    1: 0.6,
    2: 0.75,
    3: 1.0,
    4: 1.15,
    5: 1.3,
}

SOCIAL_DELTA: dict[str, float] = {
    "social": -20,
    "rest": +15,
    "deep_work": +5,
    "creative": +5,
    "shallow": 0,
}


def continuity_bonus(minutes_since_switch: int) -> float:
    """+5 per full 25-minute block, capped at +20."""
    blocks = minutes_since_switch // 25
    return min(blocks * 5, 20)


def fragmentation_penalty(prev_minutes_since_switch: Optional[int]) -> float:
    """−15 if the previous session's gap was < 10 minutes."""
    if prev_minutes_since_switch is not None and prev_minutes_since_switch < 10:
        return 15.0
    return 0.0


def compute_flow_score(
    activity_type: str,
    minutes_since_switch: int,
    energy_level: int,
    prev_minutes_since_switch: Optional[int] = None,
) -> float:
    base = ACTIVITY_BASE.get(activity_type, 40)
    bonus = continuity_bonus(minutes_since_switch)
    penalty = fragmentation_penalty(prev_minutes_since_switch)
    multiplier = ENERGY_MULTIPLIER.get(energy_level, 1.0)

    raw = (base + bonus - penalty) * multiplier
    return round(max(0.0, min(100.0, raw)), 1)


def compute_social_balance(
    current_balance: float,
    activity_type: str,
) -> float:
    delta = SOCIAL_DELTA.get(activity_type, 0)
    new_balance = current_balance + delta
    return round(max(-100.0, min(100.0, new_balance)), 1)
