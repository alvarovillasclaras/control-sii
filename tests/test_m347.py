"""Contestar el 347: lo que suma cada tercero, qué explica una diferencia, la respuesta, las peticiones guardadas y lo que
pide la ventana. Datos inventados."""
import json
import os
import random
import re
from datetime import date, timedelta

import openpyxl
import pytest

from conftest import cif
from controlsii import config as C
from controlsii import equipo as E
from controlsii import indice as I
from controlsii import m347 as M
from controlsii import panel as PA
from controlsii import pdf
from controlsii import problema
from controlsii.ventana import api as A
from sii_comun import escribir_csv
from sii_consolidado import CAB_EMI, CAB_REC

LOGI, AGRO = cif('B', '0000002'), cif('B', '0000006')
RUIZ, SOTO, NORTE = cif('A', '0000022'), '99999999R', cif('B', '0000055')
HOY = date(2027, 2, 9)


def fac(num, expedicion, registro=None, total=0.0, base=None, periodo=None):
    """Una factura como las da el índice; sin registro, es una venta."""
    return {'num': num, 'expedicion': expedicion, 'registro': registro, 'periodo': (periodo or registro or expedicion)[:8] + '01',
            'tipo': 'F1', 'base': round(total / 1.21, 2) if base is None else base, 'cuota': 0.0, 'total': total}


COMPRAS = [fac('A/2001', '2026-02-10', '2026-02-12', 12100.0), fac('A/2100', '2026-05-05', '2026-05-08', 9680.0),
           fac('A/2188', '2026-07-15', '2026-07-17', 3630.0), fac('A/2240', '2026-08-31', '2026-09-02', 7260.0),
           fac('A/2291', '2026-09-28', '2026-10-05', 2420.0), fac('A/2360', '2026-10-30', '2026-11-03', 5929.0),
           fac('A/2418', '2026-11-30', '2026-12-02', 7260.0)]
NUESTRO = [1210000, 968000, 1089000, 1560900]


# ------------------------------------------------------------------ importes, trimestres y plazos
def test_el_anio_que_toca_y_su_plazo():
    assert M.anio_propuesto(date(2027, 2, 9)) == 2026 and M.anio_propuesto(date(2026, 12, 22)) == 2026
    # el último día de febrero o, si cae en fin de semana, el lunes
    assert [M.plazo(a) for a in (2023, 2025, 2026)] == [date(2024, 2, 29), date(2026, 3, 2), date(2027, 3, 1)]
    assert M.eur(-123456789) == '-1.234.567,89 €' and M.eur(5) == '0,05 €'


def test_lo_que_dicen_ellos_se_escribe_como_se_quiera():
    assert M.leer_importes(['1.815,00', '1815', ' 1.815,00 € ', '']) == [181500, 181500, 181500, 0]
    assert M.leer_importes(['−1.210,00']) == [-121000]
    assert M.leer_importes(['', '', '', '']) is None and M.leer_importes([]) is None
    with pytest.raises(ValueError, match='No entiendo el importe «hola»'):
        M.leer_importes(['hola'])
    with pytest.raises(ValueError):
        M.leer_importes(['1', '2'])


def test_comparar():
    assert M.comparar(NUESTRO, None) == 'sin'
    assert M.comparar(NUESTRO, NUESTRO) == 'igual' and M.comparar(NUESTRO, [sum(NUESTRO)]) == 'igual'
    assert M.comparar(NUESTRO, [x + 3 for x in NUESTRO]) == 'igual'  # el redondeo de cada programa
    assert M.comparar(NUESTRO, [1210000, 968000, 1331000, 1318900]) == 'reparto'
    assert M.comparar(NUESTRO, [1210000, 968000, 1452000, 1318900]) == 'distinta'


# ------------------------------------------------------------------ qué explica una diferencia
def explica(suyos, facturas=COMPRAS, libro='recibidas'):
    return [(e['que'], e['importe'], e.get('trimestre'), [f['num'] for f in e.get('facturas') or []])
            for e in M.explicar(facturas, 2026, libro, suyos)]


def test_una_factura_en_otro_trimestre_y_otra_que_no_tenemos():
    assert M.nuestros(COMPRAS, 2026) == NUESTRO
    assert explica([1210000, 968000, 1452000, 1318900]) == [('fecha', 242000, None, ['A/2291']), ('falta', -121000, 2, [])]
    (e, _) = M.explicar(COMPRAS, 2026, 'recibidas', [1210000, 968000, 1452000, 1318900])
    assert (e['de'], e['a']) == (3, 2)  # nosotros, en el cuarto; ellos, en el tercero
    assert explica(NUESTRO) == []


def test_sin_iva_una_que_les_falta_un_abono_y_el_redondeo():
    assert explica([1000000, 800000, 900000, 1290000]) == [('sin_iva', 837900, None, [])]
    assert explica([1210000, 968000, 726000, 1560900]) == [('no_tienen', 363000, 2, ['A/2188'])]
    con_abono = COMPRAS + [fac('AB-1', '2026-05-20', '2026-05-22', -605.0)]
    assert explica(NUESTRO, con_abono) == [('no_tienen', -60500, 1, ['AB-1'])]  # no lo han descontado
    assert explica([1210000, 968040, 1089000, 1560900]) == [('redondeo', -40, 1, [])]
    # nada lo explica: se dice de quién es el importe de más
    assert explica([1210000, 605000, 1089000, 1560900]) == [('sobra', 363000, 1, [])]


def test_no_se_da_por_movida_la_que_tienen_donde_nosotros():
    """Una de diciembre registrada en enero que ellos han puesto también en el primer trimestre: ahí coincidimos."""
    todas = COMPRAS + [fac('A/1900', '2025-12-29', '2026-01-02', 121.0)]
    assert explica([1222100, 968000, 1452000, 1318900], todas) == [('fecha', 242000, None, ['A/2291']), ('falta', -121000, 2, [])]
    assert explica([1210000, 968000, 1452000, 1318900], todas) == [  # y si la declararon en 2025, sí
        ('fecha', 12100, None, ['A/1900']), ('fecha', 242000, None, ['A/2291']), ('falta', -121000, 2, [])]


def test_con_solo_el_total_del_anio():
    assert explica([sum(NUESTRO)]) == []  # lo de dentro del año no se nota
    cambio = COMPRAS + [fac('A/2500', '2026-12-28', '2027-01-04', 1210.0)]  # ellos la declaran en 2026
    assert M.nuestros(cambio, 2026) == NUESTRO
    (e,) = M.explicar(cambio, 2026, 'recibidas', [sum(NUESTRO) + 121000])
    assert (e['que'], e['de'], e['a'], e['facturas'][0]['num']) == ('fecha', 4, 3, 'A/2500')
    assert M.nombre_trimestre(4, 2026) == '1.er trimestre de 2027' and M.nombre_trimestre(-1, 2026) == '4.º trimestre de 2025'


def test_en_las_ventas_el_cliente_puede_registrarla_despues():
    ventas = [fac('V-1', '2026-01-15', total=1210.0), fac('V-2', '2026-03-28', total=2420.0), fac('V-3', '2026-05-02', total=605.0)]
    assert explica([121000, 302500, 0, 0], ventas, 'emitidas') == [('fecha', 242000, None, ['V-2'])]
    # la de enero no puede ser del segundo trimestre: no se da por explicado
    assert explica([242000, 181500, 0, 0], ventas, 'emitidas')[0][0] != 'fecha'


def test_lo_explicado_suma_siempre_la_diferencia():
    rnd = random.Random(347)
    for _ in range(400):
        libro, fs = rnd.choice(('recibidas', 'emitidas')), []
        for i in range(rnd.choice((1, 4, 15, 40))):
            e = date(2025, 11, 15) + timedelta(days=rnd.randint(0, 420))
            r = e + timedelta(days=rnd.choice((2, 5, 12, 35))) if libro == 'recibidas' else None
            fs.append(fac('F%d' % i, e.isoformat(), r and r.isoformat(), round(rnd.uniform(-900, 9000), 2)))
        suyas = [dict(f, periodo=f['expedicion']) if rnd.random() < 0.8 else f for f in fs if rnd.random() < 0.97]
        suyos, mios = M.nuestros(suyas, 2026), M.nuestros(fs, 2026)
        if rnd.random() < 0.3:
            suyos = [sum(suyos)]
        resto = [a - b for a, b in zip(mios, suyos)] if len(suyos) == 4 else [sum(mios) - suyos[0]]
        for x in M.explicar(fs, 2026, libro, suyos):
            assert x['que'] != 'sin_iva'
            if x['que'] != 'fecha':
                resto[x['trimestre'] or 0] -= x['importe']
                continue
            for q, signo in ((x['de'], -1), (x['a'], 1)):
                if 0 <= q <= 3:
                    resto[q if len(suyos) == 4 else 0] += signo * x['importe']
        assert all(abs(v) <= M.CENTIMOS for v in resto)


# ------------------------------------------------------------------ la respuesta
P = {'anio': 2026, 'nombre': 'Suministros Ruiz, S.A.', 'nif': RUIZ, 'sociedad': 'Arbea Logística, S.L.', 'nif_soc': LOGI,
     'libro': 'recibidas'}


def carta(suyos, facturas=COMPRAS, **p):
    q = dict(P, suyos=suyos, **p)
    mios = M.nuestros(facturas, 2026)
    r = 'retencion' if q.get('retencion') else M.comparar(mios, suyos)
    e = M.explicar(facturas, 2026, q['libro'], suyos) if r in ('distinta', 'reparto') else []
    return M.respuesta(q, mios, r, e, hay=bool(facturas))


def test_la_respuesta_dice_que_pasa():
    asunto, t = carta([1210000, 968000, 1452000, 1318900])
    assert asunto == 'Modelo 347 de 2026: Arbea Logística, S.L.' and t.startswith('Buenos días:\n\nHemos revisado')
    for trozo in ('suman 48.279,00 €, IVA incluido:\n1.er trimestre: 12.100,00 €\n2.º trimestre: 9.680,00 €',
                  'La factura A/2291, del 28/09/2026 (2.420,00 €), la registramos en octubre: por eso la tenemos en el 4.º trimestre.',
                  'En el 3.er trimestre, sus importes suman 1.210,00 € más que los nuestros', '¿Pueden enviarnos el detalle',
                  'Un saludo,\nAdministración de Arbea Logística, S.L.'):
        assert trozo in t
    assert 'coinciden con los nuestros: 48.279,00 €' in carta(NUESTRO)[1] and '1.er trimestre' in carta(NUESTRO)[1]
    assert '1.er trimestre' not in carta([sum(NUESTRO)])[1]  # si solo dan el total, se confirma el total
    assert 'parecen ir sin IVA' in carta([1000000, 800000, 900000, 1290000])[1]
    assert 'está la factura A/2188, del 15/07/2026 (3.630,00 €), que puede faltar en los suyos' in carta([1210000, 968000, 726000, 1560900])[1]
    assert 'Les adjuntamos el detalle' in carta([1210000, 605000, 1089000, 1560900])[1]
    assert 'no consta ninguna factura suya de 2026. ¿Pueden enviarnos el detalle?' in carta([500000, 0, 0, 0], [])[1]


def test_con_retencion_no_va_en_el_347():
    t = carta(None, retencion=True)[1]
    assert 'Sus facturas llevan retención' in t and 'modelo 190' in t and '33.2.i' in t and 'suman' not in t
    assert 'las declaran ustedes' in carta(None, retencion=True, libro='emitidas')[1]


def test_la_firma_vale_para_todas_las_sociedades():
    assert M.respuesta(dict(P), [0] * 4, 'sin', [], 'Ana Prieto\n{sociedad}')[1].endswith('Un saludo,\nAna Prieto\nArbea Logística, S.L.')


def test_en_la_pantalla_se_cuenta_con_su_color():
    e = M.explicar(COMPRAS, 2026, 'recibidas', [1210000, 968000, 1452000, 1318900])
    a, b = (M.contar(x, 2026, 'recibidas') for x in e)
    assert a[0] == 'p-ok' and a[1] == 'Una factura en otro trimestre: 2.420,00 €' and 'pero la registraste el 05/10/2026' in a[2]
    assert b[:2] == ('p-mal', 'Ellos tienen 1.210,00 € más en el 3.er trimestre')


# ------------------------------------------------------------------ con facturas descargadas y la ventana
def _csv(cons, compras, ventas):
    def fila(cab, **v):
        return [str(v.get(c, '')) for c in cab]

    def comun(i, soc, nif, contra, nombre, f, estado):
        return dict(ID=i, Sociedad=soc, NIF_Titular=nif, Ejercicio=f['periodo'][:4], Periodo=f['periodo'][5:7], Num_Factura=f['num'],
                    Num_Factura_Norm=f['num'], Fecha_Expedicion=f['expedicion'], Contraparte_ID=contra, Contraparte_Nombre=nombre,
                    Tipo_Factura='F1', Base_Total=f['base'], Total_Factura=f['total'], Estado=estado)
    escribir_csv(os.path.join(cons, 'SII_Recibidas_Facturas.csv'), CAB_REC, [
        fila(CAB_REC, Fecha_Registro_Contable=x[4]['registro'], **comun('R%d' % i, *x)) for i, x in enumerate(compras)])
    escribir_csv(os.path.join(cons, 'SII_Emitidas_Facturas.csv'), CAB_EMI, [
        fila(CAB_EMI, **comun('E%d' % i, *x)) for i, x in enumerate(ventas)])
    escribir_csv(os.path.join(cons, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES, [
        [LOGI, 'Arbea Logística, S.L.', '1', '2026/12', '', '', '2026/12', '', ''], [AGRO, 'Arbea Agro, S.L.', '2', '2026/12', '', '', '2026/12', '', '']])


@pytest.fixture
def ventana(tmp_path, monkeypatch):
    """La ventana con dos sociedades, las compras de COMPRAS a un proveedor, las de otro con retención y una venta."""
    monkeypatch.setenv('SII_CONFIG', str(tmp_path / 'config.json'))
    monkeypatch.setattr(E, 'quien', lambda: {'pc': 'PC-ANA', 'usuario': 'Ana'})
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'Control SII')
    cfg['sociedades'] = [{'nif': LOGI, 'nombre': 'Arbea Logística, S.L.', 'carpeta': '01. LOGI'},
                         {'nif': AGRO, 'nombre': 'Arbea Agro, S.L.', 'carpeta': '02. AGRO'}]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    C.guardar(cfg)
    logi, agro = ('Arbea Logística, S.L.', LOGI), ('Arbea Agro, S.L.', AGRO)
    ruiz, bien = (RUIZ, 'Suministros Ruiz, S.A.'), 'Correcta'
    _csv(os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO),
         [logi + ruiz + (f, bien) for f in COMPRAS] + [logi + ruiz + (fac('A/9', '2026-04-01', '2026-04-02', 999.0), 'Anulada'),
          logi + ('ES' + RUIZ, 'Suministros Ruiz SA') + (fac('A/1900', '2025-12-29', '2026-01-02', 121.0), bien),
          agro + (SOTO, 'Marta Soto Vidal') + (fac('7', '2026-06-01', '2026-06-01', 14520.0), bien)],
         [agro + (NORTE, 'Distribuciones Norte 21, S.L.') + (fac('AG-1', '2026-03-10', total=6050.0), bien)])
    return A.Api()


def pide(v, **mas):
    d = dict({'anio': 2026, 'nif': RUIZ, 'nombre': 'Suministros Ruiz, S.A.', 'nif_soc': LOGI, 'libro': 'recibidas', 'por': 'correo',
              'llegada': '04/02/2027', 'correo': 'admin@ruiz.example', 'retencion': False,
              'suyos': ['12.221,00', '9.680,00', '10.890,00', '15.609,00']}, **mas)
    r = v.guardar347(d)
    assert r['ok'], r
    return r['clave']


def test_lo_que_suma_cada_tercero(ventana):
    cons = os.path.join(C.cargar()['rutas']['descargas_aeat'], C.CONSOLIDADO)
    t = {(x['nif_soc'], x['libro'], x['nif']): x for x in I.terceros(cons, 2026)}
    ruiz = t[LOGI, 'recibidas', RUIZ]  # sin la anulada, y con la que lleva el NIF con «ES» delante
    assert ruiz['trimestres'] == [12221.0, 9680.0, 10890.0, 15609.0] and ruiz['facturas'] == 8
    assert ruiz['nombre'] == 'Suministros Ruiz, S.A.' and set(t) == {(LOGI, 'recibidas', RUIZ), (AGRO, 'recibidas', SOTO), (AGRO, 'emitidas', NORTE)}
    assert I.terceros(cons, 2024) == []
    b = ventana.buscar347(2026, 'ruiz')['filas']
    assert [(x['nif'], x['son'], x['total']) for x in b] == [(RUIZ, 'Compras', 48400.0)]
    assert [x['nif'] for x in ventana.buscar347(2026, '0000055')['filas']] == [NORTE] and ventana.buscar347(2026, 'z')['filas'] == []


def test_de_la_peticion_a_la_respuesta(ventana, monkeypatch):
    r = ventana.respuestas347(2026)
    assert r['ok'] and r['filas'] == [] and r['pasan'] == 3 and r['puede'] and r['plazo'] == '01/03/2027'
    p = ventana.probar347({'anio': 2026, 'nif': RUIZ, 'nif_soc': LOGI, 'libro': 'recibidas', 'suyos': ['12.221,00', 'x', '', '']})
    assert p['resultado'] == 'mal' and 'No entiendo' in p['mal'] and p['total'] == {'nuestro': 48400.0, 'suyo': None, 'dif': None}
    k = pide(ventana, suyos=['12.221,00', '9.680,00', '14.520,00', '13.189,00'])
    (x,) = ventana.respuestas347(2026)['filas']
    assert (x['resultado'], x['estado'], x['nuestro'], x['suyo'], x['dif']) == ('distinta', 'pendiente', 48400.0, 49610.0, -1210.0)
    f = ventana.ficha347(k)
    assert [e['clase'] for e in f['explicacion']] == ['p-ok', 'p-mal'] and f['trimestres'][2]['dif'] == -3630.0 and not f['poco']
    assert [x['num'] for x in f['facturas'] if x['senalada']] == ['A/2291'] and len(f['facturas']) == 8
    assert f['peticion']['llegada'] == '04/02/2027' and f['texto'] == f['propuesto'] and 'A/2291' in f['texto']
    # el texto retocado se guarda; al cambiar sus importes, sale otra vez el propuesto
    assert ventana.cambiar347([k], {'texto': 'Mi texto', 'estado': 'esperando', 'usuario': 'otro'})['cambiadas'] == 1
    f = ventana.ficha347(k)
    assert f['texto'] == 'Mi texto' and f['peticion']['estado'] == 'esperando'
    assert M.leer(C.cargar())['peticiones'][k]['usuario'] == 'Ana'  # solo se cambia lo que se puede cambiar
    assert pide(ventana) == k
    f = ventana.ficha347(k)
    assert f['resultado'] == 'igual' and f['texto'] == f['propuesto'] and f['peticion']['estado'] == 'esperando'
    # el correo, con el Excel de las facturas
    abiertos = []
    monkeypatch.setattr(problema, 'abrir_correo', lambda *a: abiertos.append(a) or 'outlook')
    r = ventana.correo347(k, 'admin@ruiz.example', 'Hola', True)
    assert r['ok'] and r['como'] == 'outlook' and abiertos == [('admin@ruiz.example', f['asunto'], 'Hola', r['adjunto'])]
    ws = openpyxl.load_workbook(r['adjunto']).active
    filas = [[c.value for c in x][1:] for x in ws.iter_rows(min_row=6)]
    assert filas[0] == ['Factura', 'Fecha', 'Registrada', 'Trimestre', 'Base imponible', 'IVA', 'Total con IVA']
    assert [x[0] for x in filas[1:9]] == ['A/1900'] + [x['num'] for x in COMPRAS] and filas[9][0] == 'Total' and filas[9][6].startswith('=SUBTOTAL')
    assert not ventana.correo347(k, 'esto no', 'Hola')['ok']
    assert os.path.basename(ventana.pdf347(k, 'Hola')['ruta']) == 'Suministros Ruiz, S.A. - Arbea Logística, S.L. (compras).pdf'
    assert ventana.borrar347(k)['borrada'] and ventana.respuestas347(2026)['filas'] == [] and not ventana.ficha347(k)['ok']


def test_contestar_de_una_vez_las_que_coinciden(ventana, monkeypatch):
    con_correo, sin_correo = pide(ventana), pide(ventana, nif=NORTE, nombre='Distribuciones Norte 21, S.L.', nif_soc=AGRO,
                                                 libro='emitidas', correo='', suyos=['6.050,00'])
    mirar = pide(ventana, nif=SOTO, nombre='Marta Soto Vidal', nif_soc=AGRO, retencion=True, suyos=[])
    assert [x['resultado'] for x in ventana.respuestas347(2026)['filas']] == ['retencion', 'igual', 'igual']
    abiertos = []
    monkeypatch.setattr(problema, 'abrir_correo', lambda *a: abiertos.append(a[0]) or 'outlook')
    r = ventana.contestar347(2026)
    assert (r['correos'], r['cartas'], r['quedan']) == (1, 1, 0) and abiertos == ['admin@ruiz.example']
    assert set(r['claves']) == {con_correo, sin_correo}
    assert {x['estado'] for x in ventana.respuestas347(2026)['filas']} == {'pendiente'}  # nada se da por enviado
    ventana.cambiar347(r['claves'], {'estado': 'contestada'})
    assert ventana.contestar347(2026)['claves'] == []
    assert M.sin_contestar(C.cargar(), HOY) == 1 and ventana.ficha347(mirar)['trimestres'][1]['nuestro'] == 14520.0
    # si no se puede abrir el correo, la respuesta queda en PDF
    ventana.cambiar347([con_correo], {'estado': 'pendiente'})
    monkeypatch.setattr(problema, 'abrir_correo', lambda *a: None)
    r = ventana.contestar347(2026)
    assert (r['correos'], r['cartas']) == (0, 1)


def test_lo_que_no_vale_se_dice(ventana):
    base = {'anio': 2026, 'nif': RUIZ, 'nif_soc': LOGI, 'libro': 'recibidas', 'llegada': '', 'suyos': []}
    for cambio, dice in (({'nif': ''}, 'Elige el cliente o proveedor'), ({'nif_soc': 'B1'}, 'Elige el año, la sociedad'),
                         ({'libro': 'otro'}, 'Elige el año'), ({'anio': 'x'}, 'Elige el año'), ({'correo': 'no'}, 'no parece una dirección'),
                         ({'llegada': '31/02/2027'}, 'No entiendo la fecha'), ({'suyos': ['a']}, 'No entiendo el importe')):
        r = ventana.guardar347(dict(base, **cambio))
        assert not r['ok'] and dice in r['mensaje'], cambio
    assert not os.path.exists(E.ruta(C.cargar(), M.FICHERO))
    assert not ventana.cambiar347(['nada'], {'estado': 'otro'})['ok'] and ventana.cambiar347(['nada'], {'estado': 'contestada'})['cambiadas'] == 0


def test_un_fichero_estropeado_no_se_pisa(ventana):
    pide(ventana)
    ruta = E.ruta(C.cargar(), M.FICHERO)
    for contenido in ('{"peticiones": ', '[]', '{"peticiones": {"a": {}}}'):
        with open(ruta, 'w', encoding='utf-8') as f:
            f.write(contenido)
        for r in (ventana.respuestas347(2026), ventana.guardar347({'anio': 2026, 'nif': RUIZ, 'nif_soc': LOGI, 'libro': 'recibidas'}),
                  ventana.firma347('Ana')):
            assert not r['ok'] and 'No se puede leer el fichero de las peticiones' in r['mensaje']
        assert open(ruta, encoding='utf-8').read() == contenido
    assert M.sin_contestar(C.cargar(), HOY) == 0


def test_la_firma_se_guarda_para_todas(ventana):
    k = pide(ventana)
    assert ventana.ficha347(k)['firma'] == 'Administración de {sociedad}'  # con el hueco: vale para cualquier sociedad
    assert ventana.firma347('  Ana   Prieto \n{sociedad}')['firma'] == 'Ana Prieto\n{sociedad}'
    assert ventana.ficha347(k)['texto'].endswith('Ana Prieto\nArbea Logística, S.L.')
    assert ventana.firma347('')['firma'] == '' and ventana.ficha347(k)['texto'].endswith('Administración de Arbea Logística, S.L.')


def test_el_ordenador_que_consulta_las_ve_y_no_las_cambia(ventana, monkeypatch, tmp_path):
    k = pide(ventana)
    cfg = C.cargar()
    E.publicar(cfg, certs=[])
    monkeypatch.setattr(E, 'quien', lambda: {'pc': 'PC-LUIS', 'usuario': 'luis'})
    monkeypatch.setenv('SII_CONFIG', str(tmp_path / 'luis.json'))
    C.guardar(dict(cfg, modo='consulta', rutas=dict(cfg['rutas'], informes=str(tmp_path / 'luis'))))
    r = ventana.respuestas347(2026)
    assert len(r['filas']) == 1 and not r['puede'] and not ventana.ficha347(k)['puede']
    assert not ventana.cambiar347([k], {'estado': 'contestada'})['ok'] and not ventana.borrar347(k)['ok']
    assert ventana.pdf347(k, '')['ruta'].startswith(str(tmp_path / 'luis'))  # sus cartas, en su carpeta


def test_el_inicio_avisa_de_lo_que_falta_por_contestar(ventana, monkeypatch):
    assert PA._peticiones_347(0) == []
    (x,) = PA._peticiones_347(3)
    assert x['texto'] == '3 peticiones del 347 por contestar' and x['ir'] == 'cartas'
    pide(ventana)
    monkeypatch.setattr(M, 'anio_propuesto', lambda hoy: 2026)
    assert '1 petición del 347 por contestar' in [x['texto'] for x in ventana.panel()['revisar']]


# ------------------------------------------------------------------ la carta en PDF
def _objetos(b):
    """Los objetos del PDF por la tabla de referencias, como los busca un lector."""
    tabla = int(re.search(rb'startxref\n(\d+)\n%%EOF\n$', b).group(1))
    assert b[tabla:tabla + 5] == b'xref\n'
    sitios = [int(x) for x in re.findall(rb'^(\d{10}) 00000 n $', b[tabla:], re.M)]
    for i, s in enumerate(sitios, 1):
        assert b[s:].startswith(b'%d 0 obj\n' % i)
    return [b[s:b.index(b'\nendobj', s)] for s in sitios]


def test_el_pdf_esta_bien_formado(tmp_path):
    ruta = str(tmp_path / 'cartas' / 'c.pdf')
    pdf.carta(ruta, ['Arbea Logística, S.L.', 'NIF X'], ['Áridos (y Hormigones) \\ «Güell»', 'NIF Y'], '9 de febrero de 2027', 'Modelo 347',
              'Son 1.210,00 €: ñandú.\nLetra que no está: ☃')
    b = open(ruta, 'rb').read()
    objetos = _objetos(b)
    assert b.startswith(b'%PDF-1.4') and b'/Count 1' in objetos[1] and len(objetos) == 7
    texto = objetos[6].decode('cp1252')
    assert '(Áridos \\(y Hormigones\\) \\\\ «Güell»)' in texto and '1.210,00 €: ñandú.' in texto and 'está: ?' in texto
    largo = int(re.search(rb'/Length (\d+)', objetos[6]).group(1))
    assert objetos[6].index(b'\nendstream') - objetos[6].index(b'stream\n') - 7 == largo


def test_el_pdf_reparte_en_paginas_y_no_se_sale(tmp_path):
    ruta = str(tmp_path / 'c.pdf')
    pdf.carta(ruta, ['A'], ['B'], 'hoy', 'Asunto', '\n'.join('Línea %d ' % i + 'palabra ' * (i % 20) for i in range(120)) + '\n' + 'x' * 400)
    objetos = _objetos(open(ruta, 'rb').read())
    paginas = [o for o in objetos if b'stream' in o]
    assert len(paginas) > 2 and b'/Count %d' % len(paginas) in objetos[1]
    for o in paginas:
        for cuerpo, x, y, t in re.findall(rb'/F1 ([\d.]+) Tf [\d. ]+ rg ([\d.]+) ([\d.]+) Td \((.*?)\) Tj', o):
            assert float(y) >= pdf.MARGEN - 1 and float(x) + pdf._ancho(t.decode('cp1252'), float(cuerpo)) <= pdf.ANCHO - pdf.MARGEN + 1


def test_el_correo_sin_adjunto(monkeypatch):
    """Outlook no admite un adjunto vacío: el guion solo lo añade si lo hay."""
    llamadas = []
    monkeypatch.delenv('CONTROLSII_SIN_VENTANAS')

    class R:
        returncode = 0
    monkeypatch.setattr(problema.subprocess, 'run', lambda *a, **kw: llamadas.append((a[0][-1], kw['env'])) or R)
    assert problema.abrir_correo('a@b.example', 'Asunto', 'Texto') == 'outlook'
    guion, env = llamadas[0]
    assert 'if ($env:CONTROLSII_ADJUNTO)' in guion and env['CONTROLSII_ADJUNTO'] == '' and '.Send(' not in guion


def test_lo_guardado_se_puede_leer(ventana):
    pide(ventana)
    d = json.load(open(E.ruta(C.cargar(), M.FICHERO), encoding='utf-8'))
    (p,) = d['peticiones'].values()
    assert d['version'] == 1 and p['suyos'] == [1222100, 968000, 1089000, 1560900] and p['llegada'] == '2027-02-04' and p['estado'] == 'pendiente'
