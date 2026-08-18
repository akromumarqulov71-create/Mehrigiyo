import json
import math
from datetime import date, datetime

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render

from core.decorators import login_required, role_required
from core.utils import log_action
from expenses.models import Expense, ExpenseCategory


@login_required
def page(request):
    return render(request, "expenses.html")


@login_required
def list_expenses(request):
    try:
        page = int(request.GET.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.GET.get("per_page", 20))
    except (TypeError, ValueError):
        per_page = 20
    if page < 1:
        page = 1
    if per_page < 1:
        per_page = 20

    category_id = request.GET.get("category_id", "")
    date_from = request.GET.get("date_from", "")
    date_to = request.GET.get("date_to", "")

    query = Expense.objects.all()

    if category_id:
        try:
            query = query.filter(category_id=int(category_id))
        except ValueError:
            pass
    if date_from:
        try:
            d = datetime.strptime(date_from, "%Y-%m-%d").date()
            query = query.filter(date__gte=d)
        except ValueError:
            pass
    if date_to:
        try:
            d = datetime.strptime(date_to, "%Y-%m-%d").date()
            query = query.filter(date__lte=d)
        except ValueError:
            pass

    query = query.order_by("-created_at")
    total = query.count()
    pages = max(1, math.ceil(total / per_page)) if per_page else 1
    start = (page - 1) * per_page
    expenses = list(query[start:start + per_page])

    return JsonResponse({
        "expenses": [e.to_dict() for e in expenses],
        "total": total,
        "pages": pages,
        "current_page": page,
    })


@login_required
@role_required("ega", "admin", "registrator")
def create_expense(request):
    data = json.loads(request.body.decode("utf-8") or "{}")
    if not data or not data.get("category_id") or not data.get("amount"):
        return JsonResponse({"error": "Kategoriya va summa kiritilishi shart"}, status=400)

    expense_date = date.today()
    if data.get("date"):
        try:
            expense_date = datetime.strptime(data["date"], "%Y-%m-%d").date()
        except ValueError:
            pass

    expense = Expense(
        category_id=int(data["category_id"]),
        amount=float(data["amount"]),
        description=data.get("description", ""),
        date=expense_date,
        created_by=request.user,
    )
    expense.save()

    log_action(request.user.id, "create", "expense", expense.id,
               new_value=expense.to_dict(), request=request)

    return JsonResponse({"message": "Xarajat qo'shildi", "expense": expense.to_dict()}, status=201)


@login_required
@role_required("ega", "admin", "registrator")
def update_expense(request, id):
    expense = get_object_or_404(Expense, id=id)
    data = json.loads(request.body.decode("utf-8") or "{}")
    old_data = expense.to_dict()

    if "category_id" in data:
        expense.category_id = int(data["category_id"])
    if "amount" in data:
        expense.amount = float(data["amount"])
    if "description" in data:
        expense.description = data["description"]
    if "date" in data:
        try:
            expense.date = datetime.strptime(data["date"], "%Y-%m-%d").date()
        except ValueError:
            pass

    expense.save()

    log_action(request.user.id, "update", "expense", expense.id,
               old_value=old_data, new_value=expense.to_dict(), request=request)

    return JsonResponse({"message": "Xarajat yangilandi", "expense": expense.to_dict()})


@login_required
@role_required("ega", "admin", "registrator")
def delete_expense(request, id):
    expense = get_object_or_404(Expense, id=id)
    old_data = expense.to_dict()
    expense.delete()

    log_action(request.user.id, "delete", "expense", id, old_value=old_data, request=request)

    return JsonResponse({"message": "Xarajat o'chirildi"})


@login_required
def list_categories(request):
    categories = list(ExpenseCategory.objects.all())
    if not categories:
        defaults = [
            "Ijara", "Elektr", "Internet", "Gaz", "Suv",
            "Oylik", "Reklama", "Ta'mirlash", "Boshqa",
        ]
        for name in defaults:
            ExpenseCategory.objects.create(name=name)
        categories = list(ExpenseCategory.objects.all())

    return JsonResponse({"categories": [c.to_dict() for c in categories]})


@login_required
def expenses_api(request):
    if request.method == "POST":
        return create_expense(request)
    return list_expenses(request)


@login_required
def expense_api(request, id):
    if request.method == "PUT":
        return update_expense(request, id)
    if request.method == "DELETE":
        return delete_expense(request, id)
    return JsonResponse({"error": "Topilmadi"}, status=404)
