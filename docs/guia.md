# Guía de Control SII

<div align="justify">

Qué hace cada pantalla y cómo se usa. Si aún no lo tienes, empieza por [la instalación](../README.md#instalación-2-minutos). Si algo falla o te surge una duda, mira [las preguntas frecuentes](preguntas.md).

<sub>Las capturas son de la aplicación real con un grupo de sociedades inventado.</sub>

- [Descargar de Hacienda](#descargar-de-hacienda)
- [Comparar con tu contabilidad](#comparar-con-tu-contabilidad)
- [Cruce intragrupo](#cruce-intragrupo)
- [Equivalencias](#equivalencias)
- [Datos descargados y Excel por periodos](#datos-descargados-y-excel-por-periodos)
- [Estadísticas](#estadísticas)
- [Sanciones](#sanciones)
- [Sociedades y certificados](#sociedades-y-certificados)
- [Dudas sobre el SII](#dudas-sobre-el-sii)
- [Trabajar en equipo](#trabajar-en-equipo)
- [Modo oscuro](#modo-oscuro)
- [Dónde queda todo](#dónde-queda-todo)

## Las pantallas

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
| **Equivalencias** | cómo llama tu programa contable a cada cosa y qué es para Control SII: columnas, documentos y sociedades |
| **Configuración** | cómo está configurado, de un vistazo: si este ordenador descarga o consulta, la carpeta, desde cuándo, las sociedades y la descarga automática. Cada apartado se cambia y se guarda por separado; la primera vez se hace paso a paso |
| **Actualizar** | la versión que tienes, qué trajo y si hay una nueva, que se instala desde ahí |
| **Ayuda** | cómo funciona cada pantalla, con las carpetas de tu ordenador, y qué dicen las normas del SII: plazos, claves, correcciones, sanciones… Con buscador y el enlace a la fuente oficial de cada respuesta |

Las opciones que hacen preguntas (por ejemplo, qué columna del libro de IVA es cada dato) las hacen dentro de la ventana, con su respuesta propuesta ya puesta. Esc cancela.

Al abrirse, mira si hay una versión nueva. Si la hay, la ofrece arriba y, al actualizar, una ventanita enseña el progreso y Control SII se vuelve a abrir solo con la versión nueva. Si la dejas para más tarde, la tienes en **Actualizar**, donde también puedes comprobarlo cuando quieras.

¿Prefieres el teclado? `control-sii` en PowerShell abre la pantalla de consola de siempre (también en el menú Inicio, «Control SII (consola)»), y `control-sii --clasico` el menú de texto.

## Descargar de Hacienda

<p align="center"><img src="capturas/descargar.png" alt="Descarga en marcha: cuatro sociedades terminadas y la quinta bajando las recibidas del último mes cerrado; la barra va por la mitad, el reloj dice cuánto lleva y el título de la ventana, «Descargando 5 de 8»" width="100%"></p>

- **La primera vez**, todos los meses desde la fecha que elijas (por defecto, julio de 2017, cuando empezó el SII). Puede tardar un rato.
- **Después, solo lo que falta**: el mes en curso, los meses que aún no estaban cerrados y el último mes cerrado, por si hubo cambios. Un mes se da por cerrado a partir del día 16 del mes siguiente.
- **Una vez al mes, una revisión más profunda**: se vuelven a bajar los últimos 12 meses cerrados, para detectar correcciones tardías.
- **Facturas de proveedores**: siempre los últimos 12 meses.
- **Todas o solo algunas**: por defecto, todas las sociedades; con «Elegir» marcas las que quieras (por ejemplo, la que va atrasada). Descargar solo algunas no cuenta como la revisión profunda del mes: esa se hace en la siguiente descarga de todas.

Mientras descarga ves por qué sociedad, qué libro y qué mes va, una barra que avanza con cada mes que llega de Hacienda y cuánto tiempo lleva. Puedes moverte por el programa: en el menú, «Descargar de Hacienda» lleva un punto y por qué sociedad va, y el título de la ventana también lo dice, así que se ve en la barra de tareas aunque la tengas minimizada. Al final, mientras junta todas las sociedades en el consolidado (sus CSV y el Excel), la barra va y viene: está trabajando aunque no pueda medir cuánto le falta.

Si programaste la descarga automática, no tienes que hacer nada: el ordenador tiene que estar encendido y con tu sesión iniciada. Si estaba apagado a esa hora, la descarga se hace al encenderlo.

Al terminar, Windows te muestra un aviso con el resumen: cuántas facturas se han descargado, si alguna sociedad se ha quedado sin certificado y, si comparas con tu contabilidad, las facturas fuera de plazo o con importe distinto. Pulsándolo se abre el informe. En **Configuración**, en «Descarga automática», puedes elegir que avise siempre, solo si hay algo que revisar, o nunca.

## Comparar con tu contabilidad

<p align="center"><img src="capturas/comparar.png" alt="Resultado de una comparación: 24 facturas para revisar de 3270 comparadas, 2 excluidas del SII y 3 ya revisadas, con una barra por tipo y la lista con el detalle de cada una: en las de otro importe, lo del SII, lo del libro y la diferencia; en la segunda, la casilla de revisada y su nota" width="100%"></p>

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

## Cruce intragrupo

<p align="center"><img src="capturas/intragrupo.png" alt="Cruce intragrupo: 5 facturas para revisar entre sociedades del grupo y las parejas de sociedades con diferencias" width="100%"></p>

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

## Equivalencias

<p align="center"><img src="capturas/equivalencias.png" alt="Equivalencias de NetSuite: qué columna de su libro es cada dato, con un ejemplo de cada una" width="100%"></p>

Cada programa contable saca el libro de IVA a su manera: con otros títulos, otros nombres de documento y otros códigos. **Equivalencias** enseña lo que Control SII ha entendido del tuyo, para que corrijas lo que no sea. Es lo mismo que pregunta la comparación la primera vez que ve un formato.

| Parte | Qué se dice |
|:---|:---|
| **Columnas** | qué columna es cada dato y cuál marca las facturas que no se envían al SII |
| **Documentos** | cuáles son ventas, compras o abonos, y cuáles no se leen |
| **Sociedades** | de qué sociedad es cada nombre, si un solo libro trae las de todas |

Si tienes varios programas, cada uno tiene su ficha. Un libro de un formato nuevo sale con sus columnas propuestas: las repasas, las guardas y desde entonces se lee solo, se llame como se llame el fichero.

## Datos descargados y Excel por periodos

<p align="center"><img src="capturas/datos.png" alt="Datos descargados: las facturas emitidas del año con sus filtros, el total, el estado de cada una en el SII y su cuadre" width="100%"></p>

Cuando te piden las facturas de unas fechas concretas (una auditoría, una inspección), entra en **Datos descargados**:

1. Elige el libro (emitidas, recibidas o los dos) y la sociedad, o todas. Si quieres, solo las de un estado o un cuadre: las aceptadas con errores, las enviadas fuera de plazo, las no contrastadas…
2. La fecha por la que filtrar: el **periodo de liquidación** (el ejercicio y mes con que se declaró en el SII; es la opción por defecto), la **fecha de expedición** o la **fecha de registro en el SII** (para revisar plazos).
3. Desde y hasta: un mes (`2026/03`), un día (`15/03/2026`) o un año (`2026`). El buscador encuentra un número de factura, un NIF o parte de un nombre.
4. Pulsa **Exportar a Excel**, si quieres con el desglose por tipo de IVA.

De cada factura ves su estado en la AEAT (correcta, con errores o anulada) y su **cuadre**, el que hace la AEAT con lo que ha declarado la otra parte: contrastada (el cliente o el proveedor la ha declarado igual), parcial (con algún dato distinto), no contrastada (no la ha declarado), no contrastable (la otra parte no lleva el SII) o en proceso. El Excel lleva las dos columnas. De las **enviadas fuera de plazo** ves, en su lugar, cuándo llegó cada una al SII y por qué fue tarde: los días hábiles que pasaron y los que tenía.

El Excel queda en `3. Informes`, con las fechas, la sociedad, el libro y los filtros en el nombre, así que solo lo sustituye el de la misma consulta. Lleva una hoja **Procedencia** (qué se pidió, de qué descarga salen los datos y qué puede faltar, por ejemplo meses aún sin cerrar), un **resumen** por sociedad y una hoja por libro con una fila por factura, filtros y totales. Usa lo ya descargado: no consulta a Hacienda.

En la consola es **Excel por periodos**. También sin preguntas: `control-sii extraer --desde 2026/01 --hasta 2026/06 [--por periodo|expedicion|presentacion] [--libros ambos|emitidas|recibidas] [--nif ...] [--contraparte ...] [--desglose]`.

## Estadísticas

<p align="center"><img src="capturas/estadisticas.png" alt="Estadísticas: el resultado del IVA, el porcentaje de facturas enviadas en plazo, las que llegaron tarde y el gráfico del IVA devengado y deducible de cada mes" width="100%"></p>

Todo según lo registrado en el SII, no según la contabilidad: cada factura cuenta en su periodo de liquidación y las anuladas no suman. Elige la sociedad (o todas) y desde y hasta.

| Bloque | Qué enseña |
|:---|:---|
| **IVA según el SII** | por mes y por sociedad: el repercutido, el recargo de equivalencia, el IVA autoliquidado (inversión del sujeto pasivo e intracomunitarias), el deducible y el resultado, para cuadrar con el 303 o el 322 |
| **Plazos de envío** | qué parte de las facturas llegó al SII en plazo por libro, sociedad y mes, y las que más tarde llegaron ([qué plazo tiene cada factura](preguntas.md#qué-plazo-cuenta-para-cada-factura)). Lo que pueden costar está en [Sanciones](#sanciones) |
| **Clientes y proveedores** | los diez que más te facturan y a los que más facturas, con su peso, marcando los del grupo |
| **Estado en la AEAT y cuadre** | correctas, aceptadas con errores y anuladas, y qué parte han contrastado ya tus clientes y proveedores |

## Sanciones

<p align="center"><img src="capturas/sanciones.png" alt="Sanciones: lo que saldría si Hacienda sancionara todos los retrasos, lo que sería pagando en plazo, lo que falta por enviar y el importe de cada sociedad y trimestre, con sus facturas y si se aplica el mínimo o el máximo" width="100%"></p>

Enviar tarde una factura al SII cuesta un 0,5 % de su importe. Se suman todas las de una sociedad en el mismo trimestre, y el resultado tiene un mínimo de 300 € y un máximo de 6.000 €: una sola factura pequeña ya cuesta 300 €. **Sanciones** hace esa cuenta con lo descargado de los últimos cuatro años, que es lo que tarda en prescribir. Al pulsar un importe ves de dónde sale:

<p align="center"><img src="capturas/sanciones-ficha.png" alt="De dónde sale una posible sanción: lo que suman las facturas, el 0,5 %, la sanción y lo que sería pagándola en plazo; una factura que corrige otra enviada a tiempo, otra que llegó en los días de más por fallo técnico, y por qué llegan tarde las del año" width="100%"></p>

- **Cada factura**, con el día hasta el que tenías, el día en que llegó y por qué es tarde.
- **Lo que puedes alegar**. Si una factura corrige otra que se envió a tiempo y se anuló, Control SII busca la primera y te dice cuál era. También señala las que llegaron en los cuatro días de más que hay cuando falla la técnica.
- **Lo que falta por enviar**, según la última comparación con tu contabilidad: cuánto añadiría enviarlo hoy y cuánto costaría que Hacienda lo encontrara antes.
- **Por qué llegan tarde** y cómo evitarlo.

Las otras dos partes explican **cómo funcionan** las sanciones (qué importe cuenta, cómo se rebajan un 40 % y cuándo no las hay) y **qué hacer si te llega una**: los pasos, qué alegar y hasta qué día puedes alegar, pagar o recurrir. Cada respuesta enlaza con su artículo en el BOE.

«Exportar a Excel» saca cada importe con su cuenta en fórmulas y cada factura con sus fechas, para tu asesor o para contestar a Hacienda.

> Es orientativo: es lo que saldría si Hacienda sancionara todos los retrasos. Si te llega una sanción, vale lo que diga la notificación.

## Sociedades y certificados

<p align="center"><img src="capturas/sociedades.png" alt="Sociedades y certificados: el certificado de cada sociedad, uno que caduca en 24 días y otro que falta" width="100%"></p>

Para cada sociedad, el certificado que usa y hasta cuándo vale (avisa cuando le quedan 30 días o menos), cómo fue su última descarga y hasta qué mes tiene cerradas las emitidas y las recibidas.

## Dudas sobre el SII

<p align="center"><img src="capturas/ayuda-sii.png" alt="La ayuda sobre el SII: a la izquierda, los temas; en «Plazos de envío», la tabla con los días que hay para enviar cada factura y el enlace a la respuesta de la AEAT" width="100%"></p>

En **Ayuda**, la parte «El SII» responde a más de cien preguntas, ordenadas por temas y con buscador: quién está en el SII, qué plazo tiene cada factura, cómo se corrige un envío o una factura, qué quiere decir el cuadre con clientes y proveedores, y cómo se registran los tickets, las rectificativas, las importaciones, los alquileres o las ventas en consigna.

Son un resumen de las [preguntas frecuentes de la Agencia Tributaria](https://sede.agenciatributaria.gob.es/Sede/impuestos-tasas/iva/iva-libros-registro-iva-traves-aeat/preguntas-frecuentes.html), escrito para Control SII. Cada tema dice de qué apartados sale y cuándo los actualizó la AEAT, y cada respuesta enlaza con la oficial, que tiene todo el detalle y los ejemplos. Las de las [sanciones](#sanciones) salen de la ley y enlazan con el BOE. No es un texto oficial: si algo no coincide, vale lo que dicen la AEAT y el BOE.

## Trabajar en equipo

<p align="center"><img src="capturas/equipo.png" alt="Inicio de un ordenador en modo consulta: ve las mismas cifras y lo mismo por revisar que el que descarga, y quién lo hace" width="100%"></p>

Varias personas del departamento pueden ver lo mismo. Un ordenador, el que tiene los certificados, descarga en una carpeta compartida: una biblioteca de SharePoint o los Archivos de un canal de Teams, sincronizada con OneDrive, o una unidad de red. Los demás instalan Control SII y, en **Configuración**, eligen **Consulta lo que descarga mi equipo** y esa carpeta.

Los ordenadores que consultan ven el inicio, los datos descargados, la última comparación con lo ya revisado, el cruce intragrupo, las posibles sanciones y los certificados del ordenador que descarga, y sacan sus propios Excel, que se guardan en su carpeta Documentos. No descargan, no programan nada ni comparan: solo escribe en la carpeta compartida el ordenador que descarga, y así nadie pisa los ficheros de otro. Mientras descarga, los demás lo ven («Descargando ahora…»), y lo que escribe llega entero: nunca un fichero a medias.

Si cambias el ordenador que descarga, configura el nuevo como «Descarga de Hacienda» con la misma carpeta. Desde ese momento el anterior deja de descargar (si tenía la descarga automática, Windows avisa de que no se ha hecho) y ofrece pasar a solo consultar con un clic.

## Modo oscuro

<p align="center"><img src="capturas/inicio-oscuro.png" alt="El inicio de Control SII en modo oscuro: las mismas cifras, lo que hay que revisar y el IVA de cada mes, sobre fondo gris grafito" width="100%"></p>

Si tu Windows tiene las aplicaciones en modo oscuro (Configuración > Personalización > Colores > «Elige el modo de la app»), Control SII también, barra de título incluida. Cambia solo cuando lo cambias en Windows; no hay nada que ajustar.

## Dónde queda todo

```
Control SII\
├── 1. Descargas AEAT\
│   ├── 00. CONSOLIDADO\    todas las sociedades juntas (SII_Consolidado.xlsx)
│   └── 01. EMPRESA A\      libros de cada sociedad (CSV + Excel)
├── 2. Libros contables\
│   └── 01. EMPRESA A\      aquí dejas el libro de IVA de tu programa contable
└── 3. Informes\            el resultado de cada comparación y cada Excel
```

Cada ordenador guarda además su **índice de facturas** en `%LOCALAPPDATA%\ControlSII\indice`: una copia de lo descargado para que las pantallas vayan rápidas. Se puede borrar cuando quieras; se rehace solo.

---

[Volver a la portada](../README.md) · [Preguntas frecuentes](preguntas.md) · [Para técnicos](tecnico.md)

</div>
