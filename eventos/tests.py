from datetime import timedelta
from decimal import Decimal
from hashlib import sha256
from unittest.mock import Mock, patch

import requests

from django.core import mail
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import SnackProduct
from .orders import BoldTestPayment, Order, OrderNotice, record_verified_payment
from .shop_views import CART_KEY


class OrderFlowTests(TestCase):
    def setUp(self):
        self.product = SnackProduct.objects.create(name="Refrigerio", description="Prueba", price=Decimal("12500"))
        session = self.client.session
        session[CART_KEY] = {str(self.product.pk): 2}
        session.save()
        self.checkout = reverse("eventos:checkout")
        self.data = {
            "name": "Cliente de prueba", "email": "cliente@example.com", "phone": "+57 300 1234567",
            "requested_date": timezone.localdate() + timedelta(days=3),
        }

    def save_order(self):
        review = self.client.get(self.checkout).context["form"]["review"].value()
        response = self.client.post(self.checkout, {**self.data, "review": review})
        self.assertEqual(response.status_code, 302)
        return Order.objects.get(), response.url

    @override_settings(BOLD_TEST_ENABLED=False)
    def test_catalog_cart_and_checkout_through_public_routes(self):
        client = Client(enforce_csrf_checks=True)
        catalog = reverse("eventos:catalog")
        cart = reverse("eventos:cart")
        checkout = self.checkout
        other = SnackProduct.objects.create(name="Caja saludable", description="Fruta", price=Decimal("8000"))
        SnackProduct.objects.create(name="Producto oculto", description="Prueba", price=Decimal("9000"), active=False)

        response = client.get(catalog)
        self.assertContains(response, self.product.name)
        self.assertContains(response, other.name)
        self.assertNotContains(response, "Producto oculto")
        token = client.cookies["csrftoken"].value

        def change(product, operation, quantity=None):
            data = {"product": product.pk, "operation": operation, "csrfmiddlewaretoken": token}
            if quantity is not None:
                data["quantity"] = quantity
            return client.post(cart, data, headers={"Accept": "application/json"})

        self.assertEqual(change(self.product, "add", 2).json()["count"], 2)
        self.assertEqual(change(other, "add", 1).json()["count"], 3)
        self.assertEqual(change(self.product, "update", 3).status_code, 302)
        self.assertEqual(change(other, "remove").status_code, 302)
        self.assertEqual(change(self.product, "add", 999).status_code, 422)
        response = client.get(cart)
        self.assertEqual(response.context["subtotal"], Decimal("37500"))
        self.assertEqual(response.context["cart_count"], 3)

        page = client.get(checkout)
        self.assertNotContains(page, 'name="delivery"')
        self.assertContains(page, "te escribiremos por WhatsApp")
        self.assertEqual(page.context["form"]["requested_date"].value(), timezone.localdate() + timedelta(days=2))
        review = page.context["form"]["review"].value()
        data = {**self.data, "review": review, "csrfmiddlewaretoken": token}
        invalid = client.post(checkout, {**data, "requested_date": timezone.localdate() - timedelta(days=1)})
        self.assertEqual(invalid.status_code, 422)
        self.assertFalse(Order.objects.exists())

        response = client.post(checkout, {**data, "requested_date": "", "delivery": Order.Delivery.PICKUP})
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("37500"))
        self.assertEqual(order.items.get().quantity, 3)
        self.assertEqual(order.delivery, Order.Delivery.TO_COORDINATE)
        self.assertEqual(order.requested_date, timezone.localdate() + timedelta(days=2))
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)
        self.assertContains(client.get(response.url), "Pedido registrado")
        self.assertEqual(client.get(cart).context["cart_count"], 0)
        self.assertEqual(client.post(checkout, data).status_code, 302)
        self.assertEqual(Order.objects.count(), 1)

    def test_staff_can_coordinate_delivery_without_approving_payment(self):
        order, _ = self.save_order()
        self.client.force_login(get_user_model().objects.create_superuser(username="gestor"))
        url = reverse("wagtailsnippets_eventos_order:edit", args=[order.pk])
        self.assertContains(self.client.get(url), "2 × Refrigerio")
        self.assertEqual(self.client.post(url, {
            "delivery": Order.Delivery.PICKUP, "delivery_coordinated": "on", "payment_status": "paid",
        }).status_code, 302)
        order.refresh_from_db()
        self.assertTrue(order.delivery_coordinated)
        self.assertEqual(order.delivery, Order.Delivery.PICKUP)
        self.assertEqual(order.requested_date, self.data["requested_date"])
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)

    @override_settings(BOLD_TEST_ENABLED=True, BOLD_TEST_FLOW="link", BOLD_TEST_API_KEY="sandbox-identity")
    def test_bold_link_creation_and_verified_payment(self):
        order, order_url = self.save_order()
        prepare_url = reverse("eventos:prepare_payment", args=[order.reference])
        self.assertContains(self.client.get(order_url), "Generar enlace de pago de prueba")
        link = "LNK_TEST123"
        checkout_url = f"https://checkout.bold.co/payment/{link}"

        def voucher(**overrides):
            attempt = order.bold_attempts.get()
            return Mock(status_code=200, json=Mock(return_value={
                "id": link, "reference": str(attempt.reference), "is_sandbox": True,
                "total": 25000, "amount_type": "CLOSE", "status": "ACTIVE", **overrides,
            }))

        with (
            patch("eventos.bold_links.requests.post", return_value=Mock(
                status_code=200, json=Mock(return_value={"payload": {"payment_link": link, "url": checkout_url}}),
            )) as create,
            patch("eventos.bold_links.requests.get", side_effect=lambda *args, **kwargs: voucher()) as lookup,
        ):
            self.assertEqual(self.client.post(prepare_url).status_code, 302)
            attempt = order.bold_attempts.get()
            self.assertEqual(attempt.link_id, link)
            self.assertEqual(create.call_args.kwargs["json"]["reference"], str(attempt.reference))
            self.assertEqual(create.call_args.kwargs["json"]["amount"]["total_amount"], 25000)
            self.assertContains(self.client.get(order_url), checkout_url)
            self.assertNotContains(self.client.get(order_url), "sandbox-identity")
            self.client.post(prepare_url)
            create.assert_called_once()

            verify_url = reverse("eventos:verify_payment", args=[order.reference, attempt.reference])
            self.assertEqual(Client().post(verify_url).status_code, 404)
            for changes in ({"is_sandbox": False}, {"total": 24000}, {"reference": "another-order"}):
                lookup.side_effect = None
                lookup.return_value = voucher(status="PAID", transaction_id="txn-test", **changes)
                self.client.post(verify_url)
                order.refresh_from_db()
                self.assertIsNone(order.paid_at)
            lookup.return_value = voucher(status="PAID", transaction_id="txn-test")
            self.client.post(verify_url)
            self.client.post(verify_url)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(order.notices.filter(is_test=True).count(), 2)

    @override_settings(BOLD_TEST_ENABLED=True, BOLD_TEST_FLOW="link", BOLD_TEST_API_KEY="sandbox-identity")
    def test_bold_link_does_not_retry_an_uncertain_creation(self):
        order, _ = self.save_order()
        prepare_url = reverse("eventos:prepare_payment", args=[order.reference])
        with patch("eventos.bold_links.requests.post", side_effect=requests.Timeout) as create:
            for _ in range(2):
                self.assertEqual(self.client.post(prepare_url).status_code, 302)
        create.assert_called_once()
        attempt = order.bold_attempts.get()
        self.assertTrue(attempt.link_requested)
        self.assertIsNone(attempt.link_id)

    def test_stale_price_requires_review_and_order_is_private(self):
        review = self.client.get(self.checkout).context["form"]["review"].value()
        SnackProduct.objects.filter(pk=self.product.pk).update(price=Decimal("15000"))
        changed = self.client.post(self.checkout, {**self.data, "review": review})
        self.assertContains(changed, "El carrito cambió", status_code=422)
        self.assertFalse(Order.objects.exists())
        updated_review = changed.context["form"]["review"].value()
        response = self.client.post(self.checkout, {**self.data, "review": updated_review})
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("30000"))
        self.assertEqual(order.items.get().unit_price, Decimal("15000"))
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)
        self.assertFalse(order.notices.exists())
        self.assertEqual(Client().get(response.url).status_code, 404)
        self.assertContains(self.client.get(response.url), "Pendiente de pago")

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        ORDER_NOTICE_EMAIL="equipo@example.com",
        ORDER_WHATSAPP={
            "recipient": "573001234567", "phone_id": "1234", "token": "test",
            "version": "v27.0", "template": "pedido_pagado", "language": "es",
        },
    )
    def test_verification_queues_and_sends_each_channel_once(self):
        order, _ = self.save_order()
        with self.assertRaises(ValueError):
            record_verified_payment(order.reference, provider_reference="sandbox-payment", amount=1, currency="COP")
        self.assertFalse(order.notices.exists())
        with patch("eventos.order_notices.requests.post", return_value=Mock(
            json=Mock(return_value={"messages": [{"id": "sandbox-message"}]}),
        )) as whatsapp:
            with self.captureOnCommitCallbacks(execute=True) as callbacks:
                for _ in range(2):
                    record_verified_payment(order.reference, provider_reference="sandbox-payment", amount=order.total, currency="COP")
                whatsapp.assert_not_called()
            self.assertEqual(len(callbacks), 1)
            whatsapp.assert_called_once()
            payload = whatsapp.call_args.kwargs["json"]
            self.assertEqual(payload["to"], "573001234567")
            self.assertEqual(payload["template"]["components"][0]["parameters"], [
                {"type": "text", "text": str(order.reference)},
                {"type": "text", "text": order.name},
                {"type": "text", "text": order.phone},
                {"type": "text", "text": order.requested_date.strftime("%d/%m/%Y")},
            ])
            call_command("send_order_notices", verbosity=0)
            call_command("send_order_notices", verbosity=0)
            whatsapp.assert_called_once()
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn(order.email, mail.outbox[0].body)
        self.assertEqual(order.notices.filter(status=OrderNotice.Status.SENT).count(), 2)

    @override_settings(
        BOLD_TEST_ENABLED=True,
        BOLD_TEST_FLOW="button",
        BOLD_TEST_API_KEY="sandbox-identity",
        BOLD_TEST_SECRET_KEY="sandbox-secret",
        BOLD_TEST_RETURN_ORIGIN="https://shop.example.com",
        ORDER_NOTICE_EMAIL="equipo@example.com",
    )
    def test_bold_rejection_pending_and_verified_approval(self):
        order, order_url = self.save_order()
        prepare_url = reverse("eventos:prepare_payment", args=[order.reference])
        self.assertEqual(Client().post(prepare_url).status_code, 404)
        self.client.post(prepare_url)
        self.client.post(prepare_url)
        first = order.bold_attempts.get()
        signature = sha256(f"{first.reference}25000COPsandbox-secret".encode()).hexdigest()
        page = self.client.get(order_url)
        self.assertContains(page, f'data-order-id="{first.reference}"')
        self.assertContains(page, f'data-integrity-signature="{signature}"')
        self.assertNotContains(page, "sandbox-secret")
        self.assertContains(page, f'https://shop.example.com{order_url}')

        verify_url = reverse("eventos:verify_payment", args=[order.reference, first.reference])
        self.client.get(order_url, {"bold-order-id": first.reference, "bold-tx-status": "approved"})
        self.assertFalse(order.notices.exists())

        def voucher(attempt, status, transaction_id, **changes):
            return Mock(status_code=200, json=Mock(return_value={
                "reference_id": str(attempt.reference), "payment_status": status,
                "transaction_id": transaction_id, "total": 25000, **changes,
            }))

        with patch("eventos.bold.requests.get") as get_voucher:
            get_voucher.return_value = voucher(first, "REJECTED", "test-rejected")
            self.assertEqual(self.client.post(verify_url).status_code, 302)
            order.refresh_from_db()
            self.assertEqual(order.payment_status, Order.PaymentStatus.REJECTED)
            self.assertEqual(order.bold_attempts.get().transaction_id, "test-rejected")
            self.assertFalse(order.notices.exists())

            self.client.post(prepare_url)
            second = order.bold_attempts.get(status=BoldTestPayment.Status.PENDING)
            self.assertNotEqual(first.reference, second.reference)
            verify_url = reverse("eventos:verify_payment", args=[order.reference, second.reference])
            self.assertEqual(Client().post(verify_url).status_code, 404)

            get_voucher.return_value = voucher(second, "PENDING", "test-approved")
            self.client.post(verify_url)
            order.refresh_from_db()
            self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)
            self.assertFalse(order.notices.exists())
            self.assertNotContains(self.client.get(order_url), "data-bold-button")

            for changes in ({"total": 24000}, {"reference_id": str(first.reference)}, {"currency": "USD"}):
                get_voucher.return_value = voucher(second, "APPROVED", "test-approved", **changes)
                self.client.post(verify_url)
                self.assertFalse(order.notices.exists())

            get_voucher.return_value = voucher(second, "APPROVED", "test-approved")
            self.client.post(verify_url)
            self.client.post(verify_url)
            get_voucher.assert_called_with(
                f"https://payments.api.bold.co/v2/payment-voucher/{second.reference}",
                headers={"Authorization": "x-api-key sandbox-identity"},
                timeout=(3, 5), allow_redirects=False,
            )
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(order.payment_reference, "test-approved")
        self.assertEqual(order.notices.filter(status=OrderNotice.Status.PENDING, is_test=True).count(), 2)
        with patch("eventos.management.commands.send_order_notices.deliver_notice") as deliver:
            call_command("send_order_notices", verbosity=0)
            deliver.assert_not_called()
