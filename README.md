# Race Driver Safety Monitor (CPX)

A Circuit Playground Express program that tracks a race driver's g-force and cockpit temperature. It shows each one as a danger level from 1 to 8 on the NeoPixel ring and logs a session to the USB serial terminal.

For a step-by-step guide (setup, controls, physics, a simulated session and log plotting), open [`how_to_race_safety_monitor.ipynb`](how_to_race_safety_monitor.ipynb).

## Repository contents
| File | What it is |
|---|---|
| [`Technical_Report.md`](Technical_Report.md) | Final technical report (design, implementation, testing, reflection) |
| `code.py`, `danger_scale.py`, `session_log.py`, `session_update.py`, `ring_display.py` | CircuitPython source code. All five go on the board. |
| [`how_to_race_safety_monitor.ipynb`](how_to_race_safety_monitor.ipynb) | Setup guide, PC simulation of a session, and log capture/plotting |
| [`report_images/`](report_images/) | Hardware diagram and structure chart used in the report |
| [`program_diagram.png`](program_diagram.png) | One-slide overview of how the program works |

## Hardware
Uses only components built into the CPX. No wiring is needed.

| Component | Purpose |
|---|---|
| Accelerometer (LIS3DH, ±8 g) | Resultant g-force: `sqrt(ax² + ay² + az²) / 9.80665` |
| Temperature sensor (thermistor) | Cockpit temperature, smoothed with a moving average |
| Button A / Button B | Start logging / stop logging (B while idle reprints the last summary) |
| Slide switch | Chooses whether the bar shows g-force or temperature |
| NeoPixels 0–7 | Danger bar, levels 1–8. Blue→violet = g-force, yellow→red = temperature |
| NeoPixel 8 / 9 | Blinking warning lights for temperature (red) and g-force (violet). They stay on until the next session starts |
| Red LED (D13) | On while logging |
| Speaker | Beeps on a danger-level impact or when the temperature first reaches the danger level |

### Danger scale
| Level | 1 | 2 | 3 | 4 | 5 | 6 ⚠ | 7 ⚠ | 8 ⚠ |
|---|---|---|---|---|---|---|---|---|
| g-force | <2 g | 2 g | 3 g | 4 g | 5 g | 6 g | 7 g | ≥8 g |
| Temp | <26 °C | 26 | 28 | 30 | 32 | 34 | 36 | ≥38 °C |

Thresholds are constants at the top of `danger_scale.py` and `session_log.py`.

## Running
1. Install CircuitPython on the CPX (https://circuitpython.org/board/circuitplayground_express/). The `adafruit_circuitplayground` library is built into the CPX firmware, so no extra libraries are needed.
2. Copy all five `.py` files to the `CIRCUITPY` drive: `code.py`, `danger_scale.py`, `session_log.py`, `session_update.py`, `ring_display.py`. The board restarts and runs `code.py` automatically.
   - The program is split into small modules because the CPX has only about 16 KB of free RAM and cannot compile one large file (it fails with a `MemoryError`).
3. Open a serial terminal (Mu's Serial button, or VS Code's Serial Monitor) to see the log.

## Log format
Data rows are CSV (`time_s,g_force,g_level,temp_c,temp_level`) and are written every 0.5 s. Impact events and the session summary are printed on lines that start with `#`, so a CSV reader can skip them.
