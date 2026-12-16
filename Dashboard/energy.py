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

Neighbouring minutes with about the same power form a level. The blocks and
the levels show finished minutes only, so they change once per minute: the
running minute is added to them when it is finished. There is also one
theoretical line: the energy one hour would give at the power of the current
level. That one is not measured.
"""

import threading
import time

import power

MINUTE_S = 60.0
SECONDS_PER_HOUR = 3600.0
HOUR_H = 1.0
MS_PER_S = 1000.0
WH_PER_KWH = 1000.0
KWH_LINE_LEAST_WH = 1.0
MIN_WINDOW_S = 600.0
LEVEL_TOLERANCE = 0.1
LEVEL_LEAST_TOLERANCE_W = 0.02
GRAPH_MILLI_BELOW = 1.0
GRAPH_DECIMALS = 6
LABEL_LEAST_SHARE = 0.1

NO_READING_NOTE = 'No power reading yet. The energy is added up from the first reading on.'
NO_LEVEL_NOTE = 'One hour at the current level: shown after the first full minute.'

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


def finished(minute: int, first: float, now: float) -> bool:
    """True if the whole minute has passed at the clock time `now`."""
    return minute_seconds(minute, first, now) == MINUTE_S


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

    The average power of every finished minute in W (one point at the start of
    each finished minute and one at the end of the last) and the energy so far
    in Wh, the running minute included (one point at the end of each minute,
    and one at `now`). The values are not rounded, so the energy line rises
    steadily even at a very small power.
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
        if finished(minute, first, now):
            power_points.append([minute_start * MS_PER_S, mean_watts])
        energy_points.append([end * MS_PER_S, energy])
    if power_points:
        power_points.append([power_points[-1][0] + MINUTE_S * MS_PER_S, power_points[-1][1]])
    if now > end:
        energy_points.append([now * MS_PER_S, energy])
    return power_points, energy_points


def blocks(now: float) -> list:
    """Give back one block `[start ms, end ms, average power in W, energy in Wh]` for every finished minute with a reading.

    The running minute is left out, so the blocks do not change within a minute.

    The area of a block (its power times its length in hours) is the energy of that minute.
    The power and the energy are not rounded: levels() compares and adds up the exact values.
    """
    first, means = minute_means()
    if first is None:
        return []
    result = []
    for minute, mean_watts in enumerate(means):
        if mean_watts is None or not finished(minute, first, now):
            continue
        minute_start = first + minute * MINUTE_S
        result.append([minute_start * MS_PER_S, (minute_start + MINUTE_S) * MS_PER_S,
                       mean_watts, minute_wh(mean_watts, MINUTE_S)])
    return result


def levels(now: float) -> list:
    """Give back the blocks merged into levels `[start ms, end ms, average power in W, energy in Wh, first power in W]`.

    Neighbouring minutes join one level while their power stays within LEVEL_TOLERANCE (10 %) of the
    level's first minute, or within LEVEL_LEAST_TOLERANCE_W (0.02 W) of it, whichever is larger, so that
    a small power is not split into many levels by noise. A minute without a reading ends the level. The energy of a level is the
    energy of its minutes added up; its power is the average power of its minutes, weighted by their length.
    The first power is the power of the level's first minute; it stays the same for the whole level.
    Nothing is rounded: round only for showing.
    Like the blocks, the levels hold finished minutes only.
    """
    result = []
    level_watts = None
    for start_ms, end_ms, block_watts, block_wh in blocks(now):
        joins = (result and level_watts is not None and start_ms == result[-1][1]
                 and abs(block_watts - level_watts) <= max(LEVEL_TOLERANCE * level_watts, LEVEL_LEAST_TOLERANCE_W))
        if joins:
            level = result[-1]
            level[2] = (level[2] * (level[1] - level[0]) + block_watts * (end_ms - start_ms)) / (end_ms - level[0])
            level[1] = end_ms
            level[3] += block_wh
        else:
            level_watts = block_watts
            result.append([start_ms, end_ms, block_watts, block_wh, block_watts])
    return result


def graph_unit(highest: float | None, unit: str) -> tuple[float, str]:
    """Give back the factor and the unit of a whole graph, from its highest value in `unit` (W or Wh).

    Below GRAPH_MILLI_BELOW (1 W or 1 Wh) the graph is in milli-units: factor 1000 and mW or mWh.
    From 1 up it is in `unit` itself: factor 1. Without a value the graph is in milli-units.
    """
    if highest is None or highest < GRAPH_MILLI_BELOW:
        return power.MILLI, power.MILLI_PREFIX + unit
    return 1.0, unit


def graph_points(points: list, factor: float, unit: str) -> list:
    """Give back points `[milliseconds, value]` in W or Wh as graph points `[milliseconds, shown value, tooltip text]`.

    The shown value is the value times `factor` (see graph_unit), rounded to GRAPH_DECIMALS decimals:
    far finer than one thousandth of the shown unit, so the rounding never makes steps in a line.
    The tooltip text follows power.amount_text, for example `25.4 mW`. A point without a value stays
    empty: None and an empty text.
    """
    return [[milliseconds, None, ''] if value is None
            else [milliseconds, round(value * factor, GRAPH_DECIMALS), power.amount_text(value, unit)]
            for milliseconds, value in points]


def with_level_energy(power_graph_points: list, level_list: list) -> list:
    """Add the energy of its level to the tooltip text of every point of graph_points() that lies in a level.

    For example `25.4 mW` becomes `25.4 mW · block +3.32 mWh`. The points and the levels are in time order.
    """
    index = 0
    for point in power_graph_points:
        while index < len(level_list) and level_list[index][1] <= point[0]:
            index += 1
        if index < len(level_list) and level_list[index][0] <= point[0]:
            point[2] += f' · block +{power.amount_text(level_list[index][3], "Wh")}'
    return power_graph_points


def block_label(start_ms: float, end_ms: float, block_wh: float, axis_start: float, axis_end: float) -> str:
    """Give back the label above a block: the energy it added, for example `+3.32 mWh`.

    A block narrower than LABEL_LEAST_SHARE (10 %) of the time axis from `axis_start` to `axis_end` gets
    an empty label, so labels do not lie on top of each other when the graph covers a long time.
    Its energy still shows in the tooltip (with_level_energy).
    """
    if end_ms - start_ms < LABEL_LEAST_SHARE * (axis_end - axis_start):
        return ''
    return f'+{power.amount_text(block_wh, "Wh")}'


def window(now: float) -> tuple[float, float]:
    """Give back the start and the end of the energy graph's time axis, in milliseconds.

    From the first reading to now, and at least MIN_WINDOW_S long.
    """
    first, _ = minute_means()
    if first is None:
        first = now
    return first * MS_PER_S, max(now, first + MIN_WINDOW_S) * MS_PER_S


def energy_text(energy_wh: float | None) -> str:
    """Give back the headline, for example `E = 2.70 mWh` or `E = 1.25 Wh`. None is shown as a question mark."""
    return power.symbol_text('E', energy_wh, 'Wh')


def kwh_text(energy_wh: float | None) -> str:
    """Give back the same energy in kWh as a short line, or an empty text without a reading or below 1 Wh."""
    if energy_wh is None or energy_wh < KWH_LINE_LEAST_WH:
        return ''
    return f'= {energy_wh / WH_PER_KWH:.5f} kWh'


def note_text(now: float) -> str:
    """Give back the note under the headline: since when the energy is added up, and how."""
    first, _ = minute_means()
    if first is None:
        return NO_READING_NOTE
    since = time.strftime('%H:%M', time.localtime(first))
    return (f'Measured since {since} ({(now - first) / MINUTE_S:.0f} min). The green blocks show the finished minutes: '
            'their height is the power. Minutes with about the same power form one level; the number above it is the energy it added. '
            'The running minute is added to the blocks when it is finished. '
            'The purple line adds the areas up, the running minute included.')


def level_watts(now: float) -> float | None:
    """Give back the power of the current level's first full minute in W, or None before the first full minute.

    It stays the same until a new level starts.
    """
    full_levels = levels(now)
    if not full_levels:
        return None
    return full_levels[-1][4]


def hour_wh(mean_watts: float | None) -> float | None:
    """Give back the energy of one hour in Wh if the power stayed at `mean_watts`, or None."""
    if mean_watts is None:
        return None
    return mean_watts * HOUR_H


def level_hour_text(now: float) -> str:
    """Give back the one theoretical line: the energy one hour would give at the power of the current level."""
    watts = level_watts(now)
    if watts is None:
        return NO_LEVEL_NOTE
    return (f'At the current level ({power.amount_text(watts, "W")}), '
            f'one hour would give about {power.amount_text(hour_wh(watts), "Wh")}.')


def clear() -> None:
    """Forget all minutes and the start."""
    global start
    with lock:
        start = None
        sums.clear()
        counts.clear()