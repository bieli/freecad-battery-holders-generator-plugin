"""The input form shown in FreeCAD's task panel."""

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui, QtWidgets

from . import holder, layout

LAYOUT_LABELS = {
    layout.STRAIGHT: "Straight",
    layout.STAGGERED: "Staggered (honeycomb)",
}


def show(obj=None):
    """Open the form: for a new holder, or to edit `obj`."""
    panel = BatteryHolderPanel(obj)
    dialog = Gui.Control.showDialog(panel)
    # Without this, closing the document would leave the form active but hidden.
    dialog.setDocumentName(panel.doc.Name)
    dialog.setAutoCloseOnDeletedDocument(True)


class BatteryHolderPanel:
    """Creates a new holder, or edits `obj` when one is given."""

    def __init__(self, obj=None):
        self.obj = obj
        # FreeCAD hides the task panel while no document is open, so there has
        # to be one before the form is shown.
        self._opened_doc = obj is None and App.ActiveDocument is None
        if self._opened_doc:
            App.newDocument("BatteryHolder")
        self.doc = obj.Document if obj else App.ActiveDocument
        params = holder.read_params(obj) if obj else layout.Params()

        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle("Battery Holder Generator")
        self.form.setWindowIcon(QtGui.QIcon(holder.ICON))
        rows = QtWidgets.QFormLayout(self.form)
        rows.setFieldGrowthPolicy(QtWidgets.QFormLayout.ExpandingFieldsGrow)

        self.cell_type = QtWidgets.QComboBox()
        for name in layout.CELLS:
            self.cell_type.addItem(name, name)
        self.layout = QtWidgets.QComboBox()
        for name in layout.LAYOUTS:
            self.layout.addItem(LAYOUT_LABELS[name], name)

        self.columns, columns_box = _count_input(params.columns)
        self.rows, rows_box = _count_input(params.rows)
        self.wall = _length_input(params.wall)
        self.clearance = _length_input(params.clearance)
        self.channels = QtWidgets.QCheckBox()
        self.channels.setChecked(params.channels)
        self.channel_diameter = _length_input(params.channel_diameter)
        self.height = _length_input(params.height)
        self.base = QtWidgets.QCheckBox()
        self.base.setChecked(params.base)
        self.base_thickness = _length_input(params.base_thickness)
        self.corner_radius = _length_input(params.corner_radius)

        self.cell_type.setCurrentIndex(self.cell_type.findData(params.cell_type))
        self.layout.setCurrentIndex(self.layout.findData(params.layout))

        for label, widget, tip in (
            ("Cell type", self.cell_type, "Li-ion cell size."),
            ("Layout", self.layout,
             "Straight grid, or rows staggered by half a cell to save space."),
            ("Columns (X)", columns_box, "Number of cells along X."),
            ("Rows (Y)", rows_box, "Number of cells along Y."),
            ("Wall thickness", self.wall,
             "Material between neighbouring cells and around the outside."),
            ("Cell clearance", self.clearance,
             "Gap between the cell and its hole, on each side.\n"
             "Measure your cells: many are slightly wider than nominal."),
            ("BMS channels", self.channels,
             "Add wire channels in the gaps between the cells."),
            ("BMS channel diameter", self.channel_diameter,
             "Diameter of the BMS wire channels."),
            ("Height", self.height,
             "Height of the cell holes. Follows the cell length until you "
             "change it."),
            ("Add base", self.base,
             "Close the bottom so the cells cannot fall out when you lift "
             "the holder."),
            ("Base thickness", self.base_thickness,
             "Thickness of the base, added below the cell holes.\n"
             "2 to 3 mm suits most holders."),
            ("Corner radius", self.corner_radius,
             "Radius of the vertical outer edges."),
        ):
            caption = QtWidgets.QLabel(label)
            caption.setToolTip(tip)
            widget.setToolTip(tip)
            rows.addRow(caption, widget)

        self.summary = QtWidgets.QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(QtCore.Qt.PlainText)
        rows.addRow(self.summary)

        self._ok_button = None
        self._last_cell = params.cell_type
        self.cell_type.currentIndexChanged.connect(self._cell_type_changed)
        self.layout.currentIndexChanged.connect(self._refresh)
        self.channels.toggled.connect(self._refresh)
        self.base.toggled.connect(self._refresh)
        for spin in (self.columns, self.rows):
            spin.valueChanged.connect(self._refresh)
        for field in (self.wall, self.clearance, self.channel_diameter,
                      self.height, self.base_thickness, self.corner_radius):
            field.valueChanged.connect(self._refresh)
        self._refresh()

    def params(self):
        return layout.Params(
            cell_type=self.cell_type.currentData(),
            layout=self.layout.currentData(),
            columns=self.columns.value(),
            rows=self.rows.value(),
            wall=_length(self.wall),
            clearance=_length(self.clearance),
            channels=self.channels.isChecked(),
            channel_diameter=_length(self.channel_diameter),
            height=_length(self.height),
            base=self.base.isChecked(),
            base_thickness=_length(self.base_thickness),
            corner_radius=_length(self.corner_radius),
        )

    def _cell_type_changed(self, *_):
        cell = self.cell_type.currentData()
        old_default = layout.default_height(self._last_cell)
        if abs(_length(self.height) - old_default) < 1e-6:
            self.height.setProperty("rawValue", layout.default_height(cell))
        self._last_cell = cell
        self._refresh()

    def _refresh(self, *_):
        params = self.params()
        self.channel_diameter.setEnabled(params.channels)
        self.base_thickness.setEnabled(params.base)
        errors = layout.problems(params)
        if errors:
            self.summary.setText("\n".join(errors))
            self.summary.setStyleSheet("color: #e05050;")
        else:
            x, y, z = layout.size(params)
            self.summary.setText(
                f"{params.columns * params.rows} cells, "
                f"{len(layout.channel_centers(params))} BMS channels\n"
                f"Hole diameter: {layout.hole_diameter(params):.2f} mm\n"
                f"Outer size: {x:.2f} × {y:.2f} × {z:.2f} mm"
            )
            self.summary.setStyleSheet("")
        if self._ok_button:
            self._ok_button.setEnabled(not errors)

    # --- called by FreeCAD's task dialog ---

    def getStandardButtons(self):
        return QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel

    def modifyStandardButtons(self, box):
        self._ok_button = box.button(QtWidgets.QDialogButtonBox.Ok)
        self._ok_button.setText("Update" if self.obj else "Generate")
        box.button(QtWidgets.QDialogButtonBox.Cancel).setText("Cancel")
        self._refresh()

    def accept(self):
        params = self.params()
        if layout.problems(params):
            return False
        creating = self.obj is None
        doc = self.doc
        doc.openTransaction(
            "Create battery holder" if creating else "Edit battery holder"
        )
        try:
            if creating:
                obj = holder.create(doc, params)
            else:
                obj = self.obj
                holder.write_params(obj, params)
            doc.recompute()
            if not obj.isValid():
                raise RuntimeError(obj.getStatusString())
        except Exception as error:
            doc.abortTransaction()
            App.Console.PrintError(f"Battery holder: {error}\n")
            QtWidgets.QMessageBox.critical(
                Gui.getMainWindow(), "Battery Holder Generator",
                f"The battery holder could not be generated:\n{error}",
            )
            return False
        doc.commitTransaction()
        self._close()
        if creating:
            view = Gui.getDocument(doc.Name).ActiveView
            if hasattr(view, "viewIsometric"):
                view.viewIsometric()
                view.fitAll()
        return True

    def reject(self):
        self._close()
        if self._opened_doc and not self.doc.Objects:
            App.closeDocument(self.doc.Name)
        return True

    def _close(self):
        if self.obj:
            Gui.getDocument(self.doc.Name).resetEdit()
        Gui.Control.closeDialog()


def _length_input(value):
    """A FreeCAD length field: accepts units and expressions like '2 mm + 1'."""
    field = Gui.UiLoader().createWidget("Gui::QuantitySpinBox")
    field.setProperty("unit", "mm")
    field.setProperty("minimum", 0.0)
    field.setProperty("singleStep", 0.1)
    field.setProperty("rawValue", value)
    return field


def _length(field):
    # The form shows two decimals, so drop the noise beyond that.
    return round(float(field.property("rawValue")), 6)


def _count_input(value):
    """A spin box with a slider underneath; returns (spin box, container)."""
    spin = QtWidgets.QSpinBox()
    slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
    for widget in (spin, slider):
        widget.setRange(1, layout.MAX_COUNT)
        widget.setValue(value)
    spin.valueChanged.connect(slider.setValue)
    slider.valueChanged.connect(spin.setValue)

    box = QtWidgets.QWidget()
    column = QtWidgets.QVBoxLayout(box)
    column.setContentsMargins(0, 0, 0, 0)
    column.addWidget(spin)
    column.addWidget(slider)
    return spin, box
