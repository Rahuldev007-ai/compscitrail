/* Chart.js wrappers styled to CompSciTrail gold & charcoal palette */
const AdminCharts = (function () {
  const instances = {};

  function palette() {
    return {
      gold: "#A8864F",
      goldFill: "rgba(168, 134, 79, 0.14)",
      charcoal: "#1C1B19",
      soft: "#5F5B54",
      grid: "rgba(226, 222, 214, 0.55)",
    };
  }

  function createOrUpdate(canvasId, config) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || typeof Chart === "undefined") return null;
    if (instances[canvasId]) {
      instances[canvasId].destroy();
    }
    instances[canvasId] = new Chart(canvas.getContext("2d"), config);
    return instances[canvasId];
  }

  function renderTrafficChart(canvasId, series) {
    const p = palette();
    return createOrUpdate(canvasId, {
      type: "line",
      data: {
        labels: series.map(function (s) { return s.label; }),
        datasets: [
          {
            label: "Views",
            data: series.map(function (s) { return s.views; }),
            borderColor: p.gold,
            backgroundColor: p.goldFill,
            fill: true,
            tension: 0.35,
            borderWidth: 2,
          },
          {
            label: "Unique Visitors",
            data: series.map(function (s) { return s.visitors; }),
            borderColor: p.charcoal,
            backgroundColor: "transparent",
            tension: 0.35,
            borderWidth: 1.5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { boxWidth: 12 } } },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: p.grid } },
        },
      },
    });
  }

  function renderDoughnut(canvasId, labels, values) {
    const p = palette();
    return createOrUpdate(canvasId, {
      type: "doughnut",
      data: {
        labels: labels,
        datasets: [
          {
            data: values,
            backgroundColor: [p.charcoal, p.gold, "#B5AFA6", "#8A6D3B"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "68%",
      },
    });
  }

  function renderBar(canvasId, labels, values, horizontal) {
    const p = palette();
    return createOrUpdate(canvasId, {
      type: "bar",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Count",
            data: values,
            backgroundColor: p.charcoal,
            hoverBackgroundColor: p.gold,
            borderRadius: 2,
          },
        ],
      },
      options: {
        indexAxis: horizontal ? "y" : "x",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { color: p.grid } },
          y: { beginAtZero: true, grid: { color: p.grid } },
        },
      },
    });
  }

  return { renderTrafficChart, renderDoughnut, renderBar };
})();
