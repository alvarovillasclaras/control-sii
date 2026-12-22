"""Descarga de la AEAT: lanza el motor (motor/descargar.ps1) y resume el resultado."""
import json
import os
import re
import subprocess
import sys
from datetime import date

from controlsii import config as C
from controlsii import ui
from controlsii.sistema import POWERSHELL, TASKKILL

MOTOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motor')

FASES = {'censo': 'comprobando que está en el SII', 'guardando': 'guardando los ficheros',
         'firma': 'probando la firma del certificado (si pide iniciar sesión, hazlo)'}


def _dur(seg):
    seg = int(seg)
    return f'{seg // 60} min {seg % 60:02d} s' if seg >= 60 else f'{seg} s'


class Progreso:
    """Pinta el avance de la descarga a partir de los eventos '@@{json}' que escribe descargar.ps1 -Eventos:
    una barra para la sociedad en curso, otra para el total, y una línea fija por cada sociedad terminada."""

    def __init__(self, consola):
        from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
        self.c = consola
        self.p = Progress(SpinnerColumn(style='#5f87af'), TextColumn('{task.description}', markup=True),
                          BarColumn(bar_width=30, style='grey23', complete_style='#5f87af', finished_style='green'),
                          TextColumn('{task.fields[detalle]}', markup=True), TimeElapsedColumn(),
                          console=consola, transient=True)
        self.total = self.soc = None
        self.nombres, self.inicio = {}, {}
        self.n = 0

    def __enter__(self):
        self.p.__enter__()
        return self

    def __exit__(self, *a):
        self.p.__exit__(*a)

    def evento(self, e):
        import time
        t = e.get('tipo')
        if t == 'inicio':
            self.n = int(e.get('sociedades') or 0)
            self.total = self.p.add_task('[bold]Total[/]', total=max(self.n, 1), detalle=f'0 de {self.n} sociedades')
        elif t == 'espera':
            self.c.print('  ' + texto_espera(e))
        elif t == 'sociedad':
            nif = e.get('nif')
            self.nombres[nif] = e.get('nombre') or nif
            self.inicio[nif] = time.time()
            nombre = self.nombres[nif][:34]
            if self.soc is not None:
                self.p.remove_task(self.soc)
            self.soc = self.p.add_task(f'{e.get("i")}/{e.get("n")} {nombre}', total=None, detalle='')
        elif t in ('fase', 'paso') and self.soc is not None:
            fase = e.get('fase')
            if t == 'paso':
                self.p.update(self.soc, total=e.get('total'), completed=e.get('hecho'), detalle=f'[dim]{texto_fase(e)}[/]')
            else:
                self.p.update(self.soc, total=None, completed=0, detalle=f'[dim]{texto_fase(e)}[/]')
        elif t == 'fin_sociedad':
            nif = e.get('nif')
            self.c.print('  ' + linea_fin(e, self.nombres.get(nif, nif), time.time() - self.inicio.get(nif, time.time())))
            if self.soc is not None:
                self.p.remove_task(self.soc)
                self.soc = None
            if self.total is not None:
                self.p.advance(self.total)
                hechas = int(self.p.tasks[[x.id for x in self.p.tasks].index(self.total)].completed)
                self.p.update(self.total, detalle=f'{hechas} de {self.n} sociedades')
        elif t == 'consolidado':
            self.soc = self.p.add_task('Consolidado', total=None, detalle='[dim]juntando todas las sociedades: CSV y Excel[/]')


def linea_fin(e, nombre, segundos):
    """Línea fija de una sociedad terminada: marca de estado, nombre y lo descargado (marcado de Rich)."""
    nombre = ui.escape(f'{str(nombre)[:40]:<40}')
    est = e.get('estado')
    if est == 'SIN CERTIFICADO':
        return f'[red]✗[/] {nombre}  [red]sin certificado[/]'
    if est == 'SIN CONEXION':
        return f'[red]✗[/] {nombre}  [red]sin conexión con la AEAT[/]'
    if est == 'NO ESTA EN EL SII':
        return f'[grey50]–[/] {nombre}  [grey62]fuera del SII: no se descarga[/]'
    reg = int(e.get('registros') or 0)
    meses = int(e.get('periodos') or 0)
    txt = f'{meses} {"mes" if meses == 1 else "meses"} · {_n(reg)} facturas' if meses else 'nada pendiente'
    n = int(e.get('errores') or 0)
    marca = '[green]✓[/]' if not n else '[yellow]⚠[/]'
    extra = '' if not n else f'  [yellow]{n} {"aviso" if n == 1 else "avisos"}[/]'
    return f'{marca} {nombre}  [grey62]{txt} · {_dur(segundos)}[/]{extra}'


def texto_fase(e):
    """Qué está haciendo ahora la sociedad en curso (eventos 'fase' y 'paso')."""
    fase = e.get('fase')
    if e.get('tipo') == 'paso':
        txt = {'proveedores': 'facturas de proveedores', 'libros': 'libros'}.get(fase, fase)
        return f'{txt} · {e.get("periodo", "")} · {e.get("hecho")}/{e.get("total")}'
    return FASES.get(fase, fase)


def texto_espera(e, marcado=True):
    """La espera de los certificados: con la marca de Rich para la consola, o en texto llano para la ventana."""
    t = (f'No hay ningún certificado en Windows (¿gestor de certificados cerrado?). '
         f'Vuelvo a mirar cada {e.get("minutos")} min, hasta las {e.get("hasta")}')
    return f'[yellow]⚠[/] {t}' if marcado else t + '.'


def _parar(p):
    """Para el motor y lo que haya lanzado (los Python de cada sociedad). Corre sin consola, así que Ctrl-C no le
    llega: sin esto seguía descargando por detrás y la siguiente descarga decía «ya hay otra en curso». Cortarlo es
    seguro: cada fichero se copia a su sitio de una vez (sii_actualizar.publicar) y el candado de un proceso que ya no
    existe se ignora."""
    if p.poll() is not None:
        return
    try:
        subprocess.run([TASKKILL, '/PID', str(p.pid), '/T', '/F'], capture_output=True, timeout=30,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.SubprocessError):
        p.kill()


def lanzar(args, env, al_evento):
    """Ejecuta el motor y pasa cada evento '@@{json}' a al_evento. Devuelve (código, otras líneas): las que no
    son eventos (errores de PowerShell), para enseñarlas al final. Si se corta (Ctrl-C, la pantalla que se cierra),
    para también el motor."""
    otras = []
    p = subprocess.Popen(args + ['-Eventos'], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        for linea in iter(p.stdout.readline, b''):
            t = linea.decode('utf-8', errors='replace').rstrip()
            if t.startswith('@@'):
                try:
                    al_evento(json.loads(t[2:]))
                except ValueError:
                    pass
            elif t.strip():
                otras.append(t)
    except BaseException:
        _parar(p)
        raise
    return p.wait(), otras


def _lanzar(args, env):
    """Ejecuta el motor y pinta el progreso en la consola."""
    with Progreso(ui.consola) as prog:
        cod, otras = lanzar(args, env, prog.evento)
    for t in otras[-15:]:
        ui.info(t)
    return cod


def _estado_path():
    return os.path.join(C.DIR_APP, 'estado.json')


def _leer_estado():
    try:
        with open(_estado_path(), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _guardar_estado(e):
    os.makedirs(C.DIR_APP, exist_ok=True)
    with open(_estado_path(), 'w', encoding='utf-8') as f:
        json.dump(e, f, ensure_ascii=False, indent=2)


def meses_a_revisar(cfg, hoy=None):
    """Meses ya cerrados que se vuelven a descargar por si hubo cambios tardíos. La primera descarga de cada mes
    es una revisión profunda (revision_profunda_meses, 12 por defecto); el resto, revisar_meses (1)."""
    mes = (hoy or date.today()).strftime('%Y-%m')
    if _leer_estado().get('revision_profunda') != mes:
        return int(cfg.get('revision_profunda_meses', 12)), True
    return int(cfg.get('revisar_meses', 1)), False


def ruta_resultado(cfg):
    logs = cfg['rutas'].get('logs') or 'logs'
    if not os.path.isabs(logs):
        logs = os.path.join(os.path.dirname(C.ruta_config()), logs)
    return os.path.join(logs, 'ultimo_resultado.json')


ultimo = None  # resultado de la última descarga (para el aviso de Windows)


def preparar(cfg, nifs=None, todo=False, programada=False):
    """Orden para el motor. Devuelve (args, env, revisar, profunda)."""
    revisar, profunda = meses_a_revisar(cfg)
    C.sincronizar_sociedades(cfg)
    args = [POWERSHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(MOTOR, 'descargar.ps1'),
            '-Python', sys.executable, '-Revisar', str(revisar)]
    if nifs:
        args += ['-Nif', ','.join(nifs)]  # con -File, PowerShell no recibe bien varios valores sueltos
    if todo:
        args.append('-Todo')
    if programada and not cfg.get('espera_certificados_min'):
        args += ['-EsperaCertificadosMin', '0']
    env = dict(os.environ, SII_CONFIG=C.ruta_config(), PYTHONIOENCODING='utf-8')
    return args, env, revisar, profunda


def cerrar(cfg, profunda, nifs=None):
    """Lee el resultado que deja el motor y anota la revisión profunda del mes. Devuelve el resultado (o None)."""
    res = None
    try:
        with open(ruta_resultado(cfg), encoding='utf-8-sig') as f:
            res = json.load(f)
    except (OSError, ValueError):
        pass
    if res is not None and profunda and not res.get('error_general') and not nifs:
        e = _leer_estado()
        e['revision_profunda'] = date.today().strftime('%Y-%m')
        _guardar_estado(e)
    global ultimo
    ultimo = res
    if res is not None:
        from controlsii import equipo
        from controlsii import indice
        equipo.publicar(cfg, resultado=res)  # para los ordenadores que consultan esta carpeta
        indice.preparar_en_segundo_plano(cfg)  # el índice de las pantallas, al día con lo que se acaba de descargar
    return res


def ejecutar(cfg, nifs=None, todo=False, programada=False):
    """Lanza la descarga y muestra el resumen. Devuelve el código de salida (0 = todo bien)."""
    args, env, revisar, profunda = preparar(cfg, nifs, todo, programada)
    ui.titulo('Descarga de Hacienda (SII)', 'Solo consulta: no se envía ni se modifica nada en la AEAT.')
    if profunda:
        ui.info(f'Primera descarga del mes: también se repasan los {revisar} últimos meses cerrados.')
    ui.texto()
    from controlsii import equipo
    with equipo.descargando(cfg):  # el candado de la carpeta, para el resto del equipo
        cod = _lanzar(args, env)
        res = cerrar(cfg, profunda, nifs)
    resumen(res, cfg)
    return cod


ESTADOS = {  # estado del motor -> (marca, color, texto); el mismo nombre en todas las pantallas
    'OK': ('✓', 'green', 'correcta'),
    'NO ESTA EN EL SII': ('–', 'grey50', 'fuera del SII'),
    'CON ERRORES': ('⚠', 'yellow', 'con avisos'),
    'ERROR': ('✗', 'red', 'con error'),
    'SIN CERTIFICADO': ('✗', 'red', 'sin certificado'),
    'SIN CONEXION': ('✗', 'red', 'sin conexión'),
    'NO DESCARGADA': ('–', 'grey50', 'sin descargar'),  # la descarga se detuvo antes de llegar a ella
}
PLURALES = {'correcta': 'correctas', 'con avisos': 'con avisos', 'fuera del SII': 'fuera del SII',
            'con error': 'con error', 'sin certificado': 'sin certificado', 'sin conexión': 'sin conexión',
            'sin descargar': 'sin descargar'}


def consejo_conexion(res):
    """Qué hacer cuando no se abre la conexión segura con la AEAT, según la firma de prueba que hace el motor con la
    clave del certificado (res['firma']: resultado 'ok', 'fallo' o 'sin respuesta', y el proveedor que la guarda)."""
    f = (res or {}).get('firma') or {}
    donde = '«%s»' % f['proveedor'] if f.get('proveedor') else 'el programa que guarda tus certificados'
    if f.get('resultado') == 'ok':
        return ('La clave del certificado firma bien, así que el fallo parece de la AEAT o de la red: '
                'vuelve a lanzar la descarga dentro de un rato.')
    if f.get('resultado') == 'sin respuesta':
        return (f'La clave del certificado está en {donde}, que no ha contestado: puede que esté esperando a que '
                'inicies sesión. Hazlo y vuelve a lanzar la descarga.')
    if f.get('resultado') == 'fallo':
        return (f'La clave del certificado está en {donde} y no ha podido firmar. Si es un gestor de certificados, '
                'ábrelo, comprueba que tienes la sesión iniciada y vuelve a lanzar la descarga.')
    return ('Si usas un gestor de certificados, ábrelo, comprueba que tienes la sesión iniciada y vuelve a lanzar '
            'la descarga.')


# ------------------------------------------------------------------ los avisos, en claro
# Los avisos de cada sociedad son los textos que escribe descargar.ps1 en ultimo_resultado.json (s['errores'] y
# s['no_copiados']). Aquí se dicen con palabras de cualquiera y con qué hacer; el texto técnico sigue en el registro.
_RE_MES = re.compile(r'^Facturas (recibidas|emitidas) (\d{4}/\d{2}): ?(.*)$', re.S | re.I)
_RE_PROV_MES = re.compile(r'^(\d{4})/(\d{2}): ?(.*)$', re.S)
_RE_PROV_FICHERO = re.compile(r'^P_(\d{4})_(\d{2})_[^:]*: ?(.*)$', re.S)
_RE_NO_COPIADO = re.compile(r'^(.*?\.(?:xlsx|csv|json)) \((.*)\)$', re.S | re.I)
_RE_EN_USO = re.compile(r'WinError (?:5|32)\b|acceso denegado|access is denied|otro proceso|another process', re.I)
_RE_LOG = re.compile(r'^sii_[0-9_-]+\.log$')
_PASAJERO = 'suele ser pasajero: vuelve a descargar dentro de un rato'
_ENVIAR = 'si se repite, usa «Enviar un problema»'
_CAUSAS = [  # (patrón del texto técnico, qué ha pasado, qué hacer, si falló al leer lo bajado); vale el primero que encaje
    # el código HTTP que pone sii_actualizar.motivo_descarga, antes que nada: es lo que de verdad ha contestado la AEAT
    (r'^http 5\d\d', 'la AEAT ha dado un error en su servidor', _PASAJERO, False),
    (r'^http 40[13]\b', 'la AEAT no ha aceptado el certificado para esta consulta',
     'comprueba que el certificado es de la sociedad o de alguien apoderado para el SII', False),
    (r'^http 429\b', 'la AEAT ha pedido que se espere: demasiadas consultas seguidas',
     'espera un rato antes de volver a descargar', False),
    (r'canal seguro|\bssl\b|\btls\b|secure channel', 'no se ha podido abrir la conexión segura con la AEAT',
     'vuelve a descargar dentro de un rato; si se repite, abre tu gestor de certificados y comprueba la sesión', False),
    (r'tiempo de espera|timed out|timeout|time-out', 'la AEAT ha tardado demasiado en contestar', _PASAJERO, False),
    (r'resolver el nombre|could not be resolved|no such host', 'no se ha encontrado la sede de la AEAT',
     'comprueba la conexión a internet y vuelve a descargar', False),
    (r'conectar con el servidor|conexi[oó]n ya que|unable to connect|could be made|conexi[oó]n subyacente|'
     r'underlying connection|forzado la interrupci|forcibly closed|terminado la conexi|connection was closed',
     'se ha cortado la conexión con la AEAT', _PASAJERO, False),
    (r'registros de otro titular o periodo', 'trae registros de otra sociedad o de otro mes',
     'si la sociedad cambió de NIF (por ejemplo, de S.L. a S.A.), añade el anterior en la configuración, como explica '
     'la guía', True),
    (r'\bzip\b', 'el fichero estaba dañado', 'vuelve a descargar; ' + _ENVIAR, True),
    (r'is not in list', 'el fichero viene con otras columnas', 'usa «Enviar un problema»', True),
    (r'50 paginas', 'en ese mes hay más facturas de las que la AEAT da de una vez', 'usa «Enviar un problema»', False),
]


def _causa(texto):
    """(qué ha pasado, qué hacer, si falló al leer, texto técnico): el texto, solo si no se sabe qué quiere decir."""
    for patron, que, hacer, al_leer in _CAUSAS:
        if re.search(patron, texto, re.I):
            return que, hacer, al_leer, None
    return None, None, False, _corto(texto)


def _mayuscula(t):
    return t[:1].upper() + t[1:]


def _corto(texto, n=160):
    t = ' '.join(str(texto).split())
    return t if len(t) <= n else t[:n - 1].rstrip() + '…'


def _lista(cosas, maximo=6):
    """'a', 'a y b', 'a, b y c'; con más de «maximo», las primeras y 'y N más'."""
    cosas = list(cosas)
    if len(cosas) > maximo:
        cosas = cosas[:maximo - 1] + ['%d más' % (len(cosas) - maximo + 1)]
    return cosas[0] if len(cosas) == 1 else ', '.join(cosas[:-1]) + ' y ' + cosas[-1]


def _libros(meses):
    """[('recibidas', '2026/11'), ('emitidas', '2026/11')] -> 'recibidas de 2026/11 y las emitidas de 2026/11'."""
    por = {}
    for libro, per in meses:
        por.setdefault(libro, []).append(per)
    orden = sorted(por, key=lambda libro: libro != 'recibidas')  # las recibidas primero, como las pide el motor
    return ' y las '.join('%s de %s' % (libro, _lista(sorted(set(por[libro])))) for libro in orden)


def _por_que(causa, otro='vuelve a descargar más tarde y, ' + _ENVIAR):
    """El final de una frase de explicar(): el motivo (': qué ha pasado.', o ' (texto técnico).' si no se sabe qué
    quiere decir) y qué hacer (con un motivo desconocido, «otro»)."""
    que, hacer, _, tecnico = causa
    if que:
        return ': %s.' % que, hacer
    return ' ([grey62]%s[/]).' % ui.escape(tecnico), otro


def explicar(s):
    """Qué le ha pasado a una sociedad (s, una del resultado del motor), en frases para cualquiera y con qué hacer:
    sus avisos agrupados por tipo y causa, y los ficheros que no se han podido sustituir. Lista de frases con marcado
    de Rich, vacía si no hay nada que contar."""
    if s.get('estado') == 'NO ESTA EN EL SII':
        return ['La AEAT no la tiene dada de alta en el SII, así que no se descarga. Si no va a estarlo, quítala en '
                '«Volver a configurar».']
    antes, bajar, leer, prov, despues = [], {}, {}, {}, []
    for e in (str(x) for x in s.get('errores') or []):
        m = _RE_MES.match(e)
        if m:
            causa = _causa(m.group(3))
            (leer if causa[2] else bajar).setdefault(causa, []).append((m.group(1).lower(), m.group(2)))
        elif e.startswith('Proveedores: '):
            t = e[len('Proveedores: '):]
            m = _RE_PROV_MES.match(t) or _RE_PROV_FICHERO.match(t)  # «2026/11: …» o «P_2026_11_….xml: …»
            mes, t = ('%s/%s' % m.groups()[:2], m.group(3)) if m else (None, t)
            prov.setdefault(_causa(t), []).append(mes)
        elif e.startswith('La AEAT dice que no está en el censo del SII'):
            antes.append('La AEAT dice que ya no está en el censo del SII (¿se ha dado de baja?). Se han pedido sus '
                         'libros, pero no las facturas de sus proveedores.')
        elif e.startswith('No hay certificado vigente'):
            antes.append('No hay en Windows un certificado vigente suyo con la clave privada. Si usas un gestor de '
                         'certificados, ábrelo antes de descargar.')
        elif e.startswith('sii_actualizar.py aplicar ha fallado'):
            lineas = [x for x in e.split(':', 1)[-1].splitlines() if x.strip()]
            tecnico = ' ([grey62]%s[/])' % ui.escape(_corto(lineas[-1])) if lineas else ''
            despues.append('No se ha podido guardar lo descargado, así que sus ficheros siguen como estaban%s. %s.'
                           % (tecnico, _mayuscula(_ENVIAR)))
        else:  # «Sin conexión» (ya en claro, con el código de Windows) y lo que no se conozca: tal cual
            despues.append(ui.escape(e))
    frases = list(antes)
    for causa, meses in bajar.items():
        por_que, hacer = _por_que(causa)
        frases.append('No se han podido bajar las facturas %s%s Se quedan como estaban. %s.'
                      % (_libros(meses), por_que, _mayuscula(hacer)))
    for causa, meses in leer.items():
        por_que, hacer = _por_que(causa, _ENVIAR)
        frases.append('Lo que ha devuelto la AEAT de las facturas %s no se ha guardado%s %s.'
                      % (_libros(meses), por_que, _mayuscula(hacer)))
    for causa, meses in prov.items():
        por_que, hacer = _por_que(causa, _ENVIAR)
        en = [x for x in meses if x]
        frases.append('No se han podido leer las facturas que le han declarado sus proveedores%s%s Se conserva lo que '
                      'ya había. %s.' % (' en ' + _lista(sorted(set(en))) if en else '', por_que, _mayuscula(hacer)))
    frases += despues
    en_uso, otros = [], []
    for e in (str(x) for x in s.get('no_copiados') or []):
        m = _RE_NO_COPIADO.match(e)
        fichero, error = m.groups() if m else (e, '')
        nombre = re.split(r'[\\/]', fichero)[-1]
        if _RE_EN_USO.search(error):
            en_uso.append(nombre)
        else:
            otros.append((nombre, error))
    if en_uso:
        frases.append(('No se ha podido sustituir %s: estaba abierto o en uso. Ciérralo; se pondrá al día en la '
                       'siguiente descarga.' if len(en_uso) == 1 else
                       'No se han podido sustituir %s: estaban abiertos o en uso. Ciérralos; se pondrán al día en la '
                       'siguiente descarga.') % ui.escape(_lista(en_uso)))
    for nombre, error in otros:
        frases.append('No se ha podido sustituir %s%s. Se pondrá al día en la siguiente descarga; %s.' % (
            ui.escape(nombre), ' ([grey62]%s[/])' % ui.escape(_corto(error)) if error else '', _ENVIAR))
    return frases


def agrupar(socs):
    """[(frases, sociedades)]: qué ha pasado (explicar) y a cuáles. Las que tienen los mismos avisos van juntas: si
    falla la AEAT, suelen ser todas."""
    grupos = {}
    for s in socs:
        frases = explicar(s)
        if frases:
            grupos.setdefault(tuple(frases), []).append(s)
    return list(grupos.items())


def quienes(ss, total):
    """'Las 14 sociedades' si son todas las de la descarga (total); si no, sus nombres."""
    nombres = [str(x.get('sociedad') or x.get('nif')) for x in ss]
    return 'Las %d sociedades' % len(ss) if len(ss) == total > 1 else _lista(nombres, len(nombres))


def explicar_consolidado(texto):
    """El aviso del consolidado (res['consolidado'] del motor, cuando no es 'OK' ni 'Sin cambios'), en claro."""
    t = str(texto or '')
    m = re.match(r'^No se ha podido copiar (.*) \(abierto\?\)', t, re.S)
    if m:
        n = [x.strip() for x in m.group(1).split(',') if x.strip()]
        return (('No se ha podido sustituir %s: estaba abierto o en uso. Ciérralo; se pondrá al día en la siguiente '
                 'descarga.' if len(n) == 1 else
                 'No se han podido sustituir %s: estaban abiertos o en uso. Ciérralos; se pondrán al día en la '
                 'siguiente descarga.') % ui.escape(_lista(n)))
    m = re.match(r'^Los CSV estan al dia, pero SII_Consolidado\.xlsx ha fallado: (.*)$', t, re.S)
    if m:
        return ('Los CSV del consolidado están al día, pero SII_Consolidado.xlsx no se ha podido escribir '
                '([grey62]%s[/]); %s.' % (ui.escape(_corto(m.group(1))), _ENVIAR))
    if t.startswith('ERROR:'):
        lineas = [x for x in t[len('ERROR:'):].splitlines() if x.strip()]
        return ('No se ha podido hacer el consolidado%s. Los ficheros de cada sociedad sí están al día; %s.'
                % (' ([grey62]%s[/])' % ui.escape(_corto(lineas[-1])) if lineas else '', _ENVIAR))
    return ui.escape(t)


def registro_ultimo(cfg, res=None, exacto=False):
    """El registro de la última descarga de este ordenador (logs\\sii_….log), o None. Solo un sii_*.log de su carpeta
    de registros, nunca otra ruta. Con exacto, solo el que nombra el resultado; si no, también el más reciente."""
    carpeta = os.path.dirname(ruta_resultado({'rutas': (cfg or {}).get('rutas') or {}}))
    if res is None:
        try:
            with open(os.path.join(carpeta, 'ultimo_resultado.json'), encoding='utf-8-sig') as f:
                res = json.load(f)
        except (OSError, ValueError):
            res = {}
    nombre = re.split(r'[\\/]', str((res or {}).get('log') or ''))[-1]
    if _RE_LOG.match(nombre) and os.path.isfile(os.path.join(carpeta, nombre)):
        return os.path.join(carpeta, nombre)
    if exacto:
        return None
    try:
        logs = [f for f in os.listdir(carpeta) if _RE_LOG.match(f)]
    except OSError:
        return None
    return os.path.join(carpeta, max(logs, key=lambda f: os.path.getmtime(os.path.join(carpeta, f)))) if logs else None


def _n(x):
    return f'{int(x):,}'.replace(',', '.')


def estado(e):
    m, color, txt = ESTADOS.get(e, ('⚠', 'yellow', str(e or '').lower()))
    return f'[{color}]{m}[/] {txt}'


def recuento(socs):
    """'13 correctas · 1 con avisos · 1 fuera del SII', en el orden de ESTADOS y con plurales bien puestos."""
    cuenta = {}
    for x in socs:
        cuenta[x.get('estado')] = cuenta.get(x.get('estado'), 0) + 1
    partes = []
    for k in list(ESTADOS) + [k for k in cuenta if k not in ESTADOS]:
        if cuenta.get(k):
            m, color, txt = ESTADOS.get(k, ('⚠', 'yellow', str(k).lower()))
            partes.append(f'[{color}]{cuenta[k]} {txt if cuenta[k] == 1 else PLURALES.get(txt, txt)}[/]')
    return '  [grey62]·[/]  '.join(partes) or '[grey62]sin sociedades[/]'


def resumen(res, cfg):
    ui.titulo('Resultado')
    if res is None:
        ui.error('La descarga no ha dejado resumen. Revisa los mensajes de arriba')
        return
    if res.get('error_general'):
        ui.error(ui.escape(str(res['error_general'])))
        if res.get('detenida'):
            ui.info(ui.escape(consejo_conexion(res)))
        elif 'certificado' in res['error_general'].lower():
            ui.info('Si usas un gestor de certificados, ábrelo y vuelve a lanzar la descarga.')
    socs = res.get('sociedades', [])
    filas = []
    for s in socs:
        pers = s.get('periodos') or []
        prov = s.get('proveedores') or {}
        filas.append([ui.escape(str(s.get('sociedad') or s.get('nif'))), estado(s.get('estado')), len(pers) or '–',
                      _n(sum(int(p.get('registros') or 0) for p in pers)) if pers else '–',
                      _n(prov.get('registros') or 0) if prov else '–'])
    if filas:
        ui.consola.print()
        ui.tabla(['Sociedad', 'Estado', 'Meses', 'Facturas', 'Proveedores'], filas, {2: 'right', 3: 'right', 4: 'right'})
        total = sum(int(p.get('registros') or 0) for x in socs for p in (x.get('periodos') or []))
        ui.consola.print()
        ui.texto(f'{len(socs)} {"sociedad" if len(socs) == 1 else "sociedades"}  [grey62]·[/]  {recuento(socs)}'
                 f'  [grey62]·[/]  {_n(total)} facturas')
    grupos = agrupar(socs)
    if grupos:
        ui.consola.print()
    for frases, ss in grupos:
        if all(x.get('estado') == 'NO ESTA EN EL SII' for x in ss):
            marca = 'nada'  # no es un error
        elif any(x.get('estado') in ('ERROR', 'SIN CONEXION', 'SIN CERTIFICADO') for x in ss):
            marca = 'error'
        else:
            marca = 'aviso'
        ui.marca(marca, ui.escape(quienes(ss, len(socs))), tal_cual=True)  # «S.L.» con su punto
        for f in frases:
            ui.marca('nada', f, sangria=4)
    generales = []  # lo que no es de una sociedad, separado de lo que sí
    if not res.get('detenida') and any(s.get('estado') == 'SIN CONEXION' for s in socs):
        generales.append(lambda: ui.info(ui.escape('«Sin conexión»: no se ha podido abrir la conexión segura con la AEAT '
                                                   'con su certificado. ' + consejo_conexion(res))))
    if res.get('consolidado') and res['consolidado'] not in ('OK', 'Sin cambios'):
        generales.append(lambda: ui.aviso(explicar_consolidado(res['consolidado'])))
    if generales and grupos:
        ui.consola.print()
    for pintar in generales:
        pintar()
    ui.consola.print()
    pares = [('Ficheros', cfg['rutas']['descargas_aeat']), ('Duración', _dur(int(res.get('duracion_segundos') or 0)))]
    registro = registro_ultimo(cfg, res, exacto=True)
    if registro:  # el detalle técnico de cada aviso; en la ventana, también el botón «Abrir el registro»
        pares.append(('Registro', ui.escape(registro)))
    ui.campos(pares)
