"""
theme.py - one place for every colour, font and display setting used by GUI.py.

Everything here is presentation only. Nothing in this file touches the
scheduling logic, the algorithms or the data.
"""

# =====================================================================
# 1. THE PALETTE (the six colours from the reference image)
# =====================================================================
PINK = "#FADCFE"
AQUA = "#C7F3F6"
CREAM = "#FEFDF9"
SKY = "#A4C6E9"
PERIWINKLE = "#838BCC"
LAVENDER = "#B8AEE3"


def mix(color_a, color_b, amount):
    """Blend two hex colours. amount=0 -> color_a, amount=1 -> color_b."""
    a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * amount):02X}" for x, y in zip(a, b))


# Deep shades made from the palette, used wherever text / lines need contrast
INK = mix(PERIWINKLE, "#000000", 0.72)         # main text, very dark periwinkle
INK_SOFT = mix(PERIWINKLE, "#000000", 0.45)    # secondary text
PERIWINKLE_DARK = mix(PERIWINKLE, "#000000", 0.22)
PERIWINKLE_DEEP = mix(PERIWINKLE, "#000000", 0.50)

# =====================================================================
# 2. ROLES (what each colour is used for)
# =====================================================================
BG = mix(CREAM, LAVENDER, 0.12)       # window background
SURFACE = CREAM                       # cards, tables, entries
SURFACE_ALT = mix(CREAM, SKY, 0.16)   # alternate table rows
SIDEBAR = PERIWINKLE_DEEP             # header band
BORDER = mix(CREAM, LAVENDER, 0.55)   # hairlines
DIVIDER = mix(CREAM, LAVENDER, 0.35)

TEXT = INK
TEXT_SECONDARY = INK_SOFT
TEXT_ON_DARK = CREAM
TEXT_ON_DARK_SOFT = mix(CREAM, LAVENDER, 0.45)

BUTTON = PERIWINKLE_DARK
BUTTON_HOVER = PERIWINKLE
BUTTON_PRESSED = PERIWINKLE_DEEP
BUTTON_TEXT = CREAM
BUTTON_SECONDARY = mix(CREAM, LAVENDER, 0.45)
BUTTON_SECONDARY_HOVER = LAVENDER

SELECTION = SKY
HEADER_BG = mix(CREAM, LAVENDER, 0.38)
EMPTY_SLOT = mix(CREAM, SKY, 0.10)
EMPTY_SLOT_TEXT = mix(CREAM, INK_SOFT, 0.45)

OK = mix(AQUA, "#000000", 0.18)        # "valid" status
OK_TEXT = mix(AQUA, "#000000", 0.72)
WARN = PINK                            # "has conflicts" status
WARN_TEXT = mix(PINK, "#000000", 0.72)

# Chart series colours
GA_COLOR = PERIWINKLE_DARK
MA_COLOR = mix(LAVENDER, "#000000", 0.18)
HARD_COLOR = PERIWINKLE_DEEP
SOFT_COLOR = SKY
AVG_COLOR = mix(SKY, "#000000", 0.12)
DIVERSITY_COLOR = mix(PINK, PERIWINKLE, 0.55)

# =====================================================================
# 3. FONTS
# =====================================================================
FONT_CANDIDATES = ["Segoe UI", "Inter", "SF Pro Text", "Helvetica Neue", "Arial", "DejaVu Sans"]
_font_family = None


def pick_font_family(root):
    """Pick the first installed font from the list (called once, after Tk starts)."""
    global _font_family
    if _font_family is None:
        import tkinter.font as tkfont
        installed = set(tkfont.families(root))
        _font_family = next((f for f in FONT_CANDIDATES if f in installed), "TkDefaultFont")
    return _font_family


def font(size=10, weight="normal"):
    return (_font_family or "TkDefaultFont", size, weight)


# =====================================================================
# 4. TIMETABLE DISPLAY SETTINGS
# =====================================================================
START_HOUR = 8            # the first slot starts at 8:00 AM (change here)
START_MINUTE = 0
SLOT_MINUTES = 60         # one-hour slots by default


def _fmt(total_minutes):
    h24 = (total_minutes // 60) % 24
    minute = total_minutes % 60
    suffix = "AM" if h24 < 12 else "PM"
    h12 = h24 % 12 or 12
    return f"{h12}:{minute:02d} {suffix}"


def time_labels(periods_per_day, start_hour=None, start_minute=None, slot_minutes=None):
    """
    Returns [(start_text, end_text), ...], one per period.
    Internal period index p always maps to labels[p]; nothing else changes.
    """
    sh = START_HOUR if start_hour is None else start_hour
    sm = START_MINUTE if start_minute is None else start_minute
    step = SLOT_MINUTES if slot_minutes is None else slot_minutes
    base = sh * 60 + sm
    return [(_fmt(base + p * step), _fmt(base + (p + 1) * step)) for p in range(periods_per_day)]


def time_range_text(periods_per_day, p):
    start, end = time_labels(periods_per_day)[p]
    return f"{start} - {end}"


# =====================================================================
# 5. COURSE COLOURS (15 tints made from the palette, so every course in a
#    view can have its own colour, not just six)
# =====================================================================
def _build_course_colors():
    bases = [SKY, LAVENDER, PINK, AQUA, mix(PERIWINKLE, SKY, 0.45)]
    colors = []
    for variant in range(3):
        for i, base in enumerate(bases):
            if variant == 0:
                fill = base                                           # the palette colour
            elif variant == 1:
                fill = mix(base, CREAM, 0.5)                          # lighter tint
            else:
                fill = mix(base, bases[(i + 2) % 5], 0.5)             # blend of two palette colours
            stripe = mix(base, PERIWINKLE_DEEP, 0.5)
            colors.append((fill, stripe))
    return colors


COURSE_COLORS = _build_course_colors()


def course_color(index):
    """(fill, stripe) for the course with this index."""
    return COURSE_COLORS[index % len(COURSE_COLORS)]
