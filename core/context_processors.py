from django.contrib.auth import get_user_model


def site_globals(request):
    from settings_app.models import Branding, SystemSettings

    branding = Branding.objects.first()
    settings = SystemSettings.objects.first()

    return {
        "branding": branding.to_dict() if branding else {},
        "system_settings": settings.to_dict() if settings else {},
        "current_user": request.user if request.user.is_authenticated else None,
        "ROLE_BASIC": ["ega", "admin", "registrator", "kassir"],
        "ROLE_DOCTOR": ["ega", "admin", "doctor"],
        "ROLE_LAB": ["ega", "admin", "lab"],
        "ROLE_REPORTS": ["ega", "admin", "kassir", "registrator"],
        "ROLE_EGA": ["ega"],
        "ROLE_EGA_ADMIN": ["ega", "admin"],
        "ROLE_REPORTS_PAGES": ["finance_page", "reports_page", "expenses_page"],
        "ROLE_ADMIN_PAGES": ["users_page", "settings_page", "audit_page", "archive_page"],
    }
