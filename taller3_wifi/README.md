# Taller WiFi

Se usa taller3_wifi para distinguir este trabajo del taller3 existente de Bluetooth.

## Servicios
1. Access point externo y sitios web IIS.
2. ESP32 como access point y servidor web, sensores y LCD I2C.
3. ESP32 como servidor web conectado a un access point externo.
4. IIS publica mediciones del ESP32 periodicamente (el enunciado pide 30 s; el firmware usa POST_INTERVAL_MS, hoy 5 s), con alarma remota y acceso privilegiado.

## Servicio 1
El archivo servicio1/web/index.html permite probar IIS desde otros equipos de la red.
Configurar un sitio IIS con esta carpeta como ruta física, HTTP, dirección IP no asignada y puerto 8081, sin nombre de host.
Desde otro equipo conectado al mismo AP: http://IP_DEL_PC:8081
Segundo sitio: servicio1/web2 en el puerto 8082 (http://IP_DEL_PC:8082). Para mas sitios, crear otras carpetas y usar puertos distintos.
La red del AP debe publicarse como TallerRedesII, clave TallerII2026 (el AP actual publica RedesII / RedesdII2026; cambiarlo en 10.0.0.1, usuario admin).
El sitio es una prueba estática; no implementa todavía los servicios con sensores.

## Contenido
- COMO_EJECUTAR.md: comandos para compilar, cargar y probar en Linux y Windows.
- servicio2/, servicio3/, servicio4/: sketches Arduino y README de cada servicio. Copias PlatformIO en src/.
- docs/FUNCIONAMIENTO.md: como funcionan la ESP32, IIS y la API, mapa de carpetas y cambios para la entrega.
- docs/INFORME.md: borrador del informe (diagramas, alimentacion, pruebas pendientes).
- Compilar: pio run -e servicio2 -e servicio3 -e servicio4

## Probar sin Windows
IIS (Windows) es lo que exige el enunciado. Para probar la ESP32 y el dashboard desde Linux:
  ADMIN_PASSWORD=clave python3 tools/dev_server.py        # sirve http://IP_DEL_PC:8084
  python3 tools/api_test.py http://localhost:8084 clave    # 21 escenarios de la API
La misma prueba api_test.py se puede apuntar al IIS real. El servidor de desarrollo no reemplaza a IIS en la entrega.
