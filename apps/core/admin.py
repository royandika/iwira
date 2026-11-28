from django.contrib import admin

from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'actor', 'action', 'target_type', 'target_label')
    list_filter = ('action', 'target_type', 'created_at')
    search_fields = ('actor__email', 'action', 'target_label', 'description')
    readonly_fields = ('actor', 'action', 'target_type', 'target_label', 'description', 'created_at')
