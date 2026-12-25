"""Los ficheros del 322, del 353 y del 303: cada campo en el sitio que dice la AEAT, y lo que se escribe es lo que se lee. Datos inventados."""
import json
import os
from decimal import Decimal

import pytest

from conftest import cif, cuenta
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
    n = int(n) if n.isdigit() else n
    mios, suyos = M.campos(M._del_anio(M.PAGINAS[modelo, n], int(anio))), OFICIAL[clave]
    tipos = {'casilla': 'Num', 'signo': 'N', 'tanto': 'Num'}
    assert {int(c): [p, l, tipos[q]] for p, l, q, c in mios if q in tipos and c.isdigit()} == {c: [p, l, t] for p, l, t, c in suyos if c}
    largos = {p: l for p, l, _, _ in suyos}
    assert not [c for p, l, q, c in mios if q == 'dato' and c not in ('marcas', 'otras', 'entidades') and largos.get(p) != l]
    assert mios[-1][0] + mios[-1][1] - 1 == suyos[-1][0] + suyos[-1][1] - 1 == M._del_anio(M.LARGOS[modelo, n], int(anio))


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


def test_un_353_a_devolver_lleva_la_cuenta():
    a_favor = [dict(_sociedades(1)[0], resultado=D(-50))]
    with pytest.raises(ValueError, match=r'Falta la cuenta \(IBAN\) para la devolución. Escríbela en los datos del grupo'):
        _353(a_favor, tipo='D')
    paginas = lambda t: [t[i:i + 11] for i in range(len(t)) if t.startswith('<T353', i)][1:]  # noqa: E731
    con, sin = _353(a_favor, tipo='D', cuenta=cuenta()), _353(a_favor, cuenta=cuenta())
    assert M.leer(con)['datos']['iban'] == cuenta() and paginas(con) == ['<T35301000>', '<T35302000>'] and len(con) == len(sin) + 400
    assert 'iban' not in M.leer(sin)['datos'] and paginas(sin) == ['<T35301000>'] and cuenta() not in sin  # a compensar no se manda


def test_el_fichero_se_comprueba_nada_mas_hacerlo(monkeypatch):
    bueno, leer = M.leer(_322()), M.leer
    monkeypatch.setattr(M, 'leer', lambda t: dict(bueno, casillas={**bueno['casillas'], 68: D(1)}))
    with pytest.raises(ValueError, match=r'no ha salido como se había calculado en la casilla \[68\]'):
        _322()
    monkeypatch.setattr(M, 'leer', lambda t: leer(t.replace(cuenta(), cuenta(2))))
    with pytest.raises(ValueError, match='no ha salido como se había calculado en la cuenta'):
        _303(casillas={46: D(-80)}, saldo=(0, True), cuenta=cuenta())


def test_lo_que_no_es_un_fichero_de_estos():
    t = _322()
    for malo in ('', 'hola', t[:-5], t.replace('<T32201000>', '<T32201001>'), t.replace('</T32202000>', '  </T32202000>'), t.replace('IVA0123/26P', 'IVA0123/26P ')):
        with pytest.raises(ValueError):
            M.leer(malo)


# ------------------------------------------------------------------ el 303
C303 = {7: D(1000), 8: D(21), 9: D(210), 14: D(-100), 15: D(-21), 27: D(189), 28: D('50.55'), 29: D('10.62'), 45: D('10.62'), 46: D('178.38'), 59: D('3000.01')}
TIPOS = {2: 4, 5: 10, 8: 21, 20: D('1.4'), 23: D('5.2'), 157: D('1.75'), 169: D('0.5')}  # van escritos aunque su fila no lleve nada


def _303(mes='2027/01', casillas=C303, saldo=(0,), **mas):
    c, tipo = M.liquidar_303(casillas, *saldo)
    return M.fichero_303(dict({'mes': mes, 'nif': OTRA, 'nombre': 'Compañía Agrícola Arbea, S.L.', 'redeme': False, 'tipo': tipo, 'casillas': c}, **mas))


@pytest.mark.parametrize('mes', ['2026/01', '2026/11', '2027/01', '2031/06'])
def test_el_303_que_se_escribe_es_el_que_se_lee(mes):
    t = _303(mes, saldo=(D(100),))
    x = M.leer(t)
    assert (x['modelo'], x['mes'], x['datos']['nif'], x['datos']['nombre'], x['datos']['tipo']) == ('303', mes, OTRA, 'COMPAÑIA AGRICOLA ARBEA S L', 'I')
    assert {k: v for k, v in x['casillas'].items() if v} == {**TIPOS, **C303, 64: D('178.38'), 65: 100, 66: D('178.38'), 110: 100, 78: 100, 69: D('78.38'), 71: D('78.38')}
    # ni foral ni simplificado, ni conjunta, ni criterio de caja, ni cambios en la prorrata especial, ni concurso; ni el SII porque quiere (la AEAT no lo admite
    # en un 303 mensual), ni es diciembre
    assert x['datos']['marcas'] == '223222222' and x['datos']['otras'] == ('2000' if mes == '2026/01' else '2002')  # los carburantes, desde febrero de 2026
    assert len(t) == 2 * len('<T3030AAAAMM0000>') + 1 + len('<AUX></AUX>') + 300 + 1581 + 1017 + 823 and '\n' not in t
    assert [t[i:i + 11] for i in range(len(t)) if t.startswith('<T303', i)][1:] == ['<T30301000>', '<T30303000>', '<T303DID00>']


def test_las_marcas_del_303():
    datos = lambda **mas: M.leer(_303(**mas))['datos']  # noqa: E731
    assert datos(redeme=True)['marcas'] == '213222222'
    assert datos(casillas={**C303, 74: D(50), 75: D('10.5')})['marcas'] == '223221222'  # ha comprado a quien tiene el criterio de caja
    assert datos(casillas={**C303, 112: D(5)})['otras'] == '2001'
    x = M.leer(_303(casillas={46: D(0)}, sin_actividad=True))
    assert (x['datos']['tipo'], x['datos']['sin_actividad'], x['datos']['rectificativa'], x['datos']['motivo']) == ('N', 'X', '', '')
    assert {k: v for k, v in x['casillas'].items() if v} == {**TIPOS, 65: 100}


def test_diciembre_del_303_lleva_las_operaciones_del_anio():
    anual = {'actividad': 'A03', 'iae': '6512', 'casillas': {80: D(12000), 94: D(3000), 99: D(500), 88: D(14500)}}
    x = M.leer(_303('2027/12', anual=anual))
    assert (x['datos']['otras'], x['datos']['actividad'], x['datos']['iae'], x['casillas'][88], x['casillas'][94]) == ('2112', 'A03', '6512', 14500, 3000)
    assert M.leer(_303('2026/12', anual=dict(anual, casillas={88: D(0)})))['datos']['otras'] == '2122'
    assert 80 not in M.leer(_303('2027/11', anual=anual))['casillas']  # solo en diciembre


def test_lo_que_no_admite_el_303():
    for mas, dice in [({'casillas': {**C303, 153: D(10), 154: D(5), 155: D('0.5')}}, r'pide a cero la casilla \[153\]'), ({'casillas': {**C303, 29: D(-1)}}, r'La casilla \[29\] no admite importes negativos'),
                      ({'mes': '2025/12'}, 'desde 2026'), ({'casillas': {**C303, 112: D(300)}, 'saldo': (D(500),)}, 'no admite un resultado a compensar')]:
        with pytest.raises(ValueError, match=dice):
            _303(**mas)


@pytest.mark.parametrize('sale, pendientes, mas, casillas, tipo', [
    (100, 0, {}, {64: 100, 65: 100, 66: 100, 78: 0, 87: 0, 69: 100, 71: 100, 111: 0}, 'I'),
    (100, 40, {}, {110: 40, 78: 40, 87: 0, 69: 60, 71: 60}, 'I'),
    (1000, 1200, {}, {110: 1200, 78: 1000, 87: 200, 69: 0, 71: 0}, 'N'),  # el ejemplo de las instrucciones de la AEAT
    (-80, 40, {}, {78: 0, 87: 40, 69: -80, 71: -80}, 'C'),
    (-80, 40, {'devolver': True}, {78: 40, 87: 0, 69: -120, 71: -120}, 'D'),  # al devolver, todo
    (30, 40, {'devolver': True}, {78: 40, 87: 0, 69: -10, 71: -10}, 'D'),
    (100, 40, {'devolver': True}, {78: 40, 69: 60, 71: 60}, 'I'),
    (0, 0, {'devolver': True}, {71: 0}, 'N'),
    # las rectificativas: si sube, lo que falta; si baja, la [111] es lo que se pagó de más
    (150, 0, {'anterior': 90}, {69: 150, 70: 90, 71: 60, 111: 0}, 'I'),
    (90, 0, {'anterior': 90}, {69: 90, 70: 90, 71: 0, 111: 0}, 'N'),
    (D('237.5'), 0, {'anterior': D('262.5')}, {69: D('237.5'), 70: D('262.5'), 71: -25, 111: 25}, 'N'),  # el ejemplo de la AEAT
    (-50, 0, {'anterior': 100}, {69: -50, 70: 100, 71: -150, 111: 100}, 'C'),  # y los 50 €, a compensar
    (-50, 0, {'anterior': 100, 'devolver': True}, {71: -150, 111: 100}, 'D')])
def test_las_cuentas_del_303(sale, pendientes, mas, casillas, tipo):
    c, t = M.liquidar_303({46: D(sale)}, D(pendientes), **mas)
    assert t == tipo and {k: c[k] for k in casillas} == casillas


def test_una_rectificativa_del_303():
    c, tipo = M.liquidar_303(C303, 0, False, D(200))
    d = {'mes': '2027/01', 'nif': OTRA, 'nombre': 'Arbea', 'tipo': tipo, 'casillas': c, 'anterior': '3030000000009'}
    x = M.leer(M.fichero_303(dict(d, cuenta=cuenta())))
    assert [x['datos'][k] for k in ('rectificativa', 'anterior', 'motivo', 'tipo', 'iban', 'sepa')] == ['X', '3030000000009', 'X', 'N', cuenta(), '1']
    assert [x['casillas'][n] for n in (69, 70, 71, 111)] == [D('178.38'), 200, D('-21.62'), D('21.62')]
    with pytest.raises(ValueError, match='Falta la cuenta'):  # no se pide la devolución, pero la AEAT tiene que devolver 21,62 €
        M.fichero_303(d)


@pytest.mark.parametrize('mes', ['2026/11', '2027/02'])
def test_la_cuenta_solo_va_si_la_aeat_tiene_que_devolver_algo(mes):
    a_favor = {'mes': mes, 'casillas': {46: D(-80)}}
    with pytest.raises(ValueError, match=r'Falta la cuenta \(IBAN\) para la devolución. Escríbela en los datos de la sociedad'):
        _303(**a_favor, saldo=(0, True))
    t = _303(**a_favor, saldo=(0, True), cuenta=cuenta())
    did = t[t.index('<T303DID00>'):]
    assert did[22:56] == cuenta().ljust(34) and did[193] == '1' and not (did[11:22] + did[56:193]).strip()  # y no dice nada más del banco
    for saldo in ((0, False), (D(40),)):
        x = M.leer(_303(**a_favor, saldo=saldo, cuenta=cuenta()))
        assert (x['datos']['tipo'], x['datos']['iban'], x['datos']['sepa']) == ('C', '', '0')


def test_un_fichero_con_una_pagina_que_no_es_suya():
    for mal in (_303().replace('<T30303000>', '<T30302000>'), _303().replace('<T303DID00>', '<T303XXX00>')):
        with pytest.raises(ValueError, match='una página que no es de este modelo'):
            M.leer(mal)


def test_los_numeros_de_grupo_que_admite_la_aeat():
    assert all(M.GRUPO.fullmatch(x) for x in ('IVA0006/20', '0006/20BVA', '0006/20AVA', '0006/20GVA', '3100006'))
    assert not any(M.GRUPO.fullmatch(x) for x in ('IVA6/20', '0006/20', '0006/20CVA', '3200006', ''))
