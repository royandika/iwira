"""Private JSON SEO metadata extractor and updater for Publisher Website Settings."""

from apps.public.page_content_store import (
    WEBSITE_SEO_FIELDS_META,
    get_website_seo_settings,
    save_website_seo_settings,
)


def extract_website_seo_fields(base_dir=None):
    """Extract ordered SEO metadata fields from the private JSON store."""
    stored_values = get_website_seo_settings(base_dir=base_dir)
    extracted = []
    for key, meta in WEBSITE_SEO_FIELDS_META.items():
        value = str(stored_values.get(key, '') or '')
        extracted.append({
            'key': key,
            'label': meta['label'],
            'group': meta['group'],
            'multiline': meta.get('multiline', False),
            'required': meta.get('required', True),
            'choices': meta.get('choices'),
            'help_text': meta.get('help_text', ''),
            'value': value,
        })
    return extracted


def update_website_seo_fields(updated_values, base_dir=None):
    """Persist updated website SEO metadata to the private JSON store."""
    return save_website_seo_settings(updated_values, base_dir=base_dir)
