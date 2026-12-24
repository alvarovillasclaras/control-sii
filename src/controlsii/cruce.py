"""Cruce del SII descargado con el libro de IVA de la contabilidad (de cualquier programa).

Resultados por factura del libro contable:
  OK                     está en el SII con los mismos importes (0,02 € de tolerancia)
  Importe distinto       está en el SII, pero la cuota o el total no coinciden
  Pendiente (en plazo)   no está en el SII, pero aún no han pasado 4 días hábiles (8 si la expide un tercero)
  FUERA DE PLAZO         no está en el SII y ya han pasado más de 4 días hábiles (8 si la expide un tercero)
  En el SII solo anulada en el SII solo consta anulada
  Excluida del SII       no está en el SII, pero la contabilidad la marca para no enviarse (libros.columna_excluida)
Y además:
  Solo en el SII         registros del SII de los meses que cubre el libro que no están en la contabilidad
  Proveedores            facturas que los proveedores han declarado a nombre de la sociedad y que no tenemos
"""
import os
import re
import sys
from collections import OrderedDict, defaultdict
from datetime import date, datetime, timedelta

from controlsii import config as C

MOTOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motor')
if MOTOR not in sys.path:
    sys.path.insert(0, MOTOR)

TOL = 0.02
RETENCIONES = (0.15, 0.07, 0.19, 0.24, 0.01, 0.02, 0.35)
LIBRO = {'E': 'Emitidas', 'R': 'Recibidas'}
EXCLUIDA = 'Excluida del SII'


# ------------------------------------------------------------------ utilidades
def nif_norm(s):
    s = re.sub(r'[^A-Z0-9]', '', str(s or '').upper())
    return s[2:] if s.startswith('ES') and len(s) == 11 else s


def _f8(s):
    s = (s or '').strip()[:10]
    for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def _fl(s):
    try:
        return float(s) if s not in (None, '') else 0.0
    except ValueError:
        return 0.0


def _eu(x):
    """Un importe para el detalle: 1.294,00."""
    return '{:,.2f}'.format(round(x, 2) + 0.0).translate(str.maketrans(',.', '.,'))


def explicacion(r):
    """Lo que se dice de una factura, en un solo texto (en la ventana, la «nota» va debajo del «detalle»)."""
    return '. '.join(x for x in (r.get('detalle'), r.get('nota')) if x)


_SEGUIDAS = re.compile(r'(base|cuota|total) SII (-?[\d.]+,\d\d) / contabilidad (-?[\d.]+,\d\d)(; |\. |$)')


def difs_de_antes(detalle):
    """Lo que no coincide en una comparación hecha con una versión anterior, que lo escribía seguido: «cuota SII 231,00 / contabilidad
    210,00; total SII…». Devuelve (difs, como las de cruzar; lo demás que decía)."""
    num = lambda t: float(t.replace('.', '').replace(',', '.'))  # noqa: E731
    return ([[que.capitalize(), a, b, _eu(num(a) - num(b))] for que, a, b, _ in _SEGUIDAS.findall(detalle)], _SEGUIDAS.sub('', detalle).strip())


def festivos_nacionales(anios):
    """Fiestas nacionales (calculadas) más las adicionales del usuario (festivos_adicionales.txt)."""
    from sii_comun import festivos
    return festivos(anios)


def dias_habiles(d1, d2, festivos):
    """Días hábiles después de d1 hasta d2 (incluido)."""
    if d1 is None or d2 is None or d2 <= d1:
        return 0
    n, d = 0, d1
    while d < d2:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in festivos:
            n += 1
    return n


# ------------------------------------------------------------------ SII descargado
def cargar_sii(descargas):
    from sii_comun import leer_csv, carpeta_consolidado
    from sii_consolidado import quien_expide
    cd = carpeta_consolidado(descargas)

    def tabla(fn):
        cab, filas = leer_csv(os.path.join(descargas, cd, fn))
        return [dict(zip(cab, f)) for f in filas] if cab else []
    emi, rec = tabla('SII_Emitidas_Facturas.csv'), tabla('SII_Recibidas_Facturas.csv')
    tercero = quien_expide(os.path.join(descargas, cd))
    for r in emi:
        r['tercero'] = tercero(r.get('Emitida_Por_Tercero'), *(r[c].strip() for c in (
            'NIF_Titular', 'Ejercicio', 'Periodo', 'Num_Factura', 'Contraparte_ID')))
    for libro, rows in (('E', emi), ('R', rec)):
        for r in rows:
            r['libro'] = libro
            r['periodo'] = '%s/%s' % (r['Ejercicio'], r['Periodo'].zfill(2))
            r['fexp'] = _f8(r['Fecha_Expedicion'])
            r['cuota'] = _fl(r['Cuota_Repercutida'] if libro == 'E' else r['Cuota_Soportada'])
            # inversión del sujeto pasivo (intracomunitarias, obras…): la cuota autoliquidada va aparte y no suma al total
            r['cuota_isp'] = _fl(r.get('Cuota_ISP')) if libro == 'R' else 0.0
            r['recargo'] = _fl(r.get('Cuota_Recargo'))
            r['total'] = _fl(r['Total_Factura'])
            r['base'] = _fl(r['Base_Total'])
            r['cid'] = nif_norm(r['Contraparte_ID'])
            r['anulada'] = r['Estado'].strip().lower().startswith('anulad')
            r['usada'] = False
    return emi, rec


def indice_facturas(emi, rec):
    """Las facturas que están en el SII, por número y contraparte: {(nº normalizado, NIF): [registros]}."""
    ix = defaultdict(list)
    for r in emi + rec:
        if r['Num_Factura_Norm'] and r['cid'] and not r['anulada']:
            ix[(r['Num_Factura_Norm'], r['cid'])].append(r)
    return ix


# ------------------------------------------------------------------ cruce
def _mes(d):
    return d.strftime('%Y/%m') if d else None


def _rango_meses(a, b):
    out, y, m = [], int(a[:4]), int(a[5:])
    while '%04d/%02d' % (y, m) <= b:
        out.append('%04d/%02d' % (y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _las_expide_un_tercero(emi):
    """{(NIF de la sociedad, NIF del cliente)} de los clientes cuya última factura en el SII la expidió un tercero o el
    propio cliente. La contabilidad no dice quién expide una factura, pero con un mismo cliente no suele cambiar: las que
    aún no están en el SII tienen, como aquella, 8 días hábiles en lugar de 4."""
    ultima = {}
    for r in sorted((r for r in emi if r['fexp'] and r['cid'] and not r['anulada']), key=lambda r: r['fexp']):
        ultima[(r['NIF_Titular'], r['cid'])] = r.get('tercero')
    return {k for k, tercero in ultima.items() if tercero}


def cruzar(facturas, emi, rec, hoy, festivos, desde):
    """facturas: las del libro contable (libros.extraer). desde: date del primer periodo descargado del SII.
    Devuelve (resultados, solo_sii, cobertura {(nif, libro): [meses]}). De cada factura se dice qué le pasa («detalle»), lo que ayuda a
    entenderlo («nota»), hasta qué día se puede enviar la que falta («hasta») y, si tiene otro importe, en qué: «difs», [qué, en el SII, en la
    contabilidad, la diferencia]."""
    from sii_comun import plazo_sii, plazo_vencido, ultimo_dia, ultimo_habil
    terceros = _las_expide_un_tercero(emi)
    ix_e, ix_r, ix_r2 = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in emi:
        ix_e[(r['NIF_Titular'], r['Num_Factura_Norm'])].append(r)
    for r in rec:
        ix_r[(r['NIF_Titular'], r['cid'], r['Num_Factura_Norm'])].append(r)
        ix_r2[(r['NIF_Titular'], r['Num_Factura_Norm'])].append(r)

    def elegir(cands, f):
        libres = [c for c in cands if not c['usada'] and not c['anulada']]
        if not libres:
            return None
        libres.sort(key=lambda c: (abs(c['total'] - f['total']) > TOL, c['fexp'] != f['fecha'], c['periodo']))
        return libres[0]

    res, meses = [], defaultdict(set)
    for f in sorted(facturas, key=lambda x: (x['nif_tit'], x['libro'], x['fecha'] or date(1900, 1, 1), x['numero'])):
        fref = f['fecha'] if f['libro'] == 'E' else (f['f_contab'] or f['fecha'])
        if fref is not None and fref < desde:
            continue  # anterior a lo descargado del SII
        if fref is not None:
            meses[(f['nif_tit'], f['libro'])].add(_mes(fref))
        notas, s = [], None
        if f['libro'] == 'E':
            cands = ix_e.get((f['nif_tit'], f['norm']), [])
            s = elegir(cands, f)
        else:
            cands = ix_r.get((f['nif_tit'], f['nif'], f['norm']), [])
            s = elegir(cands, f)
            if s is None:
                c2 = ix_r2.get((f['nif_tit'], f['norm']), [])
                s = elegir([c for c in c2 if abs(c['total'] - f['total']) <= TOL or abs(c['cuota'] - f['cuota']) <= TOL], f)
                if s is not None:
                    notas.append('Casada solo por nº de factura: NIF en contabilidad %s, en el SII %s' % (f['nif'] or '(vacío)', s['cid']))
                    cands = c2
        fila = OrderedDict(nif_tit=f['nif_tit'], libro=f['libro'], numero=f['numero'], fecha=f['fecha'], f_contab=f['f_contab'],
                           nif=f['nif'], nombre=f['nombre'], base=f['base'], cuota=f['cuota'], total=f['total'],
                           origen=f['origen'], resultado='', detalle='', nota='', difs=[], periodo_sii='', fexp_sii=None,
                           base_sii=None, cuota_sii=None, total_sii=None, estado_sii='', dias=None, hasta='')
        if s is None:
            anul = [c for c in cands if c['anulada']]
            dias = dias_habiles(fref, hoy, festivos) if fref else None
            # un abono es casi siempre una rectificativa, que tiene 4 días la expida quien la expida
            tercero = f['libro'] == 'E' and f['total'] >= 0 and (f['nif_tit'], f['nif']) in terceros
            plazo = plazo_sii(f['libro'] == 'E', fref.year if fref else None, tercero=tercero)[0]
            fila['dias'] = dias
            vencido = dias is None or plazo_vencido(dias, plazo, hoy, festivos)
            fila['resultado'] = 'En el SII solo anulada' if anul else 'FUERA DE PLAZO' if vencido else 'Pendiente (en plazo)'
            fila['hasta'] = ultimo_dia(fref, plazo, festivos).isoformat() if fref else ''
            if anul:
                fila['periodo_sii'], fila['estado_sii'] = anul[0]['periodo'], anul[0]['Estado']
            if f.get('excluida'):  # no se va a enviar: no hay plazo que contar
                fila['resultado'], fila['detalle'] = EXCLUIDA, 'Marcada en la contabilidad para no enviarse al SII'
            elif fref is None:
                fila['detalle'] = 'La contabilidad no tiene la fecha de esta factura: no se puede saber si aún está en plazo'
            elif fref > hoy:
                fila['detalle'] = 'Fecha contable prevista: %s' % fref.strftime('%d/%m/%Y')
            else:
                desde_txt = 'la fecha de la factura' if f['libro'] == 'E' or not f['f_contab'] else 'la fecha contable'
                fila['detalle'] = '%d %s desde %s (%s)' % (dias, 'día hábil' if dias == 1 else 'días hábiles', desde_txt,
                                                         fref.strftime('%d/%m/%Y'))
                if vencido and dias == plazo:  # hoy no es hábil: con los días solos no se entiende que ya vaya tarde
                    fila['detalle'] += ': el plazo acabó el %s' % ultimo_habil(hoy, festivos).strftime('%d/%m/%Y')
                if tercero:
                    fila['nota'] = 'Tiene 8 de plazo: las de este cliente las expide un tercero o el propio cliente'
            if fila['resultado'] == 'En el SII solo anulada':
                fila['detalle'], fila['nota'] = 'En el SII solo consta anulada', explicacion(fila)
        else:
            s['usada'] = True
            fila.update(periodo_sii=s['periodo'], fexp_sii=s['fexp'], base_sii=s['base'], cuota_sii=s['cuota'],
                        total_sii=s['total'], estado_sii=s['Estado'])
            if not fila['nombre']:
                fila['nombre'] = s['Contraparte_Nombre']
            con_total = f.get('total_real', True)  # sin columna de total en el libro, se compara la base
            dt = round((s['total'] - f['total']) if con_total else (s['base'] - f['base']), 2)
            dc = round(s['cuota'] - f['cuota'], 2)
            # IVA autoliquidado (adquisiciones intracomunitarias, inversión del sujeto pasivo): el SII lleva la cuota
            auto = abs(f['cuota']) <= TOL and abs(s['cuota']) > TOL and abs((dt - dc) if con_total else dt) <= TOL
            if auto:
                notas.append('IVA autoliquidado: en el SII consta cuota %s' % _eu(s['cuota']))
            isp = s.get('cuota_isp') or 0.0
            if not auto and abs(dc) > TOL and abs(isp) > TOL and abs(f['cuota'] - s['cuota'] - isp) <= TOL:
                # la contabilidad lleva como cuota el IVA autoliquidado; el total, con él o sin él (lo que se paga)
                dc = 0.0
                if abs(dt + isp) <= TOL:
                    dt = 0.0
                notas.append('IVA autoliquidado (inversión del sujeto pasivo): %s' % _eu(isp))
            recargo = s.get('recargo') or 0.0
            if not auto and abs(dc) > TOL and abs(recargo) > TOL and abs(f['cuota'] - s['cuota'] - recargo) <= TOL:
                dc = 0.0  # la cuota de la contabilidad lleva sumado el recargo de equivalencia (Business Central)
                notas.append('La cuota de la contabilidad incluye el recargo de equivalencia (%s)' % _eu(recargo))
            reagyp = _fl(s.get('Compensacion_REAGYP'))
            if abs(dc) > TOL and reagyp and abs(reagyp - f['cuota']) <= TOL:
                auto = True  # régimen especial agrario: en el SII va como compensación, no como cuota
                notas.append('Compensación REAGYP de %s (en el SII no es cuota)' % _eu(reagyp))
            distinta = not auto and abs(dc) > TOL
            if not auto and abs(dt) > TOL:
                ret = None
                if abs(dc) <= TOL and s['base'] and con_total:
                    # sobre toda la base, o solo sobre la que lleva IVA (un notario o un abogado, con suplidos aparte)
                    ret = next((p for b in (s['base'], s['cuota'] / 0.21) for p in RETENCIONES
                                if abs(dt - b * p) <= max(TOL, abs(b) * 0.0005)), None)
                if ret is not None:
                    notas.append('Total de la contabilidad neto de retención del %d %%' % round(ret * 100))
                distinta = distinta or ret is None
            if s['fexp'] and f['fecha'] and f.get('fecha_real', True) and s['fexp'] != f['fecha']:
                notas.append('Fecha de expedición: %s en el SII y %s en la contabilidad' % (
                    s['fexp'].strftime('%d/%m/%Y'), f['fecha'].strftime('%d/%m/%Y')))
            if f.get('excluida'):
                notas.append('Marcada en la contabilidad para no enviarse al SII, pero está')
            if s['Estado'].strip().lower() not in ('correcta', 'correcto', ''):
                notas.insert(0, 'Estado en la AEAT: %s' % s['Estado'])
            if distinta:
                # todo lo que no es igual, aunque sea un céntimo: dice de dónde sale la diferencia (de la base, de la cuota o de las dos)
                suyas = [('Base', 'base', s['base'] - f['base']), ('Cuota', 'cuota', dc), ('Total', 'total', dt if con_total else 0)]
                fila['difs'] = [[que, _eu(s[k]), _eu(f[k]), _eu(d)] for que, k, d in suyas if round(d, 2)]
                fila['resultado'], fila['nota'] = 'Importe distinto', '. '.join(notas)
                fila['detalle'] = 'Diferencia: ' + ' · '.join('%s %s' % (que.lower(), d) for que, _, _, d in fila['difs'])
            else:
                fila['resultado'], fila['detalle'] = 'OK', '. '.join(notas)
        res.append(fila)

    # facturas y abonos sin enviar que se anulan entre sí (mismo cliente o proveedor)
    sin = defaultdict(list)
    for fila in res:
        if fila['resultado'] in ('FUERA DE PLAZO', 'Pendiente (en plazo)', EXCLUIDA):
            sin[(fila['nif_tit'], fila['libro'], fila['nif'])].append(fila)
    for grupo in sin.values():
        for a in grupo:
            if a.get('_pareja'):
                continue
            b = next((b for b in grupo if b is not a and not b.get('_pareja') and abs(a['total']) > TOL
                      and abs(a['total'] + b['total']) <= TOL), None)
            if b:
                a['_pareja'] = b['_pareja'] = True
                for x, otra in ((a, b), (b, a)):
                    x['detalle'], x['nota'] = 'Se anula con %s' % otra['numero'], explicacion(x)
    for fila in res:
        fila.pop('_pareja', None)

    # meses que cubre cada libro (del primero al último): los registros del SII de esos meses sin casar son «Solo en el SII»
    cobertura = {k: _rango_meses(min(v), max(v)) for k, v in meses.items()}
    solo_sii = []
    for r in emi + rec:
        cub = cobertura.get((r['NIF_Titular'], r['libro']))
        if cub and r['periodo'] in cub and not r['usada'] and not r['anulada'] and (abs(r['total']) > TOL or abs(r['cuota']) > TOL):
            solo_sii.append(r)
    return res, solo_sii, cobertura


def proveedores(descargas, facturas, hoy, con_libro, nifs, hasta=None):
    """Facturas que los proveedores han declarado a nombre de nuestras sociedades, comparadas con nuestro SII y,
    si lo hay, con el libro de recibidas de la contabilidad. con_libro: NIF de las sociedades con libro de recibidas.
    hasta: el último mes al que llegan los libros de cada sociedad ({NIF: 'AAAA/MM'}). De una factura de un mes posterior
    no se puede decir que no la tenemos: el libro aún no llega («Posterior al libro»)."""
    import sii_proveedores as PROV
    if not os.path.isfile(os.path.join(descargas, PROV.carpeta_consolidado(descargas), PROV.FICHERO)):
        return []
    lista = [{'nif_t': f['nif_tit'], 'nif': f['nif'], 'num': f['numero'], 'fexp': f['fecha'], 'total': f['total'],
              'id': f['origen'], 'origen': 'contabilidad'} for f in facturas if f['libro'] == 'R']
    res = [r for r in PROV.clasificar(descargas, lista, hoy) if r['nif_t'] in nifs]
    for r in res:
        if r['resultado'] != 'NO LA TENEMOS':
            continue
        fin = (hasta or {}).get(r['nif_t'])
        if r['nif_t'] not in con_libro:
            r['resultado'] = 'No está en nuestro SII'
        elif fin and r['fexp'] and _mes(r['fexp']) > fin:
            r['resultado'] = 'Posterior al libro'
    return res
