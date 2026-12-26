<div align="center">

<img src="docs/icono.png" alt="" width="96">

# Control SII

**Descarga de Hacienda los libros del SII de tus sociedades y los cuadra con tu contabilidad.**

Todo se trabaja en tu ordenador: **ni tus facturas ni tus certificados salen de él**.

[![Tests](https://github.com/alvarovillasclaras/control-sii/actions/workflows/tests.yml/badge.svg)](https://github.com/alvarovillasclaras/control-sii/actions/workflows/tests.yml)
[![Versión](https://img.shields.io/github/v/release/alvarovillasclaras/control-sii?label=versi%C3%B3n&color=1f4e79)](https://github.com/alvarovillasclaras/control-sii/releases/latest)
[![Windows 10 y 11](https://img.shields.io/badge/Windows-10%20%C2%B7%2011-1f4e79)](#qué-necesitas)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-1f4e79)](LICENSE)

[Instalación](#instalación-2-minutos) · [Uso](#uso) · [Tus datos](#tus-datos-no-salen-de-tu-ordenador) · [Preguntas frecuentes](#preguntas-frecuentes) · [Para técnicos](#para-técnicos)

<img src="docs/capturas/inicio.png" alt="Inicio de Control SII: la última descarga, las sociedades al día, el resultado del IVA y los envíos en plazo; lo que hay que revisar, el IVA de cada mes y una fila por sociedad con sus doce meses" width="100%">

<sub>Las capturas son de la aplicación real con un grupo de sociedades inventado.</sub>

</div>

<div align="justify">

## Qué hace

Control SII **descarga automáticamente de Hacienda los libros del SII de tus sociedades**, para que tengas siempre a mano lo que la AEAT tiene registrado de cada una:

- las facturas **emitidas** y **recibidas** que habéis enviado al SII;
- las facturas que **tus proveedores han declarado** a nombre de tus sociedades.

Lo deja todo en Excel, por sociedad y consolidado, y lo actualiza solo, cada semana, cada día o cada mes.

Y si le das **el libro de IVA de tu programa contable** (cualquiera: basta un Excel o CSV exportado), lo compara con el SII y te dice qué facturas **no se han enviado**, cuáles se enviaron **con otro importe** y qué facturas de proveedores **no tienes contabilizadas**.

Con ese mismo libro calcula el **IVA del mes** de cada sociedad, casilla a casilla (el 303, o el 322 y el 353 si tienes un grupo de IVA), comprueba que cuadra con el SII y prepara los ficheros para que los importes en la web de la AEAT. Está en beta.

También prepara el **modelo 349**, el de las ventas y las compras con otros países de la UE, que las sociedades del SII siguen presentando: cada operador con su clave, comparado con lo que presentaste. Está en beta.

Cuando un cliente o un proveedor te pide confirmar los importes del **modelo 347**, compara los suyos con los del SII, te dice qué facturas explican la diferencia y te deja escrita la respuesta.

Si algo llegó tarde al SII, te dice **cuánto te podrían sancionar**: el importe de cada sociedad y trimestre, de qué facturas sale, qué puedes alegar y qué hacer si te llega una sanción.

En la ventana tienes además **estadísticas según el SII**: el IVA de cada mes y sociedad para cuadrar el 303 o el 322, los plazos de envío, tus principales clientes y proveedores, y qué parte de las facturas ha contrastado ya la otra parte. Y en la ayuda, **las dudas más habituales sobre el SII**, resumidas de las preguntas frecuentes de la AEAT.

> Solo consulta: no presenta, no envía y no modifica nada en Hacienda.

Todo esto es posible gracias a los servicios que la **Agencia Tributaria (AEAT)** pone a disposición de los contribuyentes en su sede electrónica para el [Suministro Inmediato de Información (SII)](https://sede.agenciatributaria.gob.es/Sede/iva/suministro-inmediato-informacion.html): la exportación de los libros registro y el servicio web de consulta de las facturas que los proveedores han declarado. Control SII solo los usa para consultar, con el certificado de cada sociedad. No es una herramienta oficial de la AEAT ni está respaldada por ella.

## Tus datos no salen de tu ordenador

> **Todo se trabaja en local.** Tus facturas, tus libros de IVA, los Excel y tus certificados se quedan en tu ordenador. Control SII no tiene servidor, ni cuentas, ni nube: no envía tus datos a nadie, tampoco a quien lo ha hecho.

- **Facturas y libros de IVA**: las facturas bajan de Hacienda directamente a tu carpeta, y ahí mismo se comparan con tu libro de IVA. No se suben a ningún sitio.
- **Certificados**: Windows los usa para identificarte ante la AEAT, igual que cuando entras en su sede electrónica con el navegador. Control SII nunca lee, copia ni guarda la clave privada.
- **Con quién se conecta**: con la AEAT, para pedir tus propios libros, y con GitHub, para ver si hay una versión nueva. Al instalar o actualizar baja también el propio programa y lo que necesita para funcionar (Python y sus librerías). Nunca manda tus facturas ni tus certificados.
- **Si trabajas en equipo**: los datos van a la carpeta compartida que elijas (por ejemplo, la de SharePoint o Teams de tu empresa), y a ningún otro sitio.
- **El índice de las facturas**: para que las pantallas respondan al momento aunque tengas cientos de miles de facturas, Control SII guarda una copia para consultar (un índice SQLite) en la carpeta local de tu usuario, nunca en OneDrive ni en la carpeta compartida. Tampoco sale del ordenador, y se puede borrar sin perder nada: se rehace solo.
- **Las respuestas del 347**: Control SII las escribe y las abre en tu correo. Solo salen si tú las envías.
- **Si algo falla**: «Enviar un problema» prepara un informe con los datos tapados y lo abre en tu correo. Solo sale si tú lo envías.

## En qué se diferencia

Casi todo el software libre sobre el SII sirve para **enviar** facturas a la AEAT: son módulos de un ERP concreto (como los de [Odoo](https://github.com/OCA/l10n-spain) o Tryton) o librerías para programadores en Python, PHP, .NET o Node. Control SII hace el camino contrario: **consulta lo que Hacienda tiene registrado y lo compara con tu contabilidad**.

| | Módulos de ERP y librerías SII | Control SII |
|:---|:---|:---|
| **Para qué** | Enviar facturas al SII | Consultar el SII y cuadrarlo con la contabilidad |
| **Programa contable** | Solo el ERP del módulo | Cualquiera: basta un Excel o CSV del libro de IVA |
| **Quién lo usa** | Un programador lo integra | El departamento fiscal lo instala con una línea, sin permisos de administrador |
| **Facturas que tus proveedores han declarado** | Rara vez | Las descarga y avisa de las que no tienes contabilizadas |
| **Varias sociedades** | Las del ERP, cada una con su configuración | Todas a la vez, con consolidado y cruce intragrupo |
| **Riesgo al probarlo** | Puede presentar o modificar registros | Ninguno: solo consulta |

Hay también servicios de pago que cotejan con la AEAT, normalmente como parte de una plataforma de envío al SII en la nube. Control SII es gratuito, se ejecuta en tu ordenador ([los datos y los certificados no salen de él](#tus-datos-no-salen-de-tu-ordenador)) y no envía nada, así que complementa al programa con el que ya presentas.

## Instalación (2 minutos)

1. Abre **PowerShell**: pulsa la tecla Windows, escribe `PowerShell` y pulsa Intro.
2. Copia esta línea, pégala en la ventana azul (clic derecho) y pulsa Intro:

```powershell
irm https://github.com/alvarovillasclaras/control-sii/releases/latest/download/instalar.ps1 | iex
```

3. Responde a las preguntas. El instalador:
   - instala lo que haga falta (te pregunta antes de instalar nada y **no necesita permisos de administrador**);
   - te deja un acceso directo **Control SII** en el escritorio;
   - te pregunta en qué **carpeta** guardar las descargas;
   - busca los **certificados** de tus sociedades instalados en el ordenador y te deja elegir cuáles descargar;
   - te pregunta **cada cuánto** quieres que se descargue solo.

> ¿Prefieres no pegar comandos? Descarga el ZIP de la [última versión](https://github.com/alvarovillasclaras/control-sii/releases/latest), descomprímelo y haz doble clic en `instalar.bat`.

## Qué necesitas

- Un ordenador con **Windows 10 u 11**.
- El **certificado electrónico de representante** de cada sociedad, instalado en ese ordenador. Para instalarlo, haz doble clic en el fichero `.pfx` o `.p12` y sigue el asistente de Windows.

## Uso

Haz doble clic en **Control SII**, en el escritorio. Se abre una ventana normal de Windows, con el menú a la izquierda:

| Pantalla | Qué hace |
|:---|:---|
| **Inicio** | lo que hay que revisar, de lo más grave a lo menos, incluidas las facturas que acaban de llegar tarde al SII; las cifras clave (última descarga, sociedades al día, IVA del último mes cerrado, envíos en plazo); el IVA de cada mes, y cada sociedad con sus 12 últimos meses, sus facturas, su IVA y su certificado. Cada línea y cada mes llevan a sus facturas |
| **Descargar de Hacienda** | descarga lo pendiente de todas las sociedades o solo de las que elijas, con una barra que avanza mes a mes y el tiempo que lleva; ves cada sociedad pasar de «Descargando» a «Correcta», «Con avisos» o «Fuera del SII», con sus facturas |
| **Comparar con mi contabilidad** | el resultado de la última comparación (barra por tipo, filtros y lista de facturas para revisar). Las que ya has visto se marcan como revisadas y dejan de contar. Desde ahí se vuelve a comparar |
| **Cruce intragrupo** | lo que cada sociedad emitió a otra del grupo frente a lo que la otra tiene recibido |
| **Datos descargados** | las facturas del SII con filtros y buscador, con su estado en la AEAT y su cuadre (si el cliente o el proveedor la ha declarado igual); «Exportar a Excel» saca lo filtrado con su hoja de procedencia (auditorías, inspecciones) |
| **Estadísticas** | el IVA de cada mes según el SII, los plazos de envío, los principales clientes y proveedores y el cuadre con ellos |
| **Sanciones** | lo que puede costar lo que llegó tarde al SII, sociedad a sociedad y trimestre a trimestre, con sus facturas y lo que se puede alegar; cómo funcionan las sanciones y qué hacer si llega una |
| **Sociedades y certificados** | el certificado de cada sociedad, cómo fue su última descarga y hasta qué mes está cerrada |
| **IVA del mes** (beta) | el 303 de cada sociedad con tu libro de IVA, o su 322 y el 353 si tienes un grupo: cada casilla con sus facturas y lo que no cuadra con el SII; los ficheros de los tres modelos para la web de la AEAT, y la comprobación de que se presentó lo calculado |
| **Equivalencias** (beta) | cómo llama tu programa contable a cada cosa y qué es para Control SII: columnas, documentos, sociedades y a qué casillas va cada código de IVA |
| **El 349** (beta) | las ventas y las compras con otros países de la UE, de cada sociedad y trimestre: cada operador con su NIF, su clave y sus facturas; el fichero para la web de la AEAT, y si es lo que se presentó |
| **El 347** (beta) | qué clientes y proveedores declararía cada sociedad si tuviera que presentarlo, y por qué los demás no; y las respuestas a quien te pide confirmar importes: si coinciden con el SII, qué facturas explican la diferencia y el texto ya escrito |
| **Configuración** | cómo está configurado, de un vistazo: si este ordenador descarga o consulta, la carpeta, desde cuándo, las sociedades y la descarga automática. Cada apartado se cambia y se guarda por separado; la primera vez se hace paso a paso |
| **Actualizar** | la versión que tienes, qué trajo y si hay una nueva, que se instala desde ahí |
| **Ayuda** | cómo funciona cada pantalla, con las carpetas de tu ordenador, y qué dicen las normas del SII, del IVA, del 349 y del 347: plazos, casillas, claves, correcciones, sanciones… Con buscador y el enlace a la fuente oficial de cada respuesta |

Las opciones que hacen preguntas (por ejemplo, qué columna del libro de IVA es cada dato) las hacen dentro de la ventana, con su respuesta propuesta ya puesta. Esc cancela.

Al abrirse, mira si hay una versión nueva. Si la hay, la ofrece arriba y, al actualizar, una ventanita enseña el progreso y Control SII se vuelve a abrir solo con la versión nueva. Si la dejas para más tarde, la tienes en **Actualizar**, donde también puedes comprobarlo cuando quieras.

¿Prefieres el teclado? `control-sii` en PowerShell abre la pantalla de consola de siempre (también en el menú Inicio, «Control SII (consola)»), y `control-sii --clasico` el menú de texto.

### Descargar de Hacienda

<p align="center"><img src="docs/capturas/descargar.png" alt="Descarga en marcha: cuatro sociedades terminadas y la quinta bajando las recibidas del último mes cerrado; la barra va por la mitad, el reloj dice cuánto lleva y el título de la ventana, «Descargando 5 de 8»" width="100%"></p>

- **La primera vez**, todos los meses desde la fecha que elijas (por defecto, julio de 2017, cuando empezó el SII). Puede tardar un rato.
- **Después, solo lo que falta**: el mes en curso, los meses que aún no estaban cerrados y el último mes cerrado, por si hubo cambios. Un mes se da por cerrado a partir del día 16 del mes siguiente.
- **Una vez al mes, una revisión más profunda**: se vuelven a bajar los últimos 12 meses cerrados, para detectar correcciones tardías.
- **Facturas de proveedores**: siempre los últimos 12 meses.
- **Todas o solo algunas**: por defecto, todas las sociedades; con «Elegir» marcas las que quieras (por ejemplo, la que va atrasada). Descargar solo algunas no cuenta como la revisión profunda del mes: esa se hace en la siguiente descarga de todas.

Mientras descarga ves por qué sociedad, qué libro y qué mes va, una barra que avanza con cada mes que llega de Hacienda y cuánto tiempo lleva. Puedes moverte por el programa: en el menú, «Descargar de Hacienda» lleva un punto y por qué sociedad va, y el título de la ventana también lo dice, así que se ve en la barra de tareas aunque la tengas minimizada. Al final, mientras junta todas las sociedades en el consolidado (sus CSV y el Excel), la barra va y viene: está trabajando aunque no pueda medir cuánto le falta.

Si programaste la descarga automática, no tienes que hacer nada: el ordenador tiene que estar encendido y con tu sesión iniciada. Si estaba apagado a esa hora, la descarga se hace al encenderlo.

Al terminar, Windows te muestra un aviso con el resumen: cuántas facturas se han descargado, si alguna sociedad se ha quedado sin certificado y, si comparas con tu contabilidad, las facturas fuera de plazo o con importe distinto. Pulsándolo se abre el informe. En «Descarga automática» puedes elegir que avise siempre, solo si hay algo que revisar, o nunca.

### Comparar con tu contabilidad

<p align="center"><img src="docs/capturas/comparar.png" alt="Resultado de una comparación: 24 facturas para revisar de 3270 comparadas, 2 excluidas del SII y 3 ya revisadas, con una barra por tipo y la lista con el detalle de cada una: en las de otro importe, lo del SII, lo del libro y la diferencia; en la segunda, la casilla de revisada y su nota" width="100%"></p>

1. Exporta de tu programa contable el **libro registro de facturas emitidas** y el de **recibidas**, en Excel (`.xlsx` o `.xls`) o CSV, tal cual salen: da igual que haya títulos encima, que los importes lleven `€` o que vaya un fichero por mes. Puede ser un fichero para cada libro o uno con los dos, siempre que tenga una columna que diga si cada factura es venta o compra (si usa sus propios nombres, como «Nota de crédito», mira en el SII en qué libro están esas facturas y te lo enseña para que lo confirmes).
2. Déjalos en `2. Libros contables`, dentro de la carpeta de la sociedad. Si el fichero es de todo el grupo y tiene una columna con la sociedad (NIF o nombre), déjalo directamente en `2. Libros contables`: cada sociedad se queda con sus filas. Reconoce cada una aunque el nombre no sea idéntico («C.E. del Norte, S.L.U.» = «Compañía Energética del Norte, S.L.») o sea otro, porque busca sus facturas en el SII. La primera vez te enseña la relación para que la confirmes.
3. En el menú, elige **Comparar con mi contabilidad**.

La primera vez que ve un formato, te enseña qué columna ha encontrado para cada dato (nº de factura, fecha, NIF, base, cuota…) y te deja corregirla. Lo recuerda: la próxima vez ya no pregunta, y la descarga automática hace también la comparación. Si más adelante el SII desmiente algo de lo guardado, o casi nada cuadra, te propone corregirlo. Lo que ha entendido de cada programa se ve y se cambia cuando quieras en [Equivalencias](#equivalencias).

El informe (`3. Informes\Cruce SII-contabilidad <fecha>.xlsx`) separa:

| Resultado | Qué significa |
|:---|:---|
| **Correctas** | está en el SII con los mismos importes (0,02 € de margen) |
| **Importe distinto** | está en el SII, pero no coincide la cuota o el total |
| **Pendientes (en plazo)** | no está en el SII, pero aún no han pasado 4 días hábiles (8 si las facturas de ese cliente las expide un tercero o el propio cliente) |
| **Fuera de plazo** | no está en el SII y ya ha pasado ese plazo |
| **Solo en el SII** | está en el SII, pero no en el libro contable de esos meses |
| **Proveedores que no tenemos** | un proveedor la ha declarado a tu nombre y no está ni en el SII ni en tu libro (las de un mes posterior a tu libro se dicen aparte: no se puede saber hasta que lo actualices) |
| **Excluidas del SII** | no está en el SII porque tu contabilidad la marca para no enviarla: no cuenta como fuera de plazo |

**Las que no se envían al SII.** Si tu programa marca las facturas que no van al SII, como hace NetSuite con «Excluir de la exportación», añade esa columna al libro que exportas. Se reconoce sola, sin volver a preguntarte por el formato, y las marcadas dejan de salir fuera de plazo. Si la columna se llama de otra forma, dices cuál es en [Equivalencias](#equivalencias).

**Las que ya has revisado.** Si una factura está bien así, o ya sabes lo que le pasa (la que se anula con su abono, un redondeo, la de un proveedor que no es tuya), marca su casilla en la lista, con una nota si quieres. Deja de contar en esa pantalla, en el Inicio y en el aviso de Windows, y sigue en el filtro «Revisadas», donde se le quita la marca, y en el informe, con el día y la nota. Para marcar varias, elige un tipo o busca, y márcalas todas de una vez. Si cambia lo que le pasa o alguno de sus importes, vuelve a salir.

Si tu programa da las compras en negativo, o la base con el signo contrario al del total, lo detecta y le cambia el signo. Si el libro no trae fecha de expedición, usa la fecha contable. Para no dar falsas diferencias, detecta las retenciones de IRPF (el total del libro sin la retención, aunque solo se aplique a una parte de la base), el IVA autoliquidado (compras intracomunitarias o con inversión del sujeto pasivo, aunque el programa lo repita en emitidas o como autofactura) y el recargo de equivalencia, aunque vaya sumado a la cuota. Entiende títulos en inglés, cabeceras de dos filas, fechas sin año o en formato mes/día/año y facturas cuya segunda línea deja en blanco el número.

Está probado con libros inventados que copian la exportación de los programas más usados: el formato oficial de la AEAT (el que sacan también A3ERP y a3ASESOR), a3ASESOR, Sage 50, Sage 200, ContaSol, Holded, Odoo, Business Central, NetSuite y SAP. Cuando el fabricante no publica sus columnas, se han deducido de sus manuales.

### Cruce intragrupo

<p align="center"><img src="docs/capturas/intragrupo.png" alt="Cruce intragrupo: 5 facturas para revisar entre sociedades del grupo y las parejas de sociedades con diferencias" width="100%"></p>

Si tienes varias sociedades de un mismo grupo, **Cruce intragrupo** comprueba que lo que cada una ha emitido a otra está igual en las recibidas de la otra, según el SII. Empareja por número de factura (sin espacios, signos ni ceros a la izquierda) y, si no casa, por fecha e importe. Solo preguntas desde y hasta (fecha de expedición).

| Resultado | Qué significa |
|:---|:---|
| **Cuadra** | mismo número, fecha e importes (0,02 € de margen) |
| **Importe distinto** | la base o la cuota no coinciden |
| **Fecha distinta** | mismos importes, otra fecha de expedición |
| **Número distinto** | misma fecha e importe con otro número: probablemente la misma factura escrita de otra forma |
| **Solo emitida** | la emisora la tiene y la receptora no (avisa si las recibidas de la receptora aún no están cerradas) |
| **Solo recibida** | la receptora la tiene y la emisora no |

El Excel (`3. Informes\Cruce intragrupo <desde> a <hasta>.xlsx`) trae la diferencia por pareja de sociedades, útil para las eliminaciones de la consolidación, la lista de facturas para revisar y las que cuadran. Con inversión del sujeto pasivo solo compara la base. Las anuladas no se cruzan. También sin preguntas: `control-sii intragrupo --desde 2026/01 --hasta 2026/06`.

### IVA del mes

<p align="center"><img src="docs/capturas/iva.png" alt="IVA del mes: el total del 353 del grupo, qué sociedades cuadran con el SII, lo que hay por revisar y el devengado, el deducible y el resultado de cada una" width="100%"></p>

**IVA del mes** calcula el modelo 303 de cada sociedad con el mismo libro que usas para comparar. Si tienes un grupo de IVA, calcula el 322 de las que están en él y suma el 353. El libro da las cifras y el SII las comprueba, también lo deducible: si no tienen lo mismo, te dice qué facturas lo explican.

> **Beta**: esta pantalla está en desarrollo. Repasa las cifras antes de usarlas.

<p align="center"><img src="docs/capturas/iva-casillas.png" alt="El 322 de una sociedad con la forma del modelo: la cabecera con el resultado, el IVA devengado y el deducible con el número de cada casilla, y una que se presentó con otro importe" width="100%"></p>

1. **Códigos de IVA**: a qué casillas va cada código de tu programa, en [Equivalencias](#equivalencias). Se propone con lo que dice el SII de esas facturas, lo confirmas una vez y vale para todos los meses. Si tu libro no trae códigos, se reparte por el tipo de IVA y por lo que es cada factura en el SII.
2. **Casillas de cada sociedad**: su 303 o su 322 sale con la forma del modelo, cada importe en su casilla, y al pulsar el número de facturas de una fila se ven cuáles son. Con el PDF que da la AEAT añadido se ve lo presentado o lo calculado, y las casillas que no son iguales salen marcadas con los dos importes. Los abonos, el recargo de equivalencia y el IVA que te autoliquidas (compras a la UE o con inversión del sujeto pasivo) van solos a su sitio.
3. **Ajustes a mano**: lo que no está en el libro, como las cuotas a compensar o la prorrata, con su casilla y su motivo.
4. **El 353 del grupo**, también con la forma de su modelo: cada sociedad con su resultado, su participación y el justificante de su 322, y la liquidación. Con su PDF añadido, lo que no es igual que en los 322 sale marcado.

<p align="center"><img src="docs/capturas/iva-353.png" alt="El 353 del grupo con la forma del modelo: cada sociedad con su resultado, su participación y el justificante de su 322, la liquidación con el número de cada casilla y la comprobación de que coincide con los 322" width="100%"></p>

«Ver en Excel» saca las casillas con fórmulas que suman las facturas de la segunda hoja.

#### Los ficheros del 322 y el 353

<p align="center"><img src="docs/capturas/iva-ficheros.png" alt="Los ficheros del 322 y el 353: cuántos están preparados, cuántos presentados, el justificante de cada sociedad y una en la que se declaró de menos, con el botón que prepara su complementaria" width="100%"></p>

El botón «Ficheros para la AEAT» prepara el 322 de cada sociedad del grupo y el 353, con el diseño de registro de la AEAT de 2026 o de 2027. Los importas y los presentas tú en la web de la AEAT: Control SII no envía nada.

1. **Prepara los ficheros del 322**, impórtalos en la web, repásalos y preséntalos.
2. **Añade los PDF que da la AEAT.** Traen el justificante de cada 322, que va en el 353, y sirven para comprobar casilla a casilla que se presentó lo calculado. Solo se leen, y en tu ordenador.
3. **Prepara el fichero del 353**, con el resultado y el justificante de cada sociedad. Cuando lo presentes, añade también su PDF: se compara con los 322.

El número del grupo, la participación en cada sociedad y las cuotas a compensar salen de los PDF del mes anterior, si los añades. Si el 353 sale a devolver, lleva también la cuenta del grupo. El 322 de diciembre lleva el volumen de operaciones del año, sumado de tus libros.

Si después cambia algo, la comprobación dice qué modelo está mal y prepara su **complementaria**, con lo que ya se declaró y el justificante de la que corrige. La del 353 va la última, cuando están corregidos los 322, y solo si falta algo por pagar. Para bajar un resultado no vale una complementaria: eso se pide a la AEAT como una rectificación. La prorrata y los sectores diferenciados se rellenan en su web.

#### El 303

<p align="center"><img src="docs/capturas/iva-303.png" alt="El 303 de una sociedad con la forma del modelo: a ingresar, después de restar las cuotas a compensar que quedaban del mes anterior, con el número de cada casilla y las facturas de las que sale" width="100%"></p>

Las sociedades que no están en un grupo de IVA presentan el 303. «Ficheros para la AEAT» prepara el mensual de cada una, con el diseño de registro de 2026 o de 2027, y también lo importas y lo presentas tú.

- **Las cuotas a compensar** pasan solas de un mes al siguiente: salen del PDF del 303 anterior o se escriben a mano. Se aplican hasta donde lleguen y lo que sobra se guarda.
- **Si sale a tu favor**, eliges entre compensarlo en los meses siguientes y pedir la devolución: en diciembre o, si la sociedad está en el registro de devolución mensual, cualquier mes. El fichero lleva la cuenta en la que la AEAT ingresa el dinero, que se escribe una vez.
- **Si después cambia algo**, prepara la **rectificativa**, que en el 303 vale para subir el resultado y para bajarlo. Lleva el justificante de la que corrige y lo que ya se declaró.
- **El de diciembre** lleva el volumen de operaciones del año.

El 303 trimestral de quien lleva el SII por decisión propia, el régimen simplificado, el criterio de caja de tus ventas, la prorrata y los sectores diferenciados se rellenan en la web de la AEAT.

### El 349

<p align="center"><img src="docs/capturas/m349.png" alt="El 349 de un trimestre: lo vendido y lo comprado a otros países de la UE, los cuatro 349 presentados, lo que hay por revisar y, de cada sociedad, sus operadores y si lo presentado es lo calculado" width="100%"></p>

El modelo 349 dice lo que cada sociedad ha vendido y comprado a empresas de otros países de la UE. **Estar en el SII no libra de presentarlo**, y el 322 y el 303 no bastan para rellenarlo: suman juntos los bienes y los servicios, y el 349 los pide separados, cada uno con su clave. **El 349** lo saca de tu libro de IVA:

1. **Cada operador con su clave**: E o S en las ventas, A o I en las compras. En las ventas lo dice cómo está cada factura en el SII; en las compras, el nombre de tu código de IVA. Lo que no se sepa se pregunta una vez. De cada operador se ven sus facturas, con lo que dice el SII de cada una, y se puede cambiar la clave de una sola.
2. **El NIF, como lo pide la AEAT**, con las letras de su país. Si tu libro no las trae, las pone el SII, y avisa si le faltan o le sobran cifras.
3. **Lo que se quedaba fuera**: una compra a una empresa de la UE con un código de IVA que no es de la UE.
4. **Cada trimestre o cada mes**: con más de 50.000 € de ventas a la UE toca cada mes, y lo mira solo.
5. **El fichero** de cada sociedad, con el diseño de registro oficial. Lo importas, lo repasas y lo presentas tú en la web de la AEAT: Control SII no envía nada.

<p align="center"><img src="docs/capturas/m349-ficha.png" alt="El 349 de una sociedad: sus tres operadores con su NIF, su clave y su importe; uno de los servicios se presentó con la clave de las compras de bienes, y el botón que prepara el fichero corregido" width="100%"></p>

Con el PDF que da la AEAT compara operador a operador lo presentado con lo calculado: si uno fue con otra clave o con otro importe, si falta o si sobra. El 349 se corrige presentándolo otra vez entero, y prepara también ese fichero.

Un abono resta en su trimestre. Si corrige una factura que se declaró en otro, dices en cuál y va como rectificación. Las operaciones triangulares y las ventas en consigna se añaden en la web de la AEAT.

### Equivalencias

<p align="center"><img src="docs/capturas/equivalencias.png" alt="Equivalencias de NetSuite: a qué casillas del modelo va cada código de IVA del programa, con uno por confirmar" width="100%"></p>

Cada programa contable saca el libro de IVA a su manera: con otros títulos, otros nombres de documento y otros códigos. **Equivalencias** enseña lo que Control SII ha entendido del tuyo, para que corrijas lo que no sea. Vale para el IVA del mes y para la comparación.

> **Beta**: esta pantalla está en desarrollo y puede cambiar.

| Parte | Qué se dice |
|:---|:---|
| **Códigos de IVA** | a qué casillas del modelo va cada código |
| **Columnas** | qué columna es cada dato, en cuál está el código de IVA y cuál marca las facturas que no se envían al SII |
| **Documentos** | cuáles son ventas, compras o abonos, y cuáles no se leen |
| **Sociedades** | de qué sociedad es cada nombre, si un solo libro trae las de todas |

Si tienes varios programas, cada uno tiene su ficha y sus códigos: el mismo código puede ser una cosa en uno y otra en otro. Un libro de un formato nuevo sale con sus columnas propuestas: las repasas, las guardas y desde entonces se lee solo, se llame como se llame el fichero.

### El 347

<p align="center"><img src="docs/capturas/declarados.png" alt="Lo que declararía cada sociedad en el 347: cuántos clientes y proveedores, lo que suman, lo que conviene revisar y el importe de cada sociedad" width="100%"></p>

Las sociedades que están en el SII no presentan el modelo 347, pero sus clientes y proveedores puede que sí. **Lo que declararías** enseña, por sociedad y año, quién pasa de 3.005,06 €: su importe con IVA, sus cuatro trimestres y sus facturas, como si tuvieras que presentarlo. Así sabes quién puede preguntarte y con quién conviene cuadrar.

- **Quién no entra, y por qué**: no llega al límite, va en el 349, es una importación o una exportación, lleva retención o no identifica al cliente.
- **Lo que conviene revisar**: meses sin descargar, proveedores que pueden llevar retención (se marca una vez y vale para todos los años), dos NIF con el mismo nombre.
- **En Excel**: el resumen por sociedad, la relación de declarados con sus facturas y los que no van.

> **Beta**: esta pantalla está en desarrollo y puede cambiar. Repasa lo que salga antes de usarlo.

#### Las respuestas a quien pregunta

<p align="center"><img src="docs/capturas/cartas-ficha.png" alt="Un proveedor que pregunta por el 347: sus importes y los del SII por trimestre, la factura que explica la diferencia, señalada en la lista, y la respuesta ya escrita" width="100%"></p>

En febrero, antes de presentar el suyo, clientes y proveedores preguntan si los importes coinciden. En **Respuestas** anotas quién pregunta y qué importes te dice (por trimestres o solo el total) y ves al momento si coinciden con lo que hay en el SII.

Si no coinciden, busca qué lo explica:

- una factura que cada uno tiene en **un trimestre distinto**: el proveedor cuenta la fecha de su factura y tú, la del día en que la registras. No hay nada que corregir;
- una factura que **les falta**, o un **abono** que no han descontado;
- unos importes que van **sin IVA**;
- y, si ninguna factura tuya lo explica, lo dice, y la respuesta les pide el detalle.

La respuesta sale escrita con todo eso. La puedes cambiar, abrir en tu correo (con un Excel de las facturas, si quieres) o guardar como carta en PDF, y la firma la pones tú una vez para todas. Las que coinciden se contestan de una vez. **Control SII no envía nada**: el correo lo envías tú, y aquí marcas si está contestada o esperas su respuesta.

Las facturas con retención no van en el 347, porque se declaran en el 190 o en el 180. El SII no dice cuáles la llevan: se marca en la petición, o en la lista de lo que declararías, y la respuesta lo explica.

### Datos descargados y Excel por periodos

<p align="center"><img src="docs/capturas/datos.png" alt="Datos descargados: las facturas emitidas del año con sus filtros, el total, el estado de cada una en el SII y su cuadre" width="100%"></p>

Cuando te piden las facturas de unas fechas concretas (una auditoría, una inspección), entra en **Datos descargados**:

1. Elige el libro (emitidas, recibidas o los dos) y la sociedad, o todas. Si quieres, solo las de un estado o un cuadre: las aceptadas con errores, las enviadas fuera de plazo, las no contrastadas…
2. La fecha por la que filtrar: el **periodo de liquidación** (el ejercicio y mes con que se declaró en el SII; es la opción por defecto), la **fecha de expedición** o la **fecha de registro en el SII** (para revisar plazos).
3. Desde y hasta: un mes (`2026/03`), un día (`15/03/2026`) o un año (`2026`). El buscador encuentra un número de factura, un NIF o parte de un nombre.
4. Pulsa **Exportar a Excel**, si quieres con el desglose por tipo de IVA.

De cada factura ves su estado en la AEAT (correcta, con errores o anulada) y su **cuadre**, el que hace la AEAT con lo que ha declarado la otra parte: contrastada (el cliente o el proveedor la ha declarado igual), parcial (con algún dato distinto), no contrastada (no la ha declarado), no contrastable (la otra parte no lleva el SII) o en proceso. El Excel lleva las dos columnas. De las **enviadas fuera de plazo** ves, en su lugar, cuándo llegó cada una al SII y por qué fue tarde: los días hábiles que pasaron y los que tenía.

El Excel queda en `3. Informes`, con las fechas, la sociedad, el libro y los filtros en el nombre, así que solo lo sustituye el de la misma consulta. Lleva una hoja **Procedencia** (qué se pidió, de qué descarga salen los datos y qué puede faltar, por ejemplo meses aún sin cerrar), un **resumen** por sociedad y una hoja por libro con una fila por factura, filtros y totales. Usa lo ya descargado: no consulta a Hacienda.

En la consola es **Excel por periodos**. También sin preguntas: `control-sii extraer --desde 2026/01 --hasta 2026/06 [--por periodo|expedicion|presentacion] [--libros ambos|emitidas|recibidas] [--nif ...] [--contraparte ...] [--desglose]`.

### Estadísticas

<p align="center"><img src="docs/capturas/estadisticas.png" alt="Estadísticas: el resultado del IVA, el porcentaje de facturas enviadas en plazo, las que llegaron tarde y el gráfico del IVA devengado y deducible de cada mes" width="100%"></p>

Todo según lo registrado en el SII, no según la contabilidad: cada factura cuenta en su periodo de liquidación y las anuladas no suman. Elige la sociedad (o todas) y desde y hasta.

| Bloque | Qué enseña |
|:---|:---|
| **IVA según el SII** | por mes y por sociedad: el repercutido, el recargo de equivalencia, el IVA autoliquidado (inversión del sujeto pasivo e intracomunitarias), el deducible y el resultado, para cuadrar con el 303 o el 322 |
| **Plazos de envío** | qué parte de las facturas llegó al SII en plazo por libro, sociedad y mes, y las que más tarde llegaron (más abajo, [qué plazo tiene cada factura](#preguntas-frecuentes)). Lo que pueden costar está en [Sanciones](#sanciones) |
| **Clientes y proveedores** | los diez que más te facturan y a los que más facturas, con su peso, marcando los del grupo |
| **Estado en la AEAT y cuadre** | correctas, aceptadas con errores y anuladas, y qué parte han contrastado ya tus clientes y proveedores |

### Sanciones

<p align="center"><img src="docs/capturas/sanciones.png" alt="Sanciones: lo que saldría si Hacienda sancionara todos los retrasos, lo que sería pagando en plazo, lo que falta por enviar y el importe de cada sociedad y trimestre, con sus facturas y si se aplica el mínimo o el máximo" width="100%"></p>

Enviar tarde una factura al SII cuesta un 0,5 % de su importe. Se suman todas las de una sociedad en el mismo trimestre, y el resultado tiene un mínimo de 300 € y un máximo de 6.000 €: una sola factura pequeña ya cuesta 300 €. **Sanciones** hace esa cuenta con lo descargado de los últimos cuatro años, que es lo que tarda en prescribir. Al pulsar un importe ves de dónde sale:

<p align="center"><img src="docs/capturas/sanciones-ficha.png" alt="De dónde sale una posible sanción: lo que suman las facturas, el 0,5 %, la sanción y lo que sería pagándola en plazo; una factura que corrige otra enviada a tiempo, otra que llegó en los días de más por fallo técnico, y por qué llegan tarde las del año" width="100%"></p>

- **Cada factura**, con el día hasta el que tenías, el día en que llegó y por qué es tarde.
- **Lo que puedes alegar**. Si una factura corrige otra que se envió a tiempo y se anuló, Control SII busca la primera y te dice cuál era. También señala las que llegaron en los cuatro días de más que hay cuando falla la técnica.
- **Lo que falta por enviar**, según la última comparación con tu contabilidad: cuánto añadiría enviarlo hoy y cuánto costaría que Hacienda lo encontrara antes.
- **Por qué llegan tarde** y cómo evitarlo.

Las otras dos partes explican **cómo funcionan** las sanciones (qué importe cuenta, cómo se rebajan un 40 % y cuándo no las hay) y **qué hacer si te llega una**: los pasos, qué alegar y hasta qué día puedes alegar, pagar o recurrir. Cada respuesta enlaza con su artículo en el BOE.

«Exportar a Excel» saca cada importe con su cuenta en fórmulas y cada factura con sus fechas, para tu asesor o para contestar a Hacienda.

> Es orientativo: es lo que saldría si Hacienda sancionara todos los retrasos. Si te llega una sanción, vale lo que diga la notificación.

### Sociedades y certificados

<p align="center"><img src="docs/capturas/sociedades.png" alt="Sociedades y certificados: el certificado de cada sociedad, uno que caduca en 24 días y otro que falta" width="100%"></p>

Para cada sociedad, el certificado que usa y hasta cuándo vale (avisa cuando le quedan 30 días o menos), cómo fue su última descarga y hasta qué mes tiene cerradas las emitidas y las recibidas.

### Dudas sobre el SII y los impuestos

<p align="center"><img src="docs/capturas/ayuda-sii.png" alt="La ayuda sobre el SII: a la izquierda, los temas; en «Plazos de envío», la tabla con los días que hay para enviar cada factura y el enlace a la respuesta de la AEAT" width="100%"></p>

En **Ayuda**, la parte «El SII» responde a más de cien preguntas, ordenadas por temas y con buscador: quién está en el SII, qué plazo tiene cada factura, cómo se corrige un envío o una factura, qué quiere decir el cuadre con clientes y proveedores, y cómo se registran los tickets, las rectificativas, las importaciones, los alquileres o las ventas en consigna.

Son un resumen de las [preguntas frecuentes de la Agencia Tributaria](https://sede.agenciatributaria.gob.es/Sede/impuestos-tasas/iva/iva-libros-registro-iva-traves-aeat/preguntas-frecuentes.html), escrito para Control SII. Cada tema dice de qué apartados sale y cuándo los actualizó la AEAT, y cada respuesta enlaza con la oficial, que tiene todo el detalle y los ejemplos. Las de las [sanciones](#sanciones) salen de la ley y enlazan con el BOE. No es un texto oficial: si algo no coincide, vale lo que dicen la AEAT y el BOE.

Hay otras tres partes, con cien preguntas más y la norma o la página de la AEAT de la que sale cada respuesta: **el IVA** (qué se presenta y cuándo, el grupo de IVA, las casillas, qué se puede deducir, la prorrata, los impagados), **el 349** y **el 347**.

### Trabajar en equipo

<p align="center"><img src="docs/capturas/equipo.png" alt="Inicio de un ordenador en modo consulta: ve las mismas cifras y lo mismo por revisar que el que descarga, y quién lo hace" width="100%"></p>

Varias personas del departamento pueden ver lo mismo. Un ordenador, el que tiene los certificados, descarga en una carpeta compartida: una biblioteca de SharePoint o los Archivos de un canal de Teams, sincronizada con OneDrive, o una unidad de red. Los demás instalan Control SII y, en **Configuración**, eligen **Consulta lo que descarga mi equipo** y esa carpeta.

Los ordenadores que consultan ven el inicio, los datos descargados, la última comparación con lo ya revisado, el cruce intragrupo, las posibles sanciones, las respuestas del 347 y los certificados del ordenador que descarga, y sacan sus propios Excel, que se guardan en su carpeta Documentos. No descargan, no programan nada ni comparan: solo escribe en la carpeta compartida el ordenador que descarga, y así nadie pisa los ficheros de otro. Mientras descarga, los demás lo ven («Descargando ahora…»), y lo que escribe llega entero: nunca un fichero a medias.

Si cambias el ordenador que descarga, configura el nuevo como «Descarga de Hacienda» con la misma carpeta. Desde ese momento el anterior deja de descargar (si tenía la descarga automática, Windows avisa de que no se ha hecho) y ofrece pasar a solo consultar con un clic.

### Modo oscuro

<p align="center"><img src="docs/capturas/inicio-oscuro.png" alt="El inicio de Control SII en modo oscuro: las mismas cifras, lo que hay que revisar y el IVA de cada mes, sobre fondo gris grafito" width="100%"></p>

Si tu Windows tiene las aplicaciones en modo oscuro (Configuración > Personalización > Colores > «Elige el modo de la app»), Control SII también, barra de título incluida. Cambia solo cuando lo cambias en Windows; no hay nada que ajustar.

### Dónde queda todo

```
Control SII\
├── 1. Descargas AEAT\
│   ├── 00. CONSOLIDADO\    todas las sociedades juntas (SII_Consolidado.xlsx)
│   └── 01. EMPRESA A\      libros de cada sociedad (CSV + Excel)
├── 2. Libros contables\
│   └── 01. EMPRESA A\      aquí dejas el libro de IVA de tu programa contable
└── 3. Informes\            el resultado de cada comparación y cada Excel
    ├── 349 de 2026-4T\                los ficheros del 349 de cada sociedad
    ├── IVA de 2026-11\                las casillas de cada sociedad, con sus facturas
    └── Respuestas del 347 de 2026\    las cartas en PDF y los Excel que se adjuntan
```

Cada ordenador guarda además su **índice de facturas** en `%LOCALAPPDATA%\ControlSII\indice`: una copia de lo descargado para que las pantallas vayan rápidas. Se puede borrar cuando quieras; se rehace solo.

## Preguntas frecuentes

<details>
<summary><b>¿Mis facturas o mis certificados salen del ordenador?</b></summary>

No. Todo se trabaja en local: las facturas bajan de Hacienda a tu carpeta y ahí se quedan, y los certificados los usa Windows sin que el programa lea, copie ni guarde su clave privada. Control SII no tiene servidor ni nube, y solo se conecta con la AEAT y con GitHub (para las versiones nuevas). Lo tienes explicado en [Tus datos no salen de tu ordenador](#tus-datos-no-salen-de-tu-ordenador).

</details>

<details>
<summary><b>¿Aguanta muchas facturas?</b></summary>

Sí. Se ha probado con un millón de facturas inventadas (15 sociedades, de 2017 a 2026):

- **Datos descargados** se abre en medio segundo y el buscador responde en menos de uno. Las **estadísticas** de un año salen en 1,4 s y las de todo el histórico, en unos 5 s; el **cruce intragrupo**, en 1,4 s. La ventana no pasa de 150 MB de memoria.
- Al final de cada descarga, el consolidado de las 15 sociedades se reescribe en unos 14 s.
- `SII_Consolidado.xlsx`, el libro Excel de cada sociedad y «Exportar a Excel» se escriben fila a fila, con la memoria fija (unos 40 MB). Con un millón de facturas, el Excel consolidado es un libro de más de 200 MB y tarda unos siete minutos. Si unas facturas no caben en una hoja de Excel (más de 1.048.576 filas), el Excel lo dice y remite a los CSV, que las tienen completas.

Con unas decenas de miles de facturas, todo va al momento.

</details>

<details>
<summary><b>Algo no funciona y no sé por qué</b></summary>

Elige **Enviar un problema** en el menú. Te pide que cuentes qué ha pasado y prepara un informe con la versión, el Windows, el último error y el registro de la última descarga, con los NIF, los nombres de las sociedades, los correos y tu usuario de Windows tapados. Te lo enseña entero y lo abre en tu correo (en Outlook, con el informe adjunto) para que lo envíes tú: nada se manda solo. La dirección se puede cambiar al enviarlo y se recuerda.

</details>

<details>
<summary><b>Dice «con avisos» o «con error»</b></summary>

Debajo del resultado, cada sociedad que no ha salido correcta dice qué ha pasado y qué hacer. Por ejemplo, un mes que la AEAT no ha devuelto porque no contestaba a tiempo: se queda como estaba y la siguiente descarga lo vuelve a pedir. O un Excel que no se ha podido sustituir porque estaba abierto: se pone al día en la siguiente. Las sociedades a las que les ha pasado lo mismo salen juntas.

El detalle técnico de cada aviso está en el registro de la descarga: en la ventana, **Abrir el registro**, debajo del resultado; en la consola, su ruta sale al final.

</details>

<details>
<summary><b>Dice «no está en el SII»</b></summary>

La AEAT contesta que esa sociedad no está dada de alta en el SII, así que no se descarga (solo cuesta una consulta). Si no va a estarlo, quítala en «Configuración».

</details>

<details>
<summary><b>Dice «sin certificado»</b></summary>

El certificado de esa sociedad no está en este ordenador o ha caducado. Si usas un gestor de certificados, ábrelo antes de la hora de la descarga.

</details>

<details>
<summary><b>Dice «sin conexión» o «descarga detenida»</b></summary>

No se ha podido abrir la conexión segura con la AEAT con el certificado de esa sociedad. Casi siempre es que su clave no ha podido firmar: por ejemplo, la guarda un gestor de certificados con la sesión caducada. Control SII prueba entonces a firmar con ella (el gestor puede pedirte que inicies sesión) y repite la consulta una vez. Si falla con dos sociedades seguidas, para la descarga en vez de seguir con las demás, que quedan pendientes para la siguiente.

Abre el gestor, comprueba que tienes la sesión iniciada y vuelve a descargar. El resultado dice dónde está la clave y si ha firmado, y el registro guarda el código de error de Windows.

</details>

<details>
<summary><b>Una sociedad cambió de NIF (por ejemplo, de S.L. a S.A.)</b></summary>

La AEAT da los libros antiguos al NIF de hoy, pero cada factura conserva el NIF de entonces. Hasta que Control SII sabe cuál era, rechaza esos meses: el registro dice «registros de otro titular». Añade el NIF anterior en `%APPDATA%\ControlSII\config.json`, con el de hoy delante:

```json
"nif_anteriores": {"A00000001": ["B00000001"]}
```

En la siguiente descarga entran esos meses, guardados con el NIF de hoy, y el cruce intragrupo cuenta como de esa sociedad lo que las demás registraron con el NIF anterior. Basta con el certificado de hoy.

</details>

<details>
<summary><b>Un Excel no se ha actualizado</b></summary>

Estaba abierto, o lo tenía otro programa, durante la descarga. Ciérralo; se actualizará en la siguiente.

</details>

<details>
<summary><b>La actualización se queda en «Cerrar la versión abierta»</b></summary>

Espera a que Control SII se cierre, y a veces queda uno abierto sin ventana: por ejemplo, si el navegador de Windows (WebView2) se quedó colgado al abrirlo mientras Windows instalaba otra cosa. Desde la versión 0.2.32, a los pocos segundos sale el botón **Cerrar Control SII**. Y desde la 0.2.36, la ventana que no llega a abrirse en un minuto se vuelve a abrir sola (una vez); si tampoco, se cierra. Con una versión anterior, cierra `pythonw.exe` en el Administrador de tareas: la actualización sigue sola.

</details>

<details>
<summary><b>«No se ha podido actualizar» y «Acceso denegado»</b></summary>

Pasaba hasta la versión 0.2.58 al actualizar desde la ventana que había abierto la actualización anterior: no esperaba a que esa ventana se cerrase y Control SII se quedaba a medio instalar. Se arregla cerrando Control SII y [volviendo a instalarlo](#instalación-2-minutos): tu configuración y tus datos siguen ahí. Desde la 0.2.59 espera a que se cierre y, si algo falla, te deja reintentarlo.

</details>

<details>
<summary><b>No reconoce mi libro de IVA</b></summary>

Tiene que tener una fila de títulos con, al menos, nº de factura, fecha, NIF, base y cuota. Vale también el `.xls` antiguo (ContaSol lo saca así) y el `.xlsx` con un libro en cada hoja. La primera vez te deja corregir las columnas; después las tienes en **Equivalencias**. Si casi nada cuadra, al terminar la comparación te ofrece revisarlas.

</details>

<details>
<summary><b>Me salen muchas «fuera de plazo»</b></summary>

Mira si el libro está en la carpeta de la sociedad correcta, o si incluye meses que aún no se han descargado del SII (el aviso te lo indica).

</details>

<details>
<summary><b>¿Qué plazo cuenta para cada factura?</b></summary>

El del [artículo 69 bis del Reglamento del IVA](https://www.boe.es/buscar/act.php?id=BOE-A-1992-28925), que [la AEAT explica aquí](https://sede.agenciatributaria.gob.es/Sede/impuestos-tasas/iva/iva-libros-registro-iva-traves-aeat/preguntas-frecuentes.html). Los días son hábiles: no cuentan los sábados, los domingos ni los festivos nacionales.

| Factura | Plazo | Límite |
|:---|:---|:---|
| **Emitida** | 4 días desde la expedición, u 8 si la expide un tercero o el destinatario | antes del día 16 del mes siguiente |
| **Recibida** | 4 días desde el registro contable | antes del día 16 del mes siguiente |
| **Rectificativa** | 4 días, la expida quien la expida | solo la recibida que aumenta el IVA que deduces: antes del día 16 del mes siguiente |

Si el día 15 no es hábil, el límite pasa al primero que lo sea. El plazo acaba con su último día hábil: lo que se envía el fin de semana o el festivo siguiente ya llega tarde. En 2017, el primer año del SII, eran 8 días para todas.

Quién expide cada emitida lo dice el propio libro del SII. Tu contabilidad no lo dice, así que en la comparación una factura que aún no está en el SII tiene 8 días si la última de ese cliente la expidió un tercero.

</details>

<details>
<summary><b>¿Qué festivos cuenta para los plazos?</b></summary>

Los nacionales, calculados para cualquier año (incluido el Viernes Santo). Si quieres descontar también los de tu comunidad o tu municipio, crea `%APPDATA%\ControlSII\festivos_adicionales.txt` con una fecha por línea (`2027-02-28`). Ese fichero no se toca al actualizar.

</details>

<details>
<summary><b>¿Cómo lo quito?</b></summary>

En PowerShell: `control-sii desinstalar` y después `uv tool uninstall control-sii`. Tus descargas no se borran.

</details>

---

## Para técnicos

### Cómo está hecho

- Python (gestionado con [uv](https://docs.astral.sh/uv/)), instalado en el perfil del usuario con `uv tool install`.
- Configuración en `%APPDATA%\ControlSII\config.json`. Se puede usar otra con la variable `SII_CONFIG`.
- **Ventana**: `src/controlsii/ventana/` ([pywebview](https://pywebview.flowrl.com/) con el motor de Edge que trae Windows; HTML, CSS y JavaScript sin dependencias en `web/`). Es la misma lógica que la consola: la pantalla llama a Python directamente (`api.py`, sin abrir puertos) y las opciones con preguntas reutilizan los mismos flujos con un puente que convierte cada pregunta en un formulario. El acceso directo usa el lanzador `control-sii-ventana` (sin consola); los errores quedan en `%APPDATA%\ControlSII\logs\ventana.log`. La primera vez se abre a la medida de la pantalla (1440 × 900 como mucho, sin pasar del 90 % del espacio que deja la barra de tareas, y maximizada en pantallas pequeñas); después, como la dejaste al cerrarla, si ese sitio sigue en alguna pantalla (`ventana/geometria.py`, en `%APPDATA%\ControlSII\ventana.json`). Sigue el modo claro u oscuro de Windows: los colores son variables CSS con un juego oscuro (`prefers-color-scheme`), con los de estado y los del gráfico validados para el fondo oscuro, y pywebview pone oscura la barra de título.
- La conexión con la AEAT se hace con .NET (`src/controlsii/motor/descargar.ps1`), porque Python no puede usar certificados de Windows con clave no exportable: tarjetas, tokens o gestores centralizados.
  - **Libros registro**: los ZIP de «Exportación sin límite» de la sede, una petición por sociedad, libro y mes.
  - **Facturas de proveedores**: el servicio web SOAP `ConsultaLRFactInformadasProveedor`.
  - **Si la conexión segura no se abre**, casi siempre porque la clave del certificado no ha podido firmar:
    - el motor pide una firma de prueba con la clave, en otro hilo y como mucho 2 minutos, porque una firma normal sí puede hacer que un gestor centralizado pida iniciar sesión y la conexión no;
    - después repite una vez la consulta del censo;
    - con dos sociedades seguidas sin conexión, deja la descarga detenida (`detenida` y `error_general` en `ultimo_resultado.json`);
    - el registro guarda el código de Windows del fallo, que se obtiene abriendo la conexión con `SslStream`.

    Los tests lo prueban contra una AEAT falsa en `127.0.0.1` (`CONTROLSII_SEDE_PRUEBA`, que no admite otra dirección) con un certificado que solo vive en memoria (`CONTROLSII_CERT_PRUEBA`).
  - **Los avisos**: el motor los deja en `ultimo_resultado.json` (`errores` y `no_copiados` de cada sociedad), y el resultado los cuenta en claro, agrupados por causa y con qué hacer (`descarga.explicar`); las sociedades con los mismos avisos salen juntas. Si la AEAT contesta con una página de error, el motivo lleva delante el código HTTP. El texto técnico queda en el registro de la descarga (`logs\sii_….log`), que la ventana abre con «Abrir el registro».
- **Comparación**: `src/controlsii/libros.py` lee el libro (detecta la fila de títulos, los formatos de número y fecha españoles y las columnas por sinónimos; suma varias columnas de base o cuota y agrupa las líneas de una misma factura). Los formatos aprendidos se guardan en `%APPDATA%\ControlSII\perfiles_libros.json`. Lo que el fichero no dice (si un tipo de transacción es una venta o una compra, de qué sociedad es un nombre) lo deduce buscando sus facturas en el SII ya descargado (`Formato.segun_el_sii`). `src/controlsii/cruce.py` empareja por sociedad, nº de factura normalizado y, en recibidas, NIF del proveedor. `src/controlsii/revisadas.py` guarda las facturas marcadas en `<carpeta de datos>\.control-sii\revisadas.json`: la marca lleva qué le pasaba a la factura y sus importes, así que, si algo de eso cambia, vuelve a salir.
- **Inicio**: `src/controlsii/panel.py` reúne lo que ya está en el ordenador: el índice de las facturas, las estadísticas y los resúmenes de la última descarga y de la última comparación. La ventana lo pide por partes para no hacer esperar: primero los meses descargados, después las cifras y, al final, los certificados, que los lee Windows. Un mes cuenta como pendiente cuando ya se puede cerrar, el día 16 del siguiente, y no antes. Las cifras van por periodo de liquidación y solo con los meses cerrados; las enviadas fuera de plazo después se cuentan aparte, por el día en que llegaron al SII, para avisar en cuanto se descargan.
- **Estadísticas**: `src/controlsii/estadisticas.py` las calcula del consolidado, con los festivos nacionales (más los que añadas) y la regla de plazos de `motor/sii_comun.py` (`plazo_sii` y `limite_sii`), la misma del Excel de cada sociedad y de la comparación. Si una emitida la expide un tercero o el destinatario lo dice la columna `Emitida_Por_Tercero` del consolidado; en lo descargado con una versión anterior, que no la tiene, se lee del libro de emitidas de la sociedad.
- **Sanciones**: `src/controlsii/sanciones.py`. Aplica el artículo 200.3 de la Ley General Tributaria y el 16.3 de su Reglamento sancionador: el total de cada factura, con el IVA que se autoliquida, sumado por sociedad y por el trimestre natural en que llegó al SII, no por el de su fecha. Calcula en `Decimal` y redondea al céntimo. Para saber si una tardía es una corrección, busca en el índice una anulada que llegó a tiempo: con el mismo número y el mismo NIF o la misma fecha, o con otro número y el mismo NIF, fecha e importe. El último día de cada factura sale de la misma regla que dice si llegó tarde, y los tests comprueban que coinciden en miles de casos. Cada explicación lleva la clave de los artículos de los que sale (`LEYES`), y la ventana solo abre esas direcciones.
- **Equivalencias**: `src/controlsii/equivalencias.py`. Lo que es de un formato (columnas, documentos, sociedades) va en su perfil, el mismo que usa la comparación; lo que es de un programa (sus códigos de IVA), en `iva.json`. Un programa son los formatos que usa una misma sociedad o que van en el mismo fichero, salvo que sus títulos digan que son de programas distintos. Así, una columna más en el listado no obliga a empezar de cero.
- **IVA del mes**: `src/controlsii/iva.py`. Lee los libros con los formatos ya conocidos (`libros.extraer`, aquí con cada línea y su código de impuesto) y suma en `Decimal`, redondeando solo al final. Cada código va a un concepto y el concepto dice las casillas, también las de sus abonos; así solo hay una tabla de casillas que cambiar cuando cambie el modelo. Lo que se propone sale de qué es cada factura para el SII (columna `clase` del índice). Si una venta de varios tipos viene en una sola línea, la separa con el desglose por tipos del SII. Con el SII se comprueban la base y la cuota de cada libro y, además, el total devengado y el deducible, que cazan un código bien sumado pero mal repartido. El reparto, los ajustes y el grupo se guardan en `<carpeta de datos>\.control-sii\iva.json`. Las casillas del 303 son las del 322 con otro número, así que los dos salen del mismo reparto. `src/controlsii/hoja.py` pone cada importe en el sitio que tiene en el modelo: los renglones y las casillas del 322 y del 303, por su orden, y las sociedades y la liquidación del 353. Los tests comprueban que las mismas facturas dan las mismas casillas con el libro de cada programa.
- **Ficheros del 322, el 353 y el 303**: `src/controlsii/modelos.py` describe cada página campo a campo, por su orden, y calcula el sitio de cada uno; los tests comparan cada casilla con los diseños de registro de la AEAT de 2026 y de 2027 (`tests/datos/disenos_aeat.json`). Cada fichero se vuelve a leer nada más escribirlo, y si no dice lo calculado no se guarda. `src/controlsii/leer_pdf.py` saca el texto de un PDF y su sitio en la página, sin librerías, y `src/controlsii/presentados.py` busca el número de casilla que cada importe tiene a su izquierda, así que no depende del formulario de cada año. `src/controlsii/presentar.py` lo junta: qué falta para cada fichero, qué se presentó y en qué se diferencia. La AEAT deja escribir el tipo de IVA al lado de la base, y por eso las ventas se comparan por su tipo y no por la fila. Una complementaria es el mismo fichero con lo ya declarado y el justificante anterior; cuándo se rellenan la [69] del 322 y la [04] del 353 lo dicen las instrucciones de cada modelo. `src/controlsii/presentar303.py` hace lo mismo con el 303 y lleva las cuotas a compensar de un mes a otro. Su rectificativa resta en la [70] lo que ya se declaró a ingresar y, si el resultado baja, pone en la [111] lo que se pagó de más.
- **El 349**: `src/controlsii/m349.py`. Parte de las mismas facturas y el mismo reparto que el IVA. El índice del SII guarda el país de la contraparte y si una venta va como entrega de bienes exenta o como servicio no sujeto: de ahí salen las letras que le falten a un NIF y la clave de las ventas. El fichero (`modelos.fichero_349`) es una línea de 500 posiciones por registro, según el anexo de la Orden EHA/769/2010; los tests comparan cada campo con él y el fichero se vuelve a leer nada más escribirlo. El PDF se da por leído solo si sus operadores suman lo que dice su hoja resumen. Lo que se dice a mano (de qué es un código, la clave de un operador o de una factura, qué período corrige un abono) se guarda en `<carpeta de datos>\.control-sii\349.json`.
- **El 347**: `src/controlsii/declarados.py` decide, factura a factura y con una sola función, qué va y qué no; de ahí salen la lista, el Excel y las respuestas, que por eso dan la misma cifra. Cada factura cuenta en el periodo en que se declaró, que es el de su anotación en los libros. Las respuestas están en `src/controlsii/m347.py`. Para explicar una diferencia prueba, por este orden, si los importes van sin IVA, qué facturas pueden estar en otro trimestre (en las compras, por su fecha de expedición; en las ventas, las de los últimos 45 días del trimestre) y si lo que queda es justo una factura o dos. La carta en PDF la escribe `src/controlsii/pdf.py`, sin librerías.
- **Muchas facturas**: los CSV del consolidado son los datos de verdad, lo que se comparte y lo que abre Excel.
  - Las pantallas consultan un índice SQLite local (`src/controlsii/indice.py`, en `%LOCALAPPDATA%\ControlSII\indice`) que se rehace cuando cambian los CSV: al abrir la ventana y al terminar una descarga, en segundo plano.
  - Los Excel (`SII_Consolidado.xlsx`, el libro de cada sociedad y «Exportar a Excel») se escriben fila a fila (openpyxl en modo `write_only`, con lxml para el XML), leyendo los CSV en flujo: la memoria no crece con las facturas. En el libro de cada sociedad, las hojas pequeñas (resúmenes y análisis) se montan aparte y se copian; las de facturas y la de incidencias van fila a fila. Una hoja que no cabe en Excel (más de 1.048.576 filas) se sustituye por un aviso que remite a su CSV.
  - Las estadísticas recorren una sola vez las facturas del periodo, según las va leyendo el índice, sin guardarlas: la memoria tampoco crece con ellas. Los días hábiles se calculan sin contar los días uno a uno.
  - La descarga deja preparadas las filas de cada sociedad y reescribe los cuatro CSV del consolidado una sola vez al final, en una pasada, en lugar de una vez por sociedad.
- **Modo equipo**: `src/controlsii/equipo.py`. El ordenador que descarga publica en `<carpeta de datos>\.control-sii` quién descarga, su descarga automática, la caducidad de sus certificados y el resumen de la última descarga y de la última comparación, sin rutas de su ordenador, las facturas marcadas como revisadas y las peticiones del 347. Los de consulta leen de ahí y sacan las sociedades del `SII_Sociedades.csv` de la carpeta. Solo descarga, compara y programa el ordenador que figura en `equipo.json`; mientras descarga, un candado (`descarga_en_curso.json`, renovado cada minuto y caducado a los 15 sin renovar) se lo dice a los demás. Todo lo que se escribe en la carpeta pasa por un temporal `~$…`, que OneDrive no sincroniza, y se sustituye de una vez.
- **Actualizaciones**: al abrir el menú o la ventana se consulta la última versión en la API de GitHub, por el número fijo del repositorio y no por su nombre (2 s como máximo; si no hay conexión, no se hace nada). Con la ventana abierta se vuelve a mirar cada 4 horas, hasta que avisa, y desde **Actualizar** se mira en el momento. La variable `CONTROLSII_SIN_ACTUALIZAR` lo desactiva. Si aceptas, se instala exactamente la versión que se te ha enseñado: el instalador se vuelve a lanzar sin consola, enseña el progreso en una ventana propia, espera a que el programa se cierre, lo actualiza y lo abre (`CONTROLSII_SIN_VENTANA` lo hace en una consola, como antes). Cuenta como abierto todo lo de Control SII: los lanzadores, lo que hay en su carpeta, el Python que ejecuta un lanzador y lo que abren para trabajar (WebView2, PowerShell), no un Excel que se haya abierto desde el programa. Si a los 15 s sigue abierto y nada de eso tiene ventana, ofrece el botón «Cerrar Control SII». Como uv borra la versión instalada antes de poner la nueva, no se le llama mientras algún programa, sea cual sea, use los ejecutables de Control SII; tampoco al instalarlo a mano. Lo que el programa y el instalador se dicen en una actualización va en variables de entorno que valen solo para esa: el programa se abre sin ellas, y las que lleguen de otra no cuentan. Si falla, se puede reintentar en la misma ventana. Además, si la ventana no llega a verse en un minuto (WebView2 colgado al arrancar, que pasa a veces mientras Windows instala algo o justo después de actualizar), abre otra en un proceso nuevo (`pythonw -m controlsii ventana`, marcado para no repetirlo), cierra el suyo y lo anota en `ventana.log`. Cada versión publica el instalador dos veces, con los mismos bytes: `instalar.ps1`, el de la instalación, y `actualizar.ps1`, el que baja la actualización. Así el contador de descargas de GitHub separa las instalaciones nuevas de las actualizaciones, sin que el programa envíe nada.

### Seguridad

- Nada sale del ordenador: no hay servidor propio, cuentas ni telemetría. El programa solo se conecta con la AEAT (las consultas, con el certificado de cada sociedad) y con la API de GitHub (la versión nueva). El instalador baja además el programa de GitHub y, si faltan, uv (astral.sh), Python y sus librerías (PyPI). Las facturas, los libros y los Excel solo se escriben en tu disco o en la carpeta compartida que elijas.
- Con la AEAT solo hay consultas: no existe código para presentar ni anular nada. La validación TLS del servidor es la normal de Windows.
- La clave privada de los certificados nunca se lee, se copia ni se guarda: Windows la usa para la conexión.
- Si una sociedad tiene varios certificados, se usa uno que Windows dé por bueno: su cadena llega a una entidad raíz de confianza y sirve para identificarse ante un servidor. Entre esos, el que más tarde caduca; así, uno de prueba o hecho a mano que dure más no gana al de verdad. Si solo hay uno y no lo es, se usa igual: el registro de la descarga lo avisa y «Sociedades y certificados» lo marca.
- Las versiones nuevas se buscan por el número fijo del repositorio en GitHub, no por el nombre de la cuenta: si la cuenta cambia de nombre y otra persona registra el antiguo, no se instala nada suyo.
- El instalador fija las librerías de Python a las que existían cuando se publicó esa versión (`uv tool install --exclude-newer <fecha>`): una versión posterior de una librería no entra sin una versión nueva de Control SII.
- PowerShell se lanza por su ruta completa (no se ejecuta un `powershell.exe` dejado en la carpeta actual).
- El NIF y la carpeta de cada sociedad se validan antes de usarlos en la consulta y en las rutas.
- Los textos de la AEAT, de los proveedores y del libro contable se guardan en los Excel como texto, nunca como fórmulas.
- Los libros contables se leen con tope de tamaño, filas y columnas.
- Cada usuario de Windows tiene su propia tarea programada («Control SII (usuario)»). Así, en un ordenador compartido o en un servidor de escritorios remotos, nadie pisa ni borra la de otro.
- Las pruebas de GitHub usan las acciones fijadas por su commit exacto, no por una etiqueta que su dueño puede mover, y no guardan credenciales.
- El índice de las facturas (SQLite) va en la carpeta local del usuario, nunca en OneDrive ni en la carpeta compartida: un SQLite sincronizado se puede estropear, y en modo equipo los ordenadores chocarían. Es solo una copia para consultar: se puede borrar y se rehace a partir de los CSV.
- Lo descargado se guarda sin cifrar en la carpeta que elijas, porque son Excel y CSV para abrir con cualquier programa. Para protegerlo, cifra el disco con BitLocker y, si usas una carpeta compartida, deja que la proteja SharePoint u OneDrive.

### Desarrollo

- **Tests**: `uv run --group dev pytest` (con datos inventados; la CI los pasa en Windows con Python 3.10, 3.12 y 3.13). `tests/formatos_erp.py` reproduce el libro de IVA tal como lo exportan 14 programas y variantes, con la fuente de cada formato.
- **Capturas de este README**: `uv run python herramientas/capturas.py` monta un grupo de sociedades inventado (con NIF de código de provincia 00, que Hacienda no asigna), pide los datos de cada pantalla a la API real de la ventana y la fotografía con Edge sin abrirla. La de «Comparar» sale de una comparación de verdad, con el libro de IVA de cada sociedad en el formato de un programa contable distinto, y la de «Descargar», de los mismos avisos que manda la descarga de verdad. `descarga-elegir`, `descarga-espera`, `descarga-excel`, `descarga-fin`, `descarga-resultado` (bajando hasta el resultado y sus botones) y `descarga-inicio` sacan, solo si se piden, el resto de momentos de una descarga para revisarlos; `inicio-abajo` y `descarga-ultima`, el resto del Inicio y el resultado de la última descarga; `problema`, `problema-salir`, `ayuda` y `ayuda-carpetas`, la primera pregunta de «Enviar un problema», qué pasa al salir de ella y la ayuda del programa; `ayuda-buscar`, una búsqueda en la ayuda, y `comparar-revisadas`, las facturas ya revisadas. El icono sale de `herramientas/hacer_icono.py`. Ninguna de las dos usa librerías externas.
- **Preguntas del SII**: `src/controlsii/faq_sii.py`, cada una con el identificador de las oficiales de las que sale. `uv run python herramientas/faq_aeat.py` baja las páginas de la AEAT y dice cuáles han cambiado, son nuevas o ya no están desde el último repaso, y qué respuestas nuestras salen de ellas; con `--guardar` queda como repasado. De la AEAT solo se guarda una huella de cada pregunta, no su texto.
- **Normas del IVA, el 349 y el 347**: `src/controlsii/normas.py`, con las fuentes de cada respuesta (artículos del BOE y páginas de la AEAT) y la fecha del último repaso. La ventana pide una clave, nunca una dirección, y `tests/test_normas.py` comprueba que las cifras, los plazos y las casillas que cita son los que usa el programa.
- **Comandos**: `control-sii [configurar | descargar [--nif ...] [--todo] | cruzar | intragrupo --desde ... | extraer --desde ... | problema | actualizar | certificados | programar | estado | abrir | desinstalar]`.

---

Hecho por [Álvaro Villasclaras](https://github.com/alvarovillasclaras). Licencia MIT. Usa los servicios del SII de la Agencia Tributaria; no es una herramienta oficial de la AEAT.

</div>
