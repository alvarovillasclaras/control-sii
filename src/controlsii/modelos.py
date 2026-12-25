"""Los ficheros del 322, del 353, del 303 y del 349 para importarlos en la web de la AEAT, con su diseño de registro.

Cada página se describe campo a campo y por su orden (PAGINAS); el sitio de cada uno sale de sumar los largos. Así se ve de un vistazo lo que
cambia de un año a otro, y los tests comparan cada posición con el diseño oficial. Lo mismo que escribe un fichero lo lee: cada uno se vuelve a
leer nada más hacerlo y se comprueba que dice lo que tenía que decir.

Los diseños son los de la AEAT: DR322e26 (versión 1.1), DR353e26 (1.2) y DR303e26 (1.01) para 2026, y DR322e27, DR353e27 y DR303e27 (1.0) desde
2027. El del 349, que es de otro tipo, es el del anexo de la Orden EHA/769/2010, con lo que cambió en 2020. Los importes vienen de iva.py y de
m349.py: aquí solo se hacen las cuentas del final del 353 y del 303. Tampoco se envía nada: el fichero lo importa la persona, que lo revisa y lo
presenta.
"""
import re
import unicodedata
from collections import defaultdict
from decimal import Decimal

PRIMER_ANIO = 2026  # antes, el 322 tenía otro diseño
MAX_DEPENDIENTES = 20  # las que caben en la página del 353
CODIGO = 'iso-8859-1'  # la codificación que lee la AEAT
# las filas de los tipos rebajados de 2022 a 2024: ahora la AEAT las pide a cero
SOLO_CEROS = {'322': (153, 154, 155, 165, 166, 167, 168, 169, 170), '303': (153, 155, 165, 167, 16, 18)}
# en el 303 cada fila tiene su tipo, que va escrito aunque no lleve nada
TIPOS_303 = {n: Decimal(t) for n, t in ((151, 0), (166, 0), (2, 4), (154, 0), (5, 10), (8, 21), (157, '1.75'), (169, '0.5'), (17, 0), (20, '1.4'), (23, '5.2'))}
GRUPO = re.compile(r'IVA\d{4}/\d\d|\d{4}/\d\d[ABG]VA|31\d{5}')  # los números de grupo que admite el formulario de la AEAT

# Los campos, separados por espacios. Un número es una casilla: 17 cifras; con ±, puede ser negativa; con %, un tipo o un porcentaje, 5 cifras.
# «_34» son 34 blancos y «0x17», 17 ceros. «nif:9» es un dato con su largo. Lo demás se escribe tal cual.
_INTRAGRUPO = '159 160% 161 171 172% 173 1 2% 3 162 163% 164 4 5% 6 7 8% 9 10± 11±'
_GENERAL = '150 151% 152 165 166% 167 12 13% 14 153 154% 155 15 16% 17 18 19% 20 21 22 23 24 25± 26±'
_RECARGO = '156 157% 158 168 169% 170 27 28% 29 30 31% 32 33 34% 35 36± 37±'
_DEDUCIBLE = '39 40 41 42 43± 44± 45 46 47 48 49 50 51 52 53 54 55 56 57± 58± 59± 60± 61± 62±'
_INFORMACION = '70± 71± 72± 120± 122± 123± 124± 74± 75± complementaria:1 anterior:13 sin_actividad:1'
_VOLUMEN = '89% 90% 91% 92% 80± 81± 93± 94± 83± 84± _17 86± 95± 96± 97± 98± 79± 99± 88± 107% 125± 126± 127± 128±'
_LIQUIDACION = '1± 2 8 9 3±'
_FINAL_353 = '4± 10 5± complementaria:1 anterior:13 sin_actividad:1'
_LINEAS_303 = ('150 151% 152 165 166% 167 1 2% 3 153 154% 155 4 5% 6 7 8% 9 10 11 12 13 14± 15± 156 157% 158 168 169% 170 16 17% 18 19 20% 21 22 23% 24 25± 26± 27± '
               '28 29 30 31 32 33 34 35 36 37 38 39 40± 41± 42± 43± 44± 45± 46±')
_INFORMACION_303 = '59± 60± 120± 122± 123± 124± 62± 63± 74± 75± 76± 64± 65% 66± 77 110 78 87 68± 108± 69±'
_VOLUMEN_303 = '89% 90% 91% 92% 107% 80± 81± 93± 94± 83± 84± 125± 126± 127± 128± 86± 95± 96± 97± 98± 79± 99± 88±'
PAGINAS = {
    ('322', 1): {2026: '<T32201000> _2 nif:9 nombre:60 _20 ejercicio:4 periodo:2 grupo:10 papel:1 nif_dominante:9 _1 marcas:7 %s %s %s _34 38± %s _360 </T32201000>'
                 % (_INTRAGRUPO, _GENERAL, _RECARGO, _DEDUCIBLE)},
    ('322', 2): {2026: '<T32202000> _1 76± 63± _5 65± 77 66 67± 68± 69± 112 %s 64%% _1945 </T32202000>' % _INFORMACION,
                 2027: '<T32202000> _1 76± 63± 64%% 65± 77 66 67± 68± 0x17 69± 112 %s 0x84 _1949 </T32202000>' % _INFORMACION},
    ('322', 3): {2026: '<T32203000> _1 actividad:3 iae:4 _35 %s _1186 </T32203000>' % _VOLUMEN,
                 2027: '<T32203000> _1 actividad:3 iae:4 _35 %s 0x17 _1169 </T32203000>' % _VOLUMEN},
    ('353', 1): {2026: '<T35301000> _1 tipo:1 nif:9 nombre:60 _20 ejercicio:4 periodo:2 grupo:10 marcas:2 _1 entidades:984 _3 %s %s _429 </T35301000>'
                 % (_LIQUIDACION, _FINAL_353),
                 2027: '<T35301000> _1 tipo:1 nif:9 nombre:60 _20 ejercicio:4 periodo:2 grupo:10 marcas:2 _1 entidades:984 _3 %s 0x17 %s _412 </T35301000>'
                 % (_LIQUIDACION, _FINAL_353)},
    ('353', 2): {2026: '<T35302000> _1 iban:34 _342 </T35302000>'},  # solo va si se pide la devolución
    ('303', 1): {2026: '<T30301000> _1 tipo:1 nif:9 nombre:80 ejercicio:4 periodo:2 marcas:9 _9 otras:4 %s _534 </T30301000>' % _LINEAS_303,
                 2027: '<T30301000> _1 tipo:1 nif:9 nombre:80 ejercicio:4 periodo:2 marcas:9 _9 otras:4 %s 0x1 _533 </T30301000>' % _LINEAS_303},
    ('303', 3): {2026: '<T30303000> %s 70 109 112 71± sin_actividad:1 rectificativa:1 anterior:13 _1 111 motivo:1 _1 _546 </T30303000>' % _INFORMACION_303,
                 2027: '<T30303000> %s 0x17 70 109 112 71± sin_actividad:1 0x84 rectificativa:1 anterior:13 _1 111 motivo:1 _1 0x51 _394 </T30303000>' % _INFORMACION_303},
    ('303', 4): {2026: '<T30304000> _1 actividad:3 iae:4 _36 %s _600 </T30304000>' % _VOLUMEN_303,
                 2027: '<T30304000> _1 actividad:3 iae:4 _36 %s 0x17 _583 </T30304000>' % _VOLUMEN_303},
    ('303', 'DID'): {2026: '<T303DID00> _11 iban:34 _137 sepa:1 _617 </T303DID00>'}}  # va siempre: en blanco, si la AEAT no tiene que devolver nada
_ENTIDAD = 'nif:9 resultado± participacion% justificante:13'  # y tres blancos entre una y otra
LARGOS = {('322', 1): {2026: 1800}, ('322', 2): {2026: 2300, 2027: 2400}, ('322', 3): {2026: 1600}, ('353', 1): {2026: 1700}, ('353', 2): {2026: 400},
          ('303', 1): {2026: 1581}, ('303', 3): {2026: 1017}, ('303', 4): {2026: 998}, ('303', 'DID'): {2026: 823}}


def _del_anio(por_anio, anio):
    """Lo que vale para un año: lo último que haya hasta él."""
    return por_anio[max(a for a in por_anio if a <= max(anio, PRIMER_ANIO))]


def campos(pagina):
    """[(posición, largo, qué, nombre)] de una página: 'casilla' (sin signo), 'signo', 'tanto', 'dato', 'blancos', 'ceros' o 'fijo'."""
    out, pos = [], 1
    for t in pagina.split():
        m = re.fullmatch(r'(\w+?)(±|%)|(\d+)|_(\d+)|0x(\d+)|(\w+):(\d+)', t)
        if m is None:
            x = ('fijo', t, len(t))
        elif m.group(2):
            x = ('signo', m.group(1), 17) if m.group(2) == '±' else ('tanto', m.group(1), 5)
        elif m.group(3):
            x = ('casilla', m.group(3), 17)
        elif m.group(4) or m.group(5):
            x = ('blancos', '', int(m.group(4))) if m.group(4) else ('ceros', '', int(m.group(5)))
        else:
            x = ('dato', m.group(6), int(m.group(7)))
        out.append((pos, x[2], x[0], x[1]))
        pos += x[2]
    return out


# ------------------------------------------------------------------ cómo se escribe cada cosa
def letras(texto, largo):
    """Solo mayúsculas, números y blancos, como pide la AEAT: sin acentos ni signos. La Ñ sí vale."""
    s = ''.join(c if c == 'Ñ' else unicodedata.normalize('NFKD', c)[:1] for c in str(texto or '').upper())
    return ' '.join(re.sub(r'[^A-Z0-9Ñ]', ' ', s).split())[:largo].ljust(largo)


def _cifras(valor, largo, que, nombre):
    """Un importe en céntimos, con ceros delante. Los negativos llevan una N en la primera posición, si el campo los admite."""
    n = int((Decimal(valor or 0) * 100).to_integral_value())
    if n < 0 and que != 'signo':
        raise ValueError('La casilla [%s] no admite importes negativos, y sale %s.' % (nombre, _euros(valor)))
    s = str(abs(n)).rjust(largo - (n < 0), '0')
    if len(s) > largo - (n < 0):
        raise ValueError('El importe de la casilla [%s] no cabe: %s.' % (nombre, _euros(valor)))
    return ('N' if n < 0 else '') + s


def _euros(x):
    return '{:,.2f}'.format(Decimal(x)).replace(',', ' ').replace('.', ',').replace(' ', '.').replace('-', '−') + ' €'


def _pagina(pagina, datos, casillas):
    out = []
    for _, largo, que, nombre in campos(pagina):
        if que == 'fijo':
            out.append(nombre)
        elif que in ('blancos', 'ceros'):
            out.append((' ' if que == 'blancos' else '0') * largo)
        elif que == 'dato':
            s = str(datos.get(nombre) or '')
            if len(s) > largo:
                raise ValueError('No cabe en el fichero: «%s».' % s)
            out.append(s.ljust(largo))
        else:
            out.append(_cifras(casillas.get(int(nombre) if nombre.isdigit() else nombre), largo, que, nombre))
    return ''.join(out)


def _leer_pagina(pagina, texto):
    """Lo contrario de _pagina: ({dato: valor}, {casilla: importe}). ValueError si lo fijo no está en su sitio."""
    datos, casillas = {}, {}
    for pos, largo, que, nombre in campos(pagina):
        s = texto[pos - 1:pos - 1 + largo]
        if que == 'fijo' and s != nombre or que == 'ceros' and s.strip('0') or que == 'blancos' and s.strip():
            raise ValueError('El fichero no tiene el diseño que tocaba en la posición %d.' % pos)
        if que == 'dato':
            datos[nombre] = s.rstrip()
        elif que in ('casilla', 'signo', 'tanto'):
            if not re.fullmatch(r'N?\d+', s) or s[0] == 'N' and que != 'signo':
                raise ValueError('No hay un importe en la posición %d.' % pos)
            casillas[int(nombre) if nombre.isdigit() else nombre] = Decimal(('-' if s[0] == 'N' else '') + s.lstrip('N')) / 100
    return datos, casillas


def _sobre(modelo, mes, contenido):
    """La cabecera y el cierre del fichero, iguales en todos los modelos."""
    que = 'T%s0%s%s0000' % (modelo, mes[:4], mes[5:7])
    return '<%s><AUX>%s0001%s</AUX>%s</%s>' % (que, ' ' * 70, ' ' * 226, contenido, que)


def leer(texto):
    """Lo que dice un fichero: {'modelo', 'mes', 'datos', 'casillas', 'entidades'}."""
    m = re.match(r'<(T(322|353|303)0(\d{4})(\d\d)0000)><AUX>.{300}</AUX>', texto, re.S)
    cierre = '</%s>' % m.group(1) if m else ''
    if m is None or not texto.endswith(cierre):
        raise ValueError('No es un fichero del 322, del 353 ni del 303.')
    modelo, anio, p, datos, casillas = m.group(2), int(m.group(3)), m.end(), {}, {}
    fin = len(texto) - len(cierre)
    while p < fin:
        n = texto[p + 5:p + 8]  # cada página dice cuál es: <T32202000>, <T303DID00>
        n = n if n == 'DID' else int(n[:2]) if n[:2].isdigit() else 0
        if (modelo, n) not in PAGINAS:
            raise ValueError('El fichero lleva una página que no es de este modelo.')
        largo = _del_anio(LARGOS[modelo, n], anio)
        d, c = _leer_pagina(_del_anio(PAGINAS[modelo, n], anio), texto[p:p + largo])
        datos.update(d)
        casillas.update(c)
        p += largo
    if p != fin:
        raise ValueError('Al fichero le sobra o le falta algo.')
    entidades = []
    for i in range(0, len(datos.get('entidades', '').rstrip()), 47):
        d, c = _leer_pagina(_ENTIDAD, datos['entidades'][i:i + 44].ljust(44))
        if d['nif']:
            entidades.append(dict(d, **c))
    return {'modelo': modelo, 'mes': '%s/%s' % m.group(3, 4), 'datos': datos, 'casillas': casillas, 'entidades': entidades}


# ------------------------------------------------------------------ los tres modelos
# la web de la AEAT no deja importar un fichero que pide dinero y no dice en qué cuenta
SIN_CUENTA = 'Falta la cuenta (IBAN) para la devolución. Escríbela en los datos %s.'


def _se_puede(modelo, mes, casillas):
    """ValueError si es de un año de antes o si lleva algo en una fila que la AEAT pide a cero."""
    if int(mes[:4]) < PRIMER_ANIO:
        raise ValueError('Los ficheros se generan desde %d.' % PRIMER_ANIO)
    mal = [n for n in SOLO_CEROS[modelo] if casillas.get(n)]
    if mal:
        raise ValueError('Hay ventas con más tipos de IVA o de recargo de los que admite el modelo: la AEAT pide a cero la casilla [%d].' % mal[0])


def fichero_322(d):
    """El texto del fichero de una sociedad. d: 'mes', 'nif', 'nombre', 'grupo' (su número), 'dominante' (el NIF), 'redeme' y 'casillas'
    ({número: importe}); si es complementaria, 'anterior' (el justificante); 'sin_actividad'; y en diciembre 'anual': None si presenta el 390 o
    {'actividad', 'iae', 'casillas'} con el volumen de operaciones del año."""
    anio, mes, c, anual = int(d['mes'][:4]), d['mes'][5:7], d['casillas'], d.get('anual')
    _se_puede('322', d['mes'], c)
    # Régimen avanzado, no. Devolución mensual. Criterio de caja, no. Y en diciembre: sin cambios en la prorrata especial, exonerada o no del 390 y
    # si tuvo operaciones. El pago a cuenta de los carburantes solo se pregunta desde febrero
    diciembre = '000' if mes != '12' else '31%d' % (1 if anual['casillas'].get(88) else 2) if anual else '320'
    datos = {'nif': d['nif'], 'nombre': letras(d['nombre'], 60), 'ejercicio': d['mes'][:4], 'periodo': mes, 'grupo': d['grupo'], 'papel': 'D' if d['nif'] == d['dominante'] else 'P',
             'nif_dominante': d['dominante'], 'marcas': '2%d2%s%s' % (1 if d.get('redeme') else 2, diciembre, '0' if mes == '01' else '1' if c.get(112) else '2'),
             'complementaria': 'X' if d.get('anterior') else '', 'anterior': d.get('anterior'), 'sin_actividad': 'X' if d.get('sin_actividad') else ''}
    paginas = [_pagina(_del_anio(PAGINAS['322', n], anio), datos, c) for n in (1, 2)]
    if mes == '12' and anual:
        paginas.append(_pagina(_del_anio(PAGINAS['322', 3], anio), {'actividad': anual['actividad'], 'iae': anual['iae']}, anual['casillas']))
    return _comprobado(_sobre('322', d['mes'], ''.join(paginas)), {**(anual['casillas'] if mes == '12' and anual else {}), **c})


def liquidar_353(resultados, pendientes=0, carburantes=0, anterior=0, devolver=False):
    """Las casillas del 353. resultados: la [68] de cada 322; pendientes: las cuotas a compensar de meses anteriores; carburantes: la suma de las
    [112]; anterior: el resultado de la autoliquidación que se complementa. Las cuotas pendientes se aplican hasta donde lleguen y, si se pide la
    devolución, todas. Devuelve ({casilla: importe}, tipo de declaración)."""
    c = {1: sum(resultados, Decimal(0)), 2: Decimal(pendientes), 4: Decimal(anterior), 10: Decimal(carburantes)}
    c[8] = c[2] if devolver and c[1] < c[2] else min(c[2], max(c[1], Decimal(0)))
    c[9], c[3] = c[2] - c[8], c[1] - c[8]
    c[5] = c[3] - c[4] - c[10]
    return c, 'I' if c[5] > 0 else 'N' if not c[5] else 'D' if devolver else 'C'


def fichero_353(d):
    """El texto del fichero del grupo. d: 'mes', 'nif' y 'nombre' de la dominante, 'grupo', 'redeme', 'tipo', 'casillas' (liquidar_353), 'entidades'
    ([{'nif', 'resultado', 'participacion', 'justificante'}], la dominante la primera), 'anterior', 'sin_actividad' y, si se pide la devolución, 'cuenta'."""
    anio, entidades = int(d['mes'][:4]), d['entidades']
    if anio < PRIMER_ANIO:
        raise ValueError('Los ficheros se generan desde %d.' % PRIMER_ANIO)
    if len(entidades) > MAX_DEPENDIENTES + 1:
        raise ValueError('En la página del 353 caben %d sociedades y el grupo tiene %d: rellénalo en la web de la AEAT.' % (MAX_DEPENDIENTES + 1, len(entidades)))
    if d['tipo'] == 'D' and not d.get('cuenta'):
        raise ValueError(SIN_CUENTA % 'del grupo')
    vacia = {'nif': '', 'justificante': ''}
    bloques = [_pagina(_ENTIDAD, x, dict(x, participacion=None) if i == 0 else x) for i, x in enumerate(entidades + [vacia] * (MAX_DEPENDIENTES + 1 - len(entidades)))]
    datos = {'tipo': d['tipo'], 'nif': d['nif'], 'nombre': letras(d['nombre'], 60), 'ejercicio': d['mes'][:4], 'periodo': d['mes'][5:7], 'grupo': d['grupo'],
             'marcas': '2%d' % (1 if d.get('redeme') else 2), 'entidades': d['entidades'] and (' ' * 3).join(bloques), 'complementaria': 'X' if d.get('anterior') else '',
             'anterior': d.get('anterior'), 'sin_actividad': 'X' if d.get('sin_actividad') else ''}
    paginas = [_pagina(_del_anio(PAGINAS['353', 1], anio), datos, d['casillas'])]
    if d['tipo'] == 'D':
        paginas.append(_pagina(_del_anio(PAGINAS['353', 2], anio), {'iban': d['cuenta']}, {}))
    return _comprobado(_sobre('353', d['mes'], ''.join(paginas)), d['casillas'], entidades, d['cuenta'] if d['tipo'] == 'D' else '')


def liquidar_303(casillas, pendientes=0, devolver=False, anterior=0):
    """Las cuentas del final de un 303, desde el resultado del régimen general, la [46]. pendientes: las cuotas a compensar de meses anteriores, que se
    aplican hasta donde lleguen y, si se pide la devolución, todas; anterior: en una rectificativa, lo que ya se declaró a ingresar. Devuelve
    ({casilla: importe}, tipo de declaración)."""
    c = defaultdict(Decimal, casillas)
    c[64] = c[66] = c[46] + c[76]
    c[65], c[110] = Decimal(100), Decimal(pendientes)
    antes = c[66] + c[77] + c[68]
    c[78] = c[110] if devolver and antes < c[110] else min(c[110], max(antes, Decimal(0)))
    c[87], c[69], c[70] = c[110] - c[78], antes - c[78], Decimal(anterior)
    c[71] = c[69] - c[70] - c[112]
    c[111] = min(-c[71], c[70]) if c[71] < 0 else Decimal(0)  # lo que se pagó de más en la que se corrige
    a_favor = -c[71] - c[111]
    return dict(c), 'I' if c[71] > 0 else 'N' if not a_favor else 'D' if devolver else 'C'


def fichero_303(d):
    """El texto del fichero de una sociedad que no está en un grupo. d: 'mes', 'nif', 'nombre', 'redeme', 'tipo' y 'casillas' (liquidar_303),
    'sin_actividad'; si es rectificativa, 'anterior' (el justificante); si la AEAT tiene que devolver algo, 'cuenta'; y en diciembre 'anual', como en el 322."""
    anio, mes, c, anual = int(d['mes'][:4]), d['mes'][5:7], d['casillas'], d.get('anual') if d['mes'].endswith('/12') else None
    _se_puede('303', d['mes'], c)
    if d['tipo'] == 'C' and c.get(78):
        raise ValueError('La AEAT no admite un resultado a compensar si se han aplicado cuotas de meses anteriores, y con el pago a cuenta de carburantes '
                         'sale así. Rellénalo en su web.')
    devuelve = d['tipo'] == 'D' or c.get(111)  # lo que se pide, o lo que se pagó de más en la que se corrige: en los dos casos hace falta la cuenta
    if devuelve and not d.get('cuenta'):
        raise ValueError(SIN_CUENTA % 'de la sociedad')
    # solo foral, no. Devolución mensual. Régimen simplificado, nada (3). Conjunta, no. Criterio de caja, no, y si ha comprado a quien lo tiene. Sin cambios en
    # la prorrata especial ni concurso. Y después: si está en el SII porque quiere, que en un 303 mensual siempre es que no; exonerada del 390 y con operaciones
    # en el año (en diciembre), y el pago a cuenta de los carburantes, que se pregunta desde febrero de 2026
    datos = {'tipo': d['tipo'], 'nif': d['nif'], 'nombre': letras(d['nombre'], 80), 'ejercicio': d['mes'][:4], 'periodo': mes,
             'marcas': '2%d322%d222' % (1 if d.get('redeme') else 2, 1 if c.get(74) or c.get(75) else 2),
             'otras': '2%s%s' % ('1%d' % (1 if anual['casillas'].get(88) else 2) if anual else '00', '0' if d['mes'] == '2026/01' else '1' if c.get(112) else '2'),
             'rectificativa': 'X' if d.get('anterior') else '', 'anterior': d.get('anterior'), 'motivo': 'X' if d.get('anterior') else '',
             'sin_actividad': 'X' if d.get('sin_actividad') else ''}
    c = {**c, **TIPOS_303}
    paginas = [_pagina(_del_anio(PAGINAS['303', n], anio), datos, c) for n in (1, 3)]
    if anual:
        paginas.append(_pagina(_del_anio(PAGINAS['303', 4], anio), {'actividad': anual['actividad'], 'iae': anual['iae']}, anual['casillas']))
    # la cuenta, y que es española (1)
    paginas.append(_pagina(_del_anio(PAGINAS['303', 'DID'], anio), {'iban': d['cuenta'], 'sepa': '1'} if devuelve else {'sepa': '0'}, {}))
    return _comprobado(_sobre('303', d['mes'], ''.join(paginas)), {**(anual['casillas'] if anual else {}), **c}, cuenta=d['cuenta'] if devuelve else '')


def _comprobado(texto, casillas, entidades=(), cuenta=''):
    """Vuelve a leer el fichero recién hecho: cada casilla tiene que decir lo que se calculó, y la cuenta tiene que ser la que se escribió."""
    x = leer(texto)
    mal = [n for n, v in casillas.items() if x['casillas'].get(n, Decimal(0)) != Decimal(v or 0)]
    otra = x['datos'].get('iban', '') != cuenta
    if mal or otra or [(e['nif'], e['resultado'], e['justificante']) for e in x['entidades']] != [(e['nif'], Decimal(e['resultado']), e['justificante']) for e in entidades]:
        raise ValueError('El fichero no ha salido como se había calculado%s. No lo uses y avísanos con «Enviar un problema».' % (
            ' en la casilla [%s]' % mal[0] if mal else ' en la cuenta' if otra else ''))
    return texto


# ------------------------------------------------------------------ el 349: una línea de 500 posiciones por registro
# (dato, largo, cómo se escribe): «n», cifras con ceros delante; «i», un importe en céntimos, igual; «a», letras y números con blancos detrás; «t», un
# nombre, solo con mayúsculas y números; «», blancos
_CUAL_349 = [('tipo', 1, 'n'), ('modelo', 3, 'n'), ('ejercicio', 4, 'n'), ('nif', 9, 'a')]
_QUIEN_349 = [*_CUAL_349, ('', 58, ''), ('pais', 2, 'a'), ('numero', 15, 'a'), ('nombre', 40, 't'), ('clave', 1, 'a')]
REGISTROS_349 = {
    'declarante': [*_CUAL_349, ('nombre', 40, 't'), ('', 1, ''), ('telefono', 9, 'n'), ('contacto', 40, 't'), ('identificativo', 13, 'n'),
                   ('complementaria', 1, 'a'), ('sustitutiva', 1, 'a'), ('anterior', 13, 'n'), ('periodo', 2, 'a'), ('operadores', 9, 'n'), ('importe', 15, 'i'),
                   ('rectificados', 9, 'n'), ('importe_rectificado', 15, 'i'), ('truncado', 1, 'a'), ('', 204, ''), ('representante', 9, 'a'), ('', 101, '')],
    'operador': [*_QUIEN_349, ('base', 13, 'i'), ('', 354, '')],
    'rectificacion': [*_QUIEN_349, ('', 13, ''), ('su_ejercicio', 4, 'n'), ('su_periodo', 2, 'a'), ('base', 13, 'i'), ('declarada', 13, 'i'), ('', 322, '')]}


def _registro(que, datos):
    out = []
    for nombre, largo, como in REGISTROS_349[que]:
        v = datos.get(nombre)
        if como == 'i':
            if Decimal(v or 0) < 0:
                raise ValueError('El 349 no admite importes negativos, y %s sale con %s.' % (datos.get('nombre') or 'uno', _euros(v)))
            v = int((Decimal(v or 0) * 100).to_integral_value())
        s = letras(v, largo) if como == 't' else str(v or '').rjust(largo, '0') if como in ('n', 'i') else str(v or '').ljust(largo)
        if len(s) > largo or como == 'n' and not s.isdigit():
            raise ValueError('No cabe en el fichero: «%s».' % s)
        out.append(s)
    return ''.join(out)


def _leer_registro(que, linea):
    out, p = {}, 0
    for nombre, largo, como in REGISTROS_349[que]:
        s, p = linea[p:p + largo], p + largo
        if como == '' and s.strip() or como in ('n', 'i') and not s.isdigit():
            raise ValueError('El fichero no tiene el diseño que tocaba en la posición %d.' % (p - largo + 1))
        if nombre:
            out[nombre] = Decimal(s) / 100 if como == 'i' else s.rstrip()
    return out


def fichero_349(d):
    """El texto del 349 de una sociedad. d: 'periodo' ('2026/4T' o, si es de un mes, '2026/10'), 'nif', 'nombre', 'telefono' y 'contacto' (con quién hablar),
    'identificativo' (13 cifras, desde 349), 'truncado' (un mes que lleva también el anterior), 'operadores' ([{'pais', 'numero', 'nombre', 'clave', 'base'}]) y
    'rectificaciones' ([{…, 'periodo', 'base' (la que tenía que ser) y 'declarada'}])."""
    anio, periodo = d['periodo'].split('/')
    suyo = {'modelo': '349', 'ejercicio': anio, 'nif': d['nif']}
    ops, rec = d['operadores'], d['rectificaciones']
    lineas = [_registro('operador', dict(x, **suyo, tipo='2')) for x in ops]
    lineas += [_registro('rectificacion', dict(x, **suyo, tipo='2', su_ejercicio=x['periodo'][:4], su_periodo=x['periodo'][5:])) for x in rec]
    cabeza = _registro('declarante', dict(suyo, tipo='1', nombre=d['nombre'], telefono=d['telefono'], contacto=d['contacto'], identificativo=d['identificativo'], periodo=periodo,
                                          operadores=len(ops), importe=sum(x['base'] for x in ops), rectificados=len(rec), importe_rectificado=sum(x['base'] for x in rec),
                                          truncado='X' if d.get('truncado') else ''))
    texto = ''.join(x + '\r\n' for x in [cabeza, *lineas])
    y, esta = leer_349(texto), lambda x, *mas: (x['pais'], x['numero'], x['clave'], Decimal(x['base']), *(x[k] for k in mas))  # se vuelve a leer: tiene que decir lo mismo
    if (y['periodo'], y['nif'], y['importe']) != (d['periodo'], d['nif'], sum(x['base'] for x in ops)) or [esta(x) for x in ops] != [esta(x) for x in y['operadores']] or [
            esta(x, 'periodo', 'declarada') for x in rec] != [esta(x, 'periodo', 'declarada') for x in y['rectificaciones']]:
        raise ValueError('El fichero no ha salido como se había calculado. No lo uses y avísanos con «Enviar un problema».')
    return texto


def leer_349(texto):
    """Lo que dice un fichero del 349, con las claves de fichero_349 y las sumas de su primera línea."""
    lineas = texto.split('\r\n')
    if lineas.pop() or not lineas or any(len(x) != 500 for x in lineas) or not lineas[0].startswith('1349') or any(not x.startswith('2349') for x in lineas[1:]):
        raise ValueError('No es un fichero del 349.')
    d = _leer_registro('declarante', lineas[0])
    d.update(periodo='%s/%s' % (d['ejercicio'], d['periodo']), truncado=d['truncado'] == 'X', operadores=[], rectificaciones=[])
    for x in lineas[1:]:
        if x[133:146].strip():
            d['operadores'].append(_leer_registro('operador', x))
        else:
            y = _leer_registro('rectificacion', x)
            d['rectificaciones'].append(dict(y, periodo='%s/%s' % (y['su_ejercicio'], y['su_periodo'])))
    return d


def guardar(ruta, texto):
    """El fichero, con la codificación de la AEAT y tal cual: sin cambiar los saltos de línea."""
    with open(ruta, 'w', encoding=CODIGO, newline='') as f:
        f.write(texto)
