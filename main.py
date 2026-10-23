
"""Einstiegspunkt des Rechtschreibtools."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

from program_logic.path import Path


def main() -> None:
    """Initialisiert die Programmlogik und startet die GUI."""

    # Projektpfade einrichten, damit die Module gefunden werden.
    Path().setup_sys_path()

    from program_logic.json_loader import json_loader
    import program_logic.task_logic as task_logic

    # JSON-Daten laden.
    json_loader.load_json()

    # Aufgabenobjekte initialisieren.
    task_logic.aufgaben_objekte_erstellen()

    # GUI erst nach der Initialisierung laden.
    from gui.gui_new import window

    # Hinweis anzeigen, falls der Katalog nicht vollständig geladen wurde.
    if json_loader.load_error:
        messagebox.showwarning(
            "Cache nicht verfügbar",
            json_loader.load_error,
            parent=window,
        )

    # GUI starten.
    window.mainloop()


if __name__ == "__main__":
    try:
        main()
    except ImportError as exc:
        print(f"Fehler beim Laden eines Moduls: {exc}", file=sys.stderr)
        raise
    except Exception as exc:
        # Unerwartete Startfehler im Terminal sichtbar machen.
        print(f"Fehler beim Starten des Rechtschreibtools: {exc}", file=sys.stderr)
        raise


# ---------------------------------------------------------------------------
# EXE erstellen
#
# PyInstaller im Projektverzeichnis aufrufen:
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
# Hinweis: Den Icon-Pfad nur verwenden, wenn die ICO-Datei existiert.
# ---------------------------------------------------------------------------
