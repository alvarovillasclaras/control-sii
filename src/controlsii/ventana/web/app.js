/* Control SII · ventana. Habla con Python por window.pywebview.api; Python avisa con cs.evento (descarga),
   cs.flujo (páginas y preguntas de los flujos) y cs.aviso. Todo el texto propio se pone con textContent; el HTML
   que llega de Python es el que genera Rich (ya escapado). */
'use strict';

const cs = window.cs = {};
const api = () => window.pywebview.api;
const $ = (s) => document.querySelector(s);

function el(tag, props, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k === 'text') n.textContent = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? '' : v);
  }
  for (const h of hijos.flat()) if (h !== null && h !== undefined && h !== false) n.append(h.nodeType ? h : document.createTextNode(String(h)));
  return n;
}
function svg(d, tam = 16) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('width', tam); s.setAttribute('height', tam); s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor'); s.setAttribute('stroke-width', '1.5');
  s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round'); s.setAttribute('aria-hidden', 'true');
  const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('d', d); s.append(p);
  return s;
}
function html(cadena) { const d = el('div'); d.innerHTML = cadena; return d; }  // solo para el HTML de Rich
const fmt = new Intl.NumberFormat('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: 'always' });
const eur = (x) => (x === null || x === undefined || x === '' ? '' : fmt.format(Number(x)) + ' €');
// recuentos con el punto de los miles siempre (7.334, como los importes; el español de serie no lo pone en 4 cifras)
const ent = (n) => new Intl.NumberFormat('es-ES', { useGrouping: 'always' }).format(n);
const punto = (clase) => el('span', { class: 'punto ' + clase });
const puntoVivo = () => el('span', { class: 'punto p-curso vivo', 'aria-hidden': 'true' });  // algo en marcha

// duraciones como las de la consola (descarga._dur): «41 s», «3 min 05 s»; desde una hora, «1 h 05 min»
function duracion(seg) {
  seg = Math.max(0, Math.round(seg));
  if (seg < 60) return seg + ' s';
  if (seg < 3600) return Math.floor(seg / 60) + ' min ' + String(seg % 60).padStart(2, '0') + ' s';
  return Math.floor(seg / 3600) + ' h ' + String(Math.floor((seg % 3600) / 60)).padStart(2, '0') + ' min';
}
const hhmm = (ms) => new Date(ms).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' });
// un cronómetro en marcha (desde: milisegundos); cronometros() lo pone al día cada segundo mientras está en pantalla.
// En letra de máquina, como las cifras; dentro de una frase, con la letra de la frase ('cifra')
const cronometro = (desde, antes = '', clase = 'm') => el('span', { class: clase, 'data-desde': String(desde),
  'data-antes': antes, text: antes + duracion((Date.now() - desde) / 1000) });
function cronometros() {
  for (const n of document.querySelectorAll('[data-desde]')) {
    n.textContent = n.dataset.antes + duracion((Date.now() - Number(n.dataset.desde)) / 1000);
  }
}
setInterval(cronometros, 1000);

const ICONOS = {
  inicio: 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z',
  descargar: 'M12 3v12m0 0-4-4m4 4 4-4M4 17v3h16v-3',
  comparar: 'M8 3 4 7l4 4M4 7h16M16 21l4-4-4-4M20 17H4',
  intragrupo: 'M7 7h10M7 7l3-3M7 7l3 3M17 17H7m10 0-3-3m3 3-3 3',
  datos: 'M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM3 10h18M9 10v10',
  estadisticas: 'M4 20h16M7 16v-5M12 16V6M17 16v-8',
  sanciones: 'M12 4v16M8 20h8M5 7h14M5 7l-3 7h6zM19 7l-3 7h6z',
  sociedades: 'M5 3h14v18H5zM9 7h1M14 7h1M9 11h1M14 11h1M9 15h1M14 15h1',
  carpeta: 'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z',
  programar: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 7v5l3 2',
  configurar: 'M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4',
  iva: 'M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6',
  equivalencias: 'M4 9.5c2.7-2.7 5.3-2.7 8 0s5.3 2.7 8 0M4 15.5c2.7-2.7 5.3-2.7 8 0s5.3 2.7 8 0',
  m349: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM3 12h18M12 3c3.2 3 3.2 15 0 18M12 3c-3.2 3-3.2 15 0 18',
  cartas: 'M4 5h16v14H4zM4 6l8 7 8-7',
  actualizar: 'M19.5 9.5A8 8 0 0 0 5.2 7.8L4 9.5M4 5v4.5h4.5M4.5 14.5a8 8 0 0 0 14.3 1.7l1.2-1.7M20 19v-4.5h-4.5',
  ayuda: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.7M12 17h.01',
  problema: 'M4 5h16v11H8l-4 4zM12 8v3M12 13.5h.01',
  abrir: 'm6 9 6 6 6-6',
  volver: 'm15 6-6 6 6 6',
  fuera: 'M8 6h10v10M18 6 6 18',
};
// por impuesto: cada grupo, sus pantallas. [clave, texto, tipo]: vista (pantalla propia), flujo (preguntas) o accion. Lo nuevo de un impuesto va dentro de
// su pantalla, en una parte más: el menú tiene que caber entero en la ventana más baja (tests/test_ventana.py)
const MENU = [
  ['', [['inicio', 'Inicio', 'vista']]],
  ['SII', [['descargar', 'Descargar de Hacienda', 'vista'], ['comparar', 'Comparar con mi contabilidad', 'vista'], ['intragrupo', 'Cruce intragrupo', 'vista'],
           ['datos', 'Datos descargados', 'vista'], ['estadisticas', 'Estadísticas', 'vista'], ['sanciones', 'Sanciones', 'vista'], ['sociedades', 'Sociedades y certificados', 'vista']]],
  ['IVA', [['iva', 'IVA del mes', 'vista'], ['equivalencias', 'Equivalencias', 'vista']]],
  ['Declaraciones informativas', [['m349', 'El 349', 'vista'], ['cartas', 'El 347', 'vista']]],
  ['Programa', [['carpeta', 'Abrir la carpeta', 'accion'], ['configurar', 'Configuración', 'vista'], ['actualizar', 'Actualizar', 'vista'], ['ayuda', 'Ayuda', 'vista'],
                ['problema', 'Enviar un problema', 'flujo']]],
];
const TITULOS = {
  inicio: ['Inicio', 'Cómo está el SII de tus sociedades y qué hay que revisar'],
  descargar: ['Descargar de Hacienda', 'Pide a la AEAT los meses pendientes de todas tus sociedades o de las que elijas'],
  comparar: ['Comparar con mi contabilidad', 'Cruza el SII con tu libro de IVA y te dice qué revisar'],
  intragrupo: ['Cruce intragrupo', 'Lo que cada sociedad emitió a otra del grupo frente a lo que la otra tiene recibido'],
  datos: ['Datos descargados', 'Las facturas que Hacienda tiene en el SII. Fíltralas y sácalas a Excel para una auditoría o una inspección'],
  estadisticas: ['Estadísticas', 'Según el SII: el IVA de cada mes, los plazos de envío, clientes y proveedores, y el estado en la AEAT'],
  sanciones: ['Sanciones', 'Lo que puede costar enviar tarde al SII: cuánto, por qué facturas y qué puedes hacer'],
  iva: ['IVA del mes', 'El IVA de cada sociedad según tu libro, casilla a casilla y comprobado con el SII'],
  m349: ['El 349', 'Las ventas y las compras con otros países de la UE en cada trimestre, desde tu libro de IVA. Estar en el SII no libra de presentarlo'],
  equivalencias: ['Equivalencias', 'Cómo llama tu programa contable a cada cosa y qué es para Control SII. Se dice una vez y vale para todos los meses'],
  cartas: ['El 347', 'Qué clientes y proveedores declararía cada sociedad si tuviera que presentarlo, y las respuestas a quien te pide confirmar importes'],
  sociedades: ['Sociedades y certificados', 'Qué certificado usa cada sociedad, hasta cuándo vale y cómo fue su última descarga'],
  configurar: ['Configuración', 'Cómo está configurado Control SII en este ordenador. Cambia solo lo que necesites'],
  actualizar: ['Actualizar', 'La versión que tienes y si hay una nueva'],
  ayuda: ['Ayuda', 'Cómo funciona el programa y qué dicen las normas del SII, del IVA, del 349 y del 347'],
  problema: ['Enviar un problema', 'Prepara un correo con un informe del fallo, para que lo envíes tú'],
};
const ESTADOS = {  // estado del motor -> [texto, clase del punto]
  'OK': ['Correcta', 'p-ok'], 'NO ESTA EN EL SII': ['Fuera del SII', 'p-gris'], 'CON ERRORES': ['Con avisos', 'p-aviso'],
  'ERROR': ['Con error', 'p-mal'], 'SIN CERTIFICADO': ['Sin certificado', 'p-mal'],
  'SIN CONEXION': ['Sin conexión', 'p-mal'], 'NO DESCARGADA': ['Sin descargar', 'p-gris'],
  'SIN TERMINAR': ['Sin terminar', 'p-aviso'],  // la descarga se cortó mientras iba por ella
};
const TIPOS_COMP = [  // [clave del resumen, texto, clase]
  ['fuera_de_plazo', 'Fuera de plazo', 'p-mal'], ['importe_distinto', 'Importe distinto', 'p-aviso'],
  ['pendientes_en_plazo', 'Pendiente en plazo', 'p-curso'], ['solo_en_sii', 'Solo en el SII', 'p-gris'],
  ['proveedores_no_tenemos', 'Proveedor que no tenemos', 'p-prov'],
];
const TIPOS_INTRA = [
  ['Importe distinto', 'p-aviso'], ['Solo emitida', 'p-mal'], ['Solo recibida', 'p-prov'], ['Número distinto', 'p-curso'],
  ['Fecha distinta', 'p-gris'],
];

const estado = {
  vista: 'inicio', datos: null, panel: null,
  descarga: descargaNueva(false),
  elegir: { modo: 'todas', marcadas: new Set() },  // qué sociedades descargar: todas o las marcadas (por NIF)
  flujo: null,  // {clave, html, spec, fin, ocupado}
  opciones: null,  // sociedades y fechas propuestas
  df: null, dr: null, dcargando: false, dexportando: false, ddesglose: false, davisos: [],  // datos descargados
  intra: { desde: '', hasta: '', r: null, filtro: 'todas', cargando: false, todas: false },
  comp: null, compFiltro: 'todas', compBusca: '',  // la última comparación, qué facturas se ven y lo buscado
  compTocadas: new Set(),  // las que se han marcado o desmarcado en la lista que se ve: siguen a la vista hasta que cambie
  compNota: null, compConfirma: null,  // la factura cuya nota se escribe; al marcar toda la lista, la nota para todas
  // el IVA: el mes, qué pantalla (mes, sociedad o presentar), lo que lleva cada una y la fila con las facturas a la vista
  iva: { mes: null, n: 0, r: null, que: 'mes', nif: null, ficha: null, abierta: null, facturas: null, ajuste: null, pend: null, grupo: null, difs: false, pres: null, atras: [], hoja: 'presentado', todas: false },
  // el 349: el trimestre, la sociedad que se ve con su 349, la fila con las facturas a la vista, lo que se escribe y lo que se acaba de leer
  ue: { trimestre: null, n: 0, r: null, que: 'trimestre', nif: null, periodo: null, ficha: null, abierta: null, facturas: null, escribe: null, contacto: null, lectura: null, ocupado: '' },
  // las equivalencias: qué programa y qué parte se ven, desde dónde se ha llegado y lo que se está cambiando (v: lo elegido y sin guardar)
  eq: { n: 0, r: null, id: null, firma: null, que: null, desde: '', pide: null, editar: null, v: {}, cambia: null, elegidos: {}, nombre: null, todos: false, guardando: false },
  // el 347: la parte que se ve, el año, sus peticiones, cuáles se ven, qué pantalla (lista, nueva o ficha) y lo que lleva cada una. En dec, lo que
  // declararía cada sociedad: los filtros, la línea abierta y sus facturas
  r347: { parte: 'declarar', pide: null, dec: { n: 0, r: null, f: { nif: '', libro: '', ver: '', busca: '', aviso: '' }, abierta: null, facturas: null, todas: false, ocupado: '' },
    anio: 0, r: null, filtro: 'todas', que: 'lista', nueva: null, ficha: null, todas: false, adjuntar: false, firma: null, borrar: false, lote: null, contestando: false },
  ultimo: null,
  socs: null,
  est: { f: null, r: null, cargando: false },  // estadísticas
  // sanciones: la parte que se ve, el año, la sociedad y el trimestre elegidos con sus facturas, el caso que se prueba y la que ha llegado
  san: { n: 0, r: null, parte: 'importes', anio: null, celda: null, f: null, todas: false, vista: false, caso: { nif: '', importe: '', r: null }, llega: { que: 'resolucion', dia: '', importe: '', r: null } },
  // grupos de temas (ayuda.guia), las partes, la que se ve, el tema abierto en cada una, las preguntas desplegadas y lo buscado
  ayuda: { g: null, partes: [], parte: 'programa', tema: { programa: 'que-hace', sii: 'sii-quien' }, abiertas: new Set(), busca: '' },
  conf: null, confPide: null,  // la configuración: cómo está, el apartado que se cambia o el asistente de la primera vez (confNueva); y el que se pide desde otra pantalla
  nueva: null, nuevaOculta: false,  // versión nueva en GitHub
  act: { mirando: false, r: null, cuando: 0 },  // Ajustes > Actualizar: lo que contestó GitHub la última vez que se miró a mano
};

// ------------------------------------------------------------------ avisos
let reloj;
cs.aviso = (texto) => {
  const a = $('#aviso'); a.textContent = texto; a.classList.add('visible');
  clearTimeout(reloj); reloj = setTimeout(() => a.classList.remove('visible'), 6000);
};

// ------------------------------------------------------------------ menú
const EN_BETA = new Set(['iva', 'm349', 'cartas', 'equivalencias']);  // pantallas en desarrollo: lo dicen en el menú y en su título
const beta = (texto = 'Beta') => el('span', { class: 'beta', title: 'En desarrollo: revisa lo que salga antes de usarlo', text: texto });
const SOLO_DESCARGA = new Set(['descargar', 'iva', 'm349', 'equivalencias']);  // lo que no hace un ordenador de consulta
const consulta = () => !!(estado.datos && estado.datos.modo === 'consulta');

function pintarMenu() {
  const caja = $('#opciones'), foco = caja.contains(document.activeElement) ? document.activeElement.dataset.clave : ''; caja.replaceChildren();
  if (consulta()) caja.append(el('div', { class: 'modo-equipo' }, el('strong', { text: 'Modo consulta' }),
    el('span', { text: 'Descarga ' + estado.datos.equipo.quien })));
  for (const [grupo, todas] of MENU) {
    const items = todas.filter(([clave]) => !consulta() || !SOLO_DESCARGA.has(clave));
    if (!items.length) continue;
    const g = el('div', grupo ? { role: 'group', 'aria-label': grupo } : {}, grupo ? el('div', { class: 'grupo', 'aria-hidden': 'true', text: grupo }) : null);
    caja.append(g);
    for (const [clave, texto, tipo] of items) {
      const actual = estado.vista === clave || (estado.vista === 'flujo' && estado.flujo && estado.flujo.clave === clave);
      const nueva = clave === 'actualizar' && estado.nueva ? estado.nueva.version : '';
      g.append(el('button', { class: 'opcion', 'data-clave': clave, 'aria-current': actual ? 'page' : 'false',
        'aria-label': nueva ? texto + ': hay una versión nueva, la ' + nueva : null, onclick: () => ir(clave, tipo) }, svg(ICONOS[clave]), texto,
      EN_BETA.has(clave) ? beta() : null, nueva ? el('span', { class: 'beta nueva', title: 'Hay una versión nueva', text: nueva }) : null));
    }
  }
  marcaDescarga();
  marcaFlujo();
  encajarMenu();
  const b = foco && caja.querySelector('[data-clave="' + foco + '"]');  // quien recorre el menú con el teclado no pierde el sitio
  if (b) b.focus({ preventScroll: true });
}

// si el menú no cabe a lo alto, se junta: primero un poco y, si no basta, más. Así se ven todas las opciones y el pie sin bajar
function encajarMenu() {
  const m = $('.menu');
  m.classList.remove('junto', 'muy-junto');
  for (const c of ['junto', 'muy-junto']) if (m.scrollHeight > m.clientHeight) m.classList.add(c);
}

// un flujo que sigue trabajando mientras se mira otra pantalla: su opción del menú lleva el punto que late
function marcaFlujo() {
  for (const m of document.querySelectorAll('.opcion .en-flujo')) m.remove();
  const f = estado.flujo;
  if (!f || f.fin || estado.vista === 'flujo') return;
  const b = document.querySelector('.opcion[data-clave="' + f.clave + '"]');
  if (b) b.append(el('span', { class: 'en-curso en-flujo', title: 'Sigue trabajando' }, puntoVivo()));
}

// mientras descarga, «Descargar de Hacienda» lleva un punto que late y por qué sociedad va, en cualquier pantalla.
// Se pone al día en su sitio: rehacer el menú a cada aviso le quitaría el foco a quien lo recorre con el teclado
function marcaDescarga() {
  const b = document.querySelector('.opcion[data-clave="descargar"]');
  if (!b) return;
  const d = estado.descarga;
  let m = b.querySelector('.en-curso');
  if (!d.corriendo) {
    if (m) { m.remove(); b.removeAttribute('aria-label'); }
    return;
  }
  if (!m) { m = el('span', { class: 'en-curso' }, puntoVivo(), el('span', { class: 'm' })); b.append(m); }
  const va = d.consolidando ? d.hechas : d.i;
  m.lastChild.textContent = d.n && va ? va + '/' + d.n : '';
  b.setAttribute('aria-label', 'Descargar de Hacienda: descarga en marcha' + (d.n && va ? ', sociedad ' + va + ' de ' + d.n : ''));
}

async function ir(clave, tipo) {
  if (tipo === 'accion') {
    const ok = await api().abrir_carpeta();
    cs.aviso(ok ? 'Abierta en el Explorador de Windows' : 'La carpeta aún no existe: configura Control SII primero');
    return;
  }
  const f = estado.flujo;
  if (f && !f.fin && f.clave !== clave) {
    if (f.spec && !f.ocupado) {
      // esperando una respuesta: irse a otra pantalla es cancelarlo, como Esc (lo que ya estuviera guardado se mantiene)
      f.ocupado = true;
      await api().cancelar(true);
      estado.flujo = null;
      cs.aviso('«' + TITULOS[f.clave][0] + '» cancelado');
    } else if (tipo === 'flujo') {  // trabajando, y se pide otro: solo uno a la vez
      cs.aviso('«' + TITULOS[f.clave][0] + '» sigue trabajando: cuando termine podrás abrir «' + TITULOS[clave][0] + '»');
      return;
    }
    // trabajando y se va a otra pantalla: sigue por detrás; su opción del menú lleva un punto y el resultado espera allí
  }
  if (estado.flujo && estado.flujo.clave === clave && !estado.flujo.fin) { estado.vista = 'flujo'; pintar(); return; }
  if (tipo === 'flujo') {
    const r = await api().flujo(clave);
    if (!r.ok) { cs.aviso(r.mensaje); return; }
    estado.flujo = { clave, html: '', spec: null, fin: null, ocupado: true };
    estado.vista = 'flujo';
  } else {
    estado.flujo = estado.flujo && estado.flujo.fin ? null : estado.flujo;
    estado.vista = clave;
    if (clave === 'inicio') cargarInicio();
    if (clave === 'descargar') cargarUltimo();
    if (clave === 'datos') prepararDatos();
    if (clave === 'estadisticas') prepararEst();
    if (clave === 'sanciones') { Object.assign(estado.san, { parte: 'importes', f: null, todas: false }); cargarSan(); prepararAyuda(); }
    if (clave === 'ayuda') prepararAyuda();
    if (clave === 'intragrupo') prepararIntra();
    if (clave === 'comparar') cargarComparacion();
    if (clave === 'iva') { Object.assign(estado.iva, { que: 'mes', ficha: null, grupo: null, atras: [] }); cargarIva(); }
    if (clave === 'm349') { Object.assign(estado.ue, VACIO_349(), { contacto: null, lectura: null }); cargar349(); }
    if (clave === 'equivalencias') { limpiaEq(); Object.assign(estado.eq, { r: null, id: null, que: null, desde: '' }, estado.eq.pide, { pide: null }); cargarEq(); }
    if (clave === 'cartas') { const R = estado.r347; Object.assign(R, { que: 'lista', nueva: null, ficha: null, parte: R.pide || 'declarar', pide: null }); carga347(); }
    if (clave === 'sociedades' && !estado.socs) cargarSociedades();
    if (clave === 'configurar') { const que = estado.confPide; estado.confPide = null; prepararConfig(que); }
    if (clave === 'actualizar') mirarVersion();
  }
  pintar();
  $('#contenido').focus();
}

// la configuración, abierta por uno de sus apartados
const configurar = (que) => { estado.confPide = que; ir('configurar', 'vista'); };

// ------------------------------------------------------------------ piezas comunes
function cabecera(clave, accion) {
  const [t, s] = TITULOS[clave] || [clave, ''];
  return el('div', { class: 'cabecera' + (clave === 'inicio' ? ' cabecera-inicio' : '') },
    el('div', {}, el('h1', { text: t }), el('p', { class: 'sub', text: s })), accion);
}

// al rehacer la pantalla, el foco vuelve a lo mismo que lo tenía: quien va con el teclado no pierde el sitio
const CON_FOCO = ['parte', 'dec', 'linea', 'conf', 'soc'];
function pintar() {
  pintarMenu();
  const c = $('#contenido'), a = document.activeElement, k = c.contains(a) ? CON_FOCO.find((x) => a.dataset[x] !== undefined) : '', foco = k ? '[data-' + k + '="' + CSS.escape(a.dataset[k]) + '"]' : '';
  c.replaceChildren();
  const v = estado.vista;
  const vistas = { inicio: vistaInicio, descargar: vistaDescarga, datos: vistaDatos, estadisticas: vistaEst, comparar: vistaComparar,
    intragrupo: vistaIntra, sociedades: vistaSociedades, ayuda: vistaAyuda, sanciones: vistaSan, actualizar: vistaActualizar };
  if (estado.nueva && !estado.nuevaOculta && v !== 'actualizar') c.append(avisoVersion());  // esa pantalla ya lo lleva
  if (v === 'flujo') c.append(cabecera(estado.flujo.clave), vistaFlujo());
  else if (v === 'iva') c.append(...vistaIva());  // cada una de sus pantallas lleva su propio título
  else if (v === 'm349') c.append(...vista349());
  else if (v === 'equivalencias') c.append(...vistaEquivalencias().filter(Boolean));
  else if (v === 'cartas') c.append(...vista347());
  else if (v === 'configurar') c.append(...vistaConfig());
  else if (vistas[v]) c.append(cabecera(v, v === 'inicio' ? accionInicio() : v === 'sanciones' ? accionSan() : null), vistas[v]());
  const b = foco && c.querySelector(foco);
  if (b) b.focus({ preventScroll: true });
}

// ------------------------------------------------------------------ versión nueva
const CADA_VERSION = 4 * 60 * 60 * 1000;  // con la ventana abierta, se vuelve a mirar cada 4 horas

async function buscarVersion() {
  if (estado.nueva) return;  // ya se ha avisado (aunque se haya dejado para «Más tarde»)
  try {
    const r = await api().actualizacion();
    if (r.hay) { estado.nueva = r; pintar(); }
  } catch (e) { /* sin conexión o sin respuesta: se mirará la próxima vez */ }
}

// a mano, desde Ajustes: al entrar, si no se acaba de mirar, y con su botón, siempre
async function mirarVersion(siempre) {
  const a = estado.act;
  if (a.mirando || estado.actualizando === 'preparando' || (!siempre && a.r && Date.now() - a.cuando < 60000)) return;
  a.mirando = true;
  if (siempre) pintar();
  let r;
  try { r = await api().actualizacion(true); } catch (e) { r = { hay: false, motivo: 'sin respuesta', notas: [] }; }
  Object.assign(a, { mirando: false, r, cuando: Date.now() });
  if (!r.motivo) estado.nueva = r.hay ? r : null;  // si no se ha podido mirar, vale lo que ya se supiera
  if (estado.vista !== 'actualizar') { pintarMenu(); return; }
  const dentro = document.activeElement === document.body || $('#contenido').contains(document.activeElement);
  pintar();
  if (dentro) $('#contenido').focus();  // quien va con el teclado sigue en la página, no al principio de todo
}

function vistaActualizar() {
  const { mirando, r, cuando } = estado.act;
  if (estado.nueva) return avisoVersion();
  if (mirando || !r) return cargando('Comprobando si hay una versión nueva…');
  const tengo = r.actual || (estado.datos || {}).version;
  const [clase, titulo, detalle] = r.motivo === 'desactivado'
    ? ['p-gris', 'Este ordenador no busca versiones nuevas', 'Tienes la ' + tengo + '. Lo ha desactivado quien lo administra, con la variable CONTROLSII_SIN_ACTUALIZAR.']
    : r.motivo ? ['p-aviso', 'No se ha podido comprobar si hay una versión nueva', 'Tienes la ' + tengo + '. Las versiones se publican en GitHub y no ha contestado: mira si tienes internet.']
      : ['p-ok', 'Tienes la última versión', 'La ' + tengo + ', comprobado a las ' + hhmm(cuando) + '.'];
  return el('div', { class: 'pila' }, el('section', { class: 'tarjeta pila', role: 'status' },
    el('div', { class: 'cab-tarjeta' }, el('div', { class: 'version-que' }, punto(clase), el('div', {}, el('h2', { text: titulo }), el('div', { class: 'nota', text: detalle }))),
      r.motivo === 'desactivado' ? null : el('button', { class: 'btn2', onclick: () => mirarVersion(true) }, r.motivo ? 'Volver a intentarlo' : 'Comprobar otra vez')),
    r.notas.length ? el('div', { class: 'pila-8' }, el('h3', { text: 'Lo que trajo la ' + tengo }), el('ul', { class: 'notas-version' }, ...r.notas.map((x) => el('li', { text: x })))) : null),
  r.motivo === 'desactivado' ? null : el('div', { class: 'nota', text: 'Control SII lo comprueba solo al abrirse y cada 4 horas. Cuando hay una versión nueva, te avisa arriba.' }));
}

function avisoVersion() {
  const n = estado.nueva, act = estado.actualizando;
  const preparando = act === 'preparando';
  let pie;
  if (preparando) {
    pie = el('div', { class: 'pila' },
      el('div', { class: 'nota', text: 'Preparando la actualización: en unos segundos se abre su ventana y esta se cierra.' }),
      el('div', { class: 'barra-fondo' }, el('div', { class: 'barra indeterminada' })));
  } else if (act && act.mensaje) {
    pie = el('div', { class: 'pila' }, el('div', { class: 'texto-mal', role: 'alert', text: act.mensaje }),
      act.consola ? el('div', { class: 'botones' },
        el('button', { class: 'btn2', onclick: actualizarConsola }, 'Actualizar con la consola')) : null);
  } else {
    pie = el('div', { class: 'nota', text: 'Se abre una ventana con el progreso, esta se cierra y Control SII se vuelve a abrir solo con la versión nueva. Tu configuración y tus datos no cambian.' });
  }
  return el('section', { class: 'tarjeta pila aviso-version', 'aria-label': 'Versión nueva' },
    el('div', { class: 'botones', style: 'justify-content: space-between' },
      el('div', {}, el('strong', { text: 'Hay una versión nueva de Control SII: ' }), el('span', { class: 'm', text: n.version }),
        el('span', { class: 'nota', text: ' · tienes la ' + n.actual })),
      el('div', { class: 'botones' },
        el('button', { class: 'btn', onclick: actualizarAhora, disabled: preparando }, preparando ? 'Preparando…' : 'Actualizar ahora'),
        estado.vista === 'actualizar' ? null : el('button', { class: 'btn2', disabled: preparando, title: 'La tienes en Ajustes, en «Actualizar»',
          onclick: () => { estado.nuevaOculta = true; estado.actualizando = null; pintar(); } }, 'Más tarde'))),
    n.notas.length ? el('ul', { class: 'notas-version' }, ...n.notas.map((x) => el('li', { text: x }))) : null,
    pie);
}

async function actualizarAhora() {
  estado.actualizando = 'preparando'; pintar();
  const r = await api().actualizar();
  if (r.ok) return;  // esta ventana se cierra sola en cuanto se ve la de la actualización
  estado.actualizando = { mensaje: r.mensaje, consola: !!r.consola }; pintar();
}

async function actualizarConsola() {
  const r = await api().actualizar_consola();
  if (!r.ok) { cs.aviso(r.mensaje); return; }
  cs.aviso('Abriendo el instalador en una consola…');
}

function cargando(texto) {
  return el('div', { class: 'tarjeta pila' }, el('div', { text: texto }),
    el('div', { class: 'barra-fondo' }, el('div', { class: 'barra indeterminada' })));
}

function campo(props) { return el('input', Object.assign({ class: 'campo' }, props)); }
// un mes o un año de un filtro (f), 'desde' o 'hasta'
const campoPeriodo = (f, cual, alPulsar, mas) => campo(Object.assign({ value: f[cual], class: 'campo m', style: 'width: 120px', 'aria-label': mayuscula(cual),
  oninput: (ev) => { f[cual] = ev.target.value; }, onkeydown: alPulsar }, mas));
const opcionesSociedad = (o, nif) => [el('option', { value: '', text: 'Todas las sociedades' }), ...o.sociedades.map((s) => el('option', { value: s.nif, text: s.nombre, selected: nif === s.nif }))];
// los botones de lo que se escribe en una pantalla; donde: su estado, que guarda lo escrito en «que»
const guardarOCancelar = (donde, que, guardar) => el('div', { class: 'botones' }, el('button', { class: 'btn', disabled: !!donde.ocupado, onclick: guardar }, 'Guardar'),
  el('button', { class: 'btn2', onclick: () => { donde[que] = null; pintar(); } }, 'Cancelar'));

// algo que tarda o cambia lo guardado: mientras, los botones de esa pantalla no responden (donde: su estado). Devuelve la respuesta, o null si no se ha hecho
async function pedir(donde, que, pide) {
  if (donde.ocupado) return null;
  donde.ocupado = que; pintar();
  const r = await pide().catch(() => ({ ok: false, mensaje: 'Algo ha fallado y no se ha hecho. Cuéntamelo con «Enviar un problema»' }));
  donde.ocupado = '';
  if (r.ok) return r;
  cs.aviso(r.mensaje); pintar();
  return null;
}

// lo que se acaba de leer de los PDF de la AEAT: de qué meses o trimestres era y qué ficheros no han valido
function lecturaPdf(donde, lineas) {
  const l = donde.lectura;
  return el('section', { class: 'tarjeta pila-8', 'aria-live': 'polite' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: l.leidos.length ? varios(l.leidos.length, 'PDF leído', 'PDF leídos') : 'No se ha podido leer ningún PDF' }),
    el('button', { class: 'enlace', onclick: () => { donde.lectura = null; pintar(); } }, 'Cerrar')),
    ...lineas.map((texto) => el('div', { class: 'explica' }, punto('p-ok'), el('div', { text: texto }))),
    ...l.mal.map((x) => el('div', { class: 'explica' }, punto('p-mal'), el('div', { class: 'explica-texto' }, el('div', { text: x.fichero }), el('div', { class: 'nota', text: x.motivo })))));
}

// lo que enseñan las pantallas sale de lo descargado y de la configuración: cuando cambian se olvida, y cada una lo vuelve a pedir al entrar
function olvidarDescargado() {
  Object.assign(estado, { socs: null, dr: null });
  estado.est.r = estado.intra.r = estado.r347.r = estado.r347.dec.r = null;
}
function olvidarTodo() {
  olvidarDescargado();
  Object.assign(estado, { opciones: null, df: null, comp: null, panel: null, ultimo: null });
  Object.assign(estado.intra, { desde: '', hasta: '' });
  estado.est.f = estado.ayuda.g = null;
}

// barra apilada + leyenda que filtra. tipos: [[clave, texto, clase]], cuenta: {clave: n}. aparte: [clave, texto, n], un
// filtro más que no entra en la barra ni en «Todas»
// aparte: las que no hay que revisar, que no van en la barra ni en el total: [clave, texto, cuántas, icono, clase del icono, qué son]
function barraYLeyenda(tipos, cuenta, filtro, alElegir, aparte = []) {
  const total = tipos.reduce((a, [k]) => a + (cuenta[k] || 0), 0);
  const barra = el('div', { class: 'apilada', role: 'img', 'aria-label': tipos.filter(([k]) => cuenta[k]).map(([k, t]) => cuenta[k] + ' ' + t.toLowerCase()).join(', ') },
    ...tipos.filter(([k]) => cuenta[k]).map(([k, , clase]) => el('span', { class: 'tramo ' + clase + (filtro !== 'todas' && filtro !== k ? ' apagado' : ''), style: 'flex: ' + cuenta[k] + ' 1 0' })));
  const ley = el('div', { class: 'leyenda-filtro', role: 'group', 'aria-label': 'Filtrar' },
    el('button', { class: 'ley', 'aria-pressed': filtro === 'todas' ? 'true' : 'false', onclick: () => alElegir('todas') }, 'Todas ', el('span', { class: 'm cuenta', text: ent(total) })),
    ...tipos.map(([k, t, clase]) => el('button', { class: 'ley', disabled: !cuenta[k], 'aria-pressed': filtro === k ? 'true' : 'false', onclick: () => alElegir(k) },
      punto(clase), t + ' ', el('span', { class: 'm cuenta', text: ent(cuenta[k] || 0) }))),
    ...aparte.map(([k, t, n, icono, clase, que]) => el('button', { class: 'ley', title: que, 'aria-pressed': filtro === k ? 'true' : 'false', onclick: () => alElegir(k) },
      el('span', { class: clase }, svg(icono, 14)), t + ' ', el('span', { class: 'm cuenta', text: ent(n) }))));
  return [total ? barra : null, ley];
}

// ------------------------------------------------------------------ inicio
// Primero lo que ya se sabe (los meses descargados), después las cifras y lo que hay que revisar (panel) y, lo último,
// los certificados, que los lee Windows y tarda un par de segundos. Lo que aún no ha llegado se ve como «…»
let vezPanel = 0;
async function cargarInicio() {
  estado.datos = await api().inicio();
  $('#version').textContent = 'Versión ' + estado.datos.version;
  pintarMenu();  // el modo de este ordenador (descarga o consulta) cambia el menú
  if (estado.vista === 'inicio') pintar();
  if (!estado.datos.configurado) return;
  const vez = ++vezPanel;
  const p = await api().panel();
  if (vez !== vezPanel) return;  // mientras tanto se ha pedido otro: vale el último
  estado.panel = p;
  if (estado.vista === 'inicio') pintar();
  if (!estado.socs) {
    const s = await api().sociedades();
    if (vez !== vezPanel) return;
    estado.socs = s;
    if (estado.vista === 'inicio' || estado.vista === 'sociedades') pintar();
  }
}

const MES_LARGO = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const mesLargo = (p) => MES_LARGO[Number(p.slice(5)) - 1] + ' de ' + p.slice(0, 4);  // '2026/11' -> 'noviembre de 2026'
const varios = (n, uno, mas) => ent(n) + ' ' + (n === 1 ? uno : mas);
const hace = (dias) => (dias === null || dias === undefined ? '–' : dias <= 0 ? 'Hoy' : dias === 1 ? 'Ayer' : 'Hace ' + dias + ' días');

// de una cifra del Inicio a sus facturas, en «Datos descargados»
function verFacturas(filtro) {
  const p = estado.panel || {};
  estado.df = Object.assign({ libro: 'ambos', nif: '', por: 'periodo', desde: p.desde, hasta: p.hasta, busca: '', ver: '' }, filtro);
  estado.dr = null; estado.davisos = [];
  ir('datos', 'vista');
}

// el botón de la cabecera: siempre a la vista, menos donde no toca descargar
function accionInicio() {
  const d = estado.datos;
  if (!d || !d.configurado || d.modo === 'consulta' || d.aviso) return null;
  return el('button', { class: 'btn', onclick: () => { ir('descargar', 'vista'); empezarDescarga(); } },
    estado.descarga.corriendo ? 'Ver la descarga en marcha' : 'Descargar lo pendiente');
}

function vistaInicio() {
  const d = estado.datos, p = estado.panel;
  if (!d) return cargando('Leyendo lo descargado…');
  if (!d.configurado) {
    return el('div', { class: 'tarjeta pila' }, el('h2', { text: 'Aún no está configurado' }),
      el('div', { text: 'Elige la carpeta de datos y tus sociedades para empezar.' }),
      el('div', {}, el('button', { class: 'btn', onclick: () => ir('configurar', 'vista') }, 'Configurar Control SII')));
  }
  return el('div', { class: 'inicio' }, ...avisosInicio(d), kpisInicio(d, p),
    el('div', { class: 'inicio-dos' }, tarjetaRevisar(p), tarjetaIvaInicio(p)),
    tarjetaSociedades(d, p),
    p && !p.vacio ? el('div', { class: 'inicio-dos al-reves' }, tarjetaCuadre(p), tarjetaContabilidad(p.comparacion)) : null);
}

// la carpeta del equipo no está, hay una descarga en marcha (la de esta ventana, la de otro ordenador o la automática de
// este), este ordenador solo consulta o ha tomado el relevo otro
function avisosInicio(d) {
  const avisos = [], dd = estado.descarga;
  if (d.error_equipo) avisos.push(el('div', { class: 'tarjeta' }, punto('p-mal'), d.error_equipo));
  if (d.aviso) {
    avisos.push(el('div', { class: 'tarjeta pila' }, el('div', {}, punto('p-aviso'), d.aviso),
      el('div', { class: 'botones' }, el('button', { class: 'btn2', onclick: pasarAConsulta }, 'Pasar a solo consultar'),
        el('button', { class: 'btn2', onclick: () => ir('configurar', 'vista') }, 'Volver a descargar desde este'))));
  }
  if (d.descargando && d.descargando.ventana) {  // la de esta ventana
    avisos.push(el('div', { class: 'tarjeta' }, puntoVivo(), dd.corriendo
      ? ['Descarga en marcha desde las ' + hhmm(dd.inicio) + ' · lleva ', cronometro(dd.inicio, '', 'cifra'), '. Lo que ves se pondrá al día al terminar.']
      : 'Descarga en marcha. Lo que ves se pondrá al día al terminar.'));
  } else if (d.descargando) avisos.push(el('div', { class: 'tarjeta' }, punto('p-curso'), (d.descargando.propia
    ? 'La descarga automática está en marcha en este ordenador desde las ' + d.descargando.desde
    : 'Descargando ahora: ' + d.descargando.quien + ', desde las ' + d.descargando.desde) + '. Lo que ves se pondrá al día al terminar.'));
  return avisos;
}

function kpisInicio(d, p) {
  const u = d.ultima, eq = d.modo === 'consulta' ? d.equipo : null;
  const dentro = d.tiras.filter((t) => t.celdas[0].estado !== 'fuera'), atras = dentro.filter((t) => t.faltan || !t.periodo);
  const cuando = eq ? (d.proxima ? 'La próxima, ' + d.proxima : 'La hace ' + eq.quien) : el('button', { class: 'enlace', onclick: () => configurar('automatica') }, d.proxima ? 'La próxima, ' + d.proxima : 'La automática está desactivada');
  const hay = p && !p.vacio, sin = p ? '–' : '…';  // «…»: aún no se sabe; «–»: no hay facturas
  return el('div', { class: 'kpis' },
    kpi('Última descarga', u ? hace(d.dias_ultima) : 'Ninguna',
      u ? u.fecha + (u.nuevas ? ' · ' + varios(u.nuevas, 'factura nueva', 'facturas nuevas') : '') : null, cuando),
    kpi('Sociedades al día', dentro.length - atras.length + ' de ' + dentro.length, 'Con todo hasta ' + mesLargo(d.cerrable),
      !atras.length ? null : atras.length === 1 ? 'Falta ' + atras[0].nombre : 'Faltan ' + atras.length),
    kpi(hay ? 'Resultado del IVA de ' + p.mes : 'Resultado del IVA', hay ? eur(p.iva.ultimo) : sin,
      hay && p.iva.anterior !== null ? 'En ' + p.iva.mes_anterior + ', ' + eur(p.iva.anterior) : null,
      hay && atras.length ? 'Sin cerrar en ' + (atras.length === 1 ? 'una sociedad' : atras.length + ' sociedades') : null),
    kpi('Enviadas al SII en plazo', hay ? pct(p.plazos.pct) : sin,
      hay ? (p.plazos.fuera ? ent(p.plazos.fuera) + ' de ' + ent(p.plazos.total) + ' fuera de plazo' : 'Ninguna fuera de plazo') : null,
      hay && p.plazos.sancion ? el('button', { class: 'enlace', onclick: () => ir('sanciones', 'vista') }, 'Posible sanción en ' + p.plazos.anio + ': ' + eur(p.plazos.sancion)) : null));
}

// ---- lo que hay que revisar: cada línea lleva a donde se ve
const FLECHA = 'M9 6l6 6-6 6';
const VISTO = 'M5 12.5l4.5 4.5L19 7.5';
const EXCLUIDO = 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M5.7 5.7l12.6 12.6';
const revisadasDe = (c) => Object.values((c && c.revisadas) || {}).reduce((a, n) => a + n, 0);
const PESO = { 'p-mal': 0, 'p-aviso': 1, 'p-curso': 2, 'p-gris': 3 };
function revisarCertificados() {
  // las que están fuera del SII no lo necesitan
  const fuera = new Set(estado.datos.tiras.filter((t) => t.celdas[0].estado === 'fuera').map((t) => t.nif));
  const socs = estado.socs && estado.socs.ok ? estado.socs.filas.filter((s) => !fuera.has(s.nif)) : [];
  const con = (estados) => socs.filter((s) => estados.includes(s.cert.estado));
  const linea = (xs, clase, uno, mas) => (!xs.length ? [] : [{ clase, ir: 'sociedades',
    texto: xs.length === 1 ? uno : xs.length + ' ' + mas,
    detalle: xs.map((s) => s.nombre + (s.cert.hasta ? ' (' + s.cert.hasta + ')' : '')).join(', ') }]);
  return [...linea(con(['sin', 'caducado']), 'p-mal', 'Una sociedad sin certificado vigente', 'sociedades sin certificado vigente'),
    ...linea(con(['caduca']), 'p-aviso', 'Un certificado caduca en menos de un mes', 'certificados caducan en menos de un mes'),
    ...linea(con(['dudoso']), 'p-aviso', 'Un certificado que Windows no da por bueno', 'certificados que Windows no da por buenos')];
}

function irARevisar(x) {
  if (x.ir === 'datos') { verFacturas({ ver: x.filtro, libro: x.libro || 'ambos', ...x.fechas }); return; }
  if (x.ir === 'comparar') { estado.compFiltro = x.filtro || 'todas'; estado.compBusca = ''; }
  if (x.ir === 'cartas') estado.r347.pide = 'respuestas';
  ir(x.ir, 'vista');
}

function tarjetaRevisar(p) {
  const partes = [];
  if (!p) partes.push(el('div', { class: 'nota', text: 'Revisando lo descargado…' }));
  else {
    const xs = [...revisarCertificados(), ...p.revisar].sort((a, b) => PESO[a.clase] - PESO[b.clase]);
    if (!xs.length && !estado.socs) {  // hasta tener los certificados no se puede decir que no hay nada
      partes.push(el('div', { class: 'nota', text: 'Revisando los certificados…' }));
    } else if (!xs.length && p.error) {
      partes.push(el('div', { class: 'nota', text: 'No se han podido revisar las facturas descargadas' }));
    } else if (!xs.length) {  // solo si también se ha comparado con la contabilidad: si no, la lista lo dice
      partes.push(el('div', { class: 'todo-bien' }, punto('p-ok'), el('div', {}, el('div', { text: 'Nada pendiente' }),
        el('div', { class: 'nota', text: 'La última descarga fue bien, no falta ningún mes y tu contabilidad cuadraba con el SII el '
          + p.comparacion.fecha + (revisadasDe(p.comparacion) ? ', salvo lo que ya has revisado' : '') }))));
    } else {
      partes.push(el('ul', { class: 'lista-revisar' }, ...xs.map((x) => {
        const dentro = [punto(x.clase), el('span', { class: 'revisar-texto' }, el('span', { text: x.texto }),
          x.detalle ? el('span', { class: 'nota', text: x.detalle }) : null), x.ir ? svg(FLECHA) : null];
        return el('li', {}, x.ir ? el('button', { class: 'revisar', onclick: () => irARevisar(x) }, ...dentro)
          : el('div', { class: 'revisar' }, ...dentro));
      })));
    }
  }
  return el('section', { class: 'tarjeta pila', 'aria-label': 'Por revisar' }, el('h2', { text: 'Por revisar' }), ...partes);
}

// ---- el IVA de los últimos doce meses
// el gráfico ocupa el alto que deje la lista de al lado: se dibuja con la medida real, y otra vez si cambia
function graficoALaMedida(g) {
  const hueco = el('div', { class: 'grafico-hueco' });
  new ResizeObserver(() => {
    if (hueco.clientWidth) hueco.replaceChildren(graficoIva(g, hueco.clientWidth, hueco.clientHeight));
  }).observe(hueco);
  return hueco;
}

function tarjetaIvaInicio(p) {
  const cifra = (t, v) => el('div', { class: 'cifra-datos' }, el('span', { class: 'etiqueta', text: t }), el('span', { class: 'm', text: eur(v) }));
  const cab = el('div', { class: 'cab-tarjeta' }, el('div', {}, el('h2', { text: 'IVA según el SII' }),
    p && !p.vacio ? el('div', { class: 'nota', text: 'De ' + p.desde + ' a ' + p.hasta }) : null), p && !p.vacio
    ? el('div', { class: 'leyenda' }, el('span', {}, el('i', { class: 'muestra b-devengado' }), 'Devengado'),
      el('span', {}, el('i', { class: 'muestra b-deducible' }), 'Deducible')) : null);
  const partes = !p ? [el('div', { class: 'nota', text: 'Sumando las facturas…' })]
    : p.error ? [el('div', { class: 'nota', text: p.error })]
    : p.vacio ? [el('div', { class: 'nota', text: 'Cuando descargues las facturas verás aquí el IVA de cada mes' })]
    : [graficoALaMedida(p.iva.grafico), el('div', { class: 'totales-iva' },
      el('div', { class: 'resumen-cifras' }, cifra('Devengado', p.iva.total.devengado), cifra('Deducible', p.iva.total.deducible),
        cifra('Resultado', p.iva.total.resultado)),
      el('button', { class: 'enlace', onclick: () => ir('estadisticas', 'vista') }, 'Ver las estadísticas'))];
  return el('section', { class: 'tarjeta pila', 'aria-label': 'IVA según el SII' }, cab, ...partes);
}

// ---- las sociedades: una fila por cada una, con sus doce meses. Un mes lleva a sus facturas (con el ratón; con el
// teclado se entra por el nombre de la sociedad, que las 180 casillas serían 180 paradas del tabulador)
const EXPLICA = { ok: 'descargado', ultimo: 'descargado, el último cerrado', falta: 'falta por descargar',
  curso: 'aún abierto', fuera: 'no está en el SII' };
function situacion(t) {
  if (t.celdas[0].estado === 'fuera') return ['Fuera del SII', 'p-gris'];
  if (!t.periodo) return ['Sin descargar', 'p-aviso'];
  return t.faltan ? [t.faltan === 1 ? 'Falta 1 mes' : 'Faltan ' + t.faltan + ' meses', 'p-aviso'] : ['Al día', 'p-ok'];
}

function tarjetaSociedades(d, p) {
  const meses = d.tiras.length ? d.tiras[0].celdas.map((c) => c.periodo) : [];
  const hay = p && !p.vacio, espera = p ? '–' : '…';
  const certs = estado.socs && estado.socs.ok ? new Map(estado.socs.filas.map((s) => [s.nif, s.cert])) : null;
  // enero, si no es el primero, lleva un hueco delante: ahí cambia el año
  const anio = (m, i) => (i && m.endsWith('/01') ? ' anio' : '');
  let facturas = 0, iva = 0;
  const filas = d.tiras.map((t) => {
    const suyo = (p && p.por_mes[t.nif]) || {}, fuera = t.celdas[0].estado === 'fuera';
    const n = meses.reduce((a, m) => a + (suyo[m] ? suyo[m].emitidas + suyo[m].recibidas : 0), 0);
    const x = hay ? suyo[p.hasta] : null, [txt, clase] = situacion(t), cert = certs ? certs.get(t.nif) : null;
    facturas += n; iva += x ? x.iva : 0;
    const casilla = (c, i) => {
      const y = suyo[c.periodo], clases = 'casilla ' + c.estado + anio(c.periodo, i);
      const titulo = mesLargo(c.periodo) + ' · ' + EXPLICA[c.estado] + (y ? '\n' + varios(y.emitidas, 'emitida', 'emitidas') + ' y '
        + varios(y.recibidas, 'recibida', 'recibidas') + '\nIVA: ' + eur(y.iva) : '');
      return !y ? el('span', { class: clases, title: titulo })
        : el('button', { class: clases, tabindex: '-1', title: titulo, 'aria-label': titulo,
          onclick: () => verFacturas({ nif: t.nif, desde: c.periodo, hasta: c.periodo }) });
    };
    return el('tr', {},
      el('td', { class: 'col-soc' }, n ? el('button', { class: 'enlace-soc', title: t.nombre + ': ver sus facturas',
        onclick: () => verFacturas({ nif: t.nif, desde: meses[0], hasta: meses[meses.length - 1] }) }, t.nombre)
        : el('span', { title: t.nombre, text: t.nombre })),
      el('td', {}, el('div', { class: 'tira', role: 'group', 'aria-label': t.texto + ' ' + t.periodo }, ...t.celdas.map(casilla))),
      el('td', { title: (t.texto + ' ' + t.periodo).trim() }, el('span', { class: 'estado' }, punto(clase), txt)),
      el('td', { class: 'num col-fac', text: n ? ent(n) : fuera ? '' : espera }),
      el('td', { class: 'num', text: x ? eur(x.iva) : fuera ? '' : espera }),
      el('td', { class: 'col-cert', title: cert && !fuera ? cert.texto : '' }, fuera ? '' : !certs ? el('span', { class: 'nota', text: '…' })
        : !cert || cert.estado === 'desconocido' ? '–'
        : el('span', { class: 'estado' + (cert.estado === 'ok' ? ' m' : '') }, cert.estado === 'ok' ? null : punto(cert.clase),
          cert.estado === 'ok' ? cert.hasta : cert.texto)));
  });
  const total = hay && d.tiras.length > 1 ? el('tr', { class: 'fila-total' }, el('td', { class: 'col-soc', text: 'Total' }), el('td'), el('td'),
    el('td', { class: 'num col-fac', text: ent(facturas) }), el('td', { class: 'num', text: eur(iva) }), el('td', { class: 'col-cert' })) : null;
  const der = 'text-align: right';
  return el('section', { class: 'tarjeta pila tarjeta-soc', 'aria-label': 'Sociedades' },
    el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Sociedades' }),
      el('div', { class: 'leyenda' }, ...[['ok', 'Descargado'], ['ultimo', 'Último cerrado'], ['falta', 'Falta'], ['curso', 'Aún abierto']]
        .map(([k, t]) => el('span', {}, el('i', { class: 'casilla ' + k }), t)))),
    el('div', { class: 'desliza' }, el('table', { class: 'tabla llana' },
      el('thead', {}, el('tr', {}, el('th', { text: 'Sociedad' }),
        el('th', {}, el('div', { class: 'iniciales', 'aria-label': 'Los últimos doce meses' }, ...meses.map((m, i) =>
          el('span', { class: anio(m, i).trim(), title: mesLargo(m), text: 'EFMAMJJASOND'[Number(m.slice(5)) - 1] })))),
        el('th', { text: 'Situación' }), el('th', { class: 'col-fac', style: der, text: 'Facturas', title: 'De los doce meses que se ven, sin las anuladas' }),
        el('th', { style: der, text: hay ? 'IVA de ' + p.mes : 'IVA', title: 'Resultado del IVA según el SII: devengado menos deducible' }),
        el('th', { class: 'col-cert', text: 'Certificado' }))),
      el('tbody', {}, ...filas, total))),
    el('div', { class: 'nota', text: 'Un mes se cierra el día 16 del siguiente.'
      + (hay ? ' Pulsa un mes para ver sus facturas, o el nombre para ver las de los doce.' : '') }));
}

// ---- el cuadre de la AEAT con la otra parte y el de la contabilidad con el SII
const VER_CUADRE = { 'Contrastada': 'contrastada', 'Parcialmente contrastada': 'parcial', 'No contrastada': 'no_contrastada',
  'En proceso de contraste': 'en_proceso', 'No contrastable': 'no_contrastable' };
// como listaPartes, pero cada línea lleva a sus facturas. partes: [[n, texto, clase, al pulsar]]
function listaEnlaces(partes, conPct) {
  const total = partes.reduce((a, [n]) => a + n, 0);
  return el('div', { class: 'lista-enlaces' }, ...partes.map(([n, t, clase, alPulsar]) => el(alPulsar ? 'button' : 'div',
    { class: 'parte', onclick: alPulsar }, punto(clase), el('span', { text: t }),
    el('span', { class: 'm cifra-parte', text: ent(n) + (conPct ? ' · ' + pct(n * 100 / total) : '') }))));
}

function tarjetaCuadre(p) {
  const bloque = (titulo, libro) => {
    const partes = p.cuadre[libro].filter((x) => x.facturas).map((x) => [x.facturas, x.cuadre, CLASE_CUADRE[x.cuadre] || 'p-espera',
      VER_CUADRE[x.cuadre] ? () => verFacturas({ libro, ver: VER_CUADRE[x.cuadre] }) : null]);
    return el('div', { class: 'pila-8' }, el('strong', { text: titulo }),
      ...(partes.length ? [segmentos(partes), listaEnlaces(partes, true)] : [el('div', { class: 'nota', text: 'Ninguna factura' })]));
  };
  return el('section', { class: 'tarjeta pila', 'aria-label': 'Cuadre con clientes y proveedores' },
    el('div', {}, el('h2', { text: 'Cuadre con clientes y proveedores' }),
      el('div', { class: 'nota', text: 'Si la otra parte ha declarado en el SII lo mismo que tú. De ' + p.desde + ' a ' + p.hasta })),
    el('div', { class: 'dos-mitades' }, bloque('Emitidas', 'emitidas'), bloque('Recibidas', 'recibidas')));
}

function tarjetaContabilidad(c) {
  const cab = (nota) => el('div', {}, el('h2', { text: 'Tu contabilidad y el SII' }), el('div', { class: 'nota', text: nota }));
  const ver = (filtro) => { estado.compFiltro = filtro; estado.compBusca = ''; ir('comparar', 'vista'); };
  if (!c || !c.hay) {
    return el('section', { class: 'tarjeta pila', 'aria-label': 'Tu contabilidad y el SII' }, cab('Aún no se han comparado'),
      el('div', { text: 'Con el libro de IVA de tu programa contable, Control SII te dice qué falta por enviar y qué importes no coinciden.' }),
      el('button', { class: 'btn2', style: 'align-self: flex-start', onclick: () => ver('todas') }, 'Comparar'));
  }
  const t = c.totales || {}, partes = TIPOS_COMP.filter(([k]) => t[k]).map(([k, txt, clase]) => [t[k], txt, clase, () => ver(k)]);
  const vistas = revisadasDe(c);
  return el('section', { class: 'tarjeta pila', 'aria-label': 'Tu contabilidad y el SII' },
    cab(ent(t.ok || 0) + ' de ' + ent(t.facturas || 0) + ' correctas en la comparación del ' + c.fecha),
    ...(partes.length ? [el('div', { class: 'pila-8' }, el('strong', { text: 'Para revisar' }), segmentos(partes), listaEnlaces(partes))]
      : [el('div', {}, punto('p-ok'), vistas ? 'Nada más que revisar' : 'Todo cuadra')]),
    vistas ? el('button', { class: 'enlace', style: 'align-self: flex-start', onclick: () => ver('revisadas') },
      varios(vistas, 'factura ya revisada', 'facturas ya revisadas')) : null);
}

// el ordenador que descargaba antes, cuando otro ha tomado el relevo: pasa a consultar la misma carpeta
async function pasarAConsulta() {
  const r = await api().unirse_equipo(estado.datos.carpeta);
  if (!r.ok) { cs.aviso(r.mensaje); return; }
  cs.aviso('Este ordenador ya solo consulta: descarga ' + r.resumen.quien);
  olvidarTodo();
  await cargarInicio();
  pintar();
}

// ------------------------------------------------------------------ descarga
// el estado de una descarga: n sociedades, i la que va, avance de 0 a 1 (null mientras no se puede medir)
function descargaNueva(corriendo) {
  return { corriendo, n: 0, i: 0, hechas: 0, avance: null, filas: new Map(), orden: [], notas: [], html: '', ok: null,
    actual: null, espera: false, consolidando: false, inicio: Date.now(), fin: null };
}

// nifs: las sociedades a descargar; sin ellas, todas (el botón del Inicio descarga siempre todas)
async function empezarDescarga(nifs) {
  if (estado.descarga.corriendo) return;
  const r = await api().descargar(Array.isArray(nifs) ? nifs : null);
  if (!r.ok) { cs.aviso(r.mensaje); return; }
  estado.descarga = descargaNueva(true);
  pintar();
}

// ---- qué sociedades: todas o las que se marquen (de las del Inicio, en el orden de la configuración)
const sociedadesConf = () => (estado.datos && estado.datos.tiras) || [];
const marcadas = () => sociedadesConf().filter((t) => estado.elegir.marcadas.has(t.nif)).map((t) => t.nif);
const puedeDescargar = () => !estado.descarga.corriendo && (estado.elegir.modo === 'todas' || marcadas().length > 0);
function textoDescargar() {
  const d = estado.descarga;
  if (d.corriendo) return 'Descargando…';
  if (estado.elegir.modo === 'elegir') {
    const n = marcadas().length;
    return !n ? 'Marca alguna sociedad' : 'Descargar ' + n + (n === 1 ? ' sociedad' : ' sociedades');
  }
  return d.fin ? 'Volver a descargar' : 'Descargar ahora';
}
function actualizarElegir() {  // al marcar o desmarcar, sin repintar: la casilla no pierde el foco
  const b = $('#btn-descargar');
  if (b) { b.textContent = textoDescargar(); b.disabled = !puedeDescargar(); }
  const c = $('#cuenta-elegidas');
  if (c) c.textContent = marcadas().length + ' de ' + sociedadesConf().length + ' marcadas';
}

function elegirSociedades() {
  const e = estado.elegir, socs = sociedadesConf();
  const modo = (m) => { e.modo = m; pintar(); const b = $('.seg[data-modo="' + m + '"]'); if (b) b.focus(); };
  const seg = el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Qué sociedades descargar' },
    el('button', { class: 'seg', 'data-modo': 'todas', 'aria-pressed': e.modo === 'todas' ? 'true' : 'false', onclick: () => modo('todas') },
      'Todas', el('span', { class: 'm cuenta', text: String(socs.length) })),
    el('button', { class: 'seg', 'data-modo': 'elegir', 'aria-pressed': e.modo === 'elegir' ? 'true' : 'false', onclick: () => modo('elegir') }, 'Elegir'));
  const partes = [el('div', { class: 'filtros' }, el('span', { class: 'rotulo', text: 'Sociedades' }), seg)];
  if (e.modo === 'elegir') {
    const casillas = socs.map((t) => el('input', { type: 'checkbox', checked: e.marcadas.has(t.nif), 'data-nif': t.nif,
      onchange: (ev) => { if (ev.target.checked) e.marcadas.add(t.nif); else e.marcadas.delete(t.nif); actualizarElegir(); } }));
    const todas = (si) => {
      for (const c of casillas) { c.checked = si; if (si) e.marcadas.add(c.dataset.nif); else e.marcadas.delete(c.dataset.nif); }
      actualizarElegir();
    };
    partes.push(el('div', { class: 'lista-elegir', role: 'group', 'aria-label': 'Sociedades que descargar' },
      ...socs.map((t, i) => el('label', { class: 'elegible' }, casillas[i], el('span', { class: 'corta', text: t.nombre }),
        el('span', { class: 'nota' }, t.texto, t.periodo ? el('span', { class: 'm', text: ' ' + t.periodo }) : null)))));
    partes.push(el('div', { class: 'botones', style: 'gap: 16px' },
      el('button', { class: 'enlace', onclick: () => todas(true) }, 'Marcar todas'),
      el('button', { class: 'enlace', onclick: () => todas(false) }, 'Ninguna'),
      el('span', { class: 'nota', id: 'cuenta-elegidas', text: marcadas().length + ' de ' + socs.length + ' marcadas' })));
  }
  return el('div', { class: 'pila-8', style: 'margin-bottom: 24px' }, ...partes);
}

// cada evento del motor llega contado por Python (api.Avance): 'ahora' (lo que hace la sociedad en curso), 'avance'
// (de 0 a 1, o null) y 'titulo' (el de la ventana, que pone Python)
cs.evento = (e) => {
  const d = estado.descarga;
  const t = e.tipo;
  if ('avance' in e) d.avance = e.avance;
  if (t === 'inicio') d.n = Number(e.sociedades || 0);
  else if (t === 'nota') d.notas.push(e.texto);
  else if (t === 'espera') { d.espera = true; d.notas.push(e.texto || 'Esperando a que estén los certificados'); }
  else if (t === 'sociedad') {
    d.actual = e.nif; d.i = Number(e.i || d.i + 1); d.n = Number(e.n || d.n); d.espera = false;
    if (!d.filas.has(e.nif)) d.orden.push(e.nif);
    d.filas.set(e.nif, { nombre: e.nombre || e.nif, estado: 'curso', paso: e.ahora || 'Empezando', facturas: '', tiempo: '', desde: Date.now() });
  } else if (t === 'fase' || t === 'paso') {
    const f = d.filas.get(d.actual);
    if (f) f.paso = e.ahora || [e.fase, e.periodo].filter(Boolean).join(' · ');
  } else if (t === 'fin_sociedad') {
    const f = d.filas.get(e.nif);
    if (f) {
      f.estado = e.estado; f.paso = ''; f.tiempo = duracion((Date.now() - f.desde) / 1000);
      f.facturas = ['OK', 'CON ERRORES'].includes(e.estado) ? (e.registros ?? '') : '';  // las que no se han bajado, sin cifra
    }
    d.hechas += 1;
  } else if (t === 'consolidado') d.consolidando = true;
  else if (t === 'fin_descarga') {
    d.corriendo = false; d.consolidando = false; d.html = e.html; d.ok = e.ok; d.fin = Date.now();
    for (const f of d.filas.values()) if (f.estado === 'curso') { f.estado = 'SIN TERMINAR'; f.paso = ''; }
    olvidarDescargado();
    cs.aviso(e.ok ? 'Descarga terminada' : 'La descarga ha terminado con problemas: mira el resultado');
    cargarInicio();
  }
  if (estado.vista === 'descargar') pintar(); else marcaDescarga();
};

function vistaDescarga() {
  const d = estado.descarga;
  const actual = d.corriendo && d.actual ? d.filas.get(d.actual) : null;
  const cab = !d.corriendo ? (d.fin ? (d.ok === false ? 'Terminada con problemas' : 'Terminada') : 'Lista para empezar')
    : d.consolidando ? 'Creando el consolidado'
    : actual ? actual.nombre
    : d.espera ? 'Esperando a que estén los certificados' : 'Preparando la descarga';
  const va = d.corriendo && !d.consolidando ? d.i : d.hechas;  // la sociedad que va; al final, las hechas
  const cuenta = d.n && (va || !d.corriendo) ? va + ' de ' + d.n : '';
  // la barra: lo que dice Python mientras descarga; al final, las sociedades hechas. null: aún no se puede medir
  const parte = d.corriendo ? d.avance : (d.n ? d.hechas / d.n : null);
  const pct = parte === null || parte === undefined ? null : Math.round(Math.min(Math.max(parte, 0), 1) * 100);
  const barra = el('div', { class: 'barra-fondo', style: 'margin-top: 8px', role: 'progressbar', 'aria-label': 'Avance de la descarga',
    'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': pct === null ? null : String(pct) },
    d.corriendo && pct === null ? el('div', { class: 'barra indeterminada' })
      : el('div', { class: 'barra', style: 'transform: scaleX(' + (pct || 0) / 100 + ')' }));
  const paso = d.consolidando ? 'Junta las ' + d.n + ' sociedades en un solo Excel; puede tardar un poco' : actual ? actual.paso : '';
  const tiempo = d.corriendo ? cronometro(d.inicio, 'Lleva ') : d.fin ? el('span', { class: 'm', text: 'Ha tardado ' + duracion((d.fin - d.inicio) / 1000) }) : null;
  const prog = el('div', { style: 'flex: 1 1 320px; min-width: 0' },
    el('div', { class: 'botones', style: 'justify-content: space-between; font-size: 14px; color: var(--texto-2)' },
      el('span', { text: cab }), el('span', { class: 'm', text: cuenta })),
    barra,
    paso || tiempo ? el('div', { class: 'linea-paso' }, el('span', { class: 'corta', text: paso }), tiempo) : null);
  const arriba = el('div', { class: 'botones', style: 'gap: 24px; margin-bottom: 24px' },
    el('button', { class: 'btn', id: 'btn-descargar', disabled: !puedeDescargar(),
      onclick: () => empezarDescarga(estado.elegir.modo === 'elegir' ? marcadas() : null) }, textoDescargar()), prog);
  const partes = d.corriendo ? [arriba] : [elegirSociedades(), arriba];
  if (d.corriendo) partes.push(el('div', { class: 'nota', style: 'margin-bottom: 16px', text: 'Solo consulta: no se envía nada a Hacienda. Puedes moverte por el programa mientras descarga; no cierres la ventana.' }));
  if (d.orden.length) {
    partes.push(el('table', { class: 'tabla', style: 'margin-bottom: 24px' },
      el('thead', {}, el('tr', {}, ...['Sociedad', 'Estado', 'Ahora', 'Facturas', 'Tiempo'].map((h, i) => el('th', { text: h, style: i > 2 ? 'text-align: right' : '' })))),
      el('tbody', {}, ...d.orden.map((nif) => {
        const f = d.filas.get(nif);
        const enCurso = f.estado === 'curso' && d.corriendo;
        const [txt, clase] = f.estado === 'curso' ? ['Descargando', 'p-curso'] : (ESTADOS[f.estado] || [f.estado, 'p-gris']);
        return el('tr', {}, el('td', { text: f.nombre }),
          el('td', {}, el('span', { class: 'estado' }, enCurso ? puntoVivo() : punto(clase), txt)),
          el('td', { style: 'color: var(--texto-2)', text: f.paso }),
          el('td', { class: 'num', text: String(f.facturas) }),
          el('td', { class: 'num', style: 'color: var(--texto-2)' }, enCurso ? cronometro(f.desde) : f.tiempo));
      }))));
  }
  for (const nota of d.notas.slice(-5)) partes.push(el('div', { class: 'nota', style: 'margin-bottom: 8px', text: nota }));
  if (d.html) {
    partes.push(el('pre', { class: 'pagina' }, html(d.html)));
    partes.push(el('div', { class: 'botones', style: 'margin-top: 16px' },
      el('button', { class: 'btn2', onclick: () => ir('datos', 'vista') }, 'Ver los datos'),
      el('button', { class: 'btn2', onclick: () => ir('comparar', 'vista') }, 'Comparar con mi contabilidad'),
      el('button', { class: 'btn2', onclick: abrirRegistro }, 'Abrir el registro')));
  }
  if (!d.corriendo && !d.fin && !d.orden.length) {
    partes.push(el('div', { class: 'tarjeta', text: 'Se descarga lo que falte de cada sociedad configurada: la primera vez de cada sociedad tarda unos minutos; después, solo los meses pendientes.' }));
    const u = estado.ultimo;
    if (u && u.hay) {
      partes.push(el('h2', { style: 'margin: 24px 0 12px' }, 'La última descarga, ', el('span', { class: 'm', text: u.fecha })),
        el('pre', { class: 'pagina' }, html(u.html)),
        el('div', { class: 'botones', style: 'margin-top: 16px' }, el('button', { class: 'btn2', onclick: abrirRegistro }, 'Abrir el registro')));
    }
  }
  return el('div', {}, ...partes);
}

// el resultado de la última descarga, para volver a leer sus avisos (el Inicio trae aquí a quien pulsa uno)
async function cargarUltimo() {
  if (estado.descarga.corriendo || estado.descarga.fin) return;
  estado.ultimo = await api().ultimo_resultado();
  if (estado.vista === 'descargar') pintar();
}

// el detalle técnico de cada aviso del resultado: el registro de la descarga, con el programa de Windows para los .log
async function abrirRegistro() {
  const r = await api().abrir_registro();
  cs.aviso(r.ok ? 'Abierto el registro de la descarga' : r.mensaje);
}

// ------------------------------------------------------------------ datos descargados
async function opciones() {
  if (!estado.opciones) estado.opciones = await api().opciones_datos();
  return estado.opciones;
}

async function prepararDatos() {
  const o = await opciones();
  if (!o.ok) { cs.aviso(o.mensaje); return; }
  if (!estado.df) estado.df = { libro: 'emitidas', nif: '', por: 'periodo', desde: o.desde, hasta: o.hasta, busca: '', ver: '' };
  if (!estado.dr) buscarDatos();
  else if (estado.vista === 'datos') pintar();
}

async function buscarDatos() {
  estado.dcargando = true; if (estado.vista === 'datos') pintar();
  const r = await api().facturas(estado.df, 500);
  estado.dcargando = false;
  if (!r.ok) { cs.aviso(r.mensaje); estado.dr = estado.dr || { ok: false }; }
  else estado.dr = r;
  if (estado.vista === 'datos') pintar();
}

async function exportarDatos() {
  estado.dexportando = true; pintar();
  const r = await api().exportar(estado.df, estado.ddesglose);
  estado.dexportando = false;
  if (!r.ok) cs.aviso(r.mensaje);
  else { estado.davisos = r.avisos || []; cs.aviso('Excel guardado y abierto: ' + ent(r.facturas) + ' facturas, con su hoja de procedencia'); }
  pintar();
}

const VER_DATOS = [  // las claves de extraer.VER
  ['Estado en la AEAT', [['con_errores', 'Aceptadas con errores'], ['anuladas', 'Anuladas']]],
  ['Plazo de envío', [['tarde', 'Enviadas fuera de plazo']]],
  ['Cuadre con la otra parte', [['contrastada', 'Contrastadas'], ['parcial', 'Parcialmente contrastadas'],
    ['no_contrastada', 'No contrastadas'], ['no_contrastable', 'No contrastables'], ['en_proceso', 'En proceso']]],
];
function vistaDatos() {
  const o = estado.opciones, f = estado.df;
  if (!o || !f) return cargando('Preparando…');
  const cambia = (k, v, buscar = true) => { f[k] = v; if (buscar) buscarDatos(); else pintar(); };
  const seg = el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Libro' },
    ...[['emitidas', 'Emitidas'], ['recibidas', 'Recibidas'], ['ambos', 'Las dos']].map(([k, t]) =>
      el('button', { class: 'seg', 'aria-pressed': f.libro === k ? 'true' : 'false', onclick: () => cambia('libro', k) }, t)));
  const soc = el('select', { class: 'campo', 'aria-label': 'Sociedad', style: 'width: 240px', onchange: (ev) => cambia('nif', ev.target.value) },
    ...opcionesSociedad(o, f.nif));
  const por = el('select', { class: 'campo', 'aria-label': 'Fecha por la que filtrar', style: 'width: 220px', onchange: (ev) => cambia('por', ev.target.value) },
    ...[['periodo', 'Por periodo de liquidación'], ['expedicion', 'Por fecha de expedición'], ['presentacion', 'Por registro en el SII']]
      .map(([k, t]) => el('option', { value: k, text: t, selected: f.por === k })));
  const ver = el('select', { class: 'campo', 'aria-label': 'Por estado, por plazo o por cuadre', style: 'width: 220px', onchange: (ev) => cambia('ver', ev.target.value) },
    el('option', { value: '', text: 'Con cualquier estado' }), ...VER_DATOS.map(([grupo, xs]) => el('optgroup', { label: grupo },
      ...xs.map(([k, t]) => el('option', { value: k, text: t, selected: f.ver === k })))));
  const enter = (ev) => { if (ev.key === 'Enter') buscarDatos(); };
  const desde = campoPeriodo(f, 'desde', enter, { title: 'Un mes (2026/01), un día (15/01/2026) o un año' });
  const hasta = campoPeriodo(f, 'hasta', enter);
  const busca = campo({ value: f.busca, type: 'search', placeholder: 'Factura, NIF o nombre', style: 'flex: 1 1 200px; width: auto', 'aria-label': 'Buscar', oninput: (ev) => { f.busca = ev.target.value; }, onkeydown: enter });
  const filtros = el('div', { class: 'filtros' }, seg, soc, ver, por,
    el('span', { class: 'fechas' }, el('label', { class: 'rotulo' }, 'Desde', desde), el('label', { class: 'rotulo' }, 'Hasta', hasta)), busca,
    el('button', { class: 'btn2', onclick: buscarDatos }, 'Buscar'));
  const partes = [filtros];
  const r = estado.dr;
  if (estado.dcargando && !r) partes.push(cargando('Leyendo las facturas descargadas…'));
  if (r && r.ok) {
    const ambos = f.libro === 'ambos', todas = !f.nif;
    // cada cifra con su etiqueta encima, como las de Estadísticas pero sin tarjeta: se leen de un vistazo
    const cifra = (etiqueta, valor, debajo) => el('div', { class: 'cifra-datos' },
      el('span', { class: 'etiqueta', text: etiqueta }), el('span', { class: 'm cifra-valor', text: valor }), debajo || null);
    const anuladas = r.anuladas === 1 ? '1 anulada, que no suma' : r.anuladas + ' anuladas, que no suman';
    const resumen = el('div', { class: 'resumen-cifras', 'aria-live': 'polite' },
      cifra('Facturas', ent(r.total), r.anuladas ? el('span', { class: 'nota', text: anuladas }) : null),
      cifra('Base imponible', eur(r.suma.base)), cifra('IVA', eur(r.suma.cuota)), cifra('Total', eur(r.suma.total)),
      estado.dcargando ? el('span', { class: 'nota', style: 'align-self: center', text: 'Actualizando…' }) : null);
    // exportar va arriba, junto al resumen: con muchas facturas, debajo de la tabla no se llega a ver
    const exportar = el('div', { class: 'botones', style: 'margin-left: auto' },
      el('label', { class: 'casilla-texto' }, el('input', { type: 'checkbox', checked: estado.ddesglose, onchange: (ev) => { estado.ddesglose = ev.target.checked; } }), 'Con el desglose por tipo de IVA'),
      el('button', { class: 'btn', disabled: estado.dexportando || !r.total, onclick: exportarDatos }, estado.dexportando ? 'Preparando el Excel…' : 'Exportar a Excel'));
    const lleva = 'una hoja de procedencia: qué se pidió, de qué descarga sale y qué puede faltar.';
    partes.push(el('div', { class: 'pila-8' }, el('div', { class: 'barra-datos' }, resumen, exportar),
      el('div', { class: 'nota', text: r.total > r.filas.length
        ? 'Se ven las ' + r.filas.length + ' primeras; el Excel lleva todas, con ' + lleva : 'El Excel lleva ' + lleva }),
      ...estado.davisos.map((a) => el('div', { class: 'nota' }, punto('p-aviso'), a))));
    if (r.filas.length) {
      const tarde = Boolean(r.filas[0].tarde);  // de las enviadas fuera de plazo importa cuándo llegaron y por qué fue tarde
      const cab = [...(ambos ? ['Libro'] : []), 'Fecha', 'Factura', f.libro === 'emitidas' ? 'Cliente' : f.libro === 'recibidas' ? 'Proveedor' : 'Cliente o proveedor', ...(todas ? ['Sociedad'] : []), 'Base', 'IVA', 'Total', ...(tarde ? ['Llegó al SII'] : ['SII', 'Cuadre'])];
      const derecha = new Set(['Base', 'IVA', 'Total']);
      partes.push(el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos' },
        el('thead', {}, el('tr', {}, ...cab.map((h) => el('th', { text: h, style: derecha.has(h) ? 'text-align: right' : '' })))),
        el('tbody', {}, ...r.filas.map((x) => el('tr', {},
          ...(ambos ? [el('td', { text: x.libro })] : []),
          el('td', { class: 'm', style: 'color: var(--texto-2)', text: x.fecha }),
          el('td', { class: 'm', text: x.num }),
          el('td', {}, el('div', { text: x.nombre }), el('div', { class: 'm nota', text: x.nif })),
          ...(todas ? [el('td', { style: 'color: var(--texto-2)', text: x.sociedad })] : []),
          el('td', { class: 'num', text: eur(x.base) }), el('td', { class: 'num', style: 'color: var(--texto-2)', text: eur(x.cuota) }),
          el('td', { class: 'num', style: 'font-weight: 500', text: eur(x.total) }),
          ...(tarde ? [el('td', { class: 'col-tarde' }, el('div', { class: 'm', text: x.llegada }), el('div', { class: 'nota', text: x.tarde }))]
            : [el('td', {}, el('span', { class: 'estado' }, punto(x.clase), x.estado)),
              // el cuadre de la AEAT con lo que ha declarado la otra parte; al pasar el ratón, qué quiere decir
              el('td', { title: x.titulo_cuadre }, x.clase_cuadre
                ? el('span', { class: 'estado' }, punto(x.clase_cuadre), x.cuadre)
                : el('span', { style: 'color: var(--texto-2)', text: x.cuadre }))])))))));
    } else {
      partes.push(el('div', { class: 'tarjeta', text: 'Ninguna factura con esos filtros.' }));
    }
  }
  return el('div', { class: 'pila' }, ...partes);
}

// ------------------------------------------------------------------ estadísticas (según el SII)
async function prepararEst() {
  const o = await opciones();
  if (!o.ok) { cs.aviso(o.mensaje); return; }
  if (!estado.est.f) estado.est.f = { nif: '', desde: o.desde, hasta: o.hasta };
  if (!estado.est.r) cargarEst();
  else if (estado.vista === 'estadisticas') pintar();
}

async function cargarEst() {
  const e = estado.est;
  e.cargando = true; if (estado.vista === 'estadisticas') pintar();
  const r = await api().estadisticas(e.f);
  e.cargando = false;
  if (!r.ok) cs.aviso(r.mensaje); else e.r = r;
  if (estado.vista === 'estadisticas') pintar();
}

const pct = (x) => (x === null || x === undefined ? '–' : new Intl.NumberFormat('es-ES', { maximumFractionDigits: 1 }).format(x) + ' %');
const compacto = new Intl.NumberFormat('es-ES', { notation: 'compact', maximumFractionDigits: 1 });
const NS = 'http://www.w3.org/2000/svg';
function svgEl(tag, props) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(props || {})) n.setAttribute(k, v);
  return n;
}
function svgTexto(x, y, texto, ancla, clase) {
  const t = svgEl('text', { x, y, 'text-anchor': ancla, class: clase }); t.textContent = texto; return t;
}
function pasoBonito(bruto) {
  const e = Math.pow(10, Math.floor(Math.log10(bruto))), f = bruto / e;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * e;
}
// columna con 4 px redondeados en el extremo del dato y recta en la base
function columna(x, w, yv, y0, clase) {
  const h = Math.abs(y0 - yv), r = Math.min(4, w / 2, h);
  if (h < 0.5) return svgEl('path', { d: '', class: clase });
  const s = yv < y0 ? 1 : -1;
  const d = `M${x},${y0}V${yv + s * r}Q${x},${yv} ${x + r},${yv}H${x + w - r}Q${x + w},${yv} ${x + w},${yv + s * r}V${y0}Z`;
  return svgEl('path', { d, class: clase });
}

// barra fina dividida en partes ([n, texto, clase]); los nombres y cifras van en la lista de al lado
function segmentos(partes) {
  const total = partes.reduce((a, [n]) => a + n, 0);
  const b = el('div', { class: 'seg-barra', role: 'img',
    'aria-label': partes.map(([n, t]) => t + ': ' + ent(n)).join(', ') });
  for (const [n, t, clase] of partes) if (n > 0) b.append(el('i', { class: clase, style: 'flex: ' + n, title: t + ': ' + ent(n) + ' (' + pct(n * 100 / total) + ')' }));
  return b;
}
function listaPartes(partes) {
  const total = partes.reduce((a, [n]) => a + n, 0);
  return el('div', { class: 'lista-partes' }, ...partes.map(([n, t, clase]) => el('div', {}, punto(clase), el('span', { text: t }),
    el('span', { class: 'm cifra-parte', text: ent(n) + (total ? ' · ' + pct(n * 100 / total) : '') }))));
}

function kpi(etiqueta, valor, ...detalles) {
  return el('div', { class: 'kpi' }, el('div', { class: 'etiqueta', text: etiqueta }), el('div', { class: 'kpi-valor', text: valor }),
    ...detalles.filter(Boolean).map((t) => el('div', { class: 'nota' }, t)));
}

function vistaEst() {
  const o = estado.opciones, e = estado.est, f = e.f;
  if (!o || !f) return cargando('Preparando…');
  const enter = (ev) => { if (ev.key === 'Enter') cargarEst(); };
  const soc = el('select', { class: 'campo', 'aria-label': 'Sociedad', style: 'width: 240px', onchange: (ev) => { f.nif = ev.target.value; cargarEst(); } },
    ...opcionesSociedad(o, f.nif));
  const desde = campoPeriodo(f, 'desde', enter, { title: 'Un mes (2026/01) o un año' });
  const hasta = campoPeriodo(f, 'hasta', enter);
  const partes = [el('div', { class: 'filtros' }, soc, el('label', { class: 'rotulo' }, 'Desde', desde), el('label', { class: 'rotulo' }, 'Hasta', hasta),
    el('button', { class: 'btn2', onclick: cargarEst }, 'Ver'),
    el('span', { class: 'nota', text: 'Por periodo de liquidación del SII. Las anuladas no cuentan.' }))];
  const r = e.r;
  if (!r) { if (e.cargando) partes.push(cargando('Calculando…')); return el('div', { class: 'pila' }, ...partes); }
  const todas = !f.nif;
  if (!r.facturas.emitidas && !r.facturas.recibidas) {
    partes.push(el('div', { class: 'tarjeta', text: 'Ninguna factura en el SII con esos filtros.' }));
    return el('div', { class: 'pila' }, ...partes);
  }
  partes.push(el('div', { class: 'pila' + (e.cargando ? ' recargando' : '') }, kpisEst(r), tarjetaIva(r, todas), tarjetaPlazos(r, todas),
    el('div', { class: 'dos-col' }, tarjetaRanking('Clientes principales', r.contrapartes.clientes),
      tarjetaRanking('Proveedores principales', r.contrapartes.proveedores)),
    tarjetaEstado(r)));
  return el('div', { class: 'pila' }, ...partes);
}

function kpisEst(r) {
  const t = r.iva.total, pe = r.plazos.emitidas, pr = r.plazos.recibidas;
  return el('div', { class: 'kpis' },
    kpi('Resultado del IVA', eur(t.resultado), 'Devengado ' + eur(t.devengado) + ' · deducible ' + eur(t.deducible)),
    kpi('Emitidas en plazo', pct(pe.pct_en_plazo), ent(pe.en_plazo) + ' de ' + ent(pe.facturas - pe.sin_fecha)),
    kpi('Recibidas en plazo', pct(pr.pct_en_plazo), ent(pr.en_plazo) + ' de ' + ent(pr.facturas - pr.sin_fecha)),
    kpi('Llegaron tarde', varios(pe.fuera + pr.fuera, 'factura', 'facturas'), pe.fuera + pr.fuera ? 'Suman ' + eur(pe.importe_fuera + pr.importe_fuera) : null,
      el('button', { class: 'enlace', onclick: () => ir('sanciones', 'vista') }, 'Ver las posibles sanciones')));
}

// ---- IVA según el SII
const COLS_IVA = [['repercutido', 'Repercutido'], ['recargo', 'Recargo'], ['autoliquidado', 'Autoliquidado'], ['devengado', 'Devengado'],
  ['deducible', 'Deducible'], ['resultado', 'Resultado']];
function filaIva(etiqueta, m, total, cols) {
  return el('tr', { class: total ? 'fila-total' : '' }, el('td', { class: 'm', text: etiqueta }),
    ...cols.map(([k]) => el('td', { class: 'num', style: k === 'resultado' ? 'font-weight: 500' : (k === 'devengado' || k === 'deducible' ? '' : 'color: var(--texto-2)'), text: eur(m[k]) })));
}

function tarjetaIva(r, todas) {
  const iva = r.iva;
  // recargo y autoliquidado solo si alguna vez los hay en el periodo
  const cols = COLS_IVA.filter(([k]) => !['recargo', 'autoliquidado'].includes(k) || iva.meses.some((m) => Math.abs(m[k]) > 0.005));
  const ley = el('div', { class: 'leyenda' }, el('span', {}, el('i', { class: 'muestra b-devengado' }), 'Devengado'),
    el('span', {}, el('i', { class: 'muestra b-deducible' }), 'Deducible'));
  const partes = [el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'IVA según el SII' }), ley),
    el('p', { class: 'nota', text: 'Devengado: repercutido, recargo de equivalencia e IVA autoliquidado (inversión del sujeto pasivo e intracomunitarias). Deducible: la cuota deducible registrada. Sirve para cuadrar con el 303 o el 322.' }),
    graficoIva(iva.grafico),
    el('div', { class: 'desliza' }, el('table', { class: 'tabla' },
      el('thead', {}, el('tr', {}, el('th', { text: 'Periodo' }), ...cols.map(([, t]) => el('th', { text: t, style: 'text-align: right' })))),
      el('tbody', {}, ...iva.meses.map((m) => filaIva(m.periodo, m, false, cols)), filaIva('Total', iva.total, true, cols))))];
  if (todas && iva.sociedades.length > 1) {
    partes.push(el('h3', { text: 'Por sociedad' }), el('div', { class: 'desliza' }, el('table', { class: 'tabla' },
      el('thead', {}, el('tr', {}, ...['Sociedad', 'Devengado', 'Deducible', 'Resultado'].map((h, i) => el('th', { text: h, style: i ? 'text-align: right' : '' })))),
      el('tbody', {}, ...iva.sociedades.map((s) => el('tr', {}, el('td', { text: s.nombre }), el('td', { class: 'num', text: eur(s.devengado) }),
        el('td', { class: 'num', text: eur(s.deducible) }), el('td', { class: 'num', style: 'font-weight: 500', text: eur(s.resultado) })))))));
  }
  return el('section', { class: 'tarjeta pila', 'aria-label': 'IVA según el SII' }, ...partes);
}

// columnas finas por mes (o trimestre o año): devengado y deducible; detalle al pasar el ratón o con el teclado
function graficoIva(g, W = 960, H = 248) {  // W y H: la medida del dibujo; cerca de la real, la letra sale a su tamaño
  const pts = g.puntos, caja = el('div', { class: 'grafico' });
  // con meses de dos años («dic 25», «ene 26»…), el año va debajo y solo donde empieza: en cada columna no cabe
  const conAnio = g.unidad === 'mes' && pts.some((p) => p.etiqueta.includes(' '));
  const IZQ = 72, DER = 8, ARR = 12, ABAJO = conAnio ? 48 : 32;
  if (!pts.length) return caja;
  const vals = pts.flatMap((p) => [p.devengado, p.deducible]);
  let max = Math.max(0, ...vals), min = Math.min(0, ...vals);
  const paso = pasoBonito((max - min) / 4 || 1);
  max = Math.ceil(max / paso) * paso; min = Math.floor(min / paso) * paso;
  if (max === min) max = min + paso;
  const alto = H - ARR - ABAJO, ancho = W - IZQ - DER, banda = ancho / pts.length;
  const y = (v) => ARR + (max - v) / (max - min) * alto;
  const grueso = Math.max(4, Math.min(24, (banda - 16) / 2));
  const s = svgEl('svg', { viewBox: `0 0 ${W} ${H}`, class: 'svg-grafico', role: 'group', 'aria-label': 'Devengado y deducible por ' + g.unidad });
  for (let v = min; v <= max + paso / 2; v += paso) {
    s.append(svgEl('line', { x1: IZQ, x2: W - DER, y1: y(v), y2: y(v), class: Math.abs(v) < paso / 1e6 ? 'eje' : 'rejilla' }));
    s.append(svgTexto(IZQ - 10, y(v) + 4, compacto.format(Math.abs(v) < paso / 1e6 ? 0 : v), 'end', 'tick'));
  }
  const info = el('div', { class: 'info-grafico', 'aria-hidden': 'true' });
  const ocultar = () => info.classList.remove('visible');
  pts.forEach((p, i) => {
    const x0 = IZQ + i * banda + banda / 2;
    const grupo = svgEl('g', { class: 'grupo-barras', tabindex: '0',
      'aria-label': p.etiqueta + ': devengado ' + eur(p.devengado) + ', deducible ' + eur(p.deducible) + ', resultado ' + eur(p.resultado) });
    grupo.append(svgEl('rect', { x: IZQ + i * banda, y: ARR, width: banda, height: alto + ABAJO - 4, class: 'zona' }),
      columna(x0 - grueso - 1, grueso, y(p.devengado), y(0), 'b-devengado'), columna(x0 + 1, grueso, y(p.deducible), y(0), 'b-deducible'),
      svgTexto(x0, H - ABAJO + 22, conAnio ? p.etiqueta.split(' ')[0] : p.etiqueta, 'middle', 'eje-x'));
    if (conAnio && (!i || p.periodo.endsWith('/01'))) s.append(svgTexto(x0, H - ABAJO + 38, p.periodo.slice(0, 4), 'middle', 'eje-x'));
    const mostrar = () => {
      const fila = (clase, valor, texto) => el('div', { class: 'info-fila' }, clase ? el('i', { class: 'clave-linea ' + clase }) : null,
        el('strong', { text: eur(valor) }), el('span', { text: texto }));
      info.replaceChildren(el('div', { class: 'info-titulo m', text: p.periodo }), fila('b-devengado', p.devengado, 'Devengado'),
        fila('b-deducible', p.deducible, 'Deducible'), fila(null, p.resultado, 'Resultado'));
      const px = caja.clientWidth * x0 / W;
      info.style.left = Math.max(0, Math.min(caja.clientWidth - 220, px + 16)) + 'px';
      info.classList.add('visible');
    };
    grupo.addEventListener('pointerenter', mostrar); grupo.addEventListener('focus', mostrar);
    grupo.addEventListener('pointerleave', ocultar); grupo.addEventListener('blur', ocultar);
    s.append(grupo);
  });
  caja.append(s, info);
  return caja;
}

// ---- plazos de envío
function tarjetaPlazos(r, todas) {
  const p = r.plazos;
  const partes = (x) => [[x.en_plazo, 'En plazo', 'p-ok'], [x.fuera, 'Fuera de plazo', 'p-mal'], [x.sin_fecha, 'Sin fecha de registro', 'p-espera']];
  const libro = (titulo, x) => el('div', { class: 'pila-8' },
    el('div', { class: 'cab-tarjeta' }, el('strong', { text: titulo }), el('span', { class: 'm', text: pct(x.pct_en_plazo) + ' en plazo' })),
    segmentos(partes(x)), listaPartes(partes(x).filter(([n], i) => n || i < 2)),
    x.fuera ? el('div', { class: 'nota', text: 'Importe de las de fuera de plazo: ' + eur(x.importe_fuera) }) : null);
  const bloques = [el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Plazos de envío' }), enlaceSii('sii-plazos', 'Qué dice la AEAT de los plazos')),
    el('p', { class: 'nota', text: 'Emitidas: 4 días hábiles desde la expedición, u 8 si las expide un tercero o el destinatario. Recibidas: 4 desde el registro contable. Unas y otras, antes del día 16 del mes siguiente. Rectificativas: 4 días, las expida quien las expida. En 2017 eran 8 para todas.' }),
    el('div', { class: 'dos-col' }, libro('Emitidas', p.emitidas), libro('Recibidas', p.recibidas))];
  if (todas && p.sociedades.length > 1) {
    bloques.push(el('h3', { text: 'Por sociedad' }), el('div', { class: 'lista-soc' }, ...p.sociedades.map((s) => el('div', { class: 'fila-soc' },
      el('span', { class: 'rank-nombre', text: s.nombre }), segmentos([[s.facturas - s.fuera, 'En plazo', 'p-ok'], [s.fuera, 'Fuera de plazo', 'p-mal']]),
      el('span', { class: 'm cifra-parte', text: pct(s.pct_en_plazo) }), el('span', { class: 'nota', text: ent(s.fuera) + ' fuera' })))));
  }
  if (p.meses.length > 1 && p.meses.some((m) => m.emitidas[1] || m.recibidas[1])) {
    const celda = (n, total) => el('td', { class: 'num', style: n ? '' : 'color: var(--texto-3)', text: n ? ent(n) + ' de ' + ent(total) : '–' });
    bloques.push(el('h3', { text: 'Fuera de plazo por mes' }), el('div', { class: 'desliza' }, el('table', { class: 'tabla' },
      el('thead', {}, el('tr', {}, ...['Periodo', 'Emitidas', 'Recibidas'].map((h, i) => el('th', { text: h, style: i ? 'text-align: right' : '' })))),
      el('tbody', {}, ...p.meses.map((m) => el('tr', {}, el('td', { class: 'm', text: m.periodo }), celda(m.emitidas[1], m.emitidas[0]),
        celda(m.recibidas[1], m.recibidas[0])))))));
  }
  if (p.peores.length) {
    bloques.push(el('h3', { text: 'Las que más tarde llegaron al SII' }), el('div', { class: 'desliza' }, el('table', { class: 'tabla' },
      el('thead', {}, el('tr', {}, ...['Factura', 'Contraparte', ...(todas ? ['Sociedad'] : []), 'Fecha', 'En el SII', 'Días hábiles', 'Total'].map((h) =>
        el('th', { text: h, style: h === 'Días hábiles' || h === 'Total' ? 'text-align: right' : '' })))),
      el('tbody', {}, ...p.peores.map((x) => el('tr', {},
        el('td', {}, el('div', { class: 'm', text: x.num }), el('div', { class: 'nota', text: x.libro })),
        el('td', { text: x.nombre }), ...(todas ? [el('td', { style: 'color: var(--texto-2)', text: x.sociedad })] : []),
        el('td', { class: 'm', style: 'color: var(--texto-2)', text: x.fecha }), el('td', { class: 'm', text: x.presentacion }),
        el('td', { class: 'num', title: x.motivo, text: x.dias === null ? 'tras el día 15' : ent(x.dias) }),
        el('td', { class: 'num', text: eur(x.total) })))))));
  }
  return el('section', { class: 'tarjeta pila', 'aria-label': 'Plazos de envío' }, ...bloques);
}

// ---- clientes y proveedores: barras ordenadas, de un solo color
function tarjetaRanking(titulo, rk) {
  const max = Math.max(0, ...rk.filas.map((x) => x.base));
  const filas = rk.filas.map((x) => el('div', { class: 'rank', title: (x.pct !== null ? pct(x.pct) + ' de la base · ' : '') + ent(x.facturas) + ' facturas' },
    el('div', { class: 'rank-nombre' }, el('span', { class: 'corta', text: x.nombre }), x.grupo ? el('span', { class: 'chip', text: 'grupo' }) : null),
    el('div', { class: 'rank-barra' }, el('i', { style: 'width: ' + (max > 0 && x.base > 0 ? Math.max(1, x.base / max * 100) : 0) + '%' })),
    el('div', { class: 'rank-cifra m', text: eur(x.base) })));
  return el('section', { class: 'tarjeta pila', 'aria-label': titulo }, el('div', {}, el('h2', { text: titulo }),
    el('div', { class: 'nota', text: ent(rk.contrapartes) + ' en total · base ' + eur(rk.total) + ' · por base imponible' })),
    filas.length ? el('div', { class: 'lista-rank' }, ...filas) : el('div', { class: 'nota', text: 'Ninguna factura.' }));
}

// ---- estado en la AEAT y cuadre
const CLASE_ESTADO = { correcta: 'p-ok', aceptadaconerrores: 'p-aviso', anulada: 'p-gris', otras: 'p-espera' };
const CLASE_CUADRE = { 'Contrastada': 'p-ok', 'Parcialmente contrastada': 'p-aviso', 'No contrastada': 'p-mal',
  'En proceso de contraste': 'p-curso', 'No contrastable': 'p-gris', 'Sin dato': 'p-espera' };
function tarjetaEstado(r) {
  const est = r.estado;
  const bloque = (titulo, partes) => el('div', { class: 'pila-8' }, el('strong', { text: titulo }), segmentos(partes), listaPartes(partes));
  const estados = (xs) => xs.map((x) => [x.facturas, x.estado, CLASE_ESTADO[x.clave] || 'p-espera']);
  const cuadres = (xs) => xs.map((x) => [x.facturas, x.cuadre, CLASE_CUADRE[x.cuadre] || 'p-espera']);
  return el('section', { class: 'tarjeta pila', 'aria-label': 'Estado en la AEAT y cuadre' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Estado en la AEAT y cuadre' }), enlaceSii('sii-cuadre', 'Qué quiere decir cada cuadre')),
    el('p', { class: 'nota', text: 'El cuadre lo hace la AEAT: «contrastada» quiere decir que el cliente o el proveedor también la ha declarado igual en el SII.' }),
    el('div', { class: 'dos-col' }, bloque('Emitidas', estados(est.emitidas)), bloque('Recibidas', estados(est.recibidas))),
    el('div', { class: 'dos-col' }, bloque('Emitidas · cuadre con los clientes', cuadres(est.cuadre.emitidas)),
      bloque('Recibidas · cuadre con los proveedores', cuadres(est.cuadre.recibidas))));
}

// ------------------------------------------------------------------ cruce intragrupo
async function prepararIntra() {
  const o = await opciones();
  if (o.ok && !estado.intra.desde) { estado.intra.desde = o.desde; estado.intra.hasta = o.hasta; }
  if (estado.vista === 'intragrupo') pintar();
}

async function cruzarIntra() {
  const i = estado.intra;
  i.cargando = true; pintar();
  const r = await api().intragrupo(i.desde, i.hasta);
  i.cargando = false;
  if (!r.ok) cs.aviso(r.mensaje); else { i.r = r; i.filtro = 'todas'; i.todas = false; }
  pintar();
}

function vistaIntra() {
  const i = estado.intra;
  const enter = (ev) => { if (ev.key === 'Enter') cruzarIntra(); };
  const form = el('div', { class: 'tarjeta filtros' },
    el('label', { class: 'rotulo' }, 'Desde', campoPeriodo(i, 'desde', enter)), el('label', { class: 'rotulo' }, 'Hasta', campoPeriodo(i, 'hasta', enter)),
    el('button', { class: 'btn', disabled: i.cargando, onclick: cruzarIntra }, i.cargando ? 'Cruzando…' : 'Cruzar'),
    el('span', { class: 'nota', text: 'Por fecha de expedición. Usa lo ya descargado: no consulta a Hacienda.' }));
  const partes = [form];
  const r = i.r;
  if (i.cargando && !r) partes.push(cargando('Emparejando las facturas entre sociedades del grupo…'));
  if (r && r.total === 0) partes.push(el('div', { class: 'tarjeta', text: 'No hay facturas entre sociedades del grupo en esas fechas.' }));
  if (r && r.total) {
    const revisar = r.total - r.cuenta['Cuadra'];
    const tipos = TIPOS_INTRA.map(([k, c]) => [k, k, c]);
    partes.push(el('section', { class: 'tarjeta pila' },
      el('div', { class: 'botones', style: 'align-items: baseline' },
        el('h2', { class: 'grande' }, el('span', { class: 'm', text: ent(revisar) }), revisar === 1 ? ' factura para revisar' : ' facturas para revisar'),
        el('span', { style: 'color: var(--texto-2)' }, 'de ', el('span', { class: 'm', text: ent(r.total) }), ' intragrupo · ', el('span', { class: 'm', text: ent(r.cuenta['Cuadra']) }), ' cuadran')),
      ...barraYLeyenda(tipos, r.cuenta, i.filtro, (k) => { i.filtro = k; pintar(); }),
      r.ruta ? el('div', {}, el('button', { class: 'btn2', onclick: () => api().abrir(r.ruta) }, 'Abrir el Excel')) : null));
    for (const a of r.avisos || []) partes.push(el('div', { class: 'nota' }, punto('p-aviso'), a));
    const pares = r.parejas.filter((p) => Math.abs(p.dif_base) > 0.02 || p.diferencias || p.solo_e || p.solo_r);
    if (pares.length) {
      const vistos = i.todas ? pares : pares.slice(0, 8);
      partes.push(el('h2', { text: 'Parejas de sociedades con diferencias' }));
      partes.push(el('div', { class: 'desliza' }, el('table', { class: 'tabla' },
        el('thead', {}, el('tr', {}, ...['Emisor', 'Receptor', 'Emitidas', 'Recibidas', 'Diferencia base', 'Diferencia cuota', 'Para revisar'].map((h, j) => el('th', { text: h, style: j > 1 ? 'text-align: right' : '' })))),
        el('tbody', {}, ...vistos.map((p) => el('tr', {}, el('td', { text: p.emisor }), el('td', { text: p.receptor }),
          el('td', { class: 'num', text: ent(p.emitidas) }), el('td', { class: 'num', text: ent(p.recibidas) }),
          el('td', { class: 'num', text: eur(p.dif_base) }), el('td', { class: 'num', text: eur(p.dif_cuota) }),
          el('td', { class: 'num', text: ent(p.diferencias + p.solo_e + p.solo_r) })))))));
      if (pares.length > 8) partes.push(el('div', {}, el('button', { class: 'btn2', onclick: () => { i.todas = !i.todas; pintar(); } }, i.todas ? 'Ver solo las 8 primeras' : 'Ver las ' + pares.length)));
    }
    const filas = r.revisar.filter((x) => i.filtro === 'todas' || x.resultado === i.filtro);
    if (filas.length) {
      const clase = Object.fromEntries(TIPOS_INTRA);
      partes.push(el('h2', { text: 'Facturas para revisar' }));
      partes.push(el('div', { class: 'desliza' }, el('table', { class: 'tabla' },
        el('thead', {}, el('tr', {}, ...['Resultado', 'Emisor → receptor', 'Nº emitida', 'Nº recibida', 'Expedición', 'Diferencia', 'Qué pasa'].map((h) => el('th', { text: h, style: h === 'Diferencia' ? 'text-align: right' : '' })))),
        el('tbody', {}, ...filas.slice(0, 500).map((x) => el('tr', {},
          el('td', {}, el('span', { class: 'estado' }, punto(clase[x.resultado] || 'p-gris'), x.resultado)),
          el('td', {}, el('div', { text: x.emisor }), el('div', { class: 'nota', text: '→ ' + x.receptor })),
          el('td', { class: 'm', text: x.num_e || '' }), el('td', { class: 'm', text: x.num_r || '' }),
          el('td', { class: 'm', style: 'color: var(--texto-2)', text: x.fecha_e || x.fecha_r || '' }),
          el('td', { class: 'num', text: eur(x.dif) }), el('td', { style: 'max-width: 420px', text: x.que })))))));
      if (filas.length > 500) partes.push(el('div', { class: 'nota', text: 'Se ven las 500 primeras; el Excel las lleva todas.' }));
    }
  }
  return el('div', { class: 'pila' }, ...partes);
}

// ------------------------------------------------------------------ comparación con la contabilidad
async function cargarComparacion() {
  estado.comp = await api().comparacion();
  cambiaListaComp();
  if (estado.vista === 'comparar') pintar();
}

// lo que se deja al cambiar de lista: las recién marcadas ya no tienen por qué seguir a la vista
function cambiaListaComp() { estado.compTocadas.clear(); estado.compNota = null; estado.compConfirma = null; }

// marca (o quita la marca) y pone al día las cifras y esas filas, sin rehacer la lista: no se pierde el sitio
async function marcarRevisadas(xs, si, nota) {
  const c = estado.comp, claves = [...new Set(xs.map((x) => x.clave))];
  const r = await api().marcar_revisadas(claves, si, nota === undefined ? null : nota);
  if (!r.ok) cs.aviso(r.mensaje);
  if (estado.comp !== c) return r.ok;  // mientras tanto se ha cargado otra
  if (r.ok) {
    c.totales = r.totales; c.revisadas = r.revisadas;
    for (const x of c.incidencias) {
      if (!claves.includes(x.clave)) continue;
      if (!si && x.revisada) x.notaAntes = x.revisada.nota;  // por si ha sido sin querer: al volver a marcarla, la recupera
      x.revisada = r.marcas[x.clave] || null;
      estado.compTocadas.add(x.clave);
    }
  }
  if (estado.vista !== 'comparar') return r.ok;
  if (r.ok) $('#comp-resumen').replaceChildren(...resumenComp(c).filter(Boolean));
  rellenarTodasComp();
  for (const tr of document.querySelectorAll('#comp-tabla tr[data-clave]')) {
    if (claves.includes(tr.dataset.clave)) ponerFilaComp(tr, c.incidencias.find((x) => x.clave === tr.dataset.clave));
  }
  return r.ok;
}

function vistaComparar() {
  const c = estado.comp;
  if (!c) return cargando('Leyendo la última comparación…');
  const comparar = consulta() ? null : el('button', { class: 'btn', onclick: () => ir('comparar', 'flujo') }, c.hay ? 'Comparar de nuevo' : 'Comparar ahora');
  if (!c.hay && consulta()) {
    return el('div', { class: 'tarjeta pila' }, el('h2', { text: 'Aún no hay ninguna comparación' }),
      el('div', { style: 'max-width: 720px', text: 'La hace ' + estado.datos.equipo.quien + ' después de cada descarga, si tiene los libros de IVA en «2. Libros contables». Cuando la haga, la verás aquí.' }));
  }
  if (!c.hay) {
    return el('div', { class: 'tarjeta pila' }, el('h2', { text: 'Aún no has comparado con tu contabilidad' }),
      el('div', { style: 'max-width: 720px', text: 'Exporta de tu programa contable el libro de IVA (Excel o CSV) de emitidas y de recibidas y déjalo en la carpeta «2. Libros contables», dentro de la carpeta de cada sociedad (o en la raíz si trae todas). La primera vez te enseñará qué ha encontrado para que lo confirmes.' }),
      el('div', { class: 'botones' }, comparar, el('button', { class: 'btn2', onclick: () => ir('carpeta', 'accion') }, 'Abrir la carpeta')));
  }
  const busca = el('input', { class: 'campo', type: 'search', value: estado.compBusca, placeholder: 'Buscar por sociedad, factura o contraparte',
    'aria-label': 'Buscar en las facturas de la comparación', style: 'width: 340px',
    oninput: (ev) => { estado.compBusca = ev.target.value; cambiaListaComp(); rellenarTodasComp(); rellenarTablaComp(); } });
  const todas = el('div', { class: 'botones', id: 'comp-todas' }), tabla = el('div', { class: 'pila', id: 'comp-tabla' });
  rellenarTodasComp(todas);
  rellenarTablaComp(tabla);
  return el('div', { class: 'pila' }, el('section', { class: 'tarjeta pila', id: 'comp-resumen' }, ...resumenComp(c)),
    (c.incidencias || []).length ? el('div', { class: 'barra-datos' }, busca, todas) : null, tabla);
}

// las cifras de la comparación, sin contar las ya revisadas, y los filtros
function resumenComp(c) {
  const t = c.totales || {}, vistas = revisadasDe(c), numero = (n) => el('span', { class: 'm', text: ent(n) });
  const cuenta = Object.fromEntries(TIPOS_COMP.map(([k]) => [k, t[k] || 0]));
  const revisar = TIPOS_COMP.reduce((a, [k]) => a + cuenta[k], 0);
  const luego = t.proveedores_posteriores || 0;  // no se puede decir que falten: el libro aún no llega a su mes
  return [el('div', { class: 'botones', style: 'align-items: baseline' },
      el('h2', { class: 'grande' }, numero(revisar), revisar === 1 ? ' factura para revisar' : ' facturas para revisar'),
      el('span', { style: 'color: var(--texto-2)' }, 'de ', numero(t.facturas || 0), ' comparadas · ', numero(t.ok || 0), ' correctas · ',
        vistas ? [numero(vistas), vistas === 1 ? ' ya revisada · ' : ' ya revisadas · '] : null, 'comparación del ', el('span', { class: 'm', text: c.fecha }))),
    ...barraYLeyenda(TIPOS_COMP, cuenta, estado.compFiltro, (k) => { estado.compFiltro = k; cambiaListaComp(); pintar(); }, [
      ['excluidas', 'Excluidas del SII', t.excluidas || 0, EXCLUIDO, 'visto gris', 'No están en el SII porque tu contabilidad las marca para no enviarlas'],
      ['revisadas', 'Revisadas', vistas, VISTO, 'visto', 'Las que has marcado como revisadas']].filter(([k, , n]) => n || estado.compFiltro === k)),
    luego ? el('div', { class: 'nota' }, numero(luego), luego === 1 ? ' factura de proveedor es' : ' facturas de proveedores son',
      ' de un mes posterior a tu libro de IVA: no cuenta' + (luego === 1 ? '' : 'n') + ' hasta que lo actualices.') : null,
    c.marcas_ilegibles ? el('div', { class: 'nota texto-mal', text: 'No se puede leer qué facturas estaban revisadas: por ahora cuentan todas.' }) : null,
    el('div', { class: 'botones' },
      c.excel ? el('button', { class: 'btn2', onclick: async () => { if (!(await api().abrir(c.excel))) cs.aviso('No encuentro el informe: puede que lo hayas movido'); } }, 'Abrir el informe') : null,
      consulta() ? null : el('button', { class: 'btn', onclick: () => ir('comparar', 'flujo') }, 'Comparar de nuevo'),
      consulta() ? null : el('button', { class: 'enlace', onclick: () => verEquivalencias({ que: 'columnas' }, 'comparar') }, 'Cómo se lee tu libro'))];
}

// las facturas del filtro elegido que tienen lo que se busca. Las excluidas y las revisadas solo salen en su filtro, salvo las que
// se acaban de marcar: siguen donde estaban, por si ha sido sin querer
function filasComp() {
  const f = estado.compFiltro, q = sinTildes(estado.compBusca.trim());
  return (estado.comp.incidencias || []).filter((x) => {
    const tocada = x.clave && estado.compTocadas.has(x.clave);
    if (x.tipo === 'excluidas' && f !== 'excluidas') return false;
    if (f === 'revisadas' ? !x.revisada && !tocada : (x.revisada && !tocada) || (f !== 'todas' && x.tipo !== f)) return false;
    return !q || sinTildes([x.sociedad, x.numero, x.contraparte, x.detalle, x.nota, ...(x.difs || []).flat(), x.revisada && x.revisada.nota].join(' ')).includes(q);
  });
}

// marcar de una vez todas las de la lista (o quitarles la marca), con una pregunta antes. Solo con la lista acotada, a una
// clase o a lo que se busca: marcarlas todas juntas sería esconder lo que falta por mirar
function rellenarTodasComp(caja = $('#comp-todas')) {
  const c = estado.comp;
  if (!caja) return;
  if (!c.marcar || estado.compFiltro === 'excluidas') {
    caja.replaceChildren(...(c.antigua && !consulta() ? [el('span', { class: 'nota', text: 'Para marcar facturas como revisadas, compara de nuevo' })] : []));
    return;
  }
  const quitar = estado.compFiltro === 'revisadas', acotada = estado.compFiltro !== 'todas' || estado.compBusca.trim();
  const xs = filasComp().slice(0, 500).filter((x) => !!x.revisada === quitar), n = xs.length;
  if (n < 2 || !acotada) { estado.compConfirma = null; caja.classList.remove('confirma'); caja.replaceChildren(); return; }
  const cambiar = (v) => { estado.compConfirma = v; rellenarTodasComp(); };
  caja.classList.toggle('confirma', estado.compConfirma !== null);
  if (estado.compConfirma === null) {
    caja.replaceChildren(el('button', { class: 'btn2', onclick: () => cambiar('') },
      quitar ? 'Quitar la marca a las ' + ent(n) : 'Marcar las ' + ent(n) + ' como revisadas'));
    return;
  }
  const hazlo = async () => {
    const nota = estado.compConfirma.trim();
    estado.compConfirma = null;
    if (await marcarRevisadas(xs, !quitar, !quitar && nota ? nota : undefined)) {
      cs.aviso(quitar ? ent(n) + ' facturas vuelven a contar' : ent(n) + ' facturas marcadas como revisadas');
    }
  };
  caja.replaceChildren(el('span', { text: quitar ? '¿Quitar la marca a las ' + ent(n) + ' facturas de la lista? Se pierden sus notas.'
      : '¿Marcar como revisadas las ' + ent(n) + ' facturas de la lista?' }),
    quitar ? '' : el('input', { class: 'campo', value: estado.compConfirma, maxlength: '300', placeholder: 'Por qué están bien así (opcional)',
      'aria-label': 'Nota para todas', oninput: (ev) => { estado.compConfirma = ev.target.value; },
      onkeydown: (ev) => { if (ev.key === 'Enter') hazlo(); if (ev.key === 'Escape') cambiar(null); } }),
    el('button', { class: 'btn2', onclick: hazlo }, quitar ? 'Quitar la marca' : 'Marcarlas'),
    el('button', { class: 'btn2', onclick: () => cambiar(null) }, 'Cancelar'));
}

function rellenarTablaComp(caja = $('#comp-tabla')) {
  const c = estado.comp, filas = filasComp(), marcar = c.marcar && estado.compFiltro !== 'excluidas';  // en las excluidas no hay nada que revisar
  if (!caja) return;
  if (!filas.length) {
    caja.replaceChildren(...((c.incidencias || []).length ? [el('div', { class: 'nota', text: estado.compBusca.trim() ? 'Ninguna factura con «' + estado.compBusca.trim() + '»'
      : estado.compFiltro === 'revisadas' ? 'No hay ninguna factura marcada como revisada' : 'Nada que revisar aquí' })] : []));
    return;
  }
  const titulos = [...(marcar ? [['Revisada', 'col-casilla']] : []), ['Qué', 'col-que'], ['Sociedad y libro'], ['Factura y fecha', 'col-factura'],
    ['Contraparte'], ['Importe', 'col-importe'], ['Detalle', 'col-detalle']];
  caja.replaceChildren(el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-comp' + (marcar ? ' con-casilla' : '') },
    el('thead', {}, el('tr', {}, ...titulos.map(([text, clase]) => el('th', { text, class: clase })))),
    el('tbody', {}, ...filas.slice(0, 500).map((x) => {
      const [, txt, cl] = TIPOS_COMP.find(([k]) => k === x.tipo) || [x.tipo, x.tipo === 'excluidas' ? 'Excluida del SII' : x.tipo, 'p-gris'];
      const tr = el('tr', { 'data-clave': x.clave },
        marcar ? el('td', { class: 'col-casilla' }, el('input', { type: 'checkbox', 'aria-label': 'Revisada: factura ' + x.numero + ' de ' + (x.contraparte || x.sociedad),
          onchange: (ev) => marcarRevisadas([x], ev.target.checked, ev.target.checked && x.notaAntes ? x.notaAntes : undefined) })) : null,
        el('td', { class: 'col-que' }, el('span', { class: 'estado' }, punto(cl), el('span', { text: txt }))),
        el('td', {}, el('div', { text: x.sociedad || '' }), el('div', { class: 'nota', text: x.libro || '' })),
        el('td', { class: 'm' }, el('div', { text: x.numero || '' }), el('div', { class: 'nota', text: x.fecha || '' })),
        el('td', { text: x.contraparte || '' }), el('td', { class: 'num', text: eur(x.total) }), el('td', { class: 'col-detalle' }));
      ponerFilaComp(tr, x);
      return tr;
    })))), filas.length > 500 ? el('div', { class: 'nota', text: 'Se ven las 500 primeras; el informe las lleva todas.' }) : '');
}

// qué le pasa a una factura. A las de otro importe, en qué: lo que tiene el SII, lo que tiene el libro y la diferencia, en columnas
function detalleComp(x) {
  const linea = (celdas, rol) => el('div', { role: 'row' }, ...celdas.map((t, i) => el('span', { role: i ? rol : 'rowheader', text: t })));
  return [x.difs ? el('div', { class: 'difs', role: 'table', 'aria-label': 'En qué no coincide' },
    linea(['', 'En el SII', 'En tu libro', 'Diferencia'], 'columnheader'), ...x.difs.map((d) => linea(d, 'cell'))) : el('div', { text: x.detalle || '' }),
    x.nota ? el('div', { class: 'nota', text: x.nota }) : null].filter(Boolean);
}

// lo que cambia en la fila de una factura al marcarla: la casilla, el tono y, bajo el detalle, cuándo se revisó y su nota
function ponerFilaComp(tr, x) {
  tr.classList.toggle('revisada', !!x.revisada);
  const casilla = tr.querySelector('input[type=checkbox]');
  if (casilla) casilla.checked = !!x.revisada;
  const r = x.revisada, puede = estado.comp.marcar, partes = detalleComp(x);
  if (r && estado.compNota === x.clave) {
    const nota = el('input', { class: 'campo', value: r.nota, maxlength: '300', placeholder: 'Por qué está bien así', 'aria-label': 'Nota',
      onkeydown: (ev) => { if (ev.key === 'Enter') guardar(true); if (ev.key === 'Escape') guardar(false); } });
    const guardar = (si) => {
      estado.compNota = null;
      if (si && nota.value.trim() !== r.nota) marcarRevisadas([x], true, nota.value); else ponerFilaComp(tr, x);
    };
    partes.push(el('div', { class: 'marca-revisada' }, nota, el('button', { class: 'enlace', onclick: () => guardar(true) }, 'Guardar')));
    setTimeout(() => nota.focus());
  } else if (r) {
    partes.push(el('div', { class: 'marca-revisada', title: r.usuario ? 'La marcó ' + r.usuario : null },
      el('span', { text: 'Revisada el ' + r.fecha + (r.nota ? ': ' + r.nota : '') }),
      puede ? el('button', { class: 'enlace', onclick: () => { estado.compNota = x.clave; ponerFilaComp(tr, x); } }, r.nota ? 'Cambiar la nota' : 'Añadir una nota') : null));
  } else if (x.cambio && x.tipo !== 'excluidas') {
    partes.push(el('div', { class: 'marca-revisada', text: 'Revisada el ' + x.cambio + ', pero ha cambiado desde entonces' }));
  }
  tr.querySelector('.col-detalle').replaceChildren(...partes);
}

// ------------------------------------------------------------------ el IVA del mes
// el IVA de cada sociedad con su libro, casilla a casilla y comprobado con el SII (iva.py). Tres pantallas en una: el mes y las
// casillas de una sociedad, y los ficheros para la AEAT. A qué casillas va cada código de IVA, en «Equivalencias»
const ESTADOS_IVA = { lista: ['Lista', 'p-ok'], revisar: ['Falta revisar', 'p-aviso'], vacia: ['Sin facturas', 'p-gris'] };
const mayuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1);
const derecha = (i, desde) => (i >= desde ? 'text-align: right' : null);

async function cargarIva(mes, foco) {
  const I = estado.iva, n = ++I.n;
  const r = await api().iva_mes(mes || I.mes);
  if (n !== I.n) return;  // se ha pedido otro mes mientras tanto
  I.r = r;
  if (r.ok && r.mes) I.mes = r.mes;
  if (estado.vista !== 'iva' || I.que !== 'mes') return;
  pintar();
  const b = foco && $('#' + foco);
  if (b && !b.disabled) b.focus();
}
// de una pantalla del IVA a otra: se apunta de cuál se viene, para volver a ella
const NOMBRE_IVA = { mes: 'IVA del mes', presentar: 'Ficheros del 322 y el 353', el353: 'El 353 del grupo', el303: 'Ficheros del 303' };
function mostrarIva(que) {
  const I = estado.iva, P = I.pres, vale = P && P.r && P.r.mes === I.mes && P.del303 === (que === 'el303');  // lo del grupo y lo del 303 son dos cosas
  Object.assign(I, { que, ficha: null, grupo: null, pend: null });
  let carga;
  if (que === 'mes') { I.atras = []; carga = cargarIva(); } else { I.pres = Object.assign(VACIO_PRES(), { del303: que === 'el303', r: vale ? P.r : null }); carga = cargarPres(); }
  pintar();
  return carga;  // para esperar a que esté
}
const volverIva = () => mostrarIva(estado.iva.atras.pop() || 'mes');
function verPres(que) {
  const I = estado.iva;
  if (I.atras[I.atras.length - 1] === que) I.atras.pop();  // se viene de ahí: es volver
  else if (I.que !== 'sociedad') I.atras.push(I.que);  // a una sociedad no se vuelve, sino a donde se abrió
  return mostrarIva(que);
}
const verSociedad = (nif) => { estado.iva.atras.push(estado.iva.que); sociedadIva(nif); };
const cabeceraIva = (titulo, sub, accion) => cabeceraBeta('iva', volverIva, titulo, sub, accion, NOMBRE_IVA[estado.iva.atras[estado.iva.atras.length - 1]]);

function vistaIva() {
  const I = estado.iva;
  if (I.que === 'sociedad') return I.ficha ? vistaHoja() : [cabeceraIva(' '), cargando('Repartiendo las facturas…')];
  return I.que === 'presentar' ? vistaPresentar() : I.que === 'el353' ? vista353() : I.que === 'el303' ? vista303() : vistaMesIva();
}

// el mes que se ve y las flechas para cambiarlo: carga(mes, dónde se deja el foco)
function moverMes(r, carga) {
  const i = r.meses.indexOf(r.mes), mover = (d, id, nombre) => el('button', { id, class: 'mes-boton', 'aria-label': nombre, title: nombre, disabled: !r.meses[i + d], onclick: () => carga(r.meses[i + d], id) }, svg(d < 0 ? ICONOS.volver : FLECHA));
  return el('div', { class: 'elegir-mes', role: 'group', 'aria-label': 'Mes' }, mover(-1, 'iva-antes', 'Mes anterior'), el('span', { text: mayuscula(r.texto_mes) }), mover(1, 'iva-despues', 'Mes siguiente'));
}

// ---- el mes
function vistaMesIva() {
  const I = estado.iva, r = I.r;
  if (!r) return [cabeceraIva(), cargando('Leyendo tus libros de IVA…')];
  if (!r.ok) return [cabeceraIva(), el('div', { class: 'tarjeta', text: r.mensaje })];
  if (!r.meses.length) return [cabeceraIva(), sinLibrosIva(r)];
  const t = r.total, grupo = !!(r.grupo && r.grupo.sociedades.length), seSabe = r.grupo || r.sociedades.length === 1;  // si hay grupo o no
  const accion = el('div', { class: 'botones' }, moverMes(r, cargarIva), el('button', { class: 'btn2', onclick: () => verEquivalencias() }, 'Equivalencias'), seSabe ? el('button', { class: 'btn2', onclick: () => verPres(grupo ? 'presentar' : 'el303') }, 'Ficheros para la AEAT') : null);
  const suyas = r.sociedades.filter((s) => s.modelo === '322'), solas = r.sociedades.filter((s) => s.modelo === '303'), activas = r.sociedades.filter((s) => s.estado !== 'vacia');
  const faltan = activas.filter((s) => s.estado === 'revisar'), mal = activas.filter((s) => !s.cuadra), n = activas.reduce((a, s) => a + s.facturas, 0);
  const signo = t.resultado > 0 ? 'A ingresar' : t.resultado < 0 ? 'A tu favor' : 'Ni a ingresar ni a devolver';
  const kpis = el('div', { class: 'kpis' },
    kpi(grupo ? '353 del grupo' : r.sociedades.length === 1 ? 'Resultado del mes' : 'Suma de los resultados', eur(t.resultado), grupo ? signo + ': suma de ' + varios(suyas.length, 'modelo 322', 'modelos 322') : signo, r.mes_antes ? 'En ' + r.mes_antes + ', ' + eur(t.antes) : null, grupo ? el('button', { class: 'enlace', onclick: () => verPres('el353') }, 'Ver el 353') : null),
    kpi('Sociedades listas', activas.length - faltan.length + ' de ' + activas.length, !faltan.length ? 'Nada por revisar' : faltan.length === 1 ? 'Falta revisar ' + faltan[0].nombre : 'Faltan ' + faltan.length + ' por revisar'),
    kpi('Libro y SII', mal.length ? 'Cuadran ' + (activas.length - mal.length) + ' de ' + activas.length : 'Cuadran', varios(n, 'factura comparada', 'facturas comparadas')),
    kpi('Plazo', r.plazo, r.quedan > 1 ? 'Quedan ' + ent(r.quedan) + ' días' : r.quedan === 1 ? 'Termina mañana' : r.quedan === 0 ? 'Termina hoy' : 'Ya ha terminado', grupo ? (solas.length ? 'Para el 322, el 353 y el 303' : 'Para el 322 y el 353') : 'Para el 303'));
  const revisar = el('section', { class: 'tarjeta pila', 'aria-label': 'Por revisar' }, el('h2', { text: 'Por revisar' }), !r.avisos.length
    ? el('div', { class: 'todo-bien' }, punto('p-ok'), el('div', { text: 'Nada pendiente: todas cuadran con el SII y sus códigos están confirmados' })) : avisosIva(r.avisos));
  const parte = (titulo, sub, xs, total, extra) => el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: titulo }), el('div', { class: 'botones' }, el('span', { class: 'nota', text: sub }), extra)), tablaIva(xs, total));
  const cambiar = r.puede && r.sociedades.length > 1 && r.grupo ? el('button', { class: 'enlace', onclick: () => elegirGrupo(r) }, grupo ? 'Cambiar el grupo' : 'Tengo un grupo de IVA') : null;
  return [cabeceraIva(null, null, accion), el('div', { class: 'pila', style: 'gap: 24px' }, kpis, I.grupo || (!r.grupo && r.puede && r.sociedades.length > 1) ? tarjetaGrupo(r) : null, revisar,
    suyas.length ? parte('Grupo de IVA', 'Modelo 322 de cada sociedad y 353 del grupo', suyas, t, cambiar) : null,
    solas.length ? parte(suyas.length ? 'Fuera del grupo' : r.sociedades.length === 1 ? 'Tu sociedad' : 'Tus sociedades', 'Modelo 303', solas, null, suyas.length ? el('button', { class: 'enlace', onclick: () => verPres('el303') }, 'Ficheros del 303') : cambiar) : null,
    el('div', { class: 'nota' }, ...r.notas.map((t) => el('div', { text: t })), 'No se envía nada a la AEAT.'))];
}

function tablaIva(xs, total) {
  return el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-iva tabla-mes' },
    el('thead', {}, el('tr', {}, ...['Sociedad', 'Devengado', 'Deducible', 'Resultado', 'Libro y SII', 'Estado'].map((h, i) => el('th', { text: h, style: i > 0 && i < 4 ? 'text-align: right' : null })))),
    el('tbody', {}, ...xs.map((s) => {
      const [t, c] = ESTADOS_IVA[s.estado];
      return el('tr', {}, el('td', {}, el('button', { class: 'enlace', onclick: () => verSociedad(s.nif) }, s.nombre), s.dominante ? el('span', { class: 'chip', style: 'margin-left: 8px', text: 'Dominante' }) : null),
        el('td', { class: 'num', text: eur(s.devengado) }), el('td', { class: 'num', text: eur(s.deducible) }), el('td', { class: 'num', text: eur(s.resultado) }),
        el('td', {}, s.estado === 'vacia' ? '' : el('span', { class: 'estado' }, punto(s.cuadra ? 'p-ok' : 'p-mal'), s.cuadra ? 'Cuadran' : 'No cuadran')), el('td', {}, el('span', { class: 'estado' }, punto(c), t)));
    }), total ? el('tr', { class: 'fila-total' }, el('td', {}, el('button', { class: 'enlace', onclick: () => verPres('el353') }, 'Total del 353')), ...['devengado', 'deducible', 'resultado'].map((k) => el('td', { class: 'num', text: eur(total[k]) })), el('td'), el('td')) : null)));
}

// lo que hay por revisar: cada cosa lleva a donde se arregla
function avisosIva(avisos) {
  const va = { sociedad: (a) => verSociedad(a.nif), equivalencias: verEquivalencias, mes: () => mostrarIva('mes'), el353: () => verPres('el353'), iva: () => ir('iva', 'vista'), ue: (a) => sociedad349(a.x.nif, a.x.periodo),
    codigo: (a) => document.querySelector('[data-codigo="' + CSS.escape(a.codigo) + '"]').focus(), contacto: () => abrirContacto349({}) };
  return el('ul', { class: 'lista-revisar' }, ...avisos.map((a) => {
    const dentro = [punto(a.clase), el('span', { class: 'revisar-texto' }, el('span', { text: a.titulo }), a.detalle ? el('span', { class: 'nota', text: junto(a.detalle) }) : null), va[a.va] ? svg(FLECHA) : null];
    return el('li', {}, va[a.va] ? el('button', { class: 'revisar', onclick: () => va[a.va](a) }, ...dentro) : el('div', { class: 'revisar' }, ...dentro));
  }));
}

// sin libros, o con libros que todavía no se saben leer
function sinLibrosIva(r) {
  const hay = r.avisos.length;
  return el('div', { class: 'tarjeta pila' }, el('h2', { text: hay ? 'Falta decir cómo se lee tu libro de IVA' : 'Todavía no hay ningún libro de IVA' }),
    hay ? avisosIva(r.avisos) : el('div', { style: 'max-width: 720px', text: 'Las casillas se calculan con el mismo libro que usas para comparar. Expórtalo de tu programa contable (Excel o CSV), déjalo en «2. Libros contables» y vuelve aquí.' }),
    hay ? null : el('div', { class: 'botones' }, el('button', { class: 'btn2', onclick: () => ir('carpeta', 'accion') }, 'Abrir la carpeta')));
}

// qué sociedades presentan el 322: se pregunta una vez y se puede cambiar
function elegirGrupo(r) {
  const g = r.grupo && r.grupo.sociedades.length ? r.grupo : { sociedades: [], dominante: '' };
  estado.iva.grupo = { marcadas: new Set(g.sociedades), dominante: g.dominante };
  pintar();
  const c = $('#iva-grupo input'); if (c) c.focus();
}
function tarjetaGrupo(r) {
  const G = estado.iva.grupo, guardar = async (nifs, dominante) => {
    const x = await api().iva_grupo(nifs, dominante);
    if (!x.ok) { cs.aviso(x.mensaje); return; }
    estado.iva.grupo = null; cargarIva();
  };
  if (!G) {
    return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: '¿Tienes un grupo de IVA?' }), el('div', { style: 'max-width: 720px', text: 'Las sociedades de un grupo de IVA presentan el modelo 322 cada mes y la dominante, además, el 353. Las demás presentan el 303. Se pregunta solo una vez.' }),
      el('div', { class: 'botones' }, el('button', { class: 'btn', onclick: () => elegirGrupo(r) }, 'Sí, elegir las sociedades'), el('button', { class: 'btn2', onclick: () => guardar([], '') }, 'No, todas presentan el 303')));
  }
  const xs = r.sociedades, todas = G.marcadas.size === xs.length;
  return el('section', { class: 'tarjeta pila', id: 'iva-grupo' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Sociedades del grupo de IVA' }),
    el('button', { class: 'enlace', onclick: () => { G.marcadas = new Set(todas ? [] : xs.map((s) => s.nif)); pintar(); } }, todas ? 'Quitar todas' : 'Marcar todas')),
    el('div', { class: 'lista-grupo' }, ...xs.map((s) => el('label', { class: 'casilla-texto' }, el('input', { type: 'checkbox', checked: G.marcadas.has(s.nif),
      onchange: (ev) => { if (ev.target.checked) G.marcadas.add(s.nif); else G.marcadas.delete(s.nif); const k = [...document.querySelectorAll('#iva-grupo input')].indexOf(ev.target); pintar(); document.querySelectorAll('#iva-grupo input')[k].focus(); } }), s.nombre))),
    G.marcadas.size ? el('label', { class: 'campo-r', style: 'max-width: 420px; flex: none' }, el('span', { class: 'etiqueta', text: 'La dominante, que presenta el 353' }),
      el('select', { class: 'campo', onchange: (ev) => { G.dominante = ev.target.value; } }, el('option', { value: '', text: 'Elige una' }), ...xs.filter((s) => G.marcadas.has(s.nif)).map((s) => el('option', { value: s.nif, text: s.nombre, selected: s.nif === G.dominante })))) : null,
    el('div', { class: 'botones' }, el('button', { class: 'btn', onclick: () => guardar([...G.marcadas], G.dominante) }, 'Guardar'), el('button', { class: 'btn2', onclick: () => { estado.iva.grupo = null; pintar(); } }, 'Cancelar')));
}

// ---- los ficheros del 322 y del 353 para la web de la AEAT, y si lo presentado es lo calculado (presentar.py): los tres pasos, cada
// sociedad con lo suyo y el 353 del grupo. Y lo mismo para el 303 de las que no están en un grupo (presentar303.py)
const VACIO_PRES = () => ({ r: null, del303: false, datos: null, just: null, abierta: null, lectura: null, ocupado: '' });
const FICHERO_IVA = { no: ['', 'p-aviso'], falta: ['Sin preparar', 'p-gris'], hecho: ['Preparado', 'p-curso'], viejo: ['Ha cambiado: prepáralo otra vez', 'p-aviso'], presentado: ['Presentado', 'p-ok'] };
const TIPO_IVA = { I: 'A ingresar', C: 'A compensar', D: 'A devolver', N: 'Ni a ingresar ni a devolver' };
const suModelo = () => (estado.iva.pres.del303 ? '303' : '322');  // el de cada sociedad, en la pantalla de los ficheros
const laQueCorrige = (modelo) => (modelo === '303' ? 'rectificativa' : 'complementaria');

async function cargarPres(mes, foco) {
  const I = estado.iva, n = ++I.n, r = await (I.pres.del303 ? api().iva_303(mes || I.mes) : api().iva_presentar(mes || I.mes));
  if (n !== I.n) return;
  I.pres.r = r;
  if (r.ok) I.mes = r.mes;
  if (estado.vista !== 'iva' || !['presentar', 'el353', 'el303'].includes(I.que)) return;
  pintar();
  const b = foco && $('#' + foco);
  if (b && !b.disabled) b.focus();
}

// al volver, la pantalla se pone al día
async function hacerPres(que, pide, alSalir) {
  const r = await pedir(estado.iva.pres, que, pide);
  if (!r) return;
  if (alSalir) alSalir(r);
  await cargarPres();
}
const ficherosPres = (modelo) => hacerPres(modelo, () => api().iva_ficheros(modelo, estado.iva.mes), (r) => cs.aviso(modelo === '353' ? 'Fichero del 353 guardado: se ha abierto su carpeta'
  : varios(r.hechos, 'fichero guardado', 'ficheros guardados') + (r.mal.length ? ' y ' + ent(r.mal.length) + ' sin hacer' : '') + ': se ha abierto su carpeta'));
const compPres = (modelo, nif) => hacerPres('comp' + modelo + nif, () => api().iva_complementaria(modelo, nif, estado.iva.mes), () => cs.aviso(mayuscula(laQueCorrige(modelo)) + ' guardada: se ha abierto su carpeta'));
const pdfPres = () => hacerPres('pdf', () => api().iva_pdf(), (r) => { if (r.leidos.length || r.mal.length) { estado.iva.pres.lectura = r; estado.iva.pres.datos = null; } });

// los dos primeros pasos, iguales para el 322 y para el 303: un fichero por sociedad y los PDF de lo presentado. dice: para qué sirven los PDF
function botonPres(que, texto, hacer, fuerte, quieto) {
  const P = estado.iva.pres;
  return P.r.puede ? el('div', { class: 'boton-paso' }, el('button', { class: fuerte ? 'btn' : 'btn2', disabled: !!P.ocupado || !!quieto, onclick: hacer }, P.ocupado === que ? 'Un momento…' : texto)) : null;
}
function pasosPres(sinDatos, dice) {
  const xs = estado.iva.pres.r.sociedades, modelo = suModelo(), todos = (f) => ent(xs.filter(f).length) + ' de ' + ent(xs.length), listo = (s) => ['hecho', 'presentado'].includes(s.fichero);
  const porHacer = xs.some((s) => ['falta', 'viejo'].includes(s.fichero)), una = xs.length === 1;
  return [kpi(una ? '1. El fichero' : '1. Un fichero por sociedad', !una ? todos(listo) : listo(xs[0]) ? 'Preparado' : 'Sin preparar', 'En la web de la AEAT: Importar, repasar y presentar.', enlaceAeat('modelo' + modelo, 'Abrir el ' + modelo + ' en la AEAT'),
    xs.every((s) => s.presentado) ? null : botonPres(modelo, xs.some(listo) && !porHacer ? (una ? 'Prepararlo otra vez' : 'Prepararlos otra vez') : una ? 'Preparar el fichero' : 'Preparar los ficheros', () => ficherosPres(modelo), porHacer && !sinDatos, sinDatos)),
  kpi('2. El PDF que da la AEAT', !una ? todos((s) => s.presentado) : xs[0].presentado ? 'Añadido' : 'Sin añadir', dice, botonPres('pdf', 'Añadir los PDF', pdfPres, !porHacer && xs.some((s) => s.fichero === 'hecho')))];
}
// lo que conviene mirar antes de presentar, en los dos casos
function avisosPres(r) {
  const revisar = r.sociedades.filter((s) => s.revisar && !s.presentado);
  return [
    revisar.length ? { clase: 'p-aviso', titulo: revisar.length === 1 ? 'Falta revisar ' + revisar[0].nombre : 'Faltan ' + ent(revisar.length) + ' sociedades por revisar', detalle: (revisar.length === 1 ? 'No cuadra con el SII o tiene' : 'No cuadran con el SII o tienen') + ' códigos sin confirmar. Míralo antes de presentar', va: 'mes' } : null,
    r.sin_libro.length ? { clase: 'p-aviso', titulo: 'El volumen de operaciones del año no está entero', detalle: 'En tus libros no hay nada de ' + r.sin_libro.join(', ') + '. Súmalo con un ajuste en las casillas del año', va: '' } : null].filter(Boolean);
}
const NADA_SE_ENVIA = 'Desde aquí no se envía nada: los importas y los presentas tú en la web de la AEAT';
const DONDE_PRES = 'Los ficheros se guardan en «3. Informes», en la carpeta del IVA del mes. La prorrata y los sectores diferenciados se rellenan en la web de la AEAT.';

function vistaPresentar() {
  const I = estado.iva, P = I.pres, r = P.r, titulo = 'Ficheros del 322 y el 353';
  if (!r) return [cabeceraIva(titulo), cargando('Mirando cómo va el mes…')];
  if (!r.ok) return [cabeceraIva(titulo), el('div', { class: 'tarjeta', text: r.mensaje })];
  const a = r.agregado, sinDatos = !r.datos.numero;
  const pasos = el('div', { class: 'kpis pasos-iva' }, ...pasosPres(sinDatos, 'Trae el justificante, que va en el 353, y sirve para comprobar que se presentó lo calculado. Solo se lee.'),
    kpi('3. El 353 del grupo', eur(a.declarado === null ? a.casillas['5'] : a.declarado), a.presentado ? 'Presentado' + (a.presentado.cuando ? ' el ' + a.presentado.cuando : '') + (a.complementaria && a.falta > 0 ? '. Toca una complementaria' : '') : TIPO_IVA[a.tipo] + '. ' + (sinDatos ? '' : a.motivo),
      el('button', { class: 'enlace', onclick: () => verPres('el353') }, 'Ver el 353'), a.presentado ? null : botonPres('353', 'Preparar el fichero', () => ficherosPres('353'), a.fichero === 'falta' || a.fichero === 'viejo', a.fichero === 'no')));
  const avisos = [...avisosPres(r),
    a.complementaria ? { clase: 'p-mal', titulo: 'El 353 se presentó por ' + (a.falta > 0 ? 'menos' : 'más') + ' de lo que sale ahora', detalle: a.falta > 0 ? 'Faltan ' + eur(a.falta) + ': toca una complementaria' : 'Sobran ' + eur(-a.falta) + ': se corrige con una rectificación, no con una complementaria', va: 'el353' }
      : a.repaso && a.repaso.length ? { clase: 'p-mal', titulo: 'El 353 presentado no coincide con los 322', detalle: 'Mira en qué, y cuál de los dos hay que corregir', va: 'el353' } : null].filter(Boolean);
  return [cabeceraIva(titulo, NADA_SE_ENVIA, moverMes(r, cargarPres)),
    el('div', { class: 'pila', style: 'gap: 24px' }, pasos, P.lectura ? lecturaPres() : null, P.datos ? datosPres() : sinDatos ? faltanPres() : null,
      avisos.length ? el('section', { class: 'tarjeta' }, avisosIva(avisos)) : null,
      el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'El 322 de cada sociedad' }), sinDatos || P.datos ? null : el('div', { class: 'botones' },
        el('span', { class: 'nota', text: 'Grupo ' + r.datos.numero + (r.datos.redeme ? ', en el REDEME' : '') }), r.puede ? el('button', { class: 'enlace', onclick: () => abrirDatosPres() }, 'Datos del grupo') : null)), tablaPres(r, sinDatos)),
      el('div', { class: 'nota', text: DONDE_PRES }))];
}

// el 303 de las sociedades que no están en un grupo: sus ficheros, lo presentado y, de cada una, si sale a ingresar, a compensar o a devolver
function vista303() {
  const I = estado.iva, P = I.pres, r = P.r, titulo = 'Ficheros del 303';
  if (!r) return [cabeceraIva(titulo), cargando('Mirando cómo va el mes…')];
  if (!r.ok) return [cabeceraIva(titulo), el('div', { class: 'tarjeta', text: r.mensaje })];
  const xs = r.sociedades, t = r.total, una = xs.length === 1, faltan = xs.filter((s) => !r.datos[s.nif].sabido), sinDatos = faltan.length === xs.length;
  const demas = [t.compensar ? 'A compensar, ' + eur(t.compensar) : '', t.devolver ? 'A devolver, ' + eur(t.devolver) : ''].filter(Boolean).join('. ');
  const pasos = el('div', { class: 'kpis pasos-iva' }, ...pasosPres(sinDatos, 'Sirve para comprobar que se presentó lo calculado, y de él salen las cuotas a compensar del mes siguiente. Solo se lee.'),
    una ? kpi('Resultado', eur(xs[0].resultado), TIPO_IVA[xs[0].tipo], el('button', { class: 'enlace', onclick: () => verSociedad(xs[0].nif) }, 'Ver su 303')) : kpi('A ingresar', eur(t.ingresar), demas || 'Nada a compensar ni a devolver'));
  const sin = xs.filter((s) => !s.saldo.origen && !s.presentado), avisos = [...avisosPres(r), sin.length ? { clase: 'p-aviso', titulo: sin.length === 1 ? sin[0].nombre + ': ¿quedaban cuotas a compensar de ' + r.mes_antes + '?' : '¿Quedaban cuotas a compensar de ' + r.mes_antes + ' en ' + ent(sin.length) + ' sociedades?',
    detalle: 'Añade el PDF de ese mes o escríbelas en la pantalla de ' + (sin.length === 1 ? 'la sociedad' : 'cada una') + '. Si no quedaba ninguna, escribe 0', va: sin.length === 1 ? 'sociedad' : '', nif: sin[0].nif } : null].filter(Boolean);
  return [cabeceraIva(titulo, NADA_SE_ENVIA, moverMes(r, cargarPres)),
    el('div', { class: 'pila', style: 'gap: 24px' }, pasos, P.lectura ? lecturaPres() : null, P.datos ? datos303() : faltan.length ? faltan303(una ? 'tu sociedad' : faltan.length === 1 ? faltan[0].nombre : ent(faltan.length) + ' sociedades') : null,
      avisos.length ? el('section', { class: 'tarjeta' }, avisosIva(avisos)) : null,
      el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: una ? 'El 303 de tu sociedad' : 'El 303 de cada sociedad' }), sinDatos || P.datos || !r.puede ? null : el('button', { class: 'enlace', onclick: () => abrirDatos303() }, una ? 'Datos de la sociedad' : 'Datos de las sociedades')), tablaPres(r, sinDatos)),
      el('div', { class: 'nota' }, r.sin_nada.length ? el('div', { text: (r.sin_nada.length === 1 ? r.sin_nada[0] + ' no sale: no tiene' : r.sin_nada.join(', ') + ' no salen: no tienen') + ' ninguna factura en tus libros ni en el SII.' }) : null, DONDE_PRES + ' También el 303 de quien lleva el SII por decisión propia: lo presenta cada trimestre, y aquí se hacen los mensuales.'))];
}
function faltan303(de) {
  const P = estado.iva.pres;
  return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'Faltan los datos de ' + de }), el('div', { style: 'max-width: 760px', text: 'El fichero dice si la sociedad está en el registro de devolución mensual (REDEME). Si añades el PDF de su último 303, sale de ahí, y también las cuotas a compensar que quedaran.' }),
    P.r.puede ? el('div', { class: 'botones' }, el('button', { class: 'btn', disabled: !!P.ocupado, onclick: pdfPres }, P.ocupado === 'pdf' ? 'Un momento…' : 'Añadir los PDF'), el('button', { class: 'btn2', onclick: () => abrirDatos303() }, 'Escribirlos')) : null);
}
// nif: el de la que se quiere escribir la cuenta
function abrirDatos303(nif) {
  const P = estado.iva.pres;
  P.datos = Object.fromEntries(P.r.sociedades.map((s) => { const d = P.r.datos[s.nif]; return [s.nif, { redeme: d.redeme, cuenta: deCuatro(d.cuenta), actividad: d.actividad.length ? [...d.actividad] : ['', ''] }]; }));
  pintar(); $(P.datos[nif] ? '#cuenta-' + nif : '#pres-datos input').focus();
}
// una cuenta, como se escribe: de cuatro en cuatro. Y dónde se pone
const deCuatro = (t) => t.replace(/(.{4})(?=.)/g, '$1 ');
const campoCuenta = (o) => campo(Object.assign({ class: 'campo m', maxlength: '40', placeholder: 'ES00 0000 0000 0000 0000 0000', spellcheck: 'false', autocomplete: 'off' }, o));
function datos303() {
  const P = estado.iva.pres, D = P.datos, r = P.r, guardar = () => hacerPres('datos', () => api().iva_datos_303(D), () => { P.datos = null; });
  return el('section', { class: 'tarjeta pila', id: 'pres-datos' }, el('div', { class: 'pila-8' }, el('h2', { text: r.sociedades.length === 1 ? 'Datos de la sociedad' : 'Datos de las sociedades' }), el('div', { class: 'nota', text: 'Salen del último 303 que hayas añadido, menos la cuenta. Lo que escribas aquí manda sobre él.' })),
    el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-actividad del-303' }, el('thead', {}, el('tr', {}, ...['Sociedad', 'REDEME', 'Cuenta para devoluciones (IBAN)', 'Actividad', 'Epígrafe del IAE'].map((h) => el('th', { text: h })))),
      el('tbody', {}, ...r.sociedades.map((s) => el('tr', {}, el('td', { text: s.nombre }),
        el('td', {}, el('input', { type: 'checkbox', checked: D[s.nif].redeme, 'aria-label': 'En el registro de devolución mensual, ' + s.nombre, onchange: (ev) => { D[s.nif].redeme = ev.target.checked; } })),
        el('td', {}, campoCuenta({ id: 'cuenta-' + s.nif, value: D[s.nif].cuenta, 'aria-label': 'Cuenta para devoluciones de ' + s.nombre, oninput: (ev) => { D[s.nif].cuenta = ev.target.value; } })), ...celdasActividad(s, D[s.nif].actividad)))))),
    el('div', { class: 'nota', text: 'REDEME: puede pedir la devolución cada mes. La cuenta solo hace falta si la AEAT tiene que devolver dinero, y se guarda con los demás datos del IVA. La actividad y el epígrafe solo van en el fichero de diciembre, con el volumen de operaciones del año.' }),
    guardarOCancelar(P, 'datos', guardar));
}

// sinDatos: lo que falta ya se dice arriba, una vez
function tablaPres(r, sinDatos) {
  const P = estado.iva.pres, corrige = laQueCorrige(suModelo());
  return el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-pres' },
    el('thead', {}, el('tr', {}, ...['Sociedad', 'Resultado', 'Estado', 'Justificante', 'Lo presentado'].map((h, i) => el('th', { text: h, style: i === 1 ? 'text-align: right' : null })))),
    el('tbody', {}, ...r.sociedades.flatMap((s) => {
      const [t, c] = FICHERO_IVA[s.fichero], p = s.presentado, x = s.comparacion, abierta = P.abierta === s.nif;
      return [el('tr', {}, el('td', {}, el('button', { class: 'enlace', onclick: () => verSociedad(s.nif) }, s.nombre), s.dominante ? el('span', { class: 'chip', style: 'margin-left: 8px', text: 'Dominante' }) : null),
        el('td', { class: 'num' }, eur(s.resultado), s.tipo ? el('div', { class: 'nota', text: s.tipo === 'N' ? 'Sin resultado' : TIPO_IVA[s.tipo] }) : null),
        el('td', {}, el('span', { class: 'estado estado-largo' }, punto(sinDatos && !p ? 'p-gris' : c), sinDatos && !p ? 'Sin preparar' : s.motivo || t), p && p.cuando ? el('div', { class: 'nota bajo-punto', text: 'El ' + p.cuando }) : null,
          s.complementaria && NOTA_COMP[s.complementaria.fichero] ? el('div', { class: 'nota bajo-punto', text: mayuscula(corrige) + NOTA_COMP[s.complementaria.fichero] }) : null),
        el('td', {}, P.just && P.just.nif === s.nif ? justificantePres(s) : p ? [el('span', { class: 'm', text: p.justificante }), p.complementaria ? el('div', { class: 'nota', text: mayuscula(corrige) }) : null,
          p.a_mano && r.puede ? el('div', {}, el('button', { class: 'enlace', onclick: () => escribirJust(s, p.justificante) }, 'Cambiarlo')) : null]
          : r.puede ? el('button', { class: 'enlace', onclick: () => escribirJust(s, '') }, 'Escribirlo a mano') : ''),
        el('td', {}, !p ? '' : !x || !x.casillas.length ? el('span', { class: 'estado estado-largo' }, punto(comoSePresento(x)[0]), comoSePresento(x)[1])
          : el('button', { class: 'enlace estado estado-largo', 'data-nif': s.nif, 'aria-expanded': abierta ? 'true' : 'false', onclick: () => { P.abierta = abierta ? null : s.nif; pintar(); document.querySelector('[data-nif="' + s.nif + '"]').focus(); } },
            punto(comoSePresento(x)[0]), comoSePresento(x)[1]))),
      abierta && x ? el('tr', { class: 'abierta' }, el('td', { colspan: '5' }, distintasPres(s))) : null];
    }))));
}

const NOTA_COMP = { hecho: ' preparada', viejo: ': prepárala otra vez' };
const NO_BAJA = 'Una complementaria no vale para bajar el resultado: eso se pide a la AEAT como una rectificación.';
// el botón de la complementaria o la rectificativa de un modelo o, si no se puede hacer, por qué. k: {fichero, motivo}
function botonComp(modelo, nif, k) {
  const P = estado.iva.pres, que = 'comp' + modelo + nif, hecha = k.fichero === 'hecho';
  if (k.fichero === 'no') return el('div', { text: k.motivo });
  return el('div', { class: 'pila-8' }, hecha ? el('div', { text: 'Está con los demás ficheros. Impórtala, preséntala y añade su PDF.' }) : null,
    P.r.puede ? el('div', {}, el('button', { class: 'btn2', disabled: !!P.ocupado, onclick: () => compPres(modelo, nif) }, P.ocupado === que ? 'Un momento…' : hecha ? 'Prepararla otra vez' : 'Preparar la ' + laQueCorrige(modelo))) : null);
}

function distintasPres(s) {
  const x = s.comparacion, igual = Math.abs(x.diferencia) < 1, modelo = suModelo(), del303 = modelo === '303', que = x.centimos ? 'Es redondeo: no hay que hacer nada.'
    : igual ? 'Lo que se paga no cambia: son casillas informativas o importes que van en otra. Si hace falta corregirlas, ' + (del303 ? 'con una rectificativa.' : 'la web de la AEAT admite una complementaria con el mismo resultado.')
      : x.diferencia < 0 ? 'Se declaró menos de lo que sale ahora. Si tu libro está bien, toca una ' + laQueCorrige(modelo) + '.' : 'Se declaró más de lo que sale ahora. ' + (del303 ? 'Si tu libro está bien, una rectificativa lo corrige y pide lo que se pagó de más.' : NO_BAJA);
  return el('div', { class: 'pila-8' }, el('div', { text: que }), el('table', { class: 'tabla llana' }, el('thead', {}, el('tr', {}, ...['Concepto', 'Casilla', 'Calculado', 'Presentado'].map((h, i) => el('th', { text: h, style: derecha(i, 2) })))),
    el('tbody', {}, ...x.casillas.map((c) => el('tr', {}, el('td', { text: c.texto }), el('td', { class: 'm nota', text: c.casilla ? '[' + c.casilla + ']' : '' }), el('td', { class: 'num', text: eur(c.calculado) }), el('td', { class: 'num', text: eur(c.presentado) }))))),
    s.complementaria && (igual || x.diferencia < 0 || del303) ? botonComp(modelo, s.nif, s.complementaria) : null);
}

// el justificante de un 322 o de un 303 cuyo PDF no se puede leer
const escribirJust = (s, v) => { estado.iva.pres.just = { nif: s.nif, v }; pintar(); $('#pres-just').focus(); };
function justificantePres(s) {
  const P = estado.iva.pres, guardar = () => hacerPres('just', () => api().iva_justificante(s.nif, estado.iva.mes, P.just.v), () => { P.just = null; });
  return el('div', { class: 'pila-8' }, campo({ id: 'pres-just', value: P.just.v, inputmode: 'numeric', maxlength: '20', placeholder: suModelo() + '…', 'aria-label': 'Justificante del ' + suModelo() + ' de ' + s.nombre, oninput: (ev) => { P.just.v = ev.target.value; },
    onkeydown: (ev) => { if (ev.key === 'Enter') guardar(); if (ev.key === 'Escape') { P.just = null; pintar(); } } }),
    el('div', { class: 'botones' }, el('button', { class: 'enlace', onclick: guardar }, 'Guardar'), el('button', { class: 'enlace', onclick: () => { P.just = null; pintar(); } }, 'Cancelar')));
}

function lecturaPres() {
  const P = estado.iva.pres, l = P.lectura.leidos, meses = [...new Set(l.map((x) => x.mes))].sort(), n = (m, k) => l.filter((x) => x.mes === m && x.modelo === k).length;
  const cosas = (m) => { const xs = [...['322', '303'].map((k) => (n(m, k) ? varios(n(m, k), 'modelo ' + k, 'modelos ' + k) : '')), n(m, '353') ? 'el 353' : ''].filter(Boolean); return xs.length > 1 ? xs.slice(0, -1).join(', ') + ' y ' + xs[xs.length - 1] : xs[0]; };
  return lecturaPdf(P, meses.map((m) => mayuscula(mesLargo(m)) + ': ' + cosas(m)));
}

// lo que piden los ficheros y no está en el libro: sale de los PDF ya presentados o se escribe
function faltanPres() {
  const P = estado.iva.pres;
  return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'Faltan los datos del grupo' }), el('div', { style: 'max-width: 760px', text: 'Los ficheros piden el número del grupo y si está en el registro de devolución mensual. Si añades los PDF del último mes que presentaste (los 322 y el 353), salen de ahí, y también las cuotas a compensar que quedaran.' }),
    estado.iva.pres.r.puede ? el('div', { class: 'botones' }, el('button', { class: 'btn', disabled: !!P.ocupado, onclick: pdfPres }, P.ocupado === 'pdf' ? 'Un momento…' : 'Añadir los PDF'), el('button', { class: 'btn2', onclick: () => abrirDatosPres() }, 'Escribirlos')) : null);
}
function abrirDatosPres(laCuenta) {
  const P = estado.iva.pres, d = P.r.datos, s = (v) => (v === undefined ? '100' : String(v).replace('.', ','));
  P.datos = { numero: d.numero, redeme: d.redeme, cuenta: deCuatro(d.cuenta), participacion: Object.fromEntries(P.r.sociedades.map((x) => [x.nif, s(d.participacion[x.nif])])), actividad: Object.fromEntries(P.r.sociedades.map((x) => [x.nif, [...(d.actividad[x.nif] || ['', ''])]])) };
  pintar(); $(laCuenta ? '#pres-cuenta' : '#pres-datos input').focus();
}
// la actividad de una sociedad y su epígrafe del IAE. x: [código, epígrafe], donde se guarda lo que se escriba
function celdasActividad(s, x) {
  return [el('td', {}, el('select', { class: 'campo', 'aria-label': 'Actividad de ' + s.nombre, onchange: (ev) => { x[0] = ev.target.value; } }, el('option', { value: '', text: 'Sin elegir' }), ...estado.iva.pres.r.actividades.map(([k, t]) => el('option', { value: k, text: k + ' · ' + t, selected: k === x[0] })))),
    el('td', {}, campo({ class: 'campo m', inputmode: 'numeric', maxlength: '6', value: x[1], 'aria-label': 'Epígrafe del IAE de ' + s.nombre, oninput: (ev) => { x[1] = ev.target.value; } }))];
}
function datosPres() {
  const P = estado.iva.pres, D = P.datos, r = P.r, guardar = () => hacerPres('datos', () => api().iva_datos_grupo(D), () => { P.datos = null; });
  return el('section', { class: 'tarjeta pila', id: 'pres-datos' }, el('div', { class: 'pila-8' }, el('h2', { text: 'Datos del grupo' }), el('div', { class: 'nota', text: 'Salen de los últimos PDF que hayas añadido, menos la cuenta. Lo que escribas aquí manda sobre ellos.' })),
    el('div', { class: 'fila-datos' }, el('label', { class: 'campo-r', style: 'flex: 0 1 220px' }, el('span', { class: 'etiqueta', text: 'Número del grupo' }), campo({ value: D.numero, maxlength: '12', placeholder: 'IVA0123/26', oninput: (ev) => { D.numero = ev.target.value; } })),
      el('label', { class: 'campo-r', style: 'flex: 0 1 292px' }, el('span', { class: 'etiqueta', text: 'Cuenta para devoluciones (IBAN)' }), campoCuenta({ id: 'pres-cuenta', value: D.cuenta, oninput: (ev) => { D.cuenta = ev.target.value; } })),
      el('label', { class: 'casilla-texto' }, el('input', { type: 'checkbox', checked: D.redeme, onchange: (ev) => { D.redeme = ev.target.checked; } }), 'En el registro de devolución mensual (REDEME)')),
    el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-actividad' }, el('thead', {}, el('tr', {}, ...['Sociedad', 'Participación de la dominante, %', 'Actividad', 'Epígrafe del IAE'].map((h) => el('th', { text: h })))),
      el('tbody', {}, ...r.sociedades.map((s) => el('tr', {}, el('td', { text: s.nombre }), el('td', {}, s.dominante ? el('span', { class: 'nota', text: 'Es la dominante' }) : campo({ class: 'campo importe', inputmode: 'decimal', value: D.participacion[s.nif], 'aria-label': 'Participación en ' + s.nombre, oninput: (ev) => { D.participacion[s.nif] = ev.target.value; } })),
        ...celdasActividad(s, D.actividad[s.nif])))))),
    el('div', { class: 'nota', text: 'La cuenta solo hace falta si pedís la devolución. La actividad y el epígrafe solo van en el fichero de diciembre, que lleva el volumen de operaciones del año.' }),
    guardarOCancelar(P, 'datos', guardar));
}

// ---- las cuotas a compensar, en el 353 y en el 303: de dónde salen las de meses anteriores, y cambiarlas. o: {origen, pendientes, falta: qué se dice si no se
// sabe, puede, guardar}
function pendientesIva(o) {
  const I = estado.iva;
  if (I.pend !== null) {
    return el('div', { class: 'botones', style: 'padding: 4px 0' }, campo({ id: 'iva-pend', class: 'campo importe', style: 'width: 132px', inputmode: 'decimal', value: I.pend, placeholder: '0,00', 'aria-label': 'Cuotas a compensar de meses anteriores',
      oninput: (ev) => { I.pend = ev.target.value; }, onkeydown: (ev) => { if (ev.key === 'Enter') o.guardar(I.pend); if (ev.key === 'Escape') { I.pend = null; pintar(); } } }), el('button', { class: 'enlace', onclick: () => o.guardar(I.pend) }, 'Guardar'),
      el('button', { class: 'enlace', onclick: () => { I.pend = null; pintar(); } }, 'Cancelar'), el('div', { class: 'nota', text: 'En blanco, las del mes anterior' }));
  }
  const escrito = o.origen === 'a_mano' ? 'Escritas a mano' : o.origen || o.falta;
  return escrito || o.puede ? el('div', { class: 'nota' }, escrito ? escrito + '. ' : '', o.puede ? el('button', { class: 'enlace', onclick: () => { I.pend = escritasIva(o); pintar(); $('#iva-pend').focus(); } }, o.origen ? 'Cambiarlas' : 'Escribir las que quedaban') : null) : null;
}
const escritasIva = (o) => (o.origen === 'a_mano' ? fmt.format(o.pendientes) : '');  // las que se han escrito, tal como se escriben
// y lo que sale a favor: guardarlo para los meses siguientes o pedir que lo devuelvan, y en qué cuenta. escribirla: a dónde se va a ponerla
const devolverIva = (devolver, guardar, cuenta, escribirla) => el('div', { class: 'pila-8', style: 'padding: 8px 12px 12px' }, ...[[false, 'Compensar en los meses siguientes'], [true, 'Pedir la devolución']].map(([v, t]) => el('label', { class: 'casilla-texto' },
  el('input', { type: 'radio', name: 'iva-dev', checked: devolver === v, onchange: () => guardar(v) }), t)),
  devolver ? el('div', { class: 'nota' }, ...(cuenta ? ['En la cuenta ', el('span', { class: 'm', text: deCuatro(cuenta) }), '. '] : ['Falta la cuenta en la que la AEAT devuelve el dinero. ']), el('button', { class: 'enlace', onclick: escribirla }, cuenta ? 'Cambiarla' : 'Escribirla')) : null);
// las cuentas están con los demás datos, en la pantalla de los ficheros: se va a ella y se abren
async function irALaCuenta(que, abrir) {
  await verPres(que);
  const I = estado.iva;
  if (estado.vista === 'iva' && I.que === que && I.pres.r && I.pres.r.ok) abrir();
}

// ---- el 353 del grupo con la forma de su modelo (hoja.py): sus sociedades, la liquidación y si coincide con los 322
const ESTADO_353 = { no: 'p-gris', falta: 'p-gris', hecho: 'p-curso', viejo: 'p-aviso' };
const elegirHoja = (que, opciones) => el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Qué importes se ven' }, ...opciones.map(([k, t]) => el('button', { class: 'seg', 'data-hoja': k, 'aria-pressed': que === k ? 'true' : 'false',
  onclick: () => { estado.iva.hoja = k; pintar(); document.querySelector('[data-hoja="' + k + '"]').focus(); } }, t)));

function vista353() {
  const I = estado.iva, P = I.pres, r = P.r, titulo = 'El 353 del grupo';
  if (!r) return [cabeceraIva(titulo), cargando('Sumando los 322…')];
  if (!r.ok) return [cabeceraIva(titulo), el('div', { class: 'tarjeta', text: r.mensaje })];
  const a = r.agregado, h = r.hoja353, p = a.presentado, que = p ? I.hoja : 'calculado', visto = que === 'presentado', d = r.sociedades.find((s) => s.dominante);
  const estadoDe = !p ? [ESTADO_353[a.fichero], a.fichero === 'no' ? a.motivo : FICHERO_IVA[a.fichero][0]] : a.repaso.length || a.complementaria ? ['p-mal', 'No coincide: mira la comprobación'] : a.centimos ? ['p-gris', 'Cambia en céntimos'] : ['p-ok', 'Coincide con los 322'];
  const boton = p || !r.puede ? null : el('button', { class: 'btn2', disabled: !!P.ocupado || a.fichero === 'no', onclick: () => ficherosPres('353') }, P.ocupado === '353' ? 'Un momento…' : 'Preparar el fichero');
  return [cabeceraIva(titulo, 'Con la forma de su modelo. Al pulsar una sociedad se ve su 322', el('div', { class: 'botones' }, moverMes(r, cargarPres), p ? elegirHoja(que, [['presentado', 'Presentado'], ['calculado', 'Según los 322']]) : null, boton)),
    el('div', { class: 'pila', style: 'gap: 20px' }, cabeceraModelo('353', [['Ejercicio', r.mes.slice(0, 4)], ['Período', r.mes.slice(5)], ['NIF', d.nif], ['Nº de grupo', r.datos.numero], ['REDEME', r.datos.redeme ? 'Sí' : 'No', true],
      ['Justificante', p && p.justificante], ['Presentado', p && p.cuando]], visto && h.complementaria ? 'Declarado, con la complementaria' : TIPO_IVA[visto ? h.tipo_presentado : a.tipo], visto ? a.declarado : a.casillas['5'],
      p ? el('span', { class: 'estado estado-largo' }, punto(estadoDe[0]), estadoDe[1]) : el('button', { class: 'enlace estado', title: 'Ver los ficheros y añadir los PDF', onclick: () => verPres('presentar') }, punto(estadoDe[0]), estadoDe[1].replace(/\.$/, ''))),
      el('div', { class: 'hoja del-353' }, entidades353(h, visto), el('div', { class: 'pila', style: 'gap: 20px' }, liquidacion353(r, visto), comprobacion353(r))))];
}

function entidades353(h, visto) {
  const dato = (x, otro, num) => cajaHoja(null, x[visto ? 'presentado' : 'calculado'], { otro: x[visto ? 'otro_p' : 'otro_c'], que: visto ? otro : 'Presentado ', cero: true, num });
  return el('section', { class: 'apartado' }, el('h2', { text: 'Entidades del grupo' }), el('div', { class: 'desliza' }, el('table', { class: 'tabla-hoja entidades' },
    el('thead', {}, el('tr', {}, ...['', 'Resultado', 'Participación %', 'Justificante del 322'].map((t) => el('th', { text: t })))),
    el('tbody', {}, ...h.entidades.map((e) => el('tr', {}, el('td', {}, e.del_grupo ? el('button', { class: 'enlace', onclick: () => verSociedad(e.nif) }, e.nombre) : el('span', { text: 'Fuera de tu grupo' }),
      el('div', { class: 'nota' }, el('span', { class: 'm', text: e.nif }), e.dominante ? el('span', { class: 'chip', text: 'Dominante' }) : null)),
      el('td', {}, dato(e.resultado, 'Su 322 ')), el('td', {}, e.participacion ? dato(e.participacion, 'Ahora ') : null), el('td', {}, dato(e.justificante, 'El suyo ', String))))))));
}

function liquidacion353(r, visto) {
  const a = r.agregado, puede = r.puede && !a.presentado, guardar = (pend, dev) => hacerPres('mes353', () => api().iva_datos_353(r.mes, pend, dev), () => { estado.iva.pend = null; });
  const pend = pendientesIva({ origen: a.origen, pendientes: a.pendientes, puede, falta: a.presentado ? '' : 'No has añadido el 353 de ' + r.mes_antes, guardar: (t) => guardar(t, a.devolver) });
  const elegir = (a.casillas['3'] < 0 || a.casillas['9'] > 0) && a.puede_devolver && puede ? devolverIva(a.devolver, (v) => guardar(escritasIva(a), v), r.datos.cuenta, () => irALaCuenta('presentar', () => abrirDatosPres(true))) : null;
  return el('section', { class: 'apartado' }, el('h2', { text: 'Liquidación' }), el('div', { class: 'desliza' }, el('table', { class: 'tabla-hoja liquida' }, el('thead', {}, el('tr', {}, ...['', 'Importe'].map((t) => el('th', { text: t })))),
    el('tbody', {}, ...r.hoja353.liquidacion.filter((x) => !x.rara || !vacia(x.celda)).map((x) => el('tr', { class: x.total ? 'total' : null }, el('td', {}, el('span', { text: x.texto }), x.celda.n === 2 && !visto ? pend : null),
      el('td', {}, cajaHoja(x.celda.n, x.celda[visto ? 'presentado' : 'calculado'], { otro: x.celda[visto ? 'otro_p' : 'otro_c'], que: visto ? 'Los 322 ' : 'Presentado ', cero: x.total }))))), elegir)));
}

function comprobacion353(r) {
  const a = r.agregado, p = a.presentado, mal = a.repaso || [], dice = (c, ...dentro) => el('div', { class: 'explica' }, punto(c), el('div', { class: 'explica-texto pila-8' }, ...dentro));
  return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'Comprobación' }), !p ? el('div', { class: 'nota', text: 'Cuando lo presentes, añade también su PDF en «Ficheros para la AEAT»: se compara sociedad a sociedad con los 322, el resultado y el justificante.' }) : null,
    p && !mal.length && !a.centimos ? dice('p-ok', el('div', { text: 'Coincide con los 322 presentados, sociedad a sociedad' })) : null, ...mal.map((t) => dice('p-mal', el('div', { text: junto(t) }))), a.centimos ? dice('p-gris', el('div', { text: a.centimos })) : null,
    a.complementaria ? dice('p-mal', el('div', { text: 'Con tus libros sale ' + eur(Math.abs(a.falta)) + (a.falta > 0 ? ' más de lo declarado: toca una complementaria del 353.' : ' menos de lo declarado. ' + NO_BAJA) }), a.falta > 0 ? botonComp('353', '', a.complementaria) : null)
      : mal.length ? dice('p-ok', el('div', { text: 'Lo declarado es lo que sale con tus libros: no falta nada por pagar' })) : null,
    el('div', {}, enlaceAeat('modelo353', 'Abrir el 353 en la AEAT')));
}

// un importe que viene escrito en una frase, sin separarlo de su símbolo al cambiar de línea
const junto = (t) => t.replace(/ €/g, '\u00a0€');
// la cabecera de un modelo: su número, sus datos ([título, valor, ¿con letra normal?]), el resultado y cómo está
function cabeceraModelo(num, datos, etiqueta, importe, como) {
  return el('section', { class: 'hoja-cab', 'aria-label': 'Modelo ' + num }, el('div', { class: 'hoja-num' }, el('span', { text: 'Modelo' }), el('strong', { text: num })),
    el('div', { class: 'hoja-datos' }, ...datos.filter((x) => x && x[1]).map(([t, v, letra]) => el('div', {}, el('div', { class: 'etiqueta', text: t }), el('div', { class: letra ? null : 'm', text: v })))),
    el('div', { class: 'hoja-resultado' }, el('div', { class: 'etiqueta', text: etiqueta }), el('div', { class: 'kpi-valor', text: eur(importe) }), como));
}
// una casilla: su número, si lo tiene, y lo que lleva, en blanco si no lleva nada, como en el modelo. o.otro es lo que dice el otro lado, si no es lo mismo,
// y o.que, cómo se llama; o.cero: un cero también se escribe
function cajaHoja(n, v, o) {
  const hay = v || (v === 0 && o.cero), num = o.num || ((x) => fmt.format(x)), otro = o.otro !== null && o.otro !== undefined;
  return el('div', { class: 'cas' + (n === null ? ' sola' : '') + (otro ? ' distinta' : '') + (o.clase || '') }, n === null ? null : el('span', { class: 'cas-n', text: String(n).padStart(2, '0') }),
    el('span', { class: 'cas-v' }, hay ? num(v) : '', otro ? el('span', { class: 'cas-otro', text: o.que + num(o.otro) }) : null));
}

// ---- las casillas de una sociedad: de qué sale cada una, a la izquierda; qué se ha comprobado, a la derecha
async function sociedadIva(nif, sigue) {
  const I = estado.iva;
  if (!sigue) { Object.assign(I, { que: 'sociedad', nif, ficha: null, abierta: null, facturas: null, ajuste: null, pend: null, difs: false }); pintar(); }
  const f = await api().iva_sociedad(nif, I.mes);
  if (I.que !== 'sociedad' || I.nif !== nif || estado.vista !== 'iva') return;
  if (!f.ok) { cs.aviso(f.mensaje); volverIva(); return; }
  I.ficha = f; pintar();
}

async function facturasIva(claves) {
  const I = estado.iva, f = I.ficha, clave = claves.join(' + '), foco = () => { const b = document.querySelector('[data-fila="' + clave + '"]'); if (b) b.focus(); };
  I.facturas = null; I.abierta = I.abierta === clave ? null : clave; pintar(); foco();
  if (!I.abierta) return;
  const r = await api().iva_facturas(f.nif, f.mes, claves);
  if (I.abierta !== clave || I.ficha !== f) return;
  if (!r.ok) { cs.aviso(r.mensaje); I.abierta = null; } else I.facturas = r;
  pintar(); foco();
}
// el número de facturas de una fila, que las enseña debajo
function cuantasIva(claves, n, texto) {
  const clave = claves.join(' + ');
  return el('button', { class: 'enlace', 'data-fila': clave, 'aria-expanded': estado.iva.abierta === clave ? 'true' : 'false', 'aria-label': 'Ver ' + varios(n, 'factura', 'facturas') + ' de ' + texto, onclick: () => facturasIva(claves) }, ent(n));
}
function excelIva() {
  const f = estado.iva.ficha;
  return el('button', { class: 'btn2', onclick: async (ev) => {
    const b = ev.currentTarget; b.disabled = true;
    const r = await api().iva_excel(f.nif, f.mes);
    b.disabled = false; cs.aviso(r.ok ? 'Guardado en «3. Informes» y abierto' : r.mensaje);
  } }, 'Ver en Excel');
}

// ---- el 322 o el 303 con la forma del modelo (hoja.py): su cabecera, sus páginas y cada importe detrás del número de su casilla. Con su PDF añadido
// se ve lo que se presentó o lo que sale con el libro; donde no es lo mismo, los dos importes
const comoSePresento = (x) => (!x ? ['p-gris', 'Escrito a mano: sin comprobar'] : !x.casillas.length ? ['p-ok', 'Igual que lo calculado'] : x.centimos ? ['p-gris', 'Cambia en céntimos']
  : Math.abs(x.diferencia) >= 1 ? ['p-mal', 'El resultado es otro: ' + eur(Math.abs(x.diferencia)) + (x.diferencia > 0 ? ' más' : ' menos')]
    : ['p-gris', (x.diferencia ? 'Céntimos de diferencia, con ' : 'Mismo resultado, con ') + varios(x.casillas.length, 'importe distinto', 'importes distintos')]);

function vistaHoja() {
  const I = estado.iva, f = I.ficha, hay = !!f.comparacion, que = hay ? I.hoja : 'calculado';
  const elegir = hay ? elegirHoja(que, [['presentado', 'Presentado'], ['calculado', 'Calculado']]) : null;
  const apartado = (n) => { const a = f.hoja.find((x) => x.titulo === n); return a ? apartadoHoja(a, que) : null; };
  const todas = el('button', { class: 'enlace', 'aria-pressed': I.todas ? 'true' : 'false', onclick: () => { I.todas = !I.todas; pintar(); } }, I.todas ? 'Ver solo las casillas habituales' : 'Ver todas las casillas');
  return [cabeceraIva(f.nombre, 'El ' + f.modelo + ' de ' + f.texto_mes + ', con la forma del modelo. Pulsa el número de facturas para ver de cuáles sale cada importe', el('div', { class: 'botones' }, elegir, excelIva())),
    el('div', { class: 'pila', style: 'gap: 20px' }, cabeceraHoja(f, que),
      el('div', { class: 'hoja' }, el('div', { class: 'pila', style: 'gap: 20px' }, apartado('IVA devengado'), apartado('IVA deducible'), apartado('Operaciones del año'), el('div', { class: 'cab-tarjeta' }, todas,
        el('span', { class: 'nota', text: 'Es una vista para leerlo, no el documento oficial' }))),
        el('div', { class: 'pila', style: 'gap: 20px' }, apartado('Resultado'), apartado('Información adicional'), controlesIva(), ajustesIva())))];
}

function cabeceraHoja(f, que) {
  const m = f.cabecera, p = f.visto, visto = que === 'presentado', r = visto ? m.presentado : m.resultado, del303 = f.modelo === '303', [punt, dice] = p ? comoSePresento(f.comparacion) : ['p-gris', 'Añade su PDF para ver lo presentado'];
  const suyos = del303 ? [['REDEME', m.sabido && (m.redeme ? 'Sí' : 'No'), true]] : [['Nº de grupo', m.numero], ['Entidad', m.dominante ? 'Dominante' : 'Dependiente', true]];
  return cabeceraModelo(f.modelo, [['Ejercicio', m.ejercicio], ['Período', m.periodo], ['NIF', f.nif], ...suyos,
    ['Actividad e IAE', m.actividad && m.actividad.filter(Boolean).join(' · ')], ['Justificante', p && p.justificante], ['Presentado', p && p.cuando]], visto && del303 && p.complementaria ? 'Declarado, con la rectificativa' : del303 ? TIPO_IVA[visto ? m.tipo_presentado : m.tipo] : r >= 0 ? 'Suma en el 353' : 'Resta en el 353', r,
  el('button', { class: 'enlace estado', title: 'Ver sus ficheros y lo presentado', onclick: () => verPres(del303 ? 'el303' : 'presentar') }, punto(punt), dice));
}

// lo que se elige en un 303: las cuotas a compensar de meses anteriores, en su casilla, y qué se hace con lo que sale a favor
function saldoIva() {
  const f = estado.iva.ficha, s = f.saldo, puede = f.puede && !f.visto, guardar = async (pend, dev) => {
    const r = await api().iva_saldo_303(f.nif, f.mes, pend, dev);
    if (!r.ok) { cs.aviso(r.mensaje); return; }
    estado.iva.pend = null; sociedadIva(f.nif, true);
  };
  return { pend: pendientesIva({ origen: s.origen, pendientes: s.pendientes, puede, falta: f.visto ? '' : 'No has añadido su 303 del mes anterior', guardar: (t) => guardar(t, s.devolver) }),
    elegir: s.elige && puede ? devolverIva(s.devolver, (v) => guardar(escritasIva(s), v), s.cuenta, () => irALaCuenta('el303', () => abrirDatos303(f.nif))) : null };
}

const vacia = (x) => !x.calculado && !x.presentado;
function apartadoHoja(a, que) {
  const I = estado.iva, saldo = I.ficha.saldo && a.titulo === 'Resultado' && que === 'calculado' ? saldoIva() : {}, tres = a.titulo === 'IVA devengado', dos = a.titulo === 'IVA deducible', cols = tres ? 5 : dos ? 4 : 3, filas = [];
  let grupo = '', dicho = true;  // el nombre de un grupo de renglones, solo en el primero que se ve
  for (const r of a.renglones) {
    if (r.texto) { grupo = r.texto; dicho = false; }
    if (r.rara && !I.todas && Object.values(r.celdas).every(vacia)) continue;
    const c = r.celdas, clave = r.claves.join(' + '), dentro = tres || dos ? null : [c.tipo, c.base].filter(Boolean).map((x) => casillaHoja(x, que, x === c.tipo, false, x === c.base));
    filas.push(el('tr', { class: r.total ? 'total' : null }, el('td', {}, el('div', { class: 'renglon-hoja' }, el('span', { text: dicho ? '' : grupo }), dentro), ...r.ajustes.map((t) => el('div', { class: 'nota', text: 'Con un ajuste: ' + t })), c.cuota.n === 110 ? saldo.pend : null),
      tres || dos ? el('td', {}, c.base ? casillaHoja(c.base, que) : null) : null, tres ? el('td', {}, c.tipo ? casillaHoja(c.tipo, que, true) : null) : null, el('td', {}, casillaHoja(c.cuota, que, false, r.total)),
      el('td', { class: 'num' }, r.facturas ? cuantasIva(r.claves, r.facturas, grupo) : '')));
    if (I.abierta && I.abierta === clave) filas.push(el('tr', { class: 'abierta' }, el('td', { colspan: String(cols) }, detalleIva())));
    dicho = true;
  }
  const cab = tres ? ['', 'Base imponible', 'Tipo %', 'Cuota', 'Fact.'] : dos ? ['', 'Base', 'Cuota', 'Fact.'] : ['', 'Importe', ''];
  return el('section', { class: 'apartado' }, el('h2', { text: a.titulo }), el('div', { class: 'desliza' }, el('table', { class: 'tabla-hoja ' + (tres ? 'tres' : dos ? 'dos' : 'una') },
    el('thead', {}, el('tr', {}, ...cab.map((t) => el('th', { text: t })))), el('tbody', {}, ...filas)), saldo.elegir));
}

function casillaHoja(x, que, tipo, total, ancha) {
  const p = que === 'presentado';
  return cajaHoja(x.n, x[que] || 0, { otro: x[p ? 'otro_p' : 'otro_c'], que: p ? 'Calculado ' : 'Presentado ', cero: total, clase: ancha ? ' ancha' : '', num: tipo ? (n) => fmt.format(n).replace(/,00$/, '') : null });
}

function detalleIva() {
  const r = estado.iva.facturas;
  if (!r) return el('div', { class: 'nota', text: 'Buscando las facturas…' });
  return el('div', { class: 'pila-8' }, el('div', { class: 'facturas-iva' }, el('table', { class: 'tabla llana' }, el('thead', {}, el('tr', {}, ...['Factura', 'Fecha', 'Cliente o proveedor', 'Código', 'Base', 'Cuota'].map((h, i) => el('th', { text: h, style: derecha(i, 4) })))),
    el('tbody', {}, ...r.facturas.map((x) => el('tr', {}, el('td', { class: 'm', text: x.numero }), el('td', { class: 'm', text: x.fecha }), el('td', { text: x.nombre }), el('td', { text: x.codigo, style: x.codigo.length < 17 ? 'white-space: nowrap' : null }), el('td', { class: 'num', text: eur(x.base) }), el('td', { class: 'num', text: eur(x.cuota) })))))),
    r.n > r.facturas.length ? el('div', { class: 'nota', text: 'Se ven las ' + ent(r.facturas.length) + ' primeras de ' + ent(r.n) + '. El Excel las lleva todas.' }) : null);
}

function controlesIva() {
  const I = estado.iva;
  return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'Comprobaciones' }), ...I.ficha.controles.map((c) => {
    const ver = I.difs ? c.facturas : c.facturas.slice(0, 5);
    return el('div', { class: 'explica' }, punto(c.clase), el('div', { class: 'explica-texto' }, el('div', { text: c.titulo }),
      c.va ? el('div', {}, el('button', { class: 'enlace', onclick: () => verEquivalencias(c) }, c.detalle)) : el('div', { class: 'nota', text: c.detalle }),
      ver.length ? el('ul', { class: 'difs-iva' }, ...ver.map((x) => el('li', {}, el('span', { class: 'm', text: x.num }), ' · ' + x.nombre, el('div', { class: 'nota', text: x.detalle })))) : null,
      c.facturas.length > ver.length ? el('button', { class: 'enlace', onclick: () => { I.difs = true; pintar(); } }, 'Ver las ' + ent(c.facturas.length)) : null));
  }));
}

function ajustesIva() {
  const I = estado.iva, f = I.ficha, A = I.ajuste, rot = (t, x) => el('label', { class: 'campo-r', style: 'flex: none' }, el('span', { class: 'etiqueta', text: t }), x);
  const quitar = async (i) => { const r = await api().iva_quitar_ajuste(f.nif, f.mes, i); if (!r.ok) cs.aviso(r.mensaje); sociedadIva(f.nif, true); };
  const guardar = async () => { const r = await api().iva_ajuste(f.nif, f.mes, A.casilla, A.importe, A.motivo); if (!r.ok) { cs.aviso(r.mensaje); return; } I.ajuste = null; sociedadIva(f.nif, true); };
  return el('section', { class: 'tarjeta pila', id: 'iva-ajustes' }, el('div', { class: 'pila-8' }, el('h2', { text: 'Ajustes a mano' }), el('div', { class: 'nota', text: 'Lo que no está en el libro: ' + (f.modelo === '303' ? 'la prorrata o las' : 'cuotas a compensar, prorrata o') + ' regularizaciones. Cada uno, con su casilla y su motivo.' })),
    ...f.ajustes.map((a) => el('div', { class: 'ajuste-iva' }, el('div', { class: 'cab-tarjeta' }, el('span', {}, el('span', { class: 'm nota', text: '[' + a.casilla + '] ' }), a.nombre), el('span', { class: 'm', text: eur(a.importe) })),
      el('div', { class: 'cab-tarjeta' }, el('span', { class: 'nota', text: a.motivo }), f.puede ? el('button', { class: 'enlace', 'aria-label': 'Quitar el ajuste de la casilla ' + a.casilla, onclick: () => quitar(a.i) }, 'Quitar') : null))),
    !f.puede ? null : A ? el('div', { class: 'pila-8' }, rot('Casilla', el('select', { class: 'campo', onchange: (ev) => { A.casilla = ev.target.value; } }, ...f.ajustables.map(([n, t]) => el('option', { value: String(n), text: '[' + n + '] ' + t, selected: String(n) === String(A.casilla) })))),
      rot('Importe, como iría en la casilla', campo({ class: 'campo importe', inputmode: 'decimal', value: A.importe, placeholder: '0,00', oninput: (ev) => { A.importe = ev.target.value; } })),
      rot('Motivo', campo({ value: A.motivo, maxlength: '200', placeholder: 'De dónde sale', oninput: (ev) => { A.motivo = ev.target.value; }, onkeydown: (ev) => { if (ev.key === 'Enter') guardar(); } })),
      el('div', { class: 'botones' }, el('button', { class: 'btn', onclick: guardar }, 'Guardar el ajuste'), el('button', { class: 'btn2', onclick: () => { I.ajuste = null; pintar(); } }, 'Cancelar')))
      : el('div', {}, el('button', { class: 'btn2', onclick: () => { I.ajuste = { casilla: f.ajustables[0][0], importe: '', motivo: '' }; pintar(); $('#iva-ajustes select').focus(); } }, 'Añadir un ajuste')));
}

// ------------------------------------------------------------------ el 349
// lo que se vende y se compra a otros países de la UE, por operador y clave (m349.py). Dos pantallas en una: el trimestre, con cada sociedad, y el 349 de una
const VACIO_349 = () => ({ que: 'trimestre', nif: null, periodo: null, ficha: null, abierta: null, facturas: null, escribe: null });
const LIBRO_349 = { E: ['E', 'S'], R: ['A', 'I'] };

async function cargar349(trimestre, foco) {
  const U = estado.ue, n = ++U.n, r = await api().trimestre349(trimestre || U.trimestre);
  if (n !== U.n) return;
  U.r = r;
  if (r.ok && r.trimestre) U.trimestre = r.trimestre;
  if (estado.vista !== 'm349' || U.que !== 'trimestre') return;
  pintar();
  const b = foco && $('#' + foco);
  if (b && !b.disabled) b.focus();
}
const volver349 = () => { Object.assign(estado.ue, VACIO_349()); pintar(); cargar349(); };
const cabecera349 = (titulo, sub, accion) => cabeceraBeta('m349', volver349, titulo, sub, accion);

async function sociedad349(nif, periodo, sigue) {
  const U = estado.ue;
  if (!sigue) { Object.assign(U, VACIO_349(), { que: 'sociedad', nif, periodo }); pintar(); }
  const f = await api().sociedad349(nif, periodo);
  if (estado.vista !== 'm349' || U.que !== 'sociedad' || U.nif !== nif || U.periodo !== periodo) return;
  if (!f.ok) { cs.aviso(f.mensaje); volver349(); return; }
  const y = [...f.filas, ...f.fuera].find((y) => pide349(y) === U.abierta), r = y ? await api().facturas349(nif, periodo, fila349(y)) : null;  // la lista abierta, también al día
  if (U.que !== 'sociedad' || U.nif !== nif || U.periodo !== periodo) return;
  Object.assign(U, { ficha: f, abierta: r && r.ok ? pide349(y) : null, facturas: r }); pintar();
}

// al volver, la pantalla se pone al día y el foco, donde estaba
async function hacer349(que, pide, alSalir, foco) {
  const U = estado.ue, r = await pedir(U, que, pide);
  if (!r) return;
  if (alSalir) alSalir(r);
  await (U.que === 'sociedad' ? sociedad349(U.nif, U.periodo, true) : cargar349());
  const b = foco && document.querySelector(foco);
  if (b) b.focus();
}
const pdf349 = () => hacer349('pdf', () => api().pdf349(), (r) => { if (r.leidos.length || r.mal.length) estado.ue.lectura = r; });

function vista349() {
  const U = estado.ue;
  if (U.que === 'sociedad') return U.ficha ? vistaFicha349() : [cabecera349(' '), cargando('Sumando sus operaciones…')];
  const r = U.r;
  if (!r) return [cabecera349(), cargando('Buscando las operaciones con la UE…')];
  if (!r.ok) return [cabecera349(), el('div', { class: 'tarjeta', text: r.mensaje })];
  if (!r.trimestres.length) return [cabecera349(), sinLibrosIva({ avisos: [] })];
  const xs = r.declaraciones, S = r.sumas, dice = (k, t) => (S[k].operadores ? t + ' (' + k + '), ' + eur(S[k].base) : null), avisos = avisos349(r);
  const excel = xs.length || r.fuera.length ? el('button', { class: 'btn2', disabled: !!U.ocupado, onclick: () => hacer349('excel', () => api().excel349(r.trimestre), () => cs.aviso('Guardado en «3. Informes» y abierto')) }, U.ocupado === 'excel' ? 'Un momento…' : 'Ver en Excel') : null;
  const suma = (titulo, a, b, sin) => kpi(titulo, eur(S[a].base + S[b].base + S[sin].base), dice(a, 'Bienes'), dice(b, 'Servicios'), S[sin].operadores ? 'Por decir, ' + eur(S[sin].base) : S[a].operadores + S[b].operadores ? null : 'Ninguna en el trimestre');
  return [cabecera349(null, null, el('div', { class: 'botones' }, moverTrimestre(r), excel)),
    el('div', { class: 'pila', style: 'gap: 24px' }, el('div', { class: 'kpis' }, suma('Ventas a la UE', 'E', 'S', 'E?'), suma('Compras a la UE', 'A', 'I', 'R?'), ...(xs.length ? pasos349(r) : [])),
      U.lectura ? lectura349() : null, U.contacto ? contacto349() : null, avisos.length ? el('section', { class: 'tarjeta pila', 'aria-label': 'Por revisar' }, el('h2', { text: 'Por revisar' }), avisosIva(avisos)) : null,
      xs.length ? el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: xs.length === 1 && r.sin_nada.length === 0 ? 'El 349 de tu sociedad' : 'El 349 de cada sociedad' }),
        !(r.contacto.nombre || r.contacto.varias) || U.contacto ? null : el('div', { class: 'nota' }, 'Contacto: ' + (r.contacto.varias ? 'el del último PDF de cada sociedad. ' : r.contacto.nombre + ', ' + r.contacto.telefono + '. '),
          r.puede ? el('button', { class: 'enlace', onclick: () => abrirContacto349(r.contacto) }, r.contacto.varias ? 'Poner el mismo en todas' : 'Cambiarlo') : null)), tabla349(xs))
        : el('div', { class: 'tarjeta', text: 'En el ' + r.texto + ' no hay ninguna venta ni compra a otros países de la UE: no hay que presentar el 349.' }),
      r.codigos.length ? codigos349(r) : null,
      el('div', { class: 'nota' }, xs.length && r.sin_nada.length ? el('div', { text: 'No tienen que presentarlo, porque no han tenido operaciones con la UE en el trimestre: ' + (lista349(r.sin_nada) + '.').replace('..', '.') }) : null,
        el('div', { text: 'No prepara las operaciones triangulares ni las ventas en consigna: añádelas en la web de la AEAT. Los ficheros se guardan en «3. Informes», y desde aquí no se envía nada.' })))];
}

function moverTrimestre(r) {
  const i = r.trimestres.indexOf(r.trimestre), mover = (d, id, nombre) => el('button', { id, class: 'mes-boton', 'aria-label': nombre, title: nombre, disabled: !r.trimestres[i + d], onclick: () => cargar349(r.trimestres[i + d], id) }, svg(d < 0 ? ICONOS.volver : FLECHA));
  return el('div', { class: 'elegir-mes de-trimestre', role: 'group', 'aria-label': 'Trimestre' }, mover(-1, 'ue-antes', 'Trimestre anterior'), el('span', { text: r.texto }), mover(1, 'ue-despues', 'Trimestre siguiente'));
}

// los dos pasos: el fichero de cada sociedad y el PDF de lo presentado
function pasos349(r) {
  const U = estado.ue, xs = r.declaraciones, n = (f) => ent(xs.filter(f).length) + ' de ' + ent(xs.length), sin = xs.filter((x) => !x.presentado), porHacer = sin.some((x) => ['falta', 'viejo'].includes(x.fichero));
  const boton = (que, texto, hacer, fuerte, quieto) => (r.puede ? el('div', { class: 'boton-paso' }, el('button', { class: fuerte ? 'btn' : 'btn2', disabled: !!U.ocupado || quieto, onclick: hacer }, U.ocupado === que ? 'Un momento…' : texto)) : null);
  const quedan = !sin.length ? 'Presentados todos' : 'Hasta el ' + r.plazo + (r.quedan > 1 ? ': quedan ' + ent(r.quedan) + ' días' : r.quedan === 1 ? ': termina mañana' : r.quedan === 0 ? ': termina hoy' : ', que ya ha pasado');
  return [kpi('Ficheros preparados', n((x) => x.presentado || x.fichero === 'hecho'), quedan, enlaceAeat('modelo349', 'Abrir el 349 en la AEAT'), !sin.length ? null : boton('ficheros', porHacer || !sin.some((x) => x.fichero === 'hecho') ? 'Preparar los ficheros' : 'Prepararlos otra vez',
    () => hacer349('ficheros', () => api().ficheros349(r.trimestre), (x) => cs.aviso(varios(x.hechos, 'fichero guardado', 'ficheros guardados') + (x.mal.length ? ' y ' + ent(x.mal.length) + ' sin hacer' : '') + ': se ha abierto su carpeta')), porHacer, !porHacer && !sin.some((x) => x.fichero === 'hecho'))),
  kpi('PDF que da la AEAT', n((x) => x.presentado), 'Sirve para comprobar que se presentó lo calculado. Solo se lee', boton('pdf', 'Añadir los PDF', pdf349, !porHacer && sin.some((x) => x.fichero === 'hecho'), false))];
}

const lista349 = (xs) => (xs.length > 1 ? xs.slice(0, -1).join(', ') + ' y ' + xs[xs.length - 1] : xs[0]);
function avisos349(r) {
  const xs = r.declaraciones, claves = xs.filter((x) => x.claves), n = claves.reduce((a, x) => a + x.claves, 0), fuera = [...xs.filter((x) => x.fuera.length), ...r.fuera], sinDecir = r.codigos.filter((c) => !c.objeto);
  return [
    claves.length ? { clase: 'p-mal', titulo: (n === 1 ? 'Un operador se presentó' : ent(n) + ' operadores se presentaron') + ' con otra clave' + (claves.length === 1 ? ' en ' + claves[0].nombre : ' en ' + ent(claves.length) + ' sociedades'),
      detalle: 'Los bienes van con la E o la A, y los servicios, con la S o la I. Se corrige presentando otra vez el 349 entero', va: claves.length === 1 ? 'ue' : '', x: claves[0] } : null,
    r.faltan.length && r.puede ? { clase: 'p-aviso', titulo: 'Faltan las facturas de ' + lista349(r.faltan), detalle: 'No están en tus libros de IVA. Cuando las añadas, los importes cambiarán', va: '' } : null,
    ...sinDecir.map((c) => ({ clase: 'p-aviso', titulo: '¿«' + c.codigo + '» es de bienes o de servicios?', detalle: 'En el 349 llevan otra clave. Se dice una vez', va: 'codigo', codigo: c.clave })),
    ...fuera.map((x) => ({ clase: 'p-aviso', titulo: x.nombre + ': ' + (x.fuera.length === 1 ? 'un proveedor de la UE se queda fuera' : ent(x.fuera.length) + ' operadores de la UE se quedan fuera'),
      detalle: lista349(x.fuera.map((y) => y.nombre + ' (' + eur(y.base) + ')')) + '. Su código de IVA no es de la UE, pero su NIF sí', va: 'ue', x })),
    !r.sin_cuadrar.length ? null : { clase: 'p-aviso', titulo: r.sin_cuadrar.length === 1 ? r.sin_cuadrar[0].nombre + ': su IVA está por revisar' : 'El IVA de ' + ent(r.sin_cuadrar.length) + ' sociedades está por revisar',
      detalle: r.sin_cuadrar.length === 1 ? 'En ' + lista349(r.sin_cuadrar[0].meses) + ' no cuadra con el SII o tiene códigos sin confirmar' : 'No cuadra con el SII o tiene códigos sin confirmar: ' + lista349(r.sin_cuadrar.map((x) => x.nombre)), va: 'iva' },
    !r.contacto.nombre && !r.contacto.varias && xs.length && !estado.ue.contacto ? { clase: 'p-aviso', titulo: 'Falta la persona de contacto', detalle: 'Su nombre y su teléfono van en el fichero. Salen del último PDF que añadas, o escríbelos', va: r.puede ? 'contacto' : '' } : null].filter(Boolean);
}

function tabla349(xs) {
  return el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-349' }, el('thead', {}, el('tr', {}, ...['Sociedad', 'Operadores', 'Ventas', 'Compras', 'Estado', 'Lo presentado'].map((h, i) => el('th', { text: h, style: i > 0 && i < 4 ? 'text-align: right' : null })))),
    el('tbody', {}, ...xs.map((x) => {
      const p = x.presentado, [t, c] = p ? ['Presentado', 'p-ok'] : FICHERO_IVA[x.fichero];
      return el('tr', {}, el('td', {}, el('button', { class: 'enlace', onclick: () => sociedad349(x.nif, x.periodo) }, x.nombre), x.periodo.endsWith('T') ? null : el('div', { class: 'nota', text: mayuscula(x.texto_periodo) + (x.truncado ? ', con el mes anterior' : '') })),
        el('td', { class: 'num', text: ent(x.operadores) }), el('td', { class: 'num', text: x.ventas ? eur(x.ventas) : '' }), el('td', { class: 'num', text: x.compras ? eur(x.compras) : '' }),
        el('td', {}, el('span', { class: 'estado estado-largo' }, punto(c), x.fichero === 'no' && !p ? x.motivo.replace(/\.$/, '') : t), p && p.cuando ? el('div', { class: 'nota bajo-punto', text: 'El ' + p.cuando }) : null,
          p && !x.coincide && x.fichero === 'hecho' ? el('div', { class: 'nota bajo-punto', text: 'El corregido está preparado' }) : null),
        el('td', {}, !p ? '' : el('span', { class: 'estado estado-largo' }, punto(x.coincide ? 'p-ok' : 'p-mal'), x.coincide ? 'Igual que lo calculado' : x.distintas ? varios(x.distintas, 'operador distinto', 'operadores distintos') : 'Otras rectificaciones')));
    }))));
}

// de cada código de IVA de la UE, si es de bienes o de servicios
function codigos349(r) {
  return el('section', { class: 'tarjeta pila-8', id: 'ue-codigos' }, el('h2', { text: 'Bienes o servicios' }),
    el('div', { class: 'nota', style: 'max-width: 760px', text: 'El 322 y el 303 los suman juntos; el 349 los separa, y cada uno lleva su clave. En las ventas se propone lo que consta en el SII y, en las compras, lo que dice el nombre del código. Si alguno no es así, cámbialo: vale para todos los trimestres.' }),
    el('table', { class: 'tabla llana codigos-349' }, el('thead', {}, el('tr', {}, ...['Código de IVA', 'Facturas', 'Es de'].map((h, i) => el('th', { text: h, style: i === 1 ? 'text-align: right' : null })))),
      el('tbody', {}, ...r.codigos.map((c) => el('tr', {}, el('td', {}, el('span', { text: c.codigo }), el('span', { class: 'nota', text: c.libro === 'E' ? ' · Ventas' : ' · Compras' })), el('td', { class: 'num', text: ent(c.facturas) }),
        el('td', {}, r.puede ? el('select', { class: 'campo', 'data-codigo': c.clave, disabled: !!estado.ue.ocupado, 'aria-label': 'De qué es ' + c.codigo, onchange: (ev) => hacer349('codigo', () => api().objeto349(c.clave, ev.target.value), null, '[data-codigo="' + CSS.escape(c.clave) + '"]') },
          c.de_las_dos ? el('option', { value: '', text: 'Como esté cada una en el SII', selected: !c.dicho }) : c.objeto ? null : el('option', { value: '', text: 'Elige', selected: true }),
          ...['bienes', 'servicios'].map((k) => el('option', { value: k, selected: c.objeto === k && (c.dicho || !c.de_las_dos), text: mayuscula(k) + ' (' + LIBRO_349[c.libro][k === 'bienes' ? 0 : 1] + ')' })))
          : el('span', { text: c.objeto ? mayuscula(c.objeto) : 'Sin decir' })))))));
}

function abrirContacto349(c) { estado.ue.contacto = { nombre: c.nombre || '', telefono: c.telefono || '' }; pintar(); $('#ue-contacto input').focus(); }
function contacto349() {
  const U = estado.ue, D = U.contacto, guardar = () => hacer349('contacto', () => api().contacto349(D.telefono, D.nombre), () => { U.contacto = null; });
  const dato = (t, k, mas) => el('label', { class: 'campo-r', style: 'flex: 0 1 ' + (k === 'nombre' ? 320 : 160) + 'px' }, el('span', { class: 'etiqueta', text: t }), campo(Object.assign({ value: D[k], oninput: (ev) => { D[k] = ev.target.value; }, onkeydown: (ev) => { if (ev.key === 'Enter') guardar(); } }, mas)));
  return el('section', { class: 'tarjeta pila', id: 'ue-contacto' }, el('div', { class: 'pila-8' }, el('h2', { text: 'Persona de contacto' }), el('div', { class: 'nota', text: 'Con quién puede hablar la AEAT. Va en todos los ficheros. En blanco, la del último PDF que hayas añadido.' })),
    el('div', { class: 'fila-datos' }, dato('Apellidos y nombre', 'nombre', { maxlength: '40' }), dato('Teléfono', 'telefono', { inputmode: 'tel', maxlength: '16', class: 'campo m' })),
    guardarOCancelar(U, 'contacto', guardar));
}

function lectura349() {
  const U = estado.ue, l = U.lectura.leidos, texto = (p) => (p.endsWith('T') ? p[5] + '.º trimestre de ' + p.slice(0, 4) : mayuscula(mesLargo(p)));
  return lecturaPdf(U, [...new Set(l.map((x) => x.periodo))].sort().map((p) => texto(p) + ': ' + varios(l.filter((x) => x.periodo === p).length, 'modelo 349', 'modelos 349')));
}

// ---- el 349 de una sociedad: sus operadores como en el modelo, con lo que se presentó si no es lo mismo; lo que se queda fuera y los abonos
function vistaFicha349() {
  const U = estado.ue, f = U.ficha, p = f.presentado, van = f.filas.length || f.rectificaciones.length, c = f.contacto;
  const boton = !f.puede || f.coincide || !van ? null : el('button', { class: f.fichero === 'hecho' ? 'btn2' : 'btn', disabled: !!U.ocupado || f.fichero === 'no', onclick: () => hacer349('fichero', () => api().ficheros349('', f.nif, f.periodo), () => cs.aviso('Fichero guardado: se ha abierto su carpeta')) },
    U.ocupado === 'fichero' ? 'Un momento…' : f.fichero === 'hecho' ? 'Prepararlo otra vez' : p ? 'Preparar el fichero corregido' : 'Preparar el fichero');
  const [punt, dice] = p ? (f.coincide ? ['p-ok', 'Igual que lo calculado'] : ['p-mal', 'No es lo que sale ahora']) : [FICHERO_IVA[f.fichero][1], f.fichero === 'no' ? f.motivo.replace(/\.$/, '') : FICHERO_IVA[f.fichero][0]];
  return [cabecera349(f.nombre, 'El 349 ' + (f.periodo.endsWith('T') ? 'del ' : 'de ') + f.texto_periodo + (f.truncado ? ', que lleva también el mes anterior' : '') + '. Pulsa el número de facturas para ver cuáles son o cambiar la clave de una sola', boton),
    el('div', { class: 'pila', style: 'gap: 20px' }, cabeceraModelo('349', [['Ejercicio', f.periodo.slice(0, 4)], ['Período', f.periodo.slice(5)], ['NIF', f.nif], ['Contacto', c.nombre && c.nombre + ', ' + c.telefono, true], ['Justificante', p && p.justificante], ['Presentado', p && p.cuando]],
      'Importe de las operaciones', f.total, el('span', { class: 'estado estado-largo' }, punto(punt), dice)),
    p && !f.coincide ? corregir349(f) : null, van || f.sobran.length ? operadores349(f) : null, f.rectificaciones.length ? rectificaciones349(f) : null, f.abonos.length ? abonos349(f) : null, f.fuera.length ? fuera349(f) : null)];
}

function corregir349(f) {
  const n = (es) => f.filas.filter((y) => y.es === es && y.base).length, xs = [n('clave') ? varios(n('clave'), 'con otra clave', 'con otra clave') : '', n('importe') ? ent(n('importe')) + ' con otro importe' : '', n('falta') ? varios(n('falta'), 'que no se presentó', 'que no se presentaron') : '',
    f.sobran.length ? varios(f.sobran.length, 'que ahora no sale', 'que ahora no salen') : ''].filter(Boolean);
  return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'Lo presentado no es lo que sale ahora' }), el('div', { text: (xs.length ? 'Operadores: ' + lista349(xs) + '.' : 'Cambian las rectificaciones de otros períodos.') + (f.rectificadas_sin_leer ? ' Las rectificaciones de ese PDF no se han podido leer.' : '') }),
    el('div', { style: 'max-width: 820px', text: f.fichero === 'hecho' ? 'El fichero corregido está en su carpeta. Impórtalo en la web de la AEAT, repásalo, preséntalo y añade su PDF.' : 'Si tus libros están bien, se corrige presentando otra vez el 349 entero de ese período: al presentarlo, la AEAT da de baja el anterior.' }),
    f.fichero === 'no' ? el('div', { class: 'explica' }, punto('p-aviso'), el('div', { text: 'El fichero todavía no se puede preparar. ' + f.motivo })) : null, el('div', {}, enlaceAeat('modelo349', 'Abrir el 349 en la AEAT')));
}

const fila349 = (y) => [y.libro, y.op, y.clave], pide349 = (y) => fila349(y).join('|');
async function facturas349(y) {
  const U = estado.ue, f = U.ficha, k = pide349(y), foco = () => { const b = document.querySelector('[data-fila="' + CSS.escape(k) + '"]'); if (b) b.focus(); };
  U.facturas = null; U.abierta = U.abierta === k ? null : k; pintar(); foco();
  if (!U.abierta) return;
  const r = await api().facturas349(f.nif, f.periodo, fila349(y));
  if (U.abierta !== k || U.ficha !== f) return;
  if (!r.ok) { cs.aviso(r.mensaje); U.abierta = null; } else U.facturas = r;
  pintar(); foco();
}
const cuantas349 = (y) => el('button', { class: 'enlace', 'data-fila': pide349(y), 'aria-expanded': estado.ue.abierta === pide349(y) ? 'true' : 'false', 'aria-label': 'Ver ' + varios(y.facturas, 'factura', 'facturas') + ' de ' + y.nombre, onclick: () => facturas349(y) }, ent(y.facturas));
// cada una con lo que se facturó, según el SII, que es lo que dice si son bienes o servicios; si una no es como las demás, se cambia solo ella
function detalle349(f, y) {
  const r = estado.ue.facturas;
  if (estado.ue.abierta !== pide349(y)) return null;
  return el('tr', { class: 'abierta' }, el('td', { colspan: '5' }, !r ? el('div', { class: 'nota', text: 'Buscando las facturas…' }) : el('div', { class: 'pila-8' }, el('div', { class: 'facturas-iva' }, el('table', { class: 'tabla llana facturas-349' },
    el('thead', {}, el('tr', {}, ...['Factura', 'Qué es', 'Base', 'Clave'].map((h, i) => el('th', { text: h, style: i === 2 ? 'text-align: right' : null })))),
    el('tbody', {}, ...r.facturas.map((x) => el('tr', {}, el('td', { class: 'm' }, x.numero, el('div', { class: 'nota', text: x.fecha })), el('td', {}, x.que || x.codigo, x.que ? el('div', { class: 'nota', text: x.codigo }) : null), el('td', { class: 'num', text: eur(x.base) }),
      el('td', {}, clave349(f, y, x), x.aparte ? el('div', { class: 'nota', text: 'Solo en esta factura' }) : null)))))),
    r.n > r.facturas.length ? el('div', { class: 'nota', text: 'Se ven las ' + ent(r.facturas.length) + ' primeras de ' + ent(r.n) + '. El Excel las lleva todas.' }) : null,
    f.puede ? el('div', { class: 'nota', text: 'La clave del operador vale para todos los trimestres; la de una factura, solo para ella.' }) : null)));
}

// la clave de un operador, la que sale de su código o la que se elija, o la de una sola de sus facturas (x). La lista abierta sigue a lo que cambia de fila
function clave349(f, y, x) {
  if (!f.puede) return x ? el('span', { class: 'm', text: y.clave }) : el('div', {}, el('span', { class: 'm', text: y.clave }), el('div', { class: 'nota', text: f.claves[y.clave] || 'No va en el 349' }));
  const U = estado.ue, dato = x ? 'data-factura' : 'data-operador', busca = (d, v) => '[' + d + '="' + CSS.escape(v) + '"]';
  const cambia = (v) => {
    const va = pide349({ ...y, clave: v }), todas = !x || y.facturas === 1;  // si era la única, su fila es ya la otra
    hacer349('clave', () => api().clave349(f.nif, f.periodo, fila349(y), v, x ? x.id : ''), () => { if (todas && U.abierta === pide349(y)) U.abierta = va; },
      !x ? busca(dato, va) : todas ? busca(dato, x.id) : busca('data-fila', pide349(y)));
  };
  return el('select', { class: 'campo', [dato]: x ? x.id : pide349(y), disabled: !!U.ocupado, 'aria-label': 'Clave de ' + (x ? 'la factura ' + x.numero : y.nombre), onchange: (ev) => cambia(ev.target.value) },
    y.clave ? null : el('option', { value: '', text: 'Elige una', selected: true }), ...LIBRO_349[y.libro].map((k) => el('option', { value: k, text: k + ' · ' + f.claves[k], selected: y.clave === k })), el('option', { value: '-', text: 'No va en el 349', selected: y.clave === '-' }));
}
// su NIF, con las letras del país delante; si el del libro no vale, se escribe
function nif349(f, y) {
  const U = estado.ue, k = y.de[0][0];
  if (U.escribe && U.escribe.k === k) {
    const guardar = () => hacer349('nif', () => api().operador349(y.de.map((x) => x[0]), U.escribe.v), () => { U.escribe = null; });
    return el('div', { class: 'pila-8' }, campo({ id: 'ue-nif', class: 'campo m', value: U.escribe.v, maxlength: '20', placeholder: 'FR40123456789', 'aria-label': 'NIF-IVA de ' + y.nombre, oninput: (ev) => { U.escribe.v = ev.target.value; },
      onkeydown: (ev) => { if (ev.key === 'Enter') guardar(); if (ev.key === 'Escape') { U.escribe = null; pintar(); } } }), el('div', { class: 'botones' }, el('button', { class: 'enlace', onclick: guardar }, 'Guardar'), el('button', { class: 'enlace', onclick: () => { U.escribe = null; pintar(); } }, 'Cancelar')));
  }
  const escribir = (v) => () => { U.escribe = { k, v }; pintar(); $('#ue-nif').focus(); };
  if (!y.pais) return el('div', {}, el('span', { class: 'estado' }, punto('p-aviso'), el('span', { class: 'm', text: y.del_libro || 'Sin NIF' })), f.puede ? el('div', { class: 'nota bajo-punto' }, 'No es un NIF-IVA válido. ', el('button', { class: 'enlace', onclick: escribir('') }, 'Corregirlo')) : null);
  return el('div', {}, el('span', { class: 'm', text: y.pais + ' ' + y.num }), y.op !== k && !k.startsWith(y.pais) ? el('div', { class: 'nota' }, 'En tu libro, ' + (y.del_libro || 'sin NIF') + '. ', f.puede ? el('button', { class: 'enlace', onclick: escribir(y.op) }, 'Cambiarlo') : null) : null);
}

function operadores349(f) {
  const p = f.presentado, caja = (v, otro) => cajaHoja(null, v, { otro, que: 'Presentado ', cero: true });
  const filas = f.filas.flatMap((y) => [el('tr', {}, el('td', {}, el('div', { text: y.nombre }), el('div', { class: 'nota', text: y.donde })), el('td', {}, nif349(f, y)),
    el('td', {}, clave349(f, y), p && y.es === 'clave' ? el('div', { class: 'nota texto-mal', text: 'Se presentó con la ' + y.otra }) : null),
    el('td', {}, caja(y.base, !p || y.es === 'igual' || y.es === 'clave' ? null : y.presentado || 0)), el('td', { class: 'num' }, cuantas349(y))), detalle349(f, y)]);
  const sobran = f.sobran.map((y) => el('tr', {}, el('td', {}, el('div', { text: y.nombre }), el('div', { class: 'nota', text: y.donde })), el('td', { class: 'm', text: y.pais + ' ' + y.num }),
    el('td', {}, el('span', { class: 'm', text: y.clave }), el('span', { text: ' · ' + (y.que || 'Otra') }), el('div', { class: 'nota texto-mal', text: 'Se presentó y ahora no sale' })), el('td', {}, caja(0, y.base)), el('td')));
  return el('section', { class: 'apartado' }, el('h2', { text: 'Operaciones intracomunitarias' }), el('div', { class: 'desliza' }, el('table', { class: 'tabla-hoja del-349' },
    el('thead', {}, el('tr', {}, ...['Operador', 'NIF comunitario', 'Clave', 'Base imponible', 'Fact.'].map((t) => el('th', { text: t })))),
    el('tbody', {}, ...filas, ...sobran, el('tr', { class: 'total' }, el('td', { text: varios(f.operadores, 'operador', 'operadores') }), el('td'), el('td'), el('td', {}, caja(f.total, null)), el('td'))))));
}

const DE_DONDE_349 = { pdf: 'Lo dice su PDF', libro: 'Según tu libro: no has añadido su PDF', a_mano: 'Escrito a mano' };
function rectificaciones349(f) {
  const U = estado.ue;
  return el('section', { class: 'apartado' }, el('h2', { text: 'Rectificaciones de otros períodos' }), el('div', { class: 'desliza' }, el('table', { class: 'tabla-hoja del-349' },
    el('thead', {}, el('tr', {}, ...['Operador', 'Período', 'Declarado entonces', 'Base rectificada', 'Fact.'].map((t) => el('th', { text: t })))),
    el('tbody', {}, ...f.rectificaciones.map((y) => {
      const k = 'r' + y.factura, escribe = U.escribe && U.escribe.k === k, guardar = () => hacer349('abono', () => api().abono349(y.factura, y.periodo, U.escribe.v), () => { U.escribe = null; });
      const abrir = () => { U.escribe = { k, v: y.declarada === null ? '' : fmt.format(y.declarada) }; pintar(); $('#ue-declarada').focus(); };
      return el('tr', {}, el('td', {}, el('div', { text: y.nombre }), el('div', { class: 'nota' }, el('span', { class: 'm', text: y.pais + ' ' + y.num }), ' · ' + y.clave)), el('td', { text: mayuscula(y.texto_periodo) }),
        el('td', {}, escribe ? el('div', { class: 'pila-8' }, campo({ id: 'ue-declarada', class: 'campo importe', inputmode: 'decimal', value: U.escribe.v, placeholder: '0,00', 'aria-label': 'Lo que se declaró de ' + y.nombre, oninput: (ev) => { U.escribe.v = ev.target.value; },
          onkeydown: (ev) => { if (ev.key === 'Enter') guardar(); if (ev.key === 'Escape') { U.escribe = null; pintar(); } } }), el('div', { class: 'botones' }, el('button', { class: 'enlace', onclick: guardar }, 'Guardar'), el('button', { class: 'enlace', onclick: () => { U.escribe = null; pintar(); } }, 'Cancelar')))
          : [y.declarada === null ? el('span', { class: 'estado' }, punto('p-aviso'), 'No se sabe') : cajaHoja(null, y.declarada, { cero: true }), el('div', { class: 'nota' }, y.origen ? DE_DONDE_349[y.origen] + '. ' : '', f.puede ? el('button', { class: 'enlace', onclick: abrir }, y.origen ? 'Cambiarlo' : 'Escribirlo') : null)]),
        el('td', {}, y.base === null ? '' : cajaHoja(null, y.base, { cero: true }), el('div', { class: 'nota', text: 'Con ' + (y.facturas === 1 ? 'un abono' : ent(y.facturas) + ' abonos') + ' de ' + eur(Math.abs(y.abono)) })), el('td', { class: 'num', text: ent(y.facturas) }));
    })))));
}

// un abono resta en su período, salvo que se diga que la factura que corrige es de otro
function abonos349(f) {
  return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: f.abonos.length === 1 ? 'Un abono' : 'Los abonos' }), el('div', { class: 'nota', style: 'max-width: 820px', text: f.abonos.length === 1 ? 'Resta en este período. Si la factura que corrige se declaró en otro, dilo: va aparte, como rectificación, con lo que se declaró entonces.'
    : 'Restan en este período. Si la factura que corrige alguno se declaró en otro, dilo: va aparte, como rectificación, con lo que se declaró entonces.' }),
    el('table', { class: 'tabla llana abonos-349' }, el('thead', {}, el('tr', {}, ...['Abono', 'Operador', 'Importe', 'La factura que corrige es de'].map((h, i) => el('th', { text: h, style: i === 2 ? 'text-align: right' : null })))),
      el('tbody', {}, ...f.abonos.map((y) => el('tr', {}, el('td', {}, el('span', { class: 'm', text: y.numero }), el('div', { class: 'nota m', text: y.fecha })), el('td', { text: y.nombre }), el('td', { class: 'num', text: eur(y.base) }),
        el('td', {}, f.puede ? el('select', { class: 'campo', 'data-abono': y.factura, disabled: !!estado.ue.ocupado, 'aria-label': 'De cuándo es la factura que corrige ' + y.numero, onchange: (ev) => hacer349('abono', () => api().abono349(y.factura, ev.target.value), null, '[data-abono="' + CSS.escape(y.factura) + '"]') },
          el('option', { value: '', text: 'Este período', selected: !y.corrige }), ...f.anteriores.map(([k, t]) => el('option', { value: k, text: mayuscula(t), selected: y.corrige === k })))
          : el('span', { text: y.corrige ? mayuscula((f.anteriores.find(([k]) => k === y.corrige) || [])[1] || y.corrige) : 'Este período' })))))));
}

function fuera349(f) {
  return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'Se quedan fuera' }), el('div', { class: 'nota', style: 'max-width: 820px', text: 'Su NIF es de otro país de la UE, pero su código de IVA no. Si son servicios de una empresa de la UE, van con la I: elígelo aquí, o cambia su código en tu programa contable. También están los que hayas quitado tú.' }),
    el('div', { class: 'desliza' }, el('table', { class: 'tabla llana fuera-349' }, el('thead', {}, el('tr', {}, ...['Operador', 'NIF-IVA', 'Base', 'Fact.', 'Clave'].map((h, i) => el('th', { text: h, style: i === 2 || i === 3 ? 'text-align: right' : null })))),
      el('tbody', {}, ...f.fuera.flatMap((y) => [el('tr', {}, el('td', {}, el('div', { text: y.nombre }), el('div', { class: 'nota', text: y.codigos.join(', ') })), el('td', { class: 'm', text: y.pais ? y.pais + ' ' + y.num : y.del_libro }), el('td', { class: 'num', text: eur(y.base) }),
        el('td', { class: 'num' }, cuantas349(y)), el('td', {}, clave349(f, y))), detalle349(f, y)])))));
}

// ------------------------------------------------------------------ sanciones
// lo que puede costar lo que llegó tarde al SII (sanciones.py): el importe de cada sociedad y trimestre, con la cuenta y sus facturas; cómo funcionan, y qué
// hacer si llega una. Los textos de las dos últimas partes son los de la Ayuda
const PARTES_SAN = [['importes', 'Tus importes'], ['como', 'Cómo funcionan'], ['llega', 'Si te llega una']];
const TEMA_SAN = { como: 'sii-sanciones', llega: 'sii-sancion-llega' };
const TOPE_SAN = { minimo: 'mínimo', maximo: 'máximo', '': '0,5 %' };
const cortoSan = (t) => t[5] + 'T ' + t.slice(0, 4);  // '2026T4' -> '4T 2026'
const delAnioSan = (s, a) => Object.entries(s.celdas).filter(([t]) => t.startsWith(String(a)));
const sumaSan = (xs) => xs.reduce((n, [, x]) => n + x.sancion, 0);

async function cargarSan() {
  const S = estado.san, n = ++S.n, r = await api().sanciones();
  if (n !== S.n) return;
  S.r = r;
  if (r.ok) {
    if (!r.anios.some((a) => a.anio === S.anio)) S.anio = (r.anios.find((a) => a.facturas) || r.anios[0]).anio;
    if (!S.celda || !celdaSan()) mayorSan();
  }
  if (estado.vista === 'sanciones') pintar();
  if (r.ok) facturasSan();
}
const celdaSan = () => { const [nif, t] = estado.san.celda || [], s = estado.san.r.sociedades.find((x) => x.nif === nif); return s && s.celdas[t]; };
// se abre por lo que más cuesta del año
function mayorSan() {
  const S = estado.san, xs = S.r.sociedades.flatMap((s) => delAnioSan(s, S.anio).map(([t, x]) => [s.nif, t, x.sancion, x.importe])).sort((a, b) => b[2] - a[2] || b[3] - a[3]);
  S.celda = xs.length ? xs[0].slice(0, 2) : null;
}
async function facturasSan() {
  const S = estado.san, celda = S.celda;
  S.f = null; S.todas = false;
  if (!celda) return;
  const r = await api().sancion_facturas(...celda);
  if (S.celda !== celda) return;
  S.f = r;
  if (estado.vista === 'sanciones' && S.parte === 'importes') { const f = document.activeElement && document.activeElement.dataset.celda; pintar(); if (f) enfocaSan(f); }
}
const enfocaSan = (clave) => { const b = document.querySelector('[data-celda="' + clave + '"]'); if (b) b.focus({ preventScroll: true }); };

function accionSan() {
  const r = estado.san.r;
  if (!r || !r.ok || !r.facturas) return null;
  return el('button', { class: 'btn2', onclick: async (ev) => {
    const b = ev.currentTarget; b.disabled = true;
    const x = await api().sanciones_excel();
    b.disabled = false; cs.aviso(x.ok ? 'Guardado en «3. Informes» y abierto' : x.mensaje);
  } }, 'Exportar a Excel');
}

function vistaSan() {
  const S = estado.san, r = S.r;
  const partes = el('div', {}, el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Qué ver' }, ...PARTES_SAN.map(([k, t]) =>
    el('button', { class: 'seg', 'data-parte': k, 'aria-pressed': String(S.parte === k), onclick: () => { S.parte = k; pintar(); $('[data-parte="' + k + '"]').focus(); } }, t))));
  const cuerpo = S.parte === 'como' ? [temaSan('como')] : S.parte === 'llega' ? [llegaSan(), temaSan('llega')]
    : !r ? [cargando('Buscando las facturas que llegaron tarde…')] : !r.ok ? [el('div', { class: 'tarjeta', text: r.mensaje })] : importesSan(r);
  return el('div', { class: 'pila', style: 'gap: 24px' }, partes, ...cuerpo.filter(Boolean));
}
function temaSan(parte) {
  const g = estado.ayuda.g, t = g && g.flatMap((x) => x.temas).find((x) => x.clave === TEMA_SAN[parte]);
  if (t && parte === 'como' && !estado.san.vista) { estado.san.vista = true; estado.ayuda.abiertas.add(t.clave + '|' + t.bloques.find(([tipo]) => tipo === 'preguntas')[1][0].pregunta); }  // la primera, desplegada
  return t ? el('article', { class: 'tarjeta ayuda-tema' }, ...bloquesAyuda(t, t.bloques)) : cargando('Abriendo…');
}

// ---- los importes
function importesSan(r) {
  if (!r.facturas) {
    return [el('div', { class: 'tarjeta todo-bien' }, punto('p-ok'), el('div', {}, el('strong', { text: 'Nada que Hacienda pueda sancionar por retraso' }),
      el('div', { class: 'nota', text: 'Ninguna de las facturas descargadas llegó tarde al SII en los últimos cuatro años.' }))), sinEnviarSan(r), casoSan(r)];
  }
  return [kpisSan(r), sinEnviarSan(r), tablaSan(r), fichaSan(), causasSan(r), casoSan(r),
    el('div', { class: 'nota', text: 'Es orientativo: no quiere decir que Hacienda vaya a sancionar. Las que llegaron tarde antes del ' + r.desde + ' ya han prescrito y no cuentan. Sale de lo descargado del SII desde ' + r.descargado + '.' })];
}

function kpisSan(r) {
  return el('div', { class: 'kpis cuatro' },
    kpi('Posible sanción', eur(r.total), 'Si Hacienda sancionara todos los retrasos', varios(r.facturas, 'factura tarde', 'facturas tarde') + ' desde el ' + r.desde),
    kpi('Pagando en plazo y sin recurrir', eur(r.reducida), 'Un 40 % menos'),
    kpi('Este trimestre', eur(r.este.total), r.este.facturas ? varios(r.este.facturas, 'factura tarde', 'facturas tarde') + ' en el ' + cortoSan(r.trimestre) : 'Ninguna tarde en el ' + cortoSan(r.trimestre)),
    kpi('Con algo que alegar', varios(r.corrigen + r.tecnicas, 'factura', 'facturas'), r.corrigen ? (r.corrigen === 1 ? '1 corrige otra enviada a tiempo' : ent(r.corrigen) + ' corrigen otras enviadas a tiempo') : null,
      r.tecnicas ? (r.corrigen ? ent(r.tecnicas) + ', solo' : 'Solo') + ' si hubo un fallo técnico que puedas demostrar' : null));
}

function sinEnviarSan(r) {
  const s = r.sin_enviar, ver = (filtro) => { estado.compFiltro = filtro; estado.compBusca = ''; ir('comparar', 'vista'); };
  if (!s) return el('div', { class: 'nota' }, 'Con tu libro de IVA, aquí sale también lo que falta por enviar. ', el('button', { class: 'enlace', onclick: () => ver('todas') }, 'Comparar con mi contabilidad'));
  if (!s.facturas && !s.a_tiempo && !s.pasadas) return null;
  const n = s.facturas, linea = (clase, titulo, texto, cuantas, filtro) => el('div', { class: 'explica' }, punto(clase), el('div', { class: 'explica-texto' }, el('div', { text: titulo }),
    el('div', { class: 'nota' }, texto + ' ', filtro ? el('button', { class: 'enlace', onclick: () => ver(filtro) }, cuantas === 1 ? 'Ver cuál es' : 'Ver cuáles son') : null)));
  return el('section', { class: 'tarjeta pila', 'aria-label': 'Sin enviar' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Sin enviar todavía' }), el('span', { class: 'nota', text: 'Según la comparación del ' + s.fecha })),
    el('div', { class: 'pila-8' },
      n ? linea('p-mal', varios(n, 'factura ya fuera de plazo', 'facturas ya fuera de plazo') + ', que ' + (n === 1 ? 'suma ' : 'suman ') + eur(s.importe),
        'Enviar' + (n === 1 ? 'la' : 'las') + ' hoy ' + (s.hoy ? 'suma ' + eur(s.hoy) + ' a la' : 'no cambia la') + ' sanción de este trimestre. Si Hacienda ' + (n === 1 ? 'la' : 'las') + ' encuentra antes, es una omisión: ' + eur(s.omision) + '.', n, 'fuera_de_plazo') : null,
      s.a_tiempo ? linea('p-curso', varios(s.a_tiempo, 'factura aún en plazo', 'facturas aún en plazo'),
        (s.hasta ? (s.a_tiempo === 1 ? 'Tienes hasta el ' : 'La primera acaba el ') + s.hasta + '. ' : '') + 'Si se ' + (s.a_tiempo === 1 ? 'envía' : 'envían') + ' a tiempo, no hay sanción.', s.a_tiempo, 'pendientes_en_plazo') : null,
      s.pasadas ? linea('p-aviso', varios(s.pasadas, 'factura estaba en plazo ese día y ya no', 'facturas estaban en plazo ese día y ya no'), 'Descarga y compara de nuevo para saber si ya ' + (s.pasadas === 1 ? 'está' : 'están') + ' en el SII.') : null));
}

// el año entero: una fila por sociedad y una columna por trimestre. Al pulsar un importe, debajo, de dónde sale
function tablaSan(r) {
  const S = estado.san, trimestres = [1, 2, 3, 4].map((q) => S.anio + 'T' + q);
  const con = r.sociedades.map((s) => ({ ...s, xs: delAnioSan(s, S.anio) })).filter((s) => s.xs.length).sort((a, b) => sumaSan(b.xs) - sumaSan(a.xs) || a.nombre.localeCompare(b.nombre));
  const sin = r.sociedades.filter((s) => !con.some((x) => x.nif === s.nif));
  const elegir = (nif, t) => { S.celda = [nif, t]; pintar(); enfocaSan(nif + '|' + t); facturasSan(); };
  const celda = (s, t) => {
    const x = s.celdas[t], clave = s.nif + '|' + t;
    if (!x) return el('td', { class: 'num', style: 'color: var(--texto-3)' }, el('span', { class: 'celda-san', text: t > r.trimestre ? '' : '–' }));
    return el('td', { class: 'num' }, el('button', { class: 'celda-san', 'data-celda': clave, 'aria-pressed': String(!!S.celda && S.celda.join('|') === clave), onclick: () => elegir(s.nif, t),
      'aria-label': s.nombre + ', ' + cortoSan(t) + ': ' + eur(x.sancion) + ', ' + varios(x.facturas, 'factura', 'facturas') + ', ' + TOPE_SAN[x.regla] },
    el('div', { text: eur(x.sancion) }), el('div', { class: 'nota' }, x.corrigen ? el('span', { class: 'punto p-ok', title: 'Tiene algo que alegar' }) : null, varios(x.facturas, 'factura', 'facturas') + ' · ' + TOPE_SAN[x.regla])));
  };
  const totales = trimestres.map((t) => con.reduce((n, s) => n + (s.celdas[t] ? s.celdas[t].sancion : 0), 0));
  const anios = r.anios.filter((a) => a.facturas || a.anio === S.anio);
  return el('section', { class: 'pila-8', 'aria-label': 'Por sociedad y trimestre' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Por sociedad y trimestre' }),
    anios.length > 1 ? el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Año' }, ...anios.map((a) => el('button', { class: 'seg', 'data-anio': a.anio, 'aria-pressed': String(a.anio === S.anio),
      onclick: () => { S.anio = a.anio; mayorSan(); pintar(); $('[data-anio="' + a.anio + '"]').focus(); facturasSan(); } }, String(a.anio)))) : null),
  !con.length ? el('div', { class: 'tarjeta', text: 'Ninguna factura llegó tarde en ' + S.anio + '.' }) : el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-san' },
    el('thead', {}, el('tr', {}, el('th', { text: 'Sociedad' }), ...trimestres.map((t) => el('th', { text: t[5] + 'T' + (t === r.trimestre ? ', en curso' : '') })), el('th', { text: String(S.anio) }))),
    el('tbody', {}, ...con.map((s) => el('tr', {}, el('td', { text: s.nombre }), ...trimestres.map((t) => celda(s, t)), el('td', { class: 'num total-san', text: eur(sumaSan(s.xs)) }))),
      con.length > 1 ? el('tr', { class: 'fila-total' }, el('td', { text: 'Total' }), ...totales.map((n) => el('td', { class: 'num', text: n ? eur(n) : '' })), el('td', { class: 'num', text: eur(totales.reduce((a, b) => a + b, 0)) })) : null))),
  el('div', { class: 'nota' }, 'Cada factura cuenta en el trimestre en que llegó al SII. «Mínimo»: el 0,5 % no llega a 300 €. «Máximo»: pasa de 6.000 €.'
    + (sin.length && con.length ? ' Sin retrasos en ' + S.anio + ': ' + (sin.length > 3 ? ent(sin.length) + ' sociedades' : sin.map((s) => s.nombre).join(', ').replace(/\.$/, '')) + '.' : '')));
}

// de dónde sale un importe, de izquierda a derecha
function pasosSan(x, primero) {
  const paso = (titulo, valor, nota, clase = '') => el('div', { class: 'paso-san' + clase }, el('div', { class: 'etiqueta', text: titulo }), el('div', { class: 'kpi-valor', text: valor }), el('div', { class: 'nota', text: nota }));
  return el('div', { class: 'pasos-san' }, primero || paso(x.facturas === 1 ? 'La factura' : 'Las facturas suman', eur(x.importe), varios(x.facturas, 'factura', 'facturas') + ', con su IVA'),
    paso('El 0,5 %', eur(x.pct), 'De ese importe, sin los topes'),
    paso('Posible sanción', eur(x.sancion), x.regla === 'minimo' ? 'No llega a 300 €: se aplica el mínimo' : x.regla === 'maximo' ? 'Pasa de 6.000 €: se queda en el máximo' : 'Entre el mínimo y el máximo', ' fuerte'),
    paso('Pagada en plazo, sin recurrir', eur(x.reducida), 'Un 40 % menos'));
}

function fichaSan() {
  const S = estado.san, f = S.f;
  if (!S.celda) return null;
  if (!f) return cargando('Buscando sus facturas…');
  if (!f.ok) return el('div', { class: 'tarjeta', text: f.mensaje });
  const x = f.cuenta, ver = S.todas ? f.facturas : f.facturas.slice(0, 12);
  const nota = (clase, titulo, texto) => el('div', { class: 'explica' }, punto(clase), el('div', { class: 'explica-texto' }, el('div', { text: titulo }), el('div', { class: 'nota', text: texto })));
  return el('section', { class: 'tarjeta pila ficha-san', 'aria-label': 'De dónde sale' }, el('div', {}, el('h2', { text: f.nombre }), el('div', { class: 'nota', text: mayuscula(f.texto) + (x.parcial ? ', solo lo que llegó desde el ' + S.r.desde : '') })),
    pasosSan(x),
    el('div', { class: 'pila-8' },
      x.corrigen ? nota('p-ok', x.corrigen === 1 ? 'Una corrige otra que se envió a tiempo' : ent(x.corrigen) + ' corrigen otras que se enviaron a tiempo',
        'Una corrección no es un retraso. Sin ' + (x.corrigen === 1 ? 'ella' : 'ellas') + ', la sanción ' + (x.sin_ellas ? 'sería de ' + eur(x.sin_ellas) : 'desaparece') + '.') : null,
      x.tecnicas ? nota('p-curso', x.tecnicas === 1 ? 'Una llegó en los cuatro días siguientes al plazo' : ent(x.tecnicas) + ' llegaron en los cuatro días siguientes al plazo',
        'Si no se ' + (x.tecnicas === 1 ? 'pudo' : 'pudieron') + ' enviar por un fallo técnico que puedas demostrar, iba' + (x.tecnicas === 1 ? '' : 'n') + ' a tiempo: la sanción ' + (x.sin_tecnicas ? 'bajaría a ' + eur(x.sin_tecnicas) : 'desaparecería') + '.') : null,
      nota('p-gris', 'Prescribe el ' + x.prescribe, 'Cuatro años después de la última que llegó tarde, si Hacienda no hace nada antes')),
    el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-tardias' }, el('thead', {}, el('tr', {}, ...['Factura', 'Cliente o proveedor', 'Tenía hasta', 'Llegó al SII', 'Importe', 'Por qué es tarde'].map((h) => el('th', { text: h, style: h === 'Importe' ? 'text-align: right' : null })))),
      el('tbody', {}, ...ver.map((y) => el('tr', {}, el('td', { class: 'm' }, el('div', { text: y.num }), el('div', { class: 'nota', text: y.libro })), el('td', { text: y.nombre }), el('td', { class: 'm', text: y.limite }), el('td', { class: 'm', text: y.llego }),
        el('td', { class: 'num', text: eur(y.importe) }), el('td', {}, el('div', { style: 'color: var(--texto-2)', text: y.motivo }),
          y.corrige ? el('div', { class: 'alega' }, punto('p-ok'), 'Corrige la ' + y.corrige.num + ', enviada a tiempo el ' + y.corrige.dia + ' y anulada') : y.tecnico ? el('div', { class: 'alega' }, punto('p-curso'), 'En los cuatro días de más por fallo técnico') : null)))))),
    ver.length < f.facturas.length ? el('div', {}, el('button', { class: 'enlace', onclick: () => { S.todas = true; pintar(); } }, 'Ver las ' + ent(f.facturas.length))) : null);
}

// por qué llegaron tarde las del año y cómo evitarlo, de lo que más pasa a lo que menos
function causasSan(r) {
  const S = estado.san, suma = {};
  for (const s of r.sociedades) for (const [, x] of delAnioSan(s, S.anio)) for (const [k, [n, imp]] of Object.entries(x.causas)) { const y = suma[k] = suma[k] || [0, 0]; y[0] += n; y[1] += imp; }
  const total = Object.values(suma).reduce((a, [n]) => a + n, 0), xs = r.causas.filter(([k]) => suma[k]).sort((a, b) => suma[b[0]][0] - suma[a[0]][0]);
  if (!total) return null;
  return el('section', { class: 'tarjeta pila', 'aria-label': 'Por qué llegan tarde' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Por qué llegan tarde, y cómo evitarlo' }), el('span', { class: 'nota', text: varios(total, 'factura', 'facturas') + ' en ' + S.anio })),
    el('div', { class: 'causas-san' }, ...xs.map(([k, titulo, consejo]) => el('div', {}, el('div', { class: 'cab-tarjeta' }, el('strong', { text: titulo }), el('span', { class: 'm', text: varios(suma[k][0], 'factura', 'facturas') + ' · ' + pct(suma[k][0] * 100 / total) })),
      el('div', { class: 'pista-san', 'aria-hidden': 'true' }, el('i', { style: 'width: ' + suma[k][0] * 100 / total + '%' })), el('div', { class: 'nota', text: 'Suman ' + eur(suma[k][1]) + '. ' + consejo })))));
}

// qué pasaría si hoy llegara tarde una factura
function casoSan(r) {
  const C = estado.san.caso, probar = async () => {
    const x = await api().sancion_caso(C.nif, C.importe);
    if (!x.ok) { cs.aviso(x.mensaje); return; }
    C.r = Object.assign(x, { nombre: (r.sociedades.find((s) => s.nif === C.nif) || {}).nombre }); pintar(); $('#san-caso').focus();
  };
  const x = C.r, rot = (t, y, ancho) => el('label', { class: 'campo-r', style: 'flex: 0 1 ' + ancho }, el('span', { class: 'etiqueta', text: t }), y);
  return el('section', { class: 'tarjeta pila', 'aria-label': 'Calcula un caso' }, el('div', {}, el('h2', { text: 'Calcula un caso' }), el('div', { class: 'nota', text: 'Cuánto subiría la sanción de este trimestre si hoy llegara tarde una factura más.' })),
    el('div', { class: 'filtros', style: 'align-items: flex-end' }, rot('Sociedad', el('select', { class: 'campo', onchange: (ev) => { C.nif = ev.target.value; } }, el('option', { value: '', text: 'Ninguna: solo la factura' }), ...r.sociedades.map((s) => el('option', { value: s.nif, text: s.nombre, selected: s.nif === C.nif }))), '320px'),
      rot('Importe con IVA', campo({ id: 'san-caso', class: 'campo importe', inputmode: 'decimal', value: C.importe, placeholder: '0,00', oninput: (ev) => { C.importe = ev.target.value; }, onkeydown: (ev) => { if (ev.key === 'Enter') probar(); } }), '180px'),
      el('button', { class: 'btn2', onclick: probar }, 'Calcular')),
    x ? el('div', { class: 'pila', 'aria-live': 'polite' }, pasosSan(x, el('div', { class: 'paso-san' }, el('div', { class: 'etiqueta', text: x.llevaba ? 'Con lo que ya lleva' : 'La factura' }), el('div', { class: 'kpi-valor', text: eur(x.importe) }), el('div', { class: 'nota', text: x.llevaba ? 'Este trimestre ya sumaba ' + eur(x.llevaba) : 'Con su IVA' }))),
      el('div', { text: x.antes === null ? 'Costaría ' + eur(x.sancion) + '.' : x.mas ? x.nombre + ' pasaría de ' + eur(x.antes) + ' a ' + eur(x.sancion) + ': ' + eur(x.mas) + ' más.' : x.nombre + ' se quedaría igual, en ' + eur(x.sancion) + ': ' + (x.regla === 'maximo' ? 'ya está en el máximo.' : 'sigue por debajo del mínimo.') })) : null);
}

// ---- si llega una: hasta cuándo se puede alegar, pagar o recurrir
function llegaSan() {
  const L = estado.san.llega, calcula = async () => {
    L.r = null;
    if (L.dia) { const r = await api().sancion_plazos(L.que, L.dia, L.que === 'resolucion' ? L.importe : ''); if (!r.ok) cs.aviso(r.mensaje); else L.r = r; }
    rellenar();
  };
  const caja = el('div', { id: 'san-llega', 'aria-live': 'polite' }), quedan = (n) => (n > 1 ? 'Quedan ' + ent(n) + ' días' : n === 1 ? 'Es mañana' : n === 0 ? 'Es hoy' : 'Ya ha pasado');
  const linea = (titulo, dia, n, extra) => el('div', { class: 'paso-san' + (n < 0 ? ' pasado' : '') }, el('div', { class: 'etiqueta', text: titulo }), el('div', { class: 'kpi-valor', text: dia }), el('div', { class: 'nota', text: quedan(n) + (extra ? '. ' + extra : '') }));
  function rellenar() {
    const r = L.r;
    caja.replaceChildren(...(!r ? [] : [el('div', { class: 'pasos-san dos' }, ...(r.alegar ? [linea('Puedes alegar hasta el', r.alegar, r.quedan, '15 días hábiles')]
      : [linea('Pagar con la rebaja, hasta el', r.pagar, r.quedan_pagar, r.reducida ? 'Son ' + eur(r.reducida) + ', ' + eur(r.ahorro) + ' menos' : 'Un 40 % menos'), linea('Recurrir, hasta el', r.recurrir, r.quedan_recurrir, 'Un mes. Al recurrir se pierde la rebaja')]))]));
  }
  const rot = (t, y, ancho) => el('label', { class: 'campo-r', style: 'flex: 0 1 ' + ancho }, el('span', { class: 'etiqueta', text: t }), y);
  rellenar();
  return el('section', { class: 'tarjeta pila llega-san', 'aria-label': 'Hasta cuándo tienes' }, el('div', {}, el('h2', { text: '¿Hasta cuándo tienes?' }), el('div', { class: 'nota', text: 'Mira en la notificación si es la propuesta, que se puede alegar, o la resolución, que ya se paga o se recurre.' })),
    el('div', { class: 'filtros', style: 'align-items: flex-end' }, el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Qué te ha llegado' }, ...[['propuesta', 'La propuesta'], ['resolucion', 'La resolución']].map(([k, t]) =>
      el('button', { class: 'seg', 'data-llega': k, 'aria-pressed': String(L.que === k), onclick: async () => { L.que = k; L.r = null; pintar(); $('[data-llega="' + k + '"]').focus(); if (L.dia) { await calcula(); pintar(); $('[data-llega="' + k + '"]').focus(); } } }, t))),
    rot('Día en que se notificó', campo({ type: 'date', value: L.dia, onchange: (ev) => { L.dia = ev.target.value; calcula(); } }), '180px'),
    L.que === 'resolucion' ? rot('Sanción, antes de la rebaja', campo({ class: 'campo importe', inputmode: 'decimal', value: L.importe, placeholder: 'Opcional', onchange: (ev) => { L.importe = ev.target.value; calcula(); } }), '200px') : null), caja,
    el('div', { class: 'nota', text: 'Con los fines de semana y los festivos nacionales. Si tu comunidad o tu municipio tienen otros, puede ser algún día más. Vale la fecha que diga la notificación.' }));
}

// ------------------------------------------------------------------ equivalencias
// cómo llama cada programa contable a cada cosa y qué es para Control SII (equivalencias.py). Con un programa, su ficha; con varios,
// antes la lista. Todo viene propuesto: se enseña como texto y solo se elige de una lista lo que falta o lo que se quiere cambiar
const PARTES_EQ = [['codigos', 'Códigos de IVA', 'código de IVA', 'códigos de IVA'], ['columnas', 'Columnas', 'formato nuevo', 'formatos nuevos'],
  ['documentos', 'Documentos', 'documento', 'documentos'], ['sociedades', 'Sociedades', 'nombre de sociedad', 'nombres de sociedad']];
const LIBROS_EQ = [['E', 'Ventas'], ['R', 'Compras']];
const deEq = (nombre) => (/^(Programa|Formato) /.test(nombre) ? 'del ' + nombre.charAt(0).toLowerCase() + nombre.slice(1) : 'de ' + nombre);

async function cargarEq() {
  const E = estado.eq, n = ++E.n, r = await api().equivalencias();
  if (n !== E.n) return;
  Object.assign(E, { r, guardando: false });
  if (r.ok && E.id && !r.programas.some((p) => p.id === E.id)) {  // al decir de quién es un formato, puede pasar a otro programa
    const p = r.programas.find((x) => x.formatos.some((f) => f.firma === E.firma));
    E.id = p ? p.id : null;
  }
  if (estado.vista === 'equivalencias') pintar();
}
// desde el IVA o desde la comparación: directo a lo que hay que decir y con el camino de vuelta
function verEquivalencias(a, desde = 'iva') {
  estado.eq.pide = { id: (a && a.programa) || null, que: (a && a.que) || null, desde };
  ir('equivalencias', 'vista');
}
const limpiaEq = () => Object.assign(estado.eq, { editar: null, v: {}, cambia: null, elegidos: {}, nombre: null, todos: false });
// sigue: después de guardar, a lo siguiente que falte por decir
async function guardarEq(llamada, dicho, sigue) {
  const E = estado.eq;
  E.guardando = true; pintar();
  const r = await llamada();
  if (!r.ok) { E.guardando = false; pintar(); cs.aviso(r.mensaje); return; }
  limpiaEq(); if (sigue) E.que = null;
  await cargarEq();  // si ha cambiado cómo se lee un libro, se vuelven a leer
  cs.aviso(dicho);
}
const repintaEq = (sel) => { pintar(); const n = $(sel); if (n) n.focus(); };

function cabeceraEq(p, accion) {
  const E = estado.eq, [t, s] = TITULOS.equivalencias;
  const atras = p && E.r.programas.length > 1 ? [t, () => { limpiaEq(); E.id = E.que = null; pintar(); }] : E.desde ? [TITULOS[E.desde][0], () => ir(E.desde, 'vista')] : null;
  const lo = !p ? s : (p.sociedades.length ? (p.sociedades.length === 1 ? 'Lo usa ' : 'Lo usan ') + quienesEq(p) : '').replace(/\.?$/, '. ')
    + (p.ficheros === 1 ? 'Un fichero: ' : ent(p.ficheros) + ' ficheros; el último, ') + '«' + p.ultimo + '»';
  return el('div', { class: 'cabecera' }, el('div', { class: 'cabecera-texto' }, atras ? el('div', { class: 'volver' }, el('button', { class: 'enlace', onclick: atras[1] }, svg(ICONOS.volver, 14), atras[0])) : null,
    el('h1', {}, p ? 'Equivalencias ' + deEq(p.nombre) : t, beta('Beta · en desarrollo')), el('p', { class: 'sub', text: lo.trim() })), accion);
}
const quienesEq = (p) => (p.sociedades.length > 2 ? ent(p.sociedades.length) + ' sociedades' : p.sociedades.join(' y '));

function vistaEquivalencias() {
  const E = estado.eq, r = E.r;
  if (!r) return [cabeceraEq(), cargando('Leyendo tus libros de IVA…')];
  if (!r.ok) return [cabeceraEq(), el('div', { class: 'tarjeta', text: r.mensaje })];
  const p = r.programas.length === 1 ? r.programas[0] : r.programas.find((x) => x.id === E.id);
  if (p) return fichaEq(p);
  const ilegibles = !r.ilegibles.length ? null : el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'No se pueden leer' }),
    ...r.ilegibles.map((x) => el('div', { class: 'explica' }, punto('p-aviso'), el('div', { class: 'explica-texto' }, el('div', { text: x.fichero }), el('div', { class: 'nota', text: x.motivo })))));
  if (!r.programas.length) {
    return [cabeceraEq(), el('div', { class: 'pila' }, el('div', { class: 'tarjeta pila' }, el('h2', { text: 'Todavía no hay ningún libro de IVA' }),
      el('div', { style: 'max-width: 720px', text: 'Exporta de tu programa contable el libro de IVA (Excel o CSV) y déjalo en «2. Libros contables», en la carpeta de su sociedad o suelto, si trae las de todas. Aquí verás lo que he entendido de él.' }),
      el('div', { class: 'botones' }, el('button', { class: 'btn2', onclick: () => ir('carpeta', 'accion') }, 'Abrir la carpeta'))), ilegibles)];
  }
  const faltan = (x) => PARTES_EQ.filter(([k]) => x.faltan[k]).map(([k, , una, mas]) => varios(x.faltan[k], una, mas)).join(' y ');
  return [cabeceraEq(), el('div', { class: 'pila', style: 'gap: 24px' }, el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-programas' },
    el('thead', {}, el('tr', {}, ...['Programa contable', 'Lo usan', 'Ficheros', 'Pendiente'].map((h, i) => el('th', { text: h, style: i === 2 ? 'text-align: right' : null })))),
    el('tbody', {}, ...r.programas.map((x) => el('tr', {}, el('td', {}, el('button', { class: 'enlace', onclick: () => { E.id = x.id; E.que = null; pintar(); $('#contenido').focus(); } }, x.nombre)),
      el('td', { text: quienesEq(x) }), el('td', { class: 'num', text: ent(x.ficheros) }),
      el('td', {}, el('span', { class: 'estado' }, punto(faltan(x) ? 'p-aviso' : 'p-ok'), faltan(x) || 'Nada'))))))),
    ilegibles, el('div', { class: 'nota', text: 'Cada programa tiene sus códigos: si dos usan el mismo para cosas distintas, no se mezclan.' }))];
}

function fichaEq(p) {
  const E = estado.eq, r = E.r, partes = PARTES_EQ.filter(([k]) => p.leido || k === 'columnas');
  // al entrar, lo primero que tenga algo pendiente; después no se mueve sola
  const que = E.que = partes.some(([k]) => k === E.que) ? E.que : (partes.find(([k]) => p.faltan[k]) || partes[0])[0];
  const nombrar = () => guardarEq(() => api().equivalencia_nombre(p.id, E.nombre), 'Nombre cambiado');
  const accion = !r.puede || !p.leido ? null : E.nombre === null ? el('button', { class: 'enlace', onclick: () => { E.nombre = p.propio ? p.nombre : ''; repintaEq('#eq-nombre'); } }, 'Cambiar el nombre')
    : el('div', { class: 'botones' }, campo({ id: 'eq-nombre', style: 'width: 260px', value: E.nombre, maxlength: '60', placeholder: p.nombre, 'aria-label': 'Nombre del programa contable',
      oninput: (ev) => { E.nombre = ev.target.value; }, onkeydown: (ev) => { if (ev.key === 'Enter') nombrar(); } }),
    el('button', { class: 'btn2', disabled: E.guardando, onclick: nombrar }, 'Guardar'), el('button', { class: 'enlace', onclick: () => { E.nombre = null; pintar(); } }, 'Cancelar'));
  const pestanas = partes.length < 2 ? null : el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Qué equivalencias', style: 'align-self: flex-start' }, ...partes.map(([k, t]) =>
    el('button', { class: 'seg', id: 'eq-' + k, 'aria-pressed': que === k ? 'true' : 'false', onclick: () => { limpiaEq(); E.que = k; repintaEq('#eq-' + k); } }, t,
      p.faltan[k] ? el('span', { class: 'por-decir', title: 'Pendiente', text: ent(p.faltan[k]) }) : null)));
  return [cabeceraEq(p, accion), el('div', { class: 'pila', style: 'gap: 24px' }, pestanas, ...{ codigos: codigosEq, columnas: columnasEq, documentos: documentosEq, sociedades: sociedadesEq }[que](p, r))];
}

// los botones de lo que se está cambiando. hay: si se ha elegido algo; editando: si se puede dejar como estaba
const botonesEq = (guardar, texto, hay, editando) => el('div', { class: 'botones' }, el('button', { class: 'btn', disabled: estado.eq.guardando || !hay, onclick: guardar }, estado.eq.guardando ? 'Guardando…' : texto),
  editando ? el('button', { class: 'btn2', disabled: estado.eq.guardando, onclick: () => { limpiaEq(); pintar(); } }, 'Cancelar') : null);
const cambiarEq = (que, foco) => (!estado.eq.r.puede || estado.eq.editar === que ? null : el('button', { class: 'btn2', onclick: () => { limpiaEq(); estado.eq.editar = que; repintaEq(foco); } }, 'Cambiar'));

// ---- a dónde va cada código de IVA
async function confirmarEq(filas) {
  const elegido = elegidoEq;
  guardarEq(() => api().iva_confirmar(filas.map((x) => Object.assign({ clave: x.clave, codigo: x.codigo }, elegido(x)))), filas.length === 1 ? '«' + filas[0].codigo + '» guardado' : 'Códigos confirmados');
}
const elegidoEq = (x) => estado.eq.elegidos[x.clave] || { concepto: x.concepto, tipo: x.tipo };

function codigosEq(p, r) {
  const E = estado.eq, por = p.codigos.filter((x) => !x.confirmado), si = p.codigos.filter((x) => x.confirmado), son = { E: 'Ventas', R: 'Compras' };
  const editar = (x) => {
    const e = elegidoEq(x), op = p.opciones[x.libro], pon = (k, v) => { E.elegidos[x.clave] = Object.assign({}, elegidoEq(x), { [k]: v }); };
    return el('div', { class: 'pila-8' }, el('div', { class: 'botones' }, el('select', { class: 'campo', style: 'flex: 1 1 260px; min-width: 0', 'aria-label': 'A dónde va «' + x.codigo + '»', 'data-codigo': x.clave,
      onchange: (ev) => { pon('concepto', ev.target.value); repintaEq('[data-codigo="' + CSS.escape(x.clave) + '"]'); } },
    ...op.map((o) => el('option', { value: o.clave, selected: o.clave === e.concepto, text: o.texto + (o.casillas ? ' · ' + o.casillas : '') + (o.clave === x.propuesto && e.concepto !== o.clave ? ' (propuesta)' : '') }))),
    op.find((o) => o.clave === e.concepto).autoliquida ? el('label', { class: 'rotulo' }, 'Al', el('input', { class: 'campo', style: 'width: 64px; text-align: right', inputmode: 'decimal', value: String(e.tipo).replace('.', ','), 'aria-label': 'Tipo de IVA con el que te lo autoliquidas', oninput: (ev) => pon('tipo', ev.target.value) }), '%') : null),
    el('div', { class: 'nota', text: x.motivo }));
  };
  const tabla = (xs, celdas) => el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-reparto' }, el('thead', {}, el('tr', {}, ...[p.sin_codigos ? 'Tipo de IVA' : 'Código en tu programa', 'Facturas', 'A dónde va', ''].map((h, i) => el('th', { text: h, style: i === 1 ? 'text-align: right' : null })))),
    el('tbody', {}, ...xs.map((x) => el('tr', {}, el('td', {}, el('div', { style: 'font-weight: 500', text: x.codigo }), el('div', { class: 'nota', text: son[x.libro] })), el('td', { class: 'num', text: ent(x.facturas) }), ...celdas(x))))));
  const partes = [];
  if (!p.codigos.length) partes.push(el('div', { class: 'tarjeta', text: 'Todavía no hay ninguna factura leída de este programa. Mira si falta algo por decir en «Documentos» o en «Sociedades».' }));
  if (p.sin_codigos) {
    partes.push(el('div', { class: 'tarjeta pila-8' }, el('div', { text: 'No veo los códigos de IVA en tu libro, así que se reparte por el tipo de IVA y por lo que es cada factura en el SII.' }),
      r.puede ? el('div', {}, el('button', { class: 'enlace', onclick: () => { limpiaEq(); E.que = 'columnas'; E.editar = p.formatos[0].firma; repintaEq('[data-campo="codigo"]'); } }, 'Si los trae, dime en qué columna')) : null));
  }
  if (por.length) {
    partes.push(el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Por confirmar' }), r.puede ? el('button', { class: 'btn', disabled: E.guardando, onclick: () => confirmarEq(por) }, por.length === 1 ? 'Confirmarlo' : 'Confirmar los ' + ent(por.length)) : null),
      tabla(por, (x) => [el('td', {}, r.puede ? editar(x) : [x.texto]), el('td', {}, r.puede && por.length > 1 ? el('button', { class: 'btn2', disabled: E.guardando, 'aria-label': 'Confirmar «' + x.codigo + '»', onclick: () => confirmarEq([x]) }, 'Confirmar') : '')])));
  }
  if (si.length) {
    partes.push(el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Ya confirmados' }), por.length ? null : el('span', { class: 'estado' }, punto('p-ok'), 'Todos')),
      tabla(si, (x) => (E.cambia === x.clave ? [el('td', {}, editar(x)), el('td', {}, el('div', { class: 'botones' }, el('button', { class: 'btn2', disabled: E.guardando, onclick: () => confirmarEq([x]) }, 'Guardar'), el('button', { class: 'enlace', onclick: () => { limpiaEq(); pintar(); } }, 'Cancelar')))]
        : [el('td', {}, x.texto + (x.autoliquida ? ', al ' + String(x.tipo).replace('.', ',') + ' %' : ''), x.casillas ? el('div', { class: 'm nota', text: x.casillas }) : null, x.concepto !== x.propuesto ? el('div', { class: 'nota', text: x.motivo }) : null),
          el('td', {}, r.puede ? el('button', { class: 'enlace', 'aria-label': 'Cambiar «' + x.codigo + '»', onclick: () => { limpiaEq(); E.cambia = x.clave; repintaEq('[data-codigo="' + CSS.escape(x.clave) + '"]'); } }, 'Cambiar') : '')]))));
  }
  partes.push(el('div', { class: 'nota', text: p.abonos[0] ? 'Los abonos van solos a su sitio: los tuyos, a ' + p.abonos[0] + ', y los de tus proveedores, a ' + p.abonos[1] + '.' : 'Los abonos se separan solos: no hay que indicarlo.' }));
  return partes;
}

// ---- qué columna es cada dato
function columnasEq(p, r) {
  const E = estado.eq;
  return p.formatos.map((f) => {
    const ed = r.puede && (f.nuevo || E.editar === f.firma), v = E.v[f.firma] || {}, ids = (c) => v[c.clave] || c.columnas;
    const sinFecha = !f.campos.some((c) => c.clave.startsWith('fecha') && ids(c).length), ver = (c) => ids(c).length || c.obligatorio || c.clave === 'codigo' || (c.clave === 'fecha' && sinFecha);
    const otros = f.campos.filter((c) => !ver(c)).length, filas = f.campos.filter((c) => ver(c) || (ed && E.todos));
    const pon = (c, x) => { E.v[f.firma] = Object.assign({}, v, { [c.clave]: x === '' ? [] : x === 'varias' ? c.columnas : [Number(x)] }); repintaEq('[data-firma="' + f.firma + '"][data-campo="' + c.clave + '"]'); };
    const nombre = (xs) => xs.map((i) => f.titulos[i]).join(' + ');
    const elegir = (c) => el('select', { class: 'campo', 'aria-label': c.texto, 'data-campo': c.clave, 'data-firma': f.firma, onchange: (ev) => pon(c, ev.target.value) },
      el('option', { value: '', text: c.obligatorio ? 'Elige la columna' : 'No lo trae', selected: !ids(c).length }), c.columnas.length > 1 ? el('option', { value: 'varias', text: nombre(c.columnas), selected: ids(c) === c.columnas }) : null,
      ...f.titulos.map((t, i) => el('option', { value: String(i), text: t, selected: ids(c).length === 1 && ids(c)[0] === i })));
    const guardar = () => { E.firma = f.firma; guardarEq(() => api().equivalencia_columnas(f.firma, v), f.nuevo ? 'Guardado. Desde ahora ese libro se lee solo, también al comparar' : 'Guardado. Vale para el IVA y para comparar', f.nuevo); };
    return el('section', { class: 'pila-8' }, f.nuevo ? el('div', { class: 'tarjeta', style: 'margin-bottom: 8px', text: 'Es un formato nuevo. Esto es lo que he entendido: corrige lo que no sea y guárdalo. Desde entonces lo leo solo, aquí y al comparar.' }) : null,
      el('div', { class: 'cab-tarjeta' }, el('div', {}, el('h2', { text: f.fichero }), f.ficheros > 1 ? el('div', { class: 'nota', text: 'Y ' + varios(f.ficheros - 1, 'fichero más', 'ficheros más') + ' con las mismas columnas' }) : null), f.nuevo ? null : cambiarEq(f.firma, '[data-firma="' + f.firma + '"]')),
      el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-eq' }, el('thead', {}, el('tr', {}, ...['Dato', 'Columna en tu programa', 'Ejemplo'].map((h) => el('th', { text: h })))),
        el('tbody', {}, ...filas.map((c) => el('tr', {}, el('td', { text: c.texto }), el('td', {}, ed ? elegir(c) : ids(c).length ? nombre(ids(c)) : el('span', { class: 'nota', text: 'No lo trae' })), el('td', { class: 'nota', text: ids(c).length ? f.ejemplos[ids(c)[0]] : '' })))))),
      ed && otros && !E.todos ? el('div', {}, el('button', { class: 'enlace', onclick: () => { E.todos = true; pintar(); } }, 'Ver ' + varios(otros, 'dato más que puede traer', 'datos más que puede traer'))) : null,
      ed ? el('div', { style: 'margin-top: 8px' }, botonesEq(guardar, 'Guardar', f.nuevo || Object.keys(v).length, !f.nuevo)) : null);
  });
}

// ---- lo que se elige de una lista para cada valor de una columna. filas: [{clave, texto, lineas, es}]; opciones: [[valor, texto]]
function valoresEq(que, titulos, filas, opciones, puede) {
  const E = estado.eq, v = E.v[que] || {}, ed = E.editar === que, falta = filas.some((x) => x.es === null);
  const pon = (x, es) => { E.v[que] = Object.assign({}, v, { [x.clave]: es }); repintaEq('[data-valor="' + CSS.escape(x.clave) + '"]'); };
  const es = (x) => (x.clave in v ? v[x.clave] : x.es);
  const tabla = el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-eq' + (titulos[1] === 'Líneas' ? ' con-lineas' : '') }, el('thead', {}, el('tr', {}, ...titulos.map((h) => el('th', { text: h })))),
    el('tbody', {}, ...filas.map((x) => el('tr', {}, el('td', { style: 'font-weight: 500', text: x.texto }), el('td', x.lineas ? { class: 'num', text: ent(x.lineas) } : { text: x.de }),
      el('td', {}, puede && (ed || x.es === null) ? el('select', { class: 'campo', 'aria-label': 'Qué es «' + x.texto + '»', 'data-valor': x.clave, onchange: (ev) => pon(x, ev.target.value) },
        es(x) === null ? el('option', { value: '', text: 'Elige una', selected: true }) : null, ...opciones.map(([k, t]) => el('option', { value: k, text: t, selected: es(x) === k })))
        : x.es === null ? el('span', { class: 'estado' }, punto('p-aviso'), 'Por decir') : (opciones.find(([k]) => k === x.es) || [null, x.es])[1]))))));
  return { tabla, falta, ed, hay: Object.values(v).some(Boolean), v: Object.fromEntries(Object.entries(v).filter(([, x]) => x)) };
}

function documentosEq(p, r) {
  const E = estado.eq, d = p.documentos, partes = [], dicho = 'Guardado. Vale para el IVA y para comparar';
  if (d.filas.length) {
    const t = valoresEq('documentos', ['En tu programa', 'Líneas', 'Qué es'], d.filas.map((x) => ({ clave: x.valor, texto: x.valor, lineas: x.lineas, es: x.es })), r.documentos, r.puede);
    const todos = Object.assign(Object.fromEntries(d.filas.filter((x) => x.es !== null).map((x) => [x.valor, x.es])), t.v);  // lo que se ve es lo que se guarda
    partes.push(el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Qué es cada documento' }), cambiarEq('documentos', '[data-valor]')),
      el('div', { style: 'color: var(--texto-2)', text: 'Lo dice la columna «' + d.columna + '»' }), t.tabla,
      d.distingue ? null : el('div', { class: 'nota', text: 'Ninguno es un abono, así que los abonos se reconocen porque en el SII son rectificativas o porque vienen en negativo.' }),
      r.puede && (t.falta || t.ed) ? el('div', { style: 'margin-top: 8px' }, botonesEq(() => guardarEq(() => api().equivalencia_documentos(p.id, todos), dicho), 'Guardar', t.hay, t.ed)) : null));
  }
  if (p.libros.length) {
    const faltan = p.libros.filter((x) => x.es === null), estos = E.editar === 'libros' || !faltan.length ? p.libros : faltan, ver = E.todos ? estos : estos.slice(-24);  // los últimos
    const t = valoresEq('libros', ['Fichero', 'Sociedad', 'Es el libro de'], ver.map((x) => ({ clave: x.clave, texto: x.fichero, de: x.sociedad, es: x.es })), LIBROS_EQ, r.puede);
    const mas = ver.length < estos.length ? el('div', {}, el('button', { class: 'enlace', onclick: () => { E.todos = true; pintar(); } }, 'Ver los ' + ent(estos.length) + ' ficheros')) : null;
    partes.push(el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'De qué libro es cada fichero' }), cambiarEq('libros', '[data-valor]')),
      el('div', { style: 'color: var(--texto-2)', text: 'Lo dice su nombre, sus columnas o dónde están sus facturas en el SII' }), t.tabla, mas,
      r.puede && (t.falta || t.ed) ? el('div', { style: 'margin-top: 8px' }, botonesEq(() => guardarEq(() => api().equivalencia_documentos(p.id, {}, t.v), dicho), 'Guardar', t.hay, t.ed)) : null,
      d.filas.length ? null : el('div', { class: 'nota', text: 'Los abonos se reconocen porque en el SII son rectificativas o porque vienen en negativo. Si una columna dice qué es cada documento, indícala en «Columnas».' })));
  }
  return partes;
}

function sociedadesEq(p, r) {
  const n = p.nombres;
  if (!n.filas.length) return [el('div', { class: 'tarjeta', text: 'Cada fichero es de la sociedad en cuya carpeta está. Si tu programa saca un solo libro con todas, déjalo suelto en «2. Libros contables» e indica en «Columnas» cuál dice la sociedad.' })];
  const t = valoresEq('sociedades', ['En tu programa', 'Líneas', 'Sociedad'], n.filas.map((x) => ({ clave: x.valor, texto: x.valor, lineas: x.lineas, es: x.nif })),
    [...r.sociedades.map((s) => [s.nif, s.nombre]), ['-', 'No es de ninguna de mis sociedades']], r.puede);
  return [el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'De qué sociedad es cada nombre' }), cambiarEq('sociedades', '[data-valor]')),
    el('div', { style: 'color: var(--texto-2)', text: 'Lo dice la columna «' + n.columna + '»' }), t.tabla,
    r.puede && (t.falta || t.ed) ? el('div', { style: 'margin-top: 8px' }, botonesEq(() => guardarEq(() => api().equivalencia_sociedades(p.id, t.v), 'Guardado. Vale para el IVA y para comparar'), 'Guardar', t.hay, t.ed)) : null)];
}

// ------------------------------------------------------------------ respuestas del 347
// el 347, en dos partes: lo que declararía cada sociedad (declarados.py) y quién pide confirmar importes, si coinciden con el SII y la
// respuesta ya escrita (m347.py). La de las respuestas son tres pantallas: la lista, «Anotar una petición» y la ficha de cada una
const RESULTADO_347 = { distinta: ['No coincide', 'p-mal'], reparto: ['Otro trimestre', 'p-aviso'], retencion: ['Lleva retención', 'p-gris'],
  sin: ['No dicen importes', 'p-gris'], igual: ['Coincide', 'p-curso'], mal: ['Importe sin entender', 'p-aviso'] };
const ESTADOS_347 = [['pendiente', 'Por contestar'], ['esperando', 'Esperando su respuesta'], ['contestada', 'Contestada']];
const FILTROS_347 = [['todas', 'Todas', 'p-espera'], ['mirar', 'Por mirar', 'p-mal'], ['igual', 'Coinciden', 'p-curso'],
  ['esperando', 'Esperando', 'p-aviso'], ['contestada', 'Contestadas', 'p-ok']];
const grupo347 = (f) => (f.estado !== 'pendiente' ? f.estado : f.resultado === 'igual' ? 'igual' : 'mirar');
const espera = (ms, f) => { clearTimeout(espera.t); espera.t = setTimeout(f, ms); };  // lo último que se escribe, no cada letra

async function cargar347(anio) {
  const R = estado.r347;
  R.cargando = true;
  if (anio) { R.anio = anio; R.r = R.lote = R.dec.r = null; pintar(); }
  const r = await api().respuestas347(R.anio || null);
  R.cargando = false; R.r = r;
  if (r.ok) R.anio = r.anio;
  if (estado.vista === 'cartas') pintar();
}
const volver347 = () => { const R = estado.r347; R.que = 'lista'; R.ficha = R.nueva = R.dec.r = R.r = null; carga347(); pintar(); };

// el título de lo que se abre desde una pantalla, con el enlace para volver a ella
const cabeceraVolver = (clave, volver, titulo, sub, accion) => el('div', { class: 'cabecera' }, el('div', { class: 'cabecera-texto' },
  el('div', { class: 'volver' }, el('button', { class: 'enlace', onclick: volver }, svg(ICONOS.volver, 14), TITULOS[clave][0])), el('h1', { tabindex: '-1', text: titulo }), sub ? el('p', { class: 'sub', text: sub }) : null), accion);
// el título de una pantalla en beta: la etiqueta va junto al nombre de la pantalla, sea el título o el enlace para volver
function cabeceraBeta(clave, volver, titulo, sub, accion, donde) {
  const [t, s] = TITULOS[clave];
  return el('div', { class: 'cabecera' }, el('div', { class: 'cabecera-texto' },
    titulo ? el('div', { class: 'volver' }, el('button', { class: 'enlace', onclick: volver }, svg(ICONOS.volver, 14), donde || t), beta()) : null,
    el('h1', {}, titulo || t, titulo ? null : beta('Beta · en desarrollo')), el('p', { class: 'sub', text: sub || s })), accion);
}
const cabecera347 = (titulo, sub, accion) => cabeceraBeta('cartas', volver347, titulo, sub, accion);

function vista347() {
  const R = estado.r347;
  if (R.que === 'nueva') return vistaNueva347();
  if (R.que === 'ficha') return R.ficha ? vistaFicha347() : [cabecera347(' '), cargando('Preparando la respuesta…')];
  return R.parte === 'declarar' ? vistaDec() : vistaLista347();
}

// ---- lo que declararía cada sociedad si tuviera que presentarlo: el resumen, lo que conviene mirar y quién entra (declarados.py)
const PARTES_347 = [['declarar', 'Lo que declararías'], ['respuestas', 'Respuestas']];
const carga347 = (anio) => (estado.r347.parte === 'declarar' ? cargarDec(anio) : cargar347(anio));
// el año vale para las dos partes: al cambiarlo, la otra se vuelve a pedir al abrirla
const anio347 = (r) => el('label', { class: 'rotulo' }, 'Año', el('select', { class: 'campo', style: 'width: 96px', 'data-dec': 'anio', onchange: (ev) => carga347(Number(ev.target.value)) },
  ...r.anios.map((a) => el('option', { value: a, text: a, selected: a === r.anio }))));
function partes347() {
  const R = estado.r347, elegir = (k) => { R.parte = k; if (!(k === 'declarar' ? R.dec.r : R.r)) carga347(); pintar(); $('[data-parte="' + k + '"]').focus(); };
  const faltan = R.dec.r && R.dec.r.ok ? R.dec.r.pendientes : R.r && R.r.ok ? R.r.filas.filter((f) => f.estado === 'pendiente').length : 0;
  return el('div', {}, el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Qué ver' }, ...PARTES_347.map(([k, t]) => el('button', { class: 'seg', 'data-parte': k,
    'aria-pressed': String(R.parte === k), onclick: () => elegir(k) }, t, k === 'respuestas' && faltan ? el('span', { class: 'por-decir', title: 'Por contestar', text: ent(faltan) }) : null))));
}

async function cargarDec(anio, foco) {
  const R = estado.r347, D = R.dec, n = ++D.n;
  if (anio) { R.anio = anio; R.r = R.lote = D.r = null; }
  D.abierta = D.facturas = null; D.ocupado = 'lista'; pintar();
  const r = await api().declarado347(R.anio || null, D.f);
  if (n !== D.n) return;
  D.r = r; D.ocupado = '';
  if (r.ok) R.anio = r.anio;
  if (estado.vista !== 'cartas' || R.parte !== 'declarar' || R.que !== 'lista') return;
  pintar();
  const c = foco && document.querySelector(foco); if (c) c.focus({ preventScroll: true });
}
// cambia los filtros; el foco se queda en lo que se ha tocado
const filtrarDec = (cambios, foco) => { Object.assign(estado.r347.dec.f, cambios); cargarDec(null, foco); };

function vistaDec() {
  const R = estado.r347, D = R.dec, r = D.r;
  const accion = r && r.ok ? el('div', { class: 'botones' }, anio347(r), r.hay ? el('button', { class: 'btn2', disabled: !!D.ocupado, onclick: excelDec }, D.ocupado === 'excel' ? 'Preparando el Excel…' : 'Exportar a Excel') : null) : null;
  const pon = (...xs) => [cabecera347(null, null, accion), el('div', { class: 'pila', style: 'gap: 24px' }, partes347(), ...xs)];
  if (!r) return pon(cargando('Sumando las facturas del año…'));
  if (!r.ok) return pon(el('div', { class: 'tarjeta', text: r.mensaje }));
  const una = D.f.nif && r.sociedades.find((s) => s.nif === D.f.nif);
  if (!r.hay) return pon(el('div', { class: 'tarjeta pila' }, el('h2', { text: 'No hay facturas de ' + r.anio }), el('div', { text: 'En lo descargado no hay ninguna factura de ese año. Elige otro año o descarga antes.' })));
  return pon(el('div', { class: 'nota', style: 'max-width: 860px; margin-top: -8px', text: 'Tus sociedades están en el SII y no presentan el 347. Esto es lo que declararían si tuvieran que hacerlo: quien sale aquí puede escribirte para confirmar importes.' }),
    una ? modeloDec(r, una) : kpisDec(r), r.revisar.length ? revisarDec(r) : null, !una && r.sociedades.length > 1 ? sociedadesDec(r) : null, relacionDec(r), noDiceDec());
}

const importesDec = (x) => 'Suman ' + eur(x.importe);
function kpisDec(r) {
  const s = r.resumen, n = s.compras.n + s.ventas.n;
  return el('div', { class: 'kpis cuatro' }, kpi('Declararías', ent(n), 'Los que pasan de 3.005,06\u00a0€ en el año', r.sociedades.length > 1 ? 'En ' + ent(r.sociedades.length) + ' sociedades, cada una el suyo' : null),
    kpi('Compras (clave A)', varios(s.compras.n, 'proveedor', 'proveedores'), importesDec(s.compras)), kpi('Ventas (clave B)', varios(s.ventas.n, 'cliente', 'clientes'), importesDec(s.ventas)),
    kpi('Te han preguntado', ent(s.preguntan), !s.preguntan ? 'Nadie todavía' : s.pendientes ? ent(s.pendientes) + ' por contestar' : 'Contestadas o esperando',
      s.preguntan ? el('button', { class: 'enlace', onclick: () => $('[data-parte="respuestas"]').click() }, 'Ver las respuestas') : null));
}
// con una sociedad elegida, la hoja resumen de su modelo
function modeloDec(r, s) {
  return cabeceraModelo('347', [['Ejercicio', String(r.anio)], ['NIF', s.nif], ['Declarados', ent(s.lineas)], ['Compras (A)', ent(s.compras.lineas) + ' · ' + eur(s.compras.importe), true],
    ['Ventas (B)', ent(s.ventas.lineas) + ' · ' + eur(s.ventas.importe), true], ['Meses', s.meses ? s.meses.dice : '', true]], 'Importe anual de las operaciones', s.importe,
  el('span', { class: 'estado estado-largo' }, punto('p-gris'), 'Simulación: no se presenta'));
}

function revisarDec(r) {
  const verlo = { descargar: () => ir('descargar', 'vista'), ue349: () => filtrarDec({ ver: 'ue349', aviso: '', busca: '', libro: 'recibidas' }, '[data-dec="ver-ue349"]') };
  return el('section', { class: 'tarjeta pila' }, el('h2', { text: 'Por revisar' }), el('ul', { class: 'lista-revisar' }, ...r.revisar.map((a) => {
    const va = a.aviso === 'descargar' && consulta() ? null : a.aviso && (verlo[a.aviso] || (() => filtrarDec({ aviso: a.aviso, ver: 'todos', busca: '', libro: '' }, '#dec-aviso button')));
    const dentro = [punto(a.clase), el('span', { class: 'revisar-texto' }, el('span', { text: a.titulo }), el('span', { class: 'nota', text: a.detalle })), va ? svg(FLECHA) : null];
    return el('li', {}, va ? el('button', { class: 'revisar', onclick: va }, ...dentro) : el('div', { class: 'revisar' }, ...dentro));
  })));
}

const MESES_DEC = { completo: 'p-ok', curso: 'p-curso', faltan: 'p-aviso', nada: 'p-gris' };
function sociedadesDec(r) {
  const suma = r.resumen, fila = (nombre, x, meses, clase) => el('tr', { class: clase }, el('td', {}, nombre), el('td', { class: 'num', text: ent(x.lineas) }), el('td', { class: 'num', text: eur(x.compras.importe) }),
    el('td', { class: 'num', text: eur(x.ventas.importe) }), el('td', { class: 'num', style: 'font-weight: 500', text: eur(x.importe) }), el('td', { title: meses ? meses.texto : null }, meses ? el('span', { class: 'estado' }, punto(MESES_DEC[meses.estado]), meses.dice) : ''));
  return el('section', { class: 'pila-8' }, el('h2', { text: 'El 347 de cada sociedad' }), el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos' },
    el('thead', {}, el('tr', {}, ...['Sociedad', 'Declarados', 'Compras (A)', 'Ventas (B)', 'Importe anual', 'Meses de ' + r.anio].map((h, i) => el('th', { text: h, style: i && i < 5 ? 'text-align: right' : null })))),
    el('tbody', {}, ...r.sociedades.map((s) => fila(el('button', { class: 'enlace', onclick: () => filtrarDec({ nif: s.nif, ver: '', aviso: '', busca: '' }, '[data-dec="nif"]') }, s.nombre), s, s.meses)), fila('Total', suma, null, 'fila-total')))));
}

// ---- la relación de declarados, con los filtros; y lo que no va, por su motivo
const NO_VAN = { umbral: 'No llegan', ue349: 'Van en el 349', retencion: 'Con retención', importacion: 'Importaciones', exportacion: 'Exportaciones', propia: 'La propia sociedad', sin_nif: 'Sin identificar' };
function relacionDec(r) {
  const D = estado.r347.dec, f = D.f, todas = !f.nif, van = (r.resumen.motivos || {})[''] || 0, n = van + r.motivos.reduce((s, m) => s + m[3], 0), motivo = r.motivos.find(([k]) => k === f.ver);
  const buscar = () => filtrarDec({ aviso: '' }, '[data-dec="busca"]');
  const filtros = el('div', { class: 'filtros' }, r.sociedades.length < 2 ? null : el('select', { class: 'campo', style: 'width: 260px', 'aria-label': 'Sociedad', 'data-dec': 'nif', onchange: (ev) => filtrarDec({ nif: ev.target.value }, '[data-dec="nif"]') },
    el('option', { value: '', text: 'Todas las sociedades' }), ...r.sociedades.map((s) => s).sort((a, b) => a.nombre.localeCompare(b.nombre, 'es')).map((s) => el('option', { value: s.nif, text: s.nombre, selected: s.nif === f.nif }))),
  el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Compras o ventas' }, ...[['', 'Las dos'], ['recibidas', 'Compras'], ['emitidas', 'Ventas']].map(([k, t]) =>
    el('button', { class: 'seg', 'data-dec': 'libro-' + k, 'aria-pressed': String(f.libro === k), onclick: () => filtrarDec({ libro: k }, '[data-dec="libro-' + k + '"]') }, t))),
  campo({ value: f.busca, type: 'search', placeholder: 'Nombre o NIF', style: 'flex: 1 1 200px; width: auto', 'aria-label': 'Buscar', 'data-dec': 'busca', oninput: (ev) => { f.busca = ev.target.value; }, onkeydown: (ev) => { if (ev.key === 'Enter') buscar(); } }),
  el('button', { class: 'btn2', onclick: buscar }, 'Buscar'));
  const ver = el('div', { class: 'leyenda-filtro', role: 'group', 'aria-label': 'Cuáles ver' }, ...[['', 'Entran', 'p-ok', van], ...r.motivos.map(([k, , , c]) => [k, NO_VAN[k], 'p-gris', c]), ['todos', 'Todos', 'p-espera', n]].map(([k, t, c, m]) =>
    el('button', { class: 'ley', 'data-dec': 'ver-' + k, 'aria-pressed': String(f.ver === k), onclick: () => filtrarDec({ ver: k, aviso: '' }, '[data-dec="ver-' + k + '"]') }, punto(c), t, el('span', { class: 'm cuenta', text: ent(m) }))));
  const quitar = () => filtrarDec({ libro: '', ver: '', busca: '', aviso: '' }, '[data-dec="ver-"]');
  return el('section', { class: 'pila-8', 'aria-busy': String(!!D.ocupado) }, el('h2', { text: 'Relación de declarados' }), filtros, ver,
    f.aviso ? el('div', { class: 'nota', id: 'dec-aviso' }, 'Solo los que has pedido ver desde «Por revisar». ', el('button', { class: 'enlace', onclick: quitar }, 'Ver todos los que entran')) : motivo ? el('div', { class: 'nota', style: 'max-width: 860px', text: motivo[2] }) : null,
    r.filas.length ? tablaDec(r, todas) : el('div', { class: 'tarjeta' }, 'Nadie con esos filtros. ', el('button', { class: 'enlace', onclick: quitar }, 'Quitar los filtros')),
    el('div', { class: 'nota', text: (r.total > r.filas.length ? 'Se ven los ' + ent(r.filas.length) + ' primeros de ' + ent(r.total) + '; el Excel los lleva todos. ' : '') + 'Importes con IVA, en el trimestre en que está cada factura en el SII. Las anuladas no cuentan.' }));
}

const HA_PREGUNTADO = { pendiente: 'Ha preguntado: por contestar', esperando: 'Ha preguntado: esperando su respuesta', contestada: 'Ha preguntado: contestada' };
function tablaDec(r, todas) {
  const D = estado.r347.dec, motivos = Object.fromEntries(r.motivos.map(([k, t]) => [k, t])), conMotivo = D.f.ver === 'todos', cols = 9 - (todas ? 0 : 1) + (conMotivo ? 1 : 0);
  const cab = ['Cliente o proveedor', ...(todas ? ['Sociedad'] : []), 'Clave', '1T', '2T', '3T', '4T', 'Importe anual', 'Fact.', ...(conMotivo ? ['¿Entra?'] : [])], derecha = new Set(['1T', '2T', '3T', '4T', 'Importe anual', 'Fact.']);
  return el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos tabla-347' }, el('thead', {}, el('tr', {}, ...cab.map((h) => el('th', { text: h, style: derecha.has(h) ? 'text-align: right' : null })))),
    el('tbody', {}, ...r.filas.flatMap((x) => {
      const abierta = D.abierta === x.id, mira = x.avisos.filter((a) => a.corto);
      return [el('tr', {}, el('td', {}, el('button', { class: 'enlace', 'data-linea': x.id, 'aria-expanded': String(abierta), onclick: () => abrirDec(x) }, x.nombre),
        el('div', { class: 'nota' }, x.nif ? el('span', { class: 'm', text: x.nif }) : null, x.pais ? ' · ' + x.pais : null, x.grupo ? el('span', { class: 'chip', style: 'margin-left: 8px', text: 'Del grupo' }) : null),
        ...mira.map((a) => el('div', { class: 'nota' }, punto(a.clase), a.corto)), x.peticion ? el('div', { class: 'nota' }, punto('p-curso'), HA_PREGUNTADO[x.peticion.estado]) : null),
      ...(todas ? [el('td', { style: 'color: var(--texto-2)', text: x.sociedad })] : []), el('td', {}, x.clave + ' · ' + (x.clave === 'A' ? 'Compras' : 'Ventas'), ...x.marcas.map((m) => el('div', { class: 'nota', text: m }))),
      ...x.trimestres.map((t) => el('td', { class: 'num', style: 'color: var(--texto-2)', text: x.caja || !t ? '' : fmt.format(t) })), el('td', { class: 'num', style: 'font-weight: 500', text: eur(x.importe) }), el('td', { class: 'num', text: ent(x.facturas) }),
      ...(conMotivo ? [el('td', {}, el('span', { class: 'estado' }, punto(x.motivo ? 'p-gris' : 'p-ok'), x.motivo ? motivos[x.motivo] : 'Entra'))] : [])), abierta ? detalleDec(r, x, cols) : null].filter(Boolean);
    }), r.total > 1 ? el('tr', { class: 'fila-total' }, el('td', { text: 'Total', colspan: todas ? '3' : '2' }), ...r.suma.trimestres.map((t) => el('td', { class: 'num', text: fmt.format(t) })), el('td', { class: 'num', text: eur(r.suma.importe) }), el('td'), conMotivo ? el('td') : null) : null)));
}

async function abrirDec(x) {
  const D = estado.r347.dec, r = D.r, foco = () => { const b = document.querySelector('[data-linea="' + CSS.escape(x.id) + '"]'); if (b) b.focus({ preventScroll: true }); };
  D.facturas = null; D.todas = false; D.abierta = D.abierta === x.id ? null : x.id; pintar(); foco();
  if (!D.abierta) return;
  const f = await api().facturas347(r.anio, x.id);
  if (D.abierta !== x.id || D.r !== r) return;
  if (!f.ok) { cs.aviso(f.mensaje); D.abierta = null; } else D.facturas = f;
  pintar(); foco();
}
// una línea por dentro: qué conviene mirar, sus facturas y lo que se puede hacer con ella
function detalleDec(r, x, cols) {
  const D = estado.r347.dec, f = D.facturas, compras = x.libro === 'recibidas', ver = f ? (D.todas ? f.facturas : f.facturas.slice(0, 12)) : [];
  const anotar = () => nueva347(null, { nif: x.nif, nombre: x.nombre, nif_soc: x.nif_soc, libro: x.libro, retencion: x.motivo === 'retencion' });
  const retencion = async (ev) => {
    const casilla = ev.target; casilla.disabled = true;
    const y = await api().retencion347(x.nif_soc, x.libro, x.nif, casilla.checked).catch(() => ({ ok: false, mensaje: 'Algo ha fallado y no se ha guardado' }));
    if (!y.ok) { cs.aviso(y.mensaje); casilla.disabled = false; casilla.checked = !casilla.checked; return; }
    cs.aviso(y.lleva ? x.nombre + ' lleva retención: ya no entra' : x.nombre + ' no lleva retención');
    estado.r347.r = null; cargarDec(null, '[data-dec="ver-' + D.f.ver + '"]');
  };
  const marcable = !['sin_nif', 'propia', 'importacion'].includes(x.motivo) && !(x.motivo === 'retencion' && !compras && !r.puede);
  return el('tr', { class: 'abierta' }, el('td', { colspan: String(cols) }, el('div', { class: 'pila-8' }, ...x.avisos.map((a) => el('div', { class: 'explica' }, punto(a.clase), el('div', { class: 'explica-texto', style: 'max-width: 820px', text: a.texto }))),
    !f ? el('div', { class: 'nota', text: 'Buscando sus facturas…' }) : el('div', { class: 'facturas-iva' }, el('table', { class: 'tabla llana' },
      el('thead', {}, el('tr', {}, ...['Factura', 'Fecha', ...(compras ? ['Registrada'] : []), 'Trimestre', 'Total con IVA'].map((h) => el('th', { text: h, style: h === 'Total con IVA' ? 'text-align: right' : null })))),
      el('tbody', {}, ...ver.map((y) => el('tr', {}, el('td', { class: 'm', text: y.num }), el('td', { class: 'm', text: y.fecha }), ...(compras ? [el('td', { class: 'm', text: y.registro })] : []), el('td', { text: y.trimestre }), el('td', { class: 'num', text: eur(y.total) })))))),
    f && f.facturas.length > ver.length ? el('div', {}, el('button', { class: 'enlace', onclick: () => { D.todas = true; pintar(); } }, 'Ver las ' + ent(f.facturas.length))) : f && f.total > f.facturas.length ? el('div', { class: 'nota', text: 'Se ven las ' + ent(f.facturas.length) + ' primeras de ' + ent(f.total) + '.' }) : null,
    el('div', { class: 'botones' }, x.peticion ? el('button', { class: 'btn2', onclick: () => ficha347(x.peticion.clave) }, 'Ver su petición') : x.nif && r.puede && ['', 'umbral', 'retencion'].includes(x.motivo) ? el('button', { class: 'btn2', onclick: anotar }, 'Anotar que ha preguntado') : null,
      x.nif ? el('button', { class: 'enlace', onclick: () => verFacturas({ libro: x.libro, nif: x.nif_soc, desde: r.anio + '/01', hasta: r.anio + '/12', busca: x.nif }) }, 'Ver en Datos descargados') : null,
      marcable && r.puede && x.nif ? el('label', { class: 'casilla-texto' }, el('input', { type: 'checkbox', checked: x.motivo === 'retencion', onchange: retencion }), (compras ? 'Sus' : 'Tus') + ' facturas llevan retención, todos los años') : null))));
}

async function excelDec() {
  const R = estado.r347, r = await pedir(R.dec, 'excel', () => api().excel347(R.anio, R.dec.f.nif));
  if (r) { pintar(); cs.aviso('Guardado en «3. Informes» y abierto'); }
}

function noDiceDec() {
  return el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'Lo que el SII no dice' }), el('ul', { class: 'lista-llana' }, ...[
    ['Las retenciones.', ' Lo que lleva retención no va en el 347. Márcalo al abrir cada cliente o proveedor.'], ['Los cobros en efectivo', ' de más de 6.000 € al año de un mismo cliente, que se declaran aparte.'],
    ['Lo que no lleva factura:', ' seguros, gastos del banco y subvenciones.']].map(([a, b]) => el('li', {}, el('strong', { text: a }), b))),
  el('div', {}, enlaceAyuda('347', null, 'Las normas del 347, en la Ayuda')));
}

// ---- la lista
function vistaLista347() {
  const R = estado.r347, r = R.r;
  if (!r) return [cabecera347(), partes347(), cargando('Sumando las facturas del año…')];
  if (!r.ok) return [cabecera347(), partes347(), el('div', { class: 'tarjeta', text: r.mensaje })];
  const anotar = r.puede ? el('button', { class: 'btn', onclick: () => nueva347() }, 'Anotar una petición') : null;
  const accion = el('div', { class: 'botones' }, anio347(r), anotar), quienes = () => el('button', { class: 'enlace', onclick: () => $('[data-parte="declarar"]').click() }, 'Ver quiénes son');
  const n = (k) => r.filas.filter((f) => k === 'todas' || grupo347(f) === k).length, iguales = n('igual'), mirar = n('mirar');
  if (!r.filas.length) {
    return [cabecera347(null, null, accion), partes347(), el('div', { class: 'tarjeta pila', style: 'margin-top: 24px' }, el('h2', { text: 'Nadie te ha preguntado todavía por ' + r.anio }),
      el('div', { style: 'max-width: 720px', text: 'Cuando un cliente o un proveedor te escriba para confirmar sus importes, anótalo aquí: ves al momento si coinciden con lo que tienes en el SII y, si no, qué facturas lo explican.' }),
      el('div', { class: 'nota' }, r.pasan ? 'En ' + r.anio + ' hay ' + ent(r.pasan) + (r.pasan === 1 ? ' cliente o proveedor que pasa' : ' clientes y proveedores que pasan') + ' de 3.005,06 €, y cualquiera de ellos puede preguntar. '
        : 'Con lo que tienes descargado de ' + r.anio + ', ningún cliente ni proveedor pasa de 3.005,06 €. ', r.pasan ? quienes() : null))];
  }
  const kpis = el('div', { class: 'kpis' },
    kpi('Peticiones de ' + r.anio, ent(r.filas.length), 'De ' + ent(r.pasan) + ' que declararías', quienes()),
    kpi('Por contestar', ent(iguales + mirar), iguales + mirar ? (iguales ? ent(iguales) + (iguales === 1 ? ' coincide' : ' coinciden') : 'Ninguna coincide') + (mirar ? ' y ' + ent(mirar) + (mirar === 1 ? ' hay que mirarla' : ' hay que mirarlas') : '') : 'Están todas contestadas'),
    kpi('Esperando su respuesta', ent(n('esperando')), n('esperando') ? 'Les has pedido el detalle' : 'Ninguna'),
    kpi('Plazo de su 347', r.plazo, r.quedan < 0 ? 'Ya ha terminado' : r.quedan === 0 ? 'Termina hoy' : 'Quedan ' + ent(r.quedan) + ' días', 'Lo presentan ellos, en febrero'));
  const filtros = el('div', { class: 'leyenda-filtro' }, ...FILTROS_347.map(([k, t, c]) => el('button', { class: 'ley', 'aria-pressed': R.filtro === k ? 'true' : 'false',
    disabled: !n(k) && R.filtro !== k, onclick: () => { R.filtro = k; pintar(); } }, punto(c), t, el('span', { class: 'm cuenta', text: ent(n(k)) }))));
  const lote = !r.puede || !iguales || R.lote ? null : el('button', { class: 'btn2', disabled: R.contestando, onclick: contestarLote347 },
    R.contestando ? 'Preparando las respuestas…' : iguales === 1 ? 'Contestar la que coincide' : 'Contestar las ' + ent(iguales) + ' que coinciden');
  const filas = r.filas.filter((f) => R.filtro === 'todas' || grupo347(f) === R.filtro);
  return [cabecera347(null, null, accion), el('div', { class: 'pila' }, partes347(), kpis, R.lote ? avisoLote347() : null,
    el('div', { class: 'barra-datos' }, filtros, lote),
    filas.length ? el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos' },
      el('thead', {}, el('tr', {}, ...['Quién pregunta', 'A qué sociedad', 'Son', 'Según el SII', 'Según ellos', 'Diferencia', 'Estado'].map((h, i) => el('th', { text: h, style: i > 2 && i < 6 ? 'text-align: right' : null })))),
      el('tbody', {}, ...filas.map((f) => {
        const [t, c] = f.estado === 'esperando' ? ['Esperando', 'p-aviso'] : f.estado === 'contestada' ? ['Contestada', 'p-ok'] : RESULTADO_347[f.resultado];
        return el('tr', {}, el('td', {}, el('button', { class: 'enlace', onclick: () => ficha347(f.clave) }, f.nombre), el('div', { class: 'm nota', text: f.nif })),
          el('td', { text: f.sociedad }), el('td', { text: f.son }), el('td', { class: 'num', text: f.resultado === 'retencion' ? 'No va' : eur(f.nuestro) }),
          el('td', { class: 'num', text: f.suyo === null ? '' : eur(f.suyo) }), el('td', { class: 'num', text: f.dif === null || f.resultado === 'retencion' ? '' : eur(f.dif) }),
          el('td', {}, el('span', { class: 'estado' }, punto(c), t), el('div', { class: 'nota', text: f.estado === 'pendiente' ? 'Por contestar' : (f.estado === 'esperando' ? 'Desde el ' : 'El ') + f.desde })));
      })))) : el('div', { class: 'nota', text: 'Ninguna aquí' }),
    el('div', { class: 'nota', text: 'Importes con IVA, como en el 347. Las sociedades que están en el SII no lo presentan; quien te pregunta, sí.' }))];
}

async function contestarLote347() {
  const R = estado.r347;
  R.contestando = true; pintar();
  const r = await api().contestar347(R.anio);
  R.contestando = false;
  if (!r.ok) cs.aviso(r.mensaje); else R.lote = r;
  pintar();
}
function avisoLote347() {
  const R = estado.r347, l = R.lote, n = l.claves.length;
  const que = [l.correos ? ent(l.correos) + (l.correos === 1 ? ' correo abierto' : ' correos abiertos') : '', l.cartas ? ent(l.cartas) + (l.cartas === 1 ? ' carta en PDF' : ' cartas en PDF') + ', en «3. Informes»' : ''].filter(Boolean).join(' y ');
  const marcar = async () => { const r = await api().cambiar347(l.claves, { estado: 'contestada' }); if (!r.ok) { cs.aviso(r.mensaje); return; } R.lote = null; cargar347(); };
  return el('div', { class: 'tarjeta barra-datos', role: 'status' }, el('div', {}, el('strong', { text: 'Preparadas: ' + (que || 'ninguna') }),
    el('div', { class: 'nota', text: 'Nada se ha enviado todavía. Cuando las envíes, márcalas como contestadas.' + (l.quedan ? ' Quedan ' + ent(l.quedan) + ' más para la próxima tanda.' : '') })),
    el('div', { class: 'botones' }, n ? el('button', { class: 'btn', onclick: marcar }, n === 1 ? 'Marcarla como contestada' : 'Marcar las ' + ent(n) + ' como contestadas') : null,
      el('button', { class: 'btn2', onclick: () => { R.lote = null; pintar(); } }, 'Ahora no')));
}

// ---- anotar una petición
// p: la petición que se cambia. desde: a quién se apunta, si se viene de lo que se declararía
function nueva347(p, desde) {
  const R = estado.r347, hoy = new Date(), s = (v) => (v === null || v === undefined ? '' : fmt.format(v)), x = (p && p.suyos) || [];
  R.nueva = { anio: R.anio, nif: '', nombre: '', nif_soc: '', libro: 'recibidas', por: 'correo', correo: '', retencion: false,
    llegada: String(hoy.getDate()).padStart(2, '0') + '/' + String(hoy.getMonth() + 1).padStart(2, '0') + '/' + hoy.getFullYear(),
    ...(p || desde || {}), modo: !p || x.length === 4 ? 'trimestres' : x.length ? 'total' : 'nada',
    t: x.length === 4 ? x.map(s) : ['', '', '', ''], total: x.length === 1 ? s(x[0]) : '', suelto: !!p && p.nombre === p.nif, busca: p || desde ? quien347(p || desde) : '', cambia: !!p, prueba: null };
  R.que = 'nueva';
  opciones().then(() => { if (!R.nueva) return; if (!R.nueva.nif_soc && estado.opciones.ok) R.nueva.nif_soc = estado.opciones.sociedades[0].nif; if (R.que === 'nueva') pintar(); });
  pintar(); probar347();
  const c = $('#r347-quien'); if (c && !p) c.focus();
}
const quien347 = (n) => (n.nombre === n.nif ? n.nif : n.nombre + ' · ' + n.nif);
const suyos347 = (n) => (n.modo === 'trimestres' ? n.t : n.modo === 'total' ? [n.total] : []);

function probar347() {
  const n = estado.r347.nueva;
  if (!n) return;
  if (!n.nif) { n.prueba = null; resultado347(); return; }
  espera(120, async () => {
    const r = await api().probar347({ anio: n.anio, nif: n.nif, nif_soc: n.nif_soc, libro: n.libro, retencion: n.retencion, suyos: suyos347(n) });
    if (estado.r347.nueva !== n) return;
    n.prueba = r; resultado347();
  });
}

function vistaNueva347() {
  const R = estado.r347, n = R.nueva, o = estado.opciones, rot = (t, x, base) => el('label', { class: 'campo-r', style: base ? 'flex-basis: ' + base : null }, el('span', { class: 'etiqueta', text: t }), x);
  const pon = (k) => (ev) => { n[k] = ev.target.value; }, prueba = (k) => (ev) => { n[k] = ev.target.value; probar347(); };
  const elegir = (k, xs, otro) => el('select', { class: 'campo', onchange: otro || pon(k) }, ...xs.map(([v, t]) => el('option', { value: v, text: t, selected: n[k] === v })));
  const lista = el('div', { id: 'r347-lista', class: 'sugerencias', hidden: true });
  const quien = campo({ id: 'r347-quien', type: 'search', value: n.busca, placeholder: 'Escribe su nombre o su NIF', autocomplete: 'off', disabled: n.cambia, oninput: (ev) => buscar347(ev.target.value) });
  const caja = el('div', { class: 'pila', id: 'r347-resultado' });
  const importes = n.modo === 'nada' ? el('div', { class: 'nota', text: 'La respuesta les dará tus importes.' })
    : el('div', { class: 'campos' }, ...(n.modo === 'total' ? [rot('Total del año', campo({ class: 'campo importe', inputmode: 'decimal', value: n.total, oninput: prueba('total') }))]
      : ['1.er trimestre', '2.º trimestre', '3.er trimestre', '4.º trimestre'].map((t, i) => rot(t, campo({ class: 'campo importe', inputmode: 'decimal', value: n.t[i], oninput: (ev) => { n.t[i] = ev.target.value; probar347(); } }), '120px'))));
  const izquierda = el('div', { class: 'pila' },
    el('section', { class: 'tarjeta pila' }, el('h2', { text: 'Quién pregunta' }),
      el('div', { class: 'campos' }, el('div', { class: 'campo-r', style: 'flex-basis: 320px; position: relative' }, el('label', { class: 'etiqueta', for: 'r347-quien', text: 'Cliente o proveedor' }), quien, lista),
        n.suelto ? rot('Su nombre', campo({ value: n.nombre === n.nif ? '' : n.nombre, placeholder: 'Como saldrá en la respuesta', oninput: pon('nombre') })) : null,
        rot('A qué sociedad', elegir('nif_soc', o && o.ok ? o.sociedades.map((s) => [s.nif, s.nombre]) : [], prueba('nif_soc')))),
      el('div', { class: 'campos' }, rot('Para ti son', elegir('libro', [['recibidas', 'Compras'], ['emitidas', 'Ventas']], prueba('libro')), '120px'),
        rot('Cómo ha llegado', elegir('por', [['correo', 'Correo'], ['carta', 'Carta'], ['llamada', 'Llamada']]), '120px'), rot('Cuándo', campo({ value: n.llegada, oninput: pon('llegada') }), '120px'),
        rot('Su correo, para contestar', campo({ type: 'email', value: n.correo, placeholder: 'Si lo tienes', oninput: pon('correo') }), '220px'))),
    el('section', { class: 'tarjeta pila' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Qué importes dicen ellos' }),
      el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Cómo dan los importes' }, ...[['trimestres', 'Por trimestres'], ['total', 'Solo el total'], ['nada', 'No los dicen']].map(([k, t]) =>
        el('button', { class: 'seg', 'aria-pressed': n.modo === k ? 'true' : 'false', onclick: () => { n.modo = k; pintar(); probar347(); } }, t)))),
      n.modo === 'nada' ? null : el('div', { style: 'color: var(--texto-2)', text: 'Con IVA, tal como vienen en su carta.' }), importes,
      el('label', { class: 'casilla-texto' }, el('input', { type: 'checkbox', checked: n.retencion, onchange: (ev) => { n.retencion = ev.target.checked; probar347(); } }), n.libro === 'recibidas' ? 'Sus facturas llevan retención' : 'Tus facturas llevan retención'),
      el('div', { class: 'nota', text: (n.libro === 'recibidas' && /^[\dXYZ]\d{7}[A-Z]$/.test(n.nif) ? 'Su NIF es de una persona: si es un profesional o te alquila un local, lo normal es que la lleven. ' : '')
        + 'Con retención no van en el 347: se declaran en el 190 o en el 180. El SII no lo dice, así que tienes que marcarlo tú.' })));
  resultado347(caja);
  return [cabecera347(n.cambia ? 'Cambiar la petición' : 'Anotar una petición', 'Escribe lo que te dicen y ves al momento si coincide con lo que tienes en el SII'),
    el('div', { class: 'dos-347' }, izquierda, el('section', { class: 'tarjeta' }, caja))];
}

// los clientes y proveedores que casan con lo escrito, debajo de la casilla; si no hay facturas suyas, se puede anotar su NIF
async function buscar347(t) {
  const n = estado.r347.nueva;
  Object.assign(n, { busca: t, nif: '', nombre: '' }); probar347();
  const caja = $('#r347-lista');
  if (t.trim().length < 2) { caja.hidden = true; return; }
  const r = await api().buscar347(n.anio, t);
  if (estado.r347.nueva !== n || n.busca !== t || !r.ok) return;
  const pon = (x) => { Object.assign(n, { suelto: false }, x); n.busca = quien347(n); pintar(); probar347(); };
  const nif = t.trim().toUpperCase().replace(/[\s.-]/g, '');
  const filas = r.filas.map((x) => el('button', { class: 'sugerencia', onclick: () => pon({ nif: x.nif, nombre: x.nombre, nif_soc: x.nif_soc, libro: x.libro, retencion: x.retencion }) },
    el('span', { class: 'corta', text: x.nombre }), el('span', { class: 'm', text: eur(x.total) }), el('span', { class: 'nota corta', text: x.son + ' de ' + x.sociedad + ' · ' + x.nif })));
  if (!filas.length) filas.push(/^[A-Z0-9]{9,14}$/.test(nif) && /\d/.test(nif) ? el('button', { class: 'sugerencia', onclick: () => pon({ nif, nombre: nif, suelto: true }) }, 'Anotar el NIF ' + nif + ', aunque no tiene facturas en ' + n.anio)
    : el('div', { class: 'nota', style: 'padding: 8px 12px', text: 'Nadie con ese nombre en ' + n.anio + '. Si no tienes facturas suyas, escribe su NIF.' }));
  caja.replaceChildren(...filas); caja.hidden = false;
}

function tabla347(d, titulos = ['Trimestre', 'Según el SII', 'Según ellos', 'Diferencia']) {
  const falta = (v) => v !== null && Math.abs(v) > 0.05, fila = (nombre, x, clase) => el('tr', { class: clase }, el('td', { text: nombre }), el('td', { class: 'num', text: eur(x.nuestro) }), el('td', { class: 'num', text: eur(x.suyo) }),
    el('td', { class: 'num' + (falta(x.dif) ? ' texto-mal' : ''), text: eur(x.dif) }));
  return el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos' }, el('thead', {}, el('tr', {}, ...titulos.map((h, i) => el('th', { text: h, style: i ? 'text-align: right' : null })))),
    el('tbody', {}, ...d.trimestres.map((x) => fila(x.nombre, x)), fila('Año', d.total, 'fila-total'))));
}

function resultado347(caja = $('#r347-resultado')) {
  const n = estado.r347.nueva;
  if (!caja || !n) return;
  const d = n.prueba, guardar = el('button', { class: 'btn', disabled: !n.nif, onclick: guardar347 }, n.cambia ? 'Guardar los cambios' : 'Guardar y preparar la respuesta'), cancelar = el('button', { class: 'btn2', onclick: n.cambia ? () => ficha347(n.clave) : volver347 }, 'Cancelar');
  if (!d || !d.ok) {
    caja.replaceChildren(el('h2', { text: 'Comparado con el SII' }), el('div', { style: 'color: var(--texto-2)', text: d && !d.ok ? d.mensaje : 'Elige quién pregunta y verás aquí lo que tienes de ' + n.anio + ', con IVA y por trimestres.' }), el('div', { class: 'botones' }, guardar, cancelar));
    return;
  }
  const [t, c] = RESULTADO_347[d.resultado], consejo = { igual: 'No hay nada que mirar: la respuesta sale ya escrita, confirmando los importes.', reparto: 'El año coincide y cambia el reparto por trimestres: suele ser una factura registrada en el trimestre siguiente.',
    distinta: 'Al guardar, busca qué facturas explican la diferencia y las pone en la respuesta.', sin: 'La respuesta les da estos importes.', retencion: 'La respuesta explica por qué no va en el 347.', mal: d.mal }[d.resultado];
  caja.replaceChildren(el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Comparado con el SII' }), el('span', { class: 'estado', role: 'status' }, punto(c), t)), tabla347(d), el('div', { style: 'color: var(--texto-2)', text: consejo }), el('div', { class: 'botones' }, guardar, cancelar));
}

async function guardar347() {
  const n = estado.r347.nueva, d = { anio: n.anio, nif: n.nif, nombre: n.nombre, nif_soc: n.nif_soc, libro: n.libro, por: n.por, llegada: n.llegada, correo: n.correo, retencion: n.retencion, suyos: suyos347(n) };
  const r = await api().guardar347(d);
  if (!r.ok) { cs.aviso(r.mensaje); return; }
  if (n.cambia && n.clave !== r.clave) await api().borrar347(n.clave);  // ahora es de otra sociedad o de otro libro
  estado.r347.nueva = null;
  ficha347(r.clave);
}

// ---- la ficha: qué pasa, a la izquierda; la respuesta, a la derecha
async function ficha347(clave) {
  const R = estado.r347;
  R.que = 'ficha'; R.ficha = R.nueva = null; R.todas = false; R.firma = null; R.borrar = false; pintar();
  const f = await api().ficha347(clave);
  if (R.que !== 'ficha' || estado.vista !== 'cartas') return;
  if (!f.ok) { cs.aviso(f.mensaje); volver347(); return; }
  R.ficha = f; R.adjuntar = !['igual', 'retencion'].includes(f.resultado);
  pintar();
}
async function cambiar347(cambios, repinta) {
  const f = estado.r347.ficha;
  if (!f.puede) return true;
  const r = await api().cambiar347([f.peticion.clave], cambios);
  if (!r.ok) { cs.aviso(r.mensaje); return false; }
  Object.assign(f.peticion, cambios);
  if (repinta) pintar();
  return true;
}

function vistaFicha347() {
  const R = estado.r347, f = R.ficha, p = f.peticion, compras = p.libro === 'recibidas';
  const estados = f.puede ? el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Estado de la petición' }, ...ESTADOS_347.map(([k, t]) =>
    el('button', { class: 'seg', 'aria-pressed': p.estado === k ? 'true' : 'false', onclick: () => cambiar347({ estado: k }, true) }, t)))
    : el('span', { class: 'estado' }, punto(p.estado === 'contestada' ? 'p-ok' : 'p-aviso'), ESTADOS_347.find(([k]) => k === p.estado)[1]);
  const [t, c] = RESULTADO_347[f.resultado], malos = f.trimestres.map((x, i) => (x.dif !== null && Math.abs(x.dif) > 0.05 ? i : -1)).filter((i) => i >= 0);
  const del = f.facturas.filter((x) => x.q >= 0 && x.q <= 3), ver = R.todas || !malos.length ? f.facturas : f.facturas.filter((x) => x.senalada || malos.includes(x.q));
  const izquierda = el('div', { class: 'pila', style: 'gap: 24px' },
    el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: 'Por trimestre' }), el('span', { class: 'estado' }, punto(c), t)), tabla347(f),
      f.poco && f.resultado !== 'retencion' ? el('div', { class: 'nota', text: 'En el año no pasa de 3.005,06 €: ni ellos tendrían que declararlo.' }) : null),
    f.explicacion.length ? el('section', { class: 'tarjeta pila-8' }, el('h2', { text: 'Qué lo explica' }), ...f.explicacion.map((x) => el('div', { class: 'explica' }, punto(x.clase),
      el('div', {}, el('div', { style: 'font-weight: 500', text: x.titulo }), el('div', { style: 'color: var(--texto-2)', text: x.detalle }))))) : null,
    del.length || ver.length ? el('section', { class: 'pila-8' }, el('div', { class: 'cab-tarjeta' }, el('h2', { text: ver.length < f.facturas.length ? 'Facturas de los trimestres que no coinciden' : 'Facturas del año' }),
      ver.length < f.facturas.length ? el('button', { class: 'enlace', onclick: () => { R.todas = true; pintar(); } }, 'Ver las ' + ent(f.facturas.length)) : null),
      el('div', { class: 'desliza' }, el('table', { class: 'tabla tabla-datos' }, el('thead', {}, el('tr', {}, ...['Factura', 'Fecha', ...(compras ? ['Registrada'] : []), 'Trimestre', 'Total con IVA'].map((h) => el('th', { text: h, style: h === 'Total con IVA' ? 'text-align: right' : null })))),
        el('tbody', {}, ...ver.slice(0, 500).map((x) => el('tr', { class: x.senalada ? 'senalada' : null }, el('td', { class: 'm', text: x.num }), el('td', { class: 'm', text: x.fecha }), ...(compras ? [el('td', { class: 'm', text: x.registro })] : []),
          el('td', { text: x.trimestre }), el('td', { class: 'num', text: eur(x.total) })))))), ver.length > 500 ? el('div', { class: 'nota', text: 'Se ven las 500 primeras; el Excel las lleva todas.' }) : null)
      : el('div', { class: 'nota', text: 'No hay ninguna factura suya en ' + p.anio + '.' }),
    f.puede ? el('div', { class: 'botones' }, el('button', { class: 'enlace', onclick: () => nueva347(p) }, 'Cambiar la petición'),
      R.borrar ? el('span', { class: 'botones' }, el('span', { text: '¿Borrarla?' }), el('button', { class: 'enlace texto-mal', onclick: async () => { const r = await api().borrar347(p.clave); if (!r.ok) cs.aviso(r.mensaje); else volver347(); } }, 'Sí, borrarla'), el('button', { class: 'enlace', onclick: () => { R.borrar = false; pintar(); } }, 'No'))
        : el('button', { class: 'enlace', onclick: () => { R.borrar = true; pintar(); } }, 'Borrar la petición')) : null);
  const de = compras ? 'Proveedor de ' : 'Cliente de ', como = { correo: 'por correo', carta: 'por carta', llamada: 'por teléfono' }[p.por] || '';
  return [cabecera347(p.nombre, p.nif + ' · ' + de + p.sociedad + ' · Preguntó por ' + p.anio + ' el ' + p.llegada + (como ? ', ' + como : ''), estados),
    el('div', { class: 'dos-347' }, izquierda, el('section', { class: 'tarjeta pila', id: 'r347-respuesta' }, ...respuesta347()))];
}

function respuesta347() {
  const R = estado.r347, f = R.ficha, p = f.peticion, limpio = (t) => t.replace(/\r/g, '').trim();
  const renglones = f.texto.split('\n').reduce((n, l) => n + Math.max(1, Math.ceil(l.length / 48)), 1);  // que se lea entera
  const texto = el('textarea', { class: 'campo campo-largo', rows: String(Math.min(renglones, 44)), onchange: (ev) => { f.texto = ev.target.value; cambiar347({ texto: limpio(f.texto) === limpio(f.propuesto) ? null : f.texto }, true); }, oninput: (ev) => { f.texto = ev.target.value; } });
  texto.value = f.texto;
  const para = campo({ type: 'email', value: p.correo || '', placeholder: 'Su dirección de correo', onchange: (ev) => cambiar347({ correo: ev.target.value.trim() }), oninput: (ev) => { p.correo = ev.target.value.trim(); } });
  const correo = async (ev) => {
    ev.target.disabled = true;
    const r = await api().correo347(p.clave, p.correo || '', f.texto, !!R.adjuntar);
    ev.target.disabled = false;
    cs.aviso(!r.ok ? r.mensaje : r.como === 'outlook' ? 'Abierto en Outlook: revísalo y pulsa Enviar. Después, márcala aquí como contestada' : r.como ? 'Abierto en tu correo.' + (r.adjunto ? ' Adjunta tú el Excel: te he abierto su carpeta' : '') : 'No he podido abrir tu correo: copia el texto o guárdalo en PDF');
  };
  const pdf = async () => { const r = await api().pdf347(p.clave, f.texto); cs.aviso(r.ok ? 'Carta guardada en «3. Informes» y abierta' : r.mensaje); };
  const copiar = () => { texto.select(); document.execCommand('copy'); cs.aviso('Texto copiado'); };
  const firma = R.firma === null ? el('button', { class: 'enlace', onclick: () => { R.firma = f.firma; pintar(); } }, 'Cambiar la firma')
    : el('div', { class: 'pila-8', style: 'width: 100%' }, el('span', { class: 'etiqueta', text: 'Firma de todas las respuestas («{sociedad}» pone el nombre de cada una)' }),
      el('textarea', { class: 'campo', style: 'height: 64px; padding: 8px 12px; width: 100%', 'aria-label': 'Firma', oninput: (ev) => { R.firma = ev.target.value; } }, f.firma),
      el('div', { class: 'botones' }, el('button', { class: 'btn2', onclick: async () => { const r = await api().firma347(R.firma); if (!r.ok) { cs.aviso(r.mensaje); return; } if (limpio(f.texto) !== limpio(f.propuesto)) cs.aviso('Firma guardada. Esta respuesta la has retocado, así que no cambia'); ficha347(p.clave); } }, 'Guardar la firma'),
        el('button', { class: 'btn2', onclick: () => { R.firma = null; pintar(); } }, 'Cancelar')));
  return [el('h2', { text: 'Respuesta preparada' }), el('label', { class: 'campo-r' }, el('span', { class: 'etiqueta', text: 'Para' }), para), el('label', { class: 'campo-r' }, el('span', { class: 'etiqueta', text: 'Texto' }), texto),
    limpio(f.texto) !== limpio(f.propuesto) ? el('button', { class: 'enlace', style: 'align-self: flex-start', onclick: () => { f.texto = f.propuesto; cambiar347({ texto: null }, true); } }, 'Volver al texto propuesto') : null,
    f.facturas.length ? el('label', { class: 'casilla-texto' }, el('input', { type: 'checkbox', checked: R.adjuntar, onchange: (ev) => { R.adjuntar = ev.target.checked; } }), 'Adjuntar un Excel con las facturas del año') : null,
    el('div', { class: 'botones' }, el('button', { class: 'btn', onclick: correo }, 'Abrir en mi correo'), el('button', { class: 'btn2', onclick: pdf }, 'Guardar en PDF')),
    el('div', { class: 'botones' }, el('button', { class: 'enlace', onclick: copiar }, 'Copiar el texto'), f.puede ? firma : null),
    el('div', { class: 'nota', text: 'Control SII no envía nada: el correo se abre en tu programa y lo envías tú.' })];
}

// ------------------------------------------------------------------ sociedades
async function cargarSociedades() {
  estado.socs = null; if (estado.vista === 'sociedades') pintar();
  estado.socs = await api().sociedades();
  if (estado.vista === 'sociedades') pintar();
}

function vistaSociedades() {
  const s = estado.socs;
  if (!s) return cargando('Buscando los certificados instalados en Windows…');
  if (!s.ok) return el('div', { class: 'tarjeta', text: s.mensaje });
  const partes = [];
  if (s.consulta) partes.push(el('div', { class: 'nota', text: 'Los certificados son los del ordenador que descarga (' + s.quien + '), que es también el que cambia las sociedades.' }));
  if (s.error) partes.push(el('div', { class: 'tarjeta' }, punto('p-mal'), s.error));
  partes.push(el('div', { class: 'desliza' }, el('table', { class: 'tabla' },
    el('thead', {}, el('tr', {}, ...['Sociedad', 'NIF', 'Certificado', 'Última descarga', 'Cerrado hasta'].map((h) => el('th', { text: h })))),
    el('tbody', {}, ...s.filas.map((f) => el('tr', {}, el('td', { text: f.nombre }), el('td', { class: 'm', text: f.nif }),
      el('td', {}, el('span', { class: 'estado' }, punto(f.cert.clase), f.cert.texto)),
      el('td', {}, el('span', { class: 'estado' }, punto(f.sii.clase), f.sii.texto)),
      el('td', { class: 'm', style: 'color: var(--texto-2)', text: f.rec === f.emi ? f.rec : 'rec. ' + (f.rec || '–') + ' · emi. ' + (f.emi || '–') })))))));
  if (s.otros.length) {
    partes.push(el('h2', { text: 'Otros certificados de sociedades en este ordenador' }));
    partes.push(el('div', { class: 'nota', text: 'Están instalados pero no son de ninguna sociedad configurada.' }));
    partes.push(el('table', { class: 'tabla' }, el('thead', {}, el('tr', {}, ...['Sociedad', 'NIF', 'Vale hasta'].map((h) => el('th', { text: h })))),
      el('tbody', {}, ...s.otros.map((o) => el('tr', {}, el('td', { text: o.nombre }), el('td', { class: 'm', text: o.nif }), el('td', { class: 'm', text: o.hasta }))))));
  }
  partes.push(el('div', { class: 'botones' }, el('button', { class: 'btn2', onclick: cargarSociedades }, 'Volver a mirar'),
    s.consulta ? null : el('button', { class: 'btn2', onclick: () => configurar('sociedades') }, 'Añadir o quitar sociedades')));
  return el('div', { class: 'pila' }, ...partes);
}

// ------------------------------------------------------------------ configuración
// Ya configurado, se ve cómo está y cada apartado se cambia por separado: se guarda solo ese. La primera vez, y al pasar de consultar a
// descargar, se hace paso a paso (k.asistente) y nada se guarda hasta el último
const PASOS = ['Carpeta', 'Desde cuándo', 'Sociedades', 'Descarga automática', 'Revisar y guardar'];
const AVISO_AL_TERMINAR = [['siempre', 'Siempre, con el resumen'], ['incidencias', 'Solo si hay algo que revisar'], ['nunca', 'Nunca']];

function confNueva(c) {
  return { ...c, actual: c, asistente: !c.configurado, que: null, error: '', guardado: null, confirma: '', paso: 1, visto: 1,
    datos: { carpeta: c.carpeta, desde: c.desde, programacion: { ...c.programacion }, aviso: c.aviso }, info: null, cand: null, cargandoCand: false, nuevo: { nif: '', nombre: '', pendiente: null },
    guardando: false, hecho: null, avisoOtro: false, equipo: { carpeta: c.modo === 'consulta' ? c.carpeta : '', info: null, comprobando: false, uniendo: false } };
}
// que: el apartado que se abre directamente
async function prepararConfig(que) {
  const k = estado.conf;
  if (k && k.asistente && !k.hecho && !que) { if (estado.vista === 'configurar') pintar(); return; }  // a medias la primera vez: sigue donde estaba
  if (estado.confCargando) return;  // ya se está preparando (dos clics seguidos)
  estado.confCargando = true;
  if (k && !k.hecho && !k.asistente) estado.conf = null;  // lo que se estuviera cambiando y no se guardó, fuera
  const c = await api().config_actual();
  estado.confCargando = false;
  estado.conf = confNueva(c);
  if (c.configurado) nombresConf();
  if (que && c.configurado) abrirApartado(que); else if (estado.vista === 'configurar') pintar();
}
// los nombres y los certificados, para el resumen: tardan un poco y se ponen cuando llegan
async function nombresConf() {
  if (!estado.socs) estado.socs = await api().sociedades();
  if (estado.vista === 'configurar' && estado.conf && !estado.conf.que && !estado.conf.asistente) pintar();
}
const enfocaConf = (cual) => { const b = $(cual); if (b) b.focus({ preventScroll: true }); };

async function cargarCandidatos() {
  const k = estado.conf;
  k.cargandoCand = true; pintar();
  const r = await api().candidatos(k.datos.carpeta);
  k.cargandoCand = false;
  const previas = new Map((k.cand || []).map((x) => [x.nif, x]));
  k.cand = r.sociedades.map((x) => (previas.has(x.nif) ? Object.assign(x, { marcada: previas.get(x.nif).marcada }) : x));
  for (const x of previas.values()) if (x.origen === 'añadida' && !k.cand.some((y) => y.nif === x.nif)) k.cand.push(x);
  k.errorCert = r.error;
  if (estado.vista === 'configurar') pintar();
}

const DESDE_MAL = 'Escribe un año desde 2017 (por ejemplo 2019) o año/mes (2021/05)';
const desdeVale = (t) => { const m = /^(\d{4})(?:[/-](\d{1,2}))?$/.exec(String(t).trim()); return !!m && +m[1] >= 2017 && +m[1] <= 2100 && (!m[2] || (+m[2] >= 1 && +m[2] <= 12)); };
async function irPaso(n) {
  const k = estado.conf;
  if (n > k.paso) {  // al avanzar se comprueba el paso actual
    if (k.paso === 1) {
      const r = await api().revisar_carpeta(k.datos.carpeta);
      if (!r.ok) { cs.aviso(r.mensaje); return; }
      if (r.carpeta !== k.datos.carpeta || (k.info && k.info.carpeta !== r.carpeta)) k.cand = null;
      k.datos.carpeta = r.carpeta; k.info = r;
      // si la carpeta ya la llena otro ordenador, se avisa antes de seguir (y un segundo «Siguiente» sigue)
      if (r.otro && !k.avisoOtro) { k.avisoOtro = true; pintar(); cs.aviso('Esta carpeta ya la llena ' + r.otro + ': lee el aviso'); return; }
    }
    if (k.paso === 2 && !desdeVale(k.datos.desde)) { cs.aviso(DESDE_MAL); return; }
    if (k.paso === 3 && !k.cand) { cs.aviso('Espera a que termine de buscar los certificados'); return; }
  }
  k.paso = n; k.visto = Math.max(k.visto, n);
  if (n === 3 && !k.cand) cargarCandidatos();
  pintar(); enfocaConf('#conf-paso');
}

async function anadirNif(forzar) {
  const k = estado.conf, nv = k.nuevo;
  if (forzar && nv.pendiente) {
    k.cand.push(Object.assign(nv.pendiente, { nombre: nv.nombre.trim() || nv.pendiente.nif }));
    k.nuevo = { nif: '', nombre: '', pendiente: null }; pintar(); return;
  }
  const r = await api().buscar_nif(nv.nif);
  if (!r.ok) { cs.aviso(r.mensaje); return; }
  if (k.cand.some((x) => x.nif === r.nif)) { const x = k.cand.find((y) => y.nif === r.nif); x.marcada = true; cs.aviso('Esa sociedad ya está en la lista: la he marcado'); k.nuevo = { nif: '', nombre: '', pendiente: null }; pintar(); return; }
  if (r.cert.estado === 'sin') { nv.pendiente = r; pintar(); return; }
  k.cand.push(r); k.nuevo = { nif: '', nombre: '', pendiente: null };
  cs.aviso(r.nombre + ': certificado encontrado');
  pintar();
}
const marcadasConf = (k) => (k.cand || []).filter((x) => x.marcada).map((x) => ({ nif: x.nif, nombre: x.nombre, carpeta: x.carpeta }));

// la primera vez se guarda todo de una vez
async function guardarConfig() {
  const k = estado.conf;
  if (!k.cand) { cs.aviso('Falta revisar las sociedades (paso 3)'); return; }  // nunca se guarda una lista sin cargar
  k.guardando = true; pintar();
  const r = await guardaConf({ ...k.datos, sociedades: marcadasConf(k) });
  k.guardando = false;
  if (!r.ok) { cs.aviso(r.mensaje); pintar(); return; }
  k.hecho = r;
  pintar();
}
async function guardaConf(cambios) {
  const r = await api().guardar_configuracion(cambios).catch(() => ({ ok: false, mensaje: 'Algo ha fallado y no se ha guardado. Cuéntamelo con «Enviar un problema»' }));
  if (r.ok) { olvidarTodo(); cargarInicio(); }
  return r;
}

// ---- cambiar un solo apartado
const CAMBIAR = {
  equipo: ['Cambiar qué hace este ordenador', (k) => (k.modo === 'consulta' ? 'consulta lo que descarga tu equipo' : 'descarga de Hacienda')], carpeta: ['Cambiar la carpeta', (k) => k.actual.carpeta],
  desde: ['Cambiar desde cuándo se descarga', (k) => k.actual.desde], sociedades: ['Añadir o quitar sociedades', () => (estado.socs && estado.socs.ok ? varios(estado.socs.filas.length, 'sociedad', 'sociedades') : '')],
  automatica: ['Cambiar la descarga automática', (k) => mayuscula(k.actual.programa)] };
function abrirApartado(que) {
  const k = estado.conf = confNueva(estado.conf.actual);
  k.que = que;
  if (que === 'sociedades') cargarCandidatos().then(() => enfocaConf('#contenido h1')); else pintar();
  $('#contenido').scrollTop = 0; enfocaConf('#contenido h1');
}
function cerrarApartado() {
  const que = estado.conf.que;
  estado.conf = confNueva(estado.conf.actual); pintar(); enfocaConf('[data-conf="' + que + '"]');
}
async function guardarApartado(cambios, dicho, descargar) {
  const k = estado.conf, que = k.que;
  k.guardando = true; k.error = ''; pintar();
  const r = await guardaConf(cambios);
  if (estado.conf !== k) return;
  k.guardando = false;
  if (!r.ok) { k.error = r.mensaje; pintar(); enfocaConf('#conf-guardar'); return; }
  estado.conf = confNueva(await api().config_actual());
  estado.conf.guardado = { dicho, avisos: r.avisos, descargar };
  nombresConf();
  if (estado.vista === 'configurar') { pintar(); $('#contenido').scrollTop = 0; enfocaConf('[data-conf="' + que + '"]'); }
}
// la carpeta: antes de guardarla se dice qué va a pasar. Si trae descargas de otras sociedades, se elige cuáles y se guarda todo junto
async function guardarCarpeta() {
  const k = estado.conf, r = await api().revisar_carpeta(k.datos.carpeta);
  k.error = '';
  if (!r.ok) { k.error = r.mensaje; pintar(); enfocaConf('#conf-guardar'); return; }
  k.datos.carpeta = r.carpeta; k.info = r;
  if (r.carpeta === k.actual.carpeta) { k.error = 'Es la carpeta de ahora: no hay nada que cambiar.'; pintar(); enfocaConf('#conf-guardar'); return; }
  const tengo = new Set(((estado.socs || {}).filas || []).map((x) => x.nif)), distintas = r.existia && (r.sociedades.length !== tengo.size || r.sociedades.some((x) => !tengo.has(x.nif)));
  if (k.confirma !== r.carpeta) {
    k.confirma = r.carpeta;
    k.aviso = r.otro ? 'Esta carpeta ya la llena ' + r.otro + '. Si este ordenador también descarga en ella, os pisaréis los ficheros. Para solo consultarla, cambia «Este ordenador».'
      : distintas ? 'Esta carpeta ya tiene descargas de ' + varios(r.sociedades.length, 'sociedad', 'sociedades') + ', que no son las que tienes. Ahora eliges cuáles se descargan y se guarda todo junto.'
        : r.existia ? 'Esta carpeta ya tiene las descargas de tus sociedades: se usa tal cual y solo se bajará lo que falte.'
          : 'Esta carpeta está vacía, así que la próxima descarga lo bajará todo desde ' + k.actual.desde + '. Lo que hay en la de ahora no se borra ni se mueve.';
    pintar(); enfocaConf('#conf-guardar'); return;
  }
  if (distintas) { k.que = 'sociedades'; k.conCarpeta = true; k.confirma = ''; cargarCandidatos(); enfocaConf('#contenido h1'); return; }
  guardarApartado({ carpeta: r.carpeta }, 'la carpeta', true);
}
// lo que cambia en la lista de sociedades, dicho antes de guardar
function cambiosSociedades(k) {
  const tengo = new Map(((estado.socs || {}).filas || []).map((x) => [x.nif, x.nombre])), van = marcadasConf(k), nifs = new Set(van.map((x) => x.nif));
  return { nuevas: van.filter((x) => !tengo.has(x.nif)).map((x) => x.nombre), quitadas: [...tengo].filter(([n]) => !nifs.has(n)).map(([, n]) => n) };
}

function vistaApartado(k) {
  const que = k.que, [titulo, ahora] = CAMBIAR[que], cab = (accion) => cabeceraVolver('configurar', cerrarApartado, titulo, ahora(k) ? 'Ahora: ' + ahora(k) : '', accion);
  if (que === 'equipo') return [cab(), vistaEquipoConf(k)];
  const hacer = {
    carpeta: [guardarCarpeta, k.confirma ? (k.aviso.includes('eliges') ? 'Siguiente: las sociedades' : 'Usar esta carpeta') : 'Comprobar la carpeta'],
    desde: [() => { if (!desdeVale(k.datos.desde)) { k.error = DESDE_MAL; pintar(); enfocaConf('#conf-guardar'); return; } guardarApartado({ desde: k.datos.desde }, 'desde cuándo se descarga', true); }],
    sociedades: [() => guardarApartado({ sociedades: marcadasConf(k), ...(k.conCarpeta ? { carpeta: k.datos.carpeta } : {}) }, k.conCarpeta ? 'la carpeta y sus sociedades' : 'las sociedades', true)],
    automatica: [() => guardarApartado({ programacion: k.datos.programacion, aviso: k.datos.aviso }, 'la descarga automática')],
  }[que];
  let quieto = k.guardando, texto = hacer[1] || 'Guardar', cambios = null;
  if (que === 'sociedades') {
    const c = k.cand ? cambiosSociedades(k) : null, frase = (xs, uno, mas) => (xs.length ? (xs.length === 1 ? uno : mas) + ' ' + lista349(xs) : '');
    quieto = quieto || !c || (!c.nuevas.length && !c.quitadas.length && !k.conCarpeta);
    if (c && !quieto) cambios = [frase(c.nuevas, 'Se añade', 'Se añaden'), c.quitadas.length ? frase(c.quitadas, 'Se quita', 'Se quitan') + ': deja de descargarse, y lo que ya tenías sigue en su carpeta' : ''].filter(Boolean).join('. ') + '.';
    if (c && c.quitadas.length) texto = c.quitadas.length === 1 ? 'Quitarla y guardar' : 'Quitarlas y guardar';
  }
  return [cab(), el('div', { class: 'pila' }, el('div', { class: 'tarjeta pila' }, vistaPaso[{ carpeta: 0, desde: 1, sociedades: 2, automatica: 3 }[que]](k)),
    que === 'carpeta' && k.confirma ? el('div', { class: 'explica' }, punto('p-aviso'), el('div', { class: 'explica-texto', style: 'max-width: 820px', text: k.aviso })) : null,
    cambios ? el('div', { class: 'explica' }, punto('p-curso'), el('div', { class: 'explica-texto', style: 'max-width: 820px', text: cambios })) : null,
    k.error ? el('div', { class: 'explica', role: 'alert' }, punto('p-mal'), el('div', { class: 'explica-texto', text: k.error })) : null,
    el('div', { class: 'botones' }, el('button', { class: 'btn', id: 'conf-guardar', disabled: quieto, onclick: hacer[0] }, k.guardando ? 'Guardando…' : texto), el('button', { class: 'btn2', disabled: k.guardando, onclick: cerrarApartado }, 'Cancelar'),
      el('span', { style: 'color: var(--texto-2)', text: k.conCarpeta ? 'Se guardan la carpeta y sus sociedades. Lo demás se queda como está.' : 'Solo cambia este apartado. Lo demás se queda como está.' })))];
}

// si este ordenador descarga o consulta. Para pasar a descargar hacen falta los certificados y la carpeta: se hace paso a paso
const HACE_CONF = [['descarga', 'Descarga de Hacienda', 'Tiene los certificados de las sociedades. Descarga los libros, los compara y prepara los impuestos.'],
  ['consulta', 'Consulta lo que descarga mi equipo', 'Otro ordenador del departamento descarga en una carpeta compartida (SharePoint, Teams o una unidad de red) y este la consulta. No necesita certificados.']];
const elegirHace = (k, alElegir) => el('div', { class: 'elecciones', role: 'radiogroup', 'aria-label': 'Qué hace este ordenador' }, ...HACE_CONF.map(([v, t, que]) => el('label', { class: 'eleccion alta' },
  el('input', { type: 'radio', name: 'hace', checked: k.modo === v, onchange: () => { k.modo = v; alElegir(); } }), el('span', {}, el('span', { text: t }), el('span', { class: 'nota', text: que })))));
function vistaEquipoConf(k) {
  const era = k.actual.modo, elegir = el('div', { class: 'tarjeta pila' }, elegirHace(k, () => { pintar(); enfocaConf('[name="hace"]:checked'); }));
  const sigue = k.modo === era ? (era === 'consulta' ? vistaUnirse(k) : el('div', { style: 'color: var(--texto-2)', text: 'Es lo que hace ahora. Elige la otra opción para cambiarlo.' })) : k.modo === 'consulta' ? vistaUnirse(k)
    : el('div', { class: 'tarjeta pila' }, el('div', { text: 'Para descargar hacen falta los certificados de las sociedades en este ordenador. Se configura paso a paso, y nada cambia hasta el último.' }),
      el('div', {}, el('button', { class: 'btn', onclick: () => { Object.assign(k, { asistente: true, que: null, modo: 'descarga', paso: 1, visto: 1 }); pintar(); enfocaConf('#contenido h1'); } }, 'Configurarlo para descargar')));
  return el('div', { class: 'pila' }, elegir, sigue);
}

// ---- cómo está configurado
function vistaResumenConf(k) {
  const c = k.actual, d = estado.datos || {}, s = estado.socs, consultaAqui = c.modo === 'consulta', filas = s && s.ok ? s.filas : null, malos = consultaAqui || !filas ? [] : filas.filter((x) => x.cert.clase !== 'p-ok');
  const parado = !d.descargando ? '' : d.descargando.ventana ? 'Hay una descarga en marcha. Cuando termine podrás cambiarlo.' : d.descargando.propia ? 'La descarga automática está en marcha. Cuando termine podrás cambiarlo.' : 'Está descargando ' + d.descargando.quien + '. Cuando termine podrás cambiarlo.';
  const fila = (que, titulo, valor, notas, boton, mas) => el('div', { class: 'fila-conf' }, el('div', { class: 'fila-conf-que', text: titulo }), el('div', { class: 'fila-conf-valor' }, el('div', {}, valor), ...notas.filter(Boolean).map((n) => el('div', { class: 'nota' }, n)), mas || null),
    boton ? el('button', { class: 'btn2', 'data-conf': que, disabled: !!parado || (!!d.aviso && que !== 'equipo'), 'aria-label': boton + ': ' + titulo.toLowerCase(), onclick: () => abrirApartado(que) }, boton) : el('span')); 
  const abrir = el('div', {}, el('button', { class: 'enlace', onclick: () => ir('carpeta', 'accion') }, 'Abrirla'));
  const aviso = { siempre: 'Te avisa siempre al terminar', incidencias: 'Te avisa solo si hay algo que revisar', nunca: 'No te avisa al terminar' }[c.aviso];
  const quien = (d.equipo || {}).quien, cuantas = filas ? varios(filas.length, 'sociedad', 'sociedades') : '…';
  const cert = malos.length ? el('div', { class: 'nota' }, punto(malos.some((x) => x.cert.clase === 'p-mal') ? 'p-mal' : 'p-aviso'), malos.length === 1 ? malos[0].nombre + ': ' + malos[0].cert.texto.toLowerCase() : malos.length + ' certificados por mirar') : null;
  const verCert = el('div', {}, el('button', { class: 'enlace', onclick: () => ir('sociedades', 'vista') }, 'Ver las sociedades y sus certificados'));
  const datos = consultaAqui ? [
    fila('equipo', 'Este ordenador', 'Consulta lo que descarga tu equipo', [quien ? 'Descarga ' + quien : null], 'Cambiar'), fila('carpeta', 'Carpeta del equipo', el('span', { class: 'ruta-conf', text: c.carpeta }), [d.ultima ? 'Última descarga: ' + d.ultima.fecha : null], null, abrir),
    fila('sociedades', 'Sociedades', cuantas, ['Las elige el ordenador que descarga'], null, verCert), fila('automatica', 'Descarga automática', mayuscula(d.programa || ''), ['La pone el ordenador que descarga']),
    fila('excel', 'Tus Excel', el('span', { class: 'ruta-conf', text: c.informes }), ['Aquí se guardan los informes que exportas'])]
    : [fila('equipo', 'Este ordenador', 'Descarga de Hacienda', ['Tiene los certificados. Tus compañeros pueden consultar la misma carpeta desde los suyos'], 'Cambiar'),
      fila('carpeta', 'Carpeta', el('span', { class: 'ruta-conf', text: c.carpeta }), ['Lo que se descarga, tus libros contables y los informes'], 'Cambiar', abrir),
      fila('desde', 'Desde cuándo', mayuscula(mesLargo(c.desde)), ['El primer mes que se descarga'], 'Cambiar'),
      fila('sociedades', 'Sociedades', cuantas, [filas && filas.length ? lista349(filas.length > 5 ? [...filas.slice(0, 4).map((x) => x.nombre), ent(filas.length - 4) + ' más'] : filas.map((x) => x.nombre)) : null], 'Añadir o quitar', el('div', { class: 'pila-8', style: 'gap: 4px' }, cert, verCert)),
      fila('automatica', 'Descarga automática', c.programacion.frecuencia === 'manual' ? 'Desactivada' : mayuscula(c.programa), c.programacion.frecuencia === 'manual' ? ['Se descarga cuando la lances tú'] : [(c.proxima ? 'La próxima, ' + c.proxima + '. ' : '') + aviso], 'Cambiar')];
  const g = k.guardado;
  return [cabecera('configurar'), el('div', { class: 'pila' },
    g ? el('section', { class: 'tarjeta pila-8', role: 'status' }, el('div', {}, punto('p-ok'), 'Guardado: ' + g.dicho + '.'), ...g.avisos.map((a) => el('div', { class: 'nota' }, punto(a.startsWith('No se ha') ? 'p-aviso' : 'p-ok'), a)),
      g.descargar ? el('div', { class: 'botones' }, el('button', { class: 'btn2', onclick: () => { ir('descargar', 'vista'); empezarDescarga(); } }, 'Descargar ahora')) : null) : null,
    d.aviso && !consultaAqui ? relevoConf(k, d.aviso) : null, parado ? el('div', { class: 'tarjeta' }, punto('p-curso'), parado) : null,
    el('div', { class: 'tarjeta filas-conf' }, ...datos), el('div', { style: 'color: var(--texto-2)', text: consultaAqui ? 'Lo demás lo decide el ordenador que descarga.' : 'Cada apartado se guarda por separado.' }))];
}
// otro ordenador ha pasado a descargar esta carpeta: o este consulta, o vuelve a descargar él
function relevoConf(k, texto) {
  const volver = () => { if (k.confirma !== 'relevo') { k.confirma = 'relevo'; pintar(); enfocaConf('#conf-relevo'); return; } guardarApartado({ relevo: true }, 'este ordenador vuelve a descargar la carpeta'); };
  return el('section', { class: 'tarjeta pila' }, el('div', {}, punto('p-aviso'), texto.split('. Si tiene que')[0] + '.'), k.confirma === 'relevo' ? el('div', { text: 'Si sigues, el otro ordenador dejará de descargar. Solo puede descargar uno cada vez.' }) : null,
    k.error ? el('div', { role: 'alert' }, punto('p-mal'), k.error) : null,
    el('div', { class: 'botones' }, el('button', { class: 'btn2', onclick: pasarAConsulta }, 'Pasar a solo consultar'), el('button', { class: 'btn2', id: 'conf-relevo', disabled: k.guardando, onclick: volver }, k.confirma === 'relevo' ? 'Sí, descargar desde este ordenador' : 'Volver a descargar desde este ordenador')));
}

function vistaConfig() {
  const k = estado.conf;
  if (!k) return [cabecera('configurar'), cargando('Leyendo la configuración…')];
  if (k.que) return vistaApartado(k);
  if (!k.asistente) return vistaResumenConf(k);
  const cab = el('div', { class: 'cabecera' }, el('div', {}, el('h1', { tabindex: '-1', text: 'Configurar Control SII' }), el('p', { class: 'sub', text: 'Unos dos minutos, paso a paso. Nada se guarda hasta el último' })),
    k.actual.configurado && !k.hecho ? el('button', { class: 'btn2', onclick: () => { estado.conf = confNueva(k.actual); pintar(); } }, 'Dejarlo como estaba') : null);
  return [cab, asistenteConf(k)];
}

function asistenteConf(k) {
  const terminado = (titulo, datos, notas, ...botones) => el('div', { class: 'tarjeta pila' }, el('h2', { text: titulo }),
    el('div', { class: 'resumen-conf' }, ...datos.map(([e, v]) => [el('span', { class: 'etiqueta', text: e }), el('span', { class: e === 'Desde' ? 'm' : '', text: v })]).flat()), ...notas, el('div', { class: 'botones' }, ...botones));
  const inicio = (clase) => el('button', { class: clase, onclick: () => { estado.conf = null; ir('inicio', 'vista'); } }, 'Ir al inicio');
  if (k.hecho && k.hecho.equipo) {
    const r = k.hecho.resumen;
    return terminado('Te has unido a tu equipo', [['Carpeta', r.carpeta], ['Sociedades', String(r.sociedades)], ['Descarga', r.quien], ['Tus Excel', r.informes]],
      [el('div', { class: 'nota', text: 'Este ordenador solo consulta: no descarga ni compara, y no tiene descarga automática.' })], inicio('btn'));
  }
  if (k.hecho) {
    const r = k.hecho.resumen;
    return terminado('Configuración guardada', [['Carpeta', r.carpeta], ['Desde', r.desde], ['Sociedades', String(r.sociedades)], ['Descarga automática', mayuscula(r.programa)]],
      k.hecho.avisos.map((a) => el('div', { class: 'nota' }, punto(a.startsWith('No se ha') ? 'p-aviso' : 'p-ok'), a)),
      r.sociedades ? el('button', { class: 'btn', onclick: () => { ir('descargar', 'vista'); empezarDescarga(); } }, 'Descargar ahora') : null, inicio(r.sociedades ? 'btn2' : 'btn'));
  }
  const modo = el('div', { class: 'tarjeta pila' }, el('h2', { text: 'Este ordenador' }), elegirHace(k, () => { pintar(); enfocaConf('[name="hace"]:checked'); }));
  if (k.modo === 'consulta') return el('div', { class: 'pila' }, modo, vistaUnirse(k));
  const pasos = el('ol', { class: 'pasos' }, ...PASOS.map((t, i) => el('li', {},
    el('button', { class: 'paso', 'aria-current': k.paso === i + 1 ? 'step' : 'false', disabled: i + 1 > k.visto, onclick: () => irPaso(i + 1) },
      el('span', { class: 'm num-paso', text: String(i + 1) }), t))));
  const nav = el('div', { class: 'botones' },
    k.paso > 1 ? el('button', { class: 'btn2', onclick: () => irPaso(k.paso - 1) }, 'Atrás') : null,
    k.paso < 5 ? el('button', { class: 'btn', onclick: () => irPaso(k.paso + 1) }, 'Siguiente')
      : el('button', { class: 'btn', disabled: k.guardando, onclick: guardarConfig }, k.guardando ? 'Guardando…' : 'Guardar la configuración'),
    el('span', { style: 'color: var(--texto-2)', text: 'Nada se guarda hasta el último paso.' }));
  return el('div', { class: 'pila' }, k.paso === 1 ? modo : null, pasos, el('div', { class: 'tarjeta pila', id: 'conf-paso', tabindex: '-1' }, vistaPaso[k.paso - 1](k)), nav);
}

function vistaUnirse(k) {
  const q = k.equipo;
  const comprobar = async () => {
    q.comprobando = true; q.info = null; pintar();
    const r = await api().revisar_equipo(q.carpeta);
    q.comprobando = false;
    if (!r.ok) { cs.aviso(r.mensaje); pintar(); return; }
    q.carpeta = r.carpeta; q.info = r; pintar();
  };
  const unirse = async () => {
    q.uniendo = true; pintar();
    const r = await api().unirse_equipo(q.carpeta);
    q.uniendo = false;
    if (!r.ok) { cs.aviso(r.mensaje); pintar(); return; }
    Object.assign(k, { hecho: { equipo: true, resumen: r.resumen }, asistente: true, que: null });
    olvidarTodo();
    cargarInicio();
    pintar();
  };
  const i = q.info;
  return el('div', { class: 'tarjeta pila' }, el('h2', { text: 'La carpeta de tu equipo' }),
    el('div', { style: 'color: var(--texto-2)', text: 'Elige la carpeta compartida que llena el ordenador que descarga: la que tiene dentro «1. Descargas AEAT». Si está en SharePoint o en Teams, sincronízala antes en este ordenador con OneDrive («Sincronizar», en la biblioteca).' }),
    el('div', { class: 'filtros' },
      campo({ value: q.carpeta, style: 'flex: 1 1 420px', 'aria-label': 'Carpeta del equipo', oninput: (ev) => { q.carpeta = ev.target.value; q.info = null; } }),
      el('button', { class: 'btn2', onclick: async () => { const c = await api().elegir_carpeta(q.carpeta); if (c) { q.carpeta = c; await comprobar(); } } }, 'Elegir…'),
      el('button', { class: 'btn2', disabled: q.comprobando || !q.carpeta, onclick: comprobar }, q.comprobando ? 'Comprobando…' : 'Comprobar')),
    i ? el('div', { class: 'resumen-conf' }, ...[['Carpeta', i.carpeta], ['Sociedades', String(i.sociedades)],
      ['Descarga', i.quien || 'aún no lo dice: actualiza Control SII en el ordenador que descarga'], ['Última descarga', i.ultima || 'ninguna todavía']]
      .map(([e, v]) => [el('span', { class: 'etiqueta', text: e }), el('span', { class: e === 'Última descarga' ? 'm' : '', text: v })]).flat()) : null,
    el('div', { class: 'botones' },
      el('button', { class: 'btn', disabled: !i || q.uniendo, onclick: unirse }, q.uniendo ? 'Uniéndome…' : 'Unirme al equipo'),
      el('span', { class: 'nota', text: 'Este ordenador dejará de descargar (y se quitará su descarga automática, si la tenía). Tus Excel se guardarán en Documentos\\Control SII.' })));
}

const vistaPaso = [
  (k) => el('div', { class: 'pila' }, el('h2', { text: 'Dónde guardar las descargas' }),
    el('div', { style: 'color: var(--texto-2)', text: 'En esta carpeta se guardan los libros que se descargan de Hacienda, los libros de tu contabilidad para comparar y los informes.' }),
    el('div', { class: 'filtros' },
      campo({ value: k.datos.carpeta, style: 'flex: 1 1 420px', 'aria-label': 'Carpeta', oninput: (ev) => { k.datos.carpeta = ev.target.value; k.info = null; if (k.confirma) { k.confirma = ''; $('#conf-guardar').textContent = 'Comprobar la carpeta'; } } }),
      el('button', { class: 'btn2', onclick: async () => { const c = await api().elegir_carpeta(k.datos.carpeta); if (c) { k.datos.carpeta = c; k.info = null; k.confirma = ''; if (k.que) guardarCarpeta(); else pintar(); } } }, 'Elegir…')),
    k.info && k.info.existia && !k.que ? el('div', { class: 'nota' }, punto('p-ok'), 'Esta carpeta ya tiene descargas del SII (' + k.info.sociedades.length + ' sociedades): se usa tal cual y solo se bajará lo que falte.') : null,
    k.info && k.info.otro && !k.que ? el('div', { class: 'nota' }, punto('p-aviso'), 'Esta carpeta ya la llena ' + k.info.otro + '. Si este ordenador también descarga en ella, os pisaréis los ficheros. Para solo consultarla, elige arriba «Consulta lo que descarga mi equipo».') : null,
    el('div', { class: 'nota', text: 'Dentro se crean «1. Descargas AEAT», «2. Libros contables» y «3. Informes».' })),
  (k) => el('div', { class: 'pila' }, el('h2', { text: 'Desde cuándo descargar' }),
    el('div', { style: 'color: var(--texto-2)', text: 'La primera vez se descarga todo desde la fecha que elijas; después, solo lo que falte. El SII empezó en julio de 2017: si no lo sabes, deja 2017/07 y los meses sin datos se saltan.' }),
    el('label', { class: 'rotulo' }, 'Primer mes', campo({ value: k.datos.desde, class: 'campo m', style: 'width: 140px', 'aria-label': 'Primer mes', oninput: (ev) => { k.datos.desde = ev.target.value; } }))),
  (k) => {
    if (!k.cand) return cargando('Buscando los certificados de sociedades instalados en este ordenador…');
    const filas = k.cand.map((x) => el('tr', {},
      el('td', {}, el('input', { type: 'checkbox', checked: x.marcada, 'aria-label': x.nombre, onchange: (ev) => { x.marcada = ev.target.checked; if (k.que) { pintar(); enfocaConf('[data-soc="' + x.nif + '"]'); } }, 'data-soc': x.nif })),
      el('td', { text: x.nombre }), el('td', { class: 'm', text: x.nif }),
      el('td', {}, el('span', { class: 'estado' }, punto(x.cert.clase), x.cert.texto)),
      el('td', { class: 'nota', text: { certificado: '', configurada: 'Ya estaba configurada', carpeta: 'Estaba en la carpeta', 'añadida': 'Añadida a mano' }[x.origen] || '' })));
    const nv = k.nuevo;
    const anadir = el('div', { class: 'filtros' },
      campo({ value: nv.nif, class: 'campo m', style: 'width: 160px', placeholder: 'NIF', 'aria-label': 'NIF a añadir', oninput: (ev) => { nv.nif = ev.target.value; nv.pendiente = null; }, onkeydown: (ev) => { if (ev.key === 'Enter') anadirNif(false); } }),
      el('button', { class: 'btn2', onclick: () => anadirNif(false) }, 'Añadir'),
      el('button', { class: 'btn2', disabled: k.cargandoCand, onclick: cargarCandidatos }, k.cargandoCand ? 'Buscando…' : 'Volver a buscar certificados'));
    const pendiente = nv.pendiente ? el('div', { class: 'tarjeta pila', style: 'background: var(--realce)' },
      el('div', {}, punto('p-mal'), 'No encuentro el certificado de ' + nv.pendiente.nif + ' en este ordenador. Sin certificado no se puede descargar; puedes añadirla y se descargará cuando lo instales.'),
      el('div', { class: 'filtros' }, campo({ value: nv.nombre, placeholder: 'Nombre de la sociedad', style: 'width: 320px', 'aria-label': 'Nombre de la sociedad', oninput: (ev) => { nv.nombre = ev.target.value; } }),
        el('button', { class: 'btn2', onclick: () => anadirNif(true) }, 'Añadirla igualmente'),
        el('button', { class: 'btn2', onclick: () => anadirNif(false) }, 'Volver a buscarlo'),
        el('button', { class: 'btn2', onclick: () => { k.nuevo = { nif: '', nombre: '', pendiente: null }; pintar(); } }, 'No añadirla'))) : null;
    return el('div', { class: 'pila' }, el('h2', { text: 'Sociedades y certificados' }),
      el('div', { style: 'color: var(--texto-2)', text: 'Marca las sociedades que quieres descargar. Salen las que tienen su certificado instalado en este ordenador y las que ya estaban configuradas.' }),
      k.errorCert ? el('div', { class: 'nota' }, punto('p-mal'), k.errorCert) : null,
      k.cand.length ? el('div', { class: 'desliza' }, el('table', { class: 'tabla' },
        el('thead', {}, el('tr', {}, el('th'), ...['Sociedad', 'NIF', 'Certificado', ''].map((h) => el('th', { text: h })))), el('tbody', {}, ...filas)))
        : el('div', { class: 'nota', text: 'No he encontrado ningún certificado de sociedad. Si usas un gestor de certificados, ábrelo y pulsa «Volver a buscar certificados». Para instalar uno: doble clic en el fichero .pfx o .p12.' }),
      el('div', { class: 'etiqueta', text: 'Si falta alguna, escribe su NIF' }), anadir, pendiente);
  },
  (k) => {
    const p = k.datos.programacion;
    const opciones = [['manual', 'Solo cuando la lance yo'], ['diaria', 'Cada día'], ['semanal', 'Cada semana'], ['mensual', 'Cada mes']];
    const radios = el('div', { class: 'elecciones', role: 'radiogroup', 'aria-label': 'Cada cuánto' }, ...opciones.map(([v, t]) =>
      el('label', { class: 'eleccion' }, el('input', { type: 'radio', name: 'frecuencia', checked: p.frecuencia === v, onchange: () => { p.frecuencia = v; if (v === 'mensual' && !(p.dia >= 1)) p.dia = 17; if (v === 'semanal' && !(p.dia >= 0 && p.dia <= 6)) p.dia = 0; pintar(); } }), t)));
    const extra = [];
    if (p.frecuencia === 'semanal') extra.push(el('label', { class: 'rotulo' }, 'Día', el('select', { class: 'campo', style: 'width: 160px', onchange: (ev) => { p.dia = Number(ev.target.value); } }, ...k.dias.map((d, i) => el('option', { value: i, text: d, selected: Number(p.dia) === i })))));
    if (p.frecuencia === 'mensual') extra.push(el('label', { class: 'rotulo' }, 'Día del mes', campo({ value: p.dia, class: 'campo m', style: 'width: 80px', type: 'number', min: 1, max: 28, oninput: (ev) => { p.dia = Number(ev.target.value); } })),
      el('span', { class: 'nota', text: 'A partir del día 16 la AEAT ya tiene cerrado el mes anterior.' }));
    if (p.frecuencia !== 'manual') {
      extra.push(el('label', { class: 'rotulo' }, 'Hora', campo({ value: p.hora, class: 'campo m', style: 'width: 90px', oninput: (ev) => { p.hora = ev.target.value; } })));
      extra.push(el('label', { class: 'rotulo' }, 'Avisarme al terminar', el('select', { class: 'campo', style: 'width: 260px', onchange: (ev) => { k.datos.aviso = ev.target.value; } },
        ...AVISO_AL_TERMINAR.map(([v, t]) => el('option', { value: v, text: t, selected: k.datos.aviso === v })))));
    }
    return el('div', { class: 'pila' }, el('h2', { text: 'Cuándo descargar automáticamente' }), radios,
      extra.length ? el('div', { class: 'filtros' }, ...extra) : null,
      el('div', { class: 'nota', text: p.frecuencia === 'manual' ? 'Lanzarás la descarga tú, desde «Descargar de Hacienda».' : 'Se programa en Windows. El ordenador tiene que estar encendido y con tu sesión iniciada; si está apagado a esa hora, se hace al encenderlo.' }));
  },
  (k) => {
    const marcadas = (k.cand || []).filter((x) => x.marcada);
    const p = k.datos.programacion;
    const prog = p.frecuencia === 'manual' ? 'Solo cuando la lances tú' : (p.frecuencia === 'diaria' ? 'Cada día' : p.frecuencia === 'semanal' ? 'Cada ' + (k.dias[p.dia] || '').toLowerCase() : 'El día ' + p.dia + ' de cada mes') + ' a las ' + p.hora;
    return el('div', { class: 'pila' }, el('h2', { text: 'Revisa y guarda' }),
      el('div', { class: 'resumen-conf' }, ...[['Carpeta', k.datos.carpeta], ['Desde', k.datos.desde],
        ['Sociedades', k.cand ? marcadas.length + (marcadas.length ? ': ' + marcadas.map((x) => x.nombre).join(', ') : '') : 'las que ya tenías'],
        ['Descarga automática', prog]].map(([e, v]) => [el('span', { class: 'etiqueta', text: e }), el('span', { class: e === 'Desde' ? 'm' : '', text: v })]).flat()),
      k.cand && !marcadas.length ? el('div', { class: 'nota' }, punto('p-aviso'), 'No hay ninguna sociedad marcada: podrás añadirlas más tarde.') : null);
  },
];

// ------------------------------------------------------------------ flujos con preguntas
cs.flujo = (m) => {
  const f = estado.flujo;
  if (!f || f.clave !== m.clave) return;
  f.html = m.html || f.html;
  f.nota = m.nota || '';
  if (m.tipo === 'pregunta') { f.spec = m.spec; f.ocupado = false; }
  else if (m.tipo === 'pagina') { f.spec = null; f.ocupado = true; }
  else if (m.tipo === 'fin') {
    f.spec = null; f.ocupado = false; f.fin = m.estado; cargarInicio();
    if (f.clave === 'comparar') estado.comp = null;
  }
  if (estado.vista === 'flujo') { pintar(); enfocar(); return; }
  // sigue por detrás mientras se mira otra pantalla: avisa cuando termina o cuando pregunta algo
  const nombre = '«' + TITULOS[f.clave][0] + '»';
  if (m.tipo === 'fin') cs.aviso(nombre + (m.estado === 'ok' ? ' ha terminado' : m.estado === 'cancelado' ? ' se ha cancelado' : ' ha terminado con un error'));
  else if (m.tipo === 'pregunta') cs.aviso(nombre + ' espera tu respuesta: está en su opción del menú');
  if (m.tipo !== 'pagina') pintarMenu();
};

function enfocar() {
  const c = $('#contenido');
  const foco = c.querySelector('[data-foco]') || c.querySelector('input, button.btn');
  if (foco) foco.focus();
}

async function responder(valor) {
  const f = estado.flujo;
  if (!f || f.ocupado) return;
  f.ocupado = true; f.spec = null; pintar();
  await api().responder(valor);
}

async function cancelar() {
  if (estado.flujo && !estado.flujo.fin) await api().cancelar();
}

function vistaFlujo() {
  const f = estado.flujo;
  const partes = [];
  if (f.html) partes.push(el('pre', { class: 'pagina' }, html(f.html)));
  if (f.nota) partes.push(el('div', { class: 'nota', text: f.nota }));
  if (f.fin) {
    partes.push(el('div', { class: 'nota', text: f.fin === 'cancelado' ? 'Cancelado. Lo que ya estuviera guardado se mantiene.' : f.fin === 'error' ? 'No se ha podido terminar: mira el mensaje de arriba.' : '' }));
    const botones = [];
    if (f.clave === 'comparar' && f.fin === 'ok') botones.push(el('button', { class: 'btn', 'data-foco': true, onclick: () => { estado.flujo = null; ir('comparar', 'vista'); } }, 'Ver el resultado'));
    botones.push(el('button', { class: botones.length ? 'btn2' : 'btn', 'data-foco': botones.length ? null : true, onclick: () => { estado.flujo = null; ir('inicio', 'vista'); } }, 'Volver al inicio'));
    if (f.clave === 'configurar' && f.fin === 'ok') botones.push(el('button', { class: 'btn2', onclick: () => { estado.flujo = null; ir('descargar', 'vista'); empezarDescarga(); } }, 'Descargar ahora'));
    partes.push(el('div', { class: 'botones' }, ...botones));
  } else if (f.spec) {
    partes.push(formulario(f.spec));
  } else {
    partes.push(el('div', { class: 'pila' }, el('div', { class: 'barra-fondo', style: 'max-width: 320px' }, el('div', { class: 'barra indeterminada' })),
      el('div', {}, el('button', { class: 'btn2', onclick: cancelar }, 'Cancelar'))));
  }
  return el('div', { class: 'pila' }, ...partes);
}

function formulario(s) {
  const caja = el('div', { class: 'tarjeta pregunta' });
  if (s.pregunta) caja.append(el('div', { class: 'pregunta-texto', text: s.pregunta }));
  const cancelarBtn = el('button', { class: 'btn2', onclick: cancelar }, 'Cancelar');
  if (s.tipo === 'texto' && s.largo) {  // un texto de varias líneas: Intro cambia de línea y Ctrl + Intro acepta
    const c = el('textarea', { class: 'campo campo-largo', rows: '8', 'data-foco': true, 'aria-label': s.pregunta,
      onkeydown: (ev) => { if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); responder(c.value); } } });
    c.value = s.defecto;
    caja.append(c, el('div', { class: 'botones' }, el('button', { class: 'btn', onclick: () => responder(c.value) }, 'Aceptar'), cancelarBtn,
      el('span', { class: 'nota' }, 'Intro cambia de línea; ', el('kbd', { text: 'Ctrl' }), ' + ', el('kbd', { text: 'Intro' }), ' acepta')));
  } else if (s.tipo === 'texto') {
    const c = el('input', { class: 'campo', value: s.defecto, 'data-foco': true, 'aria-label': s.pregunta,
      onkeydown: (ev) => { if (ev.key === 'Enter') responder(c.value); } });
    caja.append(c, el('div', { class: 'botones' }, el('button', { class: 'btn', onclick: () => responder(c.value) }, 'Aceptar'), cancelarBtn));
  } else if (s.tipo === 'si_no') {
    const si = el('button', { class: s.defecto ? 'btn' : 'btn2', 'data-foco': s.defecto || null, onclick: () => responder(true) }, 'Sí');
    const no = el('button', { class: s.defecto ? 'btn2' : 'btn', 'data-foco': s.defecto ? null : true, onclick: () => responder(false) }, 'No');
    caja.append(el('div', { class: 'botones' }, si, no, cancelarBtn));
  } else if (s.tipo === 'elegir') {
    const lista = el('div', { class: 'elecciones', role: 'radiogroup', 'aria-label': s.pregunta });
    s.opciones.forEach((o, i) => {
      if (s.grupos && Object.prototype.hasOwnProperty.call(s.grupos, String(i)) && s.grupos[String(i)]) lista.append(el('div', { class: 'subgrupo', text: s.grupos[String(i)] }));
      lista.append(el('label', { class: 'eleccion', ondblclick: () => responder(i) },
        el('input', { type: 'radio', name: 'eleccion', value: i, checked: i === s.defecto, 'data-foco': i === s.defecto || null }), o));
    });
    const elegida = () => Number((lista.querySelector('input:checked') || { value: s.defecto }).value);
    lista.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') responder(elegida()); });
    caja.append(lista, el('div', { class: 'botones' }, el('button', { class: 'btn', onclick: () => responder(elegida()) }, 'Elegir'), cancelarBtn));
  } else if (s.tipo === 'varios') {
    const marcas = s.filas.map((_, i) => el('input', { type: 'checkbox', checked: s.marcadas.includes(i), 'aria-label': s.filas[i].join(' ') }));
    const tabla = el('table', { class: 'tabla' },
      el('thead', {}, el('tr', {}, el('th'), ...s.columnas.map((c) => el('th', { text: c })))),
      el('tbody', {}, ...s.filas.map((f, i) => el('tr', {}, el('td', {}, marcas[i]), ...f.map((x) => el('td', { text: x }))))));
    const todas = (v) => marcas.forEach((m) => { m.checked = v; });
    caja.append(el('div', { class: 'varios' }, tabla), el('div', { class: 'botones' },
      el('button', { class: 'btn', 'data-foco': true, onclick: () => responder(marcas.map((m, i) => (m.checked ? i : -1)).filter((i) => i >= 0)) }, 'Aceptar'),
      el('button', { class: 'btn2', onclick: () => todas(true) }, 'Marcar todas'), el('button', { class: 'btn2', onclick: () => todas(false) }, 'Ninguna'), cancelarBtn));
  } else {  // pausa
    caja.append(el('div', { class: 'botones' }, el('button', { class: 'btn', 'data-foco': true, onclick: () => responder(null) }, 'Continuar'), cancelarBtn));
  }
  return caja;
}

// ------------------------------------------------------------------ ayuda
// El contenido viene de Python (ayuda.guia), el mismo que la consola, en bloques: aquí se pinta con el estilo de la
// ventana. Dentro del texto: **negrita**, `ruta o cifra` y [[tecla]]. Todo con textContent, nunca HTML
async function prepararAyuda() {
  if (!estado.ayuda.g) { const r = await api().ayuda(); estado.ayuda.partes = r.partes; estado.ayuda.g = r.grupos; }
  if (estado.vista === 'ayuda' || (estado.vista === 'sanciones' && estado.san.parte !== 'importes')) pintar();
}

const sinTildes = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
// lo que se lee en unos bloques, para buscar en ello (sin las claves de las páginas de la AEAT)
const textoBloques = (bloques) => bloques.map(([tipo, c]) => typeof c === 'string' ? c
  : tipo === 'preguntas' ? c.map(textoPregunta).join(' ') : tipo === 'enlaces' ? c.map(([, ...textos]) => textos.join(' ')).join(' ')
    : Array.isArray(c) ? c.join(' ') : c.filas.flat().join(' ')).join(' ');
const textoPregunta = (q) => q.pregunta + ' ' + textoBloques(q.respuesta);

// un tema con lo que se busca, o null si no lo tiene: todas las palabras, en cualquier orden. De los que son preguntas
// quedan solo las que lo dicen (el título del tema también cuenta: «plazos importación»)
function hallarEnTema(t, palabras) {
  const dice = (texto) => { const s = sinTildes(texto.replace(/\*\*|`|\[\[|\]\]/g, '')); return palabras.every((p) => s.includes(p)); };
  const preguntas = t.bloques.find(([tipo]) => tipo === 'preguntas');
  if (!preguntas) return dice([t.titulo, t.resumen, textoBloques(t.bloques)].join(' ')) ? t : null;
  const halladas = preguntas[1].filter((q) => dice(t.titulo + ' ' + textoPregunta(q)))
    .map((q) => ({ ...q, hallada: dice(textoPregunta(q)) || !dice(t.titulo) }));  // si basta con el título, plegada
  return halladas.length ? { ...t, de: preguntas[1].length, bloques: t.bloques.map((b) => (b === preguntas ? ['preguntas', halladas] : b)) } : null;
}

function marcas(texto) {
  return String(texto).split(/(\*\*[^*]+\*\*|`[^`]+`|\[\[[^\]]+\]\])/).filter(Boolean).map((p) =>
    p.startsWith('**') && p.endsWith('**') ? el('strong', { text: p.slice(2, -2) })
      : p.startsWith('`') && p.endsWith('`') ? el('span', { class: 'codigo', text: p.slice(1, -1) })
        : p.startsWith('[[') && p.endsWith(']]') ? el('kbd', { text: p.slice(2, -2) }) : document.createTextNode(p));
}

// desde otra pantalla, la ayuda abierta por una de sus partes y, si se dice, por uno de sus temas
const enlaceAyuda = (parte, tema, texto) => el('button', { class: 'enlace', onclick: () => {
  Object.assign(estado.ayuda, { parte, busca: '' }); if (tema) estado.ayuda.tema[parte] = tema; ir('ayuda', 'vista');
} }, texto);
const enlaceSii = (tema, texto) => enlaceAyuda('sii', tema, texto);

// una página de la AEAT o un artículo del BOE, en el navegador: se pide por su clave y la dirección la pone Python (faq_sii.url y sanciones.url)
const enlaceAeat = (clave, texto) => el('button', { class: 'enlace enlace-aeat', onclick: () => api().abrir_aeat(clave) }, texto, svg(ICONOS.fuera, 13));

// una pregunta sobre el SII: se despliega con su respuesta y el enlace a la oficial. Las que se buscan, ya desplegadas
function preguntaAyuda(t, q) {
  const a = estado.ayuda, clave = t.clave + '|' + q.pregunta, buscando = !!t.de;
  return el('details', { open: buscando ? q.hallada : a.abiertas.has(clave),
    ontoggle: (ev) => { if (!buscando) a.abiertas[ev.target.open ? 'add' : 'delete'](clave); } },
  el('summary', {}, el('span', { text: q.pregunta }), svg(ICONOS.abrir)),
  el('div', { class: 'faq-respuesta' }, ...bloquesAyuda(t, q.respuesta), el('div', { class: 'fuentes' }, ...(q.fuentes || [[q.citas[0], 'Ver en la AEAT']]).map(([k, texto]) => enlaceAeat(k, texto)))));
}

function bloquesAyuda(t, bloques) {
  return bloques.map(([tipo, c]) => {
    if (tipo === 'h') return el('h3', {}, ...marcas(c));
    if (tipo === 'nota') return el('div', { class: 'ayuda-nota' }, ...marcas(c));
    if (tipo === 'lista') return el('ul', {}, ...c.map((x) => el('li', {}, ...marcas(x))));
    if (tipo === 'pasos') return el('ol', {}, ...c.map((x) => el('li', {}, ...marcas(x))));
    if (tipo === 'preguntas') return el('div', { class: 'faq' }, ...c.map((q) => preguntaAyuda(t, q)));
    if (tipo === 'enlaces') return el('div', { class: 'ayuda-enlaces' }, ...c.map(([clave, titulo, nota]) => el('div', {}, enlaceAeat(clave, titulo), nota ? el('div', { class: 'nota', text: nota }) : null)));
    if (tipo === 'tabla') {
      return el('div', { class: 'desliza ayuda-tabla' }, el('table', { class: 'tabla' + (c.columnas.length > 2 ? ' ancha' : '') },
        el('thead', {}, el('tr', {}, ...c.columnas.map((h) => el('th', { text: h })))),
        el('tbody', {}, ...c.filas.map((f) => el('tr', {}, ...f.map((x, i) => el('td', { class: i === 0 ? 'ayuda-clave' : null }, ...marcas(x))))))));
    }
    return el('p', {}, ...marcas(c));
  });
}

function articuloAyuda(t) {
  if (!t) return [el('h2', { text: 'Nada con esas palabras' }), el('p', { class: 'ayuda-resumen', text: 'Prueba con otras, o borra la búsqueda para ver todos los temas.' })];
  const partes = [el('h2', { class: 'ayuda-titulo', text: t.titulo }), el('p', { class: 'ayuda-resumen', text: t.resumen }), ...bloquesAyuda(t, t.bloques)];
  const halladas = t.de ? t.bloques.find(([tipo]) => tipo === 'preguntas')[1].length : 0;
  if (halladas < t.de) {  // la búsqueda ha dejado fuera otras preguntas del tema
    partes.splice(2, 0, el('div', { class: 'faq-halladas' }, halladas === 1 ? '1 de las ' + t.de + ' preguntas tiene' : halladas + ' de las ' + t.de + ' preguntas tienen', ' lo que buscas. ',
      el('button', { class: 'enlace', onclick: () => { const a = estado.ayuda; a.busca = ''; a.parte = t.parte; a.tema[t.parte] = t.clave; pintar(); } }, 'Ver todas')));
  }
  if (t.ir || t.ver) {
    const [clave, tipo] = t.ir || [], puede = t.ir && !(consulta() && SOLO_DESCARGA.has(clave));  // en consulta, esa pantalla no está
    partes.push(el('div', { class: 'botones ayuda-ir' }, puede ? el('button', { class: 'btn2', onclick: () => ir(clave, tipo) },
      tipo === 'accion' ? 'Abrir la carpeta' : 'Ir a «' + TITULOS[clave][0] + '»') : null, t.ver ? enlaceAyuda(t.ver[0], null, t.ver[1]) : null));
  }
  return partes;
}

// las partes, la lista de temas y el tema se rehacen en su sitio: al escribir en el buscador, el cuadro no pierde el foco.
// Se ve una parte (el programa, el SII o un impuesto); al buscar, los temas de todas
function rellenarAyuda(raiz = $('.ayuda-entera')) {
  const a = estado.ayuda;
  if (!a.g || !raiz) return;
  const [partes, lista, caja, web] = ['#ayuda-partes', '#ayuda-lista', '#ayuda-tema', '.ayuda-web'].map((s) => raiz.querySelector(s));
  const palabras = sinTildes(a.busca).split(/\s+/).filter(Boolean), buscando = palabras.length > 0;
  const grupos = a.g.filter((g) => buscando || g.parte === a.parte).map((g) => ({ grupo: g.grupo,
    temas: g.temas.map((t) => (buscando ? hallarEnTema(t, palabras) : t)).filter(Boolean).map((t) => ({ ...t, parte: g.parte })) })).filter((g) => g.temas.length);
  const visibles = grupos.flatMap((g) => g.temas);
  const actual = visibles.find((t) => t.clave === a.tema[a.parte]) || visibles[0] || null;
  const conFoco = [partes, lista].find((n) => n.contains(document.activeElement));  // con el teclado: el foco sigue en lo elegido
  const elegir = (parte, tema) => { a.parte = parte; if (tema) a.tema[parte] = tema; rellenarAyuda(); $('#contenido').scrollTop = 0; };
  partes.replaceChildren(buscando ? el('span', { class: 'nota', text: visibles.length === 1 ? '1 tema con esas palabras' : visibles.length ? visibles.length + ' temas con esas palabras' : 'Ningún tema con esas palabras' })
    : el('div', { class: 'segmentado', role: 'group', 'aria-label': 'Sobre qué' }, ...a.partes.map(([p, texto]) =>
      el('button', { class: 'seg', 'aria-pressed': String(p === a.parte), onclick: () => elegir(p) }, texto))));
  lista.replaceChildren(...grupos.flatMap((g) => [el('div', { class: 'ayuda-grupo', text: g.grupo }),
    ...g.temas.map((t) => el('button', { class: 'opcion', 'aria-current': actual && t.clave === actual.clave ? 'page' : 'false',
      onclick: () => elegir(t.parte, t.clave) }, t.titulo))]));
  web.hidden = !buscando && a.parte !== 'programa';
  caja.replaceChildren(...articuloAyuda(actual));
  const vuelve = conFoco && conFoco.querySelector('[aria-pressed="true"], [aria-current="page"]');
  if (vuelve) vuelve.focus();
}

function vistaAyuda() {
  const a = estado.ayuda;
  if (!a.g) return cargando('Abriendo la ayuda…');
  const raiz = el('div', { class: 'ayuda-entera' },
    el('div', { class: 'ayuda-arriba' },
      el('input', { class: 'campo', type: 'search', value: a.busca, placeholder: 'Buscar en toda la ayuda', 'aria-label': 'Buscar en toda la ayuda',
        oninput: (ev) => { a.busca = ev.target.value; rellenarAyuda(); } }),
      el('div', { id: 'ayuda-partes', 'aria-live': 'polite' })),
    el('div', { class: 'ayuda' }, el('div', { class: 'ayuda-lado' },
      el('nav', { class: 'ayuda-temas', id: 'ayuda-lista', 'aria-label': 'Temas de la ayuda' }),
      el('button', { class: 'enlace ayuda-web', onclick: () => api().abrir_guia() }, 'La guía completa, en internet')),
    el('article', { class: 'tarjeta ayuda-tema', id: 'ayuda-tema' })));
  rellenarAyuda(raiz);
  return raiz;
}

// ------------------------------------------------------------------ teclado y arranque
document.addEventListener('keydown', (ev) => {
  if (ev.key === 'Escape' && estado.vista === 'flujo' && estado.flujo && !estado.flujo.fin) cancelar();
});

let arrancada = false;
function arrancar() {
  if (arrancada) return;
  arrancada = true;
  pintar();
  new ResizeObserver(encajarMenu).observe($('.menu'));  // al cambiar el alto de la ventana
  cargarInicio();
  buscarVersion();
  setInterval(buscarVersion, CADA_VERSION);  // quien la deja abierta días también se entera de las versiones nuevas
}
window.addEventListener('pywebviewready', arrancar);
if (window.pywebview && window.pywebview.api) arrancar();
