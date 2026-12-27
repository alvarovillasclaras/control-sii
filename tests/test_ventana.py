"""Ventana de escritorio: la parte de Python (API, puente de preguntas, datos del Inicio). Sin abrir ninguna ventana:
pywebview se sustituye por un objeto que recoge lo que se le manda. Datos inventados."""
import json
import os
import re
import time
from datetime import date

import pytest

from controlsii import config as C
from controlsii import descarga as D
from controlsii import ui
from controlsii.ventana import WEB
from controlsii.ventana import api as A
from sii_comun import escribir_csv


class VentanaFalsa:
    def __init__(self):
        self.js = []
        self.titulos = []

    def evaluate_js(self, s):
        self.js.append(s)

    def set_title(self, titulo):
        self.titulos.append(titulo)

    def mensajes(self, funcion):
        out = []
        for s in list(self.js):
            if s.startswith(funcion + '('):
                out.append(json.loads(s[len(funcion) + 1:-1]))
        return out


def _api():
    a = A.Api()
    a._ventana = VentanaFalsa()
    return a


def _esperar(cond, segundos=10):
    fin = time.time() + segundos
    while time.time() < fin:
        r = cond()
        if r:
            return r
        time.sleep(0.02)
    raise AssertionError('no ha llegado lo esperado')


def test_colores_legibles_sobre_blanco():
    for c in ('#9e9e9e', '#8fa9c4', '#ffff00', '#00ff00', '#ffffff'):
        r, g, b = (int(A.legible(c)[i:i + 2], 16) for i in (1, 3, 5))
        assert 1.05 / (A._luminancia(r, g, b) + 0.05) >= 4.5
    assert A.legible('#141a23') == '#141a23'  # lo que ya se lee no cambia


def test_el_html_va_escapado():
    h = A.pintado(lambda: ui.texto(ui.escape('<script>alert(1)</script> & <b>')))
    assert '<script>' not in h and '&lt;script&gt;' in h and '\x1b' not in h


def test_tira_de_meses():
    cfg = {'sociedades': [{'nif': n, 'nombre': 'EMPRESA %s' % n[-1], 'carpeta': n} for n in
                          ('B00000001', 'B00000002', 'B00000003', 'B00000004')]}
    ctl = {'B00000001': {'Rec_Cerrado_Hasta': '2026/11', 'Emi_Cerrado_Hasta': '2026/11'},
           'B00000002': {'Rec_Cerrado_Hasta': '2026/11', 'Emi_Cerrado_Hasta': '2026/09'},  # manda el más atrasado
           'B00000003': {'Rec_Cerrado_Hasta': '2026/11', 'Emi_Cerrado_Hasta': '2026/11'}}
    res = {'sociedades': [{'sociedad': 'EMPRESA 3', 'estado': 'NO ESTA EN EL SII'}]}
    uno, dos, tres, cuatro = A.tiras(cfg, ctl, res, hoy=date(2026, 12, 17))
    estados = lambda t: [c['estado'] for c in t['celdas']]  # noqa: E731
    assert estados(uno) == ['ok'] * 10 + ['ultimo', 'curso'] and (uno['texto'], uno['periodo']) == ('Al día hasta', '2026/11')
    assert estados(dos) == ['ok'] * 8 + ['ultimo', 'falta', 'falta', 'curso'] and dos['texto'] == 'Cerrado hasta'
    assert estados(tres) == ['fuera'] * 12 and tres['texto'] == 'No está en el SII'
    assert estados(cuatro) == ['falta'] * 11 + ['curso'] and cuatro['texto'] == 'Sin meses cerrados'
    assert [t['faltan'] for t in (uno, dos, tres, cuatro)] == [0, 2, 0, 11]
    # en enero se siguen viendo los meses que toca descargar entonces, no un año casi vacío
    enero = A.tiras(cfg, ctl, res, hoy=date(2027, 1, 10))[0]
    assert [enero['celdas'][i]['periodo'] for i in (0, -1)] == ['2026/02', '2027/01']
    assert estados(enero) == ['ok'] * 9 + ['ultimo', 'curso', 'curso'] and enero['texto'] == 'Al día hasta'


def test_un_mes_no_falta_hasta_que_se_puede_cerrar():
    """Un mes se cierra el día 16 del siguiente: antes, el anterior sigue abierto. Contarlo como pendiente desde el día
    1 decía «falta» en todas las sociedades la primera quincena de cada mes."""
    cfg = {'sociedades': [{'nif': 'B00000001', 'nombre': 'UNO', 'carpeta': '1'}]}
    ctl = {'B00000001': {'Rec_Cerrado_Hasta': '2026/10', 'Emi_Cerrado_Hasta': '2026/10'}}
    dia15, dia16 = (A.tiras(cfg, ctl, {}, hoy=date(2026, 12, d))[0] for d in (15, 16))
    assert (dia15['texto'], dia15['faltan']) == ('Al día hasta', 0)
    assert [c['estado'] for c in dia15['celdas']][-3:] == ['ultimo', 'curso', 'curso']
    assert (dia16['texto'], dia16['faltan']) == ('Cerrado hasta', 1)
    assert [c['estado'] for c in dia16['celdas']][-3:] == ['ultimo', 'falta', 'curso']


def test_datos_del_inicio(tmp_path):
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'datos')
    cfg['sociedades'] = [{'nif': 'B00000001', 'nombre': 'EMPRESA UNO, S.L.', 'carpeta': '1. EMPRESA UNO'}]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')  # sin el resultado que dejan otros tests
    escribir_csv(os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES,
                 [['B00000001', 'EMPRESA UNO, S.L.', '1', '2026/11', '', '', '2026/11', '', '']])
    C.guardar(cfg)
    d = A.Api().inicio()
    json.dumps(d)  # todo lo que va a la ventana se puede mandar
    assert d['configurado'] and d['sociedades'] == 1 and d['tiras'][0]['nombre'] == 'EMPRESA UNO, S.L.'
    assert d['programa'] == 'solo cuando la lances tú' and d['ultima'] is None


def test_flujo_con_preguntas_de_ida_y_vuelta(monkeypatch):
    resultado = []

    def flujo():
        ui.titulo('Prueba de ventana', 'Subtítulo')
        ui.texto('Texto de contexto')
        resultado.append(ui.preguntar('Nombre', 'X'))
        resultado.append(ui.si_no('¿Seguro?', True))
        resultado.append(ui.elegir('Elige una', ['a', 'b', 'c'], 2))
        resultado.append(ui.elegir_varios('¿Cuáles?', ['Dato'], [['uno'], ['dos'], ['tres']], [0, 2]))
        ui.pausa()
        ui.ok('Hecho')
    monkeypatch.setattr(A, '_flujos', lambda: {'programar': flujo})
    a = _api()
    assert a.flujo('programar') == {'ok': True}
    assert a.flujo('programar')['ok'] is False  # solo uno a la vez
    respuestas = {'texto': 'Ana', 'si_no': False, 'elegir': 1, 'varios': [1, 2], 'pausa': None}
    vistas = 0
    while True:
        m = _esperar(lambda: [x for x in a._ventana.mensajes('cs.flujo') if x['tipo'] in ('pregunta', 'fin')][vistas:])[0]
        vistas += 1
        if m['tipo'] == 'fin':
            break
        if m['spec']['tipo'] == 'texto':  # el título no se repite: la ventana ya lo pone en su cabecera
            assert 'Prueba de ventana' not in m['html'] and 'Texto de contexto' in m['html']
        assert a.responder(respuestas[m['spec']['tipo']])
    assert m['estado'] == 'ok' and 'Hecho' in m['html']
    assert resultado == ['Ana', False, 1, [1, 2]]
    assert a._puente is None


def test_pregunta_de_texto_largo(monkeypatch):
    """«Enviar un problema» pide la descripción en un cuadro grande: la ventana lo sabe por 'largo', y la respuesta
    conserva los saltos de línea."""
    resultado = []
    monkeypatch.setattr(A, '_flujos', lambda: {'problema': lambda: resultado.append(ui.preguntar('¿Qué ha pasado?', '', largo=True))})
    a = _api()
    assert a.flujo('problema') == {'ok': True}
    m = _esperar(lambda: [x for x in a._ventana.mensajes('cs.flujo') if x['tipo'] == 'pregunta'])[0]
    assert m['spec']['tipo'] == 'texto' and m['spec']['largo'] is True
    assert a.responder('  Primera línea\nSegunda línea  ')
    _esperar(lambda: resultado)
    assert resultado == ['Primera línea\nSegunda línea']


def test_el_titulo_del_flujo_no_se_repite(monkeypatch):
    """La ventana ya enseña el título del flujo en su cabecera: el primero no se repite en la página, los siguientes sí
    (como «Esto es lo que se enviará») y un paso («Paso 1 de 3») nunca se quita."""
    def flujo():
        ui.titulo('Enviar un problema', 'Subtítulo')
        ui.texto('Contexto')
        ui.preguntar('Uno', '')
        ui.titulo('Esto es lo que se enviará')
        ui.texto('Informe')
        ui.preguntar('Dos', '')

    def con_paso():
        ui.paso(1, 3, 'La carpeta')
        ui.preguntar('Tres', '')
    preguntas = lambda a: [x for x in a._ventana.mensajes('cs.flujo') if x['tipo'] == 'pregunta']  # noqa: E731
    monkeypatch.setattr(A, '_flujos', lambda: {'problema': flujo, 'programar': con_paso})
    a = _api()
    a.flujo('problema')
    m = _esperar(lambda: preguntas(a))[0]
    assert 'Enviar un problema' not in m['html'] and 'Subtítulo' not in m['html'] and 'Contexto' in m['html']
    a.responder('x')
    m = _esperar(lambda: preguntas(a)[1:])[0]
    assert 'Esto es lo que se enviará' in m['html'] and 'Informe' in m['html']
    a.responder('y')
    b = _api()
    b.flujo('programar')
    assert 'Paso 1 de 3' in _esperar(lambda: preguntas(b))[0]['html']
    b.responder('z')


def test_irse_de_una_pregunta_la_cancela_y_deja_abrir_otra(monkeypatch):
    """Al irse a otra pantalla con una pregunta sin contestar, la ventana cancela el flujo y espera a que se cierre
    (cancelar(True)): justo después se puede abrir otro, sin «Ya hay algo abierto»."""
    monkeypatch.setattr(A, '_flujos', lambda: {'problema': lambda: ui.preguntar('Uno', ''),
                                               'programar': lambda: ui.preguntar('Dos', '')})
    a = _api()
    assert a.flujo('problema') == {'ok': True}
    _esperar(lambda: a._puente and a._puente.esperando)
    assert a.cancelar(True) and a._puente is None
    assert a.flujo('programar') == {'ok': True}
    _esperar(lambda: a._puente and a._puente.esperando)
    assert a.cancelar(True) and a._puente is None


def test_la_ayuda_de_la_ventana():
    """La ayuda llega por grupos y temas en bloques que la ventana sabe pintar; cada botón lleva a una pantalla que existe."""
    d = A.Api().ayuda()
    json.dumps(d)
    temas = [t for g in d['grupos'] for t in g['temas']]
    assert len(temas) >= 15 and len({t['clave'] for t in temas}) == len(temas) and temas[0]['titulo'] == 'Qué hace Control SII'
    partes = [p for p, _ in d['partes']]
    assert list(dict.fromkeys(g['parte'] for g in d['grupos'])) == partes == ['programa', 'sii']  # cada una, seguida y en su orden
    assert len({t['titulo'] for t in temas}) == len(temas)  # la consola los busca por su título
    js = open(os.path.join(WEB, 'app.js'), encoding='utf-8').read()

    def bien(tipo, c):
        assert tipo in {'p', 'h', 'nota', 'lista', 'pasos', 'tabla', 'preguntas', 'enlaces'}, tipo
        if tipo == 'preguntas':
            for q in c:
                assert q['pregunta'] and (q.get('citas') or q.get('fuentes'))
                for x in q['respuesta']:
                    bien(*x)
            return
        textos = ([c] if isinstance(c, str) else [x for f in c['filas'] for x in f] if tipo == 'tabla' else
                  [x for e in c for x in e[1:]] if tipo == 'enlaces' else c)
        for s in textos:
            assert s.count('**') % 2 == 0 and s.count('`') % 2 == 0 and s.count('[[') == s.count(']]'), s
        if tipo == 'tabla':
            assert {len(f) for f in c['filas']} == {len(c['columnas'])}, c['columnas']
    for t in temas:
        assert t['titulo'] and t['resumen'] and t['bloques'], t['clave']
        if t['ir']:
            assert t['ir'][0] == 'carpeta' or re.search(r'\n  %s: \[' % t['ir'][0], js), t['ir']  # está en TITULOS
        assert not t.get('ver') or t['ver'][0] in partes, t['clave']
        for tipo, c in t['bloques']:
            bien(tipo, c)
    # los enlaces de otras pantallas a un tema del SII («Qué dice la AEAT de los plazos») llevan a uno que existe
    assert set(re.findall(r"enlaceSii\('([^']+)'", js)) <= {t['clave'] for t in temas}
    assert set(re.findall(r"enlaceAyuda\('([^']+)'", js)) <= set(partes)


def test_cancelar_un_flujo(monkeypatch):
    llego = []

    def flujo():
        ui.preguntar('Algo', '')
        llego.append('no debería')
    monkeypatch.setattr(A, '_flujos', lambda: {'comparar': flujo})
    a = _api()
    a.flujo('comparar')
    _esperar(lambda: a._puente and a._puente.esperando)
    assert a.cancelar()
    fin = _esperar(lambda: [x for x in a._ventana.mensajes('cs.flujo') if x['tipo'] == 'fin'])[0]
    assert fin['estado'] == 'cancelado' and llego == []


def test_un_fallo_en_un_flujo_no_cuelga_la_ventana(monkeypatch):
    from controlsii import problema
    monkeypatch.setattr(problema, 'registrar_error', lambda e=None: None)
    monkeypatch.setattr(A, '_flujos', lambda: {'problema': lambda: 1 / 0})
    a = _api()
    a.flujo('problema')
    fin = _esperar(lambda: [x for x in a._ventana.mensajes('cs.flujo') if x['tipo'] == 'fin'])[0]
    assert fin['estado'] == 'error' and 'Algo ha fallado' in fin['html'] and 'Enviar un problema' in fin['html']


def test_descarga_avisa_de_cada_paso_y_no_deja_cerrar(tmp_path, monkeypatch):
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'datos')
    cfg['sociedades'] = [{'nif': 'B00000001', 'nombre': 'EMPRESA UNO, S.L.', 'carpeta': '1. EMPRESA UNO'}]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    C.guardar(cfg)
    seguir = []

    def lanzar(args, env, al_evento):
        al_evento({'tipo': 'inicio', 'sociedades': 1})
        al_evento({'tipo': 'sociedad', 'nif': 'B00000001', 'nombre': 'EMPRESA UNO, S.L.', 'i': 1, 'n': 1})
        _esperar(lambda: seguir)
        al_evento({'tipo': 'fin_sociedad', 'nif': 'B00000001', 'estado': 'OK', 'registros': 5})
        return 0, []
    monkeypatch.setattr(D, 'preparar', lambda c, *a, **k: ([], {}, 1, False))
    monkeypatch.setattr(D, 'lanzar', lanzar)
    monkeypatch.setattr(D, 'cerrar', lambda c, p, *a: {'sociedades': [{'sociedad': 'EMPRESA UNO, S.L.', 'estado': 'OK'}]})
    monkeypatch.setattr(D, 'resumen', lambda res, c: ui.ok('Resumen de prueba'))
    a = _api()
    assert a.descargar() == {'ok': True}
    _esperar(lambda: any(e['tipo'] == 'sociedad' for e in a._ventana.mensajes('cs.evento')))
    assert a.descargar()['ok'] is False and a.flujo('programar')['ok'] is False
    assert a._cerrando() is False and a._ventana.mensajes('cs.aviso')  # con la descarga en marcha no se cierra
    _esperar(lambda: a._ventana.titulos[-1:] == ['Descargando 1 de 1 · Control SII'])  # también en la barra de tareas
    assert a.inicio()['descargando'] == {'ventana': True}  # el Inicio sabe que descarga esta ventana
    seguir.append(1)
    fin = _esperar(lambda: [e for e in a._ventana.mensajes('cs.evento') if e['tipo'] == 'fin_descarga'])[0]
    assert fin['ok'] and 'Resumen de prueba' in fin['html']
    eventos = a._ventana.mensajes('cs.evento')
    assert [e['tipo'] for e in eventos] == ['inicio', 'sociedad', 'fin_sociedad', 'fin_descarga']
    assert eventos[1]['ahora'] == 'Empezando' and eventos[2]['avance'] == 1.0  # contados por api.Avance
    assert a._ventana.titulos == ['Preparando la descarga · Control SII', 'Descargando 1 de 1 · Control SII', 'Control SII']
    assert a._cerrando() is True and a._cerrada


def test_la_descarga_contada_para_la_ventana():
    """Lo que la ventana enseña de cada evento del motor: qué hace ahora la sociedad, cuánto va del total (sin volver
    nunca atrás) y el título de la ventana."""
    av = A.Avance(12)
    vistos = []

    def ev(**e):
        r = av.evento(e)
        if r['avance'] is not None:
            vistos.append(r['avance'])
        return r
    e = ev(tipo='inicio', sociedades=2)
    assert e['avance'] is None and e['titulo'] == 'Preparando la descarga · Control SII'
    e = ev(tipo='espera', minutos=10, hasta='09:40')  # sin certificados en Windows: texto llano, sin marcas de Rich
    assert e['texto'] == ('No hay ningún certificado en Windows (¿gestor de certificados cerrado?). '
                          'Vuelvo a mirar cada 10 min, hasta las 09:40.')
    assert e['avance'] is None and e['titulo'] == 'Esperando los certificados · Control SII'
    e = ev(tipo='sociedad', i=1, n=2, nif='B00000001', nombre='EMPRESA UNO, S.L.', periodos=4)
    assert (e['ahora'], e['avance'], e['titulo']) == ('Empezando', 0.0, 'Descargando 1 de 2 · Control SII')
    assert ev(tipo='fase', fase='censo')['ahora'] == 'Comprobando que está en el SII'
    e = ev(tipo='paso', fase='proveedores', hecho=0, total=12, periodo='2026/01')
    assert e['ahora'] == 'Facturas de proveedores · 2026/01 · 1 de 12'  # el motor avisa antes de pedir cada mes
    for j in range(1, 12):
        ev(tipo='paso', fase='proveedores', hecho=j, total=12, periodo='2026/%02d' % (j + 1))
    e = ev(tipo='paso', fase='libros', hecho=1, total=4, periodo='2026/11', libro='R')
    assert e['ahora'] == 'Recibidas · 2026/11 · 2 de 4'
    assert e['avance'] == round(14 / 23 / 2, 4)  # censo, 12 meses y un libro, de 1 + 12 + 4 + 6 (guardar); y son dos
    assert ev(tipo='paso', fase='libros', hecho=2, total=4, periodo='2026/10', libro='E')['ahora'] == 'Emitidas · 2026/10 · 3 de 4'
    assert ev(tipo='fase', fase='guardando')['ahora'] == 'Guardando los ficheros'
    assert ev(tipo='fin_sociedad', nif='B00000001', estado='OK', registros=5)['avance'] == 0.5
    # la segunda no está en el censo pero tiene meses descargados: el motor se salta los proveedores
    ev(tipo='sociedad', i=2, n=2, nif='B00000002', nombre='EMPRESA DOS, S.L.', periodos=2)
    ev(tipo='fase', fase='censo')
    e = ev(tipo='paso', fase='libros', hecho=0, total=2, periodo='2026/11', libro='E')
    assert e['avance'] == round((1 + 1 / 9) / 2, 4) and e['titulo'] == 'Descargando 2 de 2 · Control SII'
    ev(tipo='fin_sociedad', nif='B00000002', estado='CON ERRORES', registros=1)
    assert vistos == sorted(vistos) and vistos[-1] == 1.0  # nunca hacia atrás
    e = ev(tipo='consolidado')  # el consolidado (CSV y Excel) no se puede medir: la barra va y viene
    assert e['avance'] is None and e['titulo'] == 'Creando el consolidado · Control SII' and 'ahora' not in e
    json.dumps(e)


def test_un_evento_raro_no_para_la_descarga():
    e = A.Avance().evento({'tipo': 'paso', 'fase': 'libros', 'hecho': 'x'})  # lo que no sabe contar, lo deja
    assert e['tipo'] == 'paso' and e['avance'] is None and 'ahora' not in e


def test_descargar_solo_las_sociedades_elegidas(tmp_path, monkeypatch):
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'datos')
    cfg['sociedades'] = [{'nif': 'B0000000%d' % i, 'nombre': 'EMPRESA %d, S.L.' % i, 'carpeta': '%d. EMPRESA' % i}
                         for i in (1, 2, 3)]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    C.guardar(cfg)
    pedidas = []
    monkeypatch.setattr(D, 'preparar', lambda c, nifs=None, *a, **k: pedidas.append(('preparar', nifs)) or ([], {}, 1, False))
    monkeypatch.setattr(D, 'lanzar', lambda args, env, al_evento: (0, []))
    monkeypatch.setattr(D, 'cerrar', lambda c, p, nifs=None: pedidas.append(('cerrar', nifs)) or {'sociedades': []})
    monkeypatch.setattr(D, 'resumen', lambda res, c: None)

    def descargar(nifs):
        a = _api()
        r = a.descargar(nifs)
        if r['ok']:
            _esperar(lambda: [e for e in a._ventana.mensajes('cs.evento') if e['tipo'] == 'fin_descarga'])
        return r
    assert descargar([]) == {'ok': False, 'mensaje': 'Marca al menos una sociedad.'}
    assert descargar(['B00099999'])['ok'] is False and pedidas == []  # una que no está configurada no se pide
    assert descargar(['B00000002', 'B00000002', 'B00000003']) == {'ok': True}
    assert pedidas == [('preparar', ['B00000002', 'B00000003']), ('cerrar', ['B00000002', 'B00000003'])]
    pedidas.clear()
    assert descargar(['B00000003', 'B00000001', 'B00000002']) == {'ok': True}  # todas: la descarga de siempre, que
    assert pedidas == [('preparar', None), ('cerrar', None)]  # también cuenta como la revisión profunda del mes


def test_la_pantalla_no_mete_html_propio():
    """El JavaScript pone el texto con textContent; el único innerHTML es el del HTML que genera Rich."""
    js = open(os.path.join(WEB, 'app.js'), encoding='utf-8').read()
    assert len(re.findall(r'\.innerHTML\s*=', js)) == 1 and 'function html(cadena)' in js
    assert 'eval(' not in js
    pagina = open(os.path.join(WEB, 'index.html'), encoding='utf-8').read()
    assert 'app.js' in pagina and 'app.css' in pagina and 'http' not in pagina.replace('http-equiv', '')
    for f in ('index.html', 'app.css', 'app.js'):
        assert os.path.isfile(os.path.join(WEB, f))


# ------------------------------------------------------------------ fase 2: datos, cruces y sociedades
def _consolidado(tmp_path):
    """Configuración con dos sociedades y su consolidado (emitidas y recibidas) inventado."""
    from sii_consolidado import CAB_EMI, CAB_REC
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'datos')
    cfg['sociedades'] = [{'nif': 'B00000001', 'nombre': 'EMPRESA UNO, S.L.', 'carpeta': '1. EMPRESA UNO'},
                         {'nif': 'B00000002', 'nombre': 'EMPRESA DOS, S.L.', 'carpeta': '2. EMPRESA DOS'}]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    cons = os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO)
    escribir_csv(os.path.join(cons, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES, [
        ['B00000001', 'EMPRESA UNO, S.L.', '1', '2026/03', '', '01/04/2026', '2026/03', '', '01/04/2026'],
        ['B00000002', 'EMPRESA DOS, S.L.', '2', '2026/03', '', '01/04/2026', '2026/03', '', '01/04/2026']])

    def fila(cab, **v):
        return [str(v.get(c, '')) for c in cab]
    emi = [fila(CAB_EMI, ID='E1', Sociedad='EMPRESA UNO, S.L.', NIF_Titular='B00000001', Ejercicio='2026', Periodo='01',
                Num_Factura='F-1', Num_Factura_Norm='F1', Fecha_Expedicion='2026-01-10', Contraparte_ID='B00000002',
                Contraparte_Nombre='EMPRESA DOS, S.L.', Tipo_Factura='F1', Base_Total='100.0', Cuota_Repercutida='21.0',
                Total_Factura='121.0', Estado='Correcta', Estado_Cuadre='Parcialmente contrastada'),
           fila(CAB_EMI, ID='E2', Sociedad='EMPRESA UNO, S.L.', NIF_Titular='B00000001', Ejercicio='2026', Periodo='02',
                Num_Factura='F-2', Num_Factura_Norm='F2', Fecha_Expedicion='2026-02-10', Contraparte_ID='A10000022',
                Contraparte_Nombre='Suministros Ruiz S.A.', Tipo_Factura='F1', Base_Total='50.0', Cuota_Repercutida='10.5',
                Total_Factura='60.5', Estado='Anulada')]
    rec = [fila(CAB_REC, ID='R1', Sociedad='EMPRESA DOS, S.L.', NIF_Titular='B00000002', Ejercicio='2026', Periodo='01',
                Num_Factura='F-1', Num_Factura_Norm='F1', Fecha_Expedicion='2026-01-10', Contraparte_ID='B00000001',
                Contraparte_Nombre='EMPRESA UNO, S.L.', Tipo_Factura='F1', ISP='N', Base_Total='100.0',
                Cuota_Soportada='19.0', Total_Factura='119.0', Estado='Correcta')]
    escribir_csv(os.path.join(cons, 'SII_Emitidas_Facturas.csv'), CAB_EMI, emi)
    escribir_csv(os.path.join(cons, 'SII_Recibidas_Facturas.csv'), CAB_REC, rec)
    C.guardar(cfg)
    return C.cargar()


def test_datos_descargados_con_filtros(tmp_path):
    _consolidado(tmp_path)
    a = A.Api()
    o = a.opciones_datos()
    assert o['ok'] and [s['nif'] for s in o['sociedades']] == ['B00000001', 'B00000002'] and o['hasta'] == '2026/03'
    r = a.facturas({'libro': 'emitidas', 'desde': '2026/01', 'hasta': '2026/03'})
    assert r['ok'] and r['total'] == 2 and r['anuladas'] == 1
    assert r['suma'] == {'base': 100.0, 'cuota': 21.0, 'total': 121.0}  # la anulada no suma
    f = r['filas'][0]
    assert (f['fecha'], f['num'], f['nombre'], f['estado'], f['clase']) == ('10/01/2026', 'F-1', 'EMPRESA DOS, S.L.', 'Correcta', 'p-ok')
    assert r['filas'][1]['estado'] == 'Anulada'
    # el cuadre de la AEAT, corto en la tabla y con lo que quiere decir al pasar el ratón; sin dato, una raya
    assert (f['cuadre'], f['clase_cuadre']) == ('Parcial', 'p-aviso')
    assert f['titulo_cuadre'] == ('Parcialmente contrastada: el cliente o el proveedor la ha declarado, pero con algún '
                                  'dato distinto')
    assert (r['filas'][1]['cuadre'], r['filas'][1]['clase_cuadre']) == ('–', '')
    assert A._cuadre('Contrastada')[:2] == ('Contrastada', 'p-ok') and A._cuadre('Otro estado')[:2] == ('Otro estado', 'p-espera')
    js = open(os.path.join(WEB, 'app.js'), encoding='utf-8').read()
    assert "'SII', 'Cuadre'" in js and 'x.titulo_cuadre' in js
    assert a.facturas({'libro': 'ambos', 'desde': '2026', 'hasta': '2026', 'busca': 'ruiz'})['total'] == 1
    assert a.facturas({'libro': 'ambos', 'desde': '2026', 'hasta': '2026', 'busca': 'F-1'})['total'] == 2  # nº de factura
    assert a.facturas({'libro': 'recibidas', 'nif': 'B00000001', 'desde': '2026', 'hasta': '2026'})['total'] == 0
    assert a.facturas({'libro': 'emitidas', 'desde': '2026/02', 'hasta': '2026/02', 'por': 'expedicion'})['total'] == 1
    assert a.facturas({'libro': 'emitidas', 'desde': '2026/13', 'hasta': '2026'})['ok'] is False
    assert a.facturas({'libro': 'otro', 'desde': '2026', 'hasta': '2026'})['ok'] is False
    assert len(a.facturas({'libro': 'ambos', 'desde': '2026', 'hasta': '2026'}, limite=1)['filas']) == 1


def test_exportar_lo_que_se_ve(tmp_path):
    from openpyxl import load_workbook
    cfg = _consolidado(tmp_path)
    a = A.Api()
    r = a.exportar({'libro': 'ambos', 'desde': '2026/01', 'hasta': '2026/03', 'busca': 'F-1'}, desglose=False)
    assert r['ok'] and r['facturas'] == 2 and os.path.isfile(r['ruta'])
    wb = load_workbook(r['ruta'])
    assert wb.sheetnames == ['Procedencia', 'Resumen', 'Emitidas', 'Recibidas']
    proc = ' '.join(str(c.value) for f in wb['Procedencia'].iter_rows() for c in f if c.value)
    assert 'Búsqueda' in proc and 'F-1' in proc
    assert a.exportar({'libro': 'emitidas', 'desde': '2020', 'hasta': '2020'})['ok'] is False
    # abrir: solo Excel de las carpetas del programa
    assert a.abrir(r['ruta']) is True
    otro = tmp_path / 'fuera.xlsx'
    otro.write_bytes(b'x')
    assert a.abrir(str(otro)) is False and a.abrir(r'C:\Windows\notepad.exe') is False and a.abrir(None) is False
    assert os.path.dirname(r['ruta']) == cfg['rutas']['informes']


def test_cruce_intragrupo_en_la_ventana(tmp_path):
    _consolidado(tmp_path)
    a = A.Api()
    r = a.intragrupo('2026/01', '2026/03')
    json.dumps(r)
    assert r['ok'] and r['total'] == 1 and r['cuenta']['Importe distinto'] == 1 and os.path.isfile(r['ruta'])
    x = r['revisar'][0]
    assert (x['resultado'], x['num_e'], x['num_r'], x['fecha_e'], x['dif']) == ('Importe distinto', 'F-1', 'F-1', '10/01/2026', 2.0)
    assert r['parejas'][0]['emisor'] == 'EMPRESA UNO, S.L.' and r['parejas'][0]['dif_cuota'] == 2.0
    assert a.intragrupo('2020', '2020') == {'ok': True, 'total': 0, 'avisos': a.intragrupo('2020', '2020')['avisos']}
    assert 'No entiendo las fechas' in a.intragrupo('2026/13', '2026')['mensaje']
    assert 'anterior' in a.intragrupo('2026/03', '2026/01')['mensaje']


def test_ultima_comparacion(tmp_path):
    cfg = _consolidado(tmp_path)
    a = A.Api()
    assert a.comparacion() == {'hay': False}
    os.makedirs(cfg['rutas']['logs'], exist_ok=True)
    ruta = os.path.join(cfg['rutas']['logs'], 'ultimo_cruce.json')
    with open(ruta, 'w', encoding='utf-8') as f:  # resumen de una versión anterior, sin «incidencias»
        json.dump({'fecha': '2026-12-01', 'excel': 'x.xlsx', 'totales': {'facturas': 5, 'ok': 3, 'fuera_de_plazo': 1,
                   'importe_distinto': 1}, 'fuera_de_plazo': [['EMPRESA UNO, S.L.', 'Emitidas', 'N1', '2026-11-03', 121.0]],
                   'importe_distinto': [['EMPRESA UNO, S.L.', 'Recibidas', 'N2', 'total SII 1.210,00 / contabilidad 1.000,00. Nota']]}, f)
    c = a.comparacion()
    assert c['hay'] and c['fecha'] == '01/12/2026' and [x['tipo'] for x in c['incidencias']] == ['fuera_de_plazo', 'importe_distinto']
    assert c['incidencias'][0]['fecha'] == '03/11/2026' and 'difs' not in c['incidencias'][0]
    # las diferencias, en columnas aunque la comparación sea de antes
    assert c['incidencias'][1]['difs'] == [['Total', '1.210,00', '1.000,00', '210,00']] and c['incidencias'][1]['nota'] == 'Nota'


def test_el_resumen_de_la_comparacion_lleva_todas_las_incidencias(tmp_path):
    from controlsii import informe as INF
    soc = [{'nif': 'B00000001', 'nombre': 'EMPRESA UNO, S.L.'}]
    base = dict(nif_tit='B00000001', libro='R', fecha=date(2026, 11, 3), nombre='Proveedor', total=121.0, detalle='d')
    res = [dict(base, numero='N1', resultado='Pendiente (en plazo)'), dict(base, numero='N2', resultado='OK'),
           dict(base, numero='N3', resultado='FUERA DE PLAZO')]
    solo = [{'NIF_Titular': 'B00000001', 'libro': 'E', 'Num_Factura': 'S1', 'fexp': date(2026, 11, 5), 'total': 50.0,
             'Contraparte_Nombre': 'Cliente'}]
    prov = [{'nif_t': 'B00000001', 'Proveedor': 'Otro', 'num': 'P1', 'fexp': date(2026, 11, 6), 'total': 10.0,
             'dias': 3, 'resultado': 'NO LA TENEMOS'}]
    d = INF.resumen_json(str(tmp_path / 'r.json'), res, solo, prov, soc, [], date(2026, 12, 16), 'x.xlsx')
    tipos = [(x['tipo'], x['numero']) for x in d['incidencias']]
    assert tipos == [('pendientes_en_plazo', 'N1'), ('fuera_de_plazo', 'N3'), ('solo_en_sii', 'S1'),
                     ('proveedores_no_tenemos', 'P1')]
    assert d['incidencias'][0]['sociedad'] == 'EMPRESA UNO, S.L.' and d['incidencias'][2]['libro'] == 'Emitidas'


def test_sociedades_y_certificados(tmp_path, monkeypatch):
    from controlsii import certificados as CERT
    _consolidado(tmp_path)
    hoy = date.today()
    certs = [{'nif': 'B00000001', 'nombre': 'EMPRESA UNO', 'titular': '', 'hasta': date(hoy.year + 1, 3, 1),
              'desde': date(hoy.year - 1, 1, 1), 'dias': 400, 'vigente': True, 'huella': 'h1', 'subject': 'x'},
             {'nif': 'B00000009', 'nombre': 'OTRA SOCIEDAD', 'titular': '', 'hasta': date(hoy.year + 1, 6, 1),
              'desde': date(hoy.year - 1, 1, 1), 'dias': 500, 'vigente': True, 'huella': 'h9', 'subject': 'y'}]
    monkeypatch.setattr(CERT, 'listar', lambda: (certs, None))
    r = A.Api().sociedades()
    json.dumps(r)
    uno, dos = r['filas']
    assert uno['cert']['estado'] == 'ok' and uno['rec'] == '2026/03' and dos['cert']['estado'] == 'sin'
    assert uno['sii']['texto'] == 'Sin descargar'
    assert [o['nif'] for o in r['otros']] == ['B00000009']


# ------------------------------------------------------------------ fase 3: el asistente en la ventana
from conftest import cif  # noqa: E402

N1, N2, N3 = cif('B', '0000001'), cif('B', '0000002'), cif('B', '0000003')  # NIF inventados con dígito de control
def _certs(*nifs):
    hoy = date.today()
    return [{'nif': n, 'nombre': 'EMPRESA %s, S.L.' % n[-1], 'titular': '', 'hasta': date(hoy.year + 1, 3, 1),
             'desde': date(hoy.year - 1, 1, 1), 'dias': 400, 'vigente': True, 'huella': n, 'subject': 'x'} for n in nifs]


@pytest.fixture
def sin_tareas(monkeypatch):
    """Ningún test toca el Programador de tareas de Windows."""
    from controlsii import programar as P
    hechas = []
    monkeypatch.setattr(P, 'borrar', lambda: hechas.append(('borrar',)) or (True, 'no había ninguna'))
    monkeypatch.setattr(P, 'crear', lambda prog: hechas.append(('crear', prog)) or (True, '22/12/2026 9:00'))
    return hechas


def test_normalizar_lo_que_escribe_la_persona():
    from controlsii import asistente as AS
    assert AS.normalizar_desde('2017-03') == '2017-07' and AS.normalizar_desde('2021/5') == '2021-05'
    assert AS.normalizar_hora('9') == '09:00' and AS.normalizar_hora('21.30') == '21:30'
    assert AS.normalizar_programacion({'frecuencia': 'mensual', 'dia': '17', 'hora': '8'}) == {'frecuencia': 'mensual', 'dia': 17, 'hora': '08:00'}
    assert AS.normalizar_programacion({'frecuencia': 'manual', 'hora': 'basura'}) == {'frecuencia': 'manual'}
    for f, args in ((AS.normalizar_desde, '2016'), (AS.normalizar_hora, '25:00'), (AS.normalizar_carpeta, 'relativa'),
                    (AS.normalizar_programacion, {'frecuencia': 'mensual', 'dia': 30, 'hora': '09:00'}),
                    (AS.normalizar_programacion, {'frecuencia': 'cada hora'})):
        with pytest.raises(ValueError):
            f(args)


def test_asistente_en_la_ventana_primera_vez(tmp_path, monkeypatch, sin_tareas):
    from controlsii import certificados as CERT
    monkeypatch.setattr(C, 'cargar', lambda: None)  # aún sin configurar
    monkeypatch.setattr(CERT, 'listar', lambda: (_certs(N1, N2), None))
    a = A.Api()
    c = a.config_actual()
    assert not c['configurado'] and c['desde'] == '2017/07' and c['programacion']['frecuencia'] == 'manual' and len(c['dias']) == 7
    carpeta = str(tmp_path / 'Control SII')
    r = a.revisar_carpeta(carpeta)
    assert r['ok'] and not r['existia'] and not os.path.exists(carpeta)  # comprobar no crea nada
    k = a.candidatos(carpeta)
    assert sorted(x['nif'] for x in k['sociedades']) == sorted([N1, N2]) and all(x['marcada'] for x in k['sociedades'])
    assert a.buscar_nif('B1234')['ok'] is False
    sin = a.buscar_nif(N3)
    assert sin['ok'] and sin['cert']['estado'] == 'sin' and sin['nombre'] == ''


def test_guardar_configuracion_desde_la_ventana(tmp_path, monkeypatch, sin_tareas):
    from controlsii import certificados as CERT
    monkeypatch.setattr(CERT, 'listar', lambda: (_certs(N1), None))
    a = A.Api()
    carpeta = str(tmp_path / 'Control SII')
    datos = {'carpeta': carpeta, 'desde': '2019', 'aviso': 'incidencias',
             'programacion': {'frecuencia': 'semanal', 'dia': 2, 'hora': '8:30'},
             'sociedades': [{'nif': N1.lower(), 'nombre': 'EMPRESA UNO, S.L.', 'carpeta': None},
                            {'nif': N3, 'nombre': 'EMPRESA TRES, S.A.', 'carpeta': '..\\fuera'}]}
    r = a.guardar_configuracion(datos)
    assert r['ok'], r
    cfg = C.cargar()
    assert cfg['carpeta_datos'] == carpeta and cfg['desde'] == '2019-01' and cfg['aviso'] == 'incidencias'
    assert [s['nif'] for s in cfg['sociedades']] == [N1, N3]
    assert [s['carpeta'] for s in cfg['sociedades']] == ['01. EMPRESA UNO, S.L', '02. EMPRESA TRES, S.A']  # «..\fuera» no vale
    assert cfg['programacion'] == {'frecuencia': 'semanal', 'dia': 2, 'hora': '08:30'}
    assert sin_tareas == [('crear', {'frecuencia': 'semanal', 'dia': 2, 'hora': '08:30'})] and 'Programado' in r['avisos'][0]
    for sub in (C.SUB_DESCARGAS, C.SUB_LIBROS, C.SUB_INFORMES):
        assert os.path.isdir(os.path.join(carpeta, sub))
    control = open(os.path.join(carpeta, C.SUB_DESCARGAS, C.CONSOLIDADO, 'SII_Sociedades.csv'), encoding='utf-8-sig').read()
    assert N1 in control and '02. EMPRESA TRES, S.A' in control
    assert r['resumen']['sociedades'] == 2 and 'miércoles' in r['resumen']['programa']  # día 2: lunes es el 0
    # volver a guardar sin cambiar nada conserva las carpetas; pasar a manual quita la tarea
    k = a.candidatos(carpeta)
    socs = [{'nif': x['nif'], 'nombre': x['nombre'], 'carpeta': x['carpeta']} for x in k['sociedades'] if x['marcada']]
    r = a.guardar_configuracion(dict(datos, sociedades=socs, programacion={'frecuencia': 'manual'}))
    assert r['ok'] and [s['carpeta'] for s in C.cargar()['sociedades']] == ['01. EMPRESA UNO, S.L', '02. EMPRESA TRES, S.A']
    assert sin_tareas[-1] == ('borrar',) and C.cargar()['programacion'] == {'frecuencia': 'manual'}


def _configurada(tmp_path, monkeypatch):
    from controlsii import certificados as CERT
    monkeypatch.setattr(CERT, 'listar', lambda: (_certs(N1), None))
    a = A.Api()
    r = a.guardar_configuracion({'carpeta': str(tmp_path / 'Control SII'), 'desde': '2019', 'aviso': 'incidencias', 'programacion': {'frecuencia': 'semanal', 'dia': 2, 'hora': '8:30'},
                                 'sociedades': [{'nif': N1, 'nombre': 'EMPRESA UNO, S.L.'}, {'nif': N3, 'nombre': 'EMPRESA TRES, S.A.'}]})
    assert r['ok'], r
    return a


def test_cada_apartado_se_guarda_solo(tmp_path, monkeypatch, sin_tareas):
    """«Configuración» manda solo lo que se cambia: lo demás, tampoco la tarea de Windows, no se toca."""
    a = _configurada(tmp_path, monkeypatch)
    antes = C.cargar()
    sin_tareas.clear()
    r = a.guardar_configuracion({'desde': '2021/05'})
    assert r['ok'] and r['avisos'] == [] and sin_tareas == [] and C.cargar() == dict(antes, desde='2021-05')
    r = a.guardar_configuracion({'sociedades': [{'nif': N3, 'nombre': 'EMPRESA TRES, S.A.'}]})
    assert r['ok'] and sin_tareas == [] and C.cargar() == dict(antes, desde='2021-05', sociedades=[antes['sociedades'][1]])
    # la que se quitó vuelve a su carpeta, con lo que ya había descargado
    assert a.guardar_configuracion({'sociedades': [{'nif': N3, 'nombre': 'EMPRESA TRES, S.A.'}, {'nif': N1, 'nombre': 'EMPRESA UNO, S.L.'}]})['ok']
    assert [s['carpeta'] for s in C.cargar()['sociedades']] == ['02. EMPRESA TRES, S.A', '01. EMPRESA UNO, S.L']
    r = a.guardar_configuracion({'programacion': {'frecuencia': 'diaria', 'hora': '7:15'}, 'aviso': 'nunca'})
    assert r['ok'] and sin_tareas == [('crear', {'frecuencia': 'diaria', 'hora': '07:15'})] and C.cargar()['aviso'] == 'nunca' and C.cargar()['desde'] == '2021-05'
    assert a.guardar_configuracion({'programacion': {'frecuencia': 'diaria', 'hora': '27'}})['ok'] is False and C.cargar()['programacion']['hora'] == '07:15'
    c = a.config_actual()
    assert c['programa'] == 'cada día a las 07:15' and c['proxima'] and c['configurado']


def test_guardar_no_cambia_las_descargas_de_una_instalacion_antigua(tmp_path, monkeypatch, sin_tareas):
    """Si las descargas están en una carpeta con otro nombre, guardar otra vez la configuración no crea una vacía al lado."""
    a = _configurada(tmp_path, monkeypatch)
    raiz, vieja = tmp_path / 'Control SII', tmp_path / 'Control SII' / 'Descargas viejas'
    os.rename(raiz / C.SUB_DESCARGAS, vieja)
    cfg = C.cargar()
    cfg['rutas']['descargas_aeat'] = str(vieja)
    C.guardar(cfg)
    for datos in ({'desde': '2020'}, {'carpeta': str(raiz)}, {'carpeta': str(raiz).upper(), 'desde': '2020', 'sociedades': cfg['sociedades'], 'programacion': {}, 'aviso': 'siempre'}):
        assert a.guardar_configuracion(datos)['ok'] and C.cargar()['rutas']['descargas_aeat'] == str(vieja), datos
    assert not os.path.exists(raiz / C.SUB_DESCARGAS)


def test_si_descarga_otro_solo_se_guarda_al_tomar_el_relevo(tmp_path, monkeypatch, sin_tareas):
    from controlsii import equipo as E
    a = _configurada(tmp_path, monkeypatch)
    antes = C.cargar()
    monkeypatch.setattr(E, 'quien', lambda: {'pc': 'OTRO-PC', 'usuario': 'Luis'})  # este mismo ordenador, visto como otro
    r = a.guardar_configuracion({'desde': '2022'})
    assert r['ok'] is False and 'Esta carpeta la descarga ahora' in r['mensaje'] and C.cargar() == antes
    assert a.guardar_configuracion({'relevo': True})['ok'] and C.cargar() == antes and E.puede_descargar(antes) == ''
    monkeypatch.setattr(E, 'candado', lambda cfg: {'pc': 'OTRO-PC', 'inicio': '2026-12-26T09:00:00'})
    assert a.guardar_configuracion({'desde': '2022'})['mensaje'] == 'Espera a que termine la descarga.'


def test_no_se_guarda_nada_si_algo_no_vale(tmp_path, monkeypatch, sin_tareas):
    a = A.Api()
    antes = C.cargar()
    for datos in ({'carpeta': 'relativa', 'desde': '2019'}, {'carpeta': str(tmp_path / 'x'), 'desde': '2016'},
                  {'carpeta': str(tmp_path / 'x'), 'desde': '2019', 'sociedades': [{'nif': 'B1', 'nombre': 'MAL'}]},
                  {'carpeta': str(tmp_path / 'x'), 'desde': '2019', 'programacion': {'frecuencia': 'semanal', 'dia': 9, 'hora': '09:00'}}):
        r = a.guardar_configuracion(datos)
        assert r['ok'] is False and r['mensaje']
    assert C.cargar() == antes and not os.path.exists(tmp_path / 'x') and sin_tareas == []


def test_una_carpeta_con_descargas_trae_sus_sociedades(tmp_path, monkeypatch, sin_tareas):
    from controlsii import certificados as CERT
    _consolidado(tmp_path)  # deja una carpeta con descargas de dos sociedades
    carpeta = C.cargar()['carpeta_datos']
    monkeypatch.setattr(C, 'cargar', lambda: None)  # como en otro ordenador: sin configurar
    monkeypatch.setattr(CERT, 'listar', lambda: ([], None))
    a = A.Api()
    r = a.revisar_carpeta(carpeta)
    assert r['existia'] and [s['nif'] for s in r['sociedades']] == ['B00000001', 'B00000002']
    k = a.candidatos(carpeta)
    assert [(x['nif'], x['origen'], x['carpeta'], x['marcada']) for x in k['sociedades']] == [
        ('B00000001', 'carpeta', '1', True), ('B00000002', 'carpeta', '2', True)]
    assert all(x['cert']['estado'] == 'sin' for x in k['sociedades'])


# ------------------------------------------------------------------ fase 4: lanzador, instalador y actualizaciones
def test_el_paquete_trae_el_lanzador_de_la_ventana():
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    texto = open(os.path.join(raiz, 'pyproject.toml'), encoding='utf-8').read()  # sin tomllib: también Python 3.10
    gui = texto[texto.index('[project.gui-scripts]'):]
    assert re.search(r'^control-sii-ventana = "controlsii\.ventana:ejecutar"', gui, re.M)
    assert re.search(r'^control-sii = "controlsii\.cli:main"', texto, re.M)  # la consola sigue


def test_la_ventana_arranca_sin_consola(tmp_path, monkeypatch):
    """Con el lanzador sin consola sys.stdout y sys.stderr son None: se redirigen antes de nada."""
    import sys
    import types
    import controlsii.ventana as V
    from controlsii import problema
    creadas = []

    class Evento:  # como el de pywebview: se le añaden manejadores con +=
        def __init__(self):
            self.manejadores = []

        def __iadd__(self, f):
            self.manejadores.append(f)
            return self

    class Eventos:
        def __init__(self):
            self.closing = Evento()

    class Ventana:
        def __init__(self, titulo, **k):
            self.titulo, self.k, self.events = titulo, k, Eventos()
            creadas.append(self)
    arranques = []
    falso = types.SimpleNamespace(create_window=lambda titulo, **k: Ventana(titulo, **k), start=lambda **k: arranques.append(k))
    monkeypatch.setitem(sys.modules, 'webview', falso)
    monkeypatch.setattr(problema, 'carpeta_logs', lambda cfg=None: str(tmp_path / 'logs'))
    monkeypatch.setattr(sys, 'stdout', None)
    monkeypatch.setattr(sys, 'stderr', None)
    vigilados = []
    monkeypatch.setattr(V, '_vigilar', lambda ventana, **k: vigilados.append(k))
    monkeypatch.setenv(V.REINTENTO, '1')  # abierta por _relanzar: lo sabe y no deja la marca a lo que abra después
    try:
        assert V.ejecutar() == 0
        assert vigilados == [{'reintento': True}] and V.REINTENTO not in os.environ
        assert sys.stdout is not None and sys.stderr is not None
        print('esto no rompe nada')
        sys.stderr.write('un error va al registro\n')
        sys.stderr.flush()
    finally:
        for f in (sys.stdout, sys.stderr):
            f.close()
    assert 'un error va al registro' in open(tmp_path / 'logs' / 'ventana.log', encoding='utf-8').read()
    v = creadas[0]
    assert v.titulo == 'Control SII' and v.k['url'].startswith('file:///') and v.k['url'].endswith('/web/index.html')
    assert isinstance(v.k['js_api'], A.Api) and v.k['js_api']._ventana is v
    # primero, el que impide cerrar con una descarga en marcha; después, el que apunta el tamaño (test_geometria)
    assert v.events.closing.manejadores[0] == v.k['js_api']._cerrando and len(v.events.closing.manejadores) == 2
    assert v.k['maximized'] and v.k['width'] == 1280  # sin lista de pantallas: maximizada, para que quepa seguro
    assert arranques == [{'private_mode': True, 'icon': V.ICONO}] and os.path.isfile(V.ICONO)


def test_si_la_ventana_no_llega_a_verse_se_vuelve_a_abrir_una_vez(monkeypatch):
    """WebView2 puede quedarse colgado al arrancar: el proceso no se queda invisible (y frenando las actualizaciones).
    La primera vez se abre otra ventana y este proceso termina; la del reintento, si tampoco llega, termina sin más."""
    import io
    import sys
    import threading
    import types
    import controlsii.ventana as V
    salidas, relanzadas = [], []
    nunca = lambda: types.SimpleNamespace(events=types.SimpleNamespace(shown=threading.Event()))  # noqa: E731
    monkeypatch.setattr(sys, 'stderr', io.StringIO())
    V._vigilar(nunca(), espera=0.05, salir=salidas.append, relanzar=lambda: relanzadas.append(1)).join(5)
    assert relanzadas == [1] and salidas == [3]
    assert 'no ha llegado a abrirse en 0 s' in sys.stderr.getvalue() and 'se vuelve a abrir' in sys.stderr.getvalue()
    monkeypatch.setattr(sys, 'stderr', io.StringIO())
    V._vigilar(nunca(), espera=0.05, salir=salidas.append, relanzar=lambda: relanzadas.append(1), reintento=True).join(5)
    assert relanzadas == [1] and salidas == [3, 3] and 'se cierra Control SII' in sys.stderr.getvalue()

    def falla():
        raise OSError('no se puede')
    monkeypatch.setattr(sys, 'stderr', io.StringIO())
    V._vigilar(nunca(), espera=0.05, salir=salidas.append, relanzar=falla).join(5)
    assert salidas == [3, 3, 3] and 'se cierra Control SII' in sys.stderr.getvalue()  # sin otra, se cierra igual
    vista = threading.Event()
    vista.set()  # se ha visto a tiempo: no hace nada
    V._vigilar(types.SimpleNamespace(events=types.SimpleNamespace(shown=vista)), espera=0.05, salir=salidas.append,
               relanzar=lambda: relanzadas.append(1)).join(5)
    assert salidas == [3, 3, 3] and relanzadas == [1]
    assert V._vigilar(types.SimpleNamespace(events=types.SimpleNamespace())) is None  # sin ese aviso, no vigila
    assert V.ESPERA_VENTANA == 60


def test_relanzar_abre_la_ventana_sin_consola_y_marcada(monkeypatch):
    import subprocess
    import sys
    import controlsii.ventana as V
    abiertos = []
    monkeypatch.setattr(subprocess, 'Popen', lambda args, **k: abiertos.append((args, k)))
    V._relanzar()
    (args, k), = abiertos
    assert args[1:] == ['-m', 'controlsii', 'ventana'] and os.path.dirname(args[0]) == os.path.dirname(sys.executable)
    assert args[0].lower().endswith('pythonw.exe') or args[0] == sys.executable
    assert k['env'][V.REINTENTO] == '1' and k['stdout'] == subprocess.DEVNULL and k['close_fds']


def test_comprobar_si_hay_version_nueva(monkeypatch):
    """Sola (al abrirse y cada 4 horas) o a mano, en Ajustes > Actualizar, que espera más a GitHub y, si no se ha podido
    mirar, dice por qué en vez de que está al día."""
    from controlsii import __version__
    from controlsii import actualizar as ACT
    a, pedidas, publicada = _api(), [], [None]
    monkeypatch.setattr(ACT, 'ultima', lambda timeout=2.0: pedidas.append(timeout) or publicada[0])
    monkeypatch.setenv('CONTROLSII_SIN_ACTUALIZAR', '1')
    assert a.actualizacion(True) == {'hay': False, 'actual': __version__, 'motivo': 'desactivado', 'notas': []} and pedidas == []
    monkeypatch.delenv('CONTROLSII_SIN_ACTUALIZAR')
    assert a.actualizacion(True) == {'hay': False, 'actual': __version__, 'motivo': 'sin respuesta', 'notas': []}
    a.actualizacion()
    assert pedidas == [10, 3]
    publicada[0] = (__version__, '- **Lo suyo:** una cosa\nTexto suelto', None)  # al día: lo que trajo la que hay
    assert a.actualizacion(True) == {'hay': False, 'actual': __version__, 'motivo': '', 'notas': ['Lo suyo: una cosa']}
    publicada[0] = ('0.0.1', '- de otra versión', None)  # una versión aún sin publicar: esas notas no son las suyas
    assert a.actualizacion(True)['notas'] == [] and not a.actualizacion()['hay']
    assert a.actualizar() == {'ok': False, 'mensaje': 'No hay ninguna versión nueva.'}


def test_cada_opcion_del_menu_lleva_a_algo():
    """Cada una con su icono y, si es una pantalla o unas preguntas, con su título; y cada pantalla, con quien la pinta."""
    js = open(os.path.join(WEB, 'app.js'), encoding='utf-8').read()

    def trozo(desde, hasta):
        return js[js.index(desde):js.index(hasta, js.index(desde))]
    menu, iconos, titulos, pinta = trozo('const MENU = [', '\n];'), trozo('const ICONOS = {', '\n};'), trozo('const TITULOS = {', '\n};'), trozo('function pintar() {', '\n}\n')
    opciones = re.findall(r"\['(\w+)', '[^']+', '(vista|flujo|accion)'\]", menu)
    assert len(opciones) == len(set(opciones)) >= 14 and ('actualizar', 'vista') in opciones[-5:]  # en el último grupo, el del programa
    for clave, tipo in opciones:
        assert re.search(r'^  %s: ' % clave, iconos, re.M), clave
        assert tipo == 'accion' or re.search(r"^  %s: \['" % clave, titulos, re.M), clave
        assert tipo != 'vista' or re.search(r"\b%s: vista|v === '%s'" % (clave, clave), pinta), clave


def test_el_menu_cabe_en_la_ventana_mas_baja():
    """Con Windows al 125 % en un portátil quedan 776 px: más apretado (muy-junto), el menú tiene que caber entero. Si esta prueba falla, lo nuevo va
    dentro de una pantalla o salen del menú «Abrir la carpeta» o «Actualizar». Y ningún grupo se queda vacío en un ordenador de consulta."""
    js, css = (open(os.path.join(WEB, f), encoding='utf-8').read() for f in ('app.js', 'app.css'))
    menu = js[js.index('const MENU = ['):js.index('\n];', js.index('const MENU = ['))]
    grupos = [[g] + re.findall(r"\['(\w+)', '[^']+', '(?:vista|flujo|accion)'\]", resto) for g, resto in re.findall(r"^  \['([^']*)', (.*?\])\],$", menu, re.M | re.S)]
    assert [g[0] for g in grupos] == ['', 'SII', 'Programa'] and sum(len(g) - 1 for g in grupos) == 14
    assert '.menu.muy-junto .opcion { height: 28px; }' in css and '.menu.muy-junto .grupo { padding: 8px 12px 4px; }' in css
    rotulos = sum(bool(g[0]) for g in grupos)
    assert 108 + 30 * sum(len(g) - 1 for g in grupos) + 28 * rotulos <= 776  # la marca y el pie, cada opción con su hueco y cada rótulo
    fuera = set(re.findall(r"'(\w+)'", re.search(r'SOLO_DESCARGA = new Set\(\[(.*?)\]', js).group(1)))
    assert fuera == {'descargar', 'equivalencias'} and 'if (!items.length) continue;' in js  # el grupo que se queda sin opciones no se pinta


def test_con_otra_configuracion_se_olvida_lo_de_antes():
    """Al volver a configurar, al unirse a un equipo y al pasar a consulta cambian las sociedades o la carpeta: todo lo que ya tuviera cada pantalla
    se vuelve a pedir. Las estadísticas se quedaban con las cifras de antes. Y al terminar una descarga, lo que sale de lo descargado."""
    js = open(os.path.join(WEB, 'app.js'), encoding='utf-8').read()

    def funcion(nombre):
        return js[js.index('function %s() {' % nombre):js.index('\n}\n', js.index('function %s() {' % nombre))]
    assert 'socs: null, dr: null' in funcion('olvidarDescargado') and 'estado.est.r = estado.intra.r = null' in funcion('olvidarDescargado') and 'for (const f of MODULO.olvidar) f();' in funcion('olvidarDescargado')
    todo = funcion('olvidarTodo')
    assert 'olvidarDescargado();' in todo and all('%s: null' % k in todo for k in ('opciones', 'df', 'comp', 'panel', 'ultimo'))
    cambian = [m.end() for m in re.finditer(r'api\(\)\.(?:guardar_configuracion|unirse_equipo)\(', js)]
    assert len(cambian) == 3 and all('olvidarTodo();' in js[i:i + 400] for i in cambian)
    fin = js.index("t === 'fin_descarga'")
    assert 'olvidarDescargado();' in js[fin:fin + 500]


def test_actualizar_desde_la_ventana(monkeypatch):
    from controlsii import actualizar as ACT
    a = _api()
    monkeypatch.delenv('CONTROLSII_SIN_ACTUALIZAR')
    nueva = ('9.9.9', '- **Novedad:** algo útil\n- Otra cosa\nTexto suelto', 'https://github.com/x/y/releases/download/v9.9.9/instalar.ps1')
    monkeypatch.setattr(ACT, 'ultima', lambda timeout=2.0: nueva)
    r = a.actualizacion()
    assert r['hay'] and r['version'] == '9.9.9' and r['notas'] == ['Novedad: algo útil', 'Otra cosa'] and r['motivo'] == ''
    lanzadas, cerradas, abre = [], [], [True]
    monkeypatch.setattr(ACT, 'instalar', lambda version=None, instalador=None, consola=False: lanzadas.append((version, instalador, consola)))
    monkeypatch.setattr(ACT, 'esperar', lambda proceso, limite=90: abre[0])
    a._ventana.destroy = lambda: cerradas.append(1)
    a._descargando = True
    assert a.actualizar()['ok'] is False and lanzadas == []  # con una descarga en marcha, no
    a._descargando = False
    # si la ventana de la actualización no se abre, esta sigue abierta y ofrece hacerlo en una consola
    abre[0] = False
    r = a.actualizar()
    assert r['ok'] is False and r['consola'] and lanzadas == [('9.9.9', nueva[2], False)] and not cerradas
    assert a.actualizar_consola() == {'ok': True} and lanzadas[-1] == ('9.9.9', nueva[2], True)
    _esperar(lambda: cerradas)
    cerradas.clear()
    a._cerrada = False
    abre[0] = True
    assert a.actualizar() == {'ok': True} and lanzadas[-1] == ('9.9.9', nueva[2], False)
    _esperar(lambda: cerradas)  # en cuanto se ve la ventana de la actualización, esta se cierra para dejarse sustituir
    assert a._cerrada


def test_el_instalador_abre_la_ventana():
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ps1 = open(os.path.join(raiz, 'instalar.ps1'), encoding='utf-8').read()
    assert "'control-sii-ventana.exe'" in ps1 and '$abrir = if (Test-Path $ventana) { $ventana } else { $exe }' in ps1
    accesos = ps1[ps1.index('# 4. accesos directos'):ps1.index('# 5.')]
    assert accesos.count("'Control SII.lnk') $abrir") == 2 and "'Control SII (consola).lnk') $exe" in accesos
    asistente = ps1[ps1.index('# 6. asistente'):]
    assert 'Open-ControlSII $abrir' in asistente and '& $exe configurar' in asistente  # la consola, de reserva


def test_el_icono():
    """Un .ico de verdad con los tamaños que usa Windows y el PNG del README (herramientas/hacer_icono.py)."""
    import struct
    import controlsii.ventana as V
    d = open(V.ICONO, 'rb').read()
    assert struct.unpack_from('<HH', d, 0) == (0, 1)
    tamanos = []
    for i in range(struct.unpack_from('<H', d, 4)[0]):
        ancho, _, _, _, _, bits, largo, desde = struct.unpack_from('<BBBBHHII', d, 6 + 16 * i)
        assert bits == 32 and desde + largo <= len(d)
        tamanos.append(ancho or 256)
    assert {16, 24, 32, 48, 256} <= set(tamanos)
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert open(os.path.join(raiz, 'docs', 'icono.png'), 'rb').read().startswith(b'\x89PNG')


def test_el_instalador_ensena_la_actualizacion_en_una_ventana():
    import base64
    import struct
    import controlsii.ventana as V
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ps1 = open(os.path.join(raiz, 'instalar.ps1'), encoding='utf-8').read()
    # el mismo identificador que la ventana: la barra de tareas la agrupa con su acceso directo
    assert "$IdAplicacion = '%s'" % V.ID_APLICACION in ps1
    # la copia con la ventana se lanza sin consola y con -Command (como «irm | iex», sin directiva de scripts)
    lanza = ps1[ps1.index('function Start-Ventana'):]
    assert '$psi.CreateNoWindow = $true' in lanza
    assert '-Command "iex ([IO.File]::ReadAllText($env:CONTROLSII_GUION))"' in lanza
    # al final: la copia con la ventana; si no, abrirla; y sin ella no se instala con el programa abierto
    fin = ps1[ps1.rindex('if (Test-Copia)'):]
    orden = ['Show-Actualizacion', 'if (Start-Ventana) { exit 0 }', 'if ($env:CONTROLSII_DESDE_PROGRAMA) { exit 1 }',
             'Install-ControlSII']
    assert [fin.index(x) for x in orden] == sorted(fin.index(x) for x in orden)
    # en la ventana no se pregunta nada (no hay consola donde contestar) y uv espera a que el programa se cierre
    assert 'if ($script:Ventana) { return $true }' in ps1[ps1.index('function Confirm-Paso'):ps1.index('function Stop-Instalacion')]
    assert 'Wait-Cerrado $uv' in ps1[ps1.index('function Show-Actualizacion'):ps1.index('function Install-ControlSII')]
    # los accesos directos, con el icono del programa
    assert '"$icono,0"' in ps1 and 'controlsii\\ventana\\icono.ico' in ps1
    m = re.search(r"\$IconoPng = '([A-Za-z0-9+/=]+)'", ps1)
    png = base64.b64decode(m.group(1))
    assert png.startswith(b'\x89PNG') and struct.unpack('>II', png[16:24]) == (64, 64)


# ------------------------------------------------------------------ modo oscuro (el de Windows)
def test_fondo_de_la_ventana_segun_el_modo_de_windows(monkeypatch):
    import controlsii.ventana as V
    monkeypatch.setattr(V, 'modo_oscuro', lambda: True)
    assert V._fondo() == '#14171B'  # el --fondo oscuro de app.css: sin destello blanco al abrir
    monkeypatch.setattr(V, 'modo_oscuro', lambda: False)
    assert V._fondo() == '#F5F6F8'


def _distancia(uno, otro, vista=None):
    """Cuánto se separan dos colores (OKLab, por 100): como los ve todo el mundo o, con «vista», quien confunde el rojo y el
    verde, con las matrices de Machado, Oliveira y Fernandes (2009)."""
    vistas = {'protan': ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)),
              'deutan': ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.011820, .042940, .968881))}

    def lab(color):
        c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
        if vista:
            c = [max(0, min(1, sum(m * x for m, x in zip(fila, c)))) for fila in vistas[vista]]
        a, b, d = [sum(m * x for m, x in zip(fila, c)) ** (1 / 3) for fila in (
            (.4122214708, .5363325363, .0514459929), (.2119034982, .6806995451, .1073969566), (.0883024619, .2817188376, .6299787005))]
        return (.2104542553 * a + .793617785 * b - .0040720468 * d, 1.9779984951 * a - 2.428592205 * b + .4505937099 * d,
                .0259040371 * a + .7827717662 * b - .808675766 * d)
    return 100 * sum((x - y) ** 2 for x, y in zip(lab(uno), lab(otro))) ** .5


@pytest.mark.parametrize('tipos', ['TIPOS_INTRA', 'TIPOS_COMP'])
def test_los_colores_de_una_barra_se_distinguen(tipos):
    """Los tramos de «Cruce intragrupo» y «Comparar», en claro y en oscuro, también para quien confunde el rojo y el verde.
    Todas las parejas: si un tipo no tiene facturas, se tocan los de sus lados."""
    with open(os.path.join(WEB, 'app.js'), encoding='utf-8') as f:
        clases = re.findall(r"'(p-\w+)'", re.search(r'const %s = \[(.*?)\n\];' % tipos, f.read(), re.S).group(1))
    with open(os.path.join(WEB, 'app.css'), encoding='utf-8') as f:
        css = f.read()
    corte = css.index('@media (prefers-color-scheme: dark)')
    assert len(clases) == len(set(clases)) == 5
    for modo in (css[:corte], css[corte:]):
        color = {c: re.search(r'%s: (#\w{6});' % re.search(r'\.%s \{ background: var\((--\w+)\)' % c, css).group(1), modo).group(1) for c in clases}
        for i, a in enumerate(clases):
            for b in clases[i + 1:]:
                assert min(_distancia(color[a], color[b], v) for v in ('protan', 'deutan')) >= 8, (a, b, color[a], color[b])


def test_el_modo_oscuro_cubre_todos_los_colores():
    """Cada variable de color del modo claro tiene su valor oscuro, y fuera de las variables no queda ningún color suelto
    (salvo el blanco del texto sobre el azul de los botones): un color nuevo escrito a mano rompería el modo oscuro."""
    css = open(os.path.join(WEB, 'app.css'), encoding='utf-8').read()
    corte = css.index('@media (prefers-color-scheme: dark)')
    claro, oscuro = css[:corte], css[corte:]
    variables = lambda txt: dict(re.findall(r'(--[a-z0-9-]+):\s*([^;]+);', txt))  # noqa: E731
    es_color = lambda v: re.search(r'#[0-9A-Fa-f]{3,8}\b|rgba?\(|var\(--', v)  # noqa: E731
    faltan = [k for k, v in variables(claro).items() if es_color(v) and k not in variables(oscuro)]
    assert not faltan, faltan
    reglas = re.sub(r':root\s*\{[^}]*\}', '', claro)
    sueltos = [m.strip() for m in re.findall(r'[a-z-]+:\s*[^;{}]*?(?:#[0-9A-Fa-f]{3,8}\b|rgba?\([^)]*\))[^;{}]*', reglas)
               if not re.fullmatch(r'color:\s*#fff', m.strip())]
    assert not sueltos, sueltos


def test_abrir_el_registro_de_la_ultima_descarga(tmp_path):
    """El botón «Abrir el registro» del resultado: solo un sii_*.log de la carpeta de registros de este ordenador,
    aunque el resultado diga otra ruta (aquí no se abre nada: CONTROLSII_SIN_VENTANAS)."""
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'datos')
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    logs = tmp_path / 'logs'
    cfg['rutas']['logs'] = str(logs)
    C.guardar(cfg)
    a = A.Api()
    assert a.abrir_registro() == {'ok': False, 'mensaje': 'No encuentro el registro de la última descarga.'}
    logs.mkdir()
    (logs / 'sii_2026-12-21_1753.log').write_text('registro', encoding='utf-8')
    (logs / 'ultimo_resultado.json').write_text(json.dumps({'log': r'C:\Windows\System32\sii_2026-12-21_1753.log'}),
                                                encoding='utf-8')
    assert a.abrir_registro() == {'ok': True, 'ruta': str(logs / 'sii_2026-12-21_1753.log')}
    js = open(os.path.join(WEB, 'app.js'), encoding='utf-8').read()
    assert 'abrir_registro()' in js and "'Abrir el registro'" in js


def test_ninguna_regla_de_estilo_se_queda_dentro_de_otra():
    """Una llave de más o de menos no da ningún error: lo que va detrás deja de aplicarse, a veces solo en ventanas anchas. Las reglas sueltas empiezan al
    principio de la línea, así que ahí no puede haber nada abierto."""
    css = open(os.path.join(WEB, 'app.css'), encoding='utf-8').read()
    css = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group()), css, flags=re.S)
    abiertas = 0
    for n, linea in enumerate(css.splitlines(), 1):
        assert not abiertas or not re.match(r'[.#a-z:*@]', linea), 'línea %d: algo de antes se ha quedado abierto' % n
        for c in linea:
            abiertas += (c == '{') - (c == '}')
            assert abiertas >= 0, 'línea %d: sobra una llave' % n
    assert not abiertas
