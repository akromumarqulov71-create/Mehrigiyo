import json
import re
from datetime import date, datetime

from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render

from core.decorators import login_required, role_required
from core.utils import log_action
from patients.models import Patient


def _validate_phone(phone):
    if not phone:
        return False
    cleaned = re.sub(r"[\s\-\(\)]", "", phone)
    return bool(re.match(r"^\+?998\d{9}$", cleaned) or re.match(r"^\d{9,12}$", cleaned))


def _sanitize_string(value, max_length=500):
    if not value:
        return ""
    value = value.strip()
    if len(value) > max_length:
        value = value[:max_length]
    return value


def _parse_birth_date(raw):
    if not raw:
        return None
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return None


def _get_int_param(request, name, default):
    try:
        return int(request.GET.get(name, default))
    except (TypeError, ValueError):
        return default


def _get_patient_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except ValueError:
        return {}


@login_required
def page(request):
    return render(request, "patients.html")


@login_required
def list_patients(request):
    page = _get_int_param(request, "page", 1)
    per_page = _get_int_param(request, "per_page", 20)
    search = (request.GET.get("search") or request.GET.get("q") or "").strip()

    query = Patient.objects.all()

    if search:
        query = query.filter(
            Q(patient_id__icontains=search)
            | Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(phone__icontains=search)
            | Q(passport__icontains=search)
        )

    total = query.count()
    pages = (total + per_page - 1) // per_page
    start = (page - 1) * per_page
    items = list(query.order_by("-created_at")[start : start + per_page])

    patients = []
    for p in items:
        item = p.to_dict()
        latest = p.queues.order_by("-created_at").select_related("doctor", "service").first()
        if latest:
            item["queue"] = {
                "queue_number": latest.queue_number,
                "status": latest.status,
                "queue_date": latest.queue_date.isoformat() if latest.queue_date else None,
                "doctor_name": f"{latest.doctor.last_name} {latest.doctor.first_name}" if latest.doctor_id else "—",
                "service_name": latest.service.name if latest.service_id else "—",
            }
        patients.append(item)

    return JsonResponse({
        "patients": patients,
        "total": total,
        "pages": pages,
        "current_page": page,
    })


@login_required
def get_patient(request, patient_id):
    patient = Patient.objects.filter(patient_id=patient_id).first()
    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)
    data = patient.to_dict()
    data["queues"] = [q.to_dict() for q in patient.queues.order_by("-created_at")[:20]]
    data["medical_records"] = [
        r.to_dict() for r in patient.medical_records.order_by("-created_at")[:20]
    ]
    return JsonResponse(data)


@login_required
@role_required("ega", "admin", "registrator", "kassir")
def create_patient(request):
    data = _get_patient_json(request)
    if not data:
        return JsonResponse({"error": "Ma'lumotlar yetishmaydi"}, status=400)

    required = ["first_name", "last_name", "phone"]
    for field in required:
        if not data.get(field):
            return JsonResponse({"error": f"{field} kiritilishi shart"}, status=400)

    if not _validate_phone(data.get("phone", "")):
        return JsonResponse({"error": "Telefon raqami noto'g'ri formatda"}, status=400)

    birth_date = _parse_birth_date(data.get("birth_date"))

    patient = Patient(
        patient_id=Patient.generate_patient_id(),
        first_name=_sanitize_string(data["first_name"]),
        last_name=_sanitize_string(data["last_name"]),
        middle_name=_sanitize_string(data.get("middle_name", "")),
        gender=data.get("gender", "erkak"),
        birth_date=birth_date,
        phone=_sanitize_string(data["phone"]),
        phone2=_sanitize_string(data.get("phone2", "")),
        address=data.get("address", ""),
        passport=data.get("passport", ""),
        notes=data.get("notes", ""),
        blood_type=data.get("blood_type", ""),
        allergies=data.get("allergies", ""),
        chronic_diseases=data.get("chronic_diseases", ""),
    )
    patient.save()

    queue_data = None
    service_id = data.get("service_id")
    doctor_id = data.get("doctor_id")

    if service_id:
        from doctors.models import Doctor
        from queues.models import Queue
        from services.models import Service

        service = Service.objects.filter(pk=service_id).first()
        if service:
            doctor = Doctor.objects.filter(pk=doctor_id).first() if doctor_id else None
            if not doctor:
                doctor = Doctor.objects.filter(department=service.department, is_active=True).first()
            if not doctor:
                doctor = Doctor.objects.filter(is_active=True).first()

            if doctor:
                today = date.today()
                queue_number = Queue.generate_queue_number(doctor.id, today)

                queue = Queue(
                    queue_number=queue_number,
                    patient=patient,
                    doctor=doctor,
                    service=service,
                    status="kutmoqda",
                    queue_date=today,
                )
                queue.save()

                queue_data = {
                    "queue_id": queue.id,
                    "queue_number": queue_number,
                    "doctor_name": f"{doctor.last_name} {doctor.first_name}",
                    "service_name": service.name,
                    "service_price": service.price,
                    "queue_date": today.isoformat(),
                }

    log_action(request.user.id, "create", "patient", patient.id,
               new_value=patient.to_dict(), request=request)

    result = {"message": "Bemor qo'shildi", "patient": patient.to_dict()}
    if queue_data:
        result["queue"] = queue_data
    return JsonResponse(result, status=201)


@login_required
@role_required("ega", "admin", "registrator", "kassir")
def update_patient(request, id):
    patient = Patient.objects.filter(pk=id).first()
    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)
    data = _get_patient_json(request)
    old_data = patient.to_dict()

    for field in ["first_name", "last_name", "middle_name", "gender", "phone",
                  "phone2", "address", "passport", "notes", "blood_type",
                  "allergies", "chronic_diseases"]:
        if field in data:
            setattr(patient, field, _sanitize_string(data[field]) if isinstance(data[field], str) else data[field])

    if "birth_date" in data and data["birth_date"]:
        parsed = _parse_birth_date(data["birth_date"])
        if parsed:
            patient.birth_date = parsed

    patient.save()
    log_action(request.user.id, "update", "patient", patient.id,
               old_value=old_data, new_value=patient.to_dict(), request=request)

    return JsonResponse({"message": "Bemor yangilandi", "patient": patient.to_dict()})


@login_required
@role_required("ega", "admin")
def delete_patient(request, id):
    patient = Patient.objects.filter(pk=id).first()
    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)
    old_data = patient.to_dict()

    from lab.models import LabOrder
    from medical.models import MedicalRecord
    from payments.models import Payment
    from queues.models import Queue

    active_queues = Queue.objects.filter(
        patient_id=id,
        status__in=["kutmoqda", "ichkarida"],
    ).count()
    if active_queues > 0:
        return JsonResponse(
            {"error": "Bemorning faol navbatlari mavjud. Avval navbatlarni tugallang yoki bekor qiling."},
            status=400,
        )

    Queue.objects.filter(patient_id=id).delete()
    Payment.objects.filter(patient_id=id).delete()
    MedicalRecord.objects.filter(patient_id=id).delete()
    LabOrder.objects.filter(patient_id=id).delete()

    patient.delete()

    log_action(request.user.id, "delete", "patient", id, old_value=old_data, request=request)
    return JsonResponse({"message": "Bemor va unga bog'langan barcha ma'lumotlar o'chirildi"})


@login_required
def check_patient(request, patient_id):
    patient = Patient.objects.filter(patient_id=patient_id).first()
    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)

    from queues.models import Queue

    today_queue = patient.queues.order_by("-created_at").first()

    return JsonResponse({
        "patient": patient.to_dict(),
        "last_queue": today_queue.to_dict() if today_queue else None,
    })


@login_required
def patient_detail(request, id):
    if request.method == "PUT":
        return update_patient(request, id)
    if request.method == "DELETE":
        return delete_patient(request, id)
    return get_patient(request, str(id))
