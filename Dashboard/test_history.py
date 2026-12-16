"""Tests for history.py. Run with `pytest` inside Dashboard/."""

import pytest
from pytest import approx

import history


@pytest.fixture(autouse=True)
def empty_history():
    history.clear()


def test_no_points_gives_three_empty_lists():
    assert history.series(1000.0) == ([], [], [])


def test_one_point_gives_volts_amps_and_watts():
    history.add(1000.0, 5705, 1184)
    volts, amps, watts = history.series(1000.0)
    assert volts == [[1000000.0, 8.41]]
    assert amps == [[1000000.0, 0.944]]
    assert watts == [[1000000.0, approx(7.94, abs=0.01)]]


def test_small_power_keeps_3_decimals():
    history.add(1000.0, 1040, 21)
    _, _, watts = history.series(1000.0)
    assert watts == [[1000000.0, 0.026]]


def test_points_stay_in_the_order_they_arrived():
    history.add(1000.0, 2629, 19)
    history.add(1001.0, 5705, 19)
    volts, _, _ = history.series(1001.0)
    assert volts == [[1000000.0, 3.87], [1001000.0, 8.41]]


def test_point_older_than_the_window_is_dropped():
    history.add(1000.0, 2629, 19)
    history.add(1001.0, 5705, 19)
    volts, amps, watts = history.series(1000.0 + history.WINDOW_S + 0.5)
    assert volts == [[1001000.0, 8.41]]
    assert len(amps) == 1
    assert len(watts) == 1


def test_point_exactly_as_old_as_the_window_is_kept():
    history.add(1000.0, 2629, 19)
    volts, _, _ = history.series(1000.0 + history.WINDOW_S)
    assert len(volts) == 1


def test_adding_a_point_drops_the_old_ones():
    history.add(1000.0, 2629, 19)
    history.add(1000.0 + history.WINDOW_S + 1.0, 5705, 19)
    assert len(history.points) == 2
    history.add(1000.0 + history.WINDOW_S + 2.0, 5705, 19)
    volts, _, _ = history.series(1000.0 + history.WINDOW_S + 2.0)
    assert [value for _, value in volts] == [None, 8.41, 8.41]


def test_line_without_the_sums_gives_an_empty_point():
    history.add(1000.0, None, None)
    assert history.series(1000.0) == ([[1000000.0, None]], [[1000000.0, None]], [[1000000.0, None]])


def test_sum_outside_the_range_gives_an_empty_point():
    history.add(1000.0, 16369, 19)
    volts, amps, watts = history.series(1000.0)
    assert volts == [[1000000.0, None]]
    assert amps == [[1000000.0, 0.015]]
    assert watts == [[1000000.0, None]]


def test_pause_longer_than_the_gap_breaks_the_line():
    history.add(1000.0, 2629, 19)
    history.add(1000.0 + history.GAP_S + 0.1, 2629, 19)
    volts, _, _ = history.series(1010.0)
    assert [value for _, value in volts] == [3.87, None, 3.87]


def test_pause_as_long_as_the_gap_does_not_break_the_line():
    history.add(1000.0, 2629, 19)
    history.add(1000.0 + history.GAP_S, 2629, 19)
    volts, _, _ = history.series(1010.0)
    assert [value for _, value in volts] == [3.87, 3.87]


def test_window_is_ten_minutes_ending_now():
    assert history.window(1000.0) == (400000.0, 1000000.0)

def test_highest_of_no_points_is_none():
    assert history.highest([]) is None


def test_highest_skips_the_empty_points():
    assert history.highest([[1000.0, 0.02], [2000.0, None], [3000.0, 0.06], [4000.0, 0.04]]) == 0.06


def test_highest_of_only_empty_points_is_none():
    assert history.highest([[1000.0, None], [2000.0, None]]) is None


def test_top_without_a_value_is_the_lowest_top():
    assert history.clean_top(None, 0.1) == 0.1


def test_top_of_noise_stays_at_the_lowest_top():
    assert history.clean_top(0.044, 0.1) == 0.1
    assert history.clean_top(0.0, 0.5) == 0.5


def test_top_leaves_room_and_rounds_up_to_a_clean_number():
    assert history.clean_top(20.4, 5.0) == 25.0
    assert history.clean_top(0.30, 0.1) == 0.4
    assert history.clean_top(3.1, 0.5) == 4.0
    assert history.clean_top(0.12, 0.1) == 0.15


def test_top_does_not_move_while_the_highest_value_stays_under_the_same_step():
    assert history.clean_top(9.2, 5.0) == history.clean_top(13.6, 5.0) == 15.0


def test_top_of_a_value_on_a_power_of_ten_goes_one_step_up():
    assert history.clean_top(10.0, 5.0) == 15.0
    assert history.clean_top(1.0, 0.1) == 1.5


def test_top_of_a_value_just_under_a_power_of_ten_is_that_power_of_ten():
    assert history.clean_top(8.9, 5.0) == 10.0
    assert history.clean_top(0.089, 0.05) == 0.1