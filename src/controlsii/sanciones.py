"""Las sanciones del SII: lo que puede costar lo que llegó tarde, de qué facturas sale cada importe y qué hacer si llega una.

La regla es la de la ley (LEYES lleva la dirección de cada artículo en el BOE):

- **El retraso** cuesta un 0,5 % del importe de cada factura. Por sociedad y trimestre natural, 300 € como mínimo y 6.000 € como máximo
  (art. 200.3 de la Ley General Tributaria y 16.3 de su Reglamento sancionador).
- **El importe** es el total de la factura con su IVA, también el que liquida quien compra, y con los recargos y compensaciones.
- **El trimestre** es aquel en el que la factura llegó al SII, no el de su fecha: el reglamento llama retraso al envío hecho después del
  plazo y junta las infracciones cometidas en cada trimestre natural.
- **Prescribe** a los cuatro años de cometerse (art. 189): lo que llegó antes ya no cuenta.
- **Se rebaja** un 40 % si se paga en plazo y no se recurre (art. 188.3).

Lo que sale aquí es orientativo: supone que Hacienda sancionara todos los retrasos. Una corrección no es un retraso: si la factura se envió a
tiempo con un dato mal, se anuló y se volvió a enviar, se dice cuál era la primera (corrige).
"""
import os
from collections import OrderedDict, defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from controlsii import config as C

PCT, MINIMO, MAXIMO = Decimal('0.005'), Decimal(300), Decimal(6000)  # el retraso, por sociedad y trimestre
PCT_OMISION, MIN_OMISION, MAX_OMISION = Decimal('0.01'), Decimal(150), Decimal(6000)  # lo que no está en el SII
REBAJA = Decimal('0.4')
ANIOS = 4  # a los que prescribe
DIAS_TECNICOS = 4  # naturales, de más, si un fallo técnico impidió enviarla (art. 7.3 de la Orden HFP/417/2017)
DIAS_ALEGAR = 15  # hábiles, desde que se notifica la propuesta
CENT = Decimal('0.01')
CAUSAS = OrderedDict([  # por qué llega tarde una factura: (qué ha pasado, cómo evitarlo)
    ('dia15', ('Pasó el día 15 del mes siguiente',
               'Todo lo de un mes tiene que estar en el SII el día 15 del siguiente, aunque aún queden días hábiles. Descarga y compara unos días antes: '
               'lo que falte sale en «Comparar con mi contabilidad».')),
    ('recibidas', ('Recibidas: más de 4 días hábiles desde que se registraron',
                   'Cuentan desde el día en que la factura entra en tu contabilidad, no desde su fecha. Envíalas el mismo día en que las contabilizas, o '
                   'deja programado el envío de cada noche.')),
    ('emitidas', ('Emitidas: más de 4 días hábiles desde su fecha',
                  'Cuentan desde la fecha de la factura. Emítela y envíala el mismo día, y no le pongas una fecha atrasada: el plazo ya habría empezado. Si '
                  'la expide el cliente o un tercero son 8, pero tiene que constar así en el SII.'))])

_BOE = 'https://www.boe.es/buscar/act.php?id='
_LGT, _RGRST, _RIVA, _LIVA, _LPAC = 'BOE-A-2003-23186', 'BOE-A-2004-18398', 'BOE-A-1992-28925', 'BOE-A-1992-28740', 'BOE-A-2015-10565'
LEYES = {  # clave: (cómo se cita, dirección)
    'lgt62': ('Art. 62 de la Ley General Tributaria', _BOE + _LGT + '#a62'),
    'lgt179': ('Art. 179 de la Ley General Tributaria', _BOE + _LGT + '#a179'),
    'lgt188': ('Art. 188 de la Ley General Tributaria', _BOE + _LGT + '#a188'),
    'lgt189': ('Art. 189 de la Ley General Tributaria', _BOE + _LGT + '#a189'),
    'lgt200': ('Art. 200 de la Ley General Tributaria', _BOE + _LGT + '#a200'),
    'lgt210': ('Art. 210 de la Ley General Tributaria', _BOE + _LGT + '#a210'),
    'lgt211': ('Art. 211 de la Ley General Tributaria', _BOE + _LGT + '#a211'),
    'lgt212': ('Art. 212 de la Ley General Tributaria', _BOE + _LGT + '#a212'),
    'lgt223': ('Art. 223 de la Ley General Tributaria', _BOE + _LGT + '#a223'),
    'rst16': ('Art. 16 del Reglamento sancionador tributario', _BOE + _RGRST + '#a16'),
    'riva69bis': ('Art. 69 bis del Reglamento del IVA', _BOE + _RIVA + '#a69bis'),
    'liva99': ('Art. 99 de la Ley del IVA', _BOE + _LIVA + '#a99'),
    'orden7': ('Art. 7 de la Orden HFP/417/2017', _BOE + 'BOE-A-2017-5312#a7'),
    'lpac30': ('Art. 30 de la Ley 39/2015', _BOE + _LPAC + '#a30'),
    'lpac43': ('Art. 43 de la Ley 39/2015', _BOE + _LPAC + '#a43'),
}


def url(clave):
    """La dirección en el BOE de un artículo de LEYES, o None. La ventana pide una clave, nunca una dirección."""
    return LEYES[clave][1] if isinstance(clave, str) and clave in LEYES else None


# ------------------------------------------------------------------ la cuenta
def _d(x):
    return Decimal(str(x or 0))


def _cent(x):
    return x.quantize(CENT, ROUND_HALF_UP)


def multa(importe):
    """La sanción por unas facturas que suman ese importe y llegaron tarde en un mismo trimestre: {'importe', 'pct' (el 0,5 %), 'sancion',
    'regla' ('minimo', 'maximo' o '', si vale el 0,5 %), 'reducida' (pagada en plazo y sin recurrir)}."""
    pct = _cent(_d(importe) * PCT)
    sancion = min(max(pct, MINIMO), MAXIMO)
    return {'importe': _cent(_d(importe)), 'pct': pct, 'sancion': sancion, 'regla': 'minimo' if pct < MINIMO else 'maximo' if pct > MAXIMO else '',
            'reducida': _cent(sancion * (1 - REBAJA))}


def omision(importe):
    """La sanción por no tener en el SII unas facturas que suman ese importe. La ley no dice si el mínimo y el máximo son por factura o por el
    conjunto: aquí, por el conjunto."""
    return min(max(_cent(_d(importe) * PCT_OMISION), MIN_OMISION), MAX_OMISION)


def trimestre(d):
    """'2026T4', de una fecha o de su texto aaaa-mm-dd."""
    s = str(d)
    return '%sT%d' % (s[:4], (int(s[5:7]) + 2) // 3)


def _corto(t):
    return '%sT %s' % (t[-1], t[:4])


def texto_trimestre(t):
    return '%s trimestre de %s' % (('primer', 'segundo', 'tercer', 'cuarto')[int(t[-1]) - 1], t[:4])


def mas_meses(d, n):
    """El mismo día, n meses después (o antes), o el último de ese mes si no lo tiene."""
    k = d.year * 12 + d.month - 1 + n
    fin = date((k + 1) // 12, (k + 1) % 12 + 1, 1) - timedelta(days=1)
    return fin.replace(day=min(d.day, fin.day))


def mas_anios(d, n):
    return mas_meses(d, 12 * n)


def dia(d):
    return d.strftime('%d/%m/%Y') if d else ''


# ------------------------------------------------------------------ las facturas que llegaron tarde
def _anulada_a_tiempo(f, por_num, por_dato):
    """La anulada que esta factura corrige, si se envió en plazo: con el mismo número y el mismo NIF o fecha, o con otro número pero con el
    mismo NIF, fecha e importe (lo que estaba mal era el número). None si no hay ninguna."""
    quien = f['nif_soc'], f['libro']
    cands = [a for a in por_num.get((*quien, f['num_norm']), ()) if a['nif_norm'] == f['nif_norm'] or a['expedicion'] == f['expedicion']]
    cands += por_dato.get((*quien, f['nif_norm'], f['expedicion'], round(f['total'], 2)), ())
    cands = [a for a in cands if a['presentacion'] <= f['presentacion']]
    return min(cands, key=lambda a: a['presentacion']) if cands else None


def tardias(dir_cons, hoy):
    """Las facturas que llegaron tarde al SII y por las que Hacienda aún puede sancionar, con lo que hace falta para explicarlas: su
    «trimestre», su «importe» para la sanción, hasta qué día tenía («limite»), por qué es tarde («motivo» y su «causa», una clave de CAUSAS), si
    llegó en los días de más que hay cuando falla la técnica («tecnico»), la que «corrige» y cuándo «prescribe»."""
    from controlsii import estadisticas as S
    from controlsii import indice
    filas, anuladas = indice.para_sanciones(dir_cons, mas_anios(hoy, -ANIOS))
    por_num, por_dato = defaultdict(list), defaultdict(list)
    for a in anuladas:
        por_num[a['nif_soc'], a['libro'], a['num_norm']].append(a)
        por_dato[a['nif_soc'], a['libro'], a['nif_norm'], a['expedicion'], round(a['total'], 2)].append(a)
    plazos = S._Plazos(S.festivos_sii())
    for f in filas:
        llego = date.fromisoformat(f['presentacion'])
        limite = plazos.ultimo(f['libro'], f['periodo'], f['expedicion' if f['libro'] == 'emitidas' else 'registro'], f['tipo'], f['tercero'],
                               f['deducible'])
        a = _anulada_a_tiempo(f, por_num, por_dato)
        f.update(trimestre=trimestre(llego), llego=llego, limite=limite, importe=_cent(abs(_d(f['total']) + _d(f['isp']))),
                 causa='dia15' if f['motivo'].lower().startswith(S.TRAS_EL_15) else f['libro'],
                 tecnico=bool(limite) and llego <= limite + timedelta(days=DIAS_TECNICOS), prescribe=mas_anios(llego, ANIOS),
                 corrige={'num': a['num'], 'dia': date.fromisoformat(a['presentacion'])} if a else None)
    return filas


def por_trimestre(facturas, hoy):
    """{(NIF, trimestre): la multa() de sus facturas y además cuántas son, cuándo prescriben todas, si ya han prescrito las del principio y lo
    que se puede discutir: la sanción «sin_ellas», las que corrigen otra enviada a tiempo, y «sin_tecnicas», quitando también las que llegaron en
    los días de más por un fallo técnico}."""
    grupos, out = defaultdict(list), {}
    for f in facturas:
        grupos[f['nif_soc'], f['trimestre']].append(f)
    de = lambda fs: multa(sum(f['importe'] for f in fs))['sancion'] if fs else Decimal(0)  # noqa: E731
    for (nif, t), fs in grupos.items():
        otras = [f for f in fs if not f['corrige']]
        principio = date(int(t[:4]), 3 * int(t[-1]) - 2, 1)
        out[nif, t] = dict(multa(sum(f['importe'] for f in fs)), facturas=len(fs),
                           causas={k: [len(xs), sum(f['importe'] for f in xs)] for k in CAUSAS for xs in [[f for f in fs if f['causa'] == k]] if xs},
                           prescribe=max(f['prescribe'] for f in fs), parcial=principio < mas_anios(hoy, -ANIOS),
                           corrigen=len(fs) - len(otras), tecnicas=sum(f['tecnico'] for f in otras), sin_ellas=de(otras),
                           sin_tecnicas=de([f for f in otras if not f['tecnico']]))
    return out


def del_anio(dir_cons, anio, hoy):
    """Lo que suman las posibles sanciones de los trimestres de un año, para el Inicio."""
    celdas = por_trimestre(tardias(dir_cons, hoy), hoy)
    return sum((x['sancion'] for (_, t), x in celdas.items() if t[:4] == str(anio)), Decimal(0))


# ------------------------------------------------------------------ lo que aún no está en el SII
def sin_enviar(comp, nifs, celdas, hoy):
    """Lo que la última comparación no encontró en el SII y ya va tarde, por sociedad: lo que costaría enviarlo hoy (un retraso más de este
    trimestre) y lo que costaría que Hacienda lo encontrara antes (una omisión). comp: el resumen de la comparación sin contar lo revisado
    (revisadas.aplicar); nifs: {nombre: NIF}. None si no se ha comparado nunca."""
    if not comp:
        return None
    de = lambda tipo: [x for x in comp.get('incidencias') or [] if x.get('tipo') == tipo and not x.get('revisada')]  # noqa: E731
    por, filas = OrderedDict(), []
    for x in de('fuera_de_plazo'):
        por.setdefault(x.get('sociedad') or '', []).append(abs(_d(x.get('total'))))
    for sociedad, importes in por.items():
        nif = nifs.get(sociedad, '')
        ya = celdas.get((nif, trimestre(hoy)))
        suma = sum(importes)
        filas.append({'sociedad': sociedad, 'nif': nif, 'facturas': len(importes), 'importe': suma, 'omision': omision(suma),
                      'hoy': multa((ya['importe'] if ya else 0) + suma)['sancion'] - (ya['sancion'] if ya else 0)})
    # las que estaban en plazo ese día: a alguna puede habérsele pasado después
    en_plazo = de('pendientes_en_plazo')
    a_tiempo = [x for x in en_plazo if not x.get('hasta') or x['hasta'] >= hoy.isoformat()]
    hasta = min((x['hasta'] for x in a_tiempo if x.get('hasta')), default='')
    fecha = str(comp.get('fecha') or '')
    return {'fecha': '%s/%s/%s' % (fecha[8:10], fecha[5:7], fecha[:4]) if len(fecha) >= 10 else fecha, 'filas': filas,
            **{k: sum((x[k] for x in filas), 0 if k == 'facturas' else Decimal(0)) for k in ('facturas', 'importe', 'hoy', 'omision')},
            'a_tiempo': len(a_tiempo), 'hasta': dia(date.fromisoformat(hasta)) if hasta else '', 'pasadas': len(en_plazo) - len(a_tiempo)}


# ------------------------------------------------------------------ la pantalla
def _nombres(cfg):
    return {s['nif']: s['nombre'] for s in cfg.get('sociedades') or []}


def resumen(cfg, dir_cons, comp=None, hoy=None):
    """Lo que enseña «Tus importes»: cada sociedad con la posible sanción de cada trimestre, lo que suman y lo que falta por enviar."""
    hoy = hoy or date.today()
    facturas, nombres = tardias(dir_cons, hoy), _nombres(cfg)
    celdas = por_trimestre(facturas, hoy)
    for f in facturas:
        nombres.setdefault(f['nif_soc'], f['sociedad'])
    socs = [{'nif': nif, 'nombre': nombre, 'celdas': {t: x for (n, t), x in celdas.items() if n == nif}} for nif, nombre in nombres.items()]
    suma = lambda xs, k: sum((x[k] for x in xs), Decimal(0))  # noqa: E731
    anios = {}
    for (_, t), x in celdas.items():
        anios.setdefault(int(t[:4]), []).append(x)
    anios.setdefault(hoy.year, [])
    return {'hoy': hoy, 'trimestre': trimestre(hoy), 'desde': mas_anios(hoy, -ANIOS), 'sociedades': socs, 'facturas': len(facturas),
            'total': suma(celdas.values(), 'sancion'), 'reducida': suma(celdas.values(), 'reducida'),
            **{k: sum(x[k] for x in celdas.values()) for k in ('corrigen', 'tecnicas')},
            'causas': [[k, titulo, consejo] for k, (titulo, consejo) in CAUSAS.items()],
            'anios': [{'anio': a, 'total': suma(xs, 'sancion'), 'facturas': sum(x['facturas'] for x in xs)} for a, xs in sorted(anios.items(), reverse=True)],
            'este': {'total': suma([x for (_, t), x in celdas.items() if t == trimestre(hoy)], 'sancion'),
                     'facturas': sum(x['facturas'] for (_, t), x in celdas.items() if t == trimestre(hoy))},
            'sin_enviar': sin_enviar(comp, {v: k for k, v in _nombres(cfg).items()}, celdas, hoy),
            'descargado': str(cfg.get('desde') or C.DESDE_SII)[:7].replace('-', '/')}


def facturas_de(cfg, dir_cons, nif, t, hoy=None):
    """Las facturas que llegaron tarde de una sociedad en un trimestre, las de más importe primero, y la cuenta de su sanción."""
    hoy = hoy or date.today()
    fs = [f for f in tardias(dir_cons, hoy) if f['nif_soc'] == nif and f['trimestre'] == t]
    if not fs:
        raise ValueError('Esa sociedad no tiene ninguna factura tardía en ese trimestre.')
    return {'nif': nif, 'nombre': _nombres(cfg).get(nif) or fs[0]['sociedad'], 'trimestre': t, 'texto': texto_trimestre(t),
            'cuenta': por_trimestre(fs, hoy)[nif, t],
            'facturas': [{'libro': 'Emitida' if f['libro'] == 'emitidas' else 'Recibida', 'num': f['num'], 'nombre': f['nombre'], 'fecha': _dia(f['expedicion']),
                          'registro': _dia(f['registro']), 'limite': dia(f['limite']), 'llego': dia(f['llego']), 'motivo': f['motivo'], 'importe': f['importe'],
                          'tecnico': f['tecnico'], 'prescribe': dia(f['prescribe']), 'corrige': f['corrige'] and {
                              'num': f['corrige']['num'], 'dia': dia(f['corrige']['dia'])}}
                         for f in sorted(fs, key=lambda f: (-f['importe'], f['presentacion'], f['num']))]}


def _dia(iso):
    return dia(date.fromisoformat(iso)) if iso else ''


def caso(dir_cons, nif, importe, hoy=None):
    """Qué pasaría si hoy llegara tarde una factura de ese importe: la sanción de este trimestre antes y después. nif: el de la sociedad, o ''
    para verlo sin lo que ya lleva ninguna."""
    from controlsii.libros import importe as leer
    hoy, x = hoy or date.today(), leer(importe)
    if x is None or not x:
        raise ValueError('Escribe el importe de la factura, con su IVA: por ejemplo, 12.100,00.')
    ya = por_trimestre(tardias(dir_cons, hoy), hoy).get((nif, trimestre(hoy))) if nif else None
    despues = multa((ya['importe'] if ya else 0) + abs(_d(x)))
    return {'antes': ya and ya['sancion'], 'llevaba': ya and ya['importe'], 'mas': despues['sancion'] - (ya['sancion'] if ya else 0), **despues}


# ------------------------------------------------------------------ si llega una
def _habil(d, festivos):
    while d.weekday() > 4 or d in festivos:
        d += timedelta(days=1)
    return d


def plazos_de(que, notificada, importe=None, hoy=None):
    """Hasta cuándo se puede hacer cada cosa, desde el día en que se notifica (date). que: 'propuesta' (alegar) o 'resolucion' (pagar con la rebaja
    o recurrir). Con los festivos nacionales: los de la comunidad y el municipio también cuentan y pueden dar algún día más."""
    from controlsii import estadisticas as S
    from controlsii.libros import importe as leer
    hoy, festivos = hoy or date.today(), S.festivos_sii()
    if notificada is None:
        raise ValueError('Escribe el día en que se notificó.')
    if abs((notificada - hoy).days) > 366 * ANIOS:
        raise ValueError('Revisa la fecha: %s.' % dia(notificada))
    if que == 'propuesta':
        d = notificada
        for _ in range(DIAS_ALEGAR):
            d = _habil(d + timedelta(days=1), festivos)
        return {'alegar': dia(d), 'quedan': (d - hoy).days}
    # se paga hasta el 20 del mes siguiente o el 5 del segundo, según la quincena (art. 62.2); se recurre en un mes, de fecha a fecha
    mes = notificada.replace(day=1)
    pagar = _habil(mas_meses(mes, 1).replace(day=20) if notificada.day <= 15 else mas_meses(mes, 2).replace(day=5), festivos)
    recurrir = _habil(mas_meses(notificada, 1), festivos)
    x = leer(importe) if importe not in (None, '') else None
    if importe not in (None, '') and not x:
        raise ValueError('No entiendo el importe: escribe la sanción antes de la rebaja, por ejemplo 412,50.')
    out = {'pagar': dia(pagar), 'quedan_pagar': (pagar - hoy).days, 'recurrir': dia(recurrir), 'quedan_recurrir': (recurrir - hoy).days}
    return dict(out, importe=_cent(_d(x)), reducida=_cent(_d(x) * (1 - REBAJA)), ahorro=_cent(_d(x)) - _cent(_d(x) * (1 - REBAJA))) if x else out


# ------------------------------------------------------------------ el Excel
def alegar(f):
    """Lo que se puede decir a favor de una factura tardía (de tardias), o ''."""
    out = ['Corrige la %s, que se envió a tiempo el %s y se anuló' % (f['corrige']['num'], dia(f['corrige']['dia']))] if f['corrige'] else []
    if f['tecnico']:
        out.append('En los 4 días de más por fallo técnico, si se puede demostrar')
    return '. '.join(out)


def escribir_excel(cfg, dir_cons, comp=None, hoy=None):
    """Cada sociedad y trimestre con su cuenta en fórmulas, cada factura con sus fechas y lo que se puede alegar, y lo que falta por enviar.
    Para el asesor, para provisionar o para contestar a Hacienda. Devuelve la ruta."""
    from openpyxl import Workbook

    from controlsii import informe as INF
    hoy = hoy or date.today()
    fs = sorted(tardias(dir_cons, hoy), key=lambda f: (f['trimestre'], f['nif_soc'], f['presentacion'], f['num']))
    if not fs:
        raise ValueError('No hay ninguna factura tardía en los últimos cuatro años: no hay nada que exportar.')
    r, celdas, nombres = resumen(cfg, dir_cons, comp, hoy), por_trimestre(fs, hoy), _nombres(cfg)
    nombre = lambda f: nombres.get(f['nif_soc']) or f['sociedad']  # noqa: E731
    de = {f['nif_soc']: nombre(f) for f in fs}
    uds = 'EUR · Con lo descargado hasta el %s' % dia(hoy)
    wb = Workbook()
    wb.remove(wb.active)
    filas = []
    for n, ((nif, t), x) in enumerate(sorted(celdas.items(), key=lambda z: (z[0][1], de[z[0][0]])), INF.FILA_CAB + 1):
        filas.append([de[nif], nif, _corto(t), x['facturas'], float(x['importe']), INF.Formula('=ROUND(F%d*0.5%%,2)' % n),
                      INF.Formula('=MIN(MAX(G%d,%d),%d)' % (n, MINIMO, MAXIMO)), INF.Formula('=ROUND(H%d*60%%,2)' % n),
                      {'minimo': 'Mínimo', 'maximo': 'Máximo'}.get(x['regla'], ''), x['prescribe'], x['corrigen'] or None])
    INF._hoja(wb, 'Resumen', ['Sociedad', 'NIF', 'Trimestre', 'Facturas tarde', 'Importe', 'El 0,5 %', 'Posible sanción', 'Pagada en plazo, sin recurrir',
                              'Tope aplicado', 'Prescribe', 'Corrigen otra enviada a tiempo'],
              filas, [38, 12, 11, 11, 16, 14, 14, 16, 11, 12, 16], {3: INF.FMT_NUM, 4: INF.FMT_EUR, 5: INF.FMT_EUR, 6: INF.FMT_EUR, 7: INF.FMT_EUR,
                                                                  9: INF.FMT_FECHA, 10: INF.FMT_NUM},
              nota='Lo que saldría si Hacienda sancionara todos los retrasos que aún no han prescrito. Es orientativo.', unidades=uds,
              total=(3, 4, 6, 7, 10), rotulo='Posibles sanciones por llegar tarde al SII')
    INF._hoja(wb, 'Facturas', ['Sociedad', 'NIF', 'Trimestre', 'Libro', 'Factura', 'Cliente o proveedor', 'Fecha', 'Registro contable', 'Tenía hasta',
                               'Llegó al SII', 'Prescribe', 'Importe', 'Por qué es tarde', 'Qué se puede alegar'],
              [[nombre(f), f['nif_soc'], _corto(f['trimestre']), 'Emitidas' if f['libro'] == 'emitidas' else 'Recibidas', f['num'], f['nombre'],
                *(date.fromisoformat(f[k]) if f[k] else None for k in ('expedicion', 'registro')), f['limite'], f['llego'], f['prescribe'],
                float(f['importe']), f['motivo'], alegar(f)] for f in fs],
              [30, 12, 11, 10, 22, 34, 11, 11, 11, 11, 11, 14, 58, 62], {**{k: INF.FMT_FECHA for k in range(6, 11)}, 11: INF.FMT_EUR},
              nota='Una fila por factura. El importe es el total con su IVA, también el que liquida quien compra.', unidades=uds, total=(11,),
              rotulo='Facturas que llegaron tarde')
    s = r['sin_enviar']
    if s and s['filas']:
        INF._hoja(wb, 'Sin enviar', ['Sociedad', 'NIF', 'Facturas', 'Importe', 'Si se envían hoy', 'Si Hacienda las encuentra antes'],
                  [[x['sociedad'], x['nif'], x['facturas'], float(x['importe']), float(x['hoy']), float(x['omision'])] for x in s['filas']],
                  [38, 12, 11, 16, 16, 18], {2: INF.FMT_NUM, 3: INF.FMT_EUR, 4: INF.FMT_EUR, 5: INF.FMT_EUR},
                  nota='Las que están en la contabilidad, no en el SII, y ya van tarde. Enviarlas hoy es un retraso más de este trimestre; si no, una omisión.',
                  unidades='EUR · Según la comparación del %s' % s['fecha'], total=(2, 3, 4, 5), rotulo='Facturas sin enviar')
    ws = wb.create_sheet('Cómo se calcula')
    INF._titulo(ws, 'Cómo se calcula', 'Control SII · https://github.com/alvarovillasclaras/control-sii', None)
    textos = ['Es un 0,5 % del importe de cada factura. Se suman las que una sociedad envió tarde en el mismo trimestre: 300 € como mínimo y 6.000 € como '
              'máximo (art. 200.3 de la Ley General Tributaria).',
              'Cada factura cuenta en el trimestre natural en que llegó al SII, con su IVA, sus recargos y sus compensaciones (art. 16.3 del Reglamento '
              'sancionador tributario).',
              'Si se paga en plazo y no se recurre, un 40 % menos (art. 188.3 de la Ley General Tributaria).',
              'Prescribe a los cuatro años de cometerse (art. 189 de la misma ley): las que llegaron antes del %s no están.' % dia(r['desde']),
              'Lo que no está en el SII es una omisión: el 1 %, con 150 € como mínimo y 6.000 € como máximo. La ley no dice si esos topes son por factura o '
              'por el conjunto; aquí, por el conjunto de cada sociedad.',
              'Si no se pudo enviar por un fallo técnico, hay cuatro días naturales más (art. 7.3 de la Orden HFP/417/2017).',
              'Es orientativo: no quiere decir que Hacienda vaya a sancionar, ni sustituye lo que diga la notificación.']
    from openpyxl.styles import Alignment
    for i, t in enumerate(textos, INF.FILA_CAB):
        c = ws.cell(i, 2, t)
        c.font, c.alignment = INF._f(), Alignment(wrap_text=True, vertical='top')
    ws.column_dimensions['B'].width = 120
    INF._impresion(ws, 2, INF.FILA_CAB)
    ws.print_title_rows = None
    carpeta = (cfg.get('rutas') or {}).get('informes') or os.path.join(cfg['carpeta_datos'], C.SUB_INFORMES)
    ruta = os.path.join(carpeta, 'Sanciones del SII %s.xlsx' % hoy.isoformat())
    return INF.guardar_libro(wb, ruta, otro_nombre=lambda r: '%s (otra copia)%s' % os.path.splitext(r))


# ------------------------------------------------------------------ explicado: lo enseñan la sección y la Ayuda
REVISADO = '24/12/2026'  # la última vez que se comparó con el BOE


def _q(pregunta, leyes, *respuesta):
    """leyes: las claves de LEYES (o de una pregunta de la AEAT) de donde sale, separadas por espacios."""
    return {'pregunta': pregunta, 'fuentes': [[k, LEYES[k][0] if k in LEYES else 'Lo que dice la AEAT'] for k in leyes.split()],
            'respuesta': [['p', b] if isinstance(b, str) else list(b) for b in respuesta]}


def _tabla(columnas, *filas):
    return ['tabla', {'columnas': list(columnas), 'filas': [list(f) for f in filas]}]


_NOTA = ['nota', 'Es un resumen de Control SII, comparado con el BOE el %s. No es un texto oficial ni un consejo para tu caso: si te llega una sanción, vale lo que '
                 'diga la notificación.' % REVISADO]
_COMO = {
    'clave': 'sii-sanciones', 'titulo': 'Cómo funcionan las sanciones', 'resumen': 'Cuánto cuesta llegar tarde al SII, cómo se calcula y cuándo no hay sanción',
    'ir': ['sanciones', 'vista'], 'bloques': [
        ['h', 'Qué se sanciona'],
        _tabla(['Qué pasa', 'Cuánto cuesta', 'Dónde lo ves'],
               ['La factura llega tarde al SII', '0,5 % de su importe. Por sociedad y trimestre, 300 € como mínimo y 6.000 € como máximo', 'en «Sanciones»'],
               ['La factura no está en el SII', '1 % de su importe, con 150 € como mínimo y 6.000 € como máximo',
                'al comparar con tu contabilidad: «Fuera de plazo» y «Proveedor que no tenemos»'],
               ['Está, pero con algún dato mal', '1 % de lo que esté mal anotado, con 150 € como mínimo y 6.000 € como máximo',
                'al comparar, en «Importe distinto»; y en «Datos descargados», las aceptadas con errores'],
               ['Llega tarde a los otros dos libros', '150 € por cada registro de bienes de inversión o de determinadas operaciones intracomunitarias',
                'Control SII no los descarga'],
               ['No se lleva o no se conserva un libro', '1 % de la cifra de negocios de ese periodo, con 600 € como mínimo', '']),
        ['h', 'Preguntas'],
        ['preguntas', [
            _q('¿Cómo se calcula la sanción por llegar tarde?', 'lgt200 rst16',
               'Es un 0,5 % del importe de cada factura. Se suman todas las que una sociedad envió tarde en el mismo trimestre, emitidas y recibidas, y el '
               'resultado tiene dos topes: 300 € como mínimo y 6.000 € como máximo.',
               _tabla(['Las facturas suman', 'El 0,5 %', 'La sanción'], ['900 €', '4,50 €', '300 €, el mínimo'], ['60.000 €', '300 €', '300 €'],
                      ['250.000 €', '1.250 €', '1.250 €'], ['1.200.000 €', '6.000 €', '6.000 €'], ['5.000.000 €', '25.000 €', '6.000 €, el máximo']),
               'Por eso una sola factura pequeña ya cuesta 300 €. Y da igual cuánto se retrase: un día cuesta lo mismo que tres meses.'),
            _q('¿Qué importe cuenta?', 'rst16',
               'El total de la factura con su IVA, también el que liquida quien compra a la UE o con inversión del sujeto pasivo, y con el recargo de '
               'equivalencia y las compensaciones agrarias. De los abonos no dice nada especial: aquí cuenta su importe sin el signo.'),
            _q('¿En qué trimestre cuenta cada factura?', 'rst16',
               'En el que llegó al SII. El reglamento llama retraso al envío hecho después del plazo y junta las infracciones de cada trimestre natural. Así, '
               'una factura de marzo enviada tarde en abril cuenta en el segundo trimestre, no en el primero.'),
            _q('¿Cómo se rebaja?', 'lgt188',
               'Un 40 %, si se paga entera en el plazo de la notificación y no se recurre: una de 300 € se queda en 180 €. También vale un aplazamiento con aval, si '
               'se pide dentro de ese plazo. Si se recurre después, Hacienda reclama ese 40 %.',
               'Las otras rebajas de la ley, por conformidad o por un acta con acuerdo, no valen aquí: son para las sanciones por no declarar bien el impuesto.'),
            _q('La envié a tiempo, pero con un dato mal. ¿Es un retraso?', 'riva69bis',
               'No: es una corrección, y tiene su propio plazo, hasta el día 15 del mes siguiente al periodo en que te das cuenta.',
               ['lista', ['**Si se modifica** (A1), el SII guarda la fecha del primer envío y la factura sigue en plazo.',
                          '**Si hay que anularla y enviarla otra vez**, porque estaban mal el número, la fecha o el NIF, la nueva parece tardía. Control SII busca '
                          'la anulada y te dice qué día se envió, para que puedas explicarlo.']]),
            _q('¿Y si falló la conexión o el programa?', 'orden7 2:cbaeae211faac510',
               'Cuando no se puede enviar por un motivo técnico hay cuatro días naturales más, desde que acaba el plazo. Hay que poder demostrarlo: guarda los '
               'mensajes de error, los avisos de la AEAT o el parte de quien lleva tu programa. En «Sanciones» se señala qué facturas llegaron en esos días.'),
            _q('¿Cuándo no hay sanción?', 'lgt179 rst16', 'La ley deja fuera, entre otros casos:',
               ['lista', ['la fuerza mayor;',
                          'haber puesto la diligencia necesaria: por ejemplo, una interpretación razonable de la norma o seguir un criterio publicado por Hacienda;',
                          'los fallos de los programas de ayuda de la propia AEAT.']],
               'Además, si por los mismos hechos ya toca otra sanción por no haber declarado bien el impuesto, la de los libros no se suma.'),
            _q('¿Cuándo prescribe?', 'lgt189',
               'A los cuatro años de cometerse: aquí, desde el día en que la factura llegó tarde. Si antes te notifican alguna actuación para sancionar o '
               'regularizar, o recurres, el plazo vuelve a empezar.'),
            _q('¿Y si todavía no la he enviado?', 'lgt200 rst16',
               'Mientras no esté en el SII es una omisión, y el porcentaje es el doble: el 1 %, con 150 € como mínimo y 6.000 € como máximo. Al enviarla pasa a '
               'ser un retraso. La ley no dice si esos topes son por factura o por el conjunto; aquí se calculan por el conjunto de cada sociedad.'),
            _q('¿Pierdo el IVA de una recibida sin registrar?', 'liva99',
               'No, pero lo puedes deducir más tarde. Si Hacienda te requiere o te inspecciona, en esa liquidación solo admite el IVA de las facturas que ya '
               'estaban en el libro; el de las demás se deduce desde el periodo en que las registres, dentro de los cuatro años. Con una factura grande, eso '
               'puede costar mucho más que la sanción.'),
            _q('¿Es seguro que me van a sancionar?', 'lgt210',
               'No. Lo que ves es lo que saldría si Hacienda sancionara todos los retrasos que aún no han prescrito. Para cada sanción tiene que abrir un '
               'expediente, notificártelo y escuchar lo que alegues.')]],
        _NOTA]}
_LLEGA = {
    'clave': 'sii-sancion-llega', 'titulo': 'Si te llega una sanción', 'resumen': 'Los pasos, qué puedes alegar y qué pasa si pagas o recurres',
    'ir': ['sanciones', 'vista'], 'bloques': [
        ['h', 'Los pasos'],
        ['pasos', ['**Te notifican el inicio.** Puede venir ya con la sanción propuesta.',
                   '**Alegas.** Tienes 15 días hábiles para decir lo que te parezca y aportar pruebas.',
                   '**Te notifican la resolución.** Hacienda tiene seis meses desde el inicio. Si se pasa, el expediente caduca y no puede abrir otro por lo mismo.',
                   '**Pagas o recurres.** Si pagas en plazo y no recurres, un 40 % menos. Si recurres, no tienes que pagar hasta que se resuelva, pero pierdes esa '
                   'rebaja.']],
        ['h', 'Preguntas'],
        ['preguntas', [
            _q('¿Qué puedo alegar?', 'lgt179 lgt210', 'Según el caso:',
               ['lista', ['que la factura corrige otra que se envió a tiempo: el número de la anulada y el día en que llegó;',
                          'que un fallo técnico impidió enviarla y llegó en los cuatro días naturales siguientes, con sus pruebas;',
                          'que la expide el cliente o un tercero, y entonces son 8 días hábiles, no 4;',
                          'que el plazo está mal contado, por ejemplo por un festivo nacional;',
                          'que el trimestre pasa de los 6.000 € de máximo, o que alguna ya ha prescrito.']],
               'El Excel de «Sanciones» lleva cada factura con sus fechas, por qué es tarde y qué se puede decir de ella.'),
            _q('¿Hasta cuándo puedo pagar?', 'lgt62',
               'Si te la notifican del 1 al 15, hasta el día 20 del mes siguiente. Del 16 en adelante, hasta el 5 del segundo mes. Si ese día no es hábil, hasta el '
               'siguiente que lo sea.'),
            _q('¿Cómo se recurre?', 'lgt223 lgt212',
               'Con un recurso de reposición, ante quien puso la sanción, o con una reclamación económico-administrativa, ante el tribunal. Los dos tienen un mes '
               'desde el día siguiente a la notificación. Si eliges el primero, el segundo queda para después.',
               'Mientras se resuelve en esa vía no hay que pagar ni poner garantías, y no corren intereses.'),
            _q('¿Qué día cuenta como el de la notificación?', 'lpac43',
               'Si es electrónica, el día en que la abres. Si no la abres en los diez días naturales siguientes a que esté disponible, se da por rechazada y el '
               'expediente sigue como si la hubieras recibido.'),
            _q('¿Cómo se cuentan los días?', 'lpac30',
               'Los 15 días son hábiles: sin sábados, domingos ni festivos, tampoco los de tu comunidad y tu municipio. El mes va de fecha a fecha. Agosto cuenta como '
               'cualquier otro mes.')]],
        _NOTA]}


def grupo():
    """Los dos temas de la Ayuda, en la parte del SII (ayuda.guia). La sección los enseña también."""
    return {'grupo': 'Sanciones', 'parte': 'sii', 'temas': [_COMO, _LLEGA]}
