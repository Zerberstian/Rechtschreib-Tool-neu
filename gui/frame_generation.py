
"""Builds the practice and statistics views for the spelling tool."""

from __future__ import annotations

import os
import re
import sys
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont
from typing import Any

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from program_logic import task_logic, word_export

try:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
except ImportError:
    Figure = None
    FigureCanvasTkAgg = None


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
    "correct": "#23865B",
    "correct_bg": "#183C30",
    "wrong": "#C84545",
    "wrong_bg": "#482729",
    "warning": "#D9A441",
    "white": "#FFFFFF",
    "black": "#17191E",
}

FONT_FAMILY = "Segoe UI"
FONT_BODY = (FONT_FAMILY, 10)
FONT_DESCRIPTION = (FONT_FAMILY, 12)
FONT_SMALL = (FONT_FAMILY, 8)
FONT_BUTTON = (FONT_FAMILY, 10, "bold")
FONT_SUBTITLE = (FONT_FAMILY, 12, "bold")
FONT_TITLE = (FONT_FAMILY, 20, "bold")


# ---------------------------------------------------------------------------
# Shared state
# ---------------------------------------------------------------------------

aufgaben_frame_dict: dict[int, "AufgabenFrame"] = {}
statistik_frame_list: list["StatistikFrame"] = []

# Tracks the pending "next question" timer so it can be cancelled if the user
# leaves the quiz (e.g. via "Abbrechen")
_pending_after_id: str | None = None
_pending_after_widget: tk.Misc | None = None


def cancel_pending_after() -> None:
    """Cancels a pending switch to the next task, if there is one."""
    global _pending_after_id, _pending_after_widget

    if _pending_after_id is not None and _pending_after_widget is not None:
        try:
            _pending_after_widget.after_cancel(_pending_after_id)
        except (tk.TclError, ValueError):
            pass

    _pending_after_id = None
    _pending_after_widget = None


def _style_button(
    button: tk.Button,
    *,
    background: str = COLORS["surface_alt"],
    foreground: str = COLORS["text"],
    active_background: str | None = None,
) -> None:
    """Gives classic Tkinter buttons a uniform look."""
    button.configure(
        font=FONT_BUTTON,
        bg=background,
        fg=foreground,
        activebackground=active_background or COLORS["border"],
        activeforeground=COLORS["text"],
        relief="flat",
        bd=0,
        padx=18,
        pady=12,
        cursor="hand2",
        highlightthickness=0,
        wraplength=760,
        justify="left",
    )


def _make_card(master: tk.Misc) -> tk.Frame:
    """Creates a uniform content card."""
    return tk.Frame(
        master,
        bg=COLORS["surface"],
        highlightbackground=COLORS["border"],
        highlightthickness=1,
        bd=0,
    )



def _make_label(
    master: tk.Misc,
    text: str,
    *,
    font: tuple[Any, ...] = FONT_BODY,
    color: str = COLORS["text"],
    **kwargs: Any,
) -> tk.Label:
    kwargs.setdefault("bg", COLORS["surface"])
    kwargs.setdefault("fg", color)
    kwargs.setdefault("anchor", "w")
    kwargs.setdefault("justify", "left")

    return tk.Label(
        master,
        text=text,
        font=font,
        **kwargs,
    )



def _safe_text(value: Any) -> str:
    """Makes sure text elements always receive a string."""
    return str(value) if value is not None else ""


# Catalogue texts mark bold parts with **...** (sometimes ***...***)
_BOLD_MARKUP = re.compile(r"\*{2,3}(.+?)\*{2,3}")


def _insert_formatted(widget: tk.Text, text: str, *tags: str) -> None:
    """Inserts text into a Text widget and renders **...** with the "bold" tag."""
    for index, part in enumerate(_BOLD_MARKUP.split(text)):
        widget.insert("end", part, (*tags, "bold") if index % 2 else tags)


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

class StatistikFrame:
    def __init__(
        self,
        master: tk.Misc,
        font: str,
        stats: tuple[list[str], list[str], list[str], str,
                     list[tuple[str, str, str, str, bool]]],
    ) -> None:
        self.master = master
        self.font = font
        self.stats = stats

        self.richtige = stats[0]
        self.falsche = stats[1]
        self.korrigierte = stats[2]
        self.gesamt_text = stats[3]
        self.wortliste = stats[4]

        # Only the first attempt per task counts
        self.anzahl = len(self.wortliste)
        self.anzahl_richtig = sum(1 for zeile in self.wortliste if zeile[4])
        self.anzahl_falsch = self.anzahl - self.anzahl_richtig
        self.prozent_richtig, self.prozent_falsch = task_logic.prozente(
            self.anzahl_richtig,
            self.anzahl,
        )

        self.frame = tk.Frame(master, bg=COLORS["background"])
        self.frame.grid_columnconfigure(0, weight=1)
        self.frame.grid_rowconfigure(1, weight=1)

        self._create_header()
        self._create_content()

    def _create_header(self) -> None:
        header = tk.Frame(self.frame, bg=COLORS["background"])
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 14))
        header.grid_columnconfigure(0, weight=1)

        _make_label(
            header,
            "Auswertung",
            font=FONT_TITLE,
            color=COLORS["text"],
            bg=COLORS["background"],
        ).grid(row=0, column=0, sticky="w")

        _make_label(
            header,
            "Dein Ergebnis und die Aufgaben, die du noch üben kannst.",
            font=FONT_BODY,
            color=COLORS["muted"],
            bg=COLORS["background"],
        ).grid(row=1, column=0, sticky="w", pady=(5, 0))

    def _create_content(self) -> None:
        content = tk.Frame(self.frame, bg=COLORS["background"])
        content.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 24))
        content.grid_columnconfigure(0, weight=3)
        content.grid_columnconfigure(1, weight=2)
        content.grid_rowconfigure(1, weight=1)

        self._create_summary(content)
        self._create_error_list(content)
        self._create_chart(content)
        self._create_export(content)

    def _create_summary(self, master: tk.Misc) -> None:
        summary = _make_card(master)
        summary.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(0, 16),
        )

        summary.grid_columnconfigure((0, 1, 2), weight=1)

        _make_label(
            summary,
            "Deine Ergebnisse",
            font=FONT_SUBTITLE,
        ).grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="w",
            padx=18,
            pady=(16, 12),
        )

        values = [
            (
                f"{self.anzahl_richtig} von {self.anzahl} richtig",
                f"{self.prozent_richtig} %",
                COLORS["correct"],
            ),
            (
                f"{self.anzahl_falsch} von {self.anzahl} falsch",
                f"{self.prozent_falsch} %",
                COLORS["wrong"],
            ),
            ("davon korrigiert", len(self.korrigierte), COLORS["warning"]),
        ]

        for column, (label, value, color) in enumerate(values):
            tile = tk.Frame(summary, bg=COLORS["surface_alt"])
            tile.grid(
                row=1,
                column=column,
                sticky="ew",
                padx=(18 if column == 0 else 6, 6 if column < 2 else 18),
                pady=(0, 16),
            )

            tk.Label(
                tile,
                text=str(value),
                font=(FONT_FAMILY, 15, "bold"),
                fg=color,
                bg=COLORS["surface_alt"],
            ).pack(anchor="center", pady=(12, 0))

            tk.Label(
                tile,
                text=label,
                font=FONT_SMALL,
                fg=COLORS["muted"],
                bg=COLORS["surface_alt"],
            ).pack(anchor="center", pady=(0, 12))

        _make_label(
            summary,
            self.gesamt_text,
            color=COLORS["muted"],
            wraplength=1300,
        ).grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="w",
            padx=18,
            pady=(0, 16),
        )

    def _create_error_list(self, master: tk.Misc) -> None:
        card = _make_card(master)
        card.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)

        _make_label(
            card,
            "Aufgaben zum Wiederholen",
            font=FONT_SUBTITLE,
        ).grid(row=0, column=0, sticky="w", padx=16, pady=16)

        text_frame = tk.Frame(card, bg=COLORS["surface"])
        text_frame.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))
        text_frame.grid_rowconfigure(0, weight=1)
        text_frame.grid_columnconfigure(0, weight=1)

        self.error_text = tk.Text(
            text_frame,
            font=FONT_BODY,
            bg=COLORS["surface_alt"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            selectbackground=COLORS["accent"],
            relief="flat",
            wrap="word",
            padx=12,
            pady=12,
            spacing1=3,
            spacing3=8,
            state="normal",
            cursor="arrow",
            takefocus=0,
        )

        # Answers must not be selectable or copyable,
        # results are handed in via the Word document
        self.error_text.bind("<Button-1>", lambda event: "break")
        self.error_text.bind("<B1-Motion>", lambda event: "break")

       
        scrollbar = tk.Canvas(
            text_frame,
            width=14,
            bg=COLORS["surface_alt"],
            highlightthickness=0,
            borderwidth=0,
        )

        def update_scrollbar(first, last):
            first = float(first)
            last = float(last)
            scrollbar.delete("thumb")

            height = scrollbar.winfo_height()
            if height <= 1 or (first <= 0 and last >= 1):
                return

            top = first * height
            bottom = min(height, max(top + 30, last * height))

            scrollbar.create_rectangle(
                3, top, 11, bottom,
                fill=COLORS["accent"],
                outline="",
                tags="thumb",
            )

        drag = {"offset": 0.0}

        def start_drag(event):
            # Grabbing the thumb keeps it under the pointer, a click beside it jumps there
            coords = scrollbar.coords("thumb")
            on_thumb = bool(coords) and coords[1] <= event.y <= coords[3]
            drag["offset"] = event.y - coords[1] if on_thumb else 0.0
            drag_to(event)

        def drag_to(event):
            height = scrollbar.winfo_height()
            if height > 0:
                self.error_text.yview_moveto(
                    max(0, min(1, (event.y - drag["offset"]) / height))
                )

        scrollbar.bind("<Button-1>", start_drag)
        scrollbar.bind("<B1-Motion>", drag_to)

        self.error_text.configure(yscrollcommand=update_scrollbar)

        self.error_text.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")


        self.error_text.tag_configure(
            "heading",
            foreground=COLORS["accent_hover"],
            font=(FONT_FAMILY, 11, "bold"),
        )
        self.error_text.tag_configure(
            "answer",
            foreground=COLORS["muted"],
        )
        self.error_text.tag_configure(
            "bold",
            font=(FONT_FAMILY, FONT_BODY[1], "bold"),
        )

        if not self.falsche:
            self.error_text.insert(
                "end",
                "Sehr gut! Es wurden keine falschen Antworten erfasst.\n",
                "heading",
            )
        else:
            for index, eintrag in enumerate(self.falsche, start=1):
                self.error_text.insert("end", f"Aufgabe {index}\n", "heading")
                _insert_formatted(self.error_text, f"{eintrag}\n")

        self.error_text.configure(state="disabled")

    def _create_chart(self, master: tk.Misc) -> None:
        card = _make_card(master)
        card.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)

        _make_label(
            card,
            "Verteilung",
            font=FONT_SUBTITLE,
        ).grid(row=0, column=0, sticky="w", padx=16, pady=16)

        if Figure is None or FigureCanvasTkAgg is None:
            _make_label(
                card,
                "Für das Diagramm wird matplotlib benötigt.",
                color=COLORS["muted"],
                wraplength=280,
            ).grid(row=1, column=0, sticky="nw", padx=16, pady=16)
            return

        fig = Figure(figsize=(4, 3.5), dpi=100, facecolor=COLORS["surface"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(COLORS["surface"])

        werte = [self.prozent_richtig, self.prozent_falsch]
        labels = ["Richtig", "Falsch"]
        farben = [
            COLORS["correct"],
            COLORS["wrong"],
        ]

        if sum(werte) == 0:
            ax.text(
                0.5,
                0.5,
                "Noch keine Ergebnisse",
                ha="center",
                va="center",
                color=COLORS["muted"],
                transform=ax.transAxes,
            )
            ax.set_axis_off()
        else:
            balken = ax.barh(labels, werte, color=farben, height=0.55)
            ax.bar_label(
                balken,
                labels=[f"{wert} %" for wert in werte],
                padding=4,
                color=COLORS["text"],
            )
            # Leave room on the right so the label still fits at 100 %
            ax.set_xlim(0, 118)
            ax.set_xticks([0, 25, 50, 75, 100])
            ax.xaxis.set_major_formatter(lambda wert, _: f"{wert:.0f} %")
            ax.tick_params(axis="x", colors=COLORS["muted"])
            ax.tick_params(axis="y", colors=COLORS["text"])
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color(COLORS["border"])
            ax.spines["bottom"].set_color(COLORS["border"])
            ax.set_xlim(left=0)
            ax.grid(axis="x", color=COLORS["border"], alpha=0.5)
            ax.set_axisbelow(True)

        fig.tight_layout()

        self.chart = FigureCanvasTkAgg(fig, master=card)
        self.chart.get_tk_widget().grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=10,
            pady=(0, 12),
        )

    def _create_export(self, master: tk.Misc) -> None:
        card = _make_card(master)
        card.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        card.grid_columnconfigure(1, weight=1)

        _make_label(
            card,
            "Ergebnis speichern",
            font=FONT_SUBTITLE,
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=18, pady=(16, 4))

        _make_label(
            card,
            "Trage deinen Namen ein und speichere die Auswertung mit der "
            "Wortliste als Word-Datei. Der Name wird nirgends gespeichert.",
            color=COLORS["muted"],
            wraplength=1000,
        ).grid(row=1, column=0, columnspan=3, sticky="w", padx=18, pady=(0, 12))

        _make_label(card, "Name").grid(
            row=2,
            column=0,
            sticky="w",
            padx=(18, 10),
            pady=(0, 16),
        )

        self.name_entry = tk.Entry(
            card,
            font=(FONT_FAMILY, 12),
            bg=COLORS["surface_alt"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
        )
        self.name_entry.grid(row=2, column=1, sticky="ew", ipady=8, pady=(0, 16))
        self.name_entry.bind("<Return>", lambda event: self._als_word_speichern())

        button = tk.Button(
            card,
            text="Als Word speichern",
            command=self._als_word_speichern,
        )
        _style_button(
            button,
            background=COLORS["accent"],
            foreground=COLORS["white"],
            active_background=COLORS["accent_hover"],
        )
        button.grid(row=2, column=2, sticky="e", padx=18, pady=(0, 16))

    def _als_word_speichern(self) -> None:
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning(
                "Name fehlt",
                "Bitte trage zuerst deinen Namen ein.",
                parent=self.frame,
            )
            self.name_entry.focus_set()
            return

        heute = date.today()
        # Strip characters Windows does not allow in file names
        name_fuer_datei = re.sub(r'[\\/:*?"<>|]', "", name).strip() or "Auswertung"

        pfad = filedialog.asksaveasfilename(
            parent=self.frame,
            title="Auswertung speichern",
            defaultextension=".docx",
            filetypes=[("Word-Dokument", "*.docx")],
            initialfile=f"Rechtschreibung_{name_fuer_datei}_{heute:%Y-%m-%d}.docx",
        )
        if not pfad:
            return

        try:
            word_export.speichern(pfad, name, heute, self.wortliste)
        except ImportError:
            messagebox.showerror(
                "Word-Export nicht möglich",
                "Für den Word-Export wird python-docx benötigt.",
                parent=self.frame,
            )
            return
        except OSError as error:
            messagebox.showerror(
                "Speichern fehlgeschlagen",
                "Die Datei konnte nicht gespeichert werden. "
                f"Ist sie vielleicht noch in Word geöffnet?\n\n{error}",
                parent=self.frame,
            )
            return

        messagebox.showinfo(
            "Gespeichert",
            f"Die Auswertung wurde gespeichert:\n{pfad}",
            parent=self.frame,
        )

    def stats_show(self) -> None:
        self.frame.grid(row=1, column=0, sticky="nsew")

    def stats_hide(self) -> None:
        self.frame.grid_forget()


# ---------------------------------------------------------------------------
# Single tasks
# ---------------------------------------------------------------------------

class AufgabenFrame:
    def __init__(self, uebung_id: str, master: tk.Misc, font: str) -> None:
        self.uebung_id = uebung_id
        self.master = master
        self.font = font
        self.aufgabe = task_logic.aufgaben_dict[self.uebung_id]
        self.frame_id = len(aufgaben_frame_dict)
        self.answered = False
        self.buttons: list[tk.Button] = []

        self.frame = tk.Frame(master, bg=COLORS["background"])
        self.frame.grid_columnconfigure(0, weight=1)
        self.frame.grid_rowconfigure(1, weight=1)

        self._create_header()

        # Scrollable area below the heading
        scroll_container = tk.Frame(self.frame, bg=COLORS["background"])
        scroll_container.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        scroll_container.grid_rowconfigure(0, weight=1)
        scroll_container.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            scroll_container,
            bg=COLORS["background"],
            highlightthickness=0,
            borderwidth=0,
        )

        
        scrollbar = tk.Canvas(
            scroll_container,
            width=14,
            bg=COLORS["surface_alt"],
            highlightthickness=0,
            borderwidth=0,
        )

        scrollbar_thumb = {"id": None, "start": 0.0, "end": 1.0}

        def update_scrollbar(first, last):
            first = float(first)
            last = float(last)
            scrollbar.delete("thumb")

            height = scrollbar.winfo_height()
            if height <= 1:
                return

            top = first * height
            bottom = max(top + 30, last * height)
            bottom = min(bottom, height)

            if first > 0 or last < 1:
                scrollbar_thumb["start"] = first
                scrollbar_thumb["end"] = last
                scrollbar_thumb["id"] = scrollbar.create_rectangle(
                    3, top, 11, bottom,
                    fill=COLORS["accent"],
                    outline="",
                    tags="thumb",
                )

        def scroll_to_position(event):
            height = scrollbar.winfo_height()
            if height > 0:
                scrollbar.yview_moveto(event.y / height)
                self.canvas.yview_moveto(event.y / height)

        def start_scroll_drag(event):
            scrollbar.scan_mark(event.x, event.y)

        def drag_scroll(event):
            scrollbar.scan_dragto(event.x, event.y, gain=1)
            height = scrollbar.winfo_height()
            if height > 0:
                thumb = scrollbar.find_withtag("thumb")
                if thumb:
                    coords = scrollbar.coords(thumb[0])
                    if coords and height > 0:
                        self.canvas.yview_moveto(
                            max(0, min(1, coords[1] / height))
                        )

        scrollbar.bind("<Button-1>", scroll_to_position)
        scrollbar.bind("<B1-Motion>", drag_scroll)

        self.canvas.configure(yscrollcommand=update_scrollbar)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")


        self.content_frame = tk.Frame(
            self.canvas,
            bg=COLORS["background"],
        )
        # Cards take the visible width instead of growing past it
        self.content_frame.grid_columnconfigure(0, weight=1)

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.content_frame,
            anchor="nw",
        )

        self.content_frame.bind(
            "<Configure>",
            lambda event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            ),
        )

        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.canvas_window,
                width=event.width,
            ),
        )

        # Mouse wheel scrolling on Windows
        self.canvas.bind_all(
            "<MouseWheel>",
            lambda event: self.canvas.yview_scroll(
                -1 * (event.delta // 120),
                "units",
            ),
        )

        self._create_question_card()
        self._create_answer_buttons()

        aufgaben_frame_dict[self.frame_id] = self

    def _create_header(self) -> None:
        header = tk.Frame(self.frame, bg=COLORS["background"])
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 14))
        header.grid_columnconfigure(0, weight=1)

        total = len(task_logic.zu_loesende_aufgaben_list)
        current = min(self.frame_id + 1, total) if total else 0

        tk.Label(
            header,
            text=f"Übung {self.uebung_id}",
            font=FONT_TITLE,
            fg=COLORS["text"],
            bg=COLORS["background"],
        ).grid(row=0, column=0, sticky="w")

        tk.Label(
            header,
            text=f"Aufgabe {current} von {total}",
            font=FONT_BODY,
            fg=COLORS["muted"],
            bg=COLORS["background"],
        ).grid(row=0, column=1, sticky="e")

        progress = ttk.Progressbar(
            header,
            orient="horizontal",
            mode="determinate",
            maximum=max(total, 1),
            value=current,
        )
        progress.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 0))

    def _create_question_card(self) -> None:
        card = _make_card(self.content_frame)
        card.grid(row=0, column=0, sticky="new", padx=24, pady=(0, 10))
        card.grid_columnconfigure(0, weight=1)

        _make_label(
            card,
            "Aufgabenstellung",
            font=FONT_SUBTITLE,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(18, 10))

        aufgabenbeschreibung = _safe_text(self.aufgabe.aufgabenbeschreibung)
        uebungs_beschreibung = _safe_text(self.aufgabe.uebungs_beschreibung)

        # Subfield explanation small on top, the actual task large below.
        # A Text widget instead of a Label so **...** can be shown in bold.
        # Like the former Label with wraplength=1000 it asks for the width of
        # its longest line, at most 1000 px (measured bold to be safe).
        body_font = tkfont.Font(font=FONT_DESCRIPTION)
        bold_font = tkfont.Font(font=(*FONT_DESCRIPTION, "bold"))
        plain_text = _BOLD_MARKUP.sub(r"\1", aufgabenbeschreibung.strip())
        longest_line = max(
            (bold_font.measure(line) for line in plain_text.splitlines()),
            default=0,
        )

        description = tk.Text(
            card,
            font=FONT_DESCRIPTION,
            fg=COLORS["muted"],
            bg=COLORS["surface"],
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=0,
            pady=0,
            wrap="word",
            cursor="arrow",
            takefocus=0,
            height=1,
            width=min(1000, longest_line) // body_font.measure("0") + 1,
        )
        description.tag_configure("bold", font=(*FONT_DESCRIPTION, "bold"))
        _insert_formatted(description, aufgabenbeschreibung.strip())
        description.configure(state="disabled")
        description.bind("<Button-1>", lambda event: "break")
        description.bind("<B1-Motion>", lambda event: "break")

        def fit_height(event: tk.Event) -> None:
            lines = description.count("1.0", "end", "displaylines") or (0,)
            description.configure(height=max(1, lines[0]))

        description.bind("<Configure>", fit_height)
        description.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 14))

        if uebungs_beschreibung:
            detail = tk.Label(
                card,
                text=uebungs_beschreibung,
                font=(FONT_FAMILY, 20, "bold"),
                fg=COLORS["text"],
                bg=COLORS["surface"],
                justify="left",
                anchor="w",
                wraplength=1300,
            )
            detail.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 18))
            # Wrap at the card width (minus padx and border), so long
            # sentences are not cut off in small windows
            card.bind(
                "<Configure>",
                lambda event: detail.configure(wraplength=max(1, event.width - 42)),
                add="+",
            )
        else:
            card.grid_rowconfigure(2, minsize=12)

    def _create_answer_buttons(self) -> None:
        answers_card = _make_card(self.content_frame)
        answers_card.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 16))
        answers_card.grid_columnconfigure(0, weight=1)

        _make_label(
            answers_card,
            "Wähle eine Antwort",
            font=FONT_SUBTITLE,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(18, 12))

        # Special tasks (word split into letters, sentence split into words) are laid out
        # side by side so they still read as one word or sentence
        speziell = self.aufgabe.speziell != "Nicht Speziell"
        if speziell:
            button_frame = tk.Frame(answers_card, bg=COLORS["surface"])
            button_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 18))
            abstand = 4 if self.aufgabe.speziell == "Speziell Wort" else 10
            button_frame.bind(
                "<Configure>",
                lambda event: self._buttons_umbrechen(
                    button_frame,
                    event.width,
                    abstand,
                ),
            )

        for index, antwort in enumerate(self.aufgabe.moeglichkeiten, start=1):
            button = tk.Button(
                button_frame if speziell else answers_card,
                text=antwort if speziell else f"{index}.  {antwort}",
                anchor="w",
                justify="left",
                command=lambda answer_index=index: self.button_click(
                    answer_index,
                    self.aufgabe,
                    self.frame_id,
                ),
            )
            _style_button(button)

            if speziell:
                button.configure(
                    font=(FONT_FAMILY, 16, "bold"),
                    padx=10,
                    pady=6,
                )
            else:
                button.configure(
                    wraplength=1300,
                    padx=12,
                    pady=7,
                )

                button.grid(
                    row=index,
                    column=0,
                    sticky="ew",
                    padx=20,
                    pady=(0, 8 if index < len(self.aufgabe.moeglichkeiten) else 18),
                )

            button.bind(
                "<Enter>",
                lambda event, b=button: self._on_button_hover(b, True),
            )
            button.bind(
                "<Leave>",
                lambda event, b=button: self._on_button_hover(b, False),
            )
            self.buttons.append(button)

    def _buttons_umbrechen(self, frame: tk.Frame, breite: int, abstand: int) -> None:
        """Lays the buttons out like running text and wraps when out of space."""
        x = y = zeilenhoehe = 0
        for button in self.buttons:
            button_breite = button.winfo_reqwidth()
            if x and x + button_breite > breite:
                x = 0
                y += zeilenhoehe + abstand
            button.place(x=x, y=y)
            x += button_breite + abstand
            zeilenhoehe = max(zeilenhoehe, button.winfo_reqheight())
        frame.configure(height=y + zeilenhoehe)

    @staticmethod
    def _on_button_hover(button: tk.Button, hovered: bool) -> None:
        try:
            if str(button["state"]) == "disabled":
                return
            button.configure(
                bg=COLORS["accent_hover"] if hovered else COLORS["surface_alt"],
                fg=COLORS["white"] if hovered else COLORS["text"],
            )
        except tk.TclError:
            pass

    def button_click(
        self,
        x: int,
        aufgabe: Any,
        frame_id: int,
    ) -> None:
        """Checks the answer and shows the feedback."""
        global _pending_after_id, _pending_after_widget

        if self.answered:
            return

        self.answered = True
        richtig = task_logic.antwort_check(x, aufgabe, frame_id)

        for index, button in enumerate(self.buttons, start=1):
            if index == aufgabe.korrekt:
                button.configure(
                    bg=COLORS["correct"],
                    fg=COLORS["white"],
                    activebackground=COLORS["correct"],
                    disabledforeground=COLORS["white"],
                    state="disabled",
                )
            elif index == x and not richtig:
                button.configure(
                    bg=COLORS["wrong"],
                    fg=COLORS["white"],
                    activebackground=COLORS["wrong"],
                    disabledforeground=COLORS["white"],
                    state="disabled",
                )
            else:
                button.configure(
                    bg=COLORS["surface_alt"],
                    fg=COLORS["muted"],
                    disabledforeground=COLORS["muted"],
                    state="disabled",
                )

        feedback_text = (
            "Richtig! Gut gemacht."
            if richtig and not aufgabe.get_wiederholt()
            else (
                "Richtig korrigiert!"
                if richtig
                else "Leider falsch. Die richtige Antwort ist markiert."
            )
        )
        feedback_color = COLORS["correct"] if richtig else COLORS["wrong"]

        feedback = tk.Label(
            self.frame,
            text=feedback_text,
            font=FONT_SUBTITLE,
            fg=feedback_color,
            bg=COLORS["background"],
            anchor="w",
        )
        feedback.grid(row=3, column=0, sticky="ew", padx=28, pady=(0, 18))

        cancel_pending_after()
        _pending_after_widget = self.frame
        _pending_after_id = self.frame.after(1400, self.warten)

    def warten(self) -> None:
        """Shows the next task or the statistics."""
        global _pending_after_id, _pending_after_widget

        _pending_after_id = None
        _pending_after_widget = None

        self.frame.grid_forget()
        aufgaben_frame_generation(self.master, self.font)


# ---------------------------------------------------------------------------
# Public functions for the main GUI
# ---------------------------------------------------------------------------

def aufgaben_frame_generation(master: tk.Misc, font: str) -> None:
    """Creates the next task, or the statistics once all tasks are done."""
    if len(aufgaben_frame_dict) >= len(task_logic.zu_loesende_aufgaben_list):
        reset()
        statistik_frame_generation(master, font)
        return

    uebung_id = task_logic.zu_loesende_aufgaben_list[len(aufgaben_frame_dict)]

    frame = AufgabenFrame(uebung_id, master, font)
    frame.frame.grid(row=1, column=0, sticky="nsew")


def statistik_frame_generation(master: tk.Misc, font: str) -> None:
    """Creates the statistics view and resets the task logic."""
    stats = task_logic.statistik_ausgeben()
    frame = StatistikFrame(master, font, stats)
    statistik_frame_list.append(frame)
    frame.stats_show()

    task_logic.resetting()


def reset() -> None:
    """Resets the list of task frames."""
    cancel_pending_after()
    aufgaben_frame_dict.clear()
