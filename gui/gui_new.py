
"""Main window of the spelling tool."""

from __future__ import annotations

import os
import sys
import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont
from tkinter import messagebox
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
project_root = os.path.dirname(os.path.dirname(__file__))

from program_logic import task_logic
from program_logic.json_loader import json_loader

from gui import frame_generation
from gui.field_checkbox import FieldCheckbox, get_active

# ---------------------------------------------------------------------------
# Design
# ---------------------------------------------------------------------------

BG_COLOR = "#17191E"
SIDEBAR_COLOR = "#20232A"
SURFACE_COLOR = "#252932"
SURFACE_ALT_COLOR = "#2B2F38"
BORDER_COLOR = "#3A3F4A"
ACCENT_COLOR = "#E0470A"
ACCENT_HOVER = "#F15A24"
TEXT_COLOR = "#F3F4F6"
MUTED_COLOR = "#A7ADB8"
WHITE = "#FFFFFF"
BLACK = "#17191E"

BTN_FONT = "Segoe UI"
BTN_FRONT_SIZE = 12

TITLE_FONT = ("Segoe UI", 27, "bold")
SUBTITLE_FONT = ("Segoe UI", 13)
BUTTON_FONT = ("Segoe UI", 12, "bold")
SMALL_FONT = ("Segoe UI", 10)


# ---------------------------------------------------------------------------
# Window
# ---------------------------------------------------------------------------

window: tk.Tk = tk.Tk()
window.title("Rechtschreibtool")
window.configure(bg=BG_COLOR)
window.minsize(1100, 650)
window.geometry("1100x850")
window.grid_rowconfigure(0, weight=1)
window.grid_columnconfigure(1, weight=1)

icon_window_path = os.path.join(project_root, "assets", "srhIcon.ico")
icon_path = os.path.join(project_root, "assets", "srhIcon2.png")

try:
    if os.path.isfile(icon_window_path):
        window.iconbitmap(icon_window_path)
    if os.path.isfile(icon_path):
        icon = tk.PhotoImage(file=icon_path)
        window.iconphoto(True, icon)
    else:
        icon = None
except tk.TclError:
    icon = None

window.bind("<Escape>", lambda event: set_fullscreen(window, False))
window.bind("<F12>", lambda event: set_fullscreen(window, True))


# ---------------------------------------------------------------------------
# General UI helpers
# ---------------------------------------------------------------------------

def create_button(
    parent: tk.Widget,
    text: str,
    command: Callable[[], None],
    **kwargs: Any,
) -> tk.Button:
    """Creates a uniformly styled button."""
    background = kwargs.pop("bg", SURFACE_ALT_COLOR)
    foreground = kwargs.pop("fg", TEXT_COLOR)

    return tk.Button(
        parent,
        text=text,
        command=command,
        font=BUTTON_FONT,
        bg=background,
        fg=foreground,
        activebackground=ACCENT_HOVER,
        activeforeground=WHITE,
        relief="flat",
        bd=0,
        highlightthickness=0,
        padx=16,
        pady=11,
        cursor="hand2",
        anchor="w",
        **kwargs,
    )


def create_label(
    parent: tk.Widget,
    text: str,
    *,
    font: tuple[Any, ...] = SUBTITLE_FONT,
    fg: str = TEXT_COLOR,
    bg: str = BG_COLOR,
    **kwargs: Any,
) -> tk.Label:
    return tk.Label(
        parent,
        text=text,
        font=font,
        fg=fg,
        bg=bg,
        anchor="w",
        justify="left",
        **kwargs,
    )


def set_fullscreen(win: tk.Tk, state: bool) -> None:
    win.attributes("-fullscreen", state)

def show_home_frame():
    _hide_content_frames()
    HomeFrame.grid(row=0, column=0, sticky="nsew")


def show_select_frame():
    _hide_content_frames()
    SelectFrame.grid(row=0, column=0, sticky="nsew")


def exit_program():
    if messagebox.askyesno(
        "Programm beenden",
        "Möchtest du das Programm wirklich beenden?"
    ):
        frame_generation.cancel_pending_after()
        window.destroy()
# ---------------------------------------------------------------------------
# Layout: sidebar and content area
# ---------------------------------------------------------------------------

MenuFrame = tk.Frame(window, bg=SIDEBAR_COLOR, width=235)
MenuFrame.grid(row=0, column=0, sticky="ns")
MenuFrame.grid_propagate(False)

ContentFrame = tk.Frame(window, bg=BG_COLOR)
ContentFrame.grid(row=0, column=1, sticky="nsew")
ContentFrame.grid_rowconfigure(0, weight=1)
ContentFrame.grid_columnconfigure(0, weight=1)

# The names are kept for compatibility with the existing GUI modules.
SelectFrame = tk.Frame(ContentFrame, bg=BG_COLOR)
logicFrame = tk.Frame(ContentFrame, bg=BG_COLOR)
AufgabenFrameSeite = tk.Frame(ContentFrame, bg=BG_COLOR)
ColorPickerFrame = tk.Frame(ContentFrame, bg=BG_COLOR)
ColorPickerButtonFrame = tk.Frame(ColorPickerFrame, bg=BG_COLOR)
ColorPickerBackFrame = tk.Frame(ColorPickerFrame, bg=BG_COLOR)
ColorExampleFrame = tk.Frame(ColorPickerFrame, bg=SURFACE_COLOR)
statisticFrame = tk.Frame(ContentFrame, bg=BG_COLOR)

# Compatibility frames for the existing task selection
SelectFrame.grid_rowconfigure(0, weight=1)
SelectFrame.grid_columnconfigure(0, weight=1)

SelectFrame.grid_rowconfigure(1, weight=1)
SelectFrame.grid_columnconfigure(1, weight=3)
SelectFrame.grid_columnconfigure(2, weight=1)

ButtonFrameSB = tk.Frame(SelectFrame, bg=BG_COLOR)
ButtonFrameSB.grid(row=0, column=0, sticky="nw", padx=24, pady=20)

CheckBoxFrameS = tk.Frame(SelectFrame, bg=BG_COLOR)
CheckBoxFrameS.grid(row=1, column=1, sticky="nsew", padx=20, pady=20)

SpinBoxFrame = tk.Frame(SelectFrame, bg=BG_COLOR)
SpinBoxFrame.grid(row=1, column=2, sticky="n", padx=(0, 24), pady=20)

# Main menu content

# Logo and title area
logo_frame = tk.Frame(MenuFrame, bg=SIDEBAR_COLOR)
logo_frame.pack(
    side="top",
    fill="x",
    padx=12,
    pady=(35, 0),
)

# Logo with the version of the loaded task catalogue next to it
logo_row = tk.Frame(logo_frame, bg=SIDEBAR_COLOR)
# padx lines the "s" up with the "R" of the title below (label border, padding, side bearing)
logo_row.pack(anchor="w", padx=(5, 0), pady=(0, 22))

if icon is not None:
    iconLabel = tk.Label(
        logo_row,
        image=icon,
        bg=SIDEBAR_COLOR,
        bd=0,
        highlightthickness=0,
    )
else:
    iconLabel = tk.Label(
        logo_row,
        text="SRH",
        font=("Segoe UI", 23, "bold"),
        fg=ACCENT_COLOR,
        bg=SIDEBAR_COLOR,
    )
iconLabel.pack(side="left")

# Version 0 means no catalogue was loaded
if json_loader.catalogue.version:
    version_font = ("Segoe UI", 16)
    logo_baseline = 15 if icon is not None else 0
    descent = tkfont.Font(font=version_font).metrics("descent")
    create_label(
        logo_row,
        f"v{json_loader.catalogue.version}",
        font=version_font,
        fg=ACCENT_COLOR,
        bg=SIDEBAR_COLOR,
        bd=0,
        pady=0,
    ).pack(side="left", anchor="s", padx=(6, 0), pady=(0, max(0, logo_baseline - descent + 1)))

create_label(
    logo_frame,
    "RECHTSCHREIBTOOL",
    font=("Segoe UI", 12, "bold"),
    fg=TEXT_COLOR,
    bg=SIDEBAR_COLOR,
).pack(anchor="center", fill="x")

create_label(
    logo_frame,
    "Üben. Lernen. Verbessern.",
    font=SMALL_FONT,
    fg=MUTED_COLOR,
    bg=SIDEBAR_COLOR,
).pack(anchor="center", fill="x", pady=(6, 0))

tk.Frame(MenuFrame, bg=BORDER_COLOR, height=1).pack(
    fill="x",
    padx=20,
    pady=(28, 28),
)

# Menu
create_label(
    MenuFrame,
    "MENÜ",
    font=("Segoe UI", 9, "bold"),
    fg=MUTED_COLOR,
    bg=SIDEBAR_COLOR,
).pack(anchor="w", padx=20, pady=(0, 8))

menu_start_button = create_button(
    MenuFrame,
    "  Startseite",
    show_home_frame,
    bg=SIDEBAR_COLOR,
)
menu_start_button.pack(fill="x", padx=12, pady=3)

menu_select_button = create_button(
    MenuFrame,
    "  Aufgabenauswahl",
    show_select_frame,
    bg=SIDEBAR_COLOR,
)
menu_select_button.pack(fill="x", padx=12, pady=3)

tk.Frame(MenuFrame, bg=BORDER_COLOR, height=1).pack(
    fill="x",
    padx=20,
    pady=18,
)

create_button(
    MenuFrame,
    "  Beenden",
    exit_program,
    bg=SIDEBAR_COLOR,
).pack(side="bottom", fill="x", padx=12, pady=16)


# ---------------------------------------------------------------------------
# Home page
# ---------------------------------------------------------------------------

HomeFrame = tk.Frame(ContentFrame, bg=BG_COLOR)
HomeFrame.grid(row=0, column=0, sticky="nsew")
HomeFrame.grid_columnconfigure(0, weight=1)
HomeFrame.grid_rowconfigure(1, weight=1)

headline = create_label(
    HomeFrame,
    "Willkommen beim\nRechtschreibtool",
    font=TITLE_FONT,
    bg=BG_COLOR,
)
headline.grid(row=0, column=0, sticky="nw", padx=48, pady=(55, 20))

home_card = tk.Frame(
    HomeFrame,
    bg=SURFACE_COLOR,
    highlightbackground=BORDER_COLOR,
    highlightthickness=1,
)
home_card.grid(row=1, column=0, sticky="new", padx=48, pady=(0, 30))
home_card.grid_columnconfigure(0, weight=1)

create_label(
    home_card,
    "Deine nächste Übung beginnt hier.",
    font=("Segoe UI", 18, "bold"),
    bg=SURFACE_COLOR,
).pack(anchor="w", padx=28, pady=(28, 10))

create_label(
    home_card,
    "Wähle deine Aufgabengebiete aus und lege fest, wie viele Aufgaben "
    "du bearbeiten möchtest. Nach der Übung erhältst du eine Auswertung.",
    fg=MUTED_COLOR,
    bg=SURFACE_COLOR,
    wraplength=650,
).pack(anchor="w", padx=28, pady=(0, 24))

create_button(
    home_card,
    "Aufgabenauswahl öffnen  →",
    show_select_frame,
    bg=ACCENT_COLOR,
    fg=WHITE,
).pack(anchor="w", padx=28, pady=(0, 28))


# ---------------------------------------------------------------------------
# Navigation between views
# ---------------------------------------------------------------------------

def _hide_content_frames() -> None:
    for frame in (
        HomeFrame,
        SelectFrame,
        logicFrame,
        AufgabenFrameSeite,
        ColorPickerFrame,
        statisticFrame,
    ):
        frame.grid_forget()


def show_home_frame() -> None:
    _hide_content_frames()
    HomeFrame.grid(row=0, column=0, sticky="nsew")


def show_start_frame() -> None:
    """Compatibility with frame_generation: hides the selection."""
    SelectFrame.grid_forget()


def show_select_frame() -> None:
    _hide_content_frames()
    SelectFrame.grid(row=0, column=0, sticky="nsew")


def back_to_main_frame() -> None:
    """Ends a running round and returns to the home page."""
    frame_generation.cancel_pending_after()

    for frame in frame_generation.statistik_frame_list:
        frame.stats_hide()

    for frame in frame_generation.aufgaben_frame_dict.values():
        try:
            frame.frame.grid_forget()
        except (AttributeError, tk.TclError):
            pass

    frame_generation.reset()
    task_logic.resetting()
    show_home_frame()


# ---------------------------------------------------------------------------
# Number of tasks
# ---------------------------------------------------------------------------

def on_value_change() -> str:
    """Validates the spinbox input and limits it to 1 to 100."""
    try:
        value = int(spinbox.get())
    
    except ValueError:
        value = 10

    value = max(1, min(100, value))

    current = spinbox.get()
    if current != str(value):
        spinbox.delete(0, tk.END)
        spinbox.insert(0, str(value))

    return str(value)

# Max 10 questions -> quickselct (logic)
def callback_value_10() -> None:
    spinbox.delete(0, tk.END)
    spinbox.insert(0, "10")

# Max 100 questions -> quickselect (logic)
def callback_value_100() -> None:
    spinbox.delete(0, tk.END)
    spinbox.insert(0, "100")


def to_start() -> None:
    on_value_change()

    if not get_active():
        messagebox.showerror(
            "Fehlende Auswahl",
            "Bitte wähle mindestens eine Unterkategorie aus.",
            parent=window,
        )
        return

    start_logic()


def start_logic() -> None:
    """Initializes the tasks and starts the first question."""
    try:
        # Clean up previous frames and task data in case a round
        # is started again.
        frame_generation.cancel_pending_after()

        for frame in frame_generation.statistik_frame_list:
            frame.stats_hide()

        for frame in frame_generation.aufgaben_frame_dict.values():
            try:
                frame.frame.grid_forget()
            except (AttributeError, tk.TclError):
                pass

        frame_generation.reset()
        task_logic.resetting()

        task_logic.aufgaben_initialisieren(int(on_value_change()))

        if not task_logic.zu_loesende_aufgaben_list:
            messagebox.showwarning(
                "Keine Aufgaben",
                "Für die gewählten Bereiche wurden keine Aufgaben gefunden.",
                parent=window,
            )
            task_logic.resetting()
            return

        _hide_content_frames()
        logicFrame.grid(row=0, column=0, sticky="nsew")

        # Cancel button and practice view are created in the same frame.
        frame_generation.aufgaben_frame_generation(logicFrame, BTN_FONT)

    except Exception as exc:
        messagebox.showerror(
            "Fehler beim Start",
            f"Die Übung konnte nicht gestartet werden:\n{exc}",
            parent=window,
        )


def exit_program() -> None:
    frame_generation.cancel_pending_after()
    window.destroy()


# ---------------------------------------------------------------------------
# Selection view: heading and controls
# ---------------------------------------------------------------------------

select_header = tk.Frame(SelectFrame, bg=BG_COLOR)
select_header.grid(
    row=0,
    column=0,
    columnspan=3,
    sticky="ew",
    padx=24,
    pady=(24, 0),
)
select_header.grid_columnconfigure(0, weight=1)

create_label(
    select_header,
    "Aufgaben auswählen",
    font=("Segoe UI", 22, "bold"),
).grid(row=0, column=0, sticky="w")

create_label(
    select_header,
    "Wähle deine Themen und die gewünschte Anzahl an Aufgaben.",
    font=SUBTITLE_FONT,
    fg=MUTED_COLOR,
).grid(row=1, column=0, sticky="w", pady=(5, 0))

create_button(
    ButtonFrameSB,
    "← Zurück",
    show_home_frame,
    bg=SURFACE_ALT_COLOR,
).pack(anchor="w", fill="x")

# Number of tasks
settings_card = tk.Frame(
    SpinBoxFrame,
    bg=SURFACE_COLOR,
    highlightbackground=BORDER_COLOR,
    highlightthickness=1,
)
settings_card.pack(fill="x", anchor="n")
settings_card.grid_columnconfigure((0, 1), weight=1)

create_label(
    settings_card,
    "Umfang der Übung",
    font=("Segoe UI", 14, "bold"),
    bg=SURFACE_COLOR,
).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(18, 8))

create_label(
    settings_card,
    "Aufgabenanzahl (1–100)",
    font=SMALL_FONT,
    fg=MUTED_COLOR,
    bg=SURFACE_COLOR,
).grid(row=1, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 8))


# Input field with custom flat arrow buttons
spinbox_frame = tk.Frame(
    settings_card,
    bg=SURFACE_ALT_COLOR,
    highlightbackground=BORDER_COLOR,
    highlightthickness=1,
)
spinbox_frame.grid(
    row=2,
    column=0,
    columnspan=2,
    sticky="ew",
    padx=16,
    pady=(0, 12),
)
spinbox_frame.grid_columnconfigure(0, weight=1)

spinbox = tk.Entry(
    spinbox_frame,
    width=8,
    font=("Segoe UI", 15),
    bg=SURFACE_ALT_COLOR,
    fg=TEXT_COLOR,
    insertbackground=TEXT_COLOR,
    relief="flat",
    bd=0,
    highlightthickness=0,
)
spinbox.insert(0, "10")
spinbox.grid(
    row=0,
    column=0,
    sticky="ew",
    padx=(10, 0),
    pady=6,
)

arrow_frame = tk.Frame(
    spinbox_frame,
    bg=SURFACE_ALT_COLOR,
)
arrow_frame.grid(row=0, column=1, padx=5, pady=3)


def change_task_count(amount):
    try:
        current = int(spinbox.get())
    except ValueError:
        current = 1

    new_value = max(1, min(100, current + amount))

    spinbox.delete(0, tk.END)
    spinbox.insert(0, str(new_value))
    on_value_change()


def make_arrow(symbol, amount):
    button = tk.Button(
        arrow_frame,
        text=symbol,
        font=("Segoe UI", 9),
        bg=SURFACE_ALT_COLOR,
        fg=MUTED_COLOR,
        activebackground=SURFACE_COLOR,
        activeforeground=ACCENT_COLOR,
        relief="flat",
        bd=0,
        highlightthickness=0,
        width=3,
        cursor="hand2",
        command=lambda: change_task_count(amount),
    )
    button.pack(side="top", fill="x")

    button.bind(
        "<Enter>",
        lambda event, b=button: b.configure(fg=ACCENT_COLOR),
    )
    button.bind(
        "<Leave>",
        lambda event, b=button: b.configure(fg=MUTED_COLOR),
    )

    return button


make_arrow("▲", 1)
make_arrow("▼", -1)


create_button(
    settings_card,
    "10",
    callback_value_10,
).grid(row=3, column=0, sticky="ew", padx=(16, 4), pady=(0, 16))

create_button(
    settings_card,
    "100",
    callback_value_100,
).grid(row=3, column=1, sticky="ew", padx=(4, 16), pady=(0, 16))

create_button(
    settings_card,
    "Übung starten  →",
    to_start,
    bg=ACCENT_COLOR,
    fg=WHITE,
).grid(
    row=4,
    column=0,
    columnspan=2,
    sticky="ew",
    padx=16,
    pady=(0, 18),
)

# Category selection
field_checkbox = FieldCheckbox(CheckBoxFrameS)
field_checkbox_widget = field_checkbox.create(SURFACE_COLOR)
field_checkbox_widget.pack(fill="both", expand=True)


# ---------------------------------------------------------------------------
# Cancel button in the practice view
# ---------------------------------------------------------------------------


logicFrame.grid_rowconfigure(1, weight=1)
logicFrame.grid_columnconfigure(0, weight=1)

create_button(
    logicFrame,
    "← Übung abbrechen",
    back_to_main_frame,
    bg=SURFACE_ALT_COLOR,
).grid(
    row=2,
    column=0,
    sticky="sw",
    padx=24,
    pady=20,
)


# ---------------------------------------------------------------------------
# Color picker no longer used: compatibility functions
# ---------------------------------------------------------------------------

def open_instruction_pdf() -> None:
    pdf_path = os.path.join(project_root, "assets", "A.pdf")

    if not os.path.isfile(pdf_path):
        messagebox.showerror(
            "Datei nicht gefunden",
            f"Die Anleitung wurde nicht gefunden:\n{pdf_path}",
            parent=window,
        )
        return

    try:
        if sys.platform.startswith("win"):
            os.startfile(pdf_path)
        elif sys.platform == "darwin":
            import subprocess
            subprocess.Popen(["open", pdf_path])
        else:
            import subprocess
            subprocess.Popen(["xdg-open", pdf_path])
    except (OSError, AttributeError) as exc:
        messagebox.showerror(
            "Datei konnte nicht geöffnet werden",
            str(exc),
            parent=window,
        )


def show_color_picker() -> None:
    messagebox.showinfo(
        "Farben",
        "Die Farbauswahl ist im neuen Design nicht aktiviert.",
        parent=window,
    )


def pick_color_test_fg() -> None:
    return


def pick_color_test_bg() -> None:
    return


def apply_color(
    widget: tk.Tk | tk.Widget,
    bg: str | None = None,
    fg: str | None = None,
) -> None:
    try:
        if bg is not None:
            widget.configure(bg=bg)
        if fg is not None:
            widget.configure(fg=fg)
    except tk.TclError:
        pass

    # Recurse through children
    for child in widget.winfo_children():
        apply_color(child, bg=bg, fg=fg)


def pick_color_all() -> None:
    return


def reset_all_color() -> None:
    window.configure(bg=BG_COLOR)


def reset_to_default_design(widget: tk.Widget) -> None:
    return


def reset_and_default(widget: tk.Widget) -> None:
    reset_all_color()


# ---------------------------------------------------------------------------
# Start
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    window.mainloop()
