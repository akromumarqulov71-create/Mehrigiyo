import pyotp
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth import login as django_login
from django.http import JsonResponse
from django.shortcuts import redirect, render

from core.decorators import api_dispatch, login_required, role_required
from core.utils import log_action

User = get_user_model()


def login(request):
    if request.user.is_authenticated:
        return redirect("main:dashboard")

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = (request.POST.get("password") or "").strip()

        if not username or not password:
            from django.contrib import messages
            messages.error(request, "Foydalanuvchi nomi va parol kiritilishi shart!")
            return render(request, "login.html")

        user = User.objects.filter(username=username).first()

        if not user or not user.check_password(password):
            if user:
                user.login_attempts = (user.login_attempts or 0) + 1
                if user.login_attempts >= 5:
                    user.locked_until = datetime.now()
                user.save()
            from django.contrib import messages
            messages.error(request, "Noto'g'ri foydalanuvchi nomi yoki parol!")
            return render(request, "login.html")

        if user.locked_until:
            if (datetime.now() - user.locked_until).total_seconds() < 1800:
                from django.contrib import messages
                messages.error(request, "Hisob bloklangan. 30 daqiqa kutib turing.")
                return render(request, "login.html")
            else:
                user.locked_until = None
                user.login_attempts = 0
                user.save()

        if not user.is_active:
            from django.contrib import messages
            messages.error(request, "Hisob faol emas!")
            return render(request, "login.html")

        if user.two_factor_enabled and user.two_factor_secret:
            request.session["pending_2fa_user"] = user.id
            return render(request, "two_factor.html")

        django_login(request, user)
        user.last_login = datetime.now()
        user.login_attempts = 0
        user.save(update_fields=["last_login", "login_attempts"])

        log_action(user.id, "login", "user", user.id, request=request)
        return redirect("main:dashboard")

    return render(request, "login.html")


def verify_2fa_code(request):
    user_id = request.session.get("pending_2fa_user")
    if not user_id:
        return redirect("auth:login")

    code = (request.POST.get("code") or "").strip()
    user = User.objects.filter(pk=user_id).first()

    if user and user.two_factor_secret:
        totp = pyotp.TOTP(user.two_factor_secret)
        if totp.verify(code):
            request.session.pop("pending_2fa_user", None)
            django_login(request, user)
            user.last_login = datetime.now()
            user.login_attempts = 0
            user.save(update_fields=["last_login", "login_attempts"])

            log_action(user.id, "login_2fa", "user", user.id, request=request)
            return redirect("main:dashboard")

    from django.contrib import messages
    messages.error(request, "Noto'g'ri 2FA kod!")
    return render(request, "two_factor.html")


def logout(request):
    if request.user.is_authenticated:
        log_action(request.user.id, "logout", "user", request.user.id, request=request)
    from django.contrib.auth import logout as django_logout
    django_logout(request)
    return redirect("auth:login")


def check_session(request):
    if request.user.is_authenticated:
        return JsonResponse({
            "logged_in": True,
            "user_id": request.user.id,
            "role": request.user.role,
            "name": request.user.full_name,
        })
    return JsonResponse({"logged_in": False}, status=401)


@login_required
def change_password(request):
    if request.method != "POST":
        return JsonResponse({"error": "Ma'lumotlar yetishmaydi"}, status=400)

    import json
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}

    current = data.get("current_password", "")
    new_pass = data.get("new_password", "")

    if not current or not new_pass:
        return JsonResponse({"error": "Joriy va yangi parol kiritilishi shart"}, status=400)

    if len(new_pass) < 6:
        return JsonResponse({"error": "Yangi parol kamida 6 ta belgi bo'lishi kerak"}, status=400)

    user = request.user
    if not user.check_password(current):
        return JsonResponse({"error": "Joriy parol noto'g'ri"}, status=400)

    user.set_password(new_pass)
    user.save()

    log_action(user.id, "change_password", "user", user.id, request=request)
    return JsonResponse({"message": "Parol muvaffaqiyatli o'zgartirildi. Qayta kiring."})


@login_required
@role_required("ega", "admin")
def users_page(request):
    return render(request, "users.html")


@login_required
@role_required("ega", "admin")
def list_users(request):
    users = User.objects.order_by("id")
    return JsonResponse({"users": [u.to_dict() for u in users]})


@login_required
@role_required("ega", "admin")
def create_user(request):
    import json
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}

    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    role = data.get("role") or "user"

    if not username or not password:
        return JsonResponse({"error": "Login va parol kiritilishi shart"}, status=400)

    if len(password) < 6:
        return JsonResponse({"error": "Parol kamida 6 ta belgidan iborat bo'lishi kerak"}, status=400)

    valid_roles = {r for r, _ in User.ROLES}
    if role not in valid_roles:
        return JsonResponse({"error": "Noto'g'ri rol"}, status=400)

    if User.objects.filter(username=username).exists():
        return JsonResponse({"error": "Bu login allaqachon mavjud"}, status=400)

    user = User.objects.create(
        username=username,
        full_name=data.get("full_name", ""),
        role=role,
        is_active=data.get("is_active", True),
        is_staff=(role == "ega"),
    )
    user.set_password(password)
    user.save()

    log_action(request.user.id, "create", "user", user.id, new_value=user.to_dict(), request=request)
    return JsonResponse({"message": "Foydalanuvchi yaratildi", "user": user.to_dict()}, status=201)


@login_required
@role_required("ega", "admin")
def update_user(request, id):
    user = User.objects.filter(pk=id).first()
    if not user:
        return JsonResponse({"error": "Topilmadi"}, status=404)

    import json
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}
    old_data = user.to_dict()

    if "full_name" in data:
        user.full_name = data["full_name"]
    if "phone" in data:
        user.phone = data["phone"]
    if "role" in data:
        valid_roles = {r for r, _ in User.ROLES}
        if data["role"] not in valid_roles:
            return JsonResponse({"error": "Noto'g'ri rol"}, status=400)
        if user.role == "ega" and data["role"] != "ega":
            return JsonResponse({"error": "Ega rolini o'zgartirib bo'lmaydi"}, status=400)
        user.role = data["role"]
        user.is_staff = (data["role"] == "ega")
    if "is_active" in data:
        user.is_active = bool(data["is_active"])
    if data.get("password"):
        if len(data["password"]) < 6:
            return JsonResponse({"error": "Parol kamida 6 ta belgidan iborat bo'lishi kerak"}, status=400)
        user.set_password(data["password"])

    user.save()

    log_action(request.user.id, "update", "user", user.id, old_value=old_data, new_value=user.to_dict(), request=request)
    return JsonResponse({"message": "Foydalanuvchi yangilandi", "user": user.to_dict()})


@login_required
@role_required("ega", "admin")
def delete_user(request, id):
    user = User.objects.filter(pk=id).first()
    if not user:
        return JsonResponse({"error": "Topilmadi"}, status=404)
    if user.role == "ega":
        return JsonResponse({"error": "Egani o'chirib bo'lmaydi"}, status=400)

    old_data = user.to_dict()
    user.delete()

    log_action(request.user.id, "delete", "user", id, old_value=old_data, request=request)
    return JsonResponse({"message": "Foydalanuvchi o'chirildi"})


@login_required
@role_required("ega", "admin")
def toggle_active(request, id):
    user = User.objects.filter(pk=id).first()
    if not user:
        return JsonResponse({"error": "Topilmadi"}, status=404)

    user.is_active = not user.is_active
    user.save()

    log_action(request.user.id, "toggle_active", "user", user.id, new_value={"is_active": user.is_active}, request=request)
    return JsonResponse({"message": "Holat yangilandi", "user": user.to_dict()})


@login_required
@role_required("ega", "admin")
def update_phone(request, id):
    user = User.objects.filter(pk=id).first()
    if not user:
        return JsonResponse({"error": "Topilmadi"}, status=404)

    import json
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}
    phone = (data.get("phone") or "").strip()

    if not phone:
        return JsonResponse({"error": "Telefon raqam kiritilishi shart"}, status=400)

    user.phone = phone
    user.save()

    log_action(request.user.id, "update_phone", "user", user.id, new_value={"phone": phone}, request=request)
    return JsonResponse({"message": "Telefon raqam qo'shildi", "user": user.to_dict()})


users_collection = api_dispatch({
    "GET": list_users,
    "POST": create_user,
})


def user_detail(request, id):
    return api_dispatch({
        "PUT": update_user,
        "DELETE": delete_user,
    })(request, id=id)
