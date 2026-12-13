"""The energy the panel has given since the first power reading. Measured, not estimated.

Energy is power added up over time. The time is cut into minutes, counted
from the first reading:

1. Every power reading (one per telemetry line) goes into its minute.
2. The power of a minute is the average of its readings.
3. The energy of a minute is that average times the length of the minute in
   hours. The energies of all minutes are added up.

The running minute counts with the time that has passed of it so far. A
minute without a reading counts as 0 Wh. It does not matter where the light
comes from: only the measured power is used.
The minutes are kept in memory only: they are gone when app.py stops.

There is also a theoretical value: the energy one hour would give if the power
stayed as it was in the last minute. That one is not measured.
"""

import threading
import time

import power

MINUTE_S = 60.0
SECONDS_PER_HOUR = 3600.0
MS_PER_S = 1000.0
WH_PER_KWH = 1000.0
MIN_WINDOW_S = 600.0
HOUR_MIN = 60.0
WATT_DECIMALS = 2
WH_DECIMALS = 3

NO_READING_NOTE = 'No power reading yet. The energy is added up from the first reading on.'
NO_HOUR_NOTE = 'No power reading in the last minute.'

start = None
sums = []
counts = []
lock = threading.Lock()


def add(now: float, sum_a0: int | None, sum_a1: int | None) -> None:
    """Add the power reading for the clock time `now` (seconds) from the sums A0 and A1 to its minute.

    A line without a power reading is left out. The first reading sets the start.
    """
    global start
    panel_watts = power.watts(power.volts(sum_a0), power.amps(sum_a1))
    if panel_watts is None:
        return
    with lock:
        if start is None:
            start = now
        if now < start:
            return
        minute = int((now - start) // MINUTE_S)
        while len(sums) <= minute:
            sums.append(0.0)
            counts.append(0)
        sums[minute] += panel_watts
        counts[minute] += 1


def minute_means() -> tuple[float | None, list]:
    """Give back the clock time of the first reading and the average power of every minute since.

    A minute without a reading is None. Without any reading the start is None.
    """
    with lock:
        return start, [total / count if count else None for total, count in zip(sums, counts)]


def minute_seconds(minute: int, first: float, now: float) -> float:
    """Give back how many seconds of a minute have passed at the clock time `now`, from 0 to MINUTE_S."""
    return min(max(now - (first + minute * MINUTE_S), 0.0), MINUTE_S)


def minute_wh(mean_watts: float | None, seconds: float) -> float:
    """Give back the energy of one minute in Wh: its average power times its length in hours."""
    if mean_watts is None:
        return 0.0
    return mean_watts * seconds / SECONDS_PER_HOUR


def total_wh(now: float) -> float | None:
    """Give back the energy since the first reading in Wh, or None without a reading."""
    first, means = minute_means()
    if first is None:
        return None
    return sum(minute_wh(mean_watts, minute_seconds(minute, first, now))
               for minute, mean_watts in enumerate(means))


def curves(now: float) -> tuple[list, list]:
    """Give back two lists of graph points `[milliseconds, value]`.

    The average power of every minute in W (one point at the start of each
    minute and one at the end of the last) and the energy so far in Wh (one
    point at the end of each minute, and one at `now`).
    """
    first, means = minute_means()
    if first is None:
        return [], []
    power_points = []
    energy_points = [[first * MS_PER_S, 0.0]]
    energy = 0.0
    end = first
    for minute, mean_watts in enumerate(means):
        minute_start = first + minute * MINUTE_S
        seconds = minute_seconds(minute, first, now)
        energy += minute_wh(mean_watts, seconds)
        end = minute_start + seconds
        power_points.append([minute_start * MS_PER_S, None if mean_watts is None else round(mean_watts, WATT_DECIMALS)])
        energy_points.append([end * MS_PER_S, round(energy, WH_DECIMALS)])
    power_points.append([end * MS_PER_S, power_points[-1][1]])
    if now > end:
        energy_points.append([now * MS_PER_S, round(energy, WH_DECIMALS)])
    return power_points, energy_points


def window(now: float) -> tuple[float, float]:
    """Give back the start and the end of the energy graph's time axis, in milliseconds.

    From the first reading to now, and at least MIN_WINDOW_S long.
    """
    first, _ = minute_means()
    if first is None:
        first = now
    return first * MS_PER_S, max(now, first + MIN_WINDOW_S) * MS_PER_S


def energy_text(energy_wh: float | None) -> str:
    """Give back the headline, for example `E = 0.42 Wh`. None is shown as a question mark."""
    if energy_wh is None:
        return 'E = ? Wh'
    return f'E = {energy_wh:.2f} Wh'


def kwh_text(energy_wh: float | None) -> str:
    """Give back the same energy in kWh as a short line, or an empty text without a reading."""
    if energy_wh is None:
        return ''
    return f'= {energy_wh / WH_PER_KWH:.5f} kWh'


def note_text(now: float) -> str:
    """Give back the note under the headline: since when the energy is added up, and how."""
    first, _ = minute_means()
    if first is None:
        return NO_READING_NOTE
    since = time.strftime('%H:%M', time.localtime(first))
    return (f'Measured since {since} ({(now - first) / MINUTE_S:.0f} min). The power is averaged over each '
            'minute and added up. A minute without a reading counts as 0 Wh.')


def last_minute_watts(now: float) -> float | None:
    """Give back the average power of the last finished minute, or None without a reading in it.

    Before the first minute is finished, the average of the running minute so far is given back.
    """
    first, means = minute_means()
    if first is None or now < first:
        return None
    running = int((now - first) // MINUTE_S)
    wanted = max(running - 1, 0)
    if wanted >= len(means):
        return None
    return means[wanted]


def hour_wh(mean_watts: float | None) -> float | None:
    """Give back the energy of one hour in Wh if the power stayed at `mean_watts`, or None."""
    if mean_watts is None:
        return None
    return mean_watts * HOUR_MIN * MINUTE_S / SECONDS_PER_HOUR


def hour_curve(mean_watts: float | None) -> list:
    """Give back the graph points `[minutes, Wh]` of that hour: a straight line from 0 to the energy of the hour."""
    if mean_watts is None:
        return []
    return [[0.0, 0.0], [HOUR_MIN, round(hour_wh(mean_watts), WH_DECIMALS)]]


def hour_text(mean_watts: float | None) -> str:
    """Give back the headline of the theoretical hour, for example `E ≈ 2.00 Wh`. None is shown as a question mark."""
    if mean_watts is None:
        return 'E ≈ ? Wh'
    return f'E ≈ {hour_wh(mean_watts):.2f} Wh'


def hour_kwh_text(mean_watts: float | None) -> str:
    """Give back the same energy in kWh as a short line, or an empty text without a reading."""
    if mean_watts is None:
        return ''
    return f'= {hour_wh(mean_watts) / WH_PER_KWH:.5f} kWh in one hour'


def hour_note_text(mean_watts: float | None) -> str:
    """Give back the note under the theoretical headline: how the value was made, or why there is none."""
    if mean_watts is None:
        return NO_HOUR_NOTE
    return (f'Theoretical, not measured. The average power of the last minute ({mean_watts:.1f} W) times one '
            'hour. It holds only if the light and the load stay as they are now.')


def clear() -> None:
    """Forget all minutes and the start."""
    global start
    with lock:
        start = None
        sums.clear()
        counts.clear()