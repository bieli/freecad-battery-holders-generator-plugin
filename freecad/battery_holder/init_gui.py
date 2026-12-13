"""Registers the Battery Holder command and workbench with FreeCAD."""

import FreeCADGui as Gui

from .holder import ICON

COMMAND = "BatteryHolder_Generate"


class GenerateCommand:
    def GetResources(self):
        return {
            "Pixmap": ICON,
            "MenuText": "Generate Battery Holder…",
            "ToolTip": "Generate a holder for 18650 or 21700 Li-ion cells",
        }

    def IsActive(self):
        return not Gui.Control.activeDialog()

    def Activated(self):
        from . import task_panel

        task_panel.show()


class BatteryHolderWorkbench(Gui.Workbench):
    MenuText = "Battery Holder"
    ToolTip = "Battery holder generator for Li-ion cells"
    Icon = ICON

    def Initialize(self):
        self.appendToolbar("Battery Holder", [COMMAND])
        self.appendMenu("Battery Holder", [COMMAND])

    def GetClassName(self):
        return "Gui::PythonWorkbench"


Gui.addCommand(COMMAND, GenerateCommand())
Gui.addWorkbench(BatteryHolderWorkbench())
