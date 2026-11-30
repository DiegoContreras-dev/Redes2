"""Verifica que firmware, backend y dashboard hablen el mismo protocolo."""
import re, sys
fw = open('src/servicio4/main.cpp').read()
api = open('servicio4/iis/api.ashx').read()
html = open('servicio4/iis/index.html').read()
errs = []
def need(c, m):
    if not c: errs.append(m)

# operaciones y metodos
api_ops = set(re.findall(r'op=="(\w+)"\s*&&\s*method=="(\w+)"', api))
need(("telemetry","POST") in api_ops and ("command","GET") in api_ops, "backend sin telemetry POST / command GET")
for op in re.findall(r'api\("(\w+)"\)', fw):
    need(any(o==op for o,_ in api_ops), f"firmware usa op={op} inexistente en backend")
for op in re.findall(r"request\('(\w+)'", html):
    need(any(o==op for o,_ in api_ops), f"dashboard usa op={op} inexistente en backend")
need("http.POST(" in fw and "http.GET(" in fw, "firmware: metodos HTTP")

# campos de telemetria
names = re.search(r'string\[\] names=\{([^}]*)\}', api).group(1)
names = re.findall(r'"(\w+)"', names)
for n in names:
    need(f'\\"{n}\\":' in fw, f"firmware no envia campo {n}")
    need(f"'{n}'" in html, f"dashboard no muestra campo {n}")
    need(f'id="{n}"' in html, f"dashboard sin elemento id={n}")

# cabecera y clave
need("X-Device-Key" in fw and "X-Device-Key" in api, "cabecera X-Device-Key")
need("X-CSRF-Token" in html and "X-CSRF-Token" in api, "cabecera CSRF")
key = re.search(r'DEVICE_KEY\s*=\s*"([^"]+)"', fw).group(1)
need(key in open('servicio4/iis/web.config').read(), "DEVICE_KEY distinta en web.config")

# respuesta de /data que usa el dashboard
for f in ["datos","ultima","conectado","alarmaSolicitada","segundosRestantes"]:
    need(re.search(rf'\b{f}\b', api) and f"d.{f}" in html, f"campo de data '{f}' no coincide")
# comando: firmware espera "0"/"1"
need('"1":"0"' in api.replace(" ", ""), "backend command no devuelve 1/0")
need('s=="0"||s=="1"' in fw, "firmware no valida 0/1")
# rangos del backend cubren lo que el firmware puede enviar (luz,gas <=1023)
need("1023" in api and "min(" in fw, "rango gas/luz")
print("\n".join("FALLA: "+e for e in errs) or "contrato OK")
sys.exit(1 if errs else 0)
