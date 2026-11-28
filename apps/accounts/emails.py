from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse

User = get_user_model()

EMAIL_VERIFICATION_SALT = 'iwira.accounts.email_verification'


class VerificationTokenError(Exception):
    """Base error untuk validasi token verifikasi email."""


class VerificationTokenExpired(VerificationTokenError):
    """Token verifikasi email sudah melewati batas waktu berlaku."""


class VerificationTokenInvalid(VerificationTokenError):
    """Token verifikasi email tidak valid atau telah dimodifikasi."""


def generate_email_verification_token(user):
    """Membuat token bertanda tangan kriptografis untuk verifikasi email user."""
    payload = {'uid': user.pk, 'email': user.email}
    return signing.dumps(payload, salt=EMAIL_VERIFICATION_SALT)


def verify_email_token(token, max_age=None):
    """Memvalidasi signed token dan mengaktifkan akun Author."""
    if max_age is None:
        max_age = getattr(settings, 'EMAIL_VERIFICATION_MAX_AGE', 86400)
    try:
        payload = signing.loads(token, salt=EMAIL_VERIFICATION_SALT, max_age=max_age)
    except signing.SignatureExpired as exc:
        raise VerificationTokenExpired('Tautan verifikasi email sudah kedaluwarsa.') from exc
    except signing.BadSignature as exc:
        raise VerificationTokenInvalid('Tautan verifikasi email tidak valid.') from exc

    if not isinstance(payload, dict) or 'uid' not in payload or 'email' not in payload:
        raise VerificationTokenInvalid('Format token verifikasi tidak valid.')

    user = User.objects.filter(pk=payload['uid'], email__iexact=payload['email']).first()
    if user is None:
        raise VerificationTokenInvalid('Pengguna untuk tautan verifikasi ini tidak ditemukan.')

    if user.email_verified and user.is_active:
        return user, True

    user.is_active = True
    user.email_verified = True
    user.save(update_fields=['is_active', 'email_verified', 'updated_at'])
    return user, False


def send_verification_email(request, user):
    """Mengirim email verifikasi berisi tautan bertoken ke email Author."""
    token = generate_email_verification_token(user)
    verify_path = reverse('auth:verify_email', kwargs={'token': token})
    verify_url = request.build_absolute_uri(verify_path)
    context = {
        'user': user,
        'verify_url': verify_url,
        'expiry_hours': max(1, int(getattr(settings, 'EMAIL_VERIFICATION_MAX_AGE', 86400) // 3600)),
    }
    subject = 'Verifikasi Email Akun Penulis — Penerbit Iwira'
    text_body = render_to_string('emails/verify_email.txt', context)
    html_body = render_to_string('emails/verify_email.html', context)

    message = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(html_body, 'text/html')
    message.send(fail_silently=False)
    return verify_url
