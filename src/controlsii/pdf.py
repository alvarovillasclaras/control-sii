"""Una carta en PDF, sin ninguna librería: de quién, a quién, la fecha, el asunto y el texto, en las páginas que hagan falta.

Usa la letra Helvetica, que todo lector de PDF lleva dentro (no hay que incrustarla), con la tabla de Windows-1252: las
tildes, la eñe, las comillas «» y el euro. Lo que no esté en esa tabla sale como «?»."""
import os
import unicodedata

from controlsii import config as C

ANCHO, ALTO, MARGEN = 595.28, 841.89, 71  # un A4 y 25 mm, en puntos
CUERPO, INTERLINEA = 10.5, 15
# lo que ocupa cada letra de Helvetica, del espacio a la «~», en milésimas del cuerpo; las que llevan tilde, como sin ella
_HELVETICA = (278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556,
              556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833,
              722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556,
              556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334,
              260, 334, 584)
_OTRAS = {'€': 556, '«': 556, '»': 556, '–': 556, '—': 1000, '’': 222, '‘': 222, '“': 333, '”': 333, '·': 278, '¿': 611,
          '¡': 333, 'º': 365, 'ª': 370, '•': 350, '…': 1000}


def _ancho(texto, cuerpo):
    n = 0
    for ch in texto:
        base = unicodedata.normalize('NFD', ch)[0]
        n += _OTRAS.get(ch) or (_HELVETICA[ord(base) - 32] if 32 <= ord(base) < 127 else 556)
    return n * cuerpo / 1000


def _lineas(texto, cuerpo, ancho):
    """El texto en renglones que caben: respeta los saltos que trae y parte una palabra solo si no cabe ella sola."""
    out = []
    for parrafo in texto.replace('\r', '').split('\n'):
        linea = ''
        for palabra in parrafo.split(' '):
            while _ancho(palabra, cuerpo) > ancho:
                k = next(i for i in range(len(palabra), 0, -1) if i == 1 or _ancho(palabra[:i], cuerpo) <= ancho)
                if linea:
                    out.append(linea)
                    linea = ''
                out.append(palabra[:k])
                palabra = palabra[k:]
            junta = linea + ' ' + palabra if linea else palabra
            if linea and _ancho(junta, cuerpo) > ancho:
                out.append(linea)
                junta = palabra
            linea = junta
        out.append(linea)
    return out


def _escapa(texto):
    return texto.encode('cp1252', 'replace').replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)')


def _texto(x, y, texto, cuerpo, negrita=False, gris=False):
    b = _escapa(texto)
    return b'BT /F%d %.1f Tf %s rg %.2f %.2f Td (%s) Tj ET' % (
        2 if negrita else 1, cuerpo, b'0.29 0.33 0.40' if gris else b'0.08 0.10 0.14', x, y, b)


def carta(ruta, de, para, fecha, asunto, texto):
    """Escribe la carta en ruta. de y para: listas de renglones (el primero, el nombre). PermissionError si el PDF de ese
    nombre está abierto."""
    util = ANCHO - 2 * MARGEN
    paginas, y = [[]], ALTO - MARGEN

    def pon(renglones, cuerpo=CUERPO, alto=INTERLINEA, **estilo):
        nonlocal y
        for r in renglones:
            if y < MARGEN:
                paginas.append([])
                y = ALTO - MARGEN
            if r:
                paginas[-1].append(_texto(MARGEN, y, r, cuerpo, **estilo))
            y -= alto
    pon(_lineas(de[0], 13, util * 0.7), 13, 18, negrita=True)
    paginas[0].append(_texto(ANCHO - MARGEN - _ancho(fecha, CUERPO), ALTO - MARGEN, fecha, CUERPO, gris=True))
    pon(de[1:], 9.5, 14, gris=True)
    y -= 26
    pon(_lineas(para[0], CUERPO, util))
    pon(para[1:], 9.5, 14, gris=True)
    y -= 22
    pon(_lineas(asunto, 11.5, util * 0.95), 11.5, 17, negrita=True)
    y -= 6
    pon(_lineas(texto, CUERPO, util))

    n = len(paginas)
    objetos = [b'<< /Type /Catalog /Pages 2 0 R /Lang (es-ES) >>',
               b'<< /Type /Pages /Count %d /Kids [%s] >>' % (n, b' '.join(b'%d 0 R' % (6 + 2 * i) for i in range(n))),
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>',
               b'<< /Title (%s) /Producer (Control SII) >>' % _escapa(asunto)]
    for i, p in enumerate(paginas):
        cuerpo = b'\n'.join(p)
        objetos.append(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Contents %d 0 R /Resources << /Font << /F1 3 0 R '
                       b'/F2 4 0 R >> >> >>' % (ANCHO, ALTO, 7 + 2 * i))
        objetos.append(b'<< /Length %d >>\nstream\n%s\nendstream' % (len(cuerpo), cuerpo))
    pdf, sitios = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'), []
    for i, o in enumerate(objetos, 1):
        sitios.append(len(pdf))
        pdf += b'%d 0 obj\n%s\nendobj\n' % (i, o)
    tabla = len(pdf)
    pdf += b'xref\n0 %d\n0000000000 65535 f \n%s' % (len(objetos) + 1, b''.join(b'%010d 00000 n \n' % s for s in sitios))
    pdf += b'trailer\n<< /Size %d /Root 1 0 R /Info 5 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objetos) + 1, tabla)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = C.tmp_junto(ruta)
    with open(tmp, 'wb') as f:
        f.write(pdf)
    C.reemplazar(tmp, ruta, intentos=3)
    return ruta
