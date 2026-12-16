# How to operate (AutoFirmware)

For the tracker with **AutoFirmware** on the left Nano (`A_MATLAB`) and **MotorFirmware** on the right Nano.
The original way with MATLAB and `arduino()` is in [`../CurrentFirmware/HowToOperate.md`](../CurrentFirmware/HowToOperate.md); don't use it with this firmware (see MATLAB mode below).

## Two switches

| Switch | Where | Positions | What it does |
|---|---|---|---|
| Mode switch | left Nano, D2 | **AUTO** (open) / **MATLAB** (to GND) | Where the sun angle comes from: the Nano's own clock and sun calculation, or MATLAB over USB. Can be flipped while running. |
| IMU switch | PCB (`S_PROGRAMM`, right Nano D7) | **AN** / **AUS** | AUS: you point the panel South by hand. AN: at power-on the compass measures the direction once and the panel turns to South by itself. **Only change it with the power off.** |

Both combinations work: AUTO or MATLAB, each with IMU AN or AUS.

## Before every power-on: alignment

The right Nano has no home position. Wherever the mast stands at power-on is its start. So do the alignment **before every power-on**, also when the tracker was parked overnight.

### IMU AUS

1. Power OFF. IMU switch on **AUS**.
2. Set the panel upright using the servo linkage.
3. Turn the whole base so the panel faces **South**.
4. Keep the base level.

### IMU AN

1. Power OFF. IMU switch on **AN**.
2. Set the panel upright using the servo linkage.
3. Turn the panel into the **start pose of Figure 2** (page 2 of `Bedienungsanleitung.pdf`): the panel bar lies across the base arrow and the solar-cell face points **opposite** to the arrow.

   ![Panel start pose for IMU mode](../images/figure2.png)

4. Place the whole tracker so the panel faces **roughly South** (within about 50°). The start sequence turns the panel the rest of the way. Further away from South the tracker still follows the sun, but once a day the panel makes one full turn back: at the moment the sun passes behind the direction the panel had at power-on.
5. Keep the base level (phone level app, within about 1°). The compass heading has no tilt correction: on a base tilted by 2° it can be about 4° off.
6. Keep magnets, metal and laptops at least 1 m away from the IMU. Indoors, metal in the room (table frames, radiators, the building) can bend the magnetic field. On 1 Dec 2026 the panel ended at South at good spots and about 30° away at a bad one (judged by eye), the same every time at that spot. So start at a spot that is known to be good, and at a new spot do one test start and check where the panel ends. A full start sequence was never run outdoors.

## Start

1. Do the alignment for the IMU switch position.
2. Set the mode switch (AUTO or MATLAB).
3. Unplug the USB cable from the left Nano (USB alone also powers both Nanos). Connect the charged power bank and turn the power ON.
4. To watch the tracker on the Mac, plug the USB cable into the left Nano now and open the port **within about 25 s of power-on**: start the bridge (commands in [`../Dashboard/README.md`](../Dashboard/README.md)) or the monitor:
   ```bash
   cd AutoFirmware
   pio device monitor
   ```
   Opening the port restarts the left Nano, so the start sequence begins again. In the first 25 s that is fine: the compass is still measuring and nothing has moved. **With IMU AN, don't open the port later than that.** The left Nano would measure again with the motor powered and the panel turned, and the panel can end up somewhere else. If you were too late, leave the port closed or power-cycle and start again.
5. Right after the start the left Nano prints `IMU switch AN` or `IMU switch AUS`. It remembers this position until the next power-off.

### Start sequence with IMU AN (about 30 to 50 s, LED off)

**Don't touch the tracker during this.**

| Step | Time | What happens |
|---|---|---|
| Settle | 3 s | nothing moves |
| Measure | 25 s | the compass is read about 536 times and averaged |
| Turn | up to 20 s | the panel turns to South |
| Hold | 3 s | the panel stays at South |
| Running | – | normal AUTO or MATLAB mode |

The compass is used for tracking **only here**. Every sun angle afterwards is corrected with this one measurement. If the tracker is moved while running, power-cycle it and do the alignment again. (The telemetry line reads the compass once per second, but only to show it in the dashboard; it never moves the panel.)

With IMU AUS there is no start sequence; tracking starts right away.

### AUTO mode

Nothing else to do. Every 30 s the Nano reads its clock, calculates the sun position and sends it to the right Nano. No computer needed.

The clock (DS1302) runs on **CET (winter time) all year**. Set it with `pio test -e nanosetup -f setup/test_rtc_set` (see [`test/README.md`](test/README.md)), only when the Mac is on winter time.

### MATLAB mode

Only one program can use the USB port, so there are two ways.

#### With the dashboard (bridge running)

1. Start the bridge inside `Dashboard/` (commands in [`../Dashboard/README.md`](../Dashboard/README.md)). Like the monitor, starting the bridge restarts the left Nano, so with IMU AN start it within about 25 s of power-on (see Start, step 4).
2. Open `MatlabSerial/AusgabeSonnenstandBridge.m` and click Run. There is no port to set, and the Nano does not restart.
3. MATLAB sends the sun angle every 30 s. Stop with Ctrl+C, then type `clear s`. The bridge keeps running.

#### Without the dashboard (USB directly)

1. Close the PlatformIO monitor and stop `bridge.py` (Ctrl+C in its terminal).
2. Open `MatlabSerial/AusgabeSonnenstandSerial.m`, set `port` (find it with `serialportlist("available")`), click Run. Opening the port restarts the left Nano, so with IMU AN click Run within about 25 s of power-on (see Start, step 4).
3. MATLAB sends the sun angle every 30 s. Stop with Ctrl+C, then type `clear s`.

**Never run the old `AusgabeSonnenstand.m` on this Nano.** Its `arduino()` call replaces AutoFirmware with MATLAB's own firmware.

You can also type angles by hand in the PlatformIO monitor: `azimuth elevation`, then Enter, e.g. `120 10`. Keep the elevation low while testing (the panel holder arm broke at 70° on 4 Nov 2026). With IMU AN, lines are ignored until the start sequence is done.

## What the tracker does

- **Night:** if the sun is at or below the horizon, the panel parks upright:
  - IMU AUS: at the start direction (South, as you placed it).
  - IMU AN: at the South found in the start sequence.
- **Faults:** the LED blinks fast and tracking stops until a power-cycle. The left Nano sends the park target (upright, start direction) once and does not send it again; if the right Nano does not take it, the panel stays where it is. After the fault `right Nano not answering` no park is sent, because nobody would receive it: the panel stays where it is.

## LED (left Nano)

| LED | Meaning |
|---|---|
| Off | Start sequence (IMU AN) |
| Slow blink | AUTO, everything OK |
| Always on | MATLAB, everything OK |
| Fast blink | Fault. Read the message in the monitor (table below), then power-cycle. |

## Messages and what to do

"Power-cycle" means: power OFF **and** unplug the USB cable (USB also powers the left Nano), do the alignment, then start again.

| Message | Meaning | What to do |
|---|---|---|
| `Hybrid firmware, SEND_I2C = ON` | Left Nano started | – |
| `IMU switch AN` / `IMU switch AUS` | IMU switch read at the start | – |
| `START   hands off, measuring in 3 s` | Start sequence began (IMU AN) | Don't touch the tracker. |
| `START   measuring 25 s` | Compass is being read | – |
| `START   reads=...  field=...  z=...  h=...  panel=...  south=...  ack=0/0` | Result: `reads` = good compass reads, `field` and `z` = strength of the magnetic field across and down (no unit), `h` = direction of the sensor, `panel` = where the panel faced at power-on, `south` = where it turns to | – |
| `START   motor stopped -> hold 3 s` | Panel reached South | – |
| `START   done -> running` | Start sequence finished | – |
| `AUTO    <time>  az=...  el=...  ack=0/0` | IMU AUS: sun angle sent; `ack=0/0` = the right Nano got both bytes | – |
| `AUTO    <time>  sun=...  el=...  panel=...  az=...  ack=0/0` | IMU AN: sun angle (`sun`) and the corrected angle sent (`az`) | – |
| `... PARK` / `... PARK south` | Night | – |
| `ack=` with numbers other than `0/0` | Right Nano did not get the bytes | Check the I2C wires between the Nanos. |
| `AUTO    RTC stopped / not valid / frozen -> nothing sent` | Clock problem, nothing sent | Check the RTC wires (D5, D6, D7); set the clock again. |
| `ignored: switch on AUTO` | A MATLAB line arrived in AUTO | Flip the mode switch to MATLAB. |
| `MATLAB  bad line -> ignored` | Line was not `azimuth elevation` | Check the format (dot, not comma). |
| `MATLAB  ignored: startup not finished` | Line came during the start sequence | Wait until `START   done -> running`. |
| `MATLAB  ignored: fault -> power-cycle` | Line came after a fault | Power-cycle. |
| `MATLAB  timeout -> panel stays` | No good line for 180 s | Restart the MATLAB script. The panel keeps its position. |
| `line too long -> ignored` | Serial line too long | Check what is sent. Everything a program sends to the bridge's port 5555 goes to the Nano, also a web browser opened on that port (the dashboard is on port 8080). |
| `START   no good compass reads -> power-cycle` | The compass gave no usable reading | Check the IMU cable, power-cycle. |
| `START   turn not finished -> power-cycle` | The turn to South took longer than 20 s | Check the motor and the right Nano, power-cycle. |
| `right Nano not answering -> power-cycle` | Right Nano did not answer within 5 s of the start | Check the right Nano and the I2C wires, power-cycle. |
| `IMU switch answer differs -> asking again` | One answer of the right Nano showed the other IMU switch position | Nothing; the next answer a second later decides. Once in a while is a bus glitch. |
| `IMU switch moved -> power-cycle` | Two answers in a row showed the other IMU switch position | Do the alignment for the new position, power-cycle. |
| `FAULT   az=180.0000  el=0.0000 ... PARK` | Park target sent once after a fault (not after `right Nano not answering`) | Read the message above it. |
| `T:MODE=A ST=6 FLT=0 ...` | Telemetry for the dashboard, once per second | Nothing. The keys are explained in [`../Dashboard/README.md`](../Dashboard/README.md). To switch it off, set `SEND_TELEMETRY = false` in `include/config/Settings.h`. |

## Stop

1. Turn the tracker's power OFF.
2. In MATLAB mode: Ctrl+C in MATLAB, then `clear s`. If the bridge runs: Ctrl+C in its terminal too.
3. Disconnect USB and the power bank if packing away.

The switches can stay where they are. Before the next power-on, do the alignment again.