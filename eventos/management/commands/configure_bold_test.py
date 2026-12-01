import getpass
import json
import os
import warnings
from hmac import compare_digest

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from kasa.bold_local import FILENAME


class Command(BaseCommand):
    help = "Guarda las llaves de pruebas de Bold para el entorno de desarrollo local."

    def add_arguments(self, parser):
        actions = parser.add_mutually_exclusive_group()
        actions.add_argument("--check", action="store_true", help="Muestra el estado sin revelar las llaves.")
        actions.add_argument(
            "--compare-identity", action="store_true",
            help="Compara la llave de identidad copiada del panel con la que carga Django, sin guardar cambios.",
        )

    def handle(self, *args, **options):
        if options["compare_identity"]:
            if not settings.BOLD_TEST_API_KEY:
                raise CommandError("Django no tiene una llave de identidad de pruebas configurada.")
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("error", getpass.GetPassWarning)
                    identity = getpass.getpass("Pega la llave de identidad de PRUEBAS: ").strip()
            except (EOFError, getpass.GetPassWarning) as error:
                raise CommandError("Ejecuta el comando desde la terminal interactiva de WebStorm.") from error
            if not compare_digest(identity.encode(), settings.BOLD_TEST_API_KEY.encode()):
                raise CommandError("La llave copiada no coincide con la que carga Django.")
            self.stdout.write(self.style.SUCCESS("La llave copiada coincide con la que carga Django."))
            return

        if options["check"]:
            checks = {
                "Modo de pruebas": settings.BOLD_TEST_ENABLED,
                "Llave de identidad": bool(settings.BOLD_TEST_API_KEY),
                "Llave secreta": bool(settings.BOLD_TEST_SECRET_KEY),
            }
            for label, present in checks.items():
                self.stdout.write(f"{label}: {'configurado' if present else 'falta'}")
            if all(checks.values()):
                self.stdout.write("Configuración presente en Django. Esta comprobación no valida las llaves con Bold.")
                overrides = [
                    name for name in ("BOLD_TEST_API_KEY", "BOLD_TEST_SECRET_KEY")
                    if name in os.environ
                ]
                if overrides:
                    self.stdout.write(
                        "Estas variables tienen prioridad sobre el archivo local: "
                        + ", ".join(overrides)
                    )
            else:
                raise CommandError("Falta configuración de Bold.")
            return

        if not settings.DEBUG:
            raise CommandError("La configuración local solo está disponible con DJANGO_DEBUG=1.")
        target = settings.BASE_DIR / FILENAME
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                api_key = getpass.getpass("Llave de identidad de PRUEBAS: ").strip()
                secret_key = getpass.getpass("Llave secreta de PRUEBAS: ").strip()
        except (EOFError, getpass.GetPassWarning) as error:
            raise CommandError("Ejecuta el comando desde la terminal interactiva de WebStorm.") from error
        if not api_key or not secret_key or api_key == secret_key:
            raise CommandError("Ingresa las dos llaves distintas del ambiente Pruebas.")

        payload = json.dumps({"api_key": api_key, "secret_key": secret_key})
        temporary = target.with_suffix(".tmp")
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as output:
                output.write(payload + "\n")
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        self.stdout.write(self.style.SUCCESS("Llaves de pruebas guardadas. Reinicia Django para aplicarlas."))
