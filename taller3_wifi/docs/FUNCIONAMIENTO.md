# Cómo funciona el taller WiFi (Servicio 4)

Documento de apoyo para entender el sistema completo, explicarlo en la presentación y replicarlo.

## 1. Visión general

```
ESP32 --POST telemetry (cada 5 s)--> servidor <--GET data (cada 2 s)-- navegador (público)
ESP32 <--GET command (cada 1 s)-----   |       <--POST login / alarm -- operador (con clave)
                                       |
                  guarda en memoria: última lectura, orden de alarma, sesiones
```

Tres piezas: la ESP32 (mide y ejecuta la alarma), el servidor (guarda datos y recibe órdenes) y el navegador (muestra datos y permite activar la alarma).

## 2. La ESP32

La ESP32 es un microcontrolador con WiFi. Ejecuta un solo programa (el firmware) en un bucle continuo. En el servicio 4:

1. **Mide sensores** cada 2 s:
   - DHT22: temperatura y humedad (GPIO4).
   - Fotorresistencia LDR: luz (GPIO34).
   - MQ-5: gas (GPIO35, con divisor de voltaje; el programa corrige la escala).
   - Los pines analógicos entregan 0 a 4095, que se reescala a 0 a 1023.
   - Muestra los valores en el LCD por I2C (SDA GPIO21, SCL GPIO22).
2. **Se conecta al WiFi** como cliente (modo estación) con `SSID` y `PASSWORD`. Si pierde la red reintenta cada 10 s.
3. **Envía lecturas** cada `POST_INTERVAL_MS` (hoy 5 s) con un `POST` HTTP al servidor. El cuerpo es JSON con las cuatro lecturas y la cabecera `X-Device-Key` lleva la clave secreta del dispositivo.
4. **Consulta la alarma** cada 1 s con un `GET`. Si el servidor responde `1`, pone GPIO25 en nivel activo y el relé cierra el circuito de la alarma. Si responde `0`, la apaga.

La ESP32 siempre inicia la comunicación: el servidor nunca la llama. Por eso funciona detrás de cualquier red sin abrir puertos en ella.

Seguros de la alarma:
- Arranca apagada.
- Si pierde el WiFi, se apaga.
- Si pasan 5 s sin una respuesta válida del servidor, se apaga.
- Una orden de encendido vence a los 60 s en el servidor.

## 3. IIS

IIS (Internet Information Services) es el servidor web de Windows. Espera peticiones HTTP en un puerto (aquí el 8084) y responde:

- Para `index.html` entrega el archivo tal cual (el dashboard).
- Para `api.ashx` lo pasa a ASP.NET, que ejecuta el código C# del archivo y devuelve el resultado (la API).
- `web.config` contiene la configuración: clave del dispositivo, usuario y clave del operador, y ajustes de sesión.

Un sitio IIS se define con tres cosas: una carpeta física, un puerto y un grupo de aplicaciones (el proceso que ejecuta el código). Además el firewall de Windows debe permitir ese puerto.

La guía de instalación paso a paso está en `servicio4/iis/README.md`.

## 4. La API (`servicio4/iis/api.ashx`)

| Método | Ruta | Quién | Función |
|---|---|---|---|
| GET | `api.ashx?op=data` | Público | Últimas lecturas, si son recientes (menos de 90 s) y estado de la alarma |
| POST | `api.ashx?op=telemetry` | ESP32 (clave) | Recibe y valida las lecturas |
| GET | `api.ashx?op=command` | ESP32 (clave) | Devuelve `1` si debe sonar la alarma, `0` si no |
| POST | `api.ashx?op=login` | Operador | Inicia sesión; 5 fallos bloquean 60 s |
| POST | `api.ashx?op=alarm` | Operador con sesión | Activa o desactiva la alarma (máximo 60 s) |
| POST | `api.ashx?op=logout` | Operador | Cierra sesión |

Seguridad: el dispositivo se identifica con `X-Device-Key`; el operador con sesión y token CSRF; un visitante solo puede ver datos. El estado vive en memoria: al reiniciar el servidor se pierde y la alarma queda apagada.

## 5. El dashboard (`servicio4/iis/index.html`)

Consulta `data` cada 2 s, muestra una tarjeta por variable con su gráfico de las últimas 120 muestras, avisa si el gas supera 600 y ofrece el acceso de administrador para activar o desactivar la alarma.

## 6. Mapa de carpetas

| Ruta | Contenido |
|---|---|
| `platformio.ini` | Entornos de compilación: servicio2, servicio3, servicio4, prueba_rele |
| `src/` | Programas de la ESP32 para PlatformIO (la copia que se compila) |
| `servicio2/`, `servicio3/` | Sketch `.ino` para Arduino IDE y README de cada servicio |
| `servicio4/servicio4/` | Sketch `.ino` del servicio 4 (copia exacta de `src/servicio4/main.cpp`) |
| `servicio4/prueba_rele/` | Prueba independiente de la polaridad del relé |
| `servicio4/iis/` | Sitio para IIS: `index.html`, `api.ashx`, `web.config` y su guía |
| `servicio1/web`, `web2` | Dos sitios IIS de prueba (puertos 8081 y 8082) |
| `docs/` | Enunciado, informe, esta guía y notas de diseño del servicio 4 |
| `tools/` | Pruebas automáticas y servidor de desarrollo para Linux |

Las carpetas duplicadas (`src/` frente a `servicio*/servicio*/`) existen porque Arduino IDE exige un `.ino` dentro de una carpeta con su mismo nombre, y PlatformIO usa `src/`. `tools/check.sh` verifica que ambas copias sean idénticas.

## 7. Herramientas de prueba (`tools/`)

- `check.sh`: copias idénticas, `web.config` válido, JavaScript del dashboard, contrato firmware-backend-dashboard, compilación del backend contra .NET 4.8 y compilación de los cuatro programas de la ESP32.
- `dev_server.py`: servidor de desarrollo para Linux que replica la API. No reemplaza a IIS; sirve para probar la ESP32 sin Windows.
- `api_test.py`: 21 escenarios de la API. Sirve contra el servidor de desarrollo y contra IIS.

## 8. Cambios necesarios para la entrega

1. **Red:** `SSID` y `PASSWORD` del firmware deben ser `TallerRedesII` y `TallerII2026`. Durante las pruebas con hotspot se cambiaron temporalmente y no están en el repositorio.
2. **Servidor:** `SERVER_URL` debe apuntar a la IP del PC con IIS y el puerto 8084 (`http://IP:8084`).
3. **Intervalo:** `POST_INTERVAL_MS` está en 5000. El enunciado pide 30 segundos: poner 30000 o fijar `build_flags = -DPOST_INTERVAL_MS=30000` en `platformio.ini`.
4. **IIS:** montar el sitio en un Windows (ver `servicio4/iis/README.md`) y cambiar `AdminPassword` en `web.config`.
5. **Informe:** completar las marcas `[PENDIENTE]` de `docs/INFORME.md` con capturas y mediciones.

## 9. Estado de las pruebas

| Prueba | Estado |
|---|---|
| Compilación de los cuatro programas de la ESP32 | Verificada |
| Backend C# compila contra .NET Framework 4.8 | Verificada |
| API completa (21 escenarios) contra el servidor de desarrollo | Verificada |
| ESP32 en hardware: WiFi, sensores y envío con el servidor de desarrollo | Verificada (HTTP 200 cada 5 s) |
| Backend `api.ashx` ejecutándose en IIS | Pendiente |
| Alarma: clic del relé y sonido desde el dashboard | Pendiente |
| Servicios 2 y 3 en la placa | Pendiente |
| Fuente autónoma de 8 V a 5 V y consumo | Pendiente |
