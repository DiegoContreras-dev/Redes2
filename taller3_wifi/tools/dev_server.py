"""Servidor de DESARROLLO para Linux: replica la API de servicio4/iis/api.ashx.
NO reemplaza a IIS (el taller exige IIS en Windows); sirve para probar la ESP32
y el dashboard sin un PC Windows.
Uso: ADMIN_PASSWORD=clave python3 tools/dev_server.py [puerto]   (por defecto 8084)
"""
import json, os, re, secrets, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'servicio4', 'iis')
CFG = open(os.path.join(ROOT, 'web.config')).read()
DEVICE_KEY = re.search(r'key="DeviceKey" value="([^"]+)"', CFG).group(1)
ADMIN_USER = re.search(r'key="AdminUser" value="([^"]+)"', CFG).group(1)
ADMIN_PASS = os.environ.get('ADMIN_PASSWORD') or sys.exit('Define ADMIN_PASSWORD=...')
state = {'readings': None, 'received': 0.0, 'alarm_until': 0.0}
sessions, fails, locked = {}, {}, {}   # sid -> {csrf, t}

def fresh(): return time.time() - state['received'] < 90
def alarm(): return fresh() and state['alarm_until'] > time.time()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ctype='application/json; charset=utf-8', extra=()):
        data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code); self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-store'); self.send_header('Content-Length', str(len(data)))
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.wfile.write(data)
    def sess(self):
        c = SimpleCookie(self.headers.get('Cookie', '')); sid = c['sid'].value if 'sid' in c else None
        s = sessions.get(sid)
        if s and time.time() - s['t'] > 1200: sessions.pop(sid, None); s = None
        if s: s['t'] = time.time()
        return sid, s
    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > 8192: raise ValueError
        d = json.loads(self.rfile.read(n) or b'null')
        if not isinstance(d, dict): raise ValueError
        return d
    def device(self): return self.headers.get('X-Device-Key') == DEVICE_KEY
    def do_GET(self): self.route('GET')
    def do_POST(self): self.route('POST')
    def route(self, m):
        path, _, q = self.path.partition('?')
        if path in ('/', '/index.html') and m == 'GET':
            return self.send(200, open(os.path.join(ROOT, 'index.html'), 'rb').read(), 'text/html; charset=utf-8')
        if path != '/api.ashx': return self.send(404, {'error': 'No encontrado'})
        op = dict(p.split('=', 1) for p in q.split('&') if '=' in p).get('op', 'data')
        try:
            if op == 'data' and m == 'GET':
                rem = int(-(-(state['alarm_until'] - time.time()) // 1)) if alarm() else 0
                return self.send(200, {'datos': state['readings'], 'conectado': fresh(), 'alarmaSolicitada': alarm(),
                    'segundosRestantes': rem, 'ultima': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(state['received'])) if state['received'] else None})
            if op == 'login' and m == 'POST':
                b = self.body(); ip = self.client_address[0]
                if locked.get(ip, 0) > time.time(): return self.send(429, {'error': 'Demasiados intentos. Espera un minuto.'})
                if not (secrets.compare_digest(str(b.get('usuario', '')), ADMIN_USER) & secrets.compare_digest(str(b.get('clave', '')), ADMIN_PASS)):
                    fails[ip] = fails.get(ip, 0) + 1
                    if fails[ip] >= 5: locked[ip] = time.time() + 60; fails[ip] = 0
                    return self.send(401, {'error': 'Usuario o clave incorrectos.'})
                fails.pop(ip, None); sid = secrets.token_hex(16); csrf = secrets.token_hex(16)
                sessions[sid] = {'csrf': csrf, 't': time.time()}
                return self.send(200, {'csrf': csrf}, extra=[('Set-Cookie', f'sid={sid}; HttpOnly; SameSite=Strict; Path=/')])
            sid, s = self.sess()
            if op == 'logout' and m == 'POST':
                if not s or self.headers.get('X-CSRF-Token') != s['csrf']: return self.send(403, {'error': 'Sesion no autorizada.'})
                sessions.pop(sid, None); return self.send(200, {'ok': True})
            if op == 'alarm' and m == 'POST':
                if not s: return self.send(401, {'error': 'Inicia sesion como administrador.'})
                if self.headers.get('X-CSRF-Token') != s['csrf']: return self.send(403, {'error': 'Sesion invalida. Inicia sesion nuevamente.'})
                b = self.body()
                if not isinstance(b.get('activa'), bool): raise ValueError
                if b['activa'] and not fresh(): return self.send(409, {'error': 'No hay mediciones recientes de la ESP32.'})
                state['alarm_until'] = time.time() + 60 if b['activa'] else 0.0
                return self.send(200, {'ok': True})
            if op == 'command' and m == 'GET':
                if not self.device(): return self.send(403, {'error': 'Dispositivo no autorizado.'})
                return self.send(200, '1' if alarm() else '0', 'text/plain')
            if op == 'telemetry' and m == 'POST':
                if not self.device(): return self.send(403, {'error': 'Dispositivo no autorizado.'})
                b = self.body(); clean = {}
                for k, lo, hi in (('temperatura', -40, 80), ('humedad', 0, 100), ('luz', 0, 1023), ('gas', 0, 1023)):
                    if k not in b: raise ValueError
                    v = b[k]
                    if v is not None:
                        if isinstance(v, (bool, str)) or not lo <= v <= hi: raise ValueError
                    clean[k] = v
                state['readings'], state['received'] = clean, time.time()
                return self.send(200, {'ok': True})
            return self.send(405, {'error': 'Ruta o metodo no permitido.'})
        except (ValueError, TypeError, json.JSONDecodeError):
            return self.send(400, {'error': 'Datos invalidos.'})

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8084
    print(f'Servidor de desarrollo en http://0.0.0.0:{port}  (usuario {ADMIN_USER})')
    ThreadingHTTPServer(('0.0.0.0', port), H).serve_forever()
