"""Índice local de las facturas descargadas (SQLite), para que «Datos descargados», «Estadísticas» y el cruce
intragrupo respondan al momento aunque haya cientos de miles o millones de facturas.

Los CSV del consolidado siguen siendo los datos de verdad: lo que se comparte (en modo equipo) y lo que se abre en
Excel. El índice es una copia para consultar deprisa, con solo las columnas que usan esas pantallas:

- vive en la carpeta local del usuario (%LOCALAPPDATA%), nunca en OneDrive ni en una carpeta compartida, donde un
  fichero SQLite puede estropearse; en modo equipo, cada ordenador hace el suyo a partir de los CSV compartidos;
- se rehace solo cuando cambia alguno de los CSV de facturas (fecha y tamaño) y se puede borrar cuando se quiera;
- sqlite3 viene con Python: no hay que instalar nada, no hay servidor y nada sale del ordenador.
"""
import os
import re
import shutil
import sqlite3
import threading
from datetime import date

from controlsii import config as C
from controlsii import cruce  # noqa: F401  (pone a mano los módulos del motor)
from controlsii import extraer as X
from controlsii.nif import normalizar as nif_norm
from sii_consolidado import quien_expide

VERSION = 5  # súbela si cambian las columnas o cómo se calculan: el índice de cada usuario se rehace solo
FICHERO = 'facturas.sqlite'
LIBROS = ('emitidas', 'recibidas')  # en este orden: así salen cuando se piden los dos (como antes, al leer los CSV)
COLUMNAS = [('libro', 'TEXT'), ('nif_soc', 'TEXT'), ('sociedad', 'TEXT'), ('periodo', 'TEXT'), ('periodo_txt', 'TEXT'),
            ('expedicion', 'TEXT'), ('presentacion', 'TEXT'), ('registro', 'TEXT'), ('num', 'TEXT'),
            ('num_norm', 'TEXT'), ('tipo', 'TEXT'), ('nif', 'TEXT'), ('nif_norm', 'TEXT'), ('nombre', 'TEXT'),
            ('base', 'REAL'), ('cuota', 'REAL'), ('total', 'REAL'), ('recargo', 'REAL'), ('isp', 'REAL'),
            ('deducible', 'REAL'), ('marca_isp', 'INTEGER'), ('tercero', 'INTEGER'), ('estado', 'TEXT'), ('anulada', 'INTEGER'),
            ('cuadre', 'TEXT'), ('clase', 'TEXT'), ('compensacion', 'REAL'), ('pais', 'TEXT'), ('objeto', 'TEXT'), ('que', 'TEXT'), ('clave', 'TEXT'),
            ('regimen', 'TEXT'), ('tipo_id', 'TEXT'), ('causas', 'TEXT'), ('rectif', 'TEXT')]
# el de periodo lleva lo que suma «Datos descargados» y su orden: el recuento y las primeras filas salen solo del índice
INDICES = {'f_periodo': 'libro, periodo, nif_soc, anulada, base, cuota, total, expedicion, num',
           'f_expedicion': 'libro, expedicion', 'f_presentacion': 'libro, presentacion'}
FECHAS = {'periodo': 'periodo', 'expedicion': 'expedicion', 'presentacion': 'presentacion'}
_CERROJO = threading.Lock()  # una sola puesta al día a la vez en este proceso; entre procesos se encarga SQLite


class SinIndice(ValueError):
    """No se ha podido preparar el índice: el mensaje se puede enseñar tal cual (es un ValueError para que lo enseñen
    las pantallas y los comandos que ya enseñan esos errores)."""


def ruta():
    return os.path.join(C.DIR_INDICE, FICHERO)


def _conectar(espera=600):
    """Conexión al índice (una por consulta: la ventana atiende cada llamada en su propio hilo). Lo crea, o lo vacía si
    es de otra versión del programa. espera: segundos que aguarda si otro proceso lo está rehaciendo."""
    os.makedirs(C.DIR_INDICE, exist_ok=True)
    db = sqlite3.connect(ruta(), timeout=espera, isolation_level=None)  # las transacciones, a mano
    try:
        db.execute('PRAGMA journal_mode=WAL')  # quien consulta sigue viendo lo anterior mientras otro lo rehace
        db.execute('PRAGMA synchronous=NORMAL')
        if db.execute('PRAGMA user_version').fetchone()[0] != VERSION:
            db.execute('BEGIN IMMEDIATE')
            db.execute('DROP TABLE IF EXISTS facturas')
            db.execute('DROP TABLE IF EXISTS fuentes')
            db.execute('CREATE TABLE facturas (%s)' % ', '.join('%s %s' % c for c in COLUMNAS))
            db.execute('CREATE TABLE fuentes (libro TEXT PRIMARY KEY, ruta TEXT, firma TEXT, filas INTEGER)')
            db.execute('PRAGMA user_version = %d' % VERSION)
            db.execute('COMMIT')
    except BaseException:
        db.close()
        raise
    return db


def borrar():
    """Borra el índice (se rehará la próxima vez que haga falta). False si no se puede (otro proceso lo tiene abierto)."""
    ok = True
    for sufijo in ('', '-wal', '-shm'):
        try:
            os.remove(ruta() + sufijo)
        except FileNotFoundError:
            pass
        except OSError:
            ok = False
    return ok


# ------------------------------------------------------------------ puesta al día
def _fuentes(dir_cons):
    return {lib: os.path.join(dir_cons, X.FICHEROS[lib][0]) for lib in LIBROS}


def _firma(ruta_csv):
    return repr(X.firma(ruta_csv))


def _vistas(db):
    return {lib: (r, f) for lib, r, f in db.execute('SELECT libro, ruta, firma FROM fuentes')}


def al_dia(dir_cons):
    """Deja el índice al día con los CSV de facturas de dir_cons: si alguno ha cambiado desde la última vez (o es otra
    carpeta), lo rehace entero. Devuelve True si lo ha rehecho. SinIndice si no se puede."""
    with _CERROJO:
        try:
            return _al_dia(dir_cons)
        except sqlite3.OperationalError as e:  # ocupado (otro proceso lo rehace muy despacio), disco lleno...
            raise SinIndice('No se ha podido preparar el índice de las facturas: %s' % e) from e
        except sqlite3.DatabaseError:  # el fichero está estropeado: se borra y se hace de nuevo
            if not borrar():
                raise SinIndice('El índice de las facturas está estropeado y no se puede borrar (¿otra ventana de '
                                'Control SII abierta?). Ciérrala y vuelve a intentarlo.')
            try:
                return _al_dia(dir_cons)
            except sqlite3.Error as e:
                raise SinIndice('No se ha podido preparar el índice de las facturas: %s' % e) from e
        except OSError as e:
            raise SinIndice('No se ha podido preparar el índice de las facturas: %s' % e) from e


def _al_dia(dir_cons):
    fuentes = _fuentes(dir_cons)
    db = _conectar()
    try:
        if _vistas(db) == {lib: (r, _firma(r)) for lib, r in fuentes.items()}:
            return False
        db.execute('BEGIN IMMEDIATE')  # si otro proceso lo está rehaciendo, espera a que termine
        try:
            if _vistas(db) == {lib: (r, _firma(r)) for lib, r in fuentes.items()}:  # lo acaba de rehacer otro
                db.execute('ROLLBACK')
                return False
            _rehacer(db, fuentes)
            db.execute('COMMIT')
        except BaseException:
            db.execute('ROLLBACK')
            raise
        try:
            db.execute('PRAGMA wal_checkpoint(TRUNCATE)')  # que el diario no se quede del tamaño del índice
        except sqlite3.Error:
            pass
        return True
    finally:
        db.close()


def _rehacer(db, fuentes):
    """Vacía el índice y lo llena con los dos CSV (dentro de la transacción de _al_dia: quien consulta mientras tanto
    ve lo anterior). Sin índices al cargar y creándolos al final, que es mucho más rápido."""
    for nombre in INDICES:
        db.execute('DROP INDEX IF EXISTS %s' % nombre)
    db.execute('DELETE FROM facturas')
    db.execute('DELETE FROM fuentes')
    insertar = 'INSERT INTO facturas VALUES (%s)' % ', '.join('?' * len(COLUMNAS))
    copia = os.path.join(C.DIR_INDICE, '~copia.csv')
    tercero = quien_expide(os.path.dirname(fuentes['emitidas']))
    try:
        for lib in LIBROS:
            firma = _copiar(fuentes[lib], copia)
            n = [0]
            if firma != repr(None):
                db.executemany(insertar, _filas(lib, copia, n, tercero))
            db.execute('INSERT INTO fuentes VALUES (?, ?, ?, ?)', (lib, fuentes[lib], firma, n[0]))
    finally:
        try:
            os.remove(copia)
        except OSError:
            pass
    for nombre, cols in INDICES.items():
        db.execute('CREATE INDEX %s ON facturas (%s)' % (nombre, cols))
    db.execute('ANALYZE')


def _copiar(ruta_csv, copia):
    """Copia el CSV a la carpeta del índice y devuelve su firma: se lee de la copia, para tener el original abierto lo
    menos posible (una descarga que lo esté sustituyendo no choca con el índice). Si cambia mientras se copia, otra vez."""
    for _ in range(3):
        antes = _firma(ruta_csv)
        if antes == repr(None):
            return antes
        shutil.copyfile(ruta_csv, copia)
        if _firma(ruta_csv) == antes:
            return antes
    raise SinIndice('Los datos descargados están cambiando ahora mismo (¿hay una descarga en marcha?). Vuelve a '
                    'intentarlo dentro de un momento.')


def _num(v):
    try:
        return float(v) if v else 0.0
    except ValueError:
        return 0.0


def _dia(v):
    """'AAAA-MM-DD' de una fecha del CSV (que puede llevar hora), o None si no es una fecha."""
    v = v[:10]
    try:
        date.fromisoformat(v)
    except ValueError:
        return None
    return v


UE = {'AT', 'BE', 'BG', 'CY', 'CZ', 'DE', 'DK', 'EE', 'EL', 'GR', 'FI', 'FR', 'HR', 'HU', 'IE', 'IT', 'LT', 'LU', 'LV', 'MT', 'NL', 'PL',
      'PT', 'RO', 'SE', 'SI', 'SK', 'XI'}


def _iso(pais):
    """El código del país, venga solo («ES») o detrás del nombre («PORTUGAL (PT)»)."""
    return pais[-3:-1] if pais.endswith(')') else pais


def _clase_recibida(tipo, regimen, isp, inversion, cuota, deducible, reagyp, pais):
    """Qué clase de compra es para el SII, con las claves de iva.CONCEPTOS (con «_inv», si es un bien de inversión)."""
    if tipo in ('F5', 'LC'):  # el DUA de una importación y su liquidación complementaria
        c = 'importacion'
    elif regimen == '09':
        c = 'ue'
    elif isp:  # un servicio de otro país de la UE también lo liquida quien compra, y va con las adquisiciones intracomunitarias
        c = 'ue' if _iso(pais) in UE else 'isp'
    elif regimen == '02' or reagyp:
        return 'reagyp'
    elif not cuota or not deducible:
        return 'nada'
    else:
        return 'inversion' if inversion else 'interior'
    return c + ('_inv' if inversion else '')


def _clase_emitida(s1, s2, exenta, causas, no_sujeta, pais):
    """Qué clase de venta es para el SII: la de la parte con más base."""
    mayor = max((abs(s1), 'general'), (abs(s2), 'isp'), (abs(exenta), 'exenta'), (abs(no_sujeta), 'no_sujeta'), key=lambda x: x[0])
    if not mayor[0]:
        return 'nada'
    if mayor[1] == 'exenta':
        return 'ue' if 'E5' in causas else 'export' if {'E2', 'E3', 'E4'} & set(causas.split(',')) else 'nada'
    if mayor[1] == 'no_sujeta':  # un servicio a una empresa de la UE va con las entregas intracomunitarias
        return 'ue' if _iso(pais) in UE else 'localizacion' if pais not in ('', 'ES') else 'nada'
    return mayor[1]


def _objeto(clase, exenta, no_sujeta):
    """Si una venta a otro país de la UE es de bienes (exenta) o de servicios (no sujeta aquí): en el 349 llevan otra clave. '' en las demás."""
    return '' if clase != 'ue' else 'bienes' if abs(exenta) >= abs(no_sujeta) else 'servicios'


def _filas(lib, ruta_csv, n, tercero):
    """Las filas del índice de un CSV de facturas, en el orden del fichero (las incompletas, fuera, como al leer el
    CSV en las pantallas). n[0]: cuántas. tercero: ver sii_consolidado.quien_expide."""
    cab, ix, filas = X.abrir_csv(ruta_csv)
    if not cab:
        return
    largo, emitidas = len(cab), lib == 'emitidas'

    def col(nombre):  # lo de esa columna, sin espacios ('' si el CSV no la tiene)
        k = ix.get(nombre)
        return (lambda f: f[k].strip()) if k is not None else (lambda f: '')
    regimen, otras_claves, tipo_id, rectif, m_isp, bien, reag, s1, s2, exenta, causas, no_suj, pais, que = map(col, (
        'Clave_Regimen', 'Clave_Regimen_Adic', 'Contraparte_Tipo_ID', 'Tipo_Rectificativa', 'ISP', 'Bien_Inversion', 'Compensacion_REAGYP', 'Base_S1', 'Base_S2_ISP', 'Base_Exenta', 'Causas_Exencion',
        'Base_No_Sujeta', 'Contraparte_Pais', 'Descripcion'))
    nif_t, soc, ejer, peri, fexp, fpre, freg, numf, norm, tipo, contra, nomb, base, cuota_c, isp_c, recargo, ded_c, \
        total, marca, est, cuadre, expide = map(col, (
            'NIF_Titular', 'Sociedad', 'Ejercicio', 'Periodo', 'Fecha_Expedicion', 'Fecha_Presentacion',
            'Fecha_Registro_Contable', 'Num_Factura', 'Num_Factura_Norm', 'Tipo_Factura', 'Contraparte_ID',
            'Contraparte_Nombre', 'Base_Total', 'Cuota_Repercutida' if emitidas else 'Cuota_Soportada', 'Cuota_ISP',
            'Cuota_Recargo', 'Cuota_Deducible', 'Total_Factura', 'ISP', 'Estado', 'Estado_Cuadre',
            'Emitida_Por_Tercero'))
    for f in filas:
        if len(f) < largo:
            continue
        ej, per = ejer(f), peri(f)
        mes = X._mes(per)
        num, nif, nombre, estado = numf(f), contra(f), nomb(f), est(f)
        cuota = _num(cuota_c(f))
        isp = deducible = None
        if not emitidas:
            isp, d = _num(isp_c(f)), ded_c(f)
            deducible = _num(d) if d != '' else cuota + isp
        n[0] += 1
        iso = _iso(pais(f))
        clase = _clase_emitida(_num(s1(f)), _num(s2(f)), _num(exenta(f)), causas(f), _num(no_suj(f)), pais(f)) if emitidas else \
            _clase_recibida(tipo(f), regimen(f), m_isp(f) == 'S', bien(f) == 'S', cuota, deducible, _num(reag(f)), pais(f))
        yield (lib, nif_t(f), soc(f), date(int(ej), mes, 1).isoformat() if mes and ej.isdigit() else None,
               '%s/%s' % (ej, per), _dia(fexp(f)), _dia(fpre(f)), None if emitidas else _dia(freg(f)), num, norm(f),
               tipo(f), nif, nif_norm(nif), nombre, _num(base(f)), cuota, _num(total(f)), _num(recargo(f)), isp,
               deducible, int(not emitidas and marca(f) == 'S'),
               int(emitidas and tercero(expide(f), nif_t(f), ej, per, num, nif)), estado,
               int(estado.lower().startswith('anulad')), cuadre(f), clase, _num(reag(f)), iso,
               _objeto(clase, _num(exenta(f)), _num(no_suj(f))) if emitidas else '', que(f) if iso in UE else '', X._plano(num + ' ' + nif + ' ' + nombre),
               ','.join(re.findall(r'\d\d', regimen(f).zfill(2) + ',' + otras_claves(f))), tipo_id(f), causas(f), rectif(f))


# ------------------------------------------------------------------ consultas
def _consulta(dir_cons):
    """El índice al día y una conexión para consultarlo."""
    al_dia(dir_cons)
    try:
        return _conectar()
    except sqlite3.Error as e:
        raise SinIndice('No se ha podido abrir el índice de las facturas: %s' % e) from e


def _fecha(v):
    return date.fromisoformat(v) if v else None


MUCHAS = 0.1  # si lo pedido pasa de esta parte de los libros, se recorre la tabla entera en vez de ir fila a fila


def _tabla(db, where_rango, args, libros):
    """De dónde leer: 'facturas' o 'facturas NOT INDEXED'. Si el rango pedido abarca buena parte de los libros,
    recorrer la tabla entera, que se lee seguida, es mucho más rápido que ir a buscar fila a fila lo que señala un
    índice (y SQLite no lo sabe). El recuento del rango sale del índice, sin tocar la tabla."""
    en_rango = db.execute('SELECT COUNT(*) FROM facturas WHERE ' + where_rango, args).fetchone()[0]
    total = db.execute('SELECT TOTAL(filas) FROM fuentes WHERE libro IN (%s)' % ', '.join('?' * len(libros)),
                       list(libros)).fetchone()[0]
    return 'facturas NOT INDEXED' if en_rango > total * MUCHAS else 'facturas'


# por qué llegó tarde al SII una factura, o '' si llegó en plazo. Se mide al consultar, con la regla de las estadísticas:
# así, si cambia la regla o el usuario añade un festivo, no hay que rehacer el índice
TARDE = 'por_que_tarde(libro, periodo, expedicion, registro, presentacion, tipo, tercero, deducible)'
SOLO_TARDE = "anulada = 0 AND %s <> ''" % TARDE


def _con_plazos(db):
    """Da a la conexión la función de TARDE."""
    from controlsii import estadisticas as S
    por_que = S.por_que_tarde()

    def tarde(libro, periodo, expedicion, registro, presentacion, tipo, tercero, deducible):
        return por_que(libro, periodo, expedicion if libro == 'emitidas' else registro, presentacion, tipo or '',
                       bool(tercero), deducible or 0.0)
    db.create_function('por_que_tarde', 8, tarde, deterministic=True)


def facturas(dir_cons, libros, nif, por, desde, hasta, busca='', limite=500, ver=''):
    """Lo que enseña «Datos descargados»: cuántas facturas cumplen el filtro, cuántas de ellas están anuladas, la suma
    de las que no y las primeras «limite» (por fecha de expedición y nº). ver: una clave de extraer.VER, o ''; con
    'tarde', cada una dice en su campo tarde por qué llegó tarde al SII."""
    where = ['libro IN (%s)' % ', '.join('?' * len(libros)), '%s BETWEEN ? AND ?' % FECHAS[por]]
    args = list(libros) + [desde.isoformat(), hasta.isoformat()]
    rango, args_rango = ' AND '.join(where), list(args)
    if nif:
        where.append('nif_soc = ?')
        args.append(nif)
    q = X._plano(busca)  # solo letras y cifras: no hay nada que escapar en LIKE
    if q:
        where.append('clave LIKE ?')
        args.append('%' + q + '%')
    if ver == 'tarde':
        where.append(SOLO_TARDE)
    elif ver:
        _, columna, valor = X.VER[ver]
        where.append("LOWER(REPLACE(%s, ' ', '')) = ?%s" % (('estado', '') if columna == 'Estado'
                                                            else ('cuadre', ' AND anulada = 0')))
        args.append(valor)
    w = ' AND '.join(where)
    orden = 'ORDER BY expedicion, num, libro, rowid'
    db = _consulta(dir_cons)
    try:
        if ver == 'tarde':
            _con_plazos(db)
        # por periodo y sin buscador ni estado, el índice f_periodo lo tiene todo; si no, puede convenir la tabla
        tabla = _tabla(db, rango, args_rango, libros) if q or ver or por != 'periodo' else 'facturas'
        n, anuladas, base, cuota, total = db.execute(
            'SELECT COUNT(*), TOTAL(anulada), TOTAL(CASE WHEN anulada = 0 THEN base END), TOTAL(CASE WHEN anulada = 0 '
            'THEN cuota END), TOTAL(CASE WHEN anulada = 0 THEN total END) FROM %s WHERE %s' % (tabla, w), args).fetchone()
        # primero cuáles y después su detalle, solo de esas
        filas = db.execute(
            'SELECT libro, sociedad, expedicion, periodo_txt, num, nombre, nif, base, cuota, total, estado, cuadre, '
            'presentacion, %s FROM facturas WHERE rowid IN (SELECT rowid FROM %s WHERE %s %s LIMIT ?) %s' % (
                TARDE if ver == 'tarde' else "''", tabla, w, orden, orden), args + [limite]).fetchall()
    finally:
        db.close()
    claves = ('libro', 'sociedad', 'expedicion', 'periodo_txt', 'num', 'nombre', 'nif', 'base', 'cuota', 'total', 'estado',
              'cuadre', 'presentacion', 'tarde')
    filas = [dict(zip(claves, f)) for f in filas]
    for f in filas:
        f['expedicion'], f['presentacion'] = _fecha(f['expedicion']), _fecha(f['presentacion'])
    return {'total': n, 'anuladas': int(anuladas), 'filas': filas,
            'suma': {'base': round(base, 2), 'cuota': round(cuota, 2), 'total': round(total, 2)}}


def tarde_por_mes(dir_cons, desde, hasta):
    """Cuántas facturas llegaron al SII fuera de plazo de desde a hasta, por el mes en que llegaron, sea cual sea el suyo:
    {'2026/12': {'emitidas': 3, 'recibidas': 14}}. Sin las anuladas; un mes sin ninguna no sale."""
    db = _consulta(dir_cons)
    try:
        _con_plazos(db)
        filas = db.execute(
            "SELECT SUBSTR(presentacion, 1, 7), libro, COUNT(*) FROM facturas WHERE libro IN ('emitidas', 'recibidas') "
            'AND presentacion BETWEEN ? AND ? AND %s GROUP BY 1, 2' % SOLO_TARDE,
            [desde.isoformat(), hasta.isoformat()]).fetchall()
    finally:
        db.close()
    out = {}
    for mes, lib, n in filas:
        out.setdefault(mes.replace('-', '/'), {})[lib] = n
    return out


def para_sanciones(dir_cons, desde):
    """(las facturas que llegaron tarde al SII desde ese día, con su «motivo»; las anuladas que se habían enviado a tiempo), sean del mes que
    sean, para sanciones.py: con las segundas se ve cuáles de las primeras son una corrección."""
    claves = ('nif_soc', 'sociedad', 'libro', 'periodo', 'expedicion', 'registro', 'presentacion', 'num', 'num_norm', 'nif_norm', 'nombre',
              'total', 'isp', 'tipo', 'tercero', 'deducible')
    pide = 'SELECT %s, %s FROM facturas WHERE libro IN (?, ?) AND ' % (', '.join(claves), TARDE)
    db = _consulta(dir_cons)
    try:
        _con_plazos(db)
        tarde = db.execute(pide + 'presentacion >= ? AND ' + SOLO_TARDE + ' ORDER BY presentacion, rowid', [*LIBROS, desde.isoformat()]).fetchall()
        anuladas = db.execute(pide + "anulada = 1 AND presentacion IS NOT NULL AND %s = ''" % TARDE, LIBROS).fetchall() if tarde else []
    finally:
        db.close()
    return tuple([dict(zip(claves + ('motivo',), f)) for f in filas] for filas in (tarde, anuladas))


def por_mes(dir_cons, desde, hasta):
    """{NIF de la sociedad: {'aaaa/mm': {'emitidas': n, 'recibidas': n, 'iva': resultado}}} de los periodos del SII que
    van de desde a hasta, sin las anuladas. El resultado del IVA, como el de las estadísticas: repercutido, recargo y
    autoliquidado, menos lo deducible."""
    db = _consulta(dir_cons)
    try:
        filas = db.execute(
            'SELECT libro, nif_soc, periodo, COUNT(*), TOTAL(cuota), TOTAL(recargo), TOTAL(isp), TOTAL(deducible) '
            "FROM facturas WHERE libro IN ('emitidas', 'recibidas') AND periodo BETWEEN ? AND ? AND anulada = 0 "
            'GROUP BY libro, nif_soc, periodo', [desde.isoformat(), hasta.isoformat()]).fetchall()
    finally:
        db.close()
    out = {}
    for lib, nif, per, n, cuota, recargo, isp, deducible in filas:
        x = out.setdefault(nif, {}).setdefault('%s/%s' % (per[:4], per[5:7]), {'emitidas': 0, 'recibidas': 0, 'iva': 0.0})
        x[lib] = n
        x['iva'] = round(x['iva'] + (cuota + recargo if lib == 'emitidas' else isp - deducible), 2)
    return out


# lo que hace falta de cada factura para saber si va en el 347 (declarados.py)
DEL_347 = ('libro', 'nif_soc', 'nif_norm', 'pais', 'tipo_id', 'tipo', 'clase', 'marca_isp', 'regimen', 'causas', 'rectif')


def del_347(dir_cons, anio):
    """Las facturas de los periodos de un año, sin las anuladas, juntas las que el 347 trata igual (DEL_347): cuántas son, lo que suman
    con IVA en cada trimestre, lo que restan los abonos y el nombre y el NIF de la última, como venían escritos."""
    trimestres = ', '.join("TOTAL(CASE WHEN periodo BETWEEN '%04d-%02d-01' AND '%04d-%02d-01' THEN total END)"
                           % (anio, 3 * q + 1, anio, 3 * q + 3) for q in range(4))
    db = _consulta(dir_cons)
    try:  # con un solo MAX, SQLite saca las columnas sueltas de esa misma fila
        filas = db.execute(
            'SELECT %s, sociedad, nif, nombre, COUNT(*), TOTAL(CASE WHEN total < 0 THEN total END), %s, MAX(expedicion) FROM facturas '
            "WHERE anulada = 0 AND libro IN ('emitidas', 'recibidas') AND periodo BETWEEN ? AND ? GROUP BY %s"
            % (', '.join(DEL_347), trimestres, ', '.join(DEL_347)), ['%04d-01-01' % anio, '%04d-12-01' % anio]).fetchall()
    finally:
        db.close()
    n = len(DEL_347)
    return [dict(zip(DEL_347, f), sociedad=f[n], nif=f[n + 1], nombre=f[n + 2], facturas=f[n + 3], abonos=f[n + 4],
                 trimestres=list(f[n + 5:n + 9]), ultima=f[n + 9] or '') for f in filas]


def terceros(dir_cons, anio):
    """Lo que suma cada cliente y proveedor en los periodos de un año, sin las anuladas: una fila por sociedad, libro y NIF, con el
    nombre de su última factura y los totales con IVA de cada trimestre. Qué parte va en el 347 lo dice declarados.py."""
    trimestres = ', '.join("TOTAL(CASE WHEN periodo BETWEEN '%04d-%02d-01' AND '%04d-%02d-01' THEN total END)"
                           % (anio, 3 * q + 1, anio, 3 * q + 3) for q in range(4))
    db = _consulta(dir_cons)
    try:  # con un solo MAX, SQLite saca las columnas sueltas (el nombre y el NIF como se escribió) de esa misma fila
        filas = db.execute(
            'SELECT libro, nif_soc, sociedad, nif_norm, nif, nombre, COUNT(*), %s, MAX(expedicion) FROM facturas WHERE '
            "anulada = 0 AND libro IN ('emitidas', 'recibidas') AND nif_norm <> '' AND periodo BETWEEN ? AND ? "
            'GROUP BY libro, nif_soc, nif_norm' % trimestres, ['%04d-01-01' % anio, '%04d-12-01' % anio]).fetchall()
    finally:
        db.close()
    return [{'libro': lib, 'nif_soc': ns, 'sociedad': s, 'nif': n, 'nif_escrito': escrito, 'nombre': nom, 'facturas': k,
             'trimestres': t} for lib, ns, s, n, escrito, nom, k, *t, _ in filas]


def facturas_de_tercero(dir_cons, libro, nif_soc, nif, anio):
    """Las facturas de un cliente o proveedor con una sociedad, sin las anuladas: las del año y, por si están al otro lado
    del cambio de año, las del último trimestre del anterior y las del siguiente. Por fecha. nif_soc y nif pueden ser varios: el NIF
    de antes de una sociedad, o uno de otro país con sus letras y sin ellas."""
    socs, nifs = ([x] if isinstance(x, str) else list(x) for x in (nif_soc, nif))
    cols = ('num', 'expedicion', 'registro', 'periodo', 'base', 'cuota', 'total') + DEL_347
    marcas = lambda xs: ', '.join('?' * len(xs))  # noqa: E731
    db = _consulta(dir_cons)
    try:
        filas = db.execute(
            'SELECT %s FROM facturas WHERE anulada = 0 AND libro = ? AND nif_soc IN (%s) AND nif_norm IN (%s) AND periodo BETWEEN ? AND ? '
            'ORDER BY expedicion, num, rowid' % (', '.join(cols), marcas(socs), marcas(nifs)),
            [libro, *socs, *nifs, '%04d-10-01' % (anio - 1), '%04d-12-01' % (anio + 1)]).fetchall()
    finally:
        db.close()
    return [dict(zip(cols, f)) for f in filas]


def _periodo(mes):
    return '%s-%s-01' % (mes[:4], mes[5:7])


def clases(dir_cons, desde, hasta):
    """De qué clase es cada factura para el SII (columna «clase»), con su base, su cuota (también la que liquida quien compra), su
    periodo, su recargo de equivalencia, su tipo (F1, R1…), el NIF y el país de la contraparte, si es de bienes o de servicios (_objeto) y, si es de la UE, lo que
    se facturó, de «desde» a «hasta» ('2026/11'), sin las anuladas: para proponer el reparto del IVA por casillas (iva.py) y para el 349 (m349.py)."""
    db = _consulta(dir_cons)
    try:
        return db.execute(
            "SELECT CASE libro WHEN 'emitidas' THEN 'E' ELSE 'R' END, nif_soc, num_norm, nif_norm, clase, base, cuota + COALESCE(isp, 0), "
            "periodo_txt, recargo, tipo, nif, pais, objeto, que "
            "FROM facturas WHERE anulada = 0 AND libro IN ('emitidas', 'recibidas') AND periodo BETWEEN ? AND ?",
            [_periodo(desde), _periodo(hasta)]).fetchall()
    finally:
        db.close()


def ventas_a_la_ue(dir_cons, desde, hasta):
    """{(NIF de la sociedad, '2026/11'): base} de las ventas a otros países de la UE: de ellas depende si el 349 es de cada mes o de cada trimestre."""
    db = _consulta(dir_cons)
    try:
        return {(n, p): b for n, p, b in db.execute("SELECT nif_soc, periodo_txt, TOTAL(base) FROM facturas WHERE libro = 'emitidas' AND clase = 'ue' AND anulada = 0 "
                                                    "AND periodo BETWEEN ? AND ? GROUP BY nif_soc, periodo_txt", [_periodo(desde), _periodo(hasta)])}
    finally:
        db.close()


def sumas_del_mes(dir_cons, mes):
    """{NIF de la sociedad: {'emitidas': {'facturas', 'base', 'cuota', 'deducible', 'devengado'}, 'recibidas': …}} de un periodo, sin
    las anuladas. La cuota de las emitidas lleva el recargo de equivalencia; la de las recibidas, la que liquida quien compra y las
    compensaciones agrarias. El devengado de las recibidas es solo la que liquida quien compra (de la UE o con inversión del sujeto
    pasivo); el de las emitidas, toda su cuota."""
    db, out = _consulta(dir_cons), {}
    try:
        for lib, nif, n, base, cuota, isp, ded, auto in db.execute(
                "SELECT libro, nif_soc, COUNT(*), TOTAL(base), TOTAL(cuota) + TOTAL(CASE libro WHEN 'emitidas' THEN recargo ELSE compensacion END), "
                "TOTAL(isp), TOTAL(deducible), TOTAL(CASE WHEN clase IN ('ue', 'ue_inv', 'isp', 'isp_inv') THEN cuota + COALESCE(isp, 0) END) "
                "FROM facturas WHERE libro IN "
                "('emitidas', 'recibidas') AND periodo = ? AND anulada = 0 GROUP BY libro, nif_soc", [_periodo(mes)]):
            cuota = round(cuota + isp, 2)
            out.setdefault(nif, {})[lib] = {'facturas': n, 'base': round(base, 2), 'cuota': cuota, 'deducible': round(ded, 2),
                                            'devengado': cuota if lib == 'emitidas' else round(auto, 2)}
    finally:
        db.close()
    return out


def facturas_del_mes(dir_cons, nif_soc, mes):
    """Las facturas de una sociedad en un periodo, sin las anuladas, para ver cuáles no están igual en el libro."""
    db = _consulta(dir_cons)
    try:
        filas = db.execute(
            "SELECT libro, num, num_norm, nif_norm, nombre, expedicion, base, cuota + COALESCE(isp, 0) + CASE libro WHEN 'emitidas' THEN recargo ELSE "
            "compensacion END FROM facturas WHERE libro IN ('emitidas', "
            "'recibidas') AND periodo = ? AND nif_soc = ? AND anulada = 0 ORDER BY libro, expedicion, num", [_periodo(mes), nif_soc]).fetchall()
    finally:
        db.close()
    return [dict(zip(('libro', 'num', 'num_norm', 'nif', 'nombre', 'fecha', 'base', 'cuota'), f)) for f in filas]


# lo que lee filas_estadisticas de cada libro, en el orden de estadisticas.CAMPOS (en las emitidas, el registro
# contable, la ISP y lo deducible no cuentan y van vacíos)
_ESTADISTICAS = {
    'emitidas': 'nif_soc, sociedad, periodo, expedicion, presentacion, NULL, num, nif_norm, nombre, base, cuota, total, '
                'recargo, 0.0, 0.0, estado, anulada, cuadre, tipo, tercero',
    'recibidas': 'nif_soc, sociedad, periodo, expedicion, presentacion, registro, num, nif_norm, nombre, base, cuota, '
                 'total, recargo, isp, deducible, estado, anulada, cuadre, tipo, 0'}


class _Lectura:
    """Lo que devuelve filas_estadisticas: «with … as (emitidas, recibidas)». Al salir, cierra la conexión."""

    def __init__(self, db, where, args):
        self.db, self.where, self.args = db, where, args

    def _libro(self, lib):
        tabla = _tabla(self.db, self.where, [lib] + self.args, [lib])
        yield from self.db.execute('SELECT %s FROM %s WHERE %s ORDER BY rowid'  # el orden del CSV, como al leerlo
                                   % (_ESTADISTICAS[lib], tabla, self.where), [lib] + self.args)

    def __enter__(self):
        return self._libro('emitidas'), self._libro('recibidas')

    def __exit__(self, *error):
        self.db.close()


def filas_estadisticas(dir_cons, desde, hasta, nif=None):
    """Las facturas de cada libro cuyo periodo del SII va de desde a hasta (de una sociedad o de todas), para
    estadisticas.calcular_filas: «with filas_estadisticas(…) as (emitidas, recibidas)», dos iterables de tuplas con los
    campos de estadisticas.CAMPOS (las fechas, en texto aaaa-mm-dd). Se van leyendo del
    índice según se recorren, primero las emitidas: ni todas en memoria ni un diccionario por factura, que con un millón
    de facturas eran más de 1 GB y la mitad del tiempo. El índice se pone al día (o falla con SinIndice) al llamarla."""
    where, args = 'libro = ? AND periodo BETWEEN ? AND ?', [desde.isoformat(), hasta.isoformat()]
    if nif:
        where += ' AND nif_soc = ?'
        args.append(nif)
    return _Lectura(_consulta(dir_cons), where, args)


def entre_sociedades(dir_cons, grupo, anteriores=None):
    """Las facturas emitidas y recibidas entre sociedades del grupo, con lo que necesita el cruce intragrupo, y cuántas
    de ellas están anuladas (que no se cruzan). Devuelve {'E': (facturas, anuladas), 'R': (...)}.
    anteriores: {NIF anterior: NIF actual} de las sociedades del grupo que cambiaron de NIF (config.nif_anteriores). Lo
    que lleva el NIF anterior, como titular o como contraparte, cuenta como de la sociedad con su NIF de hoy."""
    actuales = {g.upper() for g in grupo}
    anteriores = {k.upper(): v.upper() for k, v in (anteriores or {}).items() if v.upper() in actuales}
    hoy = lambda n: anteriores.get(n, n)  # noqa: E731
    grupo = sorted(actuales | set(anteriores))
    marcas = ', '.join('?' * len(grupo))
    db = _consulta(dir_cons)
    out = {}
    try:
        for lib, letra in (('emitidas', 'E'), ('recibidas', 'R')):
            facturas, anuladas = [], 0
            for tit, otra, num, norm, fexp, per, base, cuota, total, isp, tipo, anulada in db.execute(
                    'SELECT UPPER(nif_soc), UPPER(nif), num, num_norm, expedicion, periodo_txt, base, cuota, total, '
                    'marca_isp, tipo, anulada FROM facturas NOT INDEXED WHERE libro = ? AND UPPER(nif_soc) IN (%s) AND '
                    'UPPER(nif) IN (%s) AND UPPER(nif_soc) <> UPPER(nif) ORDER BY rowid' % (marcas, marcas),
                    [lib] + grupo + grupo):  # mira todas las facturas: de un tirón, sin pasar por ningún índice
                tit, otra = hoy(tit), hoy(otra)
                if tit == otra:  # entre el NIF anterior y el de hoy de una misma sociedad: no es intragrupo
                    continue
                if anulada:
                    anuladas += 1
                    continue
                facturas.append({'titular': tit, 'otra': otra, 'num': num, 'norm': norm, 'fecha': _fecha(fexp),
                                 'periodo': per, 'base': base, 'cuota': cuota, 'total': total, 'isp': bool(isp),
                                 'tipo': tipo})
            out[letra] = (facturas, anuladas)
    finally:
        db.close()
    return out


# ------------------------------------------------------------------ en segundo plano
_en_marcha = threading.Lock()  # la puesta al día en segundo plano, si hay una


def preparar_en_segundo_plano(cfg):
    """Pone el índice al día en otro hilo (al abrir la ventana o al terminar una descarga), para que la primera
    consulta no tenga que esperar. Si ya hay una en marcha, no lanza otra. Los errores se callan: la consulta lo
    volverá a intentar y, si falla, lo dirá. Devuelve el hilo, o None si no ha hecho falta lanzarlo."""
    if not _en_marcha.acquire(blocking=False):
        return None

    def tarea():
        try:
            al_dia(X.carpeta_consolidado(cfg))
        except Exception:  # noqa: BLE001
            pass
        finally:
            _en_marcha.release()
    hilo = threading.Thread(target=tarea, name='indice-facturas', daemon=True)
    hilo.start()
    return hilo
