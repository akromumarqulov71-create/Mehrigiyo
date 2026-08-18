import os
import uuid

from django.http import JsonResponse
from django.shortcuts import render

from core.decorators import api_dispatch, login_required, role_required
from core.utils import log_action
from settings_app.models import Branding, SystemSettings

DATE_FORMAT_MAP = {
    "DD.MM.YYYY": "%d.%m.%Y",
    "YYYY-MM-DD": "%Y-%m-%d",
    "MM/DD/YYYY": "%m/%d/%Y",
    "DD/MM/YYYY": "%d/%m/%Y",
}
DATE_FORMAT_REVERSE = {v: k for k, v in DATE_FORMAT_MAP.items()}

SETTINGS_FIELDS = [
    "currency", "language", "date_format", "clinic_name",
    "clinic_phone", "clinic_address", "working_hours",
    "dark_mode", "receipt_design", "printer_name",
    "smtp_server", "smtp_port", "smtp_username",
    "sms_provider", "telegram_bot_token", "backup_time",
]
BRANDING_FIELDS = [
    "clinic_name", "phone", "telegram", "instagram",
    "facebook", "address", "working_hours", "footer_text",
]
ALLOWED_LOGO_EXT = {"png", "jpg", "jpeg", "svg", "webp"}


def _load_json(request):
    import json
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, json.JSONDecodeError):
        return {}


@login_required
@role_required("ega", "admin")
def settings_page(request):
    return render(request, "settings.html")


@login_required
@role_required("ega", "admin")
def get_settings(request):
    settings = SystemSettings.objects.first()
    branding = Branding.objects.first()

    s_dict = settings.to_dict() if settings else {}
    if s_dict.get("date_format") in DATE_FORMAT_REVERSE:
        s_dict["date_format"] = DATE_FORMAT_REVERSE[s_dict["date_format"]]

    return JsonResponse({
        "settings": s_dict,
        "branding": branding.to_dict() if branding else {},
    })


@login_required
@role_required("ega", "admin")
def update_settings(request):
    data = _load_json(request)
    settings = SystemSettings.objects.first()
    branding = Branding.objects.first()

    if not settings:
        settings = SystemSettings.objects.create()
    if not branding:
        branding = Branding.objects.create()

    if "settings" in data and isinstance(data["settings"], dict):
        s = data["settings"]
        for field in SETTINGS_FIELDS:
            if field in s:
                val = s[field]
                if field == "date_format" and val in DATE_FORMAT_MAP:
                    val = DATE_FORMAT_MAP[val]
                if field == "dark_mode":
                    val = bool(val)
                if field == "smtp_port":
                    try:
                        val = int(val)
                    except (TypeError, ValueError):
                        continue
                setattr(settings, field, val)

        for secret_field in ["smtp_password", "sms_api_key"]:
            val = s.get(secret_field)
            if val and val != "***":
                setattr(settings, secret_field, val)

    if "branding" in data and isinstance(data["branding"], dict):
        b = data["branding"]
        for field in BRANDING_FIELDS:
            if field in b:
                setattr(branding, field, b[field])

    settings.save()
    branding.save()

    log_action(request.user.id, "update", "settings", settings.id, request=request)
    return JsonResponse({
        "message": "Sozlamalar yangilandi",
        "settings": settings.to_dict(),
        "branding": branding.to_dict(),
    })


@login_required
@role_required("ega", "admin")
def upload_logo(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    logo = request.FILES.get("logo")
    if not logo:
        return JsonResponse({"error": "Fayl topilmadi"}, status=400)

    filename = getattr(logo, "name", "") or ""
    if not filename:
        return JsonResponse({"error": "Fayl tanlanmagan"}, status=400)

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_LOGO_EXT:
        return JsonResponse({"error": "Fayl turi ruxsatsiz. PNG, JPG, SVG, WebP bo'lishi kerak"}, status=400)

    if logo.size > 2 * 1024 * 1024:
        return JsonResponse({"error": "Fayl hajmi 2 MB dan oshmasligi kerak"}, status=400)

    from django.conf import settings as dj_settings
    logo_dir = os.path.join(dj_settings.MEDIA_ROOT, "logos")
    os.makedirs(logo_dir, exist_ok=True)

    unique_name = f"logo_{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(logo_dir, unique_name)

    with open(filepath, "wb") as dest:
        for chunk in logo.chunks():
            dest.write(chunk)

    branding = Branding.objects.first()
    if not branding:
        branding = Branding.objects.create()

    if branding.logo:
        old_path = os.path.join(dj_settings.MEDIA_ROOT, branding.logo)
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass

    branding.logo = f"logos/{unique_name}"
    branding.save()

    log_action(request.user.id, "upload", "branding_logo", branding.id, request=request)
    return JsonResponse({"message": "Logo yuklandi", "logo": branding.logo})


@login_required
@role_required("ega", "admin")
def remove_logo(request):
    if request.method != "DELETE":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    branding = Branding.objects.first()
    if not branding or not branding.logo:
        return JsonResponse({"error": "Logo topilmadi"}, status=404)

    from django.conf import settings as dj_settings
    old_path = os.path.join(dj_settings.MEDIA_ROOT, branding.logo)
    if os.path.exists(old_path):
        try:
            os.remove(old_path)
        except OSError:
            pass

    branding.logo = ""
    branding.save()

    log_action(request.user.id, "delete", "branding_logo", branding.id, request=request)
    return JsonResponse({"message": "Logo o'chirildi"})


settings_dispatch = api_dispatch({
    "GET": get_settings,
    "PUT": update_settings,
})


def logo_dispatch(request):
    return api_dispatch({
        "POST": upload_logo,
        "DELETE": remove_logo,
    })(request)
