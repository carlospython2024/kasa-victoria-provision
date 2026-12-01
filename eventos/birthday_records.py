from datetime import date

from django.core.exceptions import ValidationError
from django.db import models


BIRTHDAY_MONTHS = tuple(enumerate((
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre",
), start=1))
BIRTHDAY_DAYS = tuple((day, str(day)) for day in range(1, 32))


class BirthdaySignup(models.Model):
    name = models.CharField("Nombre", max_length=120)
    phone = models.CharField("WhatsApp", max_length=16, unique=True)
    day = models.PositiveSmallIntegerField("Día", choices=BIRTHDAY_DAYS)
    month = models.PositiveSmallIntegerField("Mes", choices=BIRTHDAY_MONTHS)
    created_at = models.DateTimeField("Registrado el", auto_now_add=True)

    class Meta:
        verbose_name = "Registro de cumpleaños"
        verbose_name_plural = "Registros de cumpleaños"
        ordering = ("month", "day", "name")
        indexes = [models.Index(fields=["month", "day"])]

    def clean(self):
        super().clean()
        if self.month is None or self.day is None:
            return
        try:
            date(2000, self.month, self.day)
        except ValueError:
            raise ValidationError({"day": "El día no existe en el mes seleccionado."})

    def __str__(self):
        return self.name


class BirthdayReminder(models.Model):
    class Status(models.TextChoices):
        SENDING = "sending", "En proceso"
        SENT = "sent", "Aceptado por WhatsApp"
        FAILED = "failed", "Requiere revisión"

    signup = models.ForeignKey(BirthdaySignup, on_delete=models.CASCADE, related_name="reminders")
    birthday = models.DateField()
    status = models.CharField(max_length=10, choices=Status, default=Status.SENDING)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["signup", "birthday"], name="unique_signup_birthday_reminder"),
        ]
