# Verificación pública y prueba de alertas de Sierra Móvil

La ejecución 48667138572 publicó GitHub Pages conectado a Render. Las comprobaciones públicas aprobaron CORS, el HTML inicial de las fichas, PostgreSQL y la clave pública VAPID. La comprobación autenticada de C8 se registró por separado. **Sigue pendiente la recepción de una notificación enviada por el proveedor a un dispositivo.** [Publicación de Pages](https://github.com/JOSECRUZgg/SIERRA-MOVIL-PWA/actions/runs/48667138572) · [Verificación pública](evidencias/verificacion_backend_publico.json) · [Resultado autenticado de C8](evidencias/verificacion_sync_publico.json).

## 1. Verificar Pages y el servidor

Desde la raíz del repositorio, puedes repetir la comprobación de solo lectura y guardar una salida nueva.

```powershell
$frontend = 'https://josecruzgg.github.io/SIERRA-MOVIL-PWA/'
$backend = 'https://sierra-movil-pwa.onrender.com'
node tests/verify-public-deployment.mjs --frontend $frontend --backend $backend |
  Set-Content -Encoding utf8 reporte/evidencias/verificacion_repeticion_publica.json
if ($LASTEXITCODE -ne 0) { throw 'Falló la verificación pública.' }
```

El JSON registra el frontend, el manifiesto, el worker, CORS, el motor de almacenamiento y el HTML inicial de dos fichas SSR. También comprueba HTTP 200 para su hoja de estilos, HTTP 404 para una ficha inexistente y el formato de la clave VAPID. La recepción en dispositivo aparece como `MANUAL`. [Registro de Pages y Render](evidencias/verificacion_backend_publico.json).

### Comprobación directa en Render

Usa la URL de Render en los dos argumentos y añade `--same-origin` para comprobar el frontend y el servidor en ese dominio. El registro directo acredita aplicación, catálogo, PostgreSQL, fichas SSR y VAPID pública. [Comprobación directa de Render](evidencias/verificacion_render_publico.json).

```powershell
$render = 'https://sierra-movil-pwa.onrender.com/'
node tests/verify-public-deployment.mjs --frontend $render --backend $render --same-origin |
  Set-Content -Encoding utf8 reporte/evidencias/verificacion_repeticion_render.json
if ($LASTEXITCODE -ne 0) { throw 'Falló la verificación pública directa en Render.' }
```

### Sincronización idempotente

El endpoint protegido `/api/verification/sync` confirmó una inserción HTTP 201, un reenvío HTTP 200 y un solo registro aislado en PostgreSQL. El reporte de solo lectura marca C8 como `OMITIDO` para esa ejecución. La evidencia de la comprobación autenticada está en un archivo independiente. [Resultado de sincronización en Render](evidencias/verificacion_sync_publico.json).

Para repetir la prueba, carga `PWA_TEST_TOKEN` en el entorno de la terminal por una vía privada y ejecuta el siguiente comando. Las solicitudes sintéticas de esta prueba se aíslan del conjunto de datos de usuarios.

```powershell
node tests/verify-public-deployment.mjs --frontend $frontend --backend $backend --isolated-sync
if ($LASTEXITCODE -ne 0) { throw 'Falló la verificación pública o la prueba aislada.' }
```

La evidencia local del navegador cubre la cola offline y su vaciado al recuperar la red con la pestaña abierta. La ejecución con todas las pestañas cerradas sigue pendiente. Usa el servidor local para pruebas del formulario y reserva el endpoint protegido para repetir el ensayo del servidor público. Mantén la credencial y las claves privadas fuera del JSON, las capturas y el reporte. [Prueba local de reconexión](evidencias/verificacion_navegador.json) · [Criterio T07](lista-antifallas-oficial.md).

## 2. Recibir una notificación en un dispositivo físico

Usa un dispositivo del equipo conectado a Internet, con notificaciones habilitadas para el navegador y sin un modo de concentración que oculte la alerta. Prueba con la URL HTTPS de GitHub Pages conectada al servidor o abre directamente la URL de Render y registra ese origen en la evidencia. Conserva una sesión normal del navegador.

En Windows, abre la aplicación en Chrome o Edge y usa `Win + N` para consultar el centro de notificaciones después del envío. Registra el navegador y el sistema como **prueba de escritorio**. [Centro de notificaciones de Windows](https://support.microsoft.com/en-us/windows/experience/notifications-and-do-not-disturb-in-windows)

1. En Android, abre Sierra Móvil en Chrome e instálala desde el menú o el botón **Instalar Sierra Móvil**. En iPhone o iPad con iOS/iPadOS 16.4 o posterior, abre la URL en Safari, elige **Compartir → Agregar a pantalla de inicio** y luego abre Sierra Móvil desde su icono. [Compatibilidad de Web Push en iOS y iPadOS](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/)
2. En **Inicio**, toca **Activar alertas** y acepta el permiso del sistema. Comprueba que Sierra Móvil confirme la activación y aparezca **Probar alerta Push**. Realiza la prueba sobre tu propia suscripción. [Permisos y contexto seguro de PushManager](https://developer.mozilla.org/en-US/docs/Web/API/PushManager/subscribe)
3. Toca **Probar alerta Push**. Abre el centro de notificaciones del dispositivo. Si haces una grabación, muestra el toque, el envío y el aviso del sistema en una misma secuencia. El aviso esperado tiene el título **Sierra Móvil — Aviso de Ruta** y el texto **Próxima salida Jalpan — Querétaro. Consulta los horarios de Sierra Móvil.**
4. Si el aviso aparece, tócalo y comprueba que abre Sierra Móvil. Si hay aceptación del proveedor pero el sistema no presenta el aviso, registra el resultado como **Pendiente de recepción**. Si aparece un error, registra el mensaje visible y el estado de los permisos. Prueba de nuevo cuando termine la ventana de espera indicada por la aplicación.
5. En un perfil o dispositivo de prueba diferente, deniega el permiso de notificaciones. Comprueba que se informa el estado y que puedes consultar horarios o mapa. Si debes repetir en el mismo dispositivo, restablece el permiso desde los ajustes del navegador o del sistema.

La recepción visible del título y el texto acredita la entrega al dispositivo. El mensaje de envío en la app y la inyección de un evento desde DevTools sirven como comprobaciones de componentes por separado.

## 3. Registrar la evidencia

| Campo | Registro de la ejecución |
| --- | --- |
| Fecha, hora y zona | |
| URL pública del frontend y del servidor | |
| Commit del frontend y versión del backend | |
| Modelo, sistema y navegador | |
| Instalación y permiso concedido | |
| Resultado del envío y recepción en el sistema | |
| Título, texto y acción al tocar el aviso | |
| Resultado con permiso denegado | |
| Nombre de la captura o del video | |

Recorta cualquier notificación ajena, dato personal, ID del dispositivo o detalle de suscripción que aparezca en la evidencia. Registra como pendiente la recepción hasta observar y documentar la notificación del sistema.
