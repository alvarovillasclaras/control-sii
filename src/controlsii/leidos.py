"""Los libros de IVA de «2. Libros contables», ya leídos: qué se sabe de cada fichero, sus facturas y de qué programa contable es cada formato.

Solo se leen los formatos que ya se conocen: aquí no se pregunta nada. Lo usan «Equivalencias» y los módulos que calculan impuestos con el libro.
De qué programa es cada formato se guarda en <carpeta de datos>/.control-sii/iva.json, junto a lo que pongan ahí esos módulos, que no se toca.
"""
import json
import os
import threading

from controlsii import config as C
from controlsii import equipo as E
from controlsii import libros as L

FICHERO = 'iva.json'
_cerrojo, _leido = threading.RLock(), {}


def _ficheros(cfg):
    raiz = (cfg.get('rutas') or {}).get('libros_contables') or ''
    return [(s, f) for s in cfg.get('sociedades') or [] for f in L.ficheros_sociedad(os.path.join(raiz, s['carpeta']))] + [
        (None, f) for f in L.ficheros_sociedad(raiz)]


def _firma(cfg, ficheros):
    """Lo que cambia cómo se lee un libro: él, los formatos aprendidos, las sociedades y lo descargado (dice de quién es cada nombre)."""
    from controlsii import extraer as X
    cons = X.carpeta_consolidado(cfg)
    return (tuple((r, X.firma(r)) for _, r in ficheros), X.firma(L._ruta_perfiles()), X.firma(L._ruta_libros_fichero()),
            tuple((s['nif'], s['nombre'], s['carpeta']) for s in cfg.get('sociedades') or []),
            tuple((f, X.firma(os.path.join(cons, f))) for fs in (X.FICHEROS['emitidas'], X.FICHEROS['recibidas']) for f in fs))


def leer(cfg):
    """Las facturas de los libros de IVA, con el código de impuesto de cada línea, su mes («mes») y si es un abono. Solo de los
    formatos ya conocidos: aquí no se pregunta nada. Devuelve {'facturas', 'avisos', 'nuevos' (los ficheros que no se han podido
    leer, con la firma de su «formato» si se entiende), 'formatos' (qué se sabe de cada fichero, para «Equivalencias»)}. Se guarda
    en memoria hasta que cambie algún fichero."""
    ficheros = _ficheros(cfg)
    firma = _firma(cfg, ficheros)
    with _cerrojo:
        if _leido.get('firma') != firma:
            _leido.update(firma=None, datos=dict(_leer(cfg, ficheros), firma=firma))
            _leido['firma'] = firma
        return _leido['datos']


def _propuesto(ruta, hoja, sii):
    """Un formato que todavía no se sabe leer, con lo que se propone para él; None si no se entiende ni la fila de títulos."""
    try:
        fmt = L.Formato(ruta, hoja)
    except Exception:  # noqa: BLE001 - el motivo ya lo ha dicho preparar_fichero
        return None
    fmt.mapa_libro.update({L.norm_txt(v): x[0] for v, x in fmt.segun_el_sii('libro', sii.indice()).items() if v})
    return fmt


def _leer(cfg, ficheros):
    from controlsii import comparar as CMP
    from controlsii import equivalencias as Q
    sociedades, facturas, avisos, nuevos, formatos = cfg['sociedades'], [], [], [], []
    sii = CMP._Sii(cfg['rutas']['descargas_aeat'])
    vistas, repetidas, dicen = {}, 0, set()
    for s, ruta in ficheros:
        for hoja in L.hojas_con_libros(ruta):
            nombre = os.path.basename(ruta) + (' · ' + hoja if hoja else '')
            fmt, libro = CMP.preparar_fichero(ruta, False, sii, hoja)
            motivo = (libro or 'no se entiende') if fmt is None else ''
            if motivo:
                fmt = _propuesto(ruta, hoja, sii)
                if fmt is None:
                    nuevos.append({'fichero': nombre, 'motivo': motivo, 'formato': ''})
                    continue
                libro = fmt.libro_detectado(sii.indice)
            de_grupo = 'sociedad' in fmt.columnas
            if de_grupo:
                fmt.asignar_sociedades(sociedades, sii.indice)
            destino = [s] if s else sociedades if de_grupo or len(sociedades) == 1 else []
            x = Q.describir(fmt, libro, nombre, destino[0]['nif'] if destino and (s or not de_grupo) else '')
            formatos.append(x)
            if motivo:
                nuevos.append({'fichero': nombre, 'motivo': motivo, 'formato': fmt.firma})
                continue
            if not destino:
                avisos.append('%s no está en la carpeta de ninguna sociedad ni dice de cuál es: muévelo a la suya' % nombre)
            if any(abono for _, _, abono in x['documentos'].values()) or any(fmt.abonos.values()):
                dicen.add(fmt.firma)  # sus documentos distinguen los abonos
            for soc in destino:
                for f in L.extraer(fmt, libro, soc, con_partes=True)[0]:
                    if not f['mes'] or not f['partes']:
                        continue
                    f['formato'], f['abono'] = fmt.firma, L.es_abono(fmt, f['documento'])
                    k = (f['nif_tit'], f['libro'], f['norm'], f['nif'], f['mes'], f['base'], f['cuota'])
                    if vistas.setdefault(k, (ruta, hoja)) != (ruta, hoja):
                        repetidas += 1  # el mismo libro dejado dos veces: el del año y el del mes
                        continue
                    facturas.append(f)
    if repetidas:
        avisos.append('%d facturas están en dos ficheros: cuentan una sola vez.' % repetidas)
    facturas, _ = L.quitar_autorrepercutidas(facturas)
    for i, f in enumerate(facturas):
        f['id'] = i
        if f['formato'] not in dicen:
            f['abono'] = None  # si el libro no lo dice, en codigos(), con el SII
    return {'facturas': facturas, 'avisos': avisos, 'nuevos': nuevos, 'formatos': formatos}


def programas(d, g):
    """Los programas contables de unos libros ya leídos (leer), con lo que haya guardado de ellos (guardado)."""
    from controlsii import equivalencias as Q
    return Q.agrupar(d['formatos'], g['programas'])


# ------------------------------------------------------------------ lo que se guarda
def guardado(cfg):
    """Lo que hay en el fichero, entero, con sus programas en «programas»: {id: …} (equivalencias.agrupar). Si está pero no se puede leer, ValueError: así nunca
    se escribe encima."""
    try:
        with open(E.ruta(cfg, FICHERO), encoding='utf-8-sig') as f:
            d = json.load(f)
    except FileNotFoundError:
        d = {}
    except ValueError:
        d = None
    if not isinstance(d, dict) or not isinstance(d.get('programas', {}), dict):
        raise ValueError('No se puede leer el fichero de los libros de IVA, así que no se cambia. Está en «%s».' % E.ruta(cfg, FICHERO))
    return dict(d, programas={k: v for k, v in d.get('programas', {}).items() if isinstance(v, dict)})


def guardar_programas(cfg, programas_):
    C.escribir_json(E.ruta(cfg, FICHERO), dict({'version': 2}, **dict(guardado(cfg), programas=programas_)))
