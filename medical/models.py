from django.db import models


class MedicalRecord(models.Model):
    patient = models.ForeignKey("patients.Patient", on_delete=models.CASCADE, related_name="medical_records")
    doctor = models.ForeignKey("doctors.Doctor", on_delete=models.SET_NULL, null=True, blank=True, related_name="medical_records")
    queue = models.ForeignKey("queues.Queue", on_delete=models.SET_NULL, null=True, blank=True, related_name="medical_records")

    diagnosis = models.TextField(blank=True, default="")
    symptoms = models.TextField(blank=True, default="")
    treatment = models.TextField(blank=True, default="")
    prescription = models.TextField(blank=True, default="")
    notes = models.TextField(blank=True, default="")
    previous_clinics = models.TextField(blank=True, default="")
    allergies_notes = models.TextField(blank=True, default="")
    attachments = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "medical_records"

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "doctor_id": self.doctor_id,
            "doctor": self.doctor.to_dict() if self.doctor_id else None,
            "queue_id": self.queue_id,
            "diagnosis": self.diagnosis,
            "symptoms": self.symptoms,
            "treatment": self.treatment,
            "prescription": self.prescription,
            "notes": self.notes,
            "previous_clinics": self.previous_clinics,
            "allergies_notes": self.allergies_notes,
            "attachments": self.attachments,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
