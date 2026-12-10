# Demostración de Sierra Móvil en diez minutos

Cada integrante debe poder explicar cualquier C1 a C12, porque la asignación será aleatoria. El guion organiza el recorrido; no reemplaza esa preparación.

| Tiempo | Acción | Qué explicar |
| --- | --- | --- |
| 0:00 a 1:00 | Abrir Splash e Inicio; mostrar el repositorio | Proyecto propio, tres módulos y shell persistente. C1, C5, C6. |
| 1:00 a 2:00 | Mostrar el manifiesto y cómo se instala desde el navegador | Modo `standalone`, íconos y fondo. Pendientes de registrar la apertura desde el icono y el arranque en frío en Android. C2, C6, T11 y T12. |
| 2:00 a 3:00 | Entrar al mapa, buscar una unidad y mostrar el selector tras denegar ubicación | La prueba local acredita la alternativa manual y un ensayo con coordenadas emuladas. Pendientes el GPS físico y la comprobación del cambio de localidad. C11 y T10. |
| 3:00 a 4:00 | Abrir Choferes, buscar y ver un perfil | Navegación CSR, directorio original y enlaces de contacto. C5. |
| 4:00 a 5:00 | Abrir Horarios y una ficha SSR; guardar favorito | HTML servido antes de JavaScript, hidratación y almacenamiento. C5, C7. |
| 5:00 a 6:00 | Activar el tema oscuro, reabrir y consultar sin red | localStorage, IndexedDB, shell y catálogo guardados. C3, C4, C7. |
| 6:00 a 7:00 | Mostrar en local la cola offline y el envío al reconectar, con la pestaña abierta | Presentar el resultado autenticado de Render con HTTP 201, HTTP 200 y un registro aislado. Sigue pendiente el ensayo con todas las pestañas cerradas. C8 y T07. |
| 7:00 a 8:00 | Mostrar un aviso de versión nueva y actualizar | Worker en espera, decisión del usuario y cambio de controlador. C9. |
| 8:00 a 9:00 | Explicar el procedimiento de recepción de la alerta | Mostrar el resultado controlado del worker y el formato de VAPID pública. La entrega por el proveedor queda pendiente hasta observarla en un dispositivo. C10 y T08. |
| 9:00 a 10:00 | Mostrar URLs, resultados y bitácora | Pages, Render, PostgreSQL y evidencia de la ejecución 48667138572. C12. |

## Preparación de la exposición

Abrir el catálogo con red, la ficha SSR y el PDF. Preparar dos versiones del service worker en local para demostrar el aviso. Usar solicitudes ficticias únicamente en el servidor de prueba local. Para Render, mostrar la comprobación autenticada ya registrada. [Publicación entre Pages y Render](evidencias/verificacion_backend_publico.json) · [Sincronización aislada en Render](evidencias/verificacion_sync_publico.json) · [Ejecución de Pages](https://github.com/JOSECRUZgg/SIERRA-MOVIL-PWA/actions/runs/48667138572).

Para una demostración sin acceso a Internet, usar `npm start` y presentar el registro de publicación junto con las pruebas locales. Si durante la exposición se realiza una prueba nueva de entrega Push, registrar el mensaje del sistema que muestra título y texto. [Procedimiento y registro de push](prueba-publica-push.md).

## Preguntas que todos deben poder responder

Qué guarda cada caché; cómo se recupera el catálogo sin red; por qué localStorage no sustituye IndexedDB; dónde se asegura la idempotencia; por qué una clave privada no puede ir en `config.js`; qué ocurre al rechazar GPS; cómo espera el worker nuevo; por qué Pages necesita otro servidor; y qué datos son demostrativos.
