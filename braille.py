"""Braille Unicode sparkline chart generator.

Braille cells are 2-wide × 4-tall dot grids encoded in Unicode U+2800–U+28FF.
Dot layout (per Unicode Braille spec):
  col 0   col 1
  dot1    dot4   ← row 0 (top)
  dot2    dot5   ← row 1
  dot3    dot6   ← row 2
  dot7    dot8   ← row 3 (bottom)

Bit offsets:
  dot1=0x01  dot2=0x02  dot3=0x04  dot4=0x08
  dot5=0x10  dot6=0x20  dot7=0x40  dot8=0x80
"""

from rich.text import Text

# Left-column dot bits (top-to-bottom row 0..3)
_LEFT_BITS = [0x01, 0x02, 0x04, 0x40]
# Right-column dot bits (top-to-bottom row 0..3)
_RIGHT_BITS = [0x08, 0x10, 0x20, 0x80]

CHART_WIDTH = 40   # character columns
CHART_ROWS = 4     # braille rows (each row = 2 dot-rows stacked; total 8 dot levels)
DOT_LEVELS = CHART_ROWS * 2  # 8 height levels (0 = lowest)


def _score_to_level(score: float) -> int:
    """Map a 0-100 score to a dot level 0-7 (bottom=0)."""
    return round(score / 100 * (DOT_LEVELS - 1))


def _make_braille_char(left_level: int, right_level: int) -> str:
    """
    Produce one Braille character that fills dots from bottom up to the given levels.
    left_level / right_level: 0 (no dots) to 8 (all dots).
    """
    bits = 0
    for dot_row in range(CHART_ROWS):
        # dot_row 0 = top of cell; dot_row 3 = bottom
        # We want to fill from bottom up, so the *bottom* dot rows fill first.
        # Bottom dot corresponds to dot_row 3 (index 3), top = 0.
        bottom_to_top = CHART_ROWS - 1 - dot_row  # 3,2,1,0
        # Left column
        if left_level > bottom_to_top:
            bits |= _LEFT_BITS[dot_row]
        # Right column
        if right_level > bottom_to_top:
            bits |= _RIGHT_BITS[dot_row]
    return chr(0x2800 + bits)


def render_chart(scores: list[float]) -> Text:
    """
    Render a Braille sparkline for *scores* (last 20 used).

    Returns a Rich Text object ready to print.
    """
    recent = scores[-CHART_WIDTH * 2:]  # up to 80 values (2 per char column)
    # Pad to even count
    if len(recent) % 2 != 0:
        recent = [recent[0]] + recent

    # Build pairs (left, right) for each character column
    pairs: list[tuple[float, float]] = []
    for i in range(0, len(recent), 2):
        pairs.append((recent[i], recent[i + 1] if i + 1 < len(recent) else recent[i]))

    # Pad with zeros on the left to fill CHART_WIDTH columns
    while len(pairs) < CHART_WIDTH:
        pairs.insert(0, (0.0, 0.0))
    pairs = pairs[-CHART_WIDTH:]

    # Determine color from latest score
    latest = scores[-1] if scores else 0
    if latest >= 70:
        color = "green"
    elif latest >= 40:
        color = "yellow"
    else:
        color = "red"

    line = ""
    for left_score, right_score in pairs:
        left_level = _score_to_level(left_score)
        right_level = _score_to_level(right_score)
        line += _make_braille_char(left_level, right_level)

    text = Text(line, style=color)
    return text


def chart_stats(scores: list[float]) -> tuple[float, float, float]:
    """Return (min, avg, max) for the score list."""
    if not scores:
        return 0.0, 0.0, 0.0
    mn = min(scores)
    mx = max(scores)
    avg = sum(scores) / len(scores)
    return mn, round(avg, 1), mx
