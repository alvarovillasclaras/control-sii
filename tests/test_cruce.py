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
    assert 'cuota SII 231,00 / contabilidad 210,00' in r['A1']['detalle']
    assert (X._eu(1294), X._eu(-1234567.891), X._eu(-0.001)) == ('1.294,00', '-1.234.567,89', '0,00')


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
    assert r['N1']['resultado'] == 'Pendiente (en plazo)' and r['N1']['dias'] == 7
    assert r['N1']['detalle'] == ('7 días hábiles desde la fecha de la factura (04/12/2026). Tiene 8 de plazo: las de este '
                                  'cliente las expide un tercero o el propio cliente')
    assert r['N2']['resultado'] == 'FUERA DE PLAZO' and r['N2']['dias'] == 9
    assert r['N3']['resultado'] == 'FUERA DE PLAZO'  # las últimas de ese cliente las expide la sociedad
    assert r['N4']['resultado'] == 'FUERA DE PLAZO' and 'Tiene 8' not in r['N4']['detalle']  # un abono: rectificativa, 4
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
    assert r['N1']['resultado'] == 'En el SII solo anulada'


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
    assert r['F1']['detalle'].startswith('Se anula con AB1') and r['AB1']['detalle'].startswith('Se anula con F1')


def test_facturas_anteriores_a_lo_descargado_no_se_revisan():
    r, _, _ = cruzar([conta('E', 'VIEJA', 121, 21, fecha=date(2025, 6, 1))])
    assert r == {}
