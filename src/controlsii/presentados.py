"""Los modelos ya presentados: lee el PDF que da la AEAT al presentar un 322, un 353 o un 303 y saca su justificante, el día y cada casilla.

En el formulario, el número de cada casilla está a la izquierda de su importe y a la misma altura. Así que para cada importe se busca el número
más cercano. No depende de en qué sitio exacto esté cada casilla, que cambia de un año a otro.
"""
import re
from datetime import datetime
from decimal import Decimal

from controlsii import leer_pdf
from controlsii.modelos import GRUPO

_NIF = re.compile(r'[A-Z]\d{7}[0-9A-Z]|\d{8}[A-Z]')
_IMPORTE = re.compile(r'-?\d{1,3}(?:\.\d{3})*,\d\d')
_JUSTIFICANTE = re.compile(r'\d{13}')
_LEJOS = 150  # puntos: lo más lejos que puede estar un importe de su casilla
_FILA = 6  # y lo que pueden bailar dos textos de la misma fila


def _numero(s):
    return Decimal(s.replace('.', '').replace(',', '.'))


def _casillas(textos):
    """{número: importe} de una página: cada importe, con el número de casilla que tiene a su izquierda."""
    numeros = [(x, y, s) for x, y, s in textos if re.fullmatch(r'\d{2,3}', s)]
    # alguna va en vertical, con cada cifra por su lado: la [64]
    numeros += [(x, y, s + t) for (x, y, s), (a, b, t) in zip(textos, textos[1:]) if re.fullmatch(r'\d\d', s + t) and abs(a - x) < 3 and abs(b - y) < 12]
    out = {}
    for x, y, s in textos:
        if not _IMPORTE.fullmatch(s):
            continue
        cerca = [(n[0], n[2]) for n in numeros if 0 < x - n[0] < _LEJOS and abs(y - n[1]) <= _FILA]
        if cerca:
            out.setdefault(int(max(cerca)[1]), _numero(s))
    return out


def _al_lado(textos, etiqueta, patron, ancho=200):
    """El primer texto que cumple el patrón a la derecha de una etiqueta y en su fila, o dentro de ella."""
    for x, y, s in textos:
        if not s.startswith(etiqueta):
            continue
        m = re.search(patron, s[len(etiqueta):])
        if m:
            return m.group()
        suyos = sorted((a, t) for a, b, t in textos if x < a < x + ancho and abs(b - y) <= _FILA)
        for _, t in suyos:
            m = re.search(patron, t)
            if m:
                return m.group()
    return ''


def _marcado(textos, etiqueta):
    """¿Hay una X a la derecha de esa etiqueta y en su fila?"""
    return any(s == 'X' and abs(b - y) <= _FILA and 0 < a - x < 280 for a, b, s in textos for x, y, t in textos if t.startswith(etiqueta))


def _actividad(textos):
    """(código, epígrafe del IAE) de la actividad principal, que solo está en la página de diciembre."""
    for x, y, s in sorted(textos, key=lambda t: -t[1]):
        if re.fullmatch(r'[AB]0[1-5]', s):
            return s, next((t for a, b, t in sorted(textos) if a > x and abs(b - y) <= _FILA and re.fullmatch(r'\d{1,4}', t)), '')
    return '', ''


def _entidades(textos):
    """Las sociedades de un 353, por su orden: en cada fila, el NIF, su resultado, la participación y el justificante de su 322. Un resultado de
    cero no sale escrito, así que lo que es cada cifra lo dice su columna."""
    out, columna = [], min((x for x, _, s in textos if s.startswith('% de participaci')), default=360)
    for x, y, nif in sorted((t for t in textos if _NIF.fullmatch(t[2])), key=lambda t: -t[1]):
        fila = sorted((a, s) for a, b, s in textos if a > x and abs(b - y) <= _FILA)
        importes = [(a > columna, _numero(s)) for a, s in fila if _IMPORTE.fullmatch(s)]
        just = next((s for _, s in fila if _JUSTIFICANTE.fullmatch(s)), '')
        if just:
            out.append({'nif': nif, 'resultado': next((v for de_la_otra, v in importes if not de_la_otra), Decimal(0)),
                        'participacion': next((v for de_la_otra, v in importes if de_la_otra), None), 'justificante': just})
    return out


def _quien(textos):
    """(NIF, nombre) de quien presenta un 303: van los dos en la misma fila, debajo de sus títulos."""
    for x, y, nif in sorted((t for t in textos if _NIF.fullmatch(t[2])), key=lambda t: -t[1]):
        return nif, next((s for a, b, s in sorted(textos) if a > x and abs(b - y) <= _FILA), '')
    return '', ''


# dónde dice cada modelo el justificante del que corrige
_ANTERIOR = {'322': 'Número de justificante de la autoliquidación', '303': 'En este caso, consigne a continuación el número de justificante'}


def leer(ruta):
    """{'modelo', 'mes', 'nif', 'nombre', 'grupo', 'redeme', 'voluntario' (si lleva el SII porque quiere, en el 303), 'actividad' (código y epígrafe, en
    diciembre), 'justificante', 'cuando' (datetime o None), 'casillas', 'entidades' (solo el 353), 'anterior' (el justificante de la que corrige, o ''),
    'sin_actividad'}. leer_pdf.NoSeLee, con el motivo, si no es un 322, un 353 o un 303 presentado."""
    paginas = [[(x, y, s.strip()) for x, y, s in p if s.strip(' .')] for p in leer_pdf.textos(ruta)]
    portada, primera = paginas[0], paginas[1] if len(paginas) > 1 else []
    modelo = _al_lado(portada, 'Modelo', r'\b(322|353|303)\b') or _al_lado(portada, 'MODELO', r'\b(322|353|303)\b')
    just = _al_lado(portada, 'Número de justificante', r'\d{13}', 400)
    if not modelo or not just:
        raise leer_pdf.NoSeLee('No es el PDF de un 322, un 353 o un 303 presentado: tiene que ser el que da la AEAT al presentarlo.')
    cuando = _al_lado(portada, 'Presentación realizada el', r'\d\d-\d\d-\d{4} a las \d\d:\d\d(:\d\d)?', 400)
    anio, mes = _al_lado(primera, 'Ejercicio', r'20\d\d', 90), _al_lado(primera, 'Período', r'\b(0[1-9]|1[0-2])\b', 90)
    if modelo == '303':
        nif, nombre = _quien(primera)
        if _al_lado(primera, 'Período', r'\b[1-4]T\b', 90):
            raise leer_pdf.NoSeLee('Es un 303 trimestral: quien lleva el SII lo presenta cada mes.')
    else:
        nif, nombre = _al_lado(primera, 'Sujeto pasivo', _NIF.pattern) or _al_lado(primera, 'Declarante', _NIF.pattern), ''
    if not (anio and mes and nif):  # en algunos, la AEAT pone una letra que no dice qué letras son
        raise leer_pdf.NoSeLee('Es un %s presentado, pero su texto no se puede leer. Su justificante es el %s: puedes escribirlo a mano.' % (modelo, just))
    casillas = {}
    for p in paginas[1:]:
        for k, v in _casillas(p).items():
            casillas.setdefault(k, v)
    return {'modelo': modelo, 'mes': '%s/%s' % (anio, mes), 'nif': nif, 'justificante': just, 'casillas': casillas, 'entidades': _entidades(primera) if modelo == '353' else [],
            'nombre': nombre or _al_lado(portada, 'Apellidos y Nombre', r'(?<=: ).+|^[^:]+$', 400), 'grupo': _al_lado(primera, 'Nº Grupo', GRUPO.pattern),
            'redeme': _marcado(primera, 'Sujeto pasivo inscrito en el Registro'), 'voluntario': _marcado(primera, 'Sujeto pasivo acogido voluntariamente al SII'),
            'actividad': next((a for a in map(_actividad, paginas[2:]) if a[0]), ('', '')),
            'cuando': _cuando(cuando), 'anterior': next((a for p in paginas[1:] for a in [_al_lado(p, _ANTERIOR.get(modelo, _ANTERIOR['322']), r'\d{13}', 520)] if a), ''),
            'sin_actividad': any(_marcado(p, 'Sin actividad') for p in paginas[1:])}


def _cuando(s):
    m = re.match(r'(\d\d)-(\d\d)-(\d{4}) a las (\d\d):(\d\d)', s)
    return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)), int(m.group(4)), int(m.group(5))) if m else None
