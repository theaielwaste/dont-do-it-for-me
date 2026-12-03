from dont_do_it_for_me.estimates import (
    do_it_for_me_minutes,
    estimate_menu,
    pace_factor,
    scaled_minutes,
)


def test_intermediate_baselines_with_no_history():
    assert scaled_minutes("quick", "intermediate", []) == 5
    assert scaled_minutes("standard", "intermediate", []) == 15
    assert scaled_minutes("deep", "intermediate", []) == 30


def test_skill_scales_the_baseline():
    assert scaled_minutes("quick", "basic", []) == 8
    assert scaled_minutes("standard", "basic", []) == 23
    assert scaled_minutes("deep", "expert", []) == 18
    assert scaled_minutes("standard", "advanced", []) == 11


def test_one_sample_does_not_move_the_pace():
    samples = [(10, 30)]
    assert pace_factor(samples) == 1.0
    assert scaled_minutes("standard", "intermediate", samples) == 15


def test_two_slow_lessons_stretch_later_estimates():
    samples = [(10, 20), (10, 20)]
    assert pace_factor(samples) == 2.0
    assert scaled_minutes("quick", "basic", samples) == 15


def test_pace_is_clamped():
    assert pace_factor([(10, 100), (10, 100)]) == 2.0
    assert pace_factor([(10, 1), (10, 1)]) == 0.5


def test_do_it_for_me_is_about_a_third_of_quick():
    assert do_it_for_me_minutes(5) == 2
    assert do_it_for_me_minutes(8) == 3
    assert do_it_for_me_minutes(1) == 1


def test_missing_skill_level_uses_intermediate_and_says_so():
    menu = estimate_menu(None, [], assumed_level=True)
    assert menu["assumed_skill_level"] is True
    assert menu["lessons"]["standard"] == 15
    assert "intermediate" in menu["basis"]
