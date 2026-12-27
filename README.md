<div align="center">

<img src="docs/icono.png" alt="" width="96">

# Control SII

**Descarga de Hacienda los libros del SII de tus sociedades y los cuadra con tu contabilidad.**

Todo se trabaja en tu ordenador: **ni tus facturas ni tus certificados salen de él**.

[![Tests](https://github.com/alvarovillasclaras/control-sii/actions/workflows/tests.yml/badge.svg)](https://github.com/alvarovillasclaras/control-sii/actions/workflows/tests.yml)
[![Versión](https://img.shields.io/github/v/release/alvarovillasclaras/control-sii?label=versi%C3%B3n&color=1f4e79)](https://github.com/alvarovillasclaras/control-sii/releases/latest)
[![Windows 10 y 11](https://img.shields.io/badge/Windows-10%20%C2%B7%2011-1f4e79)](#qué-necesitas)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-1f4e79)](LICENSE)

[Instalación](#instalación-2-minutos) · [Uso](#uso) · [Tus datos](#tus-datos-no-salen-de-tu-ordenador) · [Seguridad](#seguridad) · [**Guía completa**](docs/guia.md) · [Preguntas](docs/preguntas.md)

<img src="docs/capturas/inicio.png" alt="Inicio de Control SII: la última descarga, las sociedades al día, el resultado del IVA y los envíos en plazo; lo que hay que revisar, el IVA de cada mes y una fila por sociedad con sus doce meses" width="100%">

<sub>Las capturas son de la aplicación real con un grupo de sociedades inventado.</sub>

</div>

<div align="justify">

## Qué hace

- **Descarga** de la AEAT las facturas emitidas y recibidas de cada sociedad, y las que sus proveedores han declarado. Lo deja en Excel, por sociedad y consolidado, y se pone al día solo: cada día, cada semana o cada mes.
- **Compara** el SII con el libro de IVA de tu programa contable (cualquiera: basta un Excel o CSV) y te dice qué facturas no se han enviado, cuáles se enviaron con otro importe y cuáles de tus proveedores no tienes contabilizadas.
- **Cruza las sociedades de un grupo**: lo que cada una emitió a otra, frente a lo que la otra tiene recibido.
- **Avisa de lo que llegó tarde al SII**: cuánto te podrían sancionar, de qué facturas sale y qué puedes alegar.
- **Resume y explica**: estadísticas de IVA, plazos, clientes y proveedores, y una ayuda con más de cien preguntas sobre el SII, cada una con su fuente oficial.

> Solo consulta: no presenta, no envía y no modifica nada en Hacienda.

Todo esto es posible gracias a los servicios que la **Agencia Tributaria (AEAT)** ofrece en su sede electrónica para el [Suministro Inmediato de Información (SII)](https://sede.agenciatributaria.gob.es/Sede/iva/suministro-inmediato-informacion.html). Control SII los usa para consultar, con el certificado de cada sociedad. No es una herramienta oficial de la AEAT ni está respaldada por ella.

## Tus datos no salen de tu ordenador

> **Todo se trabaja en local.** Tus facturas, tus libros de IVA, los Excel y tus certificados se quedan en tu ordenador. Control SII no tiene servidor, ni cuentas, ni nube: no envía tus datos a nadie, tampoco a quien lo ha hecho.

- **Facturas y libros de IVA**: las facturas bajan de Hacienda a tu carpeta, y ahí mismo se comparan con tu libro.
- **Certificados**: los usa Windows, igual que cuando entras en la sede de la AEAT con el navegador. Control SII nunca lee, copia ni guarda la clave privada.
- **Con quién se conecta**: con la AEAT, para pedir tus propios libros, y con GitHub, para ver si hay una versión nueva.
- **Correos y equipo**: nada sale solo. «Enviar un problema» se abre en tu correo para que lo envíes tú. Si trabajáis varios, los datos van a la carpeta compartida que elijas.

## Instalación (2 minutos)

1. Abre **PowerShell**: pulsa la tecla Windows, escribe `PowerShell` y pulsa Intro.
2. Copia esta línea, pégala en la ventana azul (clic derecho) y pulsa Intro:

```powershell
irm https://github.com/alvarovillasclaras/control-sii/releases/latest/download/instalar.ps1 | iex
```

3. Responde a las preguntas. Te pide permiso antes de instalar nada, **no necesita permisos de administrador** y deja un acceso directo **Control SII** en el escritorio.

> ¿Prefieres no pegar comandos? Descarga el ZIP de la [última versión](https://github.com/alvarovillasclaras/control-sii/releases/latest), descomprímelo y haz doble clic en `instalar.bat`.

### Qué necesitas

- Un ordenador con **Windows 10 u 11**.
- El **certificado electrónico de representante** de cada sociedad, instalado en ese ordenador. Para instalarlo, haz doble clic en el fichero `.pfx` o `.p12` y sigue el asistente de Windows.

Para quitarlo, en PowerShell: `control-sii desinstalar` y después `uv tool uninstall control-sii`. Tus descargas no se borran.

## Uso

1. Abre **Control SII** desde el escritorio. La primera vez eliges la carpeta, las sociedades (las encuentra por sus certificados) y cada cuánto se descarga solo.
2. Pulsa **Descargar de Hacienda**. La primera descarga trae todo desde julio de 2017, o desde la fecha que digas; las siguientes, solo lo que falta.
3. Deja el libro de IVA de tu programa en `2. Libros contables` y pulsa **Comparar con mi contabilidad**.

<table>
<tr>
<td width="50%" valign="top"><a href="docs/guia.md#comparar-con-tu-contabilidad"><img src="docs/capturas/comparar.png" alt="Resultado de una comparación: 24 facturas para revisar de 3270 comparadas, 2 excluidas del SII y 3 ya revisadas, con una barra por tipo y la lista con el detalle de cada una: en las de otro importe, lo del SII, lo del libro y la diferencia; en la segunda, la casilla de revisada y su nota" width="100%"></a><br><sub><b>Comparar con tu contabilidad</b></sub></td>
<td width="50%" valign="top"><a href="docs/guia.md#datos-descargados-y-excel-por-periodos"><img src="docs/capturas/datos.png" alt="Datos descargados: las facturas emitidas del año con sus filtros, el total, el estado de cada una en el SII y su cuadre" width="100%"></a><br><sub><b>Las facturas del SII, con sus filtros</b></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="docs/guia.md#estadísticas"><img src="docs/capturas/estadisticas.png" alt="Estadísticas: el resultado del IVA, el porcentaje de facturas enviadas en plazo, las que llegaron tarde y el gráfico del IVA devengado y deducible de cada mes" width="100%"></a><br><sub><b>El IVA de cada mes según el SII</b></sub></td>
<td width="50%" valign="top"><a href="docs/guia.md#sanciones"><img src="docs/capturas/sanciones.png" alt="Sanciones: lo que saldría si Hacienda sancionara todos los retrasos, lo que sería pagando en plazo, lo que falta por enviar y el importe de cada sociedad y trimestre, con sus facturas y si se aplica el mínimo o el máximo" width="100%"></a><br><sub><b>Lo que podría costar lo enviado tarde</b></sub></td>
</tr>
</table>

| Pantalla | Para qué |
|:---|:---|
| [**Inicio**](docs/guia.md#las-pantallas) | lo que hay que revisar y cómo va cada sociedad, mes a mes |
| [**Descargar de Hacienda**](docs/guia.md#descargar-de-hacienda) | bajar lo pendiente de todas las sociedades, o de las que elijas |
| [**Comparar con mi contabilidad**](docs/guia.md#comparar-con-tu-contabilidad) | cuadrar el SII con tu libro de IVA |
| [**Cruce intragrupo**](docs/guia.md#cruce-intragrupo) | ver si lo que una sociedad emitió a otra del grupo está igual en las dos |
| [**Datos descargados**](docs/guia.md#datos-descargados-y-excel-por-periodos) | buscar facturas y sacarlas en Excel, por ejemplo para una auditoría |
| [**Estadísticas**](docs/guia.md#estadísticas) | el IVA de cada mes, los plazos, los clientes y los proveedores |
| [**Sanciones**](docs/guia.md#sanciones) | lo que puede costar lo enviado tarde y qué hacer si llega una |
| [**Sociedades y certificados**](docs/guia.md#sociedades-y-certificados) | qué certificado usa cada una y cuándo caduca |
| [**Equivalencias**](docs/guia.md#equivalencias) | cómo llama tu programa contable a cada cosa: columnas, documentos y sociedades |
| [**Ayuda**](docs/guia.md#dudas-sobre-el-sii) | cómo funciona cada pantalla y qué dicen las normas del SII |

También se puede [**trabajar en equipo**](docs/guia.md#trabajar-en-equipo): un ordenador descarga en una carpeta compartida y los demás consultan. Y sigue el [modo oscuro](docs/guia.md#modo-oscuro) de Windows.

## En qué se diferencia

Casi todo el software libre sobre el SII sirve para **enviar** facturas a la AEAT: son módulos de un ERP concreto (como los de [Odoo](https://github.com/OCA/l10n-spain) o Tryton) o librerías para programadores. Control SII hace el camino contrario: **consulta lo que Hacienda tiene registrado y lo compara con tu contabilidad**.

| | Módulos de ERP y librerías SII | Control SII |
|:---|:---|:---|
| **Para qué** | enviar facturas al SII | consultar el SII y cuadrarlo con la contabilidad |
| **Programa contable** | solo el ERP del módulo | cualquiera que exporte el libro de IVA |
| **Quién lo usa** | un programador lo integra | el departamento fiscal lo instala con una línea |
| **Lo que declaran tus proveedores** | rara vez | lo descarga y avisa de lo que no tienes contabilizado |
| **Riesgo al probarlo** | puede presentar o modificar registros | ninguno: solo consulta |

Hay servicios de pago que cotejan con la AEAT, normalmente dentro de una plataforma de envío en la nube. Control SII es gratuito, trabaja en tu ordenador y complementa al programa con el que ya presentas.

## Preguntas frecuentes

**¿Con qué programas contables funciona?** Con cualquiera que exporte el libro de IVA a Excel o CSV. Está probado con libros inventados que copian los de Sage, a3, ContaSol, Holded, Odoo, Business Central, NetSuite y SAP, y con el formato oficial de la AEAT. Si no reconoce una columna, se lo dices una vez y lo recuerda.

**¿Aguanta muchas facturas?** Sí: se ha probado con un millón, y las pantallas responden en segundos. [Las cifras](docs/preguntas.md#aguanta-muchas-facturas).

**Algo no funciona.** Elige **Enviar un problema** en el menú: prepara un informe con los datos tapados y lo abre en tu correo para que lo envíes tú.

**La actualización se queda en «Cerrar la versión abierta».** Queda un Control SII abierto sin ventana. A los pocos segundos sale el botón **Cerrar Control SII**. [Más detalles](docs/preguntas.md#la-actualización-se-queda-en-cerrar-la-versión-abierta).

El resto, en [todas las preguntas](docs/preguntas.md): «sin certificado», «sin conexión», cambios de NIF, plazos, festivos…

## Seguridad

Para quien tiene que autorizar que se instale:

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

## Para saber más

- [**Guía**](docs/guia.md): cada pantalla, paso a paso y con sus capturas.
- [**Preguntas frecuentes**](docs/preguntas.md): avisos, plazos y problemas corrientes.
- [**Para técnicos**](docs/tecnico.md): cómo está hecho, las pruebas y los comandos.

---

Hecho por [Álvaro Villasclaras](https://github.com/alvarovillasclaras). Licencia MIT. Usa los servicios del SII de la Agencia Tributaria; no es una herramienta oficial de la AEAT.

</div>
