"""Prueba la API (servidor de desarrollo o IIS) con los escenarios de VALIDACION.
Uso: python3 tools/api_test.py http://localhost:18084 CLAVE_ADMIN   (el 429 bloquea 60 s al final)"""
import json, re, sys, urllib.request, urllib.error
base, pw = sys.argv[1].rstrip('/'), sys.argv[2]
key = re.search(r'key="DeviceKey" value="([^"]+)"', open('servicio4/iis/web.config').read()).group(1)
bad = []
def call(method, op, body=None, headers=None):
    h = dict(headers or {}); data = None
    if body is not None: data = json.dumps(body).encode(); h['Content-Type'] = 'application/json'
    r = urllib.request.Request(f'{base}/api.ashx?op={op}', data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=5) as x: return x.status, x.read().decode(), x.headers
    except urllib.error.HTTPError as e: return e.code, e.read().decode(), e.headers
def expect(name, got, want):
    ok = got == want; print(('OK    ' if ok else 'FALLA ') + f'{name}: {got} (esperado {want})')
    if not ok: bad.append(name)
tele = {"temperatura": 24.5, "humedad": 50, "luz": 300, "gas": 700}
D = {'X-Device-Key': key}
expect('GET data', call('GET', 'data')[0], 200)
expect('POST alarm sin sesion', call('POST', 'alarm', {"activa": True})[0], 401)
expect('POST telemetry sin clave', call('POST', 'telemetry', tele)[0], 403)
expect('GET command sin clave', call('GET', 'command')[0], 403)
expect('POST logout sin sesion', call('POST', 'logout', {})[0], 403)
expect('GET alarm no permitido', call('GET', 'alarm')[0], 405)
expect('telemetry fuera de rango', call('POST', 'telemetry', {**tele, "gas": 5000}, D)[0], 400)
expect('command sin datos recientes', call('GET', 'command', headers=D)[1], '0')
c, b, h = call('POST', 'login', {"usuario": "admin", "clave": pw})
expect('login correcto', c, 200); csrf = json.loads(b)['csrf']; cookie = h['Set-Cookie'].split(';')[0]
S = {'Cookie': cookie, 'X-CSRF-Token': csrf}
expect('alarma ON sin mediciones recientes', call('POST', 'alarm', {"activa": True}, S)[0], 409)
expect('POST telemetry valido', call('POST', 'telemetry', tele, D)[0], 200)
expect('telemetry con null', call('POST', 'telemetry', {**tele, "temperatura": None}, D)[0], 200)
expect('alarma ON con CSRF malo', call('POST', 'alarm', {"activa": True}, {'Cookie': cookie, 'X-CSRF-Token': 'x'})[0], 403)
expect('alarma ON', call('POST', 'alarm', {"activa": True}, S)[0], 200)
expect('command = 1', call('GET', 'command', headers=D)[1].strip(), '1')
d = json.loads(call('GET', 'data')[1]); expect('data refleja alarma', (d['alarmaSolicitada'], d['conectado'], d['datos']['gas']), (True, True, 700))
expect('alarma OFF', call('POST', 'alarm', {"activa": False}, S)[0], 200)
expect('command = 0', call('GET', 'command', headers=D)[1].strip(), '0')
expect('logout', call('POST', 'logout', {}, S)[0], 200)
expect('alarma tras logout', call('POST', 'alarm', {"activa": True}, S)[0], 401)
codes = [call('POST', 'login', {"usuario": "admin", "clave": "mala"})[0] for _ in range(6)]
expect('5 fallos 401 y luego 429', codes, [401, 401, 401, 401, 401, 429])
print('\nTODO OK' if not bad else f'\nFALLAS: {bad}'); sys.exit(1 if bad else 0)
