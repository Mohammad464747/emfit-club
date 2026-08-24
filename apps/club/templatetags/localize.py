from django import template
from django.utils.translation import get_language

register = template.Library()


@register.filter
def localize_field(obj, field):
    if not obj:
        return ""
    language = (get_language() or "tr").split("-")[0]
    value = getattr(obj, f"{field}_{language}", "")
    return value or getattr(obj, f"{field}_tr", "") or getattr(obj, f"{field}_en", "") or ""


@register.simple_tag
def language_url(request, language_code):
    path = request.get_full_path()
    parts = path.split("/", 2)
    if len(parts) > 1 and parts[1] in {"tr", "ar", "en"}:
        suffix = f"/{parts[2]}" if len(parts) > 2 else "/"
        return f"/{language_code}{suffix}"
    return f"/{language_code}{path if path.startswith('/') else '/' + path}"
