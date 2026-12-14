
"""Moderne Kategorie- und Unterkategorienauswahl für das Rechtschreibtool."""

from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import ttk

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from program_logic import json_loader


# ---------------------------------------------------------------------------
# Design
# ---------------------------------------------------------------------------

COLORS = {
    "background": "#17191E",
    "surface": "#22252C",
    "surface_alt": "#2B2F38",
    "border": "#3A3F4A",
    "text": "#F3F4F6",
    "muted": "#A7ADB8",
    "accent": "#E0470A",
    "accent_hover": "#F15A24",
    "selected": "#3A281F",
    "white": "#FFFFFF",
    "black": "#17191E",
}

FONT_FAMILY = "Segoe UI"
FONT_CATEGORY = (FONT_FAMILY, 12, "bold")
FONT_SUBCATEGORY = (FONT_FAMILY, 11)
FONT_SMALL = (FONT_FAMILY, 10)


# ---------------------------------------------------------------------------
# Kompatibilität mit der bestehenden GUI
# ---------------------------------------------------------------------------

ober_dict: dict[str, tk.IntVar] = {}
unter_dict: dict[str, dict[str, tk.IntVar]] = {}
unter_id_dict: dict[str, dict[str, str]] = {}


def get_active() -> list[str]:
    """Gibt die IDs aller ausgewählten Unterkategorien zurück."""
    aktive_ids: list[str] = []

    for kategorie, unterkategorien in unter_dict.items():
        ids = unter_id_dict.get(kategorie, {})

        for unterkategorie, variable in unterkategorien.items():
            if variable.get():
                unter_id = ids.get(unterkategorie)
                if unter_id is not None:
                    aktive_ids.append(unter_id)

    return aktive_ids


# ---------------------------------------------------------------------------
# Checkbox-Oberfläche
# ---------------------------------------------------------------------------

class FlatCheckbox(tk.Canvas):
    """Minimalistische Checkbox, unabhängig vom Windows-Theme."""

    def __init__(
        self,
        parent: tk.Misc,
        variable: tk.IntVar,
        command=None,
        bg: str = COLORS["surface"],
        size: int = 20,
    ) -> None:
        super().__init__(
            parent,
            width=size,
            height=size,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )

        self.variable = variable
        self.command = command
        self.bg_color = bg
        self.box_size = size - 2
        self.hover = False

        self.bind("<Button-1>", self.toggle)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

        self.variable.trace_add("write", self._draw)
        self._draw()

    def _draw(self, *_args) -> None:
        self.delete("all")

        selected = bool(self.variable.get())
        size = self.box_size

        if selected:
            self.create_rectangle(
                1, 1, size, size,
                fill=COLORS["accent"],
                outline=COLORS["accent"],
                width=1,
            )

            self.create_line(
                size * 0.23, size * 0.52,
                size * 0.43, size * 0.72,
                size * 0.78, size * 0.30,
                fill=COLORS["white"],
                width=2,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
        else:
            outline = (
                COLORS["accent_hover"]
                if self.hover
                else COLORS["muted"]
            )

            self.create_rectangle(
                1, 1, size, size,
                fill=self.bg_color,
                outline=outline,
                width=1,
            )

    def toggle(self, _event=None) -> None:
        self.variable.set(0 if self.variable.get() else 1)

        if self.command:
            self.command()

    def _on_enter(self, _event=None) -> None:
        self.hover = True
        self._draw()

    def _on_leave(self, _event=None) -> None:
        self.hover = False
        self._draw()



class FieldCheckbox:
    def __init__(self, master: tk.Misc) -> None:
        self.master = master
        self.frame_dict: dict[str, tk.Frame] = {}
        self.ausgeklappt_dict: dict[str, bool] = {}
        self.checkbox_list: list[tk.Widget] = []

        self.category_rows: dict[str, tk.Frame] = {}
        self.category_labels: dict[str, tk.Label] = {}
        self.category_checkbuttons: dict[str, FlatCheckbox] = {}
        self.subcategory_rows: dict[str, dict[str, tk.Frame]] = {}
        self.subcategory_labels: dict[str, dict[str, tk.Label]] = {}
        self.subcategory_checkbuttons: dict[str, dict[str, FlatCheckbox]] = {}

        self.search_var = tk.StringVar(master=master)
        self._canvas: tk.Canvas | None = None
        self._inner_frame: tk.Frame | None = None
        self._scrollbar: ttk.Scrollbar | None = None
        self._empty_label: tk.Label | None = None

    def create(self, color: str = "#ffffff") -> tk.Frame:
        """Erstellt die scrollbare Auswahl und gibt den äußeren Frame zurück."""
        global ober_dict, unter_dict, unter_id_dict

        # Alte globale Auswahlzustände nicht in die neue Instanz übernehmen.
        ober_dict.clear()
        unter_dict.clear()
        unter_id_dict.clear()

        container = tk.Frame(self.master, bg=COLORS["background"])
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(2, weight=1)

        heading = tk.Frame(container, bg=COLORS["background"])
        heading.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        heading.grid_columnconfigure(0, weight=1)

        tk.Label(
            heading,
            text="Aufgabengebiete",
            font=(FONT_FAMILY, 20, "bold"),
            fg=COLORS["text"],
            bg=COLORS["background"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        tk.Label(
            heading,
            text="Wähle die Bereiche aus, die du üben möchtest.",
            font=FONT_SUBCATEGORY,
            fg=COLORS["muted"],
            bg=COLORS["background"],
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

        search_frame = tk.Frame(
            container,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        search_frame.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        search_frame.grid_columnconfigure(0, weight=1)

        self.search_entry = tk.Entry(
            search_frame,
            textvariable=self.search_var,
            font=FONT_SUBCATEGORY,
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            insertbackground=COLORS["text"],
            relief="flat",
            bd=0,
        )

        self.search_entry.insert(0, "Aufgabenbereich Suchen")

        self.search_entry.bind(
            "<FocusIn>",
            lambda event: (
                self.search_entry.delete(0, "end")
                if self.search_entry.get() == "Aufgabenbereich Suchen"
                else None
            ),
        )

        self.search_entry.bind(
            "<FocusOut>",
            lambda event: (
                self.search_entry.insert(0, "Aufgabenbereich Suchen")
                if not self.search_entry.get().strip()
                else None
            ),
        )

        self.search_entry.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=12,
            pady=11,
        )

        self.search_var.trace_add("write", self._filter_categories)

        list_frame = tk.Frame(container, bg=COLORS["background"])
        list_frame.grid(row=2, column=0, sticky="nsew")
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)

        self._canvas = tk.Canvas(
            list_frame,
            bg=COLORS["background"],
            highlightthickness=0,
            bd=0,
        )
        # Unsichtbare Scrollleiste: Scrollen bleibt über das Mausrad möglich.
        self._canvas.configure(yscrollcommand=None)

        self._canvas.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="nsew",
        )

        self._inner_frame = tk.Frame(self._canvas, bg=COLORS["background"])
        self._canvas_window = self._canvas.create_window(
            (0, 0),
            window=self._inner_frame,
            anchor="nw",
        )

        self._inner_frame.bind(
            "<Configure>",
            self._update_scrollregion,
        )
        self._canvas.bind(
            "<Configure>",
            self._resize_inner_frame,
        )

        self._bind_mousewheel(self._canvas)

        categories = json_loader.list_fields()

        if not categories:
            tk.Label(
                self._inner_frame,
                text="Es wurden keine Aufgabengebiete gefunden.",
                font=FONT_SUBCATEGORY,
                fg=COLORS["muted"],
                bg=COLORS["background"],
                anchor="w",
            ).pack(fill="x", padx=12, pady=16)
            return container

        for category in categories:
            self._create_category(category)

        self._empty_label = tk.Label(
            self._inner_frame,
            text="Keine passenden Kategorien gefunden.",
            font=FONT_SUBCATEGORY,
            fg=COLORS["muted"],
            bg=COLORS["background"],
            anchor="w",
        )

        self._filter_categories()
        return container

    # ------------------------------------------------------------------
    # Aufbau der Kategorien
    # ------------------------------------------------------------------

    
    def _create_category(self, category: object) -> None:
        """Erstellt eine flache Kategorie-Karte samt Unterkategorien."""
        if self._inner_frame is None:
            return

        category_name = str(category)

        category_frame = tk.Frame(
            self._inner_frame,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        category_frame.pack(fill="x", padx=2, pady=(0, 6))
        category_frame.grid_columnconfigure(1, weight=1)

        self.frame_dict[category_name] = category_frame
        self.ausgeklappt_dict[category_name] = False
        self.category_rows[category_name] = category_frame

        ober_dict[category_name] = tk.IntVar(master=self.master, value=0)
        unter_dict[category_name] = {}
        unter_id_dict[category_name] = {}
        self.subcategory_rows[category_name] = {}
        self.subcategory_checkbuttons[category_name] = {}

        self.subcategory_labels[category_name] = {}

        # Flacher, schmaler Auf-/Zuklapp-Pfeil
        
        expand_button = tk.Button(
            category_frame,
            text="V" if self.ausgeklappt_dict[category_name] else "›",
            font=(FONT_FAMILY, 13),
            fg=COLORS["muted"],
            bg=COLORS["surface"],
            activebackground=COLORS["surface_alt"],
            activeforeground=COLORS["accent_hover"],
            relief="flat",
            bd=0,
            highlightthickness=0,
            width=2,
            cursor="hand2",
            command=lambda name=category_name: self.ausklappen(name),
        )

        expand_button.grid(
            row=0,
            column=0,
            sticky="ns",
            padx=(5, 0),
        )

        expand_button.bind(
            "<Enter>",
            lambda event, button=expand_button:
                button.configure(fg=COLORS["accent_hover"]),
        )
        expand_button.bind(
            "<Leave>",
            lambda event, button=expand_button:
                button.configure(fg=COLORS["muted"]),
        )
        self.checkbox_list.append(expand_button)

        

        category_label = tk.Label(
            category_frame,
            text=category_name,
            font=FONT_CATEGORY,
            fg=COLORS["text"],
            bg=COLORS["surface"],
            anchor="w",
            cursor="hand2",
        )
        category_label.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=6,
            pady=9,
        )
        category_label.bind(
            "<Button-1>",
            lambda event, name=category_name: self.ausklappen(name),
        )
        self.category_labels[category_name] = category_label

        # Flache Checkbox ohne 3D-Rahmen
        category_var = ober_dict[category_name]
        category_checkbutton = FlatCheckbox(
            category_frame,
            variable=category_var,
            command=lambda name=category_name: self._toggle_category(name),
            bg=COLORS["surface"],
            size=20,
        )
        category_checkbutton.grid(
            row=0,
            column=2,
            padx=12,
            pady=5,
        )

        self.category_checkbuttons[category_name] = category_checkbutton
        self.checkbox_list.append(category_checkbutton)

        # Unterkategorien mit leicht abgesetztem Hintergrund
        subcategory_frame = tk.Frame(
            category_frame,
            bg=COLORS["surface_alt"],
        )
        subcategory_frame.grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="ew",
        )
        subcategory_frame.grid_columnconfigure(0, weight=1)
        subcategory_frame.grid_remove()

        self.frame_dict[category_name + "__subcategories"] = subcategory_frame

        subcategories = json_loader.list_subfields(category_name)

        for subcategory in subcategories:
            name, subcategory_id = self._parse_subcategory(subcategory)
            self._create_subcategory(
                category_name,
                name,
                subcategory_id,
                subcategory_frame,
            )

    @staticmethod
    def _parse_subcategory(subcategory: object) -> tuple[str, str]:
        """Liest Name und ID aus einem Unterkategorie-Eintrag."""
        if isinstance(subcategory, dict):
            name = (
                subcategory.get("name")
                or subcategory.get("title")
                or subcategory.get("bezeichnung")
            )
            subcategory_id = (
                subcategory.get("id")
                or subcategory.get("teilgebiet_id")
                or subcategory.get("teilgebietId")
            )

            if name is None or subcategory_id is None:
                raise ValueError(
                    "Ein Unterkategorie-Dictionary benötigt einen Namen "
                    "und eine ID."
                )

            return str(name), str(subcategory_id)

        if isinstance(subcategory, (tuple, list)) and len(subcategory) >= 2:
            return str(subcategory[0]), str(subcategory[1])

        raise TypeError(
            "Unbekanntes Unterkategorie-Format aus json_loader.list_subfields(). "
            "Passe _parse_subcategory() an das tatsächliche Rückgabeformat an."
        )


    def _create_subcategory(
        self,
        category: str,
        name: str,
        subcategory_id: str,
        parent: tk.Frame,
    ) -> None:
        row = tk.Frame(parent, bg=COLORS["surface_alt"])
        row.pack(fill="x", expand=True, padx=12, pady=2)

        # Nur die linke Spalte wächst; die Checkbox bleibt ganz rechts.
        row.grid_columnconfigure(0, weight=1)
        row.grid_columnconfigure(1, weight=0)

        variable = tk.IntVar(master=self.master, value=0)
        unter_dict[category][name] = variable
        unter_id_dict[category][name] = subcategory_id
        self.subcategory_rows[category][name] = row

        label = tk.Label(
            row,
            text=name,
            font=FONT_SUBCATEGORY,
            fg=COLORS["text"],
            bg=COLORS["surface_alt"],
            anchor="w",
            justify="left",
            wraplength=650,
            cursor="hand2",
        )
        label.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(12, 10),
            pady=7,
        )

        checkbox = FlatCheckbox(
            row,
            variable=variable,
            command=lambda c=category, n=name: (
                self._subcategory_changed(c, n)
            ),
            bg=COLORS["surface_alt"],
            size=20,
        )
        checkbox.grid(
            row=0,
            column=1,
            sticky="e",
            padx=(10, 12),
            pady=7,
        )

        label.bind("<Button-1>", checkbox.toggle)

        self.subcategory_labels[category][name] = label
        self.subcategory_checkbuttons[category][name] = checkbox
        self.checkbox_list.append(checkbox)


    # ------------------------------------------------------------------
    # Auswahlverhalten
    # ------------------------------------------------------------------

    def _toggle_category(self, category: str) -> None:
        selected = ober_dict[category].get()

        for variable in unter_dict[category].values():
            variable.set(selected)

        self._update_category_appearance(category)

    def _subcategory_changed(self, category: str, subcategory: str) -> None:
        variables = list(unter_dict[category].values())
        self._update_category_appearance(category)

        if variables and all(variable.get() for variable in variables):
            ober_dict[category].set(1)
        else:
            ober_dict[category].set(0)

        self._update_category_appearance(category)

    def _update_category_appearance(self, category: str) -> None:
        selected = bool(ober_dict[category].get())

        category_frame = self.category_rows[category]
        category_frame.configure(
            highlightbackground=(
                COLORS["accent"] if selected else COLORS["border"]
            ),
        )

        self.category_labels[category].configure(
            fg=COLORS["accent_hover"] if selected else COLORS["text"],
        )

        for name, variable in unter_dict[category].items():
            label = self.subcategory_labels[category][name]

            label.configure(
                fg=COLORS["accent"] if variable.get() else COLORS["text"]
            )

            self.subcategory_checkbuttons[category][name]._draw()

    def ausklappen(self, category: str) -> None:
        """Blendet die Unterkategorien einer Kategorie ein oder aus."""
        subcategory_frame = self.frame_dict.get(category + "__subcategories")
        if subcategory_frame is None:
            return

        is_open = self.ausgeklappt_dict.get(category, False)

        if is_open:
            subcategory_frame.grid_remove()
        else:
            subcategory_frame.grid()

        self.ausgeklappt_dict[category] = not is_open

        for button in self.category_rows[category].winfo_children():
            if isinstance(button, tk.Button):
                button.configure(text="⌄" if not is_open else "›")
                break

    # ------------------------------------------------------------------
    # Suche und Scrollen
    # ------------------------------------------------------------------

    def _filter_categories(self, *_args: object) -> None:
        """Filtert Kategorien und Unterkategorien nach dem Suchtext."""
        if self._inner_frame is None:
            return

        query = self.search_var.get().strip().casefold()

        if self.search_entry.get().strip().casefold() == "aufgabenbereich suchen":
            query = ""

        visible_count = 0

        for category, category_frame in self.category_rows.items():
            matching_subcategories = [
                name
                for name in unter_dict[category]
                if query in name.casefold()
            ]

            category_matches = query in category.casefold()
            visible = not query or category_matches or bool(matching_subcategories)

            if visible:
                category_frame.pack(fill="x", padx=2, pady=(0, 8))
                visible_count += 1
            else:
                category_frame.pack_forget()

            if query and visible and not category_matches:
                # Bei einem Treffer in einer Unterkategorie automatisch
                # ausklappen, damit der Treffer direkt sichtbar wird.
                if not self.ausgeklappt_dict.get(category, False):
                    self.ausklappen(category)

            for name, row in self.subcategory_rows[category].items():
                show_subcategory = (
                    not query
                    or category_matches
                    or query in name.casefold()
                )

                if show_subcategory:
                    row.pack(fill="x", padx=12, pady=2)
                else:
                    row.pack_forget()

        if self._empty_label is not None:
            if visible_count == 0:
                self._empty_label.pack(fill="x", padx=12, pady=16)
            else:
                self._empty_label.pack_forget()

        self._update_scrollregion()

    def _update_scrollregion(self, _event: object = None) -> None:
        if self._canvas is not None:
            self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _resize_inner_frame(self, event: tk.Event) -> None:
        if self._canvas is not None:
            self._canvas.itemconfigure(
                self._canvas_window,
                width=event.width,
            )

    def _bind_mousewheel(self, widget: tk.Widget) -> None:
        """Bindet Mausrad-Scrollen an die scrollbare Kategorienliste."""
        widget.bind("<Enter>", self._activate_mousewheel)
        widget.bind("<Leave>", self._deactivate_mousewheel)

    def _activate_mousewheel(self, _event: object = None) -> None:
        if self._canvas is None:
            return

        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self._canvas.bind_all("<Button-4>", self._on_mousewheel_linux)
        self._canvas.bind_all("<Button-5>", self._on_mousewheel_linux)

    def _deactivate_mousewheel(self, _event: object = None) -> None:
        try:
            self.master.unbind_all("<MouseWheel>")
            self.master.unbind_all("<Button-4>")
            self.master.unbind_all("<Button-5>")
        except tk.TclError:
            pass

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self._canvas is not None:
            self._canvas.yview_scroll(int(-event.delta / 120), "units")

    def _on_mousewheel_linux(self, event: tk.Event) -> None:
        if self._canvas is None:
            return

        if event.num == 4:
            self._canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self._canvas.yview_scroll(1, "units")
