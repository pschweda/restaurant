"""Gepaarter Tracker-Gewichtstest, außerhalb der Abgabedatei."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "uebungspaket"))
sys.path.insert(0, str(ROOT / "lieferanten"))
from lieferspiel import regeln
from lieferspiel.bots import BOT_ARTEN
from lieferspiel.lauf import lade_submission
from lieferspiel.motor import Motor

STRATEGIE = "mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker"
ZUKUNFT = STRATEGIE + "_zukunft"
DYNAMISCH = STRATEGIE + "_dynamisch"
REIN = "mein_lieferant_radius_gewichtet_tracker"
FEST = "mein_lieferant_radius_gewichtet"
KAPAZITAET = "mein_lieferant_radius_gewichtet_erwartung_kapazitaet"
STARKE_GEGNER = (
    "mein_lieferant_radius_gewichtet",
    "mein_lieferant_radius_gewichtet_winstreak",
    "mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf",
)


def lade(name, anzeige):
    return lade_submission(str(ROOT / "lieferanten" / (name + ".py")), anzeige,
                           modulname="benchmark_" + name, lokale_importe=True)


def lauf(job):
    gewicht, seed, tage, szenario = job
    if gewicht == "zukunft":
        bot = lade(ZUKUNFT, "Du")
    elif gewicht == "dynamisch":
        bot = lade(DYNAMISCH, "Du")
    elif gewicht == "rein":
        bot = lade(REIN, "Du")
    elif gewicht == "fest":
        bot = lade(FEST, "Du")
    elif gewicht == "kapazitaet":
        bot = lade(KAPAZITAET, "Du")
    else:
        bot = lade(STRATEGIE, "Du")
        bot.TRACKER_GEWICHT = gewicht
    gegner = ([BOT_ARTEN[n]() for n in ("zufall", "gier", "schlau")]
              if szenario == "kurs" else [lade(n, n) for n in STARKE_GEGNER])
    zeilen = Motor([bot, *gegner], regeln.uebungsparameter(), seed).lauf(tage, ())["lieferanten"]
    du = next(z for z in zeilen if z["name"] == "Du")
    platz1 = du["gewinn"] > max(z["gewinn"] for z in zeilen if z["name"] != "Du")
    return gewicht, seed, du, platz1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tage", type=int, default=20)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    parser.add_argument("--gewichte", type=float, nargs="+", default=[0, .25, .50, .75, 1])
    parser.add_argument("--szenario", choices=("kurs", "stark"), default="kurs")
    parser.add_argument("--rein", action="store_true", help="Reinen Tracker ohne Preisstatistik mitprüfen.")
    parser.add_argument("--fest", action="store_true", help="Gewichteten Radius mit fester Marge mitprüfen.")
    parser.add_argument("--kapazitaet", action="store_true", help="Statistik ohne Stillstandsregel mitprüfen.")
    parser.add_argument("--zukunft", action="store_true", help="Hybrid mit Zukunftsradius mitprüfen.")
    parser.add_argument("--dynamisch", action="store_true", help="Hybrid mit dynamischem Trackergewicht mitprüfen.")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.tage < 1 or args.workers < 1 or any(not 0 <= w <= 1 for w in args.gewichte):
        parser.error("Tage/Workers positiv, Gewichte zwischen 0 und 1.")
    varianten = [*args.gewichte]
    for aktiv, name in ((args.rein, "rein"), (args.fest, "fest"),
                        (args.kapazitaet, "kapazitaet"), (args.zukunft, "zukunft"),
                        (args.dynamisch, "dynamisch")):
        if aktiv:
            varianten.append(name)
    jobs = list(product(varianten, args.seeds, [args.tage], [args.szenario]))
    if args.workers == 1:
        resultate = list(map(lauf, jobs))
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            resultate = list(pool.map(lauf, jobs))
    print(f"Szenario {args.szenario}; {args.tage} Tage; Seeds {args.seeds}")
    print("Gewicht;Gewinn;Umsatz;Sprit;Auftraege;Siege;Gewinne je Seed")
    for w in varianten:
        rows = [r for r in resultate if r[0] == w]
        zahlen = [f"{mean(r[2][k] for r in rows):.2f}" for k in ("gewinn", "umsatz", "sprit", "auftraege")]
        print(";".join([str(w), *zahlen, str(sum(r[3] for r in rows)),
                        ",".join(str(r[2]["gewinn"]) for r in rows)]))


if __name__ == "__main__":
    main()
