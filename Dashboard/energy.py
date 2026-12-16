"""The energy the panel has given since the first power reading. Measured, not estimated.

Energy is power added up over time:

1. Every telemetry line brings one power reading.
2. The time between two readings counts with the average of the two powers:
   energy = average power times that time. These energies are added up.
3. A pause longer than GAP_S seconds between two readings counts as nothing,
   so the energy does not rise while no readings arrive.

For the graphs the time is cut into minutes, counted from the first reading.
The power of a minute is its energy divided by the length of the minute, so
the area of its block is exactly its energy. A minute without any measured
time has no block. It does not matter where the light comes from: only the
measured power is used.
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
GAP_S = 3.0
MS_PER_S = 1000.0
WH_PER_KWH = 1000.0
KWH_LINE_LEAST_WH = 1.0
MIN_WINDOW_S = 600.0
LEVEL_TOLERANCE = 0.1
LEVEL_LEAST_TOLERANCE_W = 0.02
GRAPH_MILLI_BELOW = 1.0
GRAPH_DECIMALS = 6
LABEL_WIDTH_SHARE = 0.09

NO_READING_NOTE = 'No power reading yet. The energy is added up from the first reading on.'
NO_LEVEL_NOTE = 'One hour at the current level: shown after the first full minute.'

start = None
last = None
last_watts = 0.0
watt_seconds = []
measured_seconds = []
lock = threading.Lock()


def spread(totals: list, seconds: list, first: float, begin: float, end: float, watts: float) -> None:
    """Add the power `watts`, lasting from the clock time `begin` to `end`, to the minutes it lies in.

    `totals` gets the energy of each minute in watt-seconds, `seconds` the measured time of each minute.
    Both lists grow as needed. Nothing is added if `end` is not after `begin`.
    """
    minute = int((begin - first) // MINUTE_S)
    while begin < end:
        piece_end = min(end, first + (minute + 1) * MINUTE_S)
        while len(totals) <= minute:
            totals.append(0.0)
            seconds.append(0.0)
        if piece_end > begin:
            totals[minute] += watts * (piece_end - begin)
            seconds[minute] += piece_end - begin
            begin = piece_end
        minute += 1


def add(now: float, sum_a0: int | None, sum_a1: int | None) -> None:
    """Take the power reading for the clock time `now` (seconds) from the sums A0 and A1.

    The time since the reading before it counts with the average of the two powers, unless that
    time is longer than GAP_S (the same pause that breaks the lines of the live graphs).
    A line without a power reading is left out. The first reading sets the start.
    """
    global start, last, last_watts
    panel_watts = power.watts(power.volts(sum_a0), power.amps(sum_a1))
    if panel_watts is None:
        return
    with lock:
        if start is None:
            start = now
        if now < start:
            return
        if last is not None and now - last <= GAP_S:
            spread(watt_seconds, measured_seconds, start, last, now, (last_watts + panel_watts) / 2.0)
        last = now
        last_watts = panel_watts


def minutes() -> tuple[float | None, list, list]:
    """Give back the clock time of the first reading, and for every minute since: its energy in watt-seconds and its measured seconds.

    Without any reading the start is None.
    """
    with lock:
        return start, list(watt_seconds), list(measured_seconds)


def minute_seconds(minute: int, first: float, now: float) -> float:
    """Give back how many seconds of a minute have passed at the clock time `now`, from 0 to MINUTE_S."""
    return min(max(now - (first + minute * MINUTE_S), 0.0), MINUTE_S)


def finished(minute: int, first: float, now: float) -> bool:
    """True if the whole minute has passed at the clock time `now`."""
    return minute_seconds(minute, first, now) == MINUTE_S


def minute_watts(total: float, seconds: float) -> float | None:
    """Give back the average power of a whole minute in W from its energy in watt-seconds, or None if no time of it was measured.

    Time without a reading counts as 0 W, so the power times the length of the minute is the energy.
    """
    if seconds <= 0.0:
        return None
    return total / MINUTE_S


def total_wh(now: float) -> float | None:
    """Give back the energy since the first reading in Wh, or None without a reading."""
    first, totals, _ = minutes()
    if first is None:
        return None
    return sum(totals) / SECONDS_PER_HOUR


def curves(now: float) -> tuple[list, list]:
    """Give back two lists of graph points `[milliseconds, value]`.

    The average power of every finished minute in W (one point at the start of
    each finished minute and one at the end of the last) and the energy so far
    in Wh, the running minute included (one point at the end of each minute,
    and one at `now`). The values are not rounded, so the energy line rises
    steadily even at a very small power.
    """
    first, totals, seconds = minutes()
    if first is None:
        return [], []
    power_points = []
    energy_points = [[first * MS_PER_S, 0.0]]
    energy = 0.0
    end = first
    for minute, total in enumerate(totals):
        minute_start = first + minute * MINUTE_S
        energy += total / SECONDS_PER_HOUR
        end = minute_start + minute_seconds(minute, first, now)
        if finished(minute, first, now):
            power_points.append([minute_start * MS_PER_S, minute_watts(total, seconds[minute])])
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
    first, totals, seconds = minutes()
    if first is None:
        return []
    result = []
    for minute, total in enumerate(totals):
        mean_watts = minute_watts(total, seconds[minute])
        if mean_watts is None or not finished(minute, first, now):
            continue
        minute_start = first + minute * MINUTE_S
        result.append([minute_start * MS_PER_S, (minute_start + MINUTE_S) * MS_PER_S,
                       mean_watts, total / SECONDS_PER_HOUR])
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


def block_labels(level_list: list, axis_start: float, axis_end: float) -> list:
    """Give back the label above every level of levels(): the energy it added, for example `+3.32 mWh`, or an empty text.

    A label is about LABEL_WIDTH_SHARE (9 %) of the time axis from `axis_start` to `axis_end` wide and sits
    over the middle of its block. The levels get their labels in the order of their energy, the largest
    first. A level whose label would lie on a label that is already there gets an empty text, so a short
    block between two long ones keeps its label and only crowded short blocks lose theirs.
    The energy of every block still shows in the tooltip (with_level_energy).
    """
    label_width = LABEL_WIDTH_SHARE * (axis_end - axis_start)
    labels = [''] * len(level_list)
    taken = []
    for index in sorted(range(len(level_list)), key=lambda number: level_list[number][3], reverse=True):
        middle = (level_list[index][0] + level_list[index][1]) / 2.0
        if all(abs(middle - other) >= label_width for other in taken):
            labels[index] = f'+{power.amount_text(level_list[index][3], "Wh")}'
            taken.append(middle)
    return labels


def window(now: float) -> tuple[float, float]:
    """Give back the start and the end of the energy graph's time axis, in milliseconds.

    From the first reading to now, and at least MIN_WINDOW_S long.
    """
    first, _, _ = minutes()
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
    first, _, _ = minutes()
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
    """Forget all minutes, the latest reading and the start."""
    global start, last, last_watts
    with lock:
        start = None
        last = None
        last_watts = 0.0
        watt_seconds.clear()
        measured_seconds.clear()
