"""Las preguntas sobre el SII de la Ayuda: están todas las de la AEAT, cada una lleva a la suya, y los plazos del programa son
los de sus ejemplos."""
import json
import os
import re
import sys
from datetime import date

import pytest

from controlsii import ayuda
from controlsii import cruce as X
from controlsii import estadisticas as S
from controlsii import faq_sii as F
from controlsii.ventana import api as A

HERRAMIENTAS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'herramientas')
sys.path.insert(0, HERRAMIENTAS)
import faq_aeat  # noqa: E402

FEST = X.festivos_nacionales([2025, 2026])


def _textos(c):
    """Todo lo que se lee en una respuesta, sin las direcciones."""
    if isinstance(c, str):
        yield c
    elif isinstance(c, dict):
        yield from _textos(c['columnas'])
        yield from _textos(c['filas'])
    else:
        for x in c:
            yield from _textos(x)


# ---- el contenido
def test_estan_todas_las_preguntas_de_la_aeat():
    """Las 156 oficiales salen en alguna respuesta, no hay ninguna inventada, y las fechas son las del último repaso."""
    with open(os.path.join(HERRAMIENTAS, 'faq_aeat.json'), encoding='utf-8') as f:
        d = json.load(f)
    oficiales = {'%s:%s' % (n, k) for n, a in d['apartados'].items() for k in a['preguntas']}
    citas = {c for q in F.preguntas() for c in q['citas']}
    assert len(oficiales) == 156 and citas == oficiales
    assert d['repasado'] == F.REVISADO
    assert {int(n): a['fecha'] for n, a in d['apartados'].items()} == {n: a[2] for n, a in F.APARTADOS.items()}


def test_las_respuestas_son_un_resumen():
    """Cortas, sin preguntas repetidas en un tema, y cada tema acaba diciendo de dónde sale y que lo que vale es la AEAT."""
    temas = [t for g in F.grupos() for t in g['temas']]
    assert all(g['parte'] == 'sii' for g in F.grupos()) and len({t['clave'] for t in temas}) == len(temas) == 10
    for t in temas:
        faq = [q for tipo, c in t['bloques'] if tipo == 'preguntas' for q in c]
        assert len({q['pregunta'] for q in faq}) == len(faq), t['clave']
        for q in faq:
            assert q['citas'] and q['respuesta'], q['pregunta']
            texto = ' '.join(s for _, c in q['respuesta'] for s in _textos(c))
            assert len(re.findall(r'\w+', texto)) <= 175, q['pregunta']
        tipo, fuente = t['bloques'][-1]
        assert tipo == 'nota' and F.REVISADO in fuente and 'No es un texto oficial' in fuente and 'vale lo que' in fuente, t['clave']
        for n in {int(c.split(':')[0]) for q in faq for c in q['citas']}:
            assert '«%s» (%s)' % (F.APARTADOS[n][0], F.APARTADOS[n][2]) in fuente, t['clave']


def test_cada_enlace_va_a_la_aeat():
    """La ventana pide una clave, y solo se abre lo que está en las listas: siempre una página de la AEAT."""
    claves = list(F.SITIOS) + [str(n) for n in F.APARTADOS] + [c for q in F.preguntas() for c in q['citas']]
    claves += [e[0] for q in F.preguntas() for tipo, c in q['respuesta'] if tipo == 'enlaces' for e in c]
    for c in claves:
        assert re.match(r'https://(sede|www2)\.agenciatributaria\.gob\.es/', F.url(c) or ''), c
    assert F.url('2:f28c6c3d02bc9510').endswith('/2-registro-cuestiones-comunes.html#f28c6c3d02bc9510' + F.SUFIJO)
    for mala in ('', None, '0', '10', '2:', '2:zzz', '2:f28c6c3d02bc9510x', '2:F28C6C3D02BC9510', '2\n', 'https://example.com',
                 'javascript:alert(1)', 'file:///C:/', ['2'], {}):
        assert F.url(mala) is None, mala


def test_la_ventana_abre_solo_paginas_de_la_aeat(monkeypatch):
    abiertas = []
    monkeypatch.setattr('webbrowser.open', abiertas.append)
    monkeypatch.delenv('CONTROLSII_SIN_VENTANAS', raising=False)
    a = A.Api()
    assert a.abrir_aeat('calculadora') and a.abrir_aeat('2:f28c6c3d02bc9510')
    assert abiertas == [F.url('calculadora'), F.url('2:f28c6c3d02bc9510')]
    for mala in ('', None, '10', 'https://example.com', '2:zzz', ['2'], {}):
        assert a.abrir_aeat(mala) is False
    monkeypatch.setenv('CONTROLSII_SIN_VENTANAS', '1')
    a.abrir_aeat('pagina')
    assert len(abiertas) == 2


def test_en_la_consola_cada_tema_trae_sus_direcciones():
    """Sin enlaces que pulsar, se leen: al final de cada tema del SII, la página de la AEAT de la que sale."""
    textos = dict(ayuda.temas({'rutas': {}}))
    for t in [t for g in F.grupos() for t in g['temas']]:
        apartados = {c.split(':')[0] for tipo, b in t['bloques'] if tipo == 'preguntas' for q in b for c in q['citas']}
        for n in apartados:
            assert F.url(n) in textos[t['titulo']], (t['clave'], n)
        for tipo, b in t['bloques']:
            for q in b if tipo == 'preguntas' else ():
                assert q['pregunta'] in textos[t['titulo']], q['pregunta']


# ---- los plazos del programa, con los ejemplos de la AEAT
@pytest.mark.parametrize('libro, periodo, desde, ultimo', [
    ('emitidas', (2025, 8), (2025, 8, 1), (2025, 8, 7)),       # un servicio del 1 de agosto, facturado ese día
    ('emitidas', (2025, 9), (2025, 10, 10), (2025, 10, 15)),   # del 3 de septiembre, facturado el 10 de octubre
    ('emitidas', (2025, 7), (2025, 7, 15), (2025, 7, 21)),     # entrega intracomunitaria que salió el 19 de junio
    ('emitidas', (2025, 7), (2025, 8, 2), (2025, 8, 7)),       # una venta del 6 de julio, facturada el 2 de agosto
    ('recibidas', (2025, 7), (2025, 8, 13), (2025, 8, 18)),    # el 15 de agosto es fiesta y cae en viernes
    ('recibidas', (2025, 9), (2025, 10, 13), (2025, 10, 15)),  # deducida en septiembre
    ('recibidas', (2025, 10), (2025, 10, 13), (2025, 10, 17)),  # y la misma, en octubre
    ('recibidas', (2025, 9), (2025, 10, 10), (2025, 10, 15)),
    ('recibidas', (2025, 10), (2025, 10, 10), (2025, 10, 16)),
    ('recibidas', (2025, 10), (2025, 11, 10), (2025, 11, 14)),  # una importación
])
def test_los_ejemplos_de_plazos_de_la_aeat(libro, periodo, desde, ultimo):
    """El último día que dice la AEAT está en plazo, y el siguiente, sea el que sea, ya no."""
    def tarde(dia):
        r = {'periodo': date(*periodo, 1), 'tipo': 'F1', 'presentacion': dia,
             'expedicion' if libro == 'emitidas' else 'registro': date(*desde)}
        return S.retraso(libro, r, FEST)[0]
    ultimo = date(*ultimo)
    assert not tarde(ultimo)
    assert all(tarde(date.fromordinal(ultimo.toordinal() + n)) for n in range(1, 12))


# ---- la herramienta que dice qué ha cambiado
def _pagina(fecha, *preguntas):
    cuerpo = ''.join('<button id="%s%s"><span> %s </span></button><div id="collapse-%s%s"><p>%s</p></div>'
                     % (k, F.SUFIJO, p, k, F.SUFIJO, r) for k, p, r in preguntas)
    return ('<html><body><button id="otro">Menú</button>%s<p>Página actualizada: <time datetime="%s">hoy</time></p></body></html>'
            % (cuerpo, fecha)).encode('utf-8')


def test_la_herramienta_dice_que_ha_cambiado():
    a, b, c = 'f28c6c3d02bc9510', '334e6c3d02bc9510', '0000000000000001'
    fecha, textos = faq_aeat.leer(_pagina('2026-12-17', (a, '¿Uno?', 'Sí.'), (b, '¿Dos?', 'No.')))
    assert fecha == '17/12/2026' and textos == {a: ('¿Uno?', 'Sí.'), b: ('¿Dos?', 'No.')}
    guardado = {'repasado': '', 'apartados': {'2': {'fecha': fecha, 'preguntas': {k: faq_aeat.huella(t) for k, t in textos.items()}}}}
    assert faq_aeat.comparar({2: (fecha, textos)}, guardado) == []
    maqueta = faq_aeat.leer(_pagina('2026-12-17', (a, '¿Uno?', '  Sí\n .'), (b, '¿Dos?', 'No.')))
    assert faq_aeat.comparar({2: maqueta}, guardado) == []  # otros espacios no son un cambio
    nueva = faq_aeat.leer(_pagina('2027-01-08', (a, '¿Uno?', 'Ya no.'), (c, '¿Tres?', 'Quizá.')))
    texto = '\n'.join(faq_aeat.comparar({2: nueva}, guardado))
    assert 'actualizado el 08/01/2027' in texto
    assert 'CAMBIA: ¿Uno?' in texto and '«La factura está bien, pero se envió mal» en Corregir facturas y registros' in texto
    assert 'NUEVA: ¿Tres?' in texto and 'nuestras: ninguna' in texto and 'YA NO ESTÁ: ' + b in texto
    with pytest.raises(ValueError):
        faq_aeat.leer(b'<html><body>Otra cosa</body></html>')
