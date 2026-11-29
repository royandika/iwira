(function () {
  'use strict';

  function parseNonOrderable(attrValue) {
    if (!attrValue) return [];
    return attrValue
      .split(',')
      .map(function (part) {
        return parseInt(part.trim(), 10);
      })
      .filter(function (num) {
        return !Number.isNaN(num);
      });
  }

  function parseOrder(attrValue) {
    if (!attrValue) return [];
    try {
      var parsed = JSON.parse(attrValue);
      return Array.isArray(parsed) ? parsed : [];
    } catch (_err) {
      return [];
    }
  }

  function initDataTable(table) {
    if (!(table instanceof HTMLTableElement)) return null;
    if (typeof window.DataTable === 'undefined') return null;
    if (table.dataset.dtInitialized === 'true') return table._dtInstance || null;

    var ajaxUrl = table.dataset.datatableUrl;
    if (!ajaxUrl) return null;

    var isCompact = table.dataset.dtCompact === 'true';
    var pageLength = parseInt(table.dataset.dtPageLength || (isCompact ? '5' : '10'), 10);
    if (!pageLength || Number.isNaN(pageLength)) pageLength = 10;

    var nonOrderable = parseNonOrderable(table.dataset.dtNonOrderable);
    var columnDefs = [];
    if (nonOrderable.length) {
      columnDefs.push({ orderable: false, targets: nonOrderable });
    }

    var options = {
      processing: true,
      serverSide: true,
      ajax: {
        url: ajaxUrl,
        type: 'GET',
      },
      order: parseOrder(table.dataset.dtOrder),
      pageLength: pageLength,
      lengthMenu: [
        [10, 25, 50, 100],
        [10, 25, 50, 100],
      ],
      autoWidth: false,
      columnDefs: columnDefs,
      searching: !isCompact,
      lengthChange: !isCompact,
      info: !isCompact,
      language: {
        processing: 'Loading data...',
        search: 'Search:',
        lengthMenu: 'Show _MENU_ entries',
        info: 'Showing _START_ to _END_ of _TOTAL_ entries',
        infoEmpty: 'No entries available',
        infoFiltered: '(filtered from _MAX_ total entries)',
        zeroRecords: table.dataset.dtEmptyText || 'No matching records found.',
        emptyTable: table.dataset.dtEmptyText || 'No records available.',
      },
    };

    var instance = new window.DataTable(table, options);
    var wrapper = table.closest('.dt-container');
    if (wrapper) {
      wrapper.classList.add('iwira-dt-container');
    }

    table.dataset.dtInitialized = 'true';
    table._dtInstance = instance;
    return instance;
  }

  function initAll(root) {
    if (typeof window.DataTable === 'undefined') return;
    var scope = root || document;
    scope.querySelectorAll('table[data-datatable-url]').forEach(function (table) {
      initDataTable(table);
    });
  }

  window.IwiraDataTables = {
    initAll: initAll,
    initDataTable: initDataTable,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      initAll(document);
    });
  } else {
    initAll(document);
  }
})();
