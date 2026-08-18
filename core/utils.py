import json
import os
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings

from audit.models import AuditLog


def log_action(user_id, action, entity_type, entity_id=None, old_value="", new_value="", request=None):
    ip = ""
    ua = ""
    if request:
        ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")
        ua = request.META.get("HTTP_USER_AGENT", "") or ""
    AuditLog.objects.create(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_value=str(old_value),
        new_value=str(new_value),
        ip_address=ip,
        user_agent=ua,
    )


BACKUP_FOLDER = settings.BASE_DIR / "backups"
DB_PATH = settings.BASE_DIR / "db.sqlite3"


def _human_size(size):
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def _cleanup_old_backups(keep_count=30):
    if not BACKUP_FOLDER.exists():
        return
    backups = sorted(
        [f for f in BACKUP_FOLDER.iterdir() if f.suffix == ".zip"],
        key=lambda x: x.stat().st_ctime,
        reverse=True,
    )
    for old in backups[keep_count:]:
        old.unlink(missing_ok=True)


def create_backup():
    BACKUP_FOLDER.mkdir(exist_ok=True)
    now = datetime.now()
    zip_name = f"Mehrigiyo_Denov_zaxira_{now.strftime('%Y-%m-%d')}_{now.strftime('%H%M')}.zip"
    zip_path = BACKUP_FOLDER / zip_name

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        if DB_PATH.exists():
            zf.write(DB_PATH, "db.sqlite3")
        uploads_dir = settings.BASE_DIR / "uploads"
        if uploads_dir.exists():
            for root, dirs, files in os.walk(uploads_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, settings.BASE_DIR)
                    zf.write(file_path, arcname)

    _cleanup_old_backups()
    return str(zip_path)


def create_full_report_backup():
    BACKUP_FOLDER.mkdir(exist_ok=True)
    now = datetime.now()
    zip_name = f"Mehrigiyo_Denov_hisobot_{now.strftime('%Y-%m-%d')}_{now.strftime('%H%M')}.zip"
    zip_path = BACKUP_FOLDER / zip_name

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        if DB_PATH.exists():
            zf.write(DB_PATH, "db.sqlite3")
        uploads_dir = settings.BASE_DIR / "uploads"
        if uploads_dir.exists():
            for root, dirs, files in os.walk(uploads_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, settings.BASE_DIR)
                    zf.write(file_path, arcname)
        logs_dir = settings.BASE_DIR / "logs"
        if logs_dir.exists():
            for root, dirs, files in os.walk(logs_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, settings.BASE_DIR)
                    zf.write(file_path, arcname)

    _cleanup_old_backups()
    return str(zip_path)


def restore_backup(zip_path):
    if not os.path.exists(zip_path):
        return False, "Backup fayli topilmadi"
    try:
        real_base = os.path.realpath(settings.BASE_DIR)
        with zipfile.ZipFile(zip_path, "r") as zf:
            for info in zf.infolist():
                real_dest = os.path.realpath(os.path.join(settings.BASE_DIR, info.filename))
                if not real_dest.startswith(real_base):
                    return False, f"Noto'g'ri fayl: {info.filename}"
            zf.extractall(settings.BASE_DIR)
        return True, "Backup muvaffaqiyatli tiklandi"
    except Exception as e:
        return False, f"Xatolik: {str(e)}"


def list_backups():
    if not BACKUP_FOLDER.exists():
        return []
    backups = []
    for f in sorted(BACKUP_FOLDER.iterdir(), reverse=True):
        if f.suffix == ".zip":
            backups.append({
                "filename": f.name,
                "size": f.stat().st_size,
                "size_human": _human_size(f.stat().st_size),
                "created": datetime.fromtimestamp(f.stat().st_ctime).isoformat(),
            })
    return backups


def archive_old_data():
    from patients.models import Patient
    from queues.models import Queue
    from payments.models import Payment
    from archive.models import Archive

    from django.db.models import Q

    cutoff = datetime.now() - timedelta(days=1)

    old_queues = Queue.objects.filter(
        is_archived=False,
        created_at__lt=cutoff,
        status__in=["tugallangan", "bekor_qilingan"],
    )

    archived_count = 0
    for q in old_queues:
        q.is_archived = True
        q.archived_at = datetime.now()
        data = q.to_dict()
        data.pop("patient", None)
        data.pop("doctor", None)
        data.pop("service", None)
        Archive.objects.create(
            source_type="queue",
            source_id=q.id,
            data_json=json.dumps(data, ensure_ascii=False, default=str),
            archive_reason="avtomatik",
        )
        q.save()
        archived_count += 1

    old_payments = Payment.objects.filter(
        is_archived=False,
        created_at__lt=cutoff,
        status__in=["tolangan", "qaytarildi"],
    )
    for p in old_payments:
        p.is_archived = True
        p.archived_at = datetime.now()
        data = p.to_dict()
        Archive.objects.create(
            source_type="payment",
            source_id=p.id,
            data_json=json.dumps(data, ensure_ascii=False, default=str),
            archive_reason="avtomatik",
        )
        p.save()
        archived_count += 1

    return archived_count
