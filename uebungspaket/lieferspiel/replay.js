// Canvas-Replay eines Simulationstags: Grid, Restaurants, Kuriere, Aufträge.
(function () {
  "use strict";

  const datenDiv = document.getElementById("replay-daten");
  const leinwand = document.getElementById("feld");
  const stift = leinwand.getContext("2d");
  const tagWahl = document.getElementById("tag-wahl");
  const abspielKnopf = document.getElementById("abspielen");
  const tempoWahl = document.getElementById("tempo");
  const minutenRegler = document.getElementById("minute");
  const zeitAnzeige = document.getElementById("zeit");
  const legende = document.getElementById("legende");

  const FARBEN = ["#2563eb", "#d97706", "#dc2626", "#059669", "#7c3aed", "#db2777"];

  // Die bisherigen sechs Farben bleiben erhalten; zusätzliche Teilnehmer
  // bekommen weitere, deterministische Farben statt Wiederholungen.
  function kurierFarbe(i) {
    if (i < FARBEN.length) return FARBEN[i];
    return "hsl(" + Math.round((i * 137.508) % 360) + ", 65%, 40%)";
  }

  let daten = null;
  let tagIndex = 0;
  let minute = 0;
  let laeuft = false;
  let letzterStempel = null;

  // Zwei Betriebsarten: Auf der Plattform kommen die Daten per Abruf, in der
  // lokalen HTML-Datei des Übungspakets sind sie als REPLAY_DATEN eingebettet.
  const laden = window.REPLAY_DATEN
    ? Promise.resolve(window.REPLAY_DATEN)
    : fetch(datenDiv.dataset.url).then((antwort) => antwort.json());

  laden
    .then((geladen) => {
      daten = geladen;
      daten.tage.forEach((tag, i) => {
        const option = document.createElement("option");
        option.value = i;
        option.textContent = "Tag " + tag.tag;
        tagWahl.appendChild(option);
      });
      legendeBauen();
      tagSetzen(0);
      zeichnen();
    })
    .catch(() => {
      zeitAnzeige.textContent = "Replay konnte nicht geladen werden.";
    });

  function aktuellerTag() {
    return daten.tage[tagIndex];
  }

  function maxMinute() {
    const tag = aktuellerTag();
    let laengste = 0;
    tag.kuriere.forEach((kurier) => {
      laengste = Math.max(laengste, kurier.pfad.length - 1);
    });
    return laengste;
  }

  function tagSetzen(i) {
    tagIndex = i;
    minute = 0;
    minutenRegler.max = maxMinute();
    minutenRegler.value = 0;
  }

  function legendeBauen() {
    const tag = daten.tage[0];
    legende.innerHTML = "";
    tag.kuriere.forEach((kurier, i) => {
      const eintrag = document.createElement("span");
      const punkt = document.createElement("span");
      punkt.className = "punkt";
      punkt.style.background = kurierFarbe(i);
      eintrag.appendChild(punkt);
      eintrag.appendChild(document.createTextNode(kurier.name));
      legende.appendChild(eintrag);
    });
  }

  function zelleZuPixel(zelle) {
    const n = daten.grid[0];
    const schritt = leinwand.width / (n + 1);
    return [(zelle[0] + 1) * schritt, leinwand.height - (zelle[1] + 1) * schritt];
  }

  function zeichnen() {
    if (!daten) return;
    const tag = aktuellerTag();
    const n = daten.grid[0];
    const schritt = leinwand.width / (n + 1);
    stift.clearRect(0, 0, leinwand.width, leinwand.height);

    // Gitter
    stift.strokeStyle = "#eef0f3";
    stift.lineWidth = 1;
    for (let i = 0; i < n; i++) {
      const p = (i + 1) * schritt;
      stift.beginPath();
      stift.moveTo(p, schritt);
      stift.lineTo(p, leinwand.height - schritt);
      stift.stroke();
      stift.beginPath();
      stift.moveTo(schritt, p);
      stift.lineTo(leinwand.width - schritt, p);
      stift.stroke();
    }

    // Restaurants
    stift.fillStyle = "#f59e0b";
    daten.restaurants.forEach((ort) => {
      const [x, y] = zelleZuPixel(ort);
      stift.fillRect(x - 5, y - 5, 10, 10);
    });

    // Aufträge der letzten Minuten einblenden
    const m = Math.floor(minute);
    tag.auftraege.forEach((auftrag) => {
      if (auftrag.minute <= m && m < auftrag.minute + 8) {
        const [rx, ry] = zelleZuPixel(auftrag.restaurant);
        const [zx, zy] = zelleZuPixel(auftrag.ziel);
        stift.strokeStyle = auftrag.gewinner ? "#05966966" : "#9ca3af66";
        stift.lineWidth = 1.5;
        stift.beginPath();
        stift.moveTo(rx, ry);
        stift.lineTo(zx, zy);
        stift.stroke();
        stift.beginPath();
        stift.arc(rx, ry, 9, 0, 2 * Math.PI);
        stift.stroke();
      }
    });

    // Kuriere; stehen mehrere auf derselben Zelle, werden die Namen gestapelt.
    const belegt = {};
    tag.kuriere.forEach((kurier, i) => {
      const index = Math.min(m, kurier.pfad.length - 1);
      if (index < 0) return;
      const zelle = kurier.pfad[index];
      const schluessel = zelle[0] + "," + zelle[1];
      const stapel = belegt[schluessel] || 0;
      belegt[schluessel] = stapel + 1;
      const [x, y] = zelleZuPixel(zelle);
      stift.fillStyle = kurierFarbe(i);
      stift.beginPath();
      stift.arc(x, y, 7, 0, 2 * Math.PI);
      stift.fill();
      stift.fillStyle = "#1f2430";
      stift.font = "11px system-ui, sans-serif";
      stift.fillText(kurier.name, x + 9, y - 7 - 12 * stapel);
    });

    zeitAnzeige.textContent = "Tag " + tag.tag + " · Minute " + m;
    minutenRegler.value = m;
  }

  function schleife(stempel) {
    if (!laeuft) return;
    if (letzterStempel !== null) {
      const dt = (stempel - letzterStempel) / 1000;
      minute += dt * parseFloat(tempoWahl.value);
      if (minute >= maxMinute()) {
        minute = maxMinute();
        abspielenStoppen();
      }
      zeichnen();
    }
    letzterStempel = stempel;
    if (laeuft) requestAnimationFrame(schleife);
  }

  function abspielenStarten() {
    if (minute >= maxMinute()) minute = 0;
    laeuft = true;
    letzterStempel = null;
    abspielKnopf.textContent = "⏸";
    requestAnimationFrame(schleife);
  }

  function abspielenStoppen() {
    laeuft = false;
    abspielKnopf.textContent = "▶";
  }

  abspielKnopf.addEventListener("click", () => {
    if (laeuft) abspielenStoppen();
    else abspielenStarten();
  });

  tagWahl.addEventListener("change", () => {
    abspielenStoppen();
    tagSetzen(parseInt(tagWahl.value, 10));
    zeichnen();
  });

  minutenRegler.addEventListener("input", () => {
    abspielenStoppen();
    minute = parseFloat(minutenRegler.value);
    zeichnen();
  });
})();
