"""Saves the results of a practice round as a Word document."""

import os
from datetime import date

from program_logic.json_loader import json_loader
from program_logic.path import Path
from program_logic.task_logic import prozente

SRH_ORANGE = "E0470A"
FEHLER_FARBE = "C00000"
SCHRIFT = "Arial"
LOGO = os.path.join(Path().base_dir(), "assets", "srhIcon2.png")


def speichern(pfad: str,
              name: str,
              datum: date,
              wortliste: list[tuple[str, str, str, str, bool]]) -> None:
    # Imported here so python-docx does not slow down program start
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    anzahl = len(wortliste)
    anzahl_richtig = sum(1 for zeile in wortliste if zeile[4])
    prozent_richtig, prozent_falsch = prozente(anzahl_richtig, anzahl)
    bereiche = json_loader.list_subfield_titles(
        [zeile[0].rsplit(".", 1)[0] for zeile in wortliste])

    dokument = Document()

    # A4 instead of the template's US Letter
    seite = dokument.sections[0]
    seite.page_width, seite.page_height = Cm(21), Cm(29.7)
    for rand in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(seite, rand, Cm(2.5))

    for stil_name in ("Normal", "Heading 1", "Heading 2"):
        stil = dokument.styles[stil_name]
        stil.font.name = SCHRIFT
        # Theme fonts in the template would otherwise win over the font name
        schriften = stil.element.rPr.rFonts
        for attribut in [a for a in schriften.attrib if a.endswith("Theme")]:
            del schriften.attrib[attribut]
        if stil_name != "Normal":
            stil.font.color.rgb = RGBColor.from_string(SRH_ORANGE)
    dokument.styles["Normal"].font.size = Pt(11)

    if os.path.isfile(LOGO):
        kopfzeile = seite.header.paragraphs[0]
        kopfzeile.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        kopfzeile.add_run().add_picture(LOGO, height=Cm(1.3))

    dokument.add_heading("Auswertung Rechtschreibtool", level=1)
    for beschriftung, wert in (("Name", name), ("Datum", f"{datum:%d.%m.%Y}")):
        absatz = dokument.add_paragraph()
        absatz.add_run(f"{beschriftung}: ").bold = True
        absatz.add_run(wert)

    # One per line because some titles contain commas themselves
    dokument.add_paragraph().add_run("Übungsbereiche:").bold = True
    for bereich in bereiche:
        dokument.add_paragraph(bereich, style="List Bullet")

    for beschriftung, wert in (
            ("Richtig", f"{anzahl_richtig} von {anzahl} ({prozent_richtig} %)"),
            ("Fehler", f"{anzahl - anzahl_richtig} von {anzahl} ({prozent_falsch} %)")):
        absatz = dokument.add_paragraph()
        absatz.add_run(f"{beschriftung}: ").bold = True
        absatz.add_run(wert)

    dokument.add_heading("Wortliste", level=2)
    tabelle = dokument.add_table(rows=1, cols=4)
    tabelle.style = "Table Grid"

    # Header row in SRH orange with white text
    for zelle, text in zip(tabelle.rows[0].cells,
                           ("Nr.", "Aufgabe", "Richtige Antwort", "Gegebene Antwort")):
        run = zelle.paragraphs[0].add_run(text)
        run.bold = True
        run.font.color.rgb = RGBColor.from_string("FFFFFF")
        schattierung = OxmlElement("w:shd")
        schattierung.set(qn("w:val"), "clear")
        schattierung.set(qn("w:color"), "auto")
        schattierung.set(qn("w:fill"), SRH_ORANGE)
        zelle._tc.get_or_add_tcPr().append(schattierung)

    # Wrong answers: task and given answer in bold red
    for nummer, (_, aufgabe, korrekt, antwort, richtig) in enumerate(wortliste, start=1):
        zellen = tabelle.add_row().cells
        for spalte, text in enumerate((str(nummer), aufgabe, korrekt, antwort)):
            run = zellen[spalte].paragraphs[0].add_run(text)
            if not richtig and spalte in (1, 3):
                run.bold = True
                run.font.color.rgb = RGBColor.from_string(FEHLER_FARBE)

    # Narrow number column, wide task column so sentences do not wrap needlessly
    for zeile in tabelle.rows:
        for zelle, breite in zip(zeile.cells, (1.2, 7.0, 3.9, 3.9)):
            zelle.width = Cm(breite)

    dokument.save(pfad)
