"""El 303 de quien no está en un grupo de IVA: sus casillas, el fichero, las cuotas a compensar de un mes a otro, los PDF de lo presentado y la
rectificativa. Datos inventados: el mismo libro que test_iva.py."""
import json
import os
from decimal import Decimal

import openpyxl
import pytest

import libros_erp as B
import pdf_aeat as Q
from conftest import cuenta
from controlsii import extraer as X
from controlsii import hoja as H
from controlsii import iva as V
from controlsii import modelos as M
from controlsii import presentar as P
from controlsii import presentar303 as T
from controlsii.ventana import api as A
from test_hoja import celda, renglon
from test_iva import MES, SOC, confirmar_todo, montar

D = Decimal
AGRO = {'nif': B.cif('B', '0010006'), 'nombre': 'Arbea Agro, S.L.', 'carpeta': '03. AGRO'}
DIC, FICHERO, RECT = '2026/12', '303 2026-11 - Arbea Logística, S.L.303', '303 2026-11 - Arbea Logística, S.L - rectificativa.303'
# lo que tiene que salir de libros_erp.FACTURAS en noviembre: lo mismo que en el 322 (test_iva.CASILLAS), con los números del 303
CASILLAS = {7: 4000, 8: 21, 9: 840, 4: 300, 5: 10, 6: 30, 14: -200, 15: -42, 22: 400, 23: D('5.2'), 24: D('20.8'), 59: 3000, 10: 5000, 11: 1050, 12: 8000, 13: 1680,
            28: 12870, 29: D('2675.2'), 36: 5000, 37: 1050, 40: -300, 41: -63, 27: D('3578.8'), 45: D('3662.2'),
            **{n: D('-83.4') for n in (46, 64, 66, 69, 71)}, 65: 100}
SIN_CUENTA = 'Falta la cuenta (IBAN) para la devolución. Escríbela en los datos de la sociedad.'
IMPRESOS = {2: 4, 5: 10, 8: 21, 157: D('1.75'), 169: D('0.5'), 20: D('1.4'), 23: D('5.2')}


def sola(tmp_path, monkeypatch, datos=True, **mas):
    cfg, cons = montar(tmp_path, monkeypatch, **mas)
    confirmar_todo(cfg, cons)
    if datos:
        T.poner_datos(cfg, {SOC: {'redeme': False}})
    return cfg, cons


def pdf303(tmp_path, casillas=CASILLAS, mes=MES, just='3030000000001', nif=SOC, **mas):
    return Q.modelo_303(str(tmp_path / ('%s %s.pdf' % (just, mes[5:]))), mes, nif, 'ARBEA LOGISTICA SL', casillas, justificante=just, **mas)


def fichero(cfg, nombre=FICHERO, mes='2026-11'):
    with open(os.path.join(cfg['rutas']['informes'], 'IVA de ' + mes, P.CARPETA, nombre), encoding=M.CODIGO, newline='') as f:
        return M.leer(f.read())


def con(casillas, deducido=0, **mas):
    """Las casillas de un 303 con ese IVA de más deducido (o de menos, si es negativo), y otras que se digan."""
    c = {**casillas, 29: casillas[29] + deducido, 45: casillas[45] + deducido, **{n: casillas[n] - deducido for n in (46, 64, 66, 69, 71)}}
    return {**c, **{int(k[1:]): v for k, v in mas.items()}}


def una(cfg, cons, mes=MES):
    return T.pantalla(cfg, cons, mes)['sociedades'][0]


# ------------------------------------------------------------------ las casillas
def test_las_mismas_casillas_con_los_numeros_del_303(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    _, por, _, _, cods, g = V._datos(cfg, cons)
    assert V.del_mes(SOC, MES, por, cods, g)['casillas'] == CASILLAS
    s, = V.resumen(cfg, cons, MES)['sociedades']
    assert (s['modelo'], s['resultado'], s['antes'], s['estado']) == ('303', D('-83.4'), 0, 'revisar')
    # y un ajuste, con las casillas del 303
    V.ajustar(cfg, SOC, MES, 44, '-10', 'La prorrata')
    assert una(cfg, cons)['resultado'] == D('-73.4') and V.resumen(cfg, cons, MES)['sociedades'][0]['estado'] == 'revisar'
    with pytest.raises(ValueError, match='Elige la casilla'):
        V.ajustar(cfg, SOC, MES, 66, '10', 'La 66 del 322, que en el 303 es otra')


def test_cada_casilla_del_322_tiene_la_suya_en_el_303():
    assert len(set(V.EN_EL_303.values())) == len(V.EN_EL_303) and set(V.NOMBRES['322']) - set(V.EN_EL_303) == {66}
    del_303 = {int(c) for n in (1, 3, 4) for _, _, q, c in M.campos(M._del_anio(M.PAGINAS['303', n], 2027)) if q in ('casilla', 'signo', 'tanto')}
    assert set(V.EN_EL_303.values()) <= del_303 and set(P.TEXTOS['303']) <= del_303
    for k, x in V.CASILLAS['322'].items():  # la tabla de cada modelo, escrita dos veces: que digan lo mismo
        if k not in ('general', 'otros', 'recargo', 'recargo_otros', 'final', 'siempre'):
            y = V.CASILLAS['303'][k]
            assert (y == {c: V.EN_EL_303[n] for c, n in x.items()}) if k == 'info' else (y == V.EN_EL_303[x]) if isinstance(x, int) else [V.EN_EL_303.get(n) for n in x] == list(y), k


# ------------------------------------------------------------------ de principio a fin
def test_del_libro_al_303(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch, datos=False)
    s = una(cfg, cons)
    assert (s['fichero'], s['motivo'], s['tipo'], s['saldo']['origen']) == ('no', 'Faltan sus datos.', 'C', '')
    with pytest.raises(ValueError, match='Faltan sus datos'):
        T.generar(cfg, cons, MES)
    T.poner_datos(cfg, {SOC: {'redeme': False}})
    assert una(cfg, cons)['fichero'] == 'falta'
    r = T.generar(cfg, cons, MES)
    assert (r['hechos'], r['por_revisar'], r['mal'], os.listdir(r['carpeta'])) == (1, ['Arbea Logística, S.L.'], [], [FICHERO])
    x = fichero(cfg)
    assert {k: v for k, v in x['casillas'].items() if v} == {**IMPRESOS, **CASILLAS}
    assert (x['datos']['tipo'], x['datos']['marcas'], x['datos']['otras'], x['datos']['sin_actividad']) == ('C', '223222222', '2002', '')
    assert una(cfg, cons)['fichero'] == 'hecho'

    # presentado: su PDF dice lo mismo, y lo que quedó a compensar pasa solo al mes siguiente
    assert P.anadir(cfg, [pdf303(tmp_path, {**CASILLAS, 72: D('83.4')})]) == {'leidos': [{'modelo': '303', 'nif': SOC, 'mes': MES}], 'mal': []}
    s = una(cfg, cons)
    assert (s['fichero'], s['comparacion'], s['complementaria'], s['presentado']['justificante']) == ('presentado', {'diferencia': 0, 'centimos': False, 'casillas': []}, None, '3030000000001')
    with pytest.raises(ValueError, match='Todos los 303 de este mes están ya presentados'):
        T.generar(cfg, cons, MES)
    s = una(cfg, cons, DIC)
    assert (s['saldo']['pendientes'], s['saldo']['origen'], s['resultado'], s['tipo']) == (D('83.4'), 'Del 303 de noviembre de 2026', D('-16.8'), 'C')
    f = H.ficha(cfg, cons, SOC, DIC)['hoja']
    assert [celda(f, n)['calculado'] for n in (110, 78, 87, 71)] == [D('83.4'), None, D('83.4'), D('-16.8')]


def test_si_no_hay_ninguna_que_presente_el_303(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    V.poner_grupo(cfg, [SOC], SOC)
    with pytest.raises(ValueError, match='Todas tus sociedades están en el grupo de IVA'):
        T.pantalla(cfg, cons, MES)
    V.poner_grupo(cfg, [], '')
    with pytest.raises(ValueError, match='ya no hay nada de ese mes'):
        T.generar(cfg, cons, '2026/03')


def test_la_que_no_lleva_el_sii_no_sale(tmp_path, monkeypatch):
    """Una sociedad sin ninguna factura, ni en los libros ni en el SII, no lo lleva: su 303 es trimestral y no se le hace ninguno."""
    cfg, cons = sola(tmp_path, monkeypatch, sociedades=[dict(B.SOC), dict(AGRO)])
    p = T.pantalla(cfg, cons, MES)
    assert [s['nif'] for s in p['sociedades']] == [SOC] and p['sin_nada'] == ['Arbea Agro, S.L.'] and T.generar(cfg, cons, MES)['hechos'] == 1
    assert H.ficha(cfg, cons, AGRO['nif'], MES)['cabecera']['tipo'] == 'N'  # pero se puede abrir
    V.poner_grupo(cfg, [SOC], SOC)
    with pytest.raises(ValueError, match='no tienen ninguna factura'):
        T.pantalla(cfg, cons, MES)


# ------------------------------------------------------------------ las cuotas a compensar
def test_de_donde_salen_las_cuotas_a_compensar(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    saldo = lambda mes=MES: T.saldo(V.guardado(cfg), SOC, mes)  # noqa: E731
    assert saldo() == {'puede_devolver': False, 'devolver': False, 'pendientes': 0, 'origen': ''}
    # el que se presentó este mes ya las llevaba
    P.anadir(cfg, [pdf303(tmp_path, {**CASILLAS, 110: D(40), 87: D(40), 72: D('83.4')})])
    assert (saldo()['pendientes'], saldo()['origen']) == (40, 'Las que lleva el 303 presentado')
    assert (saldo(DIC)['pendientes'], saldo(DIC)['origen']) == (D('123.4'), 'Del 303 de noviembre de 2026')  # las de antes y las suyas
    # el del mes anterior manda sobre él, y lo escrito a mano, sobre los dos
    P.anadir(cfg, [pdf303(tmp_path, {71: D(10), 69: D(10)}, '2026/10', '3030000000055')])
    assert (saldo()['pendientes'], saldo()['origen']) == (0, 'El 303 de octubre de 2026 no dejó ninguna')
    assert [x['casilla'] for x in una(cfg, cons)['comparacion']['casillas']] == [110]  # y se dice que no coincide
    T.poner_mes(cfg, SOC, MES, '1.000,50')
    assert (saldo()['pendientes'], saldo()['origen']) == (D('1000.5'), 'a_mano')
    T.poner_mes(cfg, SOC, MES, '')
    assert saldo()['origen'] == 'El 303 de octubre de 2026 no dejó ninguna'
    for malo in ('-5', 'hola'):
        with pytest.raises(ValueError, match='Escribe las cuotas a compensar en positivo'):
            T.poner_mes(cfg, SOC, MES, malo)
    with pytest.raises(ValueError, match='Elige la sociedad'):
        T.poner_mes(cfg, 'X', MES, '5')


@pytest.mark.parametrize('casillas, quedan', [
    ({71: D(-80), 72: D(80)}, 80), ({71: D(-80), 87: D(5)}, 85), ({71: D(-80), 73: D(80)}, 0), ({71: D(50), 87: D(5)}, 5),
    ({71: D(-150), 111: D(100), 72: D(50)}, 50), ({71: D(-150), 111: D(100)}, 50), ({}, 0)])
def test_lo_que_deja_un_303_para_el_siguiente(casillas, quedan):
    """Lo que salió a compensar y lo que no se aplicó; lo que se pidió que devolvieran, no, y de una rectificativa, solo lo que no es un pago de más."""
    assert T._quedan(casillas) == quedan


def test_pedir_la_devolucion(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    T.poner_mes(cfg, SOC, MES, '1.000', True)
    s = una(cfg, cons)
    assert (s['tipo'], s['resultado'], s['saldo']['puede_devolver'], s['saldo']['elige']) == ('C', D('-83.4'), False, False)  # solo en diciembre…
    T.poner_mes(cfg, SOC, DIC, '1.000', True)
    s = una(cfg, cons, DIC)
    assert (s['tipo'], s['resultado'], s['saldo']['elige']) == ('D', D('-1016.8'), True)  # …y entonces, también lo de antes
    # o cualquier mes, si está en el registro de devolución mensual: ahí es lo normal, y se puede decir que no
    T.poner_datos(cfg, {SOC: {'redeme': True}})
    assert T.saldo(V.guardado(cfg), SOC, '2026/09')['devolver'] and una(cfg, cons)['tipo'] == 'D'  # las cuotas se escribieron antes, sin elegir nada
    # el fichero dice en qué cuenta: sin ella, la web de la AEAT no lo admite
    s = una(cfg, cons)
    assert (s['fichero'], s['motivo'], s['saldo']['cuenta']) == ('no', SIN_CUENTA, '')
    with pytest.raises(ValueError, match='La cuenta de Arbea Logística, S.L. no está bien escrita'):
        T.poner_datos(cfg, {SOC: {'redeme': True, 'cuenta': cuenta()[:-1] + '0'}})
    T.poner_datos(cfg, {SOC: {'redeme': True, 'cuenta': cuenta()}})
    assert (una(cfg, cons)['fichero'], una(cfg, cons)['saldo']['cuenta'], H.ficha(cfg, cons, SOC, MES)['saldo']['cuenta']) == ('falta', cuenta(), cuenta())
    T.generar(cfg, cons, MES)
    x = fichero(cfg)
    assert [x['datos'][k] for k in ('tipo', 'marcas', 'iban', 'sepa')] == ['D', '213222222', cuenta(), '1']
    T.poner_mes(cfg, SOC, MES, '1.000', False)
    T.generar(cfg, cons, MES)
    assert [fichero(cfg)['datos'][k] for k in ('tipo', 'iban', 'sepa')] == ['C', '', '0']  # si se guarda para otro mes, no se manda
    s = una(cfg, cons)
    assert (s['tipo'], s['resultado'], s['saldo']['elige']) == ('C', D('-83.4'), True) and T.pantalla(cfg, cons, MES)['total'] == {'ingresar': 0, 'compensar': D('83.4'), 'devolver': 0}
    # y una vez presentado, lo que se pidió: no es una diferencia
    P.anadir(cfg, [pdf303(tmp_path, {**CASILLAS, 110: D(1000), 78: D(1000), 69: D('-1083.4'), 71: D('-1083.4'), 73: D('1083.4')}, redeme=True)])
    s = una(cfg, cons)
    assert s['saldo']['devolver'] and s['comparacion']['casillas'] == [] and T.saldo(V.guardado(cfg), SOC, DIC)['pendientes'] == 1000  # la de diciembre se escribió


# ------------------------------------------------------------------ lo que pide el fichero
def test_lo_que_ya_dice_el_pdf_no_hay_que_escribirlo(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch, datos=False)
    P.anadir(cfg, [pdf303(tmp_path, {}, '2025/12', '3030000000011', cuando='20-01-2026 a las 09:00:00', actividad=('A03', '6512')),
                   pdf303(tmp_path, {}, '2026/10', '3030000000012', cuando='20-11-2026 a las 09:00:00', redeme=True)])
    datos = T.pantalla(cfg, cons, MES)['datos'][SOC]
    assert datos == {'redeme': True, 'cuenta': '', 'actividad': ['A03', '6512'], 'sabido': True} and V.guardado(cfg)['presentacion'] == {}
    T.poner_datos(cfg, {SOC: dict(datos)})  # guardar sin cambiar nada no deja nada escrito
    assert V.guardado(cfg)['presentacion'] == {'303': {}} and una(cfg, cons)['motivo'] == SIN_CUENTA  # la cuenta no la dice: en el REDEME se da por pedida la devolución
    T.poner_datos(cfg, {SOC: {'redeme': False, 'cuenta': cuenta(), 'actividad': ['A01', '861.2']}, 'X': {'redeme': True}})
    assert V.guardado(cfg)['presentacion'] == {'303': {SOC: {'redeme': False, 'cuenta': cuenta(), 'actividad': ['A01', '8612']}}}
    T.poner_mes(cfg, SOC, MES, '5')
    T.poner_datos(cfg, {SOC: dict(datos)})  # y las cuotas de cada mes siguen
    assert V.guardado(cfg)['presentacion'] == {'303': {SOC: {'meses': {MES: {'pendientes': 500}}}}}
    with pytest.raises(ValueError, match='epígrafe del IAE'):
        T.poner_datos(cfg, {SOC: {'actividad': ['A03', '65123']}})


def test_un_grupo_y_una_sociedad_fuera(tmp_path, monkeypatch):
    """Lo del 353 y lo del 303 se guardan juntos y no se pisan, y un ajuste es de las casillas del modelo que se presentaba."""
    cfg, cons = sola(tmp_path, monkeypatch, datos=False, sociedades=[dict(B.SOC), dict(AGRO)])
    V.poner_grupo(cfg, [AGRO['nif']], AGRO['nif'])
    T.poner_datos(cfg, {SOC: {'cuenta': cuenta()}})
    T.poner_mes(cfg, SOC, MES, '7')
    P.poner_datos(cfg, {'numero': 'IVA0123/26', 'redeme': True, 'cuenta': cuenta(2)})
    P.poner_mes(cfg, MES, '9')
    x = V.guardado(cfg)['presentacion']
    assert (x['numero'], x['meses'][MES]['pendientes'], x['303'][SOC]['meses'][MES]['pendientes'], x['cuenta'], x['303'][SOC]['cuenta']) == ('IVA0123/26', 900, 700, cuenta(2), cuenta())
    assert [s['nif'] for s in P.pantalla(cfg, cons, MES)['sociedades']] == [AGRO['nif']] and una(cfg, cons)['nif'] == SOC
    V.ajustar(cfg, SOC, MES, 59, '100', 'Una entrega a la UE')  # la 59 del 322 son las compensaciones agrarias
    V.ajustar(cfg, SOC, MES, 60, '50', 'Una exportación')
    V.poner_grupo(cfg, [SOC, AGRO['nif']], AGRO['nif'])
    assert V.ficha(cfg, cons, SOC, MES)['ajustes'] == [] and P.pantalla(cfg, cons, MES)['sociedades'][1]['resultado'] == D('-83.4')
    V.ajustar(cfg, SOC, MES, 66, '5', 'De antes del grupo')
    a, = V.ficha(cfg, cons, SOC, MES)['ajustes']
    assert (a['i'], a['casilla']) == (2, 66) and V.quitar_ajuste(cfg, SOC, MES, a['i'])  # se quita ese, no el primero de la lista
    V.poner_grupo(cfg, [AGRO['nif']], AGRO['nif'])
    assert [a['casilla'] for a in V.ficha(cfg, cons, SOC, MES)['ajustes']] == [59, 60]
    e = A.Api().equivalencias()['programas'][0]
    assert e['abonos'] == ['[14] [15]', '[40] [41]'] and next(o['casillas'] for o in e['opciones']['R'] if o['clave'] == 'interior') == '[28] [29]'


def test_un_ajuste_de_antes_de_que_se_apuntara_el_modelo(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    d = V.guardado(cfg)
    d['ajustes'][V._clave_ajuste(SOC, MES)] = [{'casilla': 60, 'importe': 500, 'motivo': 'De la 0.2.55'}]
    V._escribir(cfg, d)
    assert V.ajustes_de(V.guardado(cfg), SOC, MES) == []  # entonces solo los había del 322
    V.poner_grupo(cfg, [SOC], SOC)
    assert [a['casilla'] for a in V.ajustes_de(V.guardado(cfg), SOC, MES)] == [60]


def test_lo_que_se_guardo_en_la_0_2_56(tmp_path, monkeypatch):
    """Decía si la sociedad lleva el SII porque quiere. En un 303 mensual la AEAT no lo admite: no se hace caso, y al guardar se quita."""
    cfg, cons = sola(tmp_path, monkeypatch, datos=False)
    d = V.guardado(cfg)
    d['presentacion'] = {'303': {SOC: {'redeme': False, 'voluntario': True}}}
    V._escribir(cfg, d)
    assert T.pantalla(cfg, cons, MES)['datos'][SOC] == {'redeme': False, 'cuenta': '', 'actividad': [], 'sabido': True}
    T.generar(cfg, cons, MES)
    assert fichero(cfg)['datos']['otras'] == '2002'
    T.poner_datos(cfg, T.pantalla(cfg, cons, MES)['datos'])
    assert V.guardado(cfg)['presentacion'] == {'303': {SOC: {'redeme': False}}}


def test_diciembre_suma_el_anio(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    p = T.pantalla(cfg, cons, DIC)
    assert p['diciembre'] and len(p['sin_libro']) == 10 and p['sociedades'][0]['motivo'] == 'En diciembre hacen falta su actividad y su epígrafe del IAE.'
    T.poner_datos(cfg, {SOC: {'actividad': ['A03', '7221']}})
    V.ajustar(cfg, SOC, DIC, 99, '500', 'Venta de una furgoneta')
    T.generar(cfg, cons, DIC)
    x = fichero(cfg, '303 2026-12 - Arbea Logística, S.L.303', '2026-12')
    # noviembre (4.000 + 300 − 200 del abono) y diciembre (100); la entrega a la UE; y sin la furgoneta
    assert (x['datos']['otras'], x['datos']['actividad'], x['datos']['iae'], [x['casillas'][n] for n in (80, 93, 99, 88)]) == ('2112', 'A03', '7221', [4200, 3000, 500, 6700])
    f = H.ficha(cfg, cons, SOC, DIC)
    assert f['cabecera']['actividad'] == ['A03', '7221'] and f['hoja'][-1]['titulo'] == 'Operaciones del año' and celda(f['hoja'], 88)['calculado'] == 6700


def test_las_ventas_al_cero_por_ciento_van_con_las_exentas_del_anio(monkeypatch):
    m = T.Mes.__new__(T.Mes)
    m.mes, m.por, m.cods, m.g = DIC, {}, {}, {}
    monkeypatch.setattr(V, 'del_mes', lambda nif, mes, *a: {'casillas': {150: D(10), 7: D(1), 60: D(2)}})
    assert {n: v for n, v in m.anual(SOC).items() if v} == {80: 12, 94: 144, 88: 156}


# ------------------------------------------------------------------ la rectificativa
def test_una_rectificativa_que_sube_el_resultado(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match='hace falta el PDF de lo que se presentó'):
        T.generar_rectificativa(cfg, cons, SOC, MES)
    V.ajustar(cfg, SOC, MES, 29, '-1.000', 'No se deduce')  # a ingresar 916,60 €
    P.anadir(cfg, [pdf303(tmp_path, con(CASILLAS, -900), redeme=True)])  # y se declararon 816,60 €
    T.poner_datos(cfg, {SOC: {'redeme': False}})  # ya no está en el registro
    s = una(cfg, cons)
    assert s['comparacion']['diferencia'] == -100 and s['complementaria'] == {'fichero': 'falta', 'motivo': ''}
    assert T.generar_rectificativa(cfg, cons, SOC, MES)['carpeta'].endswith(P.CARPETA)
    x = fichero(cfg, RECT)
    assert [x['datos'][k] for k in ('rectificativa', 'anterior', 'motivo', 'tipo', 'marcas', 'iban')] == ['X', '3030000000001', 'X', 'I', '213222222', '']  # lo de la que corrige: el REDEME
    assert [x['casillas'][n] for n in (29, 69, 70, 71, 111)] == [D('1675.2'), D('916.6'), D('816.6'), 100, 0]
    assert una(cfg, cons)['complementaria']['fichero'] == 'hecho'
    # al presentarla queda igual que lo calculado, y otra más parte de ella
    P.anadir(cfg, [pdf303(tmp_path, con(CASILLAS, -1000, _70=D('816.6'), _71=100), just='3030000000077', anterior='3030000000001', cuando='15-02-2027 a las 09:00:00')])
    s = una(cfg, cons)
    assert s['comparacion']['casillas'] == [] and s['complementaria'] is None and s['presentado']['complementaria']
    f = H.ficha(cfg, cons, SOC, MES)
    assert (f['cabecera']['presentado'], f['cabecera']['resultado'], celda(f['hoja'], 71)['otro_p'], celda(f['hoja'], 70)['otro_p']) == (D('916.6'), D('916.6'), None, None)
    V.ajustar(cfg, SOC, MES, 29, '-10', 'Otro gasto')
    T.generar_rectificativa(cfg, cons, SOC, MES)
    x = fichero(cfg, RECT)
    assert (x['datos']['anterior'], [x['casillas'][n] for n in (69, 70, 71)]) == ('3030000000077', [D('926.6'), D('916.6'), 10])


def test_una_rectificativa_que_lo_baja(tmp_path, monkeypatch):
    """Con la del 303 se puede: lo que se pagó de más se pide en ella."""
    cfg, cons = sola(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf303(tmp_path, con(CASILLAS, -1000))])  # se declararon 916,60 € y sale a compensar 83,40 €
    s = una(cfg, cons)
    # no se pide la devolución, pero la AEAT tiene que devolver lo que se pagó de más: hace falta la cuenta
    assert s['comparacion']['diferencia'] == 1000 and s['complementaria'] == {'fichero': 'no', 'motivo': SIN_CUENTA}
    T.poner_datos(cfg, {SOC: {'cuenta': cuenta()}})
    assert una(cfg, cons)['complementaria'] == {'fichero': 'falta', 'motivo': ''}
    T.generar_rectificativa(cfg, cons, SOC, MES)
    x = fichero(cfg, RECT)
    assert [x['datos'][k] for k in ('tipo', 'iban', 'sepa')] == ['C', cuenta(), '1'] and [x['casillas'][n] for n in (69, 70, 71, 111)] == [D('-83.4'), D('916.6'), -1000, D('916.6')]
    # si aún hay que corregir otra vez, depende de si la AEAT ha aceptado la anterior
    P.anadir(cfg, [pdf303(tmp_path, {**CASILLAS, 70: D('916.6'), 71: D(-1000), 111: D('916.6'), 72: D('83.4'), 60: D(7)}, just='3030000000077', anterior='3030000000001', cuando='15-02-2027 a las 09:00:00')])
    s = una(cfg, cons)
    assert [c['casilla'] for c in s['comparacion']['casillas']] == [60] and s['complementaria']['fichero'] == 'no' and 'La última rectificativa bajó el resultado' in s['complementaria']['motivo']
    assert T.saldo(V.guardado(cfg), SOC, DIC)['pendientes'] == D('83.4')


def test_la_rectificativa_de_uno_a_devolver_se_rellena_en_la_web(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf303(tmp_path, con(CASILLAS, 50, _73=D('133.4')), redeme=True)])
    s = una(cfg, cons)
    assert s['tipo'] == 'D' and s['complementaria']['fichero'] == 'no' and 'se pidió la devolución' in s['complementaria']['motivo']
    with pytest.raises(ValueError, match='Elige la sociedad'):
        T.generar_rectificativa(cfg, cons, 'X', MES)


# ------------------------------------------------------------------ la pantalla y el Excel
@pytest.mark.parametrize('anio', [2026, 2027])
def test_estan_todas_las_casillas_y_en_el_orden_del_modelo(anio):
    del_modelo = [int(c) for n in (1, 3, 4) for _, _, q, c in M.campos(M._del_anio(M.PAGINAS['303', n], anio)) if q in ('casilla', 'signo', 'tanto')]
    mias = [n for _, _, renglones in H.APARTADOS['303'] for r in renglones for n in r[1:] if n]
    # las de tributar a varias Administraciones y la [111], que solo es de las rectificativas
    assert len(mias) == len(set(mias)) and set(del_modelo) - set(mias) == {89, 90, 91, 92, 107, 111} and not set(mias) - set(del_modelo)
    assert (H.TOTALES['303'] | H.RARAS['303']) <= set(mias)
    dev, ded = ([n for r in H.APARTADOS['303'][i][2] for n in r[1:] if n] for i in (0, 1))
    assert dev + ded == [n for n in del_modelo if n in set(dev + ded)]


def test_lo_presentado_al_lado_de_lo_calculado(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf303(tmp_path, con(CASILLAS, 100))])
    f = H.ficha(cfg, cons, SOC, MES)
    h = f['hoja']
    assert [(a['titulo'], a['pagina']) for a in h] == [('IVA devengado', 1), ('IVA deducible', 1), ('Resultado', 3), ('Información adicional', 3)]
    assert {c['n'] for a in h for r in a['renglones'] for c in r['celdas'].values() if c['otro_c'] is not None} == {29, 45, 46, 64, 66, 69, 71}
    # el formulario trae los tipos impresos: aquí solo salen en las filas que llevan algo
    assert [(celda(h, n)['calculado'], celda(h, n)['presentado']) for n in (8, 2, 20, 23)] == [(21, 21), (None, None), (None, None), (D('5.2'), D('5.2'))]
    assert {k: f['cabecera'][k] for k in ('tipo', 'tipo_presentado', 'resultado', 'presentado')} == {'tipo': 'C', 'tipo_presentado': 'C', 'resultado': D('-83.4'), 'presentado': D('-183.4')}
    assert (f['modelo'], renglon(h, 28)['facturas'], f['comparacion']['diferencia'], f['saldo']['elige']) == ('303', 5, -100, False)


def test_el_excel_del_303(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch)
    T.poner_mes(cfg, SOC, MES, '40')
    ruta = V.escribir_excel(cfg, cons, SOC, MES)
    assert os.path.basename(ruta) == '303 2026-11 - Arbea Logística, S.L.xlsx'
    filas = {r[1]: r for r in openpyxl.load_workbook(ruta)['Casillas'].iter_rows(min_row=7, values_only=True) if r[1]}
    assert filas['Ventas al 21 %'][2] == '[7] [9]' and filas['Total devengado'][2] == '[27]' and filas['Total deducible'][2] == '[45]'
    assert [filas[t][2] for t in ('Devengado menos deducible', 'Atribuible al Estado, 100 %', 'Cuotas a compensar de meses anteriores, aplicadas', 'Resultado del 303')] == ['[46]', '[66]', '[78]', '[71]']
    assert filas['Cuotas a compensar de meses anteriores, aplicadas'][5] == 0 and filas['Resultado del 303'][5].startswith('=ROUND(F')


# ------------------------------------------------------------------ lo que pide la ventana
def test_la_ventana(tmp_path, monkeypatch):
    cfg, cons = sola(tmp_path, monkeypatch, datos=False)
    abiertos, v, elegidos = [], A.Api(), []
    monkeypatch.setattr(X, 'abrir', abiertos.append)
    monkeypatch.setattr(v, '_elegir_pdf', lambda: elegidos)
    p = v.iva_303()
    assert p['ok'] and p['puede'] and p['mes'] == MES and p['total'] == {'ingresar': 0, 'compensar': 83.4, 'devolver': 0} and not v.iva_presentar()['ok']
    assert v.iva_ficheros('303', MES) == {'ok': False, 'mensaje': 'Faltan sus datos.'} and not abiertos
    assert v.iva_datos_303({SOC: {'redeme': True}}) == {'ok': True} == v.iva_datos_303('x') and v.iva_saldo_303(SOC, MES, '10', True) == {'ok': True}
    assert v.iva_saldo_303(SOC, MES, 'hola')['mensaje'].startswith('Escribe las cuotas') and v.iva_ficheros('303', MES) == {'ok': False, 'mensaje': SIN_CUENTA}
    assert v.iva_datos_303({SOC: {'redeme': True, 'cuenta': cuenta()}}) == {'ok': True} and v.iva_ficheros('303', MES)['hechos'] == 1
    assert abiertos == [os.path.join(cfg['rutas']['informes'], 'IVA de 2026-11', P.CARPETA)]
    f = v.iva_sociedad(SOC, MES)
    json.dumps([v.iva_303(MES), f])  # todo puede ir a la ventana
    assert (f['modelo'], f['cabecera']['tipo'], f['cabecera']['resultado'], f['saldo']['elige'], f['saldo']['pendientes']) == ('303', 'D', -93.4, True, 10)
    elegidos.append(pdf303(tmp_path, con(CASILLAS, -1000), redeme=True))
    assert v.iva_pdf()['leidos'] == [{'modelo': '303', 'nif': SOC, 'mes': MES}] and v.iva_complementaria('303', SOC, MES)['ok'] and len(abiertos) == 2 and v.iva_excel(SOC, MES)['ok']
    assert v.iva_justificante(SOC, MES, '3220000000001')['mensaje'] == 'El justificante de un 303 tiene 13 cifras y empieza por 303.'
    assert v.iva_justificante(SOC, MES, '3030000000044') == {'ok': True} and v.iva_303(MES)['sociedades'][0]['presentado']['a_mano']
