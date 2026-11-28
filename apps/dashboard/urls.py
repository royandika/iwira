from django.urls import path

from . import views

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
    path('settings/', views.settings_view, name='settings'),
    path('activity-logs/', views.activity_logs, name='activity_logs'),
    # Publisher CMS: Books & Categories
    path('books/', views.books, name='books'),
    path('books/create/', views.book_create, name='book_create'),
    path('books/<int:pk>/edit/', views.book_edit, name='book_edit'),
    path('books/<int:pk>/delete/', views.book_delete, name='book_delete'),
    path('categories/', views.categories, name='categories'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    path('isbn/', views.isbn, name='isbn'),
    # Publisher CMS: Announcements
    path('announcements/', views.announcements, name='announcements'),
    path('announcements/create/', views.announcement_create, name='announcement_create'),
    path('announcements/<int:pk>/edit/', views.announcement_edit, name='announcement_edit'),
    path('announcements/<int:pk>/toggle-publish/', views.announcement_toggle_publish, name='announcement_toggle_publish'),
    path('announcements/<int:pk>/delete/', views.announcement_delete, name='announcement_delete'),
    path('articles/', views.articles, name='articles'),
    # Publisher CMS: Services, Guidelines, Publisher Profile & Contact Messages
    path('services/', views.services_view, name='services'),
    path('services/<int:pk>/edit/', views.service_edit, name='service_edit'),
    path('services/<int:pk>/delete/', views.service_delete, name='service_delete'),
    path('guidelines/', views.guidelines_view, name='guidelines'),
    path('guidelines/<int:pk>/edit/', views.guideline_edit, name='guideline_edit'),
    path('guidelines/<int:pk>/delete/', views.guideline_delete, name='guideline_delete'),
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
    path('submit-manuscript/', views.submit_manuscript, name='submit_manuscript'),
    # Shared authenticated routes
    path('messages/', views.messages_view, name='messages'),
    path('messages/attachments/<int:attachment_id>/download/', views.download_message_attachment, name='download_attachment'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/read-all/', views.notifications_mark_all_read, name='notifications_mark_all_read'),
    path('notifications/<int:pk>/open/', views.notification_open, name='notification_open'),
    path('notifications/<int:pk>/read/', views.notification_mark_read, name='notification_mark_read'),
    path('profile/', views.profile, name='profile'),
]
