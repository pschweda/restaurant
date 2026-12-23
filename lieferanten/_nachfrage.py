"""Gemeinsame Nachfragehistorie für alle eigenen Lieferanten."""


class NachfrageHistorie:
    """Empirische stündliche Erwartungswerte je bekanntem Restaurant."""

    STUNDEN_PRO_TAG = 12

    def __init__(self):
        # Kumulierte Historie bleibt über alle Tage erhalten.
        self.restaurant_counts = {}
        self.hourly_counts = {}

        # Nur die Bestellungen des aktuellen Tages getrennt speichern,
        # damit unvollständige Stunden von der Prognose ausgeschlossen werden.
        self.statistik_tag = None
        self.tages_counts = {}

    def beobachte(self, auftrag, lage):
        """Jede öffentliche Auftragsvergabe genau einmal erfassen."""
        if self.statistik_tag != lage.tag:
            self.tages_counts = {}
            self.statistik_tag = lage.tag

        restaurant = tuple(auftrag.restaurant)
        stunde = auftrag.minute // 60
        key = (restaurant, stunde)

        self.restaurant_counts[restaurant] = self.restaurant_counts.get(restaurant, 0) + 1
        self.hourly_counts[key] = self.hourly_counts.get(key, 0) + 1
        self.tages_counts[key] = self.tages_counts.get(key, 0) + 1

    def prognose(self, lage):
        """Stunde -> Restaurant -> erwartete Bestellungen pro Stunde (oder None)."""
        prognose = {}
        for stunde in range(self.STUNDEN_PRO_TAG):
            prognose[stunde] = {}

            # Jeder vergangene Tag zählt auch dann als Beobachtungsperiode,
            # wenn in dieser Stunde gar keine Bestellungen eingegangen sind.
            perioden = lage.tag - 1
            abgeschlossen = lage.minute >= (stunde + 1) * 60
            if abgeschlossen:
                perioden += 1

            for restaurant in self.restaurant_counts:
                key = (restaurant, stunde)
                anzahl = self.hourly_counts.get(key, 0)

                # Nur vollständig beobachtete Stunden verwenden. Falls heute
                # noch keine Bestellung einging, gibt es nichts abzuziehen.
                if not abgeschlossen and self.statistik_tag == lage.tag:
                    anzahl -= self.tages_counts.get(key, 0)

                # None bedeutet keine vollständige Beobachtungsperiode;
                # 0.0 dagegen bedeutet beobachtete Perioden ohne Bestellungen.
                prognose[stunde][restaurant] = anzahl / perioden if perioden else None

        return prognose
