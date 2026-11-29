"""Private JSON page text extractor and updater for Publisher Website Settings."""

from django.http import Http404

from apps.public.page_content_store import (
    WEBSITE_SEO_FIELDS_META,
    get_public_page_content,
    get_website_seo_settings,
    resolve_json_store_path,
    save_public_page_content,
    save_website_seo_settings,
)

EDITABLE_PAGES = {
    'tentang-kami': {
        'slug': 'tentang-kami',
        'title': 'About Us',
        'public_url_name': 'public:about',
        'public_path_label': '/tentang-kami/',
        'storage_rel_path': 'private_data/public_pages_content.json',
        'description': (
            'Edit text content on the About Us page (heading, intro, vision & mission, '
            'legality table, core values, and partnership block) stored in the private JSON file.'
        ),
        'fields_meta': {
            'title': {'label': 'Page Title', 'group': 'Header & Introduction', 'multiline': False},
            'lead': {'label': 'Subtitle / Lead', 'group': 'Header & Introduction', 'multiline': True},
            'intro_paragraph': {'label': 'Intro Paragraph', 'group': 'Header & Introduction', 'multiline': True},
            'vision_mission_heading': {
                'label': 'Vision & Mission Heading',
                'group': 'Vision & Mission',
                'multiline': False,
                'row_group': 'vision_header',
            },
            'vision_label': {
                'label': 'Vision Label',
                'group': 'Vision & Mission',
                'multiline': False,
                'row_group': 'vision_header',
            },
            'vision': {'label': 'Vision Text', 'group': 'Vision & Mission', 'multiline': True},
            'missions_label': {'label': 'Missions Label', 'group': 'Vision & Mission', 'multiline': False},
            'legal_heading': {'label': 'Legality Section Heading', 'group': 'Corporate Legality & Compliance', 'multiline': False},
            'legal_intro': {'label': 'Legality Intro', 'group': 'Corporate Legality & Compliance', 'multiline': True},
            'core_values_heading': {'label': 'Core Values Heading', 'group': 'Core Values', 'multiline': False},
            'core_values_intro': {'label': 'Core Values Intro', 'group': 'Core Values', 'multiline': True},
            'partnership_title': {'label': 'Partnership Title', 'group': 'Partnership', 'multiline': False},
            'partnership_text': {'label': 'Partnership Text', 'group': 'Partnership', 'multiline': True},
        },
        'collections': {
            'missions': {'group': 'Vision & Mission'},
            'legal_items': {'group': 'Corporate Legality & Compliance'},
            'core_values': {'group': 'Core Values'},
        },
    },
    'layanan': {
        'slug': 'layanan',
        'title': 'Services',
        'public_url_name': 'public:services',
        'public_path_label': '/layanan/',
        'storage_rel_path': 'private_data/public_pages_content.json',
        'description': (
            'Edit text content on the Services page (heading, intro, service pillars, '
            'publishing workflow steps, and FAQ) stored in the private JSON file.'
        ),
        'fields_meta': {
            'title': {'label': 'Page Title', 'group': 'Header & Introduction', 'multiline': False},
            'lead': {'label': 'Subtitle / Lead', 'group': 'Header & Introduction', 'multiline': True},
            'intro': {'label': 'Services Intro Text', 'group': 'Header & Introduction', 'multiline': True},
            'pillars_heading': {'label': 'Service Pillars Heading', 'group': 'Four Main Service Pillars', 'multiline': False},
            'pillars_subheading': {'label': 'Service Pillars Subheading', 'group': 'Four Main Service Pillars', 'multiline': True},
            'pillar_1_badge': {'label': 'Pillar 1 Badge', 'group': 'Service Pillar 1', 'multiline': False},
            'pillar_1_title': {'label': 'Pillar 1 Title', 'group': 'Service Pillar 1', 'multiline': False},
            'pillar_1_subtitle': {'label': 'Pillar 1 Subtitle', 'group': 'Service Pillar 1', 'multiline': True},
            'pillar_1_feature_1': {'label': 'Feature 1.1', 'group': 'Service Pillar 1', 'multiline': True},
            'pillar_1_feature_2': {'label': 'Feature 1.2', 'group': 'Service Pillar 1', 'multiline': True},
            'pillar_1_feature_3': {'label': 'Feature 1.3', 'group': 'Service Pillar 1', 'multiline': True},
            'pillar_1_feature_4': {'label': 'Feature 1.4', 'group': 'Service Pillar 1', 'multiline': True},
            'pillar_2_badge': {'label': 'Pillar 2 Badge', 'group': 'Service Pillar 2', 'multiline': False},
            'pillar_2_title': {'label': 'Pillar 2 Title', 'group': 'Service Pillar 2', 'multiline': False},
            'pillar_2_subtitle': {'label': 'Pillar 2 Subtitle', 'group': 'Service Pillar 2', 'multiline': True},
            'pillar_2_feature_1': {'label': 'Feature 2.1', 'group': 'Service Pillar 2', 'multiline': True},
            'pillar_2_feature_2': {'label': 'Feature 2.2', 'group': 'Service Pillar 2', 'multiline': True},
            'pillar_2_feature_3': {'label': 'Feature 2.3', 'group': 'Service Pillar 2', 'multiline': True},
            'pillar_3_badge': {'label': 'Pillar 3 Badge', 'group': 'Service Pillar 3', 'multiline': False},
            'pillar_3_title': {'label': 'Pillar 3 Title', 'group': 'Service Pillar 3', 'multiline': False},
            'pillar_3_subtitle': {'label': 'Pillar 3 Subtitle', 'group': 'Service Pillar 3', 'multiline': True},
            'pillar_3_feature_1': {'label': 'Feature 3.1', 'group': 'Service Pillar 3', 'multiline': True},
            'pillar_3_feature_2': {'label': 'Feature 3.2', 'group': 'Service Pillar 3', 'multiline': True},
            'pillar_3_feature_3': {'label': 'Feature 3.3', 'group': 'Service Pillar 3', 'multiline': True},
            'pillar_3_feature_4': {'label': 'Feature 3.4', 'group': 'Service Pillar 3', 'multiline': True},
            'pillar_4_badge': {'label': 'Pillar 4 Badge', 'group': 'Service Pillar 4', 'multiline': False},
            'pillar_4_title': {'label': 'Pillar 4 Title', 'group': 'Service Pillar 4', 'multiline': False},
            'pillar_4_subtitle': {'label': 'Pillar 4 Subtitle', 'group': 'Service Pillar 4', 'multiline': True},
            'pillar_4_feature_1': {'label': 'Feature 4.1', 'group': 'Service Pillar 4', 'multiline': True},
            'pillar_4_feature_2': {'label': 'Feature 4.2', 'group': 'Service Pillar 4', 'multiline': True},
            'pillar_4_feature_3': {'label': 'Feature 4.3', 'group': 'Service Pillar 4', 'multiline': True},
            'pillar_4_feature_4': {'label': 'Feature 4.4', 'group': 'Service Pillar 4', 'multiline': True},
            'workflow_heading': {'label': 'Publishing Workflow Heading', 'group': 'Publishing Workflow', 'multiline': False},
            'workflow_subheading': {'label': 'Publishing Workflow Subheading', 'group': 'Publishing Workflow', 'multiline': True},
            'workflow_1_title': {'label': 'Step 1 Title', 'group': 'Publishing Workflow', 'multiline': False},
            'workflow_1_desc': {'label': 'Step 1 Description', 'group': 'Publishing Workflow', 'multiline': True},
            'workflow_2_title': {'label': 'Step 2 Title', 'group': 'Publishing Workflow', 'multiline': False},
            'workflow_2_desc': {'label': 'Step 2 Description', 'group': 'Publishing Workflow', 'multiline': True},
            'workflow_3_title': {'label': 'Step 3 Title', 'group': 'Publishing Workflow', 'multiline': False},
            'workflow_3_desc': {'label': 'Step 3 Description', 'group': 'Publishing Workflow', 'multiline': True},
            'workflow_4_title': {'label': 'Step 4 Title', 'group': 'Publishing Workflow', 'multiline': False},
            'workflow_4_desc': {'label': 'Step 4 Description', 'group': 'Publishing Workflow', 'multiline': True},
            'workflow_5_title': {'label': 'Step 5 Title', 'group': 'Publishing Workflow', 'multiline': False},
            'workflow_5_desc': {'label': 'Step 5 Description', 'group': 'Publishing Workflow', 'multiline': True},
            'faq_heading': {'label': 'FAQ Section Heading', 'group': 'Services FAQ', 'multiline': False},
            'faq_subheading': {'label': 'FAQ Section Subheading', 'group': 'Services FAQ', 'multiline': True},
            'faq_1_question': {'label': 'Question 1', 'group': 'Services FAQ', 'multiline': False},
            'faq_1_answer': {'label': 'Answer 1', 'group': 'Services FAQ', 'multiline': True},
            'faq_2_question': {'label': 'Question 2', 'group': 'Services FAQ', 'multiline': False},
            'faq_2_answer': {'label': 'Answer 2', 'group': 'Services FAQ', 'multiline': True},
            'faq_3_question': {'label': 'Question 3', 'group': 'Services FAQ', 'multiline': False},
            'faq_3_answer': {'label': 'Answer 3', 'group': 'Services FAQ', 'multiline': True},
            'faq_4_question': {'label': 'Question 4', 'group': 'Services FAQ', 'multiline': False},
            'faq_4_answer': {'label': 'Answer 4', 'group': 'Services FAQ', 'multiline': True},
        },
    },
    'panduan-penulis': {
        'slug': 'panduan-penulis',
        'title': 'Author Guide',
        'public_url_name': 'public:author_guide',
        'public_path_label': '/panduan-penulis/',
        'storage_rel_path': 'private_data/public_pages_content.json',
        'description': (
            'Edit text content on the Author Guide page (manuscript requirements, book anatomy, '
            'Word templates, evaluation workflow, CTA, and FAQ) stored in the private JSON file.'
        ),
        'fields_meta': {
            'title': {'label': 'Page Title', 'group': 'Header & Introduction', 'multiline': False},
            'lead': {'label': 'Subtitle / Lead', 'group': 'Header & Introduction', 'multiline': True},
            'intro_prefix': {'label': 'Intro Text (Prefix)', 'group': 'Header & Introduction', 'multiline': True},
            'intro_highlight': {'label': 'Review Turnaround Highlight', 'group': 'Header & Introduction', 'multiline': False},
            'intro_suffix': {'label': 'Intro Text (Suffix)', 'group': 'Header & Introduction', 'multiline': True},
            'requirements_heading': {'label': 'Requirements Heading', 'group': '1. General Requirements & Manuscript Format', 'multiline': False},
            'requirements_subheading': {'label': 'Requirements Subheading', 'group': '1. General Requirements & Manuscript Format', 'multiline': True},
            'req_1_title': {'label': 'Requirement Group A Title', 'group': '1. General Requirements & Manuscript Format', 'multiline': False},
            'req_1_item_1': {'label': 'Requirement A.1', 'group': '1. General Requirements & Manuscript Format', 'multiline': True},
            'req_1_item_2': {'label': 'Requirement A.2', 'group': '1. General Requirements & Manuscript Format', 'multiline': True},
            'req_1_item_3': {'label': 'Requirement A.3', 'group': '1. General Requirements & Manuscript Format', 'multiline': True},
            'req_2_title': {'label': 'Requirement Group B Title', 'group': '1. General Requirements & Manuscript Format', 'multiline': False},
            'req_2_item_1': {'label': 'Requirement B.1', 'group': '1. General Requirements & Manuscript Format', 'multiline': True},
            'req_2_item_2': {'label': 'Requirement B.2', 'group': '1. General Requirements & Manuscript Format', 'multiline': True},
            'req_2_item_3': {'label': 'Requirement B.3', 'group': '1. General Requirements & Manuscript Format', 'multiline': True},
            'req_2_item_4': {'label': 'Requirement B.4', 'group': '1. General Requirements & Manuscript Format', 'multiline': True},
            'anatomy_heading': {'label': 'Book Anatomy Heading', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_subheading': {'label': 'Book Anatomy Subheading', 'group': '2. Manuscript Anatomy & Structure', 'multiline': True},
            'anatomy_1_title': {'label': 'Preliminary Part Title', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_1_item_1': {'label': 'Preliminary Item 1', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_1_item_2': {'label': 'Preliminary Item 2', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_1_item_3': {'label': 'Preliminary Item 3', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_1_item_4': {'label': 'Preliminary Item 4', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_2_title': {'label': 'Main Matter Title', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_2_item_1': {'label': 'Main Matter Item 1', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_2_item_2': {'label': 'Main Matter Item 2', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_2_item_3': {'label': 'Main Matter Item 3', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_2_item_4': {'label': 'Main Matter Item 4', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_3_title': {'label': 'Postliminary Part Title', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_3_item_1': {'label': 'Postliminary Item 1', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_3_item_2': {'label': 'Postliminary Item 2', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_3_item_3': {'label': 'Postliminary Item 3', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'anatomy_3_item_4': {'label': 'Postliminary Item 4', 'group': '2. Manuscript Anatomy & Structure', 'multiline': False},
            'templates_heading': {'label': 'Word Templates Heading', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'templates_subheading': {'label': 'Word Templates Subheading', 'group': '3. Download Manuscript Templates', 'multiline': True},
            'template_1_badge': {'label': 'Template 1 Badge', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_1_format': {'label': 'Template 1 Format', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_1_title': {'label': 'Template 1 Title', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_1_desc': {'label': 'Template 1 Description', 'group': '3. Download Manuscript Templates', 'multiline': True},
            'template_1_button': {'label': 'Template 1 Button Label', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_2_badge': {'label': 'Template 2 Badge', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_2_format': {'label': 'Template 2 Format', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_2_title': {'label': 'Template 2 Title', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_2_desc': {'label': 'Template 2 Description', 'group': '3. Download Manuscript Templates', 'multiline': True},
            'template_2_button': {'label': 'Template 2 Button Label', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_3_badge': {'label': 'Template 3 Badge', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_3_format': {'label': 'Template 3 Format', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_3_title': {'label': 'Template 3 Title', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'template_3_desc': {'label': 'Template 3 Description', 'group': '3. Download Manuscript Templates', 'multiline': True},
            'template_3_button': {'label': 'Template 3 Button Label', 'group': '3. Download Manuscript Templates', 'multiline': False},
            'evaluation_heading': {'label': 'Evaluation Workflow Heading', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'evaluation_subheading': {'label': 'Evaluation Workflow Subheading', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': True},
            'eval_1_title': {'label': 'Stage 1 Title', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_1_badge': {'label': 'Stage 1 Timeline Badge', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_1_desc': {'label': 'Stage 1 Description', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': True},
            'eval_2_title': {'label': 'Stage 2 Title', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_2_badge': {'label': 'Stage 2 Timeline Badge', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_2_desc': {'label': 'Stage 2 Description', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': True},
            'eval_3_title': {'label': 'Stage 3 Title', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_3_badge': {'label': 'Stage 3 Timeline Badge', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_3_desc': {'label': 'Stage 3 Description', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': True},
            'eval_4_title': {'label': 'Stage 4 Title', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_4_badge': {'label': 'Stage 4 Timeline Badge', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_4_desc': {'label': 'Stage 4 Description', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': True},
            'eval_5_title': {'label': 'Stage 5 Title', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_5_badge': {'label': 'Stage 5 Timeline Badge', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': False},
            'eval_5_desc': {'label': 'Stage 5 Description', 'group': '4. Evaluation & Acceptance Workflow', 'multiline': True},
            'cta_title': {'label': 'CTA Block Title', 'group': 'Call to Action (CTA)', 'multiline': False},
            'cta_description': {'label': 'CTA Block Description', 'group': 'Call to Action (CTA)', 'multiline': True},
            'cta_button': {'label': 'CTA Button Label', 'group': 'Call to Action (CTA)', 'multiline': False},
            'faq_heading': {'label': 'FAQ Section Heading', 'group': 'Author FAQ', 'multiline': False},
            'faq_subheading': {'label': 'FAQ Section Subheading', 'group': 'Author FAQ', 'multiline': True},
            'faq_1_question': {'label': 'FAQ Question 1', 'group': 'Author FAQ', 'multiline': False},
            'faq_1_answer': {'label': 'FAQ Answer 1', 'group': 'Author FAQ', 'multiline': True},
            'faq_2_question': {'label': 'FAQ Question 2', 'group': 'Author FAQ', 'multiline': False},
            'faq_2_answer': {'label': 'FAQ Answer 2', 'group': 'Author FAQ', 'multiline': True},
            'faq_3_question': {'label': 'FAQ Question 3', 'group': 'Author FAQ', 'multiline': False},
            'faq_3_answer': {'label': 'FAQ Answer 3', 'group': 'Author FAQ', 'multiline': True},
            'faq_4_question': {'label': 'FAQ Question 4', 'group': 'Author FAQ', 'multiline': False},
            'faq_4_answer': {'label': 'FAQ Answer 4', 'group': 'Author FAQ', 'multiline': True},
        },
    },
}


def get_editable_page_config(page_slug):
    cfg = EDITABLE_PAGES.get(page_slug)
    if cfg is None:
        raise Http404('Halaman statis tidak ditemukan.')
    return cfg


def extract_editable_fields(page_slug, base_dir=None):
    """Extract ordered plain-text fields for a page from the private JSON content store."""
    cfg = get_editable_page_config(page_slug)
    fields_meta = cfg.get('fields_meta', {})
    stored_values = get_public_page_content(page_slug, base_dir=base_dir)

    extracted = []
    for key, meta in fields_meta.items():
        value = str(stored_values.get(key, '') or '')
        extracted.append({
            'key': key,
            'label': meta.get('label', key.replace('_', ' ').title()),
            'group': meta.get('group', 'General Content'),
            'multiline': meta.get('multiline', len(value) > 90 or '\n' in value),
            'row_group': meta.get('row_group'),
            'value': value,
        })
    return extracted


def extract_editable_collections(page_slug, base_dir=None):
    """Extract dynamic list collections (e.g. missions, legal_items, core_values) for a page."""
    cfg = get_editable_page_config(page_slug)
    collections_cfg = cfg.get('collections', {})
    if not collections_cfg:
        return {}
    stored_values = get_public_page_content(page_slug, base_dir=base_dir)
    return {
        col_key: list(stored_values.get(col_key, []))
        for col_key in collections_cfg
    }


def update_editable_fields(page_slug, updated_values, extra_collections=None, base_dir=None):
    """Persist updated plain-text fields and dynamic collections to the private JSON content store."""
    cfg = get_editable_page_config(page_slug)
    allowed_keys = list(cfg.get('fields_meta', {}).keys())
    return save_public_page_content(
        page_slug,
        allowed_keys,
        updated_values,
        extra_collections=extra_collections,
        base_dir=base_dir,
    )


def list_editable_pages(base_dir=None):
    """Return metadata and field counts for all editable public pages stored in private JSON."""
    store_path = resolve_json_store_path(base_dir=base_dir)
    items = []
    for slug, cfg in EDITABLE_PAGES.items():
        fields = extract_editable_fields(slug, base_dir=base_dir)
        collections = extract_editable_collections(slug, base_dir=base_dir)
        collection_count = sum(len(v) for v in collections.values())
        items.append({
            **cfg,
            'field_count': len(fields) + collection_count,
            'storage_path': str(store_path),
        })
    return items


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
