"""Leer los PDF de los modelos presentados, sin librerías. Los PDF son inventados, con las etiquetas y los sitios de los de la AEAT (pdf_aeat.py)."""
import re
import zlib
from datetime import datetime
from decimal import Decimal

import pytest

import pdf_aeat as Q
from conftest import cif
from controlsii import leer_pdf as L
from controlsii import presentados as R

D = Decimal
UNA, OTRA, TERCERA = cif('B', '0010002'), cif('B', '0010006'), cif('A', '0010009')
CASILLAS = {150: D(1000), 151: D(21), 152: D(210), 15: D(300), 16: D(10), 17: D(30), 25: D('-1234567.89'), 26: D('-2.10'), 38: D('237.9'), 45: D('50.55'), 46: D('10.62'),
            62: D('10.62'), 63: D('227.28'), 65: D('227.28'), 66: D(5), 68: D('222.28'), 70: D('222.28'), 72: D(70)}


# ------------------------------------------------------------------ los modelos
def test_un_322_presentado(tmp_path):
    x = R.leer(Q.modelo_322(str(tmp_path / 'a.pdf'), '2026/11', OTRA, 'ARBEA AGRO SL', CASILLAS, dominante=UNA, justificante='3221234567890'))
    assert x['casillas'] == {**CASILLAS, 64: D(100)}
    assert {k: x[k] for k in ('modelo', 'mes', 'nif', 'nombre', 'grupo', 'redeme', 'justificante', 'cuando', 'anterior', 'sin_actividad', 'actividad', 'entidades')} == {
        'modelo': '322', 'mes': '2026/11', 'nif': OTRA, 'nombre': 'ARBEA AGRO SL', 'grupo': 'IVA0123/26', 'redeme': True, 'justificante': '3221234567890',
        'cuando': datetime(2026, 12, 22, 10, 15), 'anterior': '', 'sin_actividad': False, 'actividad': ('', ''), 'entidades': []}


def test_diciembre_complementaria_y_sin_actividad(tmp_path):
    x = R.leer(Q.modelo_322(str(tmp_path / 'a.pdf'), '2026/12', OTRA, 'ARBEA AGRO SL', {80: D(12000), 125: D(3), 88: D(12003)}, actividad=('A03', '6512'), anterior='3220000000009',
                            sin_actividad=True, redeme=False))
    assert x['actividad'] == ('A03', '6512') and x['anterior'] == '3220000000009' and x['sin_actividad'] and not x['redeme']
    assert {k: v for k, v in x['casillas'].items() if k != 64} == {80: 12000, 125: 3, 88: 12003}


def test_un_353_presentado(tmp_path):
    entidades = [(UNA, D('-4300.07'), None, '3220000000001'), (OTRA, D(0), 90, '3220000000002'), (TERCERA, D('765432.10'), 100, '3220000000003')]
    x = R.leer(Q.modelo_353(str(tmp_path / 'a.pdf'), '2026/11', UNA, 'ARBEA LOGISTICA SL', {1: D('761132.03'), 2: D(100), 8: D(100), 3: D('761032.03'), 5: D('761032.03')}, entidades))
    assert (x['modelo'], x['mes'], x['nif'], x['casillas']) == ('353', '2026/11', UNA, {1: D('761132.03'), 2: 100, 8: 100, 3: D('761032.03'), 5: D('761032.03')})
    # un resultado de cero no sale escrito: el porcentaje no se toma por él
    assert [(e['nif'], e['resultado'], e['participacion'], e['justificante']) for e in x['entidades']] == [
        (UNA, D('-4300.07'), None, '3220000000001'), (OTRA, 0, 90, '3220000000002'), (TERCERA, D('765432.10'), 100, '3220000000003')]


def test_un_303_presentado(tmp_path):
    c = {1: D(100), 3: D(4), 7: D(1000), 9: D(210), 14: D('-50.5'), 15: D('-10.6'), 168: D(10), 170: D('0.05'), 27: D('203.45'), 28: D(500), 29: D(105), 45: D(105), 46: D('98.45'), 59: D(3000),
         62: D(9), 63: D('1.89'), 64: D('98.45'), 66: D('98.45'), 110: D(300), 78: D('98.45'), 87: D('201.55'), 112: D(7), 71: D(-7), 72: D(7)}
    x = R.leer(Q.modelo_303(str(tmp_path / 'a.pdf'), '2026/11', UNA, 'ARBEA LOGISTICA SL', c, justificante='3031234567890', cuando='22-12-2026 a las 10:15:30'))
    # los tipos van impresos en el formulario, lleve algo la fila o no
    assert x['casillas'] == {**c, 2: 4, 5: 10, 8: 21, 157: D('1.75'), 169: D('0.5'), 20: D('1.4'), 23: D('5.2'), 65: 100}
    assert {k: x[k] for k in ('modelo', 'mes', 'nif', 'nombre', 'redeme', 'justificante', 'cuando', 'anterior', 'sin_actividad', 'entidades')} == {
        'modelo': '303', 'mes': '2026/11', 'nif': UNA, 'nombre': 'ARBEA LOGISTICA SL', 'redeme': False, 'justificante': '3031234567890',
        'cuando': datetime(2026, 12, 22, 10, 15), 'anterior': '', 'sin_actividad': False, 'entidades': []}


def test_diciembre_y_rectificativa_del_303(tmp_path):
    c = {80: D(12000), 94: D(3), 88: D(12003), 69: D(-50), 70: D(100), 71: D(-150), 73: D(50), 111: D(100)}
    x = R.leer(Q.modelo_303(str(tmp_path / 'a.pdf'), '2026/12', OTRA, 'ARBEA AGRO SL', c, anterior='3030000000009', actividad=('A03', '6512'), sin_actividad=True, redeme=True))
    assert (x['anterior'], x['actividad'], x['redeme'], x['sin_actividad']) == ('3030000000009', ('A03', '6512'), True, True)
    assert {k: x['casillas'].get(k) for k in c} == c


def test_un_303_trimestral_no_vale(tmp_path):
    """Es el de quien no lleva el SII o lo lleva porque quiere: aquí solo se hacen los mensuales."""
    ruta = str(tmp_path / 'a.pdf')
    una = [(416, 710, 'Ejercicio'), (452, 709.6, '2026'), (505, 710, 'Período'), (534, 709.6, '3T'), (40, 680, UNA), (145, 680, 'ARBEA')]
    with pytest.raises(L.NoSeLee, match='Es un 303 trimestral, y aquí solo se hacen los mensuales'):
        R.leer(Q.escribir(ruta, [Q._portada('303', '3031234567890', '20-10-2026 a las 10:15:30', UNA, 'ARBEA'), una]))


def test_el_numero_de_una_casilla_puede_ir_en_vertical():
    assert R._casillas([(171, 724, '6'), (171, 718, '4'), (184, 720, '100,00'), (435, 737, '63'), (516, 735, '-1.234,50'), (20, 50, '7,00')]) == {64: 100, 63: D('-1234.5')}


def test_lo_que_no_es_un_modelo_presentado(tmp_path):
    ruta = str(tmp_path / 'a.pdf')
    for textos in ([(50, 700, 'Una factura')], [(304, 731, 'Modelo 390'), (62, 623, 'Número de justificante:'), (173, 623, ' 3900000000001')], [(304, 731, 'Modelo 322')]):
        with pytest.raises(L.NoSeLee, match='No es el PDF de un 322, un 353 o un 303 presentado'):
            R.leer(Q.escribir(ruta, [textos]))
    # la portada se lee y el formulario no: se dice su justificante, para escribirlo a mano
    with pytest.raises(L.NoSeLee, match='Su justificante es el 3221234567890: puedes escribirlo a mano'):
        R.leer(Q.escribir(ruta, [Q._portada('322', '3221234567890', '22-12-2026 a las 10:15:30', UNA, 'ARBEA'), [(10, 10, '\xa4\xa6\xa8')]]))


# ------------------------------------------------------------------ el lector
def _pdf(tmp_path, contenido, fuente=b'<< /Type /Font /Subtype /Type1 /Encoding /WinAnsiEncoding >>', mas=b'', recursos=b'', cola=b''):
    """Un PDF de una página con ese contenido. mas: otros objetos, ya escritos."""
    ruta = str(tmp_path / 'a.pdf')
    with open(ruta, 'wb') as f:
        f.write(b'%%PDF-1.7\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 /Resources << /Font << /F1 5 0 R >> %s >> >> endobj\n'
                b'3 0 obj << /Type /Page /Parent 2 0 R /Contents [4 0 R] >> endobj\n4 0 obj << /Length %d >> stream\n%s\nendstream endobj\n5 0 obj %s endobj\n%s\ntrailer << /Root 1 0 R %s >>'
                % (recursos, len(contenido), contenido, fuente, mas, cola))
    return ruta


def _textos(ruta):
    return [(round(x), round(y), s) for p in L.textos(ruta) for x, y, s in p]


def test_las_ordenes_de_texto(tmp_path):
    c = (b'% un comentario (con parentesis\nq 2 0 0 2 10 20 cm BT /F1 12 Tf 5 5 Td (Uno) Tj 0 -10 TD (dos \\(2\\) \\101\\\\) Tj T* [(tr) -20 (es) -500 (cuatro)] TJ '
         b'12 TL (cinco) \' 1 0 0 1 50 60 Tm <536569 73> Tj ET Q BT 1 0 0 1 7 8 Tm (fuera) Tj (   ) Tj ET')
    assert _textos(_pdf(tmp_path, c)) == [(20, 30, 'Uno'), (20, 10, 'dos (2) A\\'), (20, -10, 'tres cuatro'), (20, -34, 'cinco'), (110, 140, 'Seis'), (7, 8, 'fuera')]


def test_las_letras_que_traduce_la_fuente(tmp_path):
    mapa = b'2 beginbfchar <0001> <0041> <0002> <00D1> endbfchar 2 beginbfrange <0010> <0012> <0061> <0020> <0021> [<0078> <00660069>] endbfrange'
    fuente = b'<< /Type /Font /Subtype /Type0 /ToUnicode 6 0 R >>'
    assert _textos(_pdf(tmp_path, b'BT /F1 9 Tf 1 0 0 1 1 1 Tm <00010002001000110012002000219999> Tj ET', fuente,
                        b'6 0 obj << /Length %d >> stream\n%s\nendstream endobj' % (len(mapa), mapa))) == [(1, 1, 'AÑabcxfi')]


def test_objetos_comprimidos_y_dibujos_dentro_de_otros(tmp_path):
    dentro = b'5 0 7 51 << /Type /Font /Subtype /Type1 >>                       << /Type /XObject >>'
    juntos = zlib.compress(dentro)
    dibujo = b'BT /F1 9 Tf 3 4 Td (dentro) Tj ET'
    ruta = _pdf(tmp_path, b'q 1 0 0 1 100 200 cm /X1 Do Q /X1 Do', b'null', (
        b'8 0 obj << /Type /XObject /Subtype /Form /Matrix [1 0 0 1 10 0] /Length %d >> stream\n%s\nendstream endobj\n'
        b'9 0 obj << /Type /ObjStm /N 2 /First 9 /Filter /FlateDecode /Length %d >> stream\n%s\nendstream endobj' % (len(dibujo), dibujo, len(juntos), juntos)), b'/XObject << /X1 8 0 R >>')
    assert _textos(ruta) == [(113, 204, 'dentro'), (13, 4, 'dentro')]


def test_un_pdf_que_no_se_puede_leer(tmp_path):
    ruta = str(tmp_path / 'b.pdf')
    for b, dice in [(b'hola', 'No es un PDF'), (b'%PDF-1.4\n', 'parece escaneado'), (b'%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R', 'parece escaneado')]:
        with open(ruta, 'wb') as f:
            f.write(b)
        with pytest.raises(L.NoSeLee, match=dice):
            L.textos(ruta)
    with pytest.raises(L.NoSeLee, match='protegido con contraseña'):
        L.textos(_pdf(tmp_path, b'BT (x) Tj ET', cola=b'/Encrypt 9 0 R'))
    with pytest.raises(L.NoSeLee, match='parece escaneado'):
        L.textos(_pdf(tmp_path, b'0 0 1 rg 10 10 50 50 re f'))


def test_un_pdf_roto_o_retorcido_no_cuelga_el_programa(tmp_path):
    """Cortado o cambiado por cualquier sitio: se lee lo que haya o se dice que no se entiende, pero nunca falla de otra forma."""
    entero = open(Q.modelo_322(str(tmp_path / 'a.pdf'), '2026/11', OTRA, 'ARBEA', CASILLAS), 'rb').read()
    ruta, claro = str(tmp_path / 'b.pdf'), re.sub(rb'\d+ 0 R', b'2 0 R', entero)
    for b in [entero[:n] for n in range(0, len(entero), 397)] + [claro, entero.replace(b'/Kids [', b'/Kids [2 0 R '), entero.replace(b'FlateDecode', b'DCTDecode'), entero.replace(b'>>', b'')]:
        with open(ruta, 'wb') as f:
            f.write(b)
        try:
            R.leer(ruta)
        except L.NoSeLee:
            pass
