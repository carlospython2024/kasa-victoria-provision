from django.urls import path

from . import shop_views


app_name = "eventos"
urlpatterns = [
    path("refrigerios/", shop_views.catalog, name="catalog"),
    path("carrito/", shop_views.cart, name="cart"),
    path("finalizar/", shop_views.checkout, name="checkout"),
    path("pedido/<uuid:reference>/", shop_views.order_detail, name="order"),
    path("pedido/<uuid:reference>/pago/", shop_views.prepare_order_payment, name="prepare_payment"),
    path("pedido/<uuid:reference>/verificar-pago/<uuid:attempt_id>/", shop_views.verify_order_payment, name="verify_payment"),
]
