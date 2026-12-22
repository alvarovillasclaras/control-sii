"""Estadísticas según el SII: IVA por mes, plazos de envío, clientes y proveedores, y estado y cuadre.

Todo sale del consolidado, es decir, de lo que la AEAT tiene registrado, no de la contabilidad. Cada factura cuenta en
su periodo de liquidación del SII (ejercicio y mes) y las anuladas no suman importes ni cuentan en los plazos.
"""
import os
from bisect import bisect_right
from collections import Counter, OrderedDict, defaultdict
from datetime import date, timedelta
from heapq import heappush, heapreplace

from controlsii import cruce  # noqa: F401  (pone a mano los módulos del motor)
from controlsii import extraer as X
from controlsii.nif import normalizar as nif_norm
from sii_comun import PLAZO, limite_sii, plazo_sii, plazo_vencido  # la regla del plazo, la misma del Excel de cada sociedad
from sii_consolidado import quien_expide

# sanción por llevar el SII con retraso (art. 200.3 de la Ley General Tributaria): un 0,5 % del importe de cada factura,
# con un mínimo de 300 € y un máximo de 6.000 € por trimestre. Orientativa: sin reducciones.
SANCION_PCT, SANCION_MIN, SANCION_MAX = 0.005, 300.0, 6000.0
MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
ESTADOS = OrderedDict([('correcta', 'Correctas'), ('aceptadaconerrores', 'Aceptadas con errores'), ('anulada', 'Anuladas')])
TRAS_EL_15 = 'después del día 15 del mes siguiente'  # aunque no hayan pasado los días hábiles, tampoco llega a tiempo
CUADRES = ['Contrastada', 'Parcialmente contrastada', 'No contrastada', 'En proceso de contraste', 'No contrastable']

def _num(v):
    try:
        return float(v) if v not in ('', None) else 0.0
    except ValueError:
        return 0.0


def _lector(dir_cons, libro, cab, ix):
    """Función que lee una fila del CSV de un libro del consolidado con lo que necesitan las estadísticas, o None si está
    a medias."""
    tercero = quien_expide(dir_cons)

    def leer(f):
        if len(f) < len(cab):
            return None
        g = lambda k: f[ix[k]].strip() if k in ix else ''  # noqa: E731
        mes, ej = X._mes(g('Periodo')), g('Ejercicio')
        estado = g('Estado').lower().replace(' ', '')
        r = {'nif_soc': g('NIF_Titular'), 'sociedad': g('Sociedad'),
             'periodo': date(int(ej), mes, 1) if mes and ej.isdigit() else None,
             'expedicion': X._fecha_iso(g('Fecha_Expedicion')), 'presentacion': X._fecha_iso(g('Fecha_Presentacion')),
             'num': g('Num_Factura'), 'nif': nif_norm(g('Contraparte_ID')), 'nombre': g('Contraparte_Nombre'),
             'base': _num(g('Base_Total')), 'total': _num(g('Total_Factura')), 'recargo': _num(g('Cuota_Recargo')),
             'estado': estado, 'anulada': estado.startswith('anulad'), 'cuadre': g('Estado_Cuadre'),
             'tipo': g('Tipo_Factura')}
        if libro == 'emitidas':
            r['cuota'] = _num(g('Cuota_Repercutida'))
            r['tercero'] = tercero(g('Emitida_Por_Tercero'), g('NIF_Titular'), ej, g('Periodo'), g('Num_Factura'),
                                   g('Contraparte_ID'))
        else:
            r['cuota'], r['isp'] = _num(g('Cuota_Soportada')), _num(g('Cuota_ISP'))
            deducible = g('Cuota_Deducible')
            r['deducible'] = _num(deducible) if deducible != '' else r['cuota'] + r['isp']
            r['registro'] = X._fecha_iso(g('Fecha_Registro_Contable'))
        return r
    return leer


def facturas(dir_cons, libro):
    """Las facturas de un libro del consolidado con lo que necesitan las estadísticas, leídas del CSV entero. La
    ventana las saca del índice local (indice.filas_estadisticas, con los mismos campos) solo del periodo que se pide;
    esta lectura sirve de referencia en las pruebas. libro: 'emitidas' o 'recibidas'."""
    cab, ix, filas = X._leer(os.path.join(dir_cons, X.FICHEROS[libro][0]))
    return [r for r in map(_lector(dir_cons, libro, cab, ix), filas) if r and r['periodo']]


def meses(desde, hasta):
    """El primer día de cada mes de desde a hasta."""
    out, d = [], date(desde.year, desde.month, 1)
    while d <= hasta:
        out.append(d)
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return out


def _txt(m):
    """'aaaa/mm' de un mes en texto (aaaa-mm-dd)."""
    return '%s/%s' % (m[:4], m[5:7])


def _dia(s):
    """'dd/mm/aaaa' de una fecha en texto (aaaa-mm-dd); '' si no hay."""
    return '%s/%s/%s' % (s[8:10], s[5:7], s[:4]) if s else ''


def _iso(d):
    return d.isoformat() if d else None


def _laborables(d):
    """Días de lunes a viernes desde el 1 de enero del año 1 (que fue lunes) hasta d, incluido."""
    o = d.toordinal()
    return 5 * (o // 7) + min(o % 7, 5)


def habiles(a, b, festivos):
    """Días hábiles después de a hasta b (incluido), sin sábados, domingos ni festivos (como sii_comun.dias_habiles).
    festivos: lista ordenada de los festivos que caen entre semana. Se calcula sin recorrer los días: contarlos uno a
    uno, factura a factura, era lo que más tardaba de las estadísticas con muchas facturas."""
    if b <= a:
        return 0
    return _laborables(b) - _laborables(a) - (bisect_right(festivos, b) - bisect_right(festivos, a))


class _Plazos:
    """Mide el plazo de cada factura con lo que hace falta de cada fecha calculado una sola vez (las fechas, en texto
    aaaa-mm-dd, que es como llegan del índice)."""

    def __init__(self, festivos):
        self.festivos = sorted({f for f in festivos if f.weekday() < 5})  # un sábado o un domingo ya no cuenta de por sí
        self.fechas = {}   # 'aaaa-mm-dd' -> los días hábiles acumulados hasta ese día
        self.limites = {}  # periodo 'aaaa-mm-01' -> el último día para enviar lo de ese mes, 'aaaa-mm-dd'

    def _fecha(self, s):
        v = self.fechas.get(s)
        if v is None:
            d = date.fromisoformat(s)
            v = self.fechas[s] = _laborables(d) - bisect_right(self.festivos, d)
        return v

    def _limite(self, periodo):
        v = self.limites.get(periodo)
        if v is None:
            p = date.fromisoformat(periodo)
            v = self.limites[periodo] = limite_sii(p.year, p.month, self.festivos).isoformat()
        return v

    def retraso(self, libro, periodo, inicio, presentacion, tipo='', tercero=False, deducible=0.0):
        """Ver retraso(). inicio: la fecha de expedición (emitidas) o la del registro contable (recibidas)."""
        emitida = libro == 'emitidas'
        if not presentacion or (emitida and not inicio):
            return None
        n, desde = None, 'desde la expedición' if emitida else 'desde el registro contable'
        if inicio:
            n = self._fecha(presentacion) - self._fecha(inicio) if presentacion > inicio else 0
        antes_del_16 = not periodo or presentacion <= self._limite(periodo)
        if antes_del_16 and (n is None or n < PLAZO):
            return False, n, desde  # lo normal: en plazo sea la factura que sea
        plazo, tope = plazo_sii(emitida, int(inicio[:4]) if inicio else None, tipo, tercero, deducible)
        if n is not None and n >= plazo and plazo_vencido(n, plazo, date.fromisoformat(presentacion), self.festivos):
            return True, n, desde if n > plazo else desde + '; se envió después, en un día no hábil'
        if tope and not antes_del_16:
            return True, n, TRAS_EL_15
        return False, n, desde

    def por_que(self, libro, periodo, inicio, presentacion, tipo='', tercero=False, deducible=0.0):
        """Por qué llegó tarde al SII, en una frase, o '' si llegó en plazo o no se sabe. Con lo mismo que retraso()."""
        x = self.retraso(libro, periodo, inicio, presentacion, tipo, tercero, deducible)
        if not x or not x[0]:
            return ''
        if x[2] == TRAS_EL_15:
            return 'Después del día 15 del mes siguiente a su periodo (%s)' % periodo[:7].replace('-', '/')
        emitida = libro == 'emitidas'
        plazo = plazo_sii(emitida, int(inicio[:4]), tipo, tercero, deducible)[0]
        desde = 'la expedición' if emitida else 'el registro contable (%s/%s/%s)' % (inicio[8:], inicio[5:7], inicio[:4])
        if x[1] > plazo:
            return '%d días hábiles desde %s; tenía %d' % (x[1], desde, plazo)
        return 'Pasados sus %d días hábiles desde %s, en un día no hábil' % (plazo, desde)


def _del_plazo(libro, r):
    """Lo que hace falta para medir el plazo (los argumentos de _Plazos.retraso) de una factura como las de facturas()."""
    inicio = r.get('expedicion' if libro == 'emitidas' else 'registro')
    return (libro, _iso(r.get('periodo')), _iso(inicio), _iso(r['presentacion']), r.get('tipo', ''), r.get('tercero', False),
            r.get('deducible', 0.0))


def retraso(libro, r, festivos):
    """(fuera de plazo, días hábiles hasta su registro en el SII, motivo) o None si falta la fecha de presentación. El
    plazo es el de sii_comun.plazo_sii. r: una factura como las de facturas()."""
    return _Plazos(festivos).retraso(*_del_plazo(libro, r))


def festivos_sii():
    """Las fiestas nacionales de todos los años del SII, que empezó en 2017, y las que haya añadido el usuario. Todas las
    pantallas cuentan con las mismas: si no, una factura de un año enviada en otro podría ir tarde en una y en otra no."""
    return cruce.festivos_nacionales(range(2017, date.today().year + 2))


def por_que_tarde():
    """El _Plazos.por_que de siempre, para quien no recorre las facturas con calcular_filas (el índice)."""
    return _Plazos(festivos_sii()).por_que


def tarde(dir_cons, libro, cab, ix):
    """Función que dice por qué llegó tarde al SII la factura de una fila del CSV de ese libro, o '' si llegó en plazo o
    está anulada. La usa el Excel de «Datos descargados»; la pantalla lo saca del índice, con la misma cuenta."""
    leer, por_que = _lector(dir_cons, libro, cab, ix), por_que_tarde()

    def de_la_fila(f):
        r = leer(f)
        return por_que(*_del_plazo(libro, r)) if r and not r['anulada'] else ''
    return de_la_fila


# Cada factura, para calcular_filas: una tupla con estos campos, en este orden, y las fechas en texto aaaa-mm-dd (o None)
CAMPOS = ('nif_soc', 'sociedad', 'periodo', 'expedicion', 'presentacion', 'registro', 'num', 'nif', 'nombre', 'base',
          'cuota', 'total', 'recargo', 'isp', 'deducible', 'estado', 'anulada', 'cuadre', 'tipo', 'tercero')


def tupla(libro, r):
    """Una factura de facturas() como la espera calcular_filas. En las emitidas, el registro contable, la ISP y lo
    deducible van vacíos (no cuentan), igual que los da indice.filas_estadisticas."""
    if libro == 'emitidas':
        return (r['nif_soc'], r['sociedad'], _iso(r['periodo']), _iso(r['expedicion']), _iso(r['presentacion']), None,
                r['num'], r['nif'], r['nombre'], r['base'], r['cuota'], r['total'], r['recargo'], 0.0, 0.0,
                r['estado'], r['anulada'], r['cuadre'], r['tipo'], r['tercero'])
    return (r['nif_soc'], r['sociedad'], _iso(r['periodo']), _iso(r['expedicion']), _iso(r['presentacion']),
            _iso(r['registro']), r['num'], r['nif'], r['nombre'], r['base'], r['cuota'], r['total'], r['recargo'],
            r['isp'], r['deducible'], r['estado'], r['anulada'], r['cuadre'], r['tipo'], False)


def calcular(emitidas, recibidas, desde, hasta, nif=None, sociedades=None, festivos=(), top=10):
    """Las cuatro estadísticas de las facturas cuyo periodo del SII va de desde a hasta (de una sociedad o de todas).
    emitidas, recibidas: facturas como las de facturas(). sociedades: {NIF: nombre} de las configuradas (para
    nombrarlas y marcar las del grupo)."""
    return calcular_filas((tupla('emitidas', r) for r in emitidas), (tupla('recibidas', r) for r in recibidas),
                          desde, hasta, nif, sociedades, festivos, top)


def calcular_filas(emitidas, recibidas, desde, hasta, nif=None, sociedades=None, festivos=(), top=10):
    """Lo mismo que calcular, con cada factura como una tupla de CAMPOS (ver tupla), recorriéndolas una sola vez y sin
    guardarlas: así se pueden ir leyendo del índice (indice.filas_estadisticas) aunque sean millones. Primero se
    recorren todas las emitidas y luego las recibidas."""
    c = _Calculo(desde, hasta, nif, sociedades or {}, festivos, top)
    c.libro('emitidas', emitidas)
    c.libro('recibidas', recibidas)
    return c.resultado()


def _vacio():
    return {'repercutido': 0.0, 'recargo': 0.0, 'autoliquidado': 0.0, 'deducible': 0.0}


def _cifras(d):
    dev = d['repercutido'] + d['recargo'] + d['autoliquidado']
    return {k: round(v, 2) for k, v in dict(d, devengado=dev, resultado=dev - d['deducible']).items()}


class _Calculo:
    """Las cuentas de calcular_filas, factura a factura. Suma en el mismo orden que si estuvieran todas en una lista
    (emitidas y luego recibidas, cada libro en el orden del consolidado) y desempata igual, así que el resultado es
    exactamente el mismo que el de recorrer esas listas una vez por estadística."""

    def __init__(self, desde, hasta, nif, sociedades, festivos, top):
        self.d0, self.h0, self.nif, self.sociedades, self.top = desde.isoformat(), hasta.isoformat(), nif, sociedades, top
        self.plazos = _Plazos(festivos)
        # IVA según el SII: por mes y por sociedad (en el orden en que aparece cada una)
        self.iva_mes = OrderedDict((m.isoformat(), _vacio()) for m in meses(desde, hasta))
        self.iva_soc = defaultdict(_vacio)
        self.nombres = {}  # NIF de la sociedad -> su nombre en la última factura no anulada
        # plazos de envío
        self.plazo_mes = defaultdict(lambda: {'emitidas': [0, 0], 'recibidas': [0, 0]})
        self.plazo_soc = defaultdict(lambda: [0, 0])     # facturas con fecha y fuera de plazo, de los dos libros
        self.trimestres = defaultdict(lambda: [0, 0.0])  # (NIF, año, trimestre) -> fuera de plazo: facturas e importe
        self.peores, self.tarde = [], 0  # las «top» que más tarde llegaron (montículo) y cuántas van fuera de plazo
        self.libros, self.ranking, self.estados, self.cuadre, self.facturas = {}, {}, {}, {}, {}

    def libro(self, libro, filas):
        emitidas = libro == 'emitidas'
        d0, h0, nif, top = self.d0, self.h0, self.nif, self.top
        iva_mes, iva_soc, nombres = self.iva_mes, self.iva_soc, self.nombres
        plazo_mes, plazo_soc, trimestres, peores = self.plazo_mes, self.plazo_soc, self.trimestres, self.peores
        retraso_de = self.plazos.retraso
        cuenta = OrderedDict((k, [0, 0.0]) for k in ESTADOS)  # por estado en la AEAT: facturas e importe
        claves = {}  # el estado tal como viene -> su clave en ESTADOS, u 'otras'
        cuadre, bases, grupos = Counter(), [], {}
        n = validas = sin = fuera = 0
        importe = 0.0
        for (nif_soc, soc, per, fexp, pres, reg, num, nif_c, nombre, base, cuota, total, recargo, isp, ded, estado,
             anulada, estado_cuadre, tipo, tercero) in filas:
            if per < d0 or per > h0 or (nif and nif_soc != nif):
                continue
            n += 1
            k = claves.get(estado)
            if k is None:
                e = estado.lower().replace(' ', '')
                k = claves[estado] = e if e in ESTADOS else 'otras'
            c = cuenta.get(k)
            if c is None:
                c = cuenta[k] = [0, 0.0]
            c[0] += 1
            c[1] += total
            if anulada:  # las anuladas no suman importes ni cuentan en los plazos
                continue
            validas += 1
            dm, ds = iva_mes.get(per), iva_soc[nif_soc]
            if emitidas:
                if dm is not None:
                    dm['repercutido'] += cuota
                    dm['recargo'] += recargo
                ds['repercutido'] += cuota
                ds['recargo'] += recargo
            else:
                if dm is not None:
                    dm['autoliquidado'] += isp
                    dm['deducible'] += ded
                ds['autoliquidado'] += isp
                ds['deducible'] += ded
            nombres[nif_soc] = soc
            x = retraso_de(libro, per, fexp if emitidas else reg, pres, tipo, tercero, ded)
            if x is None:
                sin += 1
            else:
                mes, s = plazo_mes[per][libro], plazo_soc[nif_soc]
                mes[0] += 1
                s[0] += 1
                if x[0]:
                    fuera += 1
                    mes[1] += 1
                    s[1] += 1
                    importe += total
                    t = trimestres[(nif_soc, int(per[:4]), (int(per[5:7]) - 1) // 3 + 1)]
                    t[0] += 1
                    t[1] += abs(total)
                    self.tarde += 1
                    if top > 0:
                        # las que más días tardaron y, a igualdad, las de más importe; luego, las primeras
                        clave = (x[1] or 0, abs(total), -self.tarde)
                        if len(peores) < top or clave > peores[0][0]:
                            dato = (clave, (libro, nif_soc, soc, num, nombre, fexp if emitidas else reg, pres, x[1],
                                            x[2], total))
                            if len(peores) < top:
                                heappush(peores, dato)
                            else:
                                heapreplace(peores, dato)
            bases.append(base)
            g = grupos.get(nif_c or nombre)
            if g is None:
                g = grupos[nif_c or nombre] = [0.0, 0, Counter()]
            g[0] += base
            g[1] += 1
            g[2][nombre] += 1
            cuadre[estado_cuadre or 'Sin dato'] += 1
        con_fecha = validas - sin
        self.facturas[libro] = n
        self.estados[libro] = [{'estado': ESTADOS.get(k, 'Otros estados'), 'clave': k, 'facturas': c[0],
                                'importe': round(c[1], 2)} for k, c in cuenta.items() if c[0] or k in ESTADOS]
        self.libros[libro] = {'facturas': validas, 'sin_fecha': sin, 'fuera': fuera, 'en_plazo': con_fecha - fuera,
                              'pct_en_plazo': round((con_fecha - fuera) * 100.0 / con_fecha, 1) if con_fecha else None,
                              'importe_fuera': round(importe, 2)}
        self.ranking[libro] = self._ranking(sum(bases), grupos)
        orden = CUADRES + sorted(k for k in cuadre if k not in CUADRES)
        self.cuadre[libro] = [{'cuadre': k, 'facturas': cuadre[k],
                               'pct': round(cuadre[k] * 100.0 / validas, 1) if validas else None}
                              for k in orden if cuadre[k] or k in CUADRES[:3]]

    def resultado(self):
        return {'iva': self._iva(), 'plazos': self._plazos(),
                'contrapartes': {'clientes': self.ranking['emitidas'], 'proveedores': self.ranking['recibidas']},
                'estado': {'emitidas': self.estados['emitidas'], 'recibidas': self.estados['recibidas'],
                           'cuadre': {'emitidas': self.cuadre['emitidas'], 'recibidas': self.cuadre['recibidas']}},
                'facturas': {'emitidas': self.facturas['emitidas'], 'recibidas': self.facturas['recibidas']}}

    # ------------------------------------------------------------------ IVA según el SII
    def _iva(self):
        """Por mes: repercutido, recargo, autoliquidado (inversión del sujeto pasivo e intracomunitarias), devengado,
        deducible y resultado (devengado − deducible), como en el 303 o el 322, pero según lo registrado en el SII."""
        filas = [dict(periodo=_txt(m), **_cifras(d)) for m, d in self.iva_mes.items()]
        total = _cifras({k: sum(d[k] for d in self.iva_mes.values()) for k in _vacio()})
        socs = [dict(nif=n, nombre=self.sociedades.get(n) or self.nombres.get(n, n), **_cifras(d))
                for n, d in self.iva_soc.items()]
        socs.sort(key=lambda s: s['nombre'])
        return {'meses': filas, 'total': total, 'sociedades': [] if self.nif else socs, 'grafico': _grafico(filas)}

    # ------------------------------------------------------------------ plazos de envío
    def _plazos(self):
        sociedades, nombres = self.sociedades, self.nombres
        # posible sanción, por sociedad y trimestre (del periodo de las facturas)
        sancion = []
        for (nif, y, t), (n, imp) in self.trimestres.items():
            sancion.append({'nif': nif, 'sociedad': sociedades.get(nif) or nombres.get(nif, nif),
                            'trimestre': '%d %dT' % (y, t), 'facturas': n, 'importe': round(imp, 2),
                            'sancion': round(min(max(imp * SANCION_PCT, SANCION_MIN), SANCION_MAX), 2)})
        sancion.sort(key=lambda s: (-s['sancion'], s['trimestre'], s['sociedad']))
        por_sociedad = {}
        for x in sorted(sancion, key=lambda x: x['trimestre']):
            g = por_sociedad.setdefault(x['nif'], {'nif': x['nif'], 'sociedad': x['sociedad'], 'trimestres': [],
                                                   'facturas': 0, 'importe': 0.0, 'sancion': 0.0})
            g['trimestres'].append(x['trimestre'])
            g['facturas'] += x['facturas']
            g['importe'] = round(g['importe'] + x['importe'], 2)
            g['sancion'] = round(g['sancion'] + x['sancion'], 2)
        peores = [{'libro': 'Emitida' if libro == 'emitidas' else 'Recibida', 'sociedad': sociedades.get(nif) or soc,
                   'num': num, 'nombre': nombre, 'fecha': _dia(fecha), 'presentacion': _dia(pres), 'dias': dias,
                   'motivo': motivo, 'total': total}
                  for _, (libro, nif, soc, num, nombre, fecha, pres, dias, motivo, total) in sorted(self.peores,
                                                                                                  reverse=True)]
        socs = [{'nif': n, 'nombre': sociedades.get(n) or nombres.get(n, n), 'facturas': t, 'fuera': f,
                 'pct_en_plazo': round((t - f) * 100.0 / t, 1) if t else None} for n, (t, f) in self.plazo_soc.items()]
        socs.sort(key=lambda x: (x['pct_en_plazo'] if x['pct_en_plazo'] is not None else 101, x['nombre']))
        return {'emitidas': self.libros['emitidas'], 'recibidas': self.libros['recibidas'], 'sociedades': socs,
                'meses': [dict(periodo=_txt(m), **v) for m, v in sorted(self.plazo_mes.items())],
                'sancion': {'total': round(sum(s['sancion'] for s in sancion), 2), 'trimestres': sancion,
                            'sociedades': sorted(por_sociedad.values(), key=lambda g: (-g['sancion'], g['sociedad']))},
                'peores': peores, 'plazo': PLAZO}

    # ------------------------------------------------------------------ clientes y proveedores
    def _ranking(self, total, grupos):
        """Los que más facturan (o te facturan) por base imponible, con su peso en el total del libro."""
        filas = []
        for clave, (base, n, nombres) in sorted(grupos.items(), key=lambda kv: -kv[1][0])[:self.top]:
            nombre = nombres.most_common(1)[0][0]
            filas.append({'nif': clave if clave != nombre else '', 'nombre': nombre or clave, 'facturas': n,
                          'base': round(base, 2), 'pct': round(base * 100.0 / total, 1) if total > 0 else None,
                          'grupo': clave in self.sociedades})
        return {'total': round(total, 2), 'contrapartes': len(grupos), 'filas': filas}


def _grafico(filas):
    """Puntos del gráfico: por mes (hasta 24), por trimestre (hasta 6 años) o por año."""
    if len(filas) <= 24:
        varios = len({f['periodo'][:4] for f in filas}) > 1
        return {'unidad': 'mes', 'puntos': [dict(_suma([f]), etiqueta=MESES[int(f['periodo'][5:]) - 1] + (
            ' ' + f['periodo'][2:4] if varios else ''), periodo=f['periodo']) for f in filas]}
    unidad = 'trimestre' if len(filas) <= 72 else 'año'
    grupos = OrderedDict()
    for f in filas:
        y, m = int(f['periodo'][:4]), int(f['periodo'][5:])
        clave = '%dT %02d' % ((m - 1) // 3 + 1, y % 100) if unidad == 'trimestre' else str(y)
        grupos.setdefault(clave, []).append(f)
    return {'unidad': unidad, 'puntos': [dict(_suma(fs), etiqueta=k, periodo=fs[0]['periodo'] + '–' + fs[-1]['periodo'])
                                         for k, fs in grupos.items()]}


def _suma(fs):
    return {k: round(sum(f[k] for f in fs), 2) for k in ('devengado', 'deducible', 'resultado')}
