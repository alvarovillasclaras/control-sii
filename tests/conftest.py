"""Los tests no tocan la configuración real: APPDATA, LOCALAPPDATA y SII_CONFIG apuntan a una carpeta temporal
antes de importar el programa. Todos los datos son inventados."""
import atexit
import json
import os
import shutil
import sys
import tempfile
import webbrowser

_TMP = tempfile.mkdtemp(prefix='controlsii-tests-')
atexit.register(shutil.rmtree, _TMP, ignore_errors=True)
os.environ['APPDATA'] = os.path.join(_TMP, 'appdata')
os.environ['LOCALAPPDATA'] = os.path.join(_TMP, 'local')
os.environ['SII_CONFIG'] = os.path.join(_TMP, 'appdata', 'ControlSII', 'config.json')
os.environ['CONTROLSII_SIN_ACTUALIZAR'] = '1'
os.environ['CONTROLSII_SIN_VENTANAS'] = '1'
os.environ['CONTROLSII_SIN_PAUSA'] = '1'
os.environ['CONTROLSII_SIN_AVISOS'] = '1'
os.makedirs(os.path.dirname(os.environ['SII_CONFIG']), exist_ok=True)
_CONFIG = os.environ['SII_CONFIG']


def _config_limpia():
    with open(_CONFIG, 'w', encoding='utf-8') as f:
        json.dump({'desde': '2017-07', 'sociedades': []}, f)


_config_limpia()  # el motor la mira al importarse

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'src'))
sys.path.insert(0, os.path.join(RAIZ, 'src', 'controlsii', 'motor'))

import pytest  # noqa: E402


def cif(letra, siete):
    """CIF inventado con el dígito de control correcto (para letras que usan número)."""
    d = siete
    pares = sum(int(d[i]) for i in (1, 3, 5))
    impares = sum(sum(divmod(int(d[i]) * 2, 10)) for i in (0, 2, 4, 6))
    return '%s%s%d' % (letra, d, (10 - (pares + impares) % 10) % 10)


def cuenta(n=1):
    """Cuenta inventada, de un banco que no existe (el 0000), con sus dígitos de control correctos."""
    return 'ES%02d%020d' % (98 - int('%020d142800' % n) % 97, n)


@pytest.fixture(autouse=True)
def nada_en_pantalla(monkeypatch):
    """Ninguna prueba abre nada en la pantalla de quien las pasa, ni carpetas, ni ficheros, ni el navegador: la que lo intenta, falla.
    Se mira al terminar para que cuente también lo que se abre desde otro hilo."""
    intentos = []
    monkeypatch.setattr(os, 'startfile', lambda *a, **k: intentos.append(a[0]), raising=False)
    monkeypatch.setattr(webbrowser, 'open', lambda *a, **k: intentos.append(a[0]) or True)
    yield
    assert not intentos, 'ha intentado abrir en pantalla: %s' % ', '.join(map(str, intentos))


@pytest.fixture(autouse=True)
def app_temporal(tmp_path, monkeypatch):
    """Cada test guarda perfiles y estado en su propia carpeta, y empieza con la configuración limpia, no con la que dejó el
    anterior: el resultado no puede depender del orden."""
    _config_limpia()
    from controlsii import config as C
    from controlsii import equipo
    monkeypatch.setattr(C, 'DIR_APP', str(tmp_path / 'ControlSII'))
    monkeypatch.setattr(C, 'DIR_INDICE', str(tmp_path / 'indice'))  # el índice de las facturas, también aparte
    # sin hilos que sigan trabajando después del test: el índice se prepara cuando se consulta
    from controlsii import indice
    monkeypatch.setattr(indice, 'preparar_en_segundo_plano', lambda cfg: None)
    # al publicar para el equipo no se miran los certificados de este ordenador (cada test pone los suyos)
    monkeypatch.setattr(equipo, '_listar_certificados', lambda: [])
    return tmp_path
