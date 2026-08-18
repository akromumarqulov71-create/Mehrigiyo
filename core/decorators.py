from functools import wraps
from django.http import JsonResponse
from django.shortcuts import redirect, render


def login_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            if request.path.startswith("/api/") or request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"error": "Tizimga kirish kerak"}, status=401)
            return redirect("auth:login")
        return view_func(request, *args, **kwargs)

    return _wrapped


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                if request.path.startswith("/api/") or request.headers.get("x-requested-with") == "XMLHttpRequest":
                    return JsonResponse({"error": "Ruxsat yo'q"}, status=403)
                return redirect("auth:login")
            if request.user.role not in roles:
                if request.path.startswith("/api/") or request.headers.get("x-requested-with") == "XMLHttpRequest":
                    return JsonResponse({"error": "Bu amal uchun ruxsat yo'q"}, status=403)
                return render(request, "403.html", status=403)
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def api_dispatch(handlers):
    def _view(request, *args, **kwargs):
        handler = handlers.get(request.method)
        if handler is None:
            return JsonResponse({"error": "Method not allowed"}, status=405)
        return handler(request, *args, **kwargs)
    return _view


def api_404(message="Topilmadi"):
    return JsonResponse({"error": message}, status=404)


def api_400(message):
    return JsonResponse({"error": message}, status=400)


def api_403(message="Bu amal uchun ruxsat yo'q"):
    return JsonResponse({"error": message}, status=403)
