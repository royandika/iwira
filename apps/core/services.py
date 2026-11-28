from apps.core.models import ActivityLog


def record_activity(actor, action, target_type='', target_label='', description=''):
    """Mencatat jejak aktivitas dashboard ke model ActivityLog."""
    return ActivityLog.objects.create(
        actor=actor if getattr(actor, 'is_authenticated', False) else None,
        action=action,
        target_type=target_type,
        target_label=target_label,
        description=description,
    )
