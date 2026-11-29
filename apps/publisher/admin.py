from django.contrib import admin

from .models import PublisherProfile


@admin.register(PublisherProfile)
class PublisherProfileAdmin(admin.ModelAdmin):
    list_display = ('imprint_name', 'legal_name', 'email', 'city', 'is_active', 'updated_at')
    list_filter = ('is_active',)
