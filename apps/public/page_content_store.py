"""Secure private JSON store for website Metadata & SEO settings."""

import json
import os
import tempfile
from pathlib import Path

from django.conf import settings

from .data import (
    ANNOUNCEMENTS_PAGE_DATA,
    AUTHOR_GUIDE_DATA,
    ABOUT_PAGE_DATA,
    CATALOG_PAGE_DATA,
    CONTACT_PAGE_DATA,
    HOME_PAGE_DATA,
    SERVICES_PAGE_DATA,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
REPO_DEFAULT_SEO_PATH = REPO_ROOT / 'private_data' / 'website_seo.json'
_DEFAULT_SETTINGS_SEO_PATH = REPO_DEFAULT_SEO_PATH.resolve()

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
    """Resolve the private JSON file path for Website SEO settings."""
    if base_dir is not None:
        return Path(base_dir) / 'private_data' / 'website_seo.json'

    configured = getattr(settings, 'WEBSITE_SEO_FILE', None)
    if configured:
        configured_path = Path(configured)
        if configured_path.resolve() != _DEFAULT_SETTINGS_SEO_PATH:
            return configured_path

    private_root = getattr(settings, 'PRIVATE_DATA_ROOT', None)
    if private_root and Path(private_root).resolve() != (REPO_ROOT / 'private_data').resolve():
        return Path(private_root) / 'website_seo.json'

    return Path(settings.BASE_DIR) / 'private_data' / 'website_seo.json'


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


def get_website_seo_settings(base_dir=None):
    """Return merged global and per-page SEO metadata from the private JSON store."""
    store_path = resolve_json_store_path(base_dir=base_dir)
    if store_path.is_file():
        raw_data = _read_json_dict(store_path)
    elif store_path.resolve() != REPO_DEFAULT_SEO_PATH.resolve() and REPO_DEFAULT_SEO_PATH.is_file():
        raw_data = _read_json_dict(REPO_DEFAULT_SEO_PATH)
    else:
        raw_data = {}

    stored = raw_data.get(WEBSITE_SEO_KEY, raw_data) if isinstance(raw_data, dict) else {}
    merged = dict(DEFAULT_WEBSITE_SEO)
    if isinstance(stored, dict):
        for key in WEBSITE_SEO_FIELDS_META:
            if key in stored and stored[key] is not None:
                merged[key] = str(stored[key])
    return merged


def save_website_seo_settings(updated_values, base_dir=None):
    """Validate and atomically persist SEO metadata settings to the private JSON store."""
    existing = get_website_seo_settings(base_dir=base_dir)

    updated_count = 0
    for key in WEBSITE_SEO_FIELDS_META:
        if key in updated_values:
            normalized = (updated_values[key] or '').replace('\r\n', '\n').strip()
            if key == 'site_base_url':
                normalized = normalized.rstrip('/')
            existing[key] = normalized
            updated_count += 1

    store_path = resolve_json_store_path(base_dir=base_dir)
    _write_json_store(store_path, existing)
    return updated_count
