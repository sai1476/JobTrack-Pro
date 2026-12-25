/* ==========================================================================
   JobTrack Pro — Dashboard Charts (Chart.js) & Quick Status Update Modal
   ========================================================================== */

(function () {
  'use strict';

  const statusChartEl = document.getElementById('statusDistributionChart');
  const activityChartEl = document.getElementById('activityOverTimeChart');
  const dataEl = document.getElementById('dashboardChartData');

  let dashboardData = null;
  if (dataEl) {
    try {
      dashboardData = JSON.parse(dataEl.textContent || '{}');
    } catch (_err) {
      dashboardData = null;
    }
  }

  // Smooth scroll when navigating directly to /analytics
  if (document.body.getAttribute('data-focus-analytics') === 'true') {
    const analyticsSection = document.getElementById('analyticsSection');
    if (analyticsSection) {
      setTimeout(() => analyticsSection.scrollIntoView({ behavior: 'smooth', block: 'start' }), 120);
    }
  }

  // Center text plugin for doughnut chart
  const centerTotalPlugin = {
    id: 'centerTotalPlugin',
    afterDraw(chart) {
      if (chart.config.type !== 'doughnut') return;
      const { ctx, chartArea } = chart;
      if (!chartArea) return;

      const total = chart.data.datasets[0].data.reduce((sum, val) => sum + Number(val || 0), 0);
      const centerX = (chartArea.left + chartArea.right) / 2;
      const centerY = (chartArea.top + chartArea.bottom) / 2;

      ctx.save();
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';

      ctx.font = '700 28px Inter, -apple-system, sans-serif';
      ctx.fillStyle = '#0f172a';
      ctx.fillText(String(total), centerX, centerY - 8);

      ctx.font = '500 11px Inter, -apple-system, sans-serif';
      ctx.fillStyle = '#64748b';
      ctx.fillText('Total Apps', centerX, centerY + 15);
      ctx.restore();
    },
  };

  let statusChartInstance = null;
  let activityChartInstance = null;
  let currentActivityType = 'bar';

  function renderStatusChart(distribution) {
    if (!statusChartEl || typeof Chart === 'undefined' || !Array.isArray(distribution)) return;

    const labels = distribution.map((d) => d.status);
    const values = distribution.map((d) => d.count);
    const colors = distribution.map((d) => d.color);

    if (statusChartInstance) statusChartInstance.destroy();

    statusChartInstance = new Chart(statusChartEl, {
      type: 'doughnut',
      data: {
        labels,
        datasets: [
          {
            data: values,
            backgroundColor: colors,
            borderColor: '#ffffff',
            borderWidth: 3,
            hoverOffset: 5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '70%',
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#0f172a',
            titleFont: { family: 'Inter, sans-serif', size: 12, weight: '600' },
            bodyFont: { family: 'Inter, sans-serif', size: 12 },
            padding: 10,
            cornerRadius: 8,
            callbacks: {
              label(ctx) {
                const total = ctx.dataset.data.reduce((a, b) => a + b, 0) || 1;
                const val = Number(ctx.parsed || 0);
                const pct = Math.round((val / total) * 100);
                return ` ${ctx.label}: ${val} (${pct}%)`;
              },
            },
          },
        },
      },
      plugins: [centerTotalPlugin],
    });
  }

  function renderActivityChart(activity, chartType) {
    if (!activityChartEl || typeof Chart === 'undefined' || !activity) return;

    const type = chartType || currentActivityType;
    currentActivityType = type;

    if (activityChartInstance) activityChartInstance.destroy();

    const maxVal = Math.max(...(activity.values || [0]), 1);
    const suggestedMax = maxVal <= 4 ? 5 : Math.ceil(maxVal * 1.25);

    const dataset =
      type === 'line'
        ? {
            label: 'Applications Submitted',
            data: activity.values,
            borderColor: '#2563eb',
            backgroundColor: 'rgba(37, 99, 235, 0.1)',
            borderWidth: 2.5,
            fill: true,
            tension: 0.35,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: '#ffffff',
            pointBorderColor: '#2563eb',
            pointBorderWidth: 2.5,
          }
        : {
            label: 'Applications Submitted',
            data: activity.values,
            backgroundColor: '#2563eb',
            hoverBackgroundColor: '#1d4ed8',
            borderRadius: 6,
            borderSkipped: false,
            maxBarThickness: 42,
          };

    activityChartInstance = new Chart(activityChartEl, {
      type,
      data: {
        labels: activity.labels,
        datasets: [dataset],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#0f172a',
            titleFont: { family: 'Inter, sans-serif', size: 12, weight: '600' },
            bodyFont: { family: 'Inter, sans-serif', size: 12 },
            padding: 10,
            cornerRadius: 8,
            callbacks: {
              label(ctx) {
                const count = Number(ctx.parsed.y || 0);
                return ` ${count} ${count === 1 ? 'application' : 'applications'}`;
              },
            },
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: {
              color: '#64748b',
              font: { family: 'Inter, sans-serif', size: 12 },
            },
            border: { color: '#e2e8f0' },
          },
          y: {
            beginAtZero: true,
            suggestedMax,
            ticks: {
              stepSize: maxVal <= 6 ? 1 : undefined,
              precision: 0,
              color: '#64748b',
              font: { family: 'Inter, sans-serif', size: 12 },
            },
            grid: { color: '#f1f5f9' },
            border: { display: false },
          },
        },
      },
    });
  }

  // Initialize charts only when real data is present
  if (dashboardData && !dashboardData.is_empty) {
    renderStatusChart(dashboardData.distribution);
    renderActivityChart(dashboardData.activity, 'bar');
  }

  // Chart Bar / Line toggle
  document.querySelectorAll('[data-activity-type]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!dashboardData || dashboardData.is_empty) return;
      document.querySelectorAll('[data-activity-type]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      renderActivityChart(dashboardData.activity, btn.getAttribute('data-activity-type'));
    });
  });

  // Quick Status Update modal trigger from Quick Actions panel
  const openStatusBtn = document.getElementById('openQuickStatusModal');
  if (openStatusBtn) {
    openStatusBtn.addEventListener('click', () => window.openModal('quickStatusModal'));
  }

  // Sync the quick-status modal form action URL & current status when user picks an application
  const appSelect = document.getElementById('quickStatusAppSelect');
  const statusSelect = document.getElementById('quickStatusValueSelect');
  const quickStatusForm = document.getElementById('quickStatusForm');

  function syncQuickStatusForm() {
    if (!appSelect || !quickStatusForm) return;
    const selectedOption = appSelect.options[appSelect.selectedIndex];
    if (!selectedOption) return;
    const appId = selectedOption.value;
    const currentStatus = selectedOption.getAttribute('data-current-status');
    quickStatusForm.setAttribute('action', `/applications/${appId}/status`);
    if (statusSelect && currentStatus) {
      statusSelect.value = currentStatus;
    }
  }

  if (appSelect) {
    syncQuickStatusForm();
    appSelect.addEventListener('change', syncQuickStatusForm);
  }
})();
