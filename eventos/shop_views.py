from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core import signing
from django.core.validators import RegexValidator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from . import bold, bold_links
from .models import EventsPage, SnackProduct
from .orders import BoldTestPayment, Order, OrderItem


CART_KEY = "eventos_cart"
MAX_QUANTITY = 999
CHECKOUT_KEY = "eventos_checkout"
ORDER_SESSION_KEY = "eventos_orders"


def cart_count(request):
    quantities = request.session.get(CART_KEY, {})
    available_ids = SnackProduct.objects.filter(
        pk__in=quantities, active=True,
    ).values_list("pk", flat=True)
    return sum(quantities[str(product_id)] for product_id in available_ids)


def shop_context(request):
    return {
        "shop_page": EventsPage.objects.live().select_related("logo", "hero_image").first(),
        "cart_count": cart_count(request),
    }


def cart_response(request, message, *, status=200):
    if request.headers.get("Accept") == "application/json":
        return JsonResponse({"message": message, "count": cart_count(request)}, status=status)
    if status == 200:
        messages.success(request, message)
    else:
        messages.error(request, message)
    return redirect("eventos:cart")


class CartChangeForm(forms.Form):
    product = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    operation = forms.ChoiceField(choices=[("add", "Agregar"), ("update", "Actualizar"), ("remove", "Quitar")])
    quantity = forms.IntegerField(required=False, min_value=1, max_value=MAX_QUANTITY)

    def clean(self):
        data = super().clean()
        if data.get("operation") == "update" and data.get("quantity") is None and "quantity" not in self.errors:
            self.add_error("quantity", "Indica una cantidad.")
        return data


class CheckoutForm(forms.Form):
    name = forms.CharField(label="Nombre", max_length=120, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    email = forms.EmailField(label="Correo electrónico", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    phone = forms.CharField(
        label="WhatsApp o teléfono", max_length=20,
        validators=[RegexValidator(r"^\+?[0-9 ()-]+$", "Ingresa un teléfono válido.")],
        widget=forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
    )
    requested_date = forms.DateField(
        label="Fecha del pedido (opcional)",
        required=False,
        help_text="Si la dejas vacía, usaremos una fecha dentro de dos días.",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    review = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.today = timezone.localdate()
        self.default_requested_date = self.today + timedelta(days=2)
        self.initial.setdefault("requested_date", self.default_requested_date)
        self.fields["requested_date"].widget.attrs["min"] = self.today.isoformat()

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if not 7 <= sum(character.isdigit() for character in phone) <= 15:
            raise forms.ValidationError("Ingresa un teléfono válido.")
        return phone

    def clean_requested_date(self):
        date = self.cleaned_data["requested_date"] or self.default_requested_date
        if date < self.today:
            raise forms.ValidationError("La fecha solicitada no puede estar en el pasado.")
        return date


def checkout_items(quantities, *, lock=False):
    products = SnackProduct.objects.filter(pk__in=quantities, active=True)
    if lock:
        products = products.select_for_update()
    items = []
    for product in products:
        quantity = quantities[str(product.pk)]
        if product.price is None or product.price <= 0 or not 1 <= quantity <= MAX_QUANTITY:
            return []
        items.append((product, quantity))
    return items if len(items) == len(quantities) else []


def checkout_snapshot(items, reference):
    return [reference, sorted([product.pk, quantity, str(product.price)] for product, quantity in items)]


def checkout_total(items):
    return sum((product.price * quantity for product, quantity in items), Decimal("0"))


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def checkout(request):
    quantities = request.session.get(CART_KEY, {})
    items = checkout_items(quantities)
    if not items:
        messages.error(request, "Revisa el carrito. Para hacer un pedido, todos los productos deben estar disponibles y tener precio.")
        return redirect("eventos:cart")

    reference = request.session.get(CHECKOUT_KEY)
    if reference is None:
        reference = str(uuid4())
        request.session[CHECKOUT_KEY] = reference

    snapshot = checkout_snapshot(items, reference)
    signed_review = signing.dumps(snapshot, salt="eventos.checkout")
    form = CheckoutForm(initial={"review": signed_review})
    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                reviewed = signing.loads(form.cleaned_data["review"], salt="eventos.checkout", max_age=3600)
            except signing.BadSignature:
                reviewed = None
            with transaction.atomic():
                items = checkout_items(quantities, lock=True)
                if not items:
                    messages.error(request, "Cambió la disponibilidad del carrito. Revísalo antes de continuar.")
                    return redirect("eventos:cart")
                snapshot = checkout_snapshot(items, reference)
                if reviewed == snapshot:
                    data = form.cleaned_data
                    order, created = Order.objects.get_or_create(reference=reference, defaults={
                        "name": data["name"], "email": data["email"], "phone": data["phone"],
                        "requested_date": data["requested_date"],
                        "total": checkout_total(items),
                    })
                    if created:
                        OrderItem.objects.bulk_create([
                            OrderItem(order=order, product_name=product.name, quantity=quantity, unit_price=product.price)
                            for product, quantity in items
                        ])
                    request.session.pop(CART_KEY, None)
                    request.session.pop(CHECKOUT_KEY, None)
                    previous_orders = request.session.get(ORDER_SESSION_KEY, [])
                    request.session[ORDER_SESSION_KEY] = [*previous_orders[-9:], str(order.reference)]
                    return redirect("eventos:order", reference=order.reference)

            updated = request.POST.copy()
            updated["review"] = signing.dumps(snapshot, salt="eventos.checkout")
            form = CheckoutForm(updated)
            form.add_error(None, "El carrito cambió o el resumen caducó. Revisa el total y confirma de nuevo.")

    return render(request, "eventos/checkout.html", {
        **shop_context(request), "form": form, "items": items, "total": checkout_total(items),
    }, status=422 if request.method == "POST" else 200)


def session_order(request, reference):
    allowed = request.session.get(ORDER_SESSION_KEY, [])
    return get_object_or_404(Order, reference=reference, reference__in=allowed)


@never_cache
@require_safe
def order_detail(request, reference):
    order = session_order(request, reference)
    attempt = order.bold_attempts.first()
    configured = bold.sandbox_enabled()
    button = None
    payment_link = ""
    legacy_attempt = bool(attempt and attempt.method == BoldTestPayment.Method.BUTTON and settings.BOLD_TEST_FLOW == "link")
    if configured and attempt and attempt.status == BoldTestPayment.Status.PENDING:
        if attempt.method == BoldTestPayment.Method.LINK and attempt.link_id and attempt.link_status == "ACTIVE":
            payment_link = f"{bold_links.CHECKOUT_URL}{attempt.link_id}"
        elif (
            attempt.method == BoldTestPayment.Method.BUTTON and not legacy_attempt
            and not attempt.processing and "bold-order-id" not in request.GET
        ):
            button = bold.button_configuration(attempt)
    return render(request, "eventos/order.html", {
        **shop_context(request), "order": order, "attempt": attempt, "bold_button": button,
        "bold_link_flow": settings.BOLD_TEST_FLOW == "link", "bold_payment_link": payment_link,
        "legacy_attempt": legacy_attempt,
        "bold_configured": configured, "bold_payable": bold.payable(order),
        "awaiting_bold": attempt is not None and attempt.status == BoldTestPayment.Status.PENDING,
    })


@never_cache
@require_POST
def prepare_order_payment(request, reference):
    order = session_order(request, reference)
    if bold.sandbox_enabled():
        try:
            attempt = bold.prepare_attempt(order)
            if attempt and attempt.method == BoldTestPayment.Method.LINK:
                bold_links.create_link(attempt)
        except bold.BoldVerificationError as error:
            messages.error(request, str(error))
        except IntegrityError:
            # A concurrent request can create the same pending attempt first.
            if not order.bold_attempts.filter(status=BoldTestPayment.Status.PENDING).exists():
                raise
    return redirect("eventos:order", reference=reference)


@never_cache
@require_POST
def verify_order_payment(request, reference, attempt_id):
    order = session_order(request, reference)
    if bold.sandbox_enabled():
        attempt = get_object_or_404(order.bold_attempts, reference=attempt_id)
        try:
            if attempt.method == BoldTestPayment.Method.LINK:
                attempt = bold_links.verify_link(attempt)
            else:
                attempt = bold.verify_attempt(attempt)
        except bold.BoldVerificationError as error:
            messages.error(request, str(error))
        except (ValueError, IntegrityError):
            messages.error(request, "No se pudo asociar el comprobante al pedido. Revisa la transacción en Bold.")
        else:
            if attempt.status == BoldTestPayment.Status.PENDING:
                messages.info(request, "Bold todavía no confirma el resultado. Vuelve a consultar en unos minutos.")
            else:
                messages.info(request, f"Estado verificado en Bold: {attempt.get_status_display().lower()}.")
    return redirect("eventos:order", reference=reference)


@require_safe
def catalog(request):
    products = SnackProduct.objects.filter(active=True).select_related("image")
    query = request.GET.get("q", "").strip()[:100]
    featured = request.GET.get("vista") == "destacados"
    has_featured = products.filter(featured=True).exists()
    if featured:
        products = products.filter(featured=True)
    if query:
        for word in query.split():
            products = products.filter(Q(name__icontains=word) | Q(description__icontains=word))
    return render(request, "eventos/catalog.html", {
        **shop_context(request), "products": list(products), "query": query,
        "featured": featured, "has_featured": has_featured,
    })


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def cart(request):
    quantities = request.session.get(CART_KEY, {})
    if request.method == "POST":
        data = request.POST.copy()
        if data.get("operation") == "remove":
            data.pop("quantity", None)
        form = CartChangeForm(data)
        if not form.is_valid():
            return cart_response(request, "No se pudo actualizar el carrito. Usa una cantidad entre 1 y 999.", status=422)
        data = form.cleaned_data
        key = str(data["product"])
        if data["operation"] == "remove":
            quantities.pop(key, None)
        elif SnackProduct.objects.filter(pk=data["product"], active=True).exists():
            quantity = data["quantity"] or 1
            if data["operation"] == "add":
                quantity += quantities.get(key, 0)
            if quantity > MAX_QUANTITY:
                return cart_response(request, "El máximo por refrigerio es de 999 unidades.", status=422)
            quantities[key] = quantity
        else:
            quantities.pop(key, None)
            request.session[CART_KEY] = quantities
            return cart_response(request, "Ese refrigerio ya no está disponible.", status=404)
        request.session[CART_KEY] = quantities
        if data["operation"] == "add":
            return cart_response(request, "Agregado al carrito.")
        return redirect("eventos:cart")

    items = []
    subtotal = Decimal("0")
    for product in SnackProduct.objects.filter(pk__in=quantities, active=True):
        quantity = quantities[str(product.pk)]
        line_total = product.price * quantity if product.price is not None else None
        items.append({"product": product, "quantity": quantity, "line_total": line_total})
        if line_total is not None:
            subtotal += line_total
    available_keys = {str(item["product"].pk) for item in items}
    return render(request, "eventos/cart.html", {
        **shop_context(request),
        "items": items,
        "subtotal": subtotal,
        "has_unpriced": any(item["line_total"] is None for item in items),
        "unavailable_keys": [key for key in quantities if key not in available_keys],
    })
