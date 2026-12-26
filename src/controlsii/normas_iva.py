"""Las normas del IVA, en preguntas y respuestas, para la Ayuda (normas.py): qué se presenta y cuándo, y cómo se calcula."""
from controlsii.normas import pregunta as _q
from controlsii.normas import tema as _t

_IVA_CUANDO = _t(
    'iva-cuando', 'Qué se presenta y cuándo', 'El 303, el 322 y el 353: quién, cada cuánto y hasta qué día', ['iva', 'vista'],
    _q('¿Qué modelo presenta cada sociedad?',
       [('boe2007n20484-1', 'Orden EHA/3434/2007, arts. 1 y 2 (modelos 322 y 353)'), ('boe2008n20953-1', 'Orden EHA/3786/2008, art. 1 (modelo 303)'),
        ('riva-71', 'Reglamento del IVA, art. 71.1')],
       'Cada sociedad que aplica el régimen del grupo de IVA presenta su 322, y la dominante, además, el 353, que suma los resultados de todas. Las'
       ' sociedades que no están en ningún grupo presentan el 303. En las que están en el SII por obligación, los tres son de cada mes.',
       'Se presentan aunque ese mes no haya habido ninguna operación: entonces se marca «sin actividad». La excepción es la sociedad que solo hace '
       'operaciones exentas (las de los artículos 20 y 26 de la Ley del IVA): no tiene que presentar autoliquidaciones periódicas.'),
    _q('¿Por qué mis sociedades liquidan el IVA cada mes?', [('riva-71', 'Reglamento del IVA, art. 71.3'), ('riva-62', 'Reglamento del IVA, art. 62.6')],
       'El IVA se liquida por trimestres, salvo en cinco casos en que es cada mes: haber pasado de 6.010.121,04 € de operaciones el año anterior; '
       'haber comprado todo o parte de un negocio (una rama de actividad) cuando tus operaciones del año anterior, sumadas a las que hizo el '
       'vendedor con ese negocio, pasan de esa cifra, y entonces desde el periodo siguiente a la compra; estar en el registro de devolución mensual'
       ' (REDEME); aplicar el régimen del grupo de entidades, o tener un depósito fiscal de gasolinas, gasóleos o biocarburantes (o sacar de él '
       'esos productos).',
       'Quien liquida cada mes tiene que llevar los libros por el SII. Es lo primero lo que obliga a lo segundo, no al revés: quien entra en el SII'
       ' por decisión propia sigue con su 303 trimestral.'),
    _q('¿Hasta qué día hay para presentar?',
       [('riva-71', 'Reglamento del IVA, art. 71.4'), ('riva-61ter', 'Reglamento del IVA, art. 61 ter.3 (grupo de entidades)'),
        ('aeat-plazo-presentacion-modelo-303', 'Agencia Tributaria: plazo de presentación del modelo 303')],
       'Hasta el día 30 del mes siguiente, también cuando ese mes tiene 31 días. El de enero, hasta el último día de febrero. El de diciembre, '
       'hasta el 30 de enero, y es además el que lleva los datos del año. El 322 y el 353 tienen el mismo plazo, pero el 353 va detrás de los 322.',
       'Quien liquida por trimestres tiene hasta el día 20, y el cuarto trimestre, hasta el 30 de enero.'),
    _q('¿Y si el último día es sábado, domingo o fiesta?',
       [('boe2015n10565-30', 'Ley 39/2015, art. 30.5'),
        ('aeat-plazos-presentacion-autoliquidaciones-domici', 'Agencia Tributaria: plazos de presentación y de domiciliación de 2027'),
        ('aeat-vencimientos-dias-inhabiles-sabados-festivos', 'Agencia Tributaria: vencimientos en días inhábiles, sábados y festivos')],
       'El plazo pasa al primer día hábil siguiente, y el sábado cuenta como inhábil. Lo mismo si es fiesta en tu comunidad o en tu municipio.',
       'En 2027 ocurre cuatro veces: el IVA de diciembre de 2026 se presenta hasta el lunes 1 de febrero; el de enero, hasta el 1 de marzo; el de '
       'abril, hasta el 31 de mayo, y el de septiembre, hasta el 2 de noviembre.'),
    _q('¿Hasta cuándo puedo domiciliar el pago?',
       [('boe2009n10326-anii', 'Orden EHA/1658/2009, anexo II (plazos de domiciliación)'), ('boe2009n10326-3', 'Orden EHA/1658/2009, art. 3.2'),
        ('aeat-plazos-presentacion-autoliquidaciones-domici', 'Agencia Tributaria: plazos de presentación y de domiciliación de 2027')],
       'Hasta el día 25, cinco días antes de que acabe el plazo; el de enero, hasta el 23 de febrero, o el 24 si el año es bisiesto. Vale para el '
       '303 mensual y para el 353.',
       'Si el plazo de presentación se alarga por acabar en inhábil, el de domiciliación se alarga igual, pero entre los dos tienen que quedar, '
       'como mínimo, tres días hábiles o cinco naturales. Por eso las fechas bailan: en 2027, el IVA de febrero solo se puede domiciliar hasta el '
       '23 de marzo, con la Semana Santa por medio.',
       'En un grupo, los 322 tienen que estar presentados antes de ese día, porque el 353 va después.'))

_IVA_GRUPO = _t(
    'iva-grupo', 'El grupo de IVA', 'Quién puede formarlo, cómo se suman los 322 en el 353 y quién responde', ['iva', 'vista'],
    _q('¿Qué sociedades pueden formar un grupo de IVA?',
       [('liva-163quinquies', 'Ley 37/1992, art. 163 quinquies'), ('riva-61bis', 'Reglamento del IVA, art. 61 bis.7')],
       'Una dominante y las sociedades en las que tiene, directa o indirectamente, más del 50 % del capital o de los votos durante todo el año '
       'natural, y a las que controla de verdad. Todas tienen que estar establecidas en el territorio donde se aplica el IVA, y ninguna puede estar'
       ' en dos grupos.',
       'La ley pide también vínculos económicos y de organización, que se dan por supuestos cuando existe esa participación. La dominante no puede '
       'depender, a su vez, de otra sociedad de aquí que pudiera serlo.'),
    _q('¿Cómo y cuándo se opta por el grupo?',
       [('liva-163sexies', 'Ley 37/1992, art. 163 sexies'), ('liva-163nonies', 'Ley 37/1992, art. 163 nonies.cuatro.1.ª'),
        ('riva-61bis', 'Reglamento del IVA, art. 61 bis'), ('boe2008n20955-1', 'Orden EHA/3788/2008, arts. 1 y 2 (modelo 039)')],
       'Cada sociedad lo acuerda en su consejo de administración antes de que empiece el año, y la dominante lo comunica a la AEAT en diciembre con'
       ' el modelo 039. La opción dura tres años como mínimo y se prorroga sola; la renuncia también se comunica en diciembre y vale otros tres.',
       'Cada diciembre, la dominante envía la lista de sociedades del año siguiente; los cambios de durante el año, dentro del plazo de la '
       'autoliquidación del mes en que ocurren. Una sociedad comprada entra en el grupo el año siguiente y una recién creada, desde su '
       'constitución.',
       'La que deja de cumplir los requisitos sale desde ese mismo mes y pasa a presentar el 303.'),
    _q('¿Qué diferencia hay entre el nivel básico y el avanzado?',
       [('liva-163octies', 'Ley 37/1992, art. 163 octies'), ('liva-163sexies', 'Ley 37/1992, art. 163 sexies.cinco'),
        ('aeat-contenido-grupo-entidades', 'Agencia Tributaria: Manual práctico IVA 2026, contenido del régimen del grupo de entidad…')],
       'En el básico, cada sociedad calcula su IVA como siempre y el grupo solo sirve para sumar resultados: lo que una tiene que ingresar se '
       'compensa con lo que a otra le sale a su favor.',
       'En el avanzado, además, lo que se facturan entre ellas lleva IVA solo sobre el coste de lo comprado con IVA, esas operaciones forman un '
       'sector aparte y se puede renunciar a exenciones operación por operación.',
       'A cambio, la dominante tiene que llevar un sistema de información analítica; no llevarlo se sanciona con el 2 % del volumen de operaciones '
       'del grupo. El avanzado se elige para todo el grupo, en diciembre, y por un año como mínimo. Control SII prepara los ficheros del nivel '
       'básico.'),
    _q('¿Cómo se juntan los 322 en el 353?',
       [('liva-163nonies', 'Ley 37/1992, art. 163 nonies.cuatro.2.ª'), ('liva-163octies', 'Ley 37/1992, art. 163 octies.cuatro'),
        ('aeat-instrucciones-353', 'Agencia Tributaria: instrucciones del modelo 353')],
       'El 353 lleva, de cada sociedad, el resultado de su 322 (la casilla 68) y su justificante, y los suma en la casilla 01. A esa suma se le '
       'restan las cuotas a compensar que el grupo arrastra de meses anteriores (casillas 02, 08 y 09), y sale lo que se ingresa, se compensa o se '
       'pide.',
       'Por eso primero se presentan todos los 322, también el de la dominante, y después el 353. El saldo a favor de una sociedad que ya ha '
       'entrado en un 353 es del grupo: esa sociedad no puede volver a usarlo en sus 322.'),
    _q('¿Y las cuotas a compensar que una sociedad traía de antes de entrar en el grupo?',
       [('aeat-instrucciones-322', 'Agencia Tributaria: instrucciones del modelo 322 (casilla 66)'),
        ('liva-163nonies', 'Ley 37/1992, art. 163 nonies.cuatro.2.ª')],
       'No pasan al grupo. Las compensa solo esa sociedad, en su propio 322, en la casilla 66, y lo que queda después es lo que va al 353. Al '
       'revés, si el régimen deja de aplicarse y al grupo le quedan cuotas por compensar, se reparten entre las sociedades en proporción a su '
       'volumen de operaciones del último año con grupo.'),
    _q('¿Qué pasa si una sociedad no presenta su 322 a tiempo?',
       [('riva-61ter', 'Reglamento del IVA, art. 61 ter.1'), ('liva-163nonies', 'Ley 37/1992, art. 163 nonies.cinco'),
        ('lgt-198', 'Ley General Tributaria, art. 198')],
       'La dominante puede presentar igualmente el 353 en plazo. El 322 que llegue tarde lleva el recargo por presentar fuera de plazo sobre su '
       'propio resultado, aunque ese saldo ya estuviera dentro del 353. Si el que llega tarde es el 353, el recargo va sobre su resultado y '
       'responde la dominante.',
       'Y un 322 presentado tarde sin nada que ingresar tiene multa fija: 200 €, o 100 € si lo presentas antes de que te lo reclamen.'),
    _q('¿Quién paga en el grupo y quién responde?',
       [('liva-163nonies', 'Ley 37/1992, art. 163 nonies (apartados dos, tres, seis y siete)'),
        ('aeat-obligaciones-especificas', 'Agencia Tributaria: Manual práctico IVA 2026, obligaciones específicas del grupo de enti…')],
       'Paga, compensa o pide la devolución la dominante, con el 353: los 322 no llevan ingreso ni cuenta. Pero todas las sociedades del grupo '
       'responden solidariamente de esa deuda.',
       'La dominante representa al grupo ante la AEAT y es la que comete la infracción si se incumple algo propio del régimen, incluido el ingreso;'
       ' las demás responden también del pago de esas sanciones. Cada sociedad responde de lo suyo, como su 322 o sus libros.'))

_IVA_PAGAR = _t(
    'iva-pagar', 'Pagar, compensar o pedir la devolución', 'Cómo se paga, cuándo devuelve la AEAT y el registro de devolución mensual', ['iva', 'vista'],
    _q('¿Cómo se paga?',
       [('aeat-modelo-303', 'Agencia Tributaria: Modelo 303 - Ayuda técnica'), ('aeat-modelo-353', 'Agencia Tributaria: Modelo 353 - Ayuda técnica'),
        ('boe2013n12385-6', 'Orden HAP/2194/2013, arts. 6 a 8')],
       'De dos maneras. Con domiciliación: al presentar eliges esa opción y escribes el IBAN, hasta el día 25.',
       'O pagando antes y presentando con el justificante del pago, el NRC, de 22 caracteres: se obtiene en la pasarela de la sede (cargo en '
       'cuenta, tarjeta o Bizum) o en tu banco, y el pago y la presentación tienen que ser el mismo día.',
       'El 303 admite además presentar reconociendo la deuda, para pedir después un aplazamiento o una compensación, o para pagar por transferencia'
       ' desde un banco que no colabora con la AEAT.'),
    _q('¿Se puede aplazar el IVA?', [('lgt-65', 'Ley General Tributaria, art. 65.2'), ('boe2026n24701', 'Real Decreto-ley 43/2026, art. 4')],
       'En principio, no: la ley no deja aplazar ni fraccionar los impuestos que se repercuten, y la solicitud se inadmite. La excepción es '
       'demostrar que tus clientes no te han pagado esas cuotas. Desde 2027 tampoco se pueden aplazar los pagos a cuenta del nuevo régimen de '
       'declaración anual, que no es para sociedades.'),
    _q('¿Cuándo puedo pedir la devolución en vez de compensar?',
       [('liva-99', 'Ley 37/1992, art. 99.cinco'), ('liva-115', 'Ley 37/1992, art. 115'),
        ('riva-30', 'Reglamento del IVA, art. 30 (registro de devolución mensual)'),
        ('aeat-instrucciones-2026-303', 'Agencia Tributaria: instrucciones de 2026 del modelo 303')],
       'Si el resultado sale a tu favor, lo normal es compensarlo: se resta en los meses siguientes, durante cuatro años. La devolución solo se '
       'puede pedir en la autoliquidación de diciembre o, si estás en el registro de devolución mensual (REDEME), cualquier mes.',
       'En un grupo tienen que estar inscritas todas las sociedades, y la pide la dominante. Al pedirla va todo el saldo, también las cuotas de '
       'meses anteriores. Y si aplicas cuotas anteriores a un mes que sale a ingresar, tienen que ser todas las que quepan.',
       'En el 303, lo pendiente va en la casilla [110], lo que aplicas ahora en la [78] y lo que queda en la [87].'),
    _q('¿En qué cuenta devuelve la AEAT y cuánto tarda?',
       [('riva-30', 'Reglamento del IVA, art. 30.12'), ('liva-115', 'Ley 37/1992, art. 115.tres'),
        ('aeat-modelo-353', 'Agencia Tributaria: Modelo 353 - Ayuda técnica')],
       'En la cuenta (IBAN) que escribes en la propia autoliquidación cada vez que pides una devolución; tiene que ser tuya. En un grupo es la de '
       'la dominante y va en el 353. Puede estar en otro país de la Unión Europea o de la zona SEPA, pero entonces se rellena en la web.',
       'La AEAT tiene seis meses desde que acaba el plazo de presentación, o desde que presentas si lo haces tarde; pasado ese tiempo paga '
       'intereses de demora sin que los pidas.'),
    _q('¿Qué es el registro de devolución mensual (REDEME)?',
       [('liva-116', 'Ley 37/1992 del IVA, art. 116'), ('riva-30', 'Reglamento del IVA, art. 30'),
        ('aeat-requisitos-redeme', 'AEAT: Manual práctico IVA 2026, requisitos del registro de devolución mensual'),
        ('aeat-novedades-normativa-2026', 'AEAT: novedades del Real Decreto-ley 43/2026')],
       'Es el registro en el que hay que estar para pedir la devolución cada mes, sin esperar a diciembre. Una sociedad sola lo pide con la '
       'declaración censal en noviembre del año anterior; en un grupo de IVA lo pide la dominante para todas, junto con la opción por el régimen '
       'del grupo, y tienen que acordarlo y cumplirlo todas.',
       'Hay que estar al corriente de las obligaciones tributarias y no tener actividades en régimen simplificado. Obliga a presentar cada mes y '
       'por vía electrónica, y a quedarse al menos el año para el que se pidió. Si Hacienda te excluye, no admite otra solicitud en tres años.',
       'Desde 2027 se añade un requisito: no haber optado por el nuevo régimen de declaración anual de pequeños empresarios.'))

_IVA_CORREGIR = _t(
    'iva-corregir', 'Corregir una declaración de IVA', 'La rectificativa del 303 y lo que vale para el 322 y el 353', ['iva', 'vista'],
    _q('¿Cómo se corrige un 303 ya presentado?',
       [('riva-7-2', 'Reglamento del IVA, art. 74 bis'), ('boe2024n16129', 'Orden HAC/819/2024, de 30 de julio'),
        ('aeat-autoliquidacion-rectificativa-303', 'Agencia Tributaria: preguntas frecuentes sobre la autoliquidación rectificativa del mode…')],
       'Con una autoliquidación rectificativa: otro 303 del mismo periodo, con todas las casillas bien, el justificante del que corrige y el '
       'motivo. Vale para subir el resultado, para bajarlo o para cambiar un dato que no lo altera.',
       'Existe desde el 303 de septiembre de 2024 (tercer trimestre, en los trimestrales); los periodos anteriores se siguen corrigiendo a la '
       'manera antigua. En la casilla 70 va el resultado positivo del 303 anterior, se hubiera pagado o no.',
       'No sirve para recuperar el IVA que cobraste de más a un cliente: eso se arregla con una factura rectificativa en el 303 del mes en que la '
       'haces (tienes un año) o pidiendo a la AEAT la rectificación.'),
    _q('¿Y un 322 o un 353?',
       [('aeat-instrucciones-322', 'Agencia Tributaria: instrucciones del modelo 322'),
        ('aeat-instrucciones-353', 'Agencia Tributaria: instrucciones del modelo 353'), ('lgt-122', 'Ley General Tributaria, art. 122'),
        ('lgt-120', 'Ley General Tributaria, art. 120')],
       'Siguen con el sistema antiguo, también en 2027. Si el resultado correcto es mayor, se presenta una complementaria con todas las casillas '
       'bien, el justificante de la anterior y lo que ya se declaró. Si es menor, no vale una complementaria: hay que pedir a la AEAT que '
       'rectifique la autoliquidación y esperar su respuesta.',
       'En un grupo se corrige primero el 322 y después el 353, que lleva el justificante nuevo.'))

_IVA_ANUAL = _t(
    'iva-anual', 'El IVA de fin de año', 'Por qué no se presenta el 390 y qué lleva la declaración de diciembre', ['iva', 'vista'],
    _q('¿Hay que presentar el 390?',
       [('boe2009n18472-1', 'Orden EHA/3111/2009, art. 1 (modelo 390)'), ('aeat-instrucciones-322', 'Agencia Tributaria: instrucciones del modelo 322')],
       'No, si llevas los libros por el SII: lo dice la orden que aprueba el 390. A cambio, la autoliquidación de diciembre (303 o 322) lleva un '
       'apartado más: la actividad y su epígrafe, el volumen de operaciones del año y, si los hay, la prorrata y los sectores diferenciados.',
       'La exoneración solo vale si presentas esa autoliquidación de diciembre. El 353 no lleva datos del año.'),
    _q('¿Qué es el volumen de operaciones y para qué sirve?', [('liva-121', 'Ley 37/1992, art. 121'), ('riva-71', 'Reglamento del IVA, art. 71.3')],
       'Es el total de tus ventas y servicios del año, sin el IVA, contando también las exentas. No entran las ventas ocasionales de inmuebles, las'
       ' de bienes de inversión ni las operaciones financieras que no sean habituales. Se declara en diciembre.',
       'Si pasa de 6.010.121,04 €, la sociedad liquida cada mes y está en el SII todo el año siguiente, aunque salga del grupo o del REDEME.'))

_IVA_SANCIONES = _t(
    'iva-sanciones', 'Recargos y sanciones del IVA', 'Lo que cuesta presentar tarde o mal', ['iva', 'vista'],
    _q('¿Qué recargo hay por presentar tarde?', [('lgt-27', 'Ley General Tributaria, art. 27'), ('lgt-191', 'Ley General Tributaria, art. 191.6')],
       'Si presentas e ingresas tarde sin que la AEAT te lo haya reclamado, no hay sanción: hay un recargo del 1 % más otro 1 % por cada mes '
       'completo de retraso, sobre lo que sale a ingresar. Desde los doce meses es el 15 %, y se añaden intereses de demora por el tiempo que pase '
       'de ese año. Se rebaja un 25 % si pagas todo en plazo.',
       'Lo mismo vale para la complementaria o la rectificativa que sube el resultado. La autoliquidación tardía tiene que decir de qué periodo es:'
       ' meter lo olvidado en un mes posterior no cuenta, y se sanciona.'),
    _q('¿Cuáles son las sanciones más habituales?',
       [('lgt-191', 'Ley General Tributaria, art. 191'), ('lgt-194', 'Ley General Tributaria, art. 194'), ('lgt-195', 'Ley General Tributaria, art. 195'),
        ('lgt-198', 'Ley General Tributaria, art. 198'), ('liva-171', 'Ley 37/1992, arts. 170 y 171'), ('lgt-188', 'Ley General Tributaria, art. 188')],
       ('lista', [
           '**Dejar de ingresar**: del 50 % al 150 % de lo no ingresado; el 50 % si no hay ocultación ni facturas falsas.',
           '**Pedir una devolución que no toca**, con datos falsos u omitidos: el 15 % de lo pedido y, si llega a cobrarse, del 50 % al 150 %.',
           '**Declarar de más cuotas a compensar** para meses futuros: el 50 %.',
           '**Presentar fuera de plazo** sin perjuicio para Hacienda: 200 €, o 100 € si lo haces por tu cuenta.',
           '**No declarar el IVA que te autoliquidas** (compras a la UE o con inversión del sujeto pasivo): la ley pone el 10 % de esa cuota, '
           'aunque el Tribunal Supremo y el TEAC lo consideran desproporcionado cuando la cuota era deducible y no hay fraude.']),
       'Las proporcionales bajan un 30 % si das tu conformidad y, sobre lo que quede, otro 40 % si pagas en plazo y no recurres.'))

_IVA_PRESENTAR = _t(
    'iva-presentar', 'Cómo se presenta el IVA', 'La sede, los ficheros, las ayudas de la AEAT y lo que cambia en 2027', ['iva', 'vista'],
    _q('¿Cómo se presentan?',
       [('aeat-modelo-322', 'Agencia Tributaria: Modelo 322 - Ayuda técnica'), ('aeat-modelo-353', 'Agencia Tributaria: Modelo 353 - Ayuda técnica'),
        ('aeat-modelos-300-399', 'Agencia Tributaria: diseños de registro de los modelos 300 al 399')],
       'Solo por internet, en la sede electrónica de la AEAT, con el certificado electrónico de la sociedad o el de un apoderado o un colaborador '
       'social. Puedes rellenar el formulario o importar un fichero hecho con el diseño de registro que publica la AEAT (con extensión .303, .322 o'
       ' .353), que es lo que prepara Control SII.',
       'Después se valida, se corrigen los errores y se firma y envía. La AEAT devuelve un PDF con el justificante, de 13 cifras, y un código de '
       'verificación: guárdalo. Para los ejercicios desde 2027 hay diseños de registro nuevos.'),
    _q('¿Qué ayudas da la AEAT a quien está en el SII?',
       [('aeat-pre-303', 'Agencia Tributaria: PRE 303 (servicio de ayuda del modelo 303)'),
        ('aeat-servicios-especificos-sii', 'Agencia Tributaria: Pre303, servicios específicos para SII'),
        ('aeat-cuestiones-generales-sobre-servicio-pre303', 'Agencia Tributaria: cuestiones generales sobre el servicio Pre303')],
       'El Pre303: el formulario del 303 llega con la cartera de cuotas a compensar, que dice de qué periodo viene cada una, y, si estás en el SII,'
       ' con casillas ya rellenas a partir de lo que has enviado (los «libros agregados»). Puedes cambiar los datos, pero lo que no cuadre conviene'
       ' corregirlo en el SII.',
       'Los libros agregados no los tienen los grupos de IVA, ni quien aplica el criterio de caja o la prorrata especial, tiene sectores '
       'diferenciados o ha presentado un modelo 319 en el periodo. Para el 322 y el 353 no hay nada parecido.'),
    _q('¿Compara la AEAT el SII con lo que declaro?',
       [('boe2026n5843', 'Resolución de 11 de marzo de 2026, directrices del Plan Anual de Control Tributario y Ad…'),
        ('aeat-cuestiones-generales-sobre-servicio-pre303', 'Agencia Tributaria: cuestiones generales sobre el servicio Pre303'),
        ('aeat-3-libro-registro-facturas-expedidas', 'Agencia Tributaria: preguntas frecuentes del SII, libro registro de facturas expedidas')],
       'Sí. En su plan de control de 2026 dice que avisará a quienes están en el SII cuando encuentre fallos en las casillas o diferencias entre '
       'los libros agregados y el 303 presentado, para que lo corrijan con una rectificativa desde el Pre303.',
       'No tienen que coincidir siempre: el IVA que te autoliquidas (compras a la UE o con inversión del sujeto pasivo) está en el 303 como '
       'devengado y en el SII solo en recibidas.',
       'Las diferencias más corrientes, según la AEAT: abonos que no van a las casillas de modificación, importaciones deducidas sin su documento '
       'de aduana en el SII e inversiones del sujeto pasivo mal marcadas.'),
    _q('¿Qué cambia en 2027?',
       [('boe2026n24701', 'Real Decreto-ley 43/2026, de 24 de noviembre, art. 3'),
        ('boe2026n27040', 'Resolución de 22 de diciembre de 2026, del Congreso de los Diputados (convalidación del …'),
        ('aeat-novedades-ano', 'Agencia Tributaria: Calendario del contribuyente 2027, novedades'),
        ('aeat-modelos-300-399', 'Agencia Tributaria: diseños de registro de los modelos 300 al 399'), ('boe2026n1761', 'Orden HAC/27/2026, de 22 de enero')],
       'Para las sociedades que liquidan cada mes, casi nada: los mismos modelos y los mismos plazos. Hay diseños de registro nuevos para los '
       'ficheros del 303, el 322 y el 353 de 2027.',
       'Nace un régimen de declaración anual del IVA, solo para personas físicas con hasta 85.000 € de operaciones: no pueden usarlo las '
       'sociedades, los grupos ni quien liquida cada mes. El reglamento pasa a decir que las autoliquidaciones se presentan en la sede electrónica,'
       ' que es lo que ya se hacía.',
       'En 2026 la novedad fue una casilla para los pagos a cuenta de carburantes (la 112 del 303 y del 322, la 10 del 353), que solo usan los '
       'depósitos fiscales.'))

_IVA_DEVENGO = _t(
    'iva-devengo', 'Cuándo se devenga el IVA', 'En qué mes cuenta cada venta, cada servicio, cada anticipo y cada compra de fuera', ['iva', 'vista'],
    _q('¿Cuándo se devenga el IVA de una venta o de un servicio?',
       [('liva-75', 'Ley 37/1992 del IVA, art. 75'), ('liva-90', 'Ley 37/1992 del IVA, art. 90'),
        ('aeat-entregas-bienes-prestaciones-servicios-deven', 'AEAT: Manual práctico IVA 2026, devengo de entregas y servicios')],
       'En una venta de bienes, el día en que pones el bien a disposición del cliente; en un servicio, cuando lo prestas. Da igual cuándo factures '
       'o cobres. En una obra con materiales, cuando se la entregas al dueño y, si es para una Administración pública, cuando la recibe. El tipo de'
       ' IVA es el que esté en vigor ese día.'),
    _q('¿Y si cobro un anticipo?',
       [('liva-75', 'Ley 37/1992 del IVA, art. 75'), ('liva-76', 'Ley 37/1992 del IVA, art. 76'),
        ('aeat-entregas-bienes-prestaciones-servicios-deven', 'AEAT: Manual práctico IVA 2026, devengo de entregas y servicios')],
       'El IVA de lo que cobras por adelantado se devenga el día del cobro, y solo por esa parte: haces la factura del anticipo y la declaras en '
       'ese mes. La factura final lleva el resto. Hay dos excepciones: las ventas exentas de bienes a otro país de la UE y las compras de bienes a '
       'la UE, donde un pago anticipado no devenga nada.'),
    _q('¿Y en los alquileres, los suministros y otros contratos que se cobran por periodos?',
       [('liva-75', 'Ley 37/1992 del IVA, art. 75'),
        ('aeat-entregas-bienes-prestaciones-servicios-deven', 'AEAT: Manual práctico IVA 2026, devengo de entregas y servicios')],
       'Se devenga cada vez que puedes exigir una parte del precio, aunque el cliente no pague: una renta que vence el día 1 es de ese mes. Si no '
       'hay precio o fecha pactados, o se cobra con más de un año de separación, el IVA se devenga cada 31 de diciembre por la parte del año.',
       'Lo mismo pasa, cada 31 de diciembre, con los servicios con inversión del sujeto pasivo que duran más de un año sin pagos intermedios.'),
    _q('¿Cuándo se devenga una compra a otro país de la UE? ¿Y una importación?',
       [('liva-76', 'Ley 37/1992 del IVA, art. 76'), ('liva-77', 'Ley 37/1992 del IVA, art. 77'), ('riva-74', 'Reglamento del IVA, art. 74'),
        ('aeat-adquisiciones-intracomunitarias', 'AEAT: Manual práctico IVA 2026, devengo de las adquisiciones intracomunitarias')],
       'La compra de bienes a la UE, el día 15 del mes siguiente a aquel en que sale el transporte o, si la factura del proveedor es anterior, en '
       'su fecha. Unos bienes que salen el 20 de enero con factura del 5 de febrero se devengan el 5 de febrero; sin factura hasta marzo, el 15 de '
       'febrero.',
       'La importación se devenga cuando la Aduana admite la declaración, y su IVA lo liquida la Aduana. Lo que deduces va siempre en tu '
       'autoliquidación, en las casillas de importaciones ([32] a [35] del 303 de 2026).',
       'El pago, en cambio, solo pasa por ella si optaste por ingresarlo así: entonces va en la casilla [77] del mes en que recibes la liquidación.'),
    _q('¿En qué mes declaro cada factura que emito?',
       [('liva-75', 'Ley 37/1992 del IVA, art. 75'), ('liva-99', 'Ley 37/1992 del IVA, art. 99'), ('boe2012n14696-11', 'Reglamento de facturación, art. 11')],
       'En el mes en que se devenga su IVA, que no siempre es el de su fecha. A un cliente empresario le puedes facturar hasta el día 15 del mes '
       'siguiente, y esa factura sigue siendo del mes de la operación: una entrega del 28 de enero facturada el 10 de febrero va en enero.',
       'En el SII es el «periodo» de la factura, y su fecha de operación dice el día.'))

_IVA_DEVENGADO = _t(
    'iva-devengado', 'Las casillas del IVA devengado', 'Qué va en cada una, la inversión del sujeto pasivo y los tipos', ['iva', 'vista'],
    _q('¿Cómo se ordena el IVA devengado en el 303 y en el 322?',
       [('aeat-instrucciones-02-12-2t-4t-2026-303', 'AEAT: instrucciones del modelo 303, 2026'),
        ('aeat-instrucciones-322', 'AEAT: instrucciones del modelo 322'), ('aeat-iva-devengado', 'AEAT: ayuda del Pre303 de 2026, IVA devengado')],
       'Primero, tus ventas con IVA, por tipos: en el 303 de 2026, el 0 % en [150] a [152], el 4 % en [01] a [03], el 10 % en [04] a [06] y el 21 %'
       ' en [07] a [09]; en el 322, en [12] a [20], [150] a [155] y [165] a [167], con el tipo escrito en cada fila.',
       'Después, el IVA que te autoliquidas: compras a la UE en [10][11] (322: [21][22]) y otras con inversión del sujeto pasivo en [12][13] (322: '
       '[23][24]). Las rectificaciones van aparte y con su signo, sin separar por tipos: [14][15] (322: [25][26]).',
       'Al final, el recargo de equivalencia que repercutes, también por tipos, y sus rectificaciones en [25][26] (322: [36][37]). La suma es el '
       'total devengado: [27] en el 303 y [38] en el 322.'),
    _q('¿Cuándo me toca a mí liquidar el IVA de una compra (inversión del sujeto pasivo)?',
       [('liva-84', 'Ley 37/1992 del IVA, art. 84'), ('liva-92', 'Ley 37/1992 del IVA, art. 92'),
        ('aeat-instrucciones-02-12-2t-4t-2026-303', 'AEAT: instrucciones del modelo 303, 2026'),
        ('aeat-iva-deducible', 'AEAT: ayuda del Pre303 de 2026, IVA deducible')],
       'Cuando la ley hace sujeto pasivo a quien compra: el proveedor factura sin IVA y tú calculas la cuota.',
       'Pasa, sobre todo, con proveedores no establecidos en España, con las obras de urbanización, construcción o rehabilitación que un '
       'contratista hace al promotor (y un subcontratista al contratista), con chatarra y otros desechos, con inmuebles vendidos con renuncia a la '
       'exención y con móviles, consolas, portátiles y tabletas comprados por un revendedor o por más de 10.000 € en una factura.',
       'La cuota va dos veces en el mismo periodo: en lo devengado ([12][13] del 303 de 2026, [23][24] del 322) y en lo deducible, con las compras '
       'en España. Si puedes deducirlo todo, el resultado no cambia. Las compras a otros países de la UE funcionan igual, con sus propias casillas.'),
    _q('¿Qué tipos de IVA hay?',
       [('liva-90', 'Ley 37/1992 del IVA, art. 90'), ('liva-91', 'Ley 37/1992 del IVA, art. 91'), ('liva-161', 'Ley 37/1992 del IVA, art. 161'),
        ('aeat-tipos-impositivos', 'AEAT: Manual práctico IVA 2026, tipos impositivos de 2026'), ('boe2026n20265', 'Real Decreto-ley 25/2026, arts. 18 y 19')],
       'El general es el 21 %; los reducidos, el 10 % y el 4 %, y hay un 0 % para casos contados, como los donativos de bienes a entidades sin '
       'fines lucrativos. Los recargos de equivalencia son el 5,2 %, el 1,4 %, el 0,5 % y, para el tabaco, el 1,75 %. Se aplica siempre el tipo '
       'vigente el día del devengo.',
       'En 2026 hubo rebajas temporales en la electricidad, el gas y los carburantes y, desde el 1 de diciembre, cambios en algunos alquileres y '
       'obras de viviendas: si te afectan, míralos en la norma. Para 2027 no había publicado ningún otro cambio a finales de diciembre de 2026.'))

_IVA_DEDUCIBLE = _t(
    'iva-deducible', 'Las casillas del IVA deducible', 'Qué va en cada una, y la información adicional', ['iva', 'vista'],
    _q('¿Cómo se ordena el IVA deducible?',
       [('aeat-iva-deducible', 'AEAT: ayuda del Pre303 de 2026, IVA deducible'),
        ('aeat-instrucciones-02-12-2t-4t-2026-303', 'AEAT: instrucciones del modelo 303, 2026'),
        ('aeat-instrucciones-322', 'AEAT: instrucciones del modelo 322')],
       'Por origen, y separando los bienes de inversión. En el 303 de 2026: compras y gastos en España en [28][29] y, si son bienes de inversión, '
       'en [30][31]; importaciones en [32][33] y [34][35]; compras a la UE en [36][37] y [38][39]. En el 322 es el bloque [45] a [56], en el mismo '
       'orden.',
       'Siempre va la cuota que puedes deducir, ya con la prorrata si la tienes. Después vienen las rectificaciones ([40][41]; 322: [57][58]), las '
       'compensaciones agrarias ([42]; [59]), la regularización de bienes de inversión ([43]; [60]) y la de la prorrata ([44]; [61]), y el total a '
       'deducir ([45]; [62]).'),
    _q('¿Qué va en la información adicional?',
       [('aeat-instrucciones-02-12-2t-4t-2026-303', 'AEAT: instrucciones del modelo 303, 2026'),
        ('aeat-instrucciones-322', 'AEAT: instrucciones del modelo 322'),
        ('aeat-informacion-adicional', 'AEAT: ayuda del Pre303 de 2026, información adicional')],
       'Operaciones que no llevan IVA pero hay que contar, y que no cambian el resultado.',
       'En el 303 de 2026: [59], ventas exentas de bienes y servicios a empresas de otros países de la UE; [60], exportaciones y operaciones '
       'asimiladas; [120], operaciones no sujetas aquí por reglas de localización, y [122], tus ventas con inversión del sujeto pasivo. En el 322 '
       'son [71], [72], [120] y [122].',
       'Los servicios a empresas de la UE van con las entregas intracomunitarias, no en la [120].'))

_IVA_DEDUCIR = _t(
    'iva-deducir', 'Cuándo se puede deducir', 'Qué hace falta, hasta cuándo y lo que no se deduce', ['iva', 'vista'],
    _q('¿Qué hace falta para deducir el IVA de una factura?',
       [('liva-92', 'Ley 37/1992 del IVA, art. 92'), ('liva-94', 'Ley 37/1992 del IVA, art. 94'), ('liva-97', 'Ley 37/1992 del IVA, art. 97'),
        ('liva-98', 'Ley 37/1992 del IVA, art. 98')],
       'Tres cosas. Que la compra sirva para tu actividad y para operaciones que dan derecho a deducir. Tener el justificante: la factura original '
       'o, en una importación, el documento de la Aduana; nunca se deduce más cuota que la que venga separada en él. Y que el IVA ya se haya '
       'devengado.',
       'En las compras en las que el IVA lo liquidas tú, además tiene que estar declarado en lo devengado.'),
    _q('¿En qué mes la deduzco y hasta cuándo?',
       [('liva-98', 'Ley 37/1992 del IVA, art. 98'), ('liva-99', 'Ley 37/1992 del IVA, art. 99'), ('liva-100', 'Ley 37/1992 del IVA, art. 100'),
        ('aeat-cuando-se-puede-deducir', 'AEAT: Manual práctico IVA 2026, cuándo se puede deducir')],
       'Desde el mes en que recibes la factura; si el devengo es posterior, desde el devengo. Puedes hacerlo en la autoliquidación de ese mes o en '
       'cualquiera de las siguientes, mientras no pasen cuatro años desde que nació el derecho, que es el día del devengo. Pasado ese plazo, el '
       'derecho caduca. Nunca antes de tener la factura ni antes del devengo.'),
    _q('¿Y si la factura llega tarde o se me pasó registrarla?',
       [('liva-99', 'Ley 37/1992 del IVA, art. 99'), ('aeat-cuando-se-puede-deducir', 'AEAT: Manual práctico IVA 2026, cuándo se puede deducir'),
        ('aeat-se-efectua-deduccion', 'AEAT: Manual práctico IVA 2026, cómo se efectúa la deducción')],
       'No la pierdes: la deduces en el mes en que la recibes o la registras, o en uno posterior, dentro de los cuatro años desde el devengo. Una '
       'factura de un servicio de hace tres años que aparece ahora se puede deducir en la siguiente autoliquidación; una de hace cinco, ya no. No '
       'hace falta corregir el mes al que correspondía.',
       'Ojo con una cosa: si Hacienda te comprueba, en ese periodo solo admite las cuotas que ya estaban anotadas en el libro de facturas '
       'recibidas; las demás, cuando las anotes.'),
    _q('¿Qué IVA no se puede deducir?', [('liva-95', 'Ley 37/1992 del IVA, art. 95'), ('liva-96', 'Ley 37/1992 del IVA, art. 96')],
       'El de lo que no se usa en la actividad, y el de una lista cerrada: joyas, alimentos, bebidas y tabaco, espectáculos y regalos o atenciones '
       'a clientes, empleados o terceros. Esa lista no cuenta para quien comercia con esas cosas: un restaurante deduce el IVA de la comida que '
       'compra, y una joyería, el de las joyas.',
       'Los viajes, hoteles y restaurantes solo se deducen si el gasto es deducible en el Impuesto sobre Sociedades.',
       'De un turismo se presume afecto el 50 %, salvo usos como el transporte de mercancías o de viajeros, los comerciales o la vigilancia, que '
       'van al 100 %; su combustible, reparaciones, aparcamiento y peajes siguen el mismo porcentaje. Las muestras gratuitas y los objetos '
       'publicitarios de poco valor no cuentan como atenciones.'))

_IVA_PRORRATA = _t(
    'iva-prorrata', 'Prorrata y bienes de inversión', 'Qué son, cómo se calculan y qué se regulariza a fin de año', ['iva', 'vista'],
    _q('¿Qué es la prorrata y cuándo se aplica?',
       [('liva-102', 'Ley 37/1992 del IVA, art. 102'), ('liva-103', 'Ley 37/1992 del IVA, art. 103'), ('liva-106', 'Ley 37/1992 del IVA, art. 106'),
        ('riva-28', 'Reglamento del IVA, art. 28'), ('aeat-prorrata-general', 'AEAT: Manual práctico IVA 2026, prorrata general')],
       'Se aplica cuando haces a la vez operaciones que dan derecho a deducir y otras que no, como el alquiler de viviendas, que está exento. Con '
       'la prorrata general deduces de todo tu IVA soportado un porcentaje: operaciones con derecho entre el total.',
       'Con la especial deduces entero lo que va solo a operaciones con derecho, nada de lo que va solo a las otras y el porcentaje de lo común. La'
       ' especial se elige en la última autoliquidación del año, y es obligatoria si con la general deducirías un 10 % o más de lo que saldría con '
       'ella.'),
    _q('¿Cómo se calcula el porcentaje y qué pasa en diciembre?',
       [('liva-104', 'Ley 37/1992 del IVA, art. 104'), ('liva-105', 'Ley 37/1992 del IVA, art. 105'),
        ('aeat-instrucciones-02-12-2t-4t-2026-303', 'AEAT: instrucciones del modelo 303, 2026'),
        ('aeat-instrucciones-322', 'AEAT: instrucciones del modelo 322')],
       'El porcentaje es el importe de las operaciones con derecho a deducir dividido entre el de todas, por 100 y redondeado siempre hacia arriba:'
       ' un 55,5 % es un 56 %. No cuentan, entre otras, las ventas de bienes de inversión ni las operaciones inmobiliarias o financieras que no son'
       ' tu actividad habitual.',
       'Durante el año aplicas, como provisional, el porcentaje definitivo del año anterior. En la última autoliquidación calculas el definitivo '
       'con las operaciones del año y regularizas lo deducido de más o de menos, en la casilla [44] del 303 de 2026 o en la [61] del 322.'),
    _q('¿Qué es un bien de inversión para el IVA?',
       [('liva-108', 'Ley 37/1992 del IVA, art. 108'), ('aeat-concepto-bienes-inversion', 'AEAT: Manual práctico IVA 2026, concepto de bienes de inversión')],
       'Un bien que vas a usar más de un año como instrumento de trabajo o medio de explotación y que cuesta 3.005,06 € o más. No lo son las piezas'
       ' de recambio, las reparaciones, los envases ni la ropa de trabajo. Su IVA va en casillas propias y, si aplicas la prorrata, queda sujeto a '
       'regularización en los años siguientes.'),
    _q('¿Cuándo hay que regularizar un bien de inversión?',
       [('liva-107', 'Ley 37/1992 del IVA, art. 107'), ('liva-109', 'Ley 37/1992 del IVA, art. 109'), ('liva-110', 'Ley 37/1992 del IVA, art. 110'),
        ('aeat-procedimiento-regularizacion', 'AEAT: Manual práctico IVA 2026, regularización de bienes de inversión')],
       'Durante los cuatro años siguientes al de la compra (nueve si es un terreno o un edificio), cada año en que tu porcentaje definitivo de '
       'deducción se aleje más de diez puntos del que aplicaste al comprarlo.',
       'Calculas lo que habrías deducido con el porcentaje del año, lo restas de lo que dedujiste y divides la diferencia entre cinco (o entre '
       'diez): eso es lo que ingresas o deduces de más. Una máquina con 10.000 € de IVA, deducida al 40 %, en un año con el 60 %, da (6.000 − '
       '4.000) / 5 = 400 € más de deducción.',
       'Se hace en la última autoliquidación del año, en la casilla [43] del 303 de 2026 o en la [60] del 322. Si vendes el bien antes de acabar '
       'ese plazo, se regulariza de una vez lo que queda, aunque nunca hayas aplicado la prorrata.',
       'Si la venta va sin IVA (un edificio usado que se vende exento, por ejemplo), ingresas la parte del IVA deducido de los años que faltan; si '
       'va con IVA, recuperas la parte que no dedujiste, con el tope del IVA de la venta. La exportación y la venta a otro país de la UE cuentan '
       'como ventas con IVA.'))

_IVA_RECTIFICAR = _t(
    'iva-rectificar', 'Facturas rectificativas e impagados', 'En qué casilla van y cómo se recupera el IVA de quien no paga', ['iva', 'vista'],
    _q('He emitido una factura rectificativa: ¿en qué mes y en qué casilla va?',
       [('liva-89', 'Ley 37/1992 del IVA, art. 89'), ('boe2012n14696-15', 'Reglamento de facturación, art. 15'),
        ('aeat-instrucciones-02-12-2t-4t-2026-303', 'AEAT: instrucciones del modelo 303, 2026')],
       'Depende de por qué rectificas.',
       'Si es por una devolución, un descuento, un cambio de precio, un impago o un error fundado de derecho (interpretaste la norma de una forma '
       'razonable que resultó no ser la buena), va en el mes en que haces la rectificativa, en modificación de bases y cuotas ([14][15] del 303 de '
       '2026; [25][26] del 322), con su signo.',
       'Si sube el IVA por otro motivo, como un error de cálculo, hay que corregir la autoliquidación del mes de la factura original, con recargo e'
       ' intereses.',
       'Si lo baja, puedes pedir a Hacienda que rectifique aquella autoliquidación o descontarlo en la de ahora o en las de los doce meses '
       'siguientes, devolviendo al cliente lo cobrado de más.',
       'Tienes cuatro años desde el devengo o, si rectificas por una devolución, un descuento, un cambio de precio o un impago, desde que eso '
       'ocurrió, y la rectificativa se hace en cuanto conoces el motivo. A un cliente particular no se le puede subir el IVA después, salvo por una'
       ' de esas causas o por una subida legal de tipos.'),
    _q('Me llega una rectificativa de un proveedor: ¿qué hago?',
       [('liva-114', 'Ley 37/1992 del IVA, art. 114'), ('aeat-rectificacion-deducciones', 'AEAT: Manual práctico IVA 2026, rectificación de deducciones'),
        ('aeat-iva-deducible', 'AEAT: ayuda del Pre303 de 2026, IVA deducible')],
       'Si te deja deducir más, puedes hacerlo en el mes en que la recibes o después, dentro de los cuatro años desde el devengo o, si viene de un '
       'cambio de precio o de otra modificación de la base, desde que se produjo; si no viene de una de esas causas, solo durante un año desde su '
       'fecha. Si te quita deducción, es obligatorio.',
       'Cuando viene de una devolución, un descuento, un impago o un error fundado de derecho (una interpretación razonable de la norma que resultó'
       ' no ser la buena), la restas en el mes en que la recibes, en rectificación de deducciones ([40][41] del 303 de 2026; [57][58] del 322), en '
       'negativo.',
       'Por cualquier otra causa hay que corregir la autoliquidación del mes en que dedujiste, con recargo e intereses.'),
    _q('Un cliente no me paga: ¿puedo recuperar el IVA?',
       [('liva-80', 'Ley 37/1992 del IVA, art. 80'), ('riva-24', 'Reglamento del IVA, art. 24'),
        ('aeat-modificacion-base-imponible', 'AEAT: Manual práctico IVA 2026, modificación de la base imponible')],
       'Sí, rebajando la base con una factura rectificativa, si se cumple todo esto: ha pasado un año desde el devengo (o seis meses, si lo '
       'prefieres y no facturas más de 6.010.121,04 € al año); el impago consta en tus libros; el cliente es empresario o la base pasa de 50 €, y '
       'le has reclamado el cobro en el juzgado, por notario o por otro medio que lo acredite.',
       'La rectificativa se hace en los seis meses siguientes a ese año (o a esos seis meses), y en un mes se comunica a la AEAT por su sede '
       'electrónica, con la factura y la prueba de la reclamación. No vale para créditos con garantía real, avalados o asegurados, ni entre '
       'empresas vinculadas.',
       'Si después cobras, no hay que volver a subir la base, salvo que el cliente sea un particular, desistas de la reclamación o llegues a un '
       'acuerdo de cobro.'),
    _q('¿Y si el cliente entra en concurso?',
       [('liva-80', 'Ley 37/1992 del IVA, art. 80'), ('riva-24', 'Reglamento del IVA, art. 24'),
        ('aeat-modificacion-base-imponible', 'AEAT: Manual práctico IVA 2026, modificación de la base imponible')],
       'Si la operación es anterior al auto que declara el concurso y no te la ha pagado, puedes rebajar la base sin esperar al año. El plazo es '
       'corto: tres meses desde que el auto se publica en el BOE (el mes que hay para comunicar los créditos y dos más). Con un auto publicado el '
       '10 de marzo, hasta el 10 de junio.',
       'Hay que mandar la rectificativa al cliente y una copia a la administración concursal, y comunicarlo a la AEAT en un mes. Tras el auto ya no'
       ' vale la vía del impago para esas facturas.'),
    _q('Me llega una rectificativa porque no pagué una factura: ¿qué tengo que hacer?',
       [('riva-24', 'Reglamento del IVA, art. 24'), ('liva-80', 'Ley 37/1992 del IVA, art. 80'), ('liva-114', 'Ley 37/1992 del IVA, art. 114'),
        ('aeat-instrucciones-02-12-2t-4t-2026-303', 'AEAT: instrucciones del modelo 303, 2026')],
       'Dos cosas, en el plazo de la autoliquidación del mes en que la recibes. Comunicar a la AEAT, por su sede electrónica, que la has recibido y'
       ' cuánto IVA rectifica. Y restar ese IVA de tus deducciones en esa autoliquidación: pasas a debérselo a Hacienda en lugar de al proveedor.',
       'Si no pudiste deducirlo entero, por la prorrata, la parte no deducida también se la debes, y va en la casilla [76]. Si estás en concurso, '
       'la corrección se hace en las autoliquidaciones de los meses en que dedujiste, sin recargo ni intereses.'))

GRUPOS = [
    {'grupo': 'Las declaraciones de IVA', 'parte': 'iva', 'temas': [_IVA_CUANDO, _IVA_GRUPO, _IVA_PAGAR, _IVA_CORREGIR, _IVA_ANUAL, _IVA_SANCIONES, _IVA_PRESENTAR]},
    {'grupo': 'Cómo se calcula el IVA', 'parte': 'iva', 'temas': [_IVA_DEVENGO, _IVA_DEVENGADO, _IVA_DEDUCIBLE, _IVA_DEDUCIR, _IVA_PRORRATA, _IVA_RECTIFICAR]}]
