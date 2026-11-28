from django.contrib import admin

from .models import (
    ContactMessage,
    Conversation,
    EditorialMessage,
    EmailNotificationLog,
    Message,
    MessageAttachment,
    Notification,
)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone', 'subject', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('first_name', 'last_name', 'email', 'phone', 'subject', 'message')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(EditorialMessage)
class EditorialMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'sender', 'recipient', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('subject', 'body', 'sender__email', 'recipient__email')


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('submission', 'subject', 'created_by', 'updated_at')
    search_fields = ('submission__submission_code', 'submission__title', 'subject')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('conversation', 'sender', 'created_at')
    search_fields = ('conversation__submission__submission_code', 'sender__email', 'body')
    readonly_fields = ('created_at',)


@admin.register(MessageAttachment)
class MessageAttachmentAdmin(admin.ModelAdmin):
    list_display = ('original_filename', 'message', 'file_size', 'uploaded_at')
    readonly_fields = ('uploaded_at',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'recipient', 'notification_type', 'related_submission', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'recipient__email', 'related_submission__submission_code')
    readonly_fields = ('created_at', 'read_at')


@admin.register(EmailNotificationLog)
class EmailNotificationLogAdmin(admin.ModelAdmin):
    list_display = ('idempotency_key', 'recipient', 'notification_type', 'subject', 'sent_at')
    list_filter = ('notification_type', 'sent_at')
    search_fields = ('idempotency_key', 'recipient__email', 'subject')
    readonly_fields = ('sent_at',)
