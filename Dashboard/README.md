# Dashboard

Shows what the tracker is doing, live in the browser. Runs on the laptop only (127.0.0.1, no internet).

## Start

All commands run inside `Dashboard/`.

| Step | Command |
|---|---|
| Once: create the environment | `python3 -m venv .venv` |
| In every new terminal | `source .venv/bin/activate` |
| Once: install the packages | `pip install -r requirements.txt` |
| List the serial ports | `python bridge.py` |
| Terminal 1: start the bridge (keep it running) | `python bridge.py /dev/cu.wchusbserial130` |
| Terminal 2: start the dashboard | `python app.py` |

Then open `http://127.0.0.1:8080`. The port name changes with the USB socket.

## MATLAB through the bridge

With the bridge running, MATLAB sends the sun position through it, so MATLAB mode and the dashboard work at the same time.

1. Start the bridge first (Terminal 1 above).
2. Set the mode switch to **MATLAB**.
3. In MATLAB, run `MatlabSerial/AusgabeSonnenstandBridge.m`. There is no port to set.

| Where | What you see |
|---|---|
| MATLAB Command Window | `Connected to the bridge (127.0.0.1:5555)`, then every 30 s one `sent: ...` line with the azimuth and elevation, and the Nano's answer under it (`Nano: MATLAB  ...`). No `T:` lines: the script skips them. |
| Dashboard | Status shows `Mode: MATLAB`. Sun direction and Sun height (`SUN`, `SEL`) in the Values block are the angles MATLAB sent. Messages shows one `MATLAB  ...` line every 30 s. |
| MATLAB, when the bridge is not running | The script stops with `Could not connect to the bridge at 127.0.0.1:5555. Is bridge.py running?` |

The left Nano does not restart when the script connects, so the start sequence does not run again.

While the bridge runs it holds the USB port: `AusgabeSonnenstandSerial.m` and the PlatformIO monitor cannot open it. Stop the bridge first (Ctrl+C in Terminal 1) to use them.

Stop the script with Ctrl+C in MATLAB, then type `clear s`. The bridge and the dashboard keep running.

## The page

The page loads the fonts Inter and JetBrains Mono from Google Fonts. Without internet the browser uses its own fonts; everything else works the same.

| Part | What it shows |
|---|---|
| Header (top right) | Two badges: whether the dashboard is connected to `bridge.py` (green or red dot), and whether telemetry is arriving (`Live telemetry`, or `No telemetry · last known values` after 3 s without a `T:` line). |
| Status | The place to look when something is wrong. One line with mode, IMU switch and start sequence, and the fault. Three more lines appear in red only when needed: what to do after a fault, the problem line while `ERR=1`, and the warning that the compass reads more than 5° away from power-on. Grey = no telemetry line for 3 s, the text is the last one known. |
| Panel | Panel voltage `U` in volts, current `I` and power `P`, calculated from `A0` and `A1`. The current and the power have 3 significant digits: in mA and mW below 1 A and 1 W (`I = 15.1 mA`, `P = 25.1 mW`), in A and W from there up (`I = 1.02 A`, `P = 6.00 W`). A `?` means there is no reading (no finished sum yet, or after a fault). Grey = last known values. With nothing plugged into the USB socket no current flows: the current and the power shown then are measurement noise. |
| Compass | Panel direction, sun, compass reading now and direction at power-on. |
| Values | Top right. Every key of the telemetry line in its own tile, in words or with its unit (`IMU=1` shows as IMU switch `on`, `A0` as the panel voltage in V, `A1` as the current in mA below 1 A). Hovering over a tile shows the raw flag and what it means, for example `IMU=1 · 1 = on, 0 = off`. Grey = old or never received. |
| Side view | The tracker seen from the side: the panel tilted by `EL` (0° = upright, 90° = flat) and the height of the sun `SEL`, both on a scale from 0° (the horizon) to 90° (straight up). Below the horizon the sun is an empty circle at 0°. The tilt is the last target the right Nano took, not a measured angle. The view compares heights only; the compass shows whether the panel is turned towards the sun. Grey = last known values. |
| Top view | The tracker seen from above with north up, on the same circle as the compass: the base plate as it stands on the ground (its board side faces the direction `PAN`), the panel as a bar with an arrow showing where it faces now, and the sun. The base is only drawn with the IMU switch on, because `PAN` is only measured then. The panel direction comes from `AZ`, the last target the right Nano took, not a measured angle. Grey = last known values. |
| Graphs | Panel voltage, current and power over the last 10 minutes, one point per telemetry line. The top of each graph adjusts itself to the highest value in the 10 minutes: 10 % above it, rounded up to a clean number. It never goes below 5 V, 0.1 A and 0.5 W, so that noise is not stretched over the whole graph. A break in a line means there was no reading. The graphs start empty every time `app.py` starts. |
| Energy | The energy the panel has given since the first power reading, with 3 significant digits: in mWh below 1 Wh (`E = 3.34 mWh`), in Wh from 1 Wh up (`E = 1.72 Wh`, with the same energy in kWh on the line below). Measured: the time between two readings counts with the average of their two powers, and these energies are added up, so it works with any light source. A pause longer than 3 s between two readings counts as nothing: while no readings arrive (USB unplugged, bridge stopped, after a fault) the energy does not rise. Nothing is rounded before it is shown, so a very small power still adds up. Two graphs on the same time axis. Top: the power of the finished minutes as green blocks, in mW while the highest minute is below 1 W, else in W. The height of a minute is its energy divided by the length of the minute, so the area of a block is exactly its energy; a minute that was only partly measured is lower. Neighbouring minutes form one level (one block) while their power stays within 10 % of the level's first minute, or within 0.02 W of it if that is more; the number above a block is the energy it added. The blocks with the most energy get their numbers first; a block only stays without a number if its number would lie on one that is already there, so a short block between two long ones keeps its number. The blocks change once per minute: the running minute is added to them when it is finished. Bottom: the energy so far, the block areas added up plus the running minute (purple line, moves live), in mWh below 1 Wh, else in Wh. Hovering over a graph shows the value as text, for the power with the energy of its block, for example `25.4 mW · block +3.34 mWh`. A minute without any measured time has no block and ends a level. `E = ? Wh` means there was no power reading yet. With nothing plugged into the USB socket the noise is added up too, so the energy rises a little. The count starts again every time `app.py` starts. |
| Messages | Every line from the Nano except the `T:` lines. The reason for a problem line is here. |

## Files

| File | What it does |
|---|---|
| `bridge.py` | Opens the USB port once and shares it: every line from the Nano goes to all connected programs, every line from a program goes to the Nano (TCP `127.0.0.1:5555`). |
| `link.py` | Reads the Nano's lines from the bridge in the background. Hands the `T:` lines to `telemetry.py`, adds their panel readings to `history.py` and `energy.py` and keeps the latest messages. |
| `telemetry.py` | Turns a `T:` line into values and keeps the latest value of every key with the time it arrived. |
| `app.py` | The page in the browser. Only reads from `link.py`, `telemetry.py`, `history.py` and `energy.py`, never from the serial port. |
| `angles.py` | Angle maths: the direction the panel faces now, and the difference between two directions. |
| `compass.py` | Draws the compass as an SVG picture. |
| `sideview.py` | Draws the side view (panel tilt and sun height) as an SVG picture. |
| `topview.py` | Draws the top view (base plate, panel and sun with north up) as an SVG picture. |
| `status.py` | Turns the codes `MODE`, `IMU`, `ST`, `FLT` and `ERR` into words for the Status block: the status line, what to do after a fault, the problem line and the moved-warning. |
| `readable.py` | Turns every key of the telemetry line into a title, a value in words or with its unit, and a hint with the raw flag, for the Values tiles. |
| `power.py` | Turns the sums `A0` and `A1` into volts, amps and watts for the Panel block. Also writes a current, a power or an energy as text with 3 significant digits (`amount_text`: mA, mW and mWh below 1 A, 1 W and 1 Wh). |
| `history.py` | Keeps the last 10 minutes of volts, amps and watts for the graphs, one point per telemetry line. In memory only. Also works out the top of each graph's value axis (`clean_top`). |
| `energy.py` | Adds up the measured power over time: the energy between every two readings, the energy and the average power of every minute since the first reading, and the texts and graph points for the Energy block. In memory only. |
| `test_*.py` | Tests for the file of the same name. |

## Tests

Inside `Dashboard/`, with the environment active:

```
pytest
```

The last line should say that all tests passed, for example `168 passed`.

## Telemetry line

The left Nano prints one line per second that starts with `T:`. All other lines are the normal messages from `AutoFirmware/HowToOperate.md`.

```
T:MODE=A ST=6 FLT=0 ERR=0 IMU=1 MOV=0 SUN=253.7 SEL=-10.4 PAN=303.2 HDG=303.5 AZ=56 EL=0 A0=2712 A1=19
```

Pairs of `key=value`, separated by one space. A key without a valid value is left out. The dashboard ignores keys it does not know.

| Key | Meaning | Values |
|---|---|---|
| `MODE` | Mode switch | `A` = AUTO, `M` = MATLAB |
| `ST` | Start sequence | 0 waiting, 1 settling, 2 measuring, 3 aiming, 4 turning, 5 holding, 6 done |
| `FLT` | Fault (stays until a power-cycle) | 0 none, 1 right Nano not answering, 2 IMU switch moved, 3 compass, 5 turn too long (4 is not used any more) |
| `ERR` | Problem that can go away again: clock problem, target not taken by the right Nano, or no MATLAB line for 180 s. The LED blinks fast; the Status block shows a problem line and the message log says which one. | 1 = yes, 0 = no |
| `IMU` | IMU switch | 1 = on, 0 = off |
| `MOV` | Stepper moving | 1 = yes, 0 = no |
| `SUN` | Sun azimuth, last value calculated (AUTO) or received (MATLAB) | degrees from true north, 1 decimal |
| `SEL` | Sun elevation, same source | degrees, 1 decimal |
| `PAN` | Direction the panel faced at power-on, measured in the start sequence. Only with the IMU switch on. | degrees from true north, 1 decimal |
| `HDG` | The same direction measured now (live compass, display only). Left out while the stepper moves, during the start sequence and after a failed read. | degrees from true north, 1 decimal |
| `AZ` | Azimuth last sent to the right Nano. 180 = the direction at power-on. | degrees, steps of 2 |
| `EL` | Elevation last sent to the right Nano. 0 = panel upright. | degrees |
| `A0` | Panel voltage reading from the right Nano (pin A0, voltage divider): sum of 16 readings. Left out while the right Nano has no finished sum, did not answer, or after a fault. | 0 to 16368 |
| `A1` | Current reading from the right Nano (pin A1, across the 1/3 Ω measuring resistors): sum of 16 readings. Left out like `A0`. | 0 to 16368 |

### What the dashboard calculates

Direction the panel faces now, with the IMU switch on:

$$\text{panel}_{\text{now}} = \text{PAN} + (\text{AZ} - 180^\circ)$$

With the IMU switch off the panel was placed facing South by hand, so $\text{panel}_{\text{now}} = \text{AZ}$.

If `HDG` and `PAN` differ by more than 5°, the tracker was moved after power-on (or something disturbs the compass). The Status block then shows a warning.

The left Nano asks the right Nano once per second. The right Nano finishes a new sum about every second (about every 2 s while the stepper turns), so a sum can show up twice. Sum ÷ 16 is the average reading, 0 to 1023.

Panel voltage, current and power (`power.py`), with $U_{\text{ref}} = 4.35\ \text{V}$ (the right Nano's 5V pin, measured with a multimeter on 16 Dec 2026 while powered as in normal use; with 5.0 V the dashboard showed 23.4 V where the multimeter showed 20.4 V):

$$U = \frac{\text{A0}}{16} \cdot \frac{U_{\text{ref}}}{1023} \cdot \frac{10\ \text{k}\Omega + 2.2\ \text{k}\Omega}{2.2\ \text{k}\Omega} \qquad I = \frac{\text{A1}}{16} \cdot \frac{U_{\text{ref}}}{1023} \cdot \frac{1}{\tfrac{1}{3}\ \Omega} \qquad P = U \cdot I$$

With nothing plugged into the USB socket no current flows. Pin A1 still reads a little then: the current and the power shown then are measurement noise.

$U_{\text{ref}}$ is in both $U$ and $I$, so an error in it counts twice in the power and in the energy: with 5.0 V instead of 4.35 V they were $\left(\tfrac{5.0}{4.35}\right)^2 \approx 1.32$ times too high. The voltage at the 5V pin depends on how the tracker is supplied (power bank, USB cable), so measure it once in the setup that is really used and set `REFERENCE_V` in `power.py` to it.

Energy since the first power reading (`energy.py`), with $P_{i-1}$ and $P_i$ two readings that follow each other and $\Delta t_i$ the time between them in hours. A pause longer than 3 s counts as nothing:

$$E = \int P \, dt \approx \sum_i \frac{P_{i-1} + P_i}{2} \cdot \Delta t_i \quad [\text{Wh}], \qquad \Delta t_i \le 3\ \text{s}$$

Power of minute $k$ in the green blocks, with $E_k$ the energy that fell into that minute:

$$\bar{P}_k = \frac{E_k}{\tfrac{1}{60}\ \text{h}}$$

Example: 6 W for one minute gives $6\ \text{W} \cdot \tfrac{1}{60}\ \text{h} = 0.1\ \text{Wh}$, shown as `100 mWh`. In room light, 0.025 W for one minute gives $0.025\ \text{W} \cdot \tfrac{1}{60}\ \text{h} \approx 0.417\ \text{mWh}$. If the readings stop after 15 s of a minute at 6 W, that minute has $6\ \text{W} \cdot 15\ \text{s} = 25\ \text{mWh}$ and its block is 1.5 W high.

Minute $k$ joins the current level, whose first minute has the power $\bar{P}_{\text{first}}$, when

$$|\bar{P}_k - \bar{P}_{\text{first}}| \le \max(0.1 \cdot \bar{P}_{\text{first}},\ 0.02\ \text{W})$$

Example: at 0.025 W a level allows 0.02 W either way, so the noise of a few mW stays in one level; at 6 W it allows 0.6 W.

### Planned keys (right Nano, later)

| Key | Meaning |
|---|---|
| `PAZ` | Azimuth the stepper has really reached |
| `PEL` | Elevation the servo has really reached |

Voltage, current and power are calculated in the dashboard from `A0` and `A1`.