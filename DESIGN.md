# Kasa Victoria · Dirección de diseño para /eventos/

## Tienda de refrigerios

La [captura de escritorio del menú de DIG](design/referencias/dig-menu.png), solicitada a 1440 × 1000, muestra una cabecera negra, un buscador, una navegación por categorías, una franja de comida a todo lo ancho y fichas con fotografías grandes. La [referencia](https://www.diginn.com/menu/) usa blanco y verde oscuro (la extracción indica `#005740`), separaciones visibles entre fichas y títulos de sección de alto contraste. La captura solo documenta el primer pantallazo de escritorio.

La tienda de Kasa Victoria reutiliza esa jerarquía con su paleta morada y crema y sus propias imágenes de Wagtail. Las vistas Todos y Destacados reflejan el catálogo actual. Cada ficha presenta nombre, precio unitario si está definido, cantidad y una acción para agregar. El carrito permanece accesible desde la cabecera y muestra el número de unidades de la sesión.

Estado: análisis de referencia y propuesta inicial; todavía no es una página implementada.
Fecha de revisión: 23 de noviembre de 2026.

## Objetivo

Presentar refrigerios, estaciones de café y servicios para eventos con una experiencia visual atractiva, fácil de explorar y orientada a solicitar una cotización. La arquitectura posterior es Django + Wagtail, con publicación del contenido público en Cloudflare y pagos Bold en una etapa posterior.

## Fuentes y alcance

- Referencia principal: [DIG](https://www.diginn.com/), portada consultada en vivo el 23/11/2026 mediante Firecrawl, con markdown, branding y capturas.
- [Captura de escritorio](design/referencias/dig-desktop.png): viewport solicitado de 1440 × 1000, captura completa.
- [Captura móvil](design/referencias/dig-mobile.png): viewport solicitado de 390 × 844, captura completa.
- El contenido de campaña actual dice “Fall In Season”; es diferente al del video compartido anteriormente. La composición general sigue siendo una referencia útil.
- Contenido local revisado: `index.html`, `style.css`, `images/hero.png`, `logo.png` y la demo de carga aprobada.
- Las observaciones visuales se basan en las capturas inspeccionadas. La interacción del indicador de carga se observó previamente en el video del usuario.
- No se ha realizado una auditoría de accesibilidad, medición de rendimiento ni prueba funcional de compra, teclado, menú móvil o carruseles de DIG. Una captura permite ver controles y distribución, no demostrar su funcionamiento.
- El PDF local y el resto de imágenes de la raíz requieren una revisión editorial posterior antes de cerrar textos e inventario de fotografías.

## Qué hace agradable a DIG

### 1. Fotografía protagonista

La portada usa una fotografía de comida que ocupa todo el ancho, con un primer plano de textura y preparación. El texto blanco se concentra sobre una región oscura. El atractivo se apoya en el alimento, su iluminación y su escala; la interfaz mantiene pocos elementos sobre la imagen.

Aplicación propuesta: fotografía amplia de refrigerios preparados o de una mesa de servicio. La imagen debe explicar la oferta y reservar un área legible para el título. `images/hero.png` tiene un formato cuadrado y objetos distribuidos por toda la composición: es útil en un bloque de sostenibilidad o en una composición dividida, pero necesita probarse antes de usarla como fondo horizontal a pantalla completa.

### 2. Jerarquía tipográfica fuerte

Los títulos son grandes, gruesos, sin serifas y mayoritariamente en mayúsculas. Los párrafos son mucho menores y breves. Cada sección se reconoce leyendo solo su título y viendo su fotografía. La marca conserva una voz tipográfica consistente.

Aplicación propuesta: una sans serif con peso alto para títulos y una sans serif legible para texto. Probar primero Montserrat, ya usada por el sitio, sin convertir toda la interfaz en mayúsculas. No es necesario adquirir ni copiar la fuente comercial de DIG.

### 3. Ritmo de secciones

Secuencia observada: campaña y acciones → productos → catering → producto estacional → franja de marca → propósito → testimonios → suscripción → aplicación → pie de página.

Alterna una portada fotográfica, una zona blanca con productos, bloques mitad imagen/mitad color y otra fotografía grande. Los fondos verde, crema, blanco y negro distinguen capítulos. Los espacios amplios permiten descansar entre ellos.

Aplicación propuesta: alternar fondos crema y blanco con un bloque morado. Mantener una idea principal por sección; evitar una página compuesta únicamente por tarjetas iguales.

### 4. Productos fáciles de reconocer

Las fichas presentan imagen, nombre, información breve y descripción. En escritorio se ve parcialmente el siguiente producto y aparecen flechas; en móvil también se ve una ficha parcial y un indicador horizontal. Esto comunica que hay más contenido lateral, aunque su comportamiento no se probó.

Aplicación propuesta: para las pocas categorías actuales, usar una cuadrícula visible en escritorio y tarjetas apiladas en móvil. Un carrusel solo tendría sentido cuando exista un catálogo mayor; no debe ocultar servicios esenciales.

### 5. Acciones concretas

La navegación incluye “Menu”, “Locations”, “Catering”, “Rewards”, “Merch” y una acción destacada “Order Now”. Los bloques repiten acciones específicas, como pedir catering o explorar la misión. Hay diferenciación visual entre botones por su relleno y contraste.

Aplicación propuesta: “Cotizar mi evento” como acción principal constante y “Ver refrigerios” como secundaria. Los botones de cada servicio pueden abrir una solicitud con ese interés seleccionado. No usar “Comprar” mientras no existan precios, pedidos y pagos operativos.

### 6. Adaptación móvil visible

La portada recorta la fotografía a una composición vertical; los botones se apilan. Los bloques divididos pasan a imagen y texto en una columna. Los textos siguen teniendo tamaños jerárquicos y hay productos parcialmente visibles a un lado.

La captura móvil no muestra con claridad toda la cabecera. No tomar ese recorte como prueba de un defecto ni como patrón a copiar. El menú móvil de Kasa Victoria debe probarse de forma independiente.

## Tokens extraídos de DIG

Valores reportados por la extracción de branding; describen la captura y no constituyen un inventario completo del CSS. Los tamaños no son reglas universales para todos los componentes o pantallas.

| Rol | Valor extraído | Evidencia y uso |
| --- | --- | --- |
| Color principal | `#005740` | Branding; coincide visualmente con bloques verdes y botones. |
| Fondo base | `#FFFFFF` | Branding y zona de productos. |
| Texto base | `#000000` | Branding y títulos sobre fondos claros. |
| Secundario reportado | `#F63737` | Branding; no es dominante en las capturas. No trasladarlo por defecto. |
| Acento reportado | `#169D00` | Branding; no asumir que todos los enlaces lo usan. |
| Fuente | Flama, sans-serif | Branding, títulos y texto. |
| Título h1 muestreado | 90 px | Branding de escritorio; no aplicar a móvil. |
| Título h2 muestreado | 120 px | Branding de escritorio; corresponde a un título destacado. |
| Texto muestreado | 16 px | Branding. |
| Botón principal | Fondo verde, texto blanco, radio 60 px, sin sombra | Branding; aspecto de píldora visible. |
| Botón secundario | Blanco, texto `#161616`, radio 32 px, sin sombra | Branding. |

Los márgenes amplios, las divisiones aproximadamente 50/50 y la escala de las fotos son observaciones visuales. No se ha extraído una escala exacta de espaciado del CSS.

## Dirección visual propuesta para Kasa Victoria

Estas son decisiones de diseño propuestas, no valores extraídos de DIG ni de un manual de marca aprobado.

| Token | Propuesta | Uso |
| --- | --- | --- |
| `--color-brand` | `#48283D` | Morado de la demo aprobada: acciones, bloque de café y acentos. |
| `--color-brand-hover` | `#351B2D` | Estados de interacción. |
| `--color-cream` | `#F5F0E8` | Fondo cálido principal. |
| `--color-paper` | `#FFFFFF` | Catálogo y superficies de formulario. |
| `--color-ink` | `#2C1E2C` | Texto sobre fondos claros. |
| `--color-muted` | `#65565E` | Descripciones; validar contraste en cada fondo. |
| `--font-heading` | Montserrat, sans-serif | Peso 700–800; títulos breves. |
| `--font-body` | Montserrat, sans-serif | Peso 400–500; tamaño base de 16–18 px. |
| Tamaño de portada | `clamp(2.5rem, 5.6vw, 5.5rem)` | Propuesta a verificar con el titular final. |
| Ancho de texto | 45–60 caracteres por línea | Párrafos cortos y legibles. |
| Contenedor | Máximo 1280 px | Interior de secciones; fotos y fondos pueden ir a todo el ancho. |
| Separación vertical | 80–112 px escritorio; 48–64 px móvil | Ritmo inicial a ajustar visualmente. |
| Controles | Altura mínima propuesta de 44 px | Botones y campos fáciles de usar en móvil. |
| Bordes | Imágenes rectangulares; botones redondeados | Evitar sombras fuertes y adornos innecesarios. |

Revisar el logo blanco existente sobre morado. Sus detalles finos pueden perder legibilidad a tamaños pequeños; prever una variante simplificada autorizada o un tratamiento tipográfico adecuado.

## Arquitectura inicial de /eventos/

### Navegación

Marca → Refrigerios → Estaciones de café → Nuestro compromiso → Cotizar mi evento.

El acceso a Invitaciones debe existir como enlace de otra línea de negocio, sin confundirlo con los servicios de alimentación. No crear una ruta vacía en esta etapa. Al integrar ambos proyectos, los enlaces apuntarán a `/invitaciones/` y `/eventos/`.

### 0. Carga inicial

Usar la animación compacta aprobada: primero el indicador, luego revelar la portada con los recursos críticos listos. El mínimo de cuatro segundos actual sirve para revisar la demo; en producción ajustar la duración para no añadir una espera innecesaria. Mantener límite máximo, salida ante error, acceso sin JavaScript y respeto por movimiento reducido. No mostrar los controles de comparación de la demo en la página final.

### 1. Portada: una promesa y dos caminos

- Título existente, editado solo en sus saltos de línea: **Pensados y empacados con amor.**
- Aclaración inmediata: **Refrigerios, estaciones de café y detalles para tus eventos.**
- Acción principal: **Cotizar mi evento**.
- Acción secundaria: **Ver refrigerios**.
- Imagen: comida y empaque, con encuadre que funcione en escritorio y móvil.

La frase emocional necesita la aclaración del servicio: por sí sola no explica qué vende Kasa Victoria.

### 2. Refrigerios

- Encabezado propuesto: **Algo rico para cada encuentro.**
- Tarjeta “Refrigerios variados”, usando `images/ref_variados.png`.
- Tarjeta “Refrigerios saludables”, usando `images/ref_saludable.png`.
- Cada ficha necesita una descripción real y su contenido confirmado, además de la foto y el nombre.
- Acción propuesta: **Consultar esta opción**, con el servicio seleccionado en la cotización.
- No añadir una tercera categoría solo para completar una cuadrícula.

### 3. Estaciones de café

Bloque grande de texto sobre morado y fotografía al lado. En móvil, una sola columna con orden de lectura coherente.

- Título propuesto: **Una pausa que reúne.**
- Descripción: estaciones de café para acompañar los encuentros; confirmar bebidas, personal, montaje y alcance antes de concretar promesas.
- Acción: **Cotizar estación de café**.
- Falta seleccionar una imagen de café o montaje representativa del servicio.

### 4. Detalles y servicios complementarios

Mostrar “Chocolate personalizado” como complemento, no como sinónimo de estación de café. Mostrar servicios de aliados —protocolo, personal, merchandising y fotografía— en un bloque secundario con su alcance claramente explicado. No presentarlos como servicios propios si dependen de aliados.

No mezclar aquí “empaques ecológicos”: el empaque es un atributo que merece su propia explicación.

### 5. Nuestro compromiso

- Título propuesto: **Cuidamos lo que compartimos.**
- Contenido existente: apoyo al agro colombiano, pequeños empresarios y uso de empaques sostenibles.
- Imagen sugerida: `images/hero.png`, cuya composición permite ver alimento y empaque.
- Usar afirmaciones específicas que el negocio pueda respaldar; no añadir certificaciones o porcentajes ambientales.

### 6. Cierre de cotización

- Título propuesto: **Cuéntanos qué estás preparando.**
- Formulario visible o accesible mediante una navegación clara a esta sección.
- Primera propuesta de campos: nombre, medio de contacto, ciudad, fecha aproximada, número estimado de personas, servicio de interés y comentario opcional.
- Explicar qué pasará después del envío sin prometer un plazo todavía no confirmado.
- Mostrar confirmación únicamente después de que el servidor haya registrado la solicitud.

### 7. Pie de página

Marca, contacto confirmado, enlace a Invitaciones cuando esté integrado, navegación de servicios y privacidad. No publicar números, correos, redes o enlaces inventados.

## Reorganización del contenido actual

| Contenido actual | Ubicación propuesta | Acción editorial |
| --- | --- | --- |
| Mensaje de productos empacados con amor | Portada | Añadir qué servicios se ofrecen. |
| Refrigerios variados | Catálogo | Confirmar descripción y composición. |
| Caja con refrigerio saludable | Catálogo | Homogeneizar nombre y confirmar ingredientes. |
| “Estaciones ecológicas ilustrados” | Pendiente | Texto ambiguo; no publicar hasta aclarar el servicio. |
| Chocolate personalizado | Complementos | Confirmar oferta y fotografía. |
| Empaques ecológicos | Nuestro compromiso | Explicar materiales y alcance real. |
| Evento corporativo con estación de café | Estaciones de café | Mostrar una aplicación del servicio. |
| Agro colombiano y pequeños empresarios | Nuestro compromiso | Convertir el párrafo largo en un mensaje breve y específico. |
| Protocolo, personal, merchandising y fotografía | Aliados | Explicar disponibilidad y condiciones. |

## Usabilidad propuesta

- Una acción principal reconocible a lo largo de la página: cotizar.
- Navegación por servicios con etiquetas claras; enlaces reales y foco visible.
- Menú móvil operable con teclado, botón con nombre accesible y estado expandido; probar cierre con Escape y gestión del foco.
- Si hay cabecera fija, compensar los destinos de enlaces internos para no ocultar los títulos.
- No depender de hover para mostrar información o acciones.
- Imágenes con texto alternativo pertinente, dimensiones reservadas y encuadres móviles revisados.
- Texto sobre fotografías con contraste comprobado en la imagen elegida y capa de fondo cuando sea necesaria.
- Evitar carruseles automáticos para contenido esencial y franjas de movimiento continuo sin opción de detenerlas.
- Proporcionar etiquetas, errores junto a cada campo y confirmaciones accesibles en los formularios.
- Optimizar la imagen principal; cargar de forma diferida las secundarias. Evaluar rendimiento real antes de afirmar resultados.

## Modelo editorial posterior en Wagtail

- Configuración general: logo, contacto, enlaces y acción principal.
- Franja superior: visibilidad, mensaje, texto del enlace y destino. Permitir ocultarla cuando no haya un anuncio activo.
- Página de eventos: portada, refrigerios destacados, bloque de café, complementos, compromiso y cierre.
- Servicios: nombre, descripción, imagen, categoría, orden y disponibilidad editorial.
- Medios: imagen, texto alternativo y punto focal para encuadres.
- Solicitudes: datos del formulario y servicio seleccionado, gestionadas mediante Django.
- Los bloques de la portada referencian los servicios; evitar duplicar textos en varios lugares.
- Previsualización y borradores antes de publicar. Mantener diseño predeterminado con contenido editable.
- Pedido y pago pertenecen a modelos comerciales posteriores; no confundir publicar un servicio con habilitar su compra.

## Referencias de imágenes observadas en DIG

Referencias para estudiar composición, no activos autorizados para reutilizar en Kasa Victoria.

| Uso observado | URL |
| --- | --- |
| Portada, primer plano de comida | https://storyblok.pleinaircdn.com/f/274373/3885x4856/a48952b3fc/dig_fall_2026_brussels.jpg/m/1280x0/filters:format(webp):quality(80) |
| Producto aislado, Classic DIG | https://storyblok.pleinaircdn.com/f/274373/1400x1400/81e4fa3dd5/classic-dig-3.png/m/750x0 |
| Catering y servicio | https://storyblok.pleinaircdn.com/f/274373/5334x7997/4c582008e4/copy-of-dig-145.jpg/m/1280x0/filters:format(webp):quality(80) |
| Preparación y propósito | https://storyblok.pleinaircdn.com/f/274373/1553x1110/dd517a7261/copy-of-_dsc0414-1.jpg/m/1280x0/filters:format(webp):quality(80) |

## Decisiones para el primer diseño

1. Mantener la secuencia carga → portada que el usuario ya aprobó.
2. Adoptar fotografía protagonista, títulos fuertes, espacios amplios y bloques de color.
3. Conservar la identidad morado/crema de Kasa Victoria, con una tipografía más contundente que la portada serif de la demo.
4. Organizar servicios y atributos según lo que el visitante necesita elegir.
5. Priorizar la cotización; dejar pagos, cuenta de cliente y carrito para su etapa correspondiente.
6. No replicar secciones de app, recompensas o suscripción sin una necesidad real. Los testimonios requieren material auténtico antes de incorporarse.
7. El siguiente entregable será una propuesta visual responsive de la página de eventos basada en esta estructura.
