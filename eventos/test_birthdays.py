from datetime import date
from io import StringIO
from unittest.mock import Mock, patch

import requests
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from .birthday_records import BirthdayReminder, BirthdaySignup


class BirthdaySignupTests(TestCase):
    def setUp(self):
        self.url = reverse("birthday_signup")
        self.data = {"name": "Ana Pérez", "phone": "+57 (300) 123-4567", "day": 29, "month": 2, "consent": "on"}

    def test_standalone_signup_and_confirmation(self):
        form = self.client.get(self.url)
        self.assertContains(form, "¿Cuándo cumples años?")
        self.assertContains(form, "Kasa Victoria")
        self.assertNotContains(form, "<nav")
        self.assertEqual(form["X-Robots-Tag"], "noindex, nofollow")

        response = self.client.post(self.url, self.data, follow=True)
        self.assertContains(response, "Guardamos tu cumpleaños.")
        signup = BirthdaySignup.objects.get()
        self.assertEqual((signup.name, signup.phone, signup.day, signup.month), ("Ana Pérez", "+573001234567", 29, 2))

        repeated = self.client.post(self.url, {**self.data, "name": "Otro nombre", "phone": "3001234567"}, follow=True)
        self.assertContains(repeated, "Guardamos tu cumpleaños.")
        self.assertEqual(BirthdaySignup.objects.count(), 1)
        signup.refresh_from_db()
        self.assertEqual(signup.name, "Ana Pérez")

    def test_invalid_date_phone_and_missing_consent(self):
        response = self.client.post(self.url, {**self.data, "day": 31, "phone": "abc", "consent": ""})
        self.assertContains(response, "El día no existe en el mes seleccionado.", status_code=422)
        self.assertIn("phone", response.context["form"].errors)
        self.assertIn("consent", response.context["form"].errors)
        self.assertFalse(BirthdaySignup.objects.exists())

    def test_records_require_admin_access(self):
        url = reverse("wagtailsnippets_eventos_birthdaysignup:list")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.post(self.url, self.data)
        self.client.force_login(get_user_model().objects.create_superuser(username="admin"))
        listing = self.client.get(url)
        self.assertContains(listing, "Registros de cumpleaños")
        self.assertContains(listing, "Ana Pérez")


@override_settings(
    BIRTHDAY_WHATSAPP_RECIPIENT="573009999999",
    BIRTHDAY_WHATSAPP_TEMPLATE="recordatorio_cumpleanos",
    BIRTHDAY_WHATSAPP_LANGUAGE="es",
    ORDER_WHATSAPP={
        "recipient": "573008888888", "phone_id": "12345", "token": "fake-token",
        "version": "v27.0", "template": "pedido_pagado", "language": "es",
    },
)
class BirthdayReminderTests(TestCase):
    def test_only_owner_receives_tomorrows_birthday_once_across_new_year(self):
        signup = BirthdaySignup.objects.create(name="Ana Pérez", phone="+573001234567", day=1, month=1)
        BirthdaySignup.objects.create(name="Otra persona", phone="+573002345678", day=31, month=12)
        output = StringIO()
        with (
            patch("eventos.management.commands.send_birthday_reminders.timezone.localdate", return_value=date(2026, 12, 31)),
            patch("eventos.order_notices.requests.post", return_value=Mock(json=lambda: {"messages": [{"id": "test"}]})) as post,
        ):
            call_command("send_birthday_reminders", "--dry-run", stdout=output)
            self.assertIn("Avisos pendientes: 1", output.getvalue())
            post.assert_not_called()
            self.assertFalse(BirthdayReminder.objects.exists())
            call_command("send_birthday_reminders", stdout=output)
            call_command("send_birthday_reminders", stdout=output)

        post.assert_called_once()
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["to"], "573009999999")
        self.assertEqual(payload["template"]["name"], "recordatorio_cumpleanos")
        parameters = payload["template"]["components"][0]["parameters"]
        self.assertEqual([parameter["text"] for parameter in parameters], ["Ana Pérez", signup.phone, "01/01/2027"])
        self.assertEqual(BirthdayReminder.objects.get().status, BirthdayReminder.Status.SENT)

    def test_ambiguous_send_failure_is_saved_without_automatic_resend(self):
        BirthdaySignup.objects.create(name="Ana", phone="+573001234567", day=29, month=2)
        output = StringIO()
        with (
            patch("eventos.management.commands.send_birthday_reminders.timezone.localdate", return_value=date(2028, 2, 28)),
            patch("eventos.order_notices.requests.post", side_effect=requests.Timeout) as post,
        ):
            with self.assertRaises(CommandError):
                call_command("send_birthday_reminders", stdout=output, stderr=output)
            call_command("send_birthday_reminders", stdout=output)

        post.assert_called_once()
        self.assertEqual(BirthdayReminder.objects.get().status, BirthdayReminder.Status.FAILED)
