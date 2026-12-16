from datetime import date
from unittest.mock import patch

import pytest

from app import config
from app.game_rules import (
    calculate_max_hp,
    calculate_dmg_from_minutes,
    final_minutes_per_hp,
    calculate_monster_state,
    evaluate_passed_exam_badges,
    evaluate_streak_badges,
    evaluate_study_time_badges,
    update_streak,
    calcola_medie,
)

def test_calculate_max_hp_valid():
    assert calculate_max_hp(cfu=6, hp_per_cfu=10) == 60


@pytest.mark.parametrize("cfu_invalido", [-1, 0, 31, 50])
def test_calculate_max_hp_invalid_raises_value_error(cfu_invalido):
    with pytest.raises(ValueError, match="CFU deve essere compreso tra 1 e 30"):
        calculate_max_hp(cfu=cfu_invalido, hp_per_cfu=10)


def test_final_minutes_per_hp_valid():
    assert final_minutes_per_hp(30) == 30


@pytest.mark.parametrize("min_invalido", [4, 121, 0])
def test_final_minutes_per_hp_invalid_raises_value_error(min_invalido):
    with pytest.raises(ValueError, match="I minuti per HP devono essere compresi tra"):
        final_minutes_per_hp(min_invalido)


def test_calculate_dmg_from_minutes():
    assert calculate_dmg_from_minutes(completed_minutes=90, minutes_per_hp=30) == 3
    assert calculate_dmg_from_minutes(completed_minutes=45, minutes_per_hp=30) == 1


def test_calculate_dmg_from_minutes_negative():
    with pytest.raises(ValueError, match="completed_minutes deve essere maggiore o uguale a 0"):
        calculate_dmg_from_minutes(completed_minutes=-10, minutes_per_hp=30)


def test_monster_state_is_passed():
    max_hp, rem_hp, state = calculate_monster_state(
        cfu=6, completed_minutes=10, is_passed=True, minutes_per_hp=30, hp_per_cfu=10
    )
    assert max_hp == 60
    assert rem_hp == 0
    assert state == "sconfitto"


def test_monster_state_indebolito():
    max_hp, rem_hp, state = calculate_monster_state(
        cfu=3, completed_minutes=400, is_passed=False, minutes_per_hp=10, hp_per_cfu=10
    )
    assert max_hp == 30
    assert rem_hp == 1
    assert state == "indebolito"


def test_monster_state_vivo():
    max_hp, rem_hp, state = calculate_monster_state(
        cfu=10, completed_minutes=60, is_passed=False, minutes_per_hp=30, hp_per_cfu=10
    )
    assert max_hp == 100
    assert rem_hp == 98
    assert state == "vivo"


def _patch_today(monkeypatch, fake_today: date):
    class FakeDate(date):
        @classmethod
        def today(cls) -> date:
            return fake_today

    monkeypatch.setattr("app.game_rules.date", FakeDate)


def test_update_streak_first_study_session(monkeypatch):
    _patch_today(monkeypatch, date(2026, 12, 12))

    result = update_streak(last_study_at=None, current_streak=0)

    assert result == 1


def test_update_streak_consecutive_day_increments(monkeypatch):
    _patch_today(monkeypatch, date(2026, 12, 12))

    result = update_streak(last_study_at=date(2026, 12, 11), current_streak=4)

    assert result == 5


def test_update_streak_same_day_keeps_current_streak(monkeypatch):
    _patch_today(monkeypatch, date(2026, 12, 12))

    result = update_streak(last_study_at=date(2026, 12, 12), current_streak=4)

    assert result == 4


def test_update_streak_gap_of_more_than_one_day_resets_to_one(monkeypatch):
    _patch_today(monkeypatch, date(2026, 12, 12))

    result = update_streak(last_study_at=date(2026, 12, 9), current_streak=10)

    assert result == 1


def test_evaluate_streak_badges_below_thresholds():
    short_days = config.STREAK_SHORT_BADGE_DAYS

    badges = evaluate_streak_badges(
        current_streak=short_days - 1,
        unlocked_badges=[],
    )

    assert badges == []


def test_evaluate_streak_badges_unlocks_short_and_long_badges():
    short_days = config.STREAK_SHORT_BADGE_DAYS
    long_days = config.STREAK_LONG_BADGE_DAYS

    short_badges = evaluate_streak_badges(
        current_streak=short_days,
        unlocked_badges=[],
    )
    assert short_badges == ["streak_corta"]

    long_badges = evaluate_streak_badges(
        current_streak=long_days,
        unlocked_badges=[],
    )
    assert long_badges == ["streak_corta", "streak_lunga"]


def test_evaluate_streak_badges_skips_already_unlocked():
    long_days = config.STREAK_LONG_BADGE_DAYS

    badges = evaluate_streak_badges(
        current_streak=long_days,
        unlocked_badges=["streak_corta"],
    )

    assert badges == ["streak_lunga"]

    all_already_unlocked = evaluate_streak_badges(
        current_streak=long_days,
        unlocked_badges=["streak_corta", "streak_lunga"],
    )

    assert all_already_unlocked == []

def test_evaluate_passed_exam_badges_first_time():
    assert evaluate_passed_exam_badges(unlocked_badges=[]) == ["Primo_sangue"]


def test_evaluate_passed_exam_badges_already_unlocked():
    assert evaluate_passed_exam_badges(unlocked_badges=["Primo_sangue"]) == []


def test_evaluate_study_time_badges():
    minutes = config.TEN_HOURS_BADGE_MINUTES

    assert evaluate_study_time_badges(minutes - 1, unlocked_badges=[]) == []
    assert evaluate_study_time_badges(minutes, unlocked_badges=[]) == ["dieci_ore"]
    assert evaluate_study_time_badges(minutes * 2, unlocked_badges=["dieci_ore"]) == []




def test_calculate_grade_averages_when_no_passed_exams():
    exams = [
        {"cfu": 12, "grade": None, "passed": False, "honors": False},
        {"cfu": 6, "grade": 28, "passed": False, "honors": False},
    ]

    result = calcola_medie(exams)

    assert result == {
        "arithmetic_average": None,
        "weighted_average": None,
        "passed_exams_count": 0,
        "earned_cfu": 0,
        "honors_count": 0,
    }


def test_calculate_grade_averages_with_passed_and_honors():
    exams = [
        {"cfu": 12, "grade": 24, "passed": True, "honors": False},
        {"cfu": 6, "grade": 30, "passed": True, "honors": True},
        {"cfu": 12, "grade": 27, "passed": False, "honors": False},
    ]

    result = calcola_medie(exams)
    
    assert result["arithmetic_average"] == 27.0
    assert result["weighted_average"] == 26.0
    assert result["passed_exams_count"] == 2
    assert result["earned_cfu"] == 18
    assert result["honors_count"] == 1
