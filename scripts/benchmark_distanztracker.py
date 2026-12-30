"""Vergleiche die Distanzmodelle mit dem bisherigen Zukunfts-Tracker."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from benchmark_hybrid_tracker import REIN_ZUKUNFT, STARKE_GEGNER, lade, BOT_ARTEN, Motor, regeln

VARIANTEN = {
    "referenz": REIN_ZUKUNFT,
    "markt": REIN_ZUKUNFT + "_markt",
    "individual": REIN_ZUKUNFT + "_individual",
}


def lauf(job):
    name, seed, tage, szenario = job
    if szenario == "direkt":
        bots = [lade(datei, variante) for variante, datei in VARIANTEN.items()]
        bots.append(BOT_ARTEN["schlau"]())
    else:
        bot = lade(VARIANTEN[name], "Du")
        gegner = ([BOT_ARTEN[n]() for n in ("zufall", "gier", "schlau")]
                  if szenario == "kurs" else [lade(n, n) for n in STARKE_GEGNER])
        bots = [bot, *gegner]
    zeilen = Motor(bots, regeln.uebungsparameter(), seed).lauf(tage, ())["lieferanten"]
    if szenario == "direkt":
        return {n: (next(z for z in zeilen if z["name"] == n),
                    next(z["gewinn"] for z in zeilen if z["name"] == n)
                    > max(z["gewinn"] for z in zeilen if z["name"] != n))
                for n in VARIANTEN}
    du = next(z for z in zeilen if z["name"] == "Du")
    return {name: (du, du["gewinn"] > max(z["gewinn"] for z in zeilen if z["name"] != "Du"))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tage", type=int, default=30)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1101, 1102, 1103, 1104, 1105])
    parser.add_argument("--szenario", choices=("kurs", "stark", "direkt"), default="kurs")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.tage < 1 or args.workers < 1:
        parser.error("Tage/Workers müssen positiv sein.")
    namen = [None] if args.szenario == "direkt" else list(VARIANTEN)
    jobs = list(product(namen, args.seeds, [args.tage], [args.szenario]))
    if args.workers == 1:
        resultate = list(map(lauf, jobs))
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            resultate = list(pool.map(lauf, jobs))
    print(f"Szenario {args.szenario}; {args.tage} Tage; Seeds {args.seeds}")
    print("Variante;Gewinn;Umsatz;Sprit;Auftraege;Siege;Gewinne je Seed")
    for name in VARIANTEN:
        rows = [r[name] for r in resultate if name in r]
        zahlen = [f"{mean(r[0][k] for r in rows):.2f}" for k in ("gewinn", "umsatz", "sprit", "auftraege")]
        print(";".join([name, *zahlen, str(sum(r[1] for r in rows)),
                        ",".join(str(r[0]["gewinn"]) for r in rows)]))


if __name__ == "__main__":
    main()
