from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError

from .models import UserProfile

User = get_user_model()

TAILADMIN_INPUT_CLASS = (
    'h-11 w-full rounded-lg border border-gray-300 bg-transparent px-4 py-2.5 text-sm '
    'text-gray-800 shadow-theme-xs placeholder:text-gray-400 focus:border-brand-300 '
    'focus:ring-3 focus:ring-brand-500/10 focus:outline-hidden dark:border-gray-700 '
    'dark:bg-gray-900 dark:text-white/90 dark:placeholder:text-white/30 dark:focus:border-brand-800'
)

TAILADMIN_PASSWORD_CLASS = (
    'h-11 w-full rounded-lg border border-gray-300 bg-transparent py-2.5 ps-4 pe-11 text-sm '
    'text-gray-800 shadow-theme-xs placeholder:text-gray-400 focus:border-brand-300 '
    'focus:ring-3 focus:ring-brand-500/10 focus:outline-hidden dark:border-gray-700 '
    'dark:bg-gray-900 dark:text-white/90 dark:placeholder:text-white/30 dark:focus:border-brand-800'
)


class TailAdminAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'nama@email.com',
            'autocomplete': 'email',
        }),
    )
    password = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_PASSWORD_CLASS,
            'placeholder': 'Masukkan password Anda',
            'autocomplete': 'current-password',
            ':type': "showPassword ? 'text' : 'password'",
        }),
    )
    remember_me = forms.BooleanField(
        required=False,
        label='Ingat saya',
        widget=forms.CheckboxInput(attrs={
            'id': 'keep-logged-in',
            'class': 'sr-only',
            '@change': 'checkboxToggle = !checkboxToggle',
        }),
    )

    error_messages = {
        'invalid_login': 'Email atau password yang Anda masukkan tidak sesuai.',
        'inactive': 'Akun Anda belum aktif.',
        'unverified': 'Email Anda belum diverifikasi. Silakan periksa kotak masuk email Anda atau kirim ulang tautan verifikasi.',
    }

    def clean(self):
        email = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')

        if email is not None and password:
            normalized_email = email.strip().lower()
            self.user_cache = authenticate(
                self.request,
                username=normalized_email,
                password=password,
            )
            if self.user_cache is None:
                candidate = User.objects.filter(email__iexact=normalized_email).first()
                if candidate is not None and candidate.check_password(password):
                    self.confirm_login_allowed(candidate)
                raise self.get_invalid_login_error()
            self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data

    def confirm_login_allowed(self, user):
        if not user.is_active:
            if not user.email_verified:
                raise ValidationError(
                    self.error_messages['unverified'],
                    code='unverified',
                )
            raise ValidationError(
                self.error_messages['inactive'],
                code='inactive',
            )
        if not user.email_verified:
            raise ValidationError(
                self.error_messages['unverified'],
                code='unverified',
            )


class TailAdminRegisterForm(UserCreationForm):
    first_name = forms.CharField(
        label='Nama Depan',
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Nama depan',
        }),
    )
    last_name = forms.CharField(
        label='Nama Belakang (Opsional)',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Nama belakang (opsional)',
        }),
    )
    email = forms.EmailField(
        label='Email',
        required=True,
        widget=forms.EmailInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'nama@email.com',
            'autocomplete': 'email',
        }),
    )
    phone = forms.CharField(
        label='Nomor Telepon / WhatsApp',
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': '08xxxxxxxxxx',
        }),
    )
    password1 = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_PASSWORD_CLASS,
            'placeholder': 'Masukkan password',
            'autocomplete': 'new-password',
            ':type': "showPassword ? 'text' : 'password'",
        }),
    )
    password2 = forms.CharField(
        label='Konfirmasi Password',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_PASSWORD_CLASS,
            'placeholder': 'Ulangi password',
            'autocomplete': 'new-password',
            ':type': "showConfirmPassword ? 'text' : 'password'",
        }),
    )
    agree_terms = forms.BooleanField(
        required=True,
        label='Saya menyetujui Syarat & Ketentuan serta Kebijakan Privasi Penerbit Iwira.',
        error_messages={
            'required': 'Anda harus menyetujui ketentuan penggunaan untuk mendaftar.',
        },
        widget=forms.CheckboxInput(attrs={
            'id': 'terms-conditions',
            'class': 'sr-only',
            '@change': 'checkboxToggle = !checkboxToggle',
        }),
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('Email ini sudah terdaftar. Silakan masuk atau gunakan email lain.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        # Keamanan: pendaftaran mandiri selalu menjadi AUTHOR, belum aktif & belum terverifikasi
        user.role = User.Role.AUTHOR
        user.is_active = False
        user.email_verified = False
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class ResendVerificationForm(forms.Form):
    email = forms.EmailField(
        label='Email Terdaftar',
        required=True,
        widget=forms.EmailInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'nama@email.com',
            'autocomplete': 'email',
        }),
    )


class TailAdminPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(
        label='Email',
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'nama@email.com',
            'autocomplete': 'email',
        }),
    )


class TailAdminSetPasswordForm(SetPasswordForm):
    new_password1 = forms.CharField(
        label='Password Baru',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_PASSWORD_CLASS,
            'placeholder': 'Masukkan password baru',
            'autocomplete': 'new-password',
            ':type': "showPassword ? 'text' : 'password'",
        }),
    )
    new_password2 = forms.CharField(
        label='Konfirmasi Password Baru',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_PASSWORD_CLASS,
            'placeholder': 'Ulangi password baru',
            'autocomplete': 'new-password',
            ':type': "showConfirmPassword ? 'text' : 'password'",
        }),
    )


class TailAdminPasswordChangeForm(PasswordChangeForm):
    old_password = forms.CharField(
        label='Password Saat Ini',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Masukkan password saat ini',
            'autocomplete': 'current-password',
        }),
    )
    new_password1 = forms.CharField(
        label='Password Baru',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Masukkan password baru',
            'autocomplete': 'new-password',
        }),
    )
    new_password2 = forms.CharField(
        label='Konfirmasi Password Baru',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Ulangi password baru',
            'autocomplete': 'new-password',
        }),
    )


class ProfileUpdateForm(forms.ModelForm):
    """Form pembaruan data akun dasar user tanpa mengekspos role maupun status verifikasi."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'avatar')
        labels = {
            'first_name': 'Nama Depan',
            'last_name': 'Nama Belakang (Opsional)',
            'email': 'Email',
            'phone': 'HP / WA',
            'avatar': 'Foto Profil',
        }
        widgets = {
            'first_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama depan'}),
            'last_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama belakang (opsional)'}),
            'email': forms.EmailInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'readonly': 'readonly'}),
            'phone': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': '08xxxxxxxxxx'}),
            'avatar': forms.ClearableFileInput(attrs={
                'accept': 'image/*',
                'class': 'block w-full rounded-lg border border-gray-300 bg-transparent px-3 py-2 text-sm text-gray-700 file:mr-3 file:rounded-md file:border-0 file:bg-brand-50 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-brand-600 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-300',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = False
        self.fields['email'].disabled = True
        self.fields['email'].required = False
        self.fields['email'].help_text = 'Email digunakan sebagai identitas login akun dan tidak dapat diubah langsung.'
        self.fields['avatar'].required = False
        is_author = bool(self.instance and self.instance.pk and self.instance.role == User.Role.AUTHOR)
        self.fields['phone'].required = is_author


class UserProfileForm(forms.ModelForm):
    """Form kelengkapan data profil Author/Pengguna."""

    class Meta:
        model = UserProfile
        fields = (
            'front_title',
            'back_title',
            'last_education',
            'affiliation',
            'expertise',
            'orcid_id',
            'address',
            'homepage_url',
            'bio',
        )
        labels = {
            'front_title': 'Gelar Depan (Opsional)',
            'back_title': 'Gelar Belakang (Opsional)',
            'last_education': 'Pendidikan Terakhir',
            'affiliation': 'Afiliasi',
            'expertise': 'Bidang Keahlian',
            'orcid_id': 'ORCID / ID Peneliti (Opsional)',
            'address': 'Alamat Lengkap',
            'homepage_url': 'Homepage URL (Opsional)',
            'bio': 'Biografi Singkat (Opsional)',
        }
        help_texts = {
            'affiliation': 'Wajib diisi. Jika tidak memiliki afiliasi institusi, default adalah "mandiri".',
        }
        widgets = {
            'front_title': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: Dr., Prof., Ir.'}),
            'back_title': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: S.T., M.Kom., Ph.D.'}),
            'last_education': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'affiliation': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama institusi atau "mandiri"'}),
            'expertise': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: Sistem Informasi, Sastra Indonesia'}),
            'orcid_id': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: 0000-0002-1825-0097'}),
            'homepage_url': forms.URLInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'https://contoh-situs.ac.id'}),
            'bio': forms.Textarea(attrs={
                'rows': 3,
                'class': 'w-full rounded-lg border border-gray-300 bg-transparent px-4 py-2.5 text-sm text-gray-800 shadow-theme-xs outline-hidden focus:border-brand-300 dark:border-gray-700 dark:bg-gray-900 dark:text-white/90',
            }),
            'address': forms.Textarea(attrs={
                'rows': 2,
                'placeholder': 'Jalan, kelurahan/kecamatan, kota/kabupaten, provinsi, kode pos',
                'class': 'w-full rounded-lg border border-gray-300 bg-transparent px-4 py-2.5 text-sm text-gray-800 shadow-theme-xs outline-hidden focus:border-brand-300 dark:border-gray-700 dark:bg-gray-900 dark:text-white/90',
            }),
        }

    def __init__(self, *args, require_author_fields=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['last_education'].choices = [('', '-- Pilih Pendidikan Terakhir --')] + list(
            UserProfile.EducationLevel.choices
        )
        if not (self.instance and self.instance.pk and (self.instance.affiliation or '').strip()):
            self.initial.setdefault('affiliation', 'mandiri')

        if require_author_fields is None:
            require_author_fields = bool(
                self.instance
                and self.instance.user_id
                and self.instance.user.role == User.Role.AUTHOR
            )

        self.fields['front_title'].required = False
        self.fields['back_title'].required = False
        self.fields['orcid_id'].required = False
        self.fields['homepage_url'].required = False
        self.fields['bio'].required = False
        # Default 'mandiri' ditangani pada clean_affiliation() bila dikosongkan
        self.fields['affiliation'].required = False
        self.fields['last_education'].required = require_author_fields
        self.fields['expertise'].required = require_author_fields
        self.fields['address'].required = require_author_fields

    def clean_affiliation(self):
        value = (self.cleaned_data.get('affiliation') or '').strip()
        return value or 'mandiri'
