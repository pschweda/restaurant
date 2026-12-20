"""Lieferant in einem getrennten Prozess (Sandbox-Betrieb auf dem Server).

Die Engine bleibt im vertrauenswuerdigen Prozess und kennt als einzige die
geheimen Marktparameter. Der Code der Studierenden laeuft in einem
Kindprozess, der nur sieht, was ueber die Leitung kommt: je Aufruf eine
JSON-Zeile hin, eine JSON-Zeile zurueck.
"""

from __future__ import annotations

import collections
import json
import queue
import subprocess
import threading
import time

from . import draht
from .lieferant import Lieferant

MAX_ZEILE = 65536     # laengere Antworten gelten als Protokollbruch


class FernFehler(Exception):
    """Die Einreichung hat einen Fehler gemeldet, ist verstummt oder beendet."""


class FernLieferant(Lieferant):
    def __init__(self, kommando, name: str, limit_aufruf: float = 2.0,
                 limit_start: float = 10.0, limit_gesamt: float = 45.0,
                 cwd: str = None, stopp_kommando=None):
        super().__init__(name)
        self._limit_aufruf = limit_aufruf
        self._rest = limit_gesamt
        self._stopp_kommando = stopp_kommando
        self._geschlossen = False
        # Die Groessenbegrenzung bremst einen Kindprozess, der die Leitung flutet.
        self._antworten = queue.Queue(maxsize=8)
        self._stderr = collections.deque(maxlen=30)
        self._prozess = subprocess.Popen(
            kommando, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, cwd=cwd)
        threading.Thread(target=self._lies_antworten, daemon=True).start()
        self._stderr_leser = threading.Thread(target=self._lies_stderr,
                                              daemon=True)
        self._stderr_leser.start()
        self._frage({"t": "start", "name": name},
                    "Das Laden deiner Datei", limit_start)

    # ------------------------------------------------------------ Lieferant

    def preis_fuer(self, auftrag, lage):
        return self._frage({"t": "preis", "auftrag": draht.auftrag_zu(auftrag),
                            "lage": draht.lage_zu(lage)}, "preis_fuer")

    def warteposition(self, lage):
        wert = self._frage({"t": "warte", "lage": draht.lage_zu(lage)},
                           "warteposition")
        return tuple(wert) if isinstance(wert, list) else wert

    def auftrag_vergeben(self, auftrag, vergabe, lage):
        self._frage({"t": "vergabe", "auftrag": draht.auftrag_zu(auftrag),
                     "vergabe": draht.vergabe_zu(vergabe),
                     "lage": draht.lage_zu(lage)}, "auftrag_vergeben")

    # -------------------------------------------------------------- Leitung

    def _lies_antworten(self):
        aus = self._prozess.stdout
        while True:
            zeile = aus.readline(MAX_ZEILE)
            self._antworten.put(zeile or None)
            if not zeile:
                return

    def _lies_stderr(self):
        aus = self._prozess.stderr
        while True:
            zeile = aus.readline(2000)
            if not zeile:
                return
            self._stderr.append(zeile.decode("utf-8", "replace").rstrip())

    def _frage(self, nachricht: dict, was: str, limit: float = None):
        limit = min(limit or self._limit_aufruf, self._rest)
        if limit <= 0:
            self.schliessen()
            raise FernFehler(
                "Das Gesamt-Zeitlimit deines Lieferanten ist aufgebraucht: "
                "Dein Code rechnet insgesamt zu lange.")
        try:
            self._prozess.stdin.write(json.dumps(nachricht).encode("utf-8") + b"\n")
            self._prozess.stdin.flush()
        except OSError:
            raise self._abbruch("Dein Programm hat sich beendet.") from None

        start = time.monotonic()
        try:
            zeile = self._antworten.get(timeout=limit)
        except queue.Empty:
            self.schliessen()
            raise FernFehler(
                f"Zeitlimit: {was} hat laenger als {limit:g} Sekunden "
                "gebraucht. Steckt dein Code in einer Endlosschleife?") from None
        self._rest -= time.monotonic() - start

        if zeile is None:
            raise self._abbruch("Dein Programm hat sich unerwartet beendet.")
        try:
            if not zeile.endswith(b"\n"):
                raise ValueError("Zeile zu lang")
            antwort = json.loads(zeile)
            if not isinstance(antwort, dict):
                raise ValueError("kein Objekt")
        except ValueError:
            self.schliessen()
            raise FernFehler(
                "Die Antwort deines Programms war nicht lesbar.") from None
        if not antwort.get("ok"):
            self.schliessen()
            raise FernFehler(str(antwort.get("fehler") or "Unbekannter Fehler."))
        return antwort.get("wert")

    def _abbruch(self, text: str) -> FernFehler:
        self.schliessen()
        self._stderr_leser.join(timeout=1.0)
        ausgabe = "\n".join(self._stderr)
        return FernFehler(f"{text}\n{ausgabe}".rstrip())

    def schliessen(self):
        """Beendet den Kindprozess; mehrfacher Aufruf ist unschaedlich."""
        if self._geschlossen:
            return
        self._geschlossen = True
        prozess = self._prozess
        try:
            prozess.stdin.close()
        except OSError:
            pass
        try:
            prozess.wait(timeout=1.0)
            return
        except subprocess.TimeoutExpired:
            pass
        # Haengt (z. B. Endlosschleife): erst die Sandbox-Einheit stoppen
        # lassen, dann den lokalen Prozess beenden. Auf dem Server gehoert
        # dieser root (sudo) und laesst sich von hier aus nicht killen;
        # dort wirkt das Stopp-Kommando, notfalls RuntimeMaxSec der Einheit.
        if self._stopp_kommando:
            try:
                subprocess.run(self._stopp_kommando, timeout=10,
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError):
                pass
        try:
            prozess.kill()
        except OSError:
            pass
