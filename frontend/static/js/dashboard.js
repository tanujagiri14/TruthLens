/**
 * TruthLens — Analytics & Performance Dashboard Controller (dashboard.js)
 * Fetches MongoDB telemetry and model benchmarks, renders Chart.js visualizations,
 * populates confusion matrices and vocabulary indicator breakdowns.
 */

document.addEventListener('DOMContentLoaded', () => {
  // Metric card elements
  const metricTotalAnalyses = document.getElementById('metricTotalAnalyses');
  const metricRealCount = document.getElementById('metricRealCount');
  const metricRealPct = document.getElementById('metricRealPct');
  const metricFakeCount = document.getElementById('metricFakeCount');
  const metricFakePct = document.getElementById('metricFakePct');
  const metricAvgConfidence = document.getElementById('metricAvgConfidence');
  const donutRealText = document.getElementById('donutRealText');
  const donutFakeText = document.getElementById('donutFakeText');
  const refreshStatsBtn = document.getElementById('refreshStatsBtn');
  const recentTableBody = document.getElementById('recentAnalysesTableBody');

  // Benchmark & Matrix elements
  const bmLrAcc = document.getElementById('bmLrAcc');
  const bmLrPrec = document.getElementById('bmLrPrec');
  const bmLrRec = document.getElementById('bmLrRec');
  const bmLrF1 = document.getElementById('bmLrF1');

  const bmPacAcc = document.getElementById('bmPacAcc');
  const bmPacPrec = document.getElementById('bmPacPrec');
  const bmPacRec = document.getElementById('bmPacRec');
  const bmPacF1 = document.getElementById('bmPacF1');

  const cmTN = document.getElementById('cmTN');
  const cmFP = document.getElementById('cmFP');
  const cmFN = document.getElementById('cmFN');
  const cmTP = document.getElementById('cmTP');
  const cmTotalCorrect = document.getElementById('cmTotalCorrect');

  const topFakeTermsList = document.getElementById('topFakeTermsList');
  const topRealTermsList = document.getElementById('topRealTermsList');

  let donutChartInstance = null;
  let barChartInstance = null;

  // 1. Fetch Stats & Aggregates from MongoDB
  async function loadDashboardStats() {
    try {
      const res = await fetch('/api/stats');
      const data = await res.json();

      if (!data.success || !data.stats) return;
      const s = data.stats;

      // Update counters
      metricTotalAnalyses.textContent = (s.total_analyses || 0).toLocaleString();
      metricRealCount.textContent = (s.real_count || 0).toLocaleString();
      metricRealPct.textContent = `${s.real_percentage || 0}%`;
      metricFakeCount.textContent = (s.fake_count || 0).toLocaleString();
      metricFakePct.textContent = `${s.fake_percentage || 0}%`;
      metricAvgConfidence.textContent = `${s.average_confidence || 0}%`;

      donutRealText.textContent = `${s.real_count || 0} (${s.real_percentage || 0}%)`;
      donutFakeText.textContent = `${s.fake_count || 0} (${s.fake_percentage || 0}%)`;

      // Update Donut Chart
      updateDonutChart(s.real_count || 0, s.fake_count || 0);

      // Update Bar Chart
      const dist = s.confidence_distribution || {};
      updateConfidenceBarChart(
        dist['high (>=85%)'] || 0,
        dist['medium (65-84%)'] || 0,
        dist['low (<65%)'] || 0
      );

      // Render Recent Analyses Table
      renderRecentTable(s.recent_analyses || []);

    } catch (err) {
      console.error("Error loading stats:", err);
    }
  }

  // 2. Fetch Model Benchmarks & Feature Vocabularies
  async function loadModelInfo() {
    try {
      const res = await fetch('/api/model-info');
      const data = await res.json();

      if (!data.success || !data.metrics) return;
      const m = data.metrics;
      const models = m.models || {};

      // Logistic Regression metrics
      const lr = models.logistic_regression;
      if (lr) {
        bmLrAcc.textContent = `${(lr.accuracy * 100).toFixed(2)}%`;
        bmLrPrec.textContent = `${(lr.precision * 100).toFixed(2)}%`;
        bmLrRec.textContent = `${(lr.recall * 100).toFixed(2)}%`;
        bmLrF1.textContent = `${(lr.f1_score * 100).toFixed(2)}%`;

        const cm = lr.confusion_matrix || {};
        cmTN.textContent = (cm.true_negative || 0).toLocaleString();
        cmFP.textContent = (cm.false_positive || 0).toLocaleString();
        cmFN.textContent = (cm.false_negative || 0).toLocaleString();
        cmTP.textContent = (cm.true_positive || 0).toLocaleString();

        const totalCorrect = (cm.true_negative || 0) + (cm.true_positive || 0);
        const total = totalCorrect + (cm.false_positive || 0) + (cm.false_negative || 0);
        const correctPct = total > 0 ? ((totalCorrect / total) * 100).toFixed(1) : 0;
        cmTotalCorrect.textContent = `${totalCorrect.toLocaleString()} (${correctPct}%)`;
      }

      // Passive Aggressive metrics
      const pac = models.passive_aggressive;
      if (pac) {
        bmPacAcc.textContent = `${(pac.accuracy * 100).toFixed(2)}%`;
        bmPacPrec.textContent = `${(pac.precision * 100).toFixed(2)}%`;
        bmPacRec.textContent = `${(pac.recall * 100).toFixed(2)}%`;
        bmPacF1.textContent = `${(pac.f1_score * 100).toFixed(2)}%`;
      }

      // Render Top Fake Indicators
      renderFeatureList(topFakeTermsList, m.top_fake_indicators || [], 'fake');

      // Render Top Real Indicators
      renderFeatureList(topRealTermsList, m.top_real_indicators || [], 'real');

    } catch (err) {
      console.error("Error loading model info:", err);
    }
  }

  // 3. Render Feature Lists
  function renderFeatureList(container, terms, type) {
    container.innerHTML = '';
    if (!terms || terms.length === 0) {
      container.innerHTML = '<span class="text-muted small">No indicator tokens available.</span>';
      return;
    }

    const isFake = (type === 'fake');
    const badgeBg = isFake ? 'rgba(244, 63, 94, 0.15)' : 'rgba(16, 185, 129, 0.15)';
    const barColor = isFake ? '#f43f5e' : '#10b981';
    const textColor = isFake ? '#fda4af' : '#a7f3d0';

    const maxWeight = Math.max(...terms.map(t => Math.abs(t.weight)), 1);

    terms.slice(0, 8).forEach(item => {
      const row = document.createElement('div');
      row.className = "p-2 rounded-2 d-flex flex-column gap-1";
      row.style.background = "rgba(255, 255, 255, 0.02)";
      row.style.border = "1px solid rgba(255, 255, 255, 0.05)";

      const pct = Math.min(100, Math.round((Math.abs(item.weight) / maxWeight) * 100));

      row.innerHTML = `
        <div class="d-flex justify-content-between align-items-center small">
          <span class="fw-bold" style="color: ${textColor};">${escapeHtml(item.term)}</span>
          <span class="text-muted" style="font-size: 0.75rem;">weight: ${isFake ? '+' : '-'}${Math.abs(item.weight).toFixed(2)}</span>
        </div>
        <div class="progress" style="height: 5px; background: rgba(255,255,255,0.06); border-radius: 4px;">
          <div class="progress-bar" role="progressbar" style="width: ${pct}%; background-color: ${barColor};" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100"></div>
        </div>
      `;
      container.appendChild(row);
    });
  }

  // 4. Donut Chart Setup
  function updateDonutChart(realCount, fakeCount) {
    const ctx = document.getElementById('classDonutChart');
    if (!ctx) return;

    if (donutChartInstance) {
      donutChartInstance.destroy();
    }

    const hasData = (realCount > 0 || fakeCount > 0);
    const dataVals = hasData ? [realCount, fakeCount] : [1, 1];
    const bgColors = hasData ? ['#10b981', '#f43f5e'] : ['#334155', '#1e293b'];

    donutChartInstance = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Likely Real', 'Likely Fake'],
        datasets: [{
          data: dataVals,
          backgroundColor: bgColors,
          borderColor: '#0a0e17',
          borderWidth: 3,
          hoverOffset: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '72%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              color: '#94a3b8',
              font: { size: 12, family: 'Inter' },
              padding: 16
            }
          },
          tooltip: {
            enabled: hasData,
            backgroundColor: '#1e293b',
            titleColor: '#fff',
            bodyColor: '#e2e8f0',
            borderColor: 'rgba(255,255,255,0.1)',
            borderWidth: 1,
            padding: 10
          }
        }
      }
    });
  }

  // 5. Confidence Bar Chart Setup
  function updateConfidenceBarChart(high, mid, low) {
    const ctx = document.getElementById('confidenceBarChart');
    if (!ctx) return;

    if (barChartInstance) {
      barChartInstance.destroy();
    }

    barChartInstance = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['High Confidence (≥85%)', 'Medium Confidence (65-84%)', 'Low Confidence (<65%)'],
        datasets: [{
          label: 'Total Analyses',
          data: [high, mid, low],
          backgroundColor: [
            'rgba(6, 182, 212, 0.7)',
            'rgba(59, 130, 246, 0.7)',
            'rgba(99, 102, 241, 0.7)'
          ],
          borderColor: [
            '#06b6d4',
            '#3b82f6',
            '#6366f1'
          ],
          borderWidth: 1,
          borderRadius: 8
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#1e293b',
            titleColor: '#fff',
            bodyColor: '#e2e8f0',
            borderColor: 'rgba(255,255,255,0.1)',
            borderWidth: 1,
            padding: 10
          }
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: '#94a3b8', font: { family: 'Inter', size: 11 } }
          },
          y: {
            beginAtZero: true,
            ticks: { precision: 0, color: '#94a3b8', font: { family: 'Inter', size: 11 } },
            grid: { color: 'rgba(255, 255, 255, 0.05)' }
          }
        }
      }
    });
  }

  // 6. Render Recent Table
  function renderRecentTable(items) {
    recentTableBody.innerHTML = '';
    if (!items || items.length === 0) {
      recentTableBody.innerHTML = `
        <tr>
          <td colspan="5" class="text-center text-muted py-4">
            No analyses recorded yet. <a href="/" class="text-info">Analyze an article</a> to populate data!
          </td>
        </tr>
      `;
      return;
    }

    items.forEach(item => {
      const tr = document.createElement('tr');
      const isFake = (item.prediction === 'Likely Fake');
      const badgeClass = isFake ? 'badge-fake' : 'badge-real';
      const icon = isFake ? 'fa-triangle-exclamation text-danger' : 'fa-circle-check text-success';

      tr.innerHTML = `
        <td style="max-width: 320px;">
          <div class="text-truncate text-light fw-medium small">${escapeHtml(item.text_snippet || '')}</div>
        </td>
        <td>
          <span class="tl-verdict-badge ${badgeClass} py-1 px-2" style="font-size: 0.8rem;">
            <i class="fa-solid ${icon}"></i> ${item.prediction}
          </span>
        </td>
        <td>
          <strong class="text-light">${item.confidence}%</strong>
        </td>
        <td>
          <span class="badge bg-dark border border-secondary text-secondary small">
            ${escapeHtml(item.model_used || 'Logistic Regression')}
          </span>
        </td>
        <td class="text-muted small">
          ${item.timestamp_formatted || 'Recently'}
        </td>
      `;
      recentTableBody.appendChild(tr);
    });
  }

  // 7. Refresh Button
  refreshStatsBtn.addEventListener('click', () => {
    refreshStatsBtn.disabled = true;
    const orig = refreshStatsBtn.innerHTML;
    refreshStatsBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Refreshing...`;
    Promise.all([loadDashboardStats(), loadModelInfo()])
      .finally(() => {
        refreshStatsBtn.disabled = false;
        refreshStatsBtn.innerHTML = orig;
      });
  });

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  // Initial Load
  loadDashboardStats();
  loadModelInfo();
});
