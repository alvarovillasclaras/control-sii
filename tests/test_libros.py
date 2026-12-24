"""Lector de libros de IVA con ficheros inventados que imitan exportaciones reales de programas contables."""
import csv
from datetime import date

import openpyxl
import pytest

from conftest import cif
from controlsii import cruce as X
from controlsii import libros as L

SOC_A = {'nif': cif('B', '1111111'), 'nombre': 'ENERGIAS DEL NORTE, S.L.'}
SOC_B = {'nif': cif('B', '2222222'), 'nombre': 'COMPAÑÍA ENERGÉTICA DEL SUR, S.L.'}
CLI = cif('A', '3333333')
PROV = cif('B', '4444444')


def _xlsx(ruta, filas, titulos_arriba=0, hoja='Listado'):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = hoja
    for i in range(titulos_arriba):
        ws.append(['LIBRO REGISTRO DE FACTURAS' if i == 0 else None])
    for f in filas:
        ws.append(f)
    wb.save(ruta)
    return str(ruta)


def _csv(ruta, filas, delim=';', enc='utf-8-sig'):
    with open(ruta, 'w', encoding=enc, newline='') as fh:
        csv.writer(fh, delimiter=delim).writerows(filas)
    return str(ruta)


def test_emitidas_xlsx_con_titulos_arriba_y_fila_de_totales(tmp_path):
    ruta = _xlsx(tmp_path / 'Libro emitidas 2026.xlsx', [
        ['Fecha', 'Nº Factura', 'NIF cliente', 'Cliente', 'Base imponible', '% IVA', 'Cuota IVA', 'Total'],
        [date(2026, 1, 7), 'FV-001', CLI, 'CLIENTE UNO', 1000, 21, 210, 1210],
        [date(2026, 1, 8), 'FV-002', CLI, 'CLIENTE UNO', 500, 10, 50, 550],
        [None, 'TOTAL', None, None, 1500, None, 260, 1760],
    ], titulos_arriba=3)
    fmt = L.Formato(ruta)
    assert fmt.ifila == 3 and not fmt.faltan()
    assert fmt.libro_detectado() == 'E'  # por el nombre del fichero
    facturas, avisos = L.extraer(fmt, 'E', SOC_A)
    assert [(f['numero'], f['base'], f['cuota'], f['total']) for f in facturas] == [
        ('FV-001', 1000, 210, 1210), ('FV-002', 500, 50, 550)]
    assert all(f['nif_tit'] == SOC_A['nif'] for f in facturas)


def test_recibidas_csv_espanol_con_columnas_por_tipo_y_retencion(tmp_path):
    ruta = _csv(tmp_path / 'compras.csv', [
        ['Num. Fra.', 'F. Expedición', 'Fecha registro', 'CIF/NIF', 'Proveedor', 'Base 21%', 'Cuota 21%',
         'Base 10%', 'Cuota 10%', 'Retención IRPF', 'Total factura'],
        ['A-1', '05/01/2026', '07/01/2026', 'ES' + PROV, 'PROVEEDOR', '1.000,00', '210,00', '100,00', '10,00', '150,00', '1.170,00'],
    ], enc='cp1252')
    fmt = L.Formato(ruta)
    assert fmt.nombre_columnas('base') == '«Base 21%» + «Base 10%»'
    assert 'Retención IRPF' not in fmt.nombre_columnas('cuota')
    (f,), _ = L.extraer(fmt, 'R', SOC_A)
    assert (f['base'], f['cuota'], f['total'], f['nif']) == (1100, 220, 1170, PROV)
    assert f['fecha'] == date(2026, 1, 5) and f['f_contab'] == date(2026, 1, 7)


def test_varias_lineas_de_iva_de_una_factura_se_agrupan(tmp_path):
    ruta = _xlsx(tmp_path / 'diario.xlsx', [
        ['Tipo', 'Número', 'Fecha factura', 'NIF', 'Nombre', 'Base', 'Tipo IVA', 'IVA', 'Importe'],
        ['Venta', 'V-1', '10/02/2026', CLI, 'CLIENTE', 100, 21, 21, 132],   # total repetido en cada línea
        ['Venta', 'V-1', '10/02/2026', CLI, 'CLIENTE', 10, 10, 1, 132],
        ['Compra', 'C-9', '11/02/2026', PROV, 'PROV', 50, 21, 10.5, 60.5],
    ])
    fmt = L.Formato(ruta)
    assert fmt.libro_detectado() == 'columna'  # «Tipo» con Venta/Compra
    facturas, _ = L.extraer(fmt, 'columna', SOC_A)
    v = next(f for f in facturas if f['libro'] == 'E')
    assert (v['base'], v['cuota'], v['total'], v['lineas']) == (110, 22, 132, 2)
    assert next(f for f in facturas if f['libro'] == 'R')['total'] == 60.5


def _libro_grupo(tmp_path):
    """Como el listado de IVA de un ERP: varias sociedades, tipos de transacción propios, compras en negativo,
    importe de cuota autoliquidada aparte, sin fecha de expedición y con fila de total."""
    cab = ['Tipo Transacción', 'Codigo IVA', 'Fecha Contable', 'Subsidiaria', 'Documento', 'Entidad', 'NIF',
           'Base Imponible', 'Cuota Impuesto', 'Total Transacción', 'Importe Cuota CE']
    filas = [['Factura de venta', '21 ES', '13/10/2026', 'ENERGIAS DEL NORTE, S.L.U.', 'N-1', 'CLIENTE', CLI,
              '€1 000,00', '€210,00', '€1 210,00', '€0,00'],
             ['Nota de crédito', '21 ES', '14/10/2026', 'ENERGIAS DEL NORTE, S.L.U.', 'R-N-1', 'CLIENTE', CLI,
              '-€100,00', '-€21,00', '-€121,00', '€0,00']]
    for i in range(25):  # compras en negativo, de las dos sociedades
        soc = 'ENERGIAS DEL NORTE, S.L.U.' if i % 2 else 'C.E. DEL SUR, S.L.U.'
        filas.append(['Factura', '21 ES', '15/10/2026', soc, 'P-%d' % i, 'PROV', PROV,
                      '-€100,00', '-€21,00', '-€121,00', '€0,00'])
    filas.append(['Crédito de factura', '21 ES ISP', '16/10/2026', 'C.E. DEL SUR, S.L.U.', 'ISP-1', 'PROV UE', PROV,
                  '€500,00', '€0,00', '€500,00', '-€105,00'])
    filas.append(['Total', '', '', '', '', '', '', '€0,00', '€0,00', '€0,00', '€0,00'])
    lineas = ['EMPRESA PRINCIPAL', 'LE Modelo 303', 'oct 2026', '', '', '']
    ruta = tmp_path / 'LE octubre.csv'
    with open(ruta, 'w', encoding='utf-8-sig', newline='') as fh:
        fh.write('\n'.join(lineas) + '\n')
        csv.writer(fh).writerows([cab] + filas)
    return str(ruta)


def test_libro_de_grupo_reparte_por_sociedad_y_corrige_signo(tmp_path):
    fmt = L.Formato(_libro_grupo(tmp_path))
    assert fmt.ifila == 6 and not fmt.faltan()
    assert 'fecha' not in fmt.columnas and 'fecha_contable' in fmt.columnas
    assert 'Importe Cuota CE' not in fmt.nombre_columnas('cuota')
    # NetSuite en español: «Factura», a secas, es la del proveedor
    assert fmt.valores_libro() == {'Factura de venta': 'E', 'Nota de crédito': 'E', 'Factura': 'R',
                                   'Crédito de factura': 'R'}
    asig = fmt.asignar_sociedades([SOC_A, SOC_B])
    assert asig['ENERGIAS DEL NORTE, S.L.U.'][0] == SOC_A['nif']
    assert asig['C.E. DEL SUR, S.L.U.'][0] == SOC_B['nif']  # abreviatura «C.E.» y «DEL»

    fa, avisos = L.extraer(fmt, 'columna', SOC_A)
    fb, _ = L.extraer(fmt, 'columna', SOC_B)
    assert len(fa) == 2 + 12 and len(fb) == 13 + 1
    compra = next(f for f in fa if f['numero'] == 'P-1')
    assert (compra['base'], compra['cuota'], compra['total']) == (100, 21, 121)  # signo corregido
    abono = next(f for f in fa if f['numero'] == 'R-N-1')
    assert abono['total'] == -121  # las emitidas no se tocan: el abono sigue en negativo
    isp = next(f for f in fb if f['numero'] == 'ISP-1')
    assert (isp['cuota'], isp['total']) == (0, -500)  # abono de compra: en negativo tras corregir el signo
    assert compra['fecha'] == date(2026, 10, 15) and not compra['fecha_real']
    assert any('negativo' in a for a in avisos)


def test_la_segunda_linea_en_blanco_es_de_la_factura_de_encima_aunque_sea_de_otra_sociedad(tmp_path):
    """El libro de un grupo que deja en blanco los datos de la segunda línea de cada factura (otro tipo de IVA)."""
    vacios = [None] * 6
    fmt = L.Formato(_xlsx(tmp_path / 'Facturas emitidas.xlsx', [
        ['Empresa', 'Nº Factura', 'Fecha', 'NIF', 'Nombre', 'Tipo', 'Base', 'Cuota'],
        [SOC_A['nif'], 'A-1', '02/10/2026', CLI, 'CLIENTE', 'Venta', 100, 21], vacios + [10, 1],
        [SOC_B['nif'], 'B-1', '02/10/2026', CLI, 'CLIENTE', 'Venta', 200, 42], vacios + [20, 2],
        [SOC_A['nif'], 'X', '02/10/2026', CLI, 'CLIENTE', 'Asiento', 5, 1], vacios + [3, 0.3],
        [SOC_A['nif'], 'A-2', '03/10/2026', CLI, 'CLIENTE', 'Venta', 50, 10.5]]))
    fmt.columnas.update(sociedad=0, libro=5)
    fmt.mapa_libro['asiento'] = '-'
    leido = {s['nif']: L.extraer(fmt, 'columna', s) for s in (SOC_A, SOC_B)}
    assert [(f['numero'], f['base'], f['cuota']) for f in leido[SOC_A['nif']][0]] == [('A-1', 110, 22), ('A-2', 50, 10.5)]
    assert [(f['numero'], f['base'], f['cuota']) for f in leido[SOC_B['nif']][0]] == [('B-1', 220, 44)]
    assert leido[SOC_A['nif']][1] == ['2 fila(s) que no son facturas (según tu indicación) no se han leído.'] and leido[SOC_B['nif']][1] == []


def test_la_base_puede_venir_con_el_signo_contrario_al_total(tmp_path):
    """Un listado sacado de los apuntes contables: el ingreso o el gasto y su IVA van a un lado, y el cliente o el
    proveedor al otro. Manda el signo del total, que es el que dice si es una factura o un abono."""
    filas = [('E', 'V-1', CLI, -100, -21, 171), ('E', 'V-1', CLI, -45.45, -4.55, 171),  # dos tipos de IVA y un solo total
             ('E', 'V-2', CLI, 100, 21, -121), ('E', 'V-3', CLI, -200, -42, 242),
             ('R', 'C-1', PROV, 100, 21, -121), ('R', 'C-2', PROV, 50, 0, -50), ('R', 'C-3', PROV, -10, -2.1, 12.1)]
    fmt = L.Formato(_xlsx(tmp_path / 'Facturas 2026.xlsx', [
        ['Libro', 'Nº Factura', 'Fecha', 'NIF', 'Nombre', 'Base', 'Cuota', 'Total factura']] + [
        [lb, num, '02/10/2026', nif, 'EMPRESA', b, c, t] for lb, num, nif, b, c, t in filas]))
    fs, _ = L.extraer(fmt, 'columna', SOC_A)
    assert {f['numero']: (f['base'], f['cuota'], f['total']) for f in fs} == {
        'V-1': (145.45, 25.55, 171), 'V-2': (-100, -21, -121), 'V-3': (200, 42, 242),
        'C-1': (100, 21, 121), 'C-2': (50, 0, 50), 'C-3': (-10, -2.1, -12.1)}


def test_el_formato_se_recuerda(tmp_path):
    ruta = _libro_grupo(tmp_path)
    fmt = L.Formato(ruta)
    fmt.mapa_libro['factura'] = 'E'  # lo que conteste la persona manda sobre lo que se supone
    fmt.guardar()
    otra = L.Formato(ruta)
    assert otra.conocido and otra.valores_libro()['Factura'] == 'E'


@pytest.mark.parametrize('titulo, es', [
    ('Excluir de la exportación', True), ('Transacción: Excluir de la exportación', True), ('Factura excluida del SII', True),
    ('No enviar al SII', True), ('Ignore in SII', True), ('Exclude from Export', True), ('Do Not Send To SII', True), ('Excluded from E-Reporting', True),
    ('No enviada al SII', False), ('Motivo de exclusión del SII', False), ('Estado exportación SII', False), ('Exportación exenta', False),
    ('Excluir del procesamiento de pagos electrónicos bancarios', False), ('Clave SII', False), ('No sujeta', False)])
def test_la_columna_de_las_que_no_se_envian_al_sii(titulo, es):
    cab = ['Fecha', 'Documento', 'NIF', titulo, 'Base', 'Cuota IVA', 'Total']
    assert (L._la_que_excluye(cab) == 3) is es
    assert L.proponer_columnas(cab)['numero'] == 1


def test_que_casillas_estan_marcadas():
    assert all(L.marcada(v) for v in ('Sí', 'SI', ' Yes ', 'T', 'x', True, 1, 1.0, '✓', 'Verdadero'))
    assert not any(L.marcada(v) for v in ('No', 'F', '', None, False, 0, 'Falso', '-', 'N'))


def test_con_la_columna_de_las_excluidas_el_listado_es_el_de_siempre(tmp_path):
    """Se añade al listado la columna que marca las que no se envían al SII: no hay que volver a decir cómo se lee. Una factura está excluida si
    lo están todas sus líneas; la segunda línea en blanco es de la de encima."""
    cab = ['Fecha', 'Nº Factura', 'NIF cliente', 'Cliente', 'Base imponible', 'Cuota IVA', 'Total']
    uno, dos = [date(2026, 1, 7), 'FV-1', CLI, 'UNO', 100, 21, 121], [date(2026, 1, 8), 'FV-2', CLI, 'UNO', 200, 42, 242]
    tres = [date(2026, 1, 9), 'FV-3', CLI, 'UNO', 10, 2.1, 12.1]
    antes = L.Formato(_xlsx(tmp_path / 'emitidas enero.xlsx', [cab, uno, dos]))
    antes.guardar('E')
    assert [f['excluida'] for f in L.extraer(antes, 'E', SOC_A)[0]] == [False, False]
    for donde in (len(cab), 0, 3):  # da igual en qué sitio la ponga el programa
        mete = lambda f, v: f[:donde] + [v] + f[donde:]  # noqa: E731
        fmt = L.Formato(_xlsx(tmp_path / ('emitidas %d.xlsx' % donde), [mete(cab, 'Excluir de la exportación'), mete(uno, 'No'), mete(dos, 'Sí'),
                                                                       mete([None] * 4 + [50, 5, 55], None), mete(tres, 'Sí'), mete(tres, 'No')]))
        assert fmt.conocido and fmt.firma == antes.firma and L.columna_excluida(fmt) == donde
        assert [(f['numero'], f['base'], f['excluida']) for f in L.extraer(fmt, 'E', SOC_A)[0]] == [
            ('FV-1', 100, False), ('FV-2', 250, True), ('FV-3', 20, False)]
    # si la persona ha dicho que no es esa, no se hace caso
    fmt.excluida = ''
    fmt.guardar('E')
    assert not any(f['excluida'] for f in L.extraer(L.Formato(fmt.ruta), 'E', SOC_A)[0])


def _indice(*registros):
    """Un SII inventado: [(nº, NIF de la contraparte, NIF de la sociedad, libro, base)]."""
    return X.indice_facturas([{'Num_Factura_Norm': L.num_factura_norm(n), 'cid': c, 'NIF_Titular': s, 'libro': lb,
                               'base': b, 'anulada': False} for n, c, s, lb, b in registros], [])


def _listado(tmp_path, filas, cab=('Clase', 'Empresa', 'Número', 'Fecha factura', 'NIF', 'Nombre', 'Base', 'IVA', 'Total')):
    fmt = L.Formato(_csv(tmp_path / 'listado.csv', [cab] + [
        [clase, emp, num, '10/10/2026', nif, 'X', '%.2f' % b, '%.2f' % (b * .21), '%.2f' % (b * 1.21)]
        for clase, emp, num, nif, b in filas]))
    fmt.columnas.update(libro=0, sociedad=1)
    return fmt


def test_el_sii_dice_que_es_cada_tipo_de_factura(tmp_path):
    fmt = _listado(tmp_path, [
        ('Abono', 'A', 'AB-1', CLI, 100), ('Abono', 'A', 'AB-2', CLI, 50), ('Abono', 'A', 'AB-3', CLI, 70),
        ('Cargo', 'A', 'G-1', PROV, 10), ('Cargo', 'A', 'G-2', PROV, 20),  # la G-2 aún no está en el SII
        ('Asiento', 'A', 'Z-1', PROV, 10),                                 # no está: no se sabe
        ('Mixto', 'A', 'M-1', CLI, 10), ('Mixto', 'A', 'M-2', CLI, 10),    # una en cada libro: tampoco
        ('Repercutido', 'A', 'G-1', PROV, 10), ('Autofactura', 'A', 'G-1', PROV, 10)])
    ix = _indice(('AB-1', CLI, 'S1', 'E', 100), ('AB-2', CLI, 'S1', 'E', 50), ('AB-3', CLI, 'S1', 'E', 70),
                 ('G-1', PROV, 'S1', 'R', 10), ('M-1', CLI, 'S1', 'E', 10), ('M-2', CLI, 'S1', 'R', 10))
    # «Repercutido» ya lo dice el texto: algunos programas ponen ahí también las compras con inversión del sujeto pasivo
    assert fmt.segun_el_sii('libro', ix) == {'Abono': ('E', 3, 3), 'Cargo': ('R', 1, 2)}
    assert fmt.segun_el_sii('libro', {}) == {}


def test_el_sii_dice_de_que_sociedad_es_cada_nombre(tmp_path):
    fmt = _listado(tmp_path, [
        ('Venta', 'TALLERES VERDEMAR', '1', CLI, 100), ('Venta', 'TALLERES VERDEMAR', '1', CLI, 50),  # dos líneas de la nº 1
        ('Venta', 'CONSULTORA AJENA', '1', CLI, 999),  # el mismo número al mismo cliente, pero es otra factura
        ('Venta', 'NORTE', '2', CLI, 10)])
    ix = _indice(('1', CLI, SOC_A['nif'], 'E', 150), ('2', CLI, SOC_A['nif'], 'E', 10), ('2', CLI, SOC_B['nif'], 'E', 10))
    assert fmt.segun_el_sii('sociedad', ix) == {'TALLERES VERDEMAR': (SOC_A['nif'], 1, 1)}
    asig = fmt.asignar_sociedades([SOC_A, SOC_B], lambda: ix)
    assert {v: d for v, (d, _, _) in asig.items()} == {'TALLERES VERDEMAR': SOC_A['nif'], 'CONSULTORA AJENA': None, 'NORTE': None}


def test_un_fichero_que_no_dice_que_libro_es_se_mira_en_el_sii(tmp_path):
    cab = ['Número', 'Fecha factura', 'NIF', 'Nombre', 'Base', 'IVA', 'Total']
    fmt = L.Formato(_csv(tmp_path / 'listado.csv', [cab, ['G-1', '10/10/2026', PROV, 'X', '10,00', '2,10', '12,10']]))
    assert fmt.libro_detectado() is None
    assert fmt.libro_detectado(lambda: _indice(('G-1', PROV, 'S1', 'R', 10))) == 'R'
    otro = L.Formato(_csv(tmp_path / 'ventas.csv', [cab, ['G-1', '10/10/2026', PROV, 'X', '10,00', '2,10', '12,10']]))
    assert otro.libro_detectado(lambda: _indice(('G-1', PROV, 'S1', 'R', 10))) == 'E'  # su nombre ya lo dice


def test_el_tipo_de_cambio_no_es_el_del_iva():
    cab = ['Nº factura', 'Fecha', 'NIF', 'Base', 'Tipo_Cambio', 'Cuota', 'Total']
    assert 'tipo' not in L.proponer_columnas(cab)
    assert L.proponer_columnas(cab[:4] + ['Tipo'] + cab[5:]).get('tipo') == 4


def test_fichero_sin_titulos_reconocibles(tmp_path):
    ruta = _csv(tmp_path / 'raro.csv', [['hola', 'adios'], ['1', '2']])
    try:
        L.Formato(ruta)
    except ValueError as e:
        assert 'títulos' in str(e)
    else:
        raise AssertionError('debería fallar')


def test_parecido_de_nombres_de_sociedad():
    socs = [SOC_A, SOC_B, {'nif': cif('B', '5555555'), 'nombre': 'BIOMASAS DEL ESTE, S.L.'}]
    assert L.sociedad_probable('BIOMASA DEL ESTE, S.L.U.', socs) == socs[2]['nif']   # singular / plural
    assert L.sociedad_probable('CIA ENERGETICA DEL SUR SL', socs) == SOC_B['nif']    # «CIA»
    assert L.sociedad_probable(SOC_A['nif'], socs) == SOC_A['nif']                     # por NIF
    assert L.sociedad_probable('OTRA EMPRESA, S.A.', socs) is None


@pytest.mark.parametrize('titulo, esperado', [
    ('N.I.F.', 'nif'), ('NºFact.', 'n fact'), ('%IVA', '% iva'), ('Base I.V.A.', 'base iva'), ('Base 21%', 'base 21 %'),
    ('Fecha de expedición de la factura', 'fecha expedicion factura'), ('Fecha\nExpedición', 'fecha expedicion'),
])
def test_titulos_de_columna_normalizados(titulo, esperado):
    assert L.norm_cab(titulo) == esperado


@pytest.mark.parametrize('texto, libro', [
    ('Factura de venta', 'E'), ('IVA soportado', 'R'), ('Invoice', 'E'), ('Credit Memo', 'E'), ('Bill', 'R'),
    ('Bill Credit', 'R'), ('Purchase Invoice', 'R'), ('Sales Invoice Book', 'E'), ('EXPEDIDAS', 'E'),
    ('RECIBIDAS_GASTOS', 'R'), ('Book of Issued and Received Invoices', None), ('Factura', None), ('1', None),
])
def test_libro_segun_el_texto(texto, libro):
    assert L.libro_de_texto(texto) == libro


def test_fechas_sin_anio_y_mes_dia_anio():
    assert L.fecha('11/26/2026', us=True) == date(2026, 11, 26)
    assert L.fecha('03/11/2026', us=True) == date(2026, 3, 11)
    assert L.fecha('21/06', sin_anio=lambda d, m: date(2026, m, d)) == date(2026, 6, 21)
    assert L.fecha("'26/11/2026") == date(2026, 11, 26)


def test_numeros_e_importes_de_netsuite_y_sap():
    assert L.sin_tipo_documento('Invoice #FV26-0101') == 'FV26-0101'
    assert L.sin_tipo_documento('Bill Credit #TV-2026/4502-R') == 'TV-2026/4502-R'
    assert L.sin_tipo_documento('FV26-0101') == 'FV26-0101'
    assert L.importe("'-262.50") == -262.5 and L.importe('1.250,00-') == -1250.0


def test_autorrepercusion_en_emitidas_se_quita():
    comun = {'nif_tit': SOC_A['nif'], 'nif': 'DE123456789', 'base': 5000.0, 'cuota': 1050.0}
    rec = dict(comun, libro='R', norm='2026IE0077', numero_alt='5100000003')
    emi = dict(comun, libro='E', norm='5100000003', numero_alt='2026-IE-0077')
    venta = dict(comun, libro='E', norm='FV260101', numero_alt='', nif=CLI)
    quedan, quitadas = L.quitar_autorrepercutidas([rec, emi, venta])
    assert quedan == [rec, venta] and quitadas == {SOC_A['nif']: 1}
