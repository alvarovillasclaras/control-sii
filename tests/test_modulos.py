"""Lo que otro programa puede añadir a Control SII (modulos.py): pantallas, avisos y ayuda. Sin ninguno, Control SII es solo el del SII."""
import os
import re
import types

import pytest

from controlsii import ayuda, modulos, panel
from controlsii.ventana import WEB
from controlsii.ventana import api as A


@pytest.fixture
def sin_modulos(monkeypatch):
    monkeypatch.setattr(modulos, '_registrados', [])


def test_sin_modulos(sin_modulos):
    assert modulos.todos() == () and modulos.reunir('avisos', {}, None, None) == [] and modulos.dato('NOMBRE', 'x') == 'x'
    a = A.crear()
    assert type(a) is A.Api and a.piezas() == {'nombre': 'Control SII', 'lema': '', 'ficheros': []} and A.titulo() == 'Control SII'
    assert ayuda.partes() == [('programa', 'El programa'), ('sii', 'El SII')] and ayuda.url('no-esta') is None


def test_un_modulo_lo_anade_todo(sin_modulos, tmp_path):
    class Suya:
        def saluda(self):
            return 'hola'
    tema = ayuda.tema('nuevo', 'Lo nuevo', 'Qué hace', [('p', 'Algo')])
    m = types.SimpleNamespace(NOMBRE='Otro programa', LEMA='Con más cosas', SE_ACTUALIZA=False, Api=Suya, WEB=[str(tmp_path / 'suyo.js')], PARTES_AYUDA=[('otra', 'Otra')],
                              avisos=lambda cfg, cons, hoy: [{'clase': 'p-mal', 'texto': 'Suyo', 'detalle': '', 'ir': 'otra'}], url=lambda k: 'https://sede.agenciatributaria.gob.es/' if k == 'suya' else None,
                              ayuda=lambda r: {'temas': [('inicio', tema)], 'mas': {'que-hace': [('p', 'Y más')]}, 'grupos': [{'grupo': 'Suyo', 'parte': 'otra', 'temas': []}]})
    modulos.anadir(m)
    modulos.anadir(m)  # dos veces es como una
    assert modulos.todos() == (m,)
    a = A.crear()
    assert a.saluda() == 'hola' and isinstance(a, A.Api) and a.actualizacion()['motivo'] == 'aparte'  # no busca versiones: no es la de GitHub
    assert a.piezas()['nombre'] == A.titulo() == 'Otro programa' and a.piezas()['ficheros'][0].startswith('file:///') and a.piezas()['ficheros'][0].endswith('/suyo.js')
    assert panel.revisar(None, [], None, mas=modulos.reunir('avisos', {}, None, None))[0]['texto'] == 'Suyo'  # lo más grave, lo primero
    g = ayuda.guia(None)
    claves = [t['clave'] for x in g for t in x['temas']]
    assert claves[claves.index('inicio') + 1] == 'nuevo' and g[-1]['parte'] == 'otra' and ayuda.partes()[-1] == ('otra', 'Otra')
    bloques = next(t for x in g for t in x['temas'] if t['clave'] == 'que-hace')['bloques']
    assert bloques[[b[0] for b in bloques].index('nota') - 1] == ['p', 'Y más'] and ayuda.url('suya').startswith('https://')


def test_control_sii_no_sabe_nada_de_los_impuestos():
    """La regla de la separación: el código de Control SII no nombra a ningún módulo ni los carga por su cuenta."""
    raiz = os.path.dirname(os.path.dirname(WEB))
    for carpeta, _, ficheros in os.walk(raiz):
        for f in ficheros:
            if f.endswith(('.py', '.js', '.css', '.html')):
                texto = open(os.path.join(carpeta, f), encoding='utf-8').read()
                assert 'controlfiscal' not in texto and not re.search(r'entry_points|import_module|__import__', texto), f


def test_la_ventana_carga_las_piezas_antes_de_pintar():
    js = open(os.path.join(WEB, 'app.js'), encoding='utf-8').read()
    arranca = js[js.index('async function arrancar() {'):]
    assert arranca.index('await cargarPiezas();') < arranca.index('pintar();')
    for k in ('pantallas', 'entrar', 'revisar', 'olvidar'):
        assert 'MODULO.%s' % k in js.replace("MODULO[k]", '')
