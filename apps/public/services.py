"""Public website data access and SEO context providers.

Queries domain models in apps.catalog, apps.content, and apps.publisher
directly so dashboard CMS changes appear immediately on the public website.
Falls back to structured sample data in apps.public.data only when a domain
table has not been populated yet.
"""

from django.apps import apps
from django.core.paginator import Paginator
from django.db import OperationalError, ProgrammingError
from django.http import Http404
from django.templatetags.static import static
from django.utils.text import slugify

from apps.catalog.models import Book, BookCategory, CatalogListing, Publication, SalesChannel
from apps.content.models import Article
from apps.publisher.models import PublisherProfile

from .data import (
    ABOUT_PAGE_DATA,
    ANNOUNCEMENTS,
    ANNOUNCEMENTS_PAGE_DATA,
    AUTHOR_GUIDE_DATA,
    AUTHORS,
    BOOKS,
    CATALOG_PAGE_DATA,
    CONTACT_PAGE_DATA,
    HOME_PAGE_DATA,
    SERVICES_PAGE_DATA,
)
from .page_content_store import get_public_page_content, get_website_seo_settings

DEFAULT_BOOK_COVER = 'public/images/product-image-1.Dqz5fi0L_KRkj7.avif'
DEFAULT_BOOK_COVER_MAIN = 'public/images/product-image-main-1.DocbQbk7_Zg1lkn.avif'
DEFAULT_ANNOUNCEMENT_IMAGE = 'public/images/post-1.BI8NM3Uo_19CKy4.avif'
DEFAULT_AUTHOR_AVATAR = 'public/images/jacob.BfQgWSmi_Z2br05N.avif'


def _format_idr(amount):
    if amount is None:
        return ''
    value = int(amount)
    return 'Rp ' + f'{value:,}'.replace(',', '.')


def _serialize_fallback_book(item):
    return {
        **item,
        'cover_url': static(item['cover']),
        'cover_main_url': static(item.get('cover_main') or item['cover']),
    }


def _serialize_catalog_listing(listing):
    """Serialize a visible CatalogListing linked to a PUBLISHED Publication -> Book."""
    publication = listing.publication
    book = publication.book
    author_display = book.author_display
    author_slug = (
        listing.author_slug
        or (slugify(author_display) if any(a['slug'] == slugify(author_display) for a in AUTHORS) else None)
    )
    description_text = listing.effective_description
    paragraphs = [p.strip() for p in description_text.splitlines() if p.strip()]
    summary = paragraphs[0] if paragraphs else description_text
    effective_cover = publication.effective_cover
    cover_url = effective_cover.url if effective_cover else static(DEFAULT_BOOK_COVER)
    cover_main_url = effective_cover.url if effective_cover else static(DEFAULT_BOOK_COVER_MAIN)
    pages_val = publication.pages or 100
    highlights = listing.highlights or [
        ('Legalitas Penerbitan Resmi', 'Dikelola dan diterbitkan secara resmi melalui portal Penerbit Iwira.'),
        ('Standar Mutu Grafika', f'Dicetak dalam format {publication.format} dengan ketebalan {pages_val} halaman.'),
    ]
    channels = [
        {
            'code': link.channel.code,
            'name': link.channel.name,
            'label': link.display_label,
            'url': link.url,
        }
        for link in listing.active_channels
    ]
    channels_by_code = {ch['code']: ch['url'] for ch in channels}
    return {
        'slug': book.slug,
        'title': book.title,
        'subtitle': book.subtitle or book.category.name,
        'category': book.category.name,
        'isbn': publication.isbn or 'Dalam Proses ISBN',
        'e_isbn': publication.e_isbn or '-',
        'author': author_display,
        'author_slug': author_slug,
        'author_role': listing.author_role or 'Penulis Mitra Penerbit Iwira',
        'author_bio': (
            listing.author_bio
            or f'{author_display} menerbitkan karya resmi ber-ISBN bersama Penerbit Iwira (PT Iwira Media Solusi).'
        ),
        'summary': summary,
        'description': description_text,
        'meta_description': listing.meta_description or summary[:155],
        'pages': str(pages_val),
        'pages_full': listing.pages_full or f'{pages_val} Halaman',
        'edition': publication.edition or 'Cetakan Pertama',
        'size': publication.format,
        'size_full': publication.format,
        'paper': listing.paper or publication.paper or 'Bookpaper 72 GSM / Art Carton 260 GSM',
        'year': str(publication.publication_year or 2026),
        'price_print': _format_idr(listing.price) or 'Hubungi Redaksi',
        'price_ebook': _format_idr(listing.ebook_price) or 'Tersedia',
        'featured': listing.featured,
        'display_order': listing.display_order,
        'cover_url': cover_url,
        'cover_main_url': cover_main_url,
        'format_note': listing.format_note or f'Format Standar: {publication.format}',
        'highlights': highlights,
        'chapters': listing.chapters or [],
        'channels': channels,
        'shopee_url': channels_by_code.get('shopee', ''),
        'tokopedia_url': channels_by_code.get('tokopedia', ''),
    }


def _serialize_db_book(book):
    """Backward-compatible wrapper serializing a Book via its primary Publication and CatalogListing."""
    pub = book.primary_publication or Publication(book=book)
    listing = getattr(pub, 'catalog_listing', None) if pub.pk else None
    if listing is None:
        listing = CatalogListing(publication=pub)
    return _serialize_catalog_listing(listing)


def _serialize_fallback_announcement(item):
    return {
        **item,
        'image_url': static(item['image']),
        'author_avatar_url': static(item['author_avatar']),
    }


def _serialize_db_announcement(ann):
    paragraphs = [p.strip() for p in ann.content.splitlines() if p.strip()] or [ann.content]
    excerpt = ann.excerpt.strip() or (paragraphs[0][:180] if paragraphs else '')
    date_dt = ann.published_at or ann.scheduled_for or ann.created_at
    return {
        'slug': ann.slug,
        'legacy_slugs': [],
        'title': ann.title,
        'excerpt': excerpt,
        'meta_description': excerpt[:155],
        'date': date_dt.strftime('%d %B %Y'),
        'category': ann.category,
        'read_time': f'{max(1, len(ann.content.split()) // 180)} menit baca',
        'image_url': ann.cover_image.url if ann.cover_image else static(DEFAULT_ANNOUNCEMENT_IMAGE),
        'author_name': ann.author_name or 'Tim Redaksi Iwira',
        'author_role': 'Redaksi Penerbit Iwira',
        'author_avatar_url': static(DEFAULT_AUTHOR_AVATAR),
        'paragraphs': paragraphs,
    }


def _get_active_publisher_profile():
    try:
        return PublisherProfile.objects.filter(is_active=True).first()
    except (OperationalError, ProgrammingError):
        return None


def get_missing_model_dependencies():
    """Return dependency descriptors for any core public apps still missing models."""
    required = (
        {'app_label': 'catalog', 'models': ['Book', 'BookAuthor', 'BookCategory', 'Publication', 'CatalogListing', 'SalesChannel', 'CatalogListingChannel']},
        {'app_label': 'content', 'models': ['Article']},
        {'app_label': 'publisher', 'models': ['PublisherProfile']},
    )
    missing = []
    for dep in required:
        try:
            app_config = apps.get_app_config(dep['app_label'])
            has_models = any(True for _ in app_config.get_models())
        except LookupError:
            has_models = False
        if not has_models:
            missing.append(dep)
    return missing


def build_site_seo_context():
    seo = get_website_seo_settings()
    og_image = seo.get('og_image', '').strip()
    base_url = seo.get('site_base_url', '').strip().rstrip('/')
    if og_image.startswith('/'):
        og_image_url = f'{base_url}{og_image}' if base_url else og_image
    else:
        og_image_url = og_image
    return {
        **seo,
        'site_base_url': base_url,
        'og_image_url': og_image_url,
    }


def _seo_context(page_data, *, seo_page_key=None, og_type='website'):
    site_seo = build_site_seo_context()
    meta_title = (
        site_seo.get(f'{seo_page_key}_meta_title') if seo_page_key else ''
    ) or page_data.get('meta_title') or site_seo.get('default_meta_title', '')
    meta_description = (
        site_seo.get(f'{seo_page_key}_meta_description') if seo_page_key else ''
    ) or page_data.get('meta_description') or site_seo.get('default_meta_description', '')
    return {
        'page_slug': page_data['page_slug'],
        'meta_title': meta_title,
        'meta_description': meta_description,
        'og_type': og_type,
        'site_seo': site_seo,
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_home_context():
    page = dict(HOME_PAGE_DATA)
    profile = _get_active_publisher_profile()
    if profile:
        page['hero'] = {**HOME_PAGE_DATA['hero'], 'subtitle': profile.tagline}
    return {
        **_seo_context(page, seo_page_key='home'),
        'page': page,
        'featured_books': get_catalog_context(per_page=4, featured_first=True)['books'],
        'latest_announcements': get_announcements_context(per_page=3)['articles'],
    }


def get_about_context():
    page = dict(ABOUT_PAGE_DATA)
    page_content = get_public_page_content('tentang-kami')
    raw_intro = str(page_content.get('intro_paragraph', '') or '').strip()
    about_intro_paragraphs = [
        chunk.strip()
        for chunk in raw_intro.split('\n\n')
        if chunk.strip()
    ]
    if not about_intro_paragraphs and raw_intro:
        about_intro_paragraphs = [raw_intro]
    profile = _get_active_publisher_profile()
    if profile:
        page['title'] = f'Profil Penerbit {profile.legal_name}'
        page['intro_paragraphs'] = [profile.description, *ABOUT_PAGE_DATA['intro_paragraphs'][1:]]
        page['vision'] = f'"{profile.vision}"' if not profile.vision.startswith('"') else profile.vision
        if profile.mission_list:
            page['missions'] = profile.mission_list
        page['legal_items'] = [
            ('Nama Badan Usaha', profile.legal_name),
            ('Brand Penerbit', profile.imprint_name),
            ('Nomor Induk Berusaha (NIB)', profile.nib_status),
            ('Status Keanggotaan', profile.perpusnas_status),
            ABOUT_PAGE_DATA['legal_items'][4],
        ]
    return {
        **_seo_context(page, seo_page_key='about'),
        'page': page,
        'page_content': page_content,
        'about_intro_paragraphs': about_intro_paragraphs,
        'has_db_profile': profile is not None,
    }


def get_services_context():
    page = dict(SERVICES_PAGE_DATA)
    return {
        **_seo_context(page, seo_page_key='services'),
        'page': page,
        'page_content': get_public_page_content('layanan'),
    }


def get_author_guide_context():
    page = dict(AUTHOR_GUIDE_DATA)
    return {
        **_seo_context(page, seo_page_key='author_guide'),
        'page': page,
        'page_content': get_public_page_content('panduan-penulis'),
    }


def _using_db_catalog():
    try:
        return (
            CatalogListing.objects.filter(
                publication__production_status=Publication.STATUS_PUBLISHED,
                is_visible=True,
            ).exists()
            or Publication.objects.filter(production_status=Publication.STATUS_PUBLISHED).exists()
        )
    except (OperationalError, ProgrammingError):
        return False


def get_catalog_context(category='', page_number=None, per_page=4, *, featured_first=False):
    normalized_category = category.strip()
    if normalized_category == 'Semua Kategori':
        normalized_category = ''

    if _using_db_catalog():
        ordering = ('-featured', 'display_order', '-created_at') if featured_first else ('display_order', '-featured', '-created_at')
        qs = (
            CatalogListing.objects.select_related('publication', 'publication__book', 'publication__book__category')
            .prefetch_related('publication__book__book_authors__author', 'channel_links__channel')
            .filter(
                publication__production_status=Publication.STATUS_PUBLISHED,
                is_visible=True,
            )
            .order_by(*ordering)
        )
        if normalized_category:
            qs = qs.filter(publication__book__category__name=normalized_category)
        paginator = Paginator(qs, per_page)
        page_obj = paginator.get_page(page_number)
        serialized_books = [_serialize_catalog_listing(listing) for listing in page_obj.object_list]
        db_cats = list(
            BookCategory.objects.filter(is_active=True)
            .order_by('display_order', 'name')
            .values_list('name', flat=True)
        )
        categories = ['Semua Kategori', *db_cats] if db_cats else CATALOG_PAGE_DATA['categories']
    else:
        all_books = [
            _serialize_fallback_book(book)
            for book in BOOKS
            if not normalized_category or book['category'] == normalized_category
        ]
        categories = CATALOG_PAGE_DATA['categories']
        paginator = Paginator(all_books, per_page)
        page_obj = paginator.get_page(page_number)
        serialized_books = page_obj.object_list

    site_seo = build_site_seo_context()
    if normalized_category:
        meta_title = f'Katalog {normalized_category} | {site_seo.get("site_name") or "Penerbit Iwira"}'
        meta_description = (
            f'Koleksi buku kategori {normalized_category} ber-ISBN resmi terbitan '
            'Penerbit Iwira (PT Iwira Media Solusi).'
        )
    else:
        meta_title = site_seo.get('catalog_meta_title') or CATALOG_PAGE_DATA['meta_title']
        meta_description = site_seo.get('catalog_meta_description') or CATALOG_PAGE_DATA['meta_description']

    return {
        'page_slug': CATALOG_PAGE_DATA['page_slug'],
        'meta_title': meta_title,
        'meta_description': meta_description,
        'og_type': 'website',
        'site_seo': site_seo,
        'page': CATALOG_PAGE_DATA,
        'books': serialized_books,
        'page_obj': page_obj,
        'categories': categories,
        'active_category': normalized_category or 'Semua Kategori',
        'query_category': normalized_category,
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_book_detail_context(slug):
    if _using_db_catalog():
        listing = (
            CatalogListing.objects.select_related('publication', 'publication__book', 'publication__book__category')
            .prefetch_related('publication__book__book_authors__author', 'channel_links__channel')
            .filter(
                publication__book__slug=slug,
                publication__production_status=Publication.STATUS_PUBLISHED,
                is_visible=True,
            )
            .first()
        )
        if not listing:
            raise Http404('Buku tidak ditemukan.')
        book = _serialize_catalog_listing(listing)
    else:
        raw_book = next((item for item in BOOKS if item['slug'] == slug), None)
        if not raw_book:
            raise Http404('Buku tidak ditemukan.')
        book = _serialize_fallback_book(raw_book)

    site_seo = build_site_seo_context()
    return {
        'page_slug': book['slug'],
        'meta_title': f"{book['title']} | {site_seo.get('site_name') or 'Penerbit Iwira'}",
        'meta_description': book.get('meta_description') or book['summary'],
        'og_type': 'book',
        'site_seo': site_seo,
        'book': book,
        'breadcrumbs': [
            {'label': 'Katalog Buku', 'url_name': 'public:books'},
            {'label': book['category'], 'url_name': None},
        ],
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_authors_context(page_number=None, per_page=4):
    site_seo = build_site_seo_context()
    paginator = Paginator(AUTHORS, per_page)
    page_obj = paginator.get_page(page_number)
    return {
        'page_slug': 'penulis',
        'meta_title': site_seo.get('authors_meta_title') or 'Daftar Penulis & Akademisi | Penerbit Iwira',
        'meta_description': (
            site_seo.get('authors_meta_description')
            or 'Profil dosen, peneliti, praktisi, dan penulis buku ber-ISBN terbitan Penerbit Iwira.'
        ),
        'og_type': 'website',
        'site_seo': site_seo,
        'authors': page_obj.object_list,
        'page_obj': page_obj,
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_author_detail_context(slug):
    author = next((item for item in AUTHORS if item['slug'] == slug), None)
    if not author:
        raise Http404('Penulis tidak ditemukan.')
    site_seo = build_site_seo_context()
    author_books = [_serialize_fallback_book(b) for b in BOOKS if b['author_slug'] == slug]
    return {
        'page_slug': author['slug'],
        'meta_title': f"{author['name']} | Profil Penulis {site_seo.get('site_name') or 'Penerbit Iwira'}",
        'meta_description': author['bio'],
        'og_type': 'profile',
        'site_seo': site_seo,
        'author': author,
        'author_books': author_books,
        'breadcrumbs': [
            {'label': 'Daftar Penulis', 'url_name': 'public:authors'},
            {'label': author['name'], 'url_name': None},
        ],
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def _using_db_announcements():
    try:
        return Article.objects.exists()
    except (OperationalError, ProgrammingError):
        return False


def get_announcements_context(page_number=None, per_page=2):
    if _using_db_announcements():
        live_qs = Article.objects.published()
        total_live = live_qs.count()
        if total_live > 0:
            featured_obj = live_qs.first()
            featured_article = _serialize_db_announcement(featured_obj)
            remaining_qs = live_qs.exclude(pk=featured_obj.pk) if total_live > 1 else live_qs
            paginator = Paginator(remaining_qs, per_page)
            page_obj = paginator.get_page(page_number)
            serialized_articles = [_serialize_db_announcement(ann) for ann in page_obj.object_list]
        else:
            featured_article = None
            paginator = Paginator([], per_page)
            page_obj = paginator.get_page(page_number)
            serialized_articles = []
    else:
        serialized = [_serialize_fallback_announcement(item) for item in ANNOUNCEMENTS]
        featured_article = next((item for item in serialized if item.get('is_featured')), serialized[0])
        remaining_articles = [item for item in serialized if item['slug'] != featured_article['slug']]
        paginator = Paginator(remaining_articles, per_page)
        page_obj = paginator.get_page(page_number)
        serialized_articles = page_obj.object_list

    return {
        **_seo_context(ANNOUNCEMENTS_PAGE_DATA, seo_page_key='announcements'),
        'page': ANNOUNCEMENTS_PAGE_DATA,
        'featured_article': featured_article,
        'articles': serialized_articles,
        'page_obj': page_obj,
    }


def get_announcement_detail_context(slug):
    if _using_db_announcements():
        live_qs = Article.objects.published()
        db_ann = live_qs.filter(slug=slug).first()
        if not db_ann:
            raise Http404('Artikel tidak ditemukan.')
        article = _serialize_db_announcement(db_ann)
        related_articles = [_serialize_db_announcement(rel) for rel in live_qs.exclude(pk=db_ann.pk)[:2]]
    else:
        raw_article = next(
            (
                item for item in ANNOUNCEMENTS
                if item['slug'] == slug or slug in item.get('legacy_slugs', [])
            ),
            None,
        )
        if not raw_article:
            raise Http404('Artikel tidak ditemukan.')
        article = _serialize_fallback_announcement(raw_article)
        related_articles = [
            _serialize_fallback_announcement(item)
            for item in ANNOUNCEMENTS
            if item['slug'] != article['slug']
        ][:2]

    site_seo = build_site_seo_context()
    return {
        'page_slug': article['slug'],
        'meta_title': f"{article['title']} | Artikel dan Ruang Literasi {site_seo.get('site_name') or 'Penerbit Iwira'}",
        'meta_description': article.get('meta_description') or article['excerpt'],
        'og_type': 'article',
        'site_seo': site_seo,
        'article': article,
        'related_articles': related_articles,
        'breadcrumbs': [
            {'label': 'Artikel dan Ruang Literasi', 'url_name': 'public:articles'},
            {'label': article['category'], 'url_name': None},
        ],
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_contact_context(form):
    page = dict(CONTACT_PAGE_DATA)
    profile = _get_active_publisher_profile()
    if profile:
        page['company_name'] = profile.legal_name
        page['office_location'] = profile.city
        page['email'] = profile.email
    return {
        **_seo_context(page, seo_page_key='contact'),
        'page': page,
        'form': form,
    }
