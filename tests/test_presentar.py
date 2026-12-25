"""Los ficheros del 322 y del 353 de un grupo, los PDF de lo presentado y si es lo que se había calculado. Datos inventados: el mismo libro que
test_iva.py, y una sociedad más, sin facturas."""
import json
import os
from decimal import Decimal

import pytest

import libros_erp as B
import pdf_aeat as Q
from conftest import cuenta
from controlsii import equipo as E
from controlsii import extraer as X
from controlsii import indice as I
from controlsii import iva as V
from controlsii import modelos as M
from controlsii import presentar as P
from controlsii.ventana import api as A
from test_iva import CASILLAS, MES, SOC, confirmar_todo, montar

D = Decimal
AGRO = {'nif': B.cif('B', '0010006'), 'nombre': 'Arbea Agro, S.L.', 'carpeta': '03. AGRO'}
DOS = [SOC, AGRO['nif']]
FICHEROS = ['322 2026-11 - Arbea Agro, S.L.322', '322 2026-11 - Arbea Logística, S.L.322']


def grupo(tmp_path, monkeypatch, numero='IVA0123/26'):
    cfg, cons = montar(tmp_path, monkeypatch, sociedades=[dict(B.SOC), dict(AGRO)])
    V.poner_grupo(cfg, DOS, SOC)
    confirmar_todo(cfg, cons)
    if numero:
        P.poner_datos(cfg, {'numero': numero, 'redeme': True, 'participacion': {AGRO['nif']: '75,5'}})
    return cfg, cons


def pdf322(tmp_path, nif=SOC, casillas=CASILLAS, mes=MES, just=None, **mas):
    just = just or '32200000000%02d' % (DOS.index(nif) + 1)
    return Q.modelo_322(str(tmp_path / ('%s %s.pdf' % (just, mes[5:]))), mes, nif, 'ARBEA', casillas, dominante=SOC, justificante=just, **mas)


def pdf353(tmp_path, casillas, entidades, mes=MES, **mas):
    return Q.modelo_353(str(tmp_path / ('353 %s.pdf' % mes[5:])), mes, SOC, 'ARBEA', casillas, entidades, **mas)


def fichero(cfg, nombre, mes='2026-11'):
    with open(os.path.join(cfg['rutas']['informes'], 'IVA de ' + mes, P.CARPETA, nombre), encoding=M.CODIGO, newline='') as f:
        return M.leer(f.read())


def de(pantalla, nif=SOC):
    return next(s for s in pantalla['sociedades'] if s['nif'] == nif)


# ------------------------------------------------------------------ de principio a fin
def test_del_libro_al_353(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch, numero='')
    p = P.pantalla(cfg, cons, MES)
    assert [(s['nif'], s['dominante'], s['fichero'], s['motivo']) for s in p['sociedades']] == [(n, n == SOC, 'no', 'Falta el número del grupo.') for n in DOS]
    with pytest.raises(ValueError, match='Falta el número del grupo'):
        P.generar_322(cfg, cons, MES)
    P.poner_datos(cfg, {'numero': ' iva0123/26 ', 'redeme': True, 'participacion': {AGRO['nif']: '75,5'}})
    assert [s['fichero'] for s in P.pantalla(cfg, cons, MES)['sociedades']] == ['falta', 'falta']
    r = P.generar_322(cfg, cons, MES)
    assert (r['hechos'], r['por_revisar'], r['mal']) == (2, ['Arbea Logística, S.L.'], []) and sorted(os.listdir(r['carpeta'])) == FICHEROS
    x = fichero(cfg, FICHEROS[1])
    assert {k: v for k, v in x['casillas'].items() if v} == CASILLAS and x['datos']['papel'] == 'D' and x['datos']['marcas'] == '2120002'
    assert fichero(cfg, FICHEROS[0])['datos']['sin_actividad'] == 'X'
    p = P.pantalla(cfg, cons, MES)
    assert [s['fichero'] for s in p['sociedades']] == ['hecho', 'hecho'] and p['agregado']['fichero'] == 'no'
    assert p['agregado']['motivo'] == 'Falta el justificante del 322 de 2 sociedades.' and p['agregado']['casillas']['5'] == D('-83.4')

    # presentados: los PDF traen el justificante, y lo declarado es lo calculado
    r = P.anadir(cfg, [pdf322(tmp_path), pdf322(tmp_path, AGRO['nif'], {}, sin_actividad=True)])
    assert r == {'leidos': [{'modelo': '322', 'nif': n, 'mes': MES} for n in DOS], 'mal': []}
    p = P.pantalla(cfg, cons, MES)
    assert [(s['fichero'], s['comparacion'], s['complementaria']) for s in p['sociedades']] == [('presentado', {'diferencia': 0, 'centimos': False, 'casillas': []}, None)] * 2
    assert de(p)['presentado'] == {'justificante': '3220000000001', 'cuando': '22/12/2026', 'a_mano': False, 'complementaria': False}
    with pytest.raises(ValueError, match='están ya presentados'):
        P.generar_322(cfg, cons, MES)

    assert p['agregado']['fichero'] == 'falta' and P.generar_353(cfg, cons, MES)['carpeta'].endswith(P.CARPETA)
    x = fichero(cfg, '353 2026-11 - Arbea Logística, S.L.353')
    assert (x['datos']['tipo'], x['datos']['marcas'], x['casillas'][1], x['casillas'][5]) == ('C', '21', D('-83.4'), D('-83.4'))
    assert [(e['nif'], e['resultado'], e['participacion'], e['justificante']) for e in x['entidades']] == [(SOC, D('-83.4'), 0, '3220000000001'), (AGRO['nif'], 0, D('75.5'), '3220000000002')]
    P.anadir(cfg, [pdf353(tmp_path, {1: D('-83.4'), 3: D('-83.4'), 5: D('-83.4'), 6: D('83.4')}, [(SOC, D('-83.4'), None, '3220000000001'), (AGRO['nif'], 0, 75.5, '3220000000002')])])
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert (a['repaso'], a['centimos']) == ([], '') and a['fichero'] == 'presentado' and a['declarado'] == D('-83.4') and a['presentado']['justificante'] == '3530000000001'
    assert (a['falta'], a['complementaria']) == (0, None)
    with pytest.raises(ValueError, match='ya está presentado'):
        P.generar_353(cfg, cons, MES)
    # lo que quedó a compensar pasa solo al mes siguiente, que tampoco sale a ingresar
    a = P.pantalla(cfg, cons, '2026/12')['agregado']
    assert (a['pendientes'], a['origen'], a['casillas']['1'], a['casillas']['8'], a['casillas']['9']) == (D('83.4'), 'Del 353 de noviembre de 2026', D('-16.8'), 0, D('83.4'))
    P.anadir(cfg, [pdf353(tmp_path, {1: 10, 3: 10, 5: 10}, [(SOC, 10, None, '3220000000001')], justificante='3530000000009', cuando='24-12-2026 a las 09:00:00')])
    assert P.Mes(cfg, cons, '2026/12').pendientes() == (0, 'El 353 de noviembre de 2026 no dejó ninguna')


def test_si_cambia_algo_el_fichero_ya_no_vale(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    P.generar_322(cfg, cons, MES)
    V.ajustar(cfg, SOC, MES, 66, '10', 'Saldo')
    assert [s['fichero'] for s in P.pantalla(cfg, cons, MES)['sociedades']] == ['viejo', 'hecho']
    # y si ya no se puede hacer, el de antes se quita: importarlo sería un error
    V.ajustar(cfg, SOC, MES, 46, '-90.000', 'Un error al escribir')
    r = P.generar_322(cfg, cons, MES)
    assert r['hechos'] == 1 and r['mal'][0]['nombre'] == 'Arbea Logística, S.L.' and 'no admite importes negativos' in r['mal'][0]['motivo'] and os.listdir(r['carpeta']) == FICHEROS[:1]


# ------------------------------------------------------------------ lo que piden los ficheros
def test_lo_que_ya_dicen_los_pdf_no_hay_que_escribirlo(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch, numero='')
    agro = AGRO['nif']
    P.anadir(cfg, [pdf322(tmp_path, mes='2026/10', cuando='18-11-2026 a las 09:00:00'), pdf322(tmp_path, agro, {}, '2025/12', cuando='20-01-2026 a las 09:00:00', grupo='IVA0009/20', actividad=('A03', '6512')),
                   pdf353(tmp_path, {}, [(SOC, 0, None, '3220000000001'), (agro, 0, 90, '3220000000002')], '2026/10')])
    datos = P.pantalla(cfg, cons, MES)['datos']
    assert datos == {'numero': 'IVA0123/26', 'redeme': True, 'cuenta': '', 'participacion': {agro: 90}, 'actividad': {agro: ['A03', '6512']}}
    assert V.guardado(cfg)['presentacion'] == {} and de(P.pantalla(cfg, cons, MES))['fichero'] == 'falta'
    # guardar sin cambiar nada no deja nada escrito a mano: si el próximo PDF dice otra cosa, vale lo último
    P.poner_datos(cfg, dict(datos, participacion={agro: '90'}))
    assert V.guardado(cfg)['presentacion'] == {}
    P.anadir(cfg, [pdf353(tmp_path, {}, [(SOC, 0, None, '3220000000001'), (agro, 0, 80, '3220000000002')], MES)])
    assert P.pantalla(cfg, cons, MES)['datos']['participacion'] == {agro: 80}
    # y lo que se escribe, manda
    P.poner_datos(cfg, dict(datos, redeme=False, participacion={agro: '70'}, actividad={agro: ['A01', '861.2']}))
    assert V.guardado(cfg)['presentacion'] == {'redeme': False, 'participacion': {agro: 70}, 'actividad': {agro: ['A01', '8612']}}
    assert P.pantalla(cfg, cons, MES)['datos'] == {'numero': 'IVA0123/26', 'redeme': False, 'cuenta': '', 'participacion': {agro: 70}, 'actividad': {agro: ['A01', '8612']}}


@pytest.mark.parametrize('datos, dice', [
    ({'numero': ''}, 'El número del grupo'), ({'numero': 'IVA1/26'}, 'El número del grupo'), ({'participacion': {AGRO['nif']: '101'}}, 'participación en Arbea Agro'),
    ({'participacion': {AGRO['nif']: 'hola'}}, 'participación en Arbea Agro'), ({'actividad': {SOC: ['X', '1']}}, 'actividad de Arbea Logística'), ({'actividad': {SOC: ['A03', '65123']}}, 'epígrafe')])
def test_los_datos_que_no_valen(datos, dice, tmp_path, monkeypatch):
    cfg, _ = grupo(tmp_path, monkeypatch)
    antes = V.guardado(cfg)
    with pytest.raises(ValueError, match=dice):
        P.poner_datos(cfg, dict({'numero': 'IVA0123/26'}, **datos))
    assert V.guardado(cfg) == antes


def test_sin_grupo_no_hay_ficheros(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match='El 322 y el 353 son de los grupos de IVA'):
        P.pantalla(cfg, cons, MES)


def test_no_se_hace_un_fichero_a_medias(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    # el SII tiene facturas de una sociedad y el libro no: falta su libro, no es que no tenga actividad
    del_sii = I.sumas_del_mes(cons, MES)
    una = {'facturas': 2, 'base': 100.0, 'cuota': 21.0, 'deducible': 0.0, 'devengado': 21.0}
    monkeypatch.setattr(I, 'sumas_del_mes', lambda dir_cons, mes: dict(del_sii, **{AGRO['nif']: {'emitidas': una}}))
    r = P.generar_322(cfg, cons, MES)
    assert r['hechos'] == 1 and r['mal'] == [{'nombre': 'Arbea Agro, S.L.', 'motivo': 'En tu libro no hay ninguna factura suya de este mes, y en el SII sí.'}]
    for hacer in (P.generar_322, P.generar_353):  # un mes que no está en los libros nunca se cambia por otro
        with pytest.raises(ValueError, match='ya no hay nada de ese mes'):
            hacer(cfg, cons, '2026/03')
    # una sociedad del grupo que se ha quitado de Control SII: el 353 saldría sin ella
    with pytest.raises(ValueError, match=AGRO['nif'] + ', que ya no está entre tus sociedades'):
        P.pantalla(dict(cfg, sociedades=[dict(B.SOC)]), cons, MES)


def test_diciembre_suma_el_anio(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    p = P.pantalla(cfg, cons, '2026/12')
    assert p['diciembre'] and p['sin_libro'][:2] == ['enero de 2026', 'febrero de 2026'] and len(p['sin_libro']) == 10
    assert {s['motivo'] for s in p['sociedades']} == {'En diciembre hacen falta su actividad y su epígrafe del IAE.'}
    P.poner_datos(cfg, {'numero': 'IVA0123/26', 'actividad': {SOC: ['A03', '7221'], AGRO['nif']: ['B01', '']}})  # a la agricultura no le hace falta epígrafe
    V.ajustar(cfg, SOC, '2026/12', 99, '500', 'Venta de una furgoneta')
    V.ajustar(cfg, SOC, '2026/12', 80, '1.000', 'Lo de enero, que no está en el libro')
    P.generar_322(cfg, cons, '2026/12')
    x = fichero(cfg, '322 2026-12 - Arbea Logística, S.L.322', '2026-12')
    c = x['casillas']
    assert (x['datos']['marcas'], x['datos']['actividad'], x['datos']['iae']) == ('2223112', 'A03', '7221')
    # noviembre (4.000 + 300 − 200 del abono), diciembre (100) y lo de enero; la entrega a la UE; y sin la furgoneta
    assert (c[80], c[93], c[99], c[88], c[150], c[68]) == (5200, 3000, 500, 7700, 100, D('-16.8'))
    assert fichero(cfg, '322 2026-12 - Arbea Agro, S.L.322', '2026-12')['datos']['marcas'] == '2223122'
    # y al presentarlo se comparan también las del año
    P.anadir(cfg, [pdf322(tmp_path, SOC, {**{k: v for k, v in c.items() if k != 99}, 88: 8200}, '2026/12')])
    s = de(P.pantalla(cfg, cons, '2026/12'))
    assert s['comparacion'] == {'diferencia': 0, 'centimos': False, 'casillas': [{'texto': 'Ventas de bienes de inversión, en el año', 'casilla': 99, 'calculado': 500, 'presentado': 0}]}
    assert s['complementaria'] == {'fichero': 'falta', 'motivo': ''}
    P.generar_complementaria(cfg, cons, '322', SOC, '2026/12')
    x = fichero(cfg, '322 2026-12 - Arbea Logística, S.L - complementaria.322', '2026-12')
    assert (x['datos']['anterior'], x['casillas'][99], x['casillas'][88], x['casillas'][69], x['casillas'][70]) == ('3220000000001', 500, 7700, 0, D('-16.8'))
    with pytest.raises(ValueError, match='Elige la casilla'):
        V.ajustar(cfg, SOC, MES, 99, '500', 'Solo en diciembre')


# ------------------------------------------------------------------ lo presentado
def test_en_que_fila_va_cada_tipo_no_importa():
    """El 322 deja escribir el tipo al lado: quien lo rellena de arriba abajo no ha declarado otra cosa."""
    a = {150: D(1000), 151: D(21), 152: D(210), 12: D(100), 13: D(4), 14: D(4), 68: D(214), 33: D(10), 34: D('5.2'), 35: D('0.52')}
    b = {12: D(1000), 13: D(21), 14: D(210), 15: D(60), 16: D(4), 17: D('2.40'), 18: D(40), 19: D(4), 20: D('1.60'), 68: D(214), 27: D(10), 28: D('5.2'), 29: D('0.52'), 64: D(100)}
    assert P.comparar(a, b) == {'diferencia': 0, 'centimos': False, 'casillas': []}
    x = P.comparar(a, {**b, 17: D(3), 68: D('214.60'), 70: D('214.60')})
    assert x == {'diferencia': D('0.60'), 'centimos': True, 'casillas': [{'texto': 'Ventas al 4 %, cuota', 'casilla': None, 'calculado': 4, 'presentado': D('4.60')}]}


def test_que_se_presento_distinto():
    a = {45: D(100), 46: D(21), 62: D(21), 63: D(-21), 65: D(-21), 68: D(-21), 70: D(-21), 72: D(50)}
    assert P.comparar(a, {**a, 72: D(0)})['casillas'] == [{'texto': 'Exportaciones y operaciones asimiladas', 'casilla': 72, 'calculado': 50, 'presentado': 0}]
    x = P.comparar(a, {**a, 45: D(0), 46: D(0), 62: D(0), 63: D(0), 65: D(0), 68: D(0), 70: D(0)})
    assert x['diferencia'] == 21 and [c['casilla'] for c in x['casillas']] == [45, 46]  # las sumas, no: cambian por ellas
    assert [c['casilla'] for c in P.comparar(a, {**a, 63: D(-20)})['casillas']] == [63]  # salvo que solo cambien ellas
    assert P.comparar(a, {**a, 69: D(-30), 70: D(9)})['casillas'] == []  # y lo que ya se había declarado cambia de una complementaria a otra
    for m in ('322', '303'):
        assert set(P.TEXTOS[m]) >= {c for k, x in V.CASILLAS[m].items() if k not in ('recargo_otros', 'final', 'siempre') for c in ([x] if isinstance(x, int) else x if isinstance(x, tuple) else ()) if c}


def test_de_dos_presentaciones_vale_la_ultima(tmp_path, monkeypatch):
    """Y el 353 lleva el justificante que había cuando se presentó, que puede ser el de la primera."""
    cfg, cons = grupo(tmp_path, monkeypatch)
    primera = pdf322(tmp_path, casillas={**CASILLAS, 72: D(1)})
    segunda = pdf322(tmp_path, just='3220000000077', anterior='3220000000001', cuando='15-01-2027 a las 09:00:00')
    P.anadir(cfg, [segunda, pdf322(tmp_path, AGRO['nif'], {}), pdf353(tmp_path, {1: D('-83.4'), 3: D('-83.4'), 5: D('-83.4')}, [
        (SOC, D('-83.4'), None, '3220000000001'), (AGRO['nif'], 0, 75.5, '3220000000002')])])
    for otra_vez in ([], [primera], [segunda, primera]):
        P.anadir(cfg, otra_vez)
        p = P.pantalla(cfg, cons, MES)
        assert de(p)['presentado'] == {'justificante': '3220000000077', 'cuando': '15/01/2027', 'a_mano': False, 'complementaria': True}
        assert de(p)['comparacion']['casillas'] == [] and p['agregado']['repaso'] == []


def test_lo_que_no_coincide_en_el_353(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf322(tmp_path), pdf322(tmp_path, AGRO['nif'], {}), pdf322(tmp_path, mes='2026/10', just='3220000000055', cuando='18-11-2026 a las 09:00:00'),
                   pdf353(tmp_path, {1: 5, 3: 5, 5: 5, 9: D('2.5')}, [], '2026/10', justificante='3530000000055', cuando='20-11-2026 a las 09:00:00')])
    ajena = B.cif('B', '0020001')
    P.anadir(cfg, [pdf353(tmp_path, {1: 100, 3: 100, 5: 100}, [(SOC, 100, None, '3220000000055'), (ajena, 0, 100, '3229999999999')])])
    assert P.pantalla(cfg, cons, MES)['agregado']['repaso'] == [
        'Arbea Logística, S.L.: el 353 lleva 100,00 € y su 322 dice -83,40 €. Con tu libro sale lo de su 322.', 'Arbea Agro, S.L. no está en el 353.',
        'El justificante de Arbea Logística, S.L. es el de su 322 de octubre de 2026.', '%s está en el 353, pero no en tu grupo.' % ajena,
        'Las cuotas a compensar de meses anteriores son 0,00 € en el 353 y tendrían que ser 2,50 €.']
    P.anadir(cfg, [pdf353(tmp_path, {}, [(SOC, D('-83.4'), None, '3228888888888'), (AGRO['nif'], 0, 100, '3228888888889')], cuando='24-12-2026 a las 09:00:00')])
    assert P.pantalla(cfg, cons, MES)['agregado']['repaso'][0] == 'El justificante de 2 sociedades no es el de su 322.'


def test_los_pdf_que_no_valen_se_dicen(tmp_path, monkeypatch):
    cfg, _ = grupo(tmp_path, monkeypatch)
    ajeno = Q.modelo_322(str(tmp_path / 'ajeno.pdf'), MES, B.cif('B', '0020001'), 'OTRA EMPRESA SL', {})
    factura = Q.escribir(str(tmp_path / 'factura.pdf'), [[(50, 700, 'Una factura')]])
    r = P.anadir(cfg, [ajeno, factura, str(tmp_path / 'no esta.pdf')])
    assert r['leidos'] == [] and [x['fichero'] for x in r['mal']] == ['ajeno.pdf', 'factura.pdf', 'no esta.pdf']
    assert [x['motivo'][:44] for x in r['mal']] == ['Es de OTRA EMPRESA SL, que no está entre tus', 'No es el PDF de un 322, un 353 o un 303 pres', 'No se ha podido abrir.']


def test_el_pdf_con_el_nif_de_antes_es_de_la_misma_sociedad(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    viejo = B.cif('A', '0010006')
    cfg['nif_anteriores'] = {AGRO['nif']: [viejo]}
    ruta = Q.modelo_322(str(tmp_path / 'v.pdf'), MES, viejo, 'ARBEA AGRO SA', {}, justificante='3220000000033')
    P.anadir(cfg, [ruta, pdf353(tmp_path, {}, [(SOC, 0, None, '3220000000001'), (viejo, 0, 90, '3220000000033')])])
    p = P.pantalla(cfg, cons, MES)
    assert de(p, AGRO['nif'])['presentado']['justificante'] == '3220000000033' and p['datos']['participacion'][AGRO['nif']] == 75.5


def test_un_justificante_escrito_a_mano(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    for malo in ('123', '3530000000001', 'hola'):
        with pytest.raises(ValueError, match='tiene 13 cifras y empieza por 322'):
            P.poner_justificante(cfg, SOC, MES, malo)
    with pytest.raises(ValueError, match='Elige la sociedad'):
        P.poner_justificante(cfg, 'X', MES, '3220000000001')
    P.poner_justificante(cfg, SOC, MES, ' 322 0000000 044 ')
    s = de(P.pantalla(cfg, cons, MES))
    assert s['presentado']['a_mano'] and s['presentado']['justificante'] == '3220000000044' and s['comparacion'] is None and s['fichero'] == 'presentado'
    P.anadir(cfg, [pdf322(tmp_path)])  # si llega su PDF, vale el PDF
    assert not de(P.pantalla(cfg, cons, MES))['presentado']['a_mano']
    P.poner_justificante(cfg, SOC, MES, '')
    assert de(P.pantalla(cfg, cons, MES))['presentado'] is None


def test_las_cuotas_a_compensar_y_la_devolucion(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert (a['pendientes'], a['origen'], a['puede_devolver'], a['tipo']) == (0, '', True, 'C')
    P.poner_mes(cfg, MES, '1.000,50')
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert (a['origen'], a['casillas']['2'], a['casillas']['8'], a['casillas']['9'], a['casillas']['5']) == ('a_mano', D('1000.5'), 0, D('1000.5'), D('-83.4'))
    P.poner_mes(cfg, MES, '1000,50', True)  # al pedir la devolución se piden también
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert (a['tipo'], a['devolver'], a['casillas']['5']) == ('D', True, D('-1083.9'))
    # y su fichero lleva la cuenta: sin ella, la web de la AEAT no lo admite
    P.anadir(cfg, [pdf322(tmp_path), pdf322(tmp_path, AGRO['nif'], {}, sin_actividad=True)])
    p = P.pantalla(cfg, cons, MES)
    assert (p['datos']['cuenta'], p['agregado']['fichero'], p['agregado']['motivo']) == ('', 'no', 'Falta la cuenta (IBAN) para la devolución. Escríbela en los datos del grupo.')
    P.poner_datos(cfg, {'numero': 'IVA0123/26', 'redeme': True, 'cuenta': cuenta()})
    assert P.pantalla(cfg, cons, MES)['datos']['cuenta'] == V.guardado(cfg)['presentacion']['cuenta'] == cuenta()
    P.generar_353(cfg, cons, MES)
    x = fichero(cfg, '353 2026-11 - Arbea Logística, S.L.353')
    assert (x['datos']['tipo'], x['datos']['iban'], x['casillas'][5]) == ('D', cuenta(), D('-1083.9'))
    P.poner_datos(cfg, {'numero': 'IVA0123/26', 'redeme': False})  # fuera del REDEME solo se puede en diciembre
    assert 'cuenta' not in V.guardado(cfg)['presentacion']  # se ha borrado
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert (a['puede_devolver'], a['devolver'], a['tipo']) == (False, False, 'C')
    P.poner_mes(cfg, MES, '')
    assert P.pantalla(cfg, cons, MES)['agregado']['origen'] == ''
    for malo in ('-5', 'hola'):
        with pytest.raises(ValueError, match='Escribe las cuotas a compensar en positivo'):
            P.poner_mes(cfg, MES, malo)


# la ES91…, la DE89… y la PT50… son los ejemplos del registro internacional de IBAN, no cuentas de nadie
@pytest.mark.parametrize('escrita, sale', [
    ('', ''), (None, ''), ('  ', ''), (cuenta(), cuenta()), ('es91 2100 0418-4502.0005 1332', 'ES9121000418450200051332'), ('IBAN ES9121000418450200051332', 'ES9121000418450200051332')])
def test_como_se_escribe_una_cuenta(escrita, sale):
    assert P.la_cuenta('del grupo', escrita) == sale


@pytest.mark.parametrize('escrita, dice', [
    ('ES9121000418450200051333', 'no está bien escrita'), ('ES92' + cuenta()[4:], 'no está bien escrita'), ('ES912100041845020005133', 'no está bien escrita'),
    ('21000418450200051332', 'no está bien escrita'), ('hola', 'no está bien escrita'), ('ES٩١21000418450200051332', 'no está bien escrita'),
    ('DE89370400440532013000', 'tiene que ser española'), ('PT50 0002 0123 1234 5678 9015 4', 'tiene que ser española')])
def test_una_cuenta_que_no_vale(escrita, dice):
    """Con una cifra cambiada, el dinero iría a otro sitio: los dígitos de control lo dicen. Y no se repite la cuenta en el aviso."""
    with pytest.raises(ValueError, match='La cuenta de Arbea, S.L. ' + dice) as e:
        P.la_cuenta('de Arbea, S.L.', escrita)
    assert escrita not in str(e.value)


def test_las_casillas_del_322_que_no_se_pueden_rellenar(tmp_path, monkeypatch):
    """Un importe que la AEAT no admite no llega al fichero: se dice cuál es."""
    cfg, cons = grupo(tmp_path, monkeypatch)
    V.ajustar(cfg, SOC, MES, 46, '-90.000', 'Un error al escribir')
    r = P.generar_322(cfg, cons, MES)
    assert r['hechos'] == 1 and r['mal'][0]['motivo'].startswith('La casilla [46] no admite importes negativos')


# ------------------------------------------------------------------ las complementarias
COMP = '322 2026-11 - Arbea Logística, S.L - complementaria.322'


def con_iva(casillas, mas):
    """Las casillas de un 322 con ese IVA de más deducido (o de menos, si es negativo)."""
    return {**casillas, 46: casillas[46] + mas, 62: casillas[62] + mas, **{n: casillas[n] - mas for n in (63, 65, 68, 70)}}


def test_la_complementaria_de_un_322(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match='hace falta el PDF de lo que se presentó'):
        P.generar_complementaria(cfg, cons, '322', SOC, MES)
    P.anadir(cfg, [pdf322(tmp_path, casillas=con_iva(CASILLAS, D(100)))])  # se dedujeron 100 € de más
    s = de(P.pantalla(cfg, cons, MES))
    assert s['comparacion']['diferencia'] == -100 and s['complementaria'] == {'fichero': 'falta', 'motivo': ''}
    assert P.generar_complementaria(cfg, cons, '322', SOC, MES)['carpeta'].endswith(P.CARPETA)
    x = fichero(cfg, COMP)
    assert (x['datos']['complementaria'], x['datos']['anterior']) == ('X', '3220000000001')
    assert {k: v for k, v in x['casillas'].items() if v} == {**CASILLAS, 69: D('-183.4'), 70: 100}  # todas bien, lo ya declarado y lo que falta
    assert de(P.pantalla(cfg, cons, MES))['complementaria']['fichero'] == 'hecho'
    # al presentarla queda igual que lo calculado; otra más partiría de ella
    P.anadir(cfg, [pdf322(tmp_path, casillas={**CASILLAS, 69: D('-183.4'), 70: 100}, just='3220000000077', anterior='3220000000001', cuando='15-01-2027 a las 09:00:00')])
    s = de(P.pantalla(cfg, cons, MES))
    assert s['comparacion']['casillas'] == [] and s['complementaria'] is None and s['presentado']['complementaria']
    V.ajustar(cfg, SOC, MES, 46, '-10', 'Otro gasto que no se deduce')
    assert de(P.pantalla(cfg, cons, MES))['complementaria']['fichero'] == 'viejo'
    P.generar_complementaria(cfg, cons, '322', SOC, MES)
    x = fichero(cfg, COMP)
    assert (x['datos']['anterior'], x['casillas'][68], x['casillas'][69], x['casillas'][70]) == ('3220000000077', D('-73.4'), D('-83.4'), 10)


def test_si_el_resultado_no_sube(tmp_path, monkeypatch):
    """Si no cambia, la casilla de lo ya declarado va en blanco; si baja, una complementaria no vale; y por unos céntimos no se ofrece."""
    cfg, cons = grupo(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf322(tmp_path, casillas={**CASILLAS, 71: D(0)})])
    assert de(P.pantalla(cfg, cons, MES))['complementaria'] == {'fichero': 'falta', 'motivo': ''}
    P.generar_complementaria(cfg, cons, '322', SOC, MES)
    x = fichero(cfg, COMP)
    assert (x['datos']['anterior'], x['casillas'][71], x['casillas'][69], x['casillas'][70]) == ('3220000000001', 3000, 0, D('-83.4'))
    P.anadir(cfg, [pdf322(tmp_path, casillas=con_iva(CASILLAS, D(-100)), cuando='23-12-2026 a las 09:00:00')])
    s = de(P.pantalla(cfg, cons, MES))
    assert s['comparacion']['diferencia'] == 100 and s['complementaria'] == {'fichero': 'no', 'motivo': P.NO_BAJA}
    with pytest.raises(ValueError, match='no vale para bajar el resultado'):
        P.generar_complementaria(cfg, cons, '322', SOC, MES)
    P.anadir(cfg, [pdf322(tmp_path, casillas=con_iva(CASILLAS, D('0.02')), cuando='24-12-2026 a las 09:00:00')])
    s = de(P.pantalla(cfg, cons, MES))
    assert s['comparacion']['centimos'] and s['complementaria'] is None
    # con céntimos de más declarados y una casilla informativa mal, se puede corregir la informativa
    P.anadir(cfg, [pdf322(tmp_path, casillas={**con_iva(CASILLAS, D('-0.02')), 71: D(0)}, cuando='25-12-2026 a las 09:00:00')])
    s = de(P.pantalla(cfg, cons, MES))
    assert not s['comparacion']['centimos'] and s['complementaria'] == {'fichero': 'hecho', 'motivo': ''}  # la misma que la primera
    for mal in (('303', SOC), ('322', 'X')):
        with pytest.raises(ValueError, match='Elige la sociedad'):
            P.generar_complementaria(cfg, cons, *mal, MES)


def test_la_complementaria_del_353_va_detras_de_las_de_los_322(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch)
    V.ajustar(cfg, SOC, MES, 46, '-500', 'No se deduce')
    antes = con_iva(CASILLAS, D(-500))  # a ingresar 416,60 €
    entidades = [(SOC, D('416.6'), None, '3220000000001'), (AGRO['nif'], 0, 75.5, '3220000000002')]
    P.anadir(cfg, [pdf322(tmp_path, casillas=antes), pdf322(tmp_path, AGRO['nif'], {}), pdf353(tmp_path, {1: D('416.6'), 3: D('416.6'), 5: D('416.6')}, entidades)])
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert (a['falta'], a['complementaria'], a['repaso']) == (0, None, [])
    V.ajustar(cfg, SOC, MES, 46, '-500', 'Esto tampoco')  # ahora salen 916,60 €
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert a['falta'] == 500 and a['complementaria']['fichero'] == 'no' and a['complementaria']['motivo'].startswith('Primero hay que corregir el 322 de Arbea Logística, S.L.')
    P.generar_complementaria(cfg, cons, '322', SOC, MES)
    assert fichero(cfg, COMP)['casillas'][70] == 500
    P.anadir(cfg, [pdf322(tmp_path, casillas={**con_iva(antes, D(-500)), 69: D('416.6'), 70: 500}, just='3220000000077', anterior='3220000000001', cuando='15-01-2027 a las 09:00:00')])
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert a['falta'] == 500 and a['complementaria'] == {'fichero': 'falta', 'motivo': ''}
    P.generar_complementaria(cfg, cons, '353', '', MES)
    x = fichero(cfg, '353 2026-11 - Arbea Logística, S.L - complementaria.353')
    c = x['casillas']
    assert (x['datos']['tipo'], x['datos']['complementaria'], x['datos']['anterior'], c[1], c[4], c[5]) == ('I', 'X', '3530000000001', D('916.6'), D('416.6'), 500)
    assert [(e['resultado'], e['justificante']) for e in x['entidades']] == [(D('916.6'), '3220000000077'), (0, '3220000000002')]
    P.anadir(cfg, [pdf353(tmp_path, {1: D('916.6'), 3: D('916.6'), 4: D('416.6'), 5: 500}, [(SOC, D('916.6'), None, '3220000000077'), entidades[1]], justificante='3530000000077',
                          cuando='16-01-2027 a las 09:00:00')])
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert (a['declarado'], a['falta'], a['complementaria'], a['repaso']) == (D('916.6'), 0, None, [])


@pytest.mark.parametrize('casillas, sale', [({6: 100}, (0, D('-83.4'), 'C')), ({7: 100}, 'se pidió la devolución')])
def test_la_complementaria_de_un_353_negativo(casillas, sale, tmp_path, monkeypatch):
    """Lo que se dejó para compensar no se resta: el nuevo saldo sustituye al de antes. Si se pidió la devolución, depende de si se ha cobrado."""
    cfg, cons = grupo(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf322(tmp_path), pdf322(tmp_path, AGRO['nif'], {}), pdf353(tmp_path, {1: -100, 3: -100, 5: -100, **casillas}, [(SOC, -100, None, '3220000000001'), (AGRO['nif'], 0, 75.5, '3220000000002')])])
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert a['falta'] == D('16.6')
    if isinstance(sale, str):
        assert a['complementaria']['fichero'] == 'no' and sale in a['complementaria']['motivo']
        return
    P.generar_complementaria(cfg, cons, '353', '', MES)
    x = fichero(cfg, '353 2026-11 - Arbea Logística, S.L - complementaria.353')
    assert (x['casillas'][4], x['casillas'][5], x['datos']['tipo']) == sale


def test_quien_tiene_razon_el_322_o_el_353(tmp_path, monkeypatch):
    """El 353 lleva lo que sale con el libro y el 322 de la sociedad se presentó mal: solo se corrige el 322, y no hay nada más que pagar."""
    cfg, cons = grupo(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf322(tmp_path, casillas=con_iva(CASILLAS, D(100))), pdf322(tmp_path, AGRO['nif'], {}),
                   pdf353(tmp_path, {1: D('-83.38'), 3: D('-83.38'), 5: D('-83.38')}, [(SOC, D('-83.4'), None, '3220000000001'), (AGRO['nif'], D('0.02'), 75.5, '3220000000002')])])
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert a['complementaria'] is None and abs(a['falta']) < 1
    assert a['repaso'] == ['Arbea Logística, S.L.: el 353 lleva -83,40 € y su 322 dice -183,40 €. Con tu libro sale lo del 353: lo que hay que corregir es el 322.']
    assert a['centimos'] == 'El resultado de Arbea Agro, S.L. cambia en céntimos de un modelo a otro.'


def test_las_cuotas_a_compensar_que_puso_el_353(tmp_path, monkeypatch):
    """Sin el 353 del mes anterior, las de una complementaria son las que ya llevaba el que se corrige."""
    cfg, cons = grupo(tmp_path, monkeypatch)
    P.anadir(cfg, [pdf322(tmp_path), pdf353(tmp_path, {1: 100, 2: 40, 8: 40, 3: 60, 5: 60}, [(SOC, 100, None, '3220000000001')])])
    a = P.pantalla(cfg, cons, MES)['agregado']
    assert (a['pendientes'], a['origen']) == (40, 'Las que lleva el 353 presentado')


# ------------------------------------------------------------------ lo que pide la ventana
def test_la_ventana(tmp_path, monkeypatch):
    cfg, cons = grupo(tmp_path, monkeypatch, numero='')
    abiertos, v, elegidos = [], A.Api(), []
    monkeypatch.setattr(X, 'abrir', abiertos.append)
    monkeypatch.setattr(v, '_elegir_pdf', lambda: elegidos)
    p = v.iva_presentar()
    assert p['ok'] and p['puede'] and p['mes'] == MES and isinstance(p['agregado']['casillas']['5'], float)
    assert v.iva_ficheros('322', MES) == {'ok': False, 'mensaje': 'Falta el número del grupo.'} and not abiertos
    assert v.iva_datos_grupo('x')['mensaje'].startswith('El número del grupo') and v.iva_datos_grupo({'numero': 'IVA0123/26'}) == {'ok': True}
    assert v.iva_ficheros('322', MES)['hechos'] == 2 and abiertos == [os.path.join(cfg['rutas']['informes'], 'IVA de 2026-11', P.CARPETA)]
    assert v.iva_pdf() == {'ok': True, 'leidos': [], 'mal': []}  # sin elegir ninguno
    elegidos += [pdf322(tmp_path), pdf322(tmp_path, AGRO['nif'], {})]
    assert len(v.iva_pdf()['leidos']) == 2 and v.iva_datos_353(MES, '5') == {'ok': True} and v.iva_ficheros('353', MES)['ok']
    assert v.iva_complementaria('322', SOC, MES)['ok'] and len(abiertos) == 3 and v.iva_complementaria('353', '', MES)['mensaje'].startswith('Para una complementaria')
    assert v.iva_justificante(SOC, MES, 'x')['mensaje'].startswith('El justificante') and v.iva_justificante(SOC, MES, '') == {'ok': True}
    p = v.iva_presentar(MES)
    json.dumps(p)  # todo puede ir a la ventana
    assert [e['resultado']['calculado'] for e in p['hoja353']['entidades']] == [-83.4, 0] and p['hoja353']['liquidacion'][1]['celda']['calculado'] == 5
    assert [s['resultado'] for s in v.iva_mes(MES)['sociedades']] == [-83.4, 0]
    monkeypatch.setattr(E, 'es_consulta', lambda cfg: True)
    assert not v.iva_presentar()['ok'] and not v.iva_pdf()['ok']


def test_elegir_los_pdf_en_la_ventana_de_windows(monkeypatch):
    v, pedido = A.Api(), []

    class Ventana:
        def create_file_dialog(self, *a, **kw):
            pedido.append(kw)
            return (r'C:\Presentados\a.pdf', r'C:\Presentados\b.pdf') if len(pedido) < 3 else None
    assert v._elegir_pdf() == []
    v._ventana = Ventana()
    assert v._elegir_pdf() == [r'C:\Presentados\a.pdf', r'C:\Presentados\b.pdf'] == v._elegir_pdf() and v._elegir_pdf() == []
    assert [k['directory'] for k in pedido] == ['', r'C:\Presentados', r'C:\Presentados'] and pedido[0]['allow_multiple']
    from webview.util import parse_file_type
    assert parse_file_type(pedido[0]['file_types'][0])[1] == '*.pdf'
