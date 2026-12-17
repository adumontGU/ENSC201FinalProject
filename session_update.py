##############################################
# Programmer: Adrien Dumont
# Class: ENSC 201-01, Fall 2026
# Final Project
# 12/1/26
#
# Description: Per-sample session updates for the race driver safety
# monitor. Detects impacts (a continuous run of samples at or above
# IMPACT_THRESHOLD_G, stored with peak g and duration because injury risk
# depends on both), latches warnings, and prints CSV rows to the USB
# serial terminal. No hardware access.
#
# Notes: Written with help from Claude (Anthropic AI assistant).
##############################################
from danger_scale import WARNING_LEVEL, g_level
from session_log import IMPACT_THRESHOLD_G, MAX_EVENTS, LOG_INTERVAL_S


def track_impact(session, g_force, now):
    """Follows the current impact and reports it once it ends.

    Args:
        session (dict): the active session
        g_force (float): current g-force in g
        now (float): current time.monotonic() value

    Returns:
        tuple or None: (time_s, peak_g, duration_s) when an impact just
            ended, otherwise None
    """
    if g_force >= IMPACT_THRESHOLD_G:
        if session["impact_start"] is None:
            session["impact_start"] = now
            session["impact_peak"] = g_force
        elif g_force > session["impact_peak"]:
            session["impact_peak"] = g_force
        return None
    if session["impact_start"] is None:
        return None
    event = (session["impact_start"] - session["start"],
             session["impact_peak"],
             now - session["impact_start"])
    session["impact_start"] = None
    return event


def record_event(session, event):
    """Stores an impact event (if there is room) and prints it.

    Args:
        session (dict): the active session
        event (tuple): (time_s, peak_g, duration_s)
    """
    if len(session["events"]) < MAX_EVENTS:
        session["events"].append(event)
    else:
        session["dropped"] += 1
    print("# IMPACT t={:.2f}s peak={:.2f}g duration={:.0f}ms".format(
        event[0], event[1], event[2] * 1000))


def log_sample(session, reading, now):
    """Prints one CSV row of sensor data to the serial terminal.

    Args:
        session (dict): the active session
        reading (dict): from danger_scale.make_reading()
        now (float): current time.monotonic() value
    """
    print("{:.2f},{:.2f},{},{:.1f},{}".format(
        now - session["start"], reading["g"], reading["g_level"],
        reading["temp"], reading["temp_level"]))


def update_session(session, reading, now):
    """Updates statistics, impacts, warnings, and the log for one sample.

    Args:
        session (dict): the active session
        reading (dict): from danger_scale.make_reading()
        now (float): current time.monotonic() value

    Returns:
        bool: True if a new danger event happened and the speaker
            should beep
    """
    session["samples"] += 1
    session["peak_g"] = max(session["peak_g"], reading["g"])
    session["max_temp"] = max(session["max_temp"], reading["temp"])
    beep = False

    event = track_impact(session, reading["g"], now)
    if event is not None:
        record_event(session, event)
        if g_level(event[1]) >= WARNING_LEVEL:
            session["g_warning"] = True
            beep = True

    if reading["temp_level"] >= WARNING_LEVEL and not session["temp_warning"]:
        session["temp_warning"] = True
        beep = True

    if now - session["last_log"] >= LOG_INTERVAL_S:
        log_sample(session, reading, now)
        session["last_log"] = now
    return beep
