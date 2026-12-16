import time

from nicegui import app, ui

import angles
import compass
import energy
import history
import link
import sideview
import status
import telemetry
import topview
import power
import readable

HEAD_HTML = '''
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet"
      href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap">
<style>
  body {
    background: #f3f5f8;
    color: #0f172a;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  .mono { font-family: 'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace; }
  .card {
    background: #ffffff;
    border: 1px solid #e5e8ee;
    border-radius: 16px;
    padding: 18px 20px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04), 0 4px 16px rgba(15, 23, 42, 0.03);
  }
  .eyebrow {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #64748b;
  }
  .pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 5px 12px;
    border-radius: 999px;
    border: 1px solid #e5e8ee;
    background: #ffffff;
    font-size: 13px;
    font-weight: 500;
  }
  .dot { width: 8px; height: 8px; border-radius: 999px; display: inline-block; }
  .chip {
    background: #f8fafc;
    border: 1px solid #eef1f5;
    border-radius: 10px;
    padding: 6px 10px;
  }
  .tile {
    background: #f8fafc;
    border: 1px solid #eef1f5;
    border-radius: 12px;
    padding: 12px 14px;
    border-left-width: 4px;
  }
  .view svg { font-family: 'Inter', -apple-system, BlinkMacSystemFont, system-ui, sans-serif; max-width: 100%; height: auto; }
  .terminal { background: #0f172a; color: #cbd5e1; border-radius: 12px; padding: 12px 14px; }
</style>
'''

STATE_STYLE = 'text-base font-medium text-slate-900'
FAULT_STYLE = 'font-semibold text-red-700'
FAULT_HELP_STYLE = 'text-red-700'
OLD_TEXT_STYLE = 'text-slate-400'
PANEL_STYLE = 'mono text-2xl font-semibold text-slate-900'
VALUE_STYLE = 'text-sm font-semibold leading-tight text-slate-900'
OLD_VALUE_STYLE = 'text-sm font-semibold leading-tight text-slate-400'
NOTE_STYLE = 'text-xs text-slate-500'
BRIDGE_ON_DOT = 'dot bg-emerald-500'
BRIDGE_OFF_DOT = 'dot bg-red-500'
LIVE_STYLE = 'pill text-emerald-700'
NOT_LIVE_STYLE = 'pill text-slate-500'

FONT = 'Inter, -apple-system, BlinkMacSystemFont, system-ui, sans-serif'
AXIS_GREY = '#94a3b8'
GRID_GREY = '#eef1f5'
GRAPH_STYLE = 'w-full h-56'
VOLTS_LOWEST_TOP = 5.0
AMPS_LOWEST_TOP = 0.1
WATTS_LOWEST_TOP = 0.5
VOLTS_COLOUR = '#2a78d6'
AMPS_COLOUR = '#c2410c'
WATTS_COLOUR = '#15803d'
ENERGY_COLOUR = '#7c3aed'
ENERGY_GRAPH_STYLE = 'grow min-w-0 h-72'
ENERGY_HALF_STYLE = 'w-full h-44'
SMALL_TITLE = {'fontSize': 12, 'fontWeight': 600, 'color': '#334155'}
BLOCK_STYLE = {'color': WATTS_COLOUR, 'opacity': 0.12, 'borderColor': '#ffffff', 'borderWidth': 1}
ENERGY_S = 2.0
POWER_BLOCKS_TITLE = 'Power in {unit} (one block per level)'
ENERGY_LINE_TITLE = 'Energy in {unit} (the block areas added up)'
TOOLTIP_TEXT = "params => params[0].axisValueLabel + '<br>' + params[0].marker + params[0].data[2]"

AXIS_STYLE = {'axisLabel': {'color': AXIS_GREY, 'hideOverlap': True},
              'axisLine': {'lineStyle': {'color': GRID_GREY}},
              'splitLine': {'lineStyle': {'color': GRID_GREY}}}


def graph(title: str, top: float, colour: str) -> ui.echart:
    """Add one live graph: the time along the bottom, the values from 0 to `top` up the side (draw_graphs moves the top)."""
    return ui.echart({
        'animation': False,
        'color': [colour],
        'textStyle': {'fontFamily': FONT},
        'title': {'text': title, 'left': 0, 'textStyle': {'fontSize': 13, 'fontWeight': 600, 'color': '#0f172a'}},
        'grid': {'left': 40, 'right': 12, 'top': 40, 'bottom': 26},
        'tooltip': {'trigger': 'axis'},
        'xAxis': {'type': 'time', **AXIS_STYLE, 'splitLine': {'show': False}},
        'yAxis': {'type': 'value', 'min': 0, 'max': top, **AXIS_STYLE},
        'series': [{'type': 'line', 'name': title, 'data': [], 'showSymbol': False,
                    'lineStyle': {'width': 2}, 'areaStyle': {'opacity': 0.08}}],
    }).classes(GRAPH_STYLE)


def power_blocks_graph() -> ui.echart:
    """Add the power graph of the Energy block: one green block per level at its average power.

    draw_energy sets the unit (mW or W) in the title. The tooltip shows the text that comes with each point.
    """
    return ui.echart({
        'animation': False,
        'color': [WATTS_COLOUR],
        'textStyle': {'fontFamily': FONT},
        'title': {'text': POWER_BLOCKS_TITLE.format(unit='mW'), 'left': 0, 'textStyle': SMALL_TITLE},
        'grid': {'left': 50, 'right': 20, 'top': 52, 'bottom': 24},
        'tooltip': {'trigger': 'axis', ':formatter': TOOLTIP_TEXT},
        'xAxis': {'type': 'time', **AXIS_STYLE, 'splitLine': {'show': False}},
        'yAxis': {'type': 'value', 'min': 0, 'splitNumber': 3, **AXIS_STYLE},
        'series': [
            {'type': 'line', 'data': [], 'showSymbol': False, 'step': 'end',
             'markArea': {'silent': True, 'itemStyle': BLOCK_STYLE,
                          'label': {'position': 'top', 'color': '#14532d', 'fontSize': 11, 'fontWeight': 600},
                          'data': []}},
        ],
    }).classes(ENERGY_HALF_STYLE)


def energy_line_graph() -> ui.echart:
    """Add the energy graph of the Energy block: the blocks above added up.

    draw_energy sets the unit (mWh or Wh) in the title. The tooltip shows the text that comes with each point.
    """
    return ui.echart({
        'animation': False,
        'color': [ENERGY_COLOUR],
        'textStyle': {'fontFamily': FONT},
        'title': {'text': ENERGY_LINE_TITLE.format(unit='mWh'), 'left': 0, 'textStyle': SMALL_TITLE},
        'grid': {'left': 50, 'right': 20, 'top': 44, 'bottom': 24},
        'tooltip': {'trigger': 'axis', ':formatter': TOOLTIP_TEXT},
        'xAxis': {'type': 'time', **AXIS_STYLE, 'splitLine': {'show': False}},
        'yAxis': {'type': 'value', 'min': 0, 'splitNumber': 3, **AXIS_STYLE},
        'series': [
            {'type': 'line', 'data': [], 'showSymbol': False, 'lineStyle': {'width': 2}},
        ],
    }).classes(ENERGY_HALF_STYLE)


def tile(caption: str, colour: str) -> ui.label:
    """Add one tile of the Panel block and give back the label that shows the value."""
    with ui.column().classes('tile gap-1 grow basis-0 min-w-0').style(f'border-left-color: {colour}'):
        ui.label(caption).classes('eyebrow')
        return ui.label()


@ui.page('/')
def index() -> None:
    ui.add_head_html(HEAD_HTML)

    with ui.column().classes('w-full max-w-[1320px] mx-auto gap-5 px-2 py-4'):
        with ui.row().classes('w-full items-center justify-between'):
            with ui.column().classes('gap-0'):
                ui.label('Solar tracker').classes('text-3xl font-semibold tracking-tight')
                ui.label('Two-axis PV tracker · live from the left Nano').classes('text-sm text-slate-500')
            with ui.row().classes('items-center gap-2'):
                live_pill = ui.label()
                with ui.element('div').classes('pill'):
                    bridge_dot = ui.element('span').classes(BRIDGE_OFF_DOT)
                    bridge_status = ui.label()

        with ui.row().classes('w-full no-wrap items-stretch gap-5'):
            with ui.column().classes('grow basis-0 min-w-0 gap-5'):
                with ui.column().classes('card w-full gap-2'):
                    ui.label('Status').classes('eyebrow')
                    with ui.row().classes('items-baseline gap-x-6 gap-y-1'):
                        state_line = ui.label()
                        fault_line = ui.label()
                    fault_help = ui.label().classes('whitespace-pre-line')
                    problem_line = ui.label()
                    moved_warning = ui.label().classes(FAULT_STYLE)

                with ui.column().classes('card w-full gap-3'):
                    ui.label('Panel').classes('eyebrow')
                    with ui.row().classes('w-full no-wrap gap-3'):
                        volts_label = tile('Voltage', VOLTS_COLOUR)
                        amps_label = tile('Current', AMPS_COLOUR)
                        watts_label = tile('Power', WATTS_COLOUR)
                    ui.label(power.NOISE_NOTE).classes(NOTE_STYLE)

            with ui.column().classes('card w-[480px] shrink-0 gap-3'):
                with ui.row().classes('w-full items-baseline justify-between'):
                    ui.label('Values').classes('eyebrow')
                    ui.label('grey = old · hover a tile for the raw flag').classes(NOTE_STYLE)
                value_labels = {}
                value_hints = {}
                with ui.element('div').classes('grid grid-cols-4 gap-2 w-full'):
                    for key in readable.KEYS:
                        with ui.column().classes('chip gap-0.5 cursor-default'):
                            ui.label(readable.TITLES[key]).classes('eyebrow text-[10px] leading-tight')
                            value_labels[key] = ui.label()
                            value_hints[key] = ui.tooltip().classes('mono text-xs')

        with ui.element('div').classes('grid grid-cols-3 gap-5 w-full'):
            with ui.column().classes('card view gap-2 items-center'):
                ui.label('Compass').classes('eyebrow self-start')
                compass_view = ui.html(compass.draw(None, None, None, None, None, False), sanitize=False)
            with ui.column().classes('card view gap-2 items-center'):
                ui.label('Side view').classes('eyebrow self-start')
                side_view = ui.html(sideview.draw(None, None, False), sanitize=False)
            with ui.column().classes('card view gap-2 items-center'):
                ui.label('Top view').classes('eyebrow self-start')
                top_view = ui.html(topview.draw(None, None, None, None, False), sanitize=False)

        with ui.column().classes('card w-full gap-2'):
            ui.label('Graphs · last 10 minutes').classes('eyebrow')
            with ui.element('div').classes('grid grid-cols-3 gap-5 w-full'):
                volts_graph = graph('Panel voltage U in V', VOLTS_LOWEST_TOP, VOLTS_COLOUR)
                amps_graph = graph('Panel current I in A', AMPS_LOWEST_TOP, AMPS_COLOUR)
                watts_graph = graph('Panel power P in W', WATTS_LOWEST_TOP, WATTS_COLOUR)

        with ui.column().classes('card w-full gap-2'):
            ui.label('Energy · the area of each green block is the energy it added').classes('eyebrow')
            with ui.row().classes('w-full no-wrap items-center gap-8'):
                with ui.column().classes('gap-1 shrink-0 w-72'):
                    energy_label = ui.label().classes(PANEL_STYLE)
                    energy_kwh = ui.label().classes('text-sm text-slate-600')
                    energy_hour = ui.label().classes('text-sm text-slate-700')
                    energy_note = ui.label().classes(NOTE_STYLE)
                with ui.column().classes('grow min-w-0 gap-0'):
                    power_chart = power_blocks_graph()
                    energy_chart = energy_line_graph()

        with ui.column().classes('card w-full gap-2'):
            ui.label('Messages').classes('eyebrow')
            log = ui.log(max_lines=200).classes('terminal mono w-full h-80 text-xs')
    seen = 0

    def refresh() -> None:
        nonlocal seen
        if link.connected:
            bridge_status.text = 'Bridge: connected'
            bridge_dot.classes(replace=BRIDGE_ON_DOT)
        else:
            bridge_status.text = 'Bridge: not connected (start bridge.py)'
            bridge_dot.classes(replace=BRIDGE_OFF_DOT)

        now = time.monotonic()
        live = telemetry.value('ST', now) is not None
        live_pill.text = '● Live telemetry' if live else 'No telemetry · last known values'
        live_pill.classes(replace=LIVE_STYLE if live else NOT_LIVE_STYLE)

        def read(key: str):
            if live:
                return telemetry.value(key, now)
            return telemetry.last_value(key)

        fault = read('FLT')
        state_line.text = status.state_text(read('MODE'), read('IMU'), read('ST'), fault)
        fault_line.text = status.fault_text(fault)
        fault_help.text = status.fault_action(fault)
        text_style = STATE_STYLE if live else f'text-base font-medium {OLD_TEXT_STYLE}'
        fault_style = text_style
        help_style = '' if live else OLD_TEXT_STYLE
        if live and status.has_fault(fault):
            fault_style = f'text-base {FAULT_STYLE}'
            help_style = FAULT_HELP_STYLE
        state_line.classes(replace=text_style)
        fault_line.classes(replace=fault_style)
        fault_help.classes(replace=f'whitespace-pre-line {help_style}')

        problem_line.text = status.problem_text(read('ERR'))
        problem_line.classes(replace=FAULT_STYLE if live else OLD_TEXT_STYLE)

        power_on = read('PAN')
        heading = read('HDG')
        panel = angles.panel_direction(read('IMU'), power_on, read('AZ'))
        compass_view.set_content(compass.draw(panel, read('SUN'), read('SEL'), power_on, heading, live))
        side_view.set_content(sideview.draw(read('EL'), read('SEL'), live))
        top_view.set_content(topview.draw(panel, power_on, read('SUN'), read('SEL'), live))
        moved_warning.text = ''
        if live and heading is not None and power_on is not None:
            moved_by = angles.difference(heading, power_on)
            if abs(moved_by) > angles.MOVED_DEG:
                moved_warning.text = status.moved_text(moved_by)

        panel_volts = power.volts(read('A0'))
        panel_amps = power.amps(read('A1'))
        panel_style = PANEL_STYLE if live else f'{PANEL_STYLE} {OLD_TEXT_STYLE}'
        volts_label.text = power.value_text('U', panel_volts, 1, 'V')
        amps_label.text = power.value_text('I', panel_amps, 2, 'A')
        watts_label.text = power.symbol_text('P', power.watts(panel_volts, panel_amps), 'W')
        volts_label.classes(replace=panel_style)
        amps_label.classes(replace=panel_style)
        watts_label.classes(replace=panel_style)
        for key in readable.KEYS:
            label = value_labels[key]
            current = telemetry.value(key, now)
            shown = current if current is not None else telemetry.last_value(key)
            label.text = readable.value_text(key, shown)
            label.classes(replace=VALUE_STYLE if current is not None else OLD_VALUE_STYLE)
            value_hints[key].text = readable.hint_text(key, shown)

        new_lines, seen = link.lines_since(seen)
        for line in new_lines:
            log.push(line)

    ui.timer(0.5, refresh)

    def draw_graphs() -> None:
        now = time.time()
        start, end = history.window(now)
        lowest_tops = (VOLTS_LOWEST_TOP, AMPS_LOWEST_TOP, WATTS_LOWEST_TOP)
        for chart, points, lowest_top in zip((volts_graph, amps_graph, watts_graph), history.series(now), lowest_tops):
            chart.options['xAxis']['min'] = start
            chart.options['xAxis']['max'] = end
            chart.options['yAxis']['max'] = history.clean_top(history.highest(points), lowest_top)
            chart.options['series'][0]['data'] = points
            chart.update()

    ui.timer(1.0, draw_graphs)

    def draw_energy() -> None:
        now = time.time()
        energy_wh = energy.total_wh(now)
        power_points, energy_points = energy.curves(now)
        level_list = energy.levels(now)
        start, end = energy.window(now)
        watts_factor, watts_unit = energy.graph_unit(history.highest(power_points), 'W')
        wh_factor, wh_unit = energy.graph_unit(energy_wh, 'Wh')

        energy_label.text = energy.energy_text(energy_wh)
        energy_kwh.text = energy.kwh_text(energy_wh)
        energy_hour.text = energy.level_hour_text(now)
        energy_note.text = energy.note_text(now)
        power_chart.options['series'][0]['markArea']['data'] = [
            [{'xAxis': start_ms, 'yAxis': 0, 'name': label},
             {'xAxis': end_ms, 'yAxis': block_watts * watts_factor}]
            for (start_ms, end_ms, block_watts, _, _), label
            in zip(level_list, energy.block_labels(level_list, start, end))]
        for chart in (power_chart, energy_chart):
            chart.options['xAxis']['min'] = start
            chart.options['xAxis']['max'] = end
        power_chart.options['title']['text'] = POWER_BLOCKS_TITLE.format(unit=watts_unit)
        energy_chart.options['title']['text'] = ENERGY_LINE_TITLE.format(unit=wh_unit)
        power_chart.options['series'][0]['data'] = energy.with_level_energy(
            energy.graph_points(power_points, watts_factor, 'W'), level_list)
        energy_chart.options['series'][0]['data'] = energy.graph_points(energy_points, wh_factor, 'Wh')
        power_chart.update()
        energy_chart.update()


    ui.timer(ENERGY_S, draw_energy)


app.on_startup(link.start)

if __name__ in {'__main__', '__mp_main__'}:
    ui.run(host='127.0.0.1', port=8080, title='Solar tracker', show=False)