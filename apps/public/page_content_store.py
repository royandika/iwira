"""Secure private JSON content store for editable public pages."""

import json
import os
import re
import tempfile
from pathlib import Path

from django.conf import settings
from django.db import OperationalError, ProgrammingError, transaction
from django.http import Http404

from .data import (
    ABOUT_PAGE_DATA,
    ANNOUNCEMENTS_PAGE_DATA,
    AUTHOR_GUIDE_DATA,
    CATALOG_PAGE_DATA,
    CONTACT_PAGE_DATA,
    HOME_PAGE_DATA,
    SERVICES_PAGE_DATA,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
REPO_DEFAULT_JSON_PATH = REPO_ROOT / 'private_data' / 'public_pages_content.json'
_DEFAULT_SETTINGS_JSON_PATH = REPO_DEFAULT_JSON_PATH.resolve()

PUBLIC_PAGE_SLUGS = ('tentang-kami', 'layanan', 'panduan-penulis')
WEBSITE_SEO_KEY = 'website_seo'

ROBOTS_CHOICES = (
    ('index, follow', 'index, follow (Allow Indexing & Links)'),
    ('noindex, follow', 'noindex, follow (Hide Page, Follow Links)'),
    ('index, nofollow', 'index, nofollow (Allow Page, Do Not Follow Links)'),
    ('noindex, nofollow', 'noindex, nofollow (Block Indexing & Links)'),
)

TWITTER_CARD_CHOICES = (
    ('summary_large_image', 'Summary Large Image'),
    ('summary', 'Summary'),
)

WEBSITE_SEO_FIELDS_META = {
    'site_name': {
        'label': 'Site Name (og:site_name)',
        'group': 'Global SEO & Site Identity',
        'multiline': False,
        'required': True,
        'default': 'Penerbit Iwira',
    },
    'default_meta_title': {
        'label': 'Default Meta Title',
        'group': 'Global SEO & Site Identity',
        'multiline': False,
        'required': True,
        'default': HOME_PAGE_DATA['meta_title'],
    },
    'default_meta_description': {
        'label': 'Default Meta Description',
        'group': 'Global SEO & Site Identity',
        'multiline': True,
        'required': True,
        'default': (
            'Penerbit Iwira (PT Iwira Media Solusi) adalah mitra penerbitan tepercaya untuk dosen, '
            'akademisi, dan penulis umum. Layanan ISBN resmi, editing, layout, HKI, cetak cepat & distribusi luas.'
        ),
    },
    'meta_keywords': {
        'label': 'Default Meta Keywords',
        'group': 'Global SEO & Site Identity',
        'multiline': True,
        'required': False,
        'help_text': 'Separate keywords with commas.',
        'default': (
            'penerbit iwira, penerbit buku isbn, pt iwira media solusi, '
            'penerbit buku ajar, konversi tesis disertasi, layanan isbn resmi'
        ),
    },
    'meta_author': {
        'label': 'Meta Author / Publisher',
        'group': 'Global SEO & Site Identity',
        'multiline': False,
        'required': False,
        'default': 'PT Iwira Media Solusi',
    },
    'robots': {
        'label': 'Search Engine Robots Directive',
        'group': 'Global SEO & Site Identity',
        'multiline': False,
        'required': True,
        'choices': ROBOTS_CHOICES,
        'default': 'index, follow',
    },
    'site_base_url': {
        'label': 'Canonical Base URL',
        'group': 'Global SEO & Site Identity',
        'multiline': False,
        'required': False,
        'help_text': 'Optional full base URL without trailing slash (e.g. https://iwiramediasolusi.web.id).',
        'default': 'https://iwiramediasolusi.web.id',
    },
    'google_site_verification': {
        'label': 'Google Site Verification Token',
        'group': 'Global SEO & Site Identity',
        'multiline': False,
        'required': False,
        'help_text': 'Optional content value for <meta name="google-site-verification">.',
        'default': '',
    },
    'og_locale': {
        'label': 'Open Graph Locale (og:locale)',
        'group': 'Open Graph & Social Sharing',
        'multiline': False,
        'required': True,
        'default': 'id_ID',
    },
    'og_image': {
        'label': 'Default Social Image (og:image)',
        'group': 'Open Graph & Social Sharing',
        'multiline': False,
        'required': False,
        'help_text': 'Relative path starting with / (e.g. /static/...) or full https:// image URL.',
        'default': '/static/public/images/hero-book-mockup.DJSnIKY5_Z8h3ks.webp',
    },
    'twitter_card': {
        'label': 'Twitter / X Card Type',
        'group': 'Open Graph & Social Sharing',
        'multiline': False,
        'required': True,
        'choices': TWITTER_CARD_CHOICES,
        'default': 'summary_large_image',
    },
    'home_meta_title': {
        'label': 'Home Page — Meta Title',
        'group': 'Page SEO — Home & Information Pages',
        'multiline': False,
        'required': True,
        'default': HOME_PAGE_DATA['meta_title'],
    },
    'home_meta_description': {
        'label': 'Home Page — Meta Description',
        'group': 'Page SEO — Home & Information Pages',
        'multiline': True,
        'required': True,
        'default': HOME_PAGE_DATA['meta_description'],
    },
    'about_meta_title': {
        'label': 'About Us (/tentang-kami/) — Meta Title',
        'group': 'Page SEO — Home & Information Pages',
        'multiline': False,
        'required': True,
        'default': ABOUT_PAGE_DATA['meta_title'],
    },
    'about_meta_description': {
        'label': 'About Us (/tentang-kami/) — Meta Description',
        'group': 'Page SEO — Home & Information Pages',
        'multiline': True,
        'required': True,
        'default': ABOUT_PAGE_DATA['meta_description'],
    },
    'services_meta_title': {
        'label': 'Services (/layanan/) — Meta Title',
        'group': 'Page SEO — Home & Information Pages',
        'multiline': False,
        'required': True,
        'default': SERVICES_PAGE_DATA['meta_title'],
    },
    'services_meta_description': {
        'label': 'Services (/layanan/) — Meta Description',
        'group': 'Page SEO — Home & Information Pages',
        'multiline': True,
        'required': True,
        'default': SERVICES_PAGE_DATA['meta_description'],
    },
    'author_guide_meta_title': {
        'label': 'Author Guide (/panduan-penulis/) — Meta Title',
        'group': 'Page SEO — Home & Information Pages',
        'multiline': False,
        'required': True,
        'default': AUTHOR_GUIDE_DATA['meta_title'],
    },
    'author_guide_meta_description': {
        'label': 'Author Guide (/panduan-penulis/) — Meta Description',
        'group': 'Page SEO — Home & Information Pages',
        'multiline': True,
        'required': True,
        'default': AUTHOR_GUIDE_DATA['meta_description'],
    },
    'catalog_meta_title': {
        'label': 'Catalog (/katalog/) — Meta Title',
        'group': 'Page SEO — Catalog, Authors, News & Contact',
        'multiline': False,
        'required': True,
        'default': CATALOG_PAGE_DATA['meta_title'],
    },
    'catalog_meta_description': {
        'label': 'Catalog (/katalog/) — Meta Description',
        'group': 'Page SEO — Catalog, Authors, News & Contact',
        'multiline': True,
        'required': True,
        'default': CATALOG_PAGE_DATA['meta_description'],
    },
    'authors_meta_title': {
        'label': 'Authors (/penulis/) — Meta Title',
        'group': 'Page SEO — Catalog, Authors, News & Contact',
        'multiline': False,
        'required': True,
        'default': 'Daftar Penulis & Akademisi | Penerbit Iwira',
    },
    'authors_meta_description': {
        'label': 'Authors (/penulis/) — Meta Description',
        'group': 'Page SEO — Catalog, Authors, News & Contact',
        'multiline': True,
        'required': True,
        'default': 'Profil dosen, peneliti, praktisi, dan penulis buku ber-ISBN terbitan Penerbit Iwira.',
    },
    'announcements_meta_title': {
        'label': 'Articles (/artikel/) — Meta Title',
        'group': 'Page SEO — Catalog, Authors, News & Contact',
        'multiline': False,
        'required': True,
        'default': ANNOUNCEMENTS_PAGE_DATA['meta_title'],
    },
    'announcements_meta_description': {
        'label': 'Articles (/artikel/) — Meta Description',
        'group': 'Page SEO — Catalog, Authors, News & Contact',
        'multiline': True,
        'required': True,
        'default': ANNOUNCEMENTS_PAGE_DATA['meta_description'],
    },
    'contact_meta_title': {
        'label': 'Contact (/kontak/) — Meta Title',
        'group': 'Page SEO — Catalog, Authors, News & Contact',
        'multiline': False,
        'required': True,
        'default': CONTACT_PAGE_DATA['meta_title'],
    },
    'contact_meta_description': {
        'label': 'Contact (/kontak/) — Meta Description',
        'group': 'Page SEO — Catalog, Authors, News & Contact',
        'multiline': True,
        'required': True,
        'default': CONTACT_PAGE_DATA['meta_description'],
    },
}

DEFAULT_WEBSITE_SEO = {
    key: meta['default']
    for key, meta in WEBSITE_SEO_FIELDS_META.items()
}


def resolve_json_store_path(base_dir=None):
    """Resolve the private JSON file path while keeping test overrides isolated."""
    if base_dir is not None:
        return Path(base_dir) / 'private_data' / 'public_pages_content.json'

    configured = getattr(settings, 'PUBLIC_PAGES_CONTENT_FILE', None)
    if configured:
        configured_path = Path(configured)
        if configured_path.resolve() != _DEFAULT_SETTINGS_JSON_PATH:
            return configured_path

    private_root = getattr(settings, 'PRIVATE_DATA_ROOT', None)
    if private_root and Path(private_root).resolve() != (REPO_ROOT / 'private_data').resolve():
        return Path(private_root) / 'public_pages_content.json'

    return Path(settings.BASE_DIR) / 'private_data' / 'public_pages_content.json'


def _apply_private_permissions(path, is_dir=False):
    """Best-effort restrictive POSIX permissions (no-op where unsupported)."""
    try:
        os.chmod(path, 0o700 if is_dir else 0o600)
    except OSError:
        pass


def _read_json_dict(path):
    if not path.is_file():
        return {}
    raw = path.read_text(encoding='utf-8').strip()
    if not raw:
        return {}
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError(f'Invalid JSON structure in {path}: expected top-level object.')
    return parsed


def _is_custom_file_override(base_dir=None):
    """Return True when tests/callers explicitly point page_content_store to a custom JSON path."""
    if base_dir is not None:
        return True
    configured = getattr(settings, 'PUBLIC_PAGES_CONTENT_FILE', None)
    if configured and Path(configured).resolve() != _DEFAULT_SETTINGS_JSON_PATH:
        return True
    private_root = getattr(settings, 'PRIVATE_DATA_ROOT', None)
    if private_root and Path(private_root).resolve() != (REPO_ROOT / 'private_data').resolve():
        return True
    return False


def _seed_db_from_json_if_empty():
    """Populate PublicPageContentStore from repo JSON seed on first read if DB table is empty."""
    from apps.core.models import PublicPageContentStore

    if PublicPageContentStore.objects.exists():
        return
    if not REPO_DEFAULT_JSON_PATH.is_file():
        return
    seed_data = _read_json_dict(REPO_DEFAULT_JSON_PATH)
    if not seed_data:
        return
    with transaction.atomic():
        for key, value in seed_data.items():
            PublicPageContentStore.objects.get_or_create(
                key=str(key)[:80],
                defaults={'data': value if isinstance(value, dict) else {}},
            )


def load_all_pages_content(base_dir=None):
    """Load all pages' editable content from DB store (or custom JSON override in tests)."""
    if not _is_custom_file_override(base_dir=base_dir):
        try:
            from apps.core.models import PublicPageContentStore

            _seed_db_from_json_if_empty()
            rows = list(PublicPageContentStore.objects.all())
            if rows:
                return {row.key: row.data for row in rows}
        except (OperationalError, ProgrammingError):
            pass

    store_path = resolve_json_store_path(base_dir=base_dir)
    if store_path.is_file():
        return _read_json_dict(store_path)

    if store_path.resolve() != REPO_DEFAULT_JSON_PATH.resolve() and REPO_DEFAULT_JSON_PATH.is_file():
        return _read_json_dict(REPO_DEFAULT_JSON_PATH)

    return {}


def _extract_numbered_sequence(raw_dict, prefix, suffix=''):
    """Collect legacy numbered keys like mission_1..N in numeric order."""
    pattern = re.compile(rf'^{re.escape(prefix)}(\d+){re.escape(suffix)}$')
    matches = []
    for key, val in raw_dict.items():
        m = pattern.match(key)
        if m:
            matches.append((int(m.group(1)), val))
    matches.sort(key=lambda pair: pair[0])
    return [str(val) for _idx, val in matches if str(val or '').strip()]


def _normalize_about_page_content(raw_data):
    """Normalize 'tentang-kami' JSON data with backward compatibility for legacy numbered keys."""
    if not isinstance(raw_data, dict):
        raw_data = {}

    data = dict(raw_data)

    if not data.get('intro_paragraph'):
        p1 = str(data.get('intro_paragraph_1', '') or '').strip()
        p2 = str(data.get('intro_paragraph_2', '') or '').strip()
        combined = '\n\n'.join(part for part in (p1, p2) if part)
        if combined:
            data['intro_paragraph'] = combined

    if not isinstance(data.get('missions'), list):
        data['missions'] = _extract_numbered_sequence(data, 'mission_')

    if not isinstance(data.get('legal_items'), list):
        legacy_legal = []
        idx = 1
        while f'legal_{idx}_label' in data or f'legal_{idx}_value' in data:
            lbl = str(data.get(f'legal_{idx}_label', '') or '').strip()
            val = str(data.get(f'legal_{idx}_value', '') or '').strip()
            if lbl or val:
                legacy_legal.append({'label': lbl, 'value': val})
            idx += 1
        data['legal_items'] = legacy_legal

    if not isinstance(data.get('core_values'), list):
        legacy_values = []
        idx = 1
        while f'core_value_{idx}_title' in data or f'core_value_{idx}_desc' in data:
            title = str(data.get(f'core_value_{idx}_title', '') or '').strip()
            desc = str(data.get(f'core_value_{idx}_desc', '') or '').strip()
            if title or desc:
                legacy_values.append({'title': title, 'desc': desc})
            idx += 1
        data['core_values'] = legacy_values

    return data


def get_public_page_content(page_slug, base_dir=None):
    """Return content dictionary for an allowed public page slug."""
    if page_slug not in PUBLIC_PAGE_SLUGS:
        raise Http404('Halaman publik tidak ditemukan.')

    all_content = load_all_pages_content(base_dir=base_dir)
    page_data = all_content.get(page_slug, {})
    if page_slug == 'tentang-kami':
        return _normalize_about_page_content(page_data)
    return dict(page_data) if isinstance(page_data, dict) else {}


def _write_json_store(store_path, payload_dict):
    """Atomically write JSON data to the private store with restrictive permissions."""
    store_path.parent.mkdir(parents=True, exist_ok=True)
    _apply_private_permissions(store_path.parent, is_dir=True)

    payload = json.dumps(payload_dict, ensure_ascii=False, indent=2) + '\n'
    fd, tmp_name = tempfile.mkstemp(
        prefix=f'.{store_path.stem}_',
        suffix='.tmp',
        dir=str(store_path.parent),
    )
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        _apply_private_permissions(tmp_name, is_dir=False)
        os.replace(tmp_name, store_path)
        _apply_private_permissions(store_path, is_dir=False)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _persist_store_entry(entry_key, entry_data, all_content, *, base_dir=None):
    """Persist updated content atomically to DB (and mirror to local JSON when not on Vercel)."""
    if not _is_custom_file_override(base_dir=base_dir):
        from apps.core.models import PublicPageContentStore

        with transaction.atomic():
            _seed_db_from_json_if_empty()
            existing_row = PublicPageContentStore.objects.select_for_update().filter(key=entry_key).first()
            if existing_row is not None:
                existing_row.data = entry_data
                existing_row.save(update_fields=['data', 'updated_at'])
            else:
                PublicPageContentStore.objects.create(key=entry_key, data=entry_data)
        if os.environ.get('VERCEL'):
            return
        try:
            _write_json_store(resolve_json_store_path(base_dir=base_dir), all_content)
        except OSError:
            pass
        return

    _write_json_store(resolve_json_store_path(base_dir=base_dir), all_content)


def save_public_page_content(page_slug, allowed_keys, updated_values, extra_collections=None, base_dir=None):
    """Validate and atomically persist updated plain-text and list fields to DB/private JSON store."""
    if page_slug not in PUBLIC_PAGE_SLUGS:
        raise Http404('Halaman publik tidak ditemukan.')

    all_content = load_all_pages_content(base_dir=base_dir)
    existing_raw = all_content.get(page_slug, {})
    if page_slug == 'tentang-kami':
        existing_page_data = _normalize_about_page_content(existing_raw)
        clean_page_data = {
            key: existing_page_data.get(key, '')
            for key in allowed_keys
        }
        for col_key in ('missions', 'legal_items', 'core_values'):
            if col_key in existing_page_data:
                clean_page_data[col_key] = existing_page_data[col_key]
    else:
        clean_page_data = dict(existing_raw) if isinstance(existing_raw, dict) else {}

    updated_count = 0
    allowed_set = set(allowed_keys)
    for key in allowed_keys:
        if key in updated_values and key in allowed_set:
            normalized = (updated_values[key] or '').replace('\r\n', '\n').strip()
            clean_page_data[key] = normalized
            updated_count += 1

    if extra_collections:
        for col_key, col_value in extra_collections.items():
            if col_key not in ('missions', 'legal_items', 'core_values'):
                continue
            clean_page_data[col_key] = col_value
            updated_count += len(col_value)

    all_content[page_slug] = clean_page_data
    _persist_store_entry(page_slug, clean_page_data, all_content, base_dir=base_dir)
    return updated_count


def get_website_seo_settings(base_dir=None):
    """Return merged global and per-page SEO metadata from the private JSON store."""
    all_content = load_all_pages_content(base_dir=base_dir)
    stored = all_content.get(WEBSITE_SEO_KEY, {})
    merged = dict(DEFAULT_WEBSITE_SEO)
    if isinstance(stored, dict):
        for key in WEBSITE_SEO_FIELDS_META:
            if key in stored and stored[key] is not None:
                merged[key] = str(stored[key])
    return merged


def save_website_seo_settings(updated_values, base_dir=None):
    """Validate and atomically persist SEO metadata settings to DB/private JSON store."""
    all_content = load_all_pages_content(base_dir=base_dir)
    existing = get_website_seo_settings(base_dir=base_dir)

    updated_count = 0
    for key in WEBSITE_SEO_FIELDS_META:
        if key in updated_values:
            normalized = (updated_values[key] or '').replace('\r\n', '\n').strip()
            if key == 'site_base_url':
                normalized = normalized.rstrip('/')
            existing[key] = normalized
            updated_count += 1

    all_content[WEBSITE_SEO_KEY] = existing
    _persist_store_entry(WEBSITE_SEO_KEY, existing, all_content, base_dir=base_dir)
    return updated_count
