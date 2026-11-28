from django.contrib import admin

from .models import Book, BookCategory


@admin.register(BookCategory)
class BookCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'display_order', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'isbn', 'author', 'category', 'publication_year', 'publication_status', 'created_at')
    list_filter = ('publication_status', 'category', 'publication_year')
    search_fields = ('title', 'isbn', 'author', 'description')
    prepopulated_fields = {'slug': ('title',)}
