from django.urls import path

from . import datatables_views, views

app_name = 'dashboard'

urlpatterns = [
    path('', views.index, name='index'),
    # Role landing routes
    path('admin/', views.admin_home, name='admin_home'),
    path('penerbit/', views.publisher_home, name='publisher_home'),
    path('editor/', views.editor_home, name='editor_home'),
    path('author/', views.author_home, name='author_home'),
    # Admin routes
    path('users/', views.users, name='users'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('users/<int:pk>/delete/', views.user_delete, name='user_delete'),
    path('settings/', views.settings_view, name='settings'),
    path('activity-logs/', views.activity_logs, name='activity_logs'),
    # Publisher CMS: Books & Categories
    path('books/', views.books, name='books'),
    path('books/create/', views.book_create, name='book_create'),
    path('books/<int:pk>/edit/', views.book_edit, name='book_edit'),
    path('books/<int:pk>/delete/', views.book_delete, name='book_delete'),
    path('catalog/', views.catalog_list, name='catalog'),
    path('catalog/publication/<int:pub_pk>/add/', views.catalog_add_from_publication, name='catalog_add'),
    path('catalog/<int:pk>/manage/', views.catalog_manage, name='catalog_manage'),
    path('catalog/<int:pk>/toggle-visibility/', views.catalog_toggle_visibility, name='catalog_toggle_visibility'),
    path('sales-channels/', views.sales_channels_view, name='sales_channels'),
    path('categories/', views.categories, name='categories'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    path('isbn/', views.isbn, name='isbn'),
    # Publisher CMS: Articles
    path('articles/', views.articles, name='articles'),
    path('articles/create/', views.article_create, name='article_create'),
    path('articles/<int:pk>/edit/', views.article_edit, name='article_edit'),
    path('articles/<int:pk>/toggle-publish/', views.article_toggle_publish, name='article_toggle_publish'),
    path('articles/<int:pk>/delete/', views.article_delete, name='article_delete'),
    # Publisher CMS: Website Settings (SEO & Private JSON Page Contents), Publisher Profile & Contact Messages
    path('website-settings/seo/', views.website_seo_settings_view, name='website_seo_settings'),
    path('page-contents/', views.page_contents_view, name='page_contents'),
    path('page-contents/<slug:page_slug>/edit/', views.page_content_edit, name='page_content_edit'),
    path('publisher/', views.publisher, name='publisher'),
    path('contact-messages/', views.contact_messages_view, name='contact_messages'),
    path('contact-messages/<int:pk>/status/', views.contact_message_status, name='contact_message_status'),
    # Publisher Roster & Submissions
    path('authors/', views.authors, name='authors'),
    path('submissions/', views.submissions, name='submissions'),
    path('submissions/<int:pk>/', views.submission_detail, name='submission_detail'),
    path('submissions/versions/<int:version_id>/download/', views.download_manuscript_version, name='download_manuscript'),
    path('editors/', views.editors_view, name='editors'),
    # Editor routes
    path('editor/submissions/', views.editor_submissions, name='editor_submissions'),
    path('editor/submissions/<int:pk>/', views.editor_submission_detail, name='editor_submission_detail'),
    path('editor/reviews/', views.editor_reviews, name='editor_reviews'),
    # Author routes
    path('my-submissions/', views.my_submissions, name='my_submissions'),
    path('my-submissions/<int:pk>/', views.my_submission_detail, name='my_submission_detail'),
    path('my-submissions/<int:pk>/edit/', views.my_submission_edit, name='my_submission_edit'),
    path('my-submissions/<int:pk>/revision/', views.my_submission_revision, name='my_submission_revision'),
    path('my-submissions/<int:pk>/withdraw/', views.my_submission_withdraw, name='my_submission_withdraw'),
    path('submit-manuscript/', views.submit_manuscript, name='submit_manuscript'),
    # Shared authenticated routes
    path('messages/', views.messages_view, name='messages'),
    path('messages/attachments/<int:attachment_id>/download/', views.download_message_attachment, name='download_attachment'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/read-all/', views.notifications_mark_all_read, name='notifications_mark_all_read'),
    path('notifications/<int:pk>/open/', views.notification_open, name='notification_open'),
    path('notifications/<int:pk>/read/', views.notification_mark_read, name='notification_mark_read'),
    path('profile/', views.profile, name='profile'),
    # Server-side DataTables JSON endpoints
    path('datatables/users/', datatables_views.dt_users, name='dt_users'),
    path('datatables/activity-logs/', datatables_views.dt_activity_logs, name='dt_activity_logs'),
    path('datatables/books/', datatables_views.dt_books, name='dt_books'),
    path('datatables/isbn/', datatables_views.dt_isbn, name='dt_isbn'),
    path('datatables/categories/', datatables_views.dt_categories, name='dt_categories'),
    path('datatables/articles/', datatables_views.dt_articles, name='dt_articles'),
    path('datatables/page-contents/', datatables_views.dt_page_contents, name='dt_page_contents'),
    path('datatables/contact-messages/', datatables_views.dt_contact_messages, name='dt_contact_messages'),
    path('datatables/authors/', datatables_views.dt_authors, name='dt_authors'),
    path('datatables/editors/', datatables_views.dt_editors, name='dt_editors'),
    path('datatables/submissions/', datatables_views.dt_submissions, name='dt_submissions'),
    path('datatables/editor/submissions/', datatables_views.dt_editor_submissions, name='dt_editor_submissions'),
    path('datatables/my-submissions/', datatables_views.dt_my_submissions, name='dt_my_submissions'),
]
