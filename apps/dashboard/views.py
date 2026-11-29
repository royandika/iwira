from pathlib import Path

from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, ProtectedError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import get_valid_filename
from django.views.decorators.http import require_POST

from apps.accounts.forms import ProfileUpdateForm, UserProfileForm
from apps.accounts.models import UserProfile
from apps.accounts.permissions import get_dashboard_url_for_user, role_required
from apps.catalog.models import Book, BookCategory, CatalogListing, Publication, SalesChannel
from apps.catalog.services import (
    add_publication_to_catalog,
    build_workflow_status_badges,
    can_transition_publication,
    create_book_from_submission,
    toggle_catalog_listing_visibility,
    transition_publication_status,
)
from apps.communication.models import (
    ContactMessage,
    Conversation,
    EditorialMessage,
    Message,
    MessageAttachment,
    Notification,
)
from apps.communication.services import (
    accessible_submissions_for_user,
    create_notification,
    send_conversation_message,
    submission_url_for_recipient,
    user_can_download_attachment,
)
from apps.content.models import Article
from apps.core.models import ActivityLog
from apps.core.services import record_activity
from apps.public.data import AUTHORS, BOOKS as FALLBACK_BOOKS
from apps.publisher.models import PublisherProfile
from apps.submission.models import EditorialReview, ManuscriptSubmission, ManuscriptVersion
from apps.submission.workflow import (
    InvalidStatusTransition,
    assign_editor_to_submission,
    create_author_submission,
    make_final_editorial_decision,
    publisher_screening_action,
    respond_to_assignment,
    start_editor_review,
    submit_author_revision,
    submit_editor_review,
    update_author_draft,
    user_can_access_submission_files,
    withdraw_author_submission,
)

from .forms import (
    AdminUserCreateForm,
    AdminUserUpdateForm,
    ArticleForm,
    AssignEditorForm,
    BookCategoryForm,
    BookForm,
    CatalogListingForm,
    ConversationMessageForm,
    EditorAssignmentResponseForm,
    EditorialMessageForm,
    EditorialReviewForm,
    FinalEditorialDecisionForm,
    ManuscriptRevisionForm,
    ManuscriptSubmissionForm,
    PublicationForm,
    PublisherProfileForm,
    PublisherScreeningForm,
    SalesChannelForm,
    StaticPageContentForm,
    WebsiteSeoSettingsForm,
)
from .page_editor import (
    extract_editable_collections,
    extract_editable_fields,
    extract_website_seo_fields,
    get_editable_page_config,
    list_editable_pages,
    update_editable_fields,
    update_website_seo_fields,
)

User = get_user_model()


def _base_context(*, active_page, page_title, breadcrumbs=None):
    return {
        'active_page': active_page,
        'page_title': page_title,
        'breadcrumbs': breadcrumbs or [{'label': page_title, 'url_name': None}],
    }


def _paginate_queryset(request, items, per_page=10):
    paginator = Paginator(items, per_page)
    return paginator.get_page(request.GET.get('page'))


def _is_admin_user(user):
    return user.is_superuser or user.role == User.Role.ADMIN


def _require_admin_access():
    """Return consistent decorator order for all admin management views."""
    def _wrap(fn):
        return role_required(User.Role.ADMIN)(
            permission_required('accounts.manage_users', raise_exception=True)(fn)
        )
    return _wrap


def _require_publisher_access():
    """Return consistent decorator order for all publisher CMS views."""
    def _wrap(fn):
        return role_required(User.Role.PUBLISHER, User.Role.ADMIN)(
            permission_required('accounts.manage_publisher_data', raise_exception=True)(fn)
        )
    return _wrap


# ---------------------------------------------------------------------------
# Role Landing Dashboards
# ---------------------------------------------------------------------------

@login_required
def index(request):
    return redirect(get_dashboard_url_for_user(request.user))


@role_required(User.Role.ADMIN)
@permission_required('accounts.manage_users', raise_exception=True)
def admin_home(request):
    role_counts = dict(
        User.objects.values_list('role').annotate(total=Count('id'))
    )
    context = {
        **_base_context(active_page='admin_home', page_title='Admin Dashboard'),
        'dashboard_role_badge': 'Administrator',
        'dashboard_role_subtitle': 'Full control over user management, roles & permissions, system settings, and activity logs.',
        'total_users': User.objects.count(),
        'active_users_count': User.objects.filter(is_active=True).count(),
        'total_submissions': ManuscriptSubmission.objects.count(),
        'total_contacts': ContactMessage.objects.count(),
        'role_counts': {
            'admin': role_counts.get(User.Role.ADMIN, 0),
            'publisher': role_counts.get(User.Role.PUBLISHER, 0),
            'editor': role_counts.get(User.Role.EDITOR, 0),
            'author': role_counts.get(User.Role.AUTHOR, 0),
        },
    }
    return render(request, 'dashboard/pages/admin_home.html', context)


@_require_publisher_access()
def publisher_home(request):
    submissions_qs = ManuscriptSubmission.objects.all()
    books_qs = Book.objects.select_related('category').prefetch_related('publications__catalog_listing')
    editors_count = User.objects.filter(role=User.Role.EDITOR, is_active=True).count()
    authors_count = User.objects.filter(role=User.Role.AUTHOR, is_active=True).count()
    total_books = (
        Publication.objects.filter(production_status=Publication.STATUS_PUBLISHED).count()
        if books_qs.exists()
        else len(FALLBACK_BOOKS)
    )
    total_articles = Article.objects.count()
    context = {
        **_base_context(active_page='publisher_home', page_title='Publisher Dashboard'),
        'dashboard_role_badge': 'Publisher',
        'dashboard_role_subtitle': 'Kelola workflow penuh penerbitan: Submission, Editorial Review, Production, Publication, hingga Public Catalog.',
        'db_books': books_qs[:5],
        'fallback_books': FALLBACK_BOOKS[:4] if not books_qs.exists() else [],
        'total_books': total_books,
        'total_articles': total_articles,
        'total_announcements': total_articles,
        'total_submissions': submissions_qs.count(),
        'pending_submissions_count': submissions_qs.filter(assigned_editor__isnull=True).count(),
        'editorial_review_count': submissions_qs.filter(
            current_status__in=[
                ManuscriptSubmission.STATUS_ASSIGNED,
                ManuscriptSubmission.STATUS_IN_REVIEW,
                ManuscriptSubmission.STATUS_REVISION_REQUIRED,
                ManuscriptSubmission.STATUS_RESUBMITTED,
            ]
        ).count(),
        'accepted_unproduced_count': submissions_qs.filter(
            current_status=ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
            created_book__isnull=True,
        ).count(),
        'in_production_count': Publication.objects.filter(
            production_status__in=[
                Publication.STATUS_NOT_STARTED,
                Publication.STATUS_IN_PRODUCTION,
                Publication.STATUS_READY_TO_PUBLISH,
            ]
        ).count(),
        'ready_to_publish_count': Publication.objects.filter(
            production_status=Publication.STATUS_READY_TO_PUBLISH,
        ).count(),
        'catalog_displayed_count': CatalogListing.objects.filter(
            is_visible=True,
            publication__production_status=Publication.STATUS_PUBLISHED,
        ).count(),
        'catalog_unlisted_count': Publication.objects.filter(
            production_status=Publication.STATUS_PUBLISHED,
            catalog_listing__isnull=True,
        ).count(),
        'editors_count': editors_count,
        'authors_count': max(authors_count, len(AUTHORS)),
        'contacts_count': ContactMessage.objects.count(),
    }
    return render(request, 'dashboard/pages/publisher_home.html', context)


@role_required(User.Role.EDITOR, User.Role.ADMIN)
@permission_required('accounts.review_submissions', raise_exception=True)
def editor_home(request):
    if _is_admin_user(request.user):
        assigned_qs = ManuscriptSubmission.objects.all()
        reviews_qs = EditorialReview.objects.select_related('submission', 'reviewer')
    else:
        assigned_qs = ManuscriptSubmission.objects.filter(assigned_editor=request.user)
        reviews_qs = EditorialReview.objects.filter(
            reviewer=request.user
        ).select_related('submission', 'reviewer')

    unread_messages_count = EditorialMessage.objects.filter(
        recipient=request.user,
        is_read=False,
    ).count()

    context = {
        **_base_context(active_page='editor_home', page_title='Editor Dashboard'),
        'dashboard_role_badge': 'Editor',
        'dashboard_role_subtitle': 'Monitor assigned manuscripts, write editorial review notes, and coordinate with authors.',
        'assigned_count': assigned_qs.count(),
        'active_review_count': assigned_qs.filter(
            current_status__in=[
                ManuscriptSubmission.STATUS_ASSIGNED,
                ManuscriptSubmission.STATUS_IN_REVIEW,
                ManuscriptSubmission.STATUS_RESUBMITTED,
            ]
        ).count(),
        'reviews_count': reviews_qs.count(),
        'unread_messages_count': unread_messages_count,
        'recent_reviews': reviews_qs[:5],
    }
    return render(request, 'dashboard/pages/editor_home.html', context)


@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
def author_home(request):
    my_qs = ManuscriptSubmission.objects.filter(author=request.user)
    unread_messages_count = EditorialMessage.objects.filter(
        recipient=request.user,
        is_read=False,
    ).count()
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    context = {
        **_base_context(active_page='author_home', page_title='Author Dashboard'),
        'dashboard_role_badge': 'Author',
        'dashboard_role_subtitle': 'Submit new manuscript drafts, track editorial review and ISBN publishing progress, and manage your author profile.',
        'my_submissions_count': my_qs.count(),
        'in_review_count': my_qs.filter(
            current_status__in=[
                ManuscriptSubmission.STATUS_SUBMITTED,
                ManuscriptSubmission.STATUS_ASSIGNED,
                ManuscriptSubmission.STATUS_IN_REVIEW,
                ManuscriptSubmission.STATUS_REVISION_REQUIRED,
                ManuscriptSubmission.STATUS_RESUBMITTED,
            ]
        ).count(),
        'accepted_count': my_qs.filter(
            current_status__in=[
                ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
            ]
        ).count(),
        'catalog_visible_count': CatalogListing.objects.filter(
            publication__book__source_submission__author=request.user,
            publication__production_status=Publication.STATUS_PUBLISHED,
            is_visible=True,
        ).count(),
        'unread_messages_count': unread_messages_count,
        'profile_completed': bool(user_profile.affiliation and user_profile.expertise),
    }
    return render(request, 'dashboard/pages/author_home.html', context)


# ---------------------------------------------------------------------------
# Admin Views
# ---------------------------------------------------------------------------

def _handle_user_create(request):
    """Validate and persist a new user submitted by an Admin."""
    form = AdminUserCreateForm(request.POST)
    if form.is_valid():
        created_user = form.save()
        record_activity(
            request.user,
            'CREATE_USER',
            target_type='User',
            target_label=created_user.email,
            description=f'Menambahkan pengguna "{created_user.email}" dengan peran {created_user.get_role_display()}.',
        )
        messages.success(request, f'Pengguna "{created_user.email}" berhasil ditambahkan.')
        return form, True
    messages.error(request, 'Gagal menambahkan pengguna. Mohon periksa kembali isian formulir.')
    return form, False


@_require_admin_access()
def users(request):
    if request.method == 'POST':
        form, created = _handle_user_create(request)
        if created:
            return redirect('dashboard:users')
    else:
        form = AdminUserCreateForm()

    role_filter = request.GET.get('role', '').strip()
    return render(request, 'dashboard/pages/users.html', {
        **_base_context(
            active_page='users',
            page_title='User Management',
            breadcrumbs=[
                {'label': 'Admin', 'url_name': 'dashboard:admin_home'},
                {'label': 'Users', 'url_name': None},
            ],
        ),
        'form': form,
        'role_filter': role_filter if role_filter in User.Role.values else '',
        'role_choices': User.Role.choices,
        'open_modal': request.method == 'POST' and bool(form.errors),
    })


@_require_admin_access()
def user_create(request):
    if request.method == 'POST':
        form, created = _handle_user_create(request)
        if created:
            return redirect('dashboard:users')
    else:
        form = AdminUserCreateForm()

    return render(request, 'dashboard/pages/user_form.html', {
        **_base_context(
            active_page='users',
            page_title='Add User',
            breadcrumbs=[
                {'label': 'Admin', 'url_name': 'dashboard:admin_home'},
                {'label': 'Users', 'url_name': 'dashboard:users'},
                {'label': 'Add User', 'url_name': None},
            ],
        ),
        'form': form,
        'is_edit': False,
    })


@_require_admin_access()
def user_edit(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if target_user.is_superuser and not request.user.is_superuser:
        raise PermissionDenied('Hanya Superuser yang dapat mengubah akun Superuser.')

    if request.method == 'POST':
        form = AdminUserUpdateForm(request.POST, instance=target_user, actor=request.user)
        if form.is_valid():
            updated_user = form.save()
            if updated_user.pk == request.user.pk and form.cleaned_data.get('new_password1'):
                update_session_auth_hash(request, updated_user)
            record_activity(
                request.user,
                'UPDATE_USER',
                target_type='User',
                target_label=updated_user.email,
                description=f'Memperbarui pengguna "{updated_user.email}" ({updated_user.get_role_display()}).',
            )
            messages.success(request, f'Pengguna "{updated_user.email}" berhasil diperbarui.')
            return redirect('dashboard:users')
        messages.error(request, 'Gagal memperbarui pengguna. Periksa kembali isian formulir.')
    else:
        form = AdminUserUpdateForm(instance=target_user, actor=request.user)

    return render(request, 'dashboard/pages/user_form.html', {
        **_base_context(
            active_page='users',
            page_title=f'Edit User: {target_user.email}',
            breadcrumbs=[
                {'label': 'Admin', 'url_name': 'dashboard:admin_home'},
                {'label': 'Users', 'url_name': 'dashboard:users'},
                {'label': target_user.email, 'url_name': None},
            ],
        ),
        'form': form,
        'target_user': target_user,
        'is_edit': True,
    })


@_require_admin_access()
@require_POST
def user_delete(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if target_user.pk == request.user.pk:
        messages.error(request, 'Anda tidak dapat menghapus akun Anda sendiri.')
        return redirect('dashboard:users')
    if target_user.is_superuser and not request.user.is_superuser:
        messages.error(request, 'Hanya Superuser yang dapat menghapus akun Superuser.')
        return redirect('dashboard:users')
    if target_user.is_superuser and User.objects.filter(is_superuser=True).count() <= 1:
        messages.error(request, 'Superuser terakhir tidak dapat dihapus.')
        return redirect('dashboard:users')

    email = target_user.email
    try:
        target_user.delete()
        record_activity(
            request.user,
            'DELETE_USER',
            target_type='User',
            target_label=email,
            description=f'Menghapus akun pengguna "{email}".',
        )
        messages.success(request, f'Pengguna "{email}" berhasil dihapus.')
    except ProtectedError:
        messages.error(request, f'Pengguna "{email}" masih memiliki data terkait yang dilindungi dan tidak dapat dihapus.')
    return redirect('dashboard:users')


@role_required(User.Role.ADMIN)
@permission_required('accounts.manage_users', raise_exception=True)
def settings_view(request):
    if request.method == 'POST':
        site_title = request.POST.get('site_title', '').strip() or 'Penerbit Iwira'
        record_activity(
            request.user,
            'UPDATE_SETTINGS',
            target_type='SystemSettings',
            target_label=site_title,
            description='Memperbarui konfigurasi portal penerbitan.',
        )
        messages.success(request, 'Pengaturan sistem berhasil disimpan.')
        return redirect('dashboard:settings')
    return render(request, 'dashboard/pages/settings.html', {
        **_base_context(
            active_page='settings',
            page_title='System Settings',
            breadcrumbs=[
                {'label': 'Admin', 'url_name': 'dashboard:admin_home'},
                {'label': 'System Settings', 'url_name': None},
            ],
        ),
    })


@role_required(User.Role.ADMIN)
@permission_required('accounts.manage_users', raise_exception=True)
def activity_logs(request):
    return render(request, 'dashboard/pages/activity_logs.html', {
        **_base_context(
            active_page='activity_logs',
            page_title='Activity Logs',
            breadcrumbs=[
                {'label': 'Admin', 'url_name': 'dashboard:admin_home'},
                {'label': 'Activity Logs', 'url_name': None},
            ],
        ),
    })


# ---------------------------------------------------------------------------
# Publisher Content Management Views (CRUD)
# ---------------------------------------------------------------------------

@_require_publisher_access()
def publisher(request):
    profile_obj = PublisherProfile.objects.filter(is_active=True).first()
    if request.method == 'POST':
        form = PublisherProfileForm(request.POST, instance=profile_obj)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.is_active = True
            saved.save()
            record_activity(
                request.user,
                'UPDATE_PUBLISHER_PROFILE',
                target_type='PublisherProfile',
                target_label=saved.imprint_name,
                description='Memperbarui profil kelembagaan penerbit.',
            )
            messages.success(request, 'Data profil penerbit berhasil disimpan.')
            return redirect('dashboard:publisher')
        messages.error(request, 'Gagal menyimpan profil penerbit. Periksa kembali isian formulir.')
    else:
        form = PublisherProfileForm(instance=profile_obj)

    return render(request, 'dashboard/pages/publisher.html', {
        **_base_context(
            active_page='publisher',
            page_title='Publisher Profile',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Publisher Profile', 'url_name': None},
            ],
        ),
        'form': form,
        'profile_obj': profile_obj,
    })


@_require_publisher_access()
def categories(request):
    if request.method == 'POST':
        form = BookCategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            record_activity(
                request.user,
                'CREATE_BOOK_CATEGORY',
                target_type='BookCategory',
                target_label=category.name,
                description=f'Menambahkan kategori buku "{category.name}".',
            )
            messages.success(request, f'Kategori "{category.name}" berhasil ditambahkan.')
            return redirect('dashboard:categories')
        messages.error(request, 'Gagal menambahkan kategori. Mohon periksa isian Anda.')
    else:
        form = BookCategoryForm()

    return render(request, 'dashboard/pages/categories.html', {
        **_base_context(
            active_page='categories',
            page_title='Categories',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Categories', 'url_name': None},
            ],
        ),
        'form': form,
    })


@_require_publisher_access()
def category_edit(request, pk):
    category = get_object_or_404(BookCategory, pk=pk)
    if request.method == 'POST':
        form = BookCategoryForm(request.POST, instance=category)
        if form.is_valid():
            category = form.save()
            record_activity(
                request.user,
                'UPDATE_BOOK_CATEGORY',
                target_type='BookCategory',
                target_label=category.name,
                description=f'Memperbarui kategori "{category.name}".',
            )
            messages.success(request, f'Kategori "{category.name}" berhasil diperbarui.')
            return redirect('dashboard:categories')
        messages.error(request, 'Gagal memperbarui kategori.')
    else:
        form = BookCategoryForm(instance=category)

    return render(request, 'dashboard/pages/category_form.html', {
        **_base_context(
            active_page='categories',
            page_title=f'Edit Category: {category.name}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Categories', 'url_name': 'dashboard:categories'},
                {'label': category.name, 'url_name': None},
            ],
        ),
        'form': form,
        'category': category,
    })


@_require_publisher_access()
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(BookCategory, pk=pk)
    name = category.name
    try:
        category.delete()
        record_activity(
            request.user,
            'DELETE_BOOK_CATEGORY',
            target_type='BookCategory',
            target_label=name,
            description=f'Menghapus kategori "{name}".',
        )
        messages.success(request, f'Kategori "{name}" berhasil dihapus.')
    except ProtectedError:
        messages.error(request, f'Kategori "{name}" masih digunakan oleh buku dan tidak dapat dihapus.')
    return redirect('dashboard:categories')


def _save_book_and_publication(book_form, publication_form):
    """Persist Book + BookAuthor and validate/save Publication without auto-listing in public catalog."""
    with transaction.atomic():
        book = book_form.save()
        publication = publication_form.save(commit=False)
        publication.book = book
        publication.full_clean()
        publication.save()

        if publication.production_status == Publication.STATUS_ARCHIVED:
            listing = CatalogListing.objects.filter(publication=publication).first()
            if listing and listing.is_visible:
                listing.is_visible = False
                listing.save(update_fields=['is_visible', 'updated_at'])
    return book, publication


def _attach_publication_validation_errors(publication_form, exc):
    """Attach model-level Publication ValidationError messages onto PublicationForm."""
    if hasattr(exc, 'message_dict'):
        for field_name, msgs in exc.message_dict.items():
            target_field = field_name if field_name in publication_form.fields else None
            for msg in msgs:
                publication_form.add_error(target_field, msg)
    else:
        for msg in exc.messages:
            publication_form.add_error(None, msg)


@_require_publisher_access()
def books(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        publication_form = PublicationForm(request.POST, request.FILES)
        if form.is_valid() and publication_form.is_valid():
            try:
                book, publication = _save_book_and_publication(form, publication_form)
                record_activity(
                    request.user,
                    'CREATE_BOOK',
                    target_type='Book',
                    target_label=book.title,
                    description=f'Menambahkan buku "{book.title}" ({publication.get_production_status_display()}).',
                )
                messages.success(request, f'Buku "{book.title}" berhasil disimpan.')
                return redirect('dashboard:books')
            except ValidationError as exc:
                _attach_publication_validation_errors(publication_form, exc)
        messages.error(request, 'Gagal menyimpan data buku. Mohon periksa isian Anda.')
    else:
        form = BookForm()
        publication_form = PublicationForm()

    status_filter = request.GET.get('status', '').strip()
    valid_pub_statuses = {code for code, _ in Publication.STATUS_CHOICES}
    if status_filter not in valid_pub_statuses:
        status_filter = ''

    return render(request, 'dashboard/pages/books.html', {
        **_base_context(
            active_page='books',
            page_title='Books',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Books', 'url_name': None},
            ],
        ),
        'form': form,
        'publication_form': publication_form,
        'status_filter': status_filter,
        'open_modal': request.method == 'POST' and (
            bool(form.errors) or bool(publication_form.errors)
        ),
    })


@_require_publisher_access()
def book_create(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        publication_form = PublicationForm(request.POST, request.FILES)
        if form.is_valid() and publication_form.is_valid():
            try:
                book, publication = _save_book_and_publication(form, publication_form)
                record_activity(
                    request.user,
                    'CREATE_BOOK',
                    target_type='Book',
                    target_label=book.title,
                    description=f'Menambahkan buku "{book.title}" ({publication.get_production_status_display()}).',
                )
                messages.success(request, f'Buku "{book.title}" berhasil ditambahkan.')
                return redirect('dashboard:books')
            except ValidationError as exc:
                _attach_publication_validation_errors(publication_form, exc)
        messages.error(request, 'Gagal menyimpan buku. Mohon periksa isian Anda.')
    else:
        form = BookForm()
        publication_form = PublicationForm()

    return render(request, 'dashboard/pages/book_form.html', {
        **_base_context(
            active_page='books',
            page_title='Add Book',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Books', 'url_name': 'dashboard:books'},
                {'label': 'Add Book', 'url_name': None},
            ],
        ),
        'form': form,
        'publication_form': publication_form,
        'is_edit': False,
    })


@_require_publisher_access()
def book_edit(request, pk):
    book = get_object_or_404(Book.objects.select_related('source_submission'), pk=pk)
    publication = book.primary_publication
    catalog_listing = CatalogListing.objects.filter(publication=publication).first() if publication else None
    old_pub_status = publication.production_status if publication else None

    if request.method == 'POST' and request.POST.get('action_type') == 'publication_transition':
        if publication is None:
            messages.error(request, 'Data Publication belum tersedia untuk buku ini.')
            return redirect('dashboard:book_edit', pk=book.pk)
        target_status = (request.POST.get('target_status') or '').strip()
        try:
            updated_pub = transition_publication_status(
                publication,
                target_status,
                request.user,
                notes=request.POST.get('transition_notes', ''),
            )
            messages.success(
                request,
                f'Status Publikasi "{book.title}" berhasil diubah menjadi {updated_pub.get_production_status_display()}.',
            )
        except ValidationError as exc:
            messages.error(request, ' '.join(exc.messages))
        return redirect('dashboard:book_edit', pk=book.pk)

    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        publication_form = PublicationForm(request.POST, request.FILES, instance=publication)
        if form.is_valid() and publication_form.is_valid():
            new_pub_status = publication_form.cleaned_data.get('production_status')
            if (
                old_pub_status is not None
                and new_pub_status
                and not can_transition_publication(old_pub_status, new_pub_status)
            ):
                publication_form.add_error(
                    'production_status',
                    f'Transisi status dari "{old_pub_status}" ke "{new_pub_status}" tidak diizinkan secara langsung.',
                )
            else:
                try:
                    book, publication = _save_book_and_publication(form, publication_form)
                    record_activity(
                        request.user,
                        'UPDATE_BOOK',
                        target_type='Book',
                        target_label=book.title,
                        description=f'Memperbarui buku "{book.title}" ({publication.get_production_status_display()}).',
                    )
                    messages.success(request, f'Buku "{book.title}" berhasil diperbarui.')
                    return redirect('dashboard:books')
                except ValidationError as exc:
                    _attach_publication_validation_errors(publication_form, exc)
        messages.error(request, 'Gagal memperbarui buku. Periksa kembali isian formulir.')
    else:
        form = BookForm(instance=book)
        publication_form = PublicationForm(instance=publication)

    pub_status = publication.production_status if publication else None
    return render(request, 'dashboard/pages/book_form.html', {
        **_base_context(
            active_page='books',
            page_title=f'Edit Book: {book.title}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Books', 'url_name': 'dashboard:books'},
                {'label': book.title, 'url_name': None},
            ],
        ),
        'form': form,
        'publication_form': publication_form,
        'book': book,
        'publication': publication,
        'catalog_listing': catalog_listing,
        'workflow_badges': build_workflow_status_badges(
            submission=book.source_submission,
            book=book,
            publication=publication,
            catalog_listing=catalog_listing,
        ),
        'can_start_production': pub_status == Publication.STATUS_NOT_STARTED,
        'can_mark_ready': pub_status == Publication.STATUS_IN_PRODUCTION,
        'can_publish_book': pub_status == Publication.STATUS_READY_TO_PUBLISH,
        'can_add_to_catalog': pub_status == Publication.STATUS_PUBLISHED and catalog_listing is None,
        'can_archive_book': pub_status == Publication.STATUS_PUBLISHED,
        'can_republish_book': pub_status == Publication.STATUS_ARCHIVED,
        'is_edit': True,
    })


@_require_publisher_access()
@require_POST
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    title = book.title
    book.delete()
    record_activity(
        request.user,
        'DELETE_BOOK',
        target_type='Book',
        target_label=title,
        description=f'Menghapus buku "{title}" dari katalog.',
    )
    messages.success(request, f'Buku "{title}" berhasil dihapus.')
    return redirect('dashboard:books')


@_require_publisher_access()
def catalog_list(request):
    """Kelola kurasi CatalogListing terpisah dari status terbit Publication."""
    tab = (request.GET.get('tab') or 'all').strip().lower()
    if tab not in ('all', 'displayed', 'hidden', 'featured', 'unlisted'):
        tab = 'all'

    listings_qs = (
        CatalogListing.objects.select_related('publication', 'publication__book', 'publication__book__category')
        .prefetch_related('channel_links__channel', 'publication__book__book_authors__author')
        .order_by('display_order', '-featured', '-created_at')
    )
    if tab == 'displayed':
        listings_qs = listings_qs.filter(is_visible=True, publication__production_status=Publication.STATUS_PUBLISHED)
    elif tab == 'hidden':
        listings_qs = listings_qs.filter(is_visible=False)
    elif tab == 'featured':
        listings_qs = listings_qs.filter(featured=True)
    elif tab == 'unlisted':
        listings_qs = listings_qs.none()

    unlisted_published = (
        Publication.objects.select_related('book', 'book__category')
        .prefetch_related('book__book_authors__author')
        .filter(production_status=Publication.STATUS_PUBLISHED, catalog_listing__isnull=True)
        .order_by('-published_at', '-created_at')
    )

    return render(request, 'dashboard/pages/catalog_list.html', {
        **_base_context(
            active_page='catalog',
            page_title='Catalog Management',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Catalog', 'url_name': None},
            ],
        ),
        'tab': tab,
        'listings': listings_qs,
        'unlisted_published': unlisted_published,
        'total_listings': CatalogListing.objects.count(),
        'displayed_count': CatalogListing.objects.filter(
            is_visible=True,
            publication__production_status=Publication.STATUS_PUBLISHED,
        ).count(),
        'hidden_count': CatalogListing.objects.filter(is_visible=False).count(),
        'unlisted_count': unlisted_published.count(),
    })


@_require_publisher_access()
@require_POST
def catalog_add_from_publication(request, pub_pk):
    """Action eksplisit Publisher: Tambahkan Publication berstatus PUBLISHED ke CatalogListing."""
    publication = get_object_or_404(Publication.objects.select_related('book'), pk=pub_pk)
    try:
        listing = add_publication_to_catalog(publication, request.user, is_visible=False)
        messages.success(
            request,
            f'"{publication.book.title}" ditambahkan ke katalog (masih Hidden). Atur harga, channel, dan aktifkan visibility.',
        )
        return redirect('dashboard:catalog_manage', pk=listing.pk)
    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))
        return redirect('dashboard:catalog')


@_require_publisher_access()
def catalog_manage(request, pk):
    """Atur harga, deskripsi katalog, featured, display_order, visibility, dan link SalesChannel."""
    listing = get_object_or_404(
        CatalogListing.objects.select_related('publication', 'publication__book', 'publication__book__category'),
        pk=pk,
    )
    if request.method == 'POST':
        form = CatalogListingForm(request.POST, instance=listing)
        if form.is_valid():
            try:
                saved = form.save()
                record_activity(
                    request.user,
                    'UPDATE_CATALOG_LISTING',
                    target_type='CatalogListing',
                    target_label=saved.publication.book.title,
                    description=(
                        f'Mengubah CatalogListing "{saved.publication.book.title}" '
                        f'(visible={saved.is_visible}, featured={saved.featured}, order={saved.display_order}).'
                    ),
                )
                messages.success(request, f'Catalog Listing "{saved.publication.book.title}" berhasil diperbarui.')
                return redirect('dashboard:catalog')
            except ValidationError as exc:
                for msg in exc.messages:
                    form.add_error(None, msg)
        messages.error(request, 'Gagal memperbarui Catalog Listing. Periksa kembali isian Anda.')
    else:
        form = CatalogListingForm(instance=listing)

    return render(request, 'dashboard/pages/catalog_manage.html', {
        **_base_context(
            active_page='catalog',
            page_title=f'Manage Catalog: {listing.publication.book.title}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Catalog', 'url_name': 'dashboard:catalog'},
                {'label': listing.publication.book.title, 'url_name': None},
            ],
        ),
        'form': form,
        'listing': listing,
        'publication': listing.publication,
        'book': listing.publication.book,
        'workflow_badges': build_workflow_status_badges(
            submission=listing.publication.book.source_submission,
            book=listing.publication.book,
            publication=listing.publication,
            catalog_listing=listing,
        ),
    })


@_require_publisher_access()
@require_POST
def catalog_toggle_visibility(request, pk):
    listing = get_object_or_404(CatalogListing.objects.select_related('publication__book'), pk=pk)
    try:
        updated = toggle_catalog_listing_visibility(listing, request.user)
        state_label = 'Displayed' if updated.is_visible else 'Hidden'
        messages.success(
            request,
            f'"{updated.publication.book.title}" kini berstatus {state_label} pada katalog publik.',
        )
    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))
    return redirect('dashboard:catalog')


@_require_publisher_access()
def sales_channels_view(request):
    """Kelola daftar saluran penjualan extensible (Shopee, Tokopedia, Website, Google Play Books, dll.)."""
    if request.method == 'POST':
        form = SalesChannelForm(request.POST)
        if form.is_valid():
            ch = form.save()
            record_activity(
                request.user,
                'CREATE_SALES_CHANNEL',
                target_type='SalesChannel',
                target_label=ch.name,
                description=f'Menambahkan saluran penjualan "{ch.name}" ({ch.code}).',
            )
            messages.success(request, f'Saluran penjualan "{ch.name}" berhasil ditambahkan.')
            return redirect('dashboard:sales_channels')
        messages.error(request, 'Gagal menambahkan saluran penjualan.')
    else:
        form = SalesChannelForm()

    channels = SalesChannel.objects.all().order_by('display_order', 'name')
    return render(request, 'dashboard/pages/sales_channels.html', {
        **_base_context(
            active_page='catalog',
            page_title='Sales Channels',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Catalog', 'url_name': 'dashboard:catalog'},
                {'label': 'Sales Channels', 'url_name': None},
            ],
        ),
        'form': form,
        'channels': channels,
    })


@_require_publisher_access()
def isbn(request):
    return render(request, 'dashboard/pages/isbn.html', {
        **_base_context(
            active_page='isbn',
            page_title='ISBN & CIP Management',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'ISBN & CIP', 'url_name': None},
            ],
        ),
    })


@_require_publisher_access()
def articles(request):
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            if not article.author_name:
                article.author_name = request.user.display_name
            article.save()
            record_activity(
                request.user,
                'CREATE_ARTICLE',
                target_type='Article',
                target_label=article.title,
                description=f'Membuat artikel "{article.title}".',
            )
            messages.success(request, f'Artikel "{article.title}" berhasil dibuat.')
            return redirect('dashboard:articles')
        messages.error(request, 'Gagal membuat artikel. Mohon periksa isian Anda.')
    else:
        form = ArticleForm(initial={'author_name': request.user.display_name})

    return render(request, 'dashboard/pages/articles.html', {
        **_base_context(
            active_page='articles',
            page_title='Articles',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Articles', 'url_name': None},
            ],
        ),
        'form': form,
        'open_modal': request.method == 'POST' and bool(form.errors),
    })


@_require_publisher_access()
def article_create(request):
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            if not article.author_name:
                article.author_name = request.user.display_name
            article.save()
            record_activity(
                request.user,
                'CREATE_ARTICLE',
                target_type='Article',
                target_label=article.title,
                description=f'Membuat artikel "{article.title}".',
            )
            messages.success(request, f'Artikel "{article.title}" berhasil ditambahkan.')
            return redirect('dashboard:articles')
        messages.error(request, 'Gagal menambahkan artikel. Periksa kembali isian Anda.')
    else:
        form = ArticleForm(initial={'author_name': request.user.display_name})

    return render(request, 'dashboard/pages/announcement_form.html', {
        **_base_context(
            active_page='articles',
            page_title='Create Article',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Articles', 'url_name': 'dashboard:articles'},
                {'label': 'Create', 'url_name': None},
            ],
        ),
        'form': form,
        'is_edit': False,
    })


@_require_publisher_access()
def article_edit(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES, instance=article)
        if form.is_valid():
            article = form.save(commit=False)
            if not article.author_id:
                article.author = request.user
            article.save()
            record_activity(
                request.user,
                'UPDATE_ARTICLE',
                target_type='Article',
                target_label=article.title,
                description=f'Memperbarui artikel "{article.title}".',
            )
            messages.success(request, f'Artikel "{article.title}" berhasil diperbarui.')
            return redirect('dashboard:articles')
        messages.error(request, 'Gagal memperbarui artikel.')
    else:
        form = ArticleForm(instance=article)

    return render(request, 'dashboard/pages/announcement_form.html', {
        **_base_context(
            active_page='articles',
            page_title=f'Edit Article: {article.title}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Articles', 'url_name': 'dashboard:articles'},
                {'label': article.title, 'url_name': None},
            ],
        ),
        'form': form,
        'announcement': article,
        'article': article,
        'is_edit': True,
    })


@_require_publisher_access()
@require_POST
def article_toggle_publish(request, pk):
    article = get_object_or_404(Article, pk=pk)
    article.is_published = not article.is_published
    if article.is_published and not article.published_at:
        article.published_at = article.scheduled_for or timezone.now()
    article.save(update_fields=['is_published', 'published_at', 'updated_at'])
    action = 'PUBLISH_ARTICLE' if article.is_published else 'UNPUBLISH_ARTICLE'
    record_activity(
        request.user,
        action,
        target_type='Article',
        target_label=article.title,
        description=f'Mengubah status publikasi artikel "{article.title}".',
    )
    status_msg = 'dipublikasikan' if article.is_published else 'disembunyikan (draft)'
    messages.success(request, f'Artikel "{article.title}" berhasil {status_msg}.')
    return redirect('dashboard:articles')


@_require_publisher_access()
@require_POST
def article_delete(request, pk):
    article = get_object_or_404(Article, pk=pk)
    title = article.title
    article.delete()
    record_activity(
        request.user,
        'DELETE_ARTICLE',
        target_type='Article',
        target_label=title,
        description=f'Menghapus artikel "{title}".',
    )
    messages.success(request, f'Artikel "{title}" berhasil dihapus.')
    return redirect('dashboard:articles')


def _get_static_page_db_override_notice(page_slug):
    if page_slug == 'tentang-kami' and PublisherProfile.objects.filter(is_active=True).exists():
        return (
            'Catatan: Data "Profil Penerbit" di database sedang aktif dan menimpa bagian Judul, '
            'Intro Paragraph, Visi, Misi, dan Tabel Legalitas pada halaman publik.'
        )
    return None


def _parse_about_collections_post(post_data):
    """Parse and validate dynamic list sections for the About Us ('tentang-kami') editor."""
    raw_missions = [
        (item or '').replace('\r\n', '\n').strip()
        for item in post_data.getlist('missions[]')
    ]
    raw_legal_labels = post_data.getlist('legal_labels[]')
    raw_legal_values = post_data.getlist('legal_values[]')
    legal_items = [
        {
            'label': (lbl or '').strip(),
            'value': (val or '').strip(),
        }
        for lbl, val in zip(raw_legal_labels, raw_legal_values)
    ]

    raw_cv_titles = post_data.getlist('core_value_titles[]')
    raw_cv_descs = post_data.getlist('core_value_descs[]')
    core_values = [
        {
            'title': (title or '').strip(),
            'desc': (desc or '').replace('\r\n', '\n').strip(),
        }
        for title, desc in zip(raw_cv_titles, raw_cv_descs)
    ]

    errors = {}
    if not raw_missions or any(not item for item in raw_missions):
        errors['missions'] = 'Daftar Misi wajib diisi minimal 1 poin dan tidak boleh ada item yang kosong.'
    if any(not item['label'] or not item['value'] for item in legal_items):
        errors['legal_items'] = 'Setiap baris Legality harus memiliki Label dan Value yang terisi (hapus baris jika tidak diperlukan).'
    if any(not item['title'] or not item['desc'] for item in core_values):
        errors['core_values'] = 'Setiap item Core Value harus memiliki Title dan Description yang terisi (hapus item jika tidak diperlukan).'

    collections_data = {
        'missions': raw_missions,
        'legal_items': legal_items,
        'core_values': core_values,
    }
    return collections_data, errors


@_require_publisher_access()
def website_seo_settings_view(request):
    seo_fields = extract_website_seo_fields()

    if request.method == 'POST':
        form = WebsiteSeoSettingsForm(request.POST, editable_fields=seo_fields)
        if form.is_valid():
            updated_count = update_website_seo_fields(form.cleaned_data)
            record_activity(
                request.user,
                'UPDATE_WEBSITE_SEO',
                target_type='PrivatePageJSON',
                target_label='Metadata & SEO',
                description=f'Memperbarui {updated_count} pengaturan metadata & SEO website pada file JSON privat.',
            )
            messages.success(
                request,
                'Pengaturan Metadata & SEO website berhasil diperbarui pada file JSON privat.',
            )
            return redirect('dashboard:website_seo_settings')
        messages.error(request, 'Gagal memperbarui Metadata & SEO. Periksa kembali kolom yang wajib diisi.')
    else:
        form = WebsiteSeoSettingsForm(editable_fields=seo_fields)

    return render(request, 'dashboard/pages/website_seo_settings.html', {
        **_base_context(
            active_page='website_seo_settings',
            page_title='Metadata & SEO',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Website Settings', 'url_name': 'dashboard:page_contents'},
                {'label': 'Metadata & SEO', 'url_name': None},
            ],
        ),
        'active_subpage': 'seo',
        'storage_rel_path': 'private_data/public_pages_content.json',
        'form': form,
    })


@_require_publisher_access()
def page_contents_view(request):
    return render(request, 'dashboard/pages/page_contents.html', {
        **_base_context(
            active_page='page_contents',
            page_title='Website Settings',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Website Settings', 'url_name': None},
            ],
        ),
    })


@_require_publisher_access()
def page_content_edit(request, page_slug):
    page_cfg = get_editable_page_config(page_slug)
    editable_fields = extract_editable_fields(page_slug)
    collections_data = extract_editable_collections(page_slug)
    collections_errors = {}

    if request.method == 'POST':
        form = StaticPageContentForm(request.POST, editable_fields=editable_fields)
        if page_slug == 'tentang-kami':
            collections_data, collections_errors = _parse_about_collections_post(request.POST)

        if form.is_valid() and not collections_errors:
            updated_count = update_editable_fields(
                page_slug,
                form.cleaned_data,
                extra_collections=collections_data or None,
            )
            record_activity(
                request.user,
                'UPDATE_STATIC_PAGE',
                target_type='PrivatePageJSON',
                target_label=page_cfg['title'],
                description=f'Memperbarui {updated_count} blok konten pada penyimpanan JSON privat untuk halaman "{page_cfg["public_path_label"]}".',
            )
            messages.success(
                request,
                f'Konten teks halaman "{page_cfg["title"]}" berhasil diperbarui pada file JSON privat.',
            )
            return redirect('dashboard:page_content_edit', page_slug=page_slug)
        messages.error(request, 'Gagal memperbarui konten halaman. Pastikan semua kolom wajib terisi.')
    else:
        form = StaticPageContentForm(editable_fields=editable_fields)

    return render(request, 'dashboard/pages/page_content_edit.html', {
        **_base_context(
            active_page='page_content_edit',
            page_title=f'Edit Content: {page_cfg["title"]}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Website Settings', 'url_name': 'dashboard:page_contents'},
                {'label': page_cfg['title'], 'url_name': None},
            ],
        ),
        'active_subpage': page_slug,
        'page_cfg': page_cfg,
        'form': form,
        'collections_data': collections_data,
        'collections_errors': collections_errors,
        'override_notice': _get_static_page_db_override_notice(page_slug),
    })


@_require_publisher_access()
def contact_messages_view(request):
    return render(request, 'dashboard/pages/contact_messages.html', {
        **_base_context(
            active_page='contact_messages',
            page_title='Contact Messages',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Contact Messages', 'url_name': None},
            ],
        ),
    })


@_require_publisher_access()
@require_POST
def contact_message_status(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)
    new_status = request.POST.get('status', '').strip()
    valid_statuses = {choice[0] for choice in ContactMessage.STATUS_CHOICES}
    if new_status in valid_statuses:
        msg.status = new_status
        msg.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Status pesan dari {msg.full_name} diperbarui menjadi {msg.get_status_display()}.')
    return redirect('dashboard:contact_messages')


@_require_publisher_access()
def authors(request):
    return render(request, 'dashboard/pages/authors.html', {
        **_base_context(
            active_page='authors',
            page_title='Authors',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Authors', 'url_name': None},
            ],
        ),
    })


@_require_publisher_access()
def submissions(request):
    status_filter = request.GET.get('status', '').strip()
    valid_statuses = {code for code, _ in ManuscriptSubmission.STATUS_CHOICES}
    if status_filter not in valid_statuses:
        status_filter = ''
    return render(request, 'dashboard/pages/submissions.html', {
        **_base_context(
            active_page='submissions',
            page_title='Submissions',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Submissions', 'url_name': None},
            ],
        ),
        'status_filter': status_filter,
        'status_choices': ManuscriptSubmission.STATUS_CHOICES,
    })


def _submission_timeline_context(submission, conversation_form=None):
    return {
        'versions': submission.versions.select_related('uploaded_by').all(),
        'assignments': submission.assignments.select_related('editor', 'assigned_by').all(),
        'history_entries': submission.history.select_related('changed_by').all(),
        'reviews': submission.reviews.select_related('reviewer', 'manuscript_version').all(),
        'conversation_messages': (
            Message.objects.filter(conversation__submission=submission)
            .select_related('sender')
            .prefetch_related('attachments')
            .order_by('created_at', 'id')
        ),
        'conversation_form': conversation_form or ConversationMessageForm(fixed_submission=submission),
    }


@_require_publisher_access()
def submission_detail(request, pk):
    submission = get_object_or_404(
        ManuscriptSubmission.objects.select_related('author', 'assigned_editor'),
        pk=pk,
    )
    screening_form = PublisherScreeningForm()
    assign_form = AssignEditorForm(initial={'assigned_editor': submission.assigned_editor_id})
    decision_form = FinalEditorialDecisionForm()
    conversation_form = ConversationMessageForm(fixed_submission=submission)

    if request.method == 'POST':
        action_type = request.POST.get('action_type', 'assign_editor')
        try:
            if action_type == 'send_message':
                conversation_form = ConversationMessageForm(request.POST, request.FILES, fixed_submission=submission)
                if conversation_form.is_valid():
                    send_conversation_message(
                        submission,
                        request.user,
                        conversation_form.cleaned_data['body'],
                        attachment_file=conversation_form.cleaned_data.get('attachment'),
                    )
                    messages.success(request, 'Pesan berhasil dikirim ke percakapan naskah.')
                    return redirect('dashboard:submission_detail', pk=submission.pk)
                messages.error(request, 'Gagal mengirim pesan. Mohon periksa isi pesan atau lampiran.')
            elif action_type == 'screening':
                screening_form = PublisherScreeningForm(request.POST)
                if screening_form.is_valid():
                    publisher_screening_action(
                        submission,
                        request.user,
                        screening_form.cleaned_data['action'],
                        screening_form.cleaned_data['note'],
                    )
                    messages.success(request, 'Status screening submission berhasil diperbarui.')
                    return redirect('dashboard:submission_detail', pk=submission.pk)
            elif action_type == 'final_decision':
                decision_form = FinalEditorialDecisionForm(request.POST)
                if decision_form.is_valid():
                    make_final_editorial_decision(
                        submission,
                        request.user,
                        decision_form.cleaned_data['target_status'],
                        decision_form.cleaned_data['decision_note'],
                    )
                    messages.success(request, f'Keputusan editorial ({submission.get_current_status_display()}) berhasil disimpan.')
                    return redirect('dashboard:submission_detail', pk=submission.pk)
            elif action_type == 'create_book_from_submission':
                created_book, _pub = create_book_from_submission(submission, request.user)
                messages.success(
                    request,
                    f'Master Book "{created_book.title}" berhasil dibuat dan masuk tahap In Production.',
                )
                return redirect('dashboard:book_edit', pk=created_book.pk)
            else:
                if not (request.user.is_superuser or request.user.has_perm('accounts.assign_editors')):
                    raise PermissionDenied('Anda tidak memiliki izin untuk menugaskan editor.')
                assign_form = AssignEditorForm(request.POST)
                if assign_form.is_valid():
                    editor = assign_form.cleaned_data['assigned_editor']
                    assign_editor_to_submission(
                        submission,
                        editor,
                        request.user,
                        note=assign_form.cleaned_data.get('assignment_note', ''),
                    )
                    messages.success(request, f'Editor {editor.display_name} berhasil ditugaskan ke naskah ini.')
                    return redirect('dashboard:submission_detail', pk=submission.pk)
        except ValidationError as exc:
            messages.error(request, ' '.join(exc.messages))

    return render(request, 'dashboard/pages/submission_detail.html', {
        **_base_context(
            active_page='submission_detail',
            page_title=f'{submission.submission_code} — {submission.title}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Submissions', 'url_name': 'dashboard:submissions'},
                {'label': submission.submission_code, 'url_name': None},
            ],
        ),
        'submission': submission,
        **_submission_timeline_context(submission, conversation_form=conversation_form),
        'screening_form': screening_form,
        'assign_form': assign_form,
        'decision_form': decision_form,
        'can_screen': submission.current_status == ManuscriptSubmission.STATUS_SUBMITTED,
        'can_assign_editor': submission.current_status in (
            ManuscriptSubmission.STATUS_SUBMITTED,
            ManuscriptSubmission.STATUS_ASSIGNED,
            ManuscriptSubmission.STATUS_IN_REVIEW,
            ManuscriptSubmission.STATUS_RESUBMITTED,
        ),
        'can_final_decide': submission.current_status in (
            ManuscriptSubmission.STATUS_SUBMITTED,
            ManuscriptSubmission.STATUS_ASSIGNED,
            ManuscriptSubmission.STATUS_IN_REVIEW,
            ManuscriptSubmission.STATUS_REVISION_REQUIRED,
            ManuscriptSubmission.STATUS_RESUBMITTED,
        ),
        'linked_book': Book.objects.filter(source_submission=submission).first(),
        'workflow_badges': build_workflow_status_badges(submission=submission),
        'can_create_book': (
            submission.current_status == ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED
            and not Book.objects.filter(source_submission=submission).exists()
        ),
        'can_review': False,
        'show_internal_notes': True,
        'can_download_files': True,
        'is_editor_view': False,
    })


@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.assign_editors', raise_exception=True)
def editors_view(request):
    return render(request, 'dashboard/pages/editors.html', {
        **_base_context(
            active_page='editors',
            page_title='Editors',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Editors', 'url_name': None},
            ],
        ),
    })


# ---------------------------------------------------------------------------
# Editor Views (Strict Object-Level Isolation)
# ---------------------------------------------------------------------------

@role_required(User.Role.EDITOR, User.Role.ADMIN)
@permission_required('accounts.review_submissions', raise_exception=True)
def editor_submissions(request):
    return render(request, 'dashboard/pages/editor_submissions.html', {
        **_base_context(
            active_page='editor_submissions',
            page_title='Assigned Submissions',
            breadcrumbs=[
                {'label': 'Editor', 'url_name': 'dashboard:editor_home'},
                {'label': 'Assigned Submissions', 'url_name': None},
            ],
        ),
    })


@role_required(User.Role.EDITOR, User.Role.ADMIN)
@permission_required('accounts.review_submissions', raise_exception=True)
def editor_submission_detail(request, pk):
    submission = get_object_or_404(
        ManuscriptSubmission.objects.select_related('author', 'assigned_editor'),
        pk=pk,
    )
    if not _is_admin_user(request.user) and submission.assigned_editor_id != request.user.id:
        raise PermissionDenied('Anda hanya dapat mengakses naskah yang ditugaskan kepada Anda.')

    active_assignment = submission.active_assignment
    has_pending_assignment = bool(
        active_assignment
        and active_assignment.editor_id == request.user.id
        and active_assignment.status == active_assignment.STATUS_PENDING
    )

    assignment_form = EditorAssignmentResponseForm()
    review_form = EditorialReviewForm()
    conversation_form = ConversationMessageForm(fixed_submission=submission)

    if request.method == 'POST':
        action_type = request.POST.get('action_type', 'submit_review')
        try:
            if action_type == 'send_message':
                conversation_form = ConversationMessageForm(request.POST, request.FILES, fixed_submission=submission)
                if conversation_form.is_valid():
                    send_conversation_message(
                        submission,
                        request.user,
                        conversation_form.cleaned_data['body'],
                        attachment_file=conversation_form.cleaned_data.get('attachment'),
                    )
                    messages.success(request, 'Pesan berhasil dikirim ke percakapan naskah.')
                    return redirect('dashboard:editor_submission_detail', pk=submission.pk)
                messages.error(request, 'Gagal mengirim pesan. Mohon periksa isi pesan atau lampiran.')
            elif action_type == 'assignment_response':
                assignment_form = EditorAssignmentResponseForm(request.POST)
                if assignment_form.is_valid():
                    accept = assignment_form.cleaned_data['decision'] == 'accept'
                    respond_to_assignment(
                        submission,
                        request.user,
                        accept=accept,
                        note=assignment_form.cleaned_data.get('response_note', ''),
                    )
                    if accept:
                        messages.success(request, 'Penugasan editorial telah Anda terima.')
                        return redirect('dashboard:editor_submission_detail', pk=submission.pk)
                    messages.info(request, 'Penugasan ditolak dan dikembalikan ke antrean screening Penerbit.')
                    return redirect('dashboard:editor_submissions')
            elif action_type == 'start_review':
                start_editor_review(submission, request.user)
                messages.success(request, 'Status telaah dimulai (In Review).')
                return redirect('dashboard:editor_submission_detail', pk=submission.pk)
            else:
                review_form = EditorialReviewForm(request.POST)
                if review_form.is_valid():
                    submit_editor_review(
                        submission,
                        request.user,
                        decision=review_form.cleaned_data['decision'],
                        review_note=review_form.cleaned_data['review_note'],
                        internal_note=review_form.cleaned_data.get('internal_note', ''),
                    )
                    messages.success(request, 'Catatan review berhasil dikirim.')
                    return redirect('dashboard:editor_submission_detail', pk=submission.pk)
        except ValidationError as exc:
            messages.error(request, ' '.join(exc.messages))

    return render(request, 'dashboard/pages/submission_detail.html', {
        **_base_context(
            active_page='editor_submission_detail',
            page_title=f'{submission.submission_code} — {submission.title}',
            breadcrumbs=[
                {'label': 'Editor', 'url_name': 'dashboard:editor_home'},
                {'label': 'Assigned Submissions', 'url_name': 'dashboard:editor_submissions'},
                {'label': submission.submission_code, 'url_name': None},
            ],
        ),
        'submission': submission,
        **_submission_timeline_context(submission, conversation_form=conversation_form),
        'assignment_form': assignment_form,
        'has_pending_assignment': has_pending_assignment,
        'can_start_review': (
            submission.current_status in (
                ManuscriptSubmission.STATUS_ASSIGNED,
                ManuscriptSubmission.STATUS_RESUBMITTED,
            )
            and not has_pending_assignment
        ),
        'workflow_badges': build_workflow_status_badges(submission=submission),
        'review_form': review_form,
        'can_assign_editor': False,
        'can_review': submission.current_status in (
            ManuscriptSubmission.STATUS_ASSIGNED,
            ManuscriptSubmission.STATUS_IN_REVIEW,
            ManuscriptSubmission.STATUS_RESUBMITTED,
        ),
        'show_internal_notes': True,
        'can_download_files': True,
        'is_editor_view': True,
    })


@role_required(User.Role.EDITOR, User.Role.ADMIN)
@permission_required('accounts.review_submissions', raise_exception=True)
def editor_reviews(request):
    if _is_admin_user(request.user):
        reviews_qs = EditorialReview.objects.select_related('submission', 'reviewer').all()
    else:
        reviews_qs = EditorialReview.objects.filter(
            reviewer=request.user
        ).select_related('submission', 'reviewer')
    page_obj = _paginate_queryset(request, reviews_qs, 10)
    return render(request, 'dashboard/pages/editor_reviews.html', {
        **_base_context(
            active_page='editor_reviews',
            page_title='Reviews',
            breadcrumbs=[
                {'label': 'Editor', 'url_name': 'dashboard:editor_home'},
                {'label': 'Reviews', 'url_name': None},
            ],
        ),
        'reviews': page_obj.object_list,
        'page_obj': page_obj,
    })


# ---------------------------------------------------------------------------
# Author Views (Strict Object-Level Isolation)
# ---------------------------------------------------------------------------

@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
def my_submissions(request):
    return render(request, 'dashboard/pages/my_submissions.html', {
        **_base_context(
            active_page='my_submissions',
            page_title='My Submissions',
            breadcrumbs=[
                {'label': 'Author', 'url_name': 'dashboard:author_home'},
                {'label': 'My Submissions', 'url_name': None},
            ],
        ),
    })


@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
def my_submission_detail(request, pk):
    submission = get_object_or_404(
        ManuscriptSubmission.objects.select_related('author', 'assigned_editor'),
        pk=pk,
    )
    if not _is_admin_user(request.user) and submission.author_id != request.user.id:
        raise PermissionDenied('Anda hanya dapat mengakses naskah milik Anda sendiri.')

    revision_form = ManuscriptRevisionForm()
    conversation_form = ConversationMessageForm(fixed_submission=submission)

    if request.method == 'POST' and request.POST.get('action_type') == 'send_message':
        conversation_form = ConversationMessageForm(request.POST, request.FILES, fixed_submission=submission)
        if conversation_form.is_valid():
            send_conversation_message(
                submission,
                request.user,
                conversation_form.cleaned_data['body'],
                attachment_file=conversation_form.cleaned_data.get('attachment'),
            )
            messages.success(request, 'Pesan Anda berhasil dikirim.')
            return redirect('dashboard:my_submission_detail', pk=submission.pk)
        messages.error(request, 'Gagal mengirim pesan. Mohon periksa isi pesan atau lampiran.')

    return render(request, 'dashboard/pages/submission_detail.html', {
        **_base_context(
            active_page='my_submission_detail',
            page_title=f'{submission.submission_code} — {submission.title}',
            breadcrumbs=[
                {'label': 'Author', 'url_name': 'dashboard:author_home'},
                {'label': 'My Submissions', 'url_name': 'dashboard:my_submissions'},
                {'label': submission.submission_code, 'url_name': None},
            ],
        ),
        'submission': submission,
        **_submission_timeline_context(submission, conversation_form=conversation_form),
        'workflow_badges': build_workflow_status_badges(submission=submission),
        'revision_form': revision_form,
        'can_edit_draft': submission.current_status == ManuscriptSubmission.STATUS_DRAFT,
        'can_submit_revision': submission.current_status == ManuscriptSubmission.STATUS_REVISION_REQUIRED,
        'can_withdraw': submission.current_status in (
            ManuscriptSubmission.STATUS_DRAFT,
            ManuscriptSubmission.STATUS_SUBMITTED,
        ),
        'can_assign_editor': False,
        'can_review': False,
        'show_internal_notes': False,
        'can_download_files': True,
    })


@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
@require_POST
def my_submission_withdraw(request, pk):
    submission = get_object_or_404(ManuscriptSubmission, pk=pk)
    if not _is_admin_user(request.user) and submission.author_id != request.user.id:
        raise PermissionDenied('Anda tidak berhak menarik pengajuan naskah ini.')
    note = (request.POST.get('note') or '').strip()
    try:
        withdraw_author_submission(submission, request.user, note=note)
        messages.success(request, f'Submission {submission.submission_code} berhasil ditarik (Withdrawn).')
    except ValidationError as exc:
        messages.error(request, ' '.join(exc.messages))
    return redirect('dashboard:my_submission_detail', pk=submission.pk)


@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
def submit_manuscript(request):
    if request.method == 'POST':
        form = ManuscriptSubmissionForm(request.POST, request.FILES)
        submit_now = request.POST.get('action', 'submit') != 'save_draft'
        if form.is_valid():
            uploaded_file = form.cleaned_data.get('manuscript_file')
            author_note = form.cleaned_data.get('author_note', '')
            try:
                submission = create_author_submission(
                    request.user,
                    form.cleaned_data,
                    uploaded_file=uploaded_file,
                    author_note=author_note,
                    submit_now=submit_now,
                )
                if submit_now:
                    messages.success(request, f'Submission {submission.submission_code} berhasil diajukan ke tim redaksi.')
                else:
                    messages.success(request, f'Draft {submission.submission_code} berhasil disimpan.')
                return redirect('dashboard:my_submission_detail', pk=submission.pk)
            except ValidationError as exc:
                form.add_error('manuscript_file', ' '.join(exc.messages))
        messages.error(request, 'Mohon periksa kembali rincian dan berkas naskah Anda.')
    else:
        form = ManuscriptSubmissionForm()

    return render(request, 'dashboard/pages/submit_manuscript.html', {
        **_base_context(
            active_page='submit_manuscript',
            page_title='Submit Manuscript',
            breadcrumbs=[
                {'label': 'Author', 'url_name': 'dashboard:author_home'},
                {'label': 'Submit Manuscript', 'url_name': None},
            ],
        ),
        'form': form,
        'is_edit': False,
    })


@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
def my_submission_edit(request, pk):
    submission = get_object_or_404(ManuscriptSubmission, pk=pk)
    if not _is_admin_user(request.user) and submission.author_id != request.user.id:
        raise PermissionDenied('Anda hanya dapat mengubah draft milik Anda sendiri.')
    if submission.current_status != ManuscriptSubmission.STATUS_DRAFT:
        raise PermissionDenied('Hanya naskah berstatus DRAFT yang masih dapat diubah.')

    if request.method == 'POST':
        form = ManuscriptSubmissionForm(request.POST, request.FILES, instance=submission)
        submit_now = request.POST.get('action', 'save_draft') == 'submit'
        if form.is_valid():
            try:
                update_author_draft(
                    submission,
                    request.user,
                    form.cleaned_data,
                    uploaded_file=form.cleaned_data.get('manuscript_file'),
                    author_note=form.cleaned_data.get('author_note', ''),
                    submit_now=submit_now,
                )
                if submit_now:
                    messages.success(request, f'Submission {submission.submission_code} berhasil dikirim ke redaksi.')
                    return redirect('dashboard:my_submission_detail', pk=submission.pk)
                messages.success(request, f'Draft {submission.submission_code} berhasil diperbarui.')
                return redirect('dashboard:my_submission_detail', pk=submission.pk)
            except ValidationError as exc:
                form.add_error('manuscript_file', ' '.join(exc.messages))
        messages.error(request, 'Gagal memperbarui draft naskah.')
    else:
        form = ManuscriptSubmissionForm(instance=submission)

    return render(request, 'dashboard/pages/submit_manuscript.html', {
        **_base_context(
            active_page='my_submissions',
            page_title=f'Edit Draft: {submission.submission_code}',
            breadcrumbs=[
                {'label': 'Author', 'url_name': 'dashboard:author_home'},
                {'label': 'My Submissions', 'url_name': 'dashboard:my_submissions'},
                {'label': submission.submission_code, 'url_name': None},
            ],
        ),
        'form': form,
        'submission': submission,
        'is_edit': True,
    })


@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
@require_POST
def my_submission_revision(request, pk):
    submission = get_object_or_404(ManuscriptSubmission, pk=pk)
    if not _is_admin_user(request.user) and submission.author_id != request.user.id:
        raise PermissionDenied('Anda tidak berhak mengunggah revisi untuk naskah ini.')

    form = ManuscriptRevisionForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            version = submit_author_revision(
                submission,
                request.user,
                uploaded_file=form.cleaned_data['manuscript_file'],
                author_note=form.cleaned_data['author_note'],
            )
            messages.success(request, f'Revisi versi v{version.version_number} berhasil dikirim ke tim redaksi.')
        except ValidationError as exc:
            messages.error(request, ' '.join(exc.messages))
    else:
        errors = '; '.join([f'{k}: {", ".join(v)}' for k, v in form.errors.items()])
        messages.error(request, f'Gagal mengirim revisi: {errors}')
    return redirect('dashboard:my_submission_detail', pk=submission.pk)


@login_required
def download_manuscript_version(request, version_id):
    """Stream private manuscript version only after server-side permission and ownership check."""
    version = get_object_or_404(
        ManuscriptVersion.objects.select_related('submission', 'submission__author', 'submission__assigned_editor'),
        pk=version_id,
    )
    if not user_can_access_submission_files(request.user, version.submission):
        raise PermissionDenied('Anda tidak memiliki izin untuk mengunduh berkas naskah ini.')
    if not version.file or not version.file.storage.exists(version.file.name):
        raise Http404('Berkas naskah tidak ditemukan.')

    raw_name = version.original_filename or f'{version.submission.submission_code}_v{version.version_number}.pdf'
    safe_filename = get_valid_filename(Path(str(raw_name).replace('\\', '/')).name) or f'{version.submission.submission_code}_v{version.version_number}'
    return FileResponse(version.file.open('rb'), as_attachment=True, filename=safe_filename)


# ---------------------------------------------------------------------------
# Shared Messages & Profile Views
# ---------------------------------------------------------------------------

@role_required(User.Role.ADMIN, User.Role.PUBLISHER, User.Role.EDITOR, User.Role.AUTHOR)
def messages_view(request):
    accessible_submissions = accessible_submissions_for_user(request.user)
    selected_submission = None
    sub_param = request.GET.get('submission')
    if sub_param and sub_param.isdigit():
        selected_submission = accessible_submissions.filter(pk=int(sub_param)).first()

    conversation_form = ConversationMessageForm(
        user=request.user,
        initial={'submission': selected_submission.pk} if selected_submission else None,
    )
    form = EditorialMessageForm(sender=request.user)

    if request.method == 'POST':
        action_type = request.POST.get('action_type', 'editorial_message')
        if action_type == 'conversation_message':
            conversation_form = ConversationMessageForm(request.POST, request.FILES, user=request.user)
            if conversation_form.is_valid():
                target_submission = conversation_form.cleaned_data['submission']
                send_conversation_message(
                    target_submission,
                    request.user,
                    conversation_form.cleaned_data['body'],
                    attachment_file=conversation_form.cleaned_data.get('attachment'),
                )
                messages.success(request, f'Pesan pada percakapan {target_submission.submission_code} berhasil dikirim.')
                return redirect(f"{request.path}?submission={target_submission.pk}")
            messages.error(request, 'Gagal mengirim pesan percakapan. Mohon periksa isian atau lampiran Anda.')
        else:
            form = EditorialMessageForm(request.POST, sender=request.user)
            if form.is_valid():
                msg = form.save(commit=False)
                msg.sender = request.user
                msg.save()
                create_notification(
                    recipient=msg.recipient,
                    title=f'Pesan baru dari {request.user.display_name}',
                    message=f'{msg.subject}: {msg.body[:140]}',
                    notification_type=Notification.TYPE_NEW_MESSAGE,
                    related_submission=msg.submission,
                    send_email=True,
                    email_subject=f'[IWIRA] Pesan Baru: {msg.subject}',
                    idempotency_key=f'emsg:{msg.id}:rcpt:{msg.recipient_id}',
                )
                record_activity(
                    request.user,
                    'SEND_EDITORIAL_MESSAGE',
                    target_type='EditorialMessage',
                    target_label=msg.subject,
                    description=f'Mengirim pesan ke {msg.recipient.email}.',
                )
                messages.success(request, f'Pesan "{msg.subject}" berhasil dikirim ke {msg.recipient.display_name}.')
                return redirect('dashboard:messages')
            messages.error(request, 'Gagal mengirim pesan. Mohon periksa isian Anda.')

    conversations = (
        Conversation.objects.filter(submission__in=accessible_submissions)
        .select_related('submission', 'submission__author', 'submission__assigned_editor')
        .prefetch_related('messages__sender', 'messages__attachments')
    )
    if selected_submission is not None:
        conversations = conversations.filter(submission=selected_submission)

    inbox = EditorialMessage.objects.filter(recipient=request.user).select_related('sender', 'submission')
    inbox.filter(is_read=False).update(is_read=True)
    sent = EditorialMessage.objects.filter(sender=request.user).select_related('recipient', 'submission')

    return render(request, 'dashboard/pages/messages.html', {
        **_base_context(
            active_page='messages',
            page_title='Messages',
            breadcrumbs=[{'label': 'Messages', 'url_name': None}],
        ),
        'form': form,
        'conversation_form': conversation_form,
        'conversations': conversations[:20],
        'accessible_submissions': accessible_submissions[:30],
        'selected_submission': selected_submission,
        'inbox_messages': inbox[:20],
        'sent_messages': sent[:20],
    })


@login_required
def download_message_attachment(request, attachment_id):
    """Serve conversation MessageAttachment only to authorized submission participants."""
    attachment = get_object_or_404(
        MessageAttachment.objects.select_related('message__conversation__submission'),
        pk=attachment_id,
    )
    if not user_can_download_attachment(request.user, attachment):
        raise PermissionDenied('Anda tidak memiliki izin untuk mengunduh lampiran percakapan ini.')
    if not attachment.file:
        raise Http404('Lampiran tidak ditemukan.')

    raw_name = attachment.original_filename or attachment.file.name.rsplit('/', 1)[-1]
    safe_filename = get_valid_filename(Path(str(raw_name).replace('\\', '/')).name) or f'attachment_{attachment.pk}'
    return FileResponse(attachment.file.open('rb'), as_attachment=True, filename=safe_filename)


@login_required
def notifications_view(request):
    status_filter = request.GET.get('status', '').strip().lower()
    qs = Notification.objects.filter(recipient=request.user).select_related('related_submission')
    if status_filter == 'unread':
        qs = qs.filter(is_read=False)
    elif status_filter == 'read':
        qs = qs.filter(is_read=True)

    page_obj = _paginate_queryset(request, qs, 15)
    unread_count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return render(request, 'dashboard/pages/notifications.html', {
        **_base_context(
            active_page='notifications',
            page_title='Notifications',
            breadcrumbs=[{'label': 'Notifications', 'url_name': None}],
        ),
        'notifications_list': page_obj.object_list,
        'page_obj': page_obj,
        'status_filter': status_filter,
        'unread_count': unread_count,
    })


@login_required
def notification_open(request, pk):
    notification = get_object_or_404(Notification.objects.select_related('related_submission'), pk=pk)
    if notification.recipient_id != request.user.id:
        raise PermissionDenied('Anda tidak berhak mengakses notifikasi milik pengguna lain.')
    notification.mark_as_read()
    return redirect(submission_url_for_recipient(request.user, notification.related_submission))


@login_required
@require_POST
def notification_mark_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk)
    if notification.recipient_id != request.user.id:
        raise PermissionDenied('Anda tidak berhak mengubah notifikasi milik pengguna lain.')
    notification.mark_as_read()
    return redirect('dashboard:notifications')


@login_required
@require_POST
def notifications_mark_all_read(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(
        is_read=True,
        read_at=timezone.now(),
    )
    messages.success(request, 'Semua notifikasi telah ditandai sudah dibaca.')
    return redirect('dashboard:notifications')


@login_required
def profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        user_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        profile_form = UserProfileForm(request.POST, instance=user_profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            record_activity(
                request.user,
                'UPDATE_PROFILE',
                target_type='UserProfile',
                target_label=request.user.email,
                description='Memperbarui profil pengguna dashboard.',
            )
            messages.success(request, 'Profil pengguna berhasil disimpan.')
            return redirect('dashboard:profile')
        messages.error(request, 'Gagal menyimpan profil. Mohon periksa isian Anda.')
    else:
        user_form = ProfileUpdateForm(instance=request.user)
        profile_form = UserProfileForm(instance=user_profile)
    return render(request, 'dashboard/pages/profile.html', {
        **_base_context(
            active_page='profile',
            page_title='Profile',
            breadcrumbs=[{'label': 'Profile', 'url_name': None}],
        ),
        'user_form': user_form,
        'profile_form': profile_form,
    })
