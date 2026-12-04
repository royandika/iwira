from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm

from .models import User, UserProfile


class CustomUserChangeForm(UserChangeForm):
    """Ensure nullable optional username does not crash UsernameField.to_python when left blank."""

    username = forms.CharField(
        max_length=150,
        required=False,
        empty_value=None,
        help_text='Opsional. Username unik jika diperlukan.',
    )


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profil Tambahan'


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = CustomUserChangeForm
    inlines = (UserProfileInline,)
    list_display = ('email', 'first_name', 'last_name', 'role', 'email_verified', 'is_active', 'is_staff')
    list_filter = ('role', 'email_verified', 'is_active', 'is_staff', 'is_superuser')
    search_fields = ('email', 'first_name', 'last_name', 'username', 'phone')
    ordering = ('-date_joined',)

    def get_inline_instances(self, request, obj=None):
        """Tampilkan UserProfileInline hanya saat edit user agar tidak bentrok dengan signal post_save."""
        if obj is None:
            return []
        return super().get_inline_instances(request, obj)

    def save_formset(self, request, form, formset, change):
        if formset.model is UserProfile:
            instances = formset.save(commit=False)
            for instance in instances:
                existing = UserProfile.objects.filter(user=form.instance).first()
                if existing and not instance.pk:
                    instance.pk = existing.pk
                instance.user = form.instance
                instance.save()
            formset.save_m2m()
            return
        super().save_formset(request, form, formset, change)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Informasi Pribadi', {'fields': ('first_name', 'last_name', 'username', 'phone', 'avatar')}),
        ('Peran & Verifikasi', {'fields': ('role', 'email_verified')}),
        ('Hak Akses', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Tanggal Penting', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': ('email', 'first_name', 'last_name', 'role', 'password1', 'password2'),
            },
        ),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'front_title', 'back_title', 'last_education', 'affiliation', 'expertise', 'updated_at')
    list_filter = ('last_education',)
    search_fields = ('user__email', 'front_title', 'back_title', 'affiliation', 'expertise', 'orcid_id')
