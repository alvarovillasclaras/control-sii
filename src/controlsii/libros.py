"""Lectura del libro de IVA exportado de cualquier programa contable (Excel o CSV).

Cada programa exporta con columnas distintas. Aquí se detecta la fila de cabecera (también si va en dos filas, con
columnas agrupadas), se propone qué columna es cada dato (número de factura, fecha, NIF, base, cuota…) y se guarda ese
«perfil» para reconocer el mismo formato la próxima vez sin preguntar. tests/formatos_erp.py reproduce las
exportaciones de los programas más usados (AEAT, A3, Sage, Holded, ContaSol, Odoo, Business Central, NetSuite y SAP).
"""
import csv
import hashlib
import io
import json
import os
import re
import unicodedata
from collections import Counter, OrderedDict, defaultdict
from datetime import date, datetime, timedelta
from functools import lru_cache

from controlsii import config as C
from controlsii.nif import normalizar as nif_norm

EXTENSIONES = ('.xlsx', '.xlsm', '.csv', '.txt', '.xls')
TOL = 0.02

# campo -> (etiqueta para el usuario, obligatorio, sinónimos; los primeros tienen prioridad). Se comparan normalizados
# (norm_cab): sin tildes, mayúsculas, puntos de abreviatura («N.I.F.») ni palabras vacías («de», «la»…).
CAMPOS = OrderedDict([
    ('numero', ('Nº de factura', True, [
        'identificacion de la factura numero', 'identificacion factura del expedidor serie numero',  # AEAT y Odoo
        'numero factura', 'num factura', 'n factura', 'no factura', 'nro factura', 'num fact', 'n fact', 'no fact',
        'nro fact', 'numero fra', 'num fra', 'n fra', 'no fra', 'serie y numero', 'invoice number', 'invoice no',
        'document number', 'document no', 'doc no', 'transaction number', 'transaction no', 'n documento',
        'no documento', 'numero documento', 'num documento', 'factura', 'invoice', 'transaction', 'documento',
        'referencia', 'numero', 'num', 'n'])),
    ('numero_proveedor', ('Nº de factura del proveedor (recibidas)', False, [
        'external document no', 'external document number', 'n documento externo', 'numero documento externo',
        'vendor ref no', 'vendor reference', 'vendor invoice no', 'vendor invoice number', 'supplier invoice number',
        'supplier invoice no', 'n factura proveedor', 'numero factura proveedor', 'factura proveedor', 'su factura',
        'sufactura', 'su referencia', 'reference'])),
    ('serie', ('Serie (si va aparte)', False, ['identificacion de la factura serie', 'serie', 'serie factura'])),
    ('fecha', ('Fecha de expedición', False, [
        'fecha expedicion', 'fecha factura', 'fecha emision', 'fecha fra', 'fecha fact', 'fecha expe', 'f factura',
        'f expedicion', 'f emision', 'f fra', 'fecha documento', 'fecha doc', 'expedition date', 'invoice date',
        'issue date', 'document date', 'doc date', 'date', 'fecha'])),
    ('fecha_contable', ('Fecha contable / registro', False, [
        'fecha contable', 'fecha registro', 'fecha de registro contable', 'fecha contabilizacion', 'fecha asiento',
        'fecha asien', 'f registro', 'f contable', 'f asiento', 'fecha recepcion', 'fecha operacion contable',
        'posting date', 'vat date', 'vat reporting date', 'tax point date', 'accounting date', 'gl date'])),
    ('nif', ('NIF de cliente / proveedor', True, [
        'nif destinatario identificacion', 'nif expedidor identificacion',  # AEAT y Odoo
        'nif', 'cif', 'nif cif', 'cif nif', 'cif dni', 'dni cif', 'nif dni', 'dni nif', 'nif proveedor', 'nif cliente',
        'cif proveedor', 'cif cliente', 'nif contraparte', 'nif tercero', 'nif emisor', 'nif destinatario',
        'nif expedidor', 'identificacion fiscal', 'vat registration', 'vat registration no', 'vat registration number',
        'vat reg no', 'entity tax reg number', 'tax reg number', 'tax registration number', 'tax id', 'tax number',
        'vat number', 'vat no', 'vat id', 'dni', 'identificador', 'identificacion', 'vat', 'nif iva'])),
    ('nif_ue', ('NIF-IVA de la UE (si va aparte)', False, [
        'cif europeo', 'nif europeo', 'nif intracomunitario', 'cif intracomunitario', 'nif comunitario'])),
    ('pais', ('País del NIF (si va aparte)', False, [
        'nif destinatario codigo pais', 'nif expedidor codigo pais', 'codigo pais', 'cod pais', 'country code',
        'country region code', 'pais', 'country'])),
    ('nombre', ('Nombre de cliente / proveedor', False, [
        'razon social', 'nombre destinatario', 'nombre expedidor', 'nombre razon social', 'nombre proveedor',
        'nombre cliente', 'nombre tercero', 'cliente deudor', 'proveedor acreedor', 'customer name', 'vendor name',
        'company name', 'nombre', 'proveedor', 'cliente', 'tercero', 'contraparte', 'denominacion', 'acreedor',
        'deudor', 'entidad', 'destinatario', 'expedidor', 'contacto', 'name', 'entity', 'customer', 'vendor',
        'supplier'])),
    ('base', ('Base imponible', True, [
        'base imponible', 'importe base', 'base iva', 'base imp', 'tax base', 'tax base amount', 'vat base',
        'base amount', 'net amount', 'taxable amount', 'taxable base', 'base', 'bi', 'b i', 'neto', 'net'])),
    ('cuota', ('Cuota de IVA', True, [
        'cuota iva repercutida', 'cuota iva soportado', 'cuota iva soportada', 'cuota iva', 'importe iva',
        'cuota repercutida', 'cuota soportada', 'iva repercutido', 'iva soportado', 'tax amount', 'vat amount',
        'output tax amount', 'input tax amount', 'output tax', 'input tax', 'cuota deducible', 'cuota', 'iva',
        'impuesto', 'importe', 'amount'])),
    ('recargo', ('Recargo de equivalencia (si va aparte)', False, [
        'cuota recargo eq', 'cuota recargo equivalencia', 'cuota recargo', 'importe recargo', 'recargo equivalencia',
        'rec eq', 'cuota re', 'importe re', 'ec amount', 'recargo', 'rec'])),
    ('tipo', ('Tipo de IVA (%)', False, ['tipo iva', '% iva', 'iva %', 'porcentaje iva', 'tipo impositivo', 'vat %',
                                         'tax %', 'tax rate', 'vat rate', 'tipo', 'tasa', '%'])),
    ('total', ('Total factura', False, [
        'total factura', 'importe total', 'total importe', 'total documento', 'total amount', 'amount including vat',
        'amount incl vat', 'gross amount', 'invoice total', 'total', 'liquido', 'importe'])),
    ('libro', ('Emitida / recibida (si va en una columna)', False, [
        'libro', 'emitida recibida', 'tipo libro', 'clase', 'tipo transaccion', 'tipo operacion', 'tipo movimiento',
        'tipo registro', 'tipo documento', 'transaction type'])),
    ('sociedad', ('Sociedad (si el fichero trae varias)', False, [
        'subsidiaria', 'sociedad', 'empresa', 'nif sociedad', 'nif empresa', 'nif titular', 'compania', 'titular',
        'nombre sociedad', 'nombre empresa', 'subsidiary', 'legal entity'])),
])
# la columna con el código de impuesto del programa (NetSuite, SAP, Business Central, Odoo…), para repartir el IVA por casillas
# (iva.py). No va en CAMPOS: la comparación no la necesita y no pregunta por ella. Si el programa la llama de otra forma, se dice en
# «Equivalencias»
CODIGO_IVA = ['codigo iva', 'cod iva', 'codigo impuesto', 'cod impuesto', 'codigo impuestos', 'indicador iva', 'indicador impuestos',
              'indicador impuesto', 'ind impuestos', 'ii', 'tax code', 'vat code', 'tax item', 'impuestos', 'taxes', 'clave iva',
              'vat prod posting group', 'grupo registro iva prod', 'grupo contable iva prod', 'grupo iva producto', 'vat posting group']
SI = {'si', 's', 'yes', 'y', 'true', 't', 'verdadero', 'x', '1'}  # una casilla marcada
FECHAS = ('fecha', 'fecha_contable')  # basta con una de las dos
SOLO_EXACTA = ('serie',)  # «No.Serie» de Business Central es un código de serie, no la serie de la factura
IMPORTES = ('base', 'cuota', 'recargo', 'total')

MULTIPLES = ('base', 'cuota', 'recargo')  # pueden ir en varias columnas (una por tipo de IVA) que se suman
EXCLUIR_MULTIPLES = ('retencion', 'irpf', 'recargo', 'total', 'tipo', 'exent', 'no sujet', 'porcentaje', 'autoliquid',
                     'intracomunitari', 'deducible', 'rectificad')
EXCLUIR_TOKENS = {'ce', 'isp', 'ue', 'aiv', 'non', 'ded'}  # autoliquidadas o no deducibles: no se suman a la cuota
FORMAS_JURIDICAS = {'s', 'l', 'u', 'a', 'sl', 'slu', 'sa', 'sau', 'slp', 'sll', 'scoop', 'coop', 'sc', 'cb', 'unipersonal',
                    'sociedad', 'limitada', 'anonima'}
PALABRAS_E = ('emitid', 'expedid', 'venta', 'repercutid', 'cliente', 'ingreso')
PALABRAS_R = ('recibid', 'compra', 'soportad', 'proveedor', 'gasto', 'acreedor')
INGLES_E = r'\b(sales?|customers?|credit memo|cash sale|cash refund|output tax|issued)\b'
INGLES_R = r'\b(purchases?|vendors?|suppliers?|bills?|bill credit|input tax|received)\b'
# NetSuite en español: «Factura», a secas, es la del proveedor (la de venta es «Factura de venta»)
NETSUITE_ES = {'factura': 'R', 'credito de factura': 'R', 'nota de credito': 'E'}
TIPOS_RECARGO = (0.052, 0.014, 0.005, 0.0175, 0.0062, 0.026)  # recargo de equivalencia (y los de antes de 2012)


# ------------------------------------------------------------------ utilidades
def norm_txt(s):
    return _norm_txt(str(s or ''))


@lru_cache(maxsize=32768)  # los mismos textos se miran muchas veces: nombres, tipos de documento, «0,00»…
def _norm_txt(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = s.replace('º', ' ').replace('°', ' ')
    s = re.sub(r'[^a-z0-9%]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


VACIAS_CAB = {'de', 'del', 'la', 'las', 'el', 'los', 'y', 'o', 'en', 'por', 'para', 'con', 'of', 'the', 'for'}


def norm_cab(s):
    """Un título de columna normalizado para compararlo con los sinónimos: «N.I.F.» = «NIF», «NºFact.» = «n fact»,
    «%IVA» = «% iva», «Fecha de expedición de la factura» = «fecha expedicion factura»."""
    s = str(s or '').replace('º', ' ').replace('°', ' ').replace('ª', ' ')
    s = re.sub(r'\b(?:[A-Za-z]\.){2,}', lambda m: m.group(0).replace('.', ''), s)
    t = norm_txt(s.replace('%', ' % '))
    return ' '.join(w for w in t.split() if w not in VACIAS_CAB)


SINONIMOS = OrderedDict((campo, (etiq, oblig, [norm_cab(s) for s in sins])) for campo, (etiq, oblig, sins) in CAMPOS.items())


def num_factura_norm(s):
    t = re.sub(r'[^A-Z0-9]', '', str(s or '').upper())
    return t.lstrip('0')


def importe(v):
    """Convierte importes de cualquier formato a float: 1.234,56 · 1,234.56 · -1234,5 · (1.234,56) · 1.234,56 € ·
    1.234,56- · '-1234.56 (NetSuite)."""
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lstrip("'").replace(' ', '').replace(' ', '').replace(' ', '').replace('€', '')
    s = s.replace('EUR', '')
    if not s or s in ('-', '--'):
        return None
    neg = s.startswith('(') and s.endswith(')')
    s = s.strip('()')
    if s.endswith('-'):
        neg, s = True, s[:-1]
    if ',' in s and '.' in s:
        if s.rfind(',') > s.rfind('.'):
            s = s.replace('.', '').replace(',', '.')
        else:
            s = s.replace(',', '')
    elif ',' in s:
        s = s.replace(',', '.') if s.count(',') == 1 else s.replace(',', '')
    elif s.count('.') > 1 or re.fullmatch(r'-?\d{1,3}(\.\d{3})+', s):
        s = s.replace('.', '')
    try:
        x = float(s)
    except ValueError:
        return None
    return -x if neg else x


def fecha(v, us=False, sin_anio=None):
    """Fecha de cualquier formato. us: la columna va como mes/día/año. sin_anio(día, mes): para las fechas que el
    programa da sin año («21/06»)."""
    if v is None or v == '':
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)) and 20000 < v < 80000:  # número de serie de Excel
        return date(1899, 12, 30) + timedelta(days=int(v))
    s = str(v).strip().lstrip("'")[:19]
    if re.fullmatch(r'\d{5}(\.0+)?', s) and 20000 < float(s) < 80000:  # número de serie de Excel, en un CSV
        return date(1899, 12, 30) + timedelta(days=int(float(s)))
    m = re.fullmatch(r'(\d{1,2})[/.-](\d{1,2})', s)
    if m and sin_anio is not None:
        return sin_anio(int(m.group(1)), int(m.group(2)))
    formatos = ('%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y', '%Y-%m-%d', '%Y/%m/%d', '%d/%m/%y', '%d-%m-%y', '%Y-%m-%d %H:%M:%S',
                '%d/%m/%Y %H:%M:%S', '%Y%m%d')
    if us:
        formatos = ('%m/%d/%Y', '%m/%d/%y') + formatos
    for f in formatos:
        try:
            return datetime.strptime(s if '%H' in f else s[:10], f).date()
        except ValueError:
            continue
    return None


def libro_de_texto(t):
    """'E', 'R' o None según lo que diga un texto: «Factura de venta», «IVA soportado», «Bill Credit»…"""
    t = norm_txt(t)
    if not t:
        return None
    e = any(p in t for p in PALABRAS_E) or bool(re.search(INGLES_E, t)) or t in ('e', 'emi', 'v')
    r = any(p in t for p in PALABRAS_R) or bool(re.search(INGLES_R, t)) or t in ('r', 'rec', 'c')
    if e != r:
        return 'E' if e else 'R'
    if not e and re.search(r'\binvoices?\b', t):  # «Invoice» a secas: factura de venta (NetSuite)
        return 'E'
    return None


TOTALES = ('total', 'totales', 'total general', 'suma', 'subtotal')
_RE_TOTAL = re.compile(r'(total|totales|subtotal|suma y sigue|suma|sumas)( |$)')


def es_fila_total(f, col):
    """¿Es una fila de totales o subtotales («TOTAL», «Total mes 11/2026», «Suma y sigue»…) y no una factura?"""
    if any(isinstance(v, str) and norm_txt(v) in TOTALES for v in f):
        return True
    i_nif = col.get('nif')
    if isinstance(i_nif, int) and i_nif < len(f) and f[i_nif] not in (None, ''):
        return False  # con NIF es una factura, aunque el nombre empiece por «Total»
    cand = {0} | {col[k] for k in ('numero', 'serie', 'fecha', 'fecha_contable') if isinstance(col.get(k), int)}
    return any(i < len(f) and isinstance(f[i], str) and _RE_TOTAL.match(norm_txt(f[i])) for i in cand)


def parece_nif(v):
    """¿Tiene pinta de NIF o NIF-IVA? (letras y cifras, de 8 a 15 caracteres; no un importe ni una cuenta)."""
    s = re.sub(r'[\s.\-/]', '', str(v or '')).upper()
    return 8 <= len(s) <= 15 and s.isalnum() and sum(c.isdigit() for c in s) >= 5 and any(c.isalpha() for c in s)


def _texto(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return '' if v is None else str(v).strip().lstrip("'").strip()


def sin_tipo_documento(t):
    """«Invoice #FV26-0101» o «Bill #TV-2026/4471» (NetSuite): el número, sin el tipo de documento delante."""
    m = re.match(r'^[A-Za-z][A-Za-z ]{1,30}#\s*(\S.*)$', t or '')
    return m.group(1).strip() if m else (t or '')


# ------------------------------------------------------------------ lectura de ficheros
MAX_MB = 200            # un libro de IVA de varios años ocupa unos pocos MB
MAX_FILAS = 1_000_000   # entre todas las hojas (el máximo de Excel es 1.048.576 por hoja)
MAX_COLUMNAS = 500


def _demasiado(que):
    return ValueError('%s: no parece un libro de IVA. Exporta solo las columnas y los años que necesitas.' % que)


def leer_tabla(ruta):
    """Devuelve una lista de hojas: [(nombre_hoja, filas)] con filas como listas de valores.
    Con tope de tamaño, filas y columnas: un fichero raro o dañado no debe agotar la memoria del ordenador."""
    if os.path.getsize(ruta) > MAX_MB * 1024 * 1024:
        raise _demasiado('El fichero ocupa más de %d MB' % MAX_MB)
    ext = os.path.splitext(ruta)[1].lower()
    if ext in ('.xlsx', '.xlsm'):
        import openpyxl
        wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
        hojas, total = [], 0
        try:
            for ws in wb.worksheets:
                ws.reset_dimensions()  # sin fiarse del tamaño que declara la hoja: se leen solo las celdas que hay
                filas = []
                for r in ws.iter_rows(values_only=True):
                    total += 1
                    if total > MAX_FILAS:
                        raise _demasiado('Tiene más de %s filas' % format(MAX_FILAS, ',').replace(',', '.'))
                    filas.append(list(r[:MAX_COLUMNAS]))
                hojas.append((ws.title, filas))
        finally:
            wb.close()
        return hojas
    if ext == '.xls':
        try:
            import xlrd
        except ImportError:
            raise ValueError('Es un Excel antiguo (.xls). Ábrelo y guárdalo como .xlsx (o .csv) en la misma carpeta.')
        wb = xlrd.open_workbook(ruta)
        if sum(s.nrows for s in wb.sheets()) > MAX_FILAS:
            raise _demasiado('Tiene más de %s filas' % format(MAX_FILAS, ',').replace(',', '.'))
        return [(s.name, [s.row_values(i)[:MAX_COLUMNAS] for i in range(s.nrows)]) for s in wb.sheets()]
    datos = open(ruta, 'rb').read()
    for enc in ('utf-8-sig', 'cp1252', 'latin-1'):
        try:
            txt = datos.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    muestra = txt[:20000]
    delim = max([';', ',', '\t', '|'], key=lambda d: muestra.count(d))
    filas = []
    for f in csv.reader(io.StringIO(txt), delimiter=delim):
        if len(filas) >= MAX_FILAS:
            raise _demasiado('Tiene más de %s filas' % format(MAX_FILAS, ',').replace(',', '.'))
        filas.append(f[:MAX_COLUMNAS])
    return [('CSV', filas)]


def _coincide(t, s):
    return t == s or t.startswith(s + ' ') or t.endswith(' ' + s)


def _puntuar_cabecera(fila):
    """Cuántas celdas de la fila parecen títulos de columna (sin contar dos veces el mismo título)."""
    vistos = set()
    for c in fila:
        t = norm_cab(c)
        if t and len(t) < 60 and t not in vistos and any(_coincide(t, s) for _, _, sins in SINONIMOS.values()
                                                          for s in sins):
            vistos.add(t)
    return len(vistos)


def buscar_cabecera(hojas):
    """(índice de hoja, índice de fila) de la cabecera más probable, mirando las 40 primeras filas de cada hoja."""
    mejor = (0, -1, -1)
    for ih, (_, filas) in enumerate(hojas):
        for i, f in enumerate(filas[:40]):
            p = _puntuar_cabecera(f)
            if p > mejor[0]:
                mejor = (p, ih, i)
    if mejor[0] < 3:
        return None
    return mejor[1], mejor[2]


def _tiene_libro(filas):
    """¿Tiene la hoja una cabecera reconocible y, debajo, alguna fila con importes?"""
    pos = buscar_cabecera([('', filas)])
    if pos is None:
        return False
    return any(sum(1 for v in f if isinstance(v, (int, float)) or (isinstance(v, str) and re.search(r'\d[.,]\d\d\b', v)))
               >= 2 for f in filas[pos[1] + 1:pos[1] + 400])


def hojas_con_libros(ruta):
    """Las hojas de un Excel que traen un libro (la AEAT, Odoo y A3ERP ponen emitidas y recibidas en hojas del mismo
    fichero). [None] si es una sola o si no se puede saber: entonces se lee la mejor hoja."""
    try:
        hojas = leer_tabla(ruta)
    except (OSError, ValueError):
        return [None]
    con = [nombre for nombre, filas in hojas if _tiene_libro(filas)]
    return con if len(con) > 1 else [None]


def _texto_celda(v):
    return '' if v is None else str(v).strip()


def es_subcabecera(cab, sig):
    """¿La fila «sig» completa la de títulos «cab»? Pasa cuando el programa agrupa columnas: arriba «NIF Destinatario»
    (celdas combinadas) y debajo «Tipo | Código País | Identificación»; las columnas sin grupo, solo arriba."""
    a = [_texto_celda(v) for v in cab]
    if not any(_texto_celda(v) for v in sig):
        return False
    if any(v not in (None, '') and (not isinstance(v, str) or len(v.strip()) > 60 or re.search(r'\d', v)) for v in sig):
        return False  # números, fechas o textos largos: es una fila de datos
    n = max(len(a), len(sig))
    a += [''] * (n - len(a))
    b = [_texto_celda(v) for v in sig] + [''] * (n - len(sig))
    bajo_hueco = sum(1 for x, y in zip(a, b) if y and not x)  # sigue un grupo combinado de arriba
    solo_arriba = sum(1 for x, y in zip(a, b) if x and not y)
    return bajo_hueco >= 1 and solo_arriba >= 1 and _puntuar_cabecera(b) >= 1


def unir_cabeceras(cab, sig):
    """Una sola fila de títulos: «grupo título» en las columnas agrupadas y el título de arriba en las demás."""
    a, b = [_texto_celda(v) for v in cab], [_texto_celda(v) for v in sig]
    n = max(len(a), len(b))
    a += [''] * (n - len(a))
    b += [''] * (n - len(b))
    out, grupo = [], ''
    for x, y in zip(a, b):
        if x and y:
            grupo = x
            out.append('%s %s' % (x, y))
        elif y:
            out.append('%s %s' % (grupo, y) if grupo else y)
        else:
            grupo = ''
            out.append(x)
    return out


def _es_tasa(t):
    """¿Es una columna de porcentaje («% IVA», «Tipo de recargo», «Tax Rate»)? No puede ser un importe. «Base 21 %»
    sí lo es: el % va detrás de un número (el importe a ese tipo)."""
    w = t.split()
    return any(x == '%' and (k == 0 or not re.fullmatch(r'\d+([.,]\d+)?', w[k - 1])) for k, x in enumerate(w)) or \
        bool(re.search(r'\b(tipo|porcentaje|rate|pct)\b', t))


def _no_deducible(t):
    """«Non-Ded. VAT Amount» (Business Central), «Cuota no deducible»: no es la cuota ni la base de la factura."""
    return 'no deducible' in t or 'non deductible' in t or {'non', 'ded'} <= set(t.split())


def _raiz(t):
    """«importe iva 1» → «importe iva»; «base 21 %» → «base»: para juntar las columnas de cada tipo de IVA."""
    return re.sub(r'(\s+(\d+([.,]\d+)?|%))+$', '', t).strip()


def proponer_columnas(cabecera):
    """Para cada campo, el índice de la columna que mejor encaja (o None). Primero los sinónimos de varias palabras
    (exactos y luego contenidos) y después los de una: «Fecha de expedición de la factura» gana a «Fecha»."""
    cols = [norm_cab(c) for c in cabecera]
    if _la_que_excluye(cabecera) is not None:
        cols[_la_que_excluye(cabecera)] = ''  # «Factura excluida del SII» no es el número de la factura
    asignadas, res = set(), {}

    def libre(i, campo):
        return i not in asignadas and cols[i] and not (campo in IMPORTES and _es_tasa(cols[i])) and \
            not (campo in ('base', 'cuota') and _no_deducible(cols[i])) and \
            not (campo == 'tipo' and 'cambio' in cols[i].split())  # «Tipo de cambio»: el de la moneda, no el del IVA

    for varias, exacta in ((True, True), (True, False), (False, True), (False, False)):
        for campo, (_, _, sins) in SINONIMOS.items():
            if campo in res or (not exacta and campo in SOLO_EXACTA):
                continue
            for s in sins:
                if (' ' in s) != varias or (not exacta and len(s) < 3):
                    continue
                i = next((i for i, c in enumerate(cols) if libre(i, campo) and
                          (c == s if exacta else re.search(r'(^| )' + re.escape(s) + r'( |$)', c))), None)
                if i is not None:
                    res[campo] = i
                    asignadas.add(i)
                    break
    # base, cuota y recargo en varias columnas (Base 21 %, Base 10 %…; Importe de IVA 1, 2 y 3): se suman todas
    for campo in MULTIPLES:
        if campo not in res:
            continue
        raiz = _raiz(cols[res[campo]])
        excluir = [x for x in EXCLUIR_MULTIPLES if x != campo]
        extra = []
        for i, c in enumerate(cols):
            if i in asignadas or not c or _es_tasa(c) or any(x in c for x in excluir) or EXCLUIR_TOKENS & set(c.split()):
                continue
            por_tipo = bool(re.search(r'\d|general|reducid', c))  # una columna por tipo, no la misma en otra moneda
            if por_tipo and (_raiz(c) == raiz or re.search(r'(^| )' + campo + r'( |$)', c)):
                extra.append(i)
        res[campo] = [res[campo]] + extra
        asignadas.update(extra)
    return res


def firma(cabecera):
    t = '|'.join(norm_txt(c) for c in cabecera if norm_txt(c))
    return hashlib.sha1(t.encode()).hexdigest()[:16]


def _la_que_excluye(cabecera):
    """La columna que, por su título, marca las facturas que no se envían al SII, o None: «Excluir de la exportación» (NetSuite), «Ignore in
    SII» (Business Central), «No enviar al SII»… No va en CAMPOS por lo mismo que la del código de IVA."""
    for i, c in enumerate(cabecera):
        t = set(norm_cab(c).split())
        if any(w.startswith(('exclui', 'exclud', 'ignor', 'omit')) for w in t) and t & {'sii', 'exportacion', 'export', 'envio', 'reporting'} or \
                'sii' in t and t & {'no', 'not'} and t & {'enviar', 'exportar', 'send', 'export'}:
            return i
    return None


# ------------------------------------------------------------------ perfiles (formatos ya conocidos)
def _ruta_perfiles():
    return os.path.join(C.DIR_APP, 'perfiles_libros.json')


def cargar_perfiles():
    try:
        with open(_ruta_perfiles(), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def guardar_perfil(fir, perfil):
    p = cargar_perfiles()
    p[fir] = perfil
    os.makedirs(C.DIR_APP, exist_ok=True)
    with open(_ruta_perfiles(), 'w', encoding='utf-8') as f:
        json.dump(p, f, ensure_ascii=False, indent=2)


def _ruta_libros_fichero():
    return os.path.join(C.DIR_APP, 'libros_ficheros.json')


def _clave_fichero(ruta, hoja=None):
    return os.path.normcase(os.path.abspath(ruta)) + ('#' + hoja if hoja else '')


def libro_recordado(ruta, hoja=None):
    try:
        with open(_ruta_libros_fichero(), encoding='utf-8') as f:
            return json.load(f).get(_clave_fichero(ruta, hoja))
    except (OSError, ValueError):
        return None


def recordar_libro(ruta, libro, hoja=None):
    try:
        with open(_ruta_libros_fichero(), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    d[_clave_fichero(ruta, hoja)] = libro
    os.makedirs(C.DIR_APP, exist_ok=True)
    with open(_ruta_libros_fichero(), 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


# ------------------------------------------------------------------ fechas del título del listado
MESES = {'ene': 1, 'jan': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'apr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'ago': 8, 'aug': 8,
         'sep': 9, 'set': 9, 'oct': 10, 'nov': 11, 'dic': 12, 'dec': 12}


def _fechas_en(texto):
    """Fechas completas de un texto de título: «16/12/2026», «01-11-2026», «01 Nov 2026»."""
    out = []
    for d, m, y in re.findall(r'\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b', texto):
        try:
            out.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass
    for d, mes, y in re.findall(r'\b(\d{1,2})\s+([A-Za-z]{3})[A-Za-z]*\.?\s+(\d{4})\b', texto):
        if mes.lower() in MESES:
            try:
                out.append(date(int(y), MESES[mes.lower()], int(d)))
            except ValueError:
                pass
    return out


# ------------------------------------------------------------------ análisis de un fichero
class Formato:
    """Resultado de analizar un fichero (o una hoja): dónde está la cabecera y qué columna es cada campo."""

    def __init__(self, ruta, hoja=None):
        self.ruta, self.hoja = ruta, hoja
        hojas = leer_tabla(ruta)
        if hoja is not None:
            hojas = [h for h in hojas if h[0] == hoja] or hojas
        self.hojas = hojas
        pos = buscar_cabecera(self.hojas)
        if pos is None:
            raise ValueError('No encuentro la fila de títulos (Nº factura, Fecha, NIF, Base, Cuota…).')
        self.ih, self.ifila = pos
        filas = self.hojas[self.ih][1]
        self.fila_titulos = self.ifila + 1  # para el usuario (la primera fila es la 1)
        self.encima = filas[:self.ifila]
        cab = filas[self.ifila]
        if self.ifila + 1 < len(filas) and es_subcabecera(cab, filas[self.ifila + 1]):
            cab = unir_cabeceras(cab, filas[self.ifila + 1])
            self.ifila += 1  # los datos empiezan debajo de la segunda fila de títulos
        self.cabecera = ['' if c is None else str(c).strip() for c in cab]
        self.firma, perfiles, i = firma(self.cabecera), cargar_perfiles(), _la_que_excluye(self.cabecera)
        if i is not None and self.firma not in perfiles:
            # el listado de siempre con la columna de las que no se envían al SII es el mismo formato: no hay que volver a preguntar por él
            self.firma = firma(self.cabecera[:i] + self.cabecera[i + 1:])
        perfil = perfiles.get(self.firma)
        self.conocido = perfil is not None
        self.mapa_libro = (perfil or {}).get('valores_libro', {})
        self.mapa_sociedad = (perfil or {}).get('valores_sociedad', {})  # valor normalizado -> NIF o '-'
        self.soc_por_valor = None
        self.signos = dict((perfil or {}).get('signos', {}))  # {'E': 1 | -1, 'R': 1 | -1, 'cuota_E': …}
        # lo que ha dicho la persona en «Equivalencias»: qué documentos son abonos (valor normalizado -> bool) y los títulos de la
        # columna con el código de IVA y de la que marca las que no se envían al SII ('' si no hay ninguna; None, si no lo ha dicho)
        self.abonos = dict((perfil or {}).get('abonos', {}))
        self.codigo_iva = (perfil or {}).get('codigo_iva')
        self.excluida = (perfil or {}).get('excluida')
        if perfil:
            self.columnas = {}
            for k, v in perfil['columnas'].items():
                ids = [i for i in map(self.columna_de, v if isinstance(v, list) else [v]) if i is not None]
                if ids:
                    self.columnas[k] = ids if isinstance(v, list) else ids[0]
            self.libro_defecto = perfil.get('libro')
        else:
            self.columnas = proponer_columnas(self.cabecera)
            self.libro_defecto = None
            self._revisar_columnas()
            if 'libro' not in self.columnas:
                i = self._columna_libro()
                if i is not None:
                    if self.columnas.get('tipo') == i:
                        del self.columnas['tipo']
                    self.columnas['libro'] = i
        self._tipos_de_netsuite()
        self._leer_titulo()
        self.fecha_us = self._fechas_us()

    # --- las columnas se guardan por su título: el orden puede cambiar si se cuela una vacía
    def _iguales(self, titulo):
        return [i for i, c in enumerate(self.cabecera) if norm_txt(c) == norm_txt(titulo)]

    def titulo_de(self, i):
        """El título con el que se guarda una columna. Si hay varias iguales, todas menos la última llevan su número: «Importe#1». Las que no
        tienen título, siempre."""
        titulo, iguales = self.cabecera[i], self._iguales(self.cabecera[i])
        return titulo if titulo and i == iguales[-1] else '%s#%d' % (titulo, iguales.index(i) + 1)

    def columna_de(self, titulo):
        """Dónde está la columna que se guardó con ese título (titulo_de), o None si ya no está."""
        m = re.fullmatch(r'(.*)#(\d+)', str(titulo), re.S)
        iguales = self._iguales(m.group(1)) if m else []
        if (len(iguales) > 1 or m and not m.group(1)) and 1 <= int(m.group(2)) <= len(iguales):
            return iguales[int(m.group(2)) - 1]
        return (self._iguales(titulo) or [None])[-1]

    # --- comprobaciones con los datos (solo para un formato nuevo: el guardado ya lo confirmó el usuario)
    def _ids(self, campo):
        v = self.columnas.get(campo)
        return [] if v is None else (v if isinstance(v, list) else [v])

    def _usadas(self):
        return {x for v in self.columnas.values() for x in (v if isinstance(v, list) else [v])}

    def _muestra(self):
        ids = self._ids('base') + self._ids('cuota')
        return [f for f in self.filas[:400] if any(v not in (None, '') for v in f) and not es_fila_total(f, self.columnas)
                and any(importe(f[i]) is not None for i in ids if i < len(f))]

    def _revisar_columnas(self):
        muestra = self._muestra()

        def valores(i):
            return [f[i] for f in muestra if i < len(f) and f[i] not in (None, '')]

        # el NIF: si la columna propuesta sale vacía o no tiene NIF (Holded: «NIF*» es el tipo de documento y el NIF
        # va en «Identificación»), la columna que sí los tenga
        i = self.columnas.get('nif')
        if muestra and i is not None:
            vals = valores(i)
            if len(vals) < len(muestra) * 0.5 or sum(1 for v in vals if parece_nif(v)) < len(vals) * 0.6:
                usadas = self._usadas() - {i}
                cands = sorted((j for j in range(len(self.cabecera)) if j not in usadas and j != i),
                               key=lambda j: (not re.search(r'ident|nif|cif|vat|tax|reg|dni', norm_cab(self.cabecera[j])), j))
                for j in cands:
                    vs = valores(j)
                    if len(vs) >= len(muestra) * 0.6 and sum(1 for v in vs if parece_nif(v)) >= len(vs) * 0.8:
                        self.columnas['nif'] = j
                        break
        # la columna «libro» propuesta por su título tiene que decir emitida o recibida (no un código: «Libro de IVA» = 1)
        i = self.columnas.get('libro')
        if i is not None:
            vals = {_texto(v) for v in valores(i)} - {''}
            if not vals or all(re.fullmatch(r'[\d.,]+', v) for v in vals) or not any(libro_de_texto(v) for v in vals):
                del self.columnas['libro']
        # sin «Nº de factura» pero con el del proveedor: es el número
        if 'numero' not in self.columnas and 'numero_proveedor' in self.columnas:
            self.columnas['numero'] = self.columnas.pop('numero_proveedor')

    def _columna_libro(self):
        """Una columna cuyos valores dicen si la factura es emitida o recibida (Venta/Compra, E/R…)."""
        usadas = self._usadas() - {self.columnas.get('tipo')}
        muestra = [f for f in self.filas[:500] if any(v not in (None, '') for v in f)]
        for i in range(len(self.cabecera)):
            if i in usadas:
                continue
            vals = [f[i] for f in muestra if i < len(f) and f[i] not in (None, '') and not isinstance(f[i], (int, float))]
            if len(vals) < max(2, len(muestra) * 0.9):
                continue
            libros = [libro_de_texto(v) for v in vals]
            if all(libros) and len(set(libros)) == 2:
                return i
        return None

    def _tipos_de_netsuite(self):
        """Los tipos de transacción de NetSuite en español que por sí solos no dicen si es una venta o una compra. Se le
        reconoce porque distingue «Factura de venta» de «Factura». No cambia lo que ya haya contestado la persona."""
        valores = {norm_txt(v) for v in self.valores_libro()}
        if {'factura', 'factura de venta'} <= valores | set(self.mapa_libro):
            for v in valores & set(NETSUITE_ES):
                self.mapa_libro.setdefault(v, NETSUITE_ES[v])

    def _leer_titulo(self):
        """El año de las fechas que vienen sin él («21/06» en a3ASESOR): el del título del listado o el del fichero."""
        textos = [str(v) for f in self.encima for v in f if isinstance(v, str)]
        textos += [os.path.basename(self.ruta), self.hoja or '']
        anios = sorted({int(a) for t in textos for a in re.findall(r'\b(19[89]\d|20\d\d)\b', t)})
        fechas = [d for t in textos for d in _fechas_en(t)]
        self.anio = anios[0] if len(anios) == 1 else None
        self.rango_titulo = (min(fechas), max(fechas)) if len(fechas) >= 2 else None

    def sin_anio(self, d, m):
        if self.anio:
            try:
                return date(self.anio, m, d)
            except ValueError:
                return None
        if self.rango_titulo:
            ini, fin = self.rango_titulo
            for y in range(ini.year, fin.year + 1):
                try:
                    x = date(y, m, d)
                except ValueError:
                    continue
                if ini <= x <= fin:
                    return x
        hoy = date.today()  # sin año en ningún sitio: los últimos doce meses
        try:
            x = date(hoy.year, m, d)
            return x if x <= hoy else date(hoy.year - 1, m, d)
        except ValueError:
            return None

    def _fechas_us(self):
        """¿Van las fechas como mes/día/año? (preferencia de usuario en NetSuite, SAP…): lo dice un día mayor que 12."""
        dm = md = False
        for k in FECHAS:
            for i in self._ids(k):
                for f in self.filas[:500]:
                    v = f[i] if i < len(f) else None
                    m = re.match(r'\s*(\d{1,2})/(\d{1,2})/(\d{2,4})\b', v) if isinstance(v, str) else None
                    if m:
                        dm = dm or int(m.group(1)) > 12
                        md = md or int(m.group(2)) > 12
        return md and not dm

    def fecha(self, v):
        return fecha(v, self.fecha_us, self.sin_anio)

    @property
    def filas(self):
        return self.hojas[self.ih][1][self.ifila + 1:]

    @property
    def nombre_fuente(self):
        return os.path.basename(self.ruta) + (' · ' + self.hoja if self.hoja else '')

    def faltan(self):
        f = [k for k, (_, oblig, _) in CAMPOS.items() if oblig and k not in self.columnas]
        if not any(k in self.columnas for k in FECHAS):
            f.append('fecha')
        return f

    def _claves(self, f):
        """{(nº, NIF)} con los que la factura de una fila puede estar en el SII: con su número, con la serie delante o con
        el número del proveedor."""
        def dato(campo):
            i = self.columnas.get(campo)
            return _texto(f[i]) if isinstance(i, int) and i < len(f) else ''
        nif = nif_norm(dato('nif') or dato('nif_ue'))
        numero = sin_tipo_documento(dato('numero'))
        nums = [numero, sin_tipo_documento(dato('numero_proveedor'))] + ([dato('serie') + numero] if numero else [])
        return frozenset((num_factura_norm(n), nif) for n in nums if num_factura_norm(n)) if nif else frozenset()

    def segun_el_sii(self, campo, indice):
        """Qué es cada valor de la columna «campo» ('libro': emitida o recibida; 'sociedad': de quién es), buscando sus
        facturas en el SII. Los nombres cambian (NetSuite llama «Factura» a la del proveedor; una sociedad puede tener otra
        denominación en Hacienda); las facturas, no. Sin columna «libro», dice qué es el fichero entero (el valor '').
        Lo que ya dice el propio texto («Repercutido») no se mira: hay programas que ponen también en el libro de emitidas
        las compras con inversión del sujeto pasivo, que en el SII son recibidas.
        indice: las facturas del SII por número y contraparte (cruce.indice_facturas).
        Devuelve {valor: ('E', 'R' o el NIF de la sociedad, cuántas facturas lo dicen, cuántas tiene)}, solo de los que
        se ven claros: lo dice al menos una de cada cuatro y más del doble que cualquier otra cosa."""
        i = self.columnas.get(campo)
        if not indice or (i is None and campo != 'libro'):
            return {}
        sabidos = {v for v in self.valores_libro() if libro_de_texto(v) or 'auto' in norm_txt(v)} if campo == 'libro' else ()
        bases = defaultdict(lambda: defaultdict(float))  # valor -> {claves de la factura: su base, sumadas sus líneas}
        for f in self.filas:
            v = str(f[i]).strip() if i is not None and i < len(f) and f[i] not in (None, '') else ''
            if (v or i is None) and v not in sabidos and not es_fila_total(f, self.columnas):
                claves = self._claves(f)
                if claves:
                    bases[v][claves] += sum(importe(f[x]) or 0 for x in self._ids('base') if x < len(f))
        out = {}
        for v, facturas in bases.items():
            cuenta = Counter()
            for claves, base in facturas.items():
                # de quién es: también con el mismo importe, que dos sociedades pueden numerar igual (1, 2, 3…) las del
                # mismo cliente
                cuenta.update({r['libro'] if campo == 'libro' else r['NIF_Titular'] for k in claves for r in indice.get(k, ())
                               if campo == 'libro' or abs(abs(r['base']) - abs(base)) <= TOL})
            (que, n), (_, otro) = (cuenta.most_common(2) + [(None, 0)] * 2)[:2]
            if n and n * 4 >= len(facturas) and n > otro * 2:
                out[v] = (que, n, len(facturas))
        return out

    def asignar_sociedades(self, sociedades, indice=None):
        """Valores de la columna «Sociedad» -> NIF de una sociedad configurada, '-' (no es nuestra) o None (no se sabe).
        Lo dicen, por este orden, el NIF, sus facturas en el SII (indice: función que devuelve el de segun_el_sii) y el
        parecido del nombre. Devuelve {valor: (destino, nº de filas, automático)}."""
        i = self.columnas.get('sociedad')
        if i is None:
            return {}
        cuenta = defaultdict(int)
        for f in self.filas:
            v = str(f[i]).strip() if i < len(f) and f[i] not in (None, '') else ''
            if v and norm_txt(v) not in ('total', 'totales'):
                cuenta[v] += 1
        nifs = {s['nif'] for s in sociedades}
        out, segun = {}, None
        for v, n in cuenta.items():
            guardado = self.mapa_sociedad.get(norm_txt(v))
            if guardado and (guardado == '-' or guardado in nifs):
                out[v] = (guardado, n, False)
                continue
            if segun is None:  # solo si hay alguna sin confirmar: recorre el fichero entero
                segun = self.segun_el_sii('sociedad', indice() if indice else None)
            quien = nif_norm(v) if nif_norm(v) in nifs else segun.get(v, (None,))[0]
            out[v] = (quien if quien in nifs else sociedad_probable(v, sociedades), n, True)
        self.soc_por_valor = {v: d for v, (d, _, _) in out.items()}
        return out

    def _de_libro(self, f, lb, libro):
        if libro == 'columna':
            v = self.columnas['libro']
            return v < len(f) and libro_de_valor(self, f[v]) == lb
        return libro == lb

    def signo(self, lb, libro):
        """1 o -1: cómo vienen las facturas de ese libro en el fichero (mayoría de líneas, de todas las sociedades)."""
        if lb in self.signos:
            return self.signos[lb]
        ids = self._ids('total') or self._ids('base')
        pos = neg = 0
        for f in self.filas:
            if es_fila_total(f, self.columnas) or not self._de_libro(f, lb, libro):
                continue
            t = sum(importe(f[x]) or 0 for x in ids if x < len(f))
            if abs(t) > TOL:
                pos += t > 0
                neg += t < 0
        s = -1 if neg > pos * 1.5 else 1
        if pos + neg >= 20:
            self.signos[lb] = s  # con suficientes líneas, se recuerda para los demás ficheros del mismo formato
        return s

    def signo_cuota(self, lb, libro):
        """-1 si la cuota viene con el signo contrario al de la base (NetSuite da la de las emitidas en negativo)."""
        return self._contrario('cuota_' + lb, 'base', 'cuota', lb, libro)

    def signo_base(self, lb, libro):
        """-1 si la base viene con el signo contrario al del total. Pasa si el fichero sale de los apuntes contables: el
        ingreso o el gasto y su IVA van a un lado, y el cliente o el proveedor al otro."""
        return self._contrario('base_' + lb, 'total', 'base', lb, libro)

    def _contrario(self, clave, uno, otro, lb, libro):
        """-1 si los importes de «otro» vienen con el signo contrario a los de «uno» en la mayoría de las líneas."""
        if clave in self.signos:
            return self.signos[clave]
        iguales = opuestos = 0
        for f in self.filas:
            if es_fila_total(f, self.columnas) or not self._de_libro(f, lb, libro):
                continue
            a, b = (sum(importe(f[x]) or 0 for x in self._ids(k) if x < len(f)) for k in (uno, otro))
            if abs(a) > TOL and abs(b) > TOL:
                iguales += (a > 0) == (b > 0)
                opuestos += (a > 0) != (b > 0)
        s = -1 if opuestos > iguales * 1.5 else 1
        if iguales + opuestos >= 20:
            self.signos[clave] = s
        return s

    def valores_libro(self):
        """Valores distintos de la columna «libro» con su libro: {valor: 'E' | 'R' | '-' | None (no se sabe)}."""
        i = self.columnas.get('libro')
        if i is None:
            return {}
        out = {}
        for f in self.filas:
            v = str(f[i]).strip() if i < len(f) and f[i] not in (None, '') else ''
            if v and v not in out and norm_txt(v) not in ('total', 'totales', 'suma'):
                out[v] = self.mapa_libro.get(norm_txt(v)) or libro_de_texto(v)
        return out

    def nombre_columnas(self, campo):
        i = self.columnas.get(campo)
        if i is None:
            return ''
        return ' + '.join('«%s»' % self.cabecera[x] for x in (i if isinstance(i, list) else [i]))

    def ejemplo(self, campo, n=3):
        i = self.columnas.get(campo)
        if i is None:
            return []
        ids = i if isinstance(i, list) else [i]
        vals = []
        for f in self.filas:
            v = [f[x] for x in ids if x < len(f) and f[x] not in (None, '')]
            if v:
                vals.append(v[0] if len(v) == 1 else ' + '.join(str(x) for x in v))
            if len(vals) >= n:
                break
        return vals

    def libro_detectado(self, indice=None):
        """'E', 'R', 'columna' (va en una columna) o None si no se sabe. Lo dicen el título, el nombre del fichero o las
        columnas; si no, sus facturas en el SII (indice: función que devuelve el de segun_el_sii)."""
        if 'libro' in self.columnas:
            return 'columna'
        dicho = libro_recordado(self.ruta, self.hoja)
        if dicho not in ('E', 'R'):  # «columna», si antes lo decía una que ya no se usa
            dicho = self.libro_del_titulo()
        if dicho:
            return dicho
        segun = self.segun_el_sii('libro', indice() if indice else None).get('')
        return segun[0] if segun else self.libro_defecto

    def libro_del_titulo(self):
        """'E' o 'R' según el nombre de la hoja o del fichero, o los títulos de las columnas; None si no lo dicen."""
        for t in ([self.hoja] if self.hoja else []) + [os.path.splitext(os.path.basename(self.ruta))[0],
                                                         self.hojas[self.ih][0]]:
            lb = libro_de_texto(t)
            if lb:
                return lb
        cab = ' '.join(norm_txt(c) for c in self.cabecera)
        e = sum(p in cab for p in ('cliente', 'repercutid', 'destinatario', 'customer', 'output tax'))
        r = sum(p in cab for p in ('proveedor', 'soportad', 'deducible', 'emisor', 'acreedor', 'expedidor', 'vendor',
                                   'supplier', 'input tax'))
        if e != r:
            return 'E' if e > r else 'R'
        return None

    def guardar(self, libro=None):
        perfil = {'columnas': {k: ([self.titulo_de(x) for x in i] if isinstance(i, list) else self.titulo_de(i))
                               for k, i in self.columnas.items()},
                  'ejemplo_fichero': os.path.basename(self.ruta), 'guardado': date.today().isoformat()}
        if libro in ('E', 'R'):
            self.libro_defecto = libro
        if self.libro_defecto:
            perfil['libro'] = self.libro_defecto
        if self.mapa_libro:
            perfil['valores_libro'] = self.mapa_libro
        if self.mapa_sociedad:
            perfil['valores_sociedad'] = self.mapa_sociedad
        if self.signos:
            perfil['signos'] = self.signos
        if self.abonos:
            perfil['abonos'] = self.abonos
        if self.codigo_iva is not None:
            perfil['codigo_iva'] = self.codigo_iva
        if self.excluida is not None:
            perfil['excluida'] = self.excluida
        guardar_perfil(self.firma, perfil)


def _nombre_clave(t):
    return ' '.join(w for w in norm_txt(t).split() if w not in FORMAS_JURIDICAS)


VACIAS = {'de', 'del', 'la', 'las', 'los', 'el', 'y', 'e'}
ABREVIATURAS = [(r'\bc e\b', 'compania energetica'), (r'\bcia\b', 'compania'), (r'\bcomp\b', 'compania'),
                (r'\bsdad\b', 'sociedad'), (r'\bhnos\b', 'hermanos')]


def _palabras(t):
    t = norm_txt(t)
    for a, b in ABREVIATURAS:
        t = re.sub(a, b, t)
    out = set()
    for w in t.split():
        if w in FORMAS_JURIDICAS or w in VACIAS:
            continue
        out.add(w[:-1] if len(w) > 4 and w.endswith('s') else w)
    return out


def parecido_nombre(a, b):
    """0..1: palabras en común entre dos nombres de sociedad (sin forma jurídica, abreviaturas ni plurales)."""
    pa, pb = _palabras(a), _palabras(b)
    if not pa or not pb:
        return 0.0
    return len(pa & pb) / len(pa | pb)


def sociedad_probable(valor, sociedades):
    """NIF de la sociedad a la que se refiere el valor (NIF o nombre), o None si no está claro."""
    if valor in (None, ''):
        return None
    for s in sociedades:
        if es_de_sociedad(valor, s):
            return s['nif']
    notas = sorted(((parecido_nombre(valor, s.get('nombre', '')), s['nif']) for s in sociedades), reverse=True)
    if notas and notas[0][0] >= 0.6 and (len(notas) == 1 or notas[0][0] - notas[1][0] >= 0.2):
        return notas[0][1]
    return None


def es_de_sociedad(valor, sociedad):
    """¿El valor de la columna «Sociedad» (NIF o nombre) es esta sociedad? sociedad: {'nif', 'nombre'}."""
    if valor in (None, ''):
        return False
    if nif_norm(valor) == sociedad['nif']:
        return True
    a, b = _nombre_clave(valor), _nombre_clave(sociedad.get('nombre', ''))
    if not a or not b:
        return False
    corto, largo = sorted((a, b), key=len)
    return a == b or (len(corto) >= 6 and largo.startswith(corto))


def libro_de_valor(fmt, v):
    """'E', 'R', '-' (no es una factura: se ignora) o None (no se sabe)."""
    return fmt.mapa_libro.get(norm_txt(v)) or libro_de_texto(v)


_ABONO = re.compile(r'credit|abono|rectificativ|refund|devoluci|corrective')


def es_abono(fmt, v):
    """¿Es un abono ese tipo de documento? Lo que haya dicho la persona o, si no, lo que diga su nombre."""
    n = norm_txt(v)
    return fmt.abonos.get(n, bool(_ABONO.search(n)))


def _es_etiqueta(numero):
    """«IVA 21,00% VENTAS (NACIONAL) - CRITERIO DEVENGO» (Sage 50): el título de un subtotal, no un nº de factura."""
    return len(numero) > 30 or len(re.findall(r'[^\W\d_]{2,}', numero)) >= 3


def _separar_recargo(ls):
    """El recargo de equivalencia en su propia línea con la base repetida (SAP, NetSuite): su cuota es recargo y su base
    no se suma otra vez."""
    if len(ls) < 2:
        return
    for l in ls:
        b, c = l['base'], l['cuota']
        if abs(b) <= TOL or abs(c) <= TOL or not any(abs(c / b - t) <= 0.0006 for t in TIPOS_RECARGO):
            continue
        if any(o is not l and abs(o['base'] - b) <= TOL and abs(o['cuota']) > TOL and abs(o['cuota'] / o['base'] - c / b) > 0.01
               for o in ls):
            l['recargo'] += c
            l['base_recargo'] = b
            l['cuota'] = l['base'] = 0.0


def columna_codigo(fmt):
    """La columna con el código de impuesto del programa, o None si el libro no lo trae: la que haya dicho la persona o, si no, la que lo
    parezca por su título."""
    if fmt.codigo_iva is not None:
        return fmt.columna_de(fmt.codigo_iva) if fmt.codigo_iva else None
    usadas = {i for k, v in fmt.columnas.items() if k != 'tipo' for i in (v if isinstance(v, list) else [v])}
    cab = {i: norm_cab(c) for i, c in enumerate(fmt.cabecera) if c and i not in usadas}
    for s in CODIGO_IVA:
        for i, c in cab.items():
            if c == s and any(re.search(r'[A-Za-z]', _texto(f[i])) for f in fmt.filas[:400] if i < len(f)):
                return i
    return None


def columna_excluida(fmt):
    """La columna que marca las facturas que no se envían al SII, o None si el libro no la trae: la que haya dicho la persona o, si no, la
    que lo parezca por su título."""
    if fmt.excluida is not None:
        return fmt.columna_de(fmt.excluida) if fmt.excluida else None
    return _la_que_excluye(fmt.cabecera)


def marcada(v):
    """¿Dice que sí una casilla? «Sí», «Yes», «T», «X», 1, VERDADERO, una marca de verificación…"""
    return norm_txt(_texto(v)) in SI or any(c in '✓✔☑' for c in str(v))


def mes_iva(l):
    """'2026/11': el mes en el que cuenta una línea para el IVA. En las emitidas, el de la factura; en las recibidas, el de su registro."""
    d = (l['fecha'] if l['libro'] == 'E' and l['fecha_real'] else l['f_contab']) or l['fecha']
    return '%04d/%02d' % (d.year, d.month) if d else ''


def _pares(f, col):
    """[(base, cuota, recargo)] de una fila que lleva una columna de cada por tipo de IVA («Base 1», «Importe de IVA 1», «Base 2»…).
    None si no las lleva o si no se corresponden (cada cuota tiene que ser un tipo legal de su base)."""
    bases, cuotas, recargos = (col.get(k) for k in ('base', 'cuota', 'recargo'))
    if not isinstance(bases, list) or not isinstance(cuotas, list) or len(bases) != len(cuotas) or len(bases) < 2:
        return None
    if not isinstance(recargos, list) or len(recargos) != len(bases):
        recargos = [None] * len(bases)
    dato = lambda i: (importe(f[i]) or 0.0) if i is not None and i < len(f) else 0.0  # noqa: E731
    out = [(dato(b), dato(c), dato(r)) for b, c, r in zip(bases, cuotas, recargos)]
    if any(abs(c) > 0.02 and min(abs(c - b * t / 100) for t in (2, 4, 5, 7.5, 10, 12, 21)) > 0.05 for b, c, _ in out):
        return None
    return [x for x in out if any(x)]


def _partes(ls):
    """Las líneas de una factura, para el IVA. El recargo de equivalencia que viene en su propia línea se une a la de su base."""
    out = []
    for l in ls:
        for b, c, r in l.get('pares') or [(l['base'], l['cuota'], l['recargo'])]:
            if b or c or r:
                out.append({'codigo': l['codigo'], 'base': b, 'cuota': c, 'recargo': r, 'base_recargo': l.get('base_recargo', b) if r else 0.0})
    for p in [p for p in out if p['recargo'] and not p['base'] and not p['cuota']]:
        suya = next((q for q in out if q['base'] and q['base'] == p['base_recargo'] and not q['recargo']), None)
        if suya:
            suya.update(recargo=p['recargo'], base_recargo=p['base_recargo'])
            out.remove(p)
    return out


def lineas_de(fmt):
    """Las filas del fichero que llevan importes, ya entendidas, sean de la sociedad que sean: ([(nº de fila, fila, base, cuota, recargo,
    total, número, número del proveedor, los demás datos)], cuántas se quedan fuera por no llevar número). Se mira una vez: el libro de
    un grupo se lee una vez por sociedad."""
    col, i_excluida = fmt.columnas, columna_excluida(fmt)
    k = repr((sorted(col.items()), i_excluida))
    if getattr(fmt, '_lineas', (None,))[0] == k:
        return fmt._lineas[1]

    def celda(f, k):
        i = col.get(k)
        if isinstance(i, list):
            i = i[0]
        return f[i] if i is not None and i < len(f) else None

    def suma(f, k):
        ids = col.get(k)
        if ids is None:
            return None
        vals = [importe(f[i]) for i in (ids if isinstance(ids, list) else [ids]) if i < len(f)]
        vals = [v for v in vals if v is not None]
        return sum(vals) if vals else None

    claves_cab = {norm_txt(c) for c in fmt.cabecera if norm_txt(c)}
    out, sin_num = [], 0
    anterior = None  # la línea de encima: las siguientes de la misma factura pueden dejar en blanco sus datos
    for n, f in enumerate(fmt.filas, start=fmt.ifila + 2):
        if not any(v not in (None, '') for v in f) or es_fila_total(f, col):
            anterior = None
            continue
        base, cuota, recargo = suma(f, 'base'), suma(f, 'cuota'), suma(f, 'recargo')
        total = importe(celda(f, 'total'))
        if base is None and cuota is None and total is None and recargo is None:
            # sin importes: la fila de tipos de dato de la AEAT, un grupo, la cabecera repetida… u otra tabla (un resumen)
            if _puntuar_cabecera(f) >= 3 and not {norm_txt(v) for v in f if norm_txt(v)} <= claves_cab:
                break
            anterior = None
            continue
        numero = sin_tipo_documento(_texto(celda(f, 'numero')))
        num_prov = sin_tipo_documento(_texto(celda(f, 'numero_proveedor')))
        datos = {'serie': _texto(celda(f, 'serie')), 'nif': _texto(celda(f, 'nif')) or _texto(celda(f, 'nif_ue')),
                 'pais': _texto(celda(f, 'pais')), 'fx': celda(f, 'fecha'), 'fc': celda(f, 'fecha_contable'),
                 'nombre': _texto(celda(f, 'nombre')), 'libro': celda(f, 'libro'), 'sociedad': celda(f, 'sociedad'),
                 'excluida': f[i_excluida] if i_excluida is not None and i_excluida < len(f) else None}
        if not numero and not num_prov:
            if anterior is None:
                sin_num += 1
                continue
            # otra línea (otro tipo de IVA) de la factura de arriba, con el número y los demás datos en blanco
            numero, num_prov, suyos = anterior
            datos = {k: v if v not in (None, '') else suyos[k] for k, v in datos.items()}
        elif not datos['nif'] and fmt.fecha(datos['fx']) is None and fmt.fecha(datos['fc']) is None and \
                _es_etiqueta(numero or num_prov):
            anterior = None
            continue
        anterior = numero, num_prov, datos
        out.append((n, f, base, cuota, recargo, total, numero, num_prov, datos))
    fmt._lineas = k, (out, sin_num)
    return out, sin_num


def extraer(fmt, libro, sociedad, con_partes=False):
    """Facturas del fichero, ya agrupadas (una por nº de factura y NIF). libro: 'E', 'R' o 'columna'.
    sociedad: {'nif', 'nombre'}; si el fichero trae una columna de sociedad, solo se leen sus filas.
    con_partes (para el IVA): cada factura lleva además sus líneas («partes»: código de impuesto, base, cuota y recargo), su mes
    y lo que dice la columna de emitida o recibida («documento»: «Nota de crédito»…). Devuelve (facturas, avisos)."""
    col = fmt.columnas
    nif_titular = sociedad['nif']
    signo_cuota = {lb: fmt.signo_cuota(lb, libro) for lb in 'ER'}  # una vez: recorren el fichero entero
    signo_base = {lb: fmt.signo_base(lb, libro) for lb in 'ER'}
    lineas, avisos = [], []
    i_codigo = columna_codigo(fmt) if con_partes else None
    otras = ignoradas = autofacturas = 0
    desconocidos = defaultdict(int)
    del_fichero, sin_num = lineas_de(fmt)
    for n, f, base, cuota, recargo, total, numero, num_prov, datos in del_fichero:
        if 'sociedad' in col:
            v = datos['sociedad']
            if fmt.soc_por_valor is not None:
                propia = fmt.soc_por_valor.get(str(v).strip() if v is not None else '') == nif_titular
            else:
                propia = es_de_sociedad(v, sociedad)
            if not propia:
                otras += 1
                continue
        lb = libro if libro in ('E', 'R') else libro_de_valor(fmt, datos['libro'])
        if lb == '-':
            ignoradas += 1
            continue
        if lb is None:
            desconocidos[str(datos['libro'] or '(vacío)')] += 1
            continue
        nif = nif_norm(datos['nif'])
        pais = datos['pais'].upper()
        if nif and pais and pais != 'ES' and len(pais) == 2 and not nif.startswith(pais):
            nif = pais + nif  # Odoo: «Identificación» sin el prefijo y el país aparte
        if nif and nif == nif_titular:
            autofacturas += 1  # autofactura, con los datos de la propia empresa (Business Central)
            continue
        if lb == 'R' and num_prov:
            num, alt = num_prov, numero  # en recibidas vale el número del proveedor (no el interno)
        else:
            num, alt = numero or num_prov, num_prov if numero else ''
            if datos['serie'] and numero and not numero.startswith(datos['serie']):
                num = datos['serie'] + numero
        pares = _pares(f, col) if con_partes else None
        if cuota is not None and signo_cuota[lb] < 0:
            cuota = -cuota
            pares = pares and [(b, -c, r) for b, c, r in pares]
        if signo_base[lb] < 0:  # se dejan como el total, que es el que dice cómo viene la factura
            base, cuota, recargo = (None if x is None else -x for x in (base, cuota, recargo))
            pares = pares and [(-b, -c, -r) for b, c, r in pares]
        fx, fc = fmt.fecha(datos['fx']), fmt.fecha(datos['fc'])
        linea = {'fila': n, 'libro': lb, 'numero': num, 'numero_alt': alt, 'fecha': fx or fc, 'f_contab': fc,
                 'fecha_real': fx is not None, 'nif': nif, 'nombre': datos['nombre'], 'base': base or 0.0,
                 'cuota': cuota or 0.0, 'recargo': recargo or 0.0, 'total': total, 'documento': _texto(datos['libro']),
                 'excluida': marcada(datos['excluida'])}
        if con_partes:
            linea['pares'], linea['codigo'] = pares, _texto(f[i_codigo]) if i_codigo is not None and i_codigo < len(f) else ''
        lineas.append(linea)
    if sin_num:
        avisos.append('%d fila(s) con importes pero sin nº de factura (totales o subtotales): no se han tenido en cuenta.' % sin_num)
    for v, k in desconocidos.items():
        avisos.append('%d fila(s) con «%s» en la columna «%s»: no sé si son emitidas o recibidas y no se han leído.' % (
            k, v, fmt.cabecera[col['libro']]))
    if ignoradas:
        avisos.append('%d fila(s) que no son facturas (según tu indicación) no se han leído.' % ignoradas)
    if autofacturas:
        avisos.append('%d línea(s) de autofacturas (con el NIF de la propia sociedad) no se han leído: en el SII va la '
                      'factura del proveedor.' % autofacturas)
    sin_fecha = sum(1 for l in lineas if l['fecha'] is None)
    if sin_fecha:
        avisos.append('%d línea(s) sin fecha reconocible.' % sin_fecha)

    grupos = OrderedDict()
    for l in lineas:
        k = (l['libro'], num_factura_norm(l['numero']), l['nif'])
        if con_partes:  # el abono puede llevar el número de su factura: cada mes y cada documento, por su lado
            k += (mes_iva(l), l['documento'])
        grupos.setdefault(k, []).append(l)
    facturas = []
    for (lb, norm, nif, *aparte), ls in grupos.items():
        _separar_recargo(ls)
        base = round(sum(l['base'] for l in ls), 2)
        cuota = round(sum(l['cuota'] for l in ls), 2)
        recargo = round(sum(l['recargo'] for l in ls), 2)
        totales = [l['total'] for l in ls if l['total'] is not None]
        esperado = base + cuota + recargo
        if totales:
            # el total puede venir por línea (se suma), repetido en cada línea (se toma una vez) o acumulado
            cands = [round(sum(totales), 2), round(totales[0], 2), round(totales[-1], 2)]
            total = min(cands, key=lambda t: abs(t - esperado))
        else:
            total = round(esperado, 2)
        facturas.append({'nif_tit': nif_titular, 'libro': lb, 'numero': ls[0]['numero'], 'norm': norm, 'nif': nif,
                         'numero_alt': ls[0]['numero_alt'], 'nombre': ls[0]['nombre'], 'fecha': ls[0]['fecha'],
                         'f_contab': ls[0]['f_contab'], 'fecha_real': ls[0]['fecha_real'], 'base': base, 'cuota': cuota,
                         'recargo': recargo, 'total': total, 'total_real': bool(totales), 'lineas': len(ls),
                         'excluida': all(l['excluida'] for l in ls),  # si solo lo está una línea, la factura sí se envía
                         'origen': '%s (fila %d)' % (fmt.nombre_fuente, ls[0]['fila'])})
        if con_partes:
            facturas[-1]['mes'], facturas[-1]['documento'] = aparte
            facturas[-1]['partes'] = _partes(ls)
    # signo: hay programas que dan las compras (o las ventas) en negativo. Se decide con el fichero entero
    # (todas las sociedades y meses), no con las pocas facturas de una sociedad, y se guarda en el formato.
    for lb in ('E', 'R'):
        if fmt.signo(lb, libro) < 0:
            for x in facturas:
                if x['libro'] == lb:
                    x['base'], x['cuota'], x['recargo'], x['total'] = -x['base'], -x['cuota'], -x['recargo'], -x['total']
                    for p in x.get('partes') or []:
                        for k in ('base', 'cuota', 'recargo', 'base_recargo'):
                            p[k] = -p[k]
            if any(x['libro'] == lb for x in facturas):
                avisos.append('Las %s vienen en negativo: se ha cambiado el signo para compararlas con el SII.' % (
                    'emitidas' if lb == 'E' else 'recibidas'))
    if otras and not facturas:
        avisos.append('Ninguna fila es de %s (%d de otras sociedades).' % (sociedad.get('nombre') or nif_titular, otras))
    return facturas, avisos


def quitar_autorrepercutidas(facturas):
    """Las autorrepercusiones del IVA de compras con inversión del sujeto pasivo (intracomunitarias, obras…) que algunos
    programas ponen también en el libro de emitidas (Sage 50, SAP): misma contraparte, número e importes que una
    recibida. En el SII solo van en recibidas, así que no se comparan con las emitidas.
    Devuelve (las demás facturas, {NIF de la sociedad: cuántas se han quitado})."""
    def claves(x):
        nums = {x['norm'], num_factura_norm(x.get('numero_alt'))} - {''}
        return {(x['nif_tit'], x['nif'], n, round(abs(x['base']), 2), round(abs(x['cuota']), 2)) for n in nums}
    recibidas = set()
    for x in facturas:
        if x['libro'] == 'R':
            recibidas |= claves(x)
    out, quitadas = [], defaultdict(int)
    for x in facturas:
        if x['libro'] == 'E' and abs(x['cuota']) > TOL and claves(x) & recibidas:
            quitadas[x['nif_tit']] += 1
            continue
        out.append(x)
    return out, dict(quitadas)


def ficheros_sociedad(carpeta):
    if not os.path.isdir(carpeta):
        return []
    return sorted(os.path.join(carpeta, f) for f in os.listdir(carpeta)
                  if f.lower().endswith(EXTENSIONES) and not f.startswith(('~$', '.')))
