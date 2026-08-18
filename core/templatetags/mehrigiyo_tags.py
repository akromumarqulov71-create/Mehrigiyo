import json

from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def tojson(value):
    return mark_safe(json.dumps(value, ensure_ascii=False, default=str))


@register.filter
def getitem(value, key):
    if isinstance(value, dict):
        return value.get(key)
    return getattr(value, key, None)


@register.filter
def mapattr(value, attribute):
    return [getattr(v, attribute, None) for v in (value or [])]


@register.filter
def or_default(value, default_value):
    return value or default_value


@register.filter
def sum_field(value, field):
    return sum(getattr(v, field, 0) or 0 for v in (value or []))


@register.filter
def currency(value):
    try:
        return f"{float(value):,.0f} so'm"
    except (ValueError, TypeError):
        return "0 so'm"
