"""Dice qué ha cambiado en las preguntas frecuentes del SII de la AEAT desde la última vez que se repasó el resumen de la Ayuda.

    uv run python herramientas/faq_aeat.py              qué preguntas han cambiado, son nuevas o ya no están, y cuáles
                                                        de las nuestras (src/controlsii/faq_sii.py) salen de ellas
    uv run python herramientas/faq_aeat.py --guardar    lo de hoy, como repasado (después de corregir faq_sii.py)
    uv run python herramientas/faq_aeat.py CARPETA      con las páginas ya guardadas: 1.html, 2.html… 9.html

Baja las nueve páginas públicas y las compara con faq_aeat.json, donde no hay nada del texto oficial: solo la fecha de cada
apartado y una huella de cada pregunta con su respuesta. Acaba con código 1 si hay algo que repasar.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import lxml.html

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'src'))
from controlsii import faq_sii as F  # noqa: E402

RUTA = os.path.join(AQUI, 'faq_aeat.json')


def bajar(n):
    """La página de un apartado, como la ve cualquiera (es pública: sin certificado ni nada nuestro)."""
    peticion = urllib.request.Request(F.url(str(n)), headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(peticion, timeout=60) as r:
        return r.read()


def leer(pagina):
    """(fecha en que se actualizó, {identificador: (pregunta, respuesta)}) de una página."""
    doc = lxml.html.fromstring(pagina, parser=lxml.html.HTMLParser(encoding='utf-8'))
    textos = {}
    for boton in doc.iter('button'):
        clave = boton.get('id') or ''
        if clave.endswith(F.SUFIJO):
            caja = doc.get_element_by_id('collapse-' + clave)
            textos[clave[:-len(F.SUFIJO)]] = tuple(re.sub(r'\s+', ' ', ' '.join(x.itertext())).strip() for x in (boton, caja))
    pies = [t.get('datetime') for p in doc.iter('p') if 'gina actualizada' in ''.join(p.itertext()) for t in p.iter('time')]
    if not textos or not pies:
        raise ValueError('la página no tiene la forma de siempre: hay que revisar leer()')
    a, m, d = pies[0].split('-')
    return '%s/%s/%s' % (d, m, a), textos


def huella(texto):
    """Sin contar espacios: que cambie la maqueta de la página no es un cambio."""
    return hashlib.sha256(re.sub(r'\s+', '', ''.join(texto)).encode('utf-8')).hexdigest()[:12]


def comparar(paginas, guardado):
    """Qué hay que repasar, en frases. paginas: {apartado: lo que da leer}; guardado: el contenido de faq_aeat.json."""
    nuestras = {}
    for g in F.grupos():
        for t in g['temas']:
            for q in [q for tipo, c in t['bloques'] if tipo == 'preguntas' for q in c]:
                for c in q['citas']:
                    nuestras.setdefault(c, []).append('«%s» en %s' % (q['pregunta'], t['titulo']))
    frases = []
    for n, (fecha, textos) in sorted(paginas.items()):
        antes = guardado['apartados'].get(str(n), {'fecha': '', 'preguntas': {}})
        cambios = []
        for clave, texto in textos.items():
            if clave not in antes['preguntas']:
                cambios.append(('NUEVA', texto[0], clave))
            elif antes['preguntas'][clave] != huella(texto):
                cambios.append(('CAMBIA', texto[0], clave))
        cambios += [('YA NO ESTÁ', clave, clave) for clave in antes['preguntas'] if clave not in textos]
        if cambios or fecha != antes['fecha'] or fecha != F.APARTADOS[n][2]:
            frases.append('%d. %s, actualizado el %s (repasado con la versión del %s; en faq_sii.py pone %s)' % (
                n, F.APARTADOS[n][0], fecha, antes['fecha'] or '—', F.APARTADOS[n][2]))
        for que, pregunta, clave in cambios:
            frases.append('   %s: %s\n      %s\n      nuestras: %s' % (que, pregunta, F.url('%d:%s' % (n, clave)), '; '.join(
                nuestras.get('%d:%s' % (n, clave), [])) or 'ninguna'))
    return frases


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('carpeta', nargs='?', help='páginas ya guardadas (1.html … 9.html), en vez de bajarlas')
    p.add_argument('--guardar', action='store_true', help='apuntar lo de hoy como repasado')
    a = p.parse_args()

    def pagina(n):
        if a.carpeta:
            with open(os.path.join(a.carpeta, '%d.html' % n), 'rb') as f:
                return leer(f.read())
        return leer(bajar(n))
    with ThreadPoolExecutor(3) as grupo:
        paginas = dict(zip(F.APARTADOS, grupo.map(pagina, F.APARTADOS)))
    guardado = {'repasado': '', 'apartados': {}}
    if os.path.exists(RUTA):
        with open(RUTA, encoding='utf-8') as f:
            guardado = json.load(f)
    frases = comparar(paginas, guardado)
    print('\n'.join(frases) or 'Nada nuevo desde el repaso del %s: %d preguntas en %d apartados.' % (
        guardado['repasado'], sum(len(t) for _, t in paginas.values()), len(paginas)))
    if a.guardar:
        nuevo = {'repasado': date.today().strftime('%d/%m/%Y'), 'apartados': {
            str(n): {'fecha': fecha, 'preguntas': {k: huella(t) for k, t in textos.items()}}
            for n, (fecha, textos) in sorted(paginas.items())}}
        with open(RUTA, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(nuevo, f, indent=1, ensure_ascii=False)
            f.write('\n')
        print('Apuntado como repasado en %s. Pon la misma fecha en REVISADO y en APARTADOS (faq_sii.py).' % os.path.basename(RUTA))
        return 0
    return 1 if frases else 0


if __name__ == '__main__':
    sys.exit(main())
