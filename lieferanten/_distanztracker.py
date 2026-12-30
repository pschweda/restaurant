"""Kleine Online-Distanzregression für den reinen Zukunfts-Tracker.

Es wird nicht der Preis pro Zelle dividiert, sondern die beobachtete Marge
(Preis minus bekannte Spritkosten) auf die geschätzte FIFO-Zusatzstrecke
regressiert. Die bisherigen Preis-, ETA- und Kostenregeln bleiben erhalten.
"""
from math import isfinite

from mein_lieferant_radius_gewichtet_tracker_zukunft_standalone import MeinLieferant as ZukunftTracker, KonkurrenzTracker


class DistanzMomente:
    """Laufende zentrierte Momente für eine lineare Regression ohne Datenliste."""

    def __init__(self):
        self.n = 0
        self.x = 0.0
        self.y = 0.0
        self.sxx = 0.0
        self.sxy = 0.0

    def beobachte(self, distanz, marge):
        # Stabiler Online-Update von Varianz und Kovarianz (Welford).
        self.n += 1
        dx = distanz - self.x
        dy = marge - self.y
        self.x += dx / self.n
        self.y += dy / self.n
        self.sxx += dx * (distanz - self.x)
        self.sxy += dx * (marge - self.y)


class DistanzTracker(KonkurrenzTracker):
    """Erweitert jede bisherige Margenschätzung um einen Distanzterm."""

    def __init__(self, bot):
        super().__init__(bot.TRACKER_STARTMARGE, bot.TRACKER_LERNRATE)
        self.aktiv = bot.DISTANZMODELL_AKTIV
        self.individuell = bot.INDIVIDUALMODELL
        self.min_n = bot.DISTANZ_MIN_BEOBACHTUNGEN
        self.min_var = bot.DISTANZ_MIN_VAR
        self.pooling_k = bot.POOLING_K
        self.slope_min = bot.DISTANZ_STEIGUNG_MIN
        self.slope_max = bot.DISTANZ_STEIGUNG_MAX
        if not (all(isfinite(v) for v in (self.min_n, self.min_var, self.pooling_k,
                                          self.slope_min, self.slope_max))
                and self.min_n >= 2 and self.min_var >= 0 and self.pooling_k >= 0
                and self.slope_min <= 0 <= self.slope_max):
            raise ValueError("Ungültige Parameter des Distanzmodells.")

        # Eigener Mittelwert pro Wettbewerber und Beschäftigungszustand,
        # passend zur bereits exponentiell geglätteten Margenschätzung.
        self.distanzanker = {}
        # Separate Momente vermeiden, dass Unterschiede der Preisniveaus
        # zwischen Lieferanten oder Zuständen als Distanzwirkung erscheinen.
        self.momente = {}

    def fremdmarge_beobachten(self, name, belegt, strecke, beobachtet):
        super().fremdmarge_beobachten(name, belegt, strecke, beobachtet)
        key = (name, belegt)
        vorher = self.distanzanker.get(key, strecke)
        self.distanzanker[key] = vorher + self.LERNRATE * (strecke - vorher)
        if key not in self.momente:
            self.momente[key] = DistanzMomente()
        self.momente[key].beobachte(strecke, beobachtet)

    def _steigung(self, name=None):
        """Innerhalb der Gruppen gepoolte Steigung; None bei zu wenig Information."""
        gruppen = [m for (gegner, _), m in self.momente.items()
                   if (name is None or gegner == name) and m.n >= 2 and m.sxx > 0]
        n = sum(m.n for m in gruppen)
        df = sum(m.n - 1 for m in gruppen)
        sxx = sum(m.sxx for m in gruppen)
        if n < self.min_n or df == 0 or sxx <= 0 or sxx / df < self.min_var:
            return None, n
        slope = sum(m.sxy for m in gruppen) / sxx
        return max(self.slope_min, min(self.slope_max, slope)), n

    def marktsteigung(self):
        steigung, _ = self._steigung()
        return 0.0 if steigung is None else steigung

    def distanzsteigung(self, name):
        """Marktmodell oder nach Stichprobe geschrumpfte Individualsteigung."""
        markt = self.marktsteigung()
        if not self.individuell:
            return markt
        lokal, n = self._steigung(name)
        if lokal is None:
            return markt
        gewicht = n / (n + self.pooling_k)
        return (1 - gewicht) * markt + gewicht * lokal

    def marge_schaetzen(self, name, belegt, strecke):
        marge = super().marge_schaetzen(name, belegt, strecke)
        if not self.aktiv:
            return marge
        key = (name, belegt)
        if key not in self.distanzanker:
            key = (name, not belegt)
        if key not in self.distanzanker:
            return marge  # unbekannter Konkurrent: bisheriger Startwert
        # Anker ist die EWMA-Strecke der gleichen Beobachtungen wie die Marge.
        # Bei Steigung null bleibt das ursprüngliche Modell exakt erhalten.
        return marge + self.distanzsteigung(name) * (strecke - self.distanzanker[key])


class DistanzPreisLieferant(ZukunftTracker):
    """Alle Strategiebestandteile der Referenz außer der Konkurrentenschätzung."""

    DISTANZMODELL_AKTIV = True
    INDIVIDUALMODELL = False
    DISTANZ_MIN_BEOBACHTUNGEN = 20  # Mindestzahl verwertbarer Beobachtungen
    DISTANZ_MIN_VAR = 4.0           # Mindeststreuung der Distanzen (Zellen²)
    DISTANZ_STEIGUNG_MIN = -0.30    # Euro zusätzliche Marge pro Zelle
    DISTANZ_STEIGUNG_MAX = 0.30
    POOLING_K = 50.0                # Shrinkage: n / (n + k)

    def __init__(self):
        super().__init__()
        self.konkurrenz = DistanzTracker(self)
