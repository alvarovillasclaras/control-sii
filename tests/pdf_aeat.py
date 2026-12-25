"""PDF inventados como los que da la AEAT al presentar un 322, un 353, un 303 o un 349: las mismas etiquetas en los mismos sitios, con datos de nadie.

Los usan las pruebas y herramientas/capturas.py. escribir() hace un PDF de verdad, que abre cualquier programa.
"""
import zlib


def escribir(ruta, paginas, comprime=True):
    """Un PDF con lo que lleva cada página: [[(x, y, texto)…]…], en puntos desde la esquina de abajo a la izquierda."""
    objetos = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Count %d /Kids [%s] >>' % (len(paginas), b' '.join(b'%d 0 R' % (4 + 2 * i) for i in range(len(paginas)))),
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>']
    for i, textos in enumerate(paginas):
        c = b'\n'.join(b'BT /F1 8 Tf 1 0 0 1 %.1f %.1f Tm (%s) Tj ET' % (x, y, _escapa(s)) for x, y, s in textos)
        objetos.append(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>' % (5 + 2 * i))
        z = zlib.compress(c) if comprime else c
        objetos.append(b'<< /Length %d%s >>\nstream\n%s\nendstream' % (len(z), b' /Filter /FlateDecode' if comprime else b'', z))
    out, donde = b'%PDF-1.4\n', []
    for n, o in enumerate(objetos, 1):
        donde.append(len(out))
        out += b'%d 0 obj\n%s\nendobj\n' % (n, o)
    fin = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n%s' % (len(objetos) + 1, b''.join(b'%010d 00000 n \n' % d for d in donde))
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objetos) + 1, fin)
    with open(ruta, 'wb') as f:
        f.write(out)
    return ruta


def _escapa(s):
    return s.encode('cp1252').replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)')


def _eur(x):
    return '{:,.2f}'.format(x).replace(',', ' ').replace('.', ',').replace(' ', '.')


# el número de cada casilla, por filas: «-» es un hueco
_DEVENGADO = ('159 160 161', '171 172 173', '01 02 03', '162 163 164', '04 05 06', '07 08 09', '10 - 11', '150 151 152', '165 166 167', '12 13 14',
              '153 154 155', '15 16 17', '18 19 20', '21 - 22', '23 - 24', '25 - 26', '156 157 158', '168 169 170', '27 28 29', '30 31 32', '33 34 35',
              '36 - 37', '- - 38')
_DEDUCIBLE = ('39 40', '41 42', '43 44', '45 46', '47 48', '49 50', '51 52', '53 54', '55 56', '57 58', '- 59', '- 60', '- 61', '- 62')
_PAGINA_2 = {76: 754, 63: 737, 65: 720, 77: 703, 66: 686, 68: 667, 69: 638, 70: 622, 71: 539, 72: 522, 120: 505, 122: 488, 123: 471, 124: 454}
_PAGINA_3 = (80, 81, 93, 94, 83, 84, 125, 126, 127, 128, 86, 95, 96, 97, 98, 79, 99, 88)
_LIQUIDACION = {1: 306, 2: 293, 8: 281, 9: 268, 3: 251, 4: 234, 5: 217}
# el 303: las filas de la primera página, y las demás casillas por su altura
_DEVENGADO_303 = ('150 151 152', '165 166 167', '01 02 03', '153 154 155', '04 05 06', '07 08 09', '10 - 11', '12 - 13', '14 - 15', '156 157 158', '168 169 170', '16 17 18',
                  '19 20 21', '22 23 24', '25 - 26', '- - 27')
_DEDUCIBLE_303 = ('28 29', '30 31', '32 33', '34 35', '36 37', '38 39', '40 41', '- 42', '- 43', '- 44', '- 45', '- 46')
_TIPOS_303 = {2: 4, 5: 10, 8: 21, 157: 1.75, 169: 0.5, 20: 1.4, 23: 5.2}  # van impresos, haya algo o no
_PAGINA_3_303 = {59: 767, 60: 750, 120: 733, 122: 716, 123: 699, 124: 682, 63: 654, 75: 626, 76: 565, 64: 548, 66: 531, 77: 514, 110: 497, 78: 480, 87: 463, 69: 437, 70: 420,
                 109: 405, 71: 389}


def _con_importe(n, x, y, casillas, dx=62):
    """El número de una casilla y, si lleva algo, su importe a la derecha."""
    v = casillas.get(int(n))
    return [(x, y, str(n).zfill(2) if int(n) < 100 else str(n))] + ([(x + dx, y - 1.5, _eur(v))] if v else [])


def _portada(modelo, justificante, cuando, nif, nombre):
    return [(159, 771, 'INFORMACIÓN DE LA PRESENTACIÓN DE LA DECLARACIÓN'), (304, 731, 'Modelo %s' % modelo), (62, 683, 'Presentación realizada el:'), (185, 683, ' ' + cuando),
            (62, 623, 'Número de justificante:'), (173, 623, ' ' + justificante), (62, 553, 'NIF Presentador:'), (143, 553, ' ' + nif),
            (62, 533, 'Apellidos y Nombre / Razón social:'), (229, 533, ' ' + nombre)]


def modelo_322(ruta, mes, nif, nombre, casillas, grupo='IVA0123/26', dominante='', justificante='3220000000001', cuando='22-12-2026 a las 10:15:30', anterior='', actividad=None,
               sin_actividad=False, redeme=True):
    """El PDF de un 322 presentado. casillas: {número: importe}. actividad: (código, epígrafe), en diciembre."""
    una = [(512, 761, '322'), (37, 706, 'Sujeto pasivo:'), (102, 705, nif), (411, 717, 'Ejercicio '), (455, 716, mes[:4]), (501, 717, 'Período'), (536, 716, mes[5:7]),
           (37.7, 665, 'Nº Grupo: '), (85, 663.5, grupo), (347, 665, 'NIF de la entidad dominante'), (452, 664, dominante or nif), (377, 685, 'Número justificante: ' + justificante),
           (37, 598, 'Sujeto pasivo inscrito en el Registro de devolución mensual (art. 30 RIVA)')] + ([(285, 597, 'X')] if redeme else [])
    y = 514
    for fila, xs in [(f, (248, 377, 435)) for f in _DEVENGADO] + [(f, (311, 435)) for f in _DEDUCIBLE]:
        for n, x in zip(fila.split(), xs):
            if n != '-':
                una += _con_importe(n, x, y, casillas, 20 if x == 377 else 62)
        y -= 12
    dos = [(171, 721, '64'), (183.6, 719.8, _eur(casillas.get(64, 100)))]
    for n, alto in _PAGINA_2.items():
        dos += _con_importe(n, 435, alto, casillas)
    dos += [(36.7, 320, 'Autoliquidación complementaria'), (36.7, 293.5, 'Número de justificante de la autoliquidación anterior'), (379, 306, 'Sin actividad')]
    dos += ([(225, 318, 'X'), (234, 292.6, anterior)] if anterior else []) + ([(530, 305, 'X')] if sin_actividad else [])
    paginas = [_portada('322', justificante, cuando, nif, nombre), una, dos]
    if mes.endswith('/12'):
        tres = [(41.5, 733, 'Principal'), (514, 744, 'C'), (525, 745.5, 'Epígrafe IAE')] + ([(477, 720, actividad[0]), (515, 720.3, actividad[1])] if actividad else [])
        for i, n in enumerate(_PAGINA_3):
            tres += _con_importe(n, 435, 535 - 17 * i, casillas)
        paginas.append(tres)
    return escribir(ruta, paginas)


def modelo_303(ruta, mes, nif, nombre, casillas, justificante='3030000000001', cuando='20-01-2027 a las 10:15:30', anterior='', actividad=None, sin_actividad=False, redeme=False):
    """El PDF de un 303 presentado, con su página de la compensación o la devolución. casillas: {número: importe}; con la 72 o la 73, a compensar o a devolver."""
    una = [(506, 750, '303'), (416, 710, 'Ejercicio'), (452, 709.6, mes[:4]), (505, 710, 'Período'), (534, 709.6, mes[5:7]), (40, 691.6, 'NIF'), (146, 691.6, 'Apellidos y nombre o Razón social'),
           (39.7, 680.7, nif), (145, 680.2, nombre), (378, 658, 'Número justificante: ' + justificante), (35, 625.6, 'Sujeto pasivo inscrito en el Registro de devolución mensual (art. 30 RIVA)'),
           (306, 624, 'Sujeto pasivo acogido voluntariamente al SII')] + ([(287, 624.5, 'X')] if redeme else [])
    y, c = 399, {**_TIPOS_303, **casillas}
    for fila, xs in [(f, (296, 396, 460)) for f in _DEVENGADO_303] + [(f, (361, 461)) for f in _DEDUCIBLE_303]:
        for n, x in zip(fila.split(), xs):
            if n != '-':
                una += _con_importe(n, x, y, c, 30 if x == 396 else 62)
        y -= 12
    tres = [(167.5, 532, '6'), (167.5, 526, '5'), (181, 531.8, '100,00'), (52, 234, 'Sin actividad'), (117, 159, 'Autoliquidación rectificativa'), (448, 152, 'Nº. de justificante'),
            (51, 135, 'En este caso, consigne a continuación el número de justificante identificativo de la autoliquidación anterior.')]
    for n, alto in _PAGINA_3_303.items():
        tres += _con_importe(n, 462, alto, casillas)
    for n, x, alto in ((62, 361, 654), (74, 361, 626), (68, 42, 408), (108, 42, 356), (112, 42, 294)):
        tres += _con_importe(n, x, alto, casillas)
    tres += ([(100, 158, 'X'), (430, 134, anterior)] if anterior else []) + ([(120, 233, 'X')] if sin_actividad else [])
    paginas = [_portada('303', justificante, cuando, nif, nombre), una, tres]
    if mes.endswith('/12'):
        cuatro = [(41.5, 733, 'Principal'), (525, 745.5, 'Epígrafe IAE')] + ([(477, 720, actividad[0]), (515, 720.3, actividad[1])] if actividad else [])
        for i, n in enumerate(_PAGINA_3):
            cuatro += _con_importe(n, 435, 535 - 17 * i, casillas)
        paginas.append(cuatro)
    seis = [(88, 740, '72'), (103, 737.6, 'C'), (143, 526, '73'), (158, 523.8, 'D'), (146, 440, '111')]
    seis += [(x, alto, _eur(casillas[n])) for n, x, alto in ((72, 124, 738), (73, 179, 524.6), (111, 182, 438)) if casillas.get(n)]
    return escribir(ruta, paginas + [seis])


def modelo_349(ruta, periodo, nif, nombre, operadores, rectificaciones=(), justificante='3490000000001', cuando='15-01-2027 a las 10:15:30', complementaria=False,
               telefono='900000000', contacto='RUIZ ARBEA ANA', antiguo=False, resumen=None):
    """El PDF de un 349 presentado. operadores: [(país, número, nombre, clave, base)]; rectificaciones: [(país, número, nombre, clave, período, base rectificada,
    base declarada)]; resumen: lo que dice sumar, si no es lo que suman. antiguo: como los de 2022, con unos rótulos que no dicen qué letras son."""
    anio, p = periodo.split('/')
    cuantos, suma = resumen or (len(operadores), sum(o[4] for o in operadores))
    dos = [(37.9, 698.9, 'Declarante'), (401, 674, '(con 4 cifras)'), (371, 650.3, 'Per$odo' if antiguo else 'Período'), (457.7, 506.4, '01'), (457.7, 482.5, '02'), (457.7, 458.5, '03'),
           (457.7, 434.2, '04'), (36, 373.2, 'Declaración complementaria'), (36, 353.9, 'Declaración sustitutiva'), (36, 564.6, 'Apellidos y nombre (por este orden) de la persona con quien relacionarse'),
           (359.9, 563.6, 'Teléfono de contacto'), (524.1, 673.5, anio), (38.5, 666.8, nif), (38.5, 642.6, nombre), (359.7, 551.5, telefono), (37.1, 551.5, contacto),
           (373.6, 721.5, ' Número justificante: ' + justificante), (541.6, 649.3, p), (555.4, 504.2, str(cuantos)), (520.4, 481, _eur(suma))]
    dos += [(555.4, 456.2, str(len(rectificaciones))), (520.4, 432, _eur(sum(r[5] for r in rectificaciones)))] if rectificaciones else []
    dos += [(200, 373, 'X')] if complementaria else []
    portada = _portada('349', justificante, cuando, nif, nombre)
    paginas = [[(x, y, 'MODELO' if t == 'Modelo 349' else t) for x, y, t in portada] + [(466, 731, '349')] if antiguo else portada, dos]
    for lista, titulo in ((operadores, 'Relación de operaciones intracomunitarias'), (rectificaciones, 'Relación de rectificaciones de períodos anteriores')):
        for i in range(0, len(lista), 8):
            hoja = [(330.7, 811.5, titulo), (293.4, 761, ' Número justificante: ' + justificante), (188.4, 759.3, p), (132, 758.6, anio), (37.5, 759.3, nif)]
            for j, (pais, numero, quien, clave, *lo_demas) in enumerate(lista[i:i + 8]):
                y = 711 - 82 * j
                hoja += [(40.1, y, pais), (73.3, y - 0.3, numero), (160.5, y - 0.6, quien[:40]), (466.1, y + 0.7, clave)]
                if len(lo_demas) == 1:
                    hoja.append((524.6, y + 0.1, _eur(lo_demas[0])))
                else:
                    hoja += [(73, y - 30, lo_demas[0][:4]), (160, y - 30, lo_demas[0][5:]), (300, y - 30, _eur(lo_demas[1])), (524.6, y - 30, _eur(lo_demas[2]))]
            paginas.append(hoja)
    return escribir(ruta, paginas)


def modelo_353(ruta, mes, nif, nombre, casillas, entidades, grupo='IVA0123/26', justificante='3530000000001', cuando='23-12-2026 a las 09:00:00'):
    """El PDF de un 353 presentado. entidades: [(NIF, resultado, participación o None, justificante de su 322)], la dominante la primera. Como en los de
    verdad, un resultado de cero no sale escrito."""
    una = [(507, 759, '353'), (39.5, 710, 'Declarante:'), (97, 707, nif), (411, 720.6, 'Ejercicio'), (454, 719, mes[:4]), (499, 720.6, 'Período'), (537, 719, mes[5:7]),
           (39.5, 665, 'Nº Grupo:'), (92, 663, grupo), (365, 602, '% de participación '), (239, 174, 'Número de justificante de la autoliquidación anterior ')]
    for i, (n, resultado, participacion, just) in enumerate(entidades):
        y = 577 - 12 * i
        una += [(149, y, n), (441, y, just)] + ([(311, y, _eur(resultado))] if resultado else []) + ([(399, y, _eur(participacion))] if participacion else [])
    for n, alto in _LIQUIDACION.items():
        una += _con_importe(n, 417, alto, casillas, 79)
    for n, alto in ((6, 125), (7, 73)):  # a compensar y a devolver
        una += _con_importe(n, 110, alto, casillas, 45)
    return escribir(ruta, [_portada('353', justificante, cuando, nif, nombre), una])
