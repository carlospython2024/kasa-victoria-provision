import uuid
from decimal import Decimal

from django.db import models, transaction
from django.utils import timezone


class Order(models.Model):
    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pendiente de pago"
        PAID = "paid", "Pagado"
        REJECTED = "rejected", "Pago rechazado"

    class Delivery(models.TextChoices):
        TO_COORDINATE = "pending", "Por coordinar"
        DELIVERY = "delivery", "Entrega a domicilio"
        PICKUP = "pickup", "Recogida coordinada"

    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField("Nombre", max_length=120)
    email = models.EmailField("Correo")
    phone = models.CharField("WhatsApp o teléfono", max_length=20)
    requested_date = models.DateField("Fecha solicitada")
    delivery = models.CharField("Modalidad de envío", max_length=12, choices=Delivery, default=Delivery.TO_COORDINATE)
    total = models.DecimalField("Total (COP)", max_digits=18, decimal_places=2)
    payment_status = models.CharField("Pago", max_length=12, choices=PaymentStatus, default=PaymentStatus.PENDING)
    payment_reference = models.CharField("Referencia de la pasarela", max_length=120, null=True, blank=True, unique=True)
    paid_at = models.DateTimeField("Fecha de pago", null=True, blank=True)
    delivery_coordinated = models.BooleanField("Entrega coordinada", default=False)
    created_at = models.DateTimeField("Creado", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"

    def __str__(self):
        return str(self.reference)

    @property
    def items_summary(self):
        return "\n".join(
            f"{item.quantity} × {item.product_name} · COP {item.unit_price:.2f} c/u"
            for item in self.items.all()
        )

    @property
    def notices_summary(self):
        return "\n".join(
            f"{notice.get_channel_display()} · {notice.get_status_display()}"
            + (" (prueba, sin envío real)" if notice.is_test else "")
            for notice in self.notices.all()
        ) or "Los avisos se generan al confirmar el pago."

    @property
    def bold_attempts_summary(self):
        return "\n".join(
            f"{attempt.reference} · {attempt.get_status_display()}"
            + (f" · {attempt.transaction_id}" if attempt.transaction_id else "")
            for attempt in self.bold_attempts.all()
        ) or "Sin intentos de pago en Bold."


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product_name = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=11, decimal_places=2)


class OrderNotice(models.Model):
    class Channel(models.TextChoices):
        EMAIL = "email", "Correo"
        WHATSAPP = "whatsapp", "WhatsApp"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        SENDING = "sending", "Enviando"
        SENT = "sent", "Aceptado por el proveedor"
        FAILED = "failed", "Error de envío"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="notices")
    channel = models.CharField(max_length=8, choices=Channel)
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    is_test = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order", "channel"], name="unique_order_notice_channel"),
        ]


@transaction.atomic
def record_verified_payment(reference, *, provider_reference, amount, currency, is_test=False):
    """Store an approval already verified by the payment integration."""
    order = Order.objects.select_for_update().get(reference=reference)
    if currency != "COP" or Decimal(amount) != order.total or not provider_reference:
        raise ValueError("El pago no coincide con el pedido.")
    if order.payment_status == Order.PaymentStatus.PAID:
        if order.payment_reference != provider_reference:
            raise ValueError("El pedido ya está asociado a otro pago.")
        return order

    order.payment_status = Order.PaymentStatus.PAID
    order.payment_reference = provider_reference
    order.paid_at = timezone.now()
    order.save(update_fields=["payment_status", "payment_reference", "paid_at"])
    OrderNotice.objects.bulk_create([
        OrderNotice(order=order, channel=channel, is_test=is_test) for channel in OrderNotice.Channel.values
    ])
    if not is_test:
        from .order_notices import notify_whatsapp_after_payment

        transaction.on_commit(lambda: notify_whatsapp_after_payment(order.pk), robust=True)
    return order


class BoldTestPayment(models.Model):
    class Method(models.TextChoices):
        BUTTON = "button", "Botón de pagos"
        LINK = "link", "Link de pagos"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        APPROVED = "approved", "Aprobado"
        REJECTED = "rejected", "Rechazado"

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="bold_attempts")
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    transaction_id = models.CharField(max_length=120, unique=True, null=True, blank=True)
    processing = models.BooleanField(default=False)
    method = models.CharField(max_length=8, choices=Method, default=Method.BUTTON)
    link_id = models.CharField(max_length=90, unique=True, null=True, blank=True)
    link_requested = models.BooleanField(default=False)
    link_status = models.CharField(max_length=16, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["order"], condition=models.Q(status="pending"), name="one_pending_bold_attempt_per_order",
            ),
        ]
