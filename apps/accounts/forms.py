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
        label='Nama Belakang',
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Nama belakang',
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
    """Form pembaruan data dasar user tanpa mengekspos role maupun status verifikasi."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'phone', 'avatar')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'last_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'phone': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
        }


class UserProfileForm(forms.ModelForm):
    """Form informasi tambahan Author/Editor."""

    class Meta:
        model = UserProfile
        fields = ('affiliation', 'expertise', 'orcid_id', 'bio', 'address')
        widgets = {
            'affiliation': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'expertise': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'orcid_id': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'bio': forms.Textarea(attrs={
                'rows': 3,
                'class': 'w-full rounded-lg border border-gray-300 bg-transparent px-4 py-2.5 text-sm text-gray-800 shadow-theme-xs outline-hidden focus:border-brand-300 dark:border-gray-700 dark:bg-gray-900 dark:text-white/90',
            }),
            'address': forms.Textarea(attrs={
                'rows': 2,
                'class': 'w-full rounded-lg border border-gray-300 bg-transparent px-4 py-2.5 text-sm text-gray-800 shadow-theme-xs outline-hidden focus:border-brand-300 dark:border-gray-700 dark:bg-gray-900 dark:text-white/90',
            }),
        }
