"""Lo que declaran los proveedores: con cuál de nuestras facturas se empareja cada una (motor/sii_proveedores.py). Datos inventados."""
from datetime import date

import pytest

import sii_proveedores as P

ENERO = date(2026, 1, 15)


def factura(num, dia, total, cuadre=''):
    return {'num': num, 'norm': P.num_factura_norm(num), 'fexp': dia, 'total': total, 'cuadre': cuadre}


SUYA = factura('A/1', ENERO, 500.0)


def test_el_mismo_numero_de_otro_anio_no_es_la_misma():
    """Quien empieza a numerar cada año repite el número: si la de este año no está, hay que decirlo."""
    assert P.buscar(SUYA, [factura('A/1', date(2018, 1, 10), 90.0), factura('A/1', date(2025, 1, 15), 480.0)]) == (None, None)


def test_entre_varias_con_el_mismo_numero_la_suya():
    de_2018, de_2025, buena = factura('A/1', date(2018, 1, 10), 90.0), factura('A/1', date(2025, 1, 15), 500.0), factura('A/1', ENERO, 500.0)
    assert P.buscar(SUYA, [de_2018, de_2025, buena]) == ('igual', buena)
    assert 'usado' not in de_2018 and 'usado' not in de_2025  # quedan libres para las suyas
    # la del mismo importe va antes que otra más cercana
    otro_importe, mismo_importe = factura('A/1', ENERO, 90.0), factura('A/1', date(2026, 2, 3), 500.0)
    assert P.buscar(SUYA, [otro_importe, mismo_importe])[1] is mismo_importe


@pytest.mark.parametrize('dia, total, es', [
    (date(2026, 2, 20), 480.0, True),    # el importe cambia, pero es de esos días
    (date(2026, 7, 14), 480.0, True),    # 180 días
    (date(2026, 7, 15), 480.0, False),   # 181
    (date(2025, 1, 15), 500.02, True),   # el mismo importe: el año puede estar mal escrito
    (None, 480.0, True)])                # sin fecha no se puede descartar
def test_el_mismo_numero_y_otro_importe_o_fecha(dia, total, es):
    assert P.buscar(SUYA, [factura('A/1', dia, total)])[0] == ('igual' if es else None)


def test_sin_fecha_no_quita_el_sitio_a_la_buena():
    buena = factura('A/1', ENERO, 480.0)
    assert P.buscar(SUYA, [factura('A/1', None, 480.0), buena])[1] is buena
    assert P.buscar(factura('A/1', None, 500.0), [factura('A/1', date(2018, 1, 10), 90.0)])[0] == 'igual'


def test_lo_demas_sigue_igual():
    assert P.buscar(SUYA, [factura('B-77', date(2026, 1, 17), 500.0)])[0] == 'numero'  # otro número, el mismo importe y casi la misma fecha
    assert P.buscar(SUYA, [factura('A/1', ENERO, 500.0, 'Contrastada')]) == (None, None)  # la AEAT ya la ha casado con otra
    nuestra = factura('A/1', ENERO, 500.0)
    assert P.buscar(SUYA, [nuestra])[0] == 'igual' and P.buscar(SUYA, [nuestra]) == (None, None)  # cada una, una vez
