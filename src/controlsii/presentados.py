"""Los modelos ya presentados: lee el PDF que da la AEAT al presentar un 322, un 353, un 303 o un 349 y saca su justificante, el día y cada casilla.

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
    """{'modelo', 'mes', 'nif', 'nombre', 'grupo', 'redeme', 'actividad' (código y epígrafe, en diciembre), 'justificante', 'cuando' (datetime o None),
    'casillas', 'entidades' (solo el 353), 'anterior' (el justificante de la que corrige, o ''), 'sin_actividad'}. leer_pdf.NoSeLee, con el motivo, si no es
    un 322, un 353 o un 303 presentado."""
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
            raise leer_pdf.NoSeLee('Es un 303 trimestral, y aquí solo se hacen los mensuales.')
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
            'redeme': _marcado(primera, 'Sujeto pasivo inscrito en el Registro'),
            'actividad': next((a for a in map(_actividad, paginas[2:]) if a[0]), ('', '')),
            'cuando': _cuando(cuando), 'anterior': next((a for p in paginas[1:] for a in [_al_lado(p, _ANTERIOR.get(modelo, _ANTERIOR['322']), r'\d{13}', 520)] if a), ''),
            'sin_actividad': any(_marcado(p, 'Sin actividad') for p in paginas[1:])}


def _despues(textos, etiqueta):
    """Lo que se ha escrito en una hoja del 349, con lo que mide: la AEAT lo pone todo detrás de su justificante, y antes solo hay rótulos."""
    i = next((i for i, (_, _, s) in enumerate(textos) if s.startswith(etiqueta)), len(textos))
    return textos[i + 1:]


def _filas_349(textos):
    """Los operadores de una hoja, cada uno en su fila: [{'pais', 'numero', 'nombre', 'clave', 'importes', 'ejercicio', 'periodo'}]. En una rectificación
    puede haber datos en la fila de debajo."""
    paises = sorted(((x, y, s) for x, y, s in textos if re.fullmatch(r'[A-Z]{2}', s) and x < 60), key=lambda t: -t[1])
    out = []
    for i, (x, y, pais) in enumerate(paises):
        hasta = paises[i + 1][1] + _FILA if i + 1 < len(paises) else y - 60
        fila = [s for _, s in sorted((a, s) for a, b, s in textos if a > x and abs(b - y) <= _FILA)]
        suyos = fila + [s for _, _, s in sorted((-b, a, s) for a, b, s in textos if y - _FILA > b > hasta)]
        dice = lambda patron, xs=suyos[2:]: next((s for s in xs if re.fullmatch(patron, s)), '')  # noqa: E731
        out.append({'pais': pais, 'numero': suyos[0] if suyos else '', 'nombre': suyos[1] if len(suyos) > 1 else '', 'clave': dice('[EMHATSIRDC]'),
                    'importes': [_numero(s) for s in suyos if _IMPORTE.fullmatch(s)], 'ejercicio': dice(r'20\d\d'), 'periodo': dice(r'0[1-9]|1[0-2]|[1-4]T|0A')})
    return out


def leer_349(ruta):
    """{'periodo' ('2026/1T' o '2026/03'), 'nif', 'nombre', 'justificante', 'cuando', 'complementaria' (¿se añade a la anterior?), 'telefono', 'contacto', 'operadores':
    [{'pais', 'numero', 'nombre', 'clave', 'base'}], 'rectificaciones': [{…, 'periodo', 'base', 'declarada'}] o None si no se entienden}. leer_pdf.NoSeLee, con
    el motivo, si no es un 349 presentado o si lo leído no suma lo que dice su resumen."""
    paginas = [[(x, y, s.strip()) for x, y, s in p if s.strip(' .')] for p in leer_pdf.textos(ruta)]
    portada, resumen = paginas[0], paginas[1] if len(paginas) > 1 else []
    just = _al_lado(portada, 'Número de justificante', r'\d{13}', 400)
    if not (_al_lado(portada, 'Modelo', r'\b349\b') or _al_lado(portada, 'MODELO', r'\b349\b')) or not just:
        raise leer_pdf.NoSeLee('No es el PDF de un 349 presentado: tiene que ser el que da la AEAT al presentarlo.')
    # los rótulos de algunos años no dicen qué letras son: los datos se buscan por cómo están colocados. El período va debajo del ejercicio, y el
    # nombre de la persona de contacto, a la izquierda de su teléfono
    nif = next((s for _, _, s in resumen if _NIF.fullmatch(s)), '')
    x0, y0, anio = next((t for t in resumen if re.fullmatch(r'20\d\d', t[2])), (0, 0, ''))
    periodo = next((s for x, y, s in resumen if re.fullmatch(r'0[1-9]|1[0-2]|[1-4]T', s) and abs(x - x0) < 40 and 0 < y0 - y < 40), '')
    x0, y0, telefono = next((t for t in resumen if re.fullmatch(r'\d{9}', t[2]) and t[0] > 200), (0, 0, ''))
    if not (anio and periodo and nif):
        raise leer_pdf.NoSeLee('Es un 349 presentado, pero su texto no se puede leer.')
    en = lambda n: next((s for a, b, s in resumen for x, y, t in resumen if t == n and a > x and abs(b - y) <= _FILA), '0')  # noqa: E731
    operadores, rectificaciones = [], []
    for p in paginas[2:]:
        for x in _filas_349(_despues(p, 'Número justificante')):
            (rectificaciones if x['ejercicio'] and x['ejercicio'] != anio or len(x['importes']) > 1 else operadores).append(x)
    ops = [dict({k: x[k] for k in ('pais', 'numero', 'nombre', 'clave')}, base=x['importes'][0]) for x in operadores if x['importes'] and x['clave']]
    cuantos, suma = en('01'), en('02')
    if str(len(ops)) != cuantos.replace('.', '') or sum((x['base'] for x in ops), Decimal(0)) != _numero(suma):
        raise leer_pdf.NoSeLee('Es un 349 presentado, pero lo que se lee de sus operadores no suma lo que dice su resumen.')
    rec = [dict({k: x[k] for k in ('pais', 'numero', 'nombre', 'clave')}, periodo='%s/%s' % (x['ejercicio'] or anio, x['periodo']), base=x['importes'][0], declarada=x['importes'][1])
           for x in rectificaciones if len(x['importes']) == 2 and x['periodo'] and x['clave']]
    bien = str(len(rec)) == en('03').replace('.', '') and sum((x['base'] for x in rec), Decimal(0)) == _numero(en('04'))
    return {'periodo': '%s/%s' % (anio, periodo), 'nif': nif, 'nombre': _al_lado(portada, 'Apellidos y Nombre', r'(?<=: ).+|^[^:]+$', 400), 'justificante': just,
            'cuando': _cuando(_al_lado(portada, 'Presentación realizada el', r'\d\d-\d\d-\d{4} a las \d\d:\d\d(:\d\d)?', 400)),
            'complementaria': _marcado(resumen, 'Declaración complementaria'), 'telefono': telefono,
            'contacto': next((s for x, y, s in resumen if telefono and x < x0 and abs(y - y0) <= _FILA), ''), 'operadores': ops, 'rectificaciones': rec if bien else None}


def _cuando(s):
    m = re.match(r'(\d\d)-(\d\d)-(\d{4}) a las (\d\d):(\d\d)', s)
    return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)), int(m.group(4)), int(m.group(5))) if m else None
