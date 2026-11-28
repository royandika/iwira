from django.contrib import admin

from .models import AuthorGuideline, PublisherProfile, PublishingService


@admin.register(PublisherProfile)
class PublisherProfileAdmin(admin.ModelAdmin):
    list_display = ('imprint_name', 'legal_name', 'email', 'city', 'is_active', 'updated_at')
    list_filter = ('is_active',)


@admin.register(PublishingService)
class PublishingServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'badge', 'price', 'is_published', 'display_order', 'updated_at')
    list_filter = ('is_published',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(AuthorGuideline)
class AuthorGuidelineAdmin(admin.ModelAdmin):
    list_display = ('title', 'section_group', 'is_published', 'display_order', 'updated_at')
    list_filter = ('section_group', 'is_published')
    search_fields = ('title', 'summary', 'content')
    prepopulated_fields = {'slug': ('title',)}
