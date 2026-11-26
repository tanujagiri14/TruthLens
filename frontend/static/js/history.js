/**
 * TruthLens — Analysis History Controller (history.js)
 * Loads MongoDB historical records, supports real-time text searching and label filtering,
 * provides modal inspections with word indicators, single-record deletion, and JSON export.
 */

document.addEventListener('DOMContentLoaded', () => {
  const historyTableBody = document.getElementById('historyTableBody');
  const historyCountBadge = document.getElementById('historyCountBadge');
  const searchInput = document.getElementById('historySearchInput');
  const filterButtons = document.querySelectorAll('[data-filter]');
  const clearAllBtn = document.getElementById('clearAllBtn');
  const executeClearBtn = document.getElementById('executeClearBtn');
  const exportJsonBtn = document.getElementById('exportJsonBtn');

  // Modal elements
  const inspectModalEl = document.getElementById('inspectModal');
  const inspectModal = new bootstrap.Modal(inspectModalEl);
  const confirmClearModalEl = document.getElementById('confirmClearModal');
  const confirmClearModal = new bootstrap.Modal(confirmClearModalEl);

  const modalIdBadge = document.getElementById('modalIdBadge');
  const modalVerdictBadge = document.getElementById('modalVerdictBadge');
  const modalVerdictIcon = document.getElementById('modalVerdictIcon');
  const modalVerdictText = document.getElementById('modalVerdictText');
  const modalModelText = document.getElementById('modalModelText');
  const modalConfidenceText = document.getElementById('modalConfidenceText');
  const modalHighlightedText = document.getElementById('modalHighlightedText');
  const modalIndicatorsContainer = document.getElementById('modalIndicatorsContainer');
  const modalWordCount = document.getElementById('modalWordCount');
  const modalUpperRatio = document.getElementById('modalUpperRatio');
  const modalExclamations = document.getElementById('modalExclamations');
  const modalLexDiversity = document.getElementById('modalLexDiversity');
  const modalTimestampText = document.getElementById('modalTimestampText');

  let currentRecords = [];
  let currentFilter = '';
  let searchTimeout = null;

  // 1. Load History Records from API
  async function loadHistory() {
    const query = searchInput.value.trim();
    const params = new URLSearchParams({ limit: '100' });
    if (query) params.append('search', query);
    if (currentFilter) params.append('filter', currentFilter);

    try {
      const res = await fetch(`/api/history?${params.toString()}`);
      const data = await res.json();

      if (!data.success) {
        historyTableBody.innerHTML = `
          <tr><td colspan="6" class="text-center text-danger py-4">Failed to load history records.</td></tr>
        `;
        return;
      }

      currentRecords = data.records || [];
      renderTable(currentRecords);

    } catch (err) {
      console.error("Error fetching history:", err);
      historyTableBody.innerHTML = `
        <tr><td colspan="6" class="text-center text-warning py-4">Unable to contact database server.</td></tr>
      `;
    }
  }

  // 2. Render Table Rows
  function renderTable(records) {
    historyCountBadge.textContent = `${records.length} ${records.length === 1 ? 'analysis' : 'analyses'} found`;
    historyTableBody.innerHTML = '';

    if (records.length === 0) {
      historyTableBody.innerHTML = `
        <tr>
          <td colspan="6" class="text-center text-muted py-5">
            <i class="fa-solid fa-folder-open fs-2 mb-2 d-block opacity-50"></i>
            No analysis records match your search or filter criteria.
          </td>
        </tr>
      `;
      return;
    }

    records.forEach(item => {
      const tr = document.createElement('tr');
      const isFake = (item.prediction === 'Likely Fake');
      const badgeClass = isFake ? 'badge-fake' : 'badge-real';
      const icon = isFake ? 'fa-triangle-exclamation text-danger' : 'fa-circle-check text-success';

      tr.id = `row-${item.id}`;
      tr.innerHTML = `
        <td>
          <div class="text-light fw-medium text-truncate" style="max-width: 380px;">
            ${escapeHtml(item.text_snippet || '')}
          </div>
        </td>
        <td class="text-center">
          <span class="tl-verdict-badge ${badgeClass} py-1 px-2" style="font-size: 0.78rem;">
            <i class="fa-solid ${icon}"></i> ${item.prediction}
          </span>
        </td>
        <td class="text-center">
          <strong class="text-light">${item.confidence}%</strong>
        </td>
        <td>
          <span class="badge bg-dark border border-secondary text-secondary small">
            ${escapeHtml(item.model_used || 'Logistic Regression')}
          </span>
        </td>
        <td class="text-muted small text-nowrap">
          ${item.timestamp_formatted || item.timestamp || '--'}
        </td>
        <td class="text-end text-nowrap">
          <button class="btn btn-sm btn-outline-info rounded-pill px-2 py-1 inspect-btn" data-id="${item.id}" title="Inspect Details">
            <i class="fa-solid fa-eye me-1"></i> Inspect
          </button>
          <button class="btn btn-sm btn-outline-danger rounded-pill px-2 py-1 ms-1 delete-btn" data-id="${item.id}" title="Delete Record">
            <i class="fa-regular fa-trash-can"></i>
          </button>
        </td>
      `;
      historyTableBody.appendChild(tr);
    });

    // Attach row event listeners
    attachRowActions();
  }

  // 3. Attach Row Actions (Inspect & Delete)
  function attachRowActions() {
    document.querySelectorAll('.inspect-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-id');
        const record = currentRecords.find(r => r.id === id);
        if (record) {
          showInspectModal(record);
        }
      });
    });

    document.querySelectorAll('.delete-btn').forEach(btn => {
      btn.addEventListener('click', async () => {
        const id = btn.getAttribute('data-id');
        if (confirm("Are you sure you want to delete this analysis record?")) {
          try {
            const res = await fetch(`/api/history/${id}`, { method: 'DELETE' });
            const data = await res.json();
            if (data.success) {
              const row = document.getElementById(`row-${id}`);
              if (row) row.remove();
              currentRecords = currentRecords.filter(r => r.id !== id);
              historyCountBadge.textContent = `${currentRecords.length} analyses found`;
              if (currentRecords.length === 0) {
                renderTable([]);
              }
            } else {
              alert("Could not delete record: " + (data.error || "Unknown error"));
            }
          } catch (e) {
            console.error("Delete error:", e);
            alert("Delete failed due to network error.");
          }
        }
      });
    });
  }

  // 4. Show Details Modal
  function showInspectModal(record) {
    modalIdBadge.textContent = `ID: ${record.id}`;

    const isFake = (record.prediction === 'Likely Fake');
    if (isFake) {
      modalVerdictBadge.className = "tl-verdict-badge badge-fake";
      modalVerdictIcon.className = "fa-solid fa-triangle-exclamation text-danger";
      modalVerdictText.textContent = "Likely Fake";
    } else {
      modalVerdictBadge.className = "tl-verdict-badge badge-real";
      modalVerdictIcon.className = "fa-solid fa-circle-check text-success";
      modalVerdictText.textContent = "Likely Real";
    }

    modalModelText.textContent = record.model_used || "Logistic Regression";
    modalConfidenceText.textContent = `${record.confidence}%`;
    modalTimestampText.textContent = record.timestamp_formatted || record.timestamp || "--";

    // Text & Indicators
    const fullText = record.full_text || record.text_snippet || "";
    modalHighlightedText.textContent = fullText;

    // Indicators container
    modalIndicatorsContainer.innerHTML = '';
    const indicators = record.top_indicators || [];
    if (indicators.length === 0) {
      modalIndicatorsContainer.innerHTML = '<span class="text-muted small">No specific high-influence indicator tokens recorded.</span>';
    } else {
      indicators.forEach(ind => {
        const pill = document.createElement('span');
        const isIndFake = (ind.type === 'fake');
        pill.className = `tl-indicator-pill ${isIndFake ? 'indicator-fake' : 'indicator-real'}`;
        pill.innerHTML = `
          <strong>${escapeHtml(ind.term)}</strong> 
          <span style="font-size: 0.72rem;">(${isIndFake ? '+' : '-'}${Math.abs(ind.weight).toFixed(2)})</span>
        `;
        modalIndicatorsContainer.appendChild(pill);
      });
    }

    // Linguistic Signals
    const ling = record.linguistic_features || {};
    modalWordCount.textContent = (ling.word_count || 0).toLocaleString();
    modalUpperRatio.textContent = `${ling.uppercase_ratio || 0}%`;
    modalExclamations.textContent = (ling.exclamation_count || 0).toLocaleString();
    modalLexDiversity.textContent = `${ling.lexical_diversity || 0}%`;

    inspectModal.show();
  }

  // 5. Search with Debounce
  searchInput.addEventListener('input', () => {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => {
      loadHistory();
    }, 280);
  });

  // 6. Filter Buttons
  filterButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      filterButtons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      currentFilter = btn.getAttribute('data-filter');
      loadHistory();
    });
  });

  // 7. Clear All History
  clearAllBtn.addEventListener('click', () => {
    confirmClearModal.show();
  });

  executeClearBtn.addEventListener('click', async () => {
    try {
      const res = await fetch('/api/history/clear', { method: 'POST' });
      const data = await res.json();
      confirmClearModal.hide();
      if (data.success) {
        currentRecords = [];
        renderTable([]);
      } else {
        alert("Failed to clear history: " + (data.error || "Unknown error"));
      }
    } catch (e) {
      console.error("Clear error:", e);
      alert("Failed to clear history due to network error.");
    }
  });

  // 8. Export JSON
  exportJsonBtn.addEventListener('click', () => {
    if (currentRecords.length === 0) {
      alert("No records to export.");
      return;
    }
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(currentRecords, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `truthlens_history_${new Date().toISOString().slice(0, 10)}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  });

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  // Initial Load
  loadHistory();
});
