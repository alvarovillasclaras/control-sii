# Preguntas frecuentes

<div align="justify">

- [¿Mis facturas o mis certificados salen del ordenador?](#mis-facturas-o-mis-certificados-salen-del-ordenador)
- [¿Aguanta muchas facturas?](#aguanta-muchas-facturas)
- [Algo no funciona y no sé por qué](#algo-no-funciona-y-no-sé-por-qué)
- [Dice «con avisos» o «con error»](#dice-con-avisos-o-con-error)
- [Dice «no está en el SII»](#dice-no-está-en-el-sii)
- [Dice «sin certificado»](#dice-sin-certificado)
- [Dice «sin conexión» o «descarga detenida»](#dice-sin-conexión-o-descarga-detenida)
- [Una sociedad cambió de NIF (por ejemplo, de S.L. a S.A.)](#una-sociedad-cambió-de-nif-por-ejemplo-de-sl-a-sa)
- [Un Excel no se ha actualizado](#un-excel-no-se-ha-actualizado)
- [La actualización se queda en «Cerrar la versión abierta»](#la-actualización-se-queda-en-cerrar-la-versión-abierta)
- [No reconoce mi libro de IVA](#no-reconoce-mi-libro-de-iva)
- [Me salen muchas «fuera de plazo»](#me-salen-muchas-fuera-de-plazo)
- [¿Qué plazo cuenta para cada factura?](#qué-plazo-cuenta-para-cada-factura)
- [¿Qué festivos cuenta para los plazos?](#qué-festivos-cuenta-para-los-plazos)
- [¿Cómo lo quito?](#cómo-lo-quito)

## ¿Mis facturas o mis certificados salen del ordenador?

No. Todo se trabaja en local: las facturas bajan de Hacienda a tu carpeta y ahí se quedan, y los certificados los usa Windows sin que el programa lea, copie ni guarde su clave privada. Control SII no tiene servidor ni nube, y solo se conecta con la AEAT y con GitHub (para las versiones nuevas). Lo tienes explicado en [Tus datos no salen de tu ordenador](../README.md#tus-datos-no-salen-de-tu-ordenador).

## ¿Aguanta muchas facturas?

Sí. Se ha probado con un millón de facturas inventadas (15 sociedades, de 2017 a 2026):

- **Datos descargados** se abre en medio segundo y el buscador responde en menos de uno. Las **estadísticas** de un año salen en 1,4 s y las de todo el histórico, en unos 5 s; el **cruce intragrupo**, en 1,4 s. La ventana no pasa de 150 MB de memoria.
- Al final de cada descarga, el consolidado de las 15 sociedades se reescribe en unos 14 s.
- `SII_Consolidado.xlsx`, el libro Excel de cada sociedad y «Exportar a Excel» se escriben fila a fila, con la memoria fija (unos 40 MB). Con un millón de facturas, el Excel consolidado es un libro de más de 200 MB y tarda unos siete minutos. Si unas facturas no caben en una hoja de Excel (más de 1.048.576 filas), el Excel lo dice y remite a los CSV, que las tienen completas.

Con unas decenas de miles de facturas, todo va al momento.

## Algo no funciona y no sé por qué

Elige **Enviar un problema** en el menú. Te pide que cuentes qué ha pasado y prepara un informe con la versión, el Windows, el último error y el registro de la última descarga, con los NIF, los nombres de las sociedades, los correos y tu usuario de Windows tapados. Te lo enseña entero y lo abre en tu correo (en Outlook, con el informe adjunto) para que lo envíes tú: nada se manda solo. La dirección se puede cambiar al enviarlo y se recuerda.

## Dice «con avisos» o «con error»

Debajo del resultado, cada sociedad que no ha salido correcta dice qué ha pasado y qué hacer. Por ejemplo, un mes que la AEAT no ha devuelto porque no contestaba a tiempo: se queda como estaba y la siguiente descarga lo vuelve a pedir. O un Excel que no se ha podido sustituir porque estaba abierto: se pone al día en la siguiente. Las sociedades a las que les ha pasado lo mismo salen juntas.

El detalle técnico de cada aviso está en el registro de la descarga: en la ventana, **Abrir el registro**, debajo del resultado; en la consola, su ruta sale al final.

## Dice «no está en el SII»

La AEAT contesta que esa sociedad no está dada de alta en el SII, así que no se descarga (solo cuesta una consulta). Si no va a estarlo, quítala en «Configuración».

## Dice «sin certificado»

El certificado de esa sociedad no está en este ordenador o ha caducado. Si usas un gestor de certificados, ábrelo antes de la hora de la descarga.

## Dice «sin conexión» o «descarga detenida»

No se ha podido abrir la conexión segura con la AEAT con el certificado de esa sociedad. Casi siempre es que su clave no ha podido firmar: por ejemplo, la guarda un gestor de certificados con la sesión caducada. Control SII prueba entonces a firmar con ella (el gestor puede pedirte que inicies sesión) y repite la consulta una vez. Si falla con dos sociedades seguidas, para la descarga en vez de seguir con las demás, que quedan pendientes para la siguiente.

Abre el gestor, comprueba que tienes la sesión iniciada y vuelve a descargar. El resultado dice dónde está la clave y si ha firmado, y el registro guarda el código de error de Windows.

## Una sociedad cambió de NIF (por ejemplo, de S.L. a S.A.)

La AEAT da los libros antiguos al NIF de hoy, pero cada factura conserva el NIF de entonces. Hasta que Control SII sabe cuál era, rechaza esos meses: el registro dice «registros de otro titular». Añade el NIF anterior en `%APPDATA%\ControlSII\config.json`, con el de hoy delante:

```json
"nif_anteriores": {"A00000001": ["B00000001"]}
```

En la siguiente descarga entran esos meses, guardados con el NIF de hoy, y el cruce intragrupo cuenta como de esa sociedad lo que las demás registraron con el NIF anterior. Basta con el certificado de hoy.

## Un Excel no se ha actualizado

Estaba abierto, o lo tenía otro programa, durante la descarga. Ciérralo; se actualizará en la siguiente.

## La actualización se queda en «Cerrar la versión abierta»

Espera a que Control SII se cierre, y a veces queda uno abierto sin ventana: por ejemplo, si el navegador de Windows (WebView2) se quedó colgado al abrirlo mientras Windows instalaba otra cosa. A los pocos segundos sale el botón **Cerrar Control SII**. Además, la ventana que no llega a abrirse en un minuto se vuelve a abrir sola (una vez) y, si tampoco, se cierra.

## No reconoce mi libro de IVA

Tiene que tener una fila de títulos con, al menos, nº de factura, fecha, NIF, base y cuota. Vale también el `.xls` antiguo (ContaSol lo saca así) y el `.xlsx` con un libro en cada hoja. La primera vez te deja corregir las columnas; después las tienes en **Equivalencias**. Si casi nada cuadra, al terminar la comparación te ofrece revisarlas.

## Me salen muchas «fuera de plazo»

Mira si el libro está en la carpeta de la sociedad correcta, o si incluye meses que aún no se han descargado del SII (el aviso te lo indica).

## ¿Qué plazo cuenta para cada factura?

El del [artículo 69 bis del Reglamento del IVA](https://www.boe.es/buscar/act.php?id=BOE-A-1992-28925), que [la AEAT explica aquí](https://sede.agenciatributaria.gob.es/Sede/impuestos-tasas/iva/iva-libros-registro-iva-traves-aeat/preguntas-frecuentes.html). Los días son hábiles: no cuentan los sábados, los domingos ni los festivos nacionales.

| Factura | Plazo | Límite |
|:---|:---|:---|
| **Emitida** | 4 días desde la expedición, u 8 si la expide un tercero o el destinatario | antes del día 16 del mes siguiente |
| **Recibida** | 4 días desde el registro contable | antes del día 16 del mes siguiente |
| **Rectificativa** | 4 días, la expida quien la expida | solo la recibida que aumenta el IVA que deduces: antes del día 16 del mes siguiente |

Si el día 15 no es hábil, el límite pasa al primero que lo sea. El plazo acaba con su último día hábil: lo que se envía el fin de semana o el festivo siguiente ya llega tarde. En 2017, el primer año del SII, eran 8 días para todas.

Quién expide cada emitida lo dice el propio libro del SII. Tu contabilidad no lo dice, así que en la comparación una factura que aún no está en el SII tiene 8 días si la última de ese cliente la expidió un tercero.

## ¿Qué festivos cuenta para los plazos?

Los nacionales, calculados para cualquier año (incluido el Viernes Santo). Si quieres descontar también los de tu comunidad o tu municipio, crea `%APPDATA%\ControlSII\festivos_adicionales.txt` con una fecha por línea (`2027-02-28`). Ese fichero no se toca al actualizar.

## ¿Cómo lo quito?

En PowerShell: `control-sii desinstalar` y después `uv tool uninstall control-sii`. Tus descargas no se borran.

---

[Volver a la portada](../README.md) · [Guía](guia.md) · [Para técnicos](tecnico.md)

</div>
