# Informe Taller II: Tecnologia WiFi (borrador)

Redes de Computadores II. Entrega del informe: viernes 4 de diciembre. Presentacion: lunes 7 de diciembre (15 min, todos participan).
Completar con integrantes, capturas y mediciones reales marcadas como [PENDIENTE].

## Leer antes de redactar: cambios del 7 de diciembre
El resto de este borrador y los otros documentos son anteriores. Donde se contradigan con esta nota, vale la nota.

- El Servicio 4 quedo funcionando con el firmware de `src/servicio4/main.cpp`.
- Red usada: AP `RedesII` / `RedesII2026` (10.0.0.1, sin internet), notebook con el servidor 10.0.0.33:8084, ESP32 10.0.0.34.
- El servidor fue `tools/dev_server.py` en Linux (`tools/servidor-alarma.sh`), no IIS.
- La alarma es un buzzer en GPIO25 activado con `tone()` a 2 kHz, no un rele.
- Ademas de la alarma manual hay una automatica: temperatura > 30 C, humedad > 70 %, gas > 60 o luz > 200 (falta confirmar que el valor de luz suba al oscurecer).
- Las lecturas se envian cada 5 s; el enunciado pide 30 s.
- Los servicios 1 a 3 no se probaron ese dia.

## 1. Objetivo
Acceder y compartir servicios con redes inalambricas: AP e IIS (S1), ESP32 como AP y servidor web (S2), ESP32 como servidor en red de infraestructura (S3), y sitio IIS con dashboard, telemetria por POST y alarma remota (S4).

## 2. Diagramas de red
```mermaid
flowchart LR
  subgraph S1[Servicio 1]
    AP1[AP TallerRedesII 10.0.0.1] --- PC1[PC con IIS :8081]
    AP1 --- C1[Celulares / PCs]
  end
  subgraph S2[Servicio 2]
    E2[ESP32 AP TallerWiFi-ESP32 192.168.4.1:80] --- C2[Celular / PC]
  end
  subgraph S3[Servicio 3]
    AP3[AP externo] --- E3[ESP32 STA :80]
    AP3 --- C3[Celular / PC]
  end
  subgraph S4[Servicio 4]
    AP4[AP externo] --- E4[ESP32 STA]
    AP4 --- IIS[PC IIS :8084]
    AP4 --- C4[Dashboard / operador]
    E4 -- POST telemetry cada 5 s --> IIS
    E4 -- GET command cada 1 s --> IIS
    C4 -- GET data / POST alarm --> IIS
  end
```

## 3. Hardware y conexiones (S2, S3, S4)
| Elemento | Pin ESP32 | Nota |
|---|---|---|
| DHT22 DATA | GPIO4 | El enunciado menciona DHT11; se uso DHT22 (mas preciso, misma biblioteca) |
| LDR (divisor) | GPIO34 | ADC1, no interfiere con WiFi |
| MQ-5 AO (solo S4) | GPIO35 | ADC1; divisor 10k/20k, se reescala x3/2 en software |
| LCD I2C SDA/SCL | GPIO21 / GPIO22 | 16x2, direccion autodetectada |
| Rele IN (solo S4) | GPIO25 | Alarma por COM/NO; polaridad a confirmar con prueba_rele |

## 4. Alimentacion autonoma
Banco de 8 V -> regulador a 5 V -> VIN/5V de la ESP32 (su regulador interno genera 3.3 V).
Consumo estimado S4: ESP32 con WiFi ~240 mA, LCD ~20 mA, calefactor MQ-5 ~150 mA, rele ~70 mA => ~0.5 A.
Con un 7805 la disipacion seria (8-5) V x 0.5 A = 1.5 W: requiere disipador; un convertidor buck (LM2596 / MP1584) a 5 V es mas eficiente. Autonomia aprox. = capacidad (mAh) / 500 mA. [PENDIENTE: medir consumo real y capacidad de las pilas]

## 5. Software
- S2/S3: WebServer en la ESP32; pagina HTML con fetch a /datos (JSON) cada 2 s; LCD con ultimos valores. S3 reconecta solo y sigue leyendo sensores sin AP.
- S4 firmware: STA, POST /api.ashx?op=telemetry cada 5 s (POST_INTERVAL_MS; el enunciado pide 30 s) con cabecera X-Device-Key, GET op=command cada 1 s, rele OFF si no hay respuesta valida en 5 s o se pierde WiFi.
- S4 backend (ASP.NET 4.8, api.ashx): estado en memoria, sesion de administrador, token CSRF, limite de 5 intentos de login por IP (bloqueo 60 s), alarma con vigencia de 60 s y solo si hay mediciones de menos de 90 s.

### Metodos HTTP
| Metodo | Ruta | Acceso |
|---|---|---|
| GET | op=data | publico |
| POST | op=telemetry | clave de dispositivo |
| GET | op=command | clave de dispositivo |
| POST | op=login / logout | usuario admin |
| POST | op=alarm | sesion + CSRF |

## 6. Pruebas y resultados
| Prueba | Estado |
|---|---|
| Compilacion S2, S3, S4 (PlatformIO) | OK |
| Backend: 200/401/403/405 con contexto de prueba | OK (ver servicio4/VALIDACION.md) |
| Backend en IIS publicado, login y alarma desde navegador | [PENDIENTE] |
| S2 y S3 en hardware, capturas del sitio | [PENDIENTE] |
| Rele: polaridad y NO/NC | [PENDIENTE] |
| Sensor MQ-5 (en el taller BLE marcaba 0; calentar antes de medir) | [PENDIENTE] |
| Consumo y autonomia con bateria | [PENDIENTE] |

## 7. Limitaciones
HTTP sin cifrar (solo LAN del taller; usar HTTPS fuera de ella). Estado no persistente: reiniciar IIS borra lecturas y orden. Lectura de gas relativa, no ppm. La alarma debe reactivarse cada 60 s por seguridad.

## 8. Preguntas probables (evaluacion individual)
Diferencia entre modo AP y STA; por que ADC1 y no ADC2 con WiFi; por que la ESP32 consulta (polling) en vez de recibir; GET vs POST; para que sirve el token CSRF; por que la alarma vence a los 60 s; por que el divisor de tension en el MQ; protocolo I2C; por que se usa 2.4 GHz.
