"""Las posibles sanciones por llegar tarde al SII: la cuenta de la ley, en qué trimestre cae cada factura, cuáles son en realidad una corrección, qué
pasa con lo que falta por enviar y los plazos de una notificación. Datos inventados; lo esperado, calculado a mano."""
import os
import random
import re
from datetime import date, timedelta
from decimal import Decimal

import openpyxl
import pytest

from conftest import cif
from controlsii import ayuda
from controlsii import config as C
from controlsii import estadisticas as S
from controlsii import sanciones as Z
from controlsii.ventana import api as A
from sii_comun import escribir_csv
from sii_consolidado import CAB_EMI, CAB_REC

D = Decimal
UNO, DOS, TRES = cif('B', '0010002'), cif('B', '0010003'), cif('B', '0010004')
NOMBRES = {UNO: 'Arbea Logística, S.L.', DOS: 'Arbea Distribución, S.L.', TRES: 'Arbea Agro, S.L.'}
CLI, PROV, OTRO = cif('A', '0020001'), cif('A', '0020011'), cif('B', '0020012')
HOY = date(2026, 12, 24)


def _fila(cab, **v):
    return [str(v.get(c, '')) for c in cab]


def _emi(nif, num, fexp, llego, total, periodo=None, contra=CLI, **v):
    return _fila(CAB_EMI, **dict(dict(NIF_Titular=nif, Sociedad=NOMBRES[nif], Ejercicio=(periodo or fexp)[:4], Periodo=(periodo or fexp)[5:7], Num_Factura=num,
                                      Num_Factura_Norm=re.sub(r'\W', '', num), Fecha_Expedicion=fexp, Fecha_Presentacion=llego + ' 10:00:00', Tipo_Factura='F1',
                                      Contraparte_ID=contra, Contraparte_Nombre='Cliente', Base_Total=total, Total_Factura=total, Estado='Correcta'), **v))


def _rec(nif, num, fexp, registro, llego, total, contra=PROV, **v):
    return _fila(CAB_REC, **dict(dict(NIF_Titular=nif, Sociedad=NOMBRES[nif], Ejercicio=registro[:4], Periodo=registro[5:7], Num_Factura=num,
                                      Num_Factura_Norm=re.sub(r'\W', '', num), Fecha_Expedicion=fexp, Fecha_Registro_Contable=registro,
                                      Fecha_Presentacion=llego + ' 10:00:00', Tipo_Factura='F1', Contraparte_ID=contra, Contraparte_Nombre='Proveedor', Base_Total=total,
                                      Total_Factura=total, Estado='Correcta'), **v))


def _escribir(cons, emi=(), rec=()):
    os.makedirs(cons, exist_ok=True)
    escribir_csv(os.path.join(cons, 'SII_Emitidas_Facturas.csv'), CAB_EMI, list(emi))
    escribir_csv(os.path.join(cons, 'SII_Recibidas_Facturas.csv'), CAB_REC, list(rec))
    escribir_csv(os.path.join(cons, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES, [[n, s, str(i), '', '', '', '', '', ''] for i, (n, s) in enumerate(NOMBRES.items(), 1)])
    return cons


def _cfg(tmp_path):
    return {'carpeta_datos': str(tmp_path), 'desde': '2017-07', 'rutas': {'informes': str(tmp_path / '3. Informes')},
            'sociedades': [{'nif': n, 'nombre': s, 'carpeta': s} for n, s in NOMBRES.items()]}


ANULADA = {'Estado': 'Anulada'}
EMITIDAS = [
    _emi(UNO, 'V-0', '2026-03-02', '2026-03-04', 9000),                      # a tiempo
    _emi(UNO, 'V-1', '2026-03-26', '2026-04-10', 40000),                     # tenía hasta el 1 de abril; es de marzo, pero llegó en el segundo trimestre
    _emi(UNO, 'V-2', '2026-05-04', '2026-05-11', 30000),                     # hasta el 8 de mayo: llegó tres días después
    _emi(UNO, 'V-3', '2026-05-04', '2026-08-31', 7000, **ANULADA),           # anulada: no cuenta
    _emi(DOS, 'V-50', '2026-10-05', '2026-10-06', 800, **ANULADA),           # la primera, a tiempo y con la fecha mal…
    _emi(DOS, 'V-50', '2026-10-01', '2026-10-29', 800),                      # …y la buena, con el mismo número
    _emi(DOS, 'V-60', '2026-10-05', '2026-10-06', 5000, **ANULADA),
    _emi(DOS, 'V-60A', '2026-10-05', '2026-10-29', -5000),                   # un abono de otra anulada no es su corrección
    _emi(TRES, 'O-1', '2022-10-03', '2022-12-23', 100000),                   # ya ha prescrito
    _emi(TRES, 'O-2', '2022-10-03', '2022-12-27', 500)]
RECIBIDAS = [
    _rec(UNO, 'R-1', '2026-06-01', '2026-06-10', '2026-06-22', 1000, Cuota_ISP=210),  # con el IVA que liquida quien compra
    _rec(DOS, '1', '2026-07-01', '2026-07-01', '2026-07-02', 90, contra=OTRO, **ANULADA),
    _rec(DOS, '1', '2026-07-06', '2026-07-06', '2026-07-31', 2000000),                # el mismo número, pero de otro proveedor y otro día
    _rec(DOS, 'K-481', '2026-10-05', '2026-10-07', '2026-10-07', 91400, **ANULADA),
    _rec(DOS, 'K-418', '2026-10-05', '2026-10-07', '2026-10-21', 91400)]              # la misma, con el número bien


@pytest.fixture
def cons(tmp_path):
    return _escribir(str(tmp_path / '00. CONSOLIDADO'), EMITIDAS, RECIBIDAS)


# ------------------------------------------------------------------ la cuenta
@pytest.mark.parametrize('importe, pct, sancion, regla, reducida', [
    ('0', '0', '300', 'minimo', '180'), ('900', '4.50', '300', 'minimo', '180'), ('59999', '300.00', '300', '', '180'), ('60000', '300', '300', '', '180'),
    ('82500.30', '412.50', '412.50', '', '247.50'), ('250001', '1250.01', '1250.01', '', '750.01'), ('1200000', '6000', '6000', '', '3600'),
    ('5000000', '25000', '6000', 'maximo', '3600')])
def test_la_cuenta_de_la_ley(importe, pct, sancion, regla, reducida):
    x = Z.multa(D(importe))
    assert (x['pct'], x['sancion'], x['regla'], x['reducida']) == (D(pct), D(sancion), regla, D(reducida))


def test_la_omision_y_el_trimestre():
    assert [Z.omision(D(x)) for x in ('100', '15000', '56704.56', '9000000')] == [D(150), D(150), D('567.05'), D(6000)]
    assert [Z.trimestre(date(2026, m, 1)) for m in (1, 3, 4, 6, 7, 9, 10, 12)] == ['2026T1', '2026T1', '2026T2', '2026T2', '2026T3', '2026T3', '2026T4', '2026T4']
    assert Z.texto_trimestre('2026T3') == 'tercer trimestre de 2026'
    assert [Z.mas_meses(date(2027, 1, 31), n) for n in (1, 13, -2)] == [date(2027, 2, 28), date(2028, 2, 29), date(2026, 11, 30)]
    assert Z.mas_anios(date(2024, 2, 29), -4) == date(2020, 2, 29) and Z.mas_anios(date(2024, 2, 29), 1) == date(2025, 2, 28)


def test_el_ultimo_dia_es_el_de_la_regla_del_plazo():
    """Una factura llega tarde si, y solo si, llega después del último día que se enseña."""
    plazos, azar, vistas = S._Plazos(S.festivos_sii()), random.Random(16), [0, 0]
    for _ in range(4000):
        libro, inicio = azar.choice(('emitidas', 'recibidas')), date(2017, 7, 1) + timedelta(days=azar.randrange(3400))
        periodo = (inicio.replace(day=1) - timedelta(days=azar.choice((0, 0, 0, 1)))).replace(day=1).isoformat()
        datos = (azar.choice(('F1', 'F1', 'R1', 'F2')), azar.random() < .2, azar.choice((0.0, 21.0, -21.0)))
        llego = inicio + timedelta(days=azar.randrange(40))
        ultimo = plazos.ultimo(libro, periodo, inicio.isoformat(), *datos)
        tarde = plazos.retraso(libro, periodo, inicio.isoformat(), llego.isoformat(), *datos)[0]
        assert tarde == (llego > ultimo), (libro, periodo, inicio, llego, datos, ultimo)
        vistas[tarde] += 1
    assert min(vistas) > 500
    assert plazos.ultimo('emitidas', '2026-03-01', None) == date(2026, 4, 15) and plazos.ultimo('emitidas', None, None, 'R1') is None


# ------------------------------------------------------------------ las facturas
def test_cada_factura_cuenta_en_el_trimestre_en_que_llego(cons):
    fs = {f['num']: f for f in Z.tardias(cons, HOY)}
    assert set(fs) == {'V-1', 'V-2', 'V-50', 'V-60A', 'O-2', 'R-1', '1', 'K-418'}  # ni las anuladas ni la que ya ha prescrito
    assert (fs['V-1']['trimestre'], fs['V-1']['limite'], fs['V-1']['tecnico'], fs['V-1']['prescribe']) == ('2026T2', date(2026, 4, 1), False, date(2030, 4, 10))
    assert (fs['V-2']['limite'], fs['V-2']['tecnico'], fs['V-2']['causa']) == (date(2026, 5, 8), True, 'emitidas')
    assert fs['R-1']['importe'] == D('1210.00') and fs['V-60A']['importe'] == D('5000.00')
    x = Z.por_trimestre(fs.values(), HOY)
    assert {k: (v['facturas'], v['importe'], v['sancion'], v['regla']) for k, v in x.items()} == {
        (UNO, '2026T2'): (3, D('71210.00'), D('356.05'), ''), (DOS, '2026T3'): (1, D('2000000.00'), D('6000'), 'maximo'),
        (DOS, '2026T4'): (3, D('97200.00'), D('486.00'), ''), (TRES, '2022T4'): (1, D('500.00'), D('300'), 'minimo')}
    assert x[UNO, '2026T2']['causas'] == {'emitidas': [2, D('70000.00')], 'recibidas': [1, D('1210.00')]} and x[UNO, '2026T2']['prescribe'] == date(2030, 6, 22)
    assert x[TRES, '2022T4']['parcial'] and not x[UNO, '2026T2']['parcial']
    assert Z.del_anio(cons, 2026, HOY) == D('6842.05') and Z.del_anio(cons, 2025, HOY) == 0


def test_una_correccion_no_es_un_retraso(cons):
    """Se envió a tiempo con un dato mal, se anuló y se volvió a enviar: con el mismo número, o con otro y el resto igual."""
    fs = {f['num']: f['corrige'] for f in Z.tardias(cons, HOY)}
    assert {k: v for k, v in fs.items() if v} == {'V-50': {'num': 'V-50', 'dia': date(2026, 10, 6)}, 'K-418': {'num': 'K-481', 'dia': date(2026, 10, 7)}}
    x = Z.por_trimestre(Z.tardias(cons, HOY), HOY)[DOS, '2026T4']
    assert (x['corrigen'], x['sancion'], x['sin_ellas']) == (2, D('486.00'), D(300))  # queda el abono, por el mínimo


def test_si_la_anulada_tambien_llego_tarde_no_vale(tmp_path):
    cons = _escribir(str(tmp_path / 'c'), [_emi(UNO, 'A-1', '2026-05-04', '2026-05-20', 100, **ANULADA), _emi(UNO, 'A-1', '2026-05-04', '2026-06-01', 100)])
    (f,) = Z.tardias(cons, HOY)
    assert f['corrige'] is None and Z.alegar(f) == ''
    x = Z.por_trimestre([f], HOY)[UNO, '2026T2']
    assert x['corrigen'] == 0 and x['sin_ellas'] == x['sin_tecnicas'] == D(300)


def test_los_dias_de_mas_por_un_fallo_tecnico(cons):
    """Son cuatro naturales desde que acaba el plazo (art. 7.3 de la Orden HFP/417/2017): V-2 tenía hasta el 8 de mayo y llegó el 11."""
    fs = Z.tardias(cons, HOY)
    assert [f['num'] for f in fs if f['tecnico']] == ['V-2'] and 'fallo técnico' in Z.alegar(next(f for f in fs if f['num'] == 'V-2'))
    x = Z.por_trimestre(fs, HOY)[UNO, '2026T2']
    assert (x['tecnicas'], x['sin_ellas'], x['sin_tecnicas']) == (1, D('356.05'), D(300))


def test_por_que_llego_tarde(tmp_path):
    """La de noviembre expedida el 14 de diciembre tenía 4 días hábiles, pero su mes se cerraba el 15."""
    cons = _escribir(str(tmp_path / 'c'), [_emi(UNO, 'A-1', '2026-12-14', '2026-12-17', 100, periodo='2026-11'), _emi(UNO, 'A-2', '2026-11-02', '2026-11-20', 30)],
                     [_rec(UNO, 'R-1', '2026-11-02', '2026-11-02', '2026-11-20', 7)])
    fs = Z.tardias(cons, HOY)
    assert {f['num']: f['causa'] for f in fs} == {'A-1': 'dia15', 'A-2': 'emitidas', 'R-1': 'recibidas'} and fs[-1]['limite'] == date(2026, 12, 15)
    assert Z.por_trimestre(fs, HOY)[UNO, '2026T4']['causas'] == {'dia15': [1, D('100.00')], 'recibidas': [1, D('7.00')], 'emitidas': [1, D('30.00')]}
    assert [k for k, _, _ in Z.resumen(_cfg(tmp_path), cons, None, HOY)['causas']] == list(Z.CAUSAS)


# ------------------------------------------------------------------ la pantalla
def test_lo_que_ensena_la_pantalla(tmp_path, cons):
    r = Z.resumen(_cfg(tmp_path), cons, None, HOY)
    assert (r['facturas'], r['total'], r['reducida']) == (8, D('7142.05'), D('4285.23')) and r['trimestre'] == '2026T4' and r['sin_enviar'] is None
    assert [(a['anio'], a['total'], a['facturas']) for a in r['anios']] == [(2026, D('6842.05'), 7), (2022, D('300'), 1)]
    assert r['este'] == {'total': D('486.00'), 'facturas': 3} and (r['corrigen'], r['tecnicas']) == (2, 1)
    assert [(s['nombre'], sorted(s['celdas'])) for s in r['sociedades']] == [
        ('Arbea Logística, S.L.', ['2026T2']), ('Arbea Distribución, S.L.', ['2026T3', '2026T4']), ('Arbea Agro, S.L.', ['2022T4'])]
    f = Z.facturas_de(_cfg(tmp_path), cons, DOS, '2026T4', HOY)
    assert [(x['num'], x['limite'], x['llego'], x['corrige'] and x['corrige']['num']) for x in f['facturas']] == [  # las de más importe, primero
        ('K-418', '14/10/2026', '21/10/2026', 'K-481'), ('V-60A', '09/10/2026', '29/10/2026', None), ('V-50', '07/10/2026', '29/10/2026', 'V-50')]
    assert f['facturas'][0]['motivo'] == '9 días hábiles desde el registro contable (07/10/2026); tenía 4' and f['texto'] == 'cuarto trimestre de 2026'
    with pytest.raises(ValueError):
        Z.facturas_de(_cfg(tmp_path), cons, TRES, '2026T1', HOY)


def test_sin_retrasos_no_hay_nada_que_sancionar(tmp_path):
    cons = _escribir(str(tmp_path / 'c'), [EMITIDAS[0]])
    r = Z.resumen(_cfg(tmp_path), cons, None, HOY)
    assert (r['facturas'], r['total'], r['este']['total']) == (0, 0, 0) and [a['anio'] for a in r['anios']] == [2026]
    with pytest.raises(ValueError, match='no hay nada que exportar'):
        Z.escribir_excel(_cfg(tmp_path), cons, None, HOY)


def test_lo_que_falta_por_enviar(cons):
    """Enviarlo hoy es un retraso más de este trimestre; si Hacienda lo encuentra antes, una omisión. Lo revisado y lo excluido no cuenta."""
    nifs, celdas = {v: k for k, v in NOMBRES.items()}, Z.por_trimestre(Z.tardias(cons, HOY), HOY)
    x = lambda tipo, soc, total, **v: dict({'tipo': tipo, 'sociedad': NOMBRES[soc], 'total': total}, **v)  # noqa: E731
    comp = {'fecha': '2026-12-22', 'incidencias': [
        x('fuera_de_plazo', DOS, 30000.0), x('fuera_de_plazo', DOS, -6000.0), x('fuera_de_plazo', UNO, 100.0), x('fuera_de_plazo', UNO, 9e6, revisada={'fecha': ''}),
        x('excluidas', UNO, 5e6), x('importe_distinto', UNO, 5e6), x('pendientes_en_plazo', UNO, 50.0, hasta='2026-12-23'),
        x('pendientes_en_plazo', UNO, 50.0, hasta='2026-12-28'), x('pendientes_en_plazo', UNO, 50.0, hasta='2026-12-24'), x('pendientes_en_plazo', UNO, 50.0)]}
    s = Z.sin_enviar(comp, nifs, celdas, HOY)
    assert [(f['sociedad'], f['facturas'], f['importe'], f['hoy'], f['omision']) for f in s['filas']] == [
        ('Arbea Distribución, S.L.', 2, D('36000.0'), D('180.00'), D('360.00')), ('Arbea Logística, S.L.', 1, D('100.0'), D(300), D(150))]
    assert (s['facturas'], s['importe'], s['hoy'], s['omision'], s['fecha']) == (3, D('36100.0'), D('480.00'), D('510.00'), '22/12/2026')
    assert (s['a_tiempo'], s['hasta'], s['pasadas']) == (3, '24/12/2026', 1)  # a una ya se le ha pasado
    assert Z.sin_enviar(None, nifs, celdas, HOY) is None


def test_calcular_un_caso(cons):
    x = Z.caso(cons, DOS, '1.000.000', HOY)
    assert (x['antes'], x['llevaba'], x['importe'], x['sancion'], x['mas']) == (D('486.00'), D('97200.00'), D('1097200.00'), D('5486.00'), D('5000.00'))
    x = Z.caso(cons, UNO, '12.100,00', HOY)  # sin retrasos este trimestre
    assert (x['antes'], x['llevaba'], x['sancion'], x['mas'], x['regla']) == (None, None, D(300), D(300), 'minimo')
    assert Z.caso(cons, '', '2000000', HOY)['reducida'] == D(3600)
    for malo in ('', 'hola', '0'):
        with pytest.raises(ValueError, match='importe'):
            Z.caso(cons, '', malo, HOY)


# ------------------------------------------------------------------ si llega una
@pytest.mark.parametrize('notificada, alegar, pagar, recurrir', [
    (date(2026, 12, 18), '13/01/2027', '05/02/2027', '18/01/2027'),   # con Navidad, Año Nuevo y Reyes por medio
    (date(2026, 12, 10), '04/01/2027', '20/01/2027', '11/01/2027'),   # el 10 de enero es domingo
    (date(2027, 1, 15), '05/02/2027', '22/02/2027', '15/02/2027'),    # el 20 de febrero es sábado
    (date(2027, 1, 31), '19/02/2027', '05/03/2027', '01/03/2027'),    # febrero no tiene 31, y el 28 es domingo
    (date(2027, 7, 16), '06/08/2027', '06/09/2027', '16/08/2027')])   # agosto cuenta como cualquier otro mes
def test_hasta_cuando_se_puede_alegar_pagar_y_recurrir(notificada, alegar, pagar, recurrir):
    assert Z.plazos_de('propuesta', notificada, hoy=notificada)['alegar'] == alegar
    r = Z.plazos_de('resolucion', notificada, '6.000,00', hoy=notificada)
    assert (r['pagar'], r['recurrir'], r['reducida'], r['ahorro']) == (pagar, recurrir, D('3600.00'), D('2400.00'))


def test_los_plazos_piden_lo_que_no_se_entiende():
    r = Z.plazos_de('resolucion', date(2026, 12, 18), '', hoy=HOY)
    assert 'reducida' not in r and (r['quedan_pagar'], r['quedan_recurrir']) == (43, 25)
    for dia, importe in ((None, ''), (date(1999, 1, 1), ''), (HOY, 'mucho')):
        with pytest.raises(ValueError):
            Z.plazos_de('resolucion', dia, importe, hoy=HOY)


# ------------------------------------------------------------------ el Excel, la ventana y la ayuda
def test_el_excel_lleva_la_cuenta_y_lo_que_se_puede_alegar(tmp_path, cons):
    comp = {'fecha': '2026-12-22', 'incidencias': [{'tipo': 'fuera_de_plazo', 'sociedad': NOMBRES[UNO], 'total': 100.0}]}
    ruta = Z.escribir_excel(_cfg(tmp_path), cons, comp, HOY)
    assert os.path.basename(ruta) == 'Sanciones del SII 2026-12-24.xlsx'
    wb = openpyxl.load_workbook(ruta)
    assert wb.sheetnames == ['Resumen', 'Facturas', 'Sin enviar', 'Cómo se calcula']
    ws, cab = wb['Resumen'], [c.value for c in wb['Resumen'][6]]
    filas = [dict(zip(cab, [c.value for c in f])) for f in ws.iter_rows(min_row=7, max_row=10)]
    assert [(f['Sociedad'], f['Trimestre'], f['Facturas tarde'], f['Importe'], f['Tope aplicado'], f['Corrigen otra enviada a tiempo']) for f in filas] == [
        ('Arbea Agro, S.L.', '4T 2022', 1, 500, 'Mínimo', None), ('Arbea Logística, S.L.', '2T 2026', 3, 71210, None, None),
        ('Arbea Distribución, S.L.', '3T 2026', 1, 2000000, 'Máximo', None), ('Arbea Distribución, S.L.', '4T 2026', 3, 97200, None, 2)]
    assert [filas[1][k] for k in ('El 0,5 %', 'Posible sanción', 'Pagada en plazo, sin recurrir')] == ['=ROUND(F8*0.5%,2)', '=MIN(MAX(G8,300),6000)', '=ROUND(H8*60%,2)']
    ws, cab = wb['Facturas'], [c.value for c in wb['Facturas'][6]]
    f = next(x for x in (dict(zip(cab, [c.value for c in f])) for f in ws.iter_rows(min_row=7)) if x['Factura'] == 'K-418')
    assert f['Qué se puede alegar'] == 'Corrige la K-481, que se envió a tiempo el 07/10/2026 y se anuló' and f['Tenía hasta'].date() == date(2026, 10, 14)
    assert [c.value for c in wb['Sin enviar'][7]][1:] == [NOMBRES[UNO], UNO, 1, 100, 300, 150]


def test_la_ventana_de_principio_a_fin(tmp_path, monkeypatch):
    monkeypatch.setenv('SII_CONFIG', str(tmp_path / 'config.json'))
    monkeypatch.setenv('CONTROLSII_SIN_VENTANAS', '1')
    a = A.Api()
    assert not a.sanciones()['ok']  # sin configurar
    cfg = C.nueva()
    cfg['carpeta_datos'], cfg['sociedades'] = str(tmp_path / 'Control SII'), _cfg(tmp_path)['sociedades']
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    C.guardar(cfg)
    assert not a.sanciones()['ok']  # sin nada descargado
    hoy = date.today()
    llego = hoy - timedelta(days=30)
    _escribir(os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO), [_emi(UNO, 'V-1', (hoy - timedelta(days=80)).isoformat(), llego.isoformat(), 100000)])
    r = a.sanciones()
    t = Z.trimestre(llego)
    assert r['ok'] and r['total'] == 500.0 and r['sociedades'][0]['celdas'][t]['reducida'] == 300.0 and r['sin_enviar'] is None
    f = a.sancion_facturas(UNO, t)
    assert f['ok'] and f['facturas'][0]['llego'] == llego.strftime('%d/%m/%Y') and f['cuenta']['prescribe'] == Z.mas_anios(llego, 4).strftime('%d/%m/%Y')
    assert not a.sancion_facturas(DOS, t)['ok'] and a.sancion_caso('', '60.000')['sancion'] == 300.0 and not a.sancion_caso(UNO, '')['ok']
    assert a.sancion_plazos('resolucion', hoy.isoformat(), '')['ok'] and not a.sancion_plazos('propuesta', 'ayer')['ok']
    assert os.path.isfile(a.sanciones_excel()['ruta'])
    # en equipo, el ordenador que solo consulta ve lo mismo y deja el Excel en su carpeta
    C.guardar(dict(cfg, modo='consulta', rutas=dict(cfg['rutas'], informes=str(tmp_path / 'luis'))))
    assert a.sanciones()['total'] == 500.0 and a.sanciones_excel()['ruta'].startswith(str(tmp_path / 'luis'))


def test_cada_explicacion_dice_de_que_articulo_sale(monkeypatch):
    temas = Z.grupo()['temas']
    assert [t['clave'] for t in temas] == ['sii-sanciones', 'sii-sancion-llega']
    citadas = set()
    for t in temas:
        preguntas = next(c for tipo, c in t['bloques'] if tipo == 'preguntas')
        assert t['bloques'][-1][0] == 'nota' and Z.REVISADO in t['bloques'][-1][1] and len({q['pregunta'] for q in preguntas}) == len(preguntas)
        for q in preguntas:
            assert q['fuentes'] and all(Z.url(k) or ':' in k for k, _ in q['fuentes']), q['pregunta']
            citadas |= {k for k, _ in q['fuentes']}
    assert set(Z.LEYES) <= citadas | {'lgt211'}  # ninguna de más; la del plazo para resolver va en los pasos
    assert all(re.fullmatch(r'https://www\.boe\.es/buscar/act\.php\?id=BOE-A-\d{4}-\d+#a\d+(bis)?', u) for _, u in Z.LEYES.values())
    textos = dict(ayuda.temas({'rutas': {}}))
    assert Z.url('lgt200') in textos['Cómo funcionan las sanciones'] and 'De dónde sale' in textos['Si te llega una sanción']
    abiertas = []
    monkeypatch.setattr('webbrowser.open', abiertas.append)
    monkeypatch.delenv('CONTROLSII_SIN_VENTANAS', raising=False)
    assert A.Api().abrir_aeat('lgt200') and abiertas == [Z.url('lgt200')]
    assert not any(Z.url(x) for x in ('', None, 'lgt999', 'https://example.com', ['lgt200'], {}))
