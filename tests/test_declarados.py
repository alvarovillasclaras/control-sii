"""El 347 como si se presentara: quién entra, quién no y por qué. Todo inventado (NIF con el código de provincia 00)."""
import os
from datetime import date

import pytest
from openpyxl import load_workbook

from controlsii import config as C
from controlsii import declarados as D
from controlsii import equipo as E
from controlsii import m347 as M
from controlsii.ventana import api as A
from sii_comun import escribir_csv
from sii_consolidado import CAB_EMI, CAB_REC

LOGI, AGRO, VIEJA = 'B00000026', 'B00000067', 'B00000422'
NOMBRES = {LOGI: 'Arbea Logística, S.L.', AGRO: 'Arbea Agro, S.L.'}
HOY = date(2027, 2, 10)


def rec(num, nif, total, mes=3, soc=LOGI, base=None, nombre='', **mas):
    return dict({'ID': num, 'Sociedad': NOMBRES.get(soc, soc), 'NIF_Titular': soc, 'Ejercicio': '2026', 'Periodo': '%02d' % mes, 'Num_Factura': num, 'Num_Factura_Norm': num,
                 'Fecha_Expedicion': '2026-%02d-10' % mes, 'Fecha_Registro_Contable': '2026-%02d-12' % mes, 'Contraparte_ID': nif, 'Contraparte_Tipo_ID': 'NIF',
                 'Contraparte_Nombre': nombre or 'Proveedor ' + nif, 'Tipo_Factura': 'F1', 'Clave_Regimen': '01', 'Base_Total': base if base is not None else round(total / 1.21, 2),
                 'Cuota_Soportada': round(total - total / 1.21, 2), 'Total_Factura': total, 'Estado': 'Correcta'}, **mas)


def emi(num, nif, total, mes=3, soc=LOGI, **mas):
    x = rec(num, nif, total, mes, soc, **mas)
    return dict(x, Cuota_Repercutida=x['Cuota_Soportada'], Base_S1=mas.get('Base_S1', x['Base_Total']))


COMPRAS = [
    rec('1', 'A00000224', 3000), rec('2', 'A00000224', 5.06, 5), rec('3', 'B00000059', 3005.06),  # la segunda pasa por un céntimo menos; la otra, justa: no
    rec('4', 'B00000075', 5000), rec('5', 'B00000075', -2500, 6, Tipo_Factura='R1'),  # el abono la baja
    rec('6', 'B00000083', -4000, 9, Tipo_Factura='R1'),  # en negativo, y pasa sin el signo
    rec('7', 'FR40123456789', 9000, Contraparte_Tipo_ID='02', Contraparte_Pais='FR', ISP='S', Cuota_Soportada=0, Clave_Regimen='09'),
    rec('8', LOGI, 7000, Tipo_Factura='F5'), rec('9', 'CN123', 8000, Contraparte_Tipo_ID='04', Contraparte_Pais='CN', Clave_Regimen='13', Cuota_Soportada=0),
    rec('10', 'US99', 4000, Contraparte_Tipo_ID='04', Contraparte_Pais='US', ISP='S', Cuota_Soportada=0),  # un servicio de fuera de la UE: va, aparte
    rec('11', 'B00000091', 2000), rec('12', 'B00000091', 1500, 8, ISP='S', Cuota_Soportada=0),  # entre las dos líneas llega
    rec('13', '00000001R', 6000, nombre='Marta Soto Vidal'), rec('14', 'B00000109', 3600, 12, Clave_Regimen='12', nombre='Locales Ebro, S.L.'),
    rec('15', 'B00000117', 2000, nombre='Talleres Uno, S.L.'), rec('16', 'B00000125', 1800, nombre='TALLERES UNO SL'),
    rec('17', 'B00000133', 9999, Estado='Anulada'), rec('18', AGRO, 5000, 4), rec('19', 'DE123456789', 6000, Contraparte_Tipo_ID='02', Contraparte_Pais='DE', Cuota_Soportada=0),
    rec('20', 'B00000141', 4000, Tipo_Factura='R4', Tipo_Rectificativa='S'), rec('21', 'B00000158', 3500, Clave_Regimen='07')]
VENTAS = [
    emi('V1', 'B00000059', 10000), emi('V2', '', 50000, Tipo_Factura='F4', Contraparte_Tipo_ID=''),
    emi('V3', 'US77', 20000, Contraparte_Tipo_ID='04', Contraparte_Pais='US', Clave_Regimen='02', Causas_Exencion='E2', Base_S1=0, Base_Exenta=20000),
    emi('V4', 'B00000166', 12000, Clave_Regimen='11'), emi('V5', 'B00000174', 12000, Clave_Regimen='13'),
    emi('V6', 'IT12345678901', 9000, Contraparte_Tipo_ID='02', Contraparte_Pais='IT', Causas_Exencion='E5', Base_S1=0, Base_Exenta=9000),
    emi('V7', LOGI, 5000, 4, soc=AGRO), emi('V8', 'B00000190', 8000, Causas_Exencion='E4', Base_S1=0, Base_Exenta=8000)]


@pytest.fixture
def grupo(tmp_path, monkeypatch):
    monkeypatch.setenv('SII_CONFIG', str(tmp_path / 'config.json'))
    monkeypatch.setattr(E, 'quien', lambda: {'pc': 'PC-ANA', 'usuario': 'Ana'})
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'Control SII')
    cfg['sociedades'] = [{'nif': n, 'nombre': s, 'carpeta': '%02d. X' % i} for i, (n, s) in enumerate(NOMBRES.items(), 1)]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    C.guardar(cfg)
    escribir(cfg)
    return cfg


def escribir(cfg, compras=COMPRAS, ventas=VENTAS, hasta=('2026/12', '2026/12')):
    d = cons(cfg)
    escribir_csv(os.path.join(d, 'SII_Recibidas_Facturas.csv'), CAB_REC, [[str(x.get(c, '')) for c in CAB_REC] for x in compras])
    escribir_csv(os.path.join(d, 'SII_Emitidas_Facturas.csv'), CAB_EMI, [[str(x.get(c, '')) for c in CAB_EMI] for x in ventas])
    escribir_csv(os.path.join(d, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES, [[n, s, '1', hasta[0], '', '', hasta[1], '', ''] for n, s in NOMBRES.items()])


def cons(cfg):
    return os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO)


def lineas(cfg, **q):
    return {(x['nif_soc'], x['libro'][0], x['nif'], x['marcas']): x for x in D.filtrar(D.declaracion(cfg, cons(cfg), 2026, HOY), ver='todos', **q)}


def test_entra_quien_pasa_del_limite(grupo):
    xs = lineas(grupo)
    ruiz = xs[LOGI, 'r', 'A00000224', ()]
    assert (ruiz['importe'], ruiz['trimestres'], ruiz['facturas'], ruiz['motivo']) == (300506, [300000, 506, 0, 0], 2, 'umbral')  # justo 3.005,06 €: no pasa
    assert xs[LOGI, 'r', 'B00000059', ()]['motivo'] == 'umbral' and xs[LOGI, 'e', 'B00000059', ()]['motivo'] == ''  # compras y ventas, por separado
    menos = xs[LOGI, 'r', 'B00000075', ()]
    assert menos['motivo'] == 'umbral' and [a[0] for a in menos['avisos']] == ['abonos'] and '5.000,00 €' in menos['avisos'][0][2]
    negativo = xs[LOGI, 'r', 'B00000083', ()]
    assert negativo['motivo'] == '' and negativo['importe'] == -400000 and [a[0] for a in negativo['avisos']] == ['negativo']
    assert (LOGI, 'r', 'B00000133', ()) not in xs  # la anulada no cuenta


@pytest.mark.parametrize('nif, libro, motivo', [
    ('FR40123456789', 'r', 'ue349'), ('IT12345678901', 'e', 'ue349'), (LOGI, 'r', 'propia'), ('CN123', 'r', 'importacion'), ('US77', 'e', 'exportacion'),
    ('B00000166', 'e', 'retencion'), ('', 'e', 'sin_nif')])
def test_lo_que_no_va_dice_por_que(grupo, nif, libro, motivo):
    x = lineas(grupo)[LOGI, libro, nif, ()]
    assert x['motivo'] == motivo and x['avisos'] == [] and abs(x['importe']) > M.UMBRAL


def test_van_en_linea_aparte_y_el_limite_con_todo_junto(grupo):
    xs = lineas(grupo)
    a, b = xs[LOGI, 'r', 'B00000091', ()], xs[LOGI, 'r', 'B00000091', ('isp',)]
    assert (a['importe'], b['importe'], a['junto'], a['motivo'], b['motivo']) == (200000, 150000, 350000, '', '')
    assert [c for c, _, _ in a['avisos']] == ['junto'] and '3.500,00 €' in a['avisos'][0][2]
    assert xs[LOGI, 'r', 'US99', ('isp',)]['motivo'] == ''  # un servicio de fuera de la UE sí se declara
    assert xs[LOGI, 'r', 'B00000109', ('alquiler',)]['motivo'] == '' and [c for c, _, _ in xs[LOGI, 'e', 'B00000174', ('alquiler',)]['avisos']] == ['mixto']
    assert [c for c, _, _ in xs[LOGI, 'r', 'B00000158', ('caja',)]['avisos']] == ['caja'] and [c for c, _, _ in xs[LOGI, 'e', 'B00000190', ('deposito',)]['avisos']] == ['deposito']


def test_lo_que_conviene_mirar(grupo):
    xs = lineas(grupo)
    dos = xs[LOGI, 'r', 'B00000117', ()]
    assert dos['motivo'] == 'umbral' and [c for c, _, _ in dos['avisos']] == ['mismo_nombre']
    assert 'B00000125' in dos['avisos'][0][2] and '3.800,00 €' in dos['avisos'][0][2]
    assert [c for c, _, _ in xs[LOGI, 'r', 'DE123456789', ()]['avisos']] == ['ue'] and [c for c, _, _ in xs[LOGI, 'r', 'B00000141', ()]['avisos']] == ['sustitucion']
    assert xs[LOGI, 'r', AGRO, ()]['grupo'] and xs[LOGI, 'r', AGRO, ()]['nombre'] == NOMBRES[AGRO]
    dice = {a: t for _, t, _, a in D.revisar(D.declaracion(grupo, cons(grupo), 2026, HOY))}
    assert dice == {'persona': 'Un proveedor tiene NIF de persona', 'mismo_nombre': '2 salen con más de un NIF', 'ue': 'Uno es de la UE y no sale como tal en el SII',
                    'sustitucion': 'Uno tiene una rectificativa por sustitución', 'ue349': 'Un proveedor de la UE se queda fuera, por el 349'}


def test_la_retencion_la_dice_la_persona_y_vale_para_todo(grupo):
    v, soto = A.Api(), '00000001R'
    assert [c for c, _, _ in lineas(grupo)[LOGI, 'r', soto, ()]['avisos']] == ['persona']
    k = v.guardar347({'anio': 2026, 'nif': soto, 'nombre': 'Marta Soto Vidal', 'nif_soc': LOGI, 'libro': 'recibidas', 'suyos': ['6.000,00']})['clave']
    assert lineas(grupo)[LOGI, 'r', soto, ()]['peticion'] == (k, 'pendiente')
    assert v.retencion347(LOGI, 'recibidas', soto, True) == {'ok': True, 'lleva': True}
    assert lineas(grupo)[LOGI, 'r', soto, ()]['motivo'] == 'retencion' and M.leer(grupo)['peticiones'][k]['retencion'] is True
    assert v.respuestas347(2026)['filas'][0]['resultado'] == 'retencion' and v.buscar347(2026, 'soto')['filas'][0]['retencion']
    assert v.retencion347(LOGI, 'recibidas', soto, False)['lleva'] is False and lineas(grupo)[LOGI, 'r', soto, ()]['motivo'] == ''
    # y al revés: lo que se dice al anotar una petición, también
    v.guardar347({'anio': 2026, 'nif': soto, 'nombre': 'Marta Soto Vidal', 'nif_soc': LOGI, 'libro': 'recibidas', 'retencion': True})
    assert lineas(grupo)[LOGI, 'r', soto, ()]['motivo'] == 'retencion'
    assert not v.retencion347('B00000999', 'recibidas', soto, True)['ok']


def test_la_respuesta_da_la_misma_cifra_que_la_lista(grupo):
    """Quien compra o vende recibe lo mismo que sale en la lista: las dos usan la misma regla."""
    escribir(grupo, COMPRAS + [rec('30', 'A00000224', 700, Tipo_Factura='F5')])
    v = A.Api()
    k = v.guardar347({'anio': 2026, 'nif': 'A00000224', 'nombre': 'Ruiz', 'nif_soc': LOGI, 'libro': 'recibidas', 'suyos': ['3.005,06']})['clave']
    f, x = v.ficha347(k), D.filtrar(D.declaracion(grupo, cons(grupo), 2026, HOY), ver='umbral', busca='A00000224')[0]
    assert f['total']['nuestro'] == x['importe'] / 100 == 3005.06 and f['resultado'] == 'igual' and v.respuestas347(2026)['filas'][0]['nuestro'] == 3005.06


def test_el_nif_de_antes_y_el_de_la_ue_sin_sus_letras(grupo):
    grupo['nif_anteriores'] = {AGRO: [VIEJA]}
    C.guardar(grupo)
    escribir(grupo, [rec('1', AGRO, 2000), rec('2', VIEJA, 2000), rec('3', VIEJA, 4000, soc=AGRO), rec('4', 'B00000182', 3500, soc=VIEJA)],
             [emi('5', '123456789', 2000, Contraparte_Tipo_ID='02', Contraparte_Pais='DE'), emi('6', 'DE123456789', 2000, Contraparte_Tipo_ID='02', Contraparte_Pais='DE')])
    xs = lineas(grupo)
    assert xs[LOGI, 'r', AGRO, ()]['importe'] == 400000 and xs[LOGI, 'e', 'DE123456789', ()]['importe'] == 400000
    assert xs[AGRO, 'r', AGRO, ()]['motivo'] == 'propia' and xs[AGRO, 'r', 'B00000182', ()]['sociedad'] == NOMBRES[AGRO]
    assert [f['num'] for f in D.facturas_de(grupo, cons(grupo), 2026, xs[LOGI, 'r', AGRO, ()])] == ['1', '2']


def test_de_que_meses_hay_datos(grupo):
    m = lambda hasta, hoy=HOY, desde='2017-07': D.meses(dict(grupo, desde=desde), {LOGI: dict(zip(('Rec_Cerrado_Hasta', 'Emi_Cerrado_Hasta'), hasta))}, 2026, hoy)  # noqa: E731
    assert m(('2026/12', '2026/12'))[LOGI]['estado'] == 'completo' and m(('2027/01', '2027/01'))[LOGI]['estado'] == 'completo'
    assert m(('2026/12', '2026/12'))[AGRO]['estado'] == 'nada'
    x = m(('2026/09', '2026/11'))[LOGI]
    assert (x['estado'], x['dice'], x['texto']) == ('faltan', 'Faltan 3 meses', 'Falta descargar de octubre a diciembre en las compras y de diciembre en las ventas.')
    assert m(('2026/11', '2026/11'), date(2027, 1, 20))[LOGI]['texto'] == 'Falta descargar de diciembre.'
    x = m(('2026/11', '2026/11'), date(2026, 12, 26))[LOGI]
    assert (x['estado'], x['dice']) == ('curso', 'Hasta noviembre')  # diciembre aún no se puede cerrar
    assert m(('2026/12', '2026/12'), desde='2026-04')[LOGI]['dice'] == 'Desde abril'


def test_la_ventana_resume_filtra_y_ensena_las_facturas(grupo):
    v = A.Api()
    r = v.declarado347(2026)
    assert r['ok'] and r['anio'] == 2026 and r['hay'] and r['puede'] and r['total'] == len(r['filas']) == r['resumen']['lineas']
    assert all(not f['motivo'] for f in r['filas']) and r['suma']['importe'] == r['resumen']['importe'] == round(sum(f['importe'] for f in r['filas']), 2)
    assert {s['nif'] for s in r['sociedades']} == {LOGI, AGRO} and sum(s['lineas'] for s in r['sociedades']) == r['resumen']['lineas']
    motivos = {k: n for k, _, _, n in r['motivos']}
    assert motivos['ue349'] == 2 and motivos['importacion'] == motivos['exportacion'] == motivos['propia'] == motivos['sin_nif'] == 1
    solo = v.declarado347(2026, {'nif': AGRO})
    assert [f['nombre'] for f in solo['filas']] == [NOMBRES[LOGI]] and solo['filas'][0]['grupo'] and solo['resumen']['ventas'] == {'n': 1, 'lineas': 1, 'importe': 5000.0}
    assert [f['nif'] for f in v.declarado347(2026, {'ver': 'ue349'})['filas']] == ['FR40123456789', 'IT12345678901']
    assert [f['nombre'] for f in v.declarado347(2026, {'ver': 'todos', 'busca': 'talleres'})['filas']] == ['Talleres Uno, S.L.', 'TALLERES UNO SL']
    assert v.declarado347(2026, {'ver': 'sin_nif'})['filas'][0]['nombre'] == 'Ventas sin identificar al cliente'
    linea = next(f for f in r['filas'] if f['nif'] == 'B00000091' and not f['marcas'])
    assert v.facturas347(2026, linea['id'])['facturas'] == [{'num': '11', 'fecha': '10/03/2026', 'registro': '12/03/2026', 'trimestre': '1.er', 'total': 2000.0}]
    assert v.facturas347(2026, 'no existe')['facturas'] == [] and v.declarado347(2024)['hay'] is False


def test_se_guarda_sumado_hasta_que_algo_cambia(grupo, monkeypatch):
    a = D.declaracion(grupo, cons(grupo), 2026, HOY)
    assert D.declaracion(grupo, cons(grupo), 2026, HOY) is a
    M.poner_retencion(grupo, LOGI, 'recibidas', '00000001R', True)
    b = D.declaracion(grupo, cons(grupo), 2026, HOY)
    assert b is not a and D.pasan(b) == D.pasan(a) - 1
    for anio in range(2017, 2027):
        D.declaracion(grupo, cons(grupo), anio, HOY)
    assert len(D._visto) <= D.MAX_MEMORIA


def test_con_el_fichero_estropeado_la_lista_sale_igual(grupo):
    os.makedirs(os.path.dirname(E.ruta(grupo, M.FICHERO)), exist_ok=True)
    with open(E.ruta(grupo, M.FICHERO), 'w', encoding='utf-8') as f:
        f.write('{')
    d = D.declaracion(grupo, cons(grupo), 2026, HOY)
    assert d['lineas'] and D.revisar(d)[0][0] == 'p-mal' and not A.Api().retencion347(LOGI, 'recibidas', '00000001R', True)['ok']


def test_el_excel(grupo, monkeypatch):
    from controlsii import extraer as X
    monkeypatch.setattr(X, 'abrir', lambda r: None)
    r = A.Api().excel347(2026)
    assert r['ok'] and os.path.basename(r['ruta']) == 'Declarados del 347 de 2026.xlsx'
    wb = load_workbook(r['ruta'])
    assert wb.sheetnames == ['Resumen', 'Declarados', 'Facturas', 'No van', 'Cómo se calcula']
    d = D.declaracion(grupo, cons(grupo), 2026)
    fila = lambda ws: [[c.value for c in f][1:] for f in ws.iter_rows(min_row=7)]  # noqa: E731
    van = [f for f in fila(wb['Declarados']) if f[1]]
    assert len(van) == D.resumen(d)['lineas'] and round(sum(f[6] for f in van), 2) == D.resumen(d)['importe'] / 100
    assert round(sum(f[10] for f in fila(wb['Facturas']) if f[1]), 2) == D.resumen(d)['importe'] / 100  # las facturas suman lo declarado
    caja = next(f for f in van if f[12] == 'Criterio de caja')
    assert caja[7:11] == [None] * 4 and caja[6] == 3500
    assert any('349' in str(f[13]) for f in fila(wb['No van']))
    uno = A.Api().excel347(2026, AGRO)['ruta']
    assert os.path.basename(uno) == 'Declarados del 347 de 2026 - Arbea Agro, S.L.xlsx'
    assert 'no hay nada que exportar' in A.Api().excel347(2020)['mensaje']


def test_el_ordenador_de_consulta_lo_ve_y_no_lo_cambia(grupo, monkeypatch):
    grupo['modo'] = 'consulta'
    C.guardar(grupo)
    v = A.Api()
    assert v.declarado347(2026)['ok'] and not v.declarado347(2026)['puede'] and not v.retencion347(LOGI, 'recibidas', '00000001R', True)['ok']
