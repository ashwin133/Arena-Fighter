import math

import pytest

from training.action_mapping import (
    N_ACTIONS,
    action_to_control,
)


def test_action_count_is_18():
    assert N_ACTIONS == 18


def test_idle_no_fire():
    out = action_to_control(0)
    assert out.move_x == 0.0
    assert out.move_y == 0.0
    assert out.fire is False


def test_idle_with_fire():
    out = action_to_control(9)
    assert out.move_x == 0.0
    assert out.move_y == 0.0
    assert out.fire is True


def test_cardinal_directions_have_unit_magnitude():
    # N=1, E=3, S=5, W=7
    for action_id in (1, 3, 5, 7):
        out = action_to_control(action_id)
        assert math.isclose(math.hypot(out.move_x, out.move_y), 1.0)
        assert out.fire is False


def test_diagonal_directions_have_unit_magnitude():
    # NE=2, SE=4, SW=6, NW=8
    for action_id in (2, 4, 6, 8):
        out = action_to_control(action_id)
        assert math.isclose(math.hypot(out.move_x, out.move_y), 1.0, abs_tol=1e-6)


def test_fire_bit_is_action_id_div_9():
    for action_id in range(N_ACTIONS):
        out = action_to_control(action_id)
        assert out.fire is bool(action_id // 9)


def test_move_repeats_when_fire_bit_flips():
    for move_idx in range(9):
        no_fire = action_to_control(move_idx)
        with_fire = action_to_control(move_idx + 9)
        assert no_fire.move_x == with_fire.move_x
        assert no_fire.move_y == with_fire.move_y
        assert no_fire.fire is False
        assert with_fire.fire is True


def test_n_means_positive_y_is_downward():
    # Matches client/lib/inputs.js: up = y - 1 (canvas coords, y grows down)
    n = action_to_control(1)
    assert n.move_x == 0.0
    assert n.move_y == -1.0
    s = action_to_control(5)
    assert s.move_x == 0.0
    assert s.move_y == 1.0


@pytest.mark.parametrize("bad", [-1, 18, 100, -100])
def test_out_of_range_raises(bad):
    with pytest.raises(ValueError):
        action_to_control(bad)
