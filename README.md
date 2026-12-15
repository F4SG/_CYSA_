# CYSA

## Flujo de prueba del piloto (Sprints 1 a 3)

| Paso | Acción | Resultado que hay que observar |
| --- | --- | --- |
| 1. Arranque | Abre `abrir_cysa_actualizado.bat`. En una PC nueva pulsa **Configurar esta PC**. Luego usa **Iniciar sistema** y **Abrir panel**. | El panel abre y permite iniciar sesión con Keycloak. Comprueba que SQL Server y Docker estén disponibles. |
| 2. Inventario y roles | En **Gestionar infraestructura**, registra como administrador la fuente de video y el controlador de laboratorio. Consulta ambos como operador. | Los dos activos aparecen en el inventario. El operador tiene acceso de lectura. |
| 3. Conteo real | Pulsa **Contar con video**, abre el archivo y calibra tres carriles del mismo sentido. Guarda con **S**. En **Monitorear operación semafórica**, selecciona `DEMO_VIDEO`, el contexto de validación y la hora de la corrida. | El panel recibe por MQTT/TLS conteos agregados de autos, motos y micros por carril. Para aceptar RF-03, una persona cuenta el mismo tramo y los mismos cruces. El error absoluto del total debe ser ≤ 20 % del conteo manual. |
| 4. Configuración | Como administrador, registra los límites aprobados y escribe el motivo. Completa MFA y confirma al volver. Consulta **Bitácora**. | Aparecen el usuario, la fecha, el motivo y los valores anterior y nuevo. |
| 5. Evaluación | Pulsa **2.2 Cargar datos de práctica**. En **Gestionar planes semafóricos**, revisa una propuesta vigente. Compara plan fijo y Webster con la misma demanda, duración y semilla de SUMO. | Se muestran ambas demoras y el resultado de validación. El servidor rechaza un candidato si aumenta más del 15 % la demora de un acceso. Los ejemplos de práctica son sintéticos. |
| 6. Placa | Cierra el Monitor Serie. Pulsa **Probar Arduino**, elige el puerto que Windows identifica como Arduino y pulsa **Probar**. Observa los seis LEDs durante el ciclo. | El primer paso ordena verde NS y rojo EO. Después deben verse las transiciones de ámbar y todo rojo. Confirma los LEDs únicamente si coinciden. Si sale **TODO CORRECTO** pero quedan apagados, revisa GND, polaridad y pines antes de continuar. |
| 7. Autorización y ejecución | Desde la prueba de Arduino, continúa con **integración MFA**. Como operador, autoriza una propuesta validada, completa el OTP y confirma al volver. | Anota el ID, espera el recibo **aplicado** y comprueba que coincidan el plan activo, la fase del panel y las luces de la placa. Durante la prueba breve de S2, comprueba intervalos de estado ≤ 30 s. |
| 8. Emergencia en el corredor | Abre **Simulación SUMO (demo)**, pulsa **Ctrl+A** y espera a que termine. | En `eventos_corredor.csv` verifica el aviso recibido en B, el verde de prioridad, el retorno al plan fijo y `corrida_completada`. Esta demo usa dos cruces simulados. |

Para calcular RF-03, prepara las nueve filas del mismo tramo con [preparar_calibracion.py](tools/cristhian/preparar_calibracion.py) y ejecuta `python tools/cristhian/aceptar_rf03.py calibracion.csv resultado.json`. Incluye los ceros de cada clase. Con un total manual de cero hace falta otro tramo para calcular el porcentaje.

En el banco con seis LEDs individuales, los pines de rojo, ámbar y verde son **D2, D3, D4** para NS y **D5, D6, D7** para EO. Consulta la [prueba de la placa](controlador/PRUEBA_COMPLETA.md) y la [guía del lanzador](desktop/README.md).

## Inventario y prueba del Arduino

En **Gestionar infraestructura**, el administrador puede registrar, consultar,
editar y eliminar activos. **Registrar activo → Rellenar ejemplo** prepara un
controlador de laboratorio marcado como dato de prueba; se guarda al confirmar
el formulario. Los identificadores duplicados se rechazan sin sobrescribir el
registro existente. Eliminar requiere confirmación y solo quita el registro de
inventario: no desconecta equipos ni elimina conteos o estados. El operador
conserva acceso de consulta. El formulario usa intersección, sin campo de acceso.

En el lanzador, **Probar Arduino** permite elegir el puerto USB y ejecutar la
prueba de `mmu_cysa`. La parte superior explica la secuencia y qué demuestra cada
paso. La comprobación de los LEDs es visual; las respuestas del firmware se
comprueban automáticamente. No conecta la placa por registrar un activo.

Al terminar en **TODO CORRECTO**, confirma visualmente los LEDs y continúa con
**integración MFA**. El lanzador conecta la placa seleccionada y abre el panel:
el operador autoriza una propuesta con su autenticador y confirma de nuevo al
volver de MFA. La vista espera el recibo de aplicación y muestra el plan, la fase
y las luces ordenadas al Arduino. **Sí, los LEDs coinciden** termina la prueba
guiada y oculta los botones de confirmación; la operación sigue en marcha.

En el bloque Arduino del lanzador, **Detener Arduino** deja el banco en rojo
intermitente. **Reanudar Arduino** recupera el último plan con autorización MFA
y aplicación confirmada en SQL Server, después de una transición segura. No
reanuda prioridades temporales de emergencia ni propuestas pendientes. Al volver
a abrir el lanzador, una placa previamente seleccionada queda detenida hasta que
pulses Reanudar.

Desde esta copia de fuentes, `abrir_cysa_actualizado.bat` compila y abre el
lanzador actualizado. Requiere el SDK .NET 10. Para los requisitos de la placa,
consulta [controlador/README.md](controlador/README.md).

**Instalar en otra PC:** descarga y extrae todo el repositorio, instala los
requisitos de [la guía Windows](desktop/README.md) y ejecuta
`abrir_cysa_actualizado.bat`. Pulsa **Configurar esta PC** para crear las cuentas,
claves y servicios de esa instalación. Para el banco S2 se necesitan SQL Server
local, ODBC Driver 18, Docker Desktop con WSL 2 y acceso a internet durante la
preparación. Selecciona el puerto de tu placa y carga el firmware `mmu_cysa`
siguiendo la guía del controlador. No se requieren carpetas, bases ni
credenciales de la PC que desarrolló el proyecto.

## Proyecto de Sistemas I

Monitoreo IoT y conteo vehicular.

Desde aquí se documenta el proyecto de **Sistemas I**: cámara o video, detección,
MQTT, FastAPI, identidad, panel y simulación. Sus requisitos e instrucciones
corresponden a ese flujo.

**Esta entrega incluye el conteo con cámara o video y el asistente para elegir la fuente y marcar carriles.** El monitoreo de vías trabaja en modo sombra. El [banco S2 de integración](controlador/INTEGRACION.md) permite enviar planes únicamente al controlador emulado/Arduino de laboratorio; no actúa sobre semáforos de la vía pública. FastAPI sirve el monitoreo y la operación S2. Las configuraciones y bitácoras operativas usan SQL Server.

### Sprint 1 — implementado y revisado

Su alcance es detectar, contar y consultar el flujo vehicular en modo sombra,
sin enviar órdenes a semáforos. La revisión del Sprint 1 ya fue realizada.

- Detectar y contar autos, motos y micros por carril.
- Elegir una cámara o un archivo de video desde el asistente.
- Marcar la vía y el sentido de conteo antes de empezar.
- Consultar conteos, inventario y estados reportados desde el navegador.
- Ingresar como operador o administrador; gestionar usuarios con el segundo rol.
- Guardar conteos agregados en CSV y enviarlos al panel mediante MQTT.

Para reproducirlo, seguir las secciones **1 a 4** y el guion de **5. Probar el
Sprint 1** de esta misma guía. La evidencia de conteo y sus límites se conservan
en esa sección.

### Sprint 2 — controlador e integración del banco

El código está implementado y se probó con SQL Server, SUMO, MQTT y el Arduino
conectado por COM3.

| Parte | Qué incluye |
| --- | --- |
| Controlador y MMU | Fases de verde, ámbar y todo rojo; comprobación de conflictos en Arduino; watchdog y modo local seguro ante pérdida del centro. |
| Cálculo y simulación | Conteos de prueba → SQL Server → propuesta Webster → comparación con el plan fijo usando SUMO real. |
| Decisión y envío | El servidor calcula y valida; el operador autoriza con MFA reciente. La orden viaja firmada por MQTT/TLS y cambia de plan al terminar un todo rojo. |
| Confirmación y consulta | Vista **Gestionar planes semafóricos** con evidencia, fase y estado reportados; recibo de aplicación y auditoría guardados en SQL Server. |
| Emergencia simulada | SUMO registra el aviso al segundo cruce, la prioridad y el retorno al plan fijo. Los micros se cuentan como tráfico normal. |

El cierre de integración y las evidencias verificadas están en [Sprint 3 — integración y cierre](#sprint-3--integración-evidencias-y-cierre) al final de este README.

Consultar la [guía base del controlador](controlador/README.md), la
[integración paso a paso](controlador/INTEGRACION.md) y los
[resultados de verificación](controlador/VERIFICACION.md).

Para esa integración, inicia primero el entorno IoT de las secciones siguientes. Después,
desde la raíz del repositorio, ejecuta cada línea en una PowerShell distinta y deja ambas abiertas:

```powershell
.\iniciar_operacion.ps1
```

```powershell
.\iniciar_controlador.ps1 -Puerto COM3 -Mqtt -RecibirPlanes
```

Abre **Gestionar planes semafóricos** en el panel de Proyecto de Sistemas. SQL Server local
y ODBC Driver 18 deben estar instalados. El servidor calcula y valida; el operador autoriza
con OTP real de Keycloak. El QR se configura en la primera acción crítica, no al ingresar para consultar. La base
operativa es `CYSA_Control_S2` e incluye las configuraciones y bitácoras. El monitoreo IoT
anterior conserva su almacén histórico; los nuevos planes, decisiones, envíos, conteos
y estados S2 se guardan en SQL Server. Consulta los pasos y límites en la guía enlazada.

[Uso de los patrones creacionales y de los entornos de prueba](casos_estudio/README.md).

### 1. Antes de instalar

Esta guía usa **Windows y PowerShell**. Ejecuta los comandos desde la carpeta del repositorio.

| Necesitas | Para qué |
| --- | --- |
| Git | Descargar y actualizar el código |
| Python 3.12 de 64 bits | Ejecutar el detector y las herramientas |
| Docker Desktop abierto, con contenedores Linux/WSL 2 | Ejecutar base, API, identidad, broker y panel |
| Internet durante la instalación | Descargar paquetes, imágenes y pesos YOLO |
| Video local o cámara con permisos de Windows | Probar el conteo |
| Node.js, opcional | Ejecutar las pruebas JavaScript |

Antes de continuar, comprueba:

```powershell
git --version
py -3.12 --version
docker info
```

Si `docker info` falla, abre Docker Desktop y espera a que termine de iniciar. Deja libres los puertos **8088**, **8080** y **8883**. Para probar sin GPU usa el perfil CPU indicado en la sección 4; será más lento. El perfil de video a 960 px usa una GPU NVIDIA y necesita PyTorch con CUDA compatible.

### 2. Instalar por primera vez

#### Descargar y crear el entorno

```powershell
git clone https://github.com/F4SG/_CYSA_.git CYSA
Set-Location CYSA
py -3.12 -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install -r backend/requirements.txt -r deteccion/requirements.txt -r simulacion/requirements.txt -r controlador/requirements.txt -r tests/requirements.txt
```

Usar `$py` evita tener que activar el entorno virtual. En cada PowerShell nueva, entra a `CYSA` y vuelve a definir `$py` con el comando anterior.

#### Generar la configuración local

Con Docker Desktop funcionando:

```powershell
& $py tools/franco/preparar_local.py --repo .
```

Este paso genera automáticamente las contraseñas, certificados MQTT, configuración del panel y archivos de entorno. **Se ejecuta una sola vez**: si ya tienes `infra/.env` o `infra/runtime`, sigue la sección 7 para actualizar.

No copies `.env.example` sobre el `.env` generado. No subas `infra/runtime`, contraseñas ni certificados privados a GitHub.

#### Levantar los servicios

```powershell
docker compose --env-file infra/.env -f infra/compose.yaml up -d --build
docker compose --env-file infra/.env -f infra/compose.yaml ps
```

El primer arranque puede tardar varios minutos por las descargas. Comprueba que Keycloak haya iniciado:

```powershell
Invoke-RestMethod http://localhost:8080/realms/cysa
```

Si todavía no responde, espera y repite esa consulta. Cuando responda, termina de configurar los usuarios y la interfaz:

```powershell
& $py tools/franco/configurar_usuarios_local.py
& $py tools/franco/configurar_interfaz_local.py
& $py tools/franco/endurecer_identidad_local.py
docker compose --env-file infra/.env -f infra/compose.yaml up -d --build --no-deps api
Invoke-RestMethod http://localhost:8088/health
```

**Resultado esperado:** `status` igual a `ok` y `activacion_planes` igual a `false`. Esto comprueba que la API responde; la prueba de conteo de la sección 5 comprueba el recorrido de los datos.

### 3. Entrar al panel

Abre **http://localhost:8088/** y pulsa **Ingresar**.

Consulta las credenciales generadas en tu equipo abriendo este archivo con un editor:

```powershell
notepad infra/runtime/clientes/usuarios-locales.json
```

| Cuenta inicial | Qué permite |
| --- | --- |
| `operador` | Consultar flujo vehicular, inventario y comunicación |
| `administrador` | Lo anterior, más gestionar usuarios y escribir inventario mediante la API |

Las contraseñas son diferentes en cada instalación. No muestres este archivo durante la presentación. Las cuentas adicionales de otra máquina no se descargan al clonar el proyecto.

Para cambiar entre roles, cierra sesión antes de ingresar con la otra cuenta.

### 4. Configurar y ejecutar el conteo

Primero levanta Docker y entra al panel. El detector se ejecuta en Windows; Docker no abre la cámara.

#### Si tienes GPU NVIDIA configurada

Haz doble clic en **`iniciar_conteo.bat`**, o ejecuta desde PowerShell:

```powershell
.\iniciar_conteo.ps1
```

Usa `deteccion/config/video_santa_cruz.yaml`, con GPU `device: 0` y tamaño de inferencia 960. Antes puedes comprobar si tu instalación de PyTorch reconoce CUDA:

```powershell
& $py -c "import torch; print(torch.cuda.is_available())"
```

Si devuelve `False`, usa la opción CPU para esta prueba.

#### Si usarás CPU

```powershell
.\iniciar_conteo.ps1 -Perfil deteccion/config/carriles_cristhian.yaml
```

Si PowerShell bloquea los scripts, usa esta alternativa directa con Python:

```powershell
& $py tools/cristhian/detector.py iniciar --config deteccion/config/carriles_cristhian.yaml --fuente --marcar zona --salida resultados/conteos_demo.csv
```

#### Pasos del asistente

1. Elige **1: cámara** o **2: archivo de video**. El video de la evidencia no está incluido; prepara tu propio archivo antes de presentar.
2. Selecciona la cámara por nombre o elige el archivo en la ventana.
3. En el editor, marca las **cuatro esquinas de la vía** que quieres contar; excluye acera, puente y otros flujos.
4. Ajusta la cantidad de carriles con las teclas **1 a 8**. Revisa la flecha roja del sentido; **D** la invierte.
5. Pulsa **S** para guardar e iniciar el conteo. **U** deshace un punto; **Q/Esc** sale del editor. Confirma que guardaste antes de continuar.
6. Deja correr el detector. **Q** termina el conteo.

Para marcar únicamente una línea de dos puntos por carril, agrega `-Linea` al comando de PowerShell. La línea no debe atravesar otros flujos.

Los pesos YOLO `.pt` no vienen en Git. El lanzador usa `deteccion/modelos/yolo26s.pt` para video y cámara. En video usa 960 px y el perfil probado para contar motos. Prepara el peso antes de la presentación; Ultralytics puede descargarlo al primer uso con internet. Si la descarga automática falla, coloca el peso en esa ruta y vuelve a iniciar.

#### Dónde queda cada resultado

| Resultado | Dónde verlo |
| --- | --- |
| Video con detecciones y totales de la ejecución | Ventana del detector |
| Conteos agregados de cada intervalo | Panel → Flujo vehicular |
| Copia local de los conteos | `resultados/conteos_<fecha>.csv`, al usar el asistente |
| Fuente y carriles elegidos en el asistente | `resultados/detector/sesion_<perfil>.yaml` |

Los perfiles de demostración usan **`prueba: true`** e intersección **`DEMO_INT_01`**. En el panel consulta ese contexto de validación y la última hora. Cada intervalo dura unos **30 segundos** y el panel consulta cada **15 segundos**: los resultados no aparecen cuadro a cuadro.

### 5. Probar el Sprint 1

Haz este ensayo completo antes de presentar. Usa un video con vehículos visibles y deja al menos un minuto para observar publicaciones.

| Paso | Acción | Resultado esperado |
| --- | --- | --- |
| 1 | Ejecutar `docker compose --env-file infra/.env -f infra/compose.yaml ps` | Los seis servicios están en ejecución; la base pasa su healthcheck |
| 2 | Consultar `/health` con el comando de instalación | `ok`; activación de planes deshabilitada |
| 3 | Entrar como operador | Acceso a flujo, inventario y comunicación; sin gestión de usuarios |
| 4 | Abrir el asistente, elegir video/cámara, marcar vía y guardar | Se abre el detector y muestra la fuente seleccionada |
| 5 | Dejar que vehículos crucen la línea en el sentido indicado | Los totales del visor cambian; detectar un vehículo sin cruce no equivale a contarlo |
| 6 | Revisar Flujo vehicular tras uno o dos intervalos | Aparecen registros de la prueba para la intersección elegida |
| 7 | Cerrar con Q y revisar el CSV generado | Existen conteos agregados; no se guarda el video |
| 8 | Cerrar sesión y entrar como administrador | Aparece Usuarios; puedes consultar las cuentas |

Un inventario vacío en una instalación nueva es posible: se carga por separado. La vista Comunicación necesita un publicador de estados; ejecutar solo el detector no genera estados de un controlador. El [controlador emulado](controlador/README.md) iniciado con `-Mqtt` publica esos estados.

#### Pruebas automáticas

Desde la raíz, con las dependencias instaladas:

```powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py tools/franco/probar.py
node --test tests/franco/oidc.test.mjs
```

El segundo comando requiere Node.js. Estas pruebas validan el software; no sustituyen el ensayo con Docker, cámara y panel ni la medición de precisión en campo.

#### Guion breve de presentación

1. Explica el objetivo: monitorear y contar vehículos sin intervenir los semáforos.
2. Muestra el ingreso como operador y las vistas principales.
3. Elige una fuente, marca los carriles y explica el sentido de cruce.
4. Muestra un cruce contado y luego su intervalo en el panel y el CSV.
5. Cambia al administrador y muestra la gestión de usuarios.
6. Presenta la evidencia medida y sus límites.

**Evidencia histórica con YOLO26s y una línea:** en un video de 10:49 min se reportaron 197 vehículos frente a 194 manuales con marcado por línea (diferencia total de +1,5 %). La clase micro tuvo 57,1 % de error en esa corrida. Es una prueba ajustada sobre un solo video: no demuestra cumplimiento general de RF-03. Consulta la [evidencia completa](docs/cristhian/evidencia_conteo_video.md), incluida la corrida con marcado por zona.

### 6. Encender y apagar otro día

Si utilizas **CYSA · Centro de pruebas** en una PC ya configurada, basta con
abrir la aplicación: inicia automáticamente los servicios del proyecto,
incluidos los módulos de gestión, el banco S2 y el controlador con MMU simulado.
**Iniciar sistema** reintenta el arranque y **Abrir panel** comprueba los servicios
antes de abrir el navegador. El lanzador también inicia S2.
SQL Server y ODBC Driver 18 deben estar instalados; la primera preparación S2
configura MFA por operación: el ingreso usa contraseña y el QR se registra solo
en la primera autorización, rechazo o cambio de configuración. Después se pide
el código OTP, sin volver a registrar el dispositivo. La cámara, el
video y la placa física requieren selección explícita. Al cerrar CYSA se
detienen sus servicios y se conservan los datos.

En PowerShell, dentro de la carpeta `CYSA`:

```powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
docker compose --env-file infra/.env -f infra/compose.yaml up -d
```

Abre el panel e inicia el asistente de conteo de la sección 4. Al terminar, cierra el detector con Q y detén los servicios:

```powershell
docker compose --env-file infra/.env -f infra/compose.yaml stop
```

Esto conserva los datos. **No uses `down -v`: elimina los volúmenes.** No vuelvas a generar secretos para encender el sistema.

### 7. Actualizar una instalación existente

En **Práctica → SQL Server**, conserva la instancia que ya usaba el banco. En el
primer arranque se crean las tablas del panel en `CYSA_Control_S2` y se importa
una vez el historial que pertenece a Proyecto de Sistemas. Se conserva el origen
(`CYSA_Proyecto` o la base de laboratorio anterior) para consulta y recuperación.
La importación conserva IDs de configuraciones y auditorías, y registra el origen
en `proyecto_migracion`. Después de arrancar, comprueba que Configuraciones,
Bitácora y Planes muestran los datos esperados.

Guarda tus cambios locales y respalda los datos antes de actualizar. Conserva `infra/.env`, `infra/runtime` y los volúmenes. La rama principal actual se llama **`main`**.

```powershell
git fetch origin
git switch main
git pull --ff-only origin main
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install -r backend/requirements.txt -r deteccion/requirements.txt -r simulacion/requirements.txt -r controlador/requirements.txt -r tests/requirements.txt
& $py tools/franco/configurar_usuarios_local.py --solo-archivos
docker compose --env-file infra/.env -f infra/compose.yaml up -d --build
```

Cuando Keycloak responda, ejecuta los tres configuradores y recrea `api`, como al final de la sección 2. No ejecutes `preparar_local.py` otra vez. Antes de actualizar Keycloak, consulta el respaldo de identidad en la guía técnica: el respaldo de PostgreSQL no incluye sus cuentas.

### 8. Problemas frecuentes

| Problema | Qué hacer |
| --- | --- |
| Docker no responde | Abrir Docker Desktop, esperar y verificar `docker info` |
| No encuentra Python o `.venv` | Instalar Python 3.12 y ejecutar los comandos desde la raíz del repositorio |
| Falta `usuarios-api.env` | Ejecutar `configurar_usuarios_local.py --solo-archivos` antes de Compose |
| Keycloak aún no responde | Esperar y consultar `docker compose --env-file infra/.env -f infra/compose.yaml logs --tail 50 keycloak` |
| Login falla o la API devuelve 503 | Verificar Keycloak, ejecutar los configuradores y recrear `api`; no regenerar secretos |
| API devuelve 401 | Cerrar sesión y volver a ingresar; comprobar el reloj del equipo |
| API devuelve 403 | Revisar el rol y que la cuenta esté habilitada |
| Error de CUDA | Usar el comando CPU de la sección 4 |
| Cámara ocupada o imagen negra | Cerrar otras aplicaciones de cámara y revisar permisos de Windows |
| El detector cuenta pero el panel no cambia | Esperar intervalos, revisar contexto de prueba, intersección y rango de fechas; consultar logs de `consumer` y `mosquitto` |
| El panel muestra el diseño anterior | Recargar con Ctrl+F5 y volver a ingresar |

Para revisar el recorrido de datos:

```powershell
docker compose --env-file infra/.env -f infra/compose.yaml logs --tail 50 consumer mosquitto api
```

### Arquitectura y documentación

**Cámara/video → YOLO + ByteTrack → conteos → MQTT/TLS → consumidor → PostgreSQL/TimescaleDB → FastAPI → panel web.** Keycloak controla acceso y roles. «Simulación SUMO (demo)» abre un corredor sintético de dos cruces. En una corrida se muestra el plan fijo, el aviso entre cruces para una ambulancia y el regreso al plan fijo.

- [Guía técnica completa](docs/guia_tecnica_s1.md): arquitectura, endpoints, contratos, simulación, seguridad y respaldos.
- [Gestión de usuarios](docs/franco/gestion_usuarios_local.md).
- [Visor y controles](docs/cristhian/visor_completo.md).
- [Calibración de la vía](docs/cristhian/calibrar_solo_via_inferior.md).
- [Evidencia de conteo con video](docs/cristhian/evidencia_conteo_video.md).
- [Controlador emulado y placa MMU (Sprint 2)](controlador/README.md).

Esta configuración IoT es de laboratorio local. Keycloak exige OTP para las acciones críticas. La validación en campo y el control de semáforos de la vía pública quedan fuera del banco de laboratorio.

Equipo: **Franco, Cristhian, Leonardo y Fabrizio**.

### Patrones de diseño implementados

| Patrón | Tipo | Cómo se usa en CYSA |
| --- | --- | --- |
| Prototype | Creacional de objeto | `clonar-perfil` copia un perfil YAML y sus carriles para otra fuente y deja la copia pendiente de calibración. |
| Factory Method | Creacional de clase | Los creadores del detector construyen una fuente de cámara o video según el perfil. Ambas usan el mismo flujo de conteo. |
| Builder | Creacional de objeto | `EscenarioSUMOBuilder` valida y prepara la red, las rutas y la configuración del escenario. |
| Abstract Factory | Creacional de objeto | Cada fábrica crea una fuente de conteos y un controlador compatibles con su entorno, laboratorio o sombra. |
| Facade (Fachada) | Estructural de objeto | [`FachadaConteo`](tools/cristhian/detector.py#L268) coordina la fuente, el perfil y la calibración antes de arrancar el detector desde «Iniciar conteo». |
| Strategy | Comportamiento | `AsignadorCarril` elige al iniciar cómo asignar un vehículo a un carril: por zonas, solo líneas o automático. El bucle del detector ya no decide por modo. |
| Template Method | Comportamiento | `CreadorDetector.ejecutar()` fija los pasos (crear fuente, publicar, cerrar) y cada creador redefine `crear_fuente()`. |
| Iterator | Comportamiento | `FuenteDeteccion.eventos()` entrega los conteos uno a uno con un generador que libera la cámara al terminar. |
| Observer | Comportamiento | El detector publica por MQTT y el consumidor se suscribe a los tópicos de conteos y estado. |
| State | Comportamiento | El [controlador emulado](controlador/README.md) cambia entre `CENTRO`, `LOCAL_SEGURO` (RF-06) e `INTERMITENTE`; cada modo decide qué hacer con los latidos y las fallas del MMU. |

Además usamos **Publish–Subscribe mediante MQTT** para distribuir eventos; está relacionado con Observer, pero no es un Observer local clásico. Command tiene una prueba de concepto para RF-02 y RF-12 en [`casos_comportamiento`](casos_comportamiento/README.md).

### Sprint 3 — integración, evidencias y cierre

El piloto integra los cuatro módulos (detección con video, monitoreo IoT, evaluación Webster/emergencia en Eclipse SUMO y controlador emulado con Arduino MMU) con las siguientes evidencias documentadas en el repositorio:

- **Conteo vehicular en video real (`RF-03`):** [evidencia de conteo en video](docs/cristhian/evidencia_conteo_video.md) (10:49 min en Santa Cruz: `+1,5 %` con línea simple y `0,0 %` — 194 de 194 — con zona de 4 esquinas, dentro del límite `≤ 20 %`).
- **Comparativa Plan Fijo vs Webster, regla `> 15 %` y emergencia (`RF-05`, `RF-07`, `RF-09`):** [evidencia comparativa en Eclipse SUMO 1.27.0](evidencias_defensa/evidencia_rf07_webster_sumo.md) (semilla `42`, cruce peatonal activo: plan Webster `17,23 / 12,77 s` reduce la demora media en `+14,63 %` mejorando los cuatro accesos; bloqueo automático verificado en escenario asimétrico `> 15 %`; prioridad de emergencia verificada con y sin despeje peatonal).
- **Monitoreo continuo de 5 minutos y respaldo local autónomo (`RF-04`, `RF-06`):** [evidencia de corrida continua de 5 min](evidencias_defensa/evidencia_rf04_controlador_5min.md) y serie completa en [CSV](evidencias_defensa/evidencia_rf04_controlador_5min.csv) (`300,05 s`, 47 reportes de estado, intervalo máximo `10,05 s ≤ 30 s`, transición a `LOCAL_SEGURO` tras corte `> 60 s` y retorno automático a `CENTRO`).
- **Seguridad y despliegue local (`RF-12`, `RNF-01`, `RNF-03`):** MQTT únicamente sobre TLS 1.2+ (puerto `8883`), Keycloak con OTP/MFA reciente (`≤ 5 min`) para acciones críticas y descarte inmediato de fotogramas. En cada PC nueva se requiere ejecutar la [guía de integración](controlador/INTEGRACION.md) para generar credenciales, levantar Docker/SQL Server y enrolar OTP.

## Casos de uso

En el lanzador pulsa **Abrir panel** e inicia sesión en Keycloak. Los módulos visibles dependen del rol de tu cuenta.

| Caso de uso / nombre exacto del botón | Dónde se encuentra | Cómo se accede y qué permite |
| --- | --- | --- |
| Iniciar sesión | Bienvenida del panel. | Ingresa con tu cuenta de Keycloak. |
| Administrar usuario y roles | Menú lateral, visible para el administrador. | Gestiona cuentas y asigna los dos roles existentes. |
| Gestionar configuraciones del corredor | Vista del menú lateral de Proyecto de Sistemas. | Consultar requiere contraseña; guardar, administrador con MFA reciente. La siguiente propuesta de S2 toma los límites de la última versión aprobada de `DEMO_INT_01` registrada en esta vista. Los planes ya evaluados conservan su configuración. |
| Gestionar infraestructura | Menú lateral. | Consulta los activos registrados. El administrador puede registrar, editar y eliminar activos. |
| Gestionar planes semafóricos | Vista del menú lateral de Proyecto de Sistemas. | El servidor S2 genera y evalúa las propuestas; el operador autoriza o rechaza con MFA reciente. Al volver de MFA se revisa y confirma nuevamente la decisión. |
| Monitorear operación semafórica | Menú lateral. | Consulta conteos por intersección, acceso y carril. La vista de comunicación muestra la fase, el plan y el último estado. |
| Consultar reportes de desempeño | Menú lateral de Proyecto de Sistemas, dentro de la misma sesión. | Filtra hasta 31 días por intersección y contexto. Consulta los totales de autos, motos y micros, revisa el desglose por acceso y carril y descarga el mismo resultado en CSV o en Excel con resumen y filtros. |
| Cerrar sesión | Barra superior del panel. | Cierra tu sesión de Keycloak. |

Las vistas de configuraciones y planes consultan Operación S2 mediante
`operacionBase`, definida en `panel/config.json`. Este servicio usa Keycloak
para verificar los permisos y guarda configuraciones, decisiones y auditoría
en `CYSA_Control_S2`. Sigue la [guía de integración](controlador/INTEGRACION.md)
para preparar el banco.
