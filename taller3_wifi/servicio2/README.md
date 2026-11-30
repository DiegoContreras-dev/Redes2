# Servicio 2 - ESP32 como Access Point y servidor web

Abrir servicio2/servicio2.ino en Arduino IDE. El mismo programa esta en src/servicio2/main.cpp (PlatformIO, entorno servicio2). Placa: ESP32 Dev Module.

Bibliotecas: DHT sensor library (Adafruit), Adafruit Unified Sensor y hd44780 (Bill Perry).

Conexiones: DHT22 DATA GPIO4, LDR AO GPIO34 (ADC1, compatible con WiFi), LCD I2C SDA GPIO21 / SCL GPIO22 (16x2).

Red publicada por la ESP32: SSID TallerWiFi-ESP32, clave TallerWiFi2026 (editar SSID y PASSWORD en el codigo si se desea otra).

Uso: cargar, abrir monitor a 115200, conectar PC o celular a esa red y abrir http://192.168.4.1. La pagina consulta /datos (JSON) cada 2 segundos. El LCD muestra temperatura, humedad y luz.

Alimentacion autonoma (requisito del taller): 2 pilas de 4 en serie (8 V) -> regulador de 5 V -> pin VIN/5V de la ESP32. Ver docs/INFORME.md.
