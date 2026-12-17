##############################################
# Programmer: Adrien Dumont
# Class: ENSC 201-01, Fall 2026
# Final Project
# 12/1/26
#
# Description: Logging-session lifecycle for the race driver safety
# monitor. Creates sessions, starts and stops logging, and prints the
# session summary and impact table to the USB serial terminal. Per-sample
# updates live in session_update.py (split to fit the CPX RAM). No
# hardware access.
#
# Notes: Written with help from Claude (Anthropic AI assistant).
##############################################

IMPACT_THRESHOLD_G = 3.0
MAX_EVENTS = 20  # the CPX has very little RAM, so cap the stored events
LOG_INTERVAL_S = 0.5


def new_session():
    """Creates an empty logging session.

    Returns:
        dict: session state (logging flag, times, peaks, warnings, events)
    """
    return {
        "logging": False,
        "start": 0.0,
        "end": 0.0,
        "last_log": 0.0,
        "samples": 0,
        "peak_g": 0.0,
        "max_temp": -100.0,
        "g_warning": False,
        "temp_warning": False,
        "events": [],  # (time_s, peak_g, duration_s) tuples
        "dropped": 0,  # events not stored because the list was full
        "impact_start": None,
        "impact_peak": 0.0,
    }


def start_logging(now):
    """Starts a fresh logging session and prints the CSV header.

    Args:
        now (float): current time.monotonic() value

    Returns:
        dict: the new session
    """
    session = new_session()
    session["logging"] = True
    session["start"] = now
    session["last_log"] = now - LOG_INTERVAL_S  # log the first sample now
    print("# LOG START")
    print("time_s,g_force,g_level,temp_c,temp_level")
    return session


def stop_logging(session, now):
    """Ends the logging session and prints its summary.

    Args:
        session (dict): the active session
        now (float): current time.monotonic() value
    """
    session["logging"] = False
    session["end"] = now
    print("# LOG STOP")
    print_summary(session)


def print_summary(session):
    """Prints a session summary and the impact event table.

    Args:
        session (dict): a finished session
    """
    print("# ===== SESSION SUMMARY =====")
    print("# duration_s: {:.1f}".format(session["end"] - session["start"]))
    print("# samples: {}".format(session["samples"]))
    print("# peak_g: {:.2f}".format(session["peak_g"]))
    print("# max_temp_c: {:.1f}".format(session["max_temp"]))
    print("# g_warning: {}".format(session["g_warning"]))
    print("# temp_warning: {}".format(session["temp_warning"]))
    print("# impacts (>= {} g): {} stored, {} not stored".format(
        IMPACT_THRESHOLD_G, len(session["events"]), session["dropped"]))
    print("# time_s,peak_g,duration_ms")
    for time_s, peak_g, duration_s in session["events"]:
        print("# {:.2f},{:.2f},{:.0f}".format(
            time_s, peak_g, duration_s * 1000))


