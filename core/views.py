from datetime import date, timedelta

from django.db.models import Count, Sum, Q, F
from django.shortcuts import render
from django.http import JsonResponse

from core.decorators import login_required
from core.utils import archive_old_data
from expenses.models import Expense
from lab.models import LabOrder
from payments.models import Payment
from patients.models import Patient
from pharmacy.models import Medicine
from queues.models import Queue
from services.models import Service


def _today():
    return date.today()


def health(request):
    from datetime import datetime
    return JsonResponse({"status": "ok", "timestamp": datetime.now().isoformat()})


@login_required
def dashboard(request):
    today = _today()

    if request.user.role == "ega":
        last_archive = request.session.get("last_archive_date")
        today_str = today.isoformat()
        if last_archive != today_str:
            archive_old_data()
            request.session["last_archive_date"] = today_str

    today_patients = Queue.objects.filter(queue_date=today, is_archived=False).count()
    waiting = Queue.objects.filter(queue_date=today, status="kutmoqda").count()
    in_session = Queue.objects.filter(queue_date=today, status="ichkarida").count()
    completed = Queue.objects.filter(queue_date=today, status="tugallangan").count()
    cancelled = Queue.objects.filter(queue_date=today, status="bekor_qilingan").count()

    today_income = (
        Payment.objects.filter(status="tolangan", created_at__date=today)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )

    week_start = today - timedelta(days=today.weekday())
    week_income = (
        Payment.objects.filter(status="tolangan", created_at__gte=week_start)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )

    month_start = today.replace(day=1)
    month_income = (
        Payment.objects.filter(status="tolangan", created_at__gte=month_start)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )

    from doctors.models import Doctor
    total_patients = Patient.objects.count()
    total_doctors = Doctor.objects.filter(is_active=True).count()
    total_services = Service.objects.filter(is_active=True).count()

    low_stock = Medicine.objects.filter(
        quantity__lte=F("min_quantity"), is_active=True
    ).count()

    pending_labs = LabOrder.objects.filter(status="kutilmoqda").count()

    recent_queues = list(
        Queue.objects.filter(queue_date=today).order_by("-created_at")[:10]
    )

    top_services = list(
        Queue.objects.filter(created_at__date=today, service_id__isnull=False)
        .values("service__name")
        .annotate(count=Count("id"))
        .order_by("-count")[:5]
    )

    top_doctors = list(
        Queue.objects.filter(created_at__date=today, doctor_id__isnull=False)
        .values("doctor__last_name", "doctor__first_name")
        .annotate(count=Count("id"))
        .order_by("-count")[:5]
    )

    chart_labels = []
    chart_income = []
    chart_patients = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        chart_labels.append(d.strftime("%d.%m"))
        day_income = (
            Payment.objects.filter(status="tolangan", created_at__date=d)
            .aggregate(t=Sum("amount"))["t"]
            or 0
        )
        chart_income.append(day_income)
        day_patients = Queue.objects.filter(queue_date=d).count()
        chart_patients.append(day_patients)

    return render(
        request,
        "dashboard.html",
        {
            "today_patients": today_patients,
            "waiting": waiting,
            "in_session": in_session,
            "completed": completed,
            "cancelled": cancelled,
            "today_income": today_income,
            "week_income": week_income,
            "month_income": month_income,
            "total_patients": total_patients,
            "total_doctors": total_doctors,
            "total_services": total_services,
            "low_stock": low_stock,
            "pending_labs": pending_labs,
            "recent_queues": recent_queues,
            "top_services": top_services,
            "top_doctors": top_doctors,
            "chart_labels": chart_labels,
            "chart_income": chart_income,
            "chart_patients": chart_patients,
        },
    )


@login_required
def dashboard_data(request):
    today = _today()
    return JsonResponse({
        "today_patients": Queue.objects.filter(queue_date=today).count(),
        "waiting": Queue.objects.filter(queue_date=today, status="kutmoqda").count(),
        "in_session": Queue.objects.filter(queue_date=today, status="ichkarida").count(),
        "completed": Queue.objects.filter(queue_date=today, status="tugallangan").count(),
        "today_income": Payment.objects.filter(status="tolangan", created_at__date=today)
        .aggregate(t=Sum("amount"))["t"]
        or 0,
    })


@login_required
def dashboard_summary(request):
    today = _today()
    month_start = today.replace(day=1)

    today_income = (
        Payment.objects.filter(status="tolangan", created_at__date=today)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )
    month_income = (
        Payment.objects.filter(status="tolangan", created_at__gte=month_start)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )
    today_expense = (
        Expense.objects.filter(date=today).aggregate(t=Sum("amount"))["t"] or 0
    )
    month_expense = (
        Expense.objects.filter(date__gte=month_start).aggregate(t=Sum("amount"))["t"]
        or 0
    )

    total_queue = Queue.objects.filter(queue_date=today).count()
    completed = Queue.objects.filter(queue_date=today, status="tugallangan").count()
    waiting = Queue.objects.filter(queue_date=today, status="kutmoqda").count()

    naqd = (
        Payment.objects.filter(status="tolangan", payment_method="naqd", created_at__date=today)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )
    karta = (
        Payment.objects.filter(
            status="tolangan", payment_method__in=["uzcard", "humo"], created_at__date=today
        ).aggregate(t=Sum("amount"))["t"]
        or 0
    )

    return JsonResponse({
        "today_income": today_income,
        "month_income": month_income,
        "today_expense": today_expense,
        "month_expense": month_expense,
        "today_net": today_income - today_expense,
        "month_net": month_income - month_expense,
        "total_queue": total_queue,
        "completed": completed,
        "waiting": waiting,
        "naqd": naqd,
        "karta": karta,
    })


@login_required
def doctor_daily_summary(request):
    today = _today()

    doctor_stats = (
        Queue.objects.filter(queue_date=today, is_archived=False)
        .values("doctor_id", "doctor__last_name", "doctor__first_name")
        .annotate(
            total=Count("id"),
            completed=Count("id", filter=Q(status="tugallangan")),
            waiting=Count("id", filter=Q(status="kutmoqda")),
            cancelled=Count("id", filter=Q(status="bekor_qilingan")),
        )
        .order_by("-total")
    )

    doctor_payments = (
        Payment.objects.filter(status="tolangan", queue__queue_date=today)
        .values("queue__doctor_id")
        .annotate(t=Sum("amount"))
    )
    pay_map = {p["queue__doctor_id"]: p["t"] or 0 for p in doctor_payments}

    result = []
    for doc in doctor_stats:
        result.append({
            "name": f"{doc['doctor__last_name']} {doc['doctor__first_name']}".strip(),
            "total": doc["total"],
            "completed": doc["completed"],
            "waiting": doc["waiting"],
            "cancelled": doc["cancelled"],
            "income": pay_map.get(doc["doctor_id"], 0),
        })

    return JsonResponse({"doctors": result, "date": today.isoformat()})


@login_required
def api_patient(request, patient_id):
    patient = Patient.objects.filter(patient_id=patient_id).first()
    if not patient:
        return JsonResponse({"error": "Patient not found"}, status=404)
    return JsonResponse(patient.to_dict())


@login_required
def api_today_queue(request):
    today = _today()
    queues = Queue.objects.filter(queue_date=today).order_by("created_at")
    return JsonResponse({"queues": [q.to_dict() for q in queues]})


@login_required
def api_doctors(request):
    from doctors.models import Doctor
    doctors = Doctor.objects.filter(is_active=True)
    return JsonResponse({"doctors": [d.to_dict() for d in doctors]})


@login_required
def api_services(request):
    services = Service.objects.filter(is_active=True)
    return JsonResponse({"services": [s.to_dict() for s in services]})


@login_required
def api_search_patient(request):
    q = request.GET.get("q", "")
    if len(q) < 2:
        return JsonResponse({"patients": []})

    patients = Patient.objects.filter(
        Q(patient_id__icontains=q)
        | Q(first_name__icontains=q)
        | Q(last_name__icontains=q)
        | Q(phone__icontains=q)
    )[:20]

    return JsonResponse({"patients": [p.to_dict() for p in patients]})


@login_required
def api_stats(request):
    from doctors.models import Doctor
    today = _today()
    return JsonResponse({
        "total_patients": Patient.objects.count(),
        "today_queues": Queue.objects.filter(queue_date=today).count(),
        "active_doctors": Doctor.objects.filter(is_active=True).count(),
        "today_income": Payment.objects.filter(status="tolangan", created_at__date=today)
        .aggregate(t=Sum("amount"))["t"]
        or 0,
    })
