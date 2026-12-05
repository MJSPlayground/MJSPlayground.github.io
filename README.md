# MJSPlayground

Portal estático de aplicaciones y videojuegos independientes. Idiomas ES/EN, diseño adaptable, modo claro/oscuro y rutas HTML accesibles sin JavaScript. Contacto: mjsplayground90@gmail.com.

## Desarrollo y publicación

```sh
python3 scripts/build.py
python3 scripts/check.py
python3 -m http.server 8000
```

Abrir http://localhost:8000/ para probar. Python 3.10+; sin instalación de paquetes. La raíz del repositorio es el artefacto estático para GitHub Pages; las páginas generadas se versionan. `catalog.json` es la única fuente de metadatos de productos. `scripts/build.py` genera las páginas ES/EN desde dichos metadatos y los documentos en `content/`. `assets/site.css` contiene el sistema visual, `assets/site.js` solo la preferencia de tema. No depende de CDN, analítica ni backend.

No modificar manualmente páginas generadas. Ejecutar el generador y las pruebas al editar contenido. Revisar el diff, comprobar en un navegador (móvil/escritorio, ES/EN, claro/oscuro) y aprobar explícitamente la publicación antes de integrar la rama de trabajo en main. GitHub Pages está configurado desde main/root. No se ha cambiado esa configuración. El Compose/Nginx histórico no es el mecanismo de despliegue de Pages y debe considerarse histórico; las direcciones de compatibilidad antiguas apuntan al portal canónico.

## Incorporar o actualizar un producto

1. Preparar en el proyecto del producto el icono oficial usado por la app y capturas **reales** de su ejecución (con datos ficticios). No se permiten imágenes generadas por IA, mockups ni recreaciones como sustitución de capturas. Revisar permisos de uso, datos visibles, versión, plataforma e idioma; conservar originales y su manifiesto de procedencia. Copiar al portal únicamente recursos explícitamente destinados a difusión, en `assets/products/<slug>/`.
2. Añadir/modificar el objeto en `catalog.json`: id/slug estable, tipo, nombre, descripciones ES/EN, plataformas, estado, icono, rutas canónicas, capturas con idioma y alt ES/EN, funciones, enlaces oficiales de tiendas, soporte y privacidad. No añadir productos privados ni borradores no autorizados. Un producto `published` requiere enlaces reales e imágenes auténticas. No inventar URL de descarga.
3. Añadir política específica aprobada en `content/<slug>/privacy.es.html` y `privacy.en.html`, indicar fecha en `privacyUpdated`. En productos con cuentas, añadir recursos reales y aprobados de solicitud de eliminación en los dos idiomas y `deleteAccountUrl`; validar el proceso integral antes de habilitarlo.
4. Ejecutar build/check. Revisar contenido, accesibilidad, traducciones, capturas, enlaces y rutas antiguas con el propietario antes de publicar.
5. Después de despliegue autorizado, verificar en navegador sin sesión ruta principal, catálogo, fichas, políticas y compatibilidad. Registrar versión/URL en el repositorio del producto.

Los anuncios de desarrollo expresamente autorizados se registran en la colección separada `announcements` del catálogo: solo nombre, descripción breve bilingüe, tipo, plataforma y estado. Se muestran como texto en el portal, sin ficha, galería, icono ficticio, descargas, promoción ni políticas aún no aprobadas. Pasar a `products` únicamente al preparar los recursos auténticos y contenidos exigidos.

Los consumidores del catálogo deben ignorar `announcements` y comprobar `schemaVersion`, estado `published`, `promotionEligible`, compatibilidad de plataforma/audiencia y excluir su propio id; validar destinos HTTPS oficiales, manejar red ausente o datos inválidos sin bloquear la app y no enviar datos de usuarios. Una ficha informativa no equivale a un lanzamiento. Las políticas específicas deben concordar con la implementación real de cada producto.

## Identidad visual

Logo y fotografía originales, conservados en `public/images/`. Lema Crear / Fallar / Aprender / Emprender con cuatro colores, tipografía Kalam local. Verde salvia pastel, fondo claro cálido y grafito verdoso oscuro; evitar titulares con puntos finales, imágenes comerciales inventadas, adornos repetitivos y tarjetas de relleno. Contacto único y directo, sin categorías artificiales.

## FlowCash y migración

- Se conservan las imágenes auténticas preparadas originalmente para la tienda: icono oficial y cuatro capturas en español. Se mantuvieron sus bytes originales; el titular confirma que FlowCash está pendiente de publicación en Google Play. No hay enlace de descarga confirmado, por lo que la ficha es informativa y se excluye de autopromoción.
- Las URLs `/public/`, `/public/index.html`, `/public/html/flowcash.html` conservan redirección funcional. La política antigua `/public/html/flowcash-privacy.html` permanece directamente legible, con el mismo cuerpo ES y fecha de 8 abril 2026 y canonical a `/apps/flowcash/privacy/`. La versión EN es traducción de revisión de ese texto, no una nueva política aprobada.
- Antes de integrar en main: confirmar estado de tienda, revisar que las capturas actuales y los datos de demo siguen siendo apropiados, la identificación del responsable, copias de seguridad Android, texto legal ES/EN y aviso de privacidad del portal. No declarar verificada una release ni actualizar los textos legales sin aprobación.
- Eliminar exclusivamente el uso del antiguo mockup SVG en las nuevas páginas. Los recursos históricos permanecen versionados para no borrar datos sin necesidad. FamView se anuncia como proyecto en construcción, sin publicar una ficha, material gráfico ni enlace de descarga.

## Referencia visual y pruebas

La rama de rediseño es la implementación propuesta. Las pruebas automatizadas comprueban rutas internas, archivos generados, metadatos de catálogo, imágenes, ausencia de destinos inventados y contenido legado. La revisión visual real y la compatibilidad con lectores de pantalla deben completarse antes de publicar.
