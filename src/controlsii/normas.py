"""Las normas del IVA, del 349 y del 347 en la Ayuda: preguntas cortas, contestadas con palabras propias, y de dónde sale cada respuesta.

El contenido está en normas_iva.py, normas_349.py y normas_347.py. Cada pregunta lleva sus fuentes, artículos del BOE o páginas de la AEAT, por su
clave en FUENTES: la ventana y la consola piden una clave, nunca una dirección. Es un resumen, no un texto oficial: lo que vale es la norma. Para
repasarlo: abrir cada fuente, corregir lo que haya cambiado y poner la fecha en REVISADO.
"""
REVISADO = '26/12/2026'  # la última vez que se comparó con sus fuentes
_BOE = 'https://www.boe.es/buscar/act.php?id='
_SEDE = 'https://sede.agenciatributaria.gob.es/Sede/'
_INF347 = _SEDE + 'todas-gestiones/impuestos-tasas/declaraciones-informativas/modelo-347-decla_____racion-anual-operaciones-personas_/'
_INF349 = _SEDE + 'todas-gestiones/impuestos-tasas/declaraciones-informativas/modelo-349-decla_____n-recapitulativa-operaciones-intracomunitarias_/'
_MANUAL349 = _SEDE + 'ayuda/manuales-videos-folletos/manuales-practicos/manual-iva-2026/capitulo-09-declaraciones-informativas-iva-379/declaracion-recapitulativa-operac-intracomunitarias-modelo-349/'
_MANUAL = _SEDE + 'ayuda/manuales-videos-folletos/manuales-practicos/manual-iva-2026/'
_CALENDARIO = _SEDE + 'ayuda/calendario-contribuyente/calendario-contribuyente-2027/'
_SII = _SEDE + 'impuestos-tasas/iva/iva-libros-registro-iva-traves-aeat/'
# de la Ley del IVA (liva), su Reglamento (riva), la Ley General Tributaria (lgt) y el Reglamento de gestión (rgat, el Real Decreto 1065/2007), cada artículo
FUENTES = {
    'aeat-3-libro-registro-facturas-expedidas': _SII + 'preguntas-frecuentes/3-libro-registro-facturas-expedidas.html',
    'aeat-4-libro-registro-facturas-recibidas': _SII + 'preguntas-frecuentes/4-libro-registro-facturas-recibidas.html',
    'aeat-6-libro-registro-determinadas-operaciones-in': _SII + 'preguntas-frecuentes/6-libro-registro-determinadas-operaciones-intracomunitarias.html',
    'aeat-7-suministro-otras-operaciones-con-caracter': _SII + 'preguntas-frecuentes/7-suministro-otras-operaciones________con-caracter-anual.html',
    'aeat-adquisiciones-entregas-intracomunitarias': _SEDE + 'iva/iva-operaciones-comercio-exterior/adquisiciones-entregas-intracomunitarias.html',
    'aeat-adquisiciones-intracomunitarias': _MANUAL + 'capitulo-04-sujetos-pasivos-repercusion-impositivo/cuando-se-producen-operaciones-efectos-devengo/adquisiciones-intracomunitarias.html',
    'aeat-autoliquidacion-rectificativa-303': _SEDE + 'todas-gestiones/impuestos-tasas/iva/modelo-303-iva-autoliquidacion_/autoliquidacion-rectificativa.html',
    'aeat-concepto-bienes-inversion': _MANUAL + 'capitulo-05-deducciones-devoluciones/deducciones/regularizacion-deducciones-bienes-inversion/concepto-bienes-inversion.html',
    'aeat-contenido-grupo-entidades': _MANUAL + 'capitulo-06-regimenes-especiales-iva/regimen-especial-grupo-entidades/contenido-grupo-entidades.html',
    'aeat-contenido-modelo-349': _MANUAL349 + 'contenido-modelo-349.html',
    'aeat-cuando-se-puede-deducir': _MANUAL + 'capitulo-05-deducciones-devoluciones/deducciones/cuando-se-puede-deducir.html',
    'aeat-cuestiones-generales-sobre-servicio-pre303': _SEDE + 'iva/pre-303/preguntas-frecuentes/cuestiones-generales-sobre-servicio-pre303_.html',
    'aeat-cuestiones-relevantes': _SEDE + 'declaraciones-informativas-otros-impuestos-tasas/campana-declaraciones-informativas-2026/cuestiones-relevantes.html',
    'aeat-cumplimentacion-347': _INF347 + 'cumplimentacion.html',
    'aeat-declaracion-recapitulativa-operac-intracomun-349': _MANUAL + 'capitulo-09-declaraciones-informativas-iva-379/declaracion-recapitulativa-operac-intracomunitarias-modelo-349.html',
    'aeat-desglose-347': _INF347 + 'desglose.html',
    'aeat-entregas-bienes-prestaciones-servicios-deven': _MANUAL + 'capitulo-04-sujetos-pasivos-repercusion-impositivo/cuando-se-producen-operaciones-efectos-devengo/entregas-bienes-prestaciones-servicios-devengo.html',
    'aeat-excluidos-obligacion-presentar-modelo-347': _INF347 + 'excluidos-obligacion-presentar-modelo-347.html',
    'aeat-forma-presentacion-347': _INF347 + 'forma-presentacion.html',
    'aeat-formas-presentacion-349': _MANUAL349 + 'formas-presentacion.html',
    'aeat-hasta-1-febrero': _CALENDARIO + 'calendario-anual/febrero/hasta-1-febrero.html',
    'aeat-identificacion-realizar-operaciones-otros-em': _SEDE + 'iva/iva-operaciones-comercio-exterior/identificacion-realizar-operaciones-otros-empresarios-ue.html',
    'aeat-importe-operaciones-347': _INF347 + 'importe-operaciones.html',
    'aeat-imputacion-temporal-347': _INF347 + 'imputacion-temporal.html',
    'aeat-informacion-adicional': _SEDE + 'iva/pre-303/2026/informacion-adicional.html',
    'aeat-instrucciones-02-12-2t-4t-2026-303': _SEDE + 'todas-gestiones/impuestos-tasas/iva/modelo-303-iva-autoliquidacion_/instrucciones-2026/instrucciones-02-12-2t-4t-2026.html',
    'aeat-instrucciones-2026-303': _SEDE + 'todas-gestiones/impuestos-tasas/iva/modelo-303-iva-autoliquidacion_/instrucciones-2026.html',
    'aeat-instrucciones-322': _SEDE + 'todas-gestiones/impuestos-tasas/iva/modelo-322-iva-dades-modelo-mensual_/instrucciones.html',
    'aeat-instrucciones-353': _SEDE + 'todas-gestiones/impuestos-tasas/iva/modelo-353-iva-tidades-modelo-mensual_/instrucciones.html',
    'aeat-intrastat-estadistica-comercio-intracomunita': _CALENDARIO + 'informacion-sobre-presentacion-modelos-no-periodicos/intrastat-estadistica-comercio-intracomunitario.html',
    'aeat-iva-deducible': _SEDE + 'iva/pre-303/2026/iva-deducible.html',
    'aeat-iva-devengado': _SEDE + 'iva/pre-303/2026/iva-devengado.html',
    'aeat-modelo-303': _SEDE + 'ayuda/consultas-informaticas/presentacion-declaraciones-ayuda-tecnica/modelo-303.html',
    'aeat-modelo-322': _SEDE + 'ayuda/consultas-informaticas/presentacion-declaraciones-ayuda-tecnica/modelo-322.html',
    'aeat-modelo-349-presentacion-mediante-formulario': _SEDE + 'ayuda/consultas-informaticas/declaraciones-informativas-ayuda-tecnica/modelos-349-720/modelo-349-presentacion-mediante-formulario.html',
    'aeat-modelo-353': _SEDE + 'ayuda/consultas-informaticas/presentacion-declaraciones-ayuda-tecnica/modelo-353.html',
    'aeat-modelos-300-399': _SEDE + 'ayuda/disenos-registro/modelos-300-399.html',
    'aeat-modificacion-base-imponible': _MANUAL + 'capitulo-04-sujetos-pasivos-repercusion-impositivo/importe-sobre-que-se-aplica-bi/entregas-bienes-prestaciones-servicios/modificacion-base-imponible.html',
    'aeat-nif-iva-modelo-349': _SEDE + 'iva/iva-operaciones-comercio-exterior/consecuencias-brexit-iva-partir-1-2021/nif-iva-modelo-349.html',
    'aeat-nota-informativa-349': _SEDE + 'impuestos-tasas/declaraciones-informativas/modelo-349-decla_____n-recapitulativa-operaciones-intracomunitarias_/nota-informativa.html',
    'aeat-novedades-ano': _CALENDARIO + 'novedades-ano.html',
    'aeat-novedades-normativa-2026': _SEDE + 'iva/novedades-iva/novedades-normativa-2026.html',
    'aeat-obligacion-presentar-declaracion-plazos-pres': _SEDE + 'aduanas/intrastat-obligaciones-estadisticas/obligacion-presentar-declaracion-plazos-presentacion.html',
    'aeat-obligaciones-especificas': _MANUAL + 'capitulo-06-regimenes-especiales-iva/regimen-especial-grupo-entidades/obligaciones-especificas.html',
    'aeat-obligados-presentar-modelo-347': _INF347 + 'obligados-presentar-modelo-347.html',
    'aeat-operaciones-excluidas-modelo-347': _INF347 + 'operaciones-excluidas-modelo-347.html',
    'aeat-plazo-presentacion-modelo-303': _SEDE + 'iva/presentar-declaracion-iva-modelo-303/plazo-presentacion-modelo-303.html',
    'aeat-plazos-presentacion-347': _INF347 + 'plazos-presentacion.html',
    'aeat-plazos-presentacion-349': _INF349 + 'plazos-presentacion.html',
    'aeat-plazos-presentacion-autoliquidaciones-domici': _CALENDARIO + 'plazos-presentacion-autoliquidaciones-domiciliacion-bancaria.html',
    'aeat-pre-303': _SEDE + 'iva/pre-303.html',
    'aeat-preguntas-frecuentes': _SII + 'preguntas-frecuentes.html',
    'aeat-preguntas-frecuentes-347': _INF347 + 'preguntas-frecuentes.html',
    'aeat-procedimiento-regularizacion': _MANUAL + 'capitulo-05-deducciones-devoluciones/deducciones/regularizacion-deducciones-bienes-inversion/procedimiento-regularizacion.html',
    'aeat-prorrata-general': _MANUAL + 'capitulo-05-deducciones-devoluciones/deducciones/regla-prorrata/prorrata-general.html',
    'aeat-rectificacion-deducciones': _MANUAL + 'capitulo-05-deducciones-devoluciones/deducciones/rectificacion-deducciones.html',
    'aeat-rectificaciones-349': _MANUAL349 + 'rectificaciones.html',
    'aeat-requisitos-redeme': _MANUAL + 'capitulo-08-gestion-iva/devoluciones/devoluciones-suj-pasivos-registro-devoluc-mensual/requisitos-redeme.html',
    'aeat-se-efectua-deduccion': _MANUAL + 'capitulo-05-deducciones-devoluciones/deducciones/se-efectua-deduccion.html',
    'aeat-servicios-especificos-sii': _SEDE + 'iva/pre-303/servicios-especificos-sii.html',
    'aeat-tipos-impositivos': _MANUAL + 'capitulo-01-novedades-destacar-2026/tipos-impositivos.html',
    'aeat-vencimientos-dias-inhabiles-sabados-festivos': _CALENDARIO + 'recuerde/vencimientos-dias-inhabiles-sabados-festivos.html',
    'boe2007n20484-1': _BOE + 'BOE-A-2007-20484#a1',
    'boe2008n20953-1': _BOE + 'BOE-A-2008-20953#a1',
    'boe2008n20955-1': _BOE + 'BOE-A-2008-20955#a1',
    'boe2009n10326-3': _BOE + 'BOE-A-2009-10326#a3',
    'boe2009n10326-anii': _BOE + 'BOE-A-2009-10326#anii',
    'boe2009n18472-1': _BOE + 'BOE-A-2009-18472#a1',
    'boe2012n14696-11': _BOE + 'BOE-A-2012-14696#a11',
    'boe2012n14696-15': _BOE + 'BOE-A-2012-14696#a15',
    'boe2013n12385': _BOE + 'BOE-A-2013-12385',
    'boe2013n12385-6': _BOE + 'BOE-A-2013-12385#a6',
    'boe2014n9740': _BOE + 'BOE-A-2014-9740',
    'boe2015n10143': _BOE + 'BOE-A-2015-10143',
    'boe2015n10565-30': _BOE + 'BOE-A-2015-10565#a30',
    'boe2018n14901': _BOE + 'BOE-A-2018-14901',
    'boe2024n16129': 'https://www.boe.es/buscar/doc.php?id=BOE-A-2024-16129',
    'boe2025n25390': _BOE + 'BOE-A-2025-25390',
    'boe2026n1761': 'https://www.boe.es/buscar/doc.php?id=BOE-A-2026-1761',
    'boe2026n20265': _BOE + 'BOE-A-2026-20265',
    'boe2026n24701': 'https://www.boe.es/buscar/doc.php?id=BOE-A-2026-24701',
    'boe2026n26916': 'https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-26916',
    'boe2026n27040': 'https://www.boe.es/buscar/doc.php?id=BOE-A-2026-27040',
    'boe2026n5843': 'https://www.boe.es/buscar/doc.php?id=BOE-A-2026-5843',
    'lgt': _BOE + 'BOE-A-2003-23186',
    'lgt-120': _BOE + 'BOE-A-2003-23186#a120',
    'lgt-122': _BOE + 'BOE-A-2003-23186#a122',
    'lgt-188': _BOE + 'BOE-A-2003-23186#a188',
    'lgt-191': _BOE + 'BOE-A-2003-23186#a191',
    'lgt-194': _BOE + 'BOE-A-2003-23186#a194',
    'lgt-195': _BOE + 'BOE-A-2003-23186#a195',
    'lgt-198': _BOE + 'BOE-A-2003-23186#a198',
    'lgt-199': _BOE + 'BOE-A-2003-23186#a199',
    'lgt-27': _BOE + 'BOE-A-2003-23186#a27',
    'lgt-65': _BOE + 'BOE-A-2003-23186#a65',
    'lgt-93': _BOE + 'BOE-A-2003-23186#a93',
    'liva': _BOE + 'BOE-A-1992-28740',
    'liva-100': _BOE + 'BOE-A-1992-28740#a100',
    'liva-102': _BOE + 'BOE-A-1992-28740#a102',
    'liva-103': _BOE + 'BOE-A-1992-28740#a103',
    'liva-104': _BOE + 'BOE-A-1992-28740#a104',
    'liva-105': _BOE + 'BOE-A-1992-28740#a105',
    'liva-106': _BOE + 'BOE-A-1992-28740#a106',
    'liva-107': _BOE + 'BOE-A-1992-28740#a107',
    'liva-108': _BOE + 'BOE-A-1992-28740#a108',
    'liva-109': _BOE + 'BOE-A-1992-28740#a109',
    'liva-110': _BOE + 'BOE-A-1992-28740#a110',
    'liva-114': _BOE + 'BOE-A-1992-28740#a114',
    'liva-115': _BOE + 'BOE-A-1992-28740#a115',
    'liva-116': _BOE + 'BOE-A-1992-28740#a116',
    'liva-121': _BOE + 'BOE-A-1992-28740#a121',
    'liva-161': _BOE + 'BOE-A-1992-28740#a161',
    'liva-163nonies': _BOE + 'BOE-A-1992-28740#a163nonies',
    'liva-163octies': _BOE + 'BOE-A-1992-28740#a163octies',
    'liva-163quinquies': _BOE + 'BOE-A-1992-28740#a163quinquies',
    'liva-163sexies': _BOE + 'BOE-A-1992-28740#a163sexies',
    'liva-171': _BOE + 'BOE-A-1992-28740#a171',
    'liva-25': _BOE + 'BOE-A-1992-28740#a25',
    'liva-26': _BOE + 'BOE-A-1992-28740#a26',
    'liva-69': _BOE + 'BOE-A-1992-28740#a69',
    'liva-70': _BOE + 'BOE-A-1992-28740#a70',
    'liva-75': _BOE + 'BOE-A-1992-28740#a75',
    'liva-76': _BOE + 'BOE-A-1992-28740#a76',
    'liva-77': _BOE + 'BOE-A-1992-28740#a77',
    'liva-79': _BOE + 'BOE-A-1992-28740#a79',
    'liva-80': _BOE + 'BOE-A-1992-28740#a80',
    'liva-84': _BOE + 'BOE-A-1992-28740#a84',
    'liva-89': _BOE + 'BOE-A-1992-28740#a89',
    'liva-90': _BOE + 'BOE-A-1992-28740#a90',
    'liva-91': _BOE + 'BOE-A-1992-28740#a91',
    'liva-92': _BOE + 'BOE-A-1992-28740#a92',
    'liva-94': _BOE + 'BOE-A-1992-28740#a94',
    'liva-95': _BOE + 'BOE-A-1992-28740#a95',
    'liva-96': _BOE + 'BOE-A-1992-28740#a96',
    'liva-97': _BOE + 'BOE-A-1992-28740#a97',
    'liva-98': _BOE + 'BOE-A-1992-28740#a98',
    'liva-99': _BOE + 'BOE-A-1992-28740#a99',
    'orden347-10': _BOE + 'BOE-A-2008-16973#a10',
    'orden347-anexo': _BOE + 'BOE-A-2008-16973#an',
    'orden349': _BOE + 'BOE-A-2010-5098',
    'rgat': _BOE + 'BOE-A-2007-15984',
    'rgat-31': _BOE + 'BOE-A-2007-15984#a31',
    'rgat-32': _BOE + 'BOE-A-2007-15984#a32',
    'rgat-33': _BOE + 'BOE-A-2007-15984#a33',
    'rgat-34': _BOE + 'BOE-A-2007-15984#a34',
    'rgat-35': _BOE + 'BOE-A-2007-15984#a35',
    'riva-24': _BOE + 'BOE-A-1992-28925#a24',
    'riva-28': _BOE + 'BOE-A-1992-28925#a28',
    'riva-30': _BOE + 'BOE-A-1992-28925#a30',
    'riva-61bis': _BOE + 'BOE-A-1992-28925#a61bis',
    'riva-61ter': _BOE + 'BOE-A-1992-28925#a61ter',
    'riva-62': _BOE + 'BOE-A-1992-28925#a62',
    'riva-69': _BOE + 'BOE-A-1992-28925#a69',
    'riva-7-2': _BOE + 'BOE-A-1992-28925#a7-2',
    'riva-71': _BOE + 'BOE-A-1992-28925#a71',
    'riva-74': _BOE + 'BOE-A-1992-28925#a74',
    'riva-79': _BOE + 'BOE-A-1992-28925#a79',
    'riva-80': _BOE + 'BOE-A-1992-28925#a80',
    'riva-81': _BOE + 'BOE-A-1992-28925#a81',
    'ue-32025l0516': 'https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX:32025L0516',
}


def url(clave):
    """La dirección de una fuente, o None si no está en la lista."""
    return FUENTES.get(clave) if isinstance(clave, str) else None


def pregunta(texto, fuentes, *respuesta):
    """fuentes: [(clave de FUENTES, cómo se cita)]. respuesta: párrafos o bloques, como en ayuda.py."""
    return {'pregunta': texto, 'fuentes': [list(f) for f in fuentes], 'respuesta': [['p', b] if isinstance(b, str) else list(b) for b in respuesta]}


def tema(clave, titulo, resumen, ir, *preguntas):
    """Un tema de la Ayuda (ayuda._tema), con el aviso de que no es un texto oficial. ir: la pantalla que abre su botón."""
    return {'clave': clave, 'titulo': titulo, 'resumen': resumen, 'ir': ir, 'bloques': [
        ['preguntas', list(preguntas)],
        ['nota', 'Resumen de Control SII, repasado el %s, a partir de las normas y las páginas de la AEAT que se enlazan en cada respuesta. No es un texto '
                 'oficial ni sustituye a tu asesor: si algo no coincide, vale lo que diga la norma.' % REVISADO]]}


def grupos():
    """Los temas del IVA, del 349 y del 347, como los de ayuda.guia."""
    from controlsii import normas_347, normas_349, normas_iva
    return normas_iva.GRUPOS + normas_349.GRUPOS + normas_347.GRUPOS
