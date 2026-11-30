#!/usr/bin/env bash
# Chequeos automaticos del taller3_wifi. Uso: tools/check.sh
# Sale con codigo != 0 si algo falla. Correr antes de cada commit.
cd "$(dirname "$0")/.." || exit 1
fail=0
step() { printf '\n== %s\n' "$1"; }
bad()  { echo "FALLA: $1"; fail=1; }

step "Copias .ino y .cpp identicas"
cmp -s src/prueba_rele/main.cpp servicio4/prueba_rele/prueba_rele.ino && echo "prueba_rele OK" || bad "prueba_rele: .ino y main.cpp difieren"
for n in 2 3 4; do
  [ -f servicio$n/servicio$n/servicio$n.ino ] || { bad "falta servicio$n/servicio$n/servicio$n.ino"; continue; }
  cmp -s src/servicio$n/main.cpp servicio$n/servicio$n/servicio$n.ino && echo "servicio$n OK" || bad "servicio$n: .ino y main.cpp difieren"
done

step "web.config es XML valido y la clave coincide con el firmware"
python3 -I - <<'PY' || fail=1
import re,sys,xml.dom.minidom as m
x=open('servicio4/iis/web.config').read(); m.parseString(x)
k=re.search(r'key="DeviceKey" value="([^"]+)"',x).group(1)
f=open('src/servicio4/main.cpp').read()
assert k in f, "DeviceKey de web.config no esta en el firmware"
print("OK")
PY

step "JavaScript del dashboard (sintaxis)"
if command -v node >/dev/null; then
  python3 -I -c "
import re;s=open('servicio4/iis/index.html').read()
open('/tmp/_s4.js','w').write('\n'.join(re.findall(r'<script>(.*?)</script>',s,re.S)))"
  node --check /tmp/_s4.js && echo OK || bad "JS de index.html"
else echo "node no disponible: omitido"; fi

step "Contrato firmware / backend / dashboard"
python3 -I tools/contract.py || fail=1

step "Dashboards con datos simulados"
node tools/dashboard.test.js || fail=1

step "Backend C# (api.ashx) compila contra .NET Framework 4.8"
if command -v dotnet >/dev/null; then
  sed '1,2d' servicio4/iis/api.ashx > tools/apicheck/Api.cs
  dotnet build tools/apicheck -nologo -v q 2>&1 | tail -4
  [ "${PIPESTATUS[0]}" = 0 ] || bad "compilacion de api.ashx"
else echo "dotnet no disponible: omitido"; fi

step "Compilacion PlatformIO"
pio run -e servicio2 -e servicio3 -e servicio4 -e prueba_rele 2>&1 | tail -6
[ "${PIPESTATUS[0]}" = 0 ] || bad "compilacion"

echo; [ $fail = 0 ] && echo "TODO OK" || echo "HAY FALLAS"
exit $fail
