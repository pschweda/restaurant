"""Datentypen, die Lieferanten zu sehen bekommen."""

from __future__ import annotations

from dataclasses import dataclass, field


def manhattan(a, b) -> int:
    """Manhattan-Distanz zwischen zwei Zellen (= Fahrminuten)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


@dataclass
class Auftrag:
    """Eine Bestellung: beim Restaurant abholen, zum Ziel bringen."""

    nr: int                      # eindeutige Nummer ueber alle Tage
    minute: int                  # Bestellminute des Tages (0 .. TAG_MINUTEN-1)
    restaurant: tuple            # Abholzelle (x, y)
    ziel: tuple                  # Lieferzelle (x, y)
    eta: int = None              # NUR beim Bieten gesetzt: DEINE Lieferzeit in
                                 # Minuten ab jetzt (inkl. deiner Warteschlange)
    preis: float = None          # gesetzt, sobald ein Preis feststeht

    @property
    def lieferdistanz(self) -> int:
        """Zellen vom Restaurant zum Ziel."""
        return manhattan(self.restaurant, self.ziel)


@dataclass
class Vergabe:
    """Oeffentliches Ergebnis einer Auftragsvergabe."""

    auftrag_nr: int
    gewinner: str                # Name des Gewinners, None = verfallen
    preis: float                 # Zuschlagspreis, None = verfallen
    positionen: dict             # Name -> (x, y) aller Lieferanten (Snapshot)


@dataclass
class Lage:
    """Dein aktueller Blick auf die Welt (wird dir bei jedem Aufruf gereicht)."""

    tag: int                     # Simulationstag, ab 1
    minute: int                  # Minute des Tages
    position: tuple              # deine Zelle (x, y)
    unterwegs: bool              # faehrst du gerade eine Lieferung?
    queue: list                  # deine gewonnenen, noch offenen Auftraege
    gegner_positionen: dict      # Name -> (x, y), Stand der letzten Vergabe
    umsatz: float                # dein Umsatz seit Tag 1
    sprit: float                 # deine Spritkosten seit Tag 1

    @property
    def gewinn(self) -> float:
        return self.umsatz - self.sprit
