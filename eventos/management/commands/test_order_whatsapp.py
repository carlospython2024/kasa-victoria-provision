import getpass
import warnings
from datetime import timedelta

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.test.utils import override_settings
from django.utils import timezone

from eventos.order_notices import send_order_whatsapp
from eventos.orders import Order


class Command(BaseCommand):
    help = "Comprueba el aviso de WhatsApp con datos ficticios, sin guardar un pedido ni registrar un pago."

    def add_arguments(self, parser):
        parser.add_argument("--send", action="store_true", help="Envía un mensaje al administrador configurado.")
        parser.add_argument(
            "--interactive", action="store_true",
            help="Solicita los datos en la terminal para esta ejecución, sin guardarlos.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Ejecuta esta prueba desde el entorno local.")
        config = self.read_interactive_config() if options["interactive"] else settings.ORDER_WHATSAPP
        with override_settings(ORDER_WHATSAPP=config):
            self.run_test(options["send"])

    def read_interactive_config(self):
        try:
            recipient = input("Tu número de WhatsApp, con indicativo y sin espacios: ").strip()
            phone_id = input("Phone Number ID del emisor de Meta: ").strip()
            version = input("Versión de Graph API [v27.0]: ").strip() or "v27.0"
            template = input("Nombre de la plantilla aprobada [pedido_pagado]: ").strip() or "pedido_pagado"
            language = input("Código de idioma de la plantilla [es]: ").strip() or "es"
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                token = getpass.getpass("Token de Meta (entrada oculta): ").strip()
        except (EOFError, getpass.GetPassWarning) as error:
            raise CommandError("Ejecuta la prueba en una terminal interactiva.") from error
        return {
            "recipient": recipient, "phone_id": phone_id, "version": version,
            "template": template, "language": language, "token": token,
        }

    def run_test(self, send):
        variables = {
            "recipient": "ORDER_WHATSAPP_RECIPIENT",
            "phone_id": "ORDER_WHATSAPP_PHONE_ID",
            "token": "ORDER_WHATSAPP_TOKEN",
            "version": "ORDER_WHATSAPP_API_VERSION",
            "template": "ORDER_WHATSAPP_TEMPLATE",
            "language": "ORDER_WHATSAPP_LANGUAGE",
        }
        missing = [name for field, name in variables.items() if not settings.ORDER_WHATSAPP[field].strip()]
        if missing:
            raise CommandError("Falta configurar: " + ", ".join(missing))
        if not send:
            self.stdout.write("Configuración presente. Usa --send para enviar un mensaje con datos ficticios.")
            return

        order = Order(
            name="Cliente ficticio, prueba de Kasa Victoria",
            phone="+57 300 000 0000",
            requested_date=timezone.localdate() + timedelta(days=2),
        )
        try:
            send_order_whatsapp(order)
        except requests.HTTPError as error:
            response = error.response
            code = None
            if response is not None:
                try:
                    payload = response.json()
                    details = payload.get("error") if isinstance(payload, dict) else None
                    if isinstance(details, dict) and type(details.get("code")) is int:
                        code = details["code"]
                except ValueError:
                    pass
            http = response.status_code if response is not None else "desconocido"
            suffix = f", código Meta {code}" if code is not None else ""
            raise CommandError(f"Meta rechazó el mensaje (HTTP {http}{suffix}).") from None
        except (OSError, ValueError, RuntimeError):
            raise CommandError(
                "No se pudo confirmar que Meta aceptara el mensaje. Revisa el WhatsApp del administrador antes de reintentar."
            ) from None
        self.stdout.write(self.style.SUCCESS("Meta aceptó el mensaje de prueba. Confirma que llegó al WhatsApp del administrador."))
