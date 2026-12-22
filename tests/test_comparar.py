"""«Comparar con mi contabilidad» con el listado de un grupo sacado de NetSuite en español (inventado). Lo que el programa
propone la primera vez tiene que ser lo correcto, y lo que se guardó mal con una versión anterior, poder corregirse."""
import csv
import json
import os
from datetime import date

import pytest

import libros_erp as B
from controlsii import comparar as CMP
from controlsii import config as C
from controlsii import libros as L
from controlsii import ui

NORTE = {'nif': B.cif('B', '0010011'), 'nombre': 'ENERGIAS DEL NORTE SL', 'carpeta': '01. ENERGIAS DEL NORTE'}
ESTE = {'nif': B.cif('B', '0010012'), 'nombre': 'SERVICIOS DEL ESTE SL', 'carpeta': '02. SERVICIOS DEL ESTE'}
# en la contabilidad, Este se llama de otra forma, y hay otra sociedad que no está en el SII
EN_EL_LIBRO = {NORTE['nif']: 'ENERGIAS DEL NORTE, S.L.U.', ESTE['nif']: 'TALLERES VERDEMAR, S.L.U.'}
AJENA = 'CONSULTORA AJENA, S.L.'
TIPO = {'E': ('Factura de venta', 'Nota de crédito'), 'R': ('Factura', 'Crédito de factura')}
REVISAR = '¿Quieres revisar cómo se lee el libro (qué es cada columna)?'


def _f(libro, num, mes, dia, base):
    return B.factura(num, libro, '', num, date(2026, mes, dia), B.HIPER if libro == 'E' else B.EBRO,
                     [(21, base, round(base * 0.21, 2))], clase='abono' if base < 0 else 'normal')


GRUPO = [(NORTE, [_f('E', 'N-1', 10, 5, 1000), _f('E', 'N-2', 10, 8, 800), _f('E', 'NC-1', 10, 9, -200),
                  _f('R', 'P-1', 10, 6, 300), _f('R', 'P-2', 10, 7, 450), _f('R', 'PC-1', 10, 20, -50),
                  _f('E', 'N-3', 11, 4, 700), _f('R', 'P-4', 11, 10, 90)]),
         (ESTE, [_f('R', 'P-3', 10, 14, 120)])]  # solo una factura, y en octubre
BIEN = {'facturas': 9, 'ok': 9, 'importe_distinto': 0, 'pendientes_en_plazo': 0, 'fuera_de_plazo': 0, 'solo_en_sii': 0,
        'proveedores_no_tenemos': 2, 'proveedores_posteriores': 1}


def _eur(x):
    return ('-' if x < 0 else '') + '€' + '{:,.2f}'.format(abs(x)).replace(',', ' ').replace('.', ',')


def _libros(carpeta):
    """Un fichero por mes con todas las sociedades, las compras en negativo y una fila de total."""
    for mes in (10, 11):
        filas = [['Tipo Transacción', 'Codigo IVA', 'Fecha Contable', 'Subsidiaria', 'Documento', 'Entidad', 'NIF',
                  'Base Imponible', 'Cuota Impuesto', 'Total Transacción', 'Importe Cuota CE']]
        todas = [(EN_EL_LIBRO[s['nif']], f) for s, fs in GRUPO for f in fs] + [(AJENA, _f('R', 'X-1', 10, 15, 60))]
        for nombre, f in todas:
            if f['fexp'].month == mes:
                signo = -1 if f['libro'] == 'R' else 1
                filas.append([TIPO[f['libro']][f['clase'] == 'abono'], '21 ES', f['fexp'].strftime('%d/%m/%Y'), nombre,
                              f['num'], f['nombre'], f['nif']] + [_eur(signo * f[k]) for k in ('base', 'cuota', 'total')] + ['€0,00'])
        filas.append(['Total'] + [''] * 6 + ['€0,00'] * 4)
        with open(os.path.join(carpeta, 'LE 2026-%02d.csv' % mes), 'w', encoding='utf-8', newline='') as fh:
            fh.write('GRUPO DEL NORTE\nLibro de IVA\n\n')
            csv.writer(fh).writerows(filas)


def _proveedores(cons):
    """Lo que han declarado los proveedores y no está en el SII."""
    from sii_comun import escribir_csv
    from sii_proveedores import CAB, FICHERO
    filas = []
    for soc, num, fecha, total in ((NORTE, 'Q-1', '2026-10-21', 77.77),
                                   (ESTE, 'Q-2', '2026-11-12', 88.88),   # el libro de noviembre no trae nada de Este
                                   (NORTE, 'Q-3', '2026-12-02', 99.99)):  # y el de diciembre aún no está
        filas.append(dict.fromkeys(CAB, ''))
        filas[-1].update(NIF_Titular=soc['nif'], Ejercicio_Imputacion='2026', Periodo_Imputacion=fecha[5:7],
                         NIF_Proveedor=B.EBRO[1], Proveedor=B.EBRO[0], Num_Factura=num, Num_Factura_Norm=L.num_factura_norm(num),
                         Fecha_Expedicion=fecha, Tipo_Factura='F1', Total=str(total), Estado_Cuadre='No contrastada')
    escribir_csv(os.path.join(cons, FICHERO), CAB, [[f[c] for c in CAB] for f in filas])


class Persona:
    """Quien contesta: acepta lo que se le propone, salvo lo que diga «respuestas» {pregunta: respuesta}."""

    def __init__(self, monkeypatch):
        self.preguntas, self.dicho, self.respuestas = [], [], {}
        monkeypatch.setattr(ui, 'si_no', lambda p, defecto=True: self.contesta(p, defecto and not p.startswith('¿Abro')))
        monkeypatch.setattr(ui, 'elegir', lambda p, opciones, defecto=1, grupos=None: self.contesta(p, defecto - 1))
        for k in ('info', 'aviso', 'error'):
            monkeypatch.setattr(ui, k, self.dicho.append)

    def contesta(self, pregunta, defecto):
        self.preguntas.append(pregunta)
        return self.respuestas.get(pregunta, defecto)


@pytest.fixture
def cfg(tmp_path):
    cfg = C.nueva()
    cfg['carpeta_datos'] = str(tmp_path / 'Control SII')
    cfg['sociedades'] = [dict(NORTE), dict(ESTE)]
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = str(tmp_path / 'logs')
    return cfg


@pytest.fixture
def grupo(cfg):
    _proveedores(B.escribir_sii(cfg['rutas']['descargas_aeat'], GRUPO))
    _libros(cfg['rutas']['libros_contables'])
    return cfg


@pytest.fixture
def persona(monkeypatch):
    return Persona(monkeypatch)


def _totales():
    return {k: CMP.ultimo['totales'][k] for k in BIEN}


def _perfil(cambios=None):
    """El formato guardado (solo hay uno); con cambios, los guarda."""
    (firma, perfil), = L.cargar_perfiles().items()
    if cambios:
        cambios(perfil)
        L.guardar_perfil(firma, perfil)
    return perfil


def _avisos():
    return [a for f in CMP.ultimo['ficheros'] for a in f['avisos']]


def test_la_primera_vez_basta_con_aceptar_lo_que_propone(grupo, persona):
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0
    assert _totales() == BIEN
    # solo se pregunta de quién es la sociedad que no está en el SII; las demás las reconoce, también la que tiene otro nombre
    assert persona.preguntas == ['¿Están bien las columnas?', '¿Es correcto?',
                                 '¿Quieres revisar también los que ya tienen sociedad?', '«%s» es…' % AJENA, '¿Abro el informe?']
    assert any('Factura → recibidas' in t and '3 de sus 4 facturas están ahí en el SII' in t for t in persona.dicho)
    assert [x['numero'] for x in CMP.ultimo['incidencias']] == ['Q-1', 'Q-2']  # la de diciembre no cuenta: es posterior al libro
    assert _perfil()['valores_libro'] == {'factura': 'R', 'credito de factura': 'R', 'nota de credito': 'E'}
    assert _perfil()['valores_sociedad'][L.norm_txt(EN_EL_LIBRO[ESTE['nif']])] == ESTE['nif']

    persona.preguntas.clear()
    assert CMP.ejecutar(grupo, programada=True, hoy=B.HOY) == 0
    assert _totales() == BIEN and persona.preguntas == [] and not any('se guardó' in a for a in _avisos())


def test_lo_leido_va_en_una_linea_por_libro(grupo, persona):
    """No una por libro y sociedad: con los libros de un grupo eran más de cien y no dejaban ver el resultado."""
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0
    assert [t for t in persona.dicho if t.startswith('LE 2026') and t.endswith('facturas')] == [
        'LE 2026-10.csv · Las dos (según una columna) · 2 sociedades · 7 facturas',
        'LE 2026-11.csv · Las dos (según una columna) · ENERGIAS DEL NORTE SL · 2 facturas']
    assert sum('vienen en negativo' in t for t in persona.dicho) == 1  # el mismo aviso, una vez
    # el detalle de cada sociedad sigue en el informe
    assert [(f['fichero'], f['facturas']) for f in CMP.ultimo['ficheros']] == [
        ('LE 2026-10.csv', 6), ('LE 2026-10.csv', 1), ('LE 2026-11.csv', 2)]


def test_como_se_dice_lo_leido(persona):
    vistos = {'ya dicho'}
    uno, dos = dict(NORTE), dict(ESTE)
    CMP._decir_leido('libro [red].xlsx', 'Emitidas', [(uno, 1, [])], vistos, False)
    CMP._decir_leido('grupo.xlsx', 'Recibidas', [(uno, 1200, ['de las dos', 'ya dicho']), (dos, 34, ['de las dos', 'solo de esta'])],
                     vistos, True)
    CMP._decir_leido('otro.xlsx', 'Emitidas', [(uno, 2, ['aviso %d' % i for i in range(7)])], vistos, True)
    assert persona.dicho == [
        'libro \\[red].xlsx · Emitidas · 1 factura',
        'grupo.xlsx · Recibidas · 2 sociedades · 1.234 facturas', '   de las dos', '   SERVICIOS DEL ESTE SL: solo de esta',
        'otro.xlsx · Emitidas · ENERGIAS DEL NORTE SL · 2 facturas'] + ['   aviso %d' % i for i in range(5)] + [
        '   Y 2 avisos más de este libro: están en la hoja «Libros leídos» del informe.']


def test_un_libro_sin_facturas_de_mis_sociedades_se_dice(grupo, persona):
    otra = {'nif': B.cif('B', '0010013'), 'nombre': 'SOCIEDAD NUEVA SL', 'carpeta': '03. SOCIEDAD NUEVA'}
    tercera = {'nif': B.cif('B', '0010014'), 'nombre': 'OTRA NUEVA SL', 'carpeta': '04. OTRA NUEVA'}
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0  # el formato ya es conocido
    grupo['sociedades'] = [otra, tercera]
    persona.dicho.clear()
    CMP.ejecutar(grupo, programada=True, hoy=B.HOY)
    assert 'LE 2026-10.csv: no tiene ninguna factura de tus sociedades.' in persona.dicho


def test_si_la_persona_dice_que_no_se_le_pregunta_cada_uno(grupo, persona):
    persona.respuestas = {'¿Es correcto?': False}
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0
    assert _totales() == BIEN  # y cada pregunta propone ya la respuesta correcta
    assert {'«Factura» (4 filas) es…', '«Crédito de factura» (1 filas) es…', '«Nota de crédito» (1 filas) es…'} <= set(persona.preguntas)


def _mal(perfil):
    """Lo que quedaba guardado al aceptar lo que proponían las versiones anteriores."""
    perfil['valores_libro'] = {'factura': 'E', 'credito de factura': 'E', 'nota de credito': 'E'}
    perfil['valores_sociedad'][L.norm_txt(EN_EL_LIBRO[ESTE['nif']])] = '-'


def test_lo_que_se_guardo_mal_se_avisa_y_se_corrige(grupo, persona):
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0
    _perfil(_mal)
    persona.preguntas.clear()
    # sin nadie delante no lo cambia: lo dice en el informe
    assert CMP.ejecutar(grupo, programada=True, hoy=B.HOY) == 0
    avisos = _avisos()
    assert '«Factura» se guardó como emitidas, pero 3 de sus 4 facturas están en las recibidas del SII: compara desde el ' \
           'menú para corregirlo.' in avisos
    assert any('se guardó como que no es de tus sociedades, pero su única factura está en el SII de SERVICIOS DEL ESTE SL' in a
               for a in avisos)
    assert len(avisos) == len(set(avisos)) and persona.preguntas == [] and _perfil()['valores_libro']['factura'] == 'E'
    # al comparar desde el menú propone corregirlo, y ya no vuelve a preguntar
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0
    assert persona.preguntas == ['¿Lo corrijo?'] * 3 + ['¿Abro el informe?'] and _totales() == BIEN
    persona.preguntas.clear()
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0
    assert persona.preguntas == ['¿Abro el informe?'] and _totales() == BIEN


def test_un_tipo_nuevo_en_un_formato_guardado_se_lee_sin_nadie_delante(grupo, persona):
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0
    _perfil(lambda p: p['valores_libro'].pop('nota de credito'))
    for f in os.listdir(grupo['rutas']['libros_contables']):  # que no parezca NetSuite: solo lo sabe el SII
        ruta = os.path.join(grupo['rutas']['libros_contables'], f)
        if f.endswith('.csv'):
            with open(ruta, encoding='utf-8') as fh:
                t = fh.read()
            with open(ruta, 'w', encoding='utf-8', newline='') as fh:
                fh.write(t.replace('Nota de crédito', 'Devolución'))
    persona.preguntas.clear()
    assert CMP.ejecutar(grupo, programada=True, hoy=B.HOY) == 0
    assert _totales() == BIEN and persona.preguntas == [] and 'devolucion' not in _perfil()['valores_libro']


def _listado(cfg, soc, nombre, facturas):
    """Un listado que no dice en ningún sitio si es de emitidas o de recibidas, con una columna de más."""
    carpeta = os.path.join(cfg['rutas']['libros_contables'], soc['carpeta'])
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, nombre), 'w', encoding='utf-8', newline='') as fh:
        csv.writer(fh, delimiter=';').writerows([['Número', 'Fecha', 'NIF', 'Nombre', 'Base', 'IVA', 'Total', 'Aduana']] + [
            [f['num'], f['fexp'].strftime('%d/%m/%Y'), f['nif'], f['nombre']] + ['%.2f' % f[k] for k in ('base', 'cuota', 'total')]
            + ['0.00'] for f in facturas])


def test_un_libro_que_no_dice_cual_es_se_busca_en_el_sii(cfg, persona):
    compras = [_f('R', 'P-%d' % i, 11, 2 + i, 100 + i) for i in range(5)]
    ventas = [_f('E', 'V-%d' % i, 11, 2 + i, 200 + i) for i in range(5)]
    B.escribir_sii(cfg['rutas']['descargas_aeat'], [(NORTE, compras + ventas)])
    _listado(cfg, NORTE, 'listado 1.csv', compras)
    _listado(cfg, NORTE, 'listado 2.csv', ventas)  # el mismo formato: no se lee como el primero, sino como lo que es
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0
    assert _totales()['facturas'] == _totales()['ok'] == 10
    assert persona.preguntas == ['¿Están bien las columnas?', '¿Qué libro es?', '¿Abro el informe?']


def test_un_fichero_guardado_como_el_libro_que_no_es_se_corrige(cfg, persona):
    compras = [_f('R', 'P-%d' % i, 11, 2 + i, 100 + i) for i in range(5)]
    B.escribir_sii(cfg['rutas']['descargas_aeat'], [(NORTE, compras)])
    _listado(cfg, NORTE, 'listado 1.csv', compras)
    persona.respuestas = {'¿Qué libro es?': 0}  # «Facturas emitidas», y son recibidas
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0 and _totales()['fuera_de_plazo'] == 5
    assert CMP.ejecutar(cfg, programada=True, hoy=B.HOY) == 0
    assert '«listado 1.csv» se guardó como emitidas, pero sus 5 facturas están en las recibidas del SII: compara desde el ' \
           'menú para corregirlo.' in _avisos()
    persona.preguntas.clear()
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0
    assert persona.preguntas == ['¿Lo corrijo?', '¿Abro el informe?'] and _totales()['ok'] == 5
    assert CMP.ejecutar(cfg, programada=True, hoy=B.HOY) == 0
    assert _totales()['ok'] == 5 and not any('se guardó' in a for a in _avisos())


def test_si_casi_nada_cuadra_ofrece_revisar_las_columnas(cfg, persona, monkeypatch):
    ventas = [_f('E', 'V-%d' % i, 11, 2 + i % 20, 200 + i) for i in range(25)]
    B.escribir_sii(cfg['rutas']['descargas_aeat'], [(NORTE, ventas)])
    _listado(cfg, NORTE, 'ventas.csv', ventas)
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0 and _totales()['ok'] == 25 and REVISAR not in persona.preguntas
    _perfil(lambda p: p['columnas'].update(cuota=['Aduana']))  # como si la persona se hubiera equivocado de columna

    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0  # propone revisarlo, pero por defecto sigue
    assert REVISAR in persona.preguntas and _totales()['importe_distinto'] == 25
    assert any('25 de las 25 facturas de ENERGIAS DEL NORTE SL que están en el SII tienen allí otro importe' in a for a in _avisos())

    monkeypatch.setattr(CMP, '_corregir_columnas', lambda fmt: fmt.columnas.update(cuota=[fmt.cabecera.index('IVA')]))
    persona.respuestas = {REVISAR: True, '¿Están bien las columnas?': False}
    persona.preguntas.clear()
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 0
    assert _totales()['ok'] == 25 and persona.preguntas.count('¿Están bien las columnas?') == 1
    assert _perfil()['columnas']['cuota'] == ['IVA']


def test_sin_nada_descargado_no_pregunta(cfg, persona):
    _libros(cfg['rutas']['libros_contables'])
    assert CMP.ejecutar(cfg, hoy=B.HOY) == 2
    assert persona.preguntas == [] and any('Descarga primero de Hacienda' in t for t in persona.dicho)


def test_el_resumen_guardado_lleva_las_posteriores_al_libro(grupo, persona):
    assert CMP.ejecutar(grupo, hoy=B.HOY) == 0
    with open(os.path.join(grupo['rutas']['logs'], 'ultimo_cruce.json'), encoding='utf-8') as fh:
        d = json.load(fh)
    assert d['totales']['proveedores_posteriores'] == 1 and d['totales']['importe_proveedores_no_tenemos'] == 166.65
    import openpyxl
    ws = openpyxl.load_workbook(d['excel'])['Proveedores']
    filas = [[c.value for c in f] for f in ws.iter_rows(min_row=7, min_col=2)]
    assert [(f[3], f[7]) for f in filas if f[3]] == [('Q-1', 'NO LA TENEMOS'), ('Q-2', 'NO LA TENEMOS'), ('Q-3', 'Posterior al libro')]
