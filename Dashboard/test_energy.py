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


@pytest.fixture(autouse=True)
def empty_energy():
    energy.clear()


def add_seconds(first: int, last: int, sum_a1: int = SUM_A1) -> None:
    """Add one reading per second from `first` to `last` seconds after START."""
    for second in range(first, last):
        energy.add(START + second, SUM_A0, sum_a1)


def test_no_reading_gives_no_energy_and_no_points():
    assert energy.total_wh(START) is None
    assert energy.curves(START) == ([], [])


def test_line_without_a_power_reading_does_not_set_the_start():
    energy.add(START, None, None)
    energy.add(START, 16369, SUM_A1)
    assert energy.minute_means() == (None, [])


def test_minute_means_are_the_average_of_the_readings_of_each_minute():
    energy.add(START, SUM_A0, 0)
    energy.add(START + 30.0, SUM_A0, SUM_A1)
    energy.add(START + 60.0, SUM_A0, SUM_A1)
    first, means = energy.minute_means()
    assert first == START
    assert means == [approx(WATTS / 2.0), approx(WATTS)]


def test_minute_without_a_reading_is_none():
    energy.add(START, SUM_A0, SUM_A1)
    energy.add(START + 130.0, SUM_A0, SUM_A1)
    _, means = energy.minute_means()
    assert means == [approx(WATTS), None, approx(WATTS)]


def test_reading_before_the_start_is_left_out():
    energy.add(START, SUM_A0, SUM_A1)
    energy.add(START - 5.0, SUM_A0, 0)
    assert energy.minute_means() == (START, [approx(WATTS)])


def test_minute_seconds_runs_from_0_to_60():
    assert energy.minute_seconds(1, START, START + 30.0) == 0.0
    assert energy.minute_seconds(1, START, START + 75.0) == 15.0
    assert energy.minute_seconds(1, START, START + 500.0) == 60.0


def test_minute_wh_is_average_power_times_hours():
    assert energy.minute_wh(6.0, 60.0) == approx(0.1)
    assert energy.minute_wh(6.0, 30.0) == approx(0.05)
    assert energy.minute_wh(None, 60.0) == 0.0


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


def test_curves_power_has_one_step_per_minute():
    add_seconds(0, 60)
    add_seconds(60, 120, 0)
    power_points, _ = energy.curves(START + 120.0)
    assert power_points == [[START * 1000.0, approx(10.49, abs=0.01)],
                            [(START + 60.0) * 1000.0, 0.0],
                            [(START + 120.0) * 1000.0, 0.0]]


def test_curves_power_breaks_at_a_minute_without_a_reading():
    energy.add(START, SUM_A0, SUM_A1)
    energy.add(START + 130.0, SUM_A0, SUM_A1)
    power_points, _ = energy.curves(START + 130.0)
    assert [value for _, value in power_points] == [approx(10.49, abs=0.01), None,
                                                    approx(10.49, abs=0.01), approx(10.49, abs=0.01)]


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


def test_window_is_at_least_ten_minutes_from_the_first_reading():
    assert energy.window(START) == (START * 1000.0, (START + 600.0) * 1000.0)
    energy.add(START, SUM_A0, SUM_A1)
    assert energy.window(START + 30.0) == (START * 1000.0, (START + 600.0) * 1000.0)
    assert energy.window(START + 900.0) == (START * 1000.0, (START + 900.0) * 1000.0)


def test_energy_text():
    assert energy.energy_text(0.417) == 'E = 0.42 Wh'
    assert energy.energy_text(None) == 'E = ? Wh'


def test_kwh_text():
    assert energy.kwh_text(0.417) == '= 0.00042 kWh'
    assert energy.kwh_text(None) == ''


def test_note_text_says_since_when_and_how_long():
    energy.add(START, SUM_A0, SUM_A1)
    assert energy.note_text(START + 720.0).startswith('Measured since 14:26 (12 min).')


def test_note_text_without_a_reading():
    assert energy.note_text(START) == energy.NO_READING_NOTE


def test_clear_forgets_the_start_and_the_minutes():
    energy.add(START, SUM_A0, SUM_A1)
    energy.clear()
    assert energy.minute_means() == (None, [])


def test_last_minute_watts_is_the_last_finished_minute():
    add_seconds(0, 60)
    add_seconds(60, 90, 0)
    assert energy.last_minute_watts(START + 90.0) == approx(WATTS)
    add_seconds(90, 125, 0)
    assert energy.last_minute_watts(START + 125.0) == approx(0.0)


def test_last_minute_watts_is_the_running_minute_before_the_first_one_is_finished():
    add_seconds(0, 20)
    assert energy.last_minute_watts(START + 20.0) == approx(WATTS)


def test_last_minute_watts_is_none_without_a_reading_in_the_last_minute():
    assert energy.last_minute_watts(START) is None
    add_seconds(0, 60)
    assert energy.last_minute_watts(START + 119.0) == approx(WATTS)
    assert energy.last_minute_watts(START + 120.0) is None
    assert energy.last_minute_watts(START + 3600.0) is None


def test_hour_wh_is_the_power_times_one_hour():
    assert energy.hour_wh(2.0) == approx(2.0)
    assert energy.hour_wh(None) is None


def test_hour_curve_is_a_straight_line_over_sixty_minutes():
    assert energy.hour_curve(2.0) == [[0.0, 0.0], [60.0, 2.0]]
    assert energy.hour_curve(None) == []


def test_hour_text():
    assert energy.hour_text(2.0) == 'E ≈ 2.00 Wh'
    assert energy.hour_text(None) == 'E ≈ ? Wh'


def test_hour_kwh_text():
    assert energy.hour_kwh_text(2.0) == '= 0.00200 kWh in one hour'
    assert energy.hour_kwh_text(None) == ''


def test_hour_note_text():
    assert energy.hour_note_text(2.04).startswith('Theoretical, not measured. The average power of the last minute (2.0 W)')
    assert energy.hour_note_text(None) == energy.NO_HOUR_NOTE