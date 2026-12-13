# Battery Holder Generator for FreeCAD

Battery holder generator for Li-ion cells (18650, 21700)

Fill in a form, press **Generate**, and get a parametric battery holder you can
edit later or export for 3D printing.

Tested with FreeCAD 1.1.4 on Linux.

## Install

Link or copy this folder into FreeCAD's `Mod` folder, then restart FreeCAD:

```sh
ln -s "$PWD" ~/.local/share/FreeCAD/v1-1/Mod/BatteryHolder
```

For other versions or systems, run `App.getUserAppDataDir()` in FreeCAD's Python
console to find the folder that contains `Mod`.

## Use

1. Switch to the **Battery Holder** workbench.
2. Click **Generate Battery Holder…** in the toolbar or the menu.
3. Set the inputs and press **Generate**.

Double-click the holder in the model tree to change it with the same form. The
values are also in the property editor, where they accept expressions.

| Input | Default | Meaning |
| --- | --- | --- |
| Cell type | 18650 | 18650 (18 × 65 mm) or 21700 (21 × 70 mm) |
| Layout | Straight | Straight grid, or staggered (honeycomb) rows |
| Columns (X), Rows (Y) | 3, 3 | Number of cells, 1 to 20 each way |
| Wall thickness | 2 mm | Material between cells and around the outside |
| Cell clearance | 0.2 mm | Gap on **each side** of the cell, so 0.2 mm makes an 18.4 mm hole for an 18650 |
| BMS channels | on | Wire channels in the gaps between cells |
| BMS channel diameter | 4 mm | |
| Height | cell length | Height of the cell holes; follows the cell type until you change it |
| Add base | off | Closes the bottom so the cells cannot fall out when you lift the holder; BMS channels stay open |
| Base thickness | 2 mm | Added below the cell holes, so it makes the holder taller |
| Corner radius | 7 mm | Vertical outer edges |

Cell sizes are nominal. Many real cells, especially with a sleeve or a
protection board, are slightly larger, so measure yours and print a 1 × 1 holder
to check the fit first.

## Develop

| File | Contents |
| --- | --- |
| `freecad/battery_holder/layout.py` | Positions, sizes and input checks (plain Python) |
| `freecad/battery_holder/holder.py` | The document object and its shape |
| `freecad/battery_holder/task_panel.py` | The form |
| `freecad/battery_holder/init_gui.py` | Workbench and command |

Run the geometry tests with FreeCAD's command line program:

```sh
freecadcmd tests/test_holder.py
# or with the AppImage:
./FreeCAD.AppImage freecadcmd "$PWD/tests/test_holder.py"
```
