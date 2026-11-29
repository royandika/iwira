(function () {
  'use strict';

  function refreshContainerUI(container) {
    var listEl = container.querySelector('[data-collection-list]');
    var emptyEl = container.querySelector('[data-collection-empty]');
    var minItems = parseInt(container.dataset.minItems || '0', 10);
    var labelPrefix = container.dataset.itemPrefix || 'Item';
    if (!listEl) return;

    var rows = Array.prototype.slice.call(listEl.querySelectorAll('[data-collection-row]'));
    if (emptyEl) {
      emptyEl.classList.toggle('hidden', rows.length > 0);
    }

    rows.forEach(function (row, idx) {
      var titleEl = row.querySelector('[data-row-number]');
      if (titleEl) {
        titleEl.textContent = labelPrefix + ' ' + (idx + 1);
      }
      var removeBtn = row.querySelector('[data-remove-row]');
      if (removeBtn) {
        var blocked = rows.length <= minItems;
        removeBtn.disabled = blocked;
        removeBtn.classList.toggle('opacity-40', blocked);
        removeBtn.classList.toggle('cursor-not-allowed', blocked);
      }
    });
  }

  function addRow(container) {
    var listEl = container.querySelector('[data-collection-list]');
    var tpl = container.querySelector('template[data-row-template]');
    if (!listEl || !tpl) return;

    var fragment = tpl.content.cloneNode(true);
    var newRow = fragment.querySelector('[data-collection-row]');
    listEl.appendChild(fragment);

    if (newRow && window.IwiraQuill) {
      window.IwiraQuill.initAll(newRow);
    }
    refreshContainerUI(container);

    if (newRow) {
      var focusTarget = newRow.querySelector('input, .ql-editor, textarea');
      if (focusTarget && typeof focusTarget.focus === 'function') {
        focusTarget.focus();
      }
    }
  }

  function initCollectionContainer(container) {
    refreshContainerUI(container);

    var addBtn = container.querySelector('[data-add-row]');
    if (addBtn) {
      addBtn.addEventListener('click', function () {
        addRow(container);
      });
    }

    container.addEventListener('click', function (event) {
      var removeBtn = event.target.closest('[data-remove-row]');
      if (!removeBtn || !container.contains(removeBtn)) return;

      var minItems = parseInt(container.dataset.minItems || '0', 10);
      var listEl = container.querySelector('[data-collection-list]');
      if (!listEl) return;
      var rows = listEl.querySelectorAll('[data-collection-row]');
      if (rows.length <= minItems) return;

      var row = removeBtn.closest('[data-collection-row]');
      if (row) {
        row.remove();
        refreshContainerUI(container);
      }
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-dynamic-collection]').forEach(initCollectionContainer);
  });
})();
