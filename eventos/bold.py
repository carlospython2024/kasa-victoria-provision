from decimal import Decimal, InvalidOperation
from hashlib import sha256
from urllib.parse import urlsplit

import requests
from django.conf import settings
from django.db import transaction
from django.urls import reverse

from .orders import BoldTestPayment, Order, record_verified_payment


CURRENCY = "COP"
MINIMUM_AMOUNT = Decimal("1000")


class BoldVerificationError(Exception):
    pass


def sandbox_enabled():
    return bool(settings.BOLD_TEST_ENABLED and settings.BOLD_TEST_API_KEY and (
        settings.BOLD_TEST_FLOW == "link"
        or settings.BOLD_TEST_FLOW == "button" and settings.BOLD_TEST_SECRET_KEY
    ))


def payable(order):
    return order.total >= MINIMUM_AMOUNT and order.total == order.total.to_integral_value()


@transaction.atomic
def prepare_attempt(order):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.payment_status == Order.PaymentStatus.PAID or not payable(order):
        return None
    attempt, _ = BoldTestPayment.objects.get_or_create(
        order=order, status=BoldTestPayment.Status.PENDING, defaults={"method": settings.BOLD_TEST_FLOW},
    )
    if order.payment_status == Order.PaymentStatus.REJECTED:
        order.payment_status = Order.PaymentStatus.PENDING
        order.save(update_fields=["payment_status"])
    return attempt


def return_url_for(order):
    origin = urlsplit(settings.BOLD_TEST_RETURN_ORIGIN)
    if origin.scheme == "https" and origin.hostname and not (
        origin.path or origin.query or origin.fragment or origin.username or origin.password
    ):
        return settings.BOLD_TEST_RETURN_ORIGIN + reverse(
            "eventos:order", args=[order.reference],
        )
    return ""


def button_configuration(attempt):
    reference = str(attempt.reference)
    amount = str(int(attempt.order.total))
    signed_text = f"{reference}{amount}{CURRENCY}{settings.BOLD_TEST_SECRET_KEY}"
    return {
        "reference": reference, "amount": amount, "currency": CURRENCY,
        "api_key": settings.BOLD_TEST_API_KEY, "signature": sha256(signed_text.encode()).hexdigest(),
        "return_url": return_url_for(attempt.order),
    }


def fetch_voucher(attempt):
    try:
        response = requests.get(
            f"https://payments.api.bold.co/v2/payment-voucher/{attempt.reference}",
            headers={"Authorization": f"x-api-key {settings.BOLD_TEST_API_KEY}"},
            timeout=(3, 5),
            allow_redirects=False,
        )
        if response.status_code != 200:
            raise BoldVerificationError("Bold no respondió con un comprobante. Intenta de nuevo en unos minutos.")
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        raise BoldVerificationError("No pudimos consultar a Bold. Intenta de nuevo en unos minutos.") from error
    if not isinstance(data, dict) or data.get("reference_id") != str(attempt.reference):
        raise BoldVerificationError("La referencia devuelta por Bold no coincide.")
    return data


def verify_attempt(attempt):
    if attempt.status != BoldTestPayment.Status.PENDING:
        return attempt

    data = fetch_voucher(attempt)
    observed = data.get("payment_status")
    if observed == "NO_TRANSACTION_FOUND":
        return attempt

    try:
        amount = Decimal(str(data.get("total")))
    except InvalidOperation as error:
        raise BoldVerificationError("El importe del comprobante no es válido.") from error
    # The voucher may omit currency. The signed button and its unique reference are fixed to COP.
    if not amount.is_finite() or amount != attempt.order.total or data.get("currency", CURRENCY) != CURRENCY:
        raise BoldVerificationError("El importe o la moneda devueltos por Bold no coinciden.")
    provider_reference = data.get("transaction_id")
    if not isinstance(provider_reference, str) or not 1 <= len(provider_reference.strip()) <= 120:
        raise BoldVerificationError("El comprobante no tiene una referencia de transacción válida.")
    if observed not in {"PENDING", "PROCESSING", "APPROVED", "REJECTED", "FAILED"}:
        raise BoldVerificationError("Bold devolvió un estado que requiere revisión.")

    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=attempt.order_id)
        attempt = BoldTestPayment.objects.select_for_update().get(pk=attempt.pk)
        if attempt.status != BoldTestPayment.Status.PENDING or order.payment_status == Order.PaymentStatus.PAID:
            return attempt
        if attempt.transaction_id and attempt.transaction_id != provider_reference:
            raise BoldVerificationError("La referencia de transacción cambió. Revisa el pago en Bold.")
        attempt.transaction_id = provider_reference
        if observed == "APPROVED":
            record_verified_payment(
                order.reference, provider_reference=provider_reference, amount=amount,
                currency=CURRENCY, is_test=True,
            )
            attempt.status = BoldTestPayment.Status.APPROVED
        elif observed in {"REJECTED", "FAILED"}:
            attempt.status = BoldTestPayment.Status.REJECTED
            order.payment_status = Order.PaymentStatus.REJECTED
            order.save(update_fields=["payment_status"])
        else:
            attempt.processing = True
        attempt.save(update_fields=["status", "transaction_id", "processing"])
    return attempt
