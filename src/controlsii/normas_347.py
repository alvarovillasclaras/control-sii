"""Las normas del modelo 347, en preguntas y respuestas, para la Ayuda (normas.py)."""
from controlsii.normas import pregunta as _q
from controlsii.normas import tema as _t

_T_347_QUIEN = _t(
    '347-quien', 'Quién presenta el 347', 'Quién lo presenta, por qué las sociedades del SII no y quién más se libra', ['cartas', 'vista'],
    _q('¿Qué es el 347 y quién lo presenta?',
       [('rgat-31', 'Real Decreto 1065/2007, artículo 31'), ('aeat-obligados-presentar-modelo-347', 'AEAT: obligados a presentar el modelo 347')],
       'Es la declaración anual de operaciones con terceras personas: la lista de los clientes y proveedores con los que has pasado de 3.005,06 € '
       'en el año, con lo que suma cada uno. Es informativa: con ella no se paga nada.',
       'La presentan las empresas y los profesionales y, por sus compras, también las comunidades de propietarios, las entidades de carácter social'
       ' y las Administraciones. Va una vez al año, en febrero, por el año anterior.'),
    _q('¿Lo presentan las sociedades que están en el SII?',
       [('rgat-32', 'Real Decreto 1065/2007, artículo 32'), ('aeat-preguntas-frecuentes-347', 'AEAT: preguntas frecuentes del modelo 347'),
        ('aeat-preguntas-frecuentes', 'AEAT: preguntas frecuentes del SII, cuestiones generales')],
       'No. Quien lleva los libros de IVA en la sede de la AEAT queda fuera por la letra e) del artículo 32 del Real Decreto 1065/2007, desde el '
       '347 de 2017 (hasta 2018 era la letra f). Tampoco se presenta el del año en que se entra en el SII, aunque sea a mitad.',
       'Quien sale, por ejemplo al quedar excluido del registro de devolución mensual, vuelve a presentarlo. Una sociedad del grupo que no esté en '
       'el SII sí lo presenta. Por eso Control SII no prepara el fichero: te enseña quién entraría si tuvieras que presentarlo.'),
    _q('¿Quién más no tiene que presentarlo?',
       [('rgat-32', 'Real Decreto 1065/2007, artículo 32'),
        ('aeat-excluidos-obligacion-presentar-modelo-347', 'AEAT: excluidos de la obligación de presentar el modelo 347')],
       'Quien no tiene en España sede, establecimiento permanente ni domicilio fiscal.',
       'Los autónomos y las comunidades de bienes (y otras entidades sin personalidad que reparten sus rentas entre los socios) que van por módulos'
       ' en el IRPF y, a la vez, por el régimen simplificado, el agrario o el recargo de equivalencia en el IVA; aun así declaran lo que facturan '
       'y, si están en el simplificado, también las compras que anotan en su libro de facturas recibidas.',
       'Quien no ha pasado de 3.005,06 € con nadie en el año. Y quien solo ha hecho operaciones de las que no se declaran. Te sirve para entender '
       'por qué un cliente o un proveedor te dice que él no lo presenta.'))

_T_347_QUE = _t(
    '347-que', 'Qué se declara en el 347', 'Qué operaciones cuentan, con qué clave y cuáles van en una línea aparte', ['cartas', 'vista'],
    _q('¿Qué operaciones cuentan?', [('rgat-33', 'Real Decreto 1065/2007, artículo 33'), ('rgat-35', 'Real Decreto 1065/2007, artículo 35')],
       'Las compras y las ventas de bienes y de servicios, sean habituales u ocasionales, las operaciones inmobiliarias y las subvenciones que no '
       'hay que devolver. Da igual que lleven IVA, estén exentas o no estén sujetas: cuentan todas, salvo las de «Lo que no va». Los anticipos '
       'también cuentan, cuando se pagan o se cobran.',
       'Y se relaciona a cualquier persona o entidad, «cualquiera que sea su naturaleza o carácter»: empresas, particulares, Administraciones o '
       'extranjeros.'),
    _q('¿Qué es cada clave de operación?',
       [('orden347-anexo', 'Orden EHA/3012/2008, anexo (diseños de registro)'), ('aeat-cumplimentacion-347', 'AEAT: cumplimentación del modelo 347')],
       'Son siete: A, compras de bienes y servicios; B, ventas; C, cobros por cuenta de terceros de más de 300,51 €; D, compras ajenas a la '
       'actividad de entidades públicas, partidos, sindicatos, comunidades de propietarios y entidades sociales; E, subvenciones y ayudas que pagan'
       ' las Administraciones; F, ventas de agencias de viajes; y G, compras de transporte aéreo de las agencias de viajes.',
       'En un grupo de sociedades normal solo hay A y B. Un mismo NIF puede salir con las dos: como proveedor y como cliente.'),
    _q('¿Qué operaciones van en una línea aparte?',
       [('rgat-34', 'Real Decreto 1065/2007, artículo 34'), ('orden347-anexo', 'Orden EHA/3012/2008, anexo (diseños de registro)'),
        ('aeat-cumplimentacion-347', 'AEAT: cumplimentación del modelo 347')],
       'Las que la norma manda separar de las demás operaciones con esa misma persona: el alquiler de locales de negocio, los seguros (solo las '
       'aseguradoras), las operaciones en criterio de caja, las compras con inversión del sujeto pasivo y las exentas por ir a un depósito distinto'
       ' del aduanero.',
       'Cada una lleva su marca, y la de inversión la pone solo quien compra. Por eso un proveedor puede salir en dos líneas, y una línea puede '
       'llevar dos marcas: un alquiler en criterio de caja lleva las dos.',
       'En el alquiler y en los seguros, el umbral de 3.005,06 € se sigue mirando sobre todo lo de esa persona; de las demás marcas la norma no lo '
       'dice tan claro.'),
    _q('¿Qué se pide de más en el alquiler de un local?',
       [('rgat-34', 'Real Decreto 1065/2007, artículo 34'), ('boe2014n9740', 'Orden HAP/1732/2014 (modelos 347 y 180)'),
        ('aeat-cumplimentacion-347', 'AEAT: cumplimentación del modelo 347')],
       'Quien alquila el local a otro añade, por cada uno, el importe del año, la referencia catastral y dónde está; quien lo paga solo marca la '
       'operación. Si el alquiler lleva retención no va en el 347: desde 2014 lo declara el inquilino en el modelo 180, con la referencia '
       'catastral.',
       'En el SII, las facturas de alquiler que emites llevan la clave 11 si tienen retención, la 12 si no y la 13 si hay de las dos.'),
    _q('¿Cómo se declara el criterio de caja?',
       [('aeat-preguntas-frecuentes-347', 'AEAT: preguntas frecuentes del modelo 347'), ('aeat-desglose-347', 'AEAT: desglose del modelo 347'),
        ('rgat-33', 'Real Decreto 1065/2007, artículo 33')],
       'Con el importe del año entero, sin trimestres, y por duplicado: lo que suman las facturas del año por la regla normal y lo que se ha '
       'devengado con el criterio de caja, que es lo cobrado o pagado en el año (lo que siga pendiente el 31 de diciembre del año siguiente al de '
       'la operación cuenta ese día, aunque no se haya cobrado).',
       'Lo hace quien aplica el régimen, con todas sus operaciones, y también quien le compra, solo con esas compras. Un ejemplo de la AEAT: '
       'facturas 4.000 € en un año y cobras 2.500 €; ese año declaras 4.000 € y 2.500 €, y al siguiente, 0 € y 1.500 €.'),
    _q('¿Y el dinero en efectivo y la venta de inmuebles?',
       [('rgat-34', 'Real Decreto 1065/2007, artículo 34'), ('rgat-35', 'Real Decreto 1065/2007, artículo 35'),
        ('aeat-7-suministro-otras-operaciones-con-caracter', 'AEAT: preguntas frecuentes del SII, operaciones que se informan una vez al año')],
       'Lo que cobras en metálico de una misma persona, si pasa de 6.000 € en el año, se declara aparte y solo con el importe anual. Si lo cobras '
       'cuando el 347 de ese año ya está presentado, va en el del año del cobro.',
       'Lo que cobras por vender inmuebles con IVA va en la misma línea que tus demás ventas a ese cliente y, además, en sus casillas propias. '
       'Quien está en el SII informa el metálico una vez al año en el propio SII; Control SII no descarga ese dato.'),
    _q('¿Y las subvenciones y los suplidos?',
       [('rgat-33', 'Real Decreto 1065/2007, artículo 33'), ('aeat-cumplimentacion-347', 'AEAT: cumplimentación del modelo 347'),
        ('boe2025n25390', 'Orden HAC/1431/2025 (número de convocatoria en el 347)'), ('liva', 'Ley 37/1992, del IVA, artículo 78')],
       'Una subvención que no hay que devolver cuenta como una operación más: quien la recibe la suma con sus ventas, y la empresa que la da, con '
       'sus compras. La Administración que la paga la declara siempre, sea cual sea el importe, con la clave E y, desde el 347 de 2025, con el '
       'número de la convocatoria.',
       'Los suplidos, lo que pagas en nombre de tu cliente porque él te lo encarga, no son base del IVA y no suman. En el SII no hay subvenciones: '
       'si las cobras o las das, faltarán en lo que enseña Control SII.'))

_T_347_IMPORTES = _t(
    '347-importes', 'Importes y trimestres del 347', 'El límite de 3.005,06 €, el IVA y a qué trimestre va cada factura', ['cartas', 'vista'],
    _q('¿Cuándo se pasa de 3.005,06 €?',
       [('rgat-33', 'Real Decreto 1065/2007, artículo 33'), ('aeat-preguntas-frecuentes-347', 'AEAT: preguntas frecuentes del modelo 347')],
       'Cuando lo que sumas en el año natural con una misma persona o entidad supera esa cifra; con 3.005,06 € justos no entra. Las compras y las '
       'ventas se miran por separado: quien es cliente y proveedor puede entrar por un lado y no por el otro.',
       'Y se mira sin el signo: un año que acaba en −4.000 €, por abonos, también se declara, en negativo.'),
    _q('¿El importe lleva IVA?',
       [('rgat-34', 'Real Decreto 1065/2007, artículo 34'), ('aeat-importe-operaciones-347', 'AEAT: importe de las operaciones del modelo 347')],
       'Sí: es el total de la factura, con el IVA y el recargo de equivalencia. Si la operación está exenta o no sujeta, es su base. Si el IVA lo '
       'liquida quien compra (inversión del sujeto pasivo), la factura viene sin cuota y se declara lo que pone. Se restan las devoluciones, los '
       'descuentos y las bonificaciones.',
       'Si alguien te da sus importes sin IVA, no van a cuadrar con los tuyos.'),
    _q('¿A qué trimestre va cada factura?',
       [('rgat-35', 'Real Decreto 1065/2007, artículo 35'), ('riva-69', 'Reglamento del IVA, artículo 69'),
        ('aeat-preguntas-frecuentes-347', 'AEAT: preguntas frecuentes del modelo 347')],
       'Al del periodo en que toca anotarla en los libros de IVA. La que emites, al periodo en que liquidas su IVA. La que recibes, al periodo en '
       'que la registras y la deduces. Por eso un proveedor puede tener en el primer trimestre una factura que tú tienes en el segundo, y nadie se '
       'ha equivocado. Control SII usa el periodo con que cada factura está en el SII.'),
    _q('¿Y los abonos, las rectificativas y los anticipos?',
       [('rgat-35', 'Real Decreto 1065/2007, artículo 35'), ('aeat-preguntas-frecuentes-347', 'AEAT: preguntas frecuentes del modelo 347'),
        ('aeat-imputacion-temporal-347', 'AEAT: imputación temporal del modelo 347')],
       'Los abonos y las rectificativas van en el trimestre y en el año en que se hacen, con su signo, no en los de la factura que corrigen. Un '
       'ejemplo de la AEAT: vendes 20.000 € en diciembre y te devuelven 4.000 € en marzo; el primer año declaras 20.000 € y el segundo, −4.000 €.',
       'Un anticipo cuenta cuando se cobra o se paga, y después la operación se declara por el total menos el anticipo.'))

_T_347_FUERA = _t(
    '347-fuera', 'Lo que no va en el 347', 'Lo que ya se declara en otro modelo, el extranjero y las sociedades del grupo', ['cartas', 'vista'],
    _q('¿Qué operaciones no se declaran?',
       [('rgat-33', 'Real Decreto 1065/2007, artículo 33'), ('aeat-operaciones-excluidas-modelo-347', 'AEAT: operaciones excluidas del modelo 347')],
       'Las que no obligan a hacer factura o no piden identificar al cliente, las ajenas a la actividad y las gratuitas exentas o no sujetas. Los '
       'alquileres exentos que cobran personas físicas, los sellos y efectos timbrados y lo exento de las entidades de carácter social.',
       'Las importaciones y las exportaciones de mercancías, y los envíos de bienes entre la Península o Baleares y Canarias, Ceuta o Melilla. Y '
       'todo aquello de lo que ya se informa a la AEAT en otra declaración periódica. Son las nueve letras del artículo 33.2 del Real Decreto '
       '1065/2007; lo demás se declara.'),
    _q('¿Qué es «lo que ya va en otra declaración»?',
       [('rgat-33', 'Real Decreto 1065/2007, artículo 33'), ('boe2014n9740', 'Orden HAP/1732/2014 (modelos 347 y 180)'),
        ('riva-79', 'Reglamento del IVA, artículo 79 (qué va en el 349)')],
       'Lo que la AEAT ya recibe cada cierto tiempo en otro modelo con los mismos datos. Lo dice una orden para los alquileres de locales con '
       'retención, que declara el inquilino en el modelo 180.',
       'Con el mismo criterio se dejan fuera las operaciones con empresas de otros países de la UE que van en el 349 y lo que lleva retención y '
       'sale en otro resumen anual: los servicios de profesionales (190) y los rendimientos del capital (193). El SII no dice qué facturas llevan '
       'retención: en Control SII lo marcas tú.'),
    _q('¿Y las operaciones con el extranjero?',
       [('rgat-33', 'Real Decreto 1065/2007, artículo 33'), ('orden347-anexo', 'Orden EHA/3012/2008, anexo (diseños de registro)'),
        ('aeat-cumplimentacion-347', 'AEAT: cumplimentación del modelo 347')],
       'Los bienes que entran o salen de la UE son importaciones y exportaciones: no van. Tampoco va lo que ya declaras en el 349: las entregas y '
       'adquisiciones intracomunitarias de bienes y los servicios con empresas de la UE en los que el IVA lo liquida quien los recibe.',
       'Lo demás con empresas de la UE sí va; por ejemplo, lo que un proveedor de la UE te entrega dentro de España. Y van los servicios con '
       'empresas de fuera de la UE, que no son mercancías ni están en el 349. A quien no tiene NIF español se le identifica con el código de '
       'provincia 99 y su país, o con su NIF-IVA si es de la UE.'),
    _q('¿Y entre sociedades del mismo grupo?', [('rgat-33', 'Real Decreto 1065/2007, artículo 33')],
       'Se declaran como las demás: la lista de lo que no va no tiene ninguna excepción para el grupo, ni para el régimen especial del grupo de '
       'entidades. Cada sociedad relaciona a las otras como proveedoras o como clientes si pasa de 3.005,06 € con ellas.',
       'En la práctica, las sociedades de un grupo de IVA están en el SII y no presentan el 347; la regla importa para las que no lo están.'))

_T_347_PLAZOS = _t(
    '347-plazos', 'Plazos y sanciones del 347', 'Cuándo se presenta, cómo se corrige y qué pasa si no', ['cartas', 'vista'],
    _q('¿Cuándo se presenta?',
       [('aeat-plazos-presentacion-347', 'AEAT: plazos de presentación del modelo 347'), ('orden347-10', 'Orden EHA/3012/2008, artículo 10'),
        ('boe2018n14901', 'Orden HAC/1148/2018'), ('boe2013n12385', 'Orden HAP/2194/2013, artículo 17')],
       'En febrero, por las operaciones del año anterior. El de 2026 se presenta del 1 de febrero al 1 de marzo de 2027, porque el 28 de febrero '
       'cae en domingo. Si un fallo técnico impide presentarlo por internet, hay cuatro días naturales más. El plazo no ha cambiado: desde 2018 '
       'está fijado en febrero «con carácter indefinido».'),
    _q('¿Cómo se presenta y cómo se corrige?',
       [('aeat-forma-presentacion-347', 'AEAT: forma de presentación del modelo 347'),
        ('aeat-cuestiones-relevantes', 'AEAT: cuestiones relevantes de la campaña de informativas 2026'),
        ('boe2013n12385', 'Orden HAP/2194/2013, artículos 12, 13 y 17')],
       'Por internet. Las sociedades, con certificado electrónico; las personas físicas pueden usar Cl@ve. Hay un formulario en la sede para hasta '
       '40.000 registros y, si son más, se envía un fichero. Para corregirlo, en el formulario se añaden, se cambian o se dan de baja registros de '
       'la declaración ya presentada.',
       'Con fichero, una complementaria añade lo que faltaba y una sustitutiva reemplaza entera la anterior, que antes hay que dar de baja.'),
    _q('¿Qué pasa si no se presenta o se presenta tarde?', [('lgt-198', 'Ley 58/2003, General Tributaria, artículo 198')],
       'No presentarlo en plazo es una infracción leve. La multa es de 20 € por cada persona o entidad que tenía que figurar, con un mínimo de 300 '
       '€ y un máximo de 20.000 €. Si lo presentas tarde por tu cuenta, antes de que la AEAT te lo pida, todo baja a la mitad: 10 € por cada una, '
       'entre 150 € y 10.000 €.'),
    _q('¿Y si los datos están mal?',
       [('lgt-199', 'Ley 58/2003, General Tributaria, artículo 199'), ('lgt-198', 'Ley 58/2003, General Tributaria, artículo 198')],
       'Presentarlo incompleto, inexacto o con datos falsos es una infracción grave.',
       'Si lo que está mal son importes, la multa llega al 2 % de lo no declarado o mal declarado, con un mínimo de 500 €: es el 0,5 %, el 1 %, el '
       '1,5 % o el 2 % según eso pase del 10 %, el 25 %, el 50 % o el 75 % de lo que había que declarar, y 500 € fijos si no llega al 10 %.',
       'Si lo que está mal es otro dato, como un NIF, son 200 € por cada persona o entidad. Si lo corriges tú después del plazo, sin que te lo '
       'pidan, no hay multa por el error: se paga la de presentar tarde, por lo corregido.'))

_T_347_CARTAS = _t(
    '347-cartas', 'Si te preguntan por el 347', 'Las cartas para confirmar importes y por qué no siempre coinciden', ['cartas', 'vista'],
    _q('¿Tengo que contestar a quien me pide confirmar los importes del 347?',
       [('rgat-31', 'Real Decreto 1065/2007, artículos 31 a 35'), ('lgt-93', 'Ley 58/2003, General Tributaria, artículo 93')],
       'Ninguna norma del 347 lo impone: ni el Reglamento ni la orden del modelo hablan de esas cartas. Es una costumbre entre empresas para que lo'
       ' que declara cada una coincida. Con quien sí hay obligación de informar es con la AEAT, cuando lo pide.',
       'Aun así conviene contestar: quien te pregunta va a declarar lo que tiene contigo, y es mejor ver antes las diferencias.'),
    _q('Estoy en el SII: ¿qué contesto?',
       [('rgat-32', 'Real Decreto 1065/2007, artículo 32'), ('aeat-preguntas-frecuentes-347', 'AEAT: preguntas frecuentes del modelo 347')],
       'Que tu sociedad no presenta el 347 porque lleva sus libros de IVA por el SII, y que aun así le confirmas los importes. Dáselos como los '
       'pide el 347: el total del año con IVA, por trimestres, y las compras separadas de las ventas.',
       'Si sus facturas llevan retención y ya salen en un resumen anual de retenciones (el 180 en los alquileres de locales, el 190 en los '
       'servicios de profesionales), dile que por eso no van en el 347. Control SII lo saca de lo descargado del SII y te deja la respuesta '
       'escrita; no envía nada.'),
    _q('Sus importes no coinciden con los míos: ¿quién se equivoca?',
       [('aeat-preguntas-frecuentes-347', 'AEAT: preguntas frecuentes del modelo 347'), ('rgat-35', 'Real Decreto 1065/2007, artículo 35')],
       'Muchas veces, nadie. Lo más corriente es que una factura esté en trimestres distintos: el proveedor la cuenta cuando la emite y el cliente '
       'cuando la registra, y la AEAT ya avisa de que así «surgirán diferencias».',
       'También pasa que uno da los importes sin IVA, que falta un abono, o que hay facturas con retención o suplidos que una parte ha sumado. Si '
       'después de eso sigue sin cuadrar, pedid el detalle de las facturas.'))

GRUPOS = [
    {'grupo': 'El modelo 347', 'parte': '347', 'temas': [_T_347_QUIEN, _T_347_QUE, _T_347_IMPORTES, _T_347_FUERA, _T_347_PLAZOS, _T_347_CARTAS]}]
