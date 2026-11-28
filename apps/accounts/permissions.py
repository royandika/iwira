from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from .models import User

ROLE_PERMISSIONS = {
    User.Role.ADMIN: [
        'accounts.add_user',
        'accounts.change_user',
        'accounts.delete_user',
        'accounts.view_user',
        'accounts.manage_users',
        'accounts.manage_publisher_data',
        'accounts.assign_editors',
        'accounts.review_submissions',
        'accounts.submit_manuscript',
        'accounts.view_userprofile',
        'accounts.change_userprofile',
        'auth.view_group',
        'auth.change_group',
    ],
    User.Role.PUBLISHER: [
        'accounts.view_user',
        'accounts.view_userprofile',
        'accounts.manage_publisher_data',
        'accounts.assign_editors',
        'accounts.submit_manuscript',
    ],
    User.Role.EDITOR: [
        'accounts.view_userprofile',
        'accounts.review_submissions',
    ],
    User.Role.AUTHOR: [
        'accounts.submit_manuscript',
    ],
}


def _resolve_permissions(perm_codes):
    perms = []
    for code in perm_codes:
        app_label, codename = code.split('.', 1)
        perm = Permission.objects.filter(
            content_type__app_label=app_label,
            codename=codename,
        ).first()
        if perm is not None:
            perms.append(perm)
    return perms


def ensure_role_groups():
    """Membuat dan menyinkronkan Django Groups beserta Permissions per role."""
    groups = {}
    for role_value, _ in User.Role.choices:
        group, _ = Group.objects.get_or_create(name=role_value)
        perms = _resolve_permissions(ROLE_PERMISSIONS.get(role_value, []))
        group.permissions.set(perms)
        groups[role_value] = group
    return groups


def sync_user_role_group(user):
    """Menyelaraskan keanggotaan Group Django milik user dengan field user.role."""
    if not user.pk:
        return
    groups = ensure_role_groups()
    target_group = groups.get(user.role)
    if target_group is not None:
        user.groups.set([target_group])


def role_required(*allowed_roles):
    """Decorator view yang memvalidasi autentikasi sekaligus peran pengguna."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if request.user.is_superuser or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied('Anda tidak memiliki izin untuk mengakses halaman ini.')

        return _wrapped

    return decorator


def get_dashboard_url_for_user(user):
    """Mengembalikan URL dashboard sesuai peran pengguna."""
    if user.is_superuser or user.role == User.Role.ADMIN:
        return reverse('dashboard:admin_home')
    if user.role == User.Role.PUBLISHER:
        return reverse('dashboard:publisher_home')
    if user.role == User.Role.EDITOR:
        return reverse('dashboard:editor_home')
    return reverse('dashboard:author_home')
