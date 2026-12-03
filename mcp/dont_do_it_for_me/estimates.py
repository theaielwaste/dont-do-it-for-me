"""Lesson time estimates.

Baselines are for an intermediate learner with no history: quick 5, standard
15, deep 30. Skill and pace scale those numbers. The menu shows the scaled
number, not the baseline.
"""

from __future__ import annotations

import statistics

BASE_MINUTES = {"quick": 5, "standard": 15, "deep": 30}
SKILL_FACTOR = {
    "basic": 1.5,
    "intermediate": 1.0,
    "advanced": 0.75,
    "expert": 0.6,
}
PACE_MIN = 0.5
PACE_MAX = 2.0
PACE_MIN_SAMPLES = 2
PACE_WINDOW = 8
DO_IT_DIVISOR = 3

DEPTHS = ("quick", "standard", "deep")
SKILL_LEVELS = ("basic", "intermediate", "advanced", "expert")


def round_minutes(value: float) -> int:
    """Round half up to the nearest minute, and never below 1."""
    return max(1, int(value + 0.5))


def pace_factor(samples: list[tuple[int, int]]) -> float:
    """Median of actual/estimated, after at least two usable samples.

    One lesson is not enough signal. Fewer than two samples keeps the factor
    at 1. The result is clamped so one bad afternoon cannot explode the menu.
    """
    ratios = [actual / estimated for estimated, actual in samples if estimated > 0 and actual > 0]
    if len(ratios) < PACE_MIN_SAMPLES:
        return 1.0
    return min(PACE_MAX, max(PACE_MIN, float(statistics.median(ratios))))


def scaled_minutes(depth: str, skill_level: str | None, samples: list[tuple[int, int]]) -> int:
    if depth not in BASE_MINUTES:
        raise ValueError(f"depth must be one of: {', '.join(DEPTHS)}")
    level = skill_level or "intermediate"
    if level not in SKILL_FACTOR:
        raise ValueError(f"skill_level must be one of: {', '.join(SKILL_LEVELS)}")
    return round_minutes(BASE_MINUTES[depth] * SKILL_FACTOR[level] * pace_factor(samples))


def do_it_for_me_minutes(quick_minutes: int) -> int:
    """Doing the step is shorter than learning it. Still at least a minute."""
    return round_minutes(quick_minutes / DO_IT_DIVISOR)


def estimate_menu(
    skill_level: str | None,
    samples: list[tuple[int, int]],
    *,
    assumed_level: bool,
) -> dict:
    level = skill_level or "intermediate"
    factor = pace_factor(samples)
    lessons = {depth: scaled_minutes(depth, level, samples) for depth in DEPTHS}
    usable = [pair for pair in samples if pair[0] > 0 and pair[1] > 0]
    if assumed_level:
        level_note = "no skill level yet, using intermediate"
    else:
        level_note = level
    if len(usable) < PACE_MIN_SAMPLES:
        pace_note = f"pace x1 from {len(usable)} completed lesson(s); need {PACE_MIN_SAMPLES} before times move"
    else:
        pace_note = f"pace x{factor:.2f} from {min(len(usable), PACE_WINDOW)} completed lessons"
    return {
        "skill_level": level,
        "assumed_skill_level": assumed_level,
        "skill_factor": SKILL_FACTOR[level],
        "pace_factor": factor,
        "pace_samples": min(len(usable), PACE_WINDOW),
        "do_it_for_me_minutes": do_it_for_me_minutes(lessons["quick"]),
        "lessons": lessons,
        "basis": (
            f"baselines quick {BASE_MINUTES['quick']}, standard {BASE_MINUTES['standard']}, "
            f"deep {BASE_MINUTES['deep']}; skill {level_note} x{SKILL_FACTOR[level]}; {pace_note}"
        ),
    }
