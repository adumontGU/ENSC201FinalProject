##############################################
# Programmer: Adrien Dumont
# Class: ENSC 201-01, Fall 2026
# Final Project
# 12/1/26
#
# Description: Race driver safety monitor for the Circuit Playground
# Express (CPX). Measures g-force with the built-in accelerometer and
# cockpit temperature with the built-in thermistor, and shows each one as
# a danger level from 1 to 8 on the NeoPixel ring (the slide switch picks
# which one is shown). Button A starts a logging session and button B
# stops it. While logging, samples and impact events are printed to the
# USB serial terminal, warning lights latch on, and the speaker beeps when
# a reading reaches the danger zone. Pressing B while idle reprints the
# last session summary.
#
# Notes: The program is split into small modules (danger_scale,
# session_log, session_update, ring_display) because the CPX does not
# have enough RAM to compile it as one file. The modules without hardware access are imported first, while
# the most memory is free. Written with help from Claude (Anthropic AI
# assistant).
##############################################
import gc
import time

import danger_scale
import session_log
import session_update
import ring_display
gc.collect()
from adafruit_circuitplayground import cp

LOOP_DELAY_S = 0.01
TEMP_SMOOTHING = 0.1  # exponential moving average weight for new samples
BEEP_FREQUENCY_HZ = 1760
BEEP_DURATION_S = 0.15


def read_g_force():
    """Reads the accelerometer and returns the resultant g-force.

    Returns:
        float: current g-force in g
    """
    ax, ay, az = cp.acceleration
    return danger_scale.compute_g_force(ax, ay, az)


def is_new_press(current, previous):
    """Returns True only on the loop where a button goes from up to down."""
    return current and not previous


def handle_buttons(session, button_a, button_b, prev_a, prev_b, now):
    """Starts or stops logging based on new button presses.

    Args:
        session (dict): current session
        button_a (bool): button A is down now
        button_b (bool): button B is down now
        prev_a (bool): button A was down last loop
        prev_b (bool): button B was down last loop
        now (float): current time.monotonic() value

    Returns:
        dict: the current session (a new one if logging just started)
    """
    if is_new_press(button_a, prev_a) and not session["logging"]:
        session = session_log.start_logging(now)
    if is_new_press(button_b, prev_b):
        if session["logging"]:
            session_log.stop_logging(session, now)
        elif session["samples"] > 0:
            session_log.print_summary(session)
    return session


def main():
    """Runs the sensor, button, logging, and display loop forever."""
    ring_display.setup_pixels(cp.pixels)
    session = session_log.new_session()
    hold = {"level": 1, "time": 0.0}
    temp_c = cp.temperature
    prev_a = False
    prev_b = False
    print("Race safety monitor ready. Free RAM: {} bytes".format(
        gc.mem_free()))
    print("A = start log, B = stop log / reprint summary, "
          "switch = g-force or temperature display")

    while True:
        now = time.monotonic()
        temp_c = danger_scale.smooth(temp_c, cp.temperature, TEMP_SMOOTHING)
        reading = danger_scale.make_reading(read_g_force(), temp_c)

        button_a = cp.button_a
        button_b = cp.button_b
        session = handle_buttons(session, button_a, button_b,
                                 prev_a, prev_b, now)
        prev_a = button_a
        prev_b = button_b

        if session["logging"] and session_update.update_session(
                session, reading, now):
            cp.play_tone(BEEP_FREQUENCY_HZ, BEEP_DURATION_S)

        g_level = danger_scale.update_peak_hold(hold, reading["g_level"], now)
        show_temp = cp.switch
        if show_temp:
            ring_display.update_display(cp.pixels, session,
                                        reading["temp_level"], True, now)
        else:
            ring_display.update_display(cp.pixels, session, g_level,
                                        False, now)
        cp.red_led = session["logging"]
        time.sleep(LOOP_DELAY_S)


main()
