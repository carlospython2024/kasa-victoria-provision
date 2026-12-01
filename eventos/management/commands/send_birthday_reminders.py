from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from eventos.birthday_records import BirthdayReminder, BirthdaySignup
from eventos.order_notices import send_whatsapp_template, validate_whatsapp_config


class Command(BaseCommand):
    help = "Envía a la encargada los recordatorios de los cumpleaños de mañana (hora de Bogotá)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Cuenta los recordatorios sin enviarlos.")

    def handle(self, *args, dry_run, **options):
        tomorrow = timezone.localdate() + timedelta(days=1)
        signups = BirthdaySignup.objects.filter(month=tomorrow.month, day=tomorrow.day).exclude(
            reminders__birthday=tomorrow,
        )
        if dry_run:
            self.stdout.write(f"{tomorrow:%d/%m/%Y} · Avisos pendientes: {signups.count()}.")
            return

        config = {
            **settings.ORDER_WHATSAPP,
            "recipient": settings.BIRTHDAY_WHATSAPP_RECIPIENT,
            "template": settings.BIRTHDAY_WHATSAPP_TEMPLATE,
            "language": settings.BIRTHDAY_WHATSAPP_LANGUAGE,
        }
        if not all(config.values()):
            raise CommandError("Falta configurar WhatsApp para los recordatorios de cumpleaños.")

        # Validate before reserving any reminder, so a typo can be fixed and the command rerun.
        try:
            validate_whatsapp_config(config)
        except ValueError as error:
            raise CommandError(str(error)) from error
        failures = 0
        sent = 0
        for signup in list(signups):
            reminder, created = BirthdayReminder.objects.get_or_create(signup=signup, birthday=tomorrow)
            if not created:
                continue
            try:
                send_whatsapp_template(config, [signup.name, signup.phone, tomorrow.strftime("%d/%m/%Y")])
            except (OSError, RuntimeError, ValueError):
                reminder.status = BirthdayReminder.Status.FAILED
                failures += 1
                self.stderr.write(f"El recordatorio {reminder.pk} requiere revisión.")
            else:
                reminder.status = BirthdayReminder.Status.SENT
                sent += 1
            reminder.save(update_fields=["status"])

        self.stdout.write(f"Avisos aceptados por WhatsApp: {sent}.")
        if failures:
            raise CommandError(f"Avisos que requieren revisión: {failures}.")
