# Restaurant — Food Delivery: Location and Pricing

University Python final project. Objective: maximize delivery revenue minus fuel costs in unknown competitive markets.

## Setup
Python 3.10+; no third-party dependencies. Obtain the official practice package separately and extract its files into `practice/`. Copy `mein_lieferant.py` into that directory, then run from there:

```powershell
python spiel_lokal.py mein_lieferant.py
python spiel_lokal.py mein_lieferant.py --tage 100
```

Run isolated contract tests from the repository root with `python -m unittest discover -s tests -v`. These use a mock interface, not the official simulator.

## Submission
Upload only `mein_lieferant.py`. It must define `MeinLieferant(Lieferant)` with `preis_fuer`, `warteposition`, and `auftrag_vergeben`. No files, network, threads, or external dependencies in the submitted code. Limits: 2 seconds per call, 45 seconds total. Platform: https://bangouro.com/kurs (10 uploads/group/day).

## Development
Start from a transparent cost-plus baseline; measure profit, revenue, fuel and orders before tuning. Compare 100-day runs; keep parameters and results in experiment notes. Learn demand and competition from public observations only. Never hardcode practice-city coordinates or peak times. See `docs/strategy.md`.

## Status
Initial implementation is provisional until tested with the official practice package. Presentation: 2027-02-01; code deadline not yet announced in the supplied case. Q&A: 2026-12-14.
