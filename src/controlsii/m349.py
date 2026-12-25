"""El 349: las ventas y las compras con otros países de la UE, por operador y clave, desde el libro de IVA; si es lo que se presentó, y el fichero
para la web de la AEAT. Estar en el SII no libra de presentarlo.

- **Las operaciones** salen de los códigos de IVA que en «Equivalencias» van a la UE. El 349 pide además si son de bienes o de servicios, que llevan
  otra clave (E o S en las ventas, A o I en las compras): lo dice la persona para cada código (objetos) y, mientras no lo diga, el SII en cada venta
  y el nombre del código en las demás.
- **El operador** es el NIF-IVA de la otra parte, con las letras de su país. Si el libro no las trae, las pone el SII. Cada país tiene las suyas
  (PAISES): lo que no encaja no va en el fichero hasta que se corrige.
- **Lo que se queda fuera** se enseña: compras con inversión del sujeto pasivo a quien tiene un NIF de la UE, que suelen ser un código mal puesto.
- **Los abonos** restan en su período. Si corrigen una factura de otro, la persona dice de cuál y van como rectificación, con lo que se declaró
  entonces y lo que tenía que ser.
- **Cada cuánto** se presenta lo deciden las ventas a la UE: con más de 50.000 € en el trimestre o en uno de los cuatro anteriores, cada mes
  (artículo 81 del Reglamento del IVA).
- **Se guarda** en <carpeta de datos>/.control-sii/349.json: lo que dice la persona y lo que dicen los PDF de lo presentado.

No prepara las operaciones triangulares ni las ventas en consigna (claves T, M, H, R, D y C): se añaden en la web de la AEAT.
"""
import json
import os
import re
from collections import Counter, OrderedDict, defaultdict
from datetime import date, timedelta
from decimal import Decimal

from controlsii import config as C
from controlsii import equipo as E
from controlsii import iva as V
from controlsii import libros as L
from controlsii import modelos as M

FICHERO = '349.json'
LIMITE = Decimal(50000)  # ventas a la UE de un trimestre: por encima, el 349 es de cada mes
CERO, CENTIMOS = Decimal(0), Decimal(1)  # por debajo de un euro, la diferencia con lo presentado es redondeo
CLAVES = OrderedDict([('E', 'Ventas de bienes'), ('S', 'Servicios prestados'), ('A', 'Compras de bienes'), ('I', 'Servicios recibidos')])
OTRAS = {'T': 'Operación triangular', 'M': 'Venta de bienes tras importarlos', 'H': 'Venta de bienes tras importarlos, por representante',
         'R': 'Envío en consigna', 'D': 'Devolución de una consigna', 'C': 'Cambio de cliente en una consigna'}  # las que solo pueden venir en un PDF
DE_LIBRO = {'E': ('E', 'S'), 'R': ('A', 'I')}
OBJETOS = {'E': {'bienes': 'E', 'servicios': 'S'}, 'R': {'bienes': 'A', 'servicios': 'I'}}
FUERA = '-'  # no va en el 349
ORDINAL = ('1.er', '2.º', '3.er', '4.º')
ATRAS = 8  # trimestres que se ofrecen para decir cuál corrige un abono

# las letras de cada país y qué detrás de ellas, según el anexo de la Orden EHA/769/2010
PAISES = {'DE': ('Alemania', r'\d{9}'), 'AT': ('Austria', r'[A-Z0-9]{9}'), 'BE': ('Bélgica', r'\d{10}'), 'BG': ('Bulgaria', r'\d{9,10}'), 'CY': ('Chipre', r'[A-Z0-9]{9}'),
          'HR': ('Croacia', r'\d{11}'), 'DK': ('Dinamarca', r'\d{8}'), 'SI': ('Eslovenia', r'\d{8}'), 'EE': ('Estonia', r'\d{9}'), 'FI': ('Finlandia', r'\d{8}'),
          'FR': ('Francia', r'[A-Z0-9]{11}'), 'EL': ('Grecia', r'\d{9}'), 'XI': ('Irlanda del Norte', r'[A-Z0-9]{5}|[A-Z0-9]{9}|[A-Z0-9]{12}'), 'NL': ('Países Bajos', r'[A-Z0-9]{12}'),
          'HU': ('Hungría', r'\d{8}'), 'IT': ('Italia', r'\d{11}'), 'IE': ('Irlanda', r'[A-Z0-9]{8,9}'), 'LV': ('Letonia', r'\d{11}'), 'LT': ('Lituania', r'\d{9}|\d{12}'),
          'LU': ('Luxemburgo', r'\d{8}'), 'MT': ('Malta', r'\d{8}'), 'PL': ('Polonia', r'\d{10}'), 'PT': ('Portugal', r'\d{9}'), 'CZ': ('República Checa', r'\d{8,10}'),
          'SK': ('Eslovaquia', r'\d{10}'), 'RO': ('Rumanía', r'\d{2,10}'), 'SE': ('Suecia', r'\d{12}')}


def partir(nif, pais=''):
    """(país, número) de un NIF-IVA, como los pide el 349, o None si no es de otro país de la UE o no tiene las cifras del suyo. pais: el que dice el SII,
    por si el libro lo trae sin sus letras."""
    s = re.sub(r'[^A-Z0-9]', '', str(nif or '').upper())
    for p, n in ((s[:2], s[2:]), (pais, s)):
        p = 'EL' if p == 'GR' else p  # Grecia firma con las dos primeras letras de su nombre en griego
        if p in PAISES and re.fullmatch(PAISES[p][1], n):
            return p, n
    return None


def objeto_por_nombre(codigo):
    """'bienes' o 'servicios', si el nombre de un código de IVA lo dice; '' si no dice nada o dice las dos cosas."""
    n = L.norm_txt(codigo)
    serv, bien = re.search(r'\b(serv|prest)\w*', n), re.search(r'\b(bien|merc|good|entrega)\w*', n)
    return 'servicios' if serv and not bien else 'bienes' if bien and not serv else ''


# ------------------------------------------------------------------ los períodos: '2026/4T' o, si es de un mes, '2026/10'
def trimestre_de(mes):
    return '%s/%dT' % (mes[:4], (int(mes[5:7]) + 2) // 3)


def meses_de(periodo):
    anio, p = periodo.split('/')
    return ['%s/%02d' % (anio, int(p[0]) * 3 - 2 + i) for i in range(3)] if p.endswith('T') else [periodo]


def _mover(trimestre, n):
    """El trimestre que hay n después (o antes, con n negativo)."""
    k = int(trimestre[:4]) * 4 + int(trimestre[5]) - 1 + n
    return '%d/%dT' % (k // 4, k % 4 + 1)


def _mes(mes):
    """Solo el nombre: el año ya lo dice el trimestre."""
    return V.MESES[int(mes[5:7]) - 1]


def texto_periodo(periodo):
    return '%s trimestre de %s' % (ORDINAL[int(periodo[5]) - 1], periodo[:4]) if periodo.endswith('T') else V.texto_mes(periodo)


def periodos(ventas, trimestre):
    """Cómo se presenta un trimestre: [(período, sus meses, ¿lleva también el mes anterior?)]. ventas: {mes: base de las ventas a la UE}. Con más de 50.000 €
    en uno de los cuatro trimestres anteriores, cada mes; si se pasa en este, desde el mes en que se pasa."""
    suma = lambda ms: sum((ventas.get(m, CERO) for m in ms), CERO)  # noqa: E731
    a, b, c = meses_de(trimestre)
    if suma([a]) > LIMITE or any(suma(meses_de(_mover(trimestre, -n))) > LIMITE for n in range(1, 5)):
        return [(m, [m], False) for m in (a, b, c)]
    if suma([a, b]) > LIMITE:
        return [(b, [a, b], True), (c, [c], False)]
    return [(trimestre, [a, b, c], False)]


def plazo(periodo, festivos=()):
    """El último día para presentarlo: el 20 del mes siguiente (el de julio, el 20 de septiembre; el de diciembre y el del cuarto trimestre, el 30 de enero)
    o, si no es hábil, el primero que lo sea."""
    anio, mes = int(periodo[:4]), int(meses_de(periodo)[-1][5:7])
    d = date(anio + 1, 1, 30) if mes == 12 else date(anio, 9, 20) if mes == 7 else date(anio, mes + 1, 20)
    while d.weekday() > 4 or d in festivos:
        d += timedelta(days=1)
    return d


# ------------------------------------------------------------------ lo que se guarda
def _ruta(cfg):
    return os.path.join(E.carpeta(cfg), FICHERO)


_PARTES = ('objetos', 'claves', 'facturas', 'operadores', 'abonos', 'contacto', 'presentados')


def leer(cfg):
    """Lo que ha dicho la persona y lo que dicen los PDF: {'objetos': {código: 'bienes' o 'servicios'}, 'claves': {sociedad|libro|operador|clave que saldría: la
    que lleva}, 'facturas': {una operación: la que lleva ella sola}, 'operadores': {operador: su NIF-IVA corregido}, 'abonos': {factura: {'periodo', 'declarada'}},
    'contacto': {'telefono', 'nombre'}, 'presentados': {sociedad|período: {…}}}. Si el fichero está pero no se puede leer, ValueError: así nunca se escribe encima."""
    try:
        with open(_ruta(cfg), encoding='utf-8-sig') as f:
            d = json.load(f)
    except FileNotFoundError:
        d = {}
    except ValueError:
        d = None
    if not isinstance(d, dict) or not all(isinstance(d.get(k, {}), dict) for k in _PARTES):
        raise ValueError('No se puede leer el fichero del 349, así que no se cambia. Está en «%s».' % _ruta(cfg))
    return {k: d.get(k, {}) for k in _PARTES}


def _escribir(cfg, d):
    os.makedirs(E.carpeta(cfg), exist_ok=True)
    E._escribir(_ruta(cfg), dict({'version': 1}, **d))


def _nombres(cfg):
    return {s['nif']: s['nombre'] for s in cfg.get('sociedades') or []}


def poner_objeto(cfg, codigo, objeto):
    """Si un código de IVA es de bienes o de servicios; '' para que vuelva a lo que se propone."""
    d = leer(cfg)
    if objeto not in ('', 'bienes', 'servicios'):
        raise ValueError('Elige si es de bienes o de servicios.')
    d['objetos'].pop(codigo, None)
    if objeto:
        d['objetos'][codigo] = objeto
    _escribir(cfg, d)


def poner_operador(cfg, operadores, nif_iva):
    """El NIF-IVA de un operador que el libro trae mal (operadores: con qué nombres lo trae); en blanco, vuelve a ser el del libro."""
    d, x = leer(cfg), partir(nif_iva)
    if str(nif_iva or '').strip() and not x:
        raise ValueError('Ese NIF-IVA no es de otro país de la UE o no tiene las cifras del suyo. Lleva delante las letras del país: FR40123456789.')
    for k in operadores:
        d['operadores'].pop(str(k), None)
        if x:
            d['operadores'][str(k)] = ''.join(x)
    _escribir(cfg, d)


def poner_abono(cfg, factura, periodo, declarada=''):
    """De qué período es la factura que corrige un abono ('' si es de este) y, si no se sabe, lo que se declaró entonces de ese operador."""
    d, x = leer(cfg), L.importe(str(declarada or ''))
    if periodo and not re.fullmatch(r'20\d\d/(0[1-9]|1[0-2]|[1-4]T)', str(periodo)):
        raise ValueError('Elige de qué período es la factura que corrige.')
    if str(declarada or '').strip() and (x is None or x < 0):
        raise ValueError('Escribe lo que se declaró, por ejemplo 1.815,00.')
    d['abonos'].pop(factura, None)
    if periodo:
        d['abonos'][factura] = {'periodo': periodo, 'declarada': None if x is None else int(round(x * 100))}
    _escribir(cfg, d)


def poner_contacto(cfg, telefono, nombre):
    """Con quién puede hablar la AEAT, que va en el fichero. En blanco, el del último PDF."""
    telefono, nombre = re.sub(r'\D', '', str(telefono or '')), ' '.join(str(nombre or '').split())[:40]
    telefono = telefono[2:] if len(telefono) == 11 and telefono.startswith('34') else telefono
    if (telefono or nombre) and not (re.fullmatch(r'\d{9}', telefono) and nombre):
        raise ValueError('Escribe un teléfono de nueve cifras y el nombre de la persona.')
    _escribir(cfg, dict(leer(cfg), contacto={'telefono': telefono, 'nombre': nombre} if nombre else {}))


def anadir(cfg, rutas):
    """Lee los PDF de los 349 presentados y guarda lo que dicen. De cada sociedad y período vale el último: al presentarlo, la AEAT da de baja el anterior,
    salvo que sea complementario, que se le suma. Devuelve {'leidos': [{'nif', 'periodo'}], 'mal': [{'fichero', 'motivo'}]}."""
    from controlsii import leer_pdf, presentados
    d, nombres, viejos, leidos, mal = leer(cfg), _nombres(cfg), C.nif_anteriores(cfg), [], []
    cent = lambda xs: [dict(x, **{k: int(x[k] * 100) for k in ('base', 'declarada') if k in x}) for x in xs]  # noqa: E731
    for ruta in rutas:
        fichero = os.path.basename(ruta)
        try:
            x = presentados.leer_349(ruta)
        except leer_pdf.NoSeLee as e:
            mal.append({'fichero': fichero, 'motivo': str(e)})
            continue
        except OSError:
            mal.append({'fichero': fichero, 'motivo': 'No se ha podido abrir.'})
            continue
        x['nif'] = viejos.get(x['nif'], x['nif'])
        if x['nif'] not in nombres:
            mal.append({'fichero': fichero, 'motivo': 'Es de %s, que no está entre tus sociedades.' % (x['nombre'] or x['nif'])})
            continue
        leidos.append(dict(x, fichero=fichero))
    leidos.sort(key=lambda x: x['cuando'].isoformat() if x['cuando'] else '')
    for x in leidos:
        k = '%s|%s' % (x['nif'], x['periodo'])
        hay, cuando = d['presentados'].get(k), x['cuando'].isoformat() if x['cuando'] else ''
        if hay and (hay['justificante'] == x['justificante'] or hay['cuando'] > cuando):
            continue  # ya estaba, o es uno que la AEAT ya dio de baja
        nuevo = {'justificante': x['justificante'], 'cuando': cuando, 'fichero': x['fichero'], 'telefono': x['telefono'], 'contacto': x['contacto'],
                 'veces': (hay or {}).get('veces', 0) + 1, 'operadores': cent(x['operadores']), 'rectificaciones': None if x['rectificaciones'] is None else cent(x['rectificaciones'])}
        if hay and x['complementaria']:
            nuevo['operadores'] = hay['operadores'] + nuevo['operadores']
            nuevo['rectificaciones'] = None if None in (hay['rectificaciones'], nuevo['rectificaciones']) else hay['rectificaciones'] + nuevo['rectificaciones']
        d['presentados'][k] = nuevo
    if leidos:
        _escribir(cfg, d)
    return {'leidos': [{k: x[k] for k in ('nif', 'periodo')} for x in leidos], 'mal': mal}


# ------------------------------------------------------------------ comparar con lo presentado
def comparar(filas, presentado):
    """Lo calculado contra lo presentado, operador a operador. filas: [{'op', 'clave', 'base'}]; presentado: [{'op', 'clave', 'base'}]. Apunta en cada fila
    'presentado' (lo que se declaró, o None), 'otra' (la clave con la que se declaró, si no es la suya) y 'es': 'igual', 'clave', 'importe' o 'falta'. Devuelve
    las presentadas que ahora no salen."""
    hay = defaultdict(lambda: CERO)
    for y in presentado:
        hay[y['op'], y['clave']] += y['base']
    for x in filas:
        x['presentado'], x['otra'] = hay.pop((x['op'], x['clave']), None), ''
        x['es'] = 'falta' if x['presentado'] is None else 'igual' if abs(x['presentado'] - x['base']) < CENTIMOS else 'importe'
    for x in filas:
        if x['es'] != 'falta':
            continue
        lado = next((v for v in DE_LIBRO.values() if x['clave'] in v), ())
        k = next((k for k, v in hay.items() if k[0] == x['op'] and (k[1] in lado or not x['clave']) and abs(v - x['base']) < CENTIMOS), None)
        if k:
            x.update(presentado=hay.pop(k), otra=k[1], es='clave')
    nombres = {y['op']: y for y in presentado}
    return [dict(nombres[op], clave=c, base=v) for (op, c), v in hay.items()]


# ------------------------------------------------------------------ un trimestre
class Trimestre:
    """Todo lo de un trimestre, calculado una vez."""

    def __init__(self, cfg, dir_cons, trimestre=None, hoy=None):
        from controlsii import indice
        d, self.por, self.ms, self.sii, self.cods, self.g = V._datos(cfg, dir_cons)
        self.cfg, self.dir_cons, self.hoy, self.avisos_libros = cfg, dir_cons, hoy or date.today(), d['avisos']
        self.guardado, self.nombres, self.lineas_de = leer(cfg), _nombres(cfg), {}
        self.trimestres = sorted({trimestre_de(m) for m in self.ms})
        if not self.trimestres:
            return
        self.trimestre = trimestre if trimestre in self.trimestres else self.trimestres[-1]
        self.meses = meses_de(self.trimestre)
        self.ventas_sii = indice.ventas_a_la_ue(dir_cons, meses_de(_mover(self.trimestres[0], -ATRAS - 4))[0], self.meses[-1])

    # ---- las operaciones del libro
    def lineas(self, nif, mes):
        """Las operaciones con la UE de una sociedad en un mes: una por factura y clave, con la que sale de su código («sale») y la que lleva («clave»)."""
        if (nif, mes) not in self.lineas_de:
            self.lineas_de[nif, mes] = [y for f in self.por.get((nif, mes)) or [] for y in self._de_factura(nif, f)]
        return self.lineas_de[nif, mes]

    def _de_factura(self, nif, f):
        lb, visto, suyas = f['libro'], None, OrderedDict()
        for p in f['partes']:
            x = self.cods[p['clave']]
            concepto, base, _ = V._linea(f, p, x)
            de_la_ue = concepto == 'ue' or concepto == 'ue_inv'
            if not base or not de_la_ue and concepto not in (('localizacion',) if lb == 'E' else ('isp', 'isp_inv')):
                continue
            if visto is None:
                y = self.sii.busca(f)
                visto = {'nif': y[6], 'pais': y[7], 'objeto': y[8], 'que': y[9]} if y else {}
                op = partir(f['nif'], visto.get('pais') or '') or partir(visto.get('nif'), visto.get('pais') or '')
            if not de_la_ue and not op:
                continue  # inversión del sujeto pasivo de aquí o de fuera de la UE: no tiene que ver con el 349
            objeto = self.guardado['objetos'].get(p['clave']) or visto.get('objeto') or self._propuesto(p['clave'], concepto)
            sale = FUERA if not de_la_ue else OBJETOS[lb].get(objeto, '')
            z = suyas.setdefault(sale, {'base': CERO, 'codigos': OrderedDict()})
            z['base'] += base
            z['codigos'][x['codigo']] = p['clave']
        if not suyas:
            return
        suyo = ''.join(op) if op else '?' + (f['nif'] or L.norm_txt(f['nombre']))
        bueno = self.guardado['operadores'].get(suyo)
        op, factura = partir(bueno) if bueno else op, '%s|%s|%s|%s|%.2f' % (nif, lb, f['norm'], f['nif'], f['base'])
        for sale, z in suyas.items():
            regla, una = '|'.join((nif, lb, suyo, sale)), factura + '|' + sale  # la clave de su operador vale para todas las suyas; la de una operación, solo para ella
            yield {'factura': factura, 'id': una, 'regla': regla, 'libro': lb, 'numero': f['numero'], 'fecha': f['fecha'], 'nombre': f['nombre'], 'que': visto.get('que') or '',
                   'original': suyo, 'op': ''.join(op) if op else suyo, 'pais': op[0] if op else '', 'num': op[1] if op else '', 'del_libro': f['nif'], 'sale': sale,
                   'clave': self.guardado['facturas'].get(una) or self.guardado['claves'].get(regla, sale), 'aparte': una in self.guardado['facturas'],
                   'base': V._cent(z['base']), 'codigos': list(z['codigos']), 'abono': bool(f['abono']) or z['base'] < 0}

    def corrige(self, y):
        """De qué período es la factura que corrige una operación, si es un abono y se ha dicho que es de otro: {'periodo', 'declarada'}. Va en las rectificaciones."""
        return self.guardado['abonos'].get(y['factura']) if y['abono'] and y['clave'] not in ('', FUERA) else None

    def de_la_fila(self, x, fila):
        """Las operaciones de una fila de un 349: [su libro, su operador, su clave]."""
        return [y for m in x['meses'] for y in self.lineas(x['nif'], m) if [y['libro'], y['op'], y['clave']] == list(fila) and not self.corrige(y)]

    def _en_el_sii(self, x):
        """Cuántas facturas de un código son de bienes y cuántas de servicios. El SII solo lo dice de las ventas."""
        if 'objetos' not in x:
            suyas = (self.sii.busca(f) for fs in self.por.values() for f in fs if f['id'] in x['ids']) if x['libro'] == 'E' else ()
            x['objetos'] = Counter(y[8] for y in suyas if y and y[8])
        return x['objetos']

    def _propuesto(self, clave, concepto=None):
        """Si un código es de bienes o de servicios: en las ventas, lo que son en el SII casi todas las suyas; si no se sabe, lo que diga su nombre."""
        x = self.cods[clave]
        hay = self._en_el_sii(x).most_common(1)
        return hay[0][0] if hay else objeto_por_nombre(x['codigo']) or ('bienes' if concepto == 'ue_inv' else '')

    def codigos(self):
        """Los códigos de IVA que van a la UE, para decir de cada uno si es de bienes o de servicios."""
        out = []
        for k, x in self.cods.items():
            if x['concepto'] in ('ue', 'ue_inv') or x['concepto'] == 'sii' and set(x['clases']) & {'ue', 'ue_inv'}:
                dicho = self.guardado['objetos'].get(k, '')
                out.append({'clave': k, 'codigo': x['codigo'], 'libro': x['libro'], 'facturas': len(x['ids']), 'dicho': bool(dicho),
                            'objeto': dicho or self._propuesto(k, x['concepto']), 'de_las_dos': len(self._en_el_sii(x)) > 1})  # cada una, como esté en el SII
        return sorted(out, key=lambda x: (x['libro'], -x['facturas']))

    # ---- cada declaración
    def ventas(self, nif):
        """{mes: ventas a la UE}: las de los trimestres anteriores, del SII, y las del que se ve, del libro si ya las tiene."""
        out = defaultdict(lambda: CERO, {m: V._d(v) for (n, m), v in self.ventas_sii.items() if n == nif})
        for m in self.meses:
            suyas = sum((y['base'] for y in self.lineas(nif, m) if y['clave'] in ('E', 'S')), CERO)
            out[m] = max(out[m], suyas) if m in self.ms else out[m]
        return out

    def periodos(self, nif):
        return periodos(self.ventas(nif), self.trimestre)

    def presentado(self, nif, periodo):
        return self.guardado['presentados'].get('%s|%s' % (nif, periodo))

    def _dicho(self, nif, periodo, op, clave, hasta):
        """(lo que consta declarado de un operador en un período, con lo que se haya corregido después, antes del período «hasta»; de dónde sale: 'pdf' o
        'libro'). (None, '') si no se sabe."""
        p, ms = self.presentado(nif, periodo), meses_de(periodo)
        antes = lambda k: k.startswith(nif + '|') and meses_de(k.split('|')[1])[-1] < meses_de(hasta)[0]  # noqa: E731
        despues = [(q['cuando'], y['base']) for k, q in self.guardado['presentados'].items() if antes(k) for y in q['rectificaciones'] or ()
                   if (y['periodo'], y['pais'] + y['numero'], y['clave']) == (periodo, op, clave)]
        if despues:
            return Decimal(max(despues)[1]) / 100, 'pdf'
        if p:
            return Decimal(sum(y['base'] for y in p['operadores'] if (y['pais'] + y['numero'], y['clave']) == (op, clave))) / 100, 'pdf'
        if not any(m in self.ms for m in ms):
            return None, ''
        return sum((y['base'] for m in ms for y in self.lineas(nif, m) if (y['op'], y['clave']) == (op, clave) and y['factura'] not in self.guardado['abonos']), CERO), 'libro'

    def anteriores(self, nif, periodo):
        """Los períodos que puede corregir un abono: los de los últimos trimestres, como se presentaron, y los meses de antes si es de cada mes."""
        out = [p for p, _, _ in reversed(self.periodos(nif)) if p < periodo]
        for n in range(1, ATRAS + 1):
            t = _mover(self.trimestre, -n)
            suyos = [p for p in (t, *meses_de(t)) if self.presentado(nif, p)]
            out += suyos or [p for p, _, _ in periodos(self.ventas(nif), t)]
        return out

    def declaracion(self, nif, periodo, meses, truncado=False):
        """Un 349: sus operadores, sus rectificaciones, lo que se queda fuera, los abonos y si es lo que se presentó."""
        filas, fuera, abonos, corrige = OrderedDict(), OrderedDict(), [], OrderedDict()
        for y in (y for m in meses for y in self.lineas(nif, m)):
            suyo = self.corrige(y)
            if y['abono'] and y['clave'] not in ('', FUERA):
                abonos.append(dict(y, corrige=suyo['periodo'] if suyo else ''))
            if suyo:
                z = corrige.setdefault((y['op'], y['clave'], suyo['periodo']), dict(y, base=CERO, a_mano=None, facturas=0))
                z['base'] += y['base']
                z['facturas'] += 1
                z['a_mano'] = suyo['declarada'] if suyo['declarada'] is not None else z['a_mano']
                continue
            x = (fuera if y['clave'] == FUERA else filas).setdefault((y['libro'], y['op'], y['clave']), {
                **{k: y[k] for k in ('op', 'pais', 'num', 'nombre', 'del_libro', 'libro', 'sale', 'clave')}, 'base': CERO, 'facturas': 0, 'codigos': [], 'de': []})
            x.update(nombre=y['nombre'] or x['nombre'], base=x['base'] + y['base'], facturas=x['facturas'] + 1, codigos=list(OrderedDict.fromkeys(x['codigos'] + y['codigos'])),
                     de=x['de'] + [[y['original'], y['sale']]] * ([y['original'], y['sale']] not in x['de']))
        orden = list(CLAVES)
        filas = sorted(filas.values(), key=lambda x: (orden.index(x['clave']) if x['clave'] else len(orden), -x['base']))  # las que no la tienen, al final
        rec = [self._rectificacion(nif, z, suyo, periodo) for (_, _, suyo), z in corrige.items()]
        p = self.presentado(nif, periodo)
        sobran = comparar(filas, [dict(y, op=y['pais'] + y['numero'], num=y['numero'], base=Decimal(y['base']) / 100) for y in p['operadores']]) if p else []
        van = [x for x in filas if x['base']]
        x = {'nif': nif, 'nombre': self.nombres[nif], 'periodo': periodo, 'texto_periodo': texto_periodo(periodo), 'meses': meses, 'truncado': truncado, 'filas': filas,
             'fuera': list(fuera.values()), 'abonos': abonos, 'rectificaciones': rec, 'sobran': sobran, 'total': sum((y['base'] for y in van), CERO), 'operadores': len(van),
             'total_rectificado': sum((r['base'] or CERO for r in rec), CERO),
             'ventas': sum((y['base'] for y in van if y['libro'] == 'E'), CERO), 'compras': sum((y['base'] for y in van if y['libro'] == 'R'), CERO), 'presentado': p}
        x['coincide'] = None if not p else not sobran and all(y['es'] == 'igual' or not y['base'] for y in filas) and self._mismas(rec, p['rectificaciones'])
        x['fichero'], x['motivo'] = self.fichero(x)
        return x

    def _rectificacion(self, nif, z, periodo, en):
        """Lo que se declaró de un operador en el período que se corrige y lo que tenía que ser, ya sin los abonos. en: el período en que se dice."""
        antes, origen = (Decimal(z['a_mano']) / 100, 'a_mano') if z['a_mano'] is not None else self._dicho(nif, periodo, z['op'], z['clave'], en)
        return {k: z[k] for k in ('op', 'pais', 'num', 'nombre', 'clave', 'facturas')} | {
            'periodo': periodo, 'texto_periodo': texto_periodo(periodo), 'abono': z['base'], 'declarada': antes, 'origen': origen, 'base': None if antes is None else antes + z['base'],
            'factura': z['factura']}

    @staticmethod
    def _mismas(rec, presentadas):
        ver = lambda xs, op, cent: sorted((op(x), x['clave'], x['periodo'], int(x['base'] * cent)) for x in xs if x['base'] is not None)  # noqa: E731
        return presentadas is None or ver(rec, lambda x: x['op'], 100) == ver(presentadas, lambda x: x['pais'] + x['numero'], 1)

    def declaraciones(self):
        """Las de todas las sociedades que han tenido algo con la UE o lo presentaron: las demás no tienen que presentarlo."""
        out = []
        for nif in self.nombres:
            suyos = [(p, ms, t) for p, ms, t in self.periodos(nif)]
            otros = [p for p in (self.trimestre, *self.meses) if self.presentado(nif, p)]
            if otros and {p for p, _, _ in suyos}.isdisjoint(otros):  # como se presentó, aunque ahora saliera de otra forma
                suyos = [(p, meses_de(p), False) for p in otros]
            for p, ms, truncado in suyos:
                x = self.declaracion(nif, p, ms, truncado)
                if x['filas'] or x['rectificaciones'] or x['presentado'] or x['fuera']:
                    out.append(x)
        return out

    # ---- el fichero
    def contacto(self, nif):
        """{'telefono', 'nombre'} de la persona de contacto: la que se haya escrito o la del último PDF, mejor si es de la misma sociedad."""
        if self.guardado['contacto']:
            return self.guardado['contacto']
        suyos = sorted(self.guardado['presentados'].items(), key=lambda x: (x[0].startswith(nif + '|'), x[1]['cuando']))
        p = next((p for _, p in reversed(suyos) if p.get('telefono') and p.get('contacto')), None)
        return {'telefono': p['telefono'], 'nombre': p['contacto']} if p else {}

    def contactos(self, nifs):
        """La persona de contacto de varias sociedades: la suya, si es la misma en todas; {'varias': True} si no; {} si a alguna le falta."""
        suyos = [self.contacto(n) for n in nifs]
        return {} if not suyos or not all(suyos) else suyos[0] if all(x == suyos[0] for x in suyos) else {'varias': True}

    def carpeta(self):
        raiz = (self.cfg.get('rutas') or {}).get('informes') or os.path.join(self.cfg['carpeta_datos'], C.SUB_INFORMES)
        return os.path.join(raiz, '349 de %s' % self.trimestre.replace('/', '-'))

    def ruta(self, x):
        nombre = C.para_fichero('349 %s - %s' % (x['periodo'].replace('/', '-'), x['nombre']))[:90].strip(' -.')
        return os.path.join(self.carpeta(), nombre + (' - corregido' if x['presentado'] else '') + '.349')

    def texto(self, x):
        """El fichero de una declaración. ValueError, con el motivo, si todavía no se puede hacer."""
        cita = lambda ys: ys[0]['nombre'] or ys[0]['del_libro'] if len(ys) == 1 else '%d operadores' % len(ys)  # noqa: E731
        van = [y for y in x['filas'] if y['base']]
        for mal, dice in (([y for y in van if not y['pais']], 'Falta el NIF-IVA de %s.'), ([y for y in van if not y['clave']], 'Falta decir si lo de %s son bienes o servicios.'),
                          ([y for y in van if y['pais'] == 'XI' and y['clave'] in ('S', 'I')], 'Los servicios con Irlanda del Norte no van en el 349, y hay de %s.'),
                          ([y for y in van if y['base'] < 0], 'Los abonos de %s pasan de lo del período: di de cuál es la factura que corrigen.')):
            if mal:
                raise ValueError(dice % cita(mal))
        if any(r['declarada'] is None for r in x['rectificaciones']):
            raise ValueError('Falta decir lo que se declaró en el período que corrige un abono.')
        if any(r['base'] < 0 for r in x['rectificaciones']):
            raise ValueError('Un abono pasa de lo que se declaró en el período que corrige.')
        if not van and not x['rectificaciones']:
            raise ValueError('No hay nada que declarar.')
        quien = self.contacto(x['nif'])
        if not quien:
            raise ValueError('Falta la persona de contacto.')
        p = x['periodo'][5:]
        veces = (x['presentado'] or {}).get('veces', 0) % 10
        op = lambda y: {'pais': y['pais'], 'numero': y['num'], 'nombre': y['nombre'], 'clave': y['clave'], 'base': y['base']}  # noqa: E731
        return M.fichero_349({'periodo': x['periodo'], 'nif': x['nif'], 'nombre': x['nombre'], 'telefono': quien['telefono'], 'contacto': quien['nombre'], 'truncado': x['truncado'],
                              'identificativo': '349%s%s%s%d' % (x['periodo'][2:4], '2' + p[0] if p.endswith('T') else p, re.sub(r'\D', '', x['nif'])[-5:].rjust(5, '0'), veces),
                              'operadores': [op(y) for y in van], 'rectificaciones': [dict(op(r), periodo=r['periodo'], declarada=r['declarada']) for r in x['rectificaciones']]})

    def fichero(self, x):
        """(en qué está el fichero, por qué no se puede hacer): 'presentado', 'no', 'falta', 'hecho' o 'viejo', si lo guardado ya no es lo que saldría ahora."""
        if x['coincide']:
            return 'presentado', ''
        try:
            texto = self.texto(x)
        except ValueError as e:
            return 'no', str(e)
        try:
            with open(self.ruta(x), encoding=M.CODIGO, newline='') as f:
                return 'hecho' if f.read() == texto else 'viejo', ''
        except OSError:
            return 'falta', ''

    def guardar(self, x):
        texto, ruta = self.texto(x), self.ruta(x)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        M.guardar(C.tmp_junto(ruta), texto)
        C.reemplazar(C.tmp_junto(ruta), ruta)
        return ruta

    # ---- lo que hay que mirar antes
    def sin_cuadrar(self, nif):
        """Los meses del trimestre en los que el libro de una sociedad no cuadra con el SII, o lleva códigos sin confirmar."""
        from controlsii import indice
        if not hasattr(self, 'sumas'):
            self.sumas = {m: indice.sumas_del_mes(self.dir_cons, m) for m in self.meses if m in self.ms}
        return [m for m, s in self.sumas.items() if V._una(nif, m, self.por, self.cods, s, self.g)['estado'] == 'revisar']


# ------------------------------------------------------------------ las pantallas
def _visto(p):
    """Lo que se enseña de un 349 presentado."""
    return p and {'justificante': p['justificante'], 'cuando': '/'.join(reversed(p['cuando'][:10].split('-'))) if p['cuando'] else ''}


def _en_lista(t, x):
    return dict({k: x[k] for k in ('nif', 'nombre', 'periodo', 'texto_periodo', 'truncado', 'operadores', 'ventas', 'compras', 'fichero', 'motivo', 'coincide')},
                presentado=_visto(x['presentado']), distintas=sum(y['es'] != 'igual' for y in x['filas']) + len(x['sobran']) if x['presentado'] else 0,
                claves=sum(y.get('es') == 'clave' for y in x['filas']),
                fuera=[{'nombre': y['nombre'], 'base': y['base']} for y in x['fuera'] if y['sale'] == FUERA])


def pantalla(cfg, dir_cons, trimestre=None, hoy=None):
    """Cada sociedad con lo suyo en un trimestre, qué falta para sus ficheros y si lo presentado es lo que sale."""
    from controlsii.cruce import festivos_nacionales
    t = Trimestre(cfg, dir_cons, trimestre, hoy)
    if not t.trimestres:
        return {'trimestres': []}
    xs, limite = t.declaraciones(), plazo(t.trimestre, festivos_nacionales({int(t.trimestre[:4]), int(t.trimestre[:4]) + 1}))
    con_algo = {x['nif'] for x in xs if x['filas'] or x['rectificaciones'] or x['presentado']}
    sumas = {c: {'base': CERO, 'operadores': 0} for c in (*CLAVES, 'E?', 'R?')}  # por clave y, en las dos últimas, las ventas y las compras que aún no la tienen
    for y in (y for x in xs for y in x['filas'] if y['base']):
        suma = sumas[y['clave'] or y['libro'] + '?']
        suma['base'] += y['base']
        suma['operadores'] += 1
    return {'trimestres': t.trimestres, 'trimestre': t.trimestre, 'texto': texto_periodo(t.trimestre), 'declaraciones': [_en_lista(t, x) for x in xs if x['nif'] in con_algo],
            'fuera': [_en_lista(t, x) for x in xs if x['nif'] not in con_algo], 'sin_nada': [n for k, n in t.nombres.items() if k not in con_algo], 'sumas': sumas, 'plazo': limite,
            'quedan': (limite - t.hoy).days, 'terminado': t.meses[-1] < '%04d/%02d' % (t.hoy.year, t.hoy.month), 'faltan': [_mes(m) for m in t.meses if m not in t.ms],
            'codigos': t.codigos(), 'contacto': t.contactos(sorted(con_algo)),
            'sin_cuadrar': [{'nif': n, 'nombre': t.nombres[n], 'meses': [_mes(m) for m in ms]} for n in t.nombres if n in con_algo for ms in [t.sin_cuadrar(n)] if ms]}


def _una(cfg, dir_cons, nif, periodo, hoy=None):
    """(el trimestre, la declaración) de una sociedad en un período. ValueError si ahí no hay nada."""
    if not re.fullmatch(r'20\d\d/(0[1-9]|1[0-2]|[1-4]T)', str(periodo)):
        raise ValueError('Elige la sociedad y el período.')
    t = Trimestre(cfg, dir_cons, periodo if periodo.endswith('T') else trimestre_de(periodo), hoy)
    x = next((x for x in t.declaraciones() if (x['nif'], x['periodo']) == (nif, periodo)), None) if t.trimestres else None
    if x is None:
        raise ValueError('Esa sociedad no tiene operaciones con la UE en ese período.')
    return t, x


def ficha(cfg, dir_cons, nif, periodo, hoy=None):
    """La pantalla de una sociedad: su 349 con la forma del modelo."""
    t, x = _una(cfg, dir_cons, nif, periodo, hoy)
    pais = lambda y: PAISES[y['pais']][0] if y['pais'] in PAISES else ''  # noqa: E731
    opciones = [[p, texto_periodo(p)] for p in t.anteriores(nif, periodo)] if x['abonos'] else []
    return dict(x, presentado=_visto(x['presentado']), filas=[dict(y, que=CLAVES.get(y['clave'], ''), donde=pais(y)) for y in x['filas']],
                fuera=[dict(y, donde=pais(y)) for y in x['fuera']], sobran=[dict(y, que=CLAVES.get(y['clave']) or OTRAS.get(y['clave'], ''), donde=pais(y)) for y in x['sobran']],
                contacto=t.contacto(nif), claves=CLAVES, anteriores=opciones,
                rectificadas_sin_leer=bool(x['presentado']) and x['presentado']['rectificaciones'] is None)


def facturas_de(cfg, dir_cons, nif, periodo, fila, hoy=None):
    """Las facturas de una fila de un 349 ([su libro, su operador, su clave]), con lo que se facturó según el SII, que es lo que dice si son bienes o servicios."""
    t, x = _una(cfg, dir_cons, nif, periodo, hoy)
    return [dict({k: y[k] for k in ('id', 'numero', 'fecha', 'nombre', 'que', 'base', 'clave', 'aparte')}, codigo=', '.join(y['codigos'])) for y in t.de_la_fila(x, fila)]


def poner_clave(cfg, dir_cons, nif, periodo, fila, clave, factura='', hoy=None):
    """La clave de una fila ([su libro, su operador, su clave]), cuando no es la que sale de su código; '' para volver a ella y FUERA para que no vaya. Vale para
    todos los períodos, porque lo que se le compra o se le vende a uno suele ser siempre lo mismo. Con «factura» (el 'id' de una de facturas_de), solo la de esa."""
    t, x = _una(cfg, dir_cons, nif, periodo, hoy)
    suyas = [y for y in t.de_la_fila(x, fila) if factura in ('', y['id'])]
    if not suyas or clave not in ('', FUERA, *DE_LIBRO[fila[0]]):
        raise ValueError('Elige la clave de ese operador.')
    d, sola = t.guardado, lambda y: bool(factura) or y['aparte']  # las que ya llevan la suya cambian solas
    for y in sorted(suyas, key=sola):  # al final, para compararlas con la de su operador: si queda igual, vuelven a seguirla
        donde, k, sin_decir = ('facturas', y['id'], d['claves'].get(y['regla'], y['sale'])) if sola(y) else ('claves', y['regla'], y['sale'])
        d[donde].pop(k, None)
        if clave not in ('', sin_decir):
            d[donde][k] = clave
    _escribir(cfg, d)


def generar(cfg, dir_cons, trimestre, hoy=None):
    """Escribe el fichero de cada 349 del trimestre que falta por presentar. Devuelve {'carpeta', 'hechos': cuántos, 'mal': [{'nombre', 'motivo'}]}."""
    t = Trimestre(cfg, dir_cons, trimestre, hoy)
    if not t.trimestres or t.trimestre != trimestre:
        raise ValueError('En tus libros ya no hay nada de ese trimestre.')
    hechos, mal = 0, []
    for x in t.declaraciones():
        if x['presentado'] or not x['filas'] and not x['rectificaciones']:
            continue
        try:
            t.guardar(x)
            hechos += 1
        except ValueError as e:
            mal.append({'nombre': x['nombre'], 'motivo': str(e)})
            if os.path.isfile(t.ruta(x)):
                os.remove(t.ruta(x))  # el que hubiera ya no vale
    if not hechos:
        raise ValueError(mal[0]['motivo'] if mal else 'Todos los 349 de este trimestre están ya presentados.')
    return {'carpeta': t.carpeta(), 'hechos': hechos, 'mal': mal}


def generar_uno(cfg, dir_cons, nif, periodo, hoy=None):
    """Escribe el fichero de una sociedad: el suyo o, si ya se presentó y no coincide, el que lo sustituye entero. Devuelve {'carpeta'}."""
    t, x = _una(cfg, dir_cons, nif, periodo, hoy)
    t.guardar(x)
    return {'carpeta': t.carpeta()}


def escribir_excel(cfg, dir_cons, trimestre, hoy=None):
    """Los operadores de todas las sociedades en un trimestre y sus facturas, en «3. Informes». Devuelve la ruta."""
    from openpyxl import Workbook
    from controlsii import informe as INF
    t = Trimestre(cfg, dir_cons, trimestre, hoy)
    xs = [x for x in t.declaraciones() if x['filas'] or x['fuera'] or x['rectificaciones']] if t.trimestres else []
    if not xs:
        raise ValueError('En ese trimestre no hay operaciones con la UE.')
    wb = Workbook()
    wb.remove(wb.active)
    dice = lambda y: CLAVES.get(y['clave']) or ('No va en el 349' if y['clave'] == FUERA else 'Por decir')  # noqa: E731
    ops = [[x['nombre'], x['periodo'][5:], y['nombre'], y['pais'], y['num'] or y['del_libro'], y['clave'].replace(FUERA, ''), dice(y), float(y['base']),
            None if y.get('presentado') is None else float(y['presentado']), y.get('otra', '')] for x in xs for y in x['filas'] + x['fuera']]
    cols = [('Sociedad', 34, None), ('Período', 9, None), ('Operador', 38, None), ('País', 7, None), ('NIF comunitario', 18, None), ('Clave', 7, None), ('Qué es', 22, None),
            ('Base imponible', 16, INF.FMT_EUR), ('Presentado', 16, INF.FMT_EUR), ('Con la clave', 12, None)]
    INF._hoja(wb, 'Operadores', [c[0] for c in cols], ops, [c[1] for c in cols], {j: c[2] for j, c in enumerate(cols) if c[2]}, nota='Modelo 349 del %s' % texto_periodo(t.trimestre),
              unidades='Importes en euros, sin IVA', rotulo='Operaciones con otros países de la UE')
    num = lambda v: None if v is None else float(v)  # noqa: E731
    rec = [[x['nombre'], x['periodo'][5:], y['nombre'], y['pais'], y['num'], y['clave'], y['periodo'].replace('/', '-'), num(y['declarada']), num(y['base'])]
           for x in xs for y in x['rectificaciones']]
    cols = [('Sociedad', 34, None), ('Período', 9, None), ('Operador', 38, None), ('País', 7, None), ('NIF comunitario', 18, None), ('Clave', 7, None), ('Corrige', 10, None),
            ('Declarado entonces', 18, INF.FMT_EUR), ('Base rectificada', 16, INF.FMT_EUR)]
    if rec:
        INF._hoja(wb, 'Rectificaciones', [c[0] for c in cols], rec, [c[1] for c in cols], {j: c[2] for j, c in enumerate(cols) if c[2]},
                  nota='Lo que se declaró en otro período y lo que tenía que ser', unidades='Importes en euros, sin IVA', rotulo='Rectificaciones de otros períodos')
    fs = [[x['nombre'], y['numero'], y['fecha'], y['nombre'], y['op'].lstrip('?'), y['clave'].replace(FUERA, ''), y['que'], ', '.join(y['codigos']), float(y['base']),
           (t.corrige(y) or {'periodo': ''})['periodo'].replace('/', '-')] for x in xs for m in x['meses'] for y in t.lineas(x['nif'], m)]
    cols = [('Sociedad', 34, None), ('Factura', 20, None), ('Fecha', 12, INF.FMT_FECHA), ('Operador', 38, None), ('NIF-IVA', 18, None), ('Clave', 7, None),
            ('Descripción en el SII', 40, None), ('Código de IVA', 28, None), ('Base imponible', 16, INF.FMT_EUR), ('Corrige', 10, None)]
    INF._hoja(wb, 'Facturas', [c[0] for c in cols], fs, [c[1] for c in cols], {j: c[2] for j, c in enumerate(cols) if c[2]}, nota='De qué facturas sale cada importe',
              unidades='Importes en euros, sin IVA', rotulo='Facturas con otros países de la UE')
    return INF.guardar_libro(wb, os.path.join(t.carpeta(), 'Operaciones del 349 de %s.xlsx' % t.trimestre.replace('/', '-')))
