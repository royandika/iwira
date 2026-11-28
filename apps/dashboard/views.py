from pathlib import Path

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import get_valid_filename
from django.views.decorators.http import require_POST

from apps.accounts.forms import ProfileUpdateForm, UserProfileForm
from apps.accounts.models import UserProfile
from apps.accounts.permissions import get_dashboard_url_for_user, role_required
from apps.catalog.models import Book, BookCategory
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
from apps.content.models import Announcement
from apps.core.models import ActivityLog
from apps.core.services import record_activity
from apps.public.data import AUTHORS, BOOKS as FALLBACK_BOOKS
from apps.publisher.models import AuthorGuideline, PublisherProfile, PublishingService
from apps.submission.models import EditorialReview, ManuscriptSubmission, ManuscriptVersion
from apps.submission.workflow import (
    InvalidStatusTransition,
    assign_editor_to_submission,
    create_author_submission,
    make_final_editorial_decision,
    publisher_screening_action,
    respond_to_assignment,
    submit_author_revision,
    submit_editor_review,
    update_author_draft,
    user_can_access_submission_files,
)

from .forms import (
    AnnouncementForm,
    AssignEditorForm,
    AuthorGuidelineForm,
    BookCategoryForm,
    BookForm,
    ConversationMessageForm,
    EditorAssignmentResponseForm,
    EditorialMessageForm,
    EditorialReviewForm,
    FinalEditorialDecisionForm,
    ManuscriptRevisionForm,
    ManuscriptSubmissionForm,
    PublisherProfileForm,
    PublisherScreeningForm,
    PublishingServiceForm,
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
    recent_logs = ActivityLog.objects.select_related('actor')[:8]
    recent_contacts = ContactMessage.objects.all()[:5]
    context = {
        **_base_context(active_page='admin_home', page_title='Dashboard Admin'),
        'dashboard_role_badge': 'Administrator',
        'dashboard_role_subtitle': 'Kontrol penuh manajemen pengguna, role & permission, pengaturan sistem, dan log aktivitas.',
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
        'recent_logs': recent_logs,
        'recent_contacts': recent_contacts,
    }
    return render(request, 'dashboard/pages/admin_home.html', context)


@_require_publisher_access()
def publisher_home(request):
    submissions_qs = ManuscriptSubmission.objects.select_related('author', 'assigned_editor')
    books_qs = Book.objects.select_related('category')
    editors_count = User.objects.filter(role=User.Role.EDITOR, is_active=True).count()
    authors_count = User.objects.filter(role=User.Role.AUTHOR, is_active=True).count()
    total_books = books_qs.filter(publication_status=Book.STATUS_PUBLISHED).count() if books_qs.exists() else len(FALLBACK_BOOKS)
    total_announcements = Announcement.objects.count()
    context = {
        **_base_context(active_page='publisher_home', page_title='Dashboard Penerbit'),
        'dashboard_role_badge': 'Publisher',
        'dashboard_role_subtitle': 'Kelola katalog buku ber-ISBN, kategori, pengumuman, layanan, panduan penulis, dan pesan konsultasi.',
        'db_books': books_qs[:5],
        'fallback_books': FALLBACK_BOOKS[:4] if not books_qs.exists() else [],
        'total_books': total_books,
        'total_announcements': total_announcements,
        'total_submissions': submissions_qs.count(),
        'pending_submissions_count': submissions_qs.filter(assigned_editor__isnull=True).count(),
        'editors_count': editors_count,
        'authors_count': max(authors_count, len(AUTHORS)),
        'recent_submissions': submissions_qs[:6],
        'contacts_count': ContactMessage.objects.count(),
    }
    return render(request, 'dashboard/pages/publisher_home.html', context)


@role_required(User.Role.EDITOR, User.Role.ADMIN)
@permission_required('accounts.review_submissions', raise_exception=True)
def editor_home(request):
    if _is_admin_user(request.user):
        assigned_qs = ManuscriptSubmission.objects.select_related('author', 'assigned_editor')
        reviews_qs = EditorialReview.objects.select_related('submission', 'reviewer')
    else:
        assigned_qs = ManuscriptSubmission.objects.filter(
            assigned_editor=request.user
        ).select_related('author', 'assigned_editor')
        reviews_qs = EditorialReview.objects.filter(
            reviewer=request.user
        ).select_related('submission', 'reviewer')

    unread_messages_count = EditorialMessage.objects.filter(
        recipient=request.user,
        is_read=False,
    ).count()

    context = {
        **_base_context(active_page='editor_home', page_title='Dashboard Editor'),
        'dashboard_role_badge': 'Editor',
        'dashboard_role_subtitle': 'Pantau naskah yang ditugaskan kepada Anda, tulis catatan review redaksional, dan koordinasi dengan penulis.',
        'assigned_count': assigned_qs.count(),
        'active_review_count': assigned_qs.filter(
            current_status__in=[
                ManuscriptSubmission.STATUS_ASSIGNED,
                ManuscriptSubmission.STATUS_UNDER_REVIEW,
                ManuscriptSubmission.STATUS_REVISION_SUBMITTED,
            ]
        ).count(),
        'reviews_count': reviews_qs.count(),
        'unread_messages_count': unread_messages_count,
        'assigned_submissions': assigned_qs[:6],
        'recent_reviews': reviews_qs[:5],
    }
    return render(request, 'dashboard/pages/editor_home.html', context)


@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
def author_home(request):
    my_qs = ManuscriptSubmission.objects.filter(author=request.user).select_related('assigned_editor')
    unread_messages_count = EditorialMessage.objects.filter(
        recipient=request.user,
        is_read=False,
    ).count()
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    context = {
        **_base_context(active_page='author_home', page_title='Dashboard Penulis'),
        'dashboard_role_badge': 'Author',
        'dashboard_role_subtitle': 'Ajukan draf naskah baru, pantau progres telaah editor dan penerbitan ISBN, serta kelola profil penulis Anda.',
        'my_submissions_count': my_qs.count(),
        'in_review_count': my_qs.filter(
            current_status__in=[
                ManuscriptSubmission.STATUS_SUBMITTED,
                ManuscriptSubmission.STATUS_SCREENING,
                ManuscriptSubmission.STATUS_ASSIGNED,
                ManuscriptSubmission.STATUS_UNDER_REVIEW,
                ManuscriptSubmission.STATUS_REVISION_SUBMITTED,
            ]
        ).count(),
        'accepted_count': my_qs.filter(
            current_status__in=[
                ManuscriptSubmission.STATUS_ACCEPTED,
                ManuscriptSubmission.STATUS_IN_PRODUCTION,
                ManuscriptSubmission.STATUS_PUBLISHED,
            ]
        ).count(),
        'unread_messages_count': unread_messages_count,
        'recent_submissions': my_qs[:6],
        'profile_completed': bool(user_profile.affiliation and user_profile.expertise),
    }
    return render(request, 'dashboard/pages/author_home.html', context)


# ---------------------------------------------------------------------------
# Admin Views
# ---------------------------------------------------------------------------

@role_required(User.Role.ADMIN)
@permission_required('accounts.manage_users', raise_exception=True)
def users(request):
    user_list = User.objects.order_by('-date_joined')
    page_obj = _paginate_queryset(request, user_list, 10)
    return render(request, 'dashboard/pages/users.html', {
        **_base_context(
            active_page='users',
            page_title='Manajemen Pengguna',
            breadcrumbs=[
                {'label': 'Admin', 'url_name': 'dashboard:admin_home'},
                {'label': 'Users', 'url_name': None},
            ],
        ),
        'users': page_obj.object_list,
        'page_obj': page_obj,
    })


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
    logs_qs = ActivityLog.objects.select_related('actor').all()
    page_obj = _paginate_queryset(request, logs_qs, 15)
    return render(request, 'dashboard/pages/activity_logs.html', {
        **_base_context(
            active_page='activity_logs',
            page_title='Activity Logs',
            breadcrumbs=[
                {'label': 'Admin', 'url_name': 'dashboard:admin_home'},
                {'label': 'Activity Logs', 'url_name': None},
            ],
        ),
        'logs': page_obj.object_list,
        'page_obj': page_obj,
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
            page_title='Profil Penerbit',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Profil Penerbit', 'url_name': None},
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

    categories_qs = BookCategory.objects.annotate(books_count=Count('books')).order_by('display_order', 'name')
    return render(request, 'dashboard/pages/categories.html', {
        **_base_context(
            active_page='categories',
            page_title='Categories',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Categories', 'url_name': None},
            ],
        ),
        'categories': categories_qs,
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
            page_title=f'Edit Kategori: {category.name}',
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


@_require_publisher_access()
def books(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save()
            record_activity(
                request.user,
                'CREATE_BOOK',
                target_type='Book',
                target_label=book.title,
                description=f'Menambahkan buku "{book.title}" ({book.get_publication_status_display()}).',
            )
            messages.success(request, f'Buku "{book.title}" berhasil disimpan.')
            return redirect('dashboard:books')
        messages.error(request, 'Gagal menyimpan data buku. Mohon periksa isian Anda.')
    else:
        form = BookForm()

    status_filter = request.GET.get('status', '').strip()
    books_qs = Book.objects.select_related('category').all()
    if status_filter in (Book.STATUS_DRAFT, Book.STATUS_PUBLISHED, Book.STATUS_ARCHIVED):
        books_qs = books_qs.filter(publication_status=status_filter)

    page_obj = _paginate_queryset(request, books_qs, 10)
    return render(request, 'dashboard/pages/books.html', {
        **_base_context(
            active_page='books',
            page_title='Books',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Books', 'url_name': None},
            ],
        ),
        'books': page_obj.object_list,
        'page_obj': page_obj,
        'form': form,
        'status_filter': status_filter,
        'open_modal': request.method == 'POST' and bool(form.errors),
    })


@_require_publisher_access()
def book_create(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save()
            record_activity(
                request.user,
                'CREATE_BOOK',
                target_type='Book',
                target_label=book.title,
                description=f'Menambahkan buku "{book.title}" ({book.get_publication_status_display()}).',
            )
            messages.success(request, f'Buku "{book.title}" berhasil ditambahkan.')
            return redirect('dashboard:books')
        messages.error(request, 'Gagal menyimpan buku. Mohon periksa isian Anda.')
    else:
        form = BookForm()

    return render(request, 'dashboard/pages/book_form.html', {
        **_base_context(
            active_page='books',
            page_title='Tambah Buku',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Books', 'url_name': 'dashboard:books'},
                {'label': 'Tambah Buku', 'url_name': None},
            ],
        ),
        'form': form,
        'is_edit': False,
    })


@_require_publisher_access()
def book_edit(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            book = form.save()
            record_activity(
                request.user,
                'UPDATE_BOOK',
                target_type='Book',
                target_label=book.title,
                description=f'Memperbarui buku "{book.title}" ({book.get_publication_status_display()}).',
            )
            messages.success(request, f'Buku "{book.title}" berhasil diperbarui.')
            return redirect('dashboard:books')
        messages.error(request, 'Gagal memperbarui buku. Periksa kembali isian formulir.')
    else:
        form = BookForm(instance=book)

    return render(request, 'dashboard/pages/book_form.html', {
        **_base_context(
            active_page='books',
            page_title=f'Edit Buku: {book.title}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Books', 'url_name': 'dashboard:books'},
                {'label': book.title, 'url_name': None},
            ],
        ),
        'form': form,
        'book': book,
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
def isbn(request):
    books_qs = Book.objects.select_related('category').exclude(isbn__isnull=True).exclude(isbn='')
    isbn_rows = [
        {
            'isbn': b.isbn,
            'e_isbn': b.e_isbn or '-',
            'title': b.title,
            'author': b.author,
            'year': b.publication_year or '-',
            'status': b.get_publication_status_display(),
        }
        for b in books_qs
    ]
    return render(request, 'dashboard/pages/isbn.html', {
        **_base_context(
            active_page='isbn',
            page_title='Manajemen ISBN & KDT',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'ISBN & KDT', 'url_name': None},
            ],
        ),
        'isbn_rows': isbn_rows,
    })


@_require_publisher_access()
def announcements(request):
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, request.FILES)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.author = request.user
            if not ann.author_name:
                ann.author_name = request.user.display_name
            ann.save()
            record_activity(
                request.user,
                'CREATE_ANNOUNCEMENT',
                target_type='Announcement',
                target_label=ann.title,
                description=f'Membuat pengumuman "{ann.title}".',
            )
            messages.success(request, f'Pengumuman "{ann.title}" berhasil dibuat.')
            return redirect('dashboard:announcements')
        messages.error(request, 'Gagal membuat pengumuman. Mohon periksa isian Anda.')
    else:
        form = AnnouncementForm(initial={'author_name': request.user.display_name})

    announcements_qs = Announcement.objects.select_related('author').all()
    page_obj = _paginate_queryset(request, announcements_qs, 10)
    return render(request, 'dashboard/pages/articles.html', {
        **_base_context(
            active_page='announcements',
            page_title='Announcements',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Announcements', 'url_name': None},
            ],
        ),
        'announcements': page_obj.object_list,
        'page_obj': page_obj,
        'form': form,
        'open_modal': request.method == 'POST' and bool(form.errors),
    })


articles = announcements


@_require_publisher_access()
def announcement_create(request):
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, request.FILES)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.author = request.user
            if not ann.author_name:
                ann.author_name = request.user.display_name
            ann.save()
            record_activity(
                request.user,
                'CREATE_ANNOUNCEMENT',
                target_type='Announcement',
                target_label=ann.title,
                description=f'Membuat pengumuman "{ann.title}".',
            )
            messages.success(request, f'Pengumuman "{ann.title}" berhasil ditambahkan.')
            return redirect('dashboard:announcements')
        messages.error(request, 'Gagal menambahkan pengumuman. Periksa kembali isian Anda.')
    else:
        form = AnnouncementForm(initial={'author_name': request.user.display_name})

    return render(request, 'dashboard/pages/announcement_form.html', {
        **_base_context(
            active_page='announcements',
            page_title='Tambah Pengumuman',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Announcements', 'url_name': 'dashboard:announcements'},
                {'label': 'Tambah', 'url_name': None},
            ],
        ),
        'form': form,
        'is_edit': False,
    })


@_require_publisher_access()
def announcement_edit(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, request.FILES, instance=ann)
        if form.is_valid():
            ann = form.save()
            record_activity(
                request.user,
                'UPDATE_ANNOUNCEMENT',
                target_type='Announcement',
                target_label=ann.title,
                description=f'Memperbarui pengumuman "{ann.title}".',
            )
            messages.success(request, f'Pengumuman "{ann.title}" berhasil diperbarui.')
            return redirect('dashboard:announcements')
        messages.error(request, 'Gagal memperbarui pengumuman.')
    else:
        form = AnnouncementForm(instance=ann)

    return render(request, 'dashboard/pages/announcement_form.html', {
        **_base_context(
            active_page='announcements',
            page_title=f'Edit Pengumuman: {ann.title}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Announcements', 'url_name': 'dashboard:announcements'},
                {'label': ann.title, 'url_name': None},
            ],
        ),
        'form': form,
        'announcement': ann,
        'is_edit': True,
    })


@_require_publisher_access()
@require_POST
def announcement_toggle_publish(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    ann.is_published = not ann.is_published
    if ann.is_published and not ann.published_at:
        ann.published_at = ann.scheduled_for or timezone.now()
    ann.save(update_fields=['is_published', 'published_at', 'updated_at'])
    action = 'PUBLISH_ANNOUNCEMENT' if ann.is_published else 'UNPUBLISH_ANNOUNCEMENT'
    record_activity(
        request.user,
        action,
        target_type='Announcement',
        target_label=ann.title,
        description=f'Mengubah status publikasi pengumuman "{ann.title}".',
    )
    status_msg = 'dipublikasikan' if ann.is_published else 'disembunyikan (draft)'
    messages.success(request, f'Pengumuman "{ann.title}" berhasil {status_msg}.')
    return redirect('dashboard:announcements')


@_require_publisher_access()
@require_POST
def announcement_delete(request, pk):
    ann = get_object_or_404(Announcement, pk=pk)
    title = ann.title
    ann.delete()
    record_activity(
        request.user,
        'DELETE_ANNOUNCEMENT',
        target_type='Announcement',
        target_label=title,
        description=f'Menghapus pengumuman "{title}".',
    )
    messages.success(request, f'Pengumuman "{title}" berhasil dihapus.')
    return redirect('dashboard:announcements')


@_require_publisher_access()
def services_view(request):
    if request.method == 'POST':
        form = PublishingServiceForm(request.POST)
        if form.is_valid():
            service = form.save()
            record_activity(
                request.user,
                'CREATE_SERVICE',
                target_type='PublishingService',
                target_label=service.name,
                description=f'Menambahkan layanan "{service.name}".',
            )
            messages.success(request, f'Layanan "{service.name}" berhasil ditambahkan.')
            return redirect('dashboard:services')
        messages.error(request, 'Gagal menambahkan layanan. Periksa kembali isian Anda.')
    else:
        form = PublishingServiceForm()

    services_qs = PublishingService.objects.all()
    return render(request, 'dashboard/pages/services.html', {
        **_base_context(
            active_page='services',
            page_title='Services',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Services', 'url_name': None},
            ],
        ),
        'services': services_qs,
        'form': form,
        'open_modal': request.method == 'POST' and bool(form.errors),
    })


@_require_publisher_access()
def service_edit(request, pk):
    service = get_object_or_404(PublishingService, pk=pk)
    if request.method == 'POST':
        form = PublishingServiceForm(request.POST, instance=service)
        if form.is_valid():
            service = form.save()
            record_activity(
                request.user,
                'UPDATE_SERVICE',
                target_type='PublishingService',
                target_label=service.name,
                description=f'Memperbarui layanan "{service.name}".',
            )
            messages.success(request, f'Layanan "{service.name}" berhasil diperbarui.')
            return redirect('dashboard:services')
        messages.error(request, 'Gagal memperbarui layanan.')
    else:
        form = PublishingServiceForm(instance=service)

    return render(request, 'dashboard/pages/service_form.html', {
        **_base_context(
            active_page='services',
            page_title=f'Edit Layanan: {service.name}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Services', 'url_name': 'dashboard:services'},
                {'label': service.name, 'url_name': None},
            ],
        ),
        'form': form,
        'service': service,
    })


@_require_publisher_access()
@require_POST
def service_delete(request, pk):
    service = get_object_or_404(PublishingService, pk=pk)
    name = service.name
    service.delete()
    record_activity(
        request.user,
        'DELETE_SERVICE',
        target_type='PublishingService',
        target_label=name,
        description=f'Menghapus layanan "{name}".',
    )
    messages.success(request, f'Layanan "{name}" berhasil dihapus.')
    return redirect('dashboard:services')


@_require_publisher_access()
def guidelines_view(request):
    if request.method == 'POST':
        form = AuthorGuidelineForm(request.POST)
        if form.is_valid():
            guideline = form.save()
            record_activity(
                request.user,
                'CREATE_GUIDELINE',
                target_type='AuthorGuideline',
                target_label=guideline.title,
                description=f'Menambahkan panduan penulis "{guideline.title}".',
            )
            messages.success(request, f'Panduan "{guideline.title}" berhasil ditambahkan.')
            return redirect('dashboard:guidelines')
        messages.error(request, 'Gagal menyimpan panduan penulis. Periksa kembali isian Anda.')
    else:
        form = AuthorGuidelineForm()

    guidelines_qs = AuthorGuideline.objects.all()
    return render(request, 'dashboard/pages/guidelines.html', {
        **_base_context(
            active_page='guidelines',
            page_title='Guidelines',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Guidelines', 'url_name': None},
            ],
        ),
        'guidelines': guidelines_qs,
        'form': form,
        'open_modal': request.method == 'POST' and bool(form.errors),
    })


@_require_publisher_access()
def guideline_edit(request, pk):
    guideline = get_object_or_404(AuthorGuideline, pk=pk)
    if request.method == 'POST':
        form = AuthorGuidelineForm(request.POST, instance=guideline)
        if form.is_valid():
            guideline = form.save()
            record_activity(
                request.user,
                'UPDATE_GUIDELINE',
                target_type='AuthorGuideline',
                target_label=guideline.title,
                description=f'Memperbarui panduan penulis "{guideline.title}".',
            )
            messages.success(request, f'Panduan "{guideline.title}" berhasil diperbarui.')
            return redirect('dashboard:guidelines')
        messages.error(request, 'Gagal memperbarui panduan penulis.')
    else:
        form = AuthorGuidelineForm(instance=guideline)

    return render(request, 'dashboard/pages/guideline_form.html', {
        **_base_context(
            active_page='guidelines',
            page_title=f'Edit Panduan: {guideline.title}',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Guidelines', 'url_name': 'dashboard:guidelines'},
                {'label': guideline.title, 'url_name': None},
            ],
        ),
        'form': form,
        'guideline': guideline,
    })


@_require_publisher_access()
@require_POST
def guideline_delete(request, pk):
    guideline = get_object_or_404(AuthorGuideline, pk=pk)
    title = guideline.title
    guideline.delete()
    record_activity(
        request.user,
        'DELETE_GUIDELINE',
        target_type='AuthorGuideline',
        target_label=title,
        description=f'Menghapus panduan penulis "{title}".',
    )
    messages.success(request, f'Panduan "{title}" berhasil dihapus.')
    return redirect('dashboard:guidelines')


@_require_publisher_access()
def contact_messages_view(request):
    contacts_qs = ContactMessage.objects.all()
    page_obj = _paginate_queryset(request, contacts_qs, 15)
    return render(request, 'dashboard/pages/contact_messages.html', {
        **_base_context(
            active_page='contact_messages',
            page_title='Pesan Kontak Publik',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Pesan Kontak', 'url_name': None},
            ],
        ),
        'contact_messages': page_obj.object_list,
        'page_obj': page_obj,
        'status_choices': ContactMessage.STATUS_CHOICES,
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
    page_obj = _paginate_queryset(request, AUTHORS, 10)
    registered_authors = User.objects.filter(role=User.Role.AUTHOR).order_by('first_name', 'email')
    return render(request, 'dashboard/pages/authors.html', {
        **_base_context(
            active_page='authors',
            page_title='Authors',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Authors', 'url_name': None},
            ],
        ),
        'authors': page_obj.object_list,
        'registered_authors': registered_authors,
        'page_obj': page_obj,
    })


@_require_publisher_access()
def submissions(request):
    status_filter = request.GET.get('status', '').strip()
    qs = ManuscriptSubmission.objects.select_related('author', 'assigned_editor').prefetch_related('versions')
    valid_statuses = {code for code, _ in ManuscriptSubmission.STATUS_CHOICES}
    if status_filter in valid_statuses:
        qs = qs.filter(current_status=status_filter)
    page_obj = _paginate_queryset(request, qs, 10)
    return render(request, 'dashboard/pages/submissions.html', {
        **_base_context(
            active_page='submissions',
            page_title='Submissions',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Submissions', 'url_name': None},
            ],
        ),
        'submissions': page_obj.object_list,
        'page_obj': page_obj,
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
        'can_screen': submission.current_status in (ManuscriptSubmission.STATUS_SUBMITTED, ManuscriptSubmission.STATUS_SCREENING),
        'can_assign_editor': submission.current_status not in (
            ManuscriptSubmission.STATUS_DRAFT,
            ManuscriptSubmission.STATUS_REJECTED,
            ManuscriptSubmission.STATUS_PUBLISHED,
        ),
        'can_final_decide': submission.current_status in (
            ManuscriptSubmission.STATUS_SUBMITTED,
            ManuscriptSubmission.STATUS_SCREENING,
            ManuscriptSubmission.STATUS_ASSIGNED,
            ManuscriptSubmission.STATUS_UNDER_REVIEW,
            ManuscriptSubmission.STATUS_REVISION_REQUIRED,
            ManuscriptSubmission.STATUS_REVISION_SUBMITTED,
            ManuscriptSubmission.STATUS_ACCEPTED,
            ManuscriptSubmission.STATUS_IN_PRODUCTION,
        ),
        'can_review': False,
        'show_internal_notes': True,
        'can_download_files': True,
    })


@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.assign_editors', raise_exception=True)
def editors_view(request):
    editors_qs = (
        User.objects.filter(role=User.Role.EDITOR)
        .annotate(assigned_total=Count('assigned_submissions'))
        .order_by('first_name', 'email')
    )
    page_obj = _paginate_queryset(request, editors_qs, 10)
    return render(request, 'dashboard/pages/editors.html', {
        **_base_context(
            active_page='editors',
            page_title='Editors',
            breadcrumbs=[
                {'label': 'Publisher', 'url_name': 'dashboard:publisher_home'},
                {'label': 'Editors', 'url_name': None},
            ],
        ),
        'editors': page_obj.object_list,
        'page_obj': page_obj,
    })


# ---------------------------------------------------------------------------
# Editor Views (Strict Object-Level Isolation)
# ---------------------------------------------------------------------------

@role_required(User.Role.EDITOR, User.Role.ADMIN)
@permission_required('accounts.review_submissions', raise_exception=True)
def editor_submissions(request):
    if _is_admin_user(request.user):
        qs = ManuscriptSubmission.objects.select_related('author', 'assigned_editor').prefetch_related('versions')
    else:
        qs = ManuscriptSubmission.objects.filter(
            assigned_editor=request.user
        ).select_related('author', 'assigned_editor').prefetch_related('versions')
    page_obj = _paginate_queryset(request, qs, 10)
    return render(request, 'dashboard/pages/editor_submissions.html', {
        **_base_context(
            active_page='editor_submissions',
            page_title='Assigned Submissions',
            breadcrumbs=[
                {'label': 'Editor', 'url_name': 'dashboard:editor_home'},
                {'label': 'Assigned Submissions', 'url_name': None},
            ],
        ),
        'submissions': page_obj.object_list,
        'page_obj': page_obj,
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
        'review_form': review_form,
        'can_assign_editor': False,
        'can_review': submission.current_status in (
            ManuscriptSubmission.STATUS_ASSIGNED,
            ManuscriptSubmission.STATUS_UNDER_REVIEW,
            ManuscriptSubmission.STATUS_REVISION_SUBMITTED,
        ),
        'show_internal_notes': True,
        'can_download_files': True,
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
    if _is_admin_user(request.user):
        qs = ManuscriptSubmission.objects.select_related('author', 'assigned_editor').prefetch_related('versions')
    else:
        qs = ManuscriptSubmission.objects.filter(
            author=request.user
        ).select_related('author', 'assigned_editor').prefetch_related('versions')
    page_obj = _paginate_queryset(request, qs, 10)
    return render(request, 'dashboard/pages/my_submissions.html', {
        **_base_context(
            active_page='my_submissions',
            page_title='My Submissions',
            breadcrumbs=[
                {'label': 'Author', 'url_name': 'dashboard:author_home'},
                {'label': 'My Submissions', 'url_name': None},
            ],
        ),
        'submissions': page_obj.object_list,
        'page_obj': page_obj,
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
        'revision_form': revision_form,
        'can_edit_draft': submission.current_status == ManuscriptSubmission.STATUS_DRAFT,
        'can_submit_revision': submission.current_status == ManuscriptSubmission.STATUS_REVISION_REQUIRED,
        'can_assign_editor': False,
        'can_review': False,
        'show_internal_notes': False,
        'can_download_files': True,
    })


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
            page_title='Notifikasi',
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
