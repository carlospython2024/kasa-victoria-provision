from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from django.views.generic import RedirectView
from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtail_admin_urls

from eventos.birthday_views import birthday_signup


urlpatterns = [
    path("", RedirectView.as_view(url="/eventos/")),
    path("admin/", include(wagtail_admin_urls)),
    path("cumpleanos/", birthday_signup, name="birthday_signup"),
    path("eventos/", include("eventos.shop_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += [path("", include(wagtail_urls))]
