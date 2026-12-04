"""Domain services for Book bibliographic creation, Publication production lifecycle, and Submission handoff."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import (
    Book,
    BookAuthor,
    BookCategory,
    CatalogListing,
    CatalogListingChannel,
    Publication,
    SalesChannel,
    ensure_default_sales_channels,
)
from apps.core.services import record_activity
from apps.submission.models import ManuscriptSubmission

PUBLICATION_ALLOWED_TRANSITIONS = {
    Publication.STATUS_NOT_STARTED: {
        Publication.STATUS_IN_PRODUCTION,
    },
    Publication.STATUS_IN_PRODUCTION: {
        Publication.STATUS_READY_TO_PUBLISH,
    },
    Publication.STATUS_READY_TO_PUBLISH: {
        Publication.STATUS_IN_PRODUCTION,
        Publication.STATUS_PUBLISHED,
    },
    Publication.STATUS_PUBLISHED: {
        Publication.STATUS_ARCHIVED,
    },
    Publication.STATUS_ARCHIVED: {
        Publication.STATUS_PUBLISHED,
    },
}


class InvalidPublicationTransition(ValidationError):
    """Raised when an invalid Publication production/publication transition is attempted."""


def can_transition_publication(old_status, new_status):
    if old_status == new_status:
        return True
    return new_status in PUBLICATION_ALLOWED_TRANSITIONS.get(old_status, set())


def _assert_publisher_or_admin(actor, message):
    if not getattr(actor, 'is_authenticated', False):
        raise PermissionDenied(message)
    if actor.is_superuser or actor.role == User.Role.ADMIN:
        return
    if actor.role == User.Role.PUBLISHER and actor.is_active and actor.has_perm('accounts.manage_publisher_data'):
        return
    raise PermissionDenied(message)


@transaction.atomic
def create_book_from_submission(
    submission,
    actor,
    *,
    cover=None,
    start_production=True,
    publication_year=None,
):
    """Convert a RECOMMENDED_ACCEPTED ManuscriptSubmission into Book + BookAuthor + Publication.

    Submission editorial status stays RECOMMENDED_ACCEPTED and is never mutated into PUBLISHED.
    """
    _assert_publisher_or_admin(
        actor,
        'Hanya Penerbit atau Admin yang dapat membuat Book dan memulai produksi.',
    )
    if submission.current_status != ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED:
        raise ValidationError(
            'Hanya submission berstatus RECOMMENDED_ACCEPTED yang dapat dijadikan Book / masuk produksi.'
        )

    existing = Book.objects.filter(source_submission=submission).first()
    if existing:
        pub = existing.primary_publication
        if pub is None:
            pub = Publication.objects.create(
                book=existing,
                pages=submission.estimated_pages or 100,
                publication_year=publication_year or timezone.now().year,
                production_status=(
                    Publication.STATUS_IN_PRODUCTION
                    if start_production
                    else Publication.STATUS_NOT_STARTED
                ),
            )
        return existing, pub

    category, _ = BookCategory.objects.get_or_create(
        name=submission.category,
        defaults={'description': f'Kategori buku {submission.category}', 'is_active': True},
    )
    book = Book.objects.create(
        title=submission.title,
        subtitle=submission.subtitle,
        category=category,
        description=submission.synopsis,
        cover=cover,
        source_submission=submission,
    )
    BookAuthor.objects.create(
        book=book,
        author=submission.author,
        author_name=submission.author.display_name_with_titles,
        role=BookAuthor.ROLE_PRIMARY,
        display_order=1,
    )
    publication = Publication.objects.create(
        book=book,
        pages=submission.estimated_pages or 100,
        publication_year=publication_year or timezone.now().year,
        production_status=(
            Publication.STATUS_IN_PRODUCTION
            if start_production
            else Publication.STATUS_NOT_STARTED
        ),
    )
    record_activity(
        actor,
        'CREATE_BOOK_FROM_SUBMISSION',
        target_type='Book',
        target_label=book.title,
        description=f'Membuat Book dari submission {submission.submission_code} ({publication.get_production_status_display()}).',
    )
    return book, publication


@transaction.atomic
def transition_publication_status(publication, new_status, actor, *, notes=''):
    """Validate role, state transition, and mandatory completeness before updating Publication status."""
    _assert_publisher_or_admin(
        actor,
        'Hanya Penerbit atau Admin yang dapat mengubah status produksi/publikasi buku.',
    )
    old_status = publication.production_status
    if not can_transition_publication(old_status, new_status):
        raise InvalidPublicationTransition(
            f'Transisi status publikasi dari "{old_status}" ke "{new_status}" tidak diizinkan.'
        )

    publication.production_status = new_status
    if notes:
        publication.production_notes = notes
    if new_status == Publication.STATUS_PUBLISHED and not publication.published_at:
        publication.published_at = timezone.now()

    if publication.book_id:
        publication.book.refresh_from_db()

    publication.full_clean()
    publication.save()

    if new_status == Publication.STATUS_ARCHIVED:
        existing_listing = CatalogListing.objects.filter(publication=publication).first()
        if existing_listing and existing_listing.is_visible:
            existing_listing.is_visible = False
            existing_listing.save(update_fields=['is_visible', 'updated_at'])

    record_activity(
        actor,
        f'PUBLICATION_STATUS_{new_status}',
        target_type='Publication',
        target_label=publication.book.title,
        description=f'Status publikasi "{publication.book.title}" diubah dari {old_status} menjadi {new_status}.',
    )
    return publication


def _sync_catalog_channels(listing, channel_urls):
    """Sync extensible SalesChannel URLs for a CatalogListing without locking schema to fixed channels."""
    if not channel_urls:
        return
    channels_by_code = {ch.code: ch for ch in SalesChannel.objects.all()}
    for item in channel_urls.items() if isinstance(channel_urls, dict) else channel_urls:
        key, raw_url = item
        url = (raw_url or '').strip()
        channel = key if isinstance(key, SalesChannel) else channels_by_code.get(key)
        if channel is None:
            continue
        if url:
            link, _ = CatalogListingChannel.objects.get_or_create(
                catalog_listing=listing,
                channel=channel,
                defaults={'url': url, 'display_order': channel.display_order, 'is_active': True},
            )
            if link.url != url or not link.is_active:
                link.url = url
                link.is_active = True
                link.full_clean()
                link.save()
        else:
            CatalogListingChannel.objects.filter(catalog_listing=listing, channel=channel).delete()


@transaction.atomic
def add_publication_to_catalog(
    publication,
    actor,
    *,
    is_visible=False,
    price=None,
    ebook_price=None,
    featured=False,
    display_order=0,
    catalog_description='',
    channel_urls=None,
):
    """Explicitly add a PUBLISHED Publication to CatalogListing (defaults to hidden until Publisher activates visibility)."""
    _assert_publisher_or_admin(
        actor,
        'Hanya Penerbit atau Admin yang dapat menambahkan publikasi ke katalog.',
    )
    if publication.production_status != Publication.STATUS_PUBLISHED:
        raise ValidationError(
            'Hanya Publication berstatus PUBLISHED yang boleh ditambahkan ke CatalogListing.'
        )

    ensure_default_sales_channels()
    listing = CatalogListing.objects.filter(publication=publication).first()
    created = listing is None
    if listing is None:
        listing = CatalogListing(
            publication=publication,
            is_visible=bool(is_visible),
            price=price,
            ebook_price=ebook_price,
            featured=bool(featured),
            display_order=display_order or 0,
            catalog_description=catalog_description or '',
        )
    else:
        if price is not None:
            listing.price = price
        if ebook_price is not None:
            listing.ebook_price = ebook_price
        if catalog_description:
            listing.catalog_description = catalog_description
        if featured:
            listing.featured = True
        if display_order:
            listing.display_order = display_order
        if is_visible:
            listing.is_visible = True

    listing.full_clean()
    listing.save()
    _sync_catalog_channels(listing, channel_urls)

    record_activity(
        actor,
        'ADD_TO_CATALOG' if created else 'UPDATE_CATALOG_LISTING',
        target_type='CatalogListing',
        target_label=publication.book.title,
        description=(
            f'Publikasi "{publication.book.title}" ditambahkan ke katalog '
            f'({"Displayed" if listing.is_visible else "Hidden"}).'
        ),
    )
    return listing


@transaction.atomic
def toggle_catalog_listing_visibility(listing, actor, is_visible=None):
    """Toggle or set explicit CatalogListing.is_visible status for a PUBLISHED Publication."""
    _assert_publisher_or_admin(
        actor,
        'Hanya Penerbit atau Admin yang dapat mengubah visibilitas katalog publik.',
    )
    target_visible = (not listing.is_visible) if is_visible is None else bool(is_visible)
    if target_visible and listing.publication.production_status != Publication.STATUS_PUBLISHED:
        raise ValidationError(
            'Hanya Publication berstatus PUBLISHED yang dapat ditampilkan di katalog publik.'
        )
    listing.is_visible = target_visible
    listing.full_clean()
    listing.save(update_fields=['is_visible', 'updated_at'])
    record_activity(
        actor,
        'TOGGLE_CATALOG_VISIBILITY',
        target_type='CatalogListing',
        target_label=listing.publication.book.title,
        description=(
            f'Visibilitas katalog "{listing.publication.book.title}" diubah menjadi '
            f'{"Displayed" if listing.is_visible else "Hidden"}.'
        ),
    )
    return listing


def build_workflow_status_badges(*, submission=None, book=None, publication=None, catalog_listing=None):
    """Return 4 strictly separated domain status descriptors (Editorial, Production, Publication, Catalog)."""
    if submission is not None and book is None:
        book = Book.objects.filter(source_submission=submission).first()
    if book is not None and publication is None:
        publication = book.primary_publication
    if publication is not None and catalog_listing is None and publication.pk:
        catalog_listing = CatalogListing.objects.filter(publication=publication).first()

    if submission is not None:
        editorial_code = submission.current_status
        editorial_label = submission.get_current_status_display()
        if editorial_code == ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED:
            editorial_tone = 'green'
        elif editorial_code in (ManuscriptSubmission.STATUS_REJECTED, ManuscriptSubmission.STATUS_WITHDRAWN):
            editorial_tone = 'red'
        elif editorial_code == ManuscriptSubmission.STATUS_REVISION_REQUIRED:
            editorial_tone = 'amber'
        else:
            editorial_tone = 'brand'
    else:
        editorial_code = 'DIRECT_BOOK'
        editorial_label = 'Direct Book Entry'
        editorial_tone = 'gray'

    if publication is None:
        prod_code = 'NOT_STARTED'
        prod_label = 'Not Started'
        prod_tone = 'gray'
        pub_code = 'NOT_CREATED'
        pub_label = 'Not Created'
        pub_tone = 'gray'
    else:
        p_stat = publication.production_status
        if p_stat == Publication.STATUS_NOT_STARTED:
            prod_code, prod_label, prod_tone = 'NOT_STARTED', 'Not Started', 'gray'
            pub_code, pub_label, pub_tone = 'NOT_PUBLISHED', 'Not Published', 'gray'
        elif p_stat == Publication.STATUS_IN_PRODUCTION:
            prod_code, prod_label, prod_tone = 'IN_PRODUCTION', 'In Production', 'amber'
            pub_code, pub_label, pub_tone = 'NOT_PUBLISHED', 'Not Published', 'gray'
        elif p_stat == Publication.STATUS_READY_TO_PUBLISH:
            prod_code, prod_label, prod_tone = 'READY_TO_PUBLISH', 'Ready to Publish', 'brand'
            pub_code, pub_label, pub_tone = 'READY_TO_PUBLISH', 'Ready to Publish', 'brand'
        elif p_stat == Publication.STATUS_PUBLISHED:
            prod_code, prod_label, prod_tone = 'COMPLETED', 'Completed', 'green'
            pub_code, pub_label, pub_tone = 'PUBLISHED', 'Published', 'green'
        else:
            prod_code, prod_label, prod_tone = 'ARCHIVED', 'Archived', 'gray'
            pub_code, pub_label, pub_tone = 'ARCHIVED', 'Archived', 'gray'

    if catalog_listing is None:
        cat_code, cat_label, cat_tone = 'NOT_LISTED', 'Not Listed', 'gray'
    elif catalog_listing.is_visible and publication and publication.production_status == Publication.STATUS_PUBLISHED:
        cat_code, cat_label, cat_tone = 'DISPLAYED', 'Displayed', 'green'
    else:
        cat_code, cat_label, cat_tone = 'HIDDEN', 'Hidden', 'amber'

    return {
        'editorial_status': {'code': editorial_code, 'label': editorial_label, 'tone': editorial_tone},
        'production_status': {'code': prod_code, 'label': prod_label, 'tone': prod_tone},
        'publication_status': {'code': pub_code, 'label': pub_label, 'tone': prod_tone if pub_code == 'READY_TO_PUBLISH' else ('green' if pub_code == 'PUBLISHED' else 'gray')},
        'catalog_status': {'code': cat_code, 'label': cat_label, 'tone': cat_tone},
    }
