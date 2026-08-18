import json
from datetime import datetime

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

from core.decorators import login_required, role_required
from core.helpers import generate_lab_result_pdf
from core.utils import log_action
from doctors.models import Doctor
from lab.models import LabOrder, LabResult, LabTest
from patients.models import Patient


def _load_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return {}


def _int_or_none(value):
    try:
        return int(value) if value else None
    except (TypeError, ValueError):
        return None


@login_required
def page(request):
    doctors = Doctor.objects.filter(is_active=True).order_by("last_name", "first_name")
    return render(request, "lab.html", {"doctors": doctors})


@login_required
def list_orders(request):
    if request.method == "POST":
        return create_order(request)

    page = _int_or_none(request.GET.get("page")) or 1
    per_page = _int_or_none(request.GET.get("per_page")) or 20
    status = request.GET.get("status", "")

    queryset = LabOrder.objects.all()
    if status:
        queryset = queryset.filter(status=status)

    total = queryset.count()
    pages = max(1, -(-total // per_page)) if total else 1
    items = list(queryset.order_by("-created_at")[(page - 1) * per_page:page * per_page])

    return JsonResponse({
        "orders": [o.to_dict() for o in items],
        "total": total,
        "pages": pages,
        "current_page": page,
    })


@login_required
@role_required("ega", "admin", "doctor")
def create_order(request):
    data = _load_json(request)
    if not data or not data.get("patient_id"):
        return JsonResponse({"error": "Bemor tanlanishi shart"}, status=400)

    order = LabOrder(
        patient_id=data["patient_id"],
        doctor_id=data.get("doctor_id"),
        notes=data.get("notes", ""),
    )
    order.save()

    log_action(request.user.id, "create", "lab_order", order.id,
               new_value=order.to_dict(), request=request)

    return JsonResponse({"message": "Tahlil buyurtmasi yaratildi", "order": order.to_dict()}, status=201)


@login_required
@role_required("ega", "admin", "lab")
def add_results(request, id):
    order = LabOrder.objects.filter(pk=id).first()
    if not order:
        return JsonResponse({"error": "Buyurtma topilmadi"}, status=404)

    data = _load_json(request)
    results = data.get("results", [])

    for r in results:
        result = LabResult(
            order_id=id,
            test_id=r["test_id"],
            value=r.get("value", ""),
            is_normal=r.get("is_normal", True),
            notes=r.get("notes", ""),
        )
        result.save()

    order.status = "tayyorlandi"
    order.completed_at = datetime.now()
    order.save()

    log_action(request.user.id, "add_results", "lab_order", order.id, request=request)
    return JsonResponse({"message": "Natijalar qo'shildi", "order": order.to_dict()})


@login_required
@role_required("ega", "admin", "lab")
def deliver_results(request, id):
    order = LabOrder.objects.filter(pk=id).first()
    if not order:
        return JsonResponse({"error": "Buyurtma topilmadi"}, status=404)

    order.status = "berildi"
    order.save()

    log_action(request.user.id, "deliver_results", "lab_order", order.id, request=request)
    return JsonResponse({"message": "Natijalar bemorga berildi", "order": order.to_dict()})


@login_required
def order_pdf(request, id):
    order = LabOrder.objects.filter(pk=id).first()
    if not order:
        return JsonResponse({"error": "Buyurtma topilmadi"}, status=404)

    patient = Patient.objects.filter(pk=order.patient_id).first()

    from settings_app.models import Branding
    branding = Branding.objects.first()

    results = [r.to_dict() for r in order.results.all()]
    pdf_buffer = generate_lab_result_pdf(
        order.to_dict(),
        patient.to_dict() if patient else {},
        results,
        branding.to_dict() if branding else None,
    )

    resp = HttpResponse(pdf_buffer, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="lab_result_{order.id}.pdf"'
    return resp


@login_required
def list_tests(request):
    if request.method == "POST":
        return create_test(request)

    tests = LabTest.objects.filter(is_active=True)
    return JsonResponse({"tests": [t.to_dict() for t in tests]})


@login_required
@role_required("ega", "admin")
def create_test(request):
    data = _load_json(request)
    test = LabTest(
        name=data["name"],
        description=data.get("description", ""),
        normal_range=data.get("normal_range", ""),
        unit=data.get("unit", ""),
        price=float(data.get("price", 0)),
    )
    test.save()
    return JsonResponse({"message": "Tahlil turi qo'shildi", "test": test.to_dict()}, status=201)


@login_required
def patient_results(request, patient_id):
    patient = Patient.objects.filter(patient_id=patient_id).first()
    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)

    orders = LabOrder.objects.filter(patient_id=patient.id).order_by("-created_at")
    return JsonResponse({
        "patient": patient.to_dict(),
        "orders": [o.to_dict() for o in orders],
    })
