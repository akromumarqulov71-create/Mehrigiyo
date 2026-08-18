import json
from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import render

from core.decorators import login_required, role_required
from doctors.models import Doctor
from expenses.models import Expense
from notifications.models import Notification
from payments.models import Payment
from queues.models import Queue

User = get_user_model()


def _parse_date(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return date.today()


@login_required
@role_required("ega", "admin", "kassir", "registrator")
def reports_page(request):
    return render(request, "reports.html")


@login_required
@role_required("ega", "admin", "kassir", "registrator")
def daily_report(request):
    d = _parse_date(request.GET.get("date"))

    queues = Queue.objects.filter(queue_date=d)
    total_patients = queues.count()
    admitted = queues.filter(status="tugallangan").count()
    cancelled = queues.filter(status="bekor_qilingan").count()
    waiting = queues.filter(status="kutmoqda").count()

    payments = Payment.objects.filter(
        status="tolangan",
        created_at__date=d,
    )
    naqd = payments.filter(payment_method="naqd").aggregate(s=Sum("amount"))["s"] or 0
    karta = payments.filter(payment_method__in=["uzcard", "humo"]).aggregate(s=Sum("amount"))["s"] or 0
    click_pay = payments.filter(payment_method__in=["click", "payme"]).aggregate(s=Sum("amount"))["s"] or 0
    total_income = payments.aggregate(s=Sum("amount"))["s"] or 0
    refunds = Payment.objects.filter(status="qaytarildi", created_at__date=d).aggregate(s=Sum("amount"))["s"] or 0

    doctor_rows = (
        Queue.objects.filter(queue_date=d)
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
        Payment.objects.filter(status="tolangan", queue__queue_date=d)
        .values("queue__doctor_id")
        .annotate(paid=Sum("amount"))
    )
    pay_map = {row["queue__doctor_id"]: row["paid"] or 0 for row in doctor_payments}

    doctor_list = []
    for row in doctor_rows:
        doctor_list.append({
            "id": row["doctor_id"],
            "name": f"{row['doctor__last_name']} {row['doctor__first_name']}".strip(),
            "total": row["total"],
            "completed": row["completed"],
            "waiting": row["waiting"],
            "cancelled": row["cancelled"],
            "income": pay_map.get(row["doctor_id"], 0),
        })

    return JsonResponse({
        "date": d.isoformat(),
        "total_patients": total_patients,
        "admitted": admitted,
        "cancelled": cancelled,
        "waiting": waiting,
        "naqd": naqd,
        "karta": karta,
        "click": click_pay,
        "total_income": total_income,
        "refunds": refunds,
        "doctors": doctor_list,
    })


@login_required
@role_required("ega", "admin", "kassir", "registrator")
def period_report(request):
    period = request.GET.get("period", "month")
    today = date.today()

    if period == "week":
        start = today - timedelta(days=today.weekday())
    elif period == "month":
        start = today.replace(day=1)
    elif period == "year":
        start = today.replace(month=1, day=1)
    else:
        start = today

    total_income = Payment.objects.filter(status="tolangan", created_at__gte=start).aggregate(s=Sum("amount"))["s"] or 0
    total_expense = Expense.objects.filter(date__gte=start).aggregate(s=Sum("amount"))["s"] or 0
    total_patients = Queue.objects.filter(queue_date__gte=start).count()

    most_service = None
    service_rows = (
        Queue.objects.filter(service_id__isnull=False, created_at__gte=start)
        .values("service__name")
        .annotate(c=Count("id"))
        .order_by("-c")
        .first()
    )
    if service_rows:
        most_service = {"name": service_rows["service__name"], "count": service_rows["c"]}

    most_doctor = None
    doctor_rows = (
        Queue.objects.filter(doctor_id__isnull=False, created_at__gte=start)
        .values("doctor__last_name", "doctor__first_name")
        .annotate(c=Count("id"))
        .order_by("-c")
        .first()
    )
    if doctor_rows:
        most_doctor = {"name": f"{doctor_rows['doctor__last_name']} {doctor_rows['doctor__first_name']}".strip(), "count": doctor_rows["c"]}

    return JsonResponse({
        "period": period,
        "start": start.isoformat(),
        "total_income": total_income,
        "total_expense": total_expense,
        "net_profit": total_income - total_expense,
        "total_patients": total_patients,
        "most_service": most_service,
        "most_doctor": most_doctor,
    })


@login_required
@role_required("ega", "admin", "kassir", "registrator")
def send_daily_report_to_ega(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}
    d = _parse_date(data.get("date"))

    queues = Queue.objects.filter(queue_date=d)
    total_patients = queues.count()
    admitted = queues.filter(status="tugallangan").count()
    cancelled = queues.filter(status="bekor_qilingan").count()

    total_income = Payment.objects.filter(status="tolangan", created_at__date=d).aggregate(s=Sum("amount"))["s"] or 0
    total_expense = Expense.objects.filter(date=d).aggregate(s=Sum("amount"))["s"] or 0

    doctor_rows = (
        Queue.objects.filter(queue_date=d)
        .values("doctor__last_name", "doctor__first_name")
        .annotate(
            total=Count("id"),
            completed=Count("id", filter=Q(status="tugallangan")),
        )
        .order_by("-total")
    )

    date_display = d.strftime("%d.%m.%Y")
    lines = [f"Kunlik hisobot — {date_display}", ""]
    lines.append(f" Bemorlar: {total_patients} | Qabul: {admitted} | Bekor: {cancelled}")
    lines.append(f" Daromad: {total_income:,.0f} so'm | Xarajat: {total_expense:,.0f} so'm")
    lines.append(f" Sof foyda: {total_income - total_expense:,.0f} so'm")
    lines.append("")
    lines.append("Shifokorlar bo'yicha:")
    for row in doctor_rows:
        name = f"{row['doctor__last_name']} {row['doctor__first_name']}".strip()
        lines.append(f"  - {name}: {row['total']} bemor ({row['completed']} tugallangan)")

    message = "\n".join(lines)

    ega_user = User.objects.filter(role="ega").first()
    if not ega_user:
        return JsonResponse({"error": "Ega topilmadi"}, status=404)

    Notification.objects.create(
        user=ega_user,
        title=f"Kunlik hisobot — {date_display}",
        message=message,
        type="info",
        link="/reports",
    )

    return JsonResponse({"success": True, "message": "Hisobot egaga yuborildi"})
