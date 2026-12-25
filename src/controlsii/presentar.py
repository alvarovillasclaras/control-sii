"""Los ficheros del 322 y del 353 de un grupo de IVA para la web de la AEAT, y si lo presentado es lo que se había calculado.

El orden es el que pide la AEAT:

1. **Un fichero del 322** por sociedad, con las casillas de iva.py y el diseño de modelos.py. La persona lo importa en la web, lo revisa y lo
   presenta. Aquí no se envía nada.
2. **Los PDF** que da la AEAT al presentarlos (presentados.py). De ahí salen el justificante de cada 322, que pide el 353, y lo que se declaró en
   cada casilla, que se compara con lo calculado. Solo se leen: ni se mueven ni se copian. Si uno no se puede leer, su justificante se escribe a mano.
3. **El fichero del 353**, con el resultado (la casilla 68) y el justificante de cada 322.

**Si después cambia algo**, la complementaria del 322 o del 353: lleva todas las casillas bien, el justificante de la que corrige y, si el resultado sube,
lo que ya se declaró. Para bajarlo no vale: eso se pide a la AEAT como una rectificación (art. 122.2 de la Ley General Tributaria).

El 303 de las sociedades que no están en el grupo lo prepara presentar303.py, que usa de aquí lo común: leer los PDF, comparar lo presentado con lo
calculado y escribir los ficheros (Presentar).

Se guarda en iva.json: en «presentados», lo que dice cada PDF, y en «presentacion», lo que piden los ficheros y el libro no dice (el número del grupo,
la participación de cada dependiente, su actividad, la cuenta de las devoluciones y las cuotas a compensar), si se escribe a mano. Si no, sale de los
últimos PDF, menos la cuenta, que no se lee de ellos.
"""
import os
import re
from collections import OrderedDict
from datetime import date
from decimal import Decimal

from controlsii import config as C
from controlsii import equipo as E
from controlsii import iva as V
from controlsii import libros as L
from controlsii import modelos as M

CARPETA = 'Ficheros para la AEAT'
CENTIMOS = Decimal(1)  # por debajo de esto es redondeo: nadie presenta una complementaria por unos céntimos
ACTIVIDADES = OrderedDict([  # los códigos de actividad de la página de diciembre
    ('A03', 'Empresarial'), ('A01', 'Arrendamiento de inmuebles'), ('A02', 'Ganadería independiente'), ('A04', 'Profesional, artística o deportiva'),
    ('A05', 'Otra actividad profesional'), ('B01', 'Agrícola'), ('B02', 'Ganadera dependiente'), ('B03', 'Forestal'), ('B04', 'Mejillón en batea'),
    ('B05', 'Pesquera'), ('C', 'Todavía sin iniciar')])
# casilla del año, en la página de diciembre: las de cada mes que suma. En el 303, las ventas al 0 % van con las exentas
DEL_ANIO = {'322': {80: (150, 165, 12, 153, 15, 18, 25), 93: (71,), 94: (72,), 84: (120,), 125: (122,), 126: (123,), 127: (124,)},
            '303': {80: (165, 1, 153, 4, 7, 14), 93: (59,), 94: (60, 150), 84: (120,), 125: (122,), 126: (123,), 127: (124,)}}
RESTAN = (79, 99)  # del volumen de operaciones
RESULTADO = {'322': 68, '303': 69}  # con lo que ya se declaró, si se corrige una anterior: lo que de verdad sale del mes
_LOS_DOS = V._los_dos({
    **V.NOMBRES['322'], **V.ANUALES, 21: 'Compras a la UE, base', 22: 'Compras a la UE, cuota devengada', 23: 'Compras con inversión del sujeto pasivo, base',
    24: 'Compras con inversión del sujeto pasivo, cuota devengada', 36: 'Modificación del recargo de equivalencia, base', 37: 'Modificación del recargo de equivalencia, cuota',
    38: 'Total devengado', 51: 'Importaciones de bienes de inversión, base', 52: 'Importaciones de bienes de inversión, cuota',
    55: 'Bienes de inversión de la UE, base', 56: 'Bienes de inversión de la UE, cuota deducible', 62: 'Total deducible', 63: 'Devengado menos deducible',
    65: 'Atribuible al Estado', 68: 'Resultado', 74: 'Compras con criterio de caja, base', 75: 'Compras con criterio de caja, cuota',
    84: 'No sujetas por reglas de localización, en el año', 88: 'Volumen de operaciones del año',
    123: 'No sujetas, en ventanilla única', 124: 'Sujetas, en ventanilla única', 125: 'Con inversión del sujeto pasivo, en el año',
    126: 'No sujetas, en ventanilla única, en el año', 127: 'Sujetas, en ventanilla única, en el año'})
TEXTOS = {'322': _LOS_DOS['322'], '303': {
    **_LOS_DOS['303'], 46: 'Devengado menos deducible', 64: 'Suma de resultados', 110: 'Cuotas a compensar de meses anteriores',
    78: 'Cuotas a compensar, aplicadas en el mes', 87: 'Cuotas a compensar, para los meses siguientes', 108: 'Otros ajustes, por discrepancia de criterio',
    62: 'Ventas con criterio de caja, base', 63: 'Ventas con criterio de caja, cuota'}}
SUMAS = {'322': (38, 62, 63, 65, 68, 88), '303': (27, 45, 46, 64, 66, 69, 78, 87, 88)}  # salen de otras: si cambian, es por una de las demás
# siempre 100 %, lo ya declarado y lo que falta: las últimas cambian al corregir una anterior
NO_CUENTAN = {'322': (64, 69, 70), '303': (65, 70, 71, 72, 73, 109, 111)}
# las filas con el tipo escrito al lado: (base, tipo, cuota). En cuál va cada tipo no importa
_VENTAS, _RECARGO = 'Ventas al %s %%', 'Recargo de equivalencia al %s %%'
_POR_TIPO = {'322': ((_VENTAS, ((150, 151, 152), (165, 166, 167), (12, 13, 14), (153, 154, 155), (15, 16, 17), (18, 19, 20))),
                     (_RECARGO, ((156, 157, 158), (168, 169, 170), (27, 28, 29), (30, 31, 32), (33, 34, 35)))),
             '303': ((_VENTAS, ((150, 151, 152), (165, 166, 167), (1, 2, 3), (153, 154, 155), (4, 5, 6), (7, 8, 9))),
                     (_RECARGO, ((156, 157, 158), (168, 169, 170), (16, 17, 18), (19, 20, 21), (22, 23, 24))))}
CERO = Decimal(0)
NO_BAJA = 'Una complementaria no vale para bajar el resultado: eso se pide a la AEAT como una rectificación.'


def _clave(modelo, nif, mes):
    return '|'.join((modelo, nif, mes))


def _nombres(cfg):
    return {s['nif']: s['nombre'] for s in cfg.get('sociedades') or []}


def _grupo(cfg, g):
    """Las sociedades del grupo, la dominante la primera. ValueError si no hay grupo o si alguna ya no está en Control SII: el 353 saldría sin ella."""
    x, nombres = g['grupo'] or {}, _nombres(cfg)
    if not x.get('sociedades'):
        raise ValueError('El 322 y el 353 son de los grupos de IVA. Tus sociedades presentan el 303.')
    fuera = [n for n in x['sociedades'] if n not in nombres]
    if fuera:
        raise ValueError('En el grupo de IVA está %s, que ya no está entre tus sociedades. Repásalo en «Cambiar el grupo».' % fuera[0])
    return [x['dominante']] + [n for n in x['sociedades'] if n != x['dominante']]


# ------------------------------------------------------------------ lo que piden los ficheros y el libro no dice
def datos_del_grupo(g):
    """{'numero', 'redeme', 'cuenta', 'participacion': {nif: %}, 'actividad': {nif: [código, epígrafe]}}: lo que se haya escrito a mano y, si no, lo que
    dicen los últimos PDF."""
    out = {'numero': '', 'redeme': False, 'participacion': {}, 'actividad': {}}
    for k, p in sorted(g['presentados'].items(), key=lambda x: x[1].get('cuando') or ''):
        if p.get('numero'):
            out.update(numero=p['numero'], redeme=p['redeme'])
        if p.get('actividad'):
            out['actividad'][k.split('|')[1]] = p['actividad']
        out['participacion'].update({e['nif']: e['participacion'] for e in p.get('entidades') or () if e.get('participacion')})
    x = g['presentacion']
    for k in ('participacion', 'actividad'):
        out[k].update(x.get(k) or {})
    return dict(out, numero=x.get('numero') or out['numero'], redeme=x['redeme'] if 'redeme' in x else out['redeme'], cuenta=x.get('cuenta') or '')


def poner_datos(cfg, datos):
    """Guarda lo que se escribe a mano (datos_del_grupo), sin lo que ya dicen los PDF: si mañana cambia, cambiará solo."""
    d = V.guardado(cfg)
    sociedades, nombres, ya = _grupo(cfg, d), _nombres(cfg), datos_del_grupo(dict(d, presentacion={}))
    numero = re.sub(r'\s', '', str(datos.get('numero') or '')).upper()
    if not M.GRUPO.fullmatch(numero):
        raise ValueError('El número del grupo es el que os dio la AEAT, por ejemplo IVA0123/26.')
    participacion, actividad = {}, {}
    for nif in sociedades[1:]:
        x = L.importe(str((datos.get('participacion') or {}).get(nif) or '100'))
        if x is None or not 0 < x <= 100:
            raise ValueError('La participación en %s es un porcentaje: 100 o 75,50.' % nombres[nif])
        participacion[nif] = x
    for nif in sociedades:
        x = la_actividad(nombres[nif], (datos.get('actividad') or {}).get(nif))
        if x:
            actividad[nif] = x
    nuevo = {'numero': numero, 'redeme': bool(datos.get('redeme')), 'cuenta': la_cuenta('del grupo', datos.get('cuenta')),
             'participacion': {n: v for n, v in participacion.items() if v != ya['participacion'].get(n, 100)},
             'actividad': {n: v for n, v in actividad.items() if v != ya['actividad'].get(n)}}
    d['presentacion'] = dict({k: v for k, v in d['presentacion'].items() if k in ('meses', '303')}, **{k: v for k, v in nuevo.items() if v != ya[k] and v != {}})
    V._escribir(cfg, d)


def la_actividad(nombre, escrita):
    """[código, epígrafe del IAE] de una sociedad, tal como va en el fichero de diciembre; [] si no se ha escrito nada."""
    codigo, iae = (list(escrita or ()) + ['', ''])[:2]
    iae = re.sub(r'[\s.]', '', str(iae or ''))
    if not codigo and not iae:
        return []
    if codigo not in ACTIVIDADES or not re.fullmatch(r'\d{0,4}', iae):
        raise ValueError('Elige la actividad de %s y escribe su epígrafe del IAE, de cuatro cifras como mucho.' % nombre)
    return [codigo, iae]


def la_cuenta(de_quien, escrita):
    """La cuenta en la que la AEAT devuelve el dinero, tal como va en el fichero: ES y 22 cifras. '' si no se ha escrito."""
    s = re.sub(r'[\s.-]', '', str(escrita or '')).upper()
    s = s[4:] if s.startswith('IBAN') else s
    if re.fullmatch('(?!ES)[A-Z]{2}[0-9]{2}[A-Z0-9]+', s):
        raise ValueError('La cuenta %s tiene que ser española, de las que empiezan por ES. Con una de otro país, el modelo se rellena en la web de la AEAT.' % de_quien)
    if s and (not re.fullmatch('ES[0-9]{22}', s) or int(s[4:] + '1428' + s[2:4]) % 97 != 1):  # sus dígitos de control: la E vale 14 y la S, 28
        raise ValueError('La cuenta %s no está bien escrita: es ES y 22 cifras. Repásala.' % de_quien)
    return s


def escritas(pendientes, mes):
    """Las cuotas a compensar escritas a mano, en céntimos; None si se han dejado en blanco. ValueError si no se entienden o si el mes no vale."""
    escrito = str(pendientes if pendientes is not None else '').strip()
    x = L.importe(escrito) if escrito else None
    if not re.fullmatch(r'20\d\d/(0[1-9]|1[0-2])', str(mes)) or escrito and (x is None or x < 0):
        raise ValueError('Escribe las cuotas a compensar en positivo, por ejemplo 1.815,40. Si no quedaba ninguna, 0.')
    return None if x is None else int(round(x * 100))


def poner_mes(cfg, mes, pendientes, devolver=False):
    """Lo que necesita el 353 de un mes y no está en ningún sitio: las cuotas a compensar de meses anteriores ('' para tomarlas del 353 anterior) y si
    se pide la devolución."""
    x, d = escritas(pendientes, mes), V.guardado(cfg)
    meses = dict(d['presentacion'].get('meses') or {})
    meses[mes] = {'pendientes': x, 'devolver': bool(devolver)}
    d['presentacion'] = dict(d['presentacion'], meses=meses)
    V._escribir(cfg, d)


# ------------------------------------------------------------------ lo presentado
def anadir(cfg, rutas):
    """Lee los PDF de la AEAT y guarda lo que dicen. De cada sociedad y mes vale el último presentado. Devuelve {'leidos': [{'modelo', 'nif', 'mes'}],
    'mal': [{'fichero', 'motivo'}]}."""
    from controlsii import leer_pdf, presentados
    d, nombres, viejos = V.guardado(cfg), _nombres(cfg), C.nif_anteriores(cfg)
    leidos, mal = [], []
    for ruta in rutas:
        fichero = os.path.basename(ruta)
        try:
            x = presentados.leer(ruta)
        except leer_pdf.NoSeLee as e:
            mal.append({'fichero': fichero, 'motivo': str(e)})
            continue
        except OSError:
            mal.append({'fichero': fichero, 'motivo': 'No se ha podido abrir.'})
            continue
        x['nif'] = viejos.get(x['nif'], x['nif'])
        x['entidades'] = [dict(e, nif=viejos.get(e['nif'], e['nif'])) for e in x['entidades']]
        if x['nif'] not in nombres:
            mal.append({'fichero': fichero, 'motivo': 'Es de %s, que no está entre tus sociedades.' % (x['nombre'] or x['nif'])})
            continue
        leidos.append(dict(x, fichero=fichero))
    leidos.sort(key=lambda x: x['cuando'].isoformat() if x['cuando'] else '')
    for x in leidos:
        k = _clave(x['modelo'], x['nif'], x['mes'])
        d['presentados'][k] = _el_ultimo(d['presentados'].get(k), {
            'justificante': x['justificante'], 'cuando': x['cuando'].isoformat() if x['cuando'] else '', 'anterior': x['anterior'], 'fichero': x['fichero'],
            'casillas': {str(n): int(v * 100) for n, v in x['casillas'].items()}, 'numero': x['grupo'] if x['modelo'] == '322' else '', 'redeme': x['redeme'],
            'actividad': list(x['actividad']) if x['actividad'][0] else [],
            'entidades': [{'nif': e['nif'], 'resultado': int(e['resultado'] * 100), 'justificante': e['justificante'],
                           'participacion': float(e['participacion'] or 0)} for e in x['entidades']]})
    if leidos:
        V._escribir(cfg, d)
    return {'leidos': [{k: x[k] for k in ('modelo', 'nif', 'mes')} for x in leidos], 'mal': mal}


def _el_ultimo(hay, nuevo):
    """De dos presentaciones de lo mismo, la última, con los justificantes de las demás: el 353 lleva los que había cuando se presentó."""
    if not hay:
        return dict(nuevo, otros=[nuevo['anterior']] if nuevo['anterior'] else [])
    ultimo, otro = (hay, nuevo) if not hay.get('a_mano') and hay['cuando'] > nuevo['cuando'] else (nuevo, hay)
    otros = {*(hay.get('otros') or ()), otro['justificante'], otro.get('anterior'), ultimo.get('anterior')} - {ultimo['justificante'], '', None}
    return dict(ultimo, otros=sorted(otros))


def poner_justificante(cfg, nif, mes, numero):
    """El justificante de un 322 o de un 303 escrito a mano, para cuando no se puede leer su PDF. Vacío, lo quita."""
    d = V.guardado(cfg)
    modelo = V.modelo_de(d, nif)
    numero, k = re.sub(r'\s', '', str(numero or '')), _clave(modelo, nif, mes)
    if nif not in _nombres(cfg) or not re.fullmatch(r'20\d\d/(0[1-9]|1[0-2])', str(mes)):
        raise ValueError('Elige la sociedad y el mes.')
    if numero and not re.fullmatch(modelo + r'\d{10}', numero):
        raise ValueError('El justificante de un %s tiene 13 cifras y empieza por %s.' % (modelo, modelo))
    if numero:
        d['presentados'][k] = {'justificante': numero, 'a_mano': True, 'cuando': '', 'usuario': E.quien()['usuario'], 'puesto': date.today().isoformat()}
    else:
        d['presentados'].pop(k, None)
    V._escribir(cfg, d)


def _casillas(p):
    """{casilla: importe} de un modelo presentado, o None si no lo hay o su justificante se escribió a mano."""
    return None if not p or p.get('a_mano') else {int(n): Decimal(v) / 100 for n, v in p['casillas'].items()}


def _por_lo_que_son(c, modelo):
    """{(orden, texto, casilla o None): importe} de las casillas de un 322 o de un 303. Las filas que llevan el tipo escrito al lado, por su tipo."""
    c, out = {n: v for n, v in c.items() if v and n not in NO_CUENTAN[modelo]}, {}
    for i, (texto, filas) in enumerate(_POR_TIPO[modelo]):
        for b, t, q in filas:
            base, tipo, cuota = (c.pop(n, CERO) for n in (b, t, q))
            for j, (parte, v) in enumerate((('base', base), ('cuota', cuota))):
                if v:
                    k = ((0, i, -tipo, j), '%s, %s' % (texto % V._numero(tipo), parte), None)
                    out[k] = out.get(k, CERO) + v
    out.update({((1, n), TEXTOS[modelo].get(n, 'Casilla %d' % n), n): v for n, v in c.items()})
    return out


def comparar(calculadas, declaradas, modelo='322'):
    """Lo presentado contra lo calculado: {'diferencia' (del resultado: positiva si se declaró de más), 'centimos' (¿es todo redondeo?), 'casillas':
    [{'texto', 'casilla', 'calculado', 'presentado'}]}. Las que son la suma de otras, solo si no hay ninguna más distinta."""
    a, b, r = _por_lo_que_son(calculadas, modelo), _por_lo_que_son(declaradas, modelo), RESULTADO[modelo]
    xs = [(k, a.get(k, CERO), b.get(k, CERO)) for k in sorted({*a, *b}, key=lambda k: (k[0], k[1])) if a.get(k, CERO) != b.get(k, CERO)]
    xs = [x for x in xs if x[0][2] not in SUMAS[modelo]] or xs
    return {'diferencia': declaradas.get(r, CERO) - calculadas.get(r, CERO), 'centimos': bool(xs) and all(abs(x - y) < CENTIMOS for _, x, y in xs),
            'casillas': [{'texto': k[1], 'casilla': k[2], 'calculado': x, 'presentado': y} for k, x, y in xs]}


# ------------------------------------------------------------------ un mes
class Presentar:
    """Todo lo que hace falta para presentar un mes, calculado una vez: lo común del 322 y del 303."""
    MODELO, CORRIGE = '322', 'complementaria'  # el de cada sociedad, y cómo se llama la que corrige a otra
    NADA = (64,)  # las casillas que llevan algo aunque no haya habido actividad

    def __init__(self, cfg, dir_cons, mes=None, hoy=None):
        from controlsii import indice
        _, self.por, self.meses, self.sii, self.cods, self.g = V._datos(cfg, dir_cons)
        self.cfg, self.hoy, self.nifs, self.nombres = cfg, hoy or date.today(), self.suyas(cfg, self.g), _nombres(cfg)
        self.mes = mes if mes in self.meses else V.mes_propuesto(self.meses, self.hoy)
        self.hechos, self.diciembre = self.g['presentados'], self.mes.endswith('/12')
        sumas = indice.sumas_del_mes(dir_cons, self.mes)
        self.x = {n: V._una(n, self.mes, self.por, self.cods, sumas, self.g) for n in self.nifs}

    def casillas(self, nif):
        return {k: v for k, v in self.x[nif]['casillas'].items() if k not in V.ANUALES}

    def presentan(self):
        """Las sociedades que tienen que presentar el mes."""
        return self.nifs

    def presentado(self, nif, modelo=None, mes=None):
        return self.hechos.get(_clave(modelo or self.MODELO, nif, mes or self.mes))

    def anual(self, nif):
        """El volumen de operaciones del año, que va en diciembre: las casillas de cada mes, sumadas, y lo que se ajuste a mano."""
        out = {n: CERO for n in (*DEL_ANIO[self.MODELO], *V.ANUALES)}
        for m in ('%s/%02d' % (self.mes[:4], k) for k in range(1, 13)):
            c = V.del_mes(nif, m, self.por, self.cods, self.g)['casillas']
            for n, suyas in DEL_ANIO[self.MODELO].items():
                out[n] += sum(c.get(k, CERO) for k in suyas)
            for n in V.ANUALES:
                out[n] += c.get(n, CERO)
        out[88] = sum(-v if n in RESTAN else v for n, v in out.items())
        return out

    def con_el_anio(self, nif):
        """Sus casillas y, en diciembre, las del año: lo que se compara con lo presentado."""
        return {**self.casillas(nif), **(self.anual(nif) if self.diciembre else {})}

    def comparada(self, nif):
        """Lo presentado de una sociedad contra lo calculado (comparar), o None si no se ha leído su PDF."""
        dec = _casillas(self.presentado(nif))
        return None if dec is None else comparar(self.con_el_anio(nif), dec, self.MODELO)

    def lo_demas(self, nif, c, actividad):
        """(sin actividad, los datos del año o None) para el fichero de una sociedad. ValueError si falta algo."""
        x, anual = self.x[nif], None
        vacia = not x['facturas'] and not any(v for n, v in c.items() if n not in self.NADA)
        if vacia and any(y['sii']['facturas'] for y in x['comprobacion'].values()):  # falta su libro: no es que no tenga actividad
            raise ValueError('En tu libro no hay ninguna factura suya de este mes, y en el SII sí.')
        if self.diciembre:
            codigo, iae = actividad or ('', '')
            if not codigo or codigo.startswith('A') and not iae:
                raise ValueError('En diciembre hacen falta su actividad y su epígrafe del IAE.')
            anual = {'actividad': codigo, 'iae': iae, 'casillas': self.anual(nif)}
        return vacia, anual

    # ---- los ficheros
    def carpeta(self):
        raiz = (self.cfg.get('rutas') or {}).get('informes') or os.path.join(self.cfg['carpeta_datos'], C.SUB_INFORMES)
        return os.path.join(raiz, 'IVA de %s' % self.mes.replace('/', '-'), CARPETA)

    def ruta(self, modelo, nif, comp=False):
        nombre = C.para_fichero('%s %s - %s' % (modelo, self.mes.replace('/', '-'), self.nombres[nif]))[:90].strip(' -.')
        return os.path.join(self.carpeta(), nombre + (' - ' + self.CORRIGE if comp else '') + '.' + modelo)

    def fichero(self, modelo, nif, comp=False):
        """(en qué está su fichero, o el de la que lo corrige, y por qué no se puede hacer): 'presentado', 'no', 'falta', 'hecho' o 'viejo', si lo que hay en
        la carpeta ya no es lo que saldría ahora."""
        if self.presentado(nif, modelo) and not comp:
            return 'presentado', ''
        try:
            texto = self.texto(modelo, nif, comp)
        except ValueError as e:
            return 'no', str(e)
        try:
            with open(self.ruta(modelo, nif, comp), encoding=M.CODIGO, newline='') as f:
                return 'hecho' if f.read() == texto else 'viejo', ''
        except OSError:
            return 'falta', ''

    def guardar(self, modelo, nif, comp=False):
        texto, ruta = self.texto(modelo, nif, comp), self.ruta(modelo, nif, comp)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        M.guardar(C.tmp_junto(ruta), texto)
        C.reemplazar(C.tmp_junto(ruta), ruta)
        return ruta

    def fila(self, nif):
        """Una sociedad en la pantalla: su resultado, en qué está su fichero, qué se presentó y, si no es lo mismo, en qué está la que lo corrige."""
        c, x, (fichero, motivo) = self.casillas(nif), self.comparada(nif), self.fichero(self.MODELO, nif)
        return {'nif': nif, 'nombre': self.nombres[nif], 'resultado': c.get(RESULTADO[self.MODELO], CERO), 'revisar': self.x[nif]['estado'] == 'revisar', 'fichero': fichero,
                'motivo': motivo, 'presentado': _visto(self.presentado(nif)), 'comparacion': x,
                'complementaria': _comp(self, self.MODELO, nif) if x and x['casillas'] and not x['centimos'] else None}

    def sin_libro(self):
        """En diciembre, los meses del año de los que no hay nada en los libros: el volumen de operaciones no estará entero."""
        return [V.texto_mes(x) for x in ('%s/%02d' % (self.mes[:4], k) for k in range(1, 13)) if x not in self.meses] if self.diciembre else []

    def generar(self):
        """Escribe el fichero de cada sociedad que no se ha presentado. Si uno no se puede hacer, tampoco se deja el que hubiera, que ya no vale. Devuelve
        {'carpeta', 'hechos': cuántos, 'por_revisar': [las que no cuadran con el SII], 'mal': [{'nombre', 'motivo'}]}."""
        hechos, revisar, mal = 0, [], []
        for n in self.presentan():
            if self.presentado(n):
                continue
            try:
                self.guardar(self.MODELO, n)
            except ValueError as e:
                mal.append({'nombre': self.nombres[n], 'motivo': str(e)})
                if os.path.isfile(self.ruta(self.MODELO, n)):
                    os.remove(self.ruta(self.MODELO, n))
                continue
            hechos += 1
            if self.x[n]['estado'] == 'revisar':
                revisar.append(self.nombres[n])
        if not hechos:
            raise ValueError(mal[0]['motivo'] if mal else 'Todos los %s de este mes están ya presentados.' % self.MODELO)
        return {'carpeta': self.carpeta(), 'hechos': hechos, 'por_revisar': revisar, 'mal': mal}


class Mes(Presentar):
    """El mes de un grupo de IVA: el 322 de cada sociedad y el 353."""
    suyas = staticmethod(_grupo)

    def __init__(self, cfg, dir_cons, mes=None, hoy=None):
        super().__init__(cfg, dir_cons, mes, hoy)
        self.datos, self.suyo = datos_del_grupo(self.g), (self.g['presentacion'].get('meses') or {}).get(self.mes) or {}

    def texto_322(self, nif, comp=False):
        """El fichero de una sociedad, o el de su complementaria. ValueError si no se puede hacer, con el motivo."""
        if not self.datos['numero']:
            raise ValueError('Falta el número del grupo.')
        c, anterior = self._corregida(nif, self.casillas(nif)) if comp else (self.casillas(nif), '')
        vacia, anual = self.lo_demas(nif, c, self.datos['actividad'].get(nif))
        return M.fichero_322({'mes': self.mes, 'nif': nif, 'nombre': self.nombres[nif], 'grupo': self.datos['numero'], 'dominante': self.nifs[0], 'redeme': self.datos['redeme'],
                              'casillas': c, 'anual': anual, 'sin_actividad': vacia, 'anterior': anterior})

    def _corregida(self, nif, c):
        """(casillas, justificante de la que corrige) de la complementaria de un 322. La [69] lleva lo que ya se declaró solo si el resultado sube: lo dicen
        las instrucciones de la AEAT. Si no cambia, va en blanco: solo se corrigen casillas informativas."""
        p = self.presentado(nif)
        dec = _casillas(p)
        if dec is None:
            raise ValueError('Para una complementaria hace falta el PDF de lo que se presentó.')
        antes, ahora = dec.get(68, CERO), c.get(68, CERO)
        if antes - ahora >= CENTIMOS:
            raise ValueError(NO_BAJA)
        return ({**c, 69: antes, 70: ahora - antes - c.get(112, CERO)} if ahora > antes else c), p['justificante']

    # ---- el 353
    def pendientes(self):
        """(cuotas a compensar de meses anteriores, de dónde salen): las escritas a mano, las que quedaban en el 353 del mes anterior o, si este ya está
        presentado, las que puso."""
        antes = V._mes_antes(self.mes)
        if self.suyo.get('pendientes') is not None:
            return Decimal(self.suyo['pendientes']) / 100, 'a_mano'
        c = _casillas(self.presentado(self.nifs[0], '353', antes))
        if c is not None:
            quedan = c.get(9, CERO) + c.get(6, CERO)
            return quedan, ('Del 353 de %s' if quedan else 'El 353 de %s no dejó ninguna') % V.texto_mes(antes)
        c = _casillas(self.presentado(self.nifs[0], '353')) or {}
        return c.get(2, CERO), 'Las que lleva el 353 presentado' if c.get(2) else ''

    def liquidar(self, del_libro=False, anterior=CERO):
        """(entidades, casillas, tipo) del 353. De cada sociedad vale lo que dice su 322 presentado; si no se ha leído, o con del_libro, lo calculado.
        anterior: lo que ya se ingresó, en una complementaria."""
        entidades = []
        for n in self.nifs:
            p = self.presentado(n)
            c = None if del_libro else _casillas(p)
            c = self.casillas(n) if c is None else c
            entidades.append({'nif': n, 'resultado': c.get(68, CERO), 'justificante': p['justificante'] if p else '', 'carburantes': c.get(112, CERO),
                              'participacion': None if n == self.nifs[0] else Decimal(str(self.datos['participacion'].get(n, 100)))})
        c, tipo = M.liquidar_353([x['resultado'] for x in entidades], self.pendientes()[0], sum(x['carburantes'] for x in entidades), anterior, self.devolver())
        return entidades, c, tipo

    def declarado(self):
        """Lo que dicen los 353 presentados de este mes: si el último es una complementaria, con lo que ya se había ingresado. None si no se han leído."""
        dec = _casillas(self.presentado(self.nifs[0], '353'))
        return None if dec is None else dec.get(4, CERO) + dec.get(5, CERO)

    def falta(self):
        """Lo que sale ahora con los libros, menos lo que dicen los 353 presentados."""
        return self.liquidar(del_libro=True)[1][5] - self.declarado()

    def _ya_ingresado(self):
        """La [04] de la complementaria de un 353: lo que se declaró, pero solo si se ingresó (lo dicen las instrucciones de la AEAT). ValueError si no toca
        o no se puede."""
        p, antes = self.presentado(self.nifs[0], '353'), self.declarado()
        if antes is None:
            raise ValueError('Para una complementaria hace falta el PDF de lo que se presentó.')
        if self.falta() <= -CENTIMOS:
            raise ValueError(NO_BAJA)
        if _casillas(p).get(7):  # depende de si ya se ha cobrado, y eso no está en ningún sitio
            raise ValueError('En el 353 presentado se pidió la devolución. Su complementaria se rellena en la web de la AEAT.')
        mal = [self.nombres[n] for n in self.nifs if not self._bien(n)]
        if mal:
            raise ValueError('Primero hay que corregir el 322 de %s y añadir su PDF: su justificante va en el 353.' % _cuales(mal))
        return max(antes, CERO)

    def _bien(self, nif):
        """¿El 322 presentado de una sociedad da el resultado que sale ahora con su libro?"""
        dec = _casillas(self.presentado(nif))
        return dec is None or abs(dec.get(68, CERO) - self.casillas(nif).get(68, CERO)) < CENTIMOS

    def puede_devolver(self):
        return self.datos['redeme'] or self.diciembre

    def devolver(self):
        return self.puede_devolver() and bool(self.suyo.get('devolver'))

    def texto_353(self, comp=False):
        """El fichero del 353, o el de su complementaria. ValueError si no se puede hacer, con el motivo."""
        if not self.datos['numero']:
            raise ValueError('Falta el número del grupo.')
        entidades, c, tipo = self.liquidar(anterior=self._ya_ingresado() if comp else CERO)
        sin = [self.nombres[x['nif']] for x in entidades if not x['justificante']]
        if sin:
            raise ValueError('Falta el justificante del 322 de %s.' % (sin[0] if len(sin) == 1 else '%d sociedades' % len(sin)))
        return M.fichero_353({'mes': self.mes, 'nif': self.nifs[0], 'nombre': self.nombres[self.nifs[0]], 'grupo': self.datos['numero'], 'redeme': self.datos['redeme'], 'tipo': tipo,
                              'casillas': c, 'entidades': entidades, 'anterior': self.presentado(self.nifs[0], '353')['justificante'] if comp else '', 'cuenta': self.datos['cuenta']})

    def repaso_353(self, calculadas):
        """Lo que no coincide entre el 353 presentado y los 322 de cada sociedad: ([texto], el de lo que solo cambia en céntimos). (None, '') si no se ha
        leído el 353."""
        p = self.presentado(self.nifs[0], '353')
        dec = _casillas(p)
        if dec is None:
            return None, ''
        out, suyos, de_otro_mes, sueltos, centimos = [], {x['nif']: x for x in p['entidades']}, OrderedDict(), [], []
        meses = {j: k.split('|')[2] for k, x in self.hechos.items() if k.startswith('322|') for j in (x['justificante'], *(x.get('otros') or ()))}
        for n in self.nifs:
            suya, su322 = suyos.pop(n, None), self.presentado(n)
            if suya is None:
                out.append('%s no está en el 353.' % self.nombres[n])
                continue
            c = _casillas(su322)
            dice, sale = Decimal(suya['resultado']) / 100, self.casillas(n).get(68, CERO)
            if c is not None and 0 < abs(dice - c.get(68, CERO)) < CENTIMOS:
                centimos.append(self.nombres[n])
            elif c is not None and dice != c.get(68, CERO):  # y cuál de los dos está bien, si el libro lo dice
                bueno = ' Con tu libro sale lo del 353: lo que hay que corregir es el 322.' if abs(dice - sale) < CENTIMOS else (
                    ' Con tu libro sale lo de su 322.' if self._bien(n) else '')
                out.append('%s: el 353 lleva %s y su 322 dice %s.%s' % (self.nombres[n], V._eur(dice), V._eur(c.get(68, CERO)), bueno))
            mes = meses.get(suya['justificante'])
            if mes and mes != self.mes:
                de_otro_mes.setdefault(mes, []).append(self.nombres[n])
            elif not mes and su322:
                sueltos.append(self.nombres[n])
        out += ['El justificante de %s es el de su 322 de %s.' % (_cuales(xs), V.texto_mes(m)) for m, xs in de_otro_mes.items()]
        out += ['El justificante de %s no es el de su 322.' % _cuales(sueltos)] if sueltos else []
        out += ['%s está en el 353, pero no en tu grupo.' % self.nombres.get(n, n) for n in suyos]
        if self.pendientes()[1] and dec.get(2, CERO) != calculadas[2]:
            out.append('Las cuotas a compensar de meses anteriores son %s en el 353 y tendrían que ser %s.' % (V._eur(dec.get(2, CERO)), V._eur(calculadas[2])))
        return out, 'El resultado de %s cambia en céntimos de un modelo a otro.' % _cuales(centimos) if centimos else ''

    def texto(self, modelo, nif, comp=False):
        return self.texto_322(nif, comp) if modelo == '322' else self.texto_353(comp)


def _cuales(xs):
    return xs[0] if len(xs) == 1 else '%d sociedades' % len(xs)


# ------------------------------------------------------------------ la pantalla
def _visto(p):
    """Lo que se enseña de un modelo presentado."""
    if not p:
        return None
    cuando = p.get('cuando') or ''
    return {'justificante': p['justificante'], 'cuando': '/'.join(reversed(cuando[:10].split('-'))) if cuando else '', 'a_mano': bool(p.get('a_mano')),
            'complementaria': bool(p.get('anterior'))}


def pantalla(cfg, dir_cons, mes=None, hoy=None):
    """Qué falta para cada fichero, qué se ha presentado y si es lo que se había calculado."""
    m = Mes(cfg, dir_cons, mes, hoy)
    filas = [dict(m.fila(n), dominante=n == m.nifs[0]) for n in m.nifs]
    entidades, c, tipo = m.liquidar()
    p, (pendientes, origen), (fichero, motivo) = m.presentado(m.nifs[0], '353'), m.pendientes(), m.fichero('353', m.nifs[0])
    falta, (repaso, centimos) = None if m.declarado() is None else m.falta(), m.repaso_353(c)
    return {'meses': m.meses, 'mes': m.mes, 'texto_mes': V.texto_mes(m.mes), 'mes_antes': V.texto_mes(V._mes_antes(m.mes)), 'diciembre': m.diciembre, 'sociedades': filas,
            'sin_libro': m.sin_libro(), 'datos': m.datos, 'actividades': [[k, t] for k, t in ACTIVIDADES.items()],
            'agregado': {'casillas': {str(k): v for k, v in c.items()}, 'tipo': tipo, 'fichero': fichero, 'motivo': motivo, 'faltan': sum(not x['justificante'] for x in entidades),
                         'pendientes': pendientes, 'origen': origen, 'devolver': m.devolver(), 'puede_devolver': m.puede_devolver(), 'presentado': _visto(p),
                         'declarado': m.declarado(), 'repaso': repaso, 'centimos': centimos, 'falta': falta,
                         'complementaria': _comp(m, '353', m.nifs[0]) if falta is not None and abs(falta) >= CENTIMOS else None}}


def _comp(m, modelo, nif):
    """En qué está la complementaria de un modelo presentado: {'fichero', 'motivo'}."""
    return dict(zip(('fichero', 'motivo'), m.fichero(modelo, nif, comp=True)))


def el_mes(cfg, dir_cons, mes, hoy, clase=Mes):
    """Para escribir un fichero, el mes que se pide y ningún otro: la pantalla, si no está en los libros, enseña el último."""
    m = clase(cfg, dir_cons, mes, hoy)
    if m.mes != mes:
        raise ValueError('En tus libros ya no hay nada de ese mes.')
    return m


def generar_322(cfg, dir_cons, mes, hoy=None):
    """Escribe el fichero del 322 de cada sociedad que no se ha presentado (Presentar.generar)."""
    return el_mes(cfg, dir_cons, mes, hoy).generar()


def generar_353(cfg, dir_cons, mes, hoy=None):
    """Escribe el fichero del 353. Devuelve {'carpeta'}."""
    m = el_mes(cfg, dir_cons, mes, hoy)
    if m.presentado(m.nifs[0], '353'):
        raise ValueError('El 353 de este mes ya está presentado.')
    m.guardar('353', m.nifs[0])
    return {'carpeta': m.carpeta()}


def generar_complementaria(cfg, dir_cons, modelo, nif, mes, hoy=None):
    """Escribe el fichero de la complementaria del 322 de una sociedad o del 353 del grupo. Devuelve {'carpeta'}."""
    m = el_mes(cfg, dir_cons, mes, hoy)
    if modelo not in ('322', '353') or modelo == '322' and nif not in m.nifs:
        raise ValueError('Elige la sociedad y el mes.')
    m.guardar(modelo, nif if modelo == '322' else m.nifs[0], comp=True)
    return {'carpeta': m.carpeta()}
