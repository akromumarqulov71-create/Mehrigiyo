import os
import sys
import sqlite3
from datetime import datetime

sys.path.insert(0, r'C:\Users\user\OneDrive\Desktop\mehrigiyo_navbat\mehrigiyo_django')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

OLD_DB = r'C:\Users\user\OneDrive\Desktop\mehrigiyo_navbat\Mehrigiyo\database.db'

from users.models import User
from settings_app.models import SystemSettings, Branding
from services.models import Service
from doctors.models import Doctor, DoctorSchedule
from expenses.models import ExpenseCategory, Expense
from pharmacy.models import MedicineCategory, Medicine
from lab.models import LabTest, LabOrder, LabResult
from notifications.models import Notification
from audit.models import AuditLog
from patients.models import Patient
from queues.models import Queue
from payments.models import Payment
from medical.models import MedicalRecord

src = sqlite3.connect(OLD_DB)
src.row_factory = sqlite3.Row
cur = src.cursor()


def get_rows(table):
    try:
        return cur.execute(f"SELECT * FROM {table}").fetchall()
    except Exception as e:
        print(f"  skip {table}: {e}")
        return []


def parse_dt(v):
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v).replace("Z", ""))
    except ValueError:
        try:
            return datetime.strptime(str(v), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return None


def parse_date(v):
    if not v:
        return None
    s = str(v)[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


# ---- USERS (reuse bcrypt hashes) ----
print("users...")
for r in get_rows("users"):
    if User.objects.filter(pk=r["id"]).exists():
        continue
    u = User(
        id=r["id"],
        username=r["username"],
        password=r["password_hash"],
        full_name=r["full_name"],
        role=r["role"],
        is_active=bool(r["is_active"]),
        is_staff=True,
        date_joined=parse_dt(r["created_at"]) or datetime.now(),
        last_login=parse_dt(r["last_login"]),
        login_attempts=r["login_attempts"] or 0,
        locked_until=parse_dt(r["locked_until"]),
        phone=r["phone"],
        two_factor_secret=r["two_factor_secret"],
        two_factor_enabled=bool(r["two_factor_enabled"]),
    )
    u.set_unusable_password()
    u.password = r["password_hash"]
    u.save()
    print(f"  + user {u.id} {u.username} ({u.role})")

# ---- SYSTEM SETTINGS ----
print("system_settings...")
for r in get_rows("system_settings"):
    SystemSettings.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            currency=r["currency"], language=r["language"], date_format=r["date_format"],
            clinic_name=r["clinic_name"], clinic_phone=r["clinic_phone"],
            clinic_address=r["clinic_address"], working_hours=r["working_hours"],
            dark_mode=bool(r["dark_mode"]), receipt_design=r["receipt_design"],
            printer_name=r["printer_name"], smtp_server=r["smtp_server"],
            smtp_port=r["smtp_port"], smtp_username=r["smtp_username"],
            smtp_password=r["smtp_password"], sms_provider=r["sms_provider"],
            sms_api_key=r["sms_api_key"], telegram_bot_token=r["telegram_bot_token"],
            backup_time=r["backup_time"],
        ),
    )
print("  done")

# ---- BRANDING ----
print("branding...")
for r in get_rows("branding"):
    Branding.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            clinic_name=r["clinic_name"], logo=r["logo"], phone=r["phone"],
            telegram=r["telegram"], instagram=r["instagram"], facebook=r["facebook"],
            address=r["address"], working_hours=r["working_hours"], footer_text=r["footer_text"],
        ),
    )
print("  done")

# ---- SERVICES ----
print("services...")
for r in get_rows("services"):
    Service.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            name=r["name"], department=r["department"], price=r["price"],
            duration=r["duration"], description=r["description"], is_active=bool(r["is_active"]),
            created_at=parse_dt(r["created_at"]) or datetime.now(),
        ),
    )
print(f"  {Service.objects.count()}")

# ---- DOCTORS ----
print("doctors...")
for r in get_rows("doctors"):
    Doctor.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            user_id=r["user_id"], first_name=r["first_name"], last_name=r["last_name"],
            specialization=r["specialization"], department=r["department"], phone=r["phone"],
            photo=r["photo"], bio=r["bio"], consultation_price=r["consultation_price"],
            is_active=bool(r["is_active"]), created_at=parse_dt(r["created_at"]) or datetime.now(),
        ),
    )
print(f"  {Doctor.objects.count()}")

# ---- DOCTOR SCHEDULES ----
print("doctor_schedules...")
for r in get_rows("doctor_schedules"):
    DoctorSchedule.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            doctor_id=r["doctor_id"], day_of_week=r["day_of_week"], start_time=r["start_time"],
            end_time=r["end_time"], break_start=r["break_start"], break_end=r["break_end"],
            max_patients=r["max_patients"], is_active=bool(r["is_active"]),
        ),
    )
print(f"  {DoctorSchedule.objects.count()}")

# ---- EXPENSE CATEGORIES ----
print("expense_categories...")
for r in get_rows("expense_categories"):
    ExpenseCategory.objects.update_or_create(pk=r["id"], defaults=dict(name=r["name"]))
print(f"  {ExpenseCategory.objects.count()}")

# ---- EXPENSES ----
print("expenses...")
for r in get_rows("expenses"):
    Expense.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            category_id=r["category_id"], amount=r["amount"], description=r["description"],
            date=parse_date(r["date"]), created_by_id=r["created_by"],
            created_at=parse_dt(r["created_at"]) or datetime.now(),
        ),
    )
print(f"  {Expense.objects.count()}")

# ---- MEDICINE CATEGORIES ----
print("medicine_categories...")
for r in get_rows("medicine_categories"):
    MedicineCategory.objects.update_or_create(
        pk=r["id"], defaults=dict(name=r["name"], description=r["description"])
    )
print(f"  {MedicineCategory.objects.count()}")

# ---- MEDICINES ----
print("medicines...")
for r in get_rows("medicines"):
    Medicine.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            name=r["name"], manufacturer=r["manufacturer"], series=r["series"],
            expiry_date=parse_date(r["expiry_date"]), quantity=r["quantity"], unit=r["unit"],
            purchase_price=r["purchase_price"], selling_price=r["selling_price"],
            min_quantity=r["min_quantity"], category_id=r["category_id"], is_active=bool(r["is_active"]),
            created_at=parse_dt(r["created_at"]) or datetime.now(),
        ),
    )
print(f"  {Medicine.objects.count()}")

# ---- LAB TESTS ----
print("lab_tests...")
for r in get_rows("lab_tests"):
    LabTest.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            name=r["name"], description=r["description"], normal_range=r["normal_range"],
            unit=r["unit"], price=r["price"], is_active=bool(r["is_active"]),
        ),
    )
print(f"  {LabTest.objects.count()}")

# ---- PATIENTS ----
print("patients...")
for r in get_rows("patients"):
    Patient.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            patient_id=r["patient_id"], first_name=r["first_name"], last_name=r["last_name"],
            middle_name=r["middle_name"], gender=r["gender"], birth_date=parse_date(r["birth_date"]),
            phone=r["phone"], phone2=r["phone2"], address=r["address"], passport=r["passport"],
            photo=r["photo"], notes=r["notes"], blood_type=r["blood_type"], allergies=r["allergies"],
            chronic_diseases=r["chronic_diseases"],
            created_at=parse_dt(r["created_at"]) or datetime.now(),
        ),
    )
print(f"  {Patient.objects.count()}")

# ---- QUEUES ----
print("queues...")
for r in get_rows("queues"):
    Queue.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            queue_number=r["queue_number"], patient_id=r["patient_id"], doctor_id=r["doctor_id"],
            service_id=r["service_id"], status=r["status"], payment_status=r["payment_status"],
            queue_date=parse_date(r["queue_date"]),
            created_at=parse_dt(r["created_at"]) or datetime.now(),
            notes=r["notes"], called_at=parse_dt(r["called_at"]), finished_at=parse_dt(r["finished_at"]),
            is_archived=bool(r["is_archived"]), archived_at=parse_dt(r["archived_at"]),
        ),
    )
print(f"  {Queue.objects.count()}")

# ---- PAYMENTS ----
print("payments...")
for r in get_rows("payments"):
    Payment.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            patient_id=r["patient_id"], queue_id=r["queue_id"], amount=r["amount"],
            payment_method=r["payment_method"], status=r["status"], description=r["description"],
            receipt_number=r["receipt_number"], created_at=parse_dt(r["created_at"]) or datetime.now(),
            created_by_id=r["created_by"], is_archived=bool(r["is_archived"]),
            archived_at=parse_dt(r["archived_at"]),
        ),
    )
print(f"  {Payment.objects.count()}")

# ---- MEDICAL RECORDS ----
print("medical_records...")
for r in get_rows("medical_records"):
    MedicalRecord.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            patient_id=r["patient_id"], doctor_id=r["doctor_id"], queue_id=r["queue_id"],
            diagnosis=r["diagnosis"], symptoms=r["symptoms"], treatment=r["treatment"],
            prescription=r["prescription"], notes=r["notes"], previous_clinics=r["previous_clinics"],
            allergies_notes=r["allergies_notes"], attachments=r["attachments"],
            created_at=parse_dt(r["created_at"]) or datetime.now(),
        ),
    )
print(f"  {MedicalRecord.objects.count()}")

# ---- LAB ORDERS ----
print("lab_orders...")
for r in get_rows("lab_orders"):
    LabOrder.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            patient_id=r["patient_id"], doctor_id=r["doctor_id"], status=r["status"],
            notes=r["notes"], created_at=parse_dt(r["created_at"]) or datetime.now(),
            completed_at=parse_dt(r["completed_at"]), result_file=r["result_file"],
        ),
    )
print(f"  {LabOrder.objects.count()}")

# ---- LAB RESULTS ----
print("lab_results...")
for r in get_rows("lab_results"):
    LabResult.objects.update_or_create(
        pk=r["id"],
        defaults=dict(order_id=r["order_id"], test_id=r["test_id"], value=r["value"],
                      is_normal=bool(r["is_normal"]), notes=r["notes"]),
    )
print(f"  {LabResult.objects.count()}")

# ---- NOTIFICATIONS ----
print("notifications...")
for r in get_rows("notifications"):
    Notification.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            user_id=r["user_id"], title=r["title"], message=r["message"], type=r["type"],
            is_read=bool(r["is_read"]), link=r["link"],
            created_at=parse_dt(r["created_at"]) or datetime.now(),
        ),
    )
print(f"  {Notification.objects.count()}")

# ---- AUDIT LOGS ----
print("audit_logs...")
for r in get_rows("audit_logs"):
    AuditLog.objects.update_or_create(
        pk=r["id"],
        defaults=dict(
            user_id=r["user_id"], action=r["action"], entity_type=r["entity_type"],
            entity_id=r["entity_id"], old_value=r["old_value"], new_value=r["new_value"],
            ip_address=r["ip_address"], user_agent=r["user_agent"],
            created_at=parse_dt(r["created_at"]) or datetime.now(),
        ),
    )
print(f"  {AuditLog.objects.count()}")

src.close()
print("\n=== MIGRATION COMPLETE ===")
