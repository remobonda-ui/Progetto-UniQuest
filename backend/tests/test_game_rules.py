import pytest


from app.game_rules import (
    calculate_max_hp,
    calculate_dmg_from_minutes,
    final_minutes_per_hp,
    calculate_monster_state,
)

MIN_MINUTES_PER_HP = 5
MAX_MINUTES_PER_HP = 60
HP_PER_CFU = 10
MINUTES_PER_HP = 30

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

def test_monster_state_indebolito_a_1_hp():
    max_hp, rem_hp, state = calculate_monster_state(
        cfu=6, completed_minutes=59 * 60, is_passed=False, minutes_per_hp=60, hp_per_cfu=10
    )
    assert rem_hp == 1
    assert state == "indebolito"    