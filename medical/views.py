import json

from django.http import JsonResponse
from django.shortcuts import render

from core.decorators import api_dispatch, login_required, role_required
from core.utils import log_action
from medical.models import MedicalRecord
from patients.models import Patient

RECORD_FIELDS = [
    "diagnosis", "symptoms", "treatment", "prescription",
    "notes", "previous_clinics", "allergies_notes",
]


def _get_patient(patient_id):
    return Patient.objects.filter(patient_id=patient_id).first()


@login_required
def medical_page(request, patient_id):
    patient = _get_patient(patient_id)
    if not patient:
        return render(request, "404.html", status=404)
    return render(request, "medical_record.html", {"patient": patient})


@login_required
def get_records(request, patient_id):
    patient = _get_patient(patient_id)
    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)

    records = MedicalRecord.objects.filter(patient=patient).order_by("-created_at")
    return JsonResponse({
        "patient": patient.to_dict(),
        "records": [r.to_dict() for r in records],
    })


@login_required
@role_required("ega", "admin", "doctor")
def create_record(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}

    patient_id = data.get("patient_id")
    if not patient_id:
        return JsonResponse({"error": "Bemor ID kiritilishi shart"}, status=400)

    patient = _get_patient(patient_id)
    if not patient:
        return JsonResponse({"error": "Bemor topilmadi"}, status=404)

    record = MedicalRecord.objects.create(
        patient=patient,
        doctor_id=data.get("doctor_id"),
        queue_id=data.get("queue_id"),
        **{f: data.get(f, "") for f in RECORD_FIELDS},
    )

    log_action(request.user.id, "create", "medical_record", record.id, new_value=record.to_dict(), request=request)
    return JsonResponse({"message": "Tibbiy karta yaratildi", "record": record.to_dict()}, status=201)


@login_required
@role_required("ega", "admin", "doctor")
def update_record(request, id):
    record = MedicalRecord.objects.filter(pk=id).first()
    if not record:
        return JsonResponse({"error": "Topilmadi"}, status=404)

    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}
    old_data = record.to_dict()

    for field in RECORD_FIELDS:
        if field in data:
            setattr(record, field, data[field])

    record.save()

    log_action(request.user.id, "update", "medical_record", record.id, old_value=old_data, new_value=record.to_dict(), request=request)
    return JsonResponse({"message": "Tibbiy karta yangilandi", "record": record.to_dict()})


def get_records_by_patient(request, patient_id):
    return api_dispatch({
        "GET": get_records,
    })(request, patient_id=patient_id)


def update_record_by_id(request, id):
    return api_dispatch({
        "PUT": update_record,
    })(request, id=id)
