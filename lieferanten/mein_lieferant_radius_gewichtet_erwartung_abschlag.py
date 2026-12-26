"""Gewichteter Radius mit Marktpreisabschlag: bietet standardmäßig 10 Prozent unter dem historischen Erwartungswert fremder Zuschläge, mindestens die zusätzlichen Fahrkosten."""
from _statistikpreis import StatistikPreisLieferant


class MeinLieferant(StatistikPreisLieferant):
    NAME = "RadiusGewichtetErwartungAbschlag"
    PREIS_MODUS = "abschlag"
    ABSCHLAG = 0.10  # frei anpassbar
