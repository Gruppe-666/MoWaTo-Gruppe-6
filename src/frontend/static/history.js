/*
  history.js: draws the charts on the detail page with Chart.js.

  How it works:
  1. app.py and display.py prepare the data in Python (which timestamps,
     which values, which thresholds) and write it as JSON into
     <script id="history-data"> on the page.
  2. This script reads the JSON and draws a chart for every series into
     the <canvas data-series="...">.
  Nothing is calculated here. That is on purpose: Python can be tested with
  pytest, this script cannot.

  Chart.js docs: https://www.chartjs.org/docs/latest/
*/

"use strict";

// Reads a colour from the CSS variables in style.css, e.g. "--ok-bar".
// That way the charts have the same colours as the page, in dark mode too.
function cssColour(name) {
  return getComputedStyle(document.documentElement)
    .getPropertyValue(name)
    .trim();
}

// A horizontal dashed line for a threshold. Chart.js has no element of its
// own for this. We simply draw a second line that has the same value at
// every timestamp.
function thresholdLine(name, value, count, colour) {
  return {
    label: name,
    data: new Array(count).fill(value),
    borderColor: colour,
    borderDash: [6, 4], // 6 points dash, 4 points gap
    borderWidth: 1.5,
    pointRadius: 0, // no points on the line
    pointHoverRadius: 0,
    fill: false,
    // Chart.js draws datasets with a LOWER order on top of those with a
    // higher order. The limit lines get order 0 (on top), so the filled
    // area of the measurement (order 1) cannot cover them.
    order: 0,
  };
}

function drawChart(canvas, timestamps, series) {
  const lines = [
    {
      label: series.name,
      data: series.values,
      borderColor: cssColour("--accent"),
      backgroundColor: cssColour("--accent-surface"),
      borderWidth: 2,
      fill: true, // lightly colour the area below the line
      tension: 0.25, // slightly rounded line instead of zigzag
      // Many points: only show the line, points only when hovering.
      pointRadius: series.values.length > 60 ? 0 : 2.5,
      spanGaps: false, // show missing values (null) as a gap
      // Drawn below the limit lines (see thresholdLine), so the filled area
      // does not hide them.
      order: 1,
    },
  ];
  if (series.soft_limit !== null) {
    lines.push(
      thresholdLine("Soft limit", series.soft_limit, timestamps.length,
        cssColour("--soft-bar"))
    );
  }
  if (series.hard_limit !== null) {
    lines.push(
      thresholdLine("Hard limit", series.hard_limit, timestamps.length,
        cssColour("--hard-bar"))
    );
  }

  // For percentages always from 0 to 100, so that charts can be compared.
  const y = { beginAtZero: true, grid: { color: cssColour("--border") } };
  if (series.unit === "%") {
    y.max = 100;
  }

  // new Chart(...) comes from chart.umd.min.js, which loads before this script.
  new Chart(canvas, {
    type: "line",
    data: { labels: timestamps, datasets: lines },
    options: {
      responsive: true,
      maintainAspectRatio: false, // height comes from .chart-area (CSS)
      animation: false, // calmer when reloading
      interaction: { mode: "index", intersect: false },
      scales: {
        x: {
          ticks: { maxTicksLimit: 6, color: cssColour("--text-muted") },
          grid: { display: false },
        },
        y: { ...y, ticks: { color: cssColour("--text-muted") } },
      },
      plugins: {
        legend: { display: false }, // the title is already in <figcaption>
        tooltip: {
          callbacks: {
            // Value with unit in the tooltip, e.g. "CPU: 35 %".
            label: (entry) =>
              `${entry.dataset.label}: ${entry.formattedValue} ${series.unit}`,
          },
        },
      },
    },
  });
}

function startHistory() {
  const dataElement = document.getElementById("history-data");
  // Without measurements in the range there is no data and nothing to draw.
  // typeof Chart: if the library could not load, the table stays.
  if (dataElement === null || typeof Chart === "undefined") {
    return;
  }
  const data = JSON.parse(dataElement.textContent);
  for (const canvas of document.querySelectorAll("canvas[data-series]")) {
    const series = data.series[Number(canvas.dataset.series)];
    drawChart(canvas, data.timestamps, series);
  }
}

startHistory();
