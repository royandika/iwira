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

from apps.catalog.models import Book, BookCategory
from apps.content.models import Announcement
from apps.publisher.models import AuthorGuideline, PublisherProfile, PublishingService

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


def _serialize_db_book(book):
    author_slug = slugify(book.author) if any(a['slug'] == slugify(book.author) for a in AUTHORS) else None
    paragraphs = [p.strip() for p in book.description.splitlines() if p.strip()]
    summary = paragraphs[0] if paragraphs else book.description
    cover_url = book.cover.url if book.cover else static(DEFAULT_BOOK_COVER)
    cover_main_url = book.cover.url if book.cover else static(DEFAULT_BOOK_COVER_MAIN)
    return {
        'slug': book.slug,
        'title': book.title,
        'subtitle': book.subtitle or book.category.name,
        'category': book.category.name,
        'isbn': book.isbn or 'Dalam Proses ISBN',
        'e_isbn': book.e_isbn or '-',
        'author': book.author,
        'author_slug': author_slug,
        'author_role': 'Penulis Mitra Penerbit Iwira',
        'author_bio': f'{book.author} menerbitkan karya resmi ber-ISBN bersama Penerbit Iwira (PT Iwira Media Solusi).',
        'summary': summary,
        'description': book.description,
        'meta_description': summary[:155],
        'pages': str(book.pages),
        'pages_full': f'{book.pages} Halaman',
        'size': book.format,
        'size_full': book.format,
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM',
        'year': str(book.publication_year or 2026),
        'price_print': _format_idr(book.price) or 'Hubungi Redaksi',
        'price_ebook': _format_idr(book.ebook_price) or 'Tersedia',
        'cover_url': cover_url,
        'cover_main_url': cover_main_url,
        'format_note': f'Format Standar: {book.format}',
        'highlights': [
            ('Legalitas Penerbitan Resmi', 'Dikelola dan diterbitkan secara resmi melalui portal Penerbit Iwira.'),
            ('Standar Mutu Grafika', f'Dicetak dalam format {book.format} dengan ketebalan {book.pages} halaman.'),
        ],
        'chapters': [],
    }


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
        {'app_label': 'catalog', 'models': ['Book', 'BookCategory']},
        {'app_label': 'content', 'models': ['Announcement']},
        {'app_label': 'publisher', 'models': ['PublisherProfile', 'PublishingService', 'AuthorGuideline']},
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


def _seo_context(page_data, *, og_type='website'):
    return {
        'page_slug': page_data['page_slug'],
        'meta_title': page_data['meta_title'],
        'meta_description': page_data['meta_description'],
        'og_type': og_type,
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_home_context():
    page = dict(HOME_PAGE_DATA)
    profile = _get_active_publisher_profile()
    if profile:
        page['hero'] = {**HOME_PAGE_DATA['hero'], 'subtitle': profile.tagline}
    return {
        **_seo_context(page),
        'page': page,
        'featured_books': get_catalog_context(per_page=4)['books'],
        'latest_announcements': get_announcements_context(per_page=3)['articles'],
    }


def get_about_context():
    page = dict(ABOUT_PAGE_DATA)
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
        **_seo_context(page),
        'page': page,
    }


def get_services_context():
    page = dict(SERVICES_PAGE_DATA)
    try:
        has_services = PublishingService.objects.exists()
        if has_services:
            published_services = PublishingService.objects.filter(is_published=True).order_by('display_order', 'id')
            page['pillars'] = [
                {
                    'badge': svc.badge or 'Layanan Penerbitan',
                    'title': svc.name,
                    'subtitle': _format_idr(svc.price) if svc.price is not None else 'Konsultasi Fleksibel',
                    'description': svc.description,
                    'features': svc.feature_list or [svc.description],
                }
                for svc in published_services
            ]
    except (OperationalError, ProgrammingError):
        pass
    return {
        **_seo_context(page),
        'page': page,
    }


def get_author_guide_context():
    page = dict(AUTHOR_GUIDE_DATA)
    try:
        has_guidelines = AuthorGuideline.objects.exists()
        if has_guidelines:
            published = list(AuthorGuideline.objects.filter(is_published=True).order_by('display_order', 'id'))
            reqs = [g for g in published if g.section_group == AuthorGuideline.GROUP_REQUIREMENT]
            faqs = [g for g in published if g.section_group == AuthorGuideline.GROUP_FAQ]
            if reqs:
                page['requirements'] = [
                    {'title': g.title, 'items': g.point_list}
                    for g in reqs
                ]
            if faqs:
                page['faqs'] = [(g.title, g.content) for g in faqs]
            page['db_guidelines'] = published
    except (OperationalError, ProgrammingError):
        pass
    return {
        **_seo_context(page),
        'page': page,
    }


def _using_db_catalog():
    try:
        return Book.objects.exists()
    except (OperationalError, ProgrammingError):
        return False


def get_catalog_context(category='', page_number=None, per_page=4):
    normalized_category = category.strip()
    if normalized_category == 'Semua Kategori':
        normalized_category = ''

    if _using_db_catalog():
        qs = Book.objects.filter(publication_status=Book.STATUS_PUBLISHED).select_related('category')
        if normalized_category:
            qs = qs.filter(category__name=normalized_category)
        all_books = [_serialize_db_book(book) for book in qs]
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

    if normalized_category:
        meta_title = f'Katalog {normalized_category} | Penerbit Iwira'
        meta_description = (
            f'Koleksi buku kategori {normalized_category} ber-ISBN resmi terbitan '
            'Penerbit Iwira (PT Iwira Media Solusi).'
        )
    else:
        meta_title = CATALOG_PAGE_DATA['meta_title']
        meta_description = CATALOG_PAGE_DATA['meta_description']

    return {
        'page_slug': CATALOG_PAGE_DATA['page_slug'],
        'meta_title': meta_title,
        'meta_description': meta_description,
        'og_type': 'website',
        'page': CATALOG_PAGE_DATA,
        'books': page_obj.object_list,
        'page_obj': page_obj,
        'categories': categories,
        'active_category': normalized_category or 'Semua Kategori',
        'query_category': normalized_category,
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_book_detail_context(slug):
    if _using_db_catalog():
        db_book = Book.objects.filter(
            slug=slug,
            publication_status=Book.STATUS_PUBLISHED,
        ).select_related('category').first()
        if not db_book:
            raise Http404('Buku tidak ditemukan.')
        book = _serialize_db_book(db_book)
    else:
        raw_book = next((item for item in BOOKS if item['slug'] == slug), None)
        if not raw_book:
            raise Http404('Buku tidak ditemukan.')
        book = _serialize_fallback_book(raw_book)

    return {
        'page_slug': book['slug'],
        'meta_title': f"{book['title']} | Penerbit Iwira",
        'meta_description': book.get('meta_description') or book['summary'],
        'og_type': 'book',
        'book': book,
        'breadcrumbs': [
            {'label': 'Katalog Buku', 'url_name': 'public:books'},
            {'label': book['category'], 'url_name': None},
        ],
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_authors_context(page_number=None, per_page=4):
    paginator = Paginator(AUTHORS, per_page)
    page_obj = paginator.get_page(page_number)
    return {
        'page_slug': 'penulis',
        'meta_title': 'Daftar Penulis & Akademisi | Penerbit Iwira',
        'meta_description': 'Profil dosen, peneliti, praktisi, dan penulis buku ber-ISBN terbitan Penerbit Iwira.',
        'og_type': 'website',
        'authors': page_obj.object_list,
        'page_obj': page_obj,
        'missing_model_dependencies': get_missing_model_dependencies(),
    }


def get_author_detail_context(slug):
    author = next((item for item in AUTHORS if item['slug'] == slug), None)
    if not author:
        raise Http404('Penulis tidak ditemukan.')
    author_books = [_serialize_fallback_book(b) for b in BOOKS if b['author_slug'] == slug]
    return {
        'page_slug': author['slug'],
        'meta_title': f"{author['name']} | Profil Penulis Penerbit Iwira",
        'meta_description': author['bio'],
        'og_type': 'profile',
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
        return Announcement.objects.exists()
    except (OperationalError, ProgrammingError):
        return False


def get_announcements_context(page_number=None, per_page=2):
    if _using_db_announcements():
        live = [_serialize_db_announcement(ann) for ann in Announcement.objects.published()]
        if live:
            featured_article = live[0]
            remaining_articles = live[1:] if len(live) > 1 else live
        else:
            featured_article = None
            remaining_articles = []
    else:
        serialized = [_serialize_fallback_announcement(item) for item in ANNOUNCEMENTS]
        featured_article = next((item for item in serialized if item.get('is_featured')), serialized[0])
        remaining_articles = [item for item in serialized if item['slug'] != featured_article['slug']]

    paginator = Paginator(remaining_articles, per_page)
    page_obj = paginator.get_page(page_number)
    return {
        **_seo_context(ANNOUNCEMENTS_PAGE_DATA),
        'page': ANNOUNCEMENTS_PAGE_DATA,
        'featured_article': featured_article,
        'articles': page_obj.object_list,
        'page_obj': page_obj,
    }


def get_announcement_detail_context(slug):
    if _using_db_announcements():
        live_qs = Announcement.objects.published()
        db_ann = live_qs.filter(slug=slug).first()
        if not db_ann:
            raise Http404('Pengumuman atau artikel tidak ditemukan.')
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
            raise Http404('Pengumuman atau artikel tidak ditemukan.')
        article = _serialize_fallback_announcement(raw_article)
        related_articles = [
            _serialize_fallback_announcement(item)
            for item in ANNOUNCEMENTS
            if item['slug'] != article['slug']
        ][:2]

    return {
        'page_slug': article['slug'],
        'meta_title': f"{article['title']} | Pengumuman & Ruang Literasi Penerbit Iwira",
        'meta_description': article.get('meta_description') or article['excerpt'],
        'og_type': 'article',
        'article': article,
        'related_articles': related_articles,
        'breadcrumbs': [
            {'label': 'Pengumuman & Literasi', 'url_name': 'public:announcements'},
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
        **_seo_context(page),
        'page': page,
        'form': form,
    }
