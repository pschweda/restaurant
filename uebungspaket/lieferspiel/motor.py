"""Simulationsmotor: Minuten, Bewegung, Vergaben, Konten, Aufzeichnung."""

from __future__ import annotations

import math
import random
from dataclasses import replace

from . import regeln
from .lieferant import Lieferant
from .modell import Auftrag, Lage, Vergabe, manhattan

NACHSPIEL_MAX = 3000  # Sicherheitsgrenze an Zusatzminuten je Tag


def weg(von, nach) -> list:
    """Zellenfolge von ``von`` nach ``nach``: erst x, dann y, ohne Startzelle."""
    pfad = []
    x, y = von
    zx, zy = nach
    schritt = 1 if zx > x else -1
    while x != zx:
        x += schritt
        pfad.append((x, y))
    schritt = 1 if zy > y else -1
    while y != zy:
        y += schritt
        pfad.append((x, y))
    return pfad


class FehlerImLieferanten(Exception):
    """Ein Lieferant hat einen unzulaessigen Wert geliefert."""


class _Kurier:
    """Interner Zustand eines Lieferanten in der Simulation."""

    def __init__(self, lieferant: Lieferant, position):
        self.lieferant = lieferant
        self.name = lieferant.name
        self.position = tuple(position)
        self.aktiv = None          # Auftrag in Ausfuehrung
        self.queue = []            # gewonnene, noch nicht begonnene Auftraege
        self.pfad = []             # noch abzufahrende Zellen
        self.wartefahrt = False    # aktueller Pfad ist eine Repositionierung
        self.umsatz = 0.0
        self.sprit = 0.0
        self.geliefert = 0

    def beschaeftigt(self) -> bool:
        return self.aktiv is not None or bool(self.queue)

    def eta_fuer(self, auftrag: Auftrag) -> int:
        """Minuten bis zur Zustellung von ``auftrag``, wuerde er jetzt gewonnen."""
        if self.aktiv is None:
            # Eine Wartefahrt wuerde abgebrochen: Start ist die aktuelle Zelle.
            frei, ende = 0, self.position
        else:
            frei, ende = len(self.pfad), self.aktiv.ziel
            for q in self.queue:
                frei += manhattan(ende, q.restaurant) + q.lieferdistanz
                ende = q.ziel
        return frei + manhattan(ende, auftrag.restaurant) + auftrag.lieferdistanz


class Motor:
    def __init__(self, lieferanten, parameter: regeln.Marktparameter, seed: int):
        namen = [l.name for l in lieferanten]
        if len(set(namen)) != len(namen):
            raise ValueError(f"Lieferantennamen muessen eindeutig sein: {namen}")
        from .nachfrage import Nachfrage
        self.kuriere = [_Kurier(l, regeln.ZENTRUM) for l in lieferanten]
        self.parameter = parameter
        self.seed = seed
        self.nachfrage = Nachfrage(parameter)
        self.auftraege_gesamt = 0
        self.auftraege_vergeben = 0
        self.gewinn_pro_tag = {k.name: [] for k in self.kuriere}
        self._naechste_nr = 1
        self._snapshot = {}

    # ---------------------------------------------------------------- Lauf

    def lauf(self, tage: int, replay_tage=()) -> dict:
        replays = []
        for tag in range(1, tage + 1):
            aufzeichnung = self._tag(tag, aufzeichnen=tag in set(replay_tage))
            if aufzeichnung is not None:
                replays.append(aufzeichnung)
        lieferanten = [
            {
                "name": k.name,
                "gewinn": round(k.umsatz - k.sprit, 2),
                "umsatz": round(k.umsatz, 2),
                "sprit": round(k.sprit, 2),
                "auftraege": k.geliefert,
            }
            for k in self.kuriere
        ]
        quote = (self.auftraege_vergeben / self.auftraege_gesamt
                 if self.auftraege_gesamt else 1.0)
        return {
            "lieferanten": lieferanten,
            "gewinn_pro_tag": {n: [round(g, 2) for g in reihe]
                               for n, reihe in self.gewinn_pro_tag.items()},
            "servierquote": round(quote, 4),
            "replay": {
                "grid": [regeln.BREITE, regeln.HOEHE],
                "restaurants": [list(r) for r in self.parameter.restaurants],
                "tage": replays,
            },
        }

    # ----------------------------------------------------------------- Tag

    def _tag(self, tag: int, aufzeichnen: bool):
        los_rng = random.Random(f"{self.seed}:{tag}:los")
        tag_rng = random.Random(f"{self.seed}:{tag}:nachfrage")
        plan = self.nachfrage.tagesauftraege(tag_rng, len(self.kuriere),
                                             self._naechste_nr)
        self._naechste_nr += len(plan)
        self.auftraege_gesamt += len(plan)
        nach_minute = {}
        for auftrag, wtp in plan:
            nach_minute.setdefault(auftrag.minute, []).append((auftrag, wtp))

        stand_vorher = {k.name: k.umsatz - k.sprit for k in self.kuriere}
        self._snapshot = {k.name: k.position for k in self.kuriere}

        aufzeichnung = None
        if aufzeichnen:
            aufzeichnung = {
                "tag": tag,
                "pfade": {k.name: [list(k.position)] for k in self.kuriere},
                "auftraege": [],
            }

        for kurier in self.kuriere:
            self._starte_wartefahrt(kurier, tag, 0)

        minute = 0
        while True:
            fertig = (minute >= regeln.TAG_MINUTEN
                      and not any(k.beschaeftigt() for k in self.kuriere))
            if fertig:
                break
            if minute > regeln.TAG_MINUTEN + NACHSPIEL_MAX:
                raise RuntimeError("Tag endet nicht (Fehler im Motor)")
            if minute == regeln.TAG_MINUTEN:
                for k in self.kuriere:
                    if k.wartefahrt:
                        k.pfad = []
                        k.wartefahrt = False
            for k in self.kuriere:
                self._bewege(k, tag, minute)
            if aufzeichnung is not None:
                for k in self.kuriere:
                    aufzeichnung["pfade"][k.name].append(list(k.position))
            if minute < regeln.TAG_MINUTEN:
                for auftrag, wtp in nach_minute.get(minute, ()):
                    self._vergebe(auftrag, wtp, tag, minute, los_rng, aufzeichnung)
            minute += 1

        for k in self.kuriere:
            self.gewinn_pro_tag[k.name].append(
                (k.umsatz - k.sprit) - stand_vorher[k.name])

        if aufzeichnung is not None:
            aufzeichnung["kuriere"] = [
                {"name": name, "pfad": pfad}
                for name, pfad in aufzeichnung.pop("pfade").items()
            ]
        return aufzeichnung

    # ------------------------------------------------------------ Bewegung

    def _bewege(self, k: _Kurier, tag: int, minute: int):
        if k.pfad:
            k.position = k.pfad.pop(0)
            k.sprit += regeln.SPRIT_JE_ZELLE
        while not k.pfad:
            if k.aktiv is not None:
                k.umsatz += k.aktiv.preis
                k.geliefert += 1
                if k.queue:
                    k.aktiv = k.queue.pop(0)
                    k.pfad = (weg(k.position, k.aktiv.restaurant)
                              + weg(k.aktiv.restaurant, k.aktiv.ziel))
                else:
                    k.aktiv = None
                    if minute < regeln.TAG_MINUTEN:
                        self._starte_wartefahrt(k, tag, minute)
                    break
            else:
                if k.wartefahrt:
                    k.wartefahrt = False
                break

    def _starte_wartefahrt(self, k: _Kurier, tag: int, minute: int):
        ziel = k.lieferant.warteposition(self._lage(k, tag, minute))
        ziel = self._pruefe_zelle(ziel, k.name)
        if ziel == k.position:
            return
        k.pfad = weg(k.position, ziel)
        k.wartefahrt = True

    # ------------------------------------------------------------- Vergabe

    def _vergebe(self, auftrag: Auftrag, wtp: float, tag: int, minute: int,
                 los_rng: random.Random, aufzeichnung):
        gebote = []
        for k in self.kuriere:
            sicht = replace(auftrag, eta=k.eta_fuer(auftrag))
            preis = k.lieferant.preis_fuer(sicht, self._lage(k, tag, minute))
            if preis is None:
                continue
            gebote.append((k, sicht.eta, self._pruefe_preis(preis, k.name)))

        zulaessig = [g for g in gebote if g[2] <= wtp + 1e-9]
        gewinner, zuschlag = None, None
        if zulaessig:
            bester_wert = min(p + regeln.ALPHA * eta for _, eta, p in zulaessig)
            beste = [g for g in zulaessig
                     if g[2] + regeln.ALPHA * g[1] <= bester_wert + 1e-9]
            k, eta, preis = beste[0] if len(beste) == 1 else los_rng.choice(beste)
            gewinner, zuschlag = k, preis
            gewonnen = replace(auftrag, eta=eta, preis=preis)
            if k.aktiv is None:
                if k.wartefahrt:
                    k.pfad = []
                    k.wartefahrt = False
                k.aktiv = gewonnen
                k.pfad = (weg(k.position, gewonnen.restaurant)
                          + weg(gewonnen.restaurant, gewonnen.ziel))
            else:
                k.queue.append(gewonnen)
            self.auftraege_vergeben += 1

        self._snapshot = {k.name: k.position for k in self.kuriere}
        gewinner_name = gewinner.name if gewinner else None
        for k in self.kuriere:
            # Jeder bekommt eigene Objekte: Was ein Lieferant daran veraendert,
            # darf die Beobachtung der anderen nicht verfaelschen.
            k.lieferant.auftrag_vergeben(
                replace(auftrag, eta=None, preis=zuschlag),
                Vergabe(auftrag_nr=auftrag.nr, gewinner=gewinner_name,
                        preis=zuschlag, positionen=dict(self._snapshot)),
                self._lage(k, tag, minute))
        if aufzeichnung is not None:
            aufzeichnung["auftraege"].append({
                "minute": minute,
                "restaurant": list(auftrag.restaurant),
                "ziel": list(auftrag.ziel),
                "gewinner": gewinner_name,
                "preis": zuschlag,
            })

    # -------------------------------------------------------------- Sichten

    def _lage(self, k: _Kurier, tag: int, minute: int) -> Lage:
        sicht = []
        if k.aktiv is not None:
            sicht.append(replace(k.aktiv, eta=None))
        sicht.extend(replace(q, eta=None) for q in k.queue)
        gegner = {name: pos for name, pos in self._snapshot.items()
                  if name != k.name}
        return Lage(tag=tag, minute=minute, position=k.position,
                    unterwegs=k.aktiv is not None, queue=sicht,
                    gegner_positionen=gegner, umsatz=round(k.umsatz, 2),
                    sprit=round(k.sprit, 2))

    # ------------------------------------------------------------ Pruefungen

    @staticmethod
    def _pruefe_preis(preis, name: str) -> float:
        if isinstance(preis, bool) or not isinstance(preis, (int, float)):
            raise FehlerImLieferanten(
                f"{name}: preis_fuer muss eine Zahl oder None liefern, "
                f"nicht {preis!r}")
        preis = float(preis)
        if not math.isfinite(preis) or preis < 0:
            raise FehlerImLieferanten(
                f"{name}: Preis muss eine endliche Zahl >= 0 sein, "
                f"nicht {preis!r}")
        return round(preis, 2)

    @staticmethod
    def _pruefe_zelle(zelle, name: str):
        try:
            x, y = zelle
        except (TypeError, ValueError):
            raise FehlerImLieferanten(
                f"{name}: warteposition muss eine Zelle (x, y) liefern, "
                f"nicht {zelle!r}") from None
        if (isinstance(x, bool) or isinstance(y, bool)
                or not isinstance(x, int) or not isinstance(y, int)
                or not (0 <= x < regeln.BREITE and 0 <= y < regeln.HOEHE)):
            raise FehlerImLieferanten(
                f"{name}: warteposition ({x!r}, {y!r}) liegt nicht im Grid "
                f"{regeln.BREITE}x{regeln.HOEHE}")
        return (x, y)
