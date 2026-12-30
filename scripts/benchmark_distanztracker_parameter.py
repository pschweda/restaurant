"""Vordefinierte Gittersuche, getrennte Validierung und direkter Vergleich."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path
from statistics import mean

from benchmark_hybrid_tracker import REIN_ZUKUNFT, STARKE_GEGNER, lade, BOT_ARTEN, Motor, regeln
from mein_lieferant_radius_gewichtet_tracker_zukunft_markt import MeinLieferant as Markt
from mein_lieferant_radius_gewichtet_tracker_zukunft_individual import MeinLieferant as Individual

# Suchraum aus dem vorherigen Benchmark. Marktmodell: Pooling ist inaktiv.
MIN_N = (10, 30, 50)
CAPS = (.05, .10, .20)
POOLING = (20, 100, 200)
SUCH_SEEDS = (1401, 1402, 1403)
TEST_SEEDS = (1501, 1502, 1503, 1504, 1505)
DIREKT_SEEDS = (1601, 1602, 1603, 1604, 1605)
FELDER = ("kurs", "stark")


def konfigurationen():
    return [("referenz", "referenz", None, None, None),
            ("markt_standard", "markt", 20, .30, 50),
            ("individual_standard", "individual", 20, .30, 50)] + [
        (f"markt_{n}_{cap:.2f}", "markt", n, cap, 50)
        for n, cap in product(MIN_N, CAPS)
    ] + [
        (f"individual_{n}_{cap:.2f}_{k}", "individual", n, cap, k)
        for n, cap, k in product(MIN_N, CAPS, POOLING)
    ]


def erstelle(config, name):
    _, modell, n, cap, k = config
    if modell == "referenz":
        return lade(REIN_ZUKUNFT, name)
    basis = Markt if modell == "markt" else Individual
    # Parameter werden im Tracker bei der Initialisierung gelesen.
    klasse = type("ParameterLieferant", (basis,), {
        "DISTANZ_MIN_BEOBACHTUNGEN": n,
        "DISTANZ_STEIGUNG_MIN": -cap,
        "DISTANZ_STEIGUNG_MAX": cap,
        "POOLING_K": k,
    })
    bot = klasse()
    bot.name = name
    return bot


def lauf(job):
    config, feld, seed, tage = job
    bot = erstelle(config, "Du")
    gegner = ([BOT_ARTEN[n]() for n in ("zufall", "gier", "schlau")]
              if feld == "kurs" else [lade(n, n) for n in STARKE_GEGNER])
    zeilen = Motor([bot, *gegner], regeln.uebungsparameter(), seed).lauf(tage, ())["lieferanten"]
    du = next(z for z in zeilen if z["name"] == "Du")
    return {"config": config[0], "feld": feld, "seed": seed, "tage": tage,
            **du, "platz1": du["gewinn"] > max(z["gewinn"] for z in zeilen if z["name"] != "Du")}


def direktlauf(job):
    configs, seed = job
    bots = [erstelle(c, c[0]) for c in configs] + [BOT_ARTEN["schlau"]()]
    rows = Motor(bots, regeln.uebungsparameter(), seed).lauf(30, ())["lieferanten"]
    return {"seed": seed, "zeilen": rows}


def auswerten(configs, rows):
    basis = {(r["feld"], r["seed"]): r["gewinn"] for r in rows if r["config"] == "referenz"}
    result = []
    for c in configs:
        beobachtungen = [r for r in rows if r["config"] == c[0]]
        felder = {}
        for feld in FELDER:
            relevant = [r for r in beobachtungen if r["feld"] == feld]
            deltas = [r["gewinn"] / basis[(feld, r["seed"])] - 1 for r in relevant]
            felder[feld] = {
                "gewinn": mean(r["gewinn"] for r in relevant),
                "relativ": mean(deltas),
                "besser": sum(d > 0 for d in deltas),
                "platz1": sum(r["platz1"] for r in relevant),
            }
        result.append({"config": c, "felder": felder,
                       "score": mean(felder[f]["relativ"] for f in FELDER)})
    return sorted(result, key=lambda x: (-x["score"], x["config"][0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("Workers müssen positiv sein.")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    configs = konfigurationen()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = product(configs, FELDER, SUCH_SEEDS, [30])
        suche = []
        for i, row in enumerate(pool.map(lauf, jobs), 1):
            suche.append(row)
            if i % 30 == 0:
                print(f"Suche {i}/{len(configs)*len(FELDER)*len(SUCH_SEEDS)}", flush=True)
        ranking = auswerten(configs, suche)
        # Auswahl nur über Suchdaten. Je Feld und Seed gleicher Einfluss.
        # Standardkonfigurationen sind ebenfalls zulässige Kandidaten.
        beste = [next(x["config"] for x in ranking if x["config"][1] == modell)
                 for modell in ("markt", "individual")]
        print("Suchranking:", json.dumps(ranking[:8]), flush=True)
        print("Gewählt:", beste, flush=True)
        test_configs = list(dict.fromkeys([*configs[:3], *beste]))
        # Zwischenergebnis vor dem unabhängigen Test speichern.
        args.out.write_text(json.dumps({"suche": suche, "ranking": ranking, "beste": beste}, indent=2))
        test = list(pool.map(lauf, product(test_configs, FELDER, TEST_SEEDS, [100])))
        test_ranking = auswerten(test_configs, test)
        print("Validierung:", json.dumps(test_ranking), flush=True)
        direkt = list(pool.map(direktlauf, product([(configs[0], *beste)], DIREKT_SEEDS)))
        print("Direkt:", json.dumps(direkt), flush=True)
    args.out.write_text(json.dumps({
        "suche": suche, "ranking": ranking, "beste": beste,
        "validierung": test, "validierungsranking": test_ranking, "direkt": direkt,
    }, indent=2))


if __name__ == "__main__":
    main()
