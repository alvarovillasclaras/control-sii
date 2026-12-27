"""Los módulos: lo que otro programa instalado con Control SII le añade, como el cálculo de los impuestos. Control SII funciona sin ninguno.

El programa que los trae se registra con anadir() antes de abrir la ventana o la consola. Un módulo es un módulo de Python (o cualquier objeto) con lo que quiera
de esto, todo opcional:

    NOMBRE, LEMA          cómo se llama el programa y qué dice debajo, en el menú y en el título de la ventana
    VERSION               la suya, que es la que se ve en el menú
    PROGRAMA              cómo se llama en la consola: 'mi-programa'
    ORDEN                 los argumentos de Python que lo abren otra vez: ['-m', 'mi_programa', 'ventana']
    SE_ACTUALIZA          False si no se actualiza desde el GitHub de Control SII
    CON_CODIGOS           True si usa los códigos de IVA de cada programa contable: «Equivalencias» pide también en qué columna están
    Api                   una clase cuyos métodos puede llamar la ventana
    WEB                   sus ficheros .css y .js, que se cargan detrás de los de Control SII. El .js llama a cs.modulo con sus pantallas (app.js)
    avisos(cfg, dir_cons, hoy)              lo suyo de «Por revisar», en el Inicio (panel.revisar)
    equivalencias(cfg, dir_cons, fichas)    completa la ficha de cada programa contable (equivalencias.pantalla)
    PARTES_AYUDA          [(clave, título)] de las partes que añade a la ayuda
    ayuda(rutas)          {'temas': [(detrás de cuál va, tema)], 'mas': {tema: [bloques que se le añaden]}, 'grupos': [los de sus partes]}
    url(clave)            la dirección de una de sus fuentes, o None

Solo se registra desde código, nunca por la configuración ni por un fichero de la carpeta de datos: lo que hay en una carpeta compartida no puede ejecutar nada.
"""
_registrados = []


def anadir(modulo):
    if modulo not in _registrados:
        _registrados.append(modulo)


def todos():
    return tuple(_registrados)


def dato(que, defecto=None):
    """El primero de los módulos que lo tenga, o defecto."""
    return next((getattr(m, que) for m in _registrados if hasattr(m, que)), defecto)


def reunir(que, *argumentos):
    """Lo que devuelve esa función en cada módulo que la tenga, en una sola lista."""
    return [x for m in _registrados if hasattr(m, que) for x in getattr(m, que)(*argumentos) or ()]
