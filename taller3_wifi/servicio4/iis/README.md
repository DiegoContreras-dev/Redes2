# 🌐 Servicio 4 en IIS (Windows) — Guía paso a paso

> **Objetivo:** dejar corriendo en este PC el sitio web del Servicio 4 (dashboard + API) para que la ESP32 le envíe sus mediciones y se pueda activar la alarma desde el navegador.
>
> ⏱️ **Tiempo estimado:** 20–30 minutos. No hace falta saber programar, solo seguir los pasos en orden.

---

## 🗺️ Cómo funciona (en 20 segundos)

```
  🌡️ ESP32  ──── envía lecturas (POST) ────►  🖥️ ESTE PC con IIS  ◄──── abre el dashboard ──── 📱 Navegador / celular
  (sensores)  ◄─── pregunta si hay alarma ───   (sitio Servicio4)         (login para activar alarma)
                         (GET)
```

- La **ESP32** manda temperatura, humedad, luz y gas, y pregunta si debe sonar la alarma.
- **Este PC (IIS)** guarda la última lectura y muestra el dashboard.
- Todos —PC, ESP32 y celulares— tienen que estar en **la misma red WiFi** (el hotspot del iPhone).

---

## ✅ Antes de empezar

| Necesitas | Detalle |
|---|---|
| 🪟 Windows 10 u 11 | Con permisos de **Administrador** |
| 📁 Esta carpeta `iis` | Debe contener **3 archivos**: `index.html`, `api.ashx` y `web.config` |
| 📶 La clave del hotspot | Red **`Hostpot`** (te la pasa Diego) |
| 🔑 Una clave de operador | La inventas tú. Ejemplo: `Taller2026`. **Sin** los símbolos `<` `>` `&` `"` |

---

## 1️⃣ Conectar este PC al hotspot

1. Conéctate a la red WiFi **`Hostpot`** con la clave que te dio Diego.
2. Comprueba que tienes conexión (abre cualquier página).

---

## 2️⃣ Instalar IIS con ASP.NET

1. Presiona `Windows` y escribe **“Activar o desactivar las características de Windows”**. Ábrelo.
2. Marca **exactamente** esto (al marcar una carpeta, Windows marca sus dependencias):

   - ☑️ **Internet Information Services**
     - ☑️ **Servicios World Wide Web**
       - ☑️ **Características de desarrollo de aplicaciones**
         - ☑️ **ASP.NET 4.8** *(o 4.x, si no aparece el 4.8)*
         - ☑️ **Extensibilidad de .NET 4.8**
         - ☑️ **Extensiones ISAPI**
         - ☑️ **Filtros ISAPI**
     - ☑️ **Herramientas de administración web** → **Consola de administración de IIS**

3. Pulsa **Aceptar** y espera. Si pide **reiniciar, reinicia**.

> ⚠️ **No basta con instalar solo IIS “estático”.** Sin ASP.NET el archivo `api.ashx` se mostraría como texto y nada funcionaría.

---

## 3️⃣ Copiar los archivos del sitio

1. Crea la carpeta `C:\inetpub\servicio4`.
2. Copia dentro los 3 archivos: `index.html`, `api.ashx`, `web.config`.

Debe quedar así:

```
C:\inetpub\servicio4\
 ├── index.html
 ├── api.ashx
 └── web.config
```

---

## 4️⃣ Poner la clave del operador

1. Abre `C:\inetpub\servicio4\web.config` con el **Bloc de notas**.
2. Busca esta línea:
   ```xml
   <add key="AdminPassword" value="CAMBIAR-CLAVE-ADMIN" />
   ```
3. Reemplaza `CAMBIAR-CLAVE-ADMIN` por **tu clave**. Ejemplo:
   ```xml
   <add key="AdminPassword" value="Taller2026" />
   ```
4. Guarda el archivo.

> 🚫 **No toques `DeviceKey`.** Es la clave secreta de la ESP32 y debe ser idéntica a la del firmware.
>
> 👤 El usuario del operador es **`admin`** (ya viene puesto).

---

## 5️⃣ Crear el sitio en IIS

1. `Windows` → escribe **“Administrador de Internet Information Services (IIS)”** y ábrelo.
2. En el panel izquierdo: clic derecho en **Sitios** → **Agregar sitio web…**
3. Completa:

   | Campo | Valor |
   |---|---|
   | Nombre del sitio | `Servicio4` |
   | Ruta de acceso física | `C:\inetpub\servicio4` |
   | Tipo | `http` |
   | Dirección IP | `Todas las no asignadas` |
   | **Puerto** | **`8084`** |
   | Nombre de host | *(vacío)* |

4. **Aceptar**. Si aparece un aviso de puerto o de sitio predeterminado, ignóralo.
5. Revisa el grupo de aplicaciones: panel izquierdo → **Grupos de aplicaciones** → `Servicio4`. Debe decir **.NET CLR v4.0** y **Integrado**. (Normalmente ya viene así.)
6. Revisa la autenticación: selecciona el sitio → **Autenticación** → **Autenticación anónima** debe estar **Habilitada**.

---

## 6️⃣ Abrir el puerto en el firewall 🔥

Sin este paso la ESP32 **no podrá** conectarse, aunque todo lo demás esté bien.

1. Clic derecho en el botón de Windows → **Terminal (Administrador)** o **PowerShell (Administrador)**.
2. Pega este comando y presiona Enter:

   ```powershell
   New-NetFirewallRule -DisplayName "Servicio4 IIS 8084" -Direction Inbound -Protocol TCP -LocalPort 8084 -Action Allow -Profile Any
   ```

> 💡 `-Profile Any` es importante: Windows suele tratar el hotspot como red **Pública**, y una regla solo para redes privadas no serviría.

---

## 7️⃣ Probar que funciona en este PC ✔️

Abre el navegador **en este mismo PC**:

**Prueba A — la API:** `http://localhost:8084/api.ashx?op=data`

✅ Debe mostrar algo parecido a:
```json
{"datos":null,"ultima":null,"conectado":false,"alarmaSolicitada":false,"segundosRestantes":0}
```

**Prueba B — el dashboard:** `http://localhost:8084`

✅ Debe verse la página “Monitoreo y alarma remota” con 4 tarjetas vacías (aún no llegan datos).

❌ Si ves código, un error o una página en blanco, mira la tabla de [problemas](#-problemas-comunes) más abajo.

---

## 8️⃣ Averiguar la IP de este PC y pasársela a Diego 📨

1. Abre `Símbolo del sistema` y escribe: `ipconfig`
2. Busca el adaptador **Wi-Fi** y anota la **Dirección IPv4**. Será algo como `172.20.10.X`.
3. **Envíale esa IP a Diego.** Él la carga en la ESP32 (`SERVER_URL = http://ESA_IP:8084`) y vuelve a subir el programa.

> ⚠️ **No cambies de red ni apagues/reinicies el hotspot** después de esto. Si la IP cambia, hay que repetir este paso y volver a cargar la ESP32.

---

## 9️⃣ Verificación final con la ESP32 🎉

Cuando Diego avise que ya cargó la ESP32:

1. Recarga `http://localhost:8084` (o desde un celular: `http://IP_DE_ESTE_PC:8084`).
2. En segundos deben aparecer **temperatura, humedad, luz y gas**, y los gráficos empiezan a dibujarse.
3. Despliega **“Acceso de administrador”**, entra con usuario `admin` y **tu clave**.
4. Pulsa **“Activar alarma”**: la alarma junto a la ESP32 debe sonar hasta **60 segundos** (o hasta pulsar “Desactivar alarma”).

---

## 🆘 Problemas comunes

| Síntoma | Causa probable | Solución |
|---|---|---|
| Se ve código de `api.ashx` o se descarga el archivo | ASP.NET no instalado | Repite el paso 2 y reinicia |
| **Error 404.3** | Falta ASP.NET o el grupo de aplicaciones | Paso 2 y revisa paso 5.5 |
| **Error 500.19** | `web.config` mal escrito o falta una característica | Revisa que la clave no tenga `<`, `>`, `&` y que el XML esté completo; repite paso 2 |
| **Error 500** al abrir `api.ashx` | Falta ASP.NET o permisos | Da lectura a `IIS_IUSRS` sobre `C:\inetpub\servicio4` (clic derecho → Propiedades → Seguridad) |
| Al iniciar sesión sale *“Configura AdminPassword en web.config”* | No cambiaste la clave | Paso 4 |
| Funciona en el PC pero la ESP32 no envía datos | Firewall o red distinta | Paso 6 (con `-Profile Any`) y confirma que PC y ESP32 están en `Hostpot` |
| Dashboard dice “Sin datos recientes de la ESP32” | La ESP32 no llega al PC | Revisa IP del paso 8, que el hotspot siga activo y que Diego haya vuelto a cargar la ESP32 |
| Cambió la IP del PC | El hotspot asigna IPs nuevas | Repite el paso 8 |
| El navegador no abre `http://IP:8084` desde el celular | Firewall o IP equivocada | Paso 6 y `ipconfig` otra vez |

---

## 🔌 Resumen de la API (por si preguntan)

| Método | Ruta | Quién la usa | Qué hace |
|---|---|---|---|
| `GET` | `api.ashx?op=data` | Cualquiera | Devuelve las últimas lecturas y el estado de la alarma |
| `POST` | `api.ashx?op=telemetry` | ESP32 (con clave) | Envía temperatura, humedad, luz y gas |
| `GET` | `api.ashx?op=command` | ESP32 (con clave) | Responde `1` si debe sonar la alarma, `0` si no |
| `POST` | `api.ashx?op=login` | Operador | Inicia sesión (5 fallos bloquean 60 s) |
| `POST` | `api.ashx?op=alarm` | Operador con sesión | Activa o desactiva la alarma (dura máx. 60 s) |
| `POST` | `api.ashx?op=logout` | Operador | Cierra sesión |

🔒 La ESP32 se identifica con la cabecera `X-Device-Key`; el operador, con sesión y token CSRF. Un visitante solo puede **ver** datos, no activar la alarma.

---

## 🧪 Prueba automática opcional

Si este PC tiene Python y la carpeta completa del proyecto, desde la raíz del repositorio:

```
python tools\api_test.py http://localhost:8084 TU_CLAVE
```

Corre 21 comprobaciones de la API. Al final debe decir **`TODO OK`**. *(Ojo: la última prueba bloquea el login 60 s a propósito.)*

---

### ✅ Checklist rápido

- [ ] Conectado a `Hostpot`
- [ ] IIS + ASP.NET 4.8 instalados (y reiniciado si lo pidió)
- [ ] Archivos en `C:\inetpub\servicio4`
- [ ] Clave cambiada en `web.config`
- [ ] Sitio `Servicio4` en puerto `8084`
- [ ] Regla de firewall creada
- [ ] `localhost:8084` muestra el dashboard
- [ ] IP enviada a Diego
- [ ] Datos de la ESP32 visibles y alarma probada
