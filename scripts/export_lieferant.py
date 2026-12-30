"""Lokale Hilfsfunktion: eine eigenständige Kurs-Abgabedatei erzeugen."""
import argparse
from pathlib import Path


IMPORTZEILE = "from _nachfrage import NachfrageHistorie"
STANDORT_IMPORT = "from _standortoptimierung import optimale_warteposition"
STATISTIK_IMPORT = "from _statistikpreis import StatistikPreisLieferant"
GEWICHTET_IMPORT = "from mein_lieferant_radius_gewichtet import MeinLieferant as GewichteterRadius"
LEERLAUF_IMPORT = "from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf import MeinLieferant as StatistikLeerlauf"
HYBRID_IMPORT = "from mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker import MeinLieferant as HybridTracker"
REINER_TRACKER_IMPORT = "from mein_lieferant_radius_gewichtet_tracker import MeinLieferant as ReinerTracker"
DISTANZ_IMPORT = "from _distanztracker import DistanzPreisLieferant"
STANDALONE_IMPORT = "from mein_lieferant_radius_gewichtet_tracker_zukunft_standalone import MeinLieferant as ZukunftTracker, KonkurrenzTracker"
TRACKER_IMPORT = "from mein_lieferant_tracker import MeinLieferant as Tracker"


def exportiere(quelle, ziel):
    # Die gemeinsame Klasse aus dem Lieferantenordner in die Kopie einbetten.
    # Die Originalstrategie und das Hilfsmodul bleiben unverändert.
    quelle = Path(quelle).resolve()
    ziel = Path(ziel).resolve()
    modul = quelle.parent / "_nachfrage.py"
    if ziel in (quelle, modul.resolve()) or ziel.parent == quelle.parent:
        raise ValueError("Exportziel muss außerhalb des Lieferantenordners liegen.")
    code = quelle.read_text(encoding="utf-8")
    # Eigenständige Strategien ohne Hilfsmodul bleiben ebenfalls exportierbar.

    # Die bekannten gemeinsamen Importe durch den jeweiligen Quellcode ersetzen.
    # Die exportierte Strategie selbst benötigt keinen Dateizugriff.
    for importzeile, dateiname, suffix in (
        (DISTANZ_IMPORT, "_distanztracker.py", ""),
        (STANDALONE_IMPORT, "mein_lieferant_radius_gewichtet_tracker_zukunft_standalone.py",
         "\nZukunftTracker = MeinLieferant"),
        (HYBRID_IMPORT, "mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf_tracker.py",
         "\nHybridTracker = MeinLieferant"),
        (LEERLAUF_IMPORT, "mein_lieferant_radius_gewichtet_erwartung_kapazitaet_leerlauf.py",
         "\nStatistikLeerlauf = MeinLieferant"),
        (REINER_TRACKER_IMPORT, "mein_lieferant_radius_gewichtet_tracker.py",
         "\nReinerTracker = MeinLieferant"),
        (TRACKER_IMPORT, "mein_lieferant_tracker.py", "\nTracker = MeinLieferant"),
        (STATISTIK_IMPORT, "_statistikpreis.py", ""),
        (GEWICHTET_IMPORT, "mein_lieferant_radius_gewichtet.py",
         "\nGewichteterRadius = MeinLieferant"),
        (IMPORTZEILE, "_nachfrage.py", ""),
        (STANDORT_IMPORT, "_standortoptimierung.py", ""),
    ):
        if importzeile in code.splitlines():
            if code.splitlines().count(importzeile) != 1:
                raise ValueError(f"Mehrfacher Import: {importzeile}")
            helper = (quelle.parent / dateiname).read_text(encoding="utf-8")
            code = code.replace(importzeile, "# Eingebetteter Baustein: " + dateiname + "\n" + helper.rstrip() + suffix, 1)
    compile(code, str(ziel), "exec")
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(code, encoding="utf-8")
    return ziel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quelle", type=Path, help="Strategiedatei aus lieferanten/")
    parser.add_argument("--out", type=Path, help="Zielpfad der Einzeldatei")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    ziel = args.out or root / "artifacts" / "abgabe" / args.quelle.name
    print(exportiere(args.quelle, ziel))


if __name__ == "__main__":
    main()
