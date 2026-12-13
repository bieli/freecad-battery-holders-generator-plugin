"""Battery holder layout maths.

Plain Python only (no FreeCAD imports), all lengths in millimetres.
"""

import math
from dataclasses import dataclass

# Nominal cell sizes. Real cells, sleeve included, are often a few tenths of a
# millimetre wider, which is what the clearance is for.
CELLS = {
    "18650": {"diameter": 18.0, "length": 65.0},
    "21700": {"diameter": 21.0, "length": 70.0},
}

STRAIGHT = "Straight"
STAGGERED = "Staggered"
LAYOUTS = (STRAIGHT, STAGGERED)

MAX_COUNT = 20
MIN_WALL = 0.4  # one line of a common 0.4 mm nozzle


@dataclass(frozen=True)
class Params:
    cell_type: str = "18650"
    layout: str = STRAIGHT
    columns: int = 3
    rows: int = 3
    wall: float = 2.0
    clearance: float = 0.2  # gap on each side of the cell
    channels: bool = True
    channel_diameter: float = 4.0
    height: float = CELLS["18650"]["length"]
    base: bool = False  # closed bottom, added below the cell holes
    base_thickness: float = 2.0
    corner_radius: float = 7.0


def default_height(cell_type):
    return CELLS[cell_type]["length"]


def hole_diameter(p):
    return CELLS[p.cell_type]["diameter"] + 2 * p.clearance


def pitch(p):
    """Distance between the axes of two neighbouring cells."""
    return hole_diameter(p) + p.wall


def row_pitch(p):
    return pitch(p) * (math.sqrt(3) / 2 if p.layout == STAGGERED else 1.0)


def size(p):
    """Outer (x, y, z) size of the holder."""
    shift = 0.5 if p.layout == STAGGERED and p.rows > 1 else 0.0
    return (
        (p.columns + shift) * pitch(p) + p.wall,
        (p.rows - 1) * row_pitch(p) + pitch(p) + p.wall,
        p.height + base_height(p),
    )


def base_height(p):
    return p.base_thickness if p.base else 0.0


def cell_centers(p):
    """Cell axes; the holder's corner is at the origin."""
    start = p.wall + hole_diameter(p) / 2
    centers = []
    for row in range(p.rows):
        shift = pitch(p) / 2 if p.layout == STAGGERED and row % 2 else 0.0
        for column in range(p.columns):
            centers.append(
                (start + shift + column * pitch(p), start + row * row_pitch(p))
            )
    return centers


def channel_centers(p):
    """Axes of the BMS wire channels, in the gaps between neighbouring cells."""
    if not p.channels:
        return []
    start = p.wall + hole_diameter(p) / 2
    step = pitch(p)
    centers = []
    for row in range(p.rows - 1):
        y = start + row * row_pitch(p)
        for column in range(p.columns - 1):
            x = start + column * step
            if p.layout == STRAIGHT:
                centers.append((x + step / 2, y + step / 2))
                continue
            # Two triangular gaps per cell pair: one pointing at the next row,
            # one pointing back. Which comes first depends on the row's shift.
            third = row_pitch(p) / 3
            near, far = y + third, y + 2 * third
            if row % 2:
                centers += [(x + step / 2, far), (x + step, near)]
            else:
                centers += [(x + step / 2, near), (x + step, far)]
    return centers


def max_channel_diameter(p):
    """Widest channel that keeps MIN_WALL of material to the cells around it."""
    to_cell = pitch(p) / (math.sqrt(3) if p.layout == STAGGERED else math.sqrt(2))
    return 2 * (to_cell - hole_diameter(p) / 2 - MIN_WALL)


def max_corner_radius(p):
    """Largest radius that still leaves a full wall around the corner cell."""
    return p.wall + hole_diameter(p) / 2


def problems(p):
    """Reasons the holder cannot be built, as messages for the user."""
    found = []
    if p.cell_type not in CELLS:
        return [f"Unknown cell type: {p.cell_type}."]
    if p.layout not in LAYOUTS:
        return [f"Unknown layout: {p.layout}."]
    if not (1 <= p.columns <= MAX_COUNT and 1 <= p.rows <= MAX_COUNT):
        found.append(f"Columns and rows must be between 1 and {MAX_COUNT}.")
    if p.wall < MIN_WALL:
        found.append(f"Wall thickness must be at least {MIN_WALL:.2f} mm.")
    if p.clearance < 0:
        found.append("Cell clearance cannot be negative.")
    if p.height <= 0:
        found.append("Height must be greater than zero.")
    if p.base and p.base_thickness < MIN_WALL:
        found.append(f"Base thickness must be at least {MIN_WALL:.2f} mm.")
    if p.corner_radius < 0:
        found.append("Corner radius cannot be negative.")
    elif not found and p.corner_radius > max_corner_radius(p):
        found.append(
            f"Corner radius must be at most {_floor2(max_corner_radius(p)):.2f} mm."
        )
    if p.channels:
        if p.channel_diameter <= 0:
            found.append("BMS channel diameter must be greater than zero.")
        elif channel_centers(p) and p.channel_diameter > max_channel_diameter(p):
            limit = _floor2(max_channel_diameter(p))
            if limit > 0:
                found.append(
                    f"BMS channel diameter must be at most {limit:.2f} mm for "
                    "this layout, or it would cut into the cell holes."
                )
            else:
                found.append(
                    "There is no room for BMS channels between the cells; "
                    "use thicker walls or turn the channels off."
                )
    return found


def _floor2(value):
    return math.floor(value * 100 + 1e-6) / 100
