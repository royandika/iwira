from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeDoneView,
    PasswordChangeView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .emails import (
    VerificationTokenExpired,
    VerificationTokenInvalid,
    send_verification_email,
    verify_email_token,
)
from .forms import (
    ResendVerificationForm,
    TailAdminAuthenticationForm,
    TailAdminPasswordChangeForm,
    TailAdminPasswordResetForm,
    TailAdminRegisterForm,
    TailAdminSetPasswordForm,
)
from .permissions import get_dashboard_url_for_user

User = get_user_model()


class TailAdminLoginView(LoginView):
    template_name = 'auth/login.html'
    authentication_form = TailAdminAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        redirect_to = self.get_redirect_url()
        if redirect_to:
            return redirect_to
        return get_dashboard_url_for_user(self.request.user)

    def form_valid(self, form):
        remember_me = form.cleaned_data.get('remember_me')
        if not remember_me:
            self.request.session.set_expiry(0)
        messages.success(self.request, f'Selamat datang kembali, {form.get_user().display_name}!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_page'] = 'signin'
        return context


class TailAdminLogoutView(LogoutView):
    next_page = reverse_lazy('auth:login')

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, 'Anda telah logout!', extra_tags='swal_logout')
        return response


def register_view(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url_for_user(request.user))

    if request.method == 'POST':
        form = TailAdminRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            send_verification_email(request, user)
            return render(request, 'auth/verification_sent.html', {
                'email': user.email,
                'active_page': 'signup',
            })
        messages.error(request, 'Terdapat kesalahan pada data pendaftaran. Mohon periksa kembali.')
    else:
        form = TailAdminRegisterForm()

    return render(request, 'auth/register.html', {
        'form': form,
        'active_page': 'signup',
    })


def verify_email_view(request, token):
    try:
        user, already_verified = verify_email_token(token)
        status_state = 'already' if already_verified else 'success'
        return render(request, 'auth/verify_result.html', {
            'status_state': status_state,
            'verified_user': user,
            'active_page': 'signin',
        })
    except VerificationTokenExpired as exc:
        return render(request, 'auth/verify_result.html', {
            'status_state': 'expired',
            'error_message': str(exc),
            'active_page': 'signin',
        }, status=400)
    except VerificationTokenInvalid as exc:
        return render(request, 'auth/verify_result.html', {
            'status_state': 'invalid',
            'error_message': str(exc),
            'active_page': 'signin',
        }, status=400)


def resend_verification_view(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url_for_user(request.user))

    if request.method == 'POST':
        form = ResendVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].strip().lower()
            candidate = User.objects.filter(email__iexact=email, email_verified=False, is_active=False).first()
            if candidate is not None:
                send_verification_email(request, candidate)
            messages.success(
                request,
                'Jika alamat email tersebut terdaftar dan belum terverifikasi, tautan verifikasi baru telah dikirim.',
            )
            return redirect('auth:login')
    else:
        form = ResendVerificationForm()

    return render(request, 'auth/resend_verification.html', {
        'form': form,
        'active_page': 'signin',
    })


class TailAdminPasswordResetView(PasswordResetView):
    template_name = 'auth/password_reset_form.html'
    form_class = TailAdminPasswordResetForm
    email_template_name = 'emails/password_reset_email.txt'
    html_email_template_name = 'emails/password_reset_email.html'
    subject_template_name = 'emails/password_reset_subject.txt'
    success_url = reverse_lazy('auth:password_reset_done')


class TailAdminPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'auth/password_reset_done.html'


class TailAdminPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'auth/password_reset_confirm.html'
    form_class = TailAdminSetPasswordForm
    success_url = reverse_lazy('auth:password_reset_complete')


class TailAdminPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'auth/password_reset_complete.html'


class TailAdminPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'auth/password_change_form.html'
    form_class = TailAdminPasswordChangeForm
    success_url = reverse_lazy('auth:password_change_done')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_page'] = 'profile'
        context['sidebar_group'] = 'Dashboard'
        context['page_title'] = 'Ubah Password'
        return context


class TailAdminPasswordChangeDoneView(LoginRequiredMixin, PasswordChangeDoneView):
    template_name = 'auth/password_change_done.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_page'] = 'profile'
        context['sidebar_group'] = 'Dashboard'
        context['page_title'] = 'Password Diperbarui'
        return context
