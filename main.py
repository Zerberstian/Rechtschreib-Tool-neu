
"""Entry point of the spelling tool."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

from program_logic.path import Path


def main() -> None:
    """Initializes the program logic and starts the GUI."""

    # Set up the project paths so the modules can be found.
    Path().setup_sys_path()

    from program_logic.json_loader import json_loader
    from program_logic.version_check import VersionCheck
    import program_logic.task_logic as task_logic

    # The version check prints emoji, which a redirected cp1252 output cannot encode.
    if sys.stdout is not None:
        sys.stdout.reconfigure(errors="replace")

    # Look for a newer task catalogue on every start, offline the cache is used.
    VersionCheck().check_json_version()

    # Load the JSON data.
    json_loader.load_json()

    # Initialize the task objects.
    task_logic.aufgaben_objekte_erstellen()

    # Load the GUI only after initialization.
    from gui.gui_new import window

    # Show a notice if the catalogue could not be loaded completely.
    if json_loader.load_error:
        messagebox.showwarning(
            "Cache nicht verfügbar",
            json_loader.load_error,
            parent=window,
        )

    # Start the GUI.
    window.mainloop()


if __name__ == "__main__":
    try:
        main()
    except ImportError as exc:
        print(f"Fehler beim Laden eines Moduls: {exc}", file=sys.stderr)
        raise
    except Exception as exc:
        # Make unexpected start errors visible in the terminal.
        print(f"Fehler beim Starten des Rechtschreibtools: {exc}", file=sys.stderr)
        raise


# ---------------------------------------------------------------------------
# Building the EXE
#
# Run PyInstaller from the project directory:
#
# python -m PyInstaller --clean --onefile --windowed ^
#   --name "RechtschreibTool" ^
#   --add-data "assets;assets" ^
#   --add-data "../Aufgabenkatalog;Aufgabenkatalog" ^
#   --add-data "gui;gui" ^
#   --add-data "program_logic;program_logic" ^
#   --add-data "task_editor;task_editor" ^
#   --add-data "dtos;dtos" ^
#   --icon "assets/srhIcon.ico" ^
#   --hidden-import "gui.field_checkbox" ^
#   --hidden-import "program_logic.task_logic" ^
#   main.py
#
# Note: only pass the icon path if the ICO file exists.
# ---------------------------------------------------------------------------
