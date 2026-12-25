# -*- coding: utf-8 -*-
"""Lo que hace el motor con lo descargado del SII. Lo llama descargar.ps1:

  periodos    qué meses toca pedir de cada sociedad, en un JSON
  aplicar     los libros de una sociedad con lo que se acaba de descargar: sus CSV, su Excel y el control de descargas
  consolidar  al terminar, los CSV y el Excel de CONSOLIDADO con todas las sociedades descargadas

«base» es la carpeta de las descargas y «out», una de trabajo: ahí se escribe todo y de ahí se copia a su sitio.
"""
import argparse, glob, json, os, re, shutil, sys
from datetime import date, datetime
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sii_comun import (leer_csv, escribir_csv, parsear_export, periodo_cierre, periodo_inicio, festivos, leer_zip_aeat, norm_cab,
                       LIBRO_R, LIBRO_E)
import sii_consolidado as CONS
import sii_excel as XL
from sii_comun import carpeta_consolidado, nif_anteriores, periodo_desde, reemplazar, sociedad_valida
CD = 'CONSOLIDADO'  # se fija en main() con carpeta_consolidado(--base)

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
CAB_CTL = ['Libro', 'NIF', 'Sociedad', 'Ejercicio', 'Periodo', 'Estado', 'Nº registros', 'Fecha descarga', 'Observaciones']
CAB_SOC = ['NIF', 'Sociedad', 'Carpeta', 'Rec_Cerrado_Hasta', 'Rec_A_Repetir', 'Rec_Fecha_Descarga',
           'Emi_Cerrado_Hasta', 'Emi_A_Repetir', 'Emi_Fecha_Descarga']
OBS_PARCIAL = 'Periodo en curso al descargar: volver a descargar'
OBS_PEND = 'Periodo no cerrado'
OBS_SIN = 'La AEAT no devuelve registros'
DESDE = periodo_desde()  # (año, mes) del primer periodo que se descarga
ANIO_INICIAL = DESDE[0]
# NIF con los que la AEAT tiene registrados libros antiguos de una sociedad (cambio de forma jurídica).
# El control de titular los acepta; en el CONSOLIDADO todo queda con el NIF actual.
NIF_ANTERIORES = nif_anteriores()  # p. ej. una S.L. que pasó a S.A. y cambió de NIF


def hoy(args):
    return datetime.strptime(args.hoy, '%Y-%m-%d').date() if args.hoy else date.today()


def cargar_sociedades(base):
    cab, filas = leer_csv(os.path.join(base, CD, 'SII_Sociedades.csv'))
    return cab or CAB_SOC, [f for f in filas if len(f) >= 3 and sociedad_valida(f[0], f[2])]


def sociedad(base, nif):
    _, socs = cargar_sociedades(base)
    for s in socs:
        if s[0] == nif:
            return s
    raise SystemExit('NIF %s no está en CONSOLIDADO/SII_Sociedades.csv: añadir la sociedad (NIF;Nombre;Carpeta) antes de descargar.' % nif)


def completar_control(ctl, nif, nombre, h):
    """Asegura una fila por libro y mes desde DESDE (config) hasta diciembre del año en curso."""
    exist = {(c[0], c[1], int(c[3]), int(c[4])) for c in ctl}
    nuevos = []
    for libro in (LIBRO_R, LIBRO_E):
        for y in range(ANIO_INICIAL, h.year + 1):
            for m in range(1, 13):
                if (y, m) >= DESDE and (libro, nif, y, m) not in exist:
                    nuevos.append([libro, nif, nombre, str(y), '%02d' % m, 'Pendiente', '', '', OBS_PEND])
    return nuevos


def periodos_a_descargar(ctl, nif, h, revisar=0, todo=False):
    """Parciales y Pendientes cuyo mes ya ha empezado. Con revisar=N se añaden los N últimos meses ya cerrados
    (por si se registraron o modificaron facturas después del cierre). Con todo=True, todos los meses."""
    propios = [c for c in ctl if c[1] == nif and periodo_inicio(c[3], c[4]) <= h]
    sel = set()
    for libro in (LIBRO_R, LIBRO_E):
        rows = sorted([c for c in propios if c[0] == libro], key=lambda c: (int(c[3]), int(c[4])))
        cerrados = [c for c in rows if c[5] in ('Descargado', 'Sin datos')]
        for c in rows:
            if todo or c[5] in ('Parcial', 'Pendiente'):
                sel.add((libro, int(c[3]), int(c[4])))
        for c in cerrados[-revisar:] if revisar else []:
            sel.add((libro, int(c[3]), int(c[4])))
    out = [{'libro': 'R' if l == LIBRO_R else 'E', 'ej': str(y), 'per': '%02d' % p} for (l, y, p) in sel]
    out.sort(key=lambda x: (x['libro'] != 'R', x['ej'], x['per']))
    return out


def cmd_periodos(args):
    """Los de todas las sociedades de SII_Sociedades.csv, en el JSON de --salida."""
    h = hoy(args)
    _, socs = cargar_sociedades(args.base)
    _, ctl = leer_csv(os.path.join(args.base, 'SII_control_descargas.csv'))
    res = []
    for nif, nombre, carpeta in (s[:3] for s in socs):
        suyo = ctl + completar_control(ctl, nif, nombre, h)
        res.append({'nif': nif, 'sociedad': nombre, 'carpeta': carpeta,
                    'periodos': periodos_a_descargar(suyo, nif, h, args.revisar, args.todo)})
    with open(args.salida, 'w', encoding='utf-8') as f:
        json.dump(res, f)


def ficheros_sociedad(base, carpeta):
    """Ficheros actuales de la sociedad. Nombre fijo sin años (SII_<X>_Facturas_Recibidas.csv...); si aún no existe,
    se usa la versión antigua con años (…_2022-2026) como origen de datos."""
    d = os.path.join(base, carpeta)

    def f(nombre_fijo, pat):
        p = os.path.join(d, nombre_fijo)
        if os.path.exists(p):
            return p
        return (sorted(glob.glob(os.path.join(d, pat))) or [None])[-1]
    pref = nombre_pref(carpeta)
    return (f(pref + '_Facturas_Recibidas.csv', 'SII_*_Facturas_Recibidas_*.csv'),
            f(pref + '_Facturas_Emitidas.csv', 'SII_*_Facturas_Emitidas_*.csv'),
            f(pref + '_Libros_Registro.xlsx', 'SII_*_Libros_Registro_*.xlsx'))


def nombre_pref(carpeta):
    """Prefijo de los ficheros de la sociedad. La carpeta lleva delante el número de 01. Sociedades
    ('12. EJEMPLO'), pero los ficheros no: SII_EJEMPLO_Facturas_Emitidas.csv."""
    alias = re.sub(r'^\s*\d+\.\s*', '', carpeta)
    return 'SII_%s' % re.sub(r'[^A-Za-z0-9]+', '_', alias).strip('_')


def cab_canon(path_csv, libro):
    cab, _ = leer_csv(path_csv) if path_csv else (None, [])
    if cab:
        return cab
    with open(os.path.join(ASSETS, 'cabecera_%s.txt' % libro), encoding='utf-8') as f:
        return [l.rstrip('\n') for l in f if l.strip()]


def fusionar(filas, nuevos_por_periodo, cab):
    """Sustituye las filas de cada (ej, per) descargado por las nuevas. Orden: ejercicio, periodo, orden original."""
    iy, ip = cab.index('Ejercicio'), cab.index('Periodo')
    keys = set(nuevos_por_periodo)
    resto = [f for f in filas if (str(int(f[iy])), '%02d' % int(f[ip])) not in keys]
    todas = [(f, 0, i) for i, f in enumerate(resto)]
    k = len(todas)
    for (y, p), rows in nuevos_por_periodo.items():
        for r in rows:
            todas.append((r, 1, k)); k += 1
    todas.sort(key=lambda t: (int(t[0][iy]), int(t[0][ip]), t[1], t[2]))
    return [t[0] for t in todas]


def resumen_sociedad(ctl_nif, libro):
    rows = sorted([c for c in ctl_nif if c[0] == libro], key=lambda c: (int(c[3]), int(c[4])))
    cerrado = ''
    for c in rows:
        if c[5] in ('Descargado', 'Sin datos'):
            cerrado = '%s/%02d' % (c[3], int(c[4]))
        else:
            break
    repetir = ','.join('%s/%02d' % (c[3], int(c[4])) for c in rows if c[5] == 'Parcial')
    fechas = [datetime.strptime(c[7], '%d/%m/%Y') for c in rows if re.match(r'\d\d/\d\d/\d{4}', c[7] or '')]
    return cerrado, repetir, (max(fechas).strftime('%d/%m/%Y') if fechas else '')


def motivo_descarga(res):
    """Por qué no se ha podido bajar un libro (un resultado de descargar.ps1), con el código HTTP delante si la AEAT
    ha contestado con un error («HTTP 503: …»): su página de error no dice si el fallo es suyo o del certificado."""
    msg = ' '.join(str(res.get('msg') or '').split())
    try:
        status = int(res.get('status') or 0)
    except (TypeError, ValueError):
        status = 0
    if status and status != 200:
        return 'HTTP %d: %s' % (status, msg) if msg else 'HTTP %d' % status
    return msg or 'la AEAT no ha devuelto nada'


def leer_conclusiones(path_xlsx):
    """La hoja «Conclusiones» del Excel que ya tenía la sociedad, para conservar lo que se haya escrito en ella; None si no la hay."""
    if path_xlsx and os.path.exists(path_xlsx):
        import openpyxl
        # en modo read_only el fichero sigue abierto hasta wb.close(), y es el mismo libro que publicar() sustituye
        # después: abierto, Windows no deja sustituirlo («Acceso denegado») hasta que Python lo suelte, si lo suelta
        wb = openpyxl.load_workbook(path_xlsx, read_only=True)
        try:
            if 'Conclusiones' in wb.sheetnames:
                filas = wb['Conclusiones'].iter_rows(values_only=True)
                return [(r[0] if r and r[0] is not None else '') for r in filas]
        finally:
            wb.close()
    return None


def cmd_aplicar(args):
    h = hoy(args)
    hoy_txt = h.strftime('%d/%m/%Y')
    with open(args.descarga, encoding='utf-8-sig') as f:
        d = json.load(f)
    dir_descarga = os.path.dirname(os.path.abspath(args.descarga))
    nif = d['nif']
    s = sociedad(args.base, nif)
    nombre, carpeta = s[1], s[2]
    out = args.out
    informe, ficheros = {'periodos': [], 'errores': []}, []  # lo que lee descargar.ps1, y lo que hay que copiar a su sitio

    p_r, p_e, p_x = ficheros_sociedad(args.base, carpeta)
    cab_r, cab_e = cab_canon(p_r, 'recibidas'), cab_canon(p_e, 'emitidas')
    _, filas_r = leer_csv(p_r) if p_r else (None, [])
    _, filas_e = leer_csv(p_e) if p_e else (None, [])

    ctl_cab, ctl = leer_csv(os.path.join(args.base, 'SII_control_descargas.csv'))
    ctl_cab = ctl_cab or CAB_CTL
    ctl = ctl + completar_control(ctl, nif, nombre, h)
    idx = {(c[0], c[1], int(c[3]), int(c[4])): c for c in ctl}

    nuevos = {LIBRO_R: OrderedDict(), LIBRO_E: OrderedDict()}
    for res in d['resultados']:
        libro = LIBRO_R if res['libro'] == 'R' else LIBRO_E
        y, p = int(res['ej']), int(res['per'])
        c = idx[(libro, nif, y, p)]
        antes = c[6]
        if not res.get('ok'):
            motivo = motivo_descarga(res)
            c[8] = 'Error en la descarga del %s: %s' % (hoy_txt, motivo[:150])
            informe['errores'].append({'libro': libro, 'periodo': '%d/%02d' % (y, p), 'error': motivo})
            continue
        try:
            cab_l = cab_r if libro == LIBRO_R else cab_e
            txt = res.get('csv') or ''
            if res.get('fichero'):  # el ZIP que ha guardado descargar.ps1 junto al JSON
                txt = leer_zip_aeat(os.path.join(dir_descarga, res['fichero']))
            rows = parsear_export(txt, cab_l)
            # seguridad: todo lo descargado tiene que ser de esta sociedad y de este periodo
            cn = [norm_cab(x) for x in cab_l]
            i_t, i_y, i_p = cn.index('NIFTitular'), cn.index('Ejercicio'), cn.index('Periodo')
            validos = {nif.upper()} | NIF_ANTERIORES.get(nif.upper(), set())
            malos = [r for r in rows if r[i_t].strip().upper() not in validos or int(r[i_y]) != y or int(r[i_p]) != p]
            if malos:
                raise ValueError('la descarga trae %d registros de otro titular o periodo (p. ej. %s %s/%s)' % (
                    len(malos), malos[0][i_t], malos[0][i_y], malos[0][i_p]))
        except Exception as e:  # cabecera cambiada, ZIP dañado, registros de otro titular...: no se tocan los datos
            c[8] = 'Error al leer la descarga del %s: %s' % (hoy_txt, str(e)[:150])
            informe['errores'].append({'libro': libro, 'periodo': '%d/%02d' % (y, p), 'error': str(e)})
            continue
        nuevos[libro][(str(y), '%02d' % p)] = rows
        cerrado = h >= periodo_cierre(y, p)
        n = len(rows)
        if cerrado:
            c[5], c[6], c[8] = ('Descargado', str(n), '') if n else ('Sin datos', '', OBS_SIN)
        else:
            c[5], c[6], c[8] = 'Parcial', str(n), OBS_PARCIAL
        c[7] = hoy_txt
        informe['periodos'].append({'libro': libro, 'periodo': '%d/%02d' % (y, p), 'estado': c[5],
                                    'registros': n, 'registros_antes': antes})

    filas_r = fusionar(filas_r, nuevos[LIBRO_R], cab_r)
    filas_e = fusionar(filas_e, nuevos[LIBRO_E], cab_e)

    # años y nombres de fichero: nombres fijos, sin años
    anio_fin = h.year
    anios = list(range(ANIO_INICIAL, anio_fin + 1))
    pref = nombre_pref(carpeta)
    n_r = os.path.join(carpeta, '%s_Facturas_Recibidas.csv' % pref)
    n_e = os.path.join(carpeta, '%s_Facturas_Emitidas.csv' % pref)
    n_x = os.path.join(carpeta, '%s_Libros_Registro.xlsx' % pref)
    escribir_csv(os.path.join(out, n_r), cab_r, filas_r)
    escribir_csv(os.path.join(out, n_e), cab_e, filas_e)
    ficheros += [n_r, n_e]

    # control global (orden: libro/NIF según aparición, luego ejercicio/periodo)
    orden = []
    for c in ctl:
        if (c[0], c[1]) not in orden:
            orden.append((c[0], c[1]))
    pos = {k: i for i, k in enumerate(orden)}
    ctl.sort(key=lambda c: (pos[(c[0], c[1])], int(c[3]), int(c[4])))
    escribir_csv(os.path.join(out, 'SII_control_descargas.csv'), ctl_cab, ctl)
    ficheros.append('SII_control_descargas.csv')

    # sociedades
    soc_cab, socs = cargar_sociedades(args.base)
    ctl_nif = [c for c in ctl if c[1] == nif]
    for srow in socs:
        if srow[0] == nif:
            rc, rr, rf = resumen_sociedad(ctl_nif, LIBRO_R)
            ec, er, ef = resumen_sociedad(ctl_nif, LIBRO_E)
            srow[3:9] = [rc, rr, rf, ec, er, ef]
    escribir_csv(os.path.join(out, CD, 'SII_Sociedades.csv'), soc_cab, socs)
    ficheros.append(os.path.join(CD, 'SII_Sociedades.csv'))

    # libro Excel de la sociedad
    fest = festivos(range(min(anios), max(anios) + 2) if anios else [])
    XL.libro_sociedad(nombre, nif, cab_r, filas_r, cab_e, filas_e, ctl_nif, fest, leer_conclusiones(p_x), anios).save(os.path.join(out, n_x))
    ficheros.append(n_x)

    # las filas de esta sociedad para el consolidado, que se escribe una sola vez al terminar (consolidar)
    CONS.guardar_pendiente(out, nif, CONS.nuevas_filas(nif, nombre, cab_r, filas_r, cab_e, filas_e))

    informe['no_copiados'] = publicar(out, args.base, ficheros)
    with open(os.path.join(out, 'informe_%s.json' % pref), 'w', encoding='utf-8') as f:
        json.dump(informe, f, ensure_ascii=False, indent=1, default=str)


def _excel_consolidado(dir_csv, out, socs, soc_cab, ctl, ctl_cab, hoy_txt, nota):
    # las rutas, no las filas: el Excel lee los CSV en flujo y no los carga en memoria
    datos = {k: (os.path.join(dir_csv, fn), CONS.CABECERAS[k]) for k, fn in CONS.FICHEROS.items()}
    cerr = sorted({srow[3] for srow in socs if srow[3]})
    cobertura = ('sociedades cerradas hasta %s (según SII_Sociedades.csv). %s. Los periodos Parciales '
                 'deben volver a descargarse tras el día 16 del mes siguiente.' % (', '.join(cerr) if cerr else '-', nota))
    wbc = XL.consolidado(socs, soc_cab, ctl, ctl_cab, datos, hoy_txt, cobertura)
    n_c = os.path.join(CD, 'SII_Consolidado.xlsx')
    os.makedirs(os.path.join(out, CD), exist_ok=True)
    wbc.save(os.path.join(out, n_c))
    return n_c


def publicar(out, base, ficheros):
    """Copia los ficheros generados en 'out' a su sitio en 'base'. Devuelve los que no se pudieron copiar
    (normalmente porque están abiertos en Excel); esos se quedan en 'out' y se regeneran en la siguiente ejecución."""
    fallos = []
    for rel in ficheros:
        src, dst = os.path.join(out, rel), os.path.join(base, rel)
        # el temporal empieza por «~$»: OneDrive no lo sube, y en una carpeta compartida nadie ve un fichero a medias
        tmp = os.path.join(os.path.dirname(dst), '~$' + os.path.basename(dst) + '.tmp')
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, tmp)
            reemplazar(tmp, dst)
        except OSError as e:
            fallos.append({'fichero': rel, 'error': str(e)})
            try:
                os.remove(tmp)
            except OSError:
                pass
    return fallos


def cmd_consolidar(args):
    """El final de la descarga: reescribe una sola vez los 4 CSV de CONSOLIDADO con las filas que han dejado preparadas
    las sociedades descargadas, los publica y regenera SII_Consolidado.xlsx a partir de
    esos CSV nuevos (aunque alguno no se haya podido copiar por estar abierto). Imprime un JSON con lo hecho."""
    h = hoy(args)
    hoy_txt = h.strftime('%d/%m/%Y')
    pend = CONS.pendientes(args.out)
    res = OrderedDict(sociedades=list(pend), ficheros=[], no_copiados=[])
    if pend:
        dir_csv = os.path.join(args.out, CD)
        filas = CONS.fusionar(os.path.join(args.base, CD), pend, dir_csv)
        res['filas'] = {k: {'antes': a, 'despues': d} for k, (a, d) in filas.items()}
        csvs = [os.path.join(CD, fn) for fn in CONS.FICHEROS.values()]
        res['ficheros'] += csvs
        res['no_copiados'] += publicar(args.out, args.base, csvs)
        try:  # los CSV ya están al día: si el Excel falla, se dice, pero no se deshace lo anterior
            soc_cab, socs = cargar_sociedades(args.base)
            ctl_cab, ctl = leer_csv(os.path.join(args.base, 'SII_control_descargas.csv'))
            n_c = _excel_consolidado(dir_csv, args.out, socs, soc_cab, ctl, ctl_cab or CAB_CTL, hoy_txt,
                                     'Actualizado el %s' % hoy_txt)
            res['ficheros'].append(n_c)
            res['no_copiados'] += publicar(args.out, args.base, [n_c])
        except Exception as e:  # noqa: BLE001
            res['error_excel'] = '%s: %s' % (type(e).__name__, str(e)[:300])
    print(json.dumps(res, ensure_ascii=True))


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    a = sp.add_parser('periodos', help='los meses que toca pedir de cada sociedad')
    a.add_argument('--revisar', type=int, default=0, help='nº de meses ya cerrados que se vuelven a descargar')
    a.add_argument('--todo', action='store_true', help='todos los meses desde ANIO_INICIAL')
    a.add_argument('--salida', required=True, help='el JSON que se escribe')
    b = sp.add_parser('aplicar', help='lo que se acaba de descargar de una sociedad')
    b.add_argument('--descarga', required=True, help='el JSON de descargar.ps1, con sus ZIP al lado')
    c = sp.add_parser('consolidar', help='al final de la descarga: los CSV de CONSOLIDADO de una vez y el Excel')
    for p in (a, b, c):
        p.add_argument('--base', required=True)
        p.add_argument('--hoy', help='otro día (aaaa-mm-dd), para las pruebas')
    for p in (b, c):
        p.add_argument('--out', required=True)
    args = ap.parse_args()
    global CD
    CD = carpeta_consolidado(args.base)
    {'periodos': cmd_periodos, 'aplicar': cmd_aplicar, 'consolidar': cmd_consolidar}[args.cmd](args)


if __name__ == '__main__':
    main()
