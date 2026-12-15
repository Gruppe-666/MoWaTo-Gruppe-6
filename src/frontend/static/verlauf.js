/*
  verlauf.js: zeichnet auf der Detailseite die Diagramme mit Chart.js.

  Ablauf:
  1. app.py und anzeige.py bereiten die Daten in Python auf (welche
     Zeitpunkte, welche Werte, welche Grenzwerte) und schreiben sie als JSON
     in <script id="verlauf-daten"> auf die Seite.
  2. Dieses Skript liest das JSON und zeichnet für jede Reihe ein Diagramm
     in das <canvas data-reihe="...">.
  Gerechnet wird hier nichts. Das ist Absicht: Python lässt sich mit pytest
  testen, dieses Skript nicht.

  Doku zu Chart.js: https://www.chartjs.org/docs/latest/
*/

"use strict";

// Liest eine Farbe aus den CSS-Variablen in stil.css, z. B. "--ok-balken".
// So haben die Diagramme dieselben Farben wie die Seite, auch im Dunkelmodus.
function cssFarbe(name) {
  return getComputedStyle(document.documentElement)
    .getPropertyValue(name)
    .trim();
}

// Eine waagerechte, gestrichelte Linie für einen Grenzwert. Chart.js kennt
// dafür kein eigenes Element. Wir zeichnen einfach eine zweite Linie, die an
// jedem Zeitpunkt denselben Wert hat.
function grenzwertLinie(name, wert, anzahl, farbe) {
  return {
    label: name,
    data: new Array(anzahl).fill(wert),
    borderColor: farbe,
    borderDash: [6, 4], // 6 Punkte Strich, 4 Punkte Lücke
    borderWidth: 1.5,
    pointRadius: 0, // keine Punkte auf der Linie
    pointHoverRadius: 0,
    fill: false,
  };
}

function zeichneDiagramm(canvas, zeitpunkte, reihe) {
  const linien = [
    {
      label: reihe.name,
      data: reihe.werte,
      borderColor: cssFarbe("--akzent"),
      backgroundColor: cssFarbe("--akzent-flaeche"),
      borderWidth: 2,
      fill: true, // Fläche unter der Linie leicht einfärben
      tension: 0.25, // leicht gerundete Linie statt Zickzack
      // Viele Punkte: nur die Linie zeigen, Punkte erst beim Zeigen mit der Maus.
      pointRadius: reihe.werte.length > 60 ? 0 : 2.5,
      spanGaps: false, // fehlende Werte (null) als Lücke zeigen
    },
  ];
  if (reihe.softlimit !== null) {
    linien.push(
      grenzwertLinie("Softlimit", reihe.softlimit, zeitpunkte.length,
        cssFarbe("--soft-balken"))
    );
  }
  if (reihe.hardlimit !== null) {
    linien.push(
      grenzwertLinie("Hardlimit", reihe.hardlimit, zeitpunkte.length,
        cssFarbe("--hard-balken"))
    );
  }

  // Bei Prozent immer von 0 bis 100, damit man Diagramme vergleichen kann.
  const y = { beginAtZero: true, grid: { color: cssFarbe("--rand") } };
  if (reihe.einheit === "%") {
    y.max = 100;
  }

  // new Chart(...) kommt aus chart.umd.min.js, das vor diesem Skript lädt.
  new Chart(canvas, {
    type: "line",
    data: { labels: zeitpunkte, datasets: linien },
    options: {
      responsive: true,
      maintainAspectRatio: false, // Höhe kommt aus .diagramm-flaeche (CSS)
      animation: false, // ruhiger beim Neuladen
      interaction: { mode: "index", intersect: false },
      scales: {
        x: {
          ticks: { maxTicksLimit: 6, color: cssFarbe("--text-leise") },
          grid: { display: false },
        },
        y: { ...y, ticks: { color: cssFarbe("--text-leise") } },
      },
      plugins: {
        legend: { display: false }, // Titel steht schon in <figcaption>
        tooltip: {
          callbacks: {
            // Wert mit Einheit im Tooltip, z. B. "CPU: 35 %".
            label: (eintrag) =>
              `${eintrag.dataset.label}: ${eintrag.formattedValue} ${reihe.einheit}`,
          },
        },
      },
    },
  });
}

function starteVerlauf() {
  const datenElement = document.getElementById("verlauf-daten");
  // Ohne Messungen im Zeitraum gibt es keine Daten und nichts zu zeichnen.
  // typeof Chart: Konnte die Bibliothek nicht laden, bleibt die Tabelle.
  if (datenElement === null || typeof Chart === "undefined") {
    return;
  }
  const daten = JSON.parse(datenElement.textContent);
  for (const canvas of document.querySelectorAll("canvas[data-reihe]")) {
    const reihe = daten.reihen[Number(canvas.dataset.reihe)];
    zeichneDiagramm(canvas, daten.zeitpunkte, reihe);
  }
}

starteVerlauf();
