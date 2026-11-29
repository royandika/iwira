from django.urls import path

from . import views

app_name = 'public'

urlpatterns = [
    path('', views.home, name='home'),
    path('tentang-kami/', views.about, name='about'),
    path('layanan/', views.services, name='services'),
    path('panduan-penulis/', views.author_guide, name='author_guide'),
    path('katalog/', views.books, name='books'),
    path('katalog/<slug:slug>/', views.book_detail, name='book_detail'),
    path('books/', views.books, name='books_alias'),
    path('books/<slug:slug>/', views.book_detail, name='book_detail_alias'),
    path('penulis/', views.authors, name='authors'),
    path('penulis/<slug:slug>/', views.author_detail, name='author_detail'),
    path('artikel/', views.articles, name='articles'),
    path('artikel/<slug:slug>/', views.article_detail, name='article_detail'),
    path('blog/', views.articles, name='blog'),
    path('blog/<slug:slug>/', views.article_detail, name='blog_detail'),
    path('kontak/', views.contact, name='contact'),
]
