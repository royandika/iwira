"""Communication, conversation privacy, internal notifications, and idempotent email delivery services."""

import logging

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.communication.models import (
    Conversation,
    EmailNotificationLog,
    Message,
    MessageAttachment,
    Notification,
)
from apps.core.services import record_activity

logger = logging.getLogger(__name__)


def _is_admin(user):
    return getattr(user, 'is_authenticated', False) and (user.is_superuser or user.role == User.Role.ADMIN)


def _is_authorized_publisher(user):
    return (
        getattr(user, 'is_authenticated', False)
        and user.role == User.Role.PUBLISHER
        and user.has_perm('accounts.manage_publisher_data')
    )


def user_can_access_submission_communication(user, submission):
    """Verify Author ownership, assigned Editor scope, Publisher permission, or Admin audit access."""
    if not getattr(user, 'is_authenticated', False) or submission is None:
        return False
    if _is_admin(user):
        return user.is_superuser or user.has_perm('accounts.view_user')
    if _is_authorized_publisher(user):
        return True
    if submission.author_id == user.id:
        return True
    if user.role == User.Role.EDITOR and submission.assigned_editor_id == user.id:
        return True
    return False


def user_can_access_conversation(user, conversation):
    if conversation is None:
        return False
    return user_can_access_submission_communication(user, conversation.submission)


def user_can_download_attachment(user, attachment):
    if attachment is None:
        return False
    return user_can_access_conversation(user, attachment.message.conversation)


def accessible_submissions_for_user(user):
    """Return submission queryset visible to user for starting/viewing conversations."""
    from apps.submission.models import ManuscriptSubmission

    if not getattr(user, 'is_authenticated', False):
        return ManuscriptSubmission.objects.none()
    if _is_admin(user) or _is_authorized_publisher(user):
        return ManuscriptSubmission.objects.select_related('author', 'assigned_editor').all()
    if user.role == User.Role.EDITOR:
        return ManuscriptSubmission.objects.filter(assigned_editor=user).select_related('author', 'assigned_editor')
    if user.role == User.Role.AUTHOR:
        return ManuscriptSubmission.objects.filter(author=user).select_related('author', 'assigned_editor')
    return ManuscriptSubmission.objects.none()


def submission_url_for_recipient(recipient, submission):
    """Build role-appropriate dashboard detail path for a submission."""
    if submission is None:
        return reverse('dashboard:notifications')
    if recipient.is_superuser or recipient.role in (User.Role.ADMIN, User.Role.PUBLISHER):
        return reverse('dashboard:submission_detail', kwargs={'pk': submission.pk})
    if recipient.role == User.Role.EDITOR:
        if submission.assigned_editor_id == recipient.id:
            return reverse('dashboard:editor_submission_detail', kwargs={'pk': submission.pk})
        return reverse('dashboard:editor_submissions')
    if submission.author_id == recipient.id:
        return reverse('dashboard:my_submission_detail', kwargs={'pk': submission.pk})
    return reverse('dashboard:notifications')


def _active_publishers():
    return list(User.objects.filter(role=User.Role.PUBLISHER, is_active=True))


@transaction.atomic
def get_or_create_submission_conversation(submission, actor=None):
    """Fetch primary submission thread or create it with core participants attached."""
    conversation = (
        Conversation.objects.filter(submission=submission)
        .order_by('created_at', 'id')
        .first()
    )
    if conversation is None:
        conversation = Conversation.objects.create(
            submission=submission,
            subject=f'Diskusi Naskah [{submission.submission_code}] {submission.title}',
            created_by=actor if getattr(actor, 'is_authenticated', False) else submission.author,
        )
    participant_ids = {submission.author_id}
    if submission.assigned_editor_id:
        participant_ids.add(submission.assigned_editor_id)
    if getattr(actor, 'is_authenticated', False):
        participant_ids.add(actor.id)
    conversation.participants.add(*participant_ids)
    return conversation


def send_event_email(
    recipient,
    subject,
    headline,
    body_text,
    notification_type,
    related_submission=None,
    idempotency_key=None,
    action_label='Buka di Dashboard',
    action_url='',
):
    """Send an event email once per idempotency_key, preventing duplicates on refresh or retry."""
    if not recipient or not recipient.is_active or not recipient.email:
        return False

    if idempotency_key:
        try:
            with transaction.atomic():
                _, created = EmailNotificationLog.objects.get_or_create(
                    idempotency_key=idempotency_key[:190],
                    defaults={
                        'recipient': recipient,
                        'notification_type': notification_type,
                        'related_submission': related_submission,
                        'subject': subject[:255],
                    },
                )
        except IntegrityError:
            created = False
        if not created:
            return False

    context = {
        'recipient': recipient,
        'subject': subject,
        'headline': headline,
        'body_text': body_text,
        'submission': related_submission,
        'action_label': action_label,
        'action_url': action_url,
    }
    text_body = render_to_string('emails/workflow_notification.txt', context)
    html_body = render_to_string('emails/workflow_notification.html', context)

    email_msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient.email],
    )
    email_msg.attach_alternative(html_body, 'text/html')
    try:
        email_msg.send(fail_silently=False)
        return True
    except Exception:  # pragma: no cover - defensive catch for external SMTP issues
        logger.exception('Failed sending workflow notification email to %s', recipient.email)
        return False


def create_notification(
    recipient,
    title,
    message,
    notification_type,
    related_submission=None,
    send_email=False,
    email_subject=None,
    idempotency_key=None,
    action_url='',
):
    """Create an in-app Notification record and optionally trigger idempotent email delivery."""
    notif = Notification.objects.create(
        recipient=recipient,
        title=title[:200],
        message=message,
        notification_type=notification_type,
        related_submission=related_submission,
    )
    if send_email:
        target_path = action_url or submission_url_for_recipient(recipient, related_submission)
        send_event_email(
            recipient=recipient,
            subject=email_subject or f'[IWIRA] {title}',
            headline=title,
            body_text=message,
            notification_type=notification_type,
            related_submission=related_submission,
            idempotency_key=idempotency_key,
            action_url=target_path,
        )
    return notif


@transaction.atomic
def send_conversation_message(submission, sender, body, attachment_file=None):
    """Create a Message (+ optional validated MessageAttachment) inside submission Conversation."""
    if not user_can_access_submission_communication(sender, submission):
        raise PermissionDenied('Anda tidak memiliki izin untuk mengirim pesan pada pengajuan ini.')

    conversation = get_or_create_submission_conversation(submission, actor=sender)
    msg = Message.objects.create(
        conversation=conversation,
        sender=sender,
        body=body.strip(),
    )

    if attachment_file is not None:
        att = MessageAttachment(
            message=msg,
            file=attachment_file,
            original_filename=getattr(attachment_file, 'name', '')[:255],
            file_size=getattr(attachment_file, 'size', 0) or 0,
        )
        att.full_clean()
        att.save()

    Conversation.objects.filter(pk=conversation.pk).update(updated_at=timezone.now())

    record_activity(
        sender,
        'SEND_SUBMISSION_MESSAGE',
        target_type='ManuscriptSubmission',
        target_label=submission.submission_code,
        description=f'Mengirim pesan pada percakapan {submission.submission_code}.',
    )
    notify_new_message(msg)
    return msg


def _conversation_notify_recipients(submission, sender):
    """Resolve who should be notified when a message is posted to a submission conversation."""
    recipients = {}
    if submission.author_id != sender.id:
        recipients[submission.author_id] = submission.author
    if submission.assigned_editor_id and submission.assigned_editor_id != sender.id:
        recipients[submission.assigned_editor_id] = submission.assigned_editor
    # Publishers always have oversight permission in editorial threads
    for pub in _active_publishers():
        if pub.id != sender.id:
            recipients[pub.id] = pub
    return list(recipients.values())


def notify_new_message(message):
    submission = message.conversation.submission
    sender = message.sender
    preview = (message.body or '').strip()[:140]
    for recipient in _conversation_notify_recipients(submission, sender):
        create_notification(
            recipient=recipient,
            title=f'Pesan baru pada {submission.submission_code}',
            message=f'{sender.display_name}: {preview}',
            notification_type=Notification.TYPE_NEW_MESSAGE,
            related_submission=submission,
            send_email=True,
            email_subject=f'[IWIRA] Pesan Baru pada Naskah {submission.submission_code}',
            idempotency_key=f'msg:{message.id}:rcpt:{recipient.id}',
        )


def notify_new_submission(submission):
    for pub in _active_publishers():
        create_notification(
            recipient=pub,
            title=f'Submission baru: {submission.submission_code}',
            message=f'Penulis {submission.author.display_name} mengirim naskah "{submission.title}".',
            notification_type=Notification.TYPE_NEW_SUBMISSION,
            related_submission=submission,
            send_email=True,
            email_subject=f'[IWIRA] Submission Baru ({submission.submission_code}): {submission.title}',
            idempotency_key=f'sub:{submission.id}:submitted:rcpt:{pub.id}',
        )


def notify_editor_assigned(assignment):
    submission = assignment.submission
    editor = assignment.editor
    create_notification(
        recipient=editor,
        title=f'Penugasan telaah: {submission.submission_code}',
        message=f'Anda ditugaskan menelaah naskah "{submission.title}" oleh {submission.author.display_name}.',
        notification_type=Notification.TYPE_EDITOR_ASSIGNED,
        related_submission=submission,
        send_email=True,
        email_subject=f'[IWIRA] Penugasan Editor ({submission.submission_code})',
        idempotency_key=f'assign:{assignment.id}:assigned:rcpt:{editor.id}',
    )


def notify_assignment_response(assignment, accepted):
    submission = assignment.submission
    editor = assignment.editor
    verb = 'menerima' if accepted else 'menolak'
    targets = list(_active_publishers())
    if assignment.assigned_by and assignment.assigned_by not in targets:
        targets.append(assignment.assigned_by)
    for rcpt in targets:
        if rcpt.id == editor.id:
            continue
        create_notification(
            recipient=rcpt,
            title=f'Editor {verb} penugasan {submission.submission_code}',
            message=f'Editor {editor.display_name} {verb} penugasan pada naskah "{submission.title}". {assignment.response_note}'.strip(),
            notification_type=Notification.TYPE_ASSIGNMENT_RESPONSE,
            related_submission=submission,
            send_email=True,
            email_subject=f'[IWIRA] Editor {verb.title()} Penugasan ({submission.submission_code})',
            idempotency_key=f'assign:{assignment.id}:resp:{assignment.status}:rcpt:{rcpt.id}',
        )


def notify_editor_review_submitted(review, notify_author_email=True):
    submission = review.submission
    reviewer = review.reviewer
    for pub in _active_publishers():
        if pub.id == reviewer.id:
            continue
        create_notification(
            recipient=pub,
            title=f'Review editor masuk: {submission.submission_code}',
            message=f'{reviewer.display_name} mengirim telaah ({review.get_decision_display()}) untuk "{submission.title}".',
            notification_type=Notification.TYPE_REVIEW_SUBMITTED,
            related_submission=submission,
            send_email=True,
            email_subject=f'[IWIRA] Review Editor Masuk ({submission.submission_code})',
            idempotency_key=f'review:{review.id}:pub:rcpt:{pub.id}',
        )

    # Notify author strictly with public/non-internal wording
    if submission.author_id != reviewer.id:
        create_notification(
            recipient=submission.author,
            title=f'Hasil telaah tersedia: {submission.submission_code}',
            message=f'Editor telah mengirimkan catatan review ({review.get_decision_display()}) untuk naskah "{submission.title}".',
            notification_type=Notification.TYPE_REVIEW_SUBMITTED,
            related_submission=submission,
            send_email=notify_author_email,
            email_subject=f'[IWIRA] Pembaruan Telaah Naskah ({submission.submission_code})',
            idempotency_key=f'review:{review.id}:author:rcpt:{submission.author_id}',
        )


def notify_revision_required(submission, actor, note='', history_id=None):
    key_token = f'h{history_id}' if history_id else submission.current_status
    create_notification(
        recipient=submission.author,
        title=f'Permintaan revisi: {submission.submission_code}',
        message=f'Naskah "{submission.title}" memerlukan revisi. Catatan: {note or "Silakan tinjau komentar pada halaman detail naskah."}',
        notification_type=Notification.TYPE_REVISION_REQUIRED,
        related_submission=submission,
        send_email=True,
        email_subject=f'[IWIRA] Permintaan Revisi Naskah ({submission.submission_code})',
        idempotency_key=f'sub:{submission.id}:revreq:{key_token}:rcpt:{submission.author_id}',
    )


def notify_revision_submitted(version):
    submission = version.submission
    targets = _active_publishers()
    if submission.assigned_editor and submission.assigned_editor not in targets:
        targets.append(submission.assigned_editor)
    for rcpt in targets:
        if rcpt.id == submission.author_id:
            continue
        create_notification(
            recipient=rcpt,
            title=f'Revisi v{version.version_number} dikirim: {submission.submission_code}',
            message=f'Penulis {submission.author.display_name} mengunggah berkas revisi v{version.version_number} untuk "{submission.title}".',
            notification_type=Notification.TYPE_REVISION_SUBMITTED,
            related_submission=submission,
            send_email=True,
            email_subject=f'[IWIRA] Revisi Naskah v{version.version_number} ({submission.submission_code})',
            idempotency_key=f'ver:{version.id}:revsub:rcpt:{rcpt.id}',
        )


def notify_status_changed(submission, old_status, new_status, actor, notes='', history_id=None, send_email=True):
    if submission.author_id == getattr(actor, 'id', None):
        return
    status_label = submission.get_current_status_display()
    msg_text = f'Status naskah "{submission.title}" berubah dari {old_status or "-"} menjadi {status_label}.'
    if notes:
        msg_text = f'{msg_text} Catatan: {notes}'
    key_token = f'h{history_id}' if history_id else new_status
    create_notification(
        recipient=submission.author,
        title=f'Status {submission.submission_code}: {status_label}',
        message=msg_text,
        notification_type=Notification.TYPE_STATUS_CHANGED,
        related_submission=submission,
        send_email=send_email,
        email_subject=f'[IWIRA] Pembaruan Status {submission.submission_code}: {status_label}',
        idempotency_key=f'sub:{submission.id}:status:{key_token}:rcpt:{submission.author_id}',
    )
