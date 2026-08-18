import json

from django.http import JsonResponse
from django.shortcuts import render

from core.decorators import login_required, role_required
from core.utils import log_action
from doctors.models import Doctor, DoctorSchedule


def _get_int_param(request, name, default):
    try:
        return int(request.GET.get(name, default))
    except (TypeError, ValueError):
        return default


def _get_doctor_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except ValueError:
        return {}


@login_required
def page(request):
    return render(request, "doctors.html")


@login_required
def list_doctors(request):
    page = _get_int_param(request, "page", 1)
    per_page = _get_int_param(request, "per_page", 20)
    department = request.GET.get("department", "")
    active_only = request.GET.get("active_only", "true") == "true"

    query = Doctor.objects.all()
    if active_only:
        query = query.filter(is_active=True)
    if department:
        query = query.filter(department=department)

    total = query.count()
    pages = (total + per_page - 1) // per_page
    start = (page - 1) * per_page
    items = list(query.order_by("last_name")[start : start + per_page])

    return JsonResponse({
        "doctors": [d.to_dict() for d in items],
        "total": total,
        "pages": pages,
        "current_page": page,
    })


@login_required
def get_doctor(request, id):
    if request.method == "PUT":
        return update_doctor(request, id)
    if request.method == "DELETE":
        return delete_doctor(request, id)

    doctor = Doctor.objects.filter(pk=id).first()
    if not doctor:
        return JsonResponse({"error": "Shifokor topilmadi"}, status=404)
    return JsonResponse(doctor.to_dict())


@login_required
@role_required("ega", "admin")
def create_doctor(request):
    data = _get_doctor_json(request)
    if not data:
        return JsonResponse({"error": "Ma'lumotlar yetishmaydi"}, status=400)

    required = ["first_name", "last_name", "specialization", "department"]
    for field in required:
        if not data.get(field):
            return JsonResponse({"error": f"{field} kiritilishi shart"}, status=400)

    doctor = Doctor(
        first_name=data["first_name"],
        last_name=data["last_name"],
        specialization=data["specialization"],
        department=data["department"],
        phone=data.get("phone", ""),
        bio=data.get("bio", ""),
        consultation_price=float(data.get("consultation_price", 0) or 0),
    )
    doctor.save()

    log_action(request.user.id, "create", "doctor", doctor.id,
               new_value=doctor.to_dict(), request=request)

    return JsonResponse({"message": "Shifokor qo'shildi", "doctor": doctor.to_dict()}, status=201)


@login_required
@role_required("ega", "admin")
def update_doctor(request, id):
    doctor = Doctor.objects.filter(pk=id).first()
    if not doctor:
        return JsonResponse({"error": "Shifokor topilmadi"}, status=404)
    data = _get_doctor_json(request)
    old_data = doctor.to_dict()

    for field in ["first_name", "last_name", "specialization", "department",
                  "phone", "bio", "consultation_price", "is_active"]:
        if field in data:
            setattr(doctor, field, data[field])

    doctor.save()
    log_action(request.user.id, "update", "doctor", doctor.id,
               old_value=old_data, new_value=doctor.to_dict(), request=request)

    return JsonResponse({"message": "Shifokor yangilandi", "doctor": doctor.to_dict()})


@login_required
@role_required("ega", "admin")
def delete_doctor(request, id):
    doctor = Doctor.objects.filter(pk=id).first()
    if not doctor:
        return JsonResponse({"error": "Shifokor topilmadi"}, status=404)
    old_data = doctor.to_dict()
    doctor.delete()

    log_action(request.user.id, "delete", "doctor", id, old_value=old_data, request=request)
    return JsonResponse({"message": "Shifokor o'chirildi"})


@login_required
def get_schedules(request, id):
    schedules = DoctorSchedule.objects.filter(doctor_id=id).all()
    return JsonResponse({"schedules": [s.to_dict() for s in schedules]})


@login_required
@role_required("ega", "admin")
def update_schedules(request, id):
    data = _get_doctor_json(request)
    schedules = data.get("schedules", [])

    DoctorSchedule.objects.filter(doctor_id=id).delete()

    for s in schedules:
        schedule = DoctorSchedule(
            doctor_id=id,
            day_of_week=s["day_of_week"],
            start_time=s.get("start_time", "08:00"),
            end_time=s.get("end_time", "18:00"),
            break_start=s.get("break_start", "13:00"),
            break_end=s.get("break_end", "14:00"),
            max_patients=s.get("max_patients", 30),
            is_active=s.get("is_active", True),
        )
        schedule.save()

    return JsonResponse({"message": "Jadval yangilandi"})
