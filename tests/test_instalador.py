"""El instalador al actualizar: que no se crea lo que hereda de otra actualización y que no toque Control SII mientras
algo lo use. Hasta la 0.2.58, actualizar desde la ventana que había abierto la actualización anterior seguía adelante con
el programa abierto: uv borraba media instalación, fallaba («Acceso denegado») y Control SII ya no se podía abrir."""
import json
import os
import re
import shutil
import subprocess

import pytest

from controlsii import actualizar as A
from test_programa import INSTALADOR, _funciones_del_instalador

pytestmark = pytest.mark.skipif(not shutil.which('powershell'), reason='solo en Windows')
PS1 = open(INSTALADOR, encoding='ascii').read()
FINAL = '# ------------------------------------------------------------------ que hace este proceso'


def test_las_variables_de_una_actualizacion_son_las_mismas_en_el_programa_y_en_el_instalador():
    lista = re.search(r'\$Internas = @\(([^)]*)\)', PS1).group(1)
    assert {'CONTROLSII_' + x for x in re.findall(r"'(\w+)'", lista)} == A.INTERNAS
    usadas = set(re.findall(r'\$env:(CONTROLSII_\w+)', PS1)) | set(re.findall(r'\$env:(CONTROLSII_\w+)', A._orden('1.0.0', None, True)))
    # las otras dos las pone la persona: de dónde instalar y no tocar los accesos directos
    assert usadas - A.INTERNAS == {'CONTROLSII_ORIGEN', 'CONTROLSII_SIN_ACCESOS'}


def test_el_programa_no_pasa_lo_heredado_a_la_actualizacion(monkeypatch):
    lanzado = []
    monkeypatch.setattr(A.subprocess, 'Popen', lambda args, **k: lanzado.append(k['env']))
    for x in A.INTERNAS:
        monkeypatch.setenv(x, 'de antes')
    monkeypatch.setenv('CONTROLSII_SIN_ACCESOS', '1')
    A.instalar('9.9.9')
    A.instalar('9.9.9', consola=True)
    for env in lanzado:
        assert not A.INTERNAS & {k.upper() for k in env}
        assert env['CONTROLSII_SIN_ACCESOS'] == '1' and env['PATH'] == os.environ['PATH']  # el resto, igual
    assert len(lanzado) == 2


HEREDADO = {'CONTROLSII_EN_VENTANA': '1', 'CONTROLSII_LISTO': 'Local\\ControlSII-de-antes', 'CONTROLSII_GUION': 'C:\\no-existe.ps1',
            'CONTROLSII_SIN_ASISTENTE': '1', 'CONTROLSII_DESDE_PROGRAMA': '4', 'CONTROLSII_VERSION': '0.0.1'}
PIDE = {'CONTROLSII_SIN_ASISTENTE': '1', 'CONTROLSII_DESDE_PROGRAMA': str(os.getpid())}  # estas pruebas hacen de programa


@pytest.mark.parametrize('env, antes, hace', [
    ({}, '', 'INSTALA'),                                                      # a mano
    (PIDE, '', 'LANZA'),                                                      # desde el programa: abre la copia con la ventana
    (dict(HEREDADO, **PIDE), '', 'LANZA'),                                    # el programa lo abrió otra actualización (0.2.58)
    (dict(HEREDADO, CONTROLSII_SIN_VENTANA='1', **PIDE), '', 'LANZA'),        # ... hecha en la consola
    (dict(HEREDADO, CONTROLSII_SIN_VENTANA='1'), '', 'INSTALA'),              # «Actualizar con la consola»
    (dict(HEREDADO, CONTROLSII_LISTO='Local\\ControlSII-%d' % os.getpid()),   # la copia de verdad: la esperan
     "$ev = New-Object Threading.EventWaitHandle $false, 'ManualReset', $env:CONTROLSII_LISTO", 'VENTANA'),
], ids=['a mano', 'programa', 'programa heredado', 'programa heredado de consola', 'consola heredada', 'la copia'])
def test_que_hace_cada_proceso_aunque_herede_de_otra_actualizacion(tmp_path, env, antes, hace):
    corte = PS1.index(FINAL)
    guarda = 'if (-not $env:CONTROLSII_SIN_ASISTENTE -or $env:CONTROLSII_SIN_VENTANA -or $env:CONTROLSII_EN_VENTANA) { return $false }'
    assert guarda in PS1[PS1.index('function Start-Ventana'):corte]
    dobles = """
function Show-Actualizacion { Write-Host 'VENTANA'; return 0 }
function Start-Ventana { %s; Write-Host 'LANZA'; return $true }
function Install-ControlSII { Write-Host 'INSTALA' }
%s
""" % (guarda, antes)
    f = tmp_path / 'instalador.ps1'
    f.write_text(PS1[:corte] + dobles + PS1[corte:], encoding='ascii')
    limpio = {k: v for k, v in os.environ.items() if not k.startswith('CONTROLSII_')}
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(f)], capture_output=True, text=True,
                       timeout=120, env=dict(limpio, **env))
    assert r.stdout.split() == [hace] and r.returncode == 0, r.stdout + r.stderr


def _procesos(filas):
    """Get-CimInstance de mentira: (id, padre, nombre, ruta, orden), del más antiguo al más nuevo. 0 es este PowerShell."""
    d = [{'ProcessId': i, 'ParentProcessId': p, 'Name': n, 'ExecutablePath': r, 'CommandLine': o, 'CreationDate': k}
         for k, (i, p, n, r, o) in enumerate(filas)]
    texto = json.dumps(d).replace("'", "''")
    return ("$tabla = '%s' | ConvertFrom-Json; foreach ($p in $tabla) { if ($p.ProcessId -eq 0) { $p.ProcessId = $PID } }; "
            "function Get-CimInstance { $tabla }; " % texto)


def test_que_procesos_son_de_control_sii():
    """El programa que ha pedido la actualización cuenta siempre, también si aún vive quien ha lanzado el instalador."""
    carpeta, bin_ = 'C:\\uv\\tools\\control-sii\\', 'C:\\bin\\'
    ventana = bin_ + 'control-sii-ventana.exe'
    filas = [(10, 1, 'explorer.exe', 'C:\\Windows\\explorer.exe', ''),
             (20, 10, 'control-sii-ventana.exe', ventana, '"%s"' % ventana),
             (30, 20, 'pythonw.exe', carpeta + 'Scripts\\pythonw.exe', '"pythonw.exe" "%s"' % ventana),
             (40, 30, 'pythonw.exe', 'C:\\Python312\\pythonw.exe', '"C:\\Python312\\pythonw.exe" "%s"' % ventana),  # el programa
             (50, 40, 'msedgewebview2.exe', 'C:\\Edge\\msedgewebview2.exe', ''),
             (60, 40, 'EXCEL.EXE', 'C:\\Office\\EXCEL.EXE', '"EXCEL.EXE" "C:\\Datos\\SII_Consolidado.xlsx"'),  # abierto desde el programa
             (80, 40, 'powershell.exe', 'C:\\Windows\\powershell.exe', '-File descargar.ps1'),
             (90, 10, 'cmd.exe', 'C:\\Windows\\cmd.exe', 'cmd /k "%scontrol-sii.exe"' % bin_),  # la consola desde la que se abrió
             (95, 10, 'python.exe', 'C:\\Python312\\python.exe', 'python otro_programa.py')]
    lanza = (70, 40, 'powershell.exe', 'C:\\Windows\\powershell.exe', 'irm | iex')  # quien ha lanzado el instalador
    este = (0, 70, 'powershell.exe', 'C:\\Windows\\powershell.exe', 'iex')
    llama = "(Get-ProcesosControlSII '%s' @('%s', '%scontrol-sii.exe') %%d | Sort-Object) -join ','" % (carpeta, ventana, bin_)
    todos = '; '.join(_procesos(f) + llama % quien for f, quien in [
        (filas + [lanza, este], 40),           # quien lo ha lanzado aún no ha terminado (lo que pasó con la 0.2.58)
        (filas + [este], 40),                  # ya ha terminado
        (filas + [lanza, este], 0),            # sin saber qué programa lo ha pedido
        ([filas[0], filas[5], filas[7], filas[8], lanza, este], 40)])  # el programa ya se ha cerrado; su Excel sigue abierto
    r = _funciones_del_instalador(todos)
    assert r.stdout.split() == ['20,30,40,50,80'] * 3, r.stdout + r.stderr


def test_no_se_toca_control_sii_mientras_algo_use_sus_ejecutables(tmp_path):
    guiones = tmp_path / 'control-sii' / 'Scripts'
    guiones.mkdir(parents=True)
    exe, lanzador = guiones / 'pythonw.exe', tmp_path / 'control-sii-ventana.exe'
    for f in (exe, lanzador):
        shutil.copy(os.path.join(os.environ['SystemRoot'], 'System32', 'cmd.exe'), f)
    mira = "[string](Test-EnUso @{ Carpeta = '%s\\'; Lanzadores = @('%s', '%s') })" % (guiones.parent, lanzador, tmp_path / 'no-existe.exe')

    def en_uso():
        r = _funciones_del_instalador(mira)
        assert r.stdout.strip() in ('True', 'False'), r.stdout + r.stderr
        return r.stdout.strip() == 'True'
    antes = exe.read_bytes()
    assert not en_uso() and exe.read_bytes() == antes  # mirarlo no lo cambia
    for f in (exe, lanzador):  # en marcha
        p = subprocess.Popen([str(f), '/k'], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            assert en_uso(), f
        finally:
            p.communicate(b'exit\r\n', timeout=30)
    import _winapi
    h = _winapi.CreateFile(str(exe), _winapi.GENERIC_READ, 0, 0, _winapi.OPEN_EXISTING, 0, 0)  # o cogido por otro para él solo
    try:
        assert en_uso()
    finally:
        _winapi.CloseHandle(h)
    with open(exe, 'rb'):  # que otro lo lea sin más, como un antivirus, no lo para
        assert not en_uso()
    r = _funciones_del_instalador("[string](Test-EnUso @{ Carpeta = $null; Lanzadores = @() })")  # sin saber dónde está, no estorba
    assert r.stdout.strip() == 'False', r.stdout + r.stderr


def test_antes_de_llamar_a_uv_se_comprueba_que_esta_cerrado():
    instala = PS1[PS1.index('function Install-ControlSII'):PS1.index('function Start-Ventana')]
    espera, mira, uv = (instala.index(x) for x in ('Wait-Cerrado $uv', 'Test-EnUso (Get-Sitio $uv)', "@('tool', 'install'"))
    assert espera < mira < uv and 'if ($habia -and -not $script:Ventana) { Wait-Cerrado $uv }' in instala  # también a mano
    assert "'--link-mode', 'copy')" in instala[uv:instala.index('\n', uv)]  # sin depender de lo que tenga enlazado la caché de uv
    # el programa se abre siempre sin las variables de la actualización
    assert re.findall(r'Start-Process -FilePath (\S+)', PS1) == ['$ruta']
    abre = PS1[PS1.index('function Open-ControlSII'):]
    assert abre.index('Clear-Internas $Internas') < abre.index('Start-Process')


def test_si_falla_se_puede_reintentar():
    """El botón Reintentar vuelve a empezar; «Abrir Control SII» solo sale si la versión que había sigue entera."""
    fallo = PS1[PS1.index('function Show-Fallo'):PS1.index('function Reset-Ventana')]
    assert 'if ($uv -and (Get-VersionInstalada $uv))' in fallo and "Set-Botones 'Reintentar'" in fallo
    bucle = PS1[PS1.index('function Show-Actualizacion'):PS1.index('function Install-ControlSII')]
    orden = ['while ($true) {', 'Wait-Cerrado $uv', 'Install-ControlSII', 'Show-Terminado; return 0', 'if (-not (Show-Fallo $motivo $uv)) { return 1 }', 'Reset-Ventana']
    assert [bucle.index(x) for x in orden] == sorted(bucle.index(x) for x in orden)
