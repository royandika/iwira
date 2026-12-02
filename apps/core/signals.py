"""Core database connection tuning and safe post-commit media cleanup signals."""

import logging

from django.apps import apps
from django.db import transaction
from django.db.backends.signals import connection_created
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)

_MANAGED_PUBLIC_MEDIA_FIELDS = (
    ('accounts', 'User', 'avatar'),
    ('catalog', 'Book', 'cover'),
    ('catalog', 'Publication', 'cover'),
    ('content', 'Article', 'cover_image'),
)


@receiver(connection_created)
def configure_sqlite_pragmas(sender, connection, **kwargs):
    """Enable WAL mode and foreign key enforcement on file-backed SQLite connections."""
    if connection.vendor != 'sqlite':
        return
    db_name = str(connection.settings_dict.get('NAME') or '')
    if not db_name or db_name == ':memory:' or db_name.startswith('file::memory:'):
        return
    with connection.cursor() as cursor:
        cursor.execute('PRAGMA foreign_keys = ON;')
        cursor.execute('PRAGMA journal_mode = WAL;')
        cursor.execute('PRAGMA synchronous = NORMAL;')


def _schedule_orphan_media_cleanup(model_cls, field_name, storage, file_name):
    if not file_name:
        return

    def _cleanup():
        try:
            if not model_cls.objects.filter(**{field_name: file_name}).exists():
                storage.delete(file_name)
        except Exception:  # pragma: no cover - defensive guard for external storage errors
            logger.exception('Gagal membersihkan berkas media yatim: %s', file_name)

    transaction.on_commit(_cleanup)


def register_public_media_cleanup_signals():
    """Attach pre_save/post_delete cleanup handlers for public ImageFields (never private manuscripts)."""
    for app_label, model_name, field_name in _MANAGED_PUBLIC_MEDIA_FIELDS:
        model_cls = apps.get_model(app_label, model_name)

        def _make_pre_save(cls, fname):
            def _on_pre_save(sender, instance, raw=False, **kwargs):
                if raw or not instance.pk:
                    return
                old_name = (
                    cls.objects.filter(pk=instance.pk)
                    .values_list(fname, flat=True)
                    .first()
                )
                new_field = getattr(instance, fname, None)
                new_name = getattr(new_field, 'name', '') or ''
                if old_name and old_name != new_name:
                    storage = getattr(new_field, 'storage', None) or cls._meta.get_field(fname).storage
                    _schedule_orphan_media_cleanup(cls, fname, storage, old_name)

            return _on_pre_save

        def _make_post_delete(cls, fname):
            def _on_post_delete(sender, instance, **kwargs):
                old_field = getattr(instance, fname, None)
                old_name = getattr(old_field, 'name', '') or ''
                if old_name:
                    storage = getattr(old_field, 'storage', None) or cls._meta.get_field(fname).storage
                    _schedule_orphan_media_cleanup(cls, fname, storage, old_name)

            return _on_post_delete

        pre_save.connect(
            _make_pre_save(model_cls, field_name),
            sender=model_cls,
            dispatch_uid=f'core_media_pre_save_{app_label}_{model_name}_{field_name}',
            weak=False,
        )
        post_delete.connect(
            _make_post_delete(model_cls, field_name),
            sender=model_cls,
            dispatch_uid=f'core_media_post_delete_{app_label}_{model_name}_{field_name}',
            weak=False,
        )
