
"""Erzeugt Übungs- und Statistikansichten für das Rechtschreibtool."""

from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import ttk
from typing import Any

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from program_logic import task_logic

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
FONT_SMALL = (FONT_FAMILY, 8)
FONT_BUTTON = (FONT_FAMILY, 10, "bold")
FONT_SUBTITLE = (FONT_FAMILY, 12, "bold")
FONT_TITLE = (FONT_FAMILY, 20, "bold")


# ---------------------------------------------------------------------------
# Gemeinsamer Zustand
# ---------------------------------------------------------------------------

aufgaben_frame_dict: dict[int, "AufgabenFrame"] = {}
statistik_frame_list: list["StatistikFrame"] = []

# Tracks the pending "next question" timer so it can be cancelled if the user
# leaves the quiz (e.g. via "Abbrechen")
_pending_after_id: str | None = None
_pending_after_widget: tk.Misc | None = None


def cancel_pending_after() -> None:
    """Bricht eine eventuell geplante Weiterleitung zur nächsten Aufgabe ab."""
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
    """Vereinheitlicht das Aussehen klassischer Tkinter-Buttons."""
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
    """Erzeugt eine einheitliche Inhaltskarte."""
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
    """Stellt sicher, dass Textelemente immer einen String erhalten."""
    return str(value) if value is not None else ""


# ---------------------------------------------------------------------------
# Statistik
# ---------------------------------------------------------------------------

class StatistikFrame:
    def __init__(
        self,
        master: tk.Misc,
        font: str,
        stats: tuple[list[str], list[str], list[str], str],
    ) -> None:
        self.master = master
        self.font = font
        self.stats = stats

        self.richtige = stats[0]
        self.falsche = stats[1]
        self.korrigierte = stats[2]
        self.gesamt_text = stats[3]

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
            ("Richtig", len(self.richtige), COLORS["correct"]),
            ("Falsch", len(self.falsche), COLORS["wrong"]),
            ("Korrigiert", len(self.korrigierte), COLORS["warning"]),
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
        )

       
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

        def scroll_to_position(event):
            height = scrollbar.winfo_height()
            if height > 0:
                self.error_text.yview_moveto(
                    max(0, min(1, event.y / height))
                )

        scrollbar.bind("<Button-1>", scroll_to_position)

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

        if not self.falsche:
            self.error_text.insert(
                "end",
                "Sehr gut! Es wurden keine falschen Antworten erfasst.\n",
                "heading",
            )
        else:
            for index, eintrag in enumerate(self.falsche, start=1):
                self.error_text.insert("end", f"Aufgabe {index}\n", "heading")
                self.error_text.insert("end", f"{eintrag}\n")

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

        richtige = len(self.richtige)
        falsche = len(self.falsche)
        korrigierte = len(self.korrigierte)

        fig = Figure(figsize=(4, 3.5), dpi=100, facecolor=COLORS["surface"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(COLORS["surface"])

        werte = [richtige, korrigierte, falsche]
        labels = ["Richtig", "Korrigiert", "Falsch"]
        farben = [
            COLORS["correct"],
            COLORS["warning"],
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
            ax.barh(labels, werte, color=farben, height=0.55)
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

    def stats_show(self) -> None:
        self.frame.grid(row=1, column=0, sticky="nsew")

    def stats_hide(self) -> None:
        self.frame.grid_forget()


# ---------------------------------------------------------------------------
# Einzelne Aufgaben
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

        # Scrollbarer Bereich unterhalb der Überschrift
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

        # Mausrad-Scrollen unter Windows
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
            text="Übung",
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

        description = tk.Label(
            card,
            text=aufgabenbeschreibung,
            font=(FONT_FAMILY, 17, "bold"),
            fg=COLORS["text"],
            bg=COLORS["surface"],
            justify="left",
            anchor="w",
            wraplength=1300,
        )
        description.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))

        if uebungs_beschreibung:
            detail = tk.Label(
                card,
                text=uebungs_beschreibung,
                font=FONT_BODY,
                fg=COLORS["muted"],
                bg=COLORS["surface"],
                justify="left",
                anchor="w",
                wraplength=1000,
            )
            detail.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 18))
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

        for index, antwort in enumerate(self.aufgabe.moeglichkeiten, start=1):
            button = tk.Button(
                answers_card,
                text=f"{index}.  {antwort}",
                anchor="w",
                justify="left",
                command=lambda answer_index=index: self.button_click(
                    answer_index,
                    self.aufgabe,
                    self.frame_id,
                ),
            )
            _style_button(button)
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
        """Wertet die Antwort aus und zeigt die Rückmeldung."""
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
        """Zeigt die nächste Aufgabe oder die Statistik an."""
        global _pending_after_id, _pending_after_widget

        _pending_after_id = None
        _pending_after_widget = None

        self.frame.grid_forget()
        aufgaben_frame_generation(self.master, self.font)


# ---------------------------------------------------------------------------
# Öffentliche Funktionen für die Haupt-GUI
# ---------------------------------------------------------------------------

def aufgaben_frame_generation(master: tk.Misc, font: str) -> None:
    """Erstellt die nächste Aufgabe oder nach Abschluss die Statistik."""
    if len(aufgaben_frame_dict) >= len(task_logic.zu_loesende_aufgaben_list):
        reset()
        statistik_frame_generation(master, font)
        return

    uebung_id = task_logic.zu_loesende_aufgaben_list[len(aufgaben_frame_dict)]

    frame = AufgabenFrame(uebung_id, master, font)
    frame.frame.grid(row=1, column=0, sticky="nsew")


def statistik_frame_generation(master: tk.Misc, font: str) -> None:
    """Erstellt die Statistikansicht und setzt die Aufgabenlogik zurück."""
    stats = task_logic.statistik_ausgeben()
    frame = StatistikFrame(master, font, stats)
    statistik_frame_list.append(frame)
    frame.stats_show()

    task_logic.resetting()


def reset() -> None:
    """Setzt die Liste der Aufgabenframes zurück."""
    cancel_pending_after()
    aufgaben_frame_dict.clear()
