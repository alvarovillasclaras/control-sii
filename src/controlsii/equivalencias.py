"""Las equivalencias: cómo llama cada programa contable a cada cosa y qué es para Control SII y para los modelos de IVA.

- **De cada formato** (los ficheros con los mismos títulos, libros.Formato) se guarda en su perfil qué es cada columna, cuál lleva el
  código de IVA, cuál marca las facturas que no se envían al SII, qué documentos son ventas, compras o abonos y de qué sociedad es cada
  nombre. Lo usan la comparación y el IVA.
- **De cada programa** se guarda a qué concepto va cada código de IVA (iva.py). Un programa son los formatos que van juntos: el libro de
  ventas y el de compras, o el de antes y el de ahora con una columna más (agrupar). Así, si dos programas usan el mismo código para cosas
  distintas, cada uno tiene la suya.

Todo viene propuesto y aquí solo se corrige. La pantalla es una ficha por programa (pantalla).
"""
from collections import Counter, OrderedDict

from controlsii import libros as L

# por qué títulos de columna se reconoce a cada programa: basta con que estén todos los de una de sus listas
MARCAS = [(programa, [{L.norm_cab(t) for t in lista} for lista in listas]) for programa, listas in [
    ('NetSuite', [('Subsidiaria', 'Tipo Transacción'), ('Transaction Type', 'Entity Tax Reg. Number')]),
    ('SAP', [('Posting Date', 'Tax Base Amount')]),
    ('Business Central', [('External Document No.',), ('Nº documento externo',)]),
    ('Odoo', [('Cobro (Operación Criterio de Caja) Fecha',), ('Pago (Operación Criterio de Caja) Fecha',)]),
    ('Sage 50', [('ASIENTO', 'B.REC.'), ('Asiento', 'Base rec.'), ('Factura sustitutiva', 'Clave Operación')]),
    ('Sage 200', [('SuFactura',)]),
    ('a3ASESOR', [('NºOrden', 'N.Referencia'), ('NºOrd', 'NºFact.')]),
    ('Holded', [('Contacto', 'Rec. de eq.')]),
    ('ContaSol', [('Libro de IVA', 'Base 1')]),
    ('Formato de la AEAT', [('Identificación de la Factura Número',), ('Identificación Factura del Expedidor (Serie-Número)',)])]]
DOCUMENTOS = OrderedDict([('E', 'Venta'), ('E-', 'Abono a un cliente'), ('R', 'Compra'), ('R-', 'Abono de un proveedor'),
                          ('-', 'No es una factura: no se lee')])
TEXTOS = {'libro': 'Tipo de documento: venta, compra o abono', 'sociedad': 'Sociedad, si el fichero trae varias'}  # más claro que en CAMPOS
VACIO = '(vacío)'  # las líneas que no dicen qué documento son
MAX_NOMBRE = 60


def marca(titulos):
    """El programa contable que exporta un fichero con esos títulos de columna, o '' si no se le reconoce."""
    hay = {L.norm_cab(t) for t in titulos}
    return next((m for m, listas in MARCAS if any(hay >= x for x in listas)), '')


# ------------------------------------------------------------------ lo que se sabe de cada fichero
def _texto(v):
    if hasattr(v, 'strftime'):
        return v.strftime('%d/%m/%Y')
    if isinstance(v, float) and not v.is_integer():
        return ('%.2f' % v).replace('.', ',')
    return L._texto(v)[:40]


def _valores(fmt, campo):
    """Cuántas líneas hay con cada valor de una columna: {valor: líneas}. Solo las que se leen: ni los títulos repetidos en cada página ni
    las filas de grupo. Las que dejan en blanco el tipo de documento van como VACIO: si no, se quedarían fuera sin decirlo."""
    if campo not in fmt.columnas:
        return Counter()
    valores = Counter('' if datos[campo] is None else str(datos[campo]).strip() for *_, datos in L.lineas_de(fmt)[0])
    en_blanco = valores.pop('', 0)
    return valores + Counter({VACIO: en_blanco} if campo == 'libro' else {})


def _dice(v):
    return '' if v == VACIO else v


def describir(fmt, libro, nombre, nif=''):
    """Lo que hace falta de un fichero para la pantalla, sin quedarse con sus filas. nombre: con el que se enseña; nif: el de la sociedad en
    cuya carpeta está, si está en alguna. «conocido»: ya se sabe qué es cada columna."""
    muestra, de = fmt.filas[:400], fmt.soc_por_valor or {}
    return {'firma': fmt.firma, 'fichero': nombre, 'ruta': fmt.ruta, 'hoja': fmt.hoja, 'nif': nif, 'libro': libro,
            'conocido': fmt.conocido and not fmt.faltan(),
            'titulos': list(fmt.cabecera), 'columnas': dict(fmt.columnas), 'codigo': L.columna_codigo(fmt), 'excluida': L.columna_excluida(fmt),
            'ejemplos': [next((_texto(f[i]) for f in muestra if i < len(f) and f[i] not in (None, '')), '') for i in range(len(fmt.cabecera))],
            'documentos': {v: (n, L.libro_de_valor(fmt, _dice(v)), L.es_abono(fmt, _dice(v))) for v, n in _valores(fmt, 'libro').items()},
            'sociedades': {v: (n, de.get(v)) for v, n in _valores(fmt, 'sociedad').items()}}


def _clave(x):
    """Con qué se reconoce un fichero al volver de la ventana."""
    return x['fichero'] + '|' + x['nif']


# ------------------------------------------------------------------ los programas
def agrupar(formatos, guardados):
    """Qué formatos son de un mismo programa contable: {id: {'nombre' (si la persona se lo ha puesto), 'marca', 'formatos', 'sociedades'}}.
    Van juntos los de un mismo fichero (cada libro en su hoja) y los que usa una misma sociedad, salvo que se reconozcan como de programas
    distintos. El id es la firma de su primer formato. guardados: los que ya están en iva.json, que mandan."""
    por = OrderedDict()
    for x in formatos:
        y = por.setdefault(x['firma'], {'marca': marca(x['titulos']), 'nifs': set(), 'rutas': set()})
        y['nifs'] |= {x['nif']} - {''} or {n for _, n in x['sociedades'].values() if n and n != '-'}
        y['rutas'].add(x['ruta'])
    progs = OrderedDict((k, {'nombre': str(p.get('nombre') or ''), 'marca': str(p.get('marca') or ''), 'formatos': list(p.get('formatos') or ()),
                             'sociedades': set(p.get('sociedades') or ()), 'rutas': set()}) for k, p in guardados.items())
    de = {f: k for k, p in progs.items() for f in p['formatos']}
    for firma, y in sorted(por.items(), key=lambda z: (z[0] not in de, -len(z[1]['nifs']))):  # primero los ya guardados y los de más sociedades
        k = de.get(firma) or next((k for k, p in progs.items() if y['rutas'] & p['rutas'] or y['nifs'] & p['sociedades'] and (
            not y['marca'] or p['marca'] in ('', y['marca']))), firma)
        p = progs.setdefault(k, {'nombre': '', 'marca': '', 'formatos': [], 'sociedades': set(), 'rutas': set()})
        p['formatos'] += [firma] if firma not in p['formatos'] else []
        p['marca'] = p['marca'] or y['marca']
        p['sociedades'] |= y['nifs']
        p['rutas'] |= y['rutas']
    return progs


def de_cada_formato(progs):
    """{firma del formato: id de su programa}."""
    return {f: k for k, p in progs.items() for f in p['formatos']}


def para_guardar(progs):
    return {k: {'nombre': p['nombre'], 'marca': p['marca'], 'formatos': list(p['formatos']), 'sociedades': sorted(p['sociedades'])}
            for k, p in progs.items()}


def nombres(progs, sociedades):
    """Cómo se enseña cada programa: el nombre que le haya puesto la persona, el del programa si se le reconoce o el de su sociedad."""
    out, vistos = {}, Counter()
    for k, p in progs.items():
        de = [s['nombre'] for s in sociedades if s['nif'] in p['sociedades']]
        out[k] = p['nombre'] or p['marca'] or ('Programa de ' + de[0] if len(de) == 1 else 'Programa contable')
        vistos[out[k]] += 1
        if vistos[out[k]] > 1 and not p['nombre']:  # dos del mismo programa, cada uno con sus códigos
            out[k] += ' · ' + de[0] if de and de[0] not in out[k] else ' %d' % vistos[out[k]]
    return out


def por_decir(formatos):
    """Lo que no se lee hasta que la persona lo diga: {'columnas': [ficheros], 'libros': [ficheros], 'documentos': [valores], 'sociedades':
    [valores]}. De los formatos nuevos, solo las columnas: lo demás depende de ellas."""
    out = {'columnas': [], 'libros': [], 'documentos': [], 'sociedades': []}
    for x in formatos:
        if not x['conocido']:
            out['columnas'].append(x['fichero'])
            continue
        if x['libro'] is None:
            out['libros'].append(x['fichero'])
        out['documentos'] += [v for v, (_, lb, _) in x['documentos'].items() if lb is None and v not in out['documentos']]
        out['sociedades'] += [v for v, (_, nif) in x['sociedades'].items() if nif is None and v not in out['sociedades']]
    return out


# ------------------------------------------------------------------ la pantalla
def _rotulos(x):
    """El título de cada columna, con su letra si no tiene o si hay varias iguales."""
    from openpyxl.utils import get_column_letter
    cuantas = Counter(L.norm_txt(t) for t in x['titulos'])
    return [' '.join(t.split()) + ' (columna %s)' % get_column_letter(i + 1) if t and cuantas[L.norm_txt(t)] > 1 else ' '.join(t.split())
            or 'Columna %s, sin título' % get_column_letter(i + 1) for i, t in enumerate(x['titulos'])]


def _de_muestra(xs):
    """Con qué fichero se enseña un formato: el último, que suele ser el más nuevo. Si solo algunos traen la columna de las que no se envían
    al SII (la única que puede faltar en un mismo formato), con el último de esos."""
    return next((x for x in reversed(xs) if x['excluida'] is not None), xs[-1])


def _campos(x):
    """[{'clave', 'texto', 'obligatorio', 'columnas': [índices]}] de un formato, con la del código de IVA junto a la del tipo y, al final, la
    que marca las que no se envían al SII."""
    out, propia = [], lambda clave, texto, i: {'clave': clave, 'texto': texto, 'obligatorio': False, 'columnas': [] if i is None else [i]}
    for k, (texto, obligatorio, _) in L.CAMPOS.items():
        v = x['columnas'].get(k)
        out.append({'clave': k, 'texto': TEXTOS.get(k, texto), 'obligatorio': obligatorio, 'columnas': v if isinstance(v, list) else [] if v is None else [v]})
        if k == 'tipo':
            out.append(propia('codigo', 'Código de IVA del programa', x['codigo']))
    return out + [propia('excluida', 'Marca de las que no se envían al SII', x['excluida'])]


def _formatos(suyos):
    out = OrderedDict()
    for x in suyos:
        out.setdefault(x['firma'], []).append(x)
    return [{'firma': k, 'fichero': x['fichero'], 'ficheros': len(xs), 'nuevo': not x['conocido'], 'titulos': _rotulos(x),
             'ejemplos': x['ejemplos'], 'campos': _campos(x)} for k, xs in out.items() for x in [_de_muestra(xs)]]


def _es(lb, abono):
    return lb if lb in (None, '-') else lb + ('-' if abono else '')


def _juntos(suyos, que, campo):
    """Los valores de una columna en todos los ficheros del programa: ({valor: [líneas, lo que es]}, el título de la columna)."""
    out, titulo = OrderedDict(), ''
    for x in suyos:
        if campo in x['columnas']:
            titulo = _rotulos(x)[x['columnas'][campo]]
        for v, (n, *es) in x[que].items():
            y = out.setdefault(v, [0, None])
            y[0] += n
            y[1] = es if y[1] is None or es[0] is not None else y[1]
    return out, titulo


def pantalla(cfg, dir_cons):
    """Una ficha por programa contable: sus códigos de IVA, qué es cada columna, qué documentos son ventas, compras o abonos y de qué
    sociedad es cada nombre, con lo que falta por decir de cada cosa."""
    from controlsii import iva as V
    d, *_, g = V._datos(cfg, dir_cons)
    progs, sociedades, fichas = V.programas(d, g), cfg.get('sociedades') or [], []
    nombre = nombres(progs, sociedades)
    for k, p in progs.items():
        suyos = [x for x in d['formatos'] if x['firma'] in p['formatos']]
        if not suyos:
            continue  # uno guardado cuyos ficheros ya no están
        falta, leidos, modelos = por_decir(suyos), [x for x in suyos if x['conocido']], V.modelos_de(cfg, g, p['sociedades'])
        codigos = V.lista_reparto(cfg, dir_cons, k, modelos)
        docs, col_docs = _juntos(leidos, 'documentos', 'libro')
        socs, col_socs = _juntos(leidos, 'sociedades', 'sociedad')
        sin_columna = [x for x in leidos if 'libro' not in x['columnas']]
        fichas.append({
            'id': k, 'nombre': nombre[k], 'propio': bool(p['nombre']), 'leido': bool(leidos), 'ficheros': len(suyos), 'ultimo': suyos[-1]['fichero'],
            'sociedades': [s['nombre'] for s in sociedades if s['nif'] in p['sociedades']],
            'codigos': codigos['filas'], 'sin_codigos': codigos['sin_codigos'], 'opciones': V.opciones(modelos), 'abonos': V.casillas_de_los_abonos(modelos),
            'formatos': _formatos(suyos),
            'documentos': {'columna': col_docs, 'filas': [{'valor': v, 'lineas': n, 'es': _es(*es)} for v, (n, es) in docs.items()],
                           'distingue': any(es[1] for _, es in docs.values())},
            'libros': [{'clave': _clave(x), 'fichero': x['fichero'], 'es': x['libro'],
                        'sociedad': next((s['nombre'] for s in sociedades if s['nif'] == x['nif']), '')} for x in sin_columna],
            'nombres': {'columna': col_socs, 'filas': [{'valor': v, 'lineas': n, 'nif': es[0]} for v, (n, es) in socs.items()]},
            'faltan': {'codigos': sum(not x['confirmado'] for x in codigos['filas']), 'columnas': len({x['firma'] for x in suyos if not x['conocido']}),
                       'documentos': len(falta['documentos']) + len(falta['libros']), 'sociedades': len(falta['sociedades'])}})
    return {'programas': fichas, 'documentos': list(DOCUMENTOS.items()),
            'sociedades': [{'nif': s['nif'], 'nombre': s['nombre']} for s in sociedades], 'ilegibles': [x for x in d['nuevos'] if not x['formato']]}


# ------------------------------------------------------------------ lo que corrige la persona
def _abrir(x):
    return L.Formato(x['ruta'], x['hoja'])


def _del_programa(cfg, programa):
    """(los formatos leídos de un programa: uno por firma, el del último fichero; todos sus ficheros)."""
    from controlsii import iva as V
    d = V.leer(cfg)
    p = V.programas(d, V.guardado(cfg)).get(programa)
    suyos = [x for x in d['formatos'] if p and x['firma'] in p['formatos']]
    if not suyos:
        raise ValueError('Ese programa ya no tiene ningún libro. Vuelve a abrir «Equivalencias».')
    return list(OrderedDict((x['firma'], x) for x in suyos if x['conocido']).values()), suyos


def guardar_columnas(cfg, firma, columnas):
    """Qué columna es cada dato en los ficheros de un formato: {campo: [índices]}, vacío si no lo trae; «codigo» es la del código de IVA y
    «excluida», la que marca las que no se envían al SII. Con un formato nuevo, desde ese momento se lee solo."""
    from controlsii import iva as V
    d = V.leer(cfg)
    suyos = [x for x in d['formatos'] if x['firma'] == firma]
    if not suyos:
        raise ValueError('Ese fichero ya no está en «2. Libros contables». Vuelve a abrir «Equivalencias».')
    fmt, propias = _abrir(_de_muestra(suyos)), {'codigo': 'codigo_iva', 'excluida': 'excluida'}
    for campo, ids in columnas.items():
        ids = [int(i) for i in ids]
        if any(not 0 <= i < len(fmt.cabecera) for i in ids) or campo not in propias and campo not in L.CAMPOS:
            raise ValueError('Esa columna no está en el fichero. Vuelve a abrir «Equivalencias».')
        if campo in propias:
            setattr(fmt, propias[campo], fmt.titulo_de(ids[0]) if ids else '')
        elif ids:
            fmt.columnas[campo] = ids if campo in L.MULTIPLES else ids[0]
        else:
            fmt.columnas.pop(campo, None)
    if fmt.faltan():
        raise ValueError('Falta decir qué columna es: %s.' % ', '.join(L.CAMPOS[k][0] for k in fmt.faltan()))
    fmt.signos = {}  # dependen de qué columna es cada importe
    if not fmt.conocido:  # lo que ya se sabe del programa vale también para su formato nuevo
        prog = de_cada_formato(V.programas(d, V.guardado(cfg)))
        perfiles = L.cargar_perfiles()
        for f in [f for f, k in prog.items() if k == prog.get(firma) and f in perfiles]:
            for propio, clave in ((fmt.mapa_libro, 'valores_libro'), (fmt.abonos, 'abonos'), (fmt.mapa_sociedad, 'valores_sociedad')):
                for v, es in perfiles[f].get(clave, {}).items():
                    propio.setdefault(v, es)
    libros = {y['libro'] for y in d['formatos'] if y['firma'] == firma}
    fmt.guardar(next(iter(libros)) if 'libro' not in fmt.columnas and len(libros) == 1 else None)


def guardar_documentos(cfg, programa, valores, libros):
    """Qué es cada tipo de documento de un programa ({valor: una clave de DOCUMENTOS}) y, de los ficheros que no lo dicen en una columna, si
    son el libro de ventas ('E') o el de compras ('R'): {clave del fichero: libro}."""
    formatos, suyos = _del_programa(cfg, programa)
    mal = [v for v, es in valores.items() if es not in DOCUMENTOS]
    if mal or any(lb not in ('E', 'R') for lb in libros.values()):
        raise ValueError('Elige qué es «%s».' % (mal[0] if mal else 'cada fichero'))
    for x in formatos if valores else ():
        if 'libro' not in x['columnas']:
            continue
        fmt = _abrir(x)
        for v, es in valores.items():
            k = L.norm_txt(_dice(v))
            fmt.mapa_libro[k] = es[0]
            fmt.abonos.pop(k, None)
            if es != '-':
                fmt.abonos[k] = es.endswith('-')
        fmt.signos = {}  # dependen de qué filas son de cada libro
        fmt.guardar()
    for x in suyos:
        if _clave(x) in libros:
            L.recordar_libro(x['ruta'], libros[_clave(x)], x['hoja'])


def guardar_sociedades(cfg, programa, valores):
    """De qué sociedad es cada nombre que usa un programa: {valor: NIF, o '-' si no es de ninguna de las tuyas}."""
    nifs = {s['nif'] for s in cfg.get('sociedades') or []} | {'-'}
    mal = [v for v, nif in valores.items() if nif not in nifs]
    if mal:
        raise ValueError('Elige de qué sociedad es «%s».' % mal[0])
    for x in _del_programa(cfg, programa)[0]:
        if 'sociedad' in x['columnas']:
            fmt = _abrir(x)
            fmt.mapa_sociedad.update({L.norm_txt(v): nif for v, nif in valores.items()})
            fmt.guardar()


def renombrar(cfg, programa, nombre):
    """Le pone nombre a un programa. En blanco, vuelve al suyo."""
    from controlsii import iva as V
    g = V.guardado(cfg)
    progs = V.programas(V.leer(cfg), g)
    if programa not in progs:
        raise ValueError('Ese programa ya no tiene ningún libro. Vuelve a abrir «Equivalencias».')
    progs[programa]['nombre'] = ' '.join(str(nombre or '').split())[:MAX_NOMBRE]
    V._escribir(cfg, dict(g, programas=para_guardar(progs)))

