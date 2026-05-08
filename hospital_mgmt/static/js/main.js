/**
 * MediCare HMS — Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function () {

  // ── Auto-dismiss flash messages after 4 seconds ──
  const alerts = document.querySelectorAll('.flash-alert');
  alerts.forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    }, 4000);
  });

  // ── Set today as default date for date inputs ──
  const dateInputs = document.querySelectorAll('input[type="date"]');
  const today = new Date().toISOString().split('T')[0];
  dateInputs.forEach(function (inp) {
    if (!inp.value && !inp.min) {
      inp.value = today;
    }
  });

  // ── Confirm before delete forms ──
  const deleteForms = document.querySelectorAll('form[data-confirm]');
  deleteForms.forEach(function (form) {
    form.addEventListener('submit', function (e) {
      if (!confirm(form.dataset.confirm || 'Are you sure?')) {
        e.preventDefault();
      }
    });
  });

  // ── Table row hover highlight ──
  const rows = document.querySelectorAll('.table-hms tbody tr');
  rows.forEach(function (row) {
    row.style.cursor = 'default';
  });

  // ── Active nav link indicator ──
  const currentPath = window.location.pathname.split('/')[1];
  document.querySelectorAll('.nav-pill').forEach(function (link) {
    const href = link.getAttribute('href');
    if (href && href.includes(currentPath) && currentPath !== '') {
      link.classList.add('active');
    }
  });

  // ── Expose today for templates that need it ──
  window.todayDate = today;
});

// Utility: format currency
function formatRupees(amount) {
  return '₹' + parseFloat(amount).toFixed(2);
}
