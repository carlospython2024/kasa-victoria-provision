from django.template.defaultfilters import linebreaksbr
from django.utils.html import format_html
from wagtail.admin.panels import FieldPanel, Panel
from wagtail.permission_policies import ModelPermissionPolicy
from wagtail.permissions import register_permission_policy
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from .models import BirthdaySignup, QuoteRequest, QuoteService, SnackProduct
from .orders import Order


class SnackProductViewSet(SnippetViewSet):
    model = SnackProduct
    icon = "image"
    menu_label = "Refrigerios"
    add_to_admin_menu = True
    list_display = ["name", "price", "active", "featured", "position"]
    list_filter = ["active", "featured"]
    search_fields = ["name"]


class QuoteServiceViewSet(SnippetViewSet):
    model = QuoteService
    icon = "list-ul"
    menu_label = "Servicios cotizables"
    add_to_admin_menu = True
    list_display = ["name", "active", "position"]
    list_filter = ["active"]
    search_fields = ["name"]


class ReceivedItemPermissionPolicy(ModelPermissionPolicy):
    def user_has_permission(self, user, action):
        return action != "add" and super().user_has_permission(user, action)


class OrderSummaryPanel(Panel):
    class BoundPanel(Panel.BoundPanel):
        def render_html(self, parent_context=None):
            return format_html(
                "<h3>Productos del pedido</h3><p>{}</p><h3>Intentos de Bold en pruebas</h3><p>{}</p><h3>Avisos al equipo</h3><p>{}</p>",
                linebreaksbr(self.instance.items_summary),
                linebreaksbr(self.instance.bold_attempts_summary),
                linebreaksbr(self.instance.notices_summary),
            )


class QuoteRequestViewSet(SnippetViewSet):
    model = QuoteRequest
    icon = "mail"
    menu_label = "Cotizaciones"
    add_to_admin_menu = True
    list_display = ["name", "service", "city", "guests", "created_at", "status"]
    list_filter = ["status"]
    search_fields = ["name", "email", "city", "service"]
    panels = [
        FieldPanel("status"),
        FieldPanel("name", read_only=True),
        FieldPanel("email", read_only=True),
        FieldPanel("city", read_only=True),
        FieldPanel("guests", read_only=True),
        FieldPanel("event_date", read_only=True),
        FieldPanel("service", read_only=True),
        FieldPanel("comment", read_only=True),
        FieldPanel("created_at", read_only=True),
    ]


class OrderViewSet(SnippetViewSet):
    model = Order
    icon = "list-ul"
    menu_label = "Pedidos"
    add_to_admin_menu = True
    list_display = ["reference", "created_at", "total", "payment_status", "delivery_coordinated"]
    list_filter = ["payment_status", "delivery_coordinated", "delivery"]
    search_fields = ["name", "email", "phone"]
    panels = [
        FieldPanel("delivery"),
        FieldPanel("delivery_coordinated"),
        *(FieldPanel(field, read_only=True) for field in [
            "reference", "name", "email", "phone", "requested_date", "total",
            "payment_status", "payment_reference", "paid_at",
        ]),
        OrderSummaryPanel(),
    ]


class BirthdaySignupViewSet(SnippetViewSet):
    model = BirthdaySignup
    icon = "date"
    menu_label = "Cumpleaños"
    add_to_admin_menu = True
    list_display = ["name", "phone", "day", "month", "created_at"]
    list_filter = ["month"]
    search_fields = ["name", "phone"]
    panels = [
        FieldPanel("name"),
        FieldPanel("phone", read_only=True),
        FieldPanel("day"),
        FieldPanel("month"),
        FieldPanel("created_at", read_only=True),
    ]


register_permission_policy(BirthdaySignup, ReceivedItemPermissionPolicy(BirthdaySignup))
register_permission_policy(QuoteRequest, ReceivedItemPermissionPolicy(QuoteRequest))
register_permission_policy(Order, ReceivedItemPermissionPolicy(Order))
register_snippet(QuoteRequestViewSet)
register_snippet(SnackProductViewSet)
register_snippet(QuoteServiceViewSet)
register_snippet(OrderViewSet)
register_snippet(BirthdaySignupViewSet)
