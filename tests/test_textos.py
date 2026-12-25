"""Los números, las fechas y las listas que se enseñan, y los ficheros de ajustes, que no se pierden si se corta al guardar."""
import json
import os
from datetime import date, datetime
from decimal import Decimal

import pytest

from controlsii import config as C
from controlsii import textos as T


def test_numeros_e_importes():
    assert T.miles(1234567) == '1.234.567' and T.miles('999') == '999'
    assert T.plural(1, 'factura', 'facturas') == '1 factura' and T.plural(1234, 'factura', 'facturas') == '1.234 facturas'
    assert T.cifra(1294) == '1.294,00' and T.euros(Decimal('-1234567.891')) == '-1.234.567,89 €'


def test_fechas():
    assert T.dia('2026-12-25') == T.dia('2026-12-25 09:15') == T.dia(date(2026, 12, 25)) == T.dia(datetime(2026, 12, 25, 9, 15)) == '25/12/2026'
    assert T.dia('') == T.dia(None) == T.dia('2026') == ''
    assert T.dia_y_hora('2026-12-25 09:15:40') == T.dia_y_hora('2026-12-25T09:15') == '25/12/2026 09:15'
    assert T.dia_y_hora('2026-12-25') == T.dia_y_hora(None) == ''


def test_listas():
    assert [T.lista(x) for x in (['a'], ['a', 'b'], ['a', 'b', 'c'])] == ['a', 'a y b', 'a, b y c']
    assert T.lista('abcdefgh') == 'a, b, c, d, e y 3 más' and T.lista('abcdefgh', None) == 'a, b, c, d, e, f, g y h'
    assert T.mayuscula('el IVA') == 'El IVA' and T.minuscula('El IVA') == 'el IVA' and T.mayuscula('') == ''


def test_si_se_corta_al_guardar_queda_lo_de_antes(tmp_path, monkeypatch):
    """Un formato de libro aprendido, el reparto del IVA…: el fichero se escribe aparte y se cambia de una vez."""
    ruta = str(tmp_path / 'nueva' / 'ajustes.json')
    assert C.leer_json(ruta) is None
    C.escribir_json(ruta, {'año': 1, 'día': date(2026, 12, 25)})  # crea la carpeta
    assert C.leer_json(ruta) == {'año': 1, 'día': '2026-12-25'}

    def a_medias(datos, f, **k):
        f.write('{"año": ')
        raise OSError(28, 'no queda sitio en el disco')
    monkeypatch.setattr(json, 'dump', a_medias)
    with pytest.raises(OSError):
        C.escribir_json(ruta, {'año': 2})
    assert C.leer_json(ruta) == {'año': 1, 'día': '2026-12-25'}
    with open(ruta, 'w', encoding='utf-8') as f:
        f.write('{"año": ')
    assert C.leer_json(ruta) is None and os.path.isfile(ruta)  # uno estropeado: como si no estuviera
