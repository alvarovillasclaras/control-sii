"""Control SII ya montado con una sociedad inventada: su SII y su libro de IVA, con el formato de un programa contable que ya se ha comparado una vez. Lo usan varias pruebas."""
import os

import libros_erp as B
from controlsii import comparar as CMP
from controlsii import config as C
from controlsii import equipo as E
from controlsii import extraer as X
from controlsii import ui
from formatos_erp import FORMATOS
from sii_comun import escribir_csv, num_factura_norm
from sii_consolidado import CAB_EMI_IVA

SOC, MES = B.SOC['nif'], '2026/11'


def sin_preguntas(monkeypatch):
    """La comparación, aceptando lo que propone (como quien pulsa Intro)."""
    monkeypatch.setattr(ui, 'si_no', lambda q, d=True: False if q.startswith('¿Abro') else d)
    monkeypatch.setattr(ui, 'elegir', lambda q, o, d=1, grupos=None: d - 1)
    for k in ('texto', 'info', 'aviso', 'ok', 'tabla', 'titulo'):
        monkeypatch.setattr(ui, k, lambda *a, **kw: None)


def montar(tmp_path, monkeypatch, clave='netsuite', facturas=None, compara=True, sociedades=None):
    """Control SII con el SII y el libro de libros_erp.FACTURAS, con el formato de un programa que ya ha comparado una vez."""
    facturas = B.FACTURAS if facturas is None else facturas
    monkeypatch.setenv('SII_CONFIG', str(tmp_path / 'config.json'))
    monkeypatch.setenv('CONTROLSII_SIN_VENTANAS', '1')
    monkeypatch.setattr(E, 'quien', lambda: {'pc': 'PC-ANA', 'usuario': 'Ana'})
    sin_preguntas(monkeypatch)
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'Control SII')
    cfg['sociedades'] = sociedades or [dict(B.SOC)]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    os.makedirs(cfg['rutas']['logs'], exist_ok=True)
    C.guardar(cfg)
    cons = B.escribir_sii(cfg['rutas']['descargas_aeat'], [(B.SOC, facturas)])
    escribir_csv(os.path.join(cons, X.FICHEROS['emitidas'][1]), CAB_EMI_IVA, [
        [str({'ID': f['id'], 'NIF_Titular': SOC, 'Ejercicio': f['fexp'].year, 'Periodo': '%02d' % f['fexp'].month, 'Num_Factura': f['num'],
              'Num_Factura_Norm': num_factura_norm(f['num']), 'Tipo_IVA': l[0], 'Base': '%.2f' % l[1], 'Cuota': '%.2f' % l[2],
              'Tipo_Recargo': l[3] or '', 'Cuota_Recargo': '%.2f' % l[4]}.get(c, '')) for c in CAB_EMI_IVA]
        for f in facturas if f['libro'] == 'E' and f['sii'] != 'no' for l in f['lineas']])
    carpeta = os.path.join(cfg['rutas']['libros_contables'], B.SOC['carpeta'])
    os.makedirs(carpeta, exist_ok=True)
    libro = [f for f in facturas if f['sii'] != 'solo']
    B.volcar(dict(FORMATOS[clave], _compras=[f for f in libro if f['libro'] == 'R']), carpeta, libro)
    if compara:
        CMP.ejecutar(cfg, hoy=B.HOY)
    return C.cargar(), cons
