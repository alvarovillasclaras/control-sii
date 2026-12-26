"""Ayuda dentro del programa: temas cortos, en lenguaje llano, con las rutas reales de este ordenador.

Un solo contenido (guia) para las dos pantallas: la ventana lo pinta con su propio estilo y la consola lo convierte en
texto (temas). Tiene cinco partes (PARTES): cómo funciona el programa, aquí; qué dice la AEAT del SII, en faq_sii; y las normas
del IVA, del 349 y del 347, en normas. Cada tema son
bloques: párrafos ('p'), subtítulos ('h'), listas ('lista'), pasos numerados ('pasos'), notas destacadas ('nota'), tablas
pequeñas ('tabla'), preguntas con su respuesta ('preguntas') y páginas de la AEAT ('enlaces'). Dentro del texto:
**negrita**, `ruta o cifra` y [[tecla]].
"""
import os
import re

from rich.padding import Padding
from rich.table import Table
from rich.text import Text

from controlsii import __version__
from controlsii import config as C
from controlsii import faq_sii, normas, sanciones, ui
from controlsii.faq_sii import tabla
from controlsii.sistema import abrir

GUIA = 'https://github.com/alvarovillasclaras/control-sii#readme'
PARTES = [('programa', 'El programa'), ('sii', 'El SII'), ('iva', 'El IVA'), ('349', 'El 349'), ('347', 'El 347')]


def _rutas(cfg):
    r = (cfg or {}).get('rutas') or {}
    return {
        'datos': (cfg or {}).get('carpeta_datos') or '(sin configurar)',
        'descargas': r.get('descargas_aeat') or '(sin configurar)',
        'libros': r.get('libros_contables') or '(sin configurar)',
        'informes': r.get('informes') or '(sin configurar)',
        'config': C.ruta_config(),
        'festivos': os.path.join(os.path.dirname(C.ruta_config()), 'festivos_adicionales.txt'),
        'indice': C.DIR_INDICE,
    }


def url(clave):
    """La dirección de una página de la AEAT o de un artículo del BOE por su clave, o None. Nunca sale de las listas de cada módulo."""
    return faq_sii.url(clave) or sanciones.url(clave) or normas.url(clave)


def _tema(clave, titulo, resumen, bloques, ir=None, ver=None):
    """ir: [opción del menú, tipo] para el botón que la abre desde la ayuda. ver: [parte de la ayuda, texto] para el que lleva a sus normas."""
    return {'clave': clave, 'titulo': titulo, 'resumen': resumen, 'bloques': [list(b) for b in bloques], 'ir': ir, 'ver': ver}


def guia(cfg):
    """La ayuda entera, por grupos y temas; 'parte' dice de qué es cada grupo (PARTES)."""
    r = _rutas(cfg)
    programa = [
        {'grupo': 'Empezar', 'temas': [
            _tema('que-hace', 'Qué hace Control SII',
                  'Descarga de Hacienda lo que el SII tiene de tus sociedades y lo compara con tu contabilidad', [
                      ('p', 'Control SII pide a la sede electrónica de la AEAT, con el certificado de cada sociedad, lo que '
                            'Hacienda tiene registrado en el SII:'),
                      ('lista', ['las facturas **emitidas** y **recibidas** que habéis enviado;',
                                 'las facturas que **tus proveedores han declarado** a nombre de tus sociedades.']),
                      ('p', 'Lo deja en Excel, por sociedad y consolidado, y puede hacerlo solo cada día, cada semana o cada '
                            'mes.'),
                      ('p', 'Si además le das el **libro de IVA** de tu programa contable, lo compara con el SII y te dice '
                            'qué facturas no se han enviado, cuáles llegaron fuera de plazo y cuáles tienen otro importe.'),
                      ('p', 'Con ese mismo libro calcula el **IVA del mes**, casilla a casilla, comprueba que cuadra con el '
                            'SII y prepara los ficheros del 322 y del 353 para que los importes en la web de la AEAT. Está en beta.'),
                      ('p', 'También prepara el **349**, el de las ventas y las compras con otros países de la UE, que las sociedades '
                            'del SII siguen presentando.'),
                      ('p', 'Del **347** te dice qué clientes y proveedores declararías si tuvieras que presentarlo. Y cuando uno te '
                            'pide confirmar sus importes, los compara con los del SII y te deja escrita la respuesta.'),
                      ('p', 'De lo que llegó tarde al SII dice cuánto te podrían **sancionar**, por qué facturas y qué puedes '
                            'alegar.'),
                      ('nota', '**Solo consulta**: nunca envía, modifica ni presenta nada en la AEAT ni en tu contabilidad.'),
                      ('p', 'Control SII %s · hecho por Álvaro Villasclaras · licencia MIT. No es una herramienta oficial '
                            'de la AEAT ni está respaldada por ella.' % __version__)]),
            _tema('primeros-pasos', 'Primeros pasos', 'De la instalación a la primera comparación', [
                ('pasos', ['**Configura** en «Configuración»: la carpeta donde guardarlo todo, desde cuándo descargar '
                           '(por defecto, julio de 2017, cuando empezó el SII), las sociedades (salen solas las que tienen '
                           'certificado en este ordenador) y si quieres que descargue solo.',
                           '**Descarga** en «Descargar de Hacienda». La primera vez de cada sociedad tarda unos minutos; '
                           'después solo pide lo que falta.',
                           '**Deja el libro de IVA** de tu programa contable en `%s`, dentro de la carpeta de cada sociedad '
                           'o en la raíz si trae todas.' % r['libros'],
                           '**Compara** en «Comparar con mi contabilidad» y revisa lo que te señala.']),
                ('p', 'Mientras tanto, «Inicio» te enseña de un vistazo qué meses tienes descargados de cada sociedad.')],
                ir=['configurar', 'vista']),
            _tema('tus-datos', 'Tus datos no salen de tu ordenador', 'Con quién se conecta Control SII y con quién no', [
                ('nota', '**Todo se trabaja en local**: las facturas, los libros de IVA, los Excel y los certificados se '
                         'quedan en tu ordenador. Control SII no tiene servidor, ni cuentas, ni nube.'),
                ('lista', ['**Con la AEAT**, para pedir los libros de tus sociedades con su certificado. Windows usa el '
                           'certificado sin que el programa lea, copie ni guarde su clave privada.',
                           '**Con GitHub**, para ver si hay una versión nueva. Al instalar o actualizar se baja también el '
                           'propio programa y lo que necesita para funcionar (Python y sus librerías).',
                           '**Si trabajas en equipo**, los datos van a la carpeta compartida que elijas, y a ningún otro sitio.',
                           '**Las respuestas del 347** se abren en tu correo, con el texto escrito: solo salen si tú las envías.',
                           '**«Enviar un problema»** prepara un informe con los datos tapados y lo abre en tu correo: solo '
                           'sale si tú lo envías.']),
                ('p', 'Lo descargado se guarda sin cifrar, para que puedas abrirlo con Excel. Para protegerlo, cifra el disco '
                      'con BitLocker y, si usas una carpeta compartida, deja que la proteja SharePoint u OneDrive.'),
                ('p', 'Para que las pantallas vayan rápidas aunque haya cientos de miles de facturas, Control SII guarda '
                      'además un **índice** (una copia para consultar) en la carpeta local de tu usuario. Tampoco sale de '
                      'tu ordenador ni se comparte, y se puede borrar sin perder nada: se rehace solo a partir de lo '
                      'descargado.')]),
        ]},
        {'grupo': 'Pantallas', 'temas': [
            _tema('inicio', 'Inicio', 'Cómo está el SII de tus sociedades y qué hay que revisar', [
                ('p', 'Arriba, cuatro cifras: la última descarga (y cuándo toca la próxima), cuántas sociedades están al día, '
                      'el resultado del IVA del último mes cerrado y qué parte llegó al SII en plazo, con la posible sanción del '
                      'año. Púlsala para ver de dónde sale.'),
                ('h', 'Por revisar'),
                ('p', 'Lo que pide atención, de lo más grave a lo menos: avisos de la última descarga, meses que faltan, '
                      'certificados que caducan, facturas sin enviar o que no cuadran con tu contabilidad, las que la AEAT '
                      'ha aceptado con errores, las enviadas fuera de plazo y las que la otra parte ha declarado con algún '
                      'dato distinto. Al final, las peticiones del 347 que tienes por contestar. Si aún no has comparado el SII con tu contabilidad, también lo dice. Las facturas que '
                      'marques como revisadas en la comparación dejan de contar. Pulsa una línea para ir a donde se ve.'),
                ('p', 'Las enviadas fuera de plazo salen en cuanto se descargan, sin esperar a que se cierre el mes. Cuentan '
                      'por el día en que llegaron al SII, sean del mes que sean.'),
                ('h', 'Las sociedades y sus doce meses'),
                ('p', 'Cada fila es una sociedad y cada casilla, uno de los últimos doce meses:'),
                tabla(['Casilla', 'Qué quiere decir'],
                       ['Descargado', 'ya tienes de Hacienda lo registrado en el SII ese mes'],
                       ['Último cerrado', 'el último mes que ya no cambia: un mes se cierra el día 16 del siguiente'],
                       ['Falta', 'el mes ya se ha cerrado, pero falta descargarlo'],
                       ['Aún abierto', 'el mes en curso y, hasta el día 16, también el anterior'],
                       ['Fuera del SII', 'la AEAT dice que la sociedad no está dada de alta en el SII']),
                ('p', 'Al lado, su situación, sus facturas de esos doce meses, el resultado del IVA del último mes cerrado y '
                      'hasta cuándo vale su certificado. Pulsa una casilla para ver las facturas de ese mes, o el nombre de la '
                      'sociedad para ver las de los doce.'),
                ('h', 'Los cuadres'),
                ('p', 'Abajo, si tus clientes y proveedores han declarado en el SII lo mismo que tú y si tu contabilidad '
                      'coincide con el SII, según la última comparación. Cada línea lleva a sus facturas.'),
                ('nota', 'El IVA y los cuadres son de los doce meses que acaban en el último cerrado, o desde el primero que '
                         'tengas descargado.')], ir=['inicio', 'vista']),
            _tema('descargar', 'Descargar de Hacienda', 'Pide a la AEAT los meses pendientes', [
                ('h', 'Qué se descarga'),
                ('lista', ['**La primera vez**, todos los meses desde la fecha que elegiste. Puede tardar un rato.',
                           '**Después, solo lo que falta**: el mes en curso, los meses que aún no estaban cerrados y el '
                           'último mes cerrado, por si hubo cambios.',
                           '**Una vez al mes**, una revisión más profunda: vuelve a bajar los 12 últimos meses cerrados, '
                           'por si hubo correcciones tardías.',
                           '**Facturas de proveedores**: siempre los 12 últimos meses.']),
                ('h', 'Todas o solo algunas'),
                ('p', 'Por defecto descarga todas las sociedades. Con **Elegir** marcas las que quieras, por ejemplo la '
                      'que va atrasada. Descargar solo algunas no cuenta como la revisión profunda del mes: esa se hace en '
                      'la siguiente descarga de todas.'),
                ('h', 'Mientras descarga'),
                ('p', 'Ves qué sociedad, qué libro y qué mes está pidiendo, una barra que avanza con cada mes y cuánto '
                      'tiempo lleva. Puedes moverte por el programa: en el menú, «Descargar de Hacienda» lleva un punto y '
                      'por qué sociedad va, y el título de la ventana también lo dice, así que se ve en la barra de tareas '
                      'aunque la minimices. No cierres la ventana hasta que termine.'),
                ('h', 'Cómo termina cada sociedad'),
                tabla(['Estado', 'Qué quiere decir'],
                       ['Correcta', 'se ha descargado todo lo pendiente'],
                       ['Con avisos', 'se ha descargado, pero algún mes dio error o un Excel estaba abierto'],
                       ['Fuera del SII', 'la AEAT dice que no está dada de alta en el SII, así que no se descarga'],
                       ['Sin certificado', 'no hay en Windows un certificado vigente de esa sociedad'],
                       ['Sin conexión', 'no se ha podido abrir la conexión segura con la AEAT con su certificado'],
                       ['Sin descargar', 'la descarga se detuvo antes de llegar a ella: queda pendiente para la siguiente'],
                       ['Con error', 'no se ha podido terminar: el resultado de abajo dice por qué'],
                       ['Sin terminar', 'la descarga se cortó mientras iba por ella']),
                ('h', 'Si algo no ha ido bien'),
                ('p', 'Debajo del resultado, cada sociedad que no ha salido correcta dice qué ha pasado y qué hacer: un mes '
                      'que la AEAT no ha devuelto, las facturas de proveedores que no se han podido leer, un Excel que no se '
                      'ha podido sustituir porque estaba abierto… Las sociedades a las que les ha pasado lo mismo salen '
                      'juntas. El detalle técnico de cada aviso está en el registro de la descarga: «Abrir el registro», '
                      'debajo del resultado.')], ir=['descargar', 'vista']),
            _tema('comparar', 'Comparar con mi contabilidad', 'Cruza el SII con tu libro de IVA y te dice qué revisar', [
                ('h', 'El libro de IVA'),
                ('p', 'Exporta el libro de IVA de tu programa contable (Excel `.xlsx` o `.xls`, o CSV) y déjalo en `%s`: '
                      'dentro de la carpeta de cada sociedad, o en la raíz si el fichero trae todas.' % r['libros']),
                ('p', 'Reconoce el formato de los programas más usados: a3, Sage, ContaSol, Holded, Odoo, Business '
                      'Central, NetSuite, SAP o el modelo de la AEAT, entre otros. La primera vez que ve un formato te '
                      'enseña qué columna ha encontrado para cada dato y te deja corregirla; después lo recuerda. Lo que '
                      'ha entendido de cada programa se ve y se cambia cuando quieras en **Equivalencias**.'),
                ('p', 'Si el fichero mezcla ventas y compras, o trae varias sociedades, busca sus facturas en el SII para '
                      'saber qué es cada una: vale aunque tu programa llame «Factura» a la del proveedor, o aunque una '
                      'sociedad tenga allí otro nombre. También te lo enseña para que lo confirmes.'),
                ('h', 'El resultado'),
                tabla(['Resultado', 'Qué quiere decir'],
                       ['Correcta', 'está en el SII con los mismos importes (con 2 céntimos de margen)'],
                       ['Importe distinto', 'está en el SII, pero la cuota o el total no coinciden: el detalle dice qué tiene cada '
                                            'uno y la diferencia'],
                       ['Pendiente en plazo', 'aún no está en el SII, pero no han pasado 4 días hábiles (8 si las facturas '
                                              'de ese cliente las expide un tercero o el propio cliente)'],
                       ['Fuera de plazo', 'no está en el SII y ya ha pasado ese plazo'],
                       ['Solo en el SII', 'está en el SII pero no en tu libro de IVA'],
                       ['Proveedor que no tenemos', 'un proveedor la ha declarado a tu nombre y no está en tu contabilidad'],
                       ['Excluida del SII', 'no está en el SII porque tu contabilidad la marca para no enviarla: no hay que revisarla']),
                ('p', 'El plazo se cuenta desde la fecha de la factura en las emitidas y desde la fecha contable de tu libro '
                      'en las recibidas. La AEAT cuenta las recibidas desde el día en que entraron en tu programa: si las '
                      'contabilizas con otra fecha, el plazo real puede acabar antes o después.'),
                ('p', 'Las facturas de proveedores de un mes posterior al último de tu libro no cuentan como que faltan: '
                      'se dicen aparte y se revisan cuando actualices el libro.'),
                ('p', 'La pantalla enseña la última comparación, con una barra por tipo y la lista de facturas para '
                      'revisar. **Comparar de nuevo** la repite con los libros que haya en la carpeta. El informe Excel '
                      'queda en `%s`.' % r['informes']),
                ('p', 'Qué hacer con una factura que está mal en el SII lo tienes en la ayuda sobre el SII, en «Corregir '
                      'facturas y registros»; y cómo se cuentan los plazos, en «Plazos de envío».'),
                ('h', 'Las que no se envían al SII'),
                ('p', 'Si tu programa marca las facturas que no van al SII, como hace NetSuite con «Excluir de la exportación», añade esa '
                      'columna al libro que exportas. Se reconoce sola, sin volver a preguntarte por el formato, y las marcadas dejan de '
                      'salir fuera de plazo o pendientes: están aparte, en «Excluidas del SII». Si la columna se llama de otra forma, di '
                      'cuál es en **Equivalencias**.'),
                ('h', 'Las que ya has revisado'),
                ('p', 'Si una factura está bien así, o ya sabes lo que le pasa, marca su casilla: deja de contar aquí, en el '
                      'Inicio y en el aviso de la descarga. Puedes añadir una nota con el motivo.'),
                ('lista', ['**Varias a la vez**: elige un tipo en la barra o busca, y marca todas las de la lista con una '
                           'nota común.',
                           '**No se pierden**: están en «Revisadas», donde les puedes quitar la marca, y en el informe Excel, '
                           'con el día y la nota.',
                           '**Vuelven a salir** si cambia lo que les pasa o alguno de sus importes.',
                           '**En equipo**, los demás ordenadores ven las marcas, pero solo las pone el que descarga.'])],
                ir=['comparar', 'vista']),
            _tema('intragrupo', 'Cruce intragrupo', 'Lo que una sociedad emitió a otra del grupo frente a lo que la otra '
                                                    'tiene recibido', [
                ('p', 'Elige desde y hasta (por fecha de expedición) y pulsa **Cruzar**. Usa lo ya descargado: no '
                      'consulta a Hacienda. Empareja por número de factura, sin espacios, signos ni ceros a la izquierda; '
                      'lo que no casa así lo intenta casar por fecha e importe.'),
                tabla(['Resultado', 'Qué quiere decir'],
                       ['Cuadra', 'la emitida y la recibida coinciden'],
                       ['Importe distinto', 'casan por número, pero no por importe'],
                       ['Fecha distinta', 'casan por número, pero no por fecha'],
                       ['Número distinto', 'casan por fecha e importe, con el número escrito de otra forma'],
                       ['Solo emitida', 'la emisora la tiene y la receptora no'],
                       ['Solo recibida', 'la receptora la tiene y la emisora no'])], ir=['intragrupo', 'vista']),
            _tema('iva', 'IVA del mes', 'El IVA de cada sociedad, casilla a casilla, con tu libro y comprobado con el SII', [
                ('p', 'Calcula el modelo 322 de cada sociedad del grupo de IVA, o su 303 si no está en ninguno, con el mismo libro que '
                      'usas para comparar. Dice de qué facturas sale cada casilla, comprueba que el libro y el SII tienen lo '
                      'mismo, también lo deducible, y suma el 353 del grupo.'),
                ('nota', '**Beta**: esta pantalla está en desarrollo. Repasa las cifras antes de usarlas.'),
                ('pasos', ['**Deja el libro de IVA** del mes en «2. Libros contables». Si es de un formato nuevo, repasa antes sus '
                           'columnas en «Equivalencias».',
                           '**Di qué sociedades están en el grupo de IVA** y cuál es la dominante. Se pregunta una vez. Las demás '
                           'presentan el 303.',
                           '**Confirma los códigos** en «Equivalencias»: a qué casillas va cada código de IVA de tu programa. Se '
                           'propone con lo que dice el SII de esas facturas y, una vez confirmado, vale para todos los meses.',
                           '**Repasa cada sociedad**: su 322 o su 303 sale con la forma del modelo, cada importe en su casilla. Al '
                           'pulsar el número de facturas de una fila se ven cuáles son. Si el libro y el SII no cuadran, salen las '
                           'facturas que lo explican.',
                           '**Añade a mano** lo que no está en el libro, como las cuotas a compensar o la prorrata, con su '
                           'casilla y su motivo.',
                           '**Prepara los ficheros** para la AEAT con el botón de arriba. Tienes los pasos en los dos temas siguientes.']),
                ('h', 'De qué mes es cada factura'),
                ('p', 'Una venta, del mes de su fecha. Una compra, del mes en que la registras en la contabilidad. Si el libro solo '
                      'trae una fecha, vale esa.'),
                ('h', 'Cómo se reparte'),
                ('lista', ['**Si el libro trae el código de IVA** (NetSuite, SAP…), cada código va a sus casillas.',
                           '**Si no lo trae**, se reparte por el tipo de IVA y por lo que es cada factura en el SII: de la UE, con '
                           'inversión del sujeto pasivo, exenta…',
                           '**Los abonos** van solos: los tuyos, a modificación de bases y cuotas; los de tus proveedores, a '
                           'rectificación de deducciones.',
                           '**El IVA que te autoliquidas** (compras a la UE o con inversión del sujeto pasivo) cuenta en el '
                           'devengado y en el deducible. Si el libro no trae la cuota, es la base por el tipo que confirmes.',
                           '**Un código que sirve para cosas distintas** puede ir factura a factura, como esté cada una en el SII.']),
                ('p', '«Ver en Excel» saca las casillas con fórmulas que suman las facturas de la segunda hoja, para comprobarlas '
                      'una a una.'),
                ('h', 'Lo presentado y lo calculado'),
                ('p', 'Cuando añades el PDF que da la AEAT, arriba puedes elegir entre ver el modelo como se presentó o como sale con '
                      'tu libro. Las casillas que no son iguales salen marcadas, con los dos importes. Para verlas todas, también las '
                      'que casi nadie rellena, está «Ver todas las casillas».'),
                ('p', '«Ver el 353» enseña el del grupo con la forma de su modelo: cada sociedad con su resultado, su participación y '
                      'el justificante de su 322, y la liquidación. Si algo no es lo que dicen los 322, sale marcado con las dos cosas. '
                      'Ahí se escriben también las cuotas a compensar de meses anteriores, si no has añadido el 353 del mes pasado.'),
                ('nota', 'Si el libro y el SII tienen las mismas facturas, un céntimo de diferencia por cada una (y como mucho 1 €) '
                         'es redondeo.'),
                ('p', '**En equipo**, el IVA solo lo calcula el ordenador que descarga y compara.')],
                ir=['iva', 'vista'], ver=['iva', 'Las normas del IVA']),
            _tema('iva-ficheros', 'Ficheros del 322 y el 353', 'Del IVA calculado a la web de la AEAT, y si se presentó lo mismo', [
                ('p', 'En «IVA del mes», el botón «Ficheros para la AEAT» prepara el 322 de cada sociedad del grupo y el 353. Los '
                      'importas y los presentas tú en la web de la AEAT: desde aquí no se envía nada. El 303 de las que no están en el '
                      'grupo tiene su propio tema.'),
                ('nota', '**Beta**: la primera vez, empieza por una sociedad y comprueba en la web que las casillas dicen lo mismo '
                         'que aquí antes de presentar.'),
                ('pasos', ['**Los datos del grupo**, una sola vez: su número, si está en el registro de devolución mensual (REDEME) '
                           'y la participación de la dominante en cada sociedad. Si añades los PDF del último mes que '
                           'presentaste, salen de ahí.',
                           '**Prepara los ficheros del 322.** Se guardan en «3. Informes», en la carpeta del IVA del mes. En la web, '
                           'con el certificado de cada sociedad: «Importar», «Validar declaración», repasar y presentar.',
                           '**Añade los PDF que da la AEAT** al presentarlos. Traen el justificante, que va en el 353, y sirven para '
                           'comprobar casilla a casilla que se presentó lo calculado. Solo se leen. Si uno no se puede leer, '
                           'escribe su justificante a mano.',
                           '**Prepara el fichero del 353**, con el resultado y el justificante de cada 322 y las cuotas a compensar '
                           'que quedaran. Si sale a ingresar, la forma de pago se elige en la web. Para pedir la devolución '
                           'hace falta la cuenta (IBAN) del grupo, que va en el fichero: se escribe en «Datos del grupo».',
                           '**Añade también el PDF del 353**: en «Ver el 353» se compara con los 322, sociedad a sociedad.']),
                ('h', 'Qué dice la comprobación'),
                tabla(['Dice', 'Qué significa'],
                       ['Igual que lo calculado', 'coinciden todas las casillas, vaya cada tipo de IVA en la fila que vaya'],
                       ['Mismo resultado, con importes distintos', 'se paga lo mismo: cambia una casilla informativa o un importe va '
                                                                  'en otra'],
                       ['El resultado es otro', 'se declaró más o menos de lo que sale ahora. Puede que el libro haya cambiado '
                                                'después de presentar']),
                ('p', 'Si el 353 y el 322 de una sociedad no dicen lo mismo, también dice cuál de los dos coincide con tu libro.'),
                ('h', 'Las complementarias'),
                ('p', 'Al pulsar lo que se presentó distinto se ven las casillas y, si toca, el botón que prepara la complementaria. '
                      'Lleva todos los importes bien y el justificante de la que corrige:'),
                ('lista', ['**si el resultado sube**, la casilla [69] lleva lo que ya se declaró y la [70], la diferencia;',
                           '**si no cambia**, la [69] va en blanco. La AEAT las prevé para cuando el resultado sube, pero su web '
                           'admite también estas;',
                           '**si baja**, no vale una complementaria: se pide a la AEAT una rectificación (art. 120.3 de la Ley General '
                           'Tributaria).']),
                ('p', 'El 353 solo necesita la suya si lo que se declaró no es lo que sale ahora, y su botón está en «Ver el 353». Va la '
                      'última: antes hay que presentar las de los 322 y añadir sus PDF, porque lleva sus justificantes. Si sale a '
                      'ingresar fuera de plazo, la AEAT añade un recargo: un 1 % y otro 1 % por cada mes completo de retraso, o un '
                      '15 % desde los doce meses (art. 27 de la misma ley).'),
                ('h', 'El 322 de diciembre'),
                ('p', 'Lleva además el volumen de operaciones del año, porque las sociedades que están en el SII no presentan el '
                      '390. Sale de sumar los doce meses de tu libro. También pide la actividad y el epígrafe del IAE de cada '
                      'sociedad, que se toman del PDF de otro diciembre si lo añades. Lo que falte en tus libros se suma con un '
                      'ajuste en las casillas del año.'),
                ('h', 'Lo que se rellena en la web'),
                ('lista', ['las rectificaciones, y la complementaria de un 353 en el que se pidió la devolución;',
                           'una devolución en una cuenta de otro país;',
                           'la prorrata, los sectores diferenciados, el régimen de grupos avanzado y la tributación a varias '
                           'Administraciones;',
                           'el 353 de un grupo de más de 21 sociedades, que no cabe en una página.'])],
                ir=['iva', 'vista'], ver=['iva', 'Las normas del IVA']),
            _tema('iva-303', 'Ficheros del 303', 'El de las sociedades que no están en un grupo de IVA, y su rectificativa', [
                ('p', 'En «IVA del mes», el botón «Ficheros para la AEAT» prepara el 303 de cada sociedad. Si además tienes un grupo de '
                      'IVA, está más abajo, en «Fuera del grupo». Lo importas y lo presentas tú en la web de la AEAT: desde aquí no se '
                      'envía nada.'),
                ('nota', '**Beta**: la primera vez, comprueba en la web que las casillas dicen lo mismo que aquí antes de presentar.'),
                ('pasos', ['**Los datos de la sociedad**, una sola vez: si está en el registro de devolución mensual (REDEME). Si '
                           'añades el PDF de su último 303, sale de ahí. Si va a pedir devoluciones, también su cuenta (IBAN).',
                           '**Las cuotas a compensar** de meses anteriores. Salen del PDF del mes pasado. Si no lo tienes, escríbelas en '
                           'la pantalla de la sociedad, en la casilla [110].',
                           '**Prepara el fichero.** Se guarda en «3. Informes», en la carpeta del IVA del mes. En la web: «Importar», '
                           '«Validar declaración», repasar y presentar. Si sale a ingresar, la forma de pago se elige allí.',
                           '**Añade el PDF que da la AEAT** al presentarlo. Sirve para comprobar casilla a casilla que se presentó lo '
                           'calculado, y de él salen las cuotas del mes siguiente. Solo se lee.']),
                ('h', 'Si sale a tu favor'),
                ('p', 'Las cuotas de meses anteriores se aplican hasta donde lleguen y lo que sobre pasa al mes siguiente. En diciembre, o '
                      'cualquier mes si la sociedad está en el REDEME, en su pantalla eliges entre compensar en los meses siguientes y '
                      'pedir la devolución. Al pedirla se piden también las de antes.'),
                ('p', 'Para la devolución hace falta la cuenta (IBAN) en la que la AEAT ingresa el dinero: sin ella, su web no deja '
                      'importar el fichero. Se escribe una vez, en «Datos de la sociedad», y tiene que ser española.'),
                ('h', 'Si después cambia algo: la rectificativa'),
                ('p', 'El 303 no tiene complementarias. Se corrige con una autoliquidación rectificativa, que vale para subir el resultado '
                      'y para bajarlo (art. 74 bis del Reglamento del IVA). Al pulsar lo que se presentó distinto sale el botón que la '
                      'prepara: lleva todas las casillas bien, el justificante de la que corrige y lo que ya se declaró a ingresar. Si '
                      'se había pagado de más, la AEAT lo devuelve, así que también lleva la cuenta.'),
                ('p', 'El IVA que cobraste de más a un cliente no se pide así, sino con una solicitud de rectificación.'),
                ('h', 'El 303 de diciembre'),
                ('p', 'Lleva además el volumen de operaciones del año, sumado de los doce meses de tu libro, y la actividad y el epígrafe '
                      'del IAE. Lo que falte en tus libros se suma con un ajuste en las casillas del año.'),
                ('h', 'Lo que se rellena en la web'),
                ('lista', ['el 303 trimestral, que es el de quien lleva el SII por decisión propia: aquí se hacen los mensuales;',
                           'la rectificativa de un 303 en el que se pidió la devolución, y la segunda si la primera bajó el resultado;',
                           'una devolución en una cuenta de otro país;',
                           'el régimen simplificado, el criterio de caja de tus ventas, la prorrata y los sectores diferenciados;',
                           'la tributación a varias Administraciones y el concurso de acreedores.'])],
                ir=['iva', 'vista'], ver=['iva', 'Las normas del IVA']),
            _tema('equivalencias', 'Equivalencias', 'Cómo llama tu programa contable a cada cosa y qué es para Control SII', [
                ('p', 'Cada programa saca el libro de IVA a su manera: con otros títulos, otros nombres de documento y otros '
                      'códigos. Aquí ves qué ha entendido Control SII del tuyo y corriges lo que no sea. Vale para el IVA del mes '
                      'y para comparar con el SII.'),
                ('nota', '**Beta**: esta pantalla está en desarrollo y puede cambiar.'),
                tabla(['Parte', 'Qué se dice'],
                       ['Códigos de IVA', 'a qué casillas del modelo va cada código de tu programa'],
                       ['Columnas', 'qué columna es cada dato, en cuál está el código de IVA y cuál marca las facturas que no se envían '
                                    'al SII'],
                       ['Documentos', 'qué documentos son ventas, compras o abonos, y cuáles no se leen'],
                       ['Sociedades', 'de qué sociedad es cada nombre, si un solo libro trae las de todas']),
                ('h', 'Un libro de un formato nuevo'),
                ('p', 'Déjalo en «2. Libros contables» y abre esta pantalla: sale con lo que ha entendido de sus columnas. '
                      'Corrige lo que haga falta y guárdalo. Desde entonces se lee solo, aunque el fichero cambie de nombre.'),
                ('h', 'Con varios programas'),
                ('lista', ['**Cada uno tiene sus códigos.** Si dos programas usan el mismo código para cosas distintas, no se '
                           'mezclan.',
                           '**Los ficheros de un mismo programa van juntos**: el libro de ventas y el de compras, o el de antes y '
                           'el de ahora con una columna más. Lo que ya le habías dicho sigue valiendo.',
                           '**El nombre** del programa se reconoce por sus títulos y lo puedes cambiar.']),
                ('p', 'Un código no va a un número de casilla, sino a lo que es: una compra a la UE, una venta con IVA… Así, si '
                      'cambia el modelo, no hay que volver a decirlo.'),
                ('p', '**En equipo**, las equivalencias están en el ordenador que descarga y compara.')],
                ir=['equivalencias', 'vista']),
            _tema('m349', 'El 349', 'Las ventas y las compras con otros países de la UE, y su fichero', [
                ('p', 'El 349 dice, operador a operador, lo que cada sociedad ha vendido y comprado a empresas de otros países de la UE. '
                      'Estar en el SII no libra de presentarlo. Aquí sale de tu libro de IVA, ya sumado por trimestres. Lo importas y '
                      'lo presentas tú en la web de la AEAT: desde aquí no se envía nada.'),
                ('nota', '**Beta**: la primera vez, empieza por una sociedad y comprueba en la web que dice lo mismo que aquí antes de '
                         'presentar.'),
                ('pasos', ['**Mira «Por revisar»**: lo que falta por decir y lo que no cuadra.',
                           '**Di si cada código de IVA es de bienes o de servicios**, si no lo dice su nombre. Se hace una vez.',
                           '**Prepara los ficheros.** Se guardan en «3. Informes», en la carpeta del 349 del trimestre. En la web, con el '
                           'certificado de cada sociedad: elige el período, «Importar», «Validar», repasa y presenta.',
                           '**Añade los PDF que da la AEAT.** Sirven para comprobar, operador a operador, que se presentó lo calculado. '
                           'De ellos sale también la persona de contacto, que va en el fichero.']),
                ('h', 'Las claves'),
                tabla(['Clave', 'Qué es'], ['E', 'ventas de bienes'], ['S', 'servicios que prestas'], ['A', 'compras de bienes'],
                       ['I', 'servicios que recibes']),
                ('p', 'El 322 y el 303 suman juntos los bienes y los servicios, así que tus códigos de IVA pueden no distinguirlos. En las '
                      'ventas se mira cómo está cada factura en el SII y, en las compras, el nombre del código. Si un operador no es lo '
                      'que dice su código, cambia su clave en la pantalla de la sociedad: vale para todos los trimestres.'),
                ('p', 'Si solo es distinta una factura, pulsa el número de facturas del operador: sale lo que dice cada una en el SII, y '
                      'ahí se cambia la clave de esa sola.'),
                ('h', 'El NIF de cada operador'),
                ('p', 'Lleva delante las letras de su país, y detrás, las cifras que usa ese país. Si tu libro no trae las letras, las pone '
                      'el SII. Si un NIF no vale, se corrige en su fila. Aquí solo se mira la forma: si está dado de alta para operar en la '
                      'UE lo dice el censo VIES, que se consulta en la web de la AEAT.'),
                ('p', 'También se avisa de lo que **se queda fuera**: compras con un código que no es de la UE a quien tiene un NIF de la '
                      'UE. Suele ser un código mal puesto.'),
                ('h', 'Cada cuánto se presenta'),
                ('p', 'Cada trimestre, hasta el día 20 del mes siguiente; el cuarto, hasta el 30 de enero. Si las ventas a la UE pasan de '
                      '50.000 € en el trimestre o en uno de los cuatro anteriores, toca cada mes, y el de julio se puede presentar hasta el '
                      '20 de septiembre. Las compras no cuentan para ese límite (art. 81 del Reglamento del IVA). Control SII lo mira y, '
                      'cuando toca, separa los meses.'),
                ('h', 'Los abonos'),
                ('p', 'Restan en el período en que los registras. Si corrigen una factura que se declaró en otro, dilo en la pantalla de '
                      'la sociedad: van aparte, en las rectificaciones, con lo que se declaró entonces y lo que tenía que ser.'),
                ('h', 'Si lo presentado no coincide'),
                ('p', 'En la web de la AEAT, el 349 no tiene complementaria: se presenta otra vez entero, y el nuevo da de baja el '
                      'anterior. «Preparar el fichero corregido» lo hace con todo lo que sale ahora.'),
                ('h', 'Lo que se añade en la web'),
                ('lista', ['las operaciones triangulares (clave T);', 'las ventas en consigna (claves R, D y C);',
                           'las ventas de bienes que acabas de importar sin pagar el IVA (claves M y H).']),
                ('p', '**En equipo**, el 349 solo lo prepara el ordenador que descarga y compara.')],
                ir=['m349', 'vista'], ver=['349', 'Las normas del 349']),
            _tema('cartas', 'La pantalla del 347', 'Qué clientes y proveedores declararías, y las respuestas a quien te pregunta', [
                ('p', 'Las sociedades que están en el SII no presentan el 347, pero sus clientes y proveedores puede que sí. Esta pantalla tiene '
                      'dos partes: **Lo que declararías**, si tuvieras que presentarlo, y las **Respuestas** a quien te pide confirmar importes.'),
                ('nota', '**Beta**: esta pantalla está en desarrollo y puede cambiar. Repasa lo que salga antes de usarlo.'),
                ('h', 'Lo que declararías'),
                ('p', 'Sale cada cliente y cada proveedor que pasa de 3.005,06 € en el año, por sociedad, con sus cuatro trimestres, como en el modelo: '
                      'las compras con la clave A y las ventas con la B. Elige una sociedad para ver su hoja resumen. Pulsa un nombre para ver sus facturas.'),
                ('tabla', {'columnas': ['No entra', 'Por qué'], 'filas': [
                    ['No llegan', 'en el año no pasan de 3.005,06 €, con IVA y sin contar el signo'],
                    ['Van en el 349', 'son compras o ventas con otro país de la UE. El gas, la electricidad y lo que se entrega dentro de España no van en el 349: '
                                      'eso sí se declararía'],
                    ['Con retención', 'van en el 190 o en el 180. El SII no dice cuáles la llevan: márcalo al abrir ese cliente o proveedor, y vale para todos los años'],
                    ['Importaciones y exportaciones', 'las mercancías que entran o salen de la UE no se declaran; los servicios, sí'],
                    ['La propia sociedad', 'el documento de la aduana la lleva como proveedor'],
                    ['Sin identificar', 'facturas simplificadas y resúmenes de ventas que no dicen quién es el cliente']]}),
                ('p', '**Por revisar** dice lo que puede cambiar la lista: meses sin descargar, proveedores que son personas y pueden llevar retención, dos NIF con '
                      'el mismo nombre o una rectificativa que puede estar sumando dos veces. «Exportar a Excel» se lleva la relación, con todas sus facturas.'),
                ('h', 'Las respuestas'),
                ('pasos', ['**Anota la petición**: quién pregunta, a qué sociedad y los importes que te dice, por trimestres o en '
                           'total. Ves al momento si coinciden con los tuyos.',
                           '**Mira qué lo explica**: una factura que cada uno tiene en un trimestre distinto, una que les falta, un '
                           'abono que no han descontado o unos importes sin IVA. Las facturas quedan señaladas.',
                           '**Envía la respuesta** desde tu correo, con un Excel de las facturas si quieres, o guárdala en PDF. '
                           'Antes puedes cambiar el texto. Control SII no envía nada.',
                           '**Márcala** como contestada, o como «Esperando su respuesta» si les has pedido el detalle.']),
                ('p', 'Las que coinciden se contestan de una vez: se abre un correo por cada una (hasta diez) y, de las que no '
                      'tienen dirección, se guarda la carta en PDF.'),
                ('h', 'De dónde salen los importes'),
                ('p', 'De lo descargado del SII: el total de cada factura, con IVA, en el trimestre del periodo con que está en el SII. Las '
                      'compras y las ventas van por separado y las anuladas no cuentan. Las dos partes suman igual.'),
                ('nota', 'Una diferencia de trimestre no es un error. En una compra, el proveedor cuenta la fecha de su factura y '
                         'tú, la del día en que la registras.'),
                ('p', '**En equipo**, los demás ordenadores lo ven todo y pueden sacar la respuesta y el Excel, pero solo anota peticiones y marca '
                      'retenciones el que descarga.')],
                ir=['cartas', 'vista'], ver=['347', 'Las normas del 347']),
            _tema('datos', 'Datos descargados', 'Las facturas del SII, con filtros, y su Excel para una auditoría o una '
                                                'inspección', [
                ('lista', ['**Libro**: emitidas, recibidas o las dos.',
                           '**Sociedad**: una o todas.',
                           '**Estado**: solo las aceptadas con errores, las anuladas, las enviadas fuera de plazo o las que '
                           'tienen un cuadre (por ejemplo, las no contrastadas).',
                           '**Fechas**: por periodo de liquidación, por fecha de expedición o por registro en el SII. En '
                           '«Desde» y «Hasta» vale un mes (`2026/01`), un día (`15/01/2026`) o un año.',
                           '**Buscar**: por número de factura, NIF o nombre.']),
                ('p', 'Arriba tienes el total de facturas, base, IVA y total; las anuladas no suman. En pantalla se ven las '
                      '500 primeras.'),
                ('p', 'En la tabla, **SII** es el estado de cada factura en la AEAT (correcta, con errores o anulada) y '
                      '**Cuadre**, si el cliente o el proveedor la ha declarado igual: contrastada, parcial (con algún dato '
                      'distinto), no contrastada, no contrastable (la otra parte no lleva el SII) o en proceso. Al pasar '
                      'el ratón por el cuadre se ve qué quiere decir. El Excel lleva las dos columnas.'),
                ('p', 'Si eliges las **enviadas fuera de plazo**, en su lugar se ve cuándo llegó cada una al SII y por qué fue '
                      'tarde: los días hábiles que pasaron y los que tenía. En el Excel va en la última columna.'),
                ('p', '**Exportar a Excel** saca todas las filtradas, si quieres con el desglose por tipo de IVA, y una hoja '
                      'de procedencia: qué se pidió, de qué descarga sale cada dato y qué puede faltar. Queda en '
                      '«3. Informes», con las fechas y los filtros en el nombre: solo lo sustituye el Excel de la misma '
                      'consulta.')],
                ir=['datos', 'vista']),
            _tema('estadisticas', 'Estadísticas', 'Lo que dice el SII descargado, no la contabilidad', [
                ('p', 'Por periodo de liquidación y sin las anuladas, para una sociedad o todas:'),
                ('lista', ['**IVA según el SII**: por mes y sociedad, el repercutido, el recargo, el IVA autoliquidado '
                           '(inversión del sujeto pasivo e intracomunitarias), el deducible y el resultado. Sirve para '
                           'cuadrar con el 303 o el 322.',
                           '**Plazos de envío**: emitidas, 4 días hábiles desde la expedición, u 8 si las expide un tercero '
                           'o el destinatario (lo dice el propio libro del SII); recibidas, 4 desde el registro contable. '
                           'Unas y otras, antes del día 16 del mes siguiente. Rectificativas: 4 días, las expida quien las '
                           'expida. En 2017 eran 8 para todas.',
                           '**Clientes y proveedores** principales, marcando los del grupo.',
                           '**Estado en la AEAT y cuadre**: correctas, con errores y anuladas, y qué parte han contrastado '
                           'ya tus clientes y proveedores.']),
                ('p', 'Lo que podría costar lo que llegó tarde está en «Sanciones».')],
                ir=['estadisticas', 'vista']),
            _tema('sanciones', 'Sanciones', 'Lo que puede costar lo que llegó tarde al SII, y qué puedes hacer', [
                ('p', 'Hacienda puede sancionar cada factura que llega tarde al SII. Aquí ves cuánto saldría, con lo que tienes '
                      'descargado. Tiene tres partes:'),
                ('lista', ['**Tus importes**: la posible sanción de cada sociedad y trimestre de los últimos cuatro años, que es '
                           'lo que tarda en prescribir. Pulsa un importe y verás la cuenta y sus facturas: hasta qué día '
                           'tenías, cuándo llegó cada una y por qué es tarde.',
                           '**Cómo funcionan**: qué se sanciona, cuánto cuesta, cómo se rebaja y cuándo no hay sanción.',
                           '**Si te llega una**: los pasos, qué puedes alegar y hasta qué día puedes alegar, pagar o recurrir.']),
                ('h', 'Lo que puedes alegar'),
                ('lista', ['**Es una corrección**. La factura se envió a tiempo con un dato mal, se anuló y se volvió a enviar. '
                           'Control SII busca la anulada y te dice cuál es y qué día llegó.',
                           '**Hubo un fallo técnico**. La factura llegó en los cuatro días naturales siguientes al plazo. Solo '
                           'vale si puedes demostrar el fallo.']),
                ('h', 'Lo que falta por enviar'),
                ('p', 'Sale de la última comparación con tu contabilidad: cuánto añadiría enviarlo hoy y cuánto costaría que '
                      'Hacienda lo encontrara antes.'),
                ('p', '**Calcula un caso** dice cuánto subiría la sanción si hoy llegara tarde una factura más. Y **Exportar a '
                      'Excel** saca cada importe con su cuenta en fórmulas y cada factura con sus fechas, para tu asesor o para '
                      'contestar a Hacienda.'),
                ('nota', 'Es orientativo: es lo que saldría si Hacienda sancionara todos los retrasos.')],
                ir=['sanciones', 'vista']),
            _tema('sociedades', 'Sociedades y certificados', 'Qué certificado usa cada sociedad y hasta cuándo vale', [
                tabla(['Estado', 'Qué quiere decir'],
                       ['Vale hasta', 'el certificado está vigente'],
                       ['Caduca en N días', 'caduca en 30 días o menos: renuévalo a tiempo'],
                       ['Caducado', 'ya no vale: esa sociedad no se descarga hasta que pongas uno nuevo'],
                       ['Sin certificado', 'no hay en Windows ninguno de esa sociedad'],
                       ['Windows no lo da por bueno', 'no viene de una entidad de confianza o no sirve para identificarse; '
                                                      'la AEAT puede rechazarlo']),
                ('p', 'Si una sociedad tiene varios certificados, se usa uno que Windows dé por bueno y, entre esos, el que '
                      'más tarde caduca.'),
                ('p', 'Debajo salen los certificados de otras sociedades que hay en este ordenador y no tienes '
                      'configuradas: puedes añadirlas en «Configuración».'),
                ('nota', 'Si usas un gestor de certificados que los publica solo mientras está abierto, ábrelo antes de '
                         'descargar.')], ir=['sociedades', 'vista']),
        ]},
        {'grupo': 'Ajustes', 'temas': [
            _tema('automatica', 'Descarga automática', 'Que la descarga se haga sola, sin abrir el programa', [
                ('p', 'Elige cada cuánto (cada día, cada semana o cada mes), a qué hora y si quieres un aviso al terminar: '
                      'siempre, con el resumen; solo si hay algo que revisar; o nunca. Pulsando el aviso se abre el informe.'),
                ('p', 'Se programa en el Programador de tareas de Windows, como «Control SII» con tu usuario al lado: en un '
                      'ordenador compartido cada persona tiene la suya. El ordenador tiene que estar encendido, con tu '
                      'sesión iniciada y con internet; si estaba apagado a esa hora, se hace al encenderlo.')],
                ir=['configurar', 'vista']),
            _tema('configurar', 'Configuración', 'Cómo está configurado este ordenador, y cómo se cambia', [
                ('p', 'Enseña cómo está todo, en cinco apartados. Cada uno se cambia y se guarda por separado: lo demás se queda como está.'),
                ('lista', ['**Este ordenador**: si descarga de Hacienda o solo consulta lo que descarga tu equipo.',
                           '**Carpeta**: dónde se guardan las descargas, los libros y los informes. Si eliges una vacía, se vuelve a descargar todo; lo de la '
                           'anterior no se borra ni se mueve.',
                           '**Desde cuándo**: el primer mes que se descarga. Si lo adelantas, la próxima descarga baja los meses que falten.',
                           '**Sociedades**: las que tienen certificado en este ordenador salen solas; también puedes añadir una por su NIF. Al quitar una deja '
                           'de descargarse, y lo que ya tenías sigue en su carpeta.',
                           '**Descarga automática**: cada cuánto, a qué hora y si te avisa al terminar.']),
                ('p', 'La primera vez se hace paso a paso, y nada se guarda hasta el último.')], ir=['configurar', 'vista']),
            _tema('equipo', 'Trabajar en equipo', 'Un ordenador descarga y los demás consultan', [
                ('p', '**El ordenador que descarga** es el que tiene los certificados. Su carpeta de datos tiene que estar en '
                      'una carpeta compartida: una biblioteca de SharePoint o los archivos de un canal de Teams, '
                      'sincronizada con OneDrive, o una unidad de red. Al terminar cada descarga y cada comparación deja ahí '
                      'lo que los demás necesitan, en la subcarpeta `.control-sii`, que no hay que tocar.'),
                ('p', '**Los demás** instalan Control SII y, en «Configuración», eligen «Consulta lo que descarga mi '
                      'equipo» y la carpeta compartida. Ven el inicio, los datos descargados, la última comparación, el '
                      'cruce intragrupo, las posibles sanciones, las respuestas del 347 y los certificados del ordenador que '
                      'descarga, y sacan sus propios Excel, que se guardan en su carpeta Documentos. No descargan, no programan '
                      'ni comparan: así nadie pisa los ficheros de otro. Mientras descarga el otro ordenador, el Inicio lo dice.'),
                ('nota', 'Para que otro ordenador pase a descargar, configúralo como el que descarga, con la misma carpeta, '
                         'y el anterior como consulta. Si los dos descargan, se pisarán los ficheros.')],
                ir=['configurar', 'vista']),
            _tema('actualizar', 'Actualizaciones', 'Las versiones nuevas llegan solas', [
                ('p', 'Al abrirse, y luego cada 4 horas si la dejas abierta, Control SII mira si hay una versión nueva. Si la '
                      'hay, te la ofrece arriba con lo que trae. '
                      '**Actualizar ahora** abre una ventanita con el progreso, cierra esta y vuelve a abrir Control SII con '
                      'la versión nueva. Tu configuración y tus datos no cambian. Si hay una descarga en marcha, espera a que '
                      'termine.'),
                ('p', 'Con **Más tarde** el aviso se quita, pero la versión nueva sigue en **Actualizar**, en los ajustes del '
                      'menú. Ahí puedes comprobarlo cuando quieras y ver qué trajo la que tienes. En la consola, '
                      '`control-sii actualizar`.'),
                ('h', 'Si algo falla'),
                ('p', 'La ventanita dice qué ha pasado y te deja reintentarlo. No toca nada mientras Control SII siga abierto '
                      'o lo esté usando otro programa.')], ir=['actualizar', 'vista']),
        ]},
        {'grupo': 'Problemas', 'temas': [
            _tema('problemas', 'Problemas frecuentes', 'Lo que suele pasar y qué hacer', [
                ('h', 'Sin certificado'),
                ('p', 'El certificado de esa sociedad no está en Windows o ha caducado. Si usas un gestor de certificados que '
                      'los publica solo mientras está abierto, ábrelo antes de descargar.'),
                ('h', 'Sin conexión'),
                ('p', 'No se ha podido abrir la conexión segura con la AEAT con el certificado de esa sociedad. Casi siempre '
                      'es que su clave no ha podido firmar: por ejemplo, la guarda un gestor de certificados con la sesión '
                      'caducada. Control SII prueba entonces a firmar con ella (el gestor puede pedirte que inicies sesión) y '
                      'repite la consulta una vez. Si falla con dos sociedades seguidas, para la descarga en vez de seguir '
                      'con las demás, que quedan pendientes. Abre el gestor, comprueba que tienes la sesión iniciada y '
                      'vuelve a descargar.'),
                ('h', 'No está en el SII'),
                ('p', 'La AEAT contesta que esa sociedad no está dada de alta en el SII y queda como fuera del SII, sin '
                      'descargar (solo cuesta una consulta). No es un error: si no va a estarlo, quítala en '
                      '«Configuración».'),
                ('h', 'Un mes no se ha bajado'),
                ('p', 'La AEAT no lo ha devuelto: no contestaba a tiempo, ha dado un error o se ha cortado la conexión. No '
                      'se pierde nada: el mes se queda como estaba y, si estaba pendiente, la siguiente descarga lo vuelve '
                      'a pedir. El resultado dice el motivo y qué hacer.'),
                ('h', 'Un Excel no se ha actualizado'),
                ('p', 'Estaba abierto, o lo tenía otro programa, durante la descarga. Ciérralo: se actualizará en la '
                      'siguiente.'),
                ('h', 'No reconoce mi libro de IVA'),
                ('p', 'Tiene que tener una fila de títulos con, al menos, número de factura, fecha, NIF, base y cuota. Vale el '
                      '`.xls` antiguo y el `.xlsx` con un libro en cada hoja. La primera vez te deja corregir las columnas; '
                      'si después casi nada cuadra, al terminar la comparación te ofrece revisarlas.'),
                ('h', 'Me salen muchas «fuera de plazo»'),
                ('p', 'Mira si el libro está en la carpeta de la sociedad correcta, o si incluye meses que aún no se han '
                      'descargado del SII (el aviso de la comparación te lo indica). Si lo que falla es cómo se guardó un tipo de '
                      'factura o una sociedad, al comparar te propone corregirlo. Si una factura sí se envió, revisa el '
                      'número: se compara sin espacios ni signos, pero tiene que ser el mismo. Y si son facturas que no se envían, añade '
                      'al libro la columna que lo dice: está en «Comparar con mi contabilidad».'),
                ('h', 'Qué festivos cuenta el plazo'),
                ('p', 'Los nacionales, que son los que descuenta la AEAT, calculados para cualquier año (incluido el Viernes '
                      'Santo). El plazo acaba con su último día hábil: lo que se envía el fin de semana o el festivo siguiente '
                      'ya llega tarde. Si aun así quieres descontar otros días, escribe una fecha por línea (`2027-02-28`) en '
                      '`%s`.' % r['festivos']),
                ('nota', 'Si nada de esto lo resuelve, usa «Enviar un problema».')]),
            _tema('enviar', 'Enviar un problema', 'Un informe del fallo, para que lo envíes tú', [
                ('p', 'Cuenta qué ha pasado en el cuadro grande (Intro cambia de línea; [[Ctrl]] + [[Intro]] acepta). Control '
                      'SII añade la versión, el Windows, el último error y el registro de la última descarga, con los NIF, '
                      'los nombres de las sociedades, las direcciones de correo y tu usuario de Windows tapados.'),
                ('p', 'Te enseña el informe entero y, si quieres, lo abre en tu correo (en Outlook, con el informe adjunto). '
                      'Nada sale de tu ordenador hasta que pulses «Enviar».')], ir=['problema', 'flujo']),
            _tema('carpetas', 'Dónde está cada cosa', 'Las carpetas de este ordenador', [
                tabla(['Qué', 'Dónde'],
                       ['Descargas del SII', '`%s`' % r['descargas']],
                       ['Libros contables', '`%s`' % r['libros']],
                       ['Informes', '`%s`' % r['informes']],
                       ['Configuración', '`%s`' % r['config']],
                       ['Festivos adicionales', '`%s`' % r['festivos']],
                       ['Índice de las facturas', '`%s`' % r['indice']]),
                ('p', 'En las descargas, cada sociedad tiene su carpeta con dos CSV (emitidas y recibidas) y un Excel con el '
                      'análisis. En «00. CONSOLIDADO» están todas juntas. En los informes, las cartas del 347 van en una '
                      'carpeta por año; los Excel del IVA, en una por mes, y los ficheros del 349, en una por trimestre.'),
                ('p', 'El índice es solo de este ordenador: si lo borras, se rehace la próxima vez que abras «Datos '
                      'descargados», «Estadísticas» o el cruce intragrupo.')], ir=['carpeta', 'accion']),
            _tema('teclado', 'Teclado', 'Para hacerlo todo sin ratón', [
                tabla(['Tecla', 'Qué hace'],
                       ['[[Tab]] y [[Mayús]] + [[Tab]]', 'pasa al siguiente control o vuelve al anterior'],
                       ['[[Intro]]', 'acepta la respuesta o pulsa el botón marcado'],
                       ['[[Ctrl]] + [[Intro]]', 'acepta en un cuadro de texto grande'],
                       ['[[Espacio]]', 'marca o desmarca una casilla'],
                       ['[[↑]] [[↓]]', 'eligen en una lista de opciones'],
                       ['[[Esc]]', 'cancela una pantalla con preguntas; lo ya guardado se mantiene']),
                ('p', 'Irte a otra opción del menú con una pregunta sin contestar también la cancela.')]),
        ]},
    ]
    *del_sii, la_aeat = faq_sii.grupos()
    return [dict(g, parte='programa') for g in programa] + del_sii + [sanciones.grupo(), la_aeat] + normas.grupos()


# ------------------------------------------------------------------ la consola: el mismo contenido, en texto
def _rich(texto):
    """**negrita**, `ruta` y [[tecla]] en marcas de Rich; el resto, escapado."""
    out = []
    for p in re.split(r'(\*\*[^*]+\*\*|`[^`]+`|\[\[[^\]]+\]\])', texto):
        if p.startswith('**') and p.endswith('**') and len(p) > 4:
            out.append('[bold]%s[/]' % ui.escape(p[2:-2]))
        elif p.startswith('`') and p.endswith('`') and len(p) > 2:
            out.append('[bold]%s[/]' % ui.escape(p[1:-1]))
        elif p.startswith('[[') and p.endswith(']]'):
            out.append(ui.escape(p[2:-2]))
        else:
            out.append(ui.escape(p))
    return ''.join(out)


def _lineas(bloques):
    lineas = []
    for tipo, c in bloques:
        if tipo == 'h':
            lineas += ['', '[bold]%s[/]' % _rich(c)]
        elif tipo == 'p':
            lineas.append(_rich(c))
        elif tipo == 'nota':
            lineas += ['', '[grey62]%s[/]' % _rich(c)]
        elif tipo == 'lista':
            lineas += ['  • ' + _rich(x) for x in c]
        elif tipo == 'pasos':
            lineas += ['  %d. %s' % (i, _rich(x)) for i, x in enumerate(c, 1)]
        elif tipo == 'tabla':
            # con más de dos columnas, el título de cada una: «Emitida: días, 4 desde…»
            pon = ['%s: ' % t.lower() if len(c['columnas']) > 2 else '' for t in c['columnas'][1:]]
            lineas += ['  • [bold]%s[/]: %s' % (_rich(f[0]), ' · '.join(t + _rich(x) for t, x in zip(pon, f[1:]) if x))
                       for f in c['filas']]
        elif tipo == 'preguntas':
            for q in c:
                lineas += ['', '[bold]%s[/]' % _rich(q['pregunta'])] + _lineas(q['respuesta'])
        elif tipo == 'enlaces':
            for clave, titulo, nota in c:
                lineas += ['  • [bold]%s[/]%s' % (_rich(titulo), ': ' + _rich(nota) if nota else ''), '    ' + url(clave)]
    return lineas


def _texto(tema):
    lineas = _lineas(tema['bloques'])
    suyas = [q for tipo, x in tema['bloques'] if tipo == 'preguntas' for q in x]
    apartados = sorted({c.split(':')[0] for q in suyas for c in q.get('citas', ())})
    if apartados:
        lineas += ['', 'Las respuestas completas, en la AEAT:'] + ['  ' + url(n) for n in apartados]
    fuentes = {k: t for q in suyas for k, t in q.get('fuentes', ())}
    if fuentes:
        lineas += ['', 'De dónde sale:'] + [x for k, t in fuentes.items() for x in ('  ' + _rich(t), '  ' + url(k))]
    return '\n'.join(lineas).strip('\n')


def temas(cfg):
    """La ayuda de la consola: (título, texto) por tema y, al final, la guía en internet."""
    lista = [(t['titulo'], _texto(t)) for g in guia(cfg) for t in g['temas']]
    return lista + [('Ver la guía completa en internet', None)]


def mostrar(cfg=None):
    cfg = cfg if cfg is not None else C.cargar()
    lista = temas(cfg)
    while True:
        ui.titulo('Ayuda', 'Elige un tema, o 0 para volver')
        i, parte = 0, None
        for g in guia(cfg):
            if g['parte'] != parte:
                parte = g['parte']
                ui.texto('\n[bold]%s[/]' % dict(PARTES)[parte])
            ui.texto(f'\n[grey62]{g["grupo"]}[/]')
            for t in g['temas']:
                i += 1
                ui.texto(f'  [bold]{i:>2}[/]  {t["titulo"]}')
        ui.texto(f'\n  [bold]{len(lista):>2}[/]  {lista[-1][0]}\n')
        r = ui.preguntar('Tema (0 para volver)', '0')
        if not r.isdigit() or not 0 <= int(r) <= len(lista):
            ui.error(f'Escribe un número del 0 al {len(lista)}.')
            continue
        if int(r) == 0:
            return 0
        titulo, cuerpo = lista[int(r) - 1]
        if cuerpo is None:
            abrir(GUIA)
            ui.ok(f'Abierta en el navegador: {GUIA}')
        else:
            ui.titulo(titulo)
            ui.consola.print()
            _cuerpo(cuerpo)
        ui.pausa()


def _cuerpo(cuerpo):
    """Pinta un tema: párrafos con margen y listas («1. …», «- …») con sangría francesa, para que al partir
    una línea larga el texto siga alineado y no vuelva a la columna 0."""
    for linea in cuerpo.strip('\n').split('\n'):
        m = re.match(r'^(\s*)(\d+\.|[-•])\s+(.*)$', linea)
        if m:
            g = Table.grid(padding=(0, 1))
            g.add_column(width=len(m.group(2)), justify='right', no_wrap=True)
            g.add_column(ratio=1)
            g.add_row(m.group(2), Text.from_markup(m.group(3)))
            ui.consola.print(Padding(g, (0, 2, 0, 2 + len(m.group(1)))))
        elif linea.lstrip().startswith('https://'):  # sin partir: así se puede pulsar o copiar entera
            ui.consola.print(Text(linea, style='link ' + linea.strip()), soft_wrap=True)
        else:
            sang = len(linea) - len(linea.lstrip(' '))
            ui.consola.print(Padding(Text.from_markup(linea.strip()), (0, 2, 0, 2 + sang)) if linea.strip() else '')
