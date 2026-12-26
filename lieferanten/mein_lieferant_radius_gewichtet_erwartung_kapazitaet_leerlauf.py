"""Gewichteter Radius mit statistischem Gebot: Zielquote 10,5 % ab 20 Minuten Restarbeit, linear steigend auf 30 % nach 5 Minuten Stillstand am Warteort; danach konstant."""
from _statistikpreis import StatistikPreisLieferant


class MeinLieferant(StatistikPreisLieferant):
    NAME = "RadiusGewichtetErwartungKapazitaetLeerlauf"
    PREIS_MODUS = "kapazitaet"
    KAPAZITAET_ANPASSEN = True
    ZIELQUOTEN_AUSGELASTET = 0.105
    ZIELQUOTEN_FREI = 0.30
    AUSLASTUNG_MINUTEN = 20  # ab dieser Restarbeit minimale Zielquote
    LEERLAUF_MINUTEN = 2     # ab diesem Stillstand maximale Zielquote

    def __init__(self):
        super().__init__()
        self._wartetag = None
        self._stillstand_ab = None
        self._stillstand_minuten = 0

    def warteposition(self, lage):
        position = super().warteposition(lage)
        # Wartefahrt ist keine Lieferarbeit, aber noch kein Stillstand.
        # Die Engine fährt eine Manhattan-Zelle je Simulationsminute.
        entfernung = abs(position[0] - lage.position[0]) + abs(position[1] - lage.position[1])
        # Zu Tagesbeginn bewegt der Motor bereits in Minute 0; nach einer
        # abgeschlossenen Lieferung beginnt die Wartefahrt erst im nächsten Tick.
        tagesbeginn = self._wartetag != lage.tag and lage.minute == 0
        self._wartetag = lage.tag
        self._stillstand_ab = lage.minute + max(0, entfernung - int(tagesbeginn))
        self._stillstand_minuten = 0
        return position

    def preis_fuer(self, auftrag, lage):
        if lage.queue:
            self._wartetag = lage.tag
            self._stillstand_ab = None
            self._stillstand_minuten = 0
        else:
            if self._wartetag != lage.tag or self._stillstand_ab is None:
                # Konservativer Fallback, falls kein Wartepositionsaufruf vorlag.
                self._wartetag = lage.tag
                self._stillstand_ab = lage.minute
            self._stillstand_minuten = max(0, lage.minute - self._stillstand_ab)
        return super().preis_fuer(auftrag, lage)

    def zielwahrscheinlichkeit(self, restarbeit):
        if not self.KAPAZITAET_ANPASSEN:
            return 0.50
        # Die Null der Restarbeit ist kein Endpunkt. Die Linie reicht bis
        # zum negativen Arbeitsrest (Stillstand nach Ankunft am Warteort).
        rest = restarbeit if restarbeit > 0 else -self._stillstand_minuten
        span = self.AUSLASTUNG_MINUTEN + self.LEERLAUF_MINUTEN
        if span <= 0 or self.AUSLASTUNG_MINUTEN < 0 or self.LEERLAUF_MINUTEN < 0:
            raise ValueError("Auslastungs- und Leerlaufminuten müssen nichtnegativ sein; Summe > 0.")
        anteil = min(1.0, max(0.0, (self.AUSLASTUNG_MINUTEN - rest) / span))
        return self.ZIELQUOTEN_AUSGELASTET + anteil * (
            self.ZIELQUOTEN_FREI - self.ZIELQUOTEN_AUSGELASTET
        )

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        super().auftrag_vergeben(auftrag, vergabe, lage)
        if vergabe.gewinner == self.name:
            self._stillstand_ab = None
            self._stillstand_minuten = 0
