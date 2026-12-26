"""Gewichteter Radius mit erwarteter Marktpreis-Schätzung: bietet den Mittelwert fremder Zuschlagspreise vergleichbarer Lieferdistanzen; bei wenig Historie gilt die bisherige feste Marge."""
from _statistikpreis import StatistikPreisLieferant


class MeinLieferant(StatistikPreisLieferant):
    NAME = "RadiusGewichtetErwartung"
    PREIS_MODUS = "erwartung"
