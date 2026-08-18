import os
import posixpath

from django.conf import settings
from django.http import FileResponse, JsonResponse

from core.decorators import login_required, role_required
from core.utils import (
    create_backup,
    create_full_report_backup,
    list_backups,
    restore_backup,
)
from core.utils import log_action

BACKUP_DIR = settings.BASE_DIR / "backups"


def safe_backup_path(filename):
    clean = posixpath.basename(filename)
    if not clean or clean.startswith("."):
        return None
    path = BACKUP_DIR / clean
    real_backups = os.path.realpath(str(BACKUP_DIR))
    real_path = os.path.realpath(str(path))
    if not real_path.startswith(real_backups):
        return None
    return path


@login_required
@role_required("ega", "admin")
def backup_page(request):
    return JsonResponse({"backups": list_backups()})


@login_required
@role_required("ega", "admin")
def create(request):
    try:
        path = create_backup()
        filename = os.path.basename(path)
        log_action(request.user.id, "create", "backup", request=request)
        return JsonResponse({
            "message": "Zaxira yaratildi",
            "file": filename,
            "download": f"/api/backup/download/{filename}",
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@login_required
@role_required("ega", "admin")
def create_full(request):
    try:
        path = create_full_report_backup()
        filename = os.path.basename(path)
        log_action(request.user.id, "create", "backup_full", request=request)
        return JsonResponse({
            "message": "To'liq zaxira yaratildi",
            "file": filename,
            "download": f"/api/backup/download/{filename}",
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@login_required
@role_required("ega", "admin")
def download(request, filename):
    path = safe_backup_path(filename)
    if not path or not os.path.exists(path):
        return JsonResponse({"error": "Fayl topilmadi"}, status=404)
    log_action(request.user.id, "download", "backup", request=request)
    return FileResponse(open(path, "rb"), as_attachment=True, filename=filename)


@login_required
@role_required("ega", "admin")
def backup_list(request):
    return JsonResponse({"backups": list_backups()})


@login_required
@role_required("ega", "admin")
def restore(request):
    import json
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}
    filename = data.get("filename")
    if not filename:
        return JsonResponse({"error": "Fayl nomi kiritilishi shart"}, status=400)

    path = safe_backup_path(filename)
    if not path or not os.path.exists(path):
        return JsonResponse({"error": "Fayl topilmadi"}, status=404)

    success, message = restore_backup(str(path))
    if success:
        log_action(request.user.id, "restore", "backup", request=request)
        return JsonResponse({"message": message})
    return JsonResponse({"error": message}, status=500)


@login_required
@role_required("ega", "admin")
def delete_backup(request):
    import json
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}
    filename = data.get("filename")
    if not filename:
        return JsonResponse({"error": "Fayl nomi kiritilishi shart"}, status=400)

    path = safe_backup_path(filename)
    if path and os.path.exists(path):
        os.remove(path)
        log_action(request.user.id, "delete", "backup", request=request)
        return JsonResponse({"message": "Zaxira o'chirildi"})
    return JsonResponse({"error": "Fayl topilmadi"}, status=404)
