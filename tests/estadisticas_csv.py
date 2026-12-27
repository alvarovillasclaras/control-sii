"""Las estadísticas calculadas leyendo el CSV del consolidado entero, sin el índice local: la referencia con la que se
comparan las que enseña la ventana, que salen del índice (indice.filas_estadisticas)."""
import os

from controlsii import estadisticas as S
from controlsii import extraer as X


def facturas(dir_cons, libro):
    """Las de un libro ('emitidas' o 'recibidas') con lo que necesitan las estadísticas."""
    cab, ix, filas = X._leer(os.path.join(dir_cons, X.FICHEROS[libro][0]))
    return [r for r in map(S._lector(dir_cons, libro, cab, ix), filas) if r and r['periodo']]


def tupla(libro, r):
    """Una de facturas() con los campos de S.CAMPOS, como la espera calcular_filas. En las emitidas, el registro contable, la
    ISP y lo deducible van vacíos, igual que los da el índice."""
    recibida = libro == 'recibidas'
    return (r['nif_soc'], r['sociedad'], S._iso(r['periodo']), S._iso(r['expedicion']), S._iso(r['presentacion']),
            S._iso(r['registro']) if recibida else None, r['num'], r['nif'], r['nombre'], r['base'], r['cuota'], r['total'], r['recargo'],
            r['isp'] if recibida else 0.0, r['deducible'] if recibida else 0.0, r['estado'], r['anulada'], r['cuadre'], r['tipo'],
            False if recibida else r['tercero'])


def calcular(dir_cons, desde, hasta, **k):
    return S.calcular_filas(*([tupla(l, r) for r in facturas(dir_cons, l)] for l in ('emitidas', 'recibidas')), desde, hasta, **k)


def retraso(libro, r, festivos):
    """(fuera de plazo, días hábiles, motivo) de una de facturas(), o None si no se sabe cuándo se presentó."""
    return S._Plazos(festivos).retraso(*S._del_plazo(libro, r))
