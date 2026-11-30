# Cómo ejecutar el proyecto (Linux y Windows)

Guía de comandos para compilar, cargar y probar el Taller WiFi. Todos los comandos se ejecutan desde la carpeta `taller3_wifi/`, salvo que se indique otra cosa.

## 1. Requisitos

| Herramienta | Para qué | Linux | Windows |
|---|---|---|---|
| Python 3 | Servidor de desarrollo y pruebas | `python3 --version` | `python --version` |
| PlatformIO Core | Compilar y cargar la ESP32 | `pip install platformio` | `pip install platformio` |
| Cable USB de datos | Conectar la ESP32 | - | - |
| Node.js (opcional) | Prueba de dashboards en `check.sh` | `node --version` | `node --version` |
| .NET SDK (opcional) | Compilar el backend en `check.sh` | `dotnet --version` | `dotnet --version` |
| IIS con ASP.NET 4.8 | Servidor final del servicio 4 | No existe | Ver `servicio4/iis/README.md` |

Comprobar PlatformIO: `pio --version`.

## 2. Configuración antes de cargar el firmware

Los valores están al inicio de cada programa en `src/`:

| Qué | Dónde | Valor de entrega |
|---|---|---|
| Red WiFi (servicios 3 y 4) | `SSID` y `PASSWORD` en `src/servicio3/main.cpp` y `src/servicio4/main.cpp` | `TallerRedesII` / `TallerII2026` |
| Servidor (servicio 4) | `SERVER_URL` en `src/servicio4/main.cpp` | `http://IP_DEL_PC:8084` |
| Intervalo de envío (servicio 4) | `POST_INTERVAL_MS` en `src/servicio4/main.cpp` | `30000` (el enunciado pide 30 s; hoy 5000) |

La IP del PC servidor se obtiene con `ip -4 addr` (Linux) o `ipconfig` (Windows). El PC y la ESP32 deben estar en la misma red.

Después de editar `src/servicio4/main.cpp`, copiar el archivo a `servicio4/servicio4/servicio4.ino` para mantener ambas copias idénticas:

- Linux: `cp src/servicio4/main.cpp servicio4/servicio4/servicio4.ino`
- Windows (PowerShell): `Copy-Item src\servicio4\main.cpp servicio4\servicio4\servicio4.ino`

## 3. Compilar y cargar la ESP32

Los entornos disponibles son `servicio2`, `servicio3`, `servicio4` y `prueba_rele`. Los comandos son iguales en Linux y Windows.

```
pio run -e servicio4                 # compila
pio run -e servicio4 -t upload       # compila y carga a la ESP32
pio device monitor -b 115200         # monitor serial (salir con Ctrl+C)
```

Si hay varias placas o no se detecta el puerto: `pio device list` y luego
`pio run -e servicio4 -t upload --upload-port PUERTO`

- Linux: el puerto es `/dev/ttyUSB0` o `/dev/ttyACM0`.
- Windows: el puerto es `COM3`, `COM4`, etc. (Administrador de dispositivos).

Si en Linux falla por permisos del puerto, agregar el usuario al grupo del puerto y volver a iniciar sesión:
`sudo usermod -aG uucp $USER` (Arch/CachyOS) o `sudo usermod -aG dialout $USER` (Debian/Ubuntu).

### Qué hace cada entorno

| Entorno | Función | Cómo probarlo |
|---|---|---|
| `servicio2` | ESP32 como access point y servidor web | Conectarse a la red `TallerWiFi-ESP32` y abrir `http://192.168.4.1` |
| `servicio3` | ESP32 como servidor web en el AP externo | Ver la IP en el monitor serial y abrirla en el navegador |
| `servicio4` | ESP32 que envía lecturas a IIS y controla la alarma | Dashboard del servidor en el puerto 8084 |
| `prueba_rele` | Prueba de polaridad del relé (sin carga conectada) | En el monitor serial escribir `ON`, `OFF`, `HIGH`, `LOW` o `STATUS` |

## 4. Servidor del servicio 4

### Opción A: IIS en Windows (entrega)

Seguir la guía completa en `servicio4/iis/README.md`: instalar IIS con ASP.NET 4.8, copiar los tres archivos de `servicio4/iis/`, crear el sitio en el puerto 8084 y abrir el firewall.

### Opción B: servidor de desarrollo (pruebas sin IIS)

No reemplaza a IIS; replica la misma API para probar la ESP32 y el dashboard.

Linux:
```
ADMIN_PASSWORD=taller2026 python3 tools/dev_server.py
```

Windows (PowerShell):
```
$env:ADMIN_PASSWORD="taller2026"; python tools\dev_server.py
```

Windows (cmd):
```
set ADMIN_PASSWORD=taller2026
python tools\dev_server.py
```

El servidor queda en `http://localhost:8084`. Usuario del operador: `admin`. Se detiene con `Ctrl+C`. Para usar otro puerto: agregar el número al final (`python3 tools/dev_server.py 9000`).

En Linux, si hay firewall, abrir el puerto: `sudo ufw allow 8084/tcp`.

## 5. Pruebas

### Pruebas de la API (servidor de desarrollo o IIS)

Con el servidor en marcha, en otra terminal:

```
python3 tools/api_test.py http://localhost:8084 MiClave      # Linux
python tools\api_test.py http://localhost:8084 MiClave       # Windows
```

Ejecuta 21 escenarios y debe terminar en `TODO OK`. La última prueba bloquea el login 60 s a propósito.

### Verificación completa del repositorio

```
bash tools/check.sh
```

En Windows requiere Git Bash o WSL. Comprueba copias idénticas de los programas, `web.config`, JavaScript del dashboard, contrato entre firmware, backend y dashboard, compilación del backend (si hay `dotnet`) y compilación de los cuatro entornos de la ESP32. Debe terminar en `TODO OK`.

## 6. Orden de arranque recomendado (servicio 4)

1. Conectar el PC servidor y la ESP32 a la misma red WiFi.
2. Iniciar el servidor (IIS, o el servidor de desarrollo con la sección 4).
3. Comprobar el servidor: abrir `http://localhost:8084/api.ashx?op=data`; debe mostrar JSON.
4. Editar `SSID`, `PASSWORD` y `SERVER_URL` en `src/servicio4/main.cpp` (sección 2).
5. Conectar la ESP32 por USB y cargar: `pio run -e servicio4 -t upload`.
6. Abrir el monitor serial: `pio device monitor -b 115200`. Debe aparecer `POST lecturas: HTTP 200`.
7. Abrir el dashboard en `http://IP_DEL_PC:8084`; deben aparecer las lecturas y los gráficos.
8. Entrar al acceso de administrador (usuario `admin`) y probar la alarma, con la carga del relé desconectada hasta confirmar la polaridad con `prueba_rele`.

## 7. Alternativa con Arduino IDE

Abrir `servicio2/servicio2/servicio2.ino`, `servicio3/servicio3/servicio3.ino` o `servicio4/servicio4/servicio4.ino`. Placa: ESP32 Dev Module. Bibliotecas: DHT sensor library (Adafruit), Adafruit Unified Sensor y hd44780 (Bill Perry). Velocidad del monitor serial: 115200.

## 8. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `pio: command not found` | PlatformIO no está en el PATH | Reabrir la terminal; en Linux agregar `~/.local/bin` al PATH |
| No aparece el puerto serial | Cable solo de carga o sin permisos | Usar un cable de datos y revisar el grupo del puerto (sección 3) |
| La carga falla a mitad | El monitor serial usa el puerto | Cerrar el monitor antes de cargar |
| `POST lecturas: HTTP -1` | La ESP32 no llega al servidor | Revisar la IP en `SERVER_URL`, la red y el firewall del puerto 8084 |
| `HTTP 403` | La clave de dispositivo no coincide | `DEVICE_KEY` del firmware debe ser igual a `DeviceKey` en `web.config` |
| El login responde 503 | `AdminPassword` sin configurar en IIS | Cambiar `CAMBIAR-CLAVE-ADMIN` en `web.config` |
| El login responde 429 | Demasiados intentos fallidos | Esperar 60 s |
| La ESP32 no se conecta al WiFi | La red es de 5 GHz o la clave es incorrecta | Usar una red de 2.4 GHz y revisar `SSID` y `PASSWORD` |
