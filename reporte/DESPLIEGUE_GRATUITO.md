# Publicación de Sierra Móvil

GitHub Pages sirve el frontend. Render ejecuta Express con PostgreSQL administrado por red privada para las fichas SSR, la sincronización de solicitudes y Web Push. El Blueprint conserva la configuración del despliegue. [GitHub Pages](https://josecruzgg.github.io/SIERRA-MOVIL-PWA/) · [Render](https://sierra-movil-pwa.onrender.com/) · [Blueprint](../render.yaml).

## Verificación registrada

GitHub Pages publicó el commit oficial `c29ca10` con la ejecución 48667138572. Render se aprovisionó desde el fork `Andrey-R-sys/SIERRA-MOVIL-PWA`, rama `codex/pwa-entrega`, commit `81fe86d`. La fusión oficial `c29ca10` incorpora `81fe86d` y conserva el código y la configuración de la aplicación verificada. Esta actualización documenta las pruebas de ese despliegue. [Publicación de Pages](https://github.com/JOSECRUZgg/SIERRA-MOVIL-PWA/actions/runs/48667138572) · [Revisión desplegada en Render](https://github.com/Andrey-R-sys/SIERRA-MOVIL-PWA/commit/81fe86d) · [Fusión oficial](https://github.com/JOSECRUZgg/SIERRA-MOVIL-PWA/commit/c29ca1047ac5170f213e8dd8319a8ca8ce8ff83f).

| Comprobación | Resultado |
| --- | --- |
| Pages y Render | Conexión y CORS aprobados. El servidor informa Sierra Móvil 1.2.1 y PostgreSQL. Dos fichas distintas contienen sus datos en el HTML inicial, la hoja de estilos responde HTTP 200 y una ficha inexistente responde HTTP 404. [Verificación entre orígenes](evidencias/verificacion_backend_publico.json) |
| Render directo | El frontend y el servidor funcionan en el mismo origen. También se verificó el formato de la clave pública VAPID. [Verificación de Render](evidencias/verificacion_render_publico.json) |
| Sincronización C8 | El endpoint protegido ejecutó una inserción HTTP 201 y un reenvío HTTP 200 con un solo registro en PostgreSQL aislado. La prueba se ejecutó aparte de las consultas públicas. [Resultado autenticado](evidencias/verificacion_sync_publico.json) |

Queda pendiente observar el envío automático con todas las pestañas de la PWA cerradas y recibir la alerta de un proveedor Web Push en un dispositivo. [Lista antifallas](lista-antifallas-oficial.md) · [Procedimiento de notificaciones](prueba-publica-push.md).

## Reproducir Render desde el repositorio oficial

1. Conectar el repositorio `JOSECRUZgg/SIERRA-MOVIL-PWA` como un Blueprint en Render y usar la rama `codex/pwa-entrega`. Revisar que **web** y **Postgres** estén configurados en `free` antes de aplicar.
2. Comprobar que el endpoint de estado devuelve HTTP 200 y `storage: postgresql`. Abrir directamente una ficha y verificar su contenido inicial y la carga de `/styles.css` desde el servidor. [Estado del servicio](https://sierra-movil-pwa.onrender.com/api/health) · [Ficha de ejemplo](https://sierra-movil-pwa.onrender.com/ficha/ruta-jalpan-qro).
3. Render inyecta `DATABASE_URL` desde la conexión privada de PostgreSQL. El servidor genera un par VAPID estable en esa base. `PWA_TEST_TOKEN` se genera como variable protegida. Solo se expone la clave pública VAPID. Para usar Supabase, configurar `DATABASE_URL` del pooler en el servidor y retirar la referencia al Postgres administrado de ese Blueprint antes de crearlo. Conservar las claves VAPID al cambiar de proveedor si se deben mantener las suscripciones.

En Render, el servicio gratuito puede tardar en responder después de estar inactivo. El PostgreSQL administrado gratuito vence a los 30 días. Para conservar el despliegue después de la evaluación, usar la base Supabase del equipo u otro almacenamiento persistente ya disponible.

## Reproducir el enlace de GitHub Pages

1. Crear o actualizar `PWA_API_BASE_URL` en Settings → Secrets and variables → Actions → Variables con el origen público exacto del servidor. Incluir `https://` y dejar la ruta vacía.
2. Ejecutar el workflow **Publicar Sierra Móvil PWA** para `codex/pwa-entrega`. Tras el despliegue, abrir `config.js` en la URL de Pages y confirmar el origen publicado.
3. Ejecutar `node tests/verify-public-deployment.mjs --frontend https://josecruzgg.github.io/SIERRA-MOVIL-PWA/ --backend https://sierra-movil-pwa.onrender.com`. El modo predeterminado consulta recursos públicos. La comprobación aislada requiere `--isolated-sync` y una credencial de prueba cargada por una vía privada. [Instrucciones de verificación](prueba-publica-push.md).
4. Ejecutar el procedimiento de [recepción push en dispositivo](prueba-publica-push.md) y la [lista antifallas](lista-antifallas-oficial.md) usando la versión pública. Registrar fecha, navegador, URL y resultados. La contestación HTTP del proveedor Push y la notificación visible son evidencias distintas.

Referencias: [Blueprint de Render](https://render.com/docs/blueprint-spec), [límites del plan gratuito](https://render.com/docs/free), [base de datos de Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres) y [publicación de GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
