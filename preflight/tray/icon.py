"""Tray icon: the Preflight logomark, drawn with Pillow so no binary assets ship in the wheel.

Geometry and colours match the logomark (see ``docs/public/assets/preflight-logomark.svg``):
a three-item checklist whose lines shorten as they go down, in Preflight Amber on Obsidian Space.
"""

from __future__ import annotations

from typing import Any

AMBER = (255, 176, 32, 255)  # #FFB020
OBSIDIAN = (7, 10, 15, 255)  # #070A0F
OFFLINE = (113, 113, 122, 255)
BADGE = (255, 140, 40, 255)
WHITE = (255, 255, 255, 255)

# Logomark rectangles on its native 32x32 grid: (x0, y0, x1, y1).
_MARK_RECTS = (
    (7, 7, 11, 11),  # first check box
    (14, 8, 25, 10),  # first line
    (7, 14, 11, 18),  # second check box
    (14, 15, 22, 17),  # second line
    (7, 21, 11, 25),  # third check box
    (14, 22, 19, 24),  # third line
)


def render_icon(*, online: bool = True, update: bool = False, size: int = 64) -> Any:
    """Logomark on a dark rounded tile; grey when offline, orange dot when an update exists."""
    from PIL import Image, ImageDraw

    ss = 4  # supersample for smooth edges
    s = size * ss
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=s // 5, fill=OBSIDIAN)

    # Crop the 32-unit grid to 4..28 so the mark fills the tile at 16px.
    lo, span = 4.0, 24.0
    k = s / span
    color = AMBER if online else OFFLINE
    for x0, y0, x1, y1 in _MARK_RECTS:
        d.rectangle(
            ((x0 - lo) * k, (y0 - lo) * k, (x1 - lo) * k - 1, (y1 - lo) * k - 1), fill=color
        )

    if update:
        r, pad = s * 0.19, s * 0.01
        d.ellipse((s - 2 * r - pad, pad, s - pad, 2 * r + pad), fill=BADGE, outline=WHITE, width=ss)
    return img.resize((size, size), Image.Resampling.LANCZOS)
