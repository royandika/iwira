from django.contrib import admin

from .models import (
    EditorAssignment,
    EditorialReview,
    ManuscriptSubmission,
    ManuscriptVersion,
    SubmissionHistory,
)


@admin.register(ManuscriptSubmission)
class ManuscriptSubmissionAdmin(admin.ModelAdmin):
    list_display = ('submission_code', 'title', 'author', 'assigned_editor', 'category', 'current_status', 'created_at')
    list_filter = ('current_status', 'category', 'service_package')
    search_fields = ('submission_code', 'title', 'subtitle', 'keywords', 'author__email')

    def has_delete_permission(self, request, obj=None):
        """Preserve submissions and audit history once beyond DRAFT stage."""
        if obj is not None and obj.current_status != ManuscriptSubmission.STATUS_DRAFT:
            return False
        return super().has_delete_permission(request, obj=obj)


@admin.register(ManuscriptVersion)
class ManuscriptVersionAdmin(admin.ModelAdmin):
    list_display = ('submission', 'version_number', 'original_filename', 'uploaded_by', 'uploaded_at')

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EditorAssignment)
class EditorAssignmentAdmin(admin.ModelAdmin):
    list_display = ('submission', 'editor', 'assigned_by', 'status', 'assigned_at', 'accepted_at')
    list_filter = ('status',)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EditorialReview)
class EditorialReviewAdmin(admin.ModelAdmin):
    list_display = ('submission', 'reviewer', 'decision', 'created_at')
    list_filter = ('decision', 'created_at')
    search_fields = ('submission__submission_code', 'submission__title', 'reviewer__email', 'review_note')

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SubmissionHistory)
class SubmissionHistoryAdmin(admin.ModelAdmin):
    list_display = ('submission', 'old_status', 'new_status', 'changed_by', 'created_at')
    list_filter = ('new_status',)

    def has_delete_permission(self, request, obj=None):
        return False
