"""Kindprozess: laedt eine Einreichung und beantwortet die Fragen der Engine.

Aufruf durch die Sandbox:

    python -I -B -m lieferspiel.kind <einreichung.py>

Gegenstueck ist ``fern.FernLieferant``.
"""

from __future__ import annotations

import json
import os
import sys
import traceback

from . import draht


def _kurzer_traceback() -> str:
    zeilen = traceback.format_exc().rstrip().splitlines()
    return "\n".join(zeilen[-25:])


def haupt(pfad: str) -> int:
    # Die Leitung zur Engine gehoert allein dem Protokoll: print() und
    # input() der Einreichung duerfen sie nicht beruehren.
    leitung = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    eingang = sys.stdin.buffer
    sys.stdin = open(os.devnull)

    def sende(nachricht: dict):
        leitung.write(json.dumps(nachricht).encode("utf-8") + b"\n")
        leitung.flush()

    lieferant = None
    for roh in eingang:
        nachricht = json.loads(roh)
        art = nachricht.get("t")
        try:
            if art == "start":
                from .lauf import lade_submission
                lieferant = lade_submission(pfad, nachricht.get("name"))
                wert = None
            elif art == "preis":
                wert = lieferant.preis_fuer(
                    draht.auftrag_aus(nachricht["auftrag"]),
                    draht.lage_aus(nachricht["lage"]))
            elif art == "warte":
                wert = lieferant.warteposition(draht.lage_aus(nachricht["lage"]))
            elif art == "vergabe":
                lieferant.auftrag_vergeben(
                    draht.auftrag_aus(nachricht["auftrag"]),
                    draht.vergabe_aus(nachricht["vergabe"]),
                    draht.lage_aus(nachricht["lage"]))
                wert = None
            else:
                sende({"ok": False, "fehler": f"Unbekannte Nachricht: {art!r}"})
                return 2
        except SystemExit as ende:
            sende({"ok": False, "fehler": str(ende.code or
                   "Dein Code hat das Programm beendet (sys.exit).")})
            return 1
        except Exception:
            sende({"ok": False, "fehler": _kurzer_traceback()})
            return 1
        try:
            sende({"ok": True, "wert": wert})
        except (TypeError, ValueError):
            sende({"ok": False, "fehler":
                   f"Der Rueckgabewert {wert!r} ist nicht zulaessig. Erwartet "
                   "wird eine Zahl, None oder eine Zelle (x, y)."})
            return 1
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Aufruf: python -m lieferspiel.kind <einreichung.py>")
    sys.exit(haupt(sys.argv[1]))
