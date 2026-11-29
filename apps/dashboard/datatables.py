"""Reusable server-side DataTables protocol parsing, ORM filtering, sorting, and slicing helpers."""

from functools import reduce
from operator import or_

from django.db.models import Q
from django.http import JsonResponse


def _parse_int(raw, default, *, minimum=0, maximum=None):
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    if value < minimum:
        return default
    if maximum is not None and value > maximum:
        return maximum
    return value


def parse_datatable_params(request):
    """Parse and sanitize DataTables server-side request query parameters."""
    draw = _parse_int(request.GET.get('draw'), 1, minimum=0)
    start = _parse_int(request.GET.get('start'), 0, minimum=0)
    raw_length = request.GET.get('length')
    if raw_length == '-1':
        length = 100
    else:
        length = _parse_int(raw_length, 10, minimum=1, maximum=100)

    search_value = (request.GET.get('search[value]') or '').strip()
    order_col_idx = _parse_int(request.GET.get('order[0][column]'), -1, minimum=-1)
    order_dir = 'desc' if (request.GET.get('order[0][dir]') or '').lower() == 'desc' else 'asc'
    return draw, start, length, search_value, order_col_idx, order_dir


def queryset_datatable_response(
    request,
    queryset,
    *,
    search_fields,
    order_fields,
    row_renderer,
):
    """Execute SQL-level COUNT, search, ordering, and LIMIT/OFFSET slicing for DataTables."""
    draw, start, length, search_value, order_col_idx, order_dir = parse_datatable_params(request)

    records_total = queryset.count()

    filtered_qs = queryset
    if search_value and search_fields:
        query = reduce(
            or_,
            (Q(**{f'{field}__icontains': search_value}) for field in search_fields),
        )
        filtered_qs = filtered_qs.filter(query)
        records_filtered = filtered_qs.count()
    else:
        records_filtered = records_total

    if 0 <= order_col_idx < len(order_fields):
        sort_spec = order_fields[order_col_idx]
        if sort_spec:
            cols = [sort_spec] if isinstance(sort_spec, str) else list(sort_spec)
            prefix = '-' if order_dir == 'desc' else ''
            filtered_qs = filtered_qs.order_by(*(f'{prefix}{col}' for col in cols))

    page_rows = list(filtered_qs[start:start + length])
    data = [row_renderer(obj) for obj in page_rows]

    return JsonResponse({
        'draw': draw,
        'recordsTotal': records_total,
        'recordsFiltered': records_filtered,
        'data': data,
    })


def sequence_datatable_response(
    request,
    items,
    *,
    search_extractor,
    sort_extractors,
    row_renderer,
):
    """Serve server-side DataTables JSON over small Python sequences without extra DB tables."""
    draw, start, length, search_value, order_col_idx, order_dir = parse_datatable_params(request)

    records_total = len(items)
    if search_value:
        needle = search_value.lower()
        filtered = [item for item in items if needle in search_extractor(item).lower()]
    else:
        filtered = list(items)

    records_filtered = len(filtered)

    if 0 <= order_col_idx < len(sort_extractors):
        extractor = sort_extractors[order_col_idx]
        if extractor is not None:
            filtered.sort(key=extractor, reverse=(order_dir == 'desc'))

    page_rows = filtered[start:start + length]
    data = [row_renderer(item) for item in page_rows]

    return JsonResponse({
        'draw': draw,
        'recordsTotal': records_total,
        'recordsFiltered': records_filtered,
        'data': data,
    })
