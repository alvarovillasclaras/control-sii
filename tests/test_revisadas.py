"""Marcar como revisadas las facturas de la comparación: dejan de contar, siguen marcadas en la comparación siguiente y
vuelven a salir si les pasa otra cosa o cambia un importe. Datos inventados."""
import json
import os
from datetime import date

import openpyxl
import pytest

import libros_erp as B
from controlsii import comparar as CMP
from controlsii import config as C
from controlsii import equipo as E
from controlsii import informe as INF
from controlsii import notificar as N
from controlsii import panel as PA
from controlsii import revisadas as R
from controlsii.ventana import api as A
from test_comparar import NORTE, _f, _listado, _proveedores, cfg, persona  # noqa: F401  (cfg y persona son fixtures)

# en el libro y no en el SII: una factura con su abono, de noviembre, y otra de anteayer. V-2, con otro importe
EN_LOS_DOS = [_f('E', 'V-1', 11, 2, 100), _f('E', 'V-3', 11, 4, 300)]
ABONADA, ABONO, RECIENTE = _f('E', 'V-9', 11, 3, 1000), _f('E', 'V-10', 11, 5, -1000), _f('E', 'V-20', 12, 14, 50)
V2, V2_SII, SOLO_SII = _f('E', 'V-2', 11, 3, 210), _f('E', 'V-2', 11, 3, 200), _f('E', 'S-1', 11, 6, 70)
LIBRO = EN_LOS_DOS + [V2, ABONADA, ABONO, RECIENTE]


@pytest.fixture
def ventana(cfg, persona, monkeypatch, tmp_path):  # noqa: F811
    """La ventana, con una comparación ya hecha."""
    monkeypatch.setenv('SII_CONFIG', str(tmp_path / 'config.json'))
    monkeypatch.setattr(E, 'quien', lambda: {'pc': 'PC-ANA', 'usuario': 'Ana'})
    C.guardar(cfg)
    _proveedores(B.escribir_sii(cfg['rutas']['descargas_aeat'], [(NORTE, EN_LOS_DOS + [V2_SII, SOLO_SII])]))
    _listado(cfg, NORTE, 'ventas.csv', LIBRO)
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0
    return A.Api()


def _claves(c, *numeros):
    return [x['clave'] for x in c['incidencias'] if x['numero'] in numeros]


def _una(c, numero):
    return next(x for x in c['incidencias'] if x['numero'] == numero)


def test_lo_revisado_deja_de_contar_y_se_puede_deshacer(ventana):
    c = ventana.comparacion()
    assert c['marcar'] and not c['antigua'] and c['revisadas'] == {}
    antes = {k: c['totales'][k] for k in ('fuera_de_plazo', 'importe_distinto', 'pendientes_en_plazo', 'solo_en_sii',
                                          'proveedores_no_tenemos', 'importe_proveedores_no_tenemos')}
    assert antes == {'fuera_de_plazo': 2, 'importe_distinto': 1, 'pendientes_en_plazo': 1, 'solo_en_sii': 1,
                     'proveedores_no_tenemos': 3, 'importe_proveedores_no_tenemos': 266.64}
    r = ventana.marcar_revisadas(_claves(c, 'V-9', 'V-10'), True, '  Se anulan   entre sí ')
    assert r['ok'] and r['totales']['fuera_de_plazo'] == 0 and r['revisadas'] == {'fuera_de_plazo': 2}
    assert [m['nota'] for m in r['marcas'].values()] == ['Se anulan entre sí'] * 2
    ventana.marcar_revisadas(_claves(c, 'Q-1'))
    c = ventana.comparacion()
    assert c['totales']['proveedores_no_tenemos'] == 2 and c['totales']['importe_proveedores_no_tenemos'] == 188.87
    assert c['totales']['facturas'] == 6 and c['totales']['ok'] == 2  # lo comparado y lo correcto no cambian
    assert _una(c, 'V-9')['revisada']['usuario'] == 'Ana' and len(_una(c, 'V-9')['revisada']['fecha']) == 10
    assert 'revisada' not in _una(c, 'V-2') and 'cambio' not in _una(c, 'V-2')
    # cambiar solo la nota no pierde la marca; quitarla lo deja como estaba
    r = ventana.marcar_revisadas(_claves(c, 'V-9'), True, '')
    assert r['revisadas']['fuera_de_plazo'] == 2 and r['marcas'][_claves(c, 'V-9')[0]]['nota'] == ''
    r = ventana.marcar_revisadas(_claves(c, 'V-9', 'V-10', 'Q-1'), False)
    assert {k: r['totales'][k] for k in antes} == antes and r['revisadas'] == {} and r['marcas'] == {}
    json.dumps(r)


def test_la_marca_sigue_en_la_siguiente_comparacion(ventana, cfg, persona):  # noqa: F811
    c = ventana.comparacion()
    ventana.marcar_revisadas(_claves(c, 'V-9', 'V-10'), True, 'Se anulan')
    ventana.marcar_revisadas(_claves(c, 'V-2'))
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0
    # el aviso de Windows y la consola usan este resumen: sin lo revisado
    assert CMP.ultimo['totales']['fuera_de_plazo'] == 0 == CMP.ultimo['totales']['importe_distinto']
    assert R.cuantas(CMP.ultimo) == 3
    c = ventana.comparacion()
    assert c['revisadas'] == {'fuera_de_plazo': 2, 'importe_distinto': 1} and _una(c, 'V-10')['revisada']['nota'] == 'Se anulan'
    # el fichero que se guarda las cuenta todas: así, al quitar la marca, vuelven a contar sin comparar otra vez
    with open(os.path.join(cfg['rutas']['logs'], 'ultimo_cruce.json'), encoding='utf-8') as f:
        assert json.load(f)['totales']['fuera_de_plazo'] == 2
    wb = openpyxl.load_workbook(CMP.ultimo['excel'])

    def columna(hoja, titulo, clave):
        filas = [[x.value for x in f] for f in wb[hoja].iter_rows(min_row=6, min_col=2)]
        i, k = filas[0].index(titulo), filas[0].index(clave)
        return {f[k]: f[i] for f in filas[1:]}
    hoy = date.today().strftime('%d/%m/%Y')
    assert columna('Sin enviar', 'Revisada', 'Nº factura') == {'V-9': hoy + ' · Se anulan', 'V-10': hoy + ' · Se anulan', 'V-20': None}
    assert columna('Importe distinto', 'Revisada', 'Nº factura') == {'V-2': hoy}
    assert columna('Todas', 'Revisada', 'Nº factura')['V-1'] is None
    assert columna('Resumen', 'Ya revisadas', 'Libro')['Emitidas'] == 3


def test_vuelve_a_salir_si_le_pasa_otra_cosa_o_cambia_un_importe(ventana, cfg, persona):  # noqa: F811
    ventana.marcar_revisadas(_claves(ventana.comparacion(), 'V-20', 'V-2', 'V-9'))
    hoy = date.today().strftime('%d/%m/%Y')
    # V-20 estaba en plazo y ya no; V-2 tiene ahora otro importe en el SII; a V-9 no le ha pasado nada
    _proveedores(B.escribir_sii(cfg['rutas']['descargas_aeat'], [(NORTE, EN_LOS_DOS + [_f('E', 'V-2', 11, 3, 205), SOLO_SII])]))
    assert CMP.ejecutar(cfg, hoy=date(2027, 1, 7)) == 0
    c = ventana.comparacion()
    assert c['revisadas'] == {'fuera_de_plazo': 1} and _una(c, 'V-9')['revisada']
    assert _una(c, 'V-20')['tipo'] == 'fuera_de_plazo' and _una(c, 'V-20')['cambio'] == hoy == _una(c, 'V-2')['cambio']
    assert c['totales']['fuera_de_plazo'] == 2 and c['totales']['importe_distinto'] == 1
    # si vuelve a estar como cuando se revisó, la marca sigue valiendo
    _proveedores(B.escribir_sii(cfg['rutas']['descargas_aeat'], [(NORTE, EN_LOS_DOS + [V2_SII, SOLO_SII])]))
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0
    assert ventana.comparacion()['revisadas'] == {'fuera_de_plazo': 1, 'pendientes_en_plazo': 1, 'importe_distinto': 1}


def test_solo_se_marcan_facturas_de_la_comparacion(ventana, cfg):  # noqa: F811
    c = ventana.comparacion()
    r = ventana.marcar_revisadas(['otra cosa', None, 7] + _claves(c, 'V-9'))
    assert r['ok'] and list(r['marcas']) == _claves(c, 'V-9')
    assert list(R.leer(cfg)) == _claves(c, 'V-9')


def test_un_fichero_de_marcas_danado_no_se_pisa(ventana, cfg):  # noqa: F811
    ruta = os.path.join(E.carpeta(cfg), R.FICHERO)
    with open(ruta, 'w', encoding='utf-8') as f:
        f.write('{"facturas": ')
    c = ventana.comparacion()
    assert c['marcas_ilegibles'] and c['revisadas'] == {} and c['totales']['fuera_de_plazo'] == 2
    r = ventana.marcar_revisadas(_claves(c, 'V-9'))
    assert not r['ok'] and ruta in r['mensaje'] and open(ruta, encoding='utf-8').read() == '{"facturas": '


def test_si_no_se_puede_guardar_lo_dice(ventana, monkeypatch):
    def falla(ruta, datos):
        raise PermissionError(13, 'sin permiso')
    monkeypatch.setattr(C, 'escribir_json', falla)
    r = ventana.marcar_revisadas(_claves(ventana.comparacion(), 'V-9'))
    assert not r['ok'] and 'No se ha podido guardar en' in r['mensaje'] and ventana.comparacion()['revisadas'] == {}


def test_un_resumen_de_antes_de_las_marcas(ventana, cfg):  # noqa: F811
    """El de la versión anterior no dice con qué importes salía cada factura: se ve, pero para marcar hay que comparar."""
    ruta = os.path.join(cfg['rutas']['logs'], 'ultimo_cruce.json')
    with open(ruta, encoding='utf-8') as f:
        d = json.load(f)
    for x in d['incidencias']:
        del x['clave']
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(d, f)
    c = ventana.comparacion()
    assert c['antigua'] and not c['marcar'] and len(c['incidencias']) == 8 and c['totales']['fuera_de_plazo'] == 2


def test_las_revisadas_caben_siempre_en_la_lista():
    """La lista guardada tiene un tope: las revisadas van aparte, para poder contarlas y volver a verlas."""
    xs = [{'clave': 'k%d' % i} for i in range(10)]
    assert [x['clave'] for x in INF._las_primeras(xs, 3, {'k7': {}, 'k1': {}})] == ['k0', 'k1', 'k2', 'k3', 'k7']


def test_lo_que_dicen_el_inicio_y_el_aviso_de_windows():
    ok = {'fecha': '2026-12-20 09:00', 'sociedades': [{'sociedad': 'EMPRESA A', 'estado': 'OK', 'periodos': []}]}
    inc = [{'tipo': 'fuera_de_plazo', 'clave': 'a#1'}, {'tipo': 'fuera_de_plazo', 'clave': 'b#1'}]
    d = {'fecha': '2026-12-20', 'totales': {'facturas': 10, 'ok': 8, 'fuera_de_plazo': 2}, 'incidencias': inc}
    una = R.aplicar(d, {'a#1': {'cuando': '2026-12-20T10:00:00'}})
    assert PA.revisar(ok, [], dict(una, hay=True))[0]['texto'] == '1 factura sin enviar, fuera de plazo'
    todas = R.aplicar(d, {'a#1': {}, 'b#1': {}})
    assert PA.revisar(ok, [], dict(todas, hay=True)) == [] and d['totales']['fuera_de_plazo'] == 2
    _, lineas, hay = N.resumen(ok, todas)
    assert not hay and lineas[-1] == 'Contabilidad y SII cuadran: 8 correctas y 2 ya revisadas.'
