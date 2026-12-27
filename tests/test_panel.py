"""El Inicio de la ventana: los meses que se ven, lo que hay que revisar y sus cifras. Datos inventados."""
import json
import os
import re
from datetime import date, datetime, timedelta

import pytest
from openpyxl import load_workbook

from controlsii import config as C
from controlsii import extraer as X
from controlsii import indice
from controlsii import panel as PA
from controlsii import programar as P
from controlsii.ventana import WEB
from controlsii.ventana import api as A
from sii_comun import escribir_csv, leer_csv
from sii_consolidado import CAB_EMI, CAB_REC

UNO, DOS = 'B00000001', 'B00000002'


# ------------------------------------------------------------------ meses y próxima descarga
def test_los_doce_meses_y_el_ultimo_que_se_puede_cerrar():
    assert PA.ventana(date(2026, 12, 22)) == ['2026/%02d' % m for m in range(1, 13)]
    assert PA.ventana(date(2027, 1, 2))[0] == '2026/02' and PA.ventana(date(2027, 1, 2))[-1] == '2027/01'
    assert [PA.ultimo_cerrable(date(2026, 12, d)) for d in (15, 16)] == ['2026/10', '2026/11']
    assert [PA.ultimo_cerrable(date(2027, 1, d)) for d in (15, 16)] == ['2026/11', '2026/12']
    assert PA.ultimo_dia('2026/12') == date(2026, 12, 31) and PA.primer_dia('2026/01', -1) == date(2025, 12, 1)


def test_la_proxima_descarga_automatica():
    ahora = datetime(2026, 12, 22, 10, 30)  # un martes
    diaria = {'frecuencia': 'diaria', 'hora': '09:00'}
    assert P.proxima(diaria, ahora) == datetime(2026, 12, 23, 9, 0)
    assert P.proxima(dict(diaria, hora='18:00'), ahora) == datetime(2026, 12, 22, 18, 0)
    semanal = {'frecuencia': 'semanal', 'dia': 1, 'hora': '09:00'}  # los martes: la de hoy ya ha pasado
    assert P.proxima(semanal, ahora) == datetime(2026, 12, 29, 9, 0)
    assert P.proxima({'frecuencia': 'mensual', 'dia': 17, 'hora': '09:00'}, ahora) == datetime(2027, 1, 17, 9, 0)
    for sin in (None, {}, {'frecuencia': 'manual'}, {'frecuencia': 'diaria'}, {'frecuencia': 'diaria', 'hora': 'x'}):
        assert P.proxima(sin, ahora) is None
    textos = [PA.cuando(d, ahora) for d in (datetime(2026, 12, 22, 18), datetime(2026, 12, 23, 9), datetime(2026, 12, 28, 9),
                                            datetime(2026, 12, 29, 9))]
    assert textos == ['hoy a las 18:00', 'mañana a las 09:00', 'el lunes a las 09:00', 'el 29/12 a las 09:00']


def test_facturas_nuevas_de_la_ultima_descarga():
    res = {'sociedades': [{'periodos': [{'registros': 10, 'registros_antes': '7'}, {'registros': 4, 'registros_antes': ''}]},
                          {'periodos': [{'registros': 5, 'registros_antes': '6'}]}, {'periodos': None}]}
    assert PA.nuevas(res) == 7 and PA.nuevas(None) == 0  # una anulada menos no resta de las nuevas


# ------------------------------------------------------------------ lo que hay que revisar
def _tira(nombre, faltan=()):
    return {'nombre': nombre, 'faltan': len(faltan), 'celdas': [{'estado': 'falta', 'periodo': p} for p in faltan]}


LENTA = 'Facturas recibidas 2026/11: Se excedió el tiempo de espera de la operación'
OK = {'sociedades': [{'sociedad': 'UNO', 'estado': 'OK'}, {'sociedad': 'FUERA', 'estado': 'NO ESTA EN EL SII'}]}


def test_sin_nada_que_revisar():
    cuadra = {'hay': True, 'fecha': '20/12/2026', 'totales': {'facturas': 50, 'ok': 50}}
    assert PA.revisar(OK, [_tira('UNO')], cuadra, dias=2) == []  # estar fuera del SII no es un fallo
    vacia = PA.revisar(None, [_tira('UNO', ['2026/11'])], {'hay': False})
    assert [x['texto'] for x in vacia] == ['Aún no se ha descargado nada']  # sin repetir que faltan los meses


def test_sin_comparar_con_la_contabilidad_no_se_da_todo_por_bueno():
    (x,) = PA.revisar(OK, [_tira('UNO')], {'hay': False}, dias=2)
    assert (x['clase'], x['texto'], x['ir']) == ('p-gris', 'Aún no has comparado el SII con tu contabilidad', 'comparar')
    (x,) = PA.revisar(OK, [_tira('UNO')], {'hay': False}, dias=2, consulta=True)  # no la hace ese ordenador
    assert (x['texto'], x['ir']) == ('Aún no se ha comparado el SII con la contabilidad', 'comparar')


def test_las_parcialmente_contrastadas():
    def linea(**n):
        (x,) = PA.revisar(OK, [], None, parciales=n)
        assert (x['clase'], x['ir'], x['filtro']) == ('p-aviso', 'datos', 'parcial')
        return x['texto'], x['detalle'], x['libro']
    assert linea(emitidas=0, recibidas=1200) == (
        '1.200 recibidas parcialmente contrastadas', 'El proveedor ha declarado en el SII algún dato distinto al tuyo', 'recibidas')
    assert linea(emitidas=1, recibidas=0) == (
        '1 emitida parcialmente contrastada', 'El cliente ha declarado en el SII algún dato distinto al tuyo', 'emitidas')
    assert linea(emitidas=1, recibidas=3) == (
        '4 facturas parcialmente contrastadas',
        'La otra parte ha declarado algún dato distinto al tuyo: 1 emitida y 3 recibidas', 'ambos')
    assert PA.revisar(OK, [], None, parciales={'emitidas': 0, 'recibidas': 0}) == []


def test_las_enviadas_tarde_en_los_meses_abiertos():
    def linea(emitidas, recibidas, *meses):
        (x,) = PA.revisar(OK, [], None, tarde={'emitidas': emitidas, 'recibidas': recibidas, 'meses': list(meses)})
        assert (x['clase'], x['ir'], x['filtro']) == ('p-aviso', 'datos', 'tarde')
        assert x['fechas'] == {'por': 'presentacion', 'desde': meses[0], 'hasta': meses[-1]}
        return x['texto'], x['detalle'], x['libro']
    assert linea(3, 14, '2026/12') == ('17 facturas enviadas fuera de plazo en diciembre',
                                       'Ya están en el SII, pero llegaron tarde: 3 emitidas y 14 recibidas', 'ambos')
    assert linea(0, 1, '2026/12') == ('1 factura enviada fuera de plazo en diciembre',
                                      'Ya está en el SII, pero llegó tarde: 1 recibida', 'recibidas')
    assert linea(2, 0, '2026/12', '2027/01')[0] == '2 facturas enviadas fuera de plazo en diciembre y enero'
    assert linea(2, 0, '2026/09', '2026/11', '2026/12')[0] == '2 facturas enviadas fuera de plazo desde septiembre'
    assert PA.revisar(OK, [], None, tarde={'emitidas': 0, 'recibidas': 0, 'meses': []}) == []
    orden = PA.revisar(OK, [], None, con_errores=1, parciales={'emitidas': 1}, tarde={'emitidas': 1, 'meses': ['2026/12']})
    assert [x['filtro'] for x in orden] == ['con_errores', 'tarde', 'parcial']  # antes, las que piden corregir algo


def test_avisos_de_la_ultima_descarga():
    una = {'sociedades': [{'sociedad': 'UNO, S.L.', 'estado': 'CON ERRORES', 'errores': [LENTA], 'no_copiados': []},
                          {'sociedad': 'DOS', 'estado': 'OK'}]}
    tiras = [_tira('UNO, S.L.', ['2026/11']), _tira('DOS', ['2026/10', '2026/11'])]
    x, y = PA.revisar(una, tiras, None)
    assert (x['texto'], x['clase'], x['ir']) == ('UNO, S.L.: aviso en la última descarga', 'p-aviso', 'descargar')
    assert x['detalle'] == 'No se han podido bajar las facturas recibidas de 2026/11: la AEAT ha tardado demasiado en contestar'
    assert (y['texto'], y['detalle']) == ('DOS: 2 meses por descargar', '2026/10 y 2026/11')  # UNO ya sale por su aviso
    todas = {'sociedades': [{'sociedad': n, 'estado': 'CON ERRORES', 'errores': [LENTA]} for n in ('UNO', 'DOS', 'TRES')]}
    assert [x['texto'] for x in PA.revisar(todas, [], None)] == ['Las 3 sociedades: avisos en la última descarga']
    varias = PA.revisar(OK, [_tira('UNO', ['2026/11']), _tira('DOS', ['2026/10', '2026/11'])], None)
    assert (varias[0]['texto'], varias[0]['detalle']) == ('2 sociedades con meses por descargar', 'UNO (1) y DOS (2)')


def test_descarga_detenida_o_antigua():
    detenida = {'error_general': 'Descarga detenida: no se abre la conexión segura con la AEAT (2 sociedades seguidas), así '
                                 'que no se ha seguido con la que faltaba; sus periodos siguen pendientes.',
                'detenida': {'seguidas': 2, 'restantes': 1},
                'sociedades': [{'sociedad': n, 'estado': 'SIN CONEXION', 'errores': ['No se abre la conexión segura']}
                               for n in ('UNO', 'DOS')] + [{'sociedad': 'TRES', 'estado': 'NO DESCARGADA'}]}
    (x,) = PA.revisar(detenida, [], None)
    assert x['clase'] == 'p-mal' and x['texto'] == 'La última descarga no se completó'
    assert x['detalle'].startswith('No se abre la conexión segura con la AEAT (2 sociedades seguidas)')
    assert PA.revisar(OK, [], None, dias=7) == []  # con la semanal, lo normal
    assert PA.revisar(OK, [], None, dias=12)[0]['texto'] == 'La última descarga es de hace 12 días'


def test_lo_de_la_comparacion_y_el_orden():
    comp = {'hay': True, 'fecha': '20/12/2026', 'totales': {'facturas': 50, 'ok': 40, 'fuera_de_plazo': 1, 'importe_distinto': 2,
                                                            'solo_en_sii': 3, 'pendientes_en_plazo': 4}}
    xs = PA.revisar(OK, [], comp, con_errores=1)
    assert [(x['clase'], x['texto'], x['ir'], x['filtro']) for x in xs] == [
        ('p-mal', '1 factura sin enviar, fuera de plazo', 'comparar', 'fuera_de_plazo'),
        ('p-aviso', '5 facturas que no cuadran con tu contabilidad', 'comparar', 'todas'),
        ('p-aviso', '1 factura aceptada con errores', 'datos', 'con_errores'),
        ('p-curso', '4 facturas por enviar, aún en plazo', 'comparar', 'pendientes_en_plazo')]
    assert xs[1]['detalle'] == '2 con importe distinto y 3 solo en el SII'
    comp['totales'] = {'solo_en_sii': 3}
    assert PA.revisar(OK, [], comp)[0]['filtro'] == 'solo_en_sii'  # solo de un tipo: directo a él


def test_un_ordenador_de_consulta_no_lleva_a_descargar():
    res = {'sociedades': [{'sociedad': 'UNO', 'estado': 'CON ERRORES', 'errores': [LENTA]}]}
    assert {x['ir'] for x in PA.revisar(res, [_tira('DOS', ['2026/11'])], None, dias=20, consulta=True)} == {None}


# ------------------------------------------------------------------ cifras, de unas facturas de verdad
def _fila(cab, **v):
    return [str(v.get(c, '')) for c in cab]


@pytest.fixture
def datos(tmp_path):
    """Dos sociedades con facturas de octubre y noviembre de 2026: de cada estado, de cada cuadre y una anulada."""
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'datos')
    cfg['sociedades'] = [{'nif': UNO, 'nombre': 'EMPRESA UNO, S.L.', 'carpeta': '1. UNO'},
                         {'nif': DOS, 'nombre': 'EMPRESA DOS, S.L.', 'carpeta': '2. DOS'}]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    cons = os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO)
    escribir_csv(os.path.join(cons, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES, [
        [n, 'EMPRESA', '1', '2026/11', '', '20/12/2026', '2026/11', '', '20/12/2026'] for n in (UNO, DOS)])

    def emitida(i, nif, mes, cuota, estado='Correcta', cuadre='Contrastada'):
        return _fila(CAB_EMI, ID='E%d' % i, Sociedad='EMPRESA', NIF_Titular=nif, Ejercicio='2026', Periodo=mes,
                     Num_Factura='F-%d' % i, Fecha_Expedicion='2026-%s-10' % mes, Fecha_Presentacion='2026-%s-11' % mes,
                     Contraparte_ID='A10000022', Contraparte_Nombre='Cliente', Base_Total=str(cuota / 0.21),
                     Cuota_Repercutida=str(cuota), Total_Factura=str(cuota / 0.21 + cuota), Estado=estado, Estado_Cuadre=cuadre)

    def recibida(i, nif, mes, cuota, isp=0, cuadre='No contrastada'):
        return _fila(CAB_REC, ID='R%d' % i, Sociedad='EMPRESA', NIF_Titular=nif, Ejercicio='2026', Periodo=mes,
                     Num_Factura='P-%d' % i, Fecha_Expedicion='2026-%s-05' % mes, Fecha_Registro_Contable='2026-%s-06' % mes,
                     Fecha_Presentacion='2026-%s-28' % mes, Contraparte_ID='B00000033', Contraparte_Nombre='Proveedor',
                     Base_Total=str(cuota / 0.21), Cuota_Soportada=str(cuota), Cuota_ISP=str(isp), Estado='Correcta',
                     Total_Factura=str(cuota / 0.21 + cuota), Estado_Cuadre=cuadre)
    escribir_csv(os.path.join(cons, 'SII_Emitidas_Facturas.csv'), CAB_EMI, [
        emitida(1, UNO, '10', 210), emitida(2, UNO, '11', 420, 'Aceptada con errores', 'Parcialmente contrastada'),
        emitida(3, UNO, '11', 21, 'Anulada'), emitida(4, DOS, '11', 105.5, cuadre='No contrastable')])
    escribir_csv(os.path.join(cons, 'SII_Recibidas_Facturas.csv'), CAB_REC, [
        recibida(1, UNO, '11', 63), recibida(2, DOS, '11', 42, isp=84), recibida(3, DOS, '10', 10.5)])
    C.guardar(cfg)
    return C.cargar(), cons


def _cifras(cons, hoy=date(2026, 12, 22)):
    return PA.cifras(cons, '2026/11', hoy, {UNO: 'EMPRESA UNO, S.L.', DOS: 'EMPRESA DOS, S.L.'}, [])


def test_las_cifras_cuadran_entre_si(datos):
    _, cons = datos
    r = _cifras(cons)
    assert (r['desde'], r['hasta'], r['mes'], r['vacio']) == ('2026/10', '2026/11', 'noviembre', False)  # sin meses vacíos
    assert r['por_mes'][UNO] == {'2026/10': {'emitidas': 1, 'recibidas': 0, 'iva': 210.0},
                                 '2026/11': {'emitidas': 1, 'recibidas': 1, 'iva': 357.0}}  # la anulada no cuenta
    assert r['por_mes'][DOS]['2026/11']['iva'] == round(105.5 + 84 - (42 + 84), 2)  # con lo autoliquidado
    por_sociedad = round(sum(m['2026/11']['iva'] for m in r['por_mes'].values()), 2)
    assert r['iva']['ultimo'] == por_sociedad and r['iva']['anterior'] == 199.5 and r['iva']['mes_anterior'] == 'octubre'
    assert r['iva']['total']['resultado'] == round(r['iva']['ultimo'] + r['iva']['anterior'], 2)
    assert (r['plazos']['fuera'], r['plazos']['total'], r['con_errores']) == (3, 6, 1)  # las tres recibidas, tarde


def test_cada_cifra_lleva_a_sus_facturas(datos):
    """Lo que dice el Inicio de cada cuadre es lo que sale en «Datos descargados» al pulsarlo, y en su Excel."""
    _, cons = datos
    r, a = _cifras(cons), A.Api()
    claves = {v[2]: k for k, v in X.VER.items()}
    for libro in ('emitidas', 'recibidas'):
        for x in r['cuadre'][libro]:
            ver = claves[x['cuadre'].lower().replace(' ', '')]
            filtro = {'libro': libro, 'desde': r['desde'], 'hasta': r['hasta'], 'ver': ver}
            assert a.facturas(filtro)['total'] == x['facturas'], (libro, ver)
    errores = {'libro': 'ambos', 'desde': r['desde'], 'hasta': r['hasta'], 'ver': 'con_errores'}
    assert [f['num'] for f in a.facturas(errores)['filas']] == ['F-2']
    assert a.facturas(dict(errores, ver='otra cosa')) == {'ok': False, 'mensaje': 'Filtro no válido'}
    ex = a.exportar(dict(errores, libro='emitidas'))
    assert ex['ok'] and ex['facturas'] == 1
    proc = [[c.value for c in f] for f in load_workbook(ex['ruta'])['Procedencia'].iter_rows()]
    assert any('Solo' in f and 'Aceptadas con errores' in f for f in proc)
    assert a.exportar({'libro': 'emitidas', 'desde': '2026/11', 'hasta': '2026/11', 'ver': 'contrastada'})['ok'] is False


def _anadir(cons, libro, *filas):
    ruta = os.path.join(cons, X.FICHEROS[libro][0])
    cab, ya = leer_csv(ruta)
    escribir_csv(ruta, cab, ya + [_fila(cab, Sociedad='EMPRESA', NIF_Titular=UNO, Total_Factura='121', **f) for f in filas])


def test_las_que_llegan_tarde_se_ven_en_cuanto_llegan(datos):
    """Cuentan por el día en que llegaron al SII, sean del mes que sean, desde que acabó el último mes cerrado."""
    _, cons = datos
    hoy, sin_nada = date(2026, 12, 22), {'emitidas': 0, 'recibidas': 0, 'meses': []}
    assert PA.enviadas_tarde(cons, '2026/11', hoy) == sin_nada  # las de noviembre ya están en las cifras de los doce meses
    antes = _cifras(cons)['plazos']
    _anadir(cons, 'emitidas',
            dict(ID='E8', Num_Factura='F-8', Ejercicio='2026', Periodo='12', Fecha_Expedicion='2026-12-01',
                 Fecha_Presentacion='2026-12-10 09:00:00', Estado='Correcta'),
            dict(ID='E9', Num_Factura='F-9', Ejercicio='2026', Periodo='12', Fecha_Expedicion='2026-12-01',
                 Fecha_Presentacion='2026-12-03', Estado='Correcta'),  # en plazo
            dict(ID='E10', Num_Factura='F-10', Ejercicio='2026', Periodo='12', Fecha_Expedicion='2026-12-01',
                 Fecha_Presentacion='2026-12-15', Estado='Anulada'))
    _anadir(cons, 'recibidas',
            dict(ID='R8', Num_Factura='P-8', Ejercicio='2026', Periodo='10', Fecha_Registro_Contable='2026-10-30',
                 Fecha_Expedicion='2026-10-20', Fecha_Presentacion='2026-12-03', Estado='Correcta'))  # de un mes cerrado
    x = PA.enviadas_tarde(cons, '2026/11', hoy)
    assert x == {'emitidas': 1, 'recibidas': 1, 'meses': ['2026/12']} == _cifras(cons)['tarde']
    assert PA.enviadas_tarde(cons, '2026/11', date(2027, 1, 5)) == x  # en enero, hasta que se cierre diciembre
    assert PA.enviadas_tarde(cons, '2026/12', date(2027, 1, 20)) == sin_nada
    assert PA.enviadas_tarde(cons, '2020/01', date(2027, 11, 30)) == x  # como mucho, los doce meses del Inicio
    assert PA.enviadas_tarde(cons, '2020/01', date(2027, 12, 1)) == sin_nada
    assert _cifras(cons)['plazos']['fuera'] == antes['fuera'] + 1  # en las cifras, la de octubre; la de diciembre, aún no

    # la línea del Inicio lleva a esas mismas facturas, y su Excel también
    (linea,) = PA.revisar(OK, [], None, tarde=x)
    a, filtro = A.Api(), dict(linea['fechas'], libro=linea['libro'], ver=linea['filtro'])
    r = a.facturas(filtro)
    assert [(f['num'], f['llegada'], f['tarde']) for f in r['filas']] == [
        ('P-8', '03/12/2026', '24 días hábiles desde el registro contable (30/10/2026); tenía 4'),
        ('F-8', '10/12/2026', '6 días hábiles desde la expedición; tenía 4')]
    ex = a.exportar(filtro)
    assert ex['ok'] and ex['facturas'] == r['total'] == 2


def test_el_inicio_avisa_de_las_que_llegan_tarde(datos):
    _, cons = datos
    hoy = date.today()
    _anadir(cons, 'emitidas', dict(ID='E8', Num_Factura='F-8', Ejercicio=str(hoy.year), Periodo='%02d' % hoy.month,
                                   Fecha_Expedicion=(hoy - timedelta(days=20)).isoformat(), Estado='Correcta',
                                   Fecha_Presentacion=hoy.isoformat()))
    a = A.Api()
    p = a.panel()
    json.dumps(p)
    (x,) = [x for x in p['revisar'] if x.get('filtro') == 'tarde']
    assert x['texto'] == '1 factura enviada fuera de plazo en ' + PA.MESES[hoy.month - 1] and x['libro'] == 'emitidas'
    assert [f['num'] for f in a.facturas(dict(x['fechas'], libro=x['libro'], ver='tarde'))['filas']] == ['F-8']
    # también antes de cerrar el primer mes: sin cifras de doce meses, pero con el aviso
    c = PA.cifras(cons, '2025/01', hoy, {}, [])
    assert c['vacio'] and c['tarde']['emitidas'] >= 1


def test_el_panel_de_la_ventana(datos, tmp_path):
    cfg, _ = datos
    a = A.Api()
    logs = tmp_path / 'logs'
    logs.mkdir()
    (logs / 'ultimo_resultado.json').write_text(json.dumps(
        {'fecha': '2026-12-20 09:00', 'sociedades': [{'sociedad': 'EMPRESA UNO, S.L.', 'estado': 'CON ERRORES',
                                                       'errores': [LENTA], 'periodos': [{'registros': 9, 'registros_antes': '4'}]}]}),
        encoding='utf-8')
    i, p = a.inicio(), a.panel()
    json.dumps([i, p])  # todo lo que va a la ventana se puede mandar
    assert i['ultima']['nuevas'] == 5 and i['proxima'] == '' and i['cerrable'] == PA.ultimo_cerrable(date.today())
    assert p['ok'] and not p['vacio'] and p['comparacion'] == {'hay': False} and p['hasta'] == '2026/11'
    textos = [x['texto'] for x in p['revisar']]
    assert 'EMPRESA UNO, S.L.: aviso en la última descarga' in textos and '1 emitida parcialmente contrastada' in textos
    assert textos[-1] == 'Aún no has comparado el SII con tu contabilidad'  # lo menos grave, al final
    parcial = next(x for x in p['revisar'] if x.get('filtro') == 'parcial')  # lleva a tantas como dice
    filtro = {'libro': parcial['libro'], 'desde': p['desde'], 'hasta': p['hasta'], 'ver': parcial['filtro']}
    assert [f['num'] for f in a.facturas(filtro)['filas']] == ['F-2']
    u = a.ultimo_resultado()  # a donde lleva esa línea
    assert u['hay'] and u['fecha'] == '20/12/2026 09:00' and 'ha tardado demasiado' in re.sub(r'\s+', ' ', u['html'])


def test_el_panel_sin_nada_descargado(tmp_path, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(C, 'cargar', lambda: None)  # sin configurar
        assert A.Api().panel() == {'ok': False} and A.Api().ultimo_resultado() == {'hay': False}
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'datos')
    cfg['sociedades'] = [{'nif': UNO, 'nombre': 'EMPRESA UNO, S.L.', 'carpeta': '1. UNO'}]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    C.guardar(cfg)
    p = A.Api().panel()
    assert p['ok'] and p['vacio'] and p['por_mes'] == {} and [x['ir'] for x in p['revisar']] == ['descargar']
    assert A.Api().ultimo_resultado() == {'hay': False}


def test_si_el_indice_falla_el_inicio_lo_dice(datos, monkeypatch):
    def falla(*a, **k):
        raise indice.SinIndice('No se ha podido abrir el índice')
    monkeypatch.setattr(indice, 'por_mes', falla)
    p = A.Api().panel()
    assert p['ok'] and p['vacio'] and p['error'] == 'No se ha podido abrir el índice'


def test_la_ventana_pide_los_mismos_filtros_que_hay():
    """Las claves de los filtros de app.js son las de extraer.VER: una que sobre o falte daría un filtro que no existe."""
    with open(os.path.join(WEB, 'app.js'), encoding='utf-8') as f:
        js = f.read()
    assert '...x.fechas' in re.search(r'function irARevisar\(x\) \{(.*?)\n\}', js, re.S).group(1)  # las que lleve el aviso
    opciones = re.search(r'const VER_DATOS = \[(.*?)\n\];', js, re.S).group(1)
    assert set(re.findall(r"\['(\w+)', '", opciones)) == set(X.VER)
    cuadres = re.search(r'const VER_CUADRE = \{(.*?)\};', js, re.S).group(1)
    assert {(k.lower().replace(' ', ''), v) for k, v in re.findall(r"'([^']+)': '(\w+)'", cuadres)} == {
        (v[2], k) for k, v in X.VER.items() if v[1] == 'Estado_Cuadre'}
