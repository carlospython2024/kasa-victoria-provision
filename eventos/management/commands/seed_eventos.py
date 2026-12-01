from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from wagtail.images import get_image_model
from wagtail.models import Site

from eventos.models import EventsPage, QuoteService, SnackProduct


def import_image(title, path):
    image = get_image_model()(title=title)
    with (settings.BASE_DIR / path).open("rb") as source:
        image.file.save(path.rsplit("/", 1)[-1], File(source), save=False)
        image.save()
    return image


def offer(name, description, button_label, **fields):
    return "ficha", {
        "name": name, "description": description, "button_label": button_label,
        "visible": True, **fields,
    }


class Command(BaseCommand):
    help = "Importa el contenido del prototipo a la página de eventos de Wagtail."

    @transaction.atomic
    def handle(self, *args, **options):
        if EventsPage.objects.exists():
            self.stdout.write("Ya existe una página de eventos. Se conserva su contenido editorial.")
            return

        site = Site.objects.filter(is_default_site=True).first()
        if not site:
            raise CommandError("Crea un sitio predeterminado en Wagtail antes de importar.")
        if site.root_page.get_children().filter(slug="eventos").exists():
            raise CommandError("La ruta /eventos/ ya está ocupada.")

        coffee_service = QuoteService.objects.create(name="Estaciones de café", position=1)
        page = EventsPage(
            title="Refrigerios y eventos",
            slug="eventos",
            search_description="Refrigerios, estaciones de café y servicios para eventos de Kasa Victoria.",
            logo=import_image("Logo Kasa Victoria", "logo.png"),
            announcement_text="Refrigerios y café para tus eventos.",
            announcement_label="Solicita una cotización",
            invitations_url="https://kasa-victoria-eventos.invitaciones-kv.workers.dev/",
            hero_label="Refrigerios y eventos",
            hero_heading="Pensados y empacados",
            hero_emphasis="con amor.",
            hero_description="Refrigerios, estaciones de café y detalles para tus eventos.",
            hero_image=import_image("Caja de refrigerio de portada", "08d89b6b-57e4-4aab-b690-e2baa97e10cc.png"),
            hero_alt="Caja de refrigerio abierta con pan, vegetales y repostería",
            hero_primary_label="Cotizar mi evento",
            hero_secondary_label="Ver refrigerios",
            snacks_label="Refrigerios",
            snacks_heading="Algo rico para\ncada encuentro.",
            snacks_description="Explora las opciones y consulta qué podemos preparar para tu evento.",
            snacks=[
                offer(
                    "Refrigerios variados",
                    "Opciones para compartir en reuniones, celebraciones y pausas de trabajo.",
                    "Consultar refrigerios variados",
                    image=import_image("Refrigerios variados", "images/ref_variados.png"),
                    image_alt="Croissant y tartaleta de frutas en una caja de papel",
                ),
                offer(
                    "Cajas saludables",
                    "Una alternativa fresca en presentación individual para tus invitados.",
                    "Consultar cajas saludables",
                    image=import_image("Cajas saludables", "images/ref_saludable.png"),
                    image_alt="Ensalada en un empaque individual con cubiertos de madera",
                ),
            ],
            coffee_label="Estaciones de café",
            coffee_heading="Una pausa que reúne.",
            coffee_description="Una estación de café para acompañar las pausas de tu evento corporativo o encuentro.",
            coffee_button="Cotizar estación de café",
            coffee_service=coffee_service,
            coffee_alt="Taza de café sobre una mesa de madera",
            extras_heading="Detalles para tu evento.",
            extras=[
                offer(
                    "Chocolate personalizado",
                    "Un detalle para acompañar la celebración. Consulta las opciones de personalización.",
                    "Consultar chocolate personalizado",
                ),
                offer(
                    "Servicios de aliados",
                    "Con nuestros aliados, podemos ofrecerte apoyo de protocolo, personal, merchandising y fotografía.",
                    "Consultar servicios de aliados",
                ),
            ],
            care_label="Nuestro compromiso",
            care_heading="Cuidamos lo que compartimos.",
            care_description=(
                "Apoyamos al agro colombiano y a pequeños empresarios. Elegimos empaques sostenibles "
                "para presentar los alimentos con el mismo cuidado con que los preparamos."
            ),
            care_image=import_image("Alimentos y empaques", "images/hero.png"),
            care_alt="Ensalada y sándwich en empaques de papel",
            quote_label="Cotización",
            quote_heading="Cuéntanos qué estás preparando.",
            quote_description="Indica el servicio que te interesa y los datos básicos de tu encuentro.",
            live=False,
        )
        site.root_page.add_child(instance=page)
        page.save_revision().publish()
        for position, block in enumerate(page.snacks, start=1):
            value = block.value
            SnackProduct.objects.create(
                name=value["name"], description=value["description"],
                image=value["image"], image_alt=value["image_alt"],
                active=value["visible"], featured=value["visible"], position=position,
            )
        QuoteService.objects.create(name="Catering", active=False, position=2)
        self.stdout.write(self.style.SUCCESS("Contenido importado y publicado en /eventos/."))
