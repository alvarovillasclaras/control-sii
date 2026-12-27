"""El motor de descarga (motor/descargar.ps1) cuando no se abre la conexión segura con la AEAT: firma de prueba con la
clave, una sola repetición por sociedad y, con dos sociedades seguidas, descarga detenida.

Nada sale de este ordenador ni toca el almacén de certificados de Windows: la «AEAT» es un servidor falso en 127.0.0.1
que corta cada conexión segura con una alerta TLS, y el certificado es uno de prueba que solo vive en memoria."""
import json
import os
import shutil
import socket
import subprocess
import sys
import threading

import pytest

from conftest import RAIZ, cif

MOTOR = os.path.join(RAIZ, 'src', 'controlsii', 'motor', 'descargar.ps1')
pytestmark = pytest.mark.skipif(not shutil.which('powershell'), reason='solo en Windows')

# certificado autofirmado con la clave en memoria (CertificateRequest: .NET Framework 4.7.2 o posterior)
CERT_EN_MEMORIA = ("$rsa = New-Object Security.Cryptography.RSACng(2048);"
                   " $pet = New-Object Security.Cryptography.X509Certificates.CertificateRequest('CN=Prueba Control SII',"
                   " $rsa, [Security.Cryptography.HashAlgorithmName]::SHA256,"
                   " [Security.Cryptography.RSASignaturePadding]::Pkcs1);"
                   " $cert = $pet.CreateSelfSigned((Get-Date).AddDays(-1), (Get-Date).AddDays(30));")


def _powershell(codigo, timeout=120):
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false); ' + codigo],
                       capture_output=True, timeout=timeout)
    return r.stdout.decode('utf-8', 'replace').strip(), r.stderr.decode('utf-8', 'replace')


def _funciones(codigo):
    """Carga solo las funciones del motor (sin descargar nada) y ejecuta el código dado."""
    return _powershell("$e=$null; $a=[System.Management.Automation.Language.Parser]::ParseFile('%s',[ref]$null,[ref]$e);"
                       " foreach ($f in $a.FindAll({ $args[0] -is [System.Management.Automation.Language.FunctionDefinitionAst] },"
                       " $false)) { iex $f.Extent.Text }; %s" % (MOTOR.replace("'", "''"), codigo))


def test_el_motor_va_con_bom():
    """Sin BOM, PowerShell 5.1 lee mal las tildes de los textos que el motor deja para la pantalla."""
    assert open(MOTOR, 'rb').read(3) == b'\xef\xbb\xbf'


def test_los_avisos_de_los_libros_se_suman_a_los_que_ya_hay():
    """Los avisos de los libros de una sociedad se suman a los que ya tenga (proveedores, censo). Con «=» se perdían, y
    la sociedad salía «con avisos» sin decir por qué."""
    with open(MOTOR, encoding='utf-8-sig') as f:
        texto = f.read()
    assert '$item.errores += @($inf.errores' in texto and '$item.errores = @(' not in texto


def test_reconoce_el_fallo_de_la_conexion_segura():
    salida, err = _funciones(
        "$tls = New-Object Net.WebException('x', [Net.WebExceptionStatus]::SecureChannelFailure);"
        " $envuelto = New-Object Management.Automation.MethodInvocationException('m', $tls);"
        " $auth = New-Object Security.Authentication.AuthenticationException('a');"
        " $red = New-Object Net.WebException('x', [Net.WebExceptionStatus]::ConnectFailure);"
        " @((Test-FalloTls $tls), (Test-FalloTls $envuelto), (Test-FalloTls $auth), (Test-FalloTls $red),"
        " (Test-FalloTls (New-Object Exception('x')))) -join ','")
    assert salida == 'True,True,True,False,False', salida + err


def test_firma_de_prueba():
    salida, err = _funciones(
        CERT_EN_MEMORIA +
        " $bien = Test-Firma $cert 60;"
        " $sin = Test-Firma ([Security.Cryptography.X509Certificates.X509Certificate2]::new($cert.RawData)) 60;"
        # una firma que tarda: si no, en un ordenador rápido termina antes de mirar si ha terminado
        " $lenta = ${function:Test-Firma}.ToString().Replace('param($c)', 'param($c) Start-Sleep 5');"
        " if ($lenta -notmatch 'Start-Sleep 5') { throw 'Test-Firma ha cambiado' };"
        " ${function:Test-Firma} = [scriptblock]::Create($lenta); $espera = Test-Firma $cert 0;"
        " @{ bien = $bien; sin = $sin; espera = $espera; pendiente = $FirmaPendiente } | ConvertTo-Json -Compress")
    d = json.loads(salida or '{}')
    assert d.get('bien', {}).get('resultado') == 'ok' and d['bien']['proveedor'], salida + err
    assert d['sin']['resultado'] == 'fallo' and 'clave privada' in d['sin']['msg']  # solo la parte pública
    assert d['espera']['resultado'] == 'sin respuesta' and d['pendiente'] is True  # no espera más de lo dicho


def test_el_detalle_de_windows_trae_su_codigo():
    salida, err = _funciones(CERT_EN_MEMORIA + " Get-DetalleTls $cert 'https://127.0.0.1:1/ws'")
    assert salida.startswith('0x0000274D'), salida + err  # 10061: nadie escucha en ese puerto


class AeatFalsa:
    """Escucha en 127.0.0.1 y a cada conexión le contesta con una alerta TLS («handshake failure»), como un servidor
    con el que no se puede abrir la conexión segura. Cuenta las conexiones."""
    ALERTA = bytes([0x15, 0x03, 0x03, 0x00, 0x02, 0x02, 0x28])

    def __init__(self):
        self.s = socket.socket()
        self.s.bind(('127.0.0.1', 0))
        self.s.listen(16)
        self.puerto = self.s.getsockname()[1]
        self.conexiones = 0
        threading.Thread(target=self._servir, daemon=True).start()

    def _servir(self):
        while True:
            try:
                c, _ = self.s.accept()
            except OSError:
                return
            self.conexiones += 1
            try:
                c.settimeout(5)
                c.recv(4096)  # el saludo del cliente
                c.sendall(self.ALERTA)
            except OSError:
                pass
            finally:
                c.close()

    def cerrar(self):
        self.s.close()


def test_sin_conexion_segura_para_a_las_dos_sociedades(tmp_path):
    pfx = tmp_path / 'prueba.pfx'
    _powershell(CERT_EN_MEMORIA + " [IO.File]::WriteAllBytes('%s', $cert.Export('Pfx', ''))" % str(pfx).replace("'", "''"))
    assert pfx.exists()
    base = tmp_path / 'descargas'
    (base / '00. CONSOLIDADO').mkdir(parents=True)
    socs = [(cif('B', '0000001'), 'EMPRESA UNO, S.L.', '01. UNO'), (cif('B', '0000002'), 'EMPRESA DOS, S.L.', '02. DOS'),
            (cif('B', '0000003'), 'EMPRESA TRES, S.L.', '03. TRES')]
    with open(base / '00. CONSOLIDADO' / 'SII_Sociedades.csv', 'w', encoding='utf-8-sig', newline='') as f:
        f.write('NIF;Nombre;Carpeta\r\n' + ''.join('%s;%s;%s\r\n' % s for s in socs))
    cfg = tmp_path / 'config.json'
    cfg.write_text(json.dumps({'desde': '2026-11', 'meses_proveedores': 1,
                               'rutas': {'descargas_aeat': str(base), 'logs': str(tmp_path / 'logs')}}), encoding='utf-8')
    aeat = AeatFalsa()
    try:
        env = dict(os.environ, SII_CONFIG=str(cfg), LOCALAPPDATA=str(tmp_path / 'local'), PYTHONIOENCODING='utf-8',
                   CONTROLSII_SEDE_PRUEBA='https://127.0.0.1:%d/' % aeat.puerto, CONTROLSII_CERT_PRUEBA=str(pfx))
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', MOTOR,
                            '-Python', sys.executable, '-Hoy', '2026-12-21', '-Eventos'],
                           capture_output=True, timeout=300, env=env)
    finally:
        aeat.cerrar()
    salida = r.stdout.decode('utf-8', 'replace')
    eventos = [json.loads(linea[2:]) for linea in salida.splitlines() if linea.startswith('@@')]
    res = json.loads((tmp_path / 'logs' / 'ultimo_resultado.json').read_text(encoding='utf-8-sig'))
    assert r.returncode == 1, salida
    assert [s['estado'] for s in res['sociedades']] == ['SIN CONEXION', 'SIN CONEXION', 'NO DESCARGADA']
    assert res['detenida'] == {'seguidas': 2, 'restantes': 1}
    assert res['error_general'] == ('Descarga detenida: no se abre la conexión segura con la AEAT (2 sociedades '
                                    'seguidas), así que no se ha seguido con la que faltaba; sus periodos siguen pendientes.')
    assert res['firma']['resultado'] == 'ok' and res['firma']['nif'] == socs[0][0] and res['firma']['proveedor']
    assert 'Detalle de Windows: 0x' in res['sociedades'][0]['errores'][0]
    assert res['consolidado'] == 'Sin cambios'
    # la firma de prueba, una vez; y en la ventana, solo las dos sociedades que se han intentado
    assert [e['fase'] for e in eventos if e.get('fase') == 'firma'] == ['firma']
    assert [(e['nif'], e['estado']) for e in eventos if e['tipo'] == 'fin_sociedad'] == [
        (socs[0][0], 'SIN CONEXION'), (socs[1][0], 'SIN CONEXION')]
    # por sociedad: el censo, su repetición y el detalle de Windows (sin proveedores ni libros)
    assert aeat.conexiones <= 8, aeat.conexiones
    registro = open(res['log'], encoding='utf-8-sig').read()
    assert 'Firma de prueba: ok' in registro and 'DESCARGA DETENIDA' in registro
    # no se ha tocado nada de las sociedades: ni ficheros ni control de descargas
    assert sorted(os.listdir(base)) == ['00. CONSOLIDADO']
