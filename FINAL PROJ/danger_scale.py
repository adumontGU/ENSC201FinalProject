##############################################
# Programmer: Adrien Dumont
# Class: ENSC 201-01, Fall 2026
# Final Project
# 12/1/26
#
# Description: Physics and danger-scale helpers for the race driver safety
# monitor. Converts accelerometer readings to g-force, smooths sensor
# noise, maps readings onto the 1-8 danger scale, and holds short g-force
# peaks on screen. No hardware access, so it can be tested on a PC.
#
# Physics model: the accelerometer measures proper acceleration (specific
# force) along x, y, z in m/s^2. The driver's body feels the resultant of
# that vector, so g-force = sqrt(ax^2 + ay^2 + az^2) / g0, where
# g0 = 9.80665 m/s^2. Sitting still reads 1 g (gravity alone).
#
# Notes: Written with help from Claude (Anthropic AI assistant).
##############################################
import math

STANDARD_GRAVITY = 9.80665  # m/s^2 in 1 g

# danger scale: level 1 at the low value, level 8 at the high value
NUM_LEVELS = 8
G_LEVEL1 = 1.0  # g, sitting still
G_LEVEL8 = 8.0  # g, the CPX accelerometer range is +/- 8 g
TEMP_LEVEL1_C = 24.0  # deg C, 2 deg C per level
TEMP_LEVEL8_C = 38.0
WARNING_LEVEL = 6  # a level at or above this is "danger"

PEAK_HOLD_S = 1.0  # impacts last milliseconds, so hold the peak on screen


def compute_g_force(ax, ay, az):
    """Computes the resultant g-force of an acceleration vector.

    Args:
        ax (float): x acceleration in m/s^2
        ay (float): y acceleration in m/s^2
        az (float): z acceleration in m/s^2

    Returns:
        float: magnitude of the acceleration in g
    """
    return math.sqrt(ax * ax + ay * ay + az * az) / STANDARD_GRAVITY


def smooth(previous, new_value, weight):
    """Applies one step of an exponential moving average.

    Args:
        previous (float): previous smoothed value
        new_value (float): newest raw sample
        weight (float): 0-1, how much the new sample counts

    Returns:
        float: updated smoothed value
    """
    return previous + weight * (new_value - previous)


def value_to_level(value, low, high):
    """Maps a sensor value onto the 1-8 danger scale.

    Args:
        value (float): sensor reading
        low (float): reading that maps to level 1
        high (float): reading that maps to level 8

    Returns:
        int: danger level from 1 to NUM_LEVELS
    """
    if value <= low:
        return 1
    if value >= high:
        return NUM_LEVELS
    step = (high - low) / (NUM_LEVELS - 1)
    return 1 + int((value - low) / step)


def g_level(g_force):
    """Returns the 1-8 danger level of a g-force in g."""
    return value_to_level(g_force, G_LEVEL1, G_LEVEL8)


def make_reading(g_force, temp_c):
    """Bundles one set of sensor values with their danger levels.

    Args:
        g_force (float): resultant g-force in g
        temp_c (float): smoothed temperature in deg C

    Returns:
        dict: keys "g", "g_level", "temp", "temp_level"
    """
    return {
        "g": g_force,
        "g_level": g_level(g_force),
        "temp": temp_c,
        "temp_level": value_to_level(temp_c, TEMP_LEVEL1_C, TEMP_LEVEL8_C),
    }


def update_peak_hold(hold, level, now):
    """Holds the highest recent level on screen for PEAK_HOLD_S seconds.

    Args:
        hold (dict): keys "level" and "time" of the held peak
        level (int): current danger level
        now (float): current time.monotonic() value

    Returns:
        int: level to display
    """
    if level >= hold["level"] or now - hold["time"] > PEAK_HOLD_S:
        hold["level"] = level
        hold["time"] = now
    return hold["level"]
