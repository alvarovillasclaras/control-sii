"""Progreso de la descarga y ayuda: se pintan sin errores y dicen lo que tienen que decir."""
import io

from rich.console import Console

from controlsii import ayuda
from controlsii import cli
from controlsii import descarga as D

EVENTOS = [
    {'tipo': 'inicio', 'sociedades': 3},
    {'tipo': 'sociedad', 'i': 1, 'n': 3, 'nif': 'B1', 'nombre': 'EMPRESA UNO, S.L.', 'periodos': 4},
    {'tipo': 'fase', 'nif': 'B1', 'fase': 'censo'},
    {'tipo': 'paso', 'nif': 'B1', 'fase': 'proveedores', 'hecho': 0, 'total': 12, 'periodo': '2026/01'},
    {'tipo': 'paso', 'nif': 'B1', 'fase': 'libros', 'hecho': 2, 'total': 4, 'periodo': '2026/11', 'libro': 'E'},
    {'tipo': 'fase', 'nif': 'B1', 'fase': 'guardando'},
    {'tipo': 'fin_sociedad', 'nif': 'B1', 'estado': 'OK', 'registros': 1234, 'errores': 0, 'periodos': 4},
    {'tipo': 'sociedad', 'i': 2, 'n': 3, 'nif': 'B2', 'nombre': 'EMPRESA DOS, S.L.', 'periodos': 228},
    {'tipo': 'fase', 'nif': 'B2', 'fase': 'censo'},
    {'tipo': 'fin_sociedad', 'nif': 'B2', 'estado': 'NO ESTA EN EL SII', 'registros': 0, 'errores': 0},
    {'tipo': 'sociedad', 'i': 3, 'n': 3, 'nif': 'B3', 'nombre': 'EMPRESA TRES, S.L.', 'periodos': 2},
    {'tipo': 'fin_sociedad', 'nif': 'B3', 'estado': 'SIN CERTIFICADO', 'registros': 0, 'errores': 1},
    {'tipo': 'consolidado'},
    {'tipo': 'evento_desconocido'},
]


def _consola():
    buf = io.StringIO()
    return Console(file=buf, width=120, force_terminal=False, color_system=None), buf


def test_progreso_de_la_descarga():
    c, buf = _consola()
    with D.Progreso(c) as p:
        for e in EVENTOS:
            p.evento(e)
    texto = buf.getvalue()
    assert '✓ EMPRESA UNO, S.L.' in texto and '  4 meses · 1.234 facturas' in texto
    assert 'fuera del SII: no se descarga' in texto
    assert '✗ EMPRESA TRES, S.L.' in texto and 'sin certificado' in texto


def test_resumen_con_totales(monkeypatch):
    c, buf = _consola()
    monkeypatch.setattr(D.ui, 'consola', c)
    res = {'sociedades': [
        {'sociedad': 'UNO', 'estado': 'OK', 'periodos': [{'registros': 10}, {'registros': 5}]},
        {'sociedad': 'DOS', 'estado': 'NO ESTA EN EL SII', 'periodos': []},
        {'sociedad': 'TRES', 'estado': 'SIN CERTIFICADO', 'periodos': []}], 'duracion_segundos': 75}
    D.resumen(res, {'rutas': {'descargas_aeat': 'X'}})
    texto = buf.getvalue()
    assert '3 sociedades  ·  1 correcta  ·  1 fuera del SII  ·  1 sin certificado  ·  15 facturas' in texto
    assert 'quítala en «Volver a configurar»' in ' '.join(texto.split())


DETENIDA = {
    'error_general': 'Descarga detenida: no se abre la conexión segura con la AEAT (2 sociedades seguidas), así que no '
                     'se ha seguido con la que faltaba; sus periodos siguen pendientes.',
    'detenida': {'seguidas': 2, 'restantes': 1},
    'firma': {'nif': 'B1', 'resultado': 'fallo', 'proveedor': 'Gestor Central KSP', 'msg': 'sesión caducada'},
    'sociedades': [
        {'sociedad': 'UNO', 'estado': 'SIN CONEXION', 'periodos': [],
         'errores': ['No se abre la conexión segura con la AEAT con su certificado. Detalle de Windows: 0x80090304']},
        {'sociedad': 'DOS', 'estado': 'SIN CONEXION', 'periodos': [],
         'errores': ['No se abre la conexión segura con la AEAT con su certificado. Detalle de Windows: 0x80090304']},
        {'sociedad': 'TRES', 'estado': 'NO DESCARGADA', 'periodos': [], 'errores': []}],
    'duracion_segundos': 9}


def test_progreso_sin_conexion():
    c, buf = _consola()
    with D.Progreso(c) as p:
        for e in EVENTOS[:2] + [{'tipo': 'fase', 'nif': 'B1', 'fase': 'firma'},
                                {'tipo': 'fin_sociedad', 'nif': 'B1', 'estado': 'SIN CONEXION', 'registros': 0, 'errores': 1}]:
            p.evento(e)
    assert '✗ EMPRESA UNO, S.L.' in buf.getvalue() and 'sin conexión con la AEAT' in buf.getvalue()
    assert D.texto_fase({'tipo': 'fase', 'fase': 'firma'}).startswith('probando la firma del certificado')


def test_resumen_de_una_descarga_detenida(monkeypatch):
    c, buf = _consola()
    monkeypatch.setattr(D.ui, 'consola', c)
    D.resumen(DETENIDA, {'rutas': {'descargas_aeat': 'X'}})
    texto = ' '.join(buf.getvalue().split())
    assert 'Descarga detenida: no se abre la conexión segura con la AEAT' in texto
    assert ('La clave del certificado está en «Gestor Central KSP» y no ha podido firmar. Si es un gestor de '
            'certificados, ábrelo, comprueba que tienes la sesión iniciada y vuelve a lanzar la descarga.') in texto
    assert '3 sociedades · 2 sin conexión · 1 sin descargar · 0 facturas' in texto
    assert 'Detalle de Windows: 0x80090304' in texto  # el código de Windows, a la vista
    assert '«Sin conexión»' not in texto  # el consejo, una sola vez


def test_resumen_con_una_sociedad_sin_conexion(monkeypatch):
    c, buf = _consola()
    monkeypatch.setattr(D.ui, 'consola', c)
    res = {'sociedades': [{'sociedad': 'UNO', 'estado': 'OK', 'periodos': [{'registros': 7}]},
                          dict(DETENIDA['sociedades'][0])], 'firma': {'resultado': 'ok', 'proveedor': 'X'}}
    D.resumen(res, {'rutas': {'descargas_aeat': 'X'}})
    texto = ' '.join(buf.getvalue().split())
    assert '1 correcta · 1 sin conexión · 7 facturas' in texto
    assert '«Sin conexión»: no se ha podido abrir la conexión segura con la AEAT con su certificado.' in texto
    assert 'firma bien, así que el fallo parece de la AEAT o de la red' in texto


def test_consejo_segun_la_firma_de_prueba():
    sin = D.consejo_conexion({'firma': {'resultado': 'sin respuesta', 'proveedor': 'Gestor'}})
    assert sin.startswith('La clave del certificado está en «Gestor», que no ha contestado') and 'inicies sesión' in sin
    fallo = D.consejo_conexion({'firma': {'resultado': 'fallo'}})
    assert 'está en el programa que guarda tus certificados y no ha podido firmar' in fallo
    assert D.consejo_conexion({}).startswith('Si usas un gestor de certificados')


def test_ultima_descarga_detenida(tmp_path, monkeypatch):
    import json
    ruta = tmp_path / 'ultimo_resultado.json'
    ruta.write_text(json.dumps(dict(DETENIDA, fecha='2026-12-21 12:21')), encoding='utf-8')
    monkeypatch.setattr(D, 'ruta_resultado', lambda cfg: str(ruta))
    linea = cli._ultima_descarga({})
    assert linea.startswith('21/12/2026 12:21  [red]✗ detenida[/]') and 'sin conexión segura con la AEAT' in linea


def test_ayuda_todos_los_temas(monkeypatch):
    c, buf = _consola()
    monkeypatch.setattr(ayuda.ui, 'consola', c)
    lista = ayuda.temas({'rutas': {'libros_contables': r'C:\Datos\Libros'}, 'carpeta_datos': r'C:\Datos'})
    assert len(lista) >= 7 and lista[-1][1] is None
    respuestas = iter([str(i) for i in range(1, len(lista))] + ['9x', '0'])
    monkeypatch.setattr(ayuda.ui, 'preguntar', lambda *a, **k: next(respuestas))
    assert ayuda.mostrar({'rutas': {}}) == 0
    texto = buf.getvalue()
    assert 'Solo consulta' in texto and 'fuera del SII' in texto and 'Escribe un número del 0' in texto
    assert '**' not in texto and '[[' not in texto and '`' not in texto  # las marcas de la ventana, convertidas


def test_la_ayuda_de_la_consola_sale_del_mismo_contenido():
    """Un solo contenido (ayuda.guia) para la ventana y la consola: mismos temas, en el mismo orden, con las carpetas
    de este ordenador."""
    cfg = {'rutas': {'libros_contables': r'C:\Datos\Libros'}, 'carpeta_datos': r'C:\Datos'}
    lista = ayuda.temas(cfg)
    assert [t for t, _ in lista[:-1]] == [t['titulo'] for g in ayuda.guia(cfg) for t in g['temas']]
    assert any(r'C:\Datos\Libros' in (c or '') for _, c in lista)


def test_comando_ayuda_registrado(monkeypatch):
    monkeypatch.setattr('controlsii.ayuda.mostrar', lambda cfg=None: 0)
    import pytest
    with pytest.raises(SystemExit) as e:
        cli.main(['ayuda'])
    assert e.value.code == 0
