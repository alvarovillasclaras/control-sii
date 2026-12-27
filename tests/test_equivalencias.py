"""Las equivalencias de cada programa contable: qué es cada columna, qué documentos son ventas, compras o abonos, de qué sociedad es cada
nombre. Datos inventados."""
import csv
import json
import os
from datetime import date

import openpyxl
import pytest

import libros_erp as B
from controlsii import comparar as CMP
from controlsii import config as C
from controlsii import equipo as E
from controlsii import equivalencias as Q
from controlsii import leidos
from controlsii import libros as L
from controlsii import ui
from controlsii.ventana import api as A
from formatos_erp import FORMATOS
from montado import SOC, montar, sin_preguntas

AGRO = {'nif': B.cif('B', '0010006'), 'nombre': 'Arbea Agro, S.L.', 'carpeta': '03. ARBEA AGRO'}
# lo de Logística lo lleva un programa: todo en un listado, con sus propios nombres («P1» es una compra de aquí)
CAB = ['Clase doc.', 'Nº factura', 'Fecha factura', 'NIF', 'Nombre', 'Grupo fiscal', 'Base imponible', 'Cuota IVA', 'Total']
LOG = [B.factura('E1', 'E', '', 'V-1', date(2026, 11, 3), B.HIPER, [(21, 1000.0, 210.0)]),
       B.factura('E2', 'E', '', 'V-2', date(2026, 11, 20), B.HIPER, [(21, 100.0, 21.0)], clase='abono'),  # en positivo: solo lo dice su clase
       B.factura('R1', 'R', '', 'C-1', date(2026, 11, 5), B.VALDEMAR, [(21, 400.0, 84.0)])]
LAS_SUYAS = {'libro': [CAB.index('Clase doc.')]}
CODIGOS_LOG = {'E1': ('FC', 'V1'), 'E2': ('AC', 'V1'), 'R1': ('FP', 'P1')}
# lo de Agro, otro: un fichero para las ventas y otro para las compras («P1» es una compra a la UE, con su cuota)
CAB_AGRO = ['Nº factura', 'Fecha factura', 'CIF', 'Razón social', 'Código IVA', 'Base', 'IVA', 'Importe total']
AGR = [B.factura('E3', 'E', '', 'A-1', date(2026, 11, 4), B.HIPER, [(21, 2000.0, 420.0)]),
       B.factura('R2', 'R', '', 'K-1', date(2026, 11, 9), B.KESSLER, [(21, 5000.0, 1050.0)], clase='intracomunitaria')]
CODIGOS_AGRO = {'E3': 'S1', 'R2': 'P1'}


def _csv(ruta, filas):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f, delimiter=';').writerows(filas)
    return ruta


def _n(x):
    return ('%.2f' % x).replace('.', ',')


def _fila_log(f):
    clase, codigo = CODIGOS_LOG[f['id']]
    return [clase, f['num'], f['fexp'].strftime('%d/%m/%Y'), f['nif'], f['nombre'], codigo, _n(f['base']), _n(f['cuota']), _n(f['base'] + f['cuota'])]


def _fila_agro(f):
    return [f['num'], f['fexp'].strftime('%d/%m/%Y'), f['nif'], f['nombre'], CODIGOS_AGRO[f['id']], _n(f['base']), _n(f['cuota']), _n(f['base'] + f['cuota'])]


@pytest.fixture
def dos(tmp_path, monkeypatch):
    """Dos sociedades, cada una con su programa contable, y todas sus facturas en el SII. Nada comparado todavía."""
    monkeypatch.setenv('SII_CONFIG', str(tmp_path / 'config.json'))
    monkeypatch.setenv('CONTROLSII_SIN_VENTANAS', '1')
    monkeypatch.setattr(E, 'quien', lambda: {'pc': 'PC-ANA', 'usuario': 'Ana'})
    sin_preguntas(monkeypatch)
    cfg = C.nueva()
    cfg['carpeta_datos'], cfg['sociedades'] = str(tmp_path / 'Control SII'), [dict(B.SOC), dict(AGRO)]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    os.makedirs(cfg['rutas']['logs'], exist_ok=True)
    C.guardar(cfg)
    raiz = cfg['rutas']['libros_contables']
    _csv(os.path.join(raiz, B.SOC['carpeta'], 'Listado noviembre.csv'), [CAB] + [_fila_log(f) for f in LOG])
    for lb, nombre in (('E', 'Ventas 2026.csv'), ('R', 'Compras 2026.csv')):  # las de compras llevan una columna más
        mas = [['Vencimiento'], ['30/12/2026']] if lb == 'R' else [[], []]
        _csv(os.path.join(raiz, AGRO['carpeta'], nombre), [CAB_AGRO + mas[0]] + [_fila_agro(f) + mas[1] for f in AGR if f['libro'] == lb])
    return C.cargar(), B.escribir_sii(cfg['rutas']['descargas_aeat'], [(B.SOC, LOG), (AGRO, AGR)])


def fichas(cfg, cons):
    """{sociedad: su programa} de la pantalla."""
    return {p['sociedades'][0]: p for p in Q.pantalla(cfg, cons)['programas']}


def _log(cfg, cons):
    return fichas(cfg, cons)[B.SOC['nombre']]


def _agro(cfg, cons):
    return fichas(cfg, cons)[AGRO['nombre']]


def leidas(cfg, soc=SOC):
    """Lo que se lee de los libros de una sociedad: {número: (libro, base, ¿abono?)}. abono es None si el libro no lo dice."""
    return {f['numero']: (f['libro'], f['base'], f['abono']) for f in leidos.leer(cfg)['facturas'] if f['nif_tit'] == soc}


def _columna(x, campo):
    return next(c['columnas'] for c in x['campos'] if c['clave'] == campo)


def aprender(cfg, cons, las_suyas=LAS_SUYAS):
    """Lo que haría una persona en la pantalla: guardar las columnas propuestas, con la del tipo de documento, que con esos valores no se sabe, y
    decir qué es cada documento."""
    for p in (_log(cfg, cons), _agro(cfg, cons)):
        for f in p['formatos']:
            Q.guardar_columnas(cfg, f['firma'], las_suyas if len(p['formatos']) == 1 else {})
    Q.guardar_documentos(cfg, _log(cfg, cons)['id'], {'FC': 'E', 'AC': 'E-', 'FP': 'R'}, {})


# ------------------------------------------------------------------ un formato nuevo se aprende aquí
def test_un_formato_nuevo_se_aprende_en_la_pantalla_y_vale_para_comparar(dos, monkeypatch):
    cfg, cons = dos
    assert leidos.leer(cfg)['facturas'] == []
    log, agro = _log(cfg, cons), _agro(cfg, cons)
    assert (log['leido'], log['ficheros'], len(log['formatos']), log['faltan']['columnas']) == (False, 1, 1, 1)
    # los dos ficheros de Agro son de un mismo programa, aunque sus columnas no sean iguales
    assert agro['ficheros'] == 2 and len(agro['formatos']) == 2 and log['id'] != agro['id']
    x = log['formatos'][0]
    assert x['nuevo'] and [x['titulos'][i] for i in _columna(x, 'numero') + _columna(x, 'base')] == ['Nº factura', 'Base imponible']
    assert x['ejemplos'][:2] == ['FC', 'V-1'] and _columna(x, 'libro') == []  # «FC» no le dice nada
    assert 'codigo' not in {c['clave'] for c in x['campos']}  # la de los códigos de IVA solo la pide quien calcula impuestos
    aprender(cfg, cons)
    log = _log(cfg, cons)
    assert log['leido'] and not log['formatos'][0]['nuevo'] and log['faltan'] == {'columnas': 0, 'documentos': 0, 'sociedades': 0}
    assert sorted(leidas(cfg)) == ['C-1', 'V-1', 'V-2']
    preguntas = []
    monkeypatch.setattr(ui, 'si_no', lambda q, d=True: preguntas.append(q) or False)
    monkeypatch.setattr(ui, 'elegir', lambda q, *a: preguntas.append(q) or pytest.fail(q))
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0 and preguntas == ['¿Abro el informe?']  # la comparación ya los conoce
    assert CMP.ultimo['totales']['ok'] == 5


def test_sin_las_columnas_que_hacen_falta_no_se_guarda(dos):
    cfg, cons = dos
    firma = _log(cfg, cons)['formatos'][0]['firma']
    with pytest.raises(ValueError, match='Falta decir qué columna es: Base imponible'):
        Q.guardar_columnas(cfg, firma, {'base': []})
    with pytest.raises(ValueError, match='no está en el fichero'):
        Q.guardar_columnas(cfg, firma, {'base': [99]})
    with pytest.raises(ValueError, match='no está en el fichero'):
        Q.guardar_columnas(cfg, firma, {'inventado': [1]})
    with pytest.raises(ValueError, match='ya no está'):
        Q.guardar_columnas(cfg, 'otra', {})
    assert not L.cargar_perfiles() and _log(cfg, cons)['formatos'][0]['nuevo']


# ------------------------------------------------------------------ qué ficheros son de un mismo programa
def test_al_anadir_una_columna_el_programa_sigue_siendo_el_mismo(dos):
    """En diciembre el listado trae una columna más: es otro formato, pero del mismo programa. Lo que ya se sabía de él sigue valiendo."""
    cfg, cons = dos
    aprender(cfg, cons)
    Q.renombrar(cfg, _log(cfg, cons)['id'], '  El de  siempre ')
    antes = _log(cfg, cons)
    carpeta = os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])
    dic = B.factura('E1', 'E', '', 'V-9', date(2026, 12, 3), B.HIPER, [(21, 50.0, 10.5)])
    _csv(os.path.join(carpeta, 'Listado diciembre.csv'), [CAB + ['Vencimiento'], _fila_log(dic) + ['31/01/2027']])
    ahora = _log(cfg, cons)
    assert ahora['id'] == antes['id'] and ahora['nombre'] == 'El de siempre' and len(ahora['formatos']) == 2 and ahora['faltan']['columnas'] == 1
    Q.guardar_columnas(cfg, next(f['firma'] for f in ahora['formatos'] if f['nuevo']), LAS_SUYAS)
    ahora = _log(cfg, cons)
    assert ahora['faltan'] == dict.fromkeys(ahora['faltan'], 0)  # ni documentos por decir
    # y si se quitan los ficheros de antes, tampoco se pierde nada
    os.remove(os.path.join(carpeta, 'Listado noviembre.csv'))
    ahora = _log(cfg, cons)
    assert ahora['id'] == antes['id'] and ahora['nombre'] == 'El de siempre'


@pytest.mark.parametrize('clave, nombre', [
    ('generico', 'Programa de Arbea Logística, S.L.'), ('aeat', 'Formato de la AEAT'), ('aeat_irpf', 'Formato de la AEAT'), ('odoo', 'Odoo'),
    ('a3asesor', 'a3ASESOR'), ('holded', 'Holded'), ('contasol', 'ContaSol'), ('bc', 'Business Central'), ('bc_es', 'Business Central'),
    ('netsuite', 'NetSuite'), ('sap', 'SAP'), ('sage50', 'Sage 50'), ('sage50_oficial', 'Sage 50'), ('sage200', 'Sage 200')])
def test_se_reconoce_de_que_programa_es_cada_libro(clave, nombre, tmp_path, monkeypatch):
    assert clave in FORMATOS
    cfg, cons = montar(tmp_path, monkeypatch, clave)
    p, = Q.pantalla(cfg, cons)['programas']  # el de ventas y el de compras, juntos
    assert (p['nombre'], p['ficheros'], p['faltan']['columnas'], p['faltan']['documentos']) == (nombre, 2, 0, 0)


def test_que_formatos_van_juntos():
    def x(firma, nif, titulos=(), ruta='', socs=()):
        return {'firma': firma, 'nif': nif, 'titulos': list(titulos), 'ruta': ruta or firma, 'sociedades': {n: (1, n) for n in socs}}
    sap, sage = ['Posting Date', 'Tax Base Amount'], ['Asiento', 'Base rec.']
    junta = lambda *xs, g=None: [sorted(p['formatos']) for p in Q.agrupar(xs, g or {}).values()]  # noqa: E731
    assert junta(x('a', 'N1'), x('b', 'N1'), x('c', 'N2')) == [['a', 'b'], ['c']]  # por sociedad
    assert junta(x('a', 'N1'), x('b', 'N2'), x('g', '', socs=['N1', 'N2', '-'])) == [['a', 'b', 'g']]  # el del grupo los une
    assert junta(x('a', 'N1', sap), x('b', 'N1', sage)) == [['a'], ['b']]  # la sociedad ha cambiado de programa
    assert junta(x('a', 'N1', sap), x('b', 'N1')) == [['a', 'b']]  # el otro no se reconoce
    assert junta(x('a', 'N1', sap, 'uno.xlsx'), x('b', 'N1', sage, 'uno.xlsx')) == [['a', 'b']]  # dos hojas del mismo fichero
    guardado = {'viejo': {'formatos': ['a'], 'marca': 'SAP', 'sociedades': ['N1']}}
    assert junta(x('b', 'N1', sap), x('c', 'N9'), g=guardado) == [['a', 'b'], ['c']]
    socs = [{'nif': 'N1', 'nombre': 'Uno'}, {'nif': 'N2', 'nombre': 'Dos'}, {'nif': 'N3', 'nombre': 'Tres'}]
    progs = Q.agrupar([x('a', 'N1', sap), x('b', 'N2', sap), x('c', 'N3'), x('d', '', socs=['N8', 'N9'])], {})
    assert list(Q.nombres(progs, socs).values()) == ['Programa contable', 'SAP', 'SAP · Dos', 'Programa de Tres']


# ------------------------------------------------------------------ columnas, documentos y sociedades
def test_la_columna_de_las_que_no_se_envian_al_sii(dos):
    """Se reconoce por su título; si el programa la llama de otra forma, la dice la persona. El programa sigue siendo el mismo."""
    cfg, cons = dos
    aprender(cfg, cons)
    antes, carpeta = _log(cfg, cons), os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])
    assert _columna(antes['formatos'][0], 'excluida') == []
    fila = _fila_log(LOG[0])[:1] + ['V-8'] + _fila_log(LOG[0])[2:]
    _csv(os.path.join(carpeta, 'Listado diciembre.csv'), [CAB + ['No enviar al SII'], fila + ['Sí']])
    ahora = _log(cfg, cons)
    assert ahora['id'] == antes['id'] and len(ahora['formatos']) == 1 and ahora['formatos'][0]['ficheros'] == 2 and not ahora['faltan']['columnas']
    f = ahora['formatos'][0]
    assert (f['fichero'], [f['titulos'][i] for i in _columna(f, 'excluida')], f['ejemplos'][-1]) == ('Listado diciembre.csv', ['No enviar al SII'], 'Sí')
    excluidas = lambda: [f['numero'] for f in leidos.leer(cfg)['facturas'] if f['excluida']]  # noqa: E731
    assert excluidas() == ['V-8']
    Q.guardar_columnas(cfg, f['firma'], {'excluida': []})
    assert excluidas() == []
    # con otro título es un formato nuevo del mismo programa
    _csv(os.path.join(carpeta, 'Listado diciembre.csv'), [CAB + ['Fuera'], fila + ['X']])
    f = next(f for f in _log(cfg, cons)['formatos'] if f['nuevo'])
    Q.guardar_columnas(cfg, f['firma'], dict(LAS_SUYAS, excluida=[len(CAB)]))
    assert excluidas() == ['V-8'] and _log(cfg, cons)['id'] == antes['id']


def test_que_documentos_son_abonos(dos):
    """«AC» no dice que sea un abono y viene en positivo: sin decirlo, sería una venta más."""
    cfg, cons = dos
    aprender(cfg, cons)
    assert leidas(cfg) == {'V-1': ('E', 1000, False), 'V-2': ('E', 100, True), 'C-1': ('R', 400, False)}
    p = _log(cfg, cons)
    assert p['documentos']['columna'] == 'Clase doc.' and p['documentos']['distingue']
    assert [(x['valor'], x['lineas'], x['es']) for x in p['documentos']['filas']] == [('FC', 1, 'E'), ('AC', 1, 'E-'), ('FP', 1, 'R')]
    Q.guardar_documentos(cfg, p['id'], {'AC': 'E'}, {})
    assert not _log(cfg, cons)['documentos']['distingue'] and leidas(cfg)['V-2'] == ('E', 100, None)  # ningún documento es un abono: el libro no lo dice
    Q.guardar_documentos(cfg, p['id'], {'AC': '-'}, {})
    assert 'V-2' not in leidas(cfg)  # no se lee
    with pytest.raises(ValueError, match='Elige qué es «AC»'):
        Q.guardar_documentos(cfg, p['id'], {'AC': ''}, {})
    with pytest.raises(ValueError, match='ya no tiene ningún libro'):
        Q.guardar_documentos(cfg, 'otro', {}, {})


def test_un_documento_nuevo_se_avisa_hasta_que_se_diga_que_es(dos):
    cfg, cons = dos
    aprender(cfg, cons)
    otra = dict(B.factura('X1', 'E', '', 'Z-1', date(2026, 11, 28), B.HIPER, [(21, 10.0, 2.1)]))
    CODIGOS_LOG['X1'] = ('ZZ', 'V1')
    _csv(os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'], 'Listado noviembre.csv'), [CAB] + [_fila_log(f) for f in LOG + [otra]])
    p = _log(cfg, cons)
    assert p['faltan']['documentos'] == 1 and [x['es'] for x in p['documentos']['filas'] if x['valor'] == 'ZZ'] == [None]
    assert 'Z-1' not in leidas(cfg)
    Q.guardar_documentos(cfg, p['id'], {'ZZ': 'E'}, {})
    assert leidas(cfg)['Z-1'] == ('E', 10, False) and not _log(cfg, cons)['faltan']['documentos']


def test_las_lineas_que_no_dicen_que_documento_son_tambien_se_piden(dos):
    cfg, cons = dos
    aprender(cfg, cons)
    otra = dict(B.factura('X2', 'R', '', 'C-9', date(2026, 11, 28), B.VALDEMAR, [(21, 30.0, 6.3)]))
    CODIGOS_LOG['X2'] = ('', 'P1')
    _csv(os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'], 'Listado noviembre.csv'), [CAB] + [_fila_log(f) for f in LOG + [otra]])
    p = _log(cfg, cons)
    assert [(x['valor'], x['lineas'], x['es']) for x in p['documentos']['filas']][-1] == ('(vacío)', 1, None) and p['faltan']['documentos'] == 1
    assert 'C-9' not in leidas(cfg)
    Q.guardar_documentos(cfg, p['id'], {'(vacío)': 'R'}, {})
    assert leidas(cfg)['C-9'][:2] == ('R', 30) and not _log(cfg, cons)['faltan']['documentos']


def test_un_fichero_que_no_dice_de_que_libro_es(dos):
    """Ni el nombre, ni las columnas, ni el SII lo dicen: se pregunta y se recuerda."""
    cfg, cons = dos
    aprender(cfg, cons)
    nueva = B.factura('E3', 'E', '', 'NO-ESTA', date(2026, 11, 28), B.HIPER, [(21, 70.0, 14.7)])
    _csv(os.path.join(cfg['rutas']['libros_contables'], AGRO['carpeta'], 'Noviembre.csv'),
         [['Número', 'Fecha factura', 'CIF', 'Código IVA', 'Base', 'IVA'], ['NO-ESTA', '28/11/2026', nueva['nif'], 'S1', '70,00', '14,70']])
    f = next(f for f in _agro(cfg, cons)['formatos'] if f['nuevo'])
    Q.guardar_columnas(cfg, f['firma'], {})
    p = _agro(cfg, cons)
    x = next(x for x in p['libros'] if x['fichero'] == 'Noviembre.csv')
    assert x['es'] is None and p['faltan']['documentos'] == 1 and {y['es'] for y in p['libros']} == {None, 'E', 'R'}
    assert 'NO-ESTA' not in leidas(cfg, AGRO['nif'])
    with pytest.raises(ValueError, match='cada fichero'):
        Q.guardar_documentos(cfg, p['id'], {}, {x['clave']: 'columna'})
    Q.guardar_documentos(cfg, p['id'], {}, {x['clave']: 'E'})
    assert not _agro(cfg, cons)['faltan']['documentos'] and leidas(cfg, AGRO['nif'])['NO-ESTA'][:2] == ('E', 70)


def test_de_que_sociedad_es_cada_nombre(dos):
    """El listado de un grupo, con un nombre que no se parece a ninguna sociedad ni tiene facturas en el SII."""
    cfg, cons = dos
    raiz = cfg['rutas']['libros_contables']
    for s in (B.SOC, AGRO):
        for f in os.listdir(os.path.join(raiz, s['carpeta'])):
            os.remove(os.path.join(raiz, s['carpeta'], f))
    fila = lambda soc, num, base: ['Venta', soc, num, '10/11/2026', B.HIPER[1], 'Hiper', 'S1', _n(base), _n(base * .21), _n(base * 1.21)]  # noqa: E731
    _csv(os.path.join(raiz, 'Grupo.csv'), [['Tipo', 'Empresa', 'Nº factura', 'Fecha factura', 'NIF', 'Nombre', 'Código IVA', 'Base', 'IVA', 'Total'],
                                           fila('ARBEA LOGISTICA', 'V-1', 1000), fila('PLANTA 7', 'P7-1', 300), fila('PLANTA 7', 'P7-2', 200)])
    firma = Q.pantalla(cfg, cons)['programas'][0]['formatos'][0]['firma']
    Q.guardar_columnas(cfg, firma, {})
    p, = Q.pantalla(cfg, cons)['programas']
    assert p['nombres']['columna'] == 'Empresa' and p['faltan']['sociedades'] == 1
    assert [(x['valor'], x['lineas'], x['nif']) for x in p['nombres']['filas']] == [('ARBEA LOGISTICA', 1, SOC), ('PLANTA 7', 2, None)]
    assert list(leidas(cfg)) == ['V-1'] and not leidas(cfg, AGRO['nif'])
    Q.guardar_sociedades(cfg, p['id'], {'PLANTA 7': AGRO['nif']})
    assert sum(b for _, b, _ in leidas(cfg, AGRO['nif']).values()) == 500
    p, = Q.pantalla(cfg, cons)['programas']
    assert p['sociedades'] == [B.SOC['nombre'], AGRO['nombre']] and not p['faltan']['sociedades']
    Q.guardar_sociedades(cfg, p['id'], {'PLANTA 7': '-'})
    assert not leidas(cfg, AGRO['nif']) and not Q.pantalla(cfg, cons)['programas'][0]['faltan']['sociedades']
    with pytest.raises(ValueError, match='Elige de qué sociedad es «PLANTA 7»'):
        Q.guardar_sociedades(cfg, p['id'], {'PLANTA 7': 'X'})


def test_los_titulos_repetidos_no_son_un_documento(dos):
    """Un listado que repite los títulos en cada página y agrupa por tipo: solo cuentan las líneas con importes."""
    cfg, cons = dos
    aprender(cfg, cons)
    _csv(os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'], 'Listado noviembre.csv'),
         [CAB] + [_fila_log(f) for f in LOG[:2]] + [CAB, ['GRUPO 7'] + [''] * 8, _fila_log(LOG[2])])
    p = _log(cfg, cons)
    assert [(x['valor'], x['lineas']) for x in p['documentos']['filas']] == [('FC', 1), ('AC', 1), ('FP', 1)] and not p['faltan']['documentos']


def test_dos_columnas_con_el_mismo_titulo(tmp_path):
    """El listado repite «Importe» y tiene una columna sin título: cada una se guarda y se vuelve a encontrar."""
    ruta = str(tmp_path / 'Ventas.xlsx')
    wb = openpyxl.Workbook()
    for f in (['', 'Nº factura', 'Fecha factura', 'NIF', 'Importe', 'Importe', 'Importe', ''], ['Venta', 'V-1', date(2026, 11, 3), B.HIPER[1], 100, 21, 121, 'S1']):
        wb.active.append(f)
    wb.save(ruta)
    fmt = L.Formato(ruta)
    fmt.columnas.update(base=[4], cuota=[5], total=6, libro=0)
    fmt.codigo_iva = fmt.titulo_de(7)
    fmt.guardar()
    otra = L.Formato(ruta)
    assert {k: otra.columnas[k] for k in ('base', 'cuota', 'total', 'libro')} == {'base': [4], 'cuota': [5], 'total': 6, 'libro': 0}
    assert L.columna_codigo(otra) == 7 and otra.columna_de('Importe') == 6  # como se guardaban antes: la última
    assert Q._rotulos({'titulos': otra.cabecera})[4:] == ['Importe (columna E)', 'Importe (columna F)', 'Importe (columna G)', 'Columna H, sin título']


# ------------------------------------------------------------------ lo que pide la ventana
def test_la_ventana_de_principio_a_fin(dos):
    cfg, _ = dos
    v = A.Api()
    r = v.equivalencias()
    assert r['ok'] and r['puede'] and len(r['programas']) == 2 and [k for k, _ in r['documentos']] == ['E', 'E-', 'R', 'R-', '-']
    log = next(p for p in r['programas'] if p['ficheros'] == 1)
    assert v.equivalencia_columnas(log['formatos'][0]['firma'], {'base': []}) == {'ok': False, 'mensaje': 'Falta decir qué columna es: Base imponible.'}
    assert v.equivalencia_columnas(log['formatos'][0]['firma'], LAS_SUYAS) == {'ok': True}
    assert v.equivalencia_documentos(log['id'], {'FC': 'E', 'AC': 'E-', 'FP': 'R'}) == {'ok': True}
    assert v.equivalencia_nombre(log['id'], 'Mi programa') == {'ok': True}
    r = v.equivalencias()
    log = next(p for p in r['programas'] if p['ficheros'] == 1)
    assert log['nombre'] == 'Mi programa' and log['propio'] and log['leido']
    assert v.equivalencia_nombre(log['id'], '') == {'ok': True}
    log = next(p for p in v.equivalencias()['programas'] if p['ficheros'] == 1)
    assert log['nombre'] == 'Programa de Arbea Logística, S.L.' and not any(log['faltan'].values())
    assert not v.equivalencia_sociedades(log['id'], {'x': 'nadie'})['ok'] and not v.equivalencia_nombre('otro', 'x')['ok']
    json.dumps(v.equivalencias())  # todo puede ir a la ventana


def test_un_fichero_que_no_se_puede_leer_se_dice(dos):
    cfg, cons = dos
    _csv(os.path.join(cfg['rutas']['libros_contables'], AGRO['carpeta'], 'notas.csv'), [['hola', 'adiós'], ['1', '2']])
    r = Q.pantalla(cfg, cons)
    assert [x['fichero'] for x in r['ilegibles']] == ['notas.csv'] and len(r['programas']) == 2
    assert 'títulos' in r['ilegibles'][0]['motivo']


def test_lo_que_han_guardado_otros_no_se_pierde(dos):
    """El fichero de los programas lo comparten los módulos (modulos.py): al guardar aquí, lo suyo sigue tal cual."""
    cfg, cons = dos
    ruta = E.ruta(cfg, leidos.FICHERO)
    suyo = {'version': 2, 'programas': {}, 'reparto': {'E|v1|*': {'codigo': 'V1'}}, 'grupo': {'dominante': SOC}}
    C.escribir_json(ruta, suyo)
    aprender(cfg, cons)
    Q.renombrar(cfg, _log(cfg, cons)['id'], 'El mío')
    with open(ruta, encoding='utf-8') as f:
        d = json.load(f)
    assert {k: d[k] for k in ('reparto', 'grupo')} == {k: suyo[k] for k in ('reparto', 'grupo')}
    assert sorted(p.get('nombre') or '' for p in d['programas'].values()) == ['', 'El mío']
