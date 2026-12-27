"""Ventana de escritorio de Control SII (pywebview, con el motor de Edge que trae Windows).

Es la misma lógica que la consola con otra pantalla: el HTML de web/ y la API de api.py. Se abre con el acceso
directo «Control SII» (el lanzador control-sii-ventana, sin consola) o con «control-sii ventana».
"""
import os
import sys
import threading
from datetime import datetime
from pathlib import Path

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web')
ICONO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icono.ico')  # herramientas/hacer_icono.py
# Identificador de Control SII para Windows, el mismo que el instalador pone al acceso directo del menú Inicio
# (instalar.ps1, $IdAplicacion): la barra de tareas enseña el icono de Control SII y no el de Python, y agrupa la
# ventana con su acceso directo (al anclarla, se ancla el acceso directo).
ID_APLICACION = 'ControlSII.App'
MAX_REGISTRO = 1_000_000  # bytes del registro de la ventana antes de empezarlo de nuevo
ESPERA_VENTANA = 60  # segundos que se espera a que la ventana llegue a verse (ver _vigilar); abrirla tarda unos pocos
REINTENTO = 'CONTROLSII_REINTENTO_VENTANA'  # marca del proceso que abre _relanzar: ese ya no vuelve a intentarlo


def _sin_consola():
    """Abierta con el lanzador sin consola, Python no tiene dónde escribir (sys.stdout es None) y cualquier mensaje
    suelto haría fallar lo que lo escribe. Lo normal se tira; los errores van al registro ventana.log, que «Enviar un
    problema» puede adjuntar."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, 'w', encoding='utf-8')
    if sys.stderr is None:
        try:
            from controlsii import problema
            d = problema.carpeta_logs()
            os.makedirs(d, exist_ok=True)
            ruta = os.path.join(d, 'ventana.log')
            modo = 'w' if os.path.isfile(ruta) and os.path.getsize(ruta) > MAX_REGISTRO else 'a'
            sys.stderr = open(ruta, modo, encoding='utf-8', buffering=1)
        except OSError:
            sys.stderr = open(os.devnull, 'w', encoding='utf-8')


def modo_oscuro():
    """Si Windows tiene las aplicaciones en modo oscuro (Configuración > Personalización > Colores > «Elige el modo de
    la app»): la página lo sigue sola (prefers-color-scheme) y pywebview pone oscura la barra de título."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as k:
            return winreg.QueryValueEx(k, 'AppsUseLightTheme')[0] == 0
    except (ImportError, OSError):  # fuera de Windows, o Windows sin la opción: claro
        return False


def _fondo():
    """El fondo de la ventana mientras se carga la página, el mismo que el de la página: sin destello blanco en oscuro."""
    return '#14171B' if modo_oscuro() else '#F5F6F8'


def _identidad():
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ID_APLICACION)
    except (AttributeError, OSError):  # fuera de Windows
        pass


def _relanzar():
    """Abre la ventana otra vez en un proceso nuevo, marcado como reintento (REINTENTO), con el mismo Python sin consola
    y la misma orden que «control-sii ventana». No espera: el proceso de ahora se cierra justo después."""
    import subprocess

    from controlsii import modulos
    exe = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    exe = exe if os.path.isfile(exe) else sys.executable
    flags = getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
    subprocess.Popen([exe] + modulos.dato('ORDEN', ['-m', 'controlsii', 'ventana']), env=dict(os.environ, **{REINTENTO: '1'}),
                     cwd=os.path.expanduser('~'), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True, creationflags=flags)


def _vigilar(ventana, espera=ESPERA_VENTANA, salir=os._exit, relanzar=None, reintento=False):
    """Si la ventana no llega a verse, que el proceso no se quede invisible gastando procesador (y frenando la próxima
    actualización, que espera a que se cierre). Pasa si el navegador de Windows (WebView2) se queda colgado al
    arrancar, por ejemplo mientras Windows instala algo o justo después de actualizar, y volver a abrirlo suele bastar:
    la primera vez se abre otra (relanzar) y este proceso termina; si ya era el reintento, termina sin más. Lo apunta
    en ventana.log. Devuelve el hilo que vigila, o None si la ventana no avisa de cuándo se ve."""
    mostrada = getattr(getattr(ventana, 'events', None), 'shown', None)
    if mostrada is None:
        return None

    def vigilar():
        if mostrada.wait(espera):
            return
        otra = False
        if not reintento:
            try:
                (relanzar or _relanzar)()
                otra = True
            except Exception:  # noqa: BLE001 (si no se puede abrir otra, este se cierra igual)
                pass
        try:
            sys.stderr.write('%s La ventana no ha llegado a abrirse en %d s (el navegador de Windows, WebView2, no ha '
                             'respondido): %s.\n' % (datetime.now().strftime('%d/%m/%Y %H:%M:%S'), espera,
                                                     'se vuelve a abrir Control SII' if otra else
                                                     'se cierra Control SII para que no se quede en segundo plano'))
            sys.stderr.flush()
        except Exception:  # noqa: BLE001 (sin registro, se cierra igual)
            pass
        salir(3)
    hilo = threading.Thread(target=vigilar, name='vigilante-ventana', daemon=True)
    hilo.start()
    return hilo


def ejecutar():
    reintento = os.environ.pop(REINTENTO, '') == '1'  # quitada: lo que abra este proceso no la hereda
    _sin_consola()
    try:
        import webview
    except ImportError:
        from controlsii import ui
        ui.error('Falta la librería de la ventana (pywebview). Actualiza Control SII: control-sii actualizar')
        return 2
    from controlsii.ventana import geometria as G
    from controlsii.ventana.api import crear, titulo
    _identidad()
    api = crear()
    sitio = G.inicial(G.areas(), G.cargar())  # a la medida de la pantalla, o como se dejó la última vez
    ventana = webview.create_window(titulo(), url=Path(WEB, 'index.html').as_uri(), js_api=api, min_size=G.MINIMO,
                                    background_color=_fondo(), text_select=True, **sitio)
    api._ventana = ventana
    ventana.events.closing += api._cerrando
    ventana.events.closing += G.al_cerrar(ventana)
    _vigilar(ventana, reintento=reintento)
    webview.start(private_mode=True, icon=ICONO)
    return 0
