from django.contrib import admin

from .models import (
    Book,
    BookAuthor,
    BookCategory,
    CatalogListing,
    CatalogListingChannel,
    Publication,
    SalesChannel,
)


@admin.register(BookCategory)
class BookCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'display_order', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


class BookAuthorInline(admin.TabularInline):
    model = BookAuthor
    extra = 1
    fields = ('author', 'author_name', 'role', 'display_order')


class PublicationInline(admin.StackedInline):
    model = Publication
    extra = 0
    fields = (
        'production_status',
        'isbn',
        'e_isbn',
        'edition',
        'publication_year',
        'publication_date',
        'pages',
        'width',
        'height',
        'format',
        'paper',
        'cover',
        'production_notes',
        'published_at',
    )
    readonly_fields = ('published_at',)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author_display', 'category', 'source_submission', 'created_at')
    list_filter = ('category', 'created_at')
    search_fields = ('title', 'subtitle', 'description', 'book_authors__author_name')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [BookAuthorInline, PublicationInline]


@admin.register(BookAuthor)
class BookAuthorAdmin(admin.ModelAdmin):
    list_display = ('book', 'display_name', 'author', 'role', 'display_order')
    list_filter = ('role',)
    search_fields = ('book__title', 'author_name', 'author__email')


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display = ('book', 'isbn', 'publication_year', 'pages', 'production_status', 'published_at')
    list_filter = ('production_status', 'publication_year')
    search_fields = ('book__title', 'isbn', 'e_isbn')


@admin.register(SalesChannel)
class SalesChannelAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active', 'display_order', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'code')
    prepopulated_fields = {'code': ('name',)}


class CatalogListingChannelInline(admin.TabularInline):
    model = CatalogListingChannel
    extra = 1
    fields = ('channel', 'url', 'label', 'is_active', 'display_order')


@admin.register(CatalogListing)
class CatalogListingAdmin(admin.ModelAdmin):
    list_display = (
        'publication',
        'publication_status',
        'is_visible',
        'featured',
        'display_order',
        'price',
        'ebook_price',
        'updated_at',
    )
    list_filter = ('is_visible', 'featured', 'publication__production_status', 'publication__book__category')
    search_fields = ('publication__book__title', 'publication__isbn', 'meta_description')
    autocomplete_fields = ('publication',)
    inlines = [CatalogListingChannelInline]

    @admin.display(description='Status Publikasi')
    def publication_status(self, obj):
        return obj.publication.get_production_status_display()

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'publication':
            kwargs['queryset'] = Publication.objects.filter(production_status=Publication.STATUS_PUBLISHED)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
