from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import ContactForm
from .services import (
    get_about_context,
    get_announcement_detail_context,
    get_announcements_context,
    get_author_detail_context,
    get_author_guide_context,
    get_authors_context,
    get_book_detail_context,
    get_catalog_context,
    get_contact_context,
    get_home_context,
    get_services_context,
)


def home(request):
    return render(request, 'public/pages/home.html', get_home_context())


def about(request):
    return render(request, 'public/pages/about.html', get_about_context())


def services(request):
    return render(request, 'public/pages/services.html', get_services_context())


def author_guide(request):
    return render(request, 'public/pages/author_guide.html', get_author_guide_context())


def books(request):
    context = get_catalog_context(
        category=request.GET.get('category', ''),
        page_number=request.GET.get('page'),
    )
    return render(request, 'public/pages/catalog.html', context)


def book_detail(request, slug):
    return render(request, 'public/pages/book_detail.html', get_book_detail_context(slug))


def authors(request):
    return render(request, 'public/pages/authors.html', get_authors_context(page_number=request.GET.get('page')))


def author_detail(request, slug):
    return render(request, 'public/pages/author_detail.html', get_author_detail_context(slug))


def articles(request):
    context = get_announcements_context(page_number=request.GET.get('page'))
    return render(request, 'public/pages/blog.html', context)


def article_detail(request, slug):
    return render(request, 'public/pages/blog_detail.html', get_announcement_detail_context(slug))


# Aliases kept for existing announcements/blog references
announcements = articles
announcement_detail = article_detail
blog = articles
blog_detail = article_detail


def contact(request):
    naskah_map = {
        'buku-ajar': 'Permintaan Template & Konsultasi Buku Ajar',
        'monograf': 'Permintaan Template & Konsultasi Buku Monograf / Referensi',
        'populer': 'Permintaan Template & Konsultasi Buku Populer / Fiksi',
    }
    initial = {}
    naskah_key = request.GET.get('naskah', '').strip()
    if naskah_key in naskah_map:
        initial['subject'] = naskah_map[naskah_key]

    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            contact_message = form.save()
            messages.success(
                request,
                f'Terima kasih, {contact_message.first_name}. Pesan konsultasi Anda telah tersimpan dan akan segera direspons oleh tim redaksi Penerbit Iwira.',
            )
            return redirect('public:contact')
        messages.error(request, 'Mohon periksa kembali isian formulir konsultasi Anda.')
    else:
        form = ContactForm(initial=initial)

    return render(request, 'public/pages/contact.html', get_contact_context(form))
