"""Kommandozeile: Simulation ausfuehren, Ergebnis und Replay schreiben.

Beispiele:
  python -m lieferspiel.lauf --tage 20 --seed 7
  python -m lieferspiel.lauf --submission mein_lieferant.py --name "Gruppe 3" \
      --tage 20 --seed 11 --out ergebnis.json --replay replay.json
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shlex
import sys

from . import regeln
from .bots import BOT_ARTEN
from .fern import FernFehler, FernLieferant
from .lieferant import Lieferant
from .motor import FehlerImLieferanten, Motor


def lade_submission(pfad: str, name: str) -> Lieferant:
    spec = importlib.util.spec_from_file_location("einreichung", pfad)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Kann die Abgabedatei nicht laden: {pfad}")
    modul = importlib.util.module_from_spec(spec)
    sys.modules["einreichung"] = modul
    spec.loader.exec_module(modul)
    klasse = getattr(modul, "MeinLieferant", None)
    if klasse is None:
        raise SystemExit(
            "Die Abgabedatei muss eine Klasse namens MeinLieferant enthalten.")
    if not (isinstance(klasse, type) and issubclass(klasse, Lieferant)):
        raise SystemExit(
            "MeinLieferant muss von lieferspiel.Lieferant erben.")
    lieferant = klasse()
    # getattr: Wer __init__ ueberschreibt und super().__init__() vergisst,
    # hat noch keinen Namen.
    lieferant.name = name or getattr(lieferant, "name", None) or "Einreichung"
    return lieferant


def _eindeutige_namen(lieferanten):
    gesehen = set()
    for lieferant in lieferanten:
        while lieferant.name in gesehen:
            lieferant.name += "~"
        gesehen.add(lieferant.name)


def _standard_replay_tage(tage: int):
    return sorted({1, (tage + 1) // 2, tage})


def hauptprogramm(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m lieferspiel.lauf",
        description="Essenslieferungs-Simulation ausfuehren.")
    parser.add_argument("--tage", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--geheim", help="JSON mit Marktparametern (Server)")
    parser.add_argument("--submission", help="Pfad zur Abgabedatei (.py)")
    parser.add_argument("--fern", metavar="KOMMANDO",
                        help="Einreichung laeuft als eigener Prozess: Kommando, "
                             "das 'python -m lieferspiel.kind <datei>' startet "
                             "(Sandbox-Betrieb auf dem Server)")
    parser.add_argument("--fern-stopp", metavar="KOMMANDO",
                        help="Kommando, das einen haengenden --fern-Prozess "
                             "beendet (stoppt die Sandbox-Einheit)")
    parser.add_argument("--name", help="Anzeigename der Einreichung")
    parser.add_argument("--bots", default="zufall,gier,schlau",
                        help="Komma-Liste aus: " + ",".join(BOT_ARTEN))
    parser.add_argument("--out", help="ergebnis.json hierhin schreiben")
    parser.add_argument("--replay", help="replay.json hierhin schreiben")
    parser.add_argument("--ansicht", metavar="DATEI.html",
                        help="Ergebnis und Replay als eine HTML-Datei zum "
                             "Ansehen im Browser schreiben")
    parser.add_argument("--replay-tage",
                        help="z. B. 1,10,20 oder 'alle' "
                             "(Standard: erster/mittlerer/letzter)")
    parser.add_argument("--still", action="store_true",
                        help="keine Tabelle auf stdout")
    args = parser.parse_args(argv)

    if args.submission and args.fern:
        raise SystemExit("--submission und --fern schliessen sich aus.")
    hat_einreichung = bool(args.submission or args.fern)

    lieferanten = []
    fern = None
    try:
        if args.submission:
            lieferanten.append(lade_submission(args.submission, args.name))
        elif args.fern:
            stopp = shlex.split(args.fern_stopp) if args.fern_stopp else None
            fern = FernLieferant(shlex.split(args.fern),
                                 args.name or "Einreichung",
                                 stopp_kommando=stopp)
            lieferanten.append(fern)
        return _simuliere(args, lieferanten, hat_einreichung)
    except (FernFehler, FehlerImLieferanten) as fehler:
        print(f"Fehler in der Einreichung:\n{fehler}", file=sys.stderr)
        return 1
    finally:
        if fern is not None:
            fern.schliessen()


def _simuliere(args, lieferanten, hat_einreichung: bool) -> int:
    parameter = (regeln.lade_parameter(args.geheim) if args.geheim
                 else regeln.uebungsparameter())
    for kuerzel in args.bots.split(","):
        kuerzel = kuerzel.strip().lower()
        if not kuerzel:
            continue
        if kuerzel not in BOT_ARTEN:
            raise SystemExit(f"Unbekannter Bot: {kuerzel}")
        lieferanten.append(BOT_ARTEN[kuerzel]())
    if not lieferanten:
        raise SystemExit("Weder Submission noch Bots angegeben.")
    _eindeutige_namen(lieferanten)

    if args.replay_tage == "alle":
        replay_tage = list(range(1, args.tage + 1))
    elif args.replay_tage:
        replay_tage = [int(t) for t in args.replay_tage.split(",")]
    else:
        replay_tage = _standard_replay_tage(args.tage)
    aufzeichnen = bool(args.replay or args.ansicht)

    motor = Motor(lieferanten, parameter, args.seed)
    ergebnis = motor.lauf(args.tage, replay_tage if aufzeichnen else ())
    replay = ergebnis.pop("replay")

    erster = lieferanten[0].name
    daten = {
        "ok": True,
        "tage": args.tage,
        "seed": args.seed,
        "lieferanten": [
            dict(zeile, ist_einreichung=hat_einreichung
                 and zeile["name"] == erster)
            for zeile in ergebnis["lieferanten"]
        ],
        "gewinn_pro_tag": ergebnis["gewinn_pro_tag"][erster],
        "servierquote": ergebnis["servierquote"],
    }

    if args.out:
        with open(args.out, "w", encoding="utf-8") as datei:
            json.dump(daten, datei, ensure_ascii=False, indent=1)
    if args.replay:
        with open(args.replay, "w", encoding="utf-8") as datei:
            json.dump(replay, datei, ensure_ascii=False,
                      separators=(",", ":"))
    if args.ansicht:
        from .ansicht import schreibe_html
        schreibe_html(args.ansicht, replay, daten)

    if not args.still:
        print(f"\n{args.tage} Tage, Seed {args.seed}, "
              f"Servierquote {daten['servierquote']:.0%}\n")
        print(f"{'Name':<16}{'Gewinn':>10}{'Umsatz':>10}"
              f"{'Sprit':>9}{'Auftraege':>11}")
        reihen = sorted(daten["lieferanten"],
                        key=lambda z: z["gewinn"], reverse=True)
        for zeile in reihen:
            print(f"{zeile['name']:<16}{zeile['gewinn']:>10.2f}"
                  f"{zeile['umsatz']:>10.2f}{zeile['sprit']:>9.2f}"
                  f"{zeile['auftraege']:>11}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(hauptprogramm())
