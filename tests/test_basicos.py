from datetime import date

import pytest

from conftest import cif
from controlsii import nif as N
from controlsii import libros as L
from controlsii import cruce as X
import sii_comun


# ---------------------------------------------------------------- NIF
@pytest.mark.parametrize('valor', [cif('B', '1234567'), cif('A', '7654321'), '12345678Z', 'X1234567L'])
def test_nif_validos(valor):
    assert N.validar(valor)[1] is None


@pytest.mark.parametrize('valor', ['B12345678', '12345678A', 'X1234567A', 'B1234', ''])
def test_nif_invalidos(valor):
    assert N.validar(valor)[1]


def test_nif_normaliza_prefijo_y_signos():
    c = cif('B', '1234567')
    assert N.normalizar('es-%s-%s' % (c[:4], c[4:])) == c
    assert N.es_sociedad(c) and not N.es_sociedad('12345678Z')


# ---------------------------------------------------------------- importes y fechas
@pytest.mark.parametrize('texto, esperado', [
    ('1.234,56', 1234.56), ('1,234.56', 1234.56), ('-1234,5', -1234.5), ('(1.234,56)', -1234.56),
    ('1.234', 1234.0), ('1.5', 1.5), ('2.000.000', 2000000.0), ('12,5 €', 12.5), ('€1 181,43', 1181.43),
    ('-€48 557,69', -48557.69), ('1234.56-', -1234.56), (1500, 1500.0), ('', None), ('-', None), ('abc', None),
])
def test_importes(texto, esperado):
    assert L.importe(texto) == esperado


@pytest.mark.parametrize('valor', ['16/12/2026', '2026-12-16', '16-12-26', '16.12.2026', 46372, '20261216',
                                   '2026-12-16 00:00:00'])
def test_fechas(valor):
    assert L.fecha(valor) == date(2026, 12, 16)


def test_numero_factura_normalizado():
    assert L.num_factura_norm('FV-2026/0001') == 'FV20260001'
    assert L.num_factura_norm('000123') == '123'


# ---------------------------------------------------------------- festivos
@pytest.mark.parametrize('anio, pascua', [(2017, date(2017, 4, 16)), (2024, date(2024, 3, 31)),
                                         (2025, date(2025, 4, 20)), (2027, date(2027, 3, 28)),
                                         (2038, date(2038, 4, 25))])
def test_pascua(anio, pascua):
    assert sii_comun.pascua(anio) == pascua


def test_festivos_nacionales():
    f = sii_comun.festivos_nacionales([2027])
    assert date(2027, 3, 26) in f  # Viernes Santo
    assert date(2027, 12, 8) in f and date(2027, 1, 6) in f
    assert len(f) == 10


def test_festivos_adicionales(tmp_path, monkeypatch):
    extra = tmp_path / 'festivos_adicionales.txt'
    extra.write_text('# comentario\n2027-02-28\n', encoding='utf-8')
    monkeypatch.setattr(sii_comun, 'ruta_festivos_adicionales', lambda: str(extra))
    assert date(2027, 2, 28) in sii_comun.festivos([2027])


@pytest.mark.parametrize('caso, esperado', [
    (dict(emitida=True, anio=2026), (4, True)),
    (dict(emitida=True, anio=2026, tercero=True), (8, True)),
    (dict(emitida=False, anio=2026), (4, True)),
    (dict(emitida=False, anio=2026, tercero=True), (4, True)),              # en las recibidas no cuenta quién la expide
    (dict(emitida=True, anio=2026, tipo='R1', tercero=True), (4, False)),   # rectificativa: 4 siempre, y sin el tope
    (dict(emitida=False, anio=2026, tipo='R4', deducible=-21.0), (4, False)),
    (dict(emitida=False, anio=2026, tipo='R1', deducible=21.0), (4, True)),  # aumenta lo deducido: como las demás recibidas
    (dict(emitida=True, anio=2017), (8, True)), (dict(emitida=False, anio=2017, tipo='R1'), (8, False)),
    (dict(emitida=True, anio=None, tipo='F2'), (4, True))])
def test_plazo_para_llevar_cada_factura_al_sii(caso, esperado):
    from sii_comun import plazo_sii
    assert plazo_sii(**caso) == esperado


def test_el_plazo_acaba_con_su_ultimo_dia_habil():
    """Lo del lunes 14 tiene hasta el viernes 18: el sábado y el domingo siguen siendo 4 días hábiles, pero ya es tarde."""
    from sii_comun import plazo_vencido, ultimo_dia, ultimo_habil
    fest = X.festivos_nacionales([2026, 2027])
    vencido = lambda d: plazo_vencido(X.dias_habiles(date(2026, 12, 14), d, fest), 4, d, fest)  # noqa: E731
    assert [d for d in range(14, 23) if vencido(date(2026, 12, d))] == [19, 20, 21, 22]
    assert not plazo_vencido(3, 4, date(2026, 12, 19), fest)  # un sábado, con un día por delante
    assert ultimo_habil(date(2026, 12, 20), fest) == ultimo_habil(date(2026, 12, 18), fest) == date(2026, 12, 18)
    assert ultimo_habil(date(2026, 12, 8), fest) == date(2026, 12, 7)  # festivo
    assert [ultimo_dia(date(2026, 12, d), 4, fest).day for d in (14, 12, 3)] == [18, 17, 10]  # un sábado empieza a contar el lunes; el 8, festivo


def test_ultimo_dia_para_el_sii_si_el_15_no_es_habil():
    from sii_comun import limite_sii
    fest = X.festivos_nacionales([2025, 2026, 2027])
    assert limite_sii(2026, 11, fest) == date(2026, 12, 15)
    assert limite_sii(2026, 12, fest) == date(2027, 1, 15)   # el año siguiente
    assert limite_sii(2025, 7, fest) == date(2025, 8, 18)    # el ejemplo de la AEAT: el 15 de agosto es festivo, y viernes
    assert limite_sii(2026, 10, fest) == date(2026, 11, 16)  # cae en domingo


def test_dias_habiles_saltan_festivos_y_fines_de_semana():
    f = X.festivos_nacionales([2026, 2027])
    assert X.dias_habiles(date(2026, 12, 23), date(2026, 12, 31), f) == 5   # Navidad
    assert X.dias_habiles(date(2027, 3, 24), date(2027, 3, 30), f) == 3     # Viernes Santo
    assert X.dias_habiles(date(2026, 12, 31), date(2026, 12, 1), f) == 0
