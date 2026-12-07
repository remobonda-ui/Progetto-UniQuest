from datetime import time
from typing import Iterable
from app.config import (
    HP_PER_CFU,
    MAX_MINUTES_PER_HP,
    MINUTES_PER_HP,
    MIN_MINUTES_PER_HP,
    STREAK_SHORT_BADGE_DAYS,
    STREAK_LONG_BADGE_DAYS,
    TEN_HOURS_BADGE_MINUTES
)

def final_minutes_per_hp(
    final_minutes_per_hp : int ,
)-> int:
    if final_minutes_per_hp < MIN_MINUTES_PER_HP:
        raise ValueError(f"Gli hp per minuto devono essere maggiori o uguali a {min_minutes_per_hp}.")
    if final_minutes_per_hp > MAX_MINUTES_PER_HP:
        raise ValueError(f"Gli hp per minuto devono essere minori o uguali a {max_minutes_per_hp}.")

    return final_minutes_per_hp

def calculate_max_hp(cfu: int , hp_per_cfu = HP_PER_CFU) -> int:
    if cfu <= 0 or cfu > 30:
        raise ValueError("CFU deve essere compreso tra 1 e 30.")
    return cfu * hp_per_cfu

def calculate_dmg_from_minutes (completed_minutes : int , minutes_per_hp : int = MINUTES_PER_HP) -> int :
    if completed_minutes < 0:
        raise ValueError("completed_minutes deve essere maggiore o uguale a 0.")
    finalMinutesPerHp = final_minutes_per_hp(minutes_per_hp)

    return completed_minutes // finalMinutesPerHp

def calculate_monster_state (
    cfu: int ,
    completed_minutes: int ,
    is_passed: bool ,
    minutes_per_hp: int = MINUTES_PER_HP ,
    hp_per_cfu: int = HP_PER_CFU ,
    min_minutes_per_hp: int = MIN_MINUTES_PER_HP,
) -> tuple[int , int , str]:
    if completed_minutes < 0:
        raise ValueError("completed_minutes deve essere maggiore o uguale a 0.")
    if minutes_per_hp <= 0 or minutes_per_hp < min_minutes_per_hp:
        raise ValueError(
            f"I minuti per HP devono essere maggiori o uguali a {min_minutes_per_hp}."
        )
    if minutes_per_hp > MAX_MINUTES_PER_HP:
        raise ValueError(
            f"I minuti per HP devono essere minori o uguali a {MAX_MINUTES_PER_HP}."
        )

    max_hp = calculate_max_hp(cfu=cfu, hp_per_cfu=hp_per_cfu)
    damage = completed_minutes // minutes_per_hp
    current_hp = max(1, max_hp - damage)
    if current_hp == 1 and is_passed:
        current_hp = 0
        status = "sconfitto"
    elif current_hp == 1:
        status = "indebolito"
    else:
        status = "vivo"

    return max_hp, current_hp, status