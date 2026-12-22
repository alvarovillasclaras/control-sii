"""Las facturas de la comparación que alguien ya ha mirado y no necesitan nada: la que se anula con su abono, un redondeo
que se da por bueno, la de un proveedor que se sabe que no es nuestra… Se marcan en la ventana y dejan de contar.

Se guardan en <carpeta de datos>/.control-sii/revisadas.json, con lo demás que comparte el equipo (equipo.py): las ven
los ordenadores de consulta y siguen ahí si se reinstala el programa o se cambia de ordenador. Las pone solo el que
descarga.

La marca es de lo que se vio, no de la factura para siempre. Su clave dice qué factura es (sociedad, libro,
contraparte, número y fecha) y, detrás de «#», qué le pasaba y con qué importes. Si luego le pasa otra cosa (estaba en
plazo y ya no) o cambia un importe, la clave es otra: la factura vuelve a salir para revisar, y se dice que ya se miró.
"""
import json
import os
import sys
from datetime import datetime

from controlsii import equipo as E

MOTOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motor')
if MOTOR not in sys.path:
    sys.path.insert(0, MOTOR)

FICHERO = 'revisadas.json'
MAX_NOTA = 300
_QUE = {'Importe distinto': 'importe_distinto', 'Pendiente (en plazo)': 'pendientes_en_plazo',
        'FUERA DE PLAZO': 'fuera_de_plazo', 'En el SII solo anulada': 'solo_anulada'}


# ------------------------------------------------------------------ la clave de cada factura
def _clave(titular, libro, contraparte, numero, fecha, que, *importes):
    from controlsii.cruce import nif_norm
    from sii_comun import num_factura_norm
    cual = '|'.join(str(x or '') for x in (titular, libro, nif_norm(contraparte), num_factura_norm(numero), fecha))
    return '%s#%s|%s' % (cual, que, '/'.join('' if x is None else '%.2f' % (round(x, 2) + 0.0) for x in importes))


def clave_libro(r):
    """De una factura de la contabilidad (cruce.cruzar): con sus importes y los que tiene en el SII."""
    return _clave(r['nif_tit'], r['libro'], r.get('nif'), r['numero'], r.get('fecha'), _QUE.get(r['resultado'], r['resultado']),
                  *(r.get(k) for k in ('base', 'cuota', 'total', 'base_sii', 'cuota_sii', 'total_sii')))


def clave_sii(r):
    """De un registro que solo está en el SII."""
    return _clave(r['NIF_Titular'], r['libro'], r.get('Contraparte_ID'), r['Num_Factura'], r.get('fexp'), 'solo_en_sii',
                  *(r.get(k) for k in ('base', 'cuota', 'total')))


def clave_proveedor(p):
    """De una que ha declarado un proveedor y no tenemos."""
    return _clave(p['nif_t'], 'R', p.get('nif_p'), p['num'], p.get('fexp'), 'proveedores_no_tenemos', p.get('total'))


# ------------------------------------------------------------------ leer y marcar
def _ruta(cfg):
    return os.path.join(E.carpeta(cfg), FICHERO)


def leer(cfg):
    """Las marcas: {clave: {cuando, usuario, nota…}}. Si no hay ninguna, {}. Si el fichero está pero no se puede leer,
    OSError o ValueError: así nunca se escribe encima de unas marcas que no se han visto."""
    try:
        with open(_ruta(cfg), encoding='utf-8-sig') as f:
            d = json.load(f)
    except FileNotFoundError:
        return {}
    marcas = d.get('facturas') if isinstance(d, dict) else None
    if not isinstance(marcas, dict) or not all(isinstance(m, dict) for m in marcas.values()):
        raise ValueError('%s no es un fichero de marcas' % FICHERO)
    return marcas


def marcas(cfg):
    """Las marcas para enseñar la comparación, y si no se han podido leer (entonces se ven todas sin marcar)."""
    try:
        return leer(cfg), False
    except (OSError, ValueError):
        return {}, True


def marcar(cfg, cruce, claves, si=True, nota=None):
    """Pone la marca, o la quita, a esas facturas de la última comparación («cruce», el resumen de informe.py). Con
    nota=None, la que ya esté marcada conserva la suya. Devuelve cuántas marcas ha puesto o quitado."""
    actuales, n = leer(cfg), 0
    facturas = {x.get('clave'): x for x in (cruce or {}).get('incidencias') or [] if x.get('clave')}
    for k in dict.fromkeys(claves):
        if not si:
            n += actuales.pop(k, None) is not None
        elif k in facturas:  # solo de las que ha enseñado la comparación, nunca otra que llegue de fuera
            x = facturas[k]
            m = actuales.setdefault(k, {'cuando': datetime.now().isoformat(timespec='seconds'),
                                        'usuario': E.quien()['usuario'],
                                        **{c: x.get(c) for c in ('tipo', 'sociedad', 'libro', 'numero', 'contraparte', 'total')}})
            if nota is not None:
                m['nota'] = ' '.join(str(nota).split())[:MAX_NOTA]
            n += 1
    if n:
        os.makedirs(E.carpeta(cfg), exist_ok=True)
        E._escribir(_ruta(cfg), {'version': 1, 'facturas': actuales})
    return n


# ------------------------------------------------------------------ la comparación sin lo revisado
def _dia(m):
    f = str(m.get('cuando') or '')
    return '%s/%s/%s' % (f[8:10], f[5:7], f[:4]) if len(f) >= 10 else ''


def texto(m):
    """La marca en una línea, para el Excel: la fecha y la nota."""
    return ' · '.join(x for x in (_dia(m), m.get('nota')) if x) if m else ''


def aplicar(cruce, marcas):
    """El resumen de la comparación sin contar lo revisado: en «totales» queda lo que falta por mirar y en «revisadas»,
    cuántas hay de cada clase. Cada factura dice si está revisada («revisada») o si lo estuvo y ha cambiado («cambio», el
    día en que se revisó). El original no se toca: al quitar una marca, todo vuelve a contar."""
    d = dict(cruce, totales=dict(cruce.get('totales') or {}), revisadas={})
    if cruce.get('incidencias') is None:  # el resumen de una versión anterior a las marcas
        return d
    antes, siguen = {}, {x.get('clave') for x in cruce['incidencias']}
    for k, m in marcas.items():  # las marcas de algo que ya no sale así: la última de cada factura
        cual = k.rpartition('#')[0]
        if k not in siguen and str(m.get('cuando') or '') > str(antes.get(cual, {}).get('cuando') or ''):
            antes[cual] = m
    t, d['incidencias'] = d['totales'], []
    for x in cruce['incidencias']:
        k = x.get('clave') or ''
        m, x = marcas.get(k), dict(x)
        if m is not None:
            x['revisada'] = {'fecha': _dia(m), 'nota': m.get('nota') or '', 'usuario': m.get('usuario') or ''}
            tipo = x.get('tipo')
            d['revisadas'][tipo] = d['revisadas'].get(tipo, 0) + 1
            if t.get(tipo):
                t[tipo] -= 1
            if tipo == 'proveedores_no_tenemos' and t.get('importe_proveedores_no_tenemos'):
                t['importe_proveedores_no_tenemos'] = round(t['importe_proveedores_no_tenemos'] - (x.get('total') or 0), 2)
        elif k.rpartition('#')[0] in antes:
            x['cambio'] = _dia(antes[k.rpartition('#')[0]])
        d['incidencias'].append(x)
    return d


def cuantas(cruce):
    """Cuántas facturas de la comparación están ya revisadas (de lo que devuelve «aplicar»)."""
    return sum(((cruce or {}).get('revisadas') or {}).values())
