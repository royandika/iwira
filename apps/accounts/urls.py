from django.urls import path

from . import views

app_name = 'auth'

urlpatterns = [
    path('login/', views.TailAdminLoginView.as_view(), name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.TailAdminLogoutView.as_view(), name='logout'),
    path('verify-email/<str:token>/', views.verify_email_view, name='verify_email'),
    path('resend-verification/', views.resend_verification_view, name='resend_verification'),
    path('password-reset/', views.TailAdminPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', views.TailAdminPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', views.TailAdminPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', views.TailAdminPasswordResetCompleteView.as_view(), name='password_reset_complete'),
    path('password-change/', views.TailAdminPasswordChangeView.as_view(), name='password_change'),
    path('password-change/done/', views.TailAdminPasswordChangeDoneView.as_view(), name='password_change_done'),
]
