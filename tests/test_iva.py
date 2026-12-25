"""El IVA del mes por casillas: el cálculo del 322 con el libro de cada programa contable, lo que se propone para cada código, los
ajustes, la comprobación con el SII, el Excel y lo que pide la ventana. Datos inventados."""
import json
import os
import shutil
from collections import Counter
from datetime import date
from decimal import Decimal

import openpyxl
import pytest

import libros_erp as B
from controlsii import comparar as CMP
from controlsii import config as C
from controlsii import equipo as E
from controlsii import extraer as X
from controlsii import indice as I
from controlsii import iva as V
from controlsii import libros as L
from controlsii import ui
from controlsii.ventana import api as A
from formatos_erp import FORMATOS
from sii_comun import escribir_csv, num_factura_norm
from sii_consolidado import CAB_EMI_IVA

D = Decimal
SOC, MES = B.SOC['nif'], '2026/11'
# lo que tiene que salir de libros_erp.FACTURAS en noviembre, venga del programa que venga
CASILLAS = {150: 4000, 151: 21, 152: 840, 15: 300, 16: 10, 17: 30,                # ventas al 21 y al 10 %
            25: -200, 26: -42, 33: 400, 34: D('5.2'), 35: D('20.8'), 71: 3000,     # un abono, el recargo y una entrega a la UE
            21: 5000, 22: 1050, 23: 8000, 24: 1680,                                # las que liquida quien compra: devengado…
            45: 12870, 46: D('2675.2'), 53: 5000, 54: 1050, 57: -300, 58: -63,     # …y deducible, con las compras de aquí
            38: D('3578.8'), 62: D('3662.2'), 63: D('-83.4'), 64: 100, 65: D('-83.4'), 68: D('-83.4'), 70: D('-83.4')}


def _sin_preguntas(monkeypatch):
    """La comparación, aceptando lo que propone (como quien pulsa Intro)."""
    monkeypatch.setattr(ui, 'si_no', lambda q, d=True: False if q.startswith('¿Abro') else d)
    monkeypatch.setattr(ui, 'elegir', lambda q, o, d=1, grupos=None: d - 1)
    for k in ('texto', 'info', 'aviso', 'ok', 'tabla', 'titulo'):
        monkeypatch.setattr(ui, k, lambda *a, **kw: None)


def montar(tmp_path, monkeypatch, clave='netsuite', facturas=None, compara=True, sociedades=None):
    """Control SII con el SII y el libro de libros_erp.FACTURAS, con el formato de un programa que ya ha comparado una vez."""
    facturas = B.FACTURAS if facturas is None else facturas
    monkeypatch.setenv('SII_CONFIG', str(tmp_path / 'config.json'))
    monkeypatch.setenv('CONTROLSII_SIN_VENTANAS', '1')
    monkeypatch.setattr(E, 'quien', lambda: {'pc': 'PC-ANA', 'usuario': 'Ana'})
    _sin_preguntas(monkeypatch)
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'Control SII')
    cfg['sociedades'] = sociedades or [dict(B.SOC)]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    os.makedirs(cfg['rutas']['logs'], exist_ok=True)
    C.guardar(cfg)
    cons = B.escribir_sii(cfg['rutas']['descargas_aeat'], [(B.SOC, facturas)])
    escribir_csv(os.path.join(cons, X.FICHEROS['emitidas'][1]), CAB_EMI_IVA, [
        [str({'ID': f['id'], 'NIF_Titular': SOC, 'Ejercicio': f['fexp'].year, 'Periodo': '%02d' % f['fexp'].month, 'Num_Factura': f['num'],
              'Num_Factura_Norm': num_factura_norm(f['num']), 'Tipo_IVA': l[0], 'Base': '%.2f' % l[1], 'Cuota': '%.2f' % l[2],
              'Tipo_Recargo': l[3] or '', 'Cuota_Recargo': '%.2f' % l[4]}.get(c, '')) for c in CAB_EMI_IVA]
        for f in facturas if f['libro'] == 'E' and f['sii'] != 'no' for l in f['lineas']])
    carpeta = os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])
    os.makedirs(carpeta, exist_ok=True)
    libro = [f for f in facturas if f['sii'] != 'solo']
    B.volcar(dict(FORMATOS[clave], _compras=[f for f in libro if f['libro'] == 'R']), carpeta, libro)
    if compara:
        CMP.ejecutar(cfg, hoy=B.HOY)
    return C.cargar(), cons


def confirmar_todo(cfg, cons):
    V.confirmar(cfg, [{k: x[k] for k in ('clave', 'codigo', 'concepto', 'tipo')} for x in V.lista_reparto(cfg, cons)['filas']])


def casillas(cfg, cons, mes=MES, nif=SOC):
    _, por, _, _, cods, g = V._datos(cfg, cons)
    return V.calcular(por[nif, mes], cods, V.ajustes_de(g, nif, mes))['casillas']


# ------------------------------------------------------------------ las casillas
@pytest.mark.parametrize('clave', sorted(FORMATOS))
def test_las_mismas_casillas_con_el_libro_de_cada_programa(clave, tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch, clave)
    V.poner_grupo(cfg, [SOC], SOC)
    confirmar_todo(cfg, cons)
    assert casillas(cfg, cons) == CASILLAS
    r = V.resumen(cfg, cons, MES, hoy=B.HOY)
    # lo que el libro no trae y se ha sacado del SII, dicho
    assert [n.split(' de ')[0] for n in r['notas']] == {
        'generico': ['1 venta', 'El recargo'], 'holded': ['1 venta'], 'a3asesor': ['El recargo']}.get(clave, [])


def _factura(libro, partes, abono=False, clase='', i=0):
    """Una factura ya leída: partes = [(código, base, cuota)] o con el recargo detrás."""
    return {'id': i, 'libro': libro, 'numero': 'F%d' % i, 'norm': 'F%d' % i, 'numero_alt': '', 'nif_tit': SOC, 'nif': 'B', 'nombre': 'Alguien',
            'fecha': date(2026, 11, 3), 'mes': MES, 'abono': abono, 'base': sum(p[1] for p in partes), 'cuota': sum(p[2] for p in partes), 'partes': [
                {'codigo': p[0], 'base': p[1], 'cuota': p[2], 'recargo': (list(p) + [0.0])[3], 'base_recargo': p[1], 'clase': clase} for p in partes]}


def _calcula(facturas, reparto, **mas):
    """Las casillas de unas facturas con {código: concepto} (o (concepto, tipo))."""
    cods = {}
    for f in facturas:
        for p in f['partes']:
            c = reparto[p['codigo']]
            concepto, tipo = c if isinstance(c, tuple) else (c, 21)
            p['clave'] = V.clave_codigo(f['libro'], p['codigo'])
            cods[p['clave']] = {'concepto': concepto, 'tipo': D(str(tipo)), 'confirmado': True, 'habitual': None}
    return V.calcular(facturas, cods, **mas)


def test_lo_que_liquida_quien_compra_se_redondea_al_final():
    """Tres compras a la UE de 10,03 €: su 21 % es 2,1063 €. Sumado y redondeado son 6,32 €, no tres veces 2,11 €."""
    fs = [_factura('R', [('UE', 10.03, 0.0)], i=i) for i in range(3)]
    c = _calcula(fs, {'UE': 'ue'})['casillas']
    assert (c[21], c[22], c[53], c[54]) == (D('30.09'), D('6.32'), D('30.09'), D('6.32')) and c[63] == 0
    assert _calcula(fs, {'UE': ('ue', 4)})['casillas'][22] == D('1.20')  # y con otro tipo, si se dice
    # si el libro ya trae la cuota que se autoliquida, vale la del libro
    assert _calcula([_factura('R', [('UE', 100.0, 20.99)])], {'UE': 'ue'})['casillas'][22] == D('20.99')


def test_los_abonos_van_solos_a_su_sitio():
    fs = [_factura('E', [('V', -100.0, -21.0)], abono=True, i=0), _factura('R', [('C', -50.0, -10.5)], abono=True, i=1),
          _factura('R', [('UE', -10.0, 0.0)], abono=True, i=2), _factura('R', [('ISP', -20.0, 0.0)], abono=True, i=3)]
    c = _calcula(fs, {'V': 'general', 'C': 'interior', 'UE': 'ue', 'ISP': 'isp'})['casillas']
    assert (c[25], c[26]) == (-130, D('-27.30')) and 150 not in c  # con las de quien compra: sus casillas no admiten negativos
    assert not {21, 22, 23, 24} & set(c) and (c[57], c[58]) == (-80, D('-16.80')) and 45 not in c and 53 not in c  # y lo deducido, todo junto
    c = _calcula([_factura('R', [('UE', 100.0, 0.0)], i=0), _factura('R', [('UE', -10.0, 0.0)], abono=True, i=1)], {'UE': 'ue'})['casillas']
    assert (c[21], c[22]) == (90, D('18.90')) and 25 not in c  # si sigue en positivo, el devengado baja donde subió


def test_cada_clase_de_compra_en_su_casilla():
    fs = [_factura('R', [(k, 100.0, 21.0 if k != 'reagyp' else 12.0)], i=i) for i, k in enumerate(
        ('interior', 'inversion', 'importacion', 'importacion_inv', 'ue', 'ue_inv', 'isp', 'isp_inv', 'reagyp', 'nada'))]
    c = _calcula(fs, {k: k for k in V.CONCEPTOS['R']})['casillas']
    assert {k: v for k, v in c.items() if k < 63} == {21: 200, 22: 42, 23: 200, 24: 42, 38: 84, 45: 200, 46: 42, 47: 200, 48: 42, 49: 100, 50: 21,
                                                      51: 100, 52: 21, 53: 100, 54: 21, 55: 100, 56: 21, 59: 12, 62: 180}


def test_los_tipos_sin_fila_propia_y_las_ventas_informativas():
    fs = [_factura('E', [('5', 200.0, 10.0)], i=0), _factura('E', [('0', 60.0, 0.0)], i=1), _factura('E', [('X', 500.0, 0.0)], i=2),
          _factura('E', [('ISP', 70.0, 0.0)], i=3), _factura('E', [('N', 80.0, 0.0)], i=4), _factura('E', [('nada', 90.0, 0.0)], i=5)]
    c = _calcula(fs, {'5': 'general', '0': 'general', 'X': 'export', 'ISP': 'isp', 'N': 'localizacion', 'nada': 'nada'})['casillas']
    assert (c[18], c[19], c[20]) == (200, 5, 10) and c[165] == 60 and 167 not in c
    assert (c[72], c[122], c[120], c[38]) == (500, 70, 80, 10) and sum(c.values()) == 200 + 5 + 10 + 60 + 500 + 70 + 80 + 10 + 10 + 100 + 30


def test_como_este_en_el_sii():
    """Un código que vale para cosas distintas: cada línea, lo que sea su factura. El IVA del libro manda."""
    dice = {('E', c, con): V.segun_sii('E', c, con) for c in ('general', 'export', 'ue', 'nada', '') for con in (True, False)}
    assert all(v == 'general' for (_, _, con), v in dice.items() if con)
    assert [dice['E', c, False] for c in ('general', 'export', 'ue', 'nada', '')] == ['nada', 'export', 'ue', 'nada', 'nada']
    assert [V.segun_sii('R', c, True) for c in ('interior', 'inversion', 'nada', '')] == ['interior', 'inversion', 'nada', 'interior']
    assert [V.segun_sii('R', c, False) for c in ('ue', 'isp', 'interior', '')] == ['ue', 'isp', 'nada', 'nada']
    fs = [_factura('E', [('EX', 100.0, 0.0)], clase='export', i=0), _factura('E', [('EX', 30.0, 0.0)], clase='nada', i=1)]
    assert _calcula(fs, {'EX': 'sii'})['casillas'][72] == 100


def test_dos_centimos_de_base_van_con_el_tipo_de_su_codigo():
    assert V.tipo_de(D('0.02'), D(0)) == 0 and V.tipo_de(D('0.02'), D(0), D(21)) == 21
    assert V.tipo_de(D(100), D(10), D(21)) == 10 and V.tipo_de(D(100), D('5.02')) == 5 and V.tipo_de(D(0), D(0)) == 0
    assert V.tipo_de(D(0), D('-1.5'), D(21)) == 21  # una corrección solo de la cuota
    assert V.tipo_de(D(100), D(12)) == 10 and V.tipo_de(D(100), D(12), None, V.TIPOS + V.REAGYP) == 12


# ------------------------------------------------------------------ lo que se propone
def _codigo(libro, nombre, clases=None, base=100, cuota=0, auto=(0.0, 0.0)):
    return {'libro': libro, 'codigo': nombre, 'clases': Counter(clases or {}), 'base': D(base), 'cuota': D(cuota), 'con_cuota': bool(cuota), 'auto': list(auto)}


@pytest.mark.parametrize('x, concepto, tipo, motivo', [
    (_codigo('E', '21 ES', {'general': 3}, cuota=21), 'general', 21, 'En el SII, sus 3 facturas son: ventas con IVA'),
    (_codigo('R', 'UE', {'ue': 1}, auto=(100.0, 10.0)), 'ue', 10, 'En el SII, su única factura es: compras a otros países de la UE'),
    (_codigo('E', 'EX', {'export': 5, 'nada': 2}), 'sii', 21, 'En el SII las hay de varias clases: 5, exportaciones y operaciones asimiladas; 2, sin IVA: a ninguna casilla'),
    (_codigo('R', 'S1', cuota=21), 'interior', 21, 'Lleva IVA y aún no está en el SII'),
    (_codigo('E', 'S1', cuota=21), 'general', 21, 'Lleva IVA y aún no está en el SII'),
    (_codigo('R', '21 ISP ES'), 'isp', 21, 'Por el nombre del código: aún no está en el SII'),
    (_codigo('R', 'UE compra servicios'), 'ue', 21, 'Por el nombre del código: aún no está en el SII'),
    (_codigo('E', 'Exportación'), 'export', 21, 'Por el nombre del código: aún no está en el SII'),
    (_codigo('R', 'Exento'), 'nada', 21, 'No lleva IVA')])
def test_que_se_propone_y_por_que(x, concepto, tipo, motivo):
    assert V.proponer(x) == (concepto, tipo, motivo)


@pytest.mark.parametrize('datos, clase', [
    (dict(cuota=21.0), 'interior'), (dict(cuota=21.0, inversion=True), 'inversion'), (dict(cuota=21.0, deducible=0.0), 'nada'),
    (dict(), 'nada'), (dict(regimen='09', cuota=21.0), 'ue'), (dict(isp=True, pais='ES'), 'isp'), (dict(isp=True, pais='PORTUGAL (PT)'), 'ue'),
    (dict(isp=True, pais='ESTADOS UNIDOS DE AMÉRICA (US)'), 'isp'), (dict(isp=True, pais='DE', inversion=True), 'ue_inv'),
    (dict(tipo='F5', cuota=21.0), 'importacion'), (dict(tipo='LC', cuota=21.0, inversion=True), 'importacion_inv'),
    (dict(regimen='02', reagyp=12.0), 'reagyp')])
def test_que_clase_de_compra_es_para_el_sii(datos, clase):
    d = dict({'tipo': 'F1', 'regimen': '01', 'isp': False, 'inversion': False, 'cuota': 0.0, 'reagyp': 0.0, 'pais': 'ES'}, **datos)
    assert I._clase_recibida(**dict({'deducible': d['cuota']}, **d)) == clase


@pytest.mark.parametrize('s1, s2, exenta, causas, no_sujeta, pais, clase', [
    (100, 0, 0, '', 0, 'ES', 'general'), (0, 100, 0, '', 0, 'ES', 'isp'), (0, 0, 100, 'E5', 0, 'FR', 'ue'), (0, 0, 100, 'E4', 0, 'ES', 'export'),
    (0, 0, 100, 'E1', 0, 'ES', 'nada'), (0, 0, 0, '', 100, 'ITALIA (IT)', 'ue'), (0, 0, 0, '', 100, 'SUIZA (CH)', 'localizacion'),
    (0, 0, 0, '', 100, 'ES', 'nada'), (0, 0, 0, '', 0, 'ES', 'nada'), (-300, 0, 20, 'E2', 0, 'ES', 'general')])
def test_que_clase_de_venta_es_para_el_sii(s1, s2, exenta, causas, no_sujeta, pais, clase):
    assert I._clase_emitida(s1, s2, exenta, causas, no_sujeta, pais) == clase


def test_el_codigo_confirmado_manda_y_se_puede_soltar(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch)
    fila = lambda c: next(x for x in V.lista_reparto(cfg, cons)['filas'] if x['codigo'] == 'VAT_ES:' + c)  # noqa: E731
    x = fila('ES-ES')
    assert (x['concepto'], x['confirmado'], x['casillas']) == ('ue', False, '[10] [11] y [36] [37]')  # sin grupo, las del 303
    V.poner_grupo(cfg, [SOC], SOC)
    assert fila('ES-ES')['casillas'] == '[21] [22] y [53] [54]' and fila('RC-ES')['casillas'] == '[23] [24] y [45] [46]'
    assert V.confirmar(cfg, [dict(x, concepto='isp', tipo='10')]) == 1
    x = fila('ES-ES')
    assert (x['concepto'], x['propuesto'], x['tipo'], x['confirmado']) == ('isp', 'ue', 10, True)
    V.confirmar(cfg, [{'clave': x['clave'], 'concepto': None}])
    assert not fila('ES-ES')['confirmado']
    with pytest.raises(ValueError, match='Elige a qué casillas va'):
        V.confirmar(cfg, [dict(x, concepto='general')])  # es de ventas
    with pytest.raises(ValueError, match='tiene que ser un porcentaje'):
        V.confirmar(cfg, [dict(x, concepto='ue', tipo='hola')])
    assert not any('SC3' in f['codigo'] for f in V.lista_reparto(cfg, cons)['filas'])  # el recargo va con la venta, no aparte


# ------------------------------------------------------------------ el libro
def test_solo_se_leen_los_formatos_que_ya_conoce_la_comparacion(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch, 'sage50', compara=False)
    r = V.resumen(cfg, cons)
    aviso, = r['avisos']
    assert r['meses'] == [] and aviso['titulo'] == 'Libros de un formato nuevo: «IVA repercutido.xlsx», «IVA soportado.xlsx»' and aviso['que'] == 'columnas'
    CMP.ejecutar(cfg, hoy=B.HOY)
    assert V.resumen(cfg, cons)['meses'] == ['2026/11', '2026/12']
    for f in os.listdir(os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])):
        os.remove(os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'], f))
    assert V.resumen(cfg, cons) == {'meses': [], 'avisos': []}


def test_el_mismo_libro_dos_veces_cuenta_una(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch)
    antes = casillas(cfg, cons)
    carpeta = os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])
    shutil.copy(os.path.join(carpeta, 'Book of Issued Invoices.csv'), os.path.join(carpeta, 'Otra vez.csv'))
    assert casillas(cfg, cons) == antes
    assert any('están en dos ficheros: cuentan una sola vez' in a['titulo'] for a in V.resumen(cfg, cons, MES)['avisos'])


def test_un_abono_con_el_numero_de_su_factura_no_se_mezcla(tmp_path, monkeypatch):
    """En el libro del año, el abono de diciembre lleva el número de la factura de noviembre: cada mes, lo suyo."""
    fs = [B.factura('R1', 'R', '', 'T-1', date(2026, 11, 23), B.VALDEMAR, [(21, 1000.0, 210.0)]),
          B.factura('R2', 'R', '', 'T-1', date(2026, 12, 14), B.VALDEMAR, [(21, -400.0, -84.0)], clase='abono'),
          B.factura('E1', 'E', '', 'V-1', date(2026, 11, 2), B.HIPER, [(21, 50.0, 10.5)])]
    cfg, cons = montar(tmp_path, monkeypatch, facturas=fs)
    assert (casillas(cfg, cons)[46], casillas(cfg, cons, '2026/12')[58]) == (210, -84)


# ------------------------------------------------------------------ comprobar con el SII
def test_cuadra_con_el_sii_o_dice_que_facturas_lo_explican(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch)
    V.poner_grupo(cfg, [SOC], SOC)
    r = V.resumen(cfg, cons, MES, hoy=B.HOY)
    s = r['sociedades'][0]
    assert not s['cuadra'] and s['estado'] == 'revisar' and [a['va'] for a in r['avisos']] == ['sociedad', 'equivalencias']
    assert r['avisos'][0]['detalle'] == ('Ventas: el libro tiene 100,00 € más de base y 120,75 € más de IVA. '
                                         'Compras: el libro tiene 220,00 € menos de base y 46,20 € menos de IVA')
    f = V.ficha(cfg, cons, SOC, MES)
    ventas, compras, codigos = f['controles']  # lo devengado y lo deducible, ni se mira: las facturas ya no cuadran
    assert {(x['num'], x['detalle']) for x in ventas['facturas']} == {
        ('FV26-0106', 'En el libro, 950,00 € y 199,50 € de IVA; en el SII, 950,00 € y 99,75 €'), ('FV26-0107', 'No está en el SII'),
        ('FV26-0109', 'No está en tu libro')}
    assert {(x['num'], x['detalle']) for x in compras['facturas']} == {('F-778', 'No está en el SII'), ('TV-2026/4519', 'No está en tu libro')}
    assert codigos['clase'] == 'p-aviso' and codigos['titulo'].endswith('códigos de IVA por confirmar')


def test_una_factura_en_otro_mes_se_dice(tmp_path, monkeypatch):
    fs = [B.factura('R1', 'R', '', 'T-1', date(2026, 11, 28), B.VALDEMAR, [(21, 1000.0, 210.0)], fcont=date(2026, 11, 30)),
          B.factura('R2', 'R', '', 'T-2', date(2026, 11, 2), B.VALDEMAR, [(21, 100.0, 21.0)], fcont=date(2026, 12, 2)),
          B.factura('E1', 'E', '', 'V-1', date(2026, 11, 2), B.HIPER, [(21, 50.0, 10.5)])]
    cfg, cons = montar(tmp_path, monkeypatch, 'aeat', facturas=fs)
    ruta = os.path.join(cons, X.FICHEROS['recibidas'][0])
    texto = open(ruta, encoding='utf-8-sig').read()
    # en el SII, la primera está en diciembre y la segunda, en noviembre: al revés que en el libro
    lineas = texto.splitlines()
    lineas[1], lineas[2] = lineas[1].replace(';2026;11;', ';2026;12;'), lineas[2].replace(';2026;12;', ';2026;11;')
    with open(ruta, 'w', encoding='utf-8-sig', newline='') as f:
        f.write('\r\n'.join(lineas) + '\r\n')
    f = V.ficha(cfg, cons, SOC, MES)
    assert {(x['num'], x['detalle']) for x in f['controles'][1]['facturas']} == {
        ('T-1', 'En el SII está en diciembre de 2026'), ('T-2', 'En tu libro está en diciembre de 2026')}


def test_un_centimo_por_factura_es_redondeo():
    fs = [_factura('R', [('C', 10.0, 2.1)], i=i) for i in range(30)]
    _calcula(fs, {'C': 'interior'})
    cods = {fs[0]['partes'][0]['clave']: {'concepto': 'interior', 'tipo': D(21), 'confirmado': True, 'habitual': None}}
    mira = lambda base, cuota: V.comprobar(fs, cods, {'recibidas': {'facturas': 30, 'base': base, 'cuota': cuota}})['recibidas']['ok']  # noqa: E731
    assert mira(300.0, 63.0) and mira(300.2, 62.8) and not mira(300.0, 63.4) and not mira(299.0, 63.0)
    # si falta una factura, ni 20 céntimos; y con muchas, nunca más de 1 €
    assert V._redondeo(D('0.05'), 30, 31) and not V._redondeo(D('0.20'), 30, 31)
    assert V._redondeo(D('0.99'), 5000, 5000) and not V._redondeo(D('1.01'), 5000, 5000)


def test_las_que_la_contabilidad_no_envia_al_sii_se_dicen():
    class Sii:
        busca = staticmethod(lambda f: None)
    falta = lambda **f: V._otro_mes({'que': 'solo_libro', 'libro': 'emitidas', 'f': f}, 'X', MES, {}, Sii)  # noqa: E731
    assert falta(excluida=True) == 'No está en el SII: tu contabilidad la marca para no enviarse' and falta(excluida=False) == 'No está en el SII'


def test_el_mismo_numero_de_dos_proveedores_no_se_confunde():
    f = dict(_factura('R', [('C', 100.0, 21.0)]), nif='B00000018')
    otro, suyo, extranjero = ['A10000022', 'isp', 500.0], ['B00000018', 'interior', 99.0], ['PT123456789', 'ue', 40.0]
    assert V._la_misma(f, [otro, suyo], 0, 2) is suyo and V._la_misma(f, [otro], 0, 2) is None
    assert V._la_misma(dict(f, nif='123456789'), [otro, extranjero], 0, 2) is extranjero  # el NIF, sin el prefijo del país
    assert V._la_misma(dict(f, nif='OTRA COSA', base=500.0), [otro, suyo], 0, 2) is otro  # escrito de otra forma: por la base
    assert V._la_misma(dict(f, libro='E', nif='X'), [otro], 0, 2) is otro and V._la_misma(f, [], 0, 2) is None  # las ventas, por el número


def test_el_iva_que_no_se_puede_deducir_se_ve(tmp_path, monkeypatch):
    """El SII dice que solo se deduce una parte: el libro cuadra en base y cuota, pero no en lo deducible."""
    fs = [B.factura('R1', 'R', '', 'T-1', date(2026, 11, 23), B.VALDEMAR, [(21, 1000.0, 210.0)]),
          B.factura('E1', 'E', '', 'V-1', date(2026, 11, 13), B.HIPER, [(21, 50.0, 10.5)])]
    cfg, cons = montar(tmp_path, monkeypatch, facturas=fs)
    V.poner_grupo(cfg, [SOC], SOC)
    confirmar_todo(cfg, cons)
    assert V.resumen(cfg, cons, MES)['sociedades'][0]['estado'] == 'lista'
    ruta = os.path.join(cons, X.FICHEROS['recibidas'][0])
    lineas = open(ruta, encoding='utf-8-sig').read().splitlines()
    i = lineas[0].split(';').index('Cuota_Deducible')
    celdas = lineas[1].split(';')
    celdas[i] = '105.00'
    with open(ruta, 'w', encoding='utf-8-sig', newline='') as f:
        f.write('\r\n'.join([lineas[0], ';'.join(celdas)]) + '\r\n')
    r = V.resumen(cfg, cons, MES)
    assert r['sociedades'][0]['estado'] == 'revisar' and r['avisos'][0]['detalle'] == 'El IVA deducible es 210,00 € en el libro y 105,00 € en el SII'
    assert [c['clase'] for c in V.ficha(cfg, cons, SOC, MES)['controles']] == ['p-ok', 'p-ok', 'p-ok', 'p-mal', 'p-ok']
    V.ajustar(cfg, SOC, MES, 46, '-105', 'Solo se deduce la mitad')
    assert V.resumen(cfg, cons, MES)['sociedades'][0]['estado'] == 'lista'


def test_si_el_libro_no_dice_que_es_un_abono_lo_dice_el_sii(tmp_path, monkeypatch):
    """Una rectificativa en positivo, en un libro que solo trae importes: es una modificación, no una venta más."""
    fs = [B.factura('E1', 'E', '', 'V-1', date(2026, 11, 13), B.HIPER, [(21, 100.0, 21.0)]),
          B.factura('E2', 'E', '', 'V-2', date(2026, 11, 16), B.HIPER, [(21, 40.0, 8.4)], clase='abono'),
          B.factura('R1', 'R', '', 'T-1', date(2026, 11, 23), B.VALDEMAR, [(21, 10.0, 2.1)])]
    cfg, cons = montar(tmp_path, monkeypatch, 'generico', facturas=fs)
    c = casillas(cfg, cons)
    assert (c[150], c[152], c[25], c[26]) == (100, 21, 40, D('8.4'))


# ------------------------------------------------------------------ meses, plazo, grupo y ajustes
def test_el_mes_que_se_propone_y_su_plazo():
    assert V.mes_propuesto(['2026/10', '2026/11', '2026/12'], date(2026, 12, 22)) == '2026/11'
    assert V.mes_propuesto(['2026/12'], date(2026, 12, 22)) == '2026/12'  # no hay otro
    # el 30 del mes siguiente; el de enero, el último de febrero; si no es hábil, el primero que lo sea
    assert [V.plazo(m) for m in ('2026/11', '2026/12', '2027/01', '2027/02')] == [date(2026, 12, 30), date(2027, 2, 1), date(2027, 3, 1), date(2027, 3, 30)]
    assert V.plazo('2026/09', {date(2026, 10, 30)}) == date(2026, 11, 2)
    assert V.texto_mes('2026/01') == 'enero de 2026' and V._mes_antes('2027/01') == '2026/12'


def test_el_grupo_se_pregunta_una_vez(tmp_path, monkeypatch):
    otra = {'nif': 'B00000018', 'nombre': 'Arbea Agro, S.L.', 'carpeta': '03. AGRO'}
    cfg, cons = montar(tmp_path, monkeypatch, sociedades=[dict(B.SOC), otra])
    assert V.resumen(cfg, cons, MES)['grupo'] is None
    with pytest.raises(ValueError, match='dominante'):
        V.poner_grupo(cfg, [SOC], otra['nif'])
    V.poner_grupo(cfg, [SOC, 'X9999999X'], SOC)
    r = V.resumen(cfg, cons, MES)
    assert r['grupo'] == {'sociedades': [SOC], 'dominante': SOC}
    assert [(s['modelo'], s['dominante'], s['estado']) for s in r['sociedades']] == [('322', True, 'revisar'), ('303', False, 'vacia')]
    assert r['total']['resultado'] == D('-83.4')  # la suma de las del grupo: el 353
    V.poner_grupo(cfg, [], '')
    assert V.resumen(cfg, cons, MES)['grupo'] == {'sociedades': [], 'dominante': ''}


def test_los_ajustes_a_mano(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch)
    V.poner_grupo(cfg, [SOC], SOC)
    V.ajustar(cfg, SOC, MES, '66', '1.000,50', '  Saldo de   enero ')
    V.ajustar(cfg, SOC, MES, 61, '-184,20', 'Prorrata del 98 %')
    c = casillas(cfg, cons)
    assert (c[66], c[61], c[62], c[70]) == (D('1000.5'), D('-184.2'), D('3478'), D('-899.7'))  # 3.578,80 − 3.478,00 − 1.000,50
    f = V.ficha(cfg, cons, SOC, MES)
    assert [(a['casilla'], a['importe'], a['motivo'], a['usuario']) for a in f['ajustes']] == [
        (66, D('1000.5'), 'Saldo de enero', 'Ana'), (61, D('-184.2'), 'Prorrata del 98 %', 'Ana')]
    assert f['tablas']['ded'][-1]['texto'] == 'Ajuste a mano: Prorrata del 98 %' and f['resultado'][-1]['importe'] == D('-899.7')
    assert 66 not in casillas(cfg, cons, '2026/12')  # cada mes, los suyos
    assert 'El resultado incluye los ajustes a mano de 1 sociedad.' in V.resumen(cfg, cons, MES)['notas']
    assert V.quitar_ajuste(cfg, SOC, MES, 0) and not V.quitar_ajuste(cfg, SOC, MES, 7) and casillas(cfg, cons)[70] == D('100.8')
    for mal, dice in [((SOC, MES, 38, '1', 'x'), 'Elige la casilla'), ((SOC, MES, 66, '', 'x'), 'Escribe el importe'),
                      ((SOC, MES, 66, '1', ' '), 'Escribe el motivo'), (('X', MES, 66, '1', 'x'), 'Elige la sociedad'),
                      ((SOC, '2026/13', 66, '1', 'x'), 'Elige la sociedad')]:
        with pytest.raises(ValueError, match=dice):
            V.ajustar(cfg, *mal)


def test_un_fichero_que_no_se_entiende_no_se_pisa(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch)
    V.poner_grupo(cfg, [SOC], SOC)
    ruta = E.ruta(cfg, V.FICHERO)
    assert json.load(open(ruta, encoding='utf-8'))['grupo']['dominante'] == SOC
    with open(ruta, 'w', encoding='utf-8') as f:
        f.write('{"reparto": ')
    for hacer in (lambda: V.poner_grupo(cfg, [], ''), lambda: V.resumen(cfg, cons)):
        with pytest.raises(ValueError, match='No se puede leer el fichero del reparto'):
            hacer()
    assert open(ruta, encoding='utf-8').read() == '{"reparto": '


# ------------------------------------------------------------------ el Excel
def test_el_excel_suma_los_apuntes_con_formulas(tmp_path, monkeypatch):
    fs = [B.factura('E1', 'E', '', '=1+1', date(2026, 11, 13), B.HIPER, [(21, 100.0, 21.0)]),
          B.factura('R1', 'R', '', 'IE-7', date(2026, 11, 19), B.KESSLER, [(21, 50.0, 10.5)], clase='intracomunitaria')]
    cfg, cons = montar(tmp_path, monkeypatch, facturas=fs)
    V.poner_grupo(cfg, [SOC], SOC)
    V.ajustar(cfg, SOC, MES, 66, '5', 'Saldo')
    ruta = V.escribir_excel(cfg, cons, SOC, MES)
    assert os.path.relpath(ruta, cfg['rutas']['informes']) == os.path.join('IVA de 2026-11', '322 2026-11 - Arbea Logística, S.L.xlsx')
    wb = openpyxl.load_workbook(ruta)
    hoja, apuntes = wb['Casillas'], wb['Apuntes']
    filas = {r[1]: r for r in hoja.iter_rows(min_row=7, values_only=True) if r[1]}
    assert filas['Ventas al 21 %'][2:4] == ('[150] [152]', 1) and filas['Ventas al 21 %'][4].startswith('=ROUND(SUMIFS(Apuntes!$L$7:$L$9,')
    assert filas['Total devengado'][5] == '=ROUND(SUM(F8:F9),2)' and filas['Cuotas a compensar de antes de entrar en el grupo'][5] == 5
    assert filas['Resultado del 322'][5].startswith('=ROUND(F')
    datos = [r[1:] for r in apuntes.iter_rows(min_row=7, max_row=9, values_only=True)]
    assert [(r[0], r[2], r[3], r[10], r[11]) for r in datos] == [('IVA devengado', 150, 152, 100, 21), ('IVA devengado', 21, 22, 50, 10.5),
                                                                 ('IVA deducible', 53, 54, 50, 10.5)]
    assert apuntes['G7'].value == '=1+1' and apuntes['G7'].data_type == 's'  # un número de factura nunca es una fórmula
    otra = V.escribir_excel(cfg, cons, SOC, MES)
    assert otra == ruta


# ------------------------------------------------------------------ lo que pide la ventana
def test_la_ventana_de_principio_a_fin(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch)
    abiertos, v = [], A.Api()
    monkeypatch.setattr(X, 'abrir', abiertos.append)
    r = v.iva_mes()
    assert r['ok'] and r['puede'] and r['mes'] == MES and r['texto_mes'] == 'noviembre de 2026' and isinstance(r['total']['resultado'], float)
    assert v.iva_grupo([SOC], SOC) == {'ok': True}
    codigos = v.equivalencias()['programas'][0]['codigos']
    assert v.iva_confirmar(codigos)['cambiados'] == len(codigos) and v.iva_mes(MES)['pendientes'] == 0
    f = v.iva_sociedad(SOC, MES)
    clave = next(x['clave'] for x in f['tablas']['ded'] if x['casillas'] == [45, 46])
    fs = v.iva_facturas(SOC, MES, clave)
    assert fs['n'] == 5 and fs['facturas'][0]['fecha'] == '04/11/2026' and round(sum(x['cuota'] for x in fs['facturas']), 2) == 2675.2
    assert v.iva_ajuste(SOC, MES, 66, 'hola', 'x') == {'ok': False, 'mensaje': 'Escribe el importe del ajuste, por ejemplo 1.815,00 o -250,00.'}
    assert v.iva_ajuste(SOC, MES, 66, '10', 'x') == {'ok': True} and v.iva_sociedad(SOC, MES)['resultado'][-1]['importe'] == -93.4
    assert v.iva_quitar_ajuste(SOC, MES, 0)['quitado'] and v.iva_excel(SOC, MES)['ok'] and len(abiertos) == 1
    json.dumps([v.iva_mes(MES), v.iva_sociedad(SOC, MES)])  # todo puede ir a la ventana
    assert not v.iva_sociedad('X', MES)['ok'] and not v.iva_sociedad(SOC, '2020/01')['ok']


def test_el_ordenador_que_solo_consulta_no_calcula_el_iva(tmp_path, monkeypatch):
    cfg, _ = montar(tmp_path, monkeypatch)
    monkeypatch.setattr(E, 'es_consulta', lambda cfg: True)
    for r in (A.Api().iva_mes(), A.Api().equivalencias()):
        assert not r['ok'] and 'se calcula en el ordenador que descarga' in r['mensaje']


def test_la_columna_del_codigo_de_iva():
    class F:
        def __init__(self, cab, columnas, *filas):
            self.cabecera, self.columnas, self.filas, self.codigo_iva = cab, columnas, filas, None
    assert L.columna_codigo(F(['Nº', 'Código IVA', 'Base'], {'numero': 0, 'base': [2]}, ['1', '21 ES', 3])) == 1
    assert L.columna_codigo(F(['Nº', 'Tax Code'], {'numero': 0}, ['1', 'A1'])) == 1
    assert L.columna_codigo(F(['Nº', 'Código IVA'], {'numero': 0}, ['1', 21])) is None  # un número es el tipo, no un código
    assert L.columna_codigo(F(['Nº', 'Fecha'], {'numero': 0}, ['1', '2'])) is None
