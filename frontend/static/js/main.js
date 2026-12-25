/* ==========================================================================
   JobTrack Pro — Core UI Interactions, Sidebar, Dropdowns, Modals & Toasts
   ========================================================================== */

(function () {
  'use strict';

  window.getCsrfToken = function () {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') || '' : '';
  };

  window.showToast = function (message, category) {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const type = category || 'info';
    const iconMap = {
      success: 'bi-check-circle-fill',
      error: 'bi-exclamation-circle-fill',
      info: 'bi-info-circle-fill',
    };

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.setAttribute('role', 'status');

    const icon = document.createElement('i');
    icon.className = `bi ${iconMap[type] || iconMap.info} toast-icon`;

    const body = document.createElement('div');
    body.className = 'toast-body';
    body.textContent = message;

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'toast-close';
    closeBtn.setAttribute('aria-label', 'Dismiss notification');
    closeBtn.innerHTML = '&times;';
    closeBtn.addEventListener('click', () => toast.remove());

    toast.appendChild(icon);
    toast.appendChild(body);
    toast.appendChild(closeBtn);
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transition = 'opacity 0.25s ease';
      setTimeout(() => toast.remove(), 260);
    }, 4500);
  };

  // Auto-dismiss server-rendered flash toasts
  function initToasts() {
    document.querySelectorAll('.toast').forEach((toast) => {
      const closeBtn = toast.querySelector('.toast-close');
      if (closeBtn) {
        closeBtn.addEventListener('click', () => toast.remove());
      }
      setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.25s ease';
        setTimeout(() => toast.remove(), 260);
      }, 5000);
    });
  }

  // Sidebar collapse (desktop) & slide-over drawer (mobile)
  function initSidebar() {
    const shell = document.getElementById('appShell');
    const sidebar = document.getElementById('sidebar');
    const toggleBtn = document.getElementById('sidebarToggle');
    const closeBtn = document.getElementById('sidebarClose');
    const backdrop = document.getElementById('sidebarBackdrop');

    if (!shell || !sidebar) return;

    const storageKey = 'jobtrack_sidebar_collapsed';
    if (window.innerWidth > 960 && localStorage.getItem(storageKey) === 'true') {
      shell.classList.add('sidebar-collapsed');
    }

    function openMobileSidebar() {
      sidebar.classList.add('is-mobile-open');
      if (backdrop) backdrop.classList.add('is-open');
    }

    function closeMobileSidebar() {
      sidebar.classList.remove('is-mobile-open');
      if (backdrop) backdrop.classList.remove('is-open');
    }

    if (toggleBtn) {
      toggleBtn.addEventListener('click', () => {
        if (window.innerWidth <= 960) {
          if (sidebar.classList.contains('is-mobile-open')) {
            closeMobileSidebar();
          } else {
            openMobileSidebar();
          }
        } else {
          const collapsed = shell.classList.toggle('sidebar-collapsed');
          localStorage.setItem(storageKey, String(collapsed));
        }
      });
    }

    if (closeBtn) closeBtn.addEventListener('click', closeMobileSidebar);
    if (backdrop) backdrop.addEventListener('click', closeMobileSidebar);

    window.addEventListener('resize', () => {
      if (window.innerWidth > 960) closeMobileSidebar();
    });
  }

  // Accessible dropdown menus (notifications & profile)
  function initDropdowns() {
    const dropdowns = document.querySelectorAll('.dropdown');
    if (!dropdowns.length) return;

    function closeAll(except) {
      dropdowns.forEach((dd) => {
        if (dd !== except) {
          dd.classList.remove('is-open');
          const btn = dd.querySelector('[data-dropdown-toggle]');
          if (btn) btn.setAttribute('aria-expanded', 'false');
        }
      });
    }

    dropdowns.forEach((dd) => {
      const btn = dd.querySelector('[data-dropdown-toggle]');
      if (!btn) return;
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const isOpen = dd.classList.contains('is-open');
        closeAll(dd);
        dd.classList.toggle('is-open', !isOpen);
        btn.setAttribute('aria-expanded', String(!isOpen));
      });
    });

    document.addEventListener('click', (e) => {
      if (!e.target.closest('.dropdown')) closeAll(null);
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeAll(null);
    });
  }

  // Reusable modal opener/closer helpers
  window.openModal = function (modalId) {
    const backdrop = document.getElementById(modalId);
    if (!backdrop) return;
    backdrop.classList.add('is-open');
    backdrop.setAttribute('aria-hidden', 'false');
    const firstInput = backdrop.querySelector('select, input, button.btn-danger, button.btn-primary');
    if (firstInput) setTimeout(() => firstInput.focus(), 60);
  };

  window.closeModal = function (modalId) {
    const backdrop = document.getElementById(modalId);
    if (!backdrop) return;
    backdrop.classList.remove('is-open');
    backdrop.setAttribute('aria-hidden', 'true');
  };

  function initModals() {
    document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
      backdrop.addEventListener('click', (e) => {
        if (e.target === backdrop) {
          backdrop.classList.remove('is-open');
          backdrop.setAttribute('aria-hidden', 'true');
        }
      });
    });

    document.querySelectorAll('[data-modal-close]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const target = btn.getAttribute('data-modal-close');
        window.closeModal(target);
      });
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        document.querySelectorAll('.modal-backdrop.is-open').forEach((backdrop) => {
          backdrop.classList.remove('is-open');
          backdrop.setAttribute('aria-hidden', 'true');
        });
      }
    });

    // Wire delete confirmation buttons across all tables & detail pages
    const deleteForm = document.getElementById('deleteConfirmForm');
    const deleteTargetName = document.getElementById('deleteTargetName');
    document.addEventListener('click', (e) => {
      const trigger = e.target.closest('[data-delete-url]');
      if (!trigger || !deleteForm) return;
      e.preventDefault();
      deleteForm.setAttribute('action', trigger.getAttribute('data-delete-url'));
      if (deleteTargetName) {
        deleteTargetName.textContent = trigger.getAttribute('data-delete-label') || 'this application';
      }
      window.openModal('deleteConfirmModal');
    });
  }

  // Global keyboard shortcut (Ctrl+K or /) focuses top search input
  function initSearchShortcut() {
    const searchInput = document.getElementById('globalSearchInput');
    if (!searchInput) return;

    document.addEventListener('keydown', (e) => {
      const tag = (document.activeElement && document.activeElement.tagName) || '';
      const isTyping = ['INPUT', 'TEXTAREA', 'SELECT'].includes(tag);
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        searchInput.focus();
        searchInput.select();
      } else if (e.key === '/' && !isTyping) {
        e.preventDefault();
        searchInput.focus();
      }
    });
  }

  // Password visibility toggles
  function initPasswordToggles() {
    document.querySelectorAll('[data-toggle-password]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const inputId = btn.getAttribute('data-toggle-password');
        const input = document.getElementById(inputId);
        if (!input) return;
        const showing = input.type === 'text';
        input.type = showing ? 'password' : 'text';
        btn.setAttribute('aria-label', showing ? 'Show password' : 'Hide password');
        const icon = btn.querySelector('i');
        if (icon) {
          icon.className = showing ? 'bi bi-eye' : 'bi bi-eye-slash';
        }
      });
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initToasts();
    initSidebar();
    initDropdowns();
    initModals();
    initSearchShortcut();
    initPasswordToggles();
  });
})();
