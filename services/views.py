import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render

from core.decorators import login_required, role_required
from core.utils import log_action
from services.models import Service


@login_required
def page(request):
    return render(request, "services.html")


@login_required
def list_services(request):
    department = request.GET.get("department", "")
    active_only = request.GET.get("active_only", "false") == "true"
    grouped = request.GET.get("grouped", "false") == "true"

    query = Service.objects.all()
    if active_only:
        query = query.filter(is_active=True)
    if department:
        query = query.filter(department=department)

    services = list(query.order_by("department", "name"))

    if grouped:
        departments = {}
        for s in services:
            dept = s.department or "Boshqa"
            departments.setdefault(dept, []).append(s.to_dict())
        return JsonResponse({
            "departments": departments,
            "services": [s.to_dict() for s in services],
        })

    return JsonResponse({"services": [s.to_dict() for s in services]})


@login_required
def detail(request, id):
    service = get_object_or_404(Service, id=id)
    return JsonResponse(service.to_dict())


@login_required
@role_required("ega", "admin", "registrator")
def create(request):
    data = json.loads(request.body.decode("utf-8") or "{}")
    if not data or not data.get("name"):
        return JsonResponse({"error": "Xizmat nomi kiritilishi shart"}, status=400)

    service = Service(
        name=data["name"],
        department=data.get("department", ""),
        price=float(data.get("price", 0)),
        duration=int(data.get("duration", 30)),
        description=data.get("description", ""),
        is_active=data.get("is_active", True),
    )
    service.save()

    log_action(request.user.id, "create", "service", service.id,
               new_value=service.to_dict(), request=request)

    return JsonResponse({"message": "Xizmat qo'shildi", "service": service.to_dict()}, status=201)


@login_required
@role_required("ega", "admin", "registrator")
def update(request, id):
    service = get_object_or_404(Service, id=id)
    data = json.loads(request.body.decode("utf-8") or "{}")
    old_data = service.to_dict()

    for field in ["name", "department", "price", "duration", "description", "is_active"]:
        if field in data:
            if field == "price":
                setattr(service, field, float(data[field]))
            elif field == "duration":
                setattr(service, field, int(data[field]))
            else:
                setattr(service, field, data[field])

    service.save()

    log_action(request.user.id, "update", "service", service.id,
               old_value=old_data, new_value=service.to_dict(), request=request)

    return JsonResponse({"message": "Xizmat yangilandi", "service": service.to_dict()})


@login_required
@role_required("ega", "admin", "registrator")
def delete(request, id):
    service = get_object_or_404(Service, id=id)
    old_data = service.to_dict()
    service.is_active = False
    service.save()

    log_action(request.user.id, "deactivate", "service", service.id,
               old_value=old_data, new_value=service.to_dict(), request=request)

    return JsonResponse({"message": "Xizmat o'chirildi"})


@login_required
def services_api(request):
    if request.method == "POST":
        return create(request)
    return list_services(request)


@login_required
def service_api(request, id):
    if request.method == "PUT":
        return update(request, id)
    if request.method == "DELETE":
        return delete(request, id)
    return detail(request, id)
