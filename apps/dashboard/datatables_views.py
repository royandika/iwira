"""Server-side DataTables JSON endpoints for all dashboard tables."""

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import permission_required
from django.db.models import Count
from django.middleware.csrf import get_token
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.accounts.permissions import role_required
from apps.catalog.models import Book, BookCategory, Publication
from apps.communication.models import ContactMessage
from apps.content.models import Article
from apps.core.models import ActivityLog
from apps.public.data import AUTHORS
from apps.submission.models import ManuscriptSubmission

from .datatables import queryset_datatable_response, sequence_datatable_response
from .page_editor import list_editable_pages

User = get_user_model()


def _is_admin_user(user):
    return user.is_superuser or user.role == User.Role.ADMIN


def _badge(label, tone='brand'):
    tone_classes = {
        'brand': 'bg-brand-50 text-brand-600 dark:bg-brand-500/15 dark:text-brand-400',
        'green': 'bg-green-50 text-green-600 dark:bg-green-500/15 dark:text-green-500',
        'amber': 'bg-amber-50 text-amber-600 dark:bg-amber-500/15 dark:text-orange-400',
        'red': 'bg-red-50 text-red-600 dark:bg-red-500/15 dark:text-red-500',
        'gray': 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400',
        'purple': 'bg-purple-50 text-purple-600 dark:bg-purple-500/15 dark:text-purple-400',
    }
    cls = tone_classes.get(tone, tone_classes['brand'])
    return format_html(
        '<span class="inline-flex rounded-lg px-2.5 py-0.5 text-xs font-medium {0}">{1}</span>',
        cls,
        label,
    )


def _format_dt(dt):
    if not dt:
        return '-'
    return timezone.localtime(dt).strftime('%d %b %Y %H:%M')


@never_cache
@require_GET
@role_required(User.Role.ADMIN)
@permission_required('accounts.manage_users', raise_exception=True)
def dt_users(request):
    csrf_token = get_token(request)
    role_filter = (request.GET.get('role') or '').strip()
    qs = User.objects.order_by('-date_joined')
    if role_filter in User.Role.values:
        qs = qs.filter(role=role_filter)

    def _render_row(u):
        you_badge = (
            mark_safe(
                ' <span class="inline-flex rounded-md bg-brand-50 px-1.5 py-0.5 text-[11px] font-medium '
                'text-brand-600 dark:bg-brand-500/15 dark:text-brand-400">You</span>'
            )
            if u.pk == request.user.pk
            else ''
        )
        super_badge = (
            mark_safe(
                ' <span class="inline-flex rounded-md bg-purple-50 px-1.5 py-0.5 text-[11px] font-medium '
                'text-purple-600 dark:bg-purple-500/15 dark:text-purple-400">Superuser</span>'
            )
            if u.is_superuser
            else ''
        )
        email_cell = format_html(
            '<div class="flex flex-wrap items-center gap-2 font-medium text-gray-800 dark:text-white/90">'
            '<span>{0}</span>{1}{2}</div>',
            u.email,
            you_badge,
            super_badge,
        )

        verif_cell = _badge('Verified', 'green') if u.email_verified else _badge('Pending', 'amber')
        status_cell = _badge('Active', 'green') if u.is_active else _badge('Inactive', 'red')

        edit_btn = (
            format_html(
                '<a href="{0}" class="inline-flex items-center rounded-lg border border-gray-200 px-2.5 py-1.5 '
                'text-xs font-medium text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 '
                'dark:hover:bg-gray-800">Edit</a>',
                reverse('dashboard:user_edit', kwargs={'pk': u.pk}),
            )
            if (not u.is_superuser or request.user.is_superuser)
            else ''
        )

        delete_form = ''
        if u.pk != request.user.pk and (not u.is_superuser or request.user.is_superuser):
            delete_form = format_html(
                '<form method="post" action="{0}" class="inline" data-swal-confirm="delete" '
                'data-swal-title="Confirm Delete User" '
                'data-swal-text="Are you sure you want to delete account {1}? This action cannot be undone.">'
                '<input type="hidden" name="csrfmiddlewaretoken" value="{2}">'
                '<button type="submit" class="inline-flex cursor-pointer items-center rounded-lg border '
                'border-red-200 px-2.5 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50 '
                'dark:border-red-800 dark:text-red-400 dark:hover:bg-red-500/10">Delete</button>'
                '</form>',
                reverse('dashboard:user_delete', kwargs={'pk': u.pk}),
                u.email,
                csrf_token,
            )

        actions_cell = (
            format_html('<div class="flex items-center justify-end gap-2">{0}{1}</div>', edit_btn, delete_form)
            if (edit_btn or delete_form)
            else mark_safe('<div class="text-end text-xs text-gray-400">Protected</div>')
        )

        return [
            email_cell,
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', u.get_full_name() or '-'),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', u.phone or '-'),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', u.get_role_display()),
            verif_cell,
            status_cell,
            actions_cell,
        ]

    return queryset_datatable_response(
        request,
        qs,
        search_fields=('email', 'first_name', 'last_name', 'phone', 'role'),
        order_fields=('email', ('first_name', 'last_name'), 'phone', 'role', 'email_verified', 'is_active', None),
        row_renderer=_render_row,
    )


@never_cache
@require_GET
@role_required(User.Role.ADMIN)
@permission_required('accounts.manage_users', raise_exception=True)
def dt_activity_logs(request):
    variant = (request.GET.get('variant') or '').strip()
    qs = ActivityLog.objects.select_related('actor').all()

    if variant == 'compact':
        return queryset_datatable_response(
            request,
            qs,
            search_fields=('action', 'actor__email', 'target_label'),
            order_fields=('action', 'actor__email', 'target_label'),
            row_renderer=lambda log: [
                format_html('<span class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</span>', log.action),
                format_html(
                    '<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>',
                    log.actor.email if log.actor else 'System',
                ),
                format_html('<span class="text-sm text-gray-500 dark:text-gray-400">{0}</span>', log.target_label or '-'),
            ],
        )

    return queryset_datatable_response(
        request,
        qs,
        search_fields=('action', 'actor__email', 'target_label', 'description'),
        order_fields=('created_at', 'actor__email', 'action', 'target_label', 'description'),
        row_renderer=lambda log: [
            format_html('<span class="text-xs text-gray-500 dark:text-gray-400">{0}</span>', _format_dt(log.created_at)),
            format_html(
                '<span class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</span>',
                log.actor.email if log.actor else 'System',
            ),
            _badge(log.action, 'brand'),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', log.target_label or '-'),
            format_html('<span class="text-sm text-gray-500 dark:text-gray-400">{0}</span>', log.description or '-'),
        ],
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.manage_publisher_data', raise_exception=True)
def dt_books(request):
    csrf_token = get_token(request)
    status_filter = (request.GET.get('status') or '').strip()
    valid_pub_statuses = {code for code, _ in Publication.STATUS_CHOICES}
    qs = (
        Book.objects.select_related('category', 'source_submission')
        .prefetch_related('publications__catalog_listing', 'book_authors__author')
        .distinct()
    )
    if status_filter in valid_pub_statuses:
        qs = qs.filter(publications__production_status=status_filter)

    default_cover = static('public/images/product-image-1.Dqz5fi0L_KRkj7.avif')

    def _render_row(book):
        pub = book.primary_publication
        cover_file = book.cover or (pub.cover if pub else None)
        cover_url = cover_file.url if cover_file else default_cover
        pages_val = pub.pages if pub and pub.pages else '-'
        book_cell = format_html(
            '<div class="flex items-center gap-3">'
            '<img src="{0}" alt="{1}" class="h-12 w-10 rounded-md object-cover">'
            '<div><p class="text-sm font-medium text-gray-800 dark:text-white/90">{1}</p>'
            '<p class="text-xs text-gray-500 dark:text-gray-400">{2} &bull; {3} hlm</p></div></div>',
            cover_url,
            book.title,
            book.author_display,
            pages_val,
        )
        cat_cell = _badge(book.category.name, 'brand')
        pub_status = pub.production_status if pub else Publication.STATUS_NOT_STARTED
        if pub_status == Publication.STATUS_PUBLISHED:
            pub_badge = _badge('Pub: Published', 'green')
        elif pub_status == Publication.STATUS_READY_TO_PUBLISH:
            pub_badge = _badge('Pub: Ready to Publish', 'brand')
        elif pub_status == Publication.STATUS_IN_PRODUCTION:
            pub_badge = _badge('Prod: In Production', 'amber')
        elif pub_status == Publication.STATUS_ARCHIVED:
            pub_badge = _badge('Pub: Archived', 'gray')
        else:
            pub_badge = _badge('Prod: Not Started', 'gray')

        catalog_listing = getattr(pub, 'catalog_listing', None) if pub else None
        is_public_visible = bool(
            pub_status == Publication.STATUS_PUBLISHED
            and catalog_listing is not None
            and catalog_listing.is_visible
        )
        if catalog_listing is None:
            cat_status_badge = _badge('Catalog: Not Listed', 'gray')
        elif is_public_visible:
            cat_status_badge = _badge('Catalog: Displayed', 'green')
        else:
            cat_status_badge = _badge('Catalog: Hidden', 'amber')

        status_cell = format_html('<div class="flex flex-col items-start gap-1">{0}{1}</div>', pub_badge, cat_status_badge)
        price_val = catalog_listing.price if catalog_listing else None
        price_str = f'Rp {int(price_val)}' if price_val is not None else '-'
        public_btn = (
            format_html(
                '<a href="{0}" target="_blank" class="inline-flex items-center rounded-lg border border-gray-200 '
                'px-2.5 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50 dark:border-gray-700 '
                'dark:text-gray-300 dark:hover:bg-gray-800">Public</a>',
                reverse('public:book_detail', kwargs={'slug': book.slug}),
            )
            if is_public_visible
            else ''
        )
        edit_btn = format_html(
            '<a href="{0}" class="inline-flex items-center rounded-lg border border-gray-200 px-2.5 py-1.5 '
            'text-xs font-medium text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 '
            'dark:hover:bg-gray-800">Edit</a>',
            reverse('dashboard:book_edit', kwargs={'pk': book.pk}),
        )
        delete_form = format_html(
            '<form method="post" action="{0}" class="inline" data-swal-confirm="delete" '
            'data-swal-text="Are you sure you want to delete book {1}?">'
            '<input type="hidden" name="csrfmiddlewaretoken" value="{2}">'
            '<button type="submit" class="inline-flex cursor-pointer items-center rounded-lg border '
            'border-red-200 px-2.5 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50 '
            'dark:border-red-800 dark:text-red-400 dark:hover:bg-red-500/10">Delete</button></form>',
            reverse('dashboard:book_delete', kwargs={'pk': book.pk}),
            book.title,
            csrf_token,
        )
        actions_cell = format_html(
            '<div class="flex items-center justify-end gap-2">{0}{1}{2}</div>',
            public_btn,
            edit_btn,
            delete_form,
        )
        isbn_str = (pub.isbn if pub else None) or 'Belum terbit ISBN'
        return [
            book_cell,
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', isbn_str),
            cat_cell,
            status_cell,
            format_html('<span class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</span>', price_str),
            actions_cell,
        ]

    return queryset_datatable_response(
        request,
        qs,
        search_fields=(
            'title',
            'book_authors__author_name',
            'publications__isbn',
            'category__name',
            'publications__production_status',
        ),
        order_fields=('title', 'publications__isbn', 'category__name', 'publications__production_status', 'created_at', None),
        row_renderer=_render_row,
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.manage_publisher_data', raise_exception=True)
def dt_isbn(request):
    qs = (
        Publication.objects.select_related('book', 'book__category')
        .prefetch_related('book__book_authors__author')
        .exclude(isbn__isnull=True)
        .exclude(isbn='')
        .distinct()
    )
    return queryset_datatable_response(
        request,
        qs,
        search_fields=('isbn', 'e_isbn', 'book__title', 'book__book_authors__author_name'),
        order_fields=('isbn', 'e_isbn', 'book__title', 'publication_year', 'publication_year', 'production_status'),
        row_renderer=lambda p: [
            format_html('<span class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</span>', p.isbn),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', p.e_isbn or '-'),
            format_html('<span class="text-sm text-gray-800 dark:text-white/90">{0}</span>', p.book.title),
            format_html('<span class="text-sm text-gray-500 dark:text-gray-400">{0}</span>', p.book.author_display),
            format_html('<span class="text-sm text-gray-500 dark:text-gray-400">{0}</span>', p.publication_year or '-'),
            _badge(p.get_production_status_display(), 'green' if p.production_status == Publication.STATUS_PUBLISHED else 'amber'),
        ],
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.manage_publisher_data', raise_exception=True)
def dt_categories(request):
    csrf_token = get_token(request)
    qs = BookCategory.objects.annotate(books_count=Count('books')).order_by('display_order', 'name')

    def _render_row(cat):
        status_cell = _badge('Active', 'green') if cat.is_active else _badge('Inactive', 'gray')
        actions_cell = format_html(
            '<div class="flex items-center justify-end gap-2">'
            '<a href="{0}" class="rounded-lg border border-gray-200 px-2.5 py-1 text-xs font-medium '
            'text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-gray-800">Edit</a>'
            '<form method="post" action="{1}" class="inline" data-swal-confirm="delete" '
            'data-swal-text="Are you sure you want to delete category {2}?">'
            '<input type="hidden" name="csrfmiddlewaretoken" value="{3}">'
            '<button type="submit" class="cursor-pointer rounded-lg border border-red-200 px-2.5 py-1 text-xs '
            'font-medium text-red-600 hover:bg-red-50 dark:border-red-800 dark:text-red-400 '
            'dark:hover:bg-red-500/10">Delete</button></form></div>',
            reverse('dashboard:category_edit', kwargs={'pk': cat.pk}),
            reverse('dashboard:category_delete', kwargs={'pk': cat.pk}),
            cat.name,
            csrf_token,
        )
        return [
            format_html('<span class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</span>', cat.name),
            format_html('<span class="text-sm text-gray-500 dark:text-gray-400">{0}</span>', cat.slug),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', cat.books_count),
            status_cell,
            actions_cell,
        ]

    return queryset_datatable_response(
        request,
        qs,
        search_fields=('name', 'slug', 'description'),
        order_fields=('name', 'slug', 'books_count', 'is_active', None),
        row_renderer=_render_row,
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.manage_publisher_data', raise_exception=True)
def dt_articles(request):
    csrf_token = get_token(request)
    qs = Article.objects.select_related('author').all()
    default_img = static('public/images/post-1.BI8NM3Uo_19CKy4.avif')

    def _render_row(article):
        img_url = article.cover_image.url if article.cover_image else default_img
        author_label = article.author_name or (article.author.display_name if article.author_id else '-')
        article_cell = format_html(
            '<div class="flex items-center gap-3">'
            '<img src="{0}" alt="{1}" class="h-11 w-16 rounded-md object-cover">'
            '<div><p class="text-sm font-medium text-gray-800 dark:text-white/90">{1}</p>'
            '<p class="text-xs text-gray-500 dark:text-gray-400">{2}</p></div></div>',
            img_url,
            article.title,
            author_label,
        )
        if article.is_scheduled_future:
            status_cell = _badge('Scheduled', 'amber')
        elif article.is_live:
            status_cell = _badge('Published', 'green')
        else:
            status_cell = _badge('Draft', 'gray')

        schedule_dt = article.scheduled_for or article.published_at
        toggle_label = 'Unpublish' if article.is_published else 'Publish'
        actions_cell = format_html(
            '<div class="flex items-center justify-end gap-2">'
            '<form method="post" action="{0}" class="inline" data-swal-confirm="edit" '
            'data-swal-title="Confirm Publication Status" '
            'data-swal-text="Are you sure you want to change the publication status of this article?">'
            '<input type="hidden" name="csrfmiddlewaretoken" value="{1}">'
            '<button type="submit" class="cursor-pointer rounded-lg border border-gray-200 px-2.5 py-1.5 '
            'text-xs font-medium text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 '
            'dark:hover:bg-gray-800">{2}</button></form>'
            '<a href="{3}" class="rounded-lg border border-gray-200 px-2.5 py-1.5 text-xs font-medium '
            'text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-gray-800">Edit</a>'
            '<form method="post" action="{4}" class="inline" data-swal-confirm="delete" '
            'data-swal-text="Are you sure you want to delete article {5}?">'
            '<input type="hidden" name="csrfmiddlewaretoken" value="{1}">'
            '<button type="submit" class="cursor-pointer rounded-lg border border-red-200 px-2.5 py-1.5 '
            'text-xs font-medium text-red-600 hover:bg-red-50 dark:border-red-800 dark:text-red-400 '
            'dark:hover:bg-red-500/10">Delete</button></form></div>',
            reverse('dashboard:article_toggle_publish', kwargs={'pk': article.pk}),
            csrf_token,
            toggle_label,
            reverse('dashboard:article_edit', kwargs={'pk': article.pk}),
            reverse('dashboard:article_delete', kwargs={'pk': article.pk}),
            article.title,
        )
        return [
            article_cell,
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', article.category),
            status_cell,
            format_html('<span class="text-xs text-gray-500 dark:text-gray-400">{0}</span>', _format_dt(schedule_dt)),
            actions_cell,
        ]

    return queryset_datatable_response(
        request,
        qs,
        search_fields=(
            'title',
            'author_name',
            'author__first_name',
            'author__last_name',
            'author__email',
            'author__username',
            'category',
            'excerpt',
        ),
        order_fields=('title', 'category', 'is_published', 'scheduled_for', None),
        row_renderer=_render_row,
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.manage_publisher_data', raise_exception=True)
def dt_page_contents(request):
    pages = list_editable_pages()
    return sequence_datatable_response(
        request,
        pages,
        search_extractor=lambda item: f"{item['title']} {item['description']} {item['public_path_label']}",
        sort_extractors=[
            lambda item: item['title'].lower(),
            lambda item: item['public_path_label'].lower(),
            lambda item: item['storage_rel_path'].lower(),
            lambda item: item['field_count'],
            None,
        ],
        row_renderer=lambda item: [
            format_html(
                '<p class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</p>'
                '<p class="mt-0.5 text-xs text-gray-500 dark:text-gray-400">{1}</p>',
                item['title'],
                item['description'],
            ),
            format_html(
                '<code class="rounded bg-gray-100 px-2 py-0.5 text-xs text-gray-600 '
                'dark:bg-gray-800 dark:text-gray-300">{0}</code>',
                item['public_path_label'],
            ),
            format_html('<span class="text-xs text-gray-500 dark:text-gray-400">{0}</span>', item['storage_rel_path']),
            _badge(f"{item['field_count']} fields", 'brand'),
            format_html(
                '<div class="flex items-center justify-end gap-2">'
                '<a href="{0}" target="_blank" class="rounded-lg border border-gray-200 px-3 py-1.5 text-xs '
                'font-medium text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 '
                'dark:hover:bg-gray-800">Preview</a>'
                '<a href="{1}" class="rounded-lg bg-brand-500 px-3 py-1.5 text-xs font-medium text-white '
                'hover:bg-brand-600">Edit Content</a></div>',
                reverse(item['public_url_name']),
                reverse('dashboard:page_content_edit', kwargs={'page_slug': item['slug']}),
            ),
        ],
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.manage_publisher_data', raise_exception=True)
def dt_contact_messages(request):
    variant = (request.GET.get('variant') or '').strip()
    csrf_token = get_token(request)
    qs = ContactMessage.objects.all()

    if variant == 'compact':
        return queryset_datatable_response(
            request,
            qs,
            search_fields=('first_name', 'last_name', 'subject', 'status'),
            order_fields=('first_name', 'subject', 'status'),
            row_renderer=lambda c: [
                format_html('<span class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</span>', c.full_name),
                format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', c.subject or 'General Inquiry'),
                _badge(c.get_status_display(), 'brand'),
            ],
        )

    def _render_row(msg):
        msg_preview = msg.message[:107] + '...' if len(msg.message) > 110 else msg.message
        options_html = format_html_join(
            '',
            '<option value="{0}"{1}>{2}</option>',
            (
                (val, ' selected' if msg.status == val else '', label)
                for val, label in ContactMessage.STATUS_CHOICES
            ),
        )

        status_form = format_html(
            '<div class="flex justify-end">'
            '<form method="post" action="{0}" class="inline-flex items-center gap-2" data-swal-confirm="edit" '
            'data-swal-title="Confirm Status Update" '
            'data-swal-text="Are you sure you want to update the status of this inquiry?">'
            '<input type="hidden" name="csrfmiddlewaretoken" value="{1}">'
            '<select name="status" class="h-9 rounded-lg border border-gray-300 bg-white px-2.5 text-xs '
            'text-gray-700 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-300">{2}</select>'
            '<button type="submit" class="rounded-lg bg-brand-500 px-3 py-1.5 text-xs font-medium text-white '
            'hover:bg-brand-600">Save</button></form></div>',
            reverse('dashboard:contact_message_status', kwargs={'pk': msg.pk}),
            csrf_token,
            options_html,
        )
        return [
            format_html('<span class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</span>', msg.full_name),
            format_html(
                '<div class="text-xs text-gray-600 dark:text-gray-300"><p>{0}</p>'
                '<p class="text-gray-400">{1}</p></div>',
                msg.email,
                msg.phone,
            ),
            format_html(
                '<div class="text-sm text-gray-600 dark:text-gray-300">'
                '<p class="font-medium text-gray-800 dark:text-white/90">{0}</p>'
                '<p class="text-xs text-gray-500 dark:text-gray-400">{1}</p></div>',
                msg.subject or 'Konsultasi Umum',
                msg_preview,
            ),
            status_form,
        ]

    return queryset_datatable_response(
        request,
        qs,
        search_fields=('first_name', 'last_name', 'email', 'phone', 'subject', 'message', 'status'),
        order_fields=('first_name', 'email', 'subject', 'status'),
        row_renderer=_render_row,
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.manage_publisher_data', raise_exception=True)
def dt_authors(request):
    return sequence_datatable_response(
        request,
        AUTHORS,
        search_extractor=lambda a: f"{a['name']} {a['affiliation']} {a['specialty']}",
        sort_extractors=[
            lambda a: a['name'].lower(),
            lambda a: a['affiliation'].lower(),
            lambda a: a['specialty'].lower(),
            lambda a: int(a.get('books_count') or 0),
            None,
        ],
        row_renderer=lambda a: [
            format_html(
                '<div class="flex items-center gap-3">'
                '<img src="{0}" alt="{1}" class="size-10 rounded-full object-cover">'
                '<span class="text-sm font-medium text-gray-800 dark:text-white/90">{1}</span></div>',
                static(a['avatar']),
                a['name'],
            ),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', a['affiliation']),
            _badge(a['specialty'], 'brand'),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', a['books_count']),
            format_html(
                '<div class="text-end"><a href="{0}" target="_blank" class="inline-flex items-center '
                'rounded-lg border border-gray-200 px-3 py-1.5 text-xs font-medium text-gray-700 '
                'hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-gray-800">'
                'Public Profile</a></div>',
                reverse('public:author_detail', kwargs={'slug': a['slug']}),
            ),
        ],
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.assign_editors', raise_exception=True)
def dt_editors(request):
    qs = (
        User.objects.filter(role=User.Role.EDITOR)
        .annotate(assigned_total=Count('assigned_submissions'))
        .order_by('first_name', 'email')
    )
    return queryset_datatable_response(
        request,
        qs,
        search_fields=('first_name', 'last_name', 'email'),
        order_fields=(('first_name', 'last_name'), 'email', 'assigned_total', 'is_active'),
        row_renderer=lambda ed: [
            format_html('<span class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</span>', ed.display_name),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', ed.email),
            format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0} Manuscripts</span>', ed.assigned_total),
            format_html('<div class="text-end">{0}</div>', _badge('Active', 'green') if ed.is_active else _badge('Inactive', 'red')),
        ],
    )


@never_cache
@require_GET
@role_required(User.Role.PUBLISHER, User.Role.ADMIN)
@permission_required('accounts.manage_publisher_data', raise_exception=True)
def dt_submissions(request):
    variant = (request.GET.get('variant') or '').strip()
    status_filter = (request.GET.get('status') or '').strip()
    qs = (
        ManuscriptSubmission.objects.select_related('author', 'assigned_editor')
        .annotate(versions_count=Count('versions'))
    )
    valid_statuses = {code for code, _ in ManuscriptSubmission.STATUS_CHOICES}
    if status_filter in valid_statuses:
        qs = qs.filter(current_status=status_filter)

    if variant == 'compact':
        return queryset_datatable_response(
            request,
            qs,
            search_fields=('title', 'author__first_name', 'author__email', 'assigned_editor__first_name', 'current_status'),
            order_fields=('title', 'author__first_name', 'assigned_editor__first_name', 'current_status'),
            row_renderer=lambda sub: [
                format_html(
                    '<a href="{0}" class="text-sm font-medium text-gray-800 hover:text-brand-500 dark:text-white/90">{1}</a>',
                    reverse('dashboard:submission_detail', kwargs={'pk': sub.pk}),
                    sub.title,
                ),
                format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', sub.author.display_name),
                format_html(
                    '<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>',
                    sub.assigned_editor.display_name if sub.assigned_editor else 'Unassigned',
                ),
                format_html('<div class="text-end">{0}</div>', _badge(sub.get_status_display(), 'brand')),
            ],
        )

    return queryset_datatable_response(
        request,
        qs,
        search_fields=(
            'submission_code',
            'title',
            'category',
            'service_package',
            'author__first_name',
            'author__last_name',
            'author__email',
            'assigned_editor__first_name',
            'current_status',
        ),
        order_fields=(
            'submission_code',
            'title',
            'author__first_name',
            'assigned_editor__first_name',
            'versions_count',
            'current_status',
            None,
        ),
        row_renderer=lambda sub: [
            format_html('<span class="text-xs font-semibold text-gray-700 dark:text-gray-300">{0}</span>', sub.submission_code),
            format_html(
                '<p class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</p>'
                '<p class="text-xs text-gray-500 dark:text-gray-400">{1} &bull; {2}</p>',
                sub.title,
                sub.category,
                sub.service_package,
            ),
            format_html('<span class="text-sm text-gray-700 dark:text-gray-300">{0}</span>', sub.author.display_name),
            format_html(
                '<span class="text-sm text-gray-600 dark:text-gray-400">{0}</span>',
                sub.assigned_editor.display_name if sub.assigned_editor else mark_safe('<span class="text-gray-400">Unassigned</span>'),
            ),
            format_html('<span class="text-xs font-medium text-gray-600 dark:text-gray-400">{0} file(s)</span>', sub.versions_count),
            _badge(sub.get_current_status_display(), 'brand'),
            format_html(
                '<div class="text-end"><a href="{0}" class="inline-flex items-center rounded-lg border '
                'border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50 '
                'dark:border-gray-700 dark:text-gray-300 dark:hover:bg-white/[0.04]">Manage</a></div>',
                reverse('dashboard:submission_detail', kwargs={'pk': sub.pk}),
            ),
        ],
    )


@never_cache
@require_GET
@role_required(User.Role.EDITOR, User.Role.ADMIN)
@permission_required('accounts.review_submissions', raise_exception=True)
def dt_editor_submissions(request):
    variant = (request.GET.get('variant') or '').strip()
    qs = ManuscriptSubmission.objects.select_related('author', 'assigned_editor').annotate(versions_count=Count('versions'))
    if not _is_admin_user(request.user):
        qs = qs.filter(assigned_editor=request.user)

    if variant == 'compact':
        return queryset_datatable_response(
            request,
            qs,
            search_fields=('title', 'author__first_name', 'author__email', 'current_status'),
            order_fields=('title', 'author__first_name', 'current_status'),
            row_renderer=lambda sub: [
                format_html(
                    '<a href="{0}" class="text-sm font-medium text-gray-800 hover:text-brand-500 dark:text-white/90">{1}</a>',
                    reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
                    sub.title,
                ),
                format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', sub.author.display_name),
                format_html('<div class="text-end">{0}</div>', _badge(sub.get_status_display(), 'brand')),
            ],
        )

    return queryset_datatable_response(
        request,
        qs,
        search_fields=('submission_code', 'title', 'category', 'author__first_name', 'author__email', 'current_status'),
        order_fields=('submission_code', 'title', 'author__first_name', 'versions_count', 'current_status', None),
        row_renderer=lambda sub: [
            format_html('<span class="text-xs font-semibold text-gray-700 dark:text-gray-300">{0}</span>', sub.submission_code),
            format_html(
                '<p class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</p>'
                '<p class="text-xs text-gray-500 dark:text-gray-400">{1}</p>',
                sub.title,
                sub.category,
            ),
            format_html('<span class="text-sm text-gray-700 dark:text-gray-300">{0}</span>', sub.author.display_name),
            format_html('<span class="text-xs text-gray-600 dark:text-gray-400">{0} file(s)</span>', sub.versions_count),
            _badge(sub.get_current_status_display(), 'brand'),
            format_html(
                '<div class="text-end"><a href="{0}" class="inline-flex items-center rounded-lg bg-brand-500 '
                'px-3 py-1.5 text-xs font-medium text-white hover:bg-brand-600">Open Review</a></div>',
                reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
            ),
        ],
    )


@never_cache
@require_GET
@role_required(User.Role.AUTHOR, User.Role.ADMIN)
@permission_required('accounts.submit_manuscript', raise_exception=True)
def dt_my_submissions(request):
    variant = (request.GET.get('variant') or '').strip()
    qs = ManuscriptSubmission.objects.select_related('author', 'assigned_editor').annotate(versions_count=Count('versions'))
    if not _is_admin_user(request.user):
        qs = qs.filter(author=request.user)

    if variant == 'compact':
        return queryset_datatable_response(
            request,
            qs,
            search_fields=('title', 'category', 'service_package', 'assigned_editor__first_name', 'current_status'),
            order_fields=('title', 'category', 'service_package', 'assigned_editor__first_name', 'current_status'),
            row_renderer=lambda sub: [
                format_html(
                    '<a href="{0}" class="text-sm font-medium text-gray-800 hover:text-brand-500 dark:text-white/90">{1}</a>',
                    reverse('dashboard:my_submission_detail', kwargs={'pk': sub.pk}),
                    sub.title,
                ),
                format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', sub.category),
                format_html('<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>', sub.service_package),
                format_html(
                    '<span class="text-sm text-gray-600 dark:text-gray-300">{0}</span>',
                    sub.assigned_editor.display_name if sub.assigned_editor else 'Pending assignment',
                ),
                format_html('<div class="text-end">{0}</div>', _badge(sub.get_status_display(), 'brand')),
            ],
        )

    def _render_row(sub):
        subtitle_html = (
            format_html('<p class="text-xs text-gray-500 dark:text-gray-400">{0}</p>', sub.subtitle)
            if sub.subtitle
            else ''
        )
        edit_draft_btn = (
            format_html(
                '<a href="{0}" class="rounded-lg border border-brand-300 px-3 py-1.5 text-xs font-medium '
                'text-brand-600 hover:bg-brand-50 dark:border-brand-500/40 dark:text-brand-400">Edit Draft</a>',
                reverse('dashboard:my_submission_edit', kwargs={'pk': sub.pk}),
            )
            if sub.current_status == ManuscriptSubmission.STATUS_DRAFT
            else ''
        )
        details_btn = format_html(
            '<a href="{0}" class="rounded-lg border border-gray-300 px-3 py-1.5 text-xs font-medium '
            'text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 '
            'dark:hover:bg-white/[0.04]">Details</a>',
            reverse('dashboard:my_submission_detail', kwargs={'pk': sub.pk}),
        )
        return [
            format_html('<span class="text-xs font-semibold text-gray-700 dark:text-gray-300">{0}</span>', sub.submission_code),
            format_html('<p class="text-sm font-medium text-gray-800 dark:text-white/90">{0}</p>{1}', sub.title, subtitle_html),
            format_html('<div class="text-xs text-gray-600 dark:text-gray-400"><p>{0}</p><p>{1}</p></div>', sub.category, sub.service_package),
            format_html('<span class="text-xs font-medium text-gray-600 dark:text-gray-400">{0} version(s)</span>', sub.versions_count),
            _badge(sub.get_current_status_display(), 'brand'),
            format_html('<span class="text-xs text-gray-500 dark:text-gray-400">{0}</span>', _format_dt(sub.updated_at)),
            format_html('<div class="flex items-center justify-end gap-2">{0}{1}</div>', edit_draft_btn, details_btn),
        ]

    return queryset_datatable_response(
        request,
        qs,
        search_fields=('submission_code', 'title', 'subtitle', 'category', 'service_package', 'current_status'),
        order_fields=('submission_code', 'title', 'category', 'versions_count', 'current_status', 'updated_at', None),
        row_renderer=_render_row,
    )
