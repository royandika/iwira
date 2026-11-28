import zipfile
from io import BytesIO
from pathlib import Path

from django.core.exceptions import ValidationError

ALLOWED_MANUSCRIPT_EXTENSIONS = {'.pdf', '.doc', '.docx'}
MAX_MANUSCRIPT_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB

PDF_MAGIC = b'%PDF-'
DOC_OLE_MAGIC = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
ZIP_MAGIC = b'PK\x03\x04'


def validate_manuscript_file(uploaded_file):
    """Validate extension, byte size, and binary signature of manuscript uploads."""
    if uploaded_file is None:
        raise ValidationError('Berkas naskah wajib diunggah.')

    filename = getattr(uploaded_file, 'name', '') or ''
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_MANUSCRIPT_EXTENSIONS:
        allowed = ', '.join(sorted(ALLOWED_MANUSCRIPT_EXTENSIONS))
        raise ValidationError(f'Ekstensi file tidak didukung. Gunakan: {allowed}.')

    size = getattr(uploaded_file, 'size', None)
    if size is None or size <= 0:
        raise ValidationError('File naskah tidak boleh kosong.')
    if size > MAX_MANUSCRIPT_SIZE_BYTES:
        raise ValidationError('Ukuran file naskah maksimal 15 MB.')

    # Check actual file header bytes (magic signature) rather than trusting extension alone
    pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else None
    if hasattr(uploaded_file, 'seek'):
        uploaded_file.seek(0)
    raw_bytes = uploaded_file.read()
    if hasattr(uploaded_file, 'seek'):
        uploaded_file.seek(pos if pos is not None else 0)

    if ext == '.pdf':
        if not raw_bytes.startswith(PDF_MAGIC):
            raise ValidationError('Isi file tidak cocok dengan format PDF yang valid.')
    elif ext == '.doc':
        if not raw_bytes.startswith(DOC_OLE_MAGIC):
            raise ValidationError('Isi file tidak cocok dengan dokumen Microsoft Word (.doc) yang valid.')
    elif ext == '.docx':
        if not raw_bytes.startswith(ZIP_MAGIC):
            raise ValidationError('Isi file tidak cocok dengan dokumen Microsoft Word (.docx) yang valid.')
        try:
            with zipfile.ZipFile(BytesIO(raw_bytes)) as zf:
                names = set(zf.namelist())
                if '[Content_Types].xml' not in names:
                    raise ValidationError('Struktur arsip .docx tidak valid.')
        except zipfile.BadZipFile as exc:
            raise ValidationError('File .docx rusak atau bukan arsip dokumen yang valid.') from exc

    return uploaded_file
