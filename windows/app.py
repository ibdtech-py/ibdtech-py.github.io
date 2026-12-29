# -*- coding: utf-8 -*-
"""IBD-TECH Gestión de Ventas - programa local para Windows.

Funciona sin Internet. Guarda los datos en tu computadora, en
%APPDATA%\\IBD-TECH\\datos.json, y abre la interfaz en una ventana propia
usando Microsoft Edge (que ya viene con Windows 10).
"""
import datetime as dt
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape as xml_escape

APP = 'IBD-TECH'
VERSION = '1.5.3'
PUERTO = int(os.environ.get('IBD_PORT', '8765'))
SIN_VENTANA = bool(os.environ.get('IBD_NO_BROWSER'))
TOKEN = secrets.token_urlsafe(24)
INICIO = time.time()


def base_dir():
    return getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))


WEB = os.path.join(base_dir(), 'web')


def documentos():
    d = os.environ.get('IBD_DOCS_DIR')
    if d:
        return d
    if os.name == 'nt':
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    return os.path.join(os.path.expanduser('~'), 'Documents')


DATA_DIR = os.environ.get('IBD_DATA_DIR') or os.path.join(
    os.environ.get('APPDATA') or os.path.expanduser('~'), APP)
DATA_FILE = os.path.join(DATA_DIR, 'datos.json')
CONFIG_FILE = os.path.join(DATA_DIR, 'config.json')
LOCK = threading.RLock()


def registrar_error(texto):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(os.path.join(DATA_DIR, 'errores.log'), 'a', encoding='utf-8') as f:
            f.write('[%s] %s\n' % (dt.datetime.now().isoformat(timespec='seconds'), texto))
    except Exception:
        pass


# ---------------------------------------------------------------- configuración
def cfg_defecto():
    return {
        'respaldos_dir': os.path.join(documentos(), 'IBD-TECH Respaldos'),
        'reportes_dir': os.path.join(documentos(), 'IBD-TECH Reportes'),
        'auto': True,
        'mantener': 30,
        'ultimo_auto': '',
        'sync': {},
    }


def leer_config():
    c = cfg_defecto()
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            guardada = json.load(f)
        for k in c:
            if k in guardada:
                c[k] = guardada[k]
    except Exception:
        pass
    return c


def guardar_config(c):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = CONFIG_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(c, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG_FILE)


# ---------------------------------------------------------------- datos
def _json_valido(ruta):
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            return isinstance(json.load(f), dict)
    except Exception:
        return False


def leer_datos():
    for ruta in (DATA_FILE, DATA_FILE + '.bak'):
        if os.path.exists(ruta):
            try:
                with open(ruta, 'r', encoding='utf-8') as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    return d
            except Exception:
                registrar_error('No se pudo leer ' + ruta)
    return None


def guardar_datos(d):
    with LOCK:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = DATA_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        if os.path.exists(DATA_FILE) and _json_valido(DATA_FILE):
            try:
                shutil.copy2(DATA_FILE, DATA_FILE + '.bak')
            except OSError:
                pass
        os.replace(tmp, DATA_FILE)


# ---------------------------------------------------------------- respaldos
def _ahora():
    return dt.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')


def carpeta_reserva():
    """Carpeta local (fuera de OneDrive) donde se guarda la copia si la carpeta elegida falla."""
    return os.path.join(DATA_DIR, 'Respaldos')


def _copiar_seguro(origen, carpeta, nombre):
    """Copia el archivo leyendo y escribiendo sus bytes (sin copiar fecha/permisos, que es lo que
    falla con OneDrive), reintenta unas veces y comprueba que quedó completo."""
    os.makedirs(carpeta, exist_ok=True)
    destino = os.path.join(carpeta, nombre)
    ultimo = None
    for intento in range(4):
        try:
            with open(origen, 'rb') as f:
                datos = f.read()
            with open(destino, 'wb') as g:
                g.write(datos)
                g.flush()
                os.fsync(g.fileno())
            if os.path.getsize(destino) != len(datos):
                raise OSError('La copia quedó incompleta.')
            return destino
        except Exception as e:  # reintenta: OneDrive/antivirus a veces bloquean un instante
            ultimo = e
            time.sleep(0.6 * (intento + 1))
    raise ultimo


def _explicar(e):
    if isinstance(e, PermissionError):
        return 'Windows no permite escribir en esa carpeta.'
    if isinstance(e, FileNotFoundError):
        return 'Windows no encuentra la carpeta (puede estar en OneDrive sin conexión o haberse borrado).'
    return str(e) or e.__class__.__name__


def crear_respaldo(auto=False):
    """Devuelve {'nombre', 'carpeta', 'aviso'}. Si la carpeta elegida falla, guarda en la de reserva."""
    with LOCK:
        cfg = leer_config()
        if not os.path.exists(DATA_FILE):
            raise ValueError('Todavía no hay datos para respaldar.')
        nombre = 'IBD-TECH_%s_%s.json' % ('auto' if auto else 'manual', _ahora())
        aviso = ''
        try:
            _copiar_seguro(DATA_FILE, cfg['respaldos_dir'], nombre)
            carpeta = cfg['respaldos_dir']
        except Exception as e1:
            registrar_error('Copia en la carpeta elegida falló: ' + traceback.format_exc())
            try:
                carpeta = carpeta_reserva()
                _copiar_seguro(DATA_FILE, carpeta, nombre)
            except Exception as e2:
                raise ValueError('No se pudo guardar la copia. %s Tampoco se pudo en la carpeta de reserva (%s).'
                                 % (_explicar(e1), _explicar(e2)))
            aviso = ('La carpeta elegida falló (%s) y la copia quedó en la carpeta de reserva: %s'
                     % (_explicar(e1), carpeta))
        if auto:
            _podar(cfg)
        return {'nombre': nombre, 'carpeta': carpeta, 'aviso': aviso}


def _podar(cfg):
    for carpeta in (cfg['respaldos_dir'], carpeta_reserva()):
        try:
            if not os.path.isdir(carpeta):
                continue
            autos = sorted(f for f in os.listdir(carpeta)
                           if f.startswith('IBD-TECH_auto_') and f.endswith('.json'))
            mantener = max(1, int(cfg.get('mantener') or 30))
            for f in autos[:-mantener]:
                os.remove(os.path.join(carpeta, f))
        except Exception:
            registrar_error('No se pudo limpiar copias viejas: ' + traceback.format_exc())


def listar_respaldos():
    cfg = leer_config()
    items = []
    carpeta = cfg['respaldos_dir']
    vistos = set()
    for dirx in (carpeta, carpeta_reserva()):
      if os.path.isdir(dirx):
        for f in os.listdir(dirx):
            if f.startswith('IBD-TECH_') and f.endswith('.json') and f not in vistos:
                vistos.add(f)
                p = os.path.join(dirx, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                tipo = 'Automática' if '_auto_' in f else ('Manual' if '_manual_' in f else 'Antes de restaurar')
                items.append({'nombre': f, 'tipo': tipo + (' · carpeta de reserva' if dirx != carpeta else ''), 'tam': st.st_size, 'mtime': st.st_mtime,
                              'fecha': dt.datetime.fromtimestamp(st.st_mtime).strftime('%d/%m/%Y %H:%M')})
    items.sort(key=lambda x: x['mtime'], reverse=True)
    return {'carpeta': carpeta, 'auto': cfg['auto'], 'mantener': cfg['mantener'], 'items': items[:200]}


def restaurar(nombre=None, ruta=None):
    with LOCK:
        cfg = leer_config()
        if ruta:
            origen = ruta
        elif nombre:
            origen = os.path.join(cfg['respaldos_dir'], os.path.basename(nombre))
            if not os.path.isfile(origen):
                origen = os.path.join(carpeta_reserva(), os.path.basename(nombre))
        else:
            raise ValueError('Falta elegir la copia.')
        if not os.path.isfile(origen):
            raise ValueError('No encuentro ese archivo.')
        try:
            with open(origen, 'r', encoding='utf-8') as f:
                d = json.load(f)
        except Exception:
            raise ValueError('Ese archivo no se puede leer.')
        formato_nuevo = isinstance(d, dict) and isinstance(d.get('ops'), list)
        formato_viejo = isinstance(d, dict) and 'catalog' in d and 'sales' in d
        if not (formato_nuevo or formato_viejo):
            raise ValueError('Ese archivo no es una copia de IBD-TECH.')
        if os.path.exists(DATA_FILE):
            nom = 'IBD-TECH_antes-de-restaurar_%s.json' % _ahora()
            try:
                _copiar_seguro(DATA_FILE, cfg['respaldos_dir'], nom)
            except Exception:
                try:
                    _copiar_seguro(DATA_FILE, carpeta_reserva(), nom)
                except Exception:
                    raise ValueError('No pude guardar una copia de lo que tienes ahora antes de restaurar, '
                                     'así que no se restauró nada. Revisa la carpeta de copias.')
        guardar_datos(d)


def respaldo_auto_si_toca():
    with LOCK:
        cfg = leer_config()
        hoy = dt.date.today().isoformat()
        if cfg['auto'] and cfg['ultimo_auto'] != hoy and os.path.exists(DATA_FILE):
            try:
                crear_respaldo(auto=True)
                cfg['ultimo_auto'] = hoy
                guardar_config(cfg)
            except Exception:
                registrar_error('Copia automática falló: ' + traceback.format_exc())


# ---------------------------------------------------------------- ventanas de Windows
def _powershell(script):
    if os.name != 'nt':
        return ''
    flags = 0x08000000  # sin ventana negra
    previo = '[Console]::OutputEncoding=[Text.Encoding]::UTF8;Add-Type -AssemblyName System.Windows.Forms;'
    ESTADO['dialogo'] = True
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-STA', '-Command', previo + script],
                           capture_output=True, timeout=900, creationflags=flags)
    finally:
        ESTADO['dialogo'] = False
        ESTADO['ultimo_ping'] = time.time()
    return r.stdout.decode('utf-8', 'replace').strip()


def elegir_carpeta(inicial):
    ini = (inicial or '').replace("'", "''")
    return _powershell(
        "$f=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
        "$d=New-Object System.Windows.Forms.FolderBrowserDialog;"
        "$d.Description='Elige la carpeta donde guardar las copias de seguridad';"
        "$d.SelectedPath='%s';"
        "if($d.ShowDialog($f) -eq 'OK'){Write-Output $d.SelectedPath}" % ini)


def elegir_archivo(inicial):
    ini = (inicial or '').replace("'", "''")
    return _powershell(
        "$f=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
        "$d=New-Object System.Windows.Forms.OpenFileDialog;"
        "$d.Filter='Copias de IBD-TECH (*.json)|*.json';$d.InitialDirectory='%s';"
        "if($d.ShowDialog($f) -eq 'OK'){Write-Output $d.FileName}" % ini)


def abrir_ruta(ruta):
    ruta = os.path.abspath(ruta)
    cfg = leer_config()
    permitidas = [os.path.abspath(p) for p in (DATA_DIR, cfg['reportes_dir'], cfg['respaldos_dir'])]
    if not any(ruta == p or ruta.startswith(p + os.sep) for p in permitidas):
        raise ValueError('Esa ruta no está permitida.')
    if SIN_VENTANA:
        return
    if os.name == 'nt':
        os.startfile(ruta)  # noqa
    elif sys.platform == 'darwin':
        subprocess.Popen(['open', ruta])
    else:
        subprocess.Popen(['xdg-open', ruta])


# ---------------------------------------------------------------- exportar Excel / PDF
def _celda(c, col):
    n = col.get('n') if isinstance(col, dict) else None
    if isinstance(c, dict):
        n = c.get('n', n)
        c = c.get('v')
    return c, n


def _fmt(v, n):
    if v is None:
        return ''
    if n in ('g', 'int'):
        try:
            x = int(round(float(v)))
        except (TypeError, ValueError):
            return str(v)
        s = ('{:,}'.format(abs(x))).replace(',', '.')
        if n == 'g':
            s = 'G. ' + s
        return ('-' if x < 0 else '') + s
    return str(v)


def _nombre_archivo(titulo, ext):
    base = re.sub(r'[^A-Za-z0-9]+', '_', titulo.encode('ascii', 'ignore').decode() or 'Reporte').strip('_')
    return '%s_%s.%s' % (base or 'Reporte', _ahora(), ext)


def exportar(formato, rep):
    cfg = leer_config()
    os.makedirs(cfg['reportes_dir'], exist_ok=True)
    titulo = str(rep.get('titulo') or 'Reporte')
    ruta = os.path.join(cfg['reportes_dir'], _nombre_archivo(titulo, 'xlsx' if formato == 'xlsx' else 'pdf'))
    if formato == 'xlsx':
        _exportar_xlsx(ruta, rep)
    elif formato == 'pdf':
        _exportar_pdf(ruta, rep)
    else:
        raise ValueError('Formato desconocido.')
    return ruta


def _exportar_xlsx(ruta, rep):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    wb.remove(wb.active)
    usados = set()
    for sec in rep.get('secciones', []):
        nombre = re.sub(r'[\\/*?:\[\]]', '', str(sec.get('titulo') or 'Hoja'))[:31] or 'Hoja'
        base, i = nombre, 2
        while nombre in usados:
            nombre = '%s %d' % (base[:28], i)
            i += 1
        usados.add(nombre)
        ws = wb.create_sheet(nombre)
        ws['A1'] = str(rep.get('titulo') or '')
        ws['A1'].font = Font(bold=True, size=14, color='1F5FD6')
        ws['A2'] = str(rep.get('subtitulo') or '')
        ws['A2'].font = Font(italic=True, color='666666')
        cols = sec.get('cols', [])
        fila = 4
        for j, col in enumerate(cols, 1):
            c = ws.cell(row=fila, column=j, value=col.get('t', ''))
            c.font = Font(bold=True, color='FFFFFF')
            c.fill = PatternFill('solid', fgColor='1F5FD6')
            c.alignment = Alignment(horizontal='center')
        anchos = [len(str(col.get('t', ''))) for col in cols]
        for datos in sec.get('filas', []):
            fila += 1
            for j, crudo in enumerate(datos, 1):
                col = cols[j - 1] if j - 1 < len(cols) else {}
                v, n = _celda(crudo, col)
                c = ws.cell(row=fila, column=j, value=v)
                if n == 'g':
                    c.number_format = '"G. "#,##0;[Red]-"G. "#,##0'
                elif n == 'int':
                    c.number_format = '#,##0'
                if j - 1 < len(anchos):
                    anchos[j - 1] = max(anchos[j - 1], len(_fmt(v, n)))
        for j, a in enumerate(anchos, 1):
            ws.column_dimensions[get_column_letter(j)].width = min(60, a + 4)
        ws.freeze_panes = 'A5'
    if not wb.sheetnames:
        wb.create_sheet('Reporte')
    wb.save(ruta)


def _exportar_pdf(ruta, rep):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    azul = colors.HexColor('#1F5FD6')
    pagina = landscape(A4)
    doc = SimpleDocTemplate(ruta, pagesize=pagina, leftMargin=14 * mm, rightMargin=14 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=str(rep.get('titulo') or 'Reporte'), author=APP)
    ancho = pagina[0] - 28 * mm
    est = getSampleStyleSheet()
    h1 = ParagraphStyle('h1', parent=est['Title'], textColor=azul, alignment=0, fontSize=18)
    h2 = ParagraphStyle('h2', parent=est['Heading2'], textColor=azul, fontSize=13, spaceBefore=10)
    peq = ParagraphStyle('peq', parent=est['Normal'], fontSize=8.5, leading=10.5)
    peqd = ParagraphStyle('peqd', parent=peq, alignment=2)
    cab = ParagraphStyle('cab', parent=peq, textColor=colors.white, fontName='Helvetica-Bold')
    story = [Paragraph(xml_escape(str(rep.get('titulo') or 'Reporte')), h1),
             Paragraph(xml_escape(str(rep.get('subtitulo') or '')), est['Normal']), Spacer(1, 6)]
    for sec in rep.get('secciones', []):
        story.append(Paragraph(xml_escape(str(sec.get('titulo') or '')), h2))
        cols = sec.get('cols', [])
        if not cols:
            continue
        filas = [[Paragraph(xml_escape(str(c.get('t', ''))), cab) for c in cols]]
        pesos = [max(6, len(str(c.get('t', '')))) for c in cols]
        for datos in sec.get('filas', []):
            linea = []
            for j, crudo in enumerate(datos):
                col = cols[j] if j < len(cols) else {}
                v, n = _celda(crudo, col)
                txt = _fmt(v, n)
                if j < len(pesos):
                    pesos[j] = max(pesos[j], min(len(txt), 45))
                linea.append(Paragraph(xml_escape(txt), peqd if n else peq))
            filas.append(linea)
        total = float(sum(pesos)) or 1.0
        t = Table(filas, colWidths=[ancho * p / total for p in pesos], repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), azul),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#EEF3FD')]),
            ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#C5D2EC')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
        story.append(t)
        if len(sec.get('filas', [])) == 0:
            story.append(Paragraph('Sin datos en este período.', peq))
    doc.build(story)


# ---------------------------------------------------------------- servidor
ESTADO = {'ultimo_ping': 0.0, 'visto': False, 'cerrar_en': None, 'dialogo': False}


class Manejador(BaseHTTPRequestHandler):
    server_version = 'IBD-TECH'

    def log_message(self, *a):
        pass

    def _enviar(self, codigo, cuerpo, tipo='application/json; charset=utf-8'):
        if not isinstance(cuerpo, (bytes, bytearray)):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode('utf-8')
        self.send_response(codigo)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(cuerpo)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(cuerpo)

    def _cuerpo(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > 80 * 1024 * 1024:
            raise ValueError('Datos demasiado grandes.')
        crudo = self.rfile.read(n) if n else b''
        return json.loads(crudo.decode('utf-8')) if crudo else {}

    def do_GET(self):
        ruta = self.path.split('?')[0]
        try:
            if ruta in ('/', '/index.html'):
                with open(os.path.join(WEB, 'index.html'), 'r', encoding='utf-8') as f:
                    html = f.read().replace('@@TOKEN@@', TOKEN).replace('@@VERSION@@', VERSION)
                return self._enviar(200, html.encode('utf-8'), 'text/html; charset=utf-8')
            if ruta == '/favicon.ico':
                with open(os.path.join(WEB, 'favicon.ico'), 'rb') as f:
                    return self._enviar(200, f.read(), 'image/x-icon')
            if ruta == '/api/identidad':
                return self._enviar(200, {'app': APP})
            if ruta.startswith('/api/'):
                if self.headers.get('X-Token') != TOKEN:
                    return self._enviar(403, {'ok': False, 'error': 'No autorizado'})
                return self._enviar(200, self._api(ruta[5:], None))
            return self._enviar(404, {'ok': False, 'error': 'No encontrado'})
        except Exception as e:
            registrar_error(traceback.format_exc())
            return self._enviar(200, {'ok': False, 'error': str(e)})

    def do_POST(self):
        ruta = self.path.split('?')[0]
        try:
            cuerpo = self._cuerpo()
            if ruta == '/api/cerrar':  # lo envía el navegador al cerrarse (sin cabeceras)
                if cuerpo.get('token') == TOKEN:
                    ESTADO['cerrar_en'] = time.time() + 4
                return self._enviar(200, {'ok': True})
            if not ruta.startswith('/api/') or self.headers.get('X-Token') != TOKEN:
                return self._enviar(403, {'ok': False, 'error': 'No autorizado'})
            return self._enviar(200, self._api(ruta[5:], cuerpo))
        except Exception as e:
            registrar_error(traceback.format_exc())
            return self._enviar(200, {'ok': False, 'error': str(e)})

    def _api(self, ruta, b):
        b = b or {}
        if ruta == 'ping':
            ESTADO['ultimo_ping'] = time.time()
            ESTADO['visto'] = True
            ESTADO['cerrar_en'] = None
            return {'ok': True}
        if ruta == 'estado':
            cfg = leer_config()
            publica = {k: v for k, v in cfg.items() if k != 'sync'}
            return {'ok': True, 'data': leer_datos(), 'config': publica, 'version': VERSION,
                    'rutas': {'datos': DATA_DIR, 'reportes': cfg['reportes_dir'], 'respaldos': cfg['respaldos_dir']}}
        if ruta == 'guardar':
            d = b.get('data')
            if not isinstance(d, dict):
                raise ValueError('Datos inválidos.')
            guardar_datos(d)
            return {'ok': True}
        if ruta == 'respaldo/lista':
            r = listar_respaldos()
            r['ok'] = True
            return r
        if ruta == 'respaldo/crear':
            r = crear_respaldo(auto=False)
            r['ok'] = True
            return r
        if ruta == 'respaldo/carpeta':
            cfg = leer_config()
            escrita = (b.get('ruta') or '').strip().strip('"')
            if escrita:      # la ruta se escribió a mano
                nueva = os.path.abspath(os.path.expandvars(os.path.expanduser(escrita)))
            else:
                try:
                    nueva = elegir_carpeta(cfg['respaldos_dir'])
                except Exception:
                    registrar_error('No se pudo abrir la ventana de carpetas: ' + traceback.format_exc())
                    return {'ok': False, 'error': 'No se pudo abrir la ventana para elegir carpeta. '
                            'Usa el botón «Escribir la ruta…».'}
                if not nueva:
                    return {'ok': True, 'cancelado': True}
            try:             # prueba real: crear la carpeta y escribir un archivito
                os.makedirs(nueva, exist_ok=True)
                prueba = os.path.join(nueva, '.prueba_ibd')
                with open(prueba, 'w', encoding='utf-8') as f:
                    f.write('ok')
                os.remove(prueba)
            except Exception as e:
                return {'ok': False, 'error': 'No se puede guardar en esa carpeta. ' + _explicar(e)}
            cfg['respaldos_dir'] = nueva
            guardar_config(cfg)
            return {'ok': True, 'carpeta': nueva}
        if ruta == 'respaldo/elegir_archivo':
            cfg = leer_config()
            ruta_arch = elegir_archivo(cfg['respaldos_dir'])
            return {'ok': True, 'ruta': ruta_arch, 'cancelado': not ruta_arch}
        if ruta == 'respaldo/restaurar':
            restaurar(b.get('nombre'), b.get('ruta'))
            return {'ok': True}
        if ruta == 'config':
            cfg = leer_config()
            if 'auto' in b:
                cfg['auto'] = bool(b['auto'])
            if 'mantener' in b:
                cfg['mantener'] = max(1, min(999, int(b['mantener'] or 30)))
            guardar_config(cfg)
            return {'ok': True, 'config': cfg}
        if ruta == 'sync/get':
            return {'ok': True, 'cfg': leer_config().get('sync') or None}
        if ruta == 'sync/set':
            cfg = leer_config()
            cfg['sync'] = b.get('cfg') if isinstance(b.get('cfg'), dict) else {}
            guardar_config(cfg)
            return {'ok': True}
        if ruta == 'exportar':
            return {'ok': True, 'ruta': exportar(b.get('formato'), b.get('reporte') or {})}
        if ruta == 'abrir':
            abrir_ruta(b.get('ruta') or '')
            return {'ok': True}
        raise ValueError('Función desconocida: ' + ruta)


# ---------------------------------------------------------------- ventana
def buscar_navegador():
    candidatos = []
    for var in ('ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData'):
        base = os.environ.get(var)
        if base:
            candidatos.append(os.path.join(base, 'Microsoft', 'Edge', 'Application', 'msedge.exe'))
    for var in ('ProgramFiles', 'ProgramFiles(x86)', 'LocalAppData'):
        base = os.environ.get(var)
        if base:
            candidatos.append(os.path.join(base, 'Google', 'Chrome', 'Application', 'chrome.exe'))
    for c in candidatos:
        if os.path.exists(c):
            return c
    return None


def abrir_ventana(url):
    if SIN_VENTANA:
        return
    nav = buscar_navegador()
    if nav:
        try:
            subprocess.Popen([nav, '--app=' + url, '--window-size=1180,820', '--no-first-run',
                              '--no-default-browser-check',
                              '--user-data-dir=' + os.path.join(DATA_DIR, 'perfil')])
            return
        except OSError:
            registrar_error('No se pudo abrir ' + nav)
    webbrowser.open(url)


def ya_esta_corriendo():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/api/identidad' % PUERTO, timeout=1.5) as r:
            return json.loads(r.read().decode('utf-8')).get('app') == APP
    except Exception:
        return False


def salir():
    try:
        respaldo_auto_si_toca()
    finally:
        os._exit(0)


def vigilante():
    ultimo_chequeo = 0.0
    while True:
        time.sleep(1)
        ahora = time.time()
        if ESTADO['cerrar_en'] and ahora >= ESTADO['cerrar_en']:
            salir()
        if ESTADO['visto'] and not ESTADO.get('dialogo') and ahora - ESTADO['ultimo_ping'] > 600:
            salir()
        if not ESTADO['visto'] and ahora - INICIO > 120:
            salir()
        if ahora - ultimo_chequeo > 1200:
            ultimo_chequeo = ahora
            respaldo_auto_si_toca()


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    if ya_esta_corriendo():
        abrir_ventana('http://127.0.0.1:%d/' % PUERTO)
        return
    try:
        srv = ThreadingHTTPServer(('127.0.0.1', PUERTO), Manejador)
    except OSError:
        srv = ThreadingHTTPServer(('127.0.0.1', 0), Manejador)
    srv.daemon_threads = True
    puerto = srv.server_address[1]
    threading.Thread(target=respaldo_auto_si_toca, daemon=True).start()
    threading.Thread(target=vigilante, daemon=True).start()
    abrir_ventana('http://127.0.0.1:%d/' % puerto)
    srv.serve_forever()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        registrar_error(traceback.format_exc())
        raise
