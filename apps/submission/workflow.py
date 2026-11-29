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
        ManuscriptSubmission.STATUS_WITHDRAWN,
    },
    ManuscriptSubmission.STATUS_SUBMITTED: {
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_REVISION_REQUIRED,
        ManuscriptSubmission.STATUS_REJECTED,
        ManuscriptSubmission.STATUS_WITHDRAWN,
    },
    ManuscriptSubmission.STATUS_ASSIGNED: {
        ManuscriptSubmission.STATUS_IN_REVIEW,
        ManuscriptSubmission.STATUS_SUBMITTED,
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_REJECTED,
    },
    ManuscriptSubmission.STATUS_IN_REVIEW: {
        ManuscriptSubmission.STATUS_REVISION_REQUIRED,
        ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
        ManuscriptSubmission.STATUS_REJECTED,
        ManuscriptSubmission.STATUS_ASSIGNED,
    },
    ManuscriptSubmission.STATUS_REVISION_REQUIRED: {
        ManuscriptSubmission.STATUS_RESUBMITTED,
        ManuscriptSubmission.STATUS_REJECTED,
    },
    ManuscriptSubmission.STATUS_RESUBMITTED: {
        ManuscriptSubmission.STATUS_IN_REVIEW,
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_REJECTED,
    },
    ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED: set(),
    ManuscriptSubmission.STATUS_REJECTED: set(),
    ManuscriptSubmission.STATUS_WITHDRAWN: set(),
}


def can_transition(old_status, new_status):
    return new_status in ALLOWED_TRANSITIONS.get(old_status, set())


def _is_admin(actor):
    return bool(getattr(actor, 'is_authenticated', False) and (actor.is_superuser or actor.role == User.Role.ADMIN))


def _is_publisher(actor):
    return bool(
        getattr(actor, 'is_authenticated', False)
        and actor.role == User.Role.PUBLISHER
        and actor.is_active
    )


def _is_assigned_editor(actor, submission):
    return bool(
        getattr(actor, 'is_authenticated', False)
        and actor.role == User.Role.EDITOR
        and actor.is_active
        and submission.assigned_editor_id == actor.id
    )


def _is_submission_author(actor, submission):
    return bool(
        getattr(actor, 'is_authenticated', False)
        and submission.author_id == actor.id
    )


def _assert_transition_role(submission, old_status, new_status, actor):
    """Enforce role and ownership authorization per editorial status transition."""
    if _is_admin(actor):
        return
    if not getattr(actor, 'is_authenticated', False):
        raise PermissionDenied('Autentikasi diperlukan untuk mengubah status submission.')

    if new_status in (
        ManuscriptSubmission.STATUS_SUBMITTED,
        ManuscriptSubmission.STATUS_WITHDRAWN,
    ) and old_status in (ManuscriptSubmission.STATUS_DRAFT, ManuscriptSubmission.STATUS_SUBMITTED):
        if _is_submission_author(actor, submission):
            return
        raise PermissionDenied('Hanya penulis pemilik naskah yang dapat mengajukan atau menarik submission ini.')

    if new_status == ManuscriptSubmission.STATUS_RESUBMITTED:
        if _is_submission_author(actor, submission):
            return
        raise PermissionDenied('Hanya penulis pemilik naskah yang dapat mengirim ulang revisi.')

    if new_status == ManuscriptSubmission.STATUS_ASSIGNED:
        if _is_publisher(actor):
            return
        raise PermissionDenied('Hanya Penerbit atau Admin yang berwenang menunjuk editor.')

    if old_status == ManuscriptSubmission.STATUS_ASSIGNED and new_status == ManuscriptSubmission.STATUS_SUBMITTED:
        if _is_assigned_editor(actor, submission) or _is_publisher(actor):
            return
        raise PermissionDenied('Hanya editor yang ditugaskan atau Penerbit yang dapat membatalkan penugasan.')

    if new_status == ManuscriptSubmission.STATUS_IN_REVIEW:
        if _is_assigned_editor(actor, submission):
            return
        raise PermissionDenied('Hanya editor yang ditugaskan yang dapat memulai telaah naskah.')

    if new_status == ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED:
        if _is_assigned_editor(actor, submission):
            return
        raise PermissionDenied('Hanya editor yang ditugaskan yang dapat memberikan rekomendasi diterima.')

    if new_status == ManuscriptSubmission.STATUS_REVISION_REQUIRED:
        if old_status == ManuscriptSubmission.STATUS_SUBMITTED and _is_publisher(actor):
            return
        if old_status == ManuscriptSubmission.STATUS_IN_REVIEW and (
            _is_assigned_editor(actor, submission) or _is_publisher(actor)
        ):
            return
        raise PermissionDenied('Anda tidak memiliki izin untuk meminta revisi pada tahap ini.')

    if new_status == ManuscriptSubmission.STATUS_REJECTED:
        if _is_publisher(actor):
            return
        if old_status == ManuscriptSubmission.STATUS_IN_REVIEW and _is_assigned_editor(actor, submission):
            return
        raise PermissionDenied('Anda tidak memiliki izin untuk menolak submission ini.')

    raise PermissionDenied('Peran Anda tidak diizinkan melakukan transisi status ini.')


@transaction.atomic
def transition_status(submission, new_status, actor, notes='', send_status_email=True):
    """Validate status transition and actor role server-side, persist, write SubmissionHistory, and notify author."""
    old_status = submission.current_status
    if not can_transition(old_status, new_status):
        raise InvalidStatusTransition(
            f'Transisi status dari "{old_status}" ke "{new_status}" tidak diizinkan.'
        )
    _assert_transition_role(submission, old_status, new_status, actor)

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
    """Upload a new manuscript version and move REVISION_REQUIRED -> RESUBMITTED."""
    if submission.author_id != author.id and not _is_admin(author):
        raise PermissionDenied('Anda tidak berhak mengirim revisi untuk naskah ini.')
    if submission.current_status != ManuscriptSubmission.STATUS_REVISION_REQUIRED:
        raise InvalidStatusTransition('Revisi hanya dapat dikirim saat status submission berada pada REVISION_REQUIRED.')

    version = add_manuscript_version(submission, uploaded_file, author, author_note=author_note)
    transition_status(
        submission,
        ManuscriptSubmission.STATUS_RESUBMITTED,
        author,
        notes=f'Penulis mengirim berkas revisi v{version.version_number}. {author_note}'.strip(),
    )
    notify_revision_submitted(version)
    return version


@transaction.atomic
def withdraw_author_submission(submission, author, note=''):
    """Allow the owning Author (or Admin) to withdraw a submission in DRAFT or SUBMITTED status."""
    if submission.author_id != author.id and not _is_admin(author):
        raise PermissionDenied('Anda hanya dapat menarik pengajuan naskah milik sendiri.')
    if submission.current_status not in (
        ManuscriptSubmission.STATUS_DRAFT,
        ManuscriptSubmission.STATUS_SUBMITTED,
    ):
        raise InvalidStatusTransition(
            'Naskah hanya dapat ditarik (withdraw) saat masih berstatus DRAFT atau SUBMITTED.'
        )

    clean_note = (note or '').strip() or 'Penulis menarik pengajuan naskah dari antrean redaksi.'
    transition_status(
        submission,
        ManuscriptSubmission.STATUS_WITHDRAWN,
        author,
        notes=clean_note,
        send_status_email=False,
    )
    record_activity(
        author,
        'WITHDRAW_SUBMISSION',
        target_type='ManuscriptSubmission',
        target_label=submission.submission_code,
        description=f'Author menarik pengajuan "{submission.title}".',
    )
    return submission


@transaction.atomic
def publisher_screening_action(submission, publisher_user, action, note=''):
    """Execute Publisher screening decision (approve completeness, request revision, or reject)."""
    if not (_is_publisher(publisher_user) or _is_admin(publisher_user)):
        raise PermissionDenied('Hanya Penerbit atau Admin yang dapat melakukan screening submission.')

    if action == 'approve_screening':
        if submission.current_status != ManuscriptSubmission.STATUS_SUBMITTED:
            raise InvalidStatusTransition('Aksi persetujuan screening hanya berlaku pada status SUBMITTED.')
        SubmissionHistory.objects.create(
            submission=submission,
            old_status=submission.current_status,
            new_status=submission.current_status,
            changed_by=publisher_user,
            notes=note.strip() or 'Kelengkapan naskah dinyatakan memenuhi syarat screening; siap ditugaskan ke editor.',
        )
        return submission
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
    if not (_is_publisher(assigned_by) or _is_admin(assigned_by)):
        raise PermissionDenied('Hanya Penerbit atau Admin yang berwenang menugaskan editor.')
    if editor_user.role != User.Role.EDITOR or not editor_user.is_active:
        raise ValidationError('Pengguna yang dipilih bukan Editor aktif.')
    if not can_transition(submission.current_status, ManuscriptSubmission.STATUS_ASSIGNED):
        raise InvalidStatusTransition(
            f'Tidak dapat menugaskan editor pada status "{submission.current_status}".'
        )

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
        if submission.current_status in (ManuscriptSubmission.STATUS_ASSIGNED, ManuscriptSubmission.STATUS_RESUBMITTED):
            transition_status(
                submission,
                ManuscriptSubmission.STATUS_IN_REVIEW,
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

    transition_status(
        submission,
        ManuscriptSubmission.STATUS_SUBMITTED,
        editor_user,
        notes=f'Editor {editor_user.display_name} menolak penugasan: {note.strip()}',
        send_status_email=False,
    )
    submission.assigned_editor = None
    submission.save(update_fields=['assigned_editor', 'updated_at'])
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
def start_editor_review(submission, editor_user, note=''):
    """Allow an assigned Editor (without pending confirmation) to transition ASSIGNED/RESUBMITTED -> IN_REVIEW."""
    is_admin = _is_admin(editor_user)
    if not is_admin and (editor_user.role != User.Role.EDITOR or submission.assigned_editor_id != editor_user.id):
        raise PermissionDenied('Hanya editor yang ditugaskan yang dapat memulai telaah naskah.')
    if submission.current_status not in (
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_RESUBMITTED,
    ):
        raise InvalidStatusTransition(
            f'Start Review hanya dapat dijalankan saat status ASSIGNED atau RESUBMITTED (saat ini: {submission.current_status}).'
        )
    active = submission.active_assignment
    if active and active.editor_id == editor_user.id and active.status == EditorAssignment.STATUS_PENDING:
        active.status = EditorAssignment.STATUS_ACCEPTED
        active.accepted_at = timezone.now()
        active.save(update_fields=['status', 'accepted_at'])
    transition_status(
        submission,
        ManuscriptSubmission.STATUS_IN_REVIEW,
        editor_user,
        notes=note.strip() or f'Editor {editor_user.display_name} memulai telaah naskah.',
    )
    record_activity(
        editor_user,
        'START_EDITORIAL_REVIEW',
        target_type='ManuscriptSubmission',
        target_label=submission.submission_code,
        description=f'Editor memulai telaah naskah "{submission.title}".',
    )
    return submission


@transaction.atomic
def submit_editor_review(submission, editor_user, decision, review_note, internal_note=''):
    """Save EditorialReview and transition status cleanly along the editorial lifecycle."""
    is_admin = _is_admin(editor_user)
    if not is_admin and (editor_user.role != User.Role.EDITOR or submission.assigned_editor_id != editor_user.id):
        raise PermissionDenied('Hanya editor yang ditugaskan yang dapat mengirim review untuk naskah ini.')

    if submission.current_status not in (
        ManuscriptSubmission.STATUS_ASSIGNED,
        ManuscriptSubmission.STATUS_IN_REVIEW,
        ManuscriptSubmission.STATUS_RESUBMITTED,
    ):
        raise InvalidStatusTransition(
            f'Review editor tidak dapat dikirim saat status submission "{submission.current_status}".'
        )

    if submission.current_status == ManuscriptSubmission.STATUS_ASSIGNED:
        transition_status(
            submission,
            ManuscriptSubmission.STATUS_IN_REVIEW,
            editor_user,
            notes='Editor memulai telaah naskah.',
        )
        active = submission.active_assignment
        if active and active.editor_id == editor_user.id and active.status == EditorAssignment.STATUS_PENDING:
            active.status = EditorAssignment.STATUS_ACCEPTED
            active.accepted_at = timezone.now()
            active.save(update_fields=['status', 'accepted_at'])
    elif submission.current_status == ManuscriptSubmission.STATUS_RESUBMITTED:
        transition_status(
            submission,
            ManuscriptSubmission.STATUS_IN_REVIEW,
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
    elif decision == EditorialReview.RECOMMENDATION_ACCEPT:
        EditorAssignment.objects.filter(
            submission=submission,
            status=EditorAssignment.STATUS_ACCEPTED,
        ).update(status=EditorAssignment.STATUS_COMPLETED, completed_at=timezone.now())
        transition_status(
            submission,
            ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
            editor_user,
            notes='Editor merekomendasikan naskah diterima.',
        )
    elif decision == EditorialReview.RECOMMENDATION_REJECT:
        EditorAssignment.objects.filter(
            submission=submission,
            status=EditorAssignment.STATUS_ACCEPTED,
        ).update(status=EditorAssignment.STATUS_COMPLETED, completed_at=timezone.now())
        submission.rejection_reason = review.review_note
        submission.save(update_fields=['rejection_reason', 'updated_at'])
        transition_status(
            submission,
            ManuscriptSubmission.STATUS_REJECTED,
            editor_user,
            notes='Editor menolak submission pada tahap review.',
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
    """Execute Publisher editorial rejection (editorial lifecycle only; production/publication live elsewhere)."""
    if not (_is_publisher(publisher_user) or _is_admin(publisher_user)):
        raise PermissionDenied('Hanya Penerbit atau Admin yang dapat menetapkan keputusan penolakan redaksi.')
    if target_status != ManuscriptSubmission.STATUS_REJECTED:
        raise InvalidStatusTransition(
            'Status production/publication tidak dikelola pada ManuscriptSubmission.'
        )

    if not note.strip():
        raise ValidationError('Alasan penolakan editorial wajib diisi.')

    submission.rejection_reason = note.strip()
    submission.editorial_decision_note = note.strip()
    submission.save(update_fields=['rejection_reason', 'editorial_decision_note', 'updated_at'])

    EditorAssignment.objects.filter(
        submission=submission,
        status__in=[EditorAssignment.STATUS_PENDING, EditorAssignment.STATUS_ACCEPTED],
    ).update(status=EditorAssignment.STATUS_COMPLETED, completed_at=timezone.now())

    transition_status(
        submission,
        ManuscriptSubmission.STATUS_REJECTED,
        publisher_user,
        notes=f'Ditolak redaksi: {note.strip()}',
    )
    record_activity(
        publisher_user,
        'EDITORIAL_DECISION_REJECTED',
        target_type='ManuscriptSubmission',
        target_label=submission.submission_code,
        description=f'Penerbit menolak submission "{submission.title}".',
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
