from datetime import datetime, timezone

from django.http import JsonResponse
from django.shortcuts import render

from archive.models import Archive
from core.decorators import login_required, role_required
from core.utils import archive_old_data, log_action


@login_required
@role_required("ega", "admin")
def archive_page(request):
    return render(request, "archive.html")


@login_required
@role_required("ega", "admin")
def list_archives(request):
    page = int(request.GET.get("page", 1) or 1)
    per_page = int(request.GET.get("per_page", 25) or 25)
    source_type = request.GET.get("type", "")

    query = Archive.objects.all()
    if source_type:
        query = query.filter(source_type=source_type)

    query = query.order_by("-archived_at")
    total = query.count()

    pages = max((total + per_page - 1) // per_page, 1)
    start = (page - 1) * per_page
    items = query[start:start + per_page]

    return JsonResponse({
        "archives": [a.to_dict() for a in items],
        "total": total,
        "pages": pages,
        "current_page": page,
    })


@login_required
@role_required("ega", "admin")
def run_archive(request):
    count = archive_old_data()
    log_action(request.user.id, "archive", "system", request=request)
    return JsonResponse({
        "message": f"{count} ta yozuv arxivlandi",
        "count": count,
    })


@login_required
@role_required("ega", "admin")
def archive_stats(request):
    total = Archive.objects.count()
    queues = Archive.objects.filter(source_type="queue").count()
    payments = Archive.objects.filter(source_type="payment").count()
    today = Archive.objects.filter(
        archived_at__date=datetime.now().date()
    ).count()

    return JsonResponse({
        "total": total,
        "queues": queues,
        "payments": payments,
        "today": today,
    })
