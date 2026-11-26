/**
 * TruthLens — Main News Analyzer Frontend Controller (app.js)
 * Handles text input counters, preset sample loading, asynchronous API classification,
 * dynamic verdict rendering, tooltips, and interactive highlighted word indicators.
 */

document.addEventListener('DOMContentLoaded', () => {
  // Elements
  const newsInput = document.getElementById('newsInput');
  const charCounter = document.getElementById('charCounter');
  const clearBtn = document.getElementById('clearBtn');
  const analyzeForm = document.getElementById('analyzeForm');
  const analyzeBtn = document.getElementById('analyzeBtn');
  const analyzeBtnText = document.getElementById('analyzeBtnText');
  const analyzeSpinner = document.getElementById('analyzeSpinner');
  const analyzeIcon = document.getElementById('analyzeIcon');
  const modelSelect = document.getElementById('modelSelect');
  const validationAlert = document.getElementById('validationAlert');
  const validationAlertMsg = document.getElementById('validationAlertMsg');

  // Results elements
  const resultsSection = document.getElementById('resultsSection');
  const mainResultCard = document.getElementById('mainResultCard');
  const verdictBadge = document.getElementById('verdictBadge');
  const verdictIcon = document.getElementById('verdictIcon');
  const verdictText = document.getElementById('verdictText');
  const modelUsedBadge = document.getElementById('modelUsedBadge');
  const timestampText = document.getElementById('timestampText');
  const confidenceValue = document.getElementById('confidenceValue');
  const confidenceFill = document.getElementById('confidenceFill');
  const realProbText = document.getElementById('realProbText');
  const fakeProbText = document.getElementById('fakeProbText');
  const primaryReasonText = document.getElementById('primaryReasonText');
  const highlightedContent = document.getElementById('highlightedContent');
  const indicatorChipsContainer = document.getElementById('indicatorChipsContainer');

  // Stats elements
  const statWordCount = document.getElementById('statWordCount');
  const statUpperRatio = document.getElementById('statUpperRatio');
  const statExclamations = document.getElementById('statExclamations');
  const statLexDiversity = document.getElementById('statLexDiversity');

  // Action buttons
  const analyzeAnotherBtn = document.getElementById('analyzeAnotherBtn');
  const copyResultBtn = document.getElementById('copyResultBtn');

  // Sample Preset Buttons
  const sampleFake1 = document.getElementById('sampleFake1');
  const sampleFake2 = document.getElementById('sampleFake2');
  const sampleReal1 = document.getElementById('sampleReal1');
  const sampleReal2 = document.getElementById('sampleReal2');

  let currentAnalysisResult = null;

  // 1. Text Counter Handler
  function updateCounters() {
    const text = newsInput.value;
    const chars = text.length;
    const words = text.trim() ? text.trim().split(/\s+/).length : 0;
    charCounter.textContent = `${chars.toLocaleString()} characters | ${words.toLocaleString()} words`;
    hideValidationAlert();
  }

  newsInput.addEventListener('input', updateCounters);

  // Keyboard shortcut: Ctrl + Enter to submit
  newsInput.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      analyzeForm.dispatchEvent(new Event('submit'));
    }
  });

  // 2. Clear Button Handler
  clearBtn.addEventListener('click', () => {
    newsInput.value = '';
    updateCounters();
    hideValidationAlert();
    newsInput.focus();
  });

  // 3. Validation Helpers
  function showValidationAlert(msg) {
    validationAlertMsg.textContent = msg;
    validationAlert.classList.remove('d-none');
  }

  function hideValidationAlert() {
    validationAlert.classList.add('d-none');
  }

  // 4. Sample Articles Loading
  let presetSamples = {};
  fetch('/api/samples')
    .then(res => res.json())
    .then(data => {
      if (data.samples) {
        data.samples.forEach(s => {
          presetSamples[s.id] = s.text;
        });
      }
    })
    .catch(() => {
      // Fallback samples if network call delays
      presetSamples = {
        fake_sample_1: "SHOCKING BOMBSHELL: Whistleblower leaks secret government memo proving massive underground conspiracy to inject tracking nano-chips into everyday citizens through mandatory vaccines! Mainstream media is in absolute panic and completely refusing to air the truth! Watch the explosive video before it gets completely banned by globalist tech overlords! Share everywhere immediately!!",
        fake_sample_2: "UNBELIEVABLE: Astronomers terrified after discovering colossal alien mother-ship hidden behind the moon! Top government scientists were ordered to keep silent about the terrifying extraterrestrial threat. Insider leaks reveal world leaders are already preparing secret underground bunkers. You will not believe what they found on the dark side of the lunar surface! Full video leak inside!",
        real_sample_1: "The Senate on Tuesday passed a comprehensive $1.2 trillion bipartisan infrastructure package, authorizing major federal investments in roads, bridges, public transit, and clean water networks. The legislation received broad cross-party support, with 19 members of the minority caucus joining the majority in a 69-30 vote. Officials from the Department of Transportation indicated that implementation guidelines would be issued following congressional committee reviews next month.",
        real_sample_2: "Federal Reserve policymakers and European central bankers met on Thursday in Zurich to evaluate cross-border interest rate trajectories following new quarterly consumer price indices. The Department of Labor released inflation metrics showing core expenditure cooled to 2.8 percent year-over-year. Economists noted that stable employment figures and moderate wage growth suggest gradual policy normalization over the coming quarters."
      };
    });

  function loadSample(sampleId) {
    if (presetSamples[sampleId]) {
      newsInput.value = presetSamples[sampleId];
      updateCounters();
      newsInput.focus();
      // Scroll to textarea smoothly
      newsInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }

  if (sampleFake1) sampleFake1.addEventListener('click', () => loadSample('fake_sample_1'));
  if (sampleFake2) sampleFake2.addEventListener('click', () => loadSample('fake_sample_2'));
  if (sampleReal1) sampleReal1.addEventListener('click', () => loadSample('real_sample_1'));
  if (sampleReal2) sampleReal2.addEventListener('click', () => loadSample('real_sample_2'));

  // 5. Submit Form & API Call
  analyzeForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const rawText = newsInput.value.trim();

    // Client-side quick validation
    if (!rawText) {
      showValidationAlert("Please enter a news headline or article text before analyzing.");
      newsInput.focus();
      return;
    }

    if (rawText.length < 15) {
      showValidationAlert("Text is too short. Please enter at least 15 characters for a meaningful NLP analysis.");
      return;
    }

    hideValidationAlert();

    // UI Loading State
    setLoadingState(true);

    try {
      const response = await fetch('/api/analyze', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          text: rawText,
          model_type: modelSelect.value
        })
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        showValidationAlert(data.error || "Analysis failed. Please check the input text and try again.");
        setLoadingState(false);
        return;
      }

      currentAnalysisResult = data;
      renderResults(data);

      // Scroll to results smoothly
      resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

    } catch (err) {
      console.error("API error:", err);
      showValidationAlert("Unable to connect to the TruthLens backend server. Please verify the server is running.");
    } finally {
      setLoadingState(false);
    }
  });

  function setLoadingState(isLoading) {
    if (isLoading) {
      analyzeBtn.disabled = true;
      analyzeSpinner.classList.remove('d-none');
      analyzeIcon.classList.add('d-none');
      analyzeBtnText.textContent = "Classifying & Analyzing NLP...";
    } else {
      analyzeBtn.disabled = false;
      analyzeSpinner.classList.add('d-none');
      analyzeIcon.classList.remove('d-none');
      analyzeBtnText.textContent = "Analyze with TruthLens";
    }
  }

  // 6. Render Results in UI
  function renderResults(data) {
    resultsSection.classList.remove('d-none');

    const isFake = (data.prediction === 'Likely Fake');

    // Main Card Border / Glow Styling
    if (isFake) {
      mainResultCard.className = "tl-glass-panel tl-result-card result-fake p-4 p-md-5 mb-4";
      verdictBadge.className = "tl-verdict-badge badge-fake";
      verdictIcon.className = "fa-solid fa-triangle-exclamation text-danger";
      verdictText.textContent = "Likely Fake";
      confidenceFill.className = "tl-confidence-fill fill-fake";
    } else {
      mainResultCard.className = "tl-glass-panel tl-result-card result-real p-4 p-md-5 mb-4";
      verdictBadge.className = "tl-verdict-badge badge-real";
      verdictIcon.className = "fa-solid fa-circle-check text-success";
      verdictText.textContent = "Likely Real";
      confidenceFill.className = "tl-confidence-fill fill-real";
    }

    // Model Name & Timestamp
    modelUsedBadge.textContent = data.model_used || "Logistic Regression";
    timestampText.innerHTML = `<i class="fa-regular fa-clock me-1"></i> Analyzed: ${data.timestamp_formatted || new Date().toLocaleTimeString()}`;

    // Confidence and Probabilities
    const conf = data.confidence || 0;
    confidenceValue.textContent = `${conf.toFixed(1)}%`;
    // Trigger animated width
    setTimeout(() => {
      confidenceFill.style.width = `${Math.min(100, Math.max(0, conf))}%`;
    }, 50);

    realProbText.textContent = `${data.probabilities?.real || 0}%`;
    fakeProbText.textContent = `${data.probabilities?.fake || 0}%`;

    // Overview Reason
    primaryReasonText.textContent = data.primary_reason || "Model evaluated linguistic and stylistic features against news distributions.";

    // Highlighted Text Container
    highlightedContent.innerHTML = data.highlighted_text || "";

    // Re-initialize Bootstrap tooltips on newly rendered highlight elements
    const newTooltips = highlightedContent.querySelectorAll('[data-bs-toggle="tooltip"]');
    newTooltips.forEach(el => new bootstrap.Tooltip(el));

    // Extracted Indicator Chips
    indicatorChipsContainer.innerHTML = '';
    const indicators = data.top_indicators || [];
    if (indicators.length === 0) {
      indicatorChipsContainer.innerHTML = '<span class="text-muted small">No extreme indicator tokens detected in the active vocabulary.</span>';
    } else {
      indicators.forEach(ind => {
        const pill = document.createElement('span');
        const isIndFake = (ind.type === 'fake');
        pill.className = `tl-indicator-pill ${isIndFake ? 'indicator-fake' : 'indicator-real'}`;
        const sign = isIndFake ? '+' : '-';
        pill.innerHTML = `
          <i class="fa-solid ${isIndFake ? 'fa-arrow-trend-up' : 'fa-arrow-trend-down'}"></i>
          <strong>${escapeHtml(ind.term)}</strong> 
          <span class="opacity-75" style="font-size: 0.75rem;">(${sign}${Math.abs(ind.weight).toFixed(2)})</span>
        `;
        indicatorChipsContainer.appendChild(pill);
      });
    }

    // Linguistic Signals
    const ling = data.linguistic_features || {};
    statWordCount.textContent = (ling.word_count || 0).toLocaleString();
    statUpperRatio.textContent = `${ling.uppercase_ratio || 0}%`;
    statExclamations.textContent = (ling.exclamation_count || 0).toLocaleString();
    statLexDiversity.textContent = `${ling.lexical_diversity || 0}%`;
  }

  // 7. Analyze Another Article
  analyzeAnotherBtn.addEventListener('click', () => {
    newsInput.value = '';
    updateCounters();
    resultsSection.classList.add('d-none');
    confidenceFill.style.width = '0%';
    newsInput.focus();
    newsInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
  });

  // 8. Copy Summary Button
  copyResultBtn.addEventListener('click', () => {
    if (!currentAnalysisResult) return;

    const summary = [
      `--- TruthLens News Analysis Report ---`,
      `Prediction: ${currentAnalysisResult.prediction}`,
      `Model Confidence: ${currentAnalysisResult.confidence}%`,
      `Model Used: ${currentAnalysisResult.model_used}`,
      `Probabilities: Real ${currentAnalysisResult.probabilities?.real}% | Fake ${currentAnalysisResult.probabilities?.fake}%`,
      `Analysis Date: ${currentAnalysisResult.timestamp_formatted || new Date().toISOString()}`,
      `\nDisclaimer: This prediction is a statistical estimate of linguistic style patterns and does not constitute factual verification.`
    ].join('\n');

    navigator.clipboard.writeText(summary)
      .then(() => {
        const origText = copyResultBtn.innerHTML;
        copyResultBtn.innerHTML = `<i class="fa-solid fa-check me-1"></i> Copied!`;
        setTimeout(() => {
          copyResultBtn.innerHTML = origText;
        }, 2200);
      })
      .catch(err => {
        console.error("Clipboard copy failed:", err);
      });
  });

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
});
