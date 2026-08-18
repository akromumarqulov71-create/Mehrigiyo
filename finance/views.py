from datetime import date, timedelta

from django.db.models import Count, Sum, Q
from django.shortcuts import render
from django.http import JsonResponse

from core.decorators import login_required, role_required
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

    total_patients = Patient.objects.count()
    total_doctors = Doctor_count()
    total_services = Service.objects.filter(is_active=True).count()

    low_stock = Medicine.objects.filter(
        quantity__lte=F("min_quantity"), is_active=True
    ).count()

    pending_labs = LabOrder.objects.filter(status="kutilmoqda").count()

    recent_queues = list(
        Queue.objects.filter(queue_date=today).order_by("-created_at")[:10]
    )

    top_services = (
        Queue.objects.filter(created_at__date=today, service_id__isnull=False)
        .values("service__name")
        .annotate(count=Count("id"))
        .order_by("-count")[:5]
    )

    top_doctors = (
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
        Expense_objects_date(today) or 0
    )
    month_expense = (
        month_expense_total(month_start) or 0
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
        .values("doctor__id", "doctor__last_name", "doctor__first_name")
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
            "income": pay_map.get(doc["doctor__id"], 0),
        })

    return JsonResponse({"doctors": result, "date": today.isoformat()})


# ==================== Finance module (ported from Flask routes/finance.py) ====================


@login_required
@role_required("ega", "admin", "registrator")
def finance_page(request):
    return render(request, "finance.html")


@login_required
@role_required("ega", "admin", "registrator")
def finance_summary(request):
    today = _today()

    today_income = (
        Payment.objects.filter(status="tolangan", created_at__date=today)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )
    today_expense = (
        Expense.objects.filter(date=today).aggregate(t=Sum("amount"))["t"]
        or 0
    )

    week_start = today - timedelta(days=today.weekday())
    week_income = (
        Payment.objects.filter(status="tolangan", created_at__gte=week_start)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )
    week_expense = (
        Expense.objects.filter(date__gte=week_start).aggregate(t=Sum("amount"))["t"]
        or 0
    )

    month_start = today.replace(day=1)
    month_income = (
        Payment.objects.filter(status="tolangan", created_at__gte=month_start)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )
    month_expense = (
        Expense.objects.filter(date__gte=month_start).aggregate(t=Sum("amount"))["t"]
        or 0
    )

    year_start = today.replace(month=1, day=1)
    year_income = (
        Payment.objects.filter(status="tolangan", created_at__gte=year_start)
        .aggregate(t=Sum("amount"))["t"]
        or 0
    )
    year_expense = (
        Expense.objects.filter(date__gte=year_start).aggregate(t=Sum("amount"))["t"]
        or 0
    )

    total_income = (
        Payment.objects.filter(status="tolangan").aggregate(t=Sum("amount"))["t"]
        or 0
    )
    total_expense = (
        Expense.objects.aggregate(t=Sum("amount"))["t"]
        or 0
    )

    return JsonResponse({
        "today": {"income": today_income, "expense": today_expense, "profit": today_income - today_expense},
        "week": {"income": week_income, "expense": week_expense, "profit": week_income - week_expense},
        "month": {"income": month_income, "expense": month_expense, "profit": month_income - month_expense},
        "year": {"income": year_income, "expense": year_expense, "profit": year_income - year_expense},
        "total": {"income": total_income, "expense": total_expense, "profit": total_income - total_expense},
    })


@login_required
@role_required("ega", "admin", "registrator")
def finance_chart(request):
    period = request.GET.get("period", "month")
    today = _today()

    labels = []
    income_data = []
    expense_data = []

    if period == "week":
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            labels.append(d.strftime("%d.%m"))
            inc = (
                Payment.objects.filter(status="tolangan", created_at__date=d)
                .aggregate(t=Sum("amount"))["t"]
                or 0
            )
            exp = (
                Expense.objects.filter(date=d).aggregate(t=Sum("amount"))["t"]
                or 0
            )
            income_data.append(inc)
            expense_data.append(exp)

    elif period == "month":
        for i in range(29, -1, -1):
            d = today - timedelta(days=i)
            labels.append(d.strftime("%d.%m"))
            inc = (
                Payment.objects.filter(status="tolangan", created_at__date=d)
                .aggregate(t=Sum("amount"))["t"]
                or 0
            )
            exp = (
                Expense.objects.filter(date=d).aggregate(t=Sum("amount"))["t"]
                or 0
            )
            income_data.append(inc)
            expense_data.append(exp)

    elif period == "year":
        for m in range(1, 13):
            labels.append(f"{m:02d}")
            month_start = today.replace(month=m, day=1)
            if m == 12:
                month_end = today.replace(month=12, day=31)
            else:
                month_end = today.replace(month=m + 1, day=1) - timedelta(days=1)
            inc = (
                Payment.objects.filter(
                    status="tolangan",
                    created_at__gte=month_start,
                    created_at__lte=month_end,
                ).aggregate(t=Sum("amount"))["t"]
                or 0
            )
            exp = (
                Expense.objects.filter(date__gte=month_start, date__lte=month_end)
                .aggregate(t=Sum("amount"))["t"]
                or 0
            )
            income_data.append(inc)
            expense_data.append(exp)

    return JsonResponse({
        "labels": labels,
        "income": income_data,
        "expenses": expense_data,
    })


@login_required
@role_required("ega", "admin", "registrator")
def top_services(request):
    today = _today()
    days = int(request.GET.get("days", 30))
    since = today - timedelta(days=days)

    results = (
        Queue.objects.filter(created_at__gte=since, service_id__isnull=False)
        .values("service__name")
        .annotate(count=Count("id"), total=Sum("service__price"))
        .order_by("-count")[:10]
    )

    return JsonResponse({
        "services": [
            {"name": r["service__name"], "count": r["count"], "total": r["total"] or 0}
            for r in results
        ]
    })


@login_required
@role_required("ega", "admin", "registrator")
def top_doctors(request):
    today = _today()
    days = int(request.GET.get("days", 30))
    since = today - timedelta(days=days)

    results = (
        Queue.objects.filter(created_at__gte=since, doctor_id__isnull=False)
        .values("doctor_id", "doctor__last_name", "doctor__first_name")
        .annotate(count=Count("id"))
        .order_by("-count")[:10]
    )

    return JsonResponse({
        "doctors": [
            {"name": f"{r['doctor__last_name']} {r['doctor__first_name']}".strip(), "count": r["count"]}
            for r in results
        ]
    })
