import json

from django.core.exceptions import ImproperlyConfigured


FILENAME = ".bold-test.local.json"


def read_bold_local(base_dir):
    try:
        values = json.loads((base_dir / FILENAME).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise ImproperlyConfigured("No se pudo leer la configuración local de pruebas de Bold.") from error

    if not isinstance(values, dict) or not all(
        isinstance(values.get(key), str) and values[key].strip() for key in ("api_key", "secret_key")
    ):
        raise ImproperlyConfigured("La configuración local de Bold debe incluir las dos llaves de pruebas.")
    return values
