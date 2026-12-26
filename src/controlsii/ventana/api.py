"""Lo que la ventana pide a Python (pywebview la expone como window.pywebview.api) y lo que Python le avisa.

La pantalla es HTML; la lógica es la de siempre. Los flujos con preguntas (comparar, la descarga automática y enviar un problema)
corren en un hilo con un PuenteWeb: lo que pintan con ui se convierte en HTML y cada pregunta llega a la ventana como
un formulario; la respuesta vuelve por responder(). La descarga avisa de cada paso con cs.evento().
"""
import argparse
from collections import OrderedDict
import io
import json
import os
import queue
import re
import threading
import time
from datetime import date, datetime
from decimal import Decimal

from rich.console import Console
from rich.terminal_theme import TerminalTheme
from rich.text import Text

from controlsii import __version__
from controlsii import config as C
from controlsii import ui
from controlsii.sistema import abrir
from controlsii.textos import dia, dia_y_hora, mayuscula

ANCHO = 110  # columnas del texto de los flujos


class Cancelado(BaseException):
    """La persona ha cancelado el flujo o ha cerrado la ventana (BaseException: ningún «except Exception» lo traga)."""


# ------------------------------------------------------------------ texto de consola → HTML
# Colores ANSI básicos para fondo claro (los demás vienen en RGB y se oscurecen si no se leen sobre blanco)
TEMA = TerminalTheme(
    (255, 255, 255), (20, 26, 35),
    [(20, 26, 35), (180, 35, 24), (46, 125, 79), (138, 83, 0), (31, 78, 121), (110, 60, 140), (20, 110, 120),
     (74, 85, 101)],
    [(74, 85, 101), (180, 35, 24), (46, 125, 79), (138, 83, 0), (31, 78, 121), (110, 60, 140), (20, 110, 120),
     (20, 26, 35)])


def _luminancia(r, g, b):
    def c(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)


def legible(hexa):
    """El mismo color, oscurecido hasta leerse sobre blanco (contraste 4,5:1)."""
    r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    while (1.05 / (_luminancia(r, g, b) + 0.05)) < 4.5 and (r or g or b):
        r, g, b = int(r * 0.9), int(g * 0.9), int(b * 0.9)
    return '#%02x%02x%02x' % (r, g, b)


def a_html(texto_ansi, ancho=ANCHO):
    """Texto con colores ANSI (lo que pinta ui) como HTML con estilos en línea, legible sobre fondo claro."""
    c = Console(record=True, file=io.StringIO(), width=ancho, force_terminal=True, color_system='truecolor')
    c.print(Text.from_ansi(texto_ansi.rstrip('\n')), end='', soft_wrap=True)
    h = c.export_html(inline_styles=True, code_format='{code}', theme=TEMA)
    return re.sub(r'(?<![-\w])color: (#[0-9a-fA-F]{6})', lambda m: 'color: ' + legible(m.group(1)), h)


def pintado(fn, ancho=ANCHO):
    """Lo que fn() pinta con ui, como HTML."""
    with ui.capturar(ancho) as buf:
        fn()
    return a_html(buf.getvalue(), ancho)


# ------------------------------------------------------------------ puente de los flujos
class PuenteWeb:
    """Hace de consola de un flujo que corre en otro hilo (lo mismo que el Puente de la pantalla completa). Lo que se
    pinta entre una pregunta y la siguiente es una «página»; el último título la encabeza."""

    def __init__(self, api, clave, ancho=ANCHO):
        self.api, self.clave, self.ancho = api, clave, ancho
        self.respuestas = queue.Queue()
        self.cancelado = False
        self.esperando = False
        self._cab = self._cab_pagina = self._ultima = ''
        self._primer_titulo = True  # el primero lo enseña ya la ventana, en la cabecera de la pantalla
        self._aviso = 0.0
        self.consola = ui.consola_texto(ancho, ui.Bufer(self._al_escribir))

    def _cuerpo(self):
        return self.consola.file.getvalue()

    def pagina(self):
        """Lo pintado desde la última pregunta, sin las líneas en blanco del principio (la que separaba el primer título,
        que la ventana ya pone en su cabecera, del texto se quedaría sola)."""
        return re.sub(r'\A(?:[ \t]*\n)+', '', self._cab_pagina + self._cuerpo())

    def pagina_final(self):
        return self.pagina() if self._cuerpo().strip() else (self._ultima or self.pagina())

    def cabecera(self, pintar, titulo=None):
        primero, self._primer_titulo = self._primer_titulo, False
        if primero and titulo and not self._cuerpo().strip():
            return  # el título del flujo ya está encima, en la cabecera de la ventana: no se repite
        c = ui.consola_texto(self.ancho)
        pintar(c)
        self._cab = c.file.getvalue()
        if self._cuerpo().strip():
            pintar(self.consola)
        else:
            self._cab_pagina += self._cab

    def _avisar(self, datos):
        if self.cancelado or self.api._cerrada:
            raise Cancelado
        self.api._js('cs.flujo', dict(datos, clave=self.clave))

    def _al_escribir(self):
        ahora = time.monotonic()
        if ahora - self._aviso > 0.3 and not self.esperando:
            self._aviso = ahora
            self._avisar({'tipo': 'pagina', 'html': a_html(self.pagina(), self.ancho)})

    def _esperar(self):
        while True:  # nunca sin límite: si se cierra la ventana, el hilo termina enseguida
            try:
                return self.respuestas.get(timeout=0.25)
            except queue.Empty:
                if self.cancelado or self.api._cerrada:
                    raise Cancelado from None

    def _preguntar(self, spec):
        self._ultima = self.pagina()
        self.esperando = True
        self._avisar({'tipo': 'pregunta', 'html': a_html(self._ultima, self.ancho), 'spec': spec})
        r = self._esperar()
        self.esperando = False
        if self.cancelado:
            raise Cancelado
        f = self.consola.file
        f.seek(0)
        f.truncate()
        self._cab_pagina = self._cab
        return r

    # ---- lo que llama ui
    def preguntar(self, pregunta, defecto, largo=False):
        return str(self._preguntar({'tipo': 'texto', 'pregunta': pregunta, 'defecto': '' if defecto is None else str(defecto),
                                    'largo': bool(largo)}))

    def si_no(self, pregunta, defecto):
        return bool(self._preguntar({'tipo': 'si_no', 'pregunta': pregunta, 'defecto': bool(defecto)}))

    def elegir(self, pregunta, opciones, defecto, grupos):
        defecto = max(0, min(int(defecto), len(opciones) - 1))
        r = self._preguntar({'tipo': 'elegir', 'pregunta': pregunta, 'opciones': [str(o) for o in opciones],
                             'defecto': defecto, 'grupos': {str(k): v for k, v in (grupos or {}).items()}})
        return max(0, min(int(r), len(opciones) - 1))

    def elegir_varios(self, pregunta, columnas, filas, marcadas):
        r = self._preguntar({'tipo': 'varios', 'pregunta': pregunta, 'columnas': [str(c) for c in columnas],
                             'filas': [[str(x) for x in f] for f in filas],
                             'marcadas': list(range(len(filas))) if marcadas is None else list(marcadas)})
        return [int(i) for i in r if 0 <= int(i) < len(filas)]

    def pausa(self):
        self._preguntar({'tipo': 'pausa', 'pregunta': ''})

    def mostrar(self, nota):
        self._avisar({'tipo': 'pagina', 'html': a_html(self.pagina(), self.ancho), 'nota': nota})


def _flujos():
    from controlsii import cli
    return {
        'comparar': lambda: cli.cmd_cruzar(argparse.Namespace(programada=False)),
        'programar': lambda: cli.cmd_programar(None),
        'problema': lambda: cli.cmd_problema(None),
    }


def _sencillo(x):
    """Lo que devuelve un módulo, listo para la ventana: importes como números, fechas como dd/mm/aaaa y conjuntos como listas."""
    if isinstance(x, Decimal):
        return float(x)
    if isinstance(x, date):
        return x.strftime('%d/%m/%Y')
    if isinstance(x, dict):
        return {k: _sencillo(v) for k, v in x.items()}
    return [_sencillo(v) for v in x] if isinstance(x, (list, tuple, set)) else x


def _no_puede(cfg, en_curso=True):
    """Modo equipo: el motivo si este ordenador no puede descargar, comparar o programar (solo lo hace el que
    figura como el que descarga, y no mientras descarga otro); '' si puede."""
    from controlsii import equipo as E
    return E.puede_descargar(cfg, en_curso) if cfg else ''


def _ultimo_cruce(cfg):
    """El resumen de la última comparación (informe.resumen_json), o None: el de este ordenador o, si solo consulta, el
    que ha dejado en la carpeta el que descarga."""
    from controlsii import equipo as E
    from controlsii import problema
    if cfg is None:
        return None
    if E.es_consulta(cfg):
        return E.leer(cfg, E.CRUCE)
    d = C.leer_json(os.path.join(problema.carpeta_logs(cfg), 'ultimo_cruce.json'))
    return d if isinstance(d, dict) else None


def _comparado(cfg):
    """La última comparación sin contar lo ya revisado, o None si no se ha hecho ninguna."""
    from controlsii import revisadas as R
    d = _ultimo_cruce(cfg)
    return d and R.aplicar(d, R.marcas(cfg)[0])


# ------------------------------------------------------------------ datos del Inicio
def _estado_ultima(cfg):
    from controlsii import descarga as D
    from controlsii import equipo as E
    if E.es_consulta(cfg):
        return E.leer(cfg, E.RESULTADO)
    return C.leer_json(D.ruta_resultado(cfg))


def tiras(cfg, ctl, res, hoy=None):
    """Una fila por sociedad con una casilla por mes, los últimos doce: ok, ultimo (el último cerrado), falta, curso
    (aún abierto: un mes no se cierra hasta el día 16 del siguiente) o fuera (no está en el SII)."""
    from controlsii import panel as PA
    hoy = hoy or date.today()
    meses, cerrable = PA.ventana(hoy), PA.ultimo_cerrable(hoy)
    fuera = {s.get('sociedad') for s in (res or {}).get('sociedades') or [] if s.get('estado') == 'NO ESTA EN EL SII'}
    out = []
    for s in cfg.get('sociedades') or []:
        f = ctl.get(s['nif']) or {}
        hasta = [x for x in (f.get('Rec_Cerrado_Hasta'), f.get('Emi_Cerrado_Hasta')) if x]
        cerr = min(hasta) if len(hasta) == 2 else ''
        celdas = []
        for p in meses:
            if s['nombre'] in fuera:
                e = 'fuera'
            elif cerr and p <= cerr:
                e = 'ultimo' if p == cerr else 'ok'
            else:
                e = 'falta' if p <= cerrable else 'curso'
            celdas.append({'estado': e, 'periodo': p})
        if s['nombre'] in fuera:
            texto, periodo = 'No está en el SII', ''
        elif not cerr:
            texto, periodo = 'Sin meses cerrados', ''
        elif cerr >= cerrable:
            texto, periodo = 'Al día hasta', cerr
        else:
            texto, periodo = 'Cerrado hasta', cerr
        out.append({'nombre': s['nombre'], 'nif': s['nif'], 'celdas': celdas, 'texto': texto, 'periodo': periodo,
                    'faltan': sum(c['estado'] == 'falta' for c in celdas)})
    return out


def _plano(markup):
    try:
        return Text.from_markup(str(markup)).plain
    except Exception:  # noqa: BLE001
        return str(markup)

# ------------------------------------------------------------------ facturas descargadas (para la pantalla «Datos»)
# las facturas salen del índice local (indice.py), no de leer los CSV enteros en memoria
_ESTADOS_SII = {'correcta': ('Correcta', 'p-ok'), 'aceptadaconerrores': ('Con errores', 'p-aviso'),
                'aceptada con errores': ('Con errores', 'p-aviso'), 'anulada': ('Anulada', 'p-gris')}
# el cuadre que hace la AEAT con lo que ha declarado la otra parte (Estado Cuadre): (en la tabla, color, qué quiere decir)
_CUADRES = {
    'contrastada': ('Contrastada', 'p-ok', 'el cliente o el proveedor la ha declarado igual'),
    'parcialmente contrastada': ('Parcial', 'p-aviso', 'el cliente o el proveedor la ha declarado, pero con algún dato '
                                                       'distinto'),
    'no contrastada': ('No contrastada', 'p-mal', 'el cliente o el proveedor no la ha declarado'),
    'no contrastable': ('No contrastable', 'p-gris', 'la otra parte no lleva el SII (un particular, una empresa '
                                                     'extranjera…), así que no se puede contrastar'),
    'en proceso de contraste': ('En proceso', 'p-curso', 'la AEAT aún la está contrastando'),
}


def _cuadre(texto):
    """(lo que se ve en la tabla, su color, el texto de la AEAT con lo que quiere decir) de un Estado Cuadre."""
    t = (texto or '').strip()
    if not t:
        return '–', '', 'Sin dato de cuadre'
    corto, clase, quiere = _CUADRES.get(t.lower(), (t, 'p-espera', ''))
    return corto, clase, '%s: %s' % (t, quiere) if quiere else t


def _fecha_txt(d):
    return d.strftime('%d/%m/%Y') if d else ''


def _filtro(filtro):
    """El filtro de la pantalla, comprobado: (libros, nif, por, desde, hasta, busca). ValueError si no vale."""
    from controlsii import extraer as X
    libro = filtro.get('libro') or 'emitidas'
    if libro not in ('emitidas', 'recibidas', 'ambos'):
        raise ValueError('Libro no válido')
    por = filtro.get('por') or 'periodo'
    if por not in X.POR:
        raise ValueError('Fecha no válida')
    try:
        d, h = X.limite(filtro.get('desde')), X.limite(filtro.get('hasta'), True)
    except ValueError:
        raise ValueError('No entiendo las fechas: escribe un mes (2026/03), un día (15/03/2026) o un año (2026).')
    if h < d:
        raise ValueError('«Hasta» es anterior a «Desde».')
    return (['emitidas', 'recibidas'] if libro == 'ambos' else [libro]), (filtro.get('nif') or '').strip(), por, d, h, \
        (filtro.get('busca') or '').strip()


def _ver(filtro):
    """Lo que se pide ver por estado, por plazo o por cuadre (una clave de extraer.VER), o ''. ValueError si no vale."""
    from controlsii import extraer as X
    ver = (filtro or {}).get('ver') or ''
    if ver and ver not in X.VER:
        raise ValueError('Filtro no válido')
    return ver


def estado_cert(c):
    """Cómo enseñar un certificado (o su falta): estado, texto, clase del punto y fecha."""
    if c is None:
        return {'estado': 'sin', 'texto': 'Sin certificado', 'clase': 'p-mal', 'hasta': ''}
    if c['dias'] < 0:
        return {'estado': 'caducado', 'texto': 'Caducado', 'clase': 'p-mal', 'hasta': c['hasta'].strftime('%d/%m/%Y')}
    if not c.get('valido', True):  # su emisor no es de confianza o no sirve para identificarse: la AEAT puede rechazarlo
        return {'estado': 'dudoso', 'texto': 'Windows no lo da por bueno', 'clase': 'p-aviso',
                'hasta': c['hasta'].strftime('%d/%m/%Y')}
    if c['dias'] <= 30:
        return {'estado': 'caduca', 'texto': 'Caduca en %d días' % c['dias'], 'clase': 'p-aviso',
                'hasta': c['hasta'].strftime('%d/%m/%Y')}
    return {'estado': 'ok', 'texto': 'Vale hasta %s' % c['hasta'].strftime('%m/%Y'), 'clase': 'p-ok',
            'hasta': c['hasta'].strftime('%d/%m/%Y')}


MAX_IVA = 300   # facturas que se enseñan de una casilla: el Excel las lleva todas
MAX_347 = 300   # líneas del 347, y facturas de una, que se enseñan: el Excel las lleva todas
POR_TANDA = 10  # correos que se abren a la vez al contestar las del 347 que coinciden


def _correo(t):
    from controlsii.problema import correo_valido
    return correo_valido(str(t or ''))


def _euros347(r):
    """El resumen del 347 (declarados.resumen), en euros."""
    e = lambda x: dict(x, importe=x['importe'] / 100)  # noqa: E731
    return dict(e(r), compras=e(r['compras']), ventas=e(r['ventas']))


def _trimestres347(mios, suyos):
    """Los importes de cada trimestre y del año, nuestros y suyos, en euros. Si solo han dado el total, los suyos de cada
    trimestre van a None."""
    from controlsii.m347 import ORDINAL
    e = lambda c: None if c is None else c / 100  # noqa: E731
    q = [suyos[i] if suyos and len(suyos) == 4 else None for i in range(4)]
    return {'trimestres': [{'nombre': ORDINAL[i], 'nuestro': e(mios[i]), 'suyo': e(q[i]), 'dif': e(None if q[i] is None else mios[i] - q[i])}
                           for i in range(4)],
            'total': {'nuestro': e(sum(mios)), 'suyo': e(sum(suyos) if suyos else None), 'dif': e(sum(mios) - sum(suyos) if suyos else None)}}


def _dentro(ruta, carpetas):
    r = os.path.normcase(os.path.realpath(ruta))
    return any(c and r.startswith(os.path.normcase(os.path.realpath(c)) + os.sep) for c in carpetas)


# ------------------------------------------------------------------ la descarga, contada para la ventana
TITULO = 'Control SII'  # el de la ventana (__init__.py); durante la descarga dice por dónde va
LIBROS = {'E': 'Emitidas', 'R': 'Recibidas'}
PESO_GUARDAR = 6  # guardar una sociedad (sus ficheros y su Excel) cuenta como seis consultas a la AEAT


class Avance:
    """Lo que la ventana enseña de una descarga en marcha, a partir de los eventos del motor (descargar.ps1 -Eventos).
    A cada evento le añade lo que hace ahora la sociedad en curso ('ahora'), la parte hecha del total ('avance': de 0
    a 1 y nunca hacia atrás; None mientras no se puede medir) y el título de la ventana ('titulo').

    Dentro de cada sociedad cuenta consultas a la AEAT: la del censo, una por cada mes de facturas de proveedores y
    otra por cada periodo de los libros; guardar cuenta como PESO_GUARDAR. Los meses de proveedores llegan con el
    primer paso; hasta entonces valen los de la configuración, como en el motor."""

    def __init__(self, meses_proveedores=12):
        self.meses_proveedores = meses_proveedores
        self.n = self.i = self.hechas = 0
        self.prov = self.libros = self.hecho = 0  # de la sociedad en curso
        self.con_prov = False  # ha llegado algún paso de proveedores de la sociedad en curso
        self.en_sociedad = False
        self.medible = False  # antes de la primera sociedad (y con el Excel consolidado) no hay nada que medir
        self.avance = 0.0
        self.titulo = 'Preparando la descarga · ' + TITULO

    def _parte(self):
        """Lo hecho de la sociedad en curso, de 0 a 1."""
        if not self.en_sociedad:
            return 0.0
        return min(self.hecho / (1 + self.prov + self.libros + PESO_GUARDAR), 1.0)

    def evento(self, e):
        """Una copia del evento con 'avance', 'titulo' y, si cambia lo que se está haciendo, 'ahora' o 'texto'."""
        e = dict(e)
        try:
            ahora = self._contar(e)
        except (TypeError, ValueError):  # un evento que no sabe contar llega tal cual: la descarga sigue
            ahora = None
        if self.n:
            self.avance = max(self.avance, min((self.hechas + self._parte()) / self.n, 1.0))
        e['avance'] = round(self.avance, 4) if self.medible else None
        e['titulo'] = self.titulo
        if ahora:
            e['ahora'] = ahora
        return e

    def _contar(self, e):
        """Apunta el evento y devuelve lo que hace ahora la sociedad en curso (o None si no cambia)."""
        from controlsii import descarga as D
        t, fase = e.get('tipo'), e.get('fase')
        ahora = None
        if t == 'inicio':
            self.n = int(e.get('sociedades') or 0)
        elif t == 'espera':
            e['texto'] = D.texto_espera(e, marcado=False)
            self.titulo = 'Esperando los certificados · ' + TITULO
        elif t == 'sociedad':
            self.i, self.n = int(e.get('i') or self.i + 1), int(e.get('n') or self.n)
            self.prov, self.libros, self.hecho = self.meses_proveedores, int(e.get('periodos') or 0), 0
            self.con_prov, self.en_sociedad, self.medible = False, True, True
            ahora = 'Empezando'
            self.titulo = 'Descargando %d de %d · %s' % (self.i, self.n, TITULO)
        elif t == 'fase':
            if fase == 'censo':
                self.hecho = 0
            elif fase == 'guardando':
                self.hecho = 1 + self.prov + self.libros
            ahora = mayuscula(D.FASES.get(fase, str(fase or '')))
        elif t == 'paso':
            hecho, total = int(e.get('hecho') or 0), int(e.get('total') or 0)
            if fase == 'proveedores':
                self.prov, self.con_prov, self.hecho = total, True, 1 + hecho
                que = 'Facturas de proveedores'
            else:
                if not self.con_prov:
                    self.prov = 0  # se salta los proveedores (la AEAT dice que no está en el censo)
                self.libros = total or self.libros
                self.hecho = 1 + self.prov + hecho
                que = LIBROS.get(e.get('libro'), 'Libros')
            cuenta = '%d de %d' % (hecho + 1, total) if total else ''  # el motor avisa antes de pedir cada uno
            ahora = ' · '.join(x for x in (que, str(e.get('periodo') or ''), cuenta) if x)
        elif t == 'fin_sociedad':
            self.hechas += 1
            self.en_sociedad, self.hecho = False, 0
        elif t == 'consolidado':
            self.medible = False
            self.titulo = 'Creando el consolidado · ' + TITULO
        return ahora


# ------------------------------------------------------------------ la API
class Api:
    """Métodos que la ventana llama. pywebview publica los que no empiezan por «_»."""

    def __init__(self):
        self._ventana = None
        self._cerrada = False
        self._puente = None
        self._descargando = False
        self._nueva = None  # versión nueva encontrada en GitHub (para actualizar)
        self._titulo = TITULO
        self._carpeta_pdf = ''  # de dónde salieron los últimos PDF de la AEAT que se añadieron

    # ---- avisos a la ventana
    def _js(self, funcion, datos):
        if self._ventana is not None and not self._cerrada:
            self._ventana.evaluate_js('%s(%s)' % (funcion, json.dumps(datos, default=str, ensure_ascii=False)))

    def _poner_titulo(self, titulo):
        """El título de la ventana, que también se ve en la barra de tareas: con la ventana detrás de otra o
        minimizada, dice por dónde va la descarga."""
        if not titulo or titulo == self._titulo or self._ventana is None or self._cerrada:
            return
        self._titulo = titulo
        try:
            self._ventana.set_title(titulo)
        except Exception:  # noqa: BLE001  (la ventana cerrándose: el título ya da igual)
            pass

    def _cerrando(self):
        """Al cerrar la ventana. Con una descarga en marcha no se cierra (devolver False lo impide)."""
        if self._descargando:
            self._js('cs.aviso', 'Hay una descarga en marcha. Espera a que termine para cerrar.')
            return False
        self._cerrada = True
        if self._puente is not None:
            self._puente.cancelado = True
        return True

    def _cerrar(self):
        """Cierra la ventana desde Python (para que el instalador pueda sustituir el programa)."""
        self._cerrada = True
        if self._puente is not None:
            self._puente.cancelado = True
        if self._ventana is not None:
            self._ventana.destroy()

    # ---- actualizaciones
    def actualizacion(self, a_mano=False):
        """Si hay una versión nueva en GitHub: cuál y qué trae. La ventana lo mira sola al abrirse y cada 4 horas; a mano
        (Ajustes > Actualizar) se espera más a que conteste. Si no se ha podido mirar, el motivo. Con la última ya
        instalada, las notas son las suyas."""
        from controlsii import actualizar as ACT
        r = {'hay': False, 'actual': __version__, 'motivo': '', 'notas': []}
        if os.environ.get('CONTROLSII_SIN_ACTUALIZAR'):
            return dict(r, motivo='desactivado')
        u = ACT.ultima(timeout=10 if a_mano else 3)
        if not u:
            return dict(r, motivo='sin respuesta')
        if ACT._tupla(u[0]) > ACT._tupla(__version__):
            self._nueva = u
            r.update(hay=True, version=u[0])
        if r['hay'] or u[0] == __version__:
            r['notas'] = [l.strip().lstrip('-* ').replace('**', '') for l in u[1].splitlines() if l.strip().startswith(('-', '*'))][:6]
        return r

    def _se_puede_actualizar(self):
        if self._descargando:
            return 'Espera a que termine la descarga.'
        if self._puente is not None:
            return 'Termina o cancela lo que tienes abierto antes de actualizar.'
        if not self._nueva:
            return 'No hay ninguna versión nueva.'
        return None

    def actualizar(self):
        """Abre la ventana de la actualización (la del instalador) y, en cuanto se ve, cierra esta: el programa en uso no
        puede sustituirse a sí mismo. Al terminar, el instalador vuelve a abrir Control SII. Tarda unos segundos."""
        from controlsii import actualizar as ACT
        motivo = self._se_puede_actualizar()
        if motivo:
            return {'ok': False, 'mensaje': motivo}
        if not ACT.esperar(ACT.instalar(self._nueva[0], self._nueva[2])):
            return {'ok': False, 'consola': True,
                    'mensaje': 'No se ha podido abrir la ventana de la actualización (¿sin conexión?). '
                               'Puedes hacerla en una consola.'}
        threading.Timer(0.3, self._cerrar).start()
        return {'ok': True}

    def actualizar_consola(self):
        """De reserva, si la ventana de la actualización no se abre: el instalador en una consola."""
        from controlsii import actualizar as ACT
        motivo = self._se_puede_actualizar()
        if motivo:
            return {'ok': False, 'mensaje': motivo}
        ACT.instalar(self._nueva[0], self._nueva[2], consola=True)
        threading.Timer(1.5, self._cerrar).start()
        return {'ok': True}

    # ---- datos
    def inicio(self):
        from controlsii import descarga as D
        from controlsii import equipo as E
        from controlsii import extraer as X
        from controlsii import panel as PA
        from controlsii import programar as P
        cfg = C.cargar()
        # la descarga de esta ventana; la de otro ordenador (o la automática de este) va más abajo, con el candado
        datos = {'version': __version__, 'configurado': cfg is not None,
                 'descargando': {'ventana': True} if self._descargando else False}
        if cfg is None:
            return datos
        try:
            ctl = X.control(X.carpeta_consolidado(cfg))
            from controlsii import indice
            indice.preparar_en_segundo_plano(cfg)  # si han cambiado los datos, que «Datos descargados» no espere
        except (X.SinDatos, OSError):  # OSError: la carpeta del equipo no está (OneDrive sin sincronizar)
            ctl = {}
        res = _estado_ultima(cfg)
        ultima = None
        if res:
            ultima = {'fecha': dia_y_hora(res.get('fecha')),
                      'resumen': _plano(D.recuento(res.get('sociedades') or [])), 'nuevas': PA.nuevas(res),
                      'error': res.get('error_general') or ''}
        desde = str(cfg.get('desde') or '')
        datos.update({'sociedades': len(cfg['sociedades']), 'desde': desde.replace('-', '/'),
                      'carpeta': cfg.get('carpeta_datos') or '', 'programa': P.describir(cfg.get('programacion')),
                      'ultima': ultima, 'cerrable': PA.ultimo_cerrable(date.today()), 'tiras': tiras(cfg, ctl, res),
                      'modo': 'consulta' if E.es_consulta(cfg) else 'descarga'})
        prog = cfg.get('programacion')
        if E.es_consulta(cfg):
            info = E.leer(cfg, E.EQUIPO) or {}
            datos['equipo'] = {'quien': E.texto_quien(info), 'publicado': bool(info)}
            prog = info.get('programacion')
            datos['programa'] = P.describir(prog) if info else 'la decide el ordenador que descarga'
            if not os.path.isdir(cfg.get('carpeta_datos') or ''):
                datos['error_equipo'] = ('No encuentro la carpeta del equipo (%s). Si está en SharePoint o en Teams, '
                                         'comprueba que OneDrive la está sincronizando.' % cfg.get('carpeta_datos'))
        else:
            datos['aviso'] = E.puede_descargar(cfg, en_curso=False)  # la descarga ahora otro ordenador
        ahora = datetime.now()
        toca = P.proxima(prog, ahora)
        datos['proxima'] = PA.cuando(toca, ahora) if toca else ''
        c = E.candado(cfg)
        if c and not self._descargando:  # una descarga en marcha: de otro, o la automática de este
            datos['descargando'] = {'quien': E.texto_quien({'descarga': c}), 'desde': str(c.get('inicio'))[11:16],
                                    'propia': c.get('pc') == E.quien()['pc']}
        f = str((res or {}).get('fecha') or '')
        try:
            datos['dias_ultima'] = (date.today() - date.fromisoformat(f[:10])).days if f else None
        except ValueError:
            datos['dias_ultima'] = None
        return datos

    def panel(self):
        """Las cifras del Inicio y lo que hay que revisar (panel.py). Va aparte de inicio(): si han cambiado los datos,
        antes hay que poner al día el índice, y mientras tanto ya se ven los meses descargados de cada sociedad."""
        from controlsii import equipo as E
        from controlsii import estadisticas as S
        from controlsii import extraer as X
        from controlsii import indice
        from controlsii import m347 as M
        from controlsii import panel as PA
        cfg = C.cargar()
        if cfg is None:
            return {'ok': False}
        hoy, res, comp = date.today(), _estado_ultima(cfg), self.comparacion()
        ctl, datos = {}, {'vacio': True, 'por_mes': {}}
        try:
            cons = X.carpeta_consolidado(cfg)
            ctl = X.control(cons)
            datos = PA.cifras(cons, X._hasta_propuesto(cfg), hoy, C.nombres(cfg),
                              S.festivos_sii())
        except (X.SinDatos, OSError):  # sin nada descargado, o la carpeta del equipo no está
            pass
        except indice.SinIndice as e:
            datos['error'] = str(e)
        try:
            dias = (hoy - date.fromisoformat(str((res or {}).get('fecha') or '')[:10])).days
        except ValueError:
            dias = None
        comp.pop('incidencias', None)  # la lista de facturas la pide su pantalla
        return dict(datos, ok=True, comparacion=comp, revisar=PA.revisar(
            res, tiras(cfg, ctl, res, hoy), comp, datos.get('con_errores', 0), dias, E.es_consulta(cfg),
            datos.get('parciales'), datos.get('tarde'), M.sin_contestar(cfg, hoy)))

    def ultimo_resultado(self):
        """El resultado de la última descarga de este ordenador, como se vio al terminar: para volver a leer sus avisos."""
        from controlsii import descarga as D
        from controlsii import equipo as E
        cfg = C.cargar()
        res = _estado_ultima(cfg) if cfg and not E.es_consulta(cfg) else None
        if not res:
            return {'hay': False}
        return {'hay': True, 'fecha': dia_y_hora(res.get('fecha')),
                'html': pintado(lambda: D.resumen(res, cfg))}

    def ayuda(self):
        """La ayuda por grupos y temas, en bloques que la ventana pinta con su estilo (ayuda.guia), con las carpetas de
        este ordenador."""
        from controlsii import ayuda
        return {'grupos': ayuda.guia(C.cargar()), 'partes': ayuda.PARTES, 'version': __version__}

    def abrir_guia(self):
        """La guía completa (el README de GitHub) en el navegador: siempre esa dirección, nunca otra que llegue de fuera."""
        from controlsii import ayuda
        abrir(ayuda.GUIA)
        return True

    def abrir_aeat(self, clave):
        """Una página de la AEAT, o un artículo del BOE, en el navegador. La ventana dice cuál con su clave («calculadora», una pregunta
        como «2:f28c6c3d02bc9510» o una ley como «lgt200»), nunca con una dirección."""
        from controlsii import ayuda
        direccion = ayuda.url(clave)
        if direccion:
            abrir(direccion)
        return bool(direccion)

    def abrir_carpeta(self):
        cfg = C.cargar()
        d = (cfg or {}).get('carpeta_datos') or ''
        if not d or not os.path.isdir(d):
            return False
        abrir(d)
        return True

    def abrir_registro(self):
        """El registro de la última descarga (logs\\sii_….log), con el programa que Windows tenga para los .log. Solo un
        sii_*.log de la carpeta de registros de este ordenador (descarga.registro_ultimo), nunca otra ruta."""
        from controlsii import descarga as D
        cfg = C.cargar()
        ruta = D.registro_ultimo(cfg) if cfg else None
        if not ruta:
            return {'ok': False, 'mensaje': 'No encuentro el registro de la última descarga.'}
        abrir(ruta)
        return {'ok': True, 'ruta': ruta}

    # ---- descarga
    def descargar(self, nifs=None):
        """Descarga lo pendiente de todas las sociedades o, con nifs, solo de esas (como «descargar --nif»)."""
        cfg = C.cargar()
        if self._descargando:
            return {'ok': False, 'mensaje': 'Ya hay una descarga en marcha.'}
        if cfg is None or not cfg.get('sociedades'):
            return {'ok': False, 'mensaje': 'Control SII aún no está configurado: elige «Configuración».'}
        if self._puente is not None:
            return {'ok': False, 'mensaje': 'Termina o cancela lo que tienes abierto antes de descargar.'}
        motivo = _no_puede(cfg)
        if motivo:
            return {'ok': False, 'mensaje': motivo}
        if nifs is not None:
            configuradas = {s['nif'] for s in cfg['sociedades']}
            nifs = list(dict.fromkeys(n for n in nifs if isinstance(n, str) and n in configuradas))
            if not nifs:
                return {'ok': False, 'mensaje': 'Marca al menos una sociedad.'}
            if len(nifs) == len(configuradas):
                nifs = None  # todas: una descarga completa, que también anota la revisión profunda del mes
        self._descargando = True
        threading.Thread(target=self._descarga, args=(cfg, nifs), daemon=True).start()
        return {'ok': True}

    def _descarga(self, cfg, nifs=None):
        from controlsii import descarga as D
        otras, res = [], None
        try:  # como el motor: 12 meses de proveedores si la configuración no dice otra cosa
            meses = int(cfg.get('meses_proveedores'))
        except (TypeError, ValueError):
            meses = 12
        avance = Avance(meses)

        def al_evento(e):
            try:
                e = avance.evento(e)
            except Exception:  # noqa: BLE001  (un evento raro no para la descarga: llega tal cual)
                pass
            self._js('cs.evento', e)
            self._poner_titulo(e.get('titulo'))
        try:
            self._poner_titulo(avance.titulo)
            args, env, revisar, profunda = D.preparar(cfg, nifs)
            if profunda:
                self._js('cs.evento', {'tipo': 'nota', 'texto': 'Primera descarga del mes: también se repasan los '
                                                                '%d últimos meses cerrados' % revisar})
            from controlsii import equipo as E
            with E.descargando(cfg):  # el candado de la carpeta, para el resto del equipo
                _, otras = D.lanzar(args, env, al_evento)
                res = D.cerrar(cfg, profunda, nifs)  # solo unas: no cuenta como la revisión profunda del mes
        except Exception as e:  # noqa: BLE001
            from controlsii import problema
            problema.registrar_error(e)
            otras = ['No se ha podido lanzar la descarga: %s' % e]

        def pintar():
            for t in otras[-15:]:
                ui.info(ui.escape(str(t)))
            D.resumen(res, cfg)
        try:
            html = pintado(pintar)
        except Exception as e:  # noqa: BLE001
            html = '<b>No se ha podido enseñar el resultado: %s</b>' % e
        self._descargando = False
        self._poner_titulo(TITULO)
        ok = res is not None and not res.get('error_general')
        self._js('cs.evento', {'tipo': 'fin_descarga', 'ok': ok, 'html': html})

    # ---- datos descargados
    def opciones_datos(self):
        from controlsii import extraer as X
        cfg = C.cargar()
        if cfg is None:
            return {'ok': False, 'mensaje': 'Control SII aún no está configurado.'}
        hasta = X._hasta_propuesto(cfg)
        return {'ok': True, 'sociedades': [{'nif': s['nif'], 'nombre': s['nombre']} for s in cfg['sociedades']],
                'desde': hasta[:4] + '/01', 'hasta': hasta}

    def facturas(self, filtro, limite=500):
        """Facturas descargadas que cumplen el filtro (las primeras «limite») y la suma de todas."""
        from controlsii import extraer as X
        cfg = C.cargar()
        if cfg is None:
            return {'ok': False, 'mensaje': 'Control SII aún no está configurado.'}
        from controlsii import indice
        try:
            libros, nif, por, d, h, busca = _filtro(filtro or {})
            res = indice.facturas(X.carpeta_consolidado(cfg), libros, nif, por, d, h, busca,
                                  max(1, min(int(limite or 500), 5000)), _ver(filtro))
        except (ValueError, X.SinDatos, indice.SinIndice) as e:
            return {'ok': False, 'mensaje': str(e)}
        filas = []
        for r in res['filas']:
            est, clase = _ESTADOS_SII.get(r['estado'].lower(), (r['estado'] or '-', 'p-gris'))
            cuadre, clase_cuadre, titulo_cuadre = _cuadre(r['cuadre'])
            filas.append({'libro': 'Emitida' if r['libro'] == 'emitidas' else 'Recibida', 'sociedad': r['sociedad'],
                          'fecha': _fecha_txt(r['expedicion']), 'periodo': r['periodo_txt'], 'num': r['num'],
                          'nombre': r['nombre'], 'nif': r['nif'], 'base': r['base'], 'cuota': r['cuota'],
                          'total': r['total'], 'estado': est, 'clase': clase, 'cuadre': cuadre,
                          'clase_cuadre': clase_cuadre, 'titulo_cuadre': titulo_cuadre,
                          'llegada': _fecha_txt(r['presentacion']), 'tarde': r['tarde']})
        return {'ok': True, 'total': res['total'], 'filas': filas, 'anuladas': res['anuladas'], 'suma': res['suma']}

    def estadisticas(self, filtro):
        """Las estadísticas según el SII de las facturas cuyo periodo va de «desde» a «hasta» (de una sociedad o de todas)."""
        from controlsii import estadisticas as S
        from controlsii import extraer as X
        from controlsii import indice
        cfg = C.cargar()
        if cfg is None:
            return {'ok': False, 'mensaje': 'Control SII aún no está configurado.'}
        try:
            _, nif, _, d, h, _ = _filtro(dict(filtro or {}, libro='ambos', por='periodo'))
            lectura = indice.filas_estadisticas(X.carpeta_consolidado(cfg), d, h, nif or None)
        except (ValueError, X.SinDatos, indice.SinIndice) as e:
            return {'ok': False, 'mensaje': str(e)}
        with lectura as (emitidas, recibidas):  # se van leyendo del índice mientras se calcula
            res = S.calcular_filas(emitidas, recibidas, d, h, nif=nif or None,
                                   sociedades=C.nombres(cfg),
                                   festivos=S.festivos_sii())
        return dict(res, ok=True, desde='%d/%02d' % (d.year, d.month), hasta='%d/%02d' % (h.year, h.month))

    def exportar(self, filtro, desglose=False):
        """El Excel por periodos (con hoja de procedencia) de lo que enseña la pantalla, y lo abre."""
        from controlsii import extraer as X
        cfg = C.cargar()
        if cfg is None:
            return {'ok': False, 'mensaje': 'Control SII aún no está configurado.'}
        try:
            libros, nif, por, d, h, busca = _filtro(filtro or {})
            op = {'nifs': [nif] if nif else None, 'libros': 'ambos' if len(libros) == 2 else libros[0], 'por': por,
                  'desde': d, 'hasta': h, 'texto_desde': str(filtro.get('desde')).strip(),
                  'texto_hasta': str(filtro.get('hasta')).strip(), 'contraparte': '', 'busca': busca,
                  'ver': _ver(filtro), 'desglose': bool(desglose)}
            ruta, res, avs = X.extraer(cfg, op)
        except (ValueError, X.SinDatos) as e:
            return {'ok': False, 'mensaje': str(e)}
        except PermissionError:
            return {'ok': False, 'mensaje': 'No se ha podido guardar el Excel: ¿está abierto?'}
        if ruta is None:
            return {'ok': False, 'mensaje': 'No hay ninguna factura con esos filtros.'}
        X.abrir(ruta)
        return {'ok': True, 'ruta': ruta, 'facturas': sum(v['n'] for v in res.values()), 'avisos': avs}

    def abrir(self, ruta):
        """Abre un Excel que ha hecho el programa (solo de sus carpetas de informes y descargas)."""
        from controlsii import extraer as X
        cfg = C.cargar() or {}
        r = cfg.get('rutas') or {}
        if not (isinstance(ruta, str) and ruta.lower().endswith('.xlsx') and os.path.isfile(ruta)
                and _dentro(ruta, [r.get('informes'), r.get('descargas_aeat'), cfg.get('carpeta_datos')])):
            return False
        X.abrir(ruta)
        return True

    # ---- cruce intragrupo
    def intragrupo(self, desde, hasta):
        from controlsii import extraer as X
        from controlsii import intragrupo as G
        cfg = C.cargar()
        if cfg is None:
            return {'ok': False, 'mensaje': 'Control SII aún no está configurado.'}
        try:
            op = {'desde': X.limite(desde), 'hasta': X.limite(hasta, True), 'texto_desde': str(desde).strip(),
                  'texto_hasta': str(hasta).strip()}
        except ValueError:
            return {'ok': False, 'mensaje': 'No entiendo las fechas: escribe un mes (2026/03), un día (15/03/2026) o '
                                            'un año (2026).'}
        if op['hasta'] < op['desde']:
            return {'ok': False, 'mensaje': '«Hasta» es anterior a «Desde».'}
        try:
            calc = G.calcular(cfg, op)
        except (X.SinDatos, ValueError) as e:  # ValueError: menos de dos sociedades
            return {'ok': False, 'mensaje': str(e)}
        if not calc['pares']:
            return {'ok': True, 'total': 0, 'avisos': calc['avisos']}
        try:
            ruta = G.escribir(cfg, op, calc)
        except PermissionError:
            ruta = None
        claves = ['resultado', 'emisor', 'receptor', 'num_e', 'num_r', 'fecha_e', 'fecha_r', 'periodo_e', 'periodo_r',
                  'base_e', 'base_r', 'cuota_e', 'cuota_r', 'dif', 'que']
        revisar = [{k: (_fecha_txt(v) if isinstance(v, date) else v) for k, v in zip(claves, f)} for f in calc['revisar']]
        parejas = [{'emisor': f[0], 'receptor': f[1], 'emitidas': f[2], 'base_e': f[3], 'recibidas': f[4], 'base_r': f[5],
                    'dif_base': f[6], 'dif_cuota': f[9], 'cuadran': f[10], 'diferencias': f[11], 'solo_e': f[12],
                    'solo_r': f[13]} for f in calc['parejas']]
        return {'ok': True, 'total': len(calc['pares']), 'ruta': ruta, 'avisos': calc['avisos'],
                'cuenta': {k: calc['cuenta'].get(k, 0) for k in G.ORDEN}, 'parejas': parejas, 'revisar': revisar[:2000]}

    # ---- última comparación con la contabilidad
    def comparacion(self):
        """La última comparación: los totales, sin contar las facturas ya revisadas, y las que no cuadran, con su marca."""
        from controlsii import equipo as E
        from controlsii import revisadas as R
        from controlsii.cruce import difs_de_antes
        cfg = C.cargar()
        d = _ultimo_cruce(cfg)
        if d is None:
            return {'hay': False}
        if E.es_consulta(cfg):
            d['excel'] = E.ruta_informe(cfg, d.get('excel'))
        marcas, ilegibles = R.marcas(cfg)
        d = R.aplicar(d, marcas)
        inc = d.get('incidencias')
        # con el resumen de una versión anterior no se sabe con qué importes salía cada una: hay que comparar otra vez
        antigua = inc is None or any(not x.get('clave') for x in inc)
        if inc is None:  # resumen de una versión anterior: solo trae algunas listas
            inc = [{'tipo': 'fuera_de_plazo', 'sociedad': x[0], 'libro': x[1], 'numero': x[2], 'fecha': x[3],
                    'contraparte': '', 'total': x[4], 'detalle': ''} for x in d.get('fuera_de_plazo') or []]
            inc += [{'tipo': 'importe_distinto', 'sociedad': x[0], 'libro': x[1], 'numero': x[2], 'fecha': '',
                     'contraparte': '', 'total': None, 'detalle': x[3]} for x in d.get('importe_distinto') or []]
        for x in inc:
            f = str(x.get('fecha') or '')
            if len(f) >= 10 and f[4] == '-':
                x['fecha'] = dia(f)
            if x.get('tipo') == 'importe_distinto' and not x.get('difs'):  # una comparación de antes de la 0.2.50
                difs, resto = difs_de_antes(x.get('detalle') or '')
                x.update({'difs': difs, 'nota': resto} if difs else {})
        fecha = str(d.get('fecha') or '')
        return {'hay': True, 'fecha': dia(fecha) or fecha,
                'excel': d.get('excel') or '', 'totales': d.get('totales') or {}, 'revisadas': d.get('revisadas') or {},
                'marcar': not antigua and not _no_puede(cfg, en_curso=False), 'antigua': antigua,
                'marcas_ilegibles': ilegibles, 'incidencias': inc}

    def marcar_revisadas(self, claves, si=True, nota=None):
        """Marca como revisadas (o les quita la marca) esas facturas de la última comparación. Devuelve cómo quedan los
        totales y las marcas, para ponerlos al día sin volver a pedir la lista."""
        from controlsii import equipo as E
        from controlsii import revisadas as R
        cfg = C.cargar()
        d = _ultimo_cruce(cfg)
        if d is None:
            return {'ok': False, 'mensaje': 'Aún no hay ninguna comparación.'}
        motivo = _no_puede(cfg, en_curso=False)
        if motivo:
            return {'ok': False, 'mensaje': motivo}
        claves = [k for k in claves or [] if isinstance(k, str)]
        try:
            R.marcar(cfg, d, claves, bool(si), nota)
            d = R.aplicar(d, R.leer(cfg))
        except ValueError:  # el fichero está dañado: no se escribe encima, que se perderían las que haya
            return {'ok': False, 'mensaje': 'No se puede leer el fichero de las facturas revisadas, así que no se cambia. '
                                            'Está en «%s».' % os.path.join(E.carpeta(cfg), R.FICHERO)}
        except OSError:
            return {'ok': False, 'mensaje': 'No se ha podido guardar en «%s». Si está en OneDrive o en una unidad de red, '
                                            'comprueba que hay conexión.' % E.carpeta(cfg)}
        return {'ok': True, 'totales': d['totales'], 'revisadas': d['revisadas'],
                'marcas': {x['clave']: x['revisada'] for x in d['incidencias'] or [] if x.get('revisada')}}

    # ---- el 347: lo que se declararía (declarados.py) y las respuestas a quien pregunta (m347.py)
    def _347(self, hacer, escribe=False):
        from controlsii import m347
        return self._impuestos(m347, hacer, escribe)

    @staticmethod
    def _impuestos(M, hacer, escribe=False):
        """Lo común de las pantallas del 347 y del IVA: la configuración, si este ordenador puede cambiar algo y los errores, con
        un mensaje para la persona. hacer(M, cfg, carpeta del consolidado) devuelve lo que se añade a {'ok': True}."""
        from controlsii import extraer as X
        cfg = C.cargar()
        if cfg is None:
            return {'ok': False, 'mensaje': 'Control SII aún no está configurado.'}
        motivo = _no_puede(cfg, en_curso=False) if escribe else ''
        if motivo:
            return {'ok': False, 'mensaje': motivo}
        try:
            return dict({'ok': True}, **(hacer(M, cfg, X.carpeta_consolidado(cfg)) or {}))
        except (ValueError, X.SinDatos) as e:
            return {'ok': False, 'mensaje': str(e)}
        except PermissionError:
            return {'ok': False, 'mensaje': 'No se ha podido guardar: ¿está abierto el fichero?'}
        except OSError as e:
            return {'ok': False, 'mensaje': 'No se ha podido guardar en «%s». Si está en OneDrive o en una unidad de red, '
                                            'comprueba que hay conexión.' % (e.filename or cfg.get('carpeta_datos') or '')}

    def declarado347(self, anio=None, filtro=None):
        """Lo que declararía cada sociedad en el 347 de un año (el que toca, si no se dice): el resumen, lo que conviene revisar y las líneas
        del filtro {'nif', 'libro', 'ver', 'busca', 'aviso'}, como mucho MAX_347."""
        def hacer(M, cfg, cons):
            from controlsii import declarados as D
            hoy, q = date.today(), {k: str((filtro or {}).get(k) or '') for k in ('nif', 'libro', 'ver', 'busca', 'aviso')}
            de, primero = int(anio) if anio else M.anio_propuesto(hoy), max(2017, int(str(cfg.get('desde') or '2017')[:4]))
            d = D.declaracion(cfg, cons, de, hoy)
            xs, socs = D.filtrar(d, q['nif'], q['libro'], q['ver'], q['busca'], q['aviso']), {x['nif_soc']: x['sociedad'] for x in d['lineas']}
            r = D.resumen(d, q['nif'])
            return {'anio': de, 'anios': list(range(hoy.year, primero - 1, -1)), 'puede': not _no_puede(cfg, en_curso=False), 'hay': bool(d['lineas']),
                    'pendientes': D.resumen(d)['pendientes'],
                    'resumen': _euros347(r), 'motivos': [[k, D.MOTIVOS[k][0], D.MOTIVOS[k][1], r['motivos'][k]] for k in D.MOTIVOS if r['motivos'].get(k)],
                    'sociedades': sorted([dict(_euros347(D.resumen(d, n)), nif=n, nombre=s, meses=d['meses'].get(n)) for n, s in socs.items()],
                                         key=lambda s: (-abs(s['importe']), s['nombre'])),
                    'revisar': [{'clase': c, 'titulo': t, 'detalle': x, 'aviso': a} for c, t, x, a in D.revisar(d, q['nif'])],
                    'total': len(xs), 'suma': {'importe': sum(x['importe'] for x in xs) / 100, 'trimestres': [sum(x['trimestres'][i] for x in xs) / 100 for i in range(4)]},
                    'filas': [{'id': x['id'], 'nombre': D.nombre_de(x), 'nif': x['nif'], 'pais': x['pais'], 'nif_soc': x['nif_soc'], 'sociedad': x['sociedad'],
                               'libro': x['libro'], 'clave': D.CLAVE[x['libro']], 'grupo': x['grupo'], 'marcas': [D.MARCAS[m] for m in x['marcas']],
                               'caja': 'caja' in x['marcas'], 'motivo': x['motivo'], 'importe': x['importe'] / 100, 'trimestres': [t / 100 for t in x['trimestres']],
                               'facturas': x['facturas'], 'avisos': [{'clase': c, 'corto': D.CORTOS.get(k, ''), 'texto': t} for k, c, t in x['avisos']],
                               'peticion': {'clave': x['peticion'][0], 'estado': x['peticion'][1]} if x['peticion'] else None} for x in xs[:MAX_347]]}
        return self._347(hacer)

    def facturas347(self, anio, linea):
        """Las facturas de una línea del 347, por fecha: las MAX_347 primeras."""
        def hacer(M, cfg, cons):
            from controlsii import declarados as D
            x = next((x for x in D.declaracion(cfg, cons, int(anio))['lineas'] if x['id'] == linea), None)
            fs = D.facturas_de(cfg, cons, int(anio), x) if x else []
            return {'total': len(fs), 'facturas': [{'num': f['num'], 'fecha': dia(f['expedicion'] or ''), 'registro': dia(f['registro'] or ''),
                                                    'trimestre': M.ORDINAL[f['trimestre']], 'total': f['total']} for f in fs[:MAX_347]]}
        return self._347(hacer)

    def retencion347(self, nif_soc, libro, nif, lleva):
        """La persona dice si las facturas de ese cliente o proveedor llevan retención: el SII no lo trae."""
        return self._347(lambda M, cfg, cons: {'lleva': M.poner_retencion(cfg, nif_soc, libro, nif, lleva)}, escribe=True)

    def excel347(self, anio, nif_soc=''):
        """Los declarados del 347 en un Excel, en «3. Informes», y lo abre."""
        def hacer(M, cfg, cons):
            from controlsii import declarados as D
            from controlsii import extraer as X
            ruta = D.escribir_excel(cfg, cons, int(anio), str(nif_soc or ''))
            X.abrir(ruta)
            return {'ruta': ruta}
        return self._347(hacer)

    def respuestas347(self, anio=None):
        """Las peticiones de un año (el que toca contestar, si no se dice), con lo que suma cada una según el SII."""
        def hacer(M, cfg, cons):
            hoy = date.today()
            de = int(anio) if anio else M.anio_propuesto(hoy)
            r = M.lista(cfg, cons, de)
            return {'anio': de, 'anios': list(range(hoy.year, max(2017, int(str(cfg.get('desde') or '2017')[:4])) - 1, -1)),
                    'pasan': r['pasan'], 'puede': not _no_puede(cfg, en_curso=False), 'plazo': dia(M.plazo(de).isoformat()),
                    'quedan': (M.plazo(de) - hoy).days,
                    'filas': [{'clave': f['clave'], 'nombre': f['nombre'], 'nif': f['nif'], 'sociedad': f['sociedad'],
                               'son': M.LIBROS[f['libro']], 'nuestro': f['nuestro'] / 100, 'facturas': f['facturas'],
                               'suyo': None if f['suyo'] is None else f['suyo'] / 100, 'resultado': f['resultado'],
                               'dif': None if f['suyo'] is None else (f['nuestro'] - f['suyo']) / 100, 'correo': f.get('correo') or '',
                               'estado': f.get('estado') or M.ESTADOS[0], 'desde': dia(f.get('desde') or '')} for f in r['filas']]}
        return self._347(hacer)

    def buscar347(self, anio, texto):
        """Los clientes y proveedores del año cuyo nombre o NIF contiene el texto, para elegir quién pregunta."""
        return self._347(lambda M, cfg, cons: {'filas': [
            {'nif': t['nif'], 'nombre': t['nombre'], 'nif_soc': t['nif_soc'], 'sociedad': t['sociedad'], 'libro': t['libro'],
             'son': M.LIBROS[t['libro']], 'total': sum(t['trimestres']) / 100, 'retencion': t['retencion']} for t in M.buscar(cfg, cons, int(anio), str(texto or ''))]})

    def probar347(self, d):
        """Lo que se está escribiendo en «Anotar una petición», ya comparado, sin guardarlo."""
        def hacer(M, cfg, cons):
            from controlsii import indice
            anio, nif = int(d.get('anio') or 0), M.nif_norm(d.get('nif'))
            mal, suyos = '', None
            try:
                suyos = M.leer_importes(d.get('suyos'))
            except ValueError as e:
                mal = str(e)
            mios = M.nuestros(M.que_cuentan(indice.facturas_de_tercero(cons, d.get('libro'), d.get('nif_soc') or '', nif, anio)) if nif else [], anio)
            return dict(_trimestres347(mios, suyos), resultado='mal' if mal else 'retencion' if d.get('retencion')
                        else M.comparar(mios, suyos), mal=mal)
        return self._347(hacer)

    def guardar347(self, d):
        return self._347(lambda M, cfg, cons: {'clave': M.guardar(cfg, d or {})}, escribe=True)

    def ficha347(self, clave):
        """Una petición entera: los trimestres, qué explica la diferencia, las facturas y la respuesta propuesta."""
        def hacer(M, cfg, cons):
            f = M.ficha(cfg, cons, clave)
            p = f['peticion']
            return dict(_trimestres347(f['mios'], f['suyos']), resultado=f['resultado'], puede=not _no_puede(cfg, en_curso=False),
                        peticion=dict({k: p.get(k) for k in ('clave', 'anio', 'nombre', 'nif', 'nif_soc', 'sociedad', 'libro', 'por',
                                                             'correo', 'estado', 'retencion')},
                                      son=M.LIBROS[p['libro']], llegada=dia(p.get('llegada') or ''), desde=dia(p.get('desde') or ''),
                                      suyos=None if p.get('suyos') is None else [x / 100 for x in p['suyos']]),
                        explicacion=[{'clase': c, 'titulo': t, 'detalle': x} for c, t, x in f['explicacion']],
                        poco=max(abs(sum(f['mios'])), abs(sum(f['suyos'] or [0]))) <= M.UMBRAL, asunto=f['asunto'], texto=f['texto'], propuesto=f['propuesto'], firma=f['firma'],
                        facturas=[{'num': x['num'], 'fecha': dia(x['expedicion'] or ''), 'registro': dia(x['registro'] or ''),
                                   'q': x['trimestre'], 'trimestre': M.nombre_trimestre(x['trimestre'], p['anio']).replace(' trimestre', ''),
                                   'total': x['total'], 'senalada': x['senalada']} for x in f['facturas']])
        return self._347(hacer)

    def cambiar347(self, claves, cambios):
        """Cambia el estado, el texto o el correo de unas peticiones."""
        permitidos = {k: v for k, v in (cambios or {}).items() if k in ('estado', 'texto', 'correo') and isinstance(v, (str, type(None)))}
        return self._347(lambda M, cfg, cons: {'cambiadas': M.cambiar(cfg, [k for k in claves or [] if isinstance(k, str)], **permitidos)},
                         escribe=True)

    def borrar347(self, clave):
        return self._347(lambda M, cfg, cons: {'borrada': M.borrar(cfg, clave)}, escribe=True)

    def firma347(self, texto):
        return self._347(lambda M, cfg, cons: {'firma': M.poner_firma(cfg, texto)}, escribe=True)

    def correo347(self, clave, para, texto, adjuntar=False):
        """Abre el correo de la persona con la respuesta escrita y, si se pide, el Excel con las facturas. No envía nada."""
        def hacer(M, cfg, cons):
            from controlsii import problema
            f = M.ficha(cfg, cons, clave)
            adjunto = M.escribir_excel(cfg, f) if adjuntar and any(0 <= x['trimestre'] <= 3 for x in f['facturas']) else ''
            como = problema.abrir_correo(str(para or '').strip(), f['asunto'], str(texto or f['texto']), adjunto)
            return {'como': como or '', 'adjunto': adjunto}
        if para and not _correo(para):
            return {'ok': False, 'mensaje': '«%s» no parece una dirección de correo.' % str(para)[:60]}
        return self._347(hacer)

    def pdf347(self, clave, texto):
        """La respuesta como carta en PDF, en «3. Informes», y la abre."""
        def hacer(M, cfg, cons):
            from controlsii import extraer as X
            f = M.ficha(cfg, cons, clave)
            ruta = M.escribir_pdf(cfg, f, str(texto or f['texto']))
            X.abrir(ruta)
            return {'ruta': ruta}
        return self._347(hacer)

    def contestar347(self, anio):
        """Prepara de una vez la respuesta de las que coinciden y están por contestar: en el correo, las que tienen dirección
        (como mucho POR_TANDA) y en PDF, las demás. Devuelve sus claves, para marcarlas cuando la persona las haya enviado."""
        def hacer(M, cfg, cons):
            from controlsii import problema
            filas = [f for f in M.lista(cfg, cons, int(anio))['filas'] if f['resultado'] == 'igual' and f.get('estado', 'pendiente') == 'pendiente']
            hechas, correos, cartas, carpeta = [], 0, 0, ''
            for x in filas:
                f = M.ficha(cfg, cons, x['clave'])
                if x.get('correo') and correos < POR_TANDA:
                    if problema.abrir_correo(x['correo'], f['asunto'], f['texto']):
                        correos += 1
                        hechas.append(x['clave'])
                        continue
                if not x.get('correo') or correos < POR_TANDA:  # sin dirección, o no se ha podido abrir el correo
                    carpeta = os.path.dirname(M.escribir_pdf(cfg, f, f['texto']))
                    cartas += 1
                    hechas.append(x['clave'])
            if carpeta:
                abrir(carpeta)
            return {'claves': hechas, 'correos': correos, 'cartas': cartas, 'quedan': len(filas) - len(hechas)}
        return self._347(hacer)

    # ---- el IVA del mes (iva.py)
    def _iva(self, hacer, escribe=False):
        """hacer(iva, cfg, carpeta del consolidado): lo que devuelve va con los importes como números y las fechas escritas."""
        from controlsii import equipo as E
        from controlsii import iva

        def en_su_ordenador(V, cfg, cons):
            if E.es_consulta(cfg):  # los formatos de los libros los conoce el ordenador que compara
                raise ValueError('El IVA se calcula en el ordenador que descarga y compara. Este solo consulta.')
            return _sencillo(hacer(V, cfg, cons))
        return self._impuestos(iva, en_su_ordenador, escribe)

    def iva_mes(self, mes=None):
        """Cada sociedad con su devengado, su deducible y su resultado en un mes, si cuadra con el SII y lo que hay por revisar."""
        return self._iva(lambda V, cfg, cons: dict(V.resumen(cfg, cons, mes), puede=not _no_puede(cfg, en_curso=False)))

    def iva_sociedad(self, nif, mes):
        """El IVA de una sociedad en un mes, con la forma del modelo que presenta: el 322 o el 303 (hoja.py)."""
        def hacer(V, cfg, cons):
            from controlsii import hoja
            return dict(hoja.ficha(cfg, cons, nif, mes), puede=not _no_puede(cfg, en_curso=False))
        return self._iva(hacer)

    def iva_facturas(self, nif, mes, claves):
        """Las facturas de una fila o de varias (las primeras MAX_IVA: el Excel las lleva todas)."""
        def hacer(V, cfg, cons):
            fs = V.facturas_de(cfg, cons, nif, mes, claves)
            return {'n': len(fs), 'facturas': fs[:MAX_IVA]}
        return self._iva(hacer)

    def iva_confirmar(self, decisiones):
        """Guarda a qué casillas va cada código: [{'clave', 'codigo', 'concepto', 'tipo'}]."""
        return self._iva(lambda V, cfg, cons: {'cambiados': V.confirmar(cfg, [x for x in decisiones or [] if isinstance(x, dict)])}, escribe=True)

    def iva_grupo(self, nifs, dominante=''):
        return self._iva(lambda V, cfg, cons: V.poner_grupo(cfg, nifs, dominante), escribe=True)

    def iva_ajuste(self, nif, mes, casilla, importe, motivo):
        return self._iva(lambda V, cfg, cons: V.ajustar(cfg, nif, mes, casilla, importe, motivo), escribe=True)

    def iva_quitar_ajuste(self, nif, mes, i):
        return self._iva(lambda V, cfg, cons: {'quitado': V.quitar_ajuste(cfg, nif, mes, int(i))}, escribe=True)

    def iva_excel(self, nif, mes):
        """Las casillas de una sociedad y las facturas de cada una, en «3. Informes», y lo abre."""
        def hacer(V, cfg, cons):
            from controlsii import extraer as X
            ruta = V.escribir_excel(cfg, cons, nif, mes)
            X.abrir(ruta)
            return {'ruta': ruta}
        return self._iva(hacer)

    # ---- los ficheros del 322, del 353 y del 303, y lo presentado (presentar.py y presentar303.py)
    def _presentar(self, hacer, escribe=False):
        from controlsii import presentar
        return self._iva(lambda V, cfg, cons: hacer(presentar, cfg, cons), escribe)

    def iva_presentar(self, mes=None):
        """Qué falta para los ficheros de un mes, qué se ha presentado ya, si es lo que se había calculado y el 353 con la forma del modelo."""
        def hacer(P, cfg, cons):
            from controlsii import hoja
            r = P.pantalla(cfg, cons, mes)
            return dict(r, hoja353=hoja.del_353(cfg, cons, r['mes']), puede=not _no_puede(cfg, en_curso=False))
        return self._presentar(hacer)

    def iva_datos_grupo(self, datos):
        """El número del grupo, el REDEME, la cuenta de las devoluciones, la participación de cada dependiente y su actividad."""
        return self._presentar(lambda P, cfg, cons: P.poner_datos(cfg, datos if isinstance(datos, dict) else {}), escribe=True)

    def iva_datos_353(self, mes, pendientes, devolver=False):
        return self._presentar(lambda P, cfg, cons: P.poner_mes(cfg, mes, pendientes, bool(devolver)), escribe=True)

    def _303(self, hacer, escribe=False):
        from controlsii import presentar303
        return self._iva(lambda V, cfg, cons: hacer(presentar303, cfg, cons), escribe)

    def iva_303(self, mes=None):
        """Lo mismo que iva_presentar, de las sociedades que presentan el 303."""
        return self._303(lambda T, cfg, cons: dict(T.pantalla(cfg, cons, mes), puede=not _no_puede(cfg, en_curso=False)))

    def iva_datos_303(self, datos):
        """De cada sociedad, si está en el REDEME, la cuenta de las devoluciones y su actividad: {nif: {…}}."""
        return self._303(lambda T, cfg, cons: T.poner_datos(cfg, datos if isinstance(datos, dict) else {}), escribe=True)

    def iva_saldo_303(self, nif, mes, pendientes, devolver=False):
        """Las cuotas a compensar de meses anteriores de una sociedad ('' para tomarlas del 303 anterior) y si pide la devolución."""
        return self._303(lambda T, cfg, cons: T.poner_mes(cfg, nif, mes, pendientes, bool(devolver)), escribe=True)

    def iva_justificante(self, nif, mes, numero):
        """El justificante de un 322 o de un 303 escrito a mano; vacío, lo quita."""
        return self._presentar(lambda P, cfg, cons: P.poner_justificante(cfg, nif, mes, numero), escribe=True)

    def iva_ficheros(self, modelo, mes):
        """Escribe los ficheros del 322 o del 303 de cada sociedad, o el del 353, y abre su carpeta."""
        def hacer(P, cfg, cons):
            from controlsii import extraer as X
            from controlsii import presentar303 as T
            r = {'353': P.generar_353, '303': T.generar}.get(modelo, P.generar_322)(cfg, cons, mes)
            X.abrir(r['carpeta'])
            return r
        return self._presentar(hacer)

    def iva_complementaria(self, modelo, nif, mes):
        """Escribe la complementaria del 322 de una sociedad o la del 353 del grupo, o la rectificativa de un 303, y abre su carpeta."""
        def hacer(P, cfg, cons):
            from controlsii import extraer as X
            from controlsii import presentar303 as T
            r = T.generar_rectificativa(cfg, cons, nif, mes) if modelo == '303' else P.generar_complementaria(cfg, cons, modelo, nif, mes)
            X.abrir(r['carpeta'])
            return r
        return self._presentar(hacer)

    def iva_pdf(self):
        """Pide los PDF que da la AEAT al presentar, los lee y guarda lo que dicen."""
        def hacer(P, cfg, cons):
            rutas = self._elegir_pdf()
            return P.anadir(cfg, rutas) if rutas else {'leidos': [], 'mal': []}
        return self._presentar(hacer, escribe=True)

    # ---- el 349: las operaciones con otros países de la UE (m349.py)
    def _349(self, hacer, escribe=False):
        from controlsii import m349
        return self._iva(lambda V, cfg, cons: hacer(m349, cfg, cons), escribe)

    def trimestre349(self, trimestre=None):
        """Cada sociedad con lo que ha vendido y comprado a otros países de la UE en un trimestre, en qué está su fichero y si coincide con lo presentado."""
        return self._349(lambda M, cfg, cons: dict(M.pantalla(cfg, cons, trimestre), puede=not _no_puede(cfg, en_curso=False)))

    def sociedad349(self, nif, periodo):
        """El 349 de una sociedad: operador a operador, lo que se queda fuera, los abonos y lo que se presentó."""
        return self._349(lambda M, cfg, cons: dict(M.ficha(cfg, cons, nif, periodo), puede=not _no_puede(cfg, en_curso=False)))

    def facturas349(self, nif, periodo, fila):
        """Las facturas de una fila de un 349: [su libro, su operador, su clave]."""
        def hacer(M, cfg, cons):
            fs = M.facturas_de(cfg, cons, nif, periodo, fila)
            return {'n': len(fs), 'facturas': fs[:MAX_IVA]}
        return self._349(hacer)

    def objeto349(self, codigo, objeto):
        """Si un código de IVA es de bienes o de servicios."""
        return self._349(lambda M, cfg, cons: M.poner_objeto(cfg, codigo, objeto), escribe=True)

    def clave349(self, nif, periodo, fila, clave, factura=''):
        """La clave de un operador, si no es la que sale de su código, o la de una sola de sus facturas; '-' si no va en el 349."""
        return self._349(lambda M, cfg, cons: M.poner_clave(cfg, cons, nif, periodo, fila, clave, factura), escribe=True)

    def operador349(self, operadores, nif_iva):
        return self._349(lambda M, cfg, cons: M.poner_operador(cfg, operadores, nif_iva), escribe=True)

    def abono349(self, factura, periodo, declarada=''):
        """De qué período es la factura que corrige un abono."""
        return self._349(lambda M, cfg, cons: M.poner_abono(cfg, factura, periodo, declarada), escribe=True)

    def contacto349(self, telefono, nombre):
        return self._349(lambda M, cfg, cons: M.poner_contacto(cfg, telefono, nombre), escribe=True)

    def pdf349(self):
        """Pide los PDF de los 349 presentados, los lee y guarda lo que dicen."""
        def hacer(M, cfg, cons):
            rutas = self._elegir_pdf()
            return M.anadir(cfg, rutas) if rutas else {'leidos': [], 'mal': []}
        return self._349(hacer, escribe=True)

    def ficheros349(self, trimestre, nif='', periodo=''):
        """Escribe los ficheros del 349 que faltan por presentar en un trimestre, o el de una sociedad, y abre su carpeta."""
        def hacer(M, cfg, cons):
            from controlsii import extraer as X
            r = M.generar_uno(cfg, cons, nif, periodo) if nif else M.generar(cfg, cons, trimestre)
            X.abrir(r['carpeta'])
            return r
        return self._349(hacer)

    def excel349(self, trimestre):
        def hacer(M, cfg, cons):
            from controlsii import extraer as X
            ruta = M.escribir_excel(cfg, cons, trimestre)
            X.abrir(ruta)
            return {'ruta': ruta}
        return self._349(hacer)

    # ---- las sanciones por llevar mal el SII (sanciones.py)
    def _sanciones(self, hacer):
        from controlsii import sanciones
        return _sencillo(self._impuestos(sanciones, hacer))

    def sanciones(self):
        """La posible sanción de cada sociedad y trimestre por lo que llegó tarde al SII, y lo que falta por enviar."""
        return self._sanciones(lambda Z, cfg, cons: Z.resumen(cfg, cons, _comparado(cfg)))

    def sancion_facturas(self, nif, trimestre):
        return self._sanciones(lambda Z, cfg, cons: Z.facturas_de(cfg, cons, nif, trimestre))

    def sancion_caso(self, nif, importe):
        """Qué pasaría si hoy llegara tarde una factura de ese importe."""
        return self._sanciones(lambda Z, cfg, cons: Z.caso(cons, nif, importe))

    def sancion_plazos(self, que, notificada, importe=''):
        """Hasta cuándo se puede alegar, pagar o recurrir una sanción notificada ese día ('aaaa-mm-dd')."""
        def hacer(Z, cfg, cons):
            try:
                dia = date.fromisoformat(str(notificada or ''))
            except ValueError:
                dia = None
            return Z.plazos_de(que, dia, str(importe or '').strip())
        return self._sanciones(hacer)

    def sanciones_excel(self):
        """Todas las posibles sanciones con sus facturas, en «3. Informes», y lo abre."""
        def hacer(Z, cfg, cons):
            from controlsii import extraer as X
            ruta = Z.escribir_excel(cfg, cons, _comparado(cfg))
            X.abrir(ruta)
            return {'ruta': ruta}
        return self._sanciones(hacer)

    # ---- las equivalencias de cada programa contable (equivalencias.py)
    def equivalencias(self):
        """Una ficha por programa contable: sus códigos de IVA, sus columnas, sus documentos y los nombres de las sociedades."""
        from controlsii import equivalencias as Q
        return self._iva(lambda V, cfg, cons: dict(Q.pantalla(cfg, cons), puede=not _no_puede(cfg, en_curso=False)))

    def _equivalencia(self, hacer):
        from controlsii import equivalencias as Q
        return self._iva(lambda V, cfg, cons: hacer(Q, cfg), escribe=True)

    def equivalencia_columnas(self, firma, columnas):
        """Qué columna es cada dato en los ficheros de un formato: {campo: [índices]}."""
        return self._equivalencia(lambda Q, cfg: Q.guardar_columnas(cfg, firma, columnas or {}))

    def equivalencia_documentos(self, programa, valores, libros=None):
        """Qué es cada tipo de documento ({valor: 'E', 'E-', 'R', 'R-' o '-'}) y de qué libro es cada fichero que no lo dice."""
        return self._equivalencia(lambda Q, cfg: Q.guardar_documentos(cfg, programa, valores or {}, libros or {}))

    def equivalencia_sociedades(self, programa, valores):
        return self._equivalencia(lambda Q, cfg: Q.guardar_sociedades(cfg, programa, valores or {}))

    def equivalencia_nombre(self, programa, nombre):
        return self._equivalencia(lambda Q, cfg: Q.renombrar(cfg, programa, nombre))

    # ---- sociedades y certificados
    def sociedades(self):
        from controlsii import certificados as CERT
        from controlsii import descarga as D
        from controlsii import extraer as X
        from controlsii import equipo as E
        cfg = C.cargar()
        if cfg is None:
            return {'ok': False, 'mensaje': 'Control SII aún no está configurado.'}
        consulta = E.es_consulta(cfg)
        if consulta:  # los certificados están en el ordenador que descarga, no en este
            info = E.leer(cfg, E.EQUIPO)
            certs, err = [], ''
        else:
            certs, err = CERT.listar()
        pats = (cfg.get('certificados') or {}).get('patrones_subject')
        try:
            ctl = X.control(X.carpeta_consolidado(cfg))
        except X.SinDatos:
            ctl = {}
        res = _estado_ultima(cfg) or {}
        estado_soc = {s.get('sociedad'): s.get('estado') for s in res.get('sociedades') or []}
        filas = []
        for s in cfg['sociedades']:
            cert = estado_cert(E.cert_publicado(info, s['nif']) if consulta else CERT.buscar(certs, s['nif'], pats))
            if consulta and not info:
                cert = {'estado': 'desconocido', 'texto': 'Lo sabe el ordenador que descarga', 'clase': 'p-gris', 'hasta': ''}
            e = estado_soc.get(s['nombre'])
            marca, color, texto = D.ESTADOS.get(e, ('', '', 'sin descargar' if not e else e))
            f = ctl.get(s['nif']) or {}
            filas.append({'nombre': s['nombre'], 'nif': s['nif'], 'cert': cert,
                          'sii': {'texto': texto[:1].upper() + texto[1:], 'clase': {'green': 'p-ok', 'yellow': 'p-aviso', 'red': 'p-mal'}.get(color, 'p-gris')},
                          'rec': f.get('Rec_Cerrado_Hasta') or '', 'emi': f.get('Emi_Cerrado_Hasta') or ''})
        conf = {s['nif'] for s in cfg['sociedades']}
        otros = [{'nif': c['nif'], 'nombre': c['nombre'], 'hasta': c['hasta'].strftime('%d/%m/%Y')}
                 for c in CERT.de_sociedades(certs) if c['nif'] not in conf]
        return {'ok': True, 'filas': filas, 'otros': otros, 'error': err or '', 'consulta': consulta,
                'quien': E.texto_quien(info) if consulta else ''}

    # ---- configuración (el asistente, en la ventana)
    def config_actual(self):
        from controlsii import asistente as AS
        from controlsii import panel as PA
        from controlsii import programar as P
        cfg = C.cargar()
        base = cfg or C.nueva()
        prog = base.get('programacion') or {'frecuencia': 'manual'}
        f = prog.get('frecuencia', 'manual')
        toca = P.proxima(prog, datetime.now())
        return {'configurado': cfg is not None, 'carpeta': AS.carpeta_sugerida(cfg), 'proxima': PA.cuando(toca, datetime.now()) if toca else '',
                'programa': P.describir(prog), 'informes': (cfg or {}).get('rutas', {}).get('informes') or '',
                'modo': base.get('modo') or 'descarga',
                'desde': str(base.get('desde') or C.DESDE_SII).replace('-', '/'),
                'programacion': {'frecuencia': f, 'dia': prog.get('dia', 0 if f != 'mensual' else 17),
                                 'hora': prog.get('hora', '09:00')},
                'aviso': base.get('aviso', 'siempre'), 'dias': P.DIAS}

    def _elegir_pdf(self):
        """La ventana normal de Windows para elegir uno o varios PDF, en la carpeta de la última vez. [] si se cancela."""
        import webview
        if self._ventana is None:
            return []
        rutas = list(self._ventana.create_file_dialog(webview.FileDialog.OPEN, directory=self._carpeta_pdf, allow_multiple=True,
                                                      file_types=('PDF de la AEAT (*.pdf)',)) or ())
        self._carpeta_pdf = os.path.dirname(rutas[0]) if rutas else self._carpeta_pdf
        return rutas

    def elegir_carpeta(self, inicial=''):
        """La ventana normal de Windows para elegir carpeta. Devuelve la ruta o '' si se cancela."""
        import webview
        if self._ventana is None:
            return ''
        r = self._ventana.create_file_dialog(webview.FileDialog.FOLDER,
                                             directory=inicial if inicial and os.path.isdir(inicial) else '')
        return (r[0] if isinstance(r, (list, tuple)) else r or '') if r else ''

    def revisar_carpeta(self, carpeta):
        """Sin crear nada: si la ruta vale y si ya tiene descargas del SII (y de qué sociedades)."""
        from controlsii import asistente as AS
        try:
            c = AS.normalizar_carpeta(carpeta)
        except ValueError as e:
            return {'ok': False, 'mensaje': str(e)}
        from controlsii import equipo as E
        descargas = c if C.es_carpeta_descargas(c) else os.path.join(c, C.SUB_DESCARGAS)
        existia = C.es_carpeta_descargas(descargas)
        raiz = os.path.dirname(descargas) if existia and descargas == c else c
        info = E.leer({'carpeta_datos': raiz}, E.EQUIPO) or {}
        otro = (info.get('descarga') or {}).get('pc') not in (None, '', E.quien()['pc'])
        return {'ok': True, 'carpeta': c, 'existia': existia, 'otro': E.texto_quien(info) if otro else '',
                'sociedades': C.sociedades_existentes(descargas) if existia else []}

    def revisar_equipo(self, carpeta):
        """Para unirse a un equipo: si la carpeta es la que llena otro ordenador, de quién y qué trae."""
        from controlsii import equipo as E
        try:
            r = E.revisar(carpeta)
        except ValueError as e:
            return {'ok': False, 'mensaje': str(e)}
        return {'ok': True, 'carpeta': r['carpeta'], 'sociedades': len(r['sociedades']), 'quien': r['quien'],
                'ultima': dia_y_hora(r['ultima'])}

    def unirse_equipo(self, carpeta):
        """Este ordenador pasa a consultar la carpeta del equipo (sin descargar ni programar nada)."""
        from controlsii import equipo as E
        if self._descargando:
            return {'ok': False, 'mensaje': 'Espera a que termine la descarga.'}
        try:
            cfg, r = E.unirse(C.cargar() or C.nueva(), carpeta)
        except ValueError as e:
            return {'ok': False, 'mensaje': str(e)}
        except OSError as e:
            return {'ok': False, 'mensaje': 'No puedo guardar la configuración: %s' % e}
        return {'ok': True, 'resumen': {'carpeta': cfg['carpeta_datos'], 'sociedades': len(cfg['sociedades']),
                                        'quien': r['quien'] or 'el ordenador que descarga',
                                        'informes': cfg['rutas']['informes']}}

    def candidatos(self, carpeta=''):
        """Sociedades para elegir: las de los certificados instalados, las ya configuradas y las que trae la carpeta."""
        from controlsii import certificados as CERT
        certs, err = CERT.listar()
        cfg = C.cargar() or C.nueva()
        pats = (cfg.get('certificados') or {}).get('patrones_subject')
        actuales = OrderedDict((s['nif'], s) for s in cfg.get('sociedades') or [])
        existentes = self.revisar_carpeta(carpeta).get('sociedades', []) if carpeta else []
        out = OrderedDict()
        for c in CERT.de_sociedades(certs):
            previa = actuales.get(c['nif']) or {}
            out[c['nif']] = {'nif': c['nif'], 'nombre': previa.get('nombre') or c['nombre'],
                             'carpeta': previa.get('carpeta'), 'cert': estado_cert(c),
                             'marcada': not actuales or c['nif'] in actuales, 'origen': 'certificado'}
        for s in list(actuales.values()) + existentes:
            if s['nif'] in out:
                if not out[s['nif']]['carpeta'] and s.get('carpeta'):
                    out[s['nif']]['carpeta'] = s['carpeta']
                continue
            out[s['nif']] = {'nif': s['nif'], 'nombre': s['nombre'], 'carpeta': s.get('carpeta'),
                             'cert': estado_cert(CERT.buscar(certs, s['nif'], pats)), 'marcada': True,
                             'origen': 'configurada' if s['nif'] in actuales else 'carpeta'}
        return {'ok': True, 'sociedades': list(out.values()), 'error': err or ''}

    def buscar_nif(self, nif):
        """Un NIF escrito a mano: si es válido y si su certificado está en este ordenador."""
        from controlsii import certificados as CERT
        from controlsii.nif import validar
        n, err = validar(nif)
        if err:
            return {'ok': False, 'mensaje': err}
        cfg = C.cargar() or C.nueva()
        certs, _ = CERT.listar()
        c = CERT.buscar(certs, n, (cfg.get('certificados') or {}).get('patrones_subject'))
        return {'ok': True, 'nif': n, 'nombre': c['nombre'] if c else '', 'carpeta': None, 'cert': estado_cert(c),
                'marcada': True, 'origen': 'añadida'}

    def guardar_configuracion(self, datos):
        """La configuración entera (la primera vez, o al pasar de consultar a descargar) o solo lo que se cambia: lo que no llega en datos
        se queda como está. Con {'relevo': True}, este ordenador pasa a ser el que descarga la carpeta, sin cambiar nada más."""
        from controlsii import asistente as AS
        from controlsii import equipo as E
        from controlsii import programar as P
        cfg, datos = C.cargar(), datos or {}
        if self._descargando or (cfg and E.candado(cfg)):
            return {'ok': False, 'mensaje': 'Espera a que termine la descarga.'}
        if cfg is None or E.es_consulta(cfg):  # hace falta todo
            cfg = cfg or C.nueva()
            datos = dict({'carpeta': '', 'desde': '', 'sociedades': [], 'programacion': {}, 'aviso': 'siempre'}, **datos)
        elif not datos.get('relevo') and _no_puede(cfg, en_curso=False):
            return {'ok': False, 'mensaje': _no_puede(cfg, en_curso=False)}
        try:
            cfg, avisos = AS.aplicar(cfg, *(datos.get(k) for k in ('carpeta', 'desde', 'sociedades', 'programacion', 'aviso')))
        except ValueError as e:
            return {'ok': False, 'mensaje': str(e)}
        except OSError as e:
            return {'ok': False, 'mensaje': 'No puedo crear la carpeta: %s' % e}
        return {'ok': True, 'avisos': avisos,
                'resumen': {'carpeta': cfg['carpeta_datos'], 'desde': cfg['desde'].replace('-', '/'),
                            'sociedades': len(cfg['sociedades']), 'programa': P.describir(cfg.get('programacion'))}}

    # ---- flujos con preguntas
    def flujo(self, clave):
        flujos = _flujos()
        if clave not in flujos:
            return {'ok': False, 'mensaje': 'No sé abrir «%s».' % clave}
        if self._puente is not None:
            return {'ok': False, 'mensaje': 'Ya hay algo abierto: termínalo o cancélalo.'}
        if self._descargando:
            return {'ok': False, 'mensaje': 'Espera a que termine la descarga.'}
        if clave in ('comparar', 'programar'):
            motivo = _no_puede(C.cargar(), en_curso=clave == 'comparar')
            if motivo:
                return {'ok': False, 'mensaje': motivo}
        p = self._puente = PuenteWeb(self, clave)
        threading.Thread(target=self._correr, args=(p, flujos[clave]), daemon=True).start()
        return {'ok': True}

    def _correr(self, p, fn):
        estado = 'ok'
        with ui.con_puente(p):
            try:
                fn()
            except Cancelado:
                estado = 'cancelado'
            except Exception as e:  # noqa: BLE001 - que un fallo no deje la ventana colgada
                from controlsii import problema
                problema.registrar_error(e)
                estado = 'error'
                try:
                    ui.error('Algo ha fallado: %s' % ui.escape(str(e)))
                    ui.info('Puedes avisar con «Enviar un problema»: el detalle va en el informe.')
                except Cancelado:
                    pass
        self._puente = None
        if not self._cerrada:
            self._js('cs.flujo', {'tipo': 'fin', 'clave': p.clave, 'estado': estado,
                                  'html': a_html(p.pagina_final(), p.ancho)})

    def responder(self, valor):
        p = self._puente
        if p is None or not p.esperando:
            return False
        p.respuestas.put(valor)
        return True

    def cancelar(self, esperar=False):
        """Cancela el flujo abierto. esperar: hasta que se cierre (unos segundos como mucho), para poder abrir otra cosa
        justo después, como al irse a otra pantalla con una pregunta sin contestar."""
        p = self._puente
        if p is None:
            return False
        p.cancelado = True
        fin = time.monotonic() + (3 if esperar else 0)
        while self._puente is p and time.monotonic() < fin:
            time.sleep(0.05)
        return True
