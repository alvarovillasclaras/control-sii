"""El texto de un PDF y en qué sitio de la página está cada trozo, sin librerías. Es lo justo para leer los modelos presentados que da la
AEAT: no sirve para un PDF escaneado, y uno protegido con contraseña lo rechaza.

Un PDF es una colección de objetos numerados. Una página apunta a su contenido, que es una lista de órdenes: mover el cursor, elegir una
fuente, escribir. Aquí se siguen esas órdenes y se apunta dónde empieza cada texto.
"""
import re
import zlib

MAXIMO = 40_000_000  # bytes que puede ocupar un trozo ya descomprimido: ninguno de verdad se acerca
_ESPACIOS = b'\x00\t\n\x0c\r '
_SUELTOS = b'()<>[]{}/%'
_ESCAPES = {b'n': b'\n', b'r': b'\r', b't': b'\t', b'b': b'\b', b'f': b'\f'}


class NoSeLee(ValueError):
    """El fichero no es un PDF que se pueda leer, con un mensaje para la persona."""


class _Nombre(str):
    """Un nombre del PDF (/Font)."""


class _Orden(str):
    """Una orden del contenido (Tj) o una palabra suelta (obj, R)."""


class _Ref(int):
    """El número de otro objeto."""


class _Flujo:
    def __init__(self, dic, datos):
        self.dic, self.datos = dic, datos


# ------------------------------------------------------------------ las piezas del fichero
def _piezas(b, i=0, refs=True):
    """Las piezas de un trozo de PDF, una a una, con dónde acaba cada una: números, nombres, textos (bytes), listas, diccionarios y
    órdenes."""
    pila = []  # listas y diccionarios a medias
    n = len(b)

    def pon(x):
        if refs and x == 'R' and isinstance(x, _Orden) and pila and len(pila[-1][1]) > 1:
            suya = pila[-1][1]
            suya.pop()
            x = _Ref(int(suya.pop()))
        if pila:
            pila[-1][1].append(x)
            return None
        return x
    while i < n:
        c = b[i:i + 1]
        x = None
        if c in _ESPACIOS and c:
            i += 1
            continue
        if c == b'%':
            i = min((k for k in (b.find(b'\n', i), b.find(b'\r', i)) if k >= 0), default=n)
            continue
        if c == b'(':
            x, i = _texto(b, i + 1)
        elif c == b'<' and b[i + 1:i + 2] == b'<':
            pila.append(('dic', []))
            i += 2
            continue
        elif c == b'<':
            j = b.find(b'>', i)
            j = n if j < 0 else j
            h = re.sub(rb'[^0-9A-Fa-f]', b'', b[i + 1:j])
            x, i = bytes.fromhex((h + b'0' * (len(h) % 2)).decode()), j + 1
        elif c == b'[':
            pila.append(('lista', []))
            i += 1
            continue
        elif c in b']>':
            i += 2 if b[i:i + 2] == b'>>' else 1
            if not pila:
                continue
            tipo, suyas = pila.pop()
            x = suyas if tipo == 'lista' else {str(k): v for k, v in zip(suyas[::2], suyas[1::2])}
        else:
            j = i + 1
            while j < n and b[j] not in _ESPACIOS and b[j] not in _SUELTOS:
                j += 1
            palabra, i = b[i:j].decode('latin-1'), j
            if c == b'/':
                x = _Nombre(re.sub(r'#([0-9A-Fa-f]{2})', lambda m: chr(int(m.group(1), 16)), palabra[1:]))
            else:
                try:
                    x = float(palabra) if '.' in palabra else int(palabra)
                except ValueError:
                    x = _Orden(palabra)
        x = pon(x)
        if x is not None:
            yield x, i


def _texto(b, i):
    """Un texto entre paréntesis, que puede llevar otros dentro y caracteres escapados."""
    out, hondo = [], 1
    while i < len(b):
        c = b[i:i + 1]
        i += 1
        if c == b'\\':
            c = b[i:i + 1]
            m = re.match(rb'[0-7]{1,3}', b[i:i + 3])
            if m:
                out.append(bytes([int(m.group(), 8) & 255]))
                i += len(m.group())
                continue
            i += 1
            if c == b'\r' and b[i:i + 1] == b'\n':
                i += 1
            if c not in b'\r\n':
                out.append(_ESCAPES.get(c, c))
            continue
        hondo += (c == b'(') - (c == b')')
        if not hondo:
            break
        out.append(c)
    return b''.join(out), i


def _descomprime(x):
    """Los bytes de un flujo. Solo hace falta un tipo de compresión: los demás son de las imágenes."""
    filtros = x.dic.get('Filter') or []
    filtros = [filtros] if isinstance(filtros, str) else filtros
    if any(f not in ('FlateDecode', 'Fl') for f in filtros) or x.dic.get('DecodeParms'):
        return b''
    datos = x.datos
    for _ in filtros:
        try:
            datos = zlib.decompressobj().decompress(datos, MAXIMO)
        except zlib.error:
            return b''
    return datos


class _Pdf:
    def __init__(self, b):
        if b[:1024].find(b'%PDF-') < 0:
            raise NoSeLee('No es un PDF.')
        self.objetos = {}
        fin = 0
        for m in re.finditer(rb'(?<!\d)(\d+)\s+\d+\s+obj\b', b):
            if m.start() < fin:
                continue  # dentro de un flujo: es casualidad
            valor, j = next(((x, k) for x, k in _piezas(b, m.end())), (None, m.end()))
            if isinstance(valor, dict):
                s = re.compile(rb'\s*stream(\r\n|\n|\r)').match(b, j)
                if s:
                    largo = valor.get('Length')
                    k = s.end() + largo if isinstance(largo, int) and not isinstance(largo, _Ref) else -1
                    if k < 0 or not re.compile(rb'\s*endstream').match(b, k):
                        k = b.find(b'endstream', s.end())
                    j = k if k >= 0 else len(b)
                    valor = _Flujo(valor, b[s.end():j])
            self.objetos[int(m.group(1))] = valor
            fin = j
        if re.search(rb'/Encrypt\s+\d+\s+\d+\s+R', b):
            raise NoSeLee('Está protegido con contraseña.')
        for x in [x for x in self.objetos.values() if isinstance(x, _Flujo) and x.dic.get('Type') == 'ObjStm']:
            datos, n, primero = _descomprime(x), x.dic.get('N') or 0, x.dic.get('First') or 0
            cab = [p for p, _ in _piezas(datos[:primero])][:2 * n]
            for num, donde in zip(cab[::2], cab[1::2]):
                self.objetos.setdefault(num, next((p for p, _ in _piezas(datos, primero + donde)), None))

    def de(self, x):
        for _ in range(20):
            if not isinstance(x, _Ref):
                break
            x = self.objetos.get(int(x))
        return x

    def dic(self, x):
        x = self.de(x)
        return x.dic if isinstance(x, _Flujo) else x if isinstance(x, dict) else {}

    def paginas(self):
        """Las páginas por su orden, cada una con lo que hereda."""
        raiz = next((x for x in self.objetos.values() if isinstance(x, dict) and x.get('Type') == 'Catalog'), None)
        out, vistas = [], set()

        def baja(ref, recursos):
            nodo = self.dic(ref)
            if int(ref) in vistas if isinstance(ref, _Ref) else False:
                return
            if isinstance(ref, _Ref):
                vistas.add(int(ref))
            recursos = nodo.get('Resources') or recursos
            if nodo.get('Kids') is not None:
                for k in self.de(nodo['Kids']) or []:
                    baja(k, recursos)
            elif nodo:
                out.append(dict(nodo, Resources=recursos))
        if raiz:
            baja(raiz.get('Pages'), None)
        return out


# ------------------------------------------------------------------ las fuentes: de los bytes a las letras
def _fuente(pdf, ref):
    """(bytes por letra, {código: texto}) de una fuente."""
    f = pdf.dic(ref)
    largo, letras = 2 if f.get('Subtype') == 'Type0' else 1, {}
    mapa = pdf.de(f.get('ToUnicode'))
    if isinstance(mapa, _Flujo):
        previas = []
        for x, _ in _piezas(_descomprime(mapa), refs=False):
            if not isinstance(x, _Orden):
                previas.append(x)
                continue
            if x == 'endbfchar':
                letras.update({int.from_bytes(a, 'big'): _utf16(b) for a, b in zip(previas[::2], previas[1::2]) if isinstance(a, bytes) and isinstance(b, bytes)})
            elif x == 'endbfrange':
                for a, z, d in zip(previas[::3], previas[1::3], previas[2::3]):
                    a, z = int.from_bytes(a, 'big'), int.from_bytes(z, 'big')
                    for k in range(a, min(z, a + 65535) + 1):
                        letras[k] = _utf16(d[k - a]) if isinstance(d, list) and k - a < len(d) else _suma(d, k - a) if isinstance(d, bytes) else ''
            previas = []
    return largo, letras


def _utf16(b):
    return b.decode('utf-16-be', 'ignore') if isinstance(b, bytes) else ''


def _suma(b, n):
    return _utf16((int.from_bytes(b, 'big') + n).to_bytes(len(b), 'big')) if b else ''


def _letras(b, fuente):
    largo, mapa = fuente
    out = []
    for i in range(0, len(b), largo):
        k = int.from_bytes(b[i:i + largo], 'big')
        out.append(mapa[k] if k in mapa else b[i:i + 1].decode('cp1252', 'ignore') if largo == 1 else '')
    return ''.join(out)


# ------------------------------------------------------------------ las órdenes: dónde está cada texto
def _por(a, b):
    return (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
            a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5])


_UNO = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _sigue(pdf, datos, recursos, sitio, out, fuentes, hondo=0):
    """Sigue las órdenes de un contenido y apunta en out cada texto con dónde empieza: (x, y, texto)."""
    rec = pdf.dic(recursos)
    suyas, dibujos = pdf.dic(rec.get('Font')), pdf.dic(rec.get('XObject'))
    pila, args, texto, linea, fuente, salto = [], [], _UNO, _UNO, (1, {}), 0.0

    def escribe(trozos):
        s = ''.join(' ' if isinstance(t, (int, float)) and t < -200 else _letras(t, fuente) if isinstance(t, bytes) else '' for t in trozos)
        if s.strip():
            m = _por(texto, sitio)
            out.append((m[4], m[5], s))
    for x, _ in _piezas(datos, refs=False):
        if not isinstance(x, _Orden):
            args.append(x)
            continue
        nums = [a for a in args if isinstance(a, (int, float))]
        if x == 'q':
            pila.append((sitio, fuente, salto))
        elif x == 'Q' and pila:
            sitio, fuente, salto = pila.pop()
        elif x == 'cm' and len(nums) >= 6:
            sitio = _por(tuple(nums[-6:]), sitio)
        elif x == 'BT':
            texto = linea = _UNO
        elif x == 'Tf' and args and isinstance(args[0], _Nombre):
            clave = str(suyas.get(args[0]) if isinstance(suyas.get(args[0]), _Ref) else id(suyas.get(args[0])))
            if clave not in fuentes:
                fuentes[clave] = _fuente(pdf, suyas.get(args[0]))
            fuente = fuentes[clave]
        elif x == 'TL' and nums:
            salto = nums[-1]
        elif x == 'Tm' and len(nums) >= 6:
            texto = linea = tuple(nums[-6:])
        elif x in ('Td', 'TD') and len(nums) >= 2:
            salto = -nums[-1] if x == 'TD' else salto
            texto = linea = _por((1, 0, 0, 1, *nums[-2:]), linea)
        elif x == 'T*' or x in ("'", '"'):
            texto = linea = _por((1, 0, 0, 1, 0, -salto), linea)
            if x != 'T*' and args:
                escribe(args[-1:])
        elif x == 'Tj' and args:
            escribe(args[-1:])
        elif x == 'TJ' and args and isinstance(args[-1], list):
            escribe(args[-1])
        elif x == 'Do' and args and hondo < 5:
            d = pdf.de(dibujos.get(str(args[-1])))
            if isinstance(d, _Flujo) and d.dic.get('Subtype') == 'Form':
                m = pdf.de(d.dic.get('Matrix')) or _UNO
                _sigue(pdf, _descomprime(d), d.dic.get('Resources') or recursos, _por(tuple(m), sitio), out, fuentes, hondo + 1)
        args = []


def textos(ruta):
    """[[(x, y, texto)…] de cada página]: dónde empieza cada trozo de texto, en puntos desde la esquina de abajo a la izquierda. NoSeLee si
    no es un PDF, está protegido o no tiene texto."""
    with open(ruta, 'rb') as f:
        b = f.read()
    try:
        pdf, out, fuentes = _Pdf(b), [], {}
        for p in pdf.paginas():
            c = pdf.de(p.get('Contents'))
            trozos = [pdf.de(x) for x in (c if isinstance(c, list) else [c])]
            datos, suyos = b'\n'.join(_descomprime(x) for x in trozos if isinstance(x, _Flujo)), []
            _sigue(pdf, datos, p.get('Resources'), _UNO, suyos, fuentes)
            out.append(suyos)
    except NoSeLee:
        raise
    except Exception as e:  # noqa: BLE001 - un PDF estropeado puede fallar de mil maneras
        raise NoSeLee('No se entiende este PDF.') from e
    if not any(out):
        raise NoSeLee('No tiene texto: parece escaneado.')
    return out
