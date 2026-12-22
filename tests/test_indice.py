"""El índice local de las facturas (SQLite): da lo mismo que leer los CSV, se rehace solo cuando cambian y se arregla
solo si se estropea. Datos inventados."""
import os
import random
import sqlite3
from collections import Counter
from datetime import date, timedelta

import pytest

from controlsii import config as C
from controlsii import estadisticas as S
from controlsii import indice as I
from sii_comun import escribir_csv
from sii_consolidado import CAB_EMI, CAB_REC

A, B, Z = 'B00000001', 'B00000002', 'A10000022'  # dos sociedades del grupo y un tercero
EN_SEGUNDO_PLANO = I.preparar_en_segundo_plano  # el de verdad (en los tests, conftest lo cambia por uno que no hace nada)


def _fila(cab, **v):
    return [str(v.get(c, '')) for c in cab]


def _emi(nif, ej, per, num, **v):
    v.setdefault('Estado', 'Correcta')
    return _fila(CAB_EMI, ID='%s-E-%s' % (nif, num), NIF_Titular=nif, Sociedad='SOC ' + nif, Ejercicio=ej, Periodo=per,
                 Num_Factura=num, **v)


def _rec(nif, ej, per, num, **v):
    v.setdefault('Estado', 'Correcta')
    return _fila(CAB_REC, ID='%s-R-%s' % (nif, num), NIF_Titular=nif, Sociedad='SOC ' + nif, Ejercicio=ej, Periodo=per,
                 Num_Factura=num, **v)


def _consolidado(carpeta, extra_emi=()):
    emi = [
        _emi(A, '2026', '01', 'F-2', Fecha_Expedicion='2026-01-20', Fecha_Presentacion='2026-01-22 10:00:00',
             Contraparte_ID='ES' + B, Contraparte_Nombre='Logística Álava, S.L.', Base_Total='200.0',
             Cuota_Repercutida='42.0', Cuota_Recargo='1.5', Total_Factura='243.5', Estado_Cuadre='Contrastada',
             Tipo_Factura='F1', Emitida_Por_Tercero='S'),
        _emi(A, '2026', '01', 'F-1', Fecha_Expedicion='2026-01-10', Contraparte_ID=B, Contraparte_Nombre='Otra del grupo',
             Base_Total='100.0', Cuota_Repercutida='21.0', Total_Factura='121.0'),
        _emi(A, '2026', '02', 'F-3', Fecha_Expedicion='', Contraparte_ID=Z, Contraparte_Nombre='Suministros Ruiz S.A.',
             Base_Total='50.0', Cuota_Repercutida='10.5', Total_Factura='60.5', Estado='Anulada'),   # sin fecha, anulada
        _emi(A, '2025', '0A', 'F-9', Fecha_Expedicion='2025-12-30', Contraparte_ID=Z, Base_Total='10.0',
             Total_Factura='10.0'),                                                                 # periodo anual
        _emi(B, '2026', '1T', 'B-1', Fecha_Expedicion='2026-02-01', Contraparte_ID=B, Base_Total='5.0',
             Total_Factura='5.0'),                                                                  # a sí misma
        _emi(B, '2026', 'XX', 'B-2', Fecha_Expedicion='2026-03-01', Base_Total='1.0'),              # periodo raro
        _emi(B, '2026', '03', '=HYPERLINK("x")', Fecha_Expedicion='2026-03-02', Contraparte_ID=Z, Base_Total='2.0',
             Estado='Aceptada con errores'),
    ] + list(extra_emi)
    emi.append(emi[0][:5])  # una fila incompleta: fuera, como al leer el CSV
    rec = [
        _rec(B, '2026', '01', 'F-1', Fecha_Expedicion='2026-01-10', Fecha_Registro_Contable='2026-01-12',
             Fecha_Presentacion='2026-01-15 09:00:00', Contraparte_ID=A, Contraparte_Nombre='Una del grupo',
             Base_Total='100.0', Cuota_Soportada='19.0', Cuota_Deducible='', Total_Factura='119.0', ISP='N'),
        _rec(B, '2026', '02', 'K-7', Fecha_Expedicion='2026-02-03', Fecha_Registro_Contable='2026-02-03',
             Contraparte_ID='DE123456789', Contraparte_Nombre='Kessler GmbH', Base_Total='300.0', Cuota_Soportada='0.0',
             Cuota_ISP='63.0', Cuota_Deducible='63.0', Total_Factura='300.0', ISP='S', Estado_Cuadre='No contrastable'),
        _rec(B, '2026', '02', 'F-8', Contraparte_ID=A.lower(), Base_Total='9.0', Estado='Anulada'),  # del grupo, anulada
    ]
    escribir_csv(os.path.join(carpeta, 'SII_Emitidas_Facturas.csv'), CAB_EMI, emi)
    escribir_csv(os.path.join(carpeta, 'SII_Recibidas_Facturas.csv'), CAB_REC, rec)
    return carpeta


def _como_csv(t):
    """Una fila de filas_estadisticas con el estado y la marca de anulada como los da estadisticas.facturas."""
    return t[:15] + (t[15].lower().replace(' ', ''), t[16] == 1) + t[17:]


def test_el_indice_da_lo_mismo_que_leer_el_csv(tmp_path):
    d = _consolidado(str(tmp_path))
    desde, hasta = date(2017, 1, 1), date(2030, 12, 31)
    with I.filas_estadisticas(d, desde, hasta) as (e, r):
        e, r = [_como_csv(t) for t in e], [_como_csv(t) for t in r]
    assert e == [S.tupla('emitidas', x) for x in S.facturas(d, 'emitidas') if desde <= x['periodo'] <= hasta]
    assert r == [S.tupla('recibidas', x) for x in S.facturas(d, 'recibidas') if desde <= x['periodo'] <= hasta]
    assert len(e) == 6 and len(r) == 3  # el periodo raro y la fila incompleta, fuera
    campo = S.CAMPOS.index
    assert r[0][campo('deducible')] == 19.0 and r[1][campo('isp')] == 63.0 and e[0][campo('nif')] == B  # sin el «ES»
    assert [t[campo('num')] for t in e if t[campo('tercero')]] == ['F-2'] and e[0][campo('tipo')] == 'F1'
    with I.filas_estadisticas(d, date(2026, 2, 1), date(2026, 3, 31), nif=A) as (e2, r2):
        assert [t[campo('num')] for t in e2] == ['F-3'] and list(r2) == []


@pytest.mark.parametrize('desde, hasta, nif', [(date(2017, 1, 1), date(2030, 12, 1), None),
                                               (date(2026, 1, 1), date(2026, 3, 1), None),
                                               (date(2026, 1, 1), date(2026, 12, 1), A),
                                               (date(2026, 2, 1), date(2026, 2, 1), B)])
def test_estadisticas_del_indice_igual_que_del_csv(tmp_path, desde, hasta, nif):
    """Lo que enseña la ventana (del índice, en una pasada) es lo mismo que calcular con las facturas del CSV."""
    d = _consolidado(str(tmp_path))
    sociedades = {A: 'Primera del grupo', B: 'Segunda del grupo'}
    festivos = [date(2026, 1, 1), date(2026, 1, 6), date(2026, 4, 3)]
    ref = S.calcular(S.facturas(d, 'emitidas'), S.facturas(d, 'recibidas'), desde, hasta, nif=nif,
                     sociedades=sociedades, festivos=festivos)
    with I.filas_estadisticas(d, desde, hasta, nif) as (e, r):
        assert S.calcular_filas(e, r, desde, hasta, nif=nif, sociedades=sociedades, festivos=festivos) == ref
    assert ref['facturas']['emitidas'] + ref['facturas']['recibidas'] > 0


def test_datos_descargados_desde_el_indice(tmp_path):
    d = _consolidado(str(tmp_path))
    todo = (date(2025, 1, 1), date(2026, 12, 31))
    res = I.facturas(d, ['emitidas', 'recibidas'], '', 'periodo', *todo)
    # orden: por fecha de expedición (sin fecha, primero) y nº; a igualdad, emitidas antes que recibidas
    assert [(f['libro'][0], f['num']) for f in res['filas']] == [
        ('e', 'F-3'), ('r', 'F-8'), ('e', 'F-9'), ('e', 'F-1'), ('r', 'F-1'), ('e', 'F-2'), ('e', 'B-1'), ('r', 'K-7'),
        ('e', '=HYPERLINK("x")')]
    assert res['total'] == 9 and res['anuladas'] == 2
    assert res['suma'] == {'base': 717.0, 'cuota': 82.0, 'total': 798.5}  # las anuladas no suman
    assert res['filas'][3]['expedicion'] == date(2026, 1, 10) and res['filas'][0]['expedicion'] is None
    assert I.facturas(d, ['emitidas'], B, 'periodo', *todo)['total'] == 2
    assert I.facturas(d, ['emitidas'], '', 'expedicion', date(2026, 1, 1), date(2026, 1, 31))['total'] == 2
    assert I.facturas(d, ['recibidas'], '', 'presentacion', date(2026, 1, 1), date(2026, 1, 31))['total'] == 1
    assert [f['num'] for f in I.facturas(d, ['emitidas', 'recibidas'], '', 'periodo', *todo, busca='álava')['filas']] == ['F-2']
    assert I.facturas(d, ['emitidas', 'recibidas'], '', 'periodo', *todo, busca='F 1')['total'] == 2  # nº sin signos
    assert len(I.facturas(d, ['emitidas', 'recibidas'], '', 'periodo', *todo, limite=2)['filas']) == 2
    assert I.facturas(d, ['emitidas'], '', 'periodo', date(2020, 1, 1), date(2020, 12, 31)) == {
        'total': 0, 'anuladas': 0, 'filas': [], 'suma': {'base': 0.0, 'cuota': 0.0, 'total': 0.0}}


def test_las_enviadas_tarde_son_las_de_las_estadisticas(tmp_path):
    """El filtro «Enviadas fuera de plazo», el recuento por mes y el Excel miden cada factura igual que las estadísticas."""
    azar = random.Random(69)

    def factura(k):
        dia = date(2025, 11, 1) + timedelta(days=azar.randint(0, 120))
        llega = dia + timedelta(days=azar.choice([0, 3, 4, 5, 6, 7, 10, 12, 14, 30]))
        mes = dia - timedelta(days=azar.choice([0, 0, 0, 28]))  # alguna se declara en un periodo anterior al de su fecha
        return (str(mes.year), '%02d' % mes.month), dict(
            Fecha_Expedicion=dia.isoformat(), Fecha_Presentacion='' if k % 17 == 0 else '%s 10:00:00' % llega,
            Estado='Anulada' if k % 11 == 0 else 'Correcta', Tipo_Factura=azar.choice(['F1', 'F1', 'R1']),
            Total_Factura=str(k))
    emi, rec = [], []
    for k in range(300):
        (ej, per), v = factura(k)
        emi.append(_emi(azar.choice([A, B]), ej, per, 'E%d' % k, Emitida_Por_Tercero=azar.choice('SN'), **v))
        (ej, per), v = factura(k)
        rec.append(_rec(azar.choice([A, B]), ej, per, 'R%d' % k, Cuota_Deducible=azar.choice(['21.0', '0.0', '-21.0']),
                        Fecha_Registro_Contable='' if k % 13 == 0 else v['Fecha_Expedicion'], **v))
    emi.append(_emi(A, '2026', 'XX', 'sin periodo', Fecha_Expedicion='2026-01-08', Fecha_Presentacion='2026-01-30'))
    d = str(tmp_path)
    escribir_csv(os.path.join(d, 'SII_Emitidas_Facturas.csv'), CAB_EMI, emi)
    escribir_csv(os.path.join(d, 'SII_Recibidas_Facturas.csv'), CAB_REC, rec)

    desde, hasta, por_mes = date(2025, 1, 1), date(2026, 12, 31), Counter()
    with I.filas_estadisticas(d, desde, hasta) as (e, r):
        plazos = S.calcular_filas(e, r, desde, hasta, festivos=S.festivos_sii())['plazos']
    for libro in ('emitidas', 'recibidas'):
        ref = {f['num']: f for f in S.facturas(d, libro)
               if not f['anulada'] and (S.retraso(libro, f, S.festivos_sii()) or [False])[0]}
        res = I.facturas(d, [libro], '', 'periodo', desde, hasta, limite=5000, ver='tarde')
        assert {f['num'] for f in res['filas']} == set(ref) and 20 < len(ref) < 250
        assert res['total'] == len(ref) == plazos[libro]['fuera'] and res['anuladas'] == 0
        assert res['suma']['total'] == plazos[libro]['importe_fuera']
        cab, ix, filas = S.X._leer(os.path.join(d, S.X.FICHEROS[libro][0]))
        frases = {f[ix['Num_Factura']]: t for f, t in ((f, S.tarde(d, libro, cab, ix)(f)) for f in filas) if t}
        assert {f['num']: f['tarde'] for f in res['filas']} == {n: t for n, t in frases.items() if n != 'sin periodo'}
        por_mes.update((f['presentacion'].strftime('%Y/%m'), libro) for f in ref.values())
        # sin periodo solo cuentan los días: no sale por periodo, pero sí por cuándo llegó
        una = I.facturas(d, [libro], A, 'presentacion', date(2026, 1, 30), date(2026, 1, 30), busca='sin periodo', ver='tarde')
        assert una['total'] == (libro == 'emitidas') == ('sin periodo' in frases)
    por_mes[('2026/01', 'emitidas')] += 1
    assert {(m, lib): n for m, x in I.tarde_por_mes(d, desde, hasta).items() for lib, n in x.items()} == dict(por_mes)
    assert set(I.tarde_por_mes(d, date(2026, 1, 1), date(2026, 1, 31))) == {'2026/01'}
    todas = I.facturas(d, ['emitidas', 'recibidas'], '', 'periodo', desde, hasta, limite=5000)['filas']
    assert {f['tarde'] for f in todas} == {''}  # solo se mide si se piden esas


def test_entre_sociedades_del_grupo(tmp_path):
    d = _consolidado(str(tmp_path))
    x = I.entre_sociedades(d, {A, B})
    (emi, an_e), (rec, an_r) = x['E'], x['R']
    assert [f['num'] for f in emi] == ['F-1'] and an_e == 0  # F-2 va a «ESB…» (no es un NIF del grupo); B-1, a sí misma
    assert [(f['titular'], f['otra'], f['isp']) for f in rec] == [(B, A, False)] and an_r == 1  # «b0…» en minúsculas
    assert emi[0]['fecha'] == date(2026, 1, 10) and emi[0]['periodo'] == '2026/01' and emi[0]['cuota'] == 21.0


@pytest.mark.parametrize('columna', [True, False])
def test_quien_expide_las_que_vienen_de_una_version_anterior(tmp_path, columna):
    """Un consolidado escrito antes de la columna Emitida_Por_Tercero (o con ella vacía, tras fusionarlo): la marca se
    lee del libro de emitidas de la sociedad, que trae la de la AEAT."""
    base = tmp_path / '01. Descargas AEAT'
    d = str(base / '00. CONSOLIDADO')
    cab = CAB_EMI if columna else [c for c in CAB_EMI if c != 'Emitida_Por_Tercero']
    filas = [_fila(cab, ID='E%d' % i, NIF_Titular=nif, Ejercicio='2026', Periodo='11', Num_Factura=num, Contraparte_ID=contra,
                   Fecha_Expedicion='2026-11-02', Fecha_Presentacion='2026-11-12 09:00:00', Total_Factura='121.0')
             for i, (nif, num, contra) in enumerate([(A, 'T-1', Z), (A, 'T-1', 'FR99'), (A, 'P-1', Z), (B, 'T-1', Z)])]
    escribir_csv(os.path.join(d, 'SII_Emitidas_Facturas.csv'), cab, filas)
    escribir_csv(os.path.join(d, 'SII_Recibidas_Facturas.csv'), CAB_REC, [])
    escribir_csv(os.path.join(d, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES,
                 [[A, 'SOC A', '1. UNO', '', '', '', '', '', ''], [B, 'SOC B', '2. DOS', '', '', '', '', '', '']])
    aeat = ['Ejercicio', 'Periodo', 'Nº Serie + Nº Factura', 'NIF  Destinatario', 'Identificador Destinatario',
            'Factura emitida por terceros o destinatario']  # con algún espacio de más, como a veces los da la AEAT
    escribir_csv(str(base / '1. UNO' / 'SII_UNO_Facturas_Emitidas.csv'), aeat, [
        ['2026', '11', 'T-1', Z, '', 'S'], ['2026', '11', 'T-1', '', 'FR99', 'N'], ['2026', '11', 'P-1', Z, '', 'N']])
    todo = (date(2026, 1, 1), date(2026, 12, 31))

    def terceros():  # (NIF, nº, contraparte) de las que expide un tercero, según el índice y según el CSV
        campo = S.CAMPOS.index
        with I.filas_estadisticas(d, *todo) as (e, _):
            del_indice = [(t[campo('nif_soc')], t[campo('num')], t[campo('nif')]) for t in e if t[campo('tercero')]]
        assert del_indice == [(x['nif_soc'], x['num'], x['nif']) for x in S.facturas(d, 'emitidas') if x['tercero']]
        return del_indice
    assert terceros() == [(A, 'T-1', Z)]  # la del otro cliente con el mismo número, no; de B no hay libro
    with I.filas_estadisticas(d, *todo) as (e, r):
        assert S.calcular_filas(e, r, *todo, sociedades={}, festivos=[])['plazos']['emitidas']['fuera'] == 3  # de 4
    os.remove(str(base / '1. UNO' / 'SII_UNO_Facturas_Emitidas.csv'))
    I.borrar()
    assert terceros() == []


def test_se_rehace_solo_cuando_cambian_los_csv(tmp_path):
    d = _consolidado(str(tmp_path / 'a'))
    assert I.al_dia(d) is True and I.al_dia(d) is False  # la segunda vez ya está al día
    os.utime(os.path.join(d, 'SII_Recibidas_Facturas.csv'), None)
    _consolidado(d, [_emi(A, '2026', '04', 'F-10', Fecha_Expedicion='2026-04-01', Base_Total='7.0')])  # una más
    assert I.facturas(d, ['emitidas'], A, 'periodo', date(2026, 4, 1), date(2026, 4, 30))['total'] == 1
    assert I.al_dia(d) is False
    otra = _consolidado(str(tmp_path / 'b'))  # otra carpeta de datos (p. ej. al unirse a un equipo)
    assert I.al_dia(otra) is True
    assert I.facturas(otra, ['emitidas'], A, 'periodo', date(2026, 4, 1), date(2026, 4, 30))['total'] == 0


def test_sin_csv_de_un_libro_el_indice_vale_igual(tmp_path):
    d = _consolidado(str(tmp_path))
    os.remove(os.path.join(d, 'SII_Recibidas_Facturas.csv'))
    res = I.facturas(d, ['emitidas', 'recibidas'], '', 'periodo', date(2025, 1, 1), date(2026, 12, 31))
    assert res['total'] == 6 and all(f['libro'] == 'emitidas' for f in res['filas'])


def test_un_indice_estropeado_o_de_otra_version_se_rehace(tmp_path):
    d = _consolidado(str(tmp_path))
    I.al_dia(d)
    db = sqlite3.connect(I.ruta())
    db.execute('PRAGMA user_version = 999')  # de otra versión del programa
    db.commit()
    db.close()
    assert I.al_dia(d) is True and I.facturas(d, ['recibidas'], '', 'periodo', date(2026, 1, 1),
                                              date(2026, 12, 31))['total'] == 3
    assert I.borrar()
    with open(I.ruta(), 'wb') as f:  # un fichero que no es una base de datos
        f.write(b'esto no es sqlite' * 100)
    assert I.al_dia(d) is True and I.facturas(d, ['emitidas'], A, 'periodo', date(2026, 1, 1),
                                              date(2026, 1, 31))['total'] == 2


def test_el_indice_va_en_la_carpeta_local(tmp_path):
    assert os.path.dirname(I.ruta()) == C.DIR_INDICE
    assert C.DIR_INDICE.startswith(str(tmp_path))  # en los tests; en el programa, %LOCALAPPDATA%\ControlSII\indice
    assert 'LOCALAPPDATA' in open(C.__file__, encoding='utf-8').read().split('DIR_INDICE =')[1].splitlines()[0]


def test_preparar_en_segundo_plano(tmp_path):
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'datos')
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cons = os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO)
    _consolidado(cons)
    escribir_csv(os.path.join(cons, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES, [[A, 'SOC', '1', '', '', '', '', '', '']])
    hilo = EN_SEGUNDO_PLANO(cfg)
    assert hilo is not None
    hilo.join(30)
    assert I.al_dia(cons) is False  # ya lo había dejado al día el hilo


def test_si_no_hay_consolidado_no_se_crea_nada(tmp_path):
    from controlsii import extraer as X
    cfg = C.nueva()
    cfg['rutas']['descargas_aeat'] = str(tmp_path / 'vacia')
    with pytest.raises(X.SinDatos):
        X.carpeta_consolidado(cfg)
    hilo = EN_SEGUNDO_PLANO(cfg)  # sin datos: el hilo termina sin hacer nada
    hilo.join(30)
    assert not os.path.exists(I.ruta())
