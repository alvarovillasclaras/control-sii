"""El IVA del mes, casilla a casilla: el modelo 322 de cada sociedad de un grupo de IVA, o su 303 si no está en ninguno, calculado con el
libro de IVA de la contabilidad y comprobado con el SII.

- **El cálculo** sale del mismo libro que se usa para comparar («2. Libros contables»), leído con los formatos que la
  comparación ya ha aprendido. El SII lo comprueba y solo pone lo que el libro no dice: qué es cada factura, el desglose por
  tipos de las que vienen sumadas y el recargo de equivalencia.
- **El reparto**: cada código de IVA de un programa contable va a un concepto (CONCEPTOS) y el concepto dice a qué casillas va
  (CASILLAS), también sus abonos. Control SII propone el concepto con lo que dice el SII de esas facturas; vale cuando la
  persona lo confirma en «Equivalencias» (equivalencias.py). Si el libro no trae códigos, se reparte por el tipo de IVA y por la
  clase de cada factura en el SII.
- **Los ajustes** a mano son lo que no está en el libro: cuotas a compensar, prorrata, regularizaciones…
- **Se guarda** en <carpeta de datos>/.control-sii/iva.json: el reparto, los programas contables, los ajustes y qué sociedades
  forman el grupo.

Aquí solo se calcula: los ficheros para la AEAT los preparan presentar.py y, los del 303, presentar303.py. Los importes son Decimal, para que el
redondeo sea el de Excel y el de la AEAT (la mitad, hacia fuera).
"""
import json
import os
import re
import threading
from collections import Counter, OrderedDict, defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from controlsii import config as C
from controlsii import equipo as E
from controlsii import libros as L
from controlsii.modelos import liquidar_303

FICHERO = 'iva.json'
CENT = Decimal('0.01')
TOL = Decimal('0.05')  # hasta aquí, el libro y el SII cuadran
MAX_REDONDEO = Decimal(1)  # con las mismas facturas, un céntimo de cada una es redondeo, pero no más de esto en total
TIPOS = (Decimal(0), Decimal(2), Decimal(4), Decimal(5), Decimal('7.5'), Decimal(10), Decimal(21))
REAGYP = (Decimal(12), Decimal('10.5'))  # las compensaciones agrarias: solo en las compras
RECARGO = {Decimal(21): Decimal('5.2'), Decimal(10): Decimal('1.4'), Decimal(4): Decimal('0.5')}
MAX_MOTIVO = 200

# ------------------------------------------------------------------ a qué casillas va cada cosa
# concepto -> (texto, ¿el libro puede traerlo sin cuota, porque el IVA lo liquida quien compra?)
CONCEPTOS = {
    'E': OrderedDict([
        ('general', ('Ventas con IVA', False)),
        ('isp', ('Ventas con inversión del sujeto pasivo', False)),
        ('ue', ('Ventas a otros países de la UE', False)),
        ('export', ('Exportaciones y operaciones asimiladas', False)),
        ('localizacion', ('No sujetas por reglas de localización', False)),
        ('oss_ns', ('No sujetas, en ventanilla única', False)),
        ('oss', ('Sujetas, en ventanilla única', False)),
        ('nada', ('Sin IVA: a ninguna casilla', False)),
        ('sii', ('Cada factura, como esté en el SII', False))]),
    'R': OrderedDict([
        ('interior', ('Compras y gastos en España', False)),
        ('inversion', ('Bienes de inversión, en España', False)),
        ('ue', ('Compras a otros países de la UE', True)),
        ('ue_inv', ('Bienes de inversión de otros países de la UE', True)),
        ('isp', ('Compras con inversión del sujeto pasivo', True)),
        ('isp_inv', ('Bienes de inversión con inversión del sujeto pasivo', True)),
        ('importacion', ('Importaciones, por su DUA', False)),
        ('importacion_inv', ('Importaciones de bienes de inversión', False)),
        ('reagyp', ('Compensaciones agrarias (REAGYP)', False)),
        ('nada', ('Sin IVA, o no deducible: a ninguna casilla', False)),
        ('sii', ('Cada factura, como esté en el SII', True))])}

# (base, tipo, cuota) de cada fila. En el 322 el tipo se escribe al lado, así que la fila no va atada a él: estas son las
# que se usan para cada uno, y las de «otros», para los que no tienen la suya. La segunda de «otros» solo valió en 2024: después, la
# AEAT la pide a cero (modelos.SOLO_CEROS). En el 303 cada tipo tiene su fila, y las dos de «otros» van a cero
CASILLAS = {'322': {
    'general': {Decimal(21): (150, 151, 152), Decimal(10): (15, 16, 17), Decimal(4): (12, 13, 14)},
    'otros': [(18, 19, 20), (165, 166, 167)],
    'recargo': {Decimal('5.2'): (33, 34, 35), Decimal('1.4'): (30, 31, 32), Decimal('0.5'): (27, 28, 29), Decimal('1.75'): (156, 157, 158)},
    'recargo_otros': (168, 169, 170),
    'modificacion': (25, 26), 'modif_recargo': (36, 37), 'ue_dev': (21, 22), 'isp_dev': (23, 24),
    'interior': (45, 46), 'inversion': (47, 48), 'importacion': (49, 50), 'importacion_inv': (51, 52), 'ue': (53, 54),
    'ue_inv': (55, 56), 'rectificacion': (57, 58), 'reagyp': (None, 59),
    'info': {'ue': 71, 'export': 72, 'localizacion': 120, 'isp': 122, 'oss_ns': 123, 'oss': 124},
    'devengado': 38, 'deducible': 62, 'final': 70, 'siempre': (38, 62, 63, 68, 70)},
    '303': {
    'general': {Decimal(21): (7, 8, 9), Decimal(10): (4, 5, 6), Decimal(4): (1, 2, 3), Decimal(0): (150, 151, 152)},
    'otros': [(153, 154, 155), (165, 166, 167)],
    'recargo': {Decimal('5.2'): (22, 23, 24), Decimal('1.4'): (19, 20, 21), Decimal('0.5'): (168, 169, 170), Decimal('1.75'): (156, 157, 158)},
    'recargo_otros': (16, 17, 18),
    'modificacion': (14, 15), 'modif_recargo': (25, 26), 'ue_dev': (10, 11), 'isp_dev': (12, 13),
    'interior': (28, 29), 'inversion': (30, 31), 'importacion': (32, 33), 'importacion_inv': (34, 35), 'ue': (36, 37),
    'ue_inv': (38, 39), 'rectificacion': (40, 41), 'reagyp': (None, 42),
    'info': {'ue': 59, 'export': 60, 'localizacion': 120, 'isp': 122, 'oss_ns': 123, 'oss': 124},
    'devengado': 27, 'deducible': 45, 'final': 71, 'siempre': (27, 45, 46, 69, 71)}}
# la misma casilla del 322 en el 303, que casi siempre lleva otro número
EN_EL_303 = {21: 10, 22: 11, 23: 12, 24: 13, 25: 14, 26: 15, 36: 25, 37: 26, 38: 27, **{n: n - 17 for n in range(45, 63)}, 65: 66, 67: 68, 68: 69, 71: 59, 72: 60,
             **{n: n for n in (74, 75, 76, 77, 79, 80, 83, 84, 88, 93, 94, 99, 112, 120, 122, 123, 124, 125, 126, 127)}}


def _los_dos(del_322):
    """Unas casillas del 322, también con el número que tienen en el 303: {'322': …, '303': …}. Las que no están en él, fuera."""
    if isinstance(del_322, dict):
        return {'322': del_322, '303': OrderedDict((EN_EL_303[n], t) for n, t in del_322.items() if n in EN_EL_303)}
    return {'322': del_322, '303': tuple(EN_EL_303[n] for n in del_322 if n in EN_EL_303)}


NOMBRES = _los_dos(OrderedDict([  # las que se pueden ajustar a mano, las más corrientes primero
    (66, 'Cuotas a compensar de antes de entrar en el grupo'), (61, 'Regularización por la prorrata definitiva'),
    (60, 'Regularización de bienes de inversión'), (46, 'Compras y gastos en España, cuota'), (45, 'Compras y gastos en España, base'),
    (72, 'Exportaciones y operaciones asimiladas'), (71, 'Entregas intracomunitarias de bienes y servicios'),
    (120, 'No sujetas por reglas de localización'), (122, 'Sujetas con inversión del sujeto pasivo'),
    (76, 'Regularización de cuotas del art. 80.Cinco.5.ª LIVA'), (77, 'IVA a la importación liquidado por la Aduana'),
    (112, 'Pago a cuenta de gasolinas, gasóleos y biocarburantes'),
    (67, 'Regularización anual, si se tributa también a una Hacienda foral'), (25, 'Modificación de bases'), (26, 'Modificación de cuotas'),
    (47, 'Bienes de inversión en España, base'), (48, 'Bienes de inversión en España, cuota'), (49, 'Importaciones, base'),
    (50, 'Importaciones, cuota'), (53, 'Compras a la UE, base'), (54, 'Compras a la UE, cuota deducible'),
    (57, 'Rectificación de deducciones, base'), (58, 'Rectificación de deducciones, cuota'), (59, 'Compensaciones agrarias')]))
ANUALES = OrderedDict([  # y en diciembre, las del volumen de operaciones del año, iguales en los dos: el libro no dice cuáles son
    (83, 'Exentas sin derecho a deducción, en el año'), (99, 'Ventas de bienes de inversión, en el año'),
    (79, 'Inmuebles y operaciones financieras no habituales, en el año'), (80, 'Operaciones en régimen general, en el año'),
    (93, 'Entregas intracomunitarias, en el año'), (94, 'Exportaciones y asimiladas, en el año')])
DEVENGADAS = _los_dos((26, 37))  # las que un ajuste puede mover dentro del total devengado…
DEDUCIBLES = _los_dos((46, 48, 50, 52, 54, 56, 58, 59, 60, 61))  # …y del deducible
NO_ESTAN_EN_EL_SII = _los_dos((60, 61))  # las regularizaciones: no son de ninguna factura


def _d(x):
    return Decimal(str(round(x or 0.0, 2)))


def _cent(x):
    return x.quantize(CENT, ROUND_HALF_UP)


def tipo_de(base, cuota, habitual=None, tipos=TIPOS):
    """El tipo de IVA de una línea: el legal más parecido a su cuota entre su base. habitual: el de las demás líneas de su código,
    que vale si la cuota también cuadra con él (de 2 céntimos de base no se sabe cuál es)."""
    if habitual is not None and abs(cuota - base * habitual / 100) <= CENT:
        return habitual
    return min(tipos, key=lambda t: abs(cuota - base * t / 100)) if base else habitual or Decimal(0)


# ------------------------------------------------------------------ los libros
_cerrojo, _leido, _visto = threading.RLock(), {}, {}


def _ficheros(cfg):
    raiz = (cfg.get('rutas') or {}).get('libros_contables') or ''
    return [(s, f) for s in cfg.get('sociedades') or [] for f in L.ficheros_sociedad(os.path.join(raiz, s['carpeta']))] + [
        (None, f) for f in L.ficheros_sociedad(raiz)]


def _firma(cfg, ficheros):
    """Lo que cambia cómo se lee un libro: él, los formatos aprendidos, las sociedades y lo descargado (dice de quién es cada nombre)."""
    from controlsii import extraer as X
    cons = X.carpeta_consolidado(cfg)
    return (tuple((r, X.firma(r)) for _, r in ficheros), X.firma(L._ruta_perfiles()), X.firma(L._ruta_libros_fichero()),
            tuple((s['nif'], s['nombre'], s['carpeta']) for s in cfg.get('sociedades') or []),
            tuple((f, X.firma(os.path.join(cons, f))) for fs in (X.FICHEROS['emitidas'], X.FICHEROS['recibidas']) for f in fs))


def leer(cfg):
    """Las facturas de los libros de IVA, con el código de impuesto de cada línea, su mes («mes») y si es un abono. Solo de los
    formatos ya conocidos: aquí no se pregunta nada. Devuelve {'facturas', 'avisos', 'nuevos' (los ficheros que no se han podido
    leer, con la firma de su «formato» si se entiende), 'formatos' (qué se sabe de cada fichero, para «Equivalencias»)}. Se guarda
    en memoria hasta que cambie algún fichero."""
    ficheros = _ficheros(cfg)
    firma = _firma(cfg, ficheros)
    with _cerrojo:
        if _leido.get('firma') != firma:
            _leido.update(firma=None, datos=dict(_leer(cfg, ficheros), firma=firma))
            _leido['firma'] = firma
        return _leido['datos']


def _propuesto(ruta, hoja, sii):
    """Un formato que todavía no se sabe leer, con lo que se propone para él; None si no se entiende ni la fila de títulos."""
    try:
        fmt = L.Formato(ruta, hoja)
    except Exception:  # noqa: BLE001 - el motivo ya lo ha dicho preparar_fichero
        return None
    fmt.mapa_libro.update({L.norm_txt(v): x[0] for v, x in fmt.segun_el_sii('libro', sii.indice()).items() if v})
    return fmt


def _leer(cfg, ficheros):
    from controlsii import comparar as CMP
    from controlsii import equivalencias as Q
    sociedades, facturas, avisos, nuevos, formatos = cfg['sociedades'], [], [], [], []
    sii = CMP._Sii(cfg['rutas']['descargas_aeat'])
    vistas, repetidas, dicen = {}, 0, set()
    for s, ruta in ficheros:
        for hoja in L.hojas_con_libros(ruta):
            nombre = os.path.basename(ruta) + (' · ' + hoja if hoja else '')
            fmt, libro = CMP.preparar_fichero(ruta, False, sii, hoja)
            motivo = (libro or 'no se entiende') if fmt is None else ''
            if motivo:
                fmt = _propuesto(ruta, hoja, sii)
                if fmt is None:
                    nuevos.append({'fichero': nombre, 'motivo': motivo, 'formato': ''})
                    continue
                libro = fmt.libro_detectado(sii.indice)
            de_grupo = 'sociedad' in fmt.columnas
            if de_grupo:
                fmt.asignar_sociedades(sociedades, sii.indice)
            destino = [s] if s else sociedades if de_grupo or len(sociedades) == 1 else []
            x = Q.describir(fmt, libro, nombre, destino[0]['nif'] if destino and (s or not de_grupo) else '')
            formatos.append(x)
            if motivo:
                nuevos.append({'fichero': nombre, 'motivo': motivo, 'formato': fmt.firma})
                continue
            if not destino:
                avisos.append('%s no está en la carpeta de ninguna sociedad ni dice de cuál es: muévelo a la suya' % nombre)
            if any(abono for _, _, abono in x['documentos'].values()) or any(fmt.abonos.values()):
                dicen.add(fmt.firma)  # sus documentos distinguen los abonos
            for soc in destino:
                for f in L.extraer(fmt, libro, soc, con_partes=True)[0]:
                    if not f['mes'] or not f['partes']:
                        continue
                    f['formato'], f['abono'] = fmt.firma, L.es_abono(fmt, f['documento'])
                    k = (f['nif_tit'], f['libro'], f['norm'], f['nif'], f['mes'], f['base'], f['cuota'])
                    if vistas.setdefault(k, (ruta, hoja)) != (ruta, hoja):
                        repetidas += 1  # el mismo libro dejado dos veces: el del año y el del mes
                        continue
                    facturas.append(f)
    if repetidas:
        avisos.append('%d facturas están en dos ficheros: cuentan una sola vez.' % repetidas)
    facturas, _ = L.quitar_autorrepercutidas(facturas)
    for i, f in enumerate(facturas):
        f['id'] = i
        if f['formato'] not in dicen:
            f['abono'] = None  # si el libro no lo dice, en codigos(), con el SII
    return {'facturas': facturas, 'avisos': avisos, 'nuevos': nuevos, 'formatos': formatos}


def programas(d, g):
    """Los programas contables de unos libros ya leídos (leer), con lo que haya guardado de ellos (guardado)."""
    from controlsii import equivalencias as Q
    return Q.agrupar(d['formatos'], g['programas'])


def _mezclada(p):
    """¿La línea de una venta lleva varios tipos de IVA, o el recargo dentro de la cuota? Su cuota no es la de ningún tipo legal."""
    base, cuota = _d(p['base']), _d(p['cuota'])
    return bool(base and cuota) and abs(cuota - base * tipo_de(base, cuota) / 100) > TOL


def _por_tipos(facturas, sii, dir_cons):
    """Separa por tipos de IVA las ventas que el libro trae en una sola línea (Holded, un listado propio…) y les pone el recargo de
    equivalencia que el libro no trae, con el desglose que tiene el SII de esa factura si en lo demás suma lo mismo. Lo que venía en el
    libro se queda en «del_libro», por si luego cambia el SII. «separada» dice qué se ha sacado del SII: 'tipos' o 'recargo'."""
    from controlsii import extraer as X
    ventas, buscadas = [f for f in facturas if f['libro'] == 'E'], {}
    for f in ventas:
        f['partes'], f['separada'] = f.setdefault('del_libro', f['partes']), ''
        sin_recargo = not any(p['recargo'] for p in f['partes']) and (sii.busca(f) or [0] * 5)[4]
        if sin_recargo or any(_mezclada(p) for p in f['partes']):
            buscadas[f['nif_tit'], f['mes'][:4], f['norm']] = f
    ruta = os.path.join(dir_cons, X.FICHEROS['emitidas'][1])
    if not buscadas or not os.path.isfile(ruta):
        lineas = {}
    else:
        lineas = defaultdict(list)
        cab, ix, filas = X.abrir_csv(ruta)
        cols = [ix.get(c) for c in ('NIF_Titular', 'Ejercicio', 'Num_Factura_Norm', 'Tipo_IVA', 'Base', 'Cuota', 'Cuota_Recargo')]
        for r in filas if None not in cols else ():
            if len(r) < len(cab):
                continue
            nif, ej, norm, t, b, c, rec = (r[i].strip() for i in cols)
            if (nif, ej, norm) in buscadas:
                lineas[nif, ej, norm].append([L.importe(x.replace('.', ',')) or 0.0 for x in (t, b, c, rec)])
    for k, f in buscadas.items():
        suyas, out = [x for x in lineas.get(k, ()) if x[1] or x[2]], []
        base, cuota, recargo = (sum(p[c] for p in f['partes']) for c in ('base', 'cuota', 'recargo'))
        iguales = suyas and abs(sum(x[1] for x in suyas) - base) <= 0.05
        con_todo = iguales and abs(sum(x[2] + x[3] for x in suyas) - cuota - recargo) <= 0.05
        sin_su_recargo = iguales and not con_todo and not recargo and abs(sum(x[2] for x in suyas) - cuota) <= 0.05
        if con_todo and len(f['partes']) == 1 or sin_su_recargo and len({p['codigo'] for p in f['partes']}) == 1:
            f['partes'] = [dict(f['partes'][0], base=b, cuota=c, recargo=r, base_recargo=b if r else 0.0) for _, b, c, r in suyas]
            f['separada'] = 'recargo' if sin_su_recargo else 'tipos' if len(suyas) > 1 else ''
            continue
        for p in f['partes']:
            base, cuota = _d(p['base']), _d(p['cuota'])
            con = next((t for t, r in RECARGO.items() if not p['recargo'] and abs(cuota - base * (t + r) / 100) <= TOL), None)
            if _mezclada(p) and con is not None:  # Business Central: el recargo va dentro de la cuota
                r = float(_cent(base * RECARGO[con] / 100))
                out.append(dict(p, cuota=round(p['cuota'] - r, 2), recargo=r, base_recargo=p['base']))
            else:
                out.append(p)
        f['partes'] = out


# ------------------------------------------------------------------ lo que dice el SII de cada factura
class Sii:
    """Las facturas del SII de unos meses, para buscar en ellas las del libro."""

    def __init__(self, dir_cons, meses):
        from controlsii import indice
        self.por_num = defaultdict(list)
        for lib, nif_soc, norm, *resto in indice.clases(dir_cons, min(meses), max(meses)) if meses else []:
            self.por_num[nif_soc, lib, norm].append(resto)

    def busca(self, f):
        """[clase, base, cuota, periodo, recargo, tipo de factura] de esa factura en el SII, o None."""
        for n in (f['norm'], L.num_factura_norm(f.get('numero_alt'))):
            x = _la_misma(f, self.por_num.get((f['nif_tit'], f['libro'], n)) or (), 0, 2) if n else None
            if x:
                return x[1:]
        return None


def _la_misma(f, xs, nif, base):
    """De las facturas del SII con el número de f, la suya. Dos proveedores pueden usar el mismo número: en las compras tiene que ser
    del mismo NIF (con o sin el prefijo del país) o, si está escrito de otra forma, de la misma base. nif, base: dónde están en xs."""
    def igual(x):
        a, b = x[nif] or '', f['nif'] or ''
        return 3 if a == b else 2 if a and b and (a.endswith(b) or b.endswith(a)) else 1 if abs((x[base] or 0.0) - f['base']) <= 0.05 else 0
    mejor = max(xs, key=igual, default=None)
    return mejor if mejor is not None and (igual(mejor) or f['libro'] == 'E') else None


def segun_sii(libro, clase, con_cuota):
    """El concepto de una línea que se reparte como esté en el SII. El IVA del libro manda: una venta con IVA siempre es general, y una
    línea sin él solo cuenta si es informativa o la liquida quien compra. clase: '' si la factura no está en el SII."""
    if libro == 'E':
        return 'general' if con_cuota else clase if clase in CASILLAS['322']['info'] else 'nada'
    if con_cuota:
        return clase or 'interior'
    return clase if clase in CONCEPTOS['R'] and CONCEPTOS['R'][clase][1] else 'nada'


def _linea(f, p, x):
    """(concepto, base, cuota) de una línea del libro con su código ya repartido. Si el IVA lo liquida quien compra y el libro no
    trae la cuota, es la base por el tipo del código."""
    concepto, base, cuota = x['concepto'], _d(p['base']), _d(p['cuota'])
    if concepto == 'sii':
        concepto = segun_sii(f['libro'], p['clase'], bool(cuota))
    if not cuota and CONCEPTOS[f['libro']][concepto][1]:
        cuota = base * x['tipo'] / 100
    return concepto, base, cuota


def _numero(t):
    return ('%f' % t).rstrip('0').rstrip('.').replace('.', ',')


def _minuscula(texto):
    return texto[:1].lower() + texto[1:]


def _mayuscula(texto):
    return texto[:1].upper() + texto[1:]


def codigo_de(f, parte, visto):
    """El código con el que se reparte una línea: el del programa o, si el libro no lo trae, el tipo de IVA y, cuando no es una
    operación corriente, lo que es esa factura en el SII (visto)."""
    if parte['codigo']:
        return parte['codigo']
    base, cuota = _d(parte['base']), _d(parte['cuota'])
    concepto = segun_sii(f['libro'], visto[0] if visto else '', bool(cuota))
    que = 'IVA %s %%' % _numero(tipo_de(base, cuota, None, TIPOS if f['libro'] == 'E' else TIPOS + REAGYP)) if cuota else 'Sin IVA'
    return que if concepto in ('general', 'interior', 'nada') else '%s · %s, según el SII' % (que, _minuscula(CONCEPTOS[f['libro']][concepto][0]))


TODOS = '*'  # lo que se reparte sin código vale igual para todos los programas


def clave_codigo(libro, codigo, programa=''):
    """«R|21 es|3f2a…»: cada programa tiene sus códigos. Los que se confirmaron con la 0.2.48 no llevan programa: valían para todos."""
    return '|'.join([libro, L.norm_txt(codigo)] + ([programa] if programa else []))


def codigos(facturas, sii, programa_de=None):
    """Los códigos del libro, con lo que hace falta para repartirlos: {clave: {'libro', 'codigo', 'ids', 'en' (cuántas facturas de cada
    programa), 'base', 'cuota', 'meses', 'sociedades', 'clases' (cuántas facturas de cada concepto, según el SII), 'auto' (base y cuota
    de las que liquida quien compra)}}. Apunta en cada línea su «clave» y su «clase» en el SII. programa_de: {formato: programa}."""
    out = {}
    for f in facturas:
        visto, programa = sii.busca(f), (programa_de or {}).get(f.get('formato'), '')
        if f['abono'] is None or f.get('abono_sii'):
            f['abono_sii'], f['abono'] = True, (f['base'] or f['cuota']) < 0 or bool(visto) and (visto[5] or '').startswith('R')
        for p in f['partes']:
            cod = codigo_de(f, p, visto)
            p['clave'], p['clase'] = clave_codigo(f['libro'], cod, programa if p['codigo'] else TODOS), visto[0] if visto else ''
            x = out.setdefault(p['clave'], {
                'libro': f['libro'], 'codigo': cod, 'ids': set(), 'en': Counter(), 'base': Decimal(0), 'cuota': Decimal(0), 'meses': set(),
                'sociedades': set(), 'clases': Counter(), 'auto': [0.0, 0.0], 'con_cuota': False, 'tipos': Counter()})
            x['con_cuota'] = x['con_cuota'] or abs(p['cuota']) > 0.05
            if p['cuota']:
                x['tipos'][tipo_de(_d(p['base']), _d(p['cuota']))] += abs(p['base'])
            x['base'] += _d(p['base'])
            x['cuota'] += _d(p['cuota'])
            if f['id'] in x['ids']:
                continue
            x['ids'].add(f['id'])
            x['en'][programa] += 1
            x['meses'].add(f['mes'])
            x['sociedades'].add(f['nif_tit'])
            if visto:
                concepto = segun_sii(f['libro'], visto[0], bool(p['cuota']))
                x['clases'][concepto] += 1
                if CONCEPTOS[f['libro']][concepto][1] and visto[2]:
                    x['auto'][0] += visto[1]
                    x['auto'][1] += visto[2]
    return out


def proponer(x):
    """El concepto que se propone para un código, el tipo con el que se autoliquida y por qué: (concepto, tipo, motivo)."""
    libro, nom, clases = x['libro'], L.norm_txt(x['codigo']), x['clases'].most_common()
    tipo = tipo_de(_d(x['auto'][0]), _d(x['auto'][1])) if x['auto'][1] else Decimal(21)
    if len(clases) == 1:
        clase, n = clases[0]
        return clase, tipo, 'En el SII, %s: %s' % ('su única factura es' if n == 1 else 'sus %s facturas son' % _miles(n), _minuscula(CONCEPTOS[libro][clase][0]))
    if clases:  # el mismo código para cosas distintas: que decida cada factura
        return 'sii', tipo, 'En el SII las hay de varias clases: ' + '; '.join('%s, %s' % (_miles(n), _minuscula(CONCEPTOS[libro][c][0])) for c, n in clases)
    if x['con_cuota']:
        return ('general' if libro == 'E' else 'interior'), tipo, 'Lleva IVA y aún no está en el SII'
    for patron, concepto in ((r'\b(isp|inversion|reverse|rc)\b', 'isp'), (r'\b(ue|ce|intra\w*|eu|ec)\b', 'ue'), (r'\b(export\w*)\b', 'export')):
        if re.search(patron, nom) and concepto in CONCEPTOS[libro]:
            return concepto, tipo, 'Por el nombre del código: aún no está en el SII'
    return 'nada', tipo, 'No lleva IVA'


def reparto(codigos, guardado):
    """Cada código con su concepto: el confirmado o, mientras no lo esté, el que se propone. {clave: {…, 'concepto', 'tipo',
    'confirmado', 'motivo', 'propuesto'}}."""
    out = {}
    for k, x in codigos.items():
        g = guardado['reparto'].get(k) or guardado['reparto'].get(k.rsplit('|', 1)[0])  # el de su programa o el de la 0.2.48
        propuesto, tipo, motivo = proponer(x)
        out[k] = dict(x, concepto=g['concepto'] if g else propuesto, confirmado=bool(g), motivo=motivo, propuesto=propuesto,
                      habitual=x['tipos'].most_common(1)[0][0] if x['tipos'] else None,
                      tipo=Decimal(str(g['tipo'])) if g and g.get('tipo') is not None else tipo)
    return out


# ------------------------------------------------------------------ las casillas
class _Filas:
    """Las filas del modelo, según van apareciendo: qué es, en qué casillas va, cuánto suma y con qué facturas."""

    def __init__(self):
        self.filas = OrderedDict()

    def suma(self, parte, clave, texto, casillas, base, cuota, f, tipo=None):
        x = self.filas.setdefault((parte, clave), {'parte': parte, 'clave': '%s:%s' % (parte, clave), 'texto': texto, 'casillas': casillas,
                                                   'tipo': tipo, 'base': Decimal(0), 'cuota': Decimal(0), 'ids': OrderedDict()})
        x['base'] += base
        x['cuota'] += cuota
        b, c = x['ids'].get(f['id'], (0, 0))
        x['ids'][f['id']] = (b + base, c + cuota)


_ORDEN = ('general', 'ue_dev', 'isp_dev', 'modificacion', 'recargo', 'modif_recargo', 'interior', 'inversion', 'importacion',
          'importacion_inv', 'ue', 'ue_inv', 'rectificacion', 'reagyp', 'isp', 'export', 'localizacion', 'oss_ns', 'oss')


def calcular(facturas, codigos, ajustes=(), modelo='322', saldo=(0, False)):
    """Las casillas de una sociedad en un mes. facturas: las suyas de ese mes (con la «clave» de cada línea); codigos: el
    reparto; saldo, en el 303: (cuotas a compensar de meses anteriores, ¿pide la devolución?). Devuelve {'filas': […], 'casillas': {nº: importe},
    'devengado', 'deducible', 'resultado', 'tipo' (de declaración, en el 303), 'sin_confirmar'}."""
    M, F, pendientes = CASILLAS[modelo], _Filas(), set()
    otros = {}  # los tipos sin fila propia, por orden de llegada
    for f in facturas:
        abono = f['abono']
        for p in f['partes']:
            x = codigos[p['clave']]
            if not x['confirmado']:
                pendientes.add(p['clave'])
            concepto, base, cuota = _linea(f, p, x)
            if f['libro'] == 'E':
                if p['recargo']:
                    _recargo(F, M, p, f, abono)
                if concepto == 'general':
                    t = tipo_de(base, cuota, x['habitual'])
                    if abono:
                        F.suma('dev', 'modificacion', 'Modificación de bases y cuotas (abonos)', M['modificacion'], base, cuota, f)
                    elif base or cuota:
                        if t in M['general']:
                            c = M['general'][t]
                        else:
                            c = otros.setdefault(t, M['otros'][min(len(otros), len(M['otros']) - 1)])
                        F.suma('dev', 'general %05.2f' % (100 - t), 'Ventas al %s %%' % _numero(t), (c[0], c[2]), base, cuota, f, t)
                elif concepto in M['info']:
                    F.suma('info', concepto, CONCEPTOS['E'][concepto][0], (M['info'][concepto], None), base, Decimal(0), f)
                continue
            if concepto == 'nada':
                continue
            if CONCEPTOS['R'][concepto][1]:  # el IVA lo liquida quien compra: devengado y deducible
                c = 'ue_dev' if concepto.startswith('ue') else 'isp_dev'
                F.suma('dev', c, CONCEPTOS['R'][concepto.replace('_inv', '')][0], M[c], base, cuota, f)
            ded = 'rectificacion' if abono else concepto if concepto.startswith('ue') else concepto.replace('isp_inv', 'inversion').replace('isp', 'interior')
            texto = 'Abonos de proveedores' if abono else CONCEPTOS['R'][concepto][0]
            F.suma('ded', ded, texto, M[ded], base if M[ded][0] else Decimal(0), cuota, f)
    cas = defaultdict(Decimal)
    for x in F.filas.values():
        x['base'], x['cuota'] = _cent(x['base']), _cent(x['cuota'])
        if x['casillas'] in (M['ue_dev'], M['isp_dev']) and min(x['base'], x['cuota']) < 0:  # solo hay abonos, y esas no admiten negativos
            x['casillas'] = M['modificacion']
        b, c = x['casillas']
        if b:
            cas[b] += x['base']
        if c:
            cas[c] += x['cuota']
            if x['tipo'] is not None:
                cas[c - 1] = x['tipo']
    for a in ajustes:
        cas[a['casilla']] += Decimal(a['importe']) / 100
    dev = sum(x['cuota'] for x in F.filas.values() if x['parte'] == 'dev') + _ajustado(ajustes, DEVENGADAS[modelo])
    ded = sum(x['cuota'] for x in F.filas.values() if x['parte'] == 'ded') + _ajustado(ajustes, DEDUCIBLES[modelo])
    cas[M['devengado']], cas[M['deducible']], tipo = dev, ded, ''
    if modelo == '303':
        cas[46] = dev - ded
        cas, tipo = liquidar_303(cas, *saldo)
    else:
        cas[63] = dev - ded + cas[76]
        cas[64], cas[65] = Decimal(100), cas[63]
        cas[68] = cas[65] + cas[77] - cas[66] + cas[67]
        cas[70] = cas[68] - cas[112]  # la [69], lo que ya se declaró, solo va en las complementarias (presentar.py)
    filas = sorted(F.filas.values(), key=lambda x: (_ORDEN.index(x['clave'].split(':')[1].split(' ')[0]), x['clave']))
    return {'filas': filas, 'casillas': {k: v for k, v in sorted(cas.items()) if v or k in M['siempre']}, 'devengado': dev,
            'deducible': ded, 'resultado': cas[M['final']], 'tipo': tipo, 'sin_confirmar': pendientes}


def _ajustado(ajustes, cuales):
    return sum((Decimal(a['importe']) / 100 for a in ajustes if a['casilla'] in cuales), Decimal(0))


def _recargo(F, M, p, f, abono):
    base, r = _d(p.get('base_recargo') or p['base']), _d(p['recargo'])
    if abono:
        F.suma('dev', 'modif_recargo', 'Modificación del recargo de equivalencia', M['modif_recargo'], base, r, f)
        return
    t = min(list(M['recargo']) + [Decimal('0.26'), Decimal('0.62'), Decimal(1)], key=lambda t: abs(r - base * t / 100))
    c = M['recargo'].get(t, M['recargo_otros'])
    F.suma('dev', 'recargo %05.2f' % (100 - t), 'Recargo de equivalencia al %s %%' % _numero(t), (c[0], c[2]), base, r, f, t)


# ------------------------------------------------------------------ comprobar con el SII
def comprobar(facturas, codigos, del_sii):
    """Lo que suman las facturas del libro de una sociedad en un mes y las que tiene el SII en ese periodo, por libro. del_sii:
    {'emitidas': {'facturas', 'base', 'cuota'}, 'recibidas': …}, con las autoliquidadas en la cuota."""
    out = {}
    for libro, lib in (('E', 'emitidas'), ('R', 'recibidas')):
        n, base, cuota = 0, Decimal(0), Decimal(0)
        for f in facturas:
            if f['libro'] != libro:
                continue
            n += 1
            for p in f['partes']:
                _, b, c = _linea(f, p, codigos[p['clave']])
                base += b
                cuota += c + (_d(p['recargo']) if libro == 'E' else 0)
        s = del_sii.get(lib) or {'facturas': 0, 'base': 0.0, 'cuota': 0.0}
        db, dc = _cent(base) - _d(s['base']), _cent(cuota) - _d(s['cuota'])
        out[lib] = {'facturas': n, 'base': _cent(base), 'cuota': _cent(cuota), 'sii': s, 'dif_base': db, 'dif_cuota': dc,
                    'ok': _redondeo(max(abs(db), abs(dc)), n, s['facturas'])}
    return out


def _redondeo(dif, n, en_el_sii):
    """¿Es una diferencia de redondeo? Con las mismas facturas en los dos sitios, hasta un céntimo por cada una."""
    return dif <= TOL or n == en_el_sii and dif <= min(MAX_REDONDEO, CENT * n)


def diferencias(facturas, codigos, del_sii):
    """Qué facturas explican que no cuadren: las del libro que el SII no tiene en ese periodo, las del SII que no están en el
    libro de ese mes y las que tienen otro importe. del_sii: las facturas del SII de la sociedad en ese periodo. «f» es la del
    libro y «norm», el número de la del SII, para buscarlas en otros meses."""
    por_num, vistas, out = defaultdict(list), set(), []
    for s in del_sii:
        por_num[s['libro'], s['num_norm']].append(s)
    for f in facturas:
        lib = 'emitidas' if f['libro'] == 'E' else 'recibidas'
        s = next((x for n in (f['norm'], L.num_factura_norm(f.get('numero_alt'))) if n for x in [
            _la_misma(f, [y for y in por_num.get((lib, n), ()) if id(y) not in vistas], 'nif', 'base')] if x), None)
        lineas = [_linea(f, p, codigos[p['clave']]) for p in f['partes']]
        base = sum(l[1] for l in lineas)
        cuota = sum(l[2] for l in lineas) + (sum(_d(p['recargo']) for p in f['partes']) if f['libro'] == 'E' else 0)
        comun = {'f': f, 'libro': lib, 'num': f['numero'], 'nombre': f['nombre'], 'fecha': f['fecha'], 'base': base, 'cuota': _cent(cuota)}
        if s is None:
            out.append(dict(comun, que='solo_libro', base_sii=None, cuota_sii=None))
            continue
        vistas.add(id(s))
        if abs(base - _d(s['base'])) > TOL or abs(cuota - _d(s['cuota'])) > TOL:
            out.append(dict(comun, que='distinta', base_sii=_d(s['base']), cuota_sii=_d(s['cuota'])))
    for s in del_sii:
        if id(s) not in vistas:
            out.append({'que': 'solo_sii', 'norm': s['num_norm'], 'libro': s['libro'], 'num': s['num'], 'nombre': s['nombre'],
                        'fecha': date.fromisoformat(s['fecha']) if s['fecha'] else None, 'base': None,
                        'cuota': None, 'base_sii': _d(s['base']), 'cuota_sii': _d(s['cuota'])})
    return out


# ------------------------------------------------------------------ meses y plazo
def meses(facturas):
    return sorted({f['mes'] for f in facturas})


def mes_propuesto(ms, hoy):
    """El último mes ya terminado que hay en el libro."""
    pasados = [m for m in ms if m < '%04d/%02d' % (hoy.year, hoy.month)]
    return (pasados or ms or ['%04d/%02d' % (hoy.year, hoy.month)])[-1]


def plazo(mes, festivos=()):
    """El último día para presentar el IVA de un mes: el 30 del siguiente (el de enero, el último de febrero) o, si no es hábil,
    el primero que lo sea."""
    a, m = int(mes[:4]), int(mes[5:7])
    d = date(a, 3, 1) - timedelta(days=1) if m == 1 else date(a + m // 12, m % 12 + 1, 30)
    while d.weekday() > 4 or d in festivos:
        d += timedelta(days=1)
    return d


# ------------------------------------------------------------------ lo que se guarda
def _ruta(cfg):
    return os.path.join(E.carpeta(cfg), FICHERO)


def guardado(cfg):
    """{'reparto': {clave: {concepto, tipo…}}, 'programas': {id: …} (equivalencias.agrupar), 'ajustes': {'nif|mes': […]}, 'grupo':
    {'sociedades', 'dominante'} o None, y lo de presentar.py: 'presentacion' (los datos que piden los ficheros) y 'presentados' (lo que dicen los
    PDF)}. Si el fichero está pero no se puede leer, ValueError: así nunca se escribe encima."""
    vacio = {'reparto': {}, 'programas': {}, 'ajustes': {}, 'grupo': None, 'presentacion': {}, 'presentados': {}}
    try:
        with open(_ruta(cfg), encoding='utf-8-sig') as f:
            d = json.load(f)
    except FileNotFoundError:
        return vacio
    except ValueError:
        d = None
    if not isinstance(d, dict) or not all(isinstance(d.get(k, {}), dict) for k in ('reparto', 'programas', 'ajustes', 'presentacion', 'presentados')):
        raise ValueError('No se puede leer el fichero del reparto del IVA, así que no se cambia. Está en «%s».' % _ruta(cfg))
    r = {k: v for k, v in d.get('reparto', {}).items() if isinstance(v, dict) and v.get('concepto') in CONCEPTOS.get(k[:1], ())}
    return {'reparto': r, 'programas': {k: v for k, v in d.get('programas', {}).items() if isinstance(v, dict)},
            'ajustes': d.get('ajustes', {}), 'grupo': d.get('grupo'), 'presentacion': d.get('presentacion', {}),
            'presentados': {k: v for k, v in d.get('presentados', {}).items() if isinstance(v, dict)}}


def _escribir(cfg, d):
    os.makedirs(E.carpeta(cfg), exist_ok=True)
    E._escribir(_ruta(cfg), dict({'version': 2}, **d))


def confirmar(cfg, decisiones):
    """Guarda a qué concepto va cada código: [{'clave', 'codigo', 'concepto', 'tipo'}]. Con concepto None, deja de estar
    confirmado. Devuelve cuántos ha cambiado."""
    from controlsii import equivalencias as Q
    d, n = guardado(cfg), 0
    progs = programas(leer(cfg), d)
    for k in [k for k in d['reparto'] if k.count('|') == 1]:  # los de la 0.2.48 pasan a cada uno de los programas que hay
        x = d['reparto'].pop(k)
        for p in (*progs, TODOS):
            d['reparto'].setdefault('%s|%s' % (k, p), x)
    for x in decisiones:
        k = str(x.get('clave') or '')
        if k[:2] not in ('E|', 'R|'):
            continue
        if x.get('concepto') is None:
            n += d['reparto'].pop(k, None) is not None
            continue
        if x['concepto'] not in CONCEPTOS[k[0]]:
            raise ValueError('Elige a qué casillas va «%s».' % (x.get('codigo') or k.split('|')[1]))
        tipo = None
        if CONCEPTOS[k[0]][x['concepto']][1]:
            tipo = L.importe(x.get('tipo')) if x.get('tipo') not in (None, '') else 21.0
            if tipo is None or not 0 < tipo <= 100:
                raise ValueError('El tipo con el que te autoliquidas tiene que ser un porcentaje: 21, 10 o 4.')
        d['reparto'][k] = {'codigo': str(x.get('codigo') or k.split('|')[1])[:80], 'concepto': x['concepto'], 'tipo': tipo,
                           'cuando': date.today().isoformat(), 'usuario': E.quien()['usuario']}
        n += 1
    if n:  # con sus programas: si mañana cambian los ficheros, sus códigos siguen siendo los mismos
        _escribir(cfg, dict(d, programas=Q.para_guardar(progs)))
    return n


def poner_grupo(cfg, nifs, dominante):
    """Qué sociedades están en el grupo de IVA (presentan el 322) y cuál es la dominante. Con ninguna, no hay grupo."""
    de = [s['nif'] for s in cfg.get('sociedades') or []]
    nifs = [n for n in de if n in set(nifs or ())]
    if nifs and dominante not in nifs:
        raise ValueError('Elige cuál es la sociedad dominante del grupo.')
    d = guardado(cfg)
    d['grupo'] = {'sociedades': nifs, 'dominante': dominante if nifs else ''}
    _escribir(cfg, d)


def _clave_ajuste(nif, mes):
    return '%s|%s' % (nif, mes)


def modelo_de(g, nif):
    """El que presenta una sociedad: el 322 si está en el grupo de IVA y, si no, el 303."""
    return '322' if nif in ((g['grupo'] or {}).get('sociedades') or ()) else '303'


def ajustar(cfg, nif, mes, casilla, importe, motivo):
    """Añade un ajuste a mano a una casilla de una sociedad en un mes."""
    if nif not in {s['nif'] for s in cfg.get('sociedades') or []} or not re.fullmatch(r'20\d\d/(0[1-9]|1[0-2])', str(mes)):
        raise ValueError('Elige la sociedad y el mes.')
    try:
        casilla = int(casilla)
    except (TypeError, ValueError):
        casilla = 0
    x = L.importe(str(importe or '').replace('−', '-'))
    motivo, d = ' '.join(str(motivo or '').split())[:MAX_MOTIVO], guardado(cfg)
    modelo = modelo_de(d, nif)
    if casilla not in ajustables(modelo, mes):
        raise ValueError('Elige la casilla que quieres ajustar.')
    if not x:
        raise ValueError('Escribe el importe del ajuste, por ejemplo 1.815,00 o -250,00.')
    if not motivo:
        raise ValueError('Escribe el motivo: es lo que explicará el ajuste cuando lo revises.')
    d['ajustes'].setdefault(_clave_ajuste(nif, mes), []).append({
        'modelo': modelo, 'casilla': casilla, 'importe': int(round(x * 100)), 'motivo': motivo, 'cuando': date.today().isoformat(), 'usuario': E.quien()['usuario']})
    _escribir(cfg, d)


def quitar_ajuste(cfg, nif, mes, i):
    d, k = guardado(cfg), _clave_ajuste(nif, mes)
    xs = d['ajustes'].get(k) or []
    if not 0 <= int(i) < len(xs):
        return False
    del xs[int(i)]
    if not xs:
        d['ajustes'].pop(k, None)
    _escribir(cfg, d)
    return True


def ajustables(modelo, mes):
    """{casilla: nombre} de las que se pueden ajustar a mano en un mes."""
    return {**NOMBRES[modelo], **ANUALES} if mes.endswith('/12') else NOMBRES[modelo]


def ajustes_de(g, nif, mes):
    """Los ajustes de una sociedad en un mes, cada uno con su sitio («i»), para quitarlo. Los de antes de entrar en el grupo o de salir de él son de
    casillas del otro modelo: no cuentan. Hasta la 0.2.55 solo los había del 322, y no lo decían."""
    modelo = modelo_de(g, nif)
    return [dict(a, i=i) for i, a in enumerate(g['ajustes'].get(_clave_ajuste(nif, mes)) or [])
            if a.get('modelo', '322') == modelo and a.get('casilla') in ajustables(modelo, mes)]


# ------------------------------------------------------------------ lo que enseña cada pantalla
MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre')
LIBROS = {'emitidas': 'Ventas', 'recibidas': 'Compras'}
PARTES = (('dev', 'IVA devengado'), ('ded', 'IVA deducible'), ('info', 'Información adicional'))


def texto_mes(mes):
    return '%s de %s' % (MESES[int(mes[5:7]) - 1], mes[:4])


def _mes_antes(mes):
    a, m = int(mes[:4]), int(mes[5:7])
    return '%04d/%02d' % ((a, m - 1) if m > 1 else (a - 1, 12))


def _eur(x):
    return '{:,.2f}'.format(x).replace(',', ' ').replace('.', ',').replace(' ', '.') + ' €'


def _miles(n):
    return '{:,}'.format(n).replace(',', '.')


def _cuantas(n, una='factura', varias='facturas'):
    return '%s %s' % (_miles(n), una if n == 1 else varias)


def _datos(cfg, dir_cons):
    """Lo común a todas las pantallas: (libros, facturas por sociedad y mes, meses, SII, códigos ya repartidos, lo guardado). Se
    guarda en memoria mientras no cambien los libros, sus programas ni lo descargado."""
    from controlsii import equivalencias as Q
    d, g = leer(cfg), guardado(cfg)
    programa_de = Q.de_cada_formato(programas(d, g))
    clave = d['firma'], dir_cons, tuple(sorted(programa_de.items()))
    with _cerrojo:
        if _visto.get('clave') != clave:
            _visto['clave'], ms, por = None, meses(d['facturas']), defaultdict(list)
            for f in d['facturas']:
                por[f['nif_tit'], f['mes']].append(f)
            sii = Sii(dir_cons, ms)
            _por_tipos(d['facturas'], sii, dir_cons)
            _visto.update(clave=clave, datos=(por, ms, sii, codigos(d['facturas'], sii, programa_de)))
        por, ms, sii, cods = _visto['datos']
    return d, por, ms, sii, reparto(cods, g), g


def del_mes(nif, mes, por, cods, g):
    """Las casillas de una sociedad en un mes (calcular), del modelo que presenta, con sus ajustes y, en el 303, con las cuotas que le quedaran."""
    from controlsii import presentar303 as T
    modelo = modelo_de(g, nif)
    s = T.saldo(g, nif, mes) if modelo == '303' else {'pendientes': 0, 'devolver': False}
    return calcular(por.get((nif, mes)) or [], cods, ajustes_de(g, nif, mes), modelo, (s['pendientes'], s['devolver']))


def _una(nif, mes, por, cods, del_sii, g):
    """El mes de una sociedad: sus casillas, la comprobación con el SII y si queda algo por revisar."""
    fs, modelo, aj = por.get((nif, mes)) or [], modelo_de(g, nif), ajustes_de(g, nif, mes)
    r, c = del_mes(nif, mes, por, cods, g), comprobar(fs, cods, del_sii.get(nif) or {})
    # y lo que se paga y lo que se deduce: las facturas pueden cuadrar y estar mal repartidas (una compra a la UE como si fuera de aquí,
    # una venta a ninguna casilla, el IVA que no se puede deducir, la prorrata sin aplicar…)
    ventas, compras = c['emitidas'], c['recibidas']
    totales = {'devengado': (r['devengado'], _d(ventas['sii'].get('devengado')) + _d(compras['sii'].get('devengado')), (ventas, compras)),
               'deducible': (r['deducible'] - _ajustado(aj, NO_ESTAN_EN_EL_SII[modelo]), _d(compras['sii'].get('deducible')), (compras,))}
    totales = {k: {'libro': a, 'sii': b, 'ok': _redondeo(abs(a - b), sum(x['facturas'] for x in xs), sum(x['sii']['facturas'] for x in xs))}
               for k, (a, b, xs) in totales.items()}
    cuadra = all(x['ok'] for x in (*c.values(), *totales.values()))
    hay = bool(fs) or any(x['sii']['facturas'] for x in c.values())
    return dict(r, facturas=len(fs), modelo=modelo, comprobacion=c, totales=totales, cuadra=cuadra,
                estado='vacia' if not hay else 'lista' if cuadra and not r['sin_confirmar'] else 'revisar')


def _no_cuadra(x):
    """En qué no coinciden el libro y el SII de una sociedad (_una), en una frase por libro. Lo que se paga y lo que se deduce, solo si
    sus facturas cuadran: si no, ya se sabe por qué."""
    out, c, t = [], x['comprobacion'], x['totales']
    for lib, x in c.items():
        if x['ok']:
            continue
        n, s = x['facturas'], x['sii']['facturas']
        if not n or not s:
            out.append('%s: %s' % (LIBROS[lib], 'el libro no tiene ninguna factura y el SII, %s' % _miles(s) if not n
                                   else 'el SII no tiene la única factura del libro' if n == 1 else 'el SII no tiene ninguna de las %s del libro' % _cuantas(n)))
            continue
        difs = ['%s %s de %s' % (_eur(abs(v)), 'más' if v > 0 else 'menos', q) for v, q in ((x['dif_base'], 'base'), (x['dif_cuota'], 'IVA')) if abs(v) > TOL]
        out.append('%s: el libro tiene %s%s' % (LIBROS[lib], ' y '.join(difs), '' if n == s else ' (%s, y %s en el SII)' % (_cuantas(n), _miles(s))))
    for k, libros in _TOTALES.items():
        if all(c[lib]['ok'] for lib in libros) and not t[k]['ok']:
            out.append('El IVA %s es %s en el libro y %s en el SII' % (k, _eur(t[k]['libro']), _eur(t[k]['sii'])))
    return '. '.join(out)


_TOTALES = {'devengado': ('emitidas', 'recibidas'), 'deducible': ('recibidas',)}  # de qué libros sale cada uno


def _por_decir(d, progs, sociedades):
    """Los avisos de lo que no se lee de los libros hasta que la persona lo diga en «Equivalencias»."""
    from controlsii import equivalencias as Q
    nombre, out = Q.nombres(progs, sociedades), []
    for k, p in progs.items():
        falta = Q.por_decir([x for x in d['formatos'] if x['firma'] in p['formatos']])
        falta = {k: list(OrderedDict.fromkeys(xs)) for k, xs in falta.items()}  # «Emitidas.xlsx», en la carpeta de cada sociedad
        cita = lambda xs: ', '.join('«%s»' % x for x in xs[:3]) + (' y %d más' % (len(xs) - 3) if len(xs) > 3 else '')  # noqa: E731
        for que, xs, titulo, detalle in [
                ('columnas', falta['columnas'], 'Un libro de un formato nuevo: %s' if len(falta['columnas']) == 1 else 'Libros de un formato nuevo: %s',
                 'Repasa qué es cada columna y desde entonces se lee solo'),
                ('documentos', falta['libros'], 'No sé si es el libro de ventas o el de compras: %s', 'No cuenta hasta que lo digas'),
                ('documentos', falta['documentos'], 'No sé si son ventas o compras: %s', 'Son documentos de %s y no cuentan hasta que lo digas' % nombre[k]),
                ('sociedades', falta['sociedades'], 'No sé de qué sociedad son: %s', 'Son nombres de %s y sus facturas no cuentan hasta que lo digas' % nombre[k])]:
            if xs:
                out.append({'clase': 'p-aviso', 'titulo': titulo % cita(xs), 'detalle': detalle, 'va': 'equivalencias', 'programa': k, 'que': que})
    return out + [{'clase': 'p-aviso', 'titulo': 'No puedo leer «%s»' % n['fichero'], 'detalle': n['motivo'], 'va': ''} for n in d['nuevos'] if not n['formato']]


def _el_del_mes(r, modelo):
    """El resultado de una sociedad en un mes. El del 322 es la [68], la que va al 353: antes de restar el pago a cuenta de carburantes."""
    return r['casillas'][68] if modelo == '322' else r['resultado']


def resumen(cfg, dir_cons, mes=None, hoy=None):
    """La pantalla «IVA del mes»: cada sociedad con su devengado, su deducible y su resultado, si cuadra con el SII, y lo que hay
    por revisar. Sin libros que se puedan leer, «meses» viene vacío."""
    from controlsii import indice
    from controlsii.cruce import festivos_nacionales
    hoy = hoy or date.today()
    d, por, ms, _, cods, g = _datos(cfg, dir_cons)
    por_decir = _por_decir(d, programas(d, g), cfg['sociedades'])
    if not ms:
        return {'meses': [], 'avisos': por_decir}
    mes = mes if mes in ms else mes_propuesto(ms, hoy)
    antes, sumas = _mes_antes(mes), indice.sumas_del_mes(dir_cons, mes)
    socs, avisos, pendientes = [], [], set()
    for s in cfg['sociedades']:
        x = _una(s['nif'], mes, por, cods, sumas, g)
        pendientes |= x['sin_confirmar']
        no_cuadra = _no_cuadra(x)
        compensa = bool(x['modelo'] == '303' and x['casillas'].get(78))
        x = dict({k: x[k] for k in ('devengado', 'deducible', 'facturas', 'modelo', 'cuadra', 'estado', 'comprobacion')}, resultado=_el_del_mes(x, x['modelo']),
                 nif=s['nif'], nombre=s['nombre'], dominante=s['nif'] == (g['grupo'] or {}).get('dominante'), compensa=compensa,
                 antes=_el_del_mes(del_mes(s['nif'], antes, por, cods, g), x['modelo']))
        if not x['cuadra']:
            avisos.append({'clase': 'p-mal', 'titulo': '%s: el libro y el SII no cuadran' % s['nombre'], 'detalle': no_cuadra,
                           'va': 'sociedad', 'nif': s['nif']})
        socs.append(x)
    if pendientes:
        suyos = {p for k in pendientes for p in cods[k]['en']}
        avisos.append({'clase': 'p-aviso', 'titulo': 'Un código de IVA por confirmar' if len(pendientes) == 1 else '%d códigos de IVA por confirmar' % len(pendientes),
                       'detalle': 'Cuentan con lo que dice el SII de sus facturas. Se confirman una vez y valen para todos los meses', 'va': 'equivalencias',
                       'programa': suyos.pop() if len(suyos) == 1 else '', 'que': 'codigos'})
    avisos += por_decir + [{'clase': 'p-gris', 'titulo': a, 'detalle': '', 'va': ''} for a in d['avisos']]
    del_sii = Counter(f['separada'] for s in cfg['sociedades'] for f in por.get((s['nif'], mes)) or [] if f['libro'] == 'E')
    notas = ['%s de varios tipos de IVA %s en una sola línea de tu libro: %s con el desglose del SII.' % (
        _cuantas(del_sii['tipos'], 'venta', 'ventas'), *(('viene', 'se separa') if del_sii['tipos'] == 1 else ('vienen', 'se separan')))] if del_sii['tipos'] else []
    if del_sii['recargo']:
        notas.append('El recargo de equivalencia de %s sale del SII: tu libro no lo trae.' % _cuantas(del_sii['recargo'], 'venta', 'ventas'))
    con_ajustes, compensan = sum(1 for x in socs if ajustes_de(g, x['nif'], mes)), sum(x['compensa'] for x in socs)
    if con_ajustes:
        notas.append('El resultado incluye los ajustes a mano de %s.' % _cuantas(con_ajustes, 'sociedad', 'sociedades'))
    if compensan:
        notas.append('Al resultado de %s ya se le han restado las cuotas a compensar de meses anteriores.' % _cuantas(compensan, 'sociedad', 'sociedades'))
    limite = plazo(mes, festivos_nacionales({int(mes[:4]), int(mes[:4]) + 1}))
    suyas = [x for x in socs if x['modelo'] == '322'] or socs
    return {'meses': ms, 'mes': mes, 'texto_mes': texto_mes(mes), 'mes_antes': texto_mes(antes) if antes in ms else '',
            'sociedades': socs, 'avisos': avisos, 'grupo': g['grupo'], 'plazo': limite, 'quedan': (limite - hoy).days, 'pendientes': len(pendientes), 'notas': notas,
            'total': {k: sum((x[k] for x in suyas), Decimal(0)) for k in ('devengado', 'deducible', 'resultado', 'antes')}}


def _fila(x):
    return {'clave': x['clave'], 'texto': x['texto'], 'casillas': [c for c in x['casillas'] if c], 'facturas': len(x['ids']),
            'base': None if x['casillas'][0] is None else x['base'], 'cuota': x['cuota'] if x['parte'] != 'info' else None}


def _por_ajuste(a, modelo):
    """La fila que añade un ajuste a mano a su tabla."""
    imp, n = Decimal(a['importe']) / 100, a['casilla']
    cuota = n in DEVENGADAS[modelo] + DEDUCIBLES[modelo]
    return {'clave': '', 'texto': 'Ajuste a mano: ' + a['motivo'], 'casillas': [n], 'facturas': None, 'base': None if cuota else imp,
            'cuota': imp if cuota else None}


DE_CADA_PARTE = {'dev': _los_dos((25,)), 'ded': _los_dos((45, 47, 49, 53, 57)), 'info': _los_dos((71, 72, 120, 122))}  # las bases que se ajustan


def _tablas(r, ajustes, modelo):
    """Las filas de cada parte del modelo, con los ajustes a mano detrás."""
    cuotas = {'dev': DEVENGADAS[modelo], 'ded': DEDUCIBLES[modelo], 'info': ()}
    return {p: [_fila(x) for x in r['filas'] if x['parte'] == p] + [_por_ajuste(a, modelo) for a in ajustes if a['casilla'] in DE_CADA_PARTE[p][modelo] + cuotas[p]]
            for p, _ in PARTES}


# del devengado y el deducible al resultado: (texto, casilla, cómo se calcula: con las demás casillas y {dev} y {ded}). Las que son un dato, None
AL_RESULTADO = {'322': [
    (NOMBRES['322'][76], 76, None), ('Devengado menos deducible', 63, '{dev}-{ded}+{76}'), ('Atribuible al Estado, 100 %', 65, '{63}'), (NOMBRES['322'][77], 77, None),
    (NOMBRES['322'][66], 66, None), (NOMBRES['322'][67], 67, None), (NOMBRES['322'][112], 112, None), ('Resultado del 322', 70, '{65}+{77}-{66}+{67}-{112}')], '303': [
    ('Devengado menos deducible', 46, '{dev}-{ded}'), (NOMBRES['303'][76], 76, None), ('Atribuible al Estado, 100 %', 66, '{46}+{76}'), (NOMBRES['303'][77], 77, None),
    ('Cuotas a compensar de meses anteriores, aplicadas', 78, None), (NOMBRES['303'][68], 68, None), (NOMBRES['303'][112], 112, None),
    ('Resultado del 303', 71, '{66}+{77}-{78}+{68}-{112}')]}


def _resultado(c, modelo):
    """Cómo se llega del devengado y el deducible al resultado: [{'texto', 'casilla', 'importe', 'formula', 'final'}]. Los datos, solo si los hay; las
    cuotas a compensar, siempre."""
    return [{'texto': t, 'casilla': n, 'importe': c.get(n, Decimal(0)), 'formula': f, 'final': n == CASILLAS[modelo]['final']}
            for t, n, f in AL_RESULTADO[modelo] if f or n in c or n == (66 if modelo == '322' else 78)]


def _otro_mes(x, nif, mes, por, sii):
    """Dónde está la factura que falta en el libro o en el SII: en otro mes, si la hay."""
    if x['que'] == 'solo_libro':
        visto = sii.busca(x['f'])
        return 'En el SII está en %s' % texto_mes(visto[3]) if visto else \
            'No está en el SII: tu contabilidad la marca para no enviarse' if x['f'].get('excluida') else 'No está en el SII'
    lib = 'E' if x['libro'] == 'emitidas' else 'R'
    otro = next((m for (n, m), fs in por.items() if n == nif and m != mes and any(
        f['libro'] == lib and x['norm'] in (f['norm'], L.num_factura_norm(f.get('numero_alt'))) for f in fs)), None)
    return 'No está en tu libro' if not otro else 'En tu libro está en %s' % texto_mes(otro)


def _controles(nif, mes, x, por, cods, sii, dir_cons):
    """Lo que se comprueba de una sociedad: [{'clase', 'titulo', 'detalle', 'facturas' (las que lo explican), 'va'}]."""
    from controlsii import indice
    out, difs = [], []
    if not x['cuadra']:
        difs = diferencias(por.get((nif, mes)) or [], cods, indice.facturas_del_mes(dir_cons, nif, mes))
    for lib, c in x['comprobacion'].items():
        que = LIBROS[lib]
        if c['ok']:
            sobra = max(abs(c['dif_base']), abs(c['dif_cuota']))
            out.append({'clase': 'p-ok', 'titulo': '%s: el libro cuadra con el SII' % que, 'facturas': [], 'va': '',
                        'detalle': 'No hay ninguna' if not c['facturas'] else '%s y %s de base%s' % (
                            _cuantas(c['facturas']), _eur(c['base']), ', con %s de redondeo' % _eur(sobra) if sobra > TOL else '')})
            continue
        suyas = []
        for y in (y for y in difs if y['libro'] == lib):
            suyas.append({'num': y['num'], 'nombre': y['nombre'], 'fecha': y['fecha'], 'base': y['base'] if y['base'] is not None else y['base_sii'],
                          'detalle': _otro_mes(y, nif, mes, por, sii) if y['que'] != 'distinta' else
                          'En el libro, %s y %s de IVA; en el SII, %s y %s' % tuple(_eur(y[k]) for k in ('base', 'cuota', 'base_sii', 'cuota_sii'))})
        texto = next(t for t in _no_cuadra(x).split('. ') if t.startswith(que))
        out.append({'clase': 'p-mal', 'titulo': '%s: el libro no cuadra con el SII' % que, 'detalle': _mayuscula(texto.split(': ', 1)[1]),
                    'facturas': suyas, 'va': ''})
    porque = {'devengado': 'Alguna compra a la UE o con inversión del sujeto pasivo va como si llevara IVA, o alguna venta, a ninguna casilla: '
                           'míralo en «Equivalencias»',
              'deducible': 'El IVA que no se puede deducir va a «ninguna casilla» en «Equivalencias», y la prorrata, en un ajuste'}
    for k, libros in _TOTALES.items():
        t, xs = x['totales'][k], [x['comprobacion'][lib] for lib in libros]
        if all(c['ok'] for c in xs) and any(c['facturas'] for c in xs):
            out.append({'clase': 'p-ok' if t['ok'] else 'p-mal', 'facturas': [], 'va': '', 'titulo': 'El IVA %s %s con el del SII' % (
                k, 'coincide' if t['ok'] else 'no coincide'), 'detalle': _eur(t['libro']) if t['ok'] else 'Son %s en el libro y %s en el SII. %s' % (
                _eur(t['libro']), _eur(t['sii']), porque[k])})
    n = len({p['clave'] for f in por.get((nif, mes)) or [] for p in f['partes']})
    k = len(x['sin_confirmar'])
    suyos = {p for c in x['sin_confirmar'] or {p['clave'] for f in por.get((nif, mes)) or [] for p in f['partes']} for p in cods[c]['en']}
    out.append({'clase': 'p-aviso' if k else 'p-ok', 'facturas': [], 'va': 'equivalencias', 'detalle': 'Ver a qué casillas va cada código',
                'programa': suyos.pop() if len(suyos) == 1 else '', 'que': 'codigos',
                'titulo': ('Un código de IVA por confirmar' if k == 1 else '%d códigos de IVA por confirmar' % k) if k else
                'Todos los códigos de IVA están confirmados' if n else 'No hay ningún código de IVA'})
    return out


def ficha(cfg, dir_cons, nif, mes):
    """La pantalla «Casillas de una sociedad»."""
    from controlsii import indice
    d, por, ms, sii, cods, g = _datos(cfg, dir_cons)
    s = next((s for s in cfg['sociedades'] if s['nif'] == nif), None)
    if s is None or mes not in ms:
        raise ValueError('No hay datos de esa sociedad en ese mes.')
    x, modelo, aj = _una(nif, mes, por, cods, indice.sumas_del_mes(dir_cons, mes), g), modelo_de(g, nif), ajustes_de(g, nif, mes)
    nombres = ajustables(modelo, mes)
    return {'nif': nif, 'nombre': s['nombre'], 'mes': mes, 'texto_mes': texto_mes(mes), 'modelo': modelo, 'estado': x['estado'],
            'tablas': _tablas(x, aj, modelo), 'devengado': x['devengado'], 'deducible': x['deducible'], 'resultado': _resultado(x['casillas'], modelo),
            'controles': _controles(nif, mes, x, por, cods, sii, dir_cons),
            'ajustes': [dict(a, nombre=nombres[a['casilla']], importe=Decimal(a['importe']) / 100) for a in aj],
            'ajustables': [[n, t] for n, t in nombres.items()]}


def facturas_de(cfg, dir_cons, nif, mes, claves):
    """Las facturas de una fila de la ficha, o de varias, con lo que pone cada una en ella."""
    d, por, _, _, cods, g = _datos(cfg, dir_cons)
    claves = {claves} if isinstance(claves, str) else set(claves or ())
    return [dict({k: d['facturas'][i][k] for k in ('numero', 'nombre', 'nif', 'fecha')}, base=b, cuota=_cent(c),
                 codigo=', '.join(OrderedDict.fromkeys(cods[p['clave']]['codigo'] for p in d['facturas'][i]['partes'])))
            for x in del_mes(nif, mes, por, cods, g)['filas'] if x['clave'] in claves for i, (b, c) in x['ids'].items()]


def _corchetes(*casillas):
    return ' '.join('[%d]' % c for c in casillas if c)


def casillas_de(modelo, libro, concepto, tipos=()):
    """A qué casillas de un modelo va un concepto, escrito: «[23] [24] y [45] [46]». tipos: los de las líneas del código."""
    M = CASILLAS[modelo]
    if libro == 'E':
        if concepto == 'general':
            return ', '.join(_corchetes(M['general'][t][0], M['general'][t][2]) if t in M['general'] else _corchetes(M['otros'][0][0], M['otros'][0][2])
                             for t in sorted(tipos, reverse=True)) or 'según su tipo de IVA'
        return _corchetes(M['info'][concepto]) if concepto in M['info'] else ''
    if concepto in ('nada', 'sii'):
        return ''
    ded = concepto if concepto.startswith('ue') else concepto.replace('isp_inv', 'inversion').replace('isp', 'interior')
    dev = 'ue_dev' if concepto.startswith('ue') else 'isp_dev'
    return (_corchetes(*M[dev]) + ' y ' if CONCEPTOS['R'][concepto][1] else '') + _corchetes(*M[ded])


def modelos_de(cfg, g, nifs):
    """Qué modelos presentan unas sociedades: ['322'], ['303'] o los dos. Si tienes varias y aún no se ha dicho si hay un grupo de IVA, no se sabe: []."""
    return [] if g['grupo'] is None and len(cfg.get('sociedades') or []) > 1 else [m for m in ('322', '303') if m in {modelo_de(g, n) for n in nifs}]


def en_cada_modelo(modelos, escribe):
    """Unas casillas, escritas con las de cada modelo que se presenta: «[45] [46]» o, si son los dos, «322: [45] [46] · 303: [28] [29]»."""
    xs = [(m, escribe(m)) for m in modelos]
    return ' · '.join('%s: %s' % x for x in xs if x[1]) if len(xs) > 1 else xs[0][1] if xs else ''


def opciones(ms):
    """A qué puede ir un código de cada libro: [{'clave' (el concepto), 'texto', 'casillas', 'autoliquida'}]. ms: los modelos que se presentan (modelos_de)."""
    return {lb: [{'clave': c, 'texto': t, 'casillas': en_cada_modelo(ms, lambda m, lb=lb, c=c: casillas_de(m, lb, c)), 'autoliquida': a} for c, (t, a) in cs.items()]
            for lb, cs in CONCEPTOS.items()}


def casillas_de_los_abonos(ms):
    """A dónde van los abonos: [los de ventas, los de compras]."""
    return [en_cada_modelo(ms, lambda m, k=k: _corchetes(*CASILLAS[m][k])) for k in ('modificacion', 'rectificacion')]


def lista_reparto(cfg, dir_cons, programa=None, modelos=None):
    """Los códigos de un programa contable (o de todos): a dónde va cada uno, lo que se propone y lo que está confirmado. modelos: de cuáles se dicen las
    casillas (si no, de los que presentan las sociedades que usan cada código)."""
    d, _, _, _, cods, g = _datos(cfg, dir_cons)
    filas = [{'clave': k, 'libro': x['libro'], 'codigo': x['codigo'], 'facturas': x['en'][programa] if programa else len(x['ids']), 'base': x['base'], 'cuota': x['cuota'],
              'concepto': x['concepto'], 'propuesto': x['propuesto'], 'tipo': x['tipo'], 'confirmado': x['confirmado'], 'motivo': x['motivo'],
              'texto': CONCEPTOS[x['libro']][x['concepto']][0],
              'casillas': en_cada_modelo(modelos_de(cfg, g, x['sociedades']) if modelos is None else modelos,
                                         lambda m, x=x: casillas_de(m, x['libro'], x['concepto'], x['tipos'])),
              'autoliquida': CONCEPTOS[x['libro']][x['concepto']][1]} for k, x in cods.items() if not programa or x['en'][programa]]
    filas.sort(key=lambda x: (x['libro'], -x['facturas'], x['codigo']))
    return {'filas': filas, 'sin_codigos': bool(filas) and all(x['clave'].endswith('|' + TODOS) for x in filas)}


# ------------------------------------------------------------------ el Excel de una sociedad
def escribir_excel(cfg, dir_cons, nif, mes):
    """Las casillas de una sociedad, con fórmulas que suman la hoja «Apuntes»: cada línea del libro y a qué casillas va. Devuelve la
    ruta."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Side

    from controlsii import informe as INF
    f = ficha(cfg, dir_cons, nif, mes)
    d, por, _, _, cods, g = _datos(cfg, dir_cons)
    modelo = f['modelo']
    filas = OrderedDict((x['clave'], x) for x in del_mes(nif, mes, por, cods, g)['filas'])
    partes = dict(PARTES)
    apuntes = [[partes[x['parte']], x['texto'], x['casillas'][0], x['casillas'][1],
                'Venta' if d['facturas'][i]['libro'] == 'E' else 'Compra', d['facturas'][i]['numero'], d['facturas'][i]['fecha'],
                d['facturas'][i]['nombre'], d['facturas'][i]['nif'], ', '.join(OrderedDict.fromkeys(cods[p['clave']]['codigo'] for p in d['facturas'][i]['partes'])),
                float(b), float(c)] for x in filas.values() for i, (b, c) in x['ids'].items()]
    wb = Workbook()
    ws = wb.active
    ws.title = 'Casillas'
    for c, a in zip('BCDEF', (58, 16, 10, 18, 18)):
        ws.column_dimensions[c].width = a
    INF._impresion(ws, 6, INF.FILA_CAB)
    INF._titulo(ws, 'Modelo %s de %s' % (modelo, f['texto_mes']), '%s (%s)' % (f['nombre'], nif),
                'Importes en euros, calculados con el libro de IVA')
    der, regla = Alignment(horizontal='right'), Border(top=INF.REGLA)
    cab = [INF._estilo(ws, INF._f(bold=True, color=INF.NAVY), INF.BANDA, Border(bottom=INF.REGLA), der if j > 1 else None) for j in range(5)]
    ws.append([None] + [INF._celda(ws, t, cab[j]) for j, t in enumerate(('Concepto', 'Casillas', 'Facturas', 'Base', 'Cuota'))])
    texto, num, eur = INF._estilo(ws, INF._f()), INF._estilo(ws, INF._f(), alignment=der, number_format=INF.FMT_NUM), INF._estilo(
        ws, INF._f(), alignment=der, number_format=INF.FMT_EUR)
    grupo = INF._estilo(ws, INF._f(bold=True, color=INF.NAVY))
    tot, tot_eur = INF._estilo(ws, INF._f(bold=True), border=regla), INF._estilo(ws, INF._f(bold=True), border=regla, alignment=der, number_format=INF.FMT_EUR)
    ult = INF.FILA_CAB + max(1, len(apuntes))
    rango = lambda col: 'Apuntes!$%s$%d:$%s$%d' % (col, INF.FILA_CAB + 1, col, ult)  # noqa: E731
    fila = lambda: ws._current_row + 1  # la siguiente: max_row no cuenta las que se dejan en blanco  # noqa: E731
    suma = lambda col, parte, r: INF.Formula('=ROUND(SUMIFS(%s,%s,"%s",%s,$B%d),2)' % (rango(col), rango('B'), partes[parte], rango('C'), r))  # noqa: E731
    totales = {}
    for parte, titulo in PARTES:
        xs = f['tablas'][parte]
        if not xs and parte == 'info':
            continue
        ws.append([None, INF._celda(ws, titulo, grupo)])
        r0 = fila()
        for x in xs:
            r = fila()  # los ajustes a mano no salen de los apuntes: su importe, tal cual
            base, cuota = ((None if x[k] is None else suma(col, parte, r) if x['clave'] else float(x[k])) for k, col in (('base', 'L'), ('cuota', 'M')))
            ws.append([None, INF._celda(ws, x['texto'], texto), INF._celda(ws, _corchetes(*x['casillas']), texto),
                       INF._celda(ws, x['facturas'], num), INF._celda(ws, base, eur), INF._celda(ws, cuota, eur)])
        if parte != 'info':
            r = fila()
            valor = INF.Formula('=ROUND(SUM(F%d:F%d),2)' % (r0, r - 1)) if xs else 0
            ws.append([None, INF._celda(ws, 'Total ' + titulo.split(' ')[1], tot), INF._celda(ws, _corchetes(CASILLAS[modelo]['devengado' if parte == 'dev' else 'deducible']), tot),
                       INF._celda(ws, None, tot), INF._celda(ws, None, tot), INF._celda(ws, valor, tot_eur)])
            totales[parte] = 'F%d' % r
        ws.append([])
    ws.append([None, INF._celda(ws, 'Resultado', grupo)])
    donde = {}
    fin = Border(top=INF.REGLA, bottom=Side(style='double', color=INF.NAVY))
    for x in f['resultado']:
        r, n = fila(), x['casilla']
        formula = x['formula'] and '=ROUND(%s,2)' % re.sub(r'\{(\w+)\}', lambda m: totales.get(m.group(1)) or donde.get(m.group(1), '0'), x['formula'])
        a, b = (INF._estilo(ws, INF._f(bold=True, color=INF.NAVY), INF.ARENA, fin),
                INF._estilo(ws, INF._f(bold=True, color=INF.NAVY), INF.ARENA, fin, der, INF.FMT_EUR)) if x['final'] else (texto, eur)
        ws.append([None, INF._celda(ws, x['texto'], a), INF._celda(ws, _corchetes(n), a), INF._celda(ws, None, a), INF._celda(ws, None, a),
                   INF._celda(ws, INF.Formula(formula) if formula else float(x['importe']), b)])
        donde[str(n)] = 'F%d' % r
    cab = ['Parte', 'Concepto', 'Casilla de la base', 'Casilla de la cuota', 'Libro', 'Factura', 'Fecha', 'Cliente o proveedor', 'NIF', 'Código de IVA', 'Base', 'Cuota']
    INF._hoja(wb, 'Apuntes', cab, apuntes, [20, 44, 11, 11, 9, 22, 12, 38, 16, 26, 16, 16],
              {2: '0', 3: '0', 6: INF.FMT_FECHA, 10: INF.FMT_EUR, 11: INF.FMT_EUR}, nota='%s · %s' % (f['nombre'], f['texto_mes']),
              unidades='Cada factura del libro y a qué casillas va: lo que suma la hoja «%s»' % ws.title, rotulo='De qué facturas sale cada casilla')
    carpeta = (cfg.get('rutas') or {}).get('informes') or os.path.join(cfg['carpeta_datos'], C.SUB_INFORMES)
    ruta = os.path.join(carpeta, 'IVA de %s' % mes.replace('/', '-'), '%s %s.xlsx' % (
        modelo, C.para_fichero('%s - %s' % (mes.replace('/', '-'), f['nombre']))[:90].strip(' -.')))
    return INF.guardar_libro(wb, ruta, otro_nombre=lambda r: '%s (otra copia)%s' % os.path.splitext(r))
