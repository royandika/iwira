(function () {
  'use strict';

  var DEFAULT_CONFIGS = {
    add: {
      icon: 'question',
      title: 'Confirm Add Data',
      text: 'Are you sure you want to save this new data?',
      confirmButtonText: 'Yes, Save',
      confirmButtonColor: '#465fff',
    },
    edit: {
      icon: 'question',
      title: 'Confirm Update Data',
      text: 'Are you sure you want to save these changes?',
      confirmButtonText: 'Yes, Save Changes',
      confirmButtonColor: '#465fff',
    },
    delete: {
      icon: 'warning',
      title: 'Confirm Delete Data',
      text: 'Deleted data cannot be recovered. Continue?',
      confirmButtonText: 'Yes, Delete',
      confirmButtonColor: '#dc2626',
    },
    logout: {
      icon: 'warning',
      title: 'Confirm Logout',
      text: 'Are you sure you want to log out of the system?',
      confirmButtonText: 'Yes, Logout',
      confirmButtonColor: '#dc2626',
    },
  };

  function isDarkMode() {
    return (
      document.documentElement.classList.contains('dark') ||
      document.body.classList.contains('dark')
    );
  }

  function submitFormPreservingSubmitter(form, submitter) {
    form.dataset.swalConfirmed = 'true';
    if (submitter && typeof form.requestSubmit === 'function') {
      form.requestSubmit(submitter);
    } else {
      if (submitter && submitter.name) {
        var hidden = document.createElement('input');
        hidden.type = 'hidden';
        hidden.name = submitter.name;
        hidden.value = submitter.value || '';
        form.appendChild(hidden);
      }
      form.submit();
    }
  }

  function protectModalOverlay(popup) {
    var container = popup.closest('.swal2-container');
    if (!container) return;
    container.style.zIndex = '999999';
    ['click', 'mousedown'].forEach(function (evtName) {
      container.addEventListener(evtName, function (ev) {
        ev.stopPropagation();
      });
    });
  }

  document.addEventListener('submit', function (event) {
    var form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    if (form.hasAttribute('data-swal-skip')) return;

    if (form.dataset.swalConfirmed === 'true') {
      delete form.dataset.swalConfirmed;
      return;
    }

    var mode = form.dataset.swalConfirm;
    if (!mode) return;

    event.preventDefault();
    var submitter = event.submitter || null;

    if (typeof window.Swal === 'undefined') {
      submitFormPreservingSubmitter(form, submitter);
      return;
    }

    var cfg = DEFAULT_CONFIGS[mode] || DEFAULT_CONFIGS.edit;
    var dark = isDarkMode();

    var title = (submitter && submitter.dataset.swalTitle) || form.dataset.swalTitle || cfg.title;
    var text = (submitter && submitter.dataset.swalText) || form.dataset.swalText || cfg.text;
    var icon = (submitter && submitter.dataset.swalIcon) || form.dataset.swalIcon || cfg.icon;
    var confirmButtonText =
      (submitter && submitter.dataset.swalConfirmText) ||
      form.dataset.swalConfirmText ||
      cfg.confirmButtonText;
    var cancelButtonText = form.dataset.swalCancelText || 'Cancel';
    var confirmButtonColor =
      (submitter && submitter.dataset.swalConfirmColor) ||
      form.dataset.swalConfirmColor ||
      cfg.confirmButtonColor;

    window.Swal.fire({
      icon: icon,
      title: title,
      text: text,
      showCancelButton: true,
      confirmButtonText: confirmButtonText,
      cancelButtonText: cancelButtonText,
      confirmButtonColor: confirmButtonColor,
      cancelButtonColor: dark ? '#4b5563' : '#6b7280',
      reverseButtons: true,
      focusCancel: mode === 'delete' || mode === 'logout',
      background: dark ? '#1f2937' : '#ffffff',
      color: dark ? '#f9fafb' : '#111827',
      didOpen: protectModalOverlay,
    }).then(function (result) {
      if (result.isConfirmed) {
        submitFormPreservingSubmitter(form, submitter);
      }
    });
  });

  document.addEventListener('DOMContentLoaded', function () {
    if (typeof window.Swal === 'undefined') return;
    var flashNodes = document.querySelectorAll('[data-swal-flash]');
    if (!flashNodes.length) return;

    var node = flashNodes[0];
    var dark = isDarkMode();

    window.Swal.fire({
      icon: node.dataset.swalIcon || 'info',
      title: node.dataset.swalTitle || 'Informasi',
      text: node.dataset.swalText || '',
      confirmButtonText: 'OK',
      confirmButtonColor: '#465fff',
      background: dark ? '#1f2937' : '#ffffff',
      color: dark ? '#f9fafb' : '#111827',
      didOpen: protectModalOverlay,
    });
  });
})();
