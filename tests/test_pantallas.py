"""Progreso de la descarga y ayuda: se pintan sin errores y dicen lo que tienen que decir."""
import io
import os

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


# ------------------------------------------------------------------ los avisos, en claro
TLS = 'Anulada la solicitud: No se puede crear un canal seguro SSL/TLS.'
EN_USO = r"01. UNO\SII_UNO_Libros_Registro.xlsx ([WinError 5] Acceso denegado: 'C:\\Users\\ana\\x.tmp' -> 'C:\\Users\\ana\\y')"


def _texto(frases):
    c, buf = _consola()
    for f in frases:
        c.print(D.ui._m(f))
    return ' '.join(buf.getvalue().split())


def test_cada_aviso_en_claro():
    """Cada aviso que deja el motor se cuenta con palabras de cualquiera y con qué hacer, agrupado por tipo y causa;
    el texto técnico sigue en el registro (y aquí, solo si no se sabe qué quiere decir)."""
    t = _texto(D.explicar({'errores': [
        'Facturas recibidas 2026/11: Se excedió el tiempo de espera de la operación',
        'Facturas emitidas 2026/11: Se excedió el tiempo de espera de la operación',
        'Facturas emitidas 2026/12: HTTP 503: Servicio no disponible (mantenimiento SSL)',
        'Facturas recibidas 2026/12: HTTP 403: Forbidden',
        'Proveedores: 2026/09: Se ha forzado la interrupción de una conexión existente por el host remoto',
        'Facturas recibidas 2017/07: la descarga trae 3 registros de otro titular o periodo (p. ej. B00000009 2017/07)',
        'La AEAT dice que no está en el censo del SII (¿se ha dado de baja?)'], 'no_copiados': [EN_USO]}))
    assert ('No se han podido bajar las facturas recibidas de 2026/11 y las emitidas de 2026/11: la AEAT ha tardado '
            'demasiado en contestar. Se quedan como estaban. Suele ser pasajero') in t
    assert 'las facturas emitidas de 2026/12: la AEAT ha dado un error en su servidor' in t  # el código manda
    assert 'las facturas recibidas de 2026/12: la AEAT no ha aceptado el certificado para esta consulta' in t
    assert ('No se han podido leer las facturas que le han declarado sus proveedores en 2026/09: se ha cortado la '
            'conexión con la AEAT. Se conserva lo que ya había.') in t
    assert ('Lo que ha devuelto la AEAT de las facturas recibidas de 2017/07 no se ha guardado: trae registros de otra '
            'sociedad o de otro mes. Si la sociedad cambió de NIF') in t
    assert 'La AEAT dice que ya no está en el censo del SII' in t
    assert ('No se ha podido sustituir SII_UNO_Libros_Registro.xlsx: estaba abierto o en uso. Ciérralo; se pondrá al '
            'día en la siguiente descarga.') in t
    assert 'WinError' not in t and 'Users' not in t and 'excedió' not in t  # lo técnico, en el registro


def test_avisos_sin_traduccion_y_ficheros():
    assert D.explicar({'errores': [], 'no_copiados': []}) == [] and D.explicar({}) == []
    t = _texto(D.explicar({'errores': ['Facturas emitidas 2026/12: Respuesta [rara] que no se conoce',
                                       'sii_actualizar.py aplicar ha fallado: Traceback (most recent call last):\n'
                                       '  File "x", line 1\nValueError: algo raro',
                                       'No hay certificado vigente con clave privada para B00000001 en el almacen'],
                           'no_copiados': [EN_USO.replace('UNO_Libros_Registro.xlsx', 'DOS.xlsx'),
                                           r'00. CONSOLIDADO\SII_Sociedades.csv ([WinError 32] lo tiene otro proceso)',
                                           r'x\SII_TRES.xlsx ([WinError 3] No se encuentra la ruta)']}))
    assert ('No se han podido bajar las facturas emitidas de 2026/12 (Respuesta [rara] que no se conoce). Se quedan '
            'como estaban. Vuelve a descargar más tarde y, si se repite, usa «Enviar un problema».') in t
    assert 'No se ha podido guardar lo descargado, así que sus ficheros siguen como estaban (ValueError: algo raro)' in t
    assert 'No hay en Windows un certificado vigente suyo con la clave privada' in t and 'B00000001' not in t
    assert 'No se han podido sustituir SII_DOS.xlsx y SII_Sociedades.csv: estaban abiertos o en uso. Ciérralos' in t
    assert 'No se ha podido sustituir SII_TRES.xlsx ([WinError 3] No se encuentra la ruta)' in t


def test_resumen_explica_lo_que_no_se_ha_podido_sustituir(monkeypatch):
    """La sociedad que solo tiene un fichero sin sustituir también dice por qué: antes salía «con avisos» sin más."""
    c, buf = _consola()
    monkeypatch.setattr(D.ui, 'consola', c)
    res = {'sociedades': [{'sociedad': 'EMPRESA UNO, S.L.', 'estado': 'CON ERRORES', 'periodos': [{'registros': 9}],
                           'errores': [], 'no_copiados': [EN_USO]},
                          {'sociedad': 'EMPRESA DOS, S.L.', 'estado': 'OK', 'periodos': [{'registros': 4}]}],
           'consolidado': 'No se ha podido copiar SII_Consolidado.xlsx (abierto?). Queda en C:\\trabajo\\out'}
    D.resumen(res, {'rutas': {'descargas_aeat': 'X'}})
    texto = ' '.join(buf.getvalue().split())
    assert '⚠ EMPRESA UNO, S.L. – No se ha podido sustituir SII_UNO_Libros_Registro.xlsx' in texto  # «S.L.», con punto
    assert 'EMPRESA DOS, S.L. –' not in texto  # la correcta no tiene nada que contar
    assert 'No se ha podido sustituir SII_Consolidado.xlsx: estaba abierto o en uso' in texto and 'trabajo' not in texto


def test_resumen_junta_las_sociedades_con_los_mismos_avisos(monkeypatch):
    """Cuando falla la AEAT, falla para todas: el mismo aviso se cuenta una vez, no una por sociedad."""
    avisos = ['Facturas recibidas 2026/11: ' + TLS, 'Facturas emitidas 2026/11: ' + TLS]
    socs = [{'sociedad': n, 'estado': 'CON ERRORES', 'periodos': [], 'errores': list(avisos)} for n in ('UNO', 'DOS', 'TRES')]
    for todas, esperado in ((socs, 'Las 3 sociedades'), (socs[:2] + [{'sociedad': 'TRES', 'estado': 'OK'}], 'UNO y DOS')):
        c, buf = _consola()
        monkeypatch.setattr(D.ui, 'consola', c)
        D.resumen({'sociedades': todas}, {'rutas': {'descargas_aeat': 'X'}})
        texto = ' '.join(buf.getvalue().split())
        assert texto.count('no se ha podido abrir la conexión segura con la AEAT') == 1 and '⚠ ' + esperado in texto


def test_el_consolidado_en_claro():
    assert D.explicar_consolidado('No se ha podido copiar SII_Facturas_Recibidas.csv, SII_Consolidado.xlsx (abierto?). '
                                  'Queda en C:\\x').startswith('No se han podido sustituir SII_Facturas_Recibidas.csv y '
                                                               'SII_Consolidado.xlsx: estaban abiertos o en uso')
    assert 'no se ha podido escribir' in D.explicar_consolidado('Los CSV estan al dia, pero SII_Consolidado.xlsx ha '
                                                                'fallado: disco lleno')
    assert D.explicar_consolidado('ERROR: Traceback\nOSError: sin sitio').startswith('No se ha podido hacer el '
                                                                                     'consolidado ([grey62]OSError')


def test_el_registro_de_la_ultima_descarga(tmp_path, monkeypatch):
    """Solo un sii_*.log de la carpeta de registros, aunque el resultado diga otra ruta; y el resultado lo nombra."""
    cfg = {'rutas': {'logs': str(tmp_path), 'descargas_aeat': 'X'}}
    assert D.registro_ultimo(cfg) is None
    viejo, nuevo = tmp_path / 'sii_2026-12-20_0900.log', tmp_path / 'sii_2026-12-21_1753.log'
    for f, t in ((viejo, 1000), (nuevo, 2000)):
        f.write_text('registro', encoding='utf-8')
        os.utime(f, (t, t))
    (tmp_path / 'otro.log').write_text('x', encoding='utf-8')
    assert D.registro_ultimo(cfg, {'log': r'C:\otra\carpeta\sii_2026-12-20_0900.log'}) == str(viejo)
    assert D.registro_ultimo(cfg, {'log': r'..\..\Windows\win.ini'}) == str(nuevo)  # el más reciente
    assert D.registro_ultimo(cfg, {'log': r'..\..\Windows\win.ini'}, exacto=True) is None
    c, buf = _consola()
    monkeypatch.setattr(D.ui, 'consola', c)
    D.resumen({'sociedades': [], 'log': str(nuevo), 'duracion_segundos': 5}, cfg)
    plano = ''.join(buf.getvalue().split())  # una ruta larga (la de la CI) sigue en la línea de abajo, sangrada
    assert 'Registro' in plano and 'sii_2026-12-21_1753.log' in plano


def test_el_motivo_lleva_el_codigo_http():
    import sii_actualizar as SA
    assert SA.motivo_descarga({'status': 503, 'msg': ' Servicio \n no disponible '}) == 'HTTP 503: Servicio no disponible'
    assert SA.motivo_descarga({'status': 404}) == 'HTTP 404'
    assert SA.motivo_descarga({'status': 0, 'msg': TLS}) == TLS
    assert SA.motivo_descarga({'status': 200, 'msg': ''}) == 'la AEAT no ha devuelto nada'
