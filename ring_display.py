##############################################
# Programmer: Adrien Dumont
# Class: ENSC 201-01, Fall 2026
# Final Project
# 12/1/26
#
# Description: NeoPixel ring output for the race driver safety monitor.
# Pixels 0-7 show a 1-8 danger bar (blue/violet for g-force, yellow-to-red
# for temperature), pixel 8 blinks for a temperature warning, pixel 9
# blinks for a g-force warning. The NeoPixel object is passed in as a
# parameter so this module does not import the CPX library itself.
#
# Notes: Written with help from Claude (Anthropic AI assistant).
##############################################
PIXEL_BRIGHTNESS = 0.1
BAR_PIXELS = 8  # pixels 0-7 show the danger bar
TEMP_WARN_PIXEL = 8
G_WARN_PIXEL = 9
BLINK_PERIOD_S = 0.5
OFF = (0, 0, 0)
# level 1 -> level 8 colors, one palette per sensor
G_COLORS = (
    (0, 255, 160), (0, 255, 255), (0, 170, 255), (0, 90, 255),
    (0, 20, 255), (70, 0, 255), (130, 0, 255), (200, 0, 255),
)
TEMP_COLORS = (
    (255, 255, 0), (255, 210, 0), (255, 170, 0), (255, 130, 0),
    (255, 90, 0), (255, 55, 0), (255, 25, 0), (255, 0, 0),
)


def setup_pixels(pixels):
    """Sets brightness and turns off auto-write so each frame shows once.

    Args:
        pixels (NeoPixel): the CPX NeoPixel ring
    """
    pixels.auto_write = False
    pixels.brightness = PIXEL_BRIGHTNESS


def draw_bar(pixels, level, colors):
    """Lights pixels 0 to level-1 using the given palette.

    Args:
        pixels (NeoPixel): the CPX NeoPixel ring
        level (int): danger level from 1 to 8
        colors (tuple): one RGB color per level
    """
    for i in range(BAR_PIXELS):
        if i < level:
            pixels[i] = colors[i]
        else:
            pixels[i] = OFF


def draw_warning(pixels, pixel, latched, color, blink_on):
    """Blinks a warning pixel if its warning is latched.

    Args:
        pixels (NeoPixel): the CPX NeoPixel ring
        pixel (int): NeoPixel index
        latched (bool): whether the warning has been triggered
        color (tuple): RGB color to blink
        blink_on (bool): current blink phase
    """
    if latched and blink_on:
        pixels[pixel] = color
    else:
        pixels[pixel] = OFF


def update_display(pixels, session, bar_level, show_temp, now):
    """Redraws the danger bar and the warning pixels.

    Args:
        pixels (NeoPixel): the CPX NeoPixel ring
        session (dict): current session (for warnings and logging flag)
        bar_level (int): danger level to show on the bar
        show_temp (bool): True for the temperature palette, False for g
        now (float): current time.monotonic() value
    """
    if show_temp:
        draw_bar(pixels, bar_level, TEMP_COLORS)
    else:
        draw_bar(pixels, bar_level, G_COLORS)
    blink_on = int(now / BLINK_PERIOD_S) % 2 == 0
    draw_warning(pixels, TEMP_WARN_PIXEL, session["temp_warning"],
                 TEMP_COLORS[-1], blink_on)
    draw_warning(pixels, G_WARN_PIXEL, session["g_warning"], G_COLORS[-1],
                 blink_on)
    pixels.show()
