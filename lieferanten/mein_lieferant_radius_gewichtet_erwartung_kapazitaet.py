"""Gewichteter Radius mit statistischer Kapazitätsanpassung: nutzt Erwartungswert und Varianz fremder Zuschläge, bietet bei freier Kapazität vorsichtiger und bei hoher Restarbeit höhere Preise."""
from _statistikpreis import StatistikPreisLieferant


class MeinLieferant(StatistikPreisLieferant):
    NAME = "RadiusGewichtetErwartungKapazitaet"
    PREIS_MODUS = "kapazitaet"
    KAPAZITAET_ANPASSEN = True  # False: Erwartungswert ohne Kapazitätsanpassung
    ZIELQUOTEN_FREI = 0.30
    ZIELQUOTEN_AUSGELASTET = 0.105
    AUSLASTUNG_MINUTEN = 30
