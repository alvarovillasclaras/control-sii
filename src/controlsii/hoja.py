"""El 322 o el 303 de una sociedad y el 353 del grupo con la forma de su modelo, para leerlos de un vistazo: sus apartados y cada importe detrás del
número de su casilla, con lo calculado y lo presentado.

Son una vista, no el documento oficial. El orden y los números son los del formulario de la AEAT de 2026 y de 2027 (los tests los comparan con
modelos.PAGINAS); los textos, más cortos.
"""
from decimal import Decimal

from controlsii import iva as V
from controlsii import presentar as P

_DEL_ANIO = (
    ('Régimen general', None, None, 80), ('Criterio de caja', None, None, 81), ('Entregas intracomunitarias', None, None, 93), ('Exportaciones y otras exentas con deducción', None, None, 94),
    ('Exentas sin derecho a deducción', None, None, 83), ('No sujetas por reglas de localización', None, None, 84), ('Con inversión del sujeto pasivo', None, None, 125),
    ('No sujetas, en ventanilla única', None, None, 126), ('Sujetas, en ventanilla única', None, None, 127), ('Intragrupo, por los arts. 78 y 79', None, None, 128),
    ('Régimen simplificado', None, None, 86), ('Agricultura, ganadería y pesca', None, None, 95), ('Con recargo de equivalencia', None, None, 96),
    ('Bienes usados', None, None, 97), ('Agencias de viajes', None, None, 98), ('Inmuebles y financieras no habituales, que restan', None, None, 79),
    ('Bienes de inversión, que restan', None, None, 99), ('Volumen de operaciones', None, None, 88))
# (título, página, renglones). Cada renglón: (texto, casilla de la base, la del tipo, la de la cuota). Sin texto, sigue el del anterior
APARTADOS = {'322': (
    ('IVA devengado', 1, (
        ('Operaciones intragrupo', 159, 160, 161), ('', 171, 172, 173), ('', 1, 2, 3), ('', 162, 163, 164), ('', 4, 5, 6), ('', 7, 8, 9),
        ('Modificación de operaciones intragrupo', 10, None, 11),
        ('Régimen general', 150, 151, 152), ('', 165, 166, 167), ('', 12, 13, 14), ('', 153, 154, 155), ('', 15, 16, 17), ('', 18, 19, 20),
        ('Adquisiciones intracomunitarias', 21, None, 22), ('Otras con inversión del sujeto pasivo', 23, None, 24), ('Modificación de bases y cuotas', 25, None, 26),
        ('Recargo de equivalencia', 156, 157, 158), ('', 168, 169, 170), ('', 27, 28, 29), ('', 30, 31, 32), ('', 33, 34, 35),
        ('Modificación del recargo de equivalencia', 36, None, 37),
        ('Total cuota devengada', None, None, 38))),
    ('IVA deducible', 1, (
        ('Operaciones intragrupo corrientes', 39, None, 40), ('Operaciones intragrupo con bienes de inversión', 41, None, 42), ('Rectificación de las intragrupo', 43, None, 44),
        ('Operaciones interiores corrientes', 45, None, 46), ('Operaciones interiores con bienes de inversión', 47, None, 48),
        ('Importaciones de bienes corrientes', 49, None, 50), ('Importaciones de bienes de inversión', 51, None, 52),
        ('Adquisiciones intracomunitarias corrientes', 53, None, 54), ('Adquisiciones intracomunitarias de bienes de inversión', 55, None, 56),
        ('Rectificación de deducciones', 57, None, 58), ('Compensaciones de agricultura, ganadería y pesca', None, None, 59),
        ('Regularización de bienes de inversión', None, None, 60), ('Regularización por la prorrata definitiva', None, None, 61),
        ('Total a deducir', None, None, 62))),
    ('Resultado', 2, (
        ('Regularización de cuotas del art. 80.Cinco.5.ª', None, None, 76), ('Diferencia (38 − 62 + 76)', None, None, 63), ('Atribuible al Estado', None, 64, 65),
        ('IVA a la importación liquidado por la Aduana', None, None, 77), ('Cuotas a compensar de antes de entrar en el grupo', None, None, 66),
        ('Regularización anual, con Haciendas forales', None, None, 67), ('Resultado (65 + 77 − 66 + 67)', None, None, 68),
        ('Ya declarado, si es una complementaria', None, None, 69), ('Pago a cuenta de carburantes', None, None, 112),
        ('Resultado de la autoliquidación', None, None, 70))),
    ('Información adicional', 2, (
        ('Entregas intracomunitarias', None, None, 71), ('Exportaciones y operaciones asimiladas', None, None, 72), ('No sujetas por reglas de localización', None, None, 120),
        ('Con inversión del sujeto pasivo', None, None, 122), ('No sujetas, en ventanilla única', None, None, 123), ('Sujetas, en ventanilla única', None, None, 124),
        ('Compras con criterio de caja', 74, None, 75))),
    ('Operaciones del año', 3, _DEL_ANIO)), '303': (
    ('IVA devengado', 1, (
        ('Régimen general', 150, 151, 152), ('', 165, 166, 167), ('', 1, 2, 3), ('', 153, 154, 155), ('', 4, 5, 6), ('', 7, 8, 9),
        ('Adquisiciones intracomunitarias', 10, None, 11), ('Otras con inversión del sujeto pasivo', 12, None, 13), ('Modificación de bases y cuotas', 14, None, 15),
        ('Recargo de equivalencia', 156, 157, 158), ('', 168, 169, 170), ('', 16, 17, 18), ('', 19, 20, 21), ('', 22, 23, 24),
        ('Modificación del recargo de equivalencia', 25, None, 26),
        ('Total cuota devengada', None, None, 27))),
    ('IVA deducible', 1, (
        ('Operaciones interiores corrientes', 28, None, 29), ('Operaciones interiores con bienes de inversión', 30, None, 31),
        ('Importaciones de bienes corrientes', 32, None, 33), ('Importaciones de bienes de inversión', 34, None, 35),
        ('Adquisiciones intracomunitarias corrientes', 36, None, 37), ('Adquisiciones intracomunitarias de bienes de inversión', 38, None, 39),
        ('Rectificación de deducciones', 40, None, 41), ('Compensaciones de agricultura, ganadería y pesca', None, None, 42),
        ('Regularización de bienes de inversión', None, None, 43), ('Regularización por la prorrata definitiva', None, None, 44),
        ('Total a deducir', None, None, 45), ('Resultado del régimen general (27 − 45)', None, None, 46))),
    ('Resultado', 3, (
        ('Regularización de cuotas del art. 80.Cinco.5.ª', None, None, 76), ('Suma de resultados (46 + 76)', None, None, 64), ('Atribuible al Estado', None, 65, 66),
        ('IVA a la importación liquidado por la Aduana', None, None, 77), ('Cuotas a compensar de meses anteriores', None, None, 110), ('Aplicadas en este mes', None, None, 78),
        ('Pendientes para después (110 − 78)', None, None, 87), ('Regularización anual, con Haciendas forales', None, None, 68),
        ('Otros ajustes, por discrepancia de criterio', None, None, 108), ('Resultado (66 + 77 − 78 + 68 + 108)', None, None, 69),
        ('Ya declarado a ingresar, si es una rectificativa', None, None, 70), ('Ya devuelto, si es una rectificativa', None, None, 109),
        ('Pago a cuenta de carburantes', None, None, 112), ('Resultado de la autoliquidación', None, None, 71))),
    ('Información adicional', 3, (
        ('Entregas intracomunitarias', None, None, 59), ('Exportaciones y operaciones asimiladas', None, None, 60), ('No sujetas por reglas de localización', None, None, 120),
        ('Con inversión del sujeto pasivo', None, None, 122), ('No sujetas, en ventanilla única', None, None, 123), ('Sujetas, en ventanilla única', None, None, 124),
        ('Ventas con criterio de caja', 62, None, 63), ('Compras con criterio de caja', 74, None, 75))),
    ('Operaciones del año', 4, _DEL_ANIO))}
TOTALES = {'322': {38, 62, 68, 70, 88}, '303': {27, 45, 69, 71, 88}}
# el 353, por el orden del modelo: (texto, casilla)
LIQUIDACION_353 = (
    ('Suma de los resultados de los 322', 1), ('Cuotas a compensar de meses anteriores', 2), ('Aplicadas en este mes', 8), ('Pendientes para los meses siguientes (02 − 08)', 9),
    ('Resultado (01 − 08)', 3), ('Ya ingresado, si es una complementaria', 4), ('Pago a cuenta de carburantes', 10), ('Resultado de la autoliquidación', 5))
RARAS_353 = {4, 9, 10}
# las que casi nadie rellena: en la pantalla salen si llevan algo o si se piden todas
_RARAS_DEL_ANIO = {81, 83, 128, 86, 95, 96, 97, 98, 79}
RARAS = {'322': {159, 171, 1, 162, 4, 7, 10, 165, 153, 156, 168, 27, 30, 33, 36, 39, 41, 43, 60, 61, 76, 67, 69, 112, 74} | _RARAS_DEL_ANIO,
         '303': {150, 165, 153, 156, 168, 16, 19, 22, 25, 43, 44, 76, 68, 108, 70, 109, 112, 62, 74} | _RARAS_DEL_ANIO}
# el 100 %, lo ya declarado y, si corrige a otra, lo que falta: no se comparan
_SIN_COMPARAR = {'322': {64, 69}, '303': {65, 70, 109}}
_LO_QUE_FALTA = {'322': (70, (69,)), '303': (71, (70, 109))}  # la casilla y las que la hacen ser solo lo que faltaba


_CON_TIPO = {m: {fila[0]: i for i, (_, filas) in enumerate(xs) for fila in filas} for m, xs in P._POR_TIPO.items()}  # la casilla de la base -> ventas o recargo


def _celdas(renglon, c, p, distintas, modelo):
    """{'base' | 'tipo' | 'cuota': {'n', 'calculado', 'presentado', 'otro_c', 'otro_p'}} de un renglón. «otro_c» es lo presentado, si no es lo mismo, para
    verlo junto a lo calculado; «otro_p», lo calculado, junto a lo presentado."""
    out, (_, b, t, q), con_tipo, (falta, si) = {}, renglon, _CON_TIPO[modelo], _LO_QUE_FALTA[modelo]
    for que, n in (('base', b), ('tipo', t), ('cuota', q)):
        if n is None:
            continue
        x = {'n': n, 'calculado': c.get(n), 'presentado': None if p is None else p.get(n), 'otro_c': None, 'otro_p': None}
        if p is not None and que != 'tipo':
            a, d = c.get(n) or P.CERO, p.get(n) or P.CERO
            if b in con_tipo:
                x['otro_c'] = distintas.get((con_tipo[b], _su_tipo(b, renglon, c, p, modelo), que), (None, None))[1]
                x['otro_p'] = distintas.get((con_tipo[b], _su_tipo(b, renglon, p, c, modelo), que), (None, None))[0]
            elif a != d and n not in _SIN_COMPARAR[modelo] and not (n == falta and any(p.get(k) for k in si)):
                x['otro_c'], x['otro_p'] = d, a
        out[que] = x
    if modelo == '303' and b in con_tipo:  # sus tipos van impresos: solo dicen algo si la fila lleva algo
        for de in ('calculado', 'presentado'):
            if not (out['base'][de] or out['cuota'][de]):
                out['tipo'][de] = None
    return out


def _su_tipo(b, renglon, uno, otro, modelo):
    """Con qué tipo de IVA se compara un renglón de los que lo llevan escrito al lado: en cuál va cada tipo no importa. Si va vacío, con el que
    tenga ahí el otro y a este le falte del todo."""
    def tipo(x, fila):
        return (x.get(fila[1]) or P.CERO) if x.get(fila[0]) or x.get(fila[2]) else None
    mio, suyo = tipo(uno, renglon[1:]), tipo(otro, renglon[1:])
    return mio if mio is not None or suyo in {tipo(uno, fila) for fila in P._POR_TIPO[modelo][_CON_TIPO[modelo][b]][1]} else suyo


def _por_tipo(c, p, modelo):
    """{(ventas o recargo, tipo, 'base' | 'cuota'): (calculado, presentado)} de lo que no coincide en las filas con el tipo al lado."""
    a, b = P._por_lo_que_son(c, modelo), P._por_lo_que_son(p, modelo)
    return {(k[0][1], -k[0][2], ('base', 'cuota')[k[0][3]]): (a.get(k, P.CERO), b.get(k, P.CERO)) for k in {*a, *b} if k[0][0] == 0 and a.get(k, P.CERO) != b.get(k, P.CERO)}


def hoja(calculadas, presentadas, filas=(), ajustes=(), diciembre=False, modelo='322'):
    """[{'titulo', 'pagina', 'renglones': [{'texto', 'celdas', 'claves' y 'facturas' (de qué sale), 'ajustes', 'total', 'rara'}]}]. filas: las de iva.calcular.
    presentadas: None si no se ha leído su PDF."""
    distintas, out = {} if presentadas is None else _por_tipo(calculadas, presentadas, modelo), []
    for titulo, pagina, renglones in APARTADOS[modelo]:
        if renglones is _DEL_ANIO and not diciembre:
            continue
        xs = []
        for r in renglones:
            suyas = {n for n in r[1:] if n}
            de = [x for x in filas if suyas & {n for n in x['casillas'] if n}]
            xs.append({'texto': r[0], 'celdas': _celdas(r, calculadas, presentadas, distintas, modelo), 'claves': [x['clave'] for x in de],
                       'facturas': len({i for x in de for i in x['ids']}), 'ajustes': [a['motivo'] for a in ajustes if a['casilla'] in suyas],
                       'total': bool(TOTALES[modelo] & suyas), 'rara': bool(RARAS[modelo] & suyas)})
        out.append({'titulo': titulo, 'pagina': pagina, 'renglones': xs})
    return out


def _dos(calculado, presentado, hay, distinto=None):
    """Un dato del 353, el que sale de los 322 y el que se presentó, con el otro al lado si no es el mismo."""
    distinto = hay and calculado != presentado if distinto is None else distinto
    return {'calculado': calculado, 'presentado': presentado, 'otro_c': presentado if distinto else None, 'otro_p': calculado if distinto else None}


def del_353(cfg, dir_cons, mes):
    """El 353 de un mes: {'entidades': [{'nif', 'nombre', 'dominante', 'del_grupo', 'resultado', 'participacion', 'justificante'}], 'liquidacion': [{'texto',
    'celda', 'total', 'rara'}], 'tipo_presentado', 'complementaria': si lo es la última que se presentó}. Lo calculado es lo que llevaría su fichero: lo de los
    322 presentados y, si falta alguno, lo del libro."""
    m = P.Mes(cfg, dir_cons, mes)
    p = m.presentado(m.nifs[0], '353')
    dec, suyos = P._casillas(p), {e['nif']: e for e in (p or {}).get('entidades') or ()}
    salen, c, _ = m.liquidar()
    salen, hay, entidades = {e['nif']: e for e in salen}, dec is not None, []
    for n in [*m.nifs, *(n for n in suyos if n not in m.nifs)]:
        a, b, su322 = salen.get(n), suyos.get(n), m.presentado(n)
        just = (a or {}).get('justificante') or None
        otro = hay and b and su322 and b['justificante'] not in (su322['justificante'], *(su322.get('otros') or ()))  # vale también el de antes de una complementaria
        entidades.append({'nif': n, 'nombre': m.nombres.get(n, n), 'dominante': n == m.nifs[0], 'del_grupo': a is not None,
                          'resultado': _dos(a and a['resultado'], Decimal(b['resultado']) / 100 if b else None, hay),
                          'participacion': None if n == m.nifs[0] else _dos(a and a['participacion'], Decimal(str(b['participacion'])) if b and b.get('participacion') else None, hay),
                          'justificante': _dos(just, b['justificante'] if b else None, hay, bool(otro))})
    liquidacion = []
    for texto, n in LIQUIDACION_353:
        x, y = c.get(n) or P.CERO, (dec or {}).get(n) or P.CERO
        compara = hay and x != y and n != 4 and not (n == 5 and (dec or {}).get(4))  # en una complementaria, la [05] es solo lo que faltaba
        liquidacion.append({'texto': texto, 'celda': dict(_dos(x, y if hay else None, hay, compara), n=n), 'total': n in (1, 5), 'rara': n in RARAS_353})
    return {'entidades': entidades, 'liquidacion': liquidacion, 'complementaria': bool((dec or {}).get(4)),
            'tipo_presentado': None if dec is None else 'D' if dec.get(7) else 'I' if m.declarado() > 0 else 'C' if m.declarado() < 0 else 'N'}


def _tipo_303(c, resultado):
    """Qué se declaró en un 303 presentado: a ingresar, a compensar, a devolver o nada."""
    return 'I' if resultado > 0 else 'N' if not resultado else 'D' if c.get(73) else 'C'


def ficha(cfg, dir_cons, nif, mes):
    """La pantalla de una sociedad: lo de iva.ficha, su 322 o su 303 con la forma del modelo, y si es lo que se presentó."""
    from controlsii import presentar303 as T
    f = V.ficha(cfg, dir_cons, nif, mes)
    modelo = f['modelo']
    m = (P if modelo == '322' else T).Mes(cfg, dir_cons, mes)
    x, p, c = m.x[nif], m.presentado(nif), m.con_el_anio(nif)
    dec, cab = P._casillas(p), {'ejercicio': mes[:4], 'periodo': mes[5:7]}
    if modelo == '322':
        actividad, sale = m.datos['actividad'].get(nif), lambda y: y.get(68, P.CERO)
        cab.update(numero=m.datos['numero'], dominante=nif == m.nifs[0])
    else:  # de una rectificativa, todo lo que sale, y no solo lo que faltaba
        actividad, sale = m.datos[nif]['actividad'], lambda y: y.get(69, P.CERO) - y.get(112, P.CERO)
        cab.update(m.datos[nif], tipo=x['tipo'], tipo_presentado=None if dec is None else _tipo_303(dec, sale(dec)))
        f['saldo'] = m.saldo(nif)
    cab.update(resultado=sale(c), presentado=None if dec is None else sale(dec), actividad=(actividad or ['', '']) if m.diciembre else None)
    return dict(f, hoja=hoja(c, dec, x['filas'], V.ajustes_de(m.g, nif, mes), m.diciembre, modelo), visto=P._visto(p), comparacion=m.comparada(nif), cabecera=cab)
