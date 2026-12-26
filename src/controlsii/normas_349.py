"""Las normas del modelo 349, en preguntas y respuestas, para la Ayuda (normas.py)."""
from controlsii.normas import pregunta as _q
from controlsii.normas import tema as _t

_T_349_QUIEN = _t(
    '349-quien', 'Quién presenta el 349 y cuándo', 'También las sociedades del SII: cada mes o cada trimestre, y hasta qué día', ['m349', 'vista'],
    _q('¿Qué es el 349 y quién lo presenta?',
       [('riva-79', 'Reglamento del IVA (RD 1624/1992), art. 79'),
        ('aeat-declaracion-recapitulativa-operac-intracomun-349', 'AEAT, Manual práctico IVA 2026: el modelo 349')],
       'Es la declaración recapitulativa de operaciones intracomunitarias: dice, operador a operador, lo que has vendido y comprado a empresas de '
       'otros países de la UE. La presenta toda empresa o profesional que tenga alguna de esas operaciones, sea cual sea su régimen de IVA.',
       'En un grupo de IVA la presenta cada sociedad por su cuenta: no hay un 349 del grupo. El mes o el trimestre en que no hay operaciones no se '
       'presenta, salvo que ese período tengas que comunicar una rectificación de otro anterior.'),
    _q('¿Estar en el SII libra de presentarlo?',
       [('aeat-preguntas-frecuentes', 'AEAT, preguntas frecuentes del SII: cuestiones generales'), ('liva-25', 'Ley 37/1992 del IVA, art. 25'),
        ('aeat-hasta-1-febrero', 'AEAT, Calendario del contribuyente 2027: hasta el 1 de febrero')],
       'No. El SII solo quita el 347 y el 390; el 349 sigue, y el calendario de la AEAT lo sigue pidiendo. Además, la venta de bienes a la UE solo '
       'está exenta si la declaras en el 349, así que dejar de presentarlo puede salir caro.'),
    _q('¿Se presenta cada mes o cada trimestre?',
       [('riva-81', 'Reglamento del IVA (RD 1624/1992), art. 81'), ('orden349', 'Orden EHA/769/2010, que aprueba el modelo 349 (art. 10)'),
        ('aeat-nota-informativa-349', 'AEAT, nota informativa del modelo 349')],
       'La regla es cada mes. Puedes presentarlo cada trimestre si tus ventas de bienes y tus servicios a la UE no pasan de 50.000 €, sin IVA, ni '
       'en ese trimestre ni en ninguno de los cuatro anteriores; las compras no cuentan. Si pasas al acabar el primer mes, toca un 349 por cada '
       'mes.',
       'Si pasas al acabar el segundo, presentas uno de ese mes con los dos primeros meses juntos, marcado como trimestre truncado, y luego el del '
       'tercero. La declaración anual desapareció en 2020.'),
    _q('¿Hasta qué día hay para presentarlo?',
       [('riva-81', 'Reglamento del IVA (RD 1624/1992), art. 81'), ('aeat-plazos-presentacion-349', 'AEAT, plazos de presentación del modelo 349'),
        ('aeat-vencimientos-dias-inhabiles-sabados-festivos', 'AEAT, Calendario del contribuyente 2027: vencimientos en días inhábiles')],
       'Hasta el día 20 del mes siguiente al mes o al trimestre. El de julio se puede presentar hasta el 20 de septiembre, y el de diciembre o el '
       'del cuarto trimestre, hasta el 30 de enero.',
       'Si ese día es sábado, domingo o festivo (también local o autonómico), el plazo pasa al primer día hábil: el de diciembre y el del cuarto '
       'trimestre de 2026 acaban el 1 de febrero de 2027. Si un fallo técnico te impide presentarlo por internet, tienes cuatro días naturales más.'),
    _q('¿Cómo se presenta?',
       [('aeat-modelo-349-presentacion-mediante-formulario', 'AEAT, ayuda técnica: presentar el 349 con el formulario'),
        ('aeat-formas-presentacion-349', 'AEAT, Manual práctico IVA 2026: formas de presentación del 349')],
       'Por internet, en la sede de la AEAT, con el certificado de la sociedad. El formulario admite hasta 40.000 líneas y deja importar un fichero'
       ' con el diseño oficial, validarlo y enviarlo; al terminar da un PDF con el justificante.',
       'No tiene complementaria ni sustitutiva: si presentas otra vez el mismo período, la declaración nueva da de baja la anterior, así que tiene '
       'que ir completa.'))

_T_349_QUE = _t(
    '349-que', 'Qué va en el 349 y con qué clave', 'Las diez claves, las triangulares y las ventas en consigna', ['m349', 'vista'],
    _q('¿Qué operaciones van y con qué clave?',
       [('orden349', 'Orden EHA/769/2010, que aprueba el modelo 349 (anexo)'),
        ('aeat-contenido-modelo-349', 'AEAT, Manual práctico IVA 2026: contenido del 349')],
       'Cada línea lleva una clave. E, ventas de bienes exentas; A, compras de bienes; S, servicios que prestas; I, servicios que recibes.',
       'T es la venta de una operación triangular; M y H, la venta de bienes recién importados sin pagar el IVA de la importación (H si la hace el '
       'representante fiscal); R, D y C, el envío, la devolución y el cambio de cliente en una venta en consigna. Las diez siguen vigentes.',
       'Todo lo del período con un mismo operador y una misma clave va sumado en una sola línea.'),
    _q('¿Qué no va en el 349?',
       [('riva-79', 'Reglamento del IVA (RD 1624/1992), art. 79'),
        ('aeat-identificacion-realizar-operaciones-otros-em', 'AEAT, identificación para operar con empresarios de la UE: ROI, VIES y NIF-IVA'),
        ('aeat-nif-iva-modelo-349', 'AEAT, consecuencias del Brexit: NIF-IVA y modelo 349'),
        ('aeat-adquisiciones-entregas-intracomunitarias', 'AEAT, adquisiciones y entregas intracomunitarias')],
       'Las ventas a quien no tiene NIF-IVA de otro país de la UE, que llevan IVA español. Las operaciones con el Reino Unido, que desde 2021 es un'
       ' país tercero (salvo las compras y ventas de bienes con Irlanda del Norte, que sí van), y con Canarias, Ceuta y Melilla.',
       'Los servicios exentos, los prestados a particulares y los que tributan en España aunque el cliente sea de fuera. Y las compras a un '
       'proveedor de la UE acogido a la franquicia de pequeñas empresas de su país: no tiene NIF-IVA y no hay adquisición intracomunitaria.'),
    _q('¿Cómo se declara una operación triangular?',
       [('aeat-contenido-modelo-349', 'AEAT, Manual práctico IVA 2026: contenido del 349'), ('liva-26', 'Ley 37/1992 del IVA, art. 26'),
        ('riva-80', 'Reglamento del IVA (RD 1624/1992), art. 80')],
       'Es una triangular cuando compras a una empresa de un país de la UE y la mercancía va directa a tu cliente, que está en otro. Tu compra no '
       'se declara. Tu venta va con la clave T y el NIF-IVA del cliente final, en una línea aparte de las ventas normales que le hagas.',
       'Control SII no prepara la clave T: marca esas facturas como que no van en el 349 y añádelas en la web de la AEAT.'),
    _q('¿Y una venta en consigna?',
       [('liva', 'Ley 37/1992 del IVA (art. 9 bis)'), ('riva-80', 'Reglamento del IVA (RD 1624/1992), art. 80'),
        ('ue-32025l0516', 'Directiva (UE) 2025/516, IVA en la era digital')],
       'Es enviar mercancía a otro país de la UE para un cliente que la comprará más adelante (artículo 9 bis de la Ley del IVA). El envío se '
       'declara con la clave R en el período en que sale; si la mercancía vuelve, con la D, y si cambia el cliente previsto, con la C.',
       'Cuando el cliente la compra, dentro de los doce meses siguientes a la llegada, es una venta normal, con la clave E. Control SII no prepara '
       'estas claves. La figura se acaba: la UE no admite envíos nuevos después del 30 de junio de 2028.'))

_T_349_BIENES = _t(
    '349-bienes', 'Bienes y servicios en el 349', 'Qué servicios van y cómo se distinguen de los bienes', ['m349', 'vista'],
    _q('¿Qué servicios de los que presto van en el 349?',
       [('riva-79', 'Reglamento del IVA (RD 1624/1992), art. 79'), ('liva-69', 'Ley 37/1992 del IVA, art. 69'), ('liva-70', 'Ley 37/1992 del IVA, art. 70'),
        ('aeat-nif-iva-modelo-349', 'AEAT, consecuencias del Brexit: NIF-IVA y modelo 349')],
       'Los que cumplen cuatro condiciones a la vez: no se localizan en España, tributan en otro país de la UE (sujetos y no exentos), el cliente '
       'es una empresa o un profesional de ese país, y el IVA lo ingresa el cliente.',
       'Es lo normal cuando facturas un servicio a una empresa de la UE, porque la regla general lo localiza donde está el cliente. No van los '
       'servicios exentos ni los que llevan IVA español por una regla especial, como los relacionados con un inmueble situado aquí.',
       'Tampoco los prestados a Irlanda del Norte: su prefijo XI solo vale para bienes.'),
    _q('¿Y de los servicios que recibo?',
       [('riva-79', 'Reglamento del IVA (RD 1624/1992), art. 79'), ('aeat-contenido-modelo-349', 'AEAT, Manual práctico IVA 2026: contenido del 349'),
        ('liva-84', 'Ley 37/1992 del IVA, art. 84')],
       'Van con la clave I los que te presta una empresa de otro país de la UE cuando tributan en España y el IVA lo liquidas tú. Desde 2024 la '
       'norma lo dice así: el sujeto pasivo tiene que ser quien recibe el servicio.',
       'Por eso quedan fuera el alquiler de inmuebles y la intermediación en ese alquiler, en los que el IVA lo repercute el proveedor. Los '
       'servicios exentos tampoco van.'),
    _q('¿Cómo distingo los bienes de los servicios?',
       [('aeat-3-libro-registro-facturas-expedidas', 'AEAT, preguntas frecuentes del SII: facturas expedidas'),
        ('aeat-4-libro-registro-facturas-recibidas', 'AEAT, preguntas frecuentes del SII: facturas recibidas'),
        ('aeat-instrucciones-2026-303', 'AEAT, instrucciones del modelo 303 (2026)')],
       'Hay que distinguirlos porque llevan clave distinta, y el 303 y el 322 no ayudan: los suman en la misma casilla. En las ventas lo dice el '
       'SII: los bienes van como exentos por el artículo 25 (causa E5) y los servicios, como no sujetos por reglas de localización.',
       'Cuidado con una excepción: también salen como no sujetas las ventas de bienes que no se entregan en España, como la de una operación '
       'triangular, y no son servicios. En las compras el SII no lo distingue: todas llevan la clave de régimen 09, así que lo dice tu código de '
       'IVA o lo dices tú.'))

_T_349_VIES = _t(
    '349-vies', 'El NIF-IVA y el VIES', 'El número de cada operador, y qué pasa si no está de alta', ['m349', 'vista'],
    _q('¿Qué número se pone de cada cliente o proveedor?',
       [('orden349', 'Orden EHA/769/2010, que aprueba el modelo 349 (anexo)'),
        ('aeat-nif-iva-modelo-349', 'AEAT, consecuencias del Brexit: NIF-IVA y modelo 349')],
       'Su NIF-IVA: las dos letras de su país y, detrás, el número con la forma que usa ese país. Por ejemplo, 9 cifras en Alemania y en Portugal, '
       '11 caracteres en Francia, 11 cifras en Italia y 12 en Suecia. Grecia usa EL, no GR. Irlanda del Norte usa XI y solo para bienes; el GB del '
       'Reino Unido ya no se admite.'),
    _q('¿Qué es el VIES y cuándo hay que mirarlo?',
       [('aeat-identificacion-realizar-operaciones-otros-em', 'AEAT, identificación para operar con empresarios de la UE: ROI, VIES y NIF-IVA'),
        ('rgat', 'RD 1065/2007, arts. 3 y 25 (ROI y NIF-IVA)')],
       'Es el censo europeo de empresas dadas de alta para operar con otros países de la UE. Mira ahí el número de tu cliente antes de facturarle '
       'sin IVA: en la sede de la AEAT, en «Consultar operadores intracomunitarios no españoles», con certificado. La respuesta te sirve para '
       'probar que lo comprobaste ese día.',
       'Tu propio número lo consigues con el modelo 036 (casilla 582), que te da de alta en el Registro de operadores intracomunitarios (ROI).'),
    _q('¿Y si el cliente no está en el VIES?',
       [('liva-25', 'Ley 37/1992 del IVA, art. 25'),
        ('aeat-identificacion-realizar-operaciones-otros-em', 'AEAT, identificación para operar con empresarios de la UE: ROI, VIES y NIF-IVA')],
       'Entonces la venta de bienes no puede ir exenta: lleva IVA español y no va en el 349. La exención pide tres cosas: que la mercancía salga '
       'hacia otro país de la UE, que el cliente te haya dado un NIF-IVA válido de otro país y que declares la venta en el 349.',
       'Control SII solo comprueba la forma del número; si está de alta lo dice el VIES.'))

_T_349_IMPORTES = _t(
    '349-importes', 'Importes y periodos del 349', 'Qué importe se declara y en qué mes o trimestre', ['m349', 'vista'],
    _q('¿Qué importe se declara?',
       [('riva-80', 'Reglamento del IVA (RD 1624/1992), art. 80'), ('orden349', 'Orden EHA/769/2010, que aprueba el modelo 349 (anexo)'),
        ('liva-79', 'Ley 37/1992 del IVA, art. 79')],
       'La base imponible, sin IVA, de todo lo hecho con ese operador en el período, en euros y con céntimos. No hay importe mínimo: va todo, '
       'aunque sea una factura pequeña. Los importes son siempre positivos. Si la factura está en otra moneda, se pasa a euros con el cambio '
       'vendedor del Banco de España del día del devengo.'),
    _q('¿En qué período va cada operación?',
       [('riva-80', 'Reglamento del IVA (RD 1624/1992), art. 80'), ('liva-75', 'Ley 37/1992 del IVA, art. 75'), ('liva-76', 'Ley 37/1992 del IVA, art. 76')],
       'En el de su devengo, no en el del cobro. En la venta y en la compra de bienes, el devengo es el día 15 del mes siguiente a la salida de la '
       'mercancía o, si la factura se hizo antes, el día de la factura. Un servicio se devenga cuando se presta. Un anticipo solo adelanta el '
       'devengo en los servicios: en los bienes no cuenta.',
       'Control SII pone cada factura en el mes de tu libro de IVA; en las compras contabilizadas con retraso, comprueba que ese mes es el del '
       'devengo.'))

_T_349_RECTIFICAR = _t(
    '349-rectificar', 'Rectificar un 349', 'Los abonos, las devoluciones y los errores', ['m349', 'vista'],
    _q('¿Cómo se declara un abono o una devolución?',
       [('aeat-rectificaciones-349', 'AEAT, Manual práctico IVA 2026: rectificaciones del 349'), ('riva-80', 'Reglamento del IVA (RD 1624/1992), art. 80')],
       'Depende de cuándo se declaró la factura que corrige. Si es del mismo período, se resta y declaras el neto: si presentas por trimestres, '
       '1.000 € vendidos en enero y 500 € devueltos en febrero son 500 € en el primer trimestre.',
       'Si es de un período ya presentado, no se resta de lo de ahora: va en «Rectificaciones», en el 349 del período en que se lo comunicas al '
       'cliente (en una compra, del período en que te lo comunica el proveedor).',
       'Si presentas cada mes, en ese ejemplo enero ya está presentado: la devolución de febrero va en «Rectificaciones» del 349 de febrero.'),
    _q('¿Qué se pone en una rectificación?',
       [('aeat-rectificaciones-349', 'AEAT, Manual práctico IVA 2026: rectificaciones del 349'),
        ('orden349', 'Orden EHA/769/2010, que aprueba el modelo 349 (anexo)')],
       'Una línea con el operador y la clave de entonces y cuatro datos: el ejercicio y el período que corriges, la base rectificada y la base que '
       'declaraste. La base rectificada es el total que tenía que ser, no la diferencia.',
       'Ejemplo de la AEAT: declaraste 123.456 € de compras en el cuarto trimestre de 2025 y en enero se anula casi todo; en el primer trimestre de'
       ' 2026 pones 1.000 de base rectificada y 123.456 de declarada.'),
    _q('¿Y si me equivoqué en el NIF, en la clave o en un importe?',
       [('aeat-modelo-349-presentacion-mediante-formulario', 'AEAT, ayuda técnica: presentar el 349 con el formulario'),
        ('aeat-rectificaciones-349', 'AEAT, Manual práctico IVA 2026: rectificaciones del 349')],
       'Hay dos caminos. Uno es volver a presentar ese período completo: la declaración nueva da de baja la anterior. El otro, el que explica el '
       'manual de la AEAT, es corregirlo en «Rectificaciones» del 349 que presentes ahora; si cambia el NIF o la clave, con dos líneas: una deja a '
       'cero lo antiguo y otra pone lo bueno. Corrígelo cuanto antes y sin esperar a que te lo pidan.'))

_T_349_OTROS = _t(
    '349-otros', 'El 349 y los otros modelos', 'Con qué tiene que cuadrar, el Intrastat, las sanciones y lo que cambia', ['m349', 'vista'],
    _q('¿Qué relación tiene con el SII?',
       [('aeat-3-libro-registro-facturas-expedidas', 'AEAT, preguntas frecuentes del SII: facturas expedidas'),
        ('aeat-4-libro-registro-facturas-recibidas', 'AEAT, preguntas frecuentes del SII: facturas recibidas'),
        ('aeat-6-libro-registro-determinadas-operaciones-in', 'AEAT, preguntas frecuentes del SII: determinadas operaciones intracomunitarias')],
       'El SII tiene las mismas facturas, pero no sustituye al 349. Las ventas de bienes a la UE van en el libro de facturas expedidas como exentas'
       ' por el artículo 25 (causa E5), y los servicios, como no sujetos por reglas de localización. Las compras de bienes y de servicios a la UE '
       'van en el de recibidas con la clave de régimen 09.',
       'El «libro registro de determinadas operaciones intracomunitarias» es otra cosa: solo recoge envíos para trabajos o informes, traslados de '
       'bienes propios y ventas en consigna.'),
    _q('¿Tiene que cuadrar con el 303 o con el 322?',
       [('aeat-instrucciones-2026-303', 'AEAT, instrucciones del modelo 303 (2026)'), ('aeat-instrucciones-322', 'AEAT, instrucciones del modelo 322'),
        ('aeat-modelos-300-399', 'AEAT, diseños de registro de los modelos 300 al 399')],
       'Sí. Las ventas con clave E y S son la casilla 59 del 303 y la 71 del 322. Las compras con clave A e I son la base de la casilla 10 del 303 '
       '(su cuota va en la 11) y de la 21 del 322 (su cuota, en la 22). Si no cuadra, busca una factura puesta en otro período, un anticipo o un '
       'servicio que no va en el 349.',
       'Para 2027 hay diseños nuevos del 303, el 322 y el 353: comprueba que las casillas conservan su número.'),
    _q('¿Y con el Intrastat?',
       [('aeat-obligacion-presentar-declaracion-plazos-pres', 'AEAT, Intrastat: obligación de presentar y plazos'),
        ('boe2026n26916', 'Orden HAC/1381/2026, que sube el umbral del Intrastat'),
        ('aeat-intrastat-estadistica-comercio-intracomunita', 'AEAT, Calendario del contribuyente 2027: Intrastat')],
       'Son dos cosas distintas y ninguna sustituye a la otra. El Intrastat es una estadística mensual de la mercancía que se mueve entre países de'
       ' la UE; no lleva servicios y le da igual cómo tribute la operación.',
       'Solo obliga a quien llega a 400.000 € al año en compras o en ventas, cada flujo por su lado; desde enero de 2027, a 800.000 €. Se presenta '
       'en los 12 primeros días naturales del mes siguiente.'),
    _q('¿Qué pasa si no lo presento o lo presento mal?',
       [('lgt', 'Ley General Tributaria, arts. 198 y 199 (texto consolidado)'),
        ('boe2015n10143', 'Ley 34/2015, que redacta el art. 199 de la Ley General Tributaria'), ('liva-25', 'Ley 37/1992 del IVA, art. 25')],
       'No presentarlo en plazo: 20 € por cada operador que tenía que ir, con un mínimo de 300 € y un máximo de 20.000 €; la mitad si lo presentas '
       'tarde sin que te lo pidan. Presentarlo con datos mal o incompletos: hasta el 2 % de lo no declarado o mal declarado, con un mínimo de 500 '
       '€.',
       'Si lo corriges tú antes de que te lo pidan, solo se sanciona lo corregido, y como presentado tarde. Y hay algo peor que la multa: la venta '
       'de bienes a la UE solo está exenta si está en el 349. Si alguna se te quedó fuera, corrígelo cuanto antes: la exención se mantiene si '
       'justificas el fallo ante la AEAT.'),
    _q('¿Cambia algo en 2027?',
       [('aeat-modelos-300-399', 'AEAT, diseños de registro de los modelos 300 al 399'),
        ('boe2026n26916', 'Orden HAC/1381/2026, que sube el umbral del Intrastat'), ('ue-32025l0516', 'Directiva (UE) 2025/516, IVA en la era digital')],
       'En el 349, nada publicado: mismo modelo, mismas claves, mismo fichero y mismos plazos. Cambia lo de alrededor: hay diseños nuevos del 303, '
       'el 322 y el 353, y el umbral del Intrastat sube a 800.000 €.',
       'Más adelante sí: las ventas en consigna no admiten envíos nuevos después del 30 de junio de 2028 y, desde el 1 de julio de 2030, la UE '
       'sustituye el 349 por un envío de datos de cada operación.'))

GRUPOS = [
    {'grupo': 'El modelo 349', 'parte': '349', 'temas': [_T_349_QUIEN, _T_349_QUE, _T_349_BIENES, _T_349_VIES, _T_349_IMPORTES, _T_349_RECTIFICAR, _T_349_OTROS]}]
