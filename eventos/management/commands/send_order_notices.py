from django.core.management.base import BaseCommand

from eventos.order_notices import deliver_notice, pending_notices
from eventos.orders import OrderNotice


class Command(BaseCommand):
    help = "Envía los avisos pendientes de pedidos pagados por los canales configurados."

    def handle(self, *args, **options):
        for notice in pending_notices()[:50]:
            state = deliver_notice(notice)
            if state == OrderNotice.Status.FAILED:
                self.stderr.write(f"Aviso {notice.pk} ({notice.channel}) necesita revisión.")
            elif state == OrderNotice.Status.SENT:
                self.stdout.write(f"Aviso {notice.pk} ({notice.channel}) aceptado por el proveedor.")
