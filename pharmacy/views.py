import json
from datetime import datetime

from django.db.models import F, Q
from django.http import JsonResponse
from django.shortcuts import render

from core.decorators import login_required, role_required
from core.utils import log_action
from pharmacy.models import Medicine, MedicineCategory


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def _int_or_none(value):
    try:
        return int(value) if value else None
    except (TypeError, ValueError):
        return None


def _load_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return {}


@login_required
def page(request):
    return render(request, "pharmacy.html")


@login_required
def list_medicines(request):
    if request.method == "POST":
        return create_medicine(request)

    page = _int_or_none(request.GET.get("page")) or 1
    per_page = _int_or_none(request.GET.get("per_page")) or 20
    search = request.GET.get("search", "")
    category_id = _int_or_none(request.GET.get("category_id"))
    low_stock = request.GET.get("low_stock", "false") == "true"

    queryset = Medicine.objects.filter(is_active=True)

    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(manufacturer__icontains=search)
        )
    if category_id:
        queryset = queryset.filter(category_id=category_id)
    if low_stock:
        queryset = queryset.filter(quantity__lte=F("min_quantity"))

    total = queryset.count()
    pages = max(1, -(-total // per_page)) if total else 1
    items = list(queryset.order_by("name")[(page - 1) * per_page:page * per_page])

    return JsonResponse({
        "medicines": [m.to_dict() for m in items],
        "total": total,
        "pages": pages,
        "current_page": page,
    })


@login_required
def get_medicine(request, id):
    if request.method == "PUT":
        return update_medicine(request, id)
    if request.method == "DELETE":
        return delete_medicine(request, id)

    medicine = Medicine.objects.filter(pk=id).first()
    if not medicine:
        return JsonResponse({"error": "Dori topilmadi"}, status=404)
    return JsonResponse(medicine.to_dict())


@login_required
@role_required("ega", "admin", "registrator")
def create_medicine(request):
    data = _load_json(request)
    if not data or not data.get("name"):
        return JsonResponse({"error": "Dori nomi kiritilishi shart"}, status=400)

    medicine = Medicine(
        name=data["name"],
        manufacturer=data.get("manufacturer", ""),
        series=data.get("series", ""),
        expiry_date=_parse_date(data.get("expiry_date")),
        quantity=int(data.get("quantity", 0)),
        unit=data.get("unit", "dona"),
        purchase_price=float(data.get("purchase_price", 0)),
        selling_price=float(data.get("selling_price", 0)),
        min_quantity=int(data.get("min_quantity", 10)),
        category_id=_int_or_none(data.get("category_id")),
    )
    medicine.save()

    log_action(request.user.id, "create", "medicine", medicine.id,
               new_value=medicine.to_dict(), request=request)

    return JsonResponse({"message": "Dori qo'shildi", "medicine": medicine.to_dict()}, status=201)


@login_required
@role_required("ega", "admin", "registrator")
def update_medicine(request, id):
    medicine = Medicine.objects.filter(pk=id).first()
    if not medicine:
        return JsonResponse({"error": "Dori topilmadi"}, status=404)

    data = _load_json(request)
    old_data = medicine.to_dict()

    for field in ["name", "manufacturer", "series", "quantity", "unit",
                  "purchase_price", "selling_price", "min_quantity", "category_id", "is_active"]:
        if field in data:
            if field in ("quantity", "min_quantity"):
                setattr(medicine, field, int(data[field]))
            elif field in ("purchase_price", "selling_price"):
                setattr(medicine, field, float(data[field]))
            elif field == "category_id":
                setattr(medicine, field, _int_or_none(data[field]))
            else:
                setattr(medicine, field, data[field])

    if data.get("expiry_date"):
        medicine.expiry_date = _parse_date(data["expiry_date"])

    medicine.save()
    log_action(request.user.id, "update", "medicine", medicine.id,
               old_value=old_data, new_value=medicine.to_dict(), request=request)

    return JsonResponse({"message": "Dori yangilandi", "medicine": medicine.to_dict()})


@login_required
@role_required("ega", "admin", "registrator")
def delete_medicine(request, id):
    medicine = Medicine.objects.filter(pk=id).first()
    if not medicine:
        return JsonResponse({"error": "Dori topilmadi"}, status=404)

    old_data = medicine.to_dict()
    medicine.is_active = False
    medicine.save()

    log_action(request.user.id, "delete", "medicine", medicine.id,
               old_value=old_data, request=request)
    return JsonResponse({"message": "Dori o'chirildi"})


@login_required
def low_stock(request):
    medicines = Medicine.objects.filter(quantity__lte=F("min_quantity"), is_active=True)
    items = [m.to_dict() for m in medicines]
    return JsonResponse({"medicines": items, "count": len(items)})


@login_required
def list_categories(request):
    if request.method == "POST":
        return create_category(request)

    categories = MedicineCategory.objects.all()
    return JsonResponse({"categories": [c.to_dict() for c in categories]})


@login_required
@role_required("ega", "admin", "registrator")
def create_category(request):
    data = _load_json(request)
    if not data or not data.get("name"):
        return JsonResponse({"error": "Kategoriya nomi kiritilishi shart"}, status=400)

    if MedicineCategory.objects.filter(name=data["name"]).exists():
        return JsonResponse({"error": "Bu nomli kategoriya allaqachon mavjud"}, status=400)

    category = MedicineCategory(name=data["name"], description=data.get("description", ""))
    category.save()

    log_action(request.user.id, "create", "medicine_category", category.id,
               new_value=category.to_dict(), request=request)

    return JsonResponse({"message": "Kategoriya qo'shildi", "category": category.to_dict()}, status=201)


@login_required
@role_required("ega", "admin", "registrator")
def update_category(request, id):
    if request.method == "DELETE":
        return delete_category(request, id)

    category = MedicineCategory.objects.filter(pk=id).first()
    if not category:
        return JsonResponse({"error": "Kategoriya topilmadi"}, status=404)

    data = _load_json(request)
    old_data = category.to_dict()

    if "name" in data:
        category.name = data["name"]
    if "description" in data:
        category.description = data["description"]

    category.save()
    log_action(request.user.id, "update", "medicine_category", category.id,
               old_value=old_data, new_value=category.to_dict(), request=request)

    return JsonResponse({"message": "Kategoriya yangilandi", "category": category.to_dict()})


@login_required
@role_required("ega", "admin", "registrator")
def delete_category(request, id):
    category = MedicineCategory.objects.filter(pk=id).first()
    if not category:
        return JsonResponse({"error": "Kategoriya topilmadi"}, status=404)

    old_data = category.to_dict()

    medicines_in = Medicine.objects.filter(category_id=id, is_active=True).count()
    if medicines_in > 0:
        return JsonResponse({
            "error": f"Bu kategoriyada {medicines_in} ta dori mavjud. Avval dorilarni boshqa kategoriyaga ko'chiring yoki o'chiring."
        }, status=400)

    category.delete()

    log_action(request.user.id, "delete", "medicine_category", id,
               old_value=old_data, request=request)
    return JsonResponse({"message": "Kategoriya o'chirildi"})


@login_required
def category_medicines(request, id):
    category = MedicineCategory.objects.filter(pk=id).first()
    if not category:
        return JsonResponse({"error": "Kategoriya topilmadi"}, status=404)

    medicines = Medicine.objects.filter(category_id=id, is_active=True)
    return JsonResponse({
        "category": category.to_dict(),
        "medicines": [m.to_dict() for m in medicines],
    })
