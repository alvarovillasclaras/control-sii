"""El 322 de una sociedad con la forma del modelo, para leerlo de un vistazo: sus páginas, sus apartados y cada importe detrás del número de su
casilla, con lo calculado y lo presentado.

Es una vista, no el documento oficial. El orden y los números son los del formulario de la AEAT de 2026 y de 2027 (los tests los comparan con
modelos.PAGINAS); los textos, más cortos.
"""
from controlsii import iva as V
from controlsii import presentar as P

# (título, página, renglones). Cada renglón: (texto, casilla de la base, la del tipo, la de la cuota). Sin texto, sigue el del anterior
APARTADOS = (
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
    ('Operaciones del año', 3, (
        ('Régimen general', None, None, 80), ('Criterio de caja', None, None, 81), ('Entregas intracomunitarias', None, None, 93), ('Exportaciones y otras exentas con deducción', None, None, 94),
        ('Exentas sin derecho a deducción', None, None, 83), ('No sujetas por reglas de localización', None, None, 84), ('Con inversión del sujeto pasivo', None, None, 125),
        ('No sujetas, en ventanilla única', None, None, 126), ('Sujetas, en ventanilla única', None, None, 127), ('Intragrupo, por los arts. 78 y 79', None, None, 128),
        ('Régimen simplificado', None, None, 86), ('Agricultura, ganadería y pesca', None, None, 95), ('Con recargo de equivalencia', None, None, 96),
        ('Bienes usados', None, None, 97), ('Agencias de viajes', None, None, 98), ('Inmuebles y financieras no habituales, que restan', None, None, 79),
        ('Bienes de inversión, que restan', None, None, 99), ('Volumen de operaciones', None, None, 88))))
TOTALES = {38, 62, 68, 70, 88}
# las que casi nadie rellena: en la pantalla salen si llevan algo o si se piden todas
RARAS = {159, 171, 1, 162, 4, 7, 10, 165, 153, 156, 168, 27, 30, 33, 36, 39, 41, 43, 60, 61, 76, 67, 69, 112, 74, 81, 83, 128, 86, 95, 96, 97, 98, 79}


_CON_TIPO = {fila[0]: i for i, (_, filas) in enumerate(P._POR_TIPO) for fila in filas}  # la casilla de la base -> ventas o recargo


def _celdas(renglon, c, p, distintas):
    """{'base' | 'tipo' | 'cuota': {'n', 'calculado', 'presentado', 'otro_c', 'otro_p'}} de un renglón. «otro_c» es lo presentado, si no es lo mismo, para
    verlo junto a lo calculado; «otro_p», lo calculado, junto a lo presentado."""
    out, (_, b, t, q) = {}, renglon
    for que, n in (('base', b), ('tipo', t), ('cuota', q)):
        if n is None:
            continue
        x = {'n': n, 'calculado': c.get(n), 'presentado': None if p is None else p.get(n), 'otro_c': None, 'otro_p': None}
        if p is not None and que != 'tipo':
            a, d = c.get(n) or P.CERO, p.get(n) or P.CERO
            if b in _CON_TIPO:
                x['otro_c'] = distintas.get((_CON_TIPO[b], _su_tipo(b, renglon, c, p), que), (None, None))[1]
                x['otro_p'] = distintas.get((_CON_TIPO[b], _su_tipo(b, renglon, p, c), que), (None, None))[0]
            elif a != d and n not in (64, 69) and not (n == 70 and p.get(69)):  # en una complementaria, la [70] es solo lo que faltaba
                x['otro_c'], x['otro_p'] = d, a
        out[que] = x
    return out


def _su_tipo(b, renglon, uno, otro):
    """Con qué tipo de IVA se compara un renglón de los que lo llevan escrito al lado: en cuál va cada tipo no importa. Si va vacío, con el que
    tenga ahí el otro y a este le falte del todo."""
    def tipo(x, fila):
        return (x.get(fila[1]) or P.CERO) if x.get(fila[0]) or x.get(fila[2]) else None
    mio, suyo = tipo(uno, renglon[1:]), tipo(otro, renglon[1:])
    return mio if mio is not None or suyo in {tipo(uno, fila) for fila in P._POR_TIPO[_CON_TIPO[b]][1]} else suyo


def _por_tipo(c, p):
    """{(ventas o recargo, tipo, 'base' | 'cuota'): (calculado, presentado)} de lo que no coincide en las filas con el tipo al lado."""
    a, b = P._por_lo_que_son(c), P._por_lo_que_son(p)
    return {(k[0][1], -k[0][2], ('base', 'cuota')[k[0][3]]): (a.get(k, P.CERO), b.get(k, P.CERO)) for k in {*a, *b} if k[0][0] == 0 and a.get(k, P.CERO) != b.get(k, P.CERO)}


def hoja(calculadas, presentadas, filas=(), ajustes=(), diciembre=False):
    """[{'titulo', 'pagina', 'renglones': [{'texto', 'celdas', 'claves' y 'facturas' (de qué sale), 'ajustes', 'total', 'rara'}]}]. filas: las de iva.calcular.
    presentadas: None si no se ha leído su PDF."""
    distintas, out = {} if presentadas is None else _por_tipo(calculadas, presentadas), []
    for titulo, pagina, renglones in APARTADOS:
        if pagina == 3 and not diciembre:
            continue
        xs = []
        for r in renglones:
            suyas = {n for n in r[1:] if n}
            de = [x for x in filas if suyas & {n for n in x['casillas'] if n}]
            xs.append({'texto': r[0], 'celdas': _celdas(r, calculadas, presentadas, distintas), 'claves': [x['clave'] for x in de], 'facturas': len({i for x in de for i in x['ids']}),
                       'ajustes': [a['motivo'] for a in ajustes if a['casilla'] in suyas], 'total': bool(TOTALES & suyas), 'rara': bool(RARAS & suyas)})
        out.append({'titulo': titulo, 'pagina': pagina, 'renglones': xs})
    return out


def ficha(cfg, dir_cons, nif, mes):
    """La pantalla de una sociedad: lo de iva.ficha y, si está en el grupo, su 322 con la forma del modelo, y si es lo que se presentó."""
    f = V.ficha(cfg, dir_cons, nif, mes)
    if not f['grupo']:
        return f
    m = P.Mes(cfg, dir_cons, mes)
    x, p = m.x[nif], m.presentado(nif)
    c, dec = {**m.casillas(nif), **(m.anual(nif) if m.diciembre else {})}, P._casillas(p)
    actividad = m.datos['actividad'].get(nif) or ['', '']
    return dict(f, hoja=hoja(c, dec, x['filas'], V.ajustes_de(m.g, nif, mes), m.diciembre), visto=P._visto(p), comparacion=None if dec is None else P.comparar(c, dec),
                modelo={'ejercicio': mes[:4], 'periodo': mes[5:7], 'numero': m.datos['numero'], 'dominante': nif == m.nifs[0], 'resultado': c.get(68, P.CERO),
                        'presentado': None if dec is None else dec.get(68, P.CERO), 'actividad': actividad if m.diciembre else None})
