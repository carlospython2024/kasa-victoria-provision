import re
from decimal import Decimal, InvalidOperation
from time import time_ns
from urllib.parse import urlsplit

import requests
from django.conf import settings
from django.db import transaction

from .bold import CURRENCY, BoldVerificationError, return_url_for
from .orders import BoldTestPayment, Order, record_verified_payment


API_URL = "https://integrations.api.bold.co/online/link/v1"
CHECKOUT_URL = "https://checkout.bold.co/payment/"
LINK_ID = re.compile(r"LNK_[A-Za-z0-9_-]{1,80}")
LINK_STATES = {"ACTIVE", "PROCESSING", "PAID", "REJECTED", "CANCELLED", "EXPIRED"}


def api_request(method, url, **kwargs):
    try:
        return method(
            url, headers={"Authorization": f"x-api-key {settings.BOLD_TEST_API_KEY}"},
            timeout=(4, 8), allow_redirects=False, **kwargs,
        )
    except requests.RequestException as error:
        raise BoldVerificationError("No pudimos comunicarnos con Bold. Revisa el estado del intento antes de reintentarlo.") from error


def response_data(response):
    if not 200 <= response.status_code < 300:
        raise BoldVerificationError(f"Bold no pudo procesar la solicitud (HTTP {response.status_code}).")
    try:
        data = response.json()
    except ValueError as error:
        raise BoldVerificationError("Bold devolvió una respuesta que no pudimos leer.") from error
    if not isinstance(data, dict) or data.get("errors"):
        raise BoldVerificationError("Bold no confirmó la operación. Revisa el intento en el panel de Bold.")
    result = data.get("payload", data)
    if not isinstance(result, dict):
        raise BoldVerificationError("Bold no devolvió los datos del enlace.")
    return result


def create_link(attempt):
    if attempt.method != BoldTestPayment.Method.LINK:
        raise BoldVerificationError("Este intento se inició con el botón anterior.")
    if attempt.link_id:
        return verify_link(attempt)

    # Persist the reservation before contacting Bold so a timeout or double click
    # cannot silently create two payable links for the same order.
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=attempt.order_id)
        attempt = BoldTestPayment.objects.select_for_update().get(pk=attempt.pk)
        if order.paid_at or attempt.status != BoldTestPayment.Status.PENDING:
            return attempt
        if attempt.link_requested:
            raise BoldVerificationError("Ya se solicitó este enlace. Si no aparece, consulta el intento en el panel de Bold.")
        attempt.link_requested = True
        attempt.save(update_fields=["link_requested"])

    body = {
        "amount_type": "CLOSE",
        "amount": {"currency": CURRENCY, "total_amount": int(order.total), "tip_amount": 0},
        "description": "Pedido Kasa Victoria en modo de pruebas",
        "reference": str(attempt.reference),
        "expiration_date": time_ns() + 30 * 60 * 10**9,
    }
    callback = return_url_for(order)
    if callback:
        body["callback_url"] = callback
    response = api_request(requests.post, API_URL, json=body)
    if response.status_code in {400, 401, 403, 422}:
        BoldTestPayment.objects.filter(pk=attempt.pk, link_id__isnull=True).update(link_requested=False)
    data = response_data(response)
    link_id = data.get("payment_link")
    url = data.get("url")
    if not isinstance(link_id, str) or not LINK_ID.fullmatch(link_id) or not isinstance(url, str):
        raise BoldVerificationError("Bold no devolvió un enlace de pago válido.")
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc != "checkout.bold.co" or parts.path != f"/payment/{link_id}":
        raise BoldVerificationError("Bold devolvió un enlace de pago inesperado.")
    attempt.link_id = link_id
    attempt.save(update_fields=["link_id"])
    return verify_link(attempt)


def verify_link(attempt):
    if attempt.status != BoldTestPayment.Status.PENDING or not attempt.link_id:
        return attempt
    data = response_data(api_request(requests.get, f"{API_URL}/{attempt.link_id}"))
    if data.get("is_sandbox") is not True:
        raise BoldVerificationError("Bold no confirmó que el enlace esté en modo de pruebas.")
    if data.get("id") != attempt.link_id or data.get("reference") != str(attempt.reference):
        raise BoldVerificationError("La referencia del enlace no coincide con el pedido.")
    try:
        amount = Decimal(str(data.get("total")))
    except InvalidOperation as error:
        raise BoldVerificationError("Bold devolvió un importe inválido.") from error
    # The link API may omit currency on lookup. Creation fixes the amount in COP.
    if (
        not amount.is_finite() or amount != attempt.order.total
        or data.get("currency", CURRENCY) != CURRENCY or data.get("amount_type") != "CLOSE"
    ):
        raise BoldVerificationError("El importe o la moneda del enlace no coincide con el pedido.")
    status = data.get("status")
    if status not in LINK_STATES:
        raise BoldVerificationError("Bold devolvió un estado del enlace que requiere revisión.")

    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=attempt.order_id)
        attempt = BoldTestPayment.objects.select_for_update().get(pk=attempt.pk)
        if attempt.status != BoldTestPayment.Status.PENDING or order.paid_at:
            return attempt
        attempt.link_status = status
        attempt.processing = status == "PROCESSING"
        if status == "PAID":
            provider_reference = data.get("transaction_id")
            if not isinstance(provider_reference, str) or not 1 <= len(provider_reference.strip()) <= 120:
                raise BoldVerificationError("Bold no devolvió una referencia de transacción válida.")
            record_verified_payment(
                order.reference, provider_reference=provider_reference, amount=amount, currency=CURRENCY, is_test=True,
            )
            attempt.transaction_id = provider_reference
            attempt.status = BoldTestPayment.Status.APPROVED
        elif status == "EXPIRED":
            attempt.status = BoldTestPayment.Status.REJECTED
            order.payment_status = Order.PaymentStatus.REJECTED
            order.save(update_fields=["payment_status"])
        attempt.save(update_fields=["link_status", "processing", "status", "transaction_id"])
    return attempt
