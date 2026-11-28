from django.utils.text import slugify


def build_unique_slug(instance, source_value, queryset, fallback='item'):
    """Generate a unique slug for a model instance against the given queryset."""
    base_slug = slugify(source_value) or fallback
    slug = base_slug
    counter = 2
    while queryset.filter(slug=slug).exclude(pk=instance.pk).exists():
        slug = f'{base_slug}-{counter}'
        counter += 1
    return slug
