# Battery Holder Generator for FreeCAD

Make a 3D-printable holder for **18650** or **21700** Li-ion batteries.
Fill in a short form, press **Generate**, and FreeCAD draws the holder for you.
No programming or CAD skills needed.

| You fill in this form (here with **Add base** turned on)… | …and get this holder |
| --- | --- |
| ![The input form](docs/form.png) | ![A generated 3 × 3 battery holder](docs/holder.png) |

## 1. Install

You need [FreeCAD](https://www.freecad.org/downloads.php) 1.1. The plugin was
tested with FreeCAD 1.1.4 on Linux.

1. **Close FreeCAD** if it is open.
2. **[Download the plugin](https://github.com/bieli/freecad-battery-holders-generator-plugin/archive/refs/heads/main.zip)**
   and unpack the ZIP file.
3. **Open FreeCAD's `Mod` folder** in your file manager. Copy the line for your
   system and paste it into the address bar:

   | System | Folder |
   | --- | --- |
   | Linux | `~/.local/share/FreeCAD/v1-1/Mod` |
   | Windows | `%APPDATA%\FreeCAD\v1-1\Mod` |
   | macOS (Finder: Go → Go to Folder) | `~/Library/Application Support/FreeCAD/v1-1/Mod` |

   If there is no `Mod` folder inside `v1-1`, create it.
4. **Copy the whole plugin folder into `Mod`.** When you open the copied folder,
   you should see the file `package.xml` straight away, not another folder with
   the same name.
5. **Start FreeCAD.**

## 2. Make your first holder

1. In the drop-down list at the top of FreeCAD, choose **Battery Holder**.
2. Click the button with four battery holes, or use the menu
   **Battery Holder → Generate Battery Holder…**
3. Choose your battery type and how many columns and rows you want.
   You can leave everything else as it is.
4. Press **Generate**.

**Want to change it?** Double-click **Battery Holder** in the list on the left,
change the values and press **Update**.

## 3. Print it

1. Click **Battery Holder** in the list on the left.
2. Choose **File → Export…**
3. Save it as **STL** or **3MF**, and open that file in your slicer (Cura,
   PrusaSlicer, OrcaSlicer…).

> **Tip:** print a small test first, with 1 column and 1 row. Batteries differ
> slightly in size, even when they have the same name. If the battery is too
> tight, increase **Cell clearance**. If it is loose, decrease it.

## What each setting means

| Setting | Starts at | What it does |
| --- | --- | --- |
| Cell type | 18650 | Your battery size: 18650 (18 × 65 mm) or 21700 (21 × 70 mm) |
| Layout | Straight | **Straight**: batteries in a square grid. **Staggered**: every second row is shifted, like a honeycomb |
| Columns (X), Rows (Y) | 3 and 3 | How many batteries in each direction, from 1 to 20 |
| Wall thickness | 2 mm | Plastic between the batteries and around the outside |
| Cell clearance | 0.2 mm | Free space around each battery, **on every side**. With 0.2 mm, an 18 mm battery gets an 18.4 mm hole |
| BMS channels | on | Small holes between the batteries for the wires of a BMS (battery protection board) |
| BMS channel diameter | 4 mm | Width of those wire holes |
| Height | 65 or 70 mm | Depth of the battery holes. Changes with the battery type until you set your own value |
| Add base | off | Closes the bottom, so the batteries do not fall out when you lift the holder. The wire holes stay open |
| Base thickness | 2 mm | Thickness of that bottom; 2 to 3 mm works well. It is added to the height |
| Corner radius | 7 mm | How round the outer corners are; 0 makes them sharp |

The bottom of the form shows the finished outer size, so you can check that it
fits on your printer.

> **Connecting the batteries on both ends?** The base covers the bottom
> contacts, so leave **Add base** off if you need to reach them.

## Something is not working

| Problem | What to do |
| --- | --- |
| **Battery Holder** is not in the list | Restart FreeCAD. Then check that `package.xml` is directly inside the plugin folder in `Mod` (step 4 of the installation) |
| I cannot find the `Mod` folder | In FreeCAD, open **View → Panels → Python Console**, type `App.getUserAppDataDir()` and press Enter. The `Mod` folder belongs inside the folder it shows |
| **Generate** is greyed out | Read the red message at the bottom of the form; it says which value to change |
| A very large holder takes long | Wait a little: 20 × 20 batteries with a base can take several seconds |

## Uninstall

Close FreeCAD and delete the plugin folder from `Mod`.

## Licence

Free to use, change and share under the [MIT licence](LICENSE).

---

## For developers

To work on the code, link the project folder into `Mod` instead of copying it,
and restart FreeCAD after each change. Run this in the project folder:

```sh
ln -s "$PWD" ~/.local/share/FreeCAD/v1-1/Mod/BatteryHolder
```

| File | Contents |
| --- | --- |
| `freecad/battery_holder/layout.py` | Positions, sizes and input checks (plain Python) |
| `freecad/battery_holder/holder.py` | The document object and its shape |
| `freecad/battery_holder/task_panel.py` | The form |
| `freecad/battery_holder/init_gui.py` | Workbench and command |

The generated holder is parametric: its values are also in FreeCAD's property
editor.

Run the geometry tests with FreeCAD's command line program:

```sh
freecadcmd tests/test_holder.py
# or with the AppImage:
./FreeCAD.AppImage freecadcmd "$PWD/tests/test_holder.py"
```
