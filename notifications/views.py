import json

from django.contrib.auth import get_user_model
from django.http import JsonResponse

from core.decorators import api_dispatch, login_required, role_required
from core.utils import log_action
from notifications.models import Notification

User = get_user_model()


@login_required
def list_notifications(request):
    query = Notification.objects.all()
    if request.user.role not in ("ega", "admin"):
        query = query.filter(user_id=request.user.id)

    notifications = query.order_by("-created_at")[:50]
    unread_query = Notification.objects.filter(is_read=False)
    if request.user.role not in ("ega", "admin"):
        unread_query = unread_query.filter(user_id=request.user.id)
    unread_count = unread_query.count()

    return JsonResponse({
        "notifications": [n.to_dict() for n in notifications],
        "unread_count": unread_count,
    })


@login_required
@role_required("ega", "admin")
def create_notification(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        data = {}

    title = (data.get("title") or "").strip()
    message = (data.get("message") or "").strip()
    ntype = data.get("type", "info")
    target_user_id = data.get("user_id")
    target_role = data.get("target_role", "")

    if not title or not message:
        return JsonResponse({"error": "Sarlavha va xabar kiritilishi shart"}, status=400)

    created = 0

    if target_user_id:
        Notification.objects.create(user_id=target_user_id, title=title, message=message, type=ntype)
        created = 1
    elif target_role:
        users = User.objects.filter(role=target_role, is_active=True)
        for u in users:
            Notification.objects.create(user_id=u.id, title=title, message=message, type=ntype)
            created += 1
    else:
        users = User.objects.filter(is_active=True)
        for u in users:
            Notification.objects.create(user_id=u.id, title=title, message=message, type=ntype)
            created += 1

    log_action(request.user.id, "create", "notification", 0, new_value={"title": title, "sent_to": created}, request=request)
    return JsonResponse({"message": f"{created} ta foydalanuvchiga xabar yuborildi", "count": created}, status=201)


@login_required
def mark_read(request, id):
    notif = Notification.objects.filter(pk=id).first()
    if not notif:
        return JsonResponse({"error": "Topilmadi"}, status=404)
    if request.user.role not in ("ega", "admin") and notif.user_id != request.user.id:
        return JsonResponse({"error": "Ruxsat yo'q"}, status=403)
    notif.is_read = True
    notif.save()
    return JsonResponse({"message": "O'qilgan deb belgilandi"})


@login_required
def mark_all_read(request):
    query = Notification.objects.filter(is_read=False)
    if request.user.role not in ("ega", "admin"):
        query = query.filter(user_id=request.user.id)

    count = query.count()
    query.update(is_read=True)
    return JsonResponse({"message": f"{count} ta xabar o'qilgan deb belgilandi", "count": count})


@login_required
def delete_notification(request, id):
    notif = Notification.objects.filter(pk=id).first()
    if not notif:
        return JsonResponse({"error": "Topilmadi"}, status=404)
    if request.user.role not in ("ega", "admin") and notif.user_id != request.user.id:
        return JsonResponse({"error": "Ruxsat yo'q"}, status=403)
    notif.delete()
    return JsonResponse({"message": "Xabar o'chirildi"})


notifications_dispatch = api_dispatch({
    "GET": list_notifications,
    "POST": create_notification,
})
