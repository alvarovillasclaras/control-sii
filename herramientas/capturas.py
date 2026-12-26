"""Capturas de la ventana para el README, con un grupo de sociedades inventado.

    uv run python herramientas/capturas.py [pantalla ...] [--salida CARPETA] [--oscuro]

Monta en una carpeta temporal un grupo de ocho sociedades que no existen, con sus facturas del año. Sus NIF llevan el
código de provincia 00, que Hacienda no asigna. Pide los datos de cada pantalla a la API real de la ventana
(src/controlsii/ventana/api.py), los pone en una copia de la ventana y la fotografía con Edge sin abrirla en pantalla.
Deja los PNG en docs/capturas. Los certificados también son inventados: no se mira ninguno del ordenador. Las
pantallas «equipo» y «unirse» son las de un segundo ordenador que consulta la carpeta (modo equipo). Nunca toca el
Programador de tareas ni enseña el usuario de Windows de quien la ejecuta.
"""
import csv
import json
import os
import random
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from datetime import date, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = tempfile.mkdtemp(prefix='control-sii-demo-')
os.environ['SII_CONFIG'] = os.path.join(DEMO, 'config.json')  # nada del Control SII del ordenador
os.environ['CONTROLSII_SIN_VENTANAS'] = '1'  # ni abre en pantalla las carpetas de lo que prepara (sistema.abrir)
sys.path.insert(0, os.path.join(RAIZ, 'src'))
sys.path.insert(0, os.path.join(RAIZ, 'src', 'controlsii', 'motor'))

from controlsii import certificados as CERT  # noqa: E402
from controlsii import config as C  # noqa: E402
from controlsii import descarga as D  # noqa: E402
from controlsii import equipo as E  # noqa: E402
from controlsii import programar as P  # noqa: E402
from controlsii.ventana import WEB  # noqa: E402
from controlsii.ventana import api as A  # noqa: E402
from sii_comun import escribir_csv, num_factura_norm  # noqa: E402
from sii_consolidado import CAB_EMI, CAB_REC  # noqa: E402

sys.path.insert(0, os.path.join(RAIZ, 'tests'))
import libros_erp as LE  # noqa: E402  (las facturas de los libros de IVA y su volcado con el formato de cada programa)
import pdf_aeat as Q  # noqa: E402  (los PDF de la AEAT, inventados)
from formatos_erp import FORMATOS, NETSUITE_EXCLUYE  # noqa: E402

C.DIR_APP = os.path.join(DEMO, 'app')  # perfiles y estado, tampoco los del ordenador
C.DIR_INDICE = os.path.join(DEMO, 'indice')  # y el índice de las facturas, aparte del de este ordenador
P.borrar = lambda: (True, 'nada')  # nunca el Programador de tareas de este ordenador
P.crear = lambda prog: (True, '')
E.quien = lambda: {'pc': 'PC-FISCAL', 'usuario': 'Ana'}  # quien descarga, inventado
E.documentos = lambda: os.path.join(DEMO, 'luis', 'Documentos')
CARPETA_LUIS = r'C:\Users\luis\Arbea\Fiscal - Documentos\Control SII'  # la que se ve en pantalla
SALIDA = os.path.join(RAIZ, 'docs', 'capturas')
PANTALLAS = ['inicio', 'descargar', 'comparar', 'datos', 'estadisticas', 'sanciones', 'sanciones-ficha', 'intragrupo', 'iva', 'iva-casillas', 'iva-ficheros', 'iva-353', 'iva-303', 'm349', 'm349-ficha',
             'equivalencias', 'declarados', 'cartas-ficha', 'sociedades', 'ayuda-sii', 'equipo']
# solo si se piden (para revisarlas, no van al README): la de unirse a un equipo, el de consulta mientras descarga el otro ordenador, el
# que descargaba antes cuando otro ha tomado el relevo, qué sociedades descargar, la descarga esperando los
# certificados, creando el Excel consolidado del final, terminada o vista desde el Inicio, el resto del Inicio, el
# resultado de la última descarga, la primera pregunta de «Enviar un problema», la ayuda del programa, una búsqueda en
# toda la ayuda, las facturas ya revisadas, la lista de quienes preguntan por el 347, una línea abierta de lo que se declararía y el 347 de una sociedad, la lista de programas contables, las
# otras dos partes de las sanciones, «Actualizar»: al día, con una versión nueva, si no se abre su ventana, sin internet,
# desactivado y, en el Inicio, cuando se ha dejado para más tarde; y la configuración: cómo está, sus apartados y la primera vez
EXTRAS = ['unirse', 'descargando', 'relevo', 'inicio-abajo', 'descarga-ultima', 'descarga-elegir', 'descarga-espera', 'descarga-excel',
          'descarga-fin', 'descarga-resultado', 'descarga-inicio', 'problema', 'problema-salir', 'ayuda', 'ayuda-carpetas', 'ayuda-iva', 'ayuda-347', 'configurar-consulta',
          'ayuda-buscar', 'comparar-revisadas', 'cartas', 'declarados-abierta', 'declarados-sociedad', 'equivalencias-lista', 'sanciones-como', 'sanciones-llega',
          'actualizar', 'actualizar-nueva', 'actualizar-fallo', 'actualizar-sin', 'actualizar-no', 'actualizar-luego',
          'configurar', 'configurar-carpeta', 'configurar-sociedades', 'configurar-automatica', 'configurar-equipo', 'configurar-primera', 'configurar-revisar']
HOY = date.today()
CERRADO = (HOY.replace(day=1) - timedelta(days=1 if HOY.day >= 16 else 32)).replace(day=1)  # último mes cerrado
MESES = list(range(1, CERRADO.month + 1)) if CERRADO.year == HOY.year else list(range(1, 13))
ANIO = CERRADO.year
rnd = random.Random(2026)
otro = random.Random(17)  # lo de los libros de IVA va aparte: así las demás pantallas no cambian
plazos = random.Random(29)  # y lo de los plazos y el cuadre, para las estadísticas, también
CUADRE_EMI = [(0.70, 'Contrastada'), (0.88, 'No contrastable'), (0.96, 'No contrastada'), (0.99, 'Parcialmente contrastada'),
              (1.0, 'En proceso de contraste')]
CUADRE_REC = [(0.74, 'Contrastada'), (0.86, 'No contrastable'), (0.95, 'No contrastada'), (0.99, 'Parcialmente contrastada'),
              (1.0, 'En proceso de contraste')]


def cuadre(tabla):
    x = plazos.random()
    return next(t for p, t in tabla if x < p)


def cif(letra, siete):
    """CIF con el dígito de control bien calculado (como tests/conftest.py)."""
    pares = sum(int(siete[i]) for i in (1, 3, 5))
    impares = sum(sum(divmod(int(siete[i]) * 2, 10)) for i in (0, 2, 4, 6))
    return '%s%s%d' % (letra, siete, (10 - (pares + impares) % 10) % 10)


# nombre, NIF y prefijo de sus facturas; Canarias no está en el SII de la AEAT (lleva el IGIC)
GRUPO = [('Arbea Corporación, S.L.', cif('B', '0010001'), 'C-%d-%04d'),
         ('Arbea Logística, S.L.', cif('B', '0010002'), 'L-%d-%04d'),
         ('Arbea Distribución, S.L.', cif('B', '0010003'), 'D%02d/%05d'),
         ('Arbea Inmuebles, S.L.', cif('B', '0010004'), 'INM-%d-%03d'),
         ('Arbea Ingeniería, S.L.', cif('B', '0010005'), 'ING%02d-%04d'),
         ('Arbea Agro, S.L.', cif('B', '0010006'), 'AG-%02d-%04d'),
         ('Arbea Servicios Digitales, S.L.', cif('B', '0010008'), 'SD%d-%04d'),
         ('Arbea Canarias, S.L.', cif('B', '0010007'), None)]
CLIENTES = ['Hiper Ribera, S.A.', 'Comercial Valdivia, S.L.', 'Restauración Montesa, S.L.', 'Supermercados Alfaro, S.L.',
            'Ferretería Lozoya, S.L.', 'Exportaciones Tormes, S.L.', 'Hoteles Saler, S.A.', 'Distribuciones Jalón, S.L.',
            'Construcciones Albarracín, S.A.', 'Bodegas Peñaflor, S.L.']
PROVEEDORES = ['Transportes Valdemar, S.A.', 'Suministros Industriales Ebro, S.L.', 'Mantenimientos Olmedo, S.L.',
               'Asesores Castell, S.L.P.', 'Limpiezas Brillante, S.L.', 'Gráficas Montes, S.A.', 'Talleres Alcázar, S.L.',
               'Software Abeto, S.L.', 'Telecom Cierzo, S.A.', 'Combustibles Moncayo, S.L.', 'Arrendamientos Vega, S.L.',
               'Seguridad Atalaya, S.L.']
NIF_EXT = {n: cif('A' if n.endswith('S.A.') else 'B', '002%04d' % i) for i, n in enumerate(CLIENTES + PROVEEDORES, 1)}
# el programa contable de cada sociedad (formatos de tests/formatos_erp.py), para que la comparación lea de todo
FORMATO_LIBRO = {0: 'aeat', 1: 'sage50', 2: 'holded', 3: 'odoo', 4: 'netsuite', 5: 'contasol', 6: 'bc'}


def numero(fmt, n):
    return fmt % (ANIO % 100 if '%02d' in fmt else ANIO, n)


def importe(tipico):
    base = round(min(max(rnd.lognormvariate(0, 0.8) * tipico, 90), tipico * 12), 2)
    tipo = 0.21 if rnd.random() < 0.88 else 0.10
    cuota = round(base * tipo, 2)
    return base, cuota, round(base + cuota, 2)


def dia(mes, d=None):
    d = d or rnd.randint(2, 28)
    return date(ANIO, mes, d)


def fila(cab, **v):
    return [str(v.get(c, '')) for c in cab]


def datos():
    """Escribe la configuración, el consolidado del SII, el libro de IVA de cada sociedad (cada una con el formato de un
    programa contable distinto, de tests/formatos_erp.py), la última descarga y la última comparación, que se hace de
    verdad con esos libros."""
    cfg = C.nueva()
    cfg['carpeta_datos'] = os.path.join(DEMO, 'Control SII')
    cfg['sociedades'] = [{'nif': nif, 'nombre': nom, 'carpeta': '%02d. %s' % (i, nom.split(',')[0].upper())}
                         for i, (nom, nif, _) in enumerate(GRUPO, 1)]
    cfg['programacion'] = {'frecuencia': 'semanal', 'dia': 0, 'hora': '09:00'}
    _, cfg['rutas'] = C.preparar_carpeta(cfg['carpeta_datos'])
    cfg['rutas']['logs'] = os.path.join(DEMO, 'logs')
    os.makedirs(cfg['rutas']['logs'], exist_ok=True)
    cons = os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO)
    emi, rec, cuenta = [], [], {}
    sig = {nif: 0 for _, nif, _ in GRUPO}
    libros = {nif: [] for _, nif, _ in GRUPO}  # el libro de IVA de cada sociedad, como lo lleva su contabilidad

    def al_libro(nif_soc, libro, num, fexp, contra, base, cuota, fcont=None):
        tipo = round(cuota / base * 100) if base else 0
        libros[nif_soc].append(LE.factura('L%d' % len(libros[nif_soc]), libro, '', num, fexp, contra + ('ES',),
                                          [(tipo, base, cuota)], fcont=fcont))

    def emitir(i, cliente, cliente_nif, mes, base_tipica, d=None, estado='Correcta', fija=None):
        nom, nif, fmt = GRUPO[i]
        sig[nif] += 1
        num = numero(fmt, sig[nif])
        fexp = dia(mes, d)
        if fija:  # servicios intragrupo: la misma cuota cada mes
            base, cuota = fija, round(fija * 0.21, 2)
            total = round(base + cuota, 2)
        else:
            base, cuota, total = importe(base_tipica)
        pres = fexp + timedelta(days=rnd.randint(1, 3))
        if plazos.random() < 0.006:  # alguna, tarde al SII
            pres += timedelta(days=plazos.randint(5, 12))
        emi.append(fila(CAB_EMI, ID='E%d' % len(emi), Sociedad=nom, NIF_Titular=nif, Ejercicio=ANIO, Periodo='%02d' % mes,
                        Num_Factura=num, Num_Factura_Norm=num_factura_norm(num), Fecha_Expedicion=fexp.isoformat(),
                        Fecha_Presentacion=pres.isoformat(), Contraparte_ID=cliente_nif, Contraparte_Nombre=cliente,
                        Tipo_Factura='F1', Base_Total=base, Cuota_Repercutida=cuota, Total_Factura=total, Estado=estado,
                        Estado_Cuadre=cuadre(CUADRE_EMI), Emitida_Por_Tercero='N'))
        cuenta[nif] = cuenta.get(nif, 0) + 1
        al_libro(nif, 'E', num, fexp, (cliente, cliente_nif), base, cuota)
        return num, fexp, base, cuota, total

    def recibir(i, prov, prov_nif, mes, num, fexp, base, cuota, total, estado='Correcta', libro=True):
        nom, nif, _ = GRUPO[i]
        freg = fexp + timedelta(days=plazos.randint(0, 2))  # registro contable
        pres = freg + timedelta(days=rnd.randint(2, 4))
        if plazos.random() < 0.01:  # alguna, tarde al SII (y alguna, después del día 15 del mes siguiente)
            pres += timedelta(days=plazos.randint(5, 25))
        rec.append(fila(CAB_REC, ID='R%d' % len(rec), Sociedad=nom, NIF_Titular=nif, Ejercicio=ANIO, Periodo='%02d' % mes,
                        Num_Factura=num, Num_Factura_Norm=num_factura_norm(num), Fecha_Expedicion=fexp.isoformat(),
                        Fecha_Registro_Contable=freg.isoformat(), Fecha_Presentacion=pres.isoformat(),
                        Contraparte_ID=prov_nif, Contraparte_Nombre=prov, Tipo_Factura='F1', ISP='N', Base_Total=base,
                        Cuota_Soportada=cuota, Total_Factura=total, Estado=estado, Estado_Cuadre=cuadre(CUADRE_REC)))
        cuenta[nif] = cuenta.get(nif, 0) + 1
        if libro:
            al_libro(nif, 'R', num, fexp, (prov, prov_nif), base, cuota, fcont=fexp + timedelta(days=otro.randint(0, 3)))

    operativas = [1, 2, 3, 4, 5, 6]  # las que venden fuera del grupo (por índice en GRUPO)
    tipica = {1: 2400, 2: 1800, 3: 9000, 4: 6500, 5: 1500, 6: 3200}
    for mes in MESES:
        for i in operativas:
            for _ in range(rnd.randint(14, 34)):
                c = rnd.choice(CLIENTES)
                estado = 'Aceptada con errores' if rnd.random() < 0.01 else 'Correcta'
                emitir(i, c, NIF_EXT[c], mes, tipica[i], estado=estado)
        for i in [0] + operativas:
            for _ in range(rnd.randint(10, 26)):
                p = rnd.choice(PROVEEDORES)
                num = '%s-%d' % (p[:3].upper(), rnd.randint(1000, 99999))
                fexp = dia(mes)
                recibir(i, p, NIF_EXT[p], mes, num, fexp, *importe(900))
        # servicios de la sociedad cabecera a las demás y transportes de Logística a Distribución, con algún descuadre;
        # en el libro de la receptora, la factura tal como la emitió la cabecera
        for j in operativas:
            num, fexp, base, cuota, total = emitir(0, GRUPO[j][0], GRUPO[j][1], mes, 0, d=28, fija=4500 + 1250 * j)
            al_libro(GRUPO[j][1], 'R', num, fexp, GRUPO[0][:2], base, cuota, fcont=fexp)
            if (j, mes) == (5, 9):
                continue  # Agro no tiene la de septiembre en el SII: «Solo emitida» (y fuera de plazo en su libro)
            sii_fexp, sii_cuota = fexp, cuota
            if (j, mes) == (3, 6):
                sii_cuota = round(cuota / 2, 2)  # la receptora la tiene con otro IVA: «Importe distinto»
            if (j, mes) == (4, 3):
                sii_fexp = fexp + timedelta(days=2)  # «Fecha distinta»
            recibir(j, GRUPO[0][0], GRUPO[0][1], mes, num, sii_fexp, base, sii_cuota, round(base + sii_cuota, 2),
                    libro=False)
        num, fexp, base, cuota, total = emitir(1, GRUPO[2][0], GRUPO[2][1], mes, 7000, d=15)
        al_libro(GRUPO[2][1], 'R', num, fexp, GRUPO[1][:2], base, cuota, fcont=fexp)
        recibir(2, GRUPO[1][0], GRUPO[1][1], mes, '%02d/%04d' % (ANIO % 100, 900 + mes) if mes == 9 else num,
                fexp, base, cuota, total, libro=False)  # septiembre, con otro número: «Número distinto»
    recibir(6, GRUPO[0][0], GRUPO[0][1], 9, 'C-%d-0999' % ANIO, dia(9, 29), 1250.0, 262.5, 1512.5)  # «Solo recibida»
    especiales = otras_clases()
    for i, fs in especiales.items():
        for destino, filas, cab in zip((emi, rec), LE.filas_sii({'nif': GRUPO[i][1], 'nombre': GRUPO[i][0]}, fs), (CAB_EMI, CAB_REC)):
            for f in filas:
                f[cab.index('Estado_Cuadre')] = 'No contrastable'
            destino += filas
    escribir_csv(os.path.join(cons, 'SII_Emitidas_Facturas.csv'), CAB_EMI, emi)
    escribir_csv(os.path.join(cons, 'SII_Recibidas_Facturas.csv'), CAB_REC, rec)
    hasta = '%d/%02d' % (ANIO, CERRADO.month)
    descarga = (HOY - timedelta(days=2)).strftime('%d/%m/%Y')
    filas = []
    for i, (nom, nif, fmt) in enumerate(GRUPO, 1):
        if fmt is None:  # Canarias: apuntada, pero sin nada cerrado
            filas.append([nif, nom, str(i), '', '', '', '', '', ''])
            continue
        rec_hasta, emi_hasta = hasta, hasta
        if nif == GRUPO[5][1]:  # Agro va atrasada
            rec_hasta, emi_hasta = '%d/%02d' % (ANIO, CERRADO.month - 1), '%d/%02d' % (ANIO, CERRADO.month - 2)
        filas.append([nif, nom, str(i), rec_hasta, '', descarga, emi_hasta, '', descarga])
    escribir_csv(os.path.join(cons, 'SII_Sociedades.csv'), C.CAB_SOCIEDADES, filas)
    C.guardar(cfg)
    cfg = C.cargar()
    # la última descarga (hace dos días, a las 9:00)
    estados = {GRUPO[5][1]: 'CON ERRORES', GRUPO[7][1]: 'NO ESTA EN EL SII'}
    res = {'fecha': '%sT09:00:41' % (HOY - timedelta(days=2)).isoformat(), 'error_general': '',
           'sociedades': [{'sociedad': nom, 'nif': nif, 'estado': estados.get(nif, 'OK'),
                           'registros': 0 if fmt is None else rnd.randint(60, 240)} for nom, nif, fmt in GRUPO]}
    mes = '%d/%02d' % (HOY.year, HOY.month)  # lo nuevo del mes en curso, además de lo que ya había
    for x in res['sociedades']:
        if x['registros']:
            antes = otro.randint(4, 18)
            x['periodos'] = [{'libro': 'Facturas emitidas', 'periodo': mes, 'estado': 'Parcial', 'registros': antes
                              + otro.randint(1, 9), 'registros_antes': str(antes)}]
    # el aviso de la que va con avisos, para que el resultado de «descarga-fin» lo cuente como lo cuenta de verdad
    res['sociedades'][5]['errores'] = ['Facturas emitidas %d/%02d: Se excedió el tiempo de espera de la operación'
                                       % (CERRADO.year, CERRADO.month)]
    with open(os.path.join(cfg['rutas']['logs'], 'ultimo_resultado.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    hoy = HOY - timedelta(days=2)  # la última comparación, la de la descarga de hace dos días
    descuadrar(libros, hoy)
    for i, fs in especiales.items():
        libros[GRUPO[i][1]] += fs
    proveedores_que_no_tenemos(cons)
    for i, (nom, nif, fmt) in enumerate(GRUPO):
        if fmt is None:
            continue
        carpeta = os.path.join(cfg['rutas']['libros_contables'], cfg['sociedades'][i]['carpeta'])
        os.makedirs(carpeta, exist_ok=True)
        formato = dict(NETSUITE_EXCLUYE if FORMATO_LIBRO[i] == 'netsuite' else FORMATOS[FORMATO_LIBRO[i]], _sociedad={'nif': nif, 'nombre': nom},
                       _compras=[f for f in libros[nif] if f['libro'] == 'R'])
        LE.volcar(formato, carpeta, libros[nif])
    cruce = comparar(cfg, hoy)
    E.publicar(cfg, resultado=res, cruce=cruce, certs=certificados())  # para el ordenador que consulta
    return cfg


def otras_clases():
    """Unas pocas facturas de cada mes que no son compras o ventas corrientes, para el IVA por casillas: de otros países de la UE,
    con inversión del sujeto pasivo y abonos. {índice de la sociedad en GRUPO: facturas}. Están igual en el SII y en el libro."""
    azar, out = random.Random(322), defaultdict(list)
    obra = ('Construcciones Albarracín, S.A.', NIF_EXT['Construcciones Albarracín, S.A.'], 'ES')
    ebro = ('Suministros Industriales Ebro, S.L.', NIF_EXT['Suministros Industriales Ebro, S.L.'], 'ES')
    alfaro = ('Supermercados Alfaro, S.L.', NIF_EXT['Supermercados Alfaro, S.L.'], 'ES')
    for mes in MESES:
        for i, libro, contra, clase, num, base in [
                (1, 'R', LE.KESSLER, 'intracomunitaria', '%d-IE-%04d' % (ANIO, 70 + mes), azar.uniform(1500, 6000)),
                (1, 'E', LE.GIRONDE, 'exenta', 'L-%d-9%03d' % (ANIO, mes), azar.uniform(2000, 5000)),
                (2, 'R', ebro, 'abono', 'SE-%dR' % (55000 + mes), -azar.uniform(150, 700)),
                (2, 'E', alfaro, 'abono', 'DR%02d/%05d' % (ANIO % 100, mes), -azar.uniform(100, 500)),
                (4, 'R', obra, 'isp', 'A-%02d/%d' % (ANIO % 100, 110 + mes), azar.uniform(3000, 9000)),
                (6, 'R', LE.KESSLER, 'intracomunitaria', '%d-SD-%04d' % (ANIO, 20 + mes), azar.uniform(400, 1500))]:
            base, d = round(base, 2), date(ANIO, mes, azar.randint(3, 26))
            out[i].append(LE.factura('X%d-%d-%d' % (i, mes, len(out[i])), libro, '', num, d, contra, [(0 if clase == 'exenta' else 21, base,
                                     0.0 if clase == 'exenta' else round(base * 0.21, 2))], fcont=d if libro == 'R' else None, clase=clase))
    return out


def iva_del_mes(cfg):
    """El grupo de IVA y el reparto de los códigos, ya confirmado menos el de la inversión del sujeto pasivo, y un ajuste a mano en
    Logística. Devuelve el mes de las capturas: el anterior al último cerrado, que tiene menos cosas por revisar."""
    from controlsii import extraer as X
    from controlsii import iva as V
    cons, mes = X.carpeta_consolidado(cfg), '%d/%02d' % (ANIO, max(1, CERRADO.month - 1))
    V.poner_grupo(cfg, [nif for _, nif, _ in GRUPO[:6]], GRUPO[0][1])
    V.confirmar(cfg, [{k: x[k] for k in ('clave', 'codigo', 'concepto', 'tipo')} for x in V.lista_reparto(cfg, cons)['filas'] if x['concepto'] != 'isp'])
    V.ajustar(cfg, GRUPO[1][1], mes, 66, '1.815,40', 'Saldo del 303 de antes de entrar en el grupo')
    return mes


def presentar_iva(cfg, mes):
    """Los modelos del grupo: los del mes anterior, presentados, y los de este, a medias: cuatro 322 con su PDF, uno con una compra deducida dos
    veces, y los otros dos por presentar. Y de la que no está en el grupo, su 303 del mes anterior, que dejó cuotas por compensar. Devuelve los PDF del
    grupo que faltan por añadir."""
    from controlsii import extraer as X
    from controlsii import iva as V
    from controlsii import presentar as PR
    from controlsii import presentar303 as P303
    cons, dominante, carpeta, faltan = X.carpeta_consolidado(cfg), GRUPO[0][1], os.path.join(DEMO, 'pdf'), []
    os.makedirs(carpeta)
    for m in (V._mes_antes(mes), mes):
        M, entidades, hechos = PR.Mes(cfg, cons, m), [], []
        for i, n in enumerate(M.nifs):
            c, just = dict(M.casillas(n)), '322%d%09d' % (ANIO % 10, 100200300 + 7919 * int(m[5:7]) + 104729 * i)
            if m == mes and i == 2:  # una compra de 600 € que contó dos veces
                for k, x in ((45, 600), (46, 126), (62, 126), (63, -126), (65, -126), (68, -126), (70, -126)):
                    c[k] += x
            hechos.append(Q.modelo_322(os.path.join(carpeta, '322 %s %d.pdf' % (m.replace('/', '-'), i)), m, n, M.nombres[n], c, dominante=dominante, justificante=just,
                                       cuando='%02d-%02d-%d a las 10:%02d:00' % (18 + i // 3, int(m[5:7]) + 1, ANIO, 10 + 7 * i)))
            entidades.append((n, c.get(68, 0), None if not i else 100, just))
        total = sum(e[1] for e in entidades)
        hechos.append(Q.modelo_353(os.path.join(carpeta, '353 %s.pdf' % m.replace('/', '-')), m, dominante, M.nombres[dominante], {1: total, 3: total, 5: total}, entidades,
                                   justificante='353%d000204060' % (ANIO % 10), cuando='20-%02d-%d a las 09:30:00' % (int(m[5:7]) + 1, ANIO)))
        PR.anadir(cfg, hechos if m != mes else hechos[:4])
        faltan = hechos[4:]
    fuera, antes = GRUPO[6][1], V._mes_antes(mes)
    P303.poner_mes(cfg, fuera, antes, '14.850,00')
    PR.anadir(cfg, [Q.modelo_303(os.path.join(carpeta, '303 %s.pdf' % antes.replace('/', '-')), antes, fuera, GRUPO[6][0], P303.Mes(cfg, cons, antes).casillas(fuera),
                                 justificante='303%d000417305' % (ANIO % 10), cuando='19-%02d-%d a las 12:05:00' % (int(antes[5:7]) + 1, ANIO))])
    return faltan


def descuadrar(libros, hoy):
    """Lo que la contabilidad tiene distinto del SII, además de los descuadres intragrupo: importes distintos, facturas
    sin enviar (fuera de plazo y aún en plazo) y recibidas que faltan en el libro (en el SII sí están)."""
    m = CERRADO.month
    externos = set(NIF_EXT.values())

    def del_mes(i, libro):
        nif = GRUPO[i][1]
        return [f for f in libros[nif] if f['libro'] == libro and f['nif'] in externos and LE.fecha_libro(f, libro).month == m]

    for i, libro, base, cuota in [(1, 'E', -45.0, 0), (2, 'R', 0, 63.0), (4, 'E', 27.0, 0), (6, 'R', 0, -50.0)]:
        f = del_mes(i, libro)[0]
        b, c = f['base'] + base, f['cuota'] + cuota
        f.update(lineas=[(f['lineas'][0][0], b, c, 0, 0.0)], base=b, cuota=c, total=round(b + c, 2), liquido=round(b + c, 2))
    for i, num, d, contra in [(1, 'L-%d-0912' % ANIO, 3, 'Transportes Valdemar, S.A.'),
                              (3, 'INM-%d-918' % ANIO, 5, 'Hoteles Saler, S.A.'),
                              (4, 'ING%02d-0991' % (ANIO % 100), 6, 'Construcciones Albarracín, S.A.')]:
        base = round(otro.uniform(800, 9000), 2)
        libros[GRUPO[i][1]].append(LE.factura('F%d' % i, 'E', '', num, date(ANIO, m, d), (contra, NIF_EXT[contra], 'ES'),
                                              [(21, base, round(base * 0.21, 2))]))
    # recién emitidas, aún en plazo (los días hábiles de antes de la comparación)
    dias, d = [], hoy - timedelta(days=1)
    while len(dias) < 3:
        if d.weekday() < 5:
            dias.append(d)
        d -= timedelta(days=1)
    for k, (i, contra) in enumerate([(1, 'Hiper Ribera, S.A.'), (2, 'Distribuciones Jalón, S.L.'),
                                     (4, 'Exportaciones Tormes, S.L.'), (5, 'Comercial Valdivia, S.L.'),
                                     (3, 'Restauración Montesa, S.L.'), (6, 'Ferretería Lozoya, S.L.')]):
        base = round(otro.uniform(400, 6000), 2)
        num = numero(GRUPO[i][2], 980 + k)
        libros[GRUPO[i][1]].append(LE.factura('P%d' % k, 'E', '', num, dias[k % 3], (contra, NIF_EXT[contra], 'ES'),
                                              [(21, base, round(base * 0.21, 2))]))
    # una metida dos veces y su abono, que la contabilidad marca para no enviarlas: «Excluidas del SII»
    for num, signo, clase in (('ING%02d-0973-1', 1, 'normal'), ('ING%02d-0973-1A', -1, 'abono')):
        f = LE.factura(num, 'E', '', num % (ANIO % 100), date(ANIO, m, 19), ('Hiper Ribera, S.A.', NIF_EXT['Hiper Ribera, S.A.'], 'ES'),
                       [(21, signo * 3150.0, signo * 661.5)], clase=clase)
        libros[GRUPO[4][1]].append(dict(f, excluida=True))
    # recibidas que están en el SII y no en el libro: «Solo en el SII»
    for i in (1, 2, 3, 4, 5):
        f = del_mes(i, 'R')[-1]
        libros[GRUPO[i][1]].remove(f)


def proveedores_que_no_tenemos(cons):
    """Facturas que los proveedores han declarado a nombre de las sociedades y que no están ni en su SII ni en su libro."""
    from sii_proveedores import CAB, FICHERO
    m = CERRADO.month
    filas = []
    for i, prov, num, d, base in [(2, 'Suministros Industriales Ebro, S.L.', 'SUM-70815', 9, 2600.0),
                                  (1, 'Combustibles Moncayo, S.L.', 'COM-55188', 12, 2250.0),
                                  (5, 'Telecom Cierzo, S.A.', 'TEL-88340', 14, 150.0),
                                  (3, 'Mantenimientos Olmedo, S.L.', 'MAN-6701', 16, 600.0),
                                  (4, 'Software Abeto, S.L.', 'SOF-20502', 19, 1200.0)]:
        nom, nif, _ = GRUPO[i]
        cuota = round(base * 0.21, 2)
        filas.append(fila(CAB, NIF_Titular=nif, Sociedad=nom, Ejercicio_Imputacion=ANIO, Periodo_Imputacion='%02d' % m,
                          NIF_Proveedor=NIF_EXT[prov], Proveedor=prov, Num_Factura=num, Num_Factura_Norm=num_factura_norm(num),
                          Fecha_Expedicion=date(ANIO, m, d).isoformat(), Tipo_Factura='F1', Clave_Regimen='01', Base=base,
                          Cuota=cuota, Total=round(base + cuota, 2), Estado_Cuadre='No contrastada',
                          Fecha_Descarga=(HOY - timedelta(days=2)).isoformat()))
    escribir_csv(os.path.join(cons, FICHERO), CAB, filas)


def comparar(cfg, hoy):
    """«Comparar con mi contabilidad» de verdad, aceptando lo que propone la primera vez (como quien pulsa Intro)."""
    from controlsii import comparar as CMP
    from controlsii import ui
    callar = ('texto', 'info', 'aviso', 'ok', 'tabla', 'titulo')
    antes = {k: getattr(ui, k) for k in callar + ('si_no', 'elegir')}
    ui.si_no = lambda pregunta, defecto=True: False if pregunta.startswith('¿Abro') else defecto
    ui.elegir = lambda pregunta, opciones, defecto=1, grupos=None: defecto - 1
    for k in callar:
        setattr(ui, k, lambda *a, **kw: None)
    try:
        if CMP.ejecutar(cfg, hoy=hoy) != 0:
            sys.exit('La comparación con los libros de IVA ha fallado')
    finally:
        for k, v in antes.items():
            setattr(ui, k, v)
    t = CMP.ultimo['totales']
    print('comparación  %d facturas · %d correctas · %d con otro importe · %d pendientes · %d fuera de plazo · '
          '%d solo en el SII · %d de proveedores que no tenemos' % (t['facturas'], t['ok'], t['importe_distinto'],
                                                                     t['pendientes_en_plazo'], t['fuera_de_plazo'],
                                                                     t['solo_en_sii'], t['proveedores_no_tenemos']))
    return CMP.ultimo


def peticiones_347(cfg):
    """Quién ha pedido confirmar los importes del 347: unos coinciden, a otros les falta o les sobra algo, uno lleva retención
    y otros ya están contestados. Lo que «dicen» sale de lo que hay en el SII. Va lo último de todo: añade una factura
    registrada en el trimestre siguiente al de su fecha, y las demás pantallas no la llevan."""
    from controlsii import indice
    from controlsii import m347 as M
    cons = os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO)
    ebro, m0 = 'Suministros Industriales Ebro, S.L.', (CERRADO.month - 1) // 3 * 3 + 1
    ruta, fexp = os.path.join(cons, 'SII_Recibidas_Facturas.csv'), date(ANIO, m0, 1) - timedelta(days=3)
    with open(ruta, encoding='utf-8-sig', newline='') as f:
        cab, *filas = list(csv.reader(f, delimiter=';'))
    filas.append(fila(cab, ID='R347', Sociedad=GRUPO[1][0], NIF_Titular=GRUPO[1][1], Ejercicio=ANIO, Periodo='%02d' % m0,
                      Num_Factura='SUM-9120', Num_Factura_Norm='SUM9120', Fecha_Expedicion=fexp.isoformat(),
                      Fecha_Registro_Contable=date(ANIO, m0, 5).isoformat(), Fecha_Presentacion=date(ANIO, m0, 7).isoformat(),
                      Contraparte_ID=NIF_EXT[ebro], Contraparte_Nombre=ebro, Tipo_Factura='F1', ISP='N', Base_Total=2000,
                      Cuota_Soportada=420, Total_Factura=2420, Estado='Correcta', Estado_Cuadre='Contrastada'))
    escribir_csv(ruta, cab, filas)
    todos = {(t['nif_soc'], t['libro'], t['nif']): t for t in indice.terceros(cons, ANIO)}
    q = (CERRADO.month - 1) // 3

    def pide(i, libro, quien, dias, correo='', por='correo', cambia=None, estado=None, total=False, **mas):
        t = todos[(GRUPO[i][1], libro, NIF_EXT[quien])]
        suyos = [round(x, 2) for x in t['trimestres']]
        suyos = cambia(suyos, t) if cambia else suyos
        k = M.guardar(cfg, dict({'anio': ANIO, 'nif_soc': GRUPO[i][1], 'libro': libro, 'nif': NIF_EXT[quien], 'nombre': quien,
                                 'llegada': (HOY - timedelta(days=dias)).strftime('%d/%m/%Y'), 'por': por, 'correo': correo,
                                 'suyos': [sum(suyos)] if total else suyos}, **mas))
        if estado:
            M.cambiar(cfg, [k], hoy=HOY - timedelta(days=dias - 1), estado=estado)
        return k

    def ebro_dice(s, t):  # ellos la ponen en el trimestre de su fecha y, además, tienen otra que aquí no está
        s[q] -= 2420
        if q:
            s[q - 1] += 2420
        s[max(q - 1, 0)] += 1210
        return s

    def sin_iva(s, t):
        fs = indice.facturas_de_tercero(cons, 'recibidas', t['nif_soc'], t['nif'], ANIO)
        return [x / 100 for x in M.nuestros([dict(f, total=f['base']) for f in fs], ANIO)]

    def pierde_una(s, t):
        f = next(x for x in indice.facturas_de_tercero(cons, 'emitidas', t['nif_soc'], t['nif'], ANIO) if x['periodo'][:4] == str(ANIO))
        s[(int(f['periodo'][5:7]) - 1) // 3] -= f['total']
        return s
    clave = pide(1, 'recibidas', ebro, 6, 'administracion@suministrosebro.example', cambia=ebro_dice)
    pide(0, 'recibidas', 'Arrendamientos Vega, S.L.', 5, 'alquileres@vega.example', retencion=True)
    pide(1, 'recibidas', 'Talleres Alcázar, S.L.', 4, 'contabilidad@talleresalcazar.example')
    pide(3, 'recibidas', 'Limpiezas Brillante, S.L.', 3, por='carta', total=True)
    pide(4, 'emitidas', 'Hoteles Saler, S.A.', 2, 'proveedores@hotelessaler.example', cambia=pierde_una)
    pide(5, 'recibidas', 'Combustibles Moncayo, S.L.', 9, 'facturas@moncayo.example', cambia=sin_iva, estado='esperando')
    pide(2, 'emitidas', 'Supermercados Alfaro, S.L.', 11, 'compras@alfaro.example', estado='contestada')
    pide(6, 'recibidas', 'Telecom Cierzo, S.A.', 12, por='carta', estado='contestada')
    return clave


def tarde_al_sii(cfg):
    """Para «Sanciones»: una factura que pasa del máximo ella sola y, en Logística, unas que suman más que el mínimo; de ellas, una corrige otra enviada
    a tiempo y otra llegó en los días de más por fallo técnico. Va lo último de todo: las demás pantallas no las llevan. Devuelve el NIF de Logística y
    el trimestre."""
    from controlsii import estadisticas as S
    from controlsii import sanciones as Z
    cons, plazo = os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO), S._Plazos(S.festivos_sii())
    principio, fin = date(HOY.year, (HOY.month - 1) // 3 * 3 + 1, 1), HOY - timedelta(days=2)
    if (fin - principio).days < 28:  # el trimestre acaba de empezar: las del anterior
        fin = principio - timedelta(days=1)

    def laborable(d):
        return d - timedelta(days=max(d.weekday() - 4, 0))

    def pon(fichero, cab, i, contra, num, base, dias, llego=None, estado='Correcta'):
        d = laborable(fin - timedelta(days=dias))
        limite = plazo.ultimo(fichero.lower(), d.replace(day=1).isoformat(), d.isoformat(), deducible=1.0)
        llego = laborable(limite + timedelta(days=4)) if llego is None else laborable(fin - timedelta(days=llego))
        cuota, ruta = round(base * 0.21, 2), os.path.join(cons, 'SII_%s_Facturas.csv' % fichero)
        with open(ruta, encoding='utf-8-sig', newline='') as f:
            _, *filas = list(csv.reader(f, delimiter=';'))
        filas.append(fila(cab, ID='S-' + num, Sociedad=GRUPO[i][0], NIF_Titular=GRUPO[i][1], Ejercicio=d.year, Periodo='%02d' % d.month, Num_Factura=num,
                          Num_Factura_Norm=num_factura_norm(num), Fecha_Expedicion=d.isoformat(), Fecha_Registro_Contable=d.isoformat(),
                          Fecha_Presentacion=llego.isoformat(), Contraparte_ID=NIF_EXT[contra], Contraparte_Nombre=contra, Tipo_Factura='F1', Base_Total=base,
                          Cuota_Repercutida=cuota, Cuota_Soportada=cuota, Cuota_Deducible=cuota, Total_Factura=round(base + cuota, 2), Estado=estado))
        escribir_csv(ruta, cab, filas)
        return llego
    pon('Emitidas', CAB_EMI, 4, 'Construcciones Albarracín, S.A.', 'ING%02d-0899' % (ANIO % 100), 1180000.0, 20, 7)
    pon('Recibidas', CAB_REC, 1, 'Combustibles Moncayo, S.L.', 'COM-60418', 48200.0, 24, 10)
    pon('Recibidas', CAB_REC, 1, 'Talleres Alcázar, S.L.', 'TAL-4471', 31400.0, 24, 22, estado='Anulada')
    pon('Recibidas', CAB_REC, 1, 'Talleres Alcázar, S.L.', 'TAL-4417', 31400.0, 24, 8)
    llego = pon('Recibidas', CAB_REC, 1, 'Transportes Valdemar, S.A.', 'TRA-90233', 12650.0, 14)
    return GRUPO[1][1], Z.trimestre(llego)


def operaciones_ue(cfg):
    """Para «El 349»: más ventas y compras con otros países de la UE, también de servicios, y lo que se presentó en el último trimestre entero, con uno de los
    servicios como si fueran bienes. Va lo último de todo: las demás pantallas no las llevan. Devuelve la sociedad y el trimestre de la captura."""
    from controlsii import iva as V
    from controlsii import m349 as M
    azar, cons, q = random.Random(349), os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO), max(1, len(MESES) // 3)
    van_dijk, nordisk = ('Van Ejemplo Logistics B.V.', 'NL123456789B01', 'NL'), ('Nordisk Exempel AB', 'SE123456789001', 'SE')
    olio, nube = ('Olio Ejemplo S.r.l.', 'IT12345678901', 'IT'), ('Nube Ficticia Ltd.', 'IE1234567AB', 'IE')
    nuevas = defaultdict(list)
    for mes in range(3 * q - 2, 3 * q + 1):
        for i, libro, contra, clase, que, num, desde, hasta in [
                (1, 'E', van_dijk, 'servicio', 'Transporte a Róterdam', 'L-%d-8%03d' % (ANIO, mes), 1300, 2600),
                (4, 'E', nordisk, 'servicio', 'Proyecto de ingeniería', 'ING%02d-8%03d' % (ANIO % 100, mes), 5000, 9000),
                (5, 'E', olio, 'exenta', 'Aceituna de mesa', 'AG-%02d-8%03d' % (ANIO % 100, mes), 4000, 9000),
                (6, 'E', nordisk, 'servicio', 'Soporte informático', 'SD%d-8%03d' % (ANIO, mes), 1500, 3000),
                (6, 'R', nube, 'intracomunitaria', 'Alojamiento en la nube', 'NF-%05d' % (41200 + 17 * mes), 90, 260)]:
            base, d = round(azar.uniform(desde, hasta), 2), date(ANIO, mes, azar.randint(13, 26))
            lineas = [(21 if libro == 'R' else 0, base, round(base * 0.21, 2) if libro == 'R' else 0.0)]
            nuevas[i].append(dict(LE.factura('U%d-%d' % (i, len(nuevas[i])), libro, '', num, d, contra, lineas, fcont=d if libro == 'R' else None, clase=clase), que=que))
    for i, fs in nuevas.items():
        nom, nif, _ = GRUPO[i]
        for fichero, cab, filas in zip(('Emitidas', 'Recibidas'), (CAB_EMI, CAB_REC), LE.filas_sii({'nif': nif, 'nombre': nom}, fs)):
            ruta = os.path.join(cons, 'SII_%s_Facturas.csv' % fichero)
            with open(ruta, encoding='utf-8-sig', newline='') as f:
                _, *hay = list(csv.reader(f, delimiter=';'))
            escribir_csv(ruta, cab, hay + filas)
        aparte = tempfile.mkdtemp(dir=DEMO)
        LE.volcar(dict(NETSUITE_EXCLUYE if FORMATO_LIBRO[i] == 'netsuite' else FORMATOS[FORMATO_LIBRO[i]], _sociedad={'nif': nif, 'nombre': nom}, _compras=[f for f in fs if f['libro'] == 'R']), aparte, fs)
        for f in os.listdir(aparte):
            shutil.copy(os.path.join(aparte, f), os.path.join(cfg['rutas']['libros_contables'], cfg['sociedades'][i]['carpeta'], 'UE ' + f))
    V.confirmar(cfg, [{k: x[k] for k in ('clave', 'codigo', 'concepto', 'tipo')} for x in V.lista_reparto(cfg, cons)['filas'] if x['concepto'] != 'isp'])
    t, digitales = '%d/%dT' % (ANIO, q), GRUPO[6][1]
    for x in M.pantalla(cfg, cons, t)['codigos']:
        if not x['objeto']:
            M.poner_objeto(cfg, x['clave'], 'bienes')
    M.poner_clave(cfg, cons, digitales, t, ['R', nube[1], 'A'], 'I')
    hechos = []
    for n, x in enumerate(M.Trimestre(cfg, cons, t).declaraciones()):
        ops = [(y['pais'], y['num'], y['nombre'].upper(), 'A' if y['nombre'] == nube[0] else y['clave'], y['base']) for y in x['filas']]
        hechos.append(Q.modelo_349(os.path.join(DEMO, '349 %d.pdf' % n), t, x['nif'], x['nombre'].upper(), ops, justificante='349%d%09d' % (ANIO % 10, 204060800 + 7919 * n),
                                   cuando='%02d-%02d-%d a las 11:%02d:00' % (14 + n, 3 * q % 12 + 1, ANIO + (q == 4), 12 + 9 * n)))
    M.anadir(cfg, hechos)
    return digitales, t


def para_el_347(cfg):
    """Para «Lo que declararías»: una profesional que puede llevar retención, un local alquilado, un servicio de fuera de la UE, una exportación y el
    DUA de una importación. También va al final: las demás pantallas no las llevan."""
    cons, por = os.path.join(cfg['rutas']['descargas_aeat'], C.CONSOLIDADO), {'Recibidas': [], 'Emitidas': []}
    cab = {'Recibidas': CAB_REC, 'Emitidas': CAB_EMI}

    def pon(libro, i, quien, nif, num, base, mes, iva=0.21, **mas):
        cuota, d = round(base * iva, 2), date(ANIO, mes, 9)
        por[libro].append(fila(cab[libro], **dict(dict(
            ID='T-' + num, Sociedad=GRUPO[i][0], NIF_Titular=GRUPO[i][1], Ejercicio=ANIO, Periodo='%02d' % mes, Num_Factura=num, Num_Factura_Norm=num_factura_norm(num),
            Fecha_Expedicion=d.isoformat(), Fecha_Registro_Contable=d.isoformat(), Fecha_Presentacion=d.isoformat(), Contraparte_ID=nif, Contraparte_Tipo_ID='NIF', Contraparte_Nombre=quien,
            Tipo_Factura='F1', Clave_Regimen='01', Base_Total=base, Base_S1=base if iva else 0, Cuota_Repercutida=cuota, Cuota_Soportada=cuota, Cuota_Deducible=cuota,
            Total_Factura=round(base + cuota, 2), Estado='Correcta'), **mas)))
    fuera = dict(iva=0, Contraparte_Tipo_ID='Otro Documento Probatorio', Contraparte_Pais='US')
    for q, mes in enumerate(sorted({3, 6, 9, CERRADO.month} & set(MESES) or {1})):
        pon('Recibidas', 2, 'Marta Soto Vidal', '99999999R', 'MS-%d' % (11 + q), 2400.0, mes)
        pon('Recibidas', 2, 'Locales del Turia, S.L.', cif('B', '0020091'), 'LT-%d' % (301 + q), 9600.0, mes, Clave_Regimen='12')
        pon('Recibidas', 2, 'Fictional Cloud Inc.', 'US009911', 'FC-%d' % (7001 + q), 3150.0, mes, ISP='S', Base_ISP=3150.0, **fuera)
    pon('Emitidas', 2, 'Hudson Example LLC', 'US000026', 'D%02d/90001' % (ANIO % 100), 41800.0, MESES[-1], Clave_Regimen='02', Base_Exenta=41800.0, Causas_Exencion='E2', **fuera)
    pon('Recibidas', 2, GRUPO[2][0], GRUPO[2][1], '%dES00280130001234' % (ANIO % 100), 27300.0, MESES[-1], Tipo_Factura='F5')
    for libro, filas in por.items():
        ruta = os.path.join(cons, 'SII_%s_Facturas.csv' % libro)
        with open(ruta, encoding='utf-8-sig', newline='') as f:
            _, *hay = list(csv.reader(f, delimiter=';'))
        escribir_csv(ruta, cab[libro], hay + filas)


def certificados():
    """Certificados inventados: uno a punto de caducar y Canarias sin el suyo en este ordenador."""
    out = []
    for k, (nom, nif, fmt) in enumerate(GRUPO):
        if fmt is None:
            continue
        hasta = HOY + timedelta(days=24) if k == 4 else date(HOY.year + 1 + k % 2, 3 + k, 15)
        out.append({'nif': nif, 'nombre': nom.upper(), 'titular': '', 'hasta': hasta, 'desde': date(HOY.year - 1, 3, 1),
                    'dias': (hasta - HOY).days, 'vigente': True, 'huella': nif, 'subject': 'x'})
    return out


def _meses_atras(k):
    m = HOY.month - k
    return '%d/%02d' % (HOY.year + (m - 1) // 12, (m - 1) % 12 + 1)


def _sociedad(k, n, idx, estado='OK', segundos=0, registros=0, parar=None):
    """Lo que manda el motor (descargar.ps1 -Eventos) de la sociedad k de n: el censo, los doce meses de facturas de
    proveedores, los libros (el último mes cerrado y el anterior, que se repasa) y guardar. Con parar se queda en ese
    periodo de los libros (de 0 a 3): la que se está descargando. Las pausas mueven el reloj de la captura."""
    nom, nif, _ = GRUPO[idx]
    previo = CERRADO - timedelta(days=1)
    libros = [('R', previo), ('R', CERRADO), ('E', previo), ('E', CERRADO)]  # el orden del motor: recibidas primero
    ev = [{'tipo': 'sociedad', 'i': k, 'n': n, 'nif': nif, 'nombre': nom, 'periodos': len(libros)},
          {'tipo': 'fase', 'nif': nif, 'fase': 'censo'}]
    if estado == 'NO ESTA EN EL SII':
        return ev + [{'pausa': segundos}, {'tipo': 'fin_sociedad', 'nif': nif, 'estado': estado, 'registros': 0,
                                           'errores': 0}]
    ev += [{'tipo': 'paso', 'nif': nif, 'fase': 'proveedores', 'hecho': j, 'total': 12, 'periodo': _meses_atras(11 - j)}
           for j in range(12)]
    for j, (libro, mes) in enumerate(libros):
        ev.append({'tipo': 'paso', 'nif': nif, 'fase': 'libros', 'hecho': j, 'total': len(libros),
                   'periodo': '%d/%02d' % (mes.year, mes.month), 'libro': libro})
        if j == parar:
            return ev + [{'pausa': segundos}]
    return ev + [{'tipo': 'fase', 'nif': nif, 'fase': 'guardando'}, {'pausa': segundos},
                 {'tipo': 'fin_sociedad', 'nif': nif, 'estado': estado, 'registros': registros, 'errores': 0,
                  'periodos': len(libros)}]


def eventos(resumen):
    """Descargas simuladas con los eventos que manda el motor, contados como en la ventana (api.Avance). «descargar»,
    la del README: cuatro sociedades hechas (una fuera del SII) y la quinta bajando las recibidas del último mes
    cerrado. Para revisar: «descarga-espera» (sin certificados en Windows), «descarga-excel» (el Excel consolidado del
    final), «descarga-fin» (terminada, con el resumen que se le pasa), «descarga-resultado» (la misma, bajando hasta
    ese resumen y sus botones) y «descarga-inicio» (la de «descargar», vista desde el Inicio)."""
    n = len(GRUPO)
    inicio = [{'tipo': 'inicio', 'sociedades': n}]
    hechas = (_sociedad(1, n, 0, segundos=41, registros=74) + _sociedad(2, n, 1, segundos=68, registros=236)
              + _sociedad(3, n, 2, segundos=73, registros=251) + _sociedad(4, n, 7, 'NO ESTA EN EL SII', segundos=3))
    a_medias = inicio + hechas + _sociedad(5, n, 3, segundos=22, parar=1)
    resto = (_sociedad(5, n, 3, segundos=64, registros=188) + _sociedad(6, n, 4, segundos=57, registros=143)
             + _sociedad(7, n, 5, 'CON ERRORES', segundos=49, registros=97)
             + _sociedad(8, n, 6, segundos=38, registros=61))
    excel = inicio + hechas + resto + [{'tipo': 'consolidado'}, {'pausa': 9}]
    espera = inicio + [{'tipo': 'espera', 'minutos': 10, 'hasta': '09:40'}, {'pausa': 64}]

    def contados(ev):
        av = A.Avance(12)
        return [av.evento(e) if 'tipo' in e else e for e in ev]
    # el aviso del final lo manda la API, no el motor; y el título de la ventana vuelve a ser el de siempre
    fin = contados(excel) + [{'tipo': 'fin_descarga', 'ok': True, 'html': resumen, 'titulo': A.TITULO}]
    return {'descargar': contados(a_medias), 'descarga-inicio': contados(a_medias), 'descarga-excel': contados(excel),
            'descarga-espera': contados(espera), 'descarga-fin': fin, 'descarga-resultado': fin}


def primera_pregunta(clave):
    """La primera pregunta de un flujo (su página y su formulario) tal como le llega a la ventana: corre el flujo de
    verdad hasta ahí y lo cancela."""
    class Ventana:
        def __init__(self):
            self.js = []

        def evaluate_js(self, s):
            self.js.append(s)
    b = A.Api()
    b._ventana = Ventana()
    b.flujo(clave)
    preguntas = []
    for _ in range(200):
        preguntas = [m for m in (json.loads(s[len('cs.flujo('):-1]) for s in list(b._ventana.js) if s.startswith('cs.flujo('))
                     if m['tipo'] == 'pregunta']
        if preguntas:
            break
        time.sleep(0.05)
    b.cancelar()
    return preguntas[0] if preguntas else None


def grabar(cfg):
    """Lo que la API real devuelve a cada pantalla."""
    CERT.listar = lambda: (certificados(), None)
    a = A.Api()
    for numero, nota in (('TEL-88340', 'Es de otra empresa: avisado el proveedor'), ('MAN-6701', '')):  # ya revisadas
        a.marcar_revisadas([x['clave'] for x in a.comparacion()['incidencias'] if x['numero'] == numero], True, nota)
    o = a.opciones_datos()
    intra = ('%d/01' % ANIO, '%d/%02d' % (ANIO, CERRADO.month - 2))  # hasta donde están cerradas todas (Agro va atrasada)
    # el resumen de la descarga enseña la carpeta de las descargas: en la captura, la de Ana
    vista = dict(cfg, rutas=dict(cfg['rutas'], descargas_aeat=cfg['rutas']['descargas_aeat'].replace(
        DEMO, r'C:\Users\ana\Documents')))
    grabado = {'inicio': a.inicio(), 'panel': a.panel(), 'opciones': o, 'comparacion': a.comparacion(), 'sociedades': a.sociedades(),
               'facturas': a.facturas({'libro': 'emitidas', 'nif': '', 'por': 'periodo', 'desde': o['desde'],
                                       'hasta': o['hasta'], 'busca': ''}, 500),
               'estadisticas': a.estadisticas({'nif': '', 'desde': o['desde'], 'hasta': o['hasta']}),
               'intragrupo': a.intragrupo(*intra), 'intra': intra,
               'eventos': eventos(A.pintado(lambda: D.resumen(A._estado_ultima(cfg), vista))),
               'ultimo': dict(a.ultimo_resultado(), html=A.pintado(lambda: D.resumen(A._estado_ultima(cfg), vista))),
               'problema': primera_pregunta('problema'),
               # la ayuda trae las carpetas de este ordenador: en la captura, las de Ana (como CARPETA_LUIS)
               'ayuda': json.loads(json.dumps(a.ayuda(), ensure_ascii=False).replace(
                   json.dumps(DEMO)[1:-1], json.dumps(r'C:\Users\ana\Documents')[1:-1]))}
    # la configuración, con la carpeta de Ana a la vista
    grabado['config'] = json.loads(json.dumps({'actual': a.config_actual(), 'carpeta': a.revisar_carpeta(cfg['carpeta_datos']),
                                               'candidatos': a.candidatos(cfg['carpeta_datos'])}, ensure_ascii=False)
                                   .replace(json.dumps(DEMO)[1:-1], json.dumps(r'C:\Users\ana\Documents')[1:-1]))
    # el ordenador de Luis, unido al equipo: la misma carpeta, sin certificados ni descargas
    propia = os.environ['SII_CONFIG']
    os.environ['SII_CONFIG'] = os.path.join(DEMO, 'luis', 'config.json')
    try:
        E.unirse(C.nueva(), cfg['carpeta_datos'])
        b = A.Api()
        revisar = dict(b.revisar_equipo(cfg['carpeta_datos']), carpeta=CARPETA_LUIS)
        grabado.update({'inicio_equipo': b.inicio(), 'panel_equipo': b.panel(), 'sociedades_equipo': b.sociedades(), 'revisar': revisar})
    finally:
        os.environ['SII_CONFIG'] = propia
    clave = peticiones_347(cfg)
    lista = a.respuestas347(ANIO)
    mes = iva_del_mes(cfg)
    presentar_iva(cfg, mes)
    a.iva_ficheros('322', mes)
    distribucion = GRUPO[2][1]  # la que se presentó con otro importe
    grabado['iva'] = {'mes': a.iva_mes(mes), 'nif': distribucion, 'ficha': a.iva_sociedad(distribucion, mes), 'presentar': a.iva_presentar(mes),
                      'el353': a.iva_presentar('%s/%02d' % (mes[:4], int(mes[5:7]) - 1)),  # el del mes anterior, ya presentado
                      'el303': a.iva_sociedad(GRUPO[6][1], mes)}  # la que no está en el grupo
    grabado['equivalencias'] = a.equivalencias()
    grabado['r347'] = {'clave': clave, 'lista': lista, 'fichas': {f['clave']: a.ficha347(f['clave']) for f in lista['filas']}}
    celda = tarde_al_sii(cfg)
    s = a.sanciones()
    grabado['sanciones'] = {'todo': s, 'celda': celda, 'fichas': {'%s %s' % (x['nif'], t): a.sancion_facturas(x['nif'], t) for x in s['sociedades'] for t in x['celdas']},
                            'plazos': a.sancion_plazos('resolucion', (HOY - timedelta(days=6)).isoformat(), '564,70'), 'dia': (HOY - timedelta(days=6)).isoformat()}
    nif, t = operaciones_ue(cfg)
    grabado['m349'] = {'todo': a.trimestre349(t), 'ficha': a.sociedad349(nif, t)}
    para_el_347(cfg)
    dec, una = a.declarado347(ANIO), a.declarado347(ANIO, {'nif': distribucion})
    abre = next(x for x in dec['filas'] if x['nif'] == '99999999R')
    grabado['r347'].update(dec=dec, una=una, abre=abre['id'], facturas=a.facturas347(ANIO, abre['id']))
    return grabado


CSS = """
html, body { height: 100%; background: #E4E7EB; }
.marco { position: fixed; inset: 28px; display: flex; flex-direction: column; border-radius: 8px; overflow: hidden;
  background: var(--fondo); box-shadow: 0 0 0 1px rgba(20, 26, 35, .14), 0 12px 32px rgba(20, 26, 35, .16); }
.titulo-ventana { flex: none; display: flex; align-items: center; gap: 8px; height: 32px; padding-left: 12px;
  background: var(--menu); border-bottom: 1px solid var(--linea); font: 400 12px/16px 'Segoe UI', sans-serif; }
.titulo-ventana img { width: 16px; height: 16px; }
.botones-ventana { display: flex; height: 100%; margin-left: auto; }
.botones-ventana i { position: relative; width: 46px; height: 100%; }
.botones-ventana i::before, .botones-ventana i::after { content: ''; position: absolute; background: var(--texto); }
.min::before { left: 18px; top: 16px; width: 10px; height: 1px; }
.max::before { left: 18px; top: 11px; width: 8px; height: 8px; border: 1px solid var(--texto); background: none !important;
  border-radius: 1px; }
.cerrar::before, .cerrar::after { left: 17px; top: 16px; width: 12px; height: 1px; transform: rotate(45deg); }
.cerrar::after { transform: rotate(-45deg); }
.marco .app { flex: 1 1 auto; height: auto; min-height: 0; }
@media (prefers-color-scheme: dark) {
  html, body { background: #0B0D10; }
  .marco { box-shadow: 0 0 0 1px rgba(226, 232, 240, .12), 0 12px 32px rgba(0, 0, 0, .5); }
}
"""

JS = """// Pantallas de Control SII con datos inventados, para las capturas del README (herramientas/capturas.py)
const DEMO = %s;
const PANTALLA = new URLSearchParams(location.search).get('p') || 'inicio';
const copia = (v) => Promise.resolve(JSON.parse(JSON.stringify(v)));
const INICIO = ['equipo', 'configurar-consulta'].includes(PANTALLA) ? DEMO.inicio_equipo
  : PANTALLA === 'unirse' ? { version: DEMO.inicio.version, configurado: false }
  : PANTALLA === 'descargando' ? Object.assign({}, DEMO.inicio_equipo, { descargando: { quien: DEMO.inicio_equipo.equipo.quien, desde: '09:00', propia: false } })
  : PANTALLA === 'relevo' ? Object.assign({}, DEMO.inicio, { aviso: 'Esta carpeta la descarga ahora Luis, en PC-LUIS. Si tiene que descargarla este ordenador, elige «Configuración» y guarda la configuración: así pasa a descargar este.' })
  : PANTALLA === 'descarga-inicio' ? Object.assign({}, DEMO.inicio, { descargando: { ventana: true } })
  : DEMO.inicio;
const ACTUALIZACION = {  // Ajustes > Actualizar: al día, con una versión nueva (y si no se abre su ventana) o sin internet
  actualizar: { hay: false, actual: DEMO.inicio.version, motivo: '', notas: ['El 349, en beta: una pantalla nueva con lo que cada sociedad vende y compra a otros países de la UE.', 'El menú se junta en las ventanas bajas.'] },
  'actualizar-nueva': { hay: true, version: '9.9.9', actual: DEMO.inicio.version, motivo: '', notas: ['Una novedad: lo que hace.', 'Otra: lo que hace también.'] },
  'actualizar-sin': { hay: false, actual: DEMO.inicio.version, motivo: 'sin respuesta', notas: [] },
  'actualizar-no': { hay: false, actual: DEMO.inicio.version, motivo: 'desactivado', notas: [] },
};
ACTUALIZACION['actualizar-fallo'] = ACTUALIZACION['actualizar-luego'] = ACTUALIZACION['actualizar-nueva'];
window.pywebview = { api: {
  actualizar: () => copia({ ok: false, consola: true, mensaje: 'No se ha podido abrir la ventana de la actualización (¿sin conexión?). Puedes hacerla en una consola.' }),
  inicio: () => copia(INICIO), panel: () => copia(INICIO.modo === 'consulta' ? DEMO.panel_equipo : DEMO.panel),
  ultimo_resultado: () => copia(DEMO.ultimo), actualizacion: (aMano) => copia(ACTUALIZACION[aMano && PANTALLA] || ACTUALIZACION.actualizar),
  opciones_datos: () => copia(DEMO.opciones), facturas: () => copia(DEMO.facturas),
  intragrupo: () => copia(DEMO.intragrupo), comparacion: () => copia(DEMO.comparacion),
  estadisticas: () => copia(DEMO.estadisticas),
  iva_mes: () => copia(DEMO.iva.mes), iva_sociedad: () => copia(PANTALLA === 'iva-303' ? DEMO.iva.el303 : DEMO.iva.ficha), iva_presentar: () => copia(PANTALLA === 'iva-353' ? DEMO.iva.el353 : DEMO.iva.presentar), equivalencias: () => copia(DEMO.equivalencias),
  declarado347: (anio, f) => copia(f && f.nif ? DEMO.r347.una : DEMO.r347.dec), facturas347: () => copia(DEMO.r347.facturas),
  respuestas347: () => copia(DEMO.r347.lista), ficha347: (k) => copia(DEMO.r347.fichas[k]),
  trimestre349: () => copia(DEMO.m349.todo), sociedad349: () => copia(DEMO.m349.ficha),
  sanciones: () => copia(DEMO.sanciones.todo), sancion_facturas: (nif, t) => copia(DEMO.sanciones.fichas[nif + ' ' + t]), sancion_plazos: () => copia(DEMO.sanciones.plazos),
  marcar_revisadas: (claves, si, nota) => {  // como revisadas.py, sobre los datos de la captura
    const c = DEMO.comparacion;
    for (const x of c.incidencias) {
      if (!claves.includes(x.clave)) continue;
      if (!!x.revisada !== si) { c.totales[x.tipo] += si ? -1 : 1; c.revisadas[x.tipo] = (c.revisadas[x.tipo] || 0) + (si ? 1 : -1); }
      x.revisada = si ? { fecha: new Date().toLocaleDateString('es-ES', { day: '2-digit', month: '2-digit', year: 'numeric' }),
        nota: nota === null ? (x.revisada || {}).nota || '' : nota, usuario: 'Ana' } : null;
    }
    return copia({ ok: true, totales: c.totales, revisadas: c.revisadas,
      marcas: Object.fromEntries(c.incidencias.filter((x) => x.revisada).map((x) => [x.clave, x.revisada])) });
  },
  sociedades: () => copia(['equipo', 'configurar-consulta'].includes(PANTALLA) ? DEMO.sociedades_equipo : DEMO.sociedades),
  descargar: () => copia({ ok: true }), revisar_equipo: () => copia(DEMO.revisar),
  ayuda: () => copia(DEMO.ayuda), abrir_guia: () => copia(true), abrir_aeat: () => copia(true), cancelar: () => copia(true),
  config_actual: () => copia(PANTALLA.startsWith('configurar') ? DEMO.config.actual : { configurado: false, carpeta: DEMO.revisar.carpeta, modo: 'consulta', desde: '2017/07',
    programacion: { frecuencia: 'manual', dia: 0, hora: '09:00' }, aviso: 'siempre',
    dias: ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'] }),
  revisar_carpeta: (c) => copia(c === DEMO.config.carpeta.carpeta ? DEMO.config.carpeta : { ok: true, carpeta: c, existia: false, otro: '', sociedades: [] }), candidatos: () => copia(DEMO.config.candidatos),
} };
(() => {  // el marco de la ventana de Windows
  const app = document.querySelector('.app');
  const marco = document.createElement('div');
  marco.className = 'marco';
  marco.innerHTML = '<div class="titulo-ventana"><img src="icono.png" alt=""><span>Control SII</span>' +
    '<span class="botones-ventana"><i class="min"></i><i class="max"></i><i class="cerrar"></i></span></div>';
  app.parentNode.insertBefore(marco, app);
  marco.appendChild(app);
})();
setTimeout(async () => {
  if (['inicio', 'equipo', 'descargando', 'relevo'].includes(PANTALLA)) return;
  if (PANTALLA === 'inicio-abajo') {  // el resto del Inicio: Edge fotografía desde arriba
    setTimeout(() => { const m = document.getElementById('contenido'); m.scrollTop = m.scrollHeight; }, 500);
    return;
  }
  if (PANTALLA === 'descarga-ultima') { await ir('descargar', 'vista'); return; }  // el resultado de la última vez
  if (PANTALLA === 'unirse') {  // la página para unirse, con la carpeta ya comprobada
    await ir('configurar', 'vista');
    await new Promise((r) => setTimeout(r, 50));
    estado.conf.equipo.info = DEMO.revisar;
    pintar();
    return;
  }
  if (PANTALLA === 'problema' || PANTALLA === 'problema-salir') {  // su primera página y el cuadro, los de verdad
    estado.flujo = { clave: 'problema', html: DEMO.problema.html, spec: DEMO.problema.spec, fin: null, ocupado: false };
    estado.vista = 'flujo';
    pintar();
    if (PANTALLA === 'problema-salir') await ir('inicio', 'vista');  // irse sin contestar: se cancela solo
    return;
  }
  if (PANTALLA.startsWith('ayuda')) {  // un tema con subtítulos, listas y una tabla; las carpetas; lo del SII; y una búsqueda
    await ir('ayuda', 'vista');
    await prepararAyuda();
    const a = estado.ayuda;
    if (PANTALLA === 'ayuda-iva') { a.parte = 'iva'; a.tema.iva = 'iva-pagar'; a.abiertas.add('iva-pagar|¿Cómo se paga?'); }
    else if (PANTALLA === 'ayuda-347') { a.parte = '347'; a.tema['347'] = '347-fuera'; a.abiertas.add('347-fuera|¿Y las operaciones con el extranjero?'); }
    else if (PANTALLA === 'ayuda-sii') { a.parte = 'sii'; a.tema.sii = 'sii-plazos'; a.abiertas.add('sii-plazos|¿Cuántos días hay?'); }
    else if (PANTALLA === 'ayuda-buscar') a.busca = 'plazo importación';
    else a.tema.programa = PANTALLA === 'ayuda' ? 'descargar' : 'carpetas';
    pintar();
    return;
  }
  if (PANTALLA === 'comparar' || PANTALLA === 'comparar-revisadas') {  // con una recién marcada; y las que ya lo estaban
    await ir('comparar', 'vista');
    await new Promise((r) => setTimeout(r, 50));
    if (PANTALLA === 'comparar') await marcarRevisadas([estado.comp.incidencias.find((x) => x.tipo === 'importe_distinto')], true, 'El cliente ha pedido una rectificativa');
    else { estado.compFiltro = 'revisadas'; pintar(); }
    return;
  }
  if (PANTALLA === 'descarga-elegir') {  // qué sociedades descargar: marcadas la que va atrasada y otra
    if (!estado.datos) await cargarInicio();
    await ir('descargar', 'vista');
    estado.elegir.modo = 'elegir';
    DEMO.inicio.tiras.filter((t, i) => t.texto === 'Cerrado hasta' || i === 3).forEach((t) => estado.elegir.marcadas.add(t.nif));
    pintar();
    return;
  }
  if (DEMO.eventos[PANTALLA]) {  // una descarga simulada, con los eventos del motor ya contados por api.Avance
    await ir('descargar', 'vista');
    await empezarDescarga();
    let t = Date.now();
    Date.now = () => t;  // un reloj que avanza con la descarga simulada
    for (const e of DEMO.eventos[PANTALLA]) { if (e.pausa) t += e.pausa * 1000; else cs.evento(e); }
    const ultimo = DEMO.eventos[PANTALLA].filter((e) => e.titulo).pop();  // el título que pondría Python
    if (ultimo) document.querySelector('.titulo-ventana span').textContent = ultimo.titulo;
    if (PANTALLA === 'descarga-inicio') await ir('inicio', 'vista');
    if (PANTALLA === 'descarga-resultado') {  // Edge fotografía desde arriba: se baja hasta el resumen
      setTimeout(() => { const m = document.getElementById('contenido'); m.scrollTop = m.scrollHeight; }, 300);
    }
    return;
  }
  if (PANTALLA.startsWith('iva')) {  // el mes, las casillas de una sociedad o los ficheros para la AEAT, con lo que se presentó distinto a la vista
    await ir('iva', 'vista');
    await new Promise((r) => setTimeout(r, 50));
    if (PANTALLA === 'iva-casillas') await verSociedad(DEMO.iva.nif);
    if (PANTALLA === 'iva-303') await verSociedad(DEMO.iva.el303.nif);
    if (PANTALLA === 'iva-353') verPres('el353');
    if (PANTALLA === 'iva-ficheros') {
      verPres('presentar');
      await new Promise((r) => setTimeout(r, 50));
      estado.iva.pres.abierta = DEMO.iva.presentar.sociedades.find((s) => s.comparacion && s.comparacion.diferencia).nif;
      pintar();
    }
    return;
  }
  if (PANTALLA.startsWith('m349')) {  // el trimestre, o el 349 de la que presentó un servicio con otra clave
    await ir('m349', 'vista');
    await new Promise((r) => setTimeout(r, 50));
    if (PANTALLA === 'm349-ficha') await sociedad349(DEMO.m349.ficha.nif, DEMO.m349.ficha.periodo);
    return;
  }
  if (PANTALLA.startsWith('equivalencias')) {  // la ficha del programa que tiene un código por confirmar, o la lista
    if (PANTALLA === 'equivalencias') estado.eq.pide = { id: DEMO.equivalencias.programas.find((p) => p.nombre === 'NetSuite').id, que: 'codigos' };
    await ir('equivalencias', 'vista');
    return;
  }
  if (PANTALLA.startsWith('sanciones')) {  // de dónde sale lo de Logística: con una que corrige otra y una por fallo técnico
    estado.san.celda = DEMO.sanciones.celda;
    Object.assign(estado.san.llega, { dia: DEMO.sanciones.dia, importe: '564,70', r: DEMO.sanciones.plazos });
    await ir('sanciones', 'vista');
    if (PANTALLA === 'sanciones-ficha') {  // más abajo: la cuenta de Logística, sus facturas y por qué llegan tarde
      setTimeout(() => { const m = document.getElementById('contenido'); m.scrollTop += document.querySelector('.ficha-san').getBoundingClientRect().top - m.getBoundingClientRect().top - 20; }, 500);
    } else if (PANTALLA !== 'sanciones') { estado.san.parte = PANTALLA.slice(10); pintar(); }
    return;
  }
  if (PANTALLA.startsWith('configurar')) {  // cómo está, un apartado que se cambia o el asistente de la primera vez
    const que = { 'configurar-carpeta': 'carpeta', 'configurar-sociedades': 'sociedades', 'configurar-automatica': 'automatica', 'configurar-equipo': 'equipo' }[PANTALLA];
    if (PANTALLA === 'configurar-primera' || PANTALLA === 'configurar-revisar') DEMO.config.actual = Object.assign({}, DEMO.config.actual, { configurado: false });
    if (PANTALLA === 'configurar-consulta') DEMO.config.actual = Object.assign({}, DEMO.config.actual, { modo: 'consulta', carpeta: DEMO.revisar.carpeta, informes: 'C:\\\\Users\\\\luis\\\\Documents\\\\Control SII' });
    estado.confPide = que || null;
    await ir('configurar', 'vista');
    await new Promise((r) => setTimeout(r, 100));
    if (PANTALLA === 'configurar-carpeta') { estado.conf.datos.carpeta = 'D:\\\\Fiscal\\\\Control SII'; await guardarCarpeta(); }
    if (PANTALLA === 'configurar-sociedades') { estado.conf.cand[7].marcada = false; pintar(); }
    if (PANTALLA === 'configurar-revisar') for (let n = 2; n <= 5; n++) { await irPaso(n); await new Promise((r) => setTimeout(r, 50)); }
    document.activeElement.blur();
    return;
  }
  if (PANTALLA.startsWith('actualizar')) {
    await ir('actualizar', 'vista');
    await new Promise((r) => setTimeout(r, 50));
    if (PANTALLA === 'actualizar-fallo') await actualizarAhora();
    if (PANTALLA === 'actualizar-luego') { estado.nuevaOculta = true; await ir('inicio', 'vista'); }  // se dejó para más tarde: queda en el menú
    return;
  }
  if (PANTALLA === 'cartas-ficha') {  // un proveedor que pregunta: con una factura en otro trimestre y otra que falta
    await ir('cartas', 'vista');
    await ficha347(DEMO.r347.clave);
    return;
  }
  if (PANTALLA === 'cartas' || PANTALLA.startsWith('declarados')) {  // el 347: quién pregunta, o lo que declararía cada sociedad
    if (PANTALLA === 'cartas') estado.r347.pide = 'respuestas';
    await ir('cartas', 'vista');
    await new Promise((r) => setTimeout(r, 50));
    if (PANTALLA === 'declarados-sociedad') filtrarDec({ nif: DEMO.iva.nif });
    if (PANTALLA === 'declarados-abierta') {
      await abrirDec(DEMO.r347.dec.filas.find((x) => x.id === DEMO.r347.abre));
      setTimeout(() => { const m = document.getElementById('contenido'); m.scrollTop += document.querySelector('.tabla-347 .abierta').getBoundingClientRect().top - m.getBoundingClientRect().top - 420; }, 300);
    }
    return;
  }
  await ir(PANTALLA, 'vista');
  if (PANTALLA === 'intragrupo') {
    await new Promise((r) => setTimeout(r, 50));
    [estado.intra.desde, estado.intra.hasta] = DEMO.intra;
    await cruzarIntra();
  }
}, 30);
"""


def pagina(grabado):
    d = os.path.join(DEMO, 'ventana')
    shutil.copytree(WEB, d)
    shutil.copy(os.path.join(RAIZ, 'docs', 'icono.png'), os.path.join(d, 'icono.png'))
    with open(os.path.join(d, 'demo.js'), 'w', encoding='utf-8') as f:
        f.write(JS % json.dumps(grabado, ensure_ascii=False, default=str))
    with open(os.path.join(d, 'demo.css'), 'w', encoding='utf-8') as f:
        f.write(CSS)
    p = os.path.join(d, 'index.html')
    html = open(p, encoding='utf-8').read()
    html = html.replace('<link rel="stylesheet" href="app.css">', '<link rel="stylesheet" href="app.css">\n<link rel="stylesheet" href="demo.css">')
    html = html.replace('<script src="app.js"></script>', '<script src="demo.js"></script>\n<script src="app.js"></script>')
    open(p, 'w', encoding='utf-8').write(html)
    return p


def edge():
    for r in (r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe', r'%ProgramFiles%\Microsoft\Edge\Application\msedge.exe'):
        r = os.path.expandvars(r)
        if os.path.isfile(r):
            return r
    sys.exit('No encuentro Microsoft Edge')


ALTO = {'inicio': 1200, 'sanciones': 1288, 'sanciones-ficha': 1076, 'iva': 1254, 'iva-casillas': 1368, 'iva-ficheros': 1220, 'iva-303': 1368, 'cartas-ficha': 1290}  # más altas: que se vea todo


def _entera(png):
    """La foto ya está escrita del todo: un PNG acaba siempre con su bloque IEND."""
    try:
        with open(png, 'rb') as f:
            return b'IEND' in f.read()[-12:]
    except OSError:
        return False


def fotografiar(indice, pantallas, salida=SALIDA, ancho=1600, alto=1000, escala=1.5, oscuro=False):
    """oscuro: con el modo oscuro (cada PNG con «-oscuro» en el nombre). Si no, en claro, aunque Windows esté en
    oscuro: Edge lo sigue, y las del README son las claras."""
    os.makedirs(salida, exist_ok=True)
    url = 'file:///' + indice.replace('\\', '/')
    for p in pantallas:
        nombre = p + ('-oscuro' if oscuro else '') + '.png'
        destino, foto = os.path.join(salida, nombre), os.path.join(DEMO, nombre)  # aparte: la de antes nunca pasa por nueva
        for intento in range(3):  # con el ordenador ocupado, Edge a veces se queda parado: se corta y se repite con otro perfil
            try:
                subprocess.run([edge(), '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
                                '--disable-extensions', '--user-data-dir=' + os.path.join(DEMO, 'edge', '%s-%d' % (nombre, intento)),
                                '--blink-settings=preferredColorScheme=%d' % (0 if oscuro else 1),  # 0 oscuro, 1 claro
                                '--force-device-scale-factor=%s' % escala, '--window-size=%d,%d' % (ancho, ALTO.get(p, alto)),
                                '--virtual-time-budget=4000', '--screenshot=' + foto, url + '?p=' + p],
                               capture_output=True, timeout=45)
                break
            except subprocess.TimeoutExpired:
                print('%-11s Edge se ha quedado parado (intento %d)' % (p, intento + 1))
        # Edge puede pasarle el trabajo a otro proceso y terminar enseguida: se espera a que la foto esté entera
        limite = time.time() + 60
        while not _entera(foto):
            if time.time() > limite:
                sys.exit('Edge no ha hecho la foto de «%s»' % p)
            time.sleep(0.2)
        shutil.copyfile(foto, destino)
        print('%-11s %s (%d KB)' % (p, destino, os.path.getsize(destino) // 1024))


def main():
    args = sys.argv[1:]
    salida = args[args.index('--salida') + 1] if '--salida' in args[:-1] else SALIDA
    pantallas = [p for p in args if p in PANTALLAS + EXTRAS] or PANTALLAS
    oscuro = '--oscuro' in args
    try:
        grabado = grabar(datos())
        indice = pagina(grabado)
        fotografiar(indice, pantallas, salida, oscuro=oscuro)
        if not oscuro and pantallas == PANTALLAS:  # el README enseña también el inicio en modo oscuro
            fotografiar(indice, ['inicio'], salida, oscuro=True)
    finally:
        borrar(DEMO)


def borrar(carpeta):
    """La copia de la ventana puede heredar el «solo lectura» de su carpeta original, y Edge tarda en soltar la suya."""
    for _ in range(20):
        for raiz, dirs, fichs in os.walk(carpeta):
            for x in dirs + fichs:
                try:
                    os.chmod(os.path.join(raiz, x), stat.S_IWRITE | stat.S_IREAD)
                except OSError:
                    pass
        shutil.rmtree(carpeta, ignore_errors=True)
        if not os.path.exists(carpeta):
            return
        time.sleep(0.5)
    print('No he podido borrar la carpeta temporal', carpeta)


if __name__ == '__main__':
    main()
