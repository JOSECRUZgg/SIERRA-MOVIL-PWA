"""Construye el reporte desde las verificaciones reales y el historial Git."""
from pathlib import Path
from datetime import datetime
from argparse import ArgumentParser
import csv
import hashlib
import json
import re
import subprocess
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reporte'
EVIDENCE = OUT / 'evidencias'
PAGES_URL = 'https://josecruzgg.github.io/SIERRA-MOVIL-PWA/'
RENDER_URL = 'https://sierra-movil-pwa.onrender.com'
PAGES_RUN = 'https://github.com/JOSECRUZgg/SIERRA-MOVIL-PWA/actions/runs/48667138572'
PAGES_COMMIT = 'c29ca1047ac5170f213e8dd8319a8ca8ce8ff83f'
parser = ArgumentParser(description=__doc__)
parser.add_argument('--commit-through', default='HEAD', help='Último commit que puede aparecer en la bitácora (por defecto: HEAD).')
args = parser.parse_args()

browser = json.loads((EVIDENCE / 'verificacion_navegador.json').read_text(encoding='utf-8'))
assert not browser.get('failure'), 'No se puede declarar aprobado un recorrido fallido'
assert len(browser['cases']) == 13
server = (EVIDENCE / 'pruebas_servidor.txt').read_text(encoding='utf-8-sig')
assert re.search(r'pass\s+10', server), 'Se requiere la ejecución completa, con PostgreSQL'
publication_file = EVIDENCE / 'verificacion_publicada.json'
publication = json.loads(publication_file.read_text(encoding='utf-8')) if publication_file.exists() else {}
def optional_evidence(name):
    path = EVIDENCE / name
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}


public_backend = optional_evidence('verificacion_backend_publico.json')
same_origin = optional_evidence('verificacion_render_publico.json')
public_sync = optional_evidence('verificacion_sync_publico.json')
push_device = optional_evidence('verificacion_push_publico.json')
closed_tabs = optional_evidence('verificacion_t07_publico.json')
revision_tests = optional_evidence('verificacion_correcciones.json')

def approved_cases(record):
    return {case['id']: case for case in record.get('cases', []) if case.get('status') == 'APROBADO'}


pages_checks = approved_cases(public_backend) if (
    public_backend.get('frontend') == PAGES_URL and public_backend.get('backend') == RENDER_URL
) else {}
render_checks = approved_cases(same_origin) if same_origin.get('backend') == RENDER_URL else {}
backend_checks = pages_checks or render_checks
health = backend_checks.get('C12-BACKEND', {})
backend_ready = health.get('storage') in {'postgresql', 'postgres'} and isinstance(health.get('version'), str)
pages_connected = {'C12-PAGES', 'C12-CONEXION'}.issubset(pages_checks)
ssr_check = backend_checks.get('C5-SSR', {})
public_ssr = bool(ssr_check)
public_ssr_css = ssr_check.get('stylesStatus') == 200
public_ssr_404 = ssr_check.get('missingRouteStatus') == 404
public_vapid = 'C10-CLAVE' in backend_checks
sync_approved = (
    public_sync.get('backend') == RENDER_URL
    and public_sync.get('endpoint') == '/api/verification/sync'
    and public_sync.get('status') == 'APROBADO'
    and public_sync.get('storage') in {'postgresql', 'postgres'}
    and public_sync.get('firstStatus') == 201
    and public_sync.get('replayStatus') == 200
    and public_sync.get('count') == 1
    and public_sync.get('isolated') is True
)
public_origins = {PAGES_URL, PAGES_URL.rstrip('/'), RENDER_URL, RENDER_URL + '/'}
push_received = (push_device.get('status') == 'APROBADO' and push_device.get('received') is True
                 and push_device.get('origin') in public_origins and bool(push_device.get('date')))
t07_approved = (closed_tabs.get('status') == 'APROBADO' and closed_tabs.get('allTabsClosed') is True
                and closed_tabs.get('received') is True and closed_tabs.get('count') == 1
                and closed_tabs.get('origin') in public_origins and bool(closed_tabs.get('date')))
public_state = (RENDER_URL + ' · Sierra Móvil ' + health['version'] + ' en Express, con PostgreSQL.'
                if backend_ready else 'Servidor HTTPS pendiente de verificación.')
ssr_state = 'Dos fichas públicas con HTML inicial.' if public_ssr else 'El SSR público queda pendiente.'
if public_ssr_css:
    ssr_state += ' CSS HTTP 200.'
if public_ssr_404:
    ssr_state += ' Ruta inexistente HTTP 404.'
sync_state = ('PostgreSQL público. Primera inserción 201, reenvío 200 y un registro en el espacio aislado.'
              if sync_approved else 'La deduplicación en PostgreSQL público queda pendiente de prueba aislada.')
push_state = ('Recepción registrada en un dispositivo en verificacion_push_publico.json.'
              if push_received else 'Recepción real del proveedor pendiente.')
t07_state = ('Recepción automática con todas las pestañas de la PWA cerradas y un solo registro. '
              'Ver verificacion_t07_publico.json.' if t07_approved
              else 'Pendiente verificar el envío automático con todas las pestañas de la PWA cerradas.')
visual_e09 = EVIDENCE / 'E09_sincronizada.png'
visual_e04 = EVIDENCE / 'E04_persistencia.png'
duplicate_e09 = visual_e09.exists() and visual_e04.exists() and visual_e09.read_bytes() == visual_e04.read_bytes()
theme_state = ('Tema probado al cerrar y reabrir el mismo perfil.'
               if revision_tests.get('T09') == 'APROBADO' else 'Tema persistente incorporado. Se requiere ejecutar el cierre y reapertura.')
update_state = ('Actualización probada en la primera sesión controlada.'
                if revision_tests.get('T06') == 'APROBADO' else 'Se corrigió la detección de cambios en la primera sesión. Evidencia anterior E10.')
catalog_state = ('Verificado en local: horario inicial A, nuevo B con red y B sin red.'
                 if revision_tests.get('T03') == 'APROBADO' else 'Se verificó la estrategia en local. Falta ejecutar A, B y respaldo offline.')
commits = []
commit_cutoff = subprocess.check_output(
    ['git', 'rev-parse', '--verify', '--end-of-options', args.commit_through + '^{commit}'],
    cwd=ROOT, encoding='utf-8',
).strip()
history = subprocess.check_output(
    ['git', 'log', '--reverse', '--topo-order', '--date=iso-strict', '--format=%H|%ad|%an|%s', commit_cutoff, '--'],
    cwd=ROOT, encoding='utf-8',
)
for line in history.splitlines():
    sha, date, author, message = line.split('|', 3)
    commits.append({'hash': sha, 'date': date, 'author': author, 'message': message})
assert all(any(c['message'].startswith(f'Fase {i}:') for c in commits) for i in range(14))
with (OUT / 'BITACORA_COMMITS.csv').open('w', newline='', encoding='utf-8-sig') as stream:
    writer = csv.writer(stream)
    writer.writerow(['Commit completo', 'Fecha y zona horaria', 'Autor', 'Descripción'])
    writer.writerows([c['hash'], c['date'], c['author'], c['message']] for c in commits)
manifest = json.loads((ROOT / 'public/manifest.webmanifest').read_text(encoding='utf-8'))
package = json.loads((ROOT / 'package.json').read_text(encoding='utf-8'))
catalog = json.loads((ROOT / 'public/data/catalog.json').read_text(encoding='utf-8'))

correspondence = [
 ('C1', 'App shell y repositorio', 'Barra Sierra Móvil y navegación inferior persistente. Repositorio publicado con 14 commits de fases y correcciones posteriores.', 'E01, E14, E17 y bitácora'),
 ('C2', 'Manifiesto instalable', 'standalone; íconos reales 192 y 512; fondo de Splash, manifiesto y aplicación #f8fafc. DevTools no reportó errores de instalabilidad.', 'E00, E01 y JSON; instalación del SO pendiente'),
 ('C3', 'Service worker y offline', 'Shell precargado y activo. Recarga offline de vistas, catálogo, favoritos, marcadores y geometrías locales.', 'E07, E19 y registro del navegador'),
 ('C4', 'Estrategias de caché', 'Cache First para estáticos y Network First para el catálogo, incluso en otro origen. La API sin caché responde JSON de error, no HTML.', 'Cachés registradas en el JSON'),
 ('C5', 'CSR y SSR hidratada', 'Mapa, Choferes y Horarios se renderizan en cliente. /ficha/:id entrega HTML completo y después activa favoritos.', 'E03, E11, E12, E14, E15. ' + ssr_state),
 ('C6', 'Splash e Inicio', 'Identidad de Sierra Móvil, Home con acceso al mapa, instalación y alertas; ayuda de instalación para navegadores sin prompt.', 'E00 y E01'),
 ('C7', 'IndexedDB y localStorage', 'Catálogo, favoritos y cola en sierra-movil-db; municipio, pestaña y tema en localStorage. Persisten tras recargar.', 'E04 y registro de almacenamiento'),
 ('C8', 'Background Sync sin duplicados', 'Cola con UUID estable, reintentos del worker y envío manual alternativo. Clave primaria SQL evita duplicados.', 'E08 y registros de sincronización. ' + sync_state),
 ('C9', 'Aviso de nueva versión', 'Worker en espera, banner visible, botón Actualizar ahora y recarga después de cambiar el controlador.', 'E10; actualización real en el ensayo local'),
 ('C10', 'Notificaciones push', 'Suscripción con Web Push y prueba autorizada para el dispositivo registrado. El navegador obtiene la clave VAPID pública.', ('Clave VAPID pública verificada. ' if public_vapid else '') + push_state),
 ('C11', 'GPS y alternativa', 'Ubicación en mapa y distancias. Al denegar permiso se activa selector manual de localidad.', 'E05 y E06; coordenadas emuladas, GPS físico pendiente'),
 ('C12', 'Pruebas y publicación', 'Diez pruebas históricas del servidor con PostgreSQL temporal y trece recorridos en navegador. Publicación en GitHub Pages y Render.', 'E17 a E19 y GitHub Actions. ' + ('Pages y Render conectados.' if pages_connected else 'Conexión pública pendiente de verificación.')),
]
anti = [
 ('T01', 'La app no funciona sin señal', 'Service worker activo con control de la app en el origen probado. E07 y E19.'),
 ('T02', 'Sin red sale el dinosaurio de Chrome', 'Precaché de shell y respaldo. E07 y E19 documentan recarga offline.'),
 ('T03', 'Horarios viejos', catalog_state),
 ('T04', 'Falla la primera vez la ficha del servidor', ('Primera visita bajo control del worker y favorito tras recarga offline en local. ' if revision_tests.get('T04') == 'APROBADO' else 'E11 y E12 documentan HTML SSR e hidratación en local. ') + ssr_state),
 ('T05', 'Ficha del servidor sin diseño', ('Hoja /styles.css con HTTP 200 en Render. ' if public_ssr_css else '') +
  ('Diseño aplicado en la primera carga local.' if revision_tests.get('T05') == 'APROBADO' else 'E11 muestra el diseño local.')),
 ('T06', 'Las actualizaciones no llegan', update_state),
 ('T07', 'Reseñas que no se envían solas', 'Adaptada a solicitudes de viaje. El registro local documenta reconexión. ' + t07_state),
 ('T08', 'Notificación «undefined»', 'Título y cuerpo visibles durante el ensayo con DevTools. ' + push_state),
 ('T09', 'El tema oscuro se olvida', theme_state),
 ('T10', '«Cerca de mí» vacío', 'E05 muestra el selector al denegar el permiso. Pendiente elegir una localidad y observar la ruta resultante. E06 usa coordenadas emuladas.'),
 ('T11', 'Se ve como página web', 'Configuración standalone y elegibilidad comprobadas. Lanzamiento desde el icono del sistema pendiente.'),
 ('T12', 'Pantalla de carga negra', 'Manifiesto y Splash claro usan #f8fafc en E00. Queda la captura del arranque en frío en Android.'),
]

parameters = [
 ('Versión', package['version']), ('Node.js', '24.15.0 de la rama 24'),
 ('Manifest display / start_url / scope', 'standalone / ./index.html / ./'),
 ('theme_color / background_color', manifest['theme_color'] + ' / ' + manifest['background_color']),
 ('Cachés', 'sierra-static-v' + package['version'] + ' y sierra-data-v' + package['version']),
 ('IndexedDB', 'sierra-movil-db, versión 1: catalog, favorites, sync_queue'),
 ('localStorage', 'sierra_municipality_filter, sierra_last_tab y sierra_theme'),
 ('Sincronización', 'sync-sierra-requests; idempotencyKey es clave primaria'),
 ('PWA_API_BASE_URL', RENDER_URL if pages_connected else 'URL HTTPS del servidor en la configuración de GitHub Actions'),
 ('DATABASE_URL', 'Conexión privada a PostgreSQL, inyectada por Render o configurada para el pooler de Supabase'),
 ('DATABASE_PATH', 'data/sierra.sqlite, solo desarrollo local'),
 ('VAPID_PUBLIC_KEY / VAPID_PRIVATE_KEY', 'Opcionales si se generan y conservan en PostgreSQL. La API expone únicamente la clave pública'),
 ('CORS_ORIGIN / PUBLIC_APP_URL', 'https://josecruzgg.github.io / https://josecruzgg.github.io/SIERRA-MOVIL-PWA/'),
]
server_cases = [
 ('S01', 'Solicitudes, suscripciones y VAPID local persisten después de reiniciar', 'Aprobado'),
 ('S02', 'Veinte envíos concurrentes con la misma clave producen un registro', 'Aprobado'),
 ('S03', 'Campos inválidos se rechazan y el listado no expone datos personales', 'Aprobado'),
 ('S04', 'Se rechazan suscripciones inválidas y envíos sin destinatario', 'Aprobado'),
 ('S05', 'Proveedor push controlado: texto correcto, fallo temporal y expiración', 'Aprobado; proveedor simulado'),
 ('S06', 'Ficha SSR tiene HTML inicial y devuelve 404 para ruta inexistente', 'Aprobado'),
 ('S07', 'PostgreSQL: persistencia, diez envíos concurrentes y reinicio', 'Aprobado en clúster local aislado'),
 ('S08', 'Manifiesto, colores e íconos instalables', 'Aprobado'),
 ('S09', 'Manejadores de install, activate, fetch, sync, push y actualización', 'Aprobado; comprobación de código'),
 ('S10', 'SSR, idempotencia y consulta exclusiva de clave pública VAPID', 'Aprobado'),
]
captions = {
 'E00_splash.png': ('Splash de Sierra Móvil', 'C2 y C6. Fondo claro coherente con la aplicación y el manifiesto.'),
 'E01_home.png': ('Inicio e instalación', 'C1 y C6. Acceso a los módulos y botón real de instalación del navegador.'),
 'E03_rutas.png': ('Horarios del proyecto original', 'C5. Operadores, rutas e itinerarios importados de Sierra Móvil; son datos de demostración.'),
 'E04_persistencia.png': ('Preferencias y favoritos persistentes', 'C7. El municipio y el favorito siguen presentes después de recargar.'),
 'E05_gps_denegado.png': ('Alternativa al permiso de ubicación', 'C11. Se muestra el selector manual al denegar el permiso. Falta comprobar la selección de una localidad y la ruta resultante.'),
 'E06_gps_permitido_emulado.png': ('Ubicación permitida en el navegador', 'C11. La prueba emplea coordenadas emuladas de Jalpan; no acredita GPS físico.'),
 'E07_offline.png': ('Consulta sin conexión', 'C3 y C4. La recarga conserva las rutas sin depender de una respuesta del servidor.'),
 'E08_cola_offline.png': ('Solicitud guardada sin red', 'C7 y C8. El formulario informa que la solicitud está pendiente, sin declararla enviada.'),
 'E09_sincronizada.png': ('Sincronización al reconectar', 'C8. Cola vacía tras reconectar; la verificación del servidor confirma un solo registro.'),
 'E10_actualizacion.png': ('Nueva versión disponible', 'C9. Se observó el banner al registrar realmente una versión distinta del service worker.'),
 'E11_ssr_sin_javascript.png': ('Ficha con JavaScript deshabilitado', 'C5. El servidor ya entrega el nombre, horarios, tarifa y paradas en el HTML inicial.'),
 'E12_ssr_hidratada.png': ('Ficha después de la hidratación', 'C5 y C7. El botón se habilita al terminar la preparación y guarda el favorito en IndexedDB.'),
 'E13_movil.png': ('Inicio adaptado al teléfono', 'C6 y C12. Vista de 390 por 844 píxeles, sin desbordamiento horizontal de la página.'),
 'E14_mapa_original.png': ('Mapa con la identidad de Sierra Móvil', 'C1, C5 y C11. Buscador flotante, filtros, marcadores, controles y navegación inferior.'),
 'E15_directorio_original.png': ('Directorio de choferes', 'C5. Datos del catálogo original, tarjetas blancas y acciones de consulta.'),
 'E16_perfil_conductor.png': ('Perfil del conductor', 'C5. Consulta del vehículo y opción de ubicarlo en el mapa.'),
 'E17_publicada.png': ('Frontend publicado en GitHub Pages', 'C12. Captura de la URL HTTPS pública, distinta del ensayo local.'),
 'E18_publicada_mapa.png': ('Mapa en el frontend público', 'C1 y C12. La versión publicada conserva el mapa y la navegación de la app original.'),
 'E19_publicada_offline.png': ('Frontend público sin conexión', 'C3 y C12. La versión publicada recarga sin red y conserva datos, marcadores y geometrías locales.'),
 'E20_tema_persistente.png': ('Tema oscuro después de reabrir', 'T09 y C7. Edge conservó el tema oscuro al cerrar y reabrir el perfil local y al recargar sin conexión.'),
}

styles = getSampleStyleSheet()
font = 'Helvetica'
if Path('C:/Windows/Fonts/arial.ttf').exists():
    pdfmetrics.registerFont(TTFont('Sierra', 'C:/Windows/Fonts/arial.ttf'))
    pdfmetrics.registerFont(TTFont('Sierra-Bold', 'C:/Windows/Fonts/arialbd.ttf'))
    font = 'Sierra'
bold = font + '-Bold' if font == 'Sierra' else 'Helvetica-Bold'
styles.add(ParagraphStyle(name='Text', fontName=font, fontSize=10, leading=15, spaceAfter=10, textColor=colors.HexColor('#334155')))
styles.add(ParagraphStyle(name='Cell', fontName=font, fontSize=8.4, leading=11.5, spaceAfter=0))
styles.add(ParagraphStyle(name='Head', fontName=bold, fontSize=19, leading=24, textColor=colors.HexColor('#0f172a'), spaceAfter=18, keepWithNext=True))
styles.add(ParagraphStyle(name='SmallText', fontName=font, fontSize=8.5, leading=12, textColor=colors.HexColor('#64748b'), spaceAfter=8))
styles.add(ParagraphStyle(name='CoverTitle', fontName=bold, fontSize=29, leading=35, textColor=colors.HexColor('#0f172a'), spaceAfter=22))
styles.add(ParagraphStyle(name='CaptionText', fontName=font, fontSize=10, leading=15, textColor=colors.HexColor('#475569'), spaceAfter=14))
story = []
markdown = []
html = []
def normalize(text): return str(text).replace('\u2011', '-').replace('—', '-').replace('–', '-')
def para(text, style='Text'): return Paragraph(escape(normalize(text)).replace('\n', '<br/>'), styles[style])
def heading(title, page=False):
    if page: story.append(PageBreak())
    story.append(para(title, 'Head')); markdown.append('\n## ' + title + '\n'); html.append('<h2>' + escape(title) + '</h2>')
def text(value):
    story.append(para(value)); markdown.append(value + '\n'); html.append('<p>' + escape(value) + '</p>')
def table(headers, rows, widths, padding=7):
    cells = [[para(value, 'Cell') for value in row] for row in [headers] + list(rows)]
    grid = Table(cells, colWidths=widths, repeatRows=1, hAlign='LEFT')
    grid.setStyle(TableStyle([('BACKGROUND', (0,0),(-1,0),colors.HexColor('#e5f3f1')),('GRID',(0,0),(-1,-1),.5,colors.HexColor('#d9e2e8')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),padding),('BOTTOMPADDING',(0,0),(-1,-1),padding),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f8fafc')])]))
    story.append(grid)
    markdown.append('| ' + ' | '.join(headers) + ' |\n| ' + ' | '.join(['---'] * len(headers)) + ' |')
    markdown.extend('| ' + ' | '.join(normalize(v).replace('|','/') for v in row) + ' |' for row in rows)
    markdown.append('')
    html.append('<table><thead><tr>' + ''.join('<th>'+escape(h)+'</th>' for h in headers) + '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+escape(normalize(v))+'</td>' for v in row)+'</tr>' for row in rows) + '</tbody></table>')

story.append(Spacer(1,24))
story.append(para('SIERRA MÓVIL', 'SmallText'))
story.append(para('Reporte final del proyecto integrador como PWA', 'CoverTitle'))
markdown.append('# Reporte final de Sierra Móvil como PWA\n')
html.append('<h1>Reporte final de Sierra Móvil como PWA</h1>')
text('Proyecto de movilidad para la Sierra Gorda de Querétaro. La entrega web conserva los módulos públicos y la identidad de la aplicación original e incorpora instalación, funcionamiento offline, sincronización y notificaciones.')
table(['Dato', 'Información'], [
 ('Integrantes', 'Oliver Edson Montes Rodríguez; José Cruz Ramírez Fortanel; Andrey Romero Rivera'),
 ('Actividad', 'Proyecto final · Tu proyecto integrador como PWA'),
 ('Docente de la actividad', 'Daniel Martínez Trejo'),
 ('Fecha y versión', '10 de diciembre de 2026 · versión ' + package['version']),
 ('Repositorio', 'https://github.com/JOSECRUZgg/SIERRA-MOVIL-PWA'),
 ('Aplicación', PAGES_URL),
 ('Validación', '10 pruebas históricas del servidor y 13 recorridos históricos del navegador aprobados'),
 ('Servidor público', public_state),
 ('Corrección académica', 'Lista T01 a T12 corregida con la guía original de la Clínica. Entrega complementaria de la tabla.'),
], [118,398])
text('El frontend de GitHub Pages se conecta al servidor público de Render.' if pages_connected else 'El frontend de GitHub Pages cuenta con un registro de publicación inicial.')
text('Los registros distinguen las pruebas locales, la verificación HTTP pública y las comprobaciones en dispositivo.')

heading('1 Alcance y continuidad del proyecto original', True)
text('La PWA integra Mapa, Choferes y Horarios, además de Splash e Inicio. Se conservaron el buscador flotante, los filtros Todos, Taxis, Autobuses y Vans, las tarjetas blancas, el acento turquesa y la navegación inferior. Se reutilizó el catálogo original: tres sitios de taxi, ocho choferes y cuatro rutas, junto con geometrías viales ya incluidas en el proyecto.')
text('La consulta pública funciona sin autenticación. La administración de usuarios, los cambios de rutas y la operación real de transportistas de la aplicación nativa no forman parte de los tres módulos seleccionados. La solicitud Qroride demuestra almacenamiento y sincronización; no confirma una reserva de transporte.')
text('El catálogo es una instantánea académica del 10 de diciembre a las 08:00, generada a partir de src/data/mockTransportData.ts y sus geometrías. Las etiquetas de estado, fotografías y horarios corresponden a ejemplos del proyecto; no acreditan disponibilidad o verificación oficial de las personas representadas.')
table(['Elemento', 'Implementación y finalidad'], [
 ('Frontend', 'HTML, CSS y JavaScript; Leaflet local para el mapa y las geometrías.'),
 ('Persistencia del navegador', 'IndexedDB para catálogo, favoritos y cola; localStorage para preferencias.'),
 ('Service worker', 'Shell offline, estrategias de caché, sincronización, aviso de versión y manejador push.'),
 ('Servidor Express', 'Ficha SSR hidratada, API de catálogo, validación de solicitudes, deduplicación y VAPID.'),
 ('Datos del servidor', 'SQLite para desarrollo y PostgreSQL para el servidor publicado. El mismo contrato de almacenamiento se comprobó con una base PostgreSQL local aislada.'),
 ('Publicación', 'GitHub Pages para el frontend y Render Free para Express. PostgreSQL gestionado conserva las operaciones entre reinicios del servicio.'),
], [118,398])

heading('2 Tabla de correspondencia C1 a C12', True)
text('Las referencias E señalan capturas y recorridos reproducibles. Los registros completos están en reporte/evidencias. Un estado pendiente no se sustituye por la mera presencia de código.')
table(['Código y característica', 'Pantalla y comportamiento', 'Evidencia y alcance'], [(c+' '+n,b,e) for c,n,b,e in correspondence], [120,245,151])

heading('3 Justificación de plataformas y herramientas', True)
text('El frontend web nativo permite conservar la interfaz del proyecto y controlar directamente instalación, caché e IndexedDB. Leaflet se distribuye dentro del shell para que el mapa conserve marcadores y geometrías locales sin depender de un CDN. Las teselas externas de OpenStreetMap no se precargan masivamente; el mapa base y las fotografías pueden faltar sin conexión, mientras la consulta de datos y los trazos guardados siguen disponibles.')
text('Node.js y Express resuelven en un mismo servidor SSR, API, sincronización y push. La idempotencia se garantiza en SQL, mediante una clave primaria, de forma que los reintentos concurrentes y los reinicios no creen solicitudes repetidas. SQLite simplifica la ejecución local; PostgreSQL conserva las operaciones aunque el disco del servicio web gratuito sea efímero.')
text('GitHub Pages publica el cliente mediante Actions. El Blueprint de Render enlaza Express y PostgreSQL en red privada. La base gratuita incluida vence a los 30 días. DESPLIEGUE_GRATUITO.md documenta también el uso de un proyecto Supabase autorizado para la continuidad del servicio.')
heading('4 Parámetros de configuración', True)
table(['Parámetro', 'Valor o tratamiento'], parameters, [167,349])
text('El frontend incorpora el origen HTTPS de PWA_API_BASE_URL. La conexión PostgreSQL, la clave privada VAPID y el token de verificación aislada permanecen en el servidor. Los datos usan el esquema privado sierra_pwa con RLS activo. Sin un par VAPID configurado, el servidor genera uno y lo conserva en PostgreSQL.')

heading('5 Lista anti-fallas T01 a T12', True)
text('Los IDs y títulos provienen de la guía original de la UTSJR Clínica de PWA, Actividad de Reforzamiento de la Unidad II, pp. 3–4. Las pruebas se adaptan a los módulos de Sierra Móvil. El procedimiento completo y la evidencia por caso están en reporte/lista-antifallas-oficial.md.')
table(['ID', 'Falla de la guía', 'Resultado y alcance de la evidencia'], anti, [41,178,297])

heading('6 Casos de prueba y resultados', True)
text('Se ejecutaron diez pruebas del servidor, incluida una instancia PostgreSQL temporal real, y trece recorridos en Edge mediante Playwright. El ensayo separó el frontend bajo /SIERRA-MOVIL/ y el backend en otro origen local. No se detectaron errores JavaScript de página. DevTools devolvió una lista vacía de errores de instalabilidad en un perfil normal temporal.')
table(['ID', 'Caso del servidor', 'Resultado'], server_cases, [43,335,138])
table(['ID', 'Recorrido del navegador', 'Resultado'], [(c['id'],c['title'],c['status']) for c in sorted(browser['cases'], key=lambda c:c['id'])], [43,380,93])
text('La prueba S05 utiliza un proveedor simulado para revisar éxitos, errores temporales y suscripciones vencidas. El caso E12 del registro de navegador inyecta un evento push por DevTools y verifica el aviso. ' + push_state + ' La captura E05 corresponde a permiso denegado y E06 usa coordenadas emuladas. El GPS físico queda pendiente.')
text('Registros: pruebas_servidor.txt; verificacion_navegador.json; verificacion_publicada.json; ficha_ssr_original.html. El comando npm test omite la prueba PostgreSQL si no se define TEST_DATABASE_URL; scripts/test-postgres.ps1 la ejecuta con una base local aislada y la detiene al terminar.')

if (EVIDENCE / 'pruebas_backend_revision.txt').exists():
    text('Pruebas de la revisión con SQLite local, registradas en pruebas_backend_revision.txt. Incluyen SSR, autorización del envío de prueba y reintento aislado 201/200. ' + sync_state)
if revision_tests:
    text('Verificaciones de la revisión. ' + ', '.join(f'{k} {v}' for k, v in revision_tests.items() if re.fullmatch(r'T\d{2}',k)) + '. Registro: verificacion_correcciones.json.')

heading('7 Publicación y cierre de la entrega', True)
text('El repositorio oficial usa la rama codex/pwa-entrega. El historial conserva los catorce commits originales de fase y las correcciones posteriores.')
if pages_connected:
    text('El despliegue oficial de GitHub Pages se ejecutó a partir del commit ' + PAGES_COMMIT + '. Registro de Actions ' + PAGES_RUN + '.')
    text('El config.js publicado apunta a ' + RENDER_URL + '. La verificación entre orígenes consta en verificacion_backend_publico.json (' + public_backend['date'] + ').')
if render_checks:
    text('Render desplegó el commit 81fe86d de Andrey-R-sys/SIERRA-MOVIL-PWA, rama codex/pwa-entrega, integrado en c29ca10. La PWA también se sirve directamente desde Render. Comprobación del mismo origen en verificacion_render_publico.json (' + same_origin['date'] + ').')
if sync_approved:
    text('La prueba autenticada se ejecutó en una colección aislada y eliminó los datos de prueba. Registro verificacion_sync_publico.json (' + public_sync['date'] + ').')
table(['Comprobación', 'Resultado al cierre'], [
 ('Frontend oficial', 'Disponible en GitHub Pages y conectado a Render.' if pages_connected else 'Estado del primer despliegue ' + publication.get('status', 'pendiente de registrar') + '.'),
 ('Servidor y SSR', public_state + ' ' + ssr_state),
 ('C8 · Idempotencia', sync_state),
 ('T07 · Segundo plano', t07_state),
 ('T08 · Push externo', push_state + (' Clave pública VAPID disponible.' if public_vapid else '')),
 ('Pruebas físicas', 'Pendientes GPS físico, lanzamiento desde el icono del sistema (T11) y registro del arranque en frío en Android (T12).'),
 ('Classroom', 'La tabla de correspondencia está preparada para revisión. El comentario privado sigue sin enviar y el acuse docente queda pendiente.'),
], [120,396], padding=6)

heading('8 Bitácora real de commits', True)
text(f'La bitácora incluye {len(commits)} commits alcanzables hasta el corte {commit_cutoff}. El CSV conserva el hash completo, el autor y la fecha con su zona horaria registrados en Git. El documento se genera antes del commit que incorpora esta edición.')
phases = [datetime.fromisoformat(c['date']) for c in commits if re.match(r'^Fase (?:[0-9]|1[0-3]):', c['message'])]
span = int((max(phases) - min(phases)).total_seconds())
text(f'Observación registrada. Los catorce commits de fase se registraron del {min(phases):%H:%M:%S} al {max(phases):%H:%M:%S} del 9 de diciembre de 2026, UTC-6 ({span} segundos). El historial se conserva y las pruebas de esta revisión se registran con cambios posteriores.')
table(['Commit', 'Fecha, hora y zona', 'Descripción'], [(c['hash'][:7],c['date'].replace('T', ' '),c['message']) for c in commits], [60,137,319], padding=4)

heading('9 Evidencias visuales y trazabilidad', True)
text('Las capturas se generaron ejecutando la PWA y no son maquetas. Las figuras locales proceden de un entorno aislado de navegador; las figuras de Pages se identifican expresamente. Los archivos JSON incluyen resultados, almacenamiento, cachés, alcance del worker y el modo de las pruebas.')
pushes = browser.get('push', [])
if pushes:
    table(['Evento de prueba', 'Texto observado'], [('Título',pushes[0]['title']),('Cuerpo',pushes[0]['body']),('Método',browser.get('pushMode','Evento controlado de navegador'))], [120,396])
text('Se adjunta un inventario SHA-256 para verificar la integridad de capturas y registros. Las imágenes conservan sus dimensiones de captura; la paginación solo cambia su escala de presentación.')
if duplicate_e09:
    text('La captura E09_sincronizada.png se excluyó de las figuras porque coincide byte por byte con E04_persistencia.png. Para C8 se conserva el registro del navegador y la prueba autenticada en PostgreSQL.')
for filename, (title, caption) in captions.items():
    path = EVIDENCE / filename
    if not path.exists() or (filename == 'E09_sincronizada.png' and duplicate_e09): continue
    heading(title, True)
    story.append(para(caption, 'CaptionText'))
    width,height = ImageReader(str(path)).getSize()
    scale = min(516 / width, 540 / height)
    image = Image(str(path), width=width*scale, height=height*scale)
    image.hAlign = 'CENTER'
    story.append(image)
    story.append(Spacer(1,12))
    story.append(para('Archivo: evidencias/' + filename, 'SmallText'))
    markdown.append(f'![{title}](evidencias/{filename})\n\n{caption}\n')
    html.append(f'<figure><img src="evidencias/{filename}" alt="{escape(title)}"><figcaption>{escape(caption)}</figcaption></figure>')

heading('10 Referencias y archivos de entrega', True)
text('Requisitos: consigna Proyecto final · Tu proyecto integrador como PWA proporcionada por el equipo, publicada el 2 de diciembre. Código, historial Git, JSON de verificaciones y capturas se inspeccionaron directamente. La lista antifallas se cotejó con Clínica de PWA. Actividad de Reforzamiento AWP, Unidad II, UTSJR, SEP–DIC 2026, pp. 3–4 (Reforzamiento-AWP-Unidad2-Alumno.pdf).')
for source in [
 'GitHub Pages: https://docs.github.com/en/pages/getting-started-with-github-pages/about-github-pages',
 'Render Free: https://render.com/docs/free',
 'Conexión PostgreSQL en Supabase: https://supabase.com/docs/guides/database/connecting-to-postgres',
 'Pausa de proyectos gratuitos: https://supabase.com/docs/guides/platform/free-project-pausing',
 'SQLite de Node.js 24: https://nodejs.org/download/release/v24.15.0/docs/api/sqlite.html',
 'Leaflet y licencia: https://leafletjs.com/ y public/vendor/leaflet/LICENSE',
 'Datos cartográficos: https://www.openstreetmap.org/copyright',
]: text(source)
text('Anexos de la entrega. Reporte en PDF, HTML y Markdown, bitácora CSV, tabla de correspondencia, guía de despliegue, guion y evidencias con inventario SHA-256.')

def page_frame(canvas, doc):
    canvas.saveState()
    canvas.setFont(font,8)
    canvas.setFillColor(colors.HexColor('#64748b'))
    canvas.drawString(48, 769, 'SIERRA MÓVIL  /  PROYECTO INTEGRADOR PWA')
    canvas.drawRightString(564, 769, '10 DIC 2026')
    canvas.setStrokeColor(colors.HexColor('#e2e8f0'));canvas.line(48,758,564,758)
    canvas.drawString(48,25,'Versión ' + package['version'] + ' · Evidencia local y despliegue público')
    canvas.drawRightString(564,25, 'Página ' + str(doc.page))
    canvas.restoreState()

pdf = OUT / 'REPORTE_FINAL_PWA_SIERRA_MOVIL.pdf'
SimpleDocTemplate(str(pdf), pagesize=(612,792), leftMargin=48, rightMargin=48, topMargin=52, bottomMargin=46, title='Reporte final de Sierra Móvil como PWA', author='Equipo Sierra Móvil').build(story, onFirstPage=page_frame, onLaterPages=page_frame)
(OUT / 'REPORTE_FINAL_PWA_SIERRA_MOVIL.md').write_text('\n'.join(markdown),encoding='utf-8')
html_css='body{font:16px/1.6 system-ui;max-width:1000px;margin:48px auto;padding:0 24px;color:#0f172a}h1,h2{line-height:1.25}h2{margin-top:42px}table{width:100%;border-collapse:collapse;margin:20px 0}td,th{border:1px solid #d9e2e8;padding:10px;text-align:left;vertical-align:top}th{background:#e5f3f1}img{display:block;max-width:100%;max-height:700px;margin:20px auto}figcaption{color:#64748b}figure{page-break-inside:avoid}@media print{body{font-size:11px;margin:0}h2{break-after:avoid}thead{display:table-header-group}img{max-height:600px}}'
(OUT / 'REPORTE_FINAL_PWA_SIERRA_MOVIL.html').write_text('<!doctype html><html lang="es"><meta charset="utf-8"><title>Reporte final Sierra Móvil PWA</title><style>'+html_css+'</style><body>'+''.join(html)+'</body></html>',encoding='utf-8')
approval = '# Tabla de correspondencia para autorización\n\nBorrador para el comentario privado de Classroom. Al cierre del reporte, el comentario sigue sin enviar y el acuse docente queda pendiente.\n\n| Código | Módulo y característica |\n| --- | --- |\n' + '\n'.join('| '+c+' | '+n+': '+b+' |' for c,n,b,e in correspondence)
(OUT / 'TABLA_PARA_AUTORIZACION.md').write_text(approval+'\n',encoding='utf-8')
inventory = []
for path in sorted(EVIDENCE.iterdir()):
    if not path.is_file() or path.name == 'inventario_sha256.json':
        continue
    content = path.read_bytes()
    if path.suffix in {'.html', '.json', '.txt'}:
        content = content.replace(b'\r\n', b'\n')
    inventory.append({'file': path.name, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()})
(EVIDENCE / 'inventario_sha256.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pdf':str(pdf),'commits':len(commits),'browser_cases':len(browser['cases']),'screenshots':len([p for p in EVIDENCE.glob('E*.png')]),'publication':publication.get('status')},ensure_ascii=False))
