import re

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone

from .orders import Order, OrderNotice


def enabled_channels():
    channels = []
    if settings.ORDER_NOTICE_EMAIL:
        channels.append(OrderNotice.Channel.EMAIL)
    if all(settings.ORDER_WHATSAPP.values()):
        channels.append(OrderNotice.Channel.WHATSAPP)
    return channels


def send_order_email(order):
    path = reverse("wagtailsnippets_eventos_order:edit", args=[order.pk])
    admin_url = settings.WAGTAILADMIN_BASE_URL.rstrip("/") + path
    count = send_mail(
        "Pedido pagado · Kasa Victoria",
        (
            f"Pedido {order.reference} por COP {order.total:.2f}.\n"
            f"Fecha solicitada: {order.requested_date:%Y-%m-%d}.\n"
            f"Modalidad: {order.get_delivery_display()}.\n\n"
            f"Abre el pedido en Wagtail para coordinar la entrega: {admin_url}"
        ),
        settings.DEFAULT_FROM_EMAIL,
        [settings.ORDER_NOTICE_EMAIL],
    )
    if count != 1:
        raise RuntimeError("El servidor de correo no aceptó el aviso.")


def send_order_whatsapp(order):
    send_whatsapp_template(settings.ORDER_WHATSAPP, [
        str(order.reference),
        " ".join(order.name.split()),
        order.phone,
        order.requested_date.strftime("%d/%m/%Y"),
    ])


def validate_whatsapp_config(config):
    recipient = config["recipient"].removeprefix("+")
    if (
        not re.fullmatch(r"v\d+\.\d+", config["version"]) or not config["phone_id"].isdigit()
        or not re.fullmatch(r"[1-9][0-9]{7,14}", recipient)
    ):
        raise ValueError("Configuración de WhatsApp inválida.")
    return recipient


def send_whatsapp_template(config, parameters):
    recipient = validate_whatsapp_config(config)
    response = requests.post(
        f"https://graph.facebook.com/{config['version']}/{config['phone_id']}/messages",
        headers={"Authorization": f"Bearer {config['token']}"},
        json={
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": "template",
            "template": {
                "name": config["template"],
                "language": {"code": config["language"]},
                "components": [{
                    "type": "body",
                    "parameters": [{"type": "text", "text": value} for value in parameters],
                }],
            },
        },
        timeout=12,
        allow_redirects=False,
    )
    response.raise_for_status()
    result = response.json()
    if not isinstance(result, dict) or not result.get("messages"):
        raise RuntimeError("WhatsApp no confirmó la aceptación del aviso.")


def deliver_notice(notice):
    # Claim each channel once, even when two scheduled runs overlap.
    claimed = OrderNotice.objects.filter(
        pk=notice.pk, status=OrderNotice.Status.PENDING, is_test=False,
        order__payment_status=Order.PaymentStatus.PAID,
    ).update(
        status=OrderNotice.Status.SENDING, updated_at=timezone.now(),
    )
    if not claimed:
        return None
    state = OrderNotice.Status.FAILED
    try:
        if notice.channel == OrderNotice.Channel.EMAIL:
            send_order_email(notice.order)
        else:
            send_order_whatsapp(notice.order)
        state = OrderNotice.Status.SENT
    except (OSError, RuntimeError, ValueError):
        # An error may occur after the provider accepted the request. Verify before retrying.
        pass
    OrderNotice.objects.filter(pk=notice.pk).update(status=state, updated_at=timezone.now())
    return state


def pending_notices():
    return OrderNotice.objects.filter(
        status=OrderNotice.Status.PENDING, channel__in=enabled_channels(),
        order__payment_status=Order.PaymentStatus.PAID, is_test=False,
    ).select_related("order").order_by("pk")


def notify_whatsapp_after_payment(order_id):
    if OrderNotice.Channel.WHATSAPP not in enabled_channels():
        return
    notice = pending_notices().filter(order_id=order_id, channel=OrderNotice.Channel.WHATSAPP).first()
    if notice:
        deliver_notice(notice)
