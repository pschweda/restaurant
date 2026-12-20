"""Die Schnittstelle, die Studierende ausfuellen."""

from __future__ import annotations


class Lieferant:
    """Basisklasse fuer alle Lieferanten.

    Erbe von dieser Klasse und ueberschreibe die drei Methoden. Dein Objekt
    lebt ueber alle Simulationstage hinweg: Was du dir in ``self`` merkst
    (z. B. beobachtete Restaurants), steht dir am naechsten Tag wieder zur
    Verfuegung.
    """

    def __init__(self, name: str = None):
        self.name = name or type(self).__name__

    def preis_fuer(self, auftrag, lage):
        """Ein Auftrag ist eingegangen: Nenne deinen Preis in Euro.

        ``auftrag.eta`` ist deine Lieferzeit in Minuten, falls du den
        Zuschlag bekommst (inklusive deiner aktuellen Warteschlange).
        Gib ``None`` zurueck, um nicht zu bieten.
        """
        return None

    def warteposition(self, lage):
        """Keine Arbeit mehr: Zu welcher Zelle (x, y) faehrst du zum Warten?

        Wird zu Tagesbeginn und nach der letzten Lieferung gerufen.
        Die Fahrt dorthin kostet Sprit und wird durch einen neuen
        Zuschlag abgebrochen.
        """
        return lage.position

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        """Beobachtung: Jede Vergabe wird allen mitgeteilt.

        ``vergabe.gewinner`` (None = verfallen), ``vergabe.preis`` und
        ``vergabe.positionen`` (alle Positionen zum Vergabezeitpunkt).
        """
