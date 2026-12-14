# OperaciÃ³n semafÃ³rica S2 con SQL Server

Este banco conecta **conteos MQTT â†’ SQL Server â†’ Webster/SUMO â†’ decisiÃ³n con MFA
real de Keycloak â†’ MQTT/TLS â†’ controlador PC/Arduino â†’ confirmaciÃ³n y panel**.
La placa conserva `arduino/mmu_cysa/mmu_cysa.ino` y los pines D2 a D7 del montaje
documentado. No se cambian firmware, voltajes ni cableado automÃ¡ticamente.

## Persistencia del piloto

Operación S2 guarda planes, evaluaciones, envíos, auditoría y configuraciones del panel
en **SQL Server `CYSA_Control_S2`**. Los esquemas SQL están en `operacion/sql/`.
Las acciones críticas usan tokens de Keycloak con OTP y el despacho usa MQTT/TLS.

El monitoreo de Docker conserva PostgreSQL/TimescaleDB para sus conteos, estados e
inventario. Al actualizar una instalación, Operación S2 importa una sola vez los
datos de configuración del proyecto y conserva las bases de origen.

## Preparar el entorno una vez

1. Instalar Python 3.12, SQL Server local y **ODBC Driver 18 for SQL Server**.
   El usuario Windows necesita permisos para crear la base del banco. No hay
   usuarios ni contraseÃ±as SQL incrustados: se usa autenticaciÃ³n integrada.
2. Configurar e iniciar el entorno IoT siguiendo Proyecto de Sistemas I en el
   README principal: broker y Keycloak deben estar en ejecuciÃ³n, con sus cuentas
   y certificados locales generados. No volver a crear sus secretos.
3. Al actualizar una instalaciÃ³n, recargar la ACL y el consumidor del centro:

```powershell
docker compose --env-file infra/.env -f infra/compose.yaml restart mosquitto
docker compose --env-file infra/.env -f infra/compose.yaml up -d --build consumer
```

Si la instalaciÃ³n usa el lanzador, aplicar las mismas operaciones al proyecto y
los archivos Compose de esa instalaciÃ³n; sus puertos pueden ser distintos.

4. Desde la raÃ­z del repositorio, abrir otra PowerShell y ejecutar:

```powershell
.\iniciar_operacion.ps1
```

El script reutiliza las credenciales de esta copia o las de
`%LOCALAPPDATA%\CYSA\workspace` si corresponden al lanzador; crea solo la clave de
firmas del banco cuando falta, instala dependencias en `.venv`, configura OTP y
prepara SQL Server. No programa el Arduino. La primera descarga de SUMO puede tardar.
Mantener abierta esta terminal. Para otra instancia:

```powershell
.\iniciar_operacion.ps1 -InstanciaSQL '(localdb)\MSSQLLocalDB'
```

Con una ubicaciÃ³n explÃ­cita de la instalaciÃ³n IoT:

```powershell
.\iniciar_operacion.ps1 -Instalacion 'C:\ruta\de\la\instalacion'
```

La cadena equivalente del banco es un ejemplo sin credenciales reales:
`Driver={ODBC Driver 18 for SQL Server};Server=localhost;Database=CYSA_Control_S2;Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes`.
Solo se admiten las instancias locales declaradas en `operacion/sqlserver.py`.

## Probar primero sin placa

La cÃ¡mara o un publicador de pruebas debe enviar conteos `prueba=true` para
`DEMO_INT_01`, accesos N/S/E/W. Se guardan en SQL Server antes de calcular planes.
No se aceptan mÃ©tricas de simulaciÃ³n enviadas por el navegador como evidencia.

Abrir otra terminal con el entorno de esta copia y ejecutar:

```powershell
.\iniciar_controlador.ps1 -SinPlaca -Mqtt -RecibirPlanes
```

Para usar certificados de una instalaciÃ³n distinta, aÃ±adir `-Instalacion
'C:\ruta\de\la\instalacion'` a ambos scripts. API y controlador deben usar la misma clave.
No copiarla a Git ni incluirla en entregas.

### Cargar cinco propuestas de prÃ¡ctica

El lanzador prepara cinco propuestas en cada instalaciÃ³n al iniciar el sistema.
Cada vez que pulsas **Abrir panel**, vuelve a evaluarlas y reemplaza el lote
anterior. Las decisiones registradas se conservan en el historial. TambiÃ©n puedes
renovar el lote desde la raÃ­z del repositorio con:

```powershell
& "$env:LOCALAPPDATA\CYSA\workspace\.venv\Scripts\python.exe" .\tools\franco\preparar_planes_demo.py
```

Los [cinco casos sintÃ©ticos](../data/franco/ejemplos/planes_autorizacion_demo.csv)
indican cuÃ¡ntos autos recibe cada acceso por intervalo de 30 segundos. El
script usa la configuraciÃ³n vigente, comprueba cada caso en SUMO y deja cinco
propuestas de prueba validadas, pendientes de decisiÃ³n. Los conteos sintÃ©ticos
se describen en la evidencia de cada plan.
Al terminar, abre **Gestionar planes semafÃ³ricos** como operador y pulsa
**Actualizar**. Cada propuesta vence 15 minutos despuÃ©s de su evaluaciÃ³n.
Para practicar con propuestas nuevas, vuelve a ejecutar el comando.
Se usa `--solo-validar` para comprobar los casos sin guardar planes. Con
`--instalacion` se puede elegir otra carpeta local del lanzador.

## Revisar desde el panel

1. En el panel de Proyecto de Sistemas, pulsar **Gestionar planes semafÃ³ricos**.
   El servicio S2 debe estar iniciado.
2. Ingresar con Keycloak usando usuario y contraseÃ±a. Consultar no requiere OTP.
   La primera autorizaciÃ³n o rechazo solicita configurar el autenticador con QR;
   las siguientes acciones crÃ­ticas usan cÃ³digos OTP sin registrar de nuevo el dispositivo.
3. El servicio propone planes Webster cuando una ventana cerrada de cinco minutos
   tiene conteos del banco. El cÃ¡lculo y SUMO se ejecutan en segundo plano.
   El administrador puede modificar una configuraciÃ³n aprobada de `DEMO_INT_01`
   desde **Gestionar configuraciones del corredor** con MFA. La siguiente propuesta incluye su versiÃ³n y lÃ­mites.
4. Revisar **Evidencia**: demanda, comparaciÃ³n por acceso, micros/resto, reducciÃ³n
   y motivos de rechazo. Un plan no aprobado no puede enviarse.
5. Como **operador**, ingresar un motivo y pulsar **Autorizar** o **Rechazar**.
   La evidencia OTP dura cinco minutos. Si falta o venciÃ³, el panel solicita
   MFA y devuelve el motivo para confirmar nuevamente la decisiÃ³n.
6. Observar las etapas: `pendiente`, `enviado` y `aplicado`. **Enviado no significa
   ejecutado**: solo se muestra aplicado despuÃ©s del recibo firmado del controlador.
7. Ver fase y plan reales reportados por el controlador. El envÃ­o se reintenta
   con el mismo UUID; no produce una segunda decisiÃ³n ni reaplica el plan.

## Prioridades y lÃ­mites del banco

SUMO compara Webster y el plan fijo con la misma demanda, duraciÃ³n y semilla.
Se informa la diferencia porcentual y se rechaza un candidato que aumente mÃ¡s
del 15 % la demora de un acceso. Los micros forman parte de la demanda normal.
La solicitud peatonal inicia un cruce con todos los vehÃ­culos en rojo. Los 5 s
de cruce y el despeje de L/0,9 s se completan antes de habilitar trÃ¡fico
vehicular. SUMO incluye una persona de prueba.

Para generar Webster desde la consola, usa `python -m operacion.generar DESDE HASTA`
con fechas ISO 8601 con zona horaria. La emergencia se ejecuta desde
**SimulaciÃ³n SUMO (demo)**. El archivo `eventos_corredor.csv` registra el aviso
al segundo cruce, la activaciÃ³n de prioridad y el retorno al plan fijo.

Para solicitar un cruce en la emulaciÃ³n local, pasar `--solicitar-cruce-en N` al
mÃ³dulo `cysa_controlador.run`. N son segundos desde el arranque del emulador.

Estos eventos controlados no acreditan detecciÃ³n automÃ¡tica de ambulancias ni
precisiÃ³n YOLO de micros/emergencias: esas mÃ©tricas requieren videos etiquetados
y se miden aparte. El banco solo opera DEMO_INT_01, no un cruce de vÃ­a pÃºblica.

## Prueba con Arduino

1. Revisar el montaje y resistencias de la guÃ­a del controlador. No conectar
   cargas, relÃ©s ni luces de potencia directamente a los pines. Este firmware es
   para el banco de LEDs documentado.
2. Cerrar el Monitor Serie y cualquier otro proceso que use COM3.
3. Con el firmware MMU ya cargado y comprobado, sustituir el proceso sin placa por:

```powershell
.\iniciar_controlador.ps1 -Puerto COM3 -Mqtt -RecibirPlanes
```

4. Repetir una autorizaciÃ³n desde el panel. El cambio espera un todo rojo.
   El MMU Arduino valida las salidas vehiculares. La fase peatonal se observa
   en el estado del emulador y en SUMO.
5. Cerrar con Ctrl+C. Al cesar los mensajes, el MMU entra en rojo intermitente.
   La respuesta serial acredita las reglas del firmware; el montaje de los LEDs
   siempre se comprueba visualmente. No se flashea la placa durante estas pruebas.

## RegresiÃ³n

```powershell
python tools/franco/probar.py
node --test tests/franco/oidc.test.mjs
```

Para las pruebas optativas con SQL Server real se usa exclusivamente
`CYSA_Control_S2_Pruebas`, separada de la base operativa:

```powershell
$env:CYSA_SQL_TESTS='1'
$env:CYSA_SQL_DATABASE='CYSA_Control_S2_Pruebas'
python tools/franco/probar.py
```

Se prueban decisiones concurrentes e idempotentes, rechazos sin envÃ­o, huellas,
recibos persistentes, caducidad, firma, pÃ©rdida de centro y transiciones seguras.
El resultado de la ejecuciÃ³n local, incluida la placa en COM3, estÃ¡ en
[VERIFICACION.md](VERIFICACION.md).
