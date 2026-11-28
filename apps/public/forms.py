import re

from django import forms

from apps.communication.models import ContactMessage

CONTACT_INPUT_CLASSES = (
    'block w-full rounded-lg border border-neutral-200 bg-neutral-50 px-4 py-3 text-sm '
    'text-neutral-700 placeholder:text-neutral-500 focus:border-neutral-200 focus:ring-3 '
    'focus:ring-neutral-400 focus:outline-hidden disabled:pointer-events-none '
    'disabled:opacity-50 dark:border-neutral-600 dark:bg-neutral-700/30 '
    'dark:text-neutral-300 dark:placeholder:text-neutral-400 dark:focus:ring-1'
)


class ContactForm(forms.ModelForm):
    """Server-side validation and persistence form for the public consultation page."""

    class Meta:
        model = ContactMessage
        fields = ['first_name', 'last_name', 'email', 'phone', 'subject', 'message']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'id': 'hs-firstname-contacts',
                'class': CONTACT_INPUT_CLASSES,
                'placeholder': 'Nama Depan',
                'required': True,
            }),
            'last_name': forms.TextInput(attrs={
                'id': 'hs-lastname-contacts',
                'class': CONTACT_INPUT_CLASSES,
                'placeholder': 'Nama Belakang / Gelar',
                'required': True,
            }),
            'email': forms.EmailInput(attrs={
                'id': 'hs-email-contacts',
                'class': CONTACT_INPUT_CLASSES,
                'placeholder': 'Email',
                'autocomplete': 'email',
                'required': True,
            }),
            'phone': forms.TextInput(attrs={
                'id': 'hs-phone-number',
                'type': 'tel',
                'class': CONTACT_INPUT_CLASSES,
                'placeholder': 'Nomor WhatsApp / Telepon',
                'required': True,
            }),
            'subject': forms.TextInput(attrs={
                'id': 'hs-subject-contacts',
                'class': CONTACT_INPUT_CLASSES,
                'placeholder': 'Topik Konsultasi / Jenis Naskah (opsional)',
            }),
            'message': forms.Textarea(attrs={
                'id': 'hs-about-contacts',
                'rows': 4,
                'class': CONTACT_INPUT_CLASSES,
                'placeholder': 'Tuliskan pesan, judul naskah, atau pertanyaan Anda di sini...',
                'required': True,
            }),
        }
        error_messages = {
            'first_name': {'required': 'Nama depan wajib diisi.'},
            'last_name': {'required': 'Nama belakang atau gelar wajib diisi.'},
            'email': {
                'required': 'Alamat email wajib diisi.',
                'invalid': 'Masukkan alamat email yang valid.',
            },
            'phone': {'required': 'Nomor WhatsApp atau telepon wajib diisi.'},
            'message': {'required': 'Pesan atau detail naskah wajib diisi.'},
        }

    def clean_first_name(self):
        value = self.cleaned_data.get('first_name', '').strip()
        if len(value) < 2:
            raise forms.ValidationError('Nama depan minimal 2 karakter.')
        return value

    def clean_last_name(self):
        value = self.cleaned_data.get('last_name', '').strip()
        if len(value) < 2:
            raise forms.ValidationError('Nama belakang / gelar minimal 2 karakter.')
        return value

    def clean_phone(self):
        value = self.cleaned_data.get('phone', '').strip()
        digits = re.sub(r'\D', '', value)
        if len(digits) < 8 or len(digits) > 15:
            raise forms.ValidationError('Nomor WhatsApp/telepon harus berisi 8-15 digit angka.')
        return value

    def clean_subject(self):
        return self.cleaned_data.get('subject', '').strip()

    def clean_message(self):
        value = self.cleaned_data.get('message', '').strip()
        if len(value) < 10:
            raise forms.ValidationError('Pesan konsultasi minimal 10 karakter agar redaksi dapat memahami kebutuhan Anda.')
        return value
