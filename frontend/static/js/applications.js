/* ==========================================================================
   JobTrack Pro — Applications Filtering, Inline Status & Form Enhancements
   ========================================================================== */

(function () {
  'use strict';

  // Auto-submit filter dropdowns on Applications page
  const filterForm = document.getElementById('applicationsFilterForm');
  if (filterForm) {
    filterForm.querySelectorAll('select').forEach((sel) => {
      sel.addEventListener('change', () => filterForm.submit());
    });
  }

  // Inline quick status update via REST API (PUT /api/applications/<id>)
  const statusClassMap = {
    Applied: 'status-applied',
    Assessment: 'status-assessment',
    Interview: 'status-interview',
    Offer: 'status-offer',
    Rejected: 'status-rejected',
    Withdrawn: 'status-withdrawn',
  };

  document.querySelectorAll('.inline-status-select[data-app-id]').forEach((select) => {
    let previousValue = select.value;

    select.addEventListener('change', async () => {
      const appId = select.getAttribute('data-app-id');
      const newStatus = select.value;
      select.disabled = true;

      try {
        const res = await fetch(`/api/applications/${appId}`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': window.getCsrfToken(),
          },
          body: JSON.stringify({ status: newStatus }),
        });
        const data = await res.json();

        if (!res.ok || !data.success) {
          throw new Error(data.error || 'Could not update application status.');
        }

        previousValue = newStatus;
        Object.values(statusClassMap).forEach((cls) => select.classList.remove(cls));
        if (statusClassMap[newStatus]) {
          select.classList.add(statusClassMap[newStatus]);
        }

        if (window.showToast) {
          window.showToast(`Status updated to ${newStatus}.`, 'success');
        }
      } catch (err) {
        select.value = previousValue;
        if (window.showToast) {
          window.showToast(err.message || 'Status update failed.', 'error');
        }
      } finally {
        select.disabled = false;
      }
    });
  });

  // Live password strength indicator on register & profile pages
  document.querySelectorAll('[data-strength-target]').forEach((input) => {
    const targetId = input.getAttribute('data-strength-target');
    const container = document.getElementById(targetId);
    if (!container) return;

    const bars = container.querySelectorAll('.strength-bar');
    const label = container.querySelector('.strength-label');

    const levels = [
      { text: 'Use at least 8 characters with letters and numbers.', color: '#e2e8f0' },
      { text: 'Weak password', color: '#dc2626' },
      { text: 'Fair password', color: '#d97706' },
      { text: 'Good password', color: '#2563eb' },
      { text: 'Strong password', color: '#059669' },
    ];

    input.addEventListener('input', () => {
      const val = input.value;
      let score = 0;
      if (val.length >= 8) score += 1;
      if (/[a-z]/.test(val) && /[A-Z]/.test(val)) score += 1;
      if (/\d/.test(val)) score += 1;
      if (/[^A-Za-z0-9]/.test(val) || val.length >= 12) score += 1;
      if (!val) score = 0;

      bars.forEach((bar, idx) => {
        bar.style.background = idx < score ? levels[score].color : '#e2e8f0';
      });
      if (label) {
        label.textContent = levels[score].text;
        label.style.color = score === 0 ? '#64748b' : levels[score].color;
      }
    });
  });

  // Character counters for long textareas
  document.querySelectorAll('textarea[maxlength]').forEach((textarea) => {
    const maxLen = parseInt(textarea.getAttribute('maxlength'), 10);
    if (!maxLen) return;

    const counter = textarea.parentElement.querySelector('[data-char-count]');
    if (!counter) return;

    function updateCount() {
      counter.textContent = `${textarea.value.length.toLocaleString()} / ${maxLen.toLocaleString()}`;
    }

    updateCount();
    textarea.addEventListener('input', updateCount);
  });
})();
