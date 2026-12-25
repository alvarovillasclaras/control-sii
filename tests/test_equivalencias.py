"""Las equivalencias de cada programa contable: qué es cada columna, qué documentos son ventas, compras o abonos, de qué sociedad es cada
nombre y a dónde va cada código de IVA, sin mezclar los de dos programas. Datos inventados."""
import csv
import json
import os
from datetime import date
from decimal import Decimal

import openpyxl
import pytest

import libros_erp as B
from controlsii import comparar as CMP
from controlsii import config as C
from controlsii import equipo as E
from controlsii import equivalencias as Q
from controlsii import iva as V
from controlsii import libros as L
from controlsii import ui
from controlsii.ventana import api as A
from formatos_erp import FORMATOS
from test_iva import MES, SOC, _sin_preguntas, casillas, montar

D = Decimal
AGRO = {'nif': B.cif('B', '0010006'), 'nombre': 'Arbea Agro, S.L.', 'carpeta': '03. ARBEA AGRO'}
# lo de Logística lo lleva un programa: todo en un listado, con sus propios nombres («P1» es una compra de aquí)
CAB = ['Clase doc.', 'Nº factura', 'Fecha factura', 'NIF', 'Nombre', 'Grupo fiscal', 'Base imponible', 'Cuota IVA', 'Total']
LOG = [B.factura('E1', 'E', '', 'V-1', date(2026, 11, 3), B.HIPER, [(21, 1000.0, 210.0)]),
       B.factura('E2', 'E', '', 'V-2', date(2026, 11, 20), B.HIPER, [(21, 100.0, 21.0)], clase='abono'),  # en positivo: solo lo dice su clase
       B.factura('R1', 'R', '', 'C-1', date(2026, 11, 5), B.VALDEMAR, [(21, 400.0, 84.0)])]
LAS_SUYAS = {'libro': [CAB.index('Clase doc.')], 'codigo': [CAB.index('Grupo fiscal')]}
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
    monkeypatch.setattr(V.E, 'quien', lambda: {'pc': 'PC-ANA', 'usuario': 'Ana'})
    _sin_preguntas(monkeypatch)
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


def _columna(x, campo):
    return next(c['columnas'] for c in x['campos'] if c['clave'] == campo)


def aprender(cfg, cons):
    """Lo que haría una persona en la pantalla: guardar las columnas propuestas, con la del código y la del tipo de documento, que con esos
    nombres y esos valores no se saben, y decir qué es cada documento."""
    for p in (_log(cfg, cons), _agro(cfg, cons)):
        for f in p['formatos']:
            Q.guardar_columnas(cfg, f['firma'], LAS_SUYAS if len(p['formatos']) == 1 else {})
    Q.guardar_documentos(cfg, _log(cfg, cons)['id'], {'FC': 'E', 'AC': 'E-', 'FP': 'R'}, {})


# ------------------------------------------------------------------ un formato nuevo se aprende aquí
def test_un_formato_nuevo_se_aprende_en_la_pantalla_y_vale_para_comparar(dos, monkeypatch):
    cfg, cons = dos
    r = V.resumen(cfg, cons)
    assert r['meses'] == [] and [(a['va'], a['que']) for a in r['avisos']] == [('equivalencias', 'columnas')] * 2
    log, agro = _log(cfg, cons), _agro(cfg, cons)
    assert (log['leido'], log['ficheros'], len(log['formatos']), log['faltan']['columnas']) == (False, 1, 1, 1)
    # los dos ficheros de Agro son de un mismo programa, aunque sus columnas no sean iguales
    assert agro['ficheros'] == 2 and len(agro['formatos']) == 2 and log['id'] != agro['id']
    x = log['formatos'][0]
    assert x['nuevo'] and [x['titulos'][i] for i in _columna(x, 'numero') + _columna(x, 'base')] == ['Nº factura', 'Base imponible']
    assert x['ejemplos'][:2] == ['FC', 'V-1'] and _columna(x, 'codigo') == _columna(x, 'libro') == []  # «Grupo fiscal» y «FC» no le dicen nada
    aprender(cfg, cons)
    log = _log(cfg, cons)
    assert log['leido'] and not log['formatos'][0]['nuevo'] and log['faltan'] == {'codigos': 2, 'columnas': 0, 'documentos': 0, 'sociedades': 0}
    assert V.resumen(cfg, cons)['meses'] == [MES]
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


# ------------------------------------------------------------------ cada programa, con sus códigos
def test_el_mismo_codigo_en_dos_programas_no_se_mezcla(dos):
    cfg, cons = dos
    aprender(cfg, cons)
    V.poner_grupo(cfg, [B.SOC['nif'], AGRO['nif']], B.SOC['nif'])
    p1 = [x for x in V.lista_reparto(cfg, cons)['filas'] if x['codigo'] == 'P1']
    assert sorted((x['propuesto'], x['facturas'], x['confirmado']) for x in p1) == [('interior', 1, False), ('ue', 1, False)]
    log, agro = _log(cfg, cons), _agro(cfg, cons)
    suyo = next(x for x in log['codigos'] if x['codigo'] == 'P1')
    assert V.confirmar(cfg, [suyo]) == 1
    assert [x['confirmado'] for x in _log(cfg, cons)['codigos'] if x['codigo'] == 'P1'] == [True]
    assert [(x['concepto'], x['confirmado']) for x in _agro(cfg, cons)['codigos'] if x['codigo'] == 'P1'] == [('ue', False)]
    assert _agro(cfg, cons)['faltan']['codigos'] == 2 and len(agro['codigos']) == 2
    c = casillas(cfg, cons)
    assert (c[45], c[46]) == (400, 84) and 21 not in c
    c = casillas(cfg, cons, nif=AGRO['nif'])
    assert (c[21], c[22], c[53], c[54]) == (5000, 1050, 5000, 1050) and 45 not in c


def test_al_anadir_una_columna_el_programa_sigue_siendo_el_mismo(dos):
    """En diciembre el listado trae una columna más: es otro formato, pero del mismo programa. Lo que ya se sabía de él sigue valiendo."""
    cfg, cons = dos
    aprender(cfg, cons)
    V.confirmar(cfg, _log(cfg, cons)['codigos'])
    Q.renombrar(cfg, _log(cfg, cons)['id'], '  El de  siempre ')
    antes = _log(cfg, cons)
    carpeta = os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])
    dic = B.factura('E1', 'E', '', 'V-9', date(2026, 12, 3), B.HIPER, [(21, 50.0, 10.5)])
    _csv(os.path.join(carpeta, 'Listado diciembre.csv'), [CAB + ['Vencimiento'], _fila_log(dic) + ['31/01/2027']])
    ahora = _log(cfg, cons)
    assert ahora['id'] == antes['id'] and ahora['nombre'] == 'El de siempre' and len(ahora['formatos']) == 2 and ahora['faltan']['columnas'] == 1
    Q.guardar_columnas(cfg, next(f['firma'] for f in ahora['formatos'] if f['nuevo']), LAS_SUYAS)
    ahora = _log(cfg, cons)
    assert ahora['faltan'] == dict.fromkeys(ahora['faltan'], 0)  # ni códigos ni documentos por decir
    # y si se quitan los ficheros de antes, tampoco se pierde nada
    os.remove(os.path.join(carpeta, 'Listado noviembre.csv'))
    ahora = _log(cfg, cons)
    assert ahora['id'] == antes['id'] and [(x['codigo'], x['confirmado']) for x in ahora['codigos']] == [('V1', True)]


def test_lo_confirmado_con_la_0_2_48_sigue_valiendo(dos):
    """Antes los códigos eran comunes a todos los programas. Lo ya confirmado vale para los que hay y se guarda con cada uno."""
    cfg, cons = dos
    aprender(cfg, cons)
    V._escribir(cfg, {'version': 1, 'reparto': {'E|v1': {'codigo': 'V1', 'concepto': 'general', 'tipo': None}, 'R|p1': {'codigo': 'P1', 'concepto': 'sii', 'tipo': 21.0}},
                      'ajustes': {}, 'grupo': None})
    assert sorted((x['codigo'], x['concepto'], x['confirmado']) for x in V.lista_reparto(cfg, cons)['filas']) == [
        ('P1', 'sii', True), ('P1', 'sii', True), ('S1', 'general', False), ('V1', 'general', True)]
    log, agro = _log(cfg, cons), _agro(cfg, cons)
    V.confirmar(cfg, [dict(next(x for x in log['codigos'] if x['codigo'] == 'P1'), concepto='interior')])
    with open(E.ruta(cfg, V.FICHERO), encoding='utf-8') as f:
        d = json.load(f)
    assert {k: x['concepto'] for k, x in d['reparto'].items() if k.startswith('R|p1')} == {
        'R|p1|' + log['id']: 'interior', 'R|p1|' + agro['id']: 'sii', 'R|p1|*': 'sii'}
    assert d['version'] == 2 and set(d['programas']) == {log['id'], agro['id']}


def test_sin_codigos_el_reparto_es_comun(tmp_path, monkeypatch):
    """Lo que se reparte por el tipo de IVA significa lo mismo venga de donde venga: se confirma una vez."""
    cfg, cons = montar(tmp_path, monkeypatch, 'holded')
    p, = Q.pantalla(cfg, cons)['programas']
    assert p['nombre'] == 'Holded' and p['sin_codigos'] and {x['clave'].rsplit('|', 1)[1] for x in p['codigos']} == {'*'}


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
def test_la_columna_del_codigo_la_dice_la_persona(dos):
    cfg, cons = dos
    aprender(cfg, cons)
    firma = _log(cfg, cons)['formatos'][0]['firma']
    assert [x['codigo'] for x in _log(cfg, cons)['codigos']] == ['V1', 'P1'] and not _log(cfg, cons)['sin_codigos']
    Q.guardar_columnas(cfg, firma, {'codigo': []})
    p = _log(cfg, cons)
    assert p['sin_codigos'] and [x['codigo'] for x in p['codigos']] == ['IVA 21 %', 'IVA 21 %'] and _columna(p['formatos'][0], 'codigo') == []
    # y también puede quitarse una que se había reconocido sola
    f = next(f for f in _agro(cfg, cons)['formatos'] if f['fichero'] == 'Compras 2026.csv')
    assert f['titulos'][_columna(f, 'codigo')[0]] == 'Código IVA'
    Q.guardar_columnas(cfg, f['firma'], {'codigo': []})
    assert [x['codigo'] for x in _agro(cfg, cons)['codigos']] == ['S1', 'IVA 21 % · compras a otros países de la UE, según el SII']


def test_la_columna_de_las_que_no_se_envian_al_sii(dos):
    """Se reconoce por su título; si el programa la llama de otra forma, la dice la persona. El programa sigue siendo el mismo."""
    cfg, cons = dos
    aprender(cfg, cons)
    V.confirmar(cfg, _log(cfg, cons)['codigos'])
    antes, carpeta = _log(cfg, cons), os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])
    assert _columna(antes['formatos'][0], 'excluida') == []
    fila = _fila_log(LOG[0])[:1] + ['V-8'] + _fila_log(LOG[0])[2:]
    _csv(os.path.join(carpeta, 'Listado diciembre.csv'), [CAB + ['No enviar al SII'], fila + ['Sí']])
    ahora = _log(cfg, cons)
    assert ahora['id'] == antes['id'] and len(ahora['formatos']) == 1 and ahora['formatos'][0]['ficheros'] == 2 and not ahora['faltan']['columnas']
    f = ahora['formatos'][0]
    assert (f['fichero'], [f['titulos'][i] for i in _columna(f, 'excluida')], f['ejemplos'][-1]) == ('Listado diciembre.csv', ['No enviar al SII'], 'Sí')
    excluidas = lambda: [f['numero'] for f in V.leer(cfg)['facturas'] if f['excluida']]  # noqa: E731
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
    c = casillas(cfg, cons)
    assert (c[150], c[152], c[25], c[26]) == (1000, 210, 100, 21)
    p = _log(cfg, cons)
    assert p['documentos']['columna'] == 'Clase doc.' and p['documentos']['distingue']
    assert [(x['valor'], x['lineas'], x['es']) for x in p['documentos']['filas']] == [('FC', 1, 'E'), ('AC', 1, 'E-'), ('FP', 1, 'R')]
    Q.guardar_documentos(cfg, p['id'], {'AC': 'E'}, {})
    # ningún documento es un abono: entonces lo dice el SII, donde es una rectificativa
    assert not _log(cfg, cons)['documentos']['distingue'] and casillas(cfg, cons)[25] == 100
    Q.guardar_documentos(cfg, p['id'], {'AC': '-'}, {})
    assert 25 not in casillas(cfg, cons) and casillas(cfg, cons)[150] == 1000  # no se lee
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
    aviso = next(a for a in V.resumen(cfg, cons, MES)['avisos'] if a.get('que') == 'documentos')
    assert aviso['titulo'] == 'No sé si son ventas o compras: «ZZ»' and aviso['programa'] == p['id']
    assert casillas(cfg, cons)[150] == 1000
    Q.guardar_documentos(cfg, p['id'], {'ZZ': 'E'}, {})
    assert casillas(cfg, cons)[150] == 1010 and not _log(cfg, cons)['faltan']['documentos']


def test_las_lineas_que_no_dicen_que_documento_son_tambien_se_piden(dos):
    cfg, cons = dos
    aprender(cfg, cons)
    otra = dict(B.factura('X2', 'R', '', 'C-9', date(2026, 11, 28), B.VALDEMAR, [(21, 30.0, 6.3)]))
    CODIGOS_LOG['X2'] = ('', 'P1')
    _csv(os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'], 'Listado noviembre.csv'), [CAB] + [_fila_log(f) for f in LOG + [otra]])
    p = _log(cfg, cons)
    assert [(x['valor'], x['lineas'], x['es']) for x in p['documentos']['filas']][-1] == ('(vacío)', 1, None) and p['faltan']['documentos'] == 1
    assert casillas(cfg, cons)[45] == 400
    Q.guardar_documentos(cfg, p['id'], {'(vacío)': 'R'}, {})
    assert casillas(cfg, cons)[45] == 430 and not _log(cfg, cons)['faltan']['documentos']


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
    assert any(a['titulo'] == 'No sé si es el libro de ventas o el de compras: «Noviembre.csv»' for a in V.resumen(cfg, cons, MES)['avisos'])
    with pytest.raises(ValueError, match='cada fichero'):
        Q.guardar_documentos(cfg, p['id'], {}, {x['clave']: 'columna'})
    Q.guardar_documentos(cfg, p['id'], {}, {x['clave']: 'E'})
    assert not _agro(cfg, cons)['faltan']['documentos'] and casillas(cfg, cons, nif=AGRO['nif'])[150] == 2070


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
    assert any(a.get('que') == 'sociedades' and '«PLANTA 7»' in a['titulo'] for a in V.resumen(cfg, cons, MES)['avisos'])
    Q.guardar_sociedades(cfg, p['id'], {'PLANTA 7': AGRO['nif']})
    assert casillas(cfg, cons, nif=AGRO['nif'])[150] == 500
    p, = Q.pantalla(cfg, cons)['programas']
    assert p['sociedades'] == [B.SOC['nombre'], AGRO['nombre']] and not p['faltan']['sociedades']
    Q.guardar_sociedades(cfg, p['id'], {'PLANTA 7': '-'})
    assert 150 not in casillas(cfg, cons, nif=AGRO['nif']) and not Q.pantalla(cfg, cons)['programas'][0]['faltan']['sociedades']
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


# ------------------------------------------------------------------ lo que se comprueba con el SII
def test_una_compra_de_la_ue_repartida_como_si_fuera_de_aqui_se_ve(dos):
    """El libro ya trae la cuota de la compra a la UE. Confirmada como una compra de aquí, cuadran la base, la cuota y lo deducible, pero
    falta el IVA devengado."""
    cfg, cons = dos
    aprender(cfg, cons)
    V.poner_grupo(cfg, [B.SOC['nif'], AGRO['nif']], B.SOC['nif'])
    V.confirmar(cfg, _log(cfg, cons)['codigos'] + _agro(cfg, cons)['codigos'])
    r = V.resumen(cfg, cons, MES)
    assert [s['estado'] for s in r['sociedades']] == ['lista', 'lista']
    p1 = next(x for x in _agro(cfg, cons)['codigos'] if x['codigo'] == 'P1')
    V.confirmar(cfg, [dict(p1, concepto='interior')])
    r = V.resumen(cfg, cons, MES)
    assert r['sociedades'][1]['estado'] == 'revisar'
    assert next(a['detalle'] for a in r['avisos'] if a.get('nif') == AGRO['nif']) == 'El IVA devengado es 420,00 € en el libro y 1.470,00 € en el SII'
    f = V.ficha(cfg, cons, AGRO['nif'], MES)
    assert [(c['clase'], c['titulo']) for c in f['controles']] == [
        ('p-ok', 'Ventas: el libro cuadra con el SII'), ('p-ok', 'Compras: el libro cuadra con el SII'),
        ('p-mal', 'El IVA devengado no coincide con el del SII'), ('p-ok', 'El IVA deducible coincide con el del SII'),
        ('p-ok', 'Todos los códigos de IVA están confirmados')]
    # y una venta que no se declara, lo mismo
    s1 = next(x for x in _agro(cfg, cons)['codigos'] if x['codigo'] == 'S1')
    V.confirmar(cfg, [p1, dict(s1, concepto='nada')])
    assert 'El IVA devengado es 1.050,00 € en el libro y 1.470,00 € en el SII' in [a['detalle'] for a in V.resumen(cfg, cons, MES)['avisos']]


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
    assert v.iva_confirmar(log['codigos'])['cambiados'] == 2
    assert v.equivalencia_nombre(log['id'], '') == {'ok': True}
    log = next(p for p in v.equivalencias()['programas'] if p['ficheros'] == 1)
    assert log['nombre'] == 'Programa de Arbea Logística, S.L.' and not log['faltan']['codigos']
    assert not v.equivalencia_sociedades(log['id'], {'x': 'nadie'})['ok'] and not v.equivalencia_nombre('otro', 'x')['ok']
    json.dumps(v.equivalencias())  # todo puede ir a la ventana


def test_un_fichero_que_no_se_puede_leer_se_dice(dos):
    cfg, cons = dos
    _csv(os.path.join(cfg['rutas']['libros_contables'], AGRO['carpeta'], 'notas.csv'), [['hola', 'adiós'], ['1', '2']])
    r = Q.pantalla(cfg, cons)
    assert [x['fichero'] for x in r['ilegibles']] == ['notas.csv'] and len(r['programas']) == 2
    assert any(a['titulo'] == 'No puedo leer «notas.csv»' and 'títulos' in a['detalle'] for a in V.resumen(cfg, cons)['avisos'])
