"""Spielregeln und Marktparameter.

Die Konstanten in diesem Modul sind OEFFENTLICH: Sie stehen im Uebungspaket
und gelten unveraendert auf dem Server. Die Marktparameter (Nachfrage) sind
je Umgebung verschieden: lokal gelten die Uebungswerte aus
``uebungsparameter()``, auf dem Server eine geheime Variante, die mit
``lade_parameter()`` aus einer JSON-Datei kommt.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass

BREITE = 20                # Zellen in x-Richtung (0 .. BREITE-1)
HOEHE = 20                 # Zellen in y-Richtung (0 .. HOEHE-1)
TAG_MINUTEN = 720          # Minuten, in denen Bestellungen eingehen koennen
SPRIT_JE_ZELLE = 0.05      # Euro je gefahrener Zelle, leer wie beladen
ALPHA = 0.30               # Euro je Minute Lieferzeit aus Kundensicht
LIEFERRADIUS = 8           # Restaurants liefern hoechstens so viele Zellen weit
ZENTRUM = (BREITE // 2, HOEHE // 2)
SLOT_MINUTEN = 30          # Aufloesung der Tagesganglinie
ANZAHL_SLOTS = TAG_MINUTEN // SLOT_MINUTEN


@dataclass
class Marktparameter:
    """Beschreibt die Nachfrage eines Marktes.

    Auf dem Server sind diese Werte geheim; die Studierenden sollen sie aus
    den beobachteten Bestellungen schaetzen.
    """

    restaurants: list          # [(x, y), ...]
    gewichte: list             # relative Beliebtheit je Restaurant: entweder
                               # eine Liste (ganztags gleich) oder je Slot
                               # eine Liste (die Nachfrage wandert ueber den Tag)
    ganglinie: list            # ANZAHL_SLOTS Gewichte, je SLOT_MINUTEN Minuten
    auftraege_je_lieferant: float  # erwartete Bestellungen pro Tag und Lieferant
    wtp_basis_min: float       # Zahlungsbereitschaft: Basis gleichverteilt ...
    wtp_basis_max: float       # ... zwischen diesen Grenzen
    wtp_je_zelle: float        # plus so viel je Zelle Lieferdistanz
    lieferradius: int = 0      # 0 = Ziele in der ganzen Stadt; sonst hoechstens
                               # so viele Zellen vom Restaurant entfernt

    def __post_init__(self):
        if len(self.ganglinie) != ANZAHL_SLOTS:
            raise ValueError(
                f"ganglinie braucht {ANZAHL_SLOTS} Werte, hat {len(self.ganglinie)}"
            )
        self.restaurants = [tuple(r) for r in self.restaurants]
        if self.zeitabhaengig:
            if len(self.gewichte) != ANZAHL_SLOTS:
                raise ValueError(
                    f"zeitabhaengige gewichte brauchen {ANZAHL_SLOTS} Listen")
            falsch = [g for g in self.gewichte if len(g) != len(self.restaurants)]
        else:
            falsch = [] if len(self.gewichte) == len(self.restaurants) else [self.gewichte]
        if falsch:
            raise ValueError("gewichte passen nicht zur Anzahl der Restaurants")

    @property
    def zeitabhaengig(self) -> bool:
        return bool(self.gewichte) and isinstance(self.gewichte[0], (list, tuple))

    def gewichte_im_slot(self, slot: int) -> list:
        return self.gewichte[slot] if self.zeitabhaengig else self.gewichte


def _glocke(slot: float, mitte: float, breite: float, hoehe: float) -> float:
    """Eine Nachfragespitze um den Slot ``mitte``."""
    return hoehe * math.exp(-(((slot - mitte) / breite) ** 2))


# Die Uebungsstadt: drei Viertel, in denen zu verschiedenen Tageszeiten
# bestellt wird. Je Viertel: Restaurants mit Beliebtheit und ein Tagesprofil
# (Slot 0 = Minute 0..29, Slot 23 = Minute 690..719).
_UEBUNGSVIERTEL = [
    ("Bueroviertel",                 # mittags stark
     {(3, 13): 1.0, (5, 15): 1.4, (6, 12): 0.8, (7, 15): 0.9, (4, 16): 0.6},
     lambda s: 0.15 + _glocke(s, 8.5, 2.3, 2.6) + _glocke(s, 18.5, 2.5, 0.25)),
    ("Wohnviertel",                  # abends stark
     {(13, 14): 1.1, (15, 17): 0.9, (16, 13): 1.3, (17, 16): 0.7},
     lambda s: 0.20 + _glocke(s, 8.5, 2.2, 0.30) + _glocke(s, 17.5, 2.6, 2.4)),
    ("Ausgehviertel",                # spaet abends stark
     {(8, 3): 1.2, (10, 5): 1.0, (7, 6): 0.7, (11, 2): 0.8, (9, 6): 0.6},
     lambda s: 0.35 + _glocke(s, 9.0, 2.5, 0.50) + _glocke(s, 21.0, 2.0, 2.2)),
]


def uebungsparameter() -> Marktparameter:
    """Die oeffentlichen Uebungswerte des lokalen Pakets.

    Auf dem Server liegen die Viertel woanders, haben andere Restaurants und
    andere Stosszeiten. Nur das Prinzip ist dasselbe.
    """
    restaurants, gewichte = [], [[] for _ in range(ANZAHL_SLOTS)]
    for _name, beliebtheit, profil in _UEBUNGSVIERTEL:
        for zelle, wert in beliebtheit.items():
            restaurants.append(zelle)
            for slot in range(ANZAHL_SLOTS):
                gewichte[slot].append(round(wert * profil(slot), 4))
    return Marktparameter(
        restaurants=restaurants,
        gewichte=gewichte,
        ganglinie=[round(sum(zeile), 4) for zeile in gewichte],
        auftraege_je_lieferant=22.0,
        wtp_basis_min=4.0,
        wtp_basis_max=9.0,
        wtp_je_zelle=0.25,
        lieferradius=LIEFERRADIUS,
    )


def lade_parameter(pfad: str) -> Marktparameter:
    """Liest Marktparameter aus einer JSON-Datei (Serverbetrieb)."""
    with open(pfad, encoding="utf-8") as datei:
        daten = json.load(datei)
    return Marktparameter(**daten)
