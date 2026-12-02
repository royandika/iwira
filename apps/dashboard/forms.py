from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils.text import slugify

from apps.catalog.models import (
    Book,
    BookAuthor,
    BookCategory,
    CatalogListing,
    CatalogListingChannel,
    Publication,
    SalesChannel,
    ensure_default_sales_channels,
    validate_isbn_value,
)
from apps.communication.models import ContactMessage, EditorialMessage
from apps.communication.services import accessible_submissions_for_user
from apps.communication.validators import validate_message_attachment
from apps.content.models import Article
from apps.publisher.models import PublisherProfile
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
    """Formulir keputusan penolakan editorial oleh Publisher (khusus lifecycle editorial)."""

    DECISION_CHOICES = [
        (ManuscriptSubmission.STATUS_REJECTED, 'Tolak Naskah (Rejected)'),
    ]
    target_status = forms.ChoiceField(
        label='Tindakan Penolakan Redaksi',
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
    """Formulir identitas bibliografi master buku & relasi penulis (BookAuthor)."""

    author = forms.CharField(
        label='Penulis Utama',
        max_length=200,
        required=True,
        widget=forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama penulis utama beserta gelar'}),
    )
    co_authors_text = forms.CharField(
        label='Penulis Pendamping / Editor (Opsional)',
        required=False,
        help_text='Satu per baris: Nama Penulis | CO_AUTHOR / EDITOR / CONTRIBUTOR',
        widget=forms.Textarea(attrs={
            'class': TAILADMIN_TEXTAREA_CLASS,
            'rows': 2,
            'data-quill-skip': 'true',
            'placeholder': 'Contoh:\nDr. Sari Lestari | CO_AUTHOR',
        }),
    )

    class Meta:
        model = Book
        fields = [
            'title',
            'subtitle',
            'slug',
            'category',
            'cover',
            'description',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Judul lengkap buku'}),
            'subtitle': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Subjudul (opsional)'}),
            'slug': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Kosongkan untuk generate otomatis dari judul'}),
            'category': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'cover': forms.ClearableFileInput(attrs={'class': TAILADMIN_FILE_CLASS, 'accept': 'image/*'}),
            'description': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = BookCategory.objects.filter(
            Q(is_active=True) | Q(pk=self.instance.category_id)
        ).order_by('display_order', 'name')
        if self.instance and self.instance.pk:
            authors = list(self.instance.ordered_authors)
            if authors:
                self.fields['author'].initial = authors[0].display_name
                if len(authors) > 1:
                    self.fields['co_authors_text'].initial = '\n'.join(
                        f'{item.display_name} | {item.role}' for item in authors[1:]
                    )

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

    def sync_book_authors(self, book):
        primary_name = (self.cleaned_data.get('author') or '').strip()
        existing_primary = book.book_authors.filter(role=BookAuthor.ROLE_PRIMARY).order_by('display_order', 'id').first()
        if existing_primary:
            existing_primary.author_name = primary_name
            existing_primary.display_order = 1
            existing_primary.save(update_fields=['author_name', 'display_order'])
            keep_ids = {existing_primary.pk}
        else:
            primary_obj = BookAuthor.objects.create(
                book=book,
                author_name=primary_name,
                role=BookAuthor.ROLE_PRIMARY,
                display_order=1,
            )
            keep_ids = {primary_obj.pk}

        valid_roles = {code for code, _ in BookAuthor.ROLE_CHOICES}
        raw_co = (self.cleaned_data.get('co_authors_text') or '').strip()
        if raw_co or 'co_authors_text' in self.changed_data or not book.pk:
            book.book_authors.exclude(pk__in=keep_ids).delete()
            order_num = 2
            for line in raw_co.splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split('|', 1)]
                co_name = parts[0]
                co_role = parts[1].upper() if len(parts) > 1 and parts[1].upper() in valid_roles else BookAuthor.ROLE_CO_AUTHOR
                if co_name:
                    BookAuthor.objects.create(
                        book=book,
                        author_name=co_name,
                        role=co_role,
                        display_order=order_num,
                    )
                    order_num += 1

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        with transaction.atomic():
            book = super().save(commit=True)
            self.sync_book_authors(book)
        return book


class PublicationForm(forms.ModelForm):
    """Formulir data produksi, legalitas ISBN, fisik cetakan, dan lifecycle Publication."""

    publication_cover = forms.ImageField(
        label='Sampul Final Publikasi (Opsional / Override)',
        required=False,
        help_text='Kosongkan untuk tetap memakai gambar sampul utama dari Book.cover.',
        widget=forms.ClearableFileInput(attrs={'class': TAILADMIN_FILE_CLASS, 'accept': 'image/*'}),
    )

    class Meta:
        model = Publication
        fields = [
            'isbn',
            'e_isbn',
            'edition',
            'publication_year',
            'publication_date',
            'pages',
            'width',
            'height',
            'format',
            'paper',
            'production_status',
            'production_notes',
        ]
        widgets = {
            'isbn': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: 978-602-441-123-7'}),
            'e_isbn': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Opsional'}),
            'edition': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'publication_year': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 1900, 'max': 2100}),
            'publication_date': forms.DateInput(attrs={'type': 'date', 'class': TAILADMIN_INPUT_CLASS}),
            'pages': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 1}),
            'width': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'step': '0.1', 'min': 1, 'placeholder': '15.5'}),
            'height': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'step': '0.1', 'min': 1, 'placeholder': '23.0'}),
            'format': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'paper': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'production_status': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'production_notes': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('edition', 'publication_date', 'width', 'height', 'format', 'paper', 'production_notes'):
            self.fields[name].required = False

    def clean_isbn(self):
        raw = (self.cleaned_data.get('isbn') or '').strip()
        if not raw:
            return None
        normalized = validate_isbn_value(raw)
        from apps.catalog.models import normalize_isbn

        compact = normalize_isbn(normalized)
        if Publication.objects.exclude(pk=self.instance.pk).filter(isbn_normalized=compact).exists():
            raise forms.ValidationError(f'Nomor ISBN "{normalized}" sudah terdaftar pada publikasi lain.')
        return normalized

    def clean_e_isbn(self):
        raw = (self.cleaned_data.get('e_isbn') or '').strip()
        if not raw:
            return ''
        normalized = validate_isbn_value(raw)
        from apps.catalog.models import normalize_isbn

        compact = normalize_isbn(normalized)
        if Publication.objects.exclude(pk=self.instance.pk).filter(e_isbn_normalized=compact).exists():
            raise forms.ValidationError(f'Nomor E-ISBN "{normalized}" sudah terdaftar pada publikasi lain.')
        return normalized

    def _post_clean(self):
        # Defer cross-model release completeness validation until views.py links Book + BookAuthor + Cover.
        self.instance._defer_release_completeness_check = True
        try:
            super()._post_clean()
        finally:
            self.instance._defer_release_completeness_check = False

    def save(self, commit=True):
        pub = super().save(commit=False)
        uploaded_pub_cover = self.cleaned_data.get('publication_cover')
        if uploaded_pub_cover:
            pub.cover = uploaded_pub_cover
        if not pub.edition:
            pub.edition = 'Cetakan Pertama'
        if not pub.format:
            if pub.width and pub.height:
                pub.format = f'{pub.width} x {pub.height} cm'
            else:
                pub.format = '15.5 x 23 cm (UNESCO)'
        if not pub.paper:
            pub.paper = 'Bookpaper 72 GSM / Art Carton 260 GSM'
        if commit:
            pub.save()
        return pub


def _parse_tuple_lines(raw_text, *, expected_parts, pad_defaults=()):
    """Parse structured multi-line text ('A | B | C') or JSON list into uniform lists."""
    text = (raw_text or '').strip()
    if not text:
        return []
    if text.startswith('['):
        import json

        try:
            loaded = json.loads(text)
            if isinstance(loaded, list):
                cleaned = []
                for item in loaded:
                    if isinstance(item, (list, tuple)) and len(item) >= expected_parts:
                        cleaned.append([str(part).strip() for part in item[:expected_parts]])
                return cleaned
        except (ValueError, TypeError):
            pass

    items = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [part.strip() for part in line.split('|', expected_parts - 1)]
        while len(parts) < expected_parts:
            idx = len(parts)
            fallback = pad_defaults[idx] if idx < len(pad_defaults) else ''
            parts.append(fallback)
        if any(parts):
            items.append(parts[:expected_parts])
    return items


class SalesChannelForm(forms.ModelForm):
    """Formulir penambahan atau pembaruan saluran penjualan (Shopee, Tokopedia, Website, Google Play Books, dll.)."""

    class Meta:
        model = SalesChannel
        fields = ['name', 'code', 'icon', 'display_order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: Google Play Books'}),
            'code': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Kosongkan untuk generate otomatis'}),
            'icon': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Opsional, misal: shop'}),
            'display_order': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0}),
            'is_active': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['code'].required = False
        self.fields['icon'].required = False


class CatalogListingForm(forms.ModelForm):
    """Formulir komersial & visibilitas CatalogListing beserta tautan SalesChannel dinamis."""

    highlights_text = forms.CharField(
        label='Nilai Tambah & Keunggulan Buku',
        required=False,
        help_text='Satu keunggulan per baris dengan format: Judul Keunggulan | Deskripsi',
        widget=forms.Textarea(attrs={
            'class': TAILADMIN_TEXTAREA_CLASS,
            'rows': 3,
            'data-quill-skip': 'true',
            'placeholder': 'Contoh:\nPendekatan Praktis Berbasis Riset | Memadukan teori dan studi kasus terapan.',
        }),
    )
    chapters_text = forms.CharField(
        label='Daftar Isi & Bab',
        required=False,
        help_text='Satu bab per baris dengan format: Bab 1 | Judul Bab | Deskripsi Singkat',
        widget=forms.Textarea(attrs={
            'class': TAILADMIN_TEXTAREA_CLASS,
            'rows': 4,
            'data-quill-skip': 'true',
            'placeholder': 'Contoh:\nBab 1 | Pendahuluan | Konsep dasar dan ruang lingkup pembahasan.',
        }),
    )

    class Meta:
        model = CatalogListing
        fields = [
            'is_visible',
            'featured',
            'display_order',
            'price',
            'ebook_price',
            'catalog_description',
            'pages_full',
            'paper',
            'format_note',
            'meta_description',
            'author_role',
            'author_bio',
            'author_slug',
        ]
        widgets = {
            'is_visible': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
            'featured': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
            'display_order': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0}),
            'price': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0, 'step': '100'}),
            'ebook_price': forms.NumberInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'min': 0, 'step': '100'}),
            'catalog_description': forms.Textarea(attrs={
                'class': TAILADMIN_TEXTAREA_CLASS,
                'rows': 3,
                'data-quill-skip': 'true',
                'placeholder': 'Kosongkan untuk menampilkan sinopsis utama dari Book.',
            }),
            'pages_full': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Contoh: xii + 214 Halaman'}),
            'paper': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'format_note': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Format Standar: 15.5 x 23 cm (UNESCO) | Bookpaper 72 GSM'}),
            'meta_description': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Ringkasan SEO halaman detail buku (maks. 255 karakter)'}),
            'author_role': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'author_bio': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 2}),
            'author_slug': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Opsional, misal: hendra-gunawan'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name not in ('is_visible', 'featured'):
                field.required = False

        ensure_default_sales_channels()
        self._sales_channels = list(SalesChannel.objects.filter(is_active=True).order_by('display_order', 'name'))
        existing_urls = {}
        if self.instance and self.instance.pk:
            existing_urls = {
                link.channel_id: link.url
                for link in self.instance.channel_links.select_related('channel').all()
                if link.is_active
            }
            self.fields['highlights_text'].initial = '\n'.join(
                ' | '.join(str(p) for p in item[:2])
                for item in (self.instance.highlights or [])
                if isinstance(item, (list, tuple)) and len(item) >= 2
            )
            self.fields['chapters_text'].initial = '\n'.join(
                ' | '.join(str(p) for p in item[:3])
                for item in (self.instance.chapters or [])
                if isinstance(item, (list, tuple)) and len(item) >= 3
            )

        self.channel_field_names = []
        for channel in self._sales_channels:
            fname = f'channel_url_{channel.code}'
            self.fields[fname] = forms.URLField(
                label=f'Link {channel.name}',
                required=False,
                initial=existing_urls.get(channel.pk, ''),
                widget=forms.URLInput(attrs={
                    'class': TAILADMIN_INPUT_CLASS,
                    'placeholder': f'https://... ({channel.name})',
                }),
            )
            self.channel_field_names.append((channel, fname))

    def channel_bound_fields(self):
        return [(channel, self[fname]) for channel, fname in self.channel_field_names]

    def clean_display_order(self):
        val = self.cleaned_data.get('display_order')
        return 0 if val is None else val

    def sync_channels(self, listing):
        for channel, fname in self.channel_field_names:
            raw_url = (self.cleaned_data.get(fname) or '').strip()
            if raw_url:
                link, _ = CatalogListingChannel.objects.get_or_create(
                    catalog_listing=listing,
                    channel=channel,
                    defaults={'url': raw_url, 'display_order': channel.display_order, 'is_active': True},
                )
                if link.url != raw_url or not link.is_active:
                    link.url = raw_url
                    link.is_active = True
                    link.save(update_fields=['url', 'is_active', 'updated_at'])
            else:
                CatalogListingChannel.objects.filter(catalog_listing=listing, channel=channel).delete()

    def save(self, commit=True):
        obj = super().save(commit=False)
        if not obj.paper and obj.publication_id:
            obj.paper = obj.publication.paper or 'Bookpaper 72 GSM / Art Carton 260 GSM'
        if not obj.author_role:
            obj.author_role = 'Penulis Mitra Penerbit Iwira'
        obj.highlights = _parse_tuple_lines(
            self.cleaned_data.get('highlights_text', ''),
            expected_parts=2,
            pad_defaults=('Keunggulan Buku', ''),
        )
        obj.chapters = _parse_tuple_lines(
            self.cleaned_data.get('chapters_text', ''),
            expected_parts=3,
            pad_defaults=('Bab', 'Judul Bab', ''),
        )
        if commit:
            with transaction.atomic():
                obj.save()
                self.sync_channels(obj)
        return obj


class ArticleForm(forms.ModelForm):
    """Formulir CRUD artikel dengan kategori terstruktur, jadwal publikasi, dan unggah gambar."""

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
        model = Article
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
            'title': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Judul artikel atau informasi redaksi'}),
            'slug': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Kosongkan untuk generate otomatis'}),
            'category': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'author_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'excerpt': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 2}),
            'content': forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 5}),
            'cover_image': forms.ClearableFileInput(attrs={'class': TAILADMIN_FILE_CLASS, 'accept': 'image/*'}),
            'is_published': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = list(Article.Category.choices)
        if self.instance and self.instance.pk and self.instance.category:
            existing = self.instance.category
            if existing not in dict(choices):
                choices = choices + [(existing, existing)]
        self.fields['category'].choices = choices
        self.fields['category'].widget.choices = choices

    def clean_slug(self):
        raw = self.cleaned_data.get('slug', '').strip()
        if not raw:
            return ''
        normalized = slugify(raw)
        if not normalized:
            raise forms.ValidationError('Slug artikel tidak valid.')
        if Article.objects.filter(slug=normalized).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Slug artikel ini sudah digunakan.')
        return normalized


class ContactMessageStatusForm(forms.ModelForm):
    """Pembaruan status tindak lanjut pesan kontak publik."""

    class Meta:
        model = ContactMessage
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
        }


# ---------------------------------------------------------------------------
# Admin User Management Forms
# ---------------------------------------------------------------------------

class AdminUserCreateForm(UserCreationForm):
    """Formulir tambah pengguna baru oleh Admin melalui dashboard."""

    first_name = forms.CharField(
        label='Nama Depan',
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama depan'}),
    )
    last_name = forms.CharField(
        label='Nama Belakang',
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama belakang (opsional)'}),
    )
    email = forms.EmailField(
        label='Alamat Email',
        required=True,
        widget=forms.EmailInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'nama@email.com'}),
    )
    phone = forms.CharField(
        label='Nomor Telepon / WhatsApp',
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': '08xxxxxxxxxx'}),
    )
    role = forms.ChoiceField(
        label='Peran (Role)',
        choices=User.Role.choices,
        initial=User.Role.AUTHOR,
        widget=forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
    )
    password1 = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Minimal 8 karakter',
            'autocomplete': 'new-password',
        }),
    )
    password2 = forms.CharField(
        label='Konfirmasi Password',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Ulangi password',
            'autocomplete': 'new-password',
        }),
    )
    email_verified = forms.BooleanField(
        label='Email Terverifikasi',
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
    )
    is_active = forms.BooleanField(
        label='Akun Aktif',
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'role', 'password1', 'password2', 'email_verified', 'is_active')

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('Email ini sudah terdaftar. Gunakan alamat email lain.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = self.cleaned_data['role']
        user.is_staff = user.role == User.Role.ADMIN
        user.is_superuser = False
        user.email_verified = bool(self.cleaned_data.get('email_verified'))
        user.is_active = bool(self.cleaned_data.get('is_active'))
        if commit:
            user.save()
        return user


class AdminUserUpdateForm(forms.ModelForm):
    """Formulir ubah data, peran, status, dan reset password pengguna oleh Admin."""

    new_password1 = forms.CharField(
        label='Password Baru (Opsional)',
        required=False,
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Kosongkan jika tidak ingin mengubah password',
            'autocomplete': 'new-password',
        }),
    )
    new_password2 = forms.CharField(
        label='Konfirmasi Password Baru',
        required=False,
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': TAILADMIN_INPUT_CLASS,
            'placeholder': 'Ulangi password baru',
            'autocomplete': 'new-password',
        }),
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'role', 'email_verified', 'is_active')
        labels = {
            'first_name': 'Nama Depan',
            'last_name': 'Nama Belakang',
            'email': 'Alamat Email',
            'phone': 'Nomor Telepon / WhatsApp',
            'role': 'Peran (Role)',
            'email_verified': 'Email Terverifikasi',
            'is_active': 'Akun Aktif',
        }
        widgets = {
            'first_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama depan'}),
            'last_name': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'Nama belakang'}),
            'email': forms.EmailInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': 'nama@email.com'}),
            'phone': forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS, 'placeholder': '08xxxxxxxxxx'}),
            'role': forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
            'email_verified': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
            'is_active': forms.CheckboxInput(attrs={'class': TAILADMIN_CHECKBOX_CLASS}),
        }

    def __init__(self, *args, actor=None, **kwargs):
        self.actor = actor
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError('Email ini sudah digunakan oleh pengguna lain.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        pw1 = cleaned_data.get('new_password1') or ''
        pw2 = cleaned_data.get('new_password2') or ''
        if pw1 or pw2:
            if pw1 != pw2:
                self.add_error('new_password2', 'Konfirmasi password baru tidak sama.')
            else:
                try:
                    validate_password(pw1, self.instance)
                except ValidationError as exc:
                    self.add_error('new_password1', exc)

        role = cleaned_data.get('role')
        is_active = cleaned_data.get('is_active')

        if self.instance.pk and self.actor is not None:
            if self.instance.is_superuser and not self.actor.is_superuser:
                raise ValidationError('Hanya Superuser yang dapat mengubah akun Superuser.')
            if self.instance.pk == self.actor.pk:
                if is_active is False:
                    self.add_error('is_active', 'Anda tidak dapat menonaktifkan akun Anda sendiri.')
                if role and role != User.Role.ADMIN and not self.instance.is_superuser:
                    self.add_error('role', 'Anda tidak dapat menurunkan peran Admin pada akun Anda sendiri.')

        if self.instance.is_superuser and role and role != User.Role.ADMIN:
            self.add_error('role', 'Akun Superuser harus tetap memiliki peran Admin.')

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if user.is_superuser:
            user.role = User.Role.ADMIN
            user.is_staff = True
        else:
            user.is_staff = user.role == User.Role.ADMIN
        pw1 = self.cleaned_data.get('new_password1')
        if pw1:
            user.set_password(pw1)
        if commit:
            user.save()
        return user


# ---------------------------------------------------------------------------
# Publisher Static HTML Page Content Form
# ---------------------------------------------------------------------------

class StaticPageContentForm(forms.Form):
    """Form dinamis untuk mengedit konten teks halaman publik atau pengaturan SEO berbasis JSON."""

    def __init__(self, *args, editable_fields=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.grouped_fields = []
        self._field_row_groups = {}
        groups_map = {}

        for item in editable_fields or []:
            key = item['key']
            choices = item.get('choices')
            is_required = item.get('required', True)
            help_text = item.get('help_text', '')

            if choices:
                self.fields[key] = forms.ChoiceField(
                    label=item['label'],
                    choices=choices,
                    initial=item['value'],
                    required=is_required,
                    help_text=help_text,
                    widget=forms.Select(attrs={'class': TAILADMIN_INPUT_CLASS}),
                )
            else:
                if item.get('multiline'):
                    widget = forms.Textarea(attrs={'class': TAILADMIN_TEXTAREA_CLASS, 'rows': 3})
                else:
                    widget = forms.TextInput(attrs={'class': TAILADMIN_INPUT_CLASS})

                self.fields[key] = forms.CharField(
                    label=item['label'],
                    initial=item['value'],
                    required=is_required,
                    help_text=help_text,
                    widget=widget,
                )

            if item.get('row_group'):
                self._field_row_groups[key] = item['row_group']

            group_name = item['group']
            if group_name not in groups_map:
                groups_map[group_name] = []
                self.grouped_fields.append((group_name, groups_map[group_name]))
            groups_map[group_name].append(key)

    def get_grouped_bound_fields(self):
        return [
            (group_name, [self[key] for key in keys])
            for group_name, keys in self.grouped_fields
        ]

    def get_grouped_render_blocks(self):
        """Return fields grouped into single-field and multi-column row blocks per section."""
        sections = []
        for group_name, keys in self.grouped_fields:
            blocks = []
            idx = 0
            while idx < len(keys):
                row_group = self._field_row_groups.get(keys[idx])
                if row_group:
                    row_fields = [self[keys[idx]]]
                    idx += 1
                    while idx < len(keys) and self._field_row_groups.get(keys[idx]) == row_group:
                        row_fields.append(self[keys[idx]])
                        idx += 1
                    blocks.append({'type': 'row', 'fields': row_fields})
                else:
                    blocks.append({'type': 'single', 'field': self[keys[idx]]})
                    idx += 1
            sections.append((group_name, blocks))
        return sections


class WebsiteSeoSettingsForm(StaticPageContentForm):
    """Form untuk mengelola metadata global dan SEO tiap halaman pada penyimpanan JSON privat."""

    def clean_site_base_url(self):
        value = (self.cleaned_data.get('site_base_url') or '').strip().rstrip('/')
        if value and not (value.startswith('https://') or value.startswith('http://')):
            raise ValidationError('Canonical Base URL harus diawali http:// atau https://.')
        return value

    def clean_og_image(self):
        value = (self.cleaned_data.get('og_image') or '').strip()
        if value and not (
            value.startswith('/')
            or value.startswith('https://')
            or value.startswith('http://')
        ):
            raise ValidationError('Social Image harus berupa path /... atau URL http(s)://.')
        return value
