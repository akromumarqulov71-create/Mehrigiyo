from django.http import JsonResponse
from django.shortcuts import render

from audit.models import AuditLog
from core.decorators import login_required, role_required


@login_required
@role_required("ega", "admin")
def audit_page(request):
    return render(request, "audit.html")


@login_required
@role_required("ega", "admin")
def list_logs(request):
    page = int(request.GET.get("page", 1) or 1)
    per_page = int(request.GET.get("per_page", 50) or 50)
    user_id = request.GET.get("user_id")
    entity_type = request.GET.get("entity_type", "")
    action_type = request.GET.get("action", "")

    query = AuditLog.objects.all()

    if user_id:
        query = query.filter(user_id=user_id)
    if entity_type:
        query = query.filter(entity_type=entity_type)
    if action_type:
        query = query.filter(action=action_type)

    query = query.order_by("-created_at")
    total = query.count()

    pages = max((total + per_page - 1) // per_page, 1)
    start = (page - 1) * per_page
    items = query[start:start + per_page]

    return JsonResponse({
        "logs": [l.to_dict() for l in items],
        "total": total,
        "pages": pages,
        "current_page": page,
    })
