from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.http import HttpResponseRedirect
from django.utils.cache import patch_cache_control
from wagtail import blocks
from wagtail.admin.panels import FieldPanel, MultiFieldPanel, ObjectList, TabbedInterface
from wagtail.fields import StreamField
from wagtail.images.blocks import ImageChooserBlock
from wagtail.models import Page

from .birthday_records import BirthdayReminder, BirthdaySignup  # Registers the birthday models with Django.
from .forms import QuoteForm
from .orders import BoldTestPayment, Order, OrderItem, OrderNotice  # Registers the shop models with Django.
from .validators import validate_event_link


class OfferBlock(blocks.StructBlock):
    name = blocks.CharBlock(label="Nombre", max_length=100)
    description = blocks.TextBlock(label="Descripción")
    button_label = blocks.CharBlock(label="Texto del botón", max_length=100)
    visible = blocks.BooleanBlock(label="Mostrar en la página", required=False, default=True)

    class Meta:
        label = "Ficha"
        label_format = "{name}"


class SnackBlock(OfferBlock):
    image = ImageChooserBlock(label="Foto")
    image_alt = blocks.CharBlock(label="Texto alternativo", max_length=160)


class SnackProduct(models.Model):
    name = models.CharField("Nombre", max_length=100)
    description = models.TextField("Descripción")
    image = models.ForeignKey(
        "wagtailimages.Image", verbose_name="Foto", null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    image_alt = models.CharField("Texto alternativo", max_length=160, blank=True)
    price = models.DecimalField(
        "Precio unitario (COP)", max_digits=11, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    active = models.BooleanField("Visible en el catálogo", default=True)
    featured = models.BooleanField("Mostrar en el carrusel", default=False)
    position = models.PositiveIntegerField("Orden de aparición", default=0)

    class Meta:
        ordering = ["position", "pk"]
        verbose_name = "Refrigerio"
        verbose_name_plural = "Refrigerios"

    def __str__(self):
        return self.name


class QuoteService(models.Model):
    name = models.CharField("Nombre", max_length=100)
    active = models.BooleanField("Disponible para cotizar", default=True)
    position = models.PositiveIntegerField("Orden de aparición", default=0)

    class Meta:
        ordering = ["position", "pk"]
        verbose_name = "Servicio cotizable"
        verbose_name_plural = "Servicios cotizables"

    def __str__(self):
        return self.name


class QuoteRequest(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Nueva"
        IN_PROGRESS = "in_progress", "En atención"
        CLOSED = "closed", "Cerrada"

    name = models.CharField("Nombre", max_length=120)
    email = models.EmailField("Correo electrónico")
    city = models.CharField("Ciudad", max_length=100)
    guests = models.PositiveIntegerField("Número de personas")
    event_date = models.DateField("Fecha aproximada", null=True, blank=True)
    service = models.CharField("Servicio", max_length=100)
    comment = models.TextField("Comentario", blank=True, max_length=2000)
    status = models.CharField("Estado", max_length=16, choices=Status, default=Status.NEW)
    created_at = models.DateTimeField("Recibida", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "Solicitud de cotización"
        verbose_name_plural = "Solicitudes de cotización"

    def __str__(self):
        return f"{self.name} · {self.service}"


class EventsPage(Page):
    template = "eventos/events_page.html"
    max_count = 1
    subpage_types = []

    brand_name = models.CharField("Nombre de la marca", max_length=80, default="Kasa Victoria")
    logo = models.ForeignKey(
        "wagtailimages.Image", verbose_name="Logo", null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    announcement_enabled = models.BooleanField("Mostrar franja superior", default=True)
    announcement_text = models.CharField("Mensaje", max_length=180, blank=True)
    announcement_label = models.CharField("Texto del enlace", max_length=80, blank=True)
    announcement_url = models.CharField(
        "Destino del enlace", max_length=500, default="#cotizar", blank=True,
        validators=[validate_event_link],
    )
    nav_quote = models.CharField("Botón de cotización", max_length=60, default="Cotizar mi evento")
    invitations_label = models.CharField("Enlace a invitaciones", max_length=80, default="Invitaciones digitales")
    invitations_url = models.CharField(
        "Destino de invitaciones", max_length=500, blank=True, validators=[validate_event_link],
    )

    hero_label = models.CharField("Etiqueta", max_length=80)
    hero_heading = models.CharField("Título", max_length=100)
    hero_emphasis = models.CharField("Última línea destacada", max_length=60, blank=True)
    hero_description = models.TextField("Descripción")
    hero_image = models.ForeignKey(
        "wagtailimages.Image", verbose_name="Foto de portada", null=True,
        on_delete=models.PROTECT, related_name="+",
    )
    hero_alt = models.CharField("Texto alternativo", max_length=160)
    hero_primary_label = models.CharField("Texto del botón principal", max_length=80)
    hero_primary_url = models.CharField(
        "Destino del botón principal", max_length=500, default="#cotizar", validators=[validate_event_link],
    )
    hero_secondary_label = models.CharField("Texto del segundo botón", max_length=80)
    hero_secondary_url = models.CharField(
        "Destino del segundo botón", max_length=500, default="#refrigerios", validators=[validate_event_link],
    )

    snacks_label = models.CharField("Etiqueta y enlace de navegación", max_length=80)
    snacks_heading = models.TextField("Título", max_length=100)
    snacks_description = models.TextField("Descripción")
    snacks = StreamField([("ficha", SnackBlock())], verbose_name="Fichas de refrigerios", blank=True)

    coffee_label = models.CharField("Etiqueta y enlace de navegación", max_length=80)
    coffee_heading = models.CharField("Título", max_length=100)
    coffee_description = models.TextField("Descripción")
    coffee_button = models.CharField("Texto del botón", max_length=80)
    coffee_service = models.ForeignKey(
        QuoteService, verbose_name="Servicio que preselecciona el botón", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    coffee_image = models.ForeignKey(
        "wagtailimages.Image", verbose_name="Foto del café", null=True, blank=True,
        on_delete=models.PROTECT, related_name="+", help_text="Si queda vacía, se muestra la imagen provisional.",
    )
    coffee_alt = models.CharField("Texto alternativo", max_length=160)

    extras_heading = models.CharField("Título de complementos", max_length=100)
    extras = StreamField([("ficha", OfferBlock())], verbose_name="Complementos", blank=True)

    care_label = models.CharField("Etiqueta y enlace de navegación", max_length=80)
    care_heading = models.CharField("Título", max_length=100)
    care_description = models.TextField("Descripción")
    care_image = models.ForeignKey(
        "wagtailimages.Image", verbose_name="Foto del compromiso", null=True,
        on_delete=models.PROTECT, related_name="+",
    )
    care_alt = models.CharField("Texto alternativo", max_length=160)

    quote_label = models.CharField("Etiqueta de cotización", max_length=80)
    quote_heading = models.CharField("Título de cotización", max_length=100)
    quote_description = models.TextField("Descripción de cotización")

    edit_handler = TabbedInterface([
        ObjectList(Page.content_panels + [
            FieldPanel("brand_name"), FieldPanel("logo"), FieldPanel("nav_quote"),
            MultiFieldPanel([
                FieldPanel("announcement_enabled"), FieldPanel("announcement_text"),
                FieldPanel("announcement_label"), FieldPanel("announcement_url"),
            ], heading="Franja superior"),
            MultiFieldPanel([
                FieldPanel("invitations_label"), FieldPanel("invitations_url"),
            ], heading="Pie de página"),
        ], heading="Cabecera y marca"),
        ObjectList([
            FieldPanel("hero_label"), FieldPanel("hero_heading"), FieldPanel("hero_emphasis"),
            FieldPanel("hero_description"), FieldPanel("hero_image"), FieldPanel("hero_alt"),
            FieldPanel("hero_primary_label"), FieldPanel("hero_primary_url"),
            FieldPanel("hero_secondary_label"), FieldPanel("hero_secondary_url"),
        ], heading="Portada"),
        ObjectList([
            FieldPanel("snacks_label"), FieldPanel("snacks_heading"), FieldPanel("snacks_description"),
        ], heading="Refrigerios"),
        ObjectList([
            MultiFieldPanel([
                FieldPanel("coffee_label"), FieldPanel("coffee_heading"), FieldPanel("coffee_description"),
                FieldPanel("coffee_image"), FieldPanel("coffee_alt"), FieldPanel("coffee_button"),
                FieldPanel("coffee_service"),
            ], heading="Estaciones de café"),
            FieldPanel("extras_heading"), FieldPanel("extras"),
        ], heading="Café y complementos"),
        ObjectList([
            FieldPanel("care_label"), FieldPanel("care_heading"), FieldPanel("care_description"),
            FieldPanel("care_image"), FieldPanel("care_alt"),
            FieldPanel("quote_label"), FieldPanel("quote_heading"), FieldPanel("quote_description"),
        ], heading="Compromiso y cotización"),
        ObjectList(Page.promote_panels, heading="SEO"),
        ObjectList(Page.settings_panels, heading="Configuración"),
    ])

    class Meta:
        verbose_name = "Página de eventos"

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        extras = [card for card in self.extras if card.value["visible"]]
        services = [(f"servicio-{service.pk}", service.name) for service in QuoteService.objects.filter(active=True)]
        context["snack_cards"] = list(SnackProduct.objects.filter(active=True, featured=True).select_related("image"))
        context["extra_cards"] = extras
        context["quote_services"] = dict(services)
        coffee_option = f"servicio-{self.coffee_service_id}"
        context["coffee_option"] = coffee_option if coffee_option in context["quote_services"] else ""
        context["quote_form"] = QuoteForm(services=services)
        return context

    def serve(self, request, *args, **kwargs):
        response = super().serve(request, *args, **kwargs)
        context = response.context_data
        confirmation_key = f"eventos_quote_received_{self.pk}"

        if request.method == "GET":
            context["quote_received"] = request.session.pop(confirmation_key, False)
            if context["quote_received"]:
                patch_cache_control(response, private=True, no_store=True)
        elif request.method == "POST":
            services = context["quote_services"]
            form = QuoteForm(request.POST, services=services.items())
            if form.is_valid():
                data = form.cleaned_data
                QuoteRequest.objects.create(
                    name=data["nombre"], email=data["correo"], city=data["ciudad"],
                    guests=data["personas"], event_date=data["fecha"],
                    service=services[data["servicio"]], comment=data["comentario"],
                )
                request.session[confirmation_key] = True
                return HttpResponseRedirect(f"{request.path}#cotizar")
            context["quote_form"] = form
            response.status_code = 422
            patch_cache_control(response, private=True, no_store=True)

        return response
