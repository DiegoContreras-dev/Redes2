#!/usr/bin/env bash
# Conecta a la red del taller, levanta el servidor de la alarma y al salir (Ctrl+C)
# vuelve a la red anterior. Solo Linux (NetworkManager y ufw).
#   bash tools/servidor-alarma.sh
# Variables opcionales: RED (red WiFi), ADMIN_PASSWORD (clave del operador).
tools=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
RED=${RED:-RedesII}
export ADMIN_PASSWORD=${ADMIN_PASSWORD:-taller2026}

wifi=$(nmcli -t -f DEVICE,TYPE device | awk -F: '$2=="wifi"{print $1; exit}')
antes=$(nmcli -g GENERAL.CONNECTION device show "$wifi")
volver() {
  [ -n "$antes" ] && [ "$antes" != "$RED" ] || return
  echo; echo "volviendo a $antes"
  nmcli -w 30 connection up "$antes" >/dev/null && echo OK
}
trap volver EXIT

# --ask pide la clave de la red si no esta guardada
nmcli --ask -w 45 device wifi connect "$RED" || exit 1
ip=$(ip -4 -o addr show "$wifi" | awk '{print $4}' | cut -d/ -f1)

sudo ufw allow from "${ip%.*}.0/24" to any port 8084 proto tcp
echo
echo "Abre http://$ip:8084   usuario: admin   clave: $ADMIN_PASSWORD"
echo "La ESP32 debe tener SERVER_URL = http://$ip:8084"
echo "Ctrl+C para terminar"
echo
xdg-open "http://$ip:8084" >/dev/null 2>&1 &
python3 "$tools/dev_server.py"
