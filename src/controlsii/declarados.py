"""El 347 como si se presentara: qué clientes y proveedores declararía cada sociedad, y por qué los demás no.

Las sociedades que están en el SII no presentan el 347 (artículo 32.e del Real Decreto 1065/2007), pero quienes les compran o les
venden puede que sí. Saber quién pasa de 3.005,06 € dice quién puede escribir para confirmar importes y con quién conviene cuadrar.

- **Qué se suma** lo decide una sola función (clasificar), factura a factura: la usan la lista, el Excel y las respuestas (m347.py),
  y así dan siempre la misma cifra.
- **Las líneas** son los registros del modelo: una por sociedad, compras (clave A) o ventas (clave B) y tercero, y otra aparte para lo
  que el modelo pide separado (artículo 34.1): inversión del sujeto pasivo, alquiler de local, criterio de caja y ventas en un depósito
  distinto del aduanero. El límite se mira con todo lo de ese tercero junto y sin contar el signo.
- **Lo que no va** sale también, con su motivo (MOTIVOS): importaciones y exportaciones (artículo 33.2.g), ventas sin identificar al
  cliente (33.2.a) y lo que ya se declara en otro modelo, el 349 o los de retenciones (33.2.i).
- **Lo que el SII no dice**: qué facturas llevan retención. Lo marca la persona en cada tercero, y vale para todos los años.

Los importes van en céntimos, como en m347.py.
"""
import os
import threading
from datetime import date

from controlsii import config as C
from controlsii import m347 as M
from controlsii.textos import dia, lista

UMBRAL = M.UMBRAL
CLAVE = {'recibidas': 'A', 'emitidas': 'B'}
MARCAS = {'isp': 'Inversión del sujeto pasivo', 'alquiler': 'Alquiler de local', 'caja': 'Criterio de caja', 'deposito': 'Depósito distinto del aduanero'}
# por qué algo no se declara: lo que dice la tabla y, en el Excel y en la fila abierta, la explicación
MOTIVOS = {
    'umbral': ('No llega a 3.005,06 €', 'En el año no pasa de 3.005,06 €, con IVA (artículo 33.1 del Real Decreto 1065/2007).'),
    'ue349': ('Va en el 349', 'Son compras o ventas con otro país de la UE. Se declaran en el 349 y lo que ya va en otra declaración no se repite '
                              '(artículo 33.2.i). El gas, la electricidad y lo que se entrega dentro de España no van en el 349: eso sí se declara aquí.'),
    'retencion': ('Lleva retención', 'Lo que lleva retención se declara en el 190 o, si es un alquiler, en el 180, y no se repite (artículo 33.2.i).'),
    'importacion': ('Importación', 'Las importaciones no se declaran en el 347 (artículo 33.2.g).'),
    'exportacion': ('Exportación', 'Las exportaciones no se declaran en el 347 (artículo 33.2.g).'),
    'propia': ('Es la propia sociedad', 'La contraparte es la propia sociedad, como en el documento de la aduana. No es una tercera persona.'),
    'sin_nif': ('Sin identificar', 'Son facturas simplificadas y resúmenes de ventas que no dicen quién es el cliente (artículo 33.2.a).'),
}
ORDEN = {m: i for i, m in enumerate(('', *MOTIVOS))}
# lo que conviene mirar de una línea: con qué color y qué dice
AVISOS = {
    'mismo_nombre': ('p-aviso', 'Hay otro NIF con el mismo nombre: {otros}. Si es el mismo, entre los dos suman {suma} y habría que declararlo.'),
    'sustitucion': ('p-aviso', 'Tiene una rectificativa por sustitución. La factura original y la que la sustituye pueden estar sumando las dos: míralo '
                               'en sus facturas.'),
    'ue': ('p-aviso', 'Es de otro país de la UE, pero estas facturas no están en el SII como operaciones con la UE. Si lo son, van en el 349 y no aquí.'),
    'exenta': ('p-aviso', 'Están exentas como las exportaciones, pero sin la clave 02 del SII. Si son mercancías que salen de la UE, no van; si son '
                          'servicios, sí.'),
    'mixto': ('p-aviso', 'Son alquileres con y sin retención juntos (clave 13 del SII). Lo que lleva retención no iría, y aquí no se puede separar.'),
    'islas': ('p-aviso', 'Llevan IPSI o IGIC (clave 08 del SII). Los envíos de bienes con Canarias, Ceuta y Melilla no se declaran; los servicios, sí.'),
    'otra_clave': ('p-aviso', 'En el SII van como agencia de viajes o como cobros por cuenta de otros. En el 347 llevan la clave F o la C, no la B.'),
    'persona': ('p-curso', 'Su NIF es de una persona. Si es un profesional o te alquila un local, sus facturas llevarán retención: márcalo y dejará de salir.'),
    'deposito': ('p-gris', 'En el SII están exentas con la causa E4 (zonas francas y depósitos). Si el depósito es aduanero, van con las demás ventas, sin línea aparte.'),
    'caja': ('p-gris', 'Criterio de caja: el modelo pide solo el importe del año y, además, lo cobrado o pagado, que aquí no se sabe.'),
    'junto': ('p-gris', 'Esta línea sola no pasa de 3.005,06 €, pero el límite se mira con todo lo de ese tercero: {junto}.'),
    'negativo': ('p-gris', 'El año queda en negativo. Se declara con su signo: el límite se mira sin él.'),
    'abonos': ('p-gris', 'Sus facturas suman {facturas} y sus abonos, {abonos}: con los abonos no llega.'),
}
# lo mismo, en dos palabras, para la tabla; lo que solo aclara no sale en ella
CORTOS = {'mismo_nombre': 'Otro NIF con su nombre', 'sustitucion': 'Rectificativa por sustitución', 'ue': '¿Va en el 349?', 'exenta': '¿Es una exportación?',
          'mixto': 'Con y sin retención', 'islas': 'IPSI o IGIC', 'otra_clave': 'Con otra clave', 'persona': '¿Lleva retención?', 'junto': 'Entra con sus otras líneas'}
MAX_MEMORIA = 3  # años que se guardan sumados mientras no cambie nada
_visto, _cerrojo = {}, threading.Lock()


# ------------------------------------------------------------------ qué se hace con cada factura
def _de_la_ue(f):
    from controlsii.indice import UE
    from controlsii.m349 import partir
    return f.get('pais') in UE or (f.get('pais') != 'ES' and f.get('tipo_id') not in ('', None, 'NIF') and partir(f['nif_norm'], f.get('pais')) is not None)


def quien(f, anteriores=None):
    """El NIF con el que se suma: uno de otro país de la UE, con sus letras aunque vengan aparte, y el de antes de una sociedad del
    grupo, como el de ahora."""
    from controlsii.m349 import partir
    n = f['nif_norm']
    p = partir(n, f.get('pais')) if f.get('pais') != 'ES' and f.get('tipo_id') not in ('', None, 'NIF') else None
    return (anteriores or {}).get(''.join(p) if p else n, ''.join(p) if p else n)


def clasificar(f, nif_soc, tercero=None, retencion=False):
    """Qué hace el 347 con una factura, o con varias iguales (indice.del_347): (motivo, marcas, avisos). motivo: por qué no va, o ''
    si va. marcas: lo que el modelo pide en una línea aparte. avisos: claves de AVISOS."""
    compra = f['libro'] == 'recibidas'
    claves, causas = (f.get('regimen') or '').split(','), (f.get('causas') or '').split(',')
    if not f['nif_norm']:
        return 'sin_nif', (), ()
    if (tercero or f['nif_norm']) == nif_soc:
        return 'propia', (), ()
    if compra and (f.get('tipo') in ('F5', 'LC') or '13' in claves):  # el DUA, su liquidación y la factura del proveedor de fuera
        return 'importacion', (), ()
    if retencion or (not compra and '11' in claves):
        return 'retencion', (), ()
    if (f.get('clase') or '').startswith('ue'):
        return 'ue349', (), ()
    if not compra and '02' in claves:
        return 'exportacion', (), ()
    marcas = [m for m, si in (('isp', compra and f.get('marca_isp')), ('alquiler', '12' in claves or (not compra and '13' in claves)),
                              ('caja', '07' in claves), ('deposito', not compra and 'E4' in causas)) if si]
    avisos = [a for a, si in (('sustitucion', f.get('rectif') == 'S'), ('ue', _de_la_ue(f)), ('exenta', not compra and 'E2' in causas),
                              ('mixto', not compra and '13' in claves), ('islas', '08' in claves),
                              ('otra_clave', not compra and ('09' in claves or '10' in claves)), ('caja', '07' in claves),
                              ('deposito', not compra and 'E4' in causas)) if si]
    return '', tuple(marcas), tuple(avisos)


# ------------------------------------------------------------------ las líneas de cada sociedad
def declaracion(cfg, dir_cons, anio, hoy=None):
    """Las líneas del 347 de un año de todas las sociedades, las que se declararían y las que no, y de qué meses hay datos. Se guarda en
    memoria mientras no cambie lo descargado, la configuración ni lo que ha marcado la persona. {'anio', 'lineas', 'meses', 'ilegible'}"""
    from controlsii import equipo as E
    from controlsii import extraer as X
    hoy = hoy or date.today()
    ficheros = [os.path.join(dir_cons, X.FICHEROS[lib][0]) for lib in CLAVE] + [os.path.join(dir_cons, 'SII_Sociedades.csv'), E.ruta(cfg, M.FICHERO)]
    clave = anio, hoy, dir_cons, tuple(X.firma(f) for f in ficheros), repr((C.nombres(cfg), C.nif_anteriores(cfg), cfg.get('desde')))
    with _cerrojo:
        if clave not in _visto:
            d = _declaracion(cfg, dir_cons, anio, hoy)
            for vieja in [k for k in _visto if k[0] == anio] + list(_visto)[:max(0, len(_visto) - MAX_MEMORIA + 1)]:
                _visto.pop(vieja, None)
            _visto[clave] = d
        return _visto[clave]


def _declaracion(cfg, dir_cons, anio, hoy):
    from controlsii import extraer as X
    from controlsii import indice
    anteriores, nombres, ilegible = C.nif_anteriores(cfg), C.nombres(cfg), ''
    try:
        guardado = M.leer(cfg)
    except (OSError, ValueError) as e:  # la lista sale igual, sin retenciones ni quién ha preguntado
        guardado, ilegible = {'firma': '', 'peticiones': {}, 'retenciones': {}}, str(e)
    con_retencion = M.con_retencion(guardado)
    lineas = {}
    for g in indice.del_347(dir_cons, anio):
        soc, t = anteriores.get(g['nif_soc'], g['nif_soc']), quien(g, anteriores)
        motivo, marcas, avisos = clasificar(g, soc, t, (soc, g['libro'], t) in con_retencion)
        k = soc, g['libro'], '' if motivo == 'sin_nif' else t, marcas, motivo
        x = lineas.setdefault(k, {
            'id': '|'.join((soc, g['libro'], k[2], '+'.join(marcas), motivo)), 'nif_soc': soc, 'sociedad': nombres.get(soc) or g['sociedad'],
            'libro': g['libro'], 'nif': k[2], 'nifs': set(), 'socs': set(), 'nombre': '', 'pais': '', 'ultima': '', 'grupo': k[2] in nombres and k[2] != soc,
            'marcas': marcas, 'motivo': motivo, 'trimestres': [0, 0, 0, 0], 'facturas': 0, 'abonos': 0, 'avisos': set()})
        x['trimestres'] = [a + M.centimos(b) for a, b in zip(x['trimestres'], g['trimestres'])]
        x['facturas'] += g['facturas']
        x['abonos'] += M.centimos(g['abonos'])
        x['avisos'].update(avisos)
        x['nifs'].add(g['nif_norm'])
        x['socs'].add(g['nif_soc'])
        if g['ultima'] >= x['ultima']:
            x.update(ultima=g['ultima'], nombre=nombres.get(k[2]) or g['nombre'] or g['nif'], pais=g['pais'] if g['pais'] not in ('ES', None) else '')
    por = {}
    for x in lineas.values():
        x['importe'] = x['junto'] = sum(x['trimestres'])
        if x['motivo']:
            x['avisos'] = []  # el motivo ya lo dice todo
        else:
            por.setdefault((x['nif_soc'], x['libro'], x['nif']), []).append(x)
    for k, xs in por.items():
        junto = sum(x['importe'] for x in xs)
        for x in xs:
            x['junto'] = junto
            x['motivo'] = '' if abs(junto) > UMBRAL else 'umbral'
    _avisar(por)
    peticiones = {(p['nif_soc'], p['libro'], p['nif']): (k, p.get('estado') or M.ESTADOS[0]) for k, p in guardado['peticiones'].items() if p['anio'] == anio}
    for x in lineas.values():
        x['peticion'] = next((peticiones[x['nif_soc'], x['libro'], n] for n in x['nifs'] | {x['nif']} if (x['nif_soc'], x['libro'], n) in peticiones), None)
    orden = sorted(lineas.values(), key=lambda x: (ORDEN[x['motivo']], -abs(x['junto']), x['nombre'], x['nif'], x['nif_soc'], -abs(x['importe'])))
    return {'anio': anio, 'lineas': orden, 'meses': meses(cfg, X.control(dir_cons), anio, hoy), 'ilegible': ilegible}


def _avisar(por):
    """Pone en cada línea que puede ir lo que conviene mirar: [(clave, color, texto)]."""
    from controlsii.extraer import _plano
    iguales = {}
    for (soc, libro, nif), xs in por.items():
        iguales.setdefault((soc, libro, _plano(xs[0]['nombre'])), {})[nif] = xs[0]['junto']
    for (soc, libro, nif), xs in por.items():
        junto, van, abonos = xs[0]['junto'], not xs[0]['motivo'], sum(x['abonos'] for x in xs)
        mismos = iguales[soc, libro, _plano(xs[0]['nombre'])]
        suma = sum(mismos.values())
        for x in xs:
            a = x['avisos']
            a.update(c for c, si in (
                ('mismo_nombre', len(mismos) > 1 and abs(suma) > UMBRAL and not all(abs(v) > UMBRAL for v in mismos.values())),
                ('persona', van and libro == 'recibidas' and es_persona(nif)), ('negativo', van and junto < 0),
                ('junto', van and abs(x['importe']) <= UMBRAL), ('abonos', not van and junto - abonos > UMBRAL)) if si)
            x['avisos'] = [(c, AVISOS[c][0], AVISOS[c][1].format(
                otros=lista(sorted(n for n in mismos if n != nif)), suma=M.eur(suma), junto=M.eur(junto), facturas=M.eur(junto - abonos), abonos=M.eur(abonos)))
                for c in AVISOS if c in a]


def es_persona(nif):
    return len(nif) == 9 and nif[-1].isalpha() and (nif[0].isdigit() or nif[0] in 'KLMXYZ') and nif[1:8].isdigit()


# ------------------------------------------------------------------ de qué meses hay datos
def meses(cfg, ctl, anio, hoy):
    """De cada sociedad, qué le falta de ese año: {nif: {'estado': 'completo', 'curso', 'faltan' o 'nada', 'dice', 'texto'}}. En curso: lo que
    falta aún no se puede cerrar."""
    from controlsii.panel import ultimo_cerrable
    todos = ['%d/%02d' % (anio, m) for m in range(1, 13)]
    desde, tope, out = str(cfg.get('desde') or C.DESDE_SII).replace('-', '/')[:7], ultimo_cerrable(hoy), {}
    antes = [m for m in todos if m < desde]
    for s in cfg.get('sociedades') or []:
        fila, faltan, hasta = ctl.get(s['nif']) or {}, {}, []
        for libro, col in (('compras', 'Rec_Cerrado_Hasta'), ('ventas', 'Emi_Cerrado_Hasta')):
            cerrado = (fila.get(col) or '').strip()
            hasta.append(cerrado)
            faltan[libro] = [m for m in todos if m > cerrado and m <= tope and m not in antes]
        partes = ['de %s en las %s' % (_tramo(ms), libro) for libro, ms in faltan.items() if ms]
        if partes and faltan['compras'] == faltan['ventas']:
            partes = ['de ' + _tramo(faltan['compras'])]
        ultimo = min(max(min(hasta), todos[0]), todos[-1])
        if not any(hasta):
            e = 'nada', 'Sin descargar', 'No hay ningún mes cerrado en lo descargado.'
        elif partes:
            n = len(set(faltan['compras']) | set(faltan['ventas']))
            e = 'faltan', 'Falta un mes' if n == 1 else 'Faltan %d meses' % n, 'Falta descargar %s.' % ' y '.join(partes)
        elif min(hasta) < todos[-1]:
            e = 'curso', 'Hasta %s' % _mes(ultimo), 'Lo posterior aún está abierto en el SII.'
        elif antes:
            e = 'curso', 'Desde %s' % _mes(desde), 'Lo anterior no está descargado: es el primer mes configurado.'
        else:
            e = 'completo', 'Completo', 'Están cerrados los doce meses.'
        out[s['nif']] = dict(zip(('estado', 'dice', 'texto'), e))
    return out


def _mes(periodo):
    return M.MESES[int(periodo[5:7]) - 1]


def _tramo(ms):
    """['2026/10', '2026/11', '2026/12'] -> «octubre a diciembre»."""
    return _mes(ms[0]) if len(ms) == 1 else '%s a %s' % (_mes(ms[0]), _mes(ms[-1]))


# ------------------------------------------------------------------ lo que enseña la ventana
def resumen(d, nif_soc=''):
    """Lo que iría en la hoja resumen, de todas las sociedades o de una, y cuántas líneas no van por cada motivo."""
    xs = [x for x in d['lineas'] if not nif_soc or x['nif_soc'] == nif_soc]
    van = [x for x in xs if not x['motivo']]
    por = lambda lib: [x for x in van if x['libro'] == lib]  # noqa: E731
    cuenta = lambda ys: {'n': len({(x['nif_soc'], x['nif']) for x in ys}), 'lineas': len(ys), 'importe': sum(x['importe'] for x in ys)}  # noqa: E731
    motivos = {}
    for x in xs:
        motivos[x['motivo']] = motivos.get(x['motivo'], 0) + 1
    preguntan = {x['peticion'][0]: x['peticion'][1] for x in xs if x['peticion']}
    return {'compras': cuenta(por('recibidas')), 'ventas': cuenta(por('emitidas')), 'lineas': len(van), 'importe': sum(x['importe'] for x in van),
            'motivos': motivos, 'preguntan': len(preguntan), 'pendientes': sum(e == M.ESTADOS[0] for e in preguntan.values())}


def pasan(d):
    """Cuántos clientes y proveedores se declararían: los que pueden preguntar. Uno por sociedad y libro, como las peticiones."""
    return len({(x['nif_soc'], x['libro'], x['nif']) for x in d['lineas'] if not x['motivo']})


def filtrar(d, nif_soc='', libro='', ver='', busca='', aviso=''):
    """Las líneas que se piden. ver: '' (las que irían), un motivo o 'todos'."""
    from controlsii.extraer import _plano
    q = _plano(busca)
    return [x for x in d['lineas'] if (not nif_soc or x['nif_soc'] == nif_soc) and (not libro or x['libro'] == libro)
            and (ver == 'todos' or x['motivo'] == ver) and (not aviso or any(a[0] == aviso for a in x['avisos']))
            and (not q or q in _plano(x['nif'] + ' ' + x['nombre']))]


def revisar(d, nif_soc=''):
    """Lo que hay que mirar antes de darlo por bueno: [(color, título, detalle, clave del aviso para verlo o '')]."""
    out, anio, ms = [], d['anio'], {n: m for n, m in d['meses'].items() if not nif_soc or n == nif_soc}
    if d['ilegible']:
        out.append(('p-mal', 'No se ven las retenciones marcadas ni quién ha preguntado', d['ilegible'], ''))
    faltan = [n for n, m in ms.items() if m['estado'] in ('faltan', 'nada')]
    if faltan:
        out.append(('p-aviso', 'Faltan meses de %d en %s' % (anio, 'una sociedad' if len(faltan) == 1 else '%d sociedades' % len(faltan)),
                    'Descárgalos para verlo entero: con ellos puede entrar alguien más', 'descargar'))
    elif any(m['estado'] == 'curso' for m in ms.values()):
        out.append(('p-curso', 'El año %d no está entero' % anio, 'Con lo que falta puede entrar alguien más', ''))
    cuantos = {}
    for x in d['lineas']:
        if not nif_soc or x['nif_soc'] == nif_soc:
            for c, _, _ in x['avisos']:
                if c != 'ue' and c != 'sustitucion' or not x['motivo']:  # de las que no llegan, solo lo que las haría entrar
                    cuantos.setdefault(c, set()).add((x['nif_soc'], x['libro'], x['nif']))
    for c, uno, varios, que in (
            ('persona', 'Un proveedor tiene NIF de persona', '%d proveedores tienen NIF de persona', 'Si lleva retención (profesionales, alquileres), no va: ábrelo y márcalo'),
            ('mismo_nombre', 'Uno sale con más de un NIF', '%d salen con más de un NIF', 'Si son el mismo, juntos pasan de 3.005,06 €'),
            ('ue', 'Uno es de la UE y no sale como tal en el SII', '%d son de la UE y no salen como tales en el SII', 'Si son compras o ventas a la UE, van en el 349'),
            ('sustitucion', 'Uno tiene una rectificativa por sustitución', '%d tienen una rectificativa por sustitución', 'La original y la nueva pueden sumar las dos')):
        n = len(cuantos.get(c) or ())
        if n:
            out.append((AVISOS[c][0], uno if n == 1 else varios % n, que, c))
    n = sum(x['motivo'] == 'ue349' and x['libro'] == 'recibidas' and abs(x['importe']) > UMBRAL for x in d['lineas'] if not nif_soc or x['nif_soc'] == nif_soc)
    if n:
        out.append(('p-gris', 'Un proveedor de la UE se queda fuera, por el 349' if n == 1 else '%d proveedores de la UE se quedan fuera, por el 349' % n,
                    'Si es gas o electricidad, o algo entregado dentro de España, no va en el 349 y sí en el 347', 'ue349'))
    return out


def facturas_de(cfg, dir_cons, anio, x):
    """Las facturas de una línea, por fecha, con su trimestre."""
    from controlsii import indice
    anteriores, out = C.nif_anteriores(cfg), []
    for f in indice.facturas_de_tercero(dir_cons, x['libro'], x['socs'], x['nifs'], anio):
        q = M._trimestre(f['periodo'], anio)
        if q is None or not 0 <= q <= 3:
            continue
        motivo, marcas, _ = clasificar(f, x['nif_soc'], quien(f, anteriores), x['motivo'] == 'retencion')
        if marcas == x['marcas'] and motivo == ('' if x['motivo'] == 'umbral' else x['motivo']):
            out.append(dict(f, trimestre=q))
    return out


# ------------------------------------------------------------------ el Excel
def _donde(cfg, nombre):
    return os.path.join((cfg.get('rutas') or {}).get('informes') or os.path.join(cfg['carpeta_datos'], C.SUB_INFORMES), nombre)


COMO = ('Es una simulación: las sociedades que están en el SII no presentan el 347 (artículo 32.e del Real Decreto 1065/2007).',
        'Entra cada cliente o proveedor con el que una sociedad pasa de 3.005,06 € en el año, sin contar el signo. Las compras (clave A) y las ventas (clave B) se '
        'miran por separado (artículo 33.1).',
        'El importe es el total de cada factura, con su IVA y su recargo. En las compras con inversión del sujeto pasivo, sin la cuota que liquida quien compra '
        '(artículo 34.2).',
        'Cada factura cuenta en el trimestre del periodo en que está en el SII, y cada abono, en el suyo y con su signo (artículo 35). Las anuladas no cuentan.',
        'Van en una línea aparte la inversión del sujeto pasivo, el alquiler de locales, el criterio de caja y las ventas en un depósito distinto del aduanero (artículo 34.1). El límite se mira con todo lo de un '
        'mismo tercero junto.',
        'No van las importaciones ni las exportaciones (artículo 33.2.g), lo que no identifica al cliente (33.2.a) ni lo que ya se declara en otro modelo (33.2.i): '
        'las operaciones con la UE, en el 349, y lo que lleva retención, en el 190 o el 180.',
        'El SII no dice qué lleva retención (se marca a mano en cada cliente o proveedor), ni los cobros en efectivo de más de 6.000 €, ni lo que no lleva factura, '
        'como los seguros, los gastos del banco o las subvenciones.')


def escribir_excel(cfg, dir_cons, anio, nif_soc='', hoy=None):
    """El 347 de todas las sociedades, o de una: el resumen, los declarados, sus facturas, los que no van y cómo se calcula. Devuelve la ruta."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment

    from controlsii import informe as INF
    hoy = hoy or date.today()
    d = declaracion(cfg, dir_cons, anio, hoy)
    xs = [x for x in d['lineas'] if not nif_soc or x['nif_soc'] == nif_soc]
    if not xs:
        raise ValueError('No hay ninguna factura de %d: no hay nada que exportar.' % anio)
    uds, van = 'EUR, con IVA · Con lo descargado hasta el %s' % dia(hoy), [x for x in xs if not x['motivo']]
    socs = dict(sorted({x['nif_soc']: x['sociedad'] for x in xs}.items(), key=lambda s: s[1]))
    wb = Workbook()
    wb.remove(wb.active)
    filas = []
    for nif, nombre in socs.items():
        r = resumen(d, nif)
        filas.append([nombre, nif, r['lineas'], r['importe'] / 100, r['compras']['lineas'], r['compras']['importe'] / 100, r['ventas']['lineas'],
                      r['ventas']['importe'] / 100, (d['meses'].get(nif) or {}).get('dice') or ''])
    INF._hoja(wb, 'Resumen', ['Sociedad', 'NIF', 'Declarados', 'Importe anual', 'Compras (A)', 'Importe de las compras', 'Ventas (B)', 'Importe de las ventas', 'Meses'],
              filas, [38, 12, 12, 18, 12, 20, 12, 20, 20], {**dict.fromkeys((2, 4, 6), INF.FMT_NUM), **dict.fromkeys((3, 5, 7), INF.FMT_EUR)},
              nota='Es una simulación: las sociedades que están en el SII no presentan el 347.', unidades=uds, total=(2, 3, 4, 5, 6, 7),
              rotulo='Modelo 347 de %d: lo que declararía cada sociedad' % anio)
    cab = ['Sociedad', 'NIF de la sociedad', 'Clave', 'Cliente o proveedor', 'NIF', 'País', 'Importe anual', '1.er trimestre', '2.º trimestre', '3.er trimestre',
           '4.º trimestre', 'Facturas', 'En línea aparte', 'Qué mirar']
    anchos, formatos = [34, 14, 12, 38, 16, 7, 17, 15, 15, 15, 15, 10, 30, 70], {**dict.fromkeys(range(6, 11), INF.FMT_EUR), 11: INF.FMT_NUM}

    def fila(x, por_que=None):
        return [x['sociedad'], x['nif_soc'], '%s · %s' % (CLAVE[x['libro']], M.LIBROS[x['libro']]), nombre_de(x), x['nif'], x['pais'], x['importe'] / 100,
                *(None if 'caja' in x['marcas'] else t / 100 for t in x['trimestres']), x['facturas'], lista([MARCAS[m] for m in x['marcas']]),
                por_que or ' '.join(t for _, _, t in x['avisos'])]
    INF._hoja(wb, 'Declarados', cab, [fila(x) for x in van], anchos, formatos, nota='Los que pasan de 3.005,06 € en el año, una línea por cada registro del modelo.',
              unidades=uds, total=(6, 7, 8, 9, 10, 11), rotulo='Relación de declarados de %d' % anio)

    def facturas():
        for x in van:
            for f in facturas_de(cfg, dir_cons, anio, x):
                yield [x['sociedad'], M.LIBROS[x['libro']], nombre_de(x), x['nif'], f['num'], *(date.fromisoformat(f[k]) if f[k] else None for k in ('expedicion', 'registro')),
                       M.ORDINAL[f['trimestre']], f['base'], round(f['total'] - f['base'], 2), f['total']]
    INF._hoja(wb, 'Facturas', ['Sociedad', 'Libro', 'Cliente o proveedor', 'NIF', 'Factura', 'Fecha', 'Registrada', 'Trimestre', 'Base imponible', 'IVA', 'Total con IVA'],
              facturas(), [34, 10, 38, 16, 24, 12, 12, 10, 16, 14, 16], {5: INF.FMT_FECHA, 6: INF.FMT_FECHA, 8: INF.FMT_EUR, 9: INF.FMT_EUR, 10: INF.FMT_EUR},
              nota='Las facturas que suman los importes de la hoja anterior, para cuadrarlas con cada uno.', unidades=uds, total=(8, 9, 10),
              rotulo='Facturas de los declarados')
    INF._hoja(wb, 'No van', cab[:-1] + ['Por qué'], [fila(x, MOTIVOS[x['motivo']][1]) for x in xs if x['motivo']], anchos, formatos,
              nota='Lo demás que hay en el SII de ese año, y por qué no se declararía.', unidades=uds, total=(6, 7, 8, 9, 10, 11), rotulo='Lo que no va en el 347')
    ws = wb.create_sheet('Cómo se calcula')
    INF._titulo(ws, 'Cómo se calcula', 'Control SII · https://github.com/alvarovillasclaras/control-sii', None)
    for i, t in enumerate([*COMO, *('%s: %s' % (socs[n], m['texto']) for n, m in d['meses'].items() if n in socs and m['estado'] != 'completo')], INF.FILA_CAB):
        c = ws.cell(i, 2, t)
        c.font, c.alignment = INF._f(), Alignment(wrap_text=True, vertical='top')
    ws.column_dimensions['B'].width = 120
    INF._impresion(ws, 2, INF.FILA_CAB)
    ws.print_title_rows = None
    nombre = 'Declarados del 347 de %d%s.xlsx' % (anio, ' - ' + C.para_fichero(socs[nif_soc]).rstrip('. ') if nif_soc else '')
    return INF.guardar_libro(wb, _donde(cfg, nombre), otro_nombre=INF.otra_copia)


def nombre_de(x):
    """Cómo se llama a quien no tiene nombre: lo que no lo identifica y la propia sociedad."""
    return ('Ventas sin identificar al cliente' if x['libro'] == 'emitidas' else 'Compras sin el NIF del proveedor') if x['motivo'] == 'sin_nif' else x['nombre']

