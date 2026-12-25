"""«Comparar con mi contabilidad»: lee los libros de IVA de «2. Libros contables», los cruza con el SII y hace el informe."""
import os
from collections import OrderedDict
from datetime import date

from controlsii import config as C
from controlsii import cruce as X
from controlsii import informe as INF
from controlsii import libros as L
from controlsii import revisadas as R
from controlsii import ui
from controlsii.notificar import _plural
from controlsii.sistema import abrir
from controlsii.ui import escape as _e

ETIQ_LIBRO = {'E': 'Emitidas', 'R': 'Recibidas', 'columna': 'Las dos (según una columna)'}
MAX_AVISOS = 5  # de cada libro, al decir lo que se ha leído
_ES = {'E': 'emitidas', 'R': 'recibidas', '-': 'no es una factura'}


class _Sii:
    """El SII descargado. Se lee una sola vez y cuando hace falta: para reconocer un libro o para cruzarlo."""

    def __init__(self, descargas):
        self.descargas, self._datos, self._indice = descargas, None, None

    def datos(self):
        """(emitidas, recibidas), o None si aún no se ha descargado nada."""
        if self._datos is None:
            try:
                self._datos = X.cargar_sii(self.descargas)
            except SystemExit:
                self._datos = ()
        return self._datos or None

    def indice(self):
        """Dónde está cada factura (cruce.indice_facturas)."""
        if self._indice is None:
            self._indice = X.indice_facturas(*(self.datos() or ([], [])))
        return self._indice


def _estan(n, de):
    """Cuántas de las facturas de un valor se han encontrado donde se dice."""
    return 'su única factura está' if de == 1 else 'sus %d facturas están' % de if n == de else \
        '%d de sus %d facturas están' % (n, de)


def _corregir_columnas(fmt):
    """Deja al usuario cambiar la columna de cada dato."""
    cols = fmt.cabecera
    opciones = ['(no está en el fichero)'] + ['%s   [dim]%s[/]' % (_e(str(c or '(sin título)')), _e(_muestra(fmt, i)))
                                             for i, c in enumerate(cols)]
    for campo, (etiq, oblig, _) in L.CAMPOS.items():
        actual = fmt.columnas.get(campo)
        if isinstance(actual, list):
            actual = actual[0]
        defecto = 1 if actual is None else actual + 2
        i = ui.elegir('%s%s' % (etiq, '' if oblig else ' (opcional)'), opciones, defecto)
        if i == 0:
            fmt.columnas.pop(campo, None)
        else:
            previo = fmt.columnas.get(campo)
            if isinstance(previo, list) and previo and previo[0] == i - 1:
                continue  # se deja la suma de columnas detectada
            fmt.columnas[campo] = [i - 1] if campo in L.MULTIPLES else i - 1


def _muestra(fmt, i):
    for f in fmt.filas:
        if i < len(f) and f[i] not in (None, ''):
            v = f[i]
            return v.strftime('%d/%m/%Y') if hasattr(v, 'strftime') else str(v)[:25]
    return ''


def _mostrar(fmt):
    filas = []
    for campo, (etiq, oblig, _) in L.CAMPOS.items():
        if campo not in fmt.columnas and not oblig:
            continue
        ej = ', '.join((v.strftime('%d/%m/%Y') if hasattr(v, 'strftime') else str(v))[:18] for v in fmt.ejemplo(campo))
        filas.append([etiq, _e(fmt.nombre_columnas(campo)) or '[red]no encontrada[/]', _e(ej)])
    ui.tabla(['Dato', 'Columna del fichero', 'Ejemplo'], filas)


def _preguntar_valores_libro(fmt, sii):
    """Qué es cada valor de la columna emitida/recibida. Lo que no dice el propio texto («Nota de crédito») se mira en el
    SII, donde sus facturas están en un libro o en el otro, y se confirma. Solo se pregunta lo que no se puede saber."""
    i = fmt.columnas['libro']
    segun, es = fmt.segun_el_sii('libro', sii.indice()), {}
    for v, lb in fmt.valores_libro().items():
        es[v] = lb if lb == '-' else segun.get(v, (lb,))[0]
    deducidos = [v for v, lb in es.items() if lb and not L.libro_de_texto(v)]
    if any(es.values()):
        ui.texto('Columna «%s»:' % _e(str(fmt.cabecera[i])))
        for v, lb in es.items():
            if lb:
                por = '  [dim](%s ahí en el SII)[/]' % _estan(*segun[v][1:]) if v in segun and lb != '-' else ''
                ui.info('  %s → %s%s' % (_e(v), _ES[lb], por))
    preguntar = [v for v, lb in es.items() if not lb]
    if deducidos and not ui.si_no('¿Es correcto?', True):
        preguntar = deducidos + preguntar
    for v in preguntar:
        n = sum(1 for f in fmt.filas if i < len(f) and str(f[i]).strip() == v)
        k = ui.elegir('«%s» (%d filas) es…' % (_e(v), n),
                      ['Factura emitida (venta o abono a cliente)', 'Factura recibida (compra o abono de proveedor)',
                       'No es una factura (no leer)'], 'ER-'.index(es[v] or 'E') + 1)
        es[v] = 'ER-'[k]
    fmt.mapa_libro.update({L.norm_txt(v): es[v] for v in deducidos + preguntar})
    fmt.signos = {}  # dependen de qué filas son de cada libro


def _corregir_guardado(fmt, libro, sociedades, interactivo, sii, dichos):
    """Lo que se guardó de un formato y el SII desmiente: un fichero de recibidas leído como de emitidas, la «Factura» de
    NetSuite, una sociedad dada por ajena porque en la contabilidad se llama de otra forma… Lo corrige si la persona
    quiere; sin nadie delante, solo avisa. dichos: lo ya preguntado o avisado en esta comparación.
    Devuelve (libro, avisos)."""
    nom = {s['nif']: s['nombre'] for s in sociedades}
    avisos, cambia = [], False

    def corrige(que, como, segun, donde):
        if (fmt.firma, que) in dichos:
            return False
        dichos.add((fmt.firma, que))
        txt = '«%s» se guardó %s, pero %s %s' % (que, como, _estan(*segun[1:]), donde)
        if not interactivo:
            avisos.append(txt + ': compara desde el menú para corregirlo.')
            return False
        ui.aviso(_e(txt) + '.')
        return ui.si_no('¿Lo corrijo?', True)

    por_libro = fmt.segun_el_sii('libro', sii.indice()) if fmt.mapa_libro or libro != 'columna' else {}
    for v, segun in por_libro.items():
        tiene = fmt.mapa_libro.get(L.norm_txt(v)) if v else None if fmt.libro_del_titulo() else libro
        if tiene in (None, '-', segun[0]):  # «no es una factura (no leer)» lo ha querido así
            continue
        if corrige(v or fmt.nombre_fuente, 'como %s' % _ES[tiene], segun, 'en las %s del SII' % _ES[segun[0]]):
            if v:
                fmt.mapa_libro[L.norm_txt(v)] = segun[0]
                cambia = True
            else:
                libro = segun[0]
                L.recordar_libro(fmt.ruta, libro, fmt.hoja)
    for v, segun in (fmt.segun_el_sii('sociedad', sii.indice()) if fmt.mapa_sociedad else {}).items():
        tiene = fmt.mapa_sociedad.get(L.norm_txt(v))
        if tiene in (None, segun[0]) or segun[0] not in nom:
            continue
        como = 'como de %s' % nom[tiene] if tiene in nom else 'como que no es de tus sociedades'
        if corrige(v, como, segun, 'en el SII de %s' % nom[segun[0]]):
            fmt.mapa_sociedad[L.norm_txt(v)] = segun[0]
            cambia = True
    if cambia:
        fmt.signos = {}  # dependen de qué filas son de cada libro
        fmt.guardar()
    return libro, avisos


def _confirmar_sociedades(fmt, sociedades, interactivo, sii, siempre=False):
    """Relaciona los valores de la columna «Sociedad» con las sociedades configuradas. Devuelve avisos."""
    asig = fmt.asignar_sociedades(sociedades, sii.indice)
    if not asig:
        return []
    nom = {s['nif']: s['nombre'] for s in sociedades}
    dudosos = [v for v, (d, _, _) in asig.items() if d is None]

    def cual(v, d, auto):
        if d not in nom:
            return '[dim]no es de mis sociedades[/]' if d == '-' else '[red]¿?[/]'
        return _e(nom[d]) + (' [dim](por sus facturas en el SII)[/]' if auto and L.sociedad_probable(v, sociedades) != d else '')
    if interactivo and (siempre or dudosos):
        ui.texto()
        ui.texto('Columna «%s»: ¿de qué sociedad es cada valor?' % _e(str(fmt.cabecera[fmt.columnas['sociedad']])))
        ui.tabla(['', 'En el fichero', 'Filas', 'Sociedad'],
                 [[i + 1, _e(v), n, cual(v, d, auto)] for i, (v, (d, n, auto)) in enumerate(asig.items())],
                 justificar={2: 'right'})
        valores = list(asig)
        if dudosos or not ui.si_no('¿Es correcto?', True):
            opciones = [s['nombre'] for s in sociedades] + ['No es de ninguna de mis sociedades']
            cambiar = [v for v in valores if asig[v][0] is None]
            if not dudosos or ui.si_no('¿Quieres revisar también los que ya tienen sociedad?', False):
                cambiar = valores
            for v in cambiar:
                d = asig[v][0]
                defecto = next((i + 1 for i, s in enumerate(sociedades) if s['nif'] == d), len(opciones))
                k = ui.elegir('«%s» es…' % _e(v), opciones, defecto)
                fmt.mapa_sociedad[L.norm_txt(v)] = sociedades[k]['nif'] if k < len(sociedades) else '-'
        for v, (d, _, _) in asig.items():
            fmt.mapa_sociedad.setdefault(L.norm_txt(v), d or '-')
        fmt.guardar()
        asig = fmt.asignar_sociedades(sociedades)
    sin = [(v, n) for v, (d, n, _) in asig.items() if d is None]
    return ['%d fila(s) de «%s»: no sé de qué sociedad son y no se han leído (compara desde el menú para indicarlo).'
            % (n, v) for v, n in sin]


def preparar_fichero(ruta, interactivo, sii, hoja=None, revisar=None):
    """Analiza un fichero (o una de sus hojas). revisar: conjunto con los formatos ya revisados, si hay que volver a
    preguntar por los conocidos (se añade el de este fichero). Devuelve (Formato, libro) o (None, motivo)."""
    try:
        fmt = L.Formato(ruta, hoja)
    except Exception as e:  # noqa: BLE001 - cualquier fallo al leer se cuenta al usuario
        return None, str(e)
    libro = fmt.libro_detectado(sii.indice)
    if fmt.conocido and not fmt.faltan() and libro and (revisar is None or fmt.firma in revisar):
        if libro == 'columna' and None in fmt.valores_libro().values():  # han aparecido tipos de transacción nuevos
            if interactivo:
                _preguntar_valores_libro(fmt, sii)
                fmt.guardar()
            else:  # lo que diga el SII, sin guardarlo: nadie lo ha confirmado
                fmt.mapa_libro.update({L.norm_txt(v): x[0] for v, x in fmt.segun_el_sii('libro', sii.indice()).items()
                                       if fmt.valores_libro().get(v, '-') is None})
        return fmt, libro
    if not interactivo:
        return None, 'formato nuevo: ábrelo una vez desde el menú («Comparar con mi contabilidad») para indicar sus columnas'
    ui.texto()
    ui.texto('[bold]%s[/]  ·  formato %s (títulos en la fila %d)' % (
        _e(fmt.nombre_fuente), 'guardado' if fmt.conocido else 'nuevo', fmt.fila_titulos))
    _mostrar(fmt)
    if fmt.faltan() or not ui.si_no('¿Están bien las columnas?', True):
        _corregir_columnas(fmt)
        if fmt.faltan():
            return None, 'faltan columnas obligatorias: ' + ', '.join(L.CAMPOS[k][0] for k in fmt.faltan())
    if 'libro' not in fmt.columnas:
        opciones = ['Facturas emitidas (ventas)', 'Facturas recibidas (compras)', 'Las dos: lo indica una columna']
        defecto = 2 if libro == 'R' else 1
        k = ui.elegir('¿Qué libro es?', opciones, defecto)
        if k == 2:
            cols = ['%s   [dim]%s[/]' % (c or '(sin título)', _muestra(fmt, i)) for i, c in enumerate(fmt.cabecera)]
            fmt.columnas['libro'] = ui.elegir('¿Qué columna dice si es emitida o recibida?', cols, 1)
            libro = 'columna'
        else:
            libro = 'ER'[k]
    else:
        libro = 'columna'
    if libro == 'columna':
        _preguntar_valores_libro(fmt, sii)
    fmt.guardar(libro if libro in 'ER' else None)
    if revisar is not None:
        revisar.add(fmt.firma)
    L.recordar_libro(ruta, libro, hoja)
    ui.ok('Formato guardado: la próxima vez se leerá sin preguntar.')
    return fmt, libro


def _decir_leido(nombre, libro, leido, vistos, con_sociedad):
    """Lo que se ha leído de un libro, en una línea: con los de todo un grupo, una por sociedad eran más de cien y no
    dejaban ver el resultado (el detalle de cada sociedad va en la hoja «Libros leídos» del informe). leido: [(sociedad,
    cuántas facturas, avisos)]. vistos: los avisos ya dichos, que no se repiten."""
    n = sum(k for _, k, _ in leido)
    quien = '' if not con_sociedad else ' · ' + (leido[0][0]['nombre'] if len(leido) == 1 else '%d sociedades' % len(leido))
    ui.info('%s · %s%s · %s' % (_e(nombre), libro, _e(quien), _plural(n, 'factura', 'facturas')))
    nuevos = OrderedDict()
    for soc, _, avisos in leido:
        for a in avisos:
            if a not in vistos:
                nuevos.setdefault(a, []).append(soc['nombre'])
    for a, de in list(nuevos.items())[:MAX_AVISOS]:  # si es solo de una de las sociedades del libro, de cuál
        ui.aviso('   ' + _e(de[0] + ': ' + a if len(leido) > 1 and len(de) == 1 else a))
    if len(nuevos) > MAX_AVISOS:
        ui.aviso('   Y %d avisos más de este libro: están en la hoja «Libros leídos» del informe.' % (len(nuevos) - MAX_AVISOS))
    vistos.update(nuevos)


ultimo = None  # resumen del último cruce, sin contar lo ya revisado (para el aviso de Windows)


def ejecutar(cfg, programada=False, hoy=None, revisar=False):
    """revisar: vuelve a preguntar cómo se lee cada formato, aunque ya sea conocido."""
    global ultimo
    ultimo = None
    hoy = hoy or date.today()
    interactivo = not programada
    rutas = cfg['rutas']
    if not programada:
        ui.titulo('Comparar con mi contabilidad')
    sociedades = cfg['sociedades']
    raiz_libros = rutas.get('libros_contables')
    if not raiz_libros:
        ui.error('No hay carpeta de libros contables configurada. Vuelve a configurar.')
        return 2
    ficheros, facturas, leidos = [], [], []
    for s in sociedades:
        ficheros += [(s, f) for f in L.ficheros_sociedad(os.path.join(raiz_libros, s['carpeta']))]
    ficheros += [(None, f) for f in L.ficheros_sociedad(raiz_libros)]  # ficheros de grupo, en la raíz
    if not ficheros:
        ui.aviso('No hay ningún libro de IVA en «%s».' % raiz_libros)
        ui.texto('Exporta de tu programa contable el libro de facturas emitidas y el de recibidas (Excel o CSV)')
        ui.texto('y déjalos en la carpeta de cada sociedad. Por ejemplo:')
        ui.texto('  [bold]%s[/]' % os.path.join(raiz_libros, sociedades[0]['carpeta'] if sociedades else '01. SOCIEDAD',
                                               'Emitidas 2026.xlsx'))
        if interactivo and os.path.isdir(raiz_libros) and ui.si_no('¿Abro la carpeta?', True):
            abrir(raiz_libros)
        return 0
    sii = _Sii(rutas['descargas_aeat'])
    ui.info('Leyendo las facturas descargadas de Hacienda…')
    if sii.datos() is None:
        ui.error('Aún no hay datos del SII descargados. Descarga primero de Hacienda.')
        return 2
    con_rec, vistos, confirmados, dichos = set(), set(), set(), set()
    llega, de_grupo = {}, set()  # hasta qué mes llegan los libros de cada sociedad, y los de todo el grupo ('')
    revisados = set() if revisar and interactivo else None
    # un Excel puede traer cada libro en su hoja (formato de la AEAT, Odoo, A3ERP agrupado): cada hoja se lee aparte
    ficheros = [(s, ruta, hoja) for s, ruta in ficheros for hoja in L.hojas_con_libros(ruta)]
    for s, ruta, hoja in ficheros:
        ya = len(revisados or ())
        fmt, libro = preparar_fichero(ruta, interactivo, sii, hoja, revisados)
        nombre = os.path.relpath(ruta, raiz_libros) + (' · ' + hoja if hoja else '')
        if fmt is None:
            ui.aviso('%s: no se ha leído (%s).' % (_e(nombre), _e(libro)))
            leidos.append({'nif': s['nif'] if s else '', 'fichero': nombre, 'libro': '', 'facturas': 0,
                           'formato': 'no leído', 'avisos': [libro]})
            continue
        avisos_fmt = []
        if fmt.conocido:
            libro, avisos_fmt = _corregir_guardado(fmt, libro, sociedades, interactivo, sii, dichos)
        if 'sociedad' in fmt.columnas:
            nuevo = ruta not in confirmados and not fmt.mapa_sociedad or len(revisados or ()) > ya
            avisos_fmt += _confirmar_sociedades(fmt, sociedades, interactivo, sii, siempre=nuevo)
            confirmados.add(ruta)
        for a in avisos_fmt:
            if a not in vistos:
                ui.aviso('%s: %s' % (_e(nombre), _e(a)))
                vistos.add(a)
        if s is not None:
            destino = [s]
        elif 'sociedad' in fmt.columnas:
            destino = sociedades  # fichero de grupo: cada sociedad se queda con sus filas
        elif len(sociedades) == 1:
            destino = sociedades
        else:
            msg = 'está fuera de las carpetas de las sociedades y no tiene columna de sociedad: muévelo a la de su sociedad'
            ui.aviso('%s: %s.' % (_e(nombre), msg))
            leidos.append({'nif': '', 'fichero': nombre, 'libro': '', 'facturas': 0, 'formato': 'no leído', 'avisos': [msg]})
            continue
        leido = []
        for soc in destino:
            fs, avisos = L.extraer(fmt, libro, soc)
            if s is None and len(destino) > 1 and not fs:
                continue  # en el fichero de grupo no hay filas de esta sociedad
            facturas += fs
            if any(f['libro'] == 'R' for f in fs):
                con_rec.add(soc['nif'])
            fechas = [d for d in (f['f_contab'] or f['fecha'] for f in fs) if d and d <= hoy]
            clave = soc['nif'] if s is not None else ''
            llega[clave] = max([llega.get(clave, '')] + [d.strftime('%Y/%m') for d in fechas])
            if s is None:
                de_grupo.add(soc['nif'])
            leidos.append({'nif': soc['nif'], 'fichero': nombre, 'libro': ETIQ_LIBRO[libro], 'facturas': len(fs),
                           'formato': 'conocido' if fmt.conocido else 'nuevo', 'avisos': avisos + avisos_fmt})
            avisos_fmt = []  # son del fichero: basta con decirlos una vez
            leido.append((soc, len(fs), avisos))
        if leido:
            _decir_leido(nombre, ETIQ_LIBRO[libro], leido, vistos, len(destino) > 1 or 'sociedad' in fmt.columnas)
        else:
            msg = 'no tiene ninguna factura de tus sociedades'
            ui.aviso('%s: %s.' % (_e(nombre), msg))
            leidos.append({'nif': '', 'fichero': nombre, 'libro': ETIQ_LIBRO[libro], 'facturas': 0,
                           'formato': 'conocido' if fmt.conocido else 'nuevo', 'avisos': [msg] + avisos_fmt})
    if not facturas:
        ui.aviso('No se ha leído ninguna factura.')
        return 1
    facturas, quitadas = L.quitar_autorrepercutidas(facturas)
    for nif, n in quitadas.items():
        msg = ('%d autorrepercusión(es) de compras con inversión del sujeto pasivo en el libro de emitidas: no se comparan '
               '(en el SII van solo en recibidas).' % n)
        ui.aviso('%s: %s' % (_e(next((s['nombre'] for s in sociedades if s['nif'] == nif), nif)), msg))
        for l in leidos:
            if l['nif'] == nif and l['libro'] in ('Emitidas', ETIQ_LIBRO['columna']):
                l['avisos'].append(msg)
                break

    emi, rec = sii.datos()
    desde_txt = cfg.get('desde') or C.DESDE_SII
    desde = date(int(desde_txt[:4]), int(desde_txt[5:7]), 1)
    festivos = X.festivos_nacionales(range(desde.year, hoy.year + 2))
    res, solo_sii, cobertura = X.cruzar(facturas, emi, rec, hoy, festivos, desde)
    # un fichero de todo el grupo llega al mismo mes para todas sus sociedades, aunque alguna no tenga facturas en él
    hasta = {n: max(llega.get(n, ''), llega[''] if n in de_grupo else '') for n in con_rec}
    try:
        prov = X.proveedores(sii.descargas, facturas, hoy, con_rec, {s['nif'] for s in sociedades}, hasta)
    except SystemExit:
        prov = []
    except Exception as e:  # noqa: BLE001
        ui.aviso('No se han podido revisar las facturas de proveedores: %s' % e)
        prov = []

    # un libro que casi no casa con el SII suele estar en la carpeta de otra sociedad; o se lee la columna que no es
    nom = {s['nif']: s['nombre'] for s in sociedades}
    por_fichero, raro = {}, False
    for r in res:
        if r['resultado'] == X.EXCLUIDA:
            continue  # no tiene que estar en el SII
        k = (r['nif_tit'], r['origen'].rsplit(' (fila', 1)[0])
        t = por_fichero.setdefault(k, [0, 0, 0])
        t[0] += 1
        t[1] += r['resultado'] in ('OK', 'Importe distinto')
        t[2] += r['resultado'] == 'Importe distinto'
    for (nif, fich), (n, casadas, distintas) in por_fichero.items():
        quien = nom.get(nif, nif).rstrip('.')
        if n >= 20 and casadas < n * 0.2:
            msg = ('%s: solo %d de %d facturas están en el SII de %s. ¿Es el libro de otra sociedad o de un periodo '
                   'aún no descargado?' % (fich, casadas, n, quien))
        elif distintas >= 20 and distintas > casadas * 0.5:
            msg = ('%s: %d de las %d facturas de %s que están en el SII tienen allí otro importe. ¿Son esas las columnas de '
                   'la base, la cuota y el total?' % (fich, distintas, casadas, quien))
        else:
            continue
        raro = True
        ui.aviso(msg)
        for l in leidos:
            if l['nif'] == nif and os.path.basename(l['fichero']) == fich:
                l['avisos'].append(msg)
    if raro and interactivo and not revisar and ui.si_no('¿Quieres revisar cómo se lee el libro (qué es cada columna)?', False):
        return ejecutar(cfg, hoy=hoy, revisar=True)

    marcas, ilegibles = R.marcas(cfg)
    if ilegibles:
        ui.aviso('No he podido leer qué facturas habías revisado: esta vez cuentan todas.')
    dir_inf = rutas.get('informes') or os.path.join(cfg['carpeta_datos'], C.SUB_INFORMES)
    excel = os.path.join(dir_inf, 'Cruce SII-contabilidad %s.xlsx' % hoy.isoformat())
    try:
        INF.escribir(excel, res, solo_sii, prov, sociedades, leidos, cobertura, hoy, marcas)
    except PermissionError:
        from datetime import datetime
        ui.aviso('El informe de hoy está abierto en Excel: guardo una copia con la hora.')
        excel = excel.replace('.xlsx', ' %s.xlsx' % datetime.now().strftime('%H%M'))
        INF.escribir(excel, res, solo_sii, prov, sociedades, leidos, cobertura, hoy, marcas)
    logs = cfg['rutas'].get('logs') or 'logs'
    if not os.path.isabs(logs):
        logs = os.path.join(os.path.dirname(C.ruta_config()), logs)
    os.makedirs(logs, exist_ok=True)
    d = INF.resumen_json(os.path.join(logs, 'ultimo_cruce.json'), res, solo_sii, prov, sociedades, leidos, hoy, excel, marcas)
    from controlsii import equipo
    equipo.publicar(cfg, cruce=d, certs=False)  # para los ordenadores que consultan esta carpeta
    ultimo = R.aplicar(d, marcas)
    resumen(ultimo, excel)
    if interactivo and ui.si_no('¿Abro el informe?', True):
        abrir(excel)
    return 0


def resumen(d, excel):
    """d: el resumen de la comparación sin lo ya revisado (revisadas.aplicar)."""
    t, vistas = d['totales'], d.get('revisadas') or {}
    ui.texto()
    ui.tabla(['', 'Facturas'], [
        ['Facturas de la contabilidad comparadas', t['facturas']],
        ['[green]Correctas[/]', t['ok']],
        ['[yellow]Importe distinto[/]', t['importe_distinto']],
        ['Pendientes de enviar (en plazo)', t['pendientes_en_plazo']],
        ['[red]Fuera de plazo[/]', t['fuera_de_plazo']],
        ['Solo en el SII', t['solo_en_sii']],
        ['[red]De proveedores que no tenemos[/]', t['proveedores_no_tenemos']],
    ] + ([['De proveedores, posteriores a tu libro', t['proveedores_posteriores']]] if t['proveedores_posteriores'] else [])
      + ([['Excluidas del SII en tu contabilidad', t['excluidas']]] if t.get('excluidas') else [])
      + ([['Ya revisadas (no cuentan arriba)', R.cuantas(d)]] if vistas else []), justificar={1: 'right'})
    if t['fuera_de_plazo'] == 0 and t['importe_distinto'] == 0:
        salvo = [que for que, hay in (('lo que ya has revisado', vistas.get('fuera_de_plazo') or vistas.get('importe_distinto')),
                                      ('lo que tu contabilidad excluye', t.get('excluidas'))) if hay]
        ui.ok('Todo lo de la contabilidad está en el SII%s.' % (', salvo ' + ' y '.join(salvo) if salvo else ''))
    ui.texto('Informe: [bold]%s[/]' % excel)
