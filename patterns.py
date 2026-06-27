"""
Realistic commit scheduling via statistical models.

Uses a Dirichlet-Multinomial model so some days are busy and others
are quiet — matching how real developers actually work.
"""

import numpy as np
from datetime import date, datetime, timedelta
from typing import List, Set

# Monday=0 … Sunday=6
_DAY_WEIGHTS = np.array([1.0, 1.1, 1.05, 0.95, 0.75, 0.15, 0.08])

# Hour-of-day weights: peaks at late morning / early afternoon, lunch dip, late-night trickle
_HOUR_WEIGHTS = np.array([
    0.01, 0.01, 0.01, 0.01,   # 0-3
    0.01, 0.01, 0.02, 0.05,   # 4-7
    0.12, 0.18, 0.20, 0.18,   # 8-11  (morning peak)
    0.08, 0.14, 0.16, 0.14,   # 12-15 (lunch dip then afternoon)
    0.10, 0.07, 0.04, 0.02,   # 16-19
    0.01, 0.01, 0.02, 0.03,   # 20-23 (late-night trickle)
], dtype=float)
_HOUR_WEIGHTS /= _HOUR_WEIGHTS.sum()


def _commit_time(d: date, rng: np.random.Generator) -> datetime:
    hour = int(rng.choice(24, p=_HOUR_WEIGHTS))
    minute = int(rng.integers(0, 60))
    second = int(rng.integers(0, 60))
    return datetime(d.year, d.month, d.day, hour, minute, second)


def generate_schedule(
    start: date,
    end: date,
    total: int,
    blocked: Set[date] = None,
    seed: int = None,
) -> List[datetime]:
    """
    Return a sorted list of commit datetimes spread realistically across [start, end].

    Dirichlet concentration < 1 → overdispersed → bursty days with quiet gaps,
    weighted toward weekdays and work hours.
    """
    rng = np.random.default_rng(seed)
    blocked = blocked or set()

    days: List[date] = []
    weights: List[float] = []
    d = start
    while d <= end:
        if d not in blocked:
            days.append(d)
            weights.append(_DAY_WEIGHTS[d.weekday()])
        d += timedelta(days=1)

    if not days or total == 0:
        return []

    w = np.array(weights, dtype=float)
    w /= w.sum()

    probs = rng.dirichlet(0.4 * w * len(days))
    per_day = rng.multinomial(total, probs)

    schedule: List[datetime] = []
    for day, n in zip(days, per_day):
        for _ in range(n):
            schedule.append(_commit_time(day, rng))

    schedule.sort()
    return schedule
