from django.core.management.base import BaseCommand

from apps.accounts.models import User
from apps.accounts.permissions import ensure_role_groups, sync_user_role_group


class Command(BaseCommand):
    help = 'Membuat/menyelaraskan Django Groups dan Permissions untuk seluruh role Penerbit Iwira.'

    def handle(self, *args, **options):
        groups = ensure_role_groups()
        for user in User.objects.all():
            sync_user_role_group(user)
        self.stdout.write(
            self.style.SUCCESS(
                f'Berhasil menyinkronkan {len(groups)} role group: {", ".join(groups.keys())}'
            )
        )
