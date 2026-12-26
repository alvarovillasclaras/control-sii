"""Contestar a los clientes y proveedores que presentan el 347 y piden confirmar los importes del año.

Las sociedades que están en el SII no presentan el 347 (artículo 32.e del Real Decreto 1065/2007), pero quien les compra o
les vende puede que sí, y antes de presentarlo pregunta. Con lo descargado del SII se sabe qué contestar: lo que suma cada
tercero en el año, con IVA y por trimestres, con las compras y las ventas por separado.

- **Los importes** salen de declarados.py, que decide qué va en el 347, con el periodo en que se declaró cada factura: es el de
  su anotación en los libros, el que pide el 347.
- **Las diferencias** se explican, si se puede, con las facturas (explicar): la que cada uno tiene en un trimestre, la que
  al otro le falta, el abono que no ha descontado o unos importes que venían sin IVA.
- **La respuesta** sale escrita, para enviarla desde el correo de la persona o guardarla en PDF. Aquí nada se envía solo.
- **Las peticiones** se guardan en <carpeta de datos>/.control-sii/respuestas_347.json, con lo demás que comparte el
  equipo (equipo.py): las apunta el ordenador que descarga y las ven todos.

Las facturas con retención no van en el 347, porque se declaran en el 190 o en el 180 (artículo 33.2.i y consulta
V2201-17 de la DGT). El SII no dice cuáles la llevan: lo apunta la persona, en la petición o en la lista de declarados, y
vale para todos los años.
"""
import itertools
import json
import os
from datetime import date, datetime, timedelta

from controlsii import config as C
from controlsii import equipo as E
from controlsii.nif import normalizar as nif_norm
from controlsii.textos import dia, euros

FICHERO = 'respuestas_347.json'
UMBRAL = 300506  # 3.005,06 €: por debajo, en el año, no se declara. Los importes de este módulo van en céntimos
LIBROS = {'recibidas': 'Compras', 'emitidas': 'Ventas'}
ORDINAL = ('1.er', '2.º', '3.er', '4.º')
CENTIMOS = 5  # hasta aquí, por trimestre, es el redondeo de cada programa: coincide
REDONDEO = 100  # y hasta un euro se dice que será el redondeo, sin buscar facturas
MUCHOS = 12  # con más facturas de otro trimestre no se prueban todas las combinaciones


# ------------------------------------------------------------------ importes y trimestres
def centimos(v):
    return int(round((v or 0) * 100))


def eur(c):
    """12345 → «123,45 €»."""
    return euros(c / 100)


def anio_propuesto(hoy):
    """De qué año se está contestando: el 347 se presenta en febrero del siguiente."""
    return hoy.year - 1 if hoy.month <= 6 else hoy.year


def plazo(anio):
    """El último día para presentar el 347 de un año: fin de febrero del siguiente o, si cae en sábado o domingo, el lunes."""
    d = date(anio + 1, 3, 1) - timedelta(days=1)
    return d + timedelta(days=(7 - d.weekday()) % 7 if d.weekday() > 4 else 0)


def _trimestre(iso, anio):
    """En qué trimestre cae una fecha, contando desde el primero de «anio»: 0 a 3 en el año, -1 el último del anterior y 4
    el primero del siguiente. None si no hay fecha."""
    return (int(iso[:4]) - anio) * 4 + (int(iso[5:7]) - 1) // 3 if iso else None


def nombre_trimestre(q, anio):
    """«3.er trimestre» o, si es de otro año, «1.er trimestre de 2027»."""
    a = q // 4
    return ORDINAL[q % 4] + ' trimestre' + (' de %d' % (anio + a) if a else '')


def nuestros(facturas, anio):
    """Lo que suman esas facturas en cada trimestre del año, en céntimos."""
    t = [0, 0, 0, 0]
    for f in facturas:
        q = _trimestre(f['periodo'], anio)
        if q is not None and 0 <= q <= 3:
            t[q] += centimos(f['total'])
    return t


def comparar(mios, suyos):
    """Cómo se parecen nuestros cuatro trimestres a lo que dicen ellos (los cuatro, solo el total o nada): «igual»,
    «reparto» (el año coincide y los trimestres no), «distinta» o «sin» (no han dado importes)."""
    if not suyos:
        return 'sin'
    if abs(sum(mios) - sum(suyos)) > CENTIMOS * len(suyos):
        return 'distinta'
    return 'igual' if len(suyos) == 1 or all(abs(a - b) <= CENTIMOS for a, b in zip(mios, suyos)) else 'reparto'


# ------------------------------------------------------------------ qué explica una diferencia
def _posibles(facturas, anio, libro):
    """Las facturas que el otro puede tener en un trimestre distinto: (factura, el nuestro, el suyo).

    En las compras, ellos emiten y declaran por la fecha de la factura; nosotros, cuando la registramos. En las ventas es
    al revés y no se sabe cuándo la registraron: puede ser cualquiera de los últimos 45 días de un trimestre."""
    out = []
    for f in facturas:
        a = _trimestre(f['periodo'], anio)
        if a is None:
            continue
        if libro == 'recibidas':
            b = _trimestre(f['expedicion'], anio)
        else:
            siguiente = date(anio + (a + 1) // 4, (a + 1) % 4 * 3 + 1, 1)
            b = a + 1 if (siguiente - date.fromisoformat(f['expedicion'] or f['periodo'])).days <= 45 else a
        if b is not None and a != b and (0 <= a <= 3 or 0 <= b <= 3):
            out.append((f, a, b))
    return out


def _mover(resto, cambios, trimestral):
    """Lo que quedaría sin explicar si el otro tiene esas facturas en su trimestre y no en el nuestro."""
    r = list(resto)
    for f, a, b in cambios:
        t = centimos(f['total'])
        if 0 <= a <= 3:
            r[a if trimestral else 0] -= t
        if 0 <= b <= 3:
            r[b if trimestral else 0] += t
    return r


def _falta(r):
    return sum(abs(x) for x in r)


def _justas(resto, posibles, trimestral):
    """Las menos facturas de otro trimestre que lo explican todo, si las hay."""
    cero = CENTIMOS * len(resto)
    if len(posibles) > MUCHOS:
        return posibles if _falta(_mover(resto, posibles, trimestral)) <= cero else []
    for n in range(1, len(posibles) + 1):
        for grupo in itertools.combinations(posibles, n):
            if _falta(_mover(resto, grupo, trimestral)) <= cero:
                return list(grupo)
    return []


def _aproximadas(resto, posibles, trimestral, por_fecha, cuadra):
    """Las que explican una parte. En las compras se parte de todas, que es lo que dice la norma, y se quitan las que alejan
    los importes (esas las tienen donde nosotros) hasta que lo que queda «cuadra», porque es justo alguna factura. En las
    ventas, una o dos que dejen a cero algún trimestre."""
    if por_fecha:
        grupo, r = list(posibles), _mover(resto, posibles, trimestral)
        while grupo and not (len(posibles) - len(grupo) < MUCHOS and cuadra(r, grupo)):
            sin = {i: _mover(r, [(f, b, a)], trimestral) for i, (f, a, b) in enumerate(grupo)}  # deshaciendo cada una
            i = min(sin, key=lambda k: _falta(sin[k]))
            if _falta(sin[i]) >= _falta(r):
                break
            r = sin[i]
            del grupo[i]
        if _falta(r) < _falta(resto):
            return grupo
    for n in (1, 2):
        for grupo in itertools.combinations(posibles[-60:], n):
            r = _mover(resto, grupo, trimestral)
            if _falta(r) < _falta(resto) and any(abs(x) <= CENTIMOS < abs(y) for x, y in zip(r, resto)):
                return list(grupo)
    return []


def _que_suman(facturas, objetivo):
    """Una factura, o dos, que sumen justo eso; o nada."""
    for f in facturas:
        if abs(centimos(f['total']) - objetivo) <= CENTIMOS:
            return [f]
    for par in itertools.combinations(facturas[:300], 2):
        if abs(sum(centimos(f['total']) for f in par) - objetivo) <= CENTIMOS:
            return list(par)
    return []


def explicar(facturas, anio, libro, suyos):
    """Qué explica que lo suyo no sea como lo nuestro. suyos: sus cuatro trimestres o solo el total, en céntimos. Devuelve
    una lista, en el orden en que se cuenta: {que, importe} y, según lo que sea, facturas, de, a y trimestre.

        sin_iva    lo suyo es nuestra base imponible: lo han dado sin IVA
        fecha      esas facturas están en un trimestre para ellos («a») y en otro para nosotros («de»)
        no_tienen  una factura nuestra que explica justo lo que les falta (si es negativa, un abono sin descontar)
        redondeo   queda menos de un euro
        falta      ellos tienen más y ninguna factura nuestra lo explica
        sobra      nosotros tenemos más y no se sabe qué factura es"""
    trimestral = len(suyos) == 4
    mios = nuestros(facturas, anio)
    resto = [a - b for a, b in zip(mios, suyos)] if trimestral else [sum(mios) - suyos[0]]
    if all(abs(x) <= CENTIMOS for x in resto):
        return []
    del_anio = [f for f in facturas if 0 <= (_trimestre(f['periodo'], anio) or 0) <= 3 and f['periodo']]
    bases = nuestros([dict(f, total=f['base']) for f in del_anio], anio)
    if comparar(bases, suyos) == 'igual' and _falta([a - b for a, b in zip(mios, bases)]) > REDONDEO:
        return [{'que': 'sin_iva', 'importe': sum(mios) - sum(bases)}]

    def sueltas(q, r, ya=()):  # las facturas nuestras de ese trimestre (o del año) que suman justo lo que sobra o falta
        return _que_suman([f for f in del_anio if id(f) not in ya and (not trimestral or _trimestre(f['periodo'], anio) == q)], r)

    def cuadra(resto, movidas=()):
        ya = {id(f) for f, _, _ in movidas}
        return all(abs(r) <= REDONDEO or sueltas(q, r, ya) for q, r in enumerate(resto))
    out, movidas = [], []
    if _falta(resto) > REDONDEO:
        posibles = _posibles(facturas, anio, libro)
        movidas = _justas(resto, posibles, trimestral)
        if not movidas and not cuadra(resto):
            movidas = _aproximadas(resto, posibles, trimestral, libro == 'recibidas', cuadra)
        resto = _mover(resto, movidas, trimestral)
        grupos = {}
        for f, a, b in movidas:
            if trimestral or not (0 <= a <= 3 and 0 <= b <= 3):  # con solo el total, da igual si es dentro del año
                grupos.setdefault((a, b), []).append(f)
        out = [{'que': 'fecha', 'de': a, 'a': b, 'facturas': fs, 'importe': sum(centimos(f['total']) for f in fs)}
               for (a, b), fs in sorted(grupos.items())]
    ya = {id(f) for f, _, _ in movidas}
    for q, r in enumerate(resto):
        donde = q if trimestral else None
        if abs(r) <= CENTIMOS:
            continue
        if abs(r) <= REDONDEO:
            out.append({'que': 'redondeo', 'importe': r, 'trimestre': donde})
            continue
        suelta = sueltas(q, r, ya)
        out.append({'que': 'no_tienen' if suelta else 'falta' if r < 0 else 'sobra', 'importe': r, 'trimestre': donde,
                    'facturas': suelta})
    return out


# ------------------------------------------------------------------ cómo se cuenta: en la pantalla y en la respuesta
MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre',
         'diciembre')


def _en(q):
    return 'en el año' if q is None else 'en el %s trimestre' % ORDINAL[q]


def contar(e, anio, libro):
    """Una explicación (de explicar) para la pantalla: el color, el titular y el detalle."""
    fs, cuanto, compras = e.get('facturas') or [], eur(e['importe']), libro == 'recibidas'
    una, f = len(fs) == 1, fs[0] if fs else None
    if e['que'] == 'sin_iva':
        return ('p-aviso', 'Sus importes van sin IVA',
                'Son tu base imponible, al céntimo. En el 347 se declara el total con IVA: la respuesta se lo dice.')
    if e['que'] == 'redondeo':
        return 'p-gris', 'Unos céntimos %s: %s' % (_en(e['trimestre']), eur(abs(e['importe']))), 'Será el redondeo de cada programa.'
    if e['que'] == 'fecha':
        suyo, tuyo = nombre_trimestre(e['a'], anio), nombre_trimestre(e['de'], anio)
        otro = 'año' if e['a'] // 4 != e['de'] // 4 else 'trimestre'
        if otro == 'trimestre':
            tuyo = tuyo.replace(' trimestre', '')
        titulo = '%s en otro %s: %s' % ('Una factura' if una else '%d facturas' % len(fs), otro, cuanto)
        if compras:
            como = 'La %s es del %s, pero la registraste el %s.' % (f['num'], dia(f['expedicion']), dia(f['registro'])) \
                if una and f['registro'] else 'Las registraste después del trimestre de su fecha.' if not una else \
                'La %s es del %s y la registraste después.' % (f['num'], dia(f['expedicion']))
            return 'p-ok', titulo, '%s Ellos %s ponen en el %s y tú en el %s: no hay que corregir nada.' % (
                como, 'la' if una else 'las', suyo, tuyo)
        return 'p-ok', titulo, '%s en el %s. Cuadra si ellos %s en el %s.' % (
            'La %s, del %s, la tienes' % (f['num'], dia(f['expedicion'])) if una else 'Las tienes', tuyo,
            'la registraron' if una else 'las registraron', suyo)
    if e['que'] == 'no_tienen':
        cual = ' y '.join('%s, del %s' % (x['num'], dia(x['expedicion'])) for x in fs)
        if e['importe'] < 0:
            return 'p-aviso', 'Un abono que no han descontado: %s' % cuanto, 'La diferencia es justo la %s.' % cual
        return ('p-aviso', '%s que no cuentan: %s' % ('Una factura' if una else 'Dos facturas', cuanto),
                'La diferencia es justo %s %s.' % ('la' if una else 'la suma de la', cual))
    if e['que'] == 'falta':
        return ('p-mal', 'Ellos tienen %s más %s' % (eur(-e['importe']), _en(e['trimestre'])),
                'Ninguna factura tuya explica ese importe. Pídeles el detalle: %s' % (
                    'puede que no te haya llegado una.' if compras else 'puede que hayan contado algo dos veces.'))
    return ('p-mal', 'Tienes %s más que ellos %s' % (cuanto, _en(e['trimestre'])),
            'No es una factura suelta. Envíales tu detalle para que lo comparen.')


def _frase(e, anio, libro):
    """Lo mismo para la respuesta, de usted. '' si no hace falta decirlo."""
    fs, compras, donde = e.get('facturas') or [], libro == 'recibidas', _en(e['trimestre']) if 'trimestre' in e else ''
    donde = donde[:1].upper() + donde[1:]
    una = lambda f: '%s, del %s (%s)' % (f['num'], dia(f['expedicion']), eur(centimos(f['total'])))  # noqa: E731
    sumas = lambda de, que: '%s%s suman %s más que %s' % (donde + ', ' if e['trimestre'] is not None else '',  # noqa: E731
                                                          de if e['trimestre'] is not None else de.capitalize(),
                                                          eur(abs(e['importe'])), que)
    if e['que'] == 'sin_iva':
        return 'Los importes que nos indican parecen ir sin IVA. En el modelo 347 se declaran con el IVA incluido, como los de arriba.'
    if e['que'] == 'fecha':
        suyo, nuestro = nombre_trimestre(e['a'], anio), nombre_trimestre(e['de'], anio)
        if len(fs) == 1 and compras:
            cuando = fs[0]['registro'] or fs[0]['periodo']
            return 'La factura %s, la registramos en %s%s: por eso la tenemos en el %s.' % (
                una(fs[0]), MESES[int(cuando[5:7]) - 1], ' de ' + cuando[:4] if cuando[:4] != str(anio) else '', nuestro)
        if len(fs) == 1:
            return 'La factura %s, la declaramos en el %s. Los importes cuadran si ustedes la registraron en el %s.' % (
                una(fs[0]), nuestro, suyo)
        lista = '\n'.join('- ' + una(f) for f in fs[:12]) + ('\n- y %d más' % (len(fs) - 12) if len(fs) > 12 else '')
        return ('Estas facturas las registramos en el %s, después del trimestre de su fecha:\n%s' % (nuestro, lista) if compras
                else 'Estas facturas las declaramos en el %s. Los importes cuadran si ustedes las registraron en el %s:\n%s'
                % (nuestro, suyo, lista))
    if e['que'] == 'no_tienen':
        abono = e['importe'] < 0
        return 'En nuestros importes %s %s %s, que puede%s faltar en los suyos.' % (
            'está descontado' if abono else 'está' if len(fs) == 1 else 'están', 'el abono' if abono and len(fs) == 1 else
            'la factura' if len(fs) == 1 else 'las facturas', ' y '.join(una(f) for f in fs), '' if len(fs) == 1 else 'n')
    if e['que'] == 'falta':
        return '%s y no encontramos a qué factura corresponden. ¿Pueden enviarnos el detalle de sus facturas%s?' % (
            sumas('sus importes', 'los nuestros'), '' if e['trimestre'] is None else ' de ese trimestre')
    if e['que'] == 'sobra':
        return '%s. Les adjuntamos el detalle de las facturas para que lo comparen.' % sumas('nuestros importes', 'los suyos')
    return ''


FIRMA = 'Administración de {sociedad}'


def respuesta(p, mios, resultado, explicacion, firma=None, hay=True):
    """El asunto y el texto de la respuesta a una petición. La persona lo puede cambiar antes de enviarlo. hay: si tenemos
    alguna factura de ese año."""
    anio, partes = p['anio'], ['Buenos días:', 'Hemos revisado las operaciones de %d entre %s (%s) y %s (%s).' % (
        p['anio'], p['nombre'], p['nif'], p['sociedad'], p['nif_soc'])]
    lineas = '\n'.join('%s trimestre: %s' % (ORDINAL[q], eur(t)) for q, t in enumerate(mios))
    if p.get('retencion'):
        partes.append('Sus facturas llevan retención, así que las declaramos en el resumen anual de retenciones (el modelo 190, '
                      'o el 180 si son alquileres). Por eso no van en el modelo 347, según el artículo 33.2.i del Real '
                      'Decreto 1065/2007.' if p['libro'] == 'recibidas' else
                      'Nuestras facturas llevan retención, así que las declaran ustedes en el resumen anual de retenciones (el '
                      'modelo 190, o el 180 si son alquileres). Por eso no van en el modelo 347, según el artículo 33.2.i del '
                      'Real Decreto 1065/2007.')
    elif not hay:
        partes.append('%s. ¿Pueden enviarnos el detalle?' % (
            'En nuestros registros no consta ninguna factura suya de %d' % anio if p['libro'] == 'recibidas' else
            'En nuestros registros no consta ninguna factura a su nombre en %d' % anio))
    elif resultado == 'igual':
        partes.append('Los importes que nos indican coinciden con los nuestros: %s, IVA incluido.%s' % (
            eur(sum(mios)), '\n' + lineas if len(p.get('suyos') or []) == 4 else ''))
    else:
        partes.append('Según nuestros registros suman %s, IVA incluido:\n%s' % (eur(sum(mios)), lineas))
        partes += [x for x in (_frase(e, anio, p['libro']) for e in explicacion) if x]
    partes.append('%s lleva sus libros de IVA a través del SII y por eso no presenta el modelo 347.' % p['sociedad'])
    partes.append('Un saludo,\n' + (firma or FIRMA).replace('{sociedad}', p['sociedad']))
    return 'Modelo 347 de %d: %s' % (anio, p['sociedad']), '\n\n'.join(partes)


# ------------------------------------------------------------------ las peticiones
ESTADOS = ('pendiente', 'esperando', 'contestada')
POR = ('correo', 'carta', 'llamada')
OBLIGATORIO = {'anio', 'nif_soc', 'sociedad', 'libro', 'nif', 'nombre'}


def leer(cfg):
    """{'firma': texto, 'peticiones': {clave: petición}, 'retenciones': {«sociedad|libro|NIF»: quién lo marcó}}. Si no hay nada, vacío. Si
    el fichero está pero no se puede leer, OSError o ValueError (con un mensaje para la persona): así nunca se escribe encima de lo que no se ha visto."""
    try:
        with open(E.ruta(cfg, FICHERO), encoding='utf-8-sig') as f:
            d = json.load(f)
    except FileNotFoundError:
        return {'firma': '', 'peticiones': {}, 'retenciones': {}}
    except ValueError:
        d = None
    ps, rs = (d.get('peticiones'), d.get('retenciones') or {}) if isinstance(d, dict) else (None, None)
    if not isinstance(ps, dict) or not isinstance(rs, dict) or not all(isinstance(p, dict) and OBLIGATORIO <= set(p) for p in ps.values()):
        raise ValueError('No se puede leer el fichero de las peticiones del 347, así que no se cambia. Está en «%s».' % E.ruta(cfg, FICHERO))
    return {'firma': str(d.get('firma') or ''), 'peticiones': ps, 'retenciones': rs}


def _escribir(cfg, d):
    C.escribir_json(E.ruta(cfg, FICHERO), dict({'version': 1}, **d))


def clave(anio, nif_soc, libro, nif):
    """Una petición por año, sociedad, libro y tercero: si vuelve a escribir, es la misma."""
    return '%d|%s|%s|%s' % (anio, nif_soc, libro, nif)


def con_retencion(todo):
    """De quién se ha dicho que sus facturas llevan retención: {(sociedad, libro, NIF)}, en la lista o al anotar una petición."""
    return {tuple(k.split('|')) for k in todo['retenciones']} | {(p['nif_soc'], p['libro'], p['nif']) for p in todo['peticiones'].values() if p.get('retencion')}


def _apuntar_retencion(todo, nif_soc, libro, nif, lleva, hoy):
    k = '|'.join((nif_soc, libro, nif))
    if lleva:
        todo['retenciones'].setdefault(k, {'desde': hoy.isoformat(), 'usuario': E.quien()['usuario']})
    else:
        todo['retenciones'].pop(k, None)
    for p in todo['peticiones'].values():
        if (p['nif_soc'], p['libro'], p['nif']) == (nif_soc, libro, nif) and bool(p.get('retencion')) != lleva:
            p['retencion'] = lleva
            p.pop('texto', None)  # la respuesta retocada decía otra cosa


def poner_retencion(cfg, nif_soc, libro, nif, lleva, hoy=None):
    """Apunta, o quita, que las facturas de ese cliente o proveedor llevan retención. Vale para todos los años y para sus peticiones."""
    if nif_soc not in C.nombres(cfg) or libro not in LIBROS or not nif_norm(nif):
        raise ValueError('Elige un cliente o proveedor de la lista.')
    todo = leer(cfg)
    _apuntar_retencion(todo, nif_soc, libro, nif_norm(nif), bool(lleva), hoy or date.today())
    _escribir(cfg, todo)
    return bool(lleva)


def leer_importes(valores):
    """Lo que dicen ellos, de lo escrito en la ventana («1.815,00»): los cuatro trimestres, solo el total o nada, en
    céntimos. ValueError si algo no es un importe."""
    from controlsii.libros import importe
    out = []
    for v in valores or []:
        t = str(v if v is not None else '').strip().replace('−', '-')
        x = importe(t) if t else None
        if t and x is None:
            raise ValueError('No entiendo el importe «%s». Escríbelo así: 1.815,00' % t[:30])
        out.append(x)
    if len(out) not in (0, 1, 4):
        raise ValueError('Los importes van por trimestres o en total.')
    return None if all(x is None for x in out) else [centimos(x) for x in out]


def _fecha(t, hoy):
    t = str(t or '').strip()
    for formato in ('%d/%m/%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(t, formato).date().isoformat()
        except ValueError:
            pass
    if t:
        raise ValueError('No entiendo la fecha «%s». Escríbela así: 09/02/2027' % t[:20])
    return hoy.isoformat()


def guardar(cfg, d, hoy=None):
    """Apunta una petición, o cambia la que ya hay de ese tercero, y devuelve su clave. d: lo que se escribe en la ventana.
    ValueError, con un mensaje para la persona, si algo no vale."""
    from controlsii.problema import correo_valido
    hoy = hoy or date.today()
    socs = C.nombres(cfg)
    try:
        anio = int(d.get('anio'))
    except (TypeError, ValueError):
        anio = 0
    nif, correo = nif_norm(d.get('nif')), str(d.get('correo') or '').strip()
    if not 2017 <= anio <= hoy.year or d.get('nif_soc') not in socs or d.get('libro') not in LIBROS:
        raise ValueError('Elige el año, la sociedad y si son compras o ventas.')
    if not nif:
        raise ValueError('Elige el cliente o proveedor que pregunta.')
    if correo and not correo_valido(correo):
        raise ValueError('«%s» no parece una dirección de correo.' % correo[:60])
    nuevo = {'anio': anio, 'nif_soc': d['nif_soc'], 'sociedad': socs[d['nif_soc']], 'libro': d['libro'], 'nif': nif,
             'nombre': ' '.join(str(d.get('nombre') or nif).split())[:120], 'suyos': leer_importes(d.get('suyos')),
             'retencion': bool(d.get('retencion')), 'llegada': _fecha(d.get('llegada'), hoy),
             'por': d.get('por') if d.get('por') in POR else POR[0], 'correo': correo}
    todo = leer(cfg)
    k = clave(anio, nuevo['nif_soc'], nuevo['libro'], nif)
    antes = todo['peticiones'].get(k)
    p = dict({'estado': ESTADOS[0], 'desde': hoy.isoformat(), 'usuario': E.quien()['usuario']}, **(antes or {}))
    if antes and any(antes.get(c) != nuevo[c] for c in ('suyos', 'retencion', 'nombre')):
        p.pop('texto', None)  # la respuesta que se había retocado ya no vale: sale otra vez con los importes nuevos
    todo['peticiones'][k] = dict(p, **nuevo)
    _apuntar_retencion(todo, nuevo['nif_soc'], nuevo['libro'], nif, nuevo['retencion'], hoy)
    _escribir(cfg, todo)
    return k


def cambiar(cfg, claves, hoy=None, **cambios):
    """Cambia el estado, el texto retocado o el correo de esas peticiones. Devuelve cuántas ha cambiado."""
    if cambios.get('estado', ESTADOS[0]) not in ESTADOS:
        raise ValueError('Estado no válido')
    todo, n = leer(cfg), 0
    for k in dict.fromkeys(claves):
        p = todo['peticiones'].get(k)
        if p is None:
            continue
        if 'estado' in cambios and cambios['estado'] != p.get('estado'):
            p['desde'], p['usuario'] = (hoy or date.today()).isoformat(), E.quien()['usuario']
        for c, v in cambios.items():
            if v is None:
                p.pop(c, None)
            else:
                p[c] = v
        n += 1
    if n:
        _escribir(cfg, todo)
    return n


def borrar(cfg, k):
    todo = leer(cfg)
    if todo['peticiones'].pop(k, None) is None:
        return False
    _escribir(cfg, todo)
    return True


def poner_firma(cfg, texto):
    todo = leer(cfg)
    todo['firma'] = '\n'.join(' '.join(x.split()) for x in str(texto or '').strip().split('\n'))[:400]
    _escribir(cfg, todo)
    return todo['firma']


def sin_contestar(cfg, hoy=None):
    """Cuántas peticiones quedan por contestar del año que se está contestando, para el Inicio. 0 si no se sabe."""
    try:
        anio = anio_propuesto(hoy or date.today())
        return sum(p['anio'] == anio and p.get('estado') == ESTADOS[0] for p in leer(cfg)['peticiones'].values())
    except (OSError, ValueError):
        return 0


# ------------------------------------------------------------------ lo que enseña la ventana
def _por_tercero(cfg, dir_cons, anio):
    """{(sociedad, libro, NIF): lo que suma en el año}, con lo que va en el 347 o iría si llegara al límite. Lo que lleva retención sale
    aparte, con su marca: no va, pero pueden preguntar por ello."""
    from controlsii import declarados as D
    out = {}
    for x in D.declaracion(cfg, dir_cons, anio)['lineas']:
        if x['motivo'] in ('', 'umbral', 'retencion'):
            t = out.setdefault((x['nif_soc'], x['libro'], x['nif']), {
                'nif_soc': x['nif_soc'], 'libro': x['libro'], 'nif': x['nif'], 'sociedad': x['sociedad'], 'nombre': x['nombre'], 'facturas': 0,
                'trimestres': [0, 0, 0, 0], 'retencion': x['motivo'] == 'retencion'})
            t['trimestres'] = [a + b for a, b in zip(t['trimestres'], x['trimestres'])]
            t['facturas'] += x['facturas']
    return out


def lista(cfg, dir_cons, anio):
    """Las peticiones de un año con lo que suma cada una según el SII, cómo sale y su estado; y cuántos clientes y
    proveedores pasan de 3.005,06 €. Primero lo que hay que mirar y, al final, lo ya contestado."""
    from controlsii import declarados as D
    todos, filas = _por_tercero(cfg, dir_cons, anio), []
    for k, p in leer(cfg)['peticiones'].items():
        if p['anio'] != anio:
            continue
        t = todos.get((p['nif_soc'], p['libro'], p['nif']))
        mios = t['trimestres'] if t else [0, 0, 0, 0]
        res = 'retencion' if p.get('retencion') else comparar(mios, p.get('suyos'))
        filas.append(dict(p, clave=k, nuestro=sum(mios), suyo=sum(p['suyos']) if p.get('suyos') else None, resultado=res,
                          facturas=t['facturas'] if t else 0))
    orden = {'distinta': 0, 'reparto': 1, 'retencion': 2, 'sin': 3, 'igual': 4}
    filas.sort(key=lambda f: (ESTADOS.index(f.get('estado', ESTADOS[0])), orden[f['resultado']], -abs(f['nuestro']), f['nombre']))
    return {'filas': filas, 'pasan': D.pasan(D.declaracion(cfg, dir_cons, anio))}


def buscar(cfg, dir_cons, anio, texto, limite=8):
    """Los clientes y proveedores del año cuyo nombre o NIF contiene el texto, los que más suman primero."""
    from controlsii.extraer import _plano
    q = _plano(texto)
    if len(q) < 2:
        return []
    xs = [t for t in _por_tercero(cfg, dir_cons, anio).values() if q in _plano('%s %s' % (t['nif'], t['nombre']))]
    return sorted(xs, key=lambda t: -abs(sum(t['trimestres'])))[:limite]


def que_cuentan(facturas):
    """Sin las que nunca van en el 347 (una importación, lo que está en el 349…), como en la lista de declarados."""
    from controlsii import declarados as D
    return [f for f in facturas if D.clasificar(f, f['nif_soc'])[0] in ('', 'retencion')]


def ficha(cfg, dir_cons, k):
    """Todo lo de una petición: los trimestres nuestros y suyos, qué explica la diferencia, las facturas y la respuesta."""
    from controlsii import indice
    todo = leer(cfg)
    p = todo['peticiones'].get(k)
    if p is None:
        raise ValueError('Esa petición ya no está.')
    fs = que_cuentan(indice.facturas_de_tercero(dir_cons, p['libro'], p['nif_soc'], p['nif'], p['anio']))
    mios, suyos = nuestros(fs, p['anio']), p.get('suyos')
    res = 'retencion' if p.get('retencion') else comparar(mios, suyos)
    exp = explicar(fs, p['anio'], p['libro'], suyos) if res in ('distinta', 'reparto') else []
    senaladas = {id(f) for e in exp for f in e.get('facturas') or []}
    hay = any(0 <= _trimestre(f['periodo'], p['anio']) <= 3 for f in fs)
    asunto, texto = respuesta(p, mios, res, exp, todo['firma'], hay)
    del_anio = [dict(f, trimestre=_trimestre(f['periodo'], p['anio']), senalada=id(f) in senaladas) for f in fs
                if 0 <= _trimestre(f['periodo'], p['anio']) <= 3 or id(f) in senaladas]
    return {'peticion': dict(p, clave=k), 'mios': mios, 'suyos': suyos, 'resultado': res,
            'explicacion': [contar(e, p['anio'], p['libro']) for e in exp], 'facturas': del_anio, 'asunto': asunto,
            'texto': p.get('texto') or texto, 'propuesto': texto, 'firma': todo['firma'] or FIRMA}


# ------------------------------------------------------------------ lo que se envía: la carta en PDF y el Excel
def _destino(cfg, p, que):
    """3. Informes\\Respuestas del 347 de 2026\\<quién> - <sociedad> (compras).pdf"""
    d = (cfg.get('rutas') or {}).get('informes') or os.path.join(cfg['carpeta_datos'], C.SUB_INFORMES)
    corto = lambda t: C.para_fichero(t)[:45].strip(' -')  # noqa: E731
    return os.path.join(d, 'Respuestas del 347 de %d' % p['anio'],
                        que % ('%s - %s (%s)' % (corto(p['nombre']), corto(p['sociedad']), LIBROS[p['libro']].lower())))


def escribir_pdf(cfg, f, texto, hoy=None):
    """La respuesta de una ficha como carta en PDF. Devuelve su ruta."""
    from controlsii import pdf
    p, hoy = f['peticion'], hoy or date.today()
    return pdf.carta(_destino(cfg, p, '%s.pdf'), [p['sociedad'], 'NIF ' + p['nif_soc']], [p['nombre'], 'NIF ' + p['nif']],
                     '%d de %s de %d' % (hoy.day, MESES[hoy.month - 1], hoy.year), f['asunto'], texto)


def escribir_excel(cfg, f):
    """Las facturas del año que suman nuestros importes, para adjuntarlas. Devuelve la ruta."""
    from openpyxl import Workbook
    from controlsii import informe as INF
    p, compras = f['peticion'], f['peticion']['libro'] == 'recibidas'
    fecha = lambda iso: date.fromisoformat(iso) if iso else None  # noqa: E731
    cols = [('Factura', 22, None), ('Fecha', 12, INF.FMT_FECHA)] + ([('Registrada', 12, INF.FMT_FECHA)] if compras else []) + [
        ('Trimestre', 10, None), ('Base imponible', 16, INF.FMT_EUR), ('IVA', 14, INF.FMT_EUR), ('Total con IVA', 16, INF.FMT_EUR)]
    filas = [[x['num'], fecha(x['expedicion'])] + ([fecha(x['registro'])] if compras else []) + [
        ORDINAL[x['trimestre']], x['base'], round(x['total'] - x['base'], 2), x['total']] for x in f['facturas'] if 0 <= x['trimestre'] <= 3]
    wb = Workbook()
    wb.remove(wb.active)
    INF._hoja(wb, 'Facturas de %d' % p['anio'], [c[0] for c in cols], filas, [c[1] for c in cols],
              {j: c[2] for j, c in enumerate(cols) if c[2]}, nota='%s (%s) y %s (%s)' % (
                  p['nombre'], p['nif'], p['sociedad'], p['nif_soc']),
              unidades='Importes en euros, con el trimestre en que se registró cada factura',
              total=[len(cols) - 3, len(cols) - 2, len(cols) - 1], rotulo='Operaciones de %d para el modelo 347' % p['anio'])
    return INF.guardar_libro(wb, _destino(cfg, p, 'Facturas de %s.xlsx'), otro_nombre=INF.con_hora)
