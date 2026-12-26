"""Las normas del IVA, del 349 y del 347 en la Ayuda: cada respuesta dice de dónde sale, solo se abren páginas oficiales y lo que cuentan es lo que hace el programa."""
import re
from datetime import date

from controlsii import ayuda, declarados, iva, m347, m349
from controlsii import normas as N
from controlsii.ventana import api as A

TEMAS = [t for g in N.grupos() for t in g['temas']]
PREGUNTAS = [(t, q) for t in TEMAS for q in t['bloques'][0][1]]


def texto(q):
    return ' '.join(' '.join(c) if isinstance(c, list) else c for _, c in q['respuesta'])


def buscar(clave, que):
    return next(texto(q) for t, q in PREGUNTAS if t['clave'] == clave and que in q['pregunta'])


def test_cada_respuesta_es_corta_y_dice_de_donde_sale():
    assert len(PREGUNTAS) >= 95 and len({q['pregunta'] for _, q in PREGUNTAS}) == len(PREGUNTAS)
    assert len({t['clave'] for t in TEMAS}) == len(TEMAS) and {g['parte'] for g in N.grupos()} == {'iva', '349', '347'}
    for t, q in PREGUNTAS:
        assert q['fuentes'] and all(N.url(k) and como for k, como in q['fuentes']), q['pregunta']
        assert 15 <= len(re.findall(r'\w+', texto(q))) <= 230 and '  ' not in texto(q), q['pregunta']
        assert all(len(c) <= 600 for tipo, c in q['respuesta'] if tipo == 'p'), q['pregunta']  # en párrafos que se leen
    for t in TEMAS:
        tipo, nota = t['bloques'][-1]
        assert tipo == 'nota' and N.REVISADO in nota and 'No es un texto oficial' in nota and 'vale lo que diga la norma' in nota, t['clave']


def test_solo_paginas_oficiales(monkeypatch):
    usadas = {k for _, q in PREGUNTAS for k, _ in q['fuentes']}
    assert usadas == set(N.FUENTES) and len(set(N.FUENTES.values())) == len(N.FUENTES)  # ninguna de más ni repetida
    assert all(re.match(r'https://(www\.boe\.es|sede\.agenciatributaria\.gob\.es|eur-lex\.europa\.eu)/', u) for u in N.FUENTES.values())
    abiertas = []
    monkeypatch.setattr('webbrowser.open', abiertas.append)
    monkeypatch.delenv('CONTROLSII_SIN_VENTANAS', raising=False)
    assert A.Api().abrir_aeat('rgat-33') and abiertas == ['https://www.boe.es/buscar/act.php?id=BOE-A-2007-15984#a33']
    assert all(A.Api().abrir_aeat(x) is False for x in ('https://example.com', 'rgat-9999', None, ['rgat-33'], {})) and len(abiertas) == 1


def test_en_la_consola_se_lee_todo():
    textos = dict(ayuda.temas({'rutas': {}}))
    for t in TEMAS:
        assert t['titulo'] in textos and 'De dónde sale:' in textos[t['titulo']], t['clave']
        for q in t['bloques'][0][1]:
            assert ayuda._rich(q['pregunta']) in textos[t['titulo']] and N.url(q['fuentes'][0][0]) in textos[t['titulo']], q['pregunta']


def test_dicen_lo_mismo_que_hace_el_programa():
    """Si cambia una regla en el programa, o en la Ayuda, tienen que cambiar las dos."""
    assert '3.005,06 € justos no entra' in buscar('347-importes', '¿Cuándo se pasa') and declarados.UMBRAL == m347.UMBRAL == 300506
    assert 'al 1 de marzo de 2027' in buscar('347-plazos', '¿Cuándo se presenta?') and m347.plazo(2026) == date(2027, 3, 1)
    assert {'importacion', 'exportacion', 'ue349', 'retencion', 'sin_nif'} <= set(declarados.MOTIVOS) and '349' in buscar('347-fuera', 'otra declaración')
    paises = buscar('349-vies', '¿Qué número')
    for pais, cifras in (('DE', '9 cifras en Alemania'), ('IT', '11 cifras en Italia'), ('SE', '12 en Suecia')):
        assert cifras in paises and re.fullmatch(m349.PAISES[pais][1], '1' * int(cifras.split()[0])), pais
    # las casillas que se citan son las del modelo con que se hacen los ficheros
    c22, c03 = (iva.CASILLAS[m] for m in ('322', '303'))
    deducible = buscar('iva-deducible', '¿Cómo se ordena el IVA deducible?')
    for k in ('interior', 'inversion', 'importacion', 'importacion_inv', 'ue', 'ue_inv'):
        assert '[%d][%d]' % c03[k] in deducible and 45 <= c22[k][0] < c22[k][1] <= 56, k
