import json
from datetime import date, datetime

from django.http import JsonResponse
from django.shortcuts import render

from core.decorators import login_required, role_required
from core.utils import log_action
from doctors.models import Doctor
from patients.models import Patient
from queues.models import Queue
from services.models import Service


@login_required
def page(request):
    doctors = Doctor.objects.filter(is_active=True)
    services = Service.objects.filter(is_active=True)
    return render(request, "queue.html", {
        "doctors": doctors,
        "services": services,
        "ROLE_QUEUE_MANAGER": ["ega", "admin", "kassir"],
    })


@login_required
def monitor(request):
    return render(request, "queue_monitor.html")


@login_required
def list_queue(request):
    today = date.today()
    doctor_id = request.GET.get("doctor_id")
    status = request.GET.get("status", "")
    queue_date = request.GET.get("date", today.isoformat())

    try:
        q_date = datetime.strptime(queue_date, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        q_date = today

    query = Queue.objects.filter(queue_date=q_date)

    if doctor_id:
        try:
            query = query.filter(doctor_id=int(doctor_id))
        except (ValueError, TypeError):
            pass
    if status:
        query = query.filter(status=status)

    queues = list(query.order_by("created_at"))

    return JsonResponse({
        "queues": [q.to_dict() for q in queues],
        "total": len(queues),
    })


@login_required
@role_required("ega", "admin", "registrator", "kassir")
def create_queue(request):
    data = json.loads(request.body.decode("utf-8") or "{}")
    if not data:
        return JsonResponse({"error": "Ma'lumotlar yetishmaydi"}, status=400)

    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")
    service_id = data.get("service_id")

    if not patient_id or not doctor_id:
        return JsonResponse({"error": "Bemor va shifokor tanlanishi shart"}, status=400)

    try:
        patient_id = int(patient_id)
        doctor_id = int(doctor_id)
        if service_id:
            service_id = int(service_id)
    except (TypeError, ValueError):
        return JsonResponse({"error": "Noto'g'ri identifikator"}, status=400)

    patient = Patient.objects.filter(pk=patient_id).first()
    doctor = Doctor.objects.filter(pk=doctor_id).first()

    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)
    if not doctor:
        return JsonResponse({"error": "Shifokor topilmadi"}, status=404)

    today = date.today()
    queue_number = Queue.generate_queue_number(doctor_id, today)

    queue = Queue.objects.create(
        queue_number=queue_number,
        patient=patient,
        doctor=doctor,
        service_id=service_id,
        status="kutmoqda",
        queue_date=today,
    )

    log_action(request.user.id, "create", "queue", queue.id,
               new_value=queue.to_dict(), request=request)

    return JsonResponse({"message": "Navbat berildi", "queue": queue.to_dict()}, status=201)


@login_required
@role_required("ega", "admin", "doctor")
def call_patient(request, id):
    queue = Queue.objects.filter(pk=id).first()
    if not queue:
        return JsonResponse({"error": "Topilmadi"}, status=404)
    if queue.status != "kutmoqda":
        return JsonResponse({"error": "Faqat kutayotgan bemor chaqirilishi mumkin"}, status=400)

    queue.status = "ichkarida"
    queue.called_at = datetime.now()
    queue.save()

    log_action(request.user.id, "call_patient", "queue", queue.id, request=request)
    return JsonResponse({"message": "Bemor chaqirildi", "queue": queue.to_dict()})


@login_required
@role_required("ega", "admin", "doctor")
def finish_patient(request, id):
    queue = Queue.objects.filter(pk=id).first()
    if not queue:
        return JsonResponse({"error": "Topilmadi"}, status=404)
    if queue.status != "ichkarida":
        return JsonResponse({"error": "Faqat ichkaridagi bemor tugatilishi mumkin"}, status=400)

    queue.status = "tugallangan"
    queue.finished_at = datetime.now()
    queue.save()

    log_action(request.user.id, "finish_patient", "queue", queue.id, request=request)
    return JsonResponse({"message": "Qabul tugallandi", "queue": queue.to_dict()})


@login_required
@role_required("ega", "admin", "registrator", "kassir")
def cancel_queue(request, id):
    queue = Queue.objects.filter(pk=id).first()
    if not queue:
        return JsonResponse({"error": "Topilmadi"}, status=404)
    if queue.status == "tugallangan":
        return JsonResponse({"error": "Tugallangan navbat bekor qilinmaydi"}, status=400)

    queue.status = "bekor_qilingan"
    queue.save()

    log_action(request.user.id, "cancel_queue", "queue", queue.id, request=request)
    return JsonResponse({"message": "Navbat bekor qilindi", "queue": queue.to_dict()})


@login_required
def today(request):
    today = date.today()
    queues = list(Queue.objects.filter(queue_date=today).order_by("created_at"))
    return JsonResponse({"queues": [q.to_dict() for q in queues]})


@login_required
def monitor_data(request):
    today = date.today()
    current = Queue.objects.filter(queue_date=today, status="ichkarida").first()
    waiting = list(Queue.objects.filter(queue_date=today, status="kutmoqda").order_by("created_at")[:10])

    return JsonResponse({
        "current": current.to_dict() if current else None,
        "waiting": [q.to_dict() for q in waiting],
    })


@login_required
def api_queue(request):
    if request.method == "POST":
        return create_queue(request)
    return list_queue(request)
