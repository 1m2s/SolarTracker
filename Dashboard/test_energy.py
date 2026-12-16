"""Tests for energy.py. Run with `pytest` inside Dashboard/."""

import time

import pytest
from pytest import approx

import energy
import power

START = time.mktime((2026, 12, 13, 14, 26, 0, 0, 0, -1))
SUM_A0 = 5705
SUM_A1 = 1184
WATTS = power.watts(power.volts(SUM_A0), power.amps(SUM_A1))
SMALL_A0 = 1040
SMALL_A1 = (20, 21)
SMALL_WATTS = [power.watts(power.volts(SMALL_A0), power.amps(sum_a1)) for sum_a1 in SMALL_A1]


@pytest.fixture(autouse=True)
def empty_energy():
    energy.clear()


def add_seconds(first: int, last: int, sum_a1: int = SUM_A1) -> None:
    """Add one reading per second from `first` to `last` seconds after START, both included.

    So the readings cover exactly the time from `first` to `last`.
    """
    for second in range(first, last + 1):
        energy.add(START + second, SUM_A0, sum_a1)


def add_small_minutes(first: int, last: int) -> None:
    """Add one reading per second for the minutes `first` to `last`, at about 1.5 V and 0.02 A (about 0.025 W).

    The power wanders: the even minutes give about 0.0244 W, the odd minutes about 0.0257 W.
    Each minute gets a reading at its first and at its last second, so it is measured completely.
    """
    for minute in range(first, last):
        for second in range(minute * 60, minute * 60 + 61):
            energy.add(START + second, SMALL_A0, SMALL_A1[minute % 2])


def test_no_reading_gives_no_energy_and_no_points():
    assert energy.total_wh(START) is None
    assert energy.curves(START) == ([], [])


def test_line_without_a_power_reading_does_not_set_the_start():
    energy.add(START, None, None)
    energy.add(START, 16369, SUM_A1)
    assert energy.minutes() == (None, [], [])


def test_time_between_two_readings_counts_with_the_average_of_their_powers():
    energy.add(START, SUM_A0, 0)
    energy.add(START + 2.0, SUM_A0, SUM_A1)
    assert energy.total_wh(START + 2.0) == approx(WATTS / 2.0 * 2.0 / 3600.0)
    assert energy.minutes() == (START, [approx(WATTS)], [approx(2.0)])


def test_first_reading_alone_gives_no_energy():
    energy.add(START, SUM_A0, SUM_A1)
    assert energy.total_wh(START + 30.0) == 0.0


def test_pause_longer_than_the_gap_counts_as_nothing():
    add_seconds(0, 10)
    add_seconds(20, 30)
    assert energy.total_wh(START + 30.0) == approx(WATTS * 20.0 / 3600.0)
    assert energy.minutes()[2] == [approx(20.0)]


def test_pause_of_exactly_the_gap_still_counts():
    energy.add(START, SUM_A0, SUM_A1)
    energy.add(START + energy.GAP_S, SUM_A0, SUM_A1)
    assert energy.total_wh(START + 10.0) == approx(WATTS * energy.GAP_S / 3600.0)


def test_time_across_a_minute_border_is_shared_between_the_two_minutes():
    energy.add(START + 0.0, SUM_A0, SUM_A1)
    energy.add(START + 2.0, SUM_A0, SUM_A1)
    energy.add(START + 59.0, SUM_A0, SUM_A1)
    energy.add(START + 61.0, SUM_A0, SUM_A1)
    assert energy.minutes()[2] == [approx(3.0), approx(1.0)]


def test_reading_before_the_start_is_left_out():
    energy.add(START, SUM_A0, SUM_A1)
    energy.add(START - 5.0, SUM_A0, 0)
    energy.add(START + 1.0, SUM_A0, SUM_A1)
    assert energy.total_wh(START + 1.0) == approx(WATTS / 3600.0)


def test_minute_seconds_runs_from_0_to_60():
    assert energy.minute_seconds(1, START, START + 30.0) == 0.0
    assert energy.minute_seconds(1, START, START + 75.0) == 15.0
    assert energy.minute_seconds(1, START, START + 500.0) == 60.0


def test_minute_watts_is_the_energy_spread_over_the_whole_minute():
    assert energy.minute_watts(360.0, 60.0) == approx(6.0)
    assert energy.minute_watts(180.0, 30.0) == approx(3.0)
    assert energy.minute_watts(0.0, 60.0) == 0.0
    assert energy.minute_watts(0.0, 0.0) is None


def test_one_hour_of_constant_power_gives_that_many_wh():
    add_seconds(0, 3600)
    assert energy.total_wh(START + 3600.0) == approx(WATTS)


def test_running_minute_counts_with_the_time_passed_so_far():
    add_seconds(0, 90)
    assert energy.total_wh(START + 90.0) == approx(WATTS * 90.0 / 3600.0)


def test_minutes_without_a_reading_add_nothing():
    add_seconds(0, 60)
    add_seconds(180, 240)
    assert energy.total_wh(START + 240.0) == approx(WATTS * 120.0 / 3600.0)


def test_energy_stays_when_the_readings_stop():
    add_seconds(0, 60)
    assert energy.total_wh(START + 3600.0) == approx(WATTS / 60.0)


def test_energy_does_not_rise_after_the_last_reading_of_a_minute():
    add_seconds(0, 125)
    for later in (125.0, 126.0, 180.0, 600.0):
        assert energy.total_wh(START + later) == approx(WATTS * 125.0 / 3600.0)


def test_minute_that_is_only_partly_measured_has_a_lower_block_with_its_real_energy():
    add_seconds(0, 15)
    _, _, block_watts, block_wh = energy.blocks(START + 60)[0]
    assert block_watts == approx(WATTS * 15.0 / 60.0)
    assert block_wh == approx(WATTS * 15.0 / 3600.0)


def test_curves_power_has_one_step_per_minute():
    add_seconds(0, 60)
    add_seconds(60, 120, 0)
    power_points, _ = energy.curves(START + 120.0)
    assert power_points == [[START * 1000.0, approx(7.94, abs=0.01)],
                            [(START + 60.0) * 1000.0, 0.0],
                            [(START + 120.0) * 1000.0, 0.0]]


def test_curves_power_breaks_at_a_minute_without_a_reading():
    add_seconds(0, 60)
    add_seconds(120, 180)
    power_points, _ = energy.curves(START + 180.0)
    assert [value for _, value in power_points] == [approx(7.94, abs=0.01), None,
                                                    approx(7.94, abs=0.01), approx(7.94, abs=0.01)]


def test_curves_power_leaves_out_the_running_minute():
    add_seconds(0, 90)
    power_points, energy_points = energy.curves(START + 90.0)
    assert power_points == [[START * 1000.0, approx(WATTS)], [(START + 60.0) * 1000.0, approx(WATTS)]]
    assert energy_points[-1] == [(START + 90.0) * 1000.0, approx(WATTS * 90.0 / 3600.0)]


def test_curves_energy_starts_at_0_and_ends_at_the_total():
    add_seconds(0, 150)
    _, energy_points = energy.curves(START + 150.0)
    assert energy_points[0] == [START * 1000.0, 0.0]
    assert [milliseconds for milliseconds, _ in energy_points[1:]] == [(START + 60.0) * 1000.0,
                                                                       (START + 120.0) * 1000.0,
                                                                       (START + 150.0) * 1000.0]
    assert energy_points[-1][1] == approx(energy.total_wh(START + 150.0), abs=0.001)


def test_curves_energy_runs_flat_to_now_when_the_readings_stop():
    add_seconds(0, 60)
    _, energy_points = energy.curves(START + 300.0)
    assert energy_points[-2] == [(START + 60.0) * 1000.0, approx(WATTS / 60.0, abs=0.001)]
    assert energy_points[-1] == [(START + 300.0) * 1000.0, approx(WATTS / 60.0, abs=0.001)]


def test_blocks_have_the_power_and_energy_of_each_minute():
    add_seconds(0, 60)
    start_ms, end_ms, block_watts, block_wh = energy.blocks(START + 60)[0]
    assert (start_ms, end_ms) == (START * 1000, (START + 60) * 1000)
    assert block_watts == approx(WATTS, abs=0.01)
    assert block_wh == approx(WATTS / 60, abs=0.001)


def test_running_minute_is_not_in_the_blocks_but_in_the_energy_total():
    add_seconds(0, 90)
    blocks = energy.blocks(START + 90)
    assert len(blocks) == 1
    assert blocks[0][1] == (START + 60) * 1000
    assert energy.levels(START + 90)[-1][1] == (START + 60) * 1000
    assert energy.levels(START + 90)[-1][3] == approx(WATTS / 60)
    assert energy.total_wh(START + 90) == approx(WATTS * 90 / 3600)


def test_blocks_change_only_when_a_minute_is_finished():
    add_seconds(0, 119)
    assert len(energy.blocks(START + 119)) == 1
    assert len(energy.blocks(START + 120)) == 2


def test_minutes_with_the_same_power_form_one_level():
    add_seconds(0, 180)
    levels = energy.levels(START + 180)
    assert len(levels) == 1
    assert len(levels[0]) == 5
    assert levels[0][1] == (START + 180) * 1000
    assert levels[0][3] == approx(3 * WATTS / 60, abs=0.002)


def test_blocks_keep_the_exact_power_and_energy():
    add_small_minutes(0, 1)
    _, _, block_watts, block_wh = energy.blocks(START + 60)[0]
    assert block_watts == approx(SMALL_WATTS[0])
    assert block_wh == approx(SMALL_WATTS[0] / 60)


def test_a_small_power_that_wanders_a_little_forms_one_level_with_its_exact_energy():
    add_small_minutes(0, 8)
    assert 0.024 < SMALL_WATTS[0] < SMALL_WATTS[1] < 0.026
    levels = energy.levels(START + 480)
    assert len(levels) == 1
    assert levels[0][3] == approx(4 * (SMALL_WATTS[0] + SMALL_WATTS[1]) / 60)
    assert levels[0][3] == approx(0.0033, abs=0.0001)
    start, end = energy.window(START + 480)
    assert energy.block_labels(levels, start, end) == ['+3.34 mWh']


def test_energy_line_rises_at_every_point_with_a_constant_power():
    for second in range(330):
        energy.add(START + second, SMALL_A0, SMALL_A1[0])
    _, energy_points = energy.curves(START + 330)
    values = [value for _, value in energy_points]
    assert len(values) == 7
    assert all(later > earlier for earlier, later in zip(values, values[1:]))


def test_a_power_change_starts_a_new_level():
    add_seconds(0, 120)
    add_seconds(120, 240, SUM_A1 // 2)
    levels = energy.levels(START + 240)
    assert len(levels) == 2
    assert levels[1][2] < levels[0][2]


def test_a_small_and_a_ten_times_larger_power_form_two_levels():
    for second in range(180):
        energy.add(START + second, SMALL_A0, 21)
    for second in range(180, 360):
        energy.add(START + second, SMALL_A0, 163)
    levels = energy.levels(START + 360)
    assert len(levels) == 2
    assert levels[0][3] == approx(0.00125, abs=0.0001)
    assert levels[1][3] == approx(0.010, abs=0.0005)


def test_a_small_power_stays_in_its_level_within_0_02_w():
    for second in range(61):
        energy.add(START + second, SMALL_A0, 21)
    for second in range(60, 121):
        energy.add(START + second, SMALL_A0, 30)
    for second in range(120, 181):
        energy.add(START + second, SMALL_A0, 50)
    means = [block_watts for _, _, block_watts, _ in energy.blocks(START + 180)]
    assert means[1] - means[0] > energy.LEVEL_TOLERANCE * means[0]
    assert means[1] - means[0] < energy.LEVEL_LEAST_TOLERANCE_W
    assert means[2] - means[0] > energy.LEVEL_LEAST_TOLERANCE_W
    assert len(energy.levels(START + 180)) == 2
    assert energy.levels(START + 180)[0][1] == (START + 120) * 1000


def test_a_minute_without_a_reading_ends_the_level():
    add_seconds(0, 60)
    add_seconds(120, 180)
    assert len(energy.levels(START + 180)) == 2


def test_graph_unit_is_milli_below_1():
    assert energy.graph_unit(0.0254, 'W') == (1000.0, 'mW')
    assert energy.graph_unit(0.999, 'Wh') == (1000.0, 'mWh')
    assert energy.graph_unit(None, 'W') == (1000.0, 'mW')
    assert energy.graph_unit(1.0, 'W') == (1.0, 'W')
    assert energy.graph_unit(6.0, 'Wh') == (1.0, 'Wh')


def test_graph_points_are_in_the_unit_of_the_graph_with_a_tooltip_text():
    points = [[1000.0, 0.0254], [2000.0, None], [3000.0, 1.25]]
    assert energy.graph_points(points, 1000.0, 'W') == [[1000.0, 25.4, '25.4 mW'], [2000.0, None, ''],
                                                         [3000.0, 1250.0, '1.25 W']]
    assert energy.graph_points(points, 1.0, 'W')[0] == [1000.0, 0.0254, '25.4 mW']


def test_energy_graph_points_rise_at_every_point_with_a_constant_small_power():
    for second in range(330):
        energy.add(START + second, SMALL_A0, SMALL_A1[0])
    for now in (START + 330, START + 332):
        _, energy_points = energy.curves(now)
        factor, unit = energy.graph_unit(energy.total_wh(now), 'Wh')
        assert unit == 'mWh'
        values = [value for _, value, _ in energy.graph_points(energy_points, factor, 'Wh')]
        assert all(later > earlier for earlier, later in zip(values, values[1:]))


def level(first_minute: float, last_minute: float, wh: float) -> list:
    """Give back one level like levels() does, from minute `first_minute` to `last_minute` of a time axis that starts at 0."""
    return [first_minute * 60000.0, last_minute * 60000.0, wh * 60.0 / (last_minute - first_minute), wh, 0.0]


def test_block_labels_show_the_energy_with_the_text_rule():
    assert energy.block_labels([level(0, 1, 0.000417), level(1, 10, 1.25)], 0.0, 600000.0) == ['+0.417 mWh', '+1.25 Wh']
    assert energy.block_labels([], 0.0, 600000.0) == []


def test_a_short_block_between_two_long_ones_keeps_its_label():
    levels = [level(0, 26, 0.0102), level(26, 32, 0.0155), level(33, 72, 0.0182)]
    assert energy.block_labels(levels, 0.0, 72 * 60000.0) == ['+10.2 mWh', '+15.5 mWh', '+18.2 mWh']
    assert energy.block_labels(levels, 0.0, 300 * 60000.0) == ['+10.2 mWh', '', '+18.2 mWh']


def test_of_crowded_short_blocks_the_one_with_the_most_energy_keeps_its_label():
    levels = [level(30, 31, 0.001), level(31, 32, 0.003), level(32, 33, 0.002)]
    assert energy.block_labels(levels, 0.0, 60 * 60000.0) == ['', '+3.00 mWh', '']


def test_one_minute_blocks_next_to_each_other_all_keep_their_labels_in_the_first_ten_minutes():
    levels = [level(0, 1, 0.001), level(1, 2, 0.003), level(2, 3, 0.002)]
    assert energy.block_labels(levels, 0.0, 600000.0) == ['+1.00 mWh', '+3.00 mWh', '+2.00 mWh']


def test_power_tooltip_shows_the_energy_of_the_block():
    add_small_minutes(0, 3)
    add_seconds(240, 300)
    power_points, _ = energy.curves(START + 300)
    level_list = energy.levels(START + 300)
    texts = [text for _, _, text in energy.with_level_energy(energy.graph_points(power_points, 1000.0, 'W'), level_list)]
    small_level = power.amount_text(level_list[0][3], 'Wh')
    assert texts == [f'24.4 mW · block +{small_level}', f'25.7 mW · block +{small_level}', f'24.4 mW · block +{small_level}',
                     '', f'{WATTS:.2f} W · block +{power.amount_text(WATTS / 60, "Wh")}', f'{WATTS:.2f} W']


def test_window_is_at_least_ten_minutes_from_the_first_reading():
    assert energy.window(START) == (START * 1000.0, (START + 600.0) * 1000.0)
    energy.add(START, SUM_A0, SUM_A1)
    assert energy.window(START + 30.0) == (START * 1000.0, (START + 600.0) * 1000.0)
    assert energy.window(START + 900.0) == (START * 1000.0, (START + 900.0) * 1000.0)


def test_energy_text():
    assert energy.energy_text(0.0027) == 'E = 2.70 mWh'
    assert energy.energy_text(0.417) == 'E = 417 mWh'
    assert energy.energy_text(1.25) == 'E = 1.25 Wh'
    assert energy.energy_text(None) == 'E = ? Wh'


def test_kwh_text():
    assert energy.kwh_text(0.0027) == ''
    assert energy.kwh_text(0.999) == ''
    assert energy.kwh_text(1.25) == '= 0.00125 kWh'
    assert energy.kwh_text(None) == ''


def test_note_text_says_since_when_and_how_long():
    energy.add(START, SUM_A0, SUM_A1)
    assert energy.note_text(START + 720.0).startswith('Measured since 14:26 (12 min).')


def test_note_text_without_a_reading():
    assert energy.note_text(START) == energy.NO_READING_NOTE


def test_clear_forgets_the_start_the_minutes_and_the_latest_reading():
    energy.add(START, SUM_A0, SUM_A1)
    energy.add(START + 1.0, SUM_A0, SUM_A1)
    energy.clear()
    assert energy.minutes() == (None, [], [])
    energy.add(START + 2.0, SUM_A0, SUM_A1)
    assert energy.total_wh(START + 2.0) == 0.0


def test_level_watts_is_none_before_the_first_full_minute():
    add_seconds(0, 30)
    assert energy.level_watts(START + 30) is None


def test_level_watts_does_not_change_within_a_minute():
    add_seconds(0, 60)
    first = energy.level_watts(START + 60)
    add_seconds(60, 90, SUM_A1 // 2)
    assert energy.level_watts(START + 90) == first
    assert first == approx(WATTS, abs=0.01)


def test_level_watts_stays_the_same_while_the_level_goes_on():
    add_seconds(0, 60)
    first = energy.level_watts(START + 60)
    add_seconds(60, 180, SUM_A1 + 40)
    assert energy.level_watts(START + 180) == first


def test_level_watts_follows_a_new_level_after_its_first_full_minute():
    add_seconds(0, 60)
    add_seconds(60, 120, SUM_A1 // 2)
    assert energy.level_watts(START + 120) < WATTS * 0.9


def test_hour_wh_is_the_power_times_one_hour():
    assert energy.hour_wh(2.0) == approx(2.0)
    assert energy.hour_wh(None) is None


def test_level_hour_text():
    add_seconds(0, 60)
    text = energy.level_hour_text(START + 60)
    assert text.startswith(f'At the current level ({WATTS:.2f} W), one hour would give about')
    assert text.endswith(f'{WATTS:.2f} Wh.')


def test_level_hour_text_of_a_small_power():
    add_small_minutes(0, 1)
    assert energy.level_hour_text(START + 60) == 'At the current level (24.4 mW), one hour would give about 24.4 mWh.'


def test_level_hour_text_before_the_first_full_minute():
    assert energy.level_hour_text(START) == energy.NO_LEVEL_NOTE