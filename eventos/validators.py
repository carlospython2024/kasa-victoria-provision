from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator


def validate_event_link(value):
    if (
        any(character.isspace() or ord(character) < 32 for character in value)
        or "\\" in value
    ):
        raise ValidationError("Escribe un enlace sin espacios ni barras invertidas.")
    if value.startswith("#") and len(value) > 1:
        return
    if value.startswith("/") and not value.startswith("//"):
        return
    try:
        if urlsplit(value).scheme.lower() == "https":
            URLValidator(schemes=["https"])(value)
            return
    except ValueError:
        pass
    raise ValidationError("Usa un enlace HTTPS, una ruta que empiece por / o un destino como #cotizar.")
