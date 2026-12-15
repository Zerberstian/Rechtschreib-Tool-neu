import os
import random
import sys
import tkinter as tk

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from program_logic import *

aufgaben_dict: dict[str, "Aufgabe"] = {} # Contains "Uebung_id"s to load exercises
ausgewaehlte_aufgaben: list[str] = []
zu_loesende_aufgaben_list: list[str] = []
falsche_antwort_dict: dict[str, "FalscheAntwort"] = {}
falsch_beantwortet: list[str] = []
richtig_beantwortet: list[str] = []
korrigiert_beantwortet: list[str] = []

class Aufgabe:
    def __init__(self, uebung_id: str) -> None:
        self.__wiederholt = False
        self.uebung_id = uebung_id
        aufgabe = json_loader.get_task_by_id(uebung_id)
        if aufgabe is None:
            raise ValueError(f"Aufgabe mit ID '{uebung_id}' nicht gefunden.")
        self.moeglichkeiten = aufgabe.answer_options
        self.korrekt = aufgabe.correct_answer
        self.infotext = aufgabe.information_text
        self.uebungs_beschreibung = aufgabe.task_description
        self.speziell = self.speziell_check()
        self.aufgabenbeschreibung = self.beschreibung()
        if self.speziell == "Speziell Satz":
            self.moeglichkeiten = self.moeglichkeiten.copy()[0].split()
        elif self.speziell == "Speziell Wort":
            self.moeglichkeiten = list(self.moeglichkeiten.copy()[0])
        aufgaben_dict[self.uebung_id] = self

    def beschreibung(self) -> str:
        gekuerzte_uebung_id: str = self.uebung_id.rsplit(".", 1)[0]
        return json_loader.get_task_description(gekuerzte_uebung_id)

    def speziell_check(self) -> str:
        gekuerzte_uebung_id = self.uebung_id.rsplit(".", 1)[0]
        speziell = json_loader.get_special_status(gekuerzte_uebung_id)
        if not speziell:
            return "Nicht Speziell"
        if len(self.moeglichkeiten[0].split()) == 1:
            return "Speziell Wort"
        else:
            return "Speziell Satz"

    def set_wiederholt(self) -> None:
        if not self.__wiederholt:
            self.__wiederholt = True
        else:
            self.__wiederholt = False

    def reset_wiederholt(self) -> None:
        self.__wiederholt = False

    def get_wiederholt(self) -> bool:
        return self.__wiederholt

class FalscheAntwort:
    def __init__(self,
                 uebung_id: str,
                 antwort: str,
                 korrekte_antwort: str,
                 wiederholt: bool) -> None:
        self.__wiederholt = wiederholt
        if not self.__wiederholt:
            self.uebung_id = uebung_id
        else:
            self.uebung_id = uebung_id + "+"
        self.antwort = antwort
        self.korrekte_antwort = korrekte_antwort

        falsche_antwort_dict[self.uebung_id] = self

    def get_wiederholt(self) -> bool:
        return self.__wiederholt
    
# Randomly picks exercises from chosen "Teilgebiet" until limit is reached
def aufgaben_picken(limit: int) -> bool:
    if not ausgewaehlte_aufgaben:
        print("Sie haben nichts ausgewählt!")
        return False
    verfuegbar = len(set(ausgewaehlte_aufgaben))
    x = 0
    while x < limit:
        if len(zu_loesende_aufgaben_list) >= verfuegbar:
            print("Alle Verfügbaren Aufgaben geladen.")
            break
        uebung_id = random.choice(ausgewaehlte_aufgaben)
        if uebung_id not in zu_loesende_aufgaben_list:
            zu_loesende_aufgaben_list.append(uebung_id)
            print(zu_loesende_aufgaben_list[-1])
            x += 1
    return True

def moeglichkeiten_listen(aufgabe: Aufgabe) -> None:
    for _, entry in enumerate(aufgabe.moeglichkeiten):
        print(entry)

def int_input() -> int:
    while True:
        try :
            antwort = input("Schreiben Sie die Zahl der richtigen Antwort.")
            return int(antwort)
        except ValueError:
            print("Die Antwort ist nicht gültig!")

def antwort_check(antwort: int, aufgabe: Aufgabe, index: int) -> bool:
    if aufgabe.get_wiederholt():
        if antwort == aufgabe.korrekt:
            print("\nDie Antwort wurde korrigiert.")
            korrigierte_merken(aufgabe)
            return True
        else:
            print("\nDie Antwort ist falsch.")
            falsch_merken(index, aufgabe, antwort)
            return False
    else:
        if antwort == aufgabe.korrekt:
            print("\nDie Antwort ist richtig.")
            richtig_merken(aufgabe)
            return True
        else:
            print("\nDie Antwort ist falsch.")
            falsch_merken(index, aufgabe, antwort)
            return False

def korrigierte_merken(aufgabe: Aufgabe) -> None:
    korrigiert_beantwortet.append(aufgabe.uebung_id)

def richtig_merken(aufgabe: Aufgabe) -> None:
    richtig_beantwortet.append(aufgabe.uebung_id)

def antwort_finden(aufgabe: Aufgabe, antwort: int) -> str:
    try:
        return aufgabe.moeglichkeiten[antwort-1]
    except IndexError:
        return "Antwort außerhalb des gültigen Mengenbereiches."

def falsch_merken(index: int, aufgabe: Aufgabe, antwort: int) -> None:
    FalscheAntwort(aufgabe.uebung_id,
                   antwort_finden(aufgabe,antwort),
                   aufgabe.moeglichkeiten[(aufgabe.korrekt-1)],
                   aufgabe.get_wiederholt())
    if aufgabe.uebung_id not in falsch_beantwortet:
        aufgabe.set_wiederholt()
        falsch_beantwortet.append(aufgabe.uebung_id)
        falsch_beantwortet_einfuegen(index, aufgabe.uebung_id)

# Inserts exercises that were  answered wrong at a random spot in "aufgaben_liste"
def falsch_beantwortet_einfuegen(index: int, aufgabe: str) -> None:
    try:
        random_index = random.randint(index + 3, len(zu_loesende_aufgaben_list))
        zu_loesende_aufgaben_list.insert(random_index, aufgabe)
    except ValueError:
        print("Der Index ist nicht gefunden!")

def aufgabe_bearbeiten_konsole(index: int, aufgabe: Aufgabe) -> None:
    if aufgabe.get_wiederholt():
        print("WIEDERHOLUNG_________!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!! deutlich genug?")
    print(aufgabe.aufgabenbeschreibung, '\n')
    print(aufgabe.uebungs_beschreibung, "\n")
    moeglichkeiten_listen(aufgabe)
    antwort = int_input()
    antwort_check(antwort, aufgabe, index)

def aufgaben_objekte_erstellen() -> None:
    for eintrag in json_loader.list_all_tasks():
        Aufgabe(eintrag)

def list_aktive_aufgaben() -> None:
    # Delayed import to avoid circular import at module load.
    # get_active() needs GUI.BereichCheckbox,
    # but GUI.BereichCheckbox needs aufgaben_logik
    from gui.field_checkbox import get_active

    # get_active() now returns Teilgebiet ids, so resolve tasks by id
    for eintrag in json_loader.list_tasks_by_subfield(get_active()):
        ausgewaehlte_aufgaben.append(eintrag)

def aufgaben_initialisieren(aufgaben_limit: int) -> None:
    list_aktive_aufgaben()
    if aufgaben_picken(aufgaben_limit):
        return

def aufgaben_anfangen_konsole() -> None:
    for index, aufgabe in enumerate(zu_loesende_aufgaben_list):
        print(aufgabe)
        aufgabe_bearbeiten_konsole(index, aufgaben_dict[aufgabe])

def statistik_ausgeben() -> tuple[list[str], list[str], list[str], str,
                                  list[tuple[str, str, str, str, bool]]]:
    """
    stats_der_richtigen()
    stats_der_falschen()
    stats_der_korrigierten()
    stats_gesamt()
    stats_wortliste()
    resetting()
    """
    return (stats_der_richtigen(),
            stats_der_falschen(),
            stats_der_korrigierten(),
            stats_gesamt(),
            stats_wortliste())
            #,resetting())

# Percent right and wrong, always adding up to 100
def prozente(richtig: int, gesamt: int) -> tuple[int, int]:
    if not gesamt:
        return 0, 0
    prozent_richtig = round(richtig * 100 / gesamt)
    return prozent_richtig, 100 - prozent_richtig

# Only the first attempt counts, repeated tasks are not counted twice
def stats_gesamt() -> str:
    gesamt = len(richtig_beantwortet) + len(falsch_beantwortet)
    prozent_richtig, prozent_falsch = prozente(len(richtig_beantwortet), gesamt)
    return (f"Von {gesamt} Aufgaben hast du {len(richtig_beantwortet)} richtig "
            f"({prozent_richtig} %) und {len(falsch_beantwortet)} falsch "
            f"({prozent_falsch} %) beantwortet. Davon hast du "
            f"{len(korrigiert_beantwortet)} in der Wiederholung korrigiert.")

# One row per task: (id, task, correct answer, first answer, correct?)
def stats_wortliste() -> list[tuple[str, str, str, str, bool]]:
    wortliste: list[tuple[str, str, str, str, bool]] = []
    for uebung_id in dict.fromkeys(zu_loesende_aufgaben_list):
        aufgabe = aufgaben_dict[uebung_id]
        korrekte_antwort = aufgabe.moeglichkeiten[aufgabe.korrekt - 1]
        if uebung_id in falsche_antwort_dict:
            antwort = falsche_antwort_dict[uebung_id].antwort
            richtig = False
        elif uebung_id in richtig_beantwortet:
            antwort = korrekte_antwort
            richtig = True
        else:
            continue
        wortliste.append((uebung_id, aufgabe.uebungs_beschreibung,
                          korrekte_antwort, antwort, richtig))
    return wortliste

def stats_der_richtigen() -> list[str]:
    antworten_liste: list[str] = []
    print(len(richtig_beantwortet), " Richtige Antworten")
    for antwort in richtig_beantwortet:
        antworten_liste.append(antwort)
    return antworten_liste

def stats_der_falschen() -> list[str]:
    antworten_liste: list[str] = []
    print(len(falsch_beantwortet), " Falsche Antworten")
    for antwort in falsche_antwort_dict:
        antwort_stripped = antwort.strip("+")
        print(antwort_stripped)
        string_antwort = (f"{antwort_stripped}\n"
                          f"{aufgaben_dict[antwort_stripped].aufgabenbeschreibung}\n"
                          f"{aufgaben_dict[antwort_stripped].uebungs_beschreibung}\n"
                          f"Die richtige Antwort ist: "
                          f"{falsche_antwort_dict[antwort].korrekte_antwort}\n"
                          f"Du hast: {falsche_antwort_dict[antwort].antwort} ausgewählt\n\n")
        #print(string_antwort)
        antworten_liste.append(string_antwort)
    return antworten_liste

def stats_der_korrigierten() -> list[str]:
    antworten_liste: list[str] = []
    print(len(korrigiert_beantwortet), "Korrigiert")
    for antwort in korrigiert_beantwortet:
        #print(antwort)
        antworten_liste.append(antwort)
    return antworten_liste

def button_start() -> None:
    aufgaben_initialisieren(5)
    aufgaben_anfangen_konsole()
    statistik_ausgeben()

# Clears all dictionaries

def resetting() -> None:
    for eintrag in aufgaben_dict:
        aufgaben_dict[eintrag].reset_wiederholt()
    ausgewaehlte_aufgaben.clear()
    zu_loesende_aufgaben_list.clear()
    falsch_beantwortet.clear()
    richtig_beantwortet.clear()
    korrigiert_beantwortet.clear()
    falsche_antwort_dict.clear()


if __name__ == "__main__":
    root: tk.Tk = tk.Tk()
    #BereichCheckbox(root).create("#ffffff")
    start = tk.Button(root, text="Start", command=button_start)
    start.pack()
    root.mainloop()