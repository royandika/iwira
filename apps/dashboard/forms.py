from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils.text import slugify

from apps.catalog.models import Book, BookCategory, validate_isbn_value
from apps.communication.models import ContactMessage, EditorialMessage
from apps.communication.services import accessible_submissions_for_user
from apps.communication.validators import validate_message_attachment
from apps.content.models import Announcement
from apps.publisher.models import AuthorGuideline, PublisherProfile, PublishingService
from apps.submission.models import EditorialReview, ManuscriptSubmission
from apps.submission.validators import validate_manuscript_file

User = get_user_model()

TAILADMIN_INPUT_CLASS = (
    'h-11 w-full rounded-[10px] border border-gray-300 bg-white px-4 py-2.5 text-sm '
    'text-gray-800 shadow-theme-xs outline-hidden focus:border-brand-300 focus:ring-3 '
    'focus:ring-brand-500/10 dark:border-gray-700 dark:bg-gray-900 dark:text-white/90'
)

TAILADMIN_TEXTAREA_CLASS = (
    'w-full rounded-[10px] border border-gray-300 bg-white px-4 py-3 text-sm '
    'text-gray-800 shadow-theme-xs outline-hidden focus:border-brand-300 focus:ring-3 '
    'focus:ring-brand-500/10 dark:border-gray-700 dark:bg-gray-900 dark:text-white/90'
)

TAILADMIN_FILE_CLASS = (
    'block w-full rounded-[10px] border border-gray-300 bg-white px-3 py-2 text-sm '
    'text-gray-700 file:me-3 file:rounded-lg file:border-0 file:bg-brand-50 file:px-3 '
    'file:py-1.5 file:text-xs file:font-semibold file:text-brand-600 '
    'dark:border-gray-700 dark:bg-gray-900 dark:text-gray-300'
)

TAILADMIN_CHECKBOX_CLASS = (
    'h-4 w-4 rounded border-gray-300 text-brand-500 focus:ring-brand-500/20 '
    'dark:border-gray-700 dark:bg-gray-900'
)


class ManuscriptSubmissionForm(forms.ModelForm):
    """Formulir pengajuan atau pembaruan draft naskah oleh Author."""

    manuscript_file = forms.FileField(
        label='Unggah Berkas Naskah (.pdf, .doc, .docx — maks. 15 MB)',
        required=False,
        validators=[validate_manuscript_file],
        widget=forms.ClearableFileInput(attrs={'class': TAILADMIN_FILE_CLASS, 'accept': '.pdf,.doc,.docx'}),
    )
    author_note = forms.CharField(
        label='Catatan Versi Naskah (Opsional)',
        required=False,
        widget=forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 2, 'placeholder': 'Catatan singkat mengenai versi naskah yang diunggah...'}),
    )

    class Meta:
        model = ManuscriptSubmission
        fields = ['title', 'subtitle', 'category', 'keywords', 'service_package', 'estimated_pages', 'synopsis']
        widgets = {
            'title': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Judul lengkap naskah buku'}),
            'subtitle': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Subjudul (opsional)'}),
            'category': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'keywords': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: kecerdasan buatan, metodologi riset, buku ajar'}),
            'service_package': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'estimated_pages': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 20}),
            'synopsis': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 5, 'placeholder': 'Abstrak atau ringkasan isi naskah, sasaran pembaca, dan keunikan buku...'}),
        }


class ManuscriptRevisionForm(forms.Form):
    """Formulir pengajuan revisi naskah oleh Author dengan versi file baru."""

    manuscript_file = forms.FileField(
        label='Berkas Revisi Terbaru (.pdf, .doc, .docx — maks. 15 MB)',
        required=True,
        validators=[validate_manuscript_file],
        widget=forms.ClearableFileInput(attrs={'class': TAILADMIN_FILE_CLASS, 'accept': '.pdf,.doc,.docx'}),
    )
    author_note = forms.CharField(
        label='Ringkasan Perbaikan / Revisi',
        required=True,
        widget=forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3, 'placeholder': 'Jelaskan poin perbaikan yang telah dilakukan...'}),
    )


class PublisherScreeningForm(forms.Form):
    """Formulir keputusan screening kelengkapan oleh Publisher."""

    ACTION_CHOICES = [
        ('start_screening', 'Mulai Screening'),
        ('approve_screening', 'Setujui Kelengkapan'),
        ('request_revision', 'Minta Perbaikan Kelengkapan'),
        ('reject', 'Tolak Submission'),
    ]
    action = forms.ChoiceField(
        label='Tindakan Screening',
        choices=ACTION_CHOICES,
        widget=forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
    )
    note = forms.CharField(
        label='Catatan Screening / Alasan Penolakan',
        required=False,
        widget=forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3, 'placeholder': 'Wajib diisi bila meminta perbaikan atau menolak submission...'}),
    )


class AssignEditorForm(forms.Form):
    """Formulir penugasan atau penggantian editor oleh Publisher atau Admin."""

    assigned_editor = forms.ModelChoiceField(
        label='Pilih Editor',
        queryset=User.objects.none(),
        widget=forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
    )
    assignment_note = forms.CharField(
        label='Instruksi Penugasan (Opsional)',
        required=False,
        widget=forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 2, 'placeholder': 'Instruksi atau tenggat telaah untuk editor...'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_editor'].queryset = User.objects.filter(
            role=User.Role.EDITOR,
            is_active=True,
        ).order_by('first_name', 'email')


class EditorAssignmentResponseForm(forms.Form):
    """Formulir penerimaan atau penolakan penugasan oleh Editor."""

    DECISION_CHOICES = [
        ('accept', 'Terima Penugasan'),
        ('decline', 'Tolak Penugasan'),
    ]
    decision = forms.ChoiceField(
        label='Respon Penugasan',
        choices=DECISION_CHOICES,
        widget=forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
    )
    response_note = forms.CharField(
        label='Catatan / Alasan Penolakan',
        required=False,
        widget=forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 2, 'placeholder': 'Wajib diisi jika menolak penugasan...'}),
    )


class EditorialReviewForm(forms.ModelForm):
    """Formulir catatan review editor yang memisahkan catatan penulis dan catatan internal."""

    class Meta:
        model = EditorialReview
        fields = ['decision', 'review_note', 'internal_note']
        widgets = {
            'decision': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'review_note': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 4, 'placeholder': 'Catatan konstruktif untuk dibaca oleh Author...'}),
            'internal_note': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3, 'placeholder': 'Catatan rahasia internal Editor/Publisher (tidak tampil ke Author)...'}),
        }


class FinalEditorialDecisionForm(forms.Form):
    """Formulir keputusan editorial final & progres produksi oleh Publisher."""

    DECISION_CHOICES = [
        (ManuscriptSubmission.STATUS_ACCEPTED, 'Terima Naskah (Accepted)'),
        (ManuscriptSubmission.STATUS_REJECTED, 'Tolak Naskah (Rejected)'),
        (ManuscriptSubmission.STATUS_IN_PRODUCTION, 'Lanjut ke Produksi (In Production)'),
        (ManuscriptSubmission.STATUS_PUBLISHED, 'Tandai Terbit (Published)'),
    ]
    target_status = forms.ChoiceField(
        label='Keputusan Editorial Final',
        choices=DECISION_CHOICES,
        widget=forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
    )
    decision_note = forms.CharField(
        label='Catatan Keputusan Editorial',
        required=False,
        widget=forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3, 'placeholder': 'Wajib diisi jika menolak naskah...'}),
    )


class ConversationMessageForm(forms.Form):
    """Formulir pengiriman pesan pada utas percakapan submission dengan lampiran tervalidasi."""

    submission = forms.ModelChoiceField(
        label='Pilih Pengajuan Naskah',
        queryset=ManuscriptSubmission.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
    )
    body = forms.CharField(
        label='Pesan',
        widget=forms.Textarea(
            attrs={
                'class': TAILADMIN_TEXTAREA_CLASS,
                'rows': 3,
                'placeholder': 'Tulis pesan atau tanggapan Anda terkait naskah ini...',
            }
        ),
    )
    attachment = forms.FileField(
        label='Lampiran Opsional (.pdf, .doc, .docx, .png, .jpg, .txt — maks. 10 MB)',
        required=False,
        validators=[validate_message_attachment],
        widget=forms.ClearableFileInput(
            attrs={'class': TAILADMIN_FILE_CLASS, 'accept': '.pdf,.doc,.docx,.png,.jpg,.jpeg,.txt'}
        ),
    )

    def __init__(self, *args, user=None, fixed_submission=None, **kwargs):
        super().__init__(*args, **kwargs)
        if fixed_submission is not None:
            self.fields['submission'].queryset = ManuscriptSubmission.objects.filter(pk=fixed_submission.pk)
            self.fields['submission'].initial = fixed_submission.pk
            self.fields['submission'].widget = forms.HiddenInput()
        elif user is not None:
            self.fields['submission'].queryset = accessible_submissions_for_user(user)
            self.fields['submission'].required = True


class EditorialMessageForm(forms.ModelForm):
    """Formulir kirim pesan redaksi di dalam dashboard."""

    class Meta:
        model = EditorialMessage
        fields = ['recipient', 'submission', 'subject', 'body']
        widgets = {
            'recipient': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'submission': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'subject': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Subjek pesan atau koordinasi naskah'}),
            'body': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 4, 'placeholder': 'Tulis pesan Anda...'}),
        }

    def __init__(self, *args, sender=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['submission'].required = False
        if sender is not None:
            self.fields['recipient'].queryset = (
                User.objects.filter(is_active=True)
                .exclude(pk=sender.pk)
                .order_by('role', 'first_name', 'email')
            )
            if sender.role == User.Role.AUTHOR:
                self.fields['submission'].queryset = ManuscriptSubmission.objects.filter(author=sender)
            elif sender.role == User.Role.EDITOR:
                self.fields['submission'].queryset = ManuscriptSubmission.objects.filter(assigned_editor=sender)
            else:
                self.fields['submission'].queryset = ManuscriptSubmission.objects.all()
        else:
            self.fields['recipient'].queryset = User.objects.filter(is_active=True)
            self.fields['submission'].queryset = ManuscriptSubmission.objects.filter(Q(pk__isnull=False))


# ---------------------------------------------------------------------------
# Publisher Content Management Forms
# ---------------------------------------------------------------------------

class PublisherProfileForm(forms.ModelForm):
    """Formulir pembaruan profil kelembagaan Penerbit Iwira."""

    class Meta:
        model = PublisherProfile
        fields = [
            'imprint_name',
            'legal_name',
            'tagline',
            'philosophy',
            'email',
            'phone',
            'city',
            'nib_status',
            'perpusnas_status',
            'description',
            'vision',
            'missions_text',
        ]
        widgets = {
            'imprint_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'legal_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'tagline': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'philosophy': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'email': forms.EmailInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'phone': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'city': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'nib_status': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'perpusnas_status': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'description': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3}),
            'vision': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3}),
            'missions_text': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 4}),
        }


class BookCategoryForm(forms.ModelForm):
    """Formulir CRUD kategori buku."""

    class Meta:
        model = BookCategory
        fields = ['name', 'slug', 'description', 'display_order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: Sains & Teknologi'}),
            'slug': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Kosongkan untuk generate otomatis'}),
            'description': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3}),
            'display_order': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0}),
            'is_active': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
        }

    def clean_slug(self):
        raw = self.cleaned_data.get('slug', '').strip()
        if not raw:
            return ''
        normalized = slugify(raw)
        if not normalized:
            raise forms.ValidationError('Slug hanya boleh berisi huruf, angka, atau tanda hubung.')
        if BookCategory.objects.filter(slug=normalized).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Slug kategori ini sudah digunakan.')
        return normalized


class BookForm(forms.ModelForm):
    """Formulir CRUD buku dengan validasi ISBN opsional saat DRAFT dan unik jika diisi."""

    class Meta:
        model = Book
        fields = [
            'title',
            'subtitle',
            'slug',
            'isbn',
            'e_isbn',
            'author',
            'category',
            'description',
            'cover',
            'publication_year',
            'pages',
            'format',
            'price',
            'ebook_price',
            'publication_status',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Judul lengkap buku'}),
            'subtitle': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Subjudul (opsional)'}),
            'slug': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Kosongkan untuk generate otomatis dari judul'}),
            'isbn': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Opsional untuk DRAFT, contoh: 978-602-441-123-7'}),
            'e_isbn': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Opsional'}),
            'author': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama penulis lengkap beserta gelar'}),
            'category': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'description': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 4}),
            'cover': forms.ClearableFileInput(attrs={'class': TAILADMIN_FILE_CLASS, 'accept': 'image/*'}),
            'publication_year': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 1900, 'max': 2100}),
            'pages': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 1}),
            'format': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'price': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0, 'step': '100'}),
            'ebook_price': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0, 'step': '100'}),
            'publication_status': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = BookCategory.objects.filter(
            Q(is_active=True) | Q(pk=self.instance.category_id)
        ).order_by('display_order', 'name')

    def clean_slug(self):
        raw = self.cleaned_data.get('slug', '').strip()
        if not raw:
            return ''
        normalized = slugify(raw)
        if not normalized:
            raise forms.ValidationError('Slug buku tidak valid.')
        if Book.objects.filter(slug=normalized).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Slug buku ini sudah digunakan.')
        return normalized

    def clean_isbn(self):
        raw = (self.cleaned_data.get('isbn') or '').strip()
        if not raw:
            return None
        return validate_isbn_value(raw)


class AnnouncementForm(forms.ModelForm):
    """Formulir CRUD pengumuman dengan jadwal publikasi dan unggah gambar."""

    scheduled_for = forms.DateTimeField(
        label='Jadwal Publikasi (Opsional)',
        required=False,
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local', 'class': TAILADMIN_INPUT_CLASS},
        ),
    )

    class Meta:
        model = Announcement
        fields = [
            'title',
            'slug',
            'category',
            'author_name',
            'excerpt',
            'content',
            'cover_image',
            'is_published',
            'scheduled_for',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Judul pengumuman atau informasi redaksi'}),
            'slug': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Kosongkan untuk generate otomatis'}),
            'category': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Pengumuman Redaksi / Info ISBN'}),
            'author_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'excerpt': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 2}),
            'content': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 5}),
            'cover_image': forms.ClearableFileInput(attrs={'class': TAILADMIN_FILE_CLASS, 'accept': 'image/*'}),
            'is_published': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
        }

    def clean_slug(self):
        raw = self.cleaned_data.get('slug', '').strip()
        if not raw:
            return ''
        normalized = slugify(raw)
        if not normalized:
            raise forms.ValidationError('Slug pengumuman tidak valid.')
        if Announcement.objects.filter(slug=normalized).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Slug pengumuman ini sudah digunakan.')
        return normalized


class PublishingServiceForm(forms.ModelForm):
    """Formulir CRUD layanan penerbitan."""

    class Meta:
        model = PublishingService
        fields = ['name', 'slug', 'badge', 'description', 'price', 'features_text', 'display_order', 'is_published']
        widgets = {
            'name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama paket atau layanan penerbitan'}),
            'slug': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Kosongkan untuk generate otomatis'}),
            'badge': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: Akademisi & Peneliti'}),
            'description': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3}),
            'price': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0, 'step': '1000', 'placeholder': 'Opsional'}),
            'features_text': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 4, 'placeholder': 'Satu keunggulan layanan per baris (opsional)'}),
            'display_order': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0}),
            'is_published': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
        }

    def clean_slug(self):
        raw = self.cleaned_data.get('slug', '').strip()
        if not raw:
            return ''
        normalized = slugify(raw)
        if PublishingService.objects.filter(slug=normalized).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Slug layanan ini sudah digunakan.')
        return normalized


class AuthorGuidelineForm(forms.ModelForm):
    """Formulir CRUD panduan penulis."""

    class Meta:
        model = AuthorGuideline
        fields = ['title', 'slug', 'section_group', 'summary', 'content', 'display_order', 'is_published']
        widgets = {
            'title': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Judul bagian panduan penulis'}),
            'slug': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Kosongkan untuk generate otomatis'}),
            'section_group': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'summary': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Ringkasan singkat (opsional)'}),
            'content': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 5, 'placeholder': 'Isi panduan atau daftar poin (satu poin per baris)'}),
            'display_order': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0}),
            'is_published': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
        }

    def clean_slug(self):
        raw = self.cleaned_data.get('slug', '').strip()
        if not raw:
            return ''
        normalized = slugify(raw)
        if AuthorGuideline.objects.filter(slug=normalized).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Slug panduan ini sudah digunakan.')
        return normalized


class ContactMessageStatusForm(forms.ModelForm):
    """Pembaruan status tindak lanjut pesan kontak publik."""

    class Meta:
        model = ContactMessage
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
        }
