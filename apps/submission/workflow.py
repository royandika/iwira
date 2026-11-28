"""Server-side OJS-inspired manuscript submission workflow and state machine."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.accounts.models import User
from apps.communication.services import (
    notify_assignment_response,
    notify_editor_assigned,
    notify_editor_review_submitted,
    notify_new_submission,
    notify_revision_required,
    notify_revision_submitted,
    notify_status_changed,
)
from apps.core.services import record_activity
from apps.submission.models import (
    EditorAssignment,
    EditorialReview,
    ManuscriptSubmission,
    ManuscriptVersion,
    SubmissionHistory,
)


class InvalidStatusTransition(ValidationError):
    """Raised when an operation attempts an invalid submission status change."""


ALLOWED_TRANSITIONS = {
    ManuscriptSubmission.STATUS_DRAFT: {
        ManuscriptSubmission.STATUS_SUBMITTED,
    },
    ManuscriptSubmission.STATUS_SUBMITTED: {
        ManuscriptSubmission.STATUS_SCREENING,
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_REJECTED,
    },
    ManuscriptSubmission.STATUS_SCREENING: {
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_REVISION_REQUIRED,
        ManuscriptSubmission.STATUS_REJECTED,
    },
    ManuscriptSubmission.STATUS_ASSIGNED: {
        ManuscriptSubmission.STATUS_UNDER_REVIEW,
        ManuscriptSubmission.STATUS_SCREENING,
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_REJECTED,
    },
    ManuscriptSubmission.STATUS_UNDER_REVIEW: {
        ManuscriptSubmission.STATUS_REVISION_REQUIRED,
        ManuscriptSubmission.STATUS_ACCEPTED,
        ManuscriptSubmission.STATUS_REJECTED,
        ManuscriptSubmission.STATUS_SCREENING,
        ManuscriptSubmission.STATUS_ASSIGNED,
    },
    ManuscriptSubmission.STATUS_REVISION_REQUIRED: {
        ManuscriptSubmission.STATUS_REVISION_SUBMITTED,
        ManuscriptSubmission.STATUS_REJECTED,
    },
    ManuscriptSubmission.STATUS_REVISION_SUBMITTED: {
        ManuscriptSubmission.STATUS_UNDER_REVIEW,
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_REVISION_REQUIRED,
        ManuscriptSubmission.STATUS_ACCEPTED,
        ManuscriptSubmission.STATUS_REJECTED,
    },
    ManuscriptSubmission.STATUS_ACCEPTED: {
        ManuscriptSubmission.STATUS_IN_PRODUCTION,
        ManuscriptSubmission.STATUS_PUBLISHED,
    },
    ManuscriptSubmission.STATUS_IN_PRODUCTION: {
        ManuscriptSubmission.STATUS_PUBLISHED,
    },
    ManuscriptSubmission.STATUS_REJECTED: set(),
    ManuscriptSubmission.STATUS_PUBLISHED: set(),
}


def can_transition(old_status, new_status):
    return new_status in ALLOWED_TRANSITIONS.get(old_status, set())


@transaction.atomic
def transition_status(submission, new_status, actor, notes='', send_status_email=True):
    """Validate status transition server-side, persist, write SubmissionHistory, and notify author."""
    old_status = submission.current_status
    if not can_transition(old_status, new_status):
        raise InvalidStatusTransition(
            f'Transisi status dari "{old_status}" ke "{new_status}" tidak diizinkan.'
        )

    submission.current_status = new_status
    update_fields = ['current_status', 'updated_at']
    if new_status == ManuscriptSubmission.STATUS_SUBMITTED and not submission.submitted_at:
        submission.submitted_at = timezone.now()
        update_fields.append('submitted_at')
    submission.save(update_fields=update_fields)

    history = SubmissionHistory.objects.create(
        submission=submission,
        old_status=old_status,
        new_status=new_status,
        changed_by=actor if getattr(actor, 'is_authenticated', False) else None,
        notes=notes,
    )
    notify_status_changed(
        submission,
        old_status=old_status,
        new_status=new_status,
        actor=actor,
        notes=notes,
        history_id=history.id,
        send_email=send_status_email,
    )
    return submission


@transaction.atomic
def add_manuscript_version(submission, uploaded_file, uploaded_by, author_note=''):
    """Append a new numbered manuscript file version without ever overwriting prior versions."""
    locked = ManuscriptSubmission.objects.select_for_update().get(pk=submission.pk)
    max_version = locked.versions.aggregate(m=Max('version_number'))['m'] or 0
    next_version = max_version + 1
    version = ManuscriptVersion(
        submission=locked,
        version_number=next_version,
        file=uploaded_file,
        original_filename=getattr(uploaded_file, 'name', '')[:255],
        file_size=getattr(uploaded_file, 'size', 0) or 0,
        author_note=author_note.strip(),
        uploaded_by=uploaded_by,
    )
    version.full_clean()
    version.save()
    record_activity(
        uploaded_by,
        'UPLOAD_MANUSCRIPT_VERSION',
        target_type='ManuscriptSubmission',
        target_label=locked.submission_code,
        description=f'Mengunggah berkas naskah versi v{next_version}.',
    )
    return version


@transaction.atomic
def create_author_submission(author, data, uploaded_file=None, author_note='', submit_now=False):
    """Create a DRAFT submission and optionally attach v1 manuscript and submit."""
    submission = ManuscriptSubmission.objects.create(
        author=author,
        title=data['title'],
        subtitle=data.get('subtitle', ''),
        synopsis=data['synopsis'],
        category=data['category'],
        keywords=data.get('keywords', ''),
        service_package=data.get('service_package', 'Akademik & Buku Ajar'),
        estimated_pages=data.get('estimated_pages') or 120,
        current_status=ManuscriptSubmission.STATUS_DRAFT,
    )
    SubmissionHistory.objects.create(
        submission=submission,
        old_status='',
        new_status=ManuscriptSubmission.STATUS_DRAFT,
        changed_by=author,
        notes='Draft naskah dibuat oleh penulis.',
    )

    if uploaded_file is not None:
        add_manuscript_version(submission, uploaded_file, author, author_note=author_note)

    if submit_now:
        if not submission.versions.exists():
            raise ValidationError('Unggah berkas naskah (.pdf, .doc, atau .docx) terlebih dahulu sebelum mengirim submission.')
        transition_status(submission, ManuscriptSubmission.STATUS_SUBMITTED, author, notes='Penulis mengirim naskah untuk evaluasi redaksi.')
        notify_new_submission(submission)
        record_activity(
            author,
            'SUBMIT_MANUSCRIPT',
            target_type='ManuscriptSubmission',
            target_label=submission.submission_code,
            description=f'Author mengirim naskah "{submission.title}".',
        )
    else:
        record_activity(
            author,
            'CREATE_DRAFT_SUBMISSION',
            target_type='ManuscriptSubmission',
            target_label=submission.submission_code,
            description=f'Author menyimpan draft naskah "{submission.title}".',
        )
    return submission


@transaction.atomic
def update_author_draft(submission, author, data, uploaded_file=None, author_note='', submit_now=False):
    """Update draft submission metadata/version and optionally submit."""
    if submission.author_id != author.id and not (author.is_superuser or author.role == User.Role.ADMIN):
        raise PermissionDenied('Anda hanya dapat mengubah draft milik sendiri.')
    if submission.current_status != ManuscriptSubmission.STATUS_DRAFT:
        raise InvalidStatusTransition('Hanya submission berstatus DRAFT yang dapat diubah oleh penulis.')

    for field in ('title', 'subtitle', 'synopsis', 'category', 'keywords', 'service_package', 'estimated_pages'):
        if field in data:
            setattr(submission, field, data[field])
    submission.save()

    if uploaded_file is not None:
        add_manuscript_version(submission, uploaded_file, author, author_note=author_note)

    if submit_now:
        if not submission.versions.exists():
            raise ValidationError('Unggah berkas naskah (.pdf, .doc, atau .docx) sebelum mengirim submission.')
        transition_status(submission, ManuscriptSubmission.STATUS_SUBMITTED, author, notes='Draft dikirim menjadi submission resmi.')
        notify_new_submission(submission)
        record_activity(
            author,
            'SUBMIT_MANUSCRIPT',
            target_type='ManuscriptSubmission',
            target_label=submission.submission_code,
            description=f'Author mengirim draft "{submission.title}" ke redaksi.',
        )
    return submission


@transaction.atomic
def submit_author_revision(submission, author, uploaded_file, author_note=''):
    """Upload a new manuscript version and move REVISION_REQUIRED -> REVISION_SUBMITTED."""
    if submission.author_id != author.id and not (author.is_superuser or author.role == User.Role.ADMIN):
        raise PermissionDenied('Anda tidak berhak mengirim revisi untuk naskah ini.')
    if submission.current_status != ManuscriptSubmission.STATUS_REVISION_REQUIRED:
        raise InvalidStatusTransition('Revisi hanya dapat dikirim saat status submission berada pada REVISION_REQUIRED.')

    version = add_manuscript_version(submission, uploaded_file, author, author_note=author_note)
    transition_status(
        submission,
        ManuscriptSubmission.STATUS_REVISION_SUBMITTED,
        author,
        notes=f'Penulis mengirim berkas revisi v{version.version_number}. {author_note}'.strip(),
    )
    notify_revision_submitted(version)
    return version


@transaction.atomic
def publisher_screening_action(submission, publisher_user, action, note=''):
    """Execute Publisher screening decision (start screening, approve/ready, request revision, or reject)."""
    if action == 'start_screening':
        return transition_status(
            submission,
            ManuscriptSubmission.STATUS_SCREENING,
            publisher_user,
            notes=note or 'Penerbit memulai proses screening kelengkapan naskah.',
        )
    if action == 'approve_screening':
        if submission.current_status == ManuscriptSubmission.STATUS_SUBMITTED:
            return transition_status(
                submission,
                ManuscriptSubmission.STATUS_SCREENING,
                publisher_user,
                notes=note or 'Kelengkapan naskah disetujui pada tahap screening; siap ditugaskan ke editor.',
            )
        if submission.current_status == ManuscriptSubmission.STATUS_SCREENING:
            SubmissionHistory.objects.create(
                submission=submission,
                old_status=submission.current_status,
                new_status=submission.current_status,
                changed_by=publisher_user,
                notes=note or 'Kelengkapan naskah dinyatakan memenuhi syarat screening.',
            )
            return submission
        raise InvalidStatusTransition('Aksi persetujuan screening hanya berlaku pada status SUBMITTED atau SCREENING.')
    if action == 'request_revision':
        if not note.strip():
            raise ValidationError('Catatan revisi screening wajib diisi.')
        result = transition_status(
            submission,
            ManuscriptSubmission.STATUS_REVISION_REQUIRED,
            publisher_user,
            notes=note.strip(),
            send_status_email=False,
        )
        latest_hist = submission.history.order_by('-id').first()
        notify_revision_required(
            submission,
            publisher_user,
            note=note.strip(),
            history_id=latest_hist.id if latest_hist else None,
        )
        return result
    if action == 'reject':
        if not note.strip():
            raise ValidationError('Alasan penolakan wajib diisi.')
        submission.rejection_reason = note.strip()
        submission.save(update_fields=['rejection_reason', 'updated_at'])
        return transition_status(
            submission,
            ManuscriptSubmission.STATUS_REJECTED,
            publisher_user,
            notes=f'Ditolak penerbit: {note.strip()}',
        )
    raise ValidationError('Aksi screening tidak dikenali.')


@transaction.atomic
def assign_editor_to_submission(submission, editor_user, assigned_by, note=''):
    """Assign or reassign an Editor, preserving full EditorAssignment history."""
    if editor_user.role != User.Role.EDITOR or not editor_user.is_active:
        raise ValidationError('Pengguna yang dipilih bukan Editor aktif.')

    EditorAssignment.objects.filter(
        submission=submission,
        status__in=[EditorAssignment.STATUS_PENDING, EditorAssignment.STATUS_ACCEPTED],
    ).update(status=EditorAssignment.STATUS_REPLACED)

    assignment = EditorAssignment.objects.create(
        submission=submission,
        editor=editor_user,
        assigned_by=assigned_by,
        status=EditorAssignment.STATUS_PENDING,
        response_note=note.strip(),
    )
    submission.assigned_editor = editor_user
    submission.save(update_fields=['assigned_editor', 'updated_at'])

    transition_status(
        submission,
        ManuscriptSubmission.STATUS_ASSIGNED,
        assigned_by,
        notes=f'Menugaskan editor {editor_user.display_name}. {note}'.strip(),
        send_status_email=False,
    )
    notify_editor_assigned(assignment)
    record_activity(
        assigned_by,
        'ASSIGN_EDITOR',
        target_type='ManuscriptSubmission',
        target_label=submission.submission_code,
        description=f'Menugaskan editor {editor_user.email} untuk naskah "{submission.title}".',
    )
    return assignment


@transaction.atomic
def respond_to_assignment(submission, editor_user, accept, note=''):
    """Allow the assigned Editor to accept or decline a pending EditorAssignment."""
    assignment = (
        EditorAssignment.objects.filter(
            submission=submission,
            editor=editor_user,
            status=EditorAssignment.STATUS_PENDING,
        )
        .order_by('-assigned_at')
        .first()
    )
    if assignment is None:
        raise PermissionDenied('Tidak ada penugasan aktif berstatus menunggu untuk Anda pada naskah ini.')

    if accept:
        assignment.status = EditorAssignment.STATUS_ACCEPTED
        assignment.accepted_at = timezone.now()
        if note.strip():
            assignment.response_note = note.strip()
        assignment.save(update_fields=['status', 'accepted_at', 'response_note'])
        if submission.current_status in (ManuscriptSubmission.STATUS_ASSIGNED, ManuscriptSubmission.STATUS_REVISION_SUBMITTED):
            transition_status(
                submission,
                ManuscriptSubmission.STATUS_UNDER_REVIEW,
                editor_user,
                notes=note.strip() or f'Editor {editor_user.display_name} menerima penugasan.',
            )
        notify_assignment_response(assignment, accepted=True)
        record_activity(
            editor_user,
            'ACCEPT_ASSIGNMENT',
            target_type='ManuscriptSubmission',
            target_label=submission.submission_code,
            description=f'Editor menerima penugasan naskah "{submission.title}".',
        )
        return assignment

    if not note.strip():
        raise ValidationError('Mohon sertakan alasan saat menolak penugasan editor.')
    assignment.status = EditorAssignment.STATUS_DECLINED
    assignment.response_note = note.strip()
    assignment.completed_at = timezone.now()
    assignment.save(update_fields=['status', 'response_note', 'completed_at'])

    submission.assigned_editor = None
    submission.save(update_fields=['assigned_editor', 'updated_at'])
    transition_status(
        submission,
        ManuscriptSubmission.STATUS_SCREENING,
        editor_user,
        notes=f'Editor {editor_user.display_name} menolak penugasan: {note.strip()}',
        send_status_email=False,
    )
    notify_assignment_response(assignment, accepted=False)
    record_activity(
        editor_user,
        'DECLINE_ASSIGNMENT',
        target_type='ManuscriptSubmission',
        target_label=submission.submission_code,
        description=f'Editor menolak penugasan naskah "{submission.title}".',
    )
    return assignment


@transaction.atomic
def submit_editor_review(submission, editor_user, decision, review_note, internal_note=''):
    """Save EditorialReview and update status (request revision or log recommendation for Publisher)."""
    is_admin = editor_user.is_superuser or editor_user.role == User.Role.ADMIN
    if not is_admin and submission.assigned_editor_id != editor_user.id:
        raise PermissionDenied('Anda tidak ditugaskan sebagai editor pada naskah ini.')

    if submission.current_status == ManuscriptSubmission.STATUS_ASSIGNED:
        transition_status(
            submission,
            ManuscriptSubmission.STATUS_UNDER_REVIEW,
            editor_user,
            notes='Editor memulai telaah naskah.',
        )
        active = submission.active_assignment
        if active and active.editor_id == editor_user.id and active.status == EditorAssignment.STATUS_PENDING:
            active.status = EditorAssignment.STATUS_ACCEPTED
            active.accepted_at = timezone.now()
            active.save(update_fields=['status', 'accepted_at'])
    elif submission.current_status == ManuscriptSubmission.STATUS_REVISION_SUBMITTED:
        transition_status(
            submission,
            ManuscriptSubmission.STATUS_UNDER_REVIEW,
            editor_user,
            notes='Editor meninjau ulang berkas revisi penulis.',
        )

    review = EditorialReview.objects.create(
        submission=submission,
        reviewer=editor_user,
        manuscript_version=submission.latest_version,
        decision=decision,
        review_note=review_note.strip(),
        internal_note=internal_note.strip(),
    )

    is_revision = decision in (EditorialReview.RECOMMENDATION_MINOR, EditorialReview.RECOMMENDATION_MAJOR)
    notify_editor_review_submitted(review, notify_author_email=not is_revision)

    if is_revision:
        transition_status(
            submission,
            ManuscriptSubmission.STATUS_REVISION_REQUIRED,
            editor_user,
            notes=f'Editor meminta revisi ({review.get_decision_display()}).',
            send_status_email=False,
        )
        latest_hist = submission.history.order_by('-id').first()
        notify_revision_required(
            submission,
            editor_user,
            note=review.review_note,
            history_id=latest_hist.id if latest_hist else None,
        )
    else:
        SubmissionHistory.objects.create(
            submission=submission,
            old_status=submission.current_status,
            new_status=submission.current_status,
            changed_by=editor_user,
            notes=f'Editor mengirim rekomendasi final: {review.get_decision_display()} (menunggu keputusan Publisher).',
        )

    record_activity(
        editor_user,
        'SUBMIT_EDITORIAL_REVIEW',
        target_type='ManuscriptSubmission',
        target_label=submission.submission_code,
        description=f'Editor mengirim review dengan rekomendasi: {review.get_decision_display()}.',
    )
    return review


@transaction.atomic
def make_final_editorial_decision(submission, publisher_user, target_status, note=''):
    """Execute Publisher final editorial & production lifecycle decision."""
    allowed_final = {
        ManuscriptSubmission.STATUS_ACCEPTED,
        ManuscriptSubmission.STATUS_REJECTED,
        ManuscriptSubmission.STATUS_IN_PRODUCTION,
        ManuscriptSubmission.STATUS_PUBLISHED,
    }
    if target_status not in allowed_final:
        raise InvalidStatusTransition('Keputusan editorial tidak valid.')

    if target_status == ManuscriptSubmission.STATUS_REJECTED:
        if not note.strip():
            raise ValidationError('Alasan penolakan editorial wajib diisi.')
        submission.rejection_reason = note.strip()

    if note.strip():
        submission.editorial_decision_note = note.strip()
    submission.save(update_fields=['rejection_reason', 'editorial_decision_note', 'updated_at'])

    if target_status in (ManuscriptSubmission.STATUS_ACCEPTED, ManuscriptSubmission.STATUS_REJECTED):
        EditorAssignment.objects.filter(
            submission=submission,
            status=EditorAssignment.STATUS_ACCEPTED,
        ).update(status=EditorAssignment.STATUS_COMPLETED, completed_at=timezone.now())

    transition_status(
        submission,
        target_status,
        publisher_user,
        notes=note.strip() or f'Keputusan editorial Penerbit: {target_status}.',
    )
    record_activity(
        publisher_user,
        f'EDITORIAL_DECISION_{target_status}',
        target_type='ManuscriptSubmission',
        target_label=submission.submission_code,
        description=f'Penerbit menetapkan status "{target_status}" pada "{submission.title}".',
    )
    return submission


def user_can_access_submission_files(user, submission):
    """Server-side authorization check for downloading manuscript versions."""
    if not getattr(user, 'is_authenticated', False):
        return False
    if user.is_superuser or user.role == User.Role.ADMIN:
        return True
    if user.role == User.Role.PUBLISHER and user.has_perm('accounts.manage_publisher_data'):
        return True
    if submission.author_id == user.id:
        return True
    if user.role == User.Role.EDITOR and submission.assigned_editor_id == user.id:
        return True
    return False
