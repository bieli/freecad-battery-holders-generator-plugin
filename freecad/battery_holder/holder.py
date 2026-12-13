"""The parametric battery holder document object."""

import os

import FreeCAD as App
import Part

from . import layout

ICON = os.path.join(os.path.dirname(__file__), "resources", "BatteryHolder.svg")

# property name, type, group, Params field, tooltip
PROPERTIES = (
    ("CellType", "App::PropertyEnumeration", "Cells", "cell_type",
     "Li-ion cell size"),
    ("Layout", "App::PropertyEnumeration", "Cells", "layout",
     "Straight grid, or rows staggered by half a cell"),
    ("Columns", "App::PropertyInteger", "Cells", "columns",
     "Number of cells along X"),
    ("Rows", "App::PropertyInteger", "Cells", "rows",
     "Number of cells along Y"),
    ("Clearance", "App::PropertyLength", "Cells", "clearance",
     "Gap between the cell and its hole, on each side"),
    ("WallThickness", "App::PropertyLength", "Holder", "wall",
     "Material between neighbouring cells and around the outside"),
    ("Height", "App::PropertyLength", "Holder", "height",
     "Height of the cell holes; the base is added below"),
    ("CornerRadius", "App::PropertyLength", "Holder", "corner_radius",
     "Radius of the vertical outer edges"),
    ("Base", "App::PropertyBool", "Base", "base",
     "Close the bottom so the cells cannot fall out"),
    ("BaseThickness", "App::PropertyLength", "Base", "base_thickness",
     "Thickness of the base, added below the cell holes"),
    ("BMSChannels", "App::PropertyBool", "BMS channels", "channels",
     "Add wire channels in the gaps between the cells"),
    ("ChannelDiameter", "App::PropertyLength", "BMS channels",
     "channel_diameter", "Diameter of the BMS wire channels"),
)

# These properties mean nothing while their switch is off.
SWITCHES = {"Base": "BaseThickness", "BMSChannels": "ChannelDiameter"}

ENUMS = {"CellType": list(layout.CELLS), "Layout": list(layout.LAYOUTS)}


def read_params(obj):
    values = {}
    for name, kind, _group, field, _tip in PROPERTIES:
        value = getattr(obj, name)
        values[field] = value.Value if kind == "App::PropertyLength" else value
    return layout.Params(**values)


def write_params(obj, params):
    for name, _kind, _group, field, _tip in PROPERTIES:
        value = getattr(params, field)
        # Leave unchanged properties alone so expressions on them survive.
        if getattr(read_params(obj), field) != value:
            setattr(obj, name, value)


def build_shape(p):
    """Return the holder as a single solid."""
    errors = layout.problems(p)
    if errors:
        raise ValueError(" ".join(errors))

    radius = layout.hole_diameter(p) / 2
    cells = [_circle(x, y, radius) for x, y in layout.cell_centers(p)]
    channels = [
        _circle(x, y, p.channel_diameter / 2) for x, y in layout.channel_centers(p)
    ]
    width, depth, _ = layout.size(p)
    outline = _rounded_rectangle(width, depth, p.corner_radius)

    # Extruding one face with all its holes is far quicker than cutting
    # cylinders out of a block one by one.
    base = layout.base_height(p)
    body = _extrude([outline] + channels + cells, base, p.height)
    if base:
        # The wire channels stay open through the base.
        body = body.fuse(_extrude([outline] + channels, 0, base)).removeSplitter()
    return body.Solids[0]


def _extrude(wires, z, height):
    """Extrude the first wire, with the others (reversed, see _circle) as holes."""
    face = Part.Face(wires)
    face.translate(App.Vector(0, 0, z))
    return face.extrude(App.Vector(0, 0, height))


def _circle(x, y, radius):
    # Wound against the outline, as a hole wire has to be. FreeCAD's face makers
    # can work this out themselves, but take minutes for a large grid.
    down = App.Vector(0, 0, -1)
    return Part.Wire(Part.makeCircle(radius, App.Vector(x, y, 0), down))


def _rounded_rectangle(width, depth, radius):
    v = App.Vector
    if radius < 1e-6:
        return Part.makePolygon(
            [v(0, 0), v(width, 0), v(width, depth), v(0, depth), v(0, 0)]
        )
    edges = []
    corners = (
        (width - radius, radius, -90),
        (width - radius, depth - radius, 0),
        (radius, depth - radius, 90),
        (radius, radius, 180),
    )
    arcs = [
        Part.makeCircle(radius, v(x, y), v(0, 0, 1), angle, angle + 90)
        for x, y, angle in corners
    ]
    for i, arc in enumerate(arcs):
        start = arcs[i - 1].lastVertex().Point
        end = arc.firstVertex().Point
        if start.distanceToPoint(end) > 1e-6:
            edges.append(Part.makeLine(start, end))
        edges.append(arc)
    return Part.Wire(edges)


class BatteryHolder:
    """Proxy of the Part::FeaturePython object."""

    def __init__(self, obj, params):
        obj.Proxy = self
        self._add_properties(obj, params)

    def _add_properties(self, obj, params):
        for name, kind, group, field, tip in PROPERTIES:
            if name in obj.PropertiesList:
                continue
            obj.addProperty(kind, name, group, tip)
            if name in ENUMS:
                setattr(obj, name, ENUMS[name])
            setattr(obj, name, getattr(params, field))
        for switch in SWITCHES:
            self.onChanged(obj, switch)

    def onDocumentRestored(self, obj):
        """Bring holders saved by version 0.1.0 up to date."""
        self._add_properties(obj, layout.Params())
        if "FloorThickness" in obj.PropertiesList:
            # The floor used to be part of the height, the base comes on top.
            floor = obj.FloorThickness.Value
            if floor > 0:
                obj.Base = True
                obj.BaseThickness = floor
                obj.Height = obj.Height.Value - floor
            obj.removeProperty("FloorThickness")

    def execute(self, obj):
        obj.Shape = build_shape(read_params(obj))

    def onChanged(self, obj, prop):
        dependent = SWITCHES.get(prop)
        if dependent in obj.PropertiesList:
            obj.setEditorMode(dependent, 0 if getattr(obj, prop) else 1)

    def dumps(self):
        return None

    def loads(self, state):
        return None


class ViewProviderBatteryHolder:
    def __init__(self, vobj):
        vobj.Proxy = self

    def attach(self, vobj):
        self.Object = vobj.Object

    def getIcon(self):
        return ICON

    def setEdit(self, vobj, mode=0):
        if mode != 0:
            return None
        from . import task_panel

        task_panel.show(vobj.Object)
        return True

    def unsetEdit(self, vobj, mode=0):
        if mode != 0:
            return None
        import FreeCADGui as Gui

        Gui.Control.closeDialog()
        return True

    def doubleClicked(self, vobj):
        vobj.Document.setEdit(vobj.Object.Name)
        return True

    def dumps(self):
        return None

    def loads(self, state):
        return None


def create(doc, params=None):
    """Add a battery holder to the document and return it (not recomputed)."""
    obj = doc.addObject("Part::FeaturePython", "BatteryHolder")
    obj.Label = "Battery Holder"
    BatteryHolder(obj, params or layout.Params())
    if App.GuiUp:
        ViewProviderBatteryHolder(obj.ViewObject)
    return obj
