from django.contrib import admin

from .models import ActivityLog, PublicPageContentStore


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'actor', 'action', 'target_type', 'target_label')
    list_filter = ('action', 'target_type', 'created_at')
    search_fields = ('actor__email', 'action', 'target_label', 'description')
    readonly_fields = ('actor', 'action', 'target_type', 'target_label', 'description', 'created_at')


@admin.register(PublicPageContentStore)
class PublicPageContentStoreAdmin(admin.ModelAdmin):
    list_display = ('key', 'updated_at')
    search_fields = ('key',)
    readonly_fields = ('updated_at',)
