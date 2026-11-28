import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import apps.submission.models
import apps.submission.storage
import apps.submission.validators


class Migration(migrations.Migration):

    dependencies = [
        ('submission', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RenameField(
            model_name='manuscriptsubmission',
            old_name='status',
            new_name='current_status',
        ),
        migrations.RenameField(
            model_name='editorialreview',
            old_name='recommendation',
            new_name='decision',
        ),
        migrations.RenameField(
            model_name='editorialreview',
            old_name='notes',
            new_name='review_note',
        ),
        migrations.AddField(
            model_name='manuscriptsubmission',
            name='editorial_decision_note',
            field=models.TextField(blank=True, default='', verbose_name='Catatan Keputusan Editorial'),
        ),
        migrations.AddField(
            model_name='manuscriptsubmission',
            name='keywords',
            field=models.CharField(blank=True, default='', max_length=255, verbose_name='Kata Kunci'),
        ),
        migrations.AddField(
            model_name='manuscriptsubmission',
            name='rejection_reason',
            field=models.TextField(blank=True, default='', verbose_name='Alasan Penolakan'),
        ),
        migrations.AddField(
            model_name='manuscriptsubmission',
            name='submission_code',
            field=models.CharField(blank=True, db_index=True, max_length=32, unique=True, verbose_name='Kode Submission'),
        ),
        migrations.AddField(
            model_name='manuscriptsubmission',
            name='submitted_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Dikirim Pada'),
        ),
        migrations.AlterField(
            model_name='manuscriptsubmission',
            name='assigned_editor',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='assigned_submissions', to=settings.AUTH_USER_MODEL, verbose_name='Editor Aktif'),
        ),
        migrations.AlterField(
            model_name='manuscriptsubmission',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, verbose_name='Dibuat Pada'),
        ),
        migrations.AlterField(
            model_name='manuscriptsubmission',
            name='current_status',
            field=models.CharField(
                choices=[
                    ('DRAFT', 'Draft'),
                    ('SUBMITTED', 'Submitted'),
                    ('SCREENING', 'Screening'),
                    ('ASSIGNED', 'Assigned'),
                    ('UNDER_REVIEW', 'Under Review'),
                    ('REVISION_REQUIRED', 'Revision Required'),
                    ('REVISION_SUBMITTED', 'Revision Submitted'),
                    ('ACCEPTED', 'Accepted'),
                    ('REJECTED', 'Rejected'),
                    ('IN_PRODUCTION', 'In Production'),
                    ('PUBLISHED', 'Published'),
                ],
                db_index=True,
                default='DRAFT',
                max_length=30,
                verbose_name='Status Saat Ini',
            ),
        ),
        migrations.AlterField(
            model_name='manuscriptsubmission',
            name='synopsis',
            field=models.TextField(verbose_name='Abstrak / Sinopsis Naskah'),
        ),
        migrations.AddField(
            model_name='editorialreview',
            name='internal_note',
            field=models.TextField(blank=True, default='', verbose_name='Catatan Internal Redaksi (Tidak Terlihat oleh Author)'),
        ),
        migrations.AlterField(
            model_name='editorialreview',
            name='decision',
            field=models.CharField(
                choices=[
                    ('ACCEPT', 'Rekomendasi Diterima'),
                    ('MINOR_REVISION', 'Minta Revisi Ringan'),
                    ('MAJOR_REVISION', 'Minta Revisi Mayor'),
                    ('REJECT', 'Rekomendasi Ditolak'),
                ],
                default='MINOR_REVISION',
                max_length=30,
                verbose_name='Rekomendasi / Keputusan',
            ),
        ),
        migrations.AlterField(
            model_name='editorialreview',
            name='review_note',
            field=models.TextField(verbose_name='Catatan Review untuk Penulis'),
        ),
        migrations.CreateModel(
            name='ManuscriptVersion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('version_number', models.PositiveIntegerField(verbose_name='Nomor Versi')),
                ('file', models.FileField(storage=apps.submission.storage.PrivateManuscriptStorage(), upload_to=apps.submission.models.manuscript_upload_path, validators=[apps.submission.validators.validate_manuscript_file], verbose_name='Berkas Naskah')),
                ('original_filename', models.CharField(blank=True, max_length=255, verbose_name='Nama Berkas Asli')),
                ('file_size', models.PositiveIntegerField(default=0, verbose_name='Ukuran Berkas (bytes)')),
                ('author_note', models.TextField(blank=True, default='', verbose_name='Catatan Penulis')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True, verbose_name='Diunggah Pada')),
                ('submission', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='versions', to='submission.manuscriptsubmission', verbose_name='Submission')),
                ('uploaded_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='uploaded_manuscript_versions', to=settings.AUTH_USER_MODEL, verbose_name='Diunggah Oleh')),
            ],
            options={
                'verbose_name': 'Versi Naskah',
                'verbose_name_plural': 'Versi Naskah',
                'ordering': ['-version_number'],
                'unique_together': {('submission', 'version_number')},
            },
        ),
        migrations.AddField(
            model_name='editorialreview',
            name='manuscript_version',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='reviews', to='submission.manuscriptversion', verbose_name='Versi Naskah Ditelaah'),
        ),
        migrations.CreateModel(
            name='EditorAssignment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('assigned_at', models.DateTimeField(auto_now_add=True, verbose_name='Ditugaskan Pada')),
                ('accepted_at', models.DateTimeField(blank=True, null=True, verbose_name='Diterima Pada')),
                ('completed_at', models.DateTimeField(blank=True, null=True, verbose_name='Selesai Pada')),
                ('status', models.CharField(choices=[('PENDING', 'Menunggu Konfirmasi Editor'), ('ACCEPTED', 'Diterima Editor'), ('DECLINED', 'Ditolak Editor'), ('COMPLETED', 'Selesai'), ('REPLACED', 'Diganti')], default='PENDING', max_length=20, verbose_name='Status Penugasan')),
                ('response_note', models.TextField(blank=True, default='', verbose_name='Catatan Penugasan / Penolakan')),
                ('assigned_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='assigned_editor_tasks', to=settings.AUTH_USER_MODEL, verbose_name='Ditugaskan Oleh')),
                ('editor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='editor_assignments', to=settings.AUTH_USER_MODEL, verbose_name='Editor')),
                ('submission', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='assignments', to='submission.manuscriptsubmission', verbose_name='Submission')),
            ],
            options={
                'verbose_name': 'Penugasan Editor',
                'verbose_name_plural': 'Penugasan Editor',
                'ordering': ['-assigned_at'],
            },
        ),
        migrations.CreateModel(
            name='SubmissionHistory',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('old_status', models.CharField(blank=True, max_length=30, verbose_name='Status Lama')),
                ('new_status', models.CharField(max_length=30, verbose_name='Status Baru')),
                ('notes', models.TextField(blank=True, default='', verbose_name='Catatan Perubahan')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Waktu Perubahan')),
                ('changed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='submission_status_changes', to=settings.AUTH_USER_MODEL, verbose_name='Diubah Oleh')),
                ('submission', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='history', to='submission.manuscriptsubmission', verbose_name='Submission')),
            ],
            options={
                'verbose_name': 'Riwayat Status Submission',
                'verbose_name_plural': 'Riwayat Status Submission',
                'ordering': ['-created_at', '-id'],
            },
        ),
    ]
