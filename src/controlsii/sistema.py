"""Programas de Windows que lanza Control SII, por su ruta completa, y lo que abre en pantalla.

Al lanzar un programa por su nombre («powershell»), Windows lo busca antes en la carpeta actual que en System32:
un «powershell.exe» dejado en una carpeta compartida o en Descargas se ejecutaría en su lugar si control-sii se
abre desde ahí. Por eso se usa siempre la ruta completa.

Carpetas, ficheros y páginas se abren solo desde aquí (abrir y mostrar), y con CONTROLSII_SIN_VENTANAS no se abre nada:
las pruebas y la herramienta de las capturas usan el programa de verdad y no deben llenar de ventanas la pantalla.
"""
import os
import subprocess
import webbrowser

_SISTEMA = os.environ.get('SystemRoot') or os.environ.get('windir') or r'C:\Windows'
POWERSHELL = os.path.join(_SISTEMA, 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe')
if not os.path.isfile(POWERSHELL):  # fuera de Windows (pruebas): el nombre, como antes
    POWERSHELL = 'powershell'
TASKKILL = os.path.join(_SISTEMA, 'System32', 'taskkill.exe')
if not os.path.isfile(TASKKILL):
    TASKKILL = 'taskkill'
EXPLORADOR = os.path.join(_SISTEMA, 'explorer.exe')


def abrir(que):
    """Abre una carpeta, un fichero o una dirección con lo que tenga Windows para eso. Devuelve si se ha abierto."""
    if os.environ.get('CONTROLSII_SIN_VENTANAS'):
        return False
    try:
        if que.startswith('https://'):
            webbrowser.open(que)
        else:
            os.startfile(que)
    except OSError:
        return False
    return True


def mostrar(ruta):
    """Abre la carpeta de un fichero con él marcado."""
    if not os.environ.get('CONTROLSII_SIN_VENTANAS'):
        subprocess.Popen([EXPLORADOR, '/select,', ruta])
