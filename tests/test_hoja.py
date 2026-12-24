"""El 322 de una sociedad con la forma del modelo: cada casilla en su sitio, con lo calculado y lo presentado. Datos inventados."""
import json
from decimal import Decimal

import pytest

import libros_erp as B

from controlsii import hoja as H
from controlsii import iva as V
from controlsii import modelos as M
from controlsii import presentar as P
from controlsii.ventana import api as A
from test_iva import CASILLAS, MES, SOC, montar
from test_presentar import AGRO, con_iva, grupo, pdf322, pdf353

D = Decimal


def celda(hoja, n):
    return next(c for a in hoja for r in a['renglones'] for c in r['celdas'].values() if c['n'] == n)


def renglon(hoja, n):
    return next(r for a in hoja for r in a['renglones'] if n in {c['n'] for c in r['celdas'].values()})


@pytest.mark.parametrize('anio', [2026, 2027])
def test_estan_todas_las_casillas_y_en_el_orden_del_modelo(anio):
    del_modelo = [int(c) for n in (1, 2, 3) for _, _, q, c in M.campos(M._del_anio(M.PAGINAS['322', n], anio)) if q in ('casilla', 'signo', 'tanto') and c.isdigit()]
    mias = [n for _, _, renglones in H.APARTADOS for r in renglones for n in r[1:] if n]
    assert len(mias) == len(set(mias)) and set(del_modelo) - set(mias) == {89, 90, 91, 92, 107}  # las de tributar a varias Administraciones
    assert not set(mias) - set(del_modelo) and (H.TOTALES | H.RARAS) <= set(mias)
    dev, ded = ([n for r in H.APARTADOS[i][2] for n in r[1:] if n] for i in (0, 1))
    assert dev + ded == [n for n in del_modelo if n in set(dev + ded)]


def test_cada_importe_en_su_casilla_y_de_que_facturas_sale(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    V.ajustar(cfg, SOC, MES, 66, '10', 'Saldo de antes')
    f = H.ficha(cfg, cons, SOC, MES)
    assert [(a['titulo'], a['pagina']) for a in f['hoja']] == [('IVA devengado', 1), ('IVA deducible', 1), ('Resultado', 2), ('Información adicional', 2)]
    assert {n: celda(f['hoja'], n)['calculado'] for n in CASILLAS if n not in (68, 70)} == {n: v for n, v in CASILLAS.items() if n not in (68, 70)}
    assert (celda(f['hoja'], 68)['calculado'], celda(f['hoja'], 12)['calculado'], celda(f['hoja'], 150)['presentado']) == (D('-93.4'), None, None)
    r = renglon(f['hoja'], 45)
    assert (r['texto'], r['facturas'], r['ajustes'], r['total'], r['rara']) == ('Operaciones interiores corrientes', 5, [], False, False)
    assert renglon(f['hoja'], 66)['ajustes'] == ['Saldo de antes'] and renglon(f['hoja'], 38)['total'] and renglon(f['hoja'], 165)['rara']
    assert (f['modelo']['numero'], f['modelo']['dominante'], f['modelo']['resultado'], f['modelo']['presentado'], f['visto'], f['comparacion']) == ('IVA0123/26', True, D('-93.4'), None, None, None)
    fs = V.facturas_de(cfg, cons, SOC, MES, r['claves'] + renglon(f['hoja'], 53)['claves'])
    assert len(fs) == 6 and len(V.facturas_de(cfg, cons, SOC, MES, r['claves'][0])) == 5 and V.facturas_de(cfg, cons, SOC, MES, []) == []


def test_lo_presentado_al_lado_de_lo_calculado(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    # el 21 % en otra fila, que no es una diferencia, y 100 € de más deducidos, que sí
    otra = {k: v for k, v in con_iva(CASILLAS, D(100)).items() if k not in (150, 151, 152)}
    P.anadir(cfg, [pdf322(tmp_path, casillas={**otra, 12: D(4000), 13: D(21), 14: D(840)})])
    f = H.ficha(cfg, cons, SOC, MES)
    h = f['hoja']
    assert {c['n'] for a in h for r in a['renglones'] for c in r['celdas'].values() if c['otro_c'] is not None} == {46, 62, 63, 65, 68, 70}
    c = celda(h, 46)
    assert (c['calculado'], c['presentado'], c['otro_c'], c['otro_p']) == (D('2675.2'), D('2775.2'), D('2775.2'), D('2675.2'))
    assert (celda(h, 150)['calculado'], celda(h, 150)['presentado'], celda(h, 12)['presentado']) == (4000, None, 4000)
    assert (f['modelo']['resultado'], f['modelo']['presentado'], f['visto']['justificante'], f['comparacion']['diferencia']) == (D('-83.4'), D('-183.4'), '3220000000001', -100)


def test_un_tipo_de_iva_que_solo_esta_en_un_lado():
    a = {150: D(100), 151: D(21), 152: D(21), 12: D(50), 13: D(4), 14: D(2), 38: D(23)}
    b = {12: D(100), 13: D(21), 14: D(21), 38: D(21)}  # el 21 %, en otra fila; y las del 4 %, sin declarar
    h = H.hoja(a, b)
    # junto a lo calculado, las del 4 % dicen que se presentaron 0 €. Junto a lo presentado, su fila la ocupa el 21 %: lo dice el total
    assert (celda(h, 12)['otro_c'], celda(h, 14)['otro_c'], celda(h, 150)['otro_c'], celda(h, 12)['otro_p'], celda(h, 38)['otro_p']) == (0, 0, None, None, 23)
    h = H.hoja(a, {150: D(100), 151: D(21), 152: D(21), 38: D(21)})  # y si está libre, ahí
    assert (celda(h, 12)['otro_p'], celda(h, 14)['otro_p'], celda(h, 12)['otro_c'], celda(h, 13)['otro_p']) == (50, 2, 0, None)
    h = H.hoja({38: D(0)}, {33: D(100), 34: D('5.2'), 35: D('5.2')})
    assert (celda(h, 33)['otro_c'], celda(h, 35)['otro_c'], celda(h, 33)['otro_p']) == (100, D('5.2'), 0)


def test_en_una_complementaria_la_70_es_solo_lo_que_faltaba():
    a = {68: D(100), 70: D(100)}
    assert celda(H.hoja(a, {68: D(100), 69: D(80), 70: D(20)}), 70)['otro_p'] is None
    assert celda(H.hoja(a, {68: D(80), 70: D(80)}), 70)['otro_p'] == 100


def test_en_diciembre_lleva_las_operaciones_del_anio(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    P.poner_datos(cfg, {'numero': 'IVA0123/26', 'actividad': {SOC: ['A03', '7221']}})
    f = H.ficha(cfg, cons, SOC, '2026/12')
    assert f['hoja'][-1]['titulo'] == 'Operaciones del año' and celda(f['hoja'], 80)['calculado'] == 4200 and celda(f['hoja'], 88)['calculado'] == 7200
    assert f['modelo']['actividad'] == ['A03', '7221']


def test_quien_presenta_el_303_sigue_con_sus_conceptos(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch)
    f = H.ficha(cfg, cons, SOC, MES)
    assert not f['grupo'] and 'hoja' not in f and f['tablas']['dev']


def test_la_ventana_la_pide(tmp_path, monkeypatch):
    cfg, _ = grupo(tmp_path, monkeypatch)
    v = A.Api()
    f = v.iva_sociedad(SOC, MES)
    json.dumps(f)
    r = renglon(f['hoja'], 45)
    assert f['puede'] and celda(f['hoja'], 150)['calculado'] == 4000.0 and v.iva_facturas(SOC, MES, r['claves'])['n'] == r['facturas'] == 5
    P.poner_justificante(cfg, AGRO['nif'], MES, '3220000000044')  # sin su PDF no hay nada que comparar
    f = v.iva_sociedad(AGRO['nif'], MES)
    assert f['visto']['a_mano'] and f['comparacion'] is None and celda(f['hoja'], 68)['presentado'] is None


# ------------------------------------------------------------------ el 353
def test_el_353_antes_de_presentarlo(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf322(tmp_path)])
    x = H.del_353(cfg, cons, MES)
    assert [(e['nombre'], e['dominante'], e['resultado']['calculado'], (e['participacion'] or {}).get('calculado'), e['justificante']['calculado']) for e in x['entidades']] == [
        ('Arbea Logística, S.L.', True, D('-83.4'), None, '3220000000001'), ('Arbea Agro, S.L.', False, 0, D('75.5'), None)]
    assert [(r['celda']['n'], r['celda']['calculado'], r['celda']['presentado']) for r in x['liquidacion'] if r['celda']['calculado']] == [(1, D('-83.4'), None), (3, D('-83.4'), None), (5, D('-83.4'), None)]
    assert (x['tipo_presentado'], x['complementaria']) == (None, False) and all(r['celda']['otro_c'] is None for r in x['liquidacion'])
    assert [n for _, n in H.LIQUIDACION_353] == [int(c) for _, _, q, c in M.campos(M._del_anio(M.PAGINAS['353', 1], 2027)) if q in ('casilla', 'signo') and c.isdigit()]


def test_el_353_presentado_junto_a_los_322(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    ajena = B.cif('B', '0020001')
    P.anadir(cfg, [pdf322(tmp_path), pdf322(tmp_path, AGRO['nif'], {}), pdf353(tmp_path, {1: 100, 3: 100, 5: 100}, [
        (SOC, 100, None, '3229999999999'), (AGRO['nif'], 0, 90, '3220000000002'), (ajena, 0, 100, '3220000000008')])])
    x = H.del_353(cfg, cons, MES)
    una, otra, la_ajena = x['entidades']
    assert (una['resultado']['otro_p'], una['resultado']['otro_c'], una['justificante']['otro_p'], una['justificante']['presentado']) == (D('-83.4'), 100, '3220000000001', '3229999999999')
    assert (otra['participacion']['presentado'], otra['participacion']['otro_p'], otra['resultado']['otro_p'], otra['justificante']['otro_p']) == (90, D('75.5'), None, None)
    assert (la_ajena['nombre'], la_ajena['del_grupo'], la_ajena['resultado']['calculado']) == (ajena, False, None)
    assert {r['celda']['n']: r['celda']['otro_p'] for r in x['liquidacion'] if r['celda']['otro_p'] is not None} == {1: D('-83.4'), 3: D('-83.4'), 5: D('-83.4')} and x['tipo_presentado'] == 'I'


def test_el_353_con_las_complementarias(tmp_path, monkeypatch):
    """El justificante de antes de corregir un 322 también es suyo, y la [05] de una complementaria no es todo el resultado."""
    cfg, cons = grupo(tmp_path, monkeypatch)
    V.ajustar(cfg, SOC, MES, 46, '-1.000', 'No se deduce')
    c = con_iva(CASILLAS, D(-1000))  # a ingresar 916,60 €
    P.anadir(cfg, [pdf322(tmp_path, casillas={**c, 69: D(5), 70: D('911.6')}, just='3220000000077', anterior='3220000000001'), pdf322(tmp_path, AGRO['nif'], {}),
                   pdf353(tmp_path, {1: D('916.6'), 3: D('916.6'), 4: D('911.6'), 5: 5}, [(SOC, D('916.6'), None, '3220000000001'), (AGRO['nif'], 0, 75.5, '3220000000002')])])
    x = H.del_353(cfg, cons, MES)
    assert x['entidades'][0]['justificante']['otro_p'] is None and all(r['celda']['otro_p'] is None for r in x['liquidacion']) and (x['tipo_presentado'], x['complementaria']) == ('I', True)
