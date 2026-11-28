from django.conf import settings
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models


class UserManager(BaseUserManager):
    """Custom manager using email as the unique login identifier."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError('Alamat email wajib diisi.')
        email = self.normalize_email(email).lower()
        username = extra_fields.get('username')
        if username is not None:
            username = username.strip() or None
        extra_fields['username'] = username

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault('role', User.Role.AUTHOR)
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        extra_fields.setdefault('email_verified', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields['role'] = User.Role.ADMIN
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('email_verified', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser harus memiliki is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser harus memiliki is_superuser=True.')

        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User Model Penerbit Iwira dengan email sebagai USERNAME_FIELD."""

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        PUBLISHER = 'PUBLISHER', 'Penerbit'
        EDITOR = 'EDITOR', 'Editor'
        AUTHOR = 'AUTHOR', 'Author'

    username = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
        help_text='Opsional. Username unik jika diperlukan.',
    )
    email = models.EmailField('Alamat Email', unique=True)
    phone = models.CharField('Nomor Telepon/WhatsApp', max_length=30, blank=True)
    avatar = models.ImageField('Foto Profil', upload_to='avatars/%Y/%m/', blank=True, null=True)
    role = models.CharField(
        'Peran',
        max_length=20,
        choices=Role.choices,
        default=Role.AUTHOR,
        db_index=True,
    )
    email_verified = models.BooleanField('Email Terverifikasi', default=False)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        verbose_name = 'Pengguna'
        verbose_name_plural = 'Pengguna'
        ordering = ['-date_joined']
        permissions = [
            ('manage_users', 'Dapat mengelola seluruh akun pengguna dan role'),
            ('manage_publisher_data', 'Dapat mengelola data penerbit, layanan, dan panduan'),
            ('assign_editors', 'Dapat menunjuk editor untuk proses naskah'),
            ('review_submissions', 'Dapat memproses dan mereview draf naskah'),
            ('submit_manuscript', 'Dapat mengajukan draf naskah buku'),
        ]

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.username is not None and self.username.strip() == '':
            self.username = None
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        full_name = self.get_full_name().strip()
        return full_name or self.username or self.email

    def __str__(self):
        return f'{self.email} ({self.get_role_display()})'


class UserProfile(models.Model):
    """Informasi tambahan khusus profil Author/Editor tanpa menduplikasi kolom User."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    affiliation = models.CharField('Afiliasi / Institusi', max_length=255, blank=True)
    expertise = models.CharField('Bidang Keahlian', max_length=255, blank=True)
    bio = models.TextField('Biografi Singkat', blank=True)
    orcid_id = models.CharField('ORCID / ID Peneliti', max_length=50, blank=True)
    address = models.TextField('Alamat Lengkap', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Profil Pengguna'
        verbose_name_plural = 'Profil Pengguna'

    def __str__(self):
        return f'Profil: {self.user.email}'
