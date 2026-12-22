from typing import Iterable

from app.config import (
    HP_PER_CFU,
    MAX_MINUTES_PER_HP,
    MINUTES_PER_HP,
    MIN_MINUTES_PER_HP,
    STREAK_LONG_BADGE_DAYS,
    STREAK_SHORT_BADGE_DAYS,
    TEN_HOURS_BADGE_MINUTES,
)
from datetime import date

def calculate_max_hp(cfu: int , hp_per_cfu = HP_PER_CFU) -> int:
    if cfu <= 0 or cfu > 30:
        raise ValueError("CFU deve essere compreso tra 1 e 30.")
    return cfu * hp_per_cfu

def calculate_dmg_from_minutes (completed_minutes : int , minutes_per_hp : int = MINUTES_PER_HP) -> int :
    if completed_minutes < 0:
        raise ValueError("completed_minutes deve essere maggiore o uguale a 0.")
    validated_minutes_per_hp = final_minutes_per_hp(minutes_per_hp)

    return completed_minutes // validated_minutes_per_hp

def final_minutes_per_hp(minutes_per_hp: int) -> int:
    if minutes_per_hp < MIN_MINUTES_PER_HP or minutes_per_hp > MAX_MINUTES_PER_HP:
        raise ValueError(
            f"I minuti per HP devono essere compresi tra {MIN_MINUTES_PER_HP} e {MAX_MINUTES_PER_HP}."
        )
    return minutes_per_hp


def calculate_monster_state(
    cfu: int,
    completed_minutes: int,
    is_passed: bool,
    minutes_per_hp: int = MINUTES_PER_HP,
    hp_per_cfu: int = HP_PER_CFU,
) -> tuple[int, int, str]:
    max_hp = calculate_max_hp(cfu=cfu, hp_per_cfu=hp_per_cfu)
    damage = calculate_dmg_from_minutes(
        completed_minutes=completed_minutes,
        minutes_per_hp=minutes_per_hp,
    )

    if is_passed:
        return max_hp, 0, "sconfitto"

    remaining_hp = max_hp - damage
    if remaining_hp <= 1:
        return max_hp, 1, "indebolito"
    
    return max_hp, remaining_hp, "vivo"

def update_streak(last_study_at: date | None, current_streak: int, today: date | None = None) -> int:
    today = today or date.today()
    if last_study_at is None:
        return 1
    days_difference = (today - last_study_at).days
    if days_difference == 1:
        return current_streak + 1
    elif days_difference > 1:
        return 1
    else:
        return current_streak

def evaluate_streak_badges(current_streak: int, unlocked_badges: Iterable[str]) -> list[str]:
    new_badges = []
    if current_streak >= STREAK_SHORT_BADGE_DAYS and "streak_corta" not in unlocked_badges:
        new_badges.append("streak_corta")
    if current_streak >= STREAK_LONG_BADGE_DAYS and "streak_lunga" not in unlocked_badges:
        new_badges.append("streak_lunga")
    return new_badges

def evaluate_passed_exam_badges(unlocked_badges: Iterable[str]) -> list[str]:
    if "Primo_sangue" not in unlocked_badges:
        return ["Primo_sangue"]
    return []


def evaluate_study_time_badges(total_study_minutes: int, unlocked_badges: Iterable[str]) -> list[str]:
    if total_study_minutes >= TEN_HOURS_BADGE_MINUTES and "dieci_ore" not in unlocked_badges:
        return ["dieci_ore"]
    return []

def calcola_medie(exams: list[dict]) -> dict:

    valid_exams = [
        exam for exam in exams
        if exam.get("passed") and exam.get("grade") is not None and exam.get("cfu", 0) > 0
    ]

    if not valid_exams:
        return {
            "arithmetic_average": None,
            "weighted_average": None,
            "passed_exams_count": 0,
            "earned_cfu": 0,
            "honors_count": 0,
        }

    total_grades = sum(exam["grade"] for exam in valid_exams)
    total_cfu = sum(exam["cfu"] for exam in valid_exams)
    weighted_sum = sum(exam["grade"] * exam["cfu"] for exam in valid_exams)
    honors_count = sum(1 for exam in valid_exams if exam.get("honors"))

    return {
        "arithmetic_average": round(total_grades / len(valid_exams), 2),
        "weighted_average": round(weighted_sum / total_cfu, 2),
        "passed_exams_count": len(valid_exams),
        "earned_cfu": total_cfu,
        "honors_count": honors_count,
    }
