"""lieferspiel: Essenslieferung im Manhattan-Grid (Python-Endprojekt).

Studierende brauchen daraus nur:

    from lieferspiel import Lieferant, manhattan
"""

from .regeln import (ALPHA, BREITE, HOEHE, LIEFERRADIUS, SPRIT_JE_ZELLE,
                     TAG_MINUTEN, ZENTRUM)
from .modell import Auftrag, Lage, Vergabe, manhattan
from .lieferant import Lieferant

__version__ = "0.2.0"
__all__ = [
    "ALPHA", "BREITE", "HOEHE", "LIEFERRADIUS", "SPRIT_JE_ZELLE", "TAG_MINUTEN",
    "ZENTRUM", "Auftrag", "Lage", "Vergabe", "Lieferant", "manhattan",
]
