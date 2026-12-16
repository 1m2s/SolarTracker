"""Tests for power.py. Run with `pytest` inside Dashboard/."""

from pytest import approx

import power


def test_volts_of_the_daylight_readings():
    assert power.volts(5705) == approx(8.41, abs=0.01)
    assert power.volts(7880) == approx(11.61, abs=0.01)


def test_volts_of_the_room_light_reading():
    assert power.volts(2629) == approx(3.87, abs=0.01)


def test_volts_of_two_more_readings():
    assert power.volts(6672) == approx(9.83, abs=0.01)
    assert power.volts(5424) == approx(7.99, abs=0.01)


def test_volts_match_the_multimeter_check():
    assert power.volts(13813) == approx(20.4, abs=0.1)


def test_volts_at_both_ends_of_the_range():
    assert power.volts(0) == 0.0
    assert power.volts(16368) == approx(power.REFERENCE_V * 12.2 / 2.2)


def test_amps_of_two_high_readings():
    assert power.amps(1280) == approx(1.021, abs=0.001)
    assert power.amps(1184) == approx(0.944, abs=0.001)


def test_amps_of_the_noise_with_an_empty_socket():
    assert power.amps(19) == approx(0.015, abs=0.001)
    assert power.amps(48) == approx(0.038, abs=0.001)


def test_amps_at_both_ends_of_the_range():
    assert power.amps(0) == 0.0
    assert power.amps(16368) == approx(power.REFERENCE_V * 3.0)


def test_no_sum_gives_no_value():
    assert power.volts(None) is None
    assert power.amps(None) is None


def test_sum_outside_the_range_gives_no_value():
    assert power.volts(-1) is None
    assert power.volts(16369) is None
    assert power.amps(-1) is None
    assert power.amps(16369) is None


def test_watts_is_volts_times_amps():
    assert power.watts(9.2, 1.09) == approx(10.028)
    assert power.watts(13.3, 0.0) == 0.0


def test_watts_needs_both_values():
    assert power.watts(None, 1.09) is None
    assert power.watts(9.2, None) is None
    assert power.watts(None, None) is None


def test_value_text_shows_the_unit_and_the_decimals():
    assert power.value_text('U', 9.664, 1, 'V') == 'U = 9.7 V'
    assert power.value_text('I', 0.0046, 2, 'A') == 'I = 0.00 A'
    assert power.value_text('P', 10.028, 1, 'W') == 'P = 10.0 W'


def test_value_text_of_an_unknown_value():
    assert power.value_text('U', None, 1, 'V') == 'U = ? V'

def test_amount_text_below_1_is_in_milli_units():
    assert power.amount_text(0.000417, 'Wh') == '0.417 mWh'
    assert power.amount_text(0.0254, 'W') == '25.4 mW'
    assert power.amount_text(0.2, 'W') == '200 mW'
    assert power.amount_text(0.0027, 'Wh') == '2.70 mWh'


def test_amount_text_from_1_up_is_in_the_unit():
    assert power.amount_text(1.25, 'Wh') == '1.25 Wh'
    assert power.amount_text(12.5, 'W') == '12.5 W'
    assert power.amount_text(3.4, 'W') == '3.40 W'
    assert power.amount_text(1234.5, 'Wh') == '1230 Wh'


def test_amount_text_of_0_and_of_a_tiny_value():
    assert power.amount_text(0.0, 'W') == '0 mW'
    assert power.amount_text(0.0, 'Wh') == '0 mWh'
    assert power.amount_text(0.0000001, 'Wh') == '0.000100 mWh'


def test_amount_text_that_would_round_to_1000_milli_units_is_in_the_unit():
    assert power.amount_text(0.9996, 'W') == '1.00 W'
    assert power.amount_text(0.9999, 'Wh') == '1.00 Wh'
    assert power.amount_text(0.9994, 'W') == '999 mW'


def test_amount_text_of_a_current_is_in_ma_below_1_a():
    assert power.amount_text(0.0151, 'A') == '15.1 mA'
    assert power.amount_text(0.004, 'A') == '4.00 mA'
    assert power.amount_text(1.021, 'A') == '1.02 A'
    assert power.amount_text(0.0, 'A') == '0 mA'
    assert power.symbol_text('I', 0.0664, 'A') == 'I = 66.4 mA'
    assert power.symbol_text('I', None, 'A') == 'I = ? A'


def test_noise_note_names_no_number():
    assert not any(character.isdigit() for character in power.NOISE_NOTE.replace('A0', '').replace('A1', ''))


def test_symbol_text():
    assert power.symbol_text('P', 0.0254, 'W') == 'P = 25.4 mW'
    assert power.symbol_text('P', 3.4, 'W') == 'P = 3.40 W'
    assert power.symbol_text('P', None, 'W') == 'P = ? W'
