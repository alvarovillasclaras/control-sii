"""Excel del cruce SII ↔ contabilidad y resumen en JSON."""
import os
from collections import Counter, OrderedDict, defaultdict
from datetime import date, datetime

from openpyxl import Workbook
from openpyxl.cell import Cell
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from controlsii import config as C
from controlsii import revisadas as R
from controlsii.cruce import EXCLUIDA, explicacion

# Estilo sobrio: Arial, banda de cabecera gris azulado, sin rejilla ni bordes en cada celda,
# negativos entre paréntesis y ceros como guion. Los colores de la columna de resultado son marcas
# de estado suaves (tienen significado y el texto lo dice también).
FUENTE = 'Arial'
NAVY = '1F3A5F'
TINTA = '262626'
GRIS = '6B7280'
BANDA = PatternFill('solid', fgColor='DCE4ED')
ARENA = PatternFill('solid', fgColor='EFE7D6')
REGLA = Side(style='thin', color=NAVY)
FMT_EUR = '#,##0.00;(#,##0.00);"–"'
FMT_NUM = '#,##0;(#,##0);"–"'
FMT_FECHA = 'dd/mm/yyyy'
COLORES = {'OK': 'E8F1EA', 'Importe distinto': 'FBEBDD', 'FUERA DE PLAZO': 'F6D5D1', 'Pendiente (en plazo)': 'FFF4D6',
           'En el SII solo anulada': 'F6D5D1', EXCLUIDA: 'E7E9EC', 'NO LA TENEMOS': 'F6D5D1', 'No está en nuestro SII': 'F6D5D1',
           'En contabilidad, no enviada al SII': 'FBEBDD'}
LIBRO = {'E': 'Emitidas', 'R': 'Recibidas'}
FALTAN = ('NO LA TENEMOS', 'No está en nuestro SII')  # las que ha declarado un proveedor y no tenemos
FILA_CAB = 6
_TIPO = {'Importe distinto': 'importe_distinto', 'Pendiente (en plazo)': 'pendientes_en_plazo',
         'FUERA DE PLAZO': 'fuera_de_plazo', 'En el SII solo anulada': 'fuera_de_plazo', EXCLUIDA: 'excluidas'}


def _f(size=9, bold=False, italic=False, color=TINTA):
    return Font(name=FUENTE, size=size, bold=bold, italic=italic, color=color)


def _estilo(ws, font=None, fill=None, border=None, alignment=None, number_format=None):
    """Un estilo ya registrado en el libro, para dárselo a muchas celdas (_celda) sin repetir el trabajo en cada una."""
    c = Cell(ws, row=1, column=1)
    for k, v in (('font', font), ('fill', fill), ('border', border), ('alignment', alignment),
                 ('number_format', number_format)):
        if v is not None:
            setattr(c, k, v)
    return c._style


class _Celda(Cell):
    """Una celda con estilo para ws.append. Al añadir la fila en un libro write_only, openpyxl intenta primero tomarla
    como valor y, al no poder, compone un mensaje de error con su repr (que calcula la coordenada) y lo descarta: con
    un millón de facturas, eso eran millones de repr. Este es barato; lo demás, igual que una celda normal."""
    __slots__ = ()

    def __repr__(self):
        return '<Celda>'


class Formula(str):
    """Una fórmula escrita por el programa: la única que _celda deja como fórmula cuando lo demás son datos."""


def _celda(ws, valor, estilo=None, texto=True):
    """Celda para ws.append, con un estilo de _estilo. Vale en un libro normal y en uno que se escribe en flujo
    (write_only). Con texto=True, lo que empieza por «=» se guarda como texto: un dato de la AEAT, de un proveedor o del
    libro contable nunca se convierte en fórmula. El estilo no se copia aquí: openpyxl ya hace su propia copia."""
    c = _Celda(ws, row=1, column=1, value=valor, style_array=estilo)
    if texto and isinstance(valor, str) and valor.startswith('=') and not isinstance(valor, Formula):
        c.data_type = 's'
    return c


def _titulo(ws, titulo, subtitulo, unidades):
    """Bloque de título en B2:B4, columna A y fila 1 de margen, sin rejilla. Escribe las filas 1 a 5 una tras otra,
    así que vale también en un libro que se escribe en flujo (write_only), donde lo que es de la hoja (rejilla, anchos,
    alturas, paneles) tiene que fijarse antes de la primera fila."""
    ws.sheet_view.showGridLines = False
    ws.column_dimensions['A'].width = 2
    ws.row_dimensions[1].height = 8
    ws.append([])
    for texto, fuente in ((titulo, _f(14, bold=True, color=NAVY)), (subtitulo, _f(10, color=GRIS)),
                          (unidades, _f(9, color=GRIS))):
        ws.append([None, _celda(ws, texto, _estilo(ws, font=fuente))] if texto else [])
    ws.append([])


def _impresion(ws, ultima_col, fila_cab):
    ws.page_setup.orientation = 'landscape' if ultima_col > 8 else 'portrait'
    ws.page_setup.paperSize = Worksheet.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = ws.page_margins.right = 0.5
    ws.page_margins.top = ws.page_margins.bottom = 0.6
    ws.print_title_rows = '%d:%d' % (fila_cab, fila_cab)
    ws.oddFooter.left.text = '&A'
    ws.oddFooter.right.text = 'Página &P de &N'
    for p in (ws.oddFooter.left, ws.oddFooter.right):
        p.size, p.font = 8, FUENTE


def _hoja(wb, titulo, cab, filas, anchos, formatos=None, col_estado=None, nota=None, unidades=None, total=None,
          rotulo=None, colores=None):
    """Tabla con cabecera en la fila 6 y datos desde la columna B. total: columnas (desde 0) que se suman en una
    fila final de total, con fórmula. Escribe fila a fila: vale en un libro normal y en uno que se escribe en flujo
    (write_only), y filas puede ser un generador, sin tenerlas todas en memoria."""
    ws = wb.create_sheet(titulo)
    formatos = formatos or {}
    c0, r0 = 2, FILA_CAB
    # lo que es de la hoja va antes de la primera fila (en un libro write_only, después ya no se puede)
    for j, a in enumerate(anchos):
        ws.column_dimensions[get_column_letter(c0 + j)].width = a
    ws.freeze_panes = '%s%d' % (get_column_letter(c0 + 1), r0 + 1)
    ws.row_dimensions[r0].height = 26
    _impresion(ws, len(cab) + 1, r0)
    _titulo(ws, rotulo or titulo, nota, unidades)
    cifra = [j in formatos and formatos[j] != FMT_FECHA for j in range(len(cab))]  # a la derecha; lo demás, a la izquierda
    hueco = [int(j > 0 and cifra[j - 1] and not x) for j, x in enumerate(cifra)]  # un texto detrás de una cifra: que no se lean juntos
    ws.append([None] + [_celda(ws, c, _estilo(ws, _f(bold=True, color=NAVY), BANDA, Border(bottom=REGLA), Alignment(
        vertical='bottom', wrap_text=True, horizontal='right' if cifra[j] else 'left', indent=hueco[j])))
        for j, c in enumerate(cab)])
    cuerpo = _f()

    def estilo(j, fill=None):
        fm = formatos.get(j)
        return _estilo(ws, cuerpo, fill, number_format=fm,
                       alignment=Alignment(horizontal='right' if cifra[j] else 'left', indent=hueco[j]) if fm or hueco[j] else None)
    estilos, con_color = [estilo(j) for j in range(len(cab))], {}
    n = 0
    for f in filas:
        n += 1
        fila = [None] + [_celda(ws, v, estilos[j] if j < len(estilos) else estilos[-1]) for j, v in enumerate(f)]
        if col_estado is not None:
            color = (colores or COLORES).get(f[col_estado])
            if color:
                if color not in con_color:
                    con_color[color] = estilo(col_estado, PatternFill('solid', fgColor=color))
                fila[1 + col_estado] = _celda(ws, f[col_estado], con_color[color])
        ws.append(fila)
    ult = r0 + n
    if total and n:
        pie = [None]
        for j in range(len(cab)):
            col = get_column_letter(c0 + j)
            st = _estilo(ws, _f(bold=True, color=NAVY), ARENA, Border(top=REGLA, bottom=Side(style='double', color=NAVY)),
                         Alignment(horizontal='right') if j in total else None,
                         formatos.get(j, FMT_NUM) if j in total else None)
            valor = 'Total' if j == 0 else ('=SUBTOTAL(9,%s%d:%s%d)' % (col, r0 + 1, col, ult) if j in total else None)
            pie.append(_celda(ws, valor, st, texto=False))
        ws.append(pie)
    if n:
        ws.auto_filter.ref = 'B%d:%s%d' % (r0, get_column_letter(c0 + len(cab) - 1), ult)
    return ws


def escribir(ruta, res, solo_sii, prov, sociedades, ficheros, cobertura, hoy, marcas=None):
    """marcas: las facturas ya revisadas (revisadas.leer). El informe las lleva todas, con su columna «Revisada»."""
    nom = {s['nif']: s['nombre'] for s in sociedades}
    uds = 'EUR · Cruce del %s' % hoy.strftime('%d/%m/%Y')
    marcas = marcas or {}
    wb = Workbook()
    wb.remove(wb.active)

    # ---- Resumen
    cnt = defaultdict(Counter)
    for r in res:
        cnt[(r['nif_tit'], r['libro'])][r['resultado']] += 1
    for r in solo_sii:
        cnt[(r['NIF_Titular'], r['libro'])]['Solo en el SII'] += 1
    prov_falta, revisadas = defaultdict(lambda: [0, 0.0]), Counter()
    for p in prov:
        if p['resultado'] in FALTAN:
            prov_falta[p['nif_t']][0] += 1
            prov_falta[p['nif_t']][1] += p['total'] or 0
            revisadas[(p['nif_t'], 'R')] += R.clave_proveedor(p) in marcas
    if marcas:
        for r in res:
            revisadas[(r['nif_tit'], r['libro'])] += r['resultado'] != 'OK' and R.clave_libro(r) in marcas
        for r in solo_sii:
            revisadas[(r['NIF_Titular'], r['libro'])] += R.clave_sii(r) in marcas
    filas = []
    for s in sociedades:
        for lb in ('E', 'R'):
            c = cnt.get((s['nif'], lb))
            if not c:
                continue
            cub = cobertura.get((s['nif'], lb)) or []
            filas.append([s['nombre'], s['nif'], LIBRO[lb], '%s – %s' % (cub[0], cub[-1]) if cub else '',
                          sum(v for k, v in c.items() if k != 'Solo en el SII'), c['OK'], c['Importe distinto'],
                          c['Pendiente (en plazo)'], c['FUERA DE PLAZO'] + c['En el SII solo anulada'], c[EXCLUIDA], c['Solo en el SII'],
                          prov_falta[s['nif']][0] if lb == 'R' else None, round(prov_falta[s['nif']][1], 2) if lb == 'R' else None,
                          revisadas[(s['nif'], lb)]])
    _hoja(wb, 'Resumen', ['Sociedad', 'NIF', 'Libro', 'Meses comparados', 'Facturas en contabilidad', 'Correctas',
                          'Importe distinto', 'Pendientes (en plazo)', 'Fuera de plazo', 'Excluidas del SII', 'Solo en el SII',
                          'De proveedores que no tenemos', 'Importe de esas facturas', 'Ya revisadas'],
          filas, [34, 12, 11, 18, 13, 11, 11, 12, 11, 11, 11, 14, 15, 11],
          {j: FMT_EUR if j == 12 else FMT_NUM for j in range(4, 14)},
          nota='Lo que la AEAT tiene en el SII comparado con el libro de IVA de la contabilidad.', unidades=uds,
          total=range(4, 14), rotulo='Cruce SII y contabilidad')

    cab = ['Sociedad', 'Libro', 'Nº factura', 'Fecha', 'Fecha contable', 'NIF', 'Nombre', 'Base', 'Cuota', 'Total',
           'Resultado', 'Detalle', 'Periodo SII', 'Base SII', 'Cuota SII', 'Total SII', 'Estado AEAT', 'Origen', 'Revisada']
    fm = {3: FMT_FECHA, 4: FMT_FECHA, 7: FMT_EUR, 8: FMT_EUR, 9: FMT_EUR, 13: FMT_EUR, 14: FMT_EUR, 15: FMT_EUR}
    an = [28, 10, 18, 11, 11, 12, 30, 12, 12, 12, 20, 50, 10, 12, 12, 12, 12, 30, 30]

    def linea(r):
        return [nom.get(r['nif_tit'], r['nif_tit']), LIBRO[r['libro']], r['numero'], r['fecha'], r['f_contab'], r['nif'],
                r['nombre'], r['base'], r['cuota'], r['total'], r['resultado'], explicacion(r), r['periodo_sii'],
                r['base_sii'], r['cuota_sii'], r['total_sii'], r['estado_sii'], r['origen'],
                R.texto(marcas.get(R.clave_libro(r))) if marcas and r['resultado'] != 'OK' else '']

    def sel(*estados):
        return [linea(r) for r in res if r['resultado'] in estados]

    _hoja(wb, 'Sin enviar', cab, sel('FUERA DE PLAZO', 'En el SII solo anulada', 'Pendiente (en plazo)') + sel(EXCLUIDA), an, fm, 10,
          nota='Facturas de la contabilidad que no están en el SII. Plazo: 4 días hábiles, u 8 si las expide un tercero.',
          unidades=uds, rotulo='Facturas sin enviar al SII')
    _hoja(wb, 'Importe distinto', cab, sel('Importe distinto'), an, fm, 10,
          nota='Están en el SII pero la cuota o el total no coinciden (tolerancia 0,02 €). La diferencia es lo del SII menos lo de la contabilidad.', unidades=uds,
          rotulo='Facturas con importe distinto')
    _hoja(wb, 'Solo en el SII', ['Sociedad', 'Libro', 'Periodo', 'Nº factura', 'Fecha', 'NIF', 'Nombre', 'Base', 'Cuota',
                                 'Total', 'Estado AEAT', 'Estado cuadre', 'Revisada'],
          [[nom.get(r['NIF_Titular'], r['NIF_Titular']), LIBRO[r['libro']], r['periodo'], r['Num_Factura'], r['fexp'],
            r['Contraparte_ID'], r['Contraparte_Nombre'], r['base'], r['cuota'], r['total'], r['Estado'], r['Estado_Cuadre'],
            R.texto(marcas.get(R.clave_sii(r)))]
           for r in sorted(solo_sii, key=lambda r: (r['NIF_Titular'], r['libro'], r['periodo'], r['Num_Factura']))],
          [28, 10, 9, 18, 11, 12, 30, 12, 12, 12, 12, 16, 30], {4: FMT_FECHA, 7: FMT_EUR, 8: FMT_EUR, 9: FMT_EUR},
          nota='Registros del SII de los meses que cubre el libro contable que no se han encontrado en la contabilidad.',
          unidades=uds, rotulo='Facturas que solo están en el SII')
    _hoja(wb, 'Proveedores', ['Sociedad', 'Proveedor', 'NIF proveedor', 'Nº factura', 'Fecha', 'Total', 'Días',
                              'Resultado', 'Nuestro nº', 'Nuestro total', 'Periodo', 'Estado de cuadre AEAT', 'Revisada'],
          [[nom.get(p['nif_t'], p['nif_t']), p['Proveedor'], p['nif_p'], p['num'], p['fexp'], p['total'], p['dias'],
            p['resultado'], p.get('nuestro_num', ''), p.get('nuestro_total'),
            '%s/%s' % (p['Ejercicio_Imputacion'], p['Periodo_Imputacion']), p['Estado_Cuadre'],
            R.texto(marcas.get(R.clave_proveedor(p))) if p['resultado'] in FALTAN else '']
           for p in sorted(prov, key=lambda p: (0 if p['resultado'] in FALTAN else 1 if p['resultado'] == 'Posterior al libro'
                                                else 2, p['nif_t'], p['fexp'] or date.min))],
          [28, 30, 13, 18, 11, 12, 7, 26, 18, 12, 9, 20, 30], {4: FMT_FECHA, 5: FMT_EUR, 6: FMT_NUM, 9: FMT_EUR}, col_estado=7,
          nota='Facturas que los proveedores han declarado a nombre de tus sociedades y que la AEAT aún no ha podido casar.',
          unidades=uds, rotulo='Facturas declaradas por los proveedores')
    _hoja(wb, 'Todas', cab, [linea(r) for r in res], an, fm, 10, nota='Todas las facturas del libro contable, con su resultado.',
          unidades=uds, rotulo='Todas las facturas')
    _hoja(wb, 'Libros leídos', ['Sociedad', 'Fichero', 'Libro', 'Facturas', 'Formato', 'Avisos'],
          [[nom.get(f['nif'], f['nif']), f['fichero'], f['libro'], f['facturas'], f['formato'], ' | '.join(f['avisos'])]
           for f in ficheros], [28, 40, 12, 10, 16, 80], {3: FMT_NUM},
          nota='Ficheros de la carpeta de libros contables y cómo se han leído.', unidades=uds, rotulo='Libros leídos')
    ws = wb.create_sheet('Léeme')
    _titulo(ws, 'Cómo leer este informe', 'Control SII · https://github.com/alvarovillasclaras/control-sii', uds)
    textos = [
        'Correctas: la factura de la contabilidad está en el SII con los mismos importes (tolerancia 0,02 €).',
        'Importe distinto: está en el SII, pero la cuota o el total no coinciden.',
        'Pendientes (en plazo): no están en el SII, pero aún no han pasado 4 días hábiles desde la fecha de la factura '
        '(emitidas) o desde la fecha contable (recibidas; si el libro no la trae, desde la fecha de la factura).',
        'Fuera de plazo: no están en el SII y ya han pasado más de 4 días hábiles.',
        'En las emitidas que expide un tercero o el propio cliente son 8 días hábiles en lugar de 4. Se cuentan así las de '
        'un cliente cuya última factura en el SII lleva esa marca: el libro contable no dice quién las expide.',
        'Excluidas del SII: no están en el SII porque la contabilidad las marca para no enviarlas (en NetSuite, «Excluir de la exportación»). No '
        'cuentan como fuera de plazo. Hace falta que el libro traiga esa columna.',
        'Solo en el SII: registros del SII, de los meses que cubre el libro contable, que no se han encontrado en él.',
        'Proveedores: facturas que tus proveedores han declarado a nombre de tus sociedades. «NO LA TENEMOS» = no está '
        'ni en el SII ni en el libro de recibidas. «Posterior al libro» = no está en el SII, pero su fecha es posterior al '
        'último mes de tu libro: hasta que lo actualices no se puede saber si la tienes, y no cuenta como que falta.',
        'Revisada: el día en que se marcó como revisada en «Comparar con mi contabilidad», y su nota. Aquí salen todas; en '
        'el programa, las revisadas dejan de contar. Si le pasa otra cosa o cambia un importe, vuelve a salir.', '',
        'Emparejamiento: por sociedad, nº de factura (sin espacios ni signos) y, en recibidas, NIF del proveedor.',
        'Se detectan retenciones de IRPF (total neto) e IVA autoliquidado (la contabilidad sin cuota y el SII con ella).',
        'Los días hábiles descuentan los fines de semana, las fiestas nacionales y las que hayas añadido en '
        'festivos_adicionales.txt.', '',
        'La columna Resultado lleva un fondo suave según el caso: verde, correcta; amarillo, pendiente en plazo; '
        'naranja, importe distinto; rojo, fuera de plazo o que no tenemos. El texto dice lo mismo, por si se imprime '
        'en blanco y negro.',
        'Importes en euros; los negativos van entre paréntesis y los ceros como guion.']
    for i, t in enumerate(textos, FILA_CAB):
        c = ws.cell(i, 2, t)
        c.font = _f()
        c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.column_dimensions['B'].width = 120
    _impresion(ws, 2, FILA_CAB)
    ws.print_title_rows = None
    guardar_libro(wb, ruta)


def con_hora(ruta):
    """El mismo nombre con la hora: para cuando el de ese nombre está abierto en Excel o no dice todo lo que se pidió."""
    base, ext = os.path.splitext(ruta)
    return '%s %s%s' % (base, datetime.now().strftime('%H%M%S'), ext)


def otra_copia(ruta):
    return '%s (otra copia)%s' % os.path.splitext(ruta)


def guardar_libro(wb, ruta, otro_nombre=None):
    """Guarda el Excel de una vez: primero en un temporal que OneDrive no sube y luego en su sitio. En una carpeta
    compartida nadie ve un informe a medias. Si el de ese nombre está abierto en Excel: con otro_nombre (función que
    da otra ruta), lo deja con ese nombre; si no, PermissionError. Guarda una sola vez, como exige un libro que se
    escribe en flujo (write_only). Devuelve la ruta donde ha quedado."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = C.tmp_junto(ruta)
    wb.save(tmp)
    try:
        C.reemplazar(tmp, ruta, intentos=3, conservar=otro_nombre is not None)
        return ruta
    except PermissionError:
        if otro_nombre is None:
            raise
    otra = otro_nombre(ruta)
    C.reemplazar(tmp, otra, intentos=3)
    return otra


def descartar_libro(wb):
    """Cierra sin guardar un libro que se escribe en flujo (write_only) y borra sus temporales. Si no se cierra, al
    liberarlo intenta terminar de escribir en ficheros ya cerrados."""
    for ws in getattr(wb, 'worksheets', []):
        try:
            ws.close()
            os.remove(ws._writer.out)
        except Exception:  # noqa: BLE001 (ya cerrada, o el temporal ya no está)
            pass


def _las_primeras(facturas, n, marcas):
    """Las n primeras y, además, todas las que están revisadas: hay que contarlas y poder volver a verlas."""
    out, sin = [], 0
    for x in facturas:
        if x['clave'] in marcas:
            out.append(x)
        elif sin < n:
            out.append(x)
            sin += 1
    return out


def resumen_json(ruta, res, solo_sii, prov, sociedades, ficheros, hoy, excel, marcas=None):
    """El resumen de la comparación. Cuenta todas las facturas, también las revisadas (marcas): las descuenta quien lo
    lee (revisadas.aplicar), y así al quitar una marca vuelve a contar sin comparar otra vez."""
    marcas = marcas or {}
    nom = {s['nif']: s['nombre'] for s in sociedades}
    tot = Counter(r['resultado'] for r in res)
    faltan = [p for p in prov if p['resultado'] in FALTAN]
    luego = [p for p in prov if p['resultado'] == 'Posterior al libro']

    def del_libro(r):
        return OrderedDict(tipo=_TIPO.get(r['resultado'], r['resultado']), sociedad=nom.get(r['nif_tit']), libro=LIBRO[r['libro']],
                           numero=r['numero'], fecha=str(r['fecha'] or ''), contraparte=r.get('nombre') or '', total=r['total'],
                           detalle=r.get('detalle') or '', clave=R.clave_libro(r), **{k: r[k] for k in ('nota', 'difs', 'hasta') if r.get(k)})
    d = OrderedDict(
        fecha=hoy.isoformat(), excel=excel,
        totales=OrderedDict(facturas=len(res), ok=tot['OK'], importe_distinto=tot['Importe distinto'],
                            pendientes_en_plazo=tot['Pendiente (en plazo)'],
                            fuera_de_plazo=tot['FUERA DE PLAZO'] + tot['En el SII solo anulada'], excluidas=tot[EXCLUIDA],
                            solo_en_sii=len(solo_sii),
                            proveedores_no_tenemos=len(faltan), importe_proveedores_no_tenemos=round(sum(p['total'] or 0 for p in faltan), 2),
                            proveedores_posteriores=len(luego)),
        fuera_de_plazo=[[nom.get(r['nif_tit']), LIBRO[r['libro']], r['numero'], str(r['fecha']), r['total']]
                        for r in res if r['resultado'] in ('FUERA DE PLAZO', 'En el SII solo anulada')][:200],
        importe_distinto=[[nom.get(r['nif_tit']), LIBRO[r['libro']], r['numero'], r['detalle']]
                          for r in res if r['resultado'] == 'Importe distinto'][:200],
        proveedores_no_tenemos=[[nom.get(p['nif_t']), p['Proveedor'], p['num'], str(p['fexp']), p['total'], p['dias']]
                                for p in faltan][:300],
        ficheros=[{k: v for k, v in f.items()} for f in ficheros],
        # para la ventana: todas las incidencias con los mismos campos, y la clave con la que se marcan como revisadas
        incidencias=_las_primeras([del_libro(r) for r in res if r['resultado'] not in ('OK', EXCLUIDA)], 1000, marcas)
        + _las_primeras([
            OrderedDict(tipo='solo_en_sii', sociedad=nom.get(r['NIF_Titular']), libro=LIBRO[r['libro']],
                        numero=r['Num_Factura'], fecha=str(r['fexp'] or ''), contraparte=r.get('Contraparte_Nombre') or '',
                        total=r['total'], detalle='Está en el SII y no en el libro de esos meses',
                        clave=R.clave_sii(r)) for r in solo_sii], 500, marcas)
        + _las_primeras([
            OrderedDict(tipo='proveedores_no_tenemos', sociedad=nom.get(p['nif_t']), libro='Recibidas',
                        numero=p['num'], fecha=str(p['fexp'] or ''), contraparte=p['Proveedor'], total=p['total'],
                        detalle='El proveedor la ha declarado y no está ni en el SII ni en el libro',
                        clave=R.clave_proveedor(p)) for p in faltan], 500, marcas)
        + [del_libro(r) for r in res if r['resultado'] == EXCLUIDA][:500])  # no hay nada que revisar: solo para saber cuáles son
    C.escribir_json(ruta, d)
    return d
