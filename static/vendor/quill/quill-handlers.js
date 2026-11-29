(function () {
  'use strict';

  var TOOLBAR_OPTIONS = [
    ['bold', 'italic', 'underline', 'strike'],
    [{ list: 'ordered' }, { list: 'bullet' }],
    ['blockquote', 'link'],
    ['clean'],
  ];

  function extractPlainText(quill) {
    var raw = quill.getText();
    if (raw.endsWith('\n')) {
      raw = raw.slice(0, -1);
    }
    return raw.trim() === '' ? '' : raw;
  }

  function minHeightFromRows(rowsAttr) {
    var rows = parseInt(rowsAttr, 10);
    if (!rows || Number.isNaN(rows)) return 110;
    return Math.max(76, Math.min(260, rows * 28 + 26));
  }

  function syncTextareaFromQuill(textarea, quill) {
    if (!textarea || !quill) return;
    textarea.value = extractPlainText(quill);
  }

  function initTextarea(textarea) {
    if (!(textarea instanceof HTMLTextAreaElement)) return null;
    if (typeof window.Quill === 'undefined') return null;
    if (textarea.dataset.quillInitialized === 'true' || textarea.hasAttribute('data-quill-skip')) {
      return textarea._quillInstance || null;
    }

    var wrapper = document.createElement('div');
    wrapper.className = 'iwira-quill-wrapper';
    wrapper.style.setProperty('--iwira-quill-min-height', minHeightFromRows(textarea.getAttribute('rows')) + 'px');

    var editorHost = document.createElement('div');
    wrapper.appendChild(editorHost);

    var parent = textarea.parentNode;
    if (!parent) return null;
    parent.insertBefore(wrapper, textarea.nextSibling);

    var placeholder = textarea.getAttribute('placeholder') || '';
    var isDisabled = textarea.disabled || textarea.readOnly;

    var quill = new window.Quill(editorHost, {
      theme: 'snow',
      readOnly: isDisabled,
      placeholder: placeholder,
      modules: {
        toolbar: isDisabled ? false : TOOLBAR_OPTIONS,
      },
    });

    var initialValue = textarea.value || '';
    if (initialValue) {
      quill.setText(initialValue);
    }

    textarea.dataset.quillInitialized = 'true';
    textarea._quillInstance = quill;
    textarea.classList.add('iwira-quill-sr-textarea');

    quill.on('text-change', function () {
      syncTextareaFromQuill(textarea, quill);
    });

    textarea.addEventListener('focus', function () {
      quill.focus();
    });

    textarea.addEventListener('invalid', function () {
      wrapper.scrollIntoView({ behavior: 'smooth', block: 'center' });
      quill.focus();
    });

    return quill;
  }

  function initAll(root) {
    if (typeof window.Quill === 'undefined') return;
    var container = root || document;
    var textareas = container.querySelectorAll('textarea:not([data-quill-skip])');
    textareas.forEach(function (ta) {
      initTextarea(ta);
    });
  }

  // Ensure every Quill instance syncs to its backing textarea before SweetAlert2 or native submission
  document.addEventListener(
    'submit',
    function (event) {
      var form = event.target;
      if (!(form instanceof HTMLFormElement)) return;
      var textareas = form.querySelectorAll('textarea[data-quill-initialized="true"]');
      textareas.forEach(function (ta) {
        if (ta._quillInstance) {
          syncTextareaFromQuill(ta, ta._quillInstance);
        }
      });
    },
    true
  );

  window.IwiraQuill = {
    initAll: initAll,
    initTextarea: initTextarea,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      initAll(document);
    });
  } else {
    initAll(document);
  }
})();
