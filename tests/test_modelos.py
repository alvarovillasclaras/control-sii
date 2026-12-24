"""Los ficheros del 322 y del 353: cada campo en el sitio que dice la AEAT, y lo que se escribe es lo que se lee. Datos inventados."""
import json
import os
from decimal import Decimal

import pytest

from conftest import cif
from controlsii import modelos as M

D = Decimal
UNA, OTRA = cif('B', '0010002'), cif('B', '0010006')
# {'322 2026 1': [[posición, largo, tipo, casilla o 0]…]}: los diseños de registro que publica la AEAT, por modelo, año y página
with open(os.path.join(os.path.dirname(__file__), 'datos', 'disenos_aeat.json'), encoding='utf-8') as _f:
    OFICIAL = json.load(_f)
CASILLAS = {150: D(1000), 151: D(21), 152: D(210), 25: D(-100), 26: D(-21), 38: D(189), 45: D('50.55'), 46: D('10.62'), 62: D('10.62'), 63: D('178.38'), 64: D(100), 65: D('178.38'),
            68: D('178.38'), 70: D('178.38'), 71: D('3000.01')}


@pytest.mark.parametrize('clave', sorted(OFICIAL))
def test_cada_campo_esta_donde_dice_la_aeat(clave):
    modelo, anio, n = clave.split()
    mios, suyos = M.campos(M._del_anio(M.PAGINAS[modelo, int(n)], int(anio))), OFICIAL[clave]
    tipos = {'casilla': 'Num', 'signo': 'N', 'tanto': 'Num'}
    assert {int(c): [p, l, tipos[q]] for p, l, q, c in mios if q in tipos and c.isdigit()} == {c: [p, l, t] for p, l, t, c in suyos if c}
    largos = {p: l for p, l, _, _ in suyos}
    assert not [c for p, l, q, c in mios if q == 'dato' and c not in ('marcas', 'entidades') and largos.get(p) != l]
    assert mios[-1][0] + mios[-1][1] - 1 == suyos[-1][0] + suyos[-1][1] - 1 == M._del_anio(M.LARGOS[modelo, int(n)], int(anio))


def _322(mes='2026/11', casillas=CASILLAS, **mas):
    return M.fichero_322(dict({'mes': mes, 'nif': OTRA, 'nombre': 'Compañía Agrícola Arbea, S.L.', 'grupo': 'IVA0123/26', 'dominante': UNA, 'redeme': True, 'casillas': casillas}, **mas))


@pytest.mark.parametrize('mes', ['2026/01', '2026/11', '2027/01', '2031/06'])
def test_lo_que_se_escribe_es_lo_que_se_lee(mes):
    t = _322(mes)
    x = M.leer(t)
    assert (x['modelo'], x['mes'], x['datos']['nif'], x['datos']['nombre'], x['datos']['grupo'], x['datos']['papel'], x['datos']['nif_dominante']) == (
        '322', mes, OTRA, 'COMPAÑIA AGRICOLA ARBEA S L', 'IVA0123/26', 'P', UNA)
    assert {k: v for k, v in x['casillas'].items() if v} == CASILLAS
    # sin régimen avanzado, en el REDEME, sin criterio de caja, y los carburantes, desde febrero
    assert x['datos']['marcas'] == '2120000' if mes.endswith('/01') else x['datos']['marcas'] == '2120002'
    assert len(t) == 2 * len('<T3220AAAAMM0000>') + 1 + len('<AUX></AUX>') + 300 + 1800 + (2300 if mes < '2027' else 2400) and '\n' not in t
    t.encode(M.CODIGO)


def test_los_negativos_los_ceros_y_lo_que_no_cabe():
    t = _322()
    donde = {c: p for p, _, _, c in M.campos(M._del_anio(M.PAGINAS['322', 1], 2026))}
    una = t[t.index('<T32201000>'):]
    assert una[donde['25'] - 1:][:17] == 'N0000000000010000' and una[donde['150'] - 1:][:17] == '00000000000100000' and una[donde['151'] - 1:][:5] == '02100'
    for casillas, dice in [({46: D(-1)}, r'La casilla \[46\] no admite importes negativos, y sale −1,00 €'), ({45: D(10) ** 15}, r'casilla \[45\] no cabe'),
                           ({165: D(10), 166: D(5), 167: D('0.5')}, r'pide a cero la casilla \[165\]')]:
        with pytest.raises(ValueError, match=dice):
            _322(casillas=casillas)
    with pytest.raises(ValueError, match='desde 2026'):
        _322('2025/12')


def test_diciembre_lleva_el_volumen_de_operaciones_del_anio():
    anual = {'actividad': 'A03', 'iae': '6512', 'casillas': {80: D(12000), 93: D(3000), 99: D(500), 88: D(14500)}}
    x = M.leer(_322('2026/12', anual=anual))
    assert x['datos']['marcas'] == '2123112'  # exonerada del 390 y con operaciones
    assert (x['datos']['actividad'], x['datos']['iae'], x['casillas'][80], x['casillas'][88], x['casillas'][99]) == ('A03', '6512', 12000, 14500, 500)
    assert M.leer(_322('2026/12', anual=dict(anual, casillas={88: D(0)})))['datos']['marcas'] == '2123122'
    con_390 = M.leer(_322('2026/12'))
    assert con_390['datos']['marcas'] == '2123202' and 80 not in con_390['casillas']
    assert M.leer(_322('2026/11', anual=anual))['datos'].get('actividad') is None  # solo en diciembre
    assert M.leer(_322('2027/12', anual=anual))['casillas'][88] == 14500


def test_sin_actividad_y_complementaria():
    x = M.leer(_322(casillas={64: D(100)}, sin_actividad=True))
    assert x['datos']['sin_actividad'] == 'X' and x['datos']['complementaria'] == '' and not any(v for k, v in x['casillas'].items() if k != 64)
    x = M.leer(_322(anterior='3220000000009'))
    assert (x['datos']['complementaria'], x['datos']['anterior']) == ('X', '3220000000009')


@pytest.mark.parametrize('texto, sale', [('Arbea & Hijos, S.L.', 'ARBEA HIJOS S L'), ('Piñón Çelik Übersee', 'PIÑON CELIK UBERSEE'), ('', ''), ('A' * 70, 'A' * 60)])
def test_los_nombres_sin_acentos_ni_signos(texto, sale):
    assert M.letras(texto, 60) == sale.ljust(60)


@pytest.mark.parametrize('resultados, pendientes, mas, casillas, tipo', [
    ([100, 50], 0, {}, {1: 150, 2: 0, 8: 0, 9: 0, 3: 150, 5: 150}, 'I'),
    ([100, 50], 40, {}, {1: 150, 2: 40, 8: 40, 9: 0, 3: 110, 5: 110}, 'I'),
    ([100, -80], 40, {}, {1: 20, 2: 40, 8: 20, 9: 20, 3: 0, 5: 0}, 'N'),  # se aplican hasta donde llegan
    ([100, -180], 40, {}, {1: -80, 2: 40, 8: 0, 9: 40, 3: -80, 5: -80}, 'C'),
    ([100, -180], 40, {'devolver': True}, {1: -80, 2: 40, 8: 40, 9: 0, 3: -120, 5: -120}, 'D'),  # al devolver, todo
    ([100, 50], 40, {'devolver': True}, {1: 150, 2: 40, 8: 40, 9: 0, 3: 110, 5: 110}, 'I'),
    ([100, 50], 0, {'carburantes': 30}, {1: 150, 3: 150, 10: 30, 5: 120}, 'I'),
    ([100, 50], 0, {'anterior': 90}, {1: 150, 3: 150, 4: 90, 5: 60}, 'I')])
def test_las_cuentas_del_353(resultados, pendientes, mas, casillas, tipo):
    c, t = M.liquidar_353([D(x) for x in resultados], D(pendientes), **{k: D(v) if k != 'devolver' else v for k, v in mas.items()})
    assert t == tipo and {k: c[k] for k in casillas} == casillas


def _353(entidades, mes='2026/11', **mas):
    c, tipo = M.liquidar_353([e['resultado'] for e in entidades])
    return M.fichero_353(dict({'mes': mes, 'nif': UNA, 'nombre': 'Arbea', 'grupo': 'IVA0123/26', 'redeme': False, 'tipo': tipo, 'casillas': c, 'entidades': entidades}, **mas))


def _sociedades(n):
    return [{'nif': cif('B', '001%04d' % i), 'resultado': D(10 - i), 'participacion': None if not i else D('75.5'), 'justificante': '322%010d' % i} for i in range(n)]


@pytest.mark.parametrize('mes', ['2026/11', '2027/02'])
def test_el_353_lleva_cada_sociedad(mes):
    x = M.leer(_353(_sociedades(3), mes))
    assert [(e['nif'], e['resultado'], e['participacion'], e['justificante']) for e in x['entidades']] == [
        (cif('B', '0010000'), 10, 0, '3220000000000'), (cif('B', '0010001'), 9, D('75.5'), '3220000000001'), (cif('B', '0010002'), 8, D('75.5'), '3220000000002')]
    assert (x['datos']['tipo'], x['datos']['marcas'], x['casillas'][1], x['casillas'][5]) == ('I', '22', 27, 27)
    assert len(M.leer(_353(_sociedades(21), mes))['entidades']) == 21
    with pytest.raises(ValueError, match='caben 21 sociedades y el grupo tiene 22'):
        _353(_sociedades(22), mes)


def test_el_fichero_se_comprueba_nada_mas_hacerlo(monkeypatch):
    bueno = M.leer(_322())
    monkeypatch.setattr(M, 'leer', lambda t: dict(bueno, casillas={**bueno['casillas'], 68: D(1)}))
    with pytest.raises(ValueError, match=r'no ha salido como se había calculado en la casilla \[68\]'):
        _322()


def test_lo_que_no_es_un_fichero_de_estos():
    t = _322()
    for malo in ('', 'hola', t[:-5], t.replace('<T32201000>', '<T32201001>'), t.replace('</T32202000>', '  </T32202000>'), t.replace('IVA0123/26P', 'IVA0123/26P ')):
        with pytest.raises(ValueError):
            M.leer(malo)


def test_los_numeros_de_grupo_que_admite_la_aeat():
    assert all(M.GRUPO.fullmatch(x) for x in ('IVA0006/20', '0006/20BVA', '0006/20AVA', '0006/20GVA', '3100006'))
    assert not any(M.GRUPO.fullmatch(x) for x in ('IVA6/20', '0006/20', '0006/20CVA', '3200006', ''))
