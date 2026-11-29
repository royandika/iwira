from django.db import OperationalError, ProgrammingError
from django.urls import reverse

from apps.accounts.models import User
from apps.accounts.permissions import get_dashboard_url_for_user
from apps.communication.models import Notification

from .navigation import get_other_sidebar_items_for_user, get_sidebar_groups_for_user


def _notification_tone(notif_type):
    if notif_type in (Notification.TYPE_REVISION_REQUIRED, Notification.TYPE_EDITOR_ASSIGNED):
        return 'warning'
    if notif_type in (Notification.TYPE_NEW_MESSAGE, Notification.TYPE_ASSIGNMENT_RESPONSE):
        return 'brand'
    return 'success'


def _build_notifications_for_user(user):
    """Build real Notification list & unread counter for the TailAdmin header notification bell."""
    items = []
    unread_count = 0
    try:
        unread_count = Notification.objects.filter(recipient=user, is_read=False).count()
        recent = (
            Notification.objects.filter(recipient=user)
            .select_related('related_submission')[:6]
        )
        for notif in recent:
            items.append({
                'id': notif.id,
                'title': notif.title,
                'subtitle': notif.message[:110],
                'url': reverse('dashboard:notification_open', kwargs={'pk': notif.pk}),
                'url_name': 'dashboard:notifications',
                'is_read': notif.is_read,
                'tone': _notification_tone(notif.notification_type),
                'created_at': notif.created_at,
            })
    except (OperationalError, ProgrammingError):
        items = []
        unread_count = 0

    return items, unread_count


def dashboard_shell(request):
    """Inject role-based sidebar groups, real notifications, and shell metadata."""
    user = getattr(request, 'user', None)
    if not getattr(user, 'is_authenticated', False):
        return {}

    notifications, unread_count = _build_notifications_for_user(user)
    return {
        'dashboard_sidebar_groups': get_sidebar_groups_for_user(user),
        'dashboard_other_items': get_other_sidebar_items_for_user(user),
        'dashboard_notifications': notifications,
        'dashboard_unread_count': unread_count,
        'dashboard_home_url': get_dashboard_url_for_user(user),
    }
