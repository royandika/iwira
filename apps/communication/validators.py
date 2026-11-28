import zipfile
from io import BytesIO
from pathlib import Path

from django.core.exceptions import ValidationError

ALLOWED_ATTACHMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.png', '.jpg', '.jpeg', '.txt'}
MAX_ATTACHMENT_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

PDF_MAGIC = b'%PDF-'
DOC_OLE_MAGIC = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
ZIP_MAGIC = b'PK\x03\x04'
PNG_MAGIC = b'\x89PNG\r\n\x1a\n'
JPEG_MAGIC = b'\xff\xd8\xff'


def validate_message_attachment(uploaded_file):
    """Validate message attachment extension, size, and binary file signature."""
    if uploaded_file is None:
        return None

    filename = getattr(uploaded_file, 'name', '') or ''
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_ATTACHMENT_EXTENSIONS:
        allowed = ', '.join(sorted(ALLOWED_ATTACHMENT_EXTENSIONS))
        raise ValidationError(f'Ekstensi lampiran tidak didukung. Gunakan: {allowed}.')

    size = getattr(uploaded_file, 'size', None)
    if size is None or size <= 0:
        raise ValidationError('File lampiran tidak boleh kosong.')
    if size > MAX_ATTACHMENT_SIZE_BYTES:
        raise ValidationError('Ukuran file lampiran maksimal 10 MB.')

    pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else None
    if hasattr(uploaded_file, 'seek'):
        uploaded_file.seek(0)
    raw_bytes = uploaded_file.read()
    if hasattr(uploaded_file, 'seek'):
        uploaded_file.seek(pos if pos is not None else 0)

    if ext == '.pdf' and not raw_bytes.startswith(PDF_MAGIC):
        raise ValidationError('Isi lampiran tidak sesuai dengan format PDF yang valid.')
    elif ext == '.doc' and not raw_bytes.startswith(DOC_OLE_MAGIC):
        raise ValidationError('Isi lampiran tidak sesuai dengan format Word (.doc) yang valid.')
    elif ext == '.docx':
        if not raw_bytes.startswith(ZIP_MAGIC):
            raise ValidationError('Isi lampiran tidak sesuai dengan format Word (.docx) yang valid.')
        try:
            with zipfile.ZipFile(BytesIO(raw_bytes)) as zf:
                if '[Content_Types].xml' not in set(zf.namelist()):
                    raise ValidationError('Struktur arsip lampiran .docx tidak valid.')
        except zipfile.BadZipFile as exc:
            raise ValidationError('Lampiran .docx rusak atau tidak valid.') from exc
    elif ext == '.png' and not raw_bytes.startswith(PNG_MAGIC):
        raise ValidationError('Isi lampiran tidak sesuai dengan gambar PNG yang valid.')
    elif ext in ('.jpg', '.jpeg') and not raw_bytes.startswith(JPEG_MAGIC):
        raise ValidationError('Isi lampiran tidak sesuai dengan gambar JPEG yang valid.')
    elif ext == '.txt':
        if b'\x00' in raw_bytes:
            raise ValidationError('Lampiran teks tidak boleh berisi data biner.')
        try:
            raw_bytes.decode('utf-8')
        except UnicodeDecodeError as exc:
            raise ValidationError('Lampiran teks harus menggunakan encoding UTF-8.') from exc

    return uploaded_file
