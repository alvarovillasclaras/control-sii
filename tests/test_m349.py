"""El 349: qué va, con qué clave y a nombre de quién; los abonos; cada cuánto se presenta; el fichero con el diseño del BOE; los PDF de lo presentado y lo que
pide la ventana. Datos inventados."""
import json
import os
from datetime import date
from decimal import Decimal

import openpyxl
import pytest

import libros_erp as B
import pdf_aeat as Q
from controlsii import config as C
from controlsii import equipo as E
from controlsii import leer_pdf, presentados
from controlsii import m349 as M
from controlsii import modelos as F
from controlsii.ventana import api as A
from test_iva import SOC, montar

D, F_ = Decimal, B.factura
HOY, T4 = date(2026, 12, 20), '2026/4T'
GIRONDE, KESSLER = B.GIRONDE, B.KESSLER
CLOUD = ('Nube Ficticia Ltd.', 'IE1234567AB', 'IE')
DIJK = ('Van Ejemplo Logistics B.V.', 'NL123456789B01', 'NL')
DATOS = {'telefono': '900000000', 'nombre': 'Ruiz Arbea, Ana'}
NOMBRE = '349 2026-4T - Arbea Logística, S.L'


def venta(i, contra, base, dia=date(2026, 11, 12), clase='exenta', codigo='CE VENTA BIENES'):
    return dict(F_('V%s' % i, 'E', 'UE26-', '%04d' % i, dia, contra, [(0, base, 0.0)], clase=clase), codigo_iva=codigo)


def compra(i, contra, base, dia=date(2026, 11, 9), clase='intracomunitaria', codigo='UE COMPRA BIENES'):
    return dict(F_('C%s' % i, 'R', '', 'IE-%04d' % i, dia, contra, [(21, base, round(base * 0.21, 2))], fcont=dia, clase=clase), codigo_iva=codigo)


# dos ventas y dos compras de cada clase, en dos meses
UE = [venta(1, GIRONDE, 3000.0), venta(2, GIRONDE, 500.5, date(2026, 10, 5)), venta(3, DIJK, 1200.0, clase='servicio', codigo='CE VENTA SERVICIOS'),
      compra(1, KESSLER, 5000.0), compra(2, CLOUD, 99.99, codigo='UE COMPRA SERVICIOS'), compra(3, CLOUD, 0.01, date(2026, 10, 2), codigo='UE COMPRA SERVICIOS')]
QUEDA = [('E', 'FR40123456789', D('3500.50')), ('S', 'NL123456789B01', D(1200)), ('A', 'DE123456789', D(5000)), ('I', 'IE1234567AB', D(100))]


def con_ue(tmp_path, monkeypatch, facturas=UE, contacto=True, **mas):
    de_aqui = [f for f in B.FACTURAS if f['id'] in ('E1', 'E2', 'E5', 'R1', 'R5')]  # con días que no pueden ser un mes: el libro las escribe a la americana
    cfg, cons = montar(tmp_path, monkeypatch, facturas=de_aqui + list(facturas), **mas)
    if contacto:
        M.poner_contacto(cfg, **DATOS)
    return cfg, cons


def una(cfg, cons, periodo=T4, nif=SOC):
    return M.ficha(cfg, cons, nif, periodo, HOY)


def filas(x, donde='filas'):
    return [(y['clave'], y['op'], y['base']) for y in x[donde]]


def leido(cfg, nombre=NOMBRE + '.349', carpeta='349 de 2026-4T'):
    with open(os.path.join(cfg['rutas']['informes'], carpeta, nombre), encoding=F.CODIGO, newline='') as f:
        return F.leer_349(f.read())


def pdf(tmp_path, operadores, periodo=T4, just='3490000000001', nif=SOC, **mas):
    return Q.modelo_349(str(tmp_path / ('%s.pdf' % just)), periodo, nif, 'ARBEA LOGISTICA SL', operadores, justificante=just, **mas)


PRESENTADO = [('FR', '40123456789', 'TRANSPORTS GIRONDE SARL', 'E', 3500.5), ('NL', '123456789B01', 'VAN EJEMPLO LOGISTICS BV', 'S', 1200),
              ('DE', '123456789', 'KESSLER FORDERTECHNIK GMBH', 'A', 5000), ('IE', '1234567AB', 'NUBE FICTICIA LTD', 'I', 100)]


# ------------------------------------------------------------------ el fichero: el diseño del anexo de la Orden EHA/769/2010
BOE = {
    'declarante': [('tipo', 1, 1), ('modelo', 2, 4), ('ejercicio', 5, 8), ('nif', 9, 17), ('nombre', 18, 57), ('', 58, 58), ('telefono', 59, 67), ('contacto', 68, 107), ('identificativo', 108, 120),
                   ('complementaria', 121, 121), ('sustitutiva', 122, 122), ('anterior', 123, 135), ('periodo', 136, 137), ('operadores', 138, 146), ('importe', 147, 161), ('rectificados', 162, 170),
                   ('importe_rectificado', 171, 185), ('truncado', 186, 186), ('', 187, 390), ('representante', 391, 399), ('', 400, 500)],
    'operador': [('tipo', 1, 1), ('modelo', 2, 4), ('ejercicio', 5, 8), ('nif', 9, 17), ('', 18, 75), ('pais', 76, 77), ('numero', 78, 92), ('nombre', 93, 132), ('clave', 133, 133), ('base', 134, 146),
                 ('', 147, 500)],
    'rectificacion': [('tipo', 1, 1), ('modelo', 2, 4), ('ejercicio', 5, 8), ('nif', 9, 17), ('', 18, 75), ('pais', 76, 77), ('numero', 78, 92), ('nombre', 93, 132), ('clave', 133, 133),
                      ('', 134, 146), ('su_ejercicio', 147, 150), ('su_periodo', 151, 152), ('base', 153, 165), ('declarada', 166, 178), ('', 179, 500)]}


@pytest.mark.parametrize('que', sorted(BOE))
def test_cada_campo_del_349_esta_donde_dice_el_boe(que):
    sitios, p = [], 1
    for nombre, largo, _ in F.REGISTROS_349[que]:
        sitios.append((nombre, p, p + largo - 1))
        p += largo
    assert sitios == BOE[que] and p == 501


def _para_el_fichero(**mas):
    return dict({'periodo': T4, 'nif': SOC, 'nombre': 'Compañía Arbea Logística, S.L.', 'telefono': '900000000', 'contacto': 'Ruiz Arbea, Ana', 'identificativo': '3492624100020',
                 'operadores': [{'pais': 'NL', 'numero': '123456789B01', 'nombre': 'Van Ejemplo Logistics B.V.', 'clave': 'S', 'base': D('1200.05')}], 'rectificaciones': []}, **mas)


def test_el_fichero_del_349_letra_a_letra():
    rec = {'pais': 'EL', 'numero': '123456789', 'nombre': 'Ελλάς', 'clave': 'E', 'periodo': '2026/2T', 'base': D('0'), 'declarada': D('77.10')}
    texto = F.fichero_349(_para_el_fichero(rectificaciones=[rec], truncado=True))
    uno, dos, tres, resto = texto.split('\r\n')
    assert resto == '' and {len(x) for x in (uno, dos, tres)} == {500} and texto.encode(F.CODIGO)
    assert uno[:57] == '13492026' + SOC + 'COMPAÑIA ARBEA LOGISTICA S L'.ljust(40) and uno[57:107] == ' 900000000' + 'RUIZ ARBEA ANA'.ljust(40)
    assert uno[107:186] == '3492624100020' + '  ' + '0' * 13 + '4T' + '000000001' + '000000000120005' + '000000001' + '0' * 15 + 'X' and not uno[186:].strip()
    assert dos[:17] == '23492026' + SOC and not dos[17:75].strip() and dos[75:146] == 'NL123456789B01   ' + 'VAN EJEMPLO LOGISTICS B V'.ljust(40) + 'S' + '0000000120005' and not dos[146:].strip()
    assert tres[75:92] == 'EL123456789      ' and tres[132:178] == 'E' + ' ' * 13 + '2026' + '2T' + '0' * 13 + '0000000007710' and not tres[178:].strip()
    x = F.leer_349(texto)
    assert x['truncado'] and x['operadores'][0]['base'] == D('1200.05') and x['rectificaciones'][0]['periodo'] == '2026/2T' and x['rectificaciones'][0]['declarada'] == D('77.10')


@pytest.mark.parametrize('cambio, dice', [
    ({'operadores': [{'pais': 'NL', 'numero': '1', 'nombre': 'Van Ejemplo', 'clave': 'S', 'base': D(-1)}]}, 'no admite importes negativos, y Van Ejemplo sale con −1,00'),
    ({'telefono': 'nueve'}, 'No cabe'), ({'identificativo': '1' * 14}, 'No cabe')])
def test_lo_que_no_cabe_en_el_fichero(cambio, dice):
    with pytest.raises(ValueError, match=dice):
        F.fichero_349(_para_el_fichero(**cambio))


def test_leer_lo_que_no_es_un_349():
    bueno = F.fichero_349(_para_el_fichero())
    for malo in ('', 'hola', bueno[:-2], bueno.replace('2349', '2347'), bueno[:60] + 'x' + bueno[61:], bueno[:530] + 'x' + bueno[531:]):
        with pytest.raises(ValueError):
            F.leer_349(malo)


# ------------------------------------------------------------------ el NIF de cada país, los períodos y los plazos
@pytest.mark.parametrize('nif, pais, sale', [
    ('FR40123456789', '', ('FR', '40123456789')), (' nl 123.456.789-B01', '', ('NL', '123456789B01')), ('GR123456789', '', ('EL', '123456789')), ('123456789', 'GR', ('EL', '123456789')),
    ('01234567890', 'IT', ('IT', '01234567890')), ('IT01234567890', 'IT', ('IT', '01234567890')), ('ATU12345678', '', ('AT', 'U12345678')), ('XI123456789', '', ('XI', '123456789')),
    ('DE12345678', '', None), ('IT0123456789', 'IT', None), ('GB123456789', '', None), ('B00000000', '', None), ('123456789', '', None), ('', 'FR', None), (None, '', None)])
def test_partir_un_nif_de_la_ue(nif, pais, sale):
    assert M.partir(nif, pais) == sale


@pytest.mark.parametrize('codigo, que', [('CE VENTA SERVICIOS', 'servicios'), ('UE COMPRA BIENES', 'bienes'), ('Adq. intracom. mercancías', 'bienes'), ('Prest. intracomunitaria', 'servicios'),
                                         ('Bienes y servicios UE', ''), ('S-ES', ''), ('UE 21 %', '')])
def test_lo_que_dice_el_nombre_de_un_codigo(codigo, que):
    assert M.objeto_por_nombre(codigo) == que


def test_cada_cuanto_se_presenta():
    v = lambda **x: {'2026/%s' % k[1:]: D(n) for k, n in x.items()}  # noqa: E731
    trimestre = [(T4, ['2026/10', '2026/11', '2026/12'], False)]
    meses = [(m, [m], False) for m in ('2026/10', '2026/11', '2026/12')]
    assert M.periodos({}, T4) == M.periodos(v(m10=50000), T4) == M.periodos(v(m10=20000, m11=30000), T4) == trimestre
    assert M.periodos(v(m10=50001), T4) == meses  # se pasa el primer mes
    assert M.periodos(v(m10=30000, m11=30000), T4) == [('2026/11', ['2026/10', '2026/11'], True), ('2026/12', ['2026/12'], False)]  # y el segundo: lleva los dos
    assert M.periodos(v(m10=30000, m12=30000), T4) == trimestre  # en el tercero ya es el trimestre entero
    assert M.periodos({'2025/12': D(50001)}, T4) == meses and M.periodos({'2025/09': D(50001)}, T4) == trimestre  # cuentan los cuatro trimestres anteriores
    assert M.periodos({'2025/10': D(30000), '2025/12': D(30000)}, T4) == meses


@pytest.mark.parametrize('periodo, dia', [
    (T4, date(2027, 2, 1)), ('2026/12', date(2027, 2, 1)), ('2026/1T', date(2026, 4, 20)), ('2026/07', date(2026, 9, 21)), ('2026/10', date(2026, 11, 20)), ('2027/4T', date(2028, 1, 31)),
    ('2024/4T', date(2025, 1, 30))])
def test_el_ultimo_dia_para_presentarlo(periodo, dia):
    assert M.plazo(periodo) == dia


def test_un_festivo_mueve_el_plazo():
    assert M.plazo('2026/10', {date(2026, 11, 20)}) == date(2026, 11, 23)
    assert M.texto_periodo('2026/3T') == '3.er trimestre de 2026' and M.texto_periodo('2026/10') == 'octubre de 2026'


# ------------------------------------------------------------------ qué va y con qué clave
def test_cada_operador_con_su_clave_y_sus_facturas(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch)
    x = una(cfg, cons)
    assert filas(x) == QUEDA and x['fuera'] == x['abonos'] == x['rectificaciones'] == x['sobran'] == []
    assert (x['operadores'], x['total'], x['ventas'], x['compras']) == (4, D('9800.50'), D('4700.50'), D(5100)) and x['periodo'] == T4 and x['coincide'] is None
    assert [(y['donde'], y['que'], y['nombre'], y['facturas']) for y in x['filas'][:2]] == [('Francia', 'Ventas de bienes', GIRONDE[0], 2), ('Países Bajos', 'Servicios prestados', DIJK[0], 1)]
    fs = M.facturas_de(cfg, cons, SOC, T4, ['E', 'FR40123456789', 'E'], HOY)
    assert [(f['numero'], f['base'], f['codigo']) for f in fs] == [('UE26-0002', D('500.50'), 'VAT_ES:CE VENTA BIENES'), ('UE26-0001', D(3000), 'VAT_ES:CE VENTA BIENES')]
    r = M.pantalla(cfg, cons, None, HOY)
    assert r['trimestre'] == T4 and r['faltan'] == ['diciembre'] and not r['terminado'] and r['plazo'] == date(2027, 2, 1) and r['quedan'] == 43 and r['sin_nada'] == []
    assert {k: (v['base'], v['operadores']) for k, v in r['sumas'].items()} == {'E': (D('3500.50'), 1), 'S': (D(1200), 1), 'A': (D(5000), 1), 'I': (D(100), 1), 'E?': (0, 0), 'R?': (0, 0)}
    assert [(c['codigo'][7:], c['objeto'], c['dicho']) for c in r['codigos']] == [('CE VENTA BIENES', 'bienes', False), ('CE VENTA SERVICIOS', 'servicios', False),
                                                                                  ('UE COMPRA SERVICIOS', 'servicios', False), ('UE COMPRA BIENES', 'bienes', False)]
    with pytest.raises(ValueError, match='no tiene operaciones'):
        una(cfg, cons, '2026/3T')


def test_si_el_codigo_no_lo_dice_en_las_ventas_lo_dice_el_sii(tmp_path, monkeypatch):
    """En las compras el SII no distingue: hay que decirlo."""
    cfg, cons = con_ue(tmp_path, monkeypatch, [venta(1, GIRONDE, 3000.0, codigo='UE-V'), venta(2, DIJK, 1200.0, clase='servicio', codigo='UE-V'), compra(1, KESSLER, 5000.0, codigo='UE-C')])
    x = una(cfg, cons)
    assert [(c, op) for c, op, _ in filas(x)] == [('E', 'FR40123456789'), ('S', 'NL123456789B01'), ('', 'DE123456789')]
    assert (x['fichero'], x['motivo']) == ('no', 'Falta decir si lo de Kessler Fördertechnik GmbH son bienes o servicios.')
    r = M.pantalla(cfg, cons, None, HOY)
    assert r['sumas']['R?'] == {'base': D(5000), 'operadores': 1} and r['declaraciones'][0]['compras'] == 5000
    assert [(c['libro'], c['objeto'], c['de_las_dos']) for c in r['codigos']] == [('E', 'bienes', True), ('R', '', False)]
    M.poner_objeto(cfg, r['codigos'][0]['clave'], 'servicios')  # si se dice, vale para todas
    assert [c for c, _, _ in filas(una(cfg, cons))] == ['S', 'S', ''] and M.pantalla(cfg, cons, None, HOY)['codigos'][0]['dicho']
    M.poner_objeto(cfg, r['codigos'][0]['clave'], '')
    codigo = next(c['clave'] for c in r['codigos'] if c['libro'] == 'R')
    M.poner_objeto(cfg, codigo, 'servicios')
    assert filas(una(cfg, cons))[2][:2] == ('I', 'DE123456789')
    M.poner_objeto(cfg, codigo, 'bienes')
    assert filas(una(cfg, cons))[2][:2] == ('A', 'DE123456789') and una(cfg, cons)['fichero'] == 'falta'
    M.poner_objeto(cfg, codigo, '')
    assert filas(una(cfg, cons))[2][0] == '' and M.leer(cfg)['objetos'] == {}
    with pytest.raises(ValueError, match='bienes o de servicios'):
        M.poner_objeto(cfg, codigo, 'cosas')


def test_la_clave_de_un_operador_se_puede_cambiar(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch)
    pon = lambda clave, nueva, nif='NL123456789B01', libro='E': M.poner_clave(cfg, cons, SOC, T4, [libro, nif, clave], nueva, hoy=HOY)  # noqa: E731
    pon('S', 'E')
    assert filas(una(cfg, cons))[1] == ('E', 'NL123456789B01', D(1200))
    pon('E', M.FUERA)
    x = una(cfg, cons)
    assert len(x['filas']) == 3 and filas(x, 'fuera') == [('-', 'NL123456789B01', D(1200))] and x['fuera'][0]['sale'] == 'S'
    pon(M.FUERA, '')
    assert filas(una(cfg, cons)) == QUEDA and M.leer(cfg)['claves'] == {}
    for mal in [('S', 'A'), ('S', 'X'), ('E', 'S'), ('S', 'E', 'FR40123456789'), ('S', 'I', 'NL123456789B01', 'R')]:  # una clave de las compras, una que no es, y filas que no hay
        with pytest.raises(ValueError, match='clave de ese operador'):
            pon(*mal)
    with pytest.raises(ValueError, match='no tiene operaciones'):
        M.poner_clave(cfg, cons, 'B00000000', T4, ['E', 'NL123456789B01', 'S'], 'E', hoy=HOY)


def test_la_clave_de_una_sola_factura(tmp_path, monkeypatch):
    """A un mismo proveedor, y con el mismo código de IVA, se le compran unas veces bienes y otras servicios: la clave de una factura vale solo para ella."""
    de = lambda i, que, base, dia: dict(compra(i, KESSLER, base, dia, codigo='UE COMPRA SERVICIOS'), que=que)  # noqa: E731
    cfg, cons = con_ue(tmp_path, monkeypatch, [de(1, 'Filtros de manga', 700.0, date(2026, 11, 13)), de(2, 'Revisión anual', 200.0, date(2026, 11, 20)), de(3, 'Viaje del técnico', 90.0, date(2026, 8, 20)),
                                               venta(1, GIRONDE, 10.0)])
    T3, KE = '2026/3T', 'DE123456789'
    ve = lambda clave, t=T4: M.facturas_de(cfg, cons, SOC, t, ['R', KE, clave], HOY)  # noqa: E731
    pon = lambda clave, nueva, factura='', t=T4: M.poner_clave(cfg, cons, SOC, t, ['R', KE, clave], nueva, factura, HOY)  # noqa: E731
    suyo = lambda t=T4: [(c, b) for c, op, b in filas(una(cfg, cons, t)) if op == KE]  # noqa: E731
    assert [(f['que'], f['clave'], f['aparte']) for f in ve('I')] == [('Filtros de manga', 'I', False), ('Revisión anual', 'I', False)] and suyo(T3) == [('I', D(90))]
    filtros = ve('I')[0]['id']
    pon('I', 'A', filtros)
    assert suyo() == [('A', D(700)), ('I', D(200))] and suyo(T3) == [('I', D(90))] and [(f['que'], f['aparte']) for f in ve('A')] == [('Filtros de manga', True)]
    assert M.leer(cfg)['claves'] == {} and list(M.leer(cfg)['facturas'].values()) == ['A']
    pon('A', M.FUERA)  # su fila solo tiene esa factura: cambia ella y nada más
    assert suyo() == [('I', D(200))] and suyo(T3) == [('I', D(90))] and filas(una(cfg, cons), 'fuera') == [('-', KE, D(700))] and M.leer(cfg)['claves'] == {}
    pon(M.FUERA, 'A')
    pon('I', 'A')  # la del operador, en todos los trimestres: la que llevaba la suya se queda igual, y ya no hace falta
    assert suyo() == [('A', D(900))] and suyo(T3) == [('A', D(90))]
    pon('A', 'I')  # una fila con las dos cosas: cambian todas y nada se queda apuntado
    assert suyo() == [('I', D(900))] and suyo(T3) == [('I', D(90))] and M.leer(cfg)['claves'] == M.leer(cfg)['facturas'] == {}
    pon('I', 'A', filtros)
    pon('A', 'I', filtros)
    assert suyo() == [('I', D(900))] and M.leer(cfg)['facturas'] == {}
    with pytest.raises(ValueError, match='clave de ese operador'):
        pon('I', 'A', 'otra factura')


def test_lo_de_la_ue_con_un_codigo_que_no_lo_es_se_queda_fuera_pero_se_dice(tmp_path, monkeypatch):
    """Una compra con inversión del sujeto pasivo a quien tiene un NIF de la UE. La de un proveedor de aquí no tiene nada que ver."""
    isp = compra(9, CLOUD, 40.0, clase='isp', codigo='INT IMPORT SERVICIOS')
    cfg, cons = con_ue(tmp_path, monkeypatch, [compra(1, KESSLER, 5000.0), isp, compra(8, B.ALBARRACIN, 800.0, clase='isp', codigo='ISP')])
    V_codigos(cfg, cons, 'IMPORT', 'isp')
    x = una(cfg, cons)
    assert filas(x) == [('A', 'DE123456789', D(5000))] and filas(x, 'fuera') == [('-', 'IE1234567AB', D(40))]
    assert M.pantalla(cfg, cons, None, HOY)['declaraciones'][0]['fuera'] == [{'nombre': CLOUD[0], 'base': D(40)}]
    M.poner_clave(cfg, cons, SOC, T4, ['R', 'IE1234567AB', '-'], 'I', hoy=HOY)
    x = una(cfg, cons)
    assert filas(x) == [('A', 'DE123456789', D(5000)), ('I', 'IE1234567AB', D(40))] and not x['fuera'] and not M.pantalla(cfg, cons, None, HOY)['declaraciones'][0]['fuera']


def V_codigos(cfg, cons, trozo, concepto):
    from controlsii import iva as V
    V.confirmar(cfg, [{'clave': x['clave'], 'codigo': x['codigo'], 'concepto': concepto, 'tipo': 21} for x in V.lista_reparto(cfg, cons)['filas'] if trozo in x['codigo']])


def test_solo_hay_algo_que_se_queda_fuera(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, [compra(9, CLOUD, 40.0, clase='isp', codigo='INT IMPORT SERVICIOS')])
    V_codigos(cfg, cons, 'IMPORT', 'isp')
    r = M.pantalla(cfg, cons, None, HOY)
    assert r['declaraciones'] == [] and [x['fuera'][0]['nombre'] for x in r['fuera']] == [CLOUD[0]] and r['sin_nada'] == [B.SOC['nombre']]


def test_un_nif_sin_las_letras_del_pais_las_toma_del_sii(tmp_path, monkeypatch):
    italia = ('Esempio S.p.A.', 'IT12345678901', 'IT')
    fs = [venta(1, italia, 100.0), compra(1, ('Beispiel GmbH', 'DE1234', 'DE'), 50.0)]
    cfg, cons = con_ue(tmp_path, monkeypatch, fs)
    carpeta = os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])
    for f in os.listdir(carpeta):  # el programa contable lo escribe sin ellas
        with open(os.path.join(carpeta, f), encoding='utf-8-sig') as g:
            t = g.read().replace('IT12345678901', '12345678901')
        with open(os.path.join(carpeta, f), 'w', encoding='utf-8-sig') as g:
            g.write(t)
    x = una(cfg, cons)
    assert filas(x) == [('E', 'IT12345678901', D(100)), ('A', '?DE1234', D(50))]
    assert x['motivo'] == 'Falta el NIF-IVA de Beispiel GmbH.'
    with pytest.raises(ValueError, match='FR40123456789'):
        M.poner_operador(cfg, ['?DE1234'], 'DE12345')
    M.poner_operador(cfg, [x['filas'][1]['de'][0][0]], 'de 123 456 789')
    x = una(cfg, cons)
    assert filas(x)[1] == ('A', 'DE123456789', D(50)) and x['fichero'] == 'falta'
    M.poner_operador(cfg, [x['filas'][1]['de'][0][0]], '')
    assert filas(una(cfg, cons))[1][1] == '?DE1234'


def test_los_servicios_con_irlanda_del_norte_no_van(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, [venta(1, ('Belfast Ltd', 'XI123456789', 'XI'), 100.0), compra(1, ('Belfast Ltd', 'XI123456789', 'XI'), 7.0, codigo='UE COMPRA SERVICIOS')])
    assert una(cfg, cons)['motivo'] == 'Los servicios con Irlanda del Norte no van en el 349, y hay de Belfast Ltd.'


# ------------------------------------------------------------------ los abonos
def test_un_abono_resta_en_su_trimestre_o_corrige_otro(tmp_path, monkeypatch):
    abono = venta(9, GIRONDE, -500.0, date(2026, 11, 20))
    cfg, cons = con_ue(tmp_path, monkeypatch, [venta(1, GIRONDE, 3000.0), venta(2, GIRONDE, 800.0, date(2026, 5, 5)), abono])
    x = una(cfg, cons)
    assert filas(x) == [('E', 'FR40123456789', D(2500))] and len(x['abonos']) == 1 and x['abonos'][0]['corrige'] == '' and x['fichero'] == 'falta'
    assert [p for p, _ in x['anteriores']][:3] == ['2026/3T', '2026/2T', '2026/1T'] and x['anteriores'][1][1] == '2.º trimestre de 2026'
    de_su_fila = lambda: [f['numero'] for f in M.facturas_de(cfg, cons, SOC, T4, ['E', 'FR40123456789', 'E'], HOY)]  # noqa: E731
    assert de_su_fila() == ['UE26-0001', 'UE26-0009']
    M.poner_abono(cfg, x['abonos'][0]['factura'], '2026/2T')
    assert de_su_fila() == ['UE26-0001']  # las que suman el importe de su fila: el abono ya va aparte
    x = una(cfg, cons)
    r = x['rectificaciones'][0]
    assert filas(x) == [('E', 'FR40123456789', D(3000))] and (r['periodo'], r['declarada'], r['origen'], r['base'], r['clave']) == ('2026/2T', D(800), 'libro', D(300), 'E') and x['total_rectificado'] == 300
    assert M.generar(cfg, cons, T4, HOY)['hechos'] == 1
    y = leido(cfg)
    assert [(z['base'], z['declarada'], z['periodo'], z['numero']) for z in y['rectificaciones']] == [(D(300), D(800), '2026/2T', '40123456789')] and y['importe'] == 3000 and y['importe_rectificado'] == 300
    wb = openpyxl.load_workbook(M.escribir_excel(cfg, cons, T4, HOY))
    assert wb.sheetnames == ['Operadores', 'Rectificaciones', 'Facturas'] and ('E', '2026-2T', 800, 300) in [f[-4:] for f in datos(wb['Rectificaciones'])]
    assert [(f[2], f[-2], f[-1]) for f in datos(wb['Facturas'])] == [('UE26-0001', 3000, None), ('UE26-0009', -500, '2026-2T')]
    # si hay PDF, manda lo que se declaró
    M.anadir(cfg, [pdf(tmp_path, [('FR', '40123456789', 'GIRONDE', 'E', 790.0)], '2026/2T')])
    r = una(cfg, cons)['rectificaciones'][0]
    assert (r['declarada'], r['origen'], r['base']) == (D(790), 'pdf', D(290))
    M.poner_abono(cfg, x['abonos'][0]['factura'], '')
    assert filas(una(cfg, cons)) == [('E', 'FR40123456789', D(2500))] and M.leer(cfg)['abonos'] == {}


def test_un_abono_de_un_periodo_que_no_se_conoce(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, [compra(1, KESSLER, 5000.0), compra(2, KESSLER, -700.0, date(2026, 11, 25))])
    k = una(cfg, cons)['abonos'][0]['factura']
    M.poner_abono(cfg, k, '2025/4T')
    assert (una(cfg, cons)['fichero'], una(cfg, cons)['motivo']) == ('no', 'Falta decir lo que se declaró en el período que corrige un abono.')
    M.poner_abono(cfg, k, '2025/4T', '600')
    assert una(cfg, cons)['motivo'] == 'Un abono pasa de lo que se declaró en el período que corrige.'
    M.poner_abono(cfg, k, '2025/4T', '1.000,50')
    r = una(cfg, cons)['rectificaciones'][0]
    assert (r['base'], r['origen']) == (D('300.50'), 'a_mano') and una(cfg, cons)['fichero'] == 'falta'
    for mal in [('2025/5T', ''), ('ayer', ''), ('2025/4T', 'mucho'), ('2025/4T', '-3')]:
        with pytest.raises(ValueError):
            M.poner_abono(cfg, k, *mal)


def test_un_trimestre_con_mas_abonos_que_facturas(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, [compra(1, KESSLER, 100.0), compra(2, KESSLER, -700.0, date(2026, 11, 25))])
    assert una(cfg, cons)['motivo'] == 'Los abonos de Kessler Fördertechnik GmbH pasan de lo del período: di de cuál es la factura que corrigen.'
    cfg, cons = con_ue(tmp_path / 'otra', monkeypatch, [compra(1, KESSLER, 100.0), compra(2, KESSLER, -100.0, date(2026, 11, 25))])
    assert una(cfg, cons)['motivo'] == 'No hay nada que declarar.' and una(cfg, cons)['operadores'] == 0


# ------------------------------------------------------------------ el fichero de una sociedad
def test_preparar_el_fichero(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, contacto=False)
    assert una(cfg, cons)['motivo'] == 'Falta la persona de contacto.'
    with pytest.raises(ValueError, match='persona de contacto'):
        M.generar(cfg, cons, T4, HOY)
    for mal in [('123', 'Ana'), ('900000000', ''), ('', 'Ana')]:
        with pytest.raises(ValueError, match='nueve cifras'):
            M.poner_contacto(cfg, *mal)
    M.poner_contacto(cfg, '+34 900 000 000', 'Ruiz Arbea, Ana')
    assert una(cfg, cons)['fichero'] == 'falta'
    assert M.generar(cfg, cons, T4, HOY) == {'carpeta': os.path.join(cfg['rutas']['informes'], '349 de 2026-4T'), 'hechos': 1, 'mal': []}
    y = leido(cfg)
    assert (y['nif'], y['periodo'], y['telefono'], y['contacto'], y['operadores'][0]['clave'], len(y['operadores']), y['importe']) == (
        SOC, T4, '900000000', 'RUIZ ARBEA ANA', 'E', 4, D('9800.50'))
    assert y['identificativo'].startswith('3492624') and len(y['identificativo']) == 13 and not y['truncado']
    assert una(cfg, cons)['fichero'] == 'hecho'
    M.poner_clave(cfg, cons, SOC, T4, ['E', 'NL123456789B01', 'S'], 'E', hoy=HOY)
    assert una(cfg, cons)['fichero'] == 'viejo'
    M.poner_contacto(cfg, '', '')
    assert M.leer(cfg)['contacto'] == {}
    with pytest.raises(ValueError):  # ya no se puede hacer: el que había tampoco vale
        M.generar(cfg, cons, T4, HOY)
    assert os.listdir(os.path.join(cfg['rutas']['informes'], '349 de 2026-4T')) == []
    with pytest.raises(ValueError, match='ya no hay nada de ese trimestre'):
        M.generar(cfg, cons, '2020/1T', HOY)


def test_la_persona_de_contacto_de_cada_sociedad(tmp_path, monkeypatch):
    otra = {'nif': B.cif('B', '0010003'), 'nombre': 'Arbea Distribución, S.L.', 'carpeta': '03. DISTRIBUCION'}
    cfg, cons = con_ue(tmp_path, monkeypatch, contacto=False, sociedades=[dict(B.SOC), otra])
    t = lambda: M.Trimestre(cfg, cons, T4, HOY)  # noqa: E731
    assert t().contactos([SOC, otra['nif']]) == t().contactos([]) == {} and M.pantalla(cfg, cons, T4, HOY)['contacto'] == {}
    M.anadir(cfg, [pdf(tmp_path, PRESENTADO, '2026/1T', just='3490000000001')])  # solo de una: vale también para la otra
    assert t().contactos([SOC, otra['nif']]) == {'telefono': '900000000', 'nombre': 'RUIZ ARBEA ANA'}
    M.anadir(cfg, [pdf(tmp_path, PRESENTADO, '2026/1T', just='3490000000002', nif=otra['nif'], telefono='911111111', contacto='OTRA PERSONA')])
    assert t().contactos([SOC, otra['nif']]) == {'varias': True} and t().contacto(SOC)['nombre'] == 'RUIZ ARBEA ANA' and t().contacto(otra['nif'])['nombre'] == 'OTRA PERSONA'
    M.poner_contacto(cfg, **DATOS)
    assert t().contactos([SOC, otra['nif']]) == DATOS


def test_quien_pasa_de_50000_lo_presenta_cada_mes(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, [venta(1, GIRONDE, 30000.0, date(2026, 10, 5)), venta(2, GIRONDE, 30000.0)])
    xs = M.pantalla(cfg, cons, None, HOY)['declaraciones']
    assert [(x['periodo'], x['ventas'], x['truncado']) for x in xs] == [('2026/11', D(60000), True)]  # el segundo mes lleva también el primero
    M.generar(cfg, cons, T4, HOY)
    y = leido(cfg, '349 2026-11 - Arbea Logística, S.L.349')
    assert y['periodo'] == '2026/11' and y['truncado'] and y['importe'] == 60000 and y['identificativo'].startswith('3492611')
    cfg, cons = con_ue(tmp_path / 'otra', monkeypatch, [venta(1, GIRONDE, 60000.0, date(2026, 10, 5)), venta(2, GIRONDE, -100.0)])
    xs = M.pantalla(cfg, cons, None, HOY)['declaraciones']
    assert [(x['periodo'], x['ventas'], x['fichero']) for x in xs] == [('2026/10', D(60000), 'falta'), ('2026/11', D(-100), 'no')]
    assert [p for p, _ in una(cfg, cons, '2026/11')['anteriores']][:2] == ['2026/10', '2026/3T']  # el abono de noviembre puede ser de octubre
    M.poner_abono(cfg, una(cfg, cons, '2026/11')['abonos'][0]['factura'], '2026/10')
    r = una(cfg, cons, '2026/11')['rectificaciones'][0]
    assert (r['declarada'], r['base'], r['periodo']) == (D(60000), D(59900), '2026/10') and M.generar(cfg, cons, T4, HOY)['hechos'] == 2


# ------------------------------------------------------------------ lo presentado
def test_leer_el_pdf_de_un_349(tmp_path):
    muchos = [('PT', '%09d' % i, 'EMPRESA %d LDA' % i, 'A', 10 + i) for i in range(11)]
    rec = [('FR', '40123456789', 'GIRONDE', 'E', '2025/4T', 100.0, 120.0), ('IE', '1234567AB', 'NUBE', 'I', '2026/1T', 0.0, 33.33)]
    x = presentados.leer_349(pdf(tmp_path, muchos, rectificaciones=rec, just='3490000000009'))
    assert (x['periodo'], x['nif'], x['nombre'], x['justificante'], x['telefono'], x['contacto'], x['complementaria']) == (T4, SOC, 'ARBEA LOGISTICA SL', '3490000000009', '900000000', 'RUIZ ARBEA ANA', False)
    assert x['cuando'].isoformat() == '2027-01-15T10:15:00' and len(x['operadores']) == 11 and x['operadores'][10] == {
        'pais': 'PT', 'numero': '000000010', 'nombre': 'EMPRESA 10 LDA', 'clave': 'A', 'base': D(20)}
    assert [(r['numero'], r['periodo'], r['base'], r['declarada']) for r in x['rectificaciones']] == [('40123456789', '2025/4T', D(100), D(120)), ('1234567AB', '2026/1T', D(0), D('33.33'))]
    assert presentados.leer_349(pdf(tmp_path, PRESENTADO, '2022/04', antiguo=True, complementaria=True))['periodo'] == '2022/04'  # un mes que es también el número de una casilla
    assert presentados.leer_349(pdf(tmp_path, PRESENTADO, '2022/04', antiguo=True, complementaria=True))['complementaria']


def test_un_pdf_que_no_vale(tmp_path):
    with pytest.raises(leer_pdf.NoSeLee, match='No es el PDF de un 349'):
        presentados.leer_349(Q.modelo_322(str(tmp_path / 'a.pdf'), '2026/11', SOC, 'ARBEA', {}))
    with pytest.raises(leer_pdf.NoSeLee, match='no suma lo que dice su resumen'):
        presentados.leer_349(pdf(tmp_path, PRESENTADO, resumen=(4, 1.0)))
    with pytest.raises(leer_pdf.NoSeLee, match='no suma'):
        presentados.leer_349(pdf(tmp_path, PRESENTADO, resumen=(5, 9800.5)))


def test_lo_presentado_coincide(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, contacto=False)
    assert M.anadir(cfg, [pdf(tmp_path, PRESENTADO)]) == {'leidos': [{'nif': SOC, 'periodo': T4}], 'mal': []}
    x = una(cfg, cons)
    assert x['coincide'] and x['fichero'] == 'presentado' and {y['es'] for y in x['filas']} == {'igual'} and x['presentado'] == {'justificante': '3490000000001', 'cuando': '15/01/2027'}
    assert x['contacto'] == {'telefono': '900000000', 'nombre': 'RUIZ ARBEA ANA'}  # y del PDF sale también la persona de contacto
    with pytest.raises(ValueError, match='ya presentados'):
        M.generar(cfg, cons, T4, HOY)


def test_lo_presentado_no_coincide(tmp_path, monkeypatch):
    """Un servicio con la clave de los bienes, otro importe, uno que falta y otro que sobra: se corrige presentándolo entero otra vez."""
    cfg, cons = con_ue(tmp_path, monkeypatch)
    otro = [PRESENTADO[0][:4] + (3000.0,), PRESENTADO[1][:3] + ('E', 1200), PRESENTADO[2], ('PT', '123456789', 'SOBRA LDA', 'T', 9.0)]
    M.anadir(cfg, [pdf(tmp_path, otro)])
    x = una(cfg, cons)
    assert [(y['op'][:2], y['es'], y['presentado'], y['otra']) for y in x['filas']] == [
        ('FR', 'importe', D(3000), ''), ('NL', 'clave', D(1200), 'E'), ('DE', 'igual', D(5000), ''), ('IE', 'falta', None, '')]
    assert [(y['op'], y['clave'], y['que'], y['base']) for y in x['sobran']] == [('PT123456789', 'T', 'Operación triangular', D(9))] and x['coincide'] is False and x['fichero'] == 'falta'
    r = M.pantalla(cfg, cons, None, HOY)['declaraciones'][0]
    assert (r['distintas'], r['claves']) == (4, 1)
    M.generar_uno(cfg, cons, SOC, T4, HOY)
    y = leido(cfg, NOMBRE + ' - corregido.349')
    assert y['importe'] == D('9800.50') and [o['clave'] for o in y['operadores']] == list('ESAI') and y['identificativo'].endswith('1') and una(cfg, cons)['fichero'] == 'hecho'
    M.anadir(cfg, [pdf(tmp_path, PRESENTADO, just='3490000000002', cuando='20-01-2027 a las 09:00:00')])  # el que lo sustituye
    assert una(cfg, cons)['coincide'] and M.leer(cfg)['presentados'][SOC + '|' + T4]['veces'] == 2


def test_de_varios_pdf_vale_el_ultimo_y_uno_complementario_se_suma(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch)
    viejo = pdf(tmp_path, PRESENTADO[:1], just='3490000000001', cuando='10-01-2027 a las 09:00:00')
    nuevo = pdf(tmp_path, PRESENTADO[:3], just='3490000000002', cuando='12-01-2027 a las 09:00:00')
    M.anadir(cfg, [nuevo, viejo])
    guardado = lambda: M.leer(cfg)['presentados'][SOC + '|' + T4]  # noqa: E731
    assert guardado()['justificante'] == '3490000000002' and len(guardado()['operadores']) == 3
    M.anadir(cfg, [viejo, nuevo])
    assert guardado()['justificante'] == '3490000000002' and len(guardado()['operadores']) == 3  # otra vez los mismos: nada cambia
    M.anadir(cfg, [pdf(tmp_path, PRESENTADO[3:], just='3490000000003', cuando='13-01-2027 a las 09:00:00', complementaria=True)])
    assert len(guardado()['operadores']) == 4 and una(cfg, cons)['coincide']


def test_los_pdf_de_otros_y_los_que_no_se_leen(tmp_path, monkeypatch):
    cfg, _ = con_ue(tmp_path, monkeypatch)
    malo = tmp_path / 'roto.pdf'
    malo.write_bytes(b'esto no es un PDF')
    r = M.anadir(cfg, [pdf(tmp_path, PRESENTADO, nif='B00099999'), str(malo), str(tmp_path / 'no-esta.pdf')])
    assert r['leidos'] == [] and [x['motivo'] for x in r['mal']] == ['Es de ARBEA LOGISTICA SL, que no está entre tus sociedades.', 'No es un PDF.', 'No se ha podido abrir.']
    assert not os.path.exists(E.ruta(cfg, M.FICHERO)) or M.leer(cfg)['presentados'] == {}
    antes = 'B00077777'
    cfg['sociedades'][0]['nif_anteriores'] = [antes]
    monkeypatch.setattr(C, 'nif_anteriores', lambda c: {antes: SOC})  # una sociedad que cambió de NIF
    assert M.anadir(cfg, [pdf(tmp_path, PRESENTADO, nif=antes)])['leidos'] == [{'nif': SOC, 'periodo': T4}]


def test_rectificaciones_presentadas(tmp_path, monkeypatch):
    abono = venta(9, GIRONDE, -500.0, date(2026, 11, 20))
    cfg, cons = con_ue(tmp_path, monkeypatch, [venta(1, GIRONDE, 3000.0), venta(2, GIRONDE, 800.0, date(2026, 5, 5)), abono])
    M.poner_abono(cfg, una(cfg, cons)['abonos'][0]['factura'], '2026/2T')
    rec = [('FR', '40123456789', 'GIRONDE', 'E', '2026/2T', 300.0, 800.0)]
    M.anadir(cfg, [pdf(tmp_path, [('FR', '40123456789', 'GIRONDE', 'E', 3000.0)], rectificaciones=rec)])
    assert una(cfg, cons)['coincide']
    M.poner_abono(cfg, una(cfg, cons)['abonos'][0]['factura'], '')
    assert not una(cfg, cons)['coincide']


# ------------------------------------------------------------------ lo que se guarda, el Excel y la ventana
def test_un_fichero_que_no_se_lee_no_se_pisa(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, contacto=False)
    os.makedirs(E.carpeta(cfg), exist_ok=True)
    for malo in ('{roto', '[]', '{"claves": 3}'):
        with open(E.ruta(cfg, M.FICHERO), 'w', encoding='utf-8') as f:
            f.write(malo)
        with pytest.raises(ValueError, match='No se puede leer el fichero del 349'):
            M.poner_contacto(cfg, **DATOS)
        with open(E.ruta(cfg, M.FICHERO), encoding='utf-8') as f:
            assert f.read() == malo


def datos(hoja):
    """Las filas de una hoja del Excel que llevan una sociedad: ni el título ni la cabecera ni el total."""
    return [f for f in hoja.iter_rows(values_only=True) if B.SOC['nombre'] in f]


def test_el_excel_del_349(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, [*UE[:-1], dict(UE[-1], que='Alojamiento de la web'), compra(9, KESSLER, 1.0, codigo='UE-C')])
    M.anadir(cfg, [pdf(tmp_path, [*PRESENTADO[:3], ('IE', '1234567AB', 'NUBE FICTICIA LTD', 'A', 100)])])
    wb = openpyxl.load_workbook(M.escribir_excel(cfg, cons, T4, HOY))
    assert wb.sheetnames == ['Operadores', 'Facturas']  # sin rectificaciones no lleva su hoja
    assert [f[-9:] for f in datos(wb['Operadores'])] == [
        ('4T', GIRONDE[0], 'FR', '40123456789', 'E', 'Ventas de bienes', 3500.5, 3500.5, None), ('4T', DIJK[0], 'NL', '123456789B01', 'S', 'Servicios prestados', 1200, 1200, None),
        ('4T', KESSLER[0], 'DE', '123456789', 'A', 'Compras de bienes', 5000, 5000, None), ('4T', CLOUD[0], 'IE', '1234567AB', 'I', 'Servicios recibidos', 100, 100, 'A'),
        ('4T', KESSLER[0], 'DE', '123456789', None, 'Por decir', 1, None, None)]
    fs = datos(wb['Facturas'])
    assert len(fs) == 7 and [(f[-5], f[-4], f[-2]) for f in fs if CLOUD[0] in f] == [('I', 'Alojamiento de la web', 0.01), ('I', None, 99.99)]
    otro = montar(tmp_path / 'otro', monkeypatch, facturas=[f for f in B.FACTURAS if f['id'] in ('E1', 'R1')])
    with pytest.raises(ValueError, match='no hay operaciones con la UE'):
        M.escribir_excel(*otro, T4, HOY)


def test_lo_que_pide_la_ventana(tmp_path, monkeypatch):
    cfg, cons = con_ue(tmp_path, monkeypatch, contacto=False)
    a = A.Api()
    r = a.trimestre349()
    assert r['ok'] and r['puede'] and r['trimestre'] == T4 and r['declaraciones'][0]['operadores'] == 4 and r['plazo'] == '01/02/2027' and json.dumps(r)
    f = a.sociedad349(SOC, T4)
    assert f['ok'] and f['filas'][0]['base'] == 3500.5 and json.dumps(f) and a.sociedad349('X', T4) == {'ok': False, 'mensaje': 'Esa sociedad no tiene operaciones con la UE en ese período.'}
    assert a.sociedad349(SOC, 'ayer')['mensaje'] == 'Elige la sociedad y el período.'
    assert a.facturas349(SOC, T4, ['E', 'FR40123456789', 'E'])['n'] == 2
    assert a.ficheros349(T4) == {'ok': False, 'mensaje': 'Falta la persona de contacto.'} and a.contacto349('900000000', 'Ana')['ok']
    assert a.ficheros349(T4)['hechos'] == 1 and a.ficheros349('', SOC, T4)['ok'] and a.excel349(T4)['ruta'].endswith('.xlsx')
    assert a.clave349(SOC, T4, ['E', 'NL123456789B01', 'S'], 'E')['ok'] and a.sociedad349(SOC, T4)['filas'][1]['clave'] == 'E'
    x = a.facturas349(SOC, T4, ['E', 'FR40123456789', 'E'])['facturas'][0]
    assert a.clave349(SOC, T4, ['E', 'FR40123456789', 'E'], 'S', x['id'])['ok'] and a.facturas349(SOC, T4, ['E', 'FR40123456789', 'S'])['facturas'] == [dict(x, clave='S', aparte=True)]
    assert a.objeto349('x', 'bienes')['ok'] and a.operador349(['?X'], 'FR40123456789')['ok'] and not a.operador349(['?X'], 'FR4')['ok'] and a.abono349('f', '2026/3T')['ok']
    assert a.pdf349() == {'ok': True, 'leidos': [], 'mal': []}
    monkeypatch.setattr(a, '_elegir_pdf', lambda: [pdf(tmp_path, PRESENTADO)])
    assert a.pdf349()['leidos'] == [{'nif': SOC, 'periodo': T4}] and a.trimestre349(T4)['declaraciones'][0]['presentado']['justificante'] == '3490000000001'


def test_sin_libros(tmp_path, monkeypatch):
    cfg, cons = montar(tmp_path, monkeypatch, facturas=[], compara=False)
    assert M.pantalla(cfg, cons, None, HOY) == {'trimestres': []}
    with pytest.raises(ValueError, match='ya no hay nada'):
        M.generar(cfg, cons, T4, HOY)
