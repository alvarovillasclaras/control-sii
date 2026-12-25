"""El 303 de las sociedades que no están en un grupo de IVA: su fichero para la web de la AEAT, las cuotas que quedan por compensar de un mes a otro y si
lo presentado es lo que se había calculado. Lo común con el 322 está en presentar.py.

1. **Un fichero del 303** por sociedad, con las casillas de iva.py y el diseño de modelos.py. La persona lo importa en la web, lo revisa y lo presenta.
2. **Los PDF** que da la AEAT al presentarlos: de ellos salen lo que se declaró en cada casilla, las cuotas que quedan por compensar, que van en el 303
   del mes siguiente, y los datos que pide el fichero.

**Si después cambia algo**, una rectificativa: la del 303 vale para subir el resultado y para bajarlo (art. 74 bis del Reglamento del IVA). Lleva todas
las casillas bien, el justificante de la que corrige y lo que ya se declaró a ingresar.

Solo se hacen los mensuales. Quien lleva el SII porque quiere, sin estar obligado, sigue presentando el 303 cada trimestre.

Se guarda en iva.json, en «presentacion», «303»: de cada sociedad, si está en el registro de devolución mensual, la cuenta de las devoluciones y su
actividad, y de cada mes, las cuotas a compensar y si pide la devolución. Es lo que se escribe a mano: si no, sale de su último PDF, menos la cuenta.
"""
from decimal import Decimal

from controlsii import config as C
from controlsii import iva as V
from controlsii import modelos as M
from controlsii import presentar as P

CERO = Decimal(0)


def _solas(cfg, g):
    """Las sociedades que presentan el 303."""
    nifs = [s['nif'] for s in cfg.get('sociedades') or [] if V.modelo_de(g, s['nif']) == '303']
    if not nifs:
        raise ValueError('Todas tus sociedades están en el grupo de IVA: presentan el 322.')
    return nifs


# ------------------------------------------------------------------ lo que pide el fichero y el libro no dice
def _escrito(g, nif):
    return (g['presentacion'].get('303') or {}).get(nif) or {}


def datos_de(g, nif):
    """{'redeme', 'cuenta', 'actividad': [código, epígrafe], 'sabido'}: lo escrito a mano y, si no, lo que dice su último PDF."""
    suyos = sorted(((p.get('cuando') or '', k, p) for k, p in g['presentados'].items() if k.split('|')[1] == nif and not p.get('a_mano')), reverse=True, key=lambda x: x[:2])
    ultimo, x = next((p for _, k, p in suyos if k.startswith('303|')), {}), _escrito(g, nif)
    out = {'redeme': bool(ultimo.get('redeme')), 'cuenta': '', 'actividad': next((p['actividad'] for *_, p in suyos if p.get('actividad')), []),
           'sabido': bool(ultimo) or 'redeme' in x}
    return dict(out, **{k: x[k] for k in ('redeme', 'cuenta', 'actividad') if k in x})


def poner_datos(cfg, datos):
    """Guarda lo que se escribe a mano de cada sociedad (datos_de), sin lo que ya dicen sus PDF: si mañana cambia, cambiará solo."""
    g = V.guardado(cfg)
    nombres, suyos = C.nombres(cfg), dict(g['presentacion'].get('303') or {})
    for nif in _solas(cfg, g):
        d = datos.get(nif)
        if not isinstance(d, dict):
            continue
        nuevo = {'redeme': bool(d.get('redeme')), 'cuenta': P.la_cuenta('de ' + nombres[nif], d.get('cuenta')), 'actividad': P.la_actividad(nombres[nif], d.get('actividad'))}
        ya = datos_de(dict(g, presentacion={}), nif)
        nuevo = {k: v for k, v in nuevo.items() if v != ya[k] or k == 'redeme' and not ya['sabido']}
        suyos[nif] = dict({k: v for k, v in _escrito(g, nif).items() if k == 'meses'}, **nuevo)
    g['presentacion'] = dict(g['presentacion'], **{'303': {n: x for n, x in suyos.items() if x}})
    V._escribir(cfg, g)


def poner_mes(cfg, nif, mes, pendientes, devolver=False):
    """Las cuotas a compensar de meses anteriores de una sociedad en un mes ('' para tomarlas de su 303 anterior) y si pide la devolución."""
    x, g = P.escritas(pendientes, mes), V.guardado(cfg)
    if nif not in _solas(cfg, g):
        raise ValueError('Elige la sociedad y el mes.')
    suyo, nuevo = _escrito(g, nif), {'pendientes': x}
    if saldo(g, nif, mes)['puede_devolver']:  # si no se puede, no se ha elegido nada
        nuevo['devolver'] = bool(devolver)
    suyo = dict(suyo, meses=dict(suyo.get('meses') or {}, **{mes: nuevo}))
    g['presentacion'] = dict(g['presentacion'], **{'303': dict(g['presentacion'].get('303') or {}, **{nif: suyo})})
    V._escribir(cfg, g)


# ------------------------------------------------------------------ las cuotas a compensar
def _quedan(c):
    """Las cuotas que un 303 presentado deja para los meses siguientes: las de antes que no se aplicaron y, si salió a compensar, las suyas."""
    suyas = CERO if c.get(73) else max(-c.get(71, CERO) - c.get(111, CERO), CERO)  # la [73] es lo que se pidió que devolvieran
    return c.get(87, CERO) + c.get(72, suyas)


def saldo(g, nif, mes):
    """{'pendientes': las cuotas a compensar de meses anteriores, 'origen': de dónde salen ('' si no se sabe), 'devolver', 'puede_devolver'} de una sociedad
    que presenta el 303. Salen de lo escrito a mano, del 303 del mes anterior o, si este ya está presentado, de él mismo. La devolución se pide en diciembre
    o, si está en el registro de devolución mensual, cualquier mes: ahí se da por pedida. Si ya está presentado, lo que se pidió."""
    suyo, antes, redeme = (_escrito(g, nif).get('meses') or {}).get(mes) or {}, V._mes_antes(mes), datos_de(g, nif)['redeme']
    de_antes, hecho = (P._casillas(g['presentados'].get(P._clave('303', nif, m))) for m in (antes, mes))
    puede = redeme or mes.endswith('/12')
    out = {'puede_devolver': puede, 'devolver': bool(hecho.get(73)) if hecho is not None else puede and bool(suyo.get('devolver', redeme))}
    if suyo.get('pendientes') is not None:
        return dict(out, pendientes=Decimal(suyo['pendientes']) / 100, origen='a_mano')
    if de_antes is not None:
        quedan = _quedan(de_antes)
        return dict(out, pendientes=quedan, origen=('Del 303 de %s' if quedan else 'El 303 de %s no dejó ninguna') % V.texto_mes(antes))
    return dict(out, pendientes=(hecho or {}).get(110, CERO), origen='' if hecho is None else 'Las que lleva el 303 presentado')


# ------------------------------------------------------------------ el mes
class Mes(P.Presentar):
    """El mes de las sociedades que presentan el 303."""
    MODELO, CORRIGE, NADA = '303', 'rectificativa', (65, 87, 110)
    suyas = staticmethod(_solas)

    def __init__(self, cfg, dir_cons, mes=None, hoy=None):
        super().__init__(cfg, dir_cons, mes, hoy)
        self.datos = {n: datos_de(self.g, n) for n in self.nifs}
        con = {n for n, _ in self.por} | {k[0] for k in self.sii.por_num}
        self.sin_nada = [n for n in self.nifs if n not in con]  # ni en los libros ni en el SII: no lo lleva, y su 303 no es mensual

    def presentan(self):
        return [n for n in self.nifs if n not in self.sin_nada]

    def saldo(self, nif):
        """Sus cuotas a compensar (saldo), si hay algo a favor con lo que elegir entre guardarlo o pedir la devolución («elige») y en qué cuenta."""
        s, c = saldo(self.g, nif, self.mes), self.casillas(nif)
        return dict(s, elige=s['puede_devolver'] and (c.get(71, CERO) < 0 or c.get(87, CERO) > 0), cuenta=self.datos[nif]['cuenta'])

    def texto(self, modelo, nif, comp=False):
        """El fichero de una sociedad, o el de su rectificativa. ValueError si no se puede hacer, con el motivo."""
        d, s, c, tipo, anterior = self.datos[nif], self.saldo(nif), self.casillas(nif), self.x[nif]['tipo'], ''
        if not d['sabido']:
            raise ValueError('Faltan sus datos.')
        if comp:  # con lo que se dijo en la que corrige: estar en el registro de devolución mensual puede haber cambiado desde entonces
            ya, anterior = self._la_que_corrige(nif)
            d = dict(d, redeme=self.presentado(nif)['redeme'])
            c, tipo = M.liquidar_303(c, s['pendientes'], s['devolver'], ya)
        vacia, anual = self.lo_demas(nif, c, d['actividad'])
        return M.fichero_303({'mes': self.mes, 'nif': nif, 'nombre': self.nombres[nif], 'redeme': d['redeme'], 'cuenta': d['cuenta'], 'tipo': tipo, 'casillas': c,
                              'anual': anual, 'sin_actividad': vacia, 'anterior': anterior})

    def _la_que_corrige(self, nif):
        """(lo que se declaró a ingresar, justificante) del 303 que corrige una rectificativa. ValueError si depende de algo que solo sabe la AEAT."""
        p = self.presentado(nif)
        dec = P._casillas(p)
        if dec is None:
            raise ValueError('Para una rectificativa hace falta el PDF de lo que se presentó.')
        if dec.get(73):  # depende de si ya se ha cobrado, y eso no está en ningún sitio
            raise ValueError('En el 303 presentado se pidió la devolución. Su rectificativa se rellena en la web de la AEAT.')
        if dec.get(111):  # y esto, de si la AEAT ya ha aceptado la anterior
            raise ValueError('La última rectificativa bajó el resultado. La siguiente se rellena en la web de la AEAT.')
        return max(dec.get(69, CERO) - dec.get(112, CERO), CERO), p['justificante']


def _suma(xs):
    return sum(xs, CERO)


def pantalla(cfg, dir_cons, mes=None, hoy=None):
    """Qué falta para el fichero de cada sociedad, qué se ha presentado y si es lo que se había calculado."""
    m = Mes(cfg, dir_cons, mes, hoy)
    filas = [dict(m.fila(n), resultado=m.x[n]['resultado'], tipo=m.x[n]['tipo'], saldo=m.saldo(n)) for n in m.presentan()]
    if not filas:
        raise ValueError('Las sociedades que presentan el 303 no tienen ninguna factura en tus libros ni en el SII.')
    de = lambda t: _suma(abs(f['resultado']) for f in filas if f['tipo'] == t)  # noqa: E731
    return {'meses': m.meses, 'mes': m.mes, 'texto_mes': V.texto_mes(m.mes), 'mes_antes': V.texto_mes(V._mes_antes(m.mes)), 'diciembre': m.diciembre, 'sociedades': filas,
            'sin_nada': [m.nombres[n] for n in m.sin_nada], 'sin_libro': m.sin_libro(), 'datos': m.datos, 'actividades': [[k, t] for k, t in P.ACTIVIDADES.items()],
            'total': {'ingresar': de('I'), 'compensar': de('C'), 'devolver': de('D')}}


def generar(cfg, dir_cons, mes, hoy=None):
    """Escribe el fichero del 303 de cada sociedad que no se ha presentado (presentar.Presentar.generar)."""
    return P.el_mes(cfg, dir_cons, mes, hoy, Mes).generar()


def generar_rectificativa(cfg, dir_cons, nif, mes, hoy=None):
    """Escribe el fichero de la rectificativa del 303 de una sociedad. Devuelve {'carpeta'}."""
    m = P.el_mes(cfg, dir_cons, mes, hoy, Mes)
    if nif not in m.nifs:
        raise ValueError('Elige la sociedad y el mes.')
    m.guardar('303', nif, comp=True)
    return {'carpeta': m.carpeta()}
