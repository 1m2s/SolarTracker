"""Panel voltage, current and power for the dashboard.

A0 and A1 in the telemetry line are sums of 16 readings of the right Nano's
pins A0 and A1 (each reading 0 to 1023). This file turns the sums into volts,
amps and watts, following the circuit in Schaltplan_V1.pdf: A0 sits behind a
voltage divider (10 kOhm over 2.2 kOhm) across the panel, A1 sits above the
three 1 Ohm measuring resistors in parallel (1/3 Ohm).

Currents, powers and energies are shown with amount_text: below 1 A in mA,
below 1 W in mW and below 1 Wh in mWh, always with 3 significant digits.
"""

import math

READINGS_PER_SUM = 16
READING_MAX = 1023
SUM_MAX = READINGS_PER_SUM * READING_MAX
REFERENCE_V = 4.35
DIVIDER_TOP_OHM = 10000.0
DIVIDER_BOTTOM_OHM = 2200.0
MEASURING_OHM = 1.0 / 3.0
UNKNOWN = '?'
MILLI = 1000.0
MILLI_PREFIX = 'm'
SIGNIFICANT_DIGITS = 3

NOISE_NOTE = ('Calculated from A0 and A1. With nothing plugged into the USB socket no current flows: '
              'a current up to about 0.05 A, and the power that goes with it, is measurement noise.')


def pin_volts(total: int | None) -> float | None:
    """Give back the average voltage at the Nano's pin for a sum of 16 readings.

    None if there is no sum or the sum is outside 0 to 16368.
    """
    if total is None or total < 0 or total > SUM_MAX:
        return None
    return total / READINGS_PER_SUM * REFERENCE_V / READING_MAX


def volts(sum_a0: int | None) -> float | None:
    """Give back the panel voltage in volts for the sum A0, or None if it cannot be known."""
    at_pin = pin_volts(sum_a0)
    if at_pin is None:
        return None
    return at_pin * (DIVIDER_TOP_OHM + DIVIDER_BOTTOM_OHM) / DIVIDER_BOTTOM_OHM


def amps(sum_a1: int | None) -> float | None:
    """Give back the panel current in amps for the sum A1, or None if it cannot be known."""
    at_pin = pin_volts(sum_a1)
    if at_pin is None:
        return None
    return at_pin / MEASURING_OHM


def watts(panel_volts: float | None, panel_amps: float | None) -> float | None:
    """Give back the power in watts, or None if the voltage or the current is not known."""
    if panel_volts is None or panel_amps is None:
        return None
    return panel_volts * panel_amps


def value_text(symbol: str, value: float | None, decimals: int, unit: str) -> str:
    """Give back a value with its unit, for example `U = 9.7 V`. None is shown as a question mark."""
    if value is None:
        return f'{symbol} = {UNKNOWN} {unit}'
    return f'{symbol} = {value:.{decimals}f} {unit}'


def amount_text(value: float, unit: str) -> str:
    """Give back a current, a power or an energy with 3 significant digits, for example `15.1 mA`, `25.4 mW` or `1.25 Wh`.

    Below 1 the value is shown in milli-units (mA, mW, mWh), from 1 up in the unit itself (A, W, Wh).
    Never in exponent notation. Exactly 0 is `0 mW`. A value that would round to 1000 milli-units
    is shown as `1.00 W`.
    """
    if value == 0:
        return f'0 {MILLI_PREFIX}{unit}'
    shown, prefix = value, ''
    if abs(value) < 1.0:
        shown, prefix = value * MILLI, MILLI_PREFIX
        if abs(float(f'{shown:.{SIGNIFICANT_DIGITS}g}')) >= MILLI:
            shown, prefix = value, ''
    rounded = float(f'{shown:.{SIGNIFICANT_DIGITS}g}')
    decimals = max(SIGNIFICANT_DIGITS - 1 - math.floor(math.log10(abs(rounded))), 0)
    return f'{rounded:.{decimals}f} {prefix}{unit}'


def symbol_text(symbol: str, value: float | None, unit: str) -> str:
    """Give back a current, a power or an energy with its symbol, for example `P = 25.4 mW`. None is shown as a question mark."""
    if value is None:
        return f'{symbol} = {UNKNOWN} {unit}'
    return f'{symbol} = {amount_text(value, unit)}'
