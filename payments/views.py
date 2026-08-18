import json
import math
from datetime import datetime

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

from core.decorators import login_required, role_required
from core.helpers import generate_qr_code, generate_receipt_pdf
from core.utils import log_action
from patients.models import Patient
from payments.models import Payment
from queues.models import Queue


@login_required
def page(request):
    return render(request, "payments.html")


@login_required
def list_payments(request):
    try:
        page_num = int(request.GET.get("page", 1))
    except (ValueError, TypeError):
        page_num = 1
    try:
        per_page = int(request.GET.get("per_page", 20))
    except (ValueError, TypeError):
        per_page = 20
    date_from = request.GET.get("date_from", "")
    date_to = request.GET.get("date_to", "")
    method = request.GET.get("method", "")

    query = Payment.objects.all()

    if date_from:
        try:
            d = datetime.strptime(date_from, "%Y-%m-%d").date()
            query = query.filter(created_at__date__gte=d)
        except ValueError:
            pass

    if date_to:
        try:
            d = datetime.strptime(date_to, "%Y-%m-%d").date()
            query = query.filter(created_at__date__lte=d)
        except ValueError:
            pass

    if method:
        query = query.filter(payment_method=method)

    total = query.count()
    pages = math.ceil(total / per_page) if per_page > 0 else 1
    start = (page_num - 1) * per_page
    items = list(query.order_by("-created_at")[start:start + per_page])

    payments = []
    for p in items:
        d = p.to_dict()
        name = p.patient.full_name if p.patient_id else None
        d["patient_name"] = name
        d["patient_full_name"] = name
        payments.append(d)

    return JsonResponse({
        "payments": payments,
        "total": total,
        "pages": pages,
        "current_page": page_num,
    })


@login_required
@role_required("ega", "admin", "kassir", "registrator")
def create_payment(request):
    data = json.loads(request.body.decode("utf-8") or "{}")
    if not data:
        return JsonResponse({"error": "Ma'lumotlar yetishmaydi"}, status=400)

    patient_id = data.get("patient_id")
    amount = data.get("amount")
    method = data.get("payment_method", "naqd")

    if not patient_id or not amount:
        return JsonResponse({"error": "Bemor va summa kiritilishi shart"}, status=400)

    patient = Patient.objects.filter(pk=patient_id).first()
    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)

    try:
        queue_id = int(data.get("queue_id")) if data.get("queue_id") else None
    except (ValueError, TypeError):
        queue_id = None

    receipt_number = f"CHK-{datetime.now().strftime('%Y%m%d%H%M%S')}-{patient.patient_id}"

    payment = Payment.objects.create(
        patient=patient,
        queue_id=queue_id,
        amount=float(amount),
        payment_method=method,
        description=data.get("description", ""),
        receipt_number=receipt_number,
        created_by=request.user,
    )

    if queue_id:
        queue = Queue.objects.filter(pk=queue_id).first()
        if queue:
            queue.payment_status = "tolangan"
            queue.save()

    log_action(request.user.id, "create", "payment", payment.id,
               new_value=payment.to_dict(), request=request)

    return JsonResponse({
        "message": "To'lov qabul qilindi",
        "payment": payment.to_dict(),
        "receipt_number": receipt_number,
    }, status=201)


@login_required
@role_required("ega", "admin")
def refund_payment(request, id):
    payment = Payment.objects.filter(pk=id).first()
    if not payment:
        return JsonResponse({"error": "Topilmadi"}, status=404)
    if payment.status == "qaytarildi":
        return JsonResponse({"error": "To'lov allaqachon qaytarilgan"}, status=400)

    old_status = payment.status
    payment.status = "qaytarildi"
    payment.save()

    if payment.queue_id:
        queue = Queue.objects.filter(pk=payment.queue_id).first()
        if queue:
            queue.payment_status = "qaytarildi"
            queue.save()

    log_action(request.user.id, "refund", "payment", payment.id,
               old_value={"status": old_status}, new_value={"status": "qaytarildi"}, request=request)

    return JsonResponse({"message": "To'lov qaytarildi", "payment": payment.to_dict()})


@login_required
def receipt(request, payment_id):
    payment = Payment.objects.filter(pk=payment_id).first()
    if not payment:
        return JsonResponse({"error": "Topilmadi"}, status=404)

    patient = payment.patient if payment.patient_id else None

    from settings_app.models import Branding
    branding = Branding.objects.first()

    patient_data = patient.to_dict() if patient else {}
    queue_data = payment.queue.to_dict() if payment.queue_id and payment.queue else {}
    payment_data = payment.to_dict()
    payment_data["date"] = payment.created_at.strftime("%d.%m.%Y %H:%M") if payment.created_at else ""

    pdf_buffer = generate_receipt_pdf(
        patient_data, queue_data, payment_data,
        branding.to_dict() if branding else None,
    )

    resp = HttpResponse(pdf_buffer.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="check_{payment.receipt_number}.pdf"'
    return resp


@login_required
def qr(request, patient_id):
    qr = generate_qr_code(patient_id)
    return JsonResponse({"qr": qr})


@login_required
def api_payments(request):
    if request.method == "POST":
        return create_payment(request)
    return list_payments(request)
