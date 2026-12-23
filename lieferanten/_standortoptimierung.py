"""Gemeinsame Standortbewertung für dynamische Radius-Lieferanten."""


def distanz(a, b):
    # Manhattan-Distanz ohne zusätzliche Importe aus dem Kurspaket.
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def nachfrage_im_zeitfenster(prognose, minute, prognose_minuten=60):
    """Erwartete Bestellungen im nächsten Zeitfenster je Restaurant."""
    # Keine Nachfrage nach Minute 720; die nächste Nacht nicht mitbewerten.
    start = max(0, minute)
    ende = min(720, start + prognose_minuten)
    nachfrage = {}
    for stunde, restaurants in prognose.items():
        # Anteilig auch die nächste Stunde berücksichtigen (z. B. 20 + 40 Min.).
        minuten = max(0, min(ende, (stunde + 1) * 60) - max(start, stunde * 60))
        if not minuten:
            continue
        for restaurant, erwartung in restaurants.items():
            # None = noch keine vollständig beobachtete Stunde; nicht als
            # gemessene Null interpretieren. Unbekannte Werte liefern kein Signal.
            if erwartung is not None:
                nachfrage[restaurant] = nachfrage.get(restaurant, 0.0) + erwartung * minuten / 60
    return nachfrage


def optimale_warteposition(prognose, lage, radius, distanzgewicht=0.0,
                           prognose_minuten=60, fallback=(10, 10)):
    """Maximiere erwartete (optional distanzgewichtete) Bestellungen im Radius."""
    nachfrage = nachfrage_im_zeitfenster(prognose, lage.minute, prognose_minuten)
    # Ohne Nachfrage nach Tagesende keine unnötige Wartefahrt einplanen.
    if lage.minute >= 720:
        return lage.position
    if not any(wert > 0 for wert in nachfrage.values()):
        # Kaltstart: ohne positives Nachfragesignal bisherige Warteposition.
        return fallback

    # Jede Zelle bewerten: nur Restaurants im eigenen Gebotsradius zählen.
    # Für die gewichtete Variante zählt ein nahes Restaurant stärker.
    scores = [[0.0] * 20 for _ in range(20)]
    for (rx, ry), erwartung in nachfrage.items():
        if erwartung <= 0:
            continue
        # Nur die Manhattan-Raute um das Restaurant durchlaufen; außerhalb
        # ist der Beitrag null. Koordinaten auf die Stadtgrenzen beschränken.
        for x in range(max(0, rx - radius), min(19, rx + radius) + 1):
            rest = radius - abs(x - rx)
            for y in range(max(0, ry - rest), min(19, ry + rest) + 1):
                d = abs(x - rx) + abs(y - ry)
                scores[x][y] += erwartung / (1 + distanzgewicht * d)

    # Bei gleichem Score die nächstgelegene Position wählen. Letzte
    # Gleichstände werden deterministisch über die Koordinaten aufgelöst.
    return max(((x, y) for x in range(20) for y in range(20)),
               key=lambda p: (round(scores[p[0]][p[1]], 12),
                              -distanz(lage.position, p), -p[0], -p[1]))
