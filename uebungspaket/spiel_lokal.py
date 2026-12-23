"""Startet eine Uebungssimulation: eigene Lieferanten gegen die Kurs-Bots.

    python spiel_lokal.py                      # alle Dateien aus lieferanten/
    python spiel_lokal.py --bots=              # nur eigene Lieferanten
    python spiel_lokal.py ../lieferanten/mein_lieferant.py --tage 50 --seed 3
    python spiel_lokal.py --kein-browser
    python spiel_lokal.py ../lieferanten/mein_lieferant.py ../lieferanten/mein_lieferant_radius.py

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

# Absoluter Pfad relativ zur Spieldatei, unabhängig vom Arbeitsverzeichnis.
# Hier neue eigenständige Python-Strategien ablegen; keine feste Teilnehmerzahl.
LIEFERANTEN_ORDNER = Path(__file__).resolve().parent.parent / "lieferanten"


def finde_lieferanten(ordner):
    """Alle aktiven Strategiedateien in stabiler Reihenfolge finden."""
    # Nur .py-Dateien direkt im Ordner berücksichtigen. Dateien mit führendem
    # Unterstrich dienen als Archiv oder Vorlage und werden nicht automatisch geladen.
    dateien = sorted(
        (pfad for pfad in ordner.glob("*.py")
         if pfad.is_file() and not pfad.name.startswith("_")),
        key=lambda pfad: (pfad.name.casefold(), pfad.name),
    )
    if not dateien:
        # Kein stiller Wechsel zu einer anderen Strategie, wenn der Ordner leer ist.
        raise SystemExit(
            f"Keine aktiven Lieferanten in {ordner}. "
            "Lege dort eine .py-Datei mit der Klasse MeinLieferant ab."
        )
    return [str(pfad) for pfad in dateien]


def main():
    argumente = sys.argv[1:]
    # Alle Dateipfade vor den Optionen sind eigene Lieferanten.
    dateien = []
    while argumente and not argumente[0].startswith("-"):
        dateien.append(argumente.pop(0))

    # Explizite Dateipfade oder --submission haben Vorrang. Ohne Auswahl
    # nehmen alle aktiven Strategien aus dem Lieferantenordner teil.
    explizite_submissionen = sum(
        a == "--submission" or a.startswith("--submission=") for a in argumente
    )
    # Hilfe funktioniert auch, wenn der Lieferantenordner noch leer ist.
    if "-h" in argumente or "--help" in argumente:
        return hauptprogramm(argumente)
    automatische_auswahl = not dateien and not explizite_submissionen
    if automatische_auswahl:
        dateien = finde_lieferanten(LIEFERANTEN_ORDNER)
    browser = "--kein-browser" not in argumente
    argumente = [a for a in argumente if a != "--kein-browser"]

    # Pro Datei ein eigenes --submission-Argument. Bei mehreren Dateien
    # vergibt die Engine eindeutige Namen anhand der Dateinamen.
    submissionen = []
    for datei in dateien:
        submissionen.extend(["--submission", datei])
    if len(dateien) + explizite_submissionen == 1:
        # Bei automatischer Auswahl bleibt der Dateiname auch bei nur einer Datei sichtbar.
        name = Path(dateien[0]).stem if automatische_auswahl else "Du"
        submissionen.extend(["--name", name])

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
