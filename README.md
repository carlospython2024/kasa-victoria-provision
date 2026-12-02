# Kasa Victoria · Eventos

La página pública vive en `/eventos/`. Se edita desde `/admin/` con Wagtail. El prototipo que se puede abrir sin servidor sigue en `eventos/index.html` y comparte los estilos y JavaScript con la página de Django.

## Ejecutar en Windows

Desde PowerShell, en la raíz del repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_eventos
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

El proyecto se verificó con Python 3.15, Django 6.1 y Wagtail 8.1. El comando de importación crea y publica la página con los textos e imágenes iniciales. Se puede volver a ejecutar sin sobrescribir las ediciones.

- Vista pública en <http://127.0.0.1:8000/eventos/>.
- Administración en <http://127.0.0.1:8000/admin/>. Abre **Páginas → Home → Refrigerios y eventos** para editar. Usa **Vista previa** para revisar y **Publicar** para actualizar la página pública.

En Wagtail, **Refrigerios** controla el catálogo de productos. Activa **Mostrar en el carrusel** para destacar un producto que ya esté visible en el catálogo. **Servicios cotizables** controla la lista del formulario de cotización. Puedes sustituir la imagen provisional de café desde la edición de la página.

El catálogo está en <http://127.0.0.1:8000/eventos/refrigerios/> y el carrito en <http://127.0.0.1:8000/eventos/carrito/>. El carrito guarda las cantidades en la sesión y calcula el subtotal en COP cuando todos sus productos tienen precio. **Finalizar pedido** guarda los datos de contacto, fecha y modalidad preferida. En Wagtail, **Pedidos** muestra los productos, el estado del pago y si la entrega ya se coordinó.

Las solicitudes enviadas desde Django se guardan en la base de datos. Abre **Cotizaciones** en el menú de Wagtail para buscarlas, filtrar por estado y marcar cada una como **Nueva**, **En atención** o **Cerrada**. La bandeja no envía avisos automáticos.

Este entorno local utiliza SQLite y guarda imágenes en `media/`. La configuración de PostgreSQL, el almacenamiento de producción y el despliegue corresponden a la etapa de publicación.

## Avisos de pedidos pagados

La integración de prueba de Bold llama a `record_verified_payment` cuando su API confirma la aprobación del comprobante. Este paso valida la referencia, importe y moneda, registra el pago y deja un aviso por canal. Guardar un pedido desde la tienda no activa avisos. Las filas de prueba se pueden ver en Wagtail y el comando de envío las excluye.

Al confirmar un pago real, Django intenta enviar el WhatsApp al terminar de guardar el pedido. El comando `python manage.py send_order_notices` también puede procesar avisos pendientes y evita duplicar los que ya se enviaron. En el alojamiento, prográmalo para procesar el correo y los avisos que hayan quedado pendientes.

- Correo: configura `ORDER_NOTICE_EMAIL`, `DEFAULT_FROM_EMAIL` y los datos SMTP en `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` y `EMAIL_USE_TLS`. Usa `WAGTAILADMIN_BASE_URL` para el enlace del pedido en el mensaje.
- WhatsApp: configura `ORDER_WHATSAPP_RECIPIENT` con el número del administrador en formato internacional, `ORDER_WHATSAPP_PHONE_ID`, `ORDER_WHATSAPP_TOKEN`, `ORDER_WHATSAPP_API_VERSION`, `ORDER_WHATSAPP_TEMPLATE` y, si corresponde, `ORDER_WHATSAPP_LANGUAGE`. Usa una plantilla de utilidad aprobada por Meta con cuatro variables de texto en el cuerpo, en este orden: referencia, nombre del cliente, teléfono y fecha.

Texto sugerido para el cuerpo de la plantilla, con valores ficticios en el ejemplo de Meta:

> Pago confirmado para el pedido {{1}}. Coordina el envío o la recogida con {{2}} en el teléfono {{3}}. Fecha solicitada: {{4}}. Registra el acuerdo en el panel de pedidos.

El aviso de WhatsApp incluye el nombre y el teléfono del comprador. El aviso por correo remite al pedido en Wagtail. Revisa por separado los avisos con error o que queden en estado **Enviando** tras una interrupción. Comprueba si el proveedor los aceptó antes de volver a ponerlos en cola para evitar duplicados.

Con el número de prueba de Meta, añade y verifica el WhatsApp del administrador como destinatario en la configuración de la API. Crea y aprueba la plantilla en la cuenta de WhatsApp que corresponde al número emisor. Puedes validar el aviso sin un pago ni un pedido real con `python manage.py test_order_whatsapp --send`. Sin `--send`, el comando solo comprueba si las variables están presentes.

Para una prueba puntual puedes ejecutar `python manage.py test_order_whatsapp --interactive --send` y escribir los datos en la terminal. El token se lee de forma oculta. Los datos introducidos solo se usan para esa ejecución. El envío automático usa las variables de entorno del servidor.

## Vista previa en Render y Neon

1. Crea un proyecto Free en Neon en **AWS US East (Ohio)**. En **Connect**, copia la cadena directa de PostgreSQL con TLS. La base puede llamarse `kasavictoria` o usar la base predeterminada del proyecto.
2. En la misma rama de Neon, crea el bucket privado `kasa-victoria-media` en **Object Storage → Buckets**. Crea una credencial S3 para esa rama con permisos `storage:read` y `storage:write`. Guarda el endpoint S3, la región, el identificador y el secreto de la credencial para el siguiente paso. Django genera URL firmadas para leer los archivos.
3. Sube los archivos de configuración a GitHub. En Render, crea un **Blueprint** desde el repositorio. Selecciona el servicio Free que define `render.yaml` e introduce las variables que te pida Render.

| Variable | Valor |
| --- | --- |
| `DATABASE_URL` | Cadena directa de PostgreSQL de Neon. |
| `AWS_ENDPOINT_URL_S3` | Endpoint S3 de la rama de Neon. |
| `AWS_REGION` | Región S3 de Neon, por ejemplo `us-east-2`. |
| `AWS_ACCESS_KEY_ID` | ID de la credencial S3 de Neon. |
| `AWS_SECRET_ACCESS_KEY` | Secreto de la credencial S3 de Neon. |
| `BOLD_TEST_API_KEY` | Llave de identidad de **pruebas** del Botón de pagos de Bold. |

En la primera puesta en marcha, Render aplica las migraciones e importa el contenido base del repositorio. La base de Neon empieza aparte de tu base local. Para entrar al administrador, agrega temporalmente `DJANGO_SUPERUSER_USERNAME` y `DJANGO_SUPERUSER_PASSWORD` en **Environment** del servicio. Guarda y despliega, verifica el acceso en `/admin/` y elimina ambas variables del servicio. La cuenta queda en Neon.

Para verificar Bold, agrega en Wagtail un refrigerio activo con precio de al menos 1.000 COP, crea un pedido ficticio y abre su enlace. Comprueba la etiqueta **Modo de pruebas** en Bold. Completa el pago con los datos de prueba, vuelve a la tienda y pulsa **Verificar estado en Bold**. La vista previa toma su URL HTTPS de Render como URL de retorno.

## Registro de cumpleaños

Comparte `/cumpleanos/` directamente por WhatsApp. En local está en <http://127.0.0.1:8000/cumpleanos/>. La página está fuera de la navegación y solicita a los buscadores que no la indexen. Cualquier persona que reciba el enlace puede abrirla. Los registros se gestionan desde **Cumpleaños** en Wagtail. El formulario guarda día y mes. El 29 de febrero genera avisos en años bisiestos.

Para activar los recordatorios, configura estas variables en el entorno del servidor:

- `BIRTHDAY_WHATSAPP_RECIPIENT` con el número de WhatsApp de la dueña en formato internacional.
- `BIRTHDAY_WHATSAPP_TEMPLATE` con el nombre de la plantilla aprobada de Meta (por defecto `recordatorio_cumpleanos`) y `BIRTHDAY_WHATSAPP_LANGUAGE` con su idioma exacto (por defecto `es`).
- `ORDER_WHATSAPP_PHONE_ID`, `ORDER_WHATSAPP_TOKEN` y `ORDER_WHATSAPP_API_VERSION` con los datos del emisor de Meta.

Texto sugerido para la plantilla, con tres variables de cuerpo en este orden: nombre, teléfono y fecha.

> Recordatorio de Kasa Victoria. Mañana cumple años {{1}}. Su WhatsApp es {{2}}. Fecha: {{3}}.

Programa `python manage.py send_birthday_reminders` una vez al día en el alojamiento, por ejemplo a las 9:00 a. m. de Bogotá. El comando solo envía al número configurado para cumpleaños y toma el día siguiente según la zona horaria del proyecto. Con `--dry-run` puedes comprobar cuántos avisos están pendientes sin enviar mensajes. Si un envío queda en revisión, comprueba si Meta lo aceptó antes de volver a ponerlo en cola para evitar duplicados.

## Bold en modo de pruebas

En el panel de comercios, ve a **Integraciones → Llaves de integración → Botón de pagos**. Si aún no hay llaves, actívalas y toma las dos del ambiente **Pruebas**. Evita regenerar llaves de una integración existente.
En desarrollo local, abre la terminal de WebStorm y ejecuta estos comandos:

```powershell
.\.venv\Scripts\python.exe manage.py configure_bold_test
.\.venv\Scripts\python.exe manage.py configure_bold_test --check
```

El primero pide las dos llaves sin mostrarlas y guarda la configuración en `.bold-test.local.json`, excluido de Git. El segundo confirma si Django detecta los tres valores. Reinicia el servidor completo después de guardarlas. El archivo se lee en desarrollo local independientemente de qué terminal o puerto se usen. No pegues las llaves en el código ni las compartas por chat.

También puedes usar variables de entorno del proceso de Django. Si están definidas, tienen prioridad sobre el archivo local:

- `BOLD_TEST_ENABLED=1`
- `BOLD_TEST_API_KEY` con la llave de identidad de pruebas.
- `BOLD_TEST_SECRET_KEY` con la llave secreta de pruebas.
- `BOLD_TEST_RETURN_ORIGIN`, opcional, con el origen HTTPS de la tienda, sin ruta. En local puedes volver al pedido en el mismo navegador después de usar Bold.

El flujo local predeterminado usa la [API Link de pagos](https://developers.bold.co/pagos-en-linea/api-link-de-pagos). Tras reiniciar Django, crea un pedido nuevo de al menos 1.000 COP en pesos enteros. Pulsa **Generar enlace de pago de prueba** y después **Abrir enlace de pago de prueba**. Usa los datos ficticios de la [guía de sandbox](https://developers.bold.co/pagos-en-linea/boton-de-pagos/ambiente-pruebas) cuando el checkout muestre **Modo de pruebas**. Al regresar a la pestaña del pedido, pulsa **Verificar estado en Bold**.

La tienda muestra el enlace después de que Bold confirme que está activo y en modo de pruebas. Antes de marcar el pedido como pagado, Django consulta el enlace por su identificador y valida el entorno, la referencia, el monto y el estado. Los parámetros de retorno de la pasarela no modifican el estado. Los intentos del botón anterior conservan su consulta de comprobantes. Esta etapa no recibe webhooks ni activa cobros de producción.

Si el botón muestra [`BTN-000`](https://developers.bold.co/pagos-en-linea/boton-de-pagos/dudas-integracion/problemas-de-integracion#btn-000), revisa **Integraciones → Botón de pagos → Pruebas** en el panel de Bold. Vuelve a guardar la llave de identidad y la llave secreta de ese mismo apartado y reinicia Django. `--check` solo comprueba que la configuración esté presente y avisa si alguna variable de entorno tiene prioridad sobre el archivo local.
