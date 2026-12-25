"""Preguntas sobre el SII: un resumen, con palabras propias, de las preguntas frecuentes de la AEAT.

No es una copia del texto oficial: cada respuesta es corta y lleva a la pregunta de la AEAT de la que sale, que es la que
vale. La Ayuda lo enseña en la ventana y en la consola (ayuda.guia), con la fecha en que la AEAT actualizó cada apartado.

Cada pregunta oficial tiene un identificador fijo en la página («apartado:identificador» en las citas), que sirve para
abrirla justo ahí. Las 156 están citadas en alguna respuesta (tests/test_faq.py). Para saber qué ha cambiado la AEAT desde
la última revisión: herramientas/faq_aeat.py.
"""
import re

REVISADO = '22/12/2026'  # la última vez que se comparó este resumen con la página de la AEAT

_SEDE = 'https://sede.agenciatributaria.gob.es/Sede/'
_FAQ = _SEDE + 'impuestos-tasas/iva/iva-libros-registro-iva-traves-aeat/preguntas-frecuentes'
_AYUDA = 'https://www2.agenciatributaria.gob.es/wlpl/AVAC-CALC/'

# apartado de las preguntas frecuentes: (título, dirección, cuándo lo actualizó la AEAT)
APARTADOS = {
    1: ('Cuestiones generales', _FAQ + '.html', '13/10/2026'),
    2: ('Registro. Cuestiones comunes', _FAQ + '/2-registro-cuestiones-comunes.html', '17/12/2026'),
    3: ('Libro registro de facturas expedidas', _FAQ + '/3-libro-registro-facturas-expedidas.html', '13/10/2026'),
    4: ('Libro registro de facturas recibidas', _FAQ + '/4-libro-registro-facturas-recibidas.html', '25/11/2026'),
    5: ('Libro registro de bienes de inversión', _FAQ + '/5-libro-registro-bienes-inversion.html', '13/10/2026'),
    6: ('Libro registro de determinadas operaciones intracomunitarias',
        _FAQ + '/6-libro-registro-determinadas-operaciones-intracomunitarias.html', '13/10/2026'),
    7: ('Otras operaciones, una vez al año',
        _FAQ + '/7-suministro-otras-operaciones________con-caracter-anual.html', '13/10/2026'),
    8: ('Criterio de caja', _FAQ + '/8-cuestiones-especificas-regimen-especial-caja.html', '13/10/2026'),
    9: ('Agencias de viajes', _FAQ + '/9-cuestiones-especificas-regimen-especial-viaje.html', '13/10/2026'),
}
SITIOS = {
    'calculadora': _AYUDA + 'LanzadorCalculadoraPlazos',
    'asistente': _AYUDA + 'AsistenteSII',
    'pagina': _SEDE + 'iva/suministro-inmediato-informacion.html',
    'modelo322': _SEDE + 'procedimientoini/G407.shtml',
    'modelo353': _SEDE + 'procedimientoini/G408.shtml',
    'modelo303': _SEDE + 'procedimientoini/G414.shtml',
    'modelo349': _SEDE + 'procedimientoini/GI28.shtml',
}
SUFIJO = 'VgnVCM100000dc381e0aRCRD'  # el final de todos los identificadores


def url(clave):
    """La dirección de la AEAT que corresponde a un sitio, un apartado («2») o una pregunta («2:f28c6c3d02bc9510»), o None.
    Nunca sale de estas listas: la ventana pide una clave, no una dirección."""
    clave = str(clave)
    if clave in SITIOS:
        return SITIOS[clave]
    m = re.fullmatch(r'([1-9])(?::([0-9a-f]{16}))?', clave)
    if not m or int(m.group(1)) not in APARTADOS:
        return None
    return APARTADOS[int(m.group(1))][1] + ('#' + m.group(2) + SUFIJO if m.group(2) else '')


def _q(pregunta, citas, *respuesta):
    """citas: las preguntas oficiales de las que sale, separadas por espacios; el enlace abre la primera."""
    return {'pregunta': pregunta, 'citas': citas.split(),
            'respuesta': [['p', b] if isinstance(b, str) else list(b) for b in respuesta]}


def _tabla(columnas, *filas):
    return ('tabla', {'columnas': list(columnas), 'filas': [list(f) for f in filas]})


def _y(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' y ' + xs[-1]


def _t(clave, titulo, resumen, *preguntas):
    """Un tema de la ayuda (ayuda._tema), con la fuente al final."""
    usados = sorted({int(c.split(':')[0]) for q in preguntas for c in q['citas']})
    fuente = _y(['«%s» (%s)' % (APARTADOS[n][0], APARTADOS[n][2]) for n in usados])
    return {'clave': clave, 'titulo': titulo, 'resumen': resumen, 'ir': None, 'bloques': [
        ['preguntas', list(preguntas)],
        ['nota', 'Resumen de Control SII, repasado el %s, a partir de las preguntas frecuentes de la Agencia Tributaria: %s; '
                 'entre paréntesis, cuándo %s actualizó. No es un texto oficial: si algo no coincide, vale lo que dice la AEAT.'
                 % (REVISADO, fuente, 'los' if len(usados) > 1 else 'lo')]]}


_QUIEN = _t(
    'sii-quien', 'Quién está en el SII', 'Quién tiene que estar, cómo se entra y se sale, y qué deja de presentarse',
    _q('¿Qué es el SII?', '1:5adc795accac9510 1:23ee795accac9510',
       'El Suministro Inmediato de Información es la forma de llevar los libros registro del IVA en la sede electrónica de la '
       'AEAT: los datos de cada factura se envían pocos días después de expedirla o de contabilizarla. Son cuatro libros: '
       'facturas expedidas, facturas recibidas, bienes de inversión y determinadas operaciones intracomunitarias.'),
    _q('¿Quién tiene que estar?', '1:191d795accac9510',
       'Quien liquida el IVA cada mes:',
       ('lista', ['las grandes empresas, que facturan más de 6.010.121,04 €;',
                  'los inscritos en el registro de devolución mensual (REDEME);',
                  'los grupos de IVA;',
                  'desde 2025, los titulares de depósitos fiscales de gasolinas, gasóleos o biocarburantes y quienes sacan esos '
                  'productos de ellos.']),
       'Los demás pueden entrar si quieren.'),
    _q('¿Y una empresa no establecida en España?', '1:525d795accac9510',
       'También, si es sujeto pasivo del IVA aquí y liquida cada mes. Se libra la que solo hace adquisiciones '
       'intracomunitarias exentas (art. 26.Tres y Cuatro de la Ley del IVA), no presenta el 303 y, si recupera IVA, lo hace '
       'como no establecida.'),
    _q('¿Cómo se entra sin estar obligado?', '1:5dbd795accac9510',
       'Con el modelo 036 (casillas 143 y 532), en cualquier momento. Se está dentro desde el día siguiente al fin del periodo '
       'de liquidación en que se pide: quien liquida por trimestres y lo presenta en abril entra el 1 de julio, y sigue '
       'liquidando por trimestres.'),
    _q('¿Y cómo se sale?', '1:331e795accac9510 1:03fd795accac9510',
       'Quien entró por su cuenta se queda, como poco, el año natural para el que lo pidió. Después puede renunciar en el 036 '
       'de noviembre, con efecto el 1 de enero siguiente.'),
    _q('¿Cuándo se deja de estar obligado?', '1:cd5e795accac9510',
       'Al quedar excluido del REDEME (desde el primer día del periodo en que se notifica) o al dejar el grupo de IVA, salvo '
       'que se siga liquidando cada mes por otro motivo. Quien sale vuelve a presentar el 347 y el 390.'),
    _q('¿Hay que presentar el 347 y el 390?', '1:01da6c3d02bc9510 1:083b6c3d02bc9510 1:e2d86c3d02bc9510',
       'No. Tampoco los del año en que se entra, aunque sea a mitad.'),
    _q('¿Se envían las facturas?', '1:9340795accac9510 1:5f37795accac9510 2:e5ab6c3d02bc9510',
       'No, solo sus datos: quién, número, fechas, bases, tipos, cuotas y qué clase de operación es, con claves. También '
       'algunos que antes solo estaban en la propia factura o en el 347, como la referencia catastral de un local alquilado.'),
    _q('¿Cómo se envían?', '2:516b6c3d02bc9510 2:b1fb6c3d02bc9510 2:6ccb4519a48ba510',
       'Casi siempre lo hace el programa de contabilidad o de facturación, por servicio web, con un máximo de 10.000 registros '
       'en cada envío. Si son pocas facturas, se pueden escribir en un formulario de la sede. Los puede enviar otro, como '
       'apoderado o colaborador social; el titular de los libros sigue siendo la empresa.'),
    _q('¿Quién los envía en un grupo de IVA?', '2:36406c3d02bc9510', 'Cada sociedad, los suyos.'),
    _q('¿Y con el domicilio fiscal en Navarra o el País Vasco?', '1:7ac1403bb1fd9510 1:5f71403bb1fd9510',
       'Se aplica la norma foral. Desde 2026, la estatal vale para quien el año anterior pasó de 12 millones de euros de '
       'operaciones e hizo el 75 % o más en territorio común (hasta 2025, el límite era de 10 millones). Quien opera en los dos '
       'territorios envía los registros a la Administración que sea competente para comprobarle.'),
    _q('¿Qué se envía al entrar?', '1:a95aae211faac510 2:e94d556cdc614610 1:69f1795accac9510',
       'Las facturas del primer mes o trimestre dentro del SII, con los plazos de siempre. Si se entra a mitad de año, también '
       'las que van del 1 de enero a ese día: hay hasta el final del año para enviarlas y basta con los datos básicos, con la '
       'clave de régimen **16** en las emitidas y **14** en las recibidas (o con las claves normales, si es más cómodo). Los '
       'alquileres de locales de negocio van siempre con la suya.'),
    _q('¿Y las facturas de antes de entrar?', '2:799c5bea884ad510 2:ef6d5bea884ad510',
       'Las del mismo año, siempre. Las de años anteriores, si después tienen algún efecto: por ejemplo, si se dan de baja, si '
       'se cobran o se pagan con criterio de caja, o si se corrigen porque un viajero recupera el IVA. Las rectificativas '
       'expedidas o recibidas ya dentro del SII se envían en cualquier caso, aunque corrijan periodos anteriores.'),
    _q('¿Y tras una fusión o una escisión?', '2:8a10556cdc614610',
       'La sucesora registra en sus propios libros lo que la otra dejó pendiente (recibidas sin registrar, rectificativas y '
       'cobros o pagos con criterio de caja), indicando el NIF y el nombre de la sociedad a la que sucede.'),
    _q('¿Qué ventajas tiene?', '1:e2d86c3d02bc9510',
       'Desaparecen el 347 y el 390, se ve lo que han declarado los clientes y proveedores que también están en el SII y, según '
       'la AEAT, las devoluciones y las comprobaciones tardan menos y hay menos requerimientos.'),
    _q('¿Dónde está regulado?', '1:de4a6c3d02bc9510',
       'En el Real Decreto 596/2016, que lo creó, y en la Orden HFP/417/2017, que fija qué datos se envían.'))

_PLAZOS = _t(
    'sii-plazos', 'Plazos de envío', 'Cuántos días hay para enviar cada factura y desde cuándo se cuentan',
    _q('¿Cuántos días hay?', '1:69f1795accac9510',
       _tabla(['Factura', 'Días hábiles', 'Y como tarde'],
              ['Emitida', '4 desde que se expide', 'el día 15 del mes siguiente al de la operación (su devengo)'],
              ['Emitida por el cliente o un tercero', '8 desde que se expide', 'lo mismo'],
              ['Recibida', '4 desde su registro contable', 'el día 15 del mes siguiente al periodo en que se deduce'],
              ['Importación', '4 desde el registro contable del documento de la aduana', 'lo mismo que una recibida'],
              ['Rectificativa', '4 desde que se expide o se registra', 'sin ese tope']),
       'La rectificativa recibida que aumenta el IVA que se dedujo tiene el plazo normal de las recibidas.'),
    _q('¿Qué días no se cuentan?', '1:69f1795accac9510',
       'Los sábados, los domingos y los festivos nacionales. Si el día 15 es uno de ellos, vale el siguiente que no lo sea. Los '
       'festivos de una comunidad o de un municipio cuentan como cualquier otro día.'),
    _q('¿La fecha de la factura o la de la operación?', '1:69f1795accac9510',
       'Las dos: los 4 días se cuentan desde la factura y el tope del día 15, desde la operación (el devengo del IVA). Una venta '
       'del 3 de septiembre de 2025 facturada el 10 de octubre tenía hasta el 15 de octubre, no hasta el 16.'),
    _q('¿Qué día se registra una factura recibida?', '1:69f1795accac9510',
       'El día en que entra en el programa de contabilidad, aunque el asiento lleve otra fecha. De las que aún no has enviado, '
       'Control SII no puede saberlo: al comparar cuenta desde la fecha contable de tu libro de IVA o, si no la trae, desde la '
       'de la factura.'),
    _q('¿Hasta cuándo puedo deducir una recibida en el mes anterior?', '4:9f9f232149cd9510 1:69f1795accac9510',
       'Si la recibiste en ese mes, enviándola en sus 4 días y, como tarde, el día 15. Una recibida el 30 de septiembre de 2025 '
       'y registrada el 10 de octubre podía ir en el periodo 09, hasta el 15 de octubre, o en el 10, hasta el 16. Si no consta '
       'cuándo llegó, se deduce desde el mes en que se registra.'),
    _q('¿Y una entrega intracomunitaria?', '1:69f1795accac9510',
       'Su IVA se devenga al expedir la factura o, como muy tarde, el día 15 del mes siguiente al transporte, que es el último '
       'para expedirla. Por eso una que salió el 19 de junio de 2025 y se facturó el 15 de julio tenía hasta el 21 de julio.'),
    _q('¿Y si la factura la expide el cliente o un tercero?', '3:f4256c3d02bc9510 1:14b7795accac9510',
       'Son 8 días en vez de 4. Hay que comunicarlo con el modelo 036 (casillas 739 y 740) y, en el libro, marcar la factura '
       'como emitida por terceros o por el destinatario.'),
    _q('¿Y los otros dos libros?', '1:69f1795accac9510',
       'Las determinadas operaciones intracomunitarias, 4 días desde que los bienes salen o se reciben. Los bienes de '
       'inversión, una vez al año, hasta el 30 de enero.'),
    _q('¿Y si un fallo técnico impide enviar a tiempo?', '2:cbaeae211faac510',
       'Si no depende de ti y puedes acreditarlo, tienes cuatro días naturales más desde que acaba el plazo.'),
    _q('¿Para qué es la marca de que no se pudo cumplir el plazo?', '2:6bb1556cdc614610',
       'Solo para unos casos contados: no se podía saber con certeza que se pasaba a ser gran empresa o que cambiaba la '
       'Administración competente, o el alta en el REDEME se pidió con el periodo ya empezado.'),
    _q('¿Cómo calculo un plazo concreto?', '1:69f1795accac9510',
       'La AEAT tiene una herramienta que da el último día de envío de cada factura.',
       ('enlaces', [['calculadora', 'Abrir la calculadora de plazos de la AEAT', '']])))

_CORREGIR = _t(
    'sii-corregir', 'Corregir facturas y registros', 'Qué hacer cuando algo está mal en el SII o en la propia factura',
    _q('La factura está bien, pero se envió mal', '2:f28c6c3d02bc9510',
       'Se vuelve a enviar con el mismo número y el tipo de comunicación **A1** (modificación). Hay hasta el día 15 del mes '
       'siguiente al periodo en que se descubre el error.'),
    _q('Se envió con el emisor, el número o la fecha de expedición equivocados', '2:334e6c3d02bc9510 2:f28c6c3d02bc9510',
       'Esos tres datos identifican la factura y no se pueden modificar: hay que dar de baja el registro (anularlo) y enviarlo '
       'otra vez como alta (**A0**).'),
    _q('La factura no tenía que haberse emitido', '2:334e6c3d02bc9510',
       'Se da de baja su registro. Si hace falta otra correcta, se envía como alta, con otro número u otra fecha de expedición.'),
    _q('Lo que está mal es la factura', '2:9e0d6c3d02bc9510',
       'Hay que hacer una factura rectificativa y enviarla como alta (**A0**), con su tipo:',
       _tabla(['Tipo', 'Cuándo'],
              ['R1', 'error de derecho y cambios de la base del art. 80.Uno, Dos y Seis de la Ley del IVA, como descuentos o '
                     'devoluciones'],
              ['R2', 'el cliente está en concurso de acreedores'],
              ['R3', 'la deuda es incobrable'],
              ['R4', 'cualquier otro motivo'],
              ['R5', 'la que se corrige es una factura simplificada'])),
    _q('¿Por sustitución o por diferencias?', '2:8aad6c3d02bc9510 2:ba2e6c3d02bc9510',
       'Valen las dos. Si una factura de 500 € más 105 € de IVA tenía que ser de 400 € más 84 €:',
       _tabla(['Forma', 'Base y cuota', 'Rectificadas'],
              ['Sustitución (S)', '400 y 84', '500 y 105'],
              ['Sustitución, con dos registros', 'un abono (F1) de −500 y −105, y la rectificativa de 400 y 84', '0 y 0'],
              ['Diferencias (I)', '−100 y −21', 'no se ponen'])),
    _q('¿Qué fecha de operación y qué periodo lleva?', '2:d6ce6c3d02bc9510 2:910f6c3d02bc9510 3:38c0232149cd9510',
       'La fecha de operación de la factura que corrige o, si corrige varias, la de la más reciente. El periodo es aquel en que '
       'se rectifica la declaración, según el art. 89 de la Ley del IVA; no tiene por qué ser el de la factura original.'),
    _q('¿Hay que decir qué facturas corrige?', '2:373e6c3d02bc9510',
       'No es obligatorio. Si se dice, con el número y la fecha de cada una.'),
    _q('¿Y si el SII rechazó la factura original?', '2:334e6c3d02bc9510 2:6b3c6c3d02bc9510',
       'Si el fallo era del envío, se corrige y se repite. Si hay que hacer una rectificativa, va por sustitución (**S**), con '
       'la base y la cuota rectificadas a cero.'),
    _q('Me ha llegado una rectificativa: ¿tengo que marcarla?', '4:3f30af1ffc1fb510',
       'Es opcional: puede ir como una factura más (**F1**), con los importes y el signo que traiga. Solo es obligatorio si es por '
       'sustitución y trae importes rectificados distintos de cero. Si solo dedujiste una parte del IVA, la cuota rectificada '
       'es esa parte.'),
    _q('Un envío volvió con errores: ¿lo repito entero?', '2:6b3c6c3d02bc9510',
       'No, solo las facturas rechazadas. Las aceptadas con errores ya están en el SII, con un dato por corregir.'))

_CUADRE = _t(
    'sii-cuadre', 'Cuadre con clientes y proveedores', 'Cómo compara la AEAT lo que declaran las dos partes',
    _q('¿Qué quiere decir cada cuadre?', '2:bf8d5bea884ad510',
       'Al recibir una factura, la AEAT busca en el SII la de la otra parte (por el NIF de quien la expide, el número y la '
       'fecha) y compara el resto de los datos:',
       _tabla(['Cuadre', 'Qué quiere decir'],
              ['No contrastable', 'la otra parte no está en el SII o es una factura simplificada: no se va a comparar nunca'],
              ['No contrastada', 'la otra parte está en el SII, pero la factura no aparece en su libro'],
              ['Parcialmente contrastada', 'aparece, con algún dato distinto'],
              ['Contrastada', 'coincide todo lo que se compara']),
       'Una recién enviada puede salir «En proceso de contraste»: la AEAT aún no ha terminado de compararla. Y si los dos la '
       'habéis declarado, pero con el número o la fecha escritos de otra forma, sale como no contrastada. En Control SII lo ves '
       'en la columna Cuadre de «Datos descargados».'),
    _q('¿Qué puedo ver de mis clientes y proveedores?', '2:db9d5bea884ad510',
       'Las facturas que han declarado a tu nombre, si también están en el SII, y si coinciden con las tuyas. De las de tus '
       'proveedores, que Control SII descarga, sale «Proveedor que no tenemos» al comparar.'),
    _q('¿Cambia algo en mi 303?', '2:a7ad5bea884ad510',
       'No. El cuadre es solo información: el IVA que tienes que declarar no depende de él.'),
    _q('¿Puedo consultar lo que he enviado?', '2:4a536c3d02bc9510',
       'Sí, en la sede: lo tuyo y lo que los demás han declarado de ti. La opción «Exportación sin límite» lo saca todo en un '
       'CSV; por servicio web, cada consulta devuelve hasta 10.000 facturas.'))

_CLAVES = _t(
    'sii-claves', 'Tipos de factura y claves', 'Qué significa cada clave de los libros y qué se pone en cada campo',
    _q('Tipos de factura', '2:c88d556cdc614610 3:ee9d0b1175124610 2:b8b26c3d02bc9510 2:6c026c3d02bc9510 4:87976c3d02bc9510 '
                           '4:27874256ad6ca510 4:18030b1175124610 2:70cd556cdc614610 3:f3bd0b1175124610 2:ef906c3d02bc9510 '
                           '9:e51325503d967810',
       _tabla(['Tipo', 'Qué es'],
              ['F1', 'factura completa. También la simplificada que lleva los datos del cliente, con su marca (art. 7.2 y 7.3)'],
              ['F2', 'factura simplificada. También la completa que no identifica al cliente, con su marca (art. 6.1.d)'],
              ['F3', 'la que sustituye a facturas simplificadas ya declaradas'],
              ['F4', 'asiento resumen de varias facturas'],
              ['F5', 'importación: la declaración de aduanas'],
              ['F6', 'justificante que no es una factura, y el documento de un proveedor de fuera de la UE'],
              ['LC', 'liquidación complementaria de la aduana'],
              ['R1 a R5', 'rectificativas: en «Corregir facturas y registros»'],
              ['AJ', 'ajuste del margen en bienes usados y agencias de viajes']),
       'En una rectificativa, la marca del 7.2 y 7.3 vale con R1 a R4, y la del 6.1.d, con R5. Los artículos son del '
       'Reglamento de facturación.'),
    _q('Claves de régimen en las emitidas', '3:69e46c3d02bc9510',
       _tabla(['Clave', 'Operación'],
              ['01', 'régimen general'],
              ['02', 'exportación'],
              ['03', 'bienes usados, arte, antigüedades y colección (REBU)'],
              ['04', 'oro de inversión'],
              ['05', 'agencias de viajes'],
              ['06', 'grupo de IVA, nivel avanzado'],
              ['07', 'criterio de caja'],
              ['08', 'sujeta al IPSI o al IGIC'],
              ['09', 'servicios que una agencia de viajes factura como mediadora, en nombre de otros'],
              ['10', 'lo que cobran asociaciones y colegios profesionales por cuenta de sus miembros'],
              ['11', 'alquiler de local con retención'],
              ['12', 'alquiler de local sin retención'],
              ['13', 'alquiler de locales con y sin retención'],
              ['14', 'IVA pendiente de devengo: certificaciones de obra para una Administración Pública'],
              ['15', 'IVA pendiente de devengo: operaciones de tracto sucesivo'],
              ['16', 'facturas anteriores a la entrada en el SII'],
              ['17', 'ventanilla única (OSS e IOSS)'])),
    _q('Claves de régimen en las recibidas', '4:5b266c3d02bc9510',
       _tabla(['Clave', 'Operación'],
              ['01', 'régimen general'],
              ['02', 'compensaciones agrarias (REAGYP)'],
              ['03', 'bienes usados, arte, antigüedades y colección (REBU)'],
              ['04', 'oro de inversión'],
              ['05', 'agencias de viajes'],
              ['06', 'grupo de IVA, nivel avanzado'],
              ['07', 'criterio de caja'],
              ['08', 'sujeta al IPSI o al IGIC'],
              ['09', 'adquisición intracomunitaria de bienes o de servicios'],
              ['12', 'alquiler de local'],
              ['13', 'factura de una importación, sin la declaración de aduanas'],
              ['14', 'facturas anteriores a la entrada en el SII'])),
    _q('¿Puede llevar más de una clave de régimen?', '3:bf5ab64d251fb510 4:d3c1af1ffc1fb510',
       'Sí, si la AEAT deja combinarlas. Los importes no se reparten entre ellas, pero hay que rellenar los campos propios de '
       'cada una. El orden cuenta:',
       ('lista', ['la **07** va siempre la primera, y la **05**, si no está la 07;',
                  'la **03** va antes que la 01, y la **06**, antes que las de alquiler;',
                  'en las emitidas, también la **06** antes que la 14 y la 15, y la **08** antes que la 02;',
                  'en las recibidas, la **09** antes que la 01.']),
       'Si una recibida lleva la 09 y la 01, repasa el IVA deducible del Pre303: puede salir duplicado.'),
    _q('¿Cómo se identifica a quien no tiene NIF español?', '2:d78f6c3d02bc9510 2:66df6c3d02bc9510',
       'Con un tipo de identificación, que no es lo mismo que la clave de régimen:',
       _tabla(['Tipo', 'Documento'],
              ['02', 'NIF-IVA de otro país de la UE'],
              ['03', 'pasaporte'],
              ['04', 'documento oficial de su país'],
              ['05', 'certificado de residencia'],
              ['06', 'otro documento'],
              ['07', 'no censado: un cliente español, persona física, con un NIF correcto que la AEAT no tiene en su censo. La '
                     'factura queda aceptada con errores hasta que se corrija']),
       'Con el 02 no hace falta poner el país; con los documentos de otro país, sí.'),
    _q('¿Qué periodo se pone?', '3:38c0232149cd9510 4:9f9f232149cd9510',
       'En las emitidas, aquel en que se devenga el IVA: una venta del 6 de julio facturada el 2 de agosto va en el periodo 07. '
       'En las recibidas, aquel en que ya se ha recibido y se puede deducir. En una rectificativa, aquel en que se rectifica.'),
    _q('¿Cuándo se pone la fecha de operación?', '2:548e6c3d02bc9510 2:e2136c3d02bc9510',
       'Cuando no es la misma que la de la factura (en las recibidas, si además aparece en ella). En una factura recapitulativa, '
       'el último día del mes o, si abarca menos, el de la última operación.'),
    _q('¿Y si hay varios tipos de IVA?', '2:59206c3d02bc9510 2:34326c3d02bc9510',
       'Un solo registro, con la base y la cuota de cada tipo y su recargo de equivalencia, si lo hay. En un asiento resumen, '
       'igual, con la base total de cada tipo.'),
    _q('¿Y si la factura está en otra moneda?', '2:3c336c3d02bc9510',
       'Los importes van en euros, al cambio vendedor del Banco de España del día del devengo.'),
    _q('¿Y si la factura no lleva número?', '3:c503ae211faac510 4:ab97ae211faac510 4:c7a7ae211faac510 2:ff6d63fa8dceb510',
       'Si es por una autorización de la AEAT o por un acuerdo de facturación, va como **F1**, con un número correlativo que '
       'pones tú y que no se repite con la misma fecha y el mismo emisor.',
       'Quien tiene autorizado simplificar sus facturas o sus registros envía antes la autorización a la AEAT y pone el número '
       'que le dan (RGE…) en los registros que se acogen a ella.'),
    _q('¿Qué se escribe en los campos libres?', '2:af3f6c3d02bc9510 2:76c2556cdc614610',
       'En la descripción de la operación, lo que quieras, hasta 500 caracteres. La referencia externa también es libre: sirve, '
       'por ejemplo, para el número de asiento.'))

_EMITIDAS = _t(
    'sii-emitidas', 'Facturas emitidas', 'Cómo se registran los casos menos corrientes en el libro de facturas expedidas',
    _q('¿Tiene que cuadrar con el IVA devengado del 303?', '3:07946c3d02bc9510',
       'No siempre. Por ejemplo, las adquisiciones intracomunitarias y las compras con inversión del sujeto pasivo suman IVA '
       'devengado en el 303, pero en el SII van solo en recibidas. En «Estadísticas» lo ves aparte, como IVA autoliquidado.'),
    _q('Operaciones exentas y no sujetas', '3:b5556c3d02bc9510',
       'Se registran si hay que hacer factura. Las no sujetas, diciendo si es por el lugar donde se localizan o por otra razón. '
       'Las exentas, con su base y, si se quiere, la causa:',
       _tabla(['Causa', 'Artículo de la Ley del IVA'],
              ['E1', '20, operaciones interiores'],
              ['E2', '21, exportaciones'],
              ['E3', '22, asimiladas a las exportaciones'],
              ['E4', '23 y 24, zonas francas, depósitos y regímenes aduaneros'],
              ['E5', '25, entregas a otro país de la UE'],
              ['E6', 'otra causa'])),
    _q('Inversión del sujeto pasivo', '3:f4756c3d02bc9510',
       'A una empresa española: no exenta, con inversión del sujeto pasivo, y el tipo y la cuota a cero. A una empresa de otro '
       'país de la UE con NIF-IVA: no sujeta por reglas de localización, diciendo si son bienes o servicios. La venta de bienes '
       'que se envían a otro país de la UE es otra cosa: una entrega exenta (**E5**).'),
    _q('Venta de bienes a otro país de la UE', '3:df756c3d02bc9510',
       'El cliente se identifica con su NIF-IVA (tipo de identificación 02) y la base va como entrega exenta, causa **E5**.'),
    _q('Exportación', '3:a7956c3d02bc9510',
       'Clave de régimen **02** y la base como entrega exenta, causa **E2**. El cliente, si es extranjero, va con su país y un '
       'documento (tipos de identificación 03 a 06).'),
    _q('Cliente extranjero: bienes o servicios', '3:fef56c3d02bc9510',
       'Con un cliente extranjero (el que se identifica con un documento de otro país o tiene un NIF que empieza por N) hay que '
       'separar las entregas de bienes de las prestaciones de servicios, salvo en las simplificadas y los asientos resumen.'),
    _q('Alquiler de locales', '2:7a916c3d02bc9510 3:7ed56c3d02bc9510',
       'Clave **11** si lleva retención, **12** si no y **13** si la factura tiene de los dos. Con la 12 y la 13 se añaden la '
       'situación y la referencia catastral de cada local. Quien paga el alquiler registra la recibida con la **12**.'),
    _q('Facturas simplificadas', '3:c578b64d251fb510',
       'El registro lleva la base, el tipo y la cuota aunque la factura no separe la cuota. Se admiten hasta 10 € de diferencia '
       'entre la cuota y la base por el tipo.'),
    _q('Asiento resumen', '2:6c026c3d02bc9510 3:0ad8b64d251fb510',
       'Junta varias facturas en un registro (**F4**), con el número de la primera y el de la última. Tienen que ser del mismo '
       'día, no necesitar los datos del cliente y ser de operaciones de un mismo mes.'),
    _q('Factura que sustituye a simplificadas', '2:b8b26c3d02bc9510 4:1060af1ffc1fb510',
       'Va como **F3**, en el periodo de la simplificada, y su IVA no vuelve a sumar. Si antes abonaste la simplificada (un F2 '
       'en negativo), va como **F1**. Quien la recibe no está obligado a marcarla.'),
    _q('Factura a varios clientes', '3:f83c4256ad6ca510',
       'Se pone a uno de ellos y se marca que tiene varios destinatarios.'),
    _q('IVA que aún no se ha devengado', '3:1fcf4256ad6ca510 3:1c504256ad6ca510 3:18fd0b1175124610 3:49be0b1175124610',
       _tabla(['Clave', 'Para qué', 'Si se retrasa el cobro'],
              ['14', 'certificación de obra a una Administración Pública, sin cobrar y con la obra sin recibir',
               'se modifica (A1): la nueva fecha prevista, como fecha de operación, y su periodo'],
              ['15', 'suministro, alquiler u otra operación de tracto sucesivo que todavía no se puede exigir ni se ha cobrado; '
                     'su fecha de operación es aquella en que se podrá exigir', 'no se toca, salvo con criterio de caja']),
       'Si se cobra antes, se registra la factura de lo cobrado con las claves generales y se resta de ese primer registro.'),
    _q('Ventanilla única (OSS e IOSS)', '3:6570fdd06493b710',
       'Las ventas que se declaran en el modelo 369 llevan la clave **17**. Si el IVA es de otro país, van como no sujetas por '
       'reglas de localización; si es el español, con su base, tipo y cuota. Las ventas del 303 no la llevan.'),
    _q('Venta de inmuebles', '2:ca616c3d02bc9510',
       'Si la venta está sujeta al IVA, exenta o no, lo devengado se pone en el campo de importes percibidos por transmisiones '
       'de inmuebles.'),
    _q('Autoconsumo', '3:a4c56c3d02bc9510 3:00d56c3d02bc9510',
       'El externo (art. 9.1.º, letras a y b, de la Ley del IVA) se registra como una entrega más. El interno (letras c y d), en '
       'emitidas y en recibidas, con la propia empresa como emisora y como contraparte.'),
    _q('Cobros por cuenta de otros (clave 10)', '3:6363ab05eb726710',
       'Es solo para asociaciones, colegios profesionales y entidades parecidas, por lo que cobran para sus miembros: '
       'honorarios, derechos de autor… No es una factura: va como no sujeta, con el asociado como contraparte, el número del '
       'justificante con que se le paga y la fecha en que se cobró.'),
    _q('Facturas que un tercero expide porque lo exige la norma', '3:59cb0b1175124610',
       'Tienen su propia marca las de las disposiciones adicionales tercera y sexta del Reglamento de facturación y las del '
       'mercado organizado del gas. Es solo para ellas: las demás que expide un tercero llevan la marca de emitida por '
       'terceros.'),
    _q('Devolución del IVA a un viajero', '3:272b4256ad6ca510',
       'Se envía el documento electrónico de reembolso (DER) como **A5**, con su número, tipo F1 y régimen 02, como operación '
       'no exenta y con la base y la cuota en negativo. Hay hasta el día 15 del mes siguiente al periodo en que se resta. Para '
       'corregirlo, **A6**.'),
    _q('Descuentos del fabricante a clientes de su distribuidor', '3:38db4256ad6ca510',
       'El fabricante rebaja su base con una rectificativa que lleva la marca «cupón» (vale con R1, R5 y F4). El distribuidor '
       'no corrige nada.'))

_RECIBIDAS = _t(
    'sii-recibidas', 'Facturas recibidas', 'Qué se registra, qué no y cómo en el libro de facturas recibidas',
    _q('¿Tiene que cuadrar con el IVA deducible del 303?', '4:15166c3d02bc9510',
       'No siempre: una factura se puede deducir en un periodo posterior al de su recepción, durante los cuatro años siguientes '
       'al devengo.'),
    _q('¿Es obligatoria la cuota deducible?', '4:aff76c3d02bc9510 4:ac464256ad6ca510',
       'Sí. Con prorrata, la que salga con el porcentaje provisional; el porcentaje en sí se declara en el 303 o el 322.'),
    _q('¿Y si la voy a deducir más adelante?', '4:6f0762b6f8a66710',
       'Se puede decir, con el ejercicio y el periodo en que se deducirá. Esos campos son opcionales.'),
    _q('Inversión del sujeto pasivo', '4:4ef66c3d02bc9510',
       'Quien recibe la factura la marca y calcula la cuota, que va como soportada y, en lo que corresponda, como deducible. No '
       'registra nada en emitidas. Las compras a otro país de la UE no van así, sino con la clave **09**.'),
    _q('Compras a otro país de la UE', '4:f8276c3d02bc9510',
       'De bienes o de servicios: clave de régimen **09**, el proveedor con su NIF-IVA (tipo de identificación 02) y la cuota '
       'que calculas tú, como soportada y, en lo que corresponda, como deducible. Sin marcar la inversión del sujeto pasivo y '
       'sin nada en emitidas.'),
    _q('Exentas y no sujetas', '4:50a64256ad6ca510 4:79374256ad6ca510',
       'Sí se registran: basta con la base, y la cuota deducible a cero.'),
    _q('Recibos del banco y del seguro', '4:1e687469d17ca510 4:e7d87469d17ca510 2:c0a7403bb1fd9510',
       'No, si la operación está exenta y no obliga a hacer factura: un recibo no es una factura. Un servicio financiero que sí '
       'obliga a hacerla se registra.'),
    _q('Facturas simplificadas', '4:4501af1ffc1fb510',
       'Basta con el tipo de IVA y la base o el total. Si solo se pone el total, la base va a cero; si hay varios tipos, hace '
       'falta la base de cada uno.'),
    _q('Asiento resumen', '4:e2a0af1ffc1fb510',
       'Vale para facturas recibidas el mismo día, de un solo proveedor, que sin IVA no pasen de 6.000 € en total ni de 500 € '
       'cada una.'),
    _q('Documentos que no son facturas (F6)', '4:27874256ad6ca510',
       'Los que dan derecho a deducir sin ser factura, como la escritura de un inmueble si no se hizo factura, y los que '
       'justifican una compra a una empresa de fuera de la UE. Si no tienen número, se lo pones tú, sin repetirlo.'),
    _q('Compensaciones agrarias (REAGYP)', '4:7caf232149cd9510 2:08e16c3d02bc9510',
       'El recibo lo registra quien paga la compensación, como **F6** y con la clave **02**: la base, el porcentaje y el importe '
       'de la compensación, que es también la cuota deducible. El tipo y la cuota soportada se dejan en blanco.'),
    _q('Bienes de inversión', '4:81b662b6f8a66710 5:4c085b5ac6bc9510',
       'La compra se registra como cualquier otra; marcarla como bien de inversión es opcional. Su libro es aparte: solo lo '
       'envía quien aplica la prorrata, una vez al año, con la prorrata definitiva y la regularización de cada bien.'))

_EXTERIOR = _t(
    'sii-exterior', 'Importaciones y extranjero', 'Aduanas, Canarias, Reino Unido y bienes que se mueven por la UE',
    _q('¿Cómo se registra una importación?', '4:87976c3d02bc9510',
       'En recibidas, como **F5**. El número y la fecha son los de la declaración de aduanas (su referencia y el día en que se '
       'admitió) y como proveedor se pone la propia empresa que importa. La base es la del IVA a la importación y la cuota, la '
       'que hay que pagar.'),
    _q('¿Y la factura del proveedor extranjero?', '4:87976c3d02bc9510',
       'Si ya está la declaración de aduanas no hace falta, salvo que la factura hubiera llegado antes. Entonces va como **F6** '
       'con la clave **13**, sin cuota y con la cuota deducible a cero.'),
    _q('¿Y la del transitario?', '4:87976c3d02bc9510',
       'Solo sus servicios con IVA. No se registran con ella sus servicios exentos, el IVA de la importación que te cobra ni lo '
       'demás que ha pagado por tu cuenta.'),
    _q('La aduana corrige la declaración', '4:b3130b1175124610 4:18030b1175124610',
       'La declaración rectificada se registra con su nueva fecha de admisión y solo por la diferencia. Si la corrección es una '
       'liquidación complementaria del IVA, va en cambio como **LC**, con el número de esa liquidación.'),
    _q('Operaciones asimiladas a las importaciones', '4:94f76c3d02bc9510',
       'Las que se liquidan con el modelo 380 no van al SII. Las que se liquidan con una declaración de aduanas, sí, como F5, y '
       'también la importación exenta por ir a un depósito distinto del aduanero.'),
    _q('Inscripción en los registros del declarante', '4:a5b7ae211faac510',
       'Cada declaración de aduanas se registra por separado, como F5 y con su fecha de admisión. Las que se contabilizan el '
       'mismo día se pueden enviar juntas.'),
    _q('Canarias, Ceuta y Melilla', '2:16b06c3d02bc9510',
       'Allí no se aplica el IVA. Lo que se localiza allí se registra con la clave **08**, como no sujeto por reglas de '
       'localización y sin el IGIC ni el IPSI. Lo que haga un establecimiento permanente situado allí no se informa.',
       'Los bienes que vienen de allí son una importación (**F5**), y los que se venden enviándolos allí, una exportación '
       '(**02**). Pero si es el vendedor quien paga el IGIC de la entrada, el traslado va como F5 no sujeta con la clave 08, y la '
       'venta posterior, también con la 08.'),
    _q('Reino Unido', '2:888462b6f8a66710',
       'Desde 2021 está fuera de la UE: sus números, que empiezan por GB, no valen como NIF-IVA y hay que usar otro tipo de '
       'identificación. La excepción son los bienes con Irlanda del Norte, con un NIF-IVA que empieza por XI.'),
    _q('Establecimientos permanentes', '2:25ceae211faac510',
       'Si una empresa que está en el SII trabaja también a través de un establecimiento permanente, las facturas que este expide '
       'o recibe por su actividad no se registran.'),
    _q('El libro de determinadas operaciones intracomunitarias', '6:88185b5ac6bc9510',
       'No es para las compras y ventas normales de bienes con la UE, que van en recibidas (clave 09) y en emitidas (causa E5), '
       'sino solo para tres casos:',
       ('lista', ['bienes que se envían o se reciben para un peritaje o un trabajo sobre ellos;',
                  'bienes propios que se llevan de un país de la UE a otro (transferencias);',
                  'ventas en consigna.']),
       'En los dos primeros se pone **D** si la otra parte recibe los bienes y **R** si los envía. Si hay factura, va también en '
       'emitidas o en recibidas; y si se devenga IVA, en recibidas con la clave 09.'),
    _q('Ventas en consigna', '6:795738ae22d26710 6:6ce91641d7d26710 6:b72b1641d7d26710 6:260e1641d7d26710 6:6eae32eedcd26710 '
                             '6:3bd232eedcd26710 6:624632eedcd26710 6:49398ade5fd26710 6:c47d8ade5fd26710 6:951f8ade5fd26710 '
                             '6:a26a965cb5646710 6:59fa965cb5646710',
       'Cada movimiento es un registro. Quien vende declara con la clave **V** y quien compra, con la **A**:',
       _tabla(['Clave', 'Declara', 'Qué ha pasado'],
              ['01', 'V', 'los bienes salen hacia el almacén del cliente'],
              ['02', 'V', 'otro cliente sustituye al previsto'],
              ['03', 'V', 'los compra el cliente previsto o su sustituto'],
              ['04', 'V', 'los compra otro, sin acuerdo de consigna'],
              ['05', 'V', 'se envían a otro país'],
              ['06', 'V', 'se destruyen, se pierden o los roban'],
              ['07', 'V', 'vuelven a España'],
              ['08', 'V', 'pasan doce meses desde que llegaron sin que los compre'],
              ['09', 'A', 'llegan los bienes'],
              ['10', 'A', 'se compran'],
              ['11', 'A', 'el vendedor los retira'],
              ['12', 'A', 'se destruyen o desaparecen']),
       'La venta de la clave 03 va, además, en emitidas y la compra de la 10, en recibidas. En los casos 04, 05, 06 y 08 el '
       'vendedor registra también la transferencia de los bienes.'))

_OTROS = _t(
    'sii-otros', 'Regímenes especiales y otros casos', 'Criterio de caja, agencias de viajes, bienes usados y lo que no se informa',
    _q('Criterio de caja', '8:b0685b5ac6bc9510 8:7e0321e8fbbb0610 8:d3995b5ac6bc9510 8:5c695b5ac6bc9510',
       'La factura se envía en su plazo normal, con la clave **07**. Después se informa cada cobro o cada pago en cuatro días '
       'naturales, con su fecha, su importe, el medio (01 transferencia, 02 cheque, 04 otros o 05 domiciliación) y la cuenta. '
       'Los asientos resumen también se completan así.'),
    _q('Criterio de caja: si no se cobra o no se paga', '8:abc85b5ac6bc9510 8:b6195b5ac6bc9510',
       'El IVA se devenga el 31 de diciembre del año siguiente al de la operación: se informa con esa fecha y el medio **03**. '
       'Lo que se cobre o se pague después ya no se informa.'),
    _q('Criterio de caja: corregir un cobro o un pago', '8:d0ce232149cd9510',
       'No vale la modificación (A1): para anularlo se envía el mismo cobro o pago con el importe en negativo.'),
    _q('Bienes usados (REBU)', '2:ef906c3d02bc9510',
       'Clave **03**. En las emitidas va el total de la factura, con la base a cero y sin tipo ni cuota (o, si se prefiere, con '
       'la base, el tipo y la cuota). En las recibidas, el total, con la base y la cuota deducible a cero. Las compras a '
       'particulares se pueden enviar como F6.',
       'Si registraste la base y el margen cambia porque cambia el precio de compra, el ajuste va en emitidas como **AJ**, hasta '
       'el día 15 del mes siguiente a saberlo.'),
    _q('Agencias de viajes', '9:4763a7eab67eb510 9:5b95a7eab67eb510 9:3de810646a7eb510 9:ea9910646a7eb510 9:dc6e5e5a45bac510',
       'Clave **05**. En las emitidas, la base es el margen (cero si sale negativo) y se pone el total de la factura; si está '
       'exenta, causa E6 y todo el importe como base. En las recibidas, el total, con la base y la cuota deducible a cero.',
       'Lo que facturan como mediadoras va con la clave **09**: los servicios de otros, solo en el total de la factura, y su '
       'comisión, con base y cuota. Las compras de esos servicios se informan una vez al año.'),
    _q('Facturas recibidas de una agencia de viajes', '9:dc6e5e5a45bac510',
       'Quien no aplica este régimen las registra con la clave **01**. Si la agencia sí lo aplicó, va el total, con la base y la '
       'cuota deducible a cero; si no, con su base y su cuota.'),
    _q('Agencias de viajes: ajustar el margen', '9:e51325503d967810',
       'Si cambia el coste de un viaje ya facturado, por ejemplo por un descuento por volumen, la diferencia de margen, con su '
       'base y su cuota, se registra en emitidas como **AJ** con la clave 05, en una serie aparte y sin cliente, hasta el día 15 '
       'del mes siguiente a saberlo. Si lo que cambia es el precio de venta, hace falta una rectificativa.'),
    _q('Grupos de IVA, nivel avanzado', '2:8d706c3d02bc9510',
       'La clave **06** es solo para lo que se facturan entre sí las sociedades de un grupo que eligió ese nivel. Además de la '
       'base normal lleva la «base imponible a coste», y la cuota sale de multiplicar esta por el tipo.',
       'No se usa en autoconsumos, en transferencias de bienes dentro de la UE ni en operaciones vinculadas sin un bien o servicio '
       'comparable: ahí solo va la base normal.'),
    _q('Lo que se informa una vez al año', '7:c6485b5ac6bc9510 2:fb016c3d02bc9510 5:4c085b5ac6bc9510',
       'Hasta el 30 de enero, sumado por cada persona o empresa: lo cobrado en metálico cuando pasa de 6.000 € en el año, las '
       'primas e indemnizaciones de las aseguradoras que no llevan factura y las compras de las agencias de viajes que median. '
       'También es anual el libro de bienes de inversión, para quien aplica la prorrata.'),
    _q('Retenciones y subvenciones', '2:2c8b4519a48ba510 2:00e06c3d02bc9510',
       'No se informan: ni la retención que lleva una factura ni las subvenciones que se cobran o se pagan.'),
    _q('Facturas de más de 100 millones de euros', '2:65b0556cdc614610',
       'Llevan una marca que confirma que el importe no es un error.'),
    _q('Clientes o proveedores menores de edad', '2:837c6c3d02bc9510',
       'Si su NIF empieza por K, hay que poner también el de su representante.'),
    _q('Probar un envío', '2:e421232149cd9510',
       'La AEAT tiene un portal de pruebas, por servicio web o con un formulario. El certificado tiene que ser el del titular de '
       'los libros, salvo que se actúe como apoderado o colaborador social.'),
    _q('Empresas de software que envían por otros', '2:e34c63fa8dceb510',
       'Pueden firmar un acuerdo de colaboración social con la AEAT. Se pide a la Delegación de su domicilio fiscal, con los '
       'datos de la empresa, sus estatutos y la representación de quien firma.'))

_DONDE = {
    'clave': 'sii-donde', 'titulo': 'Dónde preguntar a la AEAT', 'ir': None,
    'resumen': 'Las páginas oficiales, con las respuestas completas y sus ejemplos', 'bloques': [
        ['enlaces', [
            ['1', 'Preguntas frecuentes del SII', 'las respuestas completas de la AEAT, con ejemplos'],
            ['calculadora', 'Calculadora de plazos', 'el último día para enviar una factura'],
            ['asistente', 'Asistente virtual del SII', 'contesta a dudas sobre el SII'],
            ['pagina', 'Página del SII', 'novedades, normativa, información técnica y envío de facturas']]],
        ['h', 'Los apartados de las preguntas frecuentes'],
        ['enlaces', [[str(n), t, 'actualizado el ' + f] for n, (t, _, f) in APARTADOS.items()]],
        ['nota', 'Lo que hay en «El SII» es un resumen que hace Control SII con sus palabras, revisado con la página de la AEAT '
                 'el %s. No es un texto oficial ni la AEAT lo respalda: si algo no coincide o ha cambiado, vale lo que diga '
                 'ella.' % REVISADO]]}


def grupos():
    """Los temas sobre el SII, como los de ayuda.guia."""
    return [{'grupo': 'Lo básico del SII', 'parte': 'sii', 'temas': [_QUIEN, _PLAZOS, _CORREGIR, _CUADRE]},
            {'grupo': 'Cómo se registra en el SII', 'parte': 'sii',
             'temas': [_CLAVES, _EMITIDAS, _RECIBIDAS, _EXTERIOR, _OTROS]},
            {'grupo': 'La AEAT', 'parte': 'sii', 'temas': [_DONDE]}]


def preguntas():
    """Todas las preguntas, seguidas."""
    return [q for g in grupos() for t in g['temas'] for tipo, c in t['bloques'] if tipo == 'preguntas' for q in c]
