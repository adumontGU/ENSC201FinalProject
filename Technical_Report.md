# Race Driver Safety Monitor: Technical Report

**ENSC 201-01, Fall 2026, Final Project**
**Author(s):** Adrien Dumont <!-- TO DO: add your partner's name here if you had one -->
**Date:** December 2026

---

## 1. Introduction

### Problem and motivation
Race car drivers face two physical risks that are hard to judge from inside the car: **g-force** from cornering, braking and crashes, and **heat** in a closed cockpit. A large impact load can cause a concussion even when the driver feels fine afterward, and cockpit temperatures well above normal cause fatigue and slower reactions. Crew members and medical staff need a quick way to see whether a driver has been exposed to a dangerous load during a run, and a record they can review afterward.

### Intended functionality
This project turns an Adafruit Circuit Playground Express (CPX) into a small safety monitor that could be mounted in the cockpit. The program:

- measures the resultant g-force with the built-in accelerometer and the temperature with the built-in thermistor
- converts each reading to a **danger level from 1 to 8** and shows it as a bar on the NeoPixel ring, with the slide switch choosing which reading is shown
- detects **impacts** (any continuous run at or above 3 g) and records their peak and duration
- latches **blinking warning lights** and **beeps** when an impact or the temperature reaches the danger zone (level 6 or higher), so the crew can still see the warning after the run
- logs a session to the USB serial terminal as CSV data, and prints a summary with an impact table when the session ends

## 2. Hardware and Software Design

### Hardware components
The project uses only parts built into the CPX, so no external wiring is needed. Figure 1 shows each part, the board pin or bus it uses, and how it connects to the microcontroller.

![Figure 1: Hardware diagram](report_images/hardware_diagram.png)
*Figure 1. Hardware diagram. Inputs (left) feed the ATSAMD21 microcontroller running CircuitPython; outputs (right) are driven by it. The USB cable powers the board and carries the serial log to a laptop.*

| Component | Role in the project |
|---|---|
| LIS3DH accelerometer (±8 g) | Measures x, y and z acceleration for the g-force calculation |
| Thermistor | Measures temperature in °C |
| Button A / Button B | A starts a logging session; B stops it, or reprints the last summary while idle |
| Slide switch | Chooses whether the danger bar shows g-force or temperature |
| NeoPixels 0–7 | Danger bar: the number of lit pixels is the danger level |
| NeoPixels 8 and 9 | Blinking warning lights for temperature (red) and g-force (violet) |
| Speaker | Beeps when a danger-level event happens |
| Red LED (D13) | On while a session is being logged |
| USB serial | Sends the CSV log and session summary to a laptop |

### Code organization
The program is split into five files. Figure 2 shows the structure chart: every function and the functions it calls.

| File | Responsibility |
|---|---|
| `code.py` | Entry point. Reads the sensors, buttons and switch, and runs the main loop. The only file that imports the CPX library. |
| `danger_scale.py` | Physics and scaling: g-force formula, smoothing, 1–8 level mapping, peak hold |
| `session_log.py` | Session lifecycle: create, start and stop a session, print the summary |
| `session_update.py` | Per-sample session work: impact detection, warning latches, CSV rows |
| `ring_display.py` | NeoPixel drawing: danger bar and blinking warning pixels |

![Figure 2: Structure chart](report_images/structure_chart.png)
*Figure 2. Structure chart. Lines connect each function to the functions it calls; box color shows the module.*

### Design decisions
- **Small modules instead of one file.** The CPX has only about 16 KB of free RAM, and CircuitPython compiles each file in RAM when it is imported. The program failed with a `MemoryError` as a single file, so it was split into modules that are each small enough to compile. `code.py` imports the hardware-free modules first, while the most memory is free, then runs `gc.collect()` before importing the large CPX library.
- **Only `code.py` touches the hardware.** The other modules receive sensor values, the current time, or the NeoPixel object as parameters. This avoided a recursion error caused by importing the CPX library from several modules, and it lets the physics and logging code run unchanged on a PC for checking.
- **Session state in one dictionary.** All logging state (start time, peaks, warnings, impact list) lives in a single `session` dictionary that is passed to the functions that need it. Starting a new session just replaces the dictionary, which also clears the warnings.
- **One mapping function for both sensors.** `value_to_level(value, low, high)` splits any range into 8 equal steps, so g-force (1 g to 8 g, 1 g per level) and temperature (24 °C to 38 °C, 2 °C per level) share the same code. All thresholds are named constants at the top of the modules so they are easy to change.

### Input to output processing
Each pass of the main loop (about every 10 ms):

1. **Read inputs:** acceleration, temperature, both buttons and the slide switch.
2. **Process:** compute the g-force, smooth the temperature, and convert both to danger levels.
3. **Buttons:** a new press of A starts a session; a new press of B stops it and prints the summary.
4. **Session (only while logging):** update peaks, detect impacts, latch warnings, and print a CSV row every 0.5 s. If a new danger event happened, play a beep.
5. **Outputs:** draw the danger bar for the reading the switch selects, blink any latched warning pixels, and set the red LED to show whether logging is on.

## 3. Implementation

### G-force calculation
The accelerometer reports proper acceleration along x, y and z in m/s². The driver's body feels the size of that vector, so `compute_g_force()` returns

g = √(a<sub>x</sub>² + a<sub>y</sub>² + a<sub>z</sub>²) / 9.80665

At rest the board reads 1 g, which is gravity alone. Using the magnitude means the result does not depend on how the board is mounted.

### Danger scale
`value_to_level()` clamps the value to the range and computes `1 + int((value - low) / step)`, where `step = (high - low) / 7`. For g-force the step is exactly 1 g, so level *n* starts at *n* g (level 1 covers everything below 2 g). Level 6 and above is the danger zone, which is 6 g for g-force and 34 °C for temperature.

### Temperature smoothing
The thermistor reading is noisy, so the program applies an exponential moving average: `smoothed = previous + 0.1 × (new − previous)`. Each new sample moves the average 10% of the way toward it, which hides noise but still follows real changes within a few seconds.

### Impact detection
`track_impact()` is a small state machine. When the g-force rises to 3 g or more, it records the start time; while it stays above 3 g, it keeps the highest value; when it drops back below 3 g, it returns an event of (time, peak g, duration). Injury risk depends on both how hard and how long the load is, so both are stored. To protect the small RAM, at most 20 events are stored; any extra impacts are still printed and counted as "not stored".

### Warnings and peak hold
If an impact's peak reaches level 6, or the temperature first reaches level 6, the session sets a warning flag and the speaker beeps once. The flags stay set after logging stops, so pixels 8 and 9 keep blinking until a new session starts. A real impact lasts only milliseconds, which is too short to see on the ring, so `update_peak_hold()` keeps the highest g level on the bar for 1 second.

### Button handling
The buttons are read every 10 ms, so holding a button down would otherwise trigger it many times. `is_new_press()` compares the current state with the previous loop and acts only on the change from up to down (edge detection).

### Technical challenges
| Challenge | Solution |
|---|---|
| `MemoryError` when the program was one file | Split into five small modules; import order and `gc.collect()` keep free memory high |
| `RuntimeError: maximum recursion depth exceeded` when modules imported the CPX library | Only `code.py` imports it; other modules get values and objects as parameters |
| Impacts too short to see on the NeoPixels | 1-second peak hold on the g-force bar |
| Logging every 10 ms floods the serial terminal | CSV rows every 0.5 s, while impact detection still uses every 10 ms sample |
| Noisy temperature readings flicker between levels | Exponential moving average |
| One button press counted many times | Edge detection with the previous button state |

## 4. Testing and Verification

### Test plan
Each test was run on the physical CPX connected to a laptop with the serial terminal open. G-force was produced by tilting, shaking and tapping the board on a table; temperature was raised by holding the thermistor or using a warm source, and the thresholds were noted where a test could not safely reach them. Normal operation was tested first, then edge cases: boundary values, repeated or unexpected button presses, and running past the storage limits.

<!-- TO DO: run each test on the CPX and fill in the "Actual result" and "Pass?" columns with what you observed. -->

| # | Feature | Test steps | Expected result | Actual result | Pass? |
|---|---|---|---|---|---|
| 1 | Startup | Copy all five files to the board | Serial shows "Race safety monitor ready" and free RAM; one cyan pixel lit; no errors | | |
| 2 | G-force at rest | Leave the board flat, switch on g-force | About 1.0 g in the log; bar at level 1 | | | PASS
| 3 | Orientation | Rest the board on its edge, then upside down | Still about 1.0 g (magnitude does not depend on direction) | | | PASS
| 4 | Start logging | Press A | Red LED on; `# LOG START` and the CSV header print; a row prints every 0.5 s | | |
PASS
| 5 | A while logging | Press A again during a session | Nothing changes; session keeps running | | |
PASS
| 6 | Stop logging | Press B during a session | Red LED off; `# LOG STOP` and the session summary print | | |
PASS
| 7 | B while idle | Press B after a session has ended | The same summary prints again | | |
PASS
| 8 | B before any session | Reset the board, press B before pressing A | Nothing prints | | |
PASS
| 9 | Slide switch | Move the switch both ways while shaking the board | Bar changes between the blue/violet g palette and the yellow/red temperature palette | | |
PASS
| 10 | Light tap (below 3 g) | Tap the board gently | No `# IMPACT` line | | |
PASS
| 11 | Impact detection | Tap the board firmly on the table | `# IMPACT` line with peak ≥ 3 g and a duration in ms | | |
PASS
| 12 | Peak hold | Tap firmly, then hold the board still | Bar jumps up and stays for about 1 s before dropping | | |
PASS
| 13 | Danger-level impact | Hit the board hard enough to reach 6 g or more | Beep; pixel 9 blinks violet; summary shows `g_warning: True` | | |
PASS
| 14 | Temperature rising | Warm the thermistor | Temperature in the log rises smoothly over a few seconds; bar rises in the temperature view | | |
PASS
| 15 | Temperature warning | Bring the temperature to 34 °C or more (or lower the thresholds for the test) | One beep only; pixel 8 blinks red; summary shows `temp_warning: True` | | |
PASS
| 16 | Warning latch | Stop logging after a warning | Warning pixel keeps blinking; it clears after pressing A | | |
PASS
| 17 | Sensor limit | Hit the board as hard as is safe | Peak never above about 8 g; bar at level 8 | | |
PASS
| 18 | Event storage limit | Log more than 20 impacts in one session | Summary says "20 stored, N not stored"; program does not crash | | |
PASS
| 19 | Long session | Log for 5 minutes or more | No `MemoryError`; log rows keep printing | | |
PASS

The physics and logging modules were also checked on a PC before testing on the board, because they contain no hardware code. The level boundaries (1.99 g → level 1, 2.0 g → level 2, 6.0 g → level 6, ≥ 8 g → level 8; 33.9 °C → level 5, 34 °C → level 6), the 1-second peak hold, the 21st-event overflow and the single temperature beep all behaved as listed above in that check.

## 5. Conclusion and Reflection

### Results
The monitor meets its main goals: it shows g-force and temperature as an 8-level danger bar, detects impacts with their peak and duration, latches visible and audible warnings, and produces a CSV log and session summary over USB. The design runs on the CPX's built-in hardware alone, so it is cheap and needs no wiring.

### Limitations
- The accelerometer saturates at **±8 g**, so a real crash (often 20 g or more) is recorded as 8 g. A higher-range external accelerometer would be needed for real use.
- The loop samples about every 10 ms, so impacts shorter than that can be missed, and the 0.15 s beep pauses the loop while it plays.
- An impact that is still in progress when B is pressed is not recorded.
- The thermistor measures the board's temperature, which lags behind the air temperature and is warmed by the electronics and a hand.
- The log only goes to the serial terminal; nothing is saved on the board, so a laptop must be connected to keep a record.
- The summary's `samples` count is the number of loop passes, not the number of CSV rows.

### Future improvements
- Use an external high-g accelerometer and a cockpit-air temperature probe.
- Save sessions to the CPX flash storage, or send them wirelessly, so no laptop is needed.
- Record an impact that is still in progress when logging stops.
- Use a non-blocking beep so the sampling never pauses.
- Add a calibration step at startup to remove small accelerometer offsets.

### What I learned
Programming the CPX was very different from writing programs for a PC. The biggest lesson was how limited the hardware is: the program had to be redesigned into small modules because of the RAM, and keeping the hardware code in one file made the rest of the program much easier to test. I also learned to think about time in the main loop: sampling rate, how long an event lasts, and how long a person needs to see a light are all different, and the program has to handle each one separately (10 ms sampling, 0.5 s logging, 1 s peak hold).

### Contributions and acknowledgments
- **Adrien Dumont:**

**External resources and AI tools:**
- Adafruit Circuit Playground Express guides and the `adafruit_circuitplayground` library documentation
- CircuitPython documentation (circuitpython.org)
- Claude (Anthropic AI assistant) helped write the code, the how-to notebook, the diagrams, and the draft of this report, as noted in each source file's header.