"""Tests for readable.py. Run with `pytest` inside Dashboard/."""

import readable


def test_every_key_of_the_page_has_a_title_and_a_hint():
    assert set(readable.TITLES) == set(readable.KEYS)
    assert set(readable.HINTS) == set(readable.KEYS)
    for key in readable.KEYS:
        assert readable.TITLES[key] != ''
        assert readable.HINTS[key] != ''


def test_codes_in_words():
    assert readable.value_text('MODE', 'A') == 'Arduino (AUTO)'
    assert readable.value_text('MODE', 'M') == 'MATLAB'
    assert readable.value_text('ERR', 0) == 'no'
    assert readable.value_text('ERR', 1) == 'yes, see Messages'
    assert readable.value_text('IMU', 1) == 'on'
    assert readable.value_text('IMU', 0) == 'off'
    assert readable.value_text('MOV', 1) == 'turning'
    assert readable.value_text('MOV', 0) == 'standing still'


def test_start_sequence_and_fault_use_the_status_words():
    assert readable.value_text('ST', 6) == 'done'
    assert readable.value_text('ST', 2) == 'measuring the compass'
    assert readable.value_text('FLT', 0) == 'none'
    assert readable.value_text('FLT', 3) == 'no usable compass reading'
    assert readable.value_text('FLT', 9) == 'unknown code'


def test_angles_with_the_degree_sign():
    assert readable.value_text('SUN', 201.34) == '201.3°'
    assert readable.value_text('SEL', -3.8) == '-3.8°'
    assert readable.value_text('PAN', 180.0) == '180.0°'
    assert readable.value_text('AZ', 200.0) == '200°'
    assert readable.value_text('EL', 72.0) == '72°'


def test_field_strength_without_a_unit():
    assert readable.value_text('FXY', 32.94) == '32.9'
    assert readable.value_text('FZ', 42.9) == '42.9'


def test_readings_in_volts_and_amps():
    assert readable.value_text('A0', 5680) == '8.4 V'
    assert readable.value_text('A1', 633) == '505 mA'
    assert readable.value_text('A1', 19) == '15.1 mA'
    assert readable.value_text('A1', 1280) == '1.02 A'
    assert readable.value_text('A0', 20000) == '?'


def test_missing_and_unknown_values_are_question_marks():
    for key in readable.KEYS:
        assert readable.value_text(key, None) == '?'
    assert readable.value_text('MODE', 'X') == '?'
    assert readable.value_text('IMU', 2) == '?'
    assert readable.value_text('ERR', 5) == '?'


def test_hint_shows_the_raw_flag():
    assert readable.hint_text('IMU', 1) == 'IMU=1 · 1 = on, 0 = off'
    assert readable.hint_text('A0', None).startswith('A0=? · ')