from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver

from .models import User, UserProfile
from .permissions import ensure_role_groups, sync_user_role_group


@receiver(post_save, sender=User)
def handle_user_post_save(sender, instance, created, raw=False, **kwargs):
    if raw:
        return
    if created:
        UserProfile.objects.get_or_create(user=instance)
    sync_user_role_group(instance)


@receiver(post_migrate)
def handle_post_migrate(sender, **kwargs):
    if sender.name in ('apps.accounts', 'django.contrib.auth'):
        ensure_role_groups()
