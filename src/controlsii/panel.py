"""Lo que enseña el Inicio de la ventana: hasta dónde está descargada cada sociedad, las cifras de los últimos doce meses
y, sobre todo, lo que hay que revisar.

Todo sale de lo que ya está en este ordenador: el índice de las facturas (indice.py), las estadísticas (estadisticas.py)
y los resúmenes de la última descarga y de la última comparación. No consulta a Hacienda.
"""
from datetime import date, timedelta

from rich.text import Text

from controlsii import descarga as D
from controlsii.textos import lista, mayuscula, miles, plural

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre',
         'diciembre']
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
CIERRE = 16       # un mes se cierra el día 16 del siguiente (como sii_comun.periodo_cierre)
DIAS_VIEJA = 8    # desde aquí, la última descarga ya es antigua: con la semanal nunca pasan más de 7 días
GRAVEDAD = {'p-mal': 0, 'p-aviso': 1, 'p-curso': 2, 'p-gris': 3}


# ------------------------------------------------------------------ meses
def _mes(y, m, mas=0):
    n = y * 12 + m - 1 + mas
    return n // 12, n % 12 + 1


def _txt(y, m):
    return '%d/%02d' % (y, m)


def ventana(hoy, n=12):
    """Los últimos n meses, hasta el de hoy: ['2026/01', …, '2026/12']. No es el año en curso: en enero se siguen viendo
    los meses que toca descargar entonces."""
    return [_txt(*_mes(hoy.year, hoy.month, k)) for k in range(1 - n, 1)]


def ultimo_cerrable(hoy):
    """El último mes que ya se puede tener cerrado: el anterior desde el día 16, o el de antes si aún no ha llegado."""
    return _txt(*_mes(hoy.year, hoy.month, -1 if hoy.day >= CIERRE else -2))


def primer_dia(periodo, mas=0):
    return date(*_mes(int(periodo[:4]), int(periodo[5:7]), mas), 1)


def ultimo_dia(periodo):
    return primer_dia(periodo, 1) - timedelta(days=1)


# ------------------------------------------------------------------ textos
def _plano(markup):
    return Text.from_markup(str(markup)).plain


def _primera(texto):
    """La primera frase de un aviso, sin el punto: en el Inicio basta con qué ha pasado; el resto, en su pantalla."""
    return str(texto).split('. ')[0].rstrip('.')


def cuando(d, ahora):
    """'hoy a las 18:00', 'mañana a las 09:00', 'el lunes a las 09:00' (en menos de una semana) o 'el 17/01 a las 09:00'."""
    dias = (d.date() - ahora.date()).days
    dia = ('hoy' if dias == 0 else 'mañana' if dias == 1 else 'el ' + DIAS[d.weekday()] if dias < 7
           else 'el ' + d.strftime('%d/%m'))
    return '%s a las %s' % (dia, d.strftime('%H:%M'))


# ------------------------------------------------------------------ última descarga
def nuevas(res):
    """Cuántas facturas trajo la última descarga que no estaban: la diferencia de cada periodo con lo que había."""
    n = 0
    for s in (res or {}).get('sociedades') or []:
        for p in s.get('periodos') or []:
            try:
                n += max(0, int(p.get('registros') or 0) - int(p.get('registros_antes') or 0))
            except (TypeError, ValueError):
                pass
    return n


# ------------------------------------------------------------------ lo que hay que revisar
def _de_la_descarga(res, dias, consulta):
    """Los avisos de la última descarga (los mismos que enseña al terminar), y si no la hay o ya es antigua."""
    ir = None if consulta else 'descargar'
    if not res:
        return [{'clase': 'p-aviso', 'texto': 'Aún no se ha descargado nada', 'ir': ir,
                 'detalle': 'La primera descarga tarda unos minutos por sociedad'}]
    out, socs = [], res.get('sociedades') or []
    if res.get('error_general'):
        motivo = _primera(str(res['error_general']).replace('Descarga detenida: ', '', 1))
        out.append({'clase': 'p-mal', 'texto': 'La última descarga no se completó', 'detalle': mayuscula(motivo),
                    'ir': ir})
    for frases, ss in D.agrupar(socs):
        estados = {x.get('estado') for x in ss}
        if estados == {'NO ESTA EN EL SII'} or (res.get('detenida') and estados == {'SIN CONEXION'}):
            continue  # la primera no es un fallo; la segunda ya la cuenta el error de arriba
        mas = '' if len(frases) == 1 else ' (y %s)' % plural(len(frases) - 1, 'aviso más', 'avisos más')
        out.append({'clase': 'p-mal' if estados & {'ERROR', 'SIN CONEXION', 'SIN CERTIFICADO'} else 'p-aviso',
                    'texto': '%s: %s en la última descarga' % (D.quienes(ss, len(socs)), 'aviso' if len(frases) == 1
                                                               and len(ss) == 1 else 'avisos'),
                    'detalle': _primera(_plano(frases[0])) + mas, 'ir': ir})
    if dias is not None and dias >= DIAS_VIEJA:
        out.append({'clase': 'p-aviso', 'texto': 'La última descarga es de hace %d días' % dias, 'ir': ir,
                    'detalle': 'Lo que ha llegado al SII desde entonces no se ve aquí'})
    return out


def _sin_meses(tiras, ya, consulta):
    """Las sociedades a las que les falta algún mes que ya se puede cerrar. ya: las que ya salen por sus avisos."""
    faltan = [t for t in tiras if t.get('faltan') and t['nombre'] not in ya]
    if not faltan:
        return []
    ir = None if consulta else 'descargar'
    if len(faltan) == 1:
        t = faltan[0]
        meses = [c['periodo'] for c in t['celdas'] if c['estado'] == 'falta']
        return [{'clase': 'p-aviso', 'ir': ir, 'texto': '%s: %s por descargar' % (
            t['nombre'], plural(t['faltan'], 'mes', 'meses')), 'detalle': lista(meses)}]
    return [{'clase': 'p-aviso', 'ir': ir, 'texto': '%d sociedades con meses por descargar' % len(faltan),
             'detalle': lista(['%s (%d)' % (t['nombre'], t['faltan']) for t in faltan])}]


def _de_la_comparacion(comp):
    """Lo que la contabilidad y el SII tienen distinto, según la última comparación."""
    if not (comp or {}).get('hay'):
        return []
    t, out = comp.get('totales') or {}, []
    fecha = 'Según la comparación del %s' % comp.get('fecha')
    n = t.get('fuera_de_plazo') or 0
    if n:
        out.append({'clase': 'p-mal', 'texto': plural(n, 'factura sin enviar, fuera de plazo',
                                                  'facturas sin enviar, fuera de plazo'),
                    'detalle': fecha, 'ir': 'comparar', 'filtro': 'fuera_de_plazo'})
    partes = [(t.get('importe_distinto') or 0, 'con importe distinto', 'importe_distinto'),
              (t.get('solo_en_sii') or 0, 'solo en el SII', 'solo_en_sii'),
              (t.get('proveedores_no_tenemos') or 0, 'de proveedores que no tienes', 'proveedores_no_tenemos')]
    partes = [p for p in partes if p[0]]
    n = sum(p[0] for p in partes)
    if n:
        out.append({'clase': 'p-aviso', 'texto': plural(n, 'factura que no cuadra con tu contabilidad',
                                                    'facturas que no cuadran con tu contabilidad'),
                    'detalle': lista(['%s %s' % (miles(k), que) for k, que, _ in partes]), 'ir': 'comparar',
                    'filtro': partes[0][2] if len(partes) == 1 else 'todas'})
    n = t.get('pendientes_en_plazo') or 0
    if n:
        out.append({'clase': 'p-curso', 'texto': plural(n, 'factura por enviar, aún en plazo',
                                                    'facturas por enviar, aún en plazo'),
                    'detalle': fecha, 'ir': 'comparar', 'filtro': 'pendientes_en_plazo'})
    return out


def _parciales(n):
    """Las que la otra parte ha declarado con algún dato distinto. n: {'emitidas': cuántas, 'recibidas': cuántas}."""
    n = {lib: k for lib, k in (n or {}).items() if k}
    if not n:
        return []
    if len(n) == 1:
        (libro, k), = n.items()
        texto = plural(k, libro[:-1] + ' parcialmente contrastada', libro + ' parcialmente contrastadas')
        detalle = 'El %s ha declarado en el SII algún dato distinto al tuyo' % (
            'cliente' if libro == 'emitidas' else 'proveedor')
    else:
        libro, texto = 'ambos', '%s facturas parcialmente contrastadas' % miles(sum(n.values()))
        detalle = 'La otra parte ha declarado algún dato distinto al tuyo: ' + lista(
            [plural(k, lib[:-1], lib) for lib, k in n.items()])
    return [{'clase': 'p-aviso', 'texto': texto, 'detalle': detalle, 'ir': 'datos', 'filtro': 'parcial', 'libro': libro}]


def _tarde(x):
    """Las que han llegado tarde al SII en los meses aún abiertos. x: lo de enviadas_tarde."""
    n = {lib: x[lib] for lib in ('emitidas', 'recibidas') if (x or {}).get(lib)}
    if not n:
        return []
    total, meses = sum(n.values()), [MESES[int(m[5:]) - 1] for m in x['meses']]
    return [{'clase': 'p-aviso', 'texto': '%s fuera de plazo %s' % (
        plural(total, 'factura enviada', 'facturas enviadas'),
        'desde ' + meses[0] if len(meses) > 2 else 'en ' + ' y '.join(meses)),
             'detalle': '%s: %s' % ('Ya está en el SII, pero llegó tarde' if total == 1 else
                                    'Ya están en el SII, pero llegaron tarde',
                                    lista([plural(k, lib[:-1], lib) for lib, k in n.items()])),
             'ir': 'datos', 'filtro': 'tarde', 'libro': 'ambos' if len(n) > 1 else next(iter(n)),
             'fechas': {'por': 'presentacion', 'desde': x['meses'][0], 'hasta': x['meses'][-1]}}]


def _peticiones_347(n):
    """Los clientes y proveedores que esperan que se les confirmen los importes del 347 (m347.sin_contestar)."""
    return [{'clase': 'p-curso', 'texto': plural(n, 'petición del 347 por contestar', 'peticiones del 347 por contestar'),
             'detalle': 'Clientes o proveedores que te han pedido confirmar importes', 'ir': 'cartas'}] if n else []


def revisar(res, tiras, comp, con_errores=0, dias=None, consulta=False, parciales=None, tarde=None, peticiones=0):
    """Lo que hay que revisar, de lo más grave a lo menos: [{clase (el color), texto, detalle, ir (la pantalla donde se
    ve, o None) y, si hace falta, filtro, libro y fechas (si no son las de los doce meses)}]. Los certificados los añade
    la ventana: los lee Windows y tarda."""
    out = _de_la_descarga(res, dias, consulta)
    ya = {str(x.get('sociedad')) for frases, ss in D.agrupar((res or {}).get('sociedades') or []) for x in ss}
    out += _sin_meses(tiras, ya, consulta) if res else []
    out += _de_la_comparacion(comp)
    if res and comp is not None and not comp.get('hay'):  # sin comparar no se sabe si falta alguna por enviar
        out.append({'clase': 'p-gris', 'ir': 'comparar', 'texto': 'Aún no se ha comparado el SII con la contabilidad'
                    if consulta else 'Aún no has comparado el SII con tu contabilidad',
                    'detalle': 'Así se ve qué falta por enviar y qué importes no coinciden'})
    if con_errores:
        out.append({'clase': 'p-aviso', 'texto': plural(con_errores, 'factura aceptada con errores',
                                                    'facturas aceptadas con errores'),
                    'detalle': 'La AEAT las tiene, pero con algún dato que hay que corregir', 'ir': 'datos',
                    'filtro': 'con_errores'})
    out += _tarde(tarde) + _parciales(parciales) + _peticiones_347(peticiones)
    return sorted(out, key=lambda x: GRAVEDAD.get(x['clase'], 9))


# ------------------------------------------------------------------ cifras
def enviadas_tarde(dir_cons, hasta, hoy):
    """Las facturas que han llegado tarde al SII desde que acabó el último mes cerrado («hasta»), sean del mes que sean:
    {'emitidas': n, 'recibidas': n, 'meses': ['2026/12']}, con los meses en los que llegó alguna. Las cifras de los doce
    meses van por periodo y solo con los cerrados: sin esto, un retraso de este mes no se vería hasta el que viene."""
    from controlsii import indice
    meses = ventana(hoy)  # como mucho, los que se ven en el Inicio
    d = max(primer_dia(hasta, 1), primer_dia(meses[0]))
    por_mes = indice.tarde_por_mes(dir_cons, d, ultimo_dia(meses[-1]))
    return dict({lib: sum(x.get(lib, 0) for x in por_mes.values()) for lib in ('emitidas', 'recibidas')},
                meses=sorted(por_mes))


def cifras(dir_cons, hasta, hoy, sociedades, festivos):
    """Las de los doce meses que acaban en «hasta» (el último cerrado): IVA por mes, plazos y cuadre; las que han llegado
    tarde después (enviadas_tarde); y, de los doce que enseña el Inicio, las facturas y el IVA de cada sociedad y mes. Si no
    hay facturas de meses cerrados, {'vacio': True} y lo demás que haya."""
    from controlsii import estadisticas as S
    from controlsii import indice
    from controlsii import sanciones as Z
    d, h = primer_dia(hasta, -11), ultimo_dia(hasta)
    meses = ventana(hoy)
    por_mes = indice.por_mes(dir_cons, min(d, primer_dia(meses[0])), max(h, ultimo_dia(meses[-1])))
    tarde = enviadas_tarde(dir_cons, hasta, hoy)
    con_datos = sorted({m for x in por_mes.values() for m in x if m <= hasta})
    if not con_datos:
        return {'vacio': True, 'por_mes': por_mes, 'tarde': tarde}
    d = max(d, primer_dia(con_datos[0]))  # sin meses vacíos delante, si se descarga desde hace menos de un año
    with indice.filas_estadisticas(dir_cons, d, h) as (emitidas, recibidas):
        r = S.calcular_filas(emitidas, recibidas, d, h, sociedades=sociedades, festivos=festivos)
    mes, pl = r['iva']['meses'], r['plazos']
    en_plazo = pl['emitidas']['en_plazo'] + pl['recibidas']['en_plazo']
    fuera = pl['emitidas']['fuera'] + pl['recibidas']['fuera']
    return {'vacio': False, 'desde': _txt(d.year, d.month), 'hasta': hasta, 'mes': MESES[h.month - 1],
            'por_mes': por_mes, 'iva': {'grafico': r['iva']['grafico'], 'total': r['iva']['total'],
                                        'ultimo': mes[-1]['resultado'],
                                        'anterior': mes[-2]['resultado'] if len(mes) > 1 else None,
                                        'mes_anterior': MESES[primer_dia(hasta, -1).month - 1]},
            'plazos': {'pct': round(en_plazo * 100.0 / (en_plazo + fuera), 1) if en_plazo + fuera else None,
                       'fuera': fuera, 'total': en_plazo + fuera, 'sancion': float(Z.del_anio(dir_cons, hoy.year, hoy)), 'anio': hoy.year},
            'tarde': tarde, 'cuadre': r['estado']['cuadre'],
            'parciales': {lib: sum(x['facturas'] for x in r['estado']['cuadre'][lib] if x['cuadre'] == S.CUADRES[1])
                          for lib in ('emitidas', 'recibidas')},
            'con_errores': sum(x['facturas'] for lib in ('emitidas', 'recibidas') for x in r['estado'][lib]
                               if x['clave'] == 'aceptadaconerrores')}
