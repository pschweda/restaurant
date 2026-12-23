"""Startet eine Uebungssimulation: eigene Lieferanten gegen die Kurs-Bots.

    python spiel_lokal.py                      # mit mein_lieferant.py
    python spiel_lokal.py mein_lieferant.py    # mit deiner Datei
    python spiel_lokal.py mein_lieferant.py --tage 50 --seed 3
    python spiel_lokal.py mein_lieferant.py --kein-browser
    python spiel_lokal.py ../mein_lieferant.py ../mein_lieferant_radius.py
    python spiel_lokal.py ../mein_lieferant.py ../mein_lieferant_radius.py --bots=

Druckt die Gewinntabelle und schreibt replay.html: Dort siehst du alle
Lieferanten Minute fuer Minute durch die Stadt fahren. Die Datei oeffnet
sich von selbst im Browser (ausser mit --kein-browser).
"""

import os
import sys
import webbrowser
from pathlib import Path

from lieferspiel.lauf import hauptprogramm

ANSICHT = "replay.html"


def main():
    argumente = sys.argv[1:]
    # Alle Dateipfade vor den Optionen sind eigene Lieferanten.
    dateien = []
    while argumente and not argumente[0].startswith("-"):
        dateien.append(argumente.pop(0))

    # Ohne Dateipfad wie bisher den Hauptlieferanten verwenden; im Repository
    # liegt er eine Ebene oberhalb des Übungspakets.
    # Direkt angegebene --submission-Optionen ebenfalls akzeptieren.
    explizite_submissionen = sum(
        a == "--submission" or a.startswith("--submission=") for a in argumente
    )
    if not dateien and not explizite_submissionen:
        datei = Path("mein_lieferant.py")
        if not datei.is_file():
            datei = Path(__file__).resolve().parent.parent / datei
        dateien = [str(datei)]
    browser = "--kein-browser" not in argumente
    argumente = [a for a in argumente if a != "--kein-browser"]

    # Pro Datei ein eigenes --submission-Argument. Bei mehreren Dateien
    # vergibt die Engine eindeutige Namen anhand der Dateinamen.
    submissionen = []
    for datei in dateien:
        submissionen.extend(["--submission", datei])
    if len(dateien) + explizite_submissionen == 1:
        submissionen.extend(["--name", "Du"])

    status = hauptprogramm([*submissionen,
                            "--ansicht", ANSICHT, "--replay-tage", "alle",
                            *argumente])
    if status == 0:
        pfad = os.path.abspath(ANSICHT)
        print(f"Replay zum Ansehen: {pfad}")
        if browser:
            webbrowser.open(Path(pfad).as_uri())
        print("Tipp: Lass den Browser-Tab offen und lade ihn nach dem "
              "naechsten Lauf einfach neu.\n")
    return status


if __name__ == "__main__":
    sys.exit(main())
