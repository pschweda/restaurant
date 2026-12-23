"""Lokale Hilfsfunktion: eine eigenständige Kurs-Abgabedatei erzeugen."""
import argparse
from pathlib import Path


IMPORTZEILE = "from _nachfrage import NachfrageHistorie"


def exportiere(quelle, ziel):
    # Die gemeinsame Klasse aus dem Lieferantenordner in die Kopie einbetten.
    # Die Originalstrategie und das Hilfsmodul bleiben unverändert.
    quelle = Path(quelle).resolve()
    ziel = Path(ziel).resolve()
    modul = quelle.parent / "_nachfrage.py"
    if ziel in (quelle, modul.resolve()) or ziel.parent == quelle.parent:
        raise ValueError("Exportziel muss außerhalb des Lieferantenordners liegen.")
    code = quelle.read_text(encoding="utf-8")
    if code.splitlines().count(IMPORTZEILE) != 1:
        raise ValueError("Genau ein Import von NachfrageHistorie wird erwartet.")

    # Nur der bekannte gemeinsame Import wird ersetzt; keine Dateien werden
    # von der exportierten Strategie selbst benötigt oder gelesen.
    helper = modul.read_text(encoding="utf-8")
    code = code.replace(IMPORTZEILE, "# Eingebetteter Nachfragebaustein für die Kursabgabe\n" + helper.rstrip(), 1)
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
