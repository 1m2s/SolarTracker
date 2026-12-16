"""Values of the telemetry line in words, for the Values block of the page.

Each key gets a title, its value in words or with its unit, and a hint that
says what the raw flag means. The hint is shown when the mouse is over a tile.
"""

import power
import status

UNKNOWN = '?'

KEYS = ('MODE', 'ST', 'FLT', 'ERR', 'IMU', 'MOV', 'SUN', 'SEL', 'PAN', 'HDG', 'FXY', 'FZ', 'AZ', 'EL', 'A0', 'A1')

TITLES = {
    'MODE': 'Mode',
    'ST': 'Start sequence',
    'FLT': 'Fault',
    'ERR': 'Error',
    'IMU': 'IMU switch',
    'MOV': 'Stepper',
    'SUN': 'Sun direction',
    'SEL': 'Sun height',
    'PAN': 'Facing at power-on',
    'HDG': 'Compass now',
    'FXY': 'Field, level',
    'FZ': 'Field, vertical',
    'AZ': 'Turn target',
    'EL': 'Tilt target',
    'A0': 'Voltage (A0)',
    'A1': 'Current (A1)',
}

HINTS = {
    'MODE': 'A = AUTO (the Arduino calculates the sun), M = MATLAB sends it',
    'ST': '0 waiting … 6 done',
    'FLT': '0 = none; stays until a power-cycle',
    'ERR': '1 = temporary problem (clock, target not taken, or no MATLAB line for 180 s); clears by itself, reason in Messages',
    'IMU': '1 = on, 0 = off',
    'MOV': '1 = the stepper is turning',
    'SUN': 'sun azimuth, degrees from true north',
    'SEL': 'sun elevation, degrees above the horizon',
    'PAN': 'direction the panel faced at power-on, degrees from true north',
    'HDG': 'the same direction measured now',
    'FXY': 'compass field strength in the level plane',
    'FZ': 'compass field strength straight down',
    'AZ': 'azimuth last taken by the right Nano; 180° = the direction at power-on',
    'EL': 'elevation last taken by the right Nano; 0° = upright',
    'A0': 'sum of 16 readings of pin A0 (voltage divider)',
    'A1': 'sum of 16 readings of pin A1 (measuring resistors)',
}

MODES = {'A': 'Arduino (AUTO)', 'M': 'MATLAB'}
ERRORS = {0: 'no', 1: 'yes, see Messages'}
STEPPER = {1: 'turning', 0: 'standing still'}

ONE_DECIMAL_DEG = ('SUN', 'SEL', 'PAN', 'HDG')
WHOLE_DEG = ('AZ', 'EL')
FIELD = ('FXY', 'FZ')


def fault_words(fault: int) -> str:
    """Give back the fault in words: `none` or its name."""
    if fault == status.NO_FAULT:
        return 'none'
    name, _ = status.FAULTS.get(fault, status.UNKNOWN_FAULT)
    return name


def value_text(key: str, value) -> str:
    """Give back the value of `key` in words or with its unit. None or an unknown code is a question mark."""
    if value is None:
        return UNKNOWN
    if key == 'MODE':
        return MODES.get(value, UNKNOWN)
    if key == 'ST':
        return status.STAGES.get(value, UNKNOWN)
    if key == 'FLT':
        return fault_words(value)
    if key == 'ERR':
        return ERRORS.get(value, UNKNOWN)
    if key == 'IMU':
        return status.IMU_SWITCH.get(value, UNKNOWN)
    if key == 'MOV':
        return STEPPER.get(value, UNKNOWN)
    if key in ONE_DECIMAL_DEG:
        return f'{value:.1f}°'
    if key in WHOLE_DEG:
        return f'{value:.0f}°'
    if key in FIELD:
        return f'{value:.1f}'
    if key == 'A0':
        volts = power.volts(value)
        return UNKNOWN if volts is None else f'{volts:.1f} V'
    if key == 'A1':
        amps = power.amps(value)
        return UNKNOWN if amps is None else power.amount_text(amps, 'A')
    return str(value)


def hint_text(key: str, value) -> str:
    """Give back the raw flag and what it means, for example `IMU=1 · 1 = on, 0 = off`."""
    raw = UNKNOWN if value is None else value
    return f'{key}={raw} · {HINTS.get(key, "")}'