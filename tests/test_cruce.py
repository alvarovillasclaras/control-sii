"""Motor de cruce con registros del SII y facturas de contabilidad inventados."""
from datetime import date

import pytest

from conftest import cif
from controlsii import cruce as X

TIT = cif('B', '1111111')
PROV = cif('B', '4444444')
CLI = cif('A', '3333333')
HOY = date(2026, 12, 16)
FEST = X.festivos_nacionales([2026, 2027])


def sii(libro, num, total, cuota, base=None, fexp=date(2026, 11, 3), cid=None, estado='Correcta', periodo='2026/11',
        reagyp=0.0):
    return {'libro': libro, 'NIF_Titular': TIT, 'Num_Factura': num, 'Num_Factura_Norm': X.re.sub(r'[^A-Z0-9]', '', num.upper()).lstrip('0'),
            'cid': cid or (CLI if libro == 'E' else PROV), 'Contraparte_ID': cid or (CLI if libro == 'E' else PROV),
            'Contraparte_Nombre': 'X', 'total': total, 'cuota': cuota, 'base': total - cuota if base is None else base,
            'fexp': fexp, 'periodo': periodo, 'Estado': estado, 'Estado_Cuadre': '', 'anulada': estado == 'Anulada',
            'usada': False, 'Compensacion_REAGYP': str(reagyp)}


def conta(libro, num, total, cuota, fecha=date(2026, 11, 3), f_contab=None, nif=None):
    from controlsii.libros import num_factura_norm
    return {'nif_tit': TIT, 'libro': libro, 'numero': num, 'norm': num_factura_norm(num),
            'nif': nif or (CLI if libro == 'E' else PROV), 'nombre': '', 'fecha': fecha, 'f_contab': f_contab,
            'fecha_real': True, 'base': total - cuota, 'cuota': cuota, 'total': total, 'origen': 'libro.xlsx (fila 2)'}


def cruzar(facturas, emi=(), rec=(), hoy=HOY):
    res, solo, cob = X.cruzar(list(facturas), list(emi), list(rec), hoy, FEST, date(2026, 1, 1))
    return {r['numero']: r for r in res}, solo, cob


def test_correcta_aunque_cambie_el_formato_del_numero():
    r, solo, _ = cruzar([conta('E', 'FV-2026/0001', 1210, 210)], emi=[sii('E', 'FV20260001', 1210, 210)])
    assert r['FV-2026/0001']['resultado'] == 'OK' and not solo


def test_importe_distinto():
    r, _, _ = cruzar([conta('R', 'A1', 1210, 210)], rec=[sii('R', 'A1', 1331, 231)])
    assert r['A1']['resultado'] == 'Importe distinto'
    assert r['A1']['difs'] == [['Base', '1.100,00', '1.000,00', '100,00'], ['Cuota', '231,00', '210,00', '21,00'],
                               ['Total', '1.331,00', '1.210,00', '121,00']]
    assert r['A1']['detalle'] == 'Diferencia: base 100,00 · cuota 21,00 · total 121,00' and not r['A1']['nota']
    assert (X._eu(1294), X._eu(-1234567.891), X._eu(-0.001)) == ('1.294,00', '-1.234.567,89', '0,00')


def test_de_donde_sale_la_diferencia():
    """Se dice todo lo que no es igual, aunque cada parte sea un céntimo o dos, y nada de lo que coincide."""
    r, _, _ = cruzar([conta('R', 'A1', 12100.24, 2100.04), conta('R', 'A2', 6050.13, 1050.02)],
                     rec=[sii('R', 'A1', 12100.21, 2100.03), sii('R', 'A2', 6050.38, 1050.02, fexp=date(2026, 11, 5))])
    assert r['A1']['difs'] == [['Base', '10.000,18', '10.000,20', '-0,02'], ['Cuota', '2.100,03', '2.100,04', '-0,01'],
                               ['Total', '12.100,21', '12.100,24', '-0,03']]
    assert r['A2']['difs'] == [['Base', '5.000,36', '5.000,11', '0,25'], ['Total', '6.050,38', '6.050,13', '0,25']]
    assert r['A2']['nota'] == 'Fecha de expedición: 05/11/2026 en el SII y 03/11/2026 en la contabilidad'
    assert X.explicacion(r['A2']) == 'Diferencia: base 0,25 · total 0,25. ' + r['A2']['nota']
    # sin columna de total en el libro no se dice nada de él: no se sabe cuál es
    r, _, _ = cruzar([dict(conta('R', 'A1', 1210, 210), total_real=False)], rec=[sii('R', 'A1', 1220, 210)])
    assert r['A1']['difs'] == [['Base', '1.010,00', '1.000,00', '10,00']]


@pytest.mark.parametrize('texto, difs, resto', [
    ('total SII 12.100,21 / contabilidad 12.100,24', [['Total', '12.100,21', '12.100,24', '-0,03']], ''),
    ('Estado en la AEAT: AceptadaConErrores. cuota SII 231,00 / contabilidad -210,00; total SII 1.331,00 / contabilidad 790,00. Fecha X',
     [['Cuota', '231,00', '-210,00', '441,00'], ['Total', '1.331,00', '790,00', '541,00']], 'Estado en la AEAT: AceptadaConErrores. Fecha X'),
    ('cuota distinta', [], 'cuota distinta')])
def test_las_diferencias_de_una_comparacion_de_antes(texto, difs, resto):
    """Hasta la 0.2.49 se escribían seguidas. La última comparación se ve bien sin tener que repetirla."""
    assert X.difs_de_antes(texto) == (difs, resto)


def test_las_que_la_contabilidad_no_envia_al_sii_no_van_fuera_de_plazo():
    vieja, reciente = date(2026, 1, 20), date(2026, 12, 15)
    no = lambda *a, **k: dict(conta(*a, **k), excluida=True)  # noqa: E731
    r, _, _ = cruzar([no('E', 'F1', 121, 21, fecha=vieja), no('E', 'AB1', -121, -21, fecha=vieja), no('R', 'P1', 242, 42, fecha=reciente),
                      no('E', 'SF', 50, 0, fecha=None), no('E', 'AN', 363, 63, fecha=vieja), no('E', 'EN', 484, 84), conta('E', 'F2', 121, 21, fecha=vieja)],
                     emi=[sii('E', 'AN', 363, 63, fexp=vieja, estado='Anulada'), sii('E', 'EN', 484, 84)])
    assert {k: x['resultado'] for k, x in r.items()} == {
        **dict.fromkeys(('F1', 'AB1', 'P1', 'SF', 'AN'), X.EXCLUIDA), 'EN': 'OK', 'F2': 'FUERA DE PLAZO'}
    marcada = 'Marcada en la contabilidad para no enviarse al SII'
    assert r['P1']['detalle'] == r['AN']['detalle'] == marcada and (r['F1']['detalle'], r['F1']['nota']) == ('Se anula con AB1', marcada)
    assert r['EN']['detalle'] == marcada + ', pero está'  # se compara como las demás


def test_dentro_de_la_tolerancia_es_correcta():
    r, _, _ = cruzar([conta('R', 'A1', 1210.01, 210)], rec=[sii('R', 'A1', 1210, 210)])
    assert r['A1']['resultado'] == 'OK'


def test_retencion_de_irpf_no_es_diferencia():
    # base 1000, IVA 210, retención 15 %: la contabilidad lleva el total neto (1060)
    r, _, _ = cruzar([conta('R', 'A1', 1060, 210)], rec=[sii('R', 'A1', 1210, 210, base=1000)])
    assert r['A1']['resultado'] == 'OK' and 'retención del 15' in r['A1']['detalle']


def test_retencion_solo_sobre_la_parte_con_iva():
    # un notario: 1000 de honorarios con IVA (210) y retención (150), y 80 de suplidos, sin ninguno de los dos
    notario = sii('R', 'N1', 1290, 210, base=1080)
    r, _, _ = cruzar([conta('R', 'N1', 1140, 210)], rec=[notario])
    assert r['N1']['resultado'] == 'OK' and 'retención del 15' in r['N1']['detalle']
    r, _, _ = cruzar([conta('R', 'N1', 1120, 210)], rec=[dict(notario, usada=False)])  # 20 € menos: ya no es la retención
    assert r['N1']['resultado'] == 'Importe distinto'


def test_iva_autoliquidado_no_es_diferencia():
    r, _, _ = cruzar([conta('R', 'UE1', 1000, 0)], rec=[sii('R', 'UE1', 1210, 210, base=1000)])
    assert r['UE1']['resultado'] == 'OK' and 'autoliquidado' in r['UE1']['detalle']


def test_inversion_del_sujeto_pasivo_con_la_cuota_autoliquidada_en_la_contabilidad():
    # el SII (consolidado) lleva la cuota autoliquidada aparte (Cuota_ISP) y fuera del total
    def isp(num):
        s = sii('R', num, 1000, 0, base=1000)
        s['cuota_isp'] = 210.0
        return s
    r, _, _ = cruzar([conta('R', 'IC1', 1000, 210), conta('R', 'IC2', 1210, 210), conta('R', 'IC3', 1000, 100)],
                     rec=[isp('IC1'), isp('IC2'), isp('IC3')])
    assert r['IC1']['resultado'] == 'OK' and 'inversión del sujeto pasivo' in r['IC1']['detalle']
    assert r['IC2']['resultado'] == 'OK'  # con el IVA autoliquidado sumado al total
    assert r['IC3']['resultado'] == 'Importe distinto'


def test_compensacion_reagyp_no_es_diferencia():
    r, _, _ = cruzar([conta('R', 'AG1', 1000, 120)], rec=[sii('R', 'AG1', 1000, 0, base=1000, reagyp=120)])
    assert r['AG1']['resultado'] == 'OK' and 'REAGYP' in r['AG1']['detalle']


@pytest.mark.parametrize('fecha, esperado', [(date(2026, 12, 14), 'Pendiente (en plazo)'),
                                             (date(2026, 11, 20), 'FUERA DE PLAZO')])
def test_plazo_de_4_dias_habiles(fecha, esperado):
    r, _, _ = cruzar([conta('E', 'N1', 121, 21, fecha=fecha)])
    assert r['N1']['resultado'] == esperado


def test_en_fin_de_semana_el_plazo_ya_ha_acabado():
    """Las del lunes 14/12/2026 tienen hasta el viernes 18: si se compara el sábado o el domingo, ya van tarde."""
    lunes, martes = conta('E', 'L', 121, 21, fecha=date(2026, 12, 14)), conta('E', 'M', 121, 21, fecha=date(2026, 12, 15))
    r, _, _ = cruzar([lunes, martes], hoy=date(2026, 12, 18))
    assert r['L']['resultado'] == r['M']['resultado'] == 'Pendiente (en plazo)'
    assert r['L']['detalle'] == '4 días hábiles desde la fecha de la factura (14/12/2026)'
    assert (r['L']['hasta'], r['M']['hasta']) == ('2026-12-18', '2026-12-21')  # hasta qué día se puede enviar cada una
    for dia in (19, 20):
        r, _, _ = cruzar([lunes, martes], hoy=date(2026, 12, dia))
        assert r['L']['resultado'] == 'FUERA DE PLAZO' and r['M']['resultado'] == 'Pendiente (en plazo)'
        assert r['L']['detalle'] == '4 días hábiles desde la fecha de la factura (14/12/2026): el plazo acabó el 18/12/2026'


def test_8_dias_para_los_clientes_a_los_que_factura_un_tercero():
    """La contabilidad no dice quién expide la factura: se mira la última de ese cliente en el SII. Hoy es 16/12/2026."""
    def ante(num, fexp, tercero, **v):
        return dict(sii('E', num, 121, 21, fexp=fexp, **v), tercero=tercero)
    otro, dia4, dia2 = cif('B', '5555555'), date(2026, 12, 4), date(2026, 12, 2)  # hace 7 y 9 días hábiles (el 8, festivo)
    emi = [ante('T-1', date(2026, 10, 5), False), ante('T-2', date(2026, 11, 5), True),
           ante('T-3', date(2026, 11, 20), False, estado='Anulada'),  # las anuladas no dicen nada
           ante('P-1', date(2026, 10, 5), True, cid=otro), ante('P-2', date(2026, 11, 5), False, cid=otro)]
    r, _, _ = cruzar([conta('E', 'N1', 121, 21, fecha=dia4), conta('E', 'N2', 121, 21, fecha=dia2),
                      conta('E', 'N3', 121, 21, fecha=dia4, nif=otro), conta('E', 'N4', -50, -10, fecha=dia4),
                      conta('R', 'N5', 121, 21, fecha=dia4, nif=CLI)], emi=emi)
    assert r['N1']['resultado'] == 'Pendiente (en plazo)' and r['N1']['dias'] == 7 and r['N1']['hasta'] == '2026-12-17'
    assert r['N1']['detalle'] == '7 días hábiles desde la fecha de la factura (04/12/2026)'
    assert r['N1']['nota'] == 'Tiene 8 de plazo: las de este cliente las expide un tercero o el propio cliente'
    assert r['N2']['resultado'] == 'FUERA DE PLAZO' and r['N2']['dias'] == 9
    assert r['N3']['resultado'] == 'FUERA DE PLAZO'  # las últimas de ese cliente las expide la sociedad
    assert r['N4']['resultado'] == 'FUERA DE PLAZO' and not r['N4']['nota']  # un abono: rectificativa, 4
    assert r['N5']['resultado'] == 'FUERA DE PLAZO'  # en las recibidas no cuenta


def test_cargar_sii_dice_quien_expide_cada_emitida(tmp_path):
    from sii_comun import escribir_csv
    from sii_consolidado import CAB_EMI
    cons = tmp_path / '00. CONSOLIDADO'
    filas = [[dict(NIF_Titular=TIT, Ejercicio='2026', Periodo='11', Num_Factura=n, Contraparte_ID=CLI, Emitida_Por_Tercero=m,
                   Fecha_Expedicion='2026-11-03', Total_Factura='121.0').get(c, '') for c in CAB_EMI]
             for n, m in (('T-1', 'S'), ('P-1', 'N'), ('V-1', ''))]
    escribir_csv(str(cons / 'SII_Emitidas_Facturas.csv'), CAB_EMI, filas)
    escribir_csv(str(cons / 'SII_Sociedades.csv'), ['NIF', 'Sociedad', 'Carpeta'], [[TIT, 'UNA', '1. UNA']])
    emi, rec = X.cargar_sii(str(tmp_path))
    assert [(r['Num_Factura'], r['tercero']) for r in emi] == [('T-1', True), ('P-1', False), ('V-1', False)] and rec == []


def test_recibidas_cuentan_el_plazo_desde_la_fecha_contable():
    r, _, _ = cruzar([conta('R', 'R1', 121, 21, fecha=date(2026, 10, 1), f_contab=date(2026, 12, 15))])
    assert r['R1']['resultado'] == 'Pendiente (en plazo)'


def test_solo_anulada_en_el_sii():
    r, _, _ = cruzar([conta('E', 'N1', 121, 21)], emi=[sii('E', 'N1', 121, 21, estado='Anulada')])
    assert r['N1']['resultado'] == 'En el SII solo anulada' and r['N1']['detalle'] == 'En el SII solo consta anulada'
    assert r['N1']['nota'] == '30 días hábiles desde la fecha de la factura (03/11/2026)'


def test_recibida_con_otro_nif_casa_por_numero_e_importe():
    r, _, _ = cruzar([conta('R', 'A1', 121, 21, nif=cif('B', '9999999'))], rec=[sii('R', 'A1', 121, 21)])
    assert r['A1']['resultado'] == 'OK' and 'solo por nº de factura' in r['A1']['detalle']


def test_solo_en_el_sii_dentro_de_los_meses_del_libro_y_sin_registros_a_cero():
    emi = [sii('E', 'N1', 121, 21), sii('E', 'N2', 242, 42), sii('E', 'CERO', 0, 0),
           sii('E', 'ANTIGUO', 121, 21, periodo='2026/01')]
    _, solo, cob = cruzar([conta('E', 'N1', 121, 21)], emi=emi)
    assert [s['Num_Factura'] for s in solo] == ['N2']
    assert cob[(TIT, 'E')] == ['2026/11']


def test_factura_y_abono_sin_enviar_que_se_anulan():
    r, _, _ = cruzar([conta('E', 'F1', 121, 21, fecha=date(2026, 1, 20)), conta('E', 'AB1', -121, -21, fecha=date(2026, 1, 20))])
    assert r['F1']['resultado'] == 'FUERA DE PLAZO'
    assert r['F1']['detalle'] == 'Se anula con AB1' and r['AB1']['detalle'] == 'Se anula con F1'
    assert 'días hábiles desde la fecha de la factura (20/01/2026)' in r['F1']['nota']


def test_facturas_anteriores_a_lo_descargado_no_se_revisan():
    r, _, _ = cruzar([conta('E', 'VIEJA', 121, 21, fecha=date(2025, 6, 1))])
    assert r == {}
