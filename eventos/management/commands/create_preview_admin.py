import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Crea una cuenta de administración inicial para la vista previa."

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not username and not password:
            return
        if not username or not password:
            raise CommandError("Define el usuario y la contraseña del administrador inicial.")

        user_model = get_user_model()
        existing = user_model.objects.filter(username=username).first()
        if existing:
            if not existing.is_superuser:
                raise CommandError("El usuario inicial ya existe y no tiene permisos de superusuario.")
            return

        try:
            validate_password(password, user_model(username=username))
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        user_model.objects.create_superuser(username=username, password=password)
        self.stdout.write("Administrador inicial creado.")
