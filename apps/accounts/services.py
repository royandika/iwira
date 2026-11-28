from django.core.exceptions import PermissionDenied
from django.db import transaction

from .models import User
from .permissions import sync_user_role_group


def _assert_can_manage_users(actor):
    if actor is None or not actor.is_authenticated:
        raise PermissionDenied('Autentikasi diperlukan.')
    if not (actor.is_superuser or (actor.role == User.Role.ADMIN and actor.has_perm('accounts.manage_users'))):
        raise PermissionDenied('Hanya Admin yang berwenang mengelola role atau membuat akun istimewa.')


@transaction.atomic
def create_privileged_user(actor, *, email, password, role, first_name='', last_name='', phone=''):
    """Membuat akun ADMIN atau PUBLISHER hanya oleh Admin yang berwenang."""
    _assert_can_manage_users(actor)
    if role not in User.Role.values:
        raise ValueError(f'Role tidak valid: {role}')

    is_staff = role == User.Role.ADMIN
    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        role=role,
        is_staff=is_staff,
        is_superuser=False,
        email_verified=True,
    )
    sync_user_role_group(user)
    return user


@transaction.atomic
def assign_user_role(actor, target_user, new_role):
    """Mengubah role user secara aman oleh Admin yang memiliki izin manage_users."""
    _assert_can_manage_users(actor)
    if new_role not in User.Role.values:
        raise ValueError(f'Role tidak valid: {new_role}')

    target_user.role = new_role
    if not target_user.is_superuser:
        target_user.is_staff = new_role == User.Role.ADMIN
    target_user.save(update_fields=['role', 'is_staff', 'updated_at'])
    sync_user_role_group(target_user)
    return target_user


def set_email_verified(actor, target_user, verified=True):
    """Mengubah status verifikasi email hanya melalui proses sistem atau Admin."""
    _assert_can_manage_users(actor)
    target_user.email_verified = bool(verified)
    target_user.save(update_fields=['email_verified', 'updated_at'])
    return target_user
