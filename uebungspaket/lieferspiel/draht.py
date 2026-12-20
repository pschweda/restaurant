"""Uebersetzt die Lieferanten-Sichten in JSON-taugliche Dicts und zurueck.

Gebraucht fuer den Sandbox-Betrieb, in dem die Einreichung in einem eigenen
Prozess laeuft (siehe ``fern.py`` und ``kind.py``).
"""

from __future__ import annotations

from .modell import Auftrag, Lage, Vergabe


def auftrag_zu(a: Auftrag) -> dict:
    return {"nr": a.nr, "minute": a.minute, "restaurant": list(a.restaurant),
            "ziel": list(a.ziel), "eta": a.eta, "preis": a.preis}


def auftrag_aus(d: dict) -> Auftrag:
    return Auftrag(nr=d["nr"], minute=d["minute"],
                   restaurant=tuple(d["restaurant"]), ziel=tuple(d["ziel"]),
                   eta=d["eta"], preis=d["preis"])


def _positionen_zu(positionen: dict) -> dict:
    return {name: list(zelle) for name, zelle in positionen.items()}


def _positionen_aus(positionen: dict) -> dict:
    return {name: tuple(zelle) for name, zelle in positionen.items()}


def lage_zu(l: Lage) -> dict:
    return {"tag": l.tag, "minute": l.minute, "position": list(l.position),
            "unterwegs": l.unterwegs,
            "queue": [auftrag_zu(q) for q in l.queue],
            "gegner_positionen": _positionen_zu(l.gegner_positionen),
            "umsatz": l.umsatz, "sprit": l.sprit}


def lage_aus(d: dict) -> Lage:
    return Lage(tag=d["tag"], minute=d["minute"], position=tuple(d["position"]),
                unterwegs=d["unterwegs"],
                queue=[auftrag_aus(q) for q in d["queue"]],
                gegner_positionen=_positionen_aus(d["gegner_positionen"]),
                umsatz=d["umsatz"], sprit=d["sprit"])


def vergabe_zu(v: Vergabe) -> dict:
    return {"auftrag_nr": v.auftrag_nr, "gewinner": v.gewinner,
            "preis": v.preis, "positionen": _positionen_zu(v.positionen)}


def vergabe_aus(d: dict) -> Vergabe:
    return Vergabe(auftrag_nr=d["auftrag_nr"], gewinner=d["gewinner"],
                   preis=d["preis"],
                   positionen=_positionen_aus(d["positionen"]))
